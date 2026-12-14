"""Cấu hình tập trung cho toàn bộ pipeline thu thập, xử lý và huấn luyện (IT3190)."""

from pathlib import Path
from typing import Any, Dict, Tuple

# Đường dẫn gốc dự án
PROJECT_ROOT: Path = Path(__file__).resolve().parent.parent

# Thư mục dữ liệu và báo cáo
DATA_DIR: Path = PROJECT_ROOT / "data"
DATA_RAW_DIR: Path = DATA_DIR / "raw"
TM_HTML_DIR: Path = DATA_RAW_DIR / "tm_html"
CHECKPOINT_DIR: Path = DATA_RAW_DIR / "checkpoints"
TM_MANIFEST_JSON: Path = CHECKPOINT_DIR / "tm_html_manifest.json"
DATA_PROCESSED_DIR: Path = DATA_DIR / "processed"
SPLITS_DIR: Path = DATA_PROCESSED_DIR / "splits"
REPORT_DIR: Path = PROJECT_ROOT / "report"
FIGURES_DIR: Path = REPORT_DIR / "figures"
MODELS_DIR: Path = PROJECT_ROOT / "models"  # gitignored: tạo lại bằng `python -m src.train --fit-final`

# Đường dẫn các tệp chuẩn đầu ra
RAW_PLAYERS_CSV: Path = DATA_RAW_DIR / "raw_players.csv"
RAW_METADATA_JSON: Path = DATA_RAW_DIR / "metadata.json"
QA_SPOTCHECK_CSV: Path = DATA_RAW_DIR / "qa_spotcheck_30.csv"
FEATURES_PLAYERS_CSV: Path = DATA_PROCESSED_DIR / "features_players.csv"
LOAN_STATUS_CSV: Path = DATA_PROCESSED_DIR / "loan_status.csv"  # cờ is_on_loan đã sửa (nhánh exp/loan-fix-b)
CV_RESULTS_CSV: Path = REPORT_DIR / "cv_results.csv"
CV_FOLD_METRICS_CSV: Path = REPORT_DIR / "cv_fold_metrics.csv"
TEST_METRICS_JSON: Path = REPORT_DIR / "test_metrics.json"  # tồn tại = tập test đã dùng (khóa chạy lại)
TEST_PREDICTIONS_CSV: Path = REPORT_DIR / "test_predictions.csv"
TOP_ERRORS_CSV: Path = REPORT_DIR / "top10_errors.csv"
SHAP_IMPORTANCE_CSV: Path = REPORT_DIR / "shap_importance.csv"
FINAL_MODEL_PATH: Path = MODELS_DIR / "xgb_log.joblib"  # mô hình chốt ở P4 (xem ISSUES_AND_SOLUTIONS)
TUNING_RESULTS_JSON: Path = REPORT_DIR / "tuning_results.json"
CV_OOF_PREDICTIONS_CSV: Path = REPORT_DIR / "cv_oof_predictions.csv"  # gitignored, chỉ lưu local

# Hằng số tái lập và mùa giải
RANDOM_SEED: int = 42
CURRENT_SEASON: int = 2026  # Mùa 2026/27
PREV_SEASON: int = 2025     # Mùa 2025/26

# Cấu hình 7 giải VĐQG châu Âu trên Transfermarkt
TRANSFERMARKT_BASE_URL: str = "https://www.transfermarkt.com"

# 5 giải đấu Top-5 châu Âu đang kích hoạt cho Sprint 1 (Kiến trúc 3: kho HTML thô)
ACTIVE_LEAGUES: Tuple[str, ...] = ("GB1", "ES1", "L1", "IT1", "FR1")

# Số đội mỗi giải mùa 2026/27 (dùng chuẩn hóa thứ hạng; không suy từ dữ liệu vì FR1 thiếu Paris FC)
LEAGUE_N_CLUBS: Dict[str, int] = {"GB1": 20, "ES1": 20, "L1": 18, "IT1": 20, "FR1": 18}

LEAGUES: Dict[str, Dict[str, Any]] = {
    "GB1": {
        "name": "Premier League",
        "country": "England",
        "slug": "premier-league",
        "tier": 1,
        "is_top5": True,
    },
    "ES1": {
        "name": "LaLiga",
        "country": "Spain",
        "slug": "laliga",
        "tier": 1,
        "is_top5": True,
    },
    "L1": {
        "name": "Bundesliga",
        "country": "Germany",
        "slug": "bundesliga",
        "tier": 1,
        "is_top5": True,
    },
    "IT1": {
        "name": "Serie A",
        "country": "Italy",
        "slug": "serie-a",
        "tier": 1,
        "is_top5": True,
    },
    "FR1": {
        "name": "Ligue 1",
        "country": "France",
        "slug": "ligue-1",
        "tier": 1,
        "is_top5": True,
    },
    "NL1": {
        "name": "Eredivisie",
        "country": "Netherlands",
        "slug": "eredivisie",
        "tier": 2,
        "is_top5": False,
    },
    "PO1": {
        "name": "Liga Portugal",
        "country": "Portugal",
        "slug": "liga-portugal",
        "tier": 2,
        "is_top5": False,
    },
}

# Tham số gửi HTTP lịch sự tới Transfermarkt
HTTP_HEADERS: Dict[str, str] = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}
REQUEST_DELAY_RANGE: Tuple[float, float] = (2.0, 5.0)
REQUEST_TIMEOUT_SEC: int = 20
MAX_RETRIES: int = 3
RETRY_BACKOFF_BASE: float = 2.0

# Ngưỡng kiểm định chất lượng dữ liệu thô (Cổng Ngày 1)
QA_THRESHOLDS: Dict[str, Any] = {
    # Điều chỉnh từ 3000 (7 giải) xuống 2200 cho Top-5 giải châu Âu (Kiến trúc 3)
    "min_players": 2200,
    "min_target_non_null_rate": 0.92,
    "min_core_non_null_rate": 0.95,
    "age_range": (15, 45),
    "height_cm_range": (150, 220),
    "spotcheck_size": 30,
}

# Các cột bắt buộc ở tầng dữ liệu thô
CORE_PROFILE_COLUMNS = (
    "player_id",
    "player_url",
    "name",
    "position",
    "age",
    "club_id",
    "club_name",
    "league_code",
    "league_name",
)

# Các cột tuyệt đối cấm đưa vào mô hình vì gây rò rỉ dữ liệu
FORBIDDEN_LEAKY_COLUMNS = (
    "market_value_raw",
    "last_transfer_fee",
    "club_squad_value",
    "player_url",
    "scraped_at",
)
