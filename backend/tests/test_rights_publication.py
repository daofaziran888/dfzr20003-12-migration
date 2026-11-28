"""知识产权迁移、复制许可与出版图录用印的业务规则测试。"""
from __future__ import annotations

import pytest

from app.main import app
from app.routers.rights_publication import (
    create_reprint_request,
    get_catalog_voucher,
    verify_print,
)
from app.services import rights_publication as workflow


@pytest.fixture(autouse=True)
def reset_workflow():
    workflow.reset_rights_publication_workflow()
    yield


class TestReprintEligibility:
    def test_signed_work_can_reprint_while_batch_still_pending(self):
        result = workflow.submit_reprint_request({
            "work_id": 201,
            "purpose": "出版再版图录复制",
            "term_end": "2026-12-31",
            "print_date": "2026-11-28",
        })

        assert result["ok"] is True
        assert result["can_print_today"] is True
        assert result["film_released"] is True
        assert "整批迁移仍在办理" in result["message"]
        assert result["entry"]["migration_batch_id"] == "BATCH-2026-11"

    def test_missing_purpose_blocks_film_and_keeps_resume_receipt(self):
        result = workflow.submit_reprint_request({
            "work_id": 201,
            "purpose": "",
            "term_end": "2026-12-31",
            "print_date": "2026-11-28",
        })

        assert result["ok"] is False
        assert result["film_released"] is False
        assert result["production_state"] == "blocked"
        assert result["resume_from_receipt_no"] == "RC-LIC-WOOD-201"
        assert "用途" in result["message"]

    def test_wrong_same_skill_work_cannot_use_another_works_license(self):
        result = workflow.submit_reprint_request({
            "work_id": 202,
            "purpose": "出版再版图录复制",
            "term_end": "2026-12-31",
            "print_date": "2026-11-28",
        })

        assert result["ok"] is False
        assert result["film_released"] is False
        assert "尚未核清签发" in result["message"]
        assert result["resume_from_receipt_no"] == "RC-LIC-WOOD-202"

        licensed = workflow.get_rights_record(201)["record"]
        blocked = workflow.get_rights_record(202)["record"]
        assert licensed["skill_id"] == blocked["skill_id"]
        assert licensed["reproduction_issued"] is True
        assert blocked["reproduction_issued"] is False

    def test_old_ownership_record_is_not_treated_as_reproduction_license(self):
        result = workflow.submit_reprint_request({
            "work_id": 101,
            "purpose": "出版再版图录复制",
            "term_end": "2026-12-31",
            "print_date": "2026-11-28",
        })

        assert result["ok"] is False
        assert result["film_released"] is False
        assert "仅证明权属归属" in result["message"]
        assert workflow.get_rights_record(101)["warning"] == "该记录不能单独证明复制许可已经签发"


class TestCatalogVoucher:
    def test_print_verification_uses_voucher_original_registration_and_scope(self):
        result = workflow.verify_print({
            "voucher_no": "CAT-PRINT-001",
            "print_date": "2026-11-28",
        })

        assert result["ok"] is True
        assert result["can_print"] is True
        assert result["film_released"] is True
        assert result["original_registration_no"] == "IP_R-OLD-001"
        assert result["used_work_ids"] == [101]
        assert "旧版图录第18页木雕插图复制" in result["used_scope"]

    def test_reopen_printed_catalog_from_old_registration_number(self):
        result = workflow.get_catalog_voucher(original_registration_no="IP_R-OLD-001")

        assert result["ok"] is True
        assert result["original_registration_no"] == "IP_R-OLD-001"
        assert result["voucher"]["voucher_no"] == "CAT-PRINT-001"
        assert result["voucher"]["print_status"] == "已付印"
        assert result["original_rights_record"]["record_no"] == "IP-OLD-001"
        assert result["used_work_ids"] == [101]
        assert "原插图" in result["message"]

    def test_batch_remains_incomplete_and_records_each_request(self):
        workflow.submit_reprint_request({
            "work_id": 201,
            "purpose": "出版再版图录复制",
            "term_end": "2026-12-31",
        })
        workflow.submit_reprint_request({"work_id": 201, "term_end": "2026-12-31"})
        workflow.submit_reprint_request({
            "work_id": 202,
            "purpose": "出版再版图录复制",
            "term_end": "2026-12-31",
        })

        state = workflow.workflow_state()
        assert state["pending_batch"]["status"] == "办理中"
        assert state["pending_batch"]["completed_work_ids"] == [201]
        assert state["pending_batch"]["pending_work_ids"] == [202]
        assert [item["film_released"] for item in state["reprint_requests"]] == [True, False, False]


class TestRightsPublicationApi:
    def test_workflow_routes_are_registered_on_application(self):
        paths = set(app.openapi()["paths"])
        assert "/api/rights-publication/reprint-requests" in paths
        assert "/api/cross/reprint-requests" in paths

    def test_http_reprint_verification_and_old_catalog_reopen(self):
        valid = create_reprint_request(workflow.ReprintRequestPayload(
            work_id=201,
            purpose="出版再版图录复制",
            term_end="2026-12-31",
            print_date="2026-11-28",
        ))
        assert valid["ok"] is True
        assert valid["can_print_today"] is True

        missing_purpose = create_reprint_request(workflow.ReprintRequestPayload(
            work_id=201,
            term_end="2026-12-31",
        ))
        assert missing_purpose["ok"] is False
        assert missing_purpose["resume_from_receipt_no"] == "RC-LIC-WOOD-201"

        printed = verify_print(workflow.PrintVerificationPayload(
            original_registration_no="IP_R-OLD-001",
        ))
        assert printed["original_registration_no"] == "IP_R-OLD-001"
        assert printed["used_work_ids"] == [101]

        reopened = get_catalog_voucher(original_registration_no="IP_R-OLD-001")
        assert reopened["voucher"]["print_status"] == "已付印"
        assert reopened["original_rights_record"]["work_id"] == 101
