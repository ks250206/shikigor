# shikigor 0.4.0

- [Shiki の実行環境](docs/runtime.md) を追加。Igor 本体を使わず IPF の手続き、ITX の X 行、実験の Window 定義を対応する命令の範囲で実行できます。
- [実験ワークスペース](https://ks250206.github.io/shikigor/assets/lab.html) でパネルから Wave を再計算し、グラフ・表・レイアウトに反映できます。復元できない命令は診断を確認してください。
- CLI の run で結果を JSON と IBW に出力し、gui でデータを埋め込んだ単一 HTML を作成できます。
- [IFN・IHF](docs/notebook.md) の edit は文字数の変更と段落分割に対応します。固定長の検査が必要な場合は edit_fixed または --fixed に移行してください。変更した IHF は検索用の再コンパイルが必要です。

# shikigor 0.3.0

- IFN・IHF の段落索引、ルーラー、文字書式情報を解析し、原本保持、固定長編集、UTF-8 文書の新規作成に対応。ブラウザと CLI で検索・編集できます。
- ITX の /R、/O、フォルダ、Wave 操作、行内コメント、命令ごとの診断を追加。inspect は適用できないメタデータ命令も記録します。
- IBW の文字コードを項目別に読み書きし、0 行の多次元 Wave を保持。decode_with で従来の一括指定も可能です。
- EndMacro を認識し、ウィンドウの命令抽出と再作成手順の差し替えに対応。CLI の render は静的 HTML を生成します。native は明示的に信頼した文書を Igor Pro へ渡します。
- [Igor Pro 10.05 評価版と公式配布 652 件の検証記録](docs/restore.md) を掲載。Wine で一部操作時に異常終了する事例があります。

# shikigor 0.2.0

## 追加

- Wave の添字・座標による選択、転置、連結、形状変更、線形補間、加算、単位変換、注記と時刻の変換。
- Shiki NDArray、Tensor、DataFrame と jiku の変換。jiku はオプション。
- IBW のヘッダ読込、数値・注記の部分編集、PXP/PXT の索引、範囲読込、コピー。
- ITX の未解釈コマンドを残す inspect、IPF と再作成手順の静的解析。
- Python CLI。実験分解と再構築、抽出、検査、差分、救出、相対参照の収集、科学計算形式との数値変換、プロット。
- 日本語・英語ガイド、PXP ビューア、1D・2D・3D 表示、実験サンプル。

## 修正と検証

- ブラウザ変換の入力が Worker に渡らない問題を修正。ファイルのダウンロードを含む Chromium テストを追加。
- Shiki の OS 別テスト、Native・WASM・JS、独立した入出力実装、外部サンプル、乱数テストを CI に追加。

## 対応範囲

Igor Pro 本体での開閉は未検証です。ITX の全命令、任意のスクリプト実行、GUI 全体の復元、書式付きノートブックやヘルプのレイアウト編集には対応していません。WASI の位置指定読み込みには Shiki 側の対応が必要です。
