"""P2 Exercise 3 - Codec Wars.

Encodes the first 20 s of Big Buck Bunny with VP8, VP9, H.265 and AV1 at
several target bitrates, reusing the encoder settings of the API's
``/video/convert`` endpoint (``CONVERT_CODECS`` in practice1/ffmpeg/server.py).
Measures encoding time (ffmpeg -benchmark rtime, summed over the two passes),
file size and VMAF (libvmaf, default model) vs the reference, then writes
results.json / results.csv / results.md and codec_wars.png.

All ffmpeg/ffprobe work runs inside the linuxserver/ffmpeg image (FFmpeg
9.0.2, has libvmaf + all four encoders) so timing is consistent. Encodes run
strictly sequentially for fair timing.

Usage: python codec_wars.py [--vmaf-only]
       --vmaf-only re-measures VMAF on the existing encodes (no re-encode).
"""

import csv
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

# --- Configuration -----------------------------------------------------------

EX3 = Path(__file__).resolve().parent
REPO = EX3.parents[1]                       # repo root (mounted as /w)
LOGS = EX3 / "logs"                         # pass stats + VMAF json (gitignored)
REF = "practice2/ex3/ref_20s.mp4"           # path inside the container
SERVER_PY = REPO / "practice1" / "ffmpeg" / "server.py"

IMAGE = ("linuxserver/ffmpeg@sha256:5184b5d62c856b42d358e15758a1e89d0"
         "20237bfde1e870b19b0afe4b2ad6832")
# docker is not on the host PATH on this machine; fall back to the
# Docker Desktop install location.
DOCKER = shutil.which("docker") or (
    r"C:\Program Files\Docker\Docker\resources\bin\docker.exe")
BITRATES = [500, 1000, 2000]                # target video bitrates in kbps
VMAF_THREADS = 12                           # logical CPUs on this machine
REF_FPS = "30"                              # r_frame_rate of ref_20s.mp4

RTIME_RE = re.compile(r"rtime=([\d.]+)")


# --- Helpers -----------------------------------------------------------------

def load_convert_codecs():
    """Import CONVERT_CODECS from the API's ffmpeg adapter (stdlib only)."""
    spec = importlib.util.spec_from_file_location("ffmpeg_server", SERVER_PY)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.CONVERT_CODECS


def run_ffmpeg(args, entrypoint="ffmpeg"):
    """Run ffmpeg/ffprobe in the image with the repo mounted at /w."""
    cmd = [DOCKER, "run", "--rm", "--entrypoint", entrypoint,
           "-v", f"{REPO.as_posix()}:/w", IMAGE, *args]
    return subprocess.run(cmd, capture_output=True, text=True)


def probe(path_in_container, entries):
    """ffprobe helper returning the requested stream/format entries."""
    result = run_ffmpeg(
        ["-v", "error", "-select_streams", "v:0", "-count_frames",
         "-show_entries", entries, "-of", "json", path_in_container],
        entrypoint="ffprobe")
    if result.returncode != 0:
        raise RuntimeError(f"ffprobe failed on {path_in_container}: "
                           f"{result.stderr.strip()}")
    return json.loads(result.stdout)


def stats_args(codec, pass_no, prefix_in_container):
    """Per-codec two-pass arguments for pass ``pass_no`` (1 or 2)."""
    if codec == "h265":
        # libx265 keeps its own option name for the stats file.
        return ["-pass", str(pass_no), "-x265-stats", prefix_in_container]
    # libvpx, libvpx-vp9 and libsvtav1 use the generic -passlogfile prefix.
    return ["-pass", str(pass_no), "-passlogfile", prefix_in_container]


def stats_files(codec, prefix):
    """Host-side files a pass 1 must leave behind (2-pass proof)."""
    if codec == "h265":
        return [Path(prefix), Path(f"{prefix}.cutree")]
    return [Path(f"{prefix}-0.log")]


