"""应用服务测试：入库、审计、状态机与分级一致率。"""

from __future__ import annotations

import pytest

from inquiry_radar.errors import ConflictError, NotFoundError


def test_seed_then_evaluate_reaches_full_agreement(container) -> None:
    service = container.service
    assert service.seed() == 28
    assert container.repo.count() == 28

    evaluation = service.evaluate()
    assert evaluation["agreement"] == 1.0
    assert evaluation["total"] == 28
    assert all(grade["recall"] == 1.0 for grade in evaluation["per_grade"].values())


def test_ingest_writes_audit_event(container) -> None:
    service = container.service
    row = service.ingest(
        {
            "id": None,
            "channel": "website",
            "from_name": "Test",
            "from_email": "test@example.com",
            "company": "Example Ltd",
            "country": "United States",
            "subject": "LED high bay",
            "body": "Please quote 200 pcs LED high bay, UL.",
        },
        actor="测试员",
        detail="API 接入",
    )
    events = service.events(row.id)
    assert events[0].action == "ingest"
    assert row.status == "pending"
    assert service.get(row.id).id == row.id


def test_approve_transitions_and_blocks_regenerate(container) -> None:
    service = container.service
    service.seed()
    row = service.list().items[0]

    service.save_draft(row.id, "手动修改后的草稿")
    assert service.get(row.id).draft_source == "human"

    approved = service.approve(row.id, "Hello, final reply.")
    assert approved.status == "approved"
    assert approved.final_text == "Hello, final reply."
    assert service.events(row.id)[0].action == "approve"

    with pytest.raises(ConflictError):
        service.regenerate(row.id)
    with pytest.raises(NotFoundError):
        service.get("INQ-9999")


def test_reject_and_escalate(container) -> None:
    service = container.service
    service.seed()
    first, second = service.list().items[0], service.list().items[1]
    assert service.reject(first.id, "非目标客户").status == "rejected"
    assert service.escalate(second.id, "需要工程确认规格").status == "escalated"


def test_simulated_inquiries_are_excluded_from_evaluation(container) -> None:
    service = container.service
    service.seed()
    simulated = service.simulate()
    assert simulated.simulated is True
    assert simulated.id.startswith("SIM-")
    assert container.repo.count() == 29
    assert service.evaluate()["total"] == 28


def test_dashboard_aggregates(container) -> None:
    service = container.service
    service.seed()
    data = service.dashboard()
    assert data["total"] == 28
    assert data["pending"] == 28
    assert sum(data["by_channel"].values()) == 28
    assert len(data["top_countries"]) <= 6 and data["top_countries"]
    assert data["avg_score"] > 0
