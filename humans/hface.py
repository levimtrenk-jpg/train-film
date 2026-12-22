# Face expressions and blinking with the faceunits01 (ARKit, CC0) shape keys that hbuild loads.
# keys live on the body and are copied to eyebrows, eyelashes, teeth, tongue and hair cards.
import random

SURPRISE = {"eyeWideLeft": 1, "eyeWideRight": 1, "browInnerUp": 1, "browOuterUpLeft": 1,
            "browOuterUpRight": 1, "jawOpen": 0.45, "mouthFunnel": 0.3}
SMILE = {"mouthSmileLeft": 1, "mouthSmileRight": 1, "cheekSquintLeft": 0.6, "cheekSquintRight": 0.6,
         "eyeSquintLeft": 0.35, "eyeSquintRight": 0.35}
SCARED = {"eyeWideLeft": 0.9, "eyeWideRight": 0.9, "browInnerUp": 1, "mouthStretchLeft": 0.6,
          "mouthStretchRight": 0.6, "jawOpen": 0.2}
FOCUS = {"browDownLeft": 0.35, "browDownRight": 0.35, "eyeSquintLeft": 0.3, "eyeSquintRight": 0.3,
         "mouthPressLeft": 0.3, "mouthPressRight": 0.3}
BLINK = {"eyeBlinkLeft": 1, "eyeBlinkRight": 1}


def meshes(rig):
    """Every mesh of this character that carries face keys."""
    out = []
    for o in rig.children_recursive:
        if o.type == 'MESH' and o.data.shape_keys and "eyeBlinkLeft" in o.data.shape_keys.key_blocks:
            out.append(o)
    return out


def ensure_targets(rig):
    """Load the face keys if the .blend was built without them (needs faceunits01 installed)."""
    if meshes(rig):
        return
    import addon_utils
    addon_utils.enable("bl_ext.user_default.mpfb", default_set=True)
    from bl_ext.user_default.mpfb.services import FaceService, ObjectService
    bm = [o for o in rig.children_recursive if ObjectService.get_object_type(o) == "Basemesh"][0]
    FaceService.load_targets(bm, load_microsoft_visemes=False, load_meta_visemes=True, load_arkit_faceunits=True)
    FaceService.interpolate_targets(bm)


def key(rig, frame, values):
    """Key each named face unit to its value at frame, on all face meshes."""
    for o in meshes(rig):
        kb = o.data.shape_keys.key_blocks
        for k, v in values.items():
            if k in kb:
                kb[k].value = v
                kb[k].keyframe_insert("value", frame=frame)


def zero(d):
    return {k: 0.0 for k in d}


def expression(rig, expr, f_in, f_full, f_hold, f_out):
    """Ease into an expression, hold it, and let it go."""
    key(rig, f_in, zero(expr))
    key(rig, f_full, expr)
    key(rig, f_hold, expr)
    key(rig, f_out, zero(expr))


def blinks(rig, start, end, fps=30, seed=1, skip=()):
    """Natural blinks every 2.5-5 s (closing 2 frames, opening 4), avoiding frame ranges in skip."""
    rnd = random.Random(seed)
    f = start + rnd.randint(10, 40)
    key(rig, start, zero(BLINK))
    while f + 6 < end:
        if not any(a - 6 <= f <= b for a, b in skip):
            key(rig, f, zero(BLINK))
            key(rig, f + 2, BLINK)
            key(rig, f + 3, BLINK)
            key(rig, f + 7, zero(BLINK))
        f += int(fps * rnd.uniform(2.5, 5.0))


def talk(rig, start, end, seed=2):
    """Simple speech mouth: jaw and a few visemes changing every 3-5 frames, no audio sync."""
    rnd = random.Random(seed)
    vis = ["viseme_aa", "viseme_E", "viseme_O", "viseme_U", "viseme_PP", "viseme_FF", "viseme_SS"]
    allz = {v: 0.0 for v in vis}; allz["jawOpen"] = 0.0
    key(rig, start, allz)
    f = start + 2
    while f < end - 4:
        d = dict(allz)
        v = rnd.choice(vis); d[v] = rnd.uniform(0.5, 0.9)
        d["jawOpen"] = 0.0 if v in ("viseme_PP", "viseme_FF") else rnd.uniform(0.05, 0.25)
        key(rig, f, d)
        f += rnd.randint(3, 5)
    key(rig, end, allz)


