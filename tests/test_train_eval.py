"""Kiểm thử P4: metric Euro (evaluate.py) và thang mô hình CV (train.py). Chỉ dùng mô hình nhẹ.

Chạy: pytest -q tests/test_train_eval.py  (cần features_players.csv + splits/ từ P1/P2)
"""

from pathlib import Path
import sys

import numpy as np
import pandas as pd
import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.config import FEATURES_PLAYERS_CSV, SPLITS_DIR  # noqa: E402
from src.evaluate import compute_regression_metrics  # noqa: E402
from src.preprocessing import load_splits  # noqa: E402
from src.train import build_model, run_cv_ladder  # noqa: E402


def test_metrics_hand_calculated():
    m = compute_regression_metrics(np.array([100.0, 200.0]), np.array([110.0, 180.0]))
    assert m["MAE"] == pytest.approx(15.0)  # (10 + 20) / 2
    assert m["RMSE"] == pytest.approx(np.sqrt((100 + 400) / 2))  # 15.81
    assert m["MAPE"] == pytest.approx((0.10 + 0.10) / 2)  # 10/100, 20/200
    assert m["R2"] == pytest.approx(1 - 500 / 5000)  # SS_res=500, SS_tot=2*50²=5000 → 0.9


@pytest.mark.parametrize("y_true, y_pred", [
    ([1.0, 2.0], [1.0]),            # khác độ dài
    ([1.0, np.nan], [1.0, 2.0]),    # NaN
    ([0.0, 2.0], [1.0, 2.0]),       # y <= 0 (MAPE chia cho 0)
])
def test_metrics_reject_bad_input(y_true, y_pred):
    with pytest.raises(ValueError):
        compute_regression_metrics(np.array(y_true), np.array(y_pred))


@pytest.fixture(scope="module")
def ladder():
    return run_cv_ladder(use_log_target=True, models=["dummy", "ridge"])


def test_log_target_predicts_euro():
    feats = pd.read_csv(FEATURES_PLAYERS_CSV, dtype={"player_id": str})
    train, _, _ = load_splits(feats, SPLITS_DIR)
    pred = build_model("ridge", use_log_target=True).fit(train, train["market_value_eur"]).predict(train)
    assert np.median(pred) > 1e5, "predict() phải trả về Euro (không phải thang log ~15)"


def test_ladder_runs_and_shapes(ladder):
    fm = ladder["fold_metrics"]
    assert set(fm["model"]) == {"dummy", "ridge"} and set(fm["fold"]) == set(range(5))
    assert {"MAE", "RMSE", "MAPE", "R2"} <= set(fm.columns)
    assert len(ladder["oof"]) == 2 * 2084
    assert ladder["oof"]["y_pred"].notna().all()


def test_no_test_ids_used(ladder):
    feats = pd.read_csv(FEATURES_PLAYERS_CSV, dtype={"player_id": str})
    _, test, _ = load_splits(feats, SPLITS_DIR)
    assert not set(ladder["oof"]["player_id"]) & set(test["player_id"])


def test_ridge_beats_dummy(ladder):
    mae = ladder["summary"].set_index("model")["MAE_mean"]
    assert mae["ridge"] < 0.8 * mae["dummy"]


def test_tune_model_smoke():
    from src.train import tune_model

    res = tune_model("lgbm", n_iter=2)
    assert {"model", "best_params", "best_mae", "cv_mae_default"} <= set(res)
    assert all(k.startswith("regressor__model__") for k in res["best_params"])
    assert np.isfinite(res["best_mae"]) and res["best_mae"] > 0


@pytest.fixture(scope="module")
def small_xgb():
    feats = pd.read_csv(FEATURES_PLAYERS_CSV, dtype={"player_id": str})
    train, _, _ = load_splits(feats, SPLITS_DIR)
    sub = train.iloc[:300]
    return build_model("xgb", use_log_target=True).fit(sub, sub["market_value_eur"]), train.iloc[300:350]


def test_shap_importance_shape(small_xgb):
    from src.evaluate import shap_importance

    model, X = small_xgb
    values, X_t, names = shap_importance(model, X)
    assert values.shape == (50, len(names)) == X_t.shape
    assert np.isfinite(values).all()


def test_plot_shap_writes_files(small_xgb, tmp_path):
    from src.evaluate import plot_shap

    model, X = small_xgb
    table = plot_shap(model, X, tmp_path)
    assert (tmp_path / "11_shap_summary.png").exists() and (tmp_path / "12_shap_importance.png").exists()
    assert (table["mean_abs_shap"] >= 0).all() and table["mean_abs_shap"].is_monotonic_decreasing
    assert "nationality" in set(table["feature"])  # one-hot đã gộp về cột gốc
