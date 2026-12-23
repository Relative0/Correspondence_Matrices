"""Restore newly unblocked packages from existing hash-bound blobs and source."""
import argparse
import ast
import json
from pathlib import Path
import zipfile

from scripts.cm_component_diagnostics_study import local_import_closure
from scripts.cm_historical_replay_prepare import digest, safe_path, variants, write_new, json_new

ROOT = Path(__file__).resolve().parents[1]
RETAINED = ROOT.parents[1]
AUDIT = RETAINED / 'docs/audits/2026-09-12-cm-component-execution'
PRIOR = ROOT / 'docs/audits/2026-09-12-component-diagnostics/historical'
MISSING = '4b80a27fa4de67bf35fb13d76ea9d6cd679bfb6dafc8b554741f4987c49bcbdc'
PREFIX = 'docs/recognition/'
GROUPS = {
    'architecture-package': ('architecture_comparison_execution_retry_20260903',
        'tests/test_cm_architecture_comparison_package.py::test_generated_package_is_exactly_bound_and_non_authorizing'),
    'cross-machine-package': ('architecture_query_ladder_cross_machine_execution_20260904',
        'tests/test_cm_architecture_query_ladder_cross_machine_package.py::test_cross_machine_package_is_source_exact_and_non_authorizing'),
    'retry-package': ('architecture_query_ladder_followup_retry_002_execution_20260904',
        'tests/test_cm_architecture_query_ladder_retry_002_package.py::test_retry_package_is_source_exact_and_non_authorizing'),
    'original-ladder-package': ('architecture_query_ladder_followup_execution_20260903',
        'tests/test_cm_architecture_query_ladder_package.py::test_attempt_001_package_is_internally_bound_and_now_historical'),
}
EXPECTED_DRIFT = {'cmbench/comparative/architecture_query_ladder_followup.py',
                  'cmbench/comparative/architecture_query_ladder_freeze.py',
                  'scripts/crse_verify_architecture_query_ladder_campaign.py'}
REPLAY_GROUPS = {
    'c38-replay': (['c38'], ['tests/test_c38_linux_replication.py::test_c38_on_pod_verification_replays_byte_identically']),
    'ladder-freeze-replay': (['architecture'], ['tests/test_cm_architecture_query_ladder_followup.py::test_followup_freeze_preserves_parent_cases_and_counterbalance']),
    'portfolio-replay': (['portfolio', 'prior_reassessment', 'reassessment'], [
        'tests/test_cm_comparative_native_portfolio.py::test_retained_native_portfolio_artifact_replays_read_only',
        'tests/test_native_portfolio_reassessment.py::test_native_portfolio_closure_stops_training_and_prospective_use']),
}


def retained(relative):
    for root in (RETAINED, ROOT):
        path = safe_path(root, relative)
        if path.is_file():
            return path.read_bytes()
    raise ValueError('missing retained file: ' + relative)


def exact(row):
    sha = row['sha256']
    candidates = [AUDIT / 'recovered/bitset_backend.py'] if sha == MISSING else [PRIOR / 'blobs' / sha, AUDIT / 'recovered/blobs' / sha]
    for path in candidates:
        if path.is_file():
            data = path.read_bytes()
            if digest(data) == sha and ('bytes' not in row or len(data) == row['bytes']):
                return data
    for root in (RETAINED, ROOT):
        path = safe_path(root, row['path'])
        if path.is_file():
            for mode, data in variants(path.read_bytes(), row['path']):
                if digest(data) == sha and ('bytes' not in row or len(data) == row['bytes']):
                    return data
    raise ValueError('exact historical input unavailable: ' + row['path'] + ' ' + sha)


def build(kind, output):
    directory, test = GROUPS[kind]
    manifest_path = PREFIX + directory + '/UPLOAD_MANIFEST.json'
    manifest = json.loads(retained(manifest_path))
    data = {}
    origins = {}
    for row in manifest['files']:
        relative = row['source']
        if kind == 'original-ladder-package' and relative in EXPECTED_DRIFT:
            payload = (ROOT / relative).read_bytes()
            assert digest(payload) != row['sha256']
            origins[relative] = 'intentional_drift_expected_by_unchanged_test'
        else:
            payload = exact(dict(row, path=relative))
            origins[relative] = 'independently_hash_bound_restoration'
        data[relative] = payload
    for path in (RETAINED / PREFIX / directory).iterdir():
        if path.is_file() and path.suffix in ('.json', '.md', '.py', '.txt'):
            relative = path.relative_to(RETAINED).as_posix()
            if relative not in data:
                data[relative] = path.read_bytes()
    # Asserted predecessor metadata, without fetching or replaying old workloads.
    for relative in ['docs/recognition/architecture_comparison_freeze_20260903/FREEZE.json',
        'docs/recognition/architecture_query_ladder_followup_freeze_20260903/FREEZE.json',
        'docs/recognition/architecture_query_ladder_followup_retry_002_freeze_20260904/FREEZE.json',
        'docs/recognition/architecture_query_ladder_followup_execution_20260903/ATTEMPT_001_STATUS.json']:
        data.setdefault(relative, retained(relative))
    for relative in local_import_closure([test.split('::')[0], 'tests/conftest.py']):
        data.setdefault(relative, (ROOT / relative).read_bytes())
    output.mkdir(parents=True, exist_ok=False)
    rows = []
    for relative, payload in sorted(data.items()):
        write_new(safe_path(output, relative), payload)
        rows.append(dict(path=relative, bytes=len(payload), sha256=digest(payload),
                         origin=origins.get(relative, 'retained_dependency_or_original_test')))
    plan = dict(schema='cm-isolated-historical-replay/v1', kind=kind, tests=[test], files=rows,
        status='prepared_not_executed', scope='Historical source/package replay with unchanged assertions',
        original_test_hashes={test.split('::')[0]: digest((ROOT / test.split('::')[0]).read_bytes())},
        command=['python', '-X', 'utf8', '-B', '-m', 'pytest', '-q', '-p', 'no:cacheprovider', test],
        runtime=dict(python='3.13.5', numpy='2.3.2'), published_evidence_changed=False)
    json_new(output / 'REPLAY-PLAN.json', plan)
    return plan


