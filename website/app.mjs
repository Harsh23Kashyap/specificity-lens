import { toy, toyAlphas, changeWeight, mixMetrics } from "./toy.mjs";
const sources = ["factscore", "nq", "MATH"];
const names = { factscore: "Biographies", nq: "Short answers", MATH: "Math" };
const methods = [
  "selector",
  "source_raw",
  "source_rank",
  "pooled_raw",
  "envelope",
  "all",
  "cal_raw",
  "cal_rank",
  "heuristic",
];
const labels = {
  selector: "Source selector",
  source_raw: "Fixed raw",
  source_rank: "Fixed rank",
  pooled_raw: "Pooled raw",
  envelope: "Source envelope",
  all: "Keep everything",
  cal_raw: "Raw, 15 calibrators",
  cal_rank: "Rank, 15 calibrators",
  heuristic: "Raw score > 4.5",
};
const alphas = [5, 10, 15, 20, 25, 30, 40];
const $ = (id) => document.getElementById(id);
const pct = (v, d = 1) =>
  v === null ? "Undefined" : `${(100 * v).toFixed(d)}%`;
const escape = (s) =>
  String(s).replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
let data = null,
  caseData = null,
  policy = "selector",
  a = 3,
  weights = [1 / 3, 1 / 3, 1 / 3],
  selectedCase = "F26",
  toyScore = 0.55,
  toyAlpha = 2,
  revealed = false;
let replayTimer = null,
  replayAnimation = null,
  flowStage = 0,
  keyboard = false,
  flowObserver = null;
