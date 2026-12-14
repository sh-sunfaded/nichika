# (T3) 凍結記録(第4段階の追加実測、被覆の累積) 2026-12-14

本書は (THEORY-TRUST.md) 第8.6節で事前登録した予測 (P5)(P6) を判定する実測の凍結記録である。下のブロックは実測の前にコミットして(push)し、そのあとで実測する。(FREEZE.md) のブロック1〜10、(FREEZE-T1.md)・(FREEZE-T2.md)、第8.2節・第8.4節・第8.6節の登録ブロックは変更しない。

## 凍結した事項

1. 登録: 第8.6節の封印コミットは (24e94c8)。登録ブロック本文の (SHA-256) は (bbbc0dd8…)、封印時点の (THEORY-TRUST.md) 全体の (SHA-256) は (35ed7441…) である(全桁は下のブロック)。
2. 選定表: 13点((V1)〜(V13))。選定規則は (TASK-T3.md) 第4節で、被験体ごとに (D) が最大の1組を取る。全点が判断ゲート(a)での本人の選択(推奨案での新規学習、2026-12-14)による新規被験体である。
3. 提案乱数種の基点: 選定表の順に60000から1000ずつ72000まで。対照は陽性73000、陰性74000。対応ブートストラップの乱数種は74500。既存の帯(12000〜23770、(T1) の50000〜52500、(T2) の53000〜59500)と重ならない。
4. 恒等段の照合: 学習し直した被験体の恒等段と (κ) 段の一貫性(検定標本の掃引角最大、小数6桁)が選定表と一致しない点があれば、判定を出さない。
5. 対照: (M2) と同じ陽性・陰性の対照を同じ受理器で測り、完全分離しなければ判定を出さない。
6. 累積の被覆: (P6)(b) の累積は (T1) の3本と (T2) の5本(正本の報告から数え直して8本とも区間内)に本書の13本を足した21本で、棄却域は的中数17以下である。
7. 予測が不支持だった場合の扱いは (TASK-T3.md) に定めがないので、本書では決めない(本人の採決に戻す)。

## 凍結ブロック((T3))

