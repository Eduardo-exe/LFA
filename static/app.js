const form = document.getElementById("afn-form");
const statesInput = document.getElementById("states");
const initialInput = document.getElementById("initial");
const finalsInput = document.getElementById("finals");
const transitionsInput = document.getElementById("transitions");
const enforceLimitsInput = document.getElementById("enforce-limits");
const includeDeadInput = document.getElementById("include-dead");
const ampEpsilonInput = document.getElementById("amp-epsilon");

const errorBox = document.getElementById("error-box");
const emptyState = document.getElementById("empty-state");
const resultsArea = document.getElementById("results-area");
const formalSummary = document.getElementById("formal-summary");
const afnGraphEl = document.getElementById("afn-graph");
const afdGraphEl = document.getElementById("afd-graph");
const afdTableEl = document.getElementById("afd-table-container");
const stepsListEl = document.getElementById("steps-list");

const simForm = document.getElementById("sim-form");
const testWordInput = document.getElementById("test-word");
const simErrorEl = document.getElementById("sim-error");
const simOutputEl = document.getElementById("sim-output");

let lastPayload = null;

// Presets
document.getElementById("btn-preset-pdf").addEventListener("click", () => {
  statesInput.value = "0, 1, 2, 3";
  initialInput.value = "0";
  transitionsInput.value = "0a2\n0a3\n2b1\n1b0";
  finalsInput.value = "0, 3";
  ampEpsilonInput.checked = false;
  convertCurrent();
});

document.getElementById("btn-preset-ab").addEventListener("click", () => {
  statesInput.value = "q0, q1, q2";
  initialInput.value = "q0";
  transitionsInput.value = "q0 a q0\nq0 b q0\nq0 a q1\nq1 b q2";
  finalsInput.value = "q2";
  ampEpsilonInput.checked = false;
  convertCurrent();
});

document.getElementById("btn-preset-eps").addEventListener("click", () => {
  statesInput.value = "0, 1, 2";
  initialInput.value = "0";
  transitionsInput.value = "0a0\n0ε1\n1b1\n1ε2\n2c2";
  finalsInput.value = "2";
  ampEpsilonInput.checked = false;
  convertCurrent();
});

document.getElementById("btn-clear").addEventListener("click", () => {
  statesInput.value = "";
  initialInput.value = "";
  transitionsInput.value = "";
  finalsInput.value = "";
  hideError(errorBox);
  resultsArea.classList.add("hidden");
  emptyState.classList.remove("hidden");
  simOutputEl.classList.add("hidden");
});

function showError(el, msg) {
  el.textContent = msg;
  el.classList.remove("hidden");
}

function hideError(el) {
  el.textContent = "";
  el.classList.add("hidden");
}

function getFormPayload() {
  return {
    states: statesInput.value,
    initial: initialInput.value,
    transitions: transitionsInput.value,
    finals: finalsInput.value,
    enforce_limits: enforceLimitsInput.checked,
    include_dead_state: includeDeadInput.checked,
    ampersand_as_epsilon: ampEpsilonInput.checked,
  };
}

form.addEventListener("submit", (e) => {
  e.preventDefault();
  convertCurrent();
});

