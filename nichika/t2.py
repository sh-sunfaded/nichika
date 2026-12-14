"""第4段階の追加実測(T2): TASK-T2.md(決定37〜39)の実装。

本モジュールは既存の m1h・m2・m2r・m2r2・t1 と FREEZE.md のブロック1〜10を変更しない。
- 新規被験体の探索(判断ゲート(a)での本人の選択「新規学習する」「16点にして」、2026-12-14):
  幅x2(隠れ2層・幅48)・19200ステップを、m2r.candidate_seeds の続きの候補番号20〜35で学習し、
  (M2R)と同一の全12段の容量階梯を走らせる(部品は t2-results/search/)。
- 高(D)構成の選定(TASK-T2.md 第4節): 判定(A)の段(段x(lambda))ごとに (D) と両腕の位置曲線の値を計算する。
  当てはめ値は THEORY-TRUST.md 第4.1節(theory/trust_flow.py の当てはめ、更新しない)。
"""
import json
import math
import os

from . import m2r

VERSION = "t2-2026-12-14"
ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), ".."))
RESULTS = "t2-results"
TASK = m2r.TASK

_W2 = [8, 48, 48, 4]
STEPS_W2 = 19200
NEW_CANDIDATE_NUMBERS = tuple(range(20, 36))


def _cand(k: int) -> dict:
    s, t = m2r.candidate_seeds(k)
    return {"key": f"width2x_k{k}", "label": f"幅x2(隠れ2層・幅48)・19200ステップ(候補番号{k})", "sizes": list(_W2),
            "steps": STEPS_W2, "seed_subject": s, "seed_train": t, "candidate_number": k}


NEW_CANDIDATES = tuple(_cand(k) for k in NEW_CANDIDATE_NUMBERS)
NEW_KEYS = tuple(c["key"] for c in NEW_CANDIDATES)


def new_candidate(key: str) -> dict:
    return next(c for c in NEW_CANDIDATES if c["key"] == key)


# ---- 拡大(判断ゲート(a)の2回目での本人の選択「推奨案で拡大して」、2026-12-14) ----
# 推奨案: 両x3(隠れ6層・幅72)の学習長の短縮。理由: 判定(A)の段の(M)が恒等段より大きく動く(|ΔM|最大0.020、D最大2.89)のは
# 両x3だけだが、19200ステップでは恒等段の(M)=0.086で位置曲線が飽和している。学習を短くして恒等段の(M)を非飽和の窓
# (位置曲線0.95〜0.05、M約0.120〜0.177)の下側に上げれば、(kappa)で(M)が上がる向きの組が非飽和のまま(D)>=2に届きうる。
# (A)の段は検定一貫性が閾値0.15以下なので、上がる向きの組の両腕が窓に入るには恒等段の(M)が約0.120〜0.136にある必要がある。
# 手順: (1)学習長の下見(screen、候補番号36〜39、恒等段の(M)だけを測る) (2)恒等段の(M)が目標0.128に最も近く、
# かつ0.1202〜0.136に入る学習長を1つ選ぶ(入る長さがなければゲート(a)で停止) (3)その学習長で乱数種違い12点
# (候補番号40〜51)の全12段の容量階梯を走らせる。採番は m2r.candidate_seeds の続き。
_B3 = [8, 72, 72, 72, 72, 72, 72, 4]
SCREEN_STEPS_B3 = {36: 7200, 37: 9600, 38: 12000, 39: 14400}
SCREEN_TARGET_M = 0.128
SCREEN_RANGE_M = (0.1202, 0.136)
EXPAND_NUMBERS = tuple(range(40, 52))


def _cand_b3(k: int, steps: int, prefix: str) -> dict:
    s, t = m2r.candidate_seeds(k)
    return {"key": f"{prefix}_k{k}", "label": f"両x3(隠れ6層・幅72)・{steps}ステップ(候補番号{k})", "sizes": list(_B3),
            "steps": steps, "seed_subject": s, "seed_train": t, "candidate_number": k}


