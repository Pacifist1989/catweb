/* Catweb — front-end state machine.
 *
 * Screens: welcome → category → starters → transcript
 * The transcript screen handles streaming, suggestions, errors, and the
 * (deliberately quiet) typing escape hatch.
 */

const state = {
  catalog: null,
  conversationId: null,
  screen: "loading",        // loading | welcome | category | starters | transcript
  selectedWelcome: null,    // e.g. "website"
  selectedCategory: null,   // e.g. "portfolio"
  messages: [],             // [{role, text}]
  streaming: false,
  suggestions: [],
  suggestionsLoading: false,
  error: null,              // {reason, recoverable}
  metrics: { selections: 0, typed: 0 },
};

const root = document.getElementById("root");

// ---------------------------------------------------------------------------
// Boot
// ---------------------------------------------------------------------------

(async function init() {
  try {
    const [catalog, convo] = await Promise.all([
      fetch("/api/catalog").then((r) => r.json()),
      fetch("/api/conversations", { method: "POST" }).then((r) => r.json()),
    ]);
    state.catalog = catalog;
    state.conversationId = convo.conversation_id;
    state.screen = "welcome";
  } catch (e) {
    state.error = { reason: "Couldn't load the catalog. Refresh and try again.", recoverable: false };
  }
  render();
})();

// ---------------------------------------------------------------------------
// Metrics — log every interaction so we can measure the North Star.
// ---------------------------------------------------------------------------

function logInteraction(kind, chars = 0) {
  if (kind === "selection") state.metrics.selections += 1;
  else if (kind === "typed") state.metrics.typed += 1;
  updateMetricBar();
  fetch("/api/metrics", {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ conversation_id: state.conversationId, kind, chars }),
  }).catch(() => { /* metrics are fire-and-forget */ });
}

function updateMetricBar() {
  const total = state.metrics.selections + state.metrics.typed;
  const pct = total === 0 ? 100 : Math.round((state.metrics.selections / total) * 100);
  document.getElementById("metric-pct").textContent = `${pct}%`;
  document.getElementById("metric-sel").textContent = state.metrics.selections;
  document.getElementById("metric-typed").textContent = state.metrics.typed;
}

// ---------------------------------------------------------------------------
// Rendering
// ---------------------------------------------------------------------------

function render() {
  if (state.screen === "loading") {
    root.innerHTML = `<p class="screen-subtitle"><span class="loader"></span>Loading…</p>`;
    return;
  }
  if (state.error && state.screen !== "transcript") {
    root.innerHTML = `<div class="error-card"><h3>Something went wrong</h3><p>${escapeHtml(state.error.reason)}</p></div>`;
    return;
  }
  switch (state.screen) {
    case "welcome": return renderWelcome();
    case "category": return renderCategory();
    case "starters": return renderStarters();
    case "transcript": return renderTranscript();
  }
}

function renderWelcome() {
  const cards = state.catalog.welcome.map((opt) => `
    <button class="card" data-welcome="${opt.id}">
      <div class="card-emoji">${opt.emoji}</div>
      <div class="card-title">${escapeHtml(opt.title)}</div>
      <div class="card-subtitle">${escapeHtml(opt.subtitle)}</div>
    </button>
  `).join("");

  root.innerHTML = `
    <h1 class="screen-title">What do you feel like building today?</h1>
    <p class="screen-subtitle">Pick one. There's no wrong answer — we'll guide you through every step.</p>
    <div class="card-grid">${cards}</div>
  `;

  root.querySelectorAll("[data-welcome]").forEach((el) => {
    el.addEventListener("click", () => onPickWelcome(el.dataset.welcome));
  });
}

async function onPickWelcome(id) {
  logInteraction("selection");
  state.selectedWelcome = id;

  if (id === "surprise") {
    // Skip drilldown — server picks a random starter and we go straight in.
    try {
      const data = await fetch("/api/surprise").then((r) => r.json());
      state.selectedWelcome = data.category;
      state.selectedCategory = data.subcategory;
      state.screen = "transcript";
      render();
      sendUserPrompt(data.prompt, /* alreadyLogged */ true);
      return;
    } catch (e) {
      state.error = { reason: "Couldn't pick a surprise — try a category instead.", recoverable: true };
      state.screen = "welcome";
      render();
      return;
    }
  }

  state.screen = "category";
  render();
}

