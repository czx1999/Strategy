/* Sequoia-X 桌面端前端逻辑（原生 JS，无外部依赖） */
'use strict';

const $ = (sel, root = document) => root.querySelector(sel);
const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));

const ICONS = {
  overview: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7.5" height="7.5" rx="1.8"/><rect x="13.5" y="3" width="7.5" height="7.5" rx="1.8"/><rect x="3" y="13.5" width="7.5" height="7.5" rx="1.8"/><rect x="13.5" y="13.5" width="7.5" height="7.5" rx="1.8"/></svg>',
  selection: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"><path d="M4 6h16M7 12h10M10 18h4"/></svg>',
  history: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M12 7v5.2l3.2 2"/></svg>',
  stats: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M5 20v-7M12 20V4M19 20v-11"/></svg>',
  settings: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="12" cy="12" r="3.2"/><path d="M12 2.6v2.8M12 18.6v2.8M2.6 12h2.8M18.6 12h2.8M5.3 5.3l2 2M16.7 16.7l2 2M18.7 5.3l-2 2M7.3 16.7l-2 2"/></svg>',
  lhb: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 8.5h15M15.5 5L19 8.5 15.5 12"/><path d="M20 15.5H5M8.5 12L5 15.5 8.5 19"/></svg>',
  info: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="12" cy="12" r="9"/><path d="M12 11v5.5M12 7.4v.2"/></svg>',
  refresh: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M20 11a8 8 0 1 0-1.8 6.4"/><path d="M20 4.5V11h-6.5"/></svg>',
  play: '<svg viewBox="0 0 24 24" fill="currentColor"><path d="M7 4.8l12.5 7.2L7 19.2z"/></svg>',
  send: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M21.5 2.5L11 13"/><path d="M21.5 2.5l-6.8 19-3.7-8.5-8.5-3.7z"/></svg>',
  download: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3v12M7.5 10.5L12 15l4.5-4.5M4.5 20.5h15"/></svg>',
  search: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="11" cy="11" r="6.5"/><path d="M20 20l-4.2-4.2"/></svg>',
  external: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 4h6v6M20 4l-9 9M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5"/></svg>',
  calendar: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><rect x="3.5" y="5" width="17" height="15.5" rx="2.5"/><path d="M3.5 10h17M8 3v4M16 3v4"/></svg>',
  layers: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l9 5-9 5-9-5 9-5z"/><path d="M3 13l9 5 9-5"/></svg>',
  db: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><ellipse cx="12" cy="5.5" rx="7.5" ry="3"/><path d="M4.5 5.5v6c0 1.7 3.4 3 7.5 3s7.5-1.3 7.5-3v-6M4.5 11.5v6c0 1.7 3.4 3 7.5 3s7.5-1.3 7.5-3v-6"/></svg>',
  target: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><circle cx="12" cy="12" r="8.5"/><circle cx="12" cy="12" r="4.5"/><circle cx="12" cy="12" r="1" fill="currentColor"/></svg>',
  inbox: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M3.5 13.5l2.7-7.5h11.6l2.7 7.5v5a1.5 1.5 0 0 1-1.5 1.5H5a1.5 1.5 0 0 1-1.5-1.5z"/><path d="M3.5 13.5h4.8l1.5 2.5h4.4l1.5-2.5h4.8"/></svg>',
};

const PAGE_META = {
  overview: ['概览', '数据状态与今日工作台'],
  selection: ['选股结果', '查看命中股票、入选原因与雪球链接'],
  lhb: ['龙虎榜', '每日交易公开信息 · 买入前五 / 卖出前五席位'],
  history: ['历史记录', '每次选股运行的时间与结果存档'],
  stats: ['策略统计', '基于全部历史数据的策略信号表现回测'],
  settings: ['设置', '飞书推送、数据目录与策略说明'],
};

const WEEKDAYS = ['周日', '周一', '周二', '周三', '周四', '周五', '周六'];

const state = {
  page: 'overview',
  overview: null,
  strategies: [],
  settings: null,
  runs: [],
  runDetail: null,
  runDetailId: null,
  analytics: null,
  analyticsLoading: false,
  historyLoaded: false,
  lhb: null,
  lhbDate: '',
  lhbQuery: '',
  lhbExpanded: {},
  lhbFocus: '',
  lhbStock: null,
  task: null,
  filter: 'all',
  search: '',
  statWindow: 'all',
  pollTimer: null,
};

// ── 工具 ──
function esc(v) {
  return String(v == null ? '' : v).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
}
function fmtInt(n) { return Number(n || 0).toLocaleString('en-US'); }
function weekdayOf(dateStr) {
  const d = new Date(dateStr + 'T00:00:00');
  return isNaN(d.getTime()) ? '' : WEEKDAYS[d.getDay()];
}
function todayStr() {
  const d = new Date();
  const m = String(d.getMonth() + 1).padStart(2, '0');
  const day = String(d.getDate()).padStart(2, '0');
  return `${d.getFullYear()}-${m}-${day}`;
}
function daysBetween(a, b) {
  const da = new Date(a + 'T00:00:00'), db = new Date(b + 'T00:00:00');
  return Math.round((da - db) / 86400000);
}
function fmtPctNum(v) {
  if (v == null || isNaN(v)) return '—';
  return (v > 0 ? '+' : '') + Number(v).toFixed(2) + '%';
}
function signClass(v) {
  if (v == null || isNaN(v)) return 'weak';
  if (Number(v) > 0) return 'pos';
  if (Number(v) < 0) return 'neg';
  return 'weak';
}
function strategyColorClass(key) {
  const idx = state.strategies.findIndex((s) => s.key === key);
  return 's' + (idx >= 0 ? idx % 8 : 0);
}
function strategyMeta(key) {
  const s = state.strategies.find((x) => x.key === key);
  return s || { key, label: key, reason: '', short_reason: '' };
}
function labelOfStrategy(key) {
  const s = state.strategies.find((x) => x.key === key);
  return s ? s.label : key;
}
function isRunning() { return !!(state.task && state.task.status === 'running'); }

async function api(path, opts = {}) {
  const res = await fetch(path, { headers: { 'Content-Type': 'application/json' }, ...opts });
  let data = {};
  try { data = await res.json(); } catch (e) { data = { error: '响应解析失败' }; }
  if (!res.ok) throw new Error(data.message || data.error || ('HTTP ' + res.status));
  return data;
}

let toastTimer = null;
function toast(msg, type = 'ok') {
  const el = $('#toast');
  el.className = 'toast ' + type;
  el.textContent = msg;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { el.classList.add('hidden'); }, 3800);
}

// ── 任务轮询 ──
function startPolling() {
  if (state.pollTimer) return;
  state.pollTimer = setInterval(pollTask, 650);
  pollTask();
}
function stopPolling() {
  if (state.pollTimer) { clearInterval(state.pollTimer); state.pollTimer = null; }
}
async function pollTask() {
  let cur;
  try { cur = await api('/api/tasks/current'); } catch (e) { return; }
  const wasRunning = isRunning();
  state.task = cur;
  syncTaskDom();
  if (cur && cur.status && cur.status !== 'running' && cur.status !== 'idle') {
    stopPolling();
    if (cur.status === 'done') await onTaskDone(cur);
    else if (cur.status === 'error') await refreshAfterFailure();
  } else if (!wasRunning && cur && cur.status === 'running') {
    syncTaskDom();
  }
}

async function startTask(endpoint, body, title) {
  if (isRunning()) { toast('已有任务正在运行，请等待完成', 'warn'); return; }
  try {
    const res = await api(endpoint, { method: 'POST', body: JSON.stringify(body || {}) });
    if (res.error === 'busy') { toast(res.message || '已有任务正在运行', 'warn'); return; }
    state.task = { id: res.id, kind: '', title, status: 'running', progress: 0, stage: '准备中', logs: [] };
    syncTaskDom();
    if (state.page === 'overview') renderTaskSlot();
    startPolling();
  } catch (e) {
    toast('启动任务失败：' + e.message, 'err');
  }
}

