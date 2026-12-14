================================================================================
DO AN MON HOC IT3190 - NHAP MON HOC MAY VA KHAI PHA DU LIEU
De tai: Dinh gia Thi truong Cau thu Bong da (Football Player Market Valuation)
================================================================================

1. GIOI THIEU BAI TOAN
----------------------
He thong du doan gia tri thi truong cua cau thu bong da (don vi: Euro) dua
tren ho so ca nhan, thong tin hop dong, vi tri thi dau, suc manh cau lac bo
(thu hang va diem so tai giai VDQG) va thanh tich thi dau trong hai mua giai
2025/26 (da hoan thanh) va 2026/27 (tinh den thoi diem hien tai).

2. YEU CAU MOI TRUONG & CAI DAT GOI PHAN MEM
--------------------------------------------
- Python >= 3.10
- Thu vien chinh (xem chi tiet trong requirements.txt):
  pandas, numpy, scipy, scikit-learn, matplotlib, seaborn, jupyterlab,
  beautifulsoup4, lxml, requests, tqdm, xgboost, lightgbm, shap, joblib, pytest.

Cach cai dat (Windows PowerShell):
  python -m venv .venv
  .\.venv\Scripts\Activate.ps1
  pip install -r requirements.txt

Cach cai dat (Linux / macOS):
  python3 -m venv .venv
  source .venv/bin/activate
  pip install -r requirements.txt

3. CAU TRUC MA NGUON (CAC LOP VA PHUONG THUC CHINH)
---------------------------------------------------
- src/config.py:
  Chua hang so RANDOM_SEED=42, ma giai dau: dang dung 5 giai Top-5 (ACTIVE_LEAGUES =
  GB1, ES1, L1, IT1, FR1; NL1/PO1 co trong LEAGUES nhung bi loai vi gioi han thoi gian),
  duong dan du lieu/bao cao/mo hinh va nguong kiem dinh CHAT LUONG (QA_THRESHOLDS).

- src/scraper.py -> Lop TransfermarktScraper (doc kho HTML Transfermarkt luu san, khong crawl truc tiep
  vi Transfermarkt chan truy cap tu dong bang WAF):
  + index_html_archive(), load_html(): Lap chi muc kho HTML (data/raw/tm_html/) va nap tung trang.
  + generate_standings_urls(), generate_club_urls(), get_missing_report(): Danh sach trang can luu
    va bao cao trang con thieu.
  + parse_league_table(): Giai doan 1 - bang xep hang (club_id, hang, diem, so tran).
  + parse_club_squad(): Giai doan 2 - doi hinh 2026/27, ho so ca nhan, gia tri thi truong.
  + parse_club_performance(): Giai doan 3 - chi so thi dau cap CLB cho 2026/27 va 2025/26.
  + merge_all_sources(), run(): Gop cau thu choi cho nhieu CLB, hop nhat 46 cot -> raw_players.csv.

- src/validate_raw.py -> Lop RawDataValidator:
  + check_schema_and_duplicates(): Kiem tra cot bat buoc va trung lap player_id.
  + check_completeness(): Kiem tra ty le thieu du lieu theo nguong.
  + check_value_ranges(): Kiem tra mien gia tri hop le (tuoi, chieu cao, so phut).
  + generate_spotcheck_sample(): Xuat 30 cau thu phan tang de QA thu cong.
  + write_metadata(): Ghi SHA-256 va thong ke crawl vao metadata.json.

- src/features.py -> Lop PlayerFeatureEngineer:
  + clean_and_filter_target(): Giu nguyen raw, loai bo dong thieu target khi tao processed.
  + add_temporal_features(): Tinh tuoi chinh xac, age_sq, so nam hop dong con lai.
  + add_performance_rates(): Tinh chi so per-90 (xu ly cau thu 0 phut + co has_played_*).
  + add_contextual_features(): Nhom vi tri (GK/DEF/MID/FWD), thu hang CLB, co Top-5.
  + verify_no_leakage(): Kiem tra loai bo hoan toan dac trung gay ro ri.

- src/preprocessing.py -> Lop DatasetSplitter & ValuationPreprocessor:
  + DatasetSplitter.split_and_save(): Chia 80/20 phan tang va 5-fold CV co dinh.
  + ValuationPreprocessor.build_pipeline(): Dong goi ColumnTransformer (chong ro ri).

