"""(T6) の実測: THEORY-TRUST.md 第8.14節(rev2、予測 P14)の実行。REV2-COMPLETION.md 第6.1節の採決(決定65)による。

本モジュールは既存の m1h・m2・m2r・m2r2・t1〜t5・rev1 と FREEZE.md・FREEZE-T1〜T5.md・FREEZE-REV1.md のブロックを変更しない。
- 登録: THEORY-TRUST.md 第8.14節(P14)。当てはめ値は第8.10節(rev1)の値のまま、(rho) だけ +0.8494(第10.9節)。
- (kappa) ペア19組: rev1 の32被験体のうち (T5) で使っていない12被験体と、第8.13節の母集団の外の7被験体
  ((kappa) なしの受理数を測っていない既存の被験体のうち、(T5) の遠方増点を除き、両腕が非飽和の (kappa) 段を持つもの)。
  段の選び方は第8.12節と同じで、分母だけ rev2 の値(0.0043998)。両腕を同一の提案乱数種で測る。
- 新規学習は行わない(部品と同じ乱数種・学習長での学習し直しのみ)。
"""
import math
import os

from . import m2r, rev1, t4, t5

VERSION = "t6-2026-12-18"
ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), ".."))
RESULTS = "t6-results"
TASK = m2r.TASK
R = m2r.R
N_X = m2r.N_X
N_G = m2r.N_G
THETAS = m2r.THETAS
TAU = t5.TAU
SUPPORTED = t5.SUPPORTED
NOT_SUPPORTED = t5.NOT_SUPPORTED
BOTH3X = t5.BOTH3X
UNSAT = t5.UNSAT

# ---- rev2 の当てはめ値(第8.14節。rev1 の値に (rho) だけ +0.8494) ----
FIT = {**t5.FIT, "rho": 0.8494}

# ---- 登録値の写し(THEORY-TRUST.md 第8.14節、封印コミット 3e11b8f。REV2-COMPLETION.md 第7節) ----
REGISTRATION = {"document": "THEORY-TRUST.md", "section": "8.14", "version": "theory-trust-rev2-2026-12-18",
                "commit": "3e11b8fbe63f0098591a8b7583949df0994644dd",
                "block_sha256": "8cf8396bf9ffeb8da36ba2395571fb4f3e98223a35cea68d26c44a2bd5fb51e8",
                "file_sha256_at_seal": "05213ebbff63f1cede6d8143638b524ce8ba382ffa77faf5ead8c4052e562c79"}

N_MAX_PAIRS = 19
RHO_REGISTERED = 0.8494
Z975 = t5.Z975
D_DENOMINATOR_REGISTERED = 0.0043998  # 第8.14節の表示(小数7桁)

SEED_START = 140000
SEED_STEP = 500
CONTROL_SEED_BASE = {"control_pos": 150000, "control_neg": 150500}
BOOT_SEED = 151000  # (P14) の推定値の報告用ブートストラップ区間(判定には使わない)
BOOT_B = t5.BOOT_B
EXISTING_BANDS = t5.EXISTING_BANDS + ((120000, 136999),)

