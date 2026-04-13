from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Optional

from .pdf import PdfSynthesizer
from .utils import IMAGE_EXTENSIONS, list_sorted_subdirs, natural_path_sort_key, sanitize_filename


@dataclass(frozen=True)
class ChapterSynthesisResult:
    chapter_dir: Path
    output_pdf: Path
    image_count: int
    missing_numbers: tuple[int, ...]


def list_chapter_dirs(root_dir: Path) -> list[Path]:
    return list_sorted_subdirs(root_dir)


def list_images(chapter_dir: Path) -> list[Path]:
    return sorted(
        (
            path
            for path in chapter_dir.iterdir()
            if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS
        ),
        key=natural_path_sort_key,
    )


def find_missing_numbers(images: Iterable[Path]) -> list[int]:
    values = sorted(int(path.stem) for path in images if path.stem.isdigit())
    if not values:
        return []

    existing = set(values)
    return [number for number in range(values[0], values[-1] + 1) if number not in existing]


def build_output_pdf_path(output_dir: Path, chapter_dir: Path) -> Path:
    return output_dir / f"{sanitize_filename(chapter_dir.name)}.pdf"


def synthesize_chapter_dir(
    synthesizer: PdfSynthesizer,
    chapter_dir: Path,
    output_dir: Path,
) -> ChapterSynthesisResult:
    images = list_images(chapter_dir)
    if not images:
        raise FileNotFoundError(f"章节目录中未找到图片: {chapter_dir}")

    output_pdf = build_output_pdf_path(output_dir, chapter_dir)
    synthesizer.synthesize(images, output_pdf)
    return ChapterSynthesisResult(
        chapter_dir=chapter_dir,
        output_pdf=output_pdf,
        image_count=len(images),
        missing_numbers=tuple(find_missing_numbers(images)),
    )


def batch_synthesize_chapters(
    root_dir: Path,
    output_dir: Path,
    synthesizer: Optional[PdfSynthesizer] = None,
) -> list[ChapterSynthesisResult]:
    chapters = list_chapter_dirs(root_dir)
    if not chapters:
        raise FileNotFoundError(f"未找到章节文件夹: {root_dir}")

    output_dir.mkdir(parents=True, exist_ok=True)
    pdf_synthesizer = synthesizer or PdfSynthesizer()
    return [
        synthesize_chapter_dir(pdf_synthesizer, chapter_dir, output_dir)
        for chapter_dir in chapters
    ]
