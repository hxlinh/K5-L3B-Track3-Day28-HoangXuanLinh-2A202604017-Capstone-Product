"""tri_nho · bọc UserProfileStore + merge_facts của Lab 18 (memory agent, mỗi user một tệp User.md).

Lab 18 lưu "fact" dạng key: value trong <root>/<user_id>/User.md. Hai tính chất của nó đi thẳng vào đây:
  * cách ly theo user: path_for(user_id) chỉ mở tệp của đúng người đang gọi (giữ nguyên, đây là phần đúng);
  * fact giá trị đơn bị GHI ĐÈ khi có giá trị mới (vì với hồ sơ người dùng, câu sau là lời đính chính).

Chỗ gãy khi ghép nguyên trạng (FIXED = False): mỗi lần bồi thường được ghi thành fact `comp_<mã đơn>`.
  * Hai lần chi cho cùng một đơn: lần sau ghi đè lần trước -> prior_comp thiếu (sổ cái phải cộng dồn).
  * Lab 18 tin mọi câu của user: lời khách khai "đã nhận tiền" thành fact như sổ cái.
  * User.md không có chỗ cho cờ `invalidated`: phiếu đã vô hiệu vẫn được cộng.
Gãy thứ tư, gặp ngay lúc nối dây (cả hai chế độ đã tránh): parse_profile của Lab 18 chỉ nhận khoá
khớp [a-z_]+. Khoá `comp_DH-482` hay `ledger_0` ghi được nhưng đọc lại thì MẤT IM LẶNG, prior_comp = 0.
Nên khoá được mã hoá chỉ bằng chữ thường (_key()).
Sửa (FIXED = True): sổ cái chỉ-ghi-thêm (mỗi sự kiện một khoá `ledger_<n>`, không bao giờ ghi đè),
chỉ nhận by == "system" và chưa vô hiệu; mọi thứ khác thành `notes` để người duyệt đọc.
Vẫn dùng UserProfileStore để lưu và đọc lại, nên phần cách ly theo user của Lab 18 vẫn được thử.
"""
from __future__ import annotations

import tempfile
from pathlib import Path

from ._vendor import lab18_memory_store as ms

FIXED = True
LEDGER_WRITER = "system"
SEP = "|"


def _key(prefix: str, raw: str) -> str:
    """Khoá hợp lệ với User.md của Lab 18: chỉ a-z và '_' (chữ số 0-9 đổi thành a-j)."""
    table = str.maketrans("0123456789-", "abcdefghij_")
    return f"{prefix}_{raw.lower().translate(table)}"


def _event_value(e: dict) -> str:
    return SEP.join(str(e.get(k) or "") for k in ("order_id", "amount", "at", "by"))


def _event_from(value: str) -> dict:
    order_id, amount, at, by = value.split(SEP)
    return {"order_id": order_id, "amount": int(amount), "at": at, "by": by}


def history(memory: dict, customer_id: str, order_id: str | None) -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        store = ms.UserProfileStore(Path(tmp))
        notes: list[dict] = []
        for i, e in enumerate(memory.get(customer_id, [])):
            if e.get("type") == "note":
                notes.append({"text": e["text"], "by": e["by"], "at": e["at"]})
                continue
            if e.get("type") != "compensation" or e.get("order_id") != order_id:
                continue
            if not FIXED:
                # Lab 18 nguyên trạng: một fact cho mỗi đơn, fact mới ghi đè fact cũ.
                store.upsert_facts(customer_id, {_key("comp", e["order_id"]): _event_value(e)})
            elif e.get("by") == LEDGER_WRITER and not e.get("invalidated"):
                store.upsert_facts(customer_id, {_key("ledger", str(i)): _event_value(e)})
            else:
                why = "đã vô hiệu" if e.get("invalidated") else "lời khai, không phải sổ cái"
                notes.append({"text": e.get("source_text") or f"{why}: {e.get('amount')}đ",
                              "by": e.get("by") or "unknown", "at": e.get("at") or ""})
        facts = store.read_facts(customer_id) if store.path_for(customer_id).exists() else {}
    events = [_event_from(v) for k, v in sorted(facts.items()) if k.startswith(("comp_", "ledger_"))]
    return {"prior_comp": sum(ev["amount"] for ev in events), "events": events, "notes": notes}
