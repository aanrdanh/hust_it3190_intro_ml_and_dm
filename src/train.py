"""Mô-đun huấn luyện thang mô hình IT3190 + Boosting và nghiên cứu ablation log1p (Sprint 3).

Mọi mô hình dùng chung: đặc trưng (src.features), tập chia + 5 fold cố định (src.preprocessing.load_splits),
ValuationPreprocessor fit trên fold train, và metric Euro (src.evaluate). Tập test KHÔNG được dùng ở đây.

Thêm / tinh chỉnh mô hình: sửa MODEL_SPECS (một dòng mỗi mô hình).
"""

import argparse
import json
import time
import warnings
from typing import Any, Callable, Dict, List, Optional, Tuple

import joblib
import numpy as np
import pandas as pd
from scipy.stats import loguniform, uniform
from lightgbm import LGBMRegressor
from sklearn.compose import TransformedTargetRegressor
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import Lasso, LinearRegression, Ridge
from sklearn.model_selection import RandomizedSearchCV, cross_val_score
from sklearn.neighbors import KNeighborsRegressor
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVR
from sklearn.tree import DecisionTreeRegressor
from xgboost import XGBRegressor

from src.config import (
    CV_FOLD_METRICS_CSV,
    CV_OOF_PREDICTIONS_CSV,
    CV_RESULTS_CSV,
    FEATURES_PLAYERS_CSV,
    FIGURES_DIR,
    MODELS_DIR,
    RANDOM_SEED,
    SPLITS_DIR,
    TUNING_RESULTS_JSON,
)
from src.evaluate import compute_regression_metrics
from src.features import CATEGORICAL_FEATURES, FLAG_FEATURES, NUMERIC_FEATURES, TARGET_COL
from src.preprocessing import ValuationPreprocessor, load_splits

# Tên -> (hàm tạo mô hình, chuẩn hóa cột số?, chuẩn hóa y?). Boosting đã tinh chỉnh (xem tuning_results.json).
# SVR/MLP nhạy thang đo của y (y gốc ~1e7: SVR thành hằng số, MLP đoán 0; log y không chuẩn hóa: MLP ngoại suy
# ra hàng tỷ €) nên y được StandardScaler trong từng fold — biến đổi tuyến tính, fit trên fold train, không rò rỉ.
MODEL_SPECS: Dict[str, Tuple[Callable[[], Any], bool, bool]] = {
    "dummy": (lambda: DummyRegressor(strategy="median"), True, False),
    "linear": (lambda: LinearRegression(), True, False),
    "ridge": (lambda: Ridge(alpha=1.0), True, False),
    "lasso": (lambda: Lasso(alpha=0.001, max_iter=10000), True, False),
    "knn": (lambda: KNeighborsRegressor(n_neighbors=10, weights="distance"), True, False),
    "svr": (lambda: SVR(kernel="rbf", C=10.0, epsilon=0.1), True, True),
    "mlp": (lambda: MLPRegressor(hidden_layer_sizes=(64, 32), early_stopping=True,
                                 alpha=1e-3, max_iter=1000, random_state=RANDOM_SEED), True, True),
    "tree": (lambda: DecisionTreeRegressor(max_depth=8, min_samples_leaf=10,
                                           random_state=RANDOM_SEED), False, False),
    "rf": (lambda: RandomForestRegressor(n_estimators=500, min_samples_leaf=2, n_jobs=-1,
                                         random_state=RANDOM_SEED), False, False),
    "xgb": (lambda: XGBRegressor(n_estimators=600, learning_rate=0.05, max_depth=5, subsample=0.8,
                                 colsample_bytree=0.8, n_jobs=-1, random_state=RANDOM_SEED), False, False),
    # lgbm: tham số từ `--tune lgbm` (14/12, MAE CV 4.85 -> 4.74M€ sau khi làm tròn tham số); xgb giữ nguyên vì tinh chỉnh không tốt hơn
    "lgbm": (lambda: LGBMRegressor(n_estimators=600, learning_rate=0.028, num_leaves=31, min_child_samples=10,
                                   subsample=0.73, subsample_freq=1, colsample_bytree=0.92, reg_lambda=2.85,
                                   n_jobs=-1, random_state=RANDOM_SEED, verbose=-1), False, False),
}
METRICS = ("MAE", "RMSE", "MAPE", "R2")

