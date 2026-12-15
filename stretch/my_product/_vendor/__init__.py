"""Code thật chép từ các lab trước (xem tiêu đề từng tệp) + hai việc nạp tối thiểu:

1. Đưa thư mục này vào sys.path, vì memory_store.py của Lab 18 import `vi_text` theo tên trần.
2. Lab 24 import `httpx2` và `mcp` (client MCP thật). Lab 28 không cài hai gói đó và adapter cũng không
   mở kết nối mạng nào, nên chỉ khi máy thiếu gói mới đăng ký một module rỗng mang đúng tên các lớp
   lỗi mà `classify()` cần so `isinstance`. Logic của Lab 24 không bị đụng tới.
"""
from __future__ import annotations

import sys
import types
from pathlib import Path

_HERE = str(Path(__file__).resolve().parent)
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)


def _shim(name: str, **attrs) -> None:
    mod = types.ModuleType(name)
    mod.__dict__.update(attrs)
    sys.modules[name] = mod


try:
    import httpx2  # noqa: F401
except ImportError:
    class TransportError(Exception):
        """Thay cho httpx2.TransportError (không bao giờ được ném trong Lab 28)."""

    class HTTPStatusError(Exception):
        """Thay cho httpx2.HTTPStatusError (không bao giờ được ném trong Lab 28)."""

    _shim("httpx2", TransportError=TransportError, HTTPStatusError=HTTPStatusError)

try:
    from mcp.shared.exceptions import MCPError  # noqa: F401
except ImportError:
    class MCPError(Exception):
        """Thay cho mcp.shared.exceptions.MCPError (không bao giờ được ném trong Lab 28)."""

    for name in ("mcp", "mcp.shared"):
        sys.modules.setdefault(name, types.ModuleType(name))
    _shim("mcp.shared.exceptions", MCPError=MCPError)

from . import lab24_resilience, lab26_knowledge  # noqa: E402

import memory_store as lab18_memory_store  # noqa: E402

__all__ = ["lab24_resilience", "lab26_knowledge", "lab18_memory_store"]
