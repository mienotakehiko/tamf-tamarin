# TAMF 第4版　A1の確認とA2の最初の4件

2026年12月24日。表19の計測記録を回収し、候補版の全体検査に組み込みました。旧版の探索操作は終了です。手元のGitHubクローンと過去の測定フォルダは変更しません。実測を開始するのは手順4の run のみです。C1・C2は対象外です。

## 1　WSL2で新しい作業場所を作る

Windowsのエクスプローラーで候補版ZIPの保存先を開き、アドレス欄に wsl と入力します。既存の上に展開しません。各ブロックでエラーになった場合は先に進まず、最後のメッセージを残します。

~~~bash
ZIP="$PWD/TAMF_GitHub_A1_v4_20261224.zip"
BASE="$(mktemp -d "$HOME/fac-v4-XXXXXXXX")"
printf '作業場所 %s\n' "$BASE"
python3 -m zipfile -e "$ZIP" "$BASE" && cd "$BASE/tamf-tamarin"
pwd
python3 scripts/release_check.py
echo "$?"
~~~

正常時は release check passed と終了値 0 です。1 は必要記録の不足、2 は整合性検査のエラーです。SHA256SUMSを作り直さず元ZIPと比較します。上の pwd の出力を控えれば再開時は cd で戻れます。

著者専用ZIPを同じWindowsフォルダに保存した場合は、元の34点と照合できます。以下は任意です。公開用ツリーには原資料を入れません。

~~~bash
python3 -m zipfile -e "$(dirname "$ZIP")/TAMF_A1_PRIVATE_v4_20261224.zip" "$BASE"
ARC="$BASE/TAMF_A1_PRIVATE/archives"
(cd "$BASE/TAMF_A1_PRIVATE" && sha256sum --quiet -c SHA256SUMS)
python3 scripts/verify_private.py --archive-dir "$ARC"
python3 scripts/check_history.py --archive-dir "$ARC"
python3 scripts/check_notions.py --archive-dir "$ARC"
~~~

## 2　表19の根拠を読む

[初回20件](measurements/notions/runs.tsv)、[表19の再集計](measurements/notions/table19.tsv)、[追加計時40件とメモリ・状態確認60件](measurements/notions/repeats.tsv)、[変動係数](measurements/notions/repeat_summary.tsv)を分けました。構文確認20件も別です。単独JSON 3点は受領ZIPの内容と同じです。探索や再実行は不要です。

各初回ログに対象3補題の verified、終了値0、適格性検査の成功があり、計60件の結果を確認しました。上限3,600秒、Tamarin 1.12.0（ローカル変更あり）、Maude 3.4です。機種、当時のバイナリの変更点、実行時点の入力ハッシュは不明です。追加反復はJSONに残った数値と状態だけを使用し、各補題の再確認件数には加えません。

[修正英文案](docs/revision_notes.md)をA4で確認します。初回のRawとState onlyはすべて1秒未満ですが、追加計時のうち5件は1秒を超えます。RawとState onlyの平均変動係数は27.51％と20.12％です。表6のB・120秒のRSSは2.18 GiBに訂正する案です。

## 3　A2の計画を作る

リポジトリ直下で実行します。必要なものはGit、GNU m4、Python 3.10以上、GNU time、tmuxです。Ubuntuで不足する場合は、必要に応じて次を実行します。

~~~bash
sudo apt-get update
sudo apt-get install -y git m4 python3 time tmux
~~~

以下の最初のコマンドだけGitHubから外部3件を取得します。2行目は静的再生成、SHA-256照合、6変更と9理論の復元、B4の入力確認、A2・A3の計画作成、先頭4件の実行予定の表示です。

~~~bash
bash scripts/fetch_external.sh
bash next23/pilot.sh prepare
~~~

PREPARED が出たら準備完了です。計画は A2の282件、A3のsources 18件、reuse 112件、計412件です。今回の実測はこのうちJ0001〜J0004だけです。失敗時は作業先を残します。PREPARED の後に同じ prepare を繰り返す必要はありません。

## 4　A2を4件だけ実行する

新しい tmux セッションを開きます。切断した場合は tmux attach -t tamf-a2-v4 で戻れます。

~~~bash
tmux new -s tamf-a2-v4
~~~

