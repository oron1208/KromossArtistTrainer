"""Kromoss Artist Trainer — paths, validation and configuration (no CUDA imports)."""
from __future__ import annotations

import json
import math
import os
from pathlib import Path
import re
import uuid

HOME = Path(__file__).resolve().parent
BACKEND = Path(os.getenv("KAT_SD_SCRIPTS") or HOME / "sd-scripts").expanduser().resolve()
COMFY = Path(os.getenv("KAT_COMFYUI") or HOME.parent / "ComfyUI").expanduser().resolve()
MODELS = COMFY / "models"
EMBEDDINGS = MODELS / "embeddings"
HF_HOME = Path(os.getenv("HF_HOME") or Path.home() / ".cache/huggingface")
TOKEN_ROOT = Path(os.getenv("HF_HUB_CACHE") or HF_HOME / "hub") / "models--OpenMOSS-Team--MOSS-Image-Base/snapshots"
LAST = HOME / "settings.local.json"


def tokenizer_path():
    if os.getenv("KAT_TOKENIZER"):
        return str(Path(os.environ["KAT_TOKENIZER"]).expanduser().resolve())
    if (HOME / "models/tokenizer/tokenizer.json").is_file():
        return str(HOME / "models/tokenizer")
    for file in sorted(TOKEN_ROOT.glob("*/tokenizer/tokenizer.json"), reverse=True):
        if file.with_name("tokenizer_config.json").is_file():
            return str(file.parent)
    return ""


def defaults():
    return dict(
        dataset="", single_name="my_style", fallback_caption="an illustration",
        output=str(HOME / "runs"), cache=str(HOME / "cache"), name="my_artists",
        backend=str(BACKEND),
        dit=str(MODELS / "diffusion_models/kromoss_bf16_OPD-priming.safetensors"),
        te=str(MODELS / "text_encoders/qwen3.5_9b_int8_convrot.safetensors"),
        vae=str(MODELS / "vae/flux2-vae.safetensors"), tokenizer=tokenizer_path(),
        gpu=0, resolution=512, steps=1000, lr=0.05, seed=42, batch=1,
        gradient_checkpointing=True, save_every=200, preview_every=0,
        preview_steps=20, preview_cfg=4.0, preview_shift=5.0,
        preview_prompt="an illustration of a person in a blue coat walking along a sunlit riverside, trees, soft light",
        negative_prompt="watermark, signature, text", preview_artist="",
        logit_mean=-1.09, logit_std=0.95, max_grad=0.0, init_std=0.02,
        schedule="wsd",
    )


LIMITS = dict(
    resolution=(512, 1024), steps=(1, 2_000_000), seed=(0, 2**31 - 1),
    batch=(1, 64), gpu=(0, 127), lr=(1e-8, 5.0), save_every=(0, 2_000_000),
    preview_every=(0, 2_000_000), preview_steps=(1, 150), preview_cfg=(1, 20),
    preview_shift=(0.1, 50), logit_mean=(-5, 5), logit_std=(0.05, 5),
    init_std=(0.00001, 10), max_grad=(0, 10000),
)
FIELDS = dict(steps="更新回数", lr="学習率", seed="シード", batch="同時処理枚数",
              save_every="保存間隔", preview_every="プレビュー間隔", preview_steps="生成ステップ",
              preview_cfg="CFG", preview_shift="シフト", gpu="GPU 番号", logit_mean="Logit 平均",
              logit_std="Logit 標準偏差", init_std="初期値の標準偏差", max_grad="勾配の上限",
              resolution="解像度")
PATHS = ("dataset", "output", "cache", "dit", "te", "vae", "tokenizer", "backend")


def read_config(path):
    data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict) or not data.keys() & {"steps", "dataset", "single_name"}:
        raise ValueError("このツールで保存した学習設定 JSON を選択してください。")
    unknown = set(data) - defaults().keys()
    if unknown:
        raise ValueError("不明な設定項目 " + ", ".join(sorted(unknown)))
    return {**defaults(), **data}


def save_json(path, values):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{uuid.uuid4().hex}.tmp")
    try:
        tmp.write_text(json.dumps(values, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
                       encoding="utf-8")
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def valid_stem(name):
    name = name.strip()
    if (not re.fullmatch(r"[\w][\w .-]{0,79}", name) or name.endswith((".", " "))
            or Path(name).is_reserved()):
        raise ValueError("出力名は80文字以内の文字・数字・空白・_・-・. で指定してください。拡張子は不要です。")
    return name


def parse(values):
    config = defaults()
    for key, default in list(config.items()):
        v = values.get(key, default)
        if key in LIMITS:
            low, high = LIMITS[key]
            try:
                if isinstance(v, bool) or (type(default) is int and isinstance(v, float) and not v.is_integer()):
                    raise ValueError()
                v = type(default)(v)
                if not math.isfinite(v) or not low <= v <= high:
                    raise ValueError()
            except (TypeError, ValueError, OverflowError):
                raise ValueError(f"{FIELDS[key]} は {low} 〜 {high} の範囲で指定してください。") from None
        elif isinstance(default, bool):
            if type(v) is not bool:
                raise ValueError(f"{key} はオンまたはオフを選択してください。")
        elif not isinstance(v, str):
            raise ValueError(f"{key} の形式が不正です。")
        else:
            v = v.strip()
        config[key] = v
    if config["resolution"] not in (512, 768, 1024) or config["schedule"] not in ("wsd", "constant"):
        raise ValueError("解像度または学習率スケジュールの指定を確認してください。")
    config["name"] = valid_stem(config["name"])
    for key in PATHS:
        if config[key]:
            config[key] = str(Path(config[key]).expanduser().resolve())
    return config


def check_paths(config, training=True):
    if not config["dataset"] or not Path(config["dataset"]).is_dir():
        raise ValueError("学習画像のあるフォルダを選んでください。")
    if not training:
        return
    data = Path(config["dataset"])
    for key in ("output", "cache"):
        p = Path(config[key])
        if not config[key] or (p.exists() and not p.is_dir()) or p.is_relative_to(data):
            raise ValueError("保存先とキャッシュは学習用フォルダの外に指定してください。")
    if Path(config["output"]) == Path(config["cache"]):
        raise ValueError("出力とキャッシュには別のフォルダを選んでください。")
    for key, label in (("dit", "Kromoss"), ("te", "Qwen3.5"), ("vae", "VAE")):
        p = Path(config[key])
        if p.suffix.lower() != ".safetensors" or not p.is_file():
            raise ValueError(f"{label} の .safetensors が見つかりません。\n{p}")
    if "w4a8" in Path(config["te"]).name.lower():
        raise ValueError("W4A8 には未対応です。Qwen3.5-9B の int8_convrot または BF16 を指定してください。")
    if not config["backend"] or not (Path(config["backend"]) / "library/moss_image_models.py").is_file():
        raise ValueError("MOSS に対応した sd-scripts v0.13.1 のフォルダを指定してください。")
    if not config["tokenizer"] or not all((Path(config["tokenizer"]) / file).is_file()
                                         for file in ("tokenizer.json", "tokenizer_config.json")):
        raise ValueError("既存の MOSS-Image の tokenizer フォルダを選んでください。自動ダウンロードは行いません。")
    if not config["preview_prompt"]:
        raise ValueError("プレビュー用プロンプトを指定してください。")
