"""分布測定と階層ブートストラップ(設計書1.5・1.7、凍結ブロック2の対象)。

分布測定(エネルギー距離): 合成攪動の輸送分布L(delta^{gamma・eta})と、
個別攪動の輸送の群合成L(delta^{gamma} ⊗ delta^{eta})の距離を測る。
距離はエネルギー距離(4次元四元数空間、qdist)で、同一xの要素ごと
掛けで対にする(設計書1.5の定式化のサンプリング実装)。
点測定(4量)と分布測定は別の測定量として並列報告する。

階層ブートストラップ(設計書1.7): 入力サンプルと攪動単位の2段。
反復ごとにxの添え字を1度再抽選し(全攪動で共有)、一貫性は攪動
(gamma)の添え字を、準同型性は攪動対(ペア)の添え字を再抽選する。
B=2000・パーセンタイル法・信頼水準95パーセント(別凍結ブロック)。
"""
import random
import statistics

from .measure import EPS, RawTheta
from .quat import E, qdist, qmean, qmul

B_DEFAULT = 2000
CI_LEVEL = 0.95


def energy_distance(sample_a, sample_b) -> float:
    """2標本のエネルギー距離。E = 2E||a-b|| - E||a-a'|| - E||b-b'||。"""
    n, m = len(sample_a), len(sample_b)
    if n == 0 or m == 0:
        raise ValueError("空標本ではエネルギー距離は定義されない")
    ab = sum(qdist(a, b) for a in sample_a for b in sample_b)
    aa = sum(qdist(a, a2) for a in sample_a for a2 in sample_a)
    bb = sum(qdist(b, b2) for b in sample_b for b2 in sample_b)
    return 2.0 * ab / (n * m) - aa / (n * n) - bb / (m * m)


def dist_med(raw: RawTheta) -> float:
    """分布測定: ペアごとのエネルギー距離の中央値(1つの掃引角)。"""
    if not raw.pairs:
        raise ValueError("攪動対がなくては分布測定は定義されない")
    eds = []
    for p, (i, j) in enumerate(raw.pairs):
        b_side = [qmul(dg, dh) for dg, dh in zip(raw.deltas[i], raw.deltas[j])]
        eds.append(energy_distance(raw.gh_deltas[p], b_side))
    return round(statistics.median(eds), 6)


def _percentile(sorted_vals, q: float) -> float:
    """順序統計量のパーセンタイル(端は挟む)。"""
    idx = int(q * len(sorted_vals))
    idx = max(0, min(len(sorted_vals) - 1, idx))
    return sorted_vals[idx]


def bootstrap_ci(raw: RawTheta, *, B: int = B_DEFAULT, seed: int = 0) -> dict[str, list[float]]:
    """2段ブートストラップで一貫性・準同型性の中央値の区間推定(パーセンタイル法)。

    戻り値は {"consistency": [下限, 上限], "hom": [下限, 上限]}。
    """
    n_x = len(raw.xs)
    n_g = len(raw.gammas)
    n_pairs = len(raw.pairs)
    if n_x == 0 or n_g == 0 or n_pairs == 0:
        raise ValueError("空の生データではブートストラップは定義されない")
    rng = random.Random(seed)
    cons_samples = []
    hom_samples = []
    for _ in range(B):
        xi = [rng.randrange(n_x) for _ in range(n_x)]
        cons_vals = []
        for i in (rng.randrange(n_g) for _ in range(n_g)):
            ds = [raw.deltas[i][j] for j in xi]
            t = qmean(ds)
            disp = statistics.median(qdist(d, t) for d in ds)
            cons_vals.append(disp / (qdist(t, E) + EPS))
        cons_samples.append(statistics.median(cons_vals))
        hom_vals = []
        for p in (rng.randrange(n_pairs) for _ in range(n_pairs)):
            i, j = raw.pairs[p]
            tg = qmean([raw.deltas[i][j2] for j2 in xi])
            th_ = qmean([raw.deltas[j][j2] for j2 in xi])
            tgh = qmean([raw.gh_deltas[p][j2] for j2 in xi])
            hom_vals.append(qdist(tgh, qmul(tg, th_)) / (qdist(tg, E) + qdist(th_, E) + EPS))
        hom_samples.append(statistics.median(hom_vals))
    alpha = 1.0 - CI_LEVEL
    cons_sorted = sorted(cons_samples)
    hom_sorted = sorted(hom_samples)
    return {
        "consistency": [
            round(_percentile(cons_sorted, alpha / 2.0), 6),
            round(_percentile(cons_sorted, 1.0 - alpha / 2.0), 6),
        ],
        "hom": [
            round(_percentile(hom_sorted, alpha / 2.0), 6),
            round(_percentile(hom_sorted, 1.0 - alpha / 2.0), 6),
        ],
    }