新しい端末でもリポジトリ直下にいることを確認します。ここではP2-Kと条件を合わせるため、Tamarin 1.12.0とMaude 3.5.1を用います。表19の旧環境とは異なります。

~~~bash
pwd
bash next23/pilot.sh check
~~~

Tamarinは ~/.local/bin/tamarin-prover-1.12.0 を優先し、次にPATH上の tamarin-prover を使用します。別の場所なら export TAM="/実際の絶対パス" として再確認します。Maudeは maude という実行ファイルがPATHに必要です。別名のmaude35を使用している場合は、その実体で maude35 --version が3.5.1と出た時だけ、次の任意の操作を行います。既存のインストールは変更しません。

~~~bash
D="$(mktemp -d "$HOME/fac-maude-XXXXXXXX")"
m="$(type -P maude35)"
test -x "$m" && ln -s "$m" "$D/maude" && export PATH="$D:$PATH"
bash next23/pilot.sh check
~~~

VERSIONS OK を確認し、free -h と df -h の空き量を確認してください。40 GiBはヒープ上限です。同条件の別実験でRSSは約49.5 GiBまで増えました。空きが少ない場合は実行を見合わせ、他の重量級タスクと同時に動かさないでください。実験開始の操作は次の1行です。

~~~bash
bash next23/pilot.sh run
~~~

exists_C3b と exists_S3fin を未変更・両側構造化の順で1件ずつ実行します。各600秒、4件で最大40分に起動・停止処理が加わります。異常終了、バージョン不一致等で途中停止する場合があります。実行後、完了記録が1件以上あれば次を使います。

~~~bash
bash next23/pilot.sh pack
~~~

最後に表示されたWindowsのパスから TAMF_A2_pilot_share.zip を取り出し、そのZIPだけを添付してください。結果一覧と全計画の進捗だけを収めています。4件が記録されれば残り408件は NO_RECORD で正常です。保存先は work/a2-pilot/share-*/ です。完了記録が0件なら、個人名や絶対パスを伏せてエラーの末尾を共有します。出力先は再利用せず、途中停止や警告を未変更版と比較します。ホスト情報、元ログ、上流モデルは手元に保管します。

### 続くA2・A3

4件を確認してから [詳細手順](next23/README_ja.md) 第5節に進みます。作業先が同じ場合は同じ端末で次を設定し、上の4件の生成と実行を省きます。別のTamarinを使用したときはその絶対パスを使います。

~~~bash
W="$PWD/work/a2-pilot"
P="$W/plan"
TAM="$HOME/.local/bin/tamarin-prover-1.12.0"
if [ ! -x "$TAM" ]; then TAM="$(command -v tamarin-prover)"; fi
~~~

初回4件完了後に core の5番目から残り90件、続いて片側flatとstructuredをそれぞれ94件ずつ進めます。A3は両側構造化版のsources 18本、reuseは最初の10本を確認して続きへ進みます。未実施、時間切れ、検証結果、警告は分けて記録します。

## 5　A4の環境確認

[実測との照合](docs/artifact-metadata.md) と [原稿修正案](docs/revision_notes.md) を参照してください。下記で残すのは本日の環境です。7月の記録の代用にしません。

```bash
mkdir -p work
ENVFILE="$(mktemp work/environment-XXXXXXXX.txt)"
{
  date -u
  uname -srmo
  grep '^PRETTY_NAME=' /etc/os-release
  LC_ALL=C lscpu | grep -E 'Model name:|^CPU\(s\):'
  grep -E 'MemTotal|SwapTotal' /proc/meminfo
  tamarin-prover -V
  maude --version
  m4 --version | head -1
  /usr/bin/time --version
} > "$ENVFILE" 2>&1
cat "$ENVFILE"
```

実際に使う Tamarin のファイル名が異なる場合は上記を差し替えます。§4.2、§7.5、§7.6、§10、カバーレター、公表する記録の各版と条件をそろえます。時期ごとに WSL の割当量が違うため、物理メモリ量と分けて記載します。

## 6　A5の著者確認と承諾依頼

