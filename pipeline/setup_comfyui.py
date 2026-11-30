"""Step 2: install ComfyUI + ComfyUI-GGUF (if not already installed).

Creates ./ComfyUI with its own virtualenv and CUDA PyTorch. Works on
Windows and Linux. If you already have ComfyUI (e.g. the Windows
portable build), skip this and set COMFY_DIR to its ComfyUI folder;
then only install ComfyUI-GGUF into its custom_nodes (see README).

  python pipeline/setup_comfyui.py              # CUDA 12.8 wheels (RTX 20xx-50xx)
  python pipeline/setup_comfyui.py --cuda cu126
"""
import argparse
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from config import COMFY_DIR


def sh(*cmd, cwd=None):
    print("$", " ".join(map(str, cmd)))
    subprocess.run([str(c) for c in cmd], check=True, cwd=cwd)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cuda", default="cu128")
    a = ap.parse_args()

    if not (COMFY_DIR / "main.py").exists():
        sh("git", "clone", "--depth", "1", "https://github.com/comfyanonymous/ComfyUI.git", COMFY_DIR)
    else:
        print(f"ComfyUI already at {COMFY_DIR}")
    gguf = COMFY_DIR / "custom_nodes" / "ComfyUI-GGUF"
    if not gguf.exists():
        sh("git", "clone", "--depth", "1", "https://github.com/city96/ComfyUI-GGUF.git", gguf)

    venv = COMFY_DIR / "venv"
    py = venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if not py.exists():
        sh(sys.executable, "-m", "venv", venv)
        sh(py, "-m", "pip", "install", "--upgrade", "pip")
        sh(py, "-m", "pip", "install", "torch", "torchvision", "torchaudio",
           "--index-url", f"https://download.pytorch.org/whl/{a.cuda}")
    sh(py, "-m", "pip", "install", "-r", COMFY_DIR / "requirements.txt")
    sh(py, "-m", "pip", "install", "-r", gguf / "requirements.txt")
    sh(py, "-c", "import torch; print('CUDA available:', torch.cuda.is_available(), torch.cuda.get_device_name(0) if torch.cuda.is_available() else '')")

    print(f"\nDone. Start ComfyUI with:\n  {py} {COMFY_DIR / 'main.py'}\n"
          "(add --lowvram if you still hit OOM at 480p), then open http://127.0.0.1:8188")


if __name__ == "__main__":
    main()
