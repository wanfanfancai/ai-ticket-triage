"""数据库 ORM 模型（仅基础设施层使用，不泄漏到领域/API）。"""

from __future__ import annotations

from sqlalchemy import Boolean, Float, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class InquiryORM(Base):
    __tablename__ = "inquiries"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    channel: Mapped[str] = mapped_column(String(16), default="email")
    received_at: Mapped[str] = mapped_column(String(40))
    from_name: Mapped[str] = mapped_column(String(120), default="")
    from_email: Mapped[str] = mapped_column(String(255), default="")
    company: Mapped[str] = mapped_column(String(255), default="")
    country: Mapped[str] = mapped_column(String(80), default="")
    subject: Mapped[str] = mapped_column(String(500), default="")
    body: Mapped[str] = mapped_column(Text, default="")
    language: Mapped[str] = mapped_column(String(16), default="en")
    intent: Mapped[str] = mapped_column(String(32), default="price")
    grade: Mapped[str] = mapped_column(String(1), default="C", index=True)
    score: Mapped[float] = mapped_column(Float, default=0)
    route: Mapped[str] = mapped_column(String(32), default="normal")
    summary: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(16), default="pending", index=True)
    labels_json: Mapped[str] = mapped_column(Text, default="{}")
    crm_json: Mapped[str] = mapped_column(Text, default="{}")
    tags_json: Mapped[str] = mapped_column(Text, default="[]")
    fields_json: Mapped[str] = mapped_column(Text, default="{}")
    breakdown_json: Mapped[str] = mapped_column(Text, default="{}")
    reasons_json: Mapped[str] = mapped_column(Text, default="[]")
    missing_json: Mapped[str] = mapped_column(Text, default="[]")
    draft: Mapped[str] = mapped_column(Text, default="")
    draft_source: Mapped[str] = mapped_column(String(16), default="template")
    draft_notes_json: Mapped[str] = mapped_column(Text, default="[]")
    final_text: Mapped[str] = mapped_column(Text, default="")
    simulated: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[str] = mapped_column(String(40))
    updated_at: Mapped[str] = mapped_column(String(40))


class EventORM(Base):
    __tablename__ = "events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    inquiry_id: Mapped[str] = mapped_column(String(64), index=True)
    action: Mapped[str] = mapped_column(String(32))
    actor: Mapped[str] = mapped_column(String(32), default="系统")
    detail: Mapped[str] = mapped_column(Text, default="")
    at: Mapped[str] = mapped_column(String(40))
