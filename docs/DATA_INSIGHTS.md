# Phân tích Khám phá & Nhận định Dữ liệu (EDA & Data Insights)

> **Trạng thái (14/12/2026):** Đã điền đủ số liệu từ `notebooks/01_eda_and_data_audit.ipynb`; hình trong `report/figures/01–08`.
> **Quy ước chống rò rỉ:** §1 và §3 (kiểm toán, khuyết thiếu) dùng toàn bộ dữ liệu. §2 và §4 (quan hệ với `market_value_eur`) **chỉ dùng tập train** (2084 cầu thủ, nạp bằng `load_splits`).

---

## 1. Tổng quan Kiểm toán Chất lượng Dữ liệu
- Tổng số bản ghi thô trong `raw_players.csv`: **2625** cầu thủ thuộc 95 CLB của **5 giải Top-5** (`GB1, ES1, IT1, L1, FR1`). NL1 và PO1 có trong `config.LEAGUES` nhưng không được thu thập.
- Số bản ghi bị loại do thiếu hoặc không hợp lệ `market_value_eur`: **19** (0,7%).
- Số bản ghi sạch trong `features_players.csv`: **2606** (train 2084 / test 522).
- Cầu thủ **0 phút** thi đấu:
  - mùa 2026/27: **11,4%** (không có giá trị thiếu);
  - mùa 2025/26: 5,7% là 0 phút, cộng thêm **17,2% không có dữ liệu** (chưa có mặt ở 95 CLB này);
  - **cả hai mùa: 5,8%** (153 cầu thủ, chủ yếu là thủ môn dự bị, cầu thủ trẻ và cầu thủ chấn thương).
- Phân bố theo giải × vị trí: cân bằng, mỗi giải 450–578 cầu thủ. GK 284, DEF 876, MID 733, FWD 713.

| | GK | DEF | MID | FWD | Tổng |
|---|---:|---:|---:|---:|---:|
| GB1 | 64 | 179 | 149 | 154 | 546 |
| ES1 | 47 | 179 | 136 | 159 | 521 |
| IT1 | 68 | 201 | 173 | 136 | 578 |
| L1 | 60 | 164 | 150 | 137 | 511 |
| FR1 | 45 | 153 | 125 | 127 | 450 |

---

## 2. Phân phối Biến Mục tiêu (`market_value_eur`) & Lý giải Biến đổi `log1p`
- Thống kê mô tả (tập train, triệu €): min 0,05 · Q1 2,0 · **median 6,0** · mean 13,6 · Q3 18,0 · max 220,0. **Skewness 3,40**.
- Sau `np.log1p`: skewness **−0,44**, phân phối gần chuẩn *(hình `report/figures/01_target_distribution.png`)*.
- Hệ quả mô hình hóa:
  - Mean gấp hơn 2 lần median. Học trên y gốc thì MSE bị chi phối bởi vài ngôi sao, và mô hình tuyến tính đoán ra giá trị âm (366 dự đoán âm ở P4).
  - Học trên log1p(y) tương đương tối ưu sai số **tương đối**. P4 xác nhận: MAE và MAPE giảm ở mọi mô hình.
  - Metric luôn được tính lại bằng Euro sau `expm1`.

---

## 3. Phân tích Khuyết thiếu & Thiên lệch Chuyển nhượng
- Bản đồ khuyết thiếu *(hình `02_missing_by_column.png`)*:
  - `height_cm` 0,3%, `foot` 0,6%;
  - `contract_expiry_date` **5,1%**, tập trung ở L1 (**17,5%**, do Freiburg/Union/Paderborn/Mainz không công bố hợp đồng). Các giải khác 0–2,9%;
  - chỉ số 2025/26 **17,2%**, tăng dần từ GB1 11,5% → FR1 25,1%;
  - `ppg_2627` 11,4%: NaN đúng khi cầu thủ ra sân 0 trận, đây là thiếu do cấu trúc;
  - `second_nationality` 59,5% không phải lỗi, mà là cầu thủ không có quốc tịch thứ hai.
- Nhóm không có dữ liệu 2025/26 **lệch rõ rệt** *(hình `03_missing_2526_bias.png`)*:

