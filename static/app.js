const CHIPS = [
  "为什么蓝色水壶最近退款变多？",
  "Why have refunds for the blue kettle increased recently?",
  "Which other SKUs share that batch?",
  "哪个仓库的退款最多？",
  "What does the quality refund policy say?",
  "Show tickets about rust or leaks",
];

const COLORS = {
  SKU: "#e8a87c",
  Batch: "#f07178",
  Ticket: "#e6c36b",
  Order: "#8b95a8",
  Warehouse: "#7aa2f7",
  Supplier: "#4fd1c5",
  Policy: "#a78bfa",
};

const state = {
  context: {},
  last: null,
  history: [],
};

const $ = (id) => document.getElementById(id);

function pill(el, text, cls) {
  el.textContent = text;
  el.className = "pill " + (cls || "dim");
}

async function loadHealth() {
  try {
    const res = await fetch("/health");
    const data = await res.json();
    if (data.ok) {
      pill($("health-pill"), "store ready", "ok");
      const s = data.stats || {};
      $("stats-line").textContent = `${s.nodes || 0} nodes · ${s.relationships || 0} rels`;
    } else {
      pill($("health-pill"), "store missing", "warn");
    }
  } catch (err) {
    pill($("health-pill"), "offline", "warn");
  }
}

function bindChip(btn, text) {
  btn.addEventListener("click", () => {
    $("question").value = text;
    document.querySelectorAll(".chip").forEach((c) => c.classList.remove("active"));
    btn.classList.add("active");
    ask(text);
  });
}

function renderChips() {
  const box = $("chips");
  const existing = [...box.querySelectorAll(".chip")];
  if (existing.length) {
    existing.forEach((btn) => bindChip(btn, btn.textContent.trim()));
    return;
  }
  CHIPS.forEach((text) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "chip";
    btn.textContent = text;
    bindChip(btn, text);
    box.appendChild(btn);
  });
}

function renderContext() {
  $("ctx-sku").textContent = state.context.sku_id
    ? `SKU ${state.context.sku_name || state.context.sku_id}`
    : "no SKU yet";
  $("ctx-sku").className = "pill" + (state.context.sku_id ? " copper" : " dim");
  $("ctx-batch").textContent = state.context.batch_id ? `batch ${state.context.batch_id}` : "no batch yet";
  $("ctx-batch").className = "pill" + (state.context.batch_id ? " copper" : " dim");
}

function renderHistory() {
  const ol = $("history");
  ol.innerHTML = "";
  state.history.slice().reverse().forEach((item, idx) => {
    const li = document.createElement("li");
    if (idx === 0) li.classList.add("active");
    li.innerHTML = `<p class="q">${escapeHtml(item.question)}</p><p class="a">${escapeHtml(item.answer)}</p>`;
    li.addEventListener("click", () => showResult(item));
    ol.appendChild(li);
  });
}

