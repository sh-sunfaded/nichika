"""次の実測ラウンド(T5)の実測: TASK-T5.md(決定61〜64)の実装。

本モジュールは既存の m1h・m2・m2r・m2r2・t1・t2・t3・t4・rev1 と FREEZE.md・FREEZE-T1〜T4.md・FREEZE-REV1.md のブロックを変更しない。
- 登録: THEORY-TRUST.md 第8.12節(P11・P12・P13)。当てはめ値は第10.2節・第8.10節の修正版(rev1)の値をそのまま使う。
- (kappa) ペア20組: rev1 で (kappa) なしだけを測った32被験体から、両腕が非飽和の (kappa) 段で (D) が最大の段を選び、
  (D) の大きい順に20被験体(2026-12-18 本人の採決「推奨案でよい」。TASK-T5.md 第3節の母集団が空だったため。第8.12節・第10.8節)。
  両腕を同一の提案乱数種で測る。
- (V4)(both3x_k83): 新しい提案乱数種3帯で (kappa) なしの腕を測る。
- 遠方増点8点: (kappa) なしの受理数をまだ測っていない既存の被験体から、|tau - M| の大きい順に8被験体。(kappa) なしの腕だけ。
- 新規学習は行わない(部品と同じ乱数種・学習長での学習し直しのみ)。
"""
import json
import math
import os
import random

from . import m2r, rev1, t2, t4

VERSION = "t5-2026-12-18"
ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), ".."))
RESULTS = "t5-results"
TASK = m2r.TASK
R = m2r.R
N_X = m2r.N_X
N_G = m2r.N_G
THETAS = m2r.THETAS
TAU = 0.15
SUPPORTED = t2.SUPPORTED
NOT_SUPPORTED = t2.NOT_SUPPORTED
BOTH3X = "both3x"
UNSAT = (0.05, 0.95)

# ---- 修正版の当てはめ値(THEORY-TRUST.md 第8.10節・第8.12節。theory/rev_calc.py の all_family の値を丸めずに写した) ----
FIT = {"a0": -0.2522226631367379, "c_both3x": 0.43756334466462454, "b": 39.91547394140413,
       "sigma": 0.32, "rho": 0.6, "q": 0.8050119354175371, "q_rank": [40, 41]}

# ---- 登録値の写し(THEORY-TRUST.md 第8.12節、封印コミットのあとに書き写した値。実測の前に凍結する) ----
REGISTRATION = {"document": "THEORY-TRUST.md", "section": "8.12", "version": "theory-trust-t5-2026-12-17",
                "commit": "b1b781167607b1f10056ae10e16c2753dcbc61e2",
                "block_sha256": "559b9d06735e7fed3275d0e91f28d1be15cab808ada4356d4a70f0c23153a0e3",
                "file_sha256_at_seal": "b224ae9b321f287f875d87fe33cec3f0dc770fbbf225951303f7bdc3e54a4edf"}

N_PAIRS = 20
N_FAR = 8
V4 = "both3x_k83"
V4_M = 0.155001
RHO_REGISTERED = 0.6
Z975 = 1.959963984540054
P12_MIN_INSIDE = 2
P13_NULL = 0.05
P13_ALPHA = 0.05
K_ADJ = 0.5  # k が 0 か 500 のときの加減

SEED_START = 120000
SEED_STEP = 500
CONTROL_SEED_BASE = {"control_pos": 130000, "control_neg": 130500}
BOOT_SEED = 131000  # (P11) の推定値の報告用ブートストラップ区間(判定には使わない)
BOOT_B = 2000
V4_BANDS = (131500, 132000, 132500)
FAR_SEED_START = 133000
EXISTING_BANDS = ((12000, 23770), (50000, 52500), (53000, 59500), (60000, 74500), (75000, 87999), (88000, 89000),
                  (90000, 105999), (106000, 106999), (107000, 107000))

