# Hướng dẫn Bàn giao Công việc Nhóm (Handoff Guide)

> **Trạng thái:** Khung bàn giao theo 4 Track độc lập (Sprint 0). Sẽ điền đầy đủ lệnh chạy cụ thể, đường dẫn artifact thực tế và kết quả benchmark khởi điểm vào cuối Ngày 2 để nhóm phân công tên người phụ trách ngay sau cuộc họp.

---

## 0. Việc mọi thành viên cần làm ngay khi nhận bàn giao
1. Pull nhánh mới nhất từ repository và tạo nhánh làm việc riêng:
   ```bash
   git checkout -b develop/<ten_cua_ban>
   ```
2. Khởi tạo môi trường ảo và cài thư viện:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
3. Đọc kỹ `docs/DATA_STANDARDS.md` và `docs/DATA_INSIGHTS.md` để nắm quy tắc **chống rò rỉ dữ liệu** và **đơn vị đánh giá Euro thực**.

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
