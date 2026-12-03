"""容量探針(3点)と2つの測定学的発見を含む。

発見1(不変性定理): 仮説族kappaが両側ラッパー kappa(u) = m1・u・m2のとき、
変換後の輸送は kappa(f(gx))・kappa(f(x))^-1 = m1・delta・m1^-1 となり、
m2は商で消え、m1による共役は距離を保存する。よって両側ラッパーは
一貫性を一切変えられない(輸送は商であり、出力側の二側ゲージは消える)。
設計書v0.4.2以前の「7自由度ラッパーで一貫性が縮む」という旧スパイク記録は
式の誤りによる産物として取り下げ済み。

発見2(収縮の混入): 正規化を挟む固定線形写像 kappa(u) = normalize(A・u)は
一貫性を本当に動かせる最初の段だが、Aが出力を潰す方向へ逸れると
一貫性が下がって見えても効果量(非自明性)が崩れる。したがって
容量の判定は「一貫性の低下」だけでは書けず、必ず非自明性(較正比)と
並べて報告する(収縮型の偽回復、設計書1.1の偽陽性の容量版)。
"""
import math
import random
import statistics
from dataclasses import dataclass

from .measure import EPS, act
from .quat import normalize, perturb, qdist, qinv, qmean, qmul, rand_unit_q
from .subjects import Subject

E = (1.0, 0.0, 0.0, 0.0)


@dataclass(frozen=True)
class CapacityResult:
    identity_consistency: float
    two_sided_consistency: float
    linear_consistency: float
    identity_nontriv_ratio: float
    linear_nontriv_ratio: float
    m1: tuple[float, float, float, float]
    m2: tuple[float, float, float, float]
    A: tuple[tuple[float, ...], ...]


def _transports(f: Subject, xs, g):
    return [qmul(tuple(f(act(g, x))), qinv(tuple(f(x)))) for x in xs]


def _consistency_of(deltas) -> float:
    t = qmean(deltas)
    disp = statistics.median(qdist(d, t) for d in deltas)
    return disp / (qdist(t, E) + EPS)


def _nontriv_ratio(deltas, theta: float) -> float:
    """輸送中心の較正比(陽性対照の理論半径で割った効果量)。"""
    t = qmean(deltas)
    return qdist(t, E) / (2.0 * math.sin(theta / 4.0) + EPS)


def _two_sided_probe(f: Subject, xs, gammas, rng, iters):
    """両側ラッパーの山登り。定理により恒等と必ず一致する(検収用)。"""
    raw = [_transports(f, xs, g) for g in gammas]
    identity = statistics.median(_consistency_of(ds) for ds in raw)
    m1, m2 = E, E
    best = identity
    for _ in range(iters):
        c1 = normalize(tuple(c + rng.gauss(0.0, 0.1) for c in m1))
        c2 = normalize(tuple(c + rng.gauss(0.0, 0.1) for c in m2))
        wrapped = [[qmul(c1, qmul(d, qinv(c1))) for d in ds] for ds in raw]
        score = statistics.median(_consistency_of(ds) for ds in wrapped)
        if score < best:
            m1, m2, best = c1, c2, score
    return identity, best, m1, m2


def _linear_probe(f: Subject, xs, gammas, rng, iters, theta: float):
    """固定線形写像 kappa(u) = normalize(A・u) の山登り(正規化を挟むため消えない)。"""
    A = tuple(tuple((1.0 if i == j else 0.0) for j in range(4)) for i in range(4))

    def apply_a(u, A):
        return tuple(sum(A[i][j] * u[j] for j in range(4)) for i in range(4))

    def kappa_subject(x, A):
        return normalize(apply_a(tuple(f(x)), A))

    def measure_with_A(A, theta):
        cons_vals, ratio_vals = [], []
        for g in gammas:
            deltas = [
                qmul(kappa_subject(act(g, x), A), qinv(kappa_subject(x, A)))
                for x in xs
            ]
            cons_vals.append(_consistency_of(deltas))
            ratio_vals.append(_nontriv_ratio(deltas, theta))
        return statistics.median(cons_vals), statistics.median(ratio_vals)

    best, best_ratio = measure_with_A(A, theta)
    for _ in range(iters):
        cand = tuple(tuple(c + rng.gauss(0.0, 0.15) for c in row) for row in A)
        score, ratio = measure_with_A(cand, theta)
        if score < best:
            A, best, best_ratio = cand, score, ratio
    return best, best_ratio, A


def capacity_probe(
    f: Subject,
    *,
    theta: float = 0.2,
    n_g: int = 10,
    n_x: int = 10,
    iters: int = 60,
    seed: int = 0,
) -> CapacityResult:
    """容量3点: 恒等・両側ラッパー(不変性の検収)・固定線形写像(最初の有効段)。"""
    rng = random.Random(seed)
    xs = [list(rand_unit_q(rng)) + list(rand_unit_q(rng)) for _ in range(n_x)]
    gammas = [perturb(rng, theta) for _ in range(n_g)]
    identity, two_sided, m1, m2 = _two_sided_probe(f, xs, gammas, rng, iters)
    raw_ratios = [
        _nontriv_ratio(_transports(f, xs, g), theta) for g in gammas
    ]
    identity_ratio = statistics.median(raw_ratios)
    linear, linear_ratio, A = _linear_probe(f, xs, gammas, rng, iters, theta)
    return CapacityResult(
        identity_consistency=round(identity, 6),
        two_sided_consistency=round(two_sided, 6),
        linear_consistency=round(linear, 6),
        identity_nontriv_ratio=round(identity_ratio, 6),
        linear_nontriv_ratio=round(linear_ratio, 6),
        m1=m1,
        m2=m2,
        A=A,
    )
