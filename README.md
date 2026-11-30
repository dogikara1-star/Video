# Piramitler nasıl yapıldı: yerel AI belgesel videosu

Tamamen ücretsiz ve yerel bir pipeline:
**SDXL (RealVisXL V5)** ile her sahne için başlangıç görseli →
**WAN 2.2 I2V 14B (GGUF Q4 + Lightx2v LoRA, iki aşamalı sampler)** ile 5 sn'lik klipler →
`vo_*.wav` seslendirmelerine göre kurgu + `timing.json`'dan İngilizce altyazı → tek MP4.

- 10 sahne, **36 klip** (sahne başına 2-4 klip), `pipeline/shots.py` içinde.
- Çıktı: yaklaşık **2:59** (178.6 sn), 1280×720, 24 fps, gömülü altyazı ve ayrıca açılıp kapatılabilen İngilizce altyazı izi.

## Gereksinimler

| | Minimum | Not |
|---|---|---|
| GPU | NVIDIA, 8 GB VRAM | 8 GB için 832×480, 81 kare ayarı doğrulanmış çalışma noktası |
| RAM | 16 GB (32 GB önerilir) | İki 14B Q4 modeli (~9 GB'ın her biri) RAM'e boşaltılır |
| Disk | ~40 GB boş | modeller ~35 GB |
| Yazılım | Python 3.10+, git, ffmpeg | ffmpeg PATH'te olmalı |

## Adımlar

```bash
# 1. GPU / VRAM kontrolü
nvidia-smi
python pipeline/check_gpu.py

# 2. ComfyUI + ComfyUI-GGUF kurulumu (./ComfyUI içine, kendi venv'i ile)
python pipeline/setup_comfyui.py
#    Zaten ComfyUI'n varsa (ör. Windows portable): COMFY_DIR=<...\ComfyUI> ayarla,
#    custom_nodes içine https://github.com/city96/ComfyUI-GGUF klonla ve gguf paketini kur.

# 2b. Modeller (Hugging Face, ücretsiz, ~35 GB, yarıda kalırsa kaldığı yerden devam eder)
python pipeline/download_models.py              # Q4_K_M
#    VRAM 8 GB'tan azsa: --quant Q3_K_M

# ComfyUI'ı başlat (ayrı terminalde açık kalsın)
ComfyUI/venv/bin/python ComfyUI/main.py          # Windows: ComfyUI\venv\Scripts\python.exe ComfyUI\main.py

# 3. Başlangıç görselleri (SDXL, 36 görsel; 8 GB'ta görsel başına ~20-40 sn)
python pipeline/gen_images.py
#    Beğenmediğin görseli yeniden üret:  python pipeline/gen_images.py --only boat_02 --seed 7

# 5. TEST: tek klip (title_01). Süre, çözünürlük, tepe VRAM ve kalan klipler için tahmini süre yazdırılır
python pipeline/gen_clips.py --test
#    -> output/clips/title_01.mp4   (onayladıktan sonra:)

# 4. Tüm klipler (var olanları atlar; yarıda kesilirse tekrar çalıştır)
python pipeline/gen_clips.py

# 6. Kurgu + altyazı + tek MP4
python pipeline/assemble.py                     # -> output/final/pyramids.mp4 (+ .en.srt)
python pipeline/assemble.py --height 1080 --interp    # 1080p, 16->24 fps hareket interpolasyonu
```

Klipler bitmeden de `assemble.py` çalışır: eksik klip yerine görselin yavaş zoom'lu
hâli konur. Böylece kurguyu ve altyazıyı erkenden önizleyebilirsin.

## WAN 2.2 ayarları (8 GB)

`workflows/wan22_i2v_api.json` (ComfyUI API formatı):

| Düğüm | Ayar |
|---|---|
| `UnetLoaderGGUF` ×2 | WAN 2.2 I2V A14B **HighNoise** ve **LowNoise**, Q4_K_M |
| `LoraLoaderModelOnly` ×2 | Lightx2v I2V 14B rank32. High modelde **3.0**, low modelde **1.5** |
| `ModelSamplingSD3` ×2 | shift **8** |
| `KSamplerAdvanced` 1 | high, adım **0→3 / 6**, CFG 1, euler, simple, kalan gürültüyü ikinci aşamaya aktarır (leftover noise açık) |
| `KSamplerAdvanced` 2 | low, adım **3→6**, add_noise kapalı |
| `WanImageToVideo` | **832×480, 81 kare** (16 fps'te 5.06 sn) |

**OOM durumunda:** `gen_clips.py` aynı klibi otomatik olarak bir alt çözünürlükte tekrar
dener (720p → 540p → **480p** → 360p). Çalışan çözünürlüğü `output/clips/_res.txt`
dosyasına yazar ve sonraki klipler oradan başlar. Varsayılan başlangıç 480p'dir
(8 GB'ta doğrulanmış nokta). Daha yükseğini denemek için: `--res 540p`.
CFG, adım sayısı, shift ve LoRA güçleri Lightx2v'ye bağlı olduğu için değiştirilmemeli.

## Dosyalar

```
pack/                 seslendirme paketi (vo_*.wav, timing.json, script.py)
workflows/            ComfyUI API-format workflow'ları (SDXL görsel, WAN 2.2 I2V)
pipeline/config.py    yollar, model adları, WAN ayarları (COMFY_URL / COMFY_DIR / WAN_RES ile ezilebilir)
pipeline/shots.py     36 çekim: görsel istemi + hareket istemi + seed
pipeline/*.py         check_gpu, setup_comfyui, download_models, gen_images, gen_clips, assemble
output/               (git dışında) images/, clips/, final/
```

Uzak bir ComfyUI kullanmak için: `COMFY_URL=http://<ip>:8188 python pipeline/gen_clips.py`.

## Model lisansları

Tümü açık ağırlıklı ve ücretsiz indirilebilir (WAN 2.2: Apache 2.0). Videoyu ticari
olarak yayınlayacaksan her modelin Hugging Face sayfasındaki lisansı kontrol et.
