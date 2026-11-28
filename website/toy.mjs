export const calibration = [0.1, 0.2, 0.3, 0.4, 0.45, 0.5, 0.55, 0.6, 0.9];
export const toyAlphas = [5, 10, 20, 30, 40];
export const claims = [
  ["Caraway 1.2 shipped on 4 June.", 0.91, true],
  ["It adds CSV export.", 0.84, true],
  ["It supports offline editing.", 0.55, false],
  ["Workspaces have two roles.", 0.72, true],
  ["Audit logs are kept for 30 days.", 0.6, true],
];
export function toy(alpha, score) {
  const k = Math.ceil(((calibration.length + 1) * (100 - alpha)) / 100);
  const cut = k > calibration.length ? Infinity : calibration[k - 1];
  const rows = claims
    .map((c, i) => ({
      text: c[0],
      score: i === 2 ? score : c[1],
      supported: c[2],
    }))
    .map((c) => ({ ...c, kept: c.score > cut }));
  return {
    k,
    cut,
    rows,
    kept: rows.filter((c) => c.kept).length,
    bad: rows.filter((c) => c.kept && !c.supported).length,
  };
}
export function changeWeight(weights, index, value) {
  const v = Math.min(1, Math.max(0, value)),
    others = weights.reduce((s, x, i) => s + (i === index ? 0 : x), 0);
  return weights.map((x, i) =>
    i === index ? v : others > 0 ? (x / others) * (1 - v) : (1 - v) / 2,
  );
}
export function mixMetrics(sourceMetrics, weights, sources) {
  const weighted = (key) =>
    sources.reduce(
      (sum, source, i) => sum + weights[i] * sourceMetrics[source][key],
      0,
    );
  return {
    retention: weighted("retention"),
    failure: weighted("failure_rate"),
    coverage: weighted("nonempty_coverage"),
    worst: Math.max(...sources.map((s) => sourceMetrics[s].failure_rate)),
  };
}
