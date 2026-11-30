import math

import numpy as np
import pytest

from first_seminar import JPEGBlockCodec


LUMINANCE_TABLE = [
    [16, 11, 10, 16, 24, 40, 51, 61],
    [12, 12, 14, 19, 26, 58, 60, 55],
    [14, 13, 16, 24, 40, 57, 69, 56],
    [14, 17, 22, 29, 51, 87, 80, 62],
    [18, 22, 37, 56, 68, 109, 103, 77],
    [24, 35, 55, 64, 81, 104, 113, 92],
    [49, 64, 78, 87, 103, 121, 120, 101],
    [72, 92, 95, 98, 112, 100, 103, 99],
]


def test_default_quality_uses_reference_luminance_table():
    codec = JPEGBlockCodec()
    assert codec.quality == 50
    np.testing.assert_array_equal(codec.Q, LUMINANCE_TABLE)


@pytest.mark.parametrize("quality", [0, 101])
def test_constructor_rejects_quality_outside_range(quality):
    with pytest.raises(ValueError, match="between 1 and 100"):
        JPEGBlockCodec(quality)


@pytest.mark.parametrize(("quality", "expected"), [
    (1, np.full((8, 8), 255)),
    (25, 2 * np.array(LUMINANCE_TABLE)),
    (50, LUMINANCE_TABLE),
    (75, (np.array(LUMINANCE_TABLE) + 1) // 2),
    (100, np.ones((8, 8))),
])
def test_get_quantization_table_matches_expected_scaling(quality, expected):
    codec = JPEGBlockCodec(quality)
    np.testing.assert_array_equal(codec.get_quantization_table(quality), expected)


@pytest.mark.parametrize("quality", [0, 101])
def test_public_quantization_table_validates_quality_range(quality):
    with pytest.raises(ValueError):
        JPEGBlockCodec().get_quantization_table(quality)


@pytest.mark.parametrize(("pixel", "dc"), [(0, -1024), (128, 0), (255, 1016)])
def test_dct_of_constant_block_has_only_dc(pixel, dc):
    block = np.full((8, 8), pixel, dtype=np.uint8)
    expected = np.zeros((8, 8))
    expected[0, 0] = dc
    np.testing.assert_allclose(JPEGBlockCodec().dct_2d(block), expected, rtol=0, atol=1e-10)


def test_dct_of_off_center_impulse_matches_cosine_basis():
    block = np.full((8, 8), 128, dtype=np.uint8)
    block[2, 5] = 192
    expected = np.empty((8, 8))
    for u in range(8):
        for v in range(8):
            norm = (math.sqrt(0.5) if u == 0 else 1) * (math.sqrt(0.5) if v == 0 else 1)
            expected[u, v] = 16 * norm * math.cos(5 * u * math.pi / 16) * math.cos(11 * v * math.pi / 16)

    np.testing.assert_allclose(JPEGBlockCodec().dct_2d(block), expected, rtol=0, atol=1e-10)


def test_dct_rejects_non_8_by_8_block():
    with pytest.raises(ValueError, match="8x8"):
        JPEGBlockCodec().dct_2d(np.zeros((8, 9)))


@pytest.mark.parametrize(("dc", "pixel"), [(-2048, 0), (0, 128), (80, 138), (2048, 255)])
def test_idct_of_dc_coefficient_restores_level_and_clips(dc, pixel):
    coefficients = np.zeros((8, 8))
    coefficients[0, 0] = dc
    expected = np.full((8, 8), pixel)
    np.testing.assert_allclose(JPEGBlockCodec().idct_2d(coefficients), expected, rtol=0, atol=1e-10)


def test_dct_idct_round_trip():
    block = np.arange(0, 256, 4, dtype=np.uint8).reshape(8, 8)
    codec = JPEGBlockCodec()
    np.testing.assert_allclose(codec.idct_2d(codec.dct_2d(block)), block, rtol=0, atol=1e-10)


def test_quantize_rounds_signed_coefficients_with_position_specific_steps():
    coefficients = np.zeros((8, 8))
    coefficients[0, :4] = [25, -16, 4, -9]
    expected = np.zeros((8, 8))
    expected[0, :4] = [2, -1, 0, -1]
    np.testing.assert_array_equal(JPEGBlockCodec().quantize(coefficients), expected)


def test_inverse_quantize_multiplies_by_position_specific_steps():
    quantized = np.zeros((8, 8), dtype=int)
    quantized[0, :4] = [2, -1, 0, -1]
    expected = np.zeros((8, 8))
    expected[0, :4] = [32, -11, 0, -16]
    np.testing.assert_array_equal(JPEGBlockCodec().inverse_quantize(quantized), expected)


def test_encode_block_has_expected_quantized_dc():
    expected = np.zeros((8, 8))
    # The Q=25 DC step is 32, so 8 * (137 - 128) / 32 rounds to 2.
    expected[0, 0] = 2
    np.testing.assert_array_equal(JPEGBlockCodec(25).encode(np.full((8, 8), 137)), expected)


def test_decode_block_has_expected_reconstructed_level():
    quantized = np.zeros((8, 8))
    quantized[0, 0] = -5
    np.testing.assert_allclose(JPEGBlockCodec().decode(quantized), 118, rtol=0, atol=1e-10)


def test_block_round_trip_exposes_quantization_loss():
    codec = JPEGBlockCodec(25)
    block = np.full((8, 8), 137)
    np.testing.assert_allclose(codec.decode(codec.encode(block)), 136, rtol=0, atol=1e-10)
