"""应用服务：编排“接入 → 抽取 → 分级 → 草稿 → 审核 → 审计”用例。

只依赖端口（Protocol）与领域纯函数，不感知 HTTP/数据库实现。
"""

from __future__ import annotations

import random
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from ..domain import drafting, evaluation, extraction, scoring
from ..domain.models import Inquiry, Page
from ..errors import ConflictError, NotFoundError
from .ports import InquiryRepository, SampleProvider

ACTOR_SYSTEM = "系统"
ACTOR_SALES = "销售"


def now_iso() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


class JsonSampleProvider:
    """从 JSON 文件读取演示样本（基础设施实现，放在这里避免额外文件）。"""

    def __init__(self, path: Path):
        self.path = path
        self._cache: list[dict[str, Any]] | None = None

    def load(self) -> list[dict[str, Any]]:
        if self._cache is None:
            import json

            self._cache = json.loads(self.path.read_text(encoding="utf-8"))
        return self._cache


class InquiryService:
    def __init__(
        self,
        repo: InquiryRepository,
        samples: SampleProvider,
        draft_generator: drafting.DraftGenerator | None = None,
    ):
        self.repo = repo
        self.samples = samples
        self.draft_generator = draft_generator

    # ---------- 核心用例 ----------
    def process(self, record: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
        analysis = extraction.analyze(record)
        result = scoring.score(record, analysis)
        draft = drafting.build_draft(record, analysis, result, self.draft_generator)
        return analysis, result, draft

    def _build(self, record: dict[str, Any], *, simulated: bool) -> Inquiry:
        analysis, result, draft = self.process(record)
        notes = list(draft["notes"])
        if draft["warnings"]:
            notes.append("护栏检查：" + "、".join(draft["warnings"]) + "（违规内容已拦截，未进入草稿）")
        ts = now_iso()
        return Inquiry(
            id=record.get("id") or f"INQ-{uuid.uuid4().hex[:8].upper()}",
            channel=record.get("channel", "email"),
            received_at=record.get("received_at", ts),
            from_name=record.get("from_name", ""),
            from_email=record.get("from_email", ""),
            company=record.get("company", ""),
            country=record.get("country", "") or analysis["country"],
            subject=record.get("subject", ""),
            body=record.get("body", ""),
            labels=record.get("labels", {}) or {},
            crm=record.get("crm", {}) or {},
            language=analysis["language"],
            intent=analysis["intent"],
            grade=result["grade"],
            score=result["score"],
            route=result["route"],
            tags=result["tags"],
            summary=result["summary"],
            fields=analysis,
            breakdown=result["breakdown"],
            reasons=result["reasons"],
            missing=result["missing"],
            draft=draft["text"] or "",
            draft_source=draft["source"],
            draft_notes=notes,
            status="pending",
            final_text="",
            simulated=simulated,
            created_at=ts,
            updated_at=ts,
        )

    def ingest(
        self,
        record: dict[str, Any],
        *,
        actor: str = ACTOR_SYSTEM,
        detail: str | None = None,
        simulated: bool = False,
    ) -> Inquiry:
        inquiry = self._build(record, simulated=simulated)
        self.repo.add(inquiry)
        self.repo.add_event(
            inquiry.id,
            "ingest",
            detail or f"渠道 {inquiry.channel} 接入，自动分级为 {inquiry.grade}",
            actor,
        )
        return inquiry

    def simulate(self) -> Inquiry:
        pool = [r for r in self.samples.load() if r.get("labels", {}).get("grade") in ("A", "B", "C")]
        named = [r for r in pool if r.get("company")]
        record = dict(random.choice(named or pool))
        stamp = datetime.now().strftime("%H%M%S%f")[:9]
        record["id"] = f"SIM-{stamp}"
        record["received_at"] = now_iso()
        return self.ingest(record, detail="模拟新询盘接入（演示用）", simulated=True)

    def regenerate(self, inquiry_id: str) -> Inquiry:
        row = self._require(inquiry_id)
        if row.status in ("approved", "rejected"):
            raise ConflictError("已处置的询盘不允许重新生成草稿")
        record = self._to_record(row)
        analysis, result, draft = self.process(record)
        notes = list(draft["notes"])
        if draft["warnings"]:
            notes.append("护栏检查：" + "、".join(draft["warnings"]) + "（违规内容已拦截，未进入草稿）")
        updated = self.repo.update(
            inquiry_id,
            grade=result["grade"],
            score=result["score"],
            route=result["route"],
            tags=result["tags"],
            summary=result["summary"],
            fields=analysis,
            breakdown=result["breakdown"],
            reasons=result["reasons"],
            missing=result["missing"],
            draft=draft["text"] or "",
            draft_source=draft["source"],
            draft_notes=notes,
        )
        self.repo.add_event(inquiry_id, "regenerate", "重新生成草稿", ACTOR_SYSTEM)
        return self._require_after(updated, inquiry_id)

    def save_draft(self, inquiry_id: str, text: str) -> Inquiry:
        self._require(inquiry_id)
        updated = self.repo.update(inquiry_id, draft=text, draft_source="human")
        self.repo.add_event(inquiry_id, "edit", "销售修改草稿", ACTOR_SALES)
        return self._require_after(updated, inquiry_id)

    def approve(self, inquiry_id: str, text: str | None = None) -> Inquiry:
        row = self._require(inquiry_id)
        final_text = text if text is not None else (row.draft or "")
        updated = self.repo.update(inquiry_id, status="approved", final_text=final_text)
        self.repo.add_event(inquiry_id, "approve", "确认发送（演示环境为模拟发送）", ACTOR_SALES)
        return self._require_after(updated, inquiry_id)

    def reject(self, inquiry_id: str, reason: str = "人工判定无需跟进") -> Inquiry:
        self._require(inquiry_id)
        updated = self.repo.update(inquiry_id, status="rejected")
        self.repo.add_event(inquiry_id, "reject", reason, ACTOR_SALES)
        return self._require_after(updated, inquiry_id)

    def escalate(self, inquiry_id: str, note: str = "转人工处理") -> Inquiry:
        self._require(inquiry_id)
        updated = self.repo.update(inquiry_id, status="escalated")
        self.repo.add_event(inquiry_id, "escalate", note, ACTOR_SALES)
        return self._require_after(updated, inquiry_id)

    # ---------- 查询 ----------
    def get(self, inquiry_id: str) -> Inquiry:
        return self._require(inquiry_id)

    def list(
        self,
        *,
        grade: str | None = None,
        status: str | None = None,
        channel: str | None = None,
        q: str = "",
        page: int = 1,
        page_size: int = 50,
    ) -> Page:
        return self.repo.list(
            grade=grade, status=status, channel=channel, q=q, page=page, page_size=page_size
        )

    def events(self, inquiry_id: str | None = None, limit: int = 50):
        return self.repo.events(inquiry_id=inquiry_id, limit=limit)

    def dashboard(self) -> dict[str, Any]:
        stats = self.repo.stats()
        rows = self.repo.list(page=1, page_size=5000).items
        top_countries: dict[str, int] = {}
        for r in rows:
            if r.country:
                top_countries[r.country] = top_countries.get(r.country, 0) + 1
        stats["top_countries"] = sorted(top_countries.items(), key=lambda x: -x[1])[:6]
        return stats

    def evaluate(self) -> dict[str, Any]:
        rows = [r for r in self.repo.list(page=1, page_size=10000).items if not r.simulated]
        return evaluation.evaluate(rows)

    def seed(self, force: bool = False) -> int:
        if self.repo.count() and not force:
            return 0
        if force:
            self.repo.clear()
        records = self.samples.load()
        for record in records:
            self.ingest(record)
        return len(records)

    # ---------- 内部 ----------
    def _require(self, inquiry_id: str) -> Inquiry:
        row = self.repo.get(inquiry_id)
        if not row:
            raise NotFoundError(f"询盘 {inquiry_id} 不存在")
        return row

    @staticmethod
    def _require_after(row: Inquiry | None, inquiry_id: str) -> Inquiry:
        if not row:
            raise NotFoundError(f"询盘 {inquiry_id} 不存在")
        return row

    @staticmethod
    def _to_record(row: Inquiry) -> dict[str, Any]:
        return {
            "id": row.id,
            "channel": row.channel,
            "from_name": row.from_name,
            "from_email": row.from_email,
            "company": row.company,
            "country": row.country,
            "subject": row.subject,
            "body": row.body,
            "crm": row.crm or {},
            "received_at": row.received_at,
        }
