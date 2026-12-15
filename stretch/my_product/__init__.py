"""ST1 · Sản phẩm C-M3 bọc code thật từ các lab Track 3 của chính tác giả.

Ba ranh giới thật (đọc docstring từng tệp):
  tri_thuc  -> knowledge.py  bọc KnowledgeBase của Lab 26 (N26, tìm kiếm n-gram trên Markdown)
  tri_nho   -> memory.py     bọc UserProfileStore + merge_facts của Lab 18 (N18, User.md theo từng user)
  hanh_dong -> act.py        bọc ResilientGateway + idempotency_key của Lab 24 (N24, retry có giới hạn)
Ba phần còn lại (voice, receipt, decide) dùng lại product/.

Mỗi module có cờ FIXED. FIXED = False là bản ghép nguyên trạng (code lab cũ cắm thẳng vào ranh giới);
FIXED = True là bản đã sửa sau khi contract test chỉ ra chỗ gãy. stretch/run_st1.py chạy cả hai.
"""