# ---- 登録ブロックの表(第8.14節と同じ。plan(ROOT) の出力の写し) ----
# (点, 被験体, M, 段, lambda, M_kappa, 基点, 区間(なし), 区間(付き))
PAIRS_TABLE = (
    ("J1", "both3x_k56", 0.181518, "affine20", 0.01, 0.145853, 140000, (16, 197), (163, 438)),
    ("J2", "both3x_k78", 0.114954, "hidden96x2", 0.0, 0.130835, 140500, (392, 495), (279, 480)),
    ("J3", "both3x_k42", 0.124576, "linear12", 0.0, 0.133453, 141000, (327, 488), (259, 475)),
    ("J4", "width2x_k27", 0.158819, "linear12", 0.0, 0.167529, 141500, (40, 289), (20, 220)),
    ("J5", "width2x_k32", 0.159830, "affine18", 0.0, 0.168410, 142000, (37, 281), (19, 213)),
    ("J6", "width2x_k33", 0.174212, "affine18", 0.0, 0.182755, 142500, (11, 169), (5, 112)),
    ("J7", "both3x_k80", 0.123298, "affine20", 0.0, 0.131785, 143000, (337, 490), (272, 478)),
    ("J8", "both3x_k47", 0.139858, "affine18", 0.0, 0.131514, 143500, (208, 459), (274, 479)),
    ("J9", "width2x_k22", 0.149082, "linear12", 0.0, 0.157190, 144000, (77, 361), (45, 302)),
    ("J10", "both3x_k82", 0.133379, "hidden384", 0.0, 0.140964, 144500, (259, 475), (199, 455)),
    ("J11", "both3x_k48", 0.124726, "linear12", 0.01, 0.132206, 145000, (326, 488), (269, 477)),
    ("J12", "both2x_s10500", 0.181053, "hidden24", 0.0, 0.173940, 145500, (6, 123), (12, 171)),
    ("J13", "both3x_k58", 0.117689, "linear12", 0.0, 0.124003, 146000, (375, 494), (332, 489)),
    ("J14", "width3x_s9000", 0.179670, "affine20", 0.01, 0.173552, 146500, (7, 131), (12, 174)),
    ("J15", "both3x_k64", 0.132869, "affine20", 0.01, 0.138534, 147000, (263, 476), (218, 463)),
    ("J16", "both3x_k50", 0.130618, "affine18", 0.0, 0.136146, 147500, (281, 480), (237, 469)),
    ("J17", "both3x_k70", 0.128708, "hidden384", 0.0, 0.133395, 148000, (296, 483), (259, 475)),
    ("J18", "width3x_s7200", 0.181232, "affine20", 0.01, 0.184850, 148500, (6, 121), (4, 100)),
    ("J19", "width1p5x", 0.181457, "affine20", 0.01, 0.184373, 149000, (6, 120), (4, 103)),
)
REV1_REMAINING = ("both3x_k42", "both3x_k47", "both3x_k48", "both3x_k50", "both3x_k64", "both3x_k70", "both3x_k80",
                  "both3x_k82", "width2x_k22", "width2x_k27", "width2x_k32", "width2x_k33")
OUTSIDE = ("both3x_k56", "both3x_k58", "both3x_k78", "width3x_s9000", "width3x_s7200", "both2x_s10500", "width1p5x")
P14_INTERVAL_N19 = (0.6434, 0.9407)  # 登録ブロックの表示(小数4桁)

CHECK_RULE = ("学習し直した被験体の恒等段の一貫性(検定標本の掃引角最大、小数6桁)が登録表の M・M_kappa と一致しない被験体は、"
              "判定に入れず報告だけにする(THEORY-TRUST.md 第8.14節)")
SPLIT_RULE = ("報告用(判定外): 判定に入れた組を |M_kappa - M| の小さい順(同点は点の順)に並べ、前から ceil(n/2) 組を"
              "「小さい半分」、残りを「大きい半分」として、それぞれの残差相関を出す。族別((kappa) なしと付きの組が4組以上の族)も出す。"
              "(T5) の20組と合わせた組(rev1 の位置曲線の残差、(rho) は残差に入らない)でも同じ分け方で出す")

family = t5.family
Phi = t5.Phi
z_center = t5.z_center
interval_of = t5.interval_of
resid = t5.resid
pearson = t5.pearson


def d_denominator() -> float:
    """第10.4節の分母 s*sigma*sqrt(2-2rho) の rev2 の値(0.0043998)。"""
    return (1.0 / FIT["b"]) * FIT["sigma"] * math.sqrt(2.0 - 2.0 * FIT["rho"])