async function onTaskDone(task) {
  const kind = task.kind;
  const result = task.result || {};
  if (kind === 'update') {
    const up = result;
    toast(`数据更新完成：最新数据日 ${up.data_date_after || '—'}`, up.status === 'ok' || up.status === 'up_to_date' ? 'ok' : 'warn');
    await refreshOverview();
    if (state.page === 'overview') renderOverview();
  } else if (kind === 'select' || kind === 'pipeline') {
    const detail = kind === 'pipeline' ? (result.selection || {}) : result;
    if (detail && detail.id) {
      state.runDetailId = detail.id;
      state.runDetail = detail;
      state.filter = 'all';
      state.search = '';
    }
    await refreshOverview();
    await refreshRunsList();
    if (detail && detail.push_error) toast('选股完成，但飞书推送失败：' + detail.push_error, 'warn');
    else if (detail && detail.pushed) toast(`选股完成并已推送飞书（${detail.push_cards} 张卡片）`, 'ok');
    else toast(`选股完成：去重 ${detail.unique_count || 0} 只`, 'ok');
    if (state.page === 'overview') renderOverview();
    else if (state.page === 'selection') renderSelection();
    else if (state.page === 'history') renderHistory();
  } else if (kind === 'push') {
    toast(`飞书推送成功（${result.cards || 0} 张卡片）`, 'ok');
    await refreshOverview();
    await refreshRunsList();
    if (state.runDetail && state.runDetail.id === result.run_id) {
      state.runDetail = await api('/api/runs/' + result.run_id);
    }
    if (state.page === 'selection') renderSelection();
    else if (state.page === 'history') renderHistory();
    else if (state.page === 'overview') renderOverview();
  } else if (kind === 'analytics') {
    state.analytics = null;
    toast('策略统计已刷新', 'ok');
    if (state.page === 'stats') { await loadAnalytics(); renderStats(); }
    await refreshOverview();
    if (state.page === 'overview') renderOverview();
  }
  syncTaskDom();
}

async function refreshAfterFailure() {
  const t = state.task || {};
  toast('任务失败：' + (t.error || t.stage || '未知错误'), 'err');
  try { await refreshOverview(); } catch (e) { /* ignore */ }
  if (state.page === 'overview') renderOverview();
  else if (state.page === 'selection') renderSelection();
  else if (state.page === 'history') renderHistory();
  else if (state.page === 'stats') renderStats();
}

// ── 侧栏、顶部 ──
function renderNavIcons() {
  $$('[data-icon]').forEach((el) => { el.innerHTML = ICONS[el.dataset.icon] || ''; });
}
function updateSidebar() {
  const ov = state.overview || {};
  const foot = $('#footDataDate');
  const running = isRunning();
  if (foot) {
    foot.innerHTML = `<span class="dot ${running ? 'dot-run' : (ov.latest_date ? 'dot-live' : 'dot-idle')}"></span><span>${running ? '任务进行中…' : ('数据日 ' + (ov.latest_date || '—'))}</span>`;
  }
  const badge = $('#navSelectionBadge');
  if (badge) badge.textContent = ov.latest_run ? ov.latest_run.unique_count : '';
  const ver = $('#footVersion');
  if (ver) ver.textContent = 'Sequoia-X' + (state.settings && state.settings.app_version ? ' v' + state.settings.app_version : '');
}
function updateGlobalPill() {
  const el = $('#globalTaskPill');
  const t = state.task;
  if (!el) return;
  if (!t || !t.id || t.status === 'idle' || !t.status) { el.className = 'task-pill hidden'; return; }
  el.classList.remove('hidden', 'done', 'error');
  if (t.status === 'running') {
    el.innerHTML = `<span class="spinner dark" style="border-color:rgba(146,88,10,.25);border-top-color:#92580a"></span>${esc(t.title || '任务')} · ${t.progress || 0}%`;
  } else if (t.status === 'done') {
    el.classList.add('done');
    el.innerHTML = `✓ 最近任务完成：${esc(t.title || '')}`;
  } else if (t.status === 'error') {
    el.classList.add('error');
    el.innerHTML = `✕ 任务失败：${esc(t.title || '')}`;
  }
}
function syncTaskDom() {
  updateGlobalPill();
  updateSidebar();
  if (state.page === 'overview') {
    renderTaskSlot();
    const running = isRunning();
    ['btnPipeline', 'btnUpdate', 'btnSelect'].forEach((id) => {
      const b = document.getElementById(id);
      if (b) b.disabled = running;
    });
  }
}

// ── 导航 ──
async function navigate(page, skipLoad) {
  const token = (state.navToken = (state.navToken || 0) + 1);
  state.page = page;
  $$('.nav-item').forEach((el) => el.classList.toggle('active', el.dataset.page === page));
  const meta = PAGE_META[page] || ['', ''];
  $('#pageTitle').textContent = meta[0];
  $('#pageSubtitle').textContent = meta[1];
  updateGlobalPill();
  const view = $('#view');
  if (page === 'overview') {
    if (!state.overview) { view.innerHTML = loadingHTML('加载概览…'); }
    try { await refreshOverview(); } catch (e) { if (state.navToken === token) view.innerHTML = errorHTML(e.message); return; }
    if (state.navToken !== token) return;
    renderOverview();
  } else if (page === 'selection') {
    await enterSelection();
    if (state.navToken !== token) return;
  } else if (page === 'lhb') {
    await enterLhb();
    if (state.navToken !== token) return;
  } else if (page === 'history') {
    await enterHistory();
    if (state.navToken !== token) return;
  } else if (page === 'stats') {
    await enterStats();
    if (state.navToken !== token) return;
  } else if (page === 'settings') {
    try { state.settings = await api('/api/settings'); } catch (e) { /* keep */ }
    if (state.navToken !== token) return;
    renderSettings();
  }
  if (state.navToken !== token) return;
  view.scrollTop = 0;
}

function loadingHTML(text) {
  return `<div class="inner"><div class="card loading-box"><div class="spinner dark"></div><div>${esc(text || '加载中…')}</div></div></div>`;
}
function errorHTML(msg) {
  return `<div class="inner"><div class="card loading-box"><div class="empty-ico">${ICONS.inbox}</div><div class="big">加载失败</div><div>${esc(msg || '')}</div></div></div>`;
}

async function refreshOverview() {
  state.overview = await api('/api/overview');
  if (!state.settings) {
    try { state.settings = await api('/api/settings'); } catch (e) { /* ignore */ }
  }
  updateSidebar();
}
async function refreshRunsList() {
  try { const d = await api('/api/runs?limit=100'); state.runs = d.runs || []; } catch (e) { /* ignore */ }
}

