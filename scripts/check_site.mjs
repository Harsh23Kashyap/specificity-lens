import assert from "node:assert/strict";
import fs from "node:fs";
import { toy, changeWeight, mixMetrics } from "../website/toy.mjs";
const load = (p) =>
  JSON.parse(fs.readFileSync(new URL("../" + p, import.meta.url), "utf8"));
const data = load("website/data.json"),
  cases = load("website/cases.json"),
  summary = load("results/summary.json");
assert.deepEqual(data.summary, summary);
assert.equal(cases.cases.length, 75);
assert.equal(new Set(cases.cases.map((c) => c[0])).size, 75);
let cells = 0;
for (const row of summary.grid)
  for (const method of cases.methods) {
    const outcomes = cases.outcomes[String(row.alpha_percent)][method];
    assert.equal(outcomes.length, 75);
    for (const source of ["factscore", "nq", "MATH"]) {
      const kept = outcomes.filter((_, i) => cases.cases[i][1] === source);
      const m = row.metrics[method].sources[source];
      assert.equal(
        kept.reduce((n, v) => n + v[0], 0),
        m.kept,
      );
      assert.equal(
        kept.reduce((n, v) => n + v[1], 0),
        m.bad_kept,
      );
      assert.equal(kept.filter((v) => v[1] > 0).length, m.failures);
      assert.equal(kept.filter((v) => v[0] === 0).length, m.empty_outputs);
      cells++;
    }
    const balanced = mixMetrics(
      row.metrics[method].sources,
      [1 / 3, 1 / 3, 1 / 3],
      ["factscore", "nq", "MATH"],
    );
    assert.ok(
      Math.abs(balanced.retention - row.metrics[method].macro_retention) <
        1e-12,
    );
    assert.ok(
      Math.abs(balanced.failure - row.metrics[method].macro_failure) < 1e-12,
    );
  }
for (const weights of [
  [1, 0, 0],
  [0, 1, 0],
  [0, 0, 1],
  [1 / 3, 1 / 3, 1 / 3],
  [0.8, 0.1, 0.1],
])
  for (let i = 0; i < 3; i++)
    for (let v = 0; v <= 100; v++) {
      const out = changeWeight(weights, i, v / 100);
      assert.ok(Math.abs(out.reduce((a, b) => a + b, 0) - 1) < 1e-12);
      assert.ok(out.every((x) => x >= 0 && x <= 1));
      assert.ok(Math.abs(out[i] - v / 100) < 1e-12);
    }
assert.equal(toy(20, 0.55).cut, 0.6);
assert.equal(toy(20, 0.55).kept, 3);
assert.equal(toy(20, 0.55).bad, 0);
assert.equal(toy(20, 0.96).kept, 4);
assert.equal(toy(20, 0.96).bad, 1);
assert.equal(toy(5, 0.96).kept, 0);
assert.equal(toy(10, 0.9).rows[2].kept, false);
assert.equal(toy(10, 0.91).rows[2].kept, true);
const html = fs.readFileSync(
  new URL("../website/index.html", import.meta.url),
  "utf8",
);
const markup = html.replace(/<script[\s\S]*?<\/script>/g, "");
const ids = [...markup.matchAll(/\bid="([^"]+)"/g)].map((x) => x[1]);
assert.equal(new Set(ids).size, ids.length, "unique HTML IDs");
assert.equal(ids.filter((x) => x === "ui-toolbar").length, 1);
assert.ok(html.includes('id="ui-page-styles"'));
assert.ok(html.includes("Codex assistance"));
for (const forbidden of [
  "optimal-score",
  "prompt_witness",
  "orig_claims",
  "correctness_label",
])
  assert.ok(
    !fs
      .readFileSync(new URL("../website/cases.json", import.meta.url), "utf8")
      .includes(forbidden),
  );
console.log(
  JSON.stringify({
    status: "passed",
    source_policy_cells_recounted: cells,
    case_ids: 75,
    weight_boundary_cases: 1515,
    authored_strict_cutoff_fixtures: 8,
    unique_html_ids: ids.length,
  }),
);
