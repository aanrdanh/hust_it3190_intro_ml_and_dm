================================================================================
ĐỒ ÁN MÔN HỌC IT3190 - NHẬP MÔN HỌC MÁY VÀ KHAI PHÁ DỮ LIỆU
Đề tài: Định giá thị trường cầu thủ bóng đá (Football Player Market Valuation)
Viện CNTT&TT (SOICT) - Đại học Bách khoa Hà Nội
================================================================================

MỤC LỤC
  1. Giới thiệu bài toán và kết quả
  2. Yêu cầu hệ thống và các gói phần mềm sử dụng
  3. Cài đặt
  4. Chạy nhanh (khoảng 5 phút)
  5. Hướng dẫn chạy chi tiết từng bước
  6. Chức năng dự đoán (CLI) và cách sử dụng
  7. Notebook tổng hợp
  8. Lưu ý quan trọng và xử lý lỗi thường gặp
  9. Cấu trúc thư mục và mã nguồn (các lớp, phương thức chính)
  10. Quy tắc chống rò rỉ dữ liệu
  11. Nguồn dữ liệu và thư viện bên thứ ba

File này dùng mã hóa UTF-8. Nếu tiếng Việt hiển thị lỗi, hãy mở bằng VS Code hoặc
Notepad (Windows 10 trở lên).


1. GIỚI THIỆU BÀI TOÁN VÀ KẾT QUẢ
----------------------------------
- Bài toán HỒI QUY: dự đoán giá trị thị trường (market_value_eur, đơn vị Euro) của
  cầu thủ bóng đá dựa trên:
    + hồ sơ cá nhân (tuổi, vị trí, chân thuận, quốc tịch, chiều cao);
    + hợp đồng (số năm còn lại, thời gian ở CLB, đang cho mượn);
    + sức mạnh CLB (thứ hạng, điểm mỗi trận);
    + thành tích thi đấu hai mùa 2025/26 và 2026/27.
- Dữ liệu tự thu thập từ Transfermarkt, gồm 5 giải VĐQG Top-5 châu Âu:
  GB1 (Anh), ES1 (Tây Ban Nha), L1 (Đức), IT1 (Ý), FR1 (Pháp).
  Có 2625 cầu thủ, trong đó 2606 cầu thủ có nhãn.
  Thiết kế ban đầu có thêm NL1 và PO1, nhưng hai giải này bị loại vì giới hạn
  thời gian (xem config.ACTIVE_LEAGUES).
- Kết quả trên tập test (522 cầu thủ), cả hai mô hình học trên log1p(y):

    Mô hình                                         MAE         RMSE        R²
    Random Forest (tốt nhất trong chương trình)     5,19 tr€    11,74 tr€   0,719
    XGBoost (*) - mô hình cuối, ngoài chương trình  4,54 tr€     9,91 tr€   0,800
    Dummy (luôn dự đoán trung vị) - MAE trên CV    11,18 tr€

- Báo cáo đầy đủ: report/BaoCao_IT3190.pdf.
  Phân tích lỗi: report/error_analysis.md.


