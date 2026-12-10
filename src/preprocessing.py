"""Mô-đun chia tập dữ liệu cố định và đóng gói sklearn.Pipeline chống rò rỉ."""

from pathlib import Path
from typing import List, Tuple

import pandas as pd
from sklearn.compose import ColumnTransformer


class DatasetSplitter:
    """Chia tập train/test (80/20 phân tầng theo phân vị giá trị) và 5-fold CV cố định."""

    def __init__(self, test_size: float = 0.2, n_splits: int = 5, random_state: int = 42) -> None:
        """Khởi tạo tham số chia tập tái lập được."""
        self.test_size = test_size
        self.n_splits = n_splits
        self.random_state = random_state

    def split_and_save(
        self, df: pd.DataFrame, target_col: str, splits_dir: Path
    ) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """Tạo và lưu train_idx.csv, test_idx.csv, cv_folds.csv trước mọi phép fit tiền xử lý."""
        # TODO (Core): Phân tầng bằng pd.qcut trên target_col và lưu chỉ số cố định ra CSV.
        raise NotImplementedError("Cần hoàn thiện ở Ngày 2 (Core logic).")


class ValuationPreprocessor:
    """Xây dựng ColumnTransformer / sklearn.Pipeline riêng cho bước fit trên từng fold train."""

    def __init__(self, numeric_features: List[str], categorical_features: List[str]) -> None:
        """Lưu danh sách đặc trưng số và đặc trưng phân loại."""
        self.numeric_features = numeric_features
        self.categorical_features = categorical_features

    def build_pipeline(self, scale_numeric: bool = True) -> ColumnTransformer:
        """Tạo bộ tiền xử lý (Imputer + Scaler cho tuyến tính/KNN/SVR/MLP + OneHotEncoder)."""
        # TODO (Core): Lắp ghép Pipeline cho cột số và cột phân loại, đảm bảo không rò rỉ.
        raise NotImplementedError("Cần hoàn thiện ở Ngày 2 (Core logic).")


if __name__ == "__main__":
    from src.config import FEATURES_PLAYERS_CSV, RANDOM_SEED, SPLITS_DIR

    df = pd.read_csv(FEATURES_PLAYERS_CSV, dtype={"player_id": str})
    splitter = DatasetSplitter(random_state=RANDOM_SEED)
    splitter.split_and_save(df, target_col="market_value_eur", splits_dir=SPLITS_DIR)
