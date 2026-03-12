import codecs
import re
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple
from urllib.parse import urlencode, urljoin

import requests
from bs4 import BeautifulSoup
from lzstring import LZString
from requests.adapters import HTTPAdapter
from requests.exceptions import RequestException
from tqdm import tqdm
from urllib3.util.retry import Retry


class ManhuaguiDownloader:
    """Manhuagui 漫画下载器。
    调用示例：
    ```python
        from pathlib import Path
        from src.manhuagui_downloader import ManhuaguiDownloader

        downloader = ManhuaguiDownloader(output_root=Path("data/manhuagui"))
        files = downloader.download(50688)
    ```
    """

    def __init__(
        self,
        output_root: Path = Path("data/manhuagui"),
        timeout: int = 20,
    ) -> None:
        """初始化下载器。

        Args:
            output_root: 图片下载根目录。
            timeout: 单次请求超时时间（秒）。
        """
        self.output_root = output_root
        self.timeout = timeout
        self.session = requests.Session()
        # 本机代理不稳定时会导致长时间卡住，这里默认直连目标站点。
        self.session.trust_env = False
        self.session.headers.update(
            {
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/145.0.0.0 Safari/537.36",
                "Referer": "https://m.manhuagui.com/",
            }
        )

        retry = Retry(
            total=4,
            backoff_factor=1.0,
            status_forcelist=(429, 500, 502, 503, 504),
            allowed_methods=frozenset({"GET", "HEAD"}),
            raise_on_status=False,
        )
        adapter = HTTPAdapter(max_retries=retry)
        self.session.mount("https://", adapter)
        self.session.mount("http://", adapter)

    def download(self, comic_id: int) -> List[Path]:
        """下载指定漫画（默认下载概览页的“开始阅读”章节）。

        Args:
            comic_id: 漫画 ID，例如 `50688`。

        Returns:
            下载完成后的本地图片路径列表（按页顺序）。

        Raises:
            RuntimeError: 章节解析或下载结果为空时抛出。
            ValueError: 章节页无法解析出阅读配置时抛出。
            RequestException: 网络请求失败时由底层抛出并包装。
        """
        chapter_url, chapter_html = self._resolve_chapter_page(comic_id)
        chapter_soup = BeautifulSoup(chapter_html, "lxml")

        title = self._extract_title(chapter_soup, comic_id)
        image_urls = self._build_image_urls_from_chapter_html(chapter_html)

        target_dir = self.output_root / title
        target_dir.mkdir(parents=True, exist_ok=True)

        downloaded_files: List[Path] = []
        for index, image_url in tqdm(
            list(enumerate(image_urls, start=1)),
            desc=title,
            unit="page",
        ):
            suffix = Path(image_url.split("?")[0]).suffix or ".jpg"
            image_path = target_dir / f"{index:04d}{suffix}"
            self._download_file(image_url, image_path)
            downloaded_files.append(image_path)

        if not downloaded_files:
            raise RuntimeError(f"章节无可下载图片: {chapter_url}")
        return downloaded_files

    def _resolve_chapter_page(self, comic_id: int) -> Tuple[str, str]:
        """解析漫画概览页并返回第一章链接与章节 HTML。"""
        last_error: Optional[Exception] = None
        comic_url = self._comic_url_candidates(comic_id)
        try:
            overview_html = self._fetch_text(comic_url)
            overview_soup = BeautifulSoup(overview_html, "lxml")
            chapter_url = self._get_first_chapter_url(comic_url, overview_soup)
            chapter_html = self._fetch_text(chapter_url)
            return chapter_url, chapter_html
        except Exception as exc:
            last_error = exc

        raise RuntimeError(f"无法获取漫画详情页，comic_id={comic_id}") from last_error

    def _comic_url_candidates(self, comic_id: int) -> Iterable[str]:
        """生成可尝试的漫画概览页 URL。"""
        return f"https://m.manhuagui.com/comic/{comic_id}/"

    def _fetch_text(self, url: str) -> str:
        """请求文本页面并返回 HTML 字符串。"""
        response = self.session.get(url, timeout=self.timeout)
        response.raise_for_status()
        return response.text

    def _get_first_chapter_url(self, comic_url: str, soup: BeautifulSoup) -> str:
        """从概览页中提取“开始阅读”对应章节 URL。"""
        node = soup.select_one("div.book-btn a.btn-read")
        if node is None:
            raise ValueError(f"未找到阅读入口: {comic_url}")

        href = node.get("href")
        if not href:
            raise ValueError(f"阅读入口缺少 href: {comic_url}")
        return urljoin(comic_url + "/", href)

    def _extract_title(self, soup: BeautifulSoup, comic_id: int) -> str:
        """提取漫画标题并做文件名安全化。"""
        title_node = soup.select_one("#mangaTitle > a")
        if title_node and title_node.text.strip():
            return self._safe_name(title_node.text.strip())
        return f"comic_{comic_id}"

    def _build_image_urls_from_chapter_html(self, html: str) -> List[str]:
        """从章节 HTML 构造全部图片 URL。"""
        chapter_info = self._extract_reader_info(html)
        if chapter_info is None:
            raise ValueError("未在章节页中解析到 SMH.reader 配置")

        host, images, sl = chapter_info
        query = urlencode(sl) if sl else ""
        urls: List[str] = []
        for image_path in images:
            image_path = image_path.replace("\\/", "/")
            if not image_path.startswith("/"):
                image_path = "/" + image_path
            image_url = f"https://{host}.hamreus.com{image_path}"
            if query:
                image_url = f"{image_url}?{query}"
            urls.append(image_url)
        return urls

    def _extract_reader_info(
        self, html: str
    ) -> Optional[Tuple[str, List[str], Dict[str, str]]]:
        """解析 `SMH.reader` 配置并返回 `(host, images, sl)`。"""
        unpacked = self._unpack_reader_script(html)
        if not unpacked:
            return None

        marker = "SMH.reader("
        start = unpacked.find(marker)
        if start < 0:
            return None
        obj_start = unpacked.find("{", start + len(marker))
        if obj_start < 0:
            return None
        obj_end = self._find_matching_bracket(unpacked, obj_start, "{", "}")
        if obj_end < 0:
            return None
        obj = unpacked[obj_start : obj_end + 1]

        host = self._extract_string_field(obj, "host")
        images = self._extract_array_field(obj, "images")
        sl = self._extract_object_field(obj, "sl")

        if not host:
            host = "i"
        if not images:
            return None
        return host, images, sl

    def _unpack_reader_script(self, html: str) -> str:
        """解包章节页内的前端混淆脚本。

        站点会将章节配置打包为形如 `window["eval"](function(...){...})` 的脚本。
        这里通过：
        1) 提取 payload/base/count/compressed_symbols；
        2) 使用 `LZString.decompressFromBase64` 解压 symbols；
        3) 按站点的 base62 token 规则替换还原源码。
        """
        soup = BeautifulSoup(html, "lxml")
        packed_script = ""
        for script in soup.select("script"):
            text = script.get_text(strip=False)
            if 'window["\\x65\\x76\\x61\\x6c"]' in text:
                packed_script = text
                break
        if not packed_script:
            return ""

        decoded = codecs.decode(packed_script, "unicode_escape")
        match = re.search(
            r"\}\('(.*)',\s*(\d+),\s*(\d+),\s*'(.*)'\['(?:split|splic)'\]\('\|'\),\s*\d+,\s*\{\}\)\)",
            decoded,
            re.DOTALL,
        )
        if not match:
            return ""

        payload, base_s, count_s, compressed_symbols = match.groups()
        base = int(base_s)
        count = int(count_s)

        symbol_text = LZString().decompressFromBase64(compressed_symbols)
        if not symbol_text:
            return ""
        symbols = symbol_text.split("|")

        result = payload
        for i in range(count - 1, -1, -1):
            if i >= len(symbols):
                continue
            replacement = symbols[i]
            if not replacement:
                continue
            token = self._to_custom_base(i, base)
            result = re.sub(r"\b" + re.escape(token) + r"\b", replacement, result)
        return result

    @staticmethod
    def _to_custom_base(value: int, base: int) -> str:
        """将十进制整数转换为站点脚本使用的 base62 token。"""
        chars = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
        if value == 0:
            return "0"

        out = ""
        current = value
        while current:
            current, mod = divmod(current, base)
            out = chars[mod] + out
        return out

    def _extract_string_field(self, js_object: str, key: str) -> str:
        """从 JS 对象字面量中提取字符串字段。"""
        match = re.search(
            rf"(?:['\"])?{re.escape(key)}(?:['\"])?\s*:\s*(['\"])(.*?)\1",
            js_object,
            re.DOTALL,
        )
        return match.group(2).strip() if match else ""

    def _extract_array_field(self, js_object: str, key: str) -> List[str]:
        """从 JS 对象字面量中提取数组字段（字符串数组）。"""
        key_match = re.search(
            rf"(?:['\"])?{re.escape(key)}(?:['\"])?\s*:\s*\[",
            js_object,
        )
        if not key_match:
            return []

        start = key_match.end() - 1
        end = self._find_matching_bracket(js_object, start, "[", "]")
        if end < 0:
            return []

        content = js_object[start + 1 : end]
        return [
            item.replace("\\/", "/")
            for _, item in re.findall(r"(['\"])(.*?)\1", content, re.DOTALL)
        ]

    def _extract_object_field(self, js_object: str, key: str) -> Dict[str, str]:
        """从 JS 对象字面量中提取子对象字段（字符串/数字值）。"""
        key_match = re.search(
            rf"(?:['\"])?{re.escape(key)}(?:['\"])?\s*:\s*\{{",
            js_object,
        )
        if not key_match:
            return {}

        start = key_match.end() - 1
        end = self._find_matching_bracket(js_object, start, "{", "}")
        if end < 0:
            return {}

        content = js_object[start + 1 : end]
        pairs = re.findall(
            r"(?:['\"])?([A-Za-z_][A-Za-z0-9_]*)(?:['\"])?\s*:\s*(?:['\"](.*?)['\"]|([0-9]+))",
            content,
            re.DOTALL,
        )
        result: Dict[str, str] = {}
        for pair_key, str_val, num_val in pairs:
            result[pair_key] = str_val if str_val else num_val
        return result

    def _find_matching_bracket(
        self, text: str, start_index: int, left: str, right: str
    ) -> int:
        """在字符串中查找匹配括号位置（忽略引号内内容）。"""
        depth = 0
        quote: Optional[str] = None
        escape = False

        for i in range(start_index, len(text)):
            c = text[i]
            if quote:
                if escape:
                    escape = False
                    continue
                if c == "\\":
                    escape = True
                    continue
                if c == quote:
                    quote = None
                continue

            if c in {"'", '"'}:
                quote = c
                continue
            if c == left:
                depth += 1
                continue
            if c == right:
                depth -= 1
                if depth == 0:
                    return i
        return -1

    def _download_file(self, url: str, target_path: Path) -> None:
        """下载单个文件到本地路径。"""
        try:
            with self.session.get(url, timeout=self.timeout, stream=True) as response:
                response.raise_for_status()
                with target_path.open("wb") as file:
                    for chunk in response.iter_content(chunk_size=8192):
                        if chunk:
                            file.write(chunk)
        except RequestException as exc:
            raise RuntimeError(f"下载失败: {url}") from exc

    @staticmethod
    def _safe_name(text: str) -> str:
        """将任意标题转换为安全文件名。"""
        return re.sub(r"[\\/:*?\"<>|]+", "_", text).strip() or "untitled"


if __name__ == "__main__":
    downloader = ManhuaguiDownloader()
    files = downloader.download(50688)
    print(f"下载完成，共 {len(files)} 张")
    for file in files:
        print(file)
