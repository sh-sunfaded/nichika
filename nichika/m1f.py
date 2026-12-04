"""M1-f高段容量曲線ランナー(FREEZE.mdブロック5の対象、設計書1.22採決)。

容量曲線の5点(16/20/24/48/96)を測る。16点はM1-eの凍結プロトコル
(opt 10x10、seed=9700)の再現で取り、高段(実アフィン20・単隠れ四元数層
24/48/96)は正則化付きの焼きなまし(opt 40x30、恒等減衰(lambda)の掃引)で
最適化する。判定は凍結判定器(classify)を各段の検定標本プロファイルに
直接適用する(判定式の追加なし)。

run_m1fは部品(train・16点再現・高段・恒等測定・組立)の合成であり、
各部品は単独実行も可能(測定が長いため呼び出しを分割して走らせる場合に
同じ部品と乱数列で結果を完全一致させるため)。

事前登録文言(決定3): 高段の全掃引点で検定標本の回復なし=その被験体は
分類(C)確定。さらに合成回帰の境界被験体が(C)なら、打ち切り基準の
条件1(分布内で(C)かつ容量どの段でも平坦)の成立(1/3)まで登録する。
判定(B)が出た場合は1.11の予測登録へ(既に事前登録済み)。
"""
from .capacity import _apply_a, capacity_curve
from .measure import DEFAULT_THETAS, TASK2_ANGLES_RAD, TASK2_AXIS, measure_full
from .quat import normalize, rotation_q
from .rungs import PARAMS_BY_RUNG, RUNGS, high_curve
from .subjects import MLPSubject
from .verdict import VERDICT_A, classify

SIZES = [8, 24, 24, 4]
STEPS = 19200
BATCH = 16
LR = 0.05

SEED_SUBJECT = 9000
SEED_TRAIN = 9100
TASK2_ANGLE_INDEX = 1

# 16点: M1-e凍結プロトコルの再現(FREEZE.mdブロック4と同一設定)
LINEAR_ITERS = 1200
LINEAR_SIGMA = 0.15
LINEAR_SEED_OPT = 9700
LINEAR_OPT_N_X = 10
LINEAR_OPT_N_G = 10

# 高段: 決定1(段の族)・決定2(正則化)の実装側
OPT_N_X = 40
OPT_N_G = 30
ITERS = 400
SIGMA = 0.15
LAMBDAS = (0.0, 0.01, 0.1)
SEED_OPT = 9800
SEED_ANNEAL = SEED_OPT + 1
SEED_MEASURE = SEED_OPT + 2

CURVE_POINTS = ("linear16", "affine20", "hidden24", "hidden48", "hidden96")

VERDICT_B = "B"
VERDICT_C = "C"
PREREGISTRATION = (
    "高段の全掃引点で検定標本の回復なし=その被験体は分類(C)確定。"
    "合成回帰の境界被験体が(C)なら打ち切り基準の条件1の成立(1/3)まで登録。"
    "判定(B)の場合は1.11の予測登録へ(追加の採決は不要)。"
)


def task_q(task: str):
    """タスク名を検査し、作用回帰なら固定回転qを返す。"""
    if task not in ("product", "action"):
        raise ValueError(f"未知のタスク: {task}")
    if task == "action":
        return rotation_q(TASK2_ANGLES_RAD[TASK2_ANGLE_INDEX], TASK2_AXIS)
    return None


def train_subject(task: str, steps: int = STEPS):
    """被験体を学習する(m1d最終チェックポイントと同一重みの連続学習)。"""
    subject = MLPSubject(SIZES, seed=SEED_SUBJECT)
    subject.train(steps=steps, batch=BATCH, lr=LR, seed=SEED_TRAIN, task=task)
    return subject


def _stage_block(profile: dict) -> dict:
    """測定プロファイルを掃引角ごとのJSON辞書へ束ねる。"""
    return {
        str(theta): {
            "nontriv_med": m.nontriv_med,
            "consistency_med": m.consistency_med,
            "hom_med": m.hom_med,
            "cross_null_med": m.cross_null_med,
        }
        for theta, m in profile.items()
    }


