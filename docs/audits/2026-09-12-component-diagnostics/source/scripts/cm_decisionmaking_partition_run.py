"""Execute the already frozen projected cubes with the unchanged Ganak adapter."""
import argparse
import hashlib
import json
from pathlib import Path

from cmbench.comparative.projected_partition import combine, partition
from scripts import cm_application_oracle as oracle


def run(protocol_path, output):
    protocol = json.loads(protocol_path.read_bytes())
    assert protocol['schema'] == 'cm-decisionmaking-selected-partition/v1'
    assert protocol['leaf_deadline_s'] == 30 and protocol['leaf_address_space_bytes'] == 2 << 30
    case = next(c for c in json.loads((oracle.ROOT / 'docs/audits/2026-09-12-cm-application-evidence/FEATURE-CASES.json').read_bytes())
                if c['id'] == protocol['case'])
    leaves = partition(case, protocol['context'], protocol['selected_split_axes_zero_based'])
    assert len(leaves) == 16 and len(protocol['leaves']) == 16
    for leaf, bound in zip(leaves, protocol['leaves']):
        assert leaf == {k: bound[k] for k in ('id', 'fixed')}
        raw = (protocol_path.parent / bound['path']).read_bytes()
        assert len(raw) == bound['bytes'] and hashlib.sha256(raw).hexdigest() == bound['sha256']
        assert raw == oracle.dimacs(case, leaf['fixed'])
    for item in protocol['inputs']:
        assert hashlib.sha256((oracle.ROOT / item['path']).read_bytes()).hexdigest() == item['sha256']
    oracle_protocol = json.loads((oracle.AUDIT / 'ORACLE-PROTOCOL.json').read_bytes())
    assert protocol['solver_release'] == oracle_protocol['release']
    output.mkdir(parents=True, exist_ok=False)
    oracle.write(output / 'PROTOCOL-VERIFICATION.json', dict(
        protocol_sha256=hashlib.sha256(protocol_path.read_bytes()).hexdigest(), leaves=16,
        cnf_matches_unchanged_exporter=True, counted_axes_disjoint_exhaustive=True))
    binary = oracle.install(output)
    controls = []
    for i, control in enumerate(oracle_protocol['controls']):
        for j, fixed in enumerate(control['contexts']):
            row = oracle.count(binary, control, fixed, output, f'control-{i}-{j}', timeout=5)
            row['expected'] = oracle.exhaustive(control, fixed)
            controls.append(row)
    oracle.write(output / 'CONTROL-RESULTS.json', controls)
    assert all(r['status'] == 'complete' and r['value'] == r['expected'] for r in controls)
    rows = []
    for leaf in leaves:
        row = oracle.count(binary, case, leaf['fixed'], output, f'leaf-{leaf["id"]:02d}', timeout=30)
        row['id'] = leaf['id']
        rows.append(row)
    result = dict(status='refused', leaves=rows, reference=protocol['reference'], total=None)
    if all(r['status'] == 'complete' for r in rows):
        result.update(status='complete', total=str(combine(leaves, rows)))
        result['agrees_with_d4'] = result['total'] == protocol['reference']['exact_value']
        if not result['agrees_with_d4']:
            result['status'] = 'mismatch'
    oracle.write(output / 'RESULTS.json', result)
    print(json.dumps({k: v for k, v in result.items() if k != 'leaves'}))
    return int(result['status'] == 'mismatch')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--protocol', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    raise SystemExit(run(args.protocol, args.output))