def build_replay(kind, output):
    groups, tests = REPLAY_GROUPS[kind]
    inventory = json.loads((PRIOR / 'PREPARATION.json').read_bytes())
    # The sealed Windows preparation already holds the original datasets and
    # static verifier dependencies. This is a new snapshot with explicit overlays.
    with zipfile.ZipFile(PRIOR.parent / 'windows-replay.zip') as archive:
        data = {name: archive.read(name) for name in archive.namelist() if name != 'REPLAY-PLAN.json'}
    origins = {}
    for group_name in groups:
        group = inventory['groups'][group_name]
        data[group['path']] = (PRIOR / 'manifests' / (group_name + '.json')).read_bytes()
        for row in group['rows']:
            payload = exact(row)
            relative = row['path']
            if relative in origins and data[relative] != payload:
                raise ValueError('conflicting historical bindings: ' + relative)
            data[relative] = payload
            origins[relative] = 'independently_hash_bound_restoration'
    pending = list(local_import_closure([t.split('::')[0] for t in tests] + ['tests/conftest.py']))
    scanned = set()
    while pending:
        relative = pending.pop()
        if relative in scanned:
            continue
        scanned.add(relative)
        data.setdefault(relative, (ROOT / relative).read_bytes())
        if not relative.endswith('.py'):
            continue
        tree = ast.parse(data[relative].decode('utf-8-sig'))
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value.startswith(('docs/', 'scripts/', 'cmbench/', 'native/')):
                try:
                    path = safe_path(ROOT, node.value)
                except (ValueError, OSError):
                    continue
                if path.is_file():
                    data.setdefault(node.value, retained(node.value))
                    if node.value.endswith('.py'):
                        pending.extend(local_import_closure([node.value]))
    extras = []
    if kind == 'c38-replay':
        folder = ROOT / 'docs/recognition/c38_linux_confirmation/runpod-c38-linux-execute-002/evidence/run-output'
        extras.extend(p.relative_to(ROOT).as_posix() for p in folder.rglob('*') if p.is_file())
    if kind == 'ladder-freeze-replay':
        extras.extend(['docs/recognition/architecture_comparison_execution_retry_20260903/ANALYSIS.json',
                       'scripts/crse_verify_architecture_query_ladder_campaign.py'])
    for relative in extras:
        data.setdefault(relative, retained(relative))
    # Assertion files are always the unchanged published tests, even when a
    # historical manifest happens to bind a different test source.
    for test in tests:
        relative = test.split('::')[0]
        original = (ROOT / relative).read_bytes()
        if relative in origins and data[relative] != original:
            raise ValueError('historical binding conflicts with unchanged test: ' + relative)
        data[relative] = original
    output.mkdir(parents=True, exist_ok=False)
    rows = []
    for relative, payload in sorted(data.items()):
        write_new(safe_path(output, relative), payload)
        rows.append(dict(path=relative, bytes=len(payload), sha256=digest(payload),
                         origin=origins.get(relative, 'retained_dependency_or_original_test')))
    plan = dict(schema='cm-isolated-historical-replay/v1', kind=kind, tests=tests, files=rows,
        status='prepared_not_executed', scope='Historical source/artifact replay with unchanged assertions',
        original_test_hashes={t.split('::')[0]: digest((ROOT / t.split('::')[0]).read_bytes()) for t in tests},
        command=['python', '-X', 'utf8', '-B', '-m', 'pytest', '-q', '-p', 'no:cacheprovider', *tests],
        runtime=dict(python='3.13.5', numpy='2.3.2', recorded_interpreter_path_required=kind == 'portfolio-replay'),
        published_evidence_changed=False)
    json_new(output / 'REPLAY-PLAN.json', plan)
    return plan


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('kind', choices=[*GROUPS, *REPLAY_GROUPS])
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    plan = (build if args.kind in GROUPS else build_replay)(args.kind, args.output)
    print(json.dumps(dict(kind=args.kind, files=len(plan['files']), tests=plan['tests'])))
