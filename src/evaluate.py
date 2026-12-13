"""Mô-đun tính MAE, RMSE, MAPE, R^2 theo Euro thực, vẽ SHAP và xuất Top-10 sai số (Sprint 3–4)."""

from typing import Dict

import numpy as np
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
