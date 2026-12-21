"""SQLAlchemy 仓储实现：把 ORM 行映射为领域实体。"""

from __future__ import annotations

import json
from typing import Any

from sqlalchemy import func, or_, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from ..domain import constants
from ..domain.models import Event, Inquiry, Page
from ..errors import ConflictError
from .models import EventORM, InquiryORM

GRADE_ORDER = ["A", "B", "C", "D"]
STATUS_ORDER = ["pending", "approved", "escalated", "rejected"]
CHANNEL_ORDER = list(constants.CHANNELS)


def _loads(raw: str, default: Any) -> Any:
    try:
        return json.loads(raw) if raw else default
    except json.JSONDecodeError:
        return default


def _to_domain(row: InquiryORM) -> Inquiry:
    return Inquiry(
        id=row.id,
        channel=row.channel,
        received_at=row.received_at,
        from_name=row.from_name,
        from_email=row.from_email,
        company=row.company,
        country=row.country,
        subject=row.subject,
        body=row.body,
        labels=_loads(row.labels_json, {}),
        crm=_loads(row.crm_json, {}),
        language=row.language,
        intent=row.intent,
        grade=row.grade,
        score=row.score,
        route=row.route,
        tags=_loads(row.tags_json, []),
        summary=row.summary,
        fields=_loads(row.fields_json, {}),
        breakdown=_loads(row.breakdown_json, {}),
        reasons=_loads(row.reasons_json, []),
        missing=_loads(row.missing_json, []),
        draft=row.draft,
        draft_source=row.draft_source,
        draft_notes=_loads(row.draft_notes_json, []),
        status=row.status,
        final_text=row.final_text,
        simulated=row.simulated,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


class SqlAlchemyInquiryRepository:
    def __init__(self, session_factory: sessionmaker[Session]):
        self._factory = session_factory

    def add(self, inquiry: Inquiry) -> None:
        row = InquiryORM(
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
            score=inquiry.score,
            route=inquiry.route,
            summary=inquiry.summary,
            status=inquiry.status,
            labels_json=json.dumps(inquiry.labels, ensure_ascii=False),
            crm_json=json.dumps(inquiry.crm, ensure_ascii=False),
            tags_json=json.dumps(inquiry.tags, ensure_ascii=False),
            fields_json=json.dumps(inquiry.fields, ensure_ascii=False),
            breakdown_json=json.dumps(inquiry.breakdown, ensure_ascii=False),
            reasons_json=json.dumps(inquiry.reasons, ensure_ascii=False),
            missing_json=json.dumps(inquiry.missing, ensure_ascii=False),
            draft=inquiry.draft,
            draft_source=inquiry.draft_source,
            draft_notes_json=json.dumps(inquiry.draft_notes, ensure_ascii=False),
            final_text=inquiry.final_text,
            simulated=inquiry.simulated,
            created_at=inquiry.created_at,
            updated_at=inquiry.updated_at,
        )
        with self._factory() as session:
            session.add(row)
            try:
                session.commit()
            except IntegrityError as exc:
                session.rollback()
                raise ConflictError(f"询盘 {inquiry.id} 已存在") from exc

    def get(self, inquiry_id: str) -> Inquiry | None:
        with self._factory() as session:
            row = session.get(InquiryORM, inquiry_id)
            return _to_domain(row) if row else None

    def list(
        self,
        *,
        grade: str | None = None,
        status: str | None = None,
        channel: str | None = None,
        q: str = "",
        page: int = 1,
        page_size: int = 50,
        simulated: bool | None = None,
    ) -> Page:
        stmt = select(InquiryORM)
        if grade:
            stmt = stmt.where(InquiryORM.grade == grade)
        if status:
            stmt = stmt.where(InquiryORM.status == status)
        if channel:
            stmt = stmt.where(InquiryORM.channel == channel)
        if simulated is not None:
            stmt = stmt.where(InquiryORM.simulated.is_(simulated))
        if q:
            like = f"%{q}%"
            stmt = stmt.where(
                or_(
                    InquiryORM.id.ilike(like),
                    InquiryORM.company.ilike(like),
                    InquiryORM.subject.ilike(like),
                    InquiryORM.from_email.ilike(like),
                    InquiryORM.from_name.ilike(like),
                )
            )
        with self._factory() as session:
            total = session.scalar(select(func.count()).select_from(stmt.subquery())) or 0
            rows = session.scalars(
                stmt.order_by(InquiryORM.received_at.desc(), InquiryORM.id.desc())
                .offset((page - 1) * page_size)
                .limit(page_size)
            ).all()
        return Page(
            items=[_to_domain(r) for r in rows], total=int(total), page=page, page_size=page_size
        )

    def update(self, inquiry_id: str, **fields: Any) -> Inquiry | None:
        with self._factory() as session:
            row = session.get(InquiryORM, inquiry_id)
            if not row:
                return None
            for key, value in fields.items():
                if key in ("labels", "crm", "tags", "fields", "breakdown", "reasons", "draft_notes"):
                    setattr(row, f"{key}_json", json.dumps(value, ensure_ascii=False))
                elif hasattr(row, key):
                    setattr(row, key, value)
            from ..application.services import now_iso

            row.updated_at = now_iso()
            session.commit()
            return _to_domain(row)

    def add_event(self, inquiry_id: str, action: str, detail: str, actor: str) -> None:
        with self._factory() as session:
            session.add(
                EventORM(
                    inquiry_id=inquiry_id,
                    action=action,
                    actor=actor,
                    detail=detail,
                    at=now_iso_safe(),
                )
            )
            session.commit()

    def events(self, inquiry_id: str | None = None, limit: int = 50) -> list[Event]:
        stmt = select(EventORM)
        if inquiry_id:
            stmt = stmt.where(EventORM.inquiry_id == inquiry_id)
        with self._factory() as session:
            rows = session.scalars(stmt.order_by(EventORM.id.desc()).limit(limit)).all()
        return [
            Event(id=r.id, inquiry_id=r.inquiry_id, action=r.action, actor=r.actor, detail=r.detail, at=r.at)
            for r in rows
        ]

    def stats(self) -> dict[str, Any]:
        with self._factory() as session:
            rows = session.scalars(select(InquiryORM)).all()
        by_grade = {g: 0 for g in GRADE_ORDER}
        by_status = {s: 0 for s in STATUS_ORDER}
        by_channel = {c: 0 for c in CHANNEL_ORDER}
        handled = 0
        saved = 0
        scores: list[int] = []
        for r in rows:
            by_grade[r.grade] = by_grade.get(r.grade, 0) + 1
            by_status[r.status] = by_status.get(r.status, 0) + 1
            by_channel[r.channel] = by_channel.get(r.channel, 0) + 1
            scores.append(r.score)
            if r.grade in ("A", "B", "C") and r.status in ("approved", "escalated"):
                handled += 1
                saved += 12 + (5 if r.grade == "A" else 0)
        return {
            "total": len(rows),
            "by_grade": by_grade,
            "by_status": by_status,
            "by_channel": by_channel,
            "pending": by_status.get("pending", 0),
            "handled": handled,
            "saved_minutes": saved,
            "avg_score": round(sum(scores) / len(scores), 1) if scores else 0,
        }

    def count(self) -> int:
        with self._factory() as session:
            return int(session.scalar(select(func.count()).select_from(InquiryORM)) or 0)

    def clear(self) -> None:
        with self._factory() as session:
            session.query(EventORM).delete()
            session.query(InquiryORM).delete()
            session.commit()

    def ping(self) -> bool:
        try:
            with self._factory() as session:
                session.execute(text("SELECT 1"))
            return True
        except Exception:
            return False


def now_iso_safe() -> str:
    from ..application.services import now_iso

    return now_iso()
