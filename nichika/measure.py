"""閉包測定本体(設計書v0.4系: 一貫性+準同型性+クロス帰無)。

測る4量(全て「小さいほど閉じている」方向ではない点に注意。
クロス帰無だけは大きいほど情報がある):

- 非自明性: 中心輸送T_gammaの半径(単位元への潰れ検出)
- 一貫性: 輸送delta^gamma(x)のx非依存性(群内相対分散の中央値)
- 準同型性: T_{gh}とT_g・T_hの相対距離
- クロス帰無: 別の攪動の中心との距離の比(1.6以上で情報あり)

素朴な合成一致rは任意の被験体で恒等的に成立する(自明コサイクルの罠)。
この測定はその罠を回避した第2版である。
"""
import random
import statistics
from dataclasses import dataclass
from typing import Callable, Sequence

from .quat import E, perturb, qdist, qinv, qmean, qmul, rand_unit_q
from .subjects import Subject

EPS = 1e-9
DEFAULT_THETAS = (0.05, 0.1, 0.2, 0.4)


def act(g, x: Sequence[float]) -> list[float]:
    """入力側攪動(仮説H1a): 第1四元数を左から掛ける。"""
    return list(qmul(g, tuple(x[:4]))) + list(x[4:])


@dataclass(frozen=True)
class MeasuredTheta:
    """1つのthetaにおける4量(全て中央値)。"""

    theta: float
    nontriv_med: float
    consistency_med: float
    hom_med: float
    cross_null_med: float


def _transport(f: Subject, g, xs: list[Sequence[float]]) -> list[tuple[float, float, float, float]]:
    return [qmul(tuple(f(act(g, x))), qinv(tuple(f(x)))) for x in xs]


def measure(
    f: Subject,
    *,
    thetas: Sequence[float] = DEFAULT_THETAS,
    n_x: int = 40,
    n_g: int = 30,
    seed: int = 0,
) -> dict[float, MeasuredTheta]:
    """被験体fを攪動掃引thetasで測定する。戻り値はtheta->MeasuredTheta。"""
    rng = random.Random(seed)
    xs = [list(rand_unit_q(rng)) + list(rand_unit_q(rng)) for _ in range(n_x)]
    out: dict[float, MeasuredTheta] = {}
    for theta in thetas:
        gammas = [perturb(rng, theta) for _ in range(n_g)]
        deltas = {i: _transport(f, g, xs) for i, g in enumerate(gammas)}
        centers = {i: qmean(ds) for i, ds in deltas.items()}
        nontrivs = [qdist(centers[i], E) for i in range(n_g)]
        consist = []
        for i in range(n_g):
            t = centers[i]
            disp = statistics.median(qdist(d, t) for d in deltas[i])
            consist.append(disp / (qdist(t, E) + EPS))
        keys = list(range(n_g))
        cross = []
        for i in keys:
            other = keys[(i + 7) % n_g] if n_g > 1 else i
            t2 = centers[other]
            cross.append(statistics.median(qdist(d, t2) for d in deltas[i]) / (qdist(centers[i], E) + EPS))
        homs = []
        for i in range(0, n_g - 1, 2):
            g, h = gammas[i], gammas[i + 1]
            gh = qmul(g, h)
            ds = _transport(f, gh, xs)
            t_gh = qmean(ds)
            tg, th_ = centers[i], centers[i + 1]
            homs.append(qdist(t_gh, qmul(tg, th_)) / (qdist(tg, E) + qdist(th_, E) + EPS))
        out[float(theta)] = MeasuredTheta(
            theta=float(theta),
            nontriv_med=round(statistics.median(nontrivs), 6),
            consistency_med=round(statistics.median(consist), 6),
            hom_med=round(statistics.median(homs), 6),
            cross_null_med=round(statistics.median(cross), 6),
        )
    return out
