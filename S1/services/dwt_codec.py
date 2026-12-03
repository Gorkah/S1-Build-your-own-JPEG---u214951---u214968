import numpy as np


class DWTCodec:
    def encode(self, image):
        height, width = image.shape
        image = np.pad(image.astype(float), ((0, height % 2), (0, width % 2)), mode="edge")
        a, b = image[0::2, 0::2], image[0::2, 1::2]
        c, d = image[1::2, 0::2], image[1::2, 1::2]
        return {
            "LL": (a + b + c + d) / 2,
            "LH": (a - b + c - d) / 2,
            "HL": (a + b - c - d) / 2,
            "HH": (a - b - c + d) / 2,
            "original_shape": (height, width),
        }

    def decode(self, coefficients):
        LL, LH, HL, HH = (coefficients[key] for key in ("LL", "LH", "HL", "HH"))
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
