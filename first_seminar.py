import numpy as np
import subprocess
import numpy as np
from scipy.fft import dct, idct
from PIL import Image
import math
import os

class ColorTranslation:
    def rgb_to_yuv(self, rgb):
        """Convert an RGB triplet or a channel-first array of 0–255 samples."""
        #array filled empty with the shape of rgb entry
        yuv = np.empty(rgb.shape)
        #formula from t1 slides page 46, those are the bt601 standard values
        yuv[0] = 0.257 * rgb[0] + 0.504 * rgb[1] + 0.098 * rgb[2] + 16
        yuv[1] = -0.148 * rgb[0] - 0.291 * rgb[1] + 0.439 * rgb[2] + 128
        yuv[2] = 0.439 * rgb[0] - 0.368 * rgb[1] - 0.071 * rgb[2] + 128
        return yuv
    
    def yuv_to_rgb(self, yuv):
        """Convert a limited-range YCbCr triplet or channel-first array to RGB."""
        yuv = np.asarray(yuv, dtype=float)
        rgb = np.empty(yuv.shape)
        #formula from t1 slides page 46, those are the bt601 standard values
        rgb[0] = (yuv[0] - 16) * 1.164 + 1.596 * (yuv[2]-128)
        rgb[1] = (yuv[0] - 16) * 1.164 - 0.813 * (yuv[2]-128) - 0.391 * (yuv[1]-128)
        rgb[2] = (yuv[0] - 16) * 1.164 + 2.018 * (yuv[1]-128)
        return rgb
    
    def resize_image(self, input_path, output_path, factor, algorithm="bicubic"):
        subprocess.run([
        "ffmpeg",
        "-y",
        "-i", input_path,
        "-vf", f"scale=iw/{factor}:ih/{factor}:flags={algorithm}",
        "-frames:v", "1",
        output_path
    ], check=True)
            
    def zigzag(self, matrix):
        result = []
        n = 8

        if matrix.shape != (n, n):
            raise ValueError("The matrix must be 8x8")

        # Traverse the diagonals
        for s in range(2 * n - 1):
            diagonal = []
            for i in range(max(0, s - n + 1), min(n - 1, s) + 1):
                j = s - i
                diagonal.append(matrix[i, j])

            # Alternate the direction of each diagonal
            if s % 2 == 0:
                diagonal.reverse()

            result.extend(diagonal)

        return result

    def inverse_zigzag(self, values):
        n = 8

        if len(values) != n * n:
            raise ValueError("The list must contain 64 values")

        matrix = np.empty((n, n), dtype=np.asarray(values).dtype)
        index = 0

        for s in range(2 * n - 1):
            diagonal = []
            for i in range(max(0, s - n + 1), min(n - 1, s) + 1):
                j = s - i
                diagonal.append((i, j))

            if s % 2 == 0:
                diagonal.reverse()

            for i, j in diagonal:
                matrix[i, j] = values[index]
                index += 1

        return matrix

    # Question: Why this order?
    # Answer: Because it groups low-frequency DCT coefficients first and high-frequency coefficients at the end, 
    # making run-length encoding more efficient and improving JPEG compression.


class JPEGBlockCodec:

    # Standard JPEG luminance quantization table
    QY = np.array([
        [16, 11, 10, 16, 24, 40, 51, 61],
        [12, 12, 14, 19, 26, 58, 60, 55],
        [14, 13, 16, 24, 40, 57, 69, 56],
        [14, 17, 22, 29, 51, 87, 80, 62],
        [18, 22, 37, 56, 68, 109, 103, 77],
        [24, 35, 55, 64, 81, 104, 113, 92],
        [49, 64, 78, 87, 103, 121, 120, 101],
        [72, 92, 95, 98, 112, 100, 103, 99]
    ])

    def __init__(self, quality=50):
        self.Q = self.get_quantization_table(quality)
        self.quality = quality

    # Calculate the quantization table for a given quality
    def get_quantization_table(self, quality):
        if not 1 <= quality <= 100:
            raise ValueError("Quality must be between 1 and 100")

        if quality < 50:
            scale = 5000 / quality
        else:
            scale = 200 - 2 * quality

        table = np.floor((self.QY * scale + 50) / 100)

        return np.clip(table, 1, 255)

    # Apply 2D DCT-II
    def dct_2d(self, block):

        if block.shape != (8, 8):
            raise ValueError("Block must be 8x8")

        # Level shift
        block = block.astype(float) - 128

        # Apply DCT-II on both axes
        coefficients = dct(dct(block, axis=0, type=2, norm='ortho'),
                           axis=1, type=2, norm='ortho')

        return coefficients

    # Apply inverse 2D DCT
    def idct_2d(self, coefficients):

        block = idct(idct(coefficients, axis=0, type=2, norm='ortho'),
                     axis=1, type=2, norm='ortho')

        # Undo level shift
        block = block + 128

        return np.clip(block, 0, 255)

    # Quantization
    def quantize(self, coefficients):

        return np.round(coefficients / self.Q)

    # Inverse quantization
    def inverse_quantize(self, quantized):

        return quantized * self.Q

    # Encode an 8x8 block
    def encode(self, block):

        coefficients = self.dct_2d(block)
        quantized = self.quantize(coefficients)

        return quantized

    # Decode an encoded block
    def decode(self, quantized):

        coefficients = self.inverse_quantize(quantized)
        reconstructed = self.idct_2d(coefficients)

        return reconstructed

    # Question: Show what happens to the high-frequency coefficients when the quality goes down
    # Answer: As the quality factor decreases, quantization becomes more aggressive, reducing the magnitude and precision of DCT coefficients. 
    # High-frequency coefficients are particularly affected because their quantization table values are larger.

