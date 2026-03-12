from pathlib import Path
from typing import Sequence

from PIL import Image


class PdfSynthesizer:
    """将图片文件序列合成为一个 PDF 文件。
    ```python
    from pathlib import Path
    from src.pdf_synthesizer import PdfSynthesizer

    synthesizer = PdfSynthesizer()
    result = synthesizer.synthesize(
        [Path("001.jpg"), Path("002.png"), Path("003.webp")],
        Path("output/merged.pdf"),
    )
    ```
    """

    def __call__(self, image_files: Sequence[Path], output: Path) -> Path:
        """使实例可直接调用，等价于 :meth:`synthesize`。"""
        return self.synthesize(image_files, output)

    def convert_to_rgb(self, path: Path) -> Image.Image:
        """读取单张图片并转换为 RGB 模式。

        Args:
            path: 图片文件路径。

        Returns:
            转换后的 PIL Image 对象（调用方负责关闭）。
        """
        with Image.open(path) as img:
            if img.mode == "RGB":
                return img.copy()
            return img.convert("RGB")

    def synthesize(self, image_files: Sequence[Path], output: Path) -> Path:
        """将图片序列按顺序合成为 PDF。

        Args:
            image_files: 图片文件路径序列，顺序即 PDF 页顺序。
            output: 输出 PDF 路径。

        Returns:
            生成后的 PDF 路径。

        Raises:
            FileNotFoundError: 当 `image_files` 为空时抛出。
        """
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
