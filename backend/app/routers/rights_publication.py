"""知识产权—出版成果联动接口。"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException

from app.services import rights_publication as workflow

router = APIRouter(prefix="/api/rights-publication", tags=["知识产权出版联动"])
legacy_router = APIRouter(prefix="/api/cross", tags=["知识产权出版联动"])


def _unwrap(result: dict[str, Any]) -> dict[str, Any]:
    if not result.get("ok", True):
        raise HTTPException(status_code=400, detail=result.get("message", "业务校验失败"))
    return result


@router.get("/state")
def get_state() -> dict[str, Any]:
    return workflow.workflow_state()


@router.get("/rights/works/{work_id}")
def get_rights_by_work(work_id: int) -> dict[str, Any]:
    return _unwrap(workflow.get_rights_record(work_id))


@router.post("/reprint-requests")
def create_reprint_request(payload: workflow.ReprintRequestPayload) -> dict[str, Any]:
    return workflow.submit_reprint_request(payload)


@router.post("/reprint")
def create_reprint_alias(payload: workflow.ReprintRequestPayload) -> dict[str, Any]:
    return workflow.submit_reprint_request(payload)


@router.post("/print-verification")
def verify_print(payload: workflow.PrintVerificationPayload) -> dict[str, Any]:
    return workflow.verify_print(payload)


@router.post("/verify-print")
def verify_print_alias(payload: workflow.PrintVerificationPayload) -> dict[str, Any]:
    return workflow.verify_print(payload)


@router.get("/catalog-vouchers")
def get_catalog_voucher(
    voucher_no: str | None = None,
    catalog_id: int | str | None = None,
    original_registration_no: str | None = None,
) -> dict[str, Any]:
    return _unwrap(workflow.get_catalog_voucher(
        voucher_no, catalog_id, original_registration_no))


# 兼容按跨模块资源命名的入口，便于旧前端或集成脚本续用。
legacy_router.add_api_route(
    "/reprint-requests",
    create_reprint_request,
    methods=["POST"],
)
legacy_router.add_api_route(
    "/print-verification",
    verify_print,
    methods=["POST"],
)
legacy_router.add_api_route(
    "/catalog-voucher",
    get_catalog_voucher,
    methods=["GET"],
)
@legacy_router.get("/rights-record")
def legacy_rights_record(work_id: int) -> dict[str, Any]:
    return _unwrap(workflow.get_rights_record(work_id))