SCREEN_CANDIDATES = tuple(_cand_b3(k, st, f"both3x_s{st}") for k, st in SCREEN_STEPS_B3.items())
SCREEN_KEYS = tuple(c["key"] for c in SCREEN_CANDIDATES)


def choose_expand_steps(screens: dict):
    """下見の結果(キー→恒等段の(M))から学習長を選ぶ。範囲内がなければ None。"""
    best = None
    for c in SCREEN_CANDIDATES:
        m = screens.get(c["key"])
        if m is None or not (SCREEN_RANGE_M[0] <= m <= SCREEN_RANGE_M[1]):
            continue
        if best is None or abs(m - SCREEN_TARGET_M) < abs(best[1] - SCREEN_TARGET_M):
            best = (c["steps"], m)
    return None if best is None else best[0]


def expand_candidates(steps: int) -> tuple:
    return tuple(_cand_b3(k, steps, "both3x") for k in EXPAND_NUMBERS)


EXPAND_STEPS_FILE = "expand_steps.json"


def expand_steps(root: str = ROOT):
    path = os.path.join(root, RESULTS, "search", EXPAND_STEPS_FILE)
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)["steps"]


def all_candidates(root: str = ROOT) -> tuple:
    st = expand_steps(root)
    return NEW_CANDIDATES + SCREEN_CANDIDATES + (expand_candidates(st) if st else ())


def any_candidate(key: str, root: str = ROOT) -> dict:
    return next(c for c in all_candidates(root) if c["key"] == key)


def run_screen_part(key: str) -> dict:
    """学習長の下見: 学習して恒等段の検定標本プロファイルだけを測る(m2r.run_screen_part と同一の手順)。"""
    from .m1f import _stage_block
    from .m1g import identity_profile_of
    from .m1h import subject_scale
    from .verdict import classify

    c = next(c for c in SCREEN_CANDIDATES if c["key"] == key)
    subject = m2r.train_candidate(c)
    prof = identity_profile_of(subject, TASK)
    blk = _stage_block(prof)
    cm = m2r.consistency_max(blk)
    return {"version": VERSION, "kind": "screen", "candidate": dict(c), "steps": c["steps"], "scale": subject_scale(m2r.grid_point(c)),
            "identity_per_theta": blk, "identity_verdict": classify(prof), "identity_cons_max": cm}


def run_ladder_part(key: str, *, use_scorer: bool = False, **kwargs) -> dict:
    """新規被験体の容量階梯(m2r2.run_ladder_part と同一の手順)。部品は恒等段のプロファイルも持つ。"""
    from .m1h import run_m1h_point

    c = any_candidate(key)
    steps = kwargs.pop("steps", c["steps"])
    part = run_m1h_point(m2r.grid_point(c), TASK, steps=steps, use_scorer=use_scorer, **kwargs)
    return m2r.summarize_ladder({**part, "kind": "ladder", "t2_version": VERSION, "candidate": dict(c)})


# ---- 高(D)構成の選定(第4節) ----
TAU = 0.15
FIT = {"beta": 0.00141, "s": 0.01724, "sigma": 0.276, "rho": -0.075}  # THEORY-TRUST.md 第4.1節の表記値(報告用)
D_MIN = 2.0
UNSAT = (0.05, 0.95)


def _Phi(z: float) -> float:
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def theory_fit(root: str = ROOT) -> dict:
    """theory/trust_flow.py の当てはめ(既存12腕、更新なし)の値を取り出す。"""
    import importlib.util

    spec = importlib.util.spec_from_file_location("trust_flow_t2", os.path.join(root, "theory", "trust_flow.py"))
    tf = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tf)
    arms = tf.existing_arms(root)
    xs = [tf.TAU - r["M"] for r in arms]
    a, b = tf.fit_probit(xs, [r["k"] for r in arms], [r["n"] for r in arms])
    res = tf.residuals(arms, a, b)
    sd = tf.random_effect_sd(res)
    rho, _ = tf.paired_residual_corr(res)
    return {"a": a, "b": b, "beta": -a / b, "s": 1.0 / b, "sigma": sd, "rho": rho, "tf": tf, "arms": arms}


def cons_max(per_theta: dict) -> float:
    return max(v["consistency_med"] for v in per_theta.values())


