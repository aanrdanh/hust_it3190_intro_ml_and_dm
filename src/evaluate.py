"""Mô-đun tính MAE, RMSE, MAPE, R^2 theo Euro thực, vẽ SHAP và xuất Top-10 sai số (Sprint 3–4)."""

import argparse
import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np
import pandas as pd
from sklearn.metrics import (
    mean_absolute_error,
    mean_absolute_percentage_error,
    r2_score,
    root_mean_squared_error,
)


def compute_regression_metrics(
    y_true_eur: np.ndarray, y_pred_eur: np.ndarray
) -> Dict[str, float]:
    """Tính MAE, RMSE, MAPE và R^2 sau khi quy đổi dự đoán về đơn vị Euro thực.

    Đầu vào phải đã ở đơn vị Euro (mô hình học trên log1p(y) cần expm1 trước — train.py dùng
    TransformedTargetRegressor nên predict() đã trả về Euro). MAPE trả về dạng tỷ lệ (0.61 = 61%).
    Dự đoán âm (ví dụ hồi quy tuyến tính trên y gốc) KHÔNG bị cắt để báo cáo đúng thực tế.
    """
    y_true = np.asarray(y_true_eur, dtype=float)
    y_pred = np.asarray(y_pred_eur, dtype=float)
    if y_true.shape != y_pred.shape:
        raise ValueError(f"Kích thước khác nhau: y_true {y_true.shape} vs y_pred {y_pred.shape}.")
    if not (np.isfinite(y_true).all() and np.isfinite(y_pred).all()):
        raise ValueError("y_true / y_pred chứa NaN hoặc Inf.")
    if (y_true <= 0).any():
        raise ValueError("y_true phải > 0 (MAPE chia cho giá trị thực).")
    return {
        "MAE": float(mean_absolute_error(y_true, y_pred)),
        "RMSE": float(root_mean_squared_error(y_true, y_pred)),
        "MAPE": float(mean_absolute_percentage_error(y_true, y_pred)),
        "R2": float(r2_score(y_true, y_pred)),
    }


def _unwrap(model: Any) -> Tuple[Any, Any]:
    """Tách (bộ tiền xử lý đã fit, mô hình cây đã fit) từ TransformedTargetRegressor(Pipeline)."""
    pipe = getattr(model, "regressor_", model)
    return pipe.named_steps["pre"], pipe.named_steps["model"]


def _original_feature(name: str) -> str:
    """Đưa tên sau ColumnTransformer (vd. cat__nationality_Brazil) về cột gốc (nationality)."""
    from src.features import CATEGORICAL_FEATURES

    base = name.split("__", 1)[-1]
    if name.startswith("cat__"):
        for col in sorted(CATEGORICAL_FEATURES, key=len, reverse=True):  # position_group trước position
            if base.startswith(col + "_"):
                return col
    return base


def shap_importance(model: Any, X: pd.DataFrame) -> Tuple[np.ndarray, np.ndarray, List[str]]:
    """Tính SHAP (TreeExplainer) trên X đã tiền xử lý. Đơn vị: log1p(€) khi mô hình học trên log1p(y)."""
    import shap

    pre, tree = _unwrap(model)
    X_t = np.asarray(pre.transform(X), dtype=float)
    names = [str(n) for n in pre.get_feature_names_out()]
    values = np.asarray(shap.TreeExplainer(tree).shap_values(X_t))
    return values, X_t, names


def plot_shap(model: Any, X: pd.DataFrame, out_dir: Path) -> pd.DataFrame:
    """Vẽ 11_shap_summary.png (beeswarm) + 12_shap_importance.png (mean|SHAP| gộp one-hot về cột gốc)."""
    import shap

    values, X_t, names = shap_importance(model, X)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    short = [n.split("__", 1)[-1] for n in names]

    plt.figure()
    shap.summary_plot(values, X_t, feature_names=short, max_display=20, show=False, plot_size=(8, 7))
    plt.xlabel("Giá trị SHAP (đơn vị log1p(€); +0,5 ≈ giá trị ×1,65)")
    plt.title("SHAP — 20 đặc trưng ảnh hưởng nhất (tập train)", loc="left")
    plt.tight_layout()
    plt.savefig(out_dir / "11_shap_summary.png", dpi=150, bbox_inches="tight")
    plt.close("all")

    table = (pd.DataFrame(np.abs(values), columns=[_original_feature(n) for n in names])
             .T.groupby(level=0).sum().T.mean()  # cộng |SHAP| các cột one-hot của cùng một biến gốc
             .sort_values(ascending=False).rename("mean_abs_shap").rename_axis("feature").reset_index())
    top = table.head(20)[::-1]
    fig, ax = plt.subplots(figsize=(7, 6))
    ax.barh(top["feature"], top["mean_abs_shap"], color="#257de0", height=0.6)
    ax.set_xlabel("mean |SHAP| (log1p(€)), one-hot gộp về cột gốc")
    ax.set_title("Mức độ quan trọng của đặc trưng (SHAP, tập train)", loc="left")
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="x", color="#e7e7e7")
    ax.set_axisbelow(True)
    fig.tight_layout()
    fig.savefig(out_dir / "12_shap_importance.png", dpi=150, bbox_inches="tight")
    plt.close(fig)
    return table