# ---- 登録ブロックの表(第8.12節と同じ。plan(ROOT) の出力の写し) ----
# (kappa) ペア: (点, 被験体, M, 段, lambda, M_kappa, 基点)
PAIRS_TABLE = (
    ("K1", "width2x_k23", 0.163710, "hidden192", 0.0, 0.183108, 120000),
    ("K2", "width2x_k29", 0.161900, "hidden48", 0.0, 0.181269, 120500),
    ("K3", "width2x_k34", 0.162400, "hidden48", 0.0, 0.179627, 121000),
    ("K4", "width2x_k31", 0.168744, "affine20", 0.0, 0.184386, 121500),
    ("K5", "width2x_k25", 0.162836, "hidden384", 0.01, 0.178216, 122000),
    ("K6", "both3x_k76", 0.141373, "hidden192x2", 0.0, 0.155038, 122500),
    ("K7", "width2x_k30", 0.159180, "affine20", 0.01, 0.172544, 123000),
    ("K8", "width2x_k24", 0.151793, "affine20", 0.0, 0.164745, 123500),
    ("K9", "both3x_k43", 0.131180, "hidden192", 0.0, 0.143759, 124000),
    ("K10", "both3x_k61", 0.131136, "hidden24", 0.0, 0.143102, 124500),
    ("K11", "both3x_k51", 0.137495, "affine18", 0.0, 0.149029, 125000),
    ("K12", "both3x_k60", 0.132979, "hidden48", 0.01, 0.144452, 125500),
    ("K13", "both3x_k54", 0.137855, "affine20", 0.1, 0.126594, 126000),
    ("K14", "both3x_k65", 0.126561, "hidden384", 0.0, 0.137797, 126500),
    ("K15", "width2x_k28", 0.147959, "hidden192", 0.0, 0.158624, 127000),
    ("K16", "both3x_k49", 0.126600, "affine18", 0.0, 0.136647, 127500),
    ("K17", "both3x_k71", 0.123648, "linear14", 0.0, 0.133601, 128000),
    ("K18", "both3x_k53", 0.134805, "hidden192", 0.01, 0.144085, 128500),
    ("K19", "both3x_k77", 0.134251, "affine18", 0.0, 0.143476, 129000),
    ("K20", "width2x_k35", 0.150947, "linear12", 0.0, 0.159908, 129500),
)
V4_INTERVAL = (104, 392)
# 遠方増点: (点, 被験体, M, 基点, 下限, 上限)
FAR_TABLE = (
    ("F1", "width3x_s4800", 0.231249, 133000, 1, 1), ("F2", "current", 0.220595, 133500, 1, 5),
    ("F3", "depth2x", 0.209147, 134000, 1, 17), ("F4", "width2x_s9600", 0.207887, 134500, 1, 19),
    ("F5", "both3x_s12000_k38", 0.101598, 135000, 453, 499), ("F6", "depth1p5x", 0.198023, 135500, 1, 43),
    ("F7", "both3x_s14400_k39", 0.107968, 136000, 428, 498), ("F8", "both2x_s4800", 0.188772, 136500, 3, 79),
)
P11_INTERVAL_N20 = (0.2144, 0.8238)  # 登録ブロックの表示(小数4桁)
P13_CRITICAL_N8 = 3

CHECK_RULE = ("学習し直した被験体の恒等段の一貫性(検定標本の掃引角最大、小数6桁)が登録表の M"
              "((kappa) ペアは (kappa) 段の M も)と一致しない被験体は、判定に入れず報告だけにする(TASK-T5.md 第7節)")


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


def d_denominator() -> float:
    """第10.4節の分母 s*sigma*sqrt(2-2rho)(0.00717)。"""
    return (1.0 / FIT["b"]) * FIT["sigma"] * math.sqrt(2.0 - 2.0 * FIT["rho"])


def _materials(root: str) -> dict:
    return {m["subject"]: m for m in t4.materials(root)}


