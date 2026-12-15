"""Windows setup and source updates. Runs on stock Python 3.11, before pip install."""
from __future__ import annotations

import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import venv

ROOT = Path(__file__).resolve().parent
BACKEND = ROOT / "sd-scripts"
ENV = ROOT / ".venv"
PYTHON = ENV / "Scripts/python.exe"
REPO = "https://github.com/oron1208/KromossArtistTrainer.git"
KOHYA = "https://github.com/kohya-ss/sd-scripts.git"
KOHYA_TAG = "v0.13.1"
KOHYA_SHA = "88ff6b5391e89822d0463df8769591273d0d28b1"


def git(*args, cwd=ROOT):
    return subprocess.check_output(["git", *args], cwd=cwd, text=True,
                                   encoding="utf-8", errors="replace").strip()


def run(*cmd, cwd=ROOT):
    subprocess.run(cmd, cwd=cwd, check=True)


def require_local(path):
    if path.resolve() != path:
        raise RuntimeError(f"Linked setup path. Use a separate trainer folder: {path}")


def prepare_backend():
    require_local(BACKEND)
    if not BACKEND.exists():
        run("git", "clone", "--depth", "1", "--branch", KOHYA_TAG, KOHYA, BACKEND)
    if (not (BACKEND / ".git").is_dir() or
            git("rev-parse", "HEAD", cwd=BACKEND) != KOHYA_SHA or
            git("status", "--porcelain", "--untracked-files=no", cwd=BACKEND)):
        raise RuntimeError("Expected an unmodified sd-scripts v0.13.1 checkout. "
                           "Keep your copy and install in a fresh trainer folder.")


def prepare_python():
    if os.environ.get("KAT_PYTHON") or os.environ.get("KAT_SD_SCRIPTS"):
        raise RuntimeError("KAT_PYTHON or KAT_SD_SCRIPTS is set. Use start.bat for your "
                           "existing installation, or unset both for dedicated setup.")
    try:
        import tkinter  # noqa: F401
    except ImportError as exc:
        raise RuntimeError("Modify Python 3.11 and include Tcl/Tk and IDLE.") from exc
    require_local(ENV)
    if not ENV.exists():
        venv.create(ENV, with_pip=True)
    require_local(PYTHON)
    if not (ENV / "pyvenv.cfg").is_file() or not PYTHON.is_file():
        raise RuntimeError("Incomplete .venv. Keep your files and use a fresh trainer folder.")
    run(PYTHON, "-I", "-c",
        "from pathlib import Path; import sys, tkinter; "
        "sys.exit(0 if sys.prefix != sys.base_prefix and sys.version_info[:2] == (3,11) "
        "and sys.maxsize > 2**32 and Path(sys.prefix).resolve() == Path(sys.argv[1]) "
        "else 'Expected a local Python 3.11 x64 virtual environment.')", ENV)


def ensure_tokenizer():
    # Use the application's lookup order, including custom HF cache locations.
    sys.path.insert(0, str(ROOT))
    from settings import TOKEN_ROOT, tokenizer_path

    folder = tokenizer_path()
    if not folder:
        run(ENV / "Scripts/hf.exe", "download", "OpenMOSS-Team/MOSS-Image-Base",
            "--include", "tokenizer/*", "--cache-dir", TOKEN_ROOT.parents[1])
        folder = tokenizer_path()
    if not folder or not all((Path(folder) / name).is_file()
                             for name in ("tokenizer.json", "tokenizer_config.json")):
        raise RuntimeError("Tokenizer incomplete. See the manual download in README.md.")
    print(f"Tokenizer: {folder}")


def install():
    print("[1/5] Python 3.11 / .venv")
    prepare_python()
    print("[2/5] kohya-ss/sd-scripts", KOHYA_TAG)
    prepare_backend()
    pip = (PYTHON, "-I", "-m", "pip", "--isolated", "--require-virtualenv", "install")
    print("[3/5] PyTorch 2.11.0 / CUDA 12.8")
    run(*pip, "--upgrade", "pip")
    run(*pip, "torch==2.11.0+cu128", "torchvision==0.26.0+cu128",
        "--index-url", "https://download.pytorch.org/whl/cu128")
    print("[4/5] sd-scripts dependencies and Pillow")
    # requirements.txt includes '-e .' and must run in the backend checkout.
    run(*pip, "-r", "requirements.txt", "Pillow", cwd=BACKEND)
    print("[5/5] MOSS tokenizer")
    ensure_tokenizer()
    print("Setup complete. Open start.bat and select the three model files.")


def attach_zip_history():
    """Adopt a GitHub ZIP only if its tracked files match a published revision."""
    print("Looking up the original ZIP revision on GitHub...")
    with tempfile.TemporaryDirectory(dir=ROOT, prefix=".kat-update-") as tmp:
        checkout = Path(tmp) / "source"
        run("git", "clone", "--no-checkout", "--single-branch", "--branch", "main", REPO, checkout)
        metadata = checkout / ".git"
        require_local(metadata)
        for rev in git("rev-list", "--first-parent", "HEAD", cwd=checkout).splitlines():
            if not git("ls-tree", rev, "--", "kat_setup.py", cwd=checkout):
                continue
            git("read-tree", rev, cwd=checkout)
            # Compare only published files. Never add data from the ZIP folder to Git.
            result = subprocess.run(["git", "--git-dir", metadata, "--work-tree", ROOT,
                                     "diff", "--quiet", rev, "--"], cwd=ROOT)
            if result.returncode == 1:
                continue
            result.check_returncode()
            git("update-ref", "refs/heads/main", rev, cwd=checkout)
            metadata.rename(ROOT / ".git")
            return
    raise RuntimeError("This folder does not match an original ZIP. Preserve your files "
                       "and download a fresh copy. No trainer files were replaced.")


def update():
    if not os.path.lexists(ROOT / ".git"):
        attach_zip_history()
    if (Path(git("rev-parse", "--show-toplevel")).resolve() != ROOT or
            git("branch", "--show-current") != "main" or
            git("remote", "get-url", "origin").removesuffix(".git").lower()
            not in {REPO.removesuffix(".git").lower(), "git@github.com:oron1208/kromossartisttrainer"}):
        raise RuntimeError("Expected a main checkout of " + REPO)
    if git("status", "--porcelain", "--untracked-files=no"):
        raise RuntimeError("Local source changes found. Save your work before updating.")
    run("git", "fetch", "--no-tags", "origin", "main")
    old, new = git("rev-parse", "HEAD"), git("rev-parse", "FETCH_HEAD")
    if old == new:
        print("Already up to date.")
        return
    if subprocess.run(["git", "merge-base", "--is-ancestor", old, new], cwd=ROOT).returncode:
        raise RuntimeError("Local history differs from main. No update applied.")
    run("git", "merge", "--ff-only", "--no-overwrite-ignore", new)
    print("Update complete. Run install.bat again if dependencies changed.")


if __name__ == "__main__":
    try:
        if os.name != "nt" or sys.version_info[:2] != (3, 11) or sys.maxsize < 2**32:
            raise RuntimeError("Use Windows and 64-bit Python 3.11.")
        if not shutil.which("git"):
            raise RuntimeError("Install Git for Windows from https://gitforwindows.org/ and retry.")
        for key in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR"):
            os.environ.pop(key, None)
        if sys.argv[1:] == ["install"]:
            install()
        elif sys.argv[1:] == ["update"]:
            update()
        else:
            raise RuntimeError("Launch install.bat or update.bat.")
    except (OSError, RuntimeError, subprocess.CalledProcessError) as error:
        sys.exit(f"ERROR: {error}")