async function convertCurrent() {
  hideError(errorBox);
  hideError(simErrorEl);
  simOutputEl.classList.add("hidden");

  const payload = getFormPayload();
  try {
    const res = await fetch("/api/convert", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await res.json();
    if (!res.ok || !data.ok) {
      showError(errorBox, data.error || "Erro ao converter o autômato.");
      return;
    }
    lastPayload = payload;
    renderResult(data.result);
  } catch (err) {
    showError(errorBox, "Falha de comunicação com o servidor.");
  }
}

function renderResult(result) {
  emptyState.classList.add("hidden");
  resultsArea.classList.remove("hidden");

  const { afn, afd, steps } = result;

  // Resumo Formal
  const afdStateNames = afd.states.map((s) => `${s.id}=${s.label}`).join(", ");
  const afdFinalNames = afd.finals
    .map((fid) => {
      const st = afd.states.find((s) => s.id === fid);
      return st ? `${st.id} (${st.label})` : fid;
    })
    .join(", ");

  formalSummary.innerHTML = `
    <div class="formal-item">
      <div class="label">Estados do AFD (Q')</div>
      <div class="value">{${escapeHtml(afdStateNames)}}</div>
    </div>
    <div class="formal-item">
      <div class="label">Alfabeto (Σ)</div>
      <div class="value">{${escapeHtml(afd.alphabet.join(", ") || "∅")}}</div>
    </div>
    <div class="formal-item">
      <div class="label">Estado Inicial (q'₀)</div>
      <div class="value">${escapeHtml(afd.initial)} (${escapeHtml(afd.states[0]?.label || "")})</div>
    </div>
    <div class="formal-item">
      <div class="label">Estados Finais (F')</div>
      <div class="value">{${escapeHtml(afdFinalNames || "∅")}}</div>
    </div>
  `;

  // Grafos SVG
  renderAutomatonSVG(afnGraphEl, afn.states, afn.transitions, "afn");
  renderAutomatonSVG(afdGraphEl, afd.states, afd.transitions, "afd");

  // Tabela de Transição
  renderAFDTable(afd);

  // Passo a passo
  stepsListEl.innerHTML = steps.map((s) => `<li>${escapeHtml(s)}</li>`).join("");
}

function renderAFDTable(afd) {
  const { states, alphabet, transition_table } = afd;
  const stateMap = Object.fromEntries(states.map((s) => [s.id, s]));

  let html = `<table class="afd-table"><thead><tr><th>Estado</th>`;
  for (const sym of alphabet) {
    html += `<th>${escapeHtml(sym)}</th>`;
  }
  html += `</tr></thead><tbody>`;

  for (const st of states) {
    const prefix = `${st.is_initial ? "→ " : ""}${st.is_final ? "* " : ""}`;
    html += `<tr><td class="state-cell">${prefix}${escapeHtml(st.label)} <span class="state-tag">${escapeHtml(st.id)}</span></td>`;
    for (const sym of alphabet) {
      const targetId = transition_table[st.id]?.[sym];
      if (!targetId) {
        html += `<td style="color: var(--muted)">—</td>`;
      } else {
        const targetLabel = stateMap[targetId]?.label || targetId;
        html += `<td>${escapeHtml(targetLabel)} <span class="state-tag">${escapeHtml(targetId)}</span></td>`;
      }
    }
    html += `</tr>`;
  }

  html += `</tbody></table>`;
  afdTableEl.innerHTML = html;
}

function renderAutomatonSVG(container, states, transitions, prefix) {
  const width = 460;
  const height = 300;
  const cx = width / 2;
  const cy = height / 2;
  const n = states.length;
  const rNode = n > 6 ? 20 : 24;
  const layoutRadius = n === 1 ? 0 : Math.min(width, height) * 0.34;

  const pos = {};
  states.forEach((st, i) => {
    const angle = -Math.PI / 2 + (2 * Math.PI * i) / Math.max(n, 1);
    pos[st.id] = {
      x: n === 1 ? cx : cx + layoutRadius * Math.cos(angle),
      y: n === 1 ? cy : cy + layoutRadius * Math.sin(angle),
    };
  });

  // Agrupa múltiplas transições entre o mesmo par (from, to)
  const grouped = new Map();
  for (const t of transitions) {
    const key = `${t.from}|||${t.to}`;
    if (!grouped.has(key)) {
      grouped.set(key, { from: t.from, to: t.to, symbols: [] });
    }
    grouped.get(key).symbols.push(t.symbol);
  }

  const markerId = `arrow-${prefix}-${Math.random().toString(36).slice(2, 7)}`;
  let svg = `<svg viewBox="0 0 ${width} ${height}" xmlns="http://www.w3.org/2000/svg">
    <defs>
      <marker id="${markerId}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
        <path d="M 0 1 L 10 5 L 0 9 z" fill="#94a3b8" />
      </marker>
    </defs>`;

  // Arestas
  for (const edge of grouped.values()) {
    const p1 = pos[edge.from];
    const p2 = pos[edge.to];
    if (!p1 || !p2) continue;
    const label = edge.symbols.join(", ");

    if (edge.from === edge.to) {
      // Self-loop apontando para fora do centro
      const dx = p1.x - cx;
      const dy = p1.y - cy;
      const baseAngle = dx === 0 && dy === 0 ? -Math.PI / 2 : Math.atan2(dy, dx);
      const a1 = baseAngle - 0.55;
      const a2 = baseAngle + 0.55;
      const sx = p1.x + rNode * Math.cos(a1);
      const sy = p1.y + rNode * Math.sin(a1);
      const ex = p1.x + (rNode + 2) * Math.cos(a2);
      const ey = p1.y + (rNode + 2) * Math.sin(a2);
      const c1x = p1.x + (rNode + 42) * Math.cos(a1);
      const c1y = p1.y + (rNode + 42) * Math.sin(a1);
      const c2x = p1.x + (rNode + 42) * Math.cos(a2);
      const c2y = p1.y + (rNode + 42) * Math.sin(a2);
      const lx = p1.x + (rNode + 42) * Math.cos(baseAngle);
      const ly = p1.y + (rNode + 42) * Math.sin(baseAngle);

      svg += `<path d="M ${sx} ${sy} C ${c1x} ${c1y}, ${c2x} ${c2y}, ${ex} ${ey}" fill="none" stroke="#94a3b8" stroke-width="1.6" marker-end="url(#${markerId})" />`;
      svg += `<text x="${lx}" y="${ly}" fill="#93c5fd" font-size="12" font-weight="700" text-anchor="middle" dominant-baseline="middle">${escapeHtml(label)}</text>`;
      continue;
    }

    const hasReverse = grouped.has(`${edge.to}|||${edge.from}`);
    const dx = p2.x - p1.x;
    const dy = p2.y - p1.y;
    const dist = Math.hypot(dx, dy) || 1;
    const ux = dx / dist;
    const uy = dy / dist;
    const nx = -uy;
    const ny = ux;

    const curveOffset = hasReverse ? 24 : 0;
    const mx = (p1.x + p2.x) / 2 + nx * curveOffset;
    const my = (p1.y + p2.y) / 2 + ny * curveOffset;

    const sx = p1.x + ux * rNode;
    const sy = p1.y + uy * rNode;
    const ex = p2.x - ux * (rNode + 3);
    const ey = p2.y - uy * (rNode + 3);

    if (hasReverse) {
      svg += `<path d="M ${sx} ${sy} Q ${mx} ${my} ${ex} ${ey}" fill="none" stroke="#94a3b8" stroke-width="1.6" marker-end="url(#${markerId})" />`;
    } else {
      svg += `<line x1="${sx}" y1="${sy}" x2="${ex}" y2="${ey}" stroke="#94a3b8" stroke-width="1.6" marker-end="url(#${markerId})" />`;
    }

    const lx = (p1.x + p2.x) / 2 + nx * (hasReverse ? 22 : 12);
    const ly = (p1.y + p2.y) / 2 + ny * (hasReverse ? 22 : 12);
    svg += `<rect x="${lx - 12}" y="${ly - 9}" width="24" height="18" rx="4" fill="#0f172a" opacity="0.85" />`;
    svg += `<text x="${lx}" y="${ly + 1}" fill="#93c5fd" font-size="12" font-weight="700" text-anchor="middle" dominant-baseline="middle">${escapeHtml(label)}</text>`;
  }

  // Nós
  for (const st of states) {
    const p = pos[st.id];
    const fill = st.is_dead ? "#334155" : "#1e293b";
    const stroke = st.is_initial ? "#3b82f6" : st.is_final ? "#10b981" : "#64748b";

    if (st.is_initial) {
      const ix = p.x - rNode - 26;
      const iy = p.y;
      svg += `<line x1="${ix}" y1="${iy}" x2="${p.x - rNode - 3}" y2="${iy}" stroke="#3b82f6" stroke-width="2" marker-end="url(#${markerId})" />`;
    }

    svg += `<circle cx="${p.x}" cy="${p.y}" r="${rNode}" fill="${fill}" stroke="${stroke}" stroke-width="2.2" />`;
    if (st.is_final) {
      svg += `<circle cx="${p.x}" cy="${p.y}" r="${rNode - 4.5}" fill="none" stroke="${stroke}" stroke-width="1.6" />`;
    }

    const fontSize = st.label.length > 6 ? 10 : 12;
    svg += `<text x="${p.x}" y="${p.y + 1}" fill="#f1f5f9" font-size="${fontSize}" font-weight="700" text-anchor="middle" dominant-baseline="middle">${escapeHtml(st.label)}</text>`;
  }

  svg += `</svg>`;
  container.innerHTML = svg;
}

// Simulador de palavras
simForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  hideError(simErrorEl);
  if (!lastPayload) return;

  try {
    const res = await fetch("/api/simulate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ...lastPayload, word: testWordInput.value }),
    });
    const data = await res.json();
    if (!res.ok || !data.ok) {
      showError(simErrorEl, data.error || "Erro ao simular palavra.");
      simOutputEl.classList.add("hidden");
      return;
    }

    const sim = data.simulation;
    const afnSteps = sim.afn.trace
      .map((t) => `<li>[${escapeHtml(t.symbol)}] → {${escapeHtml(t.states.join(", ") || "∅")}}</li>`)
      .join("");
    const afdSteps = sim.afd.trace
      .map((t) => `<li>[${escapeHtml(t.symbol)}] → ${escapeHtml(t.label)}</li>`)
      .join("");

    simOutputEl.innerHTML = `
      <div class="sim-cards">
        <div class="sim-box">
          <span class="sim-status ${sim.afn.accepted ? "status-ok" : "status-fail"}">
            AFN: ${sim.afn.accepted ? "ACEITA" : "REJEITADA"}
          </span>
          <ol class="trace-list">${afnSteps}</ol>
        </div>
        <div class="sim-box">
          <span class="sim-status ${sim.afd.accepted ? "status-ok" : "status-fail"}">
            AFD: ${sim.afd.accepted ? "ACEITA" : "REJEITADA"}
          </span>
          <ol class="trace-list">${afdSteps}</ol>
        </div>
      </div>
    `;
    simOutputEl.classList.remove("hidden");
  } catch (err) {
    showError(simErrorEl, "Falha ao simular palavra.");
  }
});

function escapeHtml(str) {
  return String(str)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

// Carrega o exemplo do PDF automaticamente na primeira abertura
document.getElementById("btn-preset-pdf").click();