// ── 概览页 ──
function renderOverview() {
  const ov = state.overview || {};
  const view = $('#view');
  const latest = ov.latest_date;
  const today = todayStr();
  const stale = latest ? daysBetween(today, latest) : null;
  let dateSub = '暂无行情数据';
  if (latest) {
    const wd = weekdayOf(latest);
    if (stale > 4) dateSub = `${wd} · 距今天 ${stale} 天，建议更新数据`;
    else dateSub = `${wd} · 已更新至最近收盘`;
  }
  const range = ov.symbols_range && ov.symbols_range.length === 2 ? `${fmtInt(ov.symbols_range[0])}–${fmtInt(ov.symbols_range[1])}` : '—';
  const lr = ov.latest_run;

  const statsHtml = `
    <div class="stats-grid">
      <div class="stat">
        <div class="stat-ico">${ICONS.calendar}</div>
        <div class="stat-label">最新数据日</div>
        <div class="stat-value">${latest ? esc(latest) : '—'}</div>
        <div class="stat-sub">${esc(dateSub)}</div>
      </div>
      <div class="stat">
        <div class="stat-ico">${ICONS.layers}</div>
        <div class="stat-label">全市场股票数</div>
        <div class="stat-value">${fmtInt(ov.symbols)}<small>只</small></div>
        <div class="stat-sub">近 8 个交易日区间 ${range} 只</div>
      </div>
      <div class="stat">
        <div class="stat-ico">${ICONS.db}</div>
        <div class="stat-label">历史数据</div>
        <div class="stat-value">${fmtInt(ov.trading_days)}<small>个交易日</small></div>
        <div class="stat-sub">${fmtInt(ov.total_rows)} 行 · ${ov.db_size_mb || 0} MB</div>
      </div>
      <div class="stat">
        <div class="stat-ico">${ICONS.target}</div>
        <div class="stat-label">最近一次选股</div>
        <div class="stat-value">${lr ? fmtInt(lr.unique_count) : '—'}<small>只</small></div>
        <div class="stat-sub">${lr ? `${esc(lr.created_at)} · 命中 ${lr.total_matches} 条` : '尚未运行选股'}</div>
      </div>
    </div>`;

  const autoPush = state.settings ? !!state.settings.auto_push : true;
  const webhookOk = ov.webhook_configured;
  const opsHtml = `
    <div class="ops">
      <div class="ops-left">
        <div class="ops-title">今日工作台</div>
        <div class="ops-desc">更新行情 → 运行 8 个策略 → 汇总推送飞书${webhookOk ? '' : '（尚未配置飞书 Webhook）'}</div>
      </div>
      <div class="ops-actions">
        <label class="switch" title="勾选后，选股完成自动推送汇总卡片到飞书">
          <input type="checkbox" id="pushToggle" ${autoPush ? 'checked' : ''} /><span class="track"></span><span>完成后推送飞书</span>
        </label>
        <button class="btn btn-primary" id="btnPipeline" data-action="pipeline">${ICONS.play}一键更新并选股</button>
        <button class="btn btn-secondary" id="btnUpdate" data-action="update">仅更新数据</button>
        <button class="btn btn-secondary" id="btnSelect" data-action="select">仅选股</button>
      </div>
    </div>`;

  const daysHtml = (ov.recent_days || []).map((d) => {
    const maxRows = Math.max(...(ov.recent_days || []).map((x) => x.rows), 1);
    const pct = Math.max(4, Math.round((d.rows / maxRows) * 100));
    return `<tr>
      <td class="d-date">${esc(d.date)} <span style="color:var(--muted-2);font-family:inherit">${d.date === latest ? '· 最新' : ''}</span></td>
      <td style="width:42%"><div class="d-rows">${fmtInt(d.rows)} 只</div><div class="bar-track"><div class="bar-fill" style="width:${pct}%"></div></div></td>
      <td class="d-amt">${d.turnover_yi ? fmtInt(d.turnover_yi) + ' 亿' : '—'}</td>
    </tr>`;
  }).join('');
  const daysTable = (ov.recent_days || []).length
    ? `<table class="days-table">${daysHtml}</table>`
    : `<div class="empty-state"><div>暂无行情数据</div></div>`;

  let runDistHtml = '';
  if (lr) {
    const counts = lr.counts || {};
    const cntOf = (v) => (Array.isArray(v) ? v.length : Number(v) || 0);
    const maxCnt = Math.max(1, ...Object.values(counts).map(cntOf));
    const allKeys = state.strategies.length ? state.strategies.map((s) => s.key) : Object.keys(counts);
    const rows = allKeys.map((key) => {
      const cnt = cntOf(counts[key]);
      const meta = strategyMeta(key);
      const pct = cnt ? Math.max(2, Math.round((cnt / maxCnt) * 100)) : 0;
      return `<div class="dist-row" data-action="filter-strategy" data-key="${esc(key)}" title="点击查看 ${esc(meta.label)} 选股结果">
        <div class="dist-name"><span class="cdot dot-${strategyColorClass(key)}" style="width:7px;height:7px;border-radius:50%;display:inline-block"></span>${esc(meta.label)}</div>
        <div class="dist-bar"><div class="bar-fill" style="width:${pct}%"></div></div>
        <div class="dist-count ${cnt ? '' : 'zero'}">${cnt}</div>
      </div>`;
    }).join('');
    runDistHtml = `${rows}
      <div style="margin-top:10px;padding-top:10px;border-top:1px dashed var(--line-soft);display:flex;gap:16px;font-size:12.5px;color:var(--muted);flex-wrap:wrap">
        <span>命中 <b style="color:var(--ink)">${lr.total_matches}</b> 条</span>
        <span>去重 <b style="color:var(--ink)">${lr.unique_count}</b> 只</span>
        <span>已推送：<b style="color:${lr.pushed ? 'var(--down)' : 'var(--muted)'}">${lr.pushed ? '是' : '否'}</b></span>
      </div>`;
  } else {
    runDistHtml = `<div class="empty-state" style="padding:26px 10px">
      <div class="empty-ico">${ICONS.inbox}</div>
      <div class="big">还没有选股记录</div>
      <div style="margin-bottom:12px">点击下方按钮运行一次选股</div>
      <button class="btn btn-primary btn-sm" data-action="select">${ICONS.play}立即选股</button>
    </div>`;
  }

  view.innerHTML = `<div class="inner">
    ${statsHtml}
    ${opsHtml}
    <div id="taskSlot"></div>
    <div class="two-col">
      <div class="card">
        <div class="card-head">
          <div class="card-title">最近交易日 <span class="sub">近 8 个交易日 · 入库只数与成交额</span></div>
          <span class="pill">${latest ? esc(latest) : '—'}</span>
        </div>
        <div class="card-body">${daysTable}</div>
      </div>
      <div class="card">
        <div class="card-head">
          <div class="card-title">最近一次选股 <span class="sub">${lr ? esc(lr.created_at) : ''}</span></div>
          ${lr ? `<button class="btn-link" data-action="goto-selection">查看全部 →</button>` : ''}
        </div>
        <div class="card-body">${runDistHtml}</div>
      </div>
    </div>
  </div>`;
  renderTaskSlot();
  const running = isRunning();
  ['btnPipeline', 'btnUpdate', 'btnSelect'].forEach((id) => { const b = document.getElementById(id); if (b) b.disabled = running; });
}

function taskPanelHTML(t) {
  if (!t || !t.id || !t.status || t.status === 'idle') return '';
  const running = t.status === 'running', done = t.status === 'done', err = t.status === 'error';
  const statusTxt = running ? `${t.stage || '执行中'} · ${t.progress || 0}%` : (done ? `完成 · ${t.started_at || ''} – ${t.finished_at || ''}` : '执行失败');
  const logs = (t.logs || []).map((l) => `<div class="log-line ${esc(l.level || 'info')}"><span class="lt">${esc(l.t)}</span>${esc(l.msg)}</div>`).join('');
  let extra = '';
  const res = t.result || {};
  if (done && (t.kind === 'select' || t.kind === 'pipeline')) {
    const sel = t.kind === 'pipeline' ? (res.selection || {}) : res;
    const up = t.kind === 'pipeline' ? (res.update || {}) : null;
    const parts = [];
    if (up) parts.push(`数据日 ${esc(up.data_date_after || '—')}`);
    parts.push(`命中 ${sel.total_matches || 0} 条 / 去重 ${sel.unique_count || 0} 只`);
    parts.push(sel.pushed ? `已推送 ${sel.push_cards} 张卡片` : (sel.push_error ? `推送失败：${esc(sel.push_error)}` : '未推送飞书'));
    extra = `<div class="task-result"><div style="font-size:12.5px;color:var(--ink-2)">${parts.join(' · ')}</div>
      ${sel.id ? `<button class="btn btn-sm btn-primary" data-action="show-run" data-run-id="${sel.id}">查看选股结果 →</button>` : ''}</div>`;
  } else if (done && t.kind === 'update') {
    const up = res;
    const added = (up.added || []).map((a) => `${a.date} ${a.status === 'ok' ? '成功' : (a.status === 'holiday' ? '非交易日' : a.status)}${a.written ? '（' + a.written + ' 只，' + (a.source || '') + '）' : ''}`).join('；');
    extra = `<div class="task-result"><div style="font-size:12.5px;color:var(--ink-2)">最新数据日 ${esc(up.data_date_after || '—')}${added ? ' · ' + esc(added) : ''}</div>
      <button class="btn btn-sm btn-secondary" data-action="pipeline" ${isRunning() ? 'disabled' : ''}>接着跑选股 →</button></div>`;
  } else if (err) {
    extra = `<div class="task-result"><div style="font-size:12.5px;color:#b91c1c">${esc(t.error || '任务执行异常')}</div></div>`;
  }
  return `<div class="card task-panel">
    <div class="task-head">
      <div class="task-name">${running ? '<span class="spinner dark"></span>' : (done ? '✓' : '✕')}<span>${esc(t.title || '任务')}</span></div>
      <div class="task-status-txt ${err ? 'err' : ''}">${esc(statusTxt)}</div>
    </div>
    <div class="progress"><div class="progress-bar ${done ? 'done' : (err ? 'error' : '')}" style="width:${running ? Math.max(2, t.progress || 0) : 100}%"></div></div>
    <div class="logbox" id="taskLogbox">${logs || '<div class="log-line" style="color:#5b6b82">等待日志输出…</div>'}</div>
    ${extra}
  </div>`;
}

function renderTaskSlot() {
  const slot = document.getElementById('taskSlot');
  if (!slot) return;
  slot.innerHTML = taskPanelHTML(state.task);
  const lb = document.getElementById('taskLogbox');
  if (lb) lb.scrollTop = lb.scrollHeight;
}