def _load_features() -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Nạp (train_df, test_df) theo splits cố định."""
    from src.config import FEATURES_PLAYERS_CSV, SPLITS_DIR
    from src.preprocessing import load_splits

    feats = pd.read_csv(FEATURES_PLAYERS_CSV, dtype={"player_id": str})
    train, test, _ = load_splits(feats, SPLITS_DIR)
    return train, test


# Cột phục vụ chẩn đoán Top-10 (hồ sơ từ raw + đặc trưng then chốt)
_PROFILE_RAW = ["name", "club_name", "position"]
_PROFILE_FEATS = ["league_code", "position_group", "age_exact", "contract_years_left", "tenure_years",
                  "in_squad_2627", "appearances_2627", "minutes_played_2627", "minutes_played_2526",
                  "missing_2526", "is_on_loan"]


def predict_frame(model: Any, df: pd.DataFrame) -> pd.DataFrame:
    """Dự đoán (Euro) và sai số từng cầu thủ: player_id, y_true, y_pred, abs_err, pct_err."""
    from src.features import TARGET_COL

    y = df[TARGET_COL].to_numpy(dtype=float)
    y_pred = np.asarray(model.predict(df), dtype=float)
    return pd.DataFrame({"player_id": df["player_id"].astype(str).to_numpy(), "y_true": y, "y_pred": y_pred,
                         "abs_err": np.abs(y - y_pred), "pct_err": np.abs(y - y_pred) / y})


def top_errors(pred: pd.DataFrame, k: int = 10, by: str = "abs") -> pd.DataFrame:
    """k dự đoán sai nhất theo sai số tuyệt đối (by="abs") hoặc phần trăm (by="pct")."""
    if by not in ("abs", "pct"):
        raise ValueError(f"by phải là 'abs' hoặc 'pct', nhận {by!r}.")
    return pred.sort_values(f"{by}_err", ascending=False).head(k).reset_index(drop=True)


def evaluate_on_test(model_path: Path, out_dir: Optional[Path] = None, force: bool = False) -> Dict[str, float]:
    """Đánh giá tập test MỘT LẦN: ghi test_metrics.json, test_predictions.csv, top10_errors.csv vào out_dir.

    Nếu test_metrics.json đã tồn tại thì từ chối (trừ khi force=True) để tập test không bị dùng lặp lại.
    """
    from src.config import RAW_PLAYERS_CSV, REPORT_DIR, TEST_METRICS_JSON, TEST_PREDICTIONS_CSV, TOP_ERRORS_CSV

    out_dir = Path(out_dir or REPORT_DIR)
    metrics_path = out_dir / TEST_METRICS_JSON.name
    if metrics_path.exists() and not force:
        raise RuntimeError(f"Tập test đã đánh giá ({metrics_path}). Chỉ dùng --force nếu thật sự cần chạy lại.")
    model_path = Path(model_path)
    _, test = _load_features()
    pred = predict_frame(joblib.load(model_path), test)
    metrics = compute_regression_metrics(pred["y_true"], pred["y_pred"])

    raw = pd.read_csv(RAW_PLAYERS_CSV, dtype={"player_id": str}, usecols=["player_id"] + _PROFILE_RAW)
    pred = (pred.merge(raw, on="player_id", how="left")
            .merge(test[["player_id"] + _PROFILE_FEATS], on="player_id", how="left"))
    top = pd.concat([top_errors(pred, 10, by).assign(rank_by=by, rank=range(1, 11)) for by in ("abs", "pct")])

    out_dir.mkdir(parents=True, exist_ok=True)
    pred.to_csv(out_dir / TEST_PREDICTIONS_CSV.name, index=False, float_format="%.6g")
    top.to_csv(out_dir / TOP_ERRORS_CSV.name, index=False, float_format="%.6g")
    metrics_path.write_text(json.dumps({"model": model_path.name, "n_test": len(pred), **metrics,
                                        "evaluated_at": datetime.now().isoformat(timespec="seconds")},
                                       indent=2, ensure_ascii=False), encoding="utf-8")
    return metrics


def _plot_pred_vs_true(pred: pd.DataFrame, path: Path, model_label: str = "xgb-log") -> None:
    """Hình 13: giá trị thật vs dự đoán trên tập test (log-log, đường y = x), theo nhóm vị trí."""
    colors = dict(zip(["GK", "DEF", "MID", "FWD"], ["#257de0", "#f47230", "#00b894", "#f2a600"]))
    markers = dict(zip(colors, ["s", "o", "^", "D"]))
    fig, ax = plt.subplots(figsize=(6.5, 6))
    for pos, col in colors.items():
        d = pred[pred["position_group"] == pos]
        ax.scatter(d["y_true"] / 1e6, d["y_pred"] / 1e6, s=16, alpha=0.6, color=col, marker=markers[pos],
                   label=pos, edgecolors="white", linewidths=0.3)
    lim = [0.02, 300]
    ax.plot(lim, lim, color="#191919", lw=1, label="y = ŷ")
    ax.set(xscale="log", yscale="log", xlim=lim, ylim=lim, xlabel="Giá trị thật (triệu €)",
           ylabel="Dự đoán (triệu €)")
    ax.set_title(f"Tập test: thật vs dự đoán ({model_label})", loc="left")
    ax.legend(frameon=False, title="Vị trí")
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(color="#e7e7e7")
    ax.set_axisbelow(True)
    fig.tight_layout()
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    """CLI: --shap (giải thích mô hình trên train) hoặc --model (đánh giá test một lần)."""
    from src.config import FIGURES_DIR, FINAL_MODEL_PATH, REPORT_DIR, SHAP_IMPORTANCE_CSV, TEST_PREDICTIONS_CSV

    parser = argparse.ArgumentParser(description="Đánh giá & giải thích mô hình cuối (IT3190).")
    parser.add_argument("--model", type=Path, default=FINAL_MODEL_PATH, help="Đường dẫn mô hình .joblib.")
    parser.add_argument("--shap", action="store_true", help="Vẽ SHAP trên tập train (không đụng tập test).")
    parser.add_argument("--force", action="store_true", help="Cho phép đánh giá lại tập test (tránh dùng).")
    parser.add_argument("--out-dir", type=Path, default=REPORT_DIR,
                        help="Thư mục kết quả (mặc định report/). Mô hình phụ (vd. rf) dùng thư mục riêng, "
                             "vd. report/rf, để không ghi đè kết quả mô hình cuối.")
    args = parser.parse_args()
    if not args.model.exists():
        parser.error(f"Không thấy {args.model}. Chạy: python -m src.train --fit-final xgb --target log")
    model = joblib.load(args.model)
    out_dir = Path(args.out_dir)
    fig_dir = FIGURES_DIR if out_dir.resolve() == REPORT_DIR.resolve() else out_dir
    label = args.model.stem.replace("_", "-")
    if args.shap:
        train, _ = _load_features()
        table = plot_shap(model, train, fig_dir)
        table.to_csv(out_dir / SHAP_IMPORTANCE_CSV.name, index=False, float_format="%.6g")
        print(table.head(15).to_string(index=False))
        print(f"[evaluate] Đã ghi 11_shap_summary.png, 12_shap_importance.png vào {fig_dir} "
              f"và {SHAP_IMPORTANCE_CSV.name} vào {out_dir}")
        return

    try:
        metrics = evaluate_on_test(args.model, out_dir, force=args.force)
    except RuntimeError as err:
        parser.error(str(err))
    print("[evaluate] Tập test: " + " | ".join(
        f"{k}={v / 1e6:.2f}M€" if k in ("MAE", "RMSE") else f"{k}={v:.3f}" for k, v in metrics.items()))
    pred = pd.read_csv(out_dir / TEST_PREDICTIONS_CSV.name, dtype={"player_id": str})
    _plot_pred_vs_true(pred, fig_dir / "13_test_pred_vs_true.png", label)
    for col in ("league_code", "position_group"):
        g = pred.groupby(col).agg(n=("abs_err", "size"), MAE_M=("abs_err", lambda v: v.mean() / 1e6),
                                   median_pct_err=("pct_err", "median"))
        print(g.round(3).to_string())


if __name__ == "__main__":
    main()
