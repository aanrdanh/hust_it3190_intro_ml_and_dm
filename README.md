# Dự án IT3190: Định giá Thị trường Cầu thủ Bóng đá (Football Player Market Valuation)

Đồ án môn **Nhập môn Học máy và Khai phá dữ liệu (IT3190)** — Viện CNTT&TT (SOICT), Đại học Bách Khoa Hà Nội.

Bài toán được xây dựng dưới dạng **hồi quy liên tục (continuous regression)** dự đoán giá trị chuyển nhượng thị trường (`market_value_eur`, đơn vị Euro) từ dữ liệu cầu thủ thu thập trực tiếp từ Transfermarkt trên **5 giải VĐQG Top-5 châu Âu** (`GB1`, `ES1`, `L1`, `IT1`, `FR1`; 2606 cầu thủ có nhãn) trong hai mùa giải `2025/26` và `2026/27`. Thiết kế ban đầu (Sprint 0) gồm thêm `NL1` và `PO1`, nhưng hai giải này bị loại khỏi đợt thu thập vì giới hạn thời gian (`config.ACTIVE_LEAGUES`).

**Kết quả chính:** mô hình cuối XGBoost học trên `log1p(y)`. Trên tập test (522 cầu thủ; đánh giá lại một lần sau khi sửa lỗi dữ liệu `is_on_loan`, mô hình giữ nguyên): MAE **4,54 tr€**, RMSE 9,91 tr€, R² **0,800**; baseline Dummy có MAE 11,18 tr€. Chi tiết: `report/error_analysis.md`.

---

## 1. Cài đặt môi trường nhanh

Yêu cầu Python 3.10+ (khuyến nghị tạo môi trường ảo `venv`):

**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**Linux / macOS:**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

---

## 2. Cấu trúc thư mục

| Đường dẫn | Vai trò |
|---|---|
| `data/raw/` | Dữ liệu thô cố định (`raw_players.csv`), `metadata.json` (SHA-256) và `qa_spotcheck_30.csv` |
| `data/processed/` | Dữ liệu đặc trưng sạch (`features_players.csv`) và tập chỉ số chia cố định (`splits/`) |
| `src/config.py` | Cấu hình tập trung: mã giải đấu (5 giải đang dùng trong `ACTIVE_LEAGUES`), đường dẫn, `RANDOM_SEED = 42`, ngưỡng QA |
| `src/scraper.py` | Lớp `TransfermarktScraper` thu thập dữ liệu theo mô hình lai 5 giai đoạn |
| `src/validate_raw.py` | Lớp `RawDataValidator` kiểm định chất lượng dữ liệu thô & xuất mẫu QA 30 cầu thủ |
| `src/features.py` | Lớp `PlayerFeatureEngineer` làm sạch & tạo đặc trưng miền bóng đá (chống rò rỉ) |
| `src/preprocessing.py` | `DatasetSplitter` (80/20 stratified + 5-fold CV) & `ValuationPreprocessor` (`sklearn.Pipeline`) |
| `src/train.py` | Huấn luyện thang mô hình (IT3190 + Boosting), ablation `raw` vs `log1p(y)`, tinh chỉnh siêu tham số (`--tune`) |
| `src/evaluate.py` | Đánh giá MAE, RMSE, MAPE, $R^2$ theo đơn vị Euro thực, SHAP và Top-10 sai số lớn nhất |
| `src/predict.py` | Giao diện dòng lệnh (CLI) thử nghiệm dự đoán giá trị cầu thủ |
| `docs/` | Tài liệu chuẩn hóa, từ điển dữ liệu, phân tích EDA, nhật ký sự cố và hướng dẫn bàn giao |
| `notebooks/` | `01_eda_and_data_audit.ipynb`: EDA và kiểm toán dữ liệu (hình 01–08) |
| `report/` | Kết quả CV (`cv_results.csv`), tinh chỉnh (`tuning_results.json`), test (`test_metrics.json`, `top10_errors.csv`), phân tích lỗi (`error_analysis.md`); hình 01–13 trong `figures/` |

---

## 3. Quy tắc cộng tác & Chống rò rỉ dữ liệu

1. **Nhánh làm việc & Pull Request:** Mọi thành viên luôn tách nhánh từ `main` với tên `develop/<tên>` (không push trực tiếp lên `main`), và gộp code vào `main` qua Pull Request. Xem hướng dẫn từng lệnh Git & tạo PR chi tiết tại [docs/HANDOFF_GUIDE.md](docs/HANDOFF_GUIDE.md).
2. **Bất biến dữ liệu thô:** Tuyệt đối **không chỉnh sửa tay** `data/raw/raw_players.csv` sau khi đóng băng.
3. **Chia trước khi fit (Split-before-fit):** Mọi phép điền khuyết (imputation), chuẩn hóa (scaling), mã hóa (encoding) phải nằm trong `sklearn.Pipeline` / `ColumnTransformer` và **chỉ fit trên tập huấn luyện (`train`)**.
4. **Đơn vị đánh giá thống nhất:** Khi biến đổi mục tiêu bằng `np.log1p(y)`, kết quả dự đoán bắt buộc quy đổi ngược bằng `np.expm1(y_pred)` trước khi tính MAE, RMSE, MAPE, $R^2$.

---

## 4. Nguồn dữ liệu & Thư viện bên thứ ba (Trích dẫn theo Slide 9)

- **Nguồn dữ liệu:** Transfermarkt (https://www.transfermarkt.com) — dữ liệu tự thu thập phục vụ mục đích học thuật.
- **Thư viện Python sử dụng:** `pandas`, `numpy`, `scipy`, `scikit-learn`, `matplotlib`, `seaborn`, `beautifulsoup4`, `lxml`, `requests`, `tqdm`, `xgboost`, `lightgbm`, `shap`, `joblib`, `PyYAML`, `jupyterlab`, `pytest`.
