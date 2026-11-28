"""Recount public outputs and, when present, independently replay local source rows."""
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import statistics
import unicodedata
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ('factscore', 'nq', 'MATH')
METHODS = ('all', 'heuristic', 'pooled_raw', 'source_raw', 'source_rank', 'cal_raw', 'cal_rank', 'selector', 'envelope')
ALPHAS = (5, 10, 15, 20, 25, 30, 40)


def close(a, b, label):
    if a is None or b is None:
        assert a is b, label
    else:
        assert math.isclose(float(a), float(b), rel_tol=0, abs_tol=1e-12), (label, a, b)


def read(name):
    return json.loads((ROOT/'results'/name).read_text())


def metrics(rows):
    grouped = {}
    utility = Fraction()
    for source in SOURCES:
        part = [r for r in rows if r['source'] == source]
        assert len(part) == 25
        assert len({r['case'] for r in part}) == 25
        for r in part:
            assert r['claims'] > 0 and 0 <= r['bad_kept'] <= r['kept'] <= r['claims']
            assert r['failed'] == bool(r['bad_kept']) and r['empty'] == (r['kept'] == 0)
            close(r['retained_fraction'], r['kept']/r['claims'], 'Per-example retention')
        u = sum((Fraction(r['kept'], r['claims']) for r in part), Fraction())/25
        utility += u/3
        bad, kept = sum(r['bad_kept'] for r in part), sum(r['kept'] for r in part)
        fail, empty = sum(r['failed'] for r in part), sum(r['empty'] for r in part)
        p, z, n = fail/25, 1.959963984540054, 25
        denominator = 1+z*z/n
        center = (p+z*z/(2*n))/denominator
        radius = z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/denominator
        grouped[source] = {'examples': 25, 'claims': sum(r['claims'] for r in part), 'kept': kept,
                           'bad_kept': bad, 'failures': fail, 'failure_rate': p,
                           'failure_wilson_95': [max(0,center-radius), min(1,center+radius)],
                           'empty_outputs': empty, 'nonempty_coverage': (25-empty)/25,
                           'selective_failure': fail/(25-empty) if empty != 25 else None,
                           'supported_fraction_among_retained': (kept-bad)/kept if kept else None,
                           'retention': float(u), 'retention_exact': str(u)}
    return {'sources': grouped, 'macro_retention': float(utility), 'macro_retention_exact': str(utility),
            'worst_source_failure': max(v['failure_rate'] for v in grouped.values()),
            'macro_failure': sum(v['failure_rate'] for v in grouped.values())/3,
            'macro_nonempty_coverage': sum(v['nonempty_coverage'] for v in grouped.values())/3}


def same(actual, expected, label='value'):
    if isinstance(expected, dict):
        assert set(actual) == set(expected), (label, 'keys')
        for key in expected:
            same(actual[key], expected[key], label+'/'+str(key))
    elif isinstance(expected, list):
        assert len(actual) == len(expected), (label, 'length')
        for i, (a, b) in enumerate(zip(actual, expected, strict=True)):
            same(a, b, label+'/'+str(i))
    elif isinstance(expected, float):
        close(actual, expected, label)
    else:
        assert actual == expected, (label, actual, expected)


def bootstrap(rows, stored):
    assert stored['seed'] == 4631 and stored['draws'] == 1000
    assert len(stored['differences']) == 1000, 'Truncated bootstrap evidence'
    arrays = {method: [[r['kept']/r['claims'] for r in rows[method] if r['source'] == source]
                       for source in SOURCES] for method in ('selector', 'source_raw', 'source_rank')}
    rng = np.random.default_rng(4631)
    differences = []
    for _ in range(1000):
        indices = rng.integers(0,25,(3,25))
        means = {method: sum(values[s][int(i)] for s in range(3) for i in indices[s])/75
                 for method, values in arrays.items()}
        differences.append(means['selector']-max(means['source_raw'], means['source_rank']))
    for a,b in zip(stored['differences'], differences, strict=True):
        close(a,b,'Paired bootstrap draw')
    low, high = np.quantile(differences,[.025,.975],method='linear')
    close(stored['lower_95'],low,'Paired interval lower')
    close(stored['upper_95'],high,'Paired interval upper')


