"""Development selection and calibration do not receive held-out examples or labels."""
from fractions import Fraction
import math

METHODS = ('all', 'heuristic', 'pooled_raw', 'source_raw', 'source_rank', 'cal_raw', 'cal_rank', 'selector', 'envelope')
ALPHAS = (5, 10, 15, 20, 25, 30, 40)


def nonconformity(scores, labels):
    if len(scores) != len(labels):
        raise ValueError('Claim/annotation length mismatch')
    return max((s for s, supported in zip(scores, labels, strict=True) if not supported), default=-math.inf)


def quantile(values, alpha):
    if alpha not in ALPHAS:
        raise ValueError('Unregistered target error')
    if any(not isinstance(v, (int, float)) or math.isnan(v) or v == math.inf for v in values):
        raise ValueError('Invalid nonconformity value')
    n = len(values)
    k = ((n+1)*(100-alpha)+99)//100
    return math.inf if n == 0 or k > n else sorted(values)[k-1]


def encode(value):
    if value == math.inf:
        return {'mode': 'none'}
    if value == -math.inf:
        return {'mode': 'all'}
    if not math.isfinite(value):
        raise ValueError('Invalid threshold')
    return {'mode': 'finite', 'value': float(value)}


def decode(threshold):
    if threshold.get('mode') == 'all':
        return -math.inf
    if threshold.get('mode') == 'none':
        return math.inf
    value = threshold.get('value')
    if threshold.get('mode') != 'finite' or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError('Malformed threshold state')
    return float(value)


def mask(scores, threshold):
    return tuple(s > threshold for s in scores)


def spec(kind, threshold, n):
    return {'kind': kind, 'threshold': encode(threshold), 'calibration_examples': n}


def fit(training, labels, development, calibration, alpha):
    by_id = {e.case: e for e in training}
    if len(by_id) != len(training) or development & calibration:
        raise ValueError('Repeated or overlapping training identity')
    if set(by_id) != development | calibration or set(labels) != set(by_id):
        raise ValueError('Fitting accepts the exact development/calibration pool only')
    sources = sorted({e.source for e in training})
    models = {method: {'source_names': sources, 'settings': {}} for method in METHODS}
    decisions = {}
    def threshold(ids, kind):
        return quantile([nonconformity(by_id[k].scores(kind), labels[k]) for k in sorted(ids)], alpha)
    for source in sources:
        dev = sorted(k for k in development if by_id[k].source == source)
        cal = sorted(k for k in calibration if by_id[k].source == source)
        if not dev or not cal:
            raise ValueError('Each known source needs development and calibration examples')
        utilities, trace = {}, {}
        for kind in ('raw', 'rank'):
            total = Fraction()
            folds = []
            for key in dev:
                cutoff = threshold(set(dev)-{key}, kind)
                kept = sum(mask(by_id[key].scores(kind), cutoff))
                total += Fraction(kept, by_id[key].count)
                folds.append({'case': key, 'kept': kept, 'claims': by_id[key].count, 'threshold': encode(cutoff)})
            utilities[kind] = total/len(dev)
            trace[kind] = folds
        choice = 'rank' if utilities['rank'] > utilities['raw'] else 'raw'
        decisions[source] = {'selected': choice, 'development_examples': len(dev),
                             'utilities': {k: {'value': float(v), 'fraction': str(v)} for k, v in utilities.items()},
                             'folds': trace}
        for method, kind, ids in [('source_raw','raw',set(dev+cal)), ('source_rank','rank',set(dev+cal)),
                                  ('cal_raw','raw',set(cal)), ('cal_rank','rank',set(cal)),
                                  ('selector',choice,set(cal))]:
            models[method]['settings'][source] = spec(kind, threshold(ids, kind), len(ids))
    global_specs = {'all': spec('raw', -math.inf, 0), 'heuristic': spec('raw', 4.5, 0),
                    'pooled_raw': spec('raw', threshold(set(by_id), 'raw'), len(by_id)),
                    'envelope': spec('raw', max(decode(v['threshold']) for v in models['source_raw']['settings'].values()), len(by_id))}
    for method, settings in global_specs.items():
        models[method]['global'] = settings
    return models, decisions


def apply(model, example):
    if example.source not in model['source_names']:
        return (False,)*example.count
    settings = model.get('global', model['settings'].get(example.source))
    if settings is None:
        return (False,)*example.count
    return mask(example.scores(settings['kind']), decode(settings['threshold']))


def outcome(example, supported, kept):
    if example.count != len(supported) or len(kept) != example.count:
        raise ValueError('Outcome dimensions differ')
    retained = sum(kept)
    bad = sum(k and not y for k, y in zip(kept, supported, strict=True))
    return {'case': example.case, 'source': example.source, 'claims': example.count,
            'kept': retained, 'bad_kept': bad, 'failed': bool(bad), 'empty': retained == 0,
            'retained_fraction': retained/example.count if example.count else None}
