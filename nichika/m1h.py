"""M1-h漸近命題評価ランナー(FREEZE.mdブロック7の対象、仕様会議第3回・決定14〜17)。

(M1-g)の4点格子に深さ・幅の両軸の追加点を足し(決定15)、容量曲線の回復境界付近に
補間段(線形12・線形14・アフィン18)を足して(決定16)、各被験体の最小回復容量を読み、
被験体規模(重みパラメータ数)対最小回復容量のべき乗則(対数対数)を当てはめる。

測定方式は全て(M1-g)のまま(凍結判定器の直接適用・較正比ガード・(lambda)掃引0/0.01/0.1・
恒等減衰・最適化標本40x30・全段共通の測定乱数列・学習は全点19200ステップ)。
部品は1格子点x1タスク。(M1-g)の既存4点は既存9段の値を(m1g-results)から再利用し、
ここでは補間3段だけを走査する(被験体は凍結乱数列で再学習する。恒等段の測定値が
(M1-g)と完全一致することを組立の検収に入れる)。追加5点は全12段を走査する。
"""
import math
import statistics

from .m1f import _stage_block, linear16_repro, remeasure_linear16, task_q  # noqa: F401
from .m1g import GRID as M1G_GRID
from .m1g import (
    ITERS_BY_RUNG as M1G_ITERS_BY_RUNG,
    high_stages,
    identity_profile_of,
    train_grid_subject,
)
from .m1f import LAMBDAS, STEPS
from .measure import DEFAULT_THETAS
from .rungs import M1G_RUNGS, M1H_RUNGS, PARAMS_BY_RUNG, RUNGS
from .verdict import VERDICT_A

VERSION = "m1h-2026-12-05"

# 追加5点(決定15)。乱数種は(M1-g)の採番(subject 9000/9010/9020/9030、train 9100/9110/9120/9130)の
# 続きとして機械的に決める: subject=9040+10k、train=9140+10k(k=0..4)。
ADDED_GRID = (
    {"key": "depth1p5x", "label": "深さx1.5(隠れ3層・幅24)", "sizes": [8, 24, 24, 24, 4], "seed_subject": 9040, "seed_train": 9140},
    {"key": "width1p5x", "label": "幅x1.5(隠れ2層・幅36)", "sizes": [8, 36, 36, 4], "seed_subject": 9050, "seed_train": 9150},
    {"key": "depth3x", "label": "深さx3(隠れ6層・幅24)", "sizes": [8, 24, 24, 24, 24, 24, 24, 4], "seed_subject": 9060, "seed_train": 9160},
    {"key": "width3x", "label": "幅x3(隠れ2層・幅72)", "sizes": [8, 72, 72, 4], "seed_subject": 9070, "seed_train": 9170},
    {"key": "both3x", "label": "両x3(隠れ6層・幅72)", "sizes": [8, 72, 72, 72, 72, 72, 72, 4], "seed_subject": 9080, "seed_train": 9180},
)

# 全格子点(部品の単位)。(M1-g)の4点は補間段のみ、追加5点は全段。
GRID = tuple(dict(g, mode="interp_only") for g in M1G_GRID) + tuple(dict(g, mode="full") for g in ADDED_GRID)

# 昇順の容量曲線(パラメータ数、同数は被験体を問わず階梯の並びで固定)。
CURVE_POINTS = (
    "linear12", "linear14", "linear16", "affine18", "affine20",
    "hidden24", "hidden48", "hidden96", "hidden96x2", "hidden192", "hidden192x2", "hidden384",
)
PARAMS_BY_POINT = {"linear16": 16, **PARAMS_BY_RUNG}
# 補間段の反復数は予備実測(同族歪みで全(lambda)とも回復・受理陽性)で旧段と同じ400に凍結。
ITERS_BY_RUNG = {**M1G_ITERS_BY_RUNG, "linear12": 400, "linear14": 400, "affine18": 400}
FULL_RUNGS = RUNGS + M1G_RUNGS + M1H_RUNGS

POWER_LAW_CI = 0.95
# 両側95%のt臨界値(自由度1..30)。
_T975 = (
    12.706, 4.303, 3.182, 2.776, 2.571, 2.447, 2.365, 2.306, 2.262, 2.228,
    2.201, 2.179, 2.160, 2.145, 2.131, 2.120, 2.110, 2.101, 2.093, 2.086,
    2.080, 2.074, 2.069, 2.064, 2.060, 2.056, 2.052, 2.048, 2.045, 2.042,
)

JUDGE_SUBLINEAR = "劣線形"
JUDGE_LINEAR = "線形"
JUDGE_SUPERLINEAR = "優線形"
JUDGE_UNDECIDABLE = "判定不能"
SCALING_NOTE = (
    "報告専用の判定。(M2)設計時の採決材料であり、この測定だけで研究計画は書き換えない。"
    "回復点が2点未満は判定不能、ちょうど2点は区間が定義できないため判定不能(点推定のみ報告)。"
)


