"""Check the frozen scientific bytes; private source snapshots may be absent in public CI."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def verify(allow_missing_private=False):
    reference = json.loads((ROOT/'analysis/freeze.json').read_text())
    if hashlib.sha256((ROOT/'before-score.sha256').read_bytes()).hexdigest() != reference['ledger_sha256']:
        raise ValueError('Changed freeze ledger')
    count = 0
    for line in (ROOT/'before-score.sha256').read_text().splitlines():
        expected, name = line.split('  ', 1)
        path = ROOT/name
        if allow_missing_private and not path.exists() and name.startswith(('data/local/', 'sources/upstream/')):
            continue
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError('Frozen scientific input/code mismatch: '+name)
        count += 1
    return count
