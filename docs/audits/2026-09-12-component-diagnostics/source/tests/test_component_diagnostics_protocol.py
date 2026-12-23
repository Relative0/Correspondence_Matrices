import copy
import json
from pathlib import Path
import pytest

from scripts import cm_component_diagnostics_study as study
from scripts.cm_historical_replay_prepare import digest,find_exact,safe_path,write_new,MISSING


@pytest.fixture(scope='module')
def protocol(tmp_path_factory):
    return study.freeze(tmp_path_factory.mktemp('protocol')/'PROTOCOL.json')


def test_frozen_cases_contexts_and_original_source_are_bound(protocol):
    study.validate(protocol)
    assert len(protocol['schedule'])==180
    assert sum(len(c['expected']) for c in protocol['cases'])==120
    assert sum(not x['independently_cross_checked'] for c in protocol['cases'] for x in c['expected'])==1
    assert study.sha(study.ROOT/'cmbench/comparative/component_counts_baseline.py')==(
        '2c613539e6272038343146252359bc752ebb7056fc2600189508e5bd1854bebe')


@pytest.mark.parametrize('mutation',['duplicate','oracle','limit'])
def test_protocol_mutations_fail_closed(protocol,mutation):
    changed=copy.deepcopy(protocol)
    if mutation=='duplicate':changed['schedule'][1]=changed['schedule'][0]
    elif mutation=='oracle':changed['cases'][0]['expected'][0]['value']='99999'
    else:changed['limits']['max_work']+=1
    with pytest.raises(ValueError):study.validate(changed)


def test_history_recovery_requires_preexisting_hash_and_never_approximates(tmp_path):
    path=tmp_path/'source.py';path.write_bytes(b'a\nb\n')
    original=b'a\r\nb\r\n'
    row=dict(path='source.py',bytes=len(original),sha256=digest(original))
    data,origin=find_exact(row,[tmp_path])
    assert data==original and origin['encoding']=='CRLF_exact_hash_recovery'
    assert path.read_bytes()==b'a\nb\n'
    row['sha256']=MISSING
    assert find_exact(row,[tmp_path])==(None,'prior_bounded_search_exhausted_not_repeated')


@pytest.mark.parametrize('relative',['../escape','C:/outside','/outside','.env','a/key.pem','.git/config'])
def test_replay_paths_reject_escape_and_sensitive_files(tmp_path,relative):
    with pytest.raises(ValueError):safe_path(tmp_path,relative)


def test_replay_evidence_is_idempotent_and_cannot_be_overwritten(tmp_path):
    path=tmp_path/'receipt';write_new(path,b'first');write_new(path,b'first')
    with pytest.raises(ValueError):write_new(path,b'second')
    assert path.read_bytes()==b'first'
