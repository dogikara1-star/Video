"""Steps 4-5: turn each start frame into a 5 s WAN 2.2 clip.

  python pipeline/gen_clips.py --test            # ONE clip (title_01), prints timing + VRAM
  python pipeline/gen_clips.py                   # all missing clips
  python pipeline/gen_clips.py --only ramp_03 --redo
  python pipeline/gen_clips.py --res 720p        # try higher res (falls back on OOM)

On an out-of-memory error the clip is retried one step down the
resolution ladder (720p -> 540p -> 480p -> 360p). The resolution that
worked is remembered in output/clips/_res.txt so later clips start there.
"""
import argparse
import copy
import json
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import comfy_client as cc
from config import (CLIPS, IMAGES, WORKFLOWS, MODELS, RESOLUTIONS, RES_LADDER, DEFAULT_RES,
                    WAN_FPS, WAN_FRAMES, WAN_STEPS, WAN_SPLIT, WAN_CFG, WAN_SHIFT, LORA_HIGH, LORA_LOW)
from shots import all_shots, MOTION_NEGATIVE

RES_FILE = CLIPS / "_res.txt"


def build(shot, image_name, res, frames, seed):
    w, h = RESOLUTIONS[res]
    wf = copy.deepcopy(json.loads((WORKFLOWS / "wan22_i2v_api.json").read_text()))
    wf["1"]["inputs"]["unet_name"] = MODELS["wan_high"][1]
    wf["2"]["inputs"]["unet_name"] = MODELS["wan_low"][1]
    wf["3"]["inputs"].update(lora_name=MODELS["lightx2v"][1], strength_model=LORA_HIGH)
    wf["4"]["inputs"].update(lora_name=MODELS["lightx2v"][1], strength_model=LORA_LOW)
    wf["5"]["inputs"]["shift"] = WAN_SHIFT
    wf["6"]["inputs"]["shift"] = WAN_SHIFT
    wf["7"]["inputs"]["clip_name"] = MODELS["umt5"][1]
    wf["8"]["inputs"]["vae_name"] = MODELS["wan_vae"][1]
    wf["9"]["inputs"]["text"] = f"{shot['motion']}, realistic, cinematic, smooth natural motion"
    wf["10"]["inputs"]["text"] = MOTION_NEGATIVE
    wf["11"]["inputs"]["image"] = image_name
    wf["12"]["inputs"].update(width=w, height=h, length=frames)
    for nid, start, end in (("13", 0, WAN_SPLIT), ("14", WAN_SPLIT, 10000)):
        wf[nid]["inputs"].update(noise_seed=seed, steps=WAN_STEPS, cfg=WAN_CFG,
                                 start_at_step=start, end_at_step=end)
    return wf


class VramWatcher(threading.Thread):
    """Samples nvidia-smi once a second to report peak VRAM use."""

    def __init__(self):
        super().__init__(daemon=True)
        self.peak = None
        self.stop = threading.Event()

    def run(self):
        if not shutil.which("nvidia-smi"):
            return
        while not self.stop.is_set():
            try:
                out = subprocess.check_output(
                    ["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"], text=True)
                used = int(out.split()[0])
                self.peak = max(self.peak or 0, used)
            except Exception:
                pass
            self.stop.wait(1.0)


def frames_to_mp4(frame_paths, dest: Path, fps=WAN_FPS):
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        for k, p in enumerate(frame_paths):
            shutil.copy(p, Path(td) / f"f_{k:04d}.png")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i", str(Path(td) / "f_%04d.png"),
                        "-c:v", "libx264", "-crf", "16", "-preset", "slow", "-pix_fmt", "yuv420p", str(dest)], check=True)


def generate(sid, shot, res, frames, seed):
    """Run one clip; walk down the resolution ladder on OOM. Returns (res_used, seconds, peak_MB)."""
    img = IMAGES / f"{sid}.png"
    if not img.exists():
        raise SystemExit(f"Missing start image {img}. Run gen_images.py first.")
    image_name = cc.upload_image(img, f"{sid}.png")
    ladder = RES_LADDER[RES_LADDER.index(res):]
    for r in ladder:
        watcher = VramWatcher()
        watcher.start()
        t = time.time()
        try:
            entry = cc.run(build(shot, image_name, r, frames, seed), timeout=4 * 3600)
        except cc.ComfyError as e:
            watcher.stop.set()
            if e.oom and r != ladder[-1]:
                print(f"  OOM at {r} ({RESOLUTIONS[r][0]}x{RESOLUTIONS[r][1]}) -> retrying lower")
                cc.free_memory()
                time.sleep(3)
                continue
            raise
        watcher.stop.set()
        secs = time.time() - t
        with tempfile.TemporaryDirectory() as td:
            paths = [cc.download(im, Path(td) / f"{k:04d}.png") for k, im in enumerate(cc.output_images(entry))]
            frames_to_mp4(paths, CLIPS / f"{sid}.mp4")
        return r, secs, watcher.peak
    raise RuntimeError("unreachable")


def probe_duration(p):
    out = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                   "-of", "csv=p=0", str(p)], text=True)
    return float(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", action="store_true", help="generate only the first shot as a test")
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--redo", action="store_true")
    ap.add_argument("--res", choices=RES_LADDER, help="starting resolution (default: last working one, else 480p)")
    ap.add_argument("--frames", type=int, default=WAN_FRAMES, help="must be 4n+1; 81 = 5 s at 16 fps")
    ap.add_argument("--seed", type=int)
    a = ap.parse_args()
    if (a.frames - 1) % 4:
        sys.exit("--frames must be 4n+1 (e.g. 49, 65, 81)")

    if not cc.is_up():
        sys.exit(f"ComfyUI is not reachable at {cc.COMFY_URL}. Start it first (see README).")
    name, total, free = cc.vram_info()
    print(f"GPU: {name}  VRAM {total:.1f} GB total, {free:.1f} GB free")
    CLIPS.mkdir(parents=True, exist_ok=True)
    res = a.res or (RES_FILE.read_text().strip() if RES_FILE.exists() else DEFAULT_RES)

    todo = [s for s in all_shots() if (not a.only or s[0] in a.only)]
    if a.test:
        todo = todo[:1]
        a.redo = True
    t_all = time.time()
    done = 0
    for sid, scene, i, shot in todo:
        dest = CLIPS / f"{sid}.mp4"
        if dest.exists() and not a.redo:
            print(f"skip {sid} (exists)")
            continue
        print(f"gen  {sid} at {res} ...", flush=True)
        used, secs, peak = generate(sid, shot, res, a.frames, a.seed if a.seed is not None else shot["seed"])
        if used != res:
            res = used
        RES_FILE.write_text(res)
        done += 1
        w, h = RESOLUTIONS[used]
        peak_s = f", peak VRAM {peak / 1024:.2f} GB" if peak else ""
        print(f"ok   {sid}  {w}x{h}, {probe_duration(dest):.2f}s clip, rendered in {secs / 60:.1f} min{peak_s}")
        if a.test:
            print(f"\nTEST CLIP: {dest}\nStart image: {IMAGES / (sid + '.png')}")
            remaining = sum(1 for _ in all_shots()) - 1
            print(f"Estimate for the remaining {remaining} clips: ~{remaining * secs / 3600:.1f} h at this setting.")
    if done > 1:
        print(f"\n{done} clips in {(time.time() - t_all) / 60:.1f} min")


if __name__ == "__main__":
    main()
