# Hướng dẫn Bàn giao Công việc Nhóm (Handoff Guide)

> **Trạng thái (12/12/2026):** Đang triển khai **Sprint 1 — Thu thập dữ liệu thô** (`5/5` BXH Top-5 và toàn bộ `20/20` CLB Premier League `GB1` đã hoàn tất). Thành viên nhận gói thu thập HTML cho `ES1`, `L1`, `IT1`, `FR1` vui lòng xem ngay tại [`docs/SPRINT1_COLLECTION_HANDOFF.md`](SPRINT1_COLLECTION_HANDOFF.md) trước khi sang 4 Track mô hình hóa bên dưới.

---

## 0. Hướng dẫn Git, Pull Request & Khởi tạo Môi trường (Bắt buộc đọc)

### Quy tắc vàng về Git của nhóm
- **`main` là nhánh chính thức chung:** Tuyệt đối **KHÔNG** commit hoặc push trực tiếp lên `main`.
- **Luôn tách nhánh từ `main`:** Mọi thành viên tạo nhánh riêng tên `develop/<ten_cua_ban>` (ví dụ: `develop/an`, `develop/minh`), **KHÔNG** tách từ nhánh `develop/...` của người khác.
- **Đưa code vào `main` qua Pull Request (PR):** Làm xong trên nhánh riêng → push lên GitHub → tạo PR gộp vào `main`.

### Bước 1 — Lần đầu lấy code & tạo nhánh riêng
```bash
git clone git@github.com:aanrdanh/hust_it3190_intro_ml_and_dm.git
# (Nếu chưa cài SSH key trên máy, dùng HTTPS:
#  git clone https://github.com/aanrdanh/hust_it3190_intro_ml_and_dm.git)

cd hust_it3190_intro_ml_and_dm
git checkout main
git pull origin main
git checkout -b develop/<ten_cua_ban>
```

### Bước 2 — Khởi tạo môi trường `.venv` và cài thư viện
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

### Bước 3 — Lưu & đẩy code hàng ngày (`add → commit → push`)
```bash
git status                              # Kiểm tra: KHÔNG được thấy .venv/ hay file log rác
git add .
git commit -m "feat(<track>): mo ta ngan gon thay doi"
git push -u origin develop/<ten_cua_ban>
```
*(Từ lần push thứ 2 trở đi trên cùng nhánh, chỉ cần gõ `git push`.)*

### Bước 4 — Tạo Pull Request (PR) trên GitHub để gộp vào `main`
1. Mở trang repository trên GitHub → bấm nút **"Compare & pull request"** (hoặc tab **Pull requests** → **New pull request**).
2. Kiểm tra kỹ hai ô nhánh ở phía trên phải đúng chiều:
   `base: main` ← `compare: develop/<ten_cua_ban>`
3. Điền tiêu đề + mô tả ngắn gọn bạn đã làm gì → bấm **"Create pull request"**.
4. Nhờ thành viên khác (hoặc trưởng nhóm) kiểm tra nhanh → bấm **"Merge pull request"** → **"Confirm merge"**.

### Bước 5 — Cập nhật code mới nhất từ `main` về nhánh của bạn
Khi có người khác vừa merge PR vào `main`, hãy đồng bộ về nhánh của mình trước khi code tiếp:
```bash
git checkout main
git pull origin main
git checkout develop/<ten_cua_ban>
git merge main
```

### Bước 6 — Đọc quy chuẩn dữ liệu trước khi viết code
- Đọc kỹ `docs/DATA_STANDARDS.md` và `docs/DATA_INSIGHTS.md` để nắm quy tắc **chống rò rỉ dữ liệu** (`split-before-fit`) và **đơn vị đánh giá Euro thực**.

### Bước 7 — Khung huấn luyện dùng chung (đã có sẵn, dùng ngay)
```bash
python -m src.train                                  # 11 mô hình × {raw, log1p(y)} × 5 fold (~30 giây)
python -m src.train --models ridge lgbm --target log # chạy tập con (ghi đè report/cv_*.csv)
python -m src.train --fit-final xgb --target log     # fit trên toàn bộ train, lưu models/xgb_log.joblib
pytest -q tests/                                     # 23 test
```
- **Thêm / tinh chỉnh mô hình:** sửa đúng 1 dòng trong `MODEL_SPECS` (`src/train.py`): `(hàm tạo mô hình, chuẩn hóa X?, chuẩn hóa y?)`.
- **Không tự chia lại dữ liệu:** dùng `load_splits()`; `run_cv_ladder()` chỉ dùng tập train, **không chạm tập test**.
- **Metric luôn theo Euro:** `use_log_target=True` bọc mô hình trong `TransformedTargetRegressor(log1p/expm1)` nên `predict()` trả về Euro.
- **Kết quả mốc (chưa tinh chỉnh):** XGBoost-log MAE 4,77 tr€ (R² 0,761), LightGBM-log 4,85 tr€, Ridge-log 6,07 tr€, Dummy 11,18 tr€ — chi tiết `report/cv_results.csv`.
- `report/cv_oof_predictions.csv` (dự đoán ngoài fold, chỉ local) dùng cho phân tích lỗi trên CV mà không cần tập test.

