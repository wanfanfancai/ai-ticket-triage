"""LLM 草稿生成适配器（OpenAI 兼容 /chat/completions）。

LLM 未配置或调用失败时返回 None，由领域层回退到模板草稿。
"""

from __future__ import annotations

import json
import urllib.request
from typing import Any

from ..config import Settings
from ..logging_conf import get_logger

logger = get_logger(__name__)

SYSTEM_PROMPT = (
    "你是外贸工厂的资深销售，用客户母语写一封简短、专业、克制的英文/多语种询盘回复。"
    "只基于给定事实，不编造价格、认证或交期；未提供的信息用一句礼貌的话说明稍后确认。"
    "不超过 140 词，称呼客户姓名或公司，结尾署名 Brand Horizon 外贸部。只输出邮件正文。"
)


class HttpDraftGenerator:
    """调用 OpenAI 兼容接口生成草稿；协议与领域层 DraftGenerator 一致。"""

    def __init__(self, base_url: str, api_key: str, model: str, timeout: float = 20.0):
        self.base_url = base_url
        self.api_key = api_key
        self.model = model
        self.timeout = timeout

    def generate(self, record: dict[str, Any], analysis: dict[str, Any], result: dict[str, Any]) -> str | None:
        fields = analysis.get("fields", {})
        prompt = (
            f"客户：{record.get('company') or '（未提供公司）'}（{record.get('country') or analysis.get('country') or '未知市场'}）\n"
            f"语言：{analysis.get('language')}\n"
            f"原询盘主题：{record.get('subject', '')}\n"
            f"原询盘正文：\n{record.get('body', '')[:3000]}\n\n"
            f"提取事实：产品={fields.get('products') or '未识别'}；年采购量={fields.get('quantity')}；"
            f"认证={fields.get('certificates') or '未提及'}；付款={fields.get('terms') or '未提及'}；"
            f"设备序号={fields.get('equipment_serial') or '无'}\n"
            f"分级：{result.get('grade')} 级（{result.get('score')} 分），路由={result.get('route')}\n"
            f"草稿要点：{result.get('summary', '')}"
        )
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.4,
            "max_tokens": 500,
        }
        url = self.base_url.rstrip("/")
        if not url.endswith("/chat/completions"):
            url += "/chat/completions"
        request = urllib.request.Request(
            url,
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            content = (data["choices"][0]["message"]["content"] or "").strip()
            return content or None
        except Exception as exc:  # noqa: BLE001 - 外部依赖失败必须降级
            logger.warning("LLM 草稿生成失败，回退模板: %s", exc)
            return None


def build_llm(settings: Settings) -> HttpDraftGenerator | None:
    if not settings.llm_base_url:
        return None
    return HttpDraftGenerator(
        base_url=settings.llm_base_url,
        api_key=settings.llm_api_key,
        model=settings.llm_model,
        timeout=settings.llm_timeout_seconds,
    )
