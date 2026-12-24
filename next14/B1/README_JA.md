# B1　別の担当者による独立分類

この手順は FAC 改稿の B1 です。過去の実験名が B1 となっている KEMTLS の動的計測とは別に扱います。

## 1　担当者と資料を決める

1. 公開リポジトリの既存判定を回答確定まで閲覧しないよう伝え、既に閲覧した資料と時期を記録します。著者以外で、監査結果や原稿の該当箇所をまだ見ていない方に依頼します。事前に結果を知っていた場合は、その範囲を記録してください。結果を知った状態での再分類を盲検と表記しません。
2. 相手に送るのは **for_reviewer フォルダ内の英語の説明と空の TSV の2ファイルだけ**です。送付が必要なときはリポジトリの直下で以下を実行し、生成した ZIP だけを相手に渡してください。対象ソースは相手が指定コミットから入手します。
3. 論文、リポジトリ一式、旧ラベル、集計結果、旧 `preregistration/P3a_labeling_protocol.md` は送らないでください。旧プロトコルには結果が書かれています。
4. 記録する手順、ツール利用範囲、対象コミット、開始日、担当者識別子を確定します。ここで使う判定基準は FAC 稿の表3をもとにしたものです。7月の計画書にあった150ファイルから50件の無作為抽出とは異なり、固定された48ファイル全件を対象とします。

```bash
mkdir -p work
python3 - <<'PY'
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
folder = Path('next14/B1/for_reviewer')
with ZipFile('work/B1_reviewer.zip', 'x', ZIP_DEFLATED) as z:
    for name in ('INSTRUCTIONS.md', 'blank.tsv'):
        z.write(folder / name, name)
PY
sha256sum work/B1_reviewer.zip
```

## 2　回答を固定する

`reviewer.tsv` と SHA-256、作業日、閲覧ツール、先行結果への接触の有無、必要に応じ判断のメモを受け取ります。原本は非公開で保管し、ファイルを作業用の `work/B1/reviewer.tsv` にコピーします。氏名やメールは公開しません。下記のコマンドはリポジトリ直下で実行します。

```bash
python3 -B next14/B1/test_agreement.py
mkdir -p work/B1
# ここで受領した reviewer.tsv を work/B1/ に置く
sha256sum work/B1/reviewer.tsv
python3 next14/B1/agreement.py --reviewer work/B1/reviewer.tsv \
  --out work/B1/validation.json
```

受領したハッシュと照合します。検査は48件すべてのパスが一致し、重複がなく、192セルすべてが 0 か 1 のときだけ成功します。欠落や形式違いがあれば、他の判定結果を知らせずに担当者に確認してください。担当者が差し替えた場合は新旧と理由を保存します。出力ファイルの上書きは拒否されるので、再検査は別名で行います。

## 3　3通りの一致度を計算する

受領した表を固定してから実行します。集計は Python 3 の標準ライブラリだけで動きます。

```bash
python3 next14/B1/agreement.py \
  --reviewer work/B1/reviewer.tsv \
  --historical measurements/labels/labels.csv \
  --audit measurements/audit/kemtls_r1r4.tsv \
  --out work/B1/agreement.json
python3 - <<'PY'
import json
from pathlib import Path
report = json.loads(Path('work/B1/agreement.json').read_text())
for name, r in report['comparisons'].items():
    print(name, r['agreed'], '/', r['decisions'], 'macro κ', r['macro_kappa'])
    print({k: row['kappa'] for k, row in r['per_rule'].items()})
    print(r['disagreements'])
PY
```

| 集計のキー | 読み方 |
|---|---|
| reviewer_vs_audit | 今回の独立判定と FAC 版監査ツールの一致。B1 の主要結果として報告します。 |
| reviewer_vs_historical | 今回の独立判定と旧版の補助付き判定の一致。判定根拠や補助手段の違いも考慮します。 |
| historical_vs_audit | 旧版の補助付き判定と FAC 版監査ツールの一致。表10を照合するための集計です。 |

各規則48件の一致率に加え、Cohen の κ を計算してから4規則を同じ重みで平均します。κ は観測一致率から偶然一致率を引き、1から偶然一致率を引いた値で割ります。偶然一致率が1の場合、その規則と4規則の平均を `null` とします。192件をまとめた一致率も別に表示します。集計の `counts_left_right` では、たとえば `10` はキーの左側だけが1とした数です。

## 4　根拠と限界を残す

- 旧版の `labels.csv` は判定補助を含みます。たとえば旧版の R1 の判定根拠には攻撃者規則と状態キャリアの関係が書かれています。FAC 版の監査はコメントも含めて語を探索します。同じ値でも判断過程が同じとは限りません。
- 不一致箇所を確認し、各説明を別ファイルに記録します。結果を揃えるために原表を変更しません。合議後の判定を出す場合は別集計にします。
- 原稿の6.2節、表10、限界の節に、新しい調査の実施日、判定者の独立性、資料、先行結果を見せなかった範囲、規則別・全体の一致と不一致箇所を記載します。旧調査の説明と新しい結果を分けます。
- 公開可能な回答表と集計、判定基準、ハッシュを `measurements/labels/B1/` などに分離して保存し、旧版 `labels.csv` を維持します。公開範囲と個人情報を確認してから反映してください。
