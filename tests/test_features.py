"""Kiểm thử P1 (features.py) và P2 (preprocessing.py).

Chạy: python -m src.features && python -m src.preprocessing && pytest -q tests/test_features.py
Tầng 1: dữ liệu giả có trường hợp biên | Tầng 2: features_players.csv thật | Tầng 3: splits/
Tầng 4: Pipeline không rò rỉ | Tầng 5: sanity check mô hình (~20 giây).
"""

import hashlib
from pathlib import Path
import sys

import numpy as np
import pandas as pd
import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.config import FEATURES_PLAYERS_CSV, FORBIDDEN_LEAKY_COLUMNS, RAW_PLAYERS_CSV, SPLITS_DIR  # noqa: E402
from src.features import (  # noqa: E402
    CATEGORICAL_FEATURES, FLAG_FEATURES, NUMERIC_FEATURES, OUTPUT_COLUMNS, POSITION_GROUPS,
    PlayerFeatureEngineer,
)
from src.preprocessing import DatasetSplitter, ValuationPreprocessor, load_splits  # noqa: E402

TARGET = "market_value_eur"


# ---------------------------------------------------------------- dữ liệu dùng chung
@pytest.fixture(scope="module")
def raw() -> pd.DataFrame:
    return pd.read_csv(RAW_PLAYERS_CSV, dtype={"player_id": str})


@pytest.fixture(scope="module")
def feats() -> pd.DataFrame:
    return pd.read_csv(FEATURES_PLAYERS_CSV, dtype={"player_id": str})


@pytest.fixture(scope="module")
def splits(feats):
    return load_splits(feats, SPLITS_DIR)


def _toy_players(raw: pd.DataFrame) -> pd.DataFrame:
    """6 cầu thủ giả dựng từ khuôn 1 dòng thật, mỗi người mang một trường hợp biên."""
    base = raw.iloc[[0]].copy()
    base["scraped_at"] = "2026-12-12T07:00:00+00:00"
    base["date_of_birth"] = "2001-12-12"  # tròn 25 tuổi
    base["contract_expiry_date"] = "2028-12-12"
    base["club_league_rank"], base["league_code"] = 1, "GB1"
    base["club_points"], base["club_matches_played"] = 30, 15
    for s in ("2627", "2526"):
        for c, v in dict(in_squad=10, appearances=10, minutes_played=900, goals=3, assists=2,
                         yellow_cards=1, second_yellow_cards=0, red_cards=0, subs_on=2,
                         subs_off=1, ppg=2.0).items():
            base[f"{c}_{s}"] = float(v)
    rows = []
    for pid in "ABCDEF":
        r = base.copy()
        r["player_id"], r[TARGET] = pid, 1_000_000.0
        rows.append(r)
    df = pd.concat(rows, ignore_index=True)
    i = df.set_index("player_id").index.get_loc
    # B: 0 phút mùa 26/27
    for c in ("appearances", "minutes_played", "goals", "assists", "yellow_cards", "subs_on", "subs_off"):
        df.loc[i("B"), f"{c}_2627"] = 0.0
    df.loc[i("B"), "ppg_2627"] = np.nan
    # C: thiếu toàn bộ mùa 25/26
    df.loc[i("C"), [c for c in df.columns if c.endswith("_2526")]] = np.nan
    # D: thiếu hợp đồng; E: thiếu nhãn; F: hạng cuối giải 18 đội
    df.loc[i("D"), ["contract_expiry_date", "contract_expiry_year"]] = np.nan
    df.loc[i("E"), TARGET] = np.nan
    df.loc[i("F"), ["league_code", "club_league_rank"]] = ["L1", 18]
    return df


