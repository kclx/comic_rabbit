from pathlib import Path
from typing import Sequence

from PIL import Image


class PdfSynthesizer:
    def __call__(self, image_files: Sequence[Path], output: Path) -> Path:
        return self.synthesize(image_files, output)

    def convert_to_rgb(self, path: Path) -> Image.Image:
        with Image.open(path) as img:
            if img.mode == "RGB":
                return img.copy()
            return img.convert("RGB")

    def synthesize(self, image_files: Sequence[Path], output: Path) -> Path:
        if not image_files:
            raise FileNotFoundError("未找到可用于合并的图片文件")

        first = self.convert_to_rgb(Path(image_files[0]))
        rest = [self.convert_to_rgb(Path(p)) for p in image_files[1:]]
        try:
            output.parent.mkdir(parents=True, exist_ok=True)
            first.save(output, save_all=True, append_images=rest)
        finally:
            first.close()
            for img in rest:
                img.close()
        return output


if __name__ == "__main__":
    synthesizer = PdfSynthesizer()
    path_list = [
        "data/manhuagui/恋爱之神/0001.webp",
        "data/manhuagui/恋爱之神/0002.webp",
        "data/manhuagui/恋爱之神/0003.webp",
        "data/manhuagui/恋爱之神/0004.webp",
        "data/manhuagui/恋爱之神/0005.webp",
        "data/manhuagui/恋爱之神/0006.webp",
        "data/manhuagui/恋爱之神/0007.webp",
        "data/manhuagui/恋爱之神/0008.webp",
        "data/manhuagui/恋爱之神/0009.webp",
        "data/manhuagui/恋爱之神/0010.webp",
        "data/manhuagui/恋爱之神/0011.webp",
        "data/manhuagui/恋爱之神/0012.webp",
        "data/manhuagui/恋爱之神/0013.webp",
        "data/manhuagui/恋爱之神/0014.webp",
        "data/manhuagui/恋爱之神/0015.webp",
        "data/manhuagui/恋爱之神/0016.webp",
        "data/manhuagui/恋爱之神/0017.webp",
        "data/manhuagui/恋爱之神/0018.webp",
        "data/manhuagui/恋爱之神/0019.webp",
        "data/manhuagui/恋爱之神/0020.webp",
        "data/manhuagui/恋爱之神/0021.webp",
        "data/manhuagui/恋爱之神/0022.webp",
        "data/manhuagui/恋爱之神/0023.webp",
        "data/manhuagui/恋爱之神/0024.webp",
        "data/manhuagui/恋爱之神/0025.webp",
        "data/manhuagui/恋爱之神/0026.webp",
        "data/manhuagui/恋爱之神/0027.webp",
        "data/manhuagui/恋爱之神/0028.webp",
        "data/manhuagui/恋爱之神/0029.webp",
        "data/manhuagui/恋爱之神/0030.webp",
        "data/manhuagui/恋爱之神/0031.webp",
        "data/manhuagui/恋爱之神/0032.webp",
        "data/manhuagui/恋爱之神/0033.webp",
        "data/manhuagui/恋爱之神/0034.webp",
        "data/manhuagui/恋爱之神/0035.webp",
        "data/manhuagui/恋爱之神/0036.webp",
        "data/manhuagui/恋爱之神/0037.webp",
        "data/manhuagui/恋爱之神/0038.webp",
        "data/manhuagui/恋爱之神/0039.webp",
        "data/manhuagui/恋爱之神/0040.webp",
        "data/manhuagui/恋爱之神/0041.webp",
        "data/manhuagui/恋爱之神/0042.webp",
        "data/manhuagui/恋爱之神/0043.webp",
        "data/manhuagui/恋爱之神/0044.webp",
        "data/manhuagui/恋爱之神/0045.webp",
        "data/manhuagui/恋爱之神/0046.webp",
        "data/manhuagui/恋爱之神/0047.webp",
        "data/manhuagui/恋爱之神/0048.webp",
        "data/manhuagui/恋爱之神/0049.webp",
        "data/manhuagui/恋爱之神/0050.webp",
        "data/manhuagui/恋爱之神/0051.webp",
        "data/manhuagui/恋爱之神/0052.webp",
        "data/manhuagui/恋爱之神/0053.webp",
        "data/manhuagui/恋爱之神/0054.webp",
        "data/manhuagui/恋爱之神/0055.webp",
        "data/manhuagui/恋爱之神/0056.webp",
        "data/manhuagui/恋爱之神/0057.webp",
        "data/manhuagui/恋爱之神/0058.webp",
        "data/manhuagui/恋爱之神/0059.webp",
        "data/manhuagui/恋爱之神/0060.webp",
        "data/manhuagui/恋爱之神/0061.webp",
        "data/manhuagui/恋爱之神/0062.webp",
        "data/manhuagui/恋爱之神/0063.webp",
        "data/manhuagui/恋爱之神/0064.webp",
        "data/manhuagui/恋爱之神/0065.webp",
        "data/manhuagui/恋爱之神/0066.webp",
        "data/manhuagui/恋爱之神/0067.webp",
        "data/manhuagui/恋爱之神/0068.webp",
        "data/manhuagui/恋爱之神/0069.webp",
        "data/manhuagui/恋爱之神/0070.webp",
        "data/manhuagui/恋爱之神/0071.webp",
        "data/manhuagui/恋爱之神/0072.webp",
        "data/manhuagui/恋爱之神/0073.webp",
        "data/manhuagui/恋爱之神/0074.webp",
        "data/manhuagui/恋爱之神/0075.webp",
        "data/manhuagui/恋爱之神/0076.webp",
        "data/manhuagui/恋爱之神/0077.webp",
        "data/manhuagui/恋爱之神/0078.webp",
        "data/manhuagui/恋爱之神/0079.webp",
        "data/manhuagui/恋爱之神/0080.webp",
        "data/manhuagui/恋爱之神/0081.webp",
        "data/manhuagui/恋爱之神/0082.webp",
        "data/manhuagui/恋爱之神/0083.webp",
        "data/manhuagui/恋爱之神/0084.webp",
        "data/manhuagui/恋爱之神/0085.webp",
    ]
    result = synthesizer(
        path_list,
        Path("output/merged.pdf"),
    )
    print(result)