// ── 选股结果页 ──
async function enterSelection() {
  const view = $('#view');
  if (state.runDetail && (!state.runDetailId || state.runDetail.id === state.runDetailId)) {
    renderSelection();
    return;
  }
  view.innerHTML = loadingHTML('加载选股结果…');
  try {
    if (state.runDetailId == null) {
      const d = await api('/api/runs?limit=1');
      if (!d.runs || !d.runs.length) { state.runDetail = null; renderSelection(); return; }
      state.runDetailId = d.runs[0].id;
    }
    state.runDetail = await api('/api/runs/' + state.runDetailId);
    renderSelection();
  } catch (e) {
    state.runDetail = null;
    view.innerHTML = errorHTML(e.message);
  }
}

// 兼容 openRun
async function openRun(id) {
  state.runDetailId = id;
  state.runDetail = null;
  state.filter = 'all';
  state.search = '';
  await navigate('selection');
}
window.openRun = openRun;

function renderSelection() {
  const view = $('#view');
  const d = state.runDetail;
  if (!d) {
    view.innerHTML = `<div class="inner"><div class="card empty-state">
      <div class="empty-ico">${ICONS.inbox}</div>
      <div class="big">还没有选股记录</div>
      <div style="margin-bottom:14px">回到概览页点击「一键更新并选股」或「仅选股」即可生成第一份结果</div>
      <button class="btn btn-primary" data-action="goto-overview">去概览页 →</button>
    </div></div>`;
    return;
  }
  const strats = d.strategies || [];
  const counts = {};
  strats.forEach((s) => { counts[s.key] = s.count; });
  const activeCount = strats.filter((s) => s.count > 0).length;

  const chips = [`<div class="chip ${state.filter === 'all' ? 'active' : ''}" data-action="filter-strategy" data-key="all">全部 <span class="cnt">${d.unique_count}</span></div>`]
    .concat(strats.map((s) => `<div class="chip ${state.filter === s.key ? 'active' : ''}" data-action="filter-strategy" data-key="${esc(s.key)}">
      <span class="cdot dot-${strategyColorClass(s.key)}"></span>${esc(s.label)} <span class="cnt">${s.count}</span></div>`)).join('');

  const pushedBadge = d.pushed
    ? `<span class="pill green">已推送${d.push_cards ? ' ' + d.push_cards + ' 张卡片' : ''}${d.push_at ? ' · ' + esc(d.push_at.slice(5, 16)) : ''}</span>`
    : `<span class="pill">未推送飞书</span>`;

  view.innerHTML = `<div class="inner">
    <div class="run-head">
      <div class="run-meta">
        <span class="pill red">记录 #${d.id}</span>
        <span>数据日 <b style="color:var(--ink)">${esc(d.data_date)}</b></span>
        <span>运行于 ${esc(d.created_at)}</span>
        <span>耗时 ${Number(d.duration_sec || 0).toFixed(1)}s</span>
        ${pushedBadge}
      </div>
      <div class="run-actions">
        <button class="btn btn-primary btn-sm" data-action="push-current-run" ${isRunning() ? 'disabled' : ''}>${ICONS.send}${d.pushed ? '重新推送飞书' : '推送飞书'}</button>
        <button class="btn btn-secondary btn-sm" data-action="export-csv">${ICONS.download}导出 CSV</button>
        <button class="btn btn-secondary btn-sm" data-action="refresh-selection">${ICONS.refresh}刷新</button>
      </div>
    </div>
    <div class="kpi-row">
      <div class="kpi"><div class="kpi-label">策略命中总数</div><div class="kpi-val">${fmtInt(d.total_matches)}<small>条</small></div></div>
      <div class="kpi"><div class="kpi-label">去重股票数</div><div class="kpi-val">${fmtInt(d.unique_count)}<small>只</small></div></div>
      <div class="kpi"><div class="kpi-label">多策略共振</div><div class="kpi-val">${fmtInt(d.overlap_count)}<small>只</small></div></div>
      <div class="kpi"><div class="kpi-label">命中策略数</div><div class="kpi-val">${activeCount}<small>/ ${strats.length}</small></div></div>
    </div>
    <div class="card">
      <div class="card-head" style="padding-bottom:4px">
        <div class="card-title">股票列表 <span class="sub" id="selCountTxt"></span></div>
      </div>
      <div class="card-body">
        <div class="chips" style="margin-bottom:10px">
          ${chips}
          <div class="search-wrap">${ICONS.search}<input class="search" id="selSearch" placeholder="搜索代码 / 名称" value="${esc(state.search)}" /></div>
        </div>
        <div class="table-wrap">
          <table class="data">
            <thead><tr><th style="width:86px">代码</th><th style="width:110px">名称</th><th style="width:230px">命中策略</th><th>入选原因</th><th style="width:142px">行情 / 席位</th></tr></thead>
            <tbody id="stockRows"></tbody>
          </table>
        </div>
      </div>
    </div>
  </div>`;
  renderStockRows();
}

function renderStockRows() {
  const d = state.runDetail;
  if (!d) return;
  const tbody = document.getElementById('stockRows');
  if (!tbody) return;
  const metaMap = {};
  (d.strategies || []).forEach((s) => { metaMap[s.key] = s; });
  const kw = (state.search || '').trim().toLowerCase();
  const rows = (d.stocks || []).filter((s) => {
    if (state.filter !== 'all' && !s.strategies.includes(state.filter)) return false;
    if (kw && !((s.symbol || '').toLowerCase().includes(kw) || (s.name || '').toLowerCase().includes(kw))) return false;
    return true;
  });
  const cnt = document.getElementById('selCountTxt');
  if (cnt) cnt.textContent = `共 ${d.unique_count} 只 · 当前显示 ${rows.length} 只`;

  if (!rows.length) {
    tbody.innerHTML = `<tr><td colspan="5"><div class="empty-state" style="padding:34px 10px"><div class="big">没有匹配的股票</div><div>换个关键词或切换策略筛选试试</div></div></td></tr>`;
    return;
  }
  tbody.innerHTML = rows.map((s) => {
    const tags = s.strategies.map((k) => `<span class="tag ${strategyColorClass(k)}">${esc(labelOfStrategy(k))}</span>`).join('');
    const reasons = s.strategies.map((k) => {
      const m = metaMap[k] || strategyMeta(k);
      return `<div><b>${esc(m.label)}</b> · ${esc(m.short_reason || m.reason || '')}</div>`;
    }).join('');
    return `<tr>
      <td><span class="code-cell">${esc(s.symbol)}</span></td>
      <td><span class="name-cell">${esc(s.name || '—')}</span></td>
      <td>${tags}</td>
      <td class="reason-cell">${reasons}</td>
      <td><div class="row-links">
        <a href="#" class="xq-link" data-action="open-xq" data-url="${esc(s.xueqiu)}">雪球 ${ICONS.external}</a>
        <button class="xq-link lhb-link" data-action="goto-lhb" data-code="${esc(s.symbol)}" title="查看该股近期龙虎榜买卖席位">席位</button>
      </div></td>
    </tr>`;
  }).join('');
}

