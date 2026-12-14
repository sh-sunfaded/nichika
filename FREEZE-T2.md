# (T2) 凍結記録(第4段階の追加実測) 2026-12-14

本書は (THEORY-TRUST.md) 第8.4節で事前登録した予測 (P3)(P4) を判定する実測の凍結記録である。下のブロックは実測の前にコミットして(push)し、そのあとで実測する。(FREEZE.md) のブロック1〜10、第8.2節と第8.4節の登録ブロックは変更しない。

## 凍結した事項

1. 登録: 第8.4節の封印コミットは (016635d)。登録ブロック本文の (SHA-256) は (4e2bd088…)、封印時点の (THEORY-TRUST.md) 全体の (SHA-256) は (e8002c9b…) である(全桁は下のブロック)。
2. 選定表: 5点((U1)〜(U5))。選定規則は (TASK-T2.md) 第4節で、被験体ごとに (D) が最大の1組を取る。(both3x_kNN) の4点は判断ゲート(a)での本人の選択(推奨案での拡大、2026-12-14)による新規被験体である。
3. 提案乱数種の基点: 選定表の順に53000、54000、55000、56000、57000。対照は陽性58000、陰性59000。対応ブートストラップの乱数種は59500。既存の帯(12000〜23110、(T1) の50000〜52500)と重ならない。
4. 恒等段の照合: 学習し直した被験体の恒等段と (κ) 段の一貫性(検定標本の掃引角最大、小数6桁)が選定表と一致しない点があれば、判定を出さない。
5. 対照: (M2) と同じ陽性・陰性の対照を同じ受理器で測り、完全分離しなければ判定を出さない。
6. 予測が不支持だった場合の扱いは (TASK-T2.md) に定めがないので、本書では決めない(本人の採決に戻す)。

## 凍結ブロック((T2))

```json
{
 "version": "t2-2026-12-14",
 "registration": {
  "document": "THEORY-TRUST.md",
  "section": "8.4",
  "commit": "016635d4a01dd6de17e9a8b3673fabc126adfbdd",
  "block_sha256": "4e2bd088e3cadf4ad7d4a2f74c7343143e646142b6bca35afa420f354b63ba8e",
  "file_sha256_at_seal": "e8002c9bef4db0a8fe802deec851a8a8d2d5837789fed600273ea49f8e478b3b"
 },
 "selection": [
  {
   "point": "U1",
   "subject": "both3x_k44",
   "source": "t2-results/search",
   "rung": "hidden24",
   "lam": 0.0,
   "M_plain": 0.125533,
   "M_kappa": 0.148842,
   "D": 3.3377,
   "phi_D": 0.9996,
   "sign_pred": -1,
   "seed_base": 53000
  },
  {
   "point": "U2",
   "subject": "both3x_k41",
   "source": "t2-results/search",
   "rung": "hidden384",
   "lam": 0.0,
   "M_plain": 0.127432,
   "M_kappa": 0.149819,
   "D": 3.2057,
   "phi_D": 0.9993,
   "sign_pred": -1,
   "seed_base": 54000
  },
  {
   "point": "U3",
   "subject": "width2x",
   "source": "m1g-results/m1g-report.json",
   "rung": "affine20",
   "lam": 0.1,
   "M_plain": 0.166747,
   "M_kappa": 0.14727,
   "D": 2.789,
   "phi_D": 0.9974,
   "sign_pred": 1,
   "seed_base": 55000
  },
  {
   "point": "U4",
   "subject": "both3x_k46",
   "source": "t2-results/search",
   "rung": "hidden192x2",
   "lam": 0.0,
   "M_plain": 0.131674,
   "M_kappa": 0.147334,
   "D": 2.2424,
   "phi_D": 0.9875,
   "sign_pred": -1,
   "seed_base": 56000
  },
  {
   "point": "U5",
   "subject": "both3x_k45",
   "source": "t2-results/search",
   "rung": "linear14",
   "lam": 0.01,
   "M_plain": 0.126938,
   "M_kappa": 0.141461,
   "D": 2.0796,
   "phi_D": 0.9812,
   "sign_pred": -1,
   "seed_base": 57000
  }
 ],
 "selection_rule": "選定規則を満たす組((D)>=2 かつ両腕の位置曲線の値が0.05〜0.95)のある被験体を全て選び、被験体ごとに1組とする(同じ被験体の(kappa)なしの腕は1本なので、(P4)の点が重複しないように)。被験体の中では(D)が最大の組を採る(同値なら(lambda)の小さい組)。全被験体を採るので(|Delta M|)の散らばりは候補の全幅になる。",
 "seed_numbering": "選定点の提案乱数種は 53000+1000*i(i は選定表の順 0〜4)に提案番号 0〜499 を足す。対照は陽性 58000、陰性 59000 に提案番号を足す。対応ブートストラップの乱数種は 59500。",
 "control_seed_base": {
  "control_pos": 58000,
  "control_neg": 59000
 },
 "boot_seed": 59500,
 "protocol": {
  "r": 500,
  "n_x": 6,
  "n_g": 4,
  "thetas": [
   0.05,
   0.1,
   0.2,
   0.4
  ],
  "boot_b": 2000,
  "acceptor": "nichika.verdict.classify (block 1)",
  "bench": "blocks 8 and 9"
 },
 "p4_intervals": {
  "both3x_k44": [
   372,
   489
  ],
  "both3x_k41": [
   358,
   486
  ],
  "width2x": [
   21,
   171
  ],
  "both3x_k46": [
   320,
   471
  ],
  "both3x_k45": [
   362,
   485
  ]
 },
 "p3_expected": 4.965,
 "identity_rule": "学習し直した恒等段と(kappa)段の一貫性(検定標本の掃引角最大、小数6桁)が選定表と一致しない点があれば判定を出さない",
 "controls_rule": "対照(陽性 500/500 受理、陰性 0/500 受理)が完全分離しなければ判定を出さない(TASK-T2.md 第7節(d))",
 "analysis_files": {
  "nichika/t2.py": "7f6f01a43d68eec9e8512fb943d48c17996519920804826239132ef29d89c37f",
  "scripts/drive_t2.py": "f07d449c761d33fae8475a3bc42712b1a3e25930b3a0b034054afff154f92272",
  "tests/test_t2.py": "727fb5c2f1e0cd46667c31912e40cb6a7565db2c7a3abdfdb85eef06268e4158"
 }
}
```

## 封印の確かめ方

```
python3 -m unittest tests.test_t2 -v
```

(tests/test_t2.py) は、上のブロックの (analysis_files) のハッシュ、(nichika/t2.py) の定数、第8.4節の登録ブロックの (SHA-256)、第8.2節の登録ブロックが変わっていないことを確かめる。
