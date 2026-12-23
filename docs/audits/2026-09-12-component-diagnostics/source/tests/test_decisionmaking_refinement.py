import copy

import pytest

from scripts.cm_decisionmaking_refine import reconcile, residual_for_selection


def test_axis_selection_propagates_forced_variables_without_changing_case():
    case = dict(n=4, projected=[0, 1, 2, 3], clauses=[[1], [-1, 2], [-2, 3, 4]])
    original = copy.deepcopy(case)
    units, residual = residual_for_selection(case, {})
    assert units == {1, 2}
    assert residual == [(3, 4)]
    assert case == original


def fixture():
    base = dict(leaves=[dict(id=14, fixed={'x0': 0}), dict(id=15, fixed={'x0': 1})])
    previous = dict(leaves=[dict(id=14, status='timeout'), dict(id=15, status='complete', value=11)])
    protocol = dict(parent_leaf_id=14, parent_fixed={'x0': 0}, leaves=[dict(id=0), dict(id=1)])
    rows = [dict(id=0, status='complete', value=2), dict(id=1, status='complete', value=3)]
    return base, previous, protocol, rows


def test_refinement_replaces_parent_once_and_retains_other_complete_cube():
    assert reconcile(*fixture()) == (5, 16)


@pytest.mark.parametrize('mutation', ['missing_child', 'duplicate_child', 'refused_child', 'other_base_missing'])
def test_incomplete_or_duplicate_refinement_cannot_produce_total(mutation):
    base, previous, protocol, rows = fixture()
    if mutation == 'missing_child':
        rows.pop()
    elif mutation == 'duplicate_child':
        rows[1] = rows[0]
    elif mutation == 'refused_child':
        rows[0] = dict(id=0, status='timeout')
    else:
        previous['leaves'][1] = dict(id=15, status='timeout')
    with pytest.raises(ValueError):
        reconcile(base, previous, protocol, rows)
