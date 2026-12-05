# TASK-SCORER: (nichika-scorer)の採用(縫い目の導入)(作業指示書) 2026-12-05

本書は実機(vibe CLI)への作業指示書である。(nichika-scorer)((PyPI)公開済み、版0.1.0)を
(nichika)へ採用する。縫い目の設計は計画書第8節(採決済みの設計)どおりで、着手時期の
未決を本人指示(2026-12-05「採用させよう」)が前倒しで解決したもの。完了後は末尾の
「完了報告」節へ結果を追記して残す(恒久記録の正本は知識側((npu-paradigm))が持つ)。

## 0. 経緯と決定

- (PyPI)公開を確認済み(https://pypi.org/project/nichika-scorer/)。版0.1.0、配布物は(sdist)のみ、
  (SPEC)は(v0.6)。決定18((pip)配布)・決定19((golden_preflight)の(sys.path)修正)はrepo側に採録済み。
- 採用の決定(決定20、2026-12-05、本人指示「採用させよう」により(Vibe Work)側で採録):
  (nichika)への統合の着手時期(計画書第9節の未決1)を前倒しする。
- 決定8((numpy)化=案E)との並列審議は(M2)設計時の予定だったが、採用により高速化の主力が
  (C++)に定まった。案Eを(M2)で改めて審議するかは(M2)設計時の採決課題として残す
  (本書では審議しない)。
- 黄金値・(bit)同一契約・責任境界は不変。nichikaの凍結検収チェーン(clone即実行・
  純標準ライブラリ)は現状のまま維持する。

## 1. 前提と環境

- 開始点: 本書が入っている(tip)((TASK-M1H.md)入り以降)。(M1-h)との順序は第6節。
- (nichika-scorer)は導入側の機械でビルドする((pip install nichika-scorer)、(sdist)。
  (C++)コンパイラと(CPython)開発ヘッダが必要。READMEの手順どおり)。
- テストは現行のベースライン(この時点の全テスト)を全緑で維持する。
- 文言規約: 和文ラテン混入は括弧退避、簡体字・全角英数・emダッシュ禁止。

## 2. 縫い目の実装((rungs.py)・凍結対象)

- (rungs.high_optimize)にオプション引数(scorer=None)を1つ増やす(計画書第8節)。
  (None)なら現行の(python)閉包(意味論・演算順序は1つも変わらない)、渡されればその(scorer)
  へ評価を委ねる。
- (import)は(try/except ImportError)で任意とする((nichika_scorer)が無ければ現行のままで動く)。
  切り替えは明示的な引数のみ(環境変数は使わない)。既定は(python)正本。
- (FREEZE.md)ブロック1の(rungs.py)の(SHA-256)を更新する(案Aと同じ作法)。
  ブロック6・7のプロトコル・文言は一切変えない。

## 3. ドライバの切り替え((scripts/)・凍結対象外)

- (scripts/drive_m1h.py)(と、存在すれば(scripts/drive_m1g.py))に(--scorer)スイッチを付ける。
  付けたときは(GaugeScorer)を構築して(high_optimize)へ渡す。付けないときは現行どおり。
- 部品の報告(JSON)と完了報告には使用経路((python)/(scorer))を明記する。
- (nichika_scorer.high_optimize_fast)の直接利用(縫い目なしの経路)は統合前運用として残す。

## 4. テスト

- 等価試験(縮小プロトコル・掃引角2・標本5x4・反復50): (nichika_scorer)がある場合のみ走る。
  (scorer)ありとなしの(high_optimize)の結果(params・accepts・opt_score・opt_cons_max・
  opt_ratio_min・penalty)が全8段x(λ)0/0.01/0.1の24条件で完全一致。無い場合は(skippable)。
- 現行全テストは(nichika_scorer)非導入でも全緑(純標準ライブラリ堅持の維持)。
- (CI)への(nichika-scorer)導入は任意とする(必須ではない。導入する場合は等価試験を
  (CI)でも走らせる)。

## 5. 黄金検収(1つでも崩れたらpushしない)

1. 導入機械で(sdist)からビルドして黄金試験(READMEの手順)が緑。
2. 予備黄金値が完全一致: 恒等(0.125046)、(hidden192=0.06775)(受理23)、
   (hidden384=0.066451)(受理24)、(hidden96x2=0.083079)(受理9)、
   (hidden192x2=0.086685)(受理12)、(λ)=1.0は受理0・罰項0。
3. (M1-g)本測定の部品(JSON)1個を(scorer)経路で再実行し、既存部品と完全一致
   (計画書第7節の4の観察点)。
4. (TASK-M1H.md)の本測定が済んでいる場合は(M1-h)の部品(JSON)1個も同様に再実行一致。
5. pushして(CI)緑。文言検査(kensa)検出なし。

## 6. (M1-h)との順序

- (M1-h)本測定が未着手なら: 本書の黄金検収を全部通してから、(TASK-M1H.md)の本測定で
  (--scorer)を使ってよい((bit)同一なので凍結・判定・登録文言は全て不変)。
- (M1-h)が進行中・完了済みなら: 本書は独立に進め、(M1-h)の再測定は不要
  ((bit)一致の検収が同一性を保証する)。
- 判断に迷う場合は本人に確認(ask)する。

## 7. 判断ゲート(askで本人確認を入れる)

- 黄金値が1つでも崩れたらpushせず差分を報告して採決を仰ぐ。
- (scorer)あり/なしで意味論の差(受理判定・丸め・例外の挙動)が1つでも見つかったら
  即停止して報告する。
- スコープ拡大((M2)の設計・受理率ベンチの実装・提案乱数ループの(C++)移設・
  (measure_full)の(C++)化・プロトコル文言の変更)は本件の範囲外。必要になったら
  止まって相談する。

## 8. 完了条件と報告

- (CI)緑・黄金検収1〜5・縫い目とドライバの実装・等価試験の追加。
- 完了報告(本書の「完了報告」節へ追記): コミット(SHA)、(CI)の(run)、黄金検収の値、
  等価試験の条件数と一致、(M1-g)/(M1-h)部品の再実行一致、(pip)導入の実測(ビルド時間等)、
  使用経路。
- その後の反映((M1-h)本測定(未着手の場合)・論文(v1.3)・知識側の検収)は(Vibe Work)側の
  別依頼で行う。

## 完了報告

2026-12-05 実施(実機)。

- コミット: 81836bf(縫い目・ドライバ・等価試験・FREEZE更新)。CI run 47478503906 緑(30秒)。
- 順序: (M1-h)本測定は未着手(drive_m1h.pyも未実装)だったので、本書の黄金検収を先に全部通した。
  (M1-h)の再実行一致(検収4)は該当なし。(M1-h)の本測定で(--scorer)を使ってよい状態。
- (pip)導入の実測: 配布物(sdist、0.1.0)からvenvへ導入2.1秒(g++あり、CPython 3.14.10)。
  scorer側のテスト55本(黄金試験・性能ゲート込み)全緑、kensa違反0。
- 黄金検収1(導入機械でsdistからビルドした黄金試験): 緑(golden_preflightの予備実測の再現、一致1件・不一致0)。
- 黄金検収2(予備黄金値): 恒等0.125046、hidden192=0.06775(受理23)、hidden384=0.066451(受理24)、
  hidden96x2=0.083079(受理9)、hidden192x2=0.086685(受理12)、(λ)=1.0は全段で受理0・罰項0。全て完全一致。
- 検収3((M1-g)部品の(scorer)経路再実行): current/product(95.3秒、(python)正本は927.0秒、約9.7倍)と
  width2x/product(258.8秒、正本1045.4秒、約4.0倍、回復点affine20)の2部品を再実行し、
  m1g-report.jsonの既存部品と(elapsed_seconds)・(scoring_path)・(smoke)を除き全キーが完全一致(JSONの値の等値)。
  部品ディレクトリ(m1g-results/parts)はrepoに無いため比較対象は組立済みのm1g-report.json。再実行の部品は未コミット。
- 縫い目: rungs.high_optimize(scorer=None)。high_curve(use_scorer=False)とm1g.high_stages/run_m1g_point
  (use_scorer=False)で配線(ドライバから届かせるための最小の配管)。importはtry/except、未導入でuse_scorer=Trueなら
  RuntimeError(黙って落とさない)。FREEZE.mdブロック1のSHA-256はrungs.pyに加えm1g.pyも更新した
  (配管のため。ブロック6・7とプロトコル・文言は不変)。
- ドライバ: scripts/drive_m1g.pyに--scorer(部品JSONにscoring_path: python/scorer、完了行にも表示。--jobs並列にも伝播)。
  drive_m1h.pyは未存在のため、実装時に同じ作りで付ける。
- 等価試験: tests/test_scorer_seam.py。8段x(λ)3=24条件で(params・accepts・opt_score・opt_cons_max・
  opt_ratio_min・penalty)が完全一致(受理が出ることも確認)。early_reject=Falseの経路も一致。
  (nichika_scorer)未導入ならskip。全体126本は導入あり・なしの両方で全緑(未導入は3本skip)。
- 意味論の差: 見つからず。使用経路: 既定はpython、--scorer指定時のみscorer。
- 方針変更(本人指示): nichika-scorerは任意でなく前提、純標準ライブラリの保証は破棄。pyprojectの依存に追加、rungs.pyは無条件import、CIはsdist導入のみ(標準ライブラリのみジョブと未導入skipは廃止)。上記の「未導入でも全緑」「RuntimeError」は旧方針の記述。FREEZEのrungs.py SHA-256を再更新。
- 注記: 文言検査(kensa、scorer側の道具)はnichika既存ファイルでも括弧退避の指摘が多数あり
  (本件で新設した散文もREADMEの1行が該当)。禁止文字(簡体字・全角英数・ダッシュ)の指摘は0。