class RunLengthEncoding:

    def encode(self, values):

        if len(values) == 0:
            return []

        result = []

        current_value = values[0]
        count = 1

        for value in values[1:]:

            if value == current_value:
                count += 1

            else:
                result.append((current_value, count))

                current_value = value
                count = 1

        # Add the last sequence
        result.append((current_value, count))

        return result

    def decode(self, encoded):

        result = []

        for value, count in encoded:
            result.extend([value] * count)

        return result


class JPEGImageCodec:

    def __init__(self, quality=50):
        self.translator = ColorTranslation()
        self.jpeg = JPEGBlockCodec(quality)
        self.rle = RunLengthEncoding()

    # Divide image into 8x8 blocks
    def split_blocks(self, image):

        height, width = image.shape

        # Calculate padding needed
        pad_h = (8 - height % 8) % 8
        pad_w = (8 - width % 8) % 8

        # Extend borders to obtain multiples of 8
        padded = np.pad(
            image,
            ((0, pad_h), (0, pad_w)),
            mode="edge"
        )

        blocks = []

        for i in range(0, padded.shape[0], 8):
            for j in range(0, padded.shape[1], 8):

                block = padded[i:i+8, j:j+8]
                blocks.append(block)

        return blocks, image.shape, padded.shape

    # Reconstruct image from 8x8 blocks
    def merge_blocks(self, blocks, padded_shape, original_shape):

        height, width = padded_shape
        image = np.zeros((height, width))

        index = 0

        for i in range(0, height, 8):
            for j in range(0, width, 8):

                image[i:i+8, j:j+8] = blocks[index]
                index += 1

        # Remove padding
        original_h, original_w = original_shape

        return image[:original_h, :original_w]

    # Encode the complete image
    def encode_image(self, image):

        blocks, original_shape, padded_shape = self.split_blocks(image)

        compressed_blocks = []

        for block in blocks:

            # 1. DCT + Quantization
            quantized = self.jpeg.encode(block)

            # Convert coefficients to integers
            quantized = quantized.astype(int)

            # 2. Zigzag
            zigzag_values = self.translator.zigzag(quantized)

            # 3. Run-Length Encoding
            encoded = self.rle.encode(zigzag_values)

            compressed_blocks.append(encoded)

        return {
            "blocks": compressed_blocks,
            "original_shape": original_shape,
            "padded_shape": padded_shape
        }

    # Decode the complete image
    def decode_image(self, compressed):

        reconstructed_blocks = []

        for encoded in compressed["blocks"]:

            # 1. RLE decoding
            decoded_values = self.rle.decode(encoded)

            # 2. Inverse zigzag
            quantized = self.translator.inverse_zigzag(decoded_values)

            # 3. Inverse quantization + IDCT
            block = self.jpeg.decode(quantized)

            reconstructed_blocks.append(block)

        # Reconstruct complete image
        image = self.merge_blocks(
            reconstructed_blocks,
            compressed["padded_shape"],
            compressed["original_shape"]
        )

        return image

    # Count RLE symbols
    def compressed_size(self, compressed):

        total_pairs = sum(
            len(block) for block in compressed["blocks"]
        )

        # Each pair contains a value and a repetition count
        return total_pairs * 2

    # Calculate PSNR
    def calculate_psnr(self, original, reconstructed):
        if original.shape != reconstructed.shape:
            raise ValueError("PSNR requires images with the same shape")

        mse = np.mean(
            (original.astype(float) - reconstructed.astype(float)) ** 2
        )

        if mse == 0:
            return float("inf")

        return 10 * np.log10((255 ** 2) / mse)