def pair_stage(mat: dict):
    """第8.12節と同じ段の選び方(t5.pair_stage)で、分母だけ rev2 の値。"""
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
        m1 = round(t5.t2.cons_max(st["per_theta"]), 6)
        l1 = Phi(z_center(m1, fam))
        if not (UNSAT[0] <= l1 <= UNSAT[1]):
            continue
        d = abs(m1 - m0) / den
        key = (-d, float(st["lam"]), i)
        if best is None or key < best[0]:
            best = (key, {"rung": st["rung"], "lam": float(st["lam"]), "stage_verdict": st["verdict"], "M_kappa": m1,
                          "D": d, "loc_plain": l0, "loc_kappa": l1})
    return best and best[1]


def candidates(root: str = ROOT) -> list:
    """候補: rev1 の32被験体のうち (T5) の (kappa) ペアでない被験体(rev1 の表の順)と、(kappa) なしの受理数を
    測っていない既存の被験体のうち (T5) の遠方増点でない被験体(名前の順)。段を持たないものは stage=None。"""
    mats = {m["subject"]: m for m in t4.materials(root)}
    used = {x[1] for x in t5.PAIRS_TABLE}
    far = {x[1] for x in t5.FAR_TABLE}
    out = []
    for i, r in enumerate(rev1.selection(root)):
        if r["subject"] in used:
            continue
        out.append({"group": "rev1", "order": i, "subject": r["subject"], "family": r["family"], "source": r["source"],
                    "file": r["file"], "train": r["train"], "M_plain": r["M_plain"], "stage": pair_stage(mats[r["subject"]])})
    done = t5.measured_subjects(root)
    rest = sorted((m for m in mats.values() if m["subject"] not in done and m["subject"] not in far), key=lambda m: m["subject"])
    for m in rest:
        out.append({"group": "outside", "order": None, "subject": m["subject"], "family": family(m["subject"]),
                    "source": m["source"], "file": m["file"], "train": m["train"], "M_plain": m["M_plain"],
                    "stage": pair_stage(m)})
    return out


def pairs(root: str = ROOT) -> list:
    cand = [c for c in candidates(root) if c["stage"]]
    cand.sort(key=lambda c: (-c["stage"]["D"], 0 if c["group"] == "rev1" else 1, c["order"] or 0, c["subject"]))
    rows = []
    for i, c in enumerate(cand[:N_MAX_PAIRS]):
        rows.append({"point": f"J{i + 1}", "subject": c["subject"], "family": c["family"], "group": c["group"],
                     "source": c["source"], "file": c["file"], "train": c["train"], "M_plain": c["M_plain"],
                     "kappa": c["stage"], "delta_M": abs(c["stage"]["M_kappa"] - c["M_plain"]),
                     "seed_base": SEED_START + SEED_STEP * i,
                     "interval_plain": list(interval_of(c["M_plain"], c["family"])),
                     "interval_kappa": list(interval_of(c["stage"]["M_kappa"], c["family"]))})
    return rows


def plan(root: str = ROOT) -> dict:
    return {"pairs": pairs(root), "controls": dict(CONTROL_SEED_BASE), "boot_seed": BOOT_SEED}


def part_keys(root: str = ROOT) -> list:
    return [r["point"] for r in plan(root)["pairs"]] + list(CONTROL_SEED_BASE)


def seed_bands(root: str = ROOT) -> list:
    p = plan(root)
    bands = [(r["seed_base"], r["seed_base"] + R - 1) for r in p["pairs"]]
    bands += [(b, b + R - 1) for b in CONTROL_SEED_BASE.values()]
    return bands


# ---- 本測定 ----
def _row(key: str, root: str) -> dict:
    return next(r for r in plan(root)["pairs"] if r["point"] == key)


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
    params = _stage_params(row, root)
    ksubj = m2.kappa_subject(subject, row["kappa"]["rung"], params)
    mk = t4.cons_of(ksubj) if check else None
    chk = {"identity_cons_max": mi, "registered_M_plain": row["M_plain"], "kappa_cons_max": mk,
           "registered_M_kappa": row["kappa"]["M_kappa"],
           "match": (mi is not None and round(mi, 6) == round(row["M_plain"], 6)
                     and mk is not None and round(mk, 6) == round(row["kappa"]["M_kappa"], 6))}
    plain = m2r.run_arm(subject, row["seed_base"], r=r, n_x=n_x, n_g=n_g, thetas=thetas)
    kap = m2r.run_arm(ksubj, row["seed_base"], r=r, n_x=n_x, n_g=n_g, thetas=thetas)
    return {**head, "kind": "pair", "row": row, "seed_base": row["seed_base"], "m_check": chk,
            "plain": plain, "plain_summary": m2.arm_summary(plain), "kappa_params_sha": m2r.params_sha(params),
            "with_kappa": kap, "kappa_summary": m2.arm_summary(kap)}


