# A2・A3　KEMTLSの到達可能性と補題を再確認する手順

第4版でA2の計測を始めた場合は、第5a節を先に確認します。進行中の作業先は保存してください。新しい計画で4件を照合し、残りは第5節の5番から開始します。
**開始条件**　A1の復元コマンドで、リポジトリ直下の `work/variants` に6種類のモデルを準備する。ここで使う結果はすべて新しい実験として記録する。2026年7月の記録と同じ表に混ぜない。

このキットで確認したのは、m4 による理論の生成、補題の列挙、実行コマンドの表示、過去のログに対する判定処理と単体テストまでである。`targets.tsv` の412行は計画であり、証明結果ではない。C1のヒープ拡張、C2の別モデル実験は含めていない。

## 1　対象と作業量を確認する

| 作業 | 比較対象 | 予定数 | 1件600秒での上限の合計 |
|---|---|---:|---:|
| A2 core | 未変更と両側同時の structured | 47 × 2 | 15時間40分 |
| A2 flat | client のみ、server のみの flat | 47 × 2 | 15時間40分 |
| A2 single | client のみ、server のみの structured | 47 × 2 | 15時間40分 |
| A3 sources | 両側同時の structured | 18 | 3時間 |
| A3 reuse | 同上。宣言順に実行 | 112 | 18時間40分 |

600秒は今回の初回調査に提案する外側の上限で、論文で実測した所要時間ではない。全件が上限までかかると合計68時間40分に起動・終了処理等が加わる。A2の中心は core である。説明書で推奨した flat も含め、§7.5の全変種をカバーできるよう single も用意した。実行範囲を絞った場合は、その範囲を報告する。

- **A2**　`tests/Makefile` の `PDK=1` 指定に従い BASIC と PDK を有効にする。`reachability.m4` で規則を個別に指定すると44件、`sanity-check.m4` から3件、計47件になる。`-DALL` だけの展開では `exists_C3_cert` が漏れ、前者は43件になる。`make test` は直接使わない。上流の一括判定では対象別の失敗を取りこぼし得るため、各補題を個別に指定する。
- **A3**　`lemmas/all.m4` を `-DPDK -DBASIC` で展開し、上流の `lemmas/Makefile` と同じ空行整理と `prev_` から `p_` への置換を行う。未変更版と両側変更版の双方で、M-A1の保存理論のSHA-256と一致することを確認する。B1の古いアーカイブにある `work/models/state_carrier.spthy` は `TLS_13_sources` 用なので使わない。`all.spthy` の145補題のうち、先頭19本には `sources` のない `kemdecap_source_sk` が1本含まれる。18本は注釈で選び出す。
- **資源**　全件を1件ずつ実行し、GHCオプションは `-N1 -M40G -c20` 固定とする。40 GiBはヒープ上限であり、同じ設定の過去のP2-KではピークRSSが約49.5 GiBに達した。WSL上の空きメモリとディスクを確認し、他の重量級タスクと同時に走らせない。上限を超えてシステムが強制終了した結果を `HEAP_LIMIT` と読み替えない。

## 2　WSL2 の Ubuntu で環境を確認する

GitHub候補版を展開した `tamf-tamarin` ディレクトリを開き、以下を上から順に実行する。以降のシェル変数は同じ端末で使う。外付け媒体やWindows側の展開先から実行する場合も、作業先 `W` はWSLのホーム配下に置く。

```bash
pwd
ls next23/a23.py work/variants
python3 --version
command -v m4 maude
m4 --version | head -n 1
maude --version
/usr/bin/time --version
free -h
df -h "$HOME"
TAM="$HOME/.local/bin/tamarin-prover-1.12.0"
if [ ! -x "$TAM" ]; then TAM="$(command -v tamarin-prover)"; fi
"$TAM" -V
python3 -B next23/test_a23.py
```