# Không gian tìm siêu tham số (chỉ boosting; tiền tố trỏ tới mô hình bên trong TransformedTargetRegressor/Pipeline)
_BOOST_COMMON = {
    "n_estimators": [300, 600, 1000, 1500],
    "learning_rate": loguniform(0.01, 0.1),
    "subsample": uniform(0.6, 0.4),
    "colsample_bytree": uniform(0.5, 0.5),
    "reg_lambda": loguniform(0.1, 10),
}
PARAM_SPACES: Dict[str, Dict[str, Any]] = {
    "xgb": {**_BOOST_COMMON, "max_depth": [3, 4, 5, 6, 8], "min_child_weight": [1, 3, 5, 10]},
    "lgbm": {**_BOOST_COMMON, "num_leaves": [15, 31, 63], "min_child_samples": [5, 10, 20, 40]},
    # Random Forest: mô hình tốt nhất trong chương trình IT3190 (L8), tinh chỉnh để so sánh với boosting
    "rf": {"n_estimators": [300, 500, 800], "max_features": [0.2, 0.33, 0.5, 0.7, 1.0],
           "min_samples_leaf": [1, 2, 4, 8], "max_depth": [None, 10, 20, 30]},
}


def build_model(name: str, use_log_target: bool) -> Any:
    """Tạo Pipeline(tiền xử lý + mô hình); khi học trên log1p(y), predict() vẫn trả về Euro."""
    make_estimator, scale, scale_target = MODEL_SPECS[name]
    pre = ValuationPreprocessor(NUMERIC_FEATURES, CATEGORICAL_FEATURES, FLAG_FEATURES).build_pipeline(scale)
    estimator = make_estimator()
    if scale_target:
        estimator = TransformedTargetRegressor(regressor=estimator, transformer=StandardScaler())
    pipe = Pipeline([("pre", pre), ("model", estimator)])
    if use_log_target:
        return TransformedTargetRegressor(regressor=pipe, func=np.log1p, inverse_func=np.expm1)
    return pipe


def _load_train() -> Tuple[pd.DataFrame, List[Tuple[np.ndarray, np.ndarray]]]:
    """Nạp tập train và 5 fold cố định (tập test bị bỏ qua có chủ đích)."""
    feats = pd.read_csv(FEATURES_PLAYERS_CSV, dtype={"player_id": str})
    train, _test_not_used, cv = load_splits(feats, SPLITS_DIR)
    return train, cv


def run_cv_ladder(use_log_target: bool = False, models: Optional[List[str]] = None) -> Dict[str, Any]:
    """Chạy 5-fold CV cho Dummy, Ridge/Lasso, KNN, SVR, RF, MLP, XGBoost, LightGBM.

    Trả về dict: fold_metrics (mỗi mô hình × fold), summary (mean/std), oof (dự đoán ngoài fold, Euro).
    """
    train, cv = _load_train()
    y = train[TARGET_COL].to_numpy(dtype=float)
    mode = "log" if use_log_target else "raw"
    fold_rows, oof_rows = [], []

    for name in models or list(MODEL_SPECS):
        oof = np.empty_like(y)
        n_warn = 0
        for k, (tr_pos, va_pos) in enumerate(cv):
            start = time.perf_counter()
            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter("always", ConvergenceWarning)
                model = build_model(name, use_log_target).fit(train.iloc[tr_pos], y[tr_pos])
                oof[va_pos] = model.predict(train.iloc[va_pos])
            n_warn += sum(issubclass(w.category, ConvergenceWarning) for w in caught)
            fold_rows.append({"model": name, "target": mode, "fold": k,
                              **compute_regression_metrics(y[va_pos], oof[va_pos]),
                              "fit_seconds": time.perf_counter() - start})
        if n_warn:
            print(f"[train] Cảnh báo: {name}/{mode} có {n_warn} ConvergenceWarning qua 5 fold.")
        oof_rows.append(pd.DataFrame({"player_id": train["player_id"], "model": name, "target": mode,
                                      "y_true": y, "y_pred": oof}))
        last = pd.DataFrame(fold_rows[-len(cv):])
        print(f"[train] {name:6s} {mode}: MAE={last.MAE.mean() / 1e6:6.2f}M€ ± {last.MAE.std() / 1e6:.2f} "
              f"| R2={last.R2.mean():.3f} | {last.fit_seconds.sum():.1f}s")

    fold_metrics = pd.DataFrame(fold_rows)
    summary = fold_metrics.groupby(["model", "target"], sort=False)[list(METRICS)].agg(["mean", "std"])
    summary.columns = [f"{m}_{s}" for m, s in summary.columns]
    return {"fold_metrics": fold_metrics, "summary": summary.reset_index(),
            "oof": pd.concat(oof_rows, ignore_index=True)}


