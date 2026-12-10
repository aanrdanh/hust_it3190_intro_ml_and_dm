"""Mô-đun huấn luyện thang mô hình IT3190 + Boosting và nghiên cứu ablation log1p (Sprint 3)."""

from typing import Any, Dict


def run_cv_ladder(use_log_target: bool = False) -> Dict[str, Any]:
    """Chạy 5-fold CV cho Dummy, Ridge/Lasso, KNN, SVR, RF, MLP, XGBoost, LightGBM."""
    # TODO (Core): Hoàn thiện trong Sprint 3 (Track 1 & Track 2).
    raise NotImplementedError("Khung mô-đun dành cho Sprint 3 (Track 1 & 2).")


if __name__ == "__main__":
    run_cv_ladder()
