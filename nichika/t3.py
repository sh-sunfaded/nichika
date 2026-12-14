"""第4段階の追加実測(T3): TASK-T3.md(決定40〜42)の実装。

本モジュールは既存の m1h・m2・m2r・m2r2・t1・t2 と FREEZE.md のブロック1〜10を変更しない。
- 新規被験体の探索(判断ゲート(a)での本人の選択「1で新規学習」、2026-12-14):
  T2で該当被験体が出た唯一の系統、両x3(隠れ6層・幅72)・7200ステップを、m2r.candidate_seeds の続きの
  候補番号52〜87(最大36点)で学習し、全12段の容量階梯を走らせる(部品は t3-results/search/、手順は t2.run_ladder_part と同一)。
- 打ち切り規則(実行前に固定): 候補番号の順に4点ずつ走らせ、各4点の後で、T3の新規被験体のうち選定条件
  ((D)>=2 かつ両腕の位置曲線の値が0.05〜0.95)を満たす組を持つ被験体の数を数え、12以上になった4点で止める。
  36点で12に届かなければ判断ゲート(a)で停止する。
- 当てはめ値は THEORY-TRUST.md 第4.1節(theory/trust_flow.py の当てはめ、更新しない)。候補の計算は t2.candidate_rows を使う。
"""
import json
import os

from . import m2r, t2

VERSION = "t3-2026-12-14"
ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), ".."))
RESULTS = "t3-results"
TASK = m2r.TASK

STEPS_B3 = 7200
SEARCH_NUMBERS = tuple(range(52, 88))
BATCH = 4
TARGET_SUBJECTS = 12


def _cand(k: int) -> dict:
    s, t = m2r.candidate_seeds(k)
    return {"key": f"both3x_k{k}", "label": f"両x3(隠れ6層・幅72)・{STEPS_B3}ステップ(候補番号{k})", "sizes": list(t2._B3),
            "steps": STEPS_B3, "seed_subject": s, "seed_train": t, "candidate_number": k}


SEARCH_CANDIDATES = tuple(_cand(k) for k in SEARCH_NUMBERS)
SEARCH_KEYS = tuple(c["key"] for c in SEARCH_CANDIDATES)


def search_candidate(key: str) -> dict:
    return next(c for c in SEARCH_CANDIDATES if c["key"] == key)


def run_ladder_part(key: str, *, use_scorer: bool = False, **kwargs) -> dict:
    """新規被験体の容量階梯(t2.run_ladder_part と同一の手順)。"""
    from .m1h import run_m1h_point

    c = search_candidate(key)
    steps = kwargs.pop("steps", c["steps"])
    part = run_m1h_point(m2r.grid_point(c), TASK, steps=steps, use_scorer=use_scorer, **kwargs)
    return m2r.summarize_ladder({**part, "kind": "ladder", "t3_version": VERSION, "candidate": dict(c)})


def new_sources(root: str = ROOT) -> list:
    out = []
    for key in SEARCH_KEYS:
        p = os.path.join(root, RESULTS, "search", f"ladder_{key}.json")
        if os.path.exists(p):
            with open(p, encoding="utf-8") as fh:
                d = json.load(fh)
            out.append((key, f"{RESULTS}/search", d["identity_per_theta"], d["stages"]))
    return out


def qualifying_subjects(root: str = ROOT, fit=None) -> list:
    """T3の新規被験体のうち選定条件を満たす組を持つ被験体(候補番号順)。"""
    fit = fit or t2.theory_fit(root)
    rows = t2.candidate_rows(new_sources(root), fit)
    q = {r["subject"] for r in rows if r["qualifies"]}
    return [k for k in SEARCH_KEYS if k in q]


# ---- 選定(第4節) ----
# 選定規則: T3の新規被験体のうち選定条件を満たす組を持つ被験体を全て選び、被験体ごとに1組とする
# (被験体の中では(D)が最大の組、同値なら(lambda)の小さい組)。(P6)の区間は(kappa)なしの腕で決まるので、
# 1被験体1組で区間ごとの独立を保つ(第4節3項)。T2で未使用の4組(全部 both3x_k44、T2の U1 と同じ被験体)は
# 判断ゲート(a)での本人の選択(推奨案=新規学習のみ)により使わない。点の名前は V1, V2, ...(T1報告の構成ラベル T1〜T3 と区別)。
SEED_BASE_START = 60000  # 提案乱数種の基点: 選定の順に 60000, 61000, ...(既存 12000〜23770、T1 50000〜52500、T2 53000〜59500 の外)
SELECTION_RULE = t2.SELECTION_RULE


