# Thí nghiệm phụ chuẩn bị bảo vệ (14/12/2026)

> **Phạm vi:** các thí nghiệm chạy thêm để trả lời câu hỏi bảo vệ. Chúng **không thay đổi** mô hình đã chốt (xgb-log).
> **Giao thức:** chỉ dùng tập train (2084 cầu thủ) và 5 fold cố định trong `data/processed/splits/`; học trên `log1p(y)`, metric tính bằng € thật sau `expm1`. **Không dùng tập test.**
> **Tái lập:** `PYTHONPATH=. python -W ignore notebooks/defense_experiments.py [mục ...]`. Các mục: `age corr flagscale flags onehot overlap contract local curve camefrom`; chạy tất cả mất khoảng 15–20 phút. Riêng mục `camefrom` cần kho HTML `data/raw/tm_html/` (gitignored).
> **Mức nhiễu:** độ lệch chuẩn MAE giữa các fold khoảng **0,15–0,25 tr€**. Chênh lệch nhỏ hơn mức này nên coi là ngang nhau.

Mục lục:
1. Tuổi và tuổi bình phương
2. Tương quan giữa các cột và số cột sau tiền xử lý
3. Có nên chuẩn hóa cờ 0/1 không
4. Hiệu quả của việc thêm cờ vào mô hình tuyến tính
5. One-hot so với đánh số thứ tự
6. Hai cờ chồng nhau: có bị cộng trùng không
7. Xử lý hạn hợp đồng bị thiếu
8. Mô hình chung so với mô hình cục bộ theo nhóm
9. Learning curve: nếu có thêm dữ liệu
10. Thử đặc trưng mới `came_from`
11. Phân tích: có thể thêm đặc trưng nào
12. Đính chính trong buổi ôn

---

## 1. Tuổi và tuổi bình phương (`age`)

**Câu hỏi:** vì sao giữ cả `age_exact` lẫn `age_sq = (tuổi − 25)²`?

| Đo lường | Giá trị |
|---|---|
| Tương quan giữa `age_exact` và tuổi² (chưa căn giữa) | **0,995**, gần như trùng hoàn toàn |
| Tương quan giữa `age_exact` và (tuổi − 25)² | **0,609** |

| Cặp tuổi cách đều mốc 25 | Giá trung vị trên train |
|---|---|
| 20 tuổi (n = 108) / 30 tuổi (n = 116) | 5,0 / **6,0** tr€ |
| 22 tuổi (n = 152) / 28 tuổi (n = 130) | 8,0 / **11,0** tr€ |

**Kết luận:**
- Bình phương làm mất dấu: 20 tuổi và 30 tuổi cho cùng giá trị `age_sq`, nhưng giá thật khác nhau. `age_exact` giữ thông tin cầu thủ đang ở phía trẻ hay phía già của đỉnh.
- Có cả số hạng bậc 1 và bậc 2 thì đỉnh parabol nằm ở 25 − a/(2b), tức mô hình **tự học được tuổi đỉnh**. Dữ liệu cho thấy đỉnh lệch về khoảng 26–28 tuổi.
- Căn giữa tại 25 làm tương quan giữa hai cột giảm từ 0,995 xuống 0,61.

Nguyên tắc chung: **bỏ cột gốc khi phép biến đổi suy ngược được** (ngày sinh → tuổi, ngày hết hạn → số năm còn lại), **giữ cột gốc khi phép biến đổi làm mất thông tin** (bình phương, per-90, gộp 13 vị trí thành 4 nhóm).

## 2. Tương quan giữa các cột và số cột sau tiền xử lý (`corr`)

| Cặp cột | Tương quan |
|---|---|
| `appearances_2526` – `minutes_played_2526` | 0,936 |
| `in_squad_2526` – `appearances_2526` | 0,890 |
| `goals_2526` – `goals_p90_2526` | 0,733 |
| `age_exact` – `age_sq` | 0,609 |
| `goals_2526` – `minutes_played_2526` | 0,444 |

Sau `ValuationPreprocessor`: **81 cột**, gồm 30 cột số, 6 cờ và 45 cột one-hot. `nationality` có 102 giá trị, còn **22 cột** sau khi gộp các hạng mục xuất hiện dưới 20 lần.

