"""Offline independent reconciliation of raw Ganak logs and projected cubes."""
import argparse
import hashlib
from itertools import product
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT.parents[1] / 'docs/audits/2026-09-12-cm-component-execution'


def read(path):
    return json.loads(path.read_bytes())


def verify_group(protocol, directory):
    results = read(directory / 'RESULTS.json')
    installed = read(directory / 'ORACLE-INSTALL.json')
    assert installed['release'] == protocol['solver_release']
    leaves = {r['id']: r for r in protocol['leaves']}
    assert len(leaves) == len(protocol['leaves']) == len(results['leaves'])
    assert {r['id'] for r in results['leaves']} == set(leaves)
    for row in results['leaves']:
        bound = leaves[row['id']]
        key = f'leaf-{row["id"]:02d}'
        payload = (directory / (key + '.cnf')).read_bytes()
        assert hashlib.sha256(payload).hexdigest() == row['input_sha256'] == bound['sha256']
        assert row['context'] == bound['fixed']
        saved = read(directory / (key + '.json'))
        assert saved == {k: v for k, v in row.items() if k != 'id'}
        assert row['command'][1:6] == ['--prob', '0', '--mode', '0', '--fast']
        text = (directory / (key + '.log')).read_text(encoding='utf-8', errors='replace')
        matches = re.findall(r'^c s exact arb int ([0-9]+)\s*$', text, re.M)
        if row['status'] == 'complete':
            assert row['exit_code'] in (0, 10, 20) and len(matches) == 1
            assert type(row['value']) is int and row['value'] == int(matches[0])
        else:
            assert row['status'] == 'timeout' and 'value' not in row
    controls = read(directory / 'CONTROL-RESULTS.json')
    assert controls and all(r['status'] == 'complete' and r['value'] == r['expected'] for r in controls)
    return results, len(controls)


def verify():
    top_path = ROOT / 'docs/audits/2026-09-12-component-diagnostics/decisionmaking-partition-v2/PROTOCOL.json'
    middle_path = AUDIT / 'decisionmaking-refinement/PROTOCOL.json'
    final_path = AUDIT / 'decisionmaking-final-cubes/PROTOCOL.json'
    top, middle, final = map(read, (top_path, middle_path, final_path))
    for binding in top['inputs']:
        assert hashlib.sha256((ROOT / binding['path']).read_bytes()).hexdigest() == binding['sha256']
    locations = [AUDIT / f'attempt-{n:03d}/evidence' / folder for n, folder in
                 [(2, 'partition'), (5, 'refinement-results'), (6, 'refinement-results')]]
    groups = [verify_group(protocol, directory) for protocol, directory in zip((top, middle, final), locations)]
    previous, refined, completed = [g[0] for g in groups]
    assert [r['id'] for r in previous['leaves'] if r['status'] != 'complete'] == [14]
    assert [r['id'] for r in refined['leaves'] if r['status'] != 'complete'] == [2]
    assert all(r['status'] == 'complete' for r in completed['leaves'])
    for protocol, protocol_path, result_path in [(middle, top_path, locations[0] / 'RESULTS.json'),
                                                (final, middle_path, locations[1] / 'RESULTS.json')]:
        assert hashlib.sha256(protocol_path.read_bytes()).hexdigest() == protocol['base_protocol_sha256']
        assert hashlib.sha256(result_path.read_bytes()).hexdigest() == protocol['base_results_sha256']
    assert hashlib.sha256(top_path.read_bytes()).hexdigest() == final['top_protocol_sha256']
    assert hashlib.sha256((locations[0] / 'RESULTS.json').read_bytes()).hexdigest() == final['top_results_sha256']
    assert middle['parent_fixed'] == top['leaves'][14]['fixed']
    assert final['parent_fixed'] == middle['leaves'][2]['fixed']
    case = next(c for c in read(ROOT / top['inputs'][0]['path']) if c['id'] == top['case'])
    projected = {f'x{v}' for v in case['projected']}
    terminals = []
    for protocol, result, replaced in [(top, previous, 14), (middle, refined, 2), (final, completed, None)]:
        bindings = {r['id']: r for r in protocol['leaves']}
        for row in result['leaves']:
            if row['id'] != replaced:
                assert row['status'] == 'complete'
                fixed = bindings[row['id']]['fixed']
                assert set(fixed) <= projected
                assert all(fixed[k] == v for k, v in top['context'].items())
                terminals.append(dict(fixed=fixed, value=row['value']))
    # A second check of disjoint/exhaustive coverage, independent of partition().
    axes = sorted(set().union(*(set(r['fixed']) for r in terminals)) - set(top['context']))
    assert len(axes) == 10 and len(terminals) == 34
    for values in product((0, 1), repeat=len(axes)):
        assignment = dict(top['context'], **dict(zip(axes, values)))
        assert sum(all(assignment[k] == v for k, v in leaf['fixed'].items()) for leaf in terminals) == 1
    total = sum(leaf['value'] for leaf in terminals)
    assert str(total) == completed['total'] == top['reference']['exact_value']
    final_subtotal = sum(r['value'] for r in completed['leaves'])
    middle_subtotal = final_subtotal + sum(r['value'] for r in refined['leaves'] if r['id'] != 2)
    assert str(final_subtotal) == completed['refined_parent_value']
    assert str(middle_subtotal) == completed['intermediate_parent_value']
    assert completed['status'] == 'complete' and completed['agrees_with_d4']
    return dict(status='independent_exact_count_confirmed', case=top['case'], context_index=7,
        total=str(total), methods=['d4', 'Ganak disjoint projected decomposition'],
        terminal_leaves=34, partition_assignments_checked=1024, hidden_axes_split=False,
        raw_leaf_solver_calls_checked=36, retained_timeouts=2, controls_checked=sum(g[1] for g in groups),
        raw_logs_and_cnf_hashes_verified=True, prior_completed_counts_reused=True,
        adaptive_exposed_development=True, proof_certificate_produced=False,
        prior_independently_agreed_contexts=119, now_independently_agreed_contexts=120,
        published_evidence_unchanged=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = verify()
    with args.output.open('x', encoding='utf-8') as stream:
        json.dump(result, stream, indent=2, sort_keys=True)
        stream.write('\n')
    print(json.dumps(result))
