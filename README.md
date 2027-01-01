# shikigor 0.4.0

[Shiki（式）](https://github.com/ks250206/shiki-lang) で Igor Pro の Wave と実験ファイルを読み書きするライブラリ。Shiki 本体の入出力に Python や Igor Pro は不要です。大規模データ用の追加 CLI は Python で動きます。

**[マクロ実行とGUI復元](https://ks250206.github.io/shikigor/assets/lab.html)** · **[公式ガイド](https://ks250206.github.io/shikigor/)** · [ブラウザで IBW ⇄ ITX](https://ks250206.github.io/shikigor/convert/) · [Wave ビューア](https://ks250206.github.io/shikigor/viewer/) · [English](https://ks250206.github.io/shikigor/en/) · [API と制約](docs/reference.md)

| モジュール | 対象 |
| --- | --- |
| [wave / ibw](docs/binary.md) | IBW v1・2・3・5・7、両バイト順、最大4次元、実数・整数・複素数・テキスト |
| [itx](docs/text.md) | Igor Text の複数 Wave、軸、単位、ラベル、注記、依存式 |
| [packed / variables](docs/packed.md) | PXP・PXT のレコード、フォルダ、Wave、変数表。未知のレコードを保存 |
| [document](docs/text.md) | IPF などのプレーンテキスト。UTF-8、Shift_JIS、Windows-1252、Latin-1、MacRoman |
| [runtime](docs/runtime.md) | Igor 本体を使わずに IPF、ITX の X 行、PXP のウィンドウ定義を実行 |
| [notebook](docs/notebook.md) | IFN・IHF の読込、可変長・複数行編集、本文と見出しの新規作成 |

## 0.4.0 の機能

- [Igor なしで IPF を試す](https://ks250206.github.io/shikigor/assets/lab.html)。Gain +1 で Wave を再計算し、グラフと表に反映
- リリースの lab.html は単一ファイルで動作。CLI の run は計算結果を JSON と IBW に保存し、gui は入力を埋め込んだ HTML を作成
- [対応命令と実行制限](docs/runtime.md)。未対応の命令はエラーまたは復元時の診断として表示

- [ブラウザで IFN・IHF を検索・編集](https://ks250206.github.io/shikigor/notebook/)
- [実験ウィンドウを HTML に復元](docs/restore.md)。グラフ、表、レイアウト、パネルと対応するコールバックをブラウザで操作
- IBW の項目別文字コード、ITX の上書き、フォルダ移動、Wave の複製や名前変更

- [Wave 操作](docs/analysis.md) と Tensor、DataFrame、NDArray、jiku の連携
- [ヘッダと範囲の読み込み](docs/large.md)、IBW の未知領域を保持する部分編集
- [実験の分解と再構築](docs/packed.md)、IPF とウィンドウ再作成手順の静的解析
- [追加 CLI](docs/large.md) で CSV、TSV、NPY、HDF5、NetCDF との数値変換
- [変更履歴](CHANGELOG.md)

## 試す

[Shiki CLI 0.14.3](https://github.com/ks250206/shiki-lang/releases/tag/v0.14.3) を PATH に置きます。

~~~sh
git clone https://github.com/ks250206/shikigor.git
cd shikigor/examples/exchange
shiki run . --frontend stage0 --policy policy.json
~~~

[実行例](examples/exchange/src/main.shiki) は current.ibw を作成して読み戻し、current.itx と run.pxp を作ります。同名ファイルは上書きしません。利用側では隣にクローンして shiki add shikigor --path ../shikigor で追加します。

[Igor Pro 10.05 評価版での検証結果と制約](docs/restore.md) を公開しています。Wine では一部操作で異常終了を確認しました。v0.4 の独立実行環境は Igor の命令と描画の一部に対応します。原本を保存してコピーを使ってください。[テスト手順](docs/reference.md) · [MIT ライセンス](LICENSE)
