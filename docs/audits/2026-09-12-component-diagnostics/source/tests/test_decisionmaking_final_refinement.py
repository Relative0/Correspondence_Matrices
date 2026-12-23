import ast
import hashlib
import json
from pathlib import Path
import re

from scripts.cm_decisionmaking_refine_final import reconcile_hierarchy, replay_leaves


ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT.parents[1] / 'docs/audits/2026-09-12-cm-component-execution'


def test_hierarchical_replacement_counts_each_disjoint_leaf_once():
    top = dict(leaves=[dict(id=14, fixed={'x0': 0}), dict(id=15, fixed={'x0': 1})])
    top_previous = dict(leaves=[dict(id=14, status='timeout'), dict(id=15, status='complete', value=11)])
    middle = dict(parent_leaf_id=14, parent_fixed={'x0': 0}, leaves=[
        dict(id=0, fixed={'x0': 0, 'x1': 0}), dict(id=2, fixed={'x0': 0, 'x1': 1})])
    previous = dict(leaves=[dict(id=0, status='complete', value=3), dict(id=2, status='timeout')])
    protocol = dict(parent_leaf_id=2, parent_fixed={'x0': 0, 'x1': 1}, leaves=[dict(id=i) for i in range(4)])
    children = [dict(id=i, status='complete', value=1) for i in range(4)]
    assert reconcile_hierarchy(top, top_previous, middle, previous, protocol, children) == (4, 7, 18)


def test_all_four_frozen_cnf_files_match_original_exporter():
    protocol = json.loads((AUDIT / 'decisionmaking-final-cubes/PROTOCOL.json').read_bytes())
    base = json.loads((AUDIT / 'decisionmaking-refinement/PROTOCOL.json').read_bytes())
    case = next(c for c in json.loads((ROOT / 'docs/audits/2026-09-12-cm-application-evidence/FEATURE-CASES.json').read_bytes()) if c['id'] == base['reference']['case'])
    tree = ast.parse((ROOT / 'scripts/cm_application_oracle.py').read_text(encoding='utf-8'))
    function = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'dimacs')
    namespace = {'re': re}
    exec(compile(ast.Module(body=[function], type_ignores=[]), '<unchanged-exporter>', 'exec'), namespace)
    leaves = replay_leaves(case, base, protocol)
    assert len(leaves) == len(protocol['leaves']) == 4
    for leaf, bound in zip(leaves, protocol['leaves']):
        assert leaf == {k: bound[k] for k in ('id', 'fixed')}
        raw = namespace['dimacs'](case, leaf['fixed'])
        assert raw == (AUDIT / 'decisionmaking-final-cubes' / bound['path']).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == bound['sha256']