- src/train.py:
  Huan luyen thang mo hinh (Dummy, Linear/Ridge/Lasso, KNN, SVR, DecisionTree/RF, MLP,
  XGBoost, LightGBM) tren cung tap CV va thuc nghiem raw y vs log1p(y).
  + MODEL_SPECS: bang cau hinh mo hinh (ham tao, chuan hoa X?, chuan hoa y?).
  + build_model(): Pipeline(ValuationPreprocessor + mo hinh); hoc tren log1p(y) qua
    TransformedTargetRegressor nen predict() luon tra ve Euro.
  + run_cv_ladder(): 5-fold CV co dinh tren tap train, tra fold_metrics/summary/oof.
  + PARAM_SPACES, tune_model(): RandomizedSearchCV tren dung 5 fold co dinh (xgb, lgbm).
  + fit_final(): fit tren toan bo train, luu models/<ten>_<raw|log>.joblib.
  Mo hinh cuoi: xgb hoc tren log1p(y) (models/xgb_log.joblib).

- src/evaluate.py:
  + compute_regression_metrics(): MAE, RMSE, MAPE, R^2 theo Euro thuc.
  + shap_importance(), plot_shap(): SHAP (TreeExplainer) tren tap train, gop one-hot ve cot goc.
  + predict_frame(), top_errors(): du doan + sai so tung cau thu, Top-k theo sai so tuyet doi / %.
  + evaluate_on_test(): danh gia tap test MOT LAN (tu choi chay lai neu da co test_metrics.json).

- src/predict.py:
  + build_arg_parser(): tham so --player-id / --input-csv / --model / --output-csv.
  + predict_players(): kiem tra du cot dac trung, tra du doan theo Euro.
  + main(): in bang (trieu EUR) kem cot split (train = in-sample, test, new).

4. HUONG DAN CHAY TUNG BUOC
---------------------------
Buoc 1 - Thu thap du lieu tho:
  python -m src.scraper
  # Tai lap dung raw_players.csv hien tai (kho HTML luu 12/12, thieu trang doi hinh Paris FC):
  python -m src.scraper --allow-incomplete --snapshot-at 2026-12-12T07:58:57.048702+00:00

Buoc 2 - Kiem dinh du lieu tho & tao danh sach QA 30 cau thu:
  python -m src.validate_raw

Buoc 3 - Tao dac trung & chia tap train/test/CV co dinh:
  python -m src.features
  python -m src.preprocessing

Buoc 4 - Huan luyen thang mo hinh tren 5-fold CV (chi dung tap train):
  python -m src.train                                # tat ca mo hinh, ca raw va log1p(y)
  python -m src.train --models ridge lgbm --target log
  python -m src.train --fit-final xgb --target log   # luu mo hinh vao models/
  -> report/cv_results.csv, report/cv_fold_metrics.csv, report/figures/09-10_*.png
  -> report/cv_oof_predictions.csv (chi luu local)
  Kiem thu: pytest -q tests/

  Tinh chinh sieu tham so: python -m src.train --tune xgb lgbm   -> report/tuning_results.json

Buoc 5 - EDA (tuy chon, da co san ket qua):
  jupyter nbconvert --to notebook --execute --inplace notebooks/01_eda_and_data_audit.ipynb
  -> report/figures/01-08_*.png, so lieu trong docs/DATA_INSIGHTS.md

Buoc 6 - Giai thich & danh gia mo hinh cuoi:
  python -m src.evaluate --shap      # SHAP tren train -> figures/11-12, report/shap_importance.csv
  python -m src.evaluate             # tap test MOT LAN -> report/test_metrics.json, top10_errors.csv,
                                     #   test_predictions.csv, figures/13 (chay lai bi tu choi)

Buoc 7 - Chay thu nghiem du doan (Demo CLI):
  python -m src.predict --player-id 326330 411975
  python -m src.predict --input-csv <file cung dinh dang features_players.csv> --output-csv du_doan.csv
  python -m src.predict --help

5. TRICH DAN NGUON DU LIEU & THU VIEN
-------------------------------------
- Du lieu: Thu thap tu Transfermarkt (https://www.transfermarkt.com).
- Thu vien: scikit-learn, pandas, numpy, scipy, matplotlib, seaborn,
  beautifulsoup4, requests, lxml, xgboost, lightgbm, shap, joblib.
================================================================================
