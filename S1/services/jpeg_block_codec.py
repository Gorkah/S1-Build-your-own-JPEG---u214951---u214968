import numpy as np
from scipy.fft import dct, idct


class JPEGBlockCodec:
    QY = np.array([
        [16, 11, 10, 16, 24, 40, 51, 61], [12, 12, 14, 19, 26, 58, 60, 55],
        [14, 13, 16, 24, 40, 57, 69, 56], [14, 17, 22, 29, 51, 87, 80, 62],
        [18, 22, 37, 56, 68, 109, 103, 77], [24, 35, 55, 64, 81, 104, 113, 92],
        [49, 64, 78, 87, 103, 121, 120, 101], [72, 92, 95, 98, 112, 100, 103, 99],
    ])

    def __init__(self, quality=50):
        self.Q = self.get_quantization_table(quality)
        self.quality = quality

    def get_quantization_table(self, quality):
        if not 1 <= quality <= 100:
            raise ValueError("Quality must be between 1 and 100")
        scale = 5000 / quality if quality < 50 else 200 - 2 * quality
        return np.clip(np.floor((self.QY * scale + 50) / 100), 1, 255)

    def dct_2d(self, block):
        if block.shape != (8, 8):
            raise ValueError("Block must be 8x8")
        block = block.astype(float) - 128
        return dct(dct(block, axis=0, type=2, norm="ortho"), axis=1, type=2, norm="ortho")

    def idct_2d(self, coefficients):
        block = idct(idct(coefficients, axis=0, type=2, norm="ortho"), axis=1, type=2, norm="ortho")
        return np.clip(block + 128, 0, 255)

    def quantize(self, coefficients):
        return np.round(coefficients / self.Q)

    def inverse_quantize(self, quantized):
        return quantized * self.Q

    def encode(self, block):
        return self.quantize(self.dct_2d(block))

    def decode(self, quantized):
        return self.idct_2d(self.inverse_quantize(quantized))
