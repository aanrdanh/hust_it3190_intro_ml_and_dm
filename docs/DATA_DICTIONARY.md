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

Sinh bởi `python -m src.features` (`PlayerFeatureEngineer`): **2606 dòng × 43 cột** (đã loại 19 dòng thiếu nhãn). Mốc thời gian là `scraped_at` (12/12/2026). Danh sách cột được khai báo ở `src/features.py` (`NUMERIC_FEATURES`, `FLAG_FEATURES`, `CATEGORICAL_FEATURES`) — mọi Track import từ đó.

| Cột | Loại | Công thức / Ý nghĩa | Còn NaN? |
|---|---|---|---|
| `player_id` | khóa | Chỉ để tra cứu & nạp splits, **không đưa vào mô hình** | — |
| `market_value_eur` | nhãn | Giá trị thị trường (€) | — |
| `age_exact` | số | (scraped_at − date_of_birth) / 365,25 | — |
| `age_sq` | số | (age_exact − 25)² — đường cong tăng-đỉnh-giảm cho mô hình tuyến tính | — |
| `height_cm` | số | Chiều cao gốc | 7 dòng → Pipeline điền trung vị |
| `contract_years_left` | số | (contract_expiry_date − scraped_at) / 365,25 | 132 dòng → Pipeline điền trung vị |
| `tenure_years` | số | (scraped_at − joined_date) / 365,25 | 17 dòng → Pipeline điền trung vị |
| `rank_pct` | số | (hạng − 1) / (số đội − 1), số đội lấy từ `LEAGUE_N_CLUBS` | — |
| `club_ppm` | số | club_points / club_matches_played | — |
| `minutes_per_club_match_2627` | số | phút 26/27 / số trận VĐQG CLB đã đá (phút tính mọi giải đấu nên có thể > 90) | — |
| `in_squad_*`, `appearances_*`, `minutes_played_*`, `goals_*`, `assists_*` | số | Chỉ số gốc mỗi mùa (`_2627`, `_2526`); mùa 25/26 thiếu → 0 | — |
| `ppg_*` | số | Điểm/trận của đội khi cầu thủ ra sân; 0 nếu không ra sân | — |
| `goals_p90_*`, `assists_p90_*`, `ga_p90_*`, `cards_p90_*` | số | số đếm × 90 / max(phút, 90) — mẫu số tối thiểu 90 phút để tránh nhiễu khi đá rất ít | — |
| `start_rate_*` | số | (appearances − subs_on) / appearances; 0 nếu không ra sân | — |
| `is_on_loan` | cờ | 1 nếu đang được cho mượn | — |
| `has_second_nat` | cờ | 1 nếu có quốc tịch phụ | — |
| `contract_missing` | cờ | 1 nếu thiếu ngày hết hạn hợp đồng (chủ yếu CLB không công bố) | — |
| `missing_2526` | cờ | 1 nếu không có số liệu 2025/26 (tân binh / đôn từ đội trẻ) | — |
| `has_played_2526`, `has_played_2627` | cờ | 1 nếu số phút mùa đó > 0 | — |
| `league_code` | phân loại | GB1/ES1/L1/IT1/FR1 | — |
| `position_group` | phân loại | GK / DEF / MID / FWD (ánh xạ `POSITION_GROUPS`) | — |
| `position` | phân loại | Vị trí chi tiết (13 giá trị) | — |
| `foot` | phân loại | right / left / both | 14 dòng → Pipeline điền mode |
| `nationality` | phân loại | 107 giá trị; Pipeline gộp hạng mục < 20 lần thành "infrequent" | — |

**Đã bỏ khỏi bảng đặc trưng:** `player_url`, `scraped_at`, `market_value_raw` (cột cấm); `name`, `club_id`, `club_name`, `league_name` (định danh / trùng / dễ học thuộc CLB); các cột ngày gốc; `second_nationality` (→ `has_second_nat`); `is_top5_league` (luôn bằng 1 với 5 giải).

**Tập chia (`python -m src.preprocessing`):** `splits/train_idx.csv` (2084), `splits/test_idx.csv` (522), `splits/cv_folds.csv` (`player_id, fold` 0–4) — lưu theo `player_id`, phân tầng 10 nhóm phân vị `log1p(y)`, seed 42. Nạp bằng `src.preprocessing.load_splits(df, SPLITS_DIR)`.