2. YÊU CẦU HỆ THỐNG VÀ CÁC GÓI PHẦN MỀM SỬ DỤNG
-----------------------------------------------
- Hệ điều hành: Windows 10/11, Linux hoặc macOS.
- Python >= 3.10 (nhóm đã kiểm thử trên Python 3.14.4).
- Khoảng 1 GB dung lượng trống cho môi trường ảo và mô hình.
- Không cần GPU và không cần biên dịch: mã nguồn là Python thuần, chạy trực tiếp.
- Các gói Python, khai báo trong requirements.txt.
  Cột "Đã kiểm thử" là phiên bản nhóm đã chạy.

    Gói             Yêu cầu tối thiểu  Đã kiểm thử  Dùng để
    pandas          >= 2.0.3           3.1.2        Đọc/ghi CSV, xử lý bảng dữ liệu
    numpy           >= 1.24.4          2.5.5        Tính toán số học, log1p/expm1
    scipy           >= 1.10.1          1.18.1       Phân phối ngẫu nhiên cho tinh chỉnh
    scikit-learn    >= 1.3.2           1.10.0       Pipeline, tiền xử lý, các mô hình môn học, CV
    xgboost         >= 2.0.0           3.4.1        Mô hình XGBoost (*)
    lightgbm        >= 4.1.0           4.7.0        Mô hình LightGBM (*)
    shap            >= 0.44.0          0.54.1       Giải thích mô hình (TreeExplainer)
    matplotlib      >= 3.7.5           3.11.2       Vẽ hình
    seaborn         >= 0.12.2          0.13.2       Vẽ hình EDA
    beautifulsoup4  >= 4.12.0          4.15.0       Phân tích HTML Transfermarkt
    lxml            >= 4.9.3           6.2.1        Bộ phân tích HTML nhanh cho BeautifulSoup
    requests        >= 2.31.0          2.34.2       Có trong requirements, mã hiện tại không dùng (scraper đọc HTML lưu sẵn)
    tqdm            >= 4.66.0          4.70.1       Thanh tiến trình
    joblib          >= 1.3.2           1.6.0        Lưu/nạp mô hình (.joblib)
    PyYAML          >= 6.0             6.0.4        Có trong requirements, mã hiện tại không dùng
    jupyterlab      >= 3.6.7           4.6.7        Chạy notebook
    pytest          >= 7.4.0           9.2.0        Kiểm thử tự động

  (*) XGBoost và LightGBM là mô hình ngoài chương trình môn học. Nhóm đề xuất thêm
      và so sánh với Random Forest (xem báo cáo mục 3.4).


3. CÀI ĐẶT
----------
Bước 3.1 - Lấy mã nguồn
  Giải nén file nén mã nguồn, hoặc:
    git clone https://github.com/aanrdanh/hust_it3190_intro_ml_and_dm.git
  Sau đó vào thư mục gốc dự án (thư mục chứa readme.txt và requirements.txt).

Bước 3.2 - Tạo môi trường ảo và cài gói
  Windows (PowerShell):
    python -m venv .venv
    .\.venv\Scripts\Activate.ps1
    pip install -r requirements.txt
  Nếu PowerShell chặn chạy script, chạy trước lệnh sau:
    Set-ExecutionPolicy -Scope CurrentUser RemoteSigned

  Linux / macOS:
    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt

Bước 3.3 - Kiểm tra cài đặt
    python -c "import sklearn, xgboost, lightgbm, shap; print('OK')"


4. CHẠY NHANH (KHOẢNG 5 PHÚT)
-----------------------------
Dữ liệu thô, dữ liệu đặc trưng, các tập chia cố định và toàn bộ kết quả CV, SHAP,
test đã có sẵn trong dự án. Thứ duy nhất phải tự tạo là file mô hình trong thư mục
models/ (không lưu trong git vì dung lượng lớn).

  python -m src.train --fit-final xgb --target log    # vài giây -> models/xgb_log.joblib
  python -m src.train --fit-final rf  --target log    # ~30 giây -> models/rf_log.joblib
  pytest -q                                           # 45 test, ~1 phút
  python -m src.predict --player-id 326330 411975     # dự đoán thử 2 cầu thủ
  jupyter lab notebooks/02_pipeline_end_to_end.ipynb  # xem toàn bộ kết quả

QUAN TRỌNG: luôn chạy từ THƯ MỤC GỐC dự án, theo dạng "python -m src.<module>".
Không chạy kiểu "python src/train.py" (sẽ báo lỗi ModuleNotFoundError: src).


