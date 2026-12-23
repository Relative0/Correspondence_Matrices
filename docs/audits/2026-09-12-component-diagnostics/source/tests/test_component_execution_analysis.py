import json

import pytest

from scripts.cm_component_execution_analyze import verify_journal


def test_query_mismatch_cannot_enter_speed_summary(tmp_path):
    path = tmp_path / 'journal.jsonl'
    path.write_text('\n'.join(map(json.dumps, [dict(status='started', phase='cold', context_index=0),
        dict(status='complete', phase='cold', context_index=0, value='4', expected={'value': '4'})])))
    with pytest.raises(ValueError, match='exact value'):
        verify_journal(path, dict(status='complete'), [{'value': '3'}] * 8, 'original', {})


def test_timeout_retains_completed_query_before_partial_record(tmp_path):
    path = tmp_path / 'journal.jsonl'
    rows = [dict(status='started', phase='cold', context_index=0),
            dict(status='complete', phase='cold', context_index=0, value='3', expected={'value': '3'}),
            dict(status='started', phase='cold', context_index=1)]
    path.write_text(''.join(json.dumps(r) + '\n' for r in rows) + '{"status":')
    result = verify_journal(path, dict(status='timeout'), [{'value': '3'}] * 8, 'original', {})
    assert len(result['completed']) == 1
    assert result['trailing_partial_record']


def test_incomplete_cell_cannot_claim_completion(tmp_path):
    with pytest.raises(ValueError, match='incomplete journal'):
        verify_journal(tmp_path / 'absent', dict(status='complete'), [], 'original', {})


def test_refusal_must_have_matching_reason(tmp_path):
    path = tmp_path / 'journal.jsonl'
    rows = [dict(status='started', phase='cold', context_index=0),
            dict(status='refused', phase='cold', context_index=0, reason='work limit')]
    path.write_text(''.join(json.dumps(r) + '\n' for r in rows))
    with pytest.raises(ValueError, match='refusal reason'):
        verify_journal(path, dict(status='refused', reason='node limit'), [], 'original', {})
