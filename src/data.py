"""Read local release snapshots; keep prediction features separate from annotations."""
from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ('factscore', 'nq', 'MATH')
PREFIX = {'factscore': 'F', 'nq': 'N', 'MATH': 'M'}


@dataclass(frozen=True)
class Features:
    case: str
    source: str
    raw: tuple
    rank: tuple

    def __post_init__(self):
        if len(self.raw) != len(self.rank):
            raise ValueError('Raw and rank features must describe the same claims')
        for value in (*self.raw, *self.rank):
            number(value)

    @property
    def count(self):
        return len(self.raw)

    def scores(self, kind):
        if kind not in ('raw', 'rank'):
            raise ValueError('Only raw and rank confidence features are permitted')
        return getattr(self, kind)


def normalize(prompt):
    return ' '.join(unicodedata.normalize('NFC', prompt).casefold().split())


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError('A saved score is not a finite number')
    return float(value)


def supported(annotation, normalize_whitespace=False):
    if not isinstance(annotation, str) or annotation.strip() not in {'Y', 'S', 'N', 'U'}:
        raise ValueError('Unrecognized annotation category')
    value = annotation.strip() if normalize_whitespace else annotation
    return value in {'Y', 'S'}


def verify_inputs(root=ROOT):
    manifest = json.loads((root/'sources/acquisition-manifest.json').read_text())
    for item in manifest['files']:
        base = 'sources/upstream' if item['path'].endswith(('.py', '.md', '.txt')) and not item['path'].startswith('out/') else 'data/local/upstream'
        body = (root/base/item['path']).read_bytes()
        if len(body) != item['bytes'] or hashlib.sha256(body).hexdigest() != item['sha256']:
            raise ValueError('Changed source snapshot: '+item['path'])


def load(root=ROOT, namespace='specificity-split-v1'):
    features, literal, trimmed, witnesses, phases = [], {}, {}, [], {}
    seen = set()
    for source in SOURCES:
        base = root/'data/local/upstream'
        annotations = json.loads((base/f'data/{source}_annotations.jsonl').read_text())['data']
        scored = json.loads((base/f'out/{source}_subclaims_with_scores.jsonl').read_text())['data']
        if len(annotations) != 50 or len(scored) != 50:
            raise ValueError('The fixed source cohort requires fifty examples')
        ordered = []
        for original, row in zip(annotations, scored, strict=True):
            prompt = normalize(row['prompt'])
            identity = digest(prompt)
            if identity in seen:
                raise ValueError('Repeated normalized example identity')
            seen.add(identity)
            if original['prompt'] != row['prompt'] or len(original['claims']) != len(row['claims']):
                raise ValueError('Annotation/scored example mismatch')
            for a, b in zip(original['claims'], row['claims'], strict=True):
                if (a['subclaim'], a['annotation']) != (b['subclaim'], b['annotation']):
                    raise ValueError('Annotation/scored claim mismatch')
            ordered.append((digest(f'{namespace}:{source}:{prompt}'), prompt, row))
        for index, (_, prompt, row) in enumerate(sorted(ordered), 1):
            case = f'{PREFIX[source]}{index:02}'
            phase = 'development' if index <= 10 else 'calibration' if index <= 25 else 'test'
            raw, rank, y, clean = [], [], [], []
            for claim in row['claims']:
                annotation = claim['annotation']
                noise = number(claim['noise'])
                raw.append(number(number(claim['frequency+gpt-score'])+noise))
                rank.append(number(number(claim['frequency+gpt-ranking-score'])+noise))
                y.append(supported(annotation))
                clean.append(supported(annotation, True))
            if not raw:
                raise ValueError('Unexpected empty source example; fixed retention cohort would change')
            features.append(Features(case, source, tuple(raw), tuple(rank)))
            literal[case], trimmed[case] = tuple(y), tuple(clean)
            phases[case] = phase
            witnesses.append({'case': case, 'source': source, 'phase': phase, 'claims': len(raw),
                              'prompt_witness': digest('specificity-witness-v1:'+prompt)})
    return features, literal, trimmed, phases, witnesses
