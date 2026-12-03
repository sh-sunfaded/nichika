# Nichika

学習済みニューラルネットワークの閉包測定器。入力に微小な回転の攪動を注入し、その効果(誤り輸送)が群の構造に乗るかを測ります。

## 測るもの

被験体は長さ8の入力(四元数の組)を長さ4の単位四元数へ写す呼び出し可能体です。標準タスクは四元数の合成回帰(入力(q1, q2)、正解はq1・q2)。測定器は入力側の攪動γに対する輸送量

```
delta^gamma(x) = f(gamma・x) ⊗ f(x)^-1
```

を測り、次の4量で判定します。

| 量 | 意味 |
| --- | --- |
| 非自明性 | 中心輸送の半径(単位元への潰れ検出) |
| 一貫性 | 輸送のx非依存性(群内相対分散の中央値) |
| 準同型性 | T(gh)とT(g)・T(h)の相対距離 |
| クロス帰無 | 別の攪動の中心との距離の比(情報があるか) |

判定は4分類(A: 閉包、B: 容量内で回復する非閉包、C: 構造的な非閉包、D: 収縮型)です。閾値は凍結前・仮なので、判定結果は参考値として扱ってください。

## インストール

Python 3.10以上。依存はありません。

```console
$ pip install git+https://github.com/sh-sunfaded/nichika
```

## 使い方

4被験体(陽性・陰性・消極対照と学習済みMLP)の実演:

```console
$ nichika demo            # 表形式
$ nichika demo --json     # 機械読み取り向けJSON
```

ライブラリとして使う:

```python
from nichika import MLPSubject, classify, measure

subject = MLPSubject([8, 24, 24, 4], seed=42)
subject.train(steps=1200, batch=16, lr=0.05, seed=43)

profile = measure(subject, thetas=(0.05, 0.1, 0.2, 0.4), seed=44)
print(classify(profile))
```

自作のネットワークを測るには、長さ8の入力を受け取り長さ4の単位四元数を返す呼び出し可能体を`measure()`に渡すだけです。

## 開発

```console
$ python -m unittest discover -s tests -v
```

## ライセンス

Apache License 2.0
