"""Bounded remote Windows replay of the one pending reassessment assertion."""
import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import sys

from scripts.cm_historical_replay_check import check
from scripts import cm_process_supervisor as supervisor

ROOT = Path(__file__).resolve().parents[1]
TEST = 'tests/test_native_portfolio_reassessment.py::test_native_portfolio_closure_stops_training_and_prospective_use'


def preflight():
    if sys.platform != 'win32':
        raise RuntimeError('matching remote Windows runtime required')
    result = check(ROOT, runtime=True)
    if result['runtime']['platform'] != 'Windows-10-10.0.19045-SP0':
        raise RuntimeError('recorded Windows build required')
    plan = json.loads((ROOT / 'REPLAY-PLAN.json').read_bytes())
    if TEST not in plan['tests']:
        raise ValueError('original reassessment assertion is not bound')
    manifest = json.loads((ROOT / 'docs/recognition/runs/native-portfolio-development-20260903-001/manifest.json').read_bytes())
    identity = manifest['interpreter']
    path = Path(identity['path'])
    if not path.is_file() or path.stat().st_size != identity['bytes'] or hashlib.sha256(path.read_bytes()).hexdigest() != identity['sha256']:
        raise RuntimeError('exact interpreter executable unavailable at recorded path')
    result['recorded_interpreter_identity_verified'] = True
    return result


def execute(output):
    identity = preflight()
    output = output.resolve()
    if output.is_relative_to(ROOT):
        raise ValueError('evidence must be outside the snapshot')
    output.mkdir(parents=True, exist_ok=False)
    command = [sys.executable, '-X', 'utf8', '-B', '-m', 'pytest', '-vv', '-s', '-p', 'no:cacheprovider',
               '--basetemp=' + str(output / 'temp'), '--junitxml=' + str(output / 'test.xml'), TEST]
    result = asdict(supervisor.run(command, cwd=ROOT, limits=supervisor.Limits(
        timeout_seconds=60, memory_bytes=2 << 30, processes=32, stdout_bytes=1 << 20, stderr_bytes=1 << 20)))
    for name in ('stdout', 'stderr'):
        with (output / (name + '.log')).open('xb') as stream:
            stream.write(result.pop(name))
    preflight()
    result.update(preflight=identity, command=command, test=TEST)
    with (output / 'RESULT.json').open('x', encoding='utf-8') as stream:
        json.dump(result, stream, indent=2, sort_keys=True)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--execute', action='store_true')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.execute:
        if args.output is None:
            parser.error('--execute requires --output')
        result = execute(args.output)
        print(json.dumps(dict(status=result['status'], reason=result['reason'])))
        raise SystemExit(int(result['status'] != 'ok'))
    print(json.dumps(preflight()))
