"""Bộ kiểm thử khói (1-club smoke test) cho các hàm parse HTML của TransfermarktScraper (Task 1.2)."""

import argparse
from pathlib import Path
import sys
from typing import Callable, Dict, List, Set

import pandas as pd

# Bảo đảm import được src.* khi chạy trực tiếp `python tests/test_scraper_smoke.py`
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.scraper import TransfermarktScraper


def _assert_columns(df: pd.DataFrame, required: Set[str], label: str) -> None:
    """Kiểm tra DataFrame chứa đầy đủ các cột theo hợp đồng lược đồ."""
    assert isinstance(df, pd.DataFrame), f"{label}: cần trả về pd.DataFrame."
    missing = sorted(required - set(df.columns))
    assert not missing, f"{label}: thiếu các cột bắt buộc: {missing}"


def _get_row_by_id(df: pd.DataFrame, id_col: str, target_id: str, label: str) -> pd.Series:
    """Lấy đúng 1 dòng theo ID dạng chuỗi để kiểm tra giá trị chuẩn."""
    matches = df[df[id_col].astype(str) == str(target_id)]
    assert len(matches) == 1, (
        f"{label}: kỳ vọng đúng 1 dòng với {id_col}={target_id}, tìm thấy {len(matches)}."
    )
    return matches.iloc[0]


def check_standings(scraper: TransfermarktScraper) -> None:
    """Kiểm tra parse_league_table('GB1', 2026) trên tệp BXH Premier League thật."""
    df = scraper.parse_league_table("GB1", 2026)
    required_cols = {
        "league_code",
        "league_name",
        "club_id",
        "club_slug",
        "club_name",
        "club_league_rank",
        "club_points",
        "club_matches_played",
    }
    _assert_columns(df, required_cols, "parse_league_table")
    assert len(df) == 20, f"GB1 phải có đúng 20 CLB, nhận được {len(df)}."

    arsenal = _get_row_by_id(df, "club_id", "11", "standings Arsenal")
    assert str(arsenal["club_slug"]) == "fc-arsenal", f"Sai club_slug: {arsenal['club_slug']}"
    assert int(arsenal["club_league_rank"]) == 1, f"Sai hạng Arsenal: {arsenal['club_league_rank']}"
    assert int(arsenal["club_matches_played"]) == 14, f"Sai số trận Arsenal: {arsenal['club_matches_played']}"
    assert int(arsenal["club_points"]) == 31, f"Sai điểm Arsenal: {arsenal['club_points']}"

    mancity = _get_row_by_id(df, "club_id", "281", "standings Man City")
    assert str(mancity["club_slug"]) == "manchester-city", f"Sai club_slug Man City: {mancity['club_slug']}"
    assert int(mancity["club_league_rank"]) == 2
    assert int(mancity["club_matches_played"]) == 14
    assert int(mancity["club_points"]) == 27


def check_squad(scraper: TransfermarktScraper) -> None:
    """Kiểm tra parse_club_squad('11', 'Arsenal FC', 'GB1', 2026) trên tệp đội hình thật."""
    df = scraper.parse_club_squad("11", "Arsenal FC", "GB1", 2026)
    required_cols = {
        "player_id",
        "player_url",
        "name",
        "position",
        "date_of_birth",
        "age",
        "nationality",
        "second_nationality",
        "height_cm",
        "foot",
        "joined_date",
        "contract_expiry_date",
        "contract_expiry_year",
        "is_on_loan",
        "club_id",
        "club_name",
        "league_code",
        "league_name",
        "market_value_raw",
        "market_value_eur",
    }
    _assert_columns(df, required_cols, "parse_club_squad")
    assert len(df) == 24, f"Đội hình Arsenal phải có đúng 24 cầu thủ (tránh bảng lồng 72 dòng), nhận được {len(df)}."
    assert df["player_id"].astype(str).nunique() == 24, "Có player_id bị trùng lặp trong squad."

    # Kiểm tra không có bất kỳ cột nào chứa chuỗi phí chuyển nhượng gây rò rỉ
    for col in df.columns:
        has_leak = df[col].astype(str).str.contains("Ablöse|ablöse", regex=True, na=False).any()
        assert not has_leak, f"Phát hiện chuỗi rò rỉ phí chuyển nhượng ('Ablöse') trong cột '{col}'!"

    raya = _get_row_by_id(df, "player_id", "262749", "squad David Raya")
    assert str(raya["position"]) == "Goalkeeper", f"Sai vị trí Raya: {raya['position']}"
    assert str(raya["date_of_birth"]) == "1995-09-15", f"Sai ngày sinh Raya: {raya['date_of_birth']}"
    assert int(raya["age"]) == 31, f"Sai tuổi Raya: {raya['age']}"
    assert str(raya["nationality"]) == "Spain", f"Sai quốc tịch Raya: {raya['nationality']}"
    assert abs(float(raya["height_cm"]) - 186.0) < 1e-6, f"Sai chiều cao Raya: {raya['height_cm']}"
    assert str(raya["foot"]) == "right", f"Sai chân thuận Raya: {raya['foot']}"
    assert str(raya["joined_date"]) == "2024-07-04", f"Sai ngày gia nhập Raya: {raya['joined_date']}"
    assert str(raya["contract_expiry_date"]) == "2028-06-30", f"Sai hạn HĐ Raya: {raya['contract_expiry_date']}"
    assert int(raya["contract_expiry_year"]) == 2028
    assert bool(raya["is_on_loan"]) is False
    assert abs(float(raya["market_value_eur"]) - 30_000_000.0) < 1e-6, f"Sai giá trị Raya: {raya['market_value_eur']}"
    assert str(raya["player_url"]).startswith("https://www.transfermarkt.com/"), (
        f"player_url phải là URL đầy đủ: {raya['player_url']}"
    )

    saka = _get_row_by_id(df, "player_id", "433177", "squad Bukayo Saka")
    assert str(saka["position"]) == "Right Winger"
    assert str(saka["date_of_birth"]) == "2001-09-05"
    assert str(saka["nationality"]) == "England"
    assert str(saka["second_nationality"]) == "Nigeria"
    assert abs(float(saka["height_cm"]) - 178.0) < 1e-6
    assert str(saka["foot"]) == "left"
    assert abs(float(saka["market_value_eur"]) - 110_000_000.0) < 1e-6


