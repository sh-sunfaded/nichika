"""Nichika: 学習済みネットワークの閉包測定器。

被験体に攪動を注入し、誤り輸送が群の構造に乗るかを機械判定する。
判定文言は2026-12-03に凍結した(FREEZE.md)。
"""

__version__ = "0.5.0"

from .capacity import capacity_curve, capacity_probe
from .m1c import run_m1c
from .m1d import SCHEDULE, run_m1d
from .m1e import run_m1e
from .measure import TASK2_ANGLES_RAD, TASK2_AXIS, MeasuredTheta, RawTheta, measure, measure_full, measure_layers
from .quat import rotation_q
from .stats import B_DEFAULT, bootstrap_ci, dist_med, energy_distance
from .subjects import ConstantSubject, ExactActionSubject, ExactProductSubject, MLPSubject
from .verdict import VERDICT_A, VERDICT_D, VERDICT_NON_CLOSURE, classify

__all__ = [
    "ConstantSubject",
    "ExactActionSubject",
    "ExactProductSubject",
    "MeasuredTheta",
    "RawTheta",
    "SCHEDULE",
    "capacity_curve",
    "capacity_probe",
    "run_m1d",
    "B_DEFAULT",
    "bootstrap_ci",
    "dist_med",
    "energy_distance",
    "measure_full",
    "run_m1c",
    "run_m1e",
    "MLPSubject",
    "TASK2_ANGLES_RAD",
    "TASK2_AXIS",
    "VERDICT_A",
    "VERDICT_D",
    "VERDICT_NON_CLOSURE",
    "classify",
    "measure",
    "measure_layers",
    "rotation_q",
]