# ---- (kappa) ペアの選定(第8.12節) ----
def pair_stage(mat: dict):
    """両腕の位置曲線の値(族の位置項を含む)が0.05〜0.95の段のうち (D) が最大の段(同点は (lambda) の小さい方、次に段の順)。"""
    if not mat["stages"]:
        return None
    fam = family(mat["subject"])
    m0 = mat["M_plain"]
    l0 = Phi(z_center(m0, fam))
    if not (UNSAT[0] <= l0 <= UNSAT[1]):
        return None
    den = d_denominator()
    best = None
    for i, st in enumerate(mat["stages"]):
        m1 = round(t2.cons_max(st["per_theta"]), 6)
        l1 = Phi(z_center(m1, fam))
        if not (UNSAT[0] <= l1 <= UNSAT[1]):
            continue
        d = abs(m1 - m0) / den
        key = (-d, float(st["lam"]), i)
        if best is None or key < best[0]:
            best = (key, {"rung": st["rung"], "lam": float(st["lam"]), "stage_verdict": st["verdict"], "M_kappa": m1,
                          "D": d, "loc_plain": l0, "loc_kappa": l1})
    return best and best[1]


def pair_candidates(root: str = ROOT) -> list:
    """rev1 の32被験体(登録の表の順)と各々の選んだ段。"""
    mats = _materials(root)
    out = []
    for i, r in enumerate(rev1.selection(root)):
        st = pair_stage(mats[r["subject"]])
        out.append({"order": i, "subject": r["subject"], "family": r["family"], "source": r["source"], "file": r["file"],
                    "train": r["train"], "M_plain": r["M_plain"], "stage": st})
    return out


def pairs(root: str = ROOT) -> list:
    cand = [c for c in pair_candidates(root) if c["stage"]]
    cand.sort(key=lambda c: (-c["stage"]["D"], c["order"]))
    rows = []
    for i, c in enumerate(cand[:N_PAIRS]):
        rows.append({"point": f"K{i + 1}", "subject": c["subject"], "family": c["family"], "source": c["source"],
                     "file": c["file"], "train": c["train"], "M_plain": c["M_plain"], "kappa": c["stage"],
                     "seed_base": SEED_START + SEED_STEP * i,
                     "interval_plain": list(interval_of(c["M_plain"], c["family"])),
                     "interval_kappa": list(interval_of(c["stage"]["M_kappa"], c["family"]))})
    return rows


# ---- (V4) と遠方増点(第8.12節) ----
def measured_subjects(root: str = ROOT) -> set:
    with open(os.path.join(root, "t4-results", "candidates.json"), encoding="utf-8") as fh:
        c = json.load(fh)
    return set(t4.MEASURED) | {p["subject"] for p in c["pool"]}


def v4_row(root: str = ROOT) -> dict:
    m = _materials(root)[V4]
    lo, hi = interval_of(m["M_plain"], family(V4))
    return {"point": "V4", "subject": V4, "family": family(V4), "source": m["source"], "file": m["file"], "train": m["train"],
            "M_plain": m["M_plain"], "bands": list(V4_BANDS), "interval": [lo, hi]}


def far_points(root: str = ROOT) -> list:
    done = measured_subjects(root)
    mats = [m for m in t4.materials(root) if m["subject"] not in done]
    mats.sort(key=lambda m: (-abs(TAU - m["M_plain"]), m["subject"]))
    rows = []
    for i, m in enumerate(mats[:N_FAR]):
        fam = family(m["subject"])
        rows.append({"point": f"F{i + 1}", "subject": m["subject"], "family": fam, "source": m["source"], "file": m["file"],
                     "kind": m["kind"], "train": m["train"], "M_plain": m["M_plain"], "distance": abs(TAU - m["M_plain"]),
                     "z_center": z_center(m["M_plain"], fam), "seed_base": FAR_SEED_START + SEED_STEP * i,
                     "interval": list(interval_of(m["M_plain"], fam))})
    return rows


def plan(root: str = ROOT) -> dict:
    return {"pairs": pairs(root), "v4": v4_row(root), "far": far_points(root), "controls": dict(CONTROL_SEED_BASE),
            "boot_seed": BOOT_SEED}


