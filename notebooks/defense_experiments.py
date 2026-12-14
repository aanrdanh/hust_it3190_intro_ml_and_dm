"""Các thí nghiệm phụ chuẩn bị bảo vệ (14/12/2026) — kết quả ghi trong report/defense_experiments.md.

CHỈ dùng tập train + 5 fold cố định (không chạm test). Không thay đổi mô hình đã chốt.
Chạy từ gốc repo:  PYTHONPATH=. python -W ignore notebooks/defense_experiments.py [tên_mục ...]
Mục: age corr flagscale flags onehot overlap contract local curve camefrom (mặc định: tất cả; khoảng 15–20 phút).
"""

import glob
import re
import sys

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer, TransformedTargetRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import OrdinalEncoder, StandardScaler

from src.config import RAW_PLAYERS_CSV, TM_HTML_DIR
from src.features import CATEGORICAL_FEATURES as CAT, FLAG_FEATURES as FLAG, NUMERIC_FEATURES as NUM, TARGET_COL
from src.preprocessing import ValuationPreprocessor
from src.train import MODEL_SPECS, _load_train

TRAIN, CV = _load_train()
Y = TRAIN[TARGET_COL].to_numpy(float)
M = 1e6
C = "contract_years_left"


def make(name, num=NUM, cat=CAT, flags=FLAG, scale_flags=False, ordinal=False):
    """Giống build_model(name, log) nhưng cho phép đổi danh sách cột / cách mã hóa."""
    est_fn, scale, scale_t = MODEL_SPECS[name]
    if ordinal:
        pre = ColumnTransformer([
            ("num", make_pipeline(SimpleImputer(strategy="median"), StandardScaler()), num),
            ("cat", make_pipeline(SimpleImputer(strategy="most_frequent"),
                                  OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1)), cat),
            ("flag", "passthrough", flags)])
    elif scale_flags:
        pre = ValuationPreprocessor(num + flags, cat, []).build_pipeline(scale)
    else:
        pre = ValuationPreprocessor(num, cat, flags).build_pipeline(scale)
    est = est_fn()
    if scale_t:
        est = TransformedTargetRegressor(regressor=est, transformer=StandardScaler())
    return TransformedTargetRegressor(Pipeline([("pre", pre), ("model", est)]), func=np.log1p, inverse_func=np.expm1)


def oof(builder, data=None, prep=None):
    """Dự đoán ngoài fold. prep(tr, va) -> (tr, va) để biến đổi học trên fold train (vd. điền khuyết theo nhóm)."""
    data = TRAIN if data is None else data
    pred = np.empty_like(Y)
    for trp, vap in CV:
        tr, va = data.iloc[trp], data.iloc[vap]
        if prep:
            tr, va = prep(tr.copy(), va.copy())
        pred[vap] = builder().fit(tr, Y[trp]).predict(va)
    return pred


def report(label, pred, extra=None):
    err = np.abs(pred - Y)
    folds = [err[va].mean() for _, va in CV]
    s = f"  {label:40s} MAE {err.mean() / M:.3f} ± {np.std(folds, ddof=1) / M:.2f}"
    for k, mask in (extra or {}).items():
        s += f" | {k} {err[mask].mean() / M:.2f}"
    print(s, flush=True)


def exp_age():
    print("\n[age] age_exact vs age_sq; giá trung vị theo tuổi đối xứng quanh 25")
    print(f"  corr(age, (age-25)^2) = {TRAIN.age_exact.corr(TRAIN.age_sq):.3f} | corr(age, age^2) = "
          f"{TRAIN.age_exact.corr(TRAIN.age_exact ** 2):.3f}")
    for a in (20, 30, 22, 28):
        s = TRAIN[(TRAIN.age_exact >= a - .5) & (TRAIN.age_exact < a + .5)][TARGET_COL]
        print(f"  tuổi {a}: n={len(s)}, trung vị {s.median() / M:.1f} tr€")


def exp_corr():
    print("\n[corr] tương quan các cặp cột; số cột sau tiền xử lý")
    for a, b in [("appearances_2526", "minutes_played_2526"), ("in_squad_2526", "appearances_2526"),
                 ("goals_2526", "goals_p90_2526"), ("goals_2526", "minutes_played_2526"), ("age_exact", "age_sq")]:
        print(f"  {a} ~ {b}: {TRAIN[a].corr(TRAIN[b]):.3f}")
    names = ValuationPreprocessor(NUM, CAT, FLAG).build_pipeline(True).fit(TRAIN).get_feature_names_out()
    print(f"  tổng {len(names)} cột: num {sum(n.startswith('num__') for n in names)}, "
          f"flag {sum(n.startswith('flag__') for n in names)}, cat {sum(n.startswith('cat__') for n in names)}")
    print(f"  nationality: {TRAIN.nationality.nunique()} giá trị -> "
          f"{sum(n.startswith('cat__nationality') for n in names)} cột one-hot (min_frequency=20)")


def exp_flagscale():
    print("\n[flagscale] cờ để 0/1 vs chuẩn hóa cả cờ")
    for c in FLAG:
        p = TRAIN[c].mean(); s = np.sqrt(p * (1 - p))
        print(f"  {c:18s} p={p:.3f}: 0 -> {(0 - p) / s:+.2f}, 1 -> {(1 - p) / s:+.2f}")
    for name in ("linear", "ridge", "lasso", "knn"):
        report(f"{name} cờ 0/1", oof(lambda: make(name)))
        report(f"{name} cờ chuẩn hóa", oof(lambda: make(name, scale_flags=True)))
    for sf in (False, True):
        m = make("linear", scale_flags=sf).fit(TRAIN, Y).regressor_
        coef = dict(zip(m["pre"].get_feature_names_out(), m["model"].coef_))
        print(f"  hệ số Linear ({'chuẩn hóa' if sf else '0/1'}):",
              {k: round(v, 3) for k, v in coef.items() if k.split("__")[1] in FLAG})


def exp_flags():
    print("\n[flags] Linear có/không cờ; thêm tương tác cờ x chỉ số 25/26")
    report("Linear không cờ", oof(lambda: make("linear", flags=[])))
    report("Linear có 6 cờ", oof(lambda: make("linear")))
    s25 = [c for c in NUM if c.endswith("_2526")]
    t2 = TRAIN.copy()
    for c in s25:
        t2[f"{c}_x_has"] = t2[c] * (1 - t2["missing_2526"])
    report("Linear có cờ + tương tác 25/26", oof(lambda: make("linear", num=NUM + [f"{c}_x_has" for c in s25]), t2))
    print(TRAIN.groupby("missing_2526")[["minutes_played_2526", TARGET_COL]].median().to_string())


def exp_onehot():
    print("\n[onehot] one-hot vs đánh số thứ tự (Linear)")
    report("one-hot", oof(lambda: make("linear")))
    report("đánh số thứ tự", oof(lambda: make("linear", ordinal=True)))
    print("  trung vị theo giải (tr€):", (TRAIN.groupby("league_code")[TARGET_COL].median() / M).to_dict())


def exp_overlap():
    print("\n[overlap] 3 nhóm (missing_2526, has_played_2526); hồi quy riêng lẻ vs cùng lúc")
    g = TRAIN.groupby(["missing_2526", "has_played_2526"])[TARGET_COL].agg(["size", "median"])
    print((g.assign(median=g["median"] / M)).to_string())
    report("Linear chỉ missing_2526", oof(lambda: make("linear", flags=["missing_2526"])))
    report("Linear bỏ 2 cờ has_played", oof(lambda: make("linear", flags=[f for f in FLAG if "has_played" not in f])))
    report("Linear đủ 6 cờ", oof(lambda: make("linear")))
    ly = np.log1p(TRAIN[TARGET_COL])
    X = TRAIN[["missing_2526", "has_played_2526"]]
    j = LinearRegression().fit(X, ly)
    print(f"  cùng lúc: b0={j.intercept_:.3f}, missing={j.coef_[0]:+.3f}, has_played={j.coef_[1]:+.3f}")
    for c in X:
        s = LinearRegression().fit(TRAIN[[c]], ly)
        print(f"  riêng lẻ {c}: {s.coef_[0]:+.3f}")
    for lab, m in [("A có dữ liệu 0 phút", (X.missing_2526 == 0) & (X.has_played_2526 == 0)),
                   ("B có ra sân", X.has_played_2526 == 1), ("C thiếu dữ liệu", X.missing_2526 == 1)]:
        print(f"  {lab}: trung bình log {ly[m].mean():.3f} -> {np.expm1(ly[m].mean()) / M:.2f} tr€")


def exp_contract():
    print("\n[contract] cách xử lý contract_years_left bị thiếu")
    t = TRAIN.copy()
    t["age_bin"] = pd.cut(t.age_exact, [0, 21, 24, 28, 31, 99])
    raw = pd.read_csv(RAW_PLAYERS_CSV, dtype={"player_id": str})[["player_id", "club_name"]]
    miss = t[t[C].isna()]
    print(f"  thiếu {len(miss)} | theo giải {miss.league_code.value_counts().to_dict()}")
    rate = t.merge(raw, on="player_id").groupby("club_name")[C].agg(lambda s: s.isna().mean())
    print("  tỉ lệ thiếu cao nhất theo CLB:", rate.sort_values(ascending=False).head(5).round(2).to_dict())
    print(f"  median toàn cục {t[C].median():.2f} | theo giải {t.groupby('league_code')[C].median().round(2).to_dict()}")
    print("  theo nhóm tuổi", {str(k): v for k, v in t.groupby('age_bin', observed=True)[C].median().round(2).items()})
    print(f"  số cầu thủ có HĐ thật = 2,55 năm: {int(((t[C] - 2.55).abs() < .05).sum())}/{int(t[C].notna().sum())}")

    def fill(how):
        def prep(tr, va):
            if how == "zero":
                tr[C], va[C] = tr[C].fillna(0), va[C].fillna(0)
            elif how in ("league_code", "age_bin"):
                med = tr.groupby(how, observed=True)[C].median()
                for d in (tr, va):
                    d[C] = d[C].fillna(d[how].map(med).astype(float)).fillna(tr[C].median())
            return tr, va
        return prep

    cm = (t.contract_missing == 1).to_numpy()
    no_cflag = [f for f in FLAG if f != "contract_missing"]
    no_c = [c for c in NUM if c != C]
    for model in ("linear", "xgb"):
        for how in ("global", "league_code", "age_bin", "zero"):
            report(f"{model} có cờ, điền {how}", oof(lambda: make(model), t, fill(how)), {"nhóm thiếu HĐ": cm})
        for how in ("global", "zero"):
            report(f"{model} KHÔNG cờ, điền {how}", oof(lambda: make(model, flags=no_cflag), t, fill(how)),
                   {"nhóm thiếu HĐ": cm})
        report(f"{model} bỏ cột HĐ, giữ cờ", oof(lambda: make(model, num=no_c), t))
        report(f"{model} bỏ cả cột HĐ lẫn cờ", oof(lambda: make(model, num=no_c, flags=no_cflag), t))


def exp_local():
    print("\n[local] mô hình chung vs riêng theo giải / nhóm vị trí vs ensemble")
    masks = {"GB1": (TRAIN.league_code == "GB1").to_numpy(), "GK": (TRAIN.position_group == "GK").to_numpy()}

    def local(model, seg):
        pred = np.empty_like(Y)
        for trp, vap in CV:
            tr, va = TRAIN.iloc[trp], TRAIN.iloc[vap]
            for g in va[seg].unique():
                mt, mv = (tr[seg] == g).to_numpy(), (va[seg] == g).to_numpy()
                pred[vap[mv]] = make(model).fit(tr[mt], Y[trp][mt]).predict(va[mv])
        return pred

    for model in ("ridge", "xgb"):
        g = oof(lambda: make(model))
        report(f"{model} chung", g, masks)
        for seg in ("league_code", "position_group"):
            loc = local(model, seg)
            report(f"{model} riêng theo {seg}", loc, masks)
            report(f"{model} ensemble chung+{seg}", np.expm1((np.log1p(g) + np.log1p(loc)) / 2), masks)