# ---------------------------------------------------------------- Tầng 1: logic trên dữ liệu giả
def test_toy_edge_cases(raw):
    out = PlayerFeatureEngineer().transform(_toy_players(raw)).set_index("player_id")

    assert "E" not in out.index, "Dòng thiếu nhãn phải bị loại"
    assert len(out) == 5

    a = out.loc["A"]
    assert a["ga_p90_2627"] == pytest.approx(0.5)  # (3+2)/900*90
    assert a["start_rate_2627"] == pytest.approx(0.8)  # (10-2)/10
    assert a["missing_2526"] == 0 and a["has_played_2627"] == 1
    assert a["age_exact"] == pytest.approx(25.0, abs=0.01) and a["age_sq"] == pytest.approx(0.0, abs=1e-3)
    assert a["contract_years_left"] == pytest.approx(2.0, abs=0.01)
    assert a["rank_pct"] == 0.0 and a["club_ppm"] == pytest.approx(2.0)

    b = out.loc["B"]
    assert b["has_played_2627"] == 0
    assert b[["goals_p90_2627", "ga_p90_2627", "cards_p90_2627", "start_rate_2627", "ppg_2627"]].eq(0).all()

    c = out.loc["C"]
    assert c["missing_2526"] == 1 and c["has_played_2526"] == 0
    assert c[[f for f in NUMERIC_FEATURES if f.endswith("_2526")]].eq(0).all()

    d = out.loc["D"]
    assert d["contract_missing"] == 1 and pd.isna(d["contract_years_left"])

    assert out.loc["F", "rank_pct"] == 1.0  # hạng 18/18


def test_per90_floor_for_low_minutes(raw):
    df = _toy_players(raw).iloc[[0]].copy()
    df[["minutes_played_2627", "appearances_2627", "in_squad_2627", "yellow_cards_2627"]] = [2.0, 1.0, 1.0, 1.0]
    out = PlayerFeatureEngineer().transform(df)
    assert out["cards_p90_2627"].iloc[0] == pytest.approx(1.0), "Mẫu số per-90 phải tối thiểu 90 phút"


def test_all_positions_mapped(raw):
    assert set(raw["position"].unique()) <= set(POSITION_GROUPS)


def test_leakage_guard_raises(feats):
    with pytest.raises(ValueError):
        PlayerFeatureEngineer().verify_no_leakage(feats.assign(market_value_raw="€1.00m"))


# ---------------------------------------------------------------- Tầng 2: features_players.csv thật
def test_features_file_shape_and_columns(raw, feats):
    assert list(feats.columns) == OUTPUT_COLUMNS
    assert len(feats) == int((raw[TARGET] > 0).sum()) == 2606
    assert feats["player_id"].is_unique
    assert (feats[TARGET] > 0).all()
    assert not set(FORBIDDEN_LEAKY_COLUMNS) & set(feats.columns)
    assert not {"club_id", "name", "club_name"} & set(feats.columns)


def test_flags_match_raw(raw, feats):
    kept = raw[raw[TARGET] > 0]
    assert feats["missing_2526"].sum() == kept["minutes_played_2526"].isna().sum()
    assert feats["contract_missing"].sum() == kept["contract_expiry_date"].isna().sum()


def test_nan_only_where_expected_and_no_inf(feats):
    nan_cols = set(feats.columns[feats.isna().any()])
    assert nan_cols <= {"contract_years_left", "tenure_years", "height_cm", "foot"}, nan_cols
    num = feats[NUMERIC_FEATURES + FLAG_FEATURES].to_numpy(dtype=float)
    assert not np.isinf(num).any()


def test_value_ranges(feats):
    assert feats["age_exact"].between(15, 45).all()
    assert feats["rank_pct"].between(0, 1).all()
    assert (feats.filter(like="p90") >= 0).all().all()
    assert feats.filter(like="start_rate").stack().between(0, 1).all()
    assert feats[FLAG_FEATURES].isin([0, 1]).all().all()


# ---------------------------------------------------------------- Tầng 3: splits/
def test_splits_partition(feats, splits):
    train, test, cv = splits
    tr_ids, te_ids = set(train["player_id"]), set(test["player_id"])
    assert not tr_ids & te_ids
    assert tr_ids | te_ids == set(feats["player_id"])
    assert abs(len(test) - 0.2 * len(feats)) <= 1
    val_pos = np.concatenate([v for _, v in cv])
    assert len(cv) == 5 and np.array_equal(np.sort(val_pos), np.arange(len(train)))
    assert all(abs(len(v) - len(train) / 5) <= 2 for _, v in cv)


