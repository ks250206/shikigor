# Shiki で Igor Pro のデータを扱う

**shikigor** は、Igor Pro のデータ配列である Wave を、Shiki の配列と軸情報に変換します。1 本の時系列から、実験ファイルにまとめた複数の測定まで扱えます。

[マクロと GUI を試す](assets/lab.html){ .md-button .md-button--primary } [Wave ビューア](viewer.md){ .md-button } [IBW ⇄ ITX](convert.md){ .md-button }

[v0.4 の実行手順](runtime.md) · [IFN・IHF を編集](notebook.md) · [ウィンドウ復元と検証結果](restore.md) · [English guide](en.md) · [解析チュートリアル](analysis.md) · [大規模ファイルと CLI](large.md)

## 3 形式で同じデータを見る

0.25 秒ごとに電流を 2 系列測定した例です。時刻は行番号と軸情報から計算します。

| 時刻 (s) | A (mA) | B (mA) |
| ---: | ---: | ---: |
| −1.00 | 1 | −1 |
| −0.75 | 2 | −2 |
| −0.50 | 3 | −3 |

[単体の Wave（IBW）](samples/current.ibw) · [行ごとの数値（ITX）](samples/current.itx) · [run フォルダを含むレコード例（PXP）](samples/run.pxp)

## 最初の実行

[Shiki CLI 0.14.3](https://github.com/ks250206/shiki-lang/releases/tag/v0.14.3) をインストールして次を実行します。Python と Igor Pro は不要です。

~~~sh
git clone https://github.com/ks250206/shikigor.git
cd shikigor/examples/exchange
shiki run . --frontend stage0 --policy policy.json
~~~

カレントディレクトリに上の 3 ファイルができます。付属のポリシーは読み取りと新規作成を許可します。再実行の際は既存の出力を別名で保管してください。

## 自分のプロジェクトに組み込む

プロジェクトの隣にリポジトリを置き、プロジェクトのルートで実行します。

~~~sh
shiki add shikigor --path ../shikigor
~~~

次のコードは 3 点の Wave を作り、メモリ上で IBW に変換して読み戻します。ファイルの権限は不要です。

~~~text
import shikigor.wave as w
import shikigor.ibw as ibw

fn main() -> Result[Unit, String] {
  let x = w.series("voltage", [1.2, 1.5, 1.3])
  let data = ibw.encode(x)?
  let y = ibw.decode(data)?
  if y.real != x.real { return Err("round trip failed") }
  Ok(())
}
~~~

## 目的から探す

- [測定値に物理単位を付ける、配列の順序を確認する](binary.md)
- [ITX の複数列や Shift_JIS の IPF を読む](text.md)
- [PXP のフォルダから Wave を抽出し、変数を調べる](packed.md)
- [対応範囲、データ損失の可能性、検証手順を確認する](reference.md)
