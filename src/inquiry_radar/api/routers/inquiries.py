"""询盘路由：接入、列表、详情、草稿与人工处置。"""

from __future__ import annotations

from uuid import uuid4

from fastapi import APIRouter, Depends, Query, status

from ...application.services import InquiryService, now_iso
from ...domain.models import Inquiry
from ..deps import get_service
from ..responses import ok
from ..schemas import (
    ApproveRequest,
    EscalateRequest,
    InquiryCreate,
    InquiryOut,
    RejectRequest,
    SaveDraftRequest,
)

router = APIRouter(prefix="/inquiries", tags=["inquiries"])


def _payload(inquiry: Inquiry) -> dict:
    return InquiryOut.from_domain(inquiry).model_dump()


@router.get("", summary="询盘列表（分级/状态/渠道/关键词/分页）")
def list_inquiries(
    grade: str | None = Query(default=None, pattern="^[ABCD]$"),
    status_filter: str | None = Query(default=None, alias="status", pattern="^(pending|approved|escalated|rejected)$"),
    channel: str | None = Query(default=None, pattern="^(email|alibaba|website|whatsapp|wechat)$"),
    q: str = Query(default="", max_length=100),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    service: InquiryService = Depends(get_service),
) -> dict:
    result = service.list(
        grade=grade, status=status_filter, channel=channel, q=q, page=page, page_size=page_size
    )
    return ok(
        {
            "items": [_payload(item) for item in result.items],
            "total": result.total,
            "page": result.page,
            "page_size": result.page_size,
            "pages": result.pages,
        }
    )


@router.post("", status_code=status.HTTP_201_CREATED, summary="接入一条新询盘（Webhook/录入）")
def create_inquiry(body: InquiryCreate, service: InquiryService = Depends(get_service)) -> dict:
    record = {
        "id": f"WEB-{uuid4().hex[:8].upper()}",
        "channel": body.channel,
        "from_name": body.from_name,
        "from_email": body.from_email,
        "company": body.company,
        "country": body.country,
        "subject": body.subject,
        "body": body.body,
        "received_at": body.received_at or now_iso(),
    }
    inquiry = service.ingest(record, detail="渠道接入：新建询盘")
    return ok(_payload(inquiry), message="created")


@router.get("/{inquiry_id}", summary="询盘详情（含处置时间线）")
def get_inquiry(inquiry_id: str, service: InquiryService = Depends(get_service)) -> dict:
    inquiry = service.get(inquiry_id)
    events = service.events(inquiry_id, limit=100)
    return ok(
        {
            "inquiry": _payload(inquiry),
            "events": [
                {"id": e.id, "action": e.action, "actor": e.actor, "detail": e.detail, "at": e.at}
                for e in events
            ],
        }
    )


@router.put("/{inquiry_id}/draft", summary="保存销售修改后的草稿")
def save_draft(
    inquiry_id: str, body: SaveDraftRequest, service: InquiryService = Depends(get_service)
) -> dict:
    return ok(_payload(service.save_draft(inquiry_id, body.text)))


@router.post("/{inquiry_id}/approve", summary="确认发送（演示环境为模拟发送）")
def approve(
    inquiry_id: str,
    body: ApproveRequest | None = None,
    service: InquiryService = Depends(get_service),
) -> dict:
    text = body.text if body else None
    return ok(_payload(service.approve(inquiry_id, text)))


@router.post("/{inquiry_id}/reject", summary="标记无需跟进")
def reject(
    inquiry_id: str, body: RejectRequest | None = None, service: InquiryService = Depends(get_service)
) -> dict:
    reason = body.reason if body else "人工判定无需跟进"
    return ok(_payload(service.reject(inquiry_id, reason)))


@router.post("/{inquiry_id}/escalate", summary="转人工处理")
def escalate(
    inquiry_id: str, body: EscalateRequest | None = None, service: InquiryService = Depends(get_service)
) -> dict:
    note = body.note if body else "转人工处理"
    return ok(_payload(service.escalate(inquiry_id, note)))


@router.post("/{inquiry_id}/regenerate", summary="重新生成草稿")
def regenerate(inquiry_id: str, service: InquiryService = Depends(get_service)) -> dict:
    return ok(_payload(service.regenerate(inquiry_id)))


@router.post("/actions/simulate", summary="模拟一条新询盘（演示）")
def simulate(service: InquiryService = Depends(get_service)) -> dict:
    return ok(_payload(service.simulate()), message="simulated")