def part_keys(root: str = ROOT) -> list:
    p = plan(root)
    return [r["point"] for r in p["pairs"]] + ["V4"] + [r["point"] for r in p["far"]] + list(CONTROL_SEED_BASE)


def seed_bands(root: str = ROOT) -> list:
    """提案乱数種の帯(始点, 終点)の一覧(対照を含む)。"""
    p = plan(root)
    bands = [(r["seed_base"], r["seed_base"] + R - 1) for r in p["pairs"]]
    bands += [(b, b + R - 1) for b in p["v4"]["bands"]]
    bands += [(r["seed_base"], r["seed_base"] + R - 1) for r in p["far"]]
    bands += [(b, b + R - 1) for b in CONTROL_SEED_BASE.values()]
    return bands


# ---- 本測定(第7節・第9節) ----
def _row(key: str, root: str) -> dict:
    p = plan(root)
    if key == "V4":
        return p["v4"]
    return next(r for r in p["pairs"] + p["far"] if r["point"] == key)


def _stage_params(row: dict, root: str) -> list:
    src = t4._load(root, row["file"])
    st = next(s for s in src["stages"] if s["rung"] == row["kappa"]["rung"] and float(s["lam"]) == float(row["kappa"]["lam"]))
    return list(st["params"])


def run_part(key: str, *, r: int = R, n_x: int = N_X, n_g: int = N_G, thetas=THETAS, steps=None, check: bool = True,
             root: str = ROOT) -> dict:
    from . import m2

    head = {"version": VERSION, "part_key": key, "r": r, "n_x": n_x, "n_g": n_g, "thetas": list(thetas)}
    if key in CONTROL_SEED_BASE:
        base = CONTROL_SEED_BASE[key]
        arm = m2r.run_arm(m2.control_subject(key), base, r=r, n_x=n_x, n_g=n_g, thetas=thetas)
        return {**head, "kind": "control", "seed_base": base, "arm": arm, "summary": m2.arm_summary(arm)}
    row = _row(key, root)
    subject = t4.train_subject(row["train"], steps=steps)
    mi = t4.cons_of(subject) if check else None
    chk = {"identity_cons_max": mi, "registered_M_plain": row["M_plain"],
           "match": mi is not None and round(mi, 6) == round(row["M_plain"], 6)}
    if key == "V4":
        bands = []
        for base in row["bands"]:
            arm = m2r.run_arm(subject, base, r=r, n_x=n_x, n_g=n_g, thetas=thetas)
            bands.append({"seed_base": base, "arm": arm, "summary": m2.arm_summary(arm)})
        return {**head, "kind": "v4", "row": row, "m_check": chk, "bands": bands}
    plain = m2r.run_arm(subject, row["seed_base"], r=r, n_x=n_x, n_g=n_g, thetas=thetas)
    out = {**head, "kind": "pair" if "kappa" in row else "far", "row": row, "seed_base": row["seed_base"], "m_check": chk,
           "plain": plain, "plain_summary": m2.arm_summary(plain)}
    if "kappa" in row:
        params = _stage_params(row, root)
        ksubj = m2.kappa_subject(subject, row["kappa"]["rung"], params)
        mk = t4.cons_of(ksubj) if check else None
        chk["kappa_cons_max"] = mk
        chk["registered_M_kappa"] = row["kappa"]["M_kappa"]
        chk["match"] = chk["match"] and mk is not None and round(mk, 6) == round(row["kappa"]["M_kappa"], 6)
        kap = m2r.run_arm(ksubj, row["seed_base"], r=r, n_x=n_x, n_g=n_g, thetas=thetas)
        out.update({"kappa_params_sha": m2r.params_sha(params), "with_kappa": kap, "kappa_summary": m2.arm_summary(kap)})
    return out


