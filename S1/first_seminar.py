"""Backward-compatible entry point for the original S1 seminar script."""

import subprocess

from app.main import main
from services import (
    ColorTranslation,
    DWTCodec,
    JPEGBlockCodec,
    JPEGImageCodec,
    RunLengthEncoding,
)

__all__ = [
    "ColorTranslation", "DWTCodec", "JPEGBlockCodec", "JPEGImageCodec",
    "RunLengthEncoding", "main",
]


if __name__ == "__main__":
    main()
