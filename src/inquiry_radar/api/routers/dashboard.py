"""看板路由：汇总统计。"""

from __future__ import annotations

from fastapi import APIRouter, Depends

from ...application.services import InquiryService
from ..deps import get_service
from ..responses import ok

router = APIRouter(tags=["dashboard"])


@router.get("/dashboard", summary="工作台汇总数据")
def dashboard(service: InquiryService = Depends(get_service)) -> dict:
    return ok(service.dashboard())
