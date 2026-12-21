"""分级评分：六维打分 + 硬规则覆盖 + 可解释理由。

每个维度返回 (得分, 满分, 理由, 缺失项)，最终写入 0-100 分与 A/B/C/D 等级。
规则都收敛在 constants.py，业务代码不写魔法数字。
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from . import constants


def _fmt_qty(qty: int | None) -> str:
    return f"{qty:,}" if isinstance(qty, int) else ""


def score_demand(a: dict[str, Any]) -> tuple[float, int, str, list[str]]:
    if a["adjacent"]:
        return 14, 30, "邻近品类（太阳能路灯/驱动等），需工程评估（14/30）", []
    if a["products"]:
        names = "、".join(a["product_names"])
        return 30, 30, f"主营产品匹配：{names}（30/30）", []
    if a["generic"]:
        return 15, 30, "只提到泛泛的“LED 灯”，未指明型号（15/30）", ["具体产品型号"]
    if a["unrelated"]:
        return 0, 30, "询盘产品不在经营范围（0/30）", []
    return 0, 30, "未识别到产品需求（0/30）", ["具体产品型号"]


def score_capability(a: dict[str, Any], record: Mapping[str, Any]) -> tuple[float, int, str, list[str]]:
    pts = 0.0
    reasons: list[str] = []
    company = (record.get("company") or "").strip()
    has_email = bool(a["email_domain"])

    if company and has_email and not a["free_mail"]:
        pts += 6
        reasons.append("公司邮箱")
    elif company and has_email and a["free_mail"]:
        pts += 3
        reasons.append("公司名 + 免费邮箱")
    elif company:
        pts += 3
        reasons.append("仅公司名")
    elif has_email:
        pts += 1
        reasons.append("个人邮箱")

    if a["signals"]["role"]:
        pts += 5
        reasons.append("采购/技术角色")
    if a["signals"]["scale"]:
        pts += 4
        reasons.append("规模化采购信号")

    qty = a["quantity"]
    if qty:
        if qty >= 2000:
            pts += 5
        elif qty >= 500:
            pts += 4
        elif qty >= 100:
            pts += 3
        elif qty >= 50:
            pts += 2
        else:
            pts += 1
        reasons.append(f"数量 {_fmt_qty(qty)} pcs")

    pts = min(pts, 20)
    detail = " + ".join(reasons) if reasons else "缺少身份与规模信息"
    return pts, 20, f"采购能力：{detail}（{pts:g}/20）", []


def score_info(a: dict[str, Any], record: Mapping[str, Any]) -> tuple[float, int, str, list[str]]:
    items: list[str] = []
    missing: list[str] = []
    specs = a["specs"]
    body_low = (record.get("body") or "").lower()

    if specs["watt"] or specs["cct"] or specs["size"] or "same specification" in body_low:
        items.append("规格")
    else:
        missing.append("具体规格（功率/尺寸/色温）")

    if a["quantity"]:
        items.append("数量")
    else:
        missing.append("采购数量")

    if a["country"]:
        items.append("目的国")
    else:
        missing.append("目的国/交货地")

    if a["certs"]:
        items.append("认证")
    else:
        required = constants.MARKET_CERT.get(a["country"], "")
        if required:
            missing.append(f"目标市场认证（{required}）")

    if a["incoterm"] or "deliver" in body_low:
        items.append("交货条款")
    else:
        missing.append("交货地点与贸易条款（FOB/CIF）")

    if a["signals"]["application"]:
        items.append("应用场景")
    else:
        missing.append("使用场景/项目类型")

    pts = min(len(items) * 2.5, 15)
    detail = f"{len(items)}/6 项关键信息"
    if missing:
        detail += "，缺 " + "、".join(missing[:2])
    return pts, 15, f"信息完整度：{detail}（{pts:g}/15）", missing


def score_market(a: dict[str, Any]) -> tuple[float, int, str, list[str]]:
    base = constants.MARKET_TIER.get(a["country"], constants.DEFAULT_MARKET_SCORE)
    payment_pts = 3
    for keywords, pts in constants.PAYMENT_SCORE:
        if a["payment"] and a["payment"] in keywords:
            payment_pts = pts
            break
    pts = min(base + payment_pts, 15)
    tier = "一级市场" if base >= 10 else ("二级市场" if base >= 7 else "其他市场")
    pay = a["payment"] or "未说明付款方式"
    return pts, 15, f"市场质量：{a['country'] or '未知市场'}（{tier}）+ {pay}（{pts}/15）", []


def score_intent(a: dict[str, Any]) -> tuple[float, int, str, list[str]]:
    pts = 0
    reasons: list[str] = []
    if a["signals"]["quote"]:
        pts += 3
        reasons.append("明确询价")
    if "sample" in (a.get("_text") or "").lower():
        pts += 2
        reasons.append("索样")
    if a["signals"]["urgency"]:
        pts += 2
        reasons.append("交期紧急")
    if a["signals"]["application"] and not a["signals"]["quote"]:
        pts += 1
        reasons.append("有具体项目")
    pts = min(pts, 10)
    detail = " + ".join(reasons) if reasons else "意向不明确"
    return pts, 10, f"意向强度：{detail}（{pts}/10）", []


def score_history(_a: dict[str, Any], record: Mapping[str, Any]) -> tuple[float, int, str, list[str]]:
    crm = record.get("crm") or {}
    pts = 0
    reasons: list[str] = []
    if crm.get("existing_customer"):
        pts += 7
        reasons.append("老客户")
    if crm.get("past_orders"):
        pts += 3
        reasons.append(f"历史订单 {crm['past_orders']} 笔")
    if crm.get("prior_inquiries") and not crm.get("existing_customer"):
        pts += 2
        reasons.append("曾询过价")
    pts = min(pts, 10)
    detail = " + ".join(reasons) if reasons else "无历史记录"
    return pts, 10, f"历史价值：{detail}（{pts}/10）", []


def grade_for(score: float) -> str:
    if score >= 75:
        return "A"
    if score >= 50:
        return "B"
    if score >= 25:
        return "C"
    return "D"


def score(record: Mapping[str, Any], analysis: dict[str, Any]) -> dict[str, Any]:
    a = dict(analysis)
    a["_text"] = (record.get("subject", "") or "") + "\n" + (record.get("body", "") or "")

    route = a["route"]
    if route in ("spam", "job", "phishing"):
        label = {"spam": "垃圾/推销", "job": "求职", "phishing": "钓鱼/收款变更"}[route]
        return {
            "score": 3,
            "grade": "D",
            "route": route,
            "breakdown": [],
            "reasons": [f"风险类型：{label}，不进入销售流程"],
            "missing": [],
            "tags": ["风险"] if route == "phishing" else [],
            "summary": f"{label}：{record.get('subject') or (record.get('body') or '')[:40]}",
        }

    parts = [
        score_demand(a),
        score_capability(a, record),
        score_info(a, record),
        score_market(a),
        score_intent(a),
        score_history(a, record),
    ]
    keys = ["demand", "capability", "info", "market", "intent", "history"]
    total = round(sum(p[0] for p in parts), 1)

    breakdown = [
        {"key": k, "points": round(p[0], 1), "max": p[1], "reason": p[2]}
        for k, p in zip(keys, parts, strict=True)
    ]
    reasons = [p[2] for p in parts]
    missing: list[str] = []
    for p in parts:
        for item in p[3]:
            if item not in missing:
                missing.append(item)

    tags: list[str] = []
    qty = a["quantity"]

    # 硬规则一：一次性邮箱 -> 直接 D
    if a["disposable"]:
        return {
            "score": 2, "grade": "D", "route": "spam", "breakdown": breakdown,
            "reasons": ["一次性邮箱（mailinator 等），判定为虚假询盘"] + reasons[:1],
            "missing": [], "tags": ["风险"], "summary": "疑似虚假询盘：一次性邮箱",
        }

    # 硬规则二：非经营范围 -> D
    if total > 0 and parts[0][0] == 0 and route == "sales":
        return {
            "score": 8, "grade": "D", "route": "spam", "breakdown": breakdown,
            "reasons": ["产品不在经营范围，转自动归档"] + reasons[:1],
            "missing": [], "tags": [], "summary": "非目标产品询盘，自动归档",
        }

    grade = grade_for(total)
    adjustment: list[str] = []

    # 硬规则三：信息严重不足（无数量、无公司）
    if parts[0][0] == 30 and not qty and not (record.get("company") or "").strip():
        total = max(0, total - constants.NO_INFO_PENALTY)
        grade = max(grade, "C", key=lambda g: "ABCD".index(g))
        adjustment.append("信息严重不足（无数量、无公司），降为 C 并要求补充")

    # 硬规则四：小单（<50）转标准资料回复
    if parts[0][0] == 30 and qty and qty < constants.SMALL_ORDER_QTY:
        total = max(0, total - constants.SMALL_ORDER_PENALTY)
        grade = max(grade, "C", key=lambda g: "ABCD".index(g))
        adjustment.append(f"数量 {qty} pcs 低于起订量，降为 C")

    # 硬规则五：老客户不低于 B
    if (record.get("crm") or {}).get("existing_customer") and grade == "D":
        grade = "B"
        tags.append("老客户")

    if qty and qty >= constants.BIG_ORDER_QTY:
        tags.append("大单")
    if a["signals"]["scale"] and parts[0][0] == 30:
        tags.append("规模化")
    if route == "complaint":
        tags.append("客诉")
    if qty and qty < constants.SMALL_ORDER_QTY and parts[0][0] == 30:
        tags.append("小单")
    if not qty:
        tags.append("待补信息")
    if a["country"] in ("Germany", "Netherlands", "France", "United Kingdom", "United States", "Canada", "Australia"):
        tags.append("重点市场")

    return {
        "score": round(total, 1),
        "grade": grade,
        "route": route,
        "breakdown": breakdown,
        "reasons": reasons + adjustment,
        "missing": missing,
        "tags": tags,
        "summary": _summary(record, a),
    }


def _summary(record: Mapping[str, Any], a: dict[str, Any]) -> str:
    bits: list[str] = []
    if a["country"]:
        bits.append(a["country"])
    if a["product_names"]:
        bits.append("、".join(a["product_names"]))
    elif a["adjacent"]:
        bits.append("邻近品类")
    if a["quantity"]:
        bits.append(f"{_fmt_qty(a['quantity'])} pcs")
    if a["certs"]:
        bits.append("/".join(a["certs"][:3]))
    if a["incoterm"]:
        bits.append(a["incoterm"])
    if not bits:
        return (record.get("subject") or (record.get("body") or "")[:30]).strip()
    return "，".join(bits)
