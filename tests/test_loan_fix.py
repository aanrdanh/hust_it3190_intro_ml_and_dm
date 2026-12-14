"""Kiểm thử sửa lỗi cờ is_on_loan (QA 14/12/2026): "Returned after loan spell" KHÔNG phải đang cho mượn.

HTML mẫu và raw chạy ở mọi máy; test tái lập raw từ kho HTML tự bỏ qua nếu không có data/raw/tm_html/.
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


def test_raw_loan_flags_fixed():
    """raw_players.csv (tạo lại 14/12/2026) có cờ đúng: 229 đang cho mượn; mẫu QA khớp Transfermarkt."""
    raw = pd.read_csv(RAW_PLAYERS_CSV, dtype={"player_id": str})
    assert int(raw["is_on_loan"].sum()) == 229
    flag = raw.set_index("player_id")["is_on_loan"]
    assert not flag["971570"] and not flag["1178721"] and flag["368891"]  # Endrick, Bauzà, Theate


SNAPSHOT_AT = "2026-12-12T07:58:57.048702+00:00"  # thời điểm chụp kho HTML gốc


@pytest.mark.skipif(not HAS_HTML, reason="Không có kho HTML data/raw/tm_html/.")
def test_scraper_rerun_reproduces_raw(tmp_path):
    """Chạy lại scraper (đã sửa) trên kho đầy đủ với snapshot_at gốc -> ra đúng raw_players.csv."""
    sc = TransfermarktScraper(manifest_path=tmp_path / "m.json", checkpoint_dir=tmp_path)
    out = tmp_path / "raw.csv"
    sc.run(allow_incomplete=True, output_path=out, snapshot_at=SNAPSHOT_AT)
    new = pd.read_csv(out, dtype={"player_id": str})
    assert (new["scraped_at"] == SNAPSHOT_AT).all()
    assert int(new["is_on_loan"].sum()) == 229
    assert new.equals(pd.read_csv(RAW_PLAYERS_CSV, dtype={"player_id": str}))