**Kết luận về đa cộng tuyến:**
- Linear, Ridge và Lasso chỉ chênh nhau dưới 0,02 tr€ (6,046 / 6,042 / 6,035), nên cột trùng thông tin gần như không làm hại dự đoán.
- Điều chuẩn giúp hệ số ổn định hơn là giúp dự đoán chính xác hơn: Ridge chia đều trọng số cho các cột tương quan, Lasso đưa cột thừa về 0.
- Mô hình cây không bị ảnh hưởng.
- KNN là ngoại lệ, vì khoảng cách cộng đều mọi cột.

## 3. Có nên chuẩn hóa cờ 0/1 không (`flagscale`)

Chuẩn hóa z = (x − p)/√(p(1−p)) **vẫn giữ đúng 2 giá trị**, chỉ dịch và kéo giãn:

| Cờ | Tỉ lệ bật p | 0 thành | 1 thành |
|---|---|---|---|
| `contract_missing` | 0,051 | −0,23 | **+4,30** |
| `is_on_loan` | 0,087 | −0,31 | +3,24 |
| `missing_2526` | 0,168 | −0,45 | +2,22 |
| `has_second_nat` | 0,406 | −0,83 | +1,21 |
| `has_played_2526` | 0,778 | −1,87 | +0,53 |
| `has_played_2627` | 0,889 | −2,83 | +0,35 |

| Mô hình | Cờ để 0/1 | Cờ chuẩn hóa |
|---|---|---|
| Linear | 6,046 | 6,046 (**giống hệt**) |
| Ridge | 6,042 | 6,043 |
| Lasso | 6,035 | 6,038 |
| KNN | **7,067** | 7,177 (tệ hơn 0,11) |

**Kết luận:**
- Với Linear, hệ số tự bù cho thang đo: β·x = (β·s)·z + hằng số. Ví dụ hệ số `is_on_loan` là 0,798 khi để 0/1 và 0,225 = 0,798 × 0,282 khi chuẩn hóa.
- Ridge và Lasso chỉ chênh vài nghìn €, là nhiễu.
- KNN tệ đi khi chuẩn hóa, vì cờ hiếm bị phóng thành khoảng 4,3 và lấn át khoảng cách.
- Vì vậy dự án giữ cờ ở dạng 0/1.

## 4. Hiệu quả của việc thêm cờ vào mô hình tuyến tính (`flags`)

| Cấu hình (Linear) | MAE |
|---|---|
| Không có 6 cờ | 6,332 |
| **Có 6 cờ** | **6,046** |
| Có cờ và tương tác cờ × chỉ số 25/26 | 6,046 |

Trong Linear, cột liên tục cho một **độ dốc**, cờ cho một **bước nhảy**; cả hai được ước lượng cùng lúc. Thêm cờ giảm MAE 0,29 tr€. Lý do: cờ cho biết ý nghĩa của số 0 trong cột liên tục. Nhóm thiếu dữ liệu 25/26 có trung vị 0 phút ở mùa đó nhưng giá trung vị 3,5 tr€; đây không phải cầu thủ dự bị.

Thêm tương tác (cho nhóm có dữ liệu một độ dốc riêng) không cải thiện, nên với cờ này một bước nhảy song song là đủ.

## 5. One-hot so với đánh số thứ tự (`onehot`)

| Cách mã hóa 5 cột phân loại (Linear) | MAE |
|---|---|
| Đánh số thứ tự (OrdinalEncoder) | 6,792 |
| **One-hot** | **6,046** |

Giá trung vị theo giải là ES1 4 · FR1 4 · **GB1 20** · IT1 6 · L1 5 tr€, không theo một thứ tự nào. Đánh số thì mô hình chỉ có một hệ số cho cả cột; one-hot cho mỗi giải một hệ số riêng.

Khác biệt giữa cờ và one-hot:
- Cờ là 1 cột cho câu hỏi có/không, và các cờ độc lập nhau.
- One-hot là K cột loại trừ nhau, mỗi dòng có đúng một cột bằng 1.
- Cờ được tạo trước khi chia tập vì là quy tắc cố định. One-hot phải học danh sách hạng mục, nên nằm trong Pipeline.

