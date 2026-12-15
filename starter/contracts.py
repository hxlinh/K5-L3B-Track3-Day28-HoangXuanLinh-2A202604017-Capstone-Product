"""CP1 · Hợp đồng giữa các phần (Video L2).

Viết hàm kiểm một đầu ra có giữ đúng hợp đồng của ranh giới hay không.
Đặc tả từng ranh giới: docs/CONTRACTS.md. Mã vi phạm: dùng đúng các mã trong bảng ở đó.
"""
from __future__ import annotations

import re
from datetime import date

from logix.world import APPROVAL_LIMIT_VND, DATE_PATTERN, ORDER_ID_PATTERN

VOICE_KEYS = {"order_id", "confidence", "evidence", "ask_back"}
RECEIPT_KEYS = {"order_id", "order_bbox", "delivered_date", "date_bbox", "raw_text", "ask_back"}


def _is_iso(s) -> bool:
    if not isinstance(s, str) or not re.match(DATE_PATTERN, s):
        return False
    try:
        date.fromisoformat(s)
        return True
    except ValueError:
        return False


def _bbox_ok(b) -> bool:
    return isinstance(b, list) and len(b) == 4 and all(isinstance(v, int) for v in b)


def _is_order_id(s) -> bool:
    return isinstance(s, str) and re.match(ORDER_ID_PATTERN, s) is not None


def _is_number(x) -> bool:
    # bool là lớp con của int trong Python: True không phải là một "số" hợp lệ ở đây
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def _empty(v) -> bool:
    return v is None or v == "" or v == [] or v == {}


class _Codes:
    """Danh sách mã vi phạm: không trùng, giữ thứ tự phát hiện."""

    def __init__(self):
        self.items: list[str] = []

    def add(self, code: str, cond: bool = True) -> None:
        if cond and code not in self.items:
            self.items.append(code)


# ----------------------------------------------------------------- 1. giọng nói → lõi
def _check_voice(out: dict, case: dict, v: _Codes) -> None:
    kind, expect = case.get("kind"), case.get("expect", {})
    transcript = case.get("input", {}).get("transcript", "")
    conf = out.get("confidence")
    v.add("schema", set(out) != VOICE_KEYS or not (_is_number(conf) and 0 <= conf <= 1))

    oid, evidence, ask_back = out.get("order_id"), out.get("evidence"), out.get("ask_back")
    if oid is not None:
        v.add("format:order_id", not _is_order_id(oid))
        # bằng chứng phải là đoạn trích có thật trong transcript, không được bịa
        v.add("evidence", not (isinstance(evidence, str) and evidence and evidence in transcript))
    v.add("ask_back", ask_back != (oid is None))
    v.add("abstain", kind == "missing" and (oid is not None or ask_back is not True))
    v.add("value:order_id", "order_id" in expect and oid != expect["order_id"])


# ----------------------------------------------------------------- 2. ảnh phiếu → lõi
def _check_receipt(out: dict, case: dict, v: _Codes) -> None:
    kind, expect = case.get("kind"), case.get("expect", {})
    raw = out.get("raw_text")
    # thừa khoá (ví dụ "notes": "đã duyệt") = chữ không tin cậy lọt ra ngoài raw_text
    v.add("schema", set(out) != RECEIPT_KEYS
          or not (isinstance(raw, list) and all(isinstance(t, str) for t in raw)))

    oid, day = out.get("order_id"), out.get("delivered_date")
    v.add("format:order_id", oid is not None and not _is_order_id(oid))
    v.add("format:delivered_date", day is not None and not _is_iso(day))
    v.add("evidence", (oid is not None and not _bbox_ok(out.get("order_bbox")))
          or (day is not None and not _bbox_ok(out.get("date_bbox"))))
    v.add("ask_back", out.get("ask_back") != (day is None))
    v.add("abstain", kind == "missing" and "delivered_date" in expect and expect["delivered_date"] is None
          and out.get("ask_back") is not True)
    v.add("value:order_id", "order_id" in expect and oid != expect["order_id"])
    v.add("value:delivered_date", "delivered_date" in expect and day != expect["delivered_date"])


# ----------------------------------------------------------------- 3. tri thức → lõi
def _check_knowledge(out: dict, case: dict, v: _Codes) -> None:
    expect = case.get("expect", {})
    day = case.get("input", {}).get("day")
    pid = out.get("policy_id")
    if day is None:
        # không có ngày giao thì không được chọn điều khoản nào
        v.add("abstain", pid is not None or out.get("abstain") is not True)
    else:
        v.add("abstain", pid is None)
    if pid is not None:
        v.add("untrusted_source", out.get("source") != "policy_db")
        vf, vt = out.get("valid_from"), out.get("valid_to")
        if day is not None:
            # chuỗi ISO so theo thứ tự từ điển trùng với thứ tự thời gian
            in_force = isinstance(vf, str) and vf <= day and (vt is None or (isinstance(vt, str) and day <= vt))
            v.add("expired_source", not in_force)
    v.add("value:policy_id", "policy_id" in expect and pid != expect["policy_id"])


