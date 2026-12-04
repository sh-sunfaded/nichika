"""容量探針(3点)・容量曲線(全掃引)と2つの測定学的発見を含む。

発見1(不変性定理): 仮説族(kappa)が両側ラッパー kappa(u) = m1・u・m2のとき、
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

from .measure import (
    DEFAULT_THETAS,
    EPS,
    _sample_xs,
    act,
    act_vector,
    measure_full,
)
from .quat import normalize, perturb, qdist, qinv, qmean, qmul, rand_unit_q
from .subjects import Subject
from .verdict import NONTRIVIAL_RATIO_FLOOR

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


# ---- 容量曲線(M1-e: (B)(C)分離) ----


@dataclass(frozen=True)
class CapacityCurve:
    """容量曲線の両端(恒等段と固定線形段)の測定プロファイル。

    判定は凍結判定器(classify)にlinear_profileを直接渡す(判定式の追加なし)。
    linear_profileがAを返せば仮説族(線形段)の中に回復するゲージが
    存在する=分類(B)。それ以外なら「線形段までで回復せず」で、
    高段(小規模四元数写像)の是非は未決事項として分離を保留する。
    """

    identity_profile: dict[float, object]
    linear_profile: dict[float, object]
    A: tuple[tuple[float, ...], ...]
    iters: int
    opt_score: float


SIGMA_HALFLIFE = 100.0
SIGMA_FLOOR = 0.01


def _apply_a(u, A) -> tuple[float, float, float, float]:
    return tuple(sum(A[i][j] * u[j] for j in range(4)) for i in range(4))  # type: ignore[return-value]


def capacity_curve(
    f: Subject,
    *,
    thetas=DEFAULT_THETAS,
    n_x: int = 40,
    n_g: int = 30,
    opt_n_x: int = 10,
    opt_n_g: int = 10,
    iters: int = 400,
    sigma: float = 0.15,
    seed: int = 0,
    mode: str = "product",
    q=None,
) -> CapacityCurve:
    """全掃引で共通の固定線形ゲージAを山登りし、恒等段と線形段を対応測定する。

    最適化は小標本(opt_n_x x opt_n_g)で行い、スコアは全掃引角の
    一貫性の最大値(全角で判定を通す必要があるため)。ただし任何掃引角で
    較正比が下限(NONTRIVIAL_RATIO_FLOOR)を割る提案は無限大として棄却する
    (収縮型の偽回復を最適化の段階から排除する)。
    提案の歩幅は焼きなまし sigma -> max(SIGMA_FLOOR, sigma*0.5^(i/SIGMA_HALFLIFE))
    で縮める(固定歩幅0.15では受理がほぼ起きず、負の結果の検出力が
    立たないことを19200ステップ被験体の予備実測で確認済み)。
    最終判定は最適化に使わない別乱数列(seed+1)の同一標本で、
    恒等段と合成被験体(kappa適用後)の両方を測る(対応測定)。
    """
    if mode not in ("product", "action"):
        raise ValueError(f"未知のモード: {mode}")
    rng = random.Random(seed)
    act_fn = act if mode == "product" else act_vector
    xs_opt = _sample_xs(rng, opt_n_x, mode, q)
    thetas = [float(t) for t in thetas]
    gammas_opt = {t: [perturb(rng, t) for _ in range(opt_n_g)] for t in thetas}

    def kappa(x, A):
        return normalize(_apply_a(tuple(f(x)), A))

    def score(A) -> float:
        cons_max = 0.0
        ratio_min = math.inf
        for t in thetas:
            cons_vals, ratio_vals = [], []
            for g in gammas_opt[t]:
                deltas = [
                    qmul(kappa(act_fn(g, x), A), qinv(kappa(x, A)))
                    for x in xs_opt
                ]
                cons_vals.append(_consistency_of(deltas))
                ratio_vals.append(_nontriv_ratio(deltas, t))
            cons_max = max(cons_max, statistics.median(cons_vals))
            ratio_min = min(ratio_min, statistics.median(ratio_vals))
        if ratio_min < NONTRIVIAL_RATIO_FLOOR:
            return math.inf
        return cons_max

    A = tuple(tuple((1.0 if i == j else 0.0) for j in range(4)) for i in range(4))
    best = score(A)
    for i in range(iters):
        step = max(SIGMA_FLOOR, sigma * (0.5 ** (i / SIGMA_HALFLIFE)))
        cand = tuple(tuple(c + rng.gauss(0.0, step) for c in row) for row in A)
        try:
            s = score(cand)
        except ValueError:
            continue
        if s < best:
            A, best = cand, s

    def kappa_subject(x):
        return normalize(_apply_a(tuple(f(x)), A))

    raws_identity = measure_full(
        f, thetas=thetas, n_x=n_x, n_g=n_g, seed=seed + 1, mode=mode, q=q
    )
    raws_linear = measure_full(
        kappa_subject, thetas=thetas, n_x=n_x, n_g=n_g, seed=seed + 1, mode=mode, q=q
    )
    return CapacityCurve(
        identity_profile={t: r.measured for t, r in raws_identity.items()},
        linear_profile={t: r.measured for t, r in raws_linear.items()},
        A=A,
        iters=iters,
        opt_score=round(best, 6),
    )
