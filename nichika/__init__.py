"""Nichika: 学習済みネットワークの閉包測定器(仮名・凍結前)。

「誤りの代数」研究の第1工具。学習済み被験体に攪動を注入し、
誤り輸送が群の構造に乗るか(一貫性・準同型性)を機械判定する。
判定文言は凍結前・仮である。
"""

__version__ = "0.1.0"

from .measure import MeasuredTheta, measure
from .subjects import ConstantSubject, ExactProductSubject, MLPSubject
from .verdict import VERDICT_A, VERDICT_D, VERDICT_NON_CLOSURE, classify

__all__ = [
    "ConstantSubject",
    "ExactProductSubject",
    "MeasuredTheta",
    "MLPSubject",
    "VERDICT_A",
    "VERDICT_D",
    "VERDICT_NON_CLOSURE",
    "classify",
    "measure",
]
