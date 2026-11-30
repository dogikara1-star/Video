"""Shared settings for the pyramid video pipeline.

Everything that differs per machine can be overridden with environment
variables, so the same code runs on Windows, Linux, or against a ComfyUI
running on another computer.
"""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PACK = ROOT / "pack"                       # vo_*.wav, timing.json, script.py
WORKFLOWS = ROOT / "workflows"
OUT = ROOT / "output"
IMAGES = OUT / "images"                    # SDXL start frames, <shot_id>.png
CLIPS = OUT / "clips"                      # WAN 2.2 clips, <shot_id>.mp4
FINAL = OUT / "final"

COMFY_URL = os.environ.get("COMFY_URL", "http://127.0.0.1:8188")
COMFY_DIR = Path(os.environ.get("COMFY_DIR", ROOT / "ComfyUI"))

# Local file names the workflows expect. download_models.py saves the
# downloaded files under exactly these names.
MODELS = {
    "wan_high": ("unet", "wan2.2_i2v_high_noise_14B_Q4_K_M.gguf"),
    "wan_low": ("unet", "wan2.2_i2v_low_noise_14B_Q4_K_M.gguf"),
    "lightx2v": ("loras", "lightx2v_I2V_14B_480p_cfg_step_distill_rank32_bf16.safetensors"),
    "umt5": ("text_encoders", "umt5_xxl_fp8_e4m3fn_scaled.safetensors"),
    "wan_vae": ("vae", "wan_2.1_vae.safetensors"),
    "sdxl": ("checkpoints", "RealVisXL_V5.0_fp16.safetensors"),
}

# WAN 2.2 operating point for 8 GB VRAM. These are tied to the Lightx2v
# distillation LoRA: change resolution/frames for VRAM, never CFG/steps.
WAN_FPS = 16
WAN_FRAMES = 81                 # 81 / 16 fps = 5.06 s per clip
WAN_STEPS = 6
WAN_SPLIT = 3                   # high-noise does steps 0-3, low-noise 3-6
WAN_CFG = 1.0
WAN_SHIFT = 8.0
LORA_HIGH = 3.0
LORA_LOW = 1.5

# Resolution ladder: when a run OOMs the next one down is tried.
RESOLUTIONS = {
    "720p": (1280, 720),
    "540p": (960, 544),
    "480p": (832, 480),         # verified 8 GB working point
    "360p": (640, 368),
}
RES_LADDER = ["720p", "540p", "480p", "360p"]
DEFAULT_RES = os.environ.get("WAN_RES", "480p")

# SDXL start frames, same aspect as 832x480 (1.73:1).
SDXL_W, SDXL_H = 1216, 704
