# Nichika

学習済みニューラルネットワークの閉包測定器。入力に微小な回転の攪動を注入し、その効果(誤り輸送)が群の構造に乗るかを測ります。

## 測るもの

被験体は長さ8の入力(四元数の組)を長さ4の単位四元数へ写す呼び出し可能体です。標準タスクは2つあります。

- 合成回帰(第1): 入力(q1, q2)、正解はq1・q2
- 作用回帰(第2): 入力(q, v)、正解はq・v・q^-1(共役作用)

測定器は入力側の攪動γに対する輸送量

```
delta^gamma(x) = f(gamma・x) ⊗ f(x)^-1
```

を測り、次の4量で判定します。

| 量 | 意味 |
| --- | --- |
| 非自明性 | 中心輸送の半径(較正比。単位元への潰れ検出) |
| 一貫性 | 輸送のx非依存性(群内相対分散の中央値) |
| 準同型性 | T(gh)とT(g)・T(h)の相対距離 |
| クロス帰無 | 別の攪動の中心との距離の比(報告専用) |

判定は4分類(A: 閉包、B: 容量内で回復する非閉包、C: 構造的な非閉包、D: 収縮型)です。classifyはA/C/Dを返し、B/Cの分離は容量曲線(固定線形ゲージの山登り)が担います。閾値は3対照の経験較正で凍結済みで、判定の受理条件は全掃引区間での成立です。凍結の内容はFREEZE.mdを参照してください。

測定は4量(点測定)に加えて、分布測定(合成攪動の輸送分布と個別輸送の群合成分布のエネルギー距離)と一貫性・準同型性の階層ブートストラップ区間を並列報告します。

## インストール

Python 3.10以上。依存はありません。

```console
$ pip install git+https://github.com/sh-sunfaded/nichika
```

## 使い方

4被験体(陽性・陰性・消極対照と学習済みMLP)の実演:

```console
$ nichika demo            # 表形式(両タスク)
$ nichika demo --json     # 機械読み取り向けJSON
```

M1-c本測定(1条件=タスクx学習ステップ数ごとにJSONを出力):

```console
$ nichika m1c --task product --steps 1200
$ nichika m1c --task action --steps 6000
```

M1-dドリフト曲線(1本の連続学習のチェックポイントを一括測定):

```console
$ nichika m1d --task product
```

M1-e容量曲線(B/C分離。恒等段と固定線形ゲージ段を対応測定):

```console
$ nichika m1e --task product
```

M1-f高段容量曲線(容量階梯5点16/20/24/48/96。実アフィン段と単隠れ四元数層を恒等減衰付き焼きなましで最適化):

```console
$ nichika m1f --task product
```

ライブラリとして使う:

```python
from nichika import MLPSubject, classify, measure

subject = MLPSubject([8, 24, 24, 4], seed=42)
subject.train(steps=1200, batch=16, lr=0.05, seed=43)

profile = measure(subject, thetas=(0.05, 0.1, 0.2, 0.4), seed=44)
print(classify(profile))
```

第2タスク(作用回帰)を測るには、回転qを固定して測定モードを切り替えます:

```python
from nichika import MLPSubject, measure, rotation_q
from nichika import TASK2_ANGLES_RAD, TASK2_AXIS

q = rotation_q(TASK2_ANGLES_RAD[1], TASK2_AXIS)
subject = MLPSubject([8, 24, 24, 4], seed=42)
subject.train(steps=1200, batch=16, lr=0.05, seed=43, task="action")

profile = measure(subject, seed=44, mode="action", q=q)
```

自作のネットワークを測るには、長さ8の入力を受け取り長さ4の単位四元数を返す呼び出し可能体を`measure()`に渡すだけです。

## 開発

```console
$ python -m unittest discover -s tests -v
```

## ライセンス

Apache License 2.0
