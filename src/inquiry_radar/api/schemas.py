"""Pydantic 请求/响应模型（API 契约层）。"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

from ..domain.models import Event, Inquiry


class InquiryCreate(BaseModel):
    """渠道接入（Webhook/手工录入）请求体。"""

    channel: str = Field(default="website", pattern="^(email|alibaba|website|whatsapp|wechat)$")
    from_name: str = Field(default="", max_length=120)
    from_email: str = Field(default="", max_length=255)
    company: str = Field(default="", max_length=255)
    country: str = Field(default="", max_length=80)
    subject: str = Field(default="", max_length=500)
    body: str = Field(min_length=1, max_length=100000)
    received_at: str | None = None


class SaveDraftRequest(BaseModel):
    text: str = Field(min_length=1, max_length=20000)


class ApproveRequest(BaseModel):
    text: str | None = Field(default=None, max_length=20000)


class RejectRequest(BaseModel):
    reason: str = Field(default="人工判定无需跟进", max_length=200)


class EscalateRequest(BaseModel):
    note: str = Field(default="转人工处理", max_length=200)


class InquiryOut(BaseModel):
    id: str
    channel: str
    received_at: str
    from_name: str
    from_email: str
    company: str
    country: str
    subject: str
    body: str
    language: str
    intent: str
    grade: str
    grade_label: str
    score: float
    route: str
    route_label: str
    status: str
    status_label: str
    summary: str
    tags: list[str]
    fields: dict[str, Any]
    breakdown: list[dict[str, Any]]
    reasons: list[str]
    missing: list[str]
    draft: str
    draft_source: str
    draft_notes: list[str]
    final_text: str
    simulated: bool
    labels: dict[str, Any]
    crm: dict[str, Any]
    created_at: str
    updated_at: str

    @classmethod
    def from_domain(cls, inquiry: Inquiry) -> InquiryOut:
        return cls(
            id=inquiry.id,
            channel=inquiry.channel,
            received_at=inquiry.received_at,
            from_name=inquiry.from_name,
            from_email=inquiry.from_email,
            company=inquiry.company,
            country=inquiry.country,
            subject=inquiry.subject,
            body=inquiry.body,
            language=inquiry.language,
            intent=inquiry.intent,
            grade=inquiry.grade,
            grade_label=inquiry.grade_label,
            score=inquiry.score,
            route=inquiry.route,
            route_label=inquiry.route_label,
            status=inquiry.status,
            status_label=inquiry.status_label,
            summary=inquiry.summary,
            tags=inquiry.tags,
            fields=inquiry.fields,
            breakdown=inquiry.breakdown,
            reasons=inquiry.reasons,
            missing=inquiry.missing,
            draft=inquiry.draft,
            draft_source=inquiry.draft_source,
            draft_notes=inquiry.draft_notes,
            final_text=inquiry.final_text,
            simulated=inquiry.simulated,
            labels=inquiry.labels,
            crm=inquiry.crm,
            created_at=inquiry.created_at,
            updated_at=inquiry.updated_at,
        )


class EventOut(BaseModel):
    id: int
    inquiry_id: str
    action: str
    actor: str
    detail: str
    at: str

    @classmethod
    def from_domain(cls, event: Event) -> EventOut:
        return cls(**event.__dict__)


class PageOut(BaseModel):
    items: list[InquiryOut]
    total: int
    page: int
    page_size: int
    pages: int
