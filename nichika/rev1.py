"""理論の修正(rev1)の実測: TASK-REV2.md(決定45〜52)の実装。

本モジュールは既存の m1h・m2・m2r・m2r2・t1・t2・t3・t4 と FREEZE.md・FREEZE-T1〜T4.md のブロックを変更しない。
- 対象: t4-results/candidates.json の母集団52被験体のうち、(kappa) なしの受理数をまだ測っていない32被験体(全部)。
  母集団から (T4) の選定20点を除いた残りで、選定の規則はない。新規学習は行わない(判断ゲート(c))。
- 各被験体を部品と同じ乱数種と学習長で学習し直し、(kappa) なしの腕だけを R=500 で測る(受理器は凍結ブロック8・9と同じ)。
- (P9): 受理数が THEORY-TRUST.md 第8.10節の95%区間(CV+)の外に出た数が4以下なら「支持」。
- (P10): 残差 r_g(族の項を含めない曲線から)の (both3x) の平均が他族より大きいかをウェルチの t で片側検定。
- 当てはめ値は THEORY-TRUST.md 第10.2節・第8.10節(2026-12-17 に固定した修正版の値)。第4.1節の凍結値は使わない。
"""
import json
import math
import os
import random

from . import m2r, t2, t4

VERSION = "rev1-2026-12-17"
ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), ".."))
RESULTS = "rev1-results"
TASK = m2r.TASK
R = m2r.R
N_X = m2r.N_X
N_G = m2r.N_G
THETAS = m2r.THETAS
TAU = 0.15
SUPPORTED = t2.SUPPORTED
NOT_SUPPORTED = t2.NOT_SUPPORTED
BOTH3X = "both3x"

# ---- 修正版の当てはめ値(THEORY-TRUST.md 第8.10節・第10.2節。theory/rev_calc.py の all_family の beta 列を丸めずに写した) ----
FIT = {"a0": -0.2522226631367379, "c_both3x": 0.43756334466462454, "b": 39.91547394140413,
       "sigma": 0.32, "rho": 0.6, "q": 0.8050119354175371, "q_rank": [40, 41]}

# ---- 登録値の写し(THEORY-TRUST.md 第8.10節、封印コミットのあとに書き写した値。実測の前に凍結する) ----
REGISTRATION = {"document": "THEORY-TRUST.md", "section": "8.10", "version": "theory-trust-rev1-2026-12-17",
                "commit": "916ae82ed87c700fac48a62678863d10c816652b",
                "block_sha256": "b82fb1da12e61ce658f10fc2d500030f1770adaf9008455cd775fee0070eddde",
                "file_sha256_at_seal": "36fa7da7b9f178235d33871cd2e8b875a8017927a0ff9cb1a749fce6df67b4c5"}

P9_MAX_MISSES = 4  # Bin(32, 0.05) の片側5%の棄却点
P10_ALPHA = 0.05
K_ADJ = 0.5  # k が 0 か 500 のときの加減

SEED_START = 90000
SEED_STEP = 500
CONTROL_SEED_BASE = {"control_pos": 106000, "control_neg": 106500}
BOOT_SEED = 107000  # (P10) の平均の差の報告用ブートストラップ区間(判定には使わない)
BOOT_B = 2000
EXISTING_BANDS = ((12000, 23770), (50000, 52500), (53000, 59500), (60000, 74500), (75000, 87999), (88000, 89000))

# ---- 登録ブロックの表(第8.10節と同じ。母集団の順、targets(ROOT) の出力の写し) ----
INTERVALS = (
    ("both3x_k42", 0.124576, 327, 488), ("both3x_k43", 0.131180, 277, 479), ("both3x_k47", 0.139858, 208, 459),
    ("both3x_k48", 0.124726, 326, 488), ("both3x_k49", 0.126600, 312, 486), ("both3x_k50", 0.130618, 281, 480),
    ("both3x_k51", 0.137495, 227, 465), ("width2x_k22", 0.149082, 77, 361), ("width2x_k23", 0.163710, 28, 251),
    ("width2x_k24", 0.151793, 65, 342), ("width2x_k25", 0.162836, 30, 258), ("width2x_k27", 0.158819, 40, 289),
    ("width2x_k28", 0.147959, 83, 368), ("width2x_k29", 0.161900, 32, 265), ("width2x_k30", 0.159180, 39, 286),
    ("width2x_k31", 0.168744, 18, 211), ("width2x_k32", 0.159830, 37, 281), ("width2x_k33", 0.174212, 11, 169),
    ("width2x_k34", 0.162400, 31, 261), ("width2x_k35", 0.150947, 69, 348), ("both3x_k53", 0.134805, 248, 472),
    ("both3x_k54", 0.137855, 224, 464), ("both3x_k60", 0.132979, 262, 476), ("both3x_k61", 0.131136, 277, 479),
    ("both3x_k64", 0.132869, 263, 476), ("both3x_k65", 0.126561, 312, 486), ("both3x_k70", 0.128708, 296, 483),
    ("both3x_k71", 0.123648, 334, 489), ("both3x_k76", 0.141373, 196, 454), ("both3x_k77", 0.134251, 252, 473),
    ("both3x_k80", 0.123298, 337, 490), ("both3x_k82", 0.133379, 259, 475),
)

