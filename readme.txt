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
  8. Cấu trúc thư mục và mã nguồn
  9. Nguồn dữ liệu và thư viện bên thứ ba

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


8. CẤU TRÚC THƯ MỤC VÀ MÃ NGUỒN
-------------------------------
  data/raw/            dữ liệu thô cố định (raw_players.csv), metadata.json, mẫu QA 30 cầu thủ
  data/processed/      đặc trưng (features_players.csv) và các tập chia cố định (splits/)
  src/                 mã nguồn pipeline:
    config.py          hằng số, đường dẫn, RANDOM_SEED = 42, danh sách cột cấm rò rỉ
    scraper.py         TransfermarktScraper: trích xuất kho HTML -> raw_players.csv
    validate_raw.py    RawDataValidator: kiểm định dữ liệu thô
    features.py        PlayerFeatureEngineer: làm sạch, tạo đặc trưng
    preprocessing.py   DatasetSplitter (chia tập), ValuationPreprocessor (Pipeline tiền xử lý)
    train.py           CV các mô hình, tinh chỉnh, fit mô hình cuối
    evaluate.py        metric theo Euro, SHAP, đánh giá test, Top-10 lỗi
    predict.py         CLI dự đoán
  models/              mô hình .joblib (tạo bằng bước 7)
  notebooks/           EDA (01), notebook tổng hợp (02), thí nghiệm bổ sung
  report/              báo cáo PDF/Word, kết quả CV, tinh chỉnh, test, SHAP, hình (figures/), rf/
  docs/                chuẩn dữ liệu, từ điển dữ liệu, nhật ký khó khăn và cách giải quyết
  tests/               kiểm thử pytest
Mô tả chi tiết các lớp và phương thức: báo cáo, mục 6.


9. NGUỒN DỮ LIỆU VÀ THƯ VIỆN BÊN THỨ BA
---------------------------------------
- Dữ liệu: Transfermarkt (https://www.transfermarkt.com), tự thu thập phục vụ mục
  đích học thuật.
- Thư viện: pandas, numpy, scipy, scikit-learn, xgboost, lightgbm, shap, matplotlib,
  seaborn, beautifulsoup4, lxml, requests, tqdm, joblib, PyYAML, jupyterlab, pytest
  (phiên bản ở mục 2).
================================================================================
