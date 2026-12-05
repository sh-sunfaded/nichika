"""高段ゲージ族(M1-f・設計書1.22採決): 実アフィン段と単隠れ四元数層。

容量階梯の高段(仕様会議第1回・2026-12-04採決):
- 中間段=実アフィン写像 kappa(u) = normalize(A・u + b)(20パラメータ)。
  乗法では書けない定数の引き寄せを最初に許す段で、線形段(16パラメータ)
  との連続性が最も高い。
- 最上段=単隠れ四元数層 kappa(u) = normalize(sum_j v_j (x) phi(w_j (x) u + c_j))
  (隠れ幅h=2/4/8、24/48/96パラメータ)。容量曲線は16/20/24/48/96の5点。

活性化(phi)は成分別(ReLU)(実部を含む全4成分に適用)。恒等初期化は(ReLU)対で
正確に恒等を表現する: unit0=(w=E, c=0, v=E)がReLU(u)、
unit1=(w=-E, c=0, v=-E)が-ReLU(-u)を寄与し、和がuに一致する
(ReLU(z)-ReLU(-z)=z)。残りの(unit)は零で初期化し、山登りで成長を許す。

正則化(決定2・案gamma)=恒等減衰: スコアに(lambda)倍の
「パラメータの恒等からの距離」を加算し、kappaを恒等近傍に留めて
容量の効果と変形の効果を分離する。最適化標本は40x30(検定標本と同規模)。
"""
import math
import random
import statistics
from dataclasses import dataclass
from typing import Callable, Sequence

from .capacity import SIGMA_FLOOR, SIGMA_HALFLIFE, _consistency_of, _nontriv_ratio
from .measure import DEFAULT_THETAS, _sample_xs, act, act_vector, measure_full
from .quat import E, normalize, perturb, qinv, qmul
from .subjects import Subject
from .verdict import NONTRIVIAL_RATIO_FLOOR, classify

# (nichika-scorer)は前提(決定20、本人指示で任意から前提へ)。純標準ライブラリの保証は破棄した。
from nichika_scorer import GaugeScorer as _GaugeScorer

HIDDEN_WIDTHS = (2, 4, 8)
RUNGS = ("affine20", "hidden24", "hidden48", "hidden96")
# M1-gの漸近段(仕様会議第2回・決定3): 幅延長(h=16/32)と2層隠れ(h=4/8の2層)。
M1G_HIDDEN_WIDTHS = (16, 32)
M1G_RUNGS = ("hidden192", "hidden384", "hidden96x2", "hidden192x2")
# M1-hの補間段(仕様会議第3回・決定16): 回復境界付近(線形16・アフィン20の間と下)を埋める。
# いずれもアフィン20ベクトル(A行優先16+b4)の先頭(n)成分だけを自由とし、残りは恒等の値
# (Aは単位行列、bは零)に固定する入れ子の部分族。恒等初期化は正確に恒等で、(n)=16は(linear16)の
# 自由度に当たる。
M1H_RUNGS = ("linear12", "linear14", "affine18")
M1H_FREE_PREFIX = {"linear12": 12, "linear14": 14, "affine18": 18}
PARAMS_BY_RUNG = {
    "linear12": 12,
    "linear14": 14,
    "affine18": 18,
    "affine20": 20,
    "hidden24": 24,
    "hidden48": 48,
    "hidden96": 96,
    "hidden192": 192,
    "hidden384": 384,
    "hidden96x2": 96,
    "hidden192x2": 192,
}


def n_params(rung: str) -> int:
    if rung not in PARAMS_BY_RUNG:
        raise ValueError(f"未知の段: {rung}")
    return PARAMS_BY_RUNG[rung]


def _layer_width(rung: str) -> int:
    """1層あたりの隠れ幅。2層段(x2付き)は総パラメータの半分を1層が持つ。"""
    total = PARAMS_BY_RUNG[rung]
    h = total // 12 if not rung.endswith("x2") else total // 24
    return h