CHECK_RULE = ("学習し直した被験体の恒等段の一貫性(検定標本の掃引角最大、小数6桁)が登録表の M と一致しない被験体は、"
              "判定に入れず報告だけにする(TASK-REV2.md 第10節(b))")


def family(subject: str) -> str:
    return subject.split("_")[0]


def Phi(z: float) -> float:
    return 0.5 * math.erfc(-z / math.sqrt(2.0))


def Phi_inv(p: float) -> float:
    return t4._Phi_inv(p)


def z_center(m: float, fam: str) -> float:
    return FIT["a0"] + (FIT["c_both3x"] if fam == BOTH3X else 0.0) + FIT["b"] * (TAU - m)


def interval_of(m: float, fam: str) -> tuple:
    z = z_center(m, fam)
    return math.ceil(R * Phi(z - FIT["q"])), math.floor(R * Phi(z + FIT["q"]))


# ---- 対象の再導出(第7節) ----
def targets(root: str = ROOT) -> list:
    """candidates.json の母集団から (T4) の選定20点を除いた残り(母集団の順)。"""
    with open(os.path.join(root, "t4-results", "candidates.json"), encoding="utf-8") as fh:
        c = json.load(fh)
    done = {s["subject"] for s in c["selection"]}
    out = []
    for p in c["pool"]:
        if p["subject"] in done:
            continue
        out.append({"subject": p["subject"], "family": family(p["subject"]), "source": p["source"], "file": p["file"],
                    "kind": p["kind"], "train": p["train"], "M_plain": p["M_plain"]})
    return out


def selection(root: str = ROOT) -> list:
    """採番つきの対象表(登録の表の順に 90000 から500ずつ)。"""
    rows = []
    for i, t in enumerate(targets(root)):
        lo, hi = interval_of(t["M_plain"], t["family"])
        rows.append({"point": f"X{i + 1}", **t, "seed_base": SEED_START + SEED_STEP * i, "interval": [lo, hi]})
    return rows


def selection_row(key: str, root: str = ROOT) -> dict:
    return next(r for r in selection(root) if r["subject"] == key)


def part_keys(root: str = ROOT) -> list:
    return [r["subject"] for r in selection(root)] + list(CONTROL_SEED_BASE)


# ---- 本測定(第9節) ----
def run_part(key: str, *, r: int = R, n_x: int = N_X, n_g: int = N_G, thetas=THETAS, steps=None, check: bool = True,
             root: str = ROOT) -> dict:
    from . import m2

    head = {"version": VERSION, "part_key": key, "r": r, "n_x": n_x, "n_g": n_g, "thetas": list(thetas)}
    if key in CONTROL_SEED_BASE:
        base = CONTROL_SEED_BASE[key]
        arm = m2r.run_arm(m2.control_subject(key), base, r=r, n_x=n_x, n_g=n_g, thetas=thetas)
        return {**head, "kind": "control", "seed_base": base, "arm": arm, "summary": m2.arm_summary(arm)}
    row = selection_row(key, root)
    subject = t4.train_subject(row["train"], steps=steps)
    mi = t4.cons_of(subject) if check else None
    chk = {"identity_cons_max": mi, "registered_M_plain": row["M_plain"],
           "match": mi is not None and round(mi, 6) == round(row["M_plain"], 6)}
    plain = m2r.run_arm(subject, row["seed_base"], r=r, n_x=n_x, n_g=n_g, thetas=thetas)
    return {**head, "kind": "subject", "selection": row, "seed_base": row["seed_base"], "m_check": chk,
            "plain": plain, "plain_summary": m2.arm_summary(plain)}


# ---- 判定(第8節) ----
def resid(k: int, m: float, n: int = R) -> float:
    """r_g = Phi^-1(k/n) - (a0 + b*(tau - M))。族の項を含めない。k が 0 か n なら 0.5 を加減する。"""
    kk = K_ADJ if k <= 0 else (n - K_ADJ if k >= n else k)
    return Phi_inv(kk / n) - (FIT["a0"] + FIT["b"] * (TAU - m))


def _betacf(a: float, b: float, x: float) -> float:
    tiny = 1e-300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    d = 1.0 / (d if abs(d) > tiny else tiny)
    h = d
    for m in range(1, 400):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > tiny else tiny)
        c = 1.0 + aa / c
        c = c if abs(c) > tiny else tiny
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > tiny else tiny)
        c = 1.0 + aa / c
        c = c if abs(c) > tiny else tiny
        de = d * c
        h *= de
        if abs(de - 1.0) < 1e-15:
            break
    return h


