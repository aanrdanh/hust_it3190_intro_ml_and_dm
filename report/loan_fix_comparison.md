# So sánh trước / sau khi sửa cờ `is_on_loan` (nhánh `exp/loan-fix-b`)

Ngày 14/12/2026. Mô hình (xgb-log), siêu tham số, splits và seed **giữ nguyên**; chỉ khác cột `is_on_loan`.
Tiêu chí chấp nhận đặt **trước** khi chạy, dựa trên tính đúng của dữ liệu, không dựa trên metric:

| Tiêu chí | Kết quả |
|---|---|
| Đúng 140 cờ True → False, 0 cờ False → True | ✅ (trong features: 140 ô 1→0; 2606 dòng, 43 cột như cũ) |
| Mọi cột khác của `features_players.csv` giữ nguyên | ✅ chỉ cột `is_on_loan` khác |
| QA: Endrick, Bauzà = False; Theate = True | ✅ |
| `train_idx` / `test_idx` / `cv_folds` không đổi | ✅ giống từng byte |
| Toàn bộ test | ✅ 40/40 pass (thêm 8 test trong `tests/test_loan_fix.py`) |

## 1. Dữ liệu

| | Trước | Sau |
|---|---:|---:|
| `is_on_loan = True` (2625 cầu thủ raw) | 369 | 229 |
| … trong 2606 cầu thủ có nhãn | 368 | 228 |
| … trong tập test (522) | | 24 cầu thủ đổi cờ |

24 cầu thủ Arsenal (không có trang đội hình) giữ cờ gốc False — hàm cũ chỉ sai theo hướng True giả.

## 2. CV 5 fold (MAE triệu €)

| Mô hình | Trước | Sau | Δ | std (sau) | R² |
|---|---:|---:|---:|---:|---|
| lgbm-log | 4.74 | 4.77 | +0.03 | 0.19 | 0.770 → 0.765 |
| xgb-log | 4.77 | 4.78 | +0.01 | 0.25 | 0.761 → 0.762 |
| xgb-raw | 5.25 | 5.24 | -0.01 | 0.09 | 0.763 → 0.765 |
| lgbm-raw | 5.32 | 5.32 | +0.00 | 0.17 | 0.758 → 0.757 |
| rf-log | 5.66 | 5.66 | -0.00 | 0.33 | 0.667 → 0.668 |
| mlp-log | 5.95 | 5.92 | -0.03 | 0.37 | 0.594 → 0.592 |
| rf-raw | 5.95 | 5.94 | -0.01 | 0.26 | 0.709 → 0.710 |
| lasso-log | 6.06 | 6.03 | -0.02 | 0.19 | 0.630 → 0.626 |
| ridge-log | 6.07 | 6.04 | -0.03 | 0.21 | 0.628 → 0.625 |
| linear-log | 6.07 | 6.05 | -0.03 | 0.21 | 0.627 → 0.624 |
| svr-log | 6.22 | 6.20 | -0.02 | 0.15 | 0.585 → 0.586 |
| mlp-raw | 6.38 | 6.44 | +0.06 | 0.35 | 0.720 → 0.713 |
| svr-raw | 6.76 | 6.76 | -0.01 | 0.28 | 0.658 → 0.658 |
| knn-log | 7.06 | 7.07 | +0.00 | 0.32 | 0.505 → 0.505 |
| knn-raw | 7.19 | 7.18 | -0.01 | 0.46 | 0.588 → 0.589 |
| tree-log | 7.25 | 7.25 | -0.00 | 0.27 | 0.531 → 0.531 |
| tree-raw | 7.30 | 7.31 | +0.01 | 0.32 | 0.552 → 0.552 |
| ridge-raw | 8.49 | 8.45 | -0.04 | 0.19 | 0.566 → 0.570 |
| lasso-raw | 8.51 | 8.47 | -0.04 | 0.19 | 0.565 → 0.569 |
| linear-raw | 8.51 | 8.47 | -0.04 | 0.19 | 0.565 → 0.569 |
| dummy-log | 11.18 | 11.18 | +0.00 | 0.47 | -0.153 → -0.153 |
| dummy-raw | 11.18 | 11.18 | +0.00 | 0.47 | -0.153 → -0.153 |

Mọi Δ nhỏ hơn 1 std giữa các fold → không có thay đổi có ý nghĩa thống kê. Không chọn lại mô hình.

## 3. Tập test (đánh giá lần 2, `--force`)

| | MAE (tr€) | RMSE (tr€) | MAPE | R² |
|---|---:|---:|---:|---:|
| Trước (lần 1, 02:45) | 4.56 | 9.93 | 63.9% | 0.799 |
| **Sau (lần 2, 12:22)** | **4.54** | **9.91** | **66.3%** | **0.800** |

- Trên 24 cầu thủ test được sửa cờ: MAE giảm 0,59 tr€.
- 477/522 dự đoán thay đổi > 1% vì cây XGBoost tách nhánh khác khi một cột đổi; MAPE tăng do nhóm < 1 tr€ bị đoán cao hơn (ŷ/y trung vị 1,65 → 1,76), nhóm ≥ 50 tr€ bớt co (0,71 → 0,77).
- Top-10 sai số tuyệt đối và phần trăm: **cùng tập cầu thủ**, thứ tự thay đổi.
- SHAP: top-10 đặc trưng giữ nguyên thứ tự; `is_on_loan` hạng 23 → 22.

## 4. Kiểm chứng bằng chạy lại scraper (14/12/2026, đã có đủ HTML)

Kho HTML được bổ sung 5 trang BXH, trang đội hình và 2 trang thống kê Arsenal (cùng đợt lưu 11–12/12). Lệnh:
`python -m src.scraper --allow-incomplete --snapshot-at 2026-12-12T07:58:57.048702+00:00`
(`--snapshot-at` giữ mốc ngày lưu trang cho tuổi/hợp đồng/thâm niên; `--allow-incomplete` vì thiếu trang đội hình Paris FC — giống lần chạy gốc).

| Kiểm tra (đặt trước) | Kết quả |
|---|---|
| `raw` mới chỉ khác `raw` cũ ở 140 ô `is_on_loan` (2625 dòng, 46 cột, cùng `player_id`) | ✅ |
| `raw.is_on_loan` mới trùng 100% bản sửa tạm `loan_status.csv` | ✅ |
| Bỏ `loan_status`, chạy `features` → `features_players.csv` giống hệt | ✅ giống từng byte; splits giống từng byte |
| QA 30 cầu thủ | ✅ 30/30 (Endrick, Bauzà chuyển thành `match`) |

Vì đặc trưng giống từng byte, mô hình, kết quả CV/test và SHAP ở trên **không cần chạy lại**. Lớp sửa tạm (`src/loan_status.py`, `loan_status.csv`) đã được xoá; pipeline trở lại một luồng duy nhất. `metadata.json`: SHA-256 `0e228c5fcf02b827…` (cũ `335f24fe…`). Test `test_scraper_rerun_reproduces_raw` chạy lại scraper và so với `raw_players.csv`.

Số liệu "Trước" là bản trên `develop/cong` @ `bc90a65`.