class DWTCodec:
    def encode(self, image):
        height, width = image.shape
        image = np.pad(
            image.astype(float),
            ((0, height % 2), (0, width % 2)),
            mode="edge"
        )
        a = image[0::2, 0::2]
        b = image[0::2, 1::2]
        c = image[1::2, 0::2]
        d = image[1::2, 1::2]
        LL = (a + b + c + d) / 2
        LH = (a - b + c - d) / 2
        HL = (a + b - c - d) / 2
        HH = (a - b - c + d) / 2
        return {
            "LL": LL,
            "LH": LH,
            "HL": HL,
            "HH": HH,
            "original_shape": (height, width)
        }

    def decode(self, coefficients):
        LL = coefficients["LL"]
        LH = coefficients["LH"]
        HL = coefficients["HL"]
        HH = coefficients["HH"]
        height, width = LL.shape
        image = np.empty((height * 2, width * 2))
        image[0::2, 0::2] = (LL + LH + HL + HH) / 2
        image[0::2, 1::2] = (LL - LH + HL - HH) / 2
        image[1::2, 0::2] = (LL + LH - HL - HH) / 2
        image[1::2, 1::2] = (LL - LH - HL + HH) / 2
        original_h, original_w = coefficients["original_shape"]
        return image[:original_h, :original_w]

    def show_subbands(self, coefficients):
        import matplotlib.pyplot as plt

        fig, axes = plt.subplots(2, 2, figsize=(9, 6), layout="tight")
        for ax, band in zip(axes.flat, ("LL", "LH", "HL", "HH")):
            view = ax.imshow(coefficients[band], cmap="gray")
            ax.set_title(band)
            ax.axis("off")
            fig.colorbar(view, ax=ax, shrink=0.75)
        plt.show()


