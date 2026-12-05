"""M1-g容量の漸近形ランナー(FREEZE.mdブロック6の対象、設計書1.24採決)。

仕様会議第2回(2026-12-04)の採決:
- 決定1: 進路は(M1-g)容量の漸近形で(C)の範囲画定を継続。
- 決定2: 被験体は4点格子(現行[8,24,24,4]・深さx2隠れ4層・幅x2[8,48,48,4]・
  両x2隠れ4層幅48)。合成回帰・作用回帰の両タスクで測る。
- 決定3: 仮説族の漸近段は幅延長(隠れ幅16/32=192/384パラメータ)と
  2層隠れ(幅4/幅8=96/192パラメータ)の計4段を曲線に追加し、
  容量曲線は9点(16/20/24/48/96/192/384/96x2/192x2)。
- 決定4(事前登録文言): 全掃引点で回復なし=(C)の範囲が漸近域まで拡大と登録。
  回復点は(B)扱いで漸近命題(回復容量の被験体規模対スケーリング、劣線形か)の
  評価へ切替。1.11の定量供給予測への接続は(M1-g)の結果を見てから。
- 決定5→決定6(訂正): 学習ステップは6000でなく19200。現行点は(M1-f)実績と
  同一の被験体(subject=9000/train=9100、19200ステップ)を再測定で再現し、
  4点格子の学習長を揃える。

測定方式は(M1-f)の方法を踏襲: 凍結判定器を検定標本プロファイルに直接適用、
較正比ガード、(λ)掃引、恒等減衰、最適化標本40x30、全段で共通の測定乱数列。
焼きなまし反復数は段ごとに分ける(旧段は(M1-f)と同一の400を厳守、
漸近段は予備実測で受理を確認して凍結、FREEZE.mdブロック6参照)。

run_m1g_pointは部品(train・linear16再現・高段・恒等測定・組立)の合成であり、
各部品は単独実行も可能(本測定が長いため部品分割で走らせる場合に
同じ部品と乱数列で結果を完全一致させるため)。
"""
from .measure import DEFAULT_THETAS, TASK2_ANGLES_RAD
from .m1f import (
    BATCH,
    LINEAR_ITERS,
    LINEAR_SEED_OPT,
    LAMBDAS,
    OPT_N_G,
    OPT_N_X,
    SEED_MEASURE,
    SEED_OPT,
    SIGMA,
    STEPS,
    _stage_block,
    linear16_repro,
    remeasure_linear16,
    task_q,
)
from .rungs import M1G_RUNGS, PARAMS_BY_RUNG, RUNGS, high_curve
from .subjects import MLPSubject
from .verdict import VERDICT_A, classify

# 決定2: 4点格子。決定6(訂正採決): 学習は19200ステップで統一。
GRID = (
    {"key": "current", "label": "現行(隠れ2層・幅24)", "sizes": [8, 24, 24, 4], "seed_subject": 9000, "seed_train": 9100},
    {"key": "depth2x", "label": "深さx2(隠れ4層・幅24)", "sizes": [8, 24, 24, 24, 24, 4], "seed_subject": 9010, "seed_train": 9110},
    {"key": "width2x", "label": "幅x2(隠れ2層・幅48)", "sizes": [8, 48, 48, 4], "seed_subject": 9020, "seed_train": 9120},
    {"key": "both2x", "label": "両x2(隠れ4層・幅48)", "sizes": [8, 48, 48, 48, 48, 4], "seed_subject": 9030, "seed_train": 9130},
)

TASK2_ANGLE_INDEX = 1

# 決定3: 曲線は9点(既存5点+漸近段4点)。
CURVE_POINTS = ("linear16", "affine20", "hidden24", "hidden48", "hidden96", "hidden192", "hidden384", "hidden96x2", "hidden192x2")
PARAMS_BY_POINT = {"linear16": 16, **{r: PARAMS_BY_RUNG[r] for r in RUNGS}, **{r: PARAMS_BY_RUNG[r] for r in M1G_RUNGS}}

