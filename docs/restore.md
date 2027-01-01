# ウィンドウ復元と Igor 連携

[Igor Pro 10.05 で作成した実験](samples/session.pxp) には同じ電流データを使うグラフと表、両方を配置したレイアウトが入っています。[HTML の復元例を見る](https://ks250206.github.io/shikigor/samples/session.html)

## Igor を使わずに操作する

[実験ワークスペース](assets/lab.html) で「電流測定の実験」を選ぶと、Graph0、Table0、Layout0 の 3 ウィンドウを操作できます。表示後、コマンド欄で `signal[2][1]=-6` を実行し、表とグラフの変化を確認してください。元の PXP は変更しません。[操作方法と対応範囲](runtime.md)

## 静的な HTML を作る

~~~sh
python -m pip install '.[science]'
shikigor info docs/samples/session.pxp
shikigor render docs/samples/session.pxp session.html
shikigor unpack docs/samples/session.pxp parts
shikigor pack parts rebuilt.pxp
~~~

HTML では Display、AppendToGraph、AppendImage、Edit、AppendToTable、Label、SetAxis、Legend、AppendLayoutObject の一部を解釈します。対応する数値 Wave を実験内から探し、行列の列指定、横軸 Wave、軸の原点と刻み、レイアウトの配置矩形を使います。旧式の Layout と Append、パネルのボタンやチェックボックス、図形や文字の一部も静的に表示します。外部ファイルの探索やマクロの実行は行いません。

CLI はウィンドウ単位で描画の成否と注意点を返します。一部だけ描画できた場合も rendered が true になります。HTML の末尾で元の再作成手順とプロシージャを確認できます。表示上限は線が 2 万点、画像が各辺 1,024 点、表が Wave ごとに 500 行 32 列です。特殊な書式、複数座標系、拡張命令や外部参照などは再現できません。パネルの操作と制御フローには [独立実行環境](runtime.md) を使います。

Shiki では `procedure.scripts(archive, "utf-8")` の各 Source を `procedure.windows(source)` に渡すと、種類、名前、行番号付きの命令列を取得できます。`procedure.replace_script(archive,index,text,"utf-8")` は有効な再作成手順またはプロシージャのレコードを置換します。ほかのレコードの参照関係は変えません。

## Igor Pro を使う

ITX の X 行は Igor の任意のコマンドやユーザー手続きを呼べます。PXP の再作成手順や IPF のコンパイルにも副作用があり得ます。**内容と参照先を確認した信頼できるファイルだけ**を、作業中の実験を保存したうえで開いてください。

~~~powershell
shikigor native .\rebuilt.pxp --app 'C:\Program Files\WaveMetrics\Igor Pro 10 Folder\IgorBinaries_x64\Igor64.exe' --trust
~~~

macOS は --app に実際の .app のパスを指定します。Wine はファイルの絶対パスを Windows 形式に変換して Igor に渡す起動スクリプトを指定できます。出力の pid はプロセスの起動を示します。復元結果と実行時エラーは Igor で確認します。独自の手続きや XOP、データファイルは元の環境と同様に用意します。実験の自動実行やファイルへの自動上書きを shikigor から指示することはありません。

## Igor Pro 10.05 で確認した範囲

Linux x86_64 の一時 Wine 環境で Windows 64 bit 評価版 Build 30387 を使用しました。手動の製品試験と、CI で実行するライブラリの自動テストを区別しています。

| 試験 | 結果 |
| --- | --- |
| [IBW](samples/current.ibw) と [ITX](samples/current.itx) をそれぞれ LoadWave で読み込み | [検査用 IPF](samples/check.ipf) の ShikigorCheck(current) が両方で成功。3 × 2、6 点、単位、軸、列ラベルと日本語注記の表示を確認 |
| [lab.pxp](samples/lab.pxp) を開き別名で保存 | 3 Wave のパスと形状を照合。256 + 1,920 + 11,520 点がすべて一致 |
| session.pxp を分解、再構築して新規プロセスで開く | 29 レコードがバイト一致。グラフと表を配置した Layout0 を確認 |
| [log.ifn](samples/log.ifn) を Shiki で編集 | Reading: 12 から Reading: 25 への変更を Igor で確認 |
| Shiki から生成した [guide.ihf](samples/guide.ihf) | Igor で 2 トピックをコンパイルし、日本語を含む本文を表示。コンパイル済みのファイルも再起動後に表示 |

**Wine 使用時の注意**　子ウィンドウ最大化中のヘルプコンパイル直後と、開いている実験を切り替えるときに Igor の異常終了が発生しました。原因は特定できていません。通常サイズでのコンパイルと、新規起動での復元に成功しています。作業中のファイルを保存し、コピーと新しいプロセスを使ってください。Windows と macOS の実機上でこの現象の有無は確認していません。

## 公式配布サンプルでの回帰試験

WaveMetrics の [Igor Pro 9.05 Mac 版](https://www.wavemetrics.net/Downloads/Mac/Igor9.dmg) の展開済みフォルダを使いました。配布物はリポジトリに含めていません。取得時のディスクイメージの SHA-256 は `70b75eb098c24d03dedbfbb1389b025378acd980848f2a4ec2cb281ba231e66d` です。

~~~sh
python tests/corpus.py "/path/to/Igor Pro 9 Folder"
~~~

- IBW 254 件のヘッダ、長さ、型、形状、チェックサムを検証しました。
- PXP 256 件を分解、再構築し、すべて原本とバイト単位で照合しました。バイナリの構造試験は名前を Latin-1 で読んでいます。
- IFN 20 件、IHF 122 件で段落 110,644 件と文字書式のラン 121,591 件を検査しました。Shiki Native でも 142 件の段落の読み込みを確認しました。

これらは構造と原本保持の試験です。すべての文書の文字コード、埋め込み画像、リンクの動作、見た目の一致を保証するものではありません。


### 静的プレビューで表示できた範囲

`tests/corpus.py` の末尾に `--render` を付けると、PXP 内の再作成手順とプロシージャから抽出した Window 宣言も集計します。256 件の実験で、次の宣言から少なくとも 1 要素を表示できました。

| 種類 | 一部以上を表示 | 宣言数 |
| --- | ---: | ---: |
| Graph | 256 | 343 |
| Table | 21 | 35 |
| Layout | 17 | 26 |
| Panel | 105 | 109 |

別途、種類を判定できなかった宣言が 64 件ありました。数値 Wave が外部にある場合、処理中に初めて作られる場合、動的な参照や非対応の描画命令の場合などは、ソースから内容を確認します。
