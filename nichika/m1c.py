"""M1-c本測定ランナー(凍結条件はFREEZE.mdブロック2に従う)。

本被験体は標準タスクごとに1200と6000ステップの両条件で学習した
MLP([8, 24, 24, 4]、batch 16、lr 0.05)。測定は凍結済みの掃引・
サンプル数で行い、4量に加えて分布測定(エネルギー距離)と
ブートストラップ区間を併記する。第1タスクは半径三分位の
シフト層別(中央値のみ)、第2タスクは固定qの回転角3点を層とする。

乱数種は全てsteps(とタスク2では角の添え字)から機械的に定まり、
FREEZE.mdブロック2が正本。出力は機械読み取り向けJSON。
"""
from .measure import (
    DEFAULT_THETAS,
    TASK2_ANGLES_RAD,
    TASK2_AXIS,
    measure_full,
    measure_layers,
)
from .quat import rotation_q
from .subjects import MLPSubject
from .stats import B_DEFAULT, bootstrap_ci, dist_med
from .verdict import classify

SIZES = [8, 24, 24, 4]
STEPS = (1200, 6000)
BATCH = 16
LR = 0.05


def _seed_subject(steps: int) -> int:
    return 100 + steps


def _seed_train(steps: int) -> int:
    return 200 + steps


def _seed_mse(steps: int) -> int:
    return 300 + steps


def _seed_measure(task: str, steps: int, layer_idx: int = 0) -> int:
    if task == "product":
        return 400 + steps
    return 500 + 10 * layer_idx + steps


def _seed_bootstrap(task: str, steps: int, layer_idx: int = 0) -> int:
    if task == "product":
        return 600 + steps
    return 700 + 10 * layer_idx + steps


def _per_theta(raws, B: int, seed: int) -> dict:
    """4量+区間+分布測定を掃引角ごとに束ねる。"""
    block = {}
    for idx, (theta, raw) in enumerate(raws.items()):
        m = raw.measured
        ci = bootstrap_ci(raw, B=B, seed=seed + idx)
        block[str(theta)] = {
            "nontriv_med": m.nontriv_med,
            "consistency_med": m.consistency_med,
            "hom_med": m.hom_med,
            "cross_null_med": m.cross_null_med,
            "cons_ci": ci["consistency"],
            "hom_ci": ci["hom"],
            "dist_med": dist_med(raw),
        }
    return block


def run_m1c(
    task: str = "product",
    steps: int = 1200,
    *,
    thetas=DEFAULT_THETAS,
    n_x: int = 40,
    n_g: int = 30,
    B: int = B_DEFAULT,
    n_mse: int = 200,
) -> dict:
    """1条件(タスクx学習ステップ数)の本測定。戻り値はJSON直書きの辞書。"""
    if task not in ("product", "action"):
        raise ValueError(f"未知のタスク: {task}")
    subject = MLPSubject(SIZES, seed=_seed_subject(steps))
    subject.train(steps=steps, batch=BATCH, lr=LR, seed=_seed_train(steps), task=task)
    mse = subject.mean_squared_error(seed=_seed_mse(steps), n=n_mse, task=task)
    base = {
        "version": "m1c-2026-12-03",
        "task": task,
        "steps": steps,
        "sizes": SIZES,
        "batch": BATCH,
        "lr": LR,
        "mse": round(mse, 6),
    }
    if task == "product":
        raws = measure_full(subject, thetas=thetas, n_x=n_x, n_g=n_g, seed=_seed_measure(task, steps))
        profile = {t: raw.measured for t, raw in raws.items()}
        layers = measure_layers(subject, thetas=thetas, n_x=n_x, n_g=n_g, seed=_seed_measure(task, steps))
        base.update(
            {
                "verdict": classify(profile),
                "per_theta": _per_theta(raws, B, _seed_bootstrap(task, steps)),
                "layers": {
                    name: {str(t): vars(m) for t, m in layer.items()}
                    for name, layer in layers.items()
                },
            }
        )
        return base
    q_layers = {}
    for idx, angle in enumerate(TASK2_ANGLES_RAD):
        q = rotation_q(angle, TASK2_AXIS)
        raws = measure_full(
            subject,
            thetas=thetas,
            n_x=n_x,
            n_g=n_g,
            mode="action",
            q=q,
            seed=_seed_measure(task, steps, idx),
        )
        profile = {t: raw.measured for t, raw in raws.items()}
        q_layers[str(angle)] = {
            "axis": list(TASK2_AXIS),
            "verdict": classify(profile),
            "per_theta": _per_theta(raws, B, _seed_bootstrap(task, steps, idx)),
        }
    base["q_layers"] = q_layers
    return base
