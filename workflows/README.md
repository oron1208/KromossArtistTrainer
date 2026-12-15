# Kromoss v3 · ComfyUI

[日本語](#日本語) · [English](#english) · [@ooo の作例 / Examples](../samples/README.md#comparison)

| ワークフロー / Workflow | Steps | CFG | Sampler | 追加ファイル / Extra file |
| --- | ---: | ---: | --- | --- |
| [Kromoss_v3_OOO_50step.json](Kromoss_v3_OOO_50step.json) | 50 | 3 | Euler · sgm_uniform | なし / None |
| [Kromoss_v3_OOO_8step.json](Kromoss_v3_OOO_8step.json) | 8 | 1 | Euler · simple | DMD LoRA 46000 |

## 日本語

**最初は 50 ステップ版を使ってください。** [灯台の作例](../samples/images/lighthouse-on.png) に合わせたプロンプト、シード 42、1024 × 1024、SLG の第 22 層を設定済みです。8 ステップ版は速度を優先するときに使います。生成結果は異なります。どちらもトレーナーのインストールや学習は不要です。

### 1. ファイルを揃える

MOSS-Image に対応した ComfyUI を用意します。すでに持っているファイルはそのまま使えます。配置先はすべて ComfyUI フォルダを基準にしています。別途入手するファイルの利用条件は各配布元で確認してください。

| ファイル / File | 配置先 / Destination |
| --- | --- |
| [kromoss_bf16_OPD-priming.safetensors](https://huggingface.co/lodestones/Kromoss/blob/main/diffusion_models/kromoss_bf16_OPD-priming.safetensors) | `models/diffusion_models/` |
| [qwen3.5_9b_int8_convrot.safetensors](https://huggingface.co/Comfy-Org/MOSS-Image/blob/main/text_encoders/qwen3.5_9b_int8_convrot.safetensors) | `models/text_encoders/` |
| [flux2-vae_small.safetensors](https://huggingface.co/Comfy-Org/MOSS-Image/blob/main/vae/flux2-vae_small.safetensors) | `models/vae/` |
| [OOO-s020000.safetensors](https://github.com/oron1208/KromossArtistTrainer/raw/refs/heads/main/samples/OOO-s020000.safetensors) · [同梱 / Included](../samples/OOO-s020000.safetensors) | `models/embeddings/` |
| [kromoss_artist_embeddings.zip](https://huggingface.co/lodestones/kromoss-artist-embeddings/blob/main/kromoss_artist_embeddings.zip) · 展開 / Extract | `custom_nodes/kromoss_artist_embeddings/` |
| **8 steps only** · [opd-priming-8-steps-dmd-lora_cfg-static_46000.safetensors](https://huggingface.co/lodestones/Kromoss/blob/main/experimental/opd-priming-8-steps-dmd-lora_cfg-static_46000.safetensors) | `models/loras/` |

- 生成用の VAE はファイル名に **`_small`** が付きます。トレーナーの学習用初期値は `flux2-vae.safetensors` です。
- 専用ノードは `custom_nodes/kromoss_artist_embeddings/__init__.py` になるように展開します。フォルダの二重化に注意してください。
- 公式の絵柄テーブルは不要です。8 ステップ版の LoRA は生成を高速化するためのものです。

### 2. ワークフローを開く

1. ファイルを追加したら ComfyUI を再起動し、ブラウザを再読み込みします。
2. [本体の ZIP](https://github.com/oron1208/KromossArtistTrainer/archive/refs/heads/main.zip) を展開し、`workflows` 内の JSON を ComfyUI のキャンバスにドラッグします。GitHub から 1 件だけ取得する場合は、上の表でファイル名を開き、右上の **Download raw file** を押します。比較用 PNG からはワークフローを読み込めません。
3. 緑色のノード **CLIP Text Encode (Kromoss Artists)** で、絵柄ファイルが `OOO-s020000.safetensors`、下段が `@ooo`、強度が `1.0` になっていることを確認し、実行します。サブフォルダに配置したモデルは各ノードで選び直します。
4. 「認識された絵柄」に `@ooo` が表示され、画像は既定で `ComfyUI/output/Kromoss/` に保存されます。OFF と比べるには、シードを固定したまま下段だけ空にして再実行します。

**自分の絵柄を使う場合** は、書き出したテーブルを `models/embeddings/` に置き、ファイル一覧を更新します。緑色のノードでファイルと下段の名前の両方を変更します。上段は画像の内容を指定する欄です。

| 困ったとき | 確認すること |
| --- | --- |
| `KromossArtistTextEncode` が見つからない | 専用ノードの展開先、ComfyUI 起動時の読み込みエラー、ブラウザの再読み込みを確認します。 |
| `moss_image` や標準ノードがない | MOSS-Image に対応した ComfyUI に更新し、JSON を開き直します。 |
| 絵柄が変わらない | 「認識された絵柄」が空なら、選択したテーブルと下段の名前、強度を確認します。未登録名はスキップされます。 |
| LoRA が見つからない | 高速化用ファイルを用意するか、50 ステップ版を開きます。ステップ数を変えるだけではモデルの接続が変わりません。 |

## English

**Start with the 50-step workflow.** It uses the lighthouse prompt, seed 42, 1024 × 1024 and skip layer guidance on single layer 22. The 8-step workflow uses a separate acceleration LoRA at strength 1.0 and CFG 1. Expect different results. Both workflows run in ComfyUI without installing the trainer.

1. Use a MOSS-Image compatible version of ComfyUI. Follow the [file placement table](#1-ファイルを揃える) above. Paths are relative to ComfyUI. Both workflows use **`flux2-vae_small.safetensors`** for generation. The trainer defaults to `flux2-vae.safetensors` for training. Check the terms at each external source.
2. Extract the custom node so that `custom_nodes/kromoss_artist_embeddings/__init__.py` exists. Place the included sample weights in `models/embeddings/`. You can skip the official artist table. Restart ComfyUI and refresh your browser.
3. Drag a JSON file from this folder onto the ComfyUI canvas. To download just one file on GitHub, open its link in the first table and click **Download raw file**. The comparison PNGs contain no embedded workflow.
4. In the green **CLIP Text Encode (Kromoss Artists)** node, check the table `OOO-s020000.safetensors`, lower field `@ooo` and strength `1.0`. Reselect any models you keep in subfolders. Run the workflow. **Resolved artists** should show `@ooo`. The default output folder is `ComfyUI/output/Kromoss/`.
5. Keep the seed fixed and clear the lower field for an OFF comparison. For your own style, refresh the file list and change both the table and the artist name. The upper field controls the image content.

If the artist node is missing, check for a nested folder or a custom node import error. If `moss_image` or a built-in node is missing, update ComfyUI. An empty **Resolved artists** display can mean the selected table lacks the requested name or the strength is zero. If you do not have the DMD LoRA, open the 50-step JSON.
