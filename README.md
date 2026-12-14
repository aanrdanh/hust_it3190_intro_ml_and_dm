# Đồ án IT3190 – Định giá thị trường cầu thủ bóng đá

**Môn:** Nhập môn Học máy và Khai phá dữ liệu (IT3190) – Viện CNTT&TT (SOICT), Đại học Bách khoa Hà Nội.

> `README.md` và `readme.txt` có nội dung giống hệt nhau (`readme.txt` là bản theo yêu cầu nộp bài). Hai file dùng mã hóa UTF-8.

**Mục lục**
1. Giới thiệu bài toán và kết quả
2. Yêu cầu hệ thống và các gói phần mềm sử dụng
3. Cài đặt
4. Chạy nhanh (khoảng 5 phút)
5. Hướng dẫn chạy chi tiết từng bước
6. Chức năng dự đoán (CLI) và cách sử dụng
7. Notebook tổng hợp
8. Cấu trúc thư mục và mã nguồn
9. Nguồn dữ liệu và thư viện bên thứ ba

---

## 1. Giới thiệu bài toán và kết quả

**Bài toán hồi quy:** dự đoán giá trị thị trường (`market_value_eur`, đơn vị Euro) của cầu thủ bóng đá dựa trên:
- hồ sơ cá nhân: tuổi, vị trí, chân thuận, quốc tịch, chiều cao;
- hợp đồng: số năm còn lại, thời gian ở CLB, đang cho mượn hay không;
- sức mạnh CLB: thứ hạng, điểm mỗi trận;
- thành tích thi đấu hai mùa 2025/26 và 2026/27.

**Dữ liệu:**
- Tự thu thập từ Transfermarkt, gồm 5 giải VĐQG Top-5 châu Âu: `GB1` (Anh), `ES1` (Tây Ban Nha), `L1` (Đức), `IT1` (Ý), `FR1` (Pháp).
- Có 2625 cầu thủ, trong đó 2606 cầu thủ có nhãn.
- Thiết kế ban đầu có thêm `NL1` và `PO1`, nhưng hai giải này bị loại vì giới hạn thời gian (xem `config.ACTIVE_LEAGUES`).

**Kết quả trên tập test** (522 cầu thủ), cả hai mô hình học trên `log1p(y)`:

| Mô hình | MAE | RMSE | R² |
|---|---|---|---|
| Random Forest (tốt nhất trong chương trình môn học) | 5,19 tr€ | 11,74 tr€ | 0,719 |
| **XGBoost (\*)**: mô hình cuối, ngoài chương trình | **4,54 tr€** | 9,91 tr€ | **0,800** |
| Dummy (luôn dự đoán trung vị), MAE trên CV | 11,18 tr€ | | |

Báo cáo đầy đủ: `report/BaoCao_IT3190.pdf`. Phân tích lỗi: `report/error_analysis.md`.

---

## 2. Yêu cầu hệ thống và các gói phần mềm sử dụng

- Hệ điều hành: Windows 10/11, Linux hoặc macOS.
- Python ≥ 3.10 (nhóm đã kiểm thử trên Python 3.14.4).
- Khoảng 1 GB dung lượng trống cho môi trường ảo và mô hình.
- **Không cần GPU và không cần biên dịch**: mã nguồn là Python thuần, chạy trực tiếp.
- Các gói Python được khai báo trong `requirements.txt`. Cột "Đã kiểm thử" là phiên bản nhóm đã chạy:

| Gói | Yêu cầu tối thiểu | Đã kiểm thử | Dùng để |
|---|---|---|---|
| pandas | ≥ 2.0.3 | 3.1.2 | Đọc/ghi CSV, xử lý bảng dữ liệu |
| numpy | ≥ 1.24.4 | 2.5.5 | Tính toán số học, `log1p`/`expm1` |
| scipy | ≥ 1.10.1 | 1.18.1 | Phân phối ngẫu nhiên cho tinh chỉnh |
| scikit-learn | ≥ 1.3.2 | 1.10.0 | Pipeline, tiền xử lý, các mô hình trong môn học, CV |
| xgboost | ≥ 2.0.0 | 3.4.1 | Mô hình XGBoost (\*) |
| lightgbm | ≥ 4.1.0 | 4.7.0 | Mô hình LightGBM (\*) |
| shap | ≥ 0.44.0 | 0.54.1 | Giải thích mô hình (TreeExplainer) |
| matplotlib | ≥ 3.7.5 | 3.11.2 | Vẽ hình |
| seaborn | ≥ 0.12.2 | 0.13.2 | Vẽ hình EDA |
| beautifulsoup4 | ≥ 4.12.0 | 4.15.0 | Phân tích HTML Transfermarkt |
| lxml | ≥ 4.9.3 | 6.2.1 | Bộ phân tích HTML nhanh cho BeautifulSoup |
| requests | ≥ 2.31.0 | 2.34.2 | Có trong requirements nhưng mã hiện tại không dùng (scraper đọc HTML lưu sẵn) |
| tqdm | ≥ 4.66.0 | 4.70.1 | Thanh tiến trình |
| joblib | ≥ 1.3.2 | 1.6.0 | Lưu/nạp mô hình (`.joblib`) |
| PyYAML | ≥ 6.0 | 6.0.4 | Có trong requirements nhưng mã hiện tại không dùng |
| jupyterlab | ≥ 3.6.7 | 4.6.7 | Chạy notebook |
| pytest | ≥ 7.4.0 | 9.2.0 | Kiểm thử tự động |

