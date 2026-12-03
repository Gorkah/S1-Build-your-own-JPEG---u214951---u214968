"""Small HTTP adapter exposing the FFmpeg operations required by the API."""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse
import subprocess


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
            else:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", "image/png")
            self.send_header("Content-Length", str(len(output)))
            self.end_headers()
            self.wfile.write(output)
        except (ValueError, subprocess.SubprocessError) as exc:
            self.send_error(400, str(exc))

    def log_message(self, format, *args):
        print(f"[ffmpeg] {format % args}")


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8081), FFmpegHandler).serve_forever()