def weight_count(sizes) -> int:
    """MLPの重みパラメータ数(重み+バイアス)。被験体規模の主軸。"""
    return sum(a * b + b for a, b in zip(sizes[:-1], sizes[1:]))


def subject_scale(point: dict) -> dict:
    sizes = point["sizes"]
    return {"weights": weight_count(sizes), "hidden_layers": len(sizes) - 2, "hidden_width": sizes[1]}


def rungs_for(point: dict):
    return M1H_RUNGS if point["mode"] == "interp_only" else FULL_RUNGS


def rung_summary(stages) -> dict:
    """段ごとの要約。(lambda)掃引の全てを通して回復(A)した(lambda)を記録する。"""
    out = {}
    for s in stages:
        e = out.setdefault(s["rung"], {"params": s["params_count"], "recovered_lambdas": [], "verdict": s["verdict"], "best_cons_max": s["opt_cons_max"]})
        if s["verdict"] == VERDICT_A:
            e["recovered_lambdas"].append(s["lam"])
            e["verdict"] = VERDICT_A
        elif e["verdict"] != VERDICT_A and s["opt_cons_max"] < e["best_cons_max"]:
            e["verdict"] = s["verdict"]
        e["best_cons_max"] = min(e["best_cons_max"], s["opt_cons_max"])
    return out


def run_m1h_point(point: dict, task: str, *, steps: int = STEPS, thetas=DEFAULT_THETAS, n_x: int = 40, n_g: int = 30, opt_n_x=None, opt_n_g=None, iters_by_rung=None, lambdas=LAMBDAS, linear_iters=None, use_scorer: bool = False) -> dict:
    """1格子点(1タスク)の部品。戻り値はJSON直書きの辞書。

    (interp_only)点は補間3段だけ、(full)点は全12段((linear16)再現込み)を走査する。
    """
    from .m1f import LINEAR_ITERS, OPT_N_G, OPT_N_X

    opt_n_x = OPT_N_X if opt_n_x is None else opt_n_x
    opt_n_g = OPT_N_G if opt_n_g is None else opt_n_g
    linear_iters = LINEAR_ITERS if linear_iters is None else linear_iters
    iters = ITERS_BY_RUNG if iters_by_rung is None else iters_by_rung
    subject = train_grid_subject(point, task, steps=steps)
    rungs = rungs_for(point)
    stages = high_stages(
        subject, task, thetas=thetas, n_x=n_x, n_g=n_g, opt_n_x=opt_n_x, opt_n_g=opt_n_g,
        iters_by_rung=iters, lambdas=lambdas, rungs=rungs, use_scorer=use_scorer,
    )
    stage_blocks = [
        {
            "rung": s.rung,
            "params_count": PARAMS_BY_RUNG[s.rung],
            "lam": s.lam,
            "iters": s.opt.iters,
            "accepts": s.opt.accepts,
            "opt_score": s.opt.opt_score,
            "opt_cons_max": s.opt.opt_cons_max,
            "opt_ratio_min": s.opt.opt_ratio_min,
            "penalty": s.opt.penalty,
            "params": list(s.opt.params),
            "verdict": s.verdict,
            "per_theta": _stage_block(s.profile),
            "scoring_path": "scorer" if use_scorer and s.rung not in M1H_RUNGS else "python",
        }
        for s in stages
    ]
    identity_profile = identity_profile_of(subject, task, thetas=thetas, n_x=n_x, n_g=n_g)
    report = {
        "version": VERSION,
        "point_key": point["key"],
        "point_label": point["label"],
        "mode": point["mode"],
        "sizes": list(point["sizes"]),
        "scale": subject_scale(point),
        "seeds": {"subject": point["seed_subject"], "train": point["seed_train"]},
        "task": task,
        "steps": steps,
        "iters_by_rung": {r: iters[r] for r in rungs},
        "identity_per_theta": _stage_block(identity_profile),
        "stages": stage_blocks,
    }
    if point["mode"] == "full":
        curve16, repro16 = linear16_repro(subject, task, thetas=thetas, n_x=n_x, n_g=n_g, linear_iters=linear_iters)
        profile16, verdict16 = remeasure_linear16(subject, curve16, task, thetas=thetas, n_x=n_x, n_g=n_g)
        report["linear16"] = {"per_theta": _stage_block(profile16), "verdict": verdict16}
        report["linear16_m1e_repro"] = repro16
    return report


def curve_for_point(part: dict, m1g_point: dict | None) -> dict:
    """部品(と既存点なら(M1-g)の値)から昇順の容量曲線12点の要約を作る。"""
    summary = rung_summary(part["stages"])
    rows = {}
    if part["mode"] == "interp_only":
        if m1g_point is None:
            raise ValueError("既存点の部品には(M1-g)の点レポートが要る")
        old = rung_summary(m1g_point["stages"])
        summary = {**old, **summary}
        rows["linear16"] = {"params": 16, "verdict": m1g_point["linear16"]["verdict"], "recovered_lambdas": []}
    else:
        rows["linear16"] = {"params": 16, "verdict": part["linear16"]["verdict"], "recovered_lambdas": []}
    for name in CURVE_POINTS:
        if name == "linear16":
            continue
        e = summary[name]
        rows[name] = {"params": e["params"], "verdict": e["verdict"], "recovered_lambdas": e["recovered_lambdas"]}
    return {name: rows[name] for name in CURVE_POINTS}


