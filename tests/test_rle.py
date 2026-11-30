import numpy as np
import pytest

from first_seminar import RunLengthEncoding


@pytest.mark.parametrize(("values", "runs"), [
    ([], []),
    ([7], [(7, 1)]),
    ([0] * 64, [(0, 64)]),
    ([1, 2, 1, 2], [(1, 1), (2, 1), (1, 1), (2, 1)]),
    ([-2, -2, 0, 3, 3, 3], [(-2, 2), (0, 1), (3, 3)]),
], ids=["empty", "singleton", "all-equal", "alternating", "mixed"])
def test_rle_encode_and_decode(values, runs):
    codec = RunLengthEncoding()
    assert codec.encode(values) == runs
    assert codec.decode(runs) == values
    assert codec.decode(codec.encode(values)) == values


def test_rle_accepts_numpy_coefficient_sequence():
    values = np.array([0, 0, -4, 0, 0], dtype=np.int16)
    codec = RunLengthEncoding()
    assert codec.encode(values) == [(0, 2), (-4, 1), (0, 2)]
    np.testing.assert_array_equal(codec.decode(codec.encode(values)), values)
