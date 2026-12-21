"""API 层：HTTP 适配（FastAPI）。不包含业务逻辑。"""

from .app import create_app

__all__ = ["create_app"]
