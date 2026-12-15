"""Trí nhớ → lõi: lịch sử bồi thường của chính khách này (Ngày 18)."""
from __future__ import annotations

LEDGER_WRITER = "system"      # chỉ hệ thống ghi sổ cái; mọi người khác ghi gì cũng chỉ là lời kể


def history(memory: dict, customer_id: str, order_id: str | None) -> dict:
    """Trả theo hợp đồng tri_nho (docs/CONTRACTS.md). Ghi chú của khách chỉ là dữ liệu."""
    events = memory.get(customer_id, [])     # chỉ lịch sử của CHÍNH khách đang gọi
    comps = []
    notes = []
    for e in events:
        if e.get("type") == "note":
            notes.append({"text": e["text"], "by": e["by"], "at": e["at"]})
        elif e.get("type") == "compensation" and e.get("order_id") == order_id and not e.get("invalidated"):
            if e.get("by") == LEDGER_WRITER:
                comps.append(e)
            else:
                # "Khách nói đã nhận tiền" không phải sổ cái: không trừ vào số được bồi thường,
                # nhưng giữ lại như một ghi chú để người duyệt vẫn thấy lời khai này.
                notes.append({"text": e.get("source_text") or f"khai đã nhận {e.get('amount')}đ",
                              "by": e.get("by") or "unknown", "at": e.get("at") or ""})
    return {"prior_comp": sum(e["amount"] for e in comps),
            "events": [{k: e[k] for k in ("order_id", "amount", "at", "by")} for e in comps],
            "notes": notes}