# 段ごとの焼きなまし反復数。旧段は(M1-f)と同一の400を厳守。
# 漸近段は予備実測(受理の確認)で400から延長して凍結する。
ITERS_BY_RUNG = {
    "affine20": 400,
    "hidden24": 400,
    "hidden48": 400,
    "hidden96": 400,
    "hidden192": 800,
    "hidden384": 800,
    "hidden96x2": 800,
    "hidden192x2": 800,
}

VERDICT_B = "B"
VERDICT_C = "C"
SCOPE_EXTENDED = "asymptotic_scope_extended"
SCOPE_PROPOSITION = "asymptotic_proposition_evaluation"
PREREGISTRATION = (
    "全掃引点で検定標本の回復なし=その格子点では(C)の範囲が漸近域まで拡大したことを登録。"
    "全格子点で回復なし=(C)の範囲画定を漸近域まで完了として登録。"
    "回復点が出た場合はその格子点は(B)扱いとし、"
    "漸近命題(回復容量の被験体規模対スケーリング、劣線形か)の評価へ切り替える。"
    "1.11の定量供給予測の登録への接続は(M1-g)の結果を見てから。"
)


def train_grid_subject(point: dict, task: str, steps: int = STEPS):
    """格子点の被験体を学習する(乱数種は格子点ごとに凍結、学習長は19200で統一)。"""
    task_q(task)
    subject = MLPSubject(point["sizes"], seed=point["seed_subject"])
    subject.train(steps=steps, batch=BATCH, lr=0.05, seed=point["seed_train"], task=task)
    return subject


def high_stages(subject, task: str, *, thetas=DEFAULT_THETAS, n_x: int = 40, n_g: int = 30, opt_n_x: int = OPT_N_X, opt_n_g: int = OPT_N_G, iters_by_rung=None, lambdas=LAMBDAS, rungs=RUNGS + M1G_RUNGS, use_scorer: bool = False):
    """全高段(旧4段+漸近段4段)の(lambda)掃引(最適化+検定標本での対応測定)。"""
    q = task_q(task)
    curve = high_curve(
        subject,
        rungs=rungs,
        lambdas=lambdas,
        thetas=thetas,
        opt_n_x=opt_n_x,
        opt_n_g=opt_n_g,
        n_x=n_x,
        n_g=n_g,
        iters=400,
        iters_by_rung=ITERS_BY_RUNG if iters_by_rung is None else iters_by_rung,
        sigma=SIGMA,
        seed=SEED_OPT,
        mode=task,
        q=q,
        use_scorer=use_scorer,
    )
    return list(curve.stages)


def identity_profile_of(subject, task: str, *, thetas=DEFAULT_THETAS, n_x: int = 40, n_g: int = 30):
    """恒等段の検定標本プロファイル(全格子点で共通の測定乱数列)。"""
    from .measure import measure_full

    q = task_q(task)
    raws = measure_full(subject, thetas=thetas, n_x=n_x, n_g=n_g, seed=SEED_MEASURE, mode=task, q=q)
    return {t: r.measured for t, r in raws.items()}


def scope_registration(point_classifications: dict) -> str:
    """決定4の登録文言: 全点(C)なら漸近域拡大、回復点があれば漸近命題評価へ。"""
    if any(c == VERDICT_B for c in point_classifications.values()):
        return SCOPE_PROPOSITION
    return SCOPE_EXTENDED


def classify_point(point_verdicts) -> str:
    """曲線9点の判定から格子点の分類。どれかの段で回復(A)すれば(B)、無ければ(C)。"""
    return VERDICT_B if any(v == VERDICT_A for _, v in point_verdicts) else VERDICT_C


