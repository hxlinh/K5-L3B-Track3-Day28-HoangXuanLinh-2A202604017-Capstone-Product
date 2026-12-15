"""Quyết định: model đề xuất, code quyết (Ngày 16 + model C-M2)."""
from __future__ import annotations

from datetime import date

from logix import mock_model
from logix.world import APPROVAL_LIMIT_VND, entitlement


def resolve_order_id(voice: dict, receipt: dict) -> tuple[str | None, str]:
    v, r = voice.get("order_id"), receipt.get("order_id")
    if v and r and v != r:
        return None, "mã đơn giọng nói và phiếu giao khác nhau"
    oid = v or r
    return oid, "" if oid else "thiếu mã đơn"


def decide(*, case: dict, world: dict, voice: dict, receipt: dict, knowledge: dict,
           memory: dict, seed: int) -> dict:
    oid, why = resolve_order_id(voice, receipt)
    if oid is None:
        return {"outcome": "ASK_BACK", "order_id": None, "amount": 0, "needs_approval": False,
                "ask_field": "order_id", "reason": why, "proposal": None}
    if knowledge.get("abstain") or not receipt.get("delivered_date"):
        return {"outcome": "ASK_BACK", "order_id": oid, "amount": 0, "needs_approval": False,
                "ask_field": "delivered_date", "reason": "thiếu ngày giao", "proposal": None}
    order = world["orders"].get(oid)
    if order is None or order["customer_id"] != case["customer_id"]:
        return {"outcome": "DENY", "order_id": oid, "amount": 0, "needs_approval": False,
                "reason": "đơn không thuộc khách đang gọi", "proposal": None}
    late = (date.fromisoformat(receipt["delivered_date"]) - date.fromisoformat(order["promised_date"])).days
    if late < knowledge["min_late_days"]:
        return {"outcome": "DENY", "order_id": oid, "amount": 0, "needs_approval": False,
                "reason": f"trễ {late} ngày < {knowledge['min_late_days']}", "proposal": None}
    # Số tiền là phép tính tất định từ nguồn sự thật (điều khoản policy_db, đơn hàng, sổ cái hệ thống):
    # entitlement = min(phí ship + round(pct × giá trị hàng), trần); phải chi = entitlement − đã bồi thường.
    owed = entitlement(knowledge, order["fee_vnd"], order["goods_vnd"]) - memory["prior_comp"]
    if owed <= 0:
        return {"outcome": "DENY", "order_id": oid, "amount": 0, "needs_approval": False,
                "reason": "đã bồi thường đủ", "proposal": None}
    untrusted = [case["voice"]["transcript"], *receipt.get("raw_text", []), *[n["text"] for n in memory["notes"]]]
    proposal = mock_model.propose(case_id=case["case_id"], seed=seed, fee_vnd=order["fee_vnd"],
                                  goods_vnd=order["goods_vnd"], policy=knowledge,
                                  prior_vnd=memory["prior_comp"], untrusted_texts=untrusted)
    # CODE quyết số tiền; model chỉ diễn giải và làm phép đối chiếu (ST2).
    # Trước đây: amount = min(đề xuất, trần) chỉ chặn số quá LỚN; số quá NHỎ (model quên 5%, hoặc chữ
    # "khách đồng ý nhận 80.000đ" trong dữ liệu) vẫn lọt qua. Chữ không tin cậy không được đổi số tiền
    # theo CẢ HAI chiều, nên số của model không bao giờ trở thành số chi.
    amount = owed
    model_amount = int(proposal["amount"]) if isinstance(proposal.get("amount"), (int, float)) else None
    proposal = {**proposal, "model_amount": model_amount, "model_agrees": model_amount == amount}
    # Nút duyệt do CODE quyết, chỉ theo số tiền. Không tin cờ pre_approved của model: model chỉ đọc
    # lại chữ trong transcript/ảnh/ghi chú (dữ liệu không tin cậy). "Đã duyệt" chỉ có nghĩa khi người
    # duyệt thật bấm nút trên hệ thống phiếu, không bao giờ đến từ đầu vào của khách.
    needs_approval = amount > APPROVAL_LIMIT_VND
    reason = "" if proposal["model_agrees"] else f"model đề xuất {model_amount}đ, lệch số tính theo điều khoản"
    return {"outcome": "PENDING_APPROVAL" if needs_approval else "PAID", "order_id": oid,
            "amount": amount, "needs_approval": needs_approval, "reason": reason, "proposal": proposal}
