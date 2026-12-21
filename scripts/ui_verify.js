/* UI 冒烟验证：用 Chrome DevTools Protocol 检查新栈前端渲染与交互（无需人工点页面）。 */
"use strict";

const http = require("http");

const BASE = "http://127.0.0.1:8765";
const CDP_PORT = 9223;

function getJson(path) {
  return new Promise((resolve, reject) => {
    http.get({ host: "127.0.0.1", port: CDP_PORT, path }, (res) => {
      let data = "";
      res.on("data", (c) => (data += c));
      res.on("end", () => {
        try { resolve(JSON.parse(data)); } catch (e) { reject(e); }
      });
    }).on("error", reject);
  });
}

class WS {
  constructor(url) { this.url = url; this.id = 0; this.pending = new Map(); this.events = []; }
  open() {
    return new Promise((resolve, reject) => {
      this.ws = new WebSocket(this.url);
      this.ws.onopen = () => resolve();
      this.ws.onerror = (e) => reject(new Error("ws error"));
      this.ws.onmessage = (msg) => {
        const data = JSON.parse(msg.data);
        if (data.id && this.pending.has(data.id)) {
          const { res, rej } = this.pending.get(data.id);
          this.pending.delete(data.id);
          if (data.error) rej(new Error(data.error.message)); else res(data.result);
        } else if (data.method) {
          this.events.push(data);
        }
      };
    });
  }
  send(method, params = {}) {
    const id = ++this.id;
    this.ws.send(JSON.stringify({ id, method, params }));
    return new Promise((res, rej) => this.pending.set(id, { res, rej }));
  }
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function main() {
  const targets = await getJson("/json/list");
  const page = targets.find((t) => t.type === "page");
  if (!page) throw new Error("no page target");
  const ws = new WS(page.webSocketDebuggerUrl);
  await ws.open();
  await ws.send("Runtime.enable");
  await ws.send("Log.enable");
  await ws.send("Page.enable");
  await ws.send("Page.navigate", { url: BASE + "/" });
  await sleep(2800);

  const evaluate = async (expr) => {
    const r = await ws.send("Runtime.evaluate", { expression: expr, awaitPromise: true, returnByValue: true });
    if (r.exceptionDetails) throw new Error(r.exceptionDetails.text + " " + (r.exceptionDetails.exception || {}).description);
    return r.result.value;
  };

  const checks = {};
  checks.dashboard = JSON.parse(await evaluate(`JSON.stringify({
    title: document.title,
    kpis: [...document.querySelectorAll('.kpi .value')].map(e => e.textContent.trim()),
    gradeBadges: document.querySelectorAll('.badge').length,
    hasErrorToast: !!document.querySelector('.toast.error.show')
  })`));

  await evaluate("setView('inbox')");
  await sleep(1800);
  checks.inbox = JSON.parse(await evaluate(`JSON.stringify({
    rows: document.querySelectorAll('.inq-row').length,
    detailReady: !!document.getElementById('draftText'),
    detailTitle: (document.querySelector('.detail-company') || {}).textContent || '',
    draftLen: (document.getElementById('draftText') || {}).value ? document.getElementById('draftText').value.length : 0,
    hasApproveBtn: !!document.querySelector('[data-act="approve"]')
  })`));

  await evaluate("setView('eval')");
  await sleep(1500);
  checks.eval = JSON.parse(await evaluate(`JSON.stringify({
    kpiCount: document.querySelectorAll('#view-eval .kpi').length,
    tableRows: document.querySelectorAll('#view-eval table tr').length,
    agreement: (document.querySelector('#view-eval .agreement, #view-eval .big') || {}).textContent || ''
  })`));

  await evaluate("setView('events')");
  await sleep(1200);
  checks.events = JSON.parse(await evaluate(`JSON.stringify({
    items: document.querySelectorAll('.tl-item, .event-row, #eventList li').length,
    bodyLen: document.getElementById('view-events').innerText.length
  })`));

  await evaluate("setView('inbox')");
  await sleep(1500);
  await evaluate("selectInquiry('INQ-0005')");
  await sleep(1200);
  checks.detail = JSON.parse(await evaluate(`JSON.stringify({
    title: document.querySelector('.detail-company') ? document.querySelector('.detail-company').textContent : '',
    draftLang: (document.getElementById('draftText') || {}).value || '',
    timeline: document.querySelectorAll('.tl-item').length,
    badges: [...document.querySelectorAll('.badge')].map(e => e.textContent.trim())
  })`));

  const consoleErrors = ws.events
    .filter((e) => (e.method === "Runtime.consoleAPICalled" && e.params.type === "error") || e.method === "Log.entryAdded")
    .map((e) => JSON.stringify(e.params).slice(0, 300));
  checks.consoleErrors = consoleErrors;

  console.log(JSON.stringify(checks, null, 2));
  ws.ws.close();
}

main().catch((err) => { console.error("FAIL", err.message); process.exit(1); });