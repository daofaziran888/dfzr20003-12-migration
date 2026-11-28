"""知识产权迁移与出版图录用印的领域工作流。

这里不把“权属归属”与“复制许可”混为一谈：存量权属单只能证明归属，只有
明确作品、用途、期限并签发的复制许可，才能支撑当次出版再版。迁移批次也不
会阻塞其中已经单独完成录入的作品。
"""
from __future__ import annotations

from copy import deepcopy
from datetime import date
from typing import Any

from pydantic import BaseModel, Field


class ReprintRequestPayload(BaseModel):
    work_id: int | str
    purpose: str | None = None
    term_end: str | None = None
    print_date: str | None = None
    voucher_no: str | None = None
    remark: str | None = None


class PrintVerificationPayload(BaseModel):
    voucher_no: str | None = None
    catalog_id: int | str | None = None
    original_registration_no: str | None = None
    print_date: str | None = None


def _today() -> str:
    return "2026-11-28"


def _seed_data() -> dict[str, Any]:
    return {
        "rights_records": [
            {
                "id": 1,
                "record_no": "IP-OLD-001",
                "registration_no": "IP_R-OLD-001",
                "rights_holder": "木雕技艺保护中心",
                "registered_date": "2024-05-18",
                "rights_type": "存量权属登记",
                "scope": "权属归属",
                "permissions": ["展陈"],
                "reproduction_issued": False,
                "status": "已确认",
                "work_id": 101,
                "work_name": "旧版图录木雕插图",
                "skill_id": 301,
                "migration_batch_id": "BATCH-2026-11",
                "current_version": "旧版",
                "object_relation": {"work_id": 101, "skill_id": 301},
            },
            {
                "id": 2,
                "record_no": "IP-NEW-001",
                "registration_no": "IP_R-NEW-001",
                "rights_holder": "木雕技艺保护中心",
                "registered_date": "2026-11-20",
                "rights_type": "新版复制许可",
                "scope": "展陈；复制出版",
                "permissions": ["展陈", "复制"],
                "reproduction_issued": True,
                "status": "已签发",
                "work_id": 201,
                "work_name": "山水木雕摆件",
                "skill_id": 301,
                "license_no": "LIC-WOOD-201",
                "receipt_no": "RC-LIC-WOOD-201",
                "purpose": "出版再版图录复制",
                "term_start": "2026-11-20",
                "term_end": "2026-12-31",
                "migration_batch_id": "BATCH-2026-11",
                "current_version": "新版",
                "supersedes_registration_no": "IP_R-OLD-201",
                "object_relation": {"work_id": 201, "skill_id": 301},
            },
            {
                "id": 3,
                "record_no": "IP-NEW-002",
                "registration_no": "IP_R-NEW-002",
                "rights_holder": "木雕技艺保护中心",
                "registered_date": "2026-11-21",
                "rights_type": "新版复制许可",
                "scope": "展陈；复制出版",
                "permissions": ["展陈", "复制"],
                "reproduction_issued": False,
                "status": "待核清",
                "work_id": 202,
                "work_name": "花鸟木雕挂屏",
                "skill_id": 301,
                "license_no": "LIC-WOOD-202",
                "receipt_no": "RC-LIC-WOOD-202",
                "purpose": "出版再版图录复制",
                "term_start": "2026-11-21",
                "term_end": "2026-12-31",
                "migration_batch_id": "BATCH-2026-11",
                "current_version": "新版",
                "object_relation": {"work_id": 202, "skill_id": 301},
            },
        ],
        "migration_batches": [
            {
                "id": "BATCH-2026-11",
                "status": "办理中",
                "work_ids": [201, 202],
                "completed_work_ids": [201],
                "pending_work_ids": [202],
                "expected_completion_date": "2026-11-29",
                "print_schedule_date": "2026-11-28",
                "schedule_conflict": True,
            }
        ],
        "catalog_vouchers": [
            {
                "id": 1,
                "voucher_no": "CAT-PRINT-001",
                "publication_name": "木雕技艺旧版图录",
                "original_registration_no": "IP_R-OLD-001",
                "original_record_no": "IP-OLD-001",
                "print_status": "已付印",
                "print_date": "2026-09-10",
                "used_work_ids": [101],
                "used_scope": "旧版图录第18页木雕插图复制",
                "migration_batch_id": "BATCH-2026-11",
            }
        ],
        "reprint_requests": [],
        "request_seq": 0,
    }


_DATA: dict[str, Any] = _seed_data()


