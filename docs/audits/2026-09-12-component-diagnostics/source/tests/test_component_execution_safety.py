"""Offline controls for paid execution admission and immutable extraction."""
import importlib.util
import io
import json
from pathlib import Path
import zipfile

import pytest


ROOT = Path(__file__).resolve().parents[3]


def module(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / 'scripts' / (name + '.py'))
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def campaign(tmp_path):
    controller = module('runpod_component_diagnostics_controller_v2')
    controller.AUDIT = tmp_path
    (tmp_path / 'AUTHORIZATION.json').write_text(json.dumps(dict(
        additional_runpod_budget_usd=5, prior_nonrefunded_reservations_usd=10)))
    return controller


def test_reservations_exhaust_five_dollars_without_refunds(tmp_path):
    controller = campaign(tmp_path)
    for index in range(10):
        assert controller.reserve(tmp_path / f'attempt-{index+1:03d}') == (index+1) / 2
    with pytest.raises(RuntimeError, match='campaign budget exhausted'):
        controller.reserve(tmp_path / 'attempt-011')
    assert not (tmp_path / 'attempt-011').exists()
    assert not (tmp_path / 'reservation.lock').exists()


def test_unbound_budget_is_rejected_before_attempt(tmp_path):
    controller = campaign(tmp_path)
    controller.BUDGET = 6
    with pytest.raises(RuntimeError, match='authorization mismatch'):
        controller.reserve(tmp_path / 'attempt-001')
    assert not (tmp_path / 'attempt-001').exists()


def test_reservation_covers_cleanup_horizon(tmp_path):
    controller = campaign(tmp_path)
    controller.HORIZON = 20000
    with pytest.raises(RuntimeError, match='bounded lifetime'):
        controller.reserve(tmp_path / 'attempt-001')
    assert not (tmp_path / 'attempt-001').exists()


def test_state_is_accepted_by_unchanged_watchdog(tmp_path, monkeypatch):
    controller = campaign(tmp_path)
    shared = controller.shared
    shared.OUT = tmp_path
    shared.CLEANUP_AT = controller.LIFETIME
    shared.HORIZON = controller.HORIZON
    for name in ('STATE', 'READY', 'STATE_ACK', 'DONE'):
        setattr(shared, name, tmp_path / (name + '.json'))
    state = controller.create_state(1000.0)
    shared.write(shared.STATE, state)
    shared.write(shared.DONE, dict(owned_pod_absent_verified=True))
    monkeypatch.setattr(shared.preflight, 'session', lambda: object())
    monkeypatch.setattr(shared, 'inventories', lambda client: {'v1': [], 'v2': []})
    assert shared.watchdog() == 0
    assert shared.load(shared.STATE_ACK)['state'] == state


@pytest.mark.parametrize('name', ['../escape', '/absolute', 'C:/absolute'])
def test_replay_extraction_rejects_escaping_paths(tmp_path, name):
    remote = module('cm_component_execution_remote')
    payload = io.BytesIO()
    with zipfile.ZipFile(payload, 'w') as archive:
        archive.writestr(name, b'payload')
    with pytest.raises(AssertionError):
        remote.unpack(payload.getvalue(), tmp_path)
    assert not list(tmp_path.iterdir())


def test_replay_extraction_never_overwrites_existing_files(tmp_path):
    remote = module('cm_component_execution_remote')
    target = tmp_path / 'existing'
    target.write_bytes(b'original')
    payload = io.BytesIO()
    with zipfile.ZipFile(payload, 'w') as archive:
        archive.writestr('existing', b'replacement')
    with pytest.raises(FileExistsError):
        remote.unpack(payload.getvalue(), tmp_path)
    assert target.read_bytes() == b'original'