# ---- 判定 ----
def fisher_interval(n: int, rho: float = RHO_REGISTERED) -> tuple:
    return t5.fisher_interval(n, rho)


def boot_rho(xs: list, ys: list) -> dict:
    return t5.boot_rho(xs, ys, b=BOOT_B, seed=BOOT_SEED)


def judge(pair_rows: list) -> dict:
    """pair_rows: [{"subject","family","M_plain","M_kappa","k_plain","k_kappa"}]。恒等段が一致した組だけを渡す。"""
    if len(pair_rows) < 4:
        return {"P14": None}
    xs = [resid(r["k_plain"], r["M_plain"], r["family"]) for r in pair_rows]
    ys = [resid(r["k_kappa"], r["M_kappa"], r["family"]) for r in pair_rows]
    est = pearson(xs, ys)
    lo, hi = fisher_interval(len(pair_rows))
    ok = lo <= est <= hi
    return {"P14": {"n": len(pair_rows), "rho_hat": est, "interval": [lo, hi], "registered_rho": RHO_REGISTERED,
                    "inside": ok, "verdict": SUPPORTED if ok else NOT_SUPPORTED,
                    "residuals": {r["subject"]: [x, y] for r, x, y in zip(pair_rows, xs, ys)},
                    "bootstrap_report_only": boot_rho(xs, ys)}}


def _corr_or_none(xs, ys):
    if len(xs) < 3:
        return None
    try:
        return pearson(xs, ys)
    except ZeroDivisionError:
        return None


def split_report(items: list) -> dict:
    """items: [{"key","family","delta_M","r_plain","r_kappa"}](判定に入れた組、点の順)。報告用(判定外)。"""
    order = sorted(range(len(items)), key=lambda i: (items[i]["delta_M"], i))
    n_small = math.ceil(len(items) / 2)
    halves = {"small": [items[i] for i in order[:n_small]], "large": [items[i] for i in order[n_small:]]}
    out = {}
    for name, grp in halves.items():
        out[name] = {"n": len(grp), "keys": [g["key"] for g in grp],
                     "delta_M_range": [min(g["delta_M"] for g in grp), max(g["delta_M"] for g in grp)] if grp else None,
                     "rho_hat": _corr_or_none([g["r_plain"] for g in grp], [g["r_kappa"] for g in grp])}
    fams = {}
    for g in items:
        fams.setdefault(g["family"], []).append(g)
    out["by_family"] = {f: {"n": len(grp), "rho_hat": _corr_or_none([g["r_plain"] for g in grp], [g["r_kappa"] for g in grp])
                            if len(grp) >= 4 else None} for f, grp in sorted(fams.items())}
    return out


def t5_items(root: str = ROOT) -> list:
    """(T5) の (kappa) ペア20組の残差(t5-results/t5-report.json の受理数から、同じ位置曲線で計算し直す)。"""
    rep = t4._load(root, os.path.join("t5-results", "t5-report.json"))
    items = []
    for x in t5.PAIRS_TABLE:
        p = rep["pairs"][x[0]]
        if not p["m_check"]["match"]:
            continue
        k0, k1 = p["plain"]["accepted"], p["with_kappa"]["accepted"]
        fam = family(x[1])
        items.append({"key": x[0], "family": fam, "delta_M": abs(x[5] - x[2]),
                      "r_plain": resid(k0, x[2], fam), "r_kappa": resid(k1, x[5], fam)})
    return items


