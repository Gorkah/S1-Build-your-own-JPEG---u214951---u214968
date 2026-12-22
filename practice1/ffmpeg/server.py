"""Small HTTP adapter exposing the FFmpeg operations required by the API."""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import json
import math
import os
import re
import tempfile
from urllib.parse import parse_qs, urlparse
import subprocess
import sys
import tempfile
import zipfile


def list_codecs() -> list[str]:
    completed = subprocess.run(
        ["ffmpeg", "-hide_banner", "-codecs"],
        capture_output=True, text=True, check=True, timeout=3,
    )
    codecs = re.findall(
        r"^[ \t]*(?:D[.E]|\.E)[VASDT.][I.][L.][S.][ \t]+([\w.-]+)[ \t]+",
        completed.stdout,
        re.MULTILINE,
    )
    if not codecs:
        raise ValueError("FFmpeg reported no available codecs")
    return codecs


def run_ffmpeg(content: bytes, filters: str) -> bytes:
    command = [
        "ffmpeg", "-hide_banner", "-loglevel", "error",
        "-i", "pipe:0", "-vf", filters,
        "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "pipe:1",
    ]
    completed = subprocess.run(command, input=content, capture_output=True, check=False)
    if completed.returncode != 0:
        raise ValueError(completed.stderr.decode(errors="replace"))
    return completed.stdout


def run_video_resolution(content: bytes, width: int, height: int) -> bytes:
    source = tempfile.NamedTemporaryFile(suffix=".mp4", delete=False)
    try:
        source.write(content)
        source.close()
        command = [
            "ffmpeg", "-hide_banner", "-loglevel", "error",
            "-i", source.name, "-vf", f"scale={width}:{height}:flags=lanczos",
            "-c:v", "libx264", "-preset", "fast", "-crf", "23",
            "-c:a", "aac", "-movflags", "frag_keyframe+empty_moov",
            "-f", "mp4", "pipe:1",
        ]
        completed = subprocess.run(command, capture_output=True, check=False)
    finally:
        os.unlink(source.name)
    if completed.returncode != 0:
        raise ValueError(completed.stderr.decode(errors="replace"))
    return completed.stdout


def run_video_chroma(content: bytes, subsampling: str) -> bytes:
    pixel_formats = {"4:4:4": "yuv444p", "4:2:2": "yuv422p", "4:2:0": "yuv420p"}
    pixel_format = pixel_formats.get(subsampling)
    if pixel_format is None:
        raise ValueError("Invalid video chroma subsampling")
    source = tempfile.NamedTemporaryFile(suffix=".mp4", delete=False)
    try:
        source.write(content)
        source.close()
        command = [
            "ffmpeg", "-hide_banner", "-loglevel", "error",
            "-i", source.name, "-vf", f"format={pixel_format}",
            "-c:v", "libx264", "-preset", "fast", "-crf", "23",
            "-pix_fmt", pixel_format, "-c:a", "aac",
            "-movflags", "frag_keyframe+empty_moov", "-f", "mp4", "pipe:1",
        ]
        completed = subprocess.run(command, capture_output=True, check=False)
    finally:
        os.unlink(source.name)
    if completed.returncode != 0:
        raise ValueError(completed.stderr.decode(errors="replace"))
    return completed.stdout


def run_motion_vectors(content: bytes) -> bytes:
    source = tempfile.NamedTemporaryFile(suffix=".mp4", delete=False)
    try:
        source.write(content)
        source.close()
        with tempfile.TemporaryDirectory() as directory:
            output = os.path.join(directory, "motion_vectors.mp4")
            command = [
                "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                "-flags2", "+export_mvs", "-export_side_data", "venc_params",
                "-t", "10", "-i", source.name,
                "-vf", "codecview=mv=pf+bf+bb:block=1", "-an",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
                "-pix_fmt", "yuv420p", "-movflags", "+faststart", output,
            ]
            completed = subprocess.run(command, capture_output=True, check=False)
            if completed.returncode != 0:
                raise ValueError(completed.stderr.decode(errors="replace"))
            with open(output, "rb") as handle:
                return handle.read()
    finally:
        os.unlink(source.name)