function renderCategory() {
  const subs = state.catalog.categories[state.selectedWelcome] || [];
  const cards = subs.map((s) => `
    <button class="card" data-sub="${s.id}">
      <div class="card-emoji">${s.emoji}</div>
      <div class="card-title">${escapeHtml(s.title)}</div>
    </button>
  `).join("");

  root.innerHTML = `
    <button class="back-link" data-back="welcome">← back</button>
    <h1 class="screen-title">Pick a flavor</h1>
    <p class="screen-subtitle">Don't overthink it. We can change direction anytime.</p>
    <div class="card-grid">${cards}</div>
  `;

  root.querySelector("[data-back]").addEventListener("click", () => {
    logInteraction("selection");
    state.screen = "welcome";
    render();
  });
  root.querySelectorAll("[data-sub]").forEach((el) => {
    el.addEventListener("click", () => onPickCategory(el.dataset.sub));
  });
}

function onPickCategory(id) {
  logInteraction("selection");
  state.selectedCategory = id;
  state.screen = "starters";
  render();
}

function renderStarters() {
  const key = `${state.selectedWelcome}/${state.selectedCategory}`;
  const starters = state.catalog.starters[key] || [];
  const cards = starters.map((p, i) => `
    <button class="card starter" data-starter="${i}">
      <div class="card-title">${escapeHtml(p)}</div>
    </button>
  `).join("");

  root.innerHTML = `
    <button class="back-link" data-back>← back</button>
    <h1 class="screen-title">How should we kick this off?</h1>
    <p class="screen-subtitle">Tap one to get going. You can steer wherever you want from there.</p>
    <div class="card-grid">${cards}</div>
    <div style="margin-top: 18px;">
      <button class="chip" data-surprise>🎲 Surprise me with one</button>
    </div>
  `;

  root.querySelector("[data-back]").addEventListener("click", () => {
    logInteraction("selection");
    state.screen = "category";
    render();
  });
  root.querySelectorAll("[data-starter]").forEach((el) => {
    el.addEventListener("click", () => {
      const idx = Number(el.dataset.starter);
      goToTranscript(starters[idx]);
    });
  });
  root.querySelector("[data-surprise]").addEventListener("click", () => {
    const pick = starters[Math.floor(Math.random() * starters.length)];
    goToTranscript(pick);
  });
}

function goToTranscript(prompt) {
  state.screen = "transcript";
  state.messages = [];
  state.suggestions = [];
  state.error = null;
  render();
  sendUserPrompt(prompt);
}

// ---------------------------------------------------------------------------
// Transcript view + streaming
// ---------------------------------------------------------------------------

