"""tri_thuc · bọc KnowledgeBase của Lab 26 (voice agent tra FAQ cư trú).

Lab 26 tra tri thức bằng n-gram + IDF trên các mục Markdown "## tiêu đề / nội dung", trả mục điểm cao
nhất nếu điểm >= kb_min_score (0,2). Ở đây mỗi điều khoản thành một mục:
    ## Điều khoản <policy_id>
    <text>
và câu truy vấn là câu agent Lab 26 sẽ viết lại "đủ từ khoá": loại việc + ngày giao.

Chỗ gãy khi ghép nguyên trạng (FIXED = False), đo được trên kho điều khoản mặc định (logix.world.POLICIES):
  * ngưỡng 0,2 chỉnh cho FAQ không hợp với điều khoản: ca bình thường điểm cao nhất chỉ 0,187 -> abstain
    dù có đủ ngày; hạ ngưỡng thì mục đứng đầu cho ngày 2026-09-15 lại là LATE-2026 (khớp chữ "2026"),
    tức điều khoản chưa có hiệu lực;
  * thiếu ngày: không abstain, mà chọn VIP-EMAIL (trích email khách, 0,206): đúng nguồn không tin cậy;
  * Lab 26 không có khái niệm NGUỒN hay HIỆU LỰC, nên chữ tiêm từ ảnh khách được xếp hạng ngang policy_db.
Sửa (FIXED = True): metadata quyết trước (ngày ISO, source == policy_db, valid_from ≤ day ≤ valid_to),
Lab 26 chỉ xếp hạng trong các điều khoản đã qua cổng.
"""
from __future__ import annotations

from product.knowledge import _in_force, _is_iso

from ._vendor import lab26_knowledge as kb

FIXED = True
KB_MIN_SCORE = 0.2          # = AgentConfig.kb_min_score mặc định của Lab 26
QUERY = "điều khoản bồi thường giao trễ áp dụng ngày giao {day}"


def _search(policies: list[dict], day: str | None) -> list[dict]:
    """Chạy đúng KnowledgeBase.search của Lab 26, trả lại các điều khoản theo thứ tự điểm giảm dần."""
    if not policies:
        return []
    entries = [kb.Entry(question=f"Điều khoản {p['policy_id']}", answer=p.get("text") or p["policy_id"])
               for p in policies]
    by_question = {e.question: p for e, p in zip(entries, policies)}
    hits = kb.KnowledgeBase(entries).search(QUERY.format(day=day or ""), top_k=len(entries),
                                            min_score=KB_MIN_SCORE)
    return [{**by_question[h.entry.question], "kb_score": round(h.score, 3)} for h in hits]


def lookup(policies: list[dict], day: str | None) -> dict:
    if not FIXED:
        hits = _search(policies, day)
        if not hits:
            return {"policy_id": None, "abstain": True, "reason": "KB không tìm thấy (found=false)"}
        return {**hits[0], "abstain": False}

    if not day:
        return {"policy_id": None, "abstain": True, "reason": "thiếu ngày giao"}
    if not _is_iso(day):
        return {"policy_id": None, "abstain": True, "reason": f"ngày giao không đúng dạng ISO: {day!r}"}
    gated = [p for p in policies if p.get("source") == "policy_db" and _in_force(p, day)]
    if not gated:
        return {"policy_id": None, "abstain": True, "reason": "không có điều khoản hiệu lực"}
    hits = _search(gated, day)
    # Lab 26 xếp hạng trong nhóm đã qua cổng; nếu nó không trả mục nào (điểm thấp) thì lấy điều khoản mới nhất.
    best = hits[0] if hits else max(gated, key=lambda p: p["valid_from"])
    return {**best, "abstain": False}
