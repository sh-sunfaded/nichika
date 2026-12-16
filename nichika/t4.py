"""第4段階の追加実測(T4): TASK-T4.md(決定44)の実装。

本モジュールは既存の m1h・m2・m2r・m2r2・t1・t2・t3 と FREEZE.md のブロック1〜10を変更しない。
- 解剖(第4節): (T3)の外れ2点 (V2)(both3x_k74) と (V4)(both3x_k83) を学習し直し、(kappa)なしの腕を
  提案乱数種の新しい3帯で測る(帯ごとに R=500)。
- 残差増点(第5節): まだ(kappa)なしの受理数を測っていない既存材料(探索部品・下見部品)から20点を選び、
  (kappa)なしの腕を測って逆算余剰(u_g)を加える。新規学習は行わない(判断ゲート(a))。
- (P7): 増点被験体のうち(kappa)ペアの組める点で、(kappa)の効果の符号を予言する((P3)(P5)と同じ閉じた規則)。
- (P8): (V2)(V4)の再測定の受理数が(T3)登録の区間に戻るか。
- 当てはめ値は THEORY-TRUST.md 第4.1節(theory/trust_flow.py の当てはめ、更新しない)。
"""
import glob
import json
import math
import os

from . import m2r, t2, t3

VERSION = "t4-2026-12-16"
ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), ".."))
RESULTS = "t4-results"
TASK = m2r.TASK

R = m2r.R
N_X = m2r.N_X
N_G = m2r.N_G
THETAS = m2r.THETAS
BOOT_B = m2r.BOOT_B
SUPPORTED = t2.SUPPORTED
NOT_SUPPORTED = t2.NOT_SUPPORTED
UNDECIDABLE = t2.UNDECIDABLE
MATCH = t2.MATCH
MISMATCH = t2.MISMATCH
RETURNED = "復帰"
NOT_RETURNED = "非復帰"
TAU = t2.TAU
UNSAT = t2.UNSAT
D_MIN = t2.D_MIN

# ---- 材料の一覧(第5節) ----
# (kappa)なしの受理数を既に測った被験体((M2)(M2R)(T1)(T2)(T3)の本測定)。増点の対象外。
MEASURED = frozenset({
    "both2x", "both3x", "width2x", "width3x",  # (M2)(m1h の格子点)
    "both2x_s10800", "both2x_s11400",  # (M2R)
    "width2x_s21600", "width2x_s19200", "both2x_s10800b",  # (T1)
    "both3x_k44", "both3x_k41", "both3x_k46", "both3x_k45",  # (T2)((width2x) は上の(M2)と同じ被験体)
    "both3x_k69", "both3x_k74", "both3x_k81", "both3x_k83", "both3x_k55", "both3x_k68", "both3x_k66",
    "both3x_k52", "both3x_k62", "both3x_k57", "both3x_k73", "both3x_k75", "both3x_k67",  # (T3)
})
# 乱数種違いの系列(同じ構成・同じ学習長で候補番号だけ違う被験体の並び)。
SEED_SERIES = {"width2x_k": ("t2-results/search",), "both3x_k": ("t2-results/search", "t3-results/search")}
M1H_PRODUCT_STEPS = 19200  # m1h の格子点の学習長(m1f.STEPS)


def family(subject: str) -> str:
    """構成の族(層の数と幅の組)。学習長・乱数種の違いは同じ族にまとめる。"""
    return subject.split("_")[0]


def series_of(subject: str, source: str):
    for prefix, sources in SEED_SERIES.items():
        if subject.startswith(prefix) and source in sources and subject[len(prefix):].isdigit():
            return prefix
    return None


def _load(root: str, rel: str) -> dict:
    with open(os.path.join(root, rel), encoding="utf-8") as fh:
        return json.load(fh)


def _m1h_point(key: str) -> dict:
    from .m1h import GRID

    return next(g for g in GRID if g["key"] == key)


def materials(root: str = ROOT) -> list:
    """既存の探索部品・下見部品の全被験体(恒等段の(M)、段の一覧、学習の指定)。"""
    out = []
    for f in sorted(glob.glob(os.path.join(root, "m1h-results", "parts", "*_product.json"))):
        d = _load(root, os.path.relpath(f, root))
        g = _m1h_point(d["point_key"])
        train = {"sizes": list(g["sizes"]), "seed_subject": g["seed_subject"], "seed_train": g["seed_train"], "steps": M1H_PRODUCT_STEPS}
        out.append({"subject": d["point_key"], "source": "m1h-results/parts", "file": os.path.relpath(f, root), "kind": "ladder",
                    "M_plain": round(t2.cons_max(d["identity_per_theta"]), 6), "stages": d["stages"], "train": train})
    for src in ("m2r-results/search", "t2-results/search", "t3-results/search"):
        ladders = set()
        for f in sorted(glob.glob(os.path.join(root, src, "ladder_*.json"))):
            d = _load(root, os.path.relpath(f, root))
            key = os.path.basename(f)[len("ladder_"):-len(".json")]
            ladders.add(key)
            c = _candidate(key, src, root)
            out.append({"subject": key, "source": src, "file": os.path.relpath(f, root), "kind": "ladder",
                        "M_plain": round(t2.cons_max(d["identity_per_theta"]), 6), "stages": d["stages"], "train": _train(c)})
        for f in sorted(glob.glob(os.path.join(root, src, "screen_*.json"))):
            d = _load(root, os.path.relpath(f, root))
            key = d["candidate"]["key"]
            if key in ladders:
                continue
            out.append({"subject": key, "source": src, "file": os.path.relpath(f, root), "kind": "screen",
                        "M_plain": round(float(d["identity_cons_max"]), 6), "stages": None, "train": _train(d["candidate"])})
    return out