# ---- lip sync from the lines' words.json ([{"w": word, "s": start_sec, "e": end_sec}, ...]) ----
VIS = ["viseme_sil", "viseme_PP", "viseme_FF", "viseme_TH", "viseme_DD", "viseme_kk", "viseme_CH", "viseme_SS",
       "viseme_nn", "viseme_RR", "viseme_aa", "viseme_E", "viseme_I", "viseme_O", "viseme_U"]
_HE = {"מ": "PP", "ם": "PP", "ב": "PP", "פ": "PP", "ף": "FF", "ו": "O", "ש": "SS", "ס": "SS", "ז": "SS", "צ": "SS",
       "ץ": "SS", "ח": "kk", "כ": "kk", "ך": "kk", "ק": "kk", "ג": "kk", "ת": "DD", "ט": "DD", "ד": "DD", "נ": "nn",
       "ן": "nn", "ל": "nn", "ר": "RR", "י": "I", "א": "aa", "ה": "aa", "ע": "aa"}
_EN = {"m": "PP", "b": "PP", "p": "PP", "f": "FF", "v": "FF", "s": "SS", "z": "SS", "c": "kk", "k": "kk", "g": "kk",
       "q": "kk", "x": "kk", "t": "DD", "d": "DD", "n": "nn", "l": "nn", "r": "RR", "j": "CH", "a": "aa", "e": "E",
       "i": "I", "y": "I", "o": "O", "u": "U", "w": "U", "h": "aa"}
VOWEL = {"aa": 0.32, "E": 0.24, "I": 0.14, "O": 0.28, "U": 0.14}
CONS_JAW = {"PP": 0.0, "FF": 0.04, "TH": 0.08, "DD": 0.1, "kk": 0.12, "CH": 0.08, "SS": 0.05, "nn": 0.1, "RR": 0.12}


def word_visemes(word):
    """Phoneme-like viseme list for a Hebrew (unvoweled) or English word; Hebrew gets an 'a'/'e' vowel
    between consonants since niqqud is missing. ו and י act as vowels inside a word."""
    w = "".join(ch for ch in word.lower() if ch.isalpha())
    out = []; alt = 0
    he = any("\u0590" <= ch <= "\u05ff" for ch in w)
    for i, ch in enumerate(w):
        v = (_HE if he else _EN).get(ch)
        if v is None:
            continue
        if he:
            if ch == "ו" and i == 0: v = "FF"
            if ch == "ו" and i > 0: v = "O" if alt % 2 else "U"
            if ch in "פ" and i > 0: v = "FF"
            if ch == "ב" and i > 0 and w[i - 1] not in "מש": v = "FF"
            if ch in "אהע" and 0 < i < len(w) - 1: continue        # silent carrier mid-word
            if out and out[-1] not in VOWEL and v not in VOWEL:
                out.append("aa" if alt % 2 == 0 else "E"); alt += 1
        out.append(v)
    if he and out and out[-1] not in VOWEL and len(out) > 1 and w[-1] not in "םןךץף":
        pass
    return out or ["aa"]