def classify_curve(point_verdicts) -> str:
    """曲線5点の判定から全体分類。どれかの段で回復(A)すれば(B)、無ければ(C)。"""
    return VERDICT_B if any(v == VERDICT_A for _, v in point_verdicts) else VERDICT_C


def cutoff_condition_1(task: str, classification: str) -> bool:
    """打ち切り基準の条件1(1/3): 合成回帰の境界被験体が(C)確定。"""
    return task == "product" and classification == VERDICT_C


def linear16_repro(subject, task: str, *, thetas=DEFAULT_THETAS, n_x: int = 40, n_g: int = 30, linear_iters: int = LINEAR_ITERS):
    """16点: M1-e凍結プロトコルの再現。判定・A行列・測定値まで一致するはず。"""
    q = task_q(task)
    curve16 = capacity_curve(
        subject,
        thetas=thetas,
        n_x=n_x,
        n_g=n_g,
        opt_n_x=LINEAR_OPT_N_X,
        opt_n_g=LINEAR_OPT_N_G,
        iters=linear_iters,
        sigma=LINEAR_SIGMA,
        seed=LINEAR_SEED_OPT,
        mode=task,
        q=q,
    )
    verdict16_identity = classify(curve16.identity_profile)
    verdict16_linear = classify(curve16.linear_profile)
    repro16 = {
        "optimization": {
            "iters": linear_iters,
            "sigma": LINEAR_SIGMA,
            "opt_n_x": LINEAR_OPT_N_X,
            "opt_n_g": LINEAR_OPT_N_G,
            "seed": LINEAR_SEED_OPT,
            "score": "max consistency over thetas (ratio guard: NONTRIVIAL_RATIO_FLOOR)",
            "opt_final_score": curve16.opt_score,
        },
        "measurement": {"seed": LINEAR_SEED_OPT + 1, "paired": "same seed for identity and linear stages"},
        "verdict_identity": verdict16_identity,
        "verdict_linear": verdict16_linear,
        "classification_m1e": VERDICT_B if verdict16_linear == VERDICT_A else "UNSEPARATED_LINEAR",
        "identity_per_theta": _stage_block(curve16.identity_profile),
        "linear_per_theta": _stage_block(curve16.linear_profile),
        "A": [list(row) for row in curve16.A],
    }
    return curve16, repro16


def remeasure_linear16(subject, curve16, task: str, *, thetas=DEFAULT_THETAS, n_x: int = 40, n_g: int = 30):
    """16点の検定標本での再測定(M1-fの測定乱数列で、高段と対応)。"""
    q = task_q(task)
    A16 = curve16.A

    def kappa16_subject(x):
        return normalize(_apply_a(tuple(subject(x)), A16))

    raws16 = measure_full(
        kappa16_subject, thetas=thetas, n_x=n_x, n_g=n_g, seed=SEED_MEASURE, mode=task, q=q
    )
    profile16 = {t: r.measured for t, r in raws16.items()}
    return profile16, classify(profile16)


def high_stages(subject, rung: str, task: str, *, lambdas=LAMBDAS, thetas=DEFAULT_THETAS, opt_n_x: int = OPT_N_X, opt_n_g: int = OPT_N_G, n_x: int = 40, n_g: int = 30, iters: int = ITERS):
    """1段の(lambda)掃引(最適化+検定標本での対応測定)。"""
    q = task_q(task)
    curve = high_curve(
        subject,
        rungs=(rung,),
        lambdas=lambdas,
        thetas=thetas,
        opt_n_x=opt_n_x,
        opt_n_g=opt_n_g,
        n_x=n_x,
        n_g=n_g,
        iters=iters,
        sigma=SIGMA,
        seed=SEED_OPT,
        mode=task,
        q=q,
    )
    return curve.stages


