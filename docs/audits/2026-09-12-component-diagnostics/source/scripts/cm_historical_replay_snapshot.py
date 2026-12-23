"""Assemble isolated replay snapshots; never replace a source or old receipt."""
import argparse
import ast
import json
from pathlib import Path

from scripts.cm_component_diagnostics_study import local_import_closure
from scripts.cm_historical_replay_prepare import (ROOT,AUDIT,OLD,MANIFESTS,digest,
    safe_path,find_exact,write_new,json_new)

HIST=AUDIT/'historical'
DRIFT_TESTS={
    'corpus':'tests/test_cm_runpod_corpus_offline.py::test_historical_upload_manifest_is_immutable_and_live_source_drift_is_explicit',
    'native_v6':'tests/test_cm_comparative_native_transport.py::ComparativeNativeTransportTests::test_historical_v6_manifest_is_immutable_and_live_source_drift_is_explicit',
    'linux':'tests/test_linux_one_pass_confirmation.py::test_historical_linux_manifest_is_immutable_and_live_source_drift_is_explicit',
}
H6_TEST='tests/test_cm_comparative_h6_representation_estimator_candidate.py::test_candidate_freeze_is_deterministic_and_blind_to_memory_values'


def nodeid(recorded):
    module,test=recorded.split('::',1)
    parts=module.split('.')
    if len(parts)==3:return '/'.join(parts[:2])+'.py::'+parts[2]+'::'+test
    return '/'.join(parts)+'.py::'+test


def prepare(kind,output,retained_root):
    inventory=json.loads((HIST/'PREPARATION.json').read_bytes())
    group=inventory['groups'].get(kind)
    if kind=='windows':
        tests=[nodeid(r['test']) for r in inventory['historical_test_ids'] if r['category']=='Windows native binary on Linux']
    else:tests=[H6_TEST if kind=='h6' else DRIFT_TESTS[kind]]
    paths=set(local_import_closure([t.split('::')[0] for t in tests]+['tests/conftest.py']))
    # These three drift checks load their recorded controller modules by path.
    if kind in ('corpus','native_v6'):
        directories=[ROOT/OLD,ROOT/OLD/'../runpod-authorized-20260827-213104']
        for directory in directories:
            for path in directory.resolve().iterdir():
                if path.is_file() and path.suffix in ('.py','.json','.md','.txt'):
                    paths.add(path.relative_to(ROOT).as_posix())
        paths.update(local_import_closure([p for p in paths if p.endswith('.py')]))
    # Add existing, explicitly named static data paths from the implicated modules.
    pending=[p for p in paths if p.endswith('.py')];scanned=set()
    while pending:
        relative=pending.pop()
        if relative in scanned:continue
        scanned.add(relative)
        tree=ast.parse((ROOT/relative).read_text(encoding='utf-8-sig'))
        for node in ast.walk(tree):
            if isinstance(node,ast.Constant) and isinstance(node.value,str) and node.value.startswith(('docs/','deliverables_n22_24/','scripts/','cmbench/','native/')):
                try:path=safe_path(ROOT,node.value)
                except (ValueError,OSError):continue
                if path.is_file():
                    paths.add(node.value)
                    if node.value.endswith('.py'):
                        additions=local_import_closure([node.value])
                        paths.update(additions);pending.extend(p for p in additions if p not in scanned)
    if group:
        paths.add(MANIFESTS[kind])
        paths.update(r['path'] for r in group['rows'])
    if kind in ('h6','windows'):
        paths.update([
            'docs/recognition/architecture_comparison_freeze_20260903/FREEZE.json',
            'docs/recognition/architecture_comparison_execution_retry_20260903/ORACLES.json',
        ])
    overlays={}
    if group:
        extra=json.loads((HIST/'H6-GIT-RECOVERY.json').read_bytes())['rows'] if kind=='h6' else []
        available={r['path']:r for r in group['rows'] if r['status']=='recovered'}
        available.update({r['path']:r for r in extra})
        for relative,row in available.items():overlays[relative]=(HIST/'blobs'/row['sha256']).read_bytes()
        missing=[r['path'] for r in group['rows'] if r['path'] not in available]
        if kind=='h6' and missing:raise ValueError('H6 closure remains incomplete')
    # Original DLLs and dataset identities come from retained independent bindings.
    identities=[]
    if kind in ('h6','windows'):
        parent=json.loads((ROOT/'docs/recognition/architecture_comparison_freeze_20260903/FREEZE.json').read_bytes())
        identities.extend(parent['observed_regression_bindings'].values())
        if kind=='windows':
            for name in ('native_development','h6'):
                identities.extend(r for r in inventory['groups'][name]['rows'] if r['path'].endswith('.dll'))
        for binding in identities:
            data,origin=find_exact(binding,[ROOT,retained_root])
            if data is None:raise ValueError('original input missing: '+binding['path'])
            overlays[binding['path']]=data;paths.add(binding['path'])
    output.mkdir(parents=True,exist_ok=False);records=[]
    for relative in sorted(paths):
        source=next((safe_path(root,relative) for root in (ROOT,retained_root) if safe_path(root,relative).is_file()),None)
        if relative in overlays:data=overlays[relative];origin='independently_hash_bound_restoration'
        elif source is not None:data=source.read_bytes();origin='published_baseline_or_retained_dependency'
        else:raise ValueError('snapshot dependency missing: '+relative)
        target=safe_path(output,relative);write_new(target,data)
        records.append(dict(path=relative,bytes=len(data),sha256=digest(data),origin=origin))
    plan=dict(schema='cm-isolated-historical-replay/v1',kind=kind,tests=tests,files=records,
        status='prepared_not_executed',published_evidence_changed=False,
        scope=('Published-code Windows regression with original native DLLs and inputs; not a full historical source snapshot'
               if kind=='windows' else 'Historical source replay with unchanged assertions'),
        original_test_hashes={t.split('::')[0]:digest((ROOT/t.split('::')[0]).read_bytes()) for t in tests},
        command=['python','-X','utf8','-B','-m','pytest','-q','-p','no:cacheprovider',*tests],
        runtime=(dict(os='Windows x64',recorded_platform='Windows-10-10.0.19045-SP0',
                      python='3.13.5',numpy='2.3.2',remote_runner_required=True,paid_execution_authorized=False)
                 if kind=='windows' else dict(python='3.13.5',numpy='2.3.2',local_short_checks_only=True)))
    json_new(output/'REPLAY-PLAN.json',plan)
    return plan


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('kind',choices=('h6','windows',*DRIFT_TESTS))
    parser.add_argument('--output',required=True,type=Path);parser.add_argument('--retained-root',required=True,type=Path)
    args=parser.parse_args();plan=prepare(args.kind,args.output.resolve(),args.retained_root.resolve())
    print(json.dumps(dict(kind=plan['kind'],files=len(plan['files']),tests=plan['tests'])))