// ── 龙虎榜页 ──
function fmtAmt(v) {
  const n = Number(v || 0);
  const a = Math.abs(n);
  if (a >= 1e8) return (n / 1e8).toFixed(2) + '亿';
  if (a >= 1e4) return Math.round(n / 1e4).toLocaleString('en-US') + '万';
  return Math.round(n).toLocaleString('en-US');
}
function fmtNet(v) {
  const n = Number(v || 0);
  if (!n) return '0';
  return (n > 0 ? '+' : '-') + fmtAmt(Math.abs(n));
}
function seatColHTML(kind, title, seats) {
  const rows = (seats || []).map((r, i) => `<tr>
      <td class="seat-rank">${i + 1}</td>
      <td class="seat-name" title="${esc(r.full || r.name || '')}">${esc(r.name || r.full || '—')}</td>
      <td class="r num">${fmtAmt(r.buy)}</td>
      <td class="r num muted">${fmtAmt(r.sell)}</td>
      <td class="r num ${Number(r.net) > 0 ? 'pos' : Number(r.net) < 0 ? 'neg' : 'weak'}">${fmtNet(r.net)}</td>
    </tr>`).join('');
  return `<div class="seat-col">
      <div class="seat-title ${kind}">${title}<span class="seat-cnt">${(seats || []).length} 席</span></div>
      <table class="seat-table">
        <colgroup><col style="width:24px"><col><col style="width:68px"><col style="width:68px"><col style="width:78px"></colgroup>
        <thead><tr><th>#</th><th>营业部</th><th class="r">买入</th><th class="r">卖出</th><th class="r">净额</th></tr></thead>
        <tbody>${rows || '<tr><td colspan="5" class="seat-empty">暂无席位数据</td></tr>'}</tbody>
      </table>
    </div>`;
}
function boardsHTML(boards) {
  return (boards || []).map((b) => {
    const netCls = Number(b.net_amt) > 0 ? 'pos' : Number(b.net_amt) < 0 ? 'neg' : '';
    return `<div class="lhb-board">
        <div class="lhb-board-head">
          <div class="lhb-board-title">${esc(b.name || b.label || '')}${b.explain ? `<span class="lhb-explain">${esc(b.explain)}</span>` : ''}</div>
          <div class="lhb-board-sums">
            <span>买入<b>${fmtAmt(b.buy_amt)}</b></span>
            <span>卖出<b>${fmtAmt(b.sell_amt)}</b></span>
            <span>净额<b class="${netCls}">${fmtNet(b.net_amt)}</b></span>
          </div>
        </div>
        <div class="seats-grid">
          ${seatColHTML('buy', '买入前五', b.buy)}
          ${seatColHTML('sell', '卖出前五', b.sell)}
        </div>
      </div>`;
  }).join('');
}
function lhbHay(s) {
  const parts = [s.code, s.name || ''];
  (s.boards || []).forEach((b) => {
    parts.push(b.name || '', b.label || '', b.explain || '');
    (b.buy || []).concat(b.sell || []).forEach((r) => parts.push(r.name || '', r.full || ''));
  });
  return parts.join(' ').toLowerCase();
}
function lhbCardHTML(s, hay) {
  const open = !!state.lhbExpanded[s.code];
  const chg = Number(s.change_rate || 0);
  const chgCls = chg > 0 ? 'pos' : chg < 0 ? 'neg' : '';
  const boards = s.boards || [];
  const tags = boards.map((b, i) => `<span class="lhb-tag ${i === 0 ? 'main' : ''}">${esc(b.label || b.name || '')}</span>`).join('');
  const net = Number(s.net_amt || 0);
  const netCls = net > 0 ? 'pos' : net < 0 ? 'neg' : '';
  const netTxt = net > 0 ? '净买' : net < 0 ? '净卖' : '净额';
  const sub = boards.length > 1 ? `含 ${boards.length} 个榜单` : ((boards[0] && boards[0].explain) || '');
  return `<div class="lhb-card ${open ? 'open' : ''}" data-code="${esc(s.code)}" data-hay="${esc(hay)}">
      <div class="lhb-head" role="button" tabindex="0" data-action="lhb-toggle" data-code="${esc(s.code)}">
        <div class="lhb-id"><span class="lhb-code">${esc(s.code)}</span><span class="lhb-name">${esc(s.name || '—')}</span></div>
        <div class="lhb-quote">
          <span class="chg ${chgCls}">${fmtPctNum(chg)}</span>
          <span>收 ${Number(s.close || 0).toFixed(2)}</span>
          <span>换手 ${Number(s.turnover_rate || 0).toFixed(2)}%</span>
        </div>
        <div class="lhb-tags">${tags}</div>
        <div class="lhb-net">
          <div class="net-main ${netCls}">${netTxt} ${fmtAmt(Math.abs(net))}</div>
          <div class="net-sub">${esc(sub)}</div>
        </div>
        <span class="lhb-caret">▾</span>
      </div>
      <div class="lhb-body-slot">${open ? boardsHTML(boards) : ''}</div>
    </div>`;
}
function renderLhb() {
  const view = $('#view');
  const d = state.lhb;
  if (!d) { view.innerHTML = loadingHTML('加载龙虎榜…'); return; }
  const stocks = d.stocks || [];
  const sum = d.summary || {};
  const today = d.today || '';
  const dates = (d.suggest_dates || []).slice(0, 6);
  const dateChips = dates.map((dt) => `<button class="date-chip ${dt === d.date ? 'active' : ''}" data-action="lhb-date" data-date="${esc(dt)}">${esc(dt.slice(5))}</button>`).join('');
  const notice = d.notice ? `<div class="lhb-notice">${ICONS.info}<span>${esc(d.notice)}</span>${d.prev_available ? `<button class="btn btn-secondary btn-sm" data-action="lhb-date" data-date="${esc(d.prev_available)}">查看 ${esc(d.prev_available)}</button>` : ''}</div>` : '';
  const offline = d.offline ? `<div class="lhb-notice">${ICONS.info}<span>网络请求失败，当前展示的是本地缓存数据${d.downloaded_at ? '（' + esc(d.downloaded_at) + '）' : ''}。</span></div>` : '';
  const topBuy = sum.top_buy;
  const topSell = sum.top_sell;
  const kpi = `<div class="kpi-row lhb-kpis">
      <div class="kpi"><div class="kpi-label">上榜个股</div><div class="kpi-val">${fmtInt(sum.total_stocks || 0)}<small>只</small></div></div>
      <div class="kpi"><div class="kpi-label">净买入 / 净卖出</div><div class="kpi-val">${fmtInt(sum.net_buy_count || 0)}<small>只 /</small> ${fmtInt(sum.net_sell_count || 0)}<small>只</small></div></div>
      <div class="kpi"><div class="kpi-label">净买额榜首</div><div class="kpi-val lhb-kpi-name"><span class="pos">${topBuy ? esc(topBuy.name || topBuy.code) : '—'}</span><small>${topBuy ? fmtNet(topBuy.net_amt) : ''}</small></div></div>
      <div class="kpi"><div class="kpi-label">净卖额榜首</div><div class="kpi-val lhb-kpi-name"><span class="neg">${topSell ? esc(topSell.name || topSell.code) : '—'}</span><small>${topSell ? fmtNet(topSell.net_amt) : ''}</small></div></div>
    </div>`;
  let listHTML = '';
  if (stocks.length) {
    listHTML = stocks.map((s) => lhbCardHTML(s, lhbHay(s))).join('');
  } else {
    listHTML = `<div class="card empty-state"><div class="empty-ico">${ICONS.lhb}</div><div class="big">${esc(d.date)} 暂无龙虎榜数据</div><div>${esc(d.notice || '该日期没有龙虎榜披露信息')}</div>${d.prev_available ? `<div style="margin-top:14px"><button class="btn btn-primary btn-sm" data-action="lhb-date" data-date="${esc(d.prev_available)}">查看 ${esc(d.prev_available)} 龙虎榜</button></div>` : ''}</div>`;
  }
  view.innerHTML = `<div class="inner lhb-page">
    ${notice}${offline}
    <div class="card lhb-toolbar">
      <div class="lhb-tool-left">
        <label class="lhb-date-label" title="选择日期">${ICONS.calendar}<input type="date" id="lhbDateInput" class="input date-input" value="${esc(d.date)}" max="${esc(today)}" /></label>
        <button class="btn btn-secondary btn-sm" data-action="lhb-query">查询</button>
        <div class="date-chips">${dateChips}</div>
      </div>
      <div class="lhb-tool-right">
        <div class="search-wrap">${ICONS.search}<input class="search" id="lhbSearch" placeholder="搜索代码 / 名称 / 营业部" value="${esc(state.lhbQuery)}" /></div>
        <button class="btn btn-secondary btn-sm" data-action="lhb-refresh">${ICONS.refresh}刷新</button>
      </div>
    </div>
    ${stocks.length || !d.published ? kpi : ''}
    <div id="lhbStockPanel"></div>
    <div class="lhb-list-head"><div class="lhb-count" id="lhbCount"></div><div class="lhb-sort-note">按龙虎榜净买额从高到低 · 点击个股展开买入前五 / 卖出前五席位</div></div>
    <div id="lhbList">${listHTML}</div>
    <div id="lhbEmptyHint" style="display:none"></div>
    <div class="lhb-foot">说明：龙虎榜为交易所收盘后披露的交易公开信息，通常在交易日 17:00 前后更新。交易所只公布每日「买入金额最大的前 5 名」与「卖出金额最大的前 5 名」营业部席位（每只股票每个榜单共 10 个席位；同一只股票可能因不同上榜原因同时进入多个榜单）。机构专用、深股通专用为合并披露，同一榜单可能出现多行。席位仅代表营业部名称，不代表真实交易者身份。数据来源为东方财富公开接口，仅供复盘参考，不构成投资建议。</div>
  </div>`;
  applyLhbFilter();
}
function applyLhbFilter() {
  const kw = (state.lhbQuery || '').trim().toLowerCase();
  let shown = 0;
  $$('.lhb-card').forEach((card) => {
    const hit = !kw || (card.dataset.hay || '').includes(kw);
    card.style.display = hit ? '' : 'none';
    if (hit) shown++;
  });
  const total = $$('.lhb-card').length;
  const cnt = $('#lhbCount');
  if (cnt) cnt.textContent = total ? (kw ? `匹配 ${shown} / ${total} 只` : `共 ${total} 只上榜个股`) : '';
  const hint = $('#lhbEmptyHint');
  if (hint) {
    const code = /^[0-9]{6}$/.test(kw) ? kw : '';
    if (total > 0 && kw && !shown) {
      hint.innerHTML = `<div class="lhb-no-match">当日榜单没有匹配「${esc(state.lhbQuery.trim())}」的个股或席位${code ? `<div style="margin-top:10px"><button class="btn btn-secondary btn-sm" data-action="lhb-lookup" data-code="${esc(code)}">查询 ${esc(code)} 近 60 天龙虎榜</button></div>` : ''}</div>`;
      hint.style.display = '';
    } else {
      hint.style.display = 'none';
      hint.innerHTML = '';
    }
  }
}
function toggleLhbCard(code) {
  if (!state.lhb || !code) return;
  const card = document.querySelector(`.lhb-card[data-code="${code}"]`);
  if (!card) return;
  const s = (state.lhb.stocks || []).find((x) => x.code === code);
  if (!s) return;
  const open = !state.lhbExpanded[code];
  state.lhbExpanded[code] = open;
  card.classList.toggle('open', open);
  const slot = card.querySelector('.lhb-body-slot');
  if (slot) slot.innerHTML = open ? boardsHTML(s.boards || []) : '';
}
async function enterLhb(refresh) {
  const view = $('#view');
  const qs = new URLSearchParams();
  if (state.lhbDate) qs.set('date', state.lhbDate);
  if (refresh) qs.set('refresh', '1');
  if (!state.lhb) view.innerHTML = loadingHTML('加载龙虎榜数据…');
  let data;
  try {
    data = await api('/api/lhb' + (qs.toString() ? '?' + qs.toString() : ''));
  } catch (e) {
    view.innerHTML = errorHTML('获取龙虎榜失败：' + e.message);
    return;
  }
  state.lhb = data;
  state.lhbDate = data.date || '';
  state.lhbStock = null;
  const focus = state.lhbFocus;
  state.lhbFocus = '';
  if (focus) {
    state.lhbQuery = focus;
    state.lhbExpanded[focus] = true;
  }
  renderLhb();
  if (focus) {
    const input = document.getElementById('lhbSearch');
    if (input) input.value = state.lhbQuery;
    applyLhbFilter();
    const found = (data.stocks || []).some((x) => x.code === focus);
    if (found) {
      const card = document.querySelector(`.lhb-card[data-code="${focus}"]`);
      if (card && card.scrollIntoView) card.scrollIntoView({ block: 'center', behavior: 'smooth' });
    } else {
      loadLhbStock(focus);
    }
  }
  if (data.offline) toast('网络请求失败，展示本地缓存数据', 'warn');
}
async function loadLhbStock(code) {
  const panel = $('#lhbStockPanel');
  if (!panel) return;
  panel.innerHTML = `<div class="card lhb-stock-panel"><div class="loading-box" style="padding:26px"><div class="spinner dark"></div><div>正在查询 ${esc(code)} 近 60 天龙虎榜记录…</div></div></div>`;
  try {
    const d = await api('/api/lhb/stock?code=' + encodeURIComponent(code));
    state.lhbStock = d;
    renderLhbStockPanel(d);
    if (panel.scrollIntoView) panel.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
  } catch (e) {
    panel.innerHTML = `<div class="card lhb-stock-panel"><div class="lhb-stock-head"><div class="lhb-stock-title"><span class="lhb-code">${esc(code)}</span> 近期龙虎榜</div><button class="btn btn-secondary btn-sm" data-action="lhb-stock-close">关闭</button></div><div class="hint" style="padding:0 18px 16px">查询失败：${esc(e.message)}</div></div>`;
  }
}
function renderLhbStockPanel(d) {
  const panel = $('#lhbStockPanel');
  if (!panel) return;
  const recs = d.records || [];
  const head = `<div class="lhb-stock-head">
      <div class="lhb-stock-title"><span class="lhb-code">${esc(d.code)}</span> <b>${esc(d.name || '')}</b><span class="sub">近 ${Number(d.days || 60)} 天龙虎榜 · 上榜 ${recs.length} 次</span></div>
      <button class="btn btn-secondary btn-sm" data-action="lhb-stock-close">关闭</button>
    </div>`;
  if (!recs.length) {
    panel.innerHTML = `<div class="card lhb-stock-panel">${head}<div class="hint" style="padding:0 18px 18px">近 ${Number(d.days || 60)} 天没有上过龙虎榜。</div></div>`;
    return;
  }
  const body = recs.map((r) => {
    const chg = Number(r.change_rate || 0);
    const chgCls = chg > 0 ? 'pos' : chg < 0 ? 'neg' : '';
    const netCls = Number(r.net_amt) > 0 ? 'pos' : Number(r.net_amt) < 0 ? 'neg' : '';
    return `<div class="lhb-stock-rec">
        <div class="lhb-rec-head">
          <span class="lhb-rec-date">${esc(r.date)}</span>
          <span class="chg ${chgCls}">${fmtPctNum(chg)}</span>
          <span>收 ${Number(r.close || 0).toFixed(2)}</span>
          <span>换手 ${Number(r.turnover_rate || 0).toFixed(2)}%</span>
          <span>净额 <b class="${netCls}">${fmtNet(r.net_amt)}</b></span>
        </div>
        ${boardsHTML(r.boards || [])}
      </div>`;
  }).join('');
  panel.innerHTML = `<div class="card lhb-stock-panel">${head}<div class="lhb-stock-body">${body}</div></div>`;
}

