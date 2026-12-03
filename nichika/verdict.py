"""判定(仮)。文言は凍結前・仮であり、封印(設計書1.9)の対象。

非自明性の軸は較正相対値で判定する。輸送半径の絶対値はthetaの
掃引スケールに載るため(陽性対照でもtheta=0.05では0.025しかない)、
絶対閾値はthetaに依存して誤作動する。較正点
calib(theta) = 2sin(theta/4)(陽性対照の理論半径、設計書1.3)で
割った比率で判定する。比率は被験体ごとにthetaによらず概ね一定
(実測: 陽性対照1.0、乱数NN約0.15〜0.6、消極対照0.0)であり、
効果量のθ不変な指標として働く。
"""
import math
import statistics
from typing import Mapping

from .measure import MeasuredTheta

VERDICT_A = "A"
VERDICT_NON_CLOSURE = "NON_CLOSURE"
VERDICT_D = "D"

# 凍結前の仮閾値。本測定(M1-c)では帰無分布の経験較正で凍結し直す。
NONTRIVIAL_RATIO_FLOOR = 0.05
CONSISTENCY_CEILING = 0.15
HOM_CEILING = 0.15


def calib(theta: float) -> float:
    """陽性対照の理論輸送半径(較正点、設計書1.3)。"""
    return 2.0 * math.sin(theta / 4.0)


def classify(profile: Mapping[float, MeasuredTheta]) -> str:
    """測定結果から4分類判定(仮)を返す。B/Cの分離は容量曲線(設計書1.8)で行う。"""
    ms = list(profile.values())
    if not ms:
        raise ValueError("空のプロファイルは判定できない")
    ratios = [m.nontriv_med / (calib(m.theta) + 1e-12) for m in ms]
    nt = statistics.median(ratios)
    cons = statistics.median(m.consistency_med for m in ms)
    hom = statistics.median(m.hom_med for m in ms)
    if nt < NONTRIVIAL_RATIO_FLOOR:
        return VERDICT_D
    if cons < CONSISTENCY_CEILING and hom < HOM_CEILING:
        return VERDICT_A
    return VERDICT_NON_CLOSURE
