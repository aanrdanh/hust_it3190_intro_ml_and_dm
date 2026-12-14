"""Sửa cờ is_on_loan ở tầng processed (phương án B, QA 14/12/2026).

raw_players.csv giữ nguyên (luật dữ liệu thô bất biến). Module này đọc lại các trang đội hình
trong kho HTML bằng `TransfermarktScraper.parse_club_squad` (đã sửa `_detect_is_on_loan`) và ghi
`data/processed/loan_status.csv`; `features.py` dùng file này thay cột is_on_loan của raw.
"""

from pathlib import Path
from typing import Optional

import pandas as pd

from src.config import CURRENT_SEASON, LOAN_STATUS_CSV, RAW_PLAYERS_CSV, TM_HTML_DIR
from src.scraper import TransfermarktScraper


def build_loan_status(html_dir: Path = TM_HTML_DIR, manifest_path: Optional[Path] = None) -> pd.DataFrame:
    """Tính lại cờ cho mượn từ mọi trang đội hình có trong kho -> DataFrame[player_id, is_on_loan]."""
    sc = TransfermarktScraper(html_dir=html_dir, manifest_path=manifest_path)
    entries = sc.index_html_archive(save_manifest=True)["entries"]
    frames = []
    for e in entries.values():
        if e["page_type"] == "squad" and e["season"] == CURRENT_SEASON:
            # club_name/league_code không ảnh hưởng cờ; dùng giá trị giả hợp lệ
            df = sc.parse_club_squad(str(e["key"]), "", "GB1", CURRENT_SEASON)
            frames.append(df[["player_id", "is_on_loan"]])
    out = pd.concat(frames, ignore_index=True)
    out["player_id"] = out["player_id"].astype(str)
    return out.drop_duplicates("player_id").reset_index(drop=True)


def apply_loan_status(raw: pd.DataFrame, status: pd.DataFrame) -> pd.DataFrame:
    """Thay is_on_loan của raw bằng cờ đã sửa; cầu thủ không có trang đội hình giữ cờ gốc."""
    out = raw.copy()
    fixed = out["player_id"].astype(str).map(status.set_index("player_id")["is_on_loan"])
    out["is_on_loan"] = fixed.where(fixed.notna(), out["is_on_loan"]).astype(bool)
    return out


if __name__ == "__main__":
    status = build_loan_status()
    LOAN_STATUS_CSV.parent.mkdir(parents=True, exist_ok=True)
    status.to_csv(LOAN_STATUS_CSV, index=False)
    raw = pd.read_csv(RAW_PLAYERS_CSV, dtype={"player_id": str})
    m = raw.merge(status, on="player_id", how="left", suffixes=("_raw", "_fix"))
    changed = m["is_on_loan_fix"].notna() & (m["is_on_loan_raw"] != m["is_on_loan_fix"].astype(bool))
    print(f"[loan_status] {len(status)} cầu thủ, {int(status.is_on_loan.sum())} đang cho mượn; "
          f"{int(changed.sum())} cờ khác raw -> {LOAN_STATUS_CSV}")