(\*) XGBoost và LightGBM là mô hình **ngoài chương trình môn học**. Nhóm đề xuất thêm hai mô hình này và so sánh với Random Forest (xem báo cáo, mục 3.4).

---

## 3. Cài đặt

**Bước 3.1. Lấy mã nguồn:** giải nén file nén mã nguồn, hoặc clone repo:
```bash
git clone https://github.com/aanrdanh/hust_it3190_intro_ml_and_dm.git
cd hust_it3190_intro_ml_and_dm
```
Sau đó vào thư mục gốc dự án, tức thư mục chứa `readme.txt` và `requirements.txt`.

**Bước 3.2. Tạo môi trường ảo và cài gói**

Windows (PowerShell):
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```
Nếu PowerShell chặn chạy script, chạy trước lệnh: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

Linux / macOS:
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

**Bước 3.3. Kiểm tra cài đặt**
```bash
python -c "import sklearn, xgboost, lightgbm, shap; print('OK')"
```

---

## 4. Chạy nhanh (khoảng 5 phút)

Dữ liệu thô, dữ liệu đặc trưng, các tập chia cố định và toàn bộ kết quả CV, SHAP, test **đã có sẵn** trong dự án. Thứ duy nhất phải tự tạo là file mô hình trong thư mục `models/`; thư mục này không lưu trong git vì dung lượng lớn.

```bash
python -m src.train --fit-final xgb --target log    # vài giây -> models/xgb_log.joblib
python -m src.train --fit-final rf  --target log    # ~30 giây -> models/rf_log.joblib
pytest -q                                           # 45 test, ~1 phút
python -m src.predict --player-id 326330 411975     # dự đoán thử 2 cầu thủ
jupyter lab notebooks/02_pipeline_end_to_end.ipynb  # xem toàn bộ kết quả
```

> **Quan trọng:** luôn chạy từ **thư mục gốc** dự án, theo dạng `python -m src.<module>`. Không chạy kiểu `python src/train.py`, vì sẽ báo lỗi `ModuleNotFoundError: src`.

---

## 5. Hướng dẫn chạy chi tiết từng bước

```
Kho HTML Transfermarkt -> scraper -> validate_raw -> features -> preprocessing
                       -> train (CV, tinh chỉnh, fit cuối) -> evaluate (SHAP, test) -> predict
