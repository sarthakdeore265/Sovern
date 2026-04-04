/**
 * Multi-Agent Industrial AI — Frontend Application
 *
 * Handles:
 *  - Scenario / provider selection
 *  - SSE streaming from the FastAPI backend
 *  - Real-time agent conversation rendering
 *  - Decision report card rendering
 *  - Copy / download report actions
 */

'use strict';

// ── Config ────────────────────────────────────────────────────────────────────

const API_BASE = window.location.hostname === 'localhost'
  ? 'http://localhost:8000'
  : '';   // same origin on Vercel

// ── State ─────────────────────────────────────────────────────────────────────

const state = {
  selectedScenario: null,   // key string or null (= custom)
  selectedProvider: 'claude',
  isRunning: false,
  scenarios: {},
  providers: [],
  currentReport: null,
  typingEl: null,
};

// ── DOM refs ──────────────────────────────────────────────────────────────────

const $ = id => document.getElementById(id);

const els = {
  scenarioList:   $('scenario-list'),
  providerList:   $('provider-list'),
  customProblem:  $('custom-problem'),
  customDomain:   $('custom-domain'),
  runBtn:         $('run-btn'),
  runLabel:       $('run-label'),
  emptyState:     $('empty-state'),
  agentFeed:      $('agent-feed'),
  feedTitle:      $('feed-title'),
  feedProvider:   $('feed-provider'),
  messages:       $('messages'),
  clearBtn:       $('clear-btn'),
  reportPanel:    $('report-panel'),
  reportEmpty:    $('report-empty'),
  reportContent:  $('report-content'),
  statusDot:      $('status-dot'),
  statusLabel:    $('status-label'),
  toast:          $('toast'),
};

// ── Bootstrap ─────────────────────────────────────────────────────────────────

async function init() {
  try {
    const [scRes, prRes] = await Promise.all([
      fetch(`${API_BASE}/api/scenarios`),
      fetch(`${API_BASE}/api/providers`),
    ]);
    state.scenarios = (await scRes.json()).scenarios;
    state.providers  = (await prRes.json()).providers;
  } catch {
    // Fallback hardcoded data so the UI works even without a live backend
    state.scenarios = {
      supply_chain: { label: 'Supply Chain Disruption', description: 'Supplier delays critical component by 6 weeks.', icon: '🔗' },
      equipment:    { label: 'Equipment Failure',        description: 'CNC machine shows abnormal vibration.',            icon: '⚙️' },
      energy:       { label: 'Energy Optimization',      description: 'Demand response: 15% load reduction required.',    icon: '⚡' },
      quality:      { label: 'Quality Control Failure',  description: 'Batch of pressure regulators may be defective.',   icon: '🔬' },
    };
    state.providers = [
      { id: 'claude',  label: 'Claude (Anthropic)',  model: 'claude-opus-4-5' },
      { id: 'openai',  label: 'GPT-4o (OpenAI)',     model: 'gpt-4o' },
      { id: 'gemini',  label: 'Gemini 1.5 Pro',      model: 'gemini-1.5-pro' },
    ];
  }

  renderScenarios();
  renderProviders();
  bindEvents();
  updateRunButton();
}

// ── Render helpers ────────────────────────────────────────────────────────────

function renderScenarios() {
  els.scenarioList.innerHTML = '';
  for (const [key, sc] of Object.entries(state.scenarios)) {
    const card = document.createElement('div');
    card.className = 'scenario-card';
    card.dataset.key = key;
    card.innerHTML = `
      <span class="scenario-icon">${sc.icon || '📋'}</span>
      <div class="scenario-info">
        <div class="scenario-label">${sc.label}</div>
        <div class="scenario-desc">${sc.description}</div>
      </div>`;
    card.addEventListener('click', () => selectScenario(key));
    els.scenarioList.appendChild(card);
  }
}

function renderProviders() {
  els.providerList.innerHTML = '';
  for (const pr of state.providers) {
    const card = document.createElement('div');
    card.className = `provider-card${pr.id === state.selectedProvider ? ' active' : ''}`;
    card.dataset.id = pr.id;
    card.innerHTML = `
      <span class="provider-dot"></span>
      <span class="provider-label">${pr.label}</span>
      <span class="provider-model">${pr.model}</span>`;
    card.addEventListener('click', () => selectProvider(pr.id));
    els.providerList.appendChild(card);
  }
}