def _candidate(key: str, src: str, root: str) -> dict:
    if src == "m2r-results/search":
        from . import m2r2

        return m2r2.candidate(key)
    if src == "t2-results/search":
        return t2.any_candidate(key, root)
    return t3.search_candidate(key)


def _train(c: dict) -> dict:
    return {"sizes": list(c["sizes"]), "seed_subject": c["seed_subject"], "seed_train": c["seed_train"], "steps": c["steps"]}


def loc_center(m: float, fit: dict) -> float:
    return t2._Phi(fit["a"] + fit["b"] * (TAU - m))


def pair_rows(mat: dict, fit: dict) -> list:
    """(kappa)ペアの候補。THEORY-TRUST.md 第4.3節の規則((D)>=2 かつ両腕の位置曲線の値が0.05〜0.95)を、
    判定の別を問わず全段(段x(lambda))に当てる(第4.3節は判定(A)に限らない。T2/T3の選定は判定(A)に限っていた)。"""
    if not mat["stages"]:
        return []
    a, b, sd, rho = fit["a"], fit["b"], fit["sigma"], fit["rho"]
    sd_diff = sd * math.sqrt(2.0 - 2.0 * rho)
    m0 = mat["M_plain"]
    rows = []
    for st in mat["stages"]:
        m1 = round(t2.cons_max(st["per_theta"]), 6)
        a0, a1 = t2._Phi(a + b * (TAU - m0)), t2._Phi(a + b * (TAU - m1))
        D = abs(b * (m1 - m0)) / sd_diff
        rows.append({"rung": st["rung"], "lam": float(st["lam"]), "stage_verdict": st["verdict"], "M_kappa": m1, "D": D,
                     "loc_plain": a0, "loc_kappa": a1, "sign_pred": (1 if m1 < m0 else -1 if m1 > m0 else 0),
                     "qualifies": D >= D_MIN and UNSAT[0] <= a0 <= UNSAT[1] and UNSAT[0] <= a1 <= UNSAT[1]})
    return rows


def best_pair(mat: dict, fit: dict):
    best = None
    for r in pair_rows(mat, fit):
        if r["qualifies"] and (best is None or r["D"] > best["D"] or (r["D"] == best["D"] and r["lam"] < best["lam"])):
            best = r
    return best


def pool(root: str = ROOT, fit=None) -> list:
    """増点の母集団: (kappa)なしで未測定、かつ恒等段の位置曲線の値が0.05〜0.95(飽和しない)の被験体。"""
    fit = fit or t2.theory_fit(root)
    out = []
    for m in materials(root):
        if m["subject"] in MEASURED:
            continue
        loc = loc_center(m["M_plain"], fit)
        if UNSAT[0] <= loc <= UNSAT[1]:
            out.append({**m, "loc_plain": loc, "pair": best_pair(m, fit), "series": series_of(m["subject"], m["source"])})
    return out


# ---- 選定(第4〜5節) ----
N_INCREMENT = 20
SELECTION_RULE = (
    "母集団=既存の探索部品・下見部品の被験体のうち、(kappa)なしの受理数が未測定で、恒等段の位置曲線の値が0.05〜0.95のもの。"
    "(1)(kappa)ペア((D)>=2 かつ両腕の位置曲線の値が0.05〜0.95、全段から被験体ごとに(D)最大の1組、同値なら(lambda)の小さい組)の"
    "ある被験体を全て、(D)の大きい順に採る。(2)乱数種違いの系列(width2x_k20〜35、both3x_k40〜87)以外の被験体を全て、"
    "出所・被験体名の順に採る。(3)20点に満たない分を、系列 width2x_k と both3x_k から交互に(width2x_k から)、"
    "候補番号の小さい順に補う。点の名前は W1, W2, ...(選定の順)。"
)
INCREMENT_SEED_START = 78000  # W1 の基点。以降 500 ずつ(W20 の帯の終わりは 87999)
SEED_STEP = 500


