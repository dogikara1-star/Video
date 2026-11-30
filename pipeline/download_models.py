"""Download every model the two workflows need into ComfyUI/models/.

All files are free, open-weight models on Hugging Face (~35 GB total).
File names inside the repos are discovered via the Hugging Face API by
pattern, so a renamed upload doesn't break the script; they are saved
under the fixed local names in config.MODELS. Downloads resume if
interrupted.

  python pipeline/download_models.py
  python pipeline/download_models.py --quant Q3_K_M     # smaller unet for <8 GB
"""
import argparse
import json
import re
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from config import COMFY_DIR, MODELS

HF = "https://huggingface.co"

# key -> (repo, folder in repo, regex for the file, fallback exact path)
SOURCES = {
    "wan_high": ("QuantStack/Wan2.2-I2V-A14B-GGUF", "HighNoise", r"HighNoise.*{q}\.gguf$",
                 "HighNoise/Wan2.2-I2V-A14B-HighNoise-{q}.gguf"),
    "wan_low": ("QuantStack/Wan2.2-I2V-A14B-GGUF", "LowNoise", r"LowNoise.*{q}\.gguf$",
                "LowNoise/Wan2.2-I2V-A14B-LowNoise-{q}.gguf"),
    "lightx2v": ("Kijai/WanVideo_comfy", "Lightx2v", r"lightx2v_I2V_14B_480p.*rank32.*\.safetensors$",
                 "Lightx2v/lightx2v_I2V_14B_480p_cfg_step_distill_rank32_bf16.safetensors"),
    "umt5": ("Comfy-Org/Wan_2.1_ComfyUI_repackaged", "split_files/text_encoders",
             r"umt5_xxl_fp8_e4m3fn_scaled\.safetensors$",
             "split_files/text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors"),
    "wan_vae": ("Comfy-Org/Wan_2.1_ComfyUI_repackaged", "split_files/vae", r"wan_2\.1_vae\.safetensors$",
                "split_files/vae/wan_2.1_vae.safetensors"),
    "sdxl": ("SG161222/RealVisXL_V5.0", "", r"RealVisXL_V5\.0_fp16\.safetensors$",
             "RealVisXL_V5.0_fp16.safetensors"),
}


def find_file(repo, folder, pattern, fallback):
    try:
        url = f"{HF}/api/models/{repo}/tree/main/{folder}".rstrip("/")
        files = [f["path"] for f in json.load(urllib.request.urlopen(url, timeout=30)) if f["type"] == "file"]
        hits = [p for p in files if re.search(pattern, p, re.I)]
        if hits:
            return sorted(hits, key=len)[0]
        print(f"  ! no match for /{pattern}/ in {repo}/{folder}; available: {files[:10]}")
    except Exception as e:
        print(f"  ! could not list {repo} ({e}); using known path")
    return fallback


def download(url, dest: Path):
    part = dest.with_suffix(dest.suffix + ".part")
    have = part.stat().st_size if part.exists() else 0
    req = urllib.request.Request(url, headers={"Range": f"bytes={have}-"} if have else {})
    with urllib.request.urlopen(req, timeout=60) as r:
        if have and r.status != 206:
            have = 0  # server ignored Range, restart
        total = int(r.headers.get("Content-Length", 0)) + have
        with open(part, "ab" if have else "wb") as f:
            done = have
            while chunk := r.read(8 << 20):
                f.write(chunk)
                done += len(chunk)
                if total:
                    print(f"\r  {done / 2**30:6.2f} / {total / 2**30:.2f} GB", end="", flush=True)
    print()
    part.rename(dest)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quant", default="Q4_K_M", help="WAN unet quant: Q3_K_M, Q4_0, Q4_K_M, Q5_K_M, Q6_K, Q8_0")
    ap.add_argument("--skip-sdxl", action="store_true")
    a = ap.parse_args()
    if not COMFY_DIR.exists():
        sys.exit(f"{COMFY_DIR} not found. Run setup_comfyui.py first or set COMFY_DIR.")

    for key, (sub, local) in MODELS.items():
        if key == "sdxl" and a.skip_sdxl:
            continue
        repo, folder, pattern, fallback = SOURCES[key]
        if key.startswith("wan_") and key != "wan_vae":
            pattern, fallback = pattern.format(q=a.quant), fallback.format(q=a.quant)
            if a.quant != "Q4_K_M":
                print(f"  note: {local} will hold the {a.quant} weights (name kept so workflows match)")
        dest = COMFY_DIR / "models" / sub / local
        if dest.exists():
            print(f"have {sub}/{local}")
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        path = find_file(repo, folder, pattern, fallback)
        print(f"get  {repo}/{path}\n  -> {dest}")
        download(f"{HF}/{repo}/resolve/main/{path}", dest)
    print("\nAll models in place.")


if __name__ == "__main__":
    main()