---

## Track 1: Baselines & Các mô hình thuộc chương trình IT3190
- **Người phụ trách:** `[Điền sau cuộc họp nhóm]`
- **Mục tiêu:** Cài đặt và đánh giá công bằng trên đúng cùng tập `splits/` (80/20 + 5-fold CV) các mô hình:
  1. `DummyRegressor(strategy="median")`
  2. `LinearRegression`, `Ridge`, `Lasso`
  3. `KNeighborsRegressor`
  4. `DecisionTreeRegressor`, `RandomForestRegressor`
  5. `SVR`, `MLPRegressor` *(từ Slide 4 môn IT3190)*
- **Tệp làm việc chính:** `src/train.py`, `src/preprocessing.py`
- **Tiêu chí hoàn thành:** Bảng so sánh 5-fold CV (Mean ± Std của MAE, RMSE, MAPE, $R^2$ theo Euro thực) + phân tích lý do mô hình tuyến tính bị underfit.

---

## Track 2: Tree Ensembles, Ablation `raw` vs `log1p(y)` & Giải thích SHAP
- **Người phụ trách:** `[Điền sau cuộc họp nhóm]`
- **Mục tiêu:**
  1. Huấn luyện và tinh chỉnh `RandomForest`, `XGBoost`, `LightGBM` trên đúng tập `splits/`.
  2. Thực hiện nghiên cứu ablation so sánh huấn luyện trên `y` gốc so với `np.log1p(y)` (quy đổi `np.expm1(y_pred)` trước khi tính metric).
  3. Xuất biểu đồ SHAP summary / feature importance vào `report/figures/`.
- **Tệp làm việc chính:** `src/train.py`, `src/evaluate.py`
- **Tiêu chí hoàn thành:** Kết quả ablation đầy đủ (giải thích vì sao `log1p` giúp hoặc ảnh hưởng tới MAE vs. RMSE) và biểu đồ SHAP.

---

## Track 3: Phân tích Lỗi (Error Analysis Top-10) & Hệ thống Thử nghiệm CLI
- **Người phụ trách:** `[Điền sau cuộc họp nhóm]`
- **Mục tiêu:**
  1. Đánh giá mô hình tốt nhất trên tập `test` (chỉ chạy một lần sau khi chốt mô hình).
  2. Trích xuất **Top-10 dự đoán sai lệch lớn nhất** (theo sai số tuyệt đối `|y - y_hat|` và sai số phần trăm).
  3. Chẩn đoán nguyên nhân từng trường hợp (sao trẻ ít phút thi đấu, thủ môn, cầu thủ sắp hết hợp đồng, chấn thương dài hạn) và đề xuất hướng cải thiện.
  4. Hoàn thiện `src/predict.py` (Demo CLI phục vụ tiêu chí Slide 9).
- **Tệp làm việc chính:** `src/evaluate.py`, `src/predict.py`, `notebooks/02_error_analysis.ipynb`
- **Tiêu chí hoàn thành:** Bảng chẩn đoán Top-10 sai số + demo CLI chạy mượt.

---

## Track 4: Kiểm định QA 30 Cầu thủ, Từ điển Dữ liệu, Báo cáo PDF & Slide
- **Người phụ trách:** `[Điền sau cuộc họp nhóm]`
- **Mục tiêu:**
  1. Mở từng đường dẫn trong `data/raw/qa_spotcheck_30.csv`, đối chiếu 30 cầu thủ với trang Transfermarkt thực tế và điền cột kết quả QA (`match_status`, `notes`).
  2. Hoàn thiện số liệu thực tế trong `docs/DATA_DICTIONARY.md` và cập nhật `docs/ISSUES_AND_SOLUTIONS.md`.
  3. Tổng hợp báo cáo PDF (đầy đủ 7 mục yêu cầu ở Slide 8, kèm mô tả lớp/phương thức và trích dẫn thư viện theo Slide 9) và slide thuyết trình 15 phút (chuẩn bị 5 câu hỏi bảo vệ).
- **Tệp làm việc chính:** `data/raw/qa_spotcheck_30.csv`, `docs/`, `report/`
- **Tiêu chí hoàn thành:** 30/30 cầu thủ có đối chiếu xác nhận, báo cáo PDF & slide hoàn chỉnh trước ngày 15/12/2026.