def test_splits_stratified(splits):
    train, test, _ = splits
    m_tr, m_te = train[TARGET].median(), test[TARGET].median()
    assert abs(m_tr - m_te) / m_tr < 0.10


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_splits_reproducible(feats, tmp_path):
    DatasetSplitter(random_state=42).split_and_save(feats, TARGET, tmp_path)
    for name in ("train_idx.csv", "test_idx.csv", "cv_folds.csv"):
        assert _sha(tmp_path / name) == _sha(SPLITS_DIR / name), f"{name} không tái lập được"


# ---------------------------------------------------------------- Tầng 4: Pipeline không rò rỉ
def _prep(scale=True):
    return ValuationPreprocessor(NUMERIC_FEATURES, CATEGORICAL_FEATURES, FLAG_FEATURES).build_pipeline(scale)


def test_pipeline_clean_matrix(splits):
    train, test, _ = splits
    pre = _prep().fit(train)
    Xtr, Xte = pre.transform(train), pre.transform(test)
    assert np.isfinite(Xtr).all() and np.isfinite(Xte).all()
    assert Xtr.shape[1] == Xte.shape[1]


def test_pipeline_fits_on_train_only(feats, splits):
    train, _, _ = splits
    pre = _prep().fit(train)
    medians = pre.named_transformers_["num"].named_steps["simpleimputer"].statistics_
    j = NUMERIC_FEATURES.index("contract_years_left")
    assert medians[j] == pytest.approx(train["contract_years_left"].median())
    scaled = pre.transform(train)[:, : len(NUMERIC_FEATURES)]
    assert np.allclose(scaled.mean(axis=0), 0, atol=1e-6)


def test_pipeline_unknown_category_and_unscaled(splits):
    train, test, _ = splits
    odd = test.head(1).assign(nationality="Atlantis", league_code="XX1")
    assert np.isfinite(_prep().fit(train).transform(odd)).all()
    raw_num = _prep(scale=False).fit(train).transform(test)[:, NUMERIC_FEATURES.index("age_exact")]
    assert raw_num.min() > 15  # không chuẩn hóa: giữ thang tuổi gốc


# ---------------------------------------------------------------- Tầng 5: sanity check mô hình
def test_model_sanity(splits):
    from sklearn.dummy import DummyRegressor
    from sklearn.ensemble import HistGradientBoostingRegressor
    from sklearn.linear_model import Ridge
    from sklearn.metrics import mean_absolute_error, r2_score
    from sklearn.pipeline import make_pipeline

    train, _, cv = splits
    y = train[TARGET].to_numpy()
    models = {
        "dummy": lambda: make_pipeline(_prep(), DummyRegressor(strategy="median")),
        "ridge": lambda: make_pipeline(_prep(), Ridge(alpha=1.0)),
        "hgb": lambda: make_pipeline(_prep(scale=False), HistGradientBoostingRegressor(
            max_iter=400, learning_rate=0.05, min_samples_leaf=20, random_state=42)),
    }
    mae, r2 = {}, {}
    for name, make in models.items():
        p = np.empty_like(y)
        for tr, va in cv:
            p[va] = np.expm1(make().fit(train.iloc[tr], np.log1p(y[tr])).predict(train.iloc[va]))
        mae[name], r2[name] = mean_absolute_error(y, p), r2_score(y, p)
    print({k: round(v / 1e6, 2) for k, v in mae.items()}, {k: round(v, 3) for k, v in r2.items()})
    assert mae["ridge"] < 0.8 * mae["dummy"], "Đặc trưng không giúp được Ridge"
    assert 0.6 < r2["hgb"] < 0.9, f"R² HGB bất thường ({r2['hgb']:.3f}): kiểm tra lỗi hoặc rò rỉ"
