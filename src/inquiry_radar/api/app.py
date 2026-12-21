"""FastAPI 应用工厂：只负责装配，不写业务逻辑。"""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import APIRouter, Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from ..bootstrap import build_container
from ..config import Settings, get_settings
from ..logging_conf import configure_logging, get_logger
from .deps import require_api_key
from .handlers import register_exception_handlers
from .middleware import RequestContextMiddleware
from .routers import dashboard, evaluation, events, inquiries, meta

logger = get_logger(__name__)

DESCRIPTION = """
外贸询盘自动分级与回复 Agent 的 HTTP API。

- **分层**：domain（规则纯函数）→ application（用例编排）→ infrastructure（SQLAlchemy/LLM）→ api（FastAPI）
- **响应契约**：统一 `{code, message, data, request_id}` 信封；错误使用 HTTP 状态码 + `code`
- **审计**：所有状态变更写入 events 表（谁、何时、做了什么）
- **安全**：设置 `INQUIRY_API_KEY` 后所有 /api/v1 接口要求 `X-API-Key`
""".strip()

TAGS_METADATA = [
    {"name": "system", "description": "健康检查与运行信息"},
    {"name": "inquiries", "description": "询盘接入、列表、详情与人工处置"},
    {"name": "dashboard", "description": "工作台汇总"},
    {"name": "events", "description": "审计事件流"},
    {"name": "evaluation", "description": "分级一致率评估"},
]


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    configure_logging(level=settings.log_level, json_output=settings.log_json)
    container = build_container(settings)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        logger.info("启动 %s v%s（env=%s）", settings.app_name, settings.app_version, settings.environment)
        yield
        container.close()
        logger.info("已停止")

    app = FastAPI(
        title="Inquiry Radar API",
        version=settings.app_version,
        description=DESCRIPTION,
        openapi_tags=TAGS_METADATA,
        lifespan=lifespan,
    )
    app.state.container = container
    app.state.settings = settings

    app.add_middleware(RequestContextMiddleware)
    if settings.cors_origin_list:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_origin_list,
            allow_methods=["GET", "POST", "PUT", "OPTIONS"],
            allow_headers=["*"],
            expose_headers=["X-Request-ID"],
        )
    register_exception_handlers(app)

    api = APIRouter(prefix=settings.api_prefix, dependencies=[Depends(require_api_key)])
    for module in (dashboard, inquiries, events, evaluation):
        api.include_router(module.router)
    api.include_router(meta.protected_router)
    app.include_router(api)

    public = APIRouter(prefix=settings.api_prefix)
    public.include_router(meta.router)
    app.include_router(public)

    if settings.web_dir.is_dir():
        app.mount("/", StaticFiles(directory=settings.web_dir, html=True), name="web")
        logger.info("静态前端已挂载：%s", settings.web_dir)
    return app
