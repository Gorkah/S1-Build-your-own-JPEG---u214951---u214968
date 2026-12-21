"""P2 Exercise 4 - VMAF of the encoding-ladder rungs.

Measures VMAF of every rung produced by POST /video/ladder (extracted under
ladder_<codec>/) against the 1080p reference from ex3 (ref_20s.mp4). Each rung
is upscaled to 1920x1080 (bicubic) before scoring, and frames are paired by
index (settb + setpts=N) like in ex3's codec_wars.py.

Writes ladder_vmaf.json with per-rung resolution, size, actual kbps, VMAF
mean/min plus the ladder's average VMAF and total video bitrate.

Usage: python ladder_vmaf.py [ladder_dir]
"""

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

EX4 = Path(__file__).resolve().parent
EX3 = EX4.parent / "ex3"
REPO = EX4.parents[1]
REF = "practice2/ex3/ref_20s.mp4"           # 1080p reference inside /w
REF_WIDTH, REF_HEIGHT, REF_FPS = 1920, 1080, "30"

# Reuse the docker/image helpers from codec_wars.py instead of duplicating.
_spec = importlib.util.spec_from_file_location(
    "codec_wars", EX3 / "codec_wars.py")
_wars = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_wars)
run_ffmpeg = _wars.run_ffmpeg
probe = _wars.probe


def run_vmaf(rung_in_container, log_in_container):
    """libvmaf rung-vs-reference; the rung is upscaled to reference size."""
    lavfi = (f"[0:v]scale={REF_WIDTH}:{REF_HEIGHT}:flags=bicubic,"
             f"settb=1/{REF_FPS},setpts=N[dis];"
             f"[1:v]settb=1/{REF_FPS},setpts=N[ref];"
             f"[dis][ref]libvmaf=n_threads=12:log_fmt=json:"
             f"log_path={log_in_container}")
    result = run_ffmpeg(
        ["-hide_banner", "-loglevel", "error", "-y",
         "-i", rung_in_container, "-i", f"/w/{REF}",
         "-lavfi", lavfi, "-f", "null", "/dev/null"])
    if result.returncode != 0:
        raise RuntimeError(f"VMAF failed on {rung_in_container}: "
                           f"{result.stderr.strip()}")
    data = json.loads((EX4 / "logs" /
                       Path(log_in_container).name).read_text())
    pooled = data["pooled_metrics"]["vmaf"]
    return pooled["mean"], pooled["min"]


def main():
    ladder_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else EX4 / "ladder_h264"
    (EX4 / "logs").mkdir(exist_ok=True)
    manifest = json.loads((ladder_dir / "ladder.json").read_text())

    results = []
    for rung in manifest:
        name = rung["file"]
        mean, vmin = run_vmaf(
            f"/w/practice2/ex4/{ladder_dir.name}/{name}",
            f"/w/practice2/ex4/logs/vmaf_{name}.json")
        rung["vmaf_mean"] = round(mean, 3)
        rung["vmaf_min"] = round(vmin, 3)
        results.append(rung)
        print(f"{name}: {rung['width']}x{rung['height']}, "
              f"{rung['actual_kbps']} kbps, {rung['size_bytes']} B, "
              f"VMAF {mean:.2f} (min {vmin:.2f})", flush=True)

    total_kbps = round(sum(r["actual_kbps"] for r in results), 1)
    avg_vmaf = round(sum(r["vmaf_mean"] for r in results) / len(results), 3)
    output = {
        "rungs": results,
        "total_kbps": total_kbps,
        "vmaf_average": avg_vmaf,
    }
    (EX4 / "ladder_vmaf.json").write_text(json.dumps(output, indent=2) + "\n")
    print(f"total {total_kbps} kbps, average VMAF {avg_vmaf} "
          f"-> ladder_vmaf.json")


if __name__ == "__main__":
    main()