def sign_report(rows: list) -> list:
    """報告用(判定外、符号の予言は置いていない): (D)>=2 かつ両腕非飽和の組の受理数の差の向き。
    位置曲線の向きは M の小さい腕の受理数が多い。"""
    out = []
    for r in rows:
        if r["kappa"]["D"] < 2.0:
            continue
        k0, k1 = r["k_plain"], r["k_kappa"]
        sat = k0 in (0, R) or k1 in (0, R)
        direction = 1 if r["kappa"]["M_kappa"] < r["M_plain"] else -1
        obs = (k1 > k0) - (k1 < k0)
        out.append({"point": r["point"], "subject": r["subject"], "D": r["kappa"]["D"], "k_plain": k0, "k_kappa": k1,
                    "curve_direction": direction, "observed_direction": obs, "same": obs == direction, "saturated": sat})
    return out


def controls_separate(parts: dict) -> bool:
    return t5.controls_separate(parts)


def assemble(parts: dict, *, generated=None, root: str = ROOT) -> dict:
    p = plan(root)
    pair_out, pair_rows, excluded, items, sign_rows = {}, [], [], [], []
    for row in p["pairs"]:
        d = parts[row["point"]]
        k0, k1 = d["plain_summary"]["accepted"], d["kappa_summary"]["accepted"]
        r0, r1 = resid(k0, row["M_plain"], row["family"]), resid(k1, row["kappa"]["M_kappa"], row["family"])
        pair_out[row["point"]] = {"subject": row["subject"], "family": row["family"], "group": row["group"],
                                  "M_plain": row["M_plain"], "kappa": row["kappa"], "delta_M": row["delta_M"],
                                  "seed_base": d["seed_base"], "m_check": d["m_check"],
                                  "plain": d["plain_summary"], "with_kappa": d["kappa_summary"], "r_plain": r0, "r_kappa": r1,
                                  "interval_plain": row["interval_plain"], "interval_kappa": row["interval_kappa"],
                                  "inside_plain_report_only": row["interval_plain"][0] <= k0 <= row["interval_plain"][1],
                                  "inside_kappa_report_only": row["interval_kappa"][0] <= k1 <= row["interval_kappa"][1]}
        if d["m_check"]["match"]:
            pair_rows.append({"subject": row["subject"], "family": row["family"], "M_plain": row["M_plain"],
                              "M_kappa": row["kappa"]["M_kappa"], "k_plain": k0, "k_kappa": k1})
            items.append({"key": row["point"], "family": row["family"], "delta_M": row["delta_M"], "r_plain": r0, "r_kappa": r1})
            sign_rows.append({**row, "k_plain": k0, "k_kappa": k1})
        else:
            excluded.append(row["point"])
    controls = {k: parts[k]["summary"] for k in CONTROL_SEED_BASE}
    sep = controls_separate(parts)
    t5i = t5_items(root)
    rep = {"version": VERSION, "generated": generated, "registration": REGISTRATION, "fit": FIT,
           "d_denominator": d_denominator(),
           "protocol": {"r": R, "n_x": N_X, "n_g": N_G, "thetas": list(THETAS), "task": TASK, "boot_b": BOOT_B,
                        "boot_seed": BOOT_SEED},
           "pairs": pair_out, "controls": controls, "controls_separate": sep, "check_rule": CHECK_RULE,
           "excluded_m_mismatch": excluded,
           "report_only": {"split_rule": SPLIT_RULE, "t6": split_report(items),
                           "t5_plus_t6": split_report(t5i + items), "t5_recomputed_rho": _corr_or_none(
                               [g["r_plain"] for g in t5i], [g["r_kappa"] for g in t5i]),
                           "sign_D_ge_2": sign_report(sign_rows)}}
    if not sep:
        rep["judgement"] = None
        rep["judgement_blocked_by"] = ["controls"]
    else:
        rep["judgement"] = judge(pair_rows)
    return rep