def encode(codec, bitrate, codecs_table):
    """Two-pass encode of the reference; returns timing info."""
    suffix, video_args, _audio_args, extra_args = codecs_table[codec]
    out_name = f"bbb_{codec}_{bitrate}k.{suffix}"
    stats_rel = f"practice2/ex3/logs/{codec}_{bitrate}"

    # -loglevel info: -benchmark's rtime line is logged at info level.
    common = ["-hide_banner", "-loglevel", "info", "-y", "-benchmark",
              "-i", f"/w/{REF}", "-an", *video_args, "-b:v", f"{bitrate}k"]

    # Pass 1 -> stats only; pass 2 -> real output (container flags apply here).
    passes = [
        (common + stats_args(codec, 1, f"/w/{stats_rel}")
         + ["-f", "null", "/dev/null"]),
        (common + stats_args(codec, 2, f"/w/{stats_rel}")
         + [*extra_args, f"/w/practice2/ex3/{out_name}"]),
    ]

    rtime = 0.0
    wall = 0.0
    for args in passes:
        start = time.monotonic()
        result = run_ffmpeg(args)
        wall += time.monotonic() - start
        if result.returncode != 0:
            raise RuntimeError(f"{codec} {bitrate}k encode failed:\n"
                               f"{result.stderr.strip()}")
        match = RTIME_RE.findall(result.stderr)
        rtime += float(match[-1]) if match else 0.0

    # Verify the two passes really happened: stats files must be non-empty.
    missing = [f.name for f in stats_files(codec, REPO / stats_rel)
               if not f.exists() or f.stat().st_size == 0]
    if missing:
        raise RuntimeError(f"{codec} {bitrate}k: missing 2-pass stats "
                           f"{missing}")

    return out_name, rtime, wall


def run_vmaf(distorted_in_container, log_in_container):
    """libvmaf of a distorted video vs the reference (default model).

    Frames are paired by index, not timestamp: ``settb`` + ``setpts=N``
    gives every frame the PTS of its frame number, so libvmaf's framesync
    aligns frame N with frame N. (WebM's 1/1000 timebase rounds 33.3 ms
    frame durations, which made timestamp pairing mismatch ~1 in 3 frames.)
    Returns (mean, min, frame count, count of frames with score < 20).
    """
    lavfi = (f"[0:v]settb=1/{REF_FPS},setpts=N[dis];"
             f"[1:v]settb=1/{REF_FPS},setpts=N[ref];"
             f"[dis][ref]libvmaf=n_threads={VMAF_THREADS}:log_fmt=json:"
             f"log_path={log_in_container}")
    result = run_ffmpeg(
        ["-hide_banner", "-loglevel", "error", "-y",
         "-i", distorted_in_container, "-i", f"/w/{REF}",
         "-lavfi", lavfi, "-f", "null", "/dev/null"])
    if result.returncode != 0:
        raise RuntimeError(f"VMAF failed on {distorted_in_container}: "
                           f"{result.stderr.strip()}")
    data = json.loads((LOGS / Path(log_in_container).name).read_text())
    scores = [f["metrics"]["vmaf"] for f in data["frames"]]
    pooled = data["pooled_metrics"]["vmaf"]
    return pooled["mean"], pooled["min"], len(scores), sum(
        1 for s in scores if s < 20)


# --- Main --------------------------------------------------------------------

def main():
    if "--vmaf-only" in sys.argv:
        vmaf_only()
        return

    codecs_table = load_convert_codecs()
    LOGS.mkdir(exist_ok=True)

    ref = probe(f"/w/{REF}",
                "stream=nb_read_frames:format=duration")
    ref_frames = int(ref["streams"][0]["nb_read_frames"])
    ref_duration = float(ref["format"]["duration"])
    print(f"reference: {ref_frames} frames, {ref_duration:.2f} s")

    rows = []
    for codec in ["vp8", "vp9", "h265", "av1"]:
        for bitrate in BITRATES:
            print(f"=== {codec} @ {bitrate} kbps ===", flush=True)
            out_name, rtime, wall = encode(codec, bitrate, codecs_table)

            info = probe(f"/w/practice2/ex3/{out_name}",
                         "stream=nb_read_frames:format=duration")
            frames = int(info["streams"][0]["nb_read_frames"])
            duration = float(info["format"]["duration"])
            size = (EX3 / out_name).stat().st_size
            actual_kbps = size * 8 / duration / 1000
            if frames != ref_frames:
                print(f"  WARNING: {frames} frames != reference "
                      f"{ref_frames}", flush=True)

            vmaf_log = f"/w/practice2/ex3/logs/vmaf_{codec}_{bitrate}.json"
            mean, vmin, vmaf_frames, low = run_vmaf(
                f"/w/practice2/ex3/{out_name}", vmaf_log)

            rows.append({
                "codec": codec,
                "target_kbps": bitrate,
                "actual_kbps": round(actual_kbps, 1),
                "size_bytes": size,
                "size_mb": round(size / 1024 / 1024, 3),
                "encode_rtime_s": round(rtime, 2),
                "encode_wall_s": round(wall, 2),
                "vmaf_mean": round(mean, 3),
                "vmaf_min": round(vmin, 3),
                "frames": frames,
                "vmaf_frames": vmaf_frames,
                "passes": 2,
            })
            print(f"  {size / 1e6:.2f} MB, {actual_kbps:.0f} kbps, "
                  f"rtime {rtime:.1f}s (wall {wall:.1f}s), "
                  f"VMAF {mean:.2f}", flush=True)

    write_results(rows)
    write_chart(rows)
    print("done -> results.json, results.csv, results.md, codec_wars.png")


