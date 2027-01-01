# API と検証範囲

## API 早見表

各モジュールを `import shikigor.ibw as ibw` のように読み込みます。変換と検証は失敗時に `Err(String)` を返します。バイト列は `Array[Int]` で、各要素は 0〜255 です。

| モジュール | 関数 | 成功時の値 |
| --- | --- | --- |
| wave | series(name, data)、axis(wave, d) | Wave、Axis（省略時は既定値） |
| wave | count(shape)、index(shape, coords)、width(kind) | 点数、一次元添字、数値 1 成分のバイト数 |
| wave | validate(wave) | Unit。形状、型、点数、整数範囲を確認 |
| ibw | decode(raw)、encode(wave) | Wave、バイト列 |
| ibw | encode_order(wave, big)、encode_legacy(wave, version, big) | バイト列 |
| itx | decode(text)、encode(waves) | Wave 配列、文字列 |
| packed | decode(raw)、decode_order(raw, big)、encode(archive) | Archive またはバイト列 |
| packed | waves(archive)、folder(name, big)、wave_record(wave, big) | Entry 配列または Record |
| variables | decode(raw, big)、encode(table, big) | Table、バイト列 |
| runtime | init、execute、run、restore、exchange、budget | [Session と実行結果](runtime.md) |
| notebook | decode、create、edit、load、save、text、topics | Book、本文、見出しの段落番号など |
| procedure | parse、scripts、windows、replace_script | Source、Window 配列、編集後の Archive など |
| document | decode(raw, encoding)、encode(text, encoding) | 文字列、バイト列 |

IBW の decode、encode_order、encode_legacy、packed の waves、variables の decode と encode には、末尾に `_with` を付け、最後の引数に[文字コード](text.md)を追加する版があります。

ファイル用には ibw、itx、packed の `load(path)` と `save(path, value)`、document の `load(path, encoding)` と `save(path, text, encoding)` を使います。いずれも非同期で Async、FileSystem の効果とファイルポリシーが必要です。既存ファイルの上書きはしません。

## 読めないとき

| 症状 | 確認すること |
| --- | --- |
| checksum mismatch | ヘッダの破損や形式を確認。チェックサムは全データの完全性を保証しません |
| invalid UTF-8 | 保存元の文字コードを指定して再読込 |
| wrong ITX field count | 次元の積、Wave 数、複素数の実部・虚部を確認 |
| unsupported X command | itx.inspect で該当行とエラーを確認 |
| invalid packed record length | バイト順とファイルの欠落を確認 |
| already exists | 保存先を未使用の名前に変更 |

ファイル全体をメモリに展開します。巨大な実験では必要メモリがファイルサイズを大きく超えます。文字列変換は Shiki 標準ライブラリのサイズ制限にも従います。[IFN・IHF の編集](notebook.md) と [HTML 復元・Igor 連携](restore.md) の範囲も確認してください。

## 動作検証

[Shiki 0.14.3](https://github.com/ks250206/shiki-lang/releases/tag/v0.14.3) の Linux x86_64 で検証しています。[Igor Pro 10.05 と公式配布サンプル 652 件での検証](restore.md) も実施しました。

~~~sh
shiki test --frontend stage0
python -m pip install igor2==0.5.17 igorwriter==0.7.1 numpy==2.3.5
python tests/interop.py
shiki build examples/web --target js --frontend stage0 -o docs/assets/shiki.mjs
node tests/web.mjs
~~~

- Shiki のテストではバイト順、型、軸、境界値、文字コード、破損データの拒否を確認します。
- Python のテストでは [igor2](https://github.com/AFM-analysis/igor2) で shikigor の出力した IBW と PXP を読み戻し、[igorwriter](https://pypi.org/project/igorwriter/) が出力した IBW と ITX の配列順を比較します。
- [CI](https://github.com/ks250206/shikigor/actions) では [igor2 の外部サンプル](https://github.com/AFM-analysis/igor2/tree/3221bf014fa95790231f4843db37e85304ac437c/tests/data) も利用します。WaveMetrics TN003 由来のデータ、Igor Pro 5 の実験例、Igor Pro 8 の長い名前、PXT などを含みます。手元ではこのディレクトリを環境変数 IGOR_FIXTURES に指定して Python テストを実行できます。
- ブラウザ用の JavaScript は同じ Shiki コードからビルドし、掲載した IBW と ITX の相互変換結果を照合します。

本ガイドは shikigor プロジェクトの公式ガイドです。Igor Pro は WaveMetrics の製品です。

## 0.4 の追加テスト

- tests/runtime.shiki で分岐、反復、数式、Wave 操作、ITX 命令の実行順、実行上限を検査します。
- tests/targets.py で検査用 IPF とデモを Interpreter、Native、WASM から実行します。tests/web.mjs は JS 版の全 201 点を数式と比較します。
- tests/pages.py ではコールバック前後の表とグラフ、再作成したレイアウト、追加コマンド、単一 HTML のオフライン操作、ノートブックの連続編集を Chromium で確認します。

## 0.2 の追加テスト

- [OS 別テスト](https://github.com/ks250206/shikigor/actions/workflows/platforms.yml) は macOS arm64 と Windows x86_64、Pages ジョブは Linux x86_64 が対象です。
- tests/targets.py では Interpreter・Native の PXP 部分読み込みと、WASM の通常入出力を実行します。生成物をサンプルの IBW と照合します。
- tests/cli.py はランダムに選んだ 60 通りの型と形状で数値 Wave の往復とチェックサム異常を検証します。tests/pages.py は Chromium で実際に変換、抽出、ダウンロードを操作します。
- Shiki 本体に [U64 のバイト変換](https://github.com/ks250206/shiki-lang/issues/1230) と [WASI の位置指定読み込み](https://github.com/ks250206/shiki-lang/issues/1231) を提案しました。

### Igor Pro での確認用ファイル

[検査用プロシージャ](samples/check.ipf) は Igor Pro 10.05 で確認しました。新しい実験に [current.ibw](samples/current.ibw) を読み込み、プロシージャを追加して `ShikigorCheck(current)` を実行する想定です。別の新規実験で [current.itx](samples/current.itx) にも同じ検査を行います。検査項目は形状、スケール、単位、ラベル、6 点の値です。再保存した IBW の値とメタデータは shikigor で再度確認してください。
