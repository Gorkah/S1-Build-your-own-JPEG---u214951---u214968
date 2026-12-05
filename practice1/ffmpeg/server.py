"""Small HTTP adapter exposing the FFmpeg operations required by the API."""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import math
import os
import re
import tempfile
from urllib.parse import parse_qs, urlparse
import subprocess
import tempfile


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
        if self.path == "/health":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b'{"status":"ok"}')
            return
        self.send_error(404)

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
            elif parsed.path == "/video-chroma":
                output = run_video_chroma(content, values.get("subsampling", ""))
                content_type = "video/mp4"
            else:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(output)))
            self.end_headers()
            self.wfile.write(output)
        except (ValueError, subprocess.SubprocessError) as exc:
            self.send_error(400, str(exc))

    def log_message(self, format, *args):
        print(f"[ffmpeg] {format % args}")


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8081), FFmpegHandler).serve_forever()
