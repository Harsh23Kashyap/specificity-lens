"""Build a text-free evidence export and the static application."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / 'website'

def read(name):
    return json.loads((ROOT / name).read_text())

def save(name, value):
    (SITE / name).write_text(json.dumps(value, separators=(',', ':'), allow_nan=False) + '\n')

summary = read('results/summary.json')
splits = read('results/split-sensitivity.json')['splits']
normalized = read('results/normalized-labels.json')['grid'][3]
data = {
    'schema_version': 1, 'summary': summary,
    'cohort_counts': read('analysis/cohort.json')['counts'],
    'source_replay': read('results/source-replay.json'),
    'normalized_at_20': normalized['metrics'],
    'split_sensitivity': [
        {'seed': row['seed'], 'metrics': {k: {key: row['metrics'][k][key] for key in ['macro_retention', 'macro_failure', 'worst_source_failure']} for k in ['selector', 'source_raw', 'source_rank']}}
        for row in splits
    ],
    'freeze': read('analysis/freeze.json'),
}
save('data.json', data)
rows = read('results/test-outcomes.json')
methods = list(rows['20'])
base = rows['20']['all']
# Case-level counts only: no prompt, claim text, individual label or source score.
case = {'schema_version': 1, 'methods': methods, 'cases': [[r['case'], r['source'], r['claims']] for r in base],
        'outcomes': {alpha: {method: [[r['kept'], r['bad_kept']] for r in values] for method, values in policies.items()} for alpha, policies in rows.items()}}
save('cases.json', case)
editor = (SITE / 'editor.html').read_text().replace('IBM Plex Sans', 'Hanken Grotesk')
(SITE / 'editor.html').write_text(editor)
html = (SITE / 'template.html').read_text().replace('<!--PAGE_STYLES-->', (SITE / 'styles.css').read_text()).replace('<!--EDITOR-->', editor)
(SITE / 'index.html').write_text(html)
print('Built evidence', (SITE / 'data.json').stat().st_size, 'bytes; optional cases', (SITE / 'cases.json').stat().st_size, 'bytes')
