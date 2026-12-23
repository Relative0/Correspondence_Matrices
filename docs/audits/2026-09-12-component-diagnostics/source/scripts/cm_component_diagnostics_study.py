"""Offline freeze and bounded Linux paired replay of the 15 exposed cases."""
import argparse
import gc
import hashlib
import importlib.util
import json
from pathlib import Path
import platform
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
AUDIT=ROOT/'docs/audits/2026-09-12-component-diagnostics'
METHODS=('original','instrumented_reference','candidate','candidate_diagnostics')
INPUTS={
    'feature':'docs/audits/2026-09-12-cm-application-evidence/FEATURE-CASES.json',
    'independent':'docs/audits/2026-09-12-cm-evidence-frontiers/INDEPENDENT-CASES.json',
    'oracle':'docs/audits/2026-09-12-cm-count-closures/PUBLIC-RESULTS.json',
}
LIMITS=dict(max_vars=16384,max_clauses=65536,max_literals=1048576,max_nodes=100000,
            max_work=20000000,max_depth=200,max_cache_entries=5000,max_cache_literals=1000000)


def read(path):return json.loads(path.read_text(encoding='utf-8'))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path,value):
    with path.open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(value,stream,indent=2,sort_keys=True);stream.write('\n')


def local_import_closure(paths):
    """Bind static local imports, including package initializers."""
    import ast
    pending=list(paths);seen=set()
    while pending:
        relative=pending.pop()
        if relative in seen:continue
        seen.add(relative);path=ROOT/relative
        for parent in path.relative_to(ROOT).parents:
            init=parent/'__init__.py'
            if (ROOT/init).is_file() and init.as_posix() not in seen:pending.append(init.as_posix())
        tree=ast.parse(path.read_text(encoding='utf-8-sig'))
        for node in ast.walk(tree):
            names=[]
            if isinstance(node,ast.Import):names=[a.name for a in node.names]
            if isinstance(node,ast.ImportFrom):
                base=relative.split('/')[:-1]
                if node.level:
                    base=base[:len(base)-node.level+1]
                    module='.'.join(base+([node.module] if node.module else []))
                else:module=node.module or ''
                names=[module]+[module+'.'+a.name for a in node.names]
            for name in names:
                for candidate in (name.replace('.','/')+'.py',name.replace('.','/')+'/__init__.py'):
                    if (ROOT/candidate).is_file() and candidate not in seen:pending.append(candidate)
                    sibling=(Path(relative).parent/candidate).as_posix()
                    if (ROOT/sibling).is_file() and sibling not in seen:pending.append(sibling)
    return sorted(seen)


