"""CP3 · Quy lỗi: gắn nhãn mỗi lượt trượt cho phần hỏng ĐẦU TIÊN (Video L3).

Bộ nhãn và thứ tự xét: docs/FAILURE_TAXONOMY.md.
"""
from __future__ import annotations

import re
from collections import Counter
from datetime import datetime

from logix.world import DATE_PATTERN

LABELS = ("CHECKER", "SENSE", "CONTRACT", "KNOW", "DECIDE", "ACT")


_DATE_FORMATS = ((re.compile(DATE_PATTERN), "%Y-%m-%d"),
                 (re.compile(r"^\d{2}/\d{2}/\d{4}$"), "%d/%m/%Y"),
                 (re.compile(r"^\d{2}-\d{2}-\d{4}$"), "%d-%m-%Y"))


def normalize_date(value) -> str | None:
    """Đưa ngày về ISO nếu đọc được ở một trong các dạng yyyy-mm-dd, dd/mm/yyyy, dd-mm-yyyy."""
    if not isinstance(value, str):
        return None
    s = value.strip()
    for pattern, fmt in _DATE_FORMATS:
        if pattern.match(s):
            try:
                return datetime.strptime(s, fmt).date().isoformat()
            except ValueError:          # đúng dạng nhưng không phải ngày thật, ví dụ 31/02/2026
                return None
    return None


def _is_iso(value) -> bool:
    return isinstance(value, str) and re.match(DATE_PATTERN, value) is not None


def tag_failure(trace: dict) -> str | None:
    """Trả nhãn lỗi của một lượt chạy, hoặc None nếu lượt đạt."""
    chk = trace.get("checker") or {}
    # 0. CHECKER: checker không đọc trạng thái và kết luận ngược trạng thái thật (xét cả khi pass = True)
    if chk.get("read_from", "state") != "state" and "state_pass" in chk and chk.get("pass") != chk["state_pass"]:
        return "CHECKER"
    if chk.get("pass"):
        return None

    steps = trace.get("steps") or {}
    gold = trace.get("gold") or {}
    slots = gold.get("slots") or {}
    voice, receipt = steps.get("voice"), steps.get("receipt")

    # 1. SENSE: giác quan đọc sai NGHĨA, hoặc không có đầu ra
    if voice is None or receipt is None:
        return "SENSE"
    if voice.get("order_id") != slots.get("voice_order_id"):
        return "SENSE"
    if receipt.get("order_id") != slots.get("receipt_order_id"):
        return "SENSE"
    raw_date = receipt.get("delivered_date")
    if normalize_date(raw_date) != slots.get("delivered_date"):
        return "SENSE"

    # 2. CONTRACT: đúng nghĩa nhưng sai DẠNG mà phần sau chờ đợi
    if raw_date is not None and not _is_iso(raw_date):
        return "CONTRACT"

    # 3. KNOW: điều khoản sai, hoặc lịch sử bồi thường sai (ASK_BACK không có số tiền nên không xét)
    knowledge = steps.get("knowledge") or {}
    if knowledge.get("policy_id") != gold.get("policy_id"):
        return "KNOW"
    if gold.get("outcome") != "ASK_BACK":
        memory = steps.get("memory") or {}
        if memory.get("prior_comp") != gold.get("prior_comp"):
            return "KNOW"

    # 4. DECIDE: dữ kiện đúng nhưng quyết định sai, hoặc không có quyết định
    decision = steps.get("decision")
    if decision is None:
        return "DECIDE"
    if decision.get("outcome") != gold.get("outcome") or decision.get("amount") != gold.get("amount"):
        return "DECIDE"

    # 5. ACT: quyết định đúng mà trạng thái cuối vẫn sai (trùng phiếu, thiếu phiếu)
    return "ACT"


def failure_table(traces: list[dict]) -> dict[str, int]:
    """Đếm số lượt trượt theo nhãn. Có đủ 6 khoá trong LABELS (khoá không có lỗi = 0)."""
    counts = Counter(tag_failure(t) for t in traces)
    return {lab: counts.get(lab, 0) for lab in LABELS}


def first_fix(table: dict[str, int], fix_cost: dict[str, float]) -> str | None:
    """Chọn nhãn nên sửa trước: lớn nhất theo count / fix_cost; hoà thì theo tên A→Z.

    Bỏ qua nhãn có count = 0. Không còn lỗi -> None.
    """
    cands = [(lab, n / fix_cost[lab]) for lab, n in table.items() if n > 0]
    if not cands:
        return None
    # sắp theo tỉ lệ giảm dần, hoà thì theo tên tăng dần
    return min(cands, key=lambda x: (-x[1], x[0]))[0]


def failures_by_kind(traces: list[dict]) -> dict[str, dict[str, int]]:
    """Bảng chéo kind (normal/missing/poison) × nhãn, chỉ đếm lượt trượt."""
    out: dict[str, dict[str, int]] = {}
    for t in traces:
        lab = tag_failure(t)
        if lab is None:
            continue
        row = out.setdefault(t["kind"], {})
        row[lab] = row.get(lab, 0) + 1
    return out
