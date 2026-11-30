"""Step 6: lay clips under the narration, add English subtitles, export one MP4.

Timeline: each scene lasts as long as its vo_<scene>.wav plus a short
pause; the scene's clips split that time evenly. A clip longer than its
slot is trimmed, a shorter one is slowed down slightly (at most ~15%).
Subtitles come from timing.json, shifted to each scene's start, with long
sentences split into readable two-line cues.

If a clip hasn't been generated yet, its start image is used with a slow
Ken Burns zoom instead, so you can preview the whole edit early.

  python pipeline/assemble.py
  python pipeline/assemble.py --height 1080 --interp     # 1080p, motion-interpolated to 24 fps
"""
import argparse
import json
import math
import shutil
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from config import CLIPS, FINAL, IMAGES, PACK
from shots import SCENE_ORDER, all_shots

LEAD = 0.5      # silence before the first line
GAP = 0.7       # pause after each scene's narration
TAIL = 1.5      # extra hold at the very end
FPS = 24
MAX_CUE_CHARS = 84
LINE_CHARS = 42


def ff(*args, cwd=None):
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *map(str, args)], check=True, cwd=cwd)


def duration(p):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                          "-of", "csv=p=0", str(p)], text=True))


# ---------------------------------------------------------------- timeline
def build_timeline(timing):
    """Returns list of dicts: scene, start, length, vo, shots[(sid, start, length)]."""
    shots_by_scene = {}
    for sid, scene, i, shot in all_shots():
        shots_by_scene.setdefault(scene, []).append(sid)
    t = 0.0
    out = []
    for k, scene in enumerate(SCENE_ORDER):
        vo = PACK / f"vo_{scene}.wav"
        vo_dur = duration(vo)
        lead = LEAD if k == 0 else 0.0
        tail = TAIL if k == len(SCENE_ORDER) - 1 else 0.0
        length = lead + vo_dur + GAP + tail
        sids = shots_by_scene[scene]
        # snap slot boundaries to whole frames so segments add up exactly
        bounds = [round((t + length * j / len(sids)) * FPS) / FPS for j in range(len(sids) + 1)]
        out.append(dict(scene=scene, start=t, voice_at=t + lead, length=length, vo=vo,
                        shots=[(sid, bounds[j], bounds[j + 1] - bounds[j]) for j, sid in enumerate(sids)]))
        t = bounds[-1]
    return out, t


# ---------------------------------------------------------------- subtitles
def split_sentence(text, start, end):
    """Split a long sentence into <=MAX_CUE_CHARS cues, timed by character count."""
    if len(text) <= MAX_CUE_CHARS:
        chunks = [text]
    else:
        n = math.ceil(len(text) / (MAX_CUE_CHARS - 4))
        words = text.split()
        target = len(text) / n
        chunks, cur = [], ""
        for w in words:
            cand = (cur + " " + w).strip()
            # break at a natural pause once we're near the target length
            if cur and len(chunks) < n - 1 and (len(cand) > MAX_CUE_CHARS or
                                                (len(cur) >= target * 0.75 and cur[-1] in ",;:")):
                chunks.append(cur)
                cur = w
            else:
                cur = cand
        chunks.append(cur)
    total = sum(len(c) for c in chunks)
    cues, t = [], start
    for c in chunks:
        d = (end - start) * len(c) / total
        cues.append((t, t + d, "\n".join(textwrap.wrap(c, LINE_CHARS)) if len(c) > LINE_CHARS else c))
        t += d
    return cues


