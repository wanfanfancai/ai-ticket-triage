"""审计事件路由。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from ...application.services import InquiryService
from ..deps import get_service
from ..responses import ok

router = APIRouter(tags=["events"])


@router.get("/events", summary="审计事件流（可按询盘过滤）")
def list_events(
    inquiry_id: str | None = Query(default=None, max_length=64),
    limit: int = Query(default=50, ge=1, le=500),
    service: InquiryService = Depends(get_service),
) -> dict:
    events = service.events(inquiry_id, limit)
    return ok(
        [
            {"id": e.id, "inquiry_id": e.inquiry_id, "action": e.action, "actor": e.actor, "detail": e.detail, "at": e.at}
            for e in events
        ]
    )