```

| Bước | Lệnh | Đầu ra chính | Có sẵn? |
|---|---|---|---|
| 1. Thu thập | `src.scraper` | `data/raw/raw_players.csv` | Có |
| 2. Kiểm định | `src.validate_raw` | `data/raw/metadata.json`, `qa_spotcheck_30.csv` | Có |
| 3. Đặc trưng | `src.features` | `data/processed/features_players.csv` | Có |
| 4. Chia tập | `src.preprocessing` | `data/processed/splits/` | Có |
| 5. So sánh mô hình | `src.train` | `report/cv_results.csv`, hình 09–10 | Có |
| 6. Tinh chỉnh | `src.train --tune` | `report/tuning_results.json` | Có |
| 7. Fit cuối | `src.train --fit-final` | `models/*.joblib` | **Tự chạy** |
| 8. Giải thích | `src.evaluate --shap` | hình 11–12, `shap_importance.csv` | Có |
| 9. Đánh giá test | `src.evaluate` | `report/test_metrics.json`, hình 13 | Có (bị khóa) |
| 10. Dự đoán | `src.predict` | bảng dự đoán | – |

### Bước 1. Thu thập dữ liệu thô (`src/scraper.py`)
Transfermarkt chặn truy cập tự động, nên nhóm lưu các trang HTML bằng trình duyệt vào `data/raw/tm_html/` (292 trang). Scraper chỉ đọc và trích xuất dữ liệu từ kho này. Kho HTML không nằm trong git hay file nộp. Vì `raw_players.csv` đã có sẵn nên **có thể bỏ qua** bước này.
```bash
python -m src.scraper
# Tái lập đúng raw_players.csv hiện tại (kho lưu 12/12, thiếu trang đội hình Paris FC):
python -m src.scraper --allow-incomplete --snapshot-at 2026-12-12T07:58:57.048702+00:00
```
Tùy chọn:
- `--leagues GB1 ES1 ...`: chỉ chạy một số giải;
- `--allow-incomplete`: vẫn xuất CSV khi thiếu trang CLB;
- `--snapshot-at <ISO>`: mốc thời điểm ghi vào cột `scraped_at`.

### Bước 2. Kiểm định dữ liệu thô (`src/validate_raw.py`)
```bash
python -m src.validate_raw
```
Lệnh này kiểm tra lược đồ, trùng lặp, độ phủ và miền giá trị, rồi ghi SHA-256 vào `metadata.json`.

> **Cảnh báo:** lệnh này tạo lại `data/raw/qa_spotcheck_30.csv` và **xóa kết quả đối chiếu thủ công 30/30**. Chỉ chạy khi thật sự cần. Nếu lỡ chạy, khôi phục bằng `git checkout -- data/raw/qa_spotcheck_30.csv`.

### Bước 3 và 4. Tạo đặc trưng và chia tập cố định
```bash
python -m src.features        # 2606 cầu thủ x 43 cột -> features_players.csv
python -m src.preprocessing   # train 2084 / test 522 / 5 fold CV -> splits/
```
- Hai bước này tất định (`RANDOM_SEED = 42`): chạy lại cho kết quả giống hệt từng byte với file có sẵn.
- Nếu sửa code đặc trưng:
  - cách chia tập vẫn giữ nguyên, vì nó dựa trên danh sách cầu thủ;
  - phải chạy lại bước 5 và 7;
  - chỉ dùng CV để so sánh đặc trưng mới.

### Bước 5. So sánh mô hình bằng 5-fold CV (`src/train.py`)
```bash
python -m src.train                                # 11 mô hình x (y gốc, log1p(y))
python -m src.train --models ridge rf --target log # chỉ một số mô hình
```
- Tên mô hình: `dummy linear ridge lasso knn svr mlp tree rf xgb lgbm`.
- `--target`: `raw` | `log` | `both` (mặc định `both`).
- Đầu ra:
  - `report/cv_results.csv`, `cv_fold_metrics.csv`, `figures/09-10_*.png`;
  - `cv_oof_predictions.csv` (chỉ lưu local);
  - bảng kết quả in ra dạng Markdown.
- Thời gian: vài phút; SVR và MLP chậm nhất.

### Bước 6. Tinh chỉnh siêu tham số (tùy chọn)
```bash
python -m src.train --tune rf xgb lgbm            # 20 tổ hợp mỗi mô hình
python -m src.train --tune xgb --n-iter 40        # đổi số tổ hợp
```
- Dùng `RandomizedSearchCV` trên đúng 5 fold cố định, chấm bằng MAE theo Euro.
- Kết quả được **gộp** vào `report/tuning_results.json`, không ghi đè kết quả của mô hình khác.
- Thời gian: 10–20 phút.

### Bước 7. Fit mô hình cuối trên toàn bộ tập train
```bash
python -m src.train --fit-final xgb --target log  # mô hình cuối -> models/xgb_log.joblib
python -m src.train --fit-final rf  --target log  # Random Forest -> models/rf_log.joblib
```

### Bước 8. Giải thích mô hình bằng SHAP (chỉ dùng tập train)
```bash
python -m src.evaluate --shap
#  -> figures/11_shap_summary.png, 12_shap_importance.png, report/shap_importance.csv
python -m src.evaluate --model models/rf_log.joblib --out-dir report/rf --shap
#  -> SHAP của Random Forest trong report/rf/ (chậm hơn, vài phút)
```

### Bước 9. Đánh giá trên tập test
```bash
python -m src.evaluate
#  -> report/test_metrics.json, test_predictions.csv, top10_errors.csv, figures/13_test_pred_vs_true.png
python -m src.evaluate --model models/rf_log.joblib --out-dir report/rf
#  -> kết quả của Random Forest trong report/rf/
```
Tập test chỉ dùng để đánh giá cuối, không dùng để chọn mô hình. Nếu đã có `test_metrics.json`, lệnh sẽ **từ chối chạy lại**. Không dùng `--force`.

### Bước 10. Dự đoán
Xem mục 6.

### Các lệnh khác
- **EDA** (tùy chọn, đã có sẵn kết quả):
  ```bash
  jupyter nbconvert --to notebook --execute --inplace notebooks/01_eda_and_data_audit.ipynb
  ```
  Đầu ra là `report/figures/01-08_*.png`; nhận định nằm trong `docs/DATA_INSIGHTS.md`.
- **Thí nghiệm bổ sung khi chuẩn bị bảo vệ** (tùy chọn, 15–20 phút, chỉ dùng CV trên train):
  ```bash
  PYTHONPATH=. python -W ignore notebooks/defense_experiments.py                # Linux/macOS
  $env:PYTHONPATH="."; python -W ignore notebooks/defense_experiments.py        # Windows
  ```
  Kết quả nằm trong `report/defense_experiments.md`.
- **Kiểm thử tự động:** `pytest -q` chạy 45 test, gồm đặc trưng, scraper, train/evaluate và CLI dự đoán.

---

## 6. Chức năng dự đoán (CLI) và cách sử dụng

Cần có `models/xgb_log.joblib` (bước 7). Xem tất cả tùy chọn bằng `python -m src.predict --help`.

**a) Dự đoán cầu thủ có sẵn trong dữ liệu**
```bash
python -m src.predict --player-id 326330 411975
```
```
player_id            name    club_name  predicted_M  actual_M split
   326330 Frenkie de Jong FC Barcelona        23.14     25.00  test
   411975    Jules Koundé FC Barcelona        43.47     55.00  test
```

**b) Dự đoán "nếu như" với thông số tự chọn (`--set`)**

Cách hoạt động:
1. lấy hồ sơ **thô** của một cầu thủ có sẵn làm mẫu;
2. sửa các cột theo dạng `COT=GIA_TRI`;
3. hệ thống tự tính lại toàn bộ đặc trưng (tuổi, per-90, thứ hạng…);
4. dự đoán.

```bash
python -m src.predict --player-id 326330 --set date_of_birth=2004-05-12 goals_2627=8 assists_2627=6
# -> 35,85 tr€ (hồ sơ gốc: 23,14 tr€). Cột split = custom.

# Chuyển cầu thủ sang giải/CLB khác: sửa thông số CLB, không sửa ID
python -m src.predict --player-id 326330 --set league_code=GB1 club_league_rank=2 club_points=35 club_matches_played=15
```
Các cột hay dùng (tên theo `data/raw/raw_players.csv`):
- ngày tháng: `date_of_birth` (để đổi tuổi), `contract_expiry_date`, `joined_date`;
- CLB và giải: `league_code`, `club_league_rank`, `club_points`, `club_matches_played`;
- cá nhân: `position`, `foot`, `nationality`, `height_cm`, `is_on_loan`;
- thi đấu: `appearances_2627`, `minutes_played_2627`, `goals_2627`, `assists_2627` (tương tự cho mùa `_2526`).

CLI báo lỗi khi:
- sửa cột không được mô hình dùng (`age`, `club_id`, `club_name`, `name`…);
- sửa nhãn `market_value_*`;
- nhập chữ vào cột số.

**c) Dự đoán từ file CSV**
```bash
python -m src.predict --input-csv cau_thu_moi.csv --output-csv du_doan.csv
```
File phải có cột `player_id` và đủ 41 cột đặc trưng như `features_players.csv`.

**Tùy chọn chung:**
- `--model models/rf_log.joblib`: dùng Random Forest thay cho XGBoost;
- `--output-csv <file>`: ghi kết quả ra CSV.

**Đọc kết quả:** đơn vị là triệu €. Cột `split` cho biết:

| split | Ý nghĩa |
|---|---|
| `train` | cầu thủ mô hình đã học (in-sample), **không** phản ánh độ chính xác |
| `test` | cầu thủ mô hình chưa thấy |
| `new` | cầu thủ ngoài dữ liệu |
| `custom` | hồ sơ đã sửa bằng `--set` (`actual_M` là giá thật của cầu thủ mẫu trước khi sửa) |

**Các cột ID có được dùng làm đặc trưng không? Không.**
- `player_id`, `club_id`, `club_name` chỉ là nhãn, con số không mang nghĩa.
- Nếu đưa CLB vào dạng one-hot thì có ~95 cột, mỗi CLB chỉ ~27 cầu thủ. Mô hình sẽ dễ học thuộc và không dùng được cho CLB mới.
- CLB được mô tả bằng các thuộc tính đo được:
  - `rank_pct`: thứ hạng trên bảng xếp hạng;
  - `club_ppm`: điểm mỗi trận;
  - `minutes_per_club_match_2627`: mức được trọng dụng ở CLB;
  - `league_code`: giải đấu (biến phân loại 5 giá trị, không phải ID).
- `ColumnTransformer(remainder="drop")` tự bỏ mọi cột ngoài danh sách đặc trưng.
- `player_id` chỉ dùng để tra cứu hoặc chọn cầu thủ mẫu. Trong CSV đầu vào, nó chỉ là nhãn dòng, ghi gì cũng được (ví dụ `new_1`).

> **Giới hạn:** dự đoán "nếu như" chỉ đáng tin khi hồ sơ sau khi sửa vẫn giống cầu thủ thật. Ví dụ cầu thủ 18 tuổi đá chính ở Barcelona gần như không có trong dữ liệu train, nên với hồ sơ như vậy mô hình phải ngoại suy.

---

## 7. Notebook tổng hợp

`notebooks/02_pipeline_end_to_end.ipynb` gom toàn bộ quy trình vào một chỗ để trình bày: dữ liệu → CV → tinh chỉnh → mô hình cuối → SHAP → test → dự đoán "nếu như" (có đường cong giá theo tuổi).
- Notebook chỉ gọi lại code trong `src/`, không chép logic.
- `RUN_HEAVY = False` (mặc định): đọc kết quả đã lưu, chạy hết trong ~10 giây; tự fit mô hình nếu `models/` chưa có.
- `RUN_HEAVY = True`: chạy lại CV, tinh chỉnh và SHAP (vài chục phút).
- Notebook không bao giờ đánh giá lại tập test, chỉ đọc `test_metrics.json`.

Cách mở: chạy `jupyter lab notebooks/02_pipeline_end_to_end.ipynb`, chọn kernel của `.venv`, rồi **Run All**.

---

## 8. Cấu trúc thư mục và mã nguồn

| Đường dẫn | Vai trò |
|---|---|
| `data/raw/` | Dữ liệu thô cố định (`raw_players.csv`), `metadata.json`, mẫu QA 30 cầu thủ |
| `data/processed/` | Đặc trưng (`features_players.csv`) và các tập chia cố định (`splits/`) |
| `src/config.py` | Hằng số, đường dẫn, `RANDOM_SEED = 42`, danh sách cột cấm rò rỉ |
| `src/scraper.py` | `TransfermarktScraper`: trích xuất kho HTML thành `raw_players.csv` |
| `src/validate_raw.py` | `RawDataValidator`: kiểm định dữ liệu thô |
| `src/features.py` | `PlayerFeatureEngineer`: làm sạch, tạo đặc trưng |
| `src/preprocessing.py` | `DatasetSplitter` (chia tập), `ValuationPreprocessor` (Pipeline tiền xử lý) |
| `src/train.py` | CV các mô hình, tinh chỉnh, fit mô hình cuối |
| `src/evaluate.py` | Metric theo Euro, SHAP, đánh giá test, Top-10 lỗi |
| `src/predict.py` | CLI dự đoán |
| `models/` | Mô hình `.joblib` (tạo bằng bước 7) |
| `notebooks/` | EDA (01), notebook tổng hợp (02), thí nghiệm bổ sung |
| `report/` | Báo cáo PDF/Word; kết quả CV, tinh chỉnh, test, SHAP; hình (`figures/`); kết quả Random Forest (`rf/`) |
| `docs/` | Chuẩn dữ liệu, từ điển dữ liệu, nhật ký khó khăn và cách giải quyết |
| `tests/` | Kiểm thử pytest |

Mô tả chi tiết các lớp và phương thức: xem báo cáo, mục 6.

---

## 9. Nguồn dữ liệu và thư viện bên thứ ba

- **Dữ liệu:** Transfermarkt (https://www.transfermarkt.com), tự thu thập phục vụ mục đích học thuật.
- **Thư viện:** pandas, numpy, scipy, scikit-learn, xgboost, lightgbm, shap, matplotlib, seaborn, beautifulsoup4, lxml, requests, tqdm, joblib, PyYAML, jupyterlab, pytest (phiên bản ở mục 2).