def run_yuv_histogram(content: bytes) -> bytes:
    source = tempfile.NamedTemporaryFile(suffix=".mp4", delete=False)
    try:
        source.write(content)
        source.close()
        with tempfile.TemporaryDirectory() as directory:
            output = os.path.join(directory, "yuv_histogram.mp4")
            command = [
                "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                "-t", "10", "-i", source.name,
                "-filter_complex",
                "[0:v]scale=-2:720,split[v][h];"
                "[h]histogram=display_mode=stack:level_height=200,scale=-2:720[hist];"
                "[v][hist]hstack,format=yuv420p",
                "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
                "-pix_fmt", "yuv420p", "-movflags", "+faststart", output,
            ]
            completed = subprocess.run(command, capture_output=True, check=False)
            if completed.returncode != 0:
                raise ValueError(completed.stderr.decode(errors="replace"))
            with open(output, "rb") as handle:
                return handle.read()
    finally:
        os.unlink(source.name)


def run_gop(content: bytes, gop: int, bframes: int) -> dict:
    if not (1 <= gop <= 600):
        raise ValueError("Invalid GOP size")
    if not (0 <= bframes <= 16):
        raise ValueError("Invalid B-frames count")
    source = tempfile.NamedTemporaryFile(suffix=".mp4", delete=False)
    try:
        source.write(content)
        source.close()
        with tempfile.TemporaryDirectory() as directory:
            output = os.path.join(directory, "gop.mp4")
            # -sc_threshold 0 keeps x264 from adding I-frames at scene cuts and
            # -b_strategy 0 forces exactly `bframes` B-frames, so the GOP really
            # is -g/-bf as requested.
            command = [
                "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                "-t", "10", "-i", source.name, "-an",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
                "-g", str(gop), "-keyint_min", str(gop),
                "-sc_threshold", "0", "-bf", str(bframes), "-b_strategy", "0",
                output,
            ]
            completed = subprocess.run(command, capture_output=True, check=False)
            if completed.returncode != 0:
                raise ValueError(completed.stderr.decode(errors="replace"))
            probe = subprocess.run(
                ["ffprobe", "-v", "error", "-select_streams", "v:0",
                 "-show_entries", "frame=pict_type,pkt_size", "-of", "json", output],
                capture_output=True, text=True, check=False,
            )
            if probe.returncode != 0:
                raise ValueError(probe.stderr)
            frames = json.loads(probe.stdout).get("frames", [])
    finally:
        os.unlink(source.name)

    result_frames = [
        {"index": index, "type": frame.get("pict_type"), "size": int(frame.get("pkt_size", 0))}
        for index, frame in enumerate(frames)
    ]
    sequence = "".join(frame["type"] for frame in result_frames)
    summary = {}
    for pict_type in ("I", "P", "B"):
        sizes = [frame["size"] for frame in result_frames if frame["type"] == pict_type]
        summary[pict_type] = {
            "count": len(sizes),
            "avg_size": round(sum(sizes) / len(sizes)) if sizes else 0,
        }
    return {
        "gop": gop,
        "bframes": bframes,
        "frame_count": len(result_frames),
        "total_size": sum(frame["size"] for frame in result_frames),
        "sequence": sequence,
        "summary": summary,
        "frames": result_frames,
    }


CONVERT_CODECS = {
    # codec -> (output suffix, video encoder args, audio args, extra output args)
    # "-ac 2" downmixes to stereo: aac rejects sources without a standard
    # channel layout (e.g. raw "6 channels") and opus benefits from it too.
    "h264": ("mp4", ["-c:v", "libx264", "-preset", "fast"],
             ["-c:a", "aac", "-ac", "2", "-b:a", "128k"], ["-movflags", "+faststart"]),
    "vp8": ("webm", ["-c:v", "libvpx", "-deadline", "good", "-cpu-used", "4"],
            ["-c:a", "libopus", "-ac", "2", "-b:a", "128k"], []),
    "vp9": ("webm", ["-c:v", "libvpx-vp9", "-deadline", "good", "-cpu-used", "4", "-row-mt", "1"],
            ["-c:a", "libopus", "-ac", "2", "-b:a", "128k"], []),
    "h265": ("mp4", ["-c:v", "libx265", "-preset", "fast", "-tag:v", "hvc1"],
             ["-c:a", "aac", "-ac", "2", "-b:a", "128k"], ["-movflags", "+faststart"]),
    "av1": ("mp4", ["-c:v", "libsvtav1", "-preset", "8"],
            ["-c:a", "aac", "-ac", "2", "-b:a", "128k"], ["-movflags", "+faststart"]),
}


