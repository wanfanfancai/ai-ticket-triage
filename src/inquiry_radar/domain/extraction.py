"""询盘理解：语言、产品、数量、认证、国家、意图、风险识别。

全部基于可解释规则，不依赖外部模型，离线可跑；后续可以把任意函数替换成
LLM/规则混合实现，不影响上层评分与回复逻辑。
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

from . import constants

WORD = re.compile(r"[a-z0-9\u00c0-\u024f\u0400-\u04ff\u0600-\u06ff\u4e00-\u9fff]+", re.I)

LANG_HINTS = {
    "en": ["the", "and", "we", "need", "please", "price", "quotation", "thank", "hello", "dear", "our", "you"],
    "es": ["somos", "necesitamos", "precio", "cotizar", "gracias", "proyecto", "hola", "pago", "farolas", "licitacion", "senores", "pueden"],
    "pt": ["somos", "precisamos", "preco", "obrigado", "ola", "pagamento", "qual", "paineis", "importadores", "seu"],
    "fr": ["bonjour", "nous", "besoin", "merci", "pouvons", "votre", "conditions", "luminaires", "entrepot"],
    "de": ["wir", "benotigen", "preis", "bitte", "angebot", "und", "fur", "lampen"],
    "it": ["siamo", "bisogno", "preventivo", "grazie", "consegna", "pagamento", "pezzi", "possiamo", "faretti"],
}

COUNTRY_ALIASES = {
    "Germany": ["germany", "deutschland", "alemania", "германия", "german"],
    "United States": ["united states", "usa", "u.s.a", "america", "estados unidos"],
    "United Kingdom": ["united kingdom", "uk", "england", "britain", "reino unido"],
    "Netherlands": ["netherlands", "holland", "nederland", "paises bajos"],
    "France": ["france", "francia", "frankreich"],
    "Spain": ["spain", "espana", "españa", "espagne"],
    "Italy": ["italy", "italia", "italie"],
    "Poland": ["poland", "polska", "polonia"],
    "Australia": ["australia", "australie"],
    "Canada": ["canada"],
    "Saudi Arabia": ["saudi arabia", "ksa", "saudi", "arabia saudita"],
    "United Arab Emirates": ["united arab emirates", "uae", "dubai", "abu dhabi", "emiratos"],
    "Brazil": ["brazil", "brasil"],
    "Russia": ["russia", "rossiya", "russian federation", "россия", "москва", "москве"],
    "India": ["india", "mumbai", "delhi"],
    "Mexico": ["mexico", "méxico"],
    "Vietnam": ["vietnam", "viet nam"],
    "Kenya": ["kenya"],
    "Ghana": ["ghana", "accra"],
    "China": ["china", "中国"],
}

CITY_TO_COUNTRY = {
    "hamburg": "Germany", "rotterdam": "Netherlands", "valencia": "Spain",
    "riyadh": "Saudi Arabia", "toronto": "Canada", "poznan": "Poland",
    "dubai": "United Arab Emirates", "sao paulo": "Brazil", "moscow": "Russia",
    "lyon": "France", "mumbai": "India", "monterrey": "Mexico",
    "ho chi minh": "Vietnam", "manchester": "United Kingdom",
    "sydney": "Australia", "accra": "Ghana", "nairobi": "Kenya",
    "napoli": "Italy", "naples": "Italy",
}

TLD_TO_COUNTRY = {
    "de": "Germany", "nl": "Netherlands", "fr": "France", "es": "Spain",
    "it": "Italy", "pl": "Poland", "au": "Australia", "ca": "Canada",
    "sa": "Saudi Arabia", "ae": "United Arab Emirates", "br": "Brazil",
    "ru": "Russia", "in": "India", "mx": "Mexico", "vn": "Vietnam",
    "ke": "Kenya", "gh": "Ghana", "cn": "China", "uk": "United Kingdom",
    "us": "United States",
}

INCOTERMS = ["FOB", "CIF", "CFR", "EXW", "DDP", "DAP", "FCA", "CPT"]

QUOTE_RE = re.compile(
    r"(quote|quotation|precio|cotizar|cotizacion|preventivo|price|cost|offer|oferta|preco|proforma|цена|цену|报价)",
    re.I,
)


def _contains(text: str, phrase: str) -> bool:
    phrase = phrase.lower().strip()
    if not phrase:
        return False
    if re.fullmatch(r"[a-z0-9 ]+", phrase):
        return re.search(r"(?<![a-z0-9])" + re.escape(phrase) + r"(?![a-z0-9])", text) is not None
    return phrase in text


def detect_language(text: str) -> str:
    sample = text.lower()
    if re.search(r"[\u0600-\u06ff]", sample):
        return "ar"
    if re.search(r"[\u0400-\u04ff]", sample):
        return "ru"
    if re.search(r"[\u4e00-\u9fff]", sample):
        return "zh"
    scores = {lang: sum(1 for w in words if _contains(sample, w)) for lang, words in LANG_HINTS.items()}
    best = max(scores, key=scores.get)
    return best if scores[best] > 0 else "en"


def extract_products(text: str) -> dict[str, Any]:
    low = text.lower()
    matched: list[str] = []
    for key, meta in constants.PRODUCTS.items():
        for alias in meta["aliases"]:
            if alias.lower() in low:
                matched.append(key)
                break
    adjacent = any(a in low for a in constants.ADJACENT_PRODUCTS)
    unrelated = any(u in low for u in constants.UNRELATED_MARKERS) and not matched
    generic = (not matched) and any(g in low for g in constants.GENERIC_MARKERS)
    return {"products": matched, "adjacent": adjacent, "unrelated": unrelated, "generic": generic}


def _iter_numbers(text: str):
    for m in re.finditer(r"\d{1,3}(?:[.,]\d{3})+|\d+", text):
        raw = m.group(0).replace(",", "").replace(".", "")
        try:
            value = int(raw)
        except ValueError:
            continue
        yield m.start(), m.end(), value


def _is_excluded_number(text: str, start: int, end: int) -> bool:
    """排除规格/价格/年份/电话，避免把 150W、5000K、USD 18 当成数量。"""
    before = text[max(0, start - 18):start].lower()
    after = text[end:end + 12].lower()
    head = after.strip()[:1]
    if re.match(r"[a-z]", head) and head not in "pcs" and re.match(r"^(w|k|mm|cm|m|v|a|hz|lx|lm|ip)\b", after.strip()):
        return True
    if re.search(r"(usd|eur|rmb|cny|\$|€|¥|us\$)\s*$", before):
        return True
    if re.search(r"(19|20)\d{2}\s*$", before) and end - start == 4:
        return True
    if text[start:end] in ("20", "24", "48", "60", "90", "100", "150", "200") and head in ("w", "k", "m"):
        return True
    ctx_after = text[end:end + 3].lower()
    return bool(ctx_after.startswith("x") or before[-1:] in ("x", "×"))


def extract_quantity(text: str) -> tuple[int | None, str | None]:
    low = text.lower()
    candidates: list[tuple[int, str]] = []
    unit_pattern = r"(?:pcs|pieces|piece|units|sets|containers?|pallets?|pezzi|piezas|unidades|шт|sht|stk|件|台|个|只|套)"
    for m in re.finditer(r"(\d{1,3}(?:[.,]\d{3})+|\d+)\s*" + unit_pattern, low):
        value = int(m.group(1).replace(",", "").replace(".", ""))
        candidates.append((value, m.group(0).strip()))

    aliases: list[str] = []
    for meta in constants.PRODUCTS.values():
        aliases.extend(meta["aliases"])
    for alias in aliases:
        idx = low.find(alias.lower())
        while idx != -1:
            window_start = max(0, idx - 70)
            prefix = text[window_start:idx]
            nums = list(_iter_numbers(prefix))
            if nums:
                start, end, value = nums[-1]
                abs_start = window_start + start
                abs_end = window_start + end
                if not _is_excluded_number(text, abs_start, abs_end) and value >= 5:
                    candidates.append((value, text[abs_start:idx].strip()))
            idx = low.find(alias.lower(), idx + 1)

    if not candidates:
        return None, None

    cleaned: list[tuple[int, str]] = []
    for value, evidence in candidates:
        pos = low.find(evidence.lower()) if evidence else -1
        before = low[max(0, pos - 25): pos] if pos >= 0 else low
        after = low[pos + len(evidence): pos + len(evidence) + 24] if pos >= 0 else ""
        if re.search(r"(annual|per year|yearly|per month|monthly|all'anno|al ano|por ano|в год|每年|年)", before):
            continue
        if re.search(r"(all'anno|per year|per annum|por año|par an|jährlich|в год|每年)", after):
            continue
        cleaned.append((value, evidence))

    if not cleaned:
        return None, None
    value, evidence = max(cleaned, key=lambda item: item[0])
    return value, evidence


def extract_certs(text: str) -> list[str]:
    upper = text.upper()
    found = []
    for cert in constants.CERTS:
        if re.search(r"(?<![A-Z0-9])" + re.escape(cert.upper()) + r"(?![A-Z0-9])", upper):
            found.append(cert)
    return found


def extract_country(text: str, email: str = "", meta_country: str = "") -> tuple[str, str]:
    if meta_country:
        return meta_country, "表单/渠道字段"
    low = text.lower()
    for city, country in CITY_TO_COUNTRY.items():
        if _contains(low, city):
            return country, f"正文城市：{city}"
    for country, aliases in COUNTRY_ALIASES.items():
        for alias in aliases:
            if _contains(low, alias):
                return country, f"正文：{alias}"
    if email and "@" in email:
        tld = email.rsplit(".", 1)[-1].lower()
        if tld in TLD_TO_COUNTRY:
            return TLD_TO_COUNTRY[tld], f"邮箱域名 .{tld}"
    return "", ""


def extract_terms(text: str) -> tuple[str, str]:
    upper = text.upper()
    incoterm = ""
    for term in INCOTERMS:
        if re.search(r"(?<![A-Z])" + term + r"(?![A-Z])", upper):
            incoterm = term
            break
    low = text.lower()
    payment = ""
    for keywords, _score in constants.PAYMENT_SCORE:
        for kw in keywords:
            if kw in low:
                payment = kw
                break
        if payment:
            break
    return incoterm, payment


def _specs(text: str) -> dict[str, str]:
    low = text.lower()
    watt = re.search(r"(\d{2,3})\s?w\b", low)
    cct = re.search(r"(\d{4})\s?k\b", low)
    size = re.search(r"(\d{2,3}\s?x\s?\d{2,3}|\d{3,4}\s?mm|6\s?inch|2x4|2x2)", low)
    return {
        "watt": watt.group(1) + "W" if watt else "",
        "cct": cct.group(1) + "K" if cct else "",
        "size": size.group(1) if size else "",
    }


def classify_route(text: str, email: str, products: dict[str, Any]) -> tuple[str, str]:
    low = text.lower()
    if any(s in low for s in constants.PHISHING_SIGNALS) or "accounts@" in email.lower():
        return "phishing", "phishing"
    if any(s in low for s in constants.JOB_SIGNALS):
        return "job", "job"
    if any(s in low for s in constants.SPAM_SIGNALS):
        return "spam", "spam"
    if any(s in low for s in ["complaint", "defective", "flicker", "broken", "not working", "replacement", "投诉", "质量问题"]):
        return "complaint", "complaint"
    if products["unrelated"]:
        return "spam", "spam"
    return "sales", ""


def detect_intent(text: str, route: str) -> str:
    low = text.lower()
    if route in ("spam", "job", "phishing"):
        return route
    if route == "complaint":
        return "complaint"
    if "sample" in low:
        return "sample_request"
    if QUOTE_RE.search(low):
        return "quote_request"
    if "catalog" in low or "catalogue" in low or "brochure" in low:
        return "price_inquiry"
    return "general"


def analyze(record: Mapping[str, Any]) -> dict[str, Any]:
    subject = record.get("subject", "") or ""
    body = record.get("body", "") or ""
    text = subject + "\n" + body
    email = record.get("from_email", "") or ""

    products = extract_products(text)
    quantity, qty_evidence = extract_quantity(text)
    certs = extract_certs(text)
    country, country_evidence = extract_country(text, email, record.get("country", "") or "")
    incoterm, payment = extract_terms(text)
    language = detect_language(text)
    route, _ = classify_route(text, email, products)
    intent = detect_intent(text, route)
    specs = _specs(text)

    low = text.lower()
    role = any(sig in low for sig in constants.ROLE_SIGNALS)
    scale = any(sig in low for sig in constants.SCALE_SIGNALS)
    urgency = any(sig in low for sig in constants.URGENCY_SIGNALS)
    application = any(sig in low for sig in constants.APPLICATION_SIGNALS)
    quote = bool(QUOTE_RE.search(low))

    email_domain = email.split("@")[-1].lower() if "@" in email else ""
    disposable = any(d in email_domain for d in constants.DISPOSABLE_DOMAINS)
    free_mail = email_domain in constants.FREE_MAIL_DOMAINS

    return {
        "language": language,
        "products": products["products"],
        "product_names": [constants.PRODUCTS[p]["name"] for p in products["products"]],
        "adjacent": products["adjacent"],
        "unrelated": products["unrelated"],
        "generic": products["generic"],
        "quantity": quantity,
        "quantity_evidence": qty_evidence,
        "certs": certs,
        "country": country,
        "country_evidence": country_evidence,
        "incoterm": incoterm,
        "payment": payment,
        "specs": specs,
        "route": route,
        "intent": intent,
        "signals": {
            "role": role,
            "scale": scale,
            "urgency": urgency,
            "application": application,
            "quote": quote,
        },
        "email_domain": email_domain,
        "disposable": disposable,
        "free_mail": free_mail,
    }