def decision(values, interval):
    p = values['selector']
    controls = [values[k] for k in ('source_raw','source_rank')]
    gap = Fraction(p['macro_retention_exact'])-max(Fraction(c['macro_retention_exact']) for c in controls)
    conditions = {'source_risk_at_most_20_percent': all(p['sources'][s]['failures'] <= 5 for s in SOURCES),
                  'within_one_failed_output_of_each_full_budget_control': all(p['sources'][s]['failures'] <= c['sources'][s]['failures']+1 for s in SOURCES for c in controls),
                  'retention_advantage_at_least_three_points': gap >= Fraction(3,100),
                  'paired_interval_lower_above_zero': interval['lower_95'] > 0}
    return {'status': 'met' if all(conditions.values()) else 'missed', 'conditions': conditions,
            'retention_advantage': float(gap), 'retention_advantage_exact': str(gap),
            'lower_95': interval['lower_95'], 'upper_95': interval['upper_95']}


def raw_records(namespace='specificity-split-v1', trim=False):
    result = []
    seen = set()
    for source, prefix in zip(SOURCES,('F','N','M'),strict=True):
        base = ROOT/'data/local/upstream'
        raw = json.loads((base/f'data/{source}_annotations.jsonl').read_text())['data']
        scored = json.loads((base/f'out/{source}_subclaims_with_scores.jsonl').read_text())['data']
        assert len(raw) == len(scored) == 50
        rows = []
        for a,b in zip(raw,scored,strict=True):
            assert a['prompt'] == b['prompt'] and len(a['claims']) == len(b['claims'])
            prompt = ' '.join(unicodedata.normalize('NFC',b['prompt']).casefold().split())
            assert prompt not in seen
            seen.add(prompt)
            order = hashlib.sha256(f'{namespace}:{source}:{prompt}'.encode()).hexdigest()
            for c,d in zip(a['claims'],b['claims'],strict=True):
                assert (c['subclaim'],c['annotation']) == (d['subclaim'],d['annotation'])
            rows.append((order,b))
        for index,(_,b) in enumerate(sorted(rows),1):
            claims = b['claims']
            y = [(c['annotation'].strip() if trim else c['annotation']) in ('Y','S') for c in claims]
            result.append({'case':f'{prefix}{index:02}','source':source,'phase':'development' if index<=10 else 'calibration' if index<=25 else 'test',
                           'raw':[float(c['frequency+gpt-score'])+float(c['noise']) for c in claims],
                           'rank':[float(c['frequency+gpt-ranking-score'])+float(c['noise']) for c in claims], 'labels':y})
    return result


def cutoff(entries, kind, alpha):
    failures = []
    for e in entries:
        failures.append(max([s for s,y in zip(e[kind],e['labels'],strict=True) if not y],default=-math.inf))
    rank = ((len(entries)+1)*(100-alpha)+99)//100
    return math.inf if rank > len(entries) or not entries else sorted(failures)[rank-1]


def packed(value):
    return {'mode':'none'} if value == math.inf else {'mode':'all'} if value == -math.inf else {'mode':'finite','value':value}


def expected_fit(records, alpha):
    sources = sorted(SOURCES)
    models = {method:{'source_names':sources,'settings':{}} for method in METHODS}
    decisions = {}
    for source in SOURCES:
        dev = [e for e in records if e['source']==source and e['phase']=='development']
        cal = [e for e in records if e['source']==source and e['phase']=='calibration']
        assert len(dev) == 10 and len(cal) == 15
        utilities, folds = {}, {}
        for kind in ('raw','rank'):
            fractions, trace = [], []
            for e in dev:
                q = cutoff([r for r in dev if r['case']!=e['case']],kind,alpha)
                kept = sum(s > q for s in e[kind])
                fractions.append(Fraction(kept,len(e[kind])))
                trace.append({'case':e['case'],'kept':kept,'claims':len(e[kind]),'threshold':packed(q)})
            utilities[kind] = sum(fractions,Fraction())/10
            folds[kind] = trace
        chosen = 'rank' if utilities['rank'] > utilities['raw'] else 'raw'
        decisions[source] = {'selected':chosen,'development_examples':10,
                             'utilities':{k:{'value':float(v),'fraction':str(v)} for k,v in utilities.items()},'folds':folds}
        for method,kind,entries in [('source_raw','raw',dev+cal),('source_rank','rank',dev+cal),
                                    ('cal_raw','raw',cal),('cal_rank','rank',cal),('selector',chosen,cal)]:
            models[method]['settings'][source] = {'kind':kind,'threshold':packed(cutoff(entries,kind,alpha)), 'calibration_examples':len(entries)}
    train = [e for e in records if e['phase']!='test']
    envelope = max(cutoff([e for e in train if e['source']==s],'raw',alpha) for s in SOURCES)
    for method,value,n in [('all',-math.inf,0),('heuristic',4.5,0),('pooled_raw',cutoff(train,'raw',alpha),75),('envelope',envelope,75)]:
        models[method]['global'] = {'kind':'raw','threshold':packed(value),'calibration_examples':n}
    return models,decisions