def _hidden_units(rung: str, params: Sequence[float]) -> list[tuple]:
    """隠れ(unit)の(w, c, v)三つ組の並び。"""
    h = _layer_width(rung)
    if len(params) != 12 * h:
        raise ValueError(f"段{rung}のパラメータ数が不正: {len(params)}")
    return [
        (tuple(params[12 * j : 12 * j + 4]), tuple(params[12 * j + 4 : 12 * j + 8]), tuple(params[12 * j + 8 : 12 * j + 12]))
        for j in range(h)
    ]


def _identity_layer_units(h: int) -> list[tuple]:
    """1層分の恒等初期化: (ReLU)対2unitと残りの零unit。"""
    units = [E + (0.0, 0.0, 0.0, 0.0) + E, (-1.0, 0.0, 0.0, 0.0) + (0.0,) * 4 + (-1.0, 0.0, 0.0, 0.0)]
    units += [(0.0,) * 12] * (h - 2)
    return units


def identity_params(rung: str) -> tuple[float, ...]:
    """恒等ゲージの初期パラメータ。2層段は各層が(ReLU)対で正確に恒等。"""
    if rung == "affine20":
        A = tuple((1.0 if i == j else 0.0) for i in range(4) for j in range(4))
        return A + (0.0, 0.0, 0.0, 0.0)
    if rung in M1H_FREE_PREFIX:
        return identity_params("affine20")[: M1H_FREE_PREFIX[rung]]
    h = _layer_width(rung)
    n_layers = 2 if rung.endswith("x2") else 1
    out = []
    for _ in range(n_layers):
        for u in _identity_layer_units(h):
            out.extend(u)
    return tuple(out)


def identity_distance(rung: str, params: Sequence[float]) -> float:
    """パラメータの恒等からのユークリッド距離(恒等減衰の罰項)。"""
    pid = identity_params(rung)
    return math.sqrt(sum((p - q) * (p - q) for p, q in zip(params, pid)))


def make_kappa(rung: str, params: Sequence[float]) -> Callable:
    """パラメータからゲージ写像kappa(単位四元数->単位四元数)を作る。"""
    if rung in M1H_FREE_PREFIX:
        n = M1H_FREE_PREFIX[rung]
        if len(params) != n:
            raise ValueError(f"段{rung}のパラメータ数が不正: {len(params)}")
        return make_kappa("affine20", tuple(params) + identity_params("affine20")[n:])
    if rung == "affine20":
        if len(params) != 20:
            raise ValueError(f"段affine20のパラメータ数が不正: {len(params)}")
        rows = [tuple(params[4 * i : 4 * (i + 1)]) for i in range(4)]
        b = tuple(params[16:20])

        def kappa(u):
            return normalize(
                (
                    rows[0][0] * u[0] + rows[0][1] * u[1] + rows[0][2] * u[2] + rows[0][3] * u[3] + b[0],
                    rows[1][0] * u[0] + rows[1][1] * u[1] + rows[1][2] * u[2] + rows[1][3] * u[3] + b[1],
                    rows[2][0] * u[0] + rows[2][1] * u[1] + rows[2][2] * u[2] + rows[2][3] * u[3] + b[2],
                    rows[3][0] * u[0] + rows[3][1] * u[1] + rows[3][2] * u[2] + rows[3][3] * u[3] + b[3],
                )
            )

        return kappa

    layers: list[list[tuple]] = []
    if rung.endswith("x2"):
        h = _layer_width(rung)
        layers.append(_hidden_units(rung, tuple(params[: 12 * h])))
        layers.append(_hidden_units(rung, tuple(params[12 * h :])))
    else:
        layers.append(_hidden_units(rung, params))

    def _apply_layer(units, u):
        s0 = s1 = s2 = s3 = 0.0
        for w, c, v in units:
            t = qmul(w, u)
            r0 = t[0] + c[0]
            r1 = t[1] + c[1]
            r2 = t[2] + c[2]
            r3 = t[3] + c[3]
            if r0 < 0.0:
                r0 = 0.0
            if r1 < 0.0:
                r1 = 0.0
            if r2 < 0.0:
                r2 = 0.0
            if r3 < 0.0:
                r3 = 0.0
            r = qmul(v, (r0, r1, r2, r3))
            s0 += r[0]
            s1 += r[1]
            s2 += r[2]
            s3 += r[3]
        return normalize((s0, s1, s2, s3))

    if len(layers) == 1:
        units0 = layers[0]

        def kappa(u):
            return _apply_layer(units0, u)

    else:
        units1, units2 = layers[0], layers[1]

        def kappa(u):
            return _apply_layer(units2, _apply_layer(units1, u))

    return kappa


