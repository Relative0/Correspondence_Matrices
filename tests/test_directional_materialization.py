"""Public value, ownership and allocation contracts for directional features."""
import tracemalloc

import numpy as np
import pytest

from cm_operator_difference import cm_feature_counts, cm_quotient


@pytest.mark.parametrize("shape", [(0, 5), (2, 3, 7)])
def test_directional_results_on_strided_nonboolean_inputs(shape):
    rng = np.random.default_rng(2027)
    a = rng.integers(-2, 2, size=shape, dtype=np.int16)[..., ::-1]
    b = rng.integers(0, 2, size=shape).astype(np.float64)
    b[b == 1] = np.nan  # Nonzero numeric values, including NaN, designate positive features.
    aa, bb = a.astype(bool), b.astype(bool)

    expected = aa & ~bb
    both = int(np.count_nonzero(aa & bb))
    only_a = int(np.count_nonzero(expected))
    only_b = int(np.count_nonzero(bb & ~aa))
    union = int(np.count_nonzero(aa | bb))
    assert cm_feature_counts(a, b) == {
        "features_a": int(np.count_nonzero(aa)),
        "features_b": int(np.count_nonzero(bb)),
        "overlap_features": both,
        "a_minus_b_features": only_a,
        "b_minus_a_features": only_b,
        "symmetric_delta_features": int(np.count_nonzero(aa ^ bb)),
        "a_contains_b": only_b == 0,
        "b_contains_a": only_a == 0,
        "jaccard_features": both / union if union else 1.0,
    }
    output = cm_quotient(a, b)
    np.testing.assert_array_equal(output, expected)
    assert output.dtype == np.bool_ and output.flags.writeable
    output[...] = ~output
    np.testing.assert_array_equal(cm_quotient(a, b), expected)


@pytest.mark.parametrize("operation,max_payloads", [(cm_quotient, 1.75), (cm_feature_counts, 3)])
def test_directional_peak_allocation(operation, max_payloads):
    # Allocate inputs before tracing. Use a payload-relative ceiling with ample
    # room for metadata, rather than a wall-clock performance assertion.
    a = np.ones((512, 512), dtype=bool)
    b = np.zeros_like(a)
    if tracemalloc.is_tracing():
        pytest.skip("test needs its own allocation tracing window")
    tracemalloc.start()
    try:
        probe = np.empty_like(a)
        if tracemalloc.get_traced_memory()[0] < a.nbytes:
            pytest.skip("this NumPy build does not expose data allocations to tracemalloc")
        del probe
        before = tracemalloc.get_traced_memory()[0]
        tracemalloc.reset_peak()
        output = operation(a, b)
        peak = tracemalloc.get_traced_memory()[1] - before
    finally:
        tracemalloc.stop()
    assert output is not None
    assert peak <= max_payloads * a.nbytes
