import math

import numpy as np
import pytest

from first_seminar import JPEGImageCodec


def test_image_codec_propagates_quality():
    assert JPEGImageCodec(100).jpeg.quality == 100
    with pytest.raises(ValueError):
        JPEGImageCodec(0)


def test_split_blocks_does_not_pad_aligned_image():
    image = np.arange(64).reshape(8, 8)
    blocks, original_shape, padded_shape = JPEGImageCodec().split_blocks(image)
    assert original_shape == padded_shape == (8, 8)
    assert len(blocks) == 1
    np.testing.assert_array_equal(blocks[0], image)


def test_split_blocks_uses_edge_padding_and_row_major_order():
    image = np.zeros((9, 10), dtype=np.uint8)
    image[:8, :8] = 10
    image[:8, 8:] = 20
    image[8:, :8] = 30
    image[8:, 8:] = 40
    blocks, original_shape, padded_shape = JPEGImageCodec().split_blocks(image)

    assert original_shape == (9, 10)
    assert padded_shape == (16, 16)
    assert len(blocks) == 4
    for block, value in zip(blocks, [10, 20, 30, 40]):
        np.testing.assert_array_equal(block, np.full((8, 8), value))


def test_split_blocks_repeats_the_last_sample_on_each_axis():
    image = np.array([[1, 2, 3], [4, 5, 6]])
    blocks, _, _ = JPEGImageCodec().split_blocks(image)
    top = [1, 2, 3, 3, 3, 3, 3, 3]
    bottom = [4, 5, 6, 6, 6, 6, 6, 6]
    np.testing.assert_array_equal(blocks[0], [top] + [bottom] * 7)


def test_merge_blocks_places_blocks_and_crops_padding():
    blocks = [np.full((8, 8), value) for value in [10, 20, 30, 40]]
    actual = JPEGImageCodec().merge_blocks(blocks, (16, 16), (9, 10))
    expected = [[10] * 8 + [20] * 2] * 8 + [[30] * 8 + [40] * 2]
    np.testing.assert_array_equal(actual, expected)


def test_encode_image_stores_expected_dc_runs_and_geometry():
    encoded = JPEGImageCodec(50).encode_image(np.full((3, 5), 136, dtype=np.uint8))
    assert encoded == {
        "blocks": [[(4, 1), (0, 63)]],
        "original_shape": (3, 5),
        "padded_shape": (8, 8),
    }


def test_decode_image_reconstructs_a_handcrafted_payload():
    encoded = {
        "blocks": [[(0, 64)], [(-4, 1), (0, 63)]],
        "original_shape": (2, 10),
        "padded_shape": (8, 16),
    }
    expected = [[128] * 8 + [120] * 2] * 2
    actual = JPEGImageCodec(50).decode_image(encoded)
    np.testing.assert_allclose(actual, expected, rtol=0, atol=1e-10)


@pytest.mark.parametrize("shape", [(1, 1), (8, 8), (9, 11)])
def test_image_round_trip_preserves_flat_blocks_at_quality_100(shape):
    image = np.full(shape, 200, dtype=np.uint8)
    image[:, 8:] = 31
    codec = JPEGImageCodec(100)
    reconstructed = codec.decode_image(codec.encode_image(image))
    np.testing.assert_allclose(reconstructed, image, rtol=0, atol=1e-10)


def test_lossy_image_round_trip_is_better_at_high_quality():
    image = ((np.indices((9, 11)).sum(axis=0) % 2) * 255).astype(np.uint8)
    high = JPEGImageCodec(100)
    low = JPEGImageCodec(10)
    high_error = np.mean((image - high.decode_image(high.encode_image(image))) ** 2)
    low_error = np.mean((image - low.decode_image(low.encode_image(image))) ** 2)
    assert 0 < high_error < low_error


@pytest.mark.parametrize(("blocks", "expected"), [
    ([], 0),
    ([[(6, 1), (0, 63)], [(0, 64)]], 6),
])
def test_compressed_size_counts_two_entries_per_run(blocks, expected):
    assert JPEGImageCodec().compressed_size({"blocks": blocks}) == expected


def test_psnr_matches_hand_calculated_mse_for_unsigned_pixels():
    original = np.array([[0, 100], [200, 255]], dtype=np.uint8)
    decoded = np.array([[0, 110], [180, 255]], dtype=np.uint8)
    mse = (10 ** 2 + 20 ** 2) / 4
    expected = 20 * math.log10(255 / math.sqrt(mse))
    assert JPEGImageCodec().calculate_psnr(original, decoded) == pytest.approx(expected)


def test_psnr_is_infinite_for_identical_images():
    image = np.array([[0, 255]], dtype=np.uint8)
    assert JPEGImageCodec().calculate_psnr(image, image.copy()) == math.inf


def test_psnr_rejects_different_image_dimensions_even_when_broadcastable():
    original = np.array([[0, 10], [20, 30]], dtype=np.uint8)
    decoded = np.array([[0, 10]], dtype=np.uint8)
    with pytest.raises(ValueError):
        JPEGImageCodec().calculate_psnr(original, decoded)
