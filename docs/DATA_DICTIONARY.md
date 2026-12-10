# Từ điển Dữ liệu (Data Dictionary)

> **Trạng thái:** Khung chuẩn Sprint 0 — Sẽ cập nhật đầy đủ tỷ lệ khuyết thiếu, min/median/max và phân phối thực tế sau khi hoàn thành Ngày 1 và kiểm toán dữ liệu Ngày 2.

## 1. Dữ liệu Thô (`data/raw/raw_players.csv`)

| Tên cột | Kiểu dữ liệu | Đơn vị / Định dạng | Mô tả | Tỷ lệ thiếu (%) | Ghi chú kiểm toán |
|---|---|---|---|---|---|
| `player_id` | string | ID duy nhất | Mã cầu thủ trên Transfermarkt | *TBD Ngày 2* | Khóa chính |
| `player_url` | string | URL | Liên kết hồ sơ gốc | *TBD Ngày 2* | Dùng cho QA 30 cầu thủ |
| `scraped_at` | string | ISO-8601 | Thời điểm thu thập | *TBD Ngày 2* | Mốc tính tuổi/hợp đồng |
| `name` | string | Văn bản | Tên cầu thủ | *TBD Ngày 2* | — |
| `position` | string | Phân loại | Vị trí chi tiết trên sân | *TBD Ngày 2* | — |
| `date_of_birth` | string | YYYY-MM-DD | Ngày sinh | *TBD Ngày 2* | — |
| `age` | float | Năm | Tuổi tại thời điểm thu thập | *TBD Ngày 2* | Miền hợp lệ `[15, 45]` |
| `nationality` | string | Văn bản | Quốc tịch chính | *TBD Ngày 2* | — |
| `height_cm` | float | cm | Chiều cao | *TBD Ngày 2* | Miền hợp lệ `[150, 220]` |
| `foot` | string | Phân loại | Chân thuận (`right`/`left`/`both`) | *TBD Ngày 2* | — |
| `club_id` | string | ID | Mã CLB hiện tại | *TBD Ngày 2* | — |
| `club_name` | string | Văn bản | Tên CLB hiện tại | *TBD Ngày 2* | — |
| `league_code` | string | Mã 3 ký tự | Mã giải (`GB1`, `ES1`,...) | *TBD Ngày 2* | Đủ 7 giải |
| `league_name` | string | Văn bản | Tên giải đấu | *TBD Ngày 2* | — |
| `club_league_rank` | int | Thứ hạng | Vị trí CLB trên BXH giải | *TBD Ngày 2* | — |
| `club_points` | int | Điểm | Điểm tích lũy của CLB | *TBD Ngày 2* | — |
| `club_matches_played` | int | Trận | Số trận CLB đã đấu | *TBD Ngày 2* | — |
| `joined_date` | string | YYYY-MM-DD | Ngày gia nhập CLB | *TBD Ngày 2* | — |
| `contract_expiry_date` | string | YYYY-MM-DD | Ngày hết hạn hợp đồng | *TBD Ngày 2* | — |
| `contract_expiry_year` | float | Năm | Năm hết hạn hợp đồng | *TBD Ngày 2* | — |
| `is_on_loan` | bool | True/False | Cờ đang thi đấu cho mượn | *TBD Ngày 2* | — |
| `market_value_raw` | string | Chuỗi gốc | Giá trị hiển thị gốc | *TBD Ngày 2* | — |
| `market_value_eur` | float | Euro (€) | **Biến mục tiêu** | *TBD Ngày 2* | Bắt buộc `> 0` ở bản sạch |
| `international_caps` | float | Lần | Số lần khoác áo ĐTQG *(nếu có)* | *TBD Ngày 2* | Phụ thuộc Phương án A |
| `international_goals` | float | Bàn | Bàn thắng cho ĐTQG *(nếu có)* | *TBD Ngày 2* | Phụ thuộc Phương án A |
| `appearances_2627` | float | Trận | Số lần ra sân mùa 2026/27 | *TBD Ngày 2* | — |
| `goals_2627` | float | Bàn | Số bàn thắng mùa 2026/27 | *TBD Ngày 2* | — |
| `assists_2627` | float | Kiến tạo | Số kiến tạo mùa 2026/27 | *TBD Ngày 2* | — |
| `yellow_cards_2627` | float | Thẻ | Thẻ vàng mùa 2026/27 | *TBD Ngày 2* | — |
| `second_yellow_cards_2627` | float | Thẻ | Thẻ vàng thứ 2 mùa 2026/27 | *TBD Ngày 2* | — |
| `red_cards_2627` | float | Thẻ | Thẻ đỏ mùa 2026/27 | *TBD Ngày 2* | — |
| `minutes_played_2627` | float | Phút | Số phút thi đấu mùa 2026/27 | *TBD Ngày 2* | `>= 0` |
| `gk_goals_conceded_2627` | float | Bàn | Bàn thua (GK) mùa 2026/27 | *TBD Ngày 2* | Chỉ có ở thủ môn |
| `gk_clean_sheets_2627` | float | Trận | Giữ sạch lưới (GK) mùa 2026/27 | *TBD Ngày 2* | Chỉ có ở thủ môn |
| `*_2526` (9 cột) | float | Như trên | Chỉ số mùa hoàn chỉnh 2025/26 | *TBD Ngày 2* | Tương ứng 9 cột mùa 25/26 |

---

## 2. Dữ liệu Đặc trưng Đã xử lý (`data/processed/features_players.csv`)

> *Sẽ cập nhật danh sách đầy đủ các đặc trưng phái sinh (`age_sq`, `contract_years_left`, `goals_per_90_*`, `assists_per_90_*`, `has_played_*`, `position_group`, `is_top5_league`, `club_points_per_match`, v.v.) sau khi chốt thiết kế `src/features.py` vào Ngày 2.*
