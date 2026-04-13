import re
from pathlib import Path
from typing import Iterable

IMAGE_EXTENSIONS = frozenset({".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff"})

_INVALID_FILENAME_CHARS = re.compile(r"[\\/:*?\"<>|]+")
_NUMBER_PATTERN = re.compile(r"\d+")


def sanitize_filename(text: str, fallback: str = "untitled") -> str:
    cleaned = _INVALID_FILENAME_CHARS.sub("_", text).strip()
    return cleaned or fallback


def extract_numbers(text: str) -> tuple[int, ...]:
    return tuple(int(value) for value in _NUMBER_PATTERN.findall(text))


def natural_text_sort_key(text: str) -> tuple[int, tuple[int, ...], str]:
    numbers = extract_numbers(text)
    normalized = text.lower()
    if numbers:
        return (0, numbers, normalized)
    return (1, (), normalized)


def natural_path_sort_key(path: Path) -> tuple[int, tuple[int, ...], str, str]:
    bucket, numbers, normalized = natural_text_sort_key(path.stem)
    return (bucket, numbers, normalized, path.name.lower())


def list_sorted_subdirs(root_dir: Path) -> list[Path]:
    return sorted((path for path in root_dir.iterdir() if path.is_dir()), key=lambda path: natural_text_sort_key(path.name))


def list_sorted_files(root_dir: Path, suffixes: Iterable[str]) -> list[Path]:
    normalized_suffixes = {suffix.lower() for suffix in suffixes}
    return sorted(
        (
            path
            for path in root_dir.iterdir()
            if path.is_file() and path.suffix.lower() in normalized_suffixes
        ),
        key=natural_path_sort_key,
    )
