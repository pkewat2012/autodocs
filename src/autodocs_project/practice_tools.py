"""Throwaway tools: they only read the practice/ folder."""

from pathlib import Path

PRACTICE_ROOT = next(
    folder / "practice"
    for folder in Path(__file__).resolve().parents
    if (folder / "practice").is_dir()
)


def safe_path(path: str) -> Path | None:
    """Resolve a path inside practice/, or None if it points outside it."""
    full = (PRACTICE_ROOT / path).resolve()
    return full if full.is_relative_to(PRACTICE_ROOT) else None


def count_lines(path: str) -> int:
    """Return the number of lines in one file under practice/ (path like 'app/main.py')."""
    full = safe_path(path)
    if full is None or not full.is_file():
        return -1
    return len(full.read_text().splitlines())


def list_directory(path: str = ".") -> list[str]:
    """List the files and folders in one folder under practice/ ('.' is the top)."""
    full = safe_path(path)
    if full is None or not full.is_dir():
        return []
    return sorted(p.name + ("/" if p.is_dir() else "") for p in full.iterdir())

def show_line(path: str, line_number: int) -> str:
    """Return one line of a file under practice/. line_number starts at 1 (the first line)."""
    full = safe_path(path)
    if full is None or not full.is_file():
        return ""
    lines = full.read_text().splitlines()
    return lines[line_number - 1] if 1 <= line_number <= len(lines) else ""

if __name__ == "__main__":
    print(list_directory("app"))
    print(count_lines("app/main.py"))
    print(count_lines("data/sample.csv"))
    print(count_lines("../pyproject.toml"))