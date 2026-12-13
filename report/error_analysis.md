# Phân tích lỗi trên tập test (P5, Track 3)

- **Mô hình:** `xgb_log.joblib`, tức XGBoost học trên log1p(y), fit trên toàn bộ train (2084 cầu thủ). Chọn bằng 5-fold CV, xem `ISSUES_AND_SOLUTIONS.md` (Sprint 4).
- **Tập test:** 522 cầu thủ, **chỉ đánh giá một lần** vào 14/12/2026. Kết quả lưu trong `test_metrics.json`; `src.evaluate` từ chối chạy lại nếu không có `--force`.
- **Dữ liệu nguồn:** `test_predictions.csv`, `top10_errors.csv`, hình `figures/13_test_pred_vs_true.png`.

## 1. Kết quả tổng: CV so với test

| | MAE (tr€) | RMSE (tr€) | MAPE | R² |
|---|---:|---:|---:|---:|
| CV 5 fold (train), mean ± std | 4.77 ± 0.22 | 9.52 ± 0.82 | 60.1% | 0.761 ± 0.034 |
| **Test (1 lần)** | **4.56** | **9.93** | **63.9%** | **0.799** |
| Dummy (median), CV | 11.18 | 21.00 | 352% | −0.153 |

Sai số trên test nằm trong khoảng dao động của CV, nên **không có dấu hiệu overfit hay rò rỉ**. So với baseline Dummy, MAE giảm 59%.

## 2. Sai số theo nhóm (test)

| Giải | n | MAE (tr€) | Trung vị sai số % |
|---|---:|---:|---:|
| GB1 | 124 | **8.33** | 27.2% |
| ES1 | 114 | 4.45 | 32.8% |
| IT1 | 90 | 3.66 | 33.8% |
| L1 | 100 | 2.81 | 31.6% |
| FR1 | 94 | 2.42 | 37.9% |

| Vị trí | n | MAE (tr€) | Trung vị sai số % |
|---|---:|---:|---:|
| FWD | 139 | 6.07 | 29.3% |
| MID | 145 | 4.55 | 30.5% |
| DEF | 178 | 4.22 | 29.8% |
| GK | 60 | 2.06 | **41.8%** |

- GB1 có MAE lớn nhất vì giá trị ở đây cao hơn hẳn: trên tập test, giá trị trung bình của GB1 là 28,0 tr€, gấp 2,2–4 lần các giải khác (ES1 12,8; IT1 10,6; L1 8,1; FR1 6,9). Tính theo **phần trăm** thì GB1 lại là giải dự đoán tốt nhất (27%).
- Thủ môn có sai số tuyệt đối nhỏ nhất, nhưng sai số phần trăm cao nhất. Lý do: số liệu ghi bàn và kiến tạo gần như vô nghĩa với thủ môn, mô hình chỉ còn dựa vào số phút thi đấu.

**Co về trung bình theo mức giá** (trung vị tỷ số ŷ / y):

| Giá trị thật | n | ŷ / y (trung vị) | MAE (tr€) |
|---|---:|---:|---:|
| < 1 tr€ | 63 | **1.65** (đoán cao) | 0.51 |
| 1–10 tr€ | 252 | 1.05 | 1.71 |
| 10–50 tr€ | 178 | 0.84 | 6.43 |
| ≥ 50 tr€ | 29 | **0.71** (đoán thấp) | 26.59 |

29 cầu thủ trên 50 tr€ (6% tập test) gây ra khoảng **32% tổng MAE**.

Có hai nguyên nhân:
1. Mô hình học trong không gian log nên tối ưu sai số tương đối, và vì thế co dự đoán ở hai đầu phân phối về phía giữa.
2. Mô hình cây không ngoại suy được ra ngoài vùng giá trị đã thấy, mà ngôi sao lại hiếm trong 2084 mẫu train.

## 3. Top-10 sai số tuyệt đối

