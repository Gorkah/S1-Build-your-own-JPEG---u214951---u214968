"""Safe extraction of the HLS bundles produced by /video/hls."""

from __future__ import annotations

import io
import re
import zipfile
from pathlib import Path

MAX_STREAM_BYTES = 1024 * 1024 * 1024
# Only flat .m3u8 playlists and .ts segments are written to disk.
_STREAM_MEMBER = re.compile(r"[A-Za-z0-9_]+\.(m3u8|ts)")


def extract_hls_bundle(bundle: bytes, destination: Path) -> None:
    """Unpack an HLS zip into ``destination``.

    Raises ValueError on any member that is not a flat .m3u8/.ts file
    (path traversal, other extensions) or when the total size exceeds
    MAX_STREAM_BYTES.
    """
    total = 0
    with zipfile.ZipFile(io.BytesIO(bundle)) as archive:
        members = [info for info in archive.infolist() if not info.is_dir()]
        for info in members:
            if not _STREAM_MEMBER.fullmatch(info.filename):
                raise ValueError(
                    f"Unsafe member in stream bundle: {info.filename}")
            total += info.file_size
            if total > MAX_STREAM_BYTES:
                raise ValueError("Stream bundle too large")
        destination.mkdir(parents=True)
        for info in members:
            (destination / info.filename).write_bytes(archive.read(info))
