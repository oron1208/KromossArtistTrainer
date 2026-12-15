"""Optional CPU-only check, explicitly launched by the user. Never starts ComfyUI."""
from __future__ import annotations

import gc
import importlib
import os
from pathlib import Path
import sys
import tempfile
import types

os.environ.update(CUDA_VISIBLE_DEVICES="", HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1")

import torch
from PIL import Image
from safetensors.torch import load_file
from settings import defaults, COMFY
from dataset import scan, prepare, load_batch, fingerprint
from tables import save_table, inspect_table, export_table, merge_tables
from trainer import Run, Sampling, snapshot, restore, signature, summarize, accumulate
import studio  # import the GUI without opening a window


def require(value, message):
    if not value:
        raise RuntimeError(message)


class Stub:
    """Dummy encoders and a differentiable output for checking shapes and gradient routing."""
    device = torch.device("cpu")

    def load_te(self):
        pass

    def unload_te(self):
        pass

    def load_vae(self):
        pass

    def unload_vae(self):
        pass

    def encode_image(self, pixels):
        require(pixels.shape == (3, 512, 512), "画像の前処理")
        return torch.zeros(128, 32, 32)

    def encode_text(self, caption):
        return torch.zeros(3 if caption == "blue" else 4, 4096, dtype=torch.bfloat16)

    def predict(self, x_t, sigma, context, mask):
        require(len(context) == 2 and context.shape[1:] == (5, 4096), "prefix の形状")
        require(mask.tolist() == [[1, 1, 1, 1, 0], [1, 1, 1, 1, 1]], "マスクの追加")
        return context[:, 0, 0].view(-1, 1, 1, 1).float().expand_as(x_t)


def check(folder):
    config = defaults()
    config.update(dataset=str(folder / "data"), output=str(folder / "runs"), cache=str(folder / "cache"),
                  steps=3, batch=2)
    for name, caption in (("art_a", "blue"), ("絵柄B", "green")):
        artist = folder / "data" / name
        artist.mkdir(parents=True)
        Image.new("RGB", (64, 64), caption).save(artist / "one.png")
        (artist / "one.txt").write_text(caption, encoding="utf-8-sig")
    # Use tiny file placeholders for model identity. No actual model is opened.
    for key in ("te", "vae", "dit"):
        p = folder / (key + ".bin")
        p.touch()
        config[key] = str(p)
    tok = folder / "tokens"
    tok.mkdir()
    config["tokenizer"] = str(tok)
    records = scan(config)
    names = [s["name"] for s in summarize(records)]
    require(names == ["art_a", "絵柄B"], "作家名と順番")
    sig = signature(config, fingerprint(config, records), names)
    dummy = Stub()
    data, _ = prepare(config, records, dummy, lambda *_: None, lambda: None)
    batches = list(Sampling(data, names, 42).at(0, 2))
    require(len(batches) == 1 and load_batch(data)[2].sum() == 7, "バッチとキャッシュ")
    print("OK  画像・説明文、2 絵柄のキャッシュとマスク")
    backend = Path(config["backend"]).resolve()
    sys.path.insert(0, str(backend))
    import library
    require(Path(library.__file__).resolve().parent == backend / "library", "sd-scripts の読み込み先")
    from library import moss_image_utils, flux2_vae, moss_image_train_utils
    require(callable(moss_image_utils.load_moss_image_model) and callable(flux2_vae.load_flux2_vae)
            and callable(moss_image_train_utils.generate_latents), "MOSS の関数がありません。")
    w = torch.nn.Parameter(torch.ones(2, 4096))
    opt = torch.optim.Adam([w], lr=0.05, foreach=False)
    accumulate(dummy, w, batches[0], torch.Generator().manual_seed(42), config)
    require((w.grad[:, 0] != 0).all() and (w.grad[:, 1:] == 0).all(), "絵柄別の勾配")
    opt.step()
    run = Run(config)
    run.step = 1
    snapshot(run, sig, names, dict.fromkeys(names, 1), w, opt)
    state = run.path / "state.safetensors"
    w2 = torch.nn.Parameter(torch.zeros_like(w))
    opt2 = torch.optim.Adam([w2], lr=0.05, foreach=False)
    require(restore(state, sig, w2, opt2, 3) == 1 and torch.equal(w, w2), "再開時の重み")
    for param, optim in ((w, opt), (w2, opt2)):
        optim.zero_grad(set_to_none=True)
        param.sum().backward()
        optim.step()
    require(torch.equal(w, w2), "更新再開後の Adam")
    print("OK  kohya 関数、疑似入力の勾配、保存後の再開")
    base = save_table(folder / "base.safetensors", ["demo"], {"demo": 2}, torch.zeros(1, 4096))
    out = merge_tables(base, run.last_table[1], folder / "combined.safetensors")
    result = export_table(out, folder / "copy.safetensors")
    require(inspect_table(result)["artists"] == ["demo", *names], "辞書の結合")
    require(torch.equal(load_file(str(result))["weight"][:1], torch.zeros(1, 4096)), "元の重みの保持")
    try:
        export_table(out, result)
    except FileExistsError:
        pass
    else:
        raise RuntimeError("上書き防止")
    print("OK  結合、元の行の保持、新規書き出し、上書き防止")
    # Load the installed plugin's pure data module without executing its ComfyUI node registry.
    directory = COMFY / "custom_nodes/kromoss_artist_embeddings"
    if not (directory / "artist_store.py").is_file():
        print("SKIP  ComfyUI ノードが未検出です。確認する場合は KAT_COMFYUI を設定してください。")
        return
    package = types.ModuleType("_kat_local_node")
    package.__path__ = [str(directory)]
    sys.modules[package.__name__] = package
    store = importlib.import_module(package.__name__ + ".artist_store")
    weight, vocab = store.load_table_and_vocab(result)
    require(store.lookup_artist(vocab, "@art a") == 1, "ComfyUI の名前解決")
    parsed, _ = store.parse_artists("@絵柄B", vocab, unknown_mode="error")
    original = torch.zeros(1, 2, 4096)
    new = store.apply_artist_prefix_to_conditioning([[original, {}]], weight, parsed)
    require(new[0][0].shape == (1, 3, 4096) and torch.equal(new[0][0][0, 0], weight[2]),
            "ComfyUI の絵柄挿入")
    print("OK  インストール済み ComfyUI ノードによる読み込み・名前検索・絵柄挿入")
    del weight, new
    sys.modules.pop(store.__name__, None)
    sys.modules.pop(package.__name__, None)
    del store, package
    gc.collect()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="kat-cpu-") as folder:
        check(Path(folder))
    print("PASS  CPU で実施した項目を確認しました。SKIP の項目、実モデルの学習・生成は未確認です。")
