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
  custom: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><path d="M4 7h9M17 7h3M4 17h3M11 17h9"/><circle cx="15" cy="7" r="2"/><circle cx="9" cy="17" r="2"/></svg>',
  intraday: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M13 2.5L4.5 13.5H11l-1 8 8.5-11H12l1-8z"/></svg>',
  stock: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M3.5 20.5h17M4.5 16l4.2-4.5 3.3 2.6 4-5.6 3.5 2.3"/><path d="M19.5 6.5v4.3h-4.3"/></svg>',
  bsmon: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M3 12h3.6l2.4-6.5 4.2 13 2.4-6.5H21"/></svg>',
  focus: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"><path d="M12 3.6l2.7 5.6 6.1.8-4.5 4.3 1.1 6.1L12 17.5l-5.4 2.9 1.1-6.1L3.2 10l6.1-.8z"/></svg>',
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
  intraday: ['盘中预选', '盘中实时快照预选 · 收盘前参考，不写入历史'],
  stock: ['个股走势', '实时分时走势 · 统一 B/S 触发点 · 日 K 线与触发记录'],
  bsmon: ['B/S 监控', '股票池 B/S 监控（左买点 B / 右卖点 S 两个列表，每 10 秒刷新）· 个股重点监控（全局提醒）'],
  lhb: ['龙虎榜', '每日交易公开信息 · 买入前五 / 卖出前五席位'],
  custom: ['我的策略', '自由组合条件 · 保存后随时调整 · 支持导入导出'],
  history: ['历史记录', '每次选股运行的时间与结果存档'],
  stats: ['策略统计', '基于全部历史数据的策略信号表现回测'],
  settings: ['设置', '飞书推送、数据目录与策略说明'],
};

const WEEKDAYS = ['周日', '周一', '周二', '周三', '周四', '周五', '周六'];
const OVERLAP_KEY = 'overlap'; // 多策略共振筛选（同时命中 >=2 个策略）
const INTRADAY_AUTO_OPTIONS = [
  { sec: 0, label: '手动刷新' },
  { sec: 30, label: '每 30 秒' },
  { sec: 60, label: '每 60 秒' },
  { sec: 120, label: '每 2 分钟' },
];
const INTRADAY_AUTO_KEY = 'seq_intraday_auto';
const STOCK_REFRESH_MS = 3000;
const STOCK_K_PERIODS = [
  { key: 'day', label: '日K' },
  { key: 'm5', label: '5分' },
  { key: 'm15', label: '15分' },
  { key: 'm30', label: '30分' },
  { key: 'm60', label: '60分' },
];
const STOCK_K_MIN_LABELS = { m5: '5 分钟', m15: '15 分钟', m30: '30 分钟', m60: '60 分钟' };
const STOCK_K_MAX_BARS = 120;
const BSMON_AUTO_OPTIONS = [
  { sec: 0, label: '手动刷新' },
  { sec: 10, label: '每 10 秒' },
  { sec: 30, label: '每 30 秒' },
  { sec: 60, label: '每 60 秒（1 分钟）' },
  { sec: 120, label: '每 2 分钟' },
];
const BSMON_AUTO_KEY = 'seq_bsmon_auto';
const FOCUS_IV_OPTIONS = [
  { sec: 10, label: '每 10 秒' },
  { sec: 30, label: '每 30 秒' },
  { sec: 60, label: '每 60 秒' },
  { sec: 0, label: '手动刷新' },
];
const FOCUS_IV_KEY = 'seq_focus_iv';
const FOCUS_DEFAULT_IV = 10;
function initialFocusIv() {
  try {
    const raw = localStorage.getItem(FOCUS_IV_KEY);
    if (raw == null) return FOCUS_DEFAULT_IV;
    const v = parseInt(raw, 10);
    return [0, 10, 30, 60].includes(v) ? v : FOCUS_DEFAULT_IV;
  } catch (e) { return FOCUS_DEFAULT_IV; }
}
const BSMON_DEFAULT_SEC = 10;
const BSMON_LATEST_N = 3;
function initialBsMonAutoSec() {
  try {
    const raw = localStorage.getItem(BSMON_AUTO_KEY);
    if (raw == null) return BSMON_DEFAULT_SEC;
    const v = parseInt(raw, 10);
    return [0, 10, 30, 60, 120].includes(v) ? v : BSMON_DEFAULT_SEC;
  } catch (e) { return BSMON_DEFAULT_SEC; }
}
function initialIntradayAutoSec() {
  try {
    const raw = localStorage.getItem(INTRADAY_AUTO_KEY);
    if (raw == null) return 60;
    const v = parseInt(raw, 10);
    return [0, 30, 60, 120].includes(v) ? v : 60;
  } catch (e) { return 60; }
}

const state = {
  page: 'overview',
  overview: null,
  strategies: [],
  settings: null,
  updateInfo: null,
  updateChecking: false,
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
  intraday: null,
  intradaySession: null,
  intradayFilter: 'all',
  intradaySearch: '',
  intradayAutoSec: initialIntradayAutoSec(),
  intradayNextAt: 0,
  intradayTick: null,
  intradayLastStart: 0,
  intradayIsAuto: false,
  intradayAutoPending: false,
  intradayAutoError: '',
  intradayNewSymbols: null,
  intradayPrevSyms: null,
  stockSymbol: '',
  stockData: null,
  stockError: '',
  stockSuggestions: [],
  stockLoading: false,
  stockKRange: 60,
  stockTick: null,
  stockNextAt: 0,
  stockFetching: false,
  stockReqSeq: 0,
  stockKPeriod: 'day',
  stockKAlgo: 'tdx',
  stockKline: null,
  stockKlineError: '',
  stockKlineLoading: false,
  stockKlineSeq: 0,
  bsmon: null,
  bsmonTab: 'pool',
  bsmonError: '',
  bsmonPoolError: '',
  bsmonSession: null,
  bsmonAutoSec: initialBsMonAutoSec(),
  bsmonNextAt: 0,
  bsmonTick: null,
  bsmonFetching: false,
  bsmonAutoPending: false,
  bsmonAutoError: '',
  bsmonOffset: 0,
  bsmonNewIds: [],
  focus: null,
  focusSettings: null,
  focusSession: null,
  focusBootReady: false,
  focusIv: initialFocusIv(),
  focusTimer: null,
  focusNextAt: 0,
  focusSessionCheckAt: 0,
  focusBusy: false,
  focusAutoPending: false,
  focusAutoError: '',
  focusError: '',
  focusFeishuNote: '',
  focusAlerts: [],
  focusUnseen: false,
  focusNewKeys: new Set(),
  focusSearchDraft: '',
  focusSuggestions: [],
  focusAudioCtx: null,
  focusKPeriod: 'min',
  focusKAlgo: 'tdx',
  focusKline: null,
  focusKlineError: '',
  focusKlineLoading: false,
  focusKlineSeq: 0,
  customCatalog: [],
  customList: [],
  customDraft: null,
  customDirty: false,
  customTest: null,
  customTestLoading: false,
  customSaving: false,
  customShowImport: false,
  customImportText: '',
  customImportError: '',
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
  if (!res.ok) {
    const err = new Error(data.message || data.error || ('HTTP ' + res.status));
    err.suggestions = data.suggestions || [];
    err.code = data.code || '';
    throw err;
  }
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
  } else if (kind === 'intraday') {
    const wasAuto = !!state.intradayIsAuto;
    const prevSyms = state.intradayPrevSyms;
    const curSyms = new Set((result.stocks || []).map((s) => s.symbol));
    const newSet = new Set();
    if (prevSyms) {
      curSyms.forEach((sym) => { if (!prevSyms.has(sym)) newSet.add(sym); });
    }
    state.intradayNewSymbols = newSet;
    state.intradayPrevSyms = curSyms;
    const firstResult = !state.intraday;
    state.intraday = result;
    if (result.session) state.intradaySession = result.session;
    state.intradayAutoError = '';
    if (firstResult) {
      state.intradayFilter = 'all';
      state.intradaySearch = '';
    }
    if (!wasAuto || firstResult) {
      toast(`盘中预选完成：去重 ${result.unique_count || 0} 只（临时结果，不写入历史）`, 'ok');
    }
    scheduleNextIntraday();
    if (state.page === 'intraday') {
      const ae = document.activeElement;
      const keepId = ae && ae.id === 'intradaySearch' ? ae.id : '';
      const caret = keepId && typeof ae.selectionStart === 'number' ? ae.selectionStart : 0;
      renderIntraday();
      if (keepId) {
        const inp = document.getElementById(keepId);
        if (inp) {
          inp.focus();
          try { inp.setSelectionRange(caret, caret); } catch (e) { /* ignore */ }
        }
      }
    }
    updateIntradayAutoUI();
  }
  syncTaskDom();
}

async function refreshAfterFailure() {
  const t = state.task || {};
  const autoIntraday = t.kind === 'intraday' && state.intradayIsAuto;
  if (autoIntraday) {
    state.intradayAutoError = '自动刷新失败：' + (t.error || t.stage || '未知错误');
    scheduleNextIntraday();
    api('/api/intraday').then((d) => {
      if (d && d.session) state.intradaySession = d.session;
      if (state.page === 'intraday') { renderIntraday(); updateIntradayAutoUI(); }
    }).catch(() => {});
  } else {
    toast('任务失败：' + (t.error || t.stage || '未知错误'), 'err');
  }
  try { await refreshOverview(); } catch (e) { /* ignore */ }
  if (state.page === 'overview') renderOverview();
  else if (state.page === 'selection') renderSelection();
  else if (state.page === 'intraday') { renderIntraday(); updateIntradayAutoUI(); }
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
  renderFootVersion();
}

// ── 版本更新提示 ──
const UPDATE_DISMISS_KEY = 'seq_update_dismissed';

function dismissedUpdateVersion() {
  try { return localStorage.getItem(UPDATE_DISMISS_KEY) || ''; } catch (e) { return ''; }
}
function rememberDismissedUpdate(version) {
  try { if (version) localStorage.setItem(UPDATE_DISMISS_KEY, version); } catch (e) { /* ignore */ }
}
function hasPendingUpdate() {
  const u = state.updateInfo;
  return !!(u && u.has_update && u.latest && u.latest !== dismissedUpdateVersion());
}
function renderFootVersion() {
  const ver = $('#footVersion');
  if (!ver) return;
  const u = state.updateInfo;
  const cur = (u && u.current) || (state.settings && state.settings.app_version) || '';
  if (hasPendingUpdate()) {
    ver.classList.add('has-update');
    ver.dataset.action = 'update-open';
    ver.innerHTML = `Sequoia-X v${esc(cur)} → v${esc(u.latest)}`;
    ver.title = '发现新版本，点击查看更新说明';
  } else {
    ver.classList.remove('has-update');
    delete ver.dataset.action;
    ver.textContent = 'Sequoia-X' + (cur ? ' v' + cur : '');
    ver.title = '';
  }
}
function renderUpdateBanner() {
  const banner = $('#updateBanner');
  if (!banner) return;
  if (!hasPendingUpdate()) {
    banner.classList.add('hidden');
    banner.innerHTML = '';
    return;
  }
  const u = state.updateInfo;
  const date = u.published_at ? String(u.published_at).slice(0, 10) : '';
  banner.classList.remove('hidden');
  banner.innerHTML = `<span class="update-banner-ico">${ICONS.download}</span>
    <div class="update-banner-text">
      <span>发现新版本 <b>v${esc(u.latest)}</b></span>
      <span class="update-banner-sub">当前 v${esc(u.current)}${date ? ' · 发布于 ' + esc(date) : ''}</span>
    </div>
    <div class="update-banner-actions">
      <button class="btn btn-primary btn-sm" data-action="update-open">查看更新</button>
      <button class="btn btn-secondary btn-sm" data-action="update-dismiss">忽略此版本</button>
    </div>`;
}
function renderUpdateUI() {
  renderUpdateBanner();
  renderFootVersion();
}
function aboutUpdateHTML() {
  const u = state.updateInfo;
  let cls = '';
  let text = '启动时自动检查新版本，也可手动检查';
  if (state.updateChecking) {
    text = '正在检查更新…';
  } else if (u) {
    if (u.has_update) {
      cls = 'has-update';
      const date = u.published_at ? ' · ' + String(u.published_at).slice(0, 10) + ' 发布' : '';
      text = `发现新版本 v${u.latest}（当前 v${u.current}${date}）`;
    } else if (u.error) {
      text = '暂时无法连接 GitHub 检查更新';
    } else if (u.ahead) {
      text = `当前版本 v${u.current} 高于已发布版本 v${u.latest}`;
    } else {
      text = `当前已是最新版本${u.checked_at ? ' · 检查于 ' + u.checked_at : ''}`;
    }
  }
  const openBtn = u && u.has_update && !state.updateChecking
    ? '<button class="btn btn-primary btn-sm" data-action="update-open">查看更新</button>'
    : '';
  return `<div class="about-upd">
    <div>
      <div style="font-weight:700">版本更新</div>
      <div class="about-upd-status ${cls}">${esc(text)}</div>
    </div>
    <div class="about-upd-actions">
      ${openBtn}
      <button class="btn btn-secondary btn-sm" data-action="check-update" ${state.updateChecking ? 'disabled' : ''}>${state.updateChecking ? '检查中…' : '检查更新'}</button>
    </div>
  </div>`;
}
function syncAboutUpdate() {
  const el = document.getElementById('aboutUpd');
  if (el) el.innerHTML = aboutUpdateHTML();
}
async function checkForUpdate(force) {
  try {
    const info = await api('/api/update_check' + (force ? '?force=1' : ''));
    if (info) state.updateInfo = info;
  } catch (e) { /* 网络异常时保持现状 */ }
  renderUpdateUI();
  syncAboutUpdate();
  return state.updateInfo;
}
function renderReleaseNotes(text) {
  const raw = String(text || '').replace(/\r\n/g, '\n').trim();
  if (!raw) return '';
  const lines = raw.split('\n').slice(0, 120);
  const inline = (str) => esc(str)
    .replace(/\*\*([^*]+)\*\*/g, '<b>$1</b>')
    .replace(/`([^`]+)`/g, '<code>$1</code>');
  let html = '';
  let inList = false;
  for (const line of lines) {
    const l = line.trim();
    if (/^[-*]\s+/.test(l)) {
      if (!inList) { html += '<ul>'; inList = true; }
      html += `<li>${inline(l.replace(/^[-*]\s+/, ''))}</li>`;
      continue;
    }
    if (inList) { html += '</ul>'; inList = false; }
    if (!l) continue;
    if (/^#{1,6}\s+/.test(l)) html += `<div class="upd-h">${inline(l.replace(/^#{1,6}\s+/, ''))}</div>`;
    else html += `<p>${inline(l)}</p>`;
  }
  if (inList) html += '</ul>';
  return html;
}
function openUpdateModal() {
  const u = state.updateInfo;
  if (!u || !u.has_update) return;
  const modal = $('#updateModal');
  if (!modal) return;
  const title = $('#updateModalTitle');
  if (title) title.innerHTML = `发现新版本 <span class="upd-ver">v${esc(u.latest)}</span>`;
  const body = $('#updateModalBody');
  if (body) {
    const date = u.published_at ? String(u.published_at).slice(0, 10) : '';
    const meta = [`当前版本 v${esc(u.current)}`];
    if (date) meta.push(`${esc(date)} 发布`);
    const notes = renderReleaseNotes(u.notes || '');
    body.innerHTML = `<div class="upd-meta">${meta.join(' · ')}</div>
      ${notes ? `<div class="upd-notes">${notes}</div>` : '<div class="upd-notes muted">该版本暂未附带更新说明，可前往发布页面查看安装包。</div>'}
      <div class="upd-tip">前往发布页面下载对应系统的新版本安装包，覆盖安装即可，行情数据与策略配置会保留。</div>`;
  }
  modal.classList.remove('hidden');
}
function closeUpdateModal() {
  const modal = $('#updateModal');
  if (modal) modal.classList.add('hidden');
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
  } else if (state.page === 'intraday') {
    const slot = document.getElementById('intradayTaskSlot');
    if (slot) {
      const t = state.task && state.task.kind === 'intraday' ? state.task : null;
      slot.innerHTML = taskPanelHTML(t);
      const lb = document.getElementById('taskLogbox');
      if (lb) lb.scrollTop = lb.scrollHeight;
    }
    const runBtn = document.getElementById('btnIntradayRun');
    if (runBtn) runBtn.disabled = isRunning() || !(state.intradaySession && state.intradaySession.allowed);
  }
}