def vmaf_only():
    """Re-run only the VMAF step over the existing encodes.

    Keeps encode times/sizes from results.json; re-measures VMAF with
    index-based frame pairing and regenerates results.* and the chart.
    """
    codecs_table = load_convert_codecs()
    rows = json.loads((EX3 / "results.json").read_text())
    ref = probe(f"/w/{REF}", "stream=nb_read_frames")
    ref_frames = int(ref["streams"][0]["nb_read_frames"])

    for row in rows:
        codec, bitrate = row["codec"], row["target_kbps"]
        suffix = codecs_table[codec][0]
        out_name = f"bbb_{codec}_{bitrate}k.{suffix}"

        info = probe(f"/w/practice2/ex3/{out_name}",
                     "stream=nb_read_frames")
        frames = int(info["streams"][0]["nb_read_frames"])
        if frames != ref_frames:
            print(f"  WARNING: {out_name} has {frames} frames, "
                  f"reference has {ref_frames}", flush=True)

        vmaf_log = f"/w/practice2/ex3/logs/vmaf_{codec}_{bitrate}.json"
        mean, vmin, vmaf_frames, low = run_vmaf(
            f"/w/practice2/ex3/{out_name}", vmaf_log)
        row["vmaf_mean"] = round(mean, 3)
        row["vmaf_min"] = round(vmin, 3)
        row["vmaf_frames"] = vmaf_frames
        print(f"{out_name}: VMAF mean {mean:.3f}, min {vmin:.3f}, "
              f"frames {vmaf_frames}, frames<20: {low}", flush=True)

    write_results(rows)
    write_chart(rows)
    print("done -> results.json, results.csv, results.md, codec_wars.png")


def write_results(rows):
    (EX3 / "results.json").write_text(json.dumps(rows, indent=2) + "\n")

    fields = list(rows[0])
    with open(EX3 / "results.csv", "w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    header = ["Codec", "Target kbps", "Actual kbps", "Size (MB)",
              "Encode rtime (s)", "Encode wall (s)", "VMAF mean", "VMAF min"]
    lines = ["| " + " | ".join(header) + " |",
             "|" + "---|" * len(header)]
    for row in rows:
        lines.append("| {codec} | {target_kbps} | {actual_kbps} | {size_mb} "
                     "| {encode_rtime_s} | {encode_wall_s} | {vmaf_mean} "
                     "| {vmaf_min} |".format(**row))
    (EX3 / "results.md").write_text("\n".join(lines) + "\n")


def write_chart(rows):
    codecs = ["vp8", "vp9", "h265", "av1"]
    colors = {"vp8": "#1f77b4", "vp9": "#2ca02c",
              "h265": "#ff7f0e", "av1": "#d62728"}
    labels = {"vp8": "VP8", "vp9": "VP9", "h265": "H.265", "av1": "AV1"}

    fig, (ax_vmaf, ax_time) = plt.subplots(1, 2, figsize=(12, 5))

    # Left: rate-distortion curve per codec.
    for codec in codecs:
        pts = sorted((r for r in rows if r["codec"] == codec),
                     key=lambda r: r["actual_kbps"])
        ax_vmaf.plot([r["actual_kbps"] for r in pts],
                     [r["vmaf_mean"] for r in pts],
                     marker="o", color=colors[codec], label=labels[codec])
    ax_vmaf.set_xlabel("Actual bitrate (kbps)")
    ax_vmaf.set_ylabel("VMAF (pooled mean)")
    ax_vmaf.set_title("Quality vs bitrate (BBB, first 20 s, 1080p30)")
    ax_vmaf.grid(alpha=0.3)
    ax_vmaf.legend()

    # Right: encode time per codec, grouped by target bitrate.
    width = 0.2
    x = range(len(BITRATES))
    for index, codec in enumerate(codecs):
        times = [next(r["encode_rtime_s"] for r in rows
                      if r["codec"] == codec and r["target_kbps"] == b)
                 for b in BITRATES]
        ax_time.bar([p + index * width for p in x], times, width,
                    color=colors[codec], label=labels[codec])
    ax_time.set_xticks([p + width * 1.5 for p in x])
    ax_time.set_xticklabels([f"{b} kbps" for b in BITRATES])
    ax_time.set_ylabel("Encoding time, ffmpeg rtime (s)")
    ax_time.set_title("Encoding time per codec (2-pass, 20 s @1080p30)")
    ax_time.grid(axis="y", alpha=0.3)
    ax_time.legend()

    fig.tight_layout()
    fig.savefig(EX3 / "codec_wars.png", dpi=150)


if __name__ == "__main__":
    sys.exit(main())
