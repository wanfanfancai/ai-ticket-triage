"""应用层端口（依赖倒置）：领域/应用只依赖这些 Protocol，基础设施负责实现。"""

from __future__ import annotations

from typing import Any, Protocol

from ..domain.models import Event, Inquiry, Page


class InquiryRepository(Protocol):
    def add(self, inquiry: Inquiry) -> None: ...

    def get(self, inquiry_id: str) -> Inquiry | None: ...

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
    ) -> Page: ...

    def update(self, inquiry_id: str, **fields: Any) -> Inquiry | None: ...

    def add_event(self, inquiry_id: str, action: str, detail: str, actor: str) -> None: ...

    def events(self, inquiry_id: str | None = None, limit: int = 50) -> list[Event]: ...

    def stats(self) -> dict[str, Any]: ...

    def count(self) -> int: ...

    def clear(self) -> None: ...

    def ping(self) -> bool: ...


class SampleProvider(Protocol):
    def load(self) -> list[dict[str, Any]]: ...
