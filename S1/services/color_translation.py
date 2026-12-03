import subprocess

import numpy as np


class ColorTranslation:
    """Color conversion, resizing and JPEG coefficient ordering helpers."""

    def rgb_to_yuv(self, rgb):
        """Convert RGB samples to limited-range BT.601 YCbCr samples."""
        rgb = np.asarray(rgb)
        yuv = np.empty(rgb.shape)
        yuv[0] = 0.257 * rgb[0] + 0.504 * rgb[1] + 0.098 * rgb[2] + 16
        yuv[1] = -0.148 * rgb[0] - 0.291 * rgb[1] + 0.439 * rgb[2] + 128
        yuv[2] = 0.439 * rgb[0] - 0.368 * rgb[1] - 0.071 * rgb[2] + 128
        return yuv

    def yuv_to_rgb(self, yuv):
        """Convert limited-range BT.601 YCbCr samples back to RGB."""
        yuv = np.asarray(yuv, dtype=float)
        rgb = np.empty(yuv.shape)
        rgb[0] = (yuv[0] - 16) * 1.164 + 1.596 * (yuv[2] - 128)
        rgb[1] = (yuv[0] - 16) * 1.164 - 0.813 * (yuv[2] - 128) - 0.391 * (yuv[1] - 128)
        rgb[2] = (yuv[0] - 16) * 1.164 + 2.018 * (yuv[1] - 128)
        return rgb

    def resize_image(self, input_path, output_path, factor, algorithm="bicubic"):
        subprocess.run([
            "ffmpeg", "-y", "-i", input_path,
            "-vf", f"scale=iw/{factor}:ih/{factor}:flags={algorithm}",
            "-frames:v", "1", output_path,
        ], check=True)

    def zigzag(self, matrix):
        if matrix.shape != (8, 8):
            raise ValueError("The matrix must be 8x8")
        result = []
        for diagonal_index in range(15):
            diagonal = []
            for row in range(max(0, diagonal_index - 7), min(7, diagonal_index) + 1):
                diagonal.append(matrix[row, diagonal_index - row])
            if diagonal_index % 2 == 0:
                diagonal.reverse()
            result.extend(diagonal)
        return result

    def inverse_zigzag(self, values):
        if len(values) != 64:
            raise ValueError("The list must contain 64 values")
        matrix = np.empty((8, 8), dtype=np.asarray(values).dtype)
        index = 0
        for diagonal_index in range(15):
            diagonal = [
                (row, diagonal_index - row)
                for row in range(max(0, diagonal_index - 7), min(7, diagonal_index) + 1)
            ]
            if diagonal_index % 2 == 0:
                diagonal.reverse()
            for row, column in diagonal:
                matrix[row, column] = values[index]
                index += 1
        return matrix
