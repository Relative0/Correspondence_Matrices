"""Small synthetic mechanism probes; these are not benchmark evidence."""
import argparse
import hashlib
import json
from pathlib import Path

from cmbench.comparative.component_counts import count_components
from cmbench.comparative.component_counts_baseline import count_components as baseline

ROOT=Path(__file__).resolve().parents[1]


def probes():
    return {
        'wide_selected':dict(n=40,projected=list(range(40)),clauses=[list(range(1,41))]),
        'unit_chain':dict(n=40,projected=list(range(40)),clauses=[[1]]+[[-v,v+1] for v in range(1,40)]),
        'hidden_coupling':dict(n=3,projected=[0,1],clauses=[[1,3],[2,-3]]),
    }


def run(output):
    rows=[]
    for name,case in probes().items():
        expected,original_stats=baseline(case)
        answer,stats=count_components(case,diagnostics=True)
        assert answer==expected
        assert all(stats[key]==value for key,value in original_stats.items())
        rows.append(dict(name=name,case=case,value=answer,baseline_stats=original_stats,stats=stats))
    source=ROOT/'cmbench/comparative/component_counts.py'
    with output.open('x',encoding='utf-8') as stream:
        json.dump(dict(scope='synthetic development only; no speed/coverage inference',
                       source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),rows=rows),stream,indent=2)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True)
    run(parser.parse_args().output)