def candidate_rows(sources, fit: dict) -> list:
    """sources: [(被験体, 出所, identity_per_theta, stages)]。判定(A)の段ごとに (D) と位置曲線の値。"""
    a, b, sd, rho = fit["a"], fit["b"], fit["sigma"], fit["rho"]
    sd_diff = sd * math.sqrt(2.0 - 2.0 * rho)
    rows = []
    for subj, src, ident, stages in sources:
        m0 = cons_max(ident)
        for st in stages:
            if st["verdict"] != "A":
                continue
            m1 = cons_max(st["per_theta"])
            a0 = _Phi(a + b * (TAU - m0))
            a1 = _Phi(a + b * (TAU - m1))
            D = abs(b * (m1 - m0)) / sd_diff
            rows.append({"subject": subj, "source": src, "rung": st["rung"], "lam": st["lam"], "M_plain": m0, "M_kappa": m1,
                         "delta_M": m1 - m0, "D": D, "loc_plain": a0, "loc_kappa": a1, "phi_D": _Phi(D),
                         "location_term_sign": (1 if m1 < m0 else -1 if m1 > m0 else 0),
                         "qualifies": D >= D_MIN and UNSAT[0] <= a0 <= UNSAT[1] and UNSAT[0] <= a1 <= UNSAT[1]})
    return rows


def existing_sources(root: str = ROOT) -> list:
    import glob

    def L(p):
        with open(os.path.join(root, p), encoding="utf-8") as fh:
            return json.load(fh)

    out = []
    h = L("m1h-results/m1h-report.json")
    g = L("m1g-results/m1g-report.json")
    prod = next(t for t in h["tasks"] if t["task"] == "product")
    for p in prod["points"]:
        k = p["point_key"]
        part = L(f"m1h-results/parts/{k}_product.json")
        out.append((k, "m1h-results/parts", part["identity_per_theta"], part["stages"]))
        for q in (q for t in g["tasks"] if t["task"] == "product" for q in t["points"] if q["point_key"] == k):
            out.append((k, "m1g-results/m1g-report.json", q["identity_per_theta"], q["stages"]))
    for f in sorted(glob.glob(os.path.join(root, "m2r-results", "search", "ladder_*.json"))):
        with open(f, encoding="utf-8") as fh:
            d = json.load(fh)
        out.append((d["point_key"], "m2r-results/search", d["identity_per_theta"], d["stages"]))
    return out


def new_sources(root: str = ROOT) -> list:
    out = []
    for key in (c["key"] for c in all_candidates(root)):
        p = os.path.join(root, RESULTS, "search", f"ladder_{key}.json")
        if os.path.exists(p):
            with open(p, encoding="utf-8") as fh:
                d = json.load(fh)
            out.append((key, f"{RESULTS}/search", d["identity_per_theta"], d["stages"]))
    return out


# ---- 本測定(第6節、(T1)と(M2R)の作法を踏襲) ----
# 選定表・提案乱数種の基点・登録の値は FREEZE-T2.md で凍結する(下の定数がその写し)。
REGISTRATION = {"document": "THEORY-TRUST.md", "section": "8.4", "commit": "016635d4a01dd6de17e9a8b3673fabc126adfbdd",
                "block_sha256": "4e2bd088e3cadf4ad7d4a2f74c7343143e646142b6bca35afa420f354b63ba8e",
                "file_sha256_at_seal": "e8002c9bef4db0a8fe802deec851a8a8d2d5837789fed600273ea49f8e478b3b"}
