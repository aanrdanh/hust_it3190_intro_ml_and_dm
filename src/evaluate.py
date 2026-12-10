"""Mô-đun tính MAE, RMSE, MAPE, R^2 theo Euro thực, vẽ SHAP và xuất Top-10 sai số (Sprint 3–4)."""

from typing import Dict

import numpy as np


def compute_regression_metrics(
    y_true_eur: np.ndarray, y_pred_eur: np.ndarray
) -> Dict[str, float]:
    """Tính MAE, RMSE, MAPE và R^2 sau khi quy đổi dự đoán về đơn vị Euro thực."""
    # TODO (Core): Hoàn thiện trong Sprint 3–4 (Track 2 & Track 3).
    raise NotImplementedError("Khung mô-đun dành cho Sprint 3–4 (Track 2 & 3).")
