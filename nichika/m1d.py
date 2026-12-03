"""M1-dドリフト観測ランナー(チェックポイント一括モード、FREEZE.mdブロック3の対象)。

1本の連続学習の途中経過(チェックポイント)を一括測定し、
一貫性対学習ステップの曲線を出す(設計書1.16のM1-d)。
測定の乱数列はチェックポイント間で同一(対応のある曲線: 同じ入力標本と
同じ攪動列で各チェックポイントを測る)。

ドリフト曲線のタスク2の測定は中間角(1.4ラジアン)の1点のみとする
(M1-cで3角とも同型の非閉包・同程度の一貫性であることを確認済み)。
出力は機械読み取り向けJSON。
"""
from .m1c import _per_theta
from .measure import DEFAULT_THETAS, TASK2_ANGLES_RAD, TASK2_AXIS, measure_full
from .quat import rotation_q
from .subjects import MLPSubject
from .stats import B_DEFAULT
from .verdict import classify

SIZES = [8, 24, 24, 4]
SCHEDULE = (300, 600, 1200, 2400, 4800, 9600, 19200)
BATCH = 16
LR = 0.05

SEED_SUBJECT = 9000
SEED_TRAIN = 9100
SEED_MSE = 9200
SEED_MEASURE_TASK1 = 9300
SEED_MEASURE_TASK2 = 9400
SEED_BOOTSTRAP_TASK1 = 9500
SEED_BOOTSTRAP_TASK2 = 9600
TASK2_ANGLE_INDEX = 1


def run_m1d(
    task: str = "product",
    *,
    schedule=SCHEDULE,
    thetas=DEFAULT_THETAS,
    n_x: int = 40,
    n_g: int = 30,
    B: int = B_DEFAULT,
    n_mse: int = 200,
) -> dict:
    """1条件(タスク)のドリフト曲線。戻り値はJSON直書きの辞書。"""
    if task not in ("product", "action"):
        raise ValueError(f"未知のタスク: {task}")
    measure_seed = SEED_MEASURE_TASK1 if task == "product" else SEED_MEASURE_TASK2
    bootstrap_seed = SEED_BOOTSTRAP_TASK1 if task == "product" else SEED_BOOTSTRAP_TASK2
    q = None
    if task == "action":
        q = rotation_q(TASK2_ANGLES_RAD[TASK2_ANGLE_INDEX], TASK2_AXIS)
    points = []

    def collect(step: int, cp) -> None:
        mse = cp.mean_squared_error(seed=SEED_MSE, n=n_mse, task=task)
        raws = measure_full(
            cp,
            thetas=thetas,
            n_x=n_x,
            n_g=n_g,
            seed=measure_seed,
            mode=task,
            q=q,
        )
        profile = {t: raw.measured for t, raw in raws.items()}
        points.append(
            {
                "steps": step,
                "mse": round(mse, 6),
                "verdict": classify(profile),
                "per_theta": _per_theta(raws, B, bootstrap_seed),
            }
        )

    subject = MLPSubject(SIZES, seed=SEED_SUBJECT)
    subject.train_with_checkpoints(
        schedule,
        batch=BATCH,
        lr=LR,
        seed=SEED_TRAIN,
        task=task,
        on_checkpoint=collect,
    )
    return {
        "version": "m1d-2026-12-03",
        "task": task,
        "sizes": SIZES,
        "batch": BATCH,
        "lr": LR,
        "schedule": list(schedule),
        "paired_measurement": "same seed across checkpoints",
        "task2_angle_rad": TASK2_ANGLES_RAD[TASK2_ANGLE_INDEX] if task == "action" else None,
        "points": points,
    }