def exp_curve():
    print("\n[curve] learning curve: dùng 25/50/75/100% fold train, validation giữ nguyên")
    rng = np.random.default_rng(42)

    def mae(model, frac, local=False):
        out = []
        for trp, vap in CV:
            sub = rng.choice(trp, int(len(trp) * frac), replace=False) if frac < 1 else trp
            tr, va = TRAIN.iloc[sub], TRAIN.iloc[vap]
            if not local:
                p = make(model).fit(tr, Y[sub]).predict(va)
            else:
                p = np.empty(len(vap))
                for g in va.league_code.unique():
                    mt, mv = (tr.league_code == g).to_numpy(), (va.league_code == g).to_numpy()
                    p[mv] = make(model).fit(tr[mt], Y[sub][mt]).predict(va[mv])
            out.append(np.mean(np.abs(p - Y[vap])))
        return np.mean(out) / M

    print("  frac  n_fold_train  ridge  xgb  xgb_riêng_theo_giải")
    for f in (0.25, 0.5, 0.75, 1.0):
        print(f"  {f:4.2f}  {int(len(CV[0][0]) * f):6d}  {mae('ridge', f):.3f}  {mae('xgb', f):.3f}  "
              f"{mae('xgb', f, True):.3f}", flush=True)


def exp_camefrom():
    print("\n[camefrom] đặc trưng thử nghiệm came_from (cột 'Signed from' trong HTML squad, CHỈ lấy tên CLB)")
    files = glob.glob(str(TM_HTML_DIR / "squad" / "*.html"))
    if not files:
        print("  bỏ qua: không có kho HTML (data/raw/tm_html/ là gitignored)")
        return
    from bs4 import BeautifulSoup
    rows = []
    for f in files:
        for tr in BeautifulSoup(open(f, encoding="utf-8"), "lxml").select("table.items > tbody > tr"):
            tds = tr.find_all("td", recursive=False)
            a = tds[1].select_one('a[href*="/profil/spieler/"]') if len(tds) >= 10 else None
            if a:
                el = tds[7].select_one("[title]") or tds[7].select_one("img")
                title = (el.get("title") or el.get("alt")) if el else None
                # Title dạng "CLB: Ablöse <phí>" — phần phí = last_transfer_fee (cột CẤM), chỉ giữ tên CLB
                rows.append((re.search(r"/spieler/(\d+)", a["href"]).group(1),
                             title.split(":")[0].strip() if title else None))
    sf = pd.DataFrame(rows, columns=["player_id", "from_club"]).drop_duplicates("player_id")
    raw = pd.read_csv(RAW_PLAYERS_CSV, dtype={"player_id": str})
    top5 = dict(zip(raw.club_name, raw.league_code))
    youth = re.compile(r"\b(U\d{2}|Primavera|B|II|Youth|Academy|Reserves?|Juniors?|Promesas|Mestalla|Fabril|Fortuna|"
                       r"Castilla|Atlètic|Malagueño|Madrileño|Bilbao Athletic|Sevilla Atlético)\b", re.I)

    def cat(club, league):
        if not isinstance(club, str):
            return "unknown"
        if re.search(r"without club|career break|retired", club, re.I):
            return "free_agent"
        if youth.search(club):  # ponytail: regex tên đội trẻ/đội B, sót vài tên lạ; dùng club_id nếu làm thật
            return "youth"
        if club in top5:
            return "same_league" if top5[club] == league else "other_top5"
        return "outside_top5"

    t = TRAIN.merge(sf, on="player_id", how="left")
    t["came_from"] = [cat(c, lg) for c, lg in zip(t.from_club, t.league_code)]
    g = t.groupby("came_from")[TARGET_COL].agg(["size", "median"])
    print((g.assign(median=g["median"] / M)).sort_values("size", ascending=False).round(2).to_string())
    for model in ("ridge", "xgb"):
        report(f"{model} hiện tại", oof(lambda: make(model), t))
        report(f"{model} + came_from", oof(lambda: make(model, cat=CAT + ["came_from"]), t))


EXPS = {"age": exp_age, "corr": exp_corr, "flagscale": exp_flagscale, "flags": exp_flags, "onehot": exp_onehot,
        "overlap": exp_overlap, "contract": exp_contract, "local": exp_local, "curve": exp_curve,
        "camefrom": exp_camefrom}

if __name__ == "__main__":
    for k in sys.argv[1:] or EXPS:
        EXPS[k]()