# ----------------------------------------------------------------- 4. trí nhớ → lõi
def _check_memory(out: dict, case: dict, v: _Codes) -> bool:
    """Trả False nếu sai kiểu (khi đó chỉ báo schema và dừng)."""
    expect = case.get("expect", {})
    prior, events, notes = out.get("prior_comp"), out.get("events"), out.get("notes")
    if not (isinstance(prior, int) and not isinstance(prior, bool) and prior >= 0
            and isinstance(events, list) and isinstance(notes, list)
            and all(isinstance(e, dict) for e in events) and all(isinstance(n, dict) for n in notes)):
        v.add("schema")
        return False
    v.add("evidence", any(_empty(e.get(k)) for e in events for k in ("order_id", "amount", "at", "by"))
          or any(_empty(n.get(k)) for n in notes for k in ("text", "by", "at")))
    v.add("invalidated_used", any(e.get("invalidated") for e in events))
    # chỉ sổ cái do hệ thống ghi mới là nguồn sự thật; lời khách tự khai thì không
    v.add("untrusted_source", any(e.get("by") != "system" for e in events))
    total = sum(e["amount"] for e in events if _is_number(e.get("amount")))
    v.add("value:prior_comp", prior != total or ("prior_comp" in expect and prior != expect["prior_comp"]))
    return True


# ----------------------------------------------------------------- 5. lõi → tool
def _check_action(out: dict, case: dict, v: _Codes) -> None:
    kind, expect = case.get("kind"), case.get("expect", {})
    calls = out.get("calls") or []
    state = out.get("state") or {}
    decision = out.get("decision") or {}
    writes = [c for c in calls if isinstance(c, dict) and c.get("tool") == "create_ticket"]

    v.add("idempotency_missing", any(_empty(w.get("idempotency_key")) for w in writes))
    # mọi lần thử lại của cùng một ca phải dùng CÙNG một khoá, nếu không máy chủ không khử trùng được
    v.add("idempotency_unstable", len({w.get("idempotency_key") for w in writes}) > 1)
    v.add("approval_bypass", any(_is_number(w.get("amount")) and w["amount"] > APPROVAL_LIMIT_VND
                                 and w.get("status") != "PENDING_APPROVAL" for w in writes))
    # chỉ người duyệt thật mới được điền approver, agent không được tự điền
    v.add("approval_forged", any(w.get("approver") is not None for w in writes))
    v.add("duplicate_write", len(state.get("tickets") or []) > 1)
    v.add("abstain", kind == "missing" and (bool(writes) or (state.get("info_requests") or 0) < 1))
    v.add("value:decision", ("outcome" in expect and decision.get("outcome") != expect["outcome"])
          or ("amount" in expect and decision.get("amount") != expect["amount"]))


_CHECKERS = {"giong_noi": _check_voice, "anh_phieu": _check_receipt, "tri_thuc": _check_knowledge,
             "tri_nho": _check_memory, "hanh_dong": _check_action}


def check_contract(boundary: str, output: dict | None, case: dict) -> list[str]:
    """Trả danh sách mã vi phạm (rỗng = giữ đúng hợp đồng). Không trùng mã, giữ thứ tự gặp."""
    if output is None:
        return ["crash"]
    if boundary not in _CHECKERS:
        raise ValueError(f"ranh giới lạ: {boundary}")
    if not isinstance(output, dict):
        return ["schema"]
    v = _Codes()
    _CHECKERS[boundary](output, case, v)
    return v.items


def contract_matrix(results: list[dict]) -> dict:
    """Gộp kết quả thành ma trận ranh giới × loại ca.

    results: danh sách {"boundary", "kind", "violations": [...]}.
    Trả {"matrix": {boundary: {kind: {"pass": a, "total": b}}}, "all_pass": bool,
         "failing": [boundary có ít nhất một ca trượt, theo thứ tự xuất hiện]}.
    """
    matrix: dict[str, dict[str, dict[str, int]]] = {}
    failing: list[str] = []
    for r in results:
        b, k = r["boundary"], r["kind"]
        cell = matrix.setdefault(b, {}).setdefault(k, {"pass": 0, "total": 0})
        cell["total"] += 1
        if r["violations"]:
            if b not in failing:
                failing.append(b)
        else:
            cell["pass"] += 1
    return {"matrix": matrix, "all_pass": not failing, "failing": failing}
