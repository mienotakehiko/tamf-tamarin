# B4　4変種に対する R1〜R4 の再監査

目的は、表15の各パッチが変更前のどのファイルのどの判定を変えたかを調べることです。ここで用いる監査は元の R1〜R4 です。Tamarin は起動しません。過去の動的計測で B4 と呼んだガベージコレクションの記録とは別に扱います。

参考資料の結果と今回の出力を分けて保管します。既に別フォルダで復元した場合は、--variants に元の work/variants の絶対パスを指定できます。

## 1　監査対象を確認する

A1 で復元した `work/variants/` の下に、以下の各フォルダがあることを確認します。各行のフォルダ内の `src/kemtls/` にある .m4、.m4i、.spthy の計48件を調べます。

| フォルダ | 変更があるファイル |
|---|---|
| baseline | なし |
| client_flat | model/client_basic.m4i |
| client_structured | model/client_basic.m4i、model/state.m4i |
| server_flat | model/server_basic.m4i |
| server_structured | model/server_basic.m4i、model/state.m4i |

いずれも同じ基準版から一つのパッチだけを適用した入力です。P2-K 用にクライアントとサーバの変更を合わせた `structured/` は別の実験条件です。4変種の中には数えません。作業用の展開済み理論は上記ソースツリーの外に置きます。

## 2　入力だけを検査する

リポジトリ直下で次を実行します。1行目は合計件数が同じで該当ファイルだけが違う場合を含む単体テスト、2行目は実際の入力検査です。

```bash
python3 -B next14/B4/test_comparison.py
python3 next14/B4/compare_audits.py --variants work/variants --preflight
```

`Validated five inputs of 48 sources each. No audit run.` が出れば入力検査は完了です。まだ監査結果はありません。検査は保存された P2-K 基準版と Day 3 修正版の各パッチから求めた入力の SHA-256、監査ツール、基準版の保存済み TSV を照合します。各ソース一覧はパスの昇順に SHA-256、半角空白2個、相対パス、LF を連結したものです。

検査が止まったら、ファイルの不足、生成した .spthy の混入、Windows の改行変換、変種の取り違えを調べます。原本を残して新しい場所に復元し、`--variants` をその場所に変更できます。検査値を入力に合わせて書き換えないでください。

## 3　B4 本番で実行する

```bash
(
  set -eu
  out="work/B4-$(date -u +%Y%m%dT%H%M%SZ)"
  python3 next14/B4/compare_audits.py --variants work/variants --out "$out"
  cd "$out"
  sha256sum -c SHA256SUMS
  cat summary.tsv
  cat changes.tsv
  cat report.json
  pwd
)
```

指定フォルダが既にあれば停止します。ツールは検査したソースの一時コピーに対し `scripts/audit_tool.py` を起動し、基準版の出力が保存済み TSV とバイト単位で一致することを確認します。その後、4変種で同じ監査を行います。元のソースと基準版の測定ファイルは変更しません。

## 4　ファイル単位で確認する

1. `summary.tsv` が基準版と4変種の5行で、各行が48ファイル・192判定であることを確認します。基準版は R1、R2、R3、R4 が順に4、4、3、11件で、いずれかに該当するのは16件です。
2. `changes.tsv` の列は、変種、パス、規則、変更前、変更後です。合計数が同じでも、該当ファイルが入れ替わることがあります。4変種 × 48ファイル × 4規則の768個の対比較を確認し、差があればその箇所を調べます。変化の有無にかかわらず正常に比較できれば終了コードは0です。
3. `report.json` 内の `changed_decisions` が0で、`changes.tsv` に見出ししかない場合に限り、この4個のパッチと対象範囲では判定に変化がなかったと報告します。差があれば変更箇所と理由をそのまま報告します。
4. 各入力一覧（.sha256）、各監査結果（.json、.tsv）、比較表、ハッシュ一覧を揃え、公開前に確認して `measurements/audit/B4/` などの独立したディレクトリに格納します。§7.2／§7.4に監査対象と結果を記載します。静的な印の一致から、トレースの存在や証明の保存を結論づけることはできません。
