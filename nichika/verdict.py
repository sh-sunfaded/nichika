"""判定(凍結版・2026-12-03採決)。文言と閾値は凍結記録FREEZE.mdの対象。

非自明性の軸は較正相対値で判定する。輸送半径の絶対値は掃引角(theta)の
スケールに載るため(陽性対照でも(theta)=0.05では0.025しかない)、
絶対閾値は(theta)に依存して誤作動する。較正点
calib(theta) = 2sin(theta/4)(陽性対照の理論半径、設計書1.3)で
割った比率で判定する。比率は被験体ごとに(theta)によらず概ね一定
(実測: 陽性対照1.0、乱数NN約0.15〜0.6、消極対照0.0)であり、
効果量のθ不変な指標として働く。

閾値は3対照の経験較正(20乱数種×4掃引=80点/対照、2026-12-03)で凍結した。
一貫性の分離帯は陽性の最大0.0000に対し陰性の最小0.9425、準同型性の
分離帯は陽性ほぼ0に対し陰性の最大0.1514。
"""
import math
import statistics
from typing import Mapping

from .measure import MeasuredTheta

VERDICT_A = "A"
VERDICT_NON_CLOSURE = "NON_CLOSURE"
VERDICT_D = "D"

# 凍結定数(2026-12-03採決・FREEZE.md参照)。
NONTRIVIAL_RATIO_FLOOR = 0.05
CONSISTENCY_CEILING = 0.15
HOM_CEILING = 0.10


def calib(theta: float) -> float:
    """陽性対照の理論輸送半径(較正点、設計書1.3)。"""
    return 2.0 * math.sin(theta / 4.0)


def classify(profile: Mapping[float, MeasuredTheta]) -> str:
    """測定結果から4分類判定(凍結版)を返す。B/Cの分離は容量曲線(設計書1.8)で行う。

    H1(A)の受理条件は「全区間で成立」(設計書1.7): すべての掃引区間で
    一貫性・準同型性が閾値内にあることを要する。中央値のみでは受理しない。
    """
    ms = list(profile.values())
    if not ms:
        raise ValueError("空のプロファイルは判定できない")
    ratios = [m.nontriv_med / (calib(m.theta) + 1e-12) for m in ms]
    nt = statistics.median(ratios)
    if nt < NONTRIVIAL_RATIO_FLOOR:
        return VERDICT_D
    if all(m.consistency_med < CONSISTENCY_CEILING and m.hom_med < HOM_CEILING for m in ms):
        return VERDICT_A
    return VERDICT_NON_CLOSURE