def _run_ffmpeg(args: list[str], timeout: float = 600.0) -> None:
    """Runs ffmpeg with the shared flags, raising ValueError on failure."""
    completed = subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *args],
        capture_output=True, check=False, timeout=timeout,
    )
    if completed.returncode != 0:
        raise ValueError(completed.stderr.decode(errors="replace"))


def _probe_video_file(path: str) -> dict:
    """Width, height and duration of the first video stream of a file."""
    completed = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=codec_type,width,height,profile,level"
         ":format=duration",
         "-print_format", "json", path],
        capture_output=True, text=True, check=False,
    )
    if completed.returncode != 0:
        raise ValueError(completed.stderr)
    data = json.loads(completed.stdout)
    streams = [s for s in data.get("streams", []) if s.get("codec_type") == "video"]
    if not streams:
        raise ValueError("The uploaded file has no video stream")
    return {
        "width": streams[0].get("width"),
        "height": streams[0].get("height"),
        "profile": streams[0].get("profile"),
        "level": streams[0].get("level"),
        "duration": float(data.get("format", {}).get("duration") or 0),
    }


def build_encode_args(codec: str, bitrate: int, height: int | None = None,
                      gop_seconds: int | None = None) -> tuple[str, list[str]]:
    """Output args for one encode with the CONVERT_CODECS settings.

    ``height`` adds a scale filter and ``gop_seconds`` caps the VBR and
    forces keyframes every N seconds (encoding-ladder rungs for HLS).
    """
    suffix, video_args, audio_args, extra_args = CONVERT_CODECS[codec]
    args = [*video_args, "-b:v", f"{bitrate}k"]
    if height is not None:
        args += ["-vf", f"scale=-2:{height}"]
    if gop_seconds is not None:
        args += ["-maxrate", f"{bitrate * 11 // 10}k",
                 "-bufsize", f"{bitrate * 3 // 2}k",
                 "-force_key_frames", f"expr:gte(t,n_forced*{gop_seconds})"]
    return suffix, args + audio_args + extra_args


def run_convert(content: bytes, codec: str, bitrate: int) -> tuple[bytes, str]:
    if codec not in CONVERT_CODECS:
        raise ValueError("Invalid codec")
    if not (100 <= bitrate <= 20000):
        raise ValueError("Invalid bitrate")
    suffix, output_args = build_encode_args(codec, bitrate)
    source = tempfile.NamedTemporaryFile(suffix=".mp4", delete=False)
    try:
        source.write(content)
        source.close()
        with tempfile.TemporaryDirectory() as directory:
            output = os.path.join(directory, f"converted.{suffix}")
            _run_ffmpeg([
                "-i", source.name, "-map", "0:v:0", "-map", "0:a:0?",
                *output_args, output,
            ])
            with open(output, "rb") as handle:
                return handle.read(), suffix
    finally:
        os.unlink(source.name)


# Encoding ladder: (height, video kbps). Audio is 128k stereo in every rung.
LADDER = [(1080, 4500), (720, 2500), (480, 1200), (360, 700)]


