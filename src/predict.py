"""Giao diện dòng lệnh (CLI) thử nghiệm dự đoán giá trị cầu thủ (Tiêu chí hệ thống thử nghiệm Slide 9).

Ví dụ:
    python -m src.predict --player-id 418560 28003
    python -m src.predict --input-csv cau_thu_moi.csv --output-csv du_doan.csv
"""

import argparse
from pathlib import Path
from typing import Any, List, Optional

import joblib
import numpy as np
import pandas as pd

from src.config import FEATURES_PLAYERS_CSV, FINAL_MODEL_PATH, RAW_PLAYERS_CSV, SPLITS_DIR
from src.features import CATEGORICAL_FEATURES, FLAG_FEATURES, NUMERIC_FEATURES, TARGET_COL

REQUIRED_COLUMNS: List[str] = ["player_id"] + NUMERIC_FEATURES + FLAG_FEATURES + CATEGORICAL_FEATURES


def build_arg_parser() -> argparse.ArgumentParser:
    """Tạo bộ phân tích tham số dòng lệnh cho demo dự đoán."""
    parser = argparse.ArgumentParser(
        description="CLI thử nghiệm định giá cầu thủ bóng đá (IT3190)."
    )
    src = parser.add_mutually_exclusive_group(required=True)
    src.add_argument(
        "--input-csv",
        type=str,
        default=None,
        help="Tệp CSV cùng định dạng features_players.csv (cột đặc trưng của src.features).",
    )
    src.add_argument(
        "--player-id", nargs="+", default=None,
        help="Một hoặc nhiều player_id có trong features_players.csv.",
    )
    parser.add_argument("--model", type=Path, default=FINAL_MODEL_PATH, help="Mô hình .joblib đã fit.")
    parser.add_argument("--output-csv", type=Path, default=None, help="Ghi kết quả ra CSV (tùy chọn).")
    return parser


def predict_players(model: Any, df: pd.DataFrame) -> pd.DataFrame:
    """Dự đoán giá trị (Euro) cho từng dòng; báo lỗi nếu thiếu cột đặc trưng."""
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"Thiếu cột đặc trưng: {missing}")
    out = pd.DataFrame({"player_id": df["player_id"].astype(str).to_numpy(),
                        "predicted_value_eur": np.asarray(model.predict(df), dtype=float)})
    if TARGET_COL in df.columns:
        out[TARGET_COL] = df[TARGET_COL].to_numpy()
    return out


def main(argv: Optional[List[str]] = None) -> None:
    """Điểm vào chính của CLI thử nghiệm dự đoán."""
    parser = build_arg_parser()
    args = parser.parse_args(argv)
    if not args.model.exists():
        parser.error(f"Không thấy mô hình {args.model}. Chạy: python -m src.train --fit-final xgb --target log")
    model = joblib.load(args.model)

    if args.player_id:
        feats = pd.read_csv(FEATURES_PLAYERS_CSV, dtype={"player_id": str}).set_index("player_id")
        unknown = [i for i in args.player_id if i not in feats.index]
        if unknown:
            parser.error(f"player_id không có trong {FEATURES_PLAYERS_CSV.name}: {unknown}")
        df = feats.loc[args.player_id].reset_index()
    else:
        path = Path(args.input_csv)
        if not path.exists():
            parser.error(f"Không thấy tệp {path}")
        df = pd.read_csv(path, dtype={"player_id": str})

    try:
        result = predict_players(model, df)
    except ValueError as err:
        parser.error(str(err))

    # Cầu thủ thuộc tập train là dự đoán in-sample: ghi rõ để không hiểu nhầm là độ chính xác thật
    split_of = {pid: name for name in ("train", "test")
                for pid in pd.read_csv(SPLITS_DIR / f"{name}_idx.csv", dtype=str)["player_id"]}
    result["split"] = result["player_id"].map(split_of).fillna("new")

    show = result.assign(predicted_M=result["predicted_value_eur"] / 1e6)
    if TARGET_COL in show:
        show["actual_M"] = show[TARGET_COL] / 1e6
    if "name" in df.columns:
        show.insert(1, "name", df["name"].to_numpy())
    elif RAW_PLAYERS_CSV.exists():  # tra tên từ raw (chỉ đọc) cho dễ đọc khi demo
        names = pd.read_csv(RAW_PLAYERS_CSV, dtype={"player_id": str}, usecols=["player_id", "name", "club_name"])
        show = show.merge(names, on="player_id", how="left")
    cols = [c for c in ["player_id", "name", "club_name", "predicted_M", "actual_M", "split"] if c in show]
    print(show[cols].to_string(index=False, float_format=lambda v: f"{v:,.2f}"))
    print("(Đơn vị: triệu €. split=train là dự đoán in-sample, không phản ánh độ chính xác.)")
    if args.output_csv:
        result.to_csv(args.output_csv, index=False)
        print(f"Đã ghi {args.output_csv}")


if __name__ == "__main__":
    main()
