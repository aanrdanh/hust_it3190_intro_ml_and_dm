"""Mô-đun kiểm định chất lượng dữ liệu thô, tính SHA-256 và xuất mẫu QA 30 cầu thủ."""

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np
import pandas as pd

from src.config import (
    ACTIVE_LEAGUES,
    CORE_PROFILE_COLUMNS,
    PROJECT_ROOT,
    QA_SPOTCHECK_CSV,
    QA_THRESHOLDS,
    RANDOM_SEED,
    RAW_METADATA_JSON,
    RAW_PLAYERS_CSV,
)

EXPECTED_CLUBS_PER_LEAGUE: Dict[str, int] = {
    "GB1": 20,
    "ES1": 20,
    "L1": 18,
    "IT1": 20,
    "FR1": 18,
}

EXPECTED_RAW_COLUMNS: Tuple[str, ...] = (
    "player_id",
    "player_url",
    "scraped_at",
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
    "club_league_rank",
    "club_points",
    "club_matches_played",
    "market_value_raw",
    "market_value_eur",
    "in_squad_2627",
    "appearances_2627",
    "goals_2627",
    "assists_2627",
    "yellow_cards_2627",
    "second_yellow_cards_2627",
    "red_cards_2627",
    "subs_on_2627",
    "subs_off_2627",
    "ppg_2627",
    "minutes_played_2627",
    "in_squad_2526",
    "appearances_2526",
    "goals_2526",
    "assists_2526",
    "yellow_cards_2526",
    "second_yellow_cards_2526",
    "red_cards_2526",
    "subs_on_2526",
    "subs_off_2526",
    "ppg_2526",
    "minutes_played_2526",
)


