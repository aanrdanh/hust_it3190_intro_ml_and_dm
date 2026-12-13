"""Mô-đun tính MAE, RMSE, MAPE, R^2 theo Euro thực, vẽ SHAP và xuất Top-10 sai số (Sprint 3–4)."""

import argparse
from pathlib import Path
from typing import Any, Dict, List, Tuple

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


def main() -> None:
    """CLI: --shap (giải thích mô hình trên train) hoặc --model (đánh giá test một lần)."""
    from src.config import FIGURES_DIR, FINAL_MODEL_PATH, SHAP_IMPORTANCE_CSV

    parser = argparse.ArgumentParser(description="Đánh giá & giải thích mô hình cuối (IT3190).")
    parser.add_argument("--model", type=Path, default=FINAL_MODEL_PATH, help="Đường dẫn mô hình .joblib.")
    parser.add_argument("--shap", action="store_true", help="Vẽ SHAP trên tập train (không đụng tập test).")
    args = parser.parse_args()
    if not args.model.exists():
        parser.error(f"Không thấy {args.model}. Chạy: python -m src.train --fit-final xgb --target log")
    model = joblib.load(args.model)
    if args.shap:
        train, _ = _load_features()
        table = plot_shap(model, train, FIGURES_DIR)
        table.to_csv(SHAP_IMPORTANCE_CSV, index=False, float_format="%.6g")
        print(table.head(15).to_string(index=False))
        print(f"[evaluate] Đã ghi 11_shap_summary.png, 12_shap_importance.png và {SHAP_IMPORTANCE_CSV.name}")


if __name__ == "__main__":
    main()
