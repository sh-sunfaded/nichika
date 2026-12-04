"""標準被験体。被験体は長さ8の入力を長さ4の単位四元数へ写す呼び出し可能体。

対照3種(陽性・消極・乱数)と学習済みMLP。標準タスクは2つ(凍結記録FREEZE.md参照):
第1タスク=四元数の合成回帰(入力(q1, q2)、正解はq1・q2)、
第2タスク=回転の作用回帰(入力(q, v)、正解はq・v・q^-1・案alpha)。
"""
import copy
import math
import random
from typing import Callable, Sequence

from .quat import E, normalize, qinv, qmul, rand_pure_unit, rand_unit_q

Subject = Callable[[Sequence[float]], Sequence[float]]

EPS = 1e-12


class ExactProductSubject:
    """陽性対照: 厳密なハミルトン積(学習なし)。輸送は攪動そのもの。"""

    def __call__(self, x: Sequence[float]) -> tuple[float, float, float, float]:
        return qmul(tuple(x[:4]), tuple(x[4:]))


class ExactActionSubject:
    """第2タスクの陽性対照: 厳密な共役作用(学習なし)。

    入力x=(q, v)に対してq・v・q^-1を返す。測定側でqを固定すると、
    ベクトル引数への左掛け注入の輸送は共役q・gamma・q^-1となり、
    (共役は距離を保存するため較正比は第1タスクと同じ理論値に一致)。
    """

    def __call__(self, x: Sequence[float]) -> tuple[float, float, float, float]:
        q, v = tuple(x[:4]), tuple(x[4:])
        return qmul(qmul(q, v), qinv(q))


class ConstantSubject:
    """消極対照: 定数出力。全ての輸送が単位元に潰れる。"""

    def __init__(self, value: Sequence[float] = (0.3, 0.4, -0.5, 0.2)):
        self.value = normalize(value)

    def __call__(self, x: Sequence[float]) -> tuple[float, float, float, float]:
        return self.value


def _tanh(v: float) -> float:
    return math.tanh(v)


class _MLP:
    """隠れ層tanh・出力線形の純Python実装。乱数は注入された乱数生成器(rng)のみを使う。"""

    def __init__(self, sizes: Sequence[int], rng: random.Random):
        self.sizes = list(sizes)
        self.W = []
        self.b = []
        for i in range(len(sizes) - 1):
            n_in, n_out = sizes[i], sizes[i + 1]
            scale = 1.0 / math.sqrt(n_in)
            self.W.append([[rng.gauss(0.0, 1.0) * scale for _ in range(n_in)] for _ in range(n_out)])
            self.b.append([0.0] * n_out)

    def forward(self, x: Sequence[float]) -> list[list[float]]:
        acts = [list(x)]
        a = list(x)
        n_layers = len(self.W)
        for li in range(n_layers):
            w, bb = self.W[li], self.b[li]
            z = []
            for o in range(len(bb)):
                s = bb[o]
                row = w[o]
                for i, av in enumerate(a):
                    s += row[i] * av
                z.append(s)
            a = [_tanh(v) for v in z] if li < n_layers - 1 else z
            acts.append(a)
        return acts

    def __call__(self, x: Sequence[float]) -> list[float]:
        return self.forward(x)[-1]


