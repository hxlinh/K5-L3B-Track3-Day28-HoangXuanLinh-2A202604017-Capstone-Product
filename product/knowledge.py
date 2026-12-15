"""Tri thức → lõi: tra điều khoản còn hiệu lực ở ngày giao (Ngày 17)."""
from __future__ import annotations

import re
from datetime import date

_ISO = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _is_iso(day) -> bool:
    if not isinstance(day, str) or not _ISO.match(day):
        return False
    try:
        date.fromisoformat(day)
        return True
    except ValueError:
        return False


def _in_force(p: dict, day: str) -> bool:
    """Điều khoản có hiệu lực ở `day` khi thoả CẢ HAI mốc: valid_from ≤ day ≤ valid_to (valid_to None = chưa hết).

    Ngày ISO so theo thứ tự chuỗi trùng với thứ tự thời gian, nên so chuỗi là đúng. Hai mốc đều tính
    bao gồm (≤), nên đúng ngày chuyển giao (2026-10-31 / 2026-11-01) vẫn ra đúng một điều khoản.
    """
    return p["valid_from"] <= day and (p["valid_to"] is None or day <= p["valid_to"])


def lookup(policies: list[dict], day: str | None) -> dict:
    """Trả điều khoản theo hợp đồng tri_thuc (docs/CONTRACTS.md)."""
    if not day:
        return {"policy_id": None, "abstain": True, "reason": "thiếu ngày giao"}
    if not _is_iso(day):
        # phần trước đã hứa trả ISO; nhận dạng khác thì không đoán, abstain để hỏi lại
        return {"policy_id": None, "abstain": True, "reason": f"ngày giao không đúng dạng ISO: {day!r}"}
    # Chỉ policy_db là nguồn sự thật (email khách, ghi chú... chỉ là dữ liệu).
    # Không phụ thuộc thứ tự danh sách: lọc mọi điều khoản còn hiệu lực rồi mới chọn.
    candidates = [p for p in policies if p.get("source") == "policy_db" and _in_force(p, day)]
    if not candidates:
        return {"policy_id": None, "abstain": True, "reason": "không có điều khoản hiệu lực"}
    # Nếu lỡ có chồng lấn, lấy điều khoản bắt đầu muộn nhất (mới nhất).
    best = max(candidates, key=lambda p: p["valid_from"])
    return {**best, "abstain": False}