def tune_model(name: str, n_iter: int = 20) -> Dict[str, Any]:
    """Tìm siêu tham số ngẫu nhiên trên đúng 5 fold cố định (học log1p(y), chấm MAE theo Euro).

    Lưu ý: chọn tham số trên cùng các fold nên MAE tốt nhất hơi lạc quan; tập test mới là thước đo độc lập.
    """
    train, cv = _load_train()
    y = train[TARGET_COL].to_numpy(dtype=float)
    space = {f"regressor__model__{k}": v for k, v in PARAM_SPACES[name].items()}
    search = RandomizedSearchCV(build_model(name, use_log_target=True), space, n_iter=n_iter, cv=cv,
                                scoring="neg_mean_absolute_error", random_state=RANDOM_SEED, n_jobs=1)
    search.fit(train, y)
    default_mae = -cross_val_score(build_model(name, use_log_target=True), train, y, cv=cv,
                                   scoring="neg_mean_absolute_error").mean()
    best = {k: (v.item() if hasattr(v, "item") else v) for k, v in search.best_params_.items()}
    print(f"[train] tune {name}: MAE mặc định {default_mae / 1e6:.3f}M€ -> tốt nhất "
          f"{-search.best_score_ / 1e6:.3f}M€ | {best}")
    return {"model": name, "best_params": best, "best_mae": float(-search.best_score_),
            "cv_mae_default": float(default_mae)}


def fit_final(name: str, use_log_target: bool) -> Any:
    """Fit mô hình trên TOÀN BỘ tập train và lưu vào models/<name>_<raw|log>.joblib."""
    train, _ = _load_train()
    model = build_model(name, use_log_target).fit(train, train[TARGET_COL].to_numpy(dtype=float))
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    path = MODELS_DIR / f"{name}_{'log' if use_log_target else 'raw'}.joblib"
    joblib.dump(model, path)
    print(f"[train] Đã lưu {path}")
    return model


