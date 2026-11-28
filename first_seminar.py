import numpy as np
import subprocess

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