# Humans: ready characters for both video lines

Four realistic characters (man, woman, boy, girl), built by code from free assets, with a full
skeleton (fingers included) and real motion capture.

## Licenses (all allow commercial use)
- MakeHuman asset packs: CC0 (body, skins, hair cards, clothes, eyes). Branch `humans-assets` holds them (textures max 2048).
- Face keys: MakeHuman `faceunits01` (52 ARKit face units) and `visemes02` (mouth shapes), CC0, branch `humans-assets3`.
- CMU motion capture (mocap.cs.cmu.edu, free incl. commercial, do not resell the raw data): `humans/mocap/*.bvh`.

## Files
| file | what it does |
|---|---|
| `chars.py` | the 4 character specs (body shape, skin, hair, clothes, colours) |
| `hbuild.py NAME OUTDIR` | builds one character -> `OUTDIR/NAME.blend` (needs MPFB + assets installed) |
| `hfinish.py` | hides body under clothes, trousers under tops, skin tuning, warm skin, eye colour |
| `hhair.py` | real strand hair: `make_short_hair` (scalp tint + short strands) and `make_clumped` (long hair in locks along the card) |
| `hmotion.py` | retargets CMU BVH onto the MPFB game_engine rig (world-space per bone, auto facing, ground fix, finger curl, lowered shoulders) |
| `hacts.py` | acting on top of mocap: `point` (real index finger), `startle` (jump back, hands up, face to camera), `look_at`, `hold_object`/`auto_pickup` (prop stays in the hand) |
| `hface.py` | face: `lipsync` (from words.json), `blinks`, `expression(rig, hface.SURPRISE / SMILE / SCARED / FOCUS, in, full, hold, out)`, `talk` (moving mouth) |
| `hload.py` | drop a finished character into any scene |
| `hpose.py`, `hlook.py`, `hanim.py` | still pose, look-dev render (full/face/bust), animated preview with props (`PROP=stool|pickup`) |
| `mocap/` | 21 clips, see list below |

## Use in a scene (both lines)
```python
import sys; sys.path.insert(0, "humans"); import hload, hmotion
rig = hload.load_character("man", lib="humans/lib", location=(0, 0, 0), yaw=0)   # lib = folder with the .blend files (branch humans-lib)
end = hmotion.apply_bvh(rig, "humans/mocap/16_15.bvh", frame_start=1, src_start=12, src_end=412)   # 30 fps, returns last frame
# or a still pose:
hload.hold(rig, "humans/mocap/82_08.bvh", 30)
# hand holding an object: hmotion.relax_fingers(rig, f0, f1, grip=1.0)
import hacts, hface
hacts.point(rig, 20, 32, 85, 100)                  # ease in, full, hold, ease out (frames)
hface.ensure_targets(rig)                          # only for .blend files built before Dec 17
hface.expression(rig, hface.SURPRISE, 30, 35, 95, 112)
hface.talk(rig, 10, 110); hface.blinks(rig, 1, end)
# mouth synced to the narration: the lines' words.json (word start/end seconds) -> visemes + jaw
# calm speaker: idle body (82_08) + head held toward the viewer, small nods on long words, smoothed mouth
look = hacts.look_at(rig, (0.08, -2.0, 1.66), 0, 1, 175, 180, amount=0.92)
hface.lipsync(rig, "fold/words.json", fps=30, offset_frames=1, t0=0.0, t1=5.6, nod=look)   # audio 0-5.6 s from frame 1
# avoid gesture-heavy talk mocap (18_08) behind a talking head: it reads as jerky
```
Rules:
- Units are metres, the character stands on z=0 facing -Y. Several characters: give each its own `location`/`yaw` (and `suffix` if the same character appears twice).
- Never start a CMU clip before source frame 10 (frame 0 is a T-pose). `src_start/src_end` are 120 fps source frames; output is 30 fps.
- Hair is real curves: render with Cycles (Eevee also draws curves). Keep `transparent_max_bounces` default.
- Lighting that suits them (from `hlook.py`): side key (warm, ~420 W area 0.9 m), top light, weak cool fill, rim, AgX. Faces need a small catch light near the camera for life in the eyes.
- Face close-ups: aim the camera from the eye direction (see `hlook.py`, eyes-based).
- Preview cost on a 4-core CPU: 480p, 8-10 samples ~2 s/frame. A 4 s clip ~3-4 min.

## Motion clips (CMU number, best 4 s window in source frames)
| motion | clip | src_start |
|---|---|---|
| stand still (idle) | 82_08 | 30 (hold) |
| walk | 16_15 | 12 (to 412) |
| talk with hands | 18_08 | 1194 |
| wave / signal | 13_27 | 2362 |
| scared / surprised | 79_73 | 250 |
| sit on a stool | 13_01 | 1822 (prop stool, see `hanim.py`) |
| pick up a box | 80_08 | 190 (prop table+box, Child Of on hand_r) |
| others in folder | 07_01 walk, 17_06 jaunty walk, 40_10 wait, 13_26 wave, 80_14 teaching, 79_69 happy, 79_70 laugh, 79_71 sad, 69_72 pick up and set down, 79_38 drink, 79_36 phone, 79_85 laptop, 74_12 thinker, 79_15 eat sandwich | find a window with `hmotion` + preview |
Full CMU index: 2500+ clips (github meshula/cmu-mocap, data/0NN/NN_MM.bvh) — add more the same way.


## Known limits (Dec 17)
- Faces are smoother than Zack D. Films. Expressions, blinks and lip sync from word timings work (Hebrew letters -> mouth shapes, vowels guessed since text has no niqqud).
- Kids use adult gait clips.
- Shoulder caps of tops are slightly full when arms hang down.

## Rebuild
Workflow `humans-build` (GitHub Actions): installs bpy 5.3 + MPFB, copies branches `humans-assets`, `humans-assets2`, `humans-assets3` into MPFB's data dir,
runs `hbuild.py` for all 4 and pushes the `.blend` files to branch `humans-lib`.

## In this repo
Only what the train film needs: man, woman, girl (.blend), 5 CMU clips (free incl. commercial use; raw data not for resale), CC0 textures. MPFB add-on not included.