// ── 历史记录页 ──
async function enterHistory() {
  const view = $('#view');
  view.innerHTML = loadingHTML('加载历史记录…');
  try {
    const d = await api('/api/runs?limit=200');
    state.runs = d.runs || [];
    renderHistory();
  } catch (e) {
    view.innerHTML = errorHTML(e.message);
  }
}

function renderHistory() {
  const view = $('#view');
  const runs = state.runs || [];
  if (!runs.length) {
    view.innerHTML = `<div class="inner"><div class="card empty-state"><div class="empty-ico">${ICONS.history}</div><div class="big">暂无历史记录</div><div>每次运行选股都会自动存档到这里</div></div></div>`;
    return;
  }
  const rows = runs.map((r) => {
    const counts = r.counts || {};
    const active = Object.values(counts).filter((v) => (Array.isArray(v) ? v.length : Number(v) || 0) > 0).length;
    const pushCell = r.pushed
      ? `<span class="status-dot ok">● 已推送${r.push_cards ? ' ' + r.push_cards + ' 张' : ''}</span>`
      : `<span class="status-dot no">○ 未推送</span>`;
    return `<tr>
      <td><span class="run-id">#${r.id}</span></td>
      <td><b>${esc(r.data_date)}</b></td>
      <td>${esc(r.created_at)}</td>
      <td>${active} 个</td>
      <td style="font-weight:700">${fmtInt(r.total_matches)}</td>
      <td style="font-weight:700;color:var(--accent)">${fmtInt(r.unique_count)}</td>
      <td style="color:var(--muted)">${Number(r.duration_sec || 0).toFixed(1)}s</td>
      <td>${pushCell}</td>
      <td style="white-space:nowrap">
        <button class="btn-link" data-action="view-run" data-run-id="${r.id}">查看</button>
        <button class="btn-link" data-action="push-run" data-run-id="${r.id}">${r.pushed ? '重推飞书' : '推送飞书'}</button>
      </td>
    </tr>`;
  }).join('');
  view.innerHTML = `<div class="inner">
    <div class="card">
      <div class="card-head">
        <div class="card-title">运行记录 <span class="sub">共 ${runs.length} 条 · 按时间倒序</span></div>
        <button class="btn btn-secondary btn-sm" data-action="reload-history">${ICONS.refresh}刷新</button>
      </div>
      <div class="card-body">
        <div class="table-wrap">
          <table class="data">
            <thead><tr><th style="width:70px">记录</th><th style="width:112px">数据日</th><th style="width:160px">运行时间</th><th style="width:86px">命中策略</th><th style="width:92px">命中条数</th><th style="width:88px">去重只数</th><th style="width:70px">耗时</th><th style="width:140px">飞书</th><th style="width:130px">操作</th></tr></thead>
            <tbody>${rows}</tbody>
          </table>
        </div>
      </div>
    </div>
  </div>`;
}