# ---- 判定(第8節) ----
def resid(k: int, m: float, fam: str, n: int = R) -> float:
    """r = Phi^-1(k/n) - z^(M, 族)。族の位置項を含む。k が 0 か n なら 0.5 を加減する。"""
    kk = K_ADJ if k <= 0 else (n - K_ADJ if k >= n else k)
    return Phi_inv(kk / n) - z_center(m, fam)


def pearson(xs: list, ys: list) -> float:
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    sxx = sum((x - mx) ** 2 for x in xs)
    syy = sum((y - my) ** 2 for y in ys)
    return sxy / math.sqrt(sxx * syy)


def fisher_interval(n: int, rho: float = RHO_REGISTERED) -> tuple:
    """登録値 rho の95%区間(Fisher の z、標準誤差 1/sqrt(n-3))。"""
    z = math.atanh(rho)
    h = Z975 / math.sqrt(n - 3)
    return math.tanh(z - h), math.tanh(z + h)


def binom_sf(x: int, n: int, p: float) -> float:
    """P(X >= x)、X ~ Bin(n, p)。"""
    return sum(math.comb(n, j) * p ** j * (1.0 - p) ** (n - j) for j in range(x, n + 1))


def p13_critical(n: int) -> int:
    """片側 P(X >= c) < 0.05 となる最小の外れ数 c。"""
    return next(c for c in range(n + 2) if binom_sf(c, n, P13_NULL) < P13_ALPHA)


def boot_rho(xs: list, ys: list, *, b: int = BOOT_B, seed: int = BOOT_SEED) -> dict:
    """報告用: 組を復元抽出した標本相関の百分位95%区間(判定には使わない)。"""
    rng = random.Random(seed)
    n = len(xs)
    vals = []
    for _ in range(b):
        idx = [rng.randrange(n) for _ in range(n)]
        bx, by = [xs[i] for i in idx], [ys[i] for i in idx]
        try:
            vals.append(pearson(bx, by))
        except ZeroDivisionError:
            continue
    vals.sort()
    m = len(vals)
    return {"b": b, "seed": seed, "used": m, "lo": vals[int(0.025 * m)], "hi": vals[int(0.975 * m) - 1]}


def judge(pair_rows: list, v4: dict, far_rows: list) -> dict:
    """pair_rows: [{"subject","family","M_plain","M_kappa","k_plain","k_kappa"}]、v4: {"ks","interval"} か None、
    far_rows: [{"subject","k","interval"}]。恒等段が一致したものだけを渡す。"""
    out = {}
    if len(pair_rows) >= 4:
        xs = [resid(r["k_plain"], r["M_plain"], r["family"]) for r in pair_rows]
        ys = [resid(r["k_kappa"], r["M_kappa"], r["family"]) for r in pair_rows]
        est = pearson(xs, ys)
        lo, hi = fisher_interval(len(pair_rows))
        out["P11"] = {"n": len(pair_rows), "rho_hat": est, "interval": [lo, hi], "registered_rho": RHO_REGISTERED,
                      "inside": lo <= est <= hi, "verdict": SUPPORTED if lo <= est <= hi else NOT_SUPPORTED,
                      "residuals": {r["subject"]: [x, y] for r, x, y in zip(pair_rows, xs, ys)},
                      "bootstrap_report_only": boot_rho(xs, ys)}
    else:
        out["P11"] = None
    if v4 is not None:
        lo, hi = v4["interval"]
        inside = [lo <= k <= hi for k in v4["ks"]]
        out["P12"] = {"accepted": v4["ks"], "interval": [lo, hi], "inside": inside, "n_inside": sum(inside),
                      "min_inside": P12_MIN_INSIDE, "verdict": SUPPORTED if sum(inside) >= P12_MIN_INSIDE else NOT_SUPPORTED}
    else:
        out["P12"] = None
    if far_rows:
        misses = [r["subject"] for r in far_rows if not (r["interval"][0] <= r["k"] <= r["interval"][1])]
        n = len(far_rows)
        p = binom_sf(len(misses), n, P13_NULL)
        out["P13"] = {"n": n, "misses": misses, "n_misses": len(misses), "p_one_sided": p, "critical": p13_critical(n),
                      "null_rate": P13_NULL, "alpha": P13_ALPHA, "verdict": NOT_SUPPORTED if p < P13_ALPHA else SUPPORTED}
    else:
        out["P13"] = None
    return out


