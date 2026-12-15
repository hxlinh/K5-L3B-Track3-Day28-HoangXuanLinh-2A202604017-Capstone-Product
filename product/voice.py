"""Giọng nói → lõi: chuẩn hoá mã đơn từ transcript (Ngày 26)."""
from __future__ import annotations

import re

WORD2DIGIT = {"không": "0", "linh": "0", "một": "1", "mốt": "1", "hai": "2", "ba": "3", "bốn": "4",
              "tư": "4", "năm": "5", "lăm": "5", "sáu": "6", "bảy": "7", "bẩy": "7", "tám": "8", "chín": "9"}
# Từ đệm hay gặp. KHÔNG có "không": trong mã đơn đọc bằng lời, "không" là chữ số 0 ("hai không bảy" = 207).
FILLERS = {"à", "ừ", "ờ", "thì", "là", "số"}
_WRITTEN = re.compile(r"\b(dh)[\s\-]?(\d{3})\b", re.I)
_TOKEN = re.compile(r"[^\s,.!?]+")
N_DIGITS = 3


def _spoken(transcript: str, low: str, pos: int):
    """Đọc mã nói bằng lời bắt đầu ở vị trí `pos` ("đê hát ..."). Trả (mã, bằng chứng) hoặc None."""
    digits: list[str] = []
    end = pos + len("đê hát")
    for tm in _TOKEN.finditer(low, end):
        tok = tm.group(0)
        if tok in WORD2DIGIT:              # xét chữ số TRƯỚC từ đệm
            digits.append(WORD2DIGIT[tok])
            end = tm.end()
            if len(digits) == N_DIGITS:
                break
        elif tok in FILLERS:               # bỏ từ đệm
            continue
        else:
            break
    # Chỉ nhận khi đọc đủ 3 chữ số. Thiếu số ("đê hát hai... quên rồi") thì không tự điền.
    if len(digits) != N_DIGITS:
        return None
    evidence = transcript[pos:end] if len(low) == len(transcript) else transcript
    return "DH-" + "".join(digits), evidence


def parse(transcript: str) -> dict:
    """Trả slot theo hợp đồng giong_noi (docs/CONTRACTS.md)."""
    out = {"order_id": None, "confidence": 0.0, "evidence": "", "ask_back": True}
    low = transcript.lower()
    # Gom MỌI lần khách nhắc mã (viết sẵn hoặc đọc bằng lời) kèm vị trí trong câu.
    found: list[tuple[int, str, str, float]] = []
    for m in _WRITTEN.finditer(transcript):
        found.append((m.start(), f"DH-{m.group(2)}", m.group(0), 0.95))
    pos = low.find("đê hát")
    while pos >= 0:
        hit = _spoken(transcript, low, pos)
        if hit:
            found.append((pos, hit[0], hit[1], 0.8))
        pos = low.find("đê hát", pos + 1)
    if found:
        # Khách tự sửa trong cùng câu ("DH-123, à nhầm, DH-321 mới đúng") -> mã nói SAU CÙNG là mã thật.
        _, oid, evidence, conf = max(found, key=lambda f: f[0])
        out.update(order_id=oid, confidence=conf, evidence=evidence, ask_back=False)
    # Không có mã đủ 3 chữ số -> order_id = None, ask_back = True: hỏi lại khách thay vì đoán.
    return out