def select(root: str = ROOT, fit=None) -> list:
    fit = fit or t2.theory_fit(root)
    p = pool(root, fit)
    first = sorted((m for m in p if m["pair"]), key=lambda m: (-m["pair"]["D"], m["subject"]))
    rest = [m for m in p if not m["pair"]]
    second = sorted((m for m in rest if m["series"] is None), key=lambda m: (m["source"], m["subject"]))
    chosen = first + second
    queues = {s: sorted((m for m in rest if m["series"] == s), key=lambda m: int(m["subject"][len(s):])) for s in SEED_SERIES}
    order = list(SEED_SERIES)
    i = 0
    while len(chosen) < N_INCREMENT and any(queues.values()):
        q = queues[order[i % len(order)]]
        if q:
            chosen.append(q.pop(0))
        i += 1
    out = []
    for j, m in enumerate(chosen[:N_INCREMENT]):
        row = {"point": f"W{j + 1}", "subject": m["subject"], "family": family(m["subject"]), "source": m["source"], "file": m["file"],
               "kind": m["kind"], "train": m["train"], "M_plain": m["M_plain"], "loc_plain": round(m["loc_plain"], 4),
               "seed_base": INCREMENT_SEED_START + SEED_STEP * j, "p7": None}
        if m["pair"]:
            pr = m["pair"]
            row["p7"] = {"rung": pr["rung"], "lam": pr["lam"], "stage_verdict": pr["stage_verdict"], "M_kappa": pr["M_kappa"],
                         "D": round(pr["D"], 4), "loc_kappa": round(pr["loc_kappa"], 4), "sign_pred": pr["sign_pred"]}
        out.append(row)
    return out


# ---- 解剖((V2)(V4)の再測定、第4節) ----
REMEASURE = (
    {"point": "V2", "subject": "both3x_k74", "M_plain": 0.170848, "bands": (75000, 75500, 76000), "interval": (11, 139)},
    {"point": "V4", "subject": "both3x_k83", "M_plain": 0.155001, "bands": (76500, 77000, 77500), "interval": (84, 295)},
)  # 区間は THEORY-TRUST.md 第8.6節の (P6)(a) の登録値(t3.P6_INTERVALS と同じ)
CONTROL_SEED_BASE = {"control_pos": 88000, "control_neg": 88500}
BOOT_SEED = 89000
P8_MIN_BANDS = 2  # 3帯のうちこの数以上が区間内なら「復帰」


# ---- 登録値の写し(THEORY-TRUST.md 第8.8節、封印コミットのあとに書き写した値。実測の前に凍結する) ----
REGISTRATION = {"document": "THEORY-TRUST.md", "section": "8.8", "commit": "628e3fccbd3260c87b398b6653a3818adc25bcfe",
                "block_sha256": "f839099f72800984d975a077d525ceb1af88308e58a535e9523507f7e5e94f3c",
                "file_sha256_at_seal": "75ff8e5b017f4496e7b52de2f1fabc510395095817ac790f26b82387617a893f"}
