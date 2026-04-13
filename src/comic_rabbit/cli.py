import argparse
from pathlib import Path
from typing import Optional, Sequence


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="comic-rabbit",
        description="漫画下载与 PDF 处理工具。",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    manhuagui_parser = subparsers.add_parser("manhuagui", help="下载漫画柜漫画")
    manhuagui_subparsers = manhuagui_parser.add_subparsers(dest="action", required=True)
    manhuagui_download = manhuagui_subparsers.add_parser(
        "download",
        help="下载漫画柜漫画的默认阅读章节",
    )
    manhuagui_download.add_argument("comic_id", type=int, help="漫画 ID，例如 50688")
    manhuagui_download.add_argument(
        "--output-root",
        default="data/manhuagui",
        help="图片输出目录",
    )
    manhuagui_download.add_argument(
        "--timeout",
        type=int,
        default=20,
        help="单次请求超时时间（秒）",
    )
    manhuagui_download.set_defaults(func=handle_manhuagui_download)

    jm_parser = subparsers.add_parser("jm", help="下载 JM 本子并生成 PDF")
    jm_subparsers = jm_parser.add_subparsers(dest="action", required=True)
    jm_download = jm_subparsers.add_parser("download", help="下载 JM 本子并合成为 PDF")
    jm_download.add_argument("album_id", help="本子 ID，例如 323359")
    jm_download.add_argument(
        "--output-root",
        default="data/output/jm",
        help="下载与 PDF 输出目录",
    )
    jm_download.add_argument(
        "--keep-images",
        action="store_true",
        help="保留下载后的原始图片目录",
    )
    jm_download.set_defaults(func=handle_jm_download)

    pdf_parser = subparsers.add_parser("pdf", help="PDF 相关工具")
    pdf_subparsers = pdf_parser.add_subparsers(dest="action", required=True)

    chapter_batch = pdf_subparsers.add_parser(
        "chapter-batch",
        help="将漫画目录下的各章节图片批量合成为 PDF",
    )
    chapter_batch.add_argument("root_dir", help="漫画根目录")
    chapter_batch.add_argument(
        "--output-dir",
        help="PDF 输出目录，默认在漫画根目录下创建 pdf_output",
    )
    chapter_batch.set_defaults(func=handle_chapter_batch)

    pdf_merge = pdf_subparsers.add_parser(
        "merge",
        help="按文件名顺序合并目录中的全部 PDF",
    )
    pdf_merge.add_argument("root_dir", help="PDF 所在目录")
    pdf_merge.add_argument("--output", help="输出 PDF 路径")
    pdf_merge.set_defaults(func=handle_pdf_merge)

    return parser


def resolve_existing_dir(path_text: str) -> Path:
    path = Path(path_text).expanduser().resolve()
    if not path.exists() or not path.is_dir():
        raise NotADirectoryError(f"目录不存在: {path}")
    return path


def handle_manhuagui_download(args: argparse.Namespace) -> int:
    from .manhuagui import ManhuaguiDownloader

    downloader = ManhuaguiDownloader(
        output_root=Path(args.output_root).expanduser().resolve(),
        timeout=args.timeout,
    )
    files = downloader.download(args.comic_id)
    print(f"下载完成，共 {len(files)} 张")
    print(f"输出目录: {files[0].parent}")
    return 0


def handle_jm_download(args: argparse.Namespace) -> int:
    from .jm import JmDownloadService

    service = JmDownloadService(
        output_root=Path(args.output_root).expanduser().resolve(),
        clean_images=not args.keep_images,
    )
    result = service.download_album_pdf(args.album_id)
    print(f"输出文件: {result}")
    return 0


def handle_chapter_batch(args: argparse.Namespace) -> int:
    from .chapter_pdf import batch_synthesize_chapters

    root_dir = resolve_existing_dir(args.root_dir)
    output_dir = (
        Path(args.output_dir).expanduser().resolve()
        if args.output_dir
        else (root_dir / "pdf_output").resolve()
    )

    results = batch_synthesize_chapters(root_dir, output_dir)
    print(f"输入目录: {root_dir}")
    print(f"输出目录: {output_dir}")
    print(f"章节数量: {len(results)}")
    for result in results:
        if result.missing_numbers:
            sample = ", ".join(f"{number:04d}" for number in result.missing_numbers[:20])
            print(f"[警告] {result.chapter_dir.name} 图片编号不连续，缺失: {sample}")
        print(f"[完成] {result.chapter_dir.name} -> {result.output_pdf.name}")
    return 0


def handle_pdf_merge(args: argparse.Namespace) -> int:
    from .pdf import list_pdf_files, merge_pdfs

    root_dir = resolve_existing_dir(args.root_dir)
    output_path = (
        Path(args.output).expanduser().resolve()
        if args.output
        else (root_dir / f"{root_dir.name}_merged.pdf").resolve()
    )

    pdf_files = [pdf for pdf in list_pdf_files(root_dir) if pdf.resolve() != output_path]
    if not pdf_files:
        raise FileNotFoundError(f"目录中未找到可合并的 PDF 文件: {root_dir}")

    result = merge_pdfs(pdf_files, output_path)
    print(f"PDF 合并完成: {result}")
    return 0


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        return args.func(args)
    except KeyboardInterrupt:
        parser.exit(130, "操作已取消\n")
    except Exception as exc:
        parser.exit(1, f"错误: {exc}\n")