## 6. Hai cờ chồng nhau: có bị cộng trùng không (`overlap`)

| Nhóm | `missing_2526` | `has_played_2526` | n | Giá trung vị |
|---|---|---|---|---|
| A. Có dữ liệu, đá 0 phút | 0 | 0 | 112 | **0,5** tr€ |
| B. Có ra sân | 0 | 1 | 1621 | **8,0** tr€ |
| C. Không có dữ liệu | 1 | 0 | 351 | **3,5** tr€ |
| (1, 1) | — | — | 0 | không thể xảy ra |

Hai cờ mã hóa đúng 3 nhóm, giống one-hot 3 hạng mục đã bỏ một cột. Nhóm A và C cùng có 0 phút nhưng giá chênh 7 lần, nên cần cả hai cờ.

**Ước lượng riêng lẻ so với cùng lúc** (hồi quy log y chỉ trên 2 cờ):

| | Riêng lẻ | Cùng lúc |
|---|---|---|
| `missing_2526` | **−0,611** | **+1,645** |
| `has_played_2526` | +1,165 | +2,412 |

Khi ước lượng cùng lúc, nhóm A là mốc (b₀ = 13,376); B = b₀ + 2,412; C = b₀ + 1,645. Kết quả khớp đúng trung bình log của từng nhóm (0,64 / 7,18 / 3,34 tr€). Hệ số của `missing` **đổi dấu**, vì nó so C với A (cùng `has_played = 0`) thay vì so với mọi người. Mỗi hệ số đo tác động **khi các biến khác giữ nguyên**, nên không có chuyện cộng trùng.

| Cấu hình cờ (Linear) | MAE |
|---|---|
| Chỉ `missing_2526` | 6,181 |
| Bỏ 2 cờ `has_played` | 6,094 |
| Đủ 6 cờ | 6,046 |

Riêng phần đóng góp của `has_played` (khoảng 0,05) nhỏ hơn mức nhiễu. Lý do giữ nó chủ yếu là ý nghĩa: nhóm A là một nhóm khác hẳn.

## 7. Xử lý hạn hợp đồng bị thiếu (`contract`)

**Dữ liệu:**
- 107 cầu thủ train bị thiếu, trong đó Bundesliga 74.
- Không CLB nào thiếu 100%: Freiburg 78%, Paderborn 64%, Union 64%, Mainz 54%, Hoffenheim 27%.
- Hợp đồng thường hết hạn ngày 30/6, nên số năm còn lại là các giá trị rời rạc (x,55).
- Trung vị toàn cục 2,55 năm. Theo giải: ES1, GB1, IT1 và **L1** đều 2,55, FR1 là 1,55.
- Theo nhóm tuổi: ≤21 tuổi 3,55 · 21–24 tuổi 3,05 · 24–28 tuổi 2,55 · 28–31 tuổi 1,55 · >31 tuổi 0,55.
- **417/1977** cầu thủ có hợp đồng thật còn đúng 2,55 năm.

| Cách xử lý | Linear MAE (nhóm thiếu HĐ) | XGBoost MAE (nhóm thiếu HĐ) |
|---|---|---|
| **Trung vị toàn cục kèm cờ (hiện tại)** | **6,046** (2,94) | **4,781** (2,07) |
| Trung vị theo giải kèm cờ | 6,043 (2,93) | 4,832 (2,13) |
| Trung vị theo nhóm tuổi kèm cờ | 6,056 (2,85) | 4,810 (2,15) |
| Điền 0 kèm cờ | 6,046 (2,94) | 4,777 (2,08) |
| Trung vị, **không cờ** | 6,095 (3,61) | 4,884 (2,25) |
| Điền 0, **không cờ** | 6,043 (2,86) | 4,976 (2,21) |
| Bỏ cột hợp đồng, giữ cờ | 6,096 | 4,876 |
| Bỏ cả cột hợp đồng lẫn cờ | 6,164 | 4,907 |