def select_rows(rows: list) -> list:
    sel = t2.select_rows([r for r in rows if r["source"] == f"{RESULTS}/search"])
    out = []
    for i, r in enumerate(sel):
        r = dict(r)
        r["point"] = f"V{i + 1}"
        r["seed_base"] = SEED_BASE_START + 1000 * i
        out.append(r)
    return out


# ---- 累積の被覆(P6) ----
NOMINAL = 0.95
ALPHA_TEST = 0.05


def binom_cdf(x: int, n: int, p: float) -> float:
    import math

    return sum(math.comb(n, k) * p ** k * (1.0 - p) ** (n - k) for k in range(0, x + 1))


def critical_hits(n: int, p: float = NOMINAL, alpha: float = ALPHA_TEST) -> int:
    """片側検定(H0: 被覆確率=0.95、対立: 0.95未満)で棄却となる的中数の上限(これ以下で棄却)。棄却域がなければ -1。"""
    c = -1
    for x in range(0, n + 1):
        if binom_cdf(x, n, p) < alpha:
            c = x
    return c


def prior_intervals(root: str = ROOT) -> list:
    """(T1)(T2)の登録区間8本と実測の受理数(正本の t1-report.json・t2-report.json から数え直す)。"""
    def L(p):
        with open(os.path.join(root, p), encoding="utf-8") as fh:
            return json.load(fh)

    out = []
    t1r = L("t1-results/t1-report.json")
    for k, v in t1r["subjects"].items():
        lo, hi = v["p1_interval"]
        a = v["plain"]["accepted"]
        out.append({"task": "T1", "subject": k, "interval": [lo, hi], "accepted": a, "inside": lo <= a <= hi})
    t2r = L("t2-results/t2-report.json")
    for k, v in t2r["subjects"].items():
        lo, hi = v["p4_interval"]
        a = v["plain"]["accepted"]
        out.append({"task": "T2", "subject": k, "interval": [lo, hi], "accepted": a, "inside": lo <= a <= hi})
    return out


# ---- 登録値の写し(THEORY-TRUST.md 第8.6節、封印コミットのあとに書き写した値。実測の前に凍結する) ----
REGISTRATION = {"document": "THEORY-TRUST.md", "section": "8.6", "commit": "24e94c8beb95b2683679f321fec801a041bfc899",
                "block_sha256": "bbbc0dd87eb7bb40c63eab063b102f6af13d468231bec58230e84103bf865cd2",
                "file_sha256_at_seal": "35ed744152ed2f4fe87e97807dce75e488fe6327a05dedaa95f8d8d2f10e6764"}
