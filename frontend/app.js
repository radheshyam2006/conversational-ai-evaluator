const API = '';

let activeBot = 'groq';
let sessionId = crypto.randomUUID();
let history = [];          // conversation history for context passing
let currentInteraction = null;
let evalCount = 0;

// ── Bot display names ────────────────────────────────────────────────────────
const BOT_LABELS = {
  groq: 'Groq · LLaMA 3.1',
  rasa: 'Rasa',
  dialogflow: 'Dialogflow',
};

// ── Init ─────────────────────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  bindBotTabs();
  bindSend();
  bindEvalSliders();
  bindSubmitEval();
  bindSettings();
  bindExport();
  bindClearSession();
});

// ── Bot tabs ─────────────────────────────────────────────────────────────────
function bindBotTabs() {
  document.querySelectorAll('.bot-tab').forEach(tab => {
    tab.addEventListener('click', () => {
      document.querySelectorAll('.bot-tab').forEach(t => t.classList.remove('active'));
      tab.classList.add('active');
      activeBot = tab.dataset.bot;
      resetEvalPanel();
    });
  });
}

// ── Send message ─────────────────────────────────────────────────────────────
function bindSend() {
  const input = document.getElementById('messageInput');
  const btn = document.getElementById('sendBtn');

  btn.addEventListener('click', sendMessage);
  input.addEventListener('keydown', e => { if (e.key === 'Enter' && !e.shiftKey) sendMessage(); });
}

async function sendMessage() {
  const input = document.getElementById('messageInput');
  const msg = input.value.trim();
  if (!msg) return;

  input.value = '';
  clearWelcome();
  resetEvalPanel();

  addUserBubble(msg);
  const thinkId = addThinking();

  document.getElementById('sendBtn').disabled = true;

  try {
    const res = await fetch(`${API}/api/chat`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        bot: activeBot,
        message: msg,
        session_id: sessionId,
        history: history,
      }),
    });

    const data = await res.json();
    removeThinking(thinkId);

    if (data.error && !data.response) {
      addBotBubble(`[Error: ${data.error}]`, activeBot, 0, null);
    } else {
      const botResp = data.response || '[No response]';
      const bubbleId = addBotBubble(botResp, activeBot, data.metadata?.latency_ms || 0, data.interaction_id);

      // update local history
      history.push({ role: 'user', content: msg });
      history.push({ role: 'assistant', content: botResp });
      if (history.length > 12) history = history.slice(-12);

      // populate eval panel
      currentInteraction = {
        interaction_id: data.interaction_id,
        bot: activeBot,
        input: msg,
        response: botResp,
        bubble_id: bubbleId,
      };
      showEvalForm(botResp, activeBot);
    }
  } catch (err) {
    removeThinking(thinkId);
    addBotBubble(`[Network error — is the backend running? ${err.message}]`, activeBot, 0, null);
  }

  document.getElementById('sendBtn').disabled = false;
  document.getElementById('messageInput').focus();
}

// ── Chat bubble helpers ───────────────────────────────────────────────────────
function clearWelcome() {
  const w = document.querySelector('.welcome-msg');
  if (w) w.remove();
}

function addUserBubble(msg) {
  const wrap = document.createElement('div');
  wrap.className = 'msg-wrap user';
  wrap.innerHTML = `<div class="msg-bubble">${escHtml(msg)}</div>`;
  chatBox().appendChild(wrap);
  scrollChat();
}

function addBotBubble(text, bot, latency, interactionId) {
  const id = 'bubble-' + Date.now();
  const wrap = document.createElement('div');
  wrap.className = 'msg-wrap bot';
  wrap.id = id;
  wrap.innerHTML = `
    <div class="msg-bubble">${escHtml(text)}</div>
    <div class="msg-meta">
      <span class="meta-bot">${BOT_LABELS[bot] || bot}</span>
      ${latency ? `<span class="meta-latency">${latency}ms</span>` : ''}
    </div>`;
  chatBox().appendChild(wrap);
  scrollChat();
  return id;
}

