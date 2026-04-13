import shutil
from pathlib import Path
from typing import Any, Iterable, Union

from .pdf import PdfSynthesizer
from .utils import natural_path_sort_key, sanitize_filename

AlbumId = Union[str, int]


class JmDownloadService:
    """Download a JM album and synthesize it into a single PDF."""

    def __init__(
        self,
        output_root: Path = Path("data/output/jm"),
        clean_images: bool = True,
    ) -> None:
        self.output_root = output_root.resolve()
        self.clean_images = clean_images
        self.pdf_synthesizer = PdfSynthesizer()

    def download_album_pdf(self, album_id: AlbumId) -> Path:
        try:
            import jmcomic
        except ModuleNotFoundError as exc:
            raise RuntimeError("未安装 jmcomic，无法执行 JM 下载") from exc

        option = jmcomic.JmOption.default()
        option.dir_rule.base_dir = str(self.output_root)

        print(f"开始下载 JM{album_id} ...")
        album, downloader = jmcomic.download_album(album_id, option=option)
        print("下载完成。")

        image_files = self._collect_downloaded_images(album, downloader)
        if not image_files:
            raise FileNotFoundError(f"未找到 JM{album_id} 的已下载图片")

        pdf_path = self._build_pdf_path(album_id, getattr(album, "name", ""))
        result = self.pdf_synthesizer.synthesize(image_files, pdf_path)
        print(f"PDF 生成完成: {result}")

        if self.clean_images:
            self._cleanup_image_dirs(image_files)
        return result

    def _collect_downloaded_images(self, album: Any, downloader: Any) -> list[Path]:
        photo_dict = getattr(downloader, "download_success_dict", {}).get(album, {})
        image_files: list[Path] = []

        for image_tuples in photo_dict.values():
            for image_path, _ in image_tuples:
                image_files.append(Path(image_path).resolve())

        return sorted(image_files, key=natural_path_sort_key)

    def _build_pdf_path(self, album_id: AlbumId, album_name: str) -> Path:
        safe_name = sanitize_filename(album_name.strip()) if album_name else "untitled"
        return (self.output_root / f"JM{album_id}-{safe_name}.pdf").resolve()

    def _cleanup_image_dirs(self, image_files: Iterable[Path]) -> None:
        dirs = sorted(
            {path.parent for path in image_files},
            key=lambda path: len(path.parts),
            reverse=True,
        )
        for directory in dirs:
            if directory.exists() and directory.is_dir():
                shutil.rmtree(directory, ignore_errors=True)
                print(f"已清理中间图片目录: {directory}")