SELECTION = (
    {"point": "V1", "subject": "both3x_k69", "source": "t3-results/search", "rung": "affine20", "lam": 0.0,
     "M_plain": 0.167423, "M_kappa": 0.131403, "D": 5.1579, "phi_D": 1.0,
     "sign_pred": 1, "seed_base": 60000},
    {"point": "V2", "subject": "both3x_k74", "source": "t3-results/search", "rung": "affine20", "lam": 0.1,
     "M_plain": 0.170848, "M_kappa": 0.140979, "D": 4.2771, "phi_D": 1.0,
     "sign_pred": 1, "seed_base": 61000},
    {"point": "V3", "subject": "both3x_k81", "source": "t3-results/search", "rung": "affine18", "lam": 0.01,
     "M_plain": 0.16485, "M_kappa": 0.14191, "D": 3.2849, "phi_D": 0.9995,
     "sign_pred": 1, "seed_base": 62000},
    {"point": "V4", "subject": "both3x_k83", "source": "t3-results/search", "rung": "affine20", "lam": 0.1,
     "M_plain": 0.155001, "M_kappa": 0.132786, "D": 3.1811, "phi_D": 0.9993,
     "sign_pred": 1, "seed_base": 63000},
    {"point": "V5", "subject": "both3x_k55", "source": "t3-results/search", "rung": "affine20", "lam": 0.1,
     "M_plain": 0.149626, "M_kappa": 0.127547, "D": 3.1616, "phi_D": 0.9992,
     "sign_pred": 1, "seed_base": 64000},
    {"point": "V6", "subject": "both3x_k68", "source": "t3-results/search", "rung": "hidden384", "lam": 0.0,
     "M_plain": 0.122392, "M_kappa": 0.141959, "D": 2.8019, "phi_D": 0.9975,
     "sign_pred": -1, "seed_base": 65000},
    {"point": "V7", "subject": "both3x_k66", "source": "t3-results/search", "rung": "hidden192x2", "lam": 0.0,
     "M_plain": 0.129453, "M_kappa": 0.148006, "D": 2.6567, "phi_D": 0.9961,
     "sign_pred": -1, "seed_base": 66000},
    {"point": "V8", "subject": "both3x_k52", "source": "t3-results/search", "rung": "affine20", "lam": 0.1,
     "M_plain": 0.144776, "M_kappa": 0.127392, "D": 2.4893, "phi_D": 0.9936,
     "sign_pred": 1, "seed_base": 67000},
    {"point": "V9", "subject": "both3x_k62", "source": "t3-results/search", "rung": "linear14", "lam": 0.01,
     "M_plain": 0.130021, "M_kappa": 0.145934, "D": 2.2787, "phi_D": 0.9887,
     "sign_pred": -1, "seed_base": 68000},
    {"point": "V10", "subject": "both3x_k57", "source": "t3-results/search", "rung": "affine20", "lam": 0.0,
     "M_plain": 0.15243, "M_kappa": 0.136919, "D": 2.2211, "phi_D": 0.9868,
     "sign_pred": 1, "seed_base": 69000},
    {"point": "V11", "subject": "both3x_k73", "source": "t3-results/search", "rung": "affine20", "lam": 0.1,
     "M_plain": 0.141307, "M_kappa": 0.125919, "D": 2.2035, "phi_D": 0.9862,
     "sign_pred": 1, "seed_base": 70000},
    {"point": "V12", "subject": "both3x_k75", "source": "t3-results/search", "rung": "hidden96x2", "lam": 0.0,
     "M_plain": 0.123896, "M_kappa": 0.13842, "D": 2.0798, "phi_D": 0.9812,
     "sign_pred": -1, "seed_base": 71000},
    {"point": "V13", "subject": "both3x_k67", "source": "t3-results/search", "rung": "affine20", "lam": 0.01,
     "M_plain": 0.146601, "M_kappa": 0.132353, "D": 2.0402, "phi_D": 0.9793,
     "sign_pred": 1, "seed_base": 72000},
)  # 選定した組(THEORY-TRUST.md 第8.6節の選定表と同じ。被験体ごとに1組)
P6_INTERVALS = {
    "both3x_k69": (19, 166),
    "both3x_k74": (11, 139),
    "both3x_k81": (28, 192),
    "both3x_k83": (84, 295),
    "both3x_k55": (131, 345),
    "both3x_k68": (399, 494),
    "both3x_k66": (339, 480),
    "both3x_k52": (176, 394),
    "both3x_k62": (333, 478),
    "both3x_k57": (103, 323),
    "both3x_k73": (219, 418),
    "both3x_k75": (387, 491),
    "both3x_k67": (160, 377),
}  # (P6)(a) の95%予測区間(受理数、端を含む)
P5_EXPECTED = 12.9073  # 登録した期待個数(各点の Phi(D) の和、小数4桁の登録値)
P6_CRITICAL = 17  # 累積 N = 21 本の棄却域の上限(X <= この値で棄却)
CONTROL_SEED_BASE = {"control_pos": 73000, "control_neg": 74000}  # 選定点の基点(60000〜72499)の後
BOOT_SEED = 74500


# ---- 本測定(第6節、(T1)(T2)の作法を踏襲) ----
R = m2r.R
N_X = m2r.N_X
N_G = m2r.N_G
THETAS = m2r.THETAS
SUPPORTED = t2.SUPPORTED
NOT_SUPPORTED = t2.NOT_SUPPORTED
UNDECIDABLE = t2.UNDECIDABLE
MATCH = t2.MATCH
MISMATCH = t2.MISMATCH
CHECK_RULE = t2.CHECK_RULE


def train_subject(row: dict, *, steps=None):
    """予測対象の被験体を探索部品と同じ乱数種・学習長で学習し直す(第4節5項)。"""
    return m2r.train_candidate(search_candidate(row["subject"]), steps=steps)