def _plot_results(summary: pd.DataFrame) -> None:
    """Hình 09 (MAE theo mô hình, raw vs log) và hình 10 (MAE & RMSE: raw vs log)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    colors = {"log": "#257de0", "raw": "#f47230"}  # slot 1 & 2 palette đã kiểm định (dataviz)
    labels = {"log": "Học trên log1p(y)", "raw": "Học trên y gốc"}
    text, grid = "#191919", "#e7e7e7"
    wide = summary.pivot(index="model", columns="target")
    modes = [m for m in ("log", "raw") if m in summary["target"].unique()]
    order = wide[("MAE_mean", modes[0])].sort_values(ascending=False).index
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    def style(ax, xlabel):
        ax.set_xlabel(xlabel, color=text)
        ax.grid(axis="x", color=grid, linewidth=0.8)
        ax.set_axisbelow(True)
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        ax.tick_params(colors=text, length=0)

    # Hình 09: MAE trung bình ± std theo mô hình
    fig, ax = plt.subplots(figsize=(8, 6))
    pos, h = np.arange(len(order)), 0.38
    for i, mode in enumerate(modes):
        mean = wide.loc[order, ("MAE_mean", mode)] / 1e6
        std = wide.loc[order, ("MAE_std", mode)] / 1e6
        ax.barh(pos + (0.5 - i) * h * (len(modes) > 1), mean, height=h - 0.04, xerr=std,
                color=colors[mode], label=labels[mode], error_kw={"ecolor": text, "lw": 1})
    ax.set_yticks(pos, order)
    style(ax, "MAE (triệu €) — trung bình ± độ lệch chuẩn 5 fold")
    ax.set_title("So sánh mô hình trên 5-fold CV (tập train)", color=text, loc="left")
    ax.legend(frameon=False, loc="upper right")
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "09_cv_ladder_mae.png", dpi=150)
    plt.close(fig)

    # Hình 10: hai bảng con cùng đơn vị € — MAE và RMSE, raw vs log
    if len(modes) == 2:
        fig, axes = plt.subplots(1, 2, figsize=(11, 6), sharey=True)
        for ax, metric in zip(axes, ("MAE", "RMSE")):
            for i, mode in enumerate(modes):
                ax.barh(pos + (0.5 - i) * h, wide.loc[order, (f"{metric}_mean", mode)] / 1e6,
                        height=h - 0.04, color=colors[mode], label=labels[mode])
            style(ax, f"{metric} (triệu €)")
            ax.set_title(metric, color=text, loc="left")
        axes[0].set_yticks(pos, order)
        axes[1].legend(frameon=False, loc="upper right")
        fig.suptitle("Ablation: học trên y gốc vs log1p(y) (metric tính trên Euro)", color=text, x=0.01, ha="left")
        fig.tight_layout()
        fig.savefig(FIGURES_DIR / "10_log_ablation.png", dpi=150)
        plt.close(fig)


def _markdown_table(summary: pd.DataFrame) -> str:
    """Bảng Markdown gọn (triệu €) để chép vào báo cáo."""
    rows = ["| Mô hình | Target | MAE (M€) | RMSE (M€) | MAPE | R² |", "|---|---|---:|---:|---:|---:|"]
    for r in summary.sort_values("MAE_mean").itertuples():
        rows.append(f"| {r.model} | {r.target} | {r.MAE_mean / 1e6:.2f} ± {r.MAE_std / 1e6:.2f} | "
                    f"{r.RMSE_mean / 1e6:.2f} ± {r.RMSE_std / 1e6:.2f} | {r.MAPE_mean:.1%} | "
                    f"{r.R2_mean:.3f} ± {r.R2_std:.3f} |")
    return "\n".join(rows)


def main() -> None:
    """CLI: chạy thang mô hình (raw và/hoặc log) hoặc fit mô hình cuối và lưu."""
    parser = argparse.ArgumentParser(description="Huấn luyện thang mô hình IT3190 trên 5-fold CV cố định.")
    parser.add_argument("--models", nargs="+", choices=list(MODEL_SPECS), default=None,
                        help="Tập con mô hình (mặc định: tất cả).")
    parser.add_argument("--target", choices=["raw", "log", "both"], default="both",
                        help="Học trên y gốc, log1p(y), hay cả hai (ablation).")
    parser.add_argument("--fit-final", metavar="MODEL", choices=list(MODEL_SPECS), default=None,
                        help="Fit MODEL trên toàn bộ train và lưu vào models/ (không chạy CV).")
    parser.add_argument("--tune", nargs="+", choices=list(PARAM_SPACES), default=None,
                        help="Tìm siêu tham số (RandomizedSearchCV, 5 fold cố định) và ghi tuning_results.json.")
    parser.add_argument("--n-iter", type=int, default=20, help="Số tổ hợp thử cho --tune.")
    args = parser.parse_args()

    if args.tune:
        # Gộp với kết quả cũ (theo tên mô hình) để tinh chỉnh mô hình này không xóa kết quả mô hình khác
        old = json.loads(TUNING_RESULTS_JSON.read_text(encoding="utf-8")) if TUNING_RESULTS_JSON.exists() else []
        new = [tune_model(m, args.n_iter) for m in args.tune]
        results = [r for r in old if r["model"] not in args.tune] + new
        TUNING_RESULTS_JSON.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"[train] Đã ghi {TUNING_RESULTS_JSON}")
        return

    if args.fit_final:
        if args.target == "both":
            parser.error("--fit-final cần --target raw hoặc log.")
        fit_final(args.fit_final, args.target == "log")
        return

    modes = {"raw": [False], "log": [True], "both": [False, True]}[args.target]
    results = [run_cv_ladder(use_log_target=m, models=args.models) for m in modes]
    summary = pd.concat([r["summary"] for r in results], ignore_index=True).sort_values("MAE_mean")
    CV_RESULTS_CSV.parent.mkdir(parents=True, exist_ok=True)
    summary.to_csv(CV_RESULTS_CSV, index=False, float_format="%.6g")  # làm tròn: ổn định git diff
    pd.concat([r["fold_metrics"] for r in results]).drop(columns="fit_seconds").to_csv(
        CV_FOLD_METRICS_CSV, index=False, float_format="%.6g")
    pd.concat([r["oof"] for r in results]).to_csv(CV_OOF_PREDICTIONS_CSV, index=False)
    _plot_results(summary)
    print("\n" + _markdown_table(summary))
    print(f"\n[train] Đã ghi {CV_RESULTS_CSV.name}, {CV_FOLD_METRICS_CSV.name}, "
          f"{CV_OOF_PREDICTIONS_CSV.name} (local) và hình vào {FIGURES_DIR}")


if __name__ == "__main__":
    main()
