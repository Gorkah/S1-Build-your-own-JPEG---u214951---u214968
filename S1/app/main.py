"""Runnable demonstration for the S1 seminar exercises."""

import os
import subprocess

import matplotlib.pyplot as plt
import numpy as np
from PIL import Image

from services import ColorTranslation, DWTCodec, JPEGBlockCodec, JPEGImageCodec, RunLengthEncoding


def main():
    translator = ColorTranslation()
    rgb = np.array([255, 0, 0])
    yuv = translator.rgb_to_yuv(rgb)
    recovered_rgb = translator.yuv_to_rgb(yuv)
    print(f"RGB: {rgb}, YCbCr: {yuv}, recovered RGB: {recovered_rgb}")
    print(f"Round-trip error: {recovered_rgb - rgb}")
    print("The rounded coefficients make the two matrices approximate inverses.")

    translator.resize_image("ex4/mamut.png", "half.png", 2)
    translator.resize_image("ex4/mamut.png", "quarter.png", 4)
    translator.resize_image("ex4/mamut.png", "eighth.png", 8)
    translator.resize_image("ex4/mamut.png", "bicubic.png", 8, "bicubic")
    translator.resize_image("ex4/mamut.png", "neighbor.png", 8, "neighbor")

    matrix = np.arange(64).reshape(8, 8)
    zigzag_list = translator.zigzag(matrix)
    print("Zigzag list:")
    print(zigzag_list)
    print("Recovered matrix:")
    print(translator.inverse_zigzag(zigzag_list))

    block = np.array([[255 if (row + column) % 2 == 0 else 0 for column in range(8)] for row in range(8)], dtype=float)
    qualities = [90, 50, 10]
    fig, axes = plt.subplots(1, 3, figsize=(13, 4))
    for ax, quality in zip(axes, qualities):
        encoded = JPEGBlockCodec(quality).encode(block)
        ax.imshow(encoded, cmap="coolwarm")
        ax.set_title(f"Quality = {quality}")
        ax.set_xlabel("Horizontal frequency")
        ax.set_ylabel("Vertical frequency")
        nonzero = np.count_nonzero(encoded[4:, 4:])
        print(f"Quality {quality}:")
        print(f"Non-zero high-frequency coefficients: {nonzero}/16")
        print()
    plt.tight_layout()
    plt.show()

    values = [15, 3, 0, 0, 0, 2, 0, 0, 5, 0, 0, 0, 0]
    rle = RunLengthEncoding()
    encoded = rle.encode(values)
    print("Original:")
    print(values)
    print("\nEncoded:")
    print(encoded)
    print("\nDecoded:")
    print(rle.decode(encoded))
    print("\nCorrect reconstruction:")
    print(values == rle.decode(encoded))

    original = np.array(Image.open("ex4/mamut.png").convert("L"))
    results = []
    for quality in qualities:
        print(f"\nTesting quality {quality}...")
        codec = JPEGImageCodec(quality)
        compressed = codec.encode_image(original)
        reconstructed = codec.decode_image(compressed)
        output = np.clip(np.rint(reconstructed), 0, 255).astype(np.uint8)
        size = codec.compressed_size(compressed)
        psnr = codec.calculate_psnr(original, output)
        results.append((quality, size, psnr))
        Image.fromarray(output).save(f"reconstructed_q{quality}.png")

    print("\nOUR JPEG IMPLEMENTATION")
    print("-" * 50)
    print(f"{'Quality':<12}{'RLE symbols':<18}{'PSNR (dB)':<12}")
    for quality, size, psnr in results:
        print(f"{quality:<12}{size:<18}{psnr:<12.2f}")

    ffmpeg_output = "ffmpeg_hard.jpg"
    height, width = original.shape
    subprocess.run([
        "ffmpeg", "-y", "-f", "rawvideo", "-pixel_format", "gray",
        "-video_size", f"{width}x{height}", "-i", "pipe:0", "-q:v", "31",
        "-frames:v", "1", ffmpeg_output,
    ], input=original.tobytes(), check=True)
    ffmpeg_image = np.array(Image.open(ffmpeg_output).convert("L"))
    ffmpeg_psnr = JPEGImageCodec(50).calculate_psnr(original, ffmpeg_image)
    ffmpeg_size = os.path.getsize(ffmpeg_output)
    print("\nFFMPEG RESULTS")
    print("-" * 50)
    print("Quality parameter: 31")
    print(f"File size: {ffmpeg_size} bytes")
    print(f"PSNR: {ffmpeg_psnr:.2f} dB")
    print(f"Mini-JPEG Q={results[-1][0]}: {results[-1][2]:.2f} dB, {results[-1][1]} RLE symbols. FFmpeg q:v=31: {ffmpeg_psnr:.2f} dB, {ffmpeg_size} bytes.")
    print("PSNR compares the reconstructions. A byte-size ratio requires a serialized mini-JPEG stream.")

    fig, axes = plt.subplots(1, 5, figsize=(18, 5))
    axes[0].imshow(original, cmap="gray")
    axes[0].set_title("Original")
    for ax, quality in zip(axes[1:4], qualities):
        ax.imshow(np.array(Image.open(f"reconstructed_q{quality}.png")), cmap="gray")
        ax.set_title(f"Our JPEG Q={quality}")
    axes[4].imshow(ffmpeg_image, cmap="gray")
    axes[4].set_title("FFmpeg q:v=31")
    for ax in axes:
        ax.axis("off")
    plt.tight_layout()
    plt.show()

    codec = DWTCodec()
    coefficients = codec.encode(original)
    reconstructed = codec.decode(coefficients)
    print("DWT reconstruction correct:", np.allclose(original, reconstructed))
    codec.show_subbands(coefficients)
