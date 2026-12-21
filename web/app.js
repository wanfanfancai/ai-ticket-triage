/* 询盘雷达 · 前端交互（无框架，直接调用同源 API） */
"use strict";

const state = {
  view: "dashboard",
  grade: "all",
  status: "all",
  q: "",
  items: [],
  currentId: null,
  detail: null,
  events: [],
  stats: null,
  evalData: null,
};

const $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({
  "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
}[c]));

const GRADE_LABEL = { A: "A 高价值", B: "B 潜力", C: "C 待补信息", D: "D 归档" };
const STATUS_LABEL = { pending: "待处理", approved: "已发送（模拟）", escalated: "转人工", rejected: "已归档" };
const ROUTE_LABEL = { sales: "销售询盘", complaint: "客诉", spam: "垃圾/推销", job: "求职", phishing: "钓鱼/风险" };
const INTENT_LABEL = {
  quote_request: "明确询价", price_inquiry: "价格询问", sample_request: "索样",
  general: "一般咨询", complaint: "客诉", spam: "垃圾", job: "求职", phishing: "钓鱼",
};
const CHANNEL_LABEL = { email: "邮件", alibaba: "阿里国际站", website: "官网表单", whatsapp: "WhatsApp", wechat: "微信" };
const DIM_LABEL = { demand: "需求匹配", capability: "采购能力", info: "信息完整度", market: "市场质量", intent: "意向强度", history: "历史价值" };
const GRADE_ORDER = ["A", "B", "C", "D"];

function toast(msg, isError) {
  const el = $("toast");
  el.textContent = msg;
  el.className = "toast show" + (isError ? " error" : "");
  clearTimeout(el._timer);
  el._timer = setTimeout(() => { el.className = "toast"; }, 2600);
}

async function api(path, options = {}) {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  let body = {};
  try { body = await res.json(); } catch (e) { /* ignore */ }
  if (!res.ok || body.code !== "OK") {
    throw new Error(body.message || `请求失败（${res.status}）`);
  }
  return body.data;
}

