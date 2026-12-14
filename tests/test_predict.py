"""Kiểm thử CLI dự đoán (src/predict.py). Cần models/xgb_log.joblib (python -m src.train --fit-final xgb --target log)."""

from pathlib import Path
import sys

import joblib
import numpy as np
import pandas as pd
import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.config import FEATURES_PLAYERS_CSV, FINAL_MODEL_PATH, SPLITS_DIR  # noqa: E402
from src.predict import main, predict_players  # noqa: E402

pytestmark = pytest.mark.skipif(not FINAL_MODEL_PATH.exists(), reason="Chưa fit mô hình cuối.")


@pytest.fixture(scope="module")
def feats():
    return pd.read_csv(FEATURES_PLAYERS_CSV, dtype={"player_id": str})


def test_predict_missing_columns(feats):
    with pytest.raises(ValueError, match="age_exact"):
        predict_players(joblib.load(FINAL_MODEL_PATH), feats.drop(columns="age_exact").head(3))


def test_predict_by_id(feats, capsys, tmp_path):
    test_id = pd.read_csv(SPLITS_DIR / "test_idx.csv", dtype=str)["player_id"].iloc[0]
    ids = [feats["player_id"].iloc[0], test_id]
    out = tmp_path / "pred.csv"
    main(["--player-id", *ids, "--output-csv", str(out)])
    res = pd.read_csv(out, dtype={"player_id": str})
    assert list(res["player_id"]) == ids
    assert np.isfinite(res["predicted_value_eur"]).all() and (res["predicted_value_eur"] > 0).all()
    assert list(res["split"]) == ["train" if ids[0] != test_id else "test", "test"]


def test_predict_unknown_id(capsys):
    with pytest.raises(SystemExit) as exc:
        main(["--player-id", "0"])
    assert exc.value.code != 0 and "0" in capsys.readouterr().err


def test_predict_missing_model(capsys, tmp_path):
    with pytest.raises(SystemExit):
        main(["--model", str(tmp_path / "none.joblib"), "--player-id", "1"])
    assert "--fit-final" in capsys.readouterr().err


def test_predict_what_if_set(tmp_path):
    """--set sửa hồ sơ thô rồi tính lại đặc trưng: già đi 8 tuổi thì giá dự đoán phải giảm."""
    pid = "326330"
    base, aged = tmp_path / "base.csv", tmp_path / "aged.csv"
    main(["--player-id", pid, "--output-csv", str(base)])
    main(["--player-id", pid, "--set", "date_of_birth=1989-05-12", "--output-csv", str(aged)])
    b, a = pd.read_csv(base), pd.read_csv(aged)
    assert a["split"].iloc[0] == "custom"
    assert a["predicted_value_eur"].iloc[0] < b["predicted_value_eur"].iloc[0]


@pytest.mark.parametrize("bad", ["age=30", "khong_co_cot=1", "goals_2627=abc", "market_value_eur=1"])
def test_predict_what_if_invalid(bad, capsys):
    with pytest.raises(SystemExit) as exc:
        main(["--player-id", "326330", "--set", bad])
    assert exc.value.code != 0 and bad.split("=")[0] in capsys.readouterr().err
