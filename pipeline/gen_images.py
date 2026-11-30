"""Step 3: generate a photoreal start frame for every shot with SDXL.

  python pipeline/gen_images.py               # all missing images
  python pipeline/gen_images.py --only title_01 boat_02
  python pipeline/gen_images.py --redo        # overwrite existing
  python pipeline/gen_images.py --only boat_02 --seed 7   # re-roll one
"""
import argparse
import copy
import json
import sys
import time

sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent))
import comfy_client as cc
from config import IMAGES, WORKFLOWS, SDXL_W, SDXL_H, MODELS
from shots import all_shots, STYLE, IMAGE_NEGATIVE


def build(shot, seed):
    wf = copy.deepcopy(json.loads((WORKFLOWS / "sdxl_image_api.json").read_text()))
    wf["1"]["inputs"]["ckpt_name"] = MODELS["sdxl"][1]
    wf["2"]["inputs"]["text"] = f"{shot['image']}, {STYLE}"
    wf["3"]["inputs"]["text"] = IMAGE_NEGATIVE
    wf["4"]["inputs"].update(width=SDXL_W, height=SDXL_H)
    wf["5"]["inputs"]["seed"] = seed
    return wf


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", help="shot ids, e.g. title_01")
    ap.add_argument("--redo", action="store_true")
    ap.add_argument("--seed", type=int, help="override seed (for re-rolling)")
    a = ap.parse_args()

    if not cc.is_up():
        sys.exit(f"ComfyUI is not reachable at {cc.COMFY_URL}. Start it first (see README).")
    IMAGES.mkdir(parents=True, exist_ok=True)

    for sid, scene, i, shot in all_shots():
        if a.only and sid not in a.only:
            continue
        dest = IMAGES / f"{sid}.png"
        if dest.exists() and not a.redo and not a.seed:
            print(f"skip {sid} (exists)")
            continue
        t = time.time()
        entry = cc.run(build(shot, a.seed if a.seed is not None else shot["seed"]))
        cc.download(cc.output_images(entry)[0], dest)
        print(f"ok   {sid}  {time.time() - t:5.1f}s  -> {dest}")


if __name__ == "__main__":
    main()
