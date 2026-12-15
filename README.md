# Kromoss Artist Trainer

Train one 4,096-dimensional style embedding per folder for Kromoss v3. Export individual or merged safetensors for ComfyUI. Experimental Windows GUI in Japanese, with a command-line interface.

自分の作品をフォルダごとに学習し、ComfyUI で @my_style のように名前で呼び出せる絵柄テーブルを作ります。Kromoss v3 の DiT、Qwen3.5、VAE は固定し、1 絵柄につき 4,096 個の数値を更新します。学習済みの絵柄をあとから結合することもできます。

**開発中の独立プロジェクトです。** 公開版は実機での学習完走と ComfyUI での生成結果が未検証です。最初は数枚で動作を確認してください。モデル、データセット、学習済みベクトルは同梱していません。

## Windows での準備

Git、Tcl/Tk を含む 64 ビット版 Python 3.11、BF16 対応の NVIDIA GPU が必要です。PowerShell でこのリポジトリのフォルダを開きます。下記は [PyTorch の配布例](https://pytorch.org/get-started/previous-versions/#v2110) の CUDA 12.8 版を使う手順です。ドライバーに合う版を選んでください。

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

sd-scripts の requirements.txt はカレントディレクトリをインストール対象に含むため、上の例では sd-scripts の中で実行しています。既に [sd-scripts v0.13.1](https://github.com/kohya-ss/sd-scripts/tree/v0.13.1) の MOSS 環境がある場合は、その Python とソースを下記の環境変数で指定できます。

## 重みとトークナイザー

「モデル」画面ですでに持っているファイルを選べます。初期値はこのリポジトリと同じ親フォルダにある ComfyUI の models を参照します。

| 項目 | 配布元とファイル | ComfyUI 内のフォルダ |
| --- | --- | --- |
| DiT | [Kromoss v3 BF16](https://huggingface.co/lodestones/Kromoss/tree/main/diffusion_models) の kromoss_bf16_OPD-priming.safetensors | models/diffusion_models |
| Qwen3.5 | [qwen3.5_9b_int8_convrot.safetensors](https://huggingface.co/Comfy-Org/MOSS-Image/blob/main/text_encoders/qwen3.5_9b_int8_convrot.safetensors) | models/text_encoders |
| VAE | [flux2-vae.safetensors](https://huggingface.co/Comfy-Org/MOSS-Image/blob/main/vae/flux2-vae.safetensors) | models/vae |

Qwen の W4A8 版は対象外です。トークナイザーは [MOSS-Image-Base の tokenizer フォルダ](https://huggingface.co/OpenMOSS-Team/MOSS-Image-Base/tree/main/tokenizer) を使います。既に Hugging Face のキャッシュにある場合は自動検出します。手動で取得する場合は以下を実行します。

~~~powershell
.\.venv\Scripts\hf.exe download OpenMOSS-Team/MOSS-Image-Base --include "tokenizer/*" --local-dir .\models
~~~

ComfyUI の設置先を変更する場合は、次の例のパスを自分の環境に合わせ、同じ PowerShell で起動します。ComfyUI の連携には [Kromoss Artist Embeddings のカスタムノード](https://huggingface.co/lodestones/kromoss-artist-embeddings#installation) を別途導入してください。単独で絵柄を学習する場合、公式の絵柄テーブルは任意です。

~~~powershell
$env:KAT_COMFYUI = "D:\ComfyUI"
.\Kromoss_Trainer.cmd
~~~

| 任意の環境変数 | 内容 | 未指定時 |
| --- | --- | --- |
| KAT_COMFYUI | ComfyUI のルート | ../ComfyUI |
| KAT_PYTHON | 既存の Python 実行ファイル | .venv/Scripts/python.exe |
| KAT_SD_SCRIPTS | library を含む sd-scripts のルート | ./sd-scripts |
| KAT_TOKENIZER | tokenizer.json があるフォルダ | ./models/tokenizer または Hugging Face のキャッシュ |

保存済みの GUI 設定がある場合、モデルのパスは「モデル」画面から初期値に戻せます。CPU 確認は環境変数と初期値を参照します。

## 最初の確認

1. Check_CPU.cmd で疑似入力の勾配、保存、再開、結合を確認します。sd-scripts と依存パッケージが必要です。ComfyUI ノードがある場合は辞書読み込みとベクトル挿入も確認します。PASS は実行した項目の成功、SKIP は省略した項目を示します。GPU や実モデルは使いません。
2. Kromoss_Trainer.cmd をダブルクリックします。画像を数枚だけ入れたフォルダを選び、絵柄名に my_style を入力して「一覧を更新」を押します。@my_style と画像枚数を確認します。
3. 「学習設定」で「動作確認 · 2 回」を選び、512、同時処理 1 枚、GPU 番号を確認します。プレビューも試す場合は、プリセットを選んだ後で「プレビュー間隔」を 2 にします。
4. 「設定を確認」で画像とパスを確認し、「学習を開始」を押します。初回は全画像と説明文をキャッシュします。2 回のプリセットでも全件が対象です。
5. 「学習モニター」で Loss が有限値、平均勾配ノルムが 0 より大きいことを確認します。2 回は保存経路の確認用です。絵柄の品質は長めの学習で比較します。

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

・PNG、JPEG、WebP、BMP を読みます。直下とサブフォルダに画像を混在させることはできません。下の階層は同じ絵柄に含まれます。リンクやジャンクションは対象外です。
・説明は画像と同名の UTF-8 テキストに書きます。例「a white cat sitting on a blue chair, side view, morning light」。絵柄の ID はフォルダで管理するので、キャプションに @my_color を付ける必要はありません。空の説明や欠落には共通の説明を使います。
・同じ人物や同じ背景に偏ると、その題材も絵柄と一緒に出やすくなります。画風を揃えつつ被写体、構図、背景を変えた自分の作品を用意します。
・空白と下線、大文字と小文字だけが違う絵柄名は避けます。カンマ、@、コロンなどの区切り文字は使えません。
・縦横比に近い 32 px 刻みのサイズに中央切り抜き・拡大縮小します。4 対 1 より細長い画像は端が大きく切れます。透明な部分は白で合成します。署名や透かしは事前に除いてください。

## 学習の調整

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
4. ComfyUI の一覧を更新し、Kromoss v3 のワークフローの正のプロンプトに CLIP Text Encode (Kromoss Artists) を使います。絵柄ノードで新しいファイルを選択し、下段で @my_style を指定します。候補に出ない場合は一覧の更新後にワークフローを開き直してください。
5. 同じプロンプト、シード、設定で、絵柄欄が空の場合と強度 1.0 の場合を比べます。違う題材でも絵柄が反映されるか確かめてから保存段階を選びます。

公式版の重みを含む結合ファイルでは、公式の CC BY-NC 4.0 の条件を確認してください。個人用テーブルは公式版を結合せず単独で使えます。

## 環境と実装

sd-scripts と、CPU 確認時に見つかったカスタムノードの Python コードを直接読み込むため、信頼するフォルダを指定してください。作業用の設定、画像、重み、キャッシュ、実行ログは公開用のファイルに含めないでください。

単一 CUDA GPU とネイティブ BF16、既存の Qwen3.5-9B int8_convrot、FLUX.2 VAE、Kromoss v3 BF16、ローカル tokenizer を想定します。Tokenizer が見つからないときは tokenizer.json と tokenizer_config.json を含むフォルダを選びます。モデルや依存パッケージの自動取得はしません。VRAM が不足した場合は他の画像生成モデルを解放し、512、同時処理 1 枚、再計算オンで試してください。DiT は GPU に常駐します。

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

このリポジトリのコードと説明書は [Apache License 2.0](LICENSE) で公開します。別途入手するモデル、カスタムノード、データセットなどの条件は各配布元で確認してください。[lodestones の公開済み絵柄テーブル](https://huggingface.co/lodestones/kromoss-artist-embeddings) は CC BY-NC 4.0 です。

## 参考資料

- 公式の仕組みと公開テーブル  https://huggingface.co/lodestones/kromoss-artist-embeddings
- Kromoss  https://huggingface.co/lodestones/Kromoss
- sd-scripts  https://github.com/kohya-ss/sd-scripts/blob/v0.13.1/docs/moss_image_train_network.md
- 公式テーブルのライセンス  https://creativecommons.org/licenses/by-nc/4.0/
