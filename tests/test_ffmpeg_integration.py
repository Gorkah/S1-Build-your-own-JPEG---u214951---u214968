import math
import re
import runpy
import shutil
import subprocess
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pytest
from PIL import Image

from first_seminar import ColorTranslation


REPO_ROOT = Path(__file__).resolve().parents[1]
requires_ffmpeg = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="FFmpeg is not installed")


@requires_ffmpeg
def test_ffmpeg_reports_version_and_required_codec_names():
    version = subprocess.run(["ffmpeg", "-version"], check=True, capture_output=True, text=True)
    codecs = subprocess.run(["ffmpeg", "-codecs"], check=True, capture_output=True, text=True)
    assert "ffmpeg version" in version.stdout
    assert re.search(r"\bmjpeg\b", codecs.stdout)
    assert re.search(r"\bjpeg2000\b", codecs.stdout)


@pytest.mark.parametrize(("layout", "samples_per_pixel"), [
    ("444", 3), ("422", 2), ("420", 1.5), ("411", 1.5),
])
def test_raw_chroma_sample_counts(layout, samples_per_pixel):
    assets = REPO_ROOT / "ex3"
    with Image.open(assets / "mamut.png") as image:
        width, height = image.size
    assert (assets / f"mamut{layout}.yuv").stat().st_size == width * height * samples_per_pixel


@requires_ffmpeg
def test_resize_with_real_ffmpeg_uses_selected_scaler(tmp_path):
    pixels = ((np.indices((16, 16)).sum(axis=0) % 2) * 255).astype(np.uint8)
    source = tmp_path / "checkerboard input.png"
    bicubic_path = tmp_path / "bicubic.png"
    neighbor_path = tmp_path / "neighbor.png"
    Image.fromarray(pixels).save(source)

    translator = ColorTranslation()
    translator.resize_image(str(source), str(bicubic_path), 2)
    translator.resize_image(str(source), str(neighbor_path), 2, "neighbor")
    with Image.open(bicubic_path) as bicubic, Image.open(neighbor_path) as neighbor:
        assert bicubic.size == neighbor.size == (8, 8)
        assert set(neighbor.getdata()) <= {0, 255}
        assert np.any((np.array(bicubic) > 0) & (np.array(bicubic) < 255))
        assert not np.array_equal(bicubic, neighbor)


@pytest.mark.parametrize(("filename", "expected_psnr", "expected_ssim"), [
    ("jpeg.jpg", 28.66, 0.8037),
    ("jpeg2000.jp2", 29.24, 0.8478),
])
@requires_ffmpeg
def test_exercise_nine_metrics_match_report(filename, expected_psnr, expected_ssim):
    assets = REPO_ROOT / "ex9"
    for metric, pattern, expected, tolerance in [
        ("psnr", r"average:([0-9.]+)", expected_psnr, 0.05),
        ("ssim", r"All:([0-9.]+)", expected_ssim, 0.002),
    ]:
        result = subprocess.run([
            "ffmpeg", "-hide_banner", "-i", filename, "-i", "original_gray.png",
            "-filter_complex",
            f"[0:v]format=gray[test];[1:v]format=gray[ref];[test][ref]{metric}",
            "-frames:v", "1", "-f", "null", "-",
        ], cwd=assets, check=True, capture_output=True, text=True, timeout=30)
        match = re.search(pattern, result.stderr)
        assert match is not None, result.stderr
        assert float(match.group(1)) == pytest.approx(expected, abs=tolerance)


@requires_ffmpeg
def test_seminar_script_runs_and_measures_the_saved_reconstructions(tmp_path, monkeypatch, capsys):
    (tmp_path / "ex4").mkdir()
    image = (np.arange(16 * 24).reshape(16, 24) % 256).astype(np.uint8)
    Image.fromarray(image).save(tmp_path / "ex4" / "mamut.png")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(plt, "show", lambda: plt.close(plt.gcf()))

    runpy.run_path(str(REPO_ROOT / "first_seminar.py"), run_name="__main__")

    stdout = capsys.readouterr().out
    assert "Round-trip error:" in stdout
    assert "Correct reconstruction:\nTrue" in stdout
    assert "DWT reconstruction correct: True" in stdout
    for quality in (90, 50, 10):
        with Image.open(tmp_path / f"reconstructed_q{quality}.png") as png:
            reconstructed = np.array(png)
        assert reconstructed.shape == image.shape
        mse = np.mean((image.astype(float) - reconstructed) ** 2)
        expected = math.inf if mse == 0 else 10 * math.log10(255 ** 2 / mse)
        rows = [line.split() for line in stdout.splitlines() if line.split()[:1] == [str(quality)]]
        assert len(rows) == 1
        _, symbol_count, psnr = rows[0]
        assert int(symbol_count) > 0
        assert psnr == f"{expected:.2f}"
    with Image.open(tmp_path / "ffmpeg_hard.jpg") as jpeg:
        assert jpeg.format == "JPEG"
        assert jpeg.size == (24, 16)