class RawDataValidator:
    """Bộ kiểm định cổng chất lượng Ngày 1 cho tệp data/raw/raw_players.csv."""

    def __init__(self, raw_csv_path: Path) -> None:
        """Khởi tạo validator với đường dẫn tới tệp dữ liệu thô."""
        self.raw_csv_path = Path(raw_csv_path)

    def load_raw(self) -> pd.DataFrame:
        """Đọc tệp dữ liệu thô với player_id/club_id dạng chuỗi và kiểm tra không rỗng."""
        if not self.raw_csv_path.exists():
            raise FileNotFoundError(f"Không tìm thấy tệp dữ liệu thô: {self.raw_csv_path}")

        df = pd.read_csv(self.raw_csv_path, dtype={"player_id": str, "club_id": str})
        if df.empty:
            raise ValueError(f"Tệp dữ liệu thô rỗng: {self.raw_csv_path}")
        return df

    def check_schema_and_duplicates(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Kiểm tra đủ 46 cột chuẩn, đủ 5 giải Top-5, số dòng tối thiểu và 0 trùng lặp player_id."""
        hard_errors: List[str] = []
        warnings: List[str] = []

        missing_cols = [c for c in EXPECTED_RAW_COLUMNS if c not in df.columns]
        if missing_cols:
            hard_errors.append(f"Thiếu cột bắt buộc theo lược đồ: {missing_cols}")

        row_count = int(len(df))
        min_players = int(QA_THRESHOLDS["min_players"])
        if row_count < min_players:
            hard_errors.append(f"Số lượng cầu thủ ({row_count}) < ngưỡng tối thiểu ({min_players}).")

        leagues_present = sorted(df["league_code"].dropna().astype(str).unique().tolist())
        missing_leagues = [lg for lg in ACTIVE_LEAGUES if lg not in leagues_present]
        if missing_leagues:
            hard_errors.append(f"Thiếu giải đấu trong ACTIVE_LEAGUES: {missing_leagues}")

        dup_ids = int(df["player_id"].astype(str).duplicated().sum())
        if dup_ids > 0:
            hard_errors.append(f"Phát hiện {dup_ids} player_id bị trùng lặp.")

        # Kiểm tra chống rò rỉ chuỗi phí chuyển nhượng Transfermarkt
        for col in df.columns:
            if df[col].astype(str).str.contains("Ablöse|ablöse", regex=True, na=False).any():
                hard_errors.append(f"Phát hiện chuỗi rò rỉ phí chuyển nhượng ('Ablöse') ở cột '{col}'.")

        per_league_summary: Dict[str, Dict[str, Any]] = {}
        for lg in ACTIVE_LEAGUES:
            sub = df[df["league_code"] == lg]
            club_cnt = int(sub["club_id"].nunique())
            expected_clubs = EXPECTED_CLUBS_PER_LEAGUE.get(lg)
            per_league_summary[lg] = {
                "players": int(len(sub)),
                "clubs": club_cnt,
                "expected_clubs": expected_clubs,
                "market_value_non_null_rate": round(float(sub["market_value_eur"].notna().mean()), 4)
                if len(sub)
                else 0.0,
            }
            if expected_clubs is not None and club_cnt < expected_clubs:
                warnings.append(
                    f"Giải {lg} có {club_cnt}/{expected_clubs} CLB (thiếu CLB đã ghi nhận khi trích xuất)."
                )

        return {
            "row_count": row_count,
            "col_count": int(len(df.columns)),
            "duplicate_player_ids": dup_ids,
            "leagues_present": leagues_present,
            "per_league_summary": per_league_summary,
            "hard_errors": hard_errors,
            "warnings": warnings,
        }

    def check_completeness(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Kiểm tra tỷ lệ khác rỗng của target (>=92%) và các cột cốt lõi (>=95%)."""
        hard_errors: List[str] = []
        warnings: List[str] = []

        rates: Dict[str, float] = {
            col: round(float(df[col].notna().mean()), 4) for col in df.columns
        }

        target_rate = rates.get("market_value_eur", 0.0)
        min_target = float(QA_THRESHOLDS["min_target_non_null_rate"])
        if target_rate < min_target:
            hard_errors.append(
                f"Tỷ lệ khác rỗng market_value_eur ({target_rate:.2%}) < ngưỡng ({min_target:.0%})."
            )

        min_core = float(QA_THRESHOLDS["min_core_non_null_rate"])
        core_rates: Dict[str, float] = {}
        for col in CORE_PROFILE_COLUMNS:
            r = rates.get(col, 0.0)
            core_rates[col] = r
            if r < min_core:
                hard_errors.append(
                    f"Cột cốt lõi '{col}' có tỷ lệ khác rỗng ({r:.2%}) < ngưỡng ({min_core:.0%})."
                )

        for col, rate in rates.items():
            if col not in CORE_PROFILE_COLUMNS and col != "market_value_eur" and rate < 0.95:
                warnings.append(f"Cột tùy chọn '{col}' có độ phủ {rate:.2%} (<95%).")

        return {
            "rates": rates,
            "target_non_null_rate": target_rate,
            "core_min_non_null_rate": min(core_rates.values()) if core_rates else 0.0,
            "hard_errors": hard_errors,
            "warnings": warnings,
        }

    def check_value_ranges(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Kiểm tra miền hợp lệ: market_value_eur > 0, age in [15, 45], height_cm in [150, 220], phút >= 0."""
        hard_errors: List[str] = []
        warnings: List[str] = []

        mv = pd.to_numeric(df["market_value_eur"], errors="coerce").dropna()
        invalid_mv = int((mv <= 0).sum())
        if invalid_mv > 0:
            hard_errors.append(f"Có {invalid_mv} cầu thủ có market_value_eur <= 0.")

        age_low, age_high = QA_THRESHOLDS["age_range"]
        ages = pd.to_numeric(df["age"], errors="coerce").dropna()
        invalid_age = int(((ages < age_low) | (ages > age_high)).sum())
        if invalid_age > 0:
            hard_errors.append(f"Có {invalid_age} cầu thủ có age ngoài [{age_low}, {age_high}].")

        h_low, h_high = QA_THRESHOLDS["height_cm_range"]
        heights = pd.to_numeric(df["height_cm"], errors="coerce").dropna()
        invalid_height = int(((heights < h_low) | (heights > h_high)).sum())
        if invalid_height > 0:
            hard_errors.append(f"Có {invalid_height} cầu thủ có height_cm ngoài [{h_low}, {h_high}].")

        neg_checks: Dict[str, int] = {}
        for col in (
            "minutes_played_2627",
            "minutes_played_2526",
            "appearances_2627",
            "appearances_2526",
        ):
            vals = pd.to_numeric(df[col], errors="coerce").dropna()
            neg_cnt = int((vals < 0).sum())
            neg_checks[col] = neg_cnt
            if neg_cnt > 0:
                hard_errors.append(f"Cột '{col}' có {neg_cnt} giá trị âm (< 0).")

        return {
            "market_value_eur_min": float(mv.min()) if len(mv) else None,
            "market_value_eur_max": float(mv.max()) if len(mv) else None,
            "age_min": int(ages.min()) if len(ages) else None,
            "age_max": int(ages.max()) if len(ages) else None,
            "height_cm_min": float(heights.min()) if len(heights) else None,
            "height_cm_max": float(heights.max()) if len(heights) else None,
            "negative_violations": neg_checks,
            "hard_errors": hard_errors,
            "warnings": warnings,
        }

    def generate_spotcheck_sample(
        self, df: pd.DataFrame, output_path: Path, n: int = 30
    ) -> pd.DataFrame:
        """Lấy mẫu phân tầng 30 cầu thủ (theo giải + nhóm giá trị + GK/cho mượn) với RANDOM_SEED cố định."""
        rng = np.random.default_rng(RANDOM_SEED)
        pool = df[df["market_value_eur"].notna()].copy()
        pool["market_value_tier"] = (
            pool.groupby("league_code")["market_value_eur"]
            .transform(lambda s: pd.qcut(s.rank(method="first"), q=3, labels=["low", "mid", "high"]))
            .astype(str)
        )

        selected_indices: List[int] = []
        per_league = max(1, n // len(ACTIVE_LEAGUES))
        tiers = ("low", "mid", "high")

        for lg in ACTIVE_LEAGUES:
            lg_pool = pool[pool["league_code"] == lg]
            lg_picks: List[int] = []
            per_tier = max(1, per_league // len(tiers))
            for tier in tiers:
                tier_idx = lg_pool[lg_pool["market_value_tier"] == tier].index.to_numpy()
                if len(tier_idx) > 0:
                    take = min(per_tier, len(tier_idx))
                    chosen = rng.choice(tier_idx, size=take, replace=False).tolist()
                    lg_picks.extend(chosen)

            # Bù nếu chưa đủ chỉ tiêu giải đấu
            while len(lg_picks) < per_league and len(lg_picks) < len(lg_pool):
                rem = lg_pool.index.difference(lg_picks).to_numpy()
                lg_picks.append(int(rng.choice(rem)))

            selected_indices.extend(lg_picks[:per_league])

        # Bảo đảm có tối thiểu 3 thủ môn (GK) và 3 cầu thủ cho mượn mà không phá vỡ phân bổ theo giải
        def _ensure_min_group(mask_col: pd.Series, min_count: int) -> None:
            nonlocal selected_indices
            current_cnt = int(mask_col.loc[selected_indices].sum())
            if current_cnt >= min_count:
                return
            candidates = pool[mask_col & ~pool.index.isin(selected_indices)]
            for cand_idx, cand_row in candidates.iterrows():
                if current_cnt >= min_count:
                    break
                # Thay một phần tử cùng giải (và ưu tiên cùng tier) chưa thuộc nhóm cần bảo vệ
                same_lg = [
                    idx
                    for idx in selected_indices
                    if pool.loc[idx, "league_code"] == cand_row["league_code"]
                    and pool.loc[idx, "position"] != "Goalkeeper"
                    and not bool(pool.loc[idx, "is_on_loan"])
                ]
                if not same_lg:
                    continue
                same_tier = [
                    idx for idx in same_lg if pool.loc[idx, "market_value_tier"] == cand_row["market_value_tier"]
                ]
                drop_idx = int(same_tier[0] if same_tier else same_lg[0])
                selected_indices[selected_indices.index(drop_idx)] = int(cand_idx)
                current_cnt += 1

        _ensure_min_group(pool["position"] == "Goalkeeper", min_count=3)
        _ensure_min_group(pool["is_on_loan"].fillna(False).astype(bool), min_count=3)

        sample = pool.loc[selected_indices].copy()
        sample = sample.sort_values(by=["league_code", "market_value_eur"], ascending=[True, False]).reset_index(drop=True)
        sample.insert(0, "qa_id", range(1, len(sample) + 1))

        qa_columns = [
            "qa_id",
            "player_id",
            "name",
            "league_code",
            "club_name",
            "position",
            "age",
            "is_on_loan",
            "market_value_tier",
            "market_value_raw",
            "market_value_eur",
            "appearances_2627",
            "minutes_played_2627",
            "appearances_2526",
            "minutes_played_2526",
            "player_url",
        ]
        sample = sample[qa_columns].copy()
        sample["qa_match_status"] = ""
        sample["qa_notes"] = ""

        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        sample.to_csv(output_path, index=False, encoding="utf-8")
        return sample

    def _compute_sha256(self) -> str:
        """Tính mã băm SHA-256 của tệp raw_players.csv theo từng khối 64KB."""
        hasher = hashlib.sha256()
        with self.raw_csv_path.open("rb") as f:
            for chunk in iter(lambda: f.read(65536), b""):
                hasher.update(chunk)
        return hasher.hexdigest()

    def write_metadata(
        self, df: pd.DataFrame, audit_summary: Dict[str, Any], output_path: Path
    ) -> None:
        """Tính mã băm SHA-256 của raw_players.csv và lưu metadata.json làm bằng chứng đóng băng."""
        sha256_hex = self._compute_sha256()
        try:
            rel_raw = str(self.raw_csv_path.resolve().relative_to(PROJECT_ROOT.resolve())).replace("\\", "/")
        except ValueError:
            rel_raw = str(self.raw_csv_path)

        payload: Dict[str, Any] = {
            "frozen_at": datetime.now(timezone.utc).isoformat(),
            "raw_csv_path": rel_raw,
            "file_size_bytes": int(self.raw_csv_path.stat().st_size),
            "sha256": sha256_hex,
            "row_count": int(len(df)),
            "col_count": int(len(df.columns)),
            "qa_gate_passed": True,
            "hard_errors": [],
            "warnings": audit_summary.get("warnings", []),
            "per_league_summary": audit_summary["schema"]["per_league_summary"],
            "completeness_summary": {
                "target_non_null_rate": audit_summary["completeness"]["target_non_null_rate"],
                "core_min_non_null_rate": audit_summary["completeness"]["core_min_non_null_rate"],
                "rates": audit_summary["completeness"]["rates"],
            },
            "range_summary": audit_summary["ranges"],
            "spotcheck_file": str(QA_SPOTCHECK_CSV.relative_to(PROJECT_ROOT)).replace("\\", "/"),
            "spotcheck_size": audit_summary.get("spotcheck_size", int(QA_THRESHOLDS["spotcheck_size"])),
        }

        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    def run(self) -> Dict[str, Any]:
        """Chạy toàn bộ các cổng kiểm định và báo lỗi rõ ràng nếu không đạt ngưỡng."""
        df = self.load_raw()
        schema_res = self.check_schema_and_duplicates(df)
        comp_res = self.check_completeness(df)
        range_res = self.check_value_ranges(df)

        hard_errors = (
            schema_res["hard_errors"] + comp_res["hard_errors"] + range_res["hard_errors"]
        )
        warnings = schema_res["warnings"] + comp_res["warnings"] + range_res["warnings"]

        if hard_errors:
            print("[RawDataValidator] KIỂM ĐỊNH THẤT BẠI (Hard errors):")
            for err in hard_errors:
                print(f"  - {err}")
            raise ValueError(f"Dữ liệu thô không vượt qua cổng kiểm định Ngày 1 ({len(hard_errors)} lỗi).")

        spotcheck_df = self.generate_spotcheck_sample(
            df, output_path=QA_SPOTCHECK_CSV, n=int(QA_THRESHOLDS["spotcheck_size"])
        )
        audit_summary: Dict[str, Any] = {
            "schema": schema_res,
            "completeness": comp_res,
            "ranges": range_res,
            "warnings": warnings,
            "spotcheck_size": int(len(spotcheck_df)),
        }
        self.write_metadata(df, audit_summary=audit_summary, output_path=RAW_METADATA_JSON)

        meta = json.loads(RAW_METADATA_JSON.read_text(encoding="utf-8"))
        print(
            f"[RawDataValidator] QA GATE PASSED: {meta['row_count']} dòng x {meta['col_count']} cột | "
            f"target={comp_res['target_non_null_rate']:.2%} | "
            f"core_min={comp_res['core_min_non_null_rate']:.2%} | "
            f"SHA-256={meta['sha256'][:16]}..."
        )
        print(
            f"[RawDataValidator] Đã xuất mẫu QA {len(spotcheck_df)} cầu thủ tới {QA_SPOTCHECK_CSV.name} "
            f"(GK={(spotcheck_df['position'] == 'Goalkeeper').sum()}, "
            f"loan={spotcheck_df['is_on_loan'].sum()})."
        )
        if warnings:
            print(f"[RawDataValidator] Soft warnings ({len(warnings)}):")
            for w in warnings:
                print(f"  - {w}")

        return audit_summary


if __name__ == "__main__":
    validator = RawDataValidator(RAW_PLAYERS_CSV)
    validator.run()
