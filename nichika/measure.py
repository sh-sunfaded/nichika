"""閉包測定本体(設計書v0.4系: 一貫性+準同型性+クロス帰無)。

測る4量(全て「小さいほど閉じている」方向ではない点に注意。
一貫性・準同型性・非自明性は小さいほど閉じている側の指標):

- 非自明性: 中心輸送T_gammaの半径(単位元への潰れ検出)
- 一貫性: 輸送delta^gamma(x)のx非依存性(群内相対分散の中央値)
- 準同型性: T_{gh}とT_g・T_hの相対距離
- クロス帰無: 別の攪動の中心との距離の比(2026-12-03採決で報告専用。
  判定式は参照しない。対照の経験較正で陽性と陰性の分布が分離しない
  ことが確定しているため、閾値は設けない)

素朴な合成一致rは任意の被験体で恒等的に成立する(自明コサイクルの罠)。
この測定はその罠を回避した第2版である。

2つの測定モード(凍結記録FREEZE.md参照):

- product(第1タスク・四元数の合成回帰): 注入は第1四元数への左掛け。
  厳密対象の輸送は攪動(gamma)そのもの。
- action(第2タスク・回転の作用回帰・案alpha): 注入はベクトル引数への
  左掛け、作用回転qは固定する。厳密対象の輸送は共役q・gamma・q^-1で、
  共役は距離を保存するため較正比はproductと同じ2sin(theta/4)に一致する。
"""
import random
import statistics
from dataclasses import dataclass
from typing import Callable, Sequence

from .quat import E, perturb, qdist, qinv, qmean, qmul, rand_pure_unit, rand_unit_q
from .subjects import Subject

EPS = 1e-9
DEFAULT_THETAS = (0.05, 0.1, 0.2, 0.4)

# 第2タスクで固定する作用回転の軸と半径(シフト層)は凍結記録に従う。
TASK2_AXIS = (0.2, 0.5, 0.8)
TASK2_ANGLES_RAD = (0.4, 1.4, 2.8)


def act(g, x: Sequence[float]) -> list[float]:
    """第1タスクの注入(H1a): 第1四元数を左から掛ける。"""
    return list(qmul(g, tuple(x[:4]))) + list(x[4:])


def act_vector(g, x: Sequence[float]) -> list[float]:
    """第2タスクの注入(案alpha・2026-12-03採決): ベクトル引数を左から掛ける。"""
    return list(x[:4]) + list(qmul(g, tuple(x[4:])))


@dataclass(frozen=True)
class MeasuredTheta:
    """1つの掃引角(theta)における4量(全て中央値)。"""

    theta: float
    nontriv_med: float
    consistency_med: float
    hom_med: float
    cross_null_med: float


@dataclass(frozen=True)
class RawTheta:
    """1つの掃引角における測定の生データ(統計器の入力)。

    deltas[i]は攪動iの輸送列(xの順)、gh_deltas[p]はペアpの合成攪動
    (gamma_{2p}・gamma_{2p+1})の輸送列(xの順)。分布測定と
    ブートストラップはこの生データから計算する。
    """

    theta: float
    xs: list
    gammas: list
    deltas: list
    pairs: list
    gh_deltas: list
    measured: MeasuredTheta


def _transport(f: Subject, g, xs: list[Sequence[float]], act_fn: Callable) -> list[tuple[float, float, float, float]]:
    return [qmul(tuple(f(act_fn(g, x))), qinv(tuple(f(x)))) for x in xs]


def _sample_xs(rng: random.Random, n_x: int, mode: str, q) -> list[list[float]]:
    if mode == "product":
        return [list(rand_unit_q(rng)) + list(rand_unit_q(rng)) for _ in range(n_x)]
    if mode == "action":
        if q is None:
            raise ValueError("actionモードでは固定する作用回転qが必須")
        return [list(q) + list(rand_pure_unit(rng)) for _ in range(n_x)]
    raise ValueError(f"未知のモード: {mode}")