const reduced = window.matchMedia("(prefers-reduced-motion: reduce)");
const grid = () => data.summary.grid[a];
const current = () => grid().metrics[policy];
function metricsHTML(rows) {
  return rows
    .map(
      ([label, value]) =>
        `<div><span>${label}</span><strong>${value}</strong></div>`,
    )
    .join("");
}
function updatePolicy() {
  if (!data) return;
  $("alpha").value = a;
  $("alpha-value").textContent = alphas[a] + "%";
  const uncalibrated = ["all", "heuristic"].includes(policy);
  $("alpha").disabled = uncalibrated;
  $("alpha-help").textContent = uncalibrated
    ? "This baseline does not use the error target. Other controls keep the last selected target."
    : "A calibration target, not a correctness probability for an individual answer.";
  document.querySelectorAll("input[name=policy]").forEach((input) => {
    input.checked = input.value === policy;
  });
  $("policy-title").textContent = labels[policy];
  $("policy-budget").textContent = ["all", "heuristic"].includes(policy)
    ? "No calibration"
    : policy.startsWith("cal_")
      ? "45 calibration examples"
      : "75 training examples";
  const m = current();
  $("policy-metrics").innerHTML = metricsHTML([
    ["Content retained", pct(m.macro_retention, 2)],
    ["Answers with output", pct(m.macro_nonempty_coverage)],
    ["Worst-source failure", pct(m.worst_source_failure)],
  ]);
  $("source-bars").innerHTML =
    sources
      .map((s) => {
        const v = m.sources[s];
        return `<div class="source-row"><span>${names[s]}</span><div class="track" aria-hidden="true"><div class="bar" style="width:${v.failure_rate * 100}%"></div>${uncalibrated ? "" : `<span class="target" style="left:${alphas[a]}%"></span>`}</div><span class="count">${v.failures} / ${v.examples} fail</span></div>`;
      })
      .join("") +
    '<p class="note">Observed output failures by source' +
    (uncalibrated ? "" : `; marker = ${alphas[a]}% nominal target`) +
    ". A failure retains at least one unsupported claim.</p>";
  $("policy-table").querySelector("tbody").innerHTML = methods
    .map((k) => {
      const r = grid().metrics[k];
      return `<tr class="${k === policy ? "selected" : ""}"><th scope="row">${labels[k]}</th><td>${pct(r.macro_retention, 2)}</td><td>${pct(r.macro_failure)}</td><td>${pct(r.macro_nonempty_coverage)}</td><td>${pct(r.worst_source_failure)}</td></tr>`;
    })
    .join("");
  const model = grid().models[policy];
  $("threshold-table").querySelector("tbody").innerHTML = sources
    .map((s) => {
      const v = model.settings[s] ?? model.global,
        t = v.threshold,
        cut =
          t.mode === "all"
            ? "Keep all"
            : t.mode === "none"
              ? "Keep none"
              : `> ${t.value.toFixed(6)}`;
      return `<tr><th scope="row">${names[s]}</th><td>${v.kind}</td><td>${escape(cut)}</td><td>${v.calibration_examples}</td></tr>`;
    })
    .join("");
  const empties = sources.reduce((n, s) => n + m.sources[s].empty_outputs, 0);
  $("policy-caution").textContent =
    empties === 75
      ? "This setting emits no claims for any of the 75 answers. Selective failure is undefined because there are no nonempty outputs."
      : `Empty outputs: ${empties} / 75. A failed answer retains at least one unsupported claim. Nonempty-only failure: ${pct(m.macro_failure / m.macro_nonempty_coverage)} across equally weighted sources and their nonempty outputs.`;
  drawTradeoff();
  updateMix();
  if (caseData) updateCases();
}
function drawTradeoff() {
  const svg = $("tradeoff"),
    x = (v) => 65 + v * 635,
    y = (v) => 310 - v * 270;
  let html =
    "<title>Content retained versus observed output failure</title><desc>All nine saved policy results at the selected target. The highlighted point is the current policy. Exact values are in the table below.</desc>";
  for (const t of [0, 0.2, 0.4, 0.6, 0.8, 1])
    html += `<path d="M65 ${y(t)}H700M${x(t)} 40V310" stroke="#d7ded3" stroke-width="1"/><text x="53" y="${y(t) + 4}" text-anchor="end" class="axis">${Math.round(t * 100)}%</text><text x="${x(t)}" y="335" text-anchor="middle" class="axis">${Math.round(t * 100)}%</text>`;
  if (!["all", "heuristic"].includes(policy))
    html += `<path d="M65 ${y(alphas[a] / 100)}H700" stroke="#82620a" stroke-dasharray="5 5"/><text x="76" y="${y(alphas[a] / 100) - 9}" text-anchor="start" class="value">Nominal target</text>`;
  for (const method of methods.filter((k) => k !== policy)) {
    const m = grid().metrics[method];
    html += `<circle cx="${x(m.macro_retention)}" cy="${y(m.macro_failure)}" r="5" fill="#fff" stroke="#79877c" stroke-width="2"><title>${escape(labels[method])}: ${pct(m.macro_retention)} retained, ${pct(m.macro_failure)} failure</title></circle>`;
  }
  const m = current(),
    cx = x(m.macro_retention),
    cy = y(m.macro_failure);
  html += `<circle cx="${cx}" cy="${cy}" r="9" fill="#82620a" stroke="#fff" stroke-width="3"/><text x="${cx > 535 ? cx - 15 : cx + 15}" y="${cy < 70 ? cy + 25 : cy - 17}" text-anchor="${cx > 535 ? "end" : "start"}" class="value">${escape(labels[policy])}</text><text x="65" y="23" class="axis">Average output failure ↑</text><text x="700" y="368" text-anchor="end" class="axis">Content retained →</text>`;
  svg.innerHTML = html;
}
function evidenceEnabled(enabled) {
  $("policies").disabled = !enabled;
  $("alpha").disabled = !enabled;
  [
    "reset-policy",
    "load-cases",
    "export-policy",
    "mix-bio",
    "mix-qa",
    "mix-math",
  ].forEach((id) => ($(id).disabled = !enabled));
  document
    .querySelectorAll("[data-mix]")
    .forEach((b) => (b.disabled = !enabled));
}
function updateMix() {
  if (!data) return;
  const ids = ["bio", "qa", "math"];
  ids.forEach((id, i) => {
    $(`mix-${id}`).value = weights[i] * 100;
    $(`mix-${id}-out`).textContent = pct(weights[i]);
  });
  const m = mixMetrics(current().sources, weights, sources);
  $("mix-metrics").innerHTML = metricsHTML([
    ["Weighted failure", pct(m.failure)],
    ["Weighted retention", pct(m.retention)],
    ["Worst source, unchanged", pct(m.worst)],
  ]);
  $("mix-note").textContent =
    `${pct(m.coverage)} nonempty output coverage. Source weights total 100%. Moving a slider redistributes the remaining weight proportionally.`;
  const points = [
      [70, 310],
      [430, 310],
      [250, 52],
    ],
    cx = weights.reduce((n, w, i) => n + w * points[i][0], 0),
    cy = weights.reduce((n, w, i) => n + w * points[i][1], 0);
  const svg = $("mix-triangle"),
    previous = svg.querySelector(".mix-marker"),
    old = previous
      ? [+previous.getAttribute("cx"), +previous.getAttribute("cy")]
      : null;
  let h =
    '<title>Traffic composition</title><desc>The point is a weighted mix of biographies, short answers and math. Sliders provide keyboard access; exact weights are printed beside them.</desc><path d="M70 310 430 310 250 52Z" fill="#eef1eb" stroke="#b1bab1" stroke-width="2"/>';
  for (let level = 1; level < 5; level++) {
    const t = level / 5;
    for (let vertex = 0; vertex < 3; vertex++) {
      const a = points[vertex],
        b = points[(vertex + 1) % 3],
        c = points[(vertex + 2) % 3];
      h += `<path d="M${a[0] * t + b[0] * (1 - t)} ${a[1] * t + b[1] * (1 - t)}L${a[0] * t + c[0] * (1 - t)} ${a[1] * t + c[1] * (1 - t)}" stroke="#cfd7cb"/>`;
    }
  }
  h += `<circle class="mix-marker" cx="${cx}" cy="${cy}" r="13" fill="#82620a" stroke="#fff" stroke-width="4"/><text x="70" y="343" text-anchor="middle" class="plot-label">Biographies</text><text x="430" y="343" text-anchor="middle" class="plot-label">Short answers</text><text x="250" y="29" text-anchor="middle" class="plot-label">Math</text><text x="250" y="383" text-anchor="middle" class="axis">Same test answers · new descriptive weights</text>`;
  svg.innerHTML = h;
  if (
    old &&
    !reduced.matches &&
    !keyboard &&
    !document.hidden &&
    svg.getBoundingClientRect().bottom > 0 &&
    svg.getBoundingClientRect().top < innerHeight
  )
    svg
      .querySelector(".mix-marker")
      .animate(
        [
          { transform: `translate(${old[0] - cx}px,${old[1] - cy}px)` },
          { transform: "translate(0px,0px)" },
        ],
        { duration: 180, easing: "ease-out" },
      );
  document.querySelectorAll("[data-mix]").forEach((b) => {
    const v = presets[b.dataset.mix];
    b.setAttribute(
      "aria-pressed",
      String(weights.every((w, i) => Math.abs(w - v[i]) < 1e-8)),
    );
  });
}
const presets = {
  balanced: [1 / 3, 1 / 3, 1 / 3],
  bio: [0.8, 0.1, 0.1],
  qa: [0.1, 0.8, 0.1],
  math: [0.1, 0.1, 0.8],
};
function exportPolicy() {
  const payload = {
    schema_version: 1,
    scope:
      "Descriptive replay of 75 saved test outputs, not a deployment calibration artifact.",
    policy,
    alpha_percent: alphas[a],
    source_weights: Object.fromEntries(sources.map((s, i) => [s, weights[i]])),
    observed: mixMetrics(current().sources, weights, sources),
    scientific_commit: data.freeze.scientific_commit,
  };
  const url = URL.createObjectURL(
    new Blob([JSON.stringify(payload, null, 2) + "\n"], {
      type: "application/json",
    }),
  );
  const link = document.createElement("a");
  link.href = url;
  link.download = "specificity-replay-setting.json";
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
  $("export-status").textContent =
    "Replay setting downloaded. It contains weights and saved metrics, not a deployable safety certificate.";
}
async function loadCases() {
  $("load-cases").disabled = true;
  $("case-loading").textContent = "Loading derived counts…";
  try {
    const r = await fetch("cases.json");
    if (!r.ok) throw Error("HTTP " + r.status);
    caseData = await r.json();
    const moveFocus = document.activeElement === $("load-cases");
    $("case-area").hidden = false;
    $("load-cases").hidden = true;
    $("case-loading").textContent = "";
    updateCases();
    if (moveFocus) $("case-source").focus({ preventScroll: true });
  } catch {
    $("case-loading").textContent =
      "Example counts could not load. Use the button to retry.";
    $("load-cases").disabled = false;
  }
}
function caseRow(index, method = policy) {
  const b = caseData.cases[index],
    v = caseData.outcomes[String(alphas[a])][method][index];
  return { id: b[0], source: b[1], claims: b[2], kept: v[0], bad: v[1] };
}
function updateCases() {
  if (!caseData) return;
  const source = $("case-source").value,
    state = $("case-state").value,
    search = $("case-search").value.trim().toLowerCase();
  const selected = [];
  caseData.cases.forEach((_, i) => {
    const c = caseRow(i),
      stateMatch =
        state === "all" ||
        (state === "failed" && c.bad > 0) ||
        (state === "clean" && c.kept > 0 && c.bad === 0) ||
        (state === "empty" && c.kept === 0);
    if (
      (source === "all" || c.source === source) &&
      stateMatch &&
      c.id.toLowerCase().includes(search)
    )
      selected.push(i);
  });
  if (!selected.some((i) => caseRow(i).id === selectedCase))
    selectedCase = selected.length ? caseRow(selected[0]).id : null;
  const focused = document.activeElement?.dataset.case;
  $("case-count").textContent =
    `${selected.length} of 75 examples · ${labels[policy]} at ${alphas[a]}% target`;
  $("case-options").innerHTML = selected.length
    ? selected
        .map((i) => {
          const c = caseRow(i);
          return `<button type="button" class="case-option" data-case="${c.id}" aria-pressed="${c.id === selectedCase}"><span>${c.id}</span><small>${c.kept === 0 ? "Empty" : c.bad ? "Unsupported" : "No failure"}</small></button>`;
        })
        .join("")
    : '<p class="empty">No examples match. Clear the filters to see all 75.</p>';
  $("case-options")
    .querySelectorAll("button")
    .forEach(
      (b) =>
        (b.onclick = () => {
          selectedCase = b.dataset.case;
          updateCases();
        }),
    );
  if (focused && selected.some((i) => caseRow(i).id === focused))
    $("case-options")
      .querySelector(`[data-case="${focused}"]`)
      ?.focus({ preventScroll: true });
  if (!selected.length) {
    $("case-detail").innerHTML =
      "<h3>No selected example</h3><p>Change the source or outcome, or clear the ID search.</p>";
    return;
  }
  const i = caseData.cases.findIndex((c) => c[0] === selectedCase),
    c = caseRow(i);
  $("case-detail").innerHTML =
    `<p class="small-label">${names[c.source]} / ${c.id}</p><h3>${c.kept === 0 ? "An empty output" : c.bad ? "An unsupported claim survived" : "No unsupported claim survived"}</h3><div class="metrics">${metricsHTML(
      [
        ["Original claims", c.claims],
        ["Retained", c.kept],
        ["Unsupported retained", c.bad],
      ],
    )}</div><div class="table-scroll" tabindex="0" role="region" aria-label="Fixed controls for selected example"><table><caption>Same example, fixed controls</caption><thead><tr><th scope="col">Policy</th><th scope="col">Kept</th><th scope="col">Unsupported kept</th></tr></thead><tbody>${[
      "selector",
      "source_raw",
      "source_rank",
      "all",
    ]
      .map((k) => {
        const r = caseRow(i, k);
        return `<tr${policy === k ? ' class="selected"' : ""}><th scope="row">${labels[k]}</th><td>${r.kept} / ${r.claims}</td><td>${r.bad}</td></tr>`;
      })
      .join(
        "",
      )}</tbody></table></div><p class="note">${c.kept === 0 ? "Selective failure is undefined for an empty output." : `Retained fraction: ${pct(c.kept / c.claims, 2)}. “No failure” means no retained claim is marked unsupported in these annotations.`} This is a count-level replay, not a semantic inspection of the answer.</p>`;
}
function renderToy() {
  const r = toy(toyAlphas[toyAlpha], toyScore);
  $("toy-alpha").value = toyAlpha;
  $("toy-score").value = Math.round(toyScore * 100);
  $("toy-alpha-out").textContent = toyAlphas[toyAlpha] + "%";
  $("toy-score-out").textContent = toyScore.toFixed(2);
  $("toy-cut").textContent = Number.isFinite(r.cut)
    ? `Strict cutoff > ${r.cut.toFixed(2)}`
    : "Infinite cutoff: keep none";
  $("toy-claims").innerHTML = r.rows
    .map(
      (c) =>
        `<div class="claim-row ${c.kept ? "kept" : "removed"}"><div class="claim-text">${c.text}${revealed ? `<span class="truth">Reference: ${c.supported ? "supported" : "unsupported"}</span>` : ""}</div><span class="claim-score">${c.score.toFixed(2)}</span><span class="claim-status">${c.kept ? "Retained" : "Removed"}</span></div>`,
    )
    .join("");
  $("toy-result").textContent =
    `${r.kept} / 5 claims retained.${revealed ? ` ${r.bad} unsupported claim${r.bad === 1 ? "" : "s"} survived.` : " Reveal the reference labels to check the remaining answer."}${r.kept === 0 ? " The output is empty; it conveys no content." : ""}`;
  $("toy-reveal").textContent = revealed
    ? "Hide reference labels"
    : "Reveal reference labels";
  $("toy-reveal").setAttribute("aria-pressed", String(revealed));
  document
    .querySelectorAll("input[name=toy-mode]")
    .forEach(
      (b) =>
        (b.checked = b.value === (toyScore > 0.9 ? "mistake" : "ordinary")),
    );
}
function drawReplay() {
  const rows = data.source_replay.calibration_summaries,
    svg = $("replay-chart"),
    x = (v) => 65 + ((v - 10) / 15) * 440,
    y = (v) => 265 - ((v - 0.7) / 0.3) * 210;
  let h =
    "<title>Source-native replay averaged over calibration splits</title><desc>Mean fraction of supported outputs from one thousand random twenty-five/twenty-five splits for each source and target. This is the original method’s saved-output representation, separate from the proposed fixed-split study.</desc>";
  for (const v of [0.7, 0.8, 0.9, 1])
    h += `<path d="M65 ${y(v)}H505" stroke="#d7ded3"/><text x="54" y="${y(v) + 5}" class="axis" text-anchor="end">${pct(v, 0)}</text>`;
  const patterns = ["", "7 4", "2 4"];
  sources.forEach((s, i) => {
    const points = rows.filter((r) => r.source === s);
    h += `<path d="${points.map((r, j) => (j ? "L" : "M") + x(r.alpha_percent) + " " + y(r.mean_factuality)).join(" ")}" fill="none" stroke="${i === 0 ? "#82620a" : "#56625b"}" stroke-width="2.5" stroke-dasharray="${patterns[i]}"/>`;
    points.forEach(
      (r) =>
        (h += `<circle cx="${x(r.alpha_percent)}" cy="${y(r.mean_factuality)}" r="4" fill="${i === 0 ? "#82620a" : "#56625b"}"/>`),
    );
  });
  for (const v of [10, 15, 20, 25])
    h += `<text x="${x(v)}" y="291" text-anchor="middle" class="axis">${v}%</text>`;
  h +=
    '<text x="65" y="30" class="axis">Supported outputs, including empty outputs</text><text x="505" y="318" text-anchor="end" class="axis">Nominal error target →</text>';
  svg.innerHTML = h;
  const legend = document.createElement("div");
  legend.className = "replay-legend";
  legend.innerHTML = sources
    .map(
      (s, i) =>
        `<span><svg width="26" height="10" viewBox="0 0 26 10" aria-hidden="true"><path d="M0 5H26" stroke="${i === 0 ? "#82620a" : "#56625b"}" stroke-width="2.5" stroke-dasharray="${patterns[i]}"/></svg>${names[s]}</span>`,
    )
    .join("");
  svg.closest(".chart-scroll").nextElementSibling.before(legend);
  $("replay-table").querySelector("tbody").innerHTML = rows
    .map(
      (r) =>
        `<tr><th scope="row">${names[r.source]}</th><td>${r.alpha_percent}%</td><td>${pct(r.mean_factuality, 2)}</td><td>${pct(r.between_split_sd, 2)}</td><td>${pct(r.mean_removed, 2)}</td></tr>`,
    )
    .join("");
  $("split-table").querySelector("tbody").innerHTML = data.split_sensitivity
    .map((r) => {
      const m = r.metrics,
        best = Math.max(
          m.source_raw.macro_retention,
          m.source_rank.macro_retention,
        ),
        diff = 100 * (m.selector.macro_retention - best);
      return `<tr><th scope="row">${r.seed}</th><td>${pct(m.selector.macro_retention, 2)}</td><td>${pct(best, 2)}</td><td>${diff.toFixed(2)}</td></tr>`;
    })
    .join("");
}
function stopReplay() {
  clearTimeout(replayTimer);
  replayTimer = null;
  replayAnimation?.cancel();
  replayAnimation = null;
  $("flow-play").disabled = false;
  $("flow-pause").disabled = true;
  $("flow-marker").setAttribute("visibility", "hidden");
}
function playFlow() {
  stopReplay();
  flowStage = 0;
  $("flow-play").disabled = true;
  $("flow-pause").disabled = false;
  const stages = [
    [
      "30 development examples choose raw for all three sources.",
      75,
      128,
      135,
      0,
    ],
    ["45 separate examples calibrate the chosen score.", 275, 128, 198, 0],
    [
      "All policies are tested on the same 75 held-out answers.",
      515,
      190,
      0,
      0,
    ],
  ];
  function advance() {
    if (flowStage >= stages.length) {
      stopReplay();
      $("flow-status").textContent =
        "Replay complete. The test labels never selected a score or threshold.";
      return;
    }
    const [text, cx, cy, dx, dy] = stages[flowStage++];
    $("flow-status").textContent = text;
    const marker = $("flow-marker");
    marker.setAttribute("cx", cx);
    marker.setAttribute("cy", cy);
    marker.setAttribute("visibility", "visible");
    if (!reduced.matches && !keyboard && !document.hidden)
      replayAnimation = marker.animate(
        [
          { transform: "translate(0px,0px)", opacity: 1 },
          { transform: `translate(${dx}px,${dy}px)`, opacity: 0.4 },
        ],
        { duration: 1000, easing: "ease-out", fill: "forwards" },
      );
    replayTimer = setTimeout(advance, reduced.matches || keyboard ? 650 : 1250);
  }
  advance();
}
function largeType() {
  const scale = parseFloat(
    getComputedStyle(document.documentElement).getPropertyValue("--font-scale"),
  );
  document.documentElement.classList.toggle("large-type", scale >= 1.5);
  document.documentElement.style.setProperty("--chart-scale", scale);
}
function bind() {
  document.querySelectorAll("input[name=policy]").forEach(
    (el) =>
      (el.onchange = () => {
        policy = el.value;
        updatePolicy();
      }),
  );
  $("alpha").oninput = () => {
    a = +$("alpha").value;
    updatePolicy();
  };
  $("reset-policy").onclick = () => {
    policy = "selector";
    a = 3;
    updatePolicy();
  };
  ["bio", "qa", "math"].forEach((id, i) => {
    $(`mix-${id}`).oninput = () => {
      weights = changeWeight(weights, i, +$(`mix-${id}`).value / 100);
      updateMix();
    };
  });
  document.querySelectorAll("[data-mix]").forEach(
    (el) =>
      (el.onclick = () => {
        weights = [...presets[el.dataset.mix]];
        updateMix();
      }),
  );
  $("export-policy").onclick = exportPolicy;
  $("load-cases").onclick = loadCases;
  ["case-source", "case-state", "case-search"].forEach(
    (id) => ($(id).oninput = updateCases),
  );
  $("clear-cases").onclick = () => {
    $("case-source").value = "all";
    $("case-state").value = "all";
    $("case-search").value = "";
    updateCases();
  };
  document.querySelectorAll("input[name=toy-mode]").forEach(
    (el) =>
      (el.onchange = () => {
        toyScore = el.value === "mistake" ? 0.96 : 0.55;
        renderToy();
      }),
  );
  $("toy-alpha").oninput = () => {
    toyAlpha = +$("toy-alpha").value;
    renderToy();
  };
  $("toy-score").oninput = () => {
    toyScore = +$("toy-score").value / 100;
    renderToy();
  };
  $("toy-reveal").onclick = () => {
    revealed = !revealed;
    renderToy();
  };
  $("toy-reset").onclick = () => {
    toyScore = 0.55;
    toyAlpha = 2;
    revealed = false;
    renderToy();
  };
  $("flow-play").onclick = playFlow;
  $("flow-pause").onclick = () => {
    stopReplay();
    $("flow-status").textContent =
      "Replay paused. You can replay the three steps at any time.";
  };
  $("retry-load").onclick = load;
  flowObserver?.disconnect();
  flowObserver = new IntersectionObserver((entries) => {
    if (!entries[0].isIntersecting) stopReplay();
  });
  flowObserver.observe($("flow-chart"));
  renderToy();
  largeType();
  evidenceEnabled(!!data);
  if (data) {
    updatePolicy();
    document.querySelectorAll(".replay-legend").forEach((x) => x.remove());
    drawReplay();
  }
}
async function load() {
  $("load-error").hidden = true;
  $("loading").hidden = false;
  evidenceEnabled(false);
  try {
    const response = await fetch("data.json");
    if (!response.ok) throw Error("HTTP " + response.status);
    data = await response.json();
    $("loading").hidden = true;
    evidenceEnabled(true);
    updatePolicy();
    drawReplay();
  } catch {
    $("loading").hidden = true;
    $("load-error").hidden = false;
  }
}
document.addEventListener("keydown", () => {
  keyboard = true;
  stopReplay();
});
document.addEventListener("pointerdown", () => {
  keyboard = false;
});
document.addEventListener("visibilitychange", () => {
  if (document.hidden) stopReplay();
});
reduced.addEventListener("change", () => {
  if (reduced.matches) stopReplay();
});
document.addEventListener("ui-font-scale", largeType);
document.addEventListener("ui-content-restored", () => {
  stopReplay();
  bind();
});
bind();
load();
