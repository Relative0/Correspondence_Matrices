"""One bounded refinement of the sole unresolved projected cube."""
import argparse
import ast
from collections import Counter
import hashlib
import json
from pathlib import Path

from cmbench.comparative.projected_partition import partition, combine

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads(path.read_bytes())


def write(path, value):
    with path.open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, indent=2, sort_keys=True)
        stream.write('\n')


def residual_for_selection(case, fixed):
    """Unit propagation is used only to select axes; exported CNFs stay original."""
    clauses = [tuple(c) for c in case['clauses']]
    units = {int(k[1:])+1 if v else -(int(k[1:])+1) for k, v in fixed.items()}
    while True:
        found = {c[0] for c in clauses if len(c) == 1} - units
        if any(-v in units or -v in found for v in found):
            raise ValueError('inconsistent parent cube')
        units.update(found)
        residual = [tuple(v for v in clause if -v not in units) for clause in clauses if not any(v in units for v in clause)]
        if any(not c for c in residual):
            raise ValueError('empty parent residual')
        if residual == clauses:
            return units, residual
        clauses = residual


def prepare(base_protocol, base_results, top_protocol, top_results, output):
    base, previous = read(base_protocol), read(base_results)
    unresolved = [r for r in previous['leaves'] if r['status'] != 'complete']
    if len(unresolved) != 1 or unresolved[0]['id'] != 2:
        raise ValueError('one specifically observed unresolved cube required')
    source = ROOT / 'docs/audits/2026-09-12-cm-application-evidence/FEATURE-CASES.json'
    case = next(c for c in read(source) if c['id'] == base.get('case', base['reference']['case']))
    parent = next(r for r in base['leaves'] if r['id'] == 2)
    units, residual = residual_for_selection(case, parent['fixed'])
    counts = Counter(abs(v)-1 for clause in residual for v in clause)
    axes = sorted((v for v in case['projected'] if counts[v] and f'x{v}' not in parent['fixed']
                   and v+1 not in units and -v-1 not in units), key=lambda v: (-counts[v], v))[:2]
    if len(axes) != 2:
        raise ValueError('two active unfixed projected axes required')
    leaves = partition(case, parent['fixed'], axes)
    # Load just the unchanged pure serializer for offline preparation on Windows.
    tree = ast.parse((ROOT / 'scripts/cm_application_oracle.py').read_text(encoding='utf-8'))
    function = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'dimacs')
    import re
    namespace = {'re': re}
    exec(compile(ast.Module(body=[function], type_ignores=[]), '<unchanged-dimacs>', 'exec'), namespace)
    output.mkdir(parents=True, exist_ok=False)
    rows = []
    for leaf in leaves:
        raw = namespace['dimacs'](case, leaf['fixed'])
        name = f'leaf-{leaf["id"]:02d}.cnf'
        with (output / name).open('xb') as stream:
            stream.write(raw)
        rows.append(dict(leaf, path=name, bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest()))
    protocol = dict(schema='cm-decisionmaking-refinement/v1', status='frozen_before_execution',
        selection='Two highest-occurrence unfixed projected axes after unit propagation of the one observed timeout cube; full original CNF remains in every leaf.',
        selection_uses_reference_count=False, parent_leaf_id=2, parent_fixed=parent['fixed'],
        axes=axes, propagated_units=len(units), residual_clauses=len(residual), original_clauses=len(case['clauses']),
        leaf_deadline_s=30, leaf_address_space_bytes=2 << 30, maximum_solver_seconds=120,
        failure_policy='No independent total unless all refinement leaves and all retained base leaves are complete.',
        exposed_adaptive_development=True, leaves=rows,
        base_protocol_sha256=hashlib.sha256(base_protocol.read_bytes()).hexdigest(),
        base_results_sha256=hashlib.sha256(base_results.read_bytes()).hexdigest(),
        top_protocol_sha256=hashlib.sha256(top_protocol.read_bytes()).hexdigest(),
        top_results_sha256=hashlib.sha256(top_results.read_bytes()).hexdigest(),
        inputs=base['inputs'], solver_release=base['solver_release'], reference=base['reference'])
    write(output / 'PROTOCOL.json', protocol)
    return protocol


def reconcile(base, previous, protocol, rows):
    parent = next(r for r in base['leaves'] if r['id'] == protocol['parent_leaf_id'])
    if parent['fixed'] != protocol['parent_fixed']:
        raise ValueError('parent cube identity')
    if [r['id'] for r in previous['leaves'] if r['status'] != 'complete'] != [parent['id']]:
        raise ValueError('exactly the recorded parent cube must be incomplete')
    value = combine(protocol['leaves'], rows)
    replacement = dict(id=parent['id'], status='complete', value=value)
    total = combine(base['leaves'], [replacement if r['id'] == parent['id'] else r for r in previous['leaves']])
    return value, total


