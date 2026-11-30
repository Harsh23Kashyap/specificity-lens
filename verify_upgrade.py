"""Check the editing sheet's original public evidence and authored fixture."""
import json
from build_upgrade import ROOT,OUT,digest,originals
seals=originals();manifest=json.loads((OUT/'release-manifest.json').read_text())
assert {str(p.relative_to(OUT)) for p in OUT.rglob('*') if p.is_file()}==set(manifest)|{'release-manifest.json'}
for name,sha in manifest.items():
    assert digest(OUT/name)==sha,name
for a,b in [('study-data.json','website/data.json'),('toy.mjs','website/toy.mjs'),('original/cases.json','website/cases.json'),('original/data.json','website/data.json'),('original/app.mjs','website/app.mjs')]:
    assert digest(OUT/a)==digest(ROOT/b)
assert digest(ROOT/'ui-src/toy.mjs')==digest(ROOT/'website/toy.mjs')
summary=json.loads((OUT/'study-data.json').read_text())['summary'];assert summary['primary']['status']=='missed' and all(v is False for v in summary['primary']['conditions'].values())
assert all(len(json.loads((OUT/'original/cases.json').read_text())['outcomes'][str(a)]['selector'])==75 for a in [5,10,15,20,25,30,40])
# No newly acquired source tree is included; original publication assets are preserved.
print(json.dumps({'pass':True,'baseline_unchanged':len(seals['files']),'runtime_files':len(manifest)+1,'authored_fixture_identical':True,'anonymous_test_cases':75,'primary_conditions_false':4}))