SELECTION = (
    {"point": "W1", "subject": "width2x_k20", "family": "width2x", "source": "t2-results/search", "file": "t2-results/search/ladder_width2x_k20.json", "kind": "ladder", "train": {"sizes": [8, 48, 48, 4], "seed_subject": 22400, "seed_train": 22500, "steps": 19200}, "M_plain": 0.151517, "loc_plain": 0.4327, "seed_base": 78000, "p7": {"rung": "hidden192x2", "lam": 0.0, "stage_verdict": "NON_CLOSURE", "M_kappa": 0.174438, "D": 3.2822, "loc_kappa": 0.0669, "sign_pred": -1}},
    {"point": "W2", "subject": "both2x_s9600", "family": "both2x", "source": "m2r-results/search", "file": "m2r-results/search/ladder_both2x_s9600.json", "kind": "ladder", "train": {"sizes": [8, 48, 48, 48, 48, 4], "seed_subject": 22020, "seed_train": 22120, "steps": 9600}, "M_plain": 0.174059, "loc_plain": 0.0698, "seed_base": 78500, "p7": {"rung": "affine18", "lam": 0.0, "stage_verdict": "NON_CLOSURE", "M_kappa": 0.151516, "D": 3.228, "loc_kappa": 0.4327, "sign_pred": 1}},
    {"point": "W3", "subject": "both3x_k63", "family": "both3x", "source": "t3-results/search", "file": "t3-results/search/ladder_both3x_k63.json", "kind": "ladder", "train": {"sizes": [8, 72, 72, 72, 72, 72, 72, 4], "seed_subject": 23230, "seed_train": 23330, "steps": 7200}, "M_plain": 0.14253, "loc_plain": 0.6375, "seed_base": 79000, "p7": {"rung": "hidden192", "lam": 0.0, "stage_verdict": "NON_CLOSURE", "M_kappa": 0.164, "D": 3.0744, "loc_kappa": 0.1857, "sign_pred": -1}},
    {"point": "W4", "subject": "both3x_k79", "family": "both3x", "source": "t3-results/search", "file": "t3-results/search/ladder_both3x_k79.json", "kind": "ladder", "train": {"sizes": [8, 72, 72, 72, 72, 72, 72, 4], "seed_subject": 23490, "seed_train": 23590, "steps": 7200}, "M_plain": 0.130644, "loc_plain": 0.8511, "seed_base": 79500, "p7": {"rung": "hidden192", "lam": 0.0, "stage_verdict": "NON_CLOSURE", "M_kappa": 0.150382, "D": 2.8264, "loc_kappa": 0.4587, "sign_pred": -1}},
    {"point": "W5", "subject": "both3x_k59", "family": "both3x", "source": "t3-results/search", "file": "t3-results/search/ladder_both3x_k59.json", "kind": "ladder", "train": {"sizes": [8, 72, 72, 72, 72, 72, 72, 4], "seed_subject": 23090, "seed_train": 23190, "steps": 7200}, "M_plain": 0.141109, "loc_plain": 0.6679, "seed_base": 80000, "p7": {"rung": "hidden96x2", "lam": 0.01, "stage_verdict": "NON_CLOSURE", "M_kappa": 0.160086, "D": 2.7174, "loc_kappa": 0.2525, "sign_pred": -1}},
    {"point": "W6", "subject": "both3x_k72", "family": "both3x", "source": "t3-results/search", "file": "t3-results/search/ladder_both3x_k72.json", "kind": "ladder", "train": {"sizes": [8, 72, 72, 72, 72, 72, 72, 4], "seed_subject": 23420, "seed_train": 23520, "steps": 7200}, "M_plain": 0.155664, "loc_plain": 0.3408, "seed_base": 80500, "p7": {"rung": "hidden24", "lam": 0.0, "stage_verdict": "NON_CLOSURE", "M_kappa": 0.171529, "D": 2.2718, "loc_kappa": 0.0917, "sign_pred": -1}},
    {"point": "W7", "subject": "depth3x", "family": "depth3x", "source": "m1h-results/parts", "file": "m1h-results/parts/depth3x_product.json", "kind": "ladder", "train": {"sizes": [8, 24, 24, 24, 24, 24, 24, 4], "seed_subject": 9060, "seed_train": 9160, "steps": 19200}, "M_plain": 0.156716, "loc_plain": 0.3188, "seed_base": 81000, "p7": {"rung": "linear14", "lam": 0.01, "stage_verdict": "NON_CLOSURE", "M_kappa": 0.171914, "D": 2.1763, "loc_kappa": 0.088, "sign_pred": -1}},
    {"point": "W8", "subject": "width2x_k26", "family": "width2x", "source": "t2-results/search", "file": "t2-results/search/ladder_width2x_k26.json", "kind": "ladder", "train": {"sizes": [8, 48, 48, 4], "seed_subject": 22460, "seed_train": 22560, "steps": 19200}, "M_plain": 0.149056, "loc_plain": 0.4893, "seed_base": 81500, "p7": {"rung": "hidden192x2", "lam": 0.0, "stage_verdict": "NON_CLOSURE", "M_kappa": 0.164156, "D": 2.1622, "loc_kappa": 0.1833, "sign_pred": -1}},
    {"point": "W9", "subject": "both2x_s10200", "family": "both2x", "source": "m2r-results/search", "file": "m2r-results/search/screen_both2x_s10200.json", "kind": "screen", "train": {"sizes": [8, 48, 48, 48, 48, 4], "seed_subject": 22220, "seed_train": 22320, "steps": 10200}, "M_plain": 0.144086, "loc_plain": 0.6032, "seed_base": 82000, "p7": None},
    {"point": "W10", "subject": "both2x_s12000", "family": "both2x", "source": "m2r-results/search", "file": "m2r-results/search/screen_both2x_s12000.json", "kind": "screen", "train": {"sizes": [8, 48, 48, 48, 48, 4], "seed_subject": 22040, "seed_train": 22140, "steps": 12000}, "M_plain": 0.141058, "loc_plain": 0.669, "seed_base": 82500, "p7": None},
    {"point": "W11", "subject": "width2p5x_s14400", "family": "width2p5x", "source": "m2r-results/search", "file": "m2r-results/search/ladder_width2p5x_s14400.json", "kind": "ladder", "train": {"sizes": [8, 60, 60, 4], "seed_subject": 22210, "seed_train": 22310, "steps": 14400}, "M_plain": 0.165277, "loc_plain": 0.1666, "seed_base": 83000, "p7": None},
    {"point": "W12", "subject": "width2p5x_s16800", "family": "width2p5x", "source": "m2r-results/search", "file": "m2r-results/search/screen_width2p5x_s16800.json", "kind": "screen", "train": {"sizes": [8, 60, 60, 4], "seed_subject": 22270, "seed_train": 22370, "steps": 16800}, "M_plain": 0.146432, "loc_plain": 0.5499, "seed_base": 83500, "p7": None},
    {"point": "W13", "subject": "width2x_s14400", "family": "width2x", "source": "m2r-results/search", "file": "m2r-results/search/ladder_width2x_s14400.json", "kind": "ladder", "train": {"sizes": [8, 48, 48, 4], "seed_subject": 22060, "seed_train": 22160, "steps": 14400}, "M_plain": 0.173265, "loc_plain": 0.0762, "seed_base": 84000, "p7": None},
    {"point": "W14", "subject": "width2x_s16800", "family": "width2x", "source": "m2r-results/search", "file": "m2r-results/search/ladder_width2x_s16800.json", "kind": "ladder", "train": {"sizes": [8, 48, 48, 4], "seed_subject": 22200, "seed_train": 22300, "steps": 16800}, "M_plain": 0.163906, "loc_plain": 0.1872, "seed_base": 84500, "p7": None},
    {"point": "W15", "subject": "width3x_s8400", "family": "width3x", "source": "m2r-results/search", "file": "m2r-results/search/ladder_width3x_s8400.json", "kind": "ladder", "train": {"sizes": [8, 72, 72, 4], "seed_subject": 22090, "seed_train": 22190, "steps": 8400}, "M_plain": 0.162554, "loc_plain": 0.209, "seed_base": 85000, "p7": None},
    {"point": "W16", "subject": "width3x_s9600", "family": "width3x", "source": "m2r-results/search", "file": "m2r-results/search/screen_width3x_s9600.json", "kind": "screen", "train": {"sizes": [8, 72, 72, 4], "seed_subject": 22000, "seed_train": 22100, "steps": 9600}, "M_plain": 0.149204, "loc_plain": 0.4859, "seed_base": 85500, "p7": None},
    {"point": "W17", "subject": "both3x_s7200_k36", "family": "both3x", "source": "t2-results/search", "file": "t2-results/search/screen_both3x_s7200_k36.json", "kind": "screen", "train": {"sizes": [8, 72, 72, 72, 72, 72, 72, 4], "seed_subject": 22660, "seed_train": 22760, "steps": 7200}, "M_plain": 0.127042, "loc_plain": 0.8944, "seed_base": 86000, "p7": None},
    {"point": "W18", "subject": "both3x_s9600_k37", "family": "both3x", "source": "t2-results/search", "file": "t2-results/search/screen_both3x_s9600_k37.json", "kind": "screen", "train": {"sizes": [8, 72, 72, 72, 72, 72, 72, 4], "seed_subject": 22670, "seed_train": 22770, "steps": 9600}, "M_plain": 0.147188, "loc_plain": 0.5325, "seed_base": 86500, "p7": None},
    {"point": "W19", "subject": "width2x_k21", "family": "width2x", "source": "t2-results/search", "file": "t2-results/search/ladder_width2x_k21.json", "kind": "ladder", "train": {"sizes": [8, 48, 48, 4], "seed_subject": 22410, "seed_train": 22510, "steps": 19200}, "M_plain": 0.164943, "loc_plain": 0.1714, "seed_base": 87000, "p7": None},
    {"point": "W20", "subject": "both3x_k40", "family": "both3x", "source": "t2-results/search", "file": "t2-results/search/ladder_both3x_k40.json", "kind": "ladder", "train": {"sizes": [8, 72, 72, 72, 72, 72, 72, 4], "seed_subject": 22800, "seed_train": 22900, "steps": 7200}, "M_plain": 0.144352, "loc_plain": 0.5972, "seed_base": 87500, "p7": None},
)  # 選定した20点(THEORY-TRUST.md 第8.8節の選定表と同じ。t4.select の出力の写し)
P7_EXPECTED = 7.9505  # 登録した期待個数(W1〜W8 の Phi(D) の和、小数4桁の登録値)


