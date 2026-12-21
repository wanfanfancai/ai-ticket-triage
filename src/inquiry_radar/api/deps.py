"""API 依赖：容器、服务、鉴权。"""

from __future__ import annotations

import hmac

from fastapi import Header, Request

from ..application.services import InquiryService
from ..bootstrap import Container
from ..errors import UnauthorizedError


def get_container(request: Request) -> Container:
    return request.app.state.container


def get_service(request: Request) -> InquiryService:
    return request.app.state.container.service


def require_api_key(
    request: Request,
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
) -> None:
    """配置了 INQUIRY_API_KEY 时启用简单 API Key 鉴权；空值表示演示模式不鉴权。"""
    settings = request.app.state.settings
    if not settings.api_key:
        return
    if not x_api_key or not hmac.compare_digest(x_api_key, settings.api_key):
        raise UnauthorizedError("API Key 无效")
