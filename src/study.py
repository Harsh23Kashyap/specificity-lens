"""Fit the prespecified source-aware backoff rules, then evaluate sealed test labels."""
from fractions import Fraction
import json
import math
import platform
from datetime import datetime, timezone
from pathlib import Path
import sys
from time import perf_counter
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.core import ALPHAS, METHODS, fit, apply, outcome, nonconformity
from src.data import SOURCES, load, verify_inputs
from src.freeze import verify


def save(name, value):
    (ROOT/'results'/name).write_text(json.dumps(value, separators=(',', ':'), allow_nan=False)+'\n')


def wilson(successes, total):
    if not total:
        return None
    z = 1.959963984540054
    p = successes/total
    d = 1+z*z/total
    center = (p+z*z/(2*total))/d
    radius = z*math.sqrt(p*(1-p)/total+z*z/(4*total*total))/d
    return [max(0, center-radius), min(1, center+radius)]


def aggregate(rows):
    groups = {}
    utilities = []
    for source in SOURCES:
        selected = [r for r in rows if r['source'] == source]
        if not selected or any(r['claims'] <= 0 for r in selected):
            raise ValueError('Missing fixed source or undefined retention cohort')
        n = len(selected)
        kept, bad = sum(r['kept'] for r in selected), sum(r['bad_kept'] for r in selected)
        failures, empty = sum(r['failed'] for r in selected), sum(r['empty'] for r in selected)
        utility = sum((Fraction(r['kept'], r['claims']) for r in selected), Fraction())/n
        utilities.append(utility)
        groups[source] = {'examples': n, 'claims': sum(r['claims'] for r in selected), 'kept': kept,
                          'bad_kept': bad, 'failures': failures, 'failure_rate': failures/n,
                          'failure_wilson_95': wilson(failures, n), 'empty_outputs': empty,
                          'nonempty_coverage': (n-empty)/n,
                          'selective_failure': failures/(n-empty) if n != empty else None,
                          'supported_fraction_among_retained': (kept-bad)/kept if kept else None,
                          'retention': float(utility), 'retention_exact': str(utility)}
    utility = sum(utilities, Fraction())/len(utilities)
    return {'sources': groups, 'macro_retention': float(utility), 'macro_retention_exact': str(utility),
            'worst_source_failure': max(g['failure_rate'] for g in groups.values()),
            'macro_failure': sum(g['failure_rate'] for g in groups.values())/len(SOURCES),
            'macro_nonempty_coverage': sum(g['nonempty_coverage'] for g in groups.values())/len(SOURCES)}


def evaluate(features, labels, phases, alpha):
    training = [e for e in features if phases[e.case] != 'test']
    test = [e for e in features if phases[e.case] == 'test']
    development = {e.case for e in training if phases[e.case] == 'development'}
    calibration = {e.case for e in training if phases[e.case] == 'calibration'}
    for source in SOURCES:
        if sum(e.source == source for e in training) != 25 or sum(e.source == source for e in test) != 25:
            raise ValueError('The fixed source budgets changed')
    training_labels = {e.case: labels[e.case] for e in training}
    models, decisions = fit(training, training_labels, development, calibration, alpha)
    # Held-out annotations enter only after the complete policy maps are returned.
    rows = {method: [outcome(e, labels[e.case], apply(models[method], e)) for e in test] for method in METHODS}
    return {'alpha_percent': alpha, 'models': models, 'development_decisions': decisions,
            'metrics': {method: aggregate(values) for method, values in rows.items()}}, rows