SELECTION = (
    {"point": "U1", "subject": "both3x_k44", "source": "t2-results/search", "rung": "hidden24", "lam": 0.0,
     "M_plain": 0.125533, "M_kappa": 0.148842, "D": 3.3377, "phi_D": 0.9996,
     "sign_pred": -1, "seed_base": 53000},
    {"point": "U2", "subject": "both3x_k41", "source": "t2-results/search", "rung": "hidden384", "lam": 0.0,
     "M_plain": 0.127432, "M_kappa": 0.149819, "D": 3.2057, "phi_D": 0.9993,
     "sign_pred": -1, "seed_base": 54000},
    {"point": "U3", "subject": "width2x", "source": "m1g-results/m1g-report.json", "rung": "affine20", "lam": 0.1,
     "M_plain": 0.166747, "M_kappa": 0.14727, "D": 2.789, "phi_D": 0.9974,
     "sign_pred": 1, "seed_base": 55000},
    {"point": "U4", "subject": "both3x_k46", "source": "t2-results/search", "rung": "hidden192x2", "lam": 0.0,
     "M_plain": 0.131674, "M_kappa": 0.147334, "D": 2.2424, "phi_D": 0.9875,
     "sign_pred": -1, "seed_base": 56000},
    {"point": "U5", "subject": "both3x_k45", "source": "t2-results/search", "rung": "linear14", "lam": 0.01,
     "M_plain": 0.126938, "M_kappa": 0.141461, "D": 2.0796, "phi_D": 0.9812,
     "sign_pred": -1, "seed_base": 57000},
)  # 選定した組(THEORY-TRUST.md 第8.4節の選定表と同じ。被験体ごとに1組)
P4_INTERVALS = {
    "both3x_k44": (372, 489),
    "both3x_k41": (358, 486),
    "width2x": (21, 171),
    "both3x_k46": (320, 471),
    "both3x_k45": (362, 485),
}  # subject -> (下端, 上端)(受理数、端を含む。第8.4節で登録)
P3_EXPECTED = 4.965  # 登録した期待個数(各点の Phi(D) の和、小数4桁の登録値)
CONTROL_SEED_BASE = {"control_pos": 58000, "control_neg": 59000}  # 選定点の基点(53000〜57499)の後
BOOT_SEED = 59500

R = m2r.R
N_X = m2r.N_X
N_G = m2r.N_G
THETAS = m2r.THETAS
SUPPORTED = "支持"
NOT_SUPPORTED = "不支持"
UNDECIDABLE = "判定不能"
MATCH = "一致"
MISMATCH = "不一致"
CHECK_RULE = "学習し直した恒等段と(kappa)段の一貫性(検定標本の掃引角最大、小数6桁)が選定表と一致しない点があれば判定を出さない"


def selection_row(subject: str) -> dict:
    return next(r for r in SELECTION if r["subject"] == subject)


def train_subject(row: dict, *, steps=None):
    """予測対象の被験体を探索部品と同じ乱数種・学習長で学習し直す(第4節4項)。"""
    if row["source"] == "m1g-results/m1g-report.json":
        from .m1g import GRID, train_grid_subject

        g = next(g for g in GRID if g["key"] == row["subject"])
        return train_grid_subject(g, TASK, steps=19200 if steps is None else steps)
    return m2r.train_candidate(any_candidate(row["subject"]), steps=steps)


def stage_params(row: dict, root: str = ROOT) -> list:
    """選定した段(段x(lambda))の(kappa)の(params)を部品から読む。"""
    if row["source"] == "m1g-results/m1g-report.json":
        with open(os.path.join(root, "m1g-results", "m1g-report.json"), encoding="utf-8") as fh:
            g = json.load(fh)
        src = next(p for t in g["tasks"] if t["task"] == "product" for p in t["points"] if p["point_key"] == row["subject"])
    else:
        with open(os.path.join(root, row["source"], f"ladder_{row['subject']}.json"), encoding="utf-8") as fh:
            src = json.load(fh)
    st = next(s for s in src["stages"] if s["rung"] == row["rung"] and float(s["lam"]) == float(row["lam"]))
    return list(st["params"])


def m_check(subject, kappa_subj, row: dict) -> dict:
    from .m1f import _stage_block
    from .m1g import identity_profile_of

    mi = m2r.consistency_max(_stage_block(identity_profile_of(subject, TASK)))
    mk = m2r.consistency_max(_stage_block(identity_profile_of(kappa_subj, TASK)))
    return {"identity_cons_max": mi, "kappa_cons_max": mk, "selected_M_plain": row["M_plain"], "selected_M_kappa": row["M_kappa"],
            "match": round(mi, 6) == round(row["M_plain"], 6) and round(mk, 6) == round(row["M_kappa"], 6)}