| # | Cầu thủ | CLB (giải) | Tuổi | Thật | Dự đoán | Nhóm nguyên nhân |
|---|---|---|---:|---:|---:|---|
| 1 | Kylian Mbappé | Real Madrid (ES1) | 28.0 | 200 | 104.6 | A: siêu sao |
| 2 | Erling Haaland | Man City (GB1) | 26.4 | 220 | 138.5 | A: siêu sao |
| 3 | Pedri | Barcelona (ES1) | 24.1 | 150 | 82.2 | A: siêu sao |
| 4 | Cole Palmer | Chelsea (GB1) | 24.6 | 110 | 57.4 | A: siêu sao |
| 5 | Alessandro Bastoni | Inter (IT1) | 27.7 | 65 | 24.6 | A: hậu vệ đẳng cấp đội tuyển; hợp đồng còn 1.55 năm làm mô hình hạ giá thêm |
| 6 | Junior Kroupi | Bournemouth (GB1) | 20.5 | 70 | 31.7 | B: sao trẻ ít phút (290' mùa 26/27) |
| 7 | Matheus Cunha | Man United (GB1) | 27.6 | 75 | 38.6 | A + C: trụ cột mới chuyển đến (thâm niên 1.45 năm) |
| 8 | Jan Paul van Hecke | Tottenham (GB1) | 26.5 | 60 | 24.0 | C: chuyển CLB 07/2026, **thiếu hạn hợp đồng** |
| 9 | Maximilian Beier | Dortmund (L1) | 24.2 | 35 | 69.7 | D: đoán **cao**, đá chính đủ 22/22 trận nhưng thị trường định giá thấp hơn |
| 10 | Bruno Guimarães | Arsenal (GB1) | 29.1 | 75 | 41.2 | A + C: chuyển đến 08/2026 (thâm niên 0.34 năm), số liệu 25/26 tạo ra ở Newcastle |

Đơn vị giá trị: triệu €.

## 4. Top-10 sai số phần trăm

| # | Cầu thủ | CLB (giải) | Tuổi | Thật | Dự đoán | Nhóm nguyên nhân |
|---|---|---|---:|---:|---:|---|
| 1 | Alejandro Santiago | Espanyol (ES1) | 19.6 | 0.025 | 1.61 | F: định giá sàn của cầu thủ trẻ mới lên (gia nhập 10/2026, thiếu số liệu 25/26) |
| 2 | Nízar El Jmili | Villarreal (ES1) | 22.0 | 0.15 | 1.54 | F |
| 3 | Stephen Mfuni | Coventry (GB1) | 18.8 | 3.0 | 27.0 | E: đang cho mượn, hợp đồng còn 0.55 năm; mô hình áp hệ số GB1 cho một cầu thủ trẻ đá chính |
| 4 | Mamoudou Cissokho | Auxerre (FR1) | 19.0 | 0.15 | 1.21 | F |
| 5 | Luke O'Nien | Sunderland (GB1) | 32.1 | 0.70 | 5.26 | E: cựu binh ở đội mới lên hạng, hợp đồng còn 0.55 năm |
| 6 | Ibrahim Gomis | Marseille (FR1) | 21.7 | 0.05 | 0.32 | F: thủ môn thứ ba, 0 phút |
| 7 | Dillon Phillips | Hull City (GB1) | 31.5 | 0.20 | 1.23 | E: thủ môn dự bị ở đội mới lên hạng |
| 8 | Albert Millgramm | Paderborn (L1) | 22.1 | 0.15 | 0.92 | F |
| 9 | Lasse Eickel | Paderborn (L1) | 18.8 | 0.15 | 0.75 | F: 0 phút cả hai mùa |
| 10 | Matt Crooks | Hull City (GB1) | 32.9 | 1.0 | 4.09 | E |

Các trường hợp ở bảng này có sai số tuyệt đối nhỏ (đều ≤ 4.6 tr€, trừ Mfuni là 24 tr€). Sai số phần trăm lớn chủ yếu vì **mẫu số rất nhỏ**: toàn bộ dữ liệu có 35/2606 cầu thủ được định giá ≤ 100 nghìn €, trong đó 5 người thuộc tập test.

## 5. Chẩn đoán và hướng cải thiện

| Nhóm | Mô tả | Bằng chứng | Hướng cải thiện |
|---|---|---|---|
| **A. Siêu sao bị định giá thấp** | Đoán còn khoảng 50–60% giá thật | 7/10 trong Top-10 tuyệt đối; nhóm ≥ 50 tr€ có ŷ/y = 0.71 | Thêm đặc trưng danh tiếng: số trận đội tuyển, giải thưởng, lượt xem trang Transfermarkt. Thử hàm mất mát nặng hơn cho phần đuôi (học trên y gốc với Huber, hoặc quantile 0.6). Thêm `sample_weight` theo giá trị |
| **B. Sao trẻ ít phút** | Giá đến từ tiềm năng, không từ số liệu | Kroupi 20 tuổi, 290', giá 70 tr€ | Thêm đặc trưng tiềm năng: đội tuyển trẻ, phí mua về. Hiện cấm `last_transfer_fee` vì rò rỉ, nhưng có thể dùng phí của **mùa trước** |
| **C. Bối cảnh chuyển CLB** | Số liệu 25/26 gắn với giải/CLB mới | van Hecke, Guimarães, Cunha có thâm niên < 1.5 năm | Lấy `came_from` (giải gốc) từ cột "Signed from" trong HTML squad; thêm đặc trưng giải và CLB của mùa 25/26 |
| **D. Đoán cao cầu thủ đá chính ở CLB lớn** | Số liệu thi đấu tốt hơn mức thị trường định giá | Beier 35 so với 69.7 | Cần chỉ số chất lượng (xG, xA, rating) thay cho số lượng phút và trận |
| **E. Hệ số GB1 áp sai cho đội mới lên hạng** | Cựu binh và dự bị ở Sunderland, Hull, Coventry bị đoán cao | 4/10 trong Top-10 phần trăm | Thêm cờ `promoted` (đội mới lên hạng) hoặc `club_squad_rank` không rò rỉ; thêm tương tác league × rank_pct |
| **F. Định giá sàn của cầu thủ trẻ hoặc dự bị** | Giá 25–150 nghìn €, thiếu số liệu | 6/10 trong Top-10 phần trăm; nhóm < 1 tr€ có ŷ/y = 1.65 | Không ảnh hưởng đáng kể tới MAE. Báo cáo kèm MAPE trung vị (ít nhạy với mẫu số nhỏ) |

**Chấn thương dài hạn:** không có cầu thủ nào trong Top-10 rơi vào trường hợp này, nên giả thuyết ở `DATA_INSIGHTS.md` §5 không được xác nhận trên tập test.