// ── 策略统计页 ──
async function enterStats() {
  const view = $('#view');
  if (!state.analytics) {
    view.innerHTML = loadingHTML('正在计算策略历史统计（首次约需 20 秒）…');
    try { await loadAnalytics(); } catch (e) { view.innerHTML = errorHTML(e.message); return; }
  }
  renderStats();
}
async function loadAnalytics() {
  state.analyticsLoading = true;
  try {
    state.analytics = await api('/api/analytics');
  } finally {
    state.analyticsLoading = false;
  }
}

function renderStats() {
  const view = $('#view');
  const a = state.analytics;
  if (!a) { enterStats(); return; }
  const winKey = state.statWindow;
  const winLabel = (a.windows.find((w) => w.key === winKey) || { label: '' }).label;
  const tabs = a.windows.map((w) => `<div class="tab ${w.key === winKey ? 'active' : ''}" data-action="stat-window" data-key="${esc(w.key)}">${esc(w.label)}</div>`).join('');

  const cellHtml = (d, withBar) => {
    if (!d || !d.n) return `<div class="weak">—</div>`;
    const win = d.win;
    const barCls = win != null && win >= 50 ? '' : 'low';
    const bar = withBar ? `<div class="mini-bar-wrap"><div class="mini-bar"><i class="${barCls}" style="width:${Math.max(2, Math.min(100, win || 0))}%"></i></div><span class="win-val">${win.toFixed(1)}%</span></div>
      <div class="sub-d" style="margin-top:4px">均 <span class="${signClass(d.avg)}">${fmtPctNum(d.avg)}</span> · 中位 ${fmtPctNum(d.median)}</div>` : `<div><span class="win-val">${win.toFixed(1)}%</span></div><div class="sub-d" style="margin-top:2px">均 <span class="${signClass(d.avg)}">${fmtPctNum(d.avg)}</span></div>`;
    return bar;
  };

  const rows = Object.values(a.strategies).map((st) => {
    const w = st.windows[winKey] || {};
    return `<tr>
      <td><div class="strategy-name"><span class="cdot dot-s${Object.keys(a.strategies).indexOf(st.key) % 8}" style="width:8px;height:8px;border-radius:50%;display:inline-block"></span>${esc(st.label)}</div>
        <div class="sub-d">历史信号 ${fmtInt(st.total_signals)} 条</div></td>
      <td class="num">${w.signals != null ? fmtInt(w.signals) : '—'}</td>
      <td>${cellHtml(w.d1, false)}</td>
      <td>${cellHtml(w.d2, true)}</td>
      <td>${cellHtml(w.d3, true)}</td>
      <td>${cellHtml(w.d4, true)}</td>
    </tr>`;
  }).join('');

  view.innerHTML = `<div class="inner">
    <div class="notes">
      <b>口径：</b>信号日 t 收盘后选出，<b>t+1 开盘价买入</b>（A 股 T+1，当天不能卖出）。
      <b>d1</b> = 持有到 t+1 收盘（当日走势参考，当天不可卖）；<b>d2 / d3 / d4</b> = 持有到 t+2 / t+3 / t+4 收盘卖出。
      收益为毛利，未扣交易成本与滑点；定增公告依赖实时公告源，无历史信号，不参与统计。
    </div>
    <div class="stat-controls">
      <div class="tabs">${tabs}</div>
      <div style="display:flex;align-items:center;gap:12px;flex-wrap:wrap">
        <span class="stat-updated">数据日 ${esc(a.data_date)} · 更新于 ${esc(a.generated_at)}（${esc(winLabel)}窗口）</span>
        <button class="btn btn-secondary btn-sm" data-action="stats-refresh" ${isRunning() ? 'disabled' : ''}>${ICONS.refresh}重新统计</button>
      </div>
    </div>
    <div class="card">
      <div class="card-body" style="padding-top:14px">
        <div class="table-wrap">
          <table class="data stats">
            <thead>
              <tr>
                <th style="width:150px">策略</th>
                <th style="width:92px">信号数</th>
                <th style="width:150px">d1 · 次日走势</th>
                <th>d2 · 持有到第 2 日收盘卖</th>
                <th>d3 · 持有到第 3 日收盘卖</th>
                <th>d4 · 持有到第 4 日收盘卖</th>
              </tr>
            </thead>
            <tbody>${rows}</tbody>
          </table>
        </div>
        <div class="hint">注：胜率为正收益占比；d2/d3/d4 对应“t+1 开盘买入 → t+2/t+3/t+4 收盘卖出”。信号数随所选时间窗口变化，历史规律不代表未来收益。</div>
      </div>
    </div>
  </div>`;
}

// ── 设置页 ──
function renderSettings() {
  const view = $('#view');
  const s = state.settings || {};
  const strategies = state.strategies || [];
  const stratHtml = strategies.map((st, i) => `<div class="strategy-item">
    <div class="sn"><span class="cdot dot-s${i % 8}" style="width:8px;height:8px;border-radius:50%;display:inline-block"></span>${esc(st.label)}</div>
    <div class="sr">${esc(st.reason || '')}</div>
  </div>`).join('');
  view.innerHTML = `<div class="inner"><div class="settings-grid">
    <div class="card">
      <div class="card-head"><div class="card-title">飞书推送</div>${s.webhook_configured ? '<span class="pill green">已配置</span>' : '<span class="pill amber">未配置</span>'}</div>
      <div class="card-body">
        <div class="set-row">
          <div>
            <div class="set-label">Webhook 地址</div>
            <div class="set-desc">用于接收选股汇总卡片和明细卡片。已保存的地址不会在界面中显示；填写新地址后保存即可替换。</div>
          </div>
        </div>
        <div class="set-row" style="border-bottom:none;padding-top:6px">
          <div class="set-ctrl" style="justify-content:flex-start;flex:1">
            <input class="input" type="password" id="webhookInput" placeholder="输入新的飞书 Webhook 地址" autocomplete="off" style="flex:1;min-width:260px" />
            <button class="btn btn-primary btn-sm" data-action="save-webhook">保存</button>
            <button class="btn btn-secondary btn-sm" data-action="test-push" ${s.webhook_configured ? '' : 'disabled'}>发送测试消息</button>
            ${s.webhook_configured ? '<button class="btn btn-danger-ghost btn-sm" data-action="clear-webhook">清除配置</button>' : ''}
          </div>
        </div>
        <div class="set-row">
          <div>
            <div class="set-label">选股完成后默认推送飞书</div>
            <div class="set-desc">控制概览页「完成后推送飞书」开关的默认状态；运行时仍可临时勾选或取消。</div>
          </div>
          <div class="set-ctrl">
            <label class="switch light"><input type="checkbox" id="autoPushToggle" ${s.auto_push ? 'checked' : ''} /><span class="track"></span></label>
          </div>
        </div>
      </div>
    </div>

    <div class="card">
      <div class="card-head"><div class="card-title">数据存储</div></div>
      <div class="card-body">
        <dl class="kv">
          <dt>数据目录</dt><dd class="mono" style="font-size:12px">${esc(s.data_dir || '')}</dd>
          <dt>最新数据日</dt><dd>${esc(s.latest_date || '—')}</dd>
        </dl>
        <div class="hint">行情数据库、股票名称缓存、选股历史与统计缓存都保存在上述目录中。数据更新支持 Baostock 主源，不可用时自动切换新浪源（历史日线 / 收盘快照 / 分钟线兜底）。</div>
      </div>
    </div>

    <div class="card">
      <div class="card-head"><div class="card-title">关于 <span class="sub">Sequoia-X v${esc(s.app_version || '')}</span></div></div>
      <div class="card-body">
        <div style="font-size:13px;font-weight:700;margin-bottom:10px">策略清单（${strategies.length} 个）</div>
        <div class="strategy-list">${stratHtml}</div>
        <div class="hint" style="margin-top:14px">所有策略严格按代码原条件执行；统计与回测为历史数据复盘，不构成投资建议，历史规律不代表未来收益。</div>
      </div>
    </div>
  </div></div>`;
}

// ── 动作处理 ──
function getPushChecked() {
  const el = document.getElementById('pushToggle');
  if (el) return !!el.checked;
  return state.settings ? !!state.settings.auto_push : true;
}