def freeze(output):
    paths=local_import_closure([
        'scripts/cm_component_diagnostics_study.py','cmbench/comparative/component_counts.py',
        'cmbench/comparative/component_counts_baseline.py',
        'docs/audits/2026-09-12-component-diagnostics/instrumented_reference.py',
        'tests/test_component_counts.py','tests/test_component_diagnostics_protocol.py',
        'tests/test_projected_partition.py','tests/conftest.py',
    ])
    paths+=list(INPUTS.values())
    cases=[]
    oracle={(r['kind'],r['case'],r['context_index']):r for r in read(ROOT/INPUTS['oracle'])['closure_oracle']['entries']}
    for kind in ('feature','independent'):
        for case in read(ROOT/INPUTS[kind]):
            assert len(case['contexts'])==8
            checks=[]
            for i,context in enumerate(case['contexts']):
                row=oracle[kind,case['id'],i]
                assert row['context']==context
                checks.append(dict(value=row['exact_value'],counters=row['counters'],
                                   independently_cross_checked=row['independently_cross_checked']))
            cases.append(dict(kind=kind,id=case['id'],expected=checks))
    assert len(cases)==15
    schedule=[]
    for ci,case in enumerate(cases):
        for repeat in range(3):
            # Rotate the added diagnostic arms across case/repeat positions.
            order=METHODS[(ci+repeat)%4:]+METHODS[:(ci+repeat)%4]
            if repeat%2:order=order[::-1]
            for method in order:schedule.append(dict(kind=case['kind'],case=case['id'],repeat=repeat,method=method))
    protocol=dict(schema='cm-component-diagnostics-paired/v1',base_commit='f2178bd4e2f5e76e4857527c5ca809d65e044273',
        status='frozen_not_executed',paid_execution_authorized=False,production_default_changed=False,
        interpretation='Reused exposed cases; development comparison, not independent prospective validation.',
        change='single-pass clause conditioning only; original work accounting retained',
        controls='original bytes; diagnostic pre-optimization; candidate diagnostics off/on',
        work_accounting='original-conservative-v1; actual visit counts are diagnostics, not admission units',
        worker_deadline_s=15,worker_address_space_bytes=2<<30,limits=LIMITS,
        repetitions=3,contexts_per_case=8,warm_replays=1,maximum_worker_seconds=2700,
        timing='setup + sum of cold query calls + cleanup; journal IO excluded from this sum, included in parent wall time/deadline',
        reporting='Retain every cell and every completed cold/warm query, refusals, failures and timeouts. Compare wall time and RSS on this host only. No refusal is zero time.',
        unconfirmed_context='additional-09 context 7 still has only d4; agreement with it is not a certificate',
        cases=cases,schedule=schedule,
        files=[dict(path=p,bytes=(ROOT/p).stat().st_size,sha256=sha(ROOT/p)) for p in sorted(set(paths))])
    write(output,protocol)
    return protocol


def validate(protocol):
    if protocol['schema']!='cm-component-diagnostics-paired/v1':raise ValueError('protocol schema')
    if protocol['limits']!=LIMITS or protocol['worker_deadline_s']!=15 or protocol['worker_address_space_bytes']!=2<<30:
        raise ValueError('resource protocol drift')
    if len(protocol['schedule'])!=180 or len(protocol['cases'])!=15:raise ValueError('incomplete schedule')
    expected={(c['kind'],c['id'],r,m) for c in protocol['cases'] for r in range(3) for m in METHODS}
    actual=[(r['kind'],r['case'],r['repeat'],r['method']) for r in protocol['schedule']]
    if len(set(actual))!=180 or set(actual)!=expected:raise ValueError('schedule identity')
    for row in protocol['files']:
        path=(ROOT/row['path']).resolve()
        if not path.is_relative_to(ROOT) or path.stat().st_size!=row['bytes'] or sha(path)!=row['sha256']:
            raise ValueError('frozen file drift: '+row['path'])
    for case in protocol['cases']:
        source=next(c for c in read(ROOT/INPUTS[case['kind']]) if c['id']==case['id'])
        if len(source['contexts'])!=8 or len(case['expected'])!=8:raise ValueError('context cardinality')
        oracle=read(ROOT/INPUTS['oracle'])['closure_oracle']['entries']
        for i,expected in enumerate(case['expected']):
            row=next(r for r in oracle if (r['kind'],r['case'],r['context_index'])==(case['kind'],case['id'],i))
            if row['context']!=source['contexts'][i] or expected!=dict(value=row['exact_value'],
                counters=row['counters'],independently_cross_checked=row['independently_cross_checked']):
                raise ValueError('oracle binding drift')


def counter(method):
    if method=='original':
        from cmbench.comparative.component_counts_baseline import count_components
    elif method=='instrumented_reference':
        spec=importlib.util.spec_from_file_location('cm_diagnostic_reference',AUDIT/'instrumented_reference.py')
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        return lambda case,fixed:module.count_components(case,fixed,diagnostics=True,**LIMITS)
    else:
        from cmbench.comparative.component_counts import count_components
        return lambda case,fixed:count_components(case,fixed,diagnostics=method=='candidate_diagnostics',**LIMITS)
    return lambda case,fixed:count_components(case,fixed,**LIMITS)


def journal(path,value):
    with path.open('a',encoding='utf-8',newline='\n') as stream:
        stream.write(json.dumps(value,sort_keys=True)+'\n');stream.flush()


