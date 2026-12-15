# Kromoss Artist Trainer

**日本語** · [English guide](README.en.md)

自分の絵柄を学習して、ComfyUI で `@my_style` のように名前で呼び出せる Windows 用ツールです。1 フォルダにつき 1 絵柄を学習し、あとから複数の絵柄を 1 ファイルにまとめられます。Kromoss v3、Qwen3.5、VAE の重みは固定し、絵柄ごとに 4,096 個の数値だけを更新します。

[サンプルを試す](#学習せずにサンプルを試す) · [ComfyUI ワークフロー](workflows/README.md) · [Windows に導入](#windows-に導入する) · [モデルの準備](#モデルを選ぶ) · [初めての学習](#まずは画像数枚で試す) · [書き出し](#comfyui-に追加) · [困ったとき](#困ったとき)

**本ツールは、kohya さんの [sd-scripts v0.13.1](https://github.com/kohya-ss/sd-scripts/tree/v0.13.1) を Python ライブラリとして直接利用します。** デスクトップ GUI と絵柄ベクトルの学習ループは本ツール独自の実装です。`install.bat` で sd-scripts と専用の Python 環境をセットアップできます。

> **kohya さんと sd-scripts の開発に参加されている皆さんへ**
>
> MOSS-Image のモデル読み込み、Qwen による説明文の処理、VAE による画像の変換、プレビュー生成に [sd-scripts](https://github.com/kohya-ss/sd-scripts) を活用しています。これらの仕組みを公開し、開発を続けてくださっているおかげで、絵柄を学習するツールを作ることができました。ありがとうございます。

[Clybius さんの X 投稿](https://x.com/Clybius/status/2132329883338699249) で、[Lode さんの埋め込みベクトル方式](https://huggingface.co/lodestones/kromoss-artist-embeddings) を使って MOSS-Image で複数の絵柄を学習できると知ったことが、開発のきっかけです。情報を共有してくださったお二人に感謝します。

開発中の独立したプロジェクトです。配布版を新規インストールした環境で、学習完了から ComfyUI での生成までの一連の動作は未検証です。

## `@ooo` の生成例

| OFF · 絵柄なし | ON · `@ooo` |
| :---: | :---: |
| [![灯台とランタン、OOO なし](samples/images/lighthouse-off.png)](samples/images/lighthouse-off.png) | [![灯台とランタン、OOO あり](samples/images/lighthouse-on.png)](samples/images/lighthouse-on.png) |
| [![リボンの少女、OOO なし](samples/images/ribbon-off.png)](samples/images/ribbon-off.png) | [![リボンの少女、OOO あり](samples/images/ribbon-on.png)](samples/images/ribbon-on.png) |

各行の左右でプロンプトとシードを揃えています。画像をクリックすると原寸で開けます。[比較時の設定と絵柄ファイルの違い](samples/README.md#comparison) も確認できます。

### RTX 5090 での学習例

| 学習画像 | 解像度の目安 | 更新回数 | 完了時の速度 | ピークメモリ |
| --- | --- | --- | --- | --- |
| 578 枚・1 絵柄 | 512 | 20,000 回 | **2.91 枚/秒** | **10.1 GiB** |

作者の環境で同時処理 1 枚、勾配チェックポイントをオンにしたときの記録です。速度は完了直前の移動平均で、初回キャッシュの作成時間は含みません。画面の「最大 VRAM」はこの学習プロセスで PyTorch が割り当てたテンソルのピークです。ドライバーや他のアプリもメモリを使用するため、必要な GPU 容量には余裕を見てください。

![RTX 5090 で OOO の学習が 20,000 回まで完了した画面。Loss 0.40910、2.91 枚/秒、最大 VRAM 表示 10.1 GB](docs/images/monitor.png)

画面右の小さなプレビューは 7,054 回時点のものです。上の比較画像には 20,000 回時点の重みを使っています。

## 学習せずにサンプルを試す

すでに ComfyUI で Kromoss v3 を使える方は、トレーナーをインストールせずに試せます。追加の絵柄 LoRA や公式の絵柄テーブルも不要です。

**[OOO-s020000.safetensors をダウンロード](https://github.com/oron1208/KromossArtistTrainer/raw/refs/heads/main/samples/OOO-s020000.safetensors)**　16,968 バイト · [サンプルの詳細](samples/README.md)

| ComfyUI ワークフロー | 使い分け |
| --- | --- |
| [50 ステップ版 JSON](workflows/Kromoss_v3_OOO_50step.json) | **初めての方はこちら。** 灯台の作例の設定で、高速化 LoRA は不要です。 |
| [8 ステップ版 JSON](workflows/Kromoss_v3_OOO_8step.json) | 高速生成用。別途 DMD LoRA 46000 が必要です。 |

[必要なモデルと配置先・JSON の開き方](workflows/README.md) をまとめました。どちらの生成用ワークフローも `flux2-vae_small.safetensors` を選択しています。学習用 VAE の初期値とはファイル名が異なります。

1. ZIP を展開した方は `samples` 内の同じファイルを使えます。`ComfyUI/models/embeddings/` に置きます。
2. 専用ノードがない場合は [Kromoss Artist Embeddings](https://huggingface.co/lodestones/kromoss-artist-embeddings/tree/main) から `kromoss_artist_embeddings.zip` を取得して `ComfyUI/custom_nodes/` に展開します。`custom_nodes/kromoss_artist_embeddings/__init__.py` があることを確認し、ComfyUI を再起動してブラウザを再読み込みします。
3. ZIP の `workflows` フォルダから 50 ステップ版の JSON を ComfyUI のキャンバスにドラッグします。緑の **CLIP Text Encode (Kromoss Artists)** で `OOO-s020000.safetensors`、下段の **`@ooo`**、強度 `1.0` を確認して実行します。
4. 「認識された絵柄」に `@ooo` が表示されます。シードを固定して下段だけ空にすると OFF と比較できます。上段は描きたい内容を入力する欄です。

サンプルは作者が 578 枚、解像度の目安 512、20,000 回の更新で学習した 1 絵柄です。学習画像や再開用の状態は含みません。

## Windows に導入する

### 1. 最初に用意するもの

- **Windows 64 ビットと NVIDIA GPU**。学習にはネイティブ BF16 対応 GPU と、[PyTorch の CUDA 12.8 版](https://pytorch.org/get-started/previous-versions/#v2110) に対応するドライバーを使います。
- **[Git for Windows](https://gitforwindows.org/)**。ZIP 版でも sd-scripts の取得に使います。
- **[Python 3.11 の Windows installer (64-bit)](https://www.python.org/downloads/release/python-3119/)**。インストール時に「Tcl/Tk and IDLE」を含め、Python Launcher（`py`）を入れるか「Add python.exe to PATH」にチェックします。

### 2. ZIP を展開して起動する

1. **[本体の ZIP をダウンロード](https://github.com/oron1208/KromossArtistTrainer/archive/refs/heads/main.zip)** して、右クリック →「すべて展開」を選びます。ZIP の中から直接起動しないでください。
2. `install.bat` が入っているフォルダを、書き込みできる場所に置きます。例は `D:\AI\KAT` です。インストール後はフォルダを移動しないでください。
3. **`install.bat` をダブルクリック**します。初回は数 GB のダウンロードがあるので、黒い画面を閉じずに `Setup complete` が出るまで待ちます。
4. **`start.bat` をダブルクリック**すると日本語の画面が開きます。次回からはこれだけで起動できます。

| ファイル | 使うタイミング | 処理内容 |
| --- | --- | --- |
| `install.bat` | 初回、依存パッケージの変更時 | 専用の `.venv` と `sd-scripts`、PyTorch、Pillow などを用意します。トークナイザーが見つからなければ Hugging Face から取得します。 |
| `start.bat` | 通常の起動 | 学習・書き出し用の GUI を開きます。起動だけでは学習は始まりません。 |
| `update.bat` | 本体の更新 | 学習を終了して GUI を閉じてから実行します。`Y` で更新、`N` でキャンセルします。 |
| `Check_CPU.cmd` | 任意の動作確認 | 実モデルや GPU を使わず、疑似入力で処理を確認します。 |

**大きなモデル 3 点と ComfyUI のカスタムノードは別途用意します。** パッケージはトレーナー直下の専用環境に入ります。すでに sd-scripts v0.13.1 と必要なパッケージを導入済みの方は、[既存環境を使う場合](#既存環境を使う場合) を参照してください。

## モデルを選ぶ

左の **「03 モデル」→「参照」** から次の 3 ファイルを選びます。すでに持っているものは再ダウンロード不要です。トレーナーと ComfyUI が同じ親フォルダにある場合、初期値は次の場所です。

| 項目 | ファイルと配布元 | ComfyUI 内のフォルダ |
| --- | --- | --- |
| DiT | [kromoss_bf16_OPD-priming.safetensors](https://huggingface.co/lodestones/Kromoss/tree/main/diffusion_models) | `models/diffusion_models` |
| Qwen3.5 | [qwen3.5_9b_int8_convrot.safetensors](https://huggingface.co/Comfy-Org/MOSS-Image/blob/main/text_encoders/qwen3.5_9b_int8_convrot.safetensors) | `models/text_encoders` |
| FLUX.2 VAE | [flux2-vae.safetensors](https://huggingface.co/Comfy-Org/MOSS-Image/blob/main/vae/flux2-vae.safetensors) | `models/vae` |

Qwen の W4A8 版には対応していません。`Tokenizer` と `sd-scripts` はフォルダを指定する欄です。通常は自動で入ります。GPU が 1 枚なら「GPU 番号」は `0` のままです。以下の図は操作に必要な部分を抜き出したものです。パスや画像枚数は説明用です。

![モデル画面。上から DiT、Qwen3.5、FLUX.2 VAE のファイルを選び、その下に Tokenizer と sd-scripts のフォルダを指定します](docs/images/models.svg)

## まずは画像数枚で試す

1. 自分の作品を数枚だけ入れたフォルダを用意します。「01 データセット」の「画像フォルダ」でそのフォルダを選び、絵柄名を `my_style` にします。名前の先頭に `@` は不要です。
2. **「一覧を更新」** を押し、`@my_style` と画像枚数が表示されることを確認します。

![データセット画面。画像フォルダ、絵柄名、一覧を更新、画像枚数、出力先の位置](docs/images/dataset.svg)

3. 「02 学習設定」で **「動作確認 · 2 回」** を選びます。解像度は `512`、同時処理は `1` 枚です。最後にプレビューも作る場合はプリセットを選んだ後で「プレビュー間隔」を `2` にします。
4. **「設定を確認」** で画像とパスを確認します。ここまではモデルを読み込みません。
5. **「学習を開始」** を押して表示内容を確認します。初回は全画像と説明文をキャッシュします。2 回のプリセットでも全件が対象です。
6. 「04 学習モニター」で Loss が有限値、平均勾配ノルムが 0 より大きいことを確認します。「出力先を開く」で `my_artists-s000002.safetensors` があれば保存まで進んでいます。2 回は動作確認用です。画風の評価には、改めて「試作 · 1,000 回」などで学習します。

![学習設定画面。2 回の動作確認と、解像度 512、同時処理 1 枚、プレビュー間隔 2 の例](docs/images/training.svg)

## 画像の置き方

1 絵柄なら選択したフォルダに画像を直接入れます。複数なら、次のようにフォルダを分け、親の Art を選びます。フォルダ名が絵柄名になります。@ は不要です。

~~~text
Art/
  my_color/
    001.png
    001.txt
    002.webp
    002.txt
  my_line/
    011.jpg
    011.txt
~~~

- PNG、JPEG、WebP、BMP を読みます。直下とサブフォルダに画像を混在させることはできません。下の階層は同じ絵柄に含まれます。リンクやジャンクションは対象外です。
- 説明は画像と同名の UTF-8 テキストに書きます。例「a white cat sitting on a blue chair, side view, morning light」。絵柄の ID はフォルダで管理するので、キャプションに @my_color を付ける必要はありません。空の説明や欠落には共通の説明を使います。
- 同じ人物や同じ背景に偏ると、その題材も絵柄と一緒に出やすくなります。画風を揃えつつ被写体、構図、背景を変えた自分の作品を用意します。
- 空白と下線、大文字と小文字だけが違う絵柄名は避けます。カンマ、@、コロンなどの区切り文字は使えません。
- 縦横比に近い 32 px 刻みのサイズに中央切り抜き・拡大縮小します。4 対 1 より細長い画像は端が大きく切れます。透明な部分は白で合成します。署名や透かしは事前に除いてください。

## 学習の調整

**更新回数を自由に指定する場合** は「02 学習設定」→「学習プラン」→「手動入力…」を開きます。1 絵柄あたり 1 ～ 2,000,000 回を指定できます。例えば 5,000 回なら `5000` と入力して OK を押します。保存間隔とプレビュー間隔は変わりません。キャンセルすると元の回数を保ちます。プリセットと組み合わせる場合は、先にプリセットを選んでから手動入力してください。

最初の試作は 512、1,000 更新、200 更新ごとに保存します。学習率の初期値は 0.05。wsd は序盤から約 90% まで一定、残りで直線的に下げます。constant は固定です。初期化は標準偏差 0.02 の正規分布です。適切な更新回数はデータによって変わります。

1 更新で各絵柄のフォルダから 1 枚ずつ選び、各フォルダを一周したら再シャッフルします。3 絵柄を各 1,000 更新なら、処理する画像は延べ 3,000 枚です。同時処理枚数は同じ解像度の画像をまとめる上限で、各絵柄の更新回数には影響しません。1 絵柄だけなら 1 枚ずつです。各絵柄の勾配上限は 0 で無効です。

プレビューは初期値では手動です。「今の絵柄を見る」を押すと次の更新後に生成します。対象欄が空なら先頭、絵柄名なら指定した 1 件、* なら全絵柄を同じシードで生成します。間隔を 1 以上にすると、その間隔と最終更新で画像を保存します。間隔を設定する際は、先に学習回数のプリセットを選択してください。プレビューは正方形、標準の Euler と CFG、CPU での VAE 復号を使います。高速化用 DMD LoRA は読み込みません。ComfyUI の 8 ステップ版と出力が異なります。

学習中に画面で設定を変えても、実行中の処理には反映されません。残り時間は画像処理の速度から計算した概算で、将来のプレビュー生成時間を含みません。最大 VRAM はこのプロセスで PyTorch が割り当てたメモリの最大値です。

## 中断と保存

「一時停止」は GPU メモリを保持します。「今の重みを保存」は次の更新後に働きます。「保存して終了」は直近の完了済み更新を保存します。途中のミニバッチは破棄します。モデル読み込み中や生成中は安全に中断できる箇所まで待ちます。初回更新の前に中止したときは再開ファイルはありません。キャッシュ済みデータは再利用できます。

「途中から再開」で実行フォルダ内の state.safetensors を指定します。同じフォルダの config.json を使い、前回の更新位置、Adam のモーメントと絵柄ベクトルを読み出します。再開後は新しい実行フォルダへ保存します。完了した学習の延長には対応していません。学習データやモデル、学習条件の組み合わせが変わった場合も新規学習にします。

~~~text
runs/my_artists-日時-ID/
  config.json                   実行開始時の設定
  dataset-summary.json          絵柄名、枚数、説明不足数
  metrics.jsonl                 更新ごとの指標
  my_artists-s000200.safetensors    ComfyUI 用
  my_artists-s001000.safetensors    ComfyUI 用
  state.safetensors             再開用、保存時に最新状態へ更新
  previews/                     生成した PNG
~~~

キャッシュはツール直下の cache に作成します。画像・モデルはパス、サイズ、更新時刻等、説明文は内容で区別します。サイズと更新時刻を保ったままファイルを差し替えたときは別のキャッシュ先で新規学習してください。設定・ログにはパス、キャッシュには作品の特徴量が含まれます。

## ComfyUI に追加

1. 学習モニターの「保存した絵柄を確認」から最新の絵柄テーブルを開きます。過去の保存分も「絵柄テーブル」の「参照」から選べます。
2. 自分の分だけなら「単独で書き出す…」で ComfyUI/models/embeddings に新規保存します。state.safetensors は再開用です。
3. 既存の候補と同じ一覧に含める場合は、下段の既存テーブルを確認して「結合して書き出す…」を選びます。先に単独で書き出す必要はありません。元ファイルを保護するため新しい名前が必要です。同名の絵柄を置換する場合も、結合先のファイルだけが変わります。
4. ComfyUI の一覧を更新し、[同梱ワークフロー](workflows/README.md) を開きます。緑の CLIP Text Encode (Kromoss Artists) で新しいファイルを選択し、下段の `@ooo` を `@my_style` など学習した名前に変更します。候補に出ない場合は一覧の更新後にワークフローを開き直してください。
5. 同じプロンプト、シード、設定で、絵柄欄が空の場合と強度 1.0 の場合を比べます。違う題材でも絵柄が反映されるか確かめてから保存段階を選びます。

![絵柄テーブル画面。上段から単独で書き出し、下段で既存テーブルを選んで結合できます](docs/images/export.svg)

公式版の重みを含む結合ファイルでは、公式の CC BY-NC 4.0 の条件を確認してください。個人用テーブルは公式版を結合せず単独で使えます。

## 更新方法

学習を終了して GUI を閉じ、`update.bat` を開いて `Y` を押します。`Already up to date.` はすでに最新版、`Update complete.` は更新完了です。依存パッケージが変更されたときは、更新後に `install.bat` を再実行します。

- Git 版はこのリポジトリの `main` を早送りできる場合に更新します。ZIP 版は最初の更新時に、公式の配布内容と一致する版を探して Git の履歴を接続します。
- 編集したソースがある場合や元の ZIP を特定できない場合は更新を中止します。変更を残したまま使いたいときは、新しい ZIP を別フォルダに展開してください。
- `runs`、`cache`、`settings.local.json`、`.venv`、`sd-scripts` は本体の更新対象外です。大切な重みは別の場所にも保管してください。

## 困ったとき

| 状況 | 対処 |
| --- | --- |
| Git / Python が見つからない | Git for Windows と Python 3.11（64 ビット）を入れ、`py` または `python` が使える状態で `install.bat` を開き直します。 |
| `No module named tkinter` | Python インストーラーの「Modify」で「Tcl/Tk and IDLE」を追加します。 |
| `KAT_PYTHON or KAT_SD_SCRIPTS is set` | 既存環境を使うときは `start.bat` で起動します。専用環境を作りたい場合は、その環境変数を指定していない状態で `install.bat` を実行します。 |
| 違うモデルのパスが表示される | 「03 モデル」で「モデルのパスを初期値に戻す」を押すか、「参照」で選び直します。保存済みの GUI 設定が優先されます。 |
| Tokenizer が見つからない | [手動インストール](#手動インストール) の取得コマンドを実行し、`tokenizer.json` と `tokenizer_config.json` が入ったフォルダを指定します。 |
| CUDA のメモリ不足 | 他の生成モデルを解放し、解像度 512、同時処理 1 枚、「勾配チェックポイントを使う」をオンにします。DiT は GPU に常駐します。 |
| `@ooo` が候補に出ない | ファイルの保存先とノードの選択を確認します。ComfyUI の一覧を更新し、ワークフローを開き直します。ノードを新しく入れた場合は再起動とブラウザの再読み込みも必要です。 |

学習中のエラーは「04 学習モニター」→「ログをコピー」で確認できます。共有前にユーザー名やパスを確認してください。

### 任意の CPU 確認

`Check_CPU.cmd` を実行すると、疑似入力の勾配、保存、再開、結合を確認します。sd-scripts と依存パッケージが必要です。ComfyUI ノードがある場合は辞書の読み込みとベクトル挿入も確認します。`PASS` は実施した項目の成功、`SKIP` は省略した項目です。GPU での学習や実際の生成結果は確認しません。

## 既存環境を使う場合

MOSS 対応の sd-scripts v0.13.1 と必要なパッケージを導入済みなら、次の例のパスを自分の環境に合わせます。変更したいものだけ指定してください。PowerShell で設定した値は **そのウィンドウから起動した場合** に有効です。`Check_CPU.cmd` も同じウィンドウで `.\Check_CPU.cmd` と実行します。

~~~powershell
$env:KAT_COMFYUI = "D:\ComfyUI"
$env:KAT_PYTHON = "D:\sd-scripts\.venv\Scripts\python.exe"
$env:KAT_SD_SCRIPTS = "D:\sd-scripts"
$env:KAT_TOKENIZER = "D:\models\tokenizer"
.\start.bat
~~~

| 任意の環境変数 | 内容 | 未指定時 |
| --- | --- | --- |
| KAT_COMFYUI | ComfyUI のルート | ../ComfyUI |
| KAT_PYTHON | 既存の Python 実行ファイル | .venv/Scripts/python.exe |
| KAT_SD_SCRIPTS | library を含む sd-scripts のルート | ./sd-scripts |
| KAT_TOKENIZER | tokenizer.json と tokenizer_config.json があるフォルダ | ./models/tokenizer または Hugging Face のキャッシュ |

## 手動インストール

本体を Git で取得したい場合は、配置先で PowerShell を開き、次を実行します。続いて `.\install.bat` を実行するか、下記の手順で手動構築します。

~~~powershell
git clone https://github.com/oron1208/KromossArtistTrainer.git
Set-Location .\KromossArtistTrainer
~~~

以下は `install.bat` を使わずに新規構築する手順です。Python Launcher を入れていない場合は `py -3.11` を `python` に読み替えます。sd-scripts の requirements.txt はカレントディレクトリをインストール対象に含むため、sd-scripts の中で実行します。

~~~powershell
git clone --depth 1 --branch v0.13.1 https://github.com/kohya-ss/sd-scripts.git sd-scripts
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install torch==2.11.0 torchvision==0.26.0 --index-url https://download.pytorch.org/whl/cu128
Push-Location .\sd-scripts
..\.venv\Scripts\python.exe -m pip install -r requirements.txt
Pop-Location
.\.venv\Scripts\python.exe -m pip install Pillow
~~~

トークナイザーがない場合は、[MOSS-Image-Base の tokenizer フォルダ](https://huggingface.co/OpenMOSS-Team/MOSS-Image-Base/tree/main/tokenizer) だけを以下のコマンドで取得できます。

~~~powershell
.\.venv\Scripts\hf.exe download OpenMOSS-Team/MOSS-Image-Base --include "tokenizer/*" --local-dir .\models
~~~

## 環境と実装

sd-scripts と、CPU 確認時に見つかったカスタムノードの Python コードを直接読み込むため、信頼するフォルダを指定してください。作業用の設定、画像、重み、キャッシュ、実行ログは公開用のファイルに含めないでください。

単一 CUDA GPU とネイティブ BF16、既存の Qwen3.5-9B int8_convrot、FLUX.2 VAE、Kromoss v3 BF16、ローカル tokenizer を想定します。Tokenizer が見つからないときは tokenizer.json と tokenizer_config.json を含むフォルダを選びます。学習時のモデルや依存パッケージの自動取得はありません。

Qwen の出力の先頭に絵柄 1 件につき 4,096 次元の学習可能なベクトルを 1 行追加し、マスクも 1 列増やします。凍結した DiT の出力と noise − latent の平均二乗誤差を絵柄別に計算し、合算して Adam で絵柄の行だけ更新します。保存形式は FP32 の weight、vocab_json、vocab_sha256 です。

Lode の公開方式を参考にした独自実装です。画像サイズ別のバッチと SDPA を使い、公式のシーケンスパッキングや透かし領域の損失マスクは再現していません。最適化設定と初期化も独自に選んでいます。性能、画質、学習速度は実機で比較してください。

## コマンドから使用する場合

GUI で「設定を保存」を選び、任意の JSON を用意します。以下はツールのフォルダで PowerShell を開いた例です。3 行目は実際の学習を開始します。

~~~powershell
.\Kromoss_Trainer.cmd --config .\my_config.json --scan
.\Kromoss_Trainer.cmd --config .\my_config.json --check
.\Kromoss_Trainer.cmd --config .\my_config.json
.\Kromoss_Trainer.cmd --resume ".\runs\前回のフォルダ名"
~~~

CLI の Ctrl+C は次の安全な境界で保存して終了します。設定 JSON の backend が初期値と異なるときは、指定先のコードを確認して学習・再開コマンドに --accept-backend を追加してください。テーブル操作は同じ環境の Python で tables.py inspect FILE、tables.py merge BASE ADDITION OUTPUT、tables.py export SOURCE OUTPUT を実行します。

## ライセンス

Copyright 2026 oron1208

このリポジトリのコード、説明書、[OOO のサンプル重み](samples/README.md) は [Apache License 2.0](LICENSE) で公開します。別途入手するモデル、カスタムノード、データセットなどの条件は各配布元で確認してください。[lodestones の公開済み絵柄テーブル](https://huggingface.co/lodestones/kromoss-artist-embeddings) は CC BY-NC 4.0 です。

## 参考資料

- 公式の仕組みと公開テーブル  https://huggingface.co/lodestones/kromoss-artist-embeddings
- Kromoss  https://huggingface.co/lodestones/Kromoss
- sd-scripts  https://github.com/kohya-ss/sd-scripts/blob/v0.13.1/docs/moss_image_train_network.md
- 公式テーブルのライセンス  https://creativecommons.org/licenses/by-nc/4.0/
