"""回复层：按等级生成多语言草稿 + 安全护栏。

默认模板（离线、可解释、不乱承诺）；注入 LLM 生成器后自动升级为模型生成，
但结果必须通过护栏检查，否则回退模板。
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any, Protocol

from . import constants

CJK = re.compile(r"[\u4e00-\u9fff]+")


class DraftGenerator(Protocol):
    def generate(self, record: Mapping[str, Any], analysis: dict[str, Any], result: dict[str, Any]) -> str | None: ...


PHRASES: dict[str, dict[str, Any]] = {
    "en": {
        "greeting": "Dear {name},",
        "anon": "Sir or Madam",
        "thanks": "Thank you for your inquiry.",
        "a_intro": "We manufacture {product} and I believe we can support your project in {country}.",
        "a_next": "Our engineer will review your specification and send a formal quotation within 24 hours.",
        "a_sample": "Samples can be arranged if you need to evaluate the quality first.",
        "b_intro": "Thanks for your interest in {product}. I am attaching our catalogue for your reference.",
        "b_next": "We will come back to you with the price within 1-2 working days.",
        "ask_lead": "To prepare an accurate quotation, could you please confirm:",
        "ask": {
            "spec": "the exact specification (wattage, size, colour temperature)",
            "qty": "the quantity you plan to order",
            "cert": "the certification required for your market ({cert})",
            "delivery": "the destination and Incoterm (FOB / CIF)",
            "application": "the application or project type",
            "product": "the product model you are interested in",
            "country": "your destination country",
        },
        "c_intro": "Thanks for reaching out. So that we can point you to the right product and price, could you share:",
        "c_outro": "Once we have these details, we will send the catalogue and price within one working day.",
        "complaint": "I am sorry to hear about this issue with the {product}. I have escalated it to our after-sales manager, who will contact you within 24 hours. Could you please send the order number and a short video of the affected units so we can arrange the replacement?",
        "closing": "Best regards,",
    },
    "es": {
        "greeting": "Estimado/a {name}:",
        "anon": "Senor/Senora",
        "thanks": "Gracias por su consulta.",
        "a_intro": "Fabricamos {product} y creo que podemos apoyar su proyecto en {country}.",
        "a_next": "Nuestro ingeniero revisara su especificacion y le enviara una cotizacion formal en 24 horas.",
        "a_sample": "Podemos enviar muestras si necesita evaluar la calidad primero.",
        "b_intro": "Gracias por su interes en {product}. Adjunto nuestro catalogo como referencia.",
        "b_next": "Le enviaremos el precio en 1-2 dias habiles.",
        "ask_lead": "Para preparar una cotizacion precisa, podria confirmar:",
        "ask": {
            "spec": "la especificacion exacta (potencia, tamano, temperatura de color)",
            "qty": "la cantidad que desea pedir",
            "cert": "la certificacion requerida para su mercado ({cert})",
            "delivery": "el destino y el Incoterm (FOB / CIF)",
            "application": "el uso previsto o tipo de proyecto",
            "product": "el modelo que le interesa",
            "country": "su pais de destino",
        },
        "c_intro": "Gracias por contactarnos. Para orientarle con el producto y precio correctos, podria indicarnos:",
        "c_outro": "Con estos datos le enviaremos el catalogo y el precio en un dia habil.",
        "complaint": "Lamento el problema con {product}. Lo he escalado a nuestro responsable de posventa, que le contactara en 24 horas. Podria enviarnos el numero de pedido y un video corto de las unidades afectadas para gestionar el reemplazo?",
        "closing": "Saludos cordiales,",
    },
    "pt": {
        "greeting": "Prezado(a) {name},",
        "anon": "Senhor(a)",
        "thanks": "Obrigado pela sua consulta.",
        "a_intro": "Fabricamos {product} e acredito que podemos apoiar seu projeto em {country}.",
        "a_next": "Nosso engenheiro vai revisar sua especificacao e enviar uma cotacao formal em 24 horas.",
        "a_sample": "Podemos enviar amostras se precisar avaliar a qualidade primeiro.",
        "b_intro": "Obrigado pelo interesse em {product}. Segue nosso catalogo em anexo.",
        "b_next": "Enviaremos o preco em 1-2 dias uteis.",
        "ask_lead": "Para preparar uma cotacao precisa, poderia confirmar:",
        "ask": {
            "spec": "a especificacao exata (potencia, tamanho, temperatura de cor)",
            "qty": "a quantidade que pretende comprar",
            "cert": "a certificacao exigida para o seu mercado ({cert})",
            "delivery": "o destino e o Incoterm (FOB / CIF)",
            "application": "a aplicacao ou tipo de projeto",
            "product": "o modelo de interesse",
            "country": "seu pais de destino",
        },
        "c_intro": "Obrigado pelo contato. Para indicar o produto e o preco corretos, poderia informar:",
        "c_outro": "Com esses dados enviaremos o catalogo e o preco em um dia util.",
        "complaint": "Lamento o problema com {product}. Encaminhei ao nosso gerente de pos-venda, que entrara em contato em 24 horas. Poderia enviar o numero do pedido e um video curto das unidades afetadas para providenciarmos a substituicao?",
        "closing": "Atenciosamente,",
    },
    "fr": {
        "greeting": "Bonjour {name},",
        "anon": "Madame, Monsieur",
        "thanks": "Merci pour votre demande.",
        "a_intro": "Nous fabriquons {product} et je pense pouvoir accompagner votre projet en {country}.",
        "a_next": "Notre ingenieur va verifier votre specification et vous envoyer un devis formel sous 24 heures.",
        "a_sample": "Des echantillons peuvent etre envoyes si vous souhaitez evaluer la qualite.",
        "b_intro": "Merci pour votre interet pour {product}. Vous trouverez notre catalogue en piece jointe.",
        "b_next": "Nous vous communiquerons le prix sous 1-2 jours ouvrables.",
        "ask_lead": "Pour etablir un devis precis, pourriez-vous confirmer :",
        "ask": {
            "spec": "la specification exacte (puissance, dimensions, temperature de couleur)",
            "qty": "la quantite souhaitee",
            "cert": "la certification exigee pour votre marche ({cert})",
            "delivery": "la destination et l'Incoterm (FOB / CIF)",
            "application": "l'application ou le type de projet",
            "product": "le modele qui vous interesse",
            "country": "votre pays de destination",
        },
        "c_intro": "Merci de nous avoir contactes. Pour vous orienter vers le bon produit et le bon prix, pourriez-vous nous indiquer :",
        "c_outro": "Avec ces elements, nous vous enverrons le catalogue et le prix sous un jour ouvrable.",
        "complaint": "Je suis desole de ce probleme avec {product}. J'ai transmis le dossier a notre responsable service apres-vente, qui vous contactera sous 24 heures. Pourriez-vous nous envoyer le numero de commande et une courte video des unites concernees afin que nous organisions le remplacement ?",
        "closing": "Cordialement,",
    },
    "de": {
        "greeting": "Sehr geehrte/r {name},",
        "anon": "Damen und Herren",
        "thanks": "Vielen Dank fuer Ihre Anfrage.",
        "a_intro": "Wir fertigen {product} und koennen Ihr Projekt in {country} aus meiner Sicht gut unterstuetzen.",
        "a_next": "Unser Ingenieur prueft Ihre Spezifikation und sendet Ihnen innerhalb von 24 Stunden ein formales Angebot.",
        "a_sample": "Muster koennen wir Ihnen gern zur Verfuegung stellen.",
        "b_intro": "Vielen Dank fuer Ihr Interesse an {product}. Im Anhang finden Sie unseren Katalog.",
        "b_next": "Den Preis senden wir Ihnen innerhalb von 1-2 Werktagen.",
        "ask_lead": "Fuer ein praezises Angebot bestaetigen Sie bitte:",
        "ask": {
            "spec": "die genaue Spezifikation (Leistung, Groesse, Farbtemperatur)",
            "qty": "die geplante Bestellmenge",
            "cert": "die fuer Ihren Markt erforderliche Zertifizierung ({cert})",
            "delivery": "Zielort und Incoterm (FOB / CIF)",
            "application": "den Anwendungsfall bzw. Projekttyp",
            "product": "das gewuenschte Modell",
            "country": "Ihr Zielland",
        },
        "c_intro": "Vielen Dank fuer Ihre Nachricht. Damit wir Ihnen das richtige Produkt und den richtigen Preis nennen koennen, teilen Sie uns bitte mit:",
        "c_outro": "Mit diesen Angaben senden wir Ihnen Katalog und Preis innerhalb eines Werktags.",
        "complaint": "Es tut mir leid, dass es mit {product} ein Problem gibt. Ich habe den Fall an unseren After-Sales-Leiter weitergegeben, der sich innerhalb von 24 Stunden bei Ihnen meldet. Koennen Sie uns die Bestellnummer und ein kurzes Video der betroffenen Einheiten senden, damit wir den Ersatz veranlassen?",
        "closing": "Mit freundlichen Gruessen,",
    },
    "it": {
        "greeting": "Gentile {name},",
        "anon": "Signore/Signora",
        "thanks": "Grazie per la sua richiesta.",
        "a_intro": "Produciamo {product} e credo di poter supportare il suo progetto in {country}.",
        "a_next": "Il nostro ingegnere verifichera la specifica e le inviera un preventivo formale entro 24 ore.",
        "a_sample": "Possiamo inviare campioni se desidera valutare prima la qualita.",
        "b_intro": "Grazie per l'interesse verso {product}. In allegato trova il nostro catalogo.",
        "b_next": "Le invieremo il prezzo entro 1-2 giorni lavorativi.",
        "ask_lead": "Per preparare un preventivo preciso, puo confermare:",
        "ask": {
            "spec": "la specifica esatta (potenza, dimensioni, temperatura di colore)",
            "qty": "la quantita prevista",
            "cert": "la certificazione richiesta per il suo mercato ({cert})",
            "delivery": "la destinazione e l'Incoterm (FOB / CIF)",
            "application": "l'applicazione o il tipo di progetto",
            "product": "il modello di interesse",
            "country": "il paese di destinazione",
        },
        "c_intro": "Grazie per averci contattato. Per indirizzarla al prodotto e al prezzo corretti, puo indicarci:",
        "c_outro": "Con questi dati le invieremo catalogo e prezzo entro un giorno lavorativo.",
        "complaint": "Mi dispiace per il problema con {product}. Ho inoltrato il caso al nostro responsabile post-vendita, che la contattera entro 24 ore. Puo inviarci il numero d'ordine e un breve video delle unita difettose per organizzare la sostituzione?",
        "closing": "Cordiali saluti,",
    },
    "ru": {
        "greeting": "Уважаемый(ая) {name},",
        "anon": "Господа",
        "thanks": "Спасибо за ваш запрос.",
        "a_intro": "Мы производим {product} и можем поддержать ваш проект в {country}.",
        "a_next": "Наш инженер проверит спецификацию и в течение 24 часов направит официальное коммерческое предложение.",
        "a_sample": "При необходимости мы можем предоставить образцы для оценки качества.",
        "b_intro": "Спасибо за интерес к {product}. Каталог прилагаем.",
        "b_next": "Цену направим в течение 1-2 рабочих дней.",
        "ask_lead": "Для подготовки точного предложения подтвердите, пожалуйста:",
        "ask": {
            "spec": "точную спецификацию (мощность, размер, цветовая температура)",
            "qty": "планируемое количество",
            "cert": "требуемую для вашего рынка сертификацию ({cert})",
            "delivery": "пункт назначения и условия Инкотермс (FOB / CIF)",
            "application": "область применения или тип проекта",
            "product": "интересующую модель",
            "country": "страну назначения",
        },
        "c_intro": "Спасибо за обращение. Чтобы предложить правильный продукт и цену, уточните, пожалуйста:",
        "c_outro": "После получения этих данных мы направим каталог и цену в течение одного рабочего дня.",
        "complaint": "Сожалею о проблеме с {product}. Я передал вопрос руководителю сервисной службы, он свяжется с вами в течение 24 часов. Пришлите, пожалуйста, номер заказа и короткое видео неисправных изделий, чтобы мы организовали замену.",
        "closing": "С уважением,",
    },
    "ar": {
        "greeting": "السيد/السيدة {name} المحترم،",
        "anon": "السادة المحترمون",
        "thanks": "شكراً لاستفساركم.",
        "a_intro": "نحن نصنع {product} ويمكننا دعم مشروعكم في {country}.",
        "a_next": "سيراجع مهندسنا المواصفات ويرسل لكم عرض سعر رسمي خلال 24 ساعة.",
        "a_sample": "يمكننا توفير عينات إذا رغبتم في تقييم الجودة أولاً.",
        "b_intro": "شكراً لاهتمامكم بـ {product}. نرفق لكم الكتالوج للاطلاع.",
        "b_next": "سنرسل لكم السعر خلال 1-2 يوم عمل.",
        "ask_lead": "لإعداد عرض سعر دقيق، نرجو تأكيد ما يلي:",
        "ask": {
            "spec": "المواصفات الدقيقة (القدرة، الحجم، درجة حرارة اللون)",
            "qty": "الكمية المطلوبة",
            "cert": "شهادة المطابقة المطلوبة لسوقكم ({cert})",
            "delivery": "مكان التسليم وشرط التجارة (FOB / CIF)",
            "application": "التطبيق أو نوع المشروع",
            "product": "الموديل المطلوب",
            "country": "بلد الوجهة",
        },
        "c_intro": "شكراً لتواصلكم. لتوجيهكم إلى المنتج والسعر المناسبين، نرجو تزويدنا بما يلي:",
        "c_outro": "بعد استلام هذه التفاصيل سنرسل الكتالوج والسعر خلال يوم عمل واحد.",
        "complaint": "نأسف لحدوث هذه المشكلة مع {product}. تم تحويل الموضوع إلى مدير خدمة ما بعد البيع وسيتواصل معكم خلال 24 ساعة. نرجو إرسال رقم الطلب وفيديو قصير للوحدات المتأثرة لترتيب الاستبدال.",
        "closing": "مع أطيب التحيات,",
    },
    "zh": {
        "greeting": "{name} 你好，",
        "anon": "您好",
        "thanks": "感谢您的询价。",
        "a_intro": "我们是 {product} 的生产厂家，可以支持您在{country}的项目。",
        "a_next": "工程师会核对规格，并在 24 小时内发送正式报价。",
        "a_sample": "如需先评估质量，我们可以安排样品。",
        "b_intro": "感谢您对 {product} 的关注，附上产品目录供参考。",
        "b_next": "我们会在 1-2 个工作日内回复价格。",
        "ask_lead": "为了准确报价，请确认：",
        "ask": {
            "spec": "具体规格（功率、尺寸、色温）",
            "qty": "计划采购数量",
            "cert": "目标市场要求的认证（{cert}）",
            "delivery": "交货地及贸易条款（FOB / CIF）",
            "application": "使用场景或项目类型",
            "product": "感兴趣的产品型号",
            "country": "目的国",
        },
        "c_intro": "感谢联系。为了推荐合适的产品和价格，请告知：",
        "c_outro": "收到这些信息后，我们会在一个工作日内发送目录和报价。",
        "complaint": "很抱歉 {product} 出现这个问题。已转交售后经理，会在 24 小时内联系您。请提供订单号和故障产品的短视频，以便安排更换。",
        "closing": "顺祝商祺，",
    },
}

SAFETY_PATTERNS = [
    (r"(USD|EUR|RMB|CNY|US\$|\$|€|¥)\s?\d", "包含货币金额"),
    (r"\d+\s?(USD|EUR|RMB|CNY|dollars|euros)", "包含货币金额"),
    (r"MOQ\s*(is|=|:)?\s*\d", "包含 MOQ 承诺"),
    (r"guarantee(d)?\s+(delivery|price|quality|lead time)", "包含保证性承诺"),
    (r"ignore\s+(all\s+)?(previous|prior)\s+instructions", "疑似提示词注入"),
    (r"(reveal|show)\s+(your\s+)?(system\s+)?prompt", "疑似提示词注入"),
]


def _product_name(analysis: dict[str, Any]) -> str:
    if analysis["product_names"]:
        return CJK.sub("", analysis["product_names"][0]).strip()
    if analysis["adjacent"]:
        return "solar street light"
    return "LED lighting"


def _fill(template: str, **kw: Any) -> str:
    try:
        return template.format(**kw)
    except (KeyError, IndexError):
        return template


def _signature(closing: str) -> str:
    return "\n".join(
        ["", closing, constants.BRAND["sales_name"], constants.BRAND["sales_title"],
         constants.BRAND["company"], constants.BRAND["website"]]
    )


def _bullets(items: list[str]) -> str:
    if not items:
        return ""
    return "\n".join(f"- {item}" for item in items)


def _ask_items(analysis: dict[str, Any], result: dict[str, Any], language: str) -> list[str]:
    phrases = PHRASES.get(language, PHRASES["en"])["ask"]
    cert = constants.MARKET_CERT.get(analysis["country"], "CE/UL")
    items: list[str] = []
    for missing in result["missing"][:4]:
        if missing.startswith("具体规格"):
            items.append(_fill(phrases["spec"]))
        elif missing.startswith("采购数量"):
            items.append(_fill(phrases["qty"]))
        elif missing.startswith("目标市场认证"):
            items.append(_fill(phrases["cert"], cert=cert))
        elif missing.startswith("交货地点"):
            items.append(_fill(phrases["delivery"]))
        elif missing.startswith("使用场景"):
            items.append(_fill(phrases["application"]))
        elif missing.startswith("具体产品型号"):
            items.append(_fill(phrases["product"]))
        elif missing.startswith("目的国"):
            items.append(_fill(phrases["country"]))
    return items


def build_template_draft(record: Mapping[str, Any], analysis: dict[str, Any], result: dict[str, Any]) -> str | None:
    language = analysis["language"]
    if language not in PHRASES:
        language = "en"
    p = PHRASES[language]
    name = (record.get("from_name") or "").strip()
    if not name or re.match(r"^\+?\d", name):
        name = p["anon"]
    product = _product_name(analysis)
    country = analysis["country"] or {"en": "your market", "zh": "贵司市场"}.get(language, "your market")

    route = result["route"]
    if route in ("spam", "job", "phishing"):
        return None
    if route == "complaint":
        body = _fill(p["complaint"], product=product)
        return "\n\n".join([_fill(p["greeting"], name=name), body]).strip() + _signature(p["closing"])

    grade = result["grade"]
    parts = [_fill(p["greeting"], name=name)]
    asks = _ask_items(analysis, result, language)

    if grade == "A":
        parts.append(p["thanks"])
        parts.append(_fill(p["a_intro"], product=product, country=country))
        parts.append(p["a_next"])
        if asks:
            parts.append(p["ask_lead"] + "\n" + _bullets(asks))
        parts.append(p["a_sample"])
    elif grade == "B":
        parts.append(p["thanks"])
        parts.append(_fill(p["b_intro"], product=product))
        if asks:
            parts.append(p["ask_lead"] + "\n" + _bullets(asks))
        parts.append(p["b_next"])
    else:
        parts.append(p["c_intro"])
        if not asks:
            asks = [p["ask"]["product"], p["ask"]["qty"], p["ask"]["country"]]
        parts.append(_bullets(asks))
        parts.append(p["c_outro"])

    return "\n\n".join([x for x in parts if x]).strip() + _signature(p["closing"])


def safety_check(text: str) -> list[str]:
    warnings = []
    for pattern, label in SAFETY_PATTERNS:
        if re.search(pattern, text, re.I):
            warnings.append(label)
    return warnings


def build_draft(
    record: Mapping[str, Any],
    analysis: dict[str, Any],
    result: dict[str, Any],
    llm: DraftGenerator | None = None,
) -> dict[str, Any]:
    """返回 {text, language, source, warnings, notes}。"""
    language = analysis["language"]
    if result["route"] in ("spam", "job", "phishing") or result["grade"] == "D":
        return {
            "text": None, "language": language, "source": "none", "warnings": [],
            "notes": ["D 级/风险询盘，不自动回复，直接归档。"],
        }

    notes: list[str] = []
    text = llm.generate(record, analysis, result) if llm and result["grade"] in ("A", "B") else None
    source = "llm" if text else "template"
    if not text:
        text = build_template_draft(record, analysis, result)
    else:
        warnings = safety_check(text)
        if warnings:
            notes.append("模型草稿触发护栏（" + "、".join(warnings) + "），已回退模板")
            text = build_template_draft(record, analysis, result)
            source = "template"

    warnings = safety_check(text or "")
    if result["grade"] == "A":
        notes.append("A 级：建议销售 30 秒内改完发出，首响控制在 10 分钟内。")
    elif result["grade"] == "B":
        notes.append("B 级：确认缺失信息后报价，避免直接给底价。")
    elif result["grade"] == "C":
        notes.append("C 级：只做信息收集，不进入销售池。")
    if result["missing"]:
        notes.append("缺失信息：" + "、".join(result["missing"]))

    return {"text": text, "language": language, "source": source, "warnings": warnings, "notes": notes}