**Kết luận:**
- **Khi có cờ, giá trị điền là bao nhiêu không quan trọng.** Mọi người thiếu nhận cùng một hằng số c, nên β·c cũng là hằng số và hệ số của cờ tự bù. Linear cho cùng 6,046 dù điền trung vị hay điền 0.
- Điền theo giải gần như trùng điền toàn cục (đều 2,55 với Bundesliga). Điền theo nhóm tuổi chỉ giúp Linear một chút ở riêng nhóm thiếu. Mọi chênh lệch đều nằm trong nhiễu.
- **Cờ mới là phần quan trọng.** Thiếu cờ thì 107 người bị trộn với 417 người có hợp đồng thật 2,55 năm, và XGBoost tệ đi khoảng 0,1 tr€.
- Bỏ cột thì mất thông tin hợp đồng thật của 1977 cầu thủ. Đây là đặc trưng xếp thứ 6 theo SHAP: hợp đồng còn > 4 năm có giá trung vị 20 tr€, còn ≤ 1 năm chỉ 3 tr€.
- Điền theo CLB không nên dùng: mẫu còn lại quá nhỏ (Freiburg chỉ khoảng 22% có dữ liệu), những người còn dữ liệu chưa chắc đại diện cho CLB, và bảng đặc trưng không có cột CLB.

**Cách hiểu theo ý nghĩa:** ô dữ liệu là một câu khẳng định. Chỉ điền trung vị là bịa ra một sự thật; bỏ cột là vứt sự thật của 95% cầu thủ; điền kèm cờ là cách nói "không rõ, tạm ghi giá trị điển hình nhất". Bản thân việc không biết cũng là thông tin, vì nó phản ánh chính sách không công bố hợp đồng của vài CLB Bundesliga.

## 8. Mô hình chung so với mô hình cục bộ theo nhóm (`local`)

MAE CV (tr€, ± là độ lệch chuẩn giữa các fold). Hai cột cuối là MAE tính riêng trên nhóm Premier League và nhóm thủ môn.

| Cách làm | MAE toàn bộ | MAE nhóm GB1 | MAE nhóm GK |
|---|---|---|---|
| Ridge chung | 6,042 ± 0,21 | 10,23 | 2,45 |
| Ridge riêng theo giải | 6,059 ± 0,22 | 9,57 | 2,56 |
| Ridge ensemble chung + riêng theo giải | **5,774 ± 0,15** | **9,23** | **2,41** |
| Ridge riêng theo nhóm vị trí | 6,341 ± 0,42 | 10,95 | 2,82 |
| Ridge ensemble chung + riêng theo vị trí | 6,074 ± 0,25 | 10,30 | 2,44 |
| **XGBoost chung** | **4,781 ± 0,25** | 7,95 | 1,98 |
| XGBoost riêng theo giải | 5,294 ± 0,20 | 8,41 | 2,12 |
| XGBoost ensemble chung + riêng theo giải | 4,864 ± 0,15 | 7,94 | 1,94 |
| XGBoost riêng theo nhóm vị trí | 5,568 ± 0,23 | 9,68 | 2,67 |
| XGBoost ensemble chung + riêng theo vị trí | 5,001 ± 0,13 | 8,50 | 2,18 |

Số cầu thủ trong train: GB1 422, thủ môn 224; giải nhỏ nhất có 356. Ensemble là trung bình trên thang log của mô hình chung và mô hình riêng.

