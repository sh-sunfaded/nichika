"""四元数の基本演算(純標準ライブラリ、シーケンス長4を扱う)。

座標は(w, x, y, z)。入力は長さ4のシーケンスであればタプルでもリストでもよい。
"""
import math
import random
from typing import Iterable, Sequence

Quat = Sequence[float]

E = (1.0, 0.0, 0.0, 0.0)


def qmul(a: Quat, b: Quat) -> tuple[float, float, float, float]:
    aw, ax, ay, az = a
    bw, bx, by, bz = b
    return (
        aw * bw - ax * bx - ay * by - az * bz,
        aw * bx + ax * bw + ay * bz - az * by,
        aw * by - ax * bz + ay * bw + az * bx,
        aw * bz + ax * by - ay * bx + az * bw,
    )


def qconj(q: Quat) -> tuple[float, float, float, float]:
    return (q[0], -q[1], -q[2], -q[3])


def qnorm(q: Quat) -> float:
    return math.sqrt(sum(c * c for c in q))


def qinv(q: Quat) -> tuple[float, float, float, float]:
    n2 = sum(c * c for c in q)
    c = qconj(q)
    return (c[0] / n2, c[1] / n2, c[2] / n2, c[3] / n2)


def qdist(a: Quat, b: Quat) -> float:
    return qnorm(tuple(x - y for x, y in zip(a, b)))


def normalize(q: Quat) -> tuple[float, float, float, float]:
    n = qnorm(q)
    if n < 1e-300:
        raise ValueError("零四元数は正規化できない")
    return (q[0] / n, q[1] / n, q[2] / n, q[3] / n)


def qmean(qs: Iterable[Quat]) -> tuple[float, float, float, float]:
    """和を取って正規化する弦平均。全てが潰れている場合はValueError。"""
    s = [0.0, 0.0, 0.0, 0.0]
    count = 0
    for q in qs:
        for i in range(4):
            s[i] += q[i]
        count += 1
    if count == 0:
        raise ValueError("空集合の平均は定義されない")
    return normalize(s)


def rand_unit_q(rng: random.Random) -> tuple[float, float, float, float]:
    """一様乱数ではないが等方的な単位四元数(正規化ガウス)。"""
    q = [rng.gauss(0.0, 1.0) for _ in range(4)]
    return normalize(q)


def rand_pure_unit(rng: random.Random) -> tuple[float, float, float, float]:
    """等方的な純ベクトルの単位四元数(実部0・xyz正規化)。第2タスクのベクトル引数。"""
    x, y, z = rng.gauss(0.0, 1.0), rng.gauss(0.0, 1.0), rng.gauss(0.0, 1.0)
    n = math.sqrt(x * x + y * y + z * z)
    return (0.0, x / n, y / n, z / n)


def rotation_q(angle: float, axis: Sequence[float]) -> tuple[float, float, float, float]:
    """回転角(angle、ラジアン)・回転軸(axis)の単位四元数。"""
    n = math.sqrt(sum(c * c for c in axis))
    if n < 1e-300:
        raise ValueError("零ベクトルは回転軸にできない")
    h = angle / 2.0
    s = math.sin(h) / n
    return (math.cos(h), axis[0] * s, axis[1] * s, axis[2] * s)


def perturb(rng: random.Random, theta: float) -> tuple[float, float, float, float]:
    """回転角(theta)の攪動四元数(h=theta/2)。中心距離は2sin(theta/4)。"""
    axis = rand_unit_q(rng)[1:]
    n = math.sqrt(sum(c * c for c in axis))
    if n < 1e-12:
        return E
    h = theta / 2.0
    return (math.cos(h), axis[0] * math.sin(h) / n, axis[1] * math.sin(h) / n, axis[2] * math.sin(h) / n)
