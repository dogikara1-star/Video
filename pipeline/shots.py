"""Shot list: 10 narration scenes, 2-4 clips each (35 clips, ~5 s each).

Each shot has:
  image  - SDXL prompt for the photoreal start frame
  motion - WAN 2.2 prompt describing what moves and how the camera moves
  seed   - fixed so a re-run gives the same frame; change it to re-roll

The clip order inside a scene follows the narration, so the picture lines
up with the sentence being spoken.
"""

STYLE = (
    "photorealistic, cinematic film still, shot on ARRI Alexa, 35mm lens, "
    "natural light, high detail, realistic skin and fabric texture, "
    "historical documentary reconstruction, ancient Egypt Old Kingdom 2560 BC"
)

IMAGE_NEGATIVE = (
    "cartoon, anime, illustration, painting, drawing, 3d render, cgi, video game, "
    "text, letters, watermark, logo, signature, frame, border, "
    "modern clothing, modern buildings, cars, electric lights, metal machinery, cranes, "
    "deformed, distorted, disfigured, extra limbs, extra fingers, bad hands, bad anatomy, "
    "blurry, lowres, jpeg artifacts, oversaturated, plastic skin"
)

MOTION_NEGATIVE = (
    "static image, frozen, still frame, morphing, warping, melting, flicker, "
    "jitter, sudden cuts, blurry, low quality, jpeg artifacts, distorted faces, "
    "deformed hands, extra limbs, text, watermark, subtitles, cartoon, "
    "oversaturated, overexposed, camera shake"
)

WORKERS = "Egyptian workers in white linen kilts, bare-chested, tanned skin"

