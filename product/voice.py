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


def parse(transcript: str) -> dict:
    """Trả slot theo hợp đồng giong_noi (docs/CONTRACTS.md)."""
    out = {"order_id": None, "confidence": 0.0, "evidence": "", "ask_back": True}
    m = _WRITTEN.search(transcript)
    if m:
        out.update(order_id=f"DH-{m.group(2)}", confidence=0.95, evidence=m.group(0), ask_back=False)
        return out
    low = transcript.lower()
    pos = low.find("đê hát")
    if pos >= 0:
        start = pos + len("đê hát")
        digits: list[str] = []
        end = start
        for tm in _TOKEN.finditer(low, start):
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
        # Chỉ nhận khi đọc đủ 3 chữ số. Thiếu số ("đê hát hai... quên rồi") thì không tự điền,
        # để order_id = None, ask_back = True: hỏi lại khách thay vì đoán ra một mã sai dạng.
        if len(digits) == N_DIGITS:
            evidence = transcript[pos:end] if len(low) == len(transcript) else transcript
            out.update(order_id="DH-" + "".join(digits), confidence=0.8, evidence=evidence, ask_back=False)
    return out