1. [FAC公式ページ](https://dl.acm.org/journal/fac) で最新の著者向け規定、担当候補者の在任、専門、利益相反を確認してください。説明書4.2の Boiten 教授は候補です。現時点の担当の承諾は未取得です。
2. [ORCID](https://orcid.org/my-orcid) に本人としてログインし、0009-0002-1646-2333 と旧レターの 0009-0006-7284-8067 のどちらが本人の公開レコードかを確認します。論文、CITATION.cff、README、カバーレター、投稿システムの全欄を合わせます。
3. 別稿の題名・審査状況を確認し、モデル、実験、数表、文章の共有を点検します。未確認の「重複なし」は書かず、該当する関係を明記します。撤回通知、資金、利益相反、AI利用範囲も著者が確認します。
4. A1の記録を確認し、A2〜A4を反映した後、説明書4.2の英文を基に個人メールで依頼します。返信待ちと承諾を区別し、承諾者名と返信日を記録します。必要に応じて説明書の目安で7〜10営業日後に一度確認します。
5. 返信の原文はカバーレター3ページ目など投稿用の非公開ファイルに限って使います。担当者のメール、投稿先管理番号、署名、他稿の内部情報を Git に追加しません。B1〜B4で内容が変わるため、レターの最終数値と日付は送付時に再確認します。

## 7　B1からB4まで

**B1**　[分類の手順](next14/B1/README_JA.md) に従い、独立担当者には for_reviewer 内の2ファイルだけを渡します。回答のハッシュを固定し、48行192判定を確認します。過去の補助付きラベルとの比較を分けます。

**B2**　7月に使用した入力を使って A と C を一つずつ開きます。GUI が名前を取り違えないよう、別のフォルダを指定します。メモリ不足・警告の有無を記録し、読み込みに失敗したら未観察とします。

```bash
mkdir -p work/B2/{A,C}
cp measurements/ablation/historical_models/A_raw.spthy work/B2/A/
cp measurements/ablation/historical_models/C_state_carrier.spthy work/B2/C/
sha256sum work/B2/{A,C}/*.spthy
tamarin-prover interactive --diff --port=3001 work/B2/A
```

ブラウザで起動時のアドレス（通常は http://127.0.0.1:3001 ）を開き、対象理論から **Multiset rewriting rules** を選びます。左右それぞれの規則名、前提番号、ファクト名、ループブレーカー表示の有無、警告と画面の保存先を記録します。規則名の対応は measurements/ablation/correspondence_A_C.json にあります。終了時は Ctrl+C です。

```bash
tamarin-prover interactive --diff --port=3001 work/B2/C
```

同じ観点で C を保存し、表示された印と観察できなかった箇所を分けます。[Tamarin の解説](https://tamarin-prover.com/manual/master/book/011_advanced-features.html) では、S は s にあるループブレーカー前提の遅延を行いません。GUI の差だけでタイムアウトの因果関係や小文字 c の挙動を断定しないでください。

**B3**　[追加22件の実行と集計](next3/README_JA.md) の順で、まず `python3 next3/b3.py` で予定を確認します。元の計測日と条件を記録し、別環境なら集計も区別します。ヒープ上限の引き上げはありません。

**B4**　[再監査の手順](next14/B4/README_JA.md) を実施します。未変更版の192判定と4変種の計768判定をファイルごとに照合します。合計が同じでも該当するファイルが変わっていないか changes.tsv で確認します。

## 8　GitHubに反映する前の確認

全手順は新しいローカル作業用クローンで実施します。公開リポジトリを変更するコマンドは含みません。次の操作は最終確認後に行ってください。古いファイルが残らないよう、新規クローンの作業ツリーに候補版のハッシュ対象だけを配置します。

```bash
python3 scripts/release_check.py
bash scripts/reproduce_static.sh
sha256sum --quiet -c SHA256SUMS
```

全件に成功し、原稿と証拠の公開範囲が確定してから次に進みます。GitHub側に新しい変更があれば、上書きせず個別に差分を確認してください。

```bash
bash scripts/stage_candidate.sh
```

このスクリプトは検査と、取得した HEAD の照合に成功した場合だけ、別の空フォルダで git add まで行います。表示された作業先で `git diff --cached --stat` と `git status --short` を確認します。ここで私用資料や work/、外部リポジトリが含まれていないことを確認します。公開、タグ付け、編集委員への送信は今回行っていません。
