# shikigor 0.2.0

[Shiki（式）](https://github.com/ks250206/shiki-lang) で Igor Pro の Wave と実験ファイルを読み書きするライブラリ。Shiki 本体の入出力に Python や Igor Pro は不要です。大規模データ用の追加 CLI は Python で動きます。

**[公式ガイド](https://ks250206.github.io/shikigor/)** · [ブラウザで IBW ⇄ ITX](https://ks250206.github.io/shikigor/convert/) · [Wave ビューア](https://ks250206.github.io/shikigor/viewer/) · [English](https://ks250206.github.io/shikigor/en/) · [API と制約](docs/reference.md)

| モジュール | 対象 |
| --- | --- |
| [wave / ibw](docs/binary.md) | IBW v1・2・3・5・7、両バイト順、最大4次元、実数・整数・複素数・テキスト |
| [itx](docs/text.md) | Igor Text の複数 Wave、軸、単位、ラベル、注記、依存式 |
| [packed / variables](docs/packed.md) | PXP・PXT のレコード、フォルダ、Wave、変数表。未知のレコードを保存 |
| [document](docs/text.md) | IPF などのプレーンテキスト。UTF-8、Shift_JIS、Windows-1252、Latin-1 |

## 0.2.0 の機能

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

PXP・PXT はレコード単位の対応です。グラフの復元、プロシージャや数式の実行には対応していません。Igor Pro 本体での動作は未確認です。[検証手順](docs/reference.md) と [MIT ライセンス](LICENSE) を参照してください。