def run_part(key: str, *, r: int = R, n_x: int = N_X, n_g: int = N_G, thetas=THETAS, steps=None, check: bool = True, root: str = ROOT) -> dict:
    """部品1つ。選定点は学習し直して(M)を照合し、(kappa)なし/付きを同一の提案乱数種で測る。対照は(M2)と同一の被験体。"""
    from . import m2

    if key in CONTROL_SEED_BASE:
        base = CONTROL_SEED_BASE[key]
        arm = m2r.run_arm(m2.control_subject(key), base, r=r, n_x=n_x, n_g=n_g, thetas=thetas)
        return {"version": VERSION, "kind": "control", "part_key": key, "r": r, "seed_base": base, "arm": arm, "summary": m2.arm_summary(arm)}
    row = selection_row(key)
    params = stage_params(row, root)
    subject = train_subject(row, steps=steps)
    ksubj = m2.kappa_subject(subject, row["rung"], params)
    chk = m_check(subject, ksubj, row) if check else None
    base = row["seed_base"]
    plain = m2r.run_arm(subject, base, r=r, n_x=n_x, n_g=n_g, thetas=thetas)
    kap = m2r.run_arm(ksubj, base, r=r, n_x=n_x, n_g=n_g, thetas=thetas)
    return {"version": VERSION, "kind": "subject", "part_key": key, "selection": dict(row), "r": r, "n_x": n_x, "n_g": n_g,
            "thetas": list(thetas), "seed_base": base, "m_check": chk, "kappa_params_sha": m2r.params_sha(params),
            "plain": plain, "with_kappa": kap, "plain_summary": m2.arm_summary(plain), "kappa_summary": m2.arm_summary(kap),
            "difference": m2.paired_difference(plain, kap, b=m2r.BOOT_B, seed=BOOT_SEED)}


def sign_outcome(diff: dict, sign_pred: int) -> str:
    """(P3)の各点: 対応ブートストラップ95%区間が0を跨ぐ(端が0を含む)なら判定不能、それ以外は符号の一致/不一致。"""
    if diff["ci_low"] <= 0.0 <= diff["ci_high"]:
        return UNDECIDABLE
    return MATCH if (1 if diff["ci_low"] > 0.0 else -1) == sign_pred else MISMATCH


def judge(parts: dict) -> dict:
    p3 = {}
    for row in SELECTION:
        p3[row["subject"]] = sign_outcome(parts[row["subject"]]["difference"], row["sign_pred"])
    matches = sum(1 for v in p3.values() if v == MATCH)
    p3v = SUPPORTED if matches >= P3_EXPECTED else NOT_SUPPORTED
    inside = {}
    for row in SELECTION:
        k = parts[row["subject"]]["plain_summary"]["accepted"]
        lo, hi = P4_INTERVALS[row["subject"]]
        inside[row["subject"]] = lo <= k <= hi
    p4v = SUPPORTED if all(inside.values()) else NOT_SUPPORTED
    return {"P3": {"per_point": p3, "matches": matches, "expected": P3_EXPECTED, "verdict": p3v},
            "P4": {"inside": inside, "verdict": p4v}}


def controls_separate(parts: dict) -> bool:
    """対照の完全分離((M2)と同じ形): 陽性は全受理、陰性は全棄却。"""
    pos = parts["control_pos"]["summary"]
    neg = parts["control_neg"]["summary"]
    return pos["accepted"] == pos["n"] and neg["accepted"] == 0