Python 3.10以降、GNU m4、GNU time、Tamarin 1.12.0、Maude 3.5.1 を想定する。P2-Kの保存ログでは Maude 3.5.1 が実際に呼び出されている。論文§4.2 の 3.4 はA4で実験別に見直す。Tamarinが別名の場合は `TAM` を実ファイルの絶対パスに直す。`maude` のバージョンとTamarinの出力にあるMaudeのバージョンが一致することを確認する。テストは `Ran 6 tests` と `OK` で終了する。

## 3　モデルを展開し、実行前に照合する

```bash
W="$(mktemp -d "$HOME/tamf-a23-XXXXXXXX")"
printf '作業先 %s\n' "$W"
P="$W/plan"
python3 next23/a23.py prepare --variants work/variants --out "$P"
cmp next23/targets.tsv "$P/plan.tsv"
head -n 7 "$P/plan.tsv"
sha256sum "$P"/theories/{baseline,structured}/all.spthy
```

- `A2 = 282 (6 × 47), sources = 18, reuse = 112` を確認する。`cmp` が無出力で終了コード0なら配布済み一覧と同一である。`STOP` やハッシュ不一致なら証明を始めず、A1の復元元・改行コード・パッチを確認する。展開失敗時にも作業先を残し、別の `W` を作る。
- `prepare` は各変種で43個のm4入力のハッシュを確認し、照合したファイルだけを一時ディレクトリへコピーして展開する。`plan/theories.json` に各理論の生成コマンドとハッシュを、`plan/inventory.json` に注釈と先行reuseの名前を保存する。
- `kem_encaps_ordering`、`ku_rms`、`transcript_agreement`、`mutual_transcript_agreement` の4補題は3本の上流オラクルを参照する。準備時にその3本のハッシュを確認したうえで作業先にコピーして実行権を付ける。コマンドラインの指定は `heuristic_cli` 列に、補題ごとの注釈は `annotation_heuristic` 列に記録した。A3の `heuristic_cli` は `none` で、`--heuristic` を付けないことを表す。
- 端末を開き直したら、先ほど表示されたパスを `W` に再設定し、`P="$W/plan"` と `TAM` の設定を戻す。既存の計画に対して `prepare` を再度実行する必要はない。

## 4　A2の最初の4件を確認する

```bash
python3 next23/a23.py run --plan "$P" --group A2 --pair core \
  --count 4 --tamarin "$TAM" --dry-run
```

最初に `exists_C3b` と `exists_S3fin` が各2件ずつ並ぶ。この二つのアクションはそれぞれ `client_recv_server_finished` と `server_emit_finished` で `SessionKey` と同時に発生する。表14の経路確認で特に注目する。実測を始めるときだけ `--execute` を付ける。

```bash
python3 next23/a23.py run --plan "$P" --group A2 --pair core \
  --count 4 --tamarin "$TAM" --out "$W/a2-first" --execute
cat "$W/a2-first/summary.tsv"
grep -Ei 'wellformedness|derivation checks timed out|exists_(C3b|S3fin) \(' \
  "$W"/a2-first/J*/stdout
```

各行で対象補題と `exists-trace` を確認する。`VERIFIED` はその条件での到達可能性を示す。`FALSIFIED` は指定した存在命題が成立しなかったことを示す。未変更版との違い、モデル中の制約、警告を調べる。テスト用理論は入出力を置き換え、イベントの回数などを制限する。全トレースの保存や、セキュリティ理論の全条件での到達性までは主張できない。

## 5　A2の残りを順に実行する

最初の4件がすべて完了したことを確認してから各行を実行する。中断時は欠けた番号を先に別の出力先へ実行する。長時間実行には tmux を推奨する。`--start` はそのグループと組の中の1始まりの番号である。最初の4件が終わっているため、core は5番から始める。`--count` を省略すると末尾まで進む。

```bash
python3 next23/a23.py run --plan "$P" --group A2 --pair core \
  --start 5 --tamarin "$TAM" --out "$W/a2-core" --execute
python3 next23/a23.py run --plan "$P" --group A2 --pair flat \
  --tamarin "$TAM" --out "$W/a2-flat" --execute
python3 next23/a23.py run --plan "$P" --group A2 --pair single \
  --tamarin "$TAM" --out "$W/a2-single" --execute
```