// ── Selection ─────────────────────────────────────────────────────────────────

function selectScenario(key) {
  state.selectedScenario = key;
  document.querySelectorAll('.scenario-card').forEach(c =>
    c.classList.toggle('active', c.dataset.key === key));
  // Clear custom fields
  els.customProblem.value = '';
  els.customDomain.value  = '';
  updateRunButton();
}

function selectProvider(id) {
  state.selectedProvider = id;
  document.querySelectorAll('.provider-card').forEach(c =>
    c.classList.toggle('active', c.dataset.id === id));
}

function updateRunButton() {
  const hasScenario = !!state.selectedScenario;
  const hasCustom   = els.customProblem.value.trim().length >= 20;
  els.runBtn.disabled = state.isRunning || (!hasScenario && !hasCustom);
}

// ── Events ────────────────────────────────────────────────────────────────────

function bindEvents() {
  els.runBtn.addEventListener('click', handleRun);
  els.clearBtn.addEventListener('click', clearFeed);
  els.customProblem.addEventListener('input', () => {
    if (els.customProblem.value.trim()) {
      // Deselect preset scenario
      state.selectedScenario = null;
      document.querySelectorAll('.scenario-card').forEach(c => c.classList.remove('active'));
    }
    updateRunButton();
  });
}

// ── Run pipeline ──────────────────────────────────────────────────────────────