def check_performance(scraper: TransfermarktScraper) -> None:
    """Kiểm tra parse_club_performance cho mùa 2025/26 và 2026/27 trên tệp Arsenal thật."""
    required_cols = {
        "player_id",
        "club_id",
        "season",
        "in_squad",
        "appearances",
        "goals",
        "assists",
        "yellow_cards",
        "second_yellow_cards",
        "red_cards",
        "subs_on",
        "subs_off",
        "ppg",
        "minutes_played",
    }

    df_25 = scraper.parse_club_performance("11", 2025)
    _assert_columns(df_25, required_cols, "parse_club_performance(2025)")
    assert len(df_25) == 40, f"Perf 2025/26 phải có 40 dòng, nhận được {len(df_25)}."

    raya_25 = _get_row_by_id(df_25, "player_id", "262749", "perf 2025 David Raya")
    assert float(raya_25["in_squad"]) == 59.0
    assert float(raya_25["appearances"]) == 51.0
    assert float(raya_25["goals"]) == 0.0
    assert float(raya_25["yellow_cards"]) == 1.0
    assert float(raya_25["minutes_played"]) == 4620.0, (
        f"Sai minutes_played Raya (lỗi dấu chấm hàng nghìn?): {raya_25['minutes_played']}"
    )
    assert abs(float(raya_25["ppg"]) - 2.25) < 1e-6

    saka_25 = _get_row_by_id(df_25, "player_id", "433177", "perf 2025 Bukayo Saka")
    assert float(saka_25["appearances"]) == 49.0
    assert float(saka_25["goals"]) == 11.0
    assert float(saka_25["assists"]) == 9.0
    assert float(saka_25["subs_on"]) == 12.0
    assert float(saka_25["subs_off"]) == 16.0
    assert float(saka_25["minutes_played"]) == 3256.0
    assert abs(float(saka_25["ppg"]) - 2.39) < 1e-6

    kiwior_25 = _get_row_by_id(df_25, "player_id", "425918", "perf 2025 Jakub Kiwior")
    assert float(kiwior_25["in_squad"]) == 1.0
    assert float(kiwior_25["appearances"]) == 0.0, "Trường hợp 'Not used during this season' phải quy về 0.0"
    assert float(kiwior_25["goals"]) == 0.0
    assert float(kiwior_25["minutes_played"]) == 0.0
    assert pd.isna(kiwior_25["ppg"]), "Khi appearances == 0 thì ppg phải là NaN (0/0 không xác định)."

    df_26 = scraper.parse_club_performance("11", 2026)
    _assert_columns(df_26, required_cols, "parse_club_performance(2026)")
    assert len(df_26) == 33, f"Perf 2026/27 phải có 33 dòng, nhận được {len(df_26)}."

    meslier_26 = _get_row_by_id(df_26, "player_id", "542586", "perf 2026 Illan Meslier")
    assert float(meslier_26["appearances"]) == 1.0
    assert float(meslier_26["minutes_played"]) == 90.0
    assert abs(float(meslier_26["ppg"]) - 0.0) < 1e-6, f"PPG '0,00' phải parse thành 0.0: {meslier_26['ppg']}"


def main() -> int:
    """Chạy kiểm thử khói cho từng parser hoặc toàn bộ Task 1.2."""
    parser = argparse.ArgumentParser(description="Kiểm thử khói 1-CLB cho Task 1.2 (Arsenal / GB1).")
    parser.add_argument(
        "--only",
        choices=["all", "standings", "squad", "perf"],
        default="all",
        help="Chọn hàm parse cần kiểm tra.",
    )
    args = parser.parse_args()

    scraper = TransfermarktScraper()
    manifest = scraper.index_html_archive(save_manifest=False)
    print(f"[Smoke Test] Đã lập chỉ mục {manifest['total_indexed']} tệp HTML từ {scraper.html_dir}")

    checks: Dict[str, Callable[[TransfermarktScraper], None]] = {
        "standings": check_standings,
        "squad": check_squad,
        "perf": check_performance,
    }
    selected: List[str] = list(checks.keys()) if args.only == "all" else [args.only]

    all_ok = True
    for name in selected:
        try:
            checks[name](scraper)
            print(f"  [PASS] {name}")
        except NotImplementedError as exc:
            print(f"  [PENDING] {name} — Chưa triển khai: {exc}")
            all_ok = False
        except Exception as exc:
            print(f"  [FAIL] {name} — {type(exc).__name__}: {exc}")
            all_ok = False

    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