function renderTranscript() {
  const bubbles = state.messages.map((m) => {
    if (m.role === "user") {
      return `<div class="bubble user">${escapeHtml(m.text)}</div>`;
    }
    const cursor = state.streaming && m === state.messages[state.messages.length - 1]
      ? `<span class="cursor"></span>` : "";
    return `<div class="bubble assistant">${renderMarkdown(m.text)}${cursor}</div>`;
  }).join("");

  let chipsHtml = "";
  if (state.error && state.error.recoverable) {
    chipsHtml = `
      <div class="error-card">
        <h3>That didn't work</h3>
        <p>${escapeHtml(state.error.reason)}</p>
        <div class="chips">
          <button class="chip recovery" data-recover="retry">↻ Try again</button>
          <button class="chip recovery" data-recover="restart">← Pick a different path</button>
          <button class="chip recovery" data-recover="explain">? Tell me what happened</button>
        </div>
      </div>
    `;
  } else if (state.streaming) {
    chipsHtml = `<p class="chips-loading"><span class="loader"></span>thinking…</p>`;
  } else if (state.suggestionsLoading) {
    chipsHtml = `<p class="chips-loading"><span class="loader"></span>cooking up some next steps…</p>`;
  } else if (state.suggestions.length > 0) {
    const chips = state.suggestions.map((s, i) =>
      `<button class="chip" data-chip="${i}">${escapeHtml(s.label)}</button>`
    ).join("");
    const done = state.catalog.done_chip;
    chipsHtml = `<div class="chips">${chips}<button class="chip done" data-chip-done>${escapeHtml(done.label)}</button></div>`;
  }

  root.innerHTML = `
    <button class="back-link" data-back>← start over</button>
    <div class="transcript">${bubbles}</div>
    ${chipsHtml}
    <details class="type-fallback">
      <summary>Type instead (advanced)</summary>
      <form class="type-form" data-type-form>
        <textarea placeholder="Write your message…" rows="2" data-type-input></textarea>
        <button type="submit">Send</button>
      </form>
    </details>
  `;

  root.querySelector("[data-back]").addEventListener("click", () => {
    logInteraction("selection");
    state.screen = "welcome";
    state.messages = [];
    state.suggestions = [];
    state.error = null;
    render();
  });

  root.querySelectorAll("[data-chip]").forEach((el) => {
    el.addEventListener("click", () => {
      const s = state.suggestions[Number(el.dataset.chip)];
      sendUserPrompt(s.prompt);
    });
  });
  const doneEl = root.querySelector("[data-chip-done]");
  if (doneEl) {
    doneEl.addEventListener("click", () => sendUserPrompt(state.catalog.done_chip.prompt));
  }

  root.querySelectorAll("[data-recover]").forEach((el) => {
    el.addEventListener("click", () => onRecover(el.dataset.recover));
  });

  const form = root.querySelector("[data-type-form]");
  if (form) {
    form.addEventListener("submit", (e) => {
      e.preventDefault();
      const input = form.querySelector("[data-type-input]");
      const text = (input.value || "").trim();
      if (!text) return;
      input.value = "";
      sendUserPrompt(text, /* alreadyLogged */ false, /* typed */ true);
    });
  }

  // Auto-scroll to bottom on every render so streaming feels live.
  window.scrollTo({ top: document.body.scrollHeight, behavior: "smooth" });
}

function onRecover(action) {
  state.error = null;
  if (action === "restart") {
    state.screen = "welcome";
    state.messages = [];
    state.suggestions = [];
    render();
    return;
  }
  if (action === "retry") {
    // Re-send the last user message.
    const lastUser = [...state.messages].reverse().find((m) => m.role === "user");
    state.messages = state.messages.filter((m) => m.role !== "assistant" || m.text);
    if (lastUser) {
      // Drop the failed assistant message if any.
      const idx = state.messages.lastIndexOf(lastUser);
      state.messages = state.messages.slice(0, idx + 1);
      streamAssistant();
      return;
    }
  }
  if (action === "explain") {
    sendUserPrompt("Something just broke on your end. In simple words, what might have happened, and what should I try?");
    return;
  }
  render();
}

async function sendUserPrompt(text, alreadyLogged = false, typed = false) {
  if (!alreadyLogged) logInteraction(typed ? "typed" : "selection", typed ? text.length : 0);
  state.messages.push({ role: "user", text });
  state.error = null;
  state.suggestions = [];
  render();
  streamAssistant();
}

async function streamAssistant() {
  state.streaming = true;
  // Push an empty assistant bubble that we'll fill in as tokens arrive.
  state.messages.push({ role: "assistant", text: "" });
  render();

  const lastUser = [...state.messages].reverse().find((m) => m.role === "user");

  let resp;
  try {
    resp = await fetch("/api/chat/stream", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ conversation_id: state.conversationId, text: lastUser.text }),
    });
  } catch (e) {
    handleStreamError("Network hiccup — couldn't reach the server.");
    return;
  }

  if (!resp.ok || !resp.body) {
    handleStreamError(`Server returned ${resp.status}.`);
    return;
  }

  const reader = resp.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    let chunk;
    try {
      chunk = await reader.read();
    } catch (e) {
      handleStreamError("Connection dropped mid-response.");
      return;
    }
    if (chunk.done) break;
    buffer += decoder.decode(chunk.value, { stream: true });

    // SSE frames are separated by blank lines.
    const frames = buffer.split("\n\n");
    buffer = frames.pop();
    for (const frame of frames) {
      const line = frame.split("\n").find((l) => l.startsWith("data: "));
      if (!line) continue;
      let payload;
      try { payload = JSON.parse(line.slice(6)); } catch { continue; }
      handleSseEvent(payload);
    }
  }

  state.streaming = false;
  if (!state.error) {
    fetchSuggestions();
  } else {
    render();
  }
}