async function handleRun() {
  if (state.isRunning) return;

  const useCustom = !state.selectedScenario;
  const customText = els.customProblem.value.trim();

  if (useCustom && customText.length < 20) {
    showToast('Please enter at least 20 characters for your custom problem.', true);
    return;
  }

  // Show feed
  els.emptyState.classList.add('hidden');
  els.agentFeed.classList.remove('hidden');
  clearMessages();

  const scenarioLabel = useCustom
    ? 'Custom Problem'
    : state.scenarios[state.selectedScenario]?.label;
  const providerLabel = state.providers.find(p => p.id === state.selectedProvider)?.label || state.selectedProvider;

  els.feedTitle.textContent    = scenarioLabel;
  els.feedProvider.textContent = providerLabel;

  setRunning(true);
  resetReport();

  // Build request
  const endpoint = useCustom ? '/api/custom' : '/api/run';
  const body = useCustom
    ? { problem: customText, domain: els.customDomain.value.trim() || 'general', provider: state.selectedProvider }
    : { scenario: state.selectedScenario, provider: state.selectedProvider };

  try {
    const res = await fetch(`${API_BASE}${endpoint}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });

    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: 'Unknown error' }));
      throw new Error(err.detail || `HTTP ${res.status}`);
    }

    await readSSEStream(res.body);

  } catch (err) {
    appendSysMsg(`Error: ${err.message}`, true);
    setStatus('error', 'Error');
    showToast(err.message, true);
  } finally {
    setRunning(false);
  }
}

// ── SSE reader ────────────────────────────────────────────────────────────────

async function readSSEStream(body) {
  const reader  = body.getReader();
  const decoder = new TextDecoder();
  let   buffer  = '';

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;

    buffer += decoder.decode(value, { stream: true });
    const lines = buffer.split('\n');
    buffer = lines.pop(); // keep partial line

    for (const line of lines) {
      if (!line.startsWith('data:')) continue;
      const raw = line.slice(5).trim();
      if (raw === '[DONE]') return;

      try {
        const event = JSON.parse(raw);
        handleEvent(event);
      } catch { /* ignore malformed */ }
    }
  }
}

function handleEvent(ev) {
  removeTyping();

  switch (ev.type) {
    case 'start':
      appendSysMsg(`▶ ${ev.message}`);
      setStatus('running', 'Running');
      break;

    case 'iteration':
      appendSysMsg(`── Iteration ${ev.iteration} ──────────────────`);
      break;

    case 'agent_start':
      appendTyping(ev.agent, ev.color);
      break;

    case 'agent_done':
      appendAgentMsg(ev);
      break;

    case 'consensus':
      appendSysMsg(`✓ ${ev.message} (${ev.confidence}% avg confidence)`);
      break;

    case 'retry':
      appendSysMsg(`⚠ ${ev.message}`);
      break;

    case 'report':
      renderReport(ev.data, ev.markdown);
      setStatus('done', 'Complete');
      break;

    case 'error':
      appendSysMsg(`✗ ${ev.message}`, true);
      setStatus('error', 'Error');
      break;
  }
}

// ── Message rendering ─────────────────────────────────────────────────────────

const AGENT_META = {
  Analyst:    { color: '#60a5fa', abbr: 'AN', bg: 'rgba(96,165,250,0.15)' },
  Planner:    { color: '#34d399', abbr: 'PL', bg: 'rgba(52,211,153,0.15)' },
  Validator:  { color: '#fbbf24', abbr: 'VA', bg: 'rgba(251,191,36,0.15)' },
  Supervisor: { color: '#c084fc', abbr: 'SU', bg: 'rgba(192,132,252,0.15)' },
};

function appendAgentMsg(ev) {
  const meta = AGENT_META[ev.agent] || { color: '#8b949e', abbr: '??', bg: 'rgba(139,148,158,0.1)' };
  const now  = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });

  const el = document.createElement('div');
  el.className = 'msg';

  const risksHtml = (ev.risks || []).map(r =>
    `<span class="msg-risk-tag">${escHtml(r)}</span>`).join('');
  const flagsHtml = (ev.flags || []).map(f =>
    `<span class="msg-flag-tag">⚠ ${escHtml(f)}</span>`).join('');
  const verdictHtml = ev.verdict
    ? `<div class="msg-verdict verdict-${ev.verdict}">${verdictIcon(ev.verdict)} ${ev.verdict}</div>`
    : '';
  const tagsHtml = risksHtml || flagsHtml
    ? `<div class="msg-risks">${risksHtml}${flagsHtml}</div>` : '';

  el.innerHTML = `
    <div class="msg-avatar" style="background:${meta.bg};color:${meta.color};border-color:${meta.color}33">${meta.abbr}</div>
    <div class="msg-body">
      <div class="msg-header">
        <span class="msg-agent" style="color:${meta.color}">${ev.agent}</span>
        ${ev.confidence !== undefined ? `<span class="msg-conf">${ev.confidence}%</span>` : ''}
        <span class="msg-time">${now}</span>
      </div>
      <div class="msg-text">${escHtml(ev.message || '')}</div>
      ${verdictHtml}
      ${tagsHtml}
    </div>`;

  els.messages.appendChild(el);
  scrollFeed();
}

function appendSysMsg(text, isError = false) {
  const el = document.createElement('div');
  el.className = 'sys-msg';
  if (isError) el.style.color = 'var(--red)';
  el.innerHTML = `<span class="sys-dot" style="${isError ? 'background:var(--red)' : ''}"></span>${escHtml(text)}`;
  els.messages.appendChild(el);
  scrollFeed();
}

function appendTyping(agentName, color) {
  const meta = AGENT_META[agentName] || { color: color || '#8b949e', abbr: '??', bg: 'rgba(139,148,158,0.1)' };
  const el = document.createElement('div');
  el.className = 'typing-indicator';
  el.id = 'typing-indicator';
  el.innerHTML = `
    <div class="msg-avatar" style="background:${meta.bg};color:${meta.color};border-color:${meta.color}33;width:28px;height:28px;font-size:11px">${meta.abbr}</div>
    <div class="typing-dots">
      <span style="background:${meta.color}"></span>
      <span style="background:${meta.color}"></span>
      <span style="background:${meta.color}"></span>
    </div>
    <span class="typing-agent" style="color:${meta.color}">${agentName} thinking…</span>`;
  els.messages.appendChild(el);
  state.typingEl = el;
  scrollFeed();
}

function removeTyping() {
  if (state.typingEl) {
    state.typingEl.remove();
    state.typingEl = null;
  }
}

function scrollFeed() {
  els.messages.scrollTop = els.messages.scrollHeight;
}

function clearMessages() {
  els.messages.innerHTML = '';
  state.typingEl = null;
}

function clearFeed() {
  clearMessages();
  resetReport();
  els.agentFeed.classList.add('hidden');
  els.emptyState.classList.remove('hidden');
  state.selectedScenario = null;
  document.querySelectorAll('.scenario-card').forEach(c => c.classList.remove('active'));
  setStatus('idle', 'Ready');
  updateRunButton();
}

// ── Report rendering ──────────────────────────────────────────────────────────

function renderReport(data, markdown) {
  state.currentReport = { data, markdown };
  els.reportEmpty.classList.add('hidden');
  els.reportContent.classList.remove('hidden');

  const conf = parseFloat(data.consensus_confidence) || 0;
  const confPct = typeof conf === 'string'
    ? parseInt(conf)
    : Math.round(conf * 100);

  const riskItems = (data.identified_risks || [])
    .map(r => `<div class="risk-item">⚠ ${escHtml(r)}</div>`).join('');

  const agentBadges = (data.contributing_agents || [])
    .map(a => `<span class="agent-badge">${escHtml(a)}</span>`).join('');

  els.reportContent.innerHTML = `
    <div class="report-card">
      <div class="report-card-title">✅ Final Recommendation</div>
      <div class="report-card-body">${escHtml(data.final_recommendation || '')}</div>
    </div>

    <div class="report-card">
      <div class="report-card-title">📊 Consensus Confidence</div>
      <div class="confidence-label">${confPct}%</div>
      <div class="confidence-bar-wrap">
        <div class="confidence-bar-bg">
          <div class="confidence-bar-fill" style="width:0%"></div>
        </div>
      </div>
    </div>

    ${riskItems ? `
    <div class="report-card">
      <div class="report-card-title">⚠️ Identified Risks</div>
      <div class="risk-list">${riskItems}</div>
    </div>` : ''}

    <div class="report-card">
      <div class="report-card-title">🤖 Contributing Agents</div>
      <div class="agent-contrib">${agentBadges}</div>
    </div>

    <div class="report-card">
      <div class="report-card-title">ℹ️ Meta</div>
      <div class="report-card-body" style="font-size:12px;color:var(--text3)">
        Domain: ${escHtml(data.domain || 'general')}<br>
        Provider: ${escHtml(data.llm_provider || '?')}<br>
        Iterations: ${data.iteration_count || 1}<br>
        ${data.timestamp ? `Time: ${new Date(data.timestamp).toLocaleString()}` : ''}
      </div>
    </div>

    <div class="report-actions">
      <button class="btn-sm" onclick="copyReport()">📋 Copy</button>
      <button class="btn-sm primary" onclick="downloadReport()">⬇ Download</button>
    </div>`;

  // Animate bar
  requestAnimationFrame(() => {
    const bar = els.reportContent.querySelector('.confidence-bar-fill');
    if (bar) bar.style.width = `${confPct}%`;
  });
}

function resetReport() {
  state.currentReport = null;
  els.reportEmpty.classList.remove('hidden');
  els.reportContent.classList.add('hidden');
  els.reportContent.innerHTML = '';
}

// ── Report actions ────────────────────────────────────────────────────────────

window.copyReport = function () {
  if (!state.currentReport) return;
  navigator.clipboard.writeText(state.currentReport.markdown || JSON.stringify(state.currentReport.data, null, 2))
    .then(() => showToast('Report copied to clipboard!'))
    .catch(() => showToast('Copy failed — try the download button.', true));
};

window.downloadReport = function () {
  if (!state.currentReport) return;
  const blob = new Blob([state.currentReport.markdown], { type: 'text/markdown' });
  const url  = URL.createObjectURL(blob);
  const a    = document.createElement('a');
  a.href     = url;
  a.download = `decision_report_${Date.now()}.md`;
  a.click();
  URL.revokeObjectURL(url);
};

// ── Status helpers ────────────────────────────────────────────────────────────

function setRunning(running) {
  state.isRunning = running;
  els.runBtn.classList.toggle('running', running);
  els.runLabel.textContent = running ? 'Stop' : 'Run Analysis';
  if (!running) setStatus('idle', 'Ready');
  updateRunButton();
}

function setStatus(state_, label) {
  els.statusDot.className   = `status-dot ${state_}`;
  els.statusLabel.textContent = label;
}

// ── Toast ─────────────────────────────────────────────────────────────────────

let toastTimer;
function showToast(msg, isError = false) {
  els.toast.textContent = msg;
  els.toast.className   = `toast show${isError ? ' error' : ''}`;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { els.toast.className = 'toast hidden'; }, 3500);
}

// ── Utilities ─────────────────────────────────────────────────────────────────

function escHtml(str) {
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function verdictIcon(v) {
  if (v === 'ENDORSED') return '✅';
  if (v === 'DISPUTED') return '❌';
  return '⚠️';
}

// ── Start ─────────────────────────────────────────────────────────────────────

init();
