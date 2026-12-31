# Wave 操作と科学計算

## 減衰振動から時間範囲を切り出す

[合成データ lab.pxp](samples/lab.pxp) の Measurements フォルダには、1 次元の transient、2 次元の field、3 次元の volume が入っています。[ビューア](viewer.md) で比較できます。試料を実測したデータではありません。

次の例では transient のサンプル間隔を 0.01 秒と設定し、0.25〜0.75 秒を取り出して mV に換算します。元データの時刻を模擬するために付ける軸です。

~~~text
import shikigor.packed as p
import shikigor.wave as w
import shikigor.ops as o
import shikigor.ibw as ibw

async fn main() -> Result[Unit, String] effects { Async, FileSystem } {
  let archive = (await p.load("lab.pxp"))?
  let items = p.waves(archive)?
  for e in items {
    if e.value.name == "transient" {
      let axis = w.Axis { step: 0.01, unit: "s", .. }
      let series = w.Wave { axes: [axis], unit: "V", ..e.value }
      let interval = o.select(series, 0, 0.25, 0.75)?
      let mv = o.convert(interval, "mV")?
      return await ibw.save("interval.ibw", mv)
    }
  }
  Err("missing transient")
}
~~~

## ops の使い分け

| 関数 | 規則 |
| --- | --- |
| coordinates(x,d) | 軸 d の全座標を物理値で取得 |
| slice(x,d,start,stop,step) | 整数添字。開始を含み終了を含まない、正の間隔。原点・刻み・ラベルを更新 |
| select(x,d,low,high) | 物理値。両端を含む。降順の軸でも格納順を保持 |
| interpolate(x,at) | 実数 1 次元の線形補間。範囲外はエラー |
| transpose(x,order) | 軸の並べ替え。例 [1,0] は行と列を交換 |
| reshape(x,shape) | 格納順を維持。形状変更時に軸を初期化 |
| concat(x,y,d) | 軸 d に沿ってつなぐ。同一原点は続きとして扱い、ほかの軸は一致が必要 |
| add(x,y) | 同じ形状・単位・軸を持つ実数 Wave の点ごとの和 |
| convert(x,unit) | std.units による値の単位換算。加算と同じく倍精度で返す |
| notes(text) | 改行またはセミコロン区切りの key=value や key:value を Map に変換。同一キーは最終値 |
| unix_seconds(igor)、igor_seconds(unix) | 1904 年と 1970 年の起点差を換算。タイムゾーン補正なし |

変形したデータでは依存式を消します。空区間はエラーです。補間、加算、単位変換、下記のブリッジではテキスト、複素数、64 ビット整数を暗黙変換しません。

## Tensor・DataFrame・NDArray

`import shikigor.bridge as b` を使います。Igor の行が先に変化する配列と、最後の軸が先に変化する行優先配列の間で並びを変換します。

~~~text
let x = w.Wave { name: "A", shape: [2,3],
  real: [1.0,2.0,3.0,4.0,5.0,6.0], .. }
let like = Tensor[F64,2,3](x.real)
let t = b.tensor(x, like)?
let y = b.from_tensor("B", t)?
let frame = b.frame([w.series("signal", y.real)])?
let series = b.column(frame, "signal")?
~~~

Tensor は 2 次元で like の型と形状に合わせます。動的な次元は `ndarray(x)` と `from_ndarray(name,a)` を使います。frame は 1 次元 Wave の配列を浮動小数点列にし、column は欠測を NaN にします。軸や注記は別に保持してください。

## jiku の座標と連携

[オプションパッケージ](https://github.com/ks250206/shikigor/tree/main/integrations/jiku) の動作を確認します。jiku のリビジョンは固定しています。

~~~sh
cd integrations/jiku
shiki lock
shiki test --frontend stage0
~~~

`import shikigor_jiku as j` として `j.array(x, ["time", "channel"])` で座標と単位を jiku.DataArray へ渡します。`j.wave("out", a)` で等間隔の数値軸から戻せます。不等間隔、欠損あり、文字列ラベル軸の場合は事前に整形してください。点が 1 つの軸の刻みは 1 にします。jiku 側の制約も適用されます。