A2のCLIは上流の大文字 `S` に合わせる。対象を1本に絞り、導出検査30秒、外側600秒、ヒープ40 GiBを明示する。上流の `--quit-on-warning` は付けず、警告と対象補題の判定を別々に残す。上流と同一の実行条件という書き方は避ける。

## 5a　第4版の計画でA2を実行した場合

第4版の `a23.py` はA3の130件すべてに `--heuristic=s` を付けていた。Tamarin 1.12.0 では、コマンドラインの指定が補題の `heuristic=` 注釈より優先される。`all.spthy` では reuse 112件のうち86件、sources 18件のうち2件が `s` 以外の注釈を持つため、この版ではA3の指定を外した。A2の282行は第4版と同一であり、第4版の計画で取得したA2の記録はそのまま集計できる。変わるのはA3の130行と計画のSHA-256だけである。

第5版の新しい展開先で別計画を作成します。既に第5版の計画を作成した場合はこの生成を省略します。下記は手動で操作する場合に限ります。旧版のモデルを使う場合は work/variants に代えて旧版の work/variants の絶対パスを指定します。

```bash
python3 -B next23/test_a23.py
P="$W/plan-a3"
python3 next23/a23.py prepare --variants work/variants --out "$P"
cmp next23/targets.tsv "$P/plan.tsv"
```

- 計画のSHA-256は `1c6b03d9b8a062b986f82afaf34a490cf8183bfd1ca66f0d40d5a947ac37029c` と表示される。以降の `--plan "$P"` はこの新しい計画を指す。第8節の `collect` にも同じ計画を指定する。
- 実行中のA2がある場合は、その終了後に差し替える。差し替え後に第4版の計画を指定すると `STOP: plan.json has changed` で停止する。`next23/pilot.sh` の `check` と `pack` も第4版の計画を参照するため、必要なら差し替え前に済ませる。A2の残りを差し替え後に実行する場合は新しい計画を指定する。理論とA2の行は同一である。
- 第4版の計画で実行したA3の記録がある場合は、条件の異なる別の実験として保管し、今回の集計に混ぜない。

## 6　A3のsourcesを18本すべて実行する

```bash
python3 next23/a23.py run --plan "$P" --group sources --tamarin "$TAM" --dry-run
python3 next23/a23.py run --plan "$P" --group sources --tamarin "$TAM" \
  --out "$W/a3-sources" --execute
cat "$W/a3-sources/summary.tsv"
```

J0283〜J0300 の18件が対象で、コマンドラインの `--heuristic` は付けない。`cert_req_origin` と `kemencap_source` は注釈の `c`、残る16件は注釈の `s` または既定の `s` で実行される。`sources` は Raw sources に基づく。`reuse` の仮定は適用されない。未解決項目や警告が残った場合は、その内容を別に記録し、次の補題を条件付き結果として扱う。PL-1で実行した4本だけで18本の完了とは扱わない。

## 7　A3のreuseを分割して実行する

```bash
python3 next23/a23.py run --plan "$P" --group reuse --tamarin "$TAM" --dry-run
python3 next23/a23.py run --plan "$P" --group reuse --count 10 \
  --tamarin "$TAM" --out "$W/a3-reuse-001" --execute
cat "$W/a3-reuse-001/summary.tsv"
```

最初の10件を確認後、残りの時間に応じて11番から続ける。下記は112番まで進める例である。10本ずつ続ける場合は `--count 10` を加え、開始番号と保存先を変更する。111番からは残り2本である。

```bash
python3 next23/a23.py run --plan "$P" --group reuse --start 11 \
  --tamarin "$TAM" --out "$W/a3-reuse-011" --execute
```