def selection_row(point: str) -> dict:
    return next(r for r in SELECTION if r["point"] == point)


def remeasure_row(point: str) -> dict:
    return next(r for r in REMEASURE if r["point"] == point)


def p7_rows() -> list:
    return [r for r in SELECTION if r["p7"]]


# ---- 本測定(第8節) ----
CHECK_RULE = ("学習し直した被験体の恒等段の一貫性(検定標本の掃引角最大、小数6桁)が選定表の値と一致しない点"
              "((P7)の点は(kappa)段も)があれば判定を出さない")


def train_subject(train: dict, *, steps=None):
    from .m1g import train_grid_subject

    point = {"sizes": list(train["sizes"]), "seed_subject": train["seed_subject"], "seed_train": train["seed_train"], "mode": "full"}
    return train_grid_subject(point, TASK, steps=train["steps"] if steps is None else steps)


def stage_params(row: dict, root: str = ROOT) -> list:
    src = _load(root, row["file"])
    st = next(s for s in src["stages"] if s["rung"] == row["p7"]["rung"] and float(s["lam"]) == float(row["p7"]["lam"]))
    return list(st["params"])


def cons_of(subject) -> float:
    from .m1f import _stage_block
    from .m1g import identity_profile_of

    return m2r.consistency_max(_stage_block(identity_profile_of(subject, TASK)))