function fmtTime(iso) {
  if (!iso) return "—";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleString("zh-CN", { month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit" });
}

function badge(g) { return `<span class="badge ${esc(g)}">${esc(g)}</span>`; }
function statusTag(s) { return `<span class="status ${esc(s)}">${esc(STATUS_LABEL[s] || s)}</span>`; }
function channelName(c) { return CHANNEL_LABEL[c] || c || "—"; }
function productText(item) {
  const f = item.fields || {};
  return (f.product_names && f.product_names.length) ? f.product_names.join("、") : "—";
}

/* ---------------- 路由 ---------------- */
function setView(view) {
  state.view = view;
  document.querySelectorAll(".nav-item").forEach((b) => b.classList.toggle("active", b.dataset.view === view));
  ["dashboard", "inbox", "eval", "events"].forEach((v) => $("view-" + v).classList.toggle("hidden", v !== view));
  const titles = {
    dashboard: ["工作台", "今天的询盘，先看这里"],
    inbox: ["询盘收件箱", "按价值排序，先处理 A 级；每条都有现成草稿"],
    eval: ["分级评估", "用带标注的历史询盘校准规则，而不是凭感觉"],
    events: ["审计日志", "谁在什么时候对哪条询盘做了什么，全量留痕"],
  };
  $("viewTitle").textContent = titles[view][0];
  $("viewSub").textContent = titles[view][1];
  if (view === "dashboard") loadDashboard();
  if (view === "inbox") loadInbox();
  if (view === "eval") loadEval();
  if (view === "events") loadEvents();
}

/* ---------------- 工作台 ---------------- */
async function loadDashboard() {
  try {
    const [stats, list] = await Promise.all([api("/api/v1/dashboard"), api("/api/v1/inquiries")]);
    state.stats = stats;
    state.items = list.items;
    renderDashboard(stats, list.items);
  } catch (err) { toast(err.message, true); }
}

function renderDashboard(s, items) {
  const total = s.total || 0;
  const gradeTotal = GRADE_ORDER.reduce((n, g) => n + (s.by_grade[g] || 0), 0) || 1;
  const aShare = Math.round(((s.by_grade.A || 0) / gradeTotal) * 100);
  const pending = items.filter((i) => i.status === "pending" && i.grade !== "D");

  const kpis = [
    ["待处理询盘", s.pending, "A/B 级优先，C 级自动问信息"],
    ["库内询盘", total, "多语言模拟数据，可一键接入新询盘"],
    ["A 级占比", aShare + "%", "自动分级后进入销售池的比例"],
    ["平均质量分", s.avg_score, "六维加权，100 分制"],
    ["已处置", s.handled, `按每单 3.5 分钟估算，节省 ${s.saved_minutes} 分钟`],
  ];

  const gradeRows = GRADE_ORDER.map((g) => {
    const n = s.by_grade[g] || 0;
    const pct = Math.round((n / gradeTotal) * 100);
    return `<div class="bar-row">
      <span>${badge(g)} <span class="muted small">${GRADE_LABEL[g].slice(2)}</span></span>
      <div class="bar-track"><div class="bar-fill ${g.toLowerCase()}" style="width:${pct}%"></div></div>
      <span class="bar-count">${n} 条</span>
    </div>`;
  }).join("");

  const channelRows = Object.entries(s.by_channel || {})
    .sort((a, b) => b[1] - a[1])
    .map(([c, n]) => `<div class="kv row"><span class="k">${esc(channelName(c))}</span><span class="v">${n} 条</span></div>`)
    .join("") || `<div class="muted small">暂无数据</div>`;

  const countryRows = (s.top_countries || [])
    .map(([c, n]) => `<div class="kv row"><span class="k">${esc(c)}</span><span class="v">${n} 条</span></div>`)
    .join("") || `<div class="muted small">暂无数据</div>`;

  const recent = pending.slice(0, 6).map((i) => `
    <div class="inq-row" data-open="${esc(i.id)}" style="grid-template-columns:auto 1fr auto">
      ${badge(i.grade)}
      <div class="inq-main">
        <div class="inq-company">${esc(i.company || i.from_name || i.from_email || i.id)}</div>
        <div class="inq-subject">${esc(i.subject || (i.body || "").slice(0, 60))}</div>
        <div class="inq-tags">
          ${(i.tags || []).slice(0, 3).map((t) => `<span class="tag">${esc(t)}</span>`).join("")}
          ${i.country ? `<span class="tag">${esc(i.country)}</span>` : ""}
        </div>
      </div>
      <div class="inq-side"><div class="inq-score">${i.score}</div><div>${statusTag(i.status)}</div></div>
    </div>`).join("") || `<div class="empty">没有待处理询盘 🎉</div>`;

  $("view-dashboard").innerHTML = `
    <div class="flag">演示环境：数据为 28 条脱敏模拟询盘；「通过」为模拟发送，不接真实邮箱；可在设置中切换 LLM 生成草稿。</div>
    <div class="grid kpis">
      ${kpis.map(([label, value, hint]) => `<div class="kpi"><div class="label">${label}</div><div class="value">${value}</div><div class="hint">${hint}</div></div>`).join("")}
    </div>
    <div class="cols">
      <div>
        <div class="panel">
          <div class="panel-head"><h2>优先级分布</h2><span class="muted">六维评分 · 可解释</span></div>
          <div class="bars">${gradeRows}</div>
        </div>
        <div class="panel">
          <div class="panel-head"><h2>先处理这些</h2><button class="btn small" data-goto="inbox">打开收件箱 →</button></div>
          <div style="border:1px solid var(--line);border-radius:10px;overflow:hidden;margin-top:-4px">${recent}</div>
        </div>
      </div>
      <div>
        <div class="panel">
          <div class="panel-head"><h2>渠道来源</h2><span class="muted small">邮件 / 平台 / 表单</span></div>
          <div class="kv">${channelRows}</div>
        </div>
        <div class="panel">
          <div class="panel-head"><h2>主要国家</h2><span class="muted small">按询盘数</span></div>
          <div class="kv">${countryRows}</div>
        </div>
      </div>
    </div>`;
}

/* ---------------- 收件箱 ---------------- */
async function loadInbox() {
  const params = new URLSearchParams();
  if (state.grade && state.grade !== "all") params.set("grade", state.grade);
  if (state.status && state.status !== "all") params.set("status", state.status);
  if (state.q) params.set("q", state.q);
  try {
    const query = params.toString();
    const data = await api("/api/v1/inquiries" + (query ? "?" + query : ""));
    state.items = data.items;
    renderInboxList();
    if (!state.items.length) {
      state.currentId = null;
      $("detailPanel").innerHTML = `<div class="empty">没有符合条件的询盘</div>`;
      return;
    }
    const keep = state.items.some((i) => i.id === state.currentId);
    selectInquiry(keep ? state.currentId : state.items[0].id);
  } catch (err) { toast(err.message, true); }
}

function renderInboxList() {
  $("inboxList").innerHTML = state.items.map((i) => `
    <div class="inq-row ${i.id === state.currentId ? "selected" : ""}" data-open="${esc(i.id)}">
      ${badge(i.grade)}
      <div class="inq-main">
        <div class="inq-company">${esc(i.company || i.from_name || i.from_email || i.id)}</div>
        <div class="inq-subject">${esc(i.subject || (i.body || "").slice(0, 60))}</div>
        <div class="inq-tags">
          ${i.country ? `<span class="tag">${esc(i.country)}</span>` : ""}
          ${productText(i) !== "—" ? `<span class="tag">${esc(productText(i))}</span>` : ""}
          ${(i.tags || []).slice(0, 2).map((t) => `<span class="tag ${t === "风险" ? "warn" : ""}">${esc(t)}</span>`).join("")}
        </div>
      </div>
      <div class="inq-side">
        <div class="inq-score">${i.score}</div>
        <div style="margin-top:4px">${statusTag(i.status)}</div>
        <div style="margin-top:5px">${fmtTime(i.received_at)}</div>
      </div>
    </div>`).join("");
}

async function selectInquiry(id) {
  state.currentId = id;
  renderInboxList();
  $("detailPanel").innerHTML = `<div class="empty">正在加载 ${esc(id)} …</div>`;
  try {
    const data = await api("/api/v1/inquiries/" + encodeURIComponent(id));
    state.detail = data.inquiry;
    state.events = data.events || [];
    renderDetail(data.inquiry, data.events || []);
  } catch (err) {
    toast(err.message, true);
    $("detailPanel").innerHTML = `<div class="empty">加载失败：${esc(err.message)}</div>`;
  }
}

function renderDetail(item, events) {
  const f = item.fields || {};
  const notes = item.draft_notes || [];
  const missing = item.missing || [];
  const tags = item.tags || [];
  const status = item.status;
  const isRisk = item.grade === "D";
  const draft = item.draft || "";

  const meta = [
    ["渠道", channelName(item.channel)],
    ["客户", item.from_name || "—"],
    ["公司", item.company || "—"],
    ["邮箱", item.from_email || "—"],
    ["国家", item.country || "未识别"],
    ["语言 / 意图", `${f.language || item.language || "—"} / ${INTENT_LABEL[item.intent] || item.intent || "—"}`],
    ["收到时间", fmtTime(item.received_at)],
    ["状态", STATUS_LABEL[status] || status],
  ].map(([k, v]) => `<div><div class="k">${k}</div><div class="v">${esc(v)}</div></div>`).join("");

  const bd = (item.breakdown || []).map((d) => {
    const pct = d.max ? Math.round((d.points / d.max) * 100) : 0;
    return `<div class="score-row">
      <span>${DIM_LABEL[d.key] || d.key}</span>
      <div class="track"><div class="fill ${d.key}" style="width:${pct}%"></div></div>
      <span class="pts">${d.points} / ${d.max}</span>
      <div class="why">${esc((d.reason || "").replace(/（[\d./]+）$/, ""))}</div>
    </div>`;
  }).join("");

  const reasons = (item.reasons || []).map((r) => `<li>${esc(r)}</li>`).join("");
  const missingBox = missing.length
    ? `<div class="missing-box"><b>自动标记缺失：</b>${missing.map(esc).join("、")}</div>` : "";

  const warnings = notes.filter((n) => typeof n === "string" && n.includes("护栏"))
    .map((n) => `<div class="warning">${esc(n)}</div>`).join("");
  const noteList = notes.filter((n) => !(typeof n === "string" && n.includes("护栏")))
    .map((n) => `<li>${esc(n)}</li>`).join("");

  const timeline = (events || []).map((e) => `
    <div class="tl-item">
      <div class="tl-dot"></div>
      <div>
        <div class="tl-detail">${esc(e.detail || e.action)} <span class="tl-actor">· ${esc(e.actor || "系统")}</span></div>
        <div class="tl-at">${fmtTime(e.at)}</div>
      </div>
    </div>`).join("") || `<div class="muted small">暂无处理记录</div>`;

  const actions = status === "pending" ? `
    <button class="btn" data-act="save">保存修改</button>
    <button class="btn ghost" data-act="regenerate">重新生成</button>
    <button class="btn ok" data-act="approve" ${isRisk ? "disabled" : ""}>通过并模拟发送</button>
    <button class="btn" data-act="escalate" ${isRisk ? "disabled" : ""}>转人工</button>
    <button class="btn danger" data-act="reject">归档</button>` : `
    <button class="btn" data-act="regenerate">重新生成</button>
    <span class="status ${esc(status)}" style="align-self:center">${STATUS_LABEL[status] || status}</span>`;

  $("detailPanel").innerHTML = `
    <div class="detail-head">
      <div>
        <div class="detail-title">${badge(item.grade)} ${esc(item.company || item.from_name || item.id)}</div>
        <div class="detail-sub">${esc(item.subject || "（无主题）")} · <span class="mono">${item.score} 分</span> · ${esc(ROUTE_LABEL[item.route] || item.route)}</div>
      </div>
      <div>${statusTag(status)}</div>
    </div>
    <div class="detail-actions">${actions}</div>
    <div class="inq-tags" style="margin:2px 0 4px">${tags.map((t) => `<span class="tag ${t === "风险" ? "warn" : (t === "大单" || t === "重点市场" ? "ok" : "")}">${esc(t)}</span>`).join("")}</div>
    <div class="meta-grid">${meta}</div>

    <div class="section">
      <h3>询盘原文</h3>
      <div class="quote"><div class="quote-subject">${esc(item.subject || "（无主题）")}</div>${esc(item.body || "（正文为空）")}</div>
    </div>

    <div class="section">
      <h3>自动分析</h3>
      <div class="kv" style="margin-bottom:12px">
        <div class="row"><span class="k">识别产品</span><span class="v">${esc(productText(item))}${f.adjacent ? "（邻近品类）" : ""}</span></div>
        <div class="row"><span class="k">数量 / 认证</span><span class="v">${f.quantity ? esc(f.quantity) + " pcs" : "未识别"} · ${(f.certs || []).join("/") || "未提及"}</span></div>
        <div class="row"><span class="k">贸易条款 / 付款</span><span class="v">${esc(f.incoterm || "未说明")} · ${esc(f.payment || "未说明")}</span></div>
        <div class="row"><span class="k">国家依据</span><span class="v">${esc(f.country_evidence || "—")}</span></div>
      </div>
      <div class="score-list">${bd}</div>
      ${missingBox}
      ${reasons ? `<div class="section" style="margin-top:14px"><div class="muted small" style="margin-bottom:6px">评分理由</div><ul class="reasons">${reasons}</ul></div>` : ""}
    </div>

    <div class="section">
      <h3>回复草稿</h3>
      ${warnings}
      <div class="draft-head">
        <span class="draft-source">来源：${item.draft_source === "llm" ? "模型生成" : item.draft_source === "human" ? "人工修改" : item.draft_source === "none" ? "不生成" : "模板生成"} · 语言 ${esc(f.language || item.language || "en")}</span>
        <span class="draft-source">${draft ? "可直接编辑后发送" : ""}</span>
      </div>
      <textarea class="draft" id="draftText" spellcheck="false" ${!draft || status !== "pending" ? "readonly" : ""}>${esc(draft)}</textarea>
      ${noteList ? `<ul class="notes">${noteList}</ul>` : ""}
    </div>

    <div class="section">
      <h3>处理记录</h3>
      <div class="timeline">${timeline}</div>
    </div>`;
}

/* ---------------- 动作 ---------------- */
async function act(kind) {
  const item = state.detail;
  if (!item) return;
  const ta = $("draftText");
  const text = ta ? ta.value : "";
  try {
    if (kind === "save") {
      if (!text.trim()) return toast("草稿为空，无法保存", true);
      await api(`/api/v1/inquiries/${encodeURIComponent(item.id)}/draft`, { method: "PUT", body: JSON.stringify({ text }) });
      toast("草稿已保存");
    } else if (kind === "regenerate") {
      await api(`/api/v1/inquiries/${encodeURIComponent(item.id)}/regenerate`, { method: "POST", body: "{}" });
      toast("已按最新规则重新生成");
    } else if (kind === "approve") {
      if (!text.trim()) return toast("草稿为空，无法发送", true);
      await api(`/api/v1/inquiries/${encodeURIComponent(item.id)}/approve`, { method: "POST", body: JSON.stringify({ text }) });
      toast("已模拟发送（演示环境不会真的发出）");
    } else if (kind === "escalate") {
      await api(`/api/v1/inquiries/${encodeURIComponent(item.id)}/escalate`, { method: "POST", body: JSON.stringify({ note: "销售转人工跟进" }) });
      toast("已转人工");
    } else if (kind === "reject") {
      await api(`/api/v1/inquiries/${encodeURIComponent(item.id)}/reject`, { method: "POST", body: JSON.stringify({ reason: "人工判定暂不跟进，归档" }) });
      toast("已归档");
    }
    await selectInquiry(item.id);
    if (state.view === "inbox") loadInbox();
    if (state.view === "dashboard") loadDashboard();
  } catch (err) { toast(err.message, true); }
}

async function simulate() {
  const btn = $("simulateBtn");
  btn.disabled = true;
  try {
    const data = await api("/api/v1/inquiries/actions/simulate", { method: "POST", body: "{}" });
    toast(`模拟接入：${data.company || data.id}（自动判为 ${data.grade} 级）`);
    state.grade = "all";
    state.status = "all";
    state.q = "";
    document.querySelectorAll("#gradeChips .chip").forEach((c) => c.classList.toggle("active", c.dataset.grade === "all"));
    $("statusSelect").value = "all";
    $("searchInput").value = "";
    state.currentId = data.id;
    setView("inbox");
  } catch (err) { toast(err.message, true); }
  finally { btn.disabled = false; }
}

/* ---------------- 评估 ---------------- */
async function loadEval() {
  try {
    const data = await api("/api/v1/evaluation");
    state.evalData = data;
    renderEval(data);
  } catch (err) { toast(err.message, true); }
}

function renderEval(d) {
  const per = d.per_grade || {};
  const gradeCards = GRADE_ORDER.map((g) => {
    const p = per[g] || { precision: 0, recall: 0, support: 0 };
    return `<div class="kpi"><div class="label">${GRADE_LABEL[g]}</div>
      <div class="value">${Math.round((p.recall || 0) * 100)}<span style="font-size:14px">% 召回</span></div>
      <div class="hint">精确率 ${Math.round((p.precision || 0) * 100)}% · 样本 ${p.support || 0} 条</div></div>`;
  }).join("");

  const labels = GRADE_ORDER;
  const confusion = d.confusion || {};
  const head = `<tr><th>标注 \\ 预测</th>${labels.map((g) => `<th>${g}</th>`).join("")}</tr>`;
  const rows = labels.map((label) => {
    const row = confusion[label] || {};
    return `<tr><th>${label}</th>${labels.map((g) => {
      const n = row[g] || 0;
      const cls = label === g ? "diag" : (n ? "bad" : "");
      return `<td class="${cls}">${n}</td>`;
    }).join("")}</tr>`;
  }).join("");

  const mismatches = (d.mismatches || []).map((m) => `
    <div class="mismatch">
      <div class="top"><span class="name">${esc(m.company || m.id)}</span>
        <span>${badge(m.label)} → ${badge(m.predicted)} <span class="muted small">${m.score} 分</span></span></div>
      <div class="muted small" style="margin-top:4px">${esc(m.subject || "")}</div>
      <ul>${(m.reasons || []).slice(0, 3).map((r) => `<li>${esc(r)}</li>`).join("")}</ul>
    </div>`).join("") || `<div class="muted small">没有不一致样本 🎉</div>`;

  $("view-eval").innerHTML = `
    <div class="eval-hero">
      <div class="kpi"><div class="label">与人工标注一致率</div><div class="value">${Math.round((d.agreement || 0) * 100)}%</div><div class="hint">${d.total} 条带标注询盘 · 目标 ≥ 85%</div></div>
      <div class="kpi"><div class="label">完全一致</div><div class="value">${Math.round((d.agreement || 0) * d.total)}<span style="font-size:14px"> / ${d.total}</span></div><div class="hint">分级逻辑可解释、可逐条回查</div></div>
      <div class="kpi"><div class="label">误报风险</div><div class="value">${d.total - Math.round((d.agreement || 0) * d.total)}</div><div class="hint">不一致样本会列出原因，便于校准</div></div>
      <div class="kpi"><div class="label">评估方式</div><div class="value" style="font-size:18px">离线回放</div><div class="hint">与线上同一套代码，改规则即复测</div></div>
    </div>
    <div class="eval-cols">
      <div class="panel">
        <div class="panel-head"><h2>各等级表现</h2><span class="muted small">精确率 / 召回率</span></div>
        <div class="grid" style="grid-template-columns:1fr 1fr;gap:10px">${gradeCards}</div>
        <div class="panel-head" style="margin-top:18px"><h2>混淆矩阵</h2><span class="muted small">行=标注，列=预测</span></div>
        <table class="matrix">${head}${rows}</table>
        <div class="legend"><span><i style="background:#ecfdf5;border:1px solid #a7f3d0"></i>判对</span><span><i style="background:#fff1f3;border:1px solid #fecdca"></i>判错</span></div>
      </div>
      <div class="panel">
        <div class="panel-head"><h2>不一致样本</h2><span class="muted small">优先校准这些</span></div>
        ${mismatches}
      </div>
    </div>`;
}

/* ---------------- 审计 ---------------- */
async function loadEvents() {
  try {
    const data = await api("/api/v1/events");
    const list = Array.isArray(data) ? data : (data.items || []);
    const rows = list.map((e) => `
      <tr>
        <td class="mono">${fmtTime(e.at)}</td>
        <td>${esc(e.inquiry_id)}</td>
        <td>${esc(e.actor || "系统")}</td>
        <td>${esc(e.action)}</td>
        <td>${esc(e.detail || "")}</td>
      </tr>`).join("");
    $("view-events").innerHTML = `
      <div class="panel">
        <div class="panel-head"><h2>最近 100 条操作</h2><span class="muted small">接入 / 改稿 / 通过 / 转人工 / 归档 全量留痕</span></div>
        <table class="table">
          <thead><tr><th>时间</th><th>询盘</th><th>操作人</th><th>动作</th><th>详情</th></tr></thead>
          <tbody>${rows || `<tr><td colspan="5" class="muted">暂无记录</td></tr>`}</tbody>
        </table>
      </div>`;
  } catch (err) { toast(err.message, true); }
}

/* ---------------- 事件绑定 ---------------- */
document.addEventListener("click", (e) => {
  const nav = e.target.closest(".nav-item");
  if (nav) { setView(nav.dataset.view); return; }

  const open = e.target.closest("[data-open]");
  if (open) {
    if (state.view !== "inbox") {
      state.grade = "all"; state.status = "all"; state.q = "";
      document.querySelectorAll("#gradeChips .chip").forEach((c) => c.classList.toggle("active", c.dataset.grade === "all"));
      $("statusSelect").value = "all";
      $("searchInput").value = "";
      state.currentId = open.dataset.open;
      setView("inbox");
    } else {
      selectInquiry(open.dataset.open);
    }
    return;
  }

  const goto = e.target.closest("[data-goto]");
  if (goto) { setView(goto.dataset.goto); return; }

  const actBtn = e.target.closest("[data-act]");
  if (actBtn) { act(actBtn.dataset.act); return; }
});

document.querySelectorAll("#gradeChips .chip").forEach((chip) => {
  chip.addEventListener("click", () => {
    state.grade = chip.dataset.grade;
    document.querySelectorAll("#gradeChips .chip").forEach((c) => c.classList.toggle("active", c === chip));
    loadInbox();
  });
});

$("statusSelect").addEventListener("change", (e) => { state.status = e.target.value; loadInbox(); });

let searchTimer = null;
$("searchInput").addEventListener("input", (e) => {
  clearTimeout(searchTimer);
  searchTimer = setTimeout(() => { state.q = e.target.value.trim(); loadInbox(); }, 300);
});

$("simulateBtn").addEventListener("click", simulate);
$("refreshBtn").addEventListener("click", () => setView(state.view));

setView("dashboard");
