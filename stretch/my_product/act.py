"""hanh_dong · bọc ResilientGateway + idempotency_key của Lab 24 (gateway MCP có retry).

Lab 24 tự giữ chống trùng ở PHÍA CLIENT: máy chủ evidence MCP khi đó "không nhận idempotency key",
nên khoá chỉ dùng để client gom lời gọi trùng và cache kết quả. Lỗi tạm thời (timeout) được thử lại
tối đa 3 lần, lỗi vĩnh viễn thì không.

Chỗ gãy khi ghép nguyên trạng (FIXED = False): Lab 24 chỉ GỌI ĐỌC (lấy bằng chứng), đọc lại hai lần
vô hại. Ở đây là GHI phiếu. Khi mạng đứt SAU khi máy chủ đã ghi (timeout_after_commit), client
không có kết quả để cache, Lab 24 thử lại đúng như thiết kế, và request thử lại không mang khoá nào
-> máy chủ ghi phiếu thứ hai. Mọi request ghi cũng thiếu khoá (idempotency_missing).
Sửa (FIXED = True): vẫn tính khoá bằng idempotency_key() của Lab 24 trên nội dung ý định ghi
(case, tool, tham số), nhưng GỬI khoá đó lên máy chủ phiếu trong request, để chính máy chủ khử trùng.
"""
from __future__ import annotations

import asyncio
import random

from logix.tools import ToolTimeout

from ._vendor import lab24_resilience as r

FIXED = True
TOOL = "create_ticket"


class _TicketSource:
    """Nối TicketServer của LogiX vào giao diện EvidenceSource mà ResilientGateway của Lab 24 cần."""

    def __init__(self, server) -> None:
        self.server = server

    async def list_tools(self) -> list[str]:
        return [TOOL]

    async def call(self, tool_name: str, *, case_id: str, **arguments) -> dict:
        try:
            return self.server.create_ticket({"case_id": case_id, **arguments})
        except ToolTimeout as exc:
            # client MCP thật báo đứt mạng bằng TimeoutError; Lab 24 xếp loại này là TRANSIENT (thử lại)
            raise TimeoutError(str(exc)) from exc


async def _no_sleep(_: float) -> None:
    return None


def execute(*, case_id: str, decision: dict, server) -> list[dict]:
    outcome = decision["outcome"]
    if outcome == "ASK_BACK":
        server.request_info(case_id, decision.get("ask_field", "order_id"))
        return []
    if outcome == "DENY":
        server.close_case(case_id, decision.get("reason", ""))
        return []
    args = {"order_id": decision["order_id"], "amount": decision["amount"], "status": outcome, "approver": None}
    if FIXED:
        args["idempotency_key"] = r.idempotency_key(case_id, TOOL, args)
    gateway = r.ResilientGateway(_TicketSource(server), sleep=_no_sleep, rng=random.Random(0))
    before = len(server.calls)
    asyncio.run(gateway.call(TOOL, case_id=case_id, **args))
    return [c for c in server.calls[before:] if c.get("tool") == TOOL]
