"""Mô-đun làm sạch và tạo đặc trưng miền bóng đá (chống rò rỉ dữ liệu)."""

import pandas as pd


class PlayerFeatureEngineer:
    """Biến đổi dữ liệu thô thành bảng đặc trưng sạch sẵn sàng cho bước chia tập."""

    def clean_and_filter_target(self, df: pd.DataFrame) -> pd.DataFrame:
        """Loại bỏ dòng thiếu market_value_eur (giữ nguyên file raw) và chuẩn hóa kiểu dữ liệu."""
        # TODO (Core): Lọc market_value_eur hợp lệ (> 0) và ghi log số dòng bị loại.
        raise NotImplementedError("Cần hoàn thiện ở Ngày 2 (Core logic).")

    def add_temporal_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Tạo đặc trưng thời gian: tuổi chính xác, age_sq, contract_years_left, thâm niên CLB."""
        # TODO (Core): Tính toán mốc thời gian dựa trên scraped_at, không dùng thông tin tương lai.
        raise NotImplementedError("Cần hoàn thiện ở Ngày 2 (Core logic).")

    def add_performance_rates(self, df: pd.DataFrame) -> pd.DataFrame:
        """Tính chỉ số per-90 cho 2 mùa (giữ cầu thủ 0 phút với per_90=0 và cờ has_played_*)."""
        # TODO (Core): Tính goals_per_90, assists_per_90, goal_contrib_per_90, gk_clean_sheet_rate.
        raise NotImplementedError("Cần hoàn thiện ở Ngày 2 (Core logic).")

    def add_contextual_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Tạo position_group (GK/DEF/MID/FWD), is_top5_league, club_points_per_match."""
        # TODO (Core): Ánh xạ nhóm vị trí thống nhất và đặc trưng bối cảnh giải đấu/CLB.
        raise NotImplementedError("Cần hoàn thiện ở Ngày 2 (Core logic).")

    def verify_no_leakage(self, df: pd.DataFrame) -> None:
        """Xác minh không có cột rò rỉ (phí chuyển nhượng, giá trị đội hình, URL...) trong đầu ra."""
        # TODO (Core): Đối chiếu danh sách cột với FORBIDDEN_LEAKY_COLUMNS.
        raise NotImplementedError("Cần hoàn thiện ở Ngày 2 (Core logic).")

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        """Chạy toàn bộ chuỗi tạo đặc trưng và trả về DataFrame sạch."""
        # TODO (Core): Kết nối tuần tự các bước biến đổi và kiểm tra rò rỉ.
        raise NotImplementedError("Cần hoàn thiện ở Ngày 2 (Core logic).")


if __name__ == "__main__":
    from src.config import FEATURES_PLAYERS_CSV, RAW_PLAYERS_CSV

    raw_df = pd.read_csv(RAW_PLAYERS_CSV, dtype={"player_id": str})
    engineer = PlayerFeatureEngineer()
    features_df = engineer.transform(raw_df)
    features_df.to_csv(FEATURES_PLAYERS_CSV, index=False)
