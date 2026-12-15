# OOO · `@ooo`

[日本語の導入手順](../README.md#学習せずにサンプルを試す) · [English instructions](../README.en.md#try-ooo-without-training) · [Download weights](https://github.com/oron1208/KromossArtistTrainer/raw/refs/heads/main/samples/OOO-s020000.safetensors)

oron1208 が学習した Kromoss v3 向けの絵柄ベクトルです。学習は不要です。専用ノードの絵柄ファイルでこのファイルを選んでください。

This standalone style embedding by oron1208 works with Kromoss v3 and the [Kromoss Artist Embeddings node](https://huggingface.co/lodestones/kromoss-artist-embeddings). It includes a single style and its vocabulary. No artist LoRA or separate JSON file is required.

| 項目 / Field | 値 / Value |
| --- | --- |
| ファイル / File | [OOO-s020000.safetensors](OOO-s020000.safetensors) · 16,968 bytes |
| 登録名 / Artist tag | `@ooo` (lowercase) |
| ベース / Base model | [Kromoss v3 BF16](https://huggingface.co/lodestones/Kromoss) · `kromoss_bf16_OPD-priming.safetensors` |
| 形式 / Format | FP32 · 1 × 4,096 · pure artist prefix |
| 画像数 / Images | 578 |
| 解像度の目安 / Resolution setting | 512 px |
| 更新回数 / Updates | 20,000 · Adam · WSD |
| ライセンス / License | [Apache License 2.0](../LICENSE) |

### ComfyUI

[50 ステップ版 JSON / 50-step workflow](../workflows/Kromoss_v3_OOO_50step.json) · [8 ステップ版 JSON / 8-step workflow](../workflows/Kromoss_v3_OOO_8step.json) · [必要なファイル / Setup](../workflows/README.md)

まずは 50 ステップ版の JSON を ComfyUI にドラッグします。Drag the 50-step JSON onto the canvas to start with the lighthouse prompt. The 8-step version needs the DMD acceleration LoRA.

1. `ComfyUI/models/embeddings/` に保存します。Save the file to this folder.
2. 正のプロンプトで **CLIP Text Encode (Kromoss Artists)** を使い、`OOO-s020000.safetensors` を選びます。Use this node and file for positive conditioning.
3. 上段のプロンプトとシードを固定し、下段の空欄と `@ooo`（強度 `1.0`）を比較します。Keep the same prompt and seed. Compare the empty artist field with `@ooo` at strength `1.0`.

<a id="comparison"></a>

## 比較条件 / Comparison settings

| OFF · 絵柄なし | ON · `@ooo` |
| :---: | :---: |
| [![灯台とランタン、OOO なし](images/lighthouse-off.png)](images/lighthouse-off.png) | [![灯台とランタン、OOO あり](images/lighthouse-on.png)](images/lighthouse-on.png) |
| [![リボンの少女、OOO なし](images/ribbon-off.png)](images/ribbon-off.png) | [![リボンの少女、OOO あり](images/ribbon-on.png)](images/ribbon-on.png) |

各組でプロンプトとシードを固定して、ノードが参照する絵柄ファイルを切り替えました。元の生成では左右とも絵柄欄に `@ooo` が入っています。左は `ooo` の登録がない `artist_embeddings_nolora.safetensors` を選び、`warn_and_skip` で未登録の名前をスキップしています。右はこのサンプルを選択しています。手元で比較する場合、左の画像に相当する条件は絵柄欄を空にして作れます。

For each pair, the prompt and seed stayed fixed. The original runs kept `@ooo` in the artist field on both sides. The left side used a copy of `artist_embeddings_nolora.safetensors` without an `ooo` entry, so `warn_and_skip` skipped the name. The right side used the sample table. For a simple comparison with just the sample file, clear the artist field for the baseline.

| 生成設定 / Generation | 値 / Value |
| --- | --- |
| Output | 1024 × 1024 |
| Seed | 42 |
| Sampler / scheduler | Euler · `sgm_uniform` |
| Steps / CFG | 50 / 3.0 |
| Artist mode / strength | `concat` / 1.0 |
| Text encoder | `qwen3.5_9b_int8_convrot.safetensors` |
| VAE for these examples | `flux2-vae_small.safetensors` |
| Skip Layer Guidance | Single layer 22 · 0–100% |

配布画像からは ComfyUI の埋め込みワークフローとプロンプトを取り除いています。The PNGs retain the original image data, with workflow and prompt metadata omitted.

### SHA-256

~~~text
bcdf01777b44880b90e282277f4bc6cf606629d30188f0e1707332531cff55ae
~~~

Copyright 2026 oron1208. The sample weights are distributed under the [Apache License 2.0](../LICENSE). Separate models and custom nodes have their own licenses.
