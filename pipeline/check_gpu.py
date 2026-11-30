"""Step 1: report GPU / VRAM / RAM / disk and what settings to use."""
import shutil
import subprocess
import sys

from config import ROOT


def main():
    if not shutil.which("nvidia-smi"):
        sys.exit("nvidia-smi not found: no NVIDIA driver on this machine. WAN 2.2 needs an NVIDIA GPU.")
    out = subprocess.check_output(
        ["nvidia-smi", "--query-gpu=name,memory.total,memory.free,driver_version", "--format=csv,noheader,nounits"],
        text=True).strip().splitlines()[0]
    name, total, free, driver = [x.strip() for x in out.split(",")]
    total_gb = int(total) / 1024
    print(f"GPU     : {name}\nVRAM    : {total_gb:.1f} GB total, {int(free) / 1024:.1f} GB free\nDriver  : {driver}")

    try:
        import psutil
        ram = psutil.virtual_memory().total / 2**30
        print(f"RAM     : {ram:.0f} GB")
        if ram < 32:
            print("  ! Under 32 GB RAM: the two 14B Q4 models (~9 GB each) are offloaded to RAM; "
                  "expect heavy swapping. 32 GB+ recommended, 16 GB works only slowly.")
    except ImportError:
        pass
    disk = shutil.disk_usage(ROOT).free / 2**30
    print(f"Disk    : {disk:.0f} GB free (models need ~35 GB)")

    if total_gb < 7.5:
        rec = "Q3_K_M unet and 360p (set WAN_RES=360p) - below the verified 8 GB setup"
    elif total_gb < 11:
        rec = "Q4_K_M unet, 832x480, 81 frames (verified 8 GB setup)"
    elif total_gb < 20:
        rec = "Q4_K_M or Q5_K_M unet, try --res 540p"
    else:
        rec = "Q6_K/Q8_0 unet possible, try --res 720p"
    print(f"\nRecommended: {rec}")


if __name__ == "__main__":
    main()
