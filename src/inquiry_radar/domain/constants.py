"""业务规则常量：产品目录、市场分级、评分权重、风险词库。

这里每一条规则都对应业务负责人的一句判断，调整规则只改本文件，不需要动评分/回复代码。
"""

from __future__ import annotations

BRAND = {
    "company": "HORIZON LUMEN 恒曜照明",
    "website": "www.horizonlumen.com",
    "sales_name": "Jason Chen",
    "sales_title": "Export Sales Manager",
}

# 六维权重，合计 100
WEIGHTS = {
    "demand": 30,
    "capability": 20,
    "info": 15,
    "market": 15,
    "intent": 10,
    "history": 10,
}

GRADE_THRESHOLDS = [("A", 75), ("B", 50), ("C", 25), ("D", 0)]
GRADES = ("A", "B", "C", "D")
GRADE_LABELS = {
    "A": "高意向，优先跟进",
    "B": "有需求，补信息后报价",
    "C": "信息不足，先收集资料",
    "D": "无关/风险/小单归档",
}

STATUS_PENDING = "pending"
STATUS_APPROVED = "approved"
STATUS_REJECTED = "rejected"
STATUS_ESCALATED = "escalated"
STATUSES = (STATUS_PENDING, STATUS_APPROVED, STATUS_REJECTED, STATUS_ESCALATED)
STATUS_LABELS = {
    STATUS_PENDING: "待处理",
    STATUS_APPROVED: "已发送（模拟）",
    STATUS_REJECTED: "已拒绝",
    STATUS_ESCALATED: "已转人工",
}

CHANNELS = ("email", "alibaba", "website", "whatsapp", "wechat")
CHANNEL_LABELS = {
    "email": "邮件",
    "alibaba": "阿里国际站",
    "website": "官网表单",
    "whatsapp": "WhatsApp",
    "wechat": "微信",
}

ROUTES = ("sales", "complaint", "spam", "job", "phishing")
ROUTE_LABELS = {
    "sales": "销售询盘",
    "complaint": "售后客诉",
    "spam": "垃圾/推销",
    "job": "求职",
    "phishing": "钓鱼/收款变更",
}

# 主营产品（匹配到即视为强相关）
PRODUCTS = {
    "high_bay": {
        "name": "LED High Bay 工矿灯",
        "aliases": ["high bay", "highbay", "high-bay", "bay light", "ufo light", "工矿灯", "厂房灯"],
    },
    "panel": {
        "name": "LED Panel 面板灯",
        "aliases": [
            "panel light", "led panel", "panel lamp", "troffer", "60x60", "600x600",
            "2x4", "2x2", "painel", "paineis", "面板灯", "平板灯",
        ],
    },
    "flood": {
        "name": "LED Flood Light 投光灯",
        "aliases": ["flood light", "floodlight", "flood lamp", "reflector", "reflector led", "projector", "投光灯", "泛光灯"],
    },
    "street": {
        "name": "LED Street Light 路灯",
        "aliases": ["street light", "streetlight", "road light", "area light", "public light", "路灯", "farola", "farolas"],
    },
    "triproof": {
        "name": "LED Tri-proof 三防灯",
        "aliases": ["tri-proof", "triproof", "tri proof", "vapor tight", "三防灯", "purification lamp"],
    },
    "downlight": {
        "name": "LED Downlight 筒灯",
        "aliases": ["downlight", "down light", "recessed light", "筒灯"],
    },
    "tube": {
        "name": "LED Tube 灯管",
        "aliases": ["led tube", "tube light", "t8", "t5", "ламп", "灯管"],
    },
    "track": {
        "name": "LED Track Light 轨道灯",
        "aliases": ["track light", "轨道灯"],
    },
}

# 邻近品类：能聊，但必须工程评估，不能直接报标准价
ADJACENT_PRODUCTS = [
    "solar street light", "solar light", "led driver", "emergency light",
    "grow light", "solar street", "太阳能路灯",
]

# 明确非目标品类：直接判无关
UNRELATED_MARKERS = [
    "solar panel", "solar module", " photovoltaic module", "furniture",
    "textile", "toy", "cosmetic", "solar panels",
]

# 弱匹配：只说明“想要灯”，无法判断型号
GENERIC_MARKERS = ["led light", "led lighting", "lighting", "lamp", "lights", "lamparas", "iluminacion", "освещение"]

CERTS = [
    "CE", "ENEC", "UL", "ETL", "DLC", "RoHS", "REACH", "FCC", "SAA",
    "RCM", "SASO", "EAC", "INMETRO", "ISO9001", "ISO 9001", "TUV", "CB",
]

