"""Japanese, local-only desktop interface. CUDA work runs in a separate process."""
from __future__ import annotations

import ctypes
import json
import os
from pathlib import Path
import queue
import subprocess
import sys
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk
import traceback

from settings import (HOME, LAST, EMBEDDINGS, defaults, parse, read_config, save_json,
                      check_paths, FIELDS, LIMITS)
from trainer import PREFIX, resolve_resume
from tables import inspect_table, merge_tables, export_table, name_key

BG, CARD, NAV, INK, MUTED, LINE = "#f3f5f6", "#ffffff", "#142d30", "#143135", "#50676a", "#dce5e6"
ACCENT, LIGHT, TEAL, WARM = "#086856", "#e3f3eb", "#a1edce", "#b14c2e"
FONT = "Yu Gothic UI"
TENSORS = [("Safetensors", "*.safetensors")]
JSON = [("JSON", "*.json")]
STAGES = dict(text="Qwen キャッシュ", image="VAE キャッシュ", model="モデルの準備", preview="プレビュー生成")


def frame(parent, color=None, **options):
    return tk.Frame(parent, bg=color or parent.cget("bg"), **options)


def label(parent, text="", size=10, color=INK, bold=False, **options):
    return tk.Label(parent, text=text, anchor="w", fg=color, bg=parent.cget("bg"),
                    font=(FONT, size, "bold" if bold else "normal"), **options)


def button(parent, text, command, kind="normal", **opts):
    fg, bg = {"primary": ("white", ACCENT), "normal": (INK, "#e8eff0"),
              "alert": ("#913922", "#fce9e0"), "rail": ("white", "#28484b"),
              "ghost": (ACCENT, CARD)}[kind]
    return tk.Button(parent, text=text, font=(FONT, 10, "bold"), fg=fg, bg=bg,
                     activeforeground=INK, activebackground=TEAL, bd=0, relief="flat",
                     disabledforeground="#94a6a8", highlightthickness=0,
                     cursor="hand2", padx=13, pady=7, command=command, **opts)


def panel(parent, title, hint=""):
    outer = frame(parent, CARD, highlightthickness=1, highlightbackground=LINE)
    outer.pack(fill="x", pady=(0, 14))
    body = frame(outer)
    body.pack(fill="x", padx=20, pady=(14, 18))
    label(body, title, 12, bold=True).pack(fill="x")
    if hint:
        label(body, hint, 10, MUTED, justify="left").pack(fill="x", pady=(2, 4))
    return body


def entry(parent, var, width=16):
    return tk.Entry(parent, textvariable=var, font=(FONT, 11), bg="#fbfcfd", fg=INK, width=width,
                    relief="flat", highlightthickness=1, highlightbackground="#cbd9d9",
                    highlightcolor=ACCENT, insertbackground=ACCENT, selectbackground=ACCENT)


def pick_row(parent, title, var, folder=False, filetypes=TENSORS, on_change=None):
    row = frame(parent)
    row.pack(fill="x", pady=(9, 0))
    label(row, title, 10, bold=True, width=16).pack(side="left")
    field = entry(row, var)
    field.pack(side="left", fill="x", expand=True, ipady=5)

    def choose():
        p = Path(var.get() or HOME).expanduser()
        start = p if p.is_dir() else p.parent
        kwargs = dict(parent=parent, title=title, initialdir=str(start if start.is_dir() else HOME))
        picked = (filedialog.askdirectory(**kwargs, mustexist=True) if folder
                  else filedialog.askopenfilename(**kwargs, filetypes=filetypes))
        if picked:
            var.set(str(Path(picked)))
            field.xview_moveto(1)
            if on_change:
                on_change()
    button(row, "参照", choose).pack(side="left", padx=(8, 0))
    field.after_idle(lambda: field.xview_moveto(1))
    return field


def open_folder(folder):
    if folder and Path(folder).is_dir():
        os.startfile(str(Path(folder).resolve()))
    else:
        messagebox.showinfo("保存先", "フォルダは学習開始時に作成されます。")


def duration(seconds):
    if seconds < 0 or seconds > 1e8:
        return "—"
    minutes, sec = divmod(int(seconds), 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours:d}h {minutes:02d}m" if hours else f"{minutes:d}m {sec:02d}s"


def table(parent, headings, rows):
    container = frame(parent)
    container.pack(fill="x", pady=(10, 2))
    names = [h[0] for h in headings]
    widget = ttk.Treeview(container, columns=names, show="headings", height=rows, selectmode="browse")
    for name, width in headings:
        widget.column(name, width=width, stretch=name == names[0], anchor="w" if name == names[0] else "center")
        widget.heading(name, text=name)
    scroll = ttk.Scrollbar(container, orient="vertical", command=widget.yview)
    widget.config(yscrollcommand=scroll.set)
    scroll.pack(side="right", fill="y")
    widget.pack(side="left", fill="both", expand=True)
    return widget


