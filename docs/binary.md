# Wave と IBW

## 配列と軸

Wave には名前と形状を指定します。形状は行、列、層、チャンクの順で 1〜4 次元です。空の Wave は `[0]` とします。数値の例は [実行可能なサンプル](https://github.com/ks250206/shikigor/blob/main/examples/exchange/src/main.shiki) にもあります。

~~~text
import shikigor.wave as w
import shikigor.ibw as ibw

async fn main() -> Result[Unit, String] effects { Async, FileSystem } {
  let x = w.Wave {
    name: "current", shape: [3, 2], unit: "mA",
    real: [1.0, 2.0, 3.0, -1.0, -2.0, -3.0],
    axes: [
      w.Axis { origin: -1.0, step: 0.25, unit: "s", .. },
      w.Axis { labels: ["run", "A", "B"], .. }
    ], ..
  }
  let i = w.index(x.shape, [1, 1])?
  if x.real[i] != -2.0 { return Err("unexpected sample") }
  await ibw.save("current.ibw", x)
}
~~~

行が最も速く変化します。2 次元の位置は `行 + 行数 × 列` なので、上の例の 2 行 2 列目は添字 4 です。添字はすべて 0 始まりです。

- 軸の座標は `origin + step × 添字`。軸を省略すると原点 0、間隔 1 になります。
- `labels[0]` は軸全体、以降は個々の点のラベルです。個別ラベルだけを付ける場合、先頭に空文字を入れます。IBW では各ラベルは最大 31 バイトです。
- `unit` は値の単位、`axes[d].unit` は座標の単位です。4 バイト以上の単位は拡張領域に保存します。
- `note` は注記、`formula` は依存式です。`created` と `modified` は Igor の 1904 年起点の秒数をそのまま保持します。`scaled` が真なら `top` と `bottom` はフルスケール値です。

## データ型の選択

`kind` は Igor の型番号です。標準は 4 です。各配列の要素数を形状の積に揃え、使用しない配列は空にします。

| kind | 型 | 配列 | ITX |
| --- | --- | --- | --- |
| 0 | テキスト | text | /T |
| 2, 4 | 単精度、倍精度 | real | /S, /D |
| 8, 16, 32 | 符号付き 8, 16, 32 ビット | real | /B, /W, /I |
| 72, 80, 96 | 符号なし 8, 16, 32 ビット | real | /U と上記の組み合わせ |
| 128 | 符号付き 64 ビット | signed | /L |
| 192 | 符号なし 64 ビット | unsigned | /U/L |

64 ビット整数とテキストを除き、型番号に 1 を加えると複素数です。実部を `real`、虚部を `imag` に渡します。例えば倍精度複素数は 5 です。整数への小数や範囲外の値はエラーです。単精度の IBW は保存時に丸められます。

~~~text
let z = w.Wave { name: "Z", kind: 5, shape: [2],
  real: [2.0, 1.5], imag: [-1.0, -0.2], .. }
let names = w.Wave { name: "id", kind: 0, shape: [2],
  text: ["試料 A", "試料 B"], .. }
~~~

## ファイルの世代

| バージョン | 読み書きの範囲 |
| --- | --- |
| 1 | 1 次元数値。注記・式なし |
| 2 | 上記と注記 |
| 3 | 上記と依存式。実データのない依存 Wave も読み出せます |
| 5 | 最大 4 次元、テキスト、拡張単位、ラベル、時刻 |
| 7 | v5 の構造に長い Wave 名を格納する形式 |

`ibw.encode(x)` はリトルエンディアンで、名前が 31 バイト以内なら v5、32〜255 バイトなら v7 を選びます。`ibw.encode_order(x, true)` はビッグエンディアンです。読み込み時は自動判定します。

旧形式は `ibw.encode_legacy(x, 2, false)` のように指定します。名前は最大 19 バイト、単位は最大 3 バイト、ラベルと 64 ビット整数は非対応です。v3 の依存 Wave で点数が正なのにデータが空の場合、式を評価せずに形状と式を返します。この状態は v3 にのみ再出力できます。

## 一部を変えて別名で保存

~~~text
let x = (await ibw.load("input.ibw"))?
let y = w.Wave { note: "校正後", ..x }
await ibw.save("output.ibw", y)
~~~

IBW の再出力はデータモデルからヘッダとチェックサムを作り直します。未解釈の拡張領域、古い画像、内部ポインタ、末尾のバイトは保持しません。完全な原本は別途保管してください。

## 拡張情報を保持して編集する

元の IBW バイト列を持っている場合は、部分編集を使うと未知の領域も残ります。

~~~text
let raw = ibw.encode(w.series("sensor", [1.0, 2.0]))?
let annotated = ibw.replace_note(raw, "run=12", "utf-8")?
let changed = ibw.replace_values(annotated, w.series("sensor", [1.1, 2.1]))?
~~~

replace_note は v2・3・5・7 の注記、長さ、チェックサムを更新します。replace_values は同じ型・形状の数値領域を置き換えます。渡した Wave の名前や注記は反映しません。旧形式ではチェックサムも更新します。元の依存式も残るため、再計算で点の値が変わる可能性があります。構造や文字コードが既知のファイルに使用してください。
