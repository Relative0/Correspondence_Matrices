"""Replay admission and continuation controls; no historical workload executes."""
import json

import pytest

from scripts import cm_historical_windows_run as runner


def snapshot(tmp_path, monkeypatch):
    root = tmp_path / 'snapshot'
    root.mkdir()
    plan = dict(kind='windows', scope='control', tests=[f'tests/test_original.py::test_{i}' for i in range(9)])
    (root / 'REPLAY-PLAN.json').write_text(json.dumps(plan))
    monkeypatch.setattr(runner, 'check', lambda *a, **k: dict(runtime={'control': True}))
    return root


def test_missing_runtime_refuses_before_process_launch(tmp_path, monkeypatch):
    def refuse(*args, **kwargs):
        raise ValueError('recorded runtime unavailable')
    monkeypatch.setattr(runner, 'check', refuse)
    monkeypatch.setattr(runner.supervisor, 'run', lambda *a, **k: pytest.fail('must not launch'))
    with pytest.raises(ValueError, match='runtime unavailable'):
        runner.execute(tmp_path, tmp_path / 'output')
    assert not (tmp_path / 'output').exists()


def test_refusals_remain_visible_and_later_tests_run(tmp_path, monkeypatch):
    root = snapshot(tmp_path, monkeypatch)
    calls = []
    def run(command, **kwargs):
        calls.append(command[-1])
        return runner.supervisor.Result('timeout' if len(calls) == 1 else 'ok', 'control',
            resources=dict(cleanup_verified=True), stdout=b'partial or complete assertion output')
    monkeypatch.setattr(runner.supervisor, 'run', run)
    result = runner.execute(root, tmp_path / 'evidence')
    assert len(calls) == len(result['tests']) == 9
    assert not result['all_passed']
    assert result['tests'][0]['status'] == 'timeout'
    assert (tmp_path / 'evidence/test-00.stdout.log').read_bytes().startswith(b'partial')


def test_uncertain_cleanup_stops_further_launches(tmp_path, monkeypatch):
    root = snapshot(tmp_path, monkeypatch)
    calls = []
    def run(command, **kwargs):
        calls.append(command)
        return runner.supervisor.Result('error', 'cleanup_or_streams_unverified',
                                        resources=dict(cleanup_verified=False))
    monkeypatch.setattr(runner.supervisor, 'run', run)
    result = runner.execute(root, tmp_path / 'evidence')
    assert len(calls) == 1
    assert len(result['tests']) == 9
    assert all(r['status'] == 'not_run' for r in result['tests'][1:])