def assemble(parts: dict, *, generated=None) -> dict:
    subjects = {}
    blocked = []
    for row in SELECTION:
        p = parts[row["subject"]]
        if not (p["m_check"] and p["m_check"]["match"]):
            blocked.append(row["subject"])
        subjects[row["subject"]] = {"selection": row, "seed_base": p["seed_base"], "m_check": p["m_check"], "kappa_params_sha": p["kappa_params_sha"],
                                    "plain": p["plain_summary"], "with_kappa": p["kappa_summary"], "difference": p["difference"],
                                    "p4_interval": list(P4_INTERVALS[row["subject"]])}
    controls = {k: parts[k]["summary"] for k in CONTROL_SEED_BASE}
    sep = controls_separate(parts)
    rep = {"version": VERSION, "generated": generated, "registration": REGISTRATION,
           "protocol": {"r": R, "n_x": N_X, "n_g": N_G, "thetas": list(THETAS), "task": TASK, "boot_b": m2r.BOOT_B, "boot_seed": BOOT_SEED},
           "subjects": subjects, "controls": controls, "controls_separate": sep, "check_rule": CHECK_RULE}
    if blocked or not sep:
        rep["judgement"] = None
        rep["judgement_blocked_by"] = blocked + ([] if sep else ["controls"])
    else:
        rep["judgement"] = judge(parts)
    return rep


# ---- 登録の数値(第5節。THEORY-TRUST.md 第8.2節と同じ計算法: theory/trust_flow.py の predict、乱数種41400、4000回) ----
def registration_numbers(rows, root: str = ROOT) -> dict:
    """選定した組から (P4) の予測区間(受理数、端を含む)と (P3) の期待個数を計算する。当てはめ値は更新しない。"""
    import importlib.util

    spec = importlib.util.spec_from_file_location("trust_flow_t2", os.path.join(root, "theory", "trust_flow.py"))
    tf = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tf)
    arms = tf.existing_arms(root)
    targets = [{"name": r["subject"], "M_plain": r["M_plain"], "M_kappa": r["M_kappa"]} for r in rows]
    pred = tf.predict(arms, targets, sims=tf.SIM_DRAWS, seed=tf.SIM_SEED)
    out = {"fit": {k: pred[k] for k in ("beta", "s", "sd_re", "rho")}, "sim_seed": tf.SIM_SEED, "sims": tf.SIM_DRAWS, "points": {}}
    for r in rows:
        t = pred["targets"][r["subject"]]
        lo, hi = t["plain_pi"]
        out["points"][r["subject"]] = {
            "plain_interval": (round(lo * tf.N_PROPOSALS), round(hi * tf.N_PROPOSALS)),
            "alpha_plain_center": t["alpha_plain_center"], "diff_center": t["diff_center"], "diff_pi": t["diff_pi"],
            "D": t["D"], "phi_D": tf.Phi(t["D"]),
        }
    out["expected_matches"] = sum(p["phi_D"] for p in out["points"].values())
    return out


# ---- 選定(第4節2・3項) ----
SELECTION_RULE = (
    "選定規則を満たす組((D)>=2 かつ両腕の位置曲線の値が0.05〜0.95)のある被験体を全て選び、被験体ごとに1組とする"
    "(同じ被験体の(kappa)なしの腕は1本なので、(P4)の点が重複しないように)。被験体の中では(D)が最大の組を採る"
    "(同値なら(lambda)の小さい組)。全被験体を採るので(|Delta M|)の散らばりは候補の全幅になる。"
)
SEED_BASE_START = 53000  # 提案乱数種の基点: 選定の順に 53000, 54000, ...(既存 12000〜23110 と (T1) 50000〜52500 の外)


def select_rows(rows: list) -> list:
    best = {}
    for r in rows:
        if not r["qualifies"]:
            continue
        cur = best.get(r["subject"])
        if cur is None or r["D"] > cur["D"] or (r["D"] == cur["D"] and r["lam"] < cur["lam"]):
            best[r["subject"]] = r
    out = sorted(best.values(), key=lambda r: (-abs(r["delta_M"]), r["subject"]))
    sel = []
    for i, r in enumerate(out):
        sel.append({"subject": r["subject"], "source": r["source"], "rung": r["rung"], "lam": r["lam"], "M_plain": r["M_plain"],
                    "M_kappa": r["M_kappa"], "delta_M": r["delta_M"], "D_candidates": r["D"], "loc_plain": r["loc_plain"],
                    "loc_kappa": r["loc_kappa"], "sign_pred": r["location_term_sign"], "seed_base": SEED_BASE_START + 1000 * i})
    return sel