def betainc(a: float, b: float, x: float) -> float:
    """正則化不完全ベータ関数 I_x(a, b)。"""
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    lb = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1.0 - x)
    if x < (a + 1.0) / (a + b + 2.0):
        return math.exp(lb) * _betacf(a, b, x) / a
    return 1.0 - math.exp(lb) * _betacf(b, a, 1.0 - x) / b


def t_sf(t: float, df: float) -> float:
    """自由度 df の t 分布の上側確率 P(T > t)。"""
    tail = 0.5 * betainc(df / 2.0, 0.5, df / (df + t * t))
    return tail if t >= 0 else 1.0 - tail


def mean_var(xs: list) -> tuple:
    n = len(xs)
    m = sum(xs) / n
    return m, sum((x - m) ** 2 for x in xs) / (n - 1)


def welch_one_sided(xs: list, ys: list) -> dict:
    """H1: mean(xs) > mean(ys)。"""
    mx, vx = mean_var(xs)
    my, vy = mean_var(ys)
    sx, sy = vx / len(xs), vy / len(ys)
    se = math.sqrt(sx + sy)
    t = (mx - my) / se
    df = (sx + sy) ** 2 / (sx * sx / (len(xs) - 1) + sy * sy / (len(ys) - 1))
    return {"n_both3x": len(xs), "n_other": len(ys), "mean_both3x": mx, "mean_other": my, "sd_both3x": math.sqrt(vx),
            "sd_other": math.sqrt(vy), "diff": mx - my, "se": se, "t": t, "df": df, "p_one_sided": t_sf(t, df)}


def boot_diff(xs: list, ys: list, *, b: int = BOOT_B, seed: int = BOOT_SEED) -> dict:
    """報告用: 族ごとに復元抽出した平均の差の百分位95%区間(判定には使わない)。"""
    rng = random.Random(seed)
    ds = []
    for _ in range(b):
        bx = [xs[rng.randrange(len(xs))] for _ in xs]
        by = [ys[rng.randrange(len(ys))] for _ in ys]
        ds.append(sum(bx) / len(bx) - sum(by) / len(by))
    ds.sort()
    return {"b": b, "seed": seed, "lo": ds[int(0.025 * b)], "hi": ds[int(0.975 * b) - 1]}


def judge(rows: list) -> dict:
    """rows: [{"subject", "family", "M_plain", "k", "interval"}]。恒等段が一致した被験体だけを渡す。"""
    misses = [r["subject"] for r in rows if not (r["interval"][0] <= r["k"] <= r["interval"][1])]
    p9 = {"n": len(rows), "misses": misses, "n_misses": len(misses), "max_misses": P9_MAX_MISSES,
          "verdict": SUPPORTED if len(misses) <= P9_MAX_MISSES else NOT_SUPPORTED}
    rr = {r["subject"]: resid(r["k"], r["M_plain"]) for r in rows}
    xs = [rr[r["subject"]] for r in rows if r["family"] == BOTH3X]
    ys = [rr[r["subject"]] for r in rows if r["family"] != BOTH3X]
    w = welch_one_sided(xs, ys)
    p10 = {**w, "alpha": P10_ALPHA, "verdict": SUPPORTED if w["p_one_sided"] < P10_ALPHA else NOT_SUPPORTED,
           "residuals": rr, "bootstrap_report_only": boot_diff(xs, ys)}
    return {"P9": p9, "P10": p10}


def controls_separate(parts: dict) -> bool:
    return t2.controls_separate(parts)


def assemble(parts: dict, *, generated=None, root: str = ROOT) -> dict:
    sel = selection(root)
    subjects = {}
    rows, excluded = [], []
    for row in sel:
        p = parts[row["subject"]]
        k = p["plain_summary"]["accepted"]
        lo, hi = row["interval"]
        subjects[row["subject"]] = {"point": row["point"], "family": row["family"], "M_plain": row["M_plain"],
                                    "seed_base": p["seed_base"], "m_check": p["m_check"], "plain": p["plain_summary"],
                                    "interval": row["interval"], "inside": lo <= k <= hi, "r": resid(k, row["M_plain"]),
                                    "z_center_family": z_center(row["M_plain"], row["family"])}
        if p["m_check"] and p["m_check"]["match"]:
            rows.append({"subject": row["subject"], "family": row["family"], "M_plain": row["M_plain"], "k": k,
                         "interval": row["interval"]})
        else:
            excluded.append(row["subject"])
    controls = {k: parts[k]["summary"] for k in CONTROL_SEED_BASE}
    sep = controls_separate(parts)
    rep = {"version": VERSION, "generated": generated, "registration": REGISTRATION, "fit": FIT,
           "protocol": {"r": R, "n_x": N_X, "n_g": N_G, "thetas": list(THETAS), "task": TASK, "boot_b": BOOT_B, "boot_seed": BOOT_SEED},
           "subjects": subjects, "controls": controls, "controls_separate": sep, "check_rule": CHECK_RULE,
           "excluded_m_mismatch": excluded}
    if not sep:
        rep["judgement"] = None
        rep["judgement_blocked_by"] = ["controls"]
    else:
        rep["judgement"] = judge(rows)
    return rep
