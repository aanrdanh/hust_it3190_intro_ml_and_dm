# Quy chuẩn Dữ liệu, Lược đồ & Chống Rò rỉ (Data Standards)

## 1. Nguyên tắc Bất biến của Dữ liệu Thô
- Tệp `data/raw/raw_players.csv` là **bằng chứng dữ liệu gốc** sau khi crawl xong và vượt qua `RawDataValidator`.
- **Tuyệt đối không chỉnh sửa thủ công** tệp này. Mọi lần xử lý, lọc thiếu nhãn, tạo đặc trưng đều thực hiện bằng mã nguồn từ `raw_players.csv` và ghi ra `data/processed/features_players.csv`.
- Tính toàn vẹn của dữ liệu thô được xác thực bằng mã băm SHA-256 lưu trong `data/raw/metadata.json`.

---

## 2. Lược đồ Dữ liệu Thô (`raw_players.csv`)

### A. Định danh & Nguồn gốc
- `player_id` (str/int): ID duy nhất của cầu thủ trên Transfermarkt (khóa chính, không được trùng).
- `player_url` (str): Đường dẫn trang hồ sơ Transfermarkt để phục vụ QA 30 cầu thủ.
- `scraped_at` (str, ISO-8601): Thời điểm thu thập dữ liệu.

### B. Hồ sơ Cá nhân & Hợp đồng
- `name` (str): Tên cầu thủ.
- `position` (str): Vị trí chi tiết trên Transfermarkt (ví dụ: `Centre-Forward`, `Goalkeeper`).
- `date_of_birth` (str, YYYY-MM-DD): Ngày sinh (dùng tính tuổi chính xác tại thời điểm crawl).
- `age` (float/int): Tuổi ghi nhận trên trang.
- `nationality` (str): Quốc tịch chính.
- `second_nationality` (str, tùy chọn): Quốc tịch phụ (nếu có; giữ ở tầng thô, không one-hot trực tiếp 100+ quốc tịch ở tầng đặc trưng).
- `height_cm` (float): Chiều cao (cm).
- `foot` (str): Chân thuận (`right`, `left`, `both`).
- `joined_date` (str, YYYY-MM-DD): Ngày gia nhập CLB hiện tại (tính thâm niên tại CLB).
- `contract_expiry_date` (str, YYYY-MM-DD): Ngày hết hạn hợp đồng.
- `contract_expiry_year` (float/int): Năm hết hạn hợp đồng.
- `is_on_loan` (bool): Cờ cầu thủ đang thi đấu dưới dạng cho mượn.
- ~~`international_caps` / `international_goals`~~ *(Đã loại bỏ dưới Kiến trúc 3 — điểm mù dữ liệu có ghi nhận cho phân tích sai số).*

### C. Bối cảnh CLB & Giải đấu (Không rò rỉ)
- `club_id` (str/int): ID câu lạc bộ hiện tại (`club_slug` dùng trung gian sinh URL ở bước kiểm kê).
- `club_name` (str): Tên câu lạc bộ hiện tại.
- `league_code` (str): Mã giải Top-5 (`GB1`, `ES1`, `L1`, `IT1`, `FR1`).
- `league_name` (str): Tên giải đấu.
- `club_league_rank` (int): Thứ hạng hiện tại của CLB trên BXH giải đấu.
- `club_points` (int): Điểm số hiện tại của CLB.
- `club_matches_played` (int): Số trận CLB đã đấu tại giải VĐQG.

### D. Biến Mục tiêu (Target)
- `market_value_raw` (str): Chuỗi gốc trên Transfermarkt (ví dụ: `€75.00m`, `€500k`).
- `market_value_eur` (float): Giá trị thị trường quy đổi sang Euro (biến mục tiêu hồi quy).

### E. Chỉ số Thi đấu 2 Mùa (`_2627` cho 2026/27 và `_2526` cho 2025/26)
Mỗi mùa có bộ **11 cột** sau trích xuất trực tiếp từ bảng `leistungsdaten` cấp CLB (tiền tố giống nhau, hậu tố `_2627` và `_2526`):
- `in_squad_<season>` (float): Số trận có tên trong danh sách đăng ký thi đấu.
- `appearances_<season>` (float): Số lần ra sân (`'-'` hoặc `'Not used during this season'` quy về `0.0`).
- `goals_<season>` (float): Số bàn thắng.
- `assists_<season>` (float): Số kiến tạo.
- `yellow_cards_<season>` (float): Số thẻ vàng.
- `second_yellow_cards_<season>` (float): Số thẻ vàng thứ hai.
- `red_cards_<season>` (float): Số thẻ đỏ trực tiếp.
- `subs_on_<season>` (float): Số lần vào sân từ ghế dự bị.
- `subs_off_<season>` (float): Số lần bị thay ra.
- `ppg_<season>` (float): Điểm trung bình đội giành được mỗi trận cầu thủ ra sân (`Points Per Game`; `NaN` nếu `appearances == 0`).
- `minutes_played_<season>` (float): Tổng số phút thi đấu (dấu `.` kiểu `"4.620'"` là dấu phân tách hàng nghìn → `4620.0`).