def _measure_theta(f: Subject, xs, theta: float, gammas, act_fn: Callable) -> RawTheta:
    """1つの掃引角の測定。4量(中央値)と生データを一度に返す。"""
    n_g = len(gammas)
    deltas = [_transport(f, g, xs, act_fn) for g in gammas]
    centers = [qmean(ds) for ds in deltas]
    nontrivs = [qdist(t, E) for t in centers]
    consist = []
    for i in range(n_g):
        t = centers[i]
        disp = statistics.median(qdist(d, t) for d in deltas[i])
        consist.append(disp / (qdist(t, E) + EPS))
    cross = []
    for i in range(n_g):
        other = (i + 7) % n_g if n_g > 1 else i
        t2 = centers[other]
        cross.append(statistics.median(qdist(d, t2) for d in deltas[i]) / (qdist(centers[i], E) + EPS))
    pairs = [(i, i + 1) for i in range(0, n_g - 1, 2)]
    gh_deltas = []
    homs = []
    for i, j in pairs:
        gh = qmul(gammas[i], gammas[j])
        ds = _transport(f, gh, xs, act_fn)
        gh_deltas.append(ds)
        t_gh = qmean(ds)
        tg, th_ = centers[i], centers[j]
        homs.append(qdist(t_gh, qmul(tg, th_)) / (qdist(tg, E) + qdist(th_, E) + EPS))
    measured = MeasuredTheta(
        theta=float(theta),
        nontriv_med=round(statistics.median(nontrivs), 6),
        consistency_med=round(statistics.median(consist), 6),
        hom_med=round(statistics.median(homs), 6),
        cross_null_med=round(statistics.median(cross), 6),
    )
    return RawTheta(
        theta=float(theta),
        xs=list(xs),
        gammas=list(gammas),
        deltas=deltas,
        pairs=pairs,
        gh_deltas=gh_deltas,
        measured=measured,
    )


def _profile(f: Subject, xs, thetas: Sequence[float], n_g: int, rng: random.Random, act_fn: Callable) -> dict[float, MeasuredTheta]:
    out: dict[float, MeasuredTheta] = {}
    for theta in thetas:
        gammas = [perturb(rng, theta) for _ in range(n_g)]
        out[float(theta)] = _measure_theta(f, xs, theta, gammas, act_fn).measured
    return out


def measure(
    f: Subject,
    *,
    thetas: Sequence[float] = DEFAULT_THETAS,
    n_x: int = 40,
    n_g: int = 30,
    seed: int = 0,
    mode: str = "product",
    q=None,
) -> dict[float, MeasuredTheta]:
    """被験体fを攪動掃引(thetas)で測定する。戻り値は掃引角(theta)から量への写像。

    mode="action"(第2タスク)では作用回転q(単位四元数)を固定して渡す。
    """
    rng = random.Random(seed)
    xs = _sample_xs(rng, n_x, mode, q)
    act_fn = act if mode == "product" else act_vector
    return _profile(f, xs, thetas, n_g, rng, act_fn)


def measure_full(
    f: Subject,
    *,
    thetas: Sequence[float] = DEFAULT_THETAS,
    n_x: int = 40,
    n_g: int = 30,
    seed: int = 0,
    mode: str = "product",
    q=None,
) -> dict[float, RawTheta]:
    """measure()と同じ乱数列で測定し、生データ(RawTheta)を返す。

    統計器(分布測定・ブートストラップ)はこの生データを使う。
    攪動の乱数列はmeasure()と同一(seed共通)なので、
    measure()の4量と本関数が返す量は一致する。
    """
    rng = random.Random(seed)
    xs = _sample_xs(rng, n_x, mode, q)
    act_fn = act if mode == "product" else act_vector
    out: dict[float, RawTheta] = {}
    for theta in thetas:
        gammas = [perturb(rng, theta) for _ in range(n_g)]
        out[float(theta)] = _measure_theta(f, xs, theta, gammas, act_fn)
    return out


def measure_layers(
    f: Subject,
    *,
    thetas: Sequence[float] = DEFAULT_THETAS,
    n_x: int = 40,
    n_g: int = 30,
    seed: int = 0,
) -> dict[str, dict[float, MeasuredTheta]]:
    """第1タスクのシフト層別測定(2026-12-03採決)。

    入力半径(|q1-E|+|q2-E|)の三分位で「近傍・中間・遠方」の3層に分け、
    層ごとに測定する。攪動列は層間で同一(seed+1の乱数列を層ごとに使う)。
    戻り値は {層名: {theta: MeasuredTheta}}。
    """
    rng = random.Random(seed)
    pool = [list(rand_unit_q(rng)) + list(rand_unit_q(rng)) for _ in range(3 * n_x)]
    radii = sorted(qdist(tuple(x[:4]), E) + qdist(tuple(x[4:]), E) for x in pool)
    b1 = radii[len(radii) // 3]
    b2 = radii[2 * len(radii) // 3]
    layers = {"近傍": [], "中間": [], "遠方": []}
    for x in pool:
        r = qdist(tuple(x[:4]), E) + qdist(tuple(x[4:]), E)
        name = "近傍" if r <= b1 else ("中間" if r <= b2 else "遠方")
        layers[name].append(x)
    out = {}
    for name, xs in layers.items():
        out[name] = _profile(f, xs, thetas, n_g, random.Random(seed + 1), act)
    return out