MARKET_TIER = {
    "Germany": 10, "Netherlands": 10, "France": 10, "United Kingdom": 10,
    "United States": 10, "Canada": 10, "Australia": 10, "Japan": 10,
    "South Korea": 10, "Singapore": 10, "Austria": 10, "Belgium": 10,
    "Denmark": 10, "Sweden": 10, "Norway": 10, "Finland": 10,
    "Switzerland": 10, "New Zealand": 10, "Ireland": 10,
    "Spain": 7, "Italy": 7, "Poland": 7, "Czechia": 7, "Portugal": 7,
    "Greece": 7, "Hungary": 7, "Romania": 7, "Slovakia": 7, "Slovenia": 7,
    "Croatia": 7, "Estonia": 7, "Latvia": 7, "Lithuania": 7,
    "Mexico": 7, "Brazil": 7, "Chile": 7, "Argentina": 7, "Colombia": 7,
    "Peru": 7, "Russia": 7, "Turkey": 7, "Israel": 7,
    "United Arab Emirates": 7, "Saudi Arabia": 7, "Qatar": 7, "Kuwait": 7,
    "Oman": 7, "Malaysia": 7, "Thailand": 7, "Vietnam": 7, "Philippines": 7,
    "Indonesia": 7, "India": 7, "South Africa": 7, "Morocco": 7, "Egypt": 7,
    "China": 5,
}
DEFAULT_MARKET_SCORE = 4

MARKET_CERT = {
    "Germany": "CE", "Netherlands": "CE", "France": "CE", "Spain": "CE",
    "Italy": "CE", "Poland": "CE", "Portugal": "CE", "Austria": "CE",
    "Belgium": "CE", "Denmark": "CE", "Sweden": "CE", "Norway": "CE",
    "Finland": "CE", "Switzerland": "CE", "United Kingdom": "CE/UKCA",
    "United States": "UL/ETL", "Canada": "UL/ETL", "Australia": "RCM/SAA",
    "Saudi Arabia": "SASO", "Russia": "EAC", "Brazil": "INMETRO",
}

# 付款方式风险：分数越低风险越高
PAYMENT_SCORE = [
    (["l/c", "letter of credit", "lettera di credito", "lettre de credit", "akkreditiv",
      "carta de credito", "аккредитив", "信用证"], 5),
    (["t/t", "tt payment", "wire transfer", "transferencia", "bank transfer", "30% deposit", "deposit"], 5),
    (["paypal", "western union", "alipay"], 3),
    (["d/p", "documents against payment", "cash on delivery", "cod", "pay after", "after arrival"], 1),
]

ROLE_SIGNALS = [
    "purchasing", "procurement", "buyer", "purchase", "sourcing", "owner",
    "director", "manager", "engineer", "contractor", "installer", "distributor",
    "importer", "wholesaler", "supplier", "retailer", "architect", "specifier",
    "trading", "distribuidor", "importador", "contratista", "distributore",
    "importatore", "installateur", "grossiste", "importateur", "distributeur",
    "großhändler", "importeur", "händler", "дистрибьютор", "импортер", "опт",
    "采购", "项目经理", "工程师", "经销商", "进口商", "批发商",
]

SCALE_SIGNALS = [
    "annual", "per year", "yearly", "monthly", "per month", "container",
    "project", "tender", "licitacion", "licitación", "chain", "branches",
    "oem", "odm", "distributor", "distribution", "volume", "50000", "30,000",
    "20,000", "long-term", "regularly",
]

URGENCY_SIGNALS = ["urgent", "asap", "immediately", "this week", "end of january", "before the end", "soon", "紧急", "尽快"]

SPAM_SIGNALS = [
    "seo", "first page of google", "backlink", "web design", "increase your sales",
    "guaranteed ranking", "free audit", "casino", "crypto", "loan offer",
    "代开发票", "增值税发票", "推广", "贷款", "博彩",
]
JOB_SIGNALS = ["job", "resume", "cv attached", "looking for a job", "employment", "apply for", "求职", "简历"]
PHISHING_SIGNALS = [
    "update our bank", "change of bank", "new account", "bank account details",
    "update your bank", "payment details have changed", "iban",
]
DISPOSABLE_DOMAINS = ["mailinator.com", "tempmail", "guerrillamail", "10minutemail", "yopmail.com", "sharklasers.com"]
FREE_MAIL_DOMAINS = [
    "gmail.com", "yahoo.com", "hotmail.com", "outlook.com", "qq.com", "163.com",
    "126.com", "aol.com", "gmx.de", "web.de", "mail.ru", "yandex.ru",
]

APPLICATION_SIGNALS = [
    "warehouse", "factory", "office", "car park", "parking", "street", "road",
    "school", "shop", "store", "hotel", "hospital", "stadium", "logistics",
    "entrepot", "entrepôt", "proyecto", "project", "warehouse stock", "stock",
    "厂房", "仓库", "车间", "停车场", "学校", "店铺",
]

SMALL_ORDER_QTY = 50
BIG_ORDER_QTY = 2000

# 评级调整硬规则参数
NO_INFO_PENALTY = 15
SMALL_ORDER_PENALTY = 10