| | n | Tuổi trung vị | Giá trị trung vị | Thâm niên trung vị |
|---|---:|---:|---:|---:|
| Có 25/26 | 2164 | 26,2 | 7,0 tr€ | 1,45 năm |
| Thiếu 25/26 | 442 | 23,4 | 4,0 tr€ | 0,39 năm |

  - Tỷ lệ thiếu là 35,0% ở nhóm ≤ 20 tuổi, so với 6,2% ở nhóm > 31 tuổi.
  - Một bộ phân loại dự đoán được việc thiếu với AUC 0,84, tức cơ chế là **MAR** (thiếu phụ thuộc vào biến quan sát được), không phải MCAR.
  - Nếu xóa các dòng thiếu, mô hình sẽ mất phần lớn cầu thủ trẻ. → Chọn **điền 0 kèm cờ `missing_2526`** (xem `ISSUES_AND_SOLUTIONS.md`, Sprint 2).

---

## 4. Quan hệ Phi tuyến & Tương tác Miền Bóng đá (tập train)
- **Tuổi vs giá trị** *(hình `04_age_vs_value.png`)*:
  - Giá trị trung vị tăng từ 4 tr€ (18 tuổi) lên **8–11 tr€ ở 22–28 tuổi**, rồi giảm mạnh còn 2 tr€ ở 34 tuổi và 0,8 tr€ ở 37 tuổi.
  - Spearman giữa `age_exact` và log y chỉ là −0,17, vì quan hệ có dạng chữ U ngược. Đây là cơ sở cho đặc trưng `age_sq` (ρ = −0,33) và cho việc dùng mô hình phi tuyến.
- **Hợp đồng còn lại vs giá trị** *(hình `05_contract_vs_value.png`)*:
  - Giá trị trung vị theo số năm còn lại: ≤ 1 năm **3,0 tr€** · 1–2 năm 4,0 · 2–3 năm 7,5 · 3–4 năm 10,0 · > 4 năm **20,0 tr€**.
  - Hợp đồng sắp hết làm giá giảm mạnh, vì CLB mất vị thế đàm phán. `contract_years_left` có ρ = 0,42.
- **Giải đấu & sức mạnh CLB** *(hình `06_value_by_league_position.png`)*:
  - Trung vị theo giải: GB1 **20 tr€**, IT1 6, L1 5, ES1 4, FR1 4. GB1 cao gấp **4,4 lần** trung vị của 4 giải còn lại.
  - Theo thứ hạng CLB (`rank_pct`, 0 = đầu bảng): nhóm top 25% có trung vị 15 tr€, nhóm 25–50% 7 tr€, nửa dưới bảng 3,5–4 tr€.
  - `club_ppm` ρ = 0,34; `rank_pct` ρ = −0,34.
- **Hiệu suất & nhóm vị trí** *(hình `06`, `07`, `08`)*:
  - Trung vị GK **1,2 tr€**, DEF 5,5, MID 8,0, FWD 7,5.
  - Các đặc trưng mạnh nhất đều đo **mức độ được sử dụng**, không đo hiệu suất ghi bàn: `appearances_2627` ρ 0,57, `minutes_played_2627` 0,53, `minutes_per_club_match_2627` 0,53, `appearances_2526` 0,51. Bàn thắng và kiến tạo chỉ có ρ 0,38–0,44.
  - Với thủ môn, phút thi đấu gắn rất chặt với giá trị (ρ = 0,75 so với khoảng 0,50 ở các vị trí khác), vì thủ môn chính đá gần như mọi phút còn thủ môn dự bị gần như không đá.

---

## 5. Điểm mù Dữ liệu & Dự báo Sai số cho Giai đoạn Mô hình hóa
- Yếu tố định giá thực tế nhưng **không có** trong dữ liệu:
  - tiền sử chấn thương dài hạn (153 cầu thủ không đá phút nào ở cả hai mùa không phân biệt được "dự bị" với "chấn thương");
  - chỉ số nâng cao (xG, xA, chuyền tiến);
  - độ nổi tiếng truyền thông và giá trị thương mại;
  - đội tuyển quốc gia;
  - tiềm năng được scout đánh giá (với cầu thủ trẻ).
- **Bối cảnh sai khi chuyển CLB:** số liệu 25/26 được tạo ra ở CLB cũ nhưng gắn với `league_code`/`rank_pct`/`club_ppm` của CLB mới. 402 cầu thủ đến từ ngoài 95 CLB thì không biết giải gốc.
- Giả thuyết về sai số lớn, sẽ kiểm tra ở phần Top-10 của P5:
  - **sao trẻ ít phút**: giá do tiềm năng, mô hình đánh giá thấp;
  - **thủ môn dự bị giá cao**;
  - **ngôi sao chấn thương dài hạn**: 0 phút nhưng giá vẫn cao;
  - **cầu thủ sắp hết hợp đồng nhưng vẫn là trụ cột**;
  - **sai số tuyệt đối lớn nhất ở GB1**, vì giá ở đây cao gấp 4 lần.
