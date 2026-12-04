"""M1-e容量曲線ランナー((B)(C)分離、FREEZE.mdブロック4の対象)。

M1-dドリフト観測の最終チェックポイント(19200ステップ、連続学習の
末端)と同一重みの被験体で、容量曲線(恒等段と固定線形段)を測る。
被験体はm1dと同じ乱数種(subject=9000/train=9100)で再構築するため、
学習は連続でありtrain(19200)はm1d最終チェックポイントと同一重みになる。

判定は凍結判定器(classify)を線形段のプロファイルに直接適用する:
Aが返れば仮説族(線形段)に回復ゲージが存在して分類(B)、
それ以外なら「線形段までで回復せず」で分離を保留する
(高段=小規模四元数写像は未決事項)。出力は機械読み取り向けJSON。
"""
from .capacity import capacity_curve
from .measure import DEFAULT_THETAS, TASK2_ANGLES_RAD, TASK2_AXIS
from .quat import rotation_q
from .subjects import MLPSubject
from .verdict import VERDICT_A, classify

SIZES = [8, 24, 24, 4]
STEPS = 19200
BATCH = 16
LR = 0.05

SEED_SUBJECT = 9000
SEED_TRAIN = 9100
SEED_OPT = 9700
TASK2_ANGLE_INDEX = 1

OPT_N_X = 10
OPT_N_G = 10
ITERS = 1200
SIGMA = 0.15

VERDICT_B = "B"
VERDICT_UNSEPARATED = "UNSEPARATED_LINEAR"


def _stage_block(profile: dict) -> dict:
    """測定プロファイルを掃引角ごとのJSON辞書へ束ねる。"""
    block = {}
    for theta, m in profile.items():
        block[str(theta)] = {
            "nontriv_med": m.nontriv_med,
            "consistency_med": m.consistency_med,
            "hom_med": m.hom_med,
            "cross_null_med": m.cross_null_med,
        }
    return block


def run_m1e(
    task: str = "product",
    *,
    steps: int = STEPS,
    thetas=DEFAULT_THETAS,
    n_x: int = 40,
    n_g: int = 30,
    opt_n_x: int = OPT_N_X,
    opt_n_g: int = OPT_N_G,
    iters: int = ITERS,
) -> dict:
    """1条件(タスク)の容量曲線。戻り値はJSON直書きの辞書。"""
    if task not in ("product", "action"):
        raise ValueError(f"未知のタスク: {task}")
    q = None
    if task == "action":
        q = rotation_q(TASK2_ANGLES_RAD[TASK2_ANGLE_INDEX], TASK2_AXIS)
    subject = MLPSubject(SIZES, seed=SEED_SUBJECT)
    subject.train(steps=steps, batch=BATCH, lr=LR, seed=SEED_TRAIN, task=task)
    curve = capacity_curve(
        subject,
        thetas=thetas,
        n_x=n_x,
        n_g=n_g,
        opt_n_x=opt_n_x,
        opt_n_g=opt_n_g,
        iters=iters,
        sigma=SIGMA,
        seed=SEED_OPT,
        mode=task,
        q=q,
    )
    verdict_identity = classify(curve.identity_profile)
    verdict_linear = classify(curve.linear_profile)
    classification = VERDICT_B if verdict_linear == VERDICT_A else VERDICT_UNSEPARATED
    return {
        "version": "m1e-2026-12-04",
        "task": task,
        "steps": steps,
        "sizes": SIZES,
        "batch": BATCH,
        "lr": LR,
        "seeds": {
            "subject": SEED_SUBJECT,
            "train": SEED_TRAIN,
            "opt": SEED_OPT,
            "measure": SEED_OPT + 1,
        },
        "note_subject": "m1d最終チェックポイントと同一重み(同じ連続学習)",
        "task2_angle_rad": TASK2_ANGLES_RAD[TASK2_ANGLE_INDEX] if task == "action" else None,
        "optimization": {
            "iters": iters,
            "sigma": SIGMA,
            "opt_n_x": opt_n_x,
            "opt_n_g": opt_n_g,
            "score": "max consistency over thetas (ratio guard: NONTRIVIAL_RATIO_FLOOR)",
            "opt_final_score": curve.opt_score,
        },
        "measurement": {"paired": "same seed for identity and linear stages"},
        "verdict_identity": verdict_identity,
        "verdict_linear": verdict_linear,
        "classification": classification,
        "identity_per_theta": _stage_block(curve.identity_profile),
        "linear_per_theta": _stage_block(curve.linear_profile),
        "A": [list(row) for row in curve.A],
    }
