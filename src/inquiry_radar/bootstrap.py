"""组合根：唯二知道“具体实现”的地方（另一个是 CLI 入口）。

创建顺序：配置 → 引擎/建表 → 仓储/适配器 → 应用服务 → 种子数据。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from .application.ports import SampleProvider
from .application.services import InquiryService, JsonSampleProvider
from .config import Settings, get_settings
from .infrastructure.db import init_database, make_engine, make_session_factory, run_migrations
from .infrastructure.llm import HttpDraftGenerator, build_llm
from .infrastructure.repository import SqlAlchemyInquiryRepository
from .infrastructure.seed import seed_database


@dataclass
class Container:
    settings: Settings
    engine: Engine
    session_factory: sessionmaker[Session]
    repo: SqlAlchemyInquiryRepository
    samples: SampleProvider
    llm: HttpDraftGenerator | None
    service: InquiryService

    def close(self) -> None:
        self.engine.dispose()


def build_container(settings: Settings | None = None, *, seed: bool | None = None) -> Container:
    settings = settings or get_settings()
    engine = make_engine(settings)
    if settings.auto_migrate:
        run_migrations(settings)
    else:
        init_database(engine)
    session_factory = make_session_factory(engine)
    repo = SqlAlchemyInquiryRepository(session_factory)
    samples = JsonSampleProvider(settings.seed_file)
    llm = build_llm(settings)
    service = InquiryService(repo, samples, llm)

    should_seed = settings.seed_on_startup if seed is None else seed
    if should_seed:
        seed_database(service, samples)

    return Container(
        settings=settings,
        engine=engine,
        session_factory=session_factory,
        repo=repo,
        samples=samples,
        llm=llm,
        service=service,
    )


def container_health(container: Container) -> dict[str, Any]:
    return {
        "app": container.settings.app_name,
        "version": container.settings.app_version,
        "environment": container.settings.environment,
        "database": container.repo.ping(),
        "llm_backend": bool(container.llm),
    }
