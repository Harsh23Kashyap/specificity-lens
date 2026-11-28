"""Create the pre-score byte ledger; the following Git commit supplies its reference."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
public = ['.gitignore','PROTOCOL.md','SOURCE_COVERAGE.md','requirements.txt','requirements-reading.txt',
          'analysis/cohort.json','sources/acquisition-manifest.json','sources/format-ledger.json','sources/reading-manifest.json']
for folder in ['src','tests','scripts']:
    public.extend(str(path.relative_to(ROOT)) for path in (ROOT/folder).glob('*.py'))
private = []
manifest = json.loads((ROOT/'sources/acquisition-manifest.json').read_text())
for item in manifest['files']:
    base = 'data/local/upstream' if item['path'].startswith(('data/','out/')) else 'sources/upstream'
    private.append(base+'/'+item['path'])
paths = sorted(set(public+private))
lines = []
for name in paths:
    path = ROOT/name
    if not path.is_file() or path.is_symlink():
        raise ValueError('Invalid frozen path: '+name)
    lines.append(hashlib.sha256(path.read_bytes()).hexdigest()+'  '+name)
(ROOT/'before-score.sha256').write_text('\n'.join(lines)+'\n')
(ROOT/'.claude/pre-score-public-paths.txt').write_text('\n'.join(sorted(set(public+['before-score.sha256'])))+'\n')
print(f'Frozen ledger prepared: {len(public)} public paths, {len(private)} local-only source paths.')