async function exportCSV() {
  if (!state.runDetail) return;
  try {
    const res = await api('/api/export_csv', { method: 'POST', body: JSON.stringify({ run_id: state.runDetail.id }) });
    toast(`CSV 已导出：${res.path}`, 'ok');
  } catch (e) { toast('导出失败：' + e.message, 'err'); }
}

async function openXueqiu(url) {
  try { await api('/api/open_url', { method: 'POST', body: JSON.stringify({ url }) }); }
  catch (e) { toast('打开链接失败：' + e.message, 'err'); }
}

async function handleAction(action, el) {
  if (!action) return;
  switch (action) {
    case 'pipeline':
      await startTask('/api/tasks/pipeline', { push: getPushChecked() }, '一键更新并选股');
      break;
    case 'update':
      await startTask('/api/tasks/update', {}, '更新行情数据');
      break;
    case 'select':
      await startTask('/api/tasks/select', { push: getPushChecked() }, '执行选股');
      break;
    case 'goto-selection':
      state.runDetailId = null; state.runDetail = null;
      await navigate('selection');
      break;
    case 'goto-overview':
      await navigate('overview');
      break;
    case 'goto-lhb': {
      state.lhbFocus = (el.dataset.code || '').trim();
      state.lhbDate = '';
      state.lhbQuery = '';
      state.lhbExpanded = {};
      await navigate('lhb');
      break;
    }
    case 'lhb-date': {
      const dt = el.dataset.date || '';
      if (!dt) break;
      state.lhbDate = dt;
      state.lhbQuery = '';
      state.lhbExpanded = {};
      state.lhbFocus = '';
      await enterLhb();
      break;
    }
    case 'lhb-query': {
      const input = document.getElementById('lhbDateInput');
      state.lhbDate = (input && input.value) ? input.value : '';
      state.lhbQuery = '';
      state.lhbExpanded = {};
      state.lhbFocus = '';
      await enterLhb();
      break;
    }
    case 'lhb-refresh':
      await enterLhb(true);
      break;
    case 'lhb-toggle':
      toggleLhbCard(el.dataset.code || '');
      break;
    case 'lhb-lookup':
      await loadLhbStock(el.dataset.code || '');
      break;
    case 'lhb-stock-close': {
      state.lhbStock = null;
      const p = document.getElementById('lhbStockPanel');
      if (p) p.innerHTML = '';
      break;
    }
    case 'show-run': {
      const id = parseInt(el.dataset.runId, 10);
      await openRun(id);
      break;
    }
    case 'push-current-run':
      if (state.runDetail) await startTask('/api/tasks/push_run', { run_id: state.runDetail.id }, '推送飞书');
      break;
    case 'refresh-selection':
      if (state.runDetailId != null) { state.runDetail = await api('/api/runs/' + state.runDetailId); renderSelection(); }
      break;
    case 'export-csv':
      await exportCSV();
      break;
    case 'open-xq':
      await openXueqiu(el.dataset.url || '');
      break;
    case 'filter-strategy': {
      const key = el.dataset.key || 'all';
      if (state.page === 'selection') {
        state.filter = key; state.search = '';
        renderSelection();
      } else if (state.page === 'overview') {
        const lr = state.overview && state.overview.latest_run;
        if (lr) { state.filter = key; state.search = ''; await openRun(lr.id); }
      }
      break;
    }
    case 'view-run': {
      const id = parseInt(el.dataset.runId, 10);
      await openRun(id);
      break;
    }
    case 'push-run': {
      const id = parseInt(el.dataset.runId, 10);
      await startTask('/api/tasks/push_run', { run_id: id }, '推送飞书');
      break;
    }
    case 'reload-history':
      await enterHistory();
      break;
    case 'stat-window':
      state.statWindow = el.dataset.key || 'all';
      renderStats();
      break;
    case 'stats-refresh':
      await startTask('/api/tasks/analytics_refresh', {}, '刷新策略统计');
      break;
    case 'save-webhook': {
      const input = document.getElementById('webhookInput');
      const val = (input && input.value || '').trim();
      if (!val) { toast('请输入 Webhook 地址', 'warn'); break; }
      if (!/^https?:\/\//i.test(val)) { toast('Webhook 地址格式不正确', 'warn'); break; }
      try {
        await api('/api/settings', { method: 'POST', body: JSON.stringify({ webhook: val }) });
        if (input) input.value = '';
        state.settings = await api('/api/settings');
        if (state.overview) state.overview.webhook_configured = state.settings.webhook_configured;
        toast('Webhook 已保存', 'ok');
        renderSettings();
      } catch (e) { toast('保存失败：' + e.message, 'err'); }
      break;
    }
    case 'clear-webhook': {
      try {
        await api('/api/settings', { method: 'POST', body: JSON.stringify({ clear_webhook: true }) });
        state.settings = await api('/api/settings');
        if (state.overview) state.overview.webhook_configured = false;
        toast('已清除 Webhook 配置', 'ok');
        renderSettings();
      } catch (e) { toast('清除失败：' + e.message, 'err'); }
      break;
    }
    case 'test-push': {
      try {
        const btn = el; btn.disabled = true; btn.textContent = '发送中…';
        const res = await api('/api/settings/test_push', { method: 'POST', body: '{}' });
        toast(res.message || (res.ok ? '发送成功' : '发送失败'), res.ok ? 'ok' : 'err');
      } catch (e) { toast('测试失败：' + e.message, 'err'); }
      renderSettings();
      break;
    }
    default:
      break;
  }
}

// ── 事件绑定与初始化 ──
function bindEvents() {
  document.addEventListener('click', async (ev) => {
    const nav = ev.target.closest('.nav-item');
    if (nav) { await navigate(nav.dataset.page); return; }
    const el = ev.target.closest('[data-action]');
    if (el) {
      if (el.tagName === 'A') ev.preventDefault();
      await handleAction(el.dataset.action, el);
    }
  });

  document.addEventListener('change', async (ev) => {
    const t = ev.target;
    if (t && t.id === 'pushToggle') {
      state.settings = state.settings || {};
      state.settings.auto_push = !!t.checked;
      try { await api('/api/settings', { method: 'POST', body: JSON.stringify({ auto_push: !!t.checked }) }); } catch (e) { /* ignore */ }
    } else if (t && t.id === 'autoPushToggle') {
      const val = !!t.checked;
      try {
        await api('/api/settings', { method: 'POST', body: JSON.stringify({ auto_push: val }) });
        state.settings = await api('/api/settings');
        toast(val ? '已开启：选股后默认推送飞书' : '已关闭：选股后默认不推送', 'ok');
      } catch (e) { toast('保存失败：' + e.message, 'err'); }
    } else if (t && t.id === 'lhbDateInput') {
      if (t.value && state.page === 'lhb') {
        state.lhbDate = t.value;
        state.lhbQuery = '';
        state.lhbExpanded = {};
        state.lhbFocus = '';
        await enterLhb();
      }
    }
  });

  document.addEventListener('input', (ev) => {
    const t = ev.target;
    if (t && t.id === 'selSearch') {
      state.search = t.value || '';
      renderStockRows();
    } else if (t && t.id === 'lhbSearch') {
      state.lhbQuery = t.value || '';
      applyLhbFilter();
    }
  });

  document.addEventListener('keydown', (ev) => {
    if (ev.key === 'Enter' && ev.target && ev.target.id === 'webhookInput') {
      handleAction('save-webhook', ev.target);
    }
    if (ev.key === 'Enter' && ev.target && ev.target.id === 'lhbSearch') {
      const kw = (state.lhbQuery || '').trim();
      const visible = $$('.lhb-card').filter((c) => c.style.display !== 'none').length;
      if (/^[0-9]{6}$/.test(kw) && visible === 0) loadLhbStock(kw);
    }
  });
}

async function init() {
  bindEvents();
  renderNavIcons();
  try {
    const [ov, st, cur, cfg] = await Promise.all([
      api('/api/overview'),
      api('/api/strategies'),
      api('/api/tasks/current'),
      api('/api/settings'),
    ]);
    state.overview = ov;
    state.strategies = (st && st.strategies) || [];
    state.settings = cfg;
    if (cur && cur.status === 'running') {
      state.task = cur;
      startPolling();
    } else if (cur && cur.id) {
      state.task = cur;
    }
    updateSidebar();
    updateGlobalPill();
    await navigate('overview');
  } catch (e) {
    $('#view').innerHTML = errorHTML(e.message);
  }
}

document.addEventListener('DOMContentLoaded', init);
