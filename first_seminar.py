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
        return yub
    def yuv_to_rgb(self, yuv):
        rgb = np.empty(yub.shape)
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
    def zizag(self, matrix):
        result = []
    
if __name__ == "__main__":

    translator = ColorTranslation()

    # Resize images
    translator.resize_image("ex4/mamut.png", "half.png", 2)
    translator.resize_image("ex4/mamut.png", "quarter.png", 4)
    translator.resize_image("ex4/mamut.png", "eighth.png", 8)

    # Compare scaling algorithms
    translator.resize_image("ex4/mamut.png", "bicubic.png", 8, "bicubic")
    translator.resize_image("ex4/mamut.png", "neighbor.png", 8, "neighbor")