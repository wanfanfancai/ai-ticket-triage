"""pytest 共享夹具：每个用例独立 SQLite 文件 + 迁移建库。"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from inquiry_radar.api.app import create_app  # noqa: E402
from inquiry_radar.bootstrap import build_container  # noqa: E402
from inquiry_radar.config import Settings  # noqa: E402


@pytest.fixture()
def settings(tmp_path: Path) -> Settings:
    return Settings(
        environment="test",
        database_url=f"sqlite:///{tmp_path / 'test.db'}",
        data_dir=tmp_path,
        seed_file=PROJECT_ROOT / "data" / "inquiries.json",
        web_dir=PROJECT_ROOT / "web",
        auto_migrate=True,
        seed_on_startup=False,
        api_key="",
        log_level="WARNING",
        llm_base_url="",
    )


@pytest.fixture()
def container(settings: Settings):
    built = build_container(settings, seed=False)
    yield built
    built.close()


@pytest.fixture()
def client(settings: Settings):
    application = create_app(settings)
    with TestClient(application) as test_client:
        yield test_client
    application.state.container.close()
