import numpy as np

from .color_translation import ColorTranslation
from .jpeg_block_codec import JPEGBlockCodec
from .run_length_encoding import RunLengthEncoding


class JPEGImageCodec:
    def __init__(self, quality=50):
        self.translator = ColorTranslation()
        self.jpeg = JPEGBlockCodec(quality)
        self.rle = RunLengthEncoding()

    def split_blocks(self, image):
        height, width = image.shape
        pad_h, pad_w = (8 - height % 8) % 8, (8 - width % 8) % 8
        padded = np.pad(image, ((0, pad_h), (0, pad_w)), mode="edge")
        blocks = [padded[i:i + 8, j:j + 8]
                  for i in range(0, padded.shape[0], 8)
                  for j in range(0, padded.shape[1], 8)]
        return blocks, image.shape, padded.shape

    def merge_blocks(self, blocks, padded_shape, original_shape):
        height, width = padded_shape
        image = np.zeros((height, width))
        index = 0
        for i in range(0, height, 8):
            for j in range(0, width, 8):
                image[i:i + 8, j:j + 8] = blocks[index]
                index += 1
        original_h, original_w = original_shape
        return image[:original_h, :original_w]

    def encode_image(self, image):
        blocks, original_shape, padded_shape = self.split_blocks(image)
        compressed_blocks = []
        for block in blocks:
            quantized = self.jpeg.encode(block).astype(int)
            compressed_blocks.append(self.rle.encode(self.translator.zigzag(quantized)))
        return {"blocks": compressed_blocks, "original_shape": original_shape, "padded_shape": padded_shape}

    def decode_image(self, compressed):
        reconstructed_blocks = []
        for encoded in compressed["blocks"]:
            decoded_values = self.rle.decode(encoded)
            quantized = self.translator.inverse_zigzag(decoded_values)
            reconstructed_blocks.append(self.jpeg.decode(quantized))
        return self.merge_blocks(reconstructed_blocks, compressed["padded_shape"], compressed["original_shape"])

    def compressed_size(self, compressed):
        return sum(len(block) for block in compressed["blocks"]) * 2

    def calculate_psnr(self, original, reconstructed):
        if original.shape != reconstructed.shape:
            raise ValueError("PSNR requires images with the same shape")
        mse = np.mean((original.astype(float) - reconstructed.astype(float)) ** 2)
        return float("inf") if mse == 0 else 10 * np.log10((255 ** 2) / mse)