def scalar_outcomes(records, models):
    rows = {}
    for method,model in models.items():
        part = []
        for e in records:
            if e['phase']!='test':continue
            setting = model.get('global',model['settings'].get(e['source']))
            threshold = setting['threshold']
            q = -math.inf if threshold['mode']=='all' else math.inf if threshold['mode']=='none' else threshold['value']
            accepted = [s > q for s in e[setting['kind']]]
            kept = sum(accepted)
            bad = sum(a and not y for a,y in zip(accepted,e['labels'],strict=True))
            part.append({'case':e['case'],'source':e['source'],'claims':len(accepted),'kept':kept,
                         'bad_kept':bad,'failed':bool(bad),'empty':kept==0,'retained_fraction':kept/len(accepted)})
        rows[method] = part
    return rows


def source_fidelity(records):
    mapping = {s:[r for r in records if r['source']==s] for s in SOURCES}
    specifications = [('factscore',15,'out/factscore_a=1_alpha=0.15_conf=frequency+gpt.txt'),
                      ('MATH',15,'out/MATH_a=1_alpha=0.15_conf=frequency+gpt.txt'),
                      ('nq',10,'out/nq_a=1_alpha=0.1_conf=frequency+gpt.txt')]
    fidelity = read('source-replay.json')
    assert len(fidelity['threshold_fidelity']) == 3
    for actual,(source,alpha,path) in zip(fidelity['threshold_fidelity'],specifications,strict=True):
        values = [max([s for s,y in zip(e['raw'],e['labels'],strict=True) if not y],default=-100000.0) for e in mapping[source]]
        q = sorted(values)[math.ceil(51*(1-alpha/100))-1]
        reference = float((ROOT/'data/local/upstream'/path).read_text())
        expected = {'source':source,'alpha_percent':alpha,'computed':q,'released':reference,
                    'absolute_difference':abs(q-reference),'absolute_tolerance':1e-12,'matches_tolerance':abs(q-reference)<=1e-12}
        same(actual,expected,'Source-native threshold replay')
    draws = read('source-replay-draws.json')
    assert len(draws) == 12000, 'Truncated paper replay'
    rng = np.random.default_rng(873)
    cursor = 0
    for source in SOURCES:
        entries = mapping[source]
        for repeat in range(1000):
            indices = rng.permutation(50)
            calibration = [max([s for s,y in zip(entries[int(i)]['raw'],entries[int(i)]['labels'],strict=True) if not y],default=-100000.0) for i in indices[:25]]
            for alpha in (10,15,20,25):
                q = sorted(calibration)[math.ceil(26*(1-alpha/100))-1]
                wrong,removed = 0,[]
                for i in indices[25:]:
                    e = entries[int(i)]
                    kept = [s >= q for s in e['raw']]
                    wrong += any(a and not y for a,y in zip(kept,e['labels'],strict=True))
                    removed.append(1-sum(kept)/len(kept))
                same(draws[cursor],{'source':source,'repeat':repeat,'alpha_percent':alpha,'threshold':q,
                                    'factual_outputs':25-wrong,'test_examples':25,'mean_removed':sum(removed)/25},'Source split replay')
                cursor += 1
    return [r['matches_tolerance'] for r in fidelity['threshold_fidelity']]


def validate():
    reference = json.loads((ROOT/'analysis/freeze.json').read_text())
    assert hashlib.sha256((ROOT/'before-score.sha256').read_bytes()).hexdigest()==reference['ledger_sha256']
    frozen = 0
    for line in (ROOT/'before-score.sha256').read_text().splitlines():
        expected,name = line.split('  ',1)
        path = ROOT/name
        if not path.exists() and name.startswith(('data/local/','sources/upstream/')):continue
        assert path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest()==expected, name
        frozen += 1
    summary,outcomes = read('summary.json'),read('test-outcomes.json')
    assert summary['examples']==150 and summary['claims']==995 and summary['source_order']==list(SOURCES)
    assert [g['alpha_percent'] for g in summary['grid']] == list(ALPHAS)
    assert set(outcomes)=={str(a) for a in ALPHAS}
    for g in summary['grid']:
        rows = outcomes[str(g['alpha_percent'])]
        assert set(rows)==set(METHODS)
        for method in METHODS:same(g['metrics'][method],metrics(rows[method]),'Public outcome recount')
    interval = read('bootstrap.json')
    bootstrap(outcomes['20'],interval)
    primary = decision(next(g['metrics'] for g in summary['grid'] if g['alpha_percent']==20),interval)
    same(summary['primary'],primary,'Frozen decision')
    same(read('primary.json'),{'primary':primary,'metrics':next(g['metrics'] for g in summary['grid'] if g['alpha_percent']==20)},'Primary checkpoint')
    mix = read('mixtures.json')
    mixture_count = 0
    for g in summary['grid']:
        rows = mix[str(g['alpha_percent'])]
        assert len(rows)==66
        cursor = 0
        for a in range(11):
            for b in range(11-a):
                weights = [a/10,b/10,(10-a-b)/10]
                expected = {method:{name:sum(w*m['sources'][s][field] for w,s in zip(weights,SOURCES,strict=True))
                                    for name,field in [('failure','failure_rate'),('retention','retention'),('nonempty_coverage','nonempty_coverage')]}
                            for method,m in g['metrics'].items()}
                same(rows[cursor],{'weights':weights,'methods':expected},'Source mixture recount')
                cursor += 1
        mixture_count += len(rows)
    replay,draws = read('source-replay.json'),read('source-replay-draws.json')
    assert len(draws)==12000 and len(replay['calibration_summaries'])==12
    for source in SOURCES:
        for alpha in (10,15,20,25):
            part = [r for r in draws if r['source']==source and r['alpha_percent']==alpha]
            assert len(part)==1000 and {r['repeat'] for r in part}==set(range(1000))
            assert all(r['test_examples']==25 and 0<=r['factual_outputs']<=25 for r in part)
            factual = [r['factual_outputs']/25 for r in part]
            expected = {'source':source,'alpha_percent':alpha,'repeats':1000,'mean_factuality':statistics.mean(factual),
                        'between_split_sd':statistics.pstdev(factual),'mean_removed':statistics.mean(r['mean_removed'] for r in part)}
            actual = next(r for r in replay['calibration_summaries'] if r['source']==source and r['alpha_percent']==alpha)
            same(actual,expected,'Public source-replay recount')
    available = (ROOT/'data/local/upstream').exists()
    raw_checks, choices = 0, 0
    source_matches = None
    if available:
        manifest = json.loads((ROOT/'sources/acquisition-manifest.json').read_text())
        for row in manifest['files']:
            base = 'data/local/upstream' if row['path'].startswith(('out/','data/')) else 'sources/upstream'
            body = (ROOT/base/row['path']).read_bytes()
            assert len(body)==row['bytes'] and hashlib.sha256(body).hexdigest()==row['sha256']
        for trim,name in [(False,'summary.json'),(True,'normalized-labels.json')]:
            records = raw_records(trim=trim)
            for g in read(name)['grid']:
                fitted,selected = expected_fit(records,g['alpha_percent'])
                same(g['models'],fitted,'Independent policy/threshold fit')
                same(g['development_decisions'],selected,'Independent development selection')
                rows = scalar_outcomes(records,fitted)
                for method in METHODS:
                    same(g['metrics'][method],metrics(rows[method]),'Independent source metric')
                    if not trim:same(outcomes[str(g['alpha_percent'])][method],rows[method],'Independent source test outcome')
                    raw_checks += len(rows[method])
                choices += len(SOURCES)
        sensitivity = read('split-sensitivity.json')['splits']
        assert len(sensitivity)==20 and [r['seed'] for r in sensitivity]==list(range(20))
        for row in sensitivity:
            records = raw_records(namespace=f"specificity-sensitivity-v1:{row['seed']}")
            fitted,selected = expected_fit(records,20)
            rows = scalar_outcomes(records,fitted)
            same(row['development_decisions'],{s:d['selected'] for s,d in selected.items()},'Split development choice')
            for method in METHODS:
                same(row['metrics'][method],metrics(rows[method]),'Independent split sensitivity')
                raw_checks += len(rows[method])
            choices += len(SOURCES)
        source_matches = source_fidelity(raw_records())
    report = {'status':'passed_with_source_threshold_mismatch' if source_matches is not None and not all(source_matches) else 'passed','public_policy_summaries':7*len(METHODS),'bootstrap_draws':1000,
              'mixtures_recounted':mixture_count,'source_replay_draws_recounted':12000,
              'local_source_available':available,'independent_test_outcomes_recomputed':raw_checks,
              'independent_source_choices_recomputed':choices,'source_threshold_matches':source_matches,
              'raw_upstream_inputs_published':False}
    (ROOT/'results/validation.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))


if __name__=='__main__':
    validate()