SHOTS = {
    "title": [
        dict(image=f"aerial view of the Great Pyramid of Giza under construction, top third unfinished, "
                   f"long mudbrick ramps, thousands of tiny {WORKERS}, Nile floodplain in the distance, golden hour",
             motion="slow aerial drone push-in toward the unfinished pyramid, tiny workers moving along the ramps, "
                    "dust drifting in warm light"),
        dict(image="low angle looking up a massive wall of rough limestone blocks rising into a hazy sky, "
                   f"silhouettes of {WORKERS} standing on the top course, sun flare",
             motion="slow camera tilt up along the stone wall, workers on top moving slightly, heat haze"),
        dict(image="the finished Great Pyramid of Giza covered in smooth white limestone casing, gleaming at sunrise, "
                   "empty desert, long shadow, clear sky",
             motion="slow dolly forward across the sand toward the gleaming pyramid, heat shimmer, light grows warmer"),
        dict(image="silhouette of the Great Pyramid against an orange sunset sky, workers walking in a line in the foreground, "
                   "dust in the air",
             motion="slow lateral tracking shot, workers walking past in silhouette, sun slowly sinking behind the pyramid"),
    ],
    "scale": [
        dict(image="close view of rows of huge limestone blocks stacked in courses, each block taller than a man, "
                   f"two {WORKERS} standing next to them for scale, harsh midday sun",
             motion="slow pan along the rows of giant stone blocks, workers glance up, dust in the air"),
        dict(image=f"wide view of hundreds of {WORKERS} hauling stone blocks across the Giza plateau on wooden sledges, "
                   "unfinished pyramid behind them",
             motion="slow tracking shot following the hauling teams, ropes tight, sledges sliding forward, dust kicking up"),
        dict(image=f"{WORKERS} using long wooden levers to set a limestone block into place on a pyramid course, "
                   "sweat, effort, close medium shot",
             motion="workers push down on wooden levers and the stone block shifts into place, slow push-in"),
    ],
    "plan": [
        dict(image="ancient Egyptian surveyors with plumb bobs, wooden set squares and measuring cords leveling a "
                   "flat bedrock surface, early morning light, Giza plateau, white linen robes",
             motion="surveyor stretches a cord taut while another checks a plumb bob, slow dolly sideways"),
        dict(image="night on the Giza plateau, ancient Egyptian priest-astronomer holding a merkhet sighting tool "
                   "toward the northern stars, Milky Way across the sky, oil lamp glow, leveled bedrock base",
             motion="stars slowly turning in the night sky, the priest raises the sighting tool, lamp flame flickers, slow push-in"),
        dict(image=f"{WORKERS} cutting a straight grid of shallow channels into bedrock with copper chisels, "
                   "water reflecting in the channels, sunrise",
             motion="slow crane up revealing the grid of channels, workers chiseling, water glinting"),
    ],
    "quarry": [
        dict(image=f"limestone quarry on the Giza plateau, {WORKERS} cutting a block with copper chisels and wooden mallets, "
                   "pale dust, deep cut walls, bright sun",
             motion="workers strike chisels with mallets, stone chips and dust fly, slow handheld push-in"),
        dict(image="close-up of hands hammering wooden wedges into a crack in a limestone block, round dark dolerite "
                   "pounding stones lying beside it, dust",
             motion="mallet strikes the wooden wedge, the crack widens slightly, dust puffs, shallow depth of field"),
        dict(image="white limestone cliffs of the Tura quarry on the east bank of the Nile, workers moving bright white blocks, "
                   "river visible below, soft morning haze",
             motion="slow aerial glide along the white cliffs toward the river, workers moving blocks below"),
        dict(image="red granite quarry at Aswan beside the Nile, enormous pink granite block partly cut free, "
                   f"{WORKERS} pounding it with dolerite balls, rocky landscape",
             motion="workers rhythmically pound the granite with round stones, dust rises, slow pan across the quarry"),
    ],
    "boat": [
        dict(image="ancient Egyptian wooden cargo boat with a square linen sail carrying a large white limestone block "
                   "on the Nile, rowers, palm trees on the bank, morning light",
             motion="the boat glides slowly across the river, oars dipping, sail ripples, gentle water reflections"),
        dict(image="ancient papyrus scroll with hieratic writing in black and red ink, unrolled on a wooden table, "
                   "reed pens, clay oil lamp, warm interior light",
             motion="slow push-in over the papyrus, lamp flame flickers, dust motes in the light"),
        dict(image="ancient Egyptian official with a short wig writing on papyrus with a reed pen, seated on the deck of a boat "
                   "on the Nile, crew behind him, sunlit",
             motion="the official writes carefully, boat rocks gently, crew rows in the background, slow orbit"),
        dict(image="harbor basin at the foot of the Giza plateau, several cargo boats unloading limestone blocks onto a quay, "
                   "unfinished Great Pyramid rising behind, busy workers, afternoon light",
             motion="slow aerial pull-back revealing the harbor and the pyramid, boats docking, workers unloading"),
    ],
    "sledge": [
        dict(image=f"team of twenty {WORKERS} pulling a large stone block on a wooden sledge with thick papyrus ropes "
                   "across the sand, low angle, bright sun",
             motion="workers lean into the ropes and pull, the sledge slides forward, sand and dust, slow tracking shot"),
        dict(image="close-up of an ancient Egyptian man pouring water from a clay jar onto the sand in front of a wooden sledge "
                   "loaded with a stone block",
             motion="water pours from the jar and darkens the sand, the sledge edges forward, slow motion"),
        dict(image="ground-level close shot of wooden sledge runners on wet darkened sand, ropes taut, feet of workers in background",
             motion="the wooden runners slide smoothly over the wet sand toward the camera, low angle tracking"),
        dict(image="wide view of several sledges with stone blocks moving in a line toward the unfinished pyramid, "
                   "long shadows, late afternoon",
             motion="slow aerial pan following the line of sledges toward the pyramid, dust trailing"),
    ],
    "ramp": [
        dict(image="long straight mudbrick ramp leading up to one side of the unfinished Great Pyramid, "
                   f"{WORKERS} hauling blocks up the ramp on sledges, wide view",
             motion="slow aerial push along the ramp, teams hauling blocks upward"),
        dict(image="zigzag ramp climbing back and forth up one face of the unfinished pyramid, workers on each switchback, "
                   "warm light",
             motion="slow tilt up following the zigzag ramp, workers climbing, dust in the air"),
        dict(image="aerial view of a ramp spiraling around the unfinished pyramid, tiny workers dragging blocks along it",
             motion="slow aerial orbit around the pyramid following the spiral ramp"),
        dict(image="steep narrow ramp cut into a pale alabaster quarry, staircases on both sides, rows of wooden posts in "
                   f"post holes along the edges, {WORKERS} hauling a block with ropes wrapped around the posts",
             motion="workers pull the ropes around the wooden posts and the block inches up the steep ramp, slow push-in"),
    ],
    "workers": [
        dict(image="ancient Egyptian workers' town near the pyramids at sunrise, mudbrick houses and storerooms, "
                   "smoke from ovens, people starting the day",
             motion="slow aerial drift over the town, smoke rising, people walking between houses"),
        dict(image="ancient Egyptian bakery, men and women baking bread in clay bell-shaped molds over glowing embers, "
                   "flour dust, warm firelight",
             motion="bakers lift clay molds from the embers, sparks and smoke rise, slow push-in"),
        dict(image=f"{WORKERS} sitting together eating bread, onions and roasted meat, drinking beer from clay jars, "
                   "relaxed, evening light, pyramid in background",
             motion="workers laugh and pass bread and jars, warm evening light, slow lateral tracking"),
        dict(image="skilled ancient Egyptian craftsmen carefully dressing a stone block with copper tools while an overseer "
                   "holds a papyrus plan, organized work crew",
             motion="craftsmen tap the stone with chisels, overseer points at the plan, slow orbit"),
    ],
    "casing": [
        dict(image="close-up of ancient Egyptian masons polishing a smooth white Tura limestone casing stone, "
                   "sunlight reflecting off the surface",
             motion="hands rub the stone with a polishing block, reflection of the sun moves across the surface"),
        dict(image="the Great Pyramid fully covered in polished white limestone casing gleaming in the midday sun, "
                   "tiny people at its base, blue sky",
             motion="slow aerial rise revealing the whole gleaming pyramid, sunlight glinting off the surface"),
        dict(image="the Great Pyramid of Giza today, stepped rough core blocks exposed, casing stones gone, "
                   "desert at sunset, realistic photograph",
             motion="slow dolly forward toward the weathered pyramid, sand blowing, golden light"),
    ],
    "end": [
        dict(image="the three pyramids of Giza at sunset, Nile palm groves in foreground, "
                   "silhouettes of workers walking home",
             motion="slow tracking shot as workers walk home in silhouette, sun sets behind the pyramids"),
        dict(image=f"close-up of weathered hands of {WORKERS} resting on a finished smooth limestone block, "
                   "rope and copper chisel beside them, warm evening light",
             motion="hands slowly brush dust off the stone, shallow depth of field, slow push-in"),
        dict(image="aerial view of the gleaming white Great Pyramid at dusk, first stars appearing, desert and Nile glowing",
             motion="slow aerial pull-back and rise away from the pyramid, stars fade in"),
    ],
}

SCENE_ORDER = ["title", "scale", "plan", "quarry", "boat", "sledge", "ramp", "workers", "casing", "end"]


def all_shots():
    """Yield (shot_id, scene, index, shot) in narration order."""
    for scene in SCENE_ORDER:
        for i, shot in enumerate(SHOTS[scene], 1):
            sid = f"{scene}_{i:02d}"
            yield sid, scene, i, dict(shot, seed=shot.get("seed", 1000 + hash_seed(sid)))


def hash_seed(text):
    # deterministic across runs (Python's hash() is randomized)
    return sum((i + 1) * ord(c) for i, c in enumerate(text)) % 100000