@dataclass(frozen=True)
class HighOpt:
    """1つの(段, lambda)の焼きなまし結果。"""

    rung: str
    lam: float
    params: tuple
    iters: int
    accepts: int
    opt_score: float
    opt_cons_max: float
    opt_ratio_min: float
    penalty: float


def build_opt_cache(
    f: Subject,
    *,
    thetas=DEFAULT_THETAS,
    opt_n_x: int = 40,
    opt_n_g: int = 30,
    seed: int = 0,
    mode: str = "product",
    q=None,
) -> dict:
    """最適化標本の被験体出力を先回りで全て計算して保存する。

    ゲージ(kappa)は(f)の出力に後から掛かるだけなので、f(g・x)とf(x)は
    kappaのパラメータによらず不変。score評価のたびにMLPを再評価する
    必要をなくす(M1-fは標本が40x30でM1-eの12倍重いため)。
    戻り値: {theta: [攪動ごとの[(f(g・x), f(x)), ...]}。
    """
    rng = random.Random(seed)
    act_fn = act if mode == "product" else act_vector
    xs = _sample_xs(rng, opt_n_x, mode, q)
    cache = {}
    for t in thetas:
        gammas = [perturb(rng, t) for _ in range(opt_n_g)]
        cache[float(t)] = [
            [(tuple(f(act_fn(g, x))), tuple(f(x))) for x in xs] for g in gammas
        ]
    return cache


def _score_parts(kappa, cache, thetas, *, bound=None, best=None) -> tuple[float, float, bool]:
    """全掃引角の一貫性の最大値と較正比の最小値(収縮ガードの材料)。

    (best)を渡すと早期棄却((案A))が働く。掃引角を1件処理するごとに
    (1) 暫定の(ratio_min)が下限((NONTRIVIAL_RATIO_FLOOR))未満なら残りを打ち切り、
    (2) 暫定の(cons_max + bound)が(best)以上なら残りを打ち切る((bound)は提案で
    確定する(lambda)倍の恒等距離)。暫定の(ratio_min)は単調非増加、(cons_max)は
    単調非減少なので、打ち切ってもガード判定と受理判定は変わらない。
    戻り値の3番目は打ち切りが起きたかどうか((best)が(None)なら常に(False))。
    """
    cons_max = 0.0
    ratio_min = math.inf
    for t in thetas:
        cons_vals, ratio_vals = [], []
        for pairs in cache[t]:
            deltas = [qmul(kappa(p[0]), qinv(kappa(p[1]))) for p in pairs]
            cons_vals.append(_consistency_of(deltas))
            ratio_vals.append(_nontriv_ratio(deltas, t))
        cons_max = max(cons_max, statistics.median(cons_vals))
        ratio_min = min(ratio_min, statistics.median(ratio_vals))
        if best is not None:
            if ratio_min < NONTRIVIAL_RATIO_FLOOR:
                return cons_max, ratio_min, True
            if cons_max + bound >= best:
                return cons_max, ratio_min, True
    return cons_max, ratio_min, False