function handleSseEvent(payload) {
  if (payload.type === "delta") {
    const last = state.messages[state.messages.length - 1];
    last.text += payload.text;
    // Re-render only the last bubble for performance.
    const bubbles = root.querySelectorAll(".bubble.assistant");
    const tgt = bubbles[bubbles.length - 1];
    if (tgt) {
      tgt.innerHTML = renderMarkdown(last.text) + `<span class="cursor"></span>`;
      window.scrollTo({ top: document.body.scrollHeight });
    }
  } else if (payload.type === "done") {
    // Nothing to do — the loop will exit on its own.
  } else if (payload.type === "error") {
    state.error = { reason: payload.reason, recoverable: !!payload.recoverable };
  }
}

function handleStreamError(reason) {
  state.streaming = false;
  state.error = { reason, recoverable: true };
  // Drop the empty assistant placeholder if there's no content yet.
  const last = state.messages[state.messages.length - 1];
  if (last && last.role === "assistant" && !last.text) state.messages.pop();
  render();
}

async function fetchSuggestions() {
  state.suggestionsLoading = true;
  render();
  try {
    const data = await fetch("/api/suggestions", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ conversation_id: state.conversationId }),
    }).then((r) => r.json());
    state.suggestions = data.suggestions || [];
  } catch (e) {
    state.suggestions = state.catalog.fallback_followups;
  }
  state.suggestionsLoading = false;
  render();
}

// ---------------------------------------------------------------------------
// Tiny markdown renderer — handles fences, inline code, bold, lists, paragraphs.
// Good enough for the coach prompts; not a full CommonMark implementation.
// ---------------------------------------------------------------------------

function renderMarkdown(src) {
  if (!src) return "";
  // Pull out fenced code blocks first so their contents aren't mangled.
  const blocks = [];
  src = src.replace(/```([\s\S]*?)```/g, (_, code) => {
    blocks.push(code.replace(/^\n/, ""));
    return ` BLOCK${blocks.length - 1} `;
  });

  let html = escapeHtml(src);

  // Inline code, bold, italic.
  html = html.replace(/`([^`\n]+)`/g, "<code>$1</code>");
  html = html.replace(/\*\*([^*\n]+)\*\*/g, "<strong>$1</strong>");
  html = html.replace(/(^|[\s(])\*([^*\n]+)\*/g, "$1<em>$2</em>");

  // Lists — very simple: lines starting with - or * become <li>, grouped into <ul>.
  const lines = html.split("\n");
  const out = [];
  let inList = false;
  let para = [];
  const flushPara = () => {
    if (para.length) {
      out.push(`<p>${para.join(" ")}</p>`);
      para = [];
    }
  };
  for (const line of lines) {
    const listMatch = line.match(/^\s*[-*]\s+(.*)$/);
    const numMatch = line.match(/^\s*\d+\.\s+(.*)$/);
    if (listMatch || numMatch) {
      flushPara();
      if (!inList) { out.push("<ul>"); inList = true; }
      out.push(`<li>${(listMatch || numMatch)[1]}</li>`);
    } else if (line.trim() === "") {
      if (inList) { out.push("</ul>"); inList = false; }
      flushPara();
    } else {
      if (inList) { out.push("</ul>"); inList = false; }
      para.push(line);
    }
  }
  if (inList) out.push("</ul>");
  flushPara();

  let result = out.join("\n");
  // Reinsert code blocks.
  result = result.replace(/ BLOCK(\d+) /g, (_, n) =>
    `<pre><code>${escapeHtml(blocks[Number(n)])}</code></pre>`
  );
  return result;
}

function escapeHtml(s) {
  return String(s)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}