def _encode_ladder(source_path: str, codec: str, directory: str) -> list[dict]:
    """Encodes every applicable LADDER rung of ``source_path`` into
    ``directory``. Returns one manifest entry per rung including its path."""
    # Rungs taller than the source make no sense; keep at least the last.
    src_height = _probe_video_file(source_path)["height"] or 0
    rungs = [(h, b) for h, b in LADDER if h <= src_height] or [LADDER[-1]]
    manifest = []
    for height, kbps in rungs:
        suffix, output_args = build_encode_args(
            codec, kbps, height=height, gop_seconds=2)
        output = os.path.join(directory, f"{height}p.{suffix}")
        _run_ffmpeg([
            "-i", source_path, "-map", "0:v:0", "-map", "0:a:0?",
            *output_args, output,
        ], timeout=1800)
        info = _probe_video_file(output)
        size = os.path.getsize(output)
        manifest.append({
            "height": height,
            "width": info["width"],
            "profile": info["profile"],
            "level": info["level"],
            "target_kbps": kbps,
            "actual_kbps": round(size * 8 / info["duration"] / 1000, 1),
            "size_bytes": size,
            "file": f"{height}p.{suffix}",
            "path": output,
        })
    return manifest


def run_ladder(content: bytes, codec: str) -> bytes:
    """Encodes every LADDER rung and returns a ZIP plus a ladder.json manifest."""
    if codec not in CONVERT_CODECS:
        raise ValueError("Invalid codec")
    source = tempfile.NamedTemporaryFile(suffix=".mp4", delete=False)
    try:
        source.write(content)
        source.close()
        with tempfile.TemporaryDirectory() as directory:
            manifest = _encode_ladder(source.name, codec, directory)
            public = [{key: value for key, value in rung.items()
                       if key not in {"path", "profile", "level"}}
                      for rung in manifest]
            buffer = io.BytesIO()
            with zipfile.ZipFile(buffer, "w", zipfile.ZIP_STORED) as bundle:
                for rung in manifest:
                    bundle.write(rung["path"], rung["file"])
                bundle.writestr("ladder.json", json.dumps(public, indent=2))
            return buffer.getvalue()
    finally:
        os.unlink(source.name)


def build_master_playlist(variants: list[dict]) -> str:
    """master.m3u8 text; variants are emitted highest resolution first."""
    lines = ["#EXTM3U", "#EXT-X-VERSION:3"]
    for variant in sorted(variants, key=lambda v: v["height"], reverse=True):
        lines.append(
            f'#EXT-X-STREAM-INF:BANDWIDTH={variant["bandwidth"]},'
            f'AVERAGE-BANDWIDTH={variant["average_bandwidth"]},'
            f'RESOLUTION={variant["width"]}x{variant["height"]},'
            f'CODECS="{variant["codecs"]}"')
        lines.append(variant["uri"])
    return "\n".join(lines) + "\n"


# H.264 profile_idc for the CODECS attribute of master playlists.
H264_PROFILES = {"Baseline": "42", "Main": "4d", "High": "64"}


def _hls_variant(directory: str, rung: dict, playlist: str) -> dict:
    """BANDWIDTH/AVERAGE-BANDWIDTH/CODECS of one variant, from its segments."""
    durations = [float(x) for x in re.findall(
        r"#EXTINF:([\d.]+)", open(os.path.join(directory, playlist)).read())]
    segments = sorted(f for f in os.listdir(directory)
                      if re.fullmatch(rf"{rung['height']}p_\d+\.ts", f))
    sizes = [os.path.getsize(os.path.join(directory, s)) for s in segments]
    total_seconds = sum(durations) or 1
    average = sum(sizes) * 8 / total_seconds
    # Peak ignores sub-second tail segments (a 1-frame tail would report a
    # huge bits/s and break ABR level choice in hls.js).
    full = [size * 8 / duration for size, duration in zip(sizes, durations)
            if duration >= 1.0]
    peak = max(full) if full else average
    profile = H264_PROFILES.get(rung.get("profile"), "64")
    level = int(rung.get("level") or 40)
    return {
        "height": rung["height"],
        "width": rung["width"],
        "bandwidth": int(peak),
        "average_bandwidth": int(average),
        "codecs": f"avc1.{profile}00{level:02x},mp4a.40.2",
        "uri": playlist,
    }


