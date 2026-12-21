"""领域模型：持久化实体、审计事件、分页与领域内数据结构。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, TypedDict

from . import constants


@dataclass(slots=True)
class Inquiry:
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
    score: float
    route: str
    summary: str
    status: str
    created_at: str
    updated_at: str
    labels: dict[str, Any] = field(default_factory=dict)
    crm: dict[str, Any] = field(default_factory=dict)
    tags: list[str] = field(default_factory=list)
    fields: dict[str, Any] = field(default_factory=dict)
    breakdown: list[dict[str, Any]] = field(default_factory=list)
    reasons: list[str] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)
    draft: str | None = None
    draft_source: str = "template"
    draft_notes: list[str] = field(default_factory=list)
    final_text: str = ""
    simulated: bool = False

    @property
    def status_label(self) -> str:
        return constants.STATUS_LABELS.get(self.status, self.status)

    @property
    def grade_label(self) -> str:
        return constants.GRADE_LABELS.get(self.grade, self.grade)

    @property
    def route_label(self) -> str:
        return constants.ROUTE_LABELS.get(self.route, self.route)


@dataclass(slots=True)
class Event:
    id: int
    inquiry_id: str
    action: str
    actor: str
    detail: str
    at: str


@dataclass(slots=True)
class Page:
    items: list[Inquiry]
    total: int
    page: int
    page_size: int

    @property
    def pages(self) -> int:
        if self.page_size <= 0:
            return 0
        return (self.total + self.page_size - 1) // self.page_size


class Signals(TypedDict, total=False):
    role: bool
    scale: bool
    urgency: bool
    application: bool
    quote: bool


class Analysis(TypedDict, total=False):
    language: str
    products: list[str]
    product_names: list[str]
    adjacent: bool
    unrelated: bool
    generic: bool
    quantity: int | None
    quantity_evidence: str | None
    certs: list[str]
    country: str
    country_evidence: str
    incoterm: str
    payment: str
    specs: dict[str, str]
    route: str
    intent: str
    signals: Signals
    email_domain: str
    disposable: bool
    free_mail: bool


class ScoreBreakdown(TypedDict):
    key: str
    points: float
    max: int
    reason: str


class ScoreResult(TypedDict, total=False):
    score: float
    grade: str
    route: str
    breakdown: list[ScoreBreakdown]
    reasons: list[str]
    missing: list[str]
    tags: list[str]
    summary: str


class DraftResult(TypedDict, total=False):
    text: str | None
    language: str
    source: str
    warnings: list[str]
    notes: list[str]