def run_part(key: str, *, r: int = R, n_x: int = N_X, n_g: int = N_G, thetas=THETAS, steps=None, check: bool = True, root: str = ROOT) -> dict:
    """部品1つ。選定点は学習し直して(M)を照合し、(kappa)なし/付きを同一の提案乱数種で測る。対照は(M2)と同一の被験体。"""
    from . import m2

    if key in CONTROL_SEED_BASE:
        base = CONTROL_SEED_BASE[key]
        arm = m2r.run_arm(m2.control_subject(key), base, r=r, n_x=n_x, n_g=n_g, thetas=thetas)
        return {"version": VERSION, "kind": "control", "part_key": key, "r": r, "seed_base": base, "arm": arm, "summary": m2.arm_summary(arm)}
    row = selection_row(key)
    params = t2.stage_params(row, root)
    subject = train_subject(row, steps=steps)
    ksubj = m2.kappa_subject(subject, row["rung"], params)
    chk = t2.m_check(subject, ksubj, row) if check else None
    base = row["seed_base"]
    plain = m2r.run_arm(subject, base, r=r, n_x=n_x, n_g=n_g, thetas=thetas)
    kap = m2r.run_arm(ksubj, base, r=r, n_x=n_x, n_g=n_g, thetas=thetas)
    return {"version": VERSION, "kind": "subject", "part_key": key, "selection": dict(row), "r": r, "n_x": n_x, "n_g": n_g,
            "thetas": list(thetas), "seed_base": base, "m_check": chk, "kappa_params_sha": m2r.params_sha(params),
            "plain": plain, "with_kappa": kap, "plain_summary": m2.arm_summary(plain), "kappa_summary": m2.arm_summary(kap),
            "difference": m2.paired_difference(plain, kap, b=m2r.BOOT_B, seed=BOOT_SEED)}


def selection_row(subject: str) -> dict:
    return next(r for r in SELECTION if r["subject"] == subject)


def judge(parts: dict, root: str = ROOT) -> dict:
    p5 = {r["subject"]: t2.sign_outcome(parts[r["subject"]]["difference"], r["sign_pred"]) for r in SELECTION}
    matches = sum(1 for v in p5.values() if v == MATCH)
    p5v = SUPPORTED if matches >= P5_EXPECTED else NOT_SUPPORTED
    inside = {}
    for r in SELECTION:
        k = parts[r["subject"]]["plain_summary"]["accepted"]
        lo, hi = P6_INTERVALS[r["subject"]]
        inside[r["subject"]] = lo <= k <= hi
    prior = prior_intervals(root)
    n = len(prior) + len(inside)
    hits = sum(p["inside"] for p in prior) + sum(inside.values())
    pval = binom_cdf(hits, n, NOMINAL)
    rejected = hits <= P6_CRITICAL
    p6v = SUPPORTED if all(inside.values()) and not rejected else NOT_SUPPORTED
    return {"P5": {"per_point": p5, "matches": matches, "expected": P5_EXPECTED, "verdict": p5v},
            "P6": {"inside": inside, "cumulative": {"n": n, "hits": hits, "critical_hits": P6_CRITICAL, "p_value": pval, "rejected": rejected,
                                                     "prior": prior}, "verdict": p6v}}


def controls_separate(parts: dict) -> bool:
    return t2.controls_separate(parts)


def assemble(parts: dict, *, generated=None, root: str = ROOT) -> dict:
    subjects, blocked = {}, []
    for row in SELECTION:
        p = parts[row["subject"]]
        if not (p["m_check"] and p["m_check"]["match"]):
            blocked.append(row["subject"])
        subjects[row["subject"]] = {"selection": row, "seed_base": p["seed_base"], "m_check": p["m_check"], "kappa_params_sha": p["kappa_params_sha"],
                                    "plain": p["plain_summary"], "with_kappa": p["kappa_summary"], "difference": p["difference"],
                                    "p6_interval": list(P6_INTERVALS[row["subject"]])}
    controls = {k: parts[k]["summary"] for k in CONTROL_SEED_BASE}
    sep = controls_separate(parts)
    rep = {"version": VERSION, "generated": generated, "registration": REGISTRATION,
           "protocol": {"r": R, "n_x": N_X, "n_g": N_G, "thetas": list(THETAS), "task": TASK, "boot_b": m2r.BOOT_B, "boot_seed": BOOT_SEED},
           "subjects": subjects, "controls": controls, "controls_separate": sep, "check_rule": CHECK_RULE}
    if blocked or not sep:
        rep["judgement"] = None
        rep["judgement_blocked_by"] = blocked + ([] if sep else ["controls"])
    else:
        rep["judgement"] = judge(parts, root)
    return rep


def registration_numbers(rows, root: str = ROOT) -> dict:
    """第8.2節・第8.4節と同じ計算法((theory/trust_flow.py) の predict、乱数種41400、4000回)。当てはめ値は更新しない。"""
    out = t2.registration_numbers(rows, root)
    n = len(prior_intervals(root)) + len(rows)
    out["p6_n"] = n
    out["p6_critical"] = critical_hits(n)
    return out
