import numpy as np
import subprocess
import numpy as np
from scipy.fft import dct, idct

class ColorTranslation:
    def rgb_to_yuv(self, rgb):
        #array filled empty with the shape of rgb entry
        yuv = np.empty(rgb.shape)
        #formula from t1 slides page 46, those are the bt601 standard values
        yuv[0] = 0.257 * rgb[0] + 0.504 * rgb[1] + 0.098 * rgb[2] + 16
        yuv[1] = -0.148 * rgb[0] - 0.291 * rgb[1] + 0.439 * rgb[2] + 128
        yuv[2] = 0.439 * rgb[0] - 0.368 * rgb[1] - 0.071 * rgb[2] + 128
        return yuv
    
    def yuv_to_rgb(self, yuv):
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
        "-vf", f"scale=iw/{factor}:ih/{factor}",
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
        if not 1 <= quality <= 100:
            raise ValueError("Quality must be between 1 and 100")

        self.quality = quality
        self.Q = self.get_quantization_table(quality)

    # Calculate the quantization table for a given quality
    def get_quantization_table(self, quality):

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

    
if __name__ == "__main__":

    translator = ColorTranslation()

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