def assemble_point_report(
    point: dict,
    task: str,
    *,
    steps: int,
    repro16: dict,
    profile16: dict,
    verdict16: str,
    identity_profile: dict,
    stages,
) -> dict:
    """部品から1格子点の報告JSONを組立てる(run_m1g_pointと分割実行の両方が使う唯一の組立)。"""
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
        }
        for s in stages
    ]
    by_rung = {}
    for s in stages:
        cur = by_rung.get(s.rung)
        if (
            cur is None
            or s.verdict == VERDICT_A
            or (cur.verdict != VERDICT_A and s.opt.opt_cons_max < cur.opt.opt_cons_max)
        ):
            by_rung[s.rung] = s
    rung_order = []
    for s in stages:
        if s.rung not in rung_order:
            rung_order.append(s.rung)
    point_verdicts = [("linear16", verdict16)] + [(r, by_rung[r].verdict) for r in rung_order]
    classification = classify_point(point_verdicts)
    recovery_point = next((p for p, v in point_verdicts if v == VERDICT_A), None)
    return {
        "point_key": point["key"],
        "point_label": point["label"],
        "sizes": list(point["sizes"]),
        "seeds": {"subject": point["seed_subject"], "train": point["seed_train"]},
        "task": task,
        "steps": steps,
        "task2_angle_rad": TASK2_ANGLES_RAD[TASK2_ANGLE_INDEX] if task == "action" else None,
        "curve_points": list(CURVE_POINTS),
        "params_by_point": dict(PARAMS_BY_POINT),
        "iters_by_rung": dict(ITERS_BY_RUNG),
        "identity_verdict": classify(identity_profile),
        "identity_per_theta": _stage_block(identity_profile),
        "linear16": {"per_theta": _stage_block(profile16), "verdict": verdict16},
        "linear16_m1e_repro": repro16,
        "stages": stage_blocks,
        "stages_by_point": dict(point_verdicts),
        "classification": classification,
        "recovery_point": recovery_point,
        "scope": SCOPE_PROPOSITION if classification == VERDICT_B else SCOPE_EXTENDED,
    }


def run_m1g_point(
    point: dict,
    task: str,
    *,
    steps: int = STEPS,
    thetas=DEFAULT_THETAS,
    n_x: int = 40,
    n_g: int = 30,
    opt_n_x: int = OPT_N_X,
    opt_n_g: int = OPT_N_G,
    iters_by_rung=None,
    lambdas=LAMBDAS,
    linear_iters: int = LINEAR_ITERS,
    use_scorer: bool = False,
) -> dict:
    """1格子点(1タスク)の漸近容量曲線。戻り値はJSON直書きの辞書。

    (use_scorer)は高段の評価を(nichika-scorer)へ委ねる(決定20、(bit)同一)。既定は(python)正本。
    """
    q = task_q(task)
    subject = train_grid_subject(point, task, steps=steps)
    curve16, repro16 = linear16_repro(subject, task, thetas=thetas, n_x=n_x, n_g=n_g, linear_iters=linear_iters)
    profile16, verdict16 = remeasure_linear16(subject, curve16, task, thetas=thetas, n_x=n_x, n_g=n_g)
    stages = high_stages(
        subject, task, thetas=thetas, n_x=n_x, n_g=n_g, opt_n_x=opt_n_x, opt_n_g=opt_n_g,
        iters_by_rung=iters_by_rung, lambdas=lambdas, use_scorer=use_scorer,
    )
    identity_profile = identity_profile_of(subject, task, thetas=thetas, n_x=n_x, n_g=n_g)
    return assemble_point_report(
        point,
        task,
        steps=steps,
        repro16=repro16,
        profile16=profile16,
        verdict16=verdict16,
        identity_profile=identity_profile,
        stages=stages,
    )


def assemble_task_report(task: str, point_reports, *, generated: str | None = None) -> dict:
    """1タスクの全格子点から報告JSONを組立てる(点の並びは(GRID)の順に揃える)。"""
    order = [g["key"] for g in GRID]
    reports = sorted(point_reports, key=lambda r: order.index(r["point_key"]))
    per_point = {r["point_key"]: r["classification"] for r in reports}
    return {
        "version": "m1g-2026-12-04",
        "task": task,
        "steps": STEPS,
        "grid": [dict(g) for g in GRID],
        "curve_points": list(CURVE_POINTS),
        "lambdas": list(LAMBDAS),
        "preregistration": PREREGISTRATION,
        "points": reports,
        "classification_by_point": per_point,
        "scope": scope_registration(per_point),
        "asymptotic_proposition": "回復点が出た格子点について回復容量(その段のパラメータ数)を被験体規模(層数x幅)対で評価する",
    }