def score_params(rung: str, params, cache, thetas, lam: float, *, best=None) -> tuple[float, float, float, bool]:
    """1提案のスコア(一貫性の最大値+lambda x 恒等距離)と内訳を返す。

    (best)を渡すと早期棄却((案A))で残りの掃引角を打ち切る(駆動ループ用)。
    渡さない((None))ときは全掃引角を計算した完全評価を返す(照合の対象)。
    打ち切った提案のスコアは(inf)、戻り値の4番目が打ち切り。
    較正比が下限を割る提案は完全評価でも(inf)として棄却する(収縮型の偽回復の排除)。
    """
    kappa = make_kappa(rung, params)
    pen = identity_distance(rung, params)
    bound = lam * pen
    cons_max, ratio_min, aborted = _score_parts(kappa, cache, thetas, bound=bound, best=best)
    if aborted or ratio_min < NONTRIVIAL_RATIO_FLOOR:
        return math.inf, cons_max, ratio_min, aborted
    return cons_max + bound, cons_max, ratio_min, False


def high_optimize(
    f: Subject,
    *,
    rung: str,
    lam: float = 0.0,
    thetas=DEFAULT_THETAS,
    opt_n_x: int = 40,
    opt_n_g: int = 30,
    iters: int = 400,
    sigma: float = 0.15,
    seed: int = 0,
    mode: str = "product",
    q=None,
    cache=None,
    early_reject: bool = True,
    abort_log: list | None = None,
    scorer=None,
) -> HighOpt:
    """1つの(段, lambda)の焼きなまし。スコア=一貫性の最大値+lambda x 恒等距離。

    提案乱数列はseed+1(標本はseed)。較正比ガードはM1-eと同じ:
    任何掃引角で較正比が下限(NONTRIVIAL_RATIO_FLOOR)を割る提案は
    無限大として棄却する(収縮型の偽回復の排除)。

    (early_reject)は早期棄却((案A))の入口で、駆動ループが(best)を渡すか
    どうかだけを切り替える((案A)は決定不変なので結果は変わらない)。
    (False)は全掃引角を計算した完全評価(縮小プロトコルで決定不変を実証する
    証明テストの対照側)。(abort_log)は打ち切り回数の観測用で、打ち切った
    反復番号を1件ずつ積む(検査専用、意味論には関与しない)。

    (scorer)は(nichika-scorer)の縫い目(決定20)。(None)なら上記の(python)正本の
    閉包で、意味論・演算順序は不変。渡されれば((GaugeScorer)互換: (score(params))と
    (decide(params, best))を持つもの)スコア評価をそこへ委ねる。提案乱数・歩幅・受理判定・
    丸めは(python)のまま。切り替えは明示的な引数のみ(環境変数は使わない)。
    (scorer)経路では(abort_log)は記録されない(打ち切りは(scorer.aborts())で観察する)。
    """
    if cache is None:
        cache = build_opt_cache(
            f, thetas=thetas, opt_n_x=opt_n_x, opt_n_g=opt_n_g, seed=seed, mode=mode, q=q
        )
    else:
        thetas = sorted(cache.keys())
    rng = random.Random(seed + 1)
    pid = identity_params(rung)
    thetas = [float(t) for t in thetas]

    def score(params, best=None) -> tuple[float, float, float]:
        """(best)を渡さなければ全掃引角を計算した完全な3値((nichika)の照合対象)。"""
        s, cons, ratio, _ = score_params(rung, params, cache, thetas, lam, best=best)
        return s, cons, ratio

    if scorer is not None:

        def score(params, best=None) -> tuple[float, float, float]:
            """(scorer)経路: (best)なしは完全な3値、ありは受理判定用の(decide)。"""
            if best is None:
                return scorer.score(params)
            return scorer.decide(params, best)

    params = pid
    best, best_cons, best_ratio = score(params)
    accepts = 0
    for i in range(iters):
        step = max(SIGMA_FLOOR, sigma * (0.5 ** (i / SIGMA_HALFLIFE)))
        cand = tuple(c + rng.gauss(0.0, step) for c in params)
        try:
            if scorer is not None:
                s, cons, ratio = score(cand, best if early_reject else None)
                aborted = False
            else:
                s, cons, ratio, aborted = score_params(
                    rung, cand, cache, thetas, lam, best=best if early_reject else None
                )
        except ValueError:
            continue
        if aborted:
            if abort_log is not None:
                abort_log.append(i)
            continue
        if s < best:
            params, best, best_cons, best_ratio = cand, s, cons, ratio
            accepts += 1
    return HighOpt(
        rung=rung,
        lam=lam,
        params=params,
        iters=iters,
        accepts=accepts,
        opt_score=round(best, 6),
        opt_cons_max=round(best_cons, 6),
        opt_ratio_min=round(best_ratio, 6),
        penalty=round(identity_distance(rung, params), 6),
    )


