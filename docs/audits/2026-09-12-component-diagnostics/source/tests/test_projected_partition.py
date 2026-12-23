from itertools import product
import pytest
from cmbench.comparative.projected_partition import partition,combine
from test_component_counts import exhaustive


@pytest.mark.parametrize('projected',[[0],[0,1],[0,1,2]])
def test_disjoint_partition_preserves_existential_witness_counts(projected):
    case=dict(n=4,projected=projected,clauses=[[1,4],[2,-4],[3,4]])
    for context in ({},{'x3':0},{'x3':1}):
        leaves=partition(case,context,projected[:2])
        results=[dict(id=leaf['id'],status='complete',value=exhaustive(case,leaf['fixed'])) for leaf in leaves]
        assert combine(leaves,results)==exhaustive(case,context)
        for bits in product((0,1),repeat=4):
            if all(bits[int(name[1:])]==v for name,v in context.items()):
                assert sum(all(bits[int(name[1:])]==v for name,v in leaf['fixed'].items()) for leaf in leaves)==1


def test_hidden_or_fixed_axes_cannot_be_partitioned():
    case=dict(n=2,projected=[0],clauses=[[1,2]])
    with pytest.raises(ValueError):partition(case,{},[1])
    with pytest.raises(ValueError):partition(case,{'x0':1},[0])


def test_incomplete_or_duplicated_leaves_never_produce_a_total():
    leaves=[dict(id=0),dict(id=1)]
    for rows in ([dict(id=0,status='complete',value=1)],
                 [dict(id=0,status='complete',value=1)]*2,
                 [dict(id=0,status='complete',value=1),dict(id=1,status='timeout')]):
        with pytest.raises(ValueError):combine(leaves,rows)
    assert combine(leaves,[dict(id=i,status='complete',value=1<<200) for i in (0,1)])==1<<201
