"""Kiểm thử sửa lỗi cờ is_on_loan (QA 14/12/2026): "Returned after loan spell" KHÔNG phải đang cho mượn.

Lớp 1 (HTML mẫu) chạy ở mọi máy; lớp 2 (94 trang đội hình thật) tự bỏ qua nếu không có data/raw/tm_html/.
"""

from pathlib import Path
import sys

import pandas as pd
import pytest
from bs4 import BeautifulSoup

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.config import RAW_PLAYERS_CSV, TM_HTML_DIR  # noqa: E402
from src.scraper import TransfermarktScraper  # noqa: E402

detect = TransfermarktScraper._detect_is_on_loan


def _tds(player_icon_title: str = "", signed_from_title: str = ""):
    icon = f'<span class="wechsel-kader-wappen" title="{player_icon_title}"></span>' if player_icon_title else ""
    sf = f'<a title="{signed_from_title}"><img alt="{signed_from_title}"/></a>' if signed_from_title else ""
    soup = BeautifulSoup(f"<table><tr><td>{icon}<a>Player</a></td><td>{sf}</td></tr></table>", "lxml")
    return soup.find_all("td")


@pytest.mark.parametrize("title, expected", [
    ("On loan from Eintracht Frankfurt until 30/06/2027", True),
    ("Leihe von Eintracht Frankfurt bis 30.06.2027", True),
    ("Returned after loan spell with CD Mirandés; date: 30/06/2026", False),
    ("Captain", False),
    ("", False),
])
def test_detect_is_on_loan_titles(title, expected):
    assert detect(*_tds(player_icon_title=title)) is expected


def test_signed_from_column_loan_title():
    assert detect(*_tds(signed_from_title="On loan from Juventus")) is True
    assert detect(*_tds(signed_from_title="Returned after loan spell with Lyon")) is False


HAS_HTML = TM_HTML_DIR.exists() and any(TM_HTML_DIR.rglob("*.html"))


@pytest.fixture(scope="module")
def loan_status():
    from src.loan_status import build_loan_status

    return build_loan_status(TM_HTML_DIR)


@pytest.mark.skipif(not HAS_HTML, reason="Không có kho HTML data/raw/tm_html/.")
def test_loan_fix_on_real_archive(loan_status):
    raw = pd.read_csv(RAW_PLAYERS_CSV, dtype={"player_id": str})
    m = raw.merge(loan_status, on="player_id", how="left", suffixes=("_old", "_new"))
    assert len(loan_status) == loan_status["player_id"].nunique() == 2601  # 94 CLB (thiếu Arsenal)
    assert int(loan_status["is_on_loan"].sum()) == 229
    covered = m["is_on_loan_new"].notna()
    old, new = m.loc[covered, "is_on_loan_old"].astype(bool), m.loc[covered, "is_on_loan_new"].astype(bool)
    assert int((old & ~new).sum()) == 140      # chỉ True -> False
    assert int((~old & new).sum()) == 0         # không có False -> True
    # Mẫu QA: Endrick, Bauzà vừa hết hạn cho mượn; Theate đang được cho mượn
    flag = loan_status.set_index("player_id")["is_on_loan"]
    assert not flag["971570"] and not flag["1178721"] and flag["368891"]


@pytest.mark.skipif(not HAS_HTML, reason="Không có kho HTML data/raw/tm_html/.")
def test_apply_loan_status_only_changes_loan_flag(loan_status):
    from src.loan_status import apply_loan_status

    raw = pd.read_csv(RAW_PLAYERS_CSV, dtype={"player_id": str})
    fixed = apply_loan_status(raw, loan_status)
    assert fixed.drop(columns="is_on_loan").equals(raw.drop(columns="is_on_loan"))
    assert int(fixed["is_on_loan"].sum()) == 229
    arsenal = fixed["club_name"] == "Arsenal FC"   # không có trang đội hình -> giữ cờ gốc (đều False)
    assert (fixed.loc[arsenal, "is_on_loan"] == raw.loc[arsenal, "is_on_loan"]).all()
