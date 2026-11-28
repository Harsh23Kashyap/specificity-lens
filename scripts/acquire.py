"""Acquire the immutable reading/data allowlist without running upstream software."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
manifest = json.loads((ROOT/'sources/acquisition-manifest.json').read_text())
if sum(row['bytes'] for row in manifest['files']) > manifest['cap_bytes']:
    raise ValueError('The fixed acquisition exceeds its cap')


def fetch(row):
    base = 'data/local/upstream' if row['path'].startswith(('out/', 'data/')) else 'sources/upstream'
    path = ROOT/base/row['path']
    if path.exists():
        body = path.read_bytes()
    else:
        with urlopen(Request(row['url'], headers={'User-Agent':'bounded-research-acquisition'}), timeout=60) as response:
            body = response.read(row['bytes']+1)
    if len(body) != row['bytes'] or hashlib.sha256(body).hexdigest() != row['sha256']:
        raise ValueError('Source hash mismatch: '+row['path'])
    if hashlib.sha1(f'blob {len(body)}\0'.encode()+body).hexdigest() != row['git_blob_sha1']:
        raise ValueError('Pinned Git blob mismatch: '+row['path'])
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
    return len(body)


if __name__ == '__main__':
    with ThreadPoolExecutor(max_workers=4) as pool:
        sizes = list(pool.map(fetch, manifest['files']))
    print(f'Verified {len(sizes)} local-only upstream files, {sum(sizes):,} bytes; no code executed.')