def min_recovery(curve: dict) -> dict:
    """容量曲線で回復(A)を与える最小のパラメータ数の段(同数は階梯の並びで先)。回復なしは欠測(None)。"""
    hits = [(r["params"], i, name) for i, (name, r) in enumerate(curve.items()) if r["verdict"] == VERDICT_A]
    if not hits:
        return {"min_capacity": None, "rung": None, "recovered_lambdas": [], "status": "no_recovery"}
    params, _, name = min(hits)
    return {"min_capacity": params, "rung": name, "recovered_lambdas": list(curve[name]["recovered_lambdas"]), "status": "recovered"}


def power_law_fit(points) -> dict:
    """(規模, 最小回復容量)の対数対数最小二乗。指数の点推定と95%区間、報告専用の判定。

    points: [(scale, capacity)]。回復点が2点未満は判定不能。ちょうど2点は区間が定義できない
    ため判定不能(点推定のみ)。3点以上は指数のt区間が1より下=劣線形、1を跨ぐ=線形、上=優線形。
    """
    pts = [(float(s), float(c)) for s, c in points]
    n = len(pts)
    out = {"n": n, "exponent": None, "ci_low": None, "ci_high": None, "ci_level": POWER_LAW_CI, "intercept": None, "judgment": JUDGE_UNDECIDABLE, "note": SCALING_NOTE}
    if n < 2:
        return out
    xs = [math.log(s) for s, _ in pts]
    ys = [math.log(c) for _, c in pts]
    mx, my = statistics.fmean(xs), statistics.fmean(ys)
    sxx = sum((x - mx) ** 2 for x in xs)
    if sxx == 0.0:
        return out
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx
    out["exponent"] = slope
    out["intercept"] = my - slope * mx
    if n < 3:
        return out
    resid = sum((y - (my + slope * (x - mx))) ** 2 for x, y in zip(xs, ys))
    se = math.sqrt(resid / (n - 2) / sxx)
    t = _T975[min(n - 2, len(_T975)) - 1]
    lo, hi = slope - t * se, slope + t * se
    out["ci_low"], out["ci_high"] = lo, hi
    out["judgment"] = JUDGE_SUBLINEAR if hi < 1.0 else JUDGE_SUPERLINEAR if lo > 1.0 else JUDGE_LINEAR
    return out


def assemble_task_report(task: str, parts: dict, m1g_task: dict) -> dict:
    """1タスクの全部品(格子点キー→部品)と(M1-g)の1タスク報告から報告を組立てる。

    既存点は恒等段の測定値が(M1-g)と完全一致することを検収する(再学習の決定論の確認)。
    """
    m1g_points = {p["point_key"]: p for p in m1g_task["points"]}
    rows = []
    for g in GRID:
        part = parts[g["key"]]
        old = m1g_points.get(g["key"]) if g["mode"] == "interp_only" else None
        curve = curve_for_point(part, old)
        mr = min_recovery(curve)
        row = {
            "point_key": g["key"],
            "point_label": g["label"],
            "sizes": list(g["sizes"]),
            "mode": g["mode"],
            "scale": subject_scale(g),
            "curve": curve,
            "min_recovery": mr,
            "classification": "B" if mr["status"] == "recovered" else "C",
            "elapsed_seconds": part.get("elapsed_seconds"),
            "scoring_path": part.get("scoring_path"),
        }
        if old is not None:
            row["identity_matches_m1g"] = part["identity_per_theta"] == old["identity_per_theta"]
        rows.append(row)
    fit_pts = [(r["scale"]["weights"], r["min_recovery"]["min_capacity"]) for r in rows if r["min_recovery"]["status"] == "recovered"]
    return {
        "version": VERSION,
        "task": task,
        "curve_points": list(CURVE_POINTS),
        "params_by_point": dict(PARAMS_BY_POINT),
        "lambdas": list(LAMBDAS),
        "points": rows,
        "recovery_table": [
            {
                "point_key": r["point_key"],
                "weights": r["scale"]["weights"],
                "hidden_layers": r["scale"]["hidden_layers"],
                "hidden_width": r["scale"]["hidden_width"],
                "min_recovery_capacity": r["min_recovery"]["min_capacity"],
                "rung": r["min_recovery"]["rung"],
                "recovered_lambdas": r["min_recovery"]["recovered_lambdas"],
            }
            for r in sorted(rows, key=lambda r: r["scale"]["weights"])
        ],
        "scaling": power_law_fit(fit_pts),
    }