def run_part(key: str, *, r: int = R, n_x: int = N_X, n_g: int = N_G, thetas=THETAS, steps=None, check: bool = True, root: str = ROOT) -> dict:
    """部品1つ。対照、(V2)(V4)の再測定(3帯)、増点(W1〜W20、(P7)の点は(kappa)付きも同一の提案乱数種で)。"""
    from . import m2

    head = {"version": VERSION, "part_key": key, "r": r, "n_x": n_x, "n_g": n_g, "thetas": list(thetas)}
    if key in CONTROL_SEED_BASE:
        base = CONTROL_SEED_BASE[key]
        arm = m2r.run_arm(m2.control_subject(key), base, r=r, n_x=n_x, n_g=n_g, thetas=thetas)
        return {**head, "kind": "control", "seed_base": base, "arm": arm, "summary": m2.arm_summary(arm)}
    if key in {x["point"] for x in REMEASURE}:
        row = remeasure_row(key)
        subject = train_subject(_train(t3.search_candidate(row["subject"])), steps=steps)
        mi = cons_of(subject) if check else None
        chk = {"identity_cons_max": mi, "selected_M_plain": row["M_plain"], "match": mi is not None and round(mi, 6) == round(row["M_plain"], 6)}
        bands = []
        for base in row["bands"]:
            arm = m2r.run_arm(subject, base, r=r, n_x=n_x, n_g=n_g, thetas=thetas)
            bands.append({"seed_base": base, "arm": arm, "summary": m2.arm_summary(arm)})
        return {**head, "kind": "remeasure", "remeasure": {k: (list(v) if isinstance(v, tuple) else v) for k, v in row.items()},
                "m_check": chk, "bands": bands}
    row = selection_row(key)
    subject = train_subject(row["train"], steps=steps)
    base = row["seed_base"]
    mi = cons_of(subject) if check else None
    chk = {"identity_cons_max": mi, "selected_M_plain": row["M_plain"], "match": mi is not None and round(mi, 6) == round(row["M_plain"], 6)}
    plain = m2r.run_arm(subject, base, r=r, n_x=n_x, n_g=n_g, thetas=thetas)
    out = {**head, "kind": "increment", "selection": dict(row), "seed_base": base, "m_check": chk,
           "plain": plain, "plain_summary": m2.arm_summary(plain)}
    if row["p7"]:
        params = stage_params(row, root)
        ksubj = m2.kappa_subject(subject, row["p7"]["rung"], params)
        mk = cons_of(ksubj) if check else None
        chk["kappa_cons_max"] = mk
        chk["selected_M_kappa"] = row["p7"]["M_kappa"]
        chk["match"] = chk["match"] and mk is not None and round(mk, 6) == round(row["p7"]["M_kappa"], 6)
        kap = m2r.run_arm(ksubj, base, r=r, n_x=n_x, n_g=n_g, thetas=thetas)
        out.update({"kappa_params_sha": m2r.params_sha(params), "with_kappa": kap, "kappa_summary": m2.arm_summary(kap),
                    "difference": m2.paired_difference(plain, kap, b=BOOT_B, seed=BOOT_SEED)})
    return out


def judge(parts: dict) -> dict:
    p7 = {r["point"]: t2.sign_outcome(parts[r["point"]]["difference"], r["p7"]["sign_pred"]) for r in p7_rows()}
    matches = sum(1 for v in p7.values() if v == MATCH)
    p7v = SUPPORTED if matches >= P7_EXPECTED else NOT_SUPPORTED
    p8 = {}
    for row in REMEASURE:
        lo, hi = row["interval"]
        ks = [b["summary"]["accepted"] for b in parts[row["point"]]["bands"]]
        inside = [lo <= k <= hi for k in ks]
        p8[row["point"]] = {"accepted": ks, "inside": inside, "outcome": RETURNED if sum(inside) >= P8_MIN_BANDS else NOT_RETURNED}
    p8v = SUPPORTED if all(v["outcome"] == RETURNED for v in p8.values()) else NOT_SUPPORTED
    return {"P7": {"per_point": p7, "matches": matches, "expected": P7_EXPECTED, "verdict": p7v},
            "P8": {"per_point": p8, "verdict": p8v}}


# ---- 残差表(第6節) ----
def u_g(k: int, n: int, m: float, fit: dict) -> float:
    """逆算余剰: Phi^-1(k/n) - (tau - beta - M)/s。k が 0 または n のときは None(無限大)。"""
    if k <= 0 or k >= n:
        return None
    return _Phi_inv(k / n) - (TAU - fit["beta"] - m) / fit["s"]