```json
{
 "version": "t3-2026-12-14",
 "registration": {
  "document": "THEORY-TRUST.md",
  "section": "8.6",
  "commit": "24e94c8beb95b2683679f321fec801a041bfc899",
  "block_sha256": "bbbc0dd87eb7bb40c63eab063b102f6af13d468231bec58230e84103bf865cd2",
  "file_sha256_at_seal": "35ed744152ed2f4fe87e97807dce75e488fe6327a05dedaa95f8d8d2f10e6764"
 },
 "selection": [
  {
   "point": "V1",
   "subject": "both3x_k69",
   "source": "t3-results/search",
   "rung": "affine20",
   "lam": 0.0,
   "M_plain": 0.167423,
   "M_kappa": 0.131403,
   "D": 5.1579,
   "phi_D": 1.0,
   "sign_pred": 1,
   "seed_base": 60000
  },
  {
   "point": "V2",
   "subject": "both3x_k74",
   "source": "t3-results/search",
   "rung": "affine20",
   "lam": 0.1,
   "M_plain": 0.170848,
   "M_kappa": 0.140979,
   "D": 4.2771,
   "phi_D": 1.0,
   "sign_pred": 1,
   "seed_base": 61000
  },
  {
   "point": "V3",
   "subject": "both3x_k81",
   "source": "t3-results/search",
   "rung": "affine18",
   "lam": 0.01,
   "M_plain": 0.16485,
   "M_kappa": 0.14191,
   "D": 3.2849,
   "phi_D": 0.9995,
   "sign_pred": 1,
   "seed_base": 62000
  },
  {
   "point": "V4",
   "subject": "both3x_k83",
   "source": "t3-results/search",
   "rung": "affine20",
   "lam": 0.1,
   "M_plain": 0.155001,
   "M_kappa": 0.132786,
   "D": 3.1811,
   "phi_D": 0.9993,
   "sign_pred": 1,
   "seed_base": 63000
  },
  {
   "point": "V5",
   "subject": "both3x_k55",
   "source": "t3-results/search",
   "rung": "affine20",
   "lam": 0.1,
   "M_plain": 0.149626,
   "M_kappa": 0.127547,
   "D": 3.1616,
   "phi_D": 0.9992,
   "sign_pred": 1,
   "seed_base": 64000
  },
  {
   "point": "V6",
   "subject": "both3x_k68",
   "source": "t3-results/search",
   "rung": "hidden384",
   "lam": 0.0,
   "M_plain": 0.122392,
   "M_kappa": 0.141959,
   "D": 2.8019,
   "phi_D": 0.9975,
   "sign_pred": -1,
   "seed_base": 65000
  },
  {
   "point": "V7",
   "subject": "both3x_k66",
   "source": "t3-results/search",
   "rung": "hidden192x2",
   "lam": 0.0,
   "M_plain": 0.129453,
   "M_kappa": 0.148006,
   "D": 2.6567,
   "phi_D": 0.9961,
   "sign_pred": -1,
   "seed_base": 66000
  },
  {
   "point": "V8",
   "subject": "both3x_k52",
   "source": "t3-results/search",
   "rung": "affine20",
   "lam": 0.1,
   "M_plain": 0.144776,
   "M_kappa": 0.127392,
   "D": 2.4893,
   "phi_D": 0.9936,
   "sign_pred": 1,
   "seed_base": 67000
  },
  {
   "point": "V9",
   "subject": "both3x_k62",
   "source": "t3-results/search",
   "rung": "linear14",
   "lam": 0.01,
   "M_plain": 0.130021,
   "M_kappa": 0.145934,
   "D": 2.2787,
   "phi_D": 0.9887,
   "sign_pred": -1,
   "seed_base": 68000
  },
  {
   "point": "V10",
   "subject": "both3x_k57",
   "source": "t3-results/search",
   "rung": "affine20",
   "lam": 0.0,
   "M_plain": 0.15243,
   "M_kappa": 0.136919,
   "D": 2.2211,
   "phi_D": 0.9868,
   "sign_pred": 1,
   "seed_base": 69000
  },
  {
   "point": "V11",
   "subject": "both3x_k73",
   "source": "t3-results/search",
   "rung": "affine20",
   "lam": 0.1,
   "M_plain": 0.141307,
   "M_kappa": 0.125919,
   "D": 2.2035,
   "phi_D": 0.9862,
   "sign_pred": 1,
   "seed_base": 70000
  },
  {
   "point": "V12",
   "subject": "both3x_k75",
   "source": "t3-results/search",
   "rung": "hidden96x2",
   "lam": 0.0,
   "M_plain": 0.123896,
   "M_kappa": 0.13842,
   "D": 2.0798,
   "phi_D": 0.9812,
   "sign_pred": -1,
   "seed_base": 71000
  },
  {
   "point": "V13",
   "subject": "both3x_k67",
   "source": "t3-results/search",
   "rung": "affine20",
   "lam": 0.01,
   "M_plain": 0.146601,
   "M_kappa": 0.132353,
   "D": 2.0402,
   "phi_D": 0.9793,
   "sign_pred": 1,
   "seed_base": 72000
  }
 ],
 "selection_rule": "選定規則を満たす組((D)>=2 かつ両腕の位置曲線の値が0.05〜0.95)のある被験体を全て選び、被験体ごとに1組とする(同じ被験体の(kappa)なしの腕は1本なので、(P4)の点が重複しないように)。被験体の中では(D)が最大の組を採る(同値なら(lambda)の小さい組)。全被験体を採るので(|Delta M|)の散らばりは候補の全幅になる。",
 "seed_numbering": "選定点の提案乱数種は 60000+1000*i(i は選定表の順 0〜12)に提案番号 0〜499 を足す。対照は陽性 73000、陰性 74000 に提案番号を足す。対応ブートストラップの乱数種は 74500。",
 "control_seed_base": {
  "control_pos": 73000,
  "control_neg": 74000
 },
 "boot_seed": 74500,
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
 "p6_intervals": {
  "both3x_k69": [
   19,
   166
  ],
  "both3x_k74": [
   11,
   139
  ],
  "both3x_k81": [
   28,
   192
  ],
  "both3x_k83": [
   84,
   295
  ],
  "both3x_k55": [
   131,
   345
  ],
  "both3x_k68": [
   399,
   494
  ],
  "both3x_k66": [
   339,
   480
  ],
  "both3x_k52": [
   176,
   394
  ],
  "both3x_k62": [
   333,
   478
  ],
  "both3x_k57": [
   103,
   323
  ],
  "both3x_k73": [
   219,
   418
  ],
  "both3x_k75": [
   387,
   491
  ],
  "both3x_k67": [
   160,
   377
  ]
 },
 "p5_expected": 12.9073,
 "p6_critical": 17,
 "p6_n": 21,
 "identity_rule": "学習し直した恒等段と(kappa)段の一貫性(検定標本の掃引角最大、小数6桁)が選定表と一致しない点があれば判定を出さない",
 "controls_rule": "対照(陽性 500/500 受理、陰性 0/500 受理)が完全分離しなければ判定を出さない(TASK-T3.md 第7節(d))",
 "analysis_files": {
  "nichika/t3.py": "4f3955679cb09206e2e500650fecb8680e134daf0792bde92ee51cc7b159fe87",
  "scripts/drive_t3.py": "002800de771b6702a97e20287750f7ade4769219c950da7ec64c78152ec5166d",
  "tests/test_t3.py": "73ca849bebbd081d5c470f6dd4690c9f5e4ff81cf84f9bacc1f3ba9aeda3292b"
 }
}
```

## 封印の確かめ方

```
python3 -m unittest tests.test_t3 -v
```

(tests/test_t3.py) は、上のブロックの (analysis_files) のハッシュ、(nichika/t3.py) の定数、第8.6節の登録ブロックの (SHA-256)、第8.2節と第8.4節の登録ブロックが変わっていないことを確かめる。