**Kết luận:**
- **XGBoost:** mô hình chung tốt nhất. Tách theo giải hay theo vị trí đều tệ hơn, kể cả trên chính nhóm được tách. Cây tự tách theo `league_code` (đặc trưng số 1 theo SHAP) khi có lợi, nhưng vẫn dùng chung dữ liệu cho các quy luật chung như đường cong tuổi hay tác động của hợp đồng.
- **Ridge:** ensemble giữa mô hình chung và mô hình riêng theo giải có giúp, vì tách nhóm bù cho việc Ridge không học được tương tác. Dù vậy vẫn kém xa XGBoost chung.
- **Tách theo vị trí làm cả hai mô hình tệ đi**, kể cả trên nhóm thủ môn (chỉ có 224 thủ môn trong train). Đặc điểm nổi bật theo cảm nhận chưa chắc là đặc điểm nên tách.
- Đây là đánh đổi bias và variance: tách tay giảm bias nhưng tăng variance, và ranh giới nhóm bị cố định từ đầu. Kinh nghiệm nên được dùng để **tạo đặc trưng** (như `age_sq`, `rank_pct`, các cờ), còn ranh giới nhóm để mô hình tự học từ dữ liệu.
- Hướng tách nhóm đáng dùng khi mỗi nhóm có **bộ đặc trưng khác hẳn nhau** (ví dụ thủ môn có số trận giữ sạch lưới), khi mỗi nhóm có rất nhiều dữ liệu, hoặc khi bắt buộc phải dùng mô hình đơn giản.
- **Không được tách theo giá**: lúc dự đoán chưa biết giá, nên phải đoán nhóm trước, hoặc sẽ rò rỉ nhãn.

## 9. Learning curve: nếu có thêm dữ liệu (`curve`)

Giữ nguyên các fold validation; mỗi mô hình chỉ học trên một phần dữ liệu của fold train.

| Tỉ lệ dữ liệu fold train | Số cầu thủ dùng để học | Ridge | XGBoost chung | XGBoost riêng theo giải |
|---|---|---|---|---|
| 25% | 416 | 6,352 | 5,888 | 6,753 |
| 50% | 833 | 6,258 | 5,342 | 5,989 |
| 75% | 1250 | 6,108 | 4,937 | 5,651 |
| 100% | 1667 | 6,042 | **4,781** | 5,294 |

**Kết luận:**
- **XGBoost vẫn còn đói dữ liệu:** mỗi lần gấp đôi dữ liệu, MAE giảm khoảng 0,55 tr€ và đường cong chưa phẳng. Ngoại suy thô: gấp đôi dữ liệu thì MAE có thể còn khoảng 4,3–4,6 tr€. Đây là ước lượng từ 4 điểm, chỉ nên coi là xu hướng.
- **Ridge gần chạm trần:** giới hạn của nó nằm ở cấu trúc mô hình, không phải ở lượng dữ liệu.
- **Mô hình riêng theo giải hưởng lợi nhiều nhất** (dốc nhất), vì điểm yếu của nó là variance. Khoảng cách với mô hình chung thu hẹp dần nhưng cần gấp nhiều lần dữ liệu mới có thể đuổi kịp.
- "Thêm dữ liệu" có hai nghĩa. **Thêm dòng** giảm variance; **thêm cột** giảm bias do thiếu thông tin. Các lỗi lớn nhất (`report/error_analysis.md` §5) thuộc loại thứ hai, xem mục 11.
- Nguồn thêm dòng: NL1 và PO1 (đã có trong `config.LEAGUES`), hoặc các mùa trước. Với nhiều mùa, cùng một cầu thủ xuất hiện nhiều lần nên **phải chia tập theo cầu thủ**, và cần tính đến việc giá thị trường tăng theo năm.

## 10. Thử đặc trưng mới `came_from` (`camefrom`)

Nguồn: cột **"Signed from"** trong trang đội hình (`data/raw/tm_html/squad/`), hiện scraper chưa dùng.

⚠️ Ô này có dạng `"<CLB>: Ablöse <phí>"`, tức **chứa phí chuyển nhượng**, mà `last_transfer_fee` là cột bị cấm. Thí nghiệm **chỉ lấy tên CLB**. Nếu đưa vào scraper, phải bỏ phần phí.

Phân loại nguồn gốc:
- `youth`: đội trẻ hoặc đội B, nhận diện bằng regex;
- `free_agent`: đến tự do;
- `same_league`: CLB cùng giải;
- `other_top5`: CLB thuộc giải Top-5 khác;
- `outside_top5`: CLB ngoài Top-5.

| `came_from` | n (train) | Giá trung vị |
|---|---|---|
| outside_top5 | 842 | 5,0 tr€ |
| same_league | 431 | 7,0 tr€ |
| other_top5 | 394 | **15,0** tr€ |
| youth | 380 | **3,5** tr€ |
| free_agent | 24 | 1,3 tr€ |
| unknown | 13 | 1,0 tr€ |