def lipsync(rig, words, fps=30, offset_frames=0, strength=1.0, t0=0.0, t1=None, smooth=2.0, nod=None):
    """Mouth synced to word timings. words: list or path to words.json; audio t0..t1 (sec) starts at frame
    offset_frames. Calm, real-speech look: only the shapes you can see (vowels, lips closing on m/b/p, teeth on f/v)
    at most ~7 per second, small amplitude, eased with a gaussian (smooth, frames), lips rest slightly apart
    inside a sentence and close only at pauses. nod: a look_at constraint whose target dips a little on long words.
    Returns the last keyed frame."""
    import json, math
    if isinstance(words, str):
        words = json.load(open(words))
    ws = [w for w in words if w["e"] > t0 and (t1 is None or w["s"] < t1)]
    if not ws:
        return offset_frames
    fr = lambda t: offset_frames + (t - t0) * fps
    chans = ["viseme_" + k for k in ["PP", "FF", "aa", "E", "I", "O", "U", "SS", "nn"]] + ["jawOpen", "mouthClose"]
    ev = []                                   # (frame, {channel: value})
    VA = {"aa": 0.55, "E": 0.45, "I": 0.4, "O": 0.5, "U": 0.45}
    JA = {"aa": 0.16, "E": 0.11, "I": 0.07, "O": 0.13, "U": 0.07}
    last_e = None
    for w in ws:
        s, e = max(w["s"], t0), w["e"] if t1 is None else min(w["e"], t1)
        if last_e is None or s - last_e > 0.25:                 # start of a phrase: from closed
            ev.append((fr(s) - 3, {}))
        elif s - last_e > 0.08:                                 # short gap: lips rest slightly apart
            ev.append((fr((last_e + s) / 2), {"jawOpen": 0.03}))
        ph = [p for p in word_visemes(w["w"]) if p in VA or p in ("PP", "FF", "SS")]
        if not any(p in VA for p in ph):
            ph = ph + ["aa"]
        dur = max(e - s, 0.08)
        n = max(1, min(len(ph), int(dur * 7) + 1))             # visible shapes in this word
        if len(ph) > n:                                         # keep lip closures + strongest vowels
            keep = sorted(range(len(ph)), key=lambda i: (ph[i] not in ("PP", "FF"), -VA.get(ph[i], 0)))[:n]
            ph = [ph[i] for i in sorted(keep)]
        for k, p in enumerate(ph):
            t = s + dur * (k + 0.5) / len(ph)
            d = {}
            if p in VA:
                d["viseme_" + p] = VA[p] * strength; d["jawOpen"] = JA[p] * strength
            elif p == "PP":
                d["viseme_PP"] = 0.6 * strength; d["mouthClose"] = 0.15
            elif p == "FF":
                d["viseme_FF"] = 0.5 * strength; d["jawOpen"] = 0.03
            else:
                d["viseme_" + p] = 0.35 * strength; d["jawOpen"] = 0.05
            ev.append((fr(t), d))
        last_e = e
    ev.append((fr(last_e) + 4, {}))
    f0, f1 = int(math.floor(ev[0][0])) - 2, int(math.ceil(ev[-1][0])) + 3
    # piecewise-linear per channel, then gaussian smoothing
    raw = {c: [] for c in chans}
    for f in range(f0, f1 + 1):
        j = 0
        while j + 1 < len(ev) and ev[j + 1][0] <= f: j += 1
        a = ev[j]; b = ev[min(j + 1, len(ev) - 1)]
        u = 0.0 if b[0] == a[0] else min(1.0, max(0.0, (f - a[0]) / (b[0] - a[0])))
        for c in chans:
            raw[c].append(a[1].get(c, 0.0) * (1 - u) + b[1].get(c, 0.0) * u)
    r = int(smooth * 3); g = [math.exp(-0.5 * (i / smooth) ** 2) for i in range(-r, r + 1)]; gs = sum(g)
    for o in meshes(rig):
        kb = o.data.shape_keys.key_blocks
        for c in chans:
            if c not in kb: continue
            v = raw[c]
            for i, f in enumerate(range(f0, f1 + 1)):
                acc = sum(g[k + r] * v[min(len(v) - 1, max(0, i + k))] for k in range(-r, r + 1)) / gs
                kb[c].value = acc; kb[c].keyframe_insert("value", frame=f)
    if nod is not None:                                        # small natural nods on stressed (long) words
        tgt = nod.target; base = tgt.location.copy()
        tgt.keyframe_insert("location", frame=f0)
        for w in ws:
            if w["e"] - w["s"] >= 0.3:
                a = fr(w["s"]); tgt.location = base; tgt.keyframe_insert("location", frame=a - 4)
                tgt.location = base + type(base)((0, 0, -0.035)); tgt.keyframe_insert("location", frame=a + 3)
                tgt.location = base; tgt.keyframe_insert("location", frame=a + 12)
        tgt.location = base
    return f1
