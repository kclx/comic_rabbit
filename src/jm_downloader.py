import re
import shutil
from pathlib import Path
from typing import Iterable, List, Tuple, Union

import jmcomic

from pdf_synthesizer import PdfSynthesizer

AlbumId = Union[str, int]


class JmDownloadService:
    """下载 JM 本子并合成为单个 PDF。"""

    def __init__(
        self,
        output_root: Path = Path("data/output/jm"),
        clean_images: bool = True,
    ) -> None:
        self.output_root = output_root.resolve()
        self.clean_images = clean_images
        self.pdf_synthesizer = PdfSynthesizer()

    def download_album_pdf(self, album_id: AlbumId) -> Path:
        """下载指定本子并返回生成后的 PDF 路径。"""
        option = jmcomic.JmOption.default()
        option.dir_rule.base_dir = str(self.output_root)

        print(f"开始下载 JM{album_id} ...")
        album, downloader = jmcomic.download_album(album_id, option=option)
        print("下载完成。")

        image_files = self._collect_downloaded_images(album, downloader)
        if not image_files:
            raise FileNotFoundError(f"未找到 JM{album_id} 的已下载图片")

        pdf_path = self._build_pdf_path(album_id, album.name)
        result = self.pdf_synthesizer.synthesize(image_files, pdf_path)
        print(f"PDF 生成完成: {result}")

        if self.clean_images:
            self._cleanup_image_dirs(image_files)
        return result

    def _collect_downloaded_images(self, album, downloader) -> List[Path]:
        photo_dict = downloader.download_success_dict.get(album, {})
        image_files: List[Path] = []

        for image_tuples in photo_dict.values():
            for img_path, _ in image_tuples:
                image_files.append(Path(img_path).resolve())

        return sorted(image_files, key=self._image_sort_key)

    def _build_pdf_path(self, album_id: AlbumId, album_name: str) -> Path:
        safe_name = self._safe_name(album_name.strip()) if album_name else "untitled"
        filename = f"JM{album_id}-{safe_name}.pdf"
        return (self.output_root / filename).resolve()

    def _cleanup_image_dirs(self, image_files: Iterable[Path]) -> None:
        dirs = sorted(
            {p.parent for p in image_files}, key=lambda p: len(p.parts), reverse=True
        )
        for d in dirs:
            if d.exists() and d.is_dir():
                shutil.rmtree(d, ignore_errors=True)
                print(f"已清理中间图片目录: {d}")

    @staticmethod
    def _image_sort_key(path: Path) -> Tuple:
        stem = path.stem
        if stem.isdigit():
            return (0, int(stem), path.name.lower())

        nums = re.findall(r"\d+", stem)
        if nums:
            return (1, int(nums[0]), path.name.lower())

        return (2, stem.lower(), path.name.lower())

    @staticmethod
    def _safe_name(text: str) -> str:
        return re.sub(r"[\\/:*?\"<>|]+", "_", text).strip() or "untitled"
