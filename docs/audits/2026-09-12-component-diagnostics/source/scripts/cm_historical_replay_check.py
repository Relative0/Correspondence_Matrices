"""Read-only integrity and runtime preflight for an isolated replay snapshot."""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import platform
import struct
import sys


def check(root,runtime=False):
    root=root.resolve();plan_path=root/'REPLAY-PLAN.json';plan=json.loads(plan_path.read_bytes())
    for row in plan['files']:
        path=(root/row['path']).resolve()
        if not path.is_relative_to(root):raise ValueError('snapshot path escapes root')
        if path.stat().st_size!=row['bytes'] or hashlib.sha256(path.read_bytes()).hexdigest()!=row['sha256']:
            raise ValueError('snapshot drift: '+row['path'])
    for test in plan['tests']:
        relative,*names=test.split('::');path=root/relative
        if hashlib.sha256(path.read_bytes()).hexdigest()!=plan['original_test_hashes'][relative]:
            raise ValueError('original assertion source changed')
        tree=ast.parse(path.read_text(encoding='utf-8-sig'))
        for name in names:
            tree=next((n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef)) and n.name==name),None)
            if tree is None:raise ValueError('original test not present: '+test)
    result=dict(status='snapshot_integrity_verified',files=len(plan['files']),tests=len(plan['tests']),
                plan_sha256=hashlib.sha256(plan_path.read_bytes()).hexdigest(),tests_executed=False)
    if runtime:
        import numpy
        observed=dict(platform=platform.platform(),python=platform.python_version(),numpy=numpy.__version__,bits=struct.calcsize('P')*8)
        result['runtime']=observed
        if observed['python']!='3.13.5' or observed['numpy']!='2.3.2':raise ValueError('recorded Python/NumPy runtime unavailable')
        if plan['kind']=='windows' and (sys.platform!='win32' or observed['bits']!=64 or
                observed['platform']!=plan['runtime']['recorded_platform']):
            raise ValueError('matching recorded Windows runtime unavailable')
        result['runtime_matches_recorded']=True
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('snapshot',type=Path)
    parser.add_argument('--runtime',action='store_true');parser.add_argument('--output',type=Path);args=parser.parse_args()
    result=check(args.snapshot,args.runtime)
    if args.output:
        with args.output.open('x',encoding='utf-8') as stream:json.dump(result,stream,indent=2)
    print(json.dumps(result))
