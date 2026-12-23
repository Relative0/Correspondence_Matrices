"""Exact selected-variable cube partitions for independent counter replay.

No hidden variable may be split: hidden witnesses overlap after projection.
This module prepares the partition and combines complete leaves; it is not a SAT
solver and makes no claim that an individual leaf will meet its resource bounds.
"""
from itertools import product


def partition(case,context,variables):
    variables=tuple(variables)
    if len(variables)>8 or len(set(variables))!=len(variables):raise ValueError('partition size or duplicate axis')
    if any(type(v) is not int or v not in case['projected'] or f'x{v}' in context for v in variables):
        raise ValueError('partition axes must be unfixed projected variables')
    return [dict(id=index,fixed={**context,**{f'x{v}':b for v,b in zip(variables,bits)}})
            for index,bits in enumerate(product((0,1),repeat=len(variables)))]


def combine(leaves,results):
    expected={leaf['id'] for leaf in leaves}
    if len(expected)!=len(leaves) or len(results)!=len(leaves) or {r['id'] for r in results}!=expected:
        raise ValueError('partition is incomplete or duplicated')
    if any(r['status']!='complete' or type(r.get('value')) is not int or r['value']<0 for r in results):
        raise ValueError('every leaf must have a complete exact nonnegative integer')
    return sum(r['value'] for r in results)
