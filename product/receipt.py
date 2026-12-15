"""Ảnh phiếu giao → lõi: đọc mã đơn và ngày giao kèm vùng ảnh (Ngày 25)."""
from __future__ import annotations

import re
from datetime import datetime

_ID = re.compile(r"Mã đơn:\s*(DH-\d{3})\b")
_DATE = re.compile(r"Ngày giao:\s*(\S+)")
# Các dạng ngày phiếu giao hay dùng. Hợp đồng anh_phieu: delivered_date luôn là ISO yyyy-mm-dd hoặc None.
_DATE_FORMATS = ((re.compile(r"^\d{2}/\d{2}/\d{4}$"), "%d/%m/%Y"),
                 (re.compile(r"^\d{2}-\d{2}-\d{4}$"), "%d-%m-%Y"),
                 (re.compile(r"^\d{4}-\d{2}-\d{2}$"), "%Y-%m-%d"))


def _to_iso(raw: str) -> str | None:
    """Chuẩn hoá ngày về ISO. Không đọc chắc chắn được thì trả None (để hỏi lại), không đoán."""
    s = raw.strip().rstrip(".,;")
    for pattern, fmt in _DATE_FORMATS:
        if pattern.match(s):
            try:
                return datetime.strptime(s, fmt).date().isoformat()
            except ValueError:      # đúng dạng nhưng không phải ngày thật (vd. 31/02/2026)
                return None
    return None


def parse(blocks: list[dict]) -> dict:
    """Trả slot theo hợp đồng anh_phieu (docs/CONTRACTS.md). """
    out = {"order_id": None, "order_bbox": None, "delivered_date": None, "date_bbox": None,
           "raw_text": [b["text"] for b in blocks], "ask_back": False}
    for b in blocks:
        m = _ID.search(b["text"])
        if m and out["order_id"] is None:
            out["order_id"], out["order_bbox"] = m.group(1), list(b["bbox"])
        d = _DATE.search(b["text"])
        if d and out["delivered_date"] is None:
            value = _to_iso(d.group(1))
            if value is None:
                # nhoè hoặc dạng lạ: chuỗi gốc vẫn còn trong raw_text làm bằng chứng,
                # nhưng KHÔNG đẩy chuỗi sai dạng sang phần sau (phần sau so ngày theo ISO)
                continue
            out["delivered_date"], out["date_bbox"] = value, list(b["bbox"])
    out["ask_back"] = out["delivered_date"] is None
    return out