def identity_profile_of(subject, task: str, *, thetas=DEFAULT_THETAS, n_x: int = 40, n_g: int = 30):
    """恒等段の検定標本プロファイル(M1-fの測定乱数列)。"""
    q = task_q(task)
    raws = measure_full(subject, thetas=thetas, n_x=n_x, n_g=n_g, seed=SEED_MEASURE, mode=task, q=q)
    return {t: r.measured for t, r in raws.items()}


def assemble_report(
    task: str,
    steps: int,
    *,
    thetas=DEFAULT_THETAS,
    lambdas=LAMBDAS,
    repro16: dict,
    profile16: dict,
    verdict16: str,
    identity_profile: dict,
    stages,
) -> dict:
    """部品から報告JSONを組立てる(run_m1fと分割実行の両方が使う唯一の組立)。"""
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

    # 点ごとの判定(高段は(lambda)掃引のどれかで回復すればその段で回復。
    # 回復が無い段は、最も一貫性を下げられた(lambda掃引でopt_cons_max最小の)
    # 試行の判定を代表として載せる)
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
    classification = classify_curve(point_verdicts)
    recovery_point = next((p for p, v in point_verdicts if v == VERDICT_A), None)

    return {
        "version": "m1f-2026-12-04",
        "task": task,
        "steps": steps,
        "sizes": SIZES,
        "batch": BATCH,
        "lr": LR,
        "seeds": {
            "subject": SEED_SUBJECT,
            "train": SEED_TRAIN,
            "opt_sample": SEED_OPT,
            "anneal": SEED_ANNEAL,
            "measure": SEED_MEASURE,
        },
        "task2_angle_rad": TASK2_ANGLES_RAD[TASK2_ANGLE_INDEX] if task == "action" else None,
        "curve_points": list(CURVE_POINTS),
        "params_by_point": {"linear16": 16, **{r: PARAMS_BY_RUNG[r] for r in RUNGS}},
        "lambdas": list(lambdas),
        "preregistration": PREREGISTRATION,
        "identity_verdict": classify(identity_profile),
        "identity_per_theta": _stage_block(identity_profile),
        "linear16": {"per_theta": _stage_block(profile16), "verdict": verdict16},
        "linear16_m1e_repro": repro16,
        "stages": stage_blocks,
        "stages_by_point": dict(point_verdicts),
        "classification": classification,
        "recovery_point": recovery_point,
        "cutoff_condition_1": cutoff_condition_1(task, classification),
    }


def run_m1f(
    task: str = "product",
    *,
    steps: int = STEPS,
    thetas=DEFAULT_THETAS,
    n_x: int = 40,
    n_g: int = 30,
    opt_n_x: int = OPT_N_X,
    opt_n_g: int = OPT_N_G,
    iters: int = ITERS,
    lambdas=LAMBDAS,
    linear_iters: int = LINEAR_ITERS,
    rungs=RUNGS,
) -> dict:
    """1条件(タスク)の高段容量曲線。戻り値はJSON直書きの辞書。"""
    task_q(task)
    subject = train_subject(task, steps)
    curve16, repro16 = linear16_repro(subject, task, thetas=thetas, n_x=n_x, n_g=n_g, linear_iters=linear_iters)
    profile16, verdict16 = remeasure_linear16(subject, curve16, task, thetas=thetas, n_x=n_x, n_g=n_g)
    stages = []
    for rung in rungs:
        stages.extend(
            high_stages(
                subject, rung, task, lambdas=lambdas, thetas=thetas,
                opt_n_x=opt_n_x, opt_n_g=opt_n_g, n_x=n_x, n_g=n_g, iters=iters,
            )
        )
    identity_profile = identity_profile_of(subject, task, thetas=thetas, n_x=n_x, n_g=n_g)
    return assemble_report(
        task,
        steps,
        thetas=thetas,
        lambdas=lambdas,
        repro16=repro16,
        profile16=profile16,
        verdict16=verdict16,
        identity_profile=identity_profile,
        stages=stages,
    )