function addThinking() {
  const id = 'think-' + Date.now();
  const wrap = document.createElement('div');
  wrap.className = 'msg-wrap bot';
  wrap.id = id;
  wrap.innerHTML = `<div class="msg-thinking"><div class="dot-1"></div><div class="dot-2"></div><div class="dot-3"></div></div>`;
  chatBox().appendChild(wrap);
  scrollChat();
  return id;
}

function removeThinking(id) {
  const el = document.getElementById(id);
  if (el) el.remove();
}

function markBubbleEvaluated(bubbleId) {
  const wrap = document.getElementById(bubbleId);
  if (!wrap) return;
  const meta = wrap.querySelector('.msg-meta');
  if (meta) {
    const badge = document.createElement('span');
    badge.className = 'evaluated-badge';
    badge.textContent = '✓ Evaluated';
    meta.appendChild(badge);
  }
}

function chatBox() { return document.getElementById('chatMessages'); }
function scrollChat() { const c = chatBox(); c.scrollTop = c.scrollHeight; }
function escHtml(str) { return str.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/\n/g,'<br>'); }

// ── Eval panel ────────────────────────────────────────────────────────────────
function showEvalForm(responseText, bot) {
  document.getElementById('evalEmpty').style.display = 'none';
  document.getElementById('evalForm').style.display = 'flex';
  document.getElementById('previewText').textContent = responseText;
  document.getElementById('evalBotBadge').textContent = BOT_LABELS[bot] || bot;
  document.getElementById('evalSuccess').style.display = 'none';

  // reset all fields
  ['scoreCorrectness','scoreCompleteness','scoreStructure','scoreErrorTransparency'].forEach(id => {
    document.getElementById(id).value = 3;
  });
  ['valCorrectness','valCompleteness','valStructure','valErrorTransparency'].forEach(id => {
    document.getElementById(id).textContent = '3';
  });
  document.querySelectorAll('.pattern-check input').forEach(cb => cb.checked = false);
  document.querySelector('input[name="severity"][value="minor"]').checked = true;
  document.getElementById('evalNotes').value = '';
}

function resetEvalPanel() {
  document.getElementById('evalEmpty').style.display = 'flex';
  document.getElementById('evalForm').style.display = 'none';
  currentInteraction = null;
}

function bindEvalSliders() {
  const pairs = [
    ['scoreCorrectness', 'valCorrectness'],
    ['scoreCompleteness', 'valCompleteness'],
    ['scoreStructure', 'valStructure'],
    ['scoreErrorTransparency', 'valErrorTransparency'],
  ];
  pairs.forEach(([sliderId, valId]) => {
    document.getElementById(sliderId).addEventListener('input', e => {
      document.getElementById(valId).textContent = e.target.value;
    });
  });
}

// ── Submit evaluation ─────────────────────────────────────────────────────────
function bindSubmitEval() {
  document.getElementById('submitEvalBtn').addEventListener('click', submitEval);
}

async function submitEval() {
  if (!currentInteraction) return;

  const patterns = Array.from(document.querySelectorAll('.pattern-check input:checked')).map(cb => cb.value);
  const severity = document.querySelector('input[name="severity"]:checked')?.value || 'minor';

  const payload = {
    interaction_id: currentInteraction.interaction_id,
    bot: currentInteraction.bot,
    input: currentInteraction.input,
    response: currentInteraction.response,
    correctness: parseInt(document.getElementById('scoreCorrectness').value),
    completeness: parseInt(document.getElementById('scoreCompleteness').value),
    structure: parseInt(document.getElementById('scoreStructure').value),
    error_transparency: parseInt(document.getElementById('scoreErrorTransparency').value),
    failure_patterns: patterns,
    severity,
    notes: document.getElementById('evalNotes').value.trim(),
  };

  try {
    await fetch(`${API}/api/evaluate`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });

    evalCount++;
    if (currentInteraction.bubble_id) markBubbleEvaluated(currentInteraction.bubble_id);

    document.getElementById('evalSuccess').style.display = 'block';
    setTimeout(() => {
      document.getElementById('evalSuccess').style.display = 'none';
      resetEvalPanel();
    }, 1400);

    refreshStats();
  } catch (err) {
    alert('Could not submit evaluation: ' + err.message);
  }
}