def _Phi_inv(p: float) -> float:
    lo, hi = -10.0, 10.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if t2._Phi(mid) < p:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def prior_rows(root: str = ROOT) -> list:
    """(T1)(T2)(T3)の21点(正本の報告JSONから)。"""
    out = []
    t1r = _load(root, "t1-results/t1-report.json")
    for k, v in t1r["subjects"].items():
        kap = v.get("kappa")
        out.append({"batch": "T1+T2", "task": "T1", "point": v["label"], "subject": k, "family": family(k), "M_plain": v["identity"]["identity_cons_max"],
                    "M_kappa": kap["recovered_cons"] if kap else None, "seed_base": v["seed_base"], "accepted": v["plain"]["accepted"],
                    "n": v["plain"]["n"], "interval": list(v["p1_interval"])})
    t2r = _load(root, "t2-results/t2-report.json")
    for k, v in t2r["subjects"].items():
        out.append({"batch": "T1+T2", "task": "T2", "point": v["selection"]["point"], "subject": k, "family": family(k),
                    "M_plain": v["m_check"]["identity_cons_max"], "M_kappa": v["m_check"]["kappa_cons_max"], "seed_base": v["seed_base"],
                    "accepted": v["plain"]["accepted"], "n": v["plain"]["n"], "interval": list(v["p4_interval"])})
    t3r = _load(root, "t3-results/t3-report.json")
    for k, v in t3r["subjects"].items():
        out.append({"batch": "T3", "task": "T3", "point": v["selection"]["point"], "subject": k, "family": family(k),
                    "M_plain": v["m_check"]["identity_cons_max"], "M_kappa": v["m_check"]["kappa_cons_max"], "seed_base": v["seed_base"],
                    "accepted": v["plain"]["accepted"], "n": v["plain"]["n"], "interval": list(v["p6_interval"])})
    return out


def t4_rows(parts: dict) -> list:
    out = []
    for row in SELECTION:
        p = parts[row["point"]]
        out.append({"batch": "T4増点", "task": "T4", "point": row["point"], "subject": row["subject"], "family": row["family"],
                    "M_plain": p["m_check"]["identity_cons_max"], "M_kappa": p["m_check"].get("kappa_cons_max"), "seed_base": p["seed_base"],
                    "accepted": p["plain_summary"]["accepted"], "n": p["plain_summary"]["n"], "interval": None})
    for row in REMEASURE:
        p = parts[row["point"]]
        for b in p["bands"]:
            out.append({"batch": "V2V4再測定", "task": "T4", "point": row["point"], "subject": row["subject"], "family": family(row["subject"]),
                        "M_plain": p["m_check"]["identity_cons_max"], "M_kappa": None, "seed_base": b["seed_base"],
                        "accepted": b["summary"]["accepted"], "n": b["summary"]["n"], "interval": list(row["interval"])})
    return out


def _gammq(a: float, x: float) -> float:
    """上側の正則化不完全ガンマ関数 Q(a, x)。"""
    if x <= 0.0:
        return 1.0
    if x < a + 1.0:
        s = t = 1.0 / a
        ap = a
        for _ in range(1000):
            ap += 1.0
            t *= x / ap
            s += t
            if abs(t) < abs(s) * 1e-15:
                break
        return 1.0 - s * math.exp(-x + a * math.log(x) - math.lgamma(a))
    b = x + 1.0 - a
    c = 1e300
    d = 1.0 / b
    h = d
    for i in range(1, 1000):
        an = -i * (i - a)
        b += 2.0
        d = an * d + b
        d = 1.0 / d if d != 0 else 1e300
        c = b + an / c if c != 0 else 1e-300
        h *= d * c
        if abs(d * c - 1.0) < 1e-15:
            break
    return math.exp(-x + a * math.log(x) - math.lgamma(a)) * h


def chi2_sf(x: float, k: int) -> float:
    return _gammq(k / 2.0, x / 2.0)


SIGMA_TEST = ("積率(sd、n-1で割る)の(sigma)当てはめ値との比較: (n-1)sd^2/sigma^2 を自由度n-1のカイ二乗分布の上側で検定"
              "(片側、有意水準0.05、TASK-T4.md 第3.1節の p=0.002 と同じ計算)。報告専用で、(sigma)の再推定値は採用しない")


def aggregate(us: list, sigma: float) -> dict:
    us = [u for u in us if u is not None]
    n = len(us)
    if n < 2:
        return {"n": n}
    m = sum(us) / n
    sd = math.sqrt(sum((u - m) ** 2 for u in us) / (n - 1))
    stat = (n - 1) * sd * sd / (sigma * sigma)
    p = chi2_sf(stat, n - 1)
    return {"n": n, "mean": m, "sd": sd, "sd_over_sigma": sd / sigma, "chi2": stat, "df": n - 1, "p_upper": p, "rejected": p < 0.05}


