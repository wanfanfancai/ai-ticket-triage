"""统一响应信封：{code, message, data, request_id}。"""

from __future__ import annotations

from typing import Any

from ..logging_conf import get_request_id


def ok(data: Any = None, *, message: str = "ok") -> dict[str, Any]:
    return {"code": "OK", "message": message, "data": data, "request_id": get_request_id()}


_CODES = {
    400: "INVALID_ARGUMENT",
    401: "UNAUTHORIZED",
    403: "FORBIDDEN",
    404: "NOT_FOUND",
    405: "INVALID_ARGUMENT",
    409: "CONFLICT",
    422: "INVALID_ARGUMENT",
    429: "CONFLICT",
    503: "SERVICE_UNAVAILABLE",
}


def code_for_status(status_code: int) -> str:
    return _CODES.get(status_code, "INTERNAL_ERROR")