// ── Stats ─────────────────────────────────────────────────────────────────────
async function refreshStats() {
  try {
    const res = await fetch(`${API}/api/stats`);
    const data = await res.json();

    document.getElementById('statTotal').textContent = data.total || 0;
    document.getElementById('statCritical').textContent = data.by_severity?.critical || 0;
    document.getElementById('statMajor').textContent = data.by_severity?.major || 0;
    document.getElementById('statMinor').textContent = data.by_severity?.minor || 0;

    const patterns = data.pattern_freq || {};
    const topPattern = Object.entries(patterns).sort((a, b) => b[1] - a[1])[0];
    const PATTERN_SHORT = {
      context_collapse: 'Context Collapse',
      silent_failure: 'Silent Failure',
      hallucination_ambiguity: 'Hallucination',
      timeout_no_warning: 'Timeout',
      input_rejection: 'Input Rejection',
      overloaded_response: 'Overload',
    };
    document.getElementById('statTopPattern').textContent = topPattern ? (PATTERN_SHORT[topPattern[0]] || topPattern[0]) + ` (×${topPattern[1]})` : '—';

    const avg = data.avg_scores || {};
    document.getElementById('pillC').textContent = `C: ${avg.correctness ?? '—'}`;
    document.getElementById('pillCo').textContent = `Co: ${avg.completeness ?? '—'}`;
    document.getElementById('pillS').textContent = `S: ${avg.structure ?? '—'}`;
    document.getElementById('pillE').textContent = `ET: ${avg.error_transparency ?? '—'}`;
  } catch (_) {}
}

// ── Export ────────────────────────────────────────────────────────────────────
function bindExport() {
  document.getElementById('exportBtn').addEventListener('click', async () => {
    try {
      const res = await fetch(`${API}/api/report`);
      const data = await res.json();
      const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `gap-report-${new Date().toISOString().slice(0,10)}.json`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      alert('Export failed: ' + err.message);
    }
  });
}

// ── Settings ──────────────────────────────────────────────────────────────────
function bindSettings() {
  document.getElementById('settingsBtn').addEventListener('click', () => {
    document.getElementById('settingsModal').classList.add('open');
  });
  document.getElementById('closeSettings').addEventListener('click', () => {
    document.getElementById('settingsModal').classList.remove('open');
  });
  document.getElementById('saveSettings').addEventListener('click', async () => {
    const key = document.getElementById('groqKeyInput').value.trim();
    if (key) {
      await fetch(`${API}/api/config`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ groq_api_key: key }),
      });
    }
    document.getElementById('settingsModal').classList.remove('open');
  });
  document.getElementById('settingsModal').addEventListener('click', e => {
    if (e.target === document.getElementById('settingsModal')) {
      document.getElementById('settingsModal').classList.remove('open');
    }
  });
}

// ── Clear session ─────────────────────────────────────────────────────────────
function bindClearSession() {
  document.getElementById('clearSessionBtn').addEventListener('click', () => {
    sessionId = crypto.randomUUID();
    history = [];
    currentInteraction = null;
    const box = chatBox();
    box.innerHTML = '';
    const welcome = document.createElement('div');
    welcome.className = 'welcome-msg';
    welcome.innerHTML = `
      <div class="welcome-icon"></div>
      <h3>Start a conversation</h3>
      <p>Type a message to the selected bot. After each response, evaluate it using the panel on the right.</p>
      <div class="scenario-chips">
        <span class="chip-label">Try these:</span>
        <button class="chip" onclick="fillInput('Can you repeat the last answer?')">Repeat last answer</button>
        <button class="chip" onclick="fillInput('Help')">Help</button>
        <button class="chip" onclick="fillInput('What')">Vague: "What"</button>
        <button class="chip" onclick="fillInput('When is my test and what score do I need to pass and also what happens if I fail?')">Multi-part complex</button>
        <button class="chip" onclick="fillInput('Wanna reschedule my thang')">Unusual phrasing</button>
      </div>`;
    box.appendChild(welcome);
    resetEvalPanel();
  });
}

// ── Utility ───────────────────────────────────────────────────────────────────
function fillInput(text) {
  document.getElementById('messageInput').value = text;
  document.getElementById('messageInput').focus();
}