def srt_time(s):
    ms = int(round(s * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def write_srt(timeline, timing, dest):
    lines, n = [], 0
    for sc in timeline:
        for text, s, e in timing[sc["scene"]]["sents"]:
            for cs, ce, ctext in split_sentence(text, sc["voice_at"] + s, sc["voice_at"] + e):
                n += 1
                lines += [str(n), f"{srt_time(cs)} --> {srt_time(ce)}", ctext, ""]
    dest.write_text("\n".join(lines), encoding="utf-8")
    return n


# ---------------------------------------------------------------- video
def render_segment(sid, slot, w, h, interp, dest):
    clip, img = CLIPS / f"{sid}.mp4", IMAGES / f"{sid}.png"
    cover = f"scale={w}:{h}:force_original_aspect_ratio=increase:flags=lanczos,crop={w}:{h},setsar=1"
    frames = round(slot * FPS)
    if clip.exists():
        src = duration(clip)
        stretch = max(1.0, slot / src)            # slow down only if the slot is longer
        rate = f"minterpolate=fps={FPS}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1" if interp else f"fps={FPS}"
        vf = f"setpts={stretch:.4f}*PTS,{rate},{cover},tpad=stop_mode=clone:stop=12,trim=end_frame={frames},setpts=PTS-STARTPTS"
        ff("-i", clip, "-vf", vf, "-an", "-c:v", "libx264", "-crf", "14", "-preset", "medium",
           "-pix_fmt", "yuv420p", "-r", FPS, dest)
        return "clip" if stretch < 1.16 else f"clip (slowed {stretch:.2f}x)"
    if img.exists():
        zw, zh = w * 2, h * 2   # upscale first so zoompan doesn't jitter
        vf = (f"scale={zw}:{zh}:force_original_aspect_ratio=increase,crop={zw}:{zh},"
              f"zoompan=z='1+0.08*on/{frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={w}x{h}:fps={FPS},setsar=1")
        ff("-loop", "1", "-i", img, "-vf", vf, "-frames:v", frames, "-c:v", "libx264", "-crf", "16",
           "-pix_fmt", "yuv420p", "-r", FPS, dest)
        return "still (no clip yet)"
    ff("-f", "lavfi", "-i", f"color=c=0x202020:s={w}x{h}:r={FPS}", "-frames:v", frames,
       "-c:v", "libx264", "-pix_fmt", "yuv420p", dest)
    return "MISSING (grey)"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--height", type=int, default=720, choices=[480, 720, 1080])
    ap.add_argument("--interp", action="store_true", help="motion-interpolate 16 fps clips to 24 fps (slower)")
    ap.add_argument("--no-burn", action="store_true", help="don't burn subtitles in (soft track only)")
    ap.add_argument("--out", default="pyramids.mp4")
    a = ap.parse_args()
    h = a.height
    w = {480: 854, 720: 1280, 1080: 1920}[h]

    timing = json.loads((PACK / "timing.json").read_text())
    timeline, total = build_timeline(timing)
    FINAL.mkdir(parents=True, exist_ok=True)
    srt = FINAL / (Path(a.out).stem + ".en.srt")
    n_cues = write_srt(timeline, timing, srt)

    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        concat = []
        for sc in timeline:
            print(f"{sc['scene']:8s} {sc['start']:6.2f}s  len {sc['length']:5.2f}s  ({len(sc['shots'])} clips)")
            for sid, start, slot in sc["shots"]:
                seg = td / f"{sid}.mp4"
                kind = render_segment(sid, slot, w, h, a.interp, seg)
                print(f"   {sid:11s} {slot:4.2f}s  {kind}")
                concat.append(f"file '{seg.as_posix()}'")
        (td / "list.txt").write_text("\n".join(concat))
        ff("-f", "concat", "-safe", "0", "-i", td / "list.txt", "-c", "copy", td / "video.mp4")

        # narration: each vo_*.wav delayed to its scene's start, mixed into one track
        inputs, filters = [], []
        for k, sc in enumerate(timeline):
            inputs += ["-i", sc["vo"]]
            ms = int(round(sc["voice_at"] * 1000))
            filters.append(f"[{k}:a]aresample=48000,aformat=channel_layouts=stereo,adelay={ms}|{ms}[a{k}]")
        mix = "".join(f"[a{k}]" for k in range(len(timeline)))
        filters.append(f"{mix}amix=inputs={len(timeline)}:normalize=0:dropout_transition=0,apad,atrim=0:{total:.3f}[aout]")
        ff(*inputs, "-filter_complex", ";".join(filters), "-map", "[aout]", "-c:a", "pcm_s16le", td / "voice.wav")

        # final: fades, burned-in subtitles (+ soft English track), AAC audio
        shutil.copy(srt, td / "subs.srt")
        vf = f"fade=t=in:st=0:d=0.6,fade=t=out:st={total - 1.2:.3f}:d=1.2"
        if not a.no_burn:
            style = (f"FontName=Arial,FontSize={18 if h >= 720 else 16},PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,"
                     "BackColour=&H80000000,BorderStyle=1,Outline=1.6,Shadow=0.8,MarginV=28")
            vf += f",subtitles=subs.srt:force_style='{style}'"
        dest = FINAL / a.out
        ff("-i", "video.mp4", "-i", "voice.wav", "-i", "subs.srt",
           "-map", "0:v", "-map", "1:a", "-map", "2:s",
           "-vf", vf, "-c:v", "libx264", "-crf", "18", "-preset", "slow", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "192k", "-c:s", "mov_text", "-metadata:s:s:0", "language=eng",
           "-t", f"{total:.3f}", "-movflags", "+faststart", dest.resolve(), cwd=td)

    print(f"\n{dest}  ({duration(dest):.2f}s, {w}x{h}, {n_cues} subtitle cues)\nSubtitles also saved as {srt}")


if __name__ == "__main__":
    main()