| Mô hình | Hiện tại | Thêm `came_from` (one-hot) |
|---|---|---|
| Ridge | 6,042 ± 0,21 | 6,021 ± 0,27 |
| XGBoost | 4,781 ± 0,25 | 4,786 ± 0,18 |

**Kết luận:** tín hiệu khi xét riêng rất mạnh (giá trung vị của cầu thủ đến từ Top-5 khác gấp khoảng 4 lần đến từ đội trẻ), nhưng **không cải thiện CV**. Thông tin này đã được các đặc trưng hiện có (tuổi, thâm niên, `missing_2526`) mô tả gián tiếp.

Bài học: **tương quan mạnh khi xét riêng chưa có nghĩa là thông tin mới**. Mọi đặc trưng mới phải được kiểm tra bằng CV.

## 11. Phân tích: có thể thêm đặc trưng nào

### 11.1 Thông tin còn thiếu, xác định từ các nhóm lỗi

Các nhóm lỗi lấy từ `report/error_analysis.md` §2–§5, tính trên tập test của lần đánh giá đã có.

| Nhóm lỗi | Mức độ | Thông tin còn thiếu |
|---|---|---|
| A. Siêu sao bị định giá thấp | 7/10 lỗi tuyệt đối lớn nhất. Nhóm ≥ 50 tr€ chiếm 6% tập test nhưng gây **32% tổng MAE**, ŷ/y ≈ 0,77 | Danh tiếng, đẳng cấp |
| B. Sao trẻ ít phút (Kroupi: 20 tuổi, 290 phút, giá 70 tr€) | Ít trường hợp nhưng sai rất nặng | Tiềm năng |
| C. Bối cảnh chuyển CLB (van Hecke, Guimarães, Cunha) | 3/10 lỗi tuyệt đối lớn nhất | Giải và CLB thực tế của mùa 25/26 |
| D. Đoán cao cầu thủ đá chính (Beier: dự đoán 77, thật 35) | Có | Chất lượng thi đấu, thay vì số lượng phút |
| E. Đội mới lên hạng Premier League (Sunderland, Hull, Coventry) | 4/10 lỗi phần trăm lớn nhất | Cờ đội mới lên hạng |
| F. Định giá sàn của cầu thủ rất trẻ hoặc dự bị | 6/10 lỗi phần trăm lớn nhất, nhưng ảnh hưởng nhỏ tới MAE | Ít quan trọng |

### 11.2 Danh sách đặc trưng đề xuất, xếp theo lợi ích kỳ vọng và chi phí

**Mức 1: lấy được ngay từ dữ liệu hoặc kho HTML hiện có (không cần crawl thêm)**

| Đặc trưng | Sửa nhóm lỗi | Ghi chú |
|---|---|---|
| `promoted` (đội mới lên hạng) | E | Danh sách tĩnh khoảng 15 CLB trong `config`. Rẻ nhất, nhắm thẳng vào 4/10 lỗi phần trăm lớn nhất. |
| Vai trò trong CLB: thứ hạng số phút trong đội, tỉ lệ phút so với người đá nhiều nhất cùng vị trí | D, F | Phân biệt "đá chính ở đội yếu" với "đá chính ở đội mạnh". Tính theo nhóm CLB; không dùng nhãn nên không rò rỉ nhãn, nhưng nên tính trong Pipeline cho chặt chẽ. |
| Độ dài hợp đồng lúc ký (ngày hết hạn − ngày gia nhập) | A | Gia hạn dài ngay sau khi đến là tín hiệu CLB đánh giá cao. |
| Xu hướng phong độ: phút mỗi trận mùa 26/27 so với 25/26 | B, D | Vai trò đang tăng hay đang giảm. |
| `came_from` | C | **Đã thử: không cải thiện** (mục 10). Có thể thử bản chi tiết hơn, như hạng của giải gốc. |
| Số áo (có sẵn trong HTML đội hình) | D | Tín hiệu yếu (số 1–11 thường là cầu thủ chính). Ưu tiên thấp. |

