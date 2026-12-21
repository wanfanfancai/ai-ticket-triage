"""启动种子数据：从样例 JSON 导入 28 条演示询盘。"""

from __future__ import annotations

from ..application.ports import SampleProvider
from ..application.services import InquiryService


def seed_database(service: InquiryService, samples: SampleProvider, *, force: bool = False) -> int:
    records = samples.load()
    if service.repo.count() and not force:
        return 0
    if force:
        service.repo.clear()
    for record in records:
        service.ingest(record)
    return len(records)