// ── 导航 ──
function focusTabActive() { return state.page === 'bsmon' && state.bsmonTab === 'focus'; }
function poolTabActive() { return state.page === 'bsmon' && state.bsmonTab !== 'focus'; }
function bsmonTabBar() {
  const tab = state.bsmonTab === 'focus' ? 'focus' : 'pool';
  return `<div class="bsmon-tabs">
      <button class="bsmon-tab ${tab === 'pool' ? 'active' : ''}" data-action="bsmon-tab" data-tab="pool">股票池 B/S 监控</button>
      <button class="bsmon-tab ${tab === 'focus' ? 'active' : ''}" data-action="bsmon-tab" data-tab="focus">个股重点监控<span class="bsmon-tab-dot ${state.focusUnseen ? '' : 'hidden'}" id="bsmonFocusTabDot" title="重点监控有新触发的 B/S 信号"></span></button>
      <span class="bsmon-tab-hint">${tab === 'pool' ? '盘中预选股票池 · 每 10 秒刷新 · 左侧买点 B 列表 / 右侧卖点 S 列表，最新触发记在最上面' : '同时盯住多只重点股（最多 10 只） · 新触发全局提醒'}</span>
    </div>`;
}
async function navigate(page, skipLoad) {
  if (page === 'focus') { state.bsmonTab = 'focus'; page = 'bsmon'; }
  const token = (state.navToken = (state.navToken || 0) + 1);
  state.page = page;
  if (page !== 'intraday') stopIntradayAuto();
  if (page !== 'stock') stopStockAuto();
  if (page !== 'bsmon') stopBsMonAuto();
  $$('.nav-item').forEach((el) => el.classList.toggle('active', el.dataset.page === page));
  const meta = PAGE_META[page] || ['', ''];
  $('#pageTitle').textContent = meta[0];
  $('#pageSubtitle').textContent = meta[1];
  updateGlobalPill();
  const view = $('#view');
  if (page === 'overview') {
    if (state.overview) {
      renderOverview();
      try { await refreshOverview(); } catch (e) { /* 保留缓存页面 */ }
    } else {
      view.innerHTML = loadingHTML('加载概览…');
      try { await refreshOverview(); } catch (e) { if (state.navToken === token) view.innerHTML = errorHTML(e.message); return; }
    }
    if (state.navToken !== token) return;
    renderOverview();
  } else if (page === 'selection') {
    await enterSelection();
    if (state.navToken !== token) return;
  } else if (page === 'intraday') {
    await enterIntraday();
    if (state.navToken !== token) return;
  } else if (page === 'stock') {
    await enterStock();
    if (state.navToken !== token) return;
  } else if (page === 'bsmon') {
    if (state.bsmonTab === 'focus') await enterFocus();
    else await enterBsMon();
    if (state.navToken !== token) return;
  } else if (page === 'lhb') {
    await enterLhb();
    if (state.navToken !== token) return;
  } else if (page === 'custom') {
    await enterCustom();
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
    checkForUpdate(false);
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
  try { const d = await api('/api/runs?limit=100'); state.runs = d.runs || []; state.historyLoaded = true; } catch (e) { /* ignore */ }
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
  const runnableCount = (state.strategies || []).filter((s) => s.enabled !== false).length;
  const opsHtml = `
    <div class="ops">
      <div class="ops-left">
        <div class="ops-title">今日工作台</div>
        <div class="ops-desc">更新行情 → 运行 ${runnableCount} 个策略 → 汇总推送飞书${webhookOk ? '' : '（尚未配置飞书 Webhook）'}</div>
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

  const chips = [
    `<div class="chip ${state.filter === 'all' ? 'active' : ''}" data-action="filter-strategy" data-key="all">全部 <span class="cnt">${d.unique_count}</span></div>`,
    `<div class="chip chip-overlap ${state.filter === OVERLAP_KEY ? 'active' : ''}" data-action="filter-strategy" data-key="${OVERLAP_KEY}" title="同时命中 2 个及以上策略的股票">
      <span class="chip-ico">${ICONS.target}</span>多策略共振 <span class="cnt">${fmtInt(d.overlap_count || 0)}</span></div>`,
  ].concat(strats.map((s) => `<div class="chip ${state.filter === s.key ? 'active' : ''}" data-action="filter-strategy" data-key="${esc(s.key)}">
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
      <div class="kpi kpi-link ${state.filter === OVERLAP_KEY ? 'active' : ''}" data-action="filter-strategy" data-key="${OVERLAP_KEY}" title="点击只看多策略共振股票">
        <div class="kpi-label">多策略共振 <span class="kpi-hint">只看共振 →</span></div>
        <div class="kpi-val">${fmtInt(d.overlap_count)}<small>只</small></div></div>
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
  const isOverlap = state.filter === OVERLAP_KEY;
  const rows = (d.stocks || []).filter((s) => {
    if (isOverlap && (s.strategies || []).length < 2) return false;
    if (!isOverlap && state.filter !== 'all' && !s.strategies.includes(state.filter)) return false;
    if (kw && !((s.symbol || '').toLowerCase().includes(kw) || (s.name || '').toLowerCase().includes(kw))) return false;
    return true;
  });
  const cnt = document.getElementById('selCountTxt');
  if (cnt) cnt.textContent = `共 ${d.unique_count} 只 · 当前显示 ${rows.length} 只${isOverlap ? ' · 仅看多策略共振' : ''}`;

  if (!rows.length) {
    const msg = isOverlap ? '当前没有同时命中 2 个及以上策略的股票' : '没有匹配的股票';
    const sub = isOverlap ? '试试切换到单个策略或「全部」查看' : '换个关键词或切换策略筛选试试';
    tbody.innerHTML = `<tr><td colspan="5"><div class="empty-state" style="padding:34px 10px"><div class="big">${msg}</div><div>${sub}</div></div></td></tr>`;
    return;
  }
  tbody.innerHTML = rows.map((s) => {
    const n = (s.strategies || []).length;
    const resonance = n >= 2;
    const resTag = resonance
      ? `<span class="tag tag-overlap" title="同时命中 ${n} 个策略"><span class="tag-ico">${ICONS.target}</span>共振 ×${n}</span>`
      : '';
    const tags = s.strategies.map((k) => `<span class="tag ${strategyColorClass(k)}">${esc(labelOfStrategy(k))}</span>`).join('');
    const reasons = s.strategies.map((k) => {
      const m = metaMap[k] || strategyMeta(k);
      return `<div><b>${esc(m.label)}</b> · ${esc(m.short_reason || m.reason || '')}</div>`;
    }).join('');
    return `<tr class="${resonance ? 'resonance-row' : ''}">
      <td><span class="code-cell">${esc(s.symbol)}</span></td>
      <td><span class="name-cell">${esc(s.name || '—')}</span></td>
      <td>${resTag}${tags}</td>
      <td class="reason-cell">${reasons}</td>
      <td><div class="row-links">
        <a href="#" class="xq-link" data-action="open-xq" data-url="${esc(s.xueqiu)}">雪球 ${ICONS.external}</a>
        <button class="xq-link lhb-link" data-action="goto-lhb" data-code="${esc(s.symbol)}" title="查看该股近期龙虎榜买卖席位">席位</button>
      </div></td>
    </tr>`;
  }).join('');
}

// ── 盘中预选页 ──
function intradayAutoStatusText() {
  const sec = state.intradayAutoSec;
  if (!sec) return { text: '手动刷新（未开启自动刷新）', cls: '' };
  if (state.intradayAutoError) {
    const left = state.intradayNextAt ? Math.max(1, Math.ceil((state.intradayNextAt - Date.now()) / 1000)) : 0;
    return { text: state.intradayAutoError + (left ? `，${left} 秒后重试` : ''), cls: 'error' };
  }
  const sess = state.intradaySession || {};
  if (!sess.allowed) return { text: '非交易时段，自动刷新已暂停', cls: 'paused' };
  if (isRunning()) {
    if (state.task && state.task.kind === 'intraday') return { text: '正在刷新…', cls: 'wait' };
    return { text: '等待当前任务完成…', cls: 'wait' };
  }
  if (document.hidden) return { text: '页面在后台，自动刷新暂停', cls: 'paused' };
  if (!state.intradayNextAt) return { text: '等待安排下一次刷新…', cls: '' };
  const left = Math.max(0, Math.ceil((state.intradayNextAt - Date.now()) / 1000));
  return { text: `约 ${left} 秒后自动刷新`, cls: '' };
}
function updateIntradayAutoUI() {
  const el = document.getElementById('intradayAutoStatus');
  if (el) {
    const st = intradayAutoStatusText();
    el.textContent = st.text;
    el.className = 'intra-auto-status' + (st.cls ? ' ' + st.cls : '');
  }
  const sel = document.getElementById('intradayAutoSel');
  if (sel && Number(sel.value) !== Number(state.intradayAutoSec)) sel.value = String(state.intradayAutoSec);
}
function ensureIntradayTicker() {
  if (state.intradayTick) return;
  state.intradayTick = setInterval(intradayAutoTick, 500);
}
function stopIntradayAuto() {
  if (state.intradayTick) { clearInterval(state.intradayTick); state.intradayTick = null; }
  state.intradayNextAt = 0;
  state.intradayAutoPending = false;
}
// 载入后端保留的上次结果时同步对比基线，使页面刷新后的首次自动刷新也能标出新增命中
function adoptIntradayLast(d) {
  if (!d || state.intraday) return;
  state.intraday = d;
  if (!state.intradayPrevSyms) {
    state.intradayPrevSyms = new Set((d.stocks || []).map((s) => s.symbol));
  }
}
function scheduleNextIntraday(now) {
  const t = now || Date.now();
  if (!state.intradayAutoSec) { state.intradayNextAt = 0; return; }
  const sess = state.intradaySession || {};
  if (!sess.allowed) { state.intradayNextAt = 0; return; }
  const interval = state.intradayAutoSec * 1000;
  const fromStart = (state.intradayLastStart || t) + interval;
  state.intradayNextAt = Math.max(fromStart, t + 2000);
}
async function autoRefreshIntraday() {
  if (state.page !== 'intraday') return;
  try {
    const d = await api('/api/intraday');
    if (state.page !== 'intraday') return;
    if (d && d.session) {
      const wasAllowed = !!(state.intradaySession && state.intradaySession.allowed);
      state.intradaySession = d.session;
      if (d.last) adoptIntradayLast(d.last);
      if (wasAllowed && !d.session.allowed) {
        state.intradayNextAt = 0;
        renderIntraday();
        updateIntradayAutoUI();
        return;
      }
    }
  } catch (e) { /* 网络异常时沿用上次状态 */ }
  const sess = state.intradaySession || {};
  if (!sess.allowed) {
    state.intradayNextAt = 0;
    renderIntraday();
    updateIntradayAutoUI();
    return;
  }
  if (isRunning()) { scheduleNextIntraday(); return; }
  await triggerIntradayRun(true);
}
async function intradayAutoTick() {
  if (state.page !== 'intraday') { stopIntradayAuto(); return; }
  updateIntradayAutoUI();
  const sec = state.intradayAutoSec;
  if (!sec) { state.intradayNextAt = 0; return; }
  const sess = state.intradaySession || {};
  if (!sess.allowed) { state.intradayNextAt = 0; return; }
  if (!state.intradayNextAt) { scheduleNextIntraday(); updateIntradayAutoUI(); return; }
  if (Date.now() < state.intradayNextAt) return;
  if (state.intradayAutoPending || document.hidden || isRunning()) return;
  state.intradayAutoPending = true;
  try { await autoRefreshIntraday(); } finally { state.intradayAutoPending = false; }
}
async function triggerIntradayRun(auto) {
  const sess = state.intradaySession || {};
  if (!sess.allowed) {
    if (!auto) toast(sess.message || '当前不在交易时段', 'warn');
    state.intradayNextAt = 0;
    updateIntradayAutoUI();
    return;
  }
  if (isRunning()) {
    if (!auto) toast('已有任务正在运行，请等待完成', 'warn');
    return;
  }
  state.intradayIsAuto = !!auto;
  state.intradayLastStart = Date.now();
  state.intradayNextAt = 0;
  state.intradayAutoError = '';
  let res;
  try {
    res = await api('/api/tasks/intraday', { method: 'POST', body: JSON.stringify({ auto: !!auto }) });
  } catch (e) {
    if (!auto) toast('启动任务失败：' + e.message, 'err');
    else { state.intradayAutoError = '自动刷新失败：' + e.message; scheduleNextIntraday(); }
    updateIntradayAutoUI();
    return;
  }
  if (res.error === 'busy') {
    if (!auto) toast(res.message || '已有任务正在运行', 'warn');
    else scheduleNextIntraday();
    updateIntradayAutoUI();
    return;
  }
  state.task = {
    id: res.id,
    kind: 'intraday',
    title: auto ? '盘中预选（自动刷新）' : '盘中预选',
    status: 'running',
    progress: 0,
    stage: '准备中',
    logs: [],
  };
  if (state.page === 'intraday') {
    if (!auto) renderIntraday();
    else syncTaskDom();
  }
  startPolling();
  updateIntradayAutoUI();
}
async function enterIntraday() {
  const view = $('#view');
  if (!state.intraday && !state.intradaySession) view.innerHTML = loadingHTML('加载盘中预选…');
  try {
    const d = await api('/api/intraday');
    state.intradaySession = d.session || { allowed: false, phase: '', message: '当前无法获取交易时段状态' };
    if (d.last) adoptIntradayLast(d.last);
  } catch (e) {
    view.innerHTML = errorHTML('加载盘中预选失败：' + e.message);
    return;
  }
  if (state.page === 'intraday') {
    ensureIntradayTicker();
    if (state.intradayAutoSec && (state.intradaySession || {}).allowed && !state.intradayNextAt) {
      state.intradayLastStart = Date.now();
      scheduleNextIntraday();
    }
  }
  renderIntraday();
}

function renderIntraday() {
  const view = $('#view');
  const d = state.intraday;
  const sess = state.intradaySession || { allowed: false, message: '' };
  const running = isRunning();
  const showTask = state.task && state.task.kind === 'intraday' ? state.task : null;

  const phaseBadge = `<span class="pill ${sess.allowed ? 'amber' : ''}">${esc(sess.phase || '—')}</span>`;
  const sessionMsg = sess.message
    ? `<div class="intra-banner">${ICONS.info}<span>${esc(sess.message)}</span></div>`
    : '';
  const runBtnLabel = running && state.task && state.task.kind === 'intraday' ? '盘中预选中…' : (d ? '重新扫描' : '开始盘中预选');
  const topCard = `<div class="ops">
      <div class="ops-left">
        <div class="ops-title">盘中预选 ${phaseBadge}</div>
        <div class="ops-desc">交易时段拉取全市场实时快照，按当前时点现价 / 成交量计算启用策略的临时信号；只在内存中展示，不写历史、不推飞书。</div>
      </div>
      <div class="ops-actions">
        <div class="intra-auto">
          <span class="intra-auto-label">自动刷新</span>
          <select id="intradayAutoSel" class="intra-select" title="交易时段内按所选间隔自动重新扫描；可随时切换为手动刷新">
            ${INTRADAY_AUTO_OPTIONS.map((o) => `<option value="${o.sec}" ${Number(state.intradayAutoSec) === o.sec ? 'selected' : ''}>${esc(o.label)}</option>`).join('')}
          </select>
          <span id="intradayAutoStatus" class="intra-auto-status"></span>
        </div>
        <button class="btn btn-primary" id="btnIntradayRun" data-action="intraday-run" ${(running || !sess.allowed) ? 'disabled' : ''}>${ICONS.play}${runBtnLabel}</button>
      </div>
    </div>`;

  let bodyHtml = '';
  if (!d) {
    bodyHtml = `<div class="card empty-state">
      <div class="empty-ico">${ICONS.intraday}</div>
      <div class="big">还没有盘中预选结果</div>
      <div style="margin-bottom:12px">${sess.allowed ? '点击上方「开始盘中预选」抓取当前实时行情并计算。' : esc(sess.message || '请在交易日 9:30–15:00 使用。')}</div>
      <div class="hint" style="max-width:660px;margin:0 auto;line-height:1.8">盘中预选使用实时快照作为「今日临时 K 线」，成交量和成交额只是盘中累计值，信号会随行情变化；建议 14:30 后再跑一次并人工复核。收盘后的正式结果仍以「仅选股」为准。</div>
    </div>`;
  } else {
    const strats = d.strategies || [];
    const activeCount = strats.filter((s) => s.count > 0).length;
    const metaMap = {};
    strats.forEach((s) => { metaMap[s.key] = s; });
    const chips = [
      `<div class="chip ${state.intradayFilter === 'all' ? 'active' : ''}" data-action="intraday-filter" data-key="all">全部 <span class="cnt">${d.unique_count}</span></div>`,
      `<div class="chip chip-overlap ${state.intradayFilter === OVERLAP_KEY ? 'active' : ''}" data-action="intraday-filter" data-key="${OVERLAP_KEY}" title="同时命中 2 个及以上策略的股票">
        <span class="chip-ico">${ICONS.target}</span>多策略共振 <span class="cnt">${fmtInt(d.overlap_count || 0)}</span></div>`,
    ].concat(strats.map((s) => `<div class="chip ${state.intradayFilter === s.key ? 'active' : ''}" data-action="intraday-filter" data-key="${esc(s.key)}" title="${esc(s.error || '')}">
        <span class="cdot dot-${strategyColorClass(s.key)}"></span>${esc(s.label)} <span class="cnt">${s.count}</span></div>`)).join('');
    const stratErrors = strats.filter((s) => s.error);

    const isOverlap = state.intradayFilter === OVERLAP_KEY;
    const filtered = (d.stocks || []).filter((s) => {
      if (isOverlap && (s.strategies || []).length < 2) return false;
      if (!isOverlap && state.intradayFilter !== 'all' && !s.strategies.includes(state.intradayFilter)) return false;
      const kw = (state.intradaySearch || '').trim().toLowerCase();
      if (kw && !((s.symbol || '').toLowerCase().includes(kw) || (s.name || '').toLowerCase().includes(kw))) return false;
      return true;
    });
    const rows = filtered.map((s) => {
      const n = (s.strategies || []).length;
      const resonance = n >= 2;
      const isNew = !!(state.intradayNewSymbols && state.intradayNewSymbols.has(s.symbol));
      const resTag = resonance
        ? `<span class="tag tag-overlap" title="同时命中 ${n} 个策略"><span class="tag-ico">${ICONS.target}</span>共振 ×${n}</span>`
        : '';
      const bs = s.bs || {};
      const bsTags = (bs.b ? `<span class="bs-tag bs-b" title="买点：${esc(bs.b_reason || '')}">B</span>` : '')
        + (bs.s ? `<span class="bs-tag bs-s" title="卖点：${esc(bs.s_reason || '')}">S</span>` : '');
      const tags = s.strategies.map((k) => `<span class="tag ${strategyColorClass(k)}">${esc((metaMap[k] || {}).label || labelOfStrategy(k))}</span>`).join('');
      const reasons = s.strategies.map((k) => {
        const m = metaMap[k] || strategyMeta(k);
        return `<div><b>${esc(m.label)}</b> · ${esc(m.short_reason || m.reason || '')}</div>`;
      }).join('');
      const price = s.price != null ? Number(s.price).toFixed(2) : '—';
      const chg = s.change_rate != null ? fmtPctNum(s.change_rate) : '—';
      return `<tr class="${resonance ? 'resonance-row' : ''}${isNew ? ' new-row' : ''}">
        <td><span class="code-cell stock-jump" data-action="open-stock" data-symbol="${esc(s.symbol)}" title="点击查看实时走势与 B/S 点">${esc(s.symbol)}</span>${isNew ? '<span class="tag tag-new" title="本次刷新新命中">新</span>' : ''}</td>
        <td><span class="name-cell stock-jump" data-action="open-stock" data-symbol="${esc(s.symbol)}" title="点击查看实时走势与 B/S 点">${esc(s.name || '—')}</span></td>
        <td>${resTag}${bsTags}${tags}</td>
        <td class="reason-cell">${reasons}</td>
        <td class="num" style="font-weight:650">${esc(price)}</td>
        <td class="chg ${signClass(s.change_rate)}">${esc(chg)}</td>
        <td><div class="row-links">
          <button class="xq-link stock-btn" data-action="open-stock" data-symbol="${esc(s.symbol)}" title="查看实时分时走势与 B/S 触发点">走势</button>
          <button class="xq-link focus-btn" data-action="set-focus" data-symbol="${esc(s.symbol)}" title="设为重点监控：实时盯这只股票的 B/S 买点与卖点">重点</button>
          <a href="#" class="xq-link" data-action="open-xq" data-url="${esc(s.xueqiu)}">雪球 ${ICONS.external}</a>
          <button class="xq-link lhb-link" data-action="goto-lhb" data-code="${esc(s.symbol)}" title="查看该股近期龙虎榜买卖席位">席位</button>
        </div></td>
      </tr>`;
    }).join('') || `<tr><td colspan="7"><div class="empty-state" style="padding:34px 10px"><div class="big">${isOverlap ? '当前没有同时命中 2 个及以上策略的股票' : '没有匹配的股票'}</div><div>${isOverlap ? '试试切换到单个策略或「全部」查看' : '换个关键词或切换策略筛选试试'}</div></div></td></tr>`;

    bodyHtml = `<div class="run-head">
        <div class="run-meta">
          <span class="pill amber">盘中临时结果</span>
          ${(state.intradayNewSymbols && state.intradayNewSymbols.size) ? `<span class="pill blue">本次新增 ${state.intradayNewSymbols.size} 只</span>` : ''}
          <span>扫描于 <b style="color:var(--ink)">${esc(d.generated_at || '')}</b></span>
          <span>临时交易日 <b style="color:var(--ink)">${esc(d.trade_date || '')}</b></span>
          <span>基准数据日 ${esc(d.data_date || '')}</span>
          <span>快照 ${fmtInt(d.snapshot_symbols || 0)} 只</span>
          <span title="${d.snapshot_sec != null ? '获取实时快照耗时 ' + Number(d.snapshot_sec).toFixed(1) + 's' : ''}">耗时 ${Number(d.duration_sec || 0).toFixed(1)}s${d.snapshot_sec != null ? `（快照 ${Number(d.snapshot_sec).toFixed(1)}s）` : ''}</span>
        </div>
      </div>
      <div class="intra-banner">${ICONS.info}<span>${esc(d.notice || '')}</span></div>
      ${d.bs_legend ? `<div class="bs-legend"><span class="bs-tag bs-b">B</span><span class="bs-tag bs-s">S</span><span>${esc(d.bs_legend)}</span></div>` : ''}
      ${stratErrors.length ? `<div class="intra-banner" style="margin-top:8px">${ICONS.info}<span>部分策略数据源异常，本次未产生结果：${stratErrors.map((s) => `<b>${esc(s.label)}</b>（${esc(s.error)}）`).join('；')}</span></div>` : ''}
      <div class="kpi-row">
        <div class="kpi"><div class="kpi-label">策略命中总数</div><div class="kpi-val">${fmtInt(d.total_matches)}<small>条</small></div></div>
        <div class="kpi"><div class="kpi-label">去重股票数</div><div class="kpi-val">${fmtInt(d.unique_count)}<small>只</small></div></div>
        <div class="kpi kpi-link ${state.intradayFilter === OVERLAP_KEY ? 'active' : ''}" data-action="intraday-filter" data-key="${OVERLAP_KEY}" title="点击只看多策略共振股票">
          <div class="kpi-label">多策略共振 <span class="kpi-hint">只看共振 →</span></div>
          <div class="kpi-val">${fmtInt(d.overlap_count)}<small>只</small></div></div>
        <div class="kpi"><div class="kpi-label">命中策略数</div><div class="kpi-val">${activeCount}<small>/ ${strats.length}</small></div></div>
      </div>
      <div class="card">
        <div class="card-head" style="padding-bottom:4px">
          <div class="card-title">盘中股票列表 <span class="sub">共 ${d.unique_count} 只 · 当前显示 ${filtered.length} 只${isOverlap ? ' · 仅看多策略共振' : ''}</span></div>
        </div>
        <div class="card-body">
          <div class="chips" style="margin-bottom:10px">
            ${chips}
            <div class="search-wrap">${ICONS.search}<input class="search" id="intradaySearch" placeholder="搜索代码 / 名称" value="${esc(state.intradaySearch)}" /></div>
          </div>
          <div class="table-wrap">
            <table class="data">
              <thead><tr><th style="width:86px">代码</th><th style="width:104px">名称</th><th style="width:250px">命中策略 / B·S点</th><th>入选原因</th><th style="width:82px" class="r">现价</th><th style="width:86px" class="r">涨跌幅</th><th style="width:206px">走势 / 重点 / 行情 / 席位</th></tr></thead>
              <tbody>${rows}</tbody>
            </table>
          </div>
        </div>
      </div>`;
  }

  view.innerHTML = `<div class="inner">
    ${topCard}
    <div id="intradayTaskSlot">${taskPanelHTML(showTask)}</div>
    ${sessionMsg}
    ${bodyHtml}
  </div>`;
  updateIntradayAutoUI();
}

// ── 个股走势页 ──
function fmtStockVol(v) {
  const n = Number(v || 0);
  if (n >= 1e8) return (n / 1e8).toFixed(2) + '亿股';
  if (n >= 1e6) return (n / 1e6).toFixed(1) + '万手';
  return (n / 1e4).toFixed(1) + '万股';
}
function fmtStockAmt(v) {
  const n = Number(v || 0);
  if (n >= 1e8) return (n / 1e8).toFixed(2) + '亿';
  if (n >= 1e4) return (n / 1e4).toFixed(0) + '万';
  return n.toFixed(0);
}
function stopStockAuto() {
  if (state.stockTick) { clearInterval(state.stockTick); state.stockTick = null; }
  state.stockNextAt = 0;
}
function ensureStockTicker() {
  if (state.stockTick) return;
  state.stockTick = setInterval(stockAutoTick, 500);
}
function stockAutoStatusText() {
  const d = state.stockData;
  if (!d) return { text: '', cls: '' };
  const sess = d.session || {};
  if (state.stockFetching) return { text: '正在刷新…', cls: 'wait' };
  if (!sess.allowed) return { text: '非交易时段 · 自动刷新已暂停', cls: 'paused' };
  if (document.hidden) return { text: '页面在后台，自动刷新暂停', cls: 'paused' };
  if (!state.stockNextAt) return { text: '等待安排下一次刷新…', cls: '' };
  const left = Math.max(0, Math.ceil((state.stockNextAt - Date.now()) / 1000));
  return { text: '约 ' + left + ' 秒后自动刷新', cls: '' };
}
function updateStockAutoUI() {
  const el = document.getElementById('stockAutoStatus');
  if (el) {
    const st = stockAutoStatusText();
    el.textContent = st.text;
    el.className = 'intra-auto-status' + (st.cls ? ' ' + st.cls : '');
  }
  const rd = document.getElementById('stockUpdatedAt');
  if (rd && state.stockData) {
    rd.textContent = '更新于 ' + ((state.stockData.quote && state.stockData.quote.time) || '') + ' · 拉取 ' + (state.stockData.updated_at || '');
  }
}
async function stockAutoTick() {
  if (state.page !== 'stock') { stopStockAuto(); return; }
  updateStockAutoUI();
  const d = state.stockData;
  if (!d || !state.stockSymbol) { state.stockNextAt = 0; return; }
  const sess = d.session || {};
  if (!sess.allowed) { state.stockNextAt = 0; return; }
  if (document.hidden) return;
  if (!state.stockNextAt) { state.stockNextAt = Date.now() + STOCK_REFRESH_MS; return; }
  if (Date.now() < state.stockNextAt || state.stockFetching) return;
  await loadStockDetail(state.stockSymbol, { silent: true });
}
async function fetchStockDetail(q) {
  const res = await fetch('/api/stock/detail?q=' + encodeURIComponent(q), { headers: { 'Content-Type': 'application/json' } });
  let data = {};
  try { data = await res.json(); } catch (e) { data = { error: '响应解析失败' }; }
  if (!res.ok) {
    const err = new Error(data.error || ('HTTP ' + res.status));
    err.suggestions = data.suggestions || [];
    throw err;
  }
  return data;
}
async function fetchKlineData(q, period, algo) {
  return api(`/api/stock/kline?q=${encodeURIComponent(q)}&period=${encodeURIComponent(period)}&algo=${encodeURIComponent(algo)}`);
}
async function loadStockKline() {
  if ((state.stockKPeriod || 'day') === 'day' || !state.stockSymbol) return;
  const seq = ++state.stockKlineSeq;
  const sym = state.stockSymbol, period = state.stockKPeriod, algo = state.stockKAlgo;
  state.stockKlineLoading = true;
  state.stockKlineError = '';
  if (state.page === 'stock') renderStock();
  try {
    const d = await fetchKlineData(sym, period, algo);
    if (seq !== state.stockKlineSeq) return;
    if (state.stockSymbol !== sym || state.stockKPeriod !== period || state.stockKAlgo !== algo) return;
    state.stockKline = d;
    state.stockKlineLoading = false;
  } catch (e) {
    if (seq !== state.stockKlineSeq) return;
    state.stockKlineLoading = false;
    state.stockKlineError = e.message || '分钟 K 线加载失败';
  }
  if (state.page === 'stock') renderStock();
}
async function loadStockDetail(q, opts) {
  opts = opts || {};
  const startedAt = Date.now();
  const seq = ++state.stockReqSeq;
  state.stockFetching = true;
  if (!opts.silent) {
    state.stockLoading = true;
    state.stockError = '';
    state.stockSuggestions = [];
    if (state.page === 'stock') renderStock();
  } else {
    updateStockAutoUI();
  }
  try {
    const d = await fetchStockDetail(q);
    if (seq !== state.stockReqSeq) return;
    state.stockData = d;
    state.stockSymbol = d.symbol;
    state.stockError = '';
    state.stockSuggestions = [];
    state.stockLoading = false;
    state.stockFetching = false;
    state.stockNextAt = (d.session && d.session.allowed) ? Math.max(Date.now() + 500, startedAt + STOCK_REFRESH_MS) : 0;
    if ((state.stockKPeriod || 'day') !== 'day') {
      try {
        const k = await fetchKlineData(d.symbol, state.stockKPeriod, state.stockKAlgo);
        if (seq !== state.stockReqSeq) return;
        state.stockKline = k;
        state.stockKlineError = '';
        state.stockKlineLoading = false;
      } catch (e) {
        if (seq !== state.stockReqSeq) return;
        state.stockKlineError = e.message || '分钟 K 线加载失败';
        state.stockKlineLoading = false;
      }
    }
    if (state.page === 'stock') {
      renderStock();
      ensureStockTicker();
      updateStockAutoUI();
    }
  } catch (e) {
    if (seq !== state.stockReqSeq) return;
    state.stockLoading = false;
    state.stockFetching = false;
    if (opts.silent && state.stockData) {
      state.stockNextAt = Math.max(Date.now() + 500, startedAt + STOCK_REFRESH_MS);
      updateStockAutoUI();
      return;
    }
    state.stockData = null;
    state.stockSymbol = '';
    state.stockError = e.message || '查询失败';
    state.stockSuggestions = e.suggestions || [];
    state.stockNextAt = 0;
    if (state.page === 'stock') renderStock();
  }
}
async function enterStock() {
  state.stockError = '';
  state.stockSuggestions = [];
  if (!state.stockSymbol) {
    stopStockAuto();
    state.stockData = null;
    renderStock();
    return;
  }
  const had = !!(state.stockData && state.stockData.symbol === state.stockSymbol);
  renderStock();
  ensureStockTicker();
  await loadStockDetail(state.stockSymbol, { silent: had });
  if (state.page === 'stock') updateStockAutoUI();
}
function stockQuickChips() {
  const out = [];
  const seen = {};
  const add = (sym, name) => {
    if (!sym || seen[sym] || out.length >= 8) return;
    seen[sym] = 1;
    out.push({ sym: sym, name: name || '' });
  };
  if (state.intraday && state.intraday.stocks) {
    state.intraday.stocks.slice(0, 6).forEach((s) => add(s.symbol, s.name));
  }
  [['301053', '远信工业'], ['688489', '三未信安'], ['000573', '粤宏远Ａ']].forEach((x) => add(x[0], x[1]));
  return out.map((x) => `<button class="chip stock-chip" data-action="open-stock" data-symbol="${esc(x.sym)}">${esc(x.sym)}${x.name ? ' ' + esc(x.name) : ''}</button>`).join('');
}
function renderStock() {
  const view = $('#view');
  if (!view) return;
  const d = state.stockData;
  const sym = state.stockSymbol || (d && d.symbol) || '';
  const top = `<div class="ops">
      <div class="ops-left">
        <div class="ops-title">个股走势</div>
        <div class="ops-desc">搜索任意 A 股查看实时分时走势与统一 B/S 触发点（四套通达信公式合并判断，触发后保留在对应价位）；日 K 线同步标注历史 B/S 点，仅作信号提示。</div>
      </div>
      <div class="ops-actions">
        <button class="btn btn-secondary btn-sm" data-action="set-focus" data-symbol="${esc(sym)}" ${sym ? '' : 'disabled'} title="设为重点监控：实时盯这只股票的 B/S 买点与卖点">${ICONS.focus}${state.focusSettings && (state.focusSettings.symbols || []).some((x) => x.symbol === sym) ? '重点监控中' : '设为重点'}</button>
        <button class="btn btn-secondary btn-sm" data-action="stock-refresh" ${d ? '' : 'disabled'}>${ICONS.refresh}刷新</button>
        <span id="stockAutoStatus" class="intra-auto-status"></span>
      </div>
    </div>`;
  const searchCard = `<div class="card stock-search-card">
      <div class="stock-search-row">
        <div class="search-wrap stock-search-wrap">${ICONS.search}<input class="search" id="stockSearch" placeholder="输入代码或名称，如 301053 或 远信工业" value="${esc(sym)}" autocomplete="off" /></div>
        <button class="btn btn-primary btn-sm" data-action="stock-search">查询</button>
      </div>
      <div class="chips stock-chips"><span class="sub">快速查看：</span>${stockQuickChips()}</div>
    </div>`;
  let body = '';
  if (state.stockLoading && !d) {
    body = `<div class="card loading-box"><div class="spinner dark"></div><div>加载个股走势…</div></div>`;
  } else if (state.stockError) {
    const sug = (state.stockSuggestions || []).map((x) => `<button class="chip stock-chip" data-action="open-stock" data-symbol="${esc(x.symbol)}">${esc(x.symbol)} ${esc(x.name)}</button>`).join('');
    body = `<div class="card"><div class="empty-state" style="padding:30px 10px"><div class="big">${esc(state.stockError)}</div><div>${state.stockSuggestions && state.stockSuggestions.length ? '请选择匹配的股票：' : '请输入 6 位股票代码或名称关键字后点击查询。'}</div>${sug ? `<div class="chips" style="justify-content:center;margin-top:12px">${sug}</div>` : ''}</div></div>`;
  } else if (!d) {
    body = `<div class="card empty-state">
      <div class="big">输入股票代码或名称开始查询</div>
      <div>可查看实时分时走势、当日 B/S 触发点、日 K 线与最近 B/S 信号；交易时段每 3 秒自动刷新，非交易时段展示最近一个交易日。</div>
      <div class="hint" style="max-width:680px;margin:12px auto 0;line-height:1.8">也可以从「盘中预选」结果里点击股票代码、名称或「走势」按钮直接进入；B/S 点为四套通达信公式合并后的统一信号，仅作提示，不构成买卖建议。</div>
    </div>`;
  } else {
    body = stockDetailHTML(d);
  }
  view.innerHTML = `<div class="inner">${top}${searchCard}${body}</div>`;
  updateStockAutoUI();
  if (d) {
    drawStockMinute(d);
    if ((state.stockKPeriod || 'day') === 'day') drawStockDaily(d);
    else drawStockKlineBoard();
  }
}
function stockDetailHTML(d) {
  const q = d.quote || {};
  const cls = signClass(q.change_rate);
  const evs = d.events || [];
  const evChips = evs.length
    ? evs.map((e) => `<span class="bs-tag ${e.type === 'B' ? 'bs-b' : 'bs-s'}" title="${esc(e.reason || '')}">${e.type} ${esc(e.time)} @${Number(e.price).toFixed(2)}</span>`).join('')
    : `<span class="stock-none">今日暂无 B/S 触发</span>`;
  const metrics = [
    ['今开', Number(q.open).toFixed(2)],
    ['最高', Number(q.high).toFixed(2)],
    ['最低', Number(q.low).toFixed(2)],
    ['昨收', Number(q.prev_close).toFixed(2)],
    ['成交量', fmtStockVol(q.volume)],
    ['成交额', fmtStockAmt(q.amount)],
  ].map((x) => `<div class="stock-metric"><span class="sub">${x[0]}</span><b>${x[1]}</b></div>`).join('');
  const sortDescEv = (list) => list
    .map((e, i) => ({ e, i }))
    .sort((x, y) => String(y.e.time || '').localeCompare(String(x.e.time || '')) || y.i - x.i)
    .map((x) => x.e);
  const zoneRows = (list, kind) => list.length
    ? `<div class="table-wrap"><table class="data"><thead><tr><th style="width:62px">时间</th><th style="width:76px" class="r">触发价</th><th>命中的公式与条件</th></tr></thead><tbody>${list.map((e) => `<tr>
        <td class="mono">${esc(e.time)}</td>
        <td class="num" style="font-weight:650">${Number(e.price).toFixed(2)}</td>
        <td class="reason-cell">${esc(e.reason || (e.rules || []).join('；'))}</td>
      </tr>`).join('')}</tbody></table></div>`
    : `<div class="ev-zone-empty">今日暂无${kind === 'B' ? '买点 B' : '卖点 S'}触发</div>`;
  const bEvs = sortDescEv(evs.filter((e) => e.type === 'B'));
  const sEvs = sortDescEv(evs.filter((e) => e.type === 'S'));
  const eventTable = evs.length
    ? `<div class="ev-zones">
        <section class="ev-zone ev-zone-b" id="stockEvB">
          <div class="ev-zone-head"><span class="bsmon-area-badge b">B</span><div class="ev-zone-titles"><div class="ev-zone-title">买点 B 记录</div><div class="ev-zone-sub">${bEvs.length} 次 · 按时间倒序</div></div><span class="bsmon-area-count">${bEvs.length} 条</span></div>
          <div class="ev-zone-body">${zoneRows(bEvs, 'B')}</div>
        </section>
        <section class="ev-zone ev-zone-s" id="stockEvS">
          <div class="ev-zone-head"><span class="bsmon-area-badge s">S</span><div class="ev-zone-titles"><div class="ev-zone-title">卖点 S 记录</div><div class="ev-zone-sub">${sEvs.length} 次 · 按时间倒序</div></div><span class="bsmon-area-count">${sEvs.length} 条</span></div>
          <div class="ev-zone-body">${zoneRows(sEvs, 'S')}</div>
        </section>
      </div>`
    : `<div class="empty-state" style="padding:22px 10px"><div class="big">今日暂无 B/S 触发</div><div>B/S 由四套公式合并判断，触发后会在分时走势线对应价位标出并保留。</div></div>`;
  const srange = state.stockKRange === 120 ? 120 : 60;
  const kperiod = state.stockKPeriod || 'day';
  const kalgo = state.stockKAlgo || 'tdx';
  const isMinK = kperiod !== 'day';
  const kLabel = STOCK_K_MIN_LABELS[kperiod] || '';
  const kTitle = isMinK ? `${kLabel} K 线 · BOLL(20,2) 与 B/S 点` : '日 K 线 · BOLL(20,2) 与统一 B/S 点';
  const kSub = isMinK
    ? `${kalgo === 'tdx' ? '通达信公式①（与副图买卖点一致）' : '统一四公式'} · 最近 ${STOCK_K_MAX_BARS} 根 · 盘中实时更新`
    : '后复权 · 今日为实时临时 K 线';
  return `<div class="card stock-head-card">
      <div class="stock-head">
        <div class="stock-head-main">
          <div class="stock-title-line"><span class="stock-name">${esc(d.name || '')}</span><span class="stock-code">${esc(d.symbol)}</span><span class="pill ${(d.session && d.session.allowed) ? 'amber' : ''}">${esc((d.session && d.session.phase) || '—')}</span><span class="sub">${esc(d.date || '')}</span></div>
          <div class="stock-price-line"><span class="stock-price ${cls}">${Number(q.price).toFixed(2)}</span><span class="stock-chg ${cls}">${q.change >= 0 ? '+' : ''}${Number(q.change).toFixed(2)} ${Number(q.change_rate) >= 0 ? '+' : ''}${Number(q.change_rate).toFixed(2)}%</span><span class="sub" id="stockUpdatedAt">更新于 ${esc(q.time || '')} · 拉取 ${esc(d.updated_at || '')}</span></div>
          <div class="stock-events-line"><span class="sub">今日 B/S：</span>${evChips}</div>
        </div>
        <div class="stock-metrics">${metrics}</div>
      </div>
    </div>
    <div class="card stock-chart-card">
      <div class="card-head" style="padding-bottom:4px"><div class="card-title">分时走势 <span class="sub">实时分时 · 蓝线分时价 / 黄线均价 / 虚线昨收 · 红涨绿跌</span></div><span class="sub" id="stockMinuteRead">移动鼠标查看某一分钟</span></div>
      <div class="card-body"><div class="chart-wrap"><svg id="stockMinuteSvg" class="stock-svg" viewBox="0 0 720 300" role="img" aria-label="分时走势与 B/S 触发点"></svg></div></div>
    </div>
    <div class="card stock-chart-card">
      <div class="card-head" style="padding-bottom:4px">
        <div class="card-title">${kTitle} <span class="sub">${kSub}</span></div>
        <div class="stock-k-tools">
          <div class="chips" style="margin:0">${STOCK_K_PERIODS.map((x) => `<button class="chip ${kperiod === x.key ? 'active' : ''}" data-action="stock-kperiod" data-period="${x.key}">${esc(x.label)}</button>`).join('')}</div>
          ${isMinK
            ? `<div class="chips" style="margin:0"><button class="chip ${kalgo === 'tdx' ? 'active' : ''}" data-action="stock-kalgo" data-algo="tdx" title="与通达信「买卖点」副图一致：B = BOLLB 上穿 WIDTH；S = BOLLB 从 1 上方回落带内">通达信公式①</button><button class="chip ${kalgo === 'unified' ? 'active' : ''}" data-action="stock-kalgo" data-algo="unified" title="四套公式合并后的统一 B/S 规则">统一四公式</button></div>`
            : `<div class="chips" style="margin:0">${[60, 120].map((r) => `<button class="chip ${srange === r ? 'active' : ''}" data-action="stock-range" data-range="${r}">近${r}日</button>`).join('')}</div>`}
        </div>
      </div>
      <div class="card-body"><div class="chart-wrap"><svg id="stockDailySvg" class="stock-svg" viewBox="0 0 720 340" role="img" aria-label="K 线与 B/S 点"></svg></div>${isMinK ? stockKlineHint() : ''}</div>
    </div>
    <div class="card">
      <div class="card-head" style="padding-bottom:4px"><div class="card-title">今日 B/S 触发记录 <span class="sub">共 ${evs.length} 次 · 买点 B / 卖点 S 分两区展示 · 触发后保留在分时走势对应价位</span></div></div>
      <div class="card-body">${eventTable}<div class="bs-legend" style="padding-top:8px"><span class="bs-tag bs-b">B</span><span class="bs-tag bs-s">S</span><span>${esc(d.bs_legend || '')}</span></div></div>
    </div>
    <div class="hint" style="padding:4px 4px 0;line-height:1.8">${esc(d.notice || '')}</div>`;
}
function fmtHands(shares) {
  const hands = Number(shares || 0) / 100;
  if (hands >= 1e4) return (hands / 1e4).toFixed(2) + '万手';
  return Math.round(hands).toLocaleString('en-US') + '手';
}
function ensureChartTip(svg) {
  const wrap = svg.closest('.chart-wrap') || svg.parentElement;
  if (!wrap) return null;
  if (!wrap.classList.contains('chart-wrap')) wrap.classList.add('chart-wrap');
  let tip = wrap.querySelector('.chart-tip');
  if (!tip) {
    tip = document.createElement('div');
    tip.className = 'chart-tip hidden';
    wrap.appendChild(tip);
  }
  return tip;
}
function placeChartTip(tip, wrap, clientX, clientY) {
  if (!tip || !wrap) return;
  const wrapRect = wrap.getBoundingClientRect();
  const tipRect = tip.getBoundingClientRect();
  let x = clientX - wrapRect.left + 14;
  let y = clientY - wrapRect.top + 14;
  if (x + tipRect.width > wrapRect.width - 4) x = clientX - wrapRect.left - tipRect.width - 14;
  if (y + tipRect.height > wrapRect.height - 4) y = clientY - wrapRect.top - tipRect.height - 14;
  x = Math.max(4, x);
  y = Math.max(4, y);
  tip.style.left = x + 'px';
  tip.style.top = y + 'px';
}
function drawStockMinute(d, svgId = 'stockMinuteSvg', readId = 'stockMinuteRead') {
  const svg = document.getElementById(svgId);
  if (!svg) return;
  svg.setAttribute('viewBox', '0 0 720 300');
  const mins = d.minutes || [];
  if (!mins.length) {
    svg.innerHTML = '<text x="360" y="150" text-anchor="middle" fill="#94a3b8" font-size="13">暂无分时数据</text>';
    return;
  }
  const C = { up: '#d93f3f', down: '#12a06a', price: '#2563eb', avg: '#c97a08', grid: '#e2e8f0', text: '#94a3b8' };
  const W = 720, H = 300, L = 56, R = 58, T = 16, PH = 184, VT = 214, VH = 46, AX = 290;
  const x = (idx) => L + (W - L - R) * Math.min(240, Math.max(0, idx)) / 240;
  const q = d.quote || {};
  const prev = Number(q.prev_close) || mins[0].price;
  let hi = Math.max(Number(q.high) || 0, prev);
  let lo = Math.min(Number(q.low) || Infinity, prev);
  mins.forEach((m) => { hi = Math.max(hi, m.price, m.avg); lo = Math.min(lo, m.price, m.avg); });
  if (!isFinite(hi) || !isFinite(lo) || hi <= lo) { hi = prev * 1.01; lo = prev * 0.99; }
  const pad = (hi - lo) * 0.08;
  hi += pad; lo -= pad;
  const y = (v) => T + (hi - v) / (hi - lo) * PH;
  let out = '';
  [hi, prev, lo].forEach((v) => {
    const yy = y(v).toFixed(1);
    out += `<line x1="${L}" y1="${yy}" x2="${W - R}" y2="${yy}" stroke="${C.grid}" stroke-width="1" ${Math.abs(v - prev) < 1e-9 ? 'stroke-dasharray="4 4"' : ''}/>`;
    const pct = ((v / prev - 1) * 100);
    if (Math.abs(y(v) - y(prev)) >= 15 || Math.abs(v - prev) < 1e-9) {
      out += `<text x="${L - 6}" y="${(y(v) + 4).toFixed(1)}" text-anchor="end" fill="${v >= prev ? C.up : C.down}" font-size="11">${pct >= 0 ? '+' : ''}${pct.toFixed(2)}%</text>`;
    }
    out += `<text x="${W - R + 6}" y="${(y(v) + 4).toFixed(1)}" fill="${C.text}" font-size="11">${v.toFixed(2)}</text>`;
  });
  const pts = mins.map((m) => `${x(m.index).toFixed(1)},${y(m.price).toFixed(1)}`).join(' ');
  out += `<polygon points="${x(0).toFixed(1)},${(T + PH)} ${pts} ${x(mins[mins.length - 1].index).toFixed(1)},${(T + PH)}" fill="${C.price}" fill-opacity="0.07"/>`;
  out += `<polyline points="${pts}" fill="none" stroke="${C.price}" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round"/>`;
  const avgPts = mins.map((m) => `${x(m.index).toFixed(1)},${y(m.avg).toFixed(1)}`).join(' ');
  out += `<polyline points="${avgPts}" fill="none" stroke="${C.avg}" stroke-width="1.3" stroke-linejoin="round"/>`;
  let mv = 0;
  mins.forEach((m) => { if (m.vol > mv) mv = m.vol; });
  const bw = Math.max(1.2, (W - L - R) / 240 * 0.62);
  mins.forEach((m, i) => {
    const ref = i === 0 ? prev : mins[i - 1].price;
    const col = m.price >= ref ? C.up : C.down;
    const h = Math.max(1, m.vol / (mv || 1) * VH);
    out += `<rect x="${(x(m.index) - bw / 2).toFixed(1)}" y="${(VT + VH - h).toFixed(1)}" width="${bw.toFixed(1)}" height="${h.toFixed(1)}" fill="${col}"/>`;
  });
  const last = mins[mins.length - 1];
  out += `<circle cx="${x(last.index).toFixed(1)}" cy="${y(last.price).toFixed(1)}" r="3" fill="${C.price}"/>`;
  (d.events || []).forEach((e) => {
    const idx = e.index != null ? e.index : (mins.find((m) => m.time === e.time) || {}).index;
    if (idx == null) return;
    const ex = x(idx), ey = y(e.price);
    const col = e.type === 'B' ? C.up : C.down;
    const by = e.type === 'B' ? Math.min(T + PH - 17, ey + 9) : Math.max(T, ey - 25);
    out += `<g><title>${esc(e.time)} ${e.type} @${Number(e.price).toFixed(2)} · ${esc(e.reason || '')}</title>`;
    out += `<line x1="${ex.toFixed(1)}" y1="${ey.toFixed(1)}" x2="${ex.toFixed(1)}" y2="${e.type === 'B' ? by : by + 16}" stroke="${col}" stroke-width="1" stroke-dasharray="2 2"/>`;
    out += `<rect x="${(ex - 11).toFixed(1)}" y="${by.toFixed(1)}" width="22" height="16" rx="4" fill="#ffffff" stroke="${col}" stroke-width="1.4"/>`;
    out += `<text x="${ex.toFixed(1)}" y="${(by + 11.5).toFixed(1)}" text-anchor="middle" fill="${col}" font-size="11" font-weight="700">${e.type}</text>`;
    out += `<circle cx="${ex.toFixed(1)}" cy="${ey.toFixed(1)}" r="2.5" fill="${col}"/></g>`;
  });
  [[0, '09:30'], [60, '10:30'], [120, '11:30/13:00'], [180, '14:00'], [240, '15:00']].forEach((t) => {
    out += `<text x="${x(t[0]).toFixed(1)}" y="${AX}" text-anchor="${t[0] === 0 ? 'start' : (t[0] === 240 ? 'end' : 'middle')}" fill="${C.text}" font-size="11">${t[1]}</text>`;
  });
  out += `<line class="chart-cross" data-cross="v" x1="0" y1="${T}" x2="0" y2="${VT + VH}" stroke="#94a3b8" stroke-width="1" stroke-dasharray="3 3" opacity="0"/>`;
  out += `<line class="chart-cross" data-cross="h" x1="${L}" y1="0" x2="${W - R}" y2="0" stroke="#94a3b8" stroke-width="1" stroke-dasharray="3 3" opacity="0"/>`;
  out += `<circle class="chart-cross" data-cross="d" cx="0" cy="0" r="3.2" fill="#2563eb" stroke="#ffffff" stroke-width="1.2" opacity="0"/>`;
  svg.innerHTML = out;
  const read = document.getElementById(readId);
  const tip = ensureChartTip(svg);
  const crossV = svg.querySelector('[data-cross="v"]');
  const crossH = svg.querySelector('[data-cross="h"]');
  const crossD = svg.querySelector('[data-cross="d"]');
  const hideCross = () => {
    if (tip) tip.classList.add('hidden');
    [crossV, crossH, crossD].forEach((el) => { if (el) el.setAttribute('opacity', '0'); });
  };
  const resetRead = () => { if (read) read.textContent = '移动鼠标查看某一分钟'; hideCross(); };
  const eventsAt = (time) => (d.events || []).filter((e) => e.time === time);
  svg.onmousemove = (ev) => {
    const rect = svg.getBoundingClientRect();
    if (!rect.width) return;
    const sx = (ev.clientX - rect.left) / rect.width * W;
    const sy = (ev.clientY - rect.top) / rect.height * H;
    if (sx < L - 2 || sx > W - R + 2 || sy < T - 4 || sy > VT + VH + 4) { resetRead(); return; }
    const target = Math.round((sx - L) / (W - L - R) * 240);
    let best = mins[0], bestD = Infinity;
    mins.forEach((m) => { const dlt = Math.abs(m.index - target); if (dlt < bestD) { bestD = dlt; best = m; } });
    const pct = (best.price / prev - 1) * 100;
    if (read) read.textContent = best.time + '  价 ' + best.price.toFixed(2) + '  ' + (pct >= 0 ? '+' : '') + pct.toFixed(2) + '%  均价 ' + best.avg.toFixed(2);
    const bx = x(best.index), by = y(best.price);
    if (crossV) { crossV.setAttribute('x1', bx.toFixed(1)); crossV.setAttribute('x2', bx.toFixed(1)); crossV.setAttribute('opacity', '1'); }
    if (crossH) { crossH.setAttribute('y1', by.toFixed(1)); crossH.setAttribute('y2', by.toFixed(1)); crossH.setAttribute('opacity', '1'); }
    if (crossD) { crossD.setAttribute('cx', bx.toFixed(1)); crossD.setAttribute('cy', by.toFixed(1)); crossD.setAttribute('opacity', '1'); }
    if (tip) {
      let html = `<div class="ct-time">${esc(best.time)}</div>`
        + `<div class="ct-row"><span>价格</span><b class="${pct >= 0 ? 'up' : 'down'}">${best.price.toFixed(2)} <small>${pct >= 0 ? '+' : ''}${pct.toFixed(2)}%</small></b></div>`
        + `<div class="ct-row"><span>均价</span><b>${best.avg.toFixed(2)}</b></div>`
        + `<div class="ct-row"><span>成交量</span><b>${fmtHands(best.vol)}</b></div>`
        + `<div class="ct-row"><span>累计成交</span><b>${fmtHands(best.cum_vol)}</b></div>`;
      eventsAt(best.time).forEach((e) => {
        const isB = e.type === 'B';
        html += `<div class="ct-ev ${isB ? 'ct-ev-b' : 'ct-ev-s'}"><b>${isB ? 'B 买点' : 'S 卖点'} @${Number(e.price).toFixed(2)}</b><span>${esc(e.reason || (e.rules || []).join('；'))}</span></div>`;
      });
      tip.innerHTML = html;
      tip.classList.remove('hidden');
      placeChartTip(tip, svg.closest('.chart-wrap'), ev.clientX, ev.clientY);
    }
  };
  svg.onmouseleave = resetRead;
  resetRead();
}
function drawStockDaily(d) {
  const all = d.daily || [];
  const NMAX = state.stockKRange === 120 ? 120 : 60;
  drawKlineBars('stockDailySvg', all.slice(-NMAX), {
    empty: '暂无日 K 数据',
    axisLabel: (b) => String(b.date || '').slice(5),
    tipTitle: (b) => `${b.date}${b.temp ? ' · 实时' : ''}`,
  });
}
function drawKlineBars(svgId, allBars, opts) {
  opts = opts || {};
  const svg = document.getElementById(svgId);
  if (!svg) return;
  const all = allBars || [];
  svg.setAttribute('viewBox', '0 0 720 340');
  if (!all.length) {
    svg.innerHTML = `<text x="360" y="170" text-anchor="middle" fill="#94a3b8" font-size="13">${esc(opts.empty || '暂无 K 线数据')}</text>`;
    return;
  }
  const C = { up: '#d93f3f', down: '#12a06a', grid: '#e2e8f0', text: '#94a3b8', mid: '#c97a08', band: '#94a3b8' };
  const NMAX = opts.maxBars || all.length;
  const bars = all.slice(-NMAX);
  const N = bars.length;
  const W = 720, H = 340, L = 14, R = 64, T = 16, PE = 224, VT = 246, VH = 50, AX = 326;
  const step = (W - L - R) / N;
  const cw = Math.max(1.6, Math.min(7, step * 0.62));
  const cx = (i) => L + step * (i + 0.5);
  let hi = -1e18, lo = 1e18;
  bars.forEach((b) => {
    hi = Math.max(hi, b.high); lo = Math.min(lo, b.low);
    if (b.top != null) hi = Math.max(hi, b.top);
    if (b.bottom != null) lo = Math.min(lo, b.bottom);
  });
  if (!isFinite(hi) || !isFinite(lo) || hi <= lo) { hi = 1; lo = 0; }
  const pad = (hi - lo) * 0.08;
  hi += pad; lo -= pad;
  const y = (v) => T + (hi - v) / (hi - lo) * PE;
  const axisLabel = opts.axisLabel || ((b) => String(b.date || '').slice(5));
  const tipTitle = opts.tipTitle || ((b) => `${b.date}${b.temp ? ' · 实时' : ''}`);
  let out = '';
  for (let k = 0; k < 4; k++) {
    const gv = hi - (hi - lo) * k / 3;
    out += `<line x1="${L}" y1="${y(gv).toFixed(1)}" x2="${W - R}" y2="${y(gv).toFixed(1)}" stroke="${C.grid}" stroke-width="1"/>`;
    out += `<text x="${W - R + 6}" y="${(y(gv) + 4).toFixed(1)}" fill="${C.text}" font-size="11">${gv.toFixed(2)}</text>`;
  }
  const linePts = (key) => {
    const arr = [];
    bars.forEach((b, i) => { if (b[key] != null) arr.push(`${cx(i).toFixed(1)},${y(b[key]).toFixed(1)}`); });
    return arr.join(' ');
  };
  const topPts = linePts('top'), botPts = linePts('bottom'), midPts = linePts('mid');
  if (topPts) out += `<polyline points="${topPts}" fill="none" stroke="${C.band}" stroke-width="1" stroke-dasharray="3 3" opacity="0.65"/>`;
  if (botPts) out += `<polyline points="${botPts}" fill="none" stroke="${C.band}" stroke-width="1" stroke-dasharray="3 3" opacity="0.65"/>`;
  if (midPts) out += `<polyline points="${midPts}" fill="none" stroke="${C.mid}" stroke-width="1.2"/>`;
  let mv = 0;
  bars.forEach((b) => { if (b.volume > mv) mv = b.volume; });
  bars.forEach((b, i) => {
    const up = b.close >= b.open;
    const col = up ? C.up : C.down;
    const x = cx(i);
    const tt = tipTitle(b);
    out += `<g><title>${esc(tt)} 开${Number(b.open).toFixed(2)} 高${Number(b.high).toFixed(2)} 低${Number(b.low).toFixed(2)} 收${Number(b.close).toFixed(2)}</title>`;
    out += `<line x1="${x.toFixed(1)}" y1="${y(b.high).toFixed(1)}" x2="${x.toFixed(1)}" y2="${y(b.low).toFixed(1)}" stroke="${col}" stroke-width="1"/>`;
    const y1 = y(Math.max(b.open, b.close)), y2 = y(Math.min(b.open, b.close));
    out += `<rect x="${(x - cw / 2).toFixed(1)}" y="${y1.toFixed(1)}" width="${cw.toFixed(1)}" height="${Math.max(1, y2 - y1).toFixed(1)}" fill="${col}"/>`;
    const vh = Math.max(1, (b.volume || 0) / (mv || 1) * VH);
    out += `<rect x="${(x - cw / 2).toFixed(1)}" y="${(VT + VH - vh).toFixed(1)}" width="${cw.toFixed(1)}" height="${vh.toFixed(1)}" fill="${col}" opacity="0.72"/></g>`;
    const bw = 18, bh = 15;
    if (b.b) {
      const bx = Math.max(L, Math.min(W - R - bw, x - bw / 2));
      const byy = Math.max(T, Math.min(T + PE - bh + 4, y(b.low) + 4));
      out += `<g><title>B · ${esc(tt)} · ${esc(b.b_reason || '')}</title><rect x="${bx.toFixed(1)}" y="${byy.toFixed(1)}" width="${bw}" height="${bh}" rx="3" fill="#ffffff" stroke="${C.up}" stroke-width="1.1"/><text x="${(bx + bw / 2).toFixed(1)}" y="${(byy + 11.5).toFixed(1)}" text-anchor="middle" fill="${C.up}" font-size="10.5" font-weight="700">B</text></g>`;
    }
    if (b.s) {
      const bx = Math.max(L, Math.min(W - R - bw, x - bw / 2));
      const byy = Math.max(T, Math.min(T + PE - bh + 4, y(b.high) - 4 - bh));
      out += `<g><title>S · ${esc(tt)} · ${esc(b.s_reason || '')}</title><rect x="${bx.toFixed(1)}" y="${byy.toFixed(1)}" width="${bw}" height="${bh}" rx="3" fill="#ffffff" stroke="${C.down}" stroke-width="1.1"/><text x="${(bx + bw / 2).toFixed(1)}" y="${(byy + 11.5).toFixed(1)}" text-anchor="middle" fill="${C.down}" font-size="10.5" font-weight="700">S</text></g>`;
    }
  });
  const lbl = [0, Math.floor((N - 1) / 4), Math.floor((N - 1) / 2), Math.floor((N - 1) * 3 / 4), N - 1];
  lbl.forEach((i) => {
    if (!bars[i]) return;
    out += `<text x="${cx(i).toFixed(1)}" y="${AX}" text-anchor="${i === 0 ? 'start' : (i === N - 1 ? 'end' : 'middle')}" fill="${C.text}" font-size="11">${esc(axisLabel(bars[i]))}</text>`;
  });
  out += `<line class="chart-cross" data-dcross="v" x1="0" y1="${T}" x2="0" y2="${VT + VH}" stroke="#94a3b8" stroke-width="1" stroke-dasharray="3 3" opacity="0"/>`;
  out += `<line class="chart-cross" data-dcross="h" x1="${L}" y1="0" x2="${W - R}" y2="0" stroke="#94a3b8" stroke-width="1" stroke-dasharray="3 3" opacity="0"/>`;
  out += `<circle class="chart-cross" data-dcross="d" cx="0" cy="0" r="3.2" fill="#94a3b8" stroke="#ffffff" stroke-width="1.2" opacity="0"/>`;
  svg.innerHTML = out;
  const tip = ensureChartTip(svg);
  const cv = svg.querySelector('[data-dcross="v"]');
  const ch = svg.querySelector('[data-dcross="h"]');
  const cd = svg.querySelector('[data-dcross="d"]');
  const hide = () => {
    if (tip) tip.classList.add('hidden');
    [cv, ch, cd].forEach((el) => { if (el) el.setAttribute('opacity', '0'); });
  };
  svg.onmousemove = (ev) => {
    const rect = svg.getBoundingClientRect();
    if (!rect.width) return;
    const sx = (ev.clientX - rect.left) / rect.width * W;
    const sy = (ev.clientY - rect.top) / rect.height * H;
    if (sx < L || sx > W - R || sy < T || sy > VT + VH) { hide(); return; }
    const i = Math.max(0, Math.min(N - 1, Math.floor((sx - L) / step)));
    const b = bars[i];
    const prevC = i > 0 ? bars[i - 1].close : b.open;
    const pct = prevC ? (b.close / prevC - 1) * 100 : 0;
    const col = b.close >= b.open ? C.up : C.down;
    if (cv) { cv.setAttribute('x1', cx(i).toFixed(1)); cv.setAttribute('x2', cx(i).toFixed(1)); cv.setAttribute('opacity', '1'); }
    if (ch) { ch.setAttribute('y1', y(b.close).toFixed(1)); ch.setAttribute('y2', y(b.close).toFixed(1)); ch.setAttribute('opacity', '1'); }
    if (cd) { cd.setAttribute('cx', cx(i).toFixed(1)); cd.setAttribute('cy', y(b.close).toFixed(1)); cd.setAttribute('fill', col); cd.setAttribute('opacity', '1'); }
    if (!tip) return;
    const tt = tipTitle(b);
    let html = `<div class="ct-time">${esc(tt)}</div>`
      + `<div class="ct-row"><span>开盘</span><b>${Number(b.open).toFixed(2)}</b></div>`
      + `<div class="ct-row"><span>最高</span><b class="up">${Number(b.high).toFixed(2)}</b></div>`
      + `<div class="ct-row"><span>最低</span><b class="down">${Number(b.low).toFixed(2)}</b></div>`
      + `<div class="ct-row"><span>收盘</span><b class="${pct >= 0 ? 'up' : 'down'}">${Number(b.close).toFixed(2)} <small>${pct >= 0 ? '+' : ''}${pct.toFixed(2)}%</small></b></div>`
      + `<div class="ct-row"><span>成交量</span><b>${fmtHands(b.volume)}</b></div>`;
    if (opts.showMid && b.mid != null) html += `<div class="ct-row"><span>BOLL中轨</span><b>${Number(b.mid).toFixed(2)}</b></div>`;
    if (b.b) html += `<div class="ct-ev ct-ev-b"><b>B 买点</b><span>${esc(b.b_reason || '')}</span></div>`;
    if (b.s) html += `<div class="ct-ev ct-ev-s"><b>S 卖点</b><span>${esc(b.s_reason || '')}</span></div>`;
    tip.innerHTML = html;
    tip.classList.remove('hidden');
    placeChartTip(tip, svg.closest('.chart-wrap'), ev.clientX, ev.clientY);
  };
  svg.onmouseleave = hide;
}
function drawStockKlineBoard() {
  const svg = document.getElementById('stockDailySvg');
  if (!svg) return;
  svg.setAttribute('viewBox', '0 0 720 340');
  if (state.stockKlineLoading) {
    svg.innerHTML = '<text x="360" y="170" text-anchor="middle" fill="#94a3b8" font-size="13">加载分钟 K 线…</text>';
    return;
  }
  if (state.stockKlineError) {
    svg.innerHTML = `<text x="360" y="160" text-anchor="middle" fill="#94a3b8" font-size="13">分钟 K 线加载失败</text><text x="360" y="184" text-anchor="middle" fill="#94a3b8" font-size="11">${esc(String(state.stockKlineError).slice(0, 46))}</text>`;
    return;
  }
  const k = state.stockKline;
  if (!k || k.symbol !== state.stockSymbol || k.period !== state.stockKPeriod || k.algo !== state.stockKAlgo) {
    svg.innerHTML = '<text x="360" y="170" text-anchor="middle" fill="#94a3b8" font-size="13">暂无分钟 K 线数据</text>';
    return;
  }
  drawKlineBars('stockDailySvg', k.bars || [], {
    empty: '暂无分钟 K 线数据',
    maxBars: STOCK_K_MAX_BARS,
    axisLabel: (b) => String(b.label || ''),
    tipTitle: (b) => String(b.label || ''),
    showMid: true,
  });
}
function stockKlineHint() {
  const k = state.stockKline;
  if (!k || state.stockKlineLoading || state.stockKlineError || k.symbol !== state.stockSymbol || k.period !== state.stockKPeriod || k.algo !== state.stockKAlgo) return '';
  return `<div class="stock-k-legend"><span class="bs-tag bs-b">B</span><span class="sub">${Number(k.bs_b_count || 0)} 个</span><span class="bs-tag bs-s">S</span><span class="sub">${Number(k.bs_s_count || 0)} 个</span><span class="sub">· ${esc(k.legend || '')} · 更新于 ${esc(k.updated_at || '')}</span></div>`;
}

// ── B/S 实时监控页 ──
function bsmonAutoLabel(sec) {
  if (sec === 60) return '1 分钟';
  if (sec === 120) return '2 分钟';
  return sec + ' 秒';
}
function bsmonNowSec() { return Date.now() / 1000 + (state.bsmonOffset || 0); }
function bsmonNewSet() { return new Set(state.bsmonNewIds || []); }
function bsmonItemHTML(e, kind, newSet) {
  const isNew = newSet.has(e.id);
  const chg = e.change_rate != null ? fmtPctNum(e.change_rate) : '—';
  const price = e.price != null ? Number(e.price).toFixed(2) : '—';
  const strats = (e.strategies || []).join('、');
  return `<div class="bsmon-item bsmon-item-${kind}${isNew ? ' is-new' : ''}">
      <div class="bsmon-item-top">
        <span class="bsmon-item-time">${esc(e.time || '')}</span>
        ${isNew ? '<span class="tag tag-new" title="本次刷新新触发">新</span>' : ''}
        ${Number(e.hits || 1) > 1 ? `<span class="bsmon-hits" title="1 分钟内重复触发已合并记录">触发 ×${esc(e.hits)}</span>` : ''}
        <span class="bsmon-item-price">${esc(price)}</span>
        <span class="bsmon-item-chg ${signClass(e.change_rate)}">${esc(chg)}</span>
      </div>
      <div class="bsmon-item-name">
        <span class="code-cell stock-jump" data-action="open-stock" data-symbol="${esc(e.symbol)}" title="点击查看实时走势与 B/S 点">${esc(e.symbol)}</span>
        <span class="name-cell stock-jump" data-action="open-stock" data-symbol="${esc(e.symbol)}" title="点击查看实时走势与 B/S 点">${esc(e.name || '—')}</span>
        <button class="bsmon-focus-btn" data-action="set-focus" data-symbol="${esc(e.symbol)}" title="设为重点监控：实时盯这只股票的 B/S 买点与卖点">重点</button>
      </div>
      <div class="bsmon-item-reason" title="${esc(e.reason || '')}">${esc(e.reason || '满足统一 B/S 条件')}</div>
      ${strats ? `<div class="bsmon-item-strats" title="命中策略">盘中预选：${esc(strats)}</div>` : ''}
    </div>`;
}
function bsmonTodayHTML() {
  const d = state.bsmon || {};
  const events = Array.isArray(d.events) ? d.events : [];
  const newSet = bsmonNewSet();
  const sorted = events.slice().sort((a, b) => Number(b.ts || 0) - Number(a.ts || 0) || Number(b.id || 0) - Number(a.id || 0));
  const counts = d.counts || {};
  const zone = (kind, list) => {
    const isB = kind === 'B';
    const rows = list.map((e) => {
      const isNew = newSet.has(e.id);
      const chg = e.change_rate != null ? fmtPctNum(e.change_rate) : '—';
      const strats = (e.strategies || []).join('、');
      return `<tr class="${isNew ? 'new-row' : ''}">
          <td class="mono">${esc(e.time || '')}${Number(e.hits || 1) > 1 ? `<span class="bsmon-hits" title="1 分钟内重复触发已合并记录">×${esc(e.hits)}</span>` : ''}</td>
          <td><div><span class="code-cell stock-jump" data-action="open-stock" data-symbol="${esc(e.symbol)}">${esc(e.symbol)}</span></div><div><span class="name-cell stock-jump" data-action="open-stock" data-symbol="${esc(e.symbol)}">${esc(e.name || '—')}</span></div></td>
          <td class="num" style="font-weight:650">${e.price != null ? Number(e.price).toFixed(2) : '—'}</td>
          <td class="chg ${signClass(e.change_rate)}" style="text-align:right">${esc(chg)}</td>
          <td class="reason-cell">${esc(e.reason || '')}${strats ? `<div class="bsmon-tzone-strats">预选：${esc(strats)}</div>` : ''}</td>
          <td><button class="xq-link stock-btn" data-action="open-stock" data-symbol="${esc(e.symbol)}">走势</button></td>
        </tr>`;
    }).join('');
    const body = list.length
      ? `<div class="table-wrap"><table class="data bsmon-today-table">
          <thead><tr><th style="width:56px">时间</th><th style="width:104px">股票</th><th style="width:56px" class="r">价位</th><th style="width:64px" class="r">涨跌幅</th><th>触发原因 / 预选策略</th><th style="width:42px">走势</th></tr></thead>
          <tbody>${rows}</tbody></table></div>`
      : `<div class="bsmon-tzone-empty">今日暂无${isB ? '买点 B' : '卖点 S'}触发</div>`;
    return `<section class="bsmon-tzone bsmon-tzone-${kind.toLowerCase()}" id="bsmonToday${kind}">
        <div class="bsmon-tzone-head">
          <span class="bsmon-area-badge ${kind.toLowerCase()}">${kind}</span>
          <div class="bsmon-tzone-titles"><div class="bsmon-tzone-title">${isB ? '买点 B 列表' : '卖点 S 列表'}</div><div class="bsmon-tzone-sub">最新触发在最上面 · 今日共 ${list.length} 条</div></div>
          <span class="bsmon-area-count">${list.length} 条</span>
        </div>
        <div class="bsmon-tzone-body">${body}</div>
      </section>`;
  };
  const body = events.length
    ? `<div class="bsmon-today-zones">${zone('B', sorted.filter((e) => e.type === 'B'))}${zone('S', sorted.filter((e) => e.type === 'S'))}</div>`
    : `<div class="card"><div class="bsmon-area-empty" style="padding:34px 8px">今日尚未记录到新触发的 B/S 信号（首次刷新先建立基线，之后每次刷新把由未触发变为触发的操作点记录到左右列表最上方）</div></div>`;
  return `<div class="bsmon-dual" id="bsmonHistory">
      ${body}
    </div>`;
}
function bsmonStatusText() {
  const sec = state.bsmonAutoSec;
  if (!sec) return { text: '手动刷新（未开启自动刷新）', cls: '' };
  if (state.bsmonFetching) return { text: '正在刷新…', cls: 'wait' };
  if (state.bsmonAutoError) {
    const left = state.bsmonNextAt ? Math.max(1, Math.ceil((state.bsmonNextAt - Date.now()) / 1000)) : 0;
    return { text: state.bsmonAutoError + (left ? `，${left} 秒后重试` : ''), cls: 'error' };
  }
  const sess = state.bsmonSession || {};
  if (!sess.allowed) return { text: '非交易时段，自动刷新已暂停', cls: 'paused' };
  if (document.hidden) return { text: '页面在后台，自动刷新暂停', cls: 'paused' };
  if (!state.bsmonNextAt) return { text: '等待安排下一次刷新…', cls: '' };
  const left = Math.max(0, Math.ceil((state.bsmonNextAt - Date.now()) / 1000));
  return { text: `约 ${left} 秒后自动刷新`, cls: '' };
}
function updateBsMonAutoUI() {
  const el = document.getElementById('bsmonAutoStatus');
  if (el) {
    const st = bsmonStatusText();
    el.textContent = st.text;
    el.className = 'intra-auto-status' + (st.cls ? ' ' + st.cls : '');
  }
  const sel = document.getElementById('bsmonAutoSel');
  if (sel && Number(sel.value) !== Number(state.bsmonAutoSec)) sel.value = String(state.bsmonAutoSec);
  const btn = document.getElementById('btnBsmonRefresh');
  if (btn) {
    btn.disabled = !!state.bsmonFetching;
    const lbl = document.getElementById('bsmonRefreshLbl');
    if (lbl) lbl.textContent = state.bsmonFetching ? '刷新中…' : '立即刷新';
  }
}
function ensureBsMonTicker() {
  if (state.bsmonTick) return;
  state.bsmonTick = setInterval(bsmonAutoTick, 500);
}
function stopBsMonAuto() {
  if (state.bsmonTick) { clearInterval(state.bsmonTick); state.bsmonTick = null; }
  state.bsmonNextAt = 0;
  state.bsmonAutoPending = false;
}
async function bsmonAutoTick() {
  if (!poolTabActive()) { stopBsMonAuto(); return; }
  updateBsMonAutoUI();
  const sec = state.bsmonAutoSec;
  const sess = state.bsmonSession || {};
  if (!sec || !sess.allowed) return;
  if (document.hidden) return;
  if (!state.bsmonNextAt) { state.bsmonNextAt = Date.now() + sec * 1000; return; }
  if (Date.now() < state.bsmonNextAt) return;
  if (state.bsmonFetching || state.bsmonAutoPending) return;
  state.bsmonAutoPending = true;
  try { await runBsMonRefresh(true); } finally { state.bsmonAutoPending = false; }
}
async function runBsMonRefresh(auto) {
  if (state.bsmonFetching) return;
  state.bsmonFetching = true;
  state.bsmonAutoError = '';
  if (poolTabActive()) {
    if (auto) updateBsMonAutoUI();
    else renderBsMon();
  }
  try {
    const d = await api('/api/bs_monitor/refresh', { method: 'POST', body: '{}' });
    if (d && d.ts) state.bsmonOffset = Number(d.ts) - Date.now() / 1000;
    if (d && d.session) state.bsmonSession = d.session;
    state.bsmon = d || null;
    state.bsmonError = (d && d.ok === false) ? (d.error || d.message || '刷新失败') : '';
    if (d && d.ok !== false) state.bsmonPoolError = '';
    state.bsmonNewIds = (d && Array.isArray(d.new_event_ids)) ? d.new_event_ids : [];
    const sess = state.bsmonSession || {};
    state.bsmonNextAt = (state.bsmonAutoSec && sess.allowed) ? Date.now() + state.bsmonAutoSec * 1000 : 0;
    if (!auto && state.bsmonError) toast(state.bsmonError, 'warn');
  } catch (e) {
    state.bsmonError = '刷新失败：' + e.message;
    if (auto) state.bsmonAutoError = '自动刷新失败：' + e.message;
    else toast(state.bsmonError, 'err');
    if (state.bsmonAutoSec) state.bsmonNextAt = Date.now() + state.bsmonAutoSec * 1000;
  } finally {
    state.bsmonFetching = false;
    if (poolTabActive()) {
      renderBsMon();
      ensureBsMonTicker();
    }
  }
}
async function enterBsMon() {
  const view = $('#view');
  if (!state.bsmon) view.innerHTML = loadingHTML('加载 B/S 监控…');
  try {
    const d = await api('/api/bs_monitor');
    if (d) {
      if (d.ts) state.bsmonOffset = Number(d.ts) - Date.now() / 1000;
      state.bsmon = d;
      if (d.session) state.bsmonSession = d.session;
      state.bsmonPoolError = d.pool_error || '';
      if (d.ok !== false) state.bsmonError = '';
    }
  } catch (e) {
    state.bsmonError = '加载 B/S 监控失败：' + e.message;
  }
  if (state.page !== 'bsmon') return;
  renderBsMon();
  ensureBsMonTicker();
  const sess = state.bsmonSession || {};
  if (sess.allowed && !state.bsmonFetching) {
    await runBsMonRefresh(true);
  } else {
    state.bsmonNextAt = (state.bsmonAutoSec && sess.allowed) ? Date.now() + state.bsmonAutoSec * 1000 : 0;
    updateBsMonAutoUI();
  }
}
function renderBsMon() {
  const view = $('#view');
  if (!view) return;
  if (state.page === 'bsmon' && state.bsmonTab === 'focus') return;
  const d = state.bsmon || {};
  const sess = state.bsmonSession || d.session || { allowed: false, phase: '', message: '' };
  const fetching = !!state.bsmonFetching;
  const top = `<div class="ops">
      <div class="ops-left">
        <div class="ops-title">股票池 B/S 实时监控 <span class="pill ${sess.allowed ? 'amber' : ''}">${esc(sess.phase || (sess.allowed ? '交易中' : '非交易时段'))}</span></div>
        <div class="ops-desc">以最近一次「盘中预选」股票池为范围，默认每 10 秒用最新价与今日累计成交量重算统一 B/S，记录「未触发 → 触发」的操作点：左侧「买点 B 列表」、右侧「卖点 S 列表」，每次刷新把最新操作点记在最上面；仅在内存中记录，不写库、不推飞书。</div>
      </div>
      <div class="ops-actions">
        <div class="intra-auto">
          <span class="intra-auto-label">刷新频率</span>
          <select id="bsmonAutoSel" class="intra-select" title="停留在本模块时按所选频率刷新；切换页面或非交易时段自动暂停">
            ${BSMON_AUTO_OPTIONS.map((o) => `<option value="${o.sec}" ${Number(state.bsmonAutoSec) === o.sec ? 'selected' : ''}>${esc(o.label)}</option>`).join('')}
          </select>
          <span id="bsmonAutoStatus" class="intra-auto-status"></span>
        </div>
        <button class="btn btn-primary" id="btnBsmonRefresh" data-action="bsmon-refresh" ${fetching ? 'disabled' : ''}>${ICONS.refresh}<span id="bsmonRefreshLbl">${fetching ? '刷新中…' : '立即刷新'}</span></button>
      </div>
    </div>`;

  const pool = d.pool;
  const poolStrip = `<div class="bsmon-status-line">
      ${pool && pool.count ? `<span class="pill amber">盘中预选股票池</span><span>股票池 <b style="color:var(--ink)">${fmtInt(pool.count)}</b> 只</span><span>预选扫描于 <b style="color:var(--ink)">${esc(pool.generated_at || '')}</b></span>` : '<span class="pill">盘中预选股票池</span><span>暂无可用股票池</span>'}
      ${d.last_poll_at ? `<span>上次刷新 <b style="color:var(--ink)">${esc(String(d.last_poll_at).slice(11))}</b></span><span>耗时 ${Number(d.last_duration_sec || 0).toFixed(2)}s</span><span>已评估 ${fmtInt(d.evaluated || 0)} 只${d.missing ? `（跳过 ${fmtInt(d.missing)} 只）` : ''}</span>` : '<span>尚未开始刷新</span>'}
      <span class="bsmon-legend"><span class="bs-tag bs-b">B</span>买点 <span class="bs-tag bs-s">S</span>卖点</span>
    </div>`;

  const errMsg = state.bsmonError || state.bsmonPoolError || (d.ok === false ? (d.error || d.message || '') : '');
  const banners = [];
  if (!sess.allowed) {
    banners.push(`<div class="intra-banner">${ICONS.info}<span>${esc(sess.message || '当前不在交易时段')}；自动刷新已暂停，仍可手动刷新查看最近一次状态。</span></div>`);
  }
  if (errMsg) {
    banners.push(`<div class="intra-banner bsmon-err">${ICONS.info}<span>${esc(errMsg)}</span></div>`);
  }
  if (d.ok !== false && d.message && !errMsg) {
    banners.push(`<div class="bsmon-refresh-note">${ICONS.info}<span>${esc(d.message)}</span></div>`);
  }

  let body = '';
  if (errMsg && !(pool && pool.count)) {
    body = `<div class="card empty-state">
        <div class="empty-ico">${ICONS.bsmon}</div>
        <div class="big">暂无可监控的盘中预选股票池</div>
        <div style="margin-bottom:14px">${esc(errMsg)}</div>
        <button class="btn btn-primary btn-sm" data-action="bsmon-go-intraday">去「盘中预选」</button>
      </div>`;
  } else {
    body = bsmonTodayHTML();
  }
  view.innerHTML = `<div class="inner">${bsmonTabBar()}${top}${poolStrip}${banners.join('')}${body}</div>`;
  updateBsMonAutoUI();
}

// ── 重点监控页（全局监控） ──
function focusAutoLabel(sec) {
  if (sec === 60) return '1 分钟';
  return sec + ' 秒';
}
function focusEventKey(symbol, day, ev) {
  return `${symbol || ''}|${day || ''}|${ev.time || ''}|${ev.type || ''}`;
}
function focusSymbols() {
  return ((state.focusSettings || {}).symbols) || [];
}
function focusSelected() {
  const list = focusSymbols();
  const sel = (state.focusSettings || {}).selected || '';
  if (sel && list.some((x) => x.symbol === sel)) return sel;
  return list.length ? list[0].symbol : '';
}
function focusStockEntry(sym) {
  const stocks = (state.focus && state.focus.stocks) || [];
  return stocks.find((x) => x.symbol === sym) || null;
}
function focusSelectedName(sym) {
  const item = focusSymbols().find((x) => x.symbol === sym);
  const ent = focusStockEntry(sym);
  return (ent && ent.ok && ent.detail && ent.detail.name) || (item && item.name) || (ent && ent.name) || '';
}
function renderFocusAlertHost() {
  const host = document.getElementById('focusAlertHost');
  if (!host) return;
  const alerts = state.focusAlerts || [];
  host.innerHTML = alerts.map((a) => {
    if (a.items && a.items.length > 1) {
      const n = a.items.length;
      const lines = a.items.slice(0, 4).map((it) => {
        const ev = it.event || {};
        const isB = ev.type === 'B';
        return `<div class="focus-alert-line"><span class="focus-alert-mini ${isB ? 'is-b' : 'is-s'}">${isB ? 'B' : 'S'}</span><b>${esc(it.name || '')} ${esc(it.symbol || '')}</b> · ${esc(ev.time || '')} @${ev.price != null ? Number(ev.price).toFixed(2) : '—'} · ${esc(ev.reason || '')}</div>`;
      }).join('');
      const more = n > 4 ? `<div class="focus-alert-sub">另有 ${n - 4} 只触发，进入页面查看</div>` : '';
      const hasB = a.items.some((x) => (x.event || {}).type === 'B');
      const hasS = a.items.some((x) => (x.event || {}).type === 'S');
      const cls = hasB && hasS ? 'focus-alert-multi' : (hasB ? 'focus-alert-b' : 'focus-alert-s');
      return `<div class="focus-alert focus-alert-many ${cls}">
          <span class="focus-alert-badge">${n}</span>
          <div class="focus-alert-main">
            <div class="focus-alert-title">重点监控：${n} 只股票触发新 B/S 信号</div>
            <div class="focus-alert-lines">${lines}${more}</div>
          </div>
          <button class="btn btn-secondary btn-sm" data-action="focus-alert-view">查看</button>
          <button class="xq-link" data-action="focus-alert-close" data-key="${esc(a.key)}">知道了</button>
        </div>`;
    }
    const ev = a.event || a.ev || {};
    const isB = ev.type === 'B';
    return `<div class="focus-alert ${isB ? 'focus-alert-b' : 'focus-alert-s'}">
        <span class="focus-alert-badge">${isB ? 'B' : 'S'}</span>
        <div class="focus-alert-main">
          <div class="focus-alert-title">${isB ? '买点 B 触发' : '卖点 S 触发'} · ${esc(a.name || '')} ${esc(a.symbol || '')}</div>
          <div class="focus-alert-sub">${esc(ev.time || '')} · 触发价 ${ev.price != null ? Number(ev.price).toFixed(2) : '—'} · ${esc(ev.reason || '')}</div>
        </div>
        <button class="btn btn-secondary btn-sm" data-action="focus-alert-view">查看走势</button>
        <button class="xq-link" data-action="focus-alert-close" data-key="${esc(a.key)}">知道了</button>
      </div>`;
  }).join('');
}
function updateNavFocusDot() {
  const dot = document.getElementById('navFocusDot');
  if (dot) dot.classList.toggle('hidden', !state.focusUnseen);
  const tabDot = document.getElementById('bsmonFocusTabDot');
  if (tabDot) tabDot.classList.toggle('hidden', !state.focusUnseen);
}
function dismissFocusAlert(key) {
  state.focusAlerts = (state.focusAlerts || []).filter((a) => a.key !== key);
  renderFocusAlertHost();
}
function focusBeepUnlock() {
  try {
    const AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) return null;
    if (!state.focusAudioCtx) state.focusAudioCtx = new AC();
    if (state.focusAudioCtx.state === 'suspended') state.focusAudioCtx.resume().catch(() => {});
    return state.focusAudioCtx;
  } catch (e) { return null; }
}
function playFocusBeep(type) {
  try {
    const ctx = focusBeepUnlock();
    if (!ctx) return;
    const t0 = ctx.currentTime + 0.02;
    const freqs = type === 'B' ? [880, 1175] : [440, 330];
    freqs.forEach((f, i) => {
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = 'sine';
      osc.frequency.value = f;
      gain.gain.setValueAtTime(0.0001, t0 + i * 0.18);
      gain.gain.exponentialRampToValueAtTime(0.16, t0 + i * 0.18 + 0.02);
      gain.gain.exponentialRampToValueAtTime(0.0001, t0 + i * 0.18 + 0.16);
      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.start(t0 + i * 0.18);
      osc.stop(t0 + i * 0.18 + 0.17);
    });
  } catch (e) { /* 音频播放失败不影响提醒 */ }
}
function onFocusNewEvents(d) {
  const items = d.new_events || [];
  if (!items.length) return;
  if (items.length === 1) {
    const it = items[0];
    const ev = it.event || {};
    const key = `${it.symbol}|${it.date || ''}|${ev.time || ''}|${ev.type || ''}`;
    state.focusAlerts = (state.focusAlerts || []).filter((a) => a.key !== key);
    state.focusAlerts.unshift({ key, symbol: it.symbol, name: it.name, event: ev });
  } else {
    const key = `multi|${items.map((x) => `${x.symbol}-${(x.event || {}).time || ''}-${(x.event || {}).type || ''}`).join(',')}`;
    state.focusAlerts = (state.focusAlerts || []).filter((a) => a.key !== key);
    state.focusAlerts.unshift({ key, items });
  }
  state.focusUnseen = true;
  if (state.focusSettings && state.focusSettings.sound) {
    const first = (items[0].event || {}).type === 'B' ? 'B' : 'S';
    playFocusBeep(first);
  }
  if ((state.focusAlerts || []).length > 3) state.focusAlerts = state.focusAlerts.slice(0, 3);
  renderFocusAlertHost();
  updateNavFocusDot();
}
function focusAutoStatusText() {
  const iv = state.focusIv;
  const settings = state.focusSettings || {};
  if (!(settings.symbols || []).length) return { text: '', cls: '' };
  if (state.focusBusy) return { text: '正在刷新…', cls: 'wait' };
  if (!iv) return { text: '手动刷新（未开启自动刷新）', cls: '' };
  if (state.focusAutoError) {
    const left = state.focusNextAt ? Math.max(1, Math.ceil((state.focusNextAt - Date.now()) / 1000)) : 0;
    return { text: state.focusAutoError + (left ? `，${left} 秒后重试` : ''), cls: 'error' };
  }
  const sess = state.focusSession || {};
  if (!sess.allowed) return { text: '非交易时段，自动监控已暂停', cls: 'paused' };
  if (!state.focusNextAt) return { text: '等待安排下一次刷新…', cls: '' };
  const left = Math.max(0, Math.ceil((state.focusNextAt - Date.now()) / 1000));
  return { text: `约 ${left} 秒后自动刷新`, cls: '' };
}
function updateFocusAutoUI() {
  const el = document.getElementById('focusAutoStatus');
  if (el) {
    const st = focusAutoStatusText();
    el.textContent = st.text;
    el.className = 'intra-auto-status' + (st.cls ? ' ' + st.cls : '');
  }
  const sel = document.getElementById('focusIvSel');
  if (sel && Number(sel.value) !== Number(state.focusIv)) sel.value = String(state.focusIv);
  const btn = document.getElementById('btnFocusRefresh');
  if (btn) {
    const settings = state.focusSettings || {};
    btn.disabled = !!state.focusBusy || !(settings.symbols || []).length;
    const lbl = document.getElementById('focusRefreshLbl');
    if (lbl) lbl.textContent = state.focusBusy ? '刷新中…' : '立即刷新';
  }
}
function ensureFocusTicker() {
  if (state.focusTimer) return;
  state.focusTimer = setInterval(focusTick, 1000);
}
async function focusTick() {
  if (focusTabActive()) updateFocusAutoUI();
  if (!state.focusBootReady) return;
  const iv = state.focusIv;
  const settings = state.focusSettings || {};
  if (!iv || !(settings.symbols || []).length) return;
  if (state.focusBusy || state.focusAutoPending) return;
  const sess = state.focusSession || {};
  if (!sess.allowed) {
    const now = Date.now();
    if (state.focusSessionCheckAt && now < state.focusSessionCheckAt) return;
    state.focusSessionCheckAt = now + 30000;
    try {
      const d = await api('/api/focus');
      state.focusSession = d.session || state.focusSession;
      if (d.settings && state.focusSettings) state.focusSettings.webhook_configured = !!d.settings.webhook_configured;
      if ((state.focusSession || {}).allowed) {
        state.focusNextAt = Date.now() + 500;
        state.focusSessionCheckAt = 0;
      }
    } catch (e) { /* 网络异常下轮再试 */ }
    return;
  }
  state.focusSessionCheckAt = 0;
  if (!state.focusNextAt) { state.focusNextAt = Date.now() + iv * 1000; return; }
  if (Date.now() < state.focusNextAt) return;
  state.focusAutoPending = true;
  try { await runFocusRefresh(true); } finally { state.focusAutoPending = false; }
}
async function loadFocusBoot() {
  try {
    const d = await api('/api/focus');
    state.focusSettings = d.settings || state.focusSettings;
    state.focusSession = d.session || state.focusSession;
    state.focusBootReady = true;
    const settings = state.focusSettings || {};
    if ((settings.symbols || []).length && (state.focusSession || {}).allowed && state.focusIv && !state.focusNextAt) {
      state.focusNextAt = Date.now() + 800;
    }
    ensureFocusTicker();
    updateNavFocusDot();
    if (focusTabActive() && !state.focusBusy) renderFocus();
  } catch (e) {
    setTimeout(() => { if (!state.focusBootReady) loadFocusBoot(); }, 5000);
  }
}
async function runFocusRefresh(auto) {
  if (state.focusBusy) return;
  state.focusBusy = true;
  state.focusAutoError = '';
  if (focusTabActive()) {
    if (auto) updateFocusAutoUI();
    else renderFocus();
  }
  try {
    const d = await api('/api/focus/refresh', { method: 'POST', body: '{}' });
    if (d && d.settings) state.focusSettings = d.settings;
    if (d && d.session) state.focusSession = d.session;
    if (d && d.ok) {
      state.focus = d;
      state.focusError = '';
      const newKeys = new Set();
      (d.new_events || []).forEach((it) => {
        const ev = it.event || {};
        newKeys.add(`${it.symbol}|${it.date || ''}|${ev.time || ''}|${ev.type || ''}`);
      });
      state.focusNewKeys = newKeys;
      state.focusFeishuNote = (d.feishu && d.feishu.error) ? d.feishu.error : ((d.feishu && d.feishu.sent) ? `已推送飞书（${d.feishu.sent} 条）` : '');
      if (d.new_events && d.new_events.length) onFocusNewEvents(d);
      const sess = state.focusSession || {};
      state.focusNextAt = (state.focusIv && sess.allowed) ? Date.now() + state.focusIv * 1000 : 0;
      if ((state.focusKPeriod || 'min') !== 'min') {
        const kSym = focusSelected();
        if (kSym) {
          try {
            const k = await fetchKlineData(kSym, state.focusKPeriod, state.focusKAlgo);
            if (focusSelected() === kSym) {
              state.focusKline = k;
              state.focusKlineError = '';
              state.focusKlineLoading = false;
            }
          } catch (e) {
            state.focusKlineError = e.message || '分钟 K 线加载失败';
            state.focusKlineLoading = false;
          }
        }
      }
    } else {
      const msg = (d && (d.error || d.message)) || '刷新失败';
      state.focusError = msg;
      if (auto) state.focusAutoError = '自动刷新失败：' + msg;
      else toast(msg, 'warn');
      if (d && d.settings) state.focusSettings = d.settings;
      if (d && Array.isArray(d.stocks) && d.stocks.length) state.focus = d;
      else if (d && d.code === 'no_symbol') state.focus = null;
      state.focusNewKeys = new Set();
      state.focusNextAt = (state.focusIv && (state.focusSession || {}).allowed) ? Date.now() + state.focusIv * 1000 : 0;
    }
  } catch (e) {
    state.focusError = '刷新失败：' + e.message;
    if (auto) state.focusAutoError = '自动刷新失败：' + e.message;
    else toast(state.focusError, 'err');
    if (state.focusIv) state.focusNextAt = Date.now() + state.focusIv * 1000;
  } finally {
    state.focusBusy = false;
    if (focusTabActive()) {
      const activeEl = document.activeElement;
      const activeId = activeEl && activeEl.id;
      const selStart = activeId === 'focusSearch' ? activeEl.selectionStart : null;
      renderFocus();
      if (activeId === 'focusSearch') {
        const el = document.getElementById('focusSearch');
        if (el) {
          el.focus();
          if (selStart != null) { try { el.setSelectionRange(selStart, selStart); } catch (e) { /* ignore */ } }
        }
      }
    }
  }
}
async function setFocusStock(q) {
  const query = (q || '').trim();
  if (!query) { toast('请输入股票代码或名称', 'warn'); return false; }
  try {
    const res = await api('/api/focus/set', { method: 'POST', body: JSON.stringify({ q: query }) });
    state.focusSettings = res.settings;
    state.focusError = '';
    state.focusAutoError = '';
    state.focusSearchDraft = '';
    state.focusSuggestions = [];
    state.focusNewKeys = new Set();
    state.focusFeishuNote = '';
    state.focusUnseen = false;
    state.focusNextAt = 0;
    state.focusSessionCheckAt = 0;
    updateNavFocusDot();
    const sym = res.settings.selected || '';
    const item = (res.settings.symbols || []).find((x) => x.symbol === sym) || {};
    toast(`已加入重点监控：${item.name || ''} ${sym}`.trim(), 'ok');
    if (!focusTabActive()) await navigate('focus');
    else await runFocusRefresh(true);
    return true;
  } catch (e) {
    state.focusSuggestions = e.suggestions || [];
    state.focusError = '设置失败：' + e.message;
    if (focusTabActive()) renderFocus();
    else toast(state.focusError, 'err');
    return false;
  }
}
async function removeFocusStock(sym) {
  if (!sym) return;
  try {
    const res = await api('/api/focus/settings', { method: 'POST', body: JSON.stringify({ remove: sym }) });
    state.focusSettings = res.settings;
    state.focusError = '';
    state.focusAutoError = '';
    state.focusAlerts = (state.focusAlerts || []).filter((a) => a.symbol !== sym);
    renderFocusAlertHost();
    if (state.focus && Array.isArray(state.focus.stocks)) {
      state.focus = { ...state.focus, stocks: state.focus.stocks.filter((x) => x.symbol !== sym) };
    }
    state.focusNewKeys = new Set([...state.focusNewKeys].filter((k) => !k.startsWith(sym + '|')));
    toast(`已移除重点监控：${sym}`, 'ok');
    if (focusSymbols().length) {
      await runFocusRefresh(true);
    } else {
      state.focus = null;
      state.focusNextAt = 0;
      if (focusTabActive()) renderFocus();
      else if (state.page === 'bsmon') renderBsMon();
    }
  } catch (e) {
    toast('移除失败：' + e.message, 'err');
  }
}
function selectFocusStock(sym) {
  const list = focusSymbols();
  if (!list.some((x) => x.symbol === sym)) return;
  const cur = (state.focusSettings && state.focusSettings.selected) || '';
  if (cur === sym) {
    if (focusTabActive()) return;
    renderFocus();
  }
  state.focusSettings = { ...(state.focusSettings || {}), selected: sym };
  state.focusKline = null;
  state.focusKlineError = '';
  if (focusTabActive()) renderFocus();
  api('/api/focus/settings', { method: 'POST', body: JSON.stringify({ select: sym }) }).catch(() => {});
  if ((state.focusKPeriod || 'min') !== 'min' && focusTabActive()) loadFocusKline();
}
async function clearFocus() {
  try {
    const res = await api('/api/focus/settings', { method: 'POST', body: JSON.stringify({ clear: true }) });
    state.focusSettings = res.settings;
    state.focus = null;
    state.focusAlerts = [];
    state.focusNewKeys = new Set();
    state.focusError = '';
    state.focusFeishuNote = '';
    state.focusNextAt = 0;
    state.focusUnseen = false;
    state.focusSearchDraft = '';
    state.focusSuggestions = [];
    renderFocusAlertHost();
    updateNavFocusDot();
    if (focusTabActive()) renderFocus();
    toast('已清空全部重点监控', 'ok');
  } catch (e) { toast('取消失败：' + e.message, 'err'); }
}
async function saveFocusSetting(patch) {
  try {
    const res = await api('/api/focus/settings', { method: 'POST', body: JSON.stringify(patch) });
    if (res.settings) state.focusSettings = res.settings;
    if (patch.feishu === true && res.settings && !res.settings.webhook_configured) {
      toast('已开启飞书推送，但尚未配置 Webhook（设置 → 飞书推送）', 'warn');
    }
    if (focusTabActive()) renderFocus();
  } catch (e) {
    toast('保存设置失败：' + e.message, 'err');
    if (focusTabActive()) renderFocus();
  }
}
async function enterFocus() {
  stopBsMonAuto();
  state.focusUnseen = false;
  updateNavFocusDot();
  const view = $('#view');
  if (!state.focusBootReady) {
    if (!state.focusSettings) view.innerHTML = loadingHTML('加载重点监控…');
    try {
      const d = await api('/api/focus');
      state.focusSettings = d.settings || state.focusSettings;
      state.focusSession = d.session || state.focusSession;
      state.focusBootReady = true;
    } catch (e) {
      state.focusError = '加载重点监控失败：' + e.message;
    }
  }
  if (!focusTabActive()) return;
  ensureFocusTicker();
  renderFocus();
  if (focusSymbols().length && !state.focusBusy) {
    await runFocusRefresh(true);
  } else if (focusTabActive()) {
    updateFocusAutoUI();
  }
}
function focusQuickChips() {
  const list = (state.intraday && state.intraday.stocks) || [];
  const seen = {};
  const items = [];
  for (const s of list) {
    if (s.symbol && !seen[s.symbol]) { seen[s.symbol] = 1; items.push(s); }
    if (items.length >= 5) break;
  }
  if (!items.length) return '';
  return `<div class="chips stock-chips" id="focusQuickChips"><span class="sub">盘中预选快速设置：</span>${items.map((s) => `<button class="chip stock-chip" data-action="focus-suggestion" data-symbol="${esc(s.symbol)}">${esc(s.symbol)} ${esc(s.name || '')}</button>`).join('')}</div>`;
}
function focusWatchListHTML() {
  const list = focusSymbols();
  const settings = state.focusSettings || {};
  const selected = focusSelected();
  const entries = (state.focus && state.focus.stocks) || [];
  const bySym = {};
  entries.forEach((e) => { bySym[e.symbol] = e; });
  const cards = list.map((item) => {
    const sym = item.symbol;
    const ent = bySym[sym];
    const det = ent && ent.ok ? ent.detail : null;
    const q = (det && det.quote) || {};
    const name = (det && det.name) || item.name || '';
    const evs = (det && det.events) || [];
    const latest = evs.length ? evs[evs.length - 1] : null;
    const cls = signClass(q.change_rate);
    let evHTML;
    if (ent && !ent.ok) {
      evHTML = `<span class="focus-watch-err" title="${esc(ent.error || '')}">行情获取失败</span>`;
    } else if (latest) {
      evHTML = `<span class="bs-tag ${latest.type === 'B' ? 'bs-b' : 'bs-s'}">${latest.type}</span><span class="focus-watch-evt-t">${esc(latest.time)}</span><span class="focus-watch-evt-r">${esc((latest.reason || '').slice(0, 14))}</span>`;
    } else if (!ent) {
      evHTML = '<span class="focus-watch-pending">等待刷新…</span>';
    } else {
      evHTML = '<span class="focus-watch-none">今日暂无 B/S</span>';
    }
    const isNewEvt = !!(latest && state.focusNewKeys.has(focusEventKey(sym, det ? det.date : '', latest)));
    return `<div class="focus-watch-item ${sym === selected ? 'active' : ''}${isNewEvt ? ' has-new' : ''}" data-action="focus-select" data-symbol="${esc(sym)}" title="点击查看 ${esc(name)} ${esc(sym)} 的分时与 B/S">
        <div class="focus-watch-top">
          <span class="focus-watch-name">${esc(name || '—')}</span><span class="focus-watch-code">${esc(sym)}</span>
          <button class="focus-watch-remove" data-action="focus-remove" data-symbol="${esc(sym)}" title="移除 ${esc(sym)}" aria-label="移除 ${esc(sym)}">×</button>
        </div>
        <div class="focus-watch-mid">
          <span class="focus-watch-price ${cls}">${q.price != null ? Number(q.price).toFixed(2) : '—'}</span>
          <span class="focus-watch-chg ${cls}">${q.change_rate != null ? fmtPctNum(q.change_rate) : ''}</span>
        </div>
        <div class="focus-watch-evt">${isNewEvt ? '<span class="tag tag-new">新</span>' : ''}${evHTML}</div>
      </div>`;
  }).join('');
  return `<div class="card focus-watch-card">
      <div class="focus-watch-head">
        <div class="card-title">重点监控列表 <span class="sub">已监控 ${list.length} / ${settings.max_watch || 10} 只 · 点击卡片切换查看 · 全局同时监控</span></div>
        <button class="btn btn-secondary btn-sm" data-action="focus-clear" title="清空全部重点监控股票">清空全部</button>
      </div>
      <div class="focus-watch-grid">${cards}</div>
    </div>`;
}
function focusKlineMatch() {
  const k = state.focusKline;
  if (!k) return null;
  if (k.symbol !== focusSelected() || k.period !== state.focusKPeriod || k.algo !== state.focusKAlgo) return null;
  return k;
}
function focusKlineHint() {
  const k = focusKlineMatch();
  if (!k || state.focusKlineLoading || state.focusKlineError) return '';
  return `<div class="stock-k-legend"><span class="bs-tag bs-b">B</span><span class="sub">${Number(k.bs_b_count || 0)} 个</span><span class="bs-tag bs-s">S</span><span class="sub">${Number(k.bs_s_count || 0)} 个</span><span class="sub">· ${esc(k.legend || '')} · 更新于 ${esc(k.updated_at || '')}</span></div>`;
}
function drawFocusKlineBoard() {
  const svg = document.getElementById('focusMinuteSvg');
  if (!svg) return;
  svg.setAttribute('viewBox', '0 0 720 340');
  if (state.focusKlineLoading) {
    svg.innerHTML = '<text x="360" y="170" text-anchor="middle" fill="#94a3b8" font-size="13">加载分钟 K 线…</text>';
    return;
  }
  if (state.focusKlineError) {
    svg.innerHTML = `<text x="360" y="160" text-anchor="middle" fill="#94a3b8" font-size="13">分钟 K 线加载失败</text><text x="360" y="184" text-anchor="middle" fill="#94a3b8" font-size="11">${esc(String(state.focusKlineError).slice(0, 46))}</text>`;
    return;
  }
  const k = focusKlineMatch();
  if (!k) {
    svg.innerHTML = '<text x="360" y="170" text-anchor="middle" fill="#94a3b8" font-size="13">暂无分钟 K 线数据</text>';
    return;
  }
  drawKlineBars('focusMinuteSvg', k.bars || [], {
    empty: '暂无分钟 K 线数据',
    maxBars: STOCK_K_MAX_BARS,
    axisLabel: (b) => String(b.label || ''),
    tipTitle: (b) => String(b.label || ''),
    showMid: true,
  });
}
async function loadFocusKline() {
  if ((state.focusKPeriod || 'min') === 'min') return;
  const sym = focusSelected();
  if (!sym) return;
  const seq = ++state.focusKlineSeq;
  const per = state.focusKPeriod, algo = state.focusKAlgo;
  state.focusKlineLoading = true;
  state.focusKlineError = '';
  if (focusTabActive()) renderFocus();
  try {
    const d = await fetchKlineData(sym, per, algo);
    if (seq !== state.focusKlineSeq) return;
    if (focusSelected() !== sym || state.focusKPeriod !== per || state.focusKAlgo !== algo) return;
    state.focusKline = d;
    state.focusKlineLoading = false;
  } catch (e) {
    if (seq !== state.focusKlineSeq) return;
    state.focusKlineLoading = false;
    state.focusKlineError = e.message || '分钟 K 线加载失败';
  }
  if (focusTabActive()) renderFocus();
}
function renderFocus() {
  const view = $('#view');
  if (!view) return;
  const settings = state.focusSettings || {};
  const sess = state.focusSession || {};
  const symbols = focusSymbols();
  const selected = focusSelected();
  const busy = !!state.focusBusy;
  const top = `<div class="ops">
      <div class="ops-left">
        <div class="ops-title">个股重点监控 <span class="pill ${sess.allowed ? 'amber' : ''}">${esc(sess.phase || (sess.allowed ? '交易中' : '非交易时段'))}</span></div>
        <div class="ops-desc">同时盯住多只重点股票的实时分时与统一 B/S 点（最多 ${settings.max_watch || 10} 只）；任一只新触发买点 B / 卖点 S 时在任意页面顶部弹提醒条，按开关播放提示音或推送飞书。监控全局运行，切换页面不会停止。</div>
      </div>
      <div class="ops-actions">
        <div class="intra-auto">
          <span class="intra-auto-label">刷新频率</span>
          <select id="focusIvSel" class="intra-select" title="交易时段内全局按所选间隔刷新；可切换为手动刷新">
            ${FOCUS_IV_OPTIONS.map((o) => `<option value="${o.sec}" ${Number(state.focusIv) === o.sec ? 'selected' : ''}>${esc(o.label)}</option>`).join('')}
          </select>
          <span id="focusAutoStatus" class="intra-auto-status"></span>
        </div>
        <button class="btn btn-primary" id="btnFocusRefresh" data-action="focus-refresh" ${(busy || !symbols.length) ? 'disabled' : ''}>${ICONS.refresh}<span id="focusRefreshLbl">${busy ? '刷新中…' : '立即刷新'}</span></button>
      </div>
    </div>`;

  const searchCard = `<div class="card focus-search-card">
      <div class="focus-search-row">
        <div class="search-wrap focus-search-wrap">${ICONS.search}<input class="search" id="focusSearch" placeholder="输入代码或名称添加重点股票（最多 ${settings.max_watch || 10} 只）" value="${esc(state.focusSearchDraft || '')}" autocomplete="off" /></div>
        <button class="btn btn-primary btn-sm" data-action="focus-set">${symbols.length ? '添加 / 切换重点' : '添加重点股票'}</button>
        <span class="sub focus-current">${symbols.length ? `已监控 ${symbols.length} 只 · 当前查看：${esc(focusSelectedName(selected))} ${esc(selected)}` : '尚未添加重点监控股票'}</span>
      </div>
      ${(state.focusSuggestions && state.focusSuggestions.length) ? `<div class="chips stock-chips" id="focusSugChips"><span class="sub">匹配到多只，请选择：</span>${state.focusSuggestions.map((x) => `<button class="chip stock-chip" data-action="focus-suggestion" data-symbol="${esc(x.symbol)}">${esc(x.symbol)} ${esc(x.name)}</button>`).join('')}</div>` : ''}
      ${focusQuickChips()}
    </div>`;

  const banners = [];
  if (!sess.allowed && (symbols.length || state.focusError)) {
    banners.push(`<div class="intra-banner">${ICONS.info}<span>${esc(sess.message || '当前不在交易时段')}；自动监控已暂停，仍可手动刷新查看最近一个交易日的分时与 B/S 记录。</span></div>`);
  }
  if (state.focusError) banners.push(`<div class="intra-banner bsmon-err">${ICONS.info}<span>${esc(state.focusError)}</span></div>`);
  if (symbols.length && state.focusFeishuNote) banners.push(`<div class="intra-banner focus-feishu-note">${ICONS.info}<span>${esc(state.focusFeishuNote)}</span></div>`);

  let body = '';
  if (!symbols.length) {
    body = `<div class="card empty-state">
        <div class="empty-ico">${ICONS.focus}</div>
        <div class="big">还没有添加重点监控股票</div>
        <div style="margin-bottom:12px">在上方输入 6 位代码或名称，点「添加重点股票」；可以连续添加多只（最多 ${settings.max_watch || 10} 只），设置后从建立基线开始全局监控，任一只新触发 B/S 都会在任意页面顶部提醒。</div>
        <div class="hint" style="max-width:680px;margin:0 auto;line-height:1.8">也可以在「个股走势」「盘中预选」「B/S 监控」里点股票旁的「重点」快速加入；列表与提示音 / 飞书开关会被记住。<br>同一轮多只触发时提醒条合并为一条、提示音只响一次；每只股票独立建立基线，新增或移除某一只不会影响其他股票的监控。</div>
      </div>`;
  } else {
    const ent = focusStockEntry(selected);
    const detail = ent && ent.ok ? ent.detail : null;
    const stockErr = ent && !ent.ok ? (ent.error || '实时行情获取失败') : '';
    let detailHtml = '';
    if (stockErr) {
      detailHtml = `<div class="card empty-state"><div class="big">${esc(focusSelectedName(selected))} ${esc(selected)} 行情获取失败</div><div style="margin-bottom:12px">${esc(stockErr)}</div><div class="chips" style="justify-content:center"><button class="btn btn-primary btn-sm" data-action="focus-refresh">重试刷新</button><button class="btn btn-secondary btn-sm" data-action="focus-remove" data-symbol="${esc(selected)}">移除该股票</button></div></div>`;
    } else if (!detail && (busy || !state.focusError)) {
      detailHtml = `<div class="card loading-box"><div class="spinner dark"></div><div>加载重点监控行情…</div></div>`;
    } else if (!detail) {
      detailHtml = `<div class="card empty-state"><div class="big">暂无该股票的实时数据</div><div style="margin-bottom:12px">${esc(state.focusError || '点击「立即刷新」重试，或切换 / 添加其他股票。')}</div><div class="chips" style="justify-content:center"><button class="btn btn-primary btn-sm" data-action="focus-refresh">立即刷新</button></div></div>`;
    } else {
      detailHtml = focusDetailHTML(detail, settings);
    }
    body = `${focusWatchListHTML()}${detailHtml}`;
  }
  view.innerHTML = `<div class="inner">${bsmonTabBar()}${top}${searchCard}${banners.join('')}${body}</div>`;
  const detailNow = (() => {
    const ent = focusStockEntry(selected);
    return ent && ent.ok ? ent.detail : null;
  })();
  if (detailNow) {
    if ((state.focusKPeriod || 'min') === 'min') {
      const svgEl = document.getElementById('focusMinuteSvg');
      if (svgEl) svgEl.setAttribute('viewBox', '0 0 720 300');
      drawStockMinute(detailNow, 'focusMinuteSvg', 'focusMinuteRead');
    } else {
      drawFocusKlineBoard();
    }
  }
  updateFocusAutoUI();
}
function focusDetailHTML(d, settings) {
  const fkPeriod = state.focusKPeriod || 'min';
  const fkAlgo = state.focusKAlgo || 'tdx';
  const fkIsMin = fkPeriod !== 'min';
  const fkLabel = STOCK_K_MIN_LABELS[fkPeriod] || '';
  const fkTitle = fkIsMin ? `${fkLabel} K 线 · BOLL(20,2) 与 B/S 点` : '实时分时与 B/S 触发';
  const fkSub = fkIsMin
    ? `${fkAlgo === 'tdx' ? '通达信公式①（与副图买卖点一致）' : '统一四公式'} · 最近 ${STOCK_K_MAX_BARS} 根`
    : '蓝线分时价 / 黄线均价 / 虚线昨收 · 红 B 买点标在下方，绿 S 卖点标在上方';
  const q = d.quote || {};
  const cls = signClass(q.change_rate);
  const evs = d.events || [];
  const latest = evs.length ? evs[evs.length - 1] : null;
  const statusPill = latest
    ? `<span class="pill ${latest.type === 'B' ? 'red' : 'green'}" title="最近一次触发的统一 B/S 事件">最近事件 ${latest.type} · ${esc(latest.time)}</span>`
    : '<span class="pill">今日暂无 B/S 信号</span>';
  const avg = (d.minutes && d.minutes.length) ? d.minutes[d.minutes.length - 1].avg : 0;
  const metrics = [
    ['今开', Number(q.open).toFixed(2)],
    ['最高', Number(q.high).toFixed(2)],
    ['最低', Number(q.low).toFixed(2)],
    ['昨收', Number(q.prev_close).toFixed(2)],
    ['均价', avg ? Number(avg).toFixed(2) : '—'],
    ['成交量', fmtStockVol(q.volume)],
    ['成交额', fmtStockAmt(q.amount)],
  ].map((x) => `<div class="stock-metric"><span class="sub">${x[0]}</span><b>${x[1]}</b></div>`).join('');
  const newKeys = state.focusNewKeys || new Set();
  const tlItem = (e) => {
    const isNew = newKeys.has(focusEventKey(d.symbol, d.date, e));
    const isB = e.type === 'B';
    return `<div class="focus-tl-item ${isB ? 'focus-tl-b' : 'focus-tl-s'}${isNew ? ' is-new' : ''}">
        <span class="bs-tag ${isB ? 'bs-b' : 'bs-s'}">${e.type}</span>
        <div class="focus-tl-main">
          <div class="focus-tl-top"><span class="focus-tl-time">${esc(e.time)}</span><span class="focus-tl-price ${isB ? 'up' : 'down'}">${Number(e.price).toFixed(2)}</span>${isNew ? '<span class="tag tag-new">新</span>' : ''}</div>
          <div class="focus-tl-reason" title="${esc(e.reason || '')}">${esc(e.reason || (e.rules || []).join('；'))}</div>
        </div>
      </div>`;
  };
  const sortDescTl = (list) => list
    .map((e, i) => ({ e, i }))
    .sort((x, y) => String(y.e.time || '').localeCompare(String(x.e.time || '')) || y.i - x.i)
    .map((x) => x.e);
  const tlGroup = (kind, list) => {
    const isB = kind === 'B';
    return `<div class="focus-tl-group" id="focusTl${kind}">
        <div class="focus-tl-ghead"><span class="bsmon-area-badge ${kind.toLowerCase()}">${kind}</span><span class="focus-tl-gtitle">${isB ? '买点 B' : '卖点 S'}</span><span class="sub">${list.length} 次 · 最新在上</span></div>
        <div class="focus-tl-items">${list.length ? list.map(tlItem).join('') : `<div class="focus-tl-empty" style="padding:12px 8px">今日暂无${isB ? '买点 B' : '卖点 S'}触发</div>`}</div>
      </div>`;
  };
  const timeline = evs.length
    ? tlGroup('B', sortDescTl(evs.filter((e) => e.type === 'B'))) + tlGroup('S', sortDescTl(evs.filter((e) => e.type === 'S')))
    : '<div class="focus-tl-empty">今日暂无 B/S 触发<br><span>首次刷新先建立基线，之后新触发才记录并提醒</span></div>';
  const webhookNote = settings.feishu && !settings.webhook_configured
    ? '<div class="focus-set-warn">尚未配置飞书 Webhook，开启后也不会推送；可到「设置 → 飞书推送」配置。</div>' : '';
  const feishuDesc = settings.feishu
    ? (settings.webhook_configured ? '新触发时推送到已配置的飞书群（与选股推送同一机器人）' : '已开启，但尚未配置 Webhook（设置 → 飞书推送）')
    : '默认关闭；开启后新 B / S 触发推一条卡片到飞书';
  return `<div class="card stock-head-card">
      <div class="stock-head">
        <div class="stock-head-main">
          <div class="stock-title-line">
            <span class="stock-name">${esc(d.name || focusSelectedName(d.symbol) || '')}</span><span class="stock-code">${esc(d.symbol || '')}</span>
            <span class="tag tag-overlap focus-tag" title="当前正在重点监控">重点监控中</span>
            ${statusPill}
          </div>
          <div class="stock-price-line">
            <span class="stock-price ${cls}">${Number(q.price).toFixed(2)}</span>
            <span class="stock-chg ${cls}">${Number(q.change) >= 0 ? '+' : ''}${Number(q.change).toFixed(2)} ${Number(q.change_rate) >= 0 ? '+' : ''}${Number(q.change_rate).toFixed(2)}%</span>
            <span class="sub">更新于 ${esc(q.time || '')} · 拉取 ${esc(d.updated_at || '')} · 交易日 ${esc(d.date || '')}</span>
          </div>
          <div class="stock-events-line"><span class="sub">今日 B/S：</span>${evs.length ? evs.map((e) => `<span class="bs-tag ${e.type === 'B' ? 'bs-b' : 'bs-s'}" title="${esc(e.reason || '')}">${e.type} ${esc(e.time)} @${Number(e.price).toFixed(2)}</span>`).join('') : '<span class="stock-none">今日暂无 B/S 触发</span>'}</div>
        </div>
        <div class="stock-metrics">${metrics}</div>
      </div>
    </div>
    <div class="focus-row2">
      <div class="card stock-chart-card focus-chart-card">
        <div class="card-head" style="padding-bottom:4px">
          <div class="card-title">${fkTitle} <span class="sub">${fkSub}</span></div>
          <div class="stock-k-tools">
            <div class="chips" style="margin:0">${[{ key: 'min', label: '分时' }].concat(STOCK_K_PERIODS.filter((x) => x.key !== 'day')).map((x) => `<button class="chip ${fkPeriod === x.key ? 'active' : ''}" data-action="focus-kperiod" data-period="${x.key}">${esc(x.label)}</button>`).join('')}</div>
            ${fkIsMin ? `<div class="chips" style="margin:0"><button class="chip ${fkAlgo === 'tdx' ? 'active' : ''}" data-action="focus-kalgo" data-algo="tdx" title="与通达信「买卖点」副图一致：B = BOLLB 上穿 WIDTH；S = BOLLB 从 1 上方回落带内">通达信公式①</button><button class="chip ${fkAlgo === 'unified' ? 'active' : ''}" data-action="focus-kalgo" data-algo="unified" title="四套公式合并后的统一 B/S 规则">统一四公式</button></div>` : ''}
          </div>
        </div>
        <div class="card-body"><div class="chart-wrap"><svg id="focusMinuteSvg" class="stock-svg" viewBox="0 0 720 300" role="img" aria-label="重点监控走势与 B/S 触发点"></svg></div>${fkIsMin ? focusKlineHint() : ''}</div>
        <div class="card-body focus-chart-note"><span class="sub" id="focusMinuteRead">${fkIsMin ? '悬停 K 线查看该周期的开高低收、涨跌幅与 B/S 原因' : '移动鼠标查看某一分钟'}</span> <span class="sub">${fkIsMin ? '分钟 K 线按所选口径计算 B/S，仅作参考。' : '每分钟按四套通达信公式统一回算，触发后标记固定在对应价位并保留；同一方向在出现反向信号前不重复标记。悬停 B/S 标记可看时间、价位与命中原因。'}</span></div>
      </div>
      <div class="focus-side">
        <div class="card">
          <div class="card-head" style="padding-bottom:4px"><div class="card-title">今日 B/S 触发记录 <span class="sub">共 ${evs.length} 次 · 分买点 B / 卖点 S 两区 · 最新在上</span></div></div>
          <div class="card-body focus-tl">${timeline}</div>
        </div>
        <div class="card">
          <div class="card-head" style="padding-bottom:2px"><div class="card-title">提醒方式 <span class="sub">对全部 ${(settings.symbols || []).length} 只重点股生效</span></div></div>
          <div class="card-body">
            <div class="focus-set-row">
              <div><div class="focus-set-label">页面醒目提示</div><div class="focus-set-desc">新触发时任意页面顶部弹红 / 绿提醒条，侧栏「重点监控」显示红点</div></div>
              <span class="pill amber" style="white-space:nowrap">始终开启</span>
            </div>
            <div class="focus-set-row">
              <div><div class="focus-set-label">提示音</div><div class="focus-set-desc">新 B / S 触发时播放短提示音（B 高音、S 低音）</div></div>
              <label class="switch light" title="提示音开关"><input type="checkbox" id="focusSoundChk" ${settings.sound ? 'checked' : ''}><span class="track"></span></label>
            </div>
            <div class="focus-set-row">
              <div><div class="focus-set-label">飞书推送</div><div class="focus-set-desc">${esc(feishuDesc)}</div></div>
              <label class="switch light" title="飞书推送开关"><input type="checkbox" id="focusFeishuChk" ${settings.feishu ? 'checked' : ''}><span class="track"></span></label>
            </div>
            ${webhookNote}
            <div class="hint" style="margin-top:8px;line-height:1.7">自动监控同时对本列表全部股票运行（页面不在本模块也会继续监控）；非交易时段、手动档或未添加股票时暂停。同一轮多只触发时提醒条合并、提示音只响一次；飞书按每只股票的新触发分别推送。监控基线仅保存在内存中，不写库、不推选股记录。</div>
          </div>
        </div>
      </div>
    </div>
    <div class="hint" style="padding:2px 4px 0;line-height:1.8">${esc(d.notice || '')}</div>`;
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

// ── 我的策略（自定义条件策略） ──
const CUSTOM_MAX_CONDS = 20;

function customClone(v) { return JSON.parse(JSON.stringify(v)); }
function customMetaOf(type) { return (state.customCatalog || []).find((m) => m.type === type) || null; }
function customCondDefaults(meta) {
  const c = { type: meta.type, not: false };
  (meta.params || []).forEach((p) => { c[p.key] = p.default; });
  if (meta.kind === 'numeric') {
    c.op = meta.default_op || '>=';
    c.value = meta.default_value != null ? meta.default_value : 0;
  }
  return c;
}
function emptyCustomDraft() {
  const cat = state.customCatalog || [];
  const conditions = cat.length ? [customCondDefaults(cat[0])] : [];
  return { id: '', name: '', description: '', logic: 'AND', conditions, enabled: true };
}
function draftFromItem(item) {
  return {
    id: item.id,
    name: item.name || '',
    description: item.description || '',
    logic: item.logic === 'OR' ? 'OR' : 'AND',
    conditions: customClone(item.conditions || []),
    enabled: item.enabled !== false,
  };
}
function customFmtNum(v) {
  if (v === '' || v == null) return '?';
  const n = Number(v);
  if (!isFinite(n)) return '?';
  if (Number.isInteger(n)) return String(n);
  return String(Math.round(n * 10000) / 10000);
}
function customCondLabel(meta, c) {
  let s = meta.label || meta.type;
  (meta.params || []).forEach((p) => {
    const v = c[p.key] != null && c[p.key] !== '' ? c[p.key] : p.default;
    s = s.replace('{' + p.key + '}', String(v));
  });
  return s;
}
function customDescribeCond(c) {
  const meta = customMetaOf(c.type);
  if (!meta) return c.type || '未知条件';
  const label = customCondLabel(meta, c);
  let text = label;
  if (meta.kind === 'numeric') text = `${label} ${c.op || '>='} ${customFmtNum(c.value)}${meta.unit || ''}`;
  return c.not ? `非（${text}）` : text;
}
function customSummaryOf(d) {
  const joiner = d.logic === 'OR' ? ' 或 ' : ' 且 ';
  return (d.conditions || []).map(customDescribeCond).join(joiner) || '尚未添加条件';
}
function customTypeOptions(selected) {
  const groups = {};
  (state.customCatalog || []).forEach((m) => {
    const g = m.group || '其他';
    (groups[g] = groups[g] || []).push(m);
  });
  return Object.keys(groups).map((g) => `<optgroup label="${esc(g)}">${groups[g].map((m) => {
    const label = (m.label || m.type).replace(/\{(\w+)\}/g, (_, k) => {
      const p = (m.params || []).find((x) => x.key === k);
      return p ? String(p.default) : k;
    });
    return `<option value="${esc(m.type)}" ${m.type === selected ? 'selected' : ''}>${esc(label)}</option>`;
  }).join('')}</optgroup>`).join('');
}
function customCondRowHTML(c, i, total) {
  const meta = customMetaOf(c.type) || { params: [], kind: 'pattern' };
  const params = (meta.params || []).map((p) => `<label class="cs-param"><span>${esc(p.label)}</span><input type="number" class="cs-num cs-pnum" min="${p.min}" max="${p.max}" step="1" data-ci="${i}" data-ck="${esc(p.key)}" value="${esc(c[p.key] != null ? c[p.key] : p.default)}"></label>`).join('');
  let cmp = '';
  if (meta.kind === 'numeric') {
    const ops = [['>=', '≥'], ['>', '＞'], ['<=', '≤'], ['<', '＜'], ['==', '＝']];
    cmp = `<select class="cs-op" data-ci="${i}" data-cselect="op" title="比较符号">${ops.map(([v, t]) => `<option value="${esc(v)}" ${c.op === v ? 'selected' : ''}>${t}</option>`).join('')}</select>
      <input type="number" class="cs-num cs-val" step="any" data-ci="${i}" data-ck="value" value="${esc(c.value != null ? c.value : '')}" placeholder="阈值">
      <span class="cs-unit">${esc(meta.unit || '')}</span>`;
  }
  return `<div class="cs-cond ${c.not ? 'negated' : ''}" data-row="${i}">
      <span class="cs-cond-idx">${i + 1}</span>
      <div class="cs-cond-line">
        <select class="cs-type" data-ci="${i}" data-cselect="type" title="选择指标">${customTypeOptions(c.type)}</select>
        ${params}${cmp}
        <label class="cs-not" title="对这个条件取反"><input type="checkbox" data-ci="${i}" data-cnot="1" ${c.not ? 'checked' : ''}><span>取反</span></label>
      </div>
      <div class="cs-cond-tools">
        <button type="button" class="cs-ico-btn" title="上移" data-action="custom-move" data-ci="${i}" data-dir="-1" ${i === 0 ? 'disabled' : ''}>↑</button>
        <button type="button" class="cs-ico-btn" title="下移" data-action="custom-move" data-ci="${i}" data-dir="1" ${i === total - 1 ? 'disabled' : ''}>↓</button>
        <button type="button" class="cs-ico-btn danger" title="删除条件" data-action="custom-cond-del" data-ci="${i}">✕</button>
      </div>
    </div>`;
}
function customTestHTML() {
  const t = state.customTest;
  if (!t) return '';
  if (t.error) return `<div class="cs-test-card err"><b>试跑失败</b><span>${esc(t.error)}</span></div>`;
  const matches = t.matches || [];
  return `<div class="cs-test-card">
      <div class="cs-test-head">
        <b>试跑结果</b>
        <span class="pill ${t.count ? 'red' : ''}">命中 ${fmtInt(t.count)} 只</span>
        <span class="cs-test-meta">数据日 ${esc(t.latest_date || '—')} · 全市场 ${fmtInt(t.symbols_total || 0)} 只 · 耗时 ${Number(t.elapsed_sec || 0).toFixed(2)}s</span>
      </div>
      ${matches.length ? `<div class="cs-test-matches">${matches.map((m) => `<span class="cs-match"><code>${esc(m.symbol)}</code>${esc(m.name || '')}</span>`).join('')}</div>` : '<div class="cs-test-empty">没有股票满足当前条件，试着放宽阈值或调整组合方式。</div>'}
      ${t.count > matches.length ? `<div class="hint">仅展示前 ${matches.length} 只</div>` : ''}
    </div>`;
}
function renderCustom() {
  if (state.page !== 'custom') return;
  const view = $('#view');
  const draft = state.customDraft;
  if (!draft) { view.innerHTML = loadingHTML('加载我的策略…'); return; }
  const list = state.customList || [];
  const saved = !!draft.id;
  const listHtml = list.length ? list.map((item) => {
    const active = draft.id === item.id;
    const on = item.enabled !== false;
    return `<div class="cs-item ${active ? 'active' : ''}" data-action="custom-edit" data-id="${esc(item.id)}">
        <div class="cs-item-top">
          <span class="cs-item-name" title="${esc(item.name)}">${item.builtin ? '<span class="cs-badge">内置</span>' : ''}${esc(item.name)}</span>
          <label class="switch light cs-switch" title="${on ? '已启用：参与选股' : '已停用：不参与选股'}"><input type="checkbox" data-custom-enable="${esc(item.id)}" ${on ? 'checked' : ''}><span class="track"></span></label>
        </div>
        <div class="cs-item-sum">${esc(item.summary || '')}</div>
        <div class="cs-item-foot"><span class="pill ${on ? 'green' : ''}">${on ? '已启用' : '已停用'}</span><span class="cs-item-date">${esc((item.updated_at || '').slice(5, 16))}</span></div>
      </div>`;
  }).join('') : '<div class="cs-empty">还没有策略<br>点击「＋ 新建」开始组合条件</div>';
  const condsHtml = (draft.conditions || []).map((c, i) => customCondRowHTML(c, i, draft.conditions.length)).join('');
  const clean = saved && !state.customDirty;
  const dirtyPill = clean ? '<span class="pill green" id="csDirtyPill">已保存</span>' : '<span class="pill amber" id="csDirtyPill">未保存</span>';
  const importModal = state.customShowImport ? `<div class="cs-modal-mask">
      <div class="cs-modal card" role="dialog" aria-modal="true">
        <div class="cs-modal-head"><div class="card-title">导入策略</div><button class="btn btn-secondary btn-sm" data-action="custom-import-close">关闭</button></div>
        <div class="cs-modal-body">
          <div class="hint" style="margin-top:0">选择别人导出的 JSON 文件，或把 JSON 内容粘贴到下方。同名策略会自动改名，不会覆盖已有策略。</div>
          <div class="cs-import-file"><input type="file" id="csImportFile" accept=".json,application/json"><span class="cs-import-file-hint">支持批量导入（一次最多 200 个）</span></div>
          <textarea class="cs-import-text" id="csImportText" placeholder='{"app":"Sequoia-X","kind":"custom_strategies","strategies":[...]}' spellcheck="false">${esc(state.customImportText || '')}</textarea>
          ${state.customImportError ? `<div class="cs-import-err">${esc(state.customImportError)}</div>` : ''}
        </div>
        <div class="cs-modal-foot">
          <button class="btn btn-secondary" data-action="custom-import-close">取消</button>
          <button class="btn btn-primary" data-action="custom-import-submit">导入</button>
        </div>
      </div>
    </div>` : '';
  view.innerHTML = `<div class="inner cs-page">
    <div class="cs-layout">
      <aside class="cs-side">
        <div class="cs-side-head">
          <div class="cs-side-title">策略列表 <span class="sub">${list.length} 个</span></div>
          <button class="btn btn-primary btn-sm" data-action="custom-new">＋ 新建</button>
        </div>
        <div class="cs-side-actions">
          <button class="btn btn-secondary btn-sm" data-action="custom-import-open">导入策略</button>
          <button class="btn btn-secondary btn-sm" data-action="custom-export-all" ${list.length ? '' : 'disabled'}>导出全部</button>
        </div>
        <div class="cs-list">${listHtml}</div>
        <div class="cs-side-note">内置策略和自定义策略都可以直接编辑、启停、删除、导出和导入。修改内置策略后点「保存策略」即可生效；删除或改乱后可以 <button type="button" class="btn-link cs-restore-link" data-action="custom-restore-builtins">恢复内置默认</button>。启用的策略会一起参与「执行选股」，结果进入选股结果、历史记录和飞书推送。</div>
      </aside>
      <section class="cs-main">
        <div class="card cs-editor">
          <div class="cs-editor-head">
            <div>
              <div class="cs-editor-title">${saved ? '编辑策略' : '新建策略'} ${dirtyPill}</div>
              <div class="cs-editor-sub">自由组合条件，保存后随时调整；可以把策略导出成 JSON 分享给别人，也可以导入别人的策略。</div>
            </div>
            <div class="cs-head-actions">
              ${saved ? `<button class="btn btn-secondary btn-sm" data-action="custom-export-one">${ICONS.download}导出当前</button>` : ''}
              ${saved ? '<button class="btn btn-danger-ghost btn-sm" data-action="custom-delete">删除</button>' : ''}
            </div>
          </div>
          <div class="cs-editor-body">
            <div class="cs-row2">
              <div class="cs-field"><label>策略名称 <span>最多 24 个字</span></label><input class="input cs-input" id="csName" maxlength="24" placeholder="例如：放量突破20日线" value="${esc(draft.name || '')}" autocomplete="off"></div>
              <div class="cs-field"><label>备注说明 <span>选填，显示在选股原因和推送中</span></label><input class="input cs-input" id="csDesc" maxlength="200" placeholder="例如：放量突破，适合短线跟踪" value="${esc(draft.description || '')}" autocomplete="off"></div>
            </div>
            <div class="cs-logic-row">
              <span class="cs-label">条件组合方式</span>
              <div class="cs-seg">
                <button type="button" class="cs-seg-btn ${draft.logic !== 'OR' ? 'active' : ''}" data-action="custom-logic" data-logic="AND">全部满足 <b>且</b></button>
                <button type="button" class="cs-seg-btn ${draft.logic === 'OR' ? 'active' : ''}" data-action="custom-logic" data-logic="OR">任一满足 <b>或</b></button>
              </div>
              <span class="cs-logic-hint">${draft.logic === 'OR' ? '任一条件满足即入选' : '所有条件同时满足才入选'}</span>
            </div>
            <div class="cs-conds">${condsHtml || '<div class="cs-empty">还没有条件，请从下方添加</div>'}</div>
            <div class="cs-add-row">
              <select class="cs-add-select" id="csAddCond" ${draft.conditions.length >= CUSTOM_MAX_CONDS ? 'disabled' : ''}>
                <option value="">＋ 添加条件…</option>
                ${customTypeOptions('')}
              </select>
              <span class="cs-add-hint">当前 ${draft.conditions.length} 个条件，最多 ${CUSTOM_MAX_CONDS} 个</span>
            </div>
            <div class="cs-summary-box">
              <div class="cs-summary-label">策略摘要</div>
              <div class="cs-summary-text" id="csSummary">${esc(customSummaryOf(draft))}</div>
            </div>
            <div id="csTestSlot">${customTestHTML()}</div>
          </div>
          <div class="cs-editor-foot">
            <div class="cs-foot-left">
              <button class="btn btn-secondary" data-action="custom-test" ${state.customTestLoading ? 'disabled' : ''}>${state.customTestLoading ? '<span class="spinner dark"></span>试跑中…' : ICONS.play + '试跑匹配'}</button>
              <span class="cs-foot-hint">试跑不会保存策略，按最新行情数据计算命中股票</span>
            </div>
            <div class="cs-foot-right">
              ${saved ? '<button class="btn btn-secondary" data-action="custom-copy">另存为副本</button>' : ''}
              <button class="btn btn-primary" data-action="custom-save" ${state.customSaving ? 'disabled' : ''}>${state.customSaving ? '保存中…' : '保存策略'}</button>
            </div>
          </div>
        </div>
      </section>
    </div>
    ${importModal}
  </div>`;
}
function updateCustomSummary() {
  const el = document.getElementById('csSummary');
  if (el && state.customDraft) el.textContent = customSummaryOf(state.customDraft);
}
function updateCustomDirtyUI() {
  const pill = document.getElementById('csDirtyPill');
  if (!pill) return;
  const clean = !!(state.customDraft && state.customDraft.id && !state.customDirty);
  pill.textContent = clean ? '已保存' : '未保存';
  pill.className = 'pill ' + (clean ? 'green' : 'amber');
}
function customConfirmDiscard() {
  if (!state.customDirty) return true;
  return window.confirm('当前策略有未保存的修改，确定放弃这些修改吗？');
}
function loadCustomIntoDraft(id, skipConfirm) {
  if (!skipConfirm && !customConfirmDiscard()) return false;
  const item = (state.customList || []).find((x) => x.id === id);
  if (!item) return false;
  state.customDraft = draftFromItem(item);
  state.customTest = null;
  state.customDirty = false;
  return true;
}
async function refreshStrategiesMeta() {
  try {
    const st = await api('/api/strategies');
    if (st && Array.isArray(st.strategies)) state.strategies = st.strategies;
  } catch (e) { /* 保持旧数据 */ }
}
async function enterCustom() {
  const view = $('#view');
  const hasCache = !!(state.customCatalog.length && state.customDraft);
  if (hasCache) renderCustom();
  else view.innerHTML = loadingHTML('加载我的策略…');
  try {
    const [cd, st] = await Promise.all([api('/api/custom_strategies'), api('/api/strategies')]);
    state.customCatalog = cd.catalog || [];
    state.customList = cd.strategies || [];
    if (st && Array.isArray(st.strategies)) state.strategies = st.strategies;
  } catch (e) {
    if (!hasCache) view.innerHTML = errorHTML('加载我的策略失败：' + e.message);
    return;
  }
  if (!state.customDraft) {
    if (state.customList.length) loadCustomIntoDraft(state.customList[0].id, true);
    else state.customDraft = emptyCustomDraft();
  } else if (state.customDraft.id && !state.customDirty) {
    const fresh = state.customList.find((x) => x.id === state.customDraft.id);
    if (fresh) state.customDraft = draftFromItem(fresh);
    else if (state.customList.length) loadCustomIntoDraft(state.customList[0].id, true);
    else state.customDraft = emptyCustomDraft();
  }
  renderCustom();
}
function customPayload() {
  const d = state.customDraft;
  const out = {
    name: (d.name || '').trim(),
    description: (d.description || '').trim(),
    logic: d.logic,
    conditions: [],
    enabled: d.enabled !== false,
  };
  if (d.id) out.id = d.id;
  (d.conditions || []).forEach((c) => {
    const meta = customMetaOf(c.type) || {};
    const nc = { type: c.type, not: !!c.not };
    (meta.params || []).forEach((p) => { nc[p.key] = Number(c[p.key]); });
    if (meta.kind === 'numeric') { nc.op = c.op || '>='; nc.value = Number(c.value); }
    out.conditions.push(nc);
  });
  return out;
}
function validateCustomDraft() {
  const d = state.customDraft;
  if (!d) return '尚未创建策略';
  const name = (d.name || '').trim();
  if (!name) return '请填写策略名称';
  if (name.length > 24) return '策略名称不能超过 24 个字';
  if (!d.conditions || !d.conditions.length) return '至少需要添加一个条件';
  if (d.conditions.length > CUSTOM_MAX_CONDS) return `条件数量不能超过 ${CUSTOM_MAX_CONDS} 个`;
  for (let i = 0; i < d.conditions.length; i++) {
    const c = d.conditions[i];
    const meta = customMetaOf(c.type);
    if (!meta) return `第 ${i + 1} 个条件类型不支持`;
    for (const p of meta.params || []) {
      const raw = c[p.key];
      if (raw === '' || raw == null || !isFinite(Number(raw))) return `第 ${i + 1} 个条件的「${p.label}」必须填写数字`;
      const n = Number(raw);
      if (!Number.isInteger(n) || n < p.min || n > p.max) return `第 ${i + 1} 个条件的「${p.label}」需填写 ${p.min}~${p.max} 之间的整数`;
    }
    if ((c.type === 'ma_spread' || c.type === 'ma_golden_cross') && Number(c.short) >= Number(c.long)) return `第 ${i + 1} 个条件的短均线必须小于长均线`;
    if (meta.kind === 'numeric') {
      const raw = c.value;
      if (raw === '' || raw == null || !isFinite(Number(raw))) return `第 ${i + 1} 个条件的阈值必须填写数字`;
      if (Math.abs(Number(raw)) > 1e12) return `第 ${i + 1} 个条件的阈值超出范围`;
    }
  }
  return '';
}
async function runCustomTest() {
  if (state.customTestLoading) return;
  const err = validateCustomDraft();
  if (err) { toast(err, 'warn'); return; }
  state.customTestLoading = true;
  state.customTest = null;
  renderCustom();
  try {
    const res = await api('/api/custom_strategies/test', { method: 'POST', body: JSON.stringify({ strategy: customPayload() }) });
    state.customTest = res;
  } catch (e) {
    state.customTest = { error: e.message };
  }
  state.customTestLoading = false;
  if (state.page === 'custom') {
    renderCustom();
    const slot = document.getElementById('csTestSlot');
    if (slot && slot.scrollIntoView) slot.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
  }
}
async function saveCustomDraft() {
  if (state.customSaving) return;
  const err = validateCustomDraft();
  if (err) { toast(err, 'warn'); return; }
  state.customSaving = true;
  renderCustom();
  try {
    const res = await api('/api/custom_strategies/save', { method: 'POST', body: JSON.stringify({ strategy: customPayload() }) });
    state.customList = res.strategies || [];
    state.customDraft = draftFromItem(res.strategy || {});
    state.customDirty = false;
    state.customTest = null;
    await refreshStrategiesMeta();
    toast('策略已保存，启用后将参与选股', 'ok');
  } catch (e) {
    toast('保存失败：' + e.message, 'err');
  }
  state.customSaving = false;
  renderCustom();
}
async function deleteCustomDraft() {
  const d = state.customDraft;
  if (!d || !d.id) return;
  const cur = (state.customList || []).find((x) => x.id === d.id);
  const tip = cur && cur.builtin
    ? `确定删除内置策略「${d.name}」吗？删除后它不再参与选股，可通过「恢复内置默认」找回。`
    : `确定删除策略「${d.name}」吗？删除后不可恢复。`;
  if (!window.confirm(tip)) return;
  try {
    const res = await api('/api/custom_strategies/delete', { method: 'POST', body: JSON.stringify({ id: d.id }) });
    state.customList = res.strategies || [];
    state.customDirty = false;
    state.customTest = null;
    if (state.customList.length) loadCustomIntoDraft(state.customList[0].id, true);
    else state.customDraft = emptyCustomDraft();
    await refreshStrategiesMeta();
    toast('策略已删除', 'ok');
  } catch (e) {
    toast('删除失败：' + e.message, 'err');
  }
  renderCustom();
}
async function toggleCustomStrategy(id, enabled) {
  try {
    const res = await api('/api/custom_strategies/toggle', { method: 'POST', body: JSON.stringify({ id, enabled: !!enabled }) });
    state.customList = res.strategies || [];
    if (state.customDraft && state.customDraft.id === id) state.customDraft.enabled = !!enabled;
    await refreshStrategiesMeta();
    toast(enabled ? '已启用，将参与选股' : '已停用，不再参与选股', 'ok');
  } catch (e) {
    toast('设置失败：' + e.message, 'err');
  }
  renderCustom();
}
async function submitCustomImport() {
  const ta = document.getElementById('csImportText');
  const text = ((ta && ta.value) || '').trim();
  state.customImportText = text;
  if (!text) {
    state.customImportError = '请粘贴 JSON 内容或选择策略文件';
    renderCustom();
    return;
  }
  try {
    const res = await api('/api/custom_strategies/import', { method: 'POST', body: JSON.stringify({ data: text }) });
    state.customList = res.strategies || [];
    state.customShowImport = false;
    state.customImportText = '';
    state.customImportError = '';
    await refreshStrategiesMeta();
    if (res.added) {
      const newest = state.customList[state.customList.length - 1];
      if (newest) loadCustomIntoDraft(newest.id, true);
    }
    const errs = res.errors || [];
    if (errs.length) toast(`成功导入 ${res.added} 个策略，${errs.length} 个失败：${errs[0]}`, 'warn');
    else toast(`成功导入 ${res.added} 个策略`, 'ok');
  } catch (e) {
    state.customImportError = e.message;
  }
  renderCustom();
}
async function exportCustomStrategies(id) {
  try {
    const res = await api('/api/custom_strategies/export', { method: 'POST', body: JSON.stringify({ id: id || '' }) });
    const data = res.data || {};
    try {
      const text = JSON.stringify(data, null, 2);
      const blob = new Blob([text], { type: 'application/json;charset=utf-8' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      const now = new Date();
      const stamp = `${now.getFullYear()}${String(now.getMonth() + 1).padStart(2, '0')}${String(now.getDate()).padStart(2, '0')}_${String(now.getHours()).padStart(2, '0')}${String(now.getMinutes()).padStart(2, '0')}`;
      const one = id && data.strategies && data.strategies[0];
      a.href = url;
      a.download = one ? `自定义策略_${one.name}_${stamp}.json` : `自定义策略_全部_${stamp}.json`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      setTimeout(() => URL.revokeObjectURL(url), 3000);
    } catch (e) { /* 下载受限时仍提示保存路径 */ }
    toast(`已导出 ${res.count} 个策略，文件保存在：${res.path}`, 'ok');
  } catch (e) {
    toast('导出失败：' + e.message, 'err');
  }
}

// ── 历史记录页 ──
async function enterHistory() {
  const view = $('#view');
  if (state.historyLoaded) renderHistory();
  else view.innerHTML = loadingHTML('加载历史记录…');
  try {
    const d = await api('/api/runs?limit=200');
    state.runs = d.runs || [];
    state.historyLoaded = true;
    renderHistory();
  } catch (e) {
    if (!state.historyLoaded) view.innerHTML = errorHTML(e.message);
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
        <div id="aboutUpd">${aboutUpdateHTML()}</div>
        <div style="font-size:13px;font-weight:700;margin-bottom:10px">策略清单（${strategies.length} 个）</div>
        <div class="strategy-list">${stratHtml}</div>
        <div class="hint" style="margin-top:14px">「策略统计」为 7 个技术策略按原始条件回测的历史表现，不随「我的策略」中的编辑而改变；选股时按「我的策略」里当前启用的条件执行。统计与回测为历史数据复盘，不构成投资建议，历史规律不代表未来收益。</div>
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
    case 'intraday-run': {
      await triggerIntradayRun(false);
      break;
    }
    case 'open-stock': {
      const sym = (el.dataset.symbol || '').trim();
      if (!sym) break;
      if (!state.stockData || state.stockData.symbol !== sym) {
        state.stockData = null;
        state.stockError = '';
        state.stockSuggestions = [];
        state.stockNextAt = 0;
        state.stockKline = null;
        state.stockKlineError = '';
        state.stockKlineLoading = false;
      }
      state.stockSymbol = sym;
      await navigate('stock');
      break;
    }
    case 'stock-search': {
      const input = document.getElementById('stockSearch');
      const q = (input && input.value || '').trim();
      if (!q) { toast('请输入股票代码或名称', 'warn'); break; }
      state.stockSymbol = q;
      state.stockData = null;
      state.stockNextAt = 0;
      await enterStock();
      break;
    }
    case 'stock-refresh': {
      if (state.stockSymbol) await loadStockDetail(state.stockSymbol);
      break;
    }
    case 'stock-range': {
      const r = parseInt(el.dataset.range || '60', 10);
      state.stockKRange = r === 120 ? 120 : 60;
      renderStock();
      break;
    }
    case 'stock-kperiod': {
      const p = el.dataset.period || 'day';
      state.stockKPeriod = STOCK_K_PERIODS.some((x) => x.key === p) ? p : 'day';
      state.stockKlineError = '';
      if (state.stockKPeriod === 'day') {
        state.stockKline = null;
        renderStock();
      } else {
        state.stockKline = null;
        await loadStockKline();
      }
      break;
    }
    case 'stock-kalgo': {
      const a = el.dataset.algo === 'unified' ? 'unified' : 'tdx';
      if (state.stockKAlgo === a) break;
      state.stockKAlgo = a;
      state.stockKline = null;
      if ((state.stockKPeriod || 'day') !== 'day') await loadStockKline();
      else renderStock();
      break;
    }
    case 'bsmon-tab': {
      const tab = el.dataset.tab === 'focus' ? 'focus' : 'pool';
      if (state.page === 'bsmon' && state.bsmonTab === tab) break;
      state.bsmonTab = tab;
      if (tab === 'focus') {
        stopBsMonAuto();
        await enterFocus();
      } else {
        state.bsmonNextAt = 0;
        ensureBsMonTicker();
        await enterBsMon();
      }
      break;
    }
    case 'bsmon-refresh': {
      await runBsMonRefresh(false);
      break;
    }
    case 'bsmon-go-intraday': {
      await navigate('intraday');
      break;
    }
    case 'focus-refresh': {
      await runFocusRefresh(false);
      break;
    }
    case 'focus-kperiod': {
      const p = el.dataset.period || 'min';
      state.focusKPeriod = (p === 'min' || ['m5', 'm15', 'm30', 'm60'].includes(p)) ? p : 'min';
      state.focusKlineError = '';
      if (state.focusKPeriod === 'min') {
        state.focusKline = null;
        renderFocus();
      } else {
        state.focusKline = null;
        await loadFocusKline();
      }
      break;
    }
    case 'focus-kalgo': {
      const a = el.dataset.algo === 'unified' ? 'unified' : 'tdx';
      if (state.focusKAlgo === a) break;
      state.focusKAlgo = a;
      state.focusKline = null;
      if ((state.focusKPeriod || 'min') !== 'min') await loadFocusKline();
      else renderFocus();
      break;
    }
    case 'focus-set': {
      const input = document.getElementById('focusSearch');
      const q = (input && input.value || state.focusSearchDraft || '').trim();
      await setFocusStock(q);
      break;
    }
    case 'focus-suggestion': {
      const sym = el.dataset.symbol || '';
      if (sym) await setFocusStock(sym);
      break;
    }
    case 'focus-clear': {
      await clearFocus();
      break;
    }
    case 'focus-alert-close': {
      dismissFocusAlert(el.dataset.key || '');
      break;
    }
    case 'focus-alert-view': {
      await navigate('focus');
      break;
    }
    case 'set-focus': {
      const sym = (el.dataset.symbol || '').trim();
      if (!sym) break;
      await setFocusStock(sym);
      break;
    }
    case 'focus-select': {
      const sym = (el.dataset.symbol || '').trim();
      if (sym) selectFocusStock(sym);
      break;
    }
    case 'focus-remove': {
      const sym = (el.dataset.symbol || '').trim();
      if (sym) await removeFocusStock(sym);
      break;
    }
    case 'intraday-filter': {
      state.intradayFilter = el.dataset.key || 'all';
      renderIntraday();
      break;
    }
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
    case 'custom-new': {
      if (!customConfirmDiscard()) break;
      state.customDraft = emptyCustomDraft();
      state.customDirty = false;
      state.customTest = null;
      renderCustom();
      {
        const input = document.getElementById('csName');
        if (input) input.focus();
      }
      break;
    }
    case 'custom-restore-builtins': {
      if (!window.confirm('将把 9 个内置策略重置为默认条件（自定义策略会保留），确定继续吗？')) break;
      try {
        const res = await api('/api/custom_strategies/restore_builtins', { method: 'POST', body: '{}' });
        state.customList = res.strategies || [];
        state.customDirty = false;
        state.customTest = null;
        const firstBuiltin = state.customList.find((x) => x.builtin);
        if (firstBuiltin) loadCustomIntoDraft(firstBuiltin.id, true);
        else if (state.customList.length) loadCustomIntoDraft(state.customList[0].id, true);
        else state.customDraft = emptyCustomDraft();
        await refreshStrategiesMeta();
        toast(`已恢复 ${res.restored || 8} 个内置默认策略`, 'ok');
      } catch (e) {
        toast('恢复失败：' + e.message, 'err');
      }
      renderCustom();
      break;
    }
    case 'custom-edit': {
      const id = el.dataset.id || '';
      if (!id || (state.customDraft && state.customDraft.id === id)) break;
      if (!customConfirmDiscard()) break;
      if (loadCustomIntoDraft(id, true)) renderCustom();
      break;
    }
    case 'custom-logic': {
      if (!state.customDraft) break;
      const lg = el.dataset.logic === 'OR' ? 'OR' : 'AND';
      if (state.customDraft.logic === lg) break;
      state.customDraft.logic = lg;
      state.customDirty = true;
      state.customTest = null;
      renderCustom();
      break;
    }
    case 'custom-move': {
      if (!state.customDraft) break;
      const arr = state.customDraft.conditions || [];
      const i = parseInt(el.dataset.ci, 10);
      const j = i + parseInt(el.dataset.dir, 10);
      if (isNaN(i) || j < 0 || j >= arr.length) break;
      const tmp = arr[i]; arr[i] = arr[j]; arr[j] = tmp;
      state.customDirty = true;
      state.customTest = null;
      renderCustom();
      break;
    }
    case 'custom-cond-del': {
      if (!state.customDraft) break;
      const arr = state.customDraft.conditions || [];
      const i = parseInt(el.dataset.ci, 10);
      if (isNaN(i) || !arr[i]) break;
      if (arr.length <= 1) { toast('至少保留一个条件', 'warn'); break; }
      arr.splice(i, 1);
      state.customDirty = true;
      state.customTest = null;
      renderCustom();
      break;
    }
    case 'custom-test':
      await runCustomTest();
      break;
    case 'custom-save':
      await saveCustomDraft();
      break;
    case 'custom-copy': {
      if (!state.customDraft) break;
      const d = customClone(state.customDraft);
      d.id = '';
      let name = ((d.name || '自定义策略').trim() + ' 副本');
      if (name.length > 24) name = name.slice(0, 24);
      d.name = name;
      state.customDraft = d;
      state.customDirty = true;
      state.customTest = null;
      toast('已复制为副本，修改后保存即可', 'ok');
      renderCustom();
      break;
    }
    case 'custom-delete':
      await deleteCustomDraft();
      break;
    case 'custom-export-one':
      if (state.customDraft && state.customDraft.id) await exportCustomStrategies(state.customDraft.id);
      break;
    case 'custom-export-all':
      await exportCustomStrategies('');
      break;
    case 'custom-import-open':
      state.customShowImport = true;
      state.customImportText = '';
      state.customImportError = '';
      renderCustom();
      break;
    case 'custom-import-close':
      state.customShowImport = false;
      state.customImportError = '';
      renderCustom();
      break;
    case 'custom-import-submit':
      await submitCustomImport();
      break;
    case 'check-update': {
      if (state.updateChecking) break;
      state.updateChecking = true;
      syncAboutUpdate();
      const d = await checkForUpdate(true);
      state.updateChecking = false;
      syncAboutUpdate();
      if (d && d.has_update) {
        toast(`发现新版本 v${d.latest}`, 'ok');
        openUpdateModal();
      } else if (d && !d.error) {
        toast('当前已是最新版本', 'ok');
      } else {
        toast('检查更新失败：暂时无法访问 GitHub', 'warn');
      }
      break;
    }
    case 'update-open':
      openUpdateModal();
      break;
    case 'update-modal-close':
      closeUpdateModal();
      break;
    case 'update-dismiss': {
      const u = state.updateInfo;
      if (u && u.latest) rememberDismissedUpdate(u.latest);
      closeUpdateModal();
      renderUpdateUI();
      syncAboutUpdate();
      toast('已忽略此版本的更新提示', 'ok');
      break;
    }
    case 'update-download': {
      const u = state.updateInfo;
      if (!u || !u.url) break;
      try {
        await api('/api/open_url', { method: 'POST', body: JSON.stringify({ url: u.url }) });
        toast('已在浏览器打开下载页面', 'ok');
        closeUpdateModal();
      } catch (e) {
        toast('打开链接失败：' + e.message, 'err');
      }
      break;
    }
    default:
      break;
  }
}

// ── 事件绑定与初始化 ──
function bindEvents() {
  document.addEventListener('click', async (ev) => {
    if (ev.target.closest && ev.target.closest('.cs-switch')) return;
    if (ev.target.classList && ev.target.classList.contains('cs-modal-mask')) {
      if (ev.target.id === 'updateModal') { closeUpdateModal(); return; }
      if (state.page === 'custom' && state.customShowImport) {
        state.customShowImport = false;
        state.customImportError = '';
        renderCustom();
      }
      return;
    }
    const nav = ev.target.closest('.nav-item');
    if (nav) {
      if (nav.dataset.page === 'bsmon') state.bsmonTab = 'pool';
      await navigate(nav.dataset.page);
      return;
    }
    const el = ev.target.closest('[data-action]');
    if (el) {
      if (el.tagName === 'A') ev.preventDefault();
      await handleAction(el.dataset.action, el);
    }
  });

  document.addEventListener('change', async (ev) => {
    const t = ev.target;
    if (t && t.id === 'focusIvSel') {
      const sec = parseInt(t.value, 10) || 0;
      state.focusIv = [0, 10, 30, 60].includes(sec) ? sec : FOCUS_DEFAULT_IV;
      try { localStorage.setItem(FOCUS_IV_KEY, String(state.focusIv)); } catch (e) { /* ignore */ }
      state.focusAutoError = '';
      state.focusNextAt = 0;
      if (state.focusIv) {
        const sess = state.focusSession || {};
        if (sess.allowed) state.focusNextAt = Date.now() + state.focusIv * 1000;
        ensureFocusTicker();
        toast(`重点监控自动刷新：每 ${focusAutoLabel(state.focusIv)}`, 'ok');
      } else {
        toast('重点监控已切换为手动刷新', 'ok');
      }
      updateFocusAutoUI();
      return;
    }
    if (t && t.id === 'focusSoundChk') {
      await saveFocusSetting({ sound: !!t.checked });
      return;
    }
    if (t && t.id === 'focusFeishuChk') {
      await saveFocusSetting({ feishu: !!t.checked });
      return;
    }
    if (t && t.id === 'bsmonAutoSel') {
      const sec = parseInt(t.value, 10) || 0;
      state.bsmonAutoSec = [0, 10, 30, 60, 120].includes(sec) ? sec : BSMON_DEFAULT_SEC;
      try { localStorage.setItem(BSMON_AUTO_KEY, String(state.bsmonAutoSec)); } catch (e) { /* ignore */ }
      state.bsmonAutoError = '';
      state.bsmonNextAt = 0;
      const sess = state.bsmonSession || {};
      if (state.bsmonAutoSec) {
        if (sess.allowed) state.bsmonNextAt = Date.now() + state.bsmonAutoSec * 1000;
        ensureBsMonTicker();
        toast(`B/S 监控自动刷新：每 ${bsmonAutoLabel(state.bsmonAutoSec)}`, 'ok');
      } else {
        toast('B/S 监控已切换为手动刷新', 'ok');
      }
      updateBsMonAutoUI();
      return;
    }
    if (t && t.id === 'intradayAutoSel') {
      const sec = parseInt(t.value, 10) || 0;
      state.intradayAutoSec = [0, 30, 60, 120].includes(sec) ? sec : 60;
      try { localStorage.setItem(INTRADAY_AUTO_KEY, String(state.intradayAutoSec)); } catch (e) { /* ignore */ }
      state.intradayNextAt = 0;
      state.intradayAutoError = '';
      if (state.intradayAutoSec) {
        state.intradayLastStart = Date.now();
        scheduleNextIntraday();
        ensureIntradayTicker();
        toast(`已开启自动刷新：每 ${state.intradayAutoSec === 120 ? '2 分钟' : state.intradayAutoSec + ' 秒'}`, 'ok');
      } else {
        stopIntradayAuto();
        toast('已切换为手动刷新', 'ok');
      }
      updateIntradayAutoUI();
      return;
    }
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
    } else if (t && t.dataset && t.dataset.customEnable) {
      await toggleCustomStrategy(t.dataset.customEnable, !!t.checked);
    } else if (t && t.id === 'csAddCond') {
      const type = t.value || '';
      if (!type || !state.customDraft) return;
      if (state.customDraft.conditions.length >= CUSTOM_MAX_CONDS) {
        toast(`最多添加 ${CUSTOM_MAX_CONDS} 个条件`, 'warn');
        renderCustom();
        return;
      }
      const meta = customMetaOf(type);
      if (!meta) return;
      state.customDraft.conditions.push(customCondDefaults(meta));
      state.customDirty = true;
      state.customTest = null;
      renderCustom();
    } else if (t && t.dataset && t.dataset.cselect === 'type') {
      const i = parseInt(t.dataset.ci, 10);
      const meta = customMetaOf(t.value);
      const c = state.customDraft && state.customDraft.conditions[i];
      if (!meta || !c) return;
      state.customDraft.conditions[i] = customCondDefaults(meta);
      state.customDirty = true;
      state.customTest = null;
      renderCustom();
    } else if (t && t.dataset && t.dataset.cselect === 'op') {
      const i = parseInt(t.dataset.ci, 10);
      const c = state.customDraft && state.customDraft.conditions[i];
      if (!c) return;
      c.op = t.value;
      state.customDirty = true;
      state.customTest = null;
      updateCustomSummary();
      updateCustomDirtyUI();
    } else if (t && t.dataset && t.dataset.cnot) {
      const i = parseInt(t.dataset.ci, 10);
      const c = state.customDraft && state.customDraft.conditions[i];
      if (!c) return;
      c.not = !!t.checked;
      state.customDirty = true;
      state.customTest = null;
      const row = t.closest('.cs-cond');
      if (row) row.classList.toggle('negated', c.not);
      updateCustomSummary();
      updateCustomDirtyUI();
    } else if (t && t.id === 'csImportFile') {
      const f = t.files && t.files[0];
      if (!f) return;
      const reader = new FileReader();
      reader.onload = () => {
        state.customImportText = String(reader.result || '');
        const ta = document.getElementById('csImportText');
        if (ta) ta.value = state.customImportText;
        state.customImportError = '';
        const errEl = document.querySelector('.cs-import-err');
        if (errEl) errEl.remove();
      };
      reader.readAsText(f, 'utf-8');
    }
  });

  document.addEventListener('input', (ev) => {
    const t = ev.target;
    if (t && t.id === 'focusSearch') {
      state.focusSearchDraft = t.value || '';
    } else if (t && t.id === 'selSearch') {
      state.search = t.value || '';
      renderStockRows();
    } else if (t && t.id === 'intradaySearch') {
      state.intradaySearch = t.value || '';
      renderIntraday();
      const inp = document.getElementById('intradaySearch');
      if (inp) { inp.focus(); inp.setSelectionRange(inp.value.length, inp.value.length); }
    } else if (t && t.id === 'lhbSearch') {
      state.lhbQuery = t.value || '';
      applyLhbFilter();
    } else if (t && t.id === 'csName') {
      if (!state.customDraft) return;
      state.customDraft.name = t.value;
      state.customDirty = true;
      updateCustomDirtyUI();
    } else if (t && t.id === 'csDesc') {
      if (!state.customDraft) return;
      state.customDraft.description = t.value;
      state.customDirty = true;
      updateCustomDirtyUI();
    } else if (t && t.dataset && t.dataset.ci != null && t.dataset.ck) {
      const i = parseInt(t.dataset.ci, 10);
      const c = state.customDraft && state.customDraft.conditions[i];
      if (!c) return;
      c[t.dataset.ck] = t.value;
      state.customDirty = true;
      state.customTest = null;
      updateCustomSummary();
      updateCustomDirtyUI();
    } else if (t && t.id === 'csImportText') {
      state.customImportText = t.value;
      state.customImportError = '';
    }
  });

  document.addEventListener('keydown', async (ev) => {
    if (ev.key === 'Escape') {
      const um = document.getElementById('updateModal');
      if (um && !um.classList.contains('hidden')) { closeUpdateModal(); return; }
    }
    if (ev.key === 'Escape' && state.page === 'custom' && state.customShowImport) {
      state.customShowImport = false;
      state.customImportError = '';
      renderCustom();
      return;
    }
    if (ev.key === 'Enter' && ev.target && ev.target.id === 'webhookInput') {
      handleAction('save-webhook', ev.target);
    }
    if (ev.key === 'Enter' && ev.target && ev.target.id === 'focusSearch') {
      const q = (ev.target.value || '').trim();
      if (q) await setFocusStock(q);
      return;
    }
    if (ev.key === 'Enter' && ev.target && ev.target.id === 'stockSearch') {
      const q = (ev.target.value || '').trim();
      if (q) {
        state.stockSymbol = q;
        state.stockData = null;
        state.stockNextAt = 0;
        await enterStock();
      }
      return;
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
    ensureFocusTicker();
    document.addEventListener('pointerdown', () => { focusBeepUnlock(); }, { once: true });
    loadFocusBoot();
    await navigate('overview');
    // 空闲时预热龙虎榜、盘中状态与版本更新检查，避免首次点击菜单时等待网络
    setTimeout(() => {
      checkForUpdate(false);
      if (!state.lhb) {
        api('/api/lhb').then((d) => { if (d && !d.error) { state.lhb = d; state.lhbDate = d.date || ''; } }).catch(() => {});
      }
      api('/api/intraday').then((d) => {
        // 已进入盘中页时由页面自身拉取最新状态，忽略可能过期的预热响应，避免覆盖状态后界面不刷新
        if (state.page === 'intraday') return;
        state.intradaySession = d.session || state.intradaySession;
        if (d.last) adoptIntradayLast(d.last);
      }).catch(() => {});
    }, 300);
    // 长时间运行期间每 3 小时复查一次版本
    setInterval(() => { checkForUpdate(false); }, 3 * 3600 * 1000);
  } catch (e) {
    $('#view').innerHTML = errorHTML(e.message);
  }
}

document.addEventListener('DOMContentLoaded', init);