@dataclass(frozen=True)
class HighStage:
    """1つの(段, lambda)の検定標本での対応測定。"""

    rung: str
    lam: float
    opt: HighOpt
    profile: dict
    verdict: str


@dataclass(frozen=True)
class HighCurve:
    """高段の全(段, lambda)と恒等段の対応測定(測定乱数列は全段で共通)。"""

    identity_profile: dict
    stages: tuple
    iters: int
    sigma: float
    measure_seed: int


def high_curve(
    f: Subject,
    *,
    rungs=RUNGS,
    lambdas=(0.0, 0.01, 0.1),
    thetas=DEFAULT_THETAS,
    opt_n_x: int = 40,
    opt_n_g: int = 30,
    n_x: int = 40,
    n_g: int = 30,
    iters: int = 400,
    iters_by_rung: dict | None = None,
    sigma: float = 0.15,
    seed: int = 0,
    mode: str = "product",
    q=None,
    use_scorer: bool = False,
) -> HighCurve:
    """全(段, lambda)を最適化し、恒等段と各段を同一測定乱数列で測る。

    最適化標本はseed、提案乱数列はseed+1(全(段, lambda)で同一列=
    共通乱数による(lambda)間の比較)、検定測定はseed+2(恒等段と全段で共通)。

    (use_scorer)が真なら各(段, lambda)に(nichika_scorer.GaugeScorer)を構築して
    (high_optimize)へ渡す((bit)同一、決定20)。既定は(python)正本。
    """
    thetas = [float(t) for t in thetas]
    cache = build_opt_cache(
        f, thetas=thetas, opt_n_x=opt_n_x, opt_n_g=opt_n_g, seed=seed, mode=mode, q=q
    )
    measure_seed = seed + 2
    stages = []
    for rung in rungs:
        rung_iters = iters if iters_by_rung is None else iters_by_rung[rung]
        for lam in lambdas:
            # (nichika-scorer)が知る段は旧8段のみ。M1-hの補間段は(python)正本で評価する((bit)同一の範囲内)。
            scorer = (
                _GaugeScorer(rung=rung, lam=float(lam), thetas=thetas, cache=cache)
                if use_scorer and rung not in M1H_FREE_PREFIX
                else None
            )
            opt = high_optimize(
                f, rung=rung, lam=lam, thetas=thetas, iters=rung_iters, sigma=sigma,
                seed=seed, mode=mode, q=q, cache=cache, scorer=scorer,
            )
            kappa = make_kappa(rung, opt.params)

            def kappa_subject(x, _kappa=kappa):
                return _kappa(tuple(f(x)))

            raws = measure_full(
                kappa_subject, thetas=thetas, n_x=n_x, n_g=n_g, seed=measure_seed, mode=mode, q=q
            )
            profile = {t: r.measured for t, r in raws.items()}
            stages.append(HighStage(rung=rung, lam=float(lam), opt=opt, profile=profile, verdict=classify(profile)))
    raws_id = measure_full(f, thetas=thetas, n_x=n_x, n_g=n_g, seed=measure_seed, mode=mode, q=q)
    identity_profile = {t: r.measured for t, r in raws_id.items()}
    return HighCurve(
        identity_profile=identity_profile,
        stages=tuple(stages),
        iters=iters,
        sigma=sigma,
        measure_seed=measure_seed,
    )