def run_hls(content: bytes) -> bytes:
    """H.264 ladder packaged as VOD HLS (rungs + master), returned as a ZIP."""
    source = tempfile.NamedTemporaryFile(suffix=".mp4", delete=False)
    try:
        source.write(content)
        source.close()
        with tempfile.TemporaryDirectory() as directory:
            manifest = _encode_ladder(source.name, "h264", directory)
            variants = []
            for rung in manifest:
                playlist = f"{rung['height']}p.m3u8"
                # Segments are cut on the rung's fixed 2 s keyframes.
                _run_ffmpeg([
                    "-i", rung["path"], "-c", "copy", "-f", "hls",
                    "-hls_time", "2", "-hls_playlist_type", "vod",
                    "-hls_segment_type", "mpegts",
                    "-hls_segment_filename",
                    os.path.join(directory, f"{rung['height']}p_%03d.ts"),
                    os.path.join(directory, playlist),
                ])
                variants.append(_hls_variant(directory, rung, playlist))
            buffer = io.BytesIO()
            with zipfile.ZipFile(buffer, "w", zipfile.ZIP_STORED) as bundle:
                bundle.writestr(
                    "master.m3u8", build_master_playlist(variants))
                for name in sorted(os.listdir(directory)):
                    if name.endswith((".m3u8", ".ts")):
                        bundle.write(os.path.join(directory, name), name)
            return buffer.getvalue()
    finally:
        os.unlink(source.name)


def probe_video(content: bytes) -> dict:
    source = tempfile.NamedTemporaryFile(suffix=".mp4", delete=False)
    try:
        source.write(content)
        source.close()
        command = [
            "ffprobe", "-v", "error", "-print_format", "json",
            "-show_streams", "-show_format", source.name,
        ]
        completed = subprocess.run(command, capture_output=True, text=True, check=False)
        if completed.returncode != 0:
            raise ValueError(completed.stderr)
        raw = json.loads(completed.stdout)
    finally:
        os.unlink(source.name)

    video_stream = next(
        (stream for stream in raw.get("streams", []) if stream.get("codec_type") == "video"),
        None,
    )
    if video_stream is None:
        raise ValueError("The uploaded file has no video stream")

    return {
        "codec": video_stream.get("codec_name"),
        "profile": video_stream.get("profile"),
        "level": video_stream.get("level"),
        "bitrate": int(video_stream["bit_rate"]) if video_stream.get("bit_rate") else None,
        "fps": video_stream.get("avg_frame_rate"),
        "pix_fmt": video_stream.get("pix_fmt"),
        "duration": float(video_stream["duration"]) if video_stream.get("duration") else float(raw.get("format", {}).get("duration", 0)),
        "width": video_stream.get("width"),
        "height": video_stream.get("height"),
        "format": raw.get("format", {}).get("format_name"),
        "file_size": int(raw.get("format", {}).get("size", 0)),
    }


def package_bbb(content: bytes) -> bytes:
    source = tempfile.NamedTemporaryFile(suffix=".mp4", delete=False)
    source.write(content)
    source.close()
    try:
        with tempfile.TemporaryDirectory() as directory:
            video = os.path.join(directory, "bbb_20s_video.mp4")
            aac = os.path.join(directory, "bbb_audio_aac_mono.m4a")
            mp3 = os.path.join(directory, "bbb_audio_mp3_stereo.mp3")
            ac3 = os.path.join(directory, "bbb_audio_ac3.ac3")
            final = os.path.join(directory, "bbb_20s_4tracks.mp4")
            commands = [
                ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", source.name,
                 "-t", "20", "-an", "-c:v", "libx264", "-preset", "fast", "-crf", "23", video],
                ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", source.name,
                 "-t", "20", "-vn", "-c:a", "aac", "-ac", "1", "-b:a", "128k", aac],
                ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", source.name,
                 "-t", "20", "-vn", "-c:a", "libmp3lame", "-ac", "2", "-b:a", "64k", mp3],
                ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", source.name,
                 "-t", "20", "-vn", "-c:a", "ac3", "-ac", "2", "-b:a", "192k", ac3],
            ]
            for command in commands:
                completed = subprocess.run(command, capture_output=True, check=False)
                if completed.returncode != 0:
                    raise ValueError(completed.stderr.decode(errors="replace"))
            mux = [
                "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                "-i", video, "-i", aac, "-i", mp3, "-i", ac3,
                "-map", "0:v:0", "-map", "1:a:0", "-map", "2:a:0", "-map", "3:a:0",
                "-c", "copy", "-metadata:s:a:0", "title=AAC mono",
                "-metadata:s:a:1", "title=MP3 stereo low bitrate",
                "-metadata:s:a:2", "title=AC3 stereo", final,
            ]
            completed = subprocess.run(mux, capture_output=True, check=False)
            if completed.returncode != 0:
                raise ValueError(completed.stderr.decode(errors="replace"))
            return open(final, "rb").read()
    finally:
        os.unlink(source.name)