class MLPSubject:
    """実数値MLP被験体。train()で合成回帰を学習し、呼び出し時は出力を正規化。

    seedを固定しない限り乱数は既定の乱数器を使う(既定では呼び出しごとに非決定)。
    """

    def __init__(self, sizes: Sequence[int], seed: int | None = None):
        rng = random.Random(seed)
        self._net = _MLP(sizes, rng)
        self._eval_rng = random.Random(seed)

    def raw(self, x: Sequence[float]) -> list[float]:
        return self._net(x)

    def __call__(self, x: Sequence[float]) -> tuple[float, float, float, float]:
        out = self._net(x)
        n = math.sqrt(sum(c * c for c in out))
        if n < EPS:
            return E
        return (out[0] / n, out[1] / n, out[2] / n, out[3] / n)

    def _draw_task(self, task: str, rng: random.Random):
        """標準タスクの入力と正解を1組描く。"""
        if task == "product":
            q1, q2 = rand_unit_q(rng), rand_unit_q(rng)
            return list(q1) + list(q2), qmul(q1, q2)
        if task == "action":
            q, v = rand_unit_q(rng), rand_pure_unit(rng)
            return list(q) + list(v), qmul(qmul(q, v), qinv(q))
        raise ValueError(f"未知のタスク: {task}")

    def _train_block(self, rng: random.Random, steps: int, batch: int, lr: float, task: str):
        """注入した乱数生成器(rng)でsteps回のミニバッチ更新を行う。連続実行では生成器を共有する。"""
        net = self._net
        for _ in range(steps):
            gw = [[[0.0] * len(r) for r in w] for w in net.W]
            gb = [[0.0] * len(b) for b in net.b]
            for _ in range(batch):
                x, target = self._draw_task(task, rng)
                acts = net.forward(x)
                delta = [(a - t) for a, t in zip(acts[-1], target)]
                for li in range(len(net.W) - 1, -1, -1):
                    a_prev = acts[li]
                    for o in range(len(delta)):
                        gb[li][o] += delta[o] / batch
                        row_g = gw[li][o]
                        for i in range(len(a_prev)):
                            row_g[i] += delta[o] * a_prev[i] / batch
                    if li > 0:
                        w = net.W[li]
                        nd = [0.0] * len(acts[li - 1])
                        for i in range(len(nd)):
                            nd[i] = sum(w[o][i] * delta[o] for o in range(len(delta)))
                        nd = [s * (1.0 - a * a) for s, a in zip(nd, acts[li])]
                        delta = nd
            for li in range(len(net.W)):
                for o in range(len(net.b[li])):
                    net.b[li][o] -= lr * gb[li][o]
                    row_w = net.W[li][o]
                    row_g = gw[li][o]
                    for i in range(len(row_w)):
                        row_w[i] -= lr * row_g[i]

    def train(self, steps: int = 400, batch: int = 16, lr: float = 0.05, seed: int | None = None, task: str = "product"):
        """標準タスクを教師にtanh MLPを学習する(確率的勾配降下、ミニバッチ)。"""
        self._train_block(random.Random(seed), steps, batch, lr, task)

    def train_with_checkpoints(self, schedule, *, batch: int = 16, lr: float = 0.05, seed: int | None = None, task: str = "product", on_checkpoint=None):
        """1本の連続学習で指定到達点列(schedule)の各ステップ数に到達するたびに
        on_checkpoint(step, 複製)を呼ぶ。

        scheduleは厳密に増加する正の整数列。学習は1本の乱数列で通しで行うので、
        末項までの一括学習と同じ重みに到達する。
        """
        rng = random.Random(seed)
        last = 0
        for target in schedule:
            if not isinstance(target, int) or target <= last:
                raise ValueError("scheduleは厳密に増加する正の整数列であること")
            self._train_block(rng, target - last, batch, lr, task)
            last = target
            if on_checkpoint is not None:
                on_checkpoint(target, self.checkpoint())

    def checkpoint(self):
        """重みを複製した同じ型の被験体を返す(測定に渡しても元の学習は続けられる)。"""
        clone = MLPSubject.__new__(MLPSubject)
        net = _MLP.__new__(_MLP)
        net.sizes = list(self._net.sizes)
        net.W = copy.deepcopy(self._net.W)
        net.b = copy.deepcopy(self._net.b)
        clone._net = net
        clone._eval_rng = None
        return clone

    def mean_squared_error(self, seed: int | None = None, n: int = 200, task: str = "product") -> float:
        """生の出力と正解の平均二乗誤差(正規化前)。"""
        rng = random.Random(seed)
        total = 0.0
        for _ in range(n):
            x, target = self._draw_task(task, rng)
            out = self._net(x)
            total += sum((a - b) ** 2 for a, b in zip(out, target)) / 4.0
        return total / n
