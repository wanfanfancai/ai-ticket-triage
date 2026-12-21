"""持久层测试：筛选、搜索、统计与清空。"""

from __future__ import annotations


def test_search_and_channel_filter(container) -> None:
    container.service.seed()
    repo = container.repo

    hits = repo.list(q="Nordlicht")
    assert hits.total == 1 and hits.items[0].company == "Nordlicht Industriebeleuchtung GmbH"

    alibaba = repo.list(channel="alibaba")
    assert alibaba.total == 2
    assert all(row.channel == "alibaba" for row in alibaba.items)


def test_stats(container) -> None:
    container.service.seed()
    stats = container.repo.stats()
    assert stats["total"] == 28
    assert sum(stats["by_grade"].values()) == 28
    assert stats["by_grade"]["A"] == 8
    assert stats["pending"] == 28
    assert stats["handled"] == 0


def test_clear_is_idempotent(container) -> None:
    container.service.seed()
    container.repo.clear()
    assert container.repo.count() == 0
    container.repo.clear()
    assert container.repo.count() == 0
