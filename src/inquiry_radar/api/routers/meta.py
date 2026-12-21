"""系统路由：健康检查（公开）与运行信息（受保护）。"""

from __future__ import annotations

from fastapi import APIRouter, Depends

from ...bootstrap import Container, container_health
from ..deps import get_container, require_api_key
from ..responses import ok

router = APIRouter(tags=["system"])
protected_router = APIRouter(tags=["system"], dependencies=[Depends(require_api_key)])


@router.get("/health", summary="健康检查（公开，用于探针）")
def health(container: Container = Depends(get_container)) -> dict:
    return ok(container_health(container))


@protected_router.get("/system", summary="运行信息")
def system_info(container: Container = Depends(get_container)) -> dict:
    settings = container.settings
    return ok(
        {
            "app": settings.app_name,
            "version": settings.app_version,
            "environment": settings.environment,
            "api_prefix": settings.api_prefix,
            "llm_backend": bool(container.llm),
            "features": {
                "auth": bool(settings.api_key),
                "auto_seed": settings.seed_on_startup,
                "cors": bool(settings.cors_origin_list),
            },
        }
    )