def reset_rights_publication_workflow() -> dict[str, Any]:
    """恢复演示工作流的确定性状态，供应用启动和测试隔离使用。"""
    global _DATA
    _DATA = _seed_data()
    return workflow_state()


def _records() -> list[dict[str, Any]]:
    return _DATA["rights_records"]


def _vouchers() -> list[dict[str, Any]]:
    return _DATA["catalog_vouchers"]


def _find_rights(work_id: int | str) -> dict[str, Any] | None:
    work_id = int(work_id)
    return next((row for row in _records() if int(row.get("work_id")) == work_id), None)


def _find_voucher(
    voucher_no: str | None = None,
    catalog_id: int | str | None = None,
    original_registration_no: str | None = None,
) -> dict[str, Any] | None:
    if voucher_no:
        return next((row for row in _vouchers() if row.get("voucher_no") == voucher_no), None)
    if catalog_id is not None:
        return next((row for row in _vouchers() if str(row.get("id")) == str(catalog_id)), None)
    if original_registration_no:
        return next(
            (row for row in _vouchers() if row.get("original_registration_no") == original_registration_no),
            None,
        )
    return None


def _is_date(value: str | None) -> bool:
    if not value:
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def _date_in_term(print_date: str, record: dict[str, Any]) -> bool:
    start = record.get("term_start")
    end = record.get("term_end")
    if not _is_date(start) or not _is_date(end) or not _is_date(print_date):
        return False
    current = date.fromisoformat(print_date)
    return date.fromisoformat(str(start)) <= current <= date.fromisoformat(str(end))


def _validate_reprint(values: dict[str, Any]) -> tuple[bool, str, dict[str, Any] | None, str | None, str]:
    work_id = values.get("work_id")
    try:
        work_id = int(work_id)
    except (TypeError, ValueError):
        return False, "作品标识无效，无法核对明确到作品的授权", None, None, "blocked"

    record = _find_rights(work_id)
    if record is None:
        return False, f"未找到作品 {work_id} 的权属或许可记录", None, None, "blocked"

    purpose = str(values.get("purpose") or "").strip()
    term_end = str(values.get("term_end") or "").strip()
    requested_print_date = str(values.get("print_date") or _today()).strip()
    if not _is_date(requested_print_date):
        requested_print_date = _today()

    if not record.get("reproduction_issued"):
        if record.get("rights_type") == "存量权属登记":
            reason = "旧存量权属单仅证明权属归属，不能据此自行认定复制许可已签发"
        else:
            reason = "该作品的复制许可尚未核清签发，不能出片"
        return False, reason, record, record.get("receipt_no"), "blocked"

    if not purpose:
        reason = "申请缺少用途，无法核对复制许可的使用范围；不出片，请从该作品新许可回执续办"
        return False, reason, record, record.get("receipt_no"), "blocked"

    if not term_end:
        reason = "申请缺少许可期限，无法核对当次付印日期；不出片，请从该作品新许可回执续办"
        return False, reason, record, record.get("receipt_no"), "blocked"

    if "复制" not in record.get("permissions", []):
        return False, "该授权不含复制用途，不能用于出版出片", record, record.get("receipt_no"), "blocked"

    if purpose not in str(record.get("purpose", "")) and str(record.get("purpose", "")) not in purpose:
        return False, "申请用途与已签发复制许可的用途不一致", record, record.get("receipt_no"), "blocked"

    if term_end != str(record.get("term_end", "")):
        return False, "申请期限与已签发复制许可期限不一致", record, record.get("receipt_no"), "blocked"

    if not _date_in_term(requested_print_date, record):
        return False, "付印日期不在复制许可有效期内", record, record.get("receipt_no"), "blocked"

    batch = next(
        (item for item in _DATA["migration_batches"] if item.get("id") == record.get("migration_batch_id")),
        None,
    )
    if batch and record["work_id"] not in batch.get("completed_work_ids", []):
        return False, "作品所在迁移批次尚未完成该件录入，不能按批次迁移结果出片", record, record.get("receipt_no"), "blocked"

    message = "复制许可已签发且用途、期限、作品核对一致，可在当日付印"
    if batch and batch.get("status") != "已完成":
        message += "；整批迁移仍在办理，不影响该已录入作品单独再版"
    return True, message, record, None, "ready_for_print"