class Studio(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Kromoss   /   Artist Trainer")
        self.configure(bg=BG)
        self.geometry(f"{min(1180, self.winfo_screenwidth()-38)}x{min(860, self.winfo_screenheight()-85)}")
        self.minsize(880, 570)
        self.option_add("*Font", (FONT, 10))
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("Treeview", font=(FONT, 10), rowheight=29, background=CARD, fieldbackground=CARD,
                        foreground=INK, borderwidth=0, bordercolor=LINE)
        style.configure("Treeview.Heading", font=(FONT, 10, "bold"), foreground=MUTED, background=BG,
                        relief="flat", padding=(6, 5))
        style.map("Treeview", background=[("selected", LIGHT)], foreground=[("selected", ACCENT)])
        style.configure("Horizontal.TProgressbar", background=ACCENT, troughcolor="#e3ecec",
                        borderwidth=0, thickness=8, lightcolor=ACCENT, darkcolor=ACCENT)
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.vars = {k: (tk.BooleanVar(value=v) if isinstance(v, bool) else tk.StringVar(value=str(v)))
                     for k, v in defaults().items()}
        if LAST.is_file():
            try:
                self.set_values(read_config(LAST))
            except (ValueError, OSError):
                pass
        self.events = queue.Queue()
        self.busy = False
        self.mode = ""
        self.run_dir = self.last_table = self.preview_path = None
        self.paused = self.stopping = self.closing = False
        self.points = []
        self.image = None
        self.views = {}
        self.titles = ("データセット", "学習設定", "モデル", "学習モニター", "絵柄テーブル")
        self.tabs = []
        self.stage = tk.StringVar(value="待機中")
        self.summary = tk.StringVar(value="画像フォルダを選んで「一覧を更新」を押してください。")
        self.progress_text = tk.StringVar(value="開始すると、ここに進捗が表示されます。")
        self.base = tk.StringVar(value=str(EMBEDDINGS / "artist_embeddings_nolora.safetensors"))
        self.add = tk.StringVar()
        self.filter = tk.StringVar()
        self.table_info = None
        self.build()
        self.show(0)
        self.bind_all("<MouseWheel>", self.wheel, add="+")
        self.after(100, self.drain)

    def build(self):
        rail = frame(self, NAV, width=198)
        rail.pack(side="left", fill="y")
        rail.pack_propagate(False)
        brand = frame(rail)
        brand.pack(fill="x", padx=18, pady=(28, 28))
        icon = tk.Canvas(brand, width=36, height=34, bg=NAV, highlightthickness=0)
        icon.pack(side="left", padx=(0, 8))
        for i, p in enumerate(("#447c70", "#64bb9f", TEAL)):
            x = 2+i*10
            icon.create_polygon(x, 28, x+7, 28, x+12, 6+i*3, x+5, 6+i*3, fill=p)
        label(brand, "Kromoss", 18, "white", True).pack(side="left")
        label(rail, "ARTIST   /   TRAINER", 9, TEAL, True).pack(fill="x", padx=21, pady=(0, 15))
        for i, text in enumerate(self.titles):
            tab = tk.Button(rail, text=f"{i+1:02d}    {text}", bd=0, relief="flat", cursor="hand2",
                            anchor="w", font=(FONT, 11, "bold"), padx=12, pady=11,
                            activebackground="#315856", activeforeground="white",
                            command=lambda i=i: self.show(i))
            tab.pack(fill="x", padx=10, pady=2)
            self.tabs.append(tab)
        label(rail, "SD-SCRIPTS    0.13.1", 9, "#adc4c5", True).pack(side="bottom", padx=18, pady=16)
        button(rail, "使い方を開く", self.help_window, "rail").pack(
            side="bottom", fill="x", padx=15, pady=(6, 0))
        button(rail, "出力先を開く", lambda: open_folder(self.run_dir or self.vars["output"].get()), "rail").pack(
            side="bottom", fill="x", padx=15)
        main = frame(self)
        main.pack(side="right", fill="both", expand=True)
        top = frame(main)
        top.pack(fill="x", padx=24, pady=(18, 14))
        self.heading = label(top, size=18, bold=True)
        self.heading.pack(side="left")
        button(top, "設定を保存", self.save_settings).pack(side="right")
        button(top, "読み込み", self.load_settings).pack(side="right", padx=(0, 6))
        bottom = frame(main, CARD, highlightthickness=1, highlightbackground=LINE)
        bottom.pack(side="bottom", fill="x")
        self.start_btn = button(bottom, "学習を開始   →", lambda: self.start("train"), "primary")
        self.start_btn.pack(side="right", padx=(4, 20), pady=13)
        self.resume_btn = button(bottom, "途中から再開", self.resume)
        self.resume_btn.pack(side="right", padx=4)
        self.check_btn = button(bottom, "設定を確認", lambda: self.start("check"))
        self.check_btn.pack(side="right", padx=4)
        label(bottom, textvariable=self.stage, size=11, color=ACCENT, bold=True).pack(
            side="left", padx=18, fill="x", expand=True)
        body = frame(main)
        body.pack(fill="both", expand=True)
        self.canvas = tk.Canvas(body, bg=BG, highlightthickness=0, yscrollincrement=24)
        bar = ttk.Scrollbar(body, orient="vertical", command=self.canvas.yview)
        bar.pack(side="right", fill="y")
        self.canvas.configure(yscrollcommand=bar.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        self.content = frame(self.canvas, BG)
        self.win = self.canvas.create_window(0, 0, anchor="nw", window=self.content)
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(self.win, width=e.width))
        self.content.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        for i, layout in enumerate((self.data_view, self.train_view, self.model_view, self.live_view, self.table_view)):
            view = frame(self.content)
            self.views[i] = view
            layout(view)
        self.vars["dataset"].trace_add("write", self.invalidate)
        self.vars["single_name"].trace_add("write", self.invalidate)
        self.set_busy(False)

    def wheel(self, event):
        if self.focus_displayof() is None:
            return
        if event.widget.winfo_class() not in ("Text", "Treeview", "TCombobox"):
            self.canvas.yview_scroll(-int(event.delta / 120) * 3, "units")

    def help_window(self):
        window = tk.Toplevel(self)
        window.title("Artist Trainer   /   使い方")
        window.geometry("790x650")
        window.configure(bg=CARD)
        body = tk.Text(window, bg=CARD, fg=INK, wrap="char", font=(FONT, 11),
                       padx=22, pady=14, relief="flat", spacing3=5)
        scroll = ttk.Scrollbar(window, orient="vertical", command=body.yview)
        scroll.pack(side="right", fill="y")
        body.config(yscrollcommand=scroll.set)
        body.pack(fill="both", expand=True)
        body.tag_configure("title", font=(FONT, 14, "bold"), foreground=ACCENT, spacing1=10)
        body.tag_configure("code", background=LIGHT, foreground=NAV)
        code = False
        for line in (HOME / "README.md").read_text(encoding="utf-8").splitlines():
            if line.startswith("~~~"):
                code = not code
                continue
            if line.startswith("#"):
                body.insert("end", line.lstrip("# ") + "\n", "title")
            else:
                body.insert("end", line.replace(chr(96), "") + "\n", "code" if code else ())
        body.configure(state="disabled")

    def show(self, target):
        for i, view in self.views.items():
            view.pack_forget()
            self.tabs[i].configure(bg="#26514d" if target == i else NAV,
                                   fg=TEAL if target == i else "#ccdede")
        self.views[target].pack(fill="x", padx=(24, 10), pady=(0, 8))
        self.heading.configure(text=self.titles[target])
        self.canvas.yview_moveto(0)

    def fields(self, parent, keys):
        row = frame(parent)
        row.pack(fill="x", pady=(9, 0))
        for j, spec in enumerate(keys):
            key, title, options = (spec, FIELDS[spec], None) if isinstance(spec, str) else spec
            chunk = frame(row)
            row.columnconfigure(j, weight=1, uniform="cells")
            chunk.grid(row=0, column=j, sticky="ew", padx=(0, 12 if j < len(keys) - 1 else 0))
            label(chunk, title, color=MUTED).pack(fill="x", pady=(0, 3))
            if options:
                inp = ttk.Combobox(chunk, textvariable=self.vars[key], state="readonly",
                                   values=options, font=(FONT, 11), width=6)
                inp.bind("<MouseWheel>", lambda e: "break")
            else:
                inp = entry(chunk, self.vars[key], width=7)
            inp.pack(fill="x", ipady=5)

    def data_view(self, page):
        p = panel(page, "学習画像", "直下に画像を置くと 1 絵柄、サブフォルダに分けるとフォルダ名ごとに 1 絵柄です。")
        pick_row(p, "画像フォルダ", self.vars["dataset"], True)
        self.fields(p, [("single_name", "直下の画像に付ける絵柄名", None),
                        ("fallback_caption", "同名の .txt がないときの説明", None)])
        p = panel(page, "絵柄の一覧")
        row = frame(p)
        row.pack(fill="x", pady=(5, 0))
        self.scan_btn = button(row, "一覧を更新", lambda: self.start("scan"))
        self.scan_btn.pack(side="right")
        label(row, textvariable=self.summary, color=MUTED).pack(fill="x", expand=True, side="left")
        self.artists = table(p, [("ComfyUI の名前", 300), ("画像", 100), ("説明なし", 100)], 5)
        hint = label(p, "同じ絵柄で題材の異なる画像を揃え、説明には被写体や場面を書きます。", color=MUTED)
        hint.pack(fill="x", pady=(4, 0))
        p = panel(page, "保存先", "開始するたびに新しい実行フォルダを作成します。")
        pick_row(p, "出力フォルダ", self.vars["output"], True)
        self.fields(p, [("name", "ファイル名の先頭", None)])

    def choose_steps(self):
        lower, upper = LIMITS["steps"]
        count = simpledialog.askinteger(
            "更新回数を手動入力",
            f"絵柄ごとの更新回数（{lower:,} ～ {upper:,} 回、カンマなし）\n"
            "保存間隔とプレビュー間隔はそのまま使います。",
            parent=self, initialvalue=self.vars["steps"].get(),
            minvalue=lower, maxvalue=upper,
        )
        if count is not None:
            self.vars["steps"].set(str(count))

    def train_view(self, page):
        p = panel(page, "学習プラン", "1 更新で全絵柄から 1 枚ずつ使用します。同時処理枚数は同じ縦横サイズでまとめられる上限です。")
        row = frame(p)
        row.pack(fill="x", pady=(8, 0))
        for title, steps, save, preview in (("動作確認  ·  2 回", 2, 1, 0),
                                            ("試作  ·  1,000 回", 1000, 200, 0),
                                            ("長時間  ·  20,000 回", 20000, 1000, 0)):
            button(row, title, lambda n=steps, s=save, p=preview:
                   self.set_values(dict(steps=n, save_every=s, preview_every=p))).pack(side="left", padx=(0, 6))
        button(row, "手動入力…", self.choose_steps, "ghost").pack(side="left")
        self.fields(p, [("resolution", "解像度の目安", (512, 768, 1024)), "steps", "batch", "save_every"])
        self.fields(p, ["lr", ("schedule", "学習率の変化", ("wsd", "constant")), "seed", "max_grad"])
        label(p, "wsd は最後の 10% で減衰。勾配上限 0 は制限なし、保存間隔 0 でも最終結果は保存します。",
              9, MUTED).pack(fill="x", pady=(8, 0))
        p = panel(page, "プレビュー", "間隔 0 は手動のみ。空欄は先頭の絵柄、* はすべてを同じシードで生成します。")
        self.fields(p, ["preview_every", ("preview_artist", "対象の絵柄名", None), "preview_steps", "preview_cfg", "preview_shift"])
        self.fields(p, [("preview_prompt", "プロンプト", None)])
        self.fields(p, [("negative_prompt", "ネガティブ", None)])
        p = panel(page, "詳細設定", "MOSS の時刻分布と、絵柄ごとのベクトル初期値を調整します。")
        self.fields(p, ["logit_mean", "logit_std", "init_std"])

    def model_view(self, page):
        p = panel(page, "Kromoss v3", "DiT と Qwen は固定します。追加の絵柄ベクトルだけを FP32 で更新します。")
        for key, title in (("dit", "DiT"), ("te", "Qwen3.5"), ("vae", "FLUX.2 VAE"),
                           ("tokenizer", "Tokenizer"), ("backend", "sd-scripts")):
            pick_row(p, title, self.vars[key], key in ("tokenizer", "backend"))
        p = panel(page, "メモリとキャッシュ", "GPU 番号は CUDA の 0 始まりです。初回のみ画像と説明文を別々に変換します。")
        self.fields(p, ["gpu"])
        tk.Checkbutton(p, text="勾配チェックポイントを使う（計算をやり直して VRAM を節約）",
                       variable=self.vars["gradient_checkpointing"], bg=CARD, fg=INK,
                       activebackground=CARD, anchor="w").pack(fill="x", pady=(10, 0))
        pick_row(p, "キャッシュ", self.vars["cache"], True)
        button(p, "モデルのパスを初期値に戻す",
               lambda: self.set_values({k: defaults()[k] for k in ("dit","te","vae","backend","tokenizer")})).pack(
                   anchor="w", pady=(12, 0))

    def live_view(self, page):
        p = panel(page, "進行状況")
        label(p, textvariable=self.progress_text, color=MUTED).pack(fill="x", pady=(6, 8))
        self.bar = ttk.Progressbar(p, maximum=1.0, value=0.0)
        self.bar.pack(fill="x")
        row = frame(p)
        row.pack(fill="x", pady=(12, 10))
        self.numbers = {}
        for i, key in enumerate(("更新", "Loss", "画像 / 秒", "残り目安", "最大 VRAM")):
            chunk = frame(row)
            row.columnconfigure(i, weight=1, uniform="stats")
            chunk.grid(row=0, column=i, sticky="ew")
            label(chunk, key, 9, MUTED).pack(anchor="w")
            self.numbers[key] = label(chunk, "—", 12, bold=True)
            self.numbers[key].pack(anchor="w")
        row = frame(p)
        row.pack(fill="x")
        self.controls = {}
        for cmd, title in (("pause", "一時停止"), ("save", "今の重みを保存"), ("preview", "今の絵柄を見る"),
                           ("stop", "保存して終了")):
            self.controls[cmd] = button(row, title, lambda k=cmd: self.control(k),
                                        "alert" if cmd == "stop" else "normal")
            self.controls[cmd].pack(side="left", padx=(0, 6))
        self.details = tk.StringVar(value="Loss グラフは直近 240 更新を表示します。")
        p = panel(page, "学習曲線とプレビュー")
        row = frame(p)
        row.pack(fill="x", pady=(9, 0))
        self.thumb = tk.Label(row, bg="#e6efec", fg=MUTED, text="生成待ち", cursor="hand2")
        self.thumb.pack(side="right", padx=(14, 0), ipadx=0, ipady=0)
        self.blank_image = tk.PhotoImage(width=172, height=172)
        self.thumb.configure(image=self.blank_image, compound="center")
        self.thumb.bind("<Button-1>", lambda e: os.startfile(str(self.preview_path)) if self.preview_path else None)
        self.chart = tk.Canvas(row, bg="#f5f9f8", highlightthickness=0, height=174, width=300)
        self.chart.pack(side="left", fill="both", expand=True)
        self.chart.bind("<Configure>", lambda e: self.plot())
        label(p, textvariable=self.details, size=9, color=MUTED).pack(fill="x", pady=(6, 0))
        p = panel(page, "ログ")
        self.console = tk.Text(p, height=8, wrap="word", relief="flat", state="disabled", padx=10, pady=8,
                               font=(FONT, 10), bg=NAV, fg="#d0eae3", selectbackground=ACCENT)
        self.console.pack(fill="x", pady=(8, 0))
        row = frame(p)
        row.pack(fill="x", pady=(9, 0))
        button(row, "ログをコピー", self.copy_log).pack(side="left")
        button(row, "保存した絵柄を確認   →", self.last_result).pack(side="right")

    def table_view(self, page):
        p = panel(page, "ComfyUI に渡す絵柄", "学習した .safetensors を選びます。再開専用の state.safetensors は使用できません。")
        self.file_summary = tk.StringVar(value="テーブルを選択してください。")
        pick_row(p, "絵柄テーブル", self.add, on_change=self.inspect)
        row = frame(p)
        row.pack(fill="x", pady=(9, 0))
        button(row, "読み取る", self.inspect).pack(side="left")
        label(row, "名前を検索", color=MUTED).pack(side="left", padx=(18, 5))
        entry(row, self.filter, 15).pack(side="left", fill="x", expand=True, ipady=5)
        button(row, "@名をコピー", self.copy_artist).pack(side="right", padx=(8, 0))
        self.vocab = table(p, [("登録名", 300), ("画像枚数", 100)], 5)
        self.vocab.bind("<Double-1>", lambda e: self.copy_artist())
        self.filter.trace_add("write", lambda *_: self.filter_artists())
        self.add.trace_add("write", self.invalidate_file)
        label(p, textvariable=self.file_summary, color=MUTED).pack(fill="x", pady=(7, 9))
        self.export_btn = button(p, "単独で書き出す…", lambda: self.publish(False), "primary")
        self.export_btn.pack(anchor="w")
        p = panel(page, "既存テーブルと結合", "元のファイルを保持し、新しいファイルに書き出します。公式版を含む場合は CC BY-NC 4.0 が適用されます。")
        pick_row(p, "既存テーブル", self.base)
        self.replace = tk.BooleanVar(value=False)
        row = frame(p)
        row.pack(fill="x", pady=(10, 0))
        tk.Checkbutton(row, text="同名の絵柄は新しい方を採用", variable=self.replace, bg=CARD,
                       fg=INK, activebackground=CARD).pack(side="left")
        self.merge_btn = button(row, "結合して書き出す…", lambda: self.publish(True))
        self.merge_btn.pack(side="right")

    def set_values(self, config):
        for k, val in config.items():
            if k in self.vars:
                self.vars[k].set(val)

    def values(self):
        return parse({k: v.get() for k, v in self.vars.items()})

    def save_settings(self):
        try:
            c = self.values()
            path = filedialog.asksaveasfilename(parent=self, title="設定を保存", filetypes=JSON,
                                                defaultextension=".json", initialfile=c["name"] + ".json")
            if path:
                save_json(path, c)
        except Exception as e:
            self.error(e)

    def load_settings(self):
        if self.busy:
            return self.show(3)
        path = filedialog.askopenfilename(parent=self, title="設定を読み込む", filetypes=JSON)
        if path:
            try:
                self.set_values(read_config(path))
                self.show(0)
            except Exception as e:
                self.error(e)

    def invalidate(self, *_):
        self.summary.set("「一覧を更新」で画像と説明文の件数を確認できます。")
        self.artists.delete(*self.artists.get_children())

    def invalidate_file(self, *_):
        self.table_info = None
        self.vocab.delete(*self.vocab.get_children())
        self.file_summary.set("テーブルを選択してください。")

    def inspect(self):
        try:
            self.table_info = inspect_table(Path(self.add.get()))
            self.filter.set("")
            self.file_summary.set(f"{len(self.table_info['artists']):,} 絵柄    /    4,096 次元    /    辞書 SHA-256 一致")
            return True
        except Exception as e:
            self.invalidate_file()
            self.error(e)
            return False

    def filter_artists(self):
        self.vocab.delete(*self.vocab.get_children())
        if self.table_info:
            needle = name_key(self.filter.get())
            for name in self.table_info["artists"]:
                if needle in name_key(name):
                    self.vocab.insert("", "end", values=("@" + name, self.table_info["counts"][name]))

    def copy_artist(self):
        sel = self.vocab.selection()
        if sel:
            text = self.vocab.item(sel[0], "values")[0]
            self.clipboard_clear()
            self.clipboard_append(text)
            self.file_summary.set(f"{text} をコピーしました。ComfyUI の下段の絵柄欄に貼り付けてください。")

    def copy_log(self):
        self.clipboard_clear()
        self.clipboard_append(self.console.get("1.0", "end-1c"))

    def last_result(self):
        if self.last_table:
            self.add.set(str(self.last_table))
            self.show(4)
            self.inspect()
        else:
            messagebox.showinfo("絵柄テーブル", "初回の重み保存後に利用できます。")

    def publish(self, merge):
        if self.busy or not self.inspect():
            return
        source, base = Path(self.add.get()), Path(self.base.get())
        replace = bool(self.replace.get())
        if merge and not base.is_file():
            return self.error("結合元の .safetensors を選んでください。")
        title = "結合したテーブルの保存先" if merge else "絵柄テーブルの保存先"
        result = filedialog.asksaveasfilename(
            parent=self, title=title, filetypes=TENSORS, defaultextension=".safetensors",
            initialdir=str(EMBEDDINGS if EMBEDDINGS.is_dir() else HOME),
            initialfile=("combined-" if merge else "") + source.name)
        if not result:
            return
        if Path(result).exists():
            return self.error("既存のファイルを保護するため、新しい名前で保存してください。")
        if merge and replace and not messagebox.askyesno("同名の絵柄", "結合先では重複する絵柄のベクトルを入れ替えます。続けますか？"):
            return
        def work():
            try:
                dst = (merge_tables(base, source, Path(result), replace) if merge
                       else export_table(source, Path(result)))
                self.events.put(dict(event="published", path=str(dst)))
            except Exception as exc:
                self.events.put(dict(event="error", text=str(exc)))
            finally:
                self.events.put(dict(event="exit", code=0))
        self.set_busy(True, "publish")
        self.stage.set("テーブルを保存中")
        threading.Thread(target=work, daemon=True).start()

    def plot(self):
        c = self.chart
        c.delete("all")
        w, h = c.winfo_width(), c.winfo_height()
        if w < 100 or h < 60:
            return
        if not self.points:
            c.create_text(w/2, h/2, text="更新ごとの Loss", fill=MUTED, font=(FONT, 10))
            return
        vals = self.points[-240:]
        lo, hi = min(vals), max(vals)
        if hi == lo:
            lo, hi = max(0, lo - 0.005), hi + 0.005
        for i in range(5):
            y = 16 + i * (h - 32) / 4
            c.create_text(8, y, text=f"{hi-(hi-lo)*i/4:.4f}", anchor="w", fill=MUTED, font=("Segoe UI", 9))
            c.create_line(60, y, w-12, y, fill="#dfeae7")
        xy = [(60 + i * (w-72) / max(1, len(vals)-1), 16 + (hi-v) * (h-32) / (hi-lo))
              for i, v in enumerate(vals)]
        if len(xy) > 1:
            c.create_line(*[z for pt in xy for z in pt], width=1.6, fill=ACCENT)
        x, y = xy[-1]
        c.create_oval(x-3, y-3, x+3, y+3, fill=ACCENT, outline="")

    def log(self, msg):
        self.console.configure(state="normal")
        self.console.insert("end", str(msg).rstrip() + "\n")
        if int(self.console.index("end-1c").split(".")[0]) > 1200:
            self.console.delete("1.0", "100.0")
        self.console.see("end")
        self.console.configure(state="disabled")

    def error(self, message):
        messagebox.showerror("Kromoss Artist Trainer", str(message), parent=self)

    def set_busy(self, value, mode=""):
        self.busy, self.mode = value, mode
        for b in (self.start_btn, self.resume_btn, self.check_btn, self.scan_btn, self.merge_btn, self.export_btn):
            b.configure(state="disabled" if value else "normal")
        for b in self.controls.values():
            b.configure(state="disabled")
        self.controls["pause"].configure(text="一時停止")

    def resume(self):
        path = filedialog.askopenfilename(parent=self, title="実行フォルダの state.safetensors を選択",
                                          initialdir=str(self.run_dir or self.vars["output"].get()),
                                          filetypes=[("再開情報", "state.safetensors"), *TENSORS])
        if path:
            try:
                path = resolve_resume(path)
                self.set_values(read_config(path.parent / "config.json"))
                self.start("train", path)
            except Exception as e:
                self.error(e)

    def start(self, mode, resume=None):
        if self.busy:
            return
        try:
            c = self.values()
            check_paths(c, mode != "scan")
            args = [sys.executable, "-B", "-X", "utf8", "-u", str(HOME / "trainer.py"), "--stdio-config"]
            if mode == "train":
                if Path(c["backend"]) != Path(defaults()["backend"]).resolve():
                    if not messagebox.askyesno("学習コードの確認", "次の場所にある Python コードを読み込みます。\n"
                                              + c["backend"] + "\n信頼するフォルダですか？"):
                        return
                    args.append("--accept-backend")
                if resume:
                    args.extend(["--resume", str(resume)])
                text = "前回の設定で再開" if resume else "新規学習"
                if not messagebox.askokcancel(text,
                        f"{c['dataset']}\n\n{c['resolution']} px    ·    {c['steps']:,} 更新 / 絵柄    ·    GPU {c['gpu']}\n"
                        f"保存先    {c['output']}\n\n新しい実行フォルダで開始します。"):
                    return
            else:
                args.append("--" + mode)
            save_json(LAST, c)
            env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
            proc = subprocess.Popen(args, cwd=HOME, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                    text=True, encoding="utf-8", errors="replace", stdin=subprocess.PIPE,
                                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except Exception as e:
            return self.error(e)
        self.set_busy(True, mode)
        self.stage.set("画像を確認中")
        self.finished = False
        if mode == "train":
            self.show(3)
            self.paused = self.stopping = False
            self.run_dir = self.last_table = self.preview_path = None
            self.points.clear()
            self.progress_text.set("画像とキャプションを読み込み中")
            self.bar["value"] = 0
            for stat in self.numbers.values():
                stat.configure(text="—")
            self.thumb.configure(image=self.blank_image, text="生成待ち")
            self.details.set("初回のキャッシュ作成には時間がかかります。")
            self.plot()
            self.log(f"\n{time.strftime('%H:%M:%S')}    {c['name']}    GPU {c['gpu']}")
        def read():
            try:
                # Each worker receives its own immutable launch settings, even with two windows open.
                with proc.stdin:
                    proc.stdin.write(json.dumps(c, ensure_ascii=False))
                with proc.stdout:
                    for line in proc.stdout:
                        msg = dict(event="log", text=line)
                        if line.startswith(PREFIX):
                            try:
                                msg = json.loads(line[len(PREFIX):])
                            except ValueError:
                                pass
                        self.events.put(msg)
            finally:
                self.events.put(dict(event="exit", code=proc.wait()))
        threading.Thread(target=read, daemon=True).start()

    def control(self, command):
        if not self.busy or not self.run_dir or self.mode != "train" or self.stopping:
            return
        try:
            target = self.run_dir / "control" / command
            if command == "pause" and target.exists():
                target.unlink(missing_ok=True)
                self.controls["pause"].configure(text="一時停止")
                self.stage.set("再開中")
            else:
                target.touch()
                if command == "pause":
                    self.controls["pause"].configure(text="再開")
                    self.stage.set("一時停止の予約")
                elif command == "stop":
                    self.stopping = True
                    self.stage.set("終了処理中")
                    for b in self.controls.values():
                        b.configure(state="disabled")
                else:
                    self.log(("プレビュー" if command == "preview" else "保存") +
                             "を予約しました。次の更新後に実行します。")
        except OSError as e:
            self.error(e)

    def handle(self, msg):
        event = msg["event"]
        text = msg.get("text", "")
        if event == "log":
            self.log(text)
        elif event == "dataset":
            self.artists.delete(*self.artists.get_children())
            rows = msg["artists"]
            for item in rows:
                self.artists.insert("", "end", values=("@" + item["name"], item["count"], item["missing"]))
            self.summary.set(f"{len(rows):,} 絵柄    /    {sum(a['count'] for a in rows):,} 枚    /    "
                             f"説明なし {sum(a['missing'] for a in rows):,} 枚")
        elif event == "run":
            self.run_dir = Path(msg["path"])
            self.log(f"保存先    {self.run_dir}")
            self.stage.set("学習環境を準備中")
            for b in self.controls.values():
                b.configure(state="normal")
            if self.closing:
                self.control("stop")
        elif event == "paused":
            self.paused = msg["paused"]
            self.stage.set("一時停止中" if self.paused else "再開中")
        elif event == "progress":
            if not self.stopping:
                self.stage.set(STAGES.get(msg["stage"], msg["stage"]))
            self.progress_text.set(f"{msg['current']:,} / {msg['total']:,}    {text}"[:95])
            self.bar["value"] = msg["current"] / max(1, msg["total"])
        elif event == "metric":
            if not self.stopping:
                self.stage.set("学習中")
            self.progress_text.set(f"{msg['step'] / msg['total']:.1%}     延べ {msg['images']:,} 枚    "
                                   f"学習率 {msg['lr']:.5g}    平均勾配ノルム {msg['grad']:.4g}")
            self.bar["value"] = msg["step"] / msg["total"]
            vals = (f"{msg['step']:,} / {msg['total']:,}", f"{msg['loss']:.5f}", f"{msg['speed']:.2f}",
                    duration(msg["eta"]), f"{msg['vram']:.1f} GB")
            for label_widget, value in zip(self.numbers.values(), vals):
                label_widget.configure(text=value)
            self.points = self.points[-239:] + [msg["loss"]]
            self.plot()
        elif event == "saved":
            self.last_table = Path(msg["path"])
            self.add.set(str(self.last_table))
            self.log(f"保存    {self.last_table.name}")
        elif event == "preview":
            from PIL import Image, ImageTk
            self.preview_path = Path(msg["path"])
            with Image.open(self.preview_path) as p:
                p.thumbnail((172, 172), Image.Resampling.LANCZOS)
                self.image = ImageTk.PhotoImage(p.copy())
            self.thumb.configure(image=self.image, text="")
            self.details.set(f"@{msg['name']}    {msg['step']:,} 更新    画像をクリックすると原寸で開きます。")
            self.log(f"生成    {self.preview_path.name}    @{msg['name']}")
        elif event == "published":
            self.stage.set("書き出し完了")
            messagebox.showinfo("書き出し完了", f"{msg['path']}\n\nComfyUI の一覧を更新し、絵柄ノードのファイル欄で選択してください。")
        elif event in ("done", "stopped", "error"):
            self.finished = True
            self.log(text)
            if event == "error":
                self.stage.set("エラー")
                self.error(text)
            elif self.mode in ("scan", "check"):
                self.stage.set("集計完了" if self.mode == "scan" else "パスと画像を確認済み")
                self.show(0)
            else:
                self.stage.set("完了" if event == "done" else "停止しました")
                self.progress_text.set(text)
                if event == "done":
                    self.bar["value"] = 1
        elif event == "exit":
            if self.mode != "publish" and not self.finished:
                self.stage.set("異常終了")
                self.show(3)
                self.error(f"処理が終了しました（コード {msg['code']}）。ログを確認してください。")
            self.set_busy(False)
            if self.closing:
                self.destroy()

    def drain(self):
        try:
            for _ in range(120):
                self.handle(self.events.get_nowait())
                if self.closing and not self.busy:
                    return
        except queue.Empty:
            pass
        except Exception:
            self.log(traceback.format_exc())
        self.after(110, self.drain)

    def close(self):
        if self.busy and self.mode == "train":
            if not self.closing and messagebox.askyesno("終了", "保存して終了しますか？ 最初の更新前は重みが保存されません。"):
                self.closing = True
                self.control("stop")
            return
        if self.busy:
            return messagebox.showinfo("処理中", "処理の終了後に閉じてください。")
        self.destroy()


if __name__ == "__main__":
    if os.name == "nt":
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except (AttributeError, OSError):
            pass
    Studio().mainloop()
