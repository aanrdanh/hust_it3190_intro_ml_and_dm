"""Mô-đun làm sạch và tạo đặc trưng miền bóng đá (chống rò rỉ dữ liệu).

Tầng 1 của quy trình xử lý: chỉ gồm các phép biến đổi xác định theo từng dòng (không fit thống kê
trên dữ liệu), nên được phép chạy trước khi chia tập. Mọi bước cần học từ dữ liệu (điền trung vị,
chuẩn hóa, one-hot) nằm trong ValuationPreprocessor (src/preprocessing.py) và chỉ fit trên train.
"""

from typing import Dict, List

import numpy as np
import pandas as pd

from src.config import FORBIDDEN_LEAKY_COLUMNS, LEAGUE_N_CLUBS

ID_COL = "player_id"
TARGET_COL = "market_value_eur"
SEASONS = ("2627", "2526")

# Ánh xạ 13 vị trí chi tiết của Transfermarkt về 4 nhóm
POSITION_GROUPS: Dict[str, str] = {
    "Goalkeeper": "GK",
    "Centre-Back": "DEF",
    "Left-Back": "DEF",
    "Right-Back": "DEF",
    "Defensive Midfield": "MID",
    "Central Midfield": "MID",
    "Attacking Midfield": "MID",
    "Left Midfield": "MID",
    "Right Midfield": "MID",
    "Left Winger": "FWD",
    "Right Winger": "FWD",
    "Centre-Forward": "FWD",
    "Second Striker": "FWD",
}

# Danh sách đặc trưng dùng chung cho mọi Track (import từ đây, không tự liệt kê lại)
_SEASON_NUMERIC = [
    "in_squad", "appearances", "minutes_played", "goals", "assists", "ppg",
    "goals_p90", "assists_p90", "ga_p90", "cards_p90", "start_rate",
]
NUMERIC_FEATURES: List[str] = [
    "age_exact", "age_sq", "height_cm", "contract_years_left", "tenure_years",
    "rank_pct", "club_ppm", "minutes_per_club_match_2627",
] + [f"{c}_{s}" for s in SEASONS for c in _SEASON_NUMERIC]
FLAG_FEATURES: List[str] = [
    "is_on_loan", "has_second_nat", "contract_missing",
    "missing_2526", "has_played_2526", "has_played_2627",
]
CATEGORICAL_FEATURES: List[str] = ["league_code", "position_group", "position", "foot", "nationality"]
OUTPUT_COLUMNS: List[str] = [ID_COL, TARGET_COL] + NUMERIC_FEATURES + FLAG_FEATURES + CATEGORICAL_FEATURES

_RAW_SEASON_COUNTS = [
    "in_squad", "appearances", "goals", "assists", "yellow_cards", "second_yellow_cards",
    "red_cards", "subs_on", "subs_off", "minutes_played",
]
_DAYS_PER_YEAR = 365.25
_MIN_MINUTES_P90 = 90.0  # mẫu số tối thiểu cho per-90: tránh 1 thẻ/2 phút thành 45 thẻ/90 phút


def _per90(count: pd.Series, minutes: pd.Series) -> pd.Series:
    """Chỉ số per-90 với mẫu số max(phút, 90); cầu thủ 0 phút có count=0 nên kết quả 0.0."""
    return count * 90.0 / minutes.clip(lower=_MIN_MINUTES_P90)


def _safe_ratio(num: pd.Series, den: pd.Series) -> pd.Series:
    """Chia an toàn: mẫu số <= 0 thì trả 0.0 (cầu thủ chưa thi đấu), tránh NaN/Inf giả."""
    return (num / den.where(den > 0)).fillna(0.0)