def replay_leaves(case, base, protocol):
    # JSON object order is not semantic. Frozen CNF bytes retain the original
    # parent protocol's unit order, followed by the explicitly ordered split axes.
    parent = next(r for r in base['leaves'] if r['id'] == protocol['parent_leaf_id'])
    if parent['fixed'] != protocol['parent_fixed']:
        raise ValueError('parent assignment differs from bound original protocol')
    return partition(case, parent['fixed'], protocol['axes'])


def reconcile_hierarchy(top, top_previous, base, previous, protocol, rows):
    child, intermediate = reconcile(base, previous, protocol, rows)
    middle_rows = [dict(id=r['id'], status='complete', value=child)
                   if r['id'] == protocol['parent_leaf_id'] else r for r in previous['leaves']]
    parent, total = reconcile(top, top_previous, base, middle_rows)
    if parent != intermediate:
        raise ValueError('hierarchical subtotal disagreement')
    return child, parent, total


def run(protocol_path, base_protocol, base_results, top_protocol, top_results, output):
    from scripts import cm_application_oracle as oracle
    protocol, base, previous = read(protocol_path), read(base_protocol), read(base_results)
    assert protocol['schema'] == 'cm-decisionmaking-refinement/v1'
    assert hashlib.sha256(top_protocol.read_bytes()).hexdigest() == protocol['top_protocol_sha256']
    assert hashlib.sha256(top_results.read_bytes()).hexdigest() == protocol['top_results_sha256']
    assert hashlib.sha256(base_protocol.read_bytes()).hexdigest() == protocol['base_protocol_sha256']
    assert hashlib.sha256(base_results.read_bytes()).hexdigest() == protocol['base_results_sha256']
    assert protocol['leaf_deadline_s'] == 30 and protocol['leaf_address_space_bytes'] == 2 << 30
    for item in protocol['inputs']:
        assert hashlib.sha256((ROOT / item['path']).read_bytes()).hexdigest() == item['sha256']
    case = next(c for c in read(ROOT / 'docs/audits/2026-09-12-cm-application-evidence/FEATURE-CASES.json') if c['id'] == base.get('case', base['reference']['case']))
    leaves = replay_leaves(case, base, protocol)
    assert len(leaves) == len(protocol['leaves']) == 4
    for leaf, bound in zip(leaves, protocol['leaves']):
        assert leaf == {k: bound[k] for k in ('id', 'fixed')}
        raw = oracle.dimacs(case, leaf['fixed'])
        assert raw == (protocol_path.parent / bound['path']).read_bytes()
        assert len(raw) == bound['bytes'] and hashlib.sha256(raw).hexdigest() == bound['sha256']
    output.mkdir(parents=True, exist_ok=False)
    binary = oracle.install(output)
    oracle_protocol = read(oracle.AUDIT / 'ORACLE-PROTOCOL.json')
    assert oracle_protocol['release'] == protocol['solver_release']
    controls = []
    for i, case_control in enumerate(oracle_protocol['controls']):
        for j, fixed in enumerate(case_control['contexts']):
            row = oracle.count(binary, case_control, fixed, output, f'control-{i}-{j}', timeout=5)
            row['expected'] = oracle.exhaustive(case_control, fixed)
            controls.append(row)
    oracle.write(output / 'CONTROL-RESULTS.json', controls)
    assert all(r['status'] == 'complete' and r['value'] == r['expected'] for r in controls)
    rows = []
    for leaf in leaves:
        row = oracle.count(binary, case, leaf['fixed'], output, f'leaf-{leaf["id"]:02d}', timeout=30)
        row['id'] = leaf['id']
        rows.append(row)
    result = dict(status='refused', leaves=rows, total=None, reference=protocol['reference'])
    if all(r['status'] == 'complete' for r in rows):
        refined, intermediate, total = reconcile_hierarchy(read(top_protocol), read(top_results), base, previous, protocol, rows)
        result.update(status='complete', refined_parent_value=str(refined), intermediate_parent_value=str(intermediate), total=str(total),
                      agrees_with_d4=str(total) == protocol['reference']['exact_value'])
        if not result['agrees_with_d4']:
            result['status'] = 'mismatch'
    oracle.write(output / 'RESULTS.json', result)
    print(json.dumps({k: v for k, v in result.items() if k != 'leaves'}))
    return int(result['status'] == 'mismatch')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=('prepare', 'run'))
    parser.add_argument('--protocol', type=Path)
    parser.add_argument('--base-protocol', type=Path, required=True)
    parser.add_argument('--base-results', type=Path, required=True)
    parser.add_argument('--top-protocol', type=Path, required=True)
    parser.add_argument('--top-results', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.action == 'prepare':
        result = prepare(args.base_protocol, args.base_results, args.top_protocol, args.top_results, args.output)
        print(json.dumps({k: result[k] for k in ('axes', 'propagated_units', 'residual_clauses', 'original_clauses')}))
    else:
        raise SystemExit(run(args.protocol, args.base_protocol, args.base_results, args.top_protocol, args.top_results, args.output))
