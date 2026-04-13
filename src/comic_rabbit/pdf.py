from pathlib import Path
from typing import Sequence

from PIL import Image
from pypdf import PdfWriter

from .utils import natural_path_sort_key


class PdfSynthesizer:
    """Merge image files into a single PDF."""

    def __call__(self, image_files: Sequence[Path], output: Path) -> Path:
        return self.synthesize(image_files, output)

    def convert_to_rgb(self, path: Path) -> Image.Image:
        with Image.open(path) as image:
            if image.mode == "RGB":
                return image.copy()
            return image.convert("RGB")

    def synthesize(self, image_files: Sequence[Path], output: Path) -> Path:
        if not image_files:
            raise FileNotFoundError("未找到可用于合并的图片文件")

        first = self.convert_to_rgb(Path(image_files[0]))
        rest = [self.convert_to_rgb(Path(path)) for path in image_files[1:]]

        try:
            output.parent.mkdir(parents=True, exist_ok=True)
            first.save(output, save_all=True, append_images=rest)
        finally:
            first.close()
            for image in rest:
                image.close()

        return output


def list_pdf_files(root_dir: Path) -> list[Path]:
    return sorted(
        (
            path
            for path in root_dir.iterdir()
            if path.is_file() and path.suffix.lower() == ".pdf"
        ),
        key=natural_path_sort_key,
    )


def merge_pdfs(pdf_files: Sequence[Path], output_path: Path) -> Path:
    if not pdf_files:
        raise FileNotFoundError("未找到可合并的 PDF 文件")

    output_path.parent.mkdir(parents=True, exist_ok=True)

    writer = PdfWriter()
    try:
        for pdf_file in pdf_files:
            writer.append(str(pdf_file))
        with output_path.open("wb") as file:
            writer.write(file)
    finally:
        writer.close()

    return output_path