class PlayerFeatureEngineer:
    """Biến đổi dữ liệu thô thành bảng đặc trưng sạch sẵn sàng cho bước chia tập."""

    def clean_and_filter_target(self, df: pd.DataFrame) -> pd.DataFrame:
        """Loại bỏ dòng thiếu market_value_eur (giữ nguyên file raw) và chuẩn hóa kiểu dữ liệu."""
        out = df.copy()
        out[ID_COL] = out[ID_COL].astype(str)
        assert not out[ID_COL].duplicated().any(), "player_id bị trùng trong dữ liệu thô."

        valid = out[TARGET_COL].notna() & (out[TARGET_COL] > 0)
        n_dropped = int((~valid).sum())
        print(f"[PlayerFeatureEngineer] Loại {n_dropped} dòng thiếu/không hợp lệ {TARGET_COL}; còn {int(valid.sum())} dòng.")
        out = out[valid].reset_index(drop=True)

        if out["is_on_loan"].dtype != bool:
            out["is_on_loan"] = out["is_on_loan"].astype(str).str.lower().eq("true")
        for col in ("date_of_birth", "joined_date", "contract_expiry_date"):
            out[col] = pd.to_datetime(out[col], errors="coerce")
        out["scraped_at"] = pd.to_datetime(out["scraped_at"], utc=True).dt.tz_localize(None).dt.normalize()

        # Kiểm tra tính hợp lý của chỉ số thi đấu (NaN được bỏ qua trong phép so sánh)
        for s in SEASONS:
            apps, mins = out[f"appearances_{s}"], out[f"minutes_played_{s}"]
            assert not (mins > apps * 120).any(), f"minutes_played_{s} vượt appearances*120."
            assert not (apps > out[f"in_squad_{s}"]).any(), f"appearances_{s} vượt in_squad_{s}."
        return out

    def add_temporal_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Tạo đặc trưng thời gian: tuổi chính xác, age_sq, contract_years_left, thâm niên CLB."""
        out = df.copy()
        ref = out["scraped_at"]
        out["age_exact"] = (ref - out["date_of_birth"]).dt.days / _DAYS_PER_YEAR
        # Căn giữa tại 25 tuổi trước khi bình phương: mô hình tuyến tính học được đường cong
        # tăng-đỉnh-giảm mà age_sq không gần như trùng thông tin với age_exact.
        out["age_sq"] = (out["age_exact"] - 25.0) ** 2
        out["contract_years_left"] = (out["contract_expiry_date"] - ref).dt.days / _DAYS_PER_YEAR
        # Thiếu hợp đồng chủ yếu do CLB không công bố (Freiburg, Union, Paderborn, Mainz):
        # giữ NaN để Pipeline điền trung vị, kèm cờ để mô hình phân biệt.
        out["contract_missing"] = out["contract_expiry_date"].isna().astype(int)
        out["tenure_years"] = (ref - out["joined_date"]).dt.days / _DAYS_PER_YEAR
        return out

    def add_performance_rates(self, df: pd.DataFrame) -> pd.DataFrame:
        """Tính chỉ số per-90 cho 2 mùa (giữ cầu thủ 0 phút với per_90=0 và cờ has_played_*)."""
        out = df.copy()
        # Thiếu toàn bộ mùa 2025/26 = cầu thủ mới đến/đôn từ đội trẻ (MAR, không xóa dòng):
        # điền 0 kèm cờ missing_2526 (chiến lược S2 đã so sánh bằng CV).
        out["missing_2526"] = out["minutes_played_2526"].isna().astype(int)
        for s in SEASONS:
            for c in _RAW_SEASON_COUNTS:
                out[f"{c}_{s}"] = out[f"{c}_{s}"].fillna(0.0)
            mins, apps = out[f"minutes_played_{s}"], out[f"appearances_{s}"]
            out[f"has_played_{s}"] = (mins > 0).astype(int)
            out[f"ppg_{s}"] = out[f"ppg_{s}"].where(apps > 0, 0.0).fillna(0.0)
            out[f"goals_p90_{s}"] = _per90(out[f"goals_{s}"], mins)
            out[f"assists_p90_{s}"] = _per90(out[f"assists_{s}"], mins)
            out[f"ga_p90_{s}"] = out[f"goals_p90_{s}"] + out[f"assists_p90_{s}"]
            cards = out[f"yellow_cards_{s}"] + out[f"second_yellow_cards_{s}"] + out[f"red_cards_{s}"]
            out[f"cards_p90_{s}"] = _per90(cards, mins)
            out[f"start_rate_{s}"] = _safe_ratio(apps - out[f"subs_on_{s}"], apps)
        # Mùa 2026/27 đang diễn ra (12–16 vòng tùy CLB): chuẩn hóa phút theo số trận CLB đã đá.
        # Phút tính trên mọi giải đấu nên giá trị có thể > 90.
        out["minutes_per_club_match_2627"] = _safe_ratio(
            out["minutes_played_2627"], out["club_matches_played"]
        )
        return out

    def add_contextual_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Tạo position_group (GK/DEF/MID/FWD), rank_pct, club_ppm và cờ quốc tịch phụ."""
        out = df.copy()
        out["position_group"] = out["position"].map(POSITION_GROUPS)
        unmapped = out.loc[out["position_group"].isna(), "position"].unique()
        assert len(unmapped) == 0, f"Vị trí chưa có trong POSITION_GROUPS: {list(unmapped)}"
        n_clubs = out["league_code"].map(LEAGUE_N_CLUBS)
        assert n_clubs.notna().all(), "league_code không có trong LEAGUE_N_CLUBS."
        out["rank_pct"] = (out["club_league_rank"] - 1) / (n_clubs - 1)
        out["club_ppm"] = _safe_ratio(out["club_points"], out["club_matches_played"])
        out["has_second_nat"] = out["second_nationality"].notna().astype(int)
        out["is_on_loan"] = out["is_on_loan"].astype(int)
        return out

    def verify_no_leakage(self, df: pd.DataFrame) -> None:
        """Xác minh không có cột rò rỉ (phí chuyển nhượng, giá trị đội hình, URL...) trong đầu ra."""
        leaky = [c for c in df.columns if c in FORBIDDEN_LEAKY_COLUMNS]
        leaky += [c for c in df.columns if "market_value" in c and c != TARGET_COL]
        if leaky:
            raise ValueError(f"Phát hiện cột rò rỉ trong bảng đặc trưng: {sorted(set(leaky))}")

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        """Chạy toàn bộ chuỗi tạo đặc trưng và trả về DataFrame sạch."""
        out = self.clean_and_filter_target(df)
        out = self.add_temporal_features(out)
        out = self.add_performance_rates(out)
        out = self.add_contextual_features(out)
        out = out[OUTPUT_COLUMNS]
        self.verify_no_leakage(out)
        numeric = out[NUMERIC_FEATURES + FLAG_FEATURES].to_numpy(dtype=float)
        assert np.isfinite(numeric[~np.isnan(numeric)]).all(), "Có giá trị Inf trong đặc trưng số."
        return out


if __name__ == "__main__":
    from src.config import FEATURES_PLAYERS_CSV, LOAN_STATUS_CSV, RAW_PLAYERS_CSV

    raw_df = pd.read_csv(RAW_PLAYERS_CSV, dtype={"player_id": str})
    if LOAN_STATUS_CSV.exists():  # cờ is_on_loan đã sửa (python -m src.loan_status)
        from src.loan_status import apply_loan_status

        raw_df = apply_loan_status(raw_df, pd.read_csv(LOAN_STATUS_CSV, dtype={"player_id": str}))
        print(f"[PlayerFeatureEngineer] Dùng is_on_loan đã sửa từ {LOAN_STATUS_CSV}")
    engineer = PlayerFeatureEngineer()
    features_df = engineer.transform(raw_df)
    FEATURES_PLAYERS_CSV.parent.mkdir(parents=True, exist_ok=True)
    features_df.to_csv(FEATURES_PLAYERS_CSV, index=False)
    print(f"[PlayerFeatureEngineer] Đã ghi {features_df.shape[0]} dòng x {features_df.shape[1]} cột -> {FEATURES_PLAYERS_CSV}")
