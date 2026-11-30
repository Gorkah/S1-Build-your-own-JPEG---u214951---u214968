import matplotlib
import numpy as np
import pytest

from first_seminar import DWTCodec

matplotlib.use("Agg")
import matplotlib.pyplot as plt


def test_encode_haar_subbands_match_hand_calculated_coefficients():
    image = np.array([[1, 2, 2, 2], [3, 7, 2, 2]], dtype=np.uint8)
    bands = DWTCodec().encode(image)
    # First tile has sum 13 and horizontal, vertical and diagonal contrasts -5, -7, 3.
    expected = {"LL": [[6.5, 4]], "LH": [[-2.5, 0]], "HL": [[-3.5, 0]], "HH": [[1.5, 0]]}
    assert bands["original_shape"] == (2, 4)
    for name, values in expected.items():
        np.testing.assert_array_equal(bands[name], values)


def test_encode_odd_width_repeats_last_column():
    bands = DWTCodec().encode(np.array([[1, 2, 3], [3, 4, 5]]))
    for name, last in {"LL": 8, "LH": 0, "HL": -2, "HH": 0}.items():
        assert bands[name][0, -1] == last
    assert bands["original_shape"] == (2, 3)


def test_decode_reconstructs_known_haar_coefficients():
    coefficients = {
        "LL": np.array([[6.5]]),
        "LH": np.array([[-2.5]]),
        "HL": np.array([[-3.5]]),
        "HH": np.array([[1.5]]),
        "original_shape": (2, 2),
    }
    np.testing.assert_array_equal(DWTCodec().decode(coefficients), [[1, 2], [3, 7]])


@pytest.mark.parametrize("shape", [(1, 1), (1, 4), (4, 1), (4, 6), (3, 5)])
def test_haar_round_trip_restores_pixels_and_dimensions(shape):
    image = np.linspace(0, 255, num=np.prod(shape), dtype=np.uint8).reshape(shape)
    codec = DWTCodec()
    np.testing.assert_array_equal(codec.decode(codec.encode(image)), image)


def test_show_subbands_displays_the_correct_array_for_each_label(monkeypatch):
    codec = DWTCodec()
    bands = codec.encode(np.array([[1, 2], [3, 7]]))
    shown = []
    monkeypatch.setattr(plt, "show", lambda: shown.append(plt.gcf()))
    try:
        codec.show_subbands(bands)
        assert len(shown) == 1
        axes = {ax.get_title(): ax for ax in shown[0].axes if ax.get_title()}
        assert set(axes) == {"LL", "LH", "HL", "HH"}
        for label, ax in axes.items():
            assert len(ax.images) == 1
            np.testing.assert_array_equal(ax.images[0].get_array(), bands[label])
    finally:
        for figure in shown:
            plt.close(figure)