5. HƯỚNG DẪN CHẠY CHI TIẾT TỪNG BƯỚC
------------------------------------
Sơ đồ pipeline:

  Kho HTML Transfermarkt -> scraper -> validate_raw -> features -> preprocessing
                         -> train (CV, tinh chỉnh, fit cuối) -> evaluate (SHAP, test) -> predict

  Bước                 Lệnh                    Đầu ra chính                         Có sẵn?
  1. Thu thập          src.scraper             data/raw/raw_players.csv             Có
  2. Kiểm định         src.validate_raw        data/raw/metadata.json, qa_spotcheck Có
  3. Đặc trưng         src.features            data/processed/features_players.csv  Có
  4. Chia tập          src.preprocessing       data/processed/splits/               Có
  5. So sánh mô hình   src.train               report/cv_results.csv, hình 09-10    Có
  6. Tinh chỉnh        src.train --tune        report/tuning_results.json           Có
  7. Fit cuối          src.train --fit-final   models/*.joblib                      TỰ CHẠY
  8. Giải thích        src.evaluate --shap     hình 11-12, shap_importance.csv      Có
  9. Đánh giá test     src.evaluate            report/test_metrics.json, hình 13    Có (bị khóa)
  10. Dự đoán          src.predict             bảng dự đoán                         -

Bước 1 - Thu thập dữ liệu thô (src/scraper.py)
  Transfermarkt chặn truy cập tự động, nên nhóm lưu các trang HTML bằng trình duyệt
  vào data/raw/tm_html/ (292 trang). Scraper chỉ đọc và trích xuất từ kho này.
  Kho HTML không nằm trong git/file nộp. raw_players.csv đã có sẵn nên có thể BỎ QUA
  bước này.
    python -m src.scraper
  Tái lập đúng raw_players.csv hiện tại (kho lưu 12/12, thiếu trang đội hình Paris FC):
    python -m src.scraper --allow-incomplete --snapshot-at 2026-12-12T07:58:57.048702+00:00
  Tùy chọn:
    --leagues GB1 ES1 ...   chỉ chạy một số giải
    --allow-incomplete      vẫn xuất CSV khi thiếu trang CLB
    --snapshot-at <ISO>     mốc thời điểm ghi vào cột scraped_at

Bước 2 - Kiểm định dữ liệu thô (src/validate_raw.py)
    python -m src.validate_raw
  -> Kiểm tra lược đồ, trùng lặp, độ phủ, miền giá trị; ghi SHA-256 vào metadata.json.
  CẢNH BÁO: lệnh này tạo lại data/raw/qa_spotcheck_30.csv và XÓA kết quả đối chiếu
  thủ công 30/30. Chỉ chạy khi thật sự cần. Nếu lỡ chạy, khôi phục bằng:
    git checkout -- data/raw/qa_spotcheck_30.csv

Bước 3 và 4 - Tạo đặc trưng và chia tập cố định
    python -m src.features        # 2606 cầu thủ x 43 cột -> features_players.csv
    python -m src.preprocessing   # train 2084 / test 522 / 5 fold CV -> splits/
  -> Hai bước này tất định (RANDOM_SEED = 42): chạy lại cho kết quả giống hệt
     từng byte với file có sẵn.
  -> Nếu sửa code đặc trưng: cách chia tập vẫn giữ nguyên, vì nó dựa trên danh sách
     cầu thủ. Phải chạy lại bước 5 và 7. Chỉ dùng CV để so sánh đặc trưng mới.

Bước 5 - So sánh mô hình bằng 5-fold CV (src/train.py)
    python -m src.train                                # 11 mô hình x (y gốc, log1p(y))
    python -m src.train --models ridge rf --target log # chỉ một số mô hình
  Tên mô hình: dummy linear ridge lasso knn svr mlp tree rf xgb lgbm
  --target: raw | log | both (mặc định both).
  -> report/cv_results.csv, cv_fold_metrics.csv, figures/09-10_*.png,
     cv_oof_predictions.csv (chỉ lưu local). Bảng kết quả được in dạng Markdown.
  Thời gian: vài phút (SVR và MLP chậm nhất).

Bước 6 - Tinh chỉnh siêu tham số (tùy chọn)
    python -m src.train --tune rf xgb lgbm            # 20 tổ hợp mỗi mô hình
    python -m src.train --tune xgb --n-iter 40        # đổi số tổ hợp
  -> RandomizedSearchCV trên đúng 5 fold cố định, chấm bằng MAE theo Euro.
     Kết quả được GỘP vào report/tuning_results.json (không ghi đè mô hình khác).
  Thời gian: 10-20 phút.

Bước 7 - Fit mô hình cuối trên toàn bộ tập train
    python -m src.train --fit-final xgb --target log  # mô hình cuối -> models/xgb_log.joblib
    python -m src.train --fit-final rf  --target log  # Random Forest -> models/rf_log.joblib

Bước 8 - Giải thích mô hình bằng SHAP (chỉ dùng tập train)
    python -m src.evaluate --shap
      -> figures/11_shap_summary.png, 12_shap_importance.png, report/shap_importance.csv
    python -m src.evaluate --model models/rf_log.joblib --out-dir report/rf --shap
      -> SHAP của Random Forest trong report/rf/ (chậm hơn, vài phút)

Bước 9 - Đánh giá trên tập test
    python -m src.evaluate
      -> report/test_metrics.json, test_predictions.csv, top10_errors.csv,
         figures/13_test_pred_vs_true.png
    python -m src.evaluate --model models/rf_log.joblib --out-dir report/rf
      -> kết quả của Random Forest trong report/rf/
  Tập test chỉ dùng để đánh giá cuối, không dùng để chọn mô hình. Nếu đã có
  test_metrics.json, lệnh sẽ TỪ CHỐI chạy lại. Không dùng --force.

Bước 10 - Dự đoán: xem mục 6.

EDA (tùy chọn, đã có sẵn kết quả):
    jupyter nbconvert --to notebook --execute --inplace notebooks/01_eda_and_data_audit.ipynb
  -> report/figures/01-08_*.png; nhận định trong docs/DATA_INSIGHTS.md

Thí nghiệm bổ sung khi chuẩn bị bảo vệ (tùy chọn, 15-20 phút, chỉ dùng CV trên train):
    Linux/macOS:  PYTHONPATH=. python -W ignore notebooks/defense_experiments.py
    Windows:      $env:PYTHONPATH="."; python -W ignore notebooks/defense_experiments.py
  -> kết quả trong report/defense_experiments.md

Kiểm thử tự động:
    pytest -q          # 45 test: đặc trưng, scraper, train/evaluate, CLI dự đoán


6. CHỨC NĂNG DỰ ĐOÁN (CLI) VÀ CÁCH SỬ DỤNG
------------------------------------------
Cần có models/xgb_log.joblib (bước 7). Xem tất cả tùy chọn bằng:
    python -m src.predict --help

a) Dự đoán cầu thủ có sẵn trong dữ liệu
    python -m src.predict --player-id 326330 411975
  Ví dụ kết quả:
    player_id            name    club_name  predicted_M  actual_M split
       326330 Frenkie de Jong FC Barcelona        23.14     25.00  test
       411975    Jules Koundé FC Barcelona        43.47     55.00  test

b) Dự đoán "nếu như" với thông số tự chọn (--set)
  Cách hoạt động:
    1. lấy hồ sơ THÔ của một cầu thủ có sẵn làm mẫu;
    2. sửa các cột theo dạng COT=GIA_TRI;
    3. hệ thống tự tính lại toàn bộ đặc trưng (tuổi, per-90, thứ hạng...);
    4. dự đoán.
    python -m src.predict --player-id 326330 --set date_of_birth=2004-05-12 goals_2627=8 assists_2627=6
    -> 35,85 tr€ (hồ sơ gốc: 23,14 tr€). Cột split = custom.
  Chuyển cầu thủ sang giải/CLB khác: sửa thông số CLB, không sửa ID:
    python -m src.predict --player-id 326330 --set league_code=GB1 club_league_rank=2 club_points=35 club_matches_played=15
  Các cột hay dùng (tên theo data/raw/raw_players.csv):
    - ngày tháng: date_of_birth (để đổi tuổi), contract_expiry_date, joined_date;
    - CLB và giải: league_code, club_league_rank, club_points, club_matches_played;
    - cá nhân: position, foot, nationality, height_cm, is_on_loan;
    - thi đấu: appearances_2627, minutes_played_2627, goals_2627, assists_2627
      (tương tự cho mùa _2526).
  Báo lỗi khi:
    - sửa cột không được mô hình dùng (age, club_id, club_name, name...);
    - sửa nhãn market_value_*;
    - nhập chữ vào cột số.

c) Dự đoán từ file CSV
    python -m src.predict --input-csv cau_thu_moi.csv --output-csv du_doan.csv
  File phải có cột player_id và đủ 41 cột đặc trưng như features_players.csv.

Tùy chọn chung:
  --model models/rf_log.joblib   dùng Random Forest thay cho XGBoost
  --output-csv <file>            ghi kết quả ra CSV

Đọc kết quả: đơn vị là triệu €. Cột split cho biết:
  train   cầu thủ mô hình đã học (in-sample), KHÔNG phản ánh độ chính xác;
  test    cầu thủ mô hình chưa thấy;
  new     cầu thủ ngoài dữ liệu;
  custom  hồ sơ đã sửa bằng --set (actual_M là giá thật của cầu thủ mẫu trước khi sửa).

Các cột ID có được dùng làm đặc trưng không? KHÔNG.
  - player_id, club_id, club_name chỉ là nhãn, con số không mang nghĩa.
  - Nếu đưa CLB vào dạng one-hot thì có ~95 cột, mỗi CLB chỉ ~27 cầu thủ: mô hình dễ
    học thuộc và không dùng được cho CLB mới.
  - CLB được mô tả bằng các thuộc tính đo được:
      rank_pct                     thứ hạng trên bảng xếp hạng
      club_ppm                     điểm mỗi trận
      minutes_per_club_match_2627  mức được trọng dụng ở CLB
      league_code                  giải đấu (biến phân loại 5 giá trị, không phải ID)
  - ColumnTransformer(remainder="drop") tự bỏ mọi cột ngoài danh sách đặc trưng.
  - player_id chỉ dùng để tra cứu hoặc chọn cầu thủ mẫu. Trong CSV đầu vào, nó chỉ
    là nhãn dòng, ghi gì cũng được (ví dụ new_1).

Giới hạn: dự đoán "nếu như" chỉ đáng tin khi hồ sơ sau khi sửa vẫn giống cầu thủ
thật. Ví dụ cầu thủ 18 tuổi đá chính ở Barcelona gần như không có trong dữ liệu
train, nên với hồ sơ như vậy mô hình phải ngoại suy.


7. NOTEBOOK TỔNG HỢP
--------------------
notebooks/02_pipeline_end_to_end.ipynb gom toàn bộ quy trình vào một chỗ để trình
bày: dữ liệu -> CV -> tinh chỉnh -> mô hình cuối -> SHAP -> test -> dự đoán "nếu như"
(có đường cong giá theo tuổi).
  - Notebook chỉ gọi lại code trong src/, không chép logic.
  - RUN_HEAVY = False (mặc định): đọc kết quả đã lưu, chạy hết trong ~10 giây.
    Tự fit mô hình nếu models/ chưa có.
  - RUN_HEAVY = True: chạy lại CV, tinh chỉnh, SHAP (vài chục phút).
  - Notebook không bao giờ đánh giá lại tập test, chỉ đọc test_metrics.json.
Cách mở: jupyter lab notebooks/02_pipeline_end_to_end.ipynb, chọn kernel của .venv,
rồi Run All.


8. LƯU Ý QUAN TRỌNG VÀ XỬ LÝ LỖI THƯỜNG GẶP
-------------------------------------------
  Lỗi / tình huống                               Cách xử lý
  ModuleNotFoundError: No module named 'src'     Chạy từ thư mục gốc, dạng python -m src.<module>
  "Không thấy mô hình models/xgb_log.joblib"      Chạy bước 7 (--fit-final)
  evaluate báo đã có test_metrics.json           Đúng thiết kế: tập test bị khóa, không dùng --force
  'python' không được nhận diện (Linux)          Dùng python3, hoặc kích hoạt .venv trước
  pytest bỏ qua (skip) test_predict              Chưa có mô hình: chạy bước 7
  Lỡ chạy validate_raw                           git checkout -- data/raw/qa_spotcheck_30.csv
  scraper báo thiếu trang                        Cần kho HTML data/raw/tm_html/; thêm --allow-incomplete
  Tiếng Việt lỗi font trong hình                 Không ảnh hưởng kết quả; cài font DejaVu Sans

Hằng số và đường dẫn: src/config.py.
Đặc tả cột và quy tắc chống rò rỉ: docs/DATA_STANDARDS.md, docs/DATA_DICTIONARY.md.


9. CẤU TRÚC THƯ MỤC VÀ MÃ NGUỒN
-------------------------------
9.1 Thư mục
  data/raw/            raw_players.csv (2625 x 46, không sửa tay), metadata.json (SHA-256),
                       qa_spotcheck_30.csv (QA thủ công 30/30)
  data/processed/      features_players.csv, splits/ (train_idx, test_idx, cv_folds)
  src/                 mã nguồn pipeline (mô tả ở mục 9.2)
  models/              mô hình .joblib (tạo bằng bước 7, không lưu trong git)
  notebooks/           01_eda_and_data_audit.ipynb (EDA, hình 01-08),
                       02_pipeline_end_to_end.ipynb (tổng hợp), defense_experiments.py
  report/              BaoCao_IT3190.pdf/.docx, cv_results.csv, tuning_results.json,
                       test_metrics.json, top10_errors.csv, shap_importance.csv,
                       error_analysis.md, defense_experiments.md, figures/ (hình 01-13),
                       rf/ (kết quả của Random Forest)
  docs/                DATA_STANDARDS, DATA_DICTIONARY, DATA_INSIGHTS,
                       ISSUES_AND_SOLUTIONS (khó khăn và cách giải quyết), HANDOFF_GUIDE
  tests/               kiểm thử pytest
  requirements.txt     danh sách gói phần mềm

9.2 Các lớp và phương thức chính
- src/config.py:
  Chứa:
    + RANDOM_SEED = 42;
    + mã giải đấu (ACTIVE_LEAGUES = GB1, ES1, L1, IT1, FR1; NL1/PO1 có trong
      LEAGUES nhưng bị loại);
    + đường dẫn dữ liệu, báo cáo, mô hình;
    + ngưỡng kiểm định chất lượng (QA_THRESHOLDS);
    + danh sách cột cấm rò rỉ (FORBIDDEN_LEAKY_COLUMNS).

- src/scraper.py -> Lớp TransfermarktScraper
  Đọc kho HTML lưu sẵn, không crawl trực tiếp vì Transfermarkt chặn truy cập tự động.
  + index_html_archive(), load_html(): lập chỉ mục kho HTML và nạp từng trang.
  + generate_standings_urls(), generate_club_urls(), get_missing_report():
    danh sách trang cần lưu và báo cáo trang còn thiếu.
  + parse_league_table(): giai đoạn 1, bảng xếp hạng (club_id, hạng, điểm, số trận).
  + parse_club_squad(): giai đoạn 2, đội hình 2026/27, hồ sơ cá nhân, giá trị thị trường.
  + parse_club_performance(): giai đoạn 3, chỉ số thi đấu 2026/27 và 2025/26.
  + merge_all_sources(), run(): gộp cầu thủ chơi cho nhiều CLB, hợp nhất 46 cột
    -> raw_players.csv.

- src/validate_raw.py -> Lớp RawDataValidator
  + check_schema_and_duplicates(): kiểm tra cột bắt buộc và trùng player_id.
  + check_completeness(): kiểm tra tỷ lệ thiếu theo ngưỡng.
  + check_value_ranges(): kiểm tra miền giá trị hợp lệ (tuổi, chiều cao, số phút).
  + generate_spotcheck_sample(): xuất 30 cầu thủ phân tầng để QA thủ công.
  + write_metadata(): ghi SHA-256 và thống kê vào metadata.json.

- src/features.py -> Lớp PlayerFeatureEngineer
  + clean_and_filter_target(): giữ nguyên raw, loại dòng thiếu nhãn khi tạo processed.
  + add_temporal_features(): tuổi chính xác, age_sq, số năm hợp đồng còn lại, thời
    gian ở CLB, cờ contract_missing.
  + add_performance_rates(): chỉ số per-90, tỷ lệ đá chính (xử lý cầu thủ 0 phút
    bằng cờ has_played_*).
  + add_contextual_features(): nhóm vị trí (GK/DEF/MID/FWD), rank_pct, club_ppm,
    cờ quốc tịch phụ.
  + verify_no_leakage(): kiểm tra không còn cột rò rỉ.
  + transform(): chạy toàn bộ chuỗi trên.
  Đầu ra: 30 đặc trưng số + 6 cờ 0/1 + 5 đặc trưng phân loại.

- src/preprocessing.py -> Lớp DatasetSplitter và ValuationPreprocessor
  + DatasetSplitter.split_and_save(): chia 80/20 phân tầng theo mức giá và 5-fold CV
    cố định.
  + load_splits(): nạp train/test/fold từ splits/.
  + ValuationPreprocessor.build_pipeline(): ColumnTransformer gồm:
      số:         điền trung vị + chuẩn hóa;
      phân loại:  điền mode + OneHotEncoder(min_frequency=20);
      cờ:         giữ nguyên.
    Chỉ fit trên train / fold train (chống rò rỉ).

- src/train.py
  Thang mô hình: Dummy, Linear/Ridge/Lasso, KNN, SVR, DecisionTree, Random Forest,
  MLP (chương trình môn học) và XGBoost, LightGBM (đề xuất thêm).
  + MODEL_SPECS: bảng cấu hình mô hình (hàm tạo, có chuẩn hóa X không, có chuẩn hóa
    y không).
  + build_model(): Pipeline(ValuationPreprocessor + mô hình). Khi học trên log1p(y)
    thì bọc bằng TransformedTargetRegressor, nên predict() luôn trả về Euro.
  + run_cv_ladder(): 5-fold CV cố định trên train; trả metric từng fold, bảng tổng
    hợp và dự đoán out-of-fold.
  + PARAM_SPACES, tune_model(): RandomizedSearchCV trên đúng 5 fold cố định
    (rf, xgb, lgbm).
  + fit_final(): fit trên toàn bộ train, lưu models/<tên>_<raw|log>.joblib.
  Mô hình cuối: xgb học trên log1p(y). Mô hình tốt nhất trong chương trình: rf.

- src/evaluate.py
  + compute_regression_metrics(): MAE, RMSE, MAPE, R² theo Euro thực.
  + shap_importance(), plot_shap(): SHAP (TreeExplainer) trên train, gộp one-hot về
    cột gốc.
  + predict_frame(), top_errors(): dự đoán, sai số từng cầu thủ, Top-k theo sai số
    tuyệt đối / %.
  + evaluate_on_test(): đánh giá tập test; từ chối chạy lại nếu đã có
    test_metrics.json.
  + main(): tham số --model, --shap, --out-dir (thư mục kết quả riêng, ví dụ report/rf).

- src/predict.py
  + build_arg_parser(): tham số --player-id / --input-csv / --set / --model / --output-csv.
  + predict_players(): kiểm tra đủ cột đặc trưng, trả dự đoán theo Euro.
  + apply_overrides(): sửa cột thô theo COT=GIA_TRI rồi tính lại đặc trưng bằng
    PlayerFeatureEngineer (dự đoán "nếu như").
  + main(): in bảng (triệu €) kèm cột split (train / test / new / custom).


10. QUY TẮC CHỐNG RÒ RỈ DỮ LIỆU
-------------------------------
1. Không sửa tay data/raw/raw_players.csv. Mọi biến đổi làm bằng code, ghi ra
   data/processed/.
2. Chia trước khi fit: điền khuyết, chuẩn hóa, mã hóa nằm trong sklearn Pipeline /
   ColumnTransformer và chỉ fit trên train (hoặc fold train).
3. Dùng chung các tập chia cố định trong data/processed/splits/, không tự chia lại.
   Tập test chỉ dùng để đánh giá cuối.
4. Cấm các cột rò rỉ (FORBIDDEN_LEAKY_COLUMNS) và mọi cột dẫn xuất từ
   market_value_eur.
5. Học trên log1p(y) thì đổi ngược bằng expm1 trước khi tính MAE/RMSE/MAPE/R²
   (TransformedTargetRegressor tự làm việc này).
Cộng tác nhóm: nhánh develop/<tên>, gộp vào main qua Pull Request
(xem docs/HANDOFF_GUIDE.md).


11. NGUỒN DỮ LIỆU VÀ THƯ VIỆN BÊN THỨ BA
----------------------------------------
- Dữ liệu: Transfermarkt (https://www.transfermarkt.com), tự thu thập phục vụ mục
  đích học thuật.
- Thư viện: pandas, numpy, scipy, scikit-learn, xgboost, lightgbm, shap, matplotlib,
  seaborn, beautifulsoup4, lxml, requests, tqdm, joblib, PyYAML, jupyterlab, pytest
  (phiên bản ở mục 2).
================================================================================
