# Bản Đặc tả Sprint 0 — Mục tiêu, Tiêu chuẩn & Lộ trình Khởi tạo

## 1. Mục tiêu của Sprint 0
Thiết lập đầy đủ mục tiêu, tiêu chuẩn kỹ thuật, quy chuẩn dữ liệu và khung mã nguồn trước khi triển khai thu thập dữ liệu, nhằm hoàn thành hai cột mốc cốt lõi:
1. **Ngày 1 (Thứ Sáu 11/12/2026):** Thu thập được tập dữ liệu thô chất lượng cao, có kiểm định tự động (`data/raw/raw_players.csv` + `metadata.json` + `qa_spotcheck_30.csv`).
2. **Ngày 2 (Thứ Bảy 12/12/2026):** Hoàn thành tiền xử lý chống rò rỉ dữ liệu, phân tích khám phá (`EDA`) rút ra nhận định sâu sắc, cố định tập chia `train`/`test`/`5-fold CV` và tài liệu bàn giao theo Track để các thành viên khác tiếp nhận ngay sau cuộc họp nhóm.

---

## 2. Tuân thủ Tiêu chí Đánh giá IT3190 (Theo `L0-intro.pdf`)
- **Mô hình gắn với nội dung môn học (Slide 4 & 6):** Ngoài `XGBoost` và `LightGBM`, thang mô hình bắt buộc phải có các phương pháp được giảng dạy trong IT3190: `Linear/Ridge/Lasso Regression`, `KNN`, `Decision Tree / Random Forest`, `SVR`, và `MLP (Neural Network)` cùng baseline `DummyRegressor`.
- **Hồ sơ nộp bài (Slide 8):** Có `readme.txt` chi tiết, cấu trúc mã nguồn rõ ràng theo lớp và phương thức, nhật ký các vấn đề/khó khăn và cách giải quyết (`docs/ISSUES_AND_SOLUTIONS.md`).
- **Hệ thống thử nghiệm & Trích dẫn (Slide 9):** Có CLI thử nghiệm (`src/predict.py`) và ghi rõ nguồn dữ liệu, thư viện bên thứ ba trong cả `readme.txt` và báo cáo.

---

## 3. Phạm vi & Chiến lược Thu thập Dữ liệu (Ngày 1)
- **Nguồn dữ liệu:** Tự thu thập trực tiếp từ Transfermarkt (không gộp FBref để tránh sai lệch khớp tên và tốn thời gian làm sạch).
- **7 giải VĐQG châu Âu:**
  1. Premier League (`GB1` — Anh, Top 5)
  2. La Liga (`ES1` — Tây Ban Nha, Top 5)
  3. Bundesliga (`L1` — Đức, Top 5)
  4. Serie A (`IT1` — Ý, Top 5)
  5. Ligue 1 (`FR1` — Pháp, Top 5)
  6. Eredivisie (`NL1` — Hà Lan, Mid-tier)
  7. Liga Portugal (`PO1` — Bồ Đào Nha, Mid-tier)
- **Cửa sổ mùa giải:** Song song **2025/26** (mùa hoàn chỉnh gần nhất) và **2026/27** (mùa hiện tại tính đến thời điểm crawl), gắn với giá trị thị trường hiện tại (`market_value_eur`).
- **Quy trình crawl lai 5 giai đoạn (~60–90 phút, có checkpoint theo giải & giai đoạn, trễ ngẫu nhiên `1.5–3.0s`):**
  1. **Bảng xếp hạng 7 giải (7 requests):** Thu `club_league_rank`, `club_points`, `club_matches_played`.
  2. **Danh sách đội hình 2026/27 (~130 requests):** Thu hồ sơ cầu thủ và giá trị thị trường.
  3. **Chỉ số thi đấu cấp CLB cho `2026/27` và `2025/26` (~260 requests):** Thu `appearances`, `goals`, `assists`, thẻ phạt, `minutes_played`, và chỉ số thủ môn (`gk_goals_conceded`, `gk_clean_sheets`).
  4. **Thăm dò ĐTQG cấp CLB — Phương án A (~130 requests):** Thử trang `/nationalspieler/verein/<club_id>` trên 1 CLB mẫu; nếu có số lần khoác áo ĐTQG sạch sẽ thì thu thập toàn bộ, nếu không thì bỏ qua sạch sẽ và ghi nhận là điểm mù cho phần Error Analysis.
  5. **Bổ sung có mục tiêu cho mùa `2025/26`:** Chỉ truy vấn trang thống kê cá nhân mùa `2025/26` đối với cầu thủ còn thiếu dữ liệu `2025/26` (mới chuyển nhượng từ ngoài 7 giải hoặc đôn từ đội trẻ), có giới hạn thời gian và checkpoint.

---

## 4. Cổng Kiểm định Chất lượng (Quality Gates)

### Cổng Ngày 1 (`python -m src.validate_raw`)
- `0` dòng trùng `player_id`; đủ cả 7 giải đấu (`>= 3.000` cầu thủ).
- `>= 92%` cầu thủ có `market_value_eur` khác rỗng.
- `>= 95%` đủ các trường hồ sơ cốt lõi (`name`, `position`, `age`, `club_name`, `league_code`).
- Kiểm tra miền giá trị: `market_value_eur > 0`, `age ∈ [15, 45]`, `height_cm ∈ [150, 220]` (nếu không rỗng), `minutes_played >= 0`.
- Đóng băng `data/raw/raw_players.csv`, ghi SHA-256 vào `data/raw/metadata.json` và xuất `data/raw/qa_spotcheck_30.csv` (30 cầu thủ phân tầng kèm link gốc để thành viên đối chiếu thủ công).

### Cổng Ngày 2
- Tạo tái lập được `data/processed/features_players.csv` và `data/processed/splits/` (`train_idx.csv`, `test_idx.csv`, `cv_folds.csv`).
- Kiểm tra pipeline `ValuationPreprocessor` fit hoàn toàn trên tập `train` và xuất ma trận số hữu hạn (0 `NaN`, 0 `Inf`).
- Hoàn chỉnh `notebooks/01_eda_and_data_audit.ipynb` và xuất biểu đồ vào `report/figures/`.
- Hoàn thiện các tài liệu tiếng Việt: `DATA_INSIGHTS.md`, `DATA_DICTIONARY.md`, `HANDOFF_GUIDE.md` (chia 4 Track độc lập theo vai trò), `ISSUES_AND_SOLUTIONS.md`.