**Mức 2: cần thêm trang Transfermarkt (bị WAF chặn, phải lưu bằng tay)**

| Đặc trưng | Sửa nhóm lỗi | Chi phí | Ghi chú |
|---|---|---|---|
| CLB dự Champions League hoặc cúp châu Âu | A, D | **Thấp**: khoảng 5–10 trang | Đo đẳng cấp CLB tốt hơn thứ hạng trong giải. Ưu tiên cao vì rẻ. |
| Số trận và bàn thắng ở đội tuyển quốc gia, đội tuyển trẻ | **A, B** | **Cao**: khoảng 2600 trang hồ sơ | Nhắm vào nhóm lỗi lớn nhất. Đã bị loại ở Sprint 1 vì chi phí (`docs/ISSUES_AND_SOLUTIONS.md`). |
| Lịch sử chấn thương | (giả thuyết) | Cao | Giả thuyết chấn thương **chưa được xác nhận** trong Top-10 lỗi, nên ưu tiên thấp. |
| Phí chuyển nhượng của **mùa trước** | B | Trung bình | Vùng ranh giới về rò rỉ: là giá do thị trường định, sẽ khiến mô hình bám vào giá cũ. Nếu dùng phải ghi rõ trong báo cáo. |
| ~~Lịch sử định giá Transfermarkt~~ | — | — | **Không dùng.** Đây là nhãn của kỳ trước, biến bài toán thành "đoán lần cập nhật giá tiếp theo". |

**Mức 3: nguồn ngoài Transfermarkt**

| Đặc trưng | Sửa nhóm lỗi | Ghi chú |
|---|---|---|
| xG, xA, chuyền và kéo bóng tiến lên (FBref, Understat) | D, A | Đo chất lượng thay vì số lượng. Khó ở khâu ghép tên cầu thủ giữa hai nguồn. |
| Độ nổi tiếng: lượt xem trang Wikipedia | **A** | API công khai, miễn phí; cần ghép tên cầu thủ với bài viết. Là đại diện trực tiếp cho danh tiếng. |
| Chỉ số tiềm năng của game (EA FC) | B | Là một kiểu đánh giá chuyên gia khác, gần với nhãn. Các trang này đang chặn crawl (Sprint 1). |

### 11.3 Thứ tự ưu tiên đề xuất
1. **`promoted` và CLB dự cúp châu Âu:** rẻ, nhắm vào lỗi E và một phần lỗi A.
2. **Vai trò trong CLB và độ dài hợp đồng lúc ký:** không cần crawl, nhắm vào lỗi D và F.
3. **Đội tuyển quốc gia và lượt xem Wikipedia:** đắt nhất nhưng nhắm vào nhóm lỗi lớn nhất (A, B), nơi thêm dòng dữ liệu không giúp được.
4. Song song: thêm dòng (NL1, PO1 hoặc nhiều mùa), vì learning curve cho thấy XGBoost vẫn hưởng lợi.

**Nguyên tắc khi thêm:**
- Mỗi đặc trưng phải mang **thông tin mới**, không suy ra được từ cột hiện có (bài học từ `came_from`).
- Kiểm tra bằng CV trên train, không dùng test.
- Chạy qua `verify_no_leakage`, và xem xét kỹ mọi cột liên quan đến giá hoặc phí.

## 12. Đính chính trong buổi ôn
- Đã từng nói "điền 0 cho hạn hợp đồng sẽ hạ giá oan nên phải dùng trung vị". **Điều này sai.** Khi có cờ, điền 0 hay điền trung vị cho cùng kết quả (mục 7). Khi không có cờ, với Linear, điền 0 còn tốt hơn một chút.
- Quy tắc chọn xgb-log "dưới 1 std" **không được đặt trước** khi xem kết quả tuning (vấn đề mở trong WORKLOG). Lý do giữ xgb-log vẫn hợp lệ, nhưng phải sửa câu chữ "đặt trước" trong `docs/ISSUES_AND_SOLUTIONS.md` và mục 4.3 của báo cáo.