- A3ではコマンドラインの `--heuristic` を付けず、上流の `lemmas/run_proofs.py` と同じく各補題の注釈に従う。112件のうち86件は `s` 以外の注釈を持つ（i 50、S 17、c 7、C 3、O 2、cS 2、o 2、I 1、SC 1、cic 1）。`o` と `O` の4件は作業先の `oracles/` にある上流のスクリプトを呼び出す。
- J0301〜J0412 が対象である。`--prove=補題名` は先行する非表示指定のない `reuse` を仮定する。直接の候補はSSKが108、MEAが103、IMEAが110、SKAが97本。これは実際に個別証明で使われた補題数とは異なる。`hide_lemma` で非表示にしても間接的な依存が残り得る。
- MEAは J0409、IMEAは J0411 で `reuse` 自身にも含まれる。今回の600秒の再確認をB3の4時間枠の反復や既存のP2-K結果に足さない。A3は両側同時変更のKEMTLSに限定している。TLS draft 21 の先行補題は別の対象である。

## 8　結果を集計し、記録を保管する

```bash
python3 next23/a23.py collect --plan "$P" \
  --runs "$W/a2-first" --out "$W/coverage.tsv"
cut -f1,2,5,12,13 "$W/coverage.tsv" | head -n 12
```

上の例は初回4件のみです。再試行や別の上限での実験を一巡目に加えません。旧計画で s を指定したA3は別に保管します。`--runs` の後に実在する結果ディレクトリだけを指定する。`collect` は記録のあるジョブのログとハッシュを照合し、412行の表を出力する。既存の集計表は上書きせず、新しい出力名を使う。

| 表示 | 扱い |
|---|---|
| `VERIFIED` ／ `FALSIFIED` | 選んだ補題の要約行を示す。`review` が空か必ず確認する。 |
| `derivcheck_timeout` | 導出検査の時間切れで、外側の時間切れとは別。要約行と警告を両方報告し、無警告の証明数には含めない。 |
| `TIMEOUT` ／ `HEAP_LIMIT` | 制限内で判定できなかった。`HEAP_LIMIT` は終了値251とヒープ枯渇表示の両方を要求する。 |
| `ERROR` ／ その他の警告 | 状況を見て技術的な不具合を切り分ける。終了値137をヒープ上限と断定しない。 |
| `NO_RECORD` | 集計対象に完了記録がない。未着手と中断を個別に区別する。 |

中断後は `selected.tsv` を開き、`summary.tsv` と各 `J番号/record.json` が残っている範囲を照合する。次の番号から新しい `--out` へ再開する。`ERROR` や警告の再確認は元の記録も残し、再試行フォルダを別に集計する。同じジョブを含むフォルダを同時に `collect` に指定すると停止する。

`collect` が表示する先行補題の数は、該当補題とその先行reuseをたどり、警告なしで検証された分だけを保守的に数える。sourcesの確認状況を別に確認する。`--prove` の部分実行を全理論の証明と呼ばない。

```bash
ARCHIVE="$(mktemp "$HOME/tamf-a23-XXXXXXXX.tar.gz")"
tar -C "$W" -czf "$ARCHIVE" .
sha256sum "$ARCHIVE" > "$ARCHIVE.sha256"
printf '保管先 %s\n' "$ARCHIVE"
```

このアーカイブは手元で保管する。上流の展開済み理論、オラクル、ローカルパス、モデルを含む標準出力が入るため、全体をGitHubに置く前に公開範囲を確認する。論文では、表14と§10の到達性、§7.6と表20 F9の仮定、表5と§4.2の実験条件を、実際に完了した範囲に合わせて更新する。

## 参照箇所

- 改稿説明書 第5節 A2・A3 と FAC原稿 §7.2、§7.5、§7.6、§10。
- [KEMTLS 固定コミットの tests](https://github.com/kemtls/KEMTLS-TLS13Tamarin/tree/627744491482c497f853f69681dc67135ffa5e30/src/kemtls/tests) と [lemmas](https://github.com/kemtls/KEMTLS-TLS13Tamarin/tree/627744491482c497f853f69681dc67135ffa5e30/src/kemtls/lemmas) の Makefile、各m4ファイル。実データの確認には保存された同一コミットのソースを使用した。
- [Tamarin 1.12 マニュアルの Lemma Annotations](https://tamarin-prover.com/manual/master/book/007_property-specification.html#lemma-annotations) に sources、reuse、hide_lemma の扱いがある。
