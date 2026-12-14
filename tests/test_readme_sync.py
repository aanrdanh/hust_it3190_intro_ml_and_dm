"""README.md (hiển thị trên GitHub) và readme.txt (bản nộp bài) phải giống hệt nhau."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_readme_md_and_txt_identical():
    assert (ROOT / "README.md").read_bytes() == (ROOT / "readme.txt").read_bytes(), "Sửa README.md rồi: cp README.md readme.txt"