def paired_bootstrap(rows):
    values = {method: np.array([[r['retained_fraction'] for r in rows[method] if r['source'] == source]
                               for source in SOURCES]) for method in ('selector', 'source_raw', 'source_rank')}
    if any(v.shape != (3, 25) for v in values.values()):
        raise ValueError('The paired test bootstrap needs three groups of twenty-five')
    rng = np.random.default_rng(4631)
    differences = []
    for _ in range(1000):
        indices = rng.integers(0, 25, (3, 25))
        means = {method: np.take_along_axis(v, indices, axis=1).mean() for method, v in values.items()}
        differences.append(float(means['selector']-max(means['source_raw'], means['source_rank'])))
    low, high = np.quantile(differences, [.025, .975], method='linear')
    return {'seed': 4631, 'draws': 1000, 'resampling': 'whole examples, independently within three sources',
            'lower_95': float(low), 'upper_95': float(high), 'differences': differences}


def target(metrics, bootstrap):
    selected = metrics['selector']
    controls = [metrics[m] for m in ('source_raw', 'source_rank')]
    risk_cap = all(selected['sources'][s]['failures'] <= 5 for s in SOURCES)
    matched = all(selected['sources'][s]['failures'] <= c['sources'][s]['failures']+1 for s in SOURCES for c in controls)
    advantage = Fraction(selected['macro_retention_exact'])-max(Fraction(c['macro_retention_exact']) for c in controls)
    conditions = {'source_risk_at_most_20_percent': risk_cap,
                  'within_one_failed_output_of_each_full_budget_control': matched,
                  'retention_advantage_at_least_three_points': advantage >= Fraction(3, 100),
                  'paired_interval_lower_above_zero': bootstrap['lower_95'] > 0}
    return {'status': 'met' if all(conditions.values()) else 'missed', 'conditions': conditions,
            'retention_advantage': float(advantage), 'retention_advantage_exact': str(advantage),
            'lower_95': bootstrap['lower_95'], 'upper_95': bootstrap['upper_95']}


def mixtures(metrics):
    result = []
    for a in range(11):
        for b in range(11-a):
            weights = [a/10, b/10, (10-a-b)/10]
            rows = {}
            for method, m in metrics.items():
                rows[method] = {name: sum(w*m['sources'][source][field] for w, source in zip(weights, SOURCES, strict=True))
                                for name, field in [('failure', 'failure_rate'), ('retention', 'retention'), ('nonempty_coverage', 'nonempty_coverage')]}
            result.append({'weights': weights, 'methods': rows})
    return result


def source_replay(features, literal):
    mapping = {e.source: [] for e in features}
    for e in features:
        r = nonconformity(e.raw, literal[e.case])
        mapping[e.source].append((e, -100000.0 if r == -math.inf else r))
    references = [('factscore', 15, 'out/factscore_a=1_alpha=0.15_conf=frequency+gpt.txt'),
                  ('MATH', 15, 'out/MATH_a=1_alpha=0.15_conf=frequency+gpt.txt'),
                  ('nq', 10, 'out/nq_a=1_alpha=0.1_conf=frequency+gpt.txt')]
    fidelity = []
    for source, alpha, name in references:
        scores = sorted(r for _, r in mapping[source])
        # Match the released floating-point expression only in this fidelity track.
        k = math.ceil((len(scores)+1)*(1-alpha/100))
        computed = scores[k-1]
        expected = float((ROOT/'data/local/upstream'/name).read_text().strip())
        fidelity.append({'source': source, 'alpha_percent': alpha, 'computed': computed, 'released': expected,
                         'absolute_difference': abs(computed-expected), 'absolute_tolerance': 1e-12, 'matches_tolerance': abs(computed-expected) <= 1e-12})
    rng = np.random.default_rng(873)
    rows = []
    for source in SOURCES:
        entries = mapping[source]
        for repeat in range(1000):
            order = rng.permutation(50)
            calibration = [entries[int(i)][1] for i in order[:25]]
            for alpha in (10, 15, 20, 25):
                threshold = sorted(calibration)[math.ceil(26*(1-alpha/100))-1]
                failures, removed = 0, []
                for index in order[25:]:
                    e = entries[int(index)][0]
                    kept = tuple(score >= threshold for score in e.raw)
                    failures += any(k and not y for k, y in zip(kept, literal[e.case], strict=True))
                    removed.append(1-sum(kept)/e.count)
                rows.append({'source': source, 'repeat': repeat, 'alpha_percent': alpha, 'threshold': threshold,
                             'factual_outputs': 25-failures, 'test_examples': 25, 'mean_removed': sum(removed)/25})
    summary = []
    for source in SOURCES:
        for alpha in (10, 15, 20, 25):
            selected = [r for r in rows if r['source'] == source and r['alpha_percent'] == alpha]
            factuality = [r['factual_outputs']/25 for r in selected]
            removal = [r['mean_removed'] for r in selected]
            summary.append({'source': source, 'alpha_percent': alpha, 'repeats': len(selected),
                            'mean_factuality': float(np.mean(factuality)), 'between_split_sd': float(np.std(factuality)),
                            'mean_removed': float(np.mean(removal))})
    return {'scope': 'Independent saved-output mechanism replay; original seeds and GPT generation are not reproduced.',
            'seed': 873, 'threshold_fidelity': fidelity, 'calibration_summaries': summary}, rows


def run():
    if any((ROOT/'results').glob('*.json')):
        raise FileExistsError('Measured outputs already exist; preserve the original run')
    checked = verify()
    verify_inputs()
    started = perf_counter()
    save('environment.json', {'started_utc': datetime.now(timezone.utc).isoformat(), 'python': platform.python_version(),
                              'platform': platform.platform(), 'numpy': np.__version__,
                              'freeze': json.loads((ROOT/'analysis/freeze.json').read_text()),
                              'runtime_scope': 'One shared-machine offline analysis, not serving throughput.'})
    features, labels, normalized, phases, _ = load()
    grid, outcomes, mix = [], {}, {}
    primary_rows = None
    for alpha in ALPHAS:
        current, rows = evaluate(features, labels, phases, alpha)
        grid.append(current)
        outcomes[str(alpha)] = rows
        mix[str(alpha)] = mixtures(current['metrics'])
        if alpha == 20:
            primary_rows = rows
    primary_metrics = next(g['metrics'] for g in grid if g['alpha_percent'] == 20)
    bootstrap = paired_bootstrap(primary_rows)
    primary = target(primary_metrics, bootstrap)
    # Persist the locked primary before any normalized-label or source-replay track.
    save('primary.json', {'primary': primary, 'metrics': primary_metrics})
    save('bootstrap.json', bootstrap)
    save('test-outcomes.json', outcomes)
    save('mixtures.json', mix)
    normalized_grid = [evaluate(features, normalized, phases, alpha)[0] for alpha in ALPHAS]
    sensitivity = []
    for seed in range(20):
        f, y, _, split, _ = load(namespace=f'specificity-sensitivity-v1:{seed}')
        current, _ = evaluate(f, y, split, 20)
        sensitivity.append({'seed': seed, 'metrics': current['metrics'],
                            'development_decisions': {s: d['selected'] for s, d in current['development_decisions'].items()}})
    save('normalized-labels.json', {'scope': 'Prespecified secondary label interpretation; not a replacement for the literal primary.', 'grid': normalized_grid})
    save('split-sensitivity.json', {'scope': 'Twenty repeated splits of the same 150 examples, not independent new samples.', 'splits': sensitivity})
    replay, replay_rows = source_replay(features, labels)
    save('source-replay.json', replay)
    save('source-replay-draws.json', replay_rows)
    summary = {'primary': primary, 'grid': grid, 'source_order': SOURCES,
               'examples': len(features), 'claims': sum(e.count for e in features),
               'scope': 'Recorded subclaims and source labels only; no new generation, annotation or prose merger.',
               'frozen_paths_checked': checked, 'runtime_seconds': perf_counter()-started}
    save('summary.json', summary)
    print(json.dumps({'primary': primary, 'source_replay_matches': [r['matches_tolerance'] for r in replay['threshold_fidelity']]}, indent=2))


if __name__ == '__main__':
    run()
