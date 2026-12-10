# Phân tích Khám phá & Nhận định Dữ liệu (EDA & Data Insights)

> **Trạng thái:** Khung phân tích cho Ngày 2 (Thứ Bảy 12/12/2026). Sẽ điền đầy đủ số liệu thống kê, bảng kiểm định và đường dẫn biểu đồ sau khi chạy `notebooks/01_eda_and_data_audit.ipynb`.

---

## 1. Tổng quan Kiểm toán Chất lượng Dữ liệu
- Tổng số bản ghi thô trong `raw_players.csv`: *TBD Ngày 2*
- Số bản ghi bị loại do thiếu `market_value_eur`: *TBD Ngày 2*
- Số bản ghi sạch đưa vào `features_players.csv`: *TBD Ngày 2*
- Tỷ lệ cầu thủ `0` phút thi đấu (mùa 2025/26, mùa 2026/27, cả hai mùa): *TBD Ngày 2*
- Phân bố theo 7 giải đấu và 4 nhóm vị trí (`GK`, `DEF`, `MID`, `FWD`): *TBD Ngày 2*

---

## 2. Phân phối Biến Mục tiêu (`market_value_eur`) & Lý giải Biến đổi `log1p`
- Thống kê mô tả (Min, Q1, Median, Mean, Q3, Max, Skewness): *TBD Ngày 2*
- So sánh phân phối trước và sau `np.log1p(market_value_eur)` *(hình `report/figures/...`)*: *TBD Ngày 2*
- Hệ quả mô hình hóa: *TBD Ngày 2*

---

## 3. Phân tích Khuyết thiếu & Thiên lệch Chuyển nhượng
- Bản đồ khuyết thiếu theo từng cột (đặc biệt là `height_cm`, `contract_expiry_year`, chỉ số mùa `2025/26` cho tân binh/cầu thủ trẻ): *TBD Ngày 2*
- Kiểm tra giả thuyết cầu thủ không có dữ liệu `2025/26` có lệch về độ tuổi/giá trị không: *TBD Ngày 2*

---

## 4. Quan hệ Phi tuyến & Tương tác Miền Bóng đá
- **Tuổi (`age`) vs. Giá trị:** Đường cong tăng-đỉnh-giảm (kỳ vọng đỉnh ở ~24–27 tuổi) → cơ sở cho `age_sq` và mô hình phi tuyến: *TBD Ngày 2*
- **Thời hạn hợp đồng (`contract_years_left`) vs. Giá trị:** Hiệu ứng sụt giá khi hợp đồng còn <= 1 năm: *TBD Ngày 2*
- **Giải đấu & Sức mạnh CLB (`league_code`, `club_league_rank`, `club_points_per_match`):** Khoảng cách giá trị giữa Top 5 và Eredivisie/Liga Portugal, giữa CLB top đầu và nhóm trụ hạng: *TBD Ngày 2*
- **Hiệu suất thi đấu (`minutes_played`, `goals_per_90`, `assists_per_90`) theo nhóm vị trí:** Sự khác biệt rõ rệt giữa `FWD/MID` so với `DEF` và `GK`: *TBD Ngày 2*

---

## 5. Điểm mù Dữ liệu & Dự báo Sai số cho Giai đoạn Mô hình hóa
- Những yếu tố thực tế định giá cầu thủ nhưng không có/thiếu trong dữ liệu (tiền sử chấn thương dài hạn, độ nổi tiếng truyền thông, kỳ vọng bàn thắng `xG`, v.v.): *TBD Ngày 2*
- Giả thuyết ưu tiên cho các thành viên ở Sprint 3–4: *TBD Ngày 2*
