"""分级一致率评估路由。"""

from __future__ import annotations

from fastapi import APIRouter, Depends

from ...application.services import InquiryService
from ..deps import get_service
from ..responses import ok

router = APIRouter(tags=["evaluation"])


@router.get("/evaluation", summary="分级一致率（人工标注 vs 模型判定）")
def evaluation(service: InquiryService = Depends(get_service)) -> dict:
    return ok(service.evaluate())