def probe_tracks(content: bytes) -> dict:
    source = tempfile.NamedTemporaryFile(suffix=".mp4", delete=False)
    try:
        source.write(content)
        source.close()
        command = [
            "ffprobe", "-v", "error", "-print_format", "json",
            "-show_streams", source.name,
        ]
        completed = subprocess.run(command, capture_output=True, text=True, check=False)
        if completed.returncode != 0:
            raise ValueError(completed.stderr)
        raw = json.loads(completed.stdout)
    finally:
        os.unlink(source.name)

    tracks = [
        {
            "index": stream.get("index"),
            "type": stream.get("codec_type"),
            "codec": stream.get("codec_name"),
        }
        for stream in raw.get("streams", [])
    ]
    return {"track_count": len(tracks), "tracks": tracks}


def encode_to_file(source: str, destination: str, codec: str, parameter: str) -> None:
    if codec == "jpeg":
        command = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", source,
                   "-vf", "format=gray", "-frames:v", "1", "-c:v", "mjpeg",
                   "-q:v", parameter, destination]
    else:
        command = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", source,
                   "-vf", "format=gray", "-frames:v", "1", "-c:v", "jpeg2000",
                   "-layer_rates", parameter, destination]
    completed = subprocess.run(command, capture_output=True, check=False)
    if completed.returncode != 0:
        raise ValueError(completed.stderr.decode(errors="replace"))


def calculate_metrics(encoded: str, reference: str) -> dict[str, float]:
    metrics = {}
    for metric, pattern in (("psnr", r"average:([0-9.]+|inf)"), ("ssim", r"All:([0-9.]+)")):
        command = [
            "ffmpeg", "-hide_banner", "-i", encoded, "-i", reference,
            "-filter_complex", f"[0:v]format=gray[test];[1:v]format=gray[ref];[test][ref]{metric}",
            "-frames:v", "1", "-f", "null", "-",
        ]
        completed = subprocess.run(command, capture_output=True, text=True, check=False)
        if completed.returncode != 0:
            raise ValueError(completed.stderr)
        match = re.search(pattern, completed.stderr)
        if not match:
            raise ValueError(f"Could not parse {metric} from FFmpeg output")
        metrics[metric] = float("inf") if match.group(1) == "inf" else float(match.group(1))
    return metrics


def battle(content: bytes, target_size: int) -> dict:
    if target_size <= 0:
        raise ValueError("target_size must be positive")
    with tempfile.TemporaryDirectory() as directory:
        reference = os.path.join(directory, "reference.png")
        with open(reference, "wb") as handle:
            handle.write(content)

        candidates = {
            "jpeg": [(str(q), ".jpg") for q in range(2, 32)],
            "jpeg2000": [(str(rate), ".jp2") for rate in (1, 2, 3, 5, 8, 12, 16, 20, 25, 30, 40, 50, 60, 80, 100)],
        }
        results = {}
        for codec, parameters in candidates.items():
            best = None
            for parameter, extension in parameters:
                encoded = os.path.join(directory, f"{codec}_{parameter}{extension}")
                encode_to_file(reference, encoded, "jpeg" if codec == "jpeg" else "jpeg2000", parameter)
                size = os.path.getsize(encoded)
                distance = abs(size - target_size)
                if best is None or distance < best["distance"]:
                    best = {"path": encoded, "size": size, "parameter": parameter, "distance": distance}
            metrics = calculate_metrics(best["path"], reference)
            results[codec] = {
                "size": best["size"],
                "psnr": None if math.isinf(metrics["psnr"]) else metrics["psnr"],
                "ssim": metrics["ssim"],
                "parameter": int(best["parameter"]),
            }
        return {"target_size": target_size, "jpeg": results["jpeg"], "jpeg2000": results["jpeg2000"]}


class FFmpegHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path != "/health":
            self.send_error(404)
            return

        payload = {"status": "ok"}
        if parse_qs(parsed.query).get("codecs") == ["1"]:
            try:
                payload["codecs"] = list_codecs()
            except (OSError, subprocess.SubprocessError, ValueError) as exc:
                print(f"[ffmpeg] codec probe failed: {exc}", file=sys.stderr)
                self.send_error(503, "FFmpeg codec probe failed")
                return

        output = json.dumps(payload).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(output)))
        self.end_headers()
        self.wfile.write(output)

    def do_POST(self):
        parsed = urlparse(self.path)
        values = {key: items[0] for key, items in parse_qs(parsed.query).items()}
        length = int(self.headers.get("Content-Length", "0"))
        content = self.rfile.read(length)
        try:
            content_type = "image/png"
            if parsed.path == "/resize":
                factor = float(values.get("factor", "2"))
                algorithm = values.get("algorithm", "bicubic")
                if factor <= 0 or algorithm not in {"bicubic", "neighbor"}:
                    raise ValueError("Invalid resize parameters")
                output = run_ffmpeg(content, f"scale=iw/{factor}:ih/{factor}:flags={algorithm}")
            elif parsed.path == "/chroma":
                formats = {"4:4:4": "yuv444p", "4:2:2": "yuv422p", "4:2:0": "yuv420p"}
                subsampling = values.get("subsampling", "4:4:4")
                if subsampling not in formats:
                    raise ValueError("Invalid chroma subsampling")
                output = run_ffmpeg(content, f"format={formats[subsampling]}")
            elif parsed.path == "/battle":
                output = json.dumps(battle(content, int(values.get("target_size", "0")))).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(output)))
                self.end_headers()
                self.wfile.write(output)
                return
            elif parsed.path == "/resolution":
                width = int(values.get("width", "0"))
                height = int(values.get("height", "0"))
                if not (1 <= width <= 3840 and 1 <= height <= 2160):
                    raise ValueError("Invalid video resolution")
                output = run_video_resolution(content, width, height)
                content_type = "video/mp4"
            elif parsed.path == "/motion-vectors":
                output = run_motion_vectors(content)
                content_type = "video/mp4"
            elif parsed.path == "/yuv-histogram":
                output = run_yuv_histogram(content)
                content_type = "video/mp4"
            elif parsed.path == "/video-chroma":
                output = run_video_chroma(content, values.get("subsampling", ""))
                content_type = "video/mp4"
            elif parsed.path == "/gop":
                output = json.dumps(
                    run_gop(
                        content,
                        int(values.get("gop", "250")),
                        int(values.get("bframes", "2")),
                    )
                ).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(output)))
                self.end_headers()
                self.wfile.write(output)
                return
            elif parsed.path == "/convert":
                output, container = run_convert(
                    content,
                    values.get("codec", ""),
                    int(values.get("bitrate", "2000")),
                )
                content_type = "video/webm" if container == "webm" else "video/mp4"
            elif parsed.path == "/ladder":
                output = run_ladder(content, values.get("codec", "h264"))
                content_type = "application/zip"
            elif parsed.path == "/hls":
                output = run_hls(content)
                content_type = "application/zip"
            elif parsed.path == "/video-info":
                output = json.dumps(probe_video(content)).encode()
                content_type = "application/json"
            elif parsed.path == "/bbb-package":
                output = package_bbb(content)
                content_type = "video/mp4"
            elif parsed.path == "/track-info":
                output = json.dumps(probe_tracks(content)).encode()
                content_type = "application/json"
            else:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(output)))
            self.end_headers()
            self.wfile.write(output)
        except (ValueError, subprocess.SubprocessError) as exc:
            print(f"[ffmpeg] error: {exc}", file=sys.stderr)
            self.send_error(400, "Invalid input")

    def log_message(self, format, *args):
        print(f"[ffmpeg] {format % args}")


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8081), FFmpegHandler).serve_forever()