def worker(protocol,index,output):
    import resource
    from cmbench.backends.bucket_counts import CountPlanLimit
    resource.setrlimit(resource.RLIMIT_AS,(2<<30,2<<30));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    cell=protocol['schedule'][index]
    case=next(c for c in read(ROOT/INPUTS[cell['kind']]) if c['id']==cell['case'])
    checks=next(c['expected'] for c in protocol['cases'] if c['id']==cell['case'] and c['kind']==cell['kind'])
    start=time.perf_counter_ns();query=counter(cell['method']);setup=time.perf_counter_ns()-start
    times={'cold':0,'warm':0};result=dict(status='complete',setup_ns=setup)
    progress=output.with_suffix('.jsonl');values=[]
    try:
        for phase in ('cold','warm'):
            for i,fixed in enumerate(case['contexts']):
                journal(progress,dict(status='started',phase=phase,context_index=i))
                start=time.perf_counter_ns()
                try:value,stats=query(case,fixed)
                except CountPlanLimit as exc:
                    journal(progress,dict(status='refused',phase=phase,context_index=i,reason=str(exc),
                                          elapsed_ns=time.perf_counter_ns()-start,stats=getattr(exc,'stats',None)))
                    raise
                elapsed=time.perf_counter_ns()-start;times[phase]+=elapsed
                matches=str(value)==checks[i]['value']
                journal(progress,dict(status='complete' if matches else 'mismatch',phase=phase,context_index=i,
                                      value=str(value),expected=checks[i],elapsed_ns=elapsed,stats=stats))
                if not matches:raise ValueError('independent count disagreement')
                if phase=='cold':values.append(str(value))
    except CountPlanLimit as exc:result.update(status='refused',reason=str(exc))
    except Exception as exc:result.update(status='failed',reason=f'{type(exc).__name__}: {exc}')
    start=time.perf_counter_ns();del query;gc.collect();cleanup=time.perf_counter_ns()-start
    result.update(query_ns=times['cold'],warm_ns=times['warm'],cleanup_ns=cleanup,
                  values=values,peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024)
    if result['status']=='complete':result['total_ns']=setup+times['cold']+cleanup
    write(output,result)


def run(protocol_path,output):
    if sys.platform!='linux':raise RuntimeError('Linux RLIMIT_AS required; prepare locally, execute remotely')
    protocol=read(protocol_path);validate(protocol)
    output.mkdir(parents=True,exist_ok=False);rows=[]
    write(output/'RUNTIME.json',dict(platform=platform.platform(),python=sys.version,protocol_sha256=sha(protocol_path)))
    for index,cell in enumerate(protocol['schedule']):
        destination=output/f'{index:03d}.json';start=time.perf_counter_ns()
        with destination.with_suffix('.log').open('xb') as stream:
            try:
                child=subprocess.run([sys.executable,'-X','utf8','-B','-m','scripts.cm_component_diagnostics_study',
                    'worker','--protocol',str(protocol_path.resolve()),'--index',str(index),'--output',str(destination.resolve())],
                    cwd=ROOT,stdout=stream,stderr=subprocess.STDOUT,timeout=protocol['worker_deadline_s'])
                result=read(destination) if child.returncode==0 and destination.exists() else dict(status='failed',exit_code=child.returncode)
            except subprocess.TimeoutExpired:result=dict(status='timeout',limit_s=15)
        rows.append(dict(cell,**result,parent_wall_ns=time.perf_counter_ns()-start))
        journal(output/'CELLS.jsonl',rows[-1])
    validate(protocol)
    write(output/'RESULTS.json',rows)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=('freeze','validate','worker','run'))
    parser.add_argument('--protocol',type=Path,default=AUDIT/'PAIRED-PROTOCOL.json')
    parser.add_argument('--output',type=Path);parser.add_argument('--index',type=int);args=parser.parse_args()
    if args.action=='freeze':freeze(args.output or args.protocol)
    elif args.action=='validate':validate(read(args.protocol));print('frozen inputs verified')
    elif args.action=='worker':worker(read(args.protocol),args.index,args.output)
    else:run(args.protocol,args.output)