> *Lưu ý điểm mù Thủ môn:* Trang `leistungsdaten` cấp CLB của Transfermarkt không cung cấp `gk_goals_conceded_<season>` và `gk_clean_sheets_<season>`; hai chỉ số này được loại bỏ và ghi nhận là điểm mù dữ liệu cho phân tích sai số Giai đoạn 4.

---

## 3. Quy tắc Xử lý Trường hợp Đặc biệt (Đã chốt ở Sprint 0 & Sprint 1)
1. **Thiếu `market_value_eur`:** Giữ nguyên trong `raw_players.csv`; loại bỏ khi tạo `features_players.csv` (vì không có nhãn mục tiêu cho học có giám sát) và ghi lại số lượng bị loại trong báo cáo audit.
2. **Cầu thủ `0` phút thi đấu:** **Giữ lại** trong `features_players.csv`. Các chỉ số `/90` đặt bằng `0.0` (tránh chia cho 0 hoặc `NaN` giả) và bổ sung hai cờ nhị phân `has_played_2526`, `has_played_2627`.
3. **Thủ môn (GK):** **Giữ chung** trong cùng tập dữ liệu với `position_group = 'GK'` cùng các chỉ số thi đấu dùng chung cấp CLB (`in_squad`, `appearances`, `minutes_played`, `ppg`), đồng thời ghi nhận việc thiếu số bàn thua / trận giữ sạch lưới là điểm mù dữ liệu đã biết.
4. **Thiếu toàn bộ chỉ số mùa 2025/26 (~17%):** **Giữ lại** (không xóa dòng). Đây là tân binh từ ngoài 95 CLB hoặc cầu thủ đôn từ đội trẻ — thiếu có quy luật (MAR: AUC 0,84 khi đoán từ tuổi/thâm niên/cho mượn), xóa sẽ làm lệch mẫu về cầu thủ lớn tuổi. Điền `0` cho các chỉ số 25/26 và thêm cờ `missing_2526` (chiến lược S2, chọn qua so sánh 5-fold CV với 6 phương án khác).
5. **Thiếu ngày hết hạn hợp đồng (~5%, tập trung ở 4 CLB Bundesliga không công bố):** để `NaN` ở `contract_years_left` cho Pipeline điền trung vị (fit trên train) kèm cờ `contract_missing`.
6. **Chỉ số per-90 khi đá rất ít phút:** mẫu số tối thiểu 90 phút (`count × 90 / max(phút, 90)`).

---

## 4. Quy chuẩn Chống Rò rỉ Dữ liệu (Zero Data Leakage)
- **Các cột CẤM thu thập hoặc đưa vào đặc trưng (Leaky Features):**
  - Giá chuyển nhượng gần nhất (`last_transfer_fee`).
  - Tổng giá trị đội hình CLB (`club_squad_value`) vì chứa trực tiếp `market_value_eur` của chính cầu thủ đó và phản ánh cùng tín hiệu định giá mục tiêu; thay bằng `club_league_rank` và `club_points_per_match`.
  - Mọi cột dẫn xuất từ `market_value_eur` (như xếp hạng giá trị trong CLB, tỷ lệ giá trị trên tuổi).
- **Quy trình Split-Before-Fit:**
  1. `DatasetSplitter` chia cố định 80% `train` / 20% `test` (phân tầng theo các khoảng phân vị của `market_value_eur`) và lưu chỉ số 5-fold CV trên tập `train` vào `data/processed/splits/`.
  2. Mọi bước `SimpleImputer`, `StandardScaler`, `OneHotEncoder` / `OrdinalEncoder`, hoặc xử lý ngoại lai đều nằm trong `ValuationPreprocessor` (`sklearn.Pipeline` / `ColumnTransformer`) và **chỉ gọi `.fit()` trên dữ liệu `train` (hoặc từng fold huấn luyện)**.
  3. Tập `test` chỉ được dùng một lần duy nhất ở giai đoạn đánh giá cuối cùng và phân tích lỗi Top-10.