if __name__ == "__main__":

    translator = ColorTranslation()

    # Round trip using the rounded BT.601 coefficients from T1.
    rgb = np.array([255, 0, 0])
    yuv = translator.rgb_to_yuv(rgb)
    recovered_rgb = translator.yuv_to_rgb(yuv)
    print(f"RGB: {rgb}, YCbCr: {yuv}, recovered RGB: {recovered_rgb}")
    print(f"Round-trip error: {recovered_rgb - rgb}")
    print("The rounded coefficients make the two matrices approximate inverses.")

    # Resize images
    translator.resize_image("ex4/mamut.png", "half.png", 2)
    translator.resize_image("ex4/mamut.png", "quarter.png", 4)
    translator.resize_image("ex4/mamut.png", "eighth.png", 8)

    # Compare scaling algorithms
    translator.resize_image("ex4/mamut.png", "bicubic.png", 8, "bicubic")
    translator.resize_image("ex4/mamut.png", "neighbor.png", 8, "neighbor")

    # Create a test matrix
    matrix = np.arange(64).reshape(8, 8)

    # Convert matrix to zigzag list
    zigzag_list = translator.zigzag(matrix)

    print("Zigzag list:")
    print(zigzag_list)

    # Recover original matrix
    recovered_matrix = translator.inverse_zigzag(zigzag_list)

    print("Recovered matrix:")
    print(recovered_matrix)

    import matplotlib.pyplot as plt

    # Example 8x8 image block
    block = np.array([
        [255, 0, 255, 0, 255, 0, 255, 0],
        [0, 255, 0, 255, 0, 255, 0, 255],
        [255, 0, 255, 0, 255, 0, 255, 0],
        [0, 255, 0, 255, 0, 255, 0, 255],
        [255, 0, 255, 0, 255, 0, 255, 0],
        [0, 255, 0, 255, 0, 255, 0, 255],
        [255, 0, 255, 0, 255, 0, 255, 0],
        [0, 255, 0, 255, 0, 255, 0, 255]
    ], dtype=float)

    qualities = [90, 50, 10]

    fig, axes = plt.subplots(1, 3, figsize=(13, 4))

    for ax, quality in zip(axes, qualities):

        codec = JPEGBlockCodec(quality)

        encoded = codec.encode(block)

        ax.imshow(encoded, cmap="coolwarm")
        ax.set_title(f"Quality = {quality}")
        ax.set_xlabel("Horizontal frequency")
        ax.set_ylabel("Vertical frequency")

        # Count non-zero high-frequency coefficients
        high_freq = encoded[4:, 4:]
        nonzero = np.count_nonzero(high_freq)

        print(f"Quality {quality}:")
        print(f"Non-zero high-frequency coefficients: {nonzero}/16")
        print()

    plt.tight_layout()
    plt.show()


    rle = RunLengthEncoding()

    # Example input
    values = [15, 3, 0, 0, 0, 2, 0, 0, 5, 0, 0, 0, 0]

    # Encoding
    encoded = rle.encode(values)

    print("Original:")
    print(values)

    print("\nEncoded:")
    print(encoded)

    # Decoding
    decoded = rle.decode(encoded)

    print("\nDecoded:")
    print(decoded)

    print("\nCorrect reconstruction:")
    print(values == decoded)



    # Load original image in grayscale
    input_path = "ex4/mamut.png"

    original = np.array(
        Image.open(input_path).convert("L")
    )

    qualities = [90, 50, 10]

    results = []

    for quality in qualities:

        print(f"\nTesting quality {quality}...")

        codec = JPEGImageCodec(quality)

        # Encode
        compressed = codec.encode_image(original)

        # Decode
        reconstructed = codec.decode_image(compressed)

        # Measure the same 8-bit pixels that will be saved.
        output = np.clip(np.rint(reconstructed), 0, 255).astype(np.uint8)
        size = codec.compressed_size(compressed)
        psnr = codec.calculate_psnr(original, output)

        results.append((quality, size, psnr))

        Image.fromarray(output).save(
            f"reconstructed_q{quality}.png"
        )

    # Print results
    print("\nOUR JPEG IMPLEMENTATION")
    print("-" * 50)
    print(f"{'Quality':<12}{'RLE symbols':<18}{'PSNR (dB)':<12}")

    for quality, size, psnr in results:
        print(f"{quality:<12}{size:<18}{psnr:<12.2f}")


    
    # FFmpeg comparison
    ffmpeg_output = "ffmpeg_hard.jpg"

    height, width = original.shape
    subprocess.run([
        "ffmpeg",
        "-y",
        "-f", "rawvideo",
        "-pixel_format", "gray",
        "-video_size", f"{width}x{height}",
        "-i", "pipe:0",
        "-q:v", "31",
        "-frames:v", "1",
        ffmpeg_output
    ], input=original.tobytes(), check=True)

    # Read FFmpeg reconstructed image
    ffmpeg_image = np.array(
        Image.open(ffmpeg_output).convert("L")
    )

    # Calculate FFmpeg PSNR
    ffmpeg_psnr = JPEGImageCodec(50).calculate_psnr(
        original,
        ffmpeg_image
    )

    # Get actual file size in bytes
    ffmpeg_size = os.path.getsize(ffmpeg_output)

    print("\nFFMPEG RESULTS")
    print("-" * 50)
    print(f"Quality parameter: 31")
    print(f"File size: {ffmpeg_size} bytes")
    print(f"PSNR: {ffmpeg_psnr:.2f} dB")

    print(f"Mini-JPEG Q={results[-1][0]}: {results[-1][2]:.2f} dB, "
          f"{results[-1][1]} RLE symbols. "
          f"FFmpeg q:v=31: {ffmpeg_psnr:.2f} dB, {ffmpeg_size} bytes.")
    print("PSNR compares the reconstructions. A byte-size ratio requires a "
          "serialized mini-JPEG stream.")

    # Display original and reconstructed images
    fig, axes = plt.subplots(1, 5, figsize=(18, 5))

    axes[0].imshow(original, cmap="gray")
    axes[0].set_title("Original")

    for ax, quality in zip(axes[1:4], qualities):
        reconstructed = np.array(
            Image.open(f"reconstructed_q{quality}.png")
        )

        ax.imshow(reconstructed, cmap="gray")
        ax.set_title(f"Our JPEG Q={quality}")

    axes[4].imshow(ffmpeg_image, cmap="gray")
    axes[4].set_title("FFmpeg q:v=31")

    for ax in axes:
        ax.axis("off")

    plt.tight_layout()
    plt.show()

    #ex9
    codec = DWTCodec()
    coefficients = codec.encode(original)
    reconstructed = codec.decode(coefficients)
    print("DWT reconstruction correct:",np.allclose(original, reconstructed))
    codec.show_subbands(coefficients)
