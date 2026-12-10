"""Giao diện dòng lệnh (CLI) thử nghiệm dự đoán giá trị cầu thủ (Tiêu chí hệ thống thử nghiệm Slide 9)."""

import argparse


def build_arg_parser() -> argparse.ArgumentParser:
    """Tạo bộ phân tích tham số dòng lệnh cho demo dự đoán."""
    parser = argparse.ArgumentParser(
        description="CLI thử nghiệm định giá cầu thủ bóng đá (IT3190)."
    )
    parser.add_argument(
        "--input-csv",
        type=str,
        default=None,
        help="Đường dẫn tệp CSV chứa thông tin cầu thủ cần dự đoán.",
    )
    return parser


def main() -> None:
    """Điểm vào chính của CLI thử nghiệm dự đoán."""
    _ = build_arg_parser().parse_args()
    # TODO (Core): Nạp mô hình đã huấn luyện và xuất giá trị dự đoán bằng Euro (Sprint 4 - Track 3).
    raise NotImplementedError("Khung CLI dành cho Sprint 4 (Track 3).")


if __name__ == "__main__":
    main()