def submit_reprint_request(payload: ReprintRequestPayload | dict[str, Any]) -> dict[str, Any]:
    values = payload.model_dump() if isinstance(payload, BaseModel) else dict(payload)
    ok, reason, record, resume_receipt, production_state = _validate_reprint(values)
    _DATA["request_seq"] += 1
    request_id = f"RR-2026-{_DATA['request_seq']:04d}"

    entry: dict[str, Any] = {
        "id": _DATA["request_seq"],
        "request_id": request_id,
        "work_id": int(values["work_id"]) if str(values.get("work_id", "")).isdigit() else values.get("work_id"),
        "work_name": record.get("work_name") if record else None,
        "purpose": values.get("purpose"),
        "term_end": values.get("term_end"),
        "print_date": values.get("print_date") or _today(),
        "voucher_no": values.get("voucher_no"),
        "status": "通过" if ok else "暂不能付印",
        "production_state": production_state,
        "film_released": ok,
        "reason": reason,
        "resume_receipt_no": resume_receipt,
        "license_no": record.get("license_no") if record else None,
        "registration_no": record.get("registration_no") if record else None,
        "migration_batch_id": record.get("migration_batch_id") if record else None,
    }
    _DATA["reprint_requests"].append(entry)

    result = {
        "ok": ok,
        "message": reason,
        "request_id": request_id,
        "entry": entry,
        "can_print_today": ok,
        "film_released": ok,
        "production_state": production_state,
    }
    if not ok:
        result["resume_from_receipt_no"] = resume_receipt
        result["resume_hint"] = (
            f"暂不能当日付印；请凭 {resume_receipt} 续办，旧图录凭证不能替代本作品复制许可"
            if resume_receipt else
            "暂不能当日付印；请先补齐明确到作品的复制许可申请"
        )
    return result


def verify_print(payload: PrintVerificationPayload | dict[str, Any]) -> dict[str, Any]:
    values = payload.model_dump() if isinstance(payload, BaseModel) else dict(payload)
    voucher = _find_voucher(
        values.get("voucher_no"),
        values.get("catalog_id"),
        values.get("original_registration_no"),
    )
    if voucher is None:
        return {
            "ok": False,
            "can_print": False,
            "message": "未找到图录可用权属凭证",
            "film_released": False,
        }

    print_date = values.get("print_date") or voucher.get("print_date") or _today()
    # 已发布图录按当次凭证和原登记编号核对，不把旧凭证外溢为新作品的复制许可。
    return {
        "ok": True,
        "can_print": True,
        "message": "图录凭证可用，须按原登记编号和实际用图范围核对当次合法用图",
        "film_released": True,
        "print_date": print_date,
        "voucher": deepcopy(voucher),
        "original_registration_no": voucher.get("original_registration_no"),
        "used_work_ids": voucher.get("used_work_ids", []),
        "used_scope": voucher.get("used_scope"),
    }


def get_catalog_voucher(
    voucher_no: str | None = None,
    catalog_id: int | str | None = None,
    original_registration_no: str | None = None,
) -> dict[str, Any]:
    voucher = _find_voucher(voucher_no, catalog_id, original_registration_no)
    if voucher is None:
        return {"ok": False, "message": "未找到已付印图录凭证"}
    record = next(
        (row for row in _records() if row.get("registration_no") == voucher.get("original_registration_no")),
        None,
    )
    return {
        "ok": True,
        "voucher": deepcopy(voucher),
        "original_registration_no": voucher.get("original_registration_no"),
        "used_work_ids": voucher.get("used_work_ids", []),
        "used_scope": voucher.get("used_scope"),
        "original_rights_record": deepcopy(record) if record else None,
        "message": "已从旧登记号重新打开已印图录，可核对原插图和实际用图范围",
    }


def get_rights_record(work_id: int | str) -> dict[str, Any]:
    record = _find_rights(work_id)
    if record is None:
        return {"ok": False, "message": f"未找到作品 {work_id} 的权属记录"}
    result = {"ok": True, "record": deepcopy(record)}
    if not record.get("reproduction_issued"):
        result["warning"] = "该记录不能单独证明复制许可已经签发"
    return result


def workflow_state() -> dict[str, Any]:
    pending_batch = next((item for item in _DATA["migration_batches"] if item.get("status") != "已完成"), None)
    return {
        "ok": True,
        "rights_records": deepcopy(_DATA["rights_records"]),
        "migration_batches": deepcopy(_DATA["migration_batches"]),
        "catalog_vouchers": deepcopy(_DATA["catalog_vouchers"]),
        "reprint_requests": deepcopy(_DATA["reprint_requests"]),
        "pending_batch": deepcopy(pending_batch),
        "today": _today(),
    }
