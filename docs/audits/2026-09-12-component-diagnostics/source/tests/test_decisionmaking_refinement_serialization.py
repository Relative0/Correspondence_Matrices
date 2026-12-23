import ast
import hashlib
import json
from pathlib import Path
import re

from scripts.cm_decisionmaking_refine_v2 import replay_leaves


ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT.parents[1] / 'docs/audits/2026-09-12-cm-component-execution'


def test_every_frozen_cnf_survives_sorted_json_object_roundtrip():
    protocol = json.loads((AUDIT / 'decisionmaking-refinement/PROTOCOL.json').read_bytes())
    base = json.loads((ROOT / 'docs/audits/2026-09-12-component-diagnostics/decisionmaking-partition-v2/PROTOCOL.json').read_bytes())
    case = next(c for c in json.loads((ROOT / 'docs/audits/2026-09-12-cm-application-evidence/FEATURE-CASES.json').read_bytes()) if c['id'] == base['case'])
    # A semantic JSON roundtrip must not reorder the bound byte-level exporter inputs.
    protocol = json.loads(json.dumps(protocol, sort_keys=True))
    tree = ast.parse((ROOT / 'scripts/cm_application_oracle.py').read_text(encoding='utf-8'))
    function = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'dimacs')
    namespace = {'re': re}
    exec(compile(ast.Module(body=[function], type_ignores=[]), '<unchanged-exporter>', 'exec'), namespace)
    leaves = replay_leaves(case, base, protocol)
    assert len(leaves) == len(protocol['leaves']) == 16
    for leaf, bound in zip(leaves, protocol['leaves']):
        assert leaf == {k: bound[k] for k in ('id', 'fixed')}
        raw = namespace['dimacs'](case, leaf['fixed'])
        assert raw == (AUDIT / 'decisionmaking-refinement' / bound['path']).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == bound['sha256']