function escapeHtml(s) {
  return String(s || "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function showResult(data) {
  state.last = data;
  $("answer").textContent = data.answer || data.error || "No answer.";
  const rp = $("rephrase");
  if (data.answer_rephrased) {
    rp.textContent = "Rephrased: " + data.answer_rephrased;
    rp.classList.remove("hidden");
  } else {
    rp.classList.add("hidden");
  }
  pill($("intent-pill"), data.intent || "unknown", data.ok === false ? "warn" : "ok");
  renderPaths(data.paths || []);
  renderNodes(data.nodes || [], data.facts || {});
  drawGraph(data.nodes || [], data.edges || []);
  $("graph-caption").textContent = `${(data.nodes || []).length} nodes · ${(data.edges || []).length} edges`;
}

function renderPaths(paths) {
  const box = $("paths");
  if (!paths.length) {
    box.innerHTML = `<p class="muted">No explicit path for this question.</p>`;
    return;
  }
  box.innerHTML = paths
    .slice(0, 8)
    .map((p) => {
      const hops = p.filter(Boolean).map((h) => `<span class="hop">${escapeHtml(h)}</span>`);
      return `<div class="path">${hops.join('<span class="arrow">→</span>')}</div>`;
    })
    .join("");
}

function cardProps(node) {
  const p = node.props || {};
  const bits = [];
  if (p.quality_flag) bits.push(`flag ${p.quality_flag}`);
  if (p.reason) bits.push(p.reason);
  if (p.status) bits.push(p.status);
  if (p.placed_at) bits.push(p.placed_at);
  if (p.name_zh) bits.push(p.name_zh);
  if (p.notes) bits.push(String(p.notes).slice(0, 90));
  if (typeof p.refunds === "number") bits.push(`${p.refunds} refunds`);
  return bits.join(" · ");
}

function renderNodes(nodes, facts) {
  const box = $("nodes");
  const preferred = ["SKU", "Batch", "Supplier", "Ticket", "Warehouse", "Policy", "Order"];
  const sorted = nodes.slice().sort((a, b) => preferred.indexOf(a.type) - preferred.indexOf(b.type));
  // Keep the view readable: all SKU/Batch/Supplier/Policy/Warehouse, a few tickets/orders.
  const kept = [];
  const counts = {};
  for (const n of sorted) {
    counts[n.type] = (counts[n.type] || 0) + 1;
    if (["Order", "Ticket"].includes(n.type) && counts[n.type] > 6) continue;
    kept.push(n);
    if (kept.length >= 18) break;
  }
  if (!kept.length && facts.sku) {
    box.innerHTML = `<p class="muted">No neighborhood nodes returned.</p>`;
    return;
  }
  box.innerHTML = kept
    .map(
      (n) => `<article class="node ${escapeHtml(n.type)}">
        <div class="k">${escapeHtml(n.type)}</div>
        <div class="n">${escapeHtml(n.label || n.id)}</div>
        <div class="p">${escapeHtml(n.id)}${cardProps(n) ? " · " + escapeHtml(cardProps(n)) : ""}</div>
      </article>`
    )
    .join("");
}

function drawGraph(nodes, edges) {
  const svg = $("graph");
  svg.innerHTML = "";
  const width = 760;
  const height = 420;
  if (!nodes.length) {
    svg.innerHTML = `<text x="24" y="40" fill="#8b95a8" font-size="14">Neighborhood appears after a traversal.</text>`;
    return;
  }
  const layers = { SKU: 0, Batch: 1, Supplier: 1, Ticket: 2, Order: 3, Warehouse: 4, Policy: 2 };
  const byType = {};
  nodes.forEach((n) => {
    (byType[n.type] ||= []).push(n);
  });
  const pos = {};
  Object.entries(byType).forEach(([type, list]) => {
    const layer = layers[type] ?? 3;
    const y = 50 + layer * 70;
    list.forEach((n, i) => {
      const x = 60 + ((width - 120) * (i + 1)) / (list.length + 1);
      pos[n.id] = { x, y, n };
    });
  });

  const ns = "http://www.w3.org/2000/svg";
  const gLines = document.createElementNS(ns, "g");
  edges.forEach((e) => {
    const a = pos[e.source];
    const b = pos[e.target];
    if (!a || !b) return;
    const line = document.createElementNS(ns, "line");
    line.setAttribute("x1", a.x);
    line.setAttribute("y1", a.y);
    line.setAttribute("x2", b.x);
    line.setAttribute("y2", b.y);
    line.setAttribute("stroke", "#2a3140");
    line.setAttribute("stroke-width", "1.2");
    gLines.appendChild(line);
  });
  svg.appendChild(gLines);

  Object.values(pos).forEach(({ x, y, n }) => {
    const g = document.createElementNS(ns, "g");
    const c = document.createElementNS(ns, "circle");
    c.setAttribute("cx", x);
    c.setAttribute("cy", y);
    c.setAttribute("r", n.type === "SKU" || n.type === "Batch" ? 11 : 8);
    c.setAttribute("fill", COLORS[n.type] || "#8b95a8");
    const title = document.createElementNS(ns, "title");
    title.textContent = `${n.type} ${n.label || n.id}`;
    c.appendChild(title);
    const t = document.createElementNS(ns, "text");
    t.setAttribute("x", x + 12);
    t.setAttribute("y", y + 4);
    t.setAttribute("fill", "#e8edf5");
    t.setAttribute("font-size", "10");
    t.setAttribute("font-family", "ui-monospace, monospace");
    const label = String(n.label || n.id);
    t.textContent = label.length > 22 ? label.slice(0, 20) + "…" : label;
    g.appendChild(c);
    g.appendChild(t);
    svg.appendChild(g);
  });
}

async function ask(question) {
  const q = (question || $("question").value || "").trim();
  if (!q) return;
  $("ask-btn").disabled = true;
  $("answer").textContent = "Traversing the Relate store…";
  try {
    const res = await fetch("/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question: q, context: state.context, rephrase: false }),
    });
    const data = await res.json();
    if (data.context) {
      state.context = { ...state.context, ...data.context };
    }
    state.history.push({ question: q, answer: data.answer, ...data });
    renderContext();
    renderHistory();
    showResult(data);
  } catch (err) {
    $("answer").textContent = "Request failed: " + err;
    pill($("intent-pill"), "error", "warn");
  } finally {
    $("ask-btn").disabled = false;
  }
}

$("ask-form").addEventListener("submit", (ev) => {
  ev.preventDefault();
  ask();
});
$("ctx-clear").addEventListener("click", () => {
  state.context = {};
  renderContext();
});

renderChips();
renderContext();
loadHealth();
