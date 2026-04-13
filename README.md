# comic-rabbit

一个面向漫画下载和 PDF 整理的 Python 工具集。

## 目录结构

```text
src/
└── comic_rabbit/
    ├── cli.py            # 唯一 CLI 入口
    ├── chapter_pdf.py    # 章节图片批量转 PDF
    ├── jm.py             # JM 下载与 PDF 合成
    ├── manhuagui.py      # 漫画柜下载
    ├── pdf.py            # PDF 合成与合并
    └── utils.py          # 公共排序、文件名清洗等工具
```

## 安装

```bash
uv sync
```

安装后可直接使用：

```bash
uv run comic-rabbit --help
```

也可以用模块方式启动：

```bash
uv run python -m comic_rabbit --help
```

## CLI 用法

### 1. 下载漫画柜漫画

```bash
uv run comic-rabbit manhuagui download 50688 --output-root data/manhuagui
```

### 2. 下载 JM 本子并合成 PDF

```bash
uv run comic-rabbit jm download 323359 --output-root data/output/jm
```

保留下载图片：

```bash
uv run comic-rabbit jm download 323359 --output-root data/output/jm --keep-images
```

### 3. 将章节图片批量转为 PDF

```bash
uv run comic-rabbit pdf chapter-batch /path/to/comic --output-dir /path/to/comic/pdf_output
```

### 4. 合并目录下全部 PDF

```bash
uv run comic-rabbit pdf merge /path/to/comic/pdf_output --output /path/to/comic/merged.pdf
```

## Python 调用示例

### 漫画柜下载

```python
from pathlib import Path

from comic_rabbit.manhuagui import ManhuaguiDownloader

downloader = ManhuaguiDownloader(output_root=Path("data/manhuagui"))
files = downloader.download(50688)
print(files[0].parent, len(files))
```

### JM 下载并生成 PDF

```python
from pathlib import Path

from comic_rabbit.jm import JmDownloadService

service = JmDownloadService(output_root=Path("data/output/jm"), clean_images=True)
pdf_path = service.download_album_pdf("323359")
print(pdf_path)
```

### 章节目录批量转 PDF

```python
from pathlib import Path

from comic_rabbit.chapter_pdf import batch_synthesize_chapters

results = batch_synthesize_chapters(
    root_dir=Path("/path/to/comic"),
    output_dir=Path("/path/to/comic/pdf_output"),
)

for result in results:
    print(result.chapter_dir.name, result.output_pdf, result.image_count)
```

### 将图片合成为单个 PDF

```python
from pathlib import Path

from comic_rabbit.pdf import PdfSynthesizer

synthesizer = PdfSynthesizer()
pdf_path = synthesizer.synthesize(
    [Path("001.jpg"), Path("002.png"), Path("003.webp")],
    Path("output/merged.pdf"),
)
print(pdf_path)
```

### 合并多个 PDF

```python
from pathlib import Path

from comic_rabbit.pdf import list_pdf_files, merge_pdfs

pdf_dir = Path("/path/to/pdf_output")
pdf_files = list_pdf_files(pdf_dir)
merged = merge_pdfs(pdf_files, pdf_dir / "all_in_one.pdf")
print(merged)
```