def controls_separate(parts: dict) -> bool:
    return t2.controls_separate(parts)


def assemble(parts: dict, *, generated=None, root: str = ROOT) -> dict:
    p = plan(root)
    pair_out, pair_rows, excluded = {}, [], []
    for row in p["pairs"]:
        d = parts[row["point"]]
        k0, k1 = d["plain_summary"]["accepted"], d["kappa_summary"]["accepted"]
        pair_out[row["point"]] = {"subject": row["subject"], "family": row["family"], "M_plain": row["M_plain"],
                                  "kappa": row["kappa"], "seed_base": d["seed_base"], "m_check": d["m_check"],
                                  "plain": d["plain_summary"], "with_kappa": d["kappa_summary"],
                                  "r_plain": resid(k0, row["M_plain"], row["family"]),
                                  "r_kappa": resid(k1, row["kappa"]["M_kappa"], row["family"]),
                                  "interval_plain": row["interval_plain"], "interval_kappa": row["interval_kappa"],
                                  "inside_plain_report_only": row["interval_plain"][0] <= k0 <= row["interval_plain"][1],
                                  "inside_kappa_report_only": row["interval_kappa"][0] <= k1 <= row["interval_kappa"][1]}
        if d["m_check"]["match"]:
            pair_rows.append({"subject": row["subject"], "family": row["family"], "M_plain": row["M_plain"],
                              "M_kappa": row["kappa"]["M_kappa"], "k_plain": k0, "k_kappa": k1})
        else:
            excluded.append(row["point"])
    dv = parts["V4"]
    ks = [b["summary"]["accepted"] for b in dv["bands"]]
    v4_out = {"subject": V4, "M_plain": p["v4"]["M_plain"], "m_check": dv["m_check"], "interval": p["v4"]["interval"],
              "bands": [{"seed_base": b["seed_base"], "summary": b["summary"]} for b in dv["bands"]]}
    v4 = {"ks": ks, "interval": p["v4"]["interval"]} if dv["m_check"]["match"] else None
    if v4 is None:
        excluded.append("V4")
    far_out, far_rows = {}, []
    for row in p["far"]:
        d = parts[row["point"]]
        k = d["plain_summary"]["accepted"]
        far_out[row["point"]] = {"subject": row["subject"], "family": row["family"], "M_plain": row["M_plain"],
                                 "distance": row["distance"], "z_center": row["z_center"], "seed_base": d["seed_base"],
                                 "m_check": d["m_check"], "plain": d["plain_summary"], "interval": row["interval"],
                                 "inside": row["interval"][0] <= k <= row["interval"][1],
                                 "r": resid(k, row["M_plain"], row["family"])}
        if d["m_check"]["match"]:
            far_rows.append({"subject": row["subject"], "k": k, "interval": row["interval"]})
        else:
            excluded.append(row["point"])
    controls = {k: parts[k]["summary"] for k in CONTROL_SEED_BASE}
    sep = controls_separate(parts)
    rep = {"version": VERSION, "generated": generated, "registration": REGISTRATION, "fit": FIT,
           "protocol": {"r": R, "n_x": N_X, "n_g": N_G, "thetas": list(THETAS), "task": TASK, "boot_b": BOOT_B,
                        "boot_seed": BOOT_SEED},
           "pairs": pair_out, "v4": v4_out, "far": far_out, "controls": controls, "controls_separate": sep,
           "check_rule": CHECK_RULE, "excluded_m_mismatch": excluded}
    if not sep:
        rep["judgement"] = None
        rep["judgement_blocked_by"] = ["controls"]
    else:
        rep["judgement"] = judge(pair_rows, v4, far_rows)
    return rep
