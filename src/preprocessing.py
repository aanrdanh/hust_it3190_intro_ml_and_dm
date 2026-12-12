"""Mô-đun chia tập dữ liệu cố định và đóng gói sklearn.Pipeline chống rò rỉ.

Tập chia được lưu theo player_id (không theo số thứ tự dòng) để mọi Track nạp lại giống hệt nhau
qua load_splits(); ValuationPreprocessor chỉ được fit trên train / fold train.
"""

from pathlib import Path
from typing import List, Optional, Tuple

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.model_selection import StratifiedKFold, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

N_VALUE_BINS = 10  # số nhóm phân vị của log1p(y) dùng để phân tầng
MIN_CATEGORY_FREQ = 20  # hạng mục xuất hiện < 20 lần trong train bị gộp thành "infrequent"


def value_bins(y: pd.Series) -> np.ndarray:
    """Chia y thành N_VALUE_BINS nhóm phân vị (theo log1p) để phân tầng."""
    return pd.qcut(np.log1p(y), N_VALUE_BINS, labels=False, duplicates="drop").to_numpy()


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
        ids = df["player_id"].astype(str)
        train_ids, test_ids = train_test_split(
            ids, test_size=self.test_size, stratify=value_bins(df[target_col]),
            random_state=self.random_state,
        )
        train_df = df[ids.isin(train_ids)].reset_index(drop=True)
        test_df = df[ids.isin(test_ids)].reset_index(drop=True)

        folds = np.empty(len(train_df), dtype=int)
        skf = StratifiedKFold(self.n_splits, shuffle=True, random_state=self.random_state)
        for k, (_, val_pos) in enumerate(skf.split(train_df, value_bins(train_df[target_col]))):
            folds[val_pos] = k

        splits_dir = Path(splits_dir)
        splits_dir.mkdir(parents=True, exist_ok=True)
        train_df[["player_id"]].to_csv(splits_dir / "train_idx.csv", index=False)
        test_df[["player_id"]].to_csv(splits_dir / "test_idx.csv", index=False)
        pd.DataFrame({"player_id": train_df["player_id"].astype(str), "fold": folds}).to_csv(
            splits_dir / "cv_folds.csv", index=False
        )
        print(f"[DatasetSplitter] train={len(train_df)} | test={len(test_df)} | "
              f"{self.n_splits}-fold CV -> {splits_dir}")
        return train_df, test_df


def load_splits(
    df: pd.DataFrame, splits_dir: Path
) -> Tuple[pd.DataFrame, pd.DataFrame, List[Tuple[np.ndarray, np.ndarray]]]:
    """Nạp tập chia cố định: trả (train_df, test_df, cv) với cv là danh sách (vị trí train, vị trí val) trên train_df."""
    splits_dir = Path(splits_dir)
    read = lambda name: pd.read_csv(splits_dir / name, dtype={"player_id": str})  # noqa: E731
    by_id = df.assign(player_id=df["player_id"].astype(str)).set_index("player_id")
    train_ids, test_ids, folds = read("train_idx.csv"), read("test_idx.csv"), read("cv_folds.csv")
    train_df = by_id.loc[train_ids["player_id"]].reset_index()
    test_df = by_id.loc[test_ids["player_id"]].reset_index()
    fold_of = folds.set_index("player_id")["fold"].loc[train_df["player_id"]].to_numpy()
    cv = [(np.where(fold_of != k)[0], np.where(fold_of == k)[0]) for k in sorted(set(fold_of))]
    return train_df, test_df, cv


class ValuationPreprocessor:
    """Xây dựng ColumnTransformer / sklearn.Pipeline riêng cho bước fit trên từng fold train."""

    def __init__(
        self,
        numeric_features: List[str],
        categorical_features: List[str],
        flag_features: Optional[List[str]] = None,
    ) -> None:
        """Lưu danh sách đặc trưng số, đặc trưng phân loại và cờ nhị phân (giữ nguyên)."""
        self.numeric_features = numeric_features
        self.categorical_features = categorical_features
        self.flag_features = flag_features or []

    def build_pipeline(self, scale_numeric: bool = True) -> ColumnTransformer:
        """Tạo bộ tiền xử lý (Imputer + Scaler cho tuyến tính/KNN/SVR/MLP + OneHotEncoder).

        scale_numeric=False dùng cho mô hình cây (RF/XGBoost/LightGBM) vốn không cần chuẩn hóa.
        """
        num_steps = [SimpleImputer(strategy="median")]
        if scale_numeric:
            num_steps.append(StandardScaler())
        transformers = [
            ("num", make_pipeline(*num_steps), self.numeric_features),
            ("cat", make_pipeline(
                SimpleImputer(strategy="most_frequent"),
                OneHotEncoder(handle_unknown="infrequent_if_exist", min_frequency=MIN_CATEGORY_FREQ,
                              sparse_output=False),
            ), self.categorical_features),
        ]
        if self.flag_features:
            transformers.append(("flag", "passthrough", self.flag_features))
        return ColumnTransformer(transformers, remainder="drop")


if __name__ == "__main__":
    from src.config import FEATURES_PLAYERS_CSV, RANDOM_SEED, SPLITS_DIR

    df = pd.read_csv(FEATURES_PLAYERS_CSV, dtype={"player_id": str})
    splitter = DatasetSplitter(random_state=RANDOM_SEED)
    splitter.split_and_save(df, target_col="market_value_eur", splits_dir=SPLITS_DIR)
