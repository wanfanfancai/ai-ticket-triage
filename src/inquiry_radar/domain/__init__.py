"""领域层：业务规则与纯函数，不依赖 FastAPI / SQLAlchemy / 网络。"""

from .models import Analysis, DraftResult, Event, Inquiry, Page, ScoreResult

__all__ = ["Analysis", "DraftResult", "Event", "Inquiry", "Page", "ScoreResult"]
