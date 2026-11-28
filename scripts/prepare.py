"""Freeze identities and annotation-work counts without fitting a policy."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.data import load, verify_inputs, SOURCES

verify_inputs()
features, _, _, phases, witnesses = load()
counts = {source: {phase: {'examples': sum(e.source == source and phases[e.case] == phase for e in features),
                          'claims': sum(e.count for e in features if e.source == source and phases[e.case] == phase)}
                   for phase in ('development', 'calibration', 'test')} for source in SOURCES}
report = {'scope': 'Identity and source-format preparation only; no threshold or performance outcome.',
          'namespace': 'specificity-split-v1', 'counts': counts, 'witnesses': witnesses}
(ROOT/'analysis/cohort.json').write_text(json.dumps(report, indent=2)+'\n')
print(json.dumps(counts, indent=2))
