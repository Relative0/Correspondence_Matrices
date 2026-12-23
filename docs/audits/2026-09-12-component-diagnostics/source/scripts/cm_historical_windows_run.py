"""Run the nine frozen native test IDs on a matching remote Windows host.

Default invocation performs read-only preflight. Execution uses the existing
Windows Job Object supervisor without changing its 60-second maximum per ID.
These bounded test results are not native performance measurements.
"""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
import sys
import time

from scripts.cm_historical_replay_check import check
from scripts import cm_process_supervisor as supervisor

ROOT = Path(__file__).resolve().parents[1]


def write(path, value):
    with path.open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, indent=2, sort_keys=True)
        stream.write('\n')


def execute(root, output):
    root, output = root.resolve(), output.resolve()
    integrity = check(root, runtime=True)
    plan = json.loads((root / 'REPLAY-PLAN.json').read_bytes())
    if plan['kind'] != 'windows' or len(plan['tests']) != 9 or len(set(plan['tests'])) != 9:
        raise ValueError('nine original Windows test IDs required')
    if output.is_relative_to(root):
        raise ValueError('replay evidence must be outside the frozen snapshot')
    output.mkdir(parents=True, exist_ok=False)
    write(output / 'PREFLIGHT.json', integrity)
    started = time.monotonic()
    rows = []
    for index, test in enumerate(plan['tests']):
        remaining = 1800 - (time.monotonic() - started)
        if remaining < 10:
            rows.append(dict(test=test, status='not_run', reason='aggregate_deadline'))
            continue
        # Retain the existing supervisor's limits, including descendant cleanup.
        limits = supervisor.Limits(timeout_seconds=min(60, remaining - 8), memory_bytes=2 << 30,
                                   processes=32, stdout_bytes=1 << 20, stderr_bytes=1 << 20)
        command = [sys.executable, '-X', 'utf8', '-B', '-m', 'pytest', '-vv', '-s',
                   '-p', 'no:cacheprovider', '--basetemp=' + str(output / f'temp-{index:02d}'),
                   '--junitxml=' + str(output / f'test-{index:02d}.xml'), test]
        result = supervisor.run(command, cwd=root, limits=limits)
        row = asdict(result)
        for stream in ('stdout', 'stderr'):
            with (output / f'test-{index:02d}.{stream}.log').open('xb') as handle:
                handle.write(row.pop(stream))
        row.update(test=test, command=command, limits=asdict(limits))
        write(output / f'test-{index:02d}.json', row)
        rows.append(row)
        if not result.resources.get('cleanup_verified'):
            rows.extend(dict(test=pending, status='not_run', reason='prior_cleanup_unverified')
                        for pending in plan['tests'][index+1:])
            break
    check(root, runtime=True)
    result = dict(scope=plan['scope'], runtime=integrity['runtime'], tests=rows,
                  elapsed_s=time.monotonic() - started, all_passed=all(r['status'] == 'ok' for r in rows),
                  per_test_deadline_s=60, aggregate_admission_deadline_s=1800,
                  memory_metric='2 GiB aggregate job committed memory; not RSS',
                  performance_claims=False)
    write(output / 'RESULTS.json', result)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--execute', action='store_true')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.execute:
        if args.output is None:
            parser.error('--execute requires --output outside the snapshot')
        result = execute(ROOT, args.output)
        print(json.dumps(dict(all_passed=result['all_passed'], elapsed_s=result['elapsed_s'])))
        raise SystemExit(int(not result['all_passed']))
    print(json.dumps(check(ROOT, runtime=True)))