def residual_table(parts: dict, root: str = ROOT, fit=None) -> dict:
    fit = fit or t2.theory_fit(root)
    rows = prior_rows(root) + t4_rows(parts)
    for r in rows:
        r["u_g"] = u_g(r["accepted"], r["n"], r["M_plain"], fit)
        r["inside"] = (r["interval"][0] <= r["accepted"] <= r["interval"][1]) if r["interval"] else None
    sig = fit["sigma"]
    # 被験体ごとに1値(V2V4再測定の3帯は1被験体の反復なので、全点の集計には(T3)の1値だけを使い、再測定は批次の中で別に集計する)。
    points = [r for r in rows if r["batch"] != "V2V4再測定"]
    groups = {
        "全点": points,
        "全点(both3x)": [r for r in points if r["family"] == "both3x"],
        "全点(both3x以外)": [r for r in points if r["family"] != "both3x"],
        "T1+T2": [r for r in points if r["batch"] == "T1+T2"],
        "T3": [r for r in points if r["batch"] == "T3"],
        "T4増点": [r for r in points if r["batch"] == "T4増点"],
        "T4増点(both3x)": [r for r in points if r["batch"] == "T4増点" and r["family"] == "both3x"],
        "T4増点(both3x以外)": [r for r in points if r["batch"] == "T4増点" and r["family"] != "both3x"],
        "既存21点": [r for r in points if r["batch"] in ("T1+T2", "T3")],
        "V2V4再測定(6帯)": [r for r in rows if r["batch"] == "V2V4再測定"],
    }
    fams = sorted({r["family"] for r in points})
    for f in fams:
        groups[f"族:{f}"] = [r for r in points if r["family"] == f]
    agg = {k: aggregate([r["u_g"] for r in v], sig) for k, v in groups.items()}
    remeasure_pooled = {}
    for row in REMEASURE:
        bs = [r for r in rows if r["batch"] == "V2V4再測定" and r["point"] == row["point"]]
        k = sum(r["accepted"] for r in bs)
        n = sum(r["n"] for r in bs)
        remeasure_pooled[row["point"]] = {"accepted": k, "n": n, "u_g_pooled": u_g(k, n, bs[0]["M_plain"], fit),
                                          "u_g_T3": next(r["u_g"] for r in rows if r["batch"] == "T3" and r["point"] == row["point"])}
    return {"fit": {k: fit[k] for k in ("beta", "s", "sigma", "rho")}, "sigma_test": SIGMA_TEST, "rows": rows,
            "aggregates": agg, "remeasure_pooled": remeasure_pooled}


def controls_separate(parts: dict) -> bool:
    return t2.controls_separate(parts)


def part_keys() -> list:
    return [r["point"] for r in SELECTION] + [r["point"] for r in REMEASURE] + list(CONTROL_SEED_BASE)


def assemble(parts: dict, *, generated=None, root: str = ROOT) -> dict:
    blocked = [k for k in [r["point"] for r in SELECTION] + [r["point"] for r in REMEASURE] if not (parts[k]["m_check"] and parts[k]["m_check"]["match"])]
    increments = {}
    for row in SELECTION:
        p = parts[row["point"]]
        e = {"selection": row, "seed_base": p["seed_base"], "m_check": p["m_check"], "plain": p["plain_summary"]}
        if row["p7"]:
            e.update({"kappa_params_sha": p["kappa_params_sha"], "with_kappa": p["kappa_summary"], "difference": p["difference"]})
        increments[row["point"]] = e
    remeasure = {row["point"]: {"remeasure": parts[row["point"]]["remeasure"], "m_check": parts[row["point"]]["m_check"],
                                "bands": [{"seed_base": b["seed_base"], "summary": b["summary"]} for b in parts[row["point"]]["bands"]]}
                 for row in REMEASURE}
    controls = {k: parts[k]["summary"] for k in CONTROL_SEED_BASE}
    sep = controls_separate(parts)
    rep = {"version": VERSION, "generated": generated, "registration": REGISTRATION,
           "protocol": {"r": R, "n_x": N_X, "n_g": N_G, "thetas": list(THETAS), "task": TASK, "boot_b": BOOT_B, "boot_seed": BOOT_SEED},
           "selection_rule": SELECTION_RULE, "increments": increments, "remeasure": remeasure, "controls": controls,
           "controls_separate": sep, "check_rule": CHECK_RULE, "residuals": residual_table(parts, root)}
    if blocked or not sep:
        rep["judgement"] = None
        rep["judgement_blocked_by"] = blocked + ([] if sep else ["controls"])
    else:
        rep["judgement"] = judge(parts)
    return rep


def registration_numbers(rows, root: str = ROOT) -> dict:
    """(P7)の期待個数(各点の Phi(D) の和)。第8.2・8.4・8.6節と同じ計算法(theory/trust_flow.py の predict、乱数種41400、4000回)。"""
    tr = [{"subject": r["point"], "M_plain": r["M_plain"], "M_kappa": r["p7"]["M_kappa"]} for r in rows if r["p7"]]
    return t2.registration_numbers(tr, root)
