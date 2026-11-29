import subprocess
from unittest.mock import patch

import numpy as np
import pytest

from first_seminar import ColorTranslation


# Row-major indices in the standard 8x8 JPEG zigzag sequence.
ZIGZAG = [
    0, 1, 8, 16, 9, 2, 3, 10,
    17, 24, 32, 25, 18, 11, 4, 5,
    12, 19, 26, 33, 40, 48, 41, 34,
    27, 20, 13, 6, 7, 14, 21, 28,
    35, 42, 49, 56, 57, 50, 43, 36,
    29, 22, 15, 23, 30, 37, 44, 51,
    58, 59, 52, 45, 38, 31, 39, 46,
    53, 60, 61, 54, 47, 55, 62, 63,
]


@pytest.mark.parametrize(("rgb", "expected"), [
    ([0, 0, 0], [16, 128, 128]),
    ([255, 255, 255], [235.045, 128, 128]),
    ([255, 0, 0], [81.535, 90.26, 239.945]),
    ([0, 255, 0], [144.52, 53.795, 34.16]),
    ([0, 0, 255], [40.99, 239.945, 109.895]),
], ids=["black", "white", "red", "green", "blue"])
def test_rgb_to_yuv_reference_colors(rgb, expected):
    actual = ColorTranslation().rgb_to_yuv(np.array(rgb, dtype=np.uint8))
    np.testing.assert_allclose(actual, expected, rtol=0, atol=1e-9)


@pytest.mark.parametrize(("yuv", "expected"), [
    ([16, 128, 128], [0, 0, 0]),
    ([235, 128, 128], [254.916, 254.916, 254.916]),
    ([81, 90, 240], [254.412, -0.538, -1.024]),
    ([41, 240, 110], [0.372, -0.058, 255.116]),
], ids=["black", "white", "red", "blue"])
def test_yuv_to_rgb_reference_samples(yuv, expected):
    actual = ColorTranslation().yuv_to_rgb(np.array(yuv, dtype=np.uint8))
    np.testing.assert_allclose(actual, expected, rtol=0, atol=1e-9)


def test_color_round_trip_channel_first():
    rgb = np.array([
        [[255, 0], [0, 255]],
        [[0, 255], [0, 255]],
        [[0, 0], [255, 255]],
    ], dtype=np.uint8)
    codec = ColorTranslation()
    yuv = codec.rgb_to_yuv(rgb)

    np.testing.assert_allclose(yuv[:, 0, 1], [144.52, 53.795, 34.16], atol=1e-9)
    # The rounded BT.601 matrices are approximate inverses.
    np.testing.assert_allclose(codec.yuv_to_rgb(yuv), rgb, rtol=0, atol=0.2)


def test_zigzag_matches_reference_order():
    block = np.arange(64).reshape(8, 8)
    assert ColorTranslation().zigzag(block) == ZIGZAG


def test_inverse_zigzag_matches_reference_order():
    actual = ColorTranslation().inverse_zigzag(ZIGZAG)
    np.testing.assert_array_equal(actual, np.arange(64).reshape(8, 8))


def test_zigzag_round_trip_preserves_signed_coefficients():
    block = (np.arange(64, dtype=np.int16) - 32).reshape(8, 8)
    codec = ColorTranslation()
    decoded = codec.inverse_zigzag(codec.zigzag(block))
    np.testing.assert_array_equal(decoded, block)
    assert decoded.dtype == block.dtype


@pytest.mark.parametrize("shape", [(7, 8), (8, 7), (64,)])
def test_zigzag_rejects_non_block_shapes(shape):
    with pytest.raises(ValueError, match="8x8"):
        ColorTranslation().zigzag(np.zeros(shape))


@pytest.mark.parametrize("size", [0, 63, 65])
def test_inverse_zigzag_rejects_wrong_lengths(size):
    with pytest.raises(ValueError, match="64"):
        ColorTranslation().inverse_zigzag([0] * size)


@pytest.mark.parametrize(("args", "algorithm"), [((), "bicubic"), (("neighbor",), "neighbor")])
def test_resize_passes_algorithm_and_paths_to_ffmpeg(tmp_path, args, algorithm):
    source = str(tmp_path / "input image.png")
    output = str(tmp_path / "output image.png")
    with patch("first_seminar.subprocess.run") as run:
        ColorTranslation().resize_image(source, output, 4, *args)

    run.assert_called_once_with([
        "ffmpeg", "-y", "-i", source,
        "-vf", f"scale=iw/4:ih/4:flags={algorithm}",
        "-frames:v", "1", output,
    ], check=True)


def test_resize_propagates_ffmpeg_failure(tmp_path):
    failure = subprocess.CalledProcessError(1, ["ffmpeg"])
    source = str(tmp_path / "missing.png")
    output = tmp_path / "output.png"
    with patch("first_seminar.subprocess.run", side_effect=failure):
        with pytest.raises(subprocess.CalledProcessError) as caught:
            ColorTranslation().resize_image(source, str(output), 2)
    assert caught.value is failure
    assert not output.exists()
