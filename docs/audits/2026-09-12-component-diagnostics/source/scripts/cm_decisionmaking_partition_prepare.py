"""Freeze a selected-variable partition for the one singly checked context."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

from cmbench.comparative.projected_partition import partition

ROOT=Path(__file__).resolve().parents[1]


def prepare(output):
    source=ROOT/'docs/audits/2026-09-12-cm-application-evidence/FEATURE-CASES.json'
    oracle=ROOT/'docs/audits/2026-09-12-cm-count-closures/PUBLIC-RESULTS.json'
    solver_protocol=ROOT/'docs/audits/2026-09-12-cm-application-evidence/ORACLE-PROTOCOL.json'
    case=next(c for c in json.loads(source.read_bytes()) if c['id']=='additional-09')
    context=case['contexts'][7]
    counts=Counter(abs(v)-1 for clause in case['clauses'] for v in clause)
    selected=sorted((v for v in case['projected'] if f'x{v}' not in context),key=lambda v:(-counts[v],v))[:4]
    leaves=partition(case,context,selected)
    expected=next(r for r in json.loads(oracle.read_bytes())['closure_oracle']['entries']
                  if (r['case'],r['context_index'])==('additional-09',7))
    assert expected['context']==context and expected['counters']==['d4']
    output.mkdir(parents=True,exist_ok=False);rows=[]
    for leaf in leaves:
        units=[[int(name[1:])+1 if value else -(int(name[1:])+1)] for name,value in leaf['fixed'].items()]
        clauses=case['clauses']+units
        text=f'c t pmc\np cnf {case["n"]} {len(clauses)}\n'
        text+='c p show '+' '.join(str(v+1) for v in case['projected'])+' 0\n'
        text+=''.join(' '.join(map(str,clause))+' 0\n' for clause in clauses)
        name=f'leaf-{leaf["id"]:02d}.cnf';data=text.encode('ascii');(output/name).write_bytes(data)
        rows.append(dict(leaf,path=name,bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),status='not_run'))
    protocol=dict(schema='cm-decisionmaking-selected-partition/v1',status='prepared_not_executed',
        case='additional-09',context_index=7,context=context,selected_split_axes_zero_based=selected,
        reasoning='Four high-occurrence counted axes are fixed per leaf to reduce residual search. The 16 projected cubes are disjoint and exhaustive; only complete leaf counts may be added.',
        evidence_scope='Deterministic preparation on exposed input; no measured gain or expected completion rate.',
        method='independent Ganak integer projected counting on each leaf; --prob 0 --mode 0 --fast',
        solver_release=json.loads(solver_protocol.read_bytes())['release'],
        leaf_deadline_s=30,leaf_address_space_bytes=2<<30,maximum_solver_seconds=480,
        failure_policy='Retain all leaves; no total if any leaf refuses, fails, times out, or is missing.',
        reference=expected,paid_execution_authorized=False,leaves=rows,
        inputs=[dict(path=p.relative_to(ROOT).as_posix(),sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in (source,oracle,solver_protocol,ROOT/'scripts/cm_application_oracle.py')])
    with (output/'PROTOCOL.json').open('x',encoding='utf-8') as stream:json.dump(protocol,stream,indent=2)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True)
    prepare(parser.parse_args().output)
