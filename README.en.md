# Kromoss Artist Trainer

[日本語](README.md) · **English**

Train a style on your own artwork and call it by name in ComfyUI, for example `@my_style`. Each folder becomes one 4,096-dimensional embedding. You can export your styles together in a `.safetensors` table or merge them with an existing table. The Kromoss v3 DiT, Qwen3.5 text encoder and FLUX.2 VAE stay frozen.

**Experimental Windows release.** The examples come from the author's own setup. The complete training and generation workflow on a fresh installation still needs verification. Start with a few images. The desktop interface is in Japanese, so this guide pairs labels with English translations.

**The trainer imports Python modules directly from [kohya-ss/sd-scripts v0.13.1](https://github.com/kohya-ss/sd-scripts/tree/v0.13.1).** This project provides its own desktop GUI and training loop for artist embeddings. Run `install.bat` to set up sd-scripts and a dedicated Python environment.

Special thanks to **kohya and everyone who contributes to [sd-scripts](https://github.com/kohya-ss/sd-scripts)**. Their work on MOSS-Image makes this trainer possible. We use their code to load the MOSS model, encode captions with Qwen, process images with the VAE and generate previews.

This project was inspired by [Clybius's post on X](https://x.com/Clybius/status/2132329883338699249) about training multiple styles on MOSS-Image with [Lode's embedding method](https://huggingface.co/lodestones/kromoss-artist-embeddings). Thank you both for sharing your work.

[Try the sample](#try-ooo-without-training) · [ComfyUI workflows](workflows/README.md#english) · [Install](#install-on-windows) · [Prepare the models](#get-the-model-files) · [First run](#try-two-updates) · [Export](#use-your-style-in-comfyui) · [Troubleshooting](#troubleshooting) · [Advanced setup](#advanced-setup)

## `@ooo` examples

| OFF · No style | ON · `@ooo` |
| :---: | :---: |
| [![Lighthouse and lantern without OOO](samples/images/lighthouse-off.png)](samples/images/lighthouse-off.png) | [![Lighthouse and lantern with OOO](samples/images/lighthouse-on.png)](samples/images/lighthouse-on.png) |
| [![Girl with a ribbon without OOO](samples/images/ribbon-off.png)](samples/images/ribbon-off.png) | [![Girl with a ribbon with OOO](samples/images/ribbon-on.png)](samples/images/ribbon-on.png) |

Both images in each row share a prompt and seed. Click an image to open it at full size. See the [comparison settings](samples/README.md#comparison) for details about the selected tables.

### One training run on an RTX 5090

| Images | Resolution setting | Updates | Speed at completion | Peak allocation |
| --- | --- | --- | --- | --- |
| 578 · one style | 512 | 20,000 | **2.91 images/s** | **10.1 GiB** |

The author used a batch limit of one with gradient checkpointing enabled. Speed is a moving average near the end of training and excludes initial caching. The monitor labels peak PyTorch tensor allocation in this process as “GB” and divides bytes by 2³⁰. Allow additional GPU memory for CUDA and other applications. These measurements describe one run.

![Completed OOO run on an RTX 5090 with 20,000 updates, final loss 0.40910, 2.91 images/s and a 10.1 GB VRAM reading](docs/images/monitor.png)

The small preview in the monitor was generated at update 7,054. The comparison above uses the weights from update 20,000.

## Try `@ooo` without training

**[Download OOO-s020000.safetensors](https://github.com/oron1208/KromossArtistTrainer/raw/refs/heads/main/samples/OOO-s020000.safetensors)** (16,968 bytes) or use the [included copy](samples/OOO-s020000.safetensors). This sample was trained on 578 images at a resolution setting of 512 pixels for 20,000 updates. The filename uses uppercase `OOO`, and the registered style is lowercase **`@ooo`**.

If you already run Kromoss v3 in ComfyUI, you can try the sample without installing the trainer or an extra artist LoRA. See the [sample notes](samples/README.md) for the license and SHA-256 digest.

| ComfyUI workflow | When to use it |
| --- | --- |
| [50-step JSON](workflows/Kromoss_v3_OOO_50step.json) | **Start here.** Uses the lighthouse example settings without an acceleration LoRA. |
| [8-step JSON](workflows/Kromoss_v3_OOO_8step.json) | Faster generation with the separate DMD LoRA 46000. |

See [required files and loading instructions](workflows/README.md#english). Both workflows select `flux2-vae_small.safetensors` for generation. The trainer uses a different default VAE filename.

1. Save `OOO-s020000.safetensors` in `ComfyUI/models/embeddings/`.
2. If the artist nodes are missing, download `kromoss_artist_embeddings.zip` from [Kromoss Artist Embeddings](https://huggingface.co/lodestones/kromoss-artist-embeddings/tree/main). Extract it under `ComfyUI/custom_nodes/`. Check that `ComfyUI/custom_nodes/kromoss_artist_embeddings/__init__.py` exists without an extra folder level.
3. Restart ComfyUI and refresh the browser. Drag the 50-step JSON from the ZIP's `workflows` folder onto the canvas. In the green **CLIP Text Encode (Kromoss Artists)** node, check `OOO-s020000.safetensors`, `@ooo` and strength `1.0`, then run the workflow.
4. Check that **Resolved artists** shows `@ooo`. Clear only the lower artist field and keep the seed fixed for an OFF comparison. Edit the upper field to change the scene.

## Install on Windows

You need one NVIDIA GPU with native BF16 support and a driver compatible with the CUDA 12.8 build of PyTorch. Install [Git for Windows](https://gitforwindows.org/) and [64-bit Python 3.11](https://www.python.org/downloads/release/python-3119/). Include **Tcl/Tk and IDLE** in Python setup. Install the Python launcher (`py`) or add Python 3.11 to `PATH` so Windows can find `python`.

1. [Download the ZIP](https://github.com/oron1208/KromossArtistTrainer/archive/refs/heads/main.zip). Right-click it, choose **Extract All**, then open the extracted folder that contains `install.bat`. Even a ZIP installation needs Git to fetch sd-scripts.
2. Double-click **`install.bat`** and wait for **`Setup complete`**. Keep the folder in place after installation.
3. Double-click **`start.bat`** to open the trainer. Use this launcher each time you want to train or export.

If you prefer Git, open PowerShell in the folder where you want to keep the project and run these commands. Continue from step 2.

~~~powershell
git clone https://github.com/oron1208/KromossArtistTrainer.git
Set-Location .\KromossArtistTrainer
~~~

The installer creates an isolated Python environment in `.venv`. It sets up sd-scripts v0.13.1, PyTorch 2.11.0 for CUDA 12.8 (`cu128`), torchvision 0.26.0, Pillow and the required dependencies. It downloads the MOSS tokenizer only if it cannot find a copy locally or in the Hugging Face cache. **Supply the three model files yourself.** Install the ComfyUI custom nodes separately when you want to use your results.

**Optional CPU check.** Double-click `Check_CPU.cmd` after setup. It uses synthetic inputs to check gradients, saving, resuming and merging. If it finds the ComfyUI artist node, it also checks name lookup and embedding insertion. `PASS` covers the checks that ran. `SKIP` marks anything omitted. This check uses no GPU or real model weights.

**Updates.** Close the trainer, double-click `update.bat` and press `Y`. The first update of a ZIP installation connects its Git history after matching the original files to a published revision. Only clean, fast-forward updates from the project's `main` branch are applied. If the files no longer match, keep the folder and extract a new ZIP separately. Run `install.bat` again if the dependencies have changed.

## Get the model files

If you already have these files, select them where they are. The default paths assume that the trainer and `ComfyUI` share a parent folder.

| Field | File to select | Default folder under ComfyUI |
| --- | --- | --- |
| DiT | [kromoss_bf16_OPD-priming.safetensors](https://huggingface.co/lodestones/Kromoss/tree/main/diffusion_models) | `models/diffusion_models` |
| Qwen3.5 | [qwen3.5_9b_int8_convrot.safetensors](https://huggingface.co/Comfy-Org/MOSS-Image/blob/main/text_encoders/qwen3.5_9b_int8_convrot.safetensors) | `models/text_encoders` |
| FLUX.2 VAE | [flux2-vae.safetensors](https://huggingface.co/Comfy-Org/MOSS-Image/blob/main/vae/flux2-vae.safetensors) | `models/vae` |

Open **03 モデル (Models)** and click **参照 (Browse)** beside each field. Qwen W4A8 is unsupported. For **Tokenizer**, select the [MOSS-Image-Base tokenizer folder](https://huggingface.co/OpenMOSS-Team/MOSS-Image-Base/tree/main/tokenizer) containing both `tokenizer.json` and `tokenizer_config.json`. The **sd-scripts** folder should contain `library`. Leave **GPU 番号 (GPU index)** at `0` for the first CUDA device. The diagrams below highlight selected controls and use example paths.

![Models panel with the three weights, tokenizer, sd-scripts and GPU settings](docs/images/models.svg)

## Prepare your artwork

For **one style**, put a few PNG, JPEG, WebP or BMP images directly in a folder. Open **01 データセット (Dataset)**, choose the folder under **画像フォルダ (Image folder)** and enter `my_style` in **直下の画像に付ける絵柄名 (Style name for this folder)**. Click **一覧を更新 (Refresh list)**. Check that the list shows `@my_style` and the expected image count.

![Dataset panel with the image folder, style name, caption counts and output location](docs/images/dataset.svg)

For **multiple styles**, select the parent folder `Art` in this example. Each first-level subfolder names a style. Deeper folders belong to that same style. Keep the parent free of loose images.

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

- Keep the style consistent and vary subjects, backgrounds and compositions. Repeating the same subject can tie it to the style.
- Pair each image with a UTF-8 text file of the same stem. For example, `001.txt` might contain `a white cat sitting on a blue chair, side view, morning light`. Omit the style tag. Empty or missing captions use the shared fallback, initially `an illustration`.
- Omit `@` from style names. Avoid commas, colons and names that differ only in case, spaces or underscores. Use ordinary folders and files without symlinks or junctions.
- The trainer composites transparency over white, then resizes and center-crops to dimensions in multiples of 32 pixels. Images wider or taller than 4 to 1 can lose much of their edges. Prepare copies of your artwork without signatures or watermarks.
- Keep the output and cache in separate folders outside the dataset. The defaults are `runs` and `cache` in the trainer folder.

## Try two updates

1. Open **02 学習設定 (Training settings)** and choose **動作確認 · 2 回 (Two-update check)**. Set **解像度の目安 (Resolution)** to `512` and **同時処理枚数 (Batch limit)** to `1`. For a preview at the end, set **プレビュー間隔 (Preview interval)** to `2` after selecting the preset.
2. Click **設定を確認 (Check settings)** to inspect the paths and dataset. This step leaves the models unloaded.
3. Click **学習を開始 (Start training)** and confirm the settings. The first run caches every image and each distinct caption, even for two updates.
4. In **04 学習モニター (Training monitor)**, look for a finite **Loss** and **平均勾配ノルム (Mean gradient norm)** above zero. Open **出力先を開く (Open output folder)** to find the saved tables. Two updates let you check that training and saving work. Use a longer run to judge the style.

![Training settings with presets, resolution, save interval and preview controls](docs/images/training.svg)

### Choose a longer run

For a custom count, open **02 学習設定 (Training settings)** and choose **手動入力… (Manual entry)** under **学習プラン (Training plan)**. Enter 1 to 2,000,000 updates per style using digits only, such as `5000`. OK changes just the update count. Cancel keeps the previous value. To reuse a preset's save interval, select the preset first, then enter the custom count.

Start with **試作 · 1,000 回 (Trial)** at 512 pixels. It saves every 200 updates. Every preset resets the preview interval to zero. The trainer takes a snapshot of the settings at launch, so changes in the window apply to the next run.

Each update draws one image per style, reshuffling each folder after a full pass. Three styles at 1,000 updates use 3,000 image samples. The batch limit controls how many images of matching dimensions can be processed together. A single style always uses one image per update.

The default learning rate is `0.05`. The `wsd` schedule decays it linearly over the final 10% of updates. Choose `constant` for a fixed rate. Style vectors start from a normal distribution with a standard deviation of `0.02`. A gradient limit of `0` disables clipping. A save interval of `0` still saves the final table.

### Preview and resume

| Monitor control | What it does |
| --- | --- |
| 今の絵柄を見る (Preview) | Generates a PNG after the next update. |
| 一時停止 (Pause) | Pauses while keeping GPU memory allocated. Click 再開 (Continue) to proceed. |
| 今の重みを保存 (Save weights) | Saves the next completed update. |
| 保存して終了 (Save and stop) | Saves the last completed update at a safe stopping point and discards any partial update. |

Leave **対象の絵柄名 (Preview style)** blank for the first style, enter one name, or use `*` for all styles with the same seed. A positive preview interval also generates a final preview. Square previews use Euler sampling, CFG and CPU VAE decoding. The trainer skips the DMD acceleration LoRA, so results can differ from an eight-step ComfyUI workflow.

Every run gets a new folder under `runs`. It holds `config.json`, `dataset-summary.json`, per-update `metrics.jsonl`, any PNGs under `previews/` and two kinds of weights.

| Example file | Purpose |
| --- | --- |
| `my_artists-s000200.safetensors` | Artist table for ComfyUI at update 200 |
| `state.safetensors` | Latest saved training state, including the style vectors and Adam optimizer state |

To resume an interrupted run, click **途中から再開 (Resume)** and select `state.safetensors`. Keep its `config.json` beside it. Resuming writes to a new folder. Stopping before the first update leaves only reusable cache data and run information. Start a new run if you change the dataset, models or training settings, or if the previous run has finished.

## Use your style in ComfyUI

Install the [Kromoss Artist Embeddings custom nodes](https://huggingface.co/lodestones/kromoss-artist-embeddings#installation) separately. The published artist table is optional for your own styles.

1. After training stops, click **保存した絵柄を確認 (View saved styles)** in the monitor. To use an earlier snapshot, open **05 絵柄テーブル (Artist table)** and click **参照 (Browse)**. Choose a numbered table such as `my_artists-s000200.safetensors`. Reserve `state.safetensors` for resuming training.
2. For your styles alone, click **単独で書き出す… (Export standalone)**. To combine styles, select **既存テーブル (Existing table)** and click **結合して書き出す… (Merge and export)** directly. Tick **同名の絵柄は新しい方を採用 (Use new styles for matching names)** only to replace matching rows in the merged result.
3. Save under a new filename in `ComfyUI/models/embeddings`. Both source tables stay intact. Select a style and use **@名をコピー (Copy @name)** to copy its tag.
4. Refresh ComfyUI's file list and open an [included workflow](workflows/README.md#english). In the green **CLIP Text Encode (Kromoss Artists)** node, select the exported file and replace `@ooo` with your own tag, such as `@my_style`.
5. Keep the seed, prompt and generation settings fixed. Compare a blank artist field with `@my_style` at strength `1.0`. Try different subjects and compare several saved updates before choosing your favorite.

![Artist table panel with name search, standalone export and merge options](docs/images/export.svg)

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| Setup cannot find Git or Python | Install Git for Windows and 64-bit Python 3.11 with Tk and the launcher, then reopen `install.bat`. |
| The GUI still shows old paths | Open **モデル (Models)** and click **モデルのパスを初期値に戻す (Reset model paths)**. Saved GUI settings can override new defaults. |
| The tokenizer is missing | Select the folder containing both tokenizer files or use the download command below. Training uses local files only. |
| CUDA runs out of memory | Unload other models. Try 512 pixels, batch limit 1 and **勾配チェックポイントを使う (Gradient checkpointing)** enabled. The DiT stays on the GPU. |
| A style is missing from ComfyUI | Check the embeddings folder and selected table. Refresh the list, then reopen the workflow. |
| Export rejects a new file | Choose a unique name. A matching `.json` or `_artists.json` file can also cause a conflict. |

For more detail, click **ログをコピー (Copy log)** on the monitor. Review paths before sharing logs or settings. Cache files contain features extracted from your artwork. If you replace images or weights while preserving file size and modification time, choose a fresh cache folder for the next run.

## Advanced setup

### Reuse an existing environment

Open PowerShell in the trainer folder. Set only the overrides you need and launch from the same window. The CPU check uses these defaults independently of saved GUI settings. Use trusted paths because the trainer imports Python code from sd-scripts and the optional CPU check imports the installed artist node's data module.

~~~powershell
$env:KAT_COMFYUI = "D:\ComfyUI"
$env:KAT_PYTHON = "D:\sd-scripts\.venv\Scripts\python.exe"
$env:KAT_SD_SCRIPTS = "D:\sd-scripts"
$env:KAT_TOKENIZER = "D:\models\tokenizer"
.\start.bat
~~~

| Variable | Default |
| --- | --- |
| `KAT_COMFYUI` | `../ComfyUI` |
| `KAT_PYTHON` | `.venv/Scripts/python.exe` |
| `KAT_SD_SCRIPTS` | `./sd-scripts` |
| `KAT_TOKENIZER` | `./models/tokenizer`, then the Hugging Face cache |

### Manual installation

As an alternative to `install.bat`, run these commands from a fresh trainer folder in PowerShell. This example uses the [PyTorch CUDA 12.8 build](https://pytorch.org/get-started/previous-versions/#v2110). Run the requirements installation inside `sd-scripts` because it includes the current directory as a package.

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

If you need a local tokenizer, download just that folder.

~~~powershell
.\.venv\Scripts\hf.exe download OpenMOSS-Team/MOSS-Image-Base --include "tokenizer/*" --local-dir .\models
~~~

### Command line

Use **設定を保存 (Save settings)** to create `my_config.json`. The first two commands inspect the dataset and paths. The third starts GPU training. The last resumes a previous run after you substitute its folder name.

~~~powershell
.\Kromoss_Trainer.cmd --config .\my_config.json --scan
.\Kromoss_Trainer.cmd --config .\my_config.json --check
.\Kromoss_Trainer.cmd --config .\my_config.json
.\Kromoss_Trainer.cmd --resume ".\runs\previous-run"
~~~

Press **Ctrl+C** to request a safe save and stop. If the configuration points to a different sd-scripts folder from the default, review its code before adding `--accept-backend` to the training or resume command. In the same Python environment, use `tables.py inspect FILE`, `tables.py export SOURCE OUTPUT` or `tables.py merge BASE ADDITION OUTPUT` to manage tables.

### How training works

The trainer prepends a learned row to Qwen's output and extends the attention mask by one position. It sums the per-style mean squared errors between the DiT prediction and `noise - latent`. Adam updates only the FP32 style vectors. Tables store `weight`, `vocab_json` and `vocab_sha256`.

This independent implementation draws on [Lode's published method](https://huggingface.co/lodestones/kromoss-artist-embeddings). It groups images by dimensions and uses SDPA. It omits sequence packing and watermark loss masks, and uses its own initialization and optimizer settings. See also the [sd-scripts MOSS-Image guide](https://github.com/kohya-ss/sd-scripts/blob/v0.13.1/docs/moss_image_train_network.md).

## License

Copyright 2026 oron1208. The code, documentation and [OOO sample weights](samples/README.md) use the [Apache License 2.0](LICENSE). Check the terms for separately obtained models, nodes and datasets. The [lodestones artist table](https://huggingface.co/lodestones/kromoss-artist-embeddings) is licensed under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). Review those terms before using or sharing a merge that includes its weights.
