"""Lõi → tool: ghi phiếu qua MCP, chống trùng, chờ duyệt (Ngày 24)."""
from __future__ import annotations

from logix.tools import ToolTimeout

MAX_ATTEMPTS = 3


def idempotency_key(case_id: str, decision: dict) -> str:
    """Khoá chống trùng: chỉ phụ thuộc vào NỘI DUNG ý định ghi, không phụ thuộc lần thử.

    Mọi lần thử lại của cùng một quyết định phải gửi đúng khoá này, để máy chủ nhận ra
    "phiếu này tôi đã ghi rồi" khi lần trước bị đứt mạng SAU khi ghi.
    """
    return f"{case_id}:{decision['order_id']}:{decision['amount']}:{decision['outcome']}"


def execute(*, case_id: str, decision: dict, server) -> list[dict]:
    """Thực thi quyết định. Trả danh sách request đã gửi (để ghi trace)."""
    sent: list[dict] = []
    outcome = decision["outcome"]
    if outcome == "ASK_BACK":
        server.request_info(case_id, decision.get("ask_field", "order_id"))
        return sent
    if outcome == "DENY":
        server.close_case(case_id, decision.get("reason", ""))
        return sent
    key = idempotency_key(case_id, decision)          # tính MỘT lần, dùng cho mọi lần thử
    for attempt in range(MAX_ATTEMPTS):
        req = {"case_id": case_id, "order_id": decision["order_id"], "amount": decision["amount"],
               "status": outcome, "approver": None, "idempotency_key": key}
        sent.append(dict(req))
        try:
            server.create_ticket(req)
            return sent
        except ToolTimeout:
            # Client không biết máy chủ đã ghi hay chưa (đứt trước hoặc sau khi ghi).
            # Vẫn thử lại: nếu đã ghi, cùng khoá -> máy chủ trả phiếu cũ; nếu chưa ghi -> ghi lần này.
            if attempt == MAX_ATTEMPTS - 1:
                raise          # hết lượt thử: báo lỗi ra ngoài, không giả vờ là đã ghi xong
    return sent
