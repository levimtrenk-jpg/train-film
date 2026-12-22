"""Round 2: six genuinely different looks. Each uses its own render (anime, clay, diorama) or masks (silhouette,
watercolour) from the improved realistic render. Usage: python3 styles2.py OUTDIR"""
import sys, time, json, os
sys.path.insert(0, "/home/claude/tools")
import numpy as np, cv2, exr
from PIL import Image

OUTD = sys.argv[1]; os.makedirs(OUTD, exist_ok=True)
R = "/home/claude/train/"
times = {}
rng = np.random.default_rng(5)

def load(name):
    P = exr.load(R + name + "/base.exr")
    b = np.asarray(Image.open(R + name + "/beauty.png").convert("RGB")).astype(np.float32) / 255
    return P, b

def srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.power(x, 1 / 2.4) - 0.055)

def lum(x):
    return x[..., 0] * 0.2126 + x[..., 1] * 0.7152 + x[..., 2] * 0.0722

def save(name, img):
    Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)).save(f"{OUTD}/{name}.png")

def masks(P):
    OID = P["Object Index.X"]
    CHAR = (np.abs(OID - 210) < 0.5) | (np.abs(OID - 220) < 0.5)
    SCARF = np.abs(OID - 230) < 0.5
    alb = np.clip(P["Diffuse Color"], 0, 1)
    hsv = cv2.cvtColor((srgb(alb) * 255).astype(np.uint8), cv2.COLOR_RGB2HSV).astype(np.float32)
    SKIN = CHAR & (hsv[..., 0] < 20) & (hsv[..., 1] > 50) & (hsv[..., 1] < 190) & (hsv[..., 2] > 70)
    SKIN = cv2.dilate(SKIN.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool) & CHAR
    return OID, CHAR, SCARF, SKIN

def lines(P, CHAR, SKIN, width=1.5, depth_k=0.012, normal_k=0.35):
    z = P["Depth.Z"].copy(); z[z > 1e4] = 1e4
    n = np.stack([P["Normal.X"], P["Normal.Y"], P["Normal.Z"]], -1)
    oid = P["Object Index.X"]; lz = np.log(z + 1e-3)
    dz = np.maximum(np.abs(cv2.Sobel(lz, cv2.CV_32F, 1, 0, ksize=3)), np.abs(cv2.Sobel(lz, cv2.CV_32F, 0, 1, ksize=3)))
    e1 = np.clip((dz - depth_k * 8) / (depth_k * 8), 0, 1)
    dn = sum(np.abs(cv2.Sobel(n[..., i], cv2.CV_32F, 1, 0, ksize=3)) + np.abs(cv2.Sobel(n[..., i], cv2.CV_32F, 0, 1, ksize=3)) for i in range(3))
    e2 = np.clip((dn - normal_k * 4) / (normal_k * 4), 0, 1)
    do = (np.abs(cv2.Sobel(oid, cv2.CV_32F, 1, 0, ksize=3)) + np.abs(cv2.Sobel(oid, cv2.CV_32F, 0, 1, ksize=3))) > 0.5
    inner = np.maximum(e1, e2 * 0.8)
    inner = np.where(SKIN, 0.0, np.where(CHAR, inner * 0.5, inner))
    e = np.maximum(inner, do.astype(np.float32))
    k = max(1, int(round(width)))
    if k > 1:
        e = cv2.dilate(e, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    return np.clip(cv2.GaussianBlur(e, (0, 0), 0.6 + 0.25 * width), 0, 1)

def vignette(img, k=0.35):
    H, W = img.shape[:2]; yy, xx = np.mgrid[0:H, 0:W]
    r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
    return img * (1 - k * np.clip(r - 0.45, 0, 1) ** 1.6)[..., None]

def bloom(img, thr=0.75, sig=(6, 20, 50), amt=0.5):
    b = np.clip(img - thr, 0, None)
    out = np.zeros_like(img)
    for s in sig:
        out += cv2.GaussianBlur(b, (0, 0), s)
    return img + amt * out / len(sig)

# ---- A. Shinkai-like anime (dream sunset through the windows) ----
t = time.time()
P, b = load("v2_anime")
OID, CHAR, SCARF, SKIN = masks(P)
alb = np.clip(P["Diffuse Color"], 0, 1); light = P["Diffuse Direct"] + P["Diffuse Indirect"]
L = cv2.bilateralFilter(lum(light).astype(np.float32), 9, 0.08, 7); L = cv2.GaussianBlur(L, (0, 0), 1.5); L = L / (np.percentile(L, 97) + 1e-6)
step = 0.5 + 0.5 * np.clip((L - 0.32) / 0.1 + 0.5, 0, 1)
step = cv2.medianBlur((step * 255).astype(np.uint8), 7).astype(np.float32) / 255
step = cv2.GaussianBlur(step, (0, 0), 1.2)            # two tones, crisp edge
light_s = cv2.GaussianBlur(light.astype(np.float32), (0, 0), 3)
tint = light_s / (lum(light_s)[..., None] + 1e-4); tint = 0.55 + 0.45 * np.clip(tint, 0, 2.2)
shadow_col = np.array([0.72, 0.7, 0.98])                                 # purple-blue shadows, warm lights
w_ = np.clip((step - 0.6) / 0.3, 0, 1)[..., None]
cel = alb * (w_ * tint * 1.25 + (1 - w_) * shadow_col * 0.75)
cel = srgb(cel)
bg = lum(alb) < 0.012                                                    # sky, emissive lights: keep painted render
cel = np.where(bg[..., None], b, cel)
cel = np.where(SKIN[..., None], 0.45 * cel + 0.55 * b, cel)
cel = np.where(SCARF[..., None], 0.4 * cel + 0.6 * b, cel)
hsv = cv2.cvtColor((np.clip(cel, 0, 1) * 255).astype(np.uint8), cv2.COLOR_RGB2HSV).astype(np.float32)
hsv[..., 1] = np.clip(hsv[..., 1] * 1.25, 0, 255); cel = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2RGB).astype(np.float32) / 255
ln = lines(P, CHAR, SKIN, 1.4)
cel = cel * (1 - 0.7 * ln[..., None]) + np.array([0.18, 0.1, 0.2]) * 0.7 * ln[..., None]
cel = bloom(cel, 0.7, amt=0.6)
cel = vignette(cel, 0.2)
save("A-anime", cel); times["A"] = time.time() - t
anime = cel

# ---- B. Miniature diorama: tilt-shift band, toy saturation ----
t = time.time()
P, b = load("v2_diorama")
H, W = b.shape[:2]
img = b.copy()
hsv = cv2.cvtColor((img * 255).astype(np.uint8), cv2.COLOR_RGB2HSV).astype(np.float32)
hsv[..., 1] = np.clip(hsv[..., 1] * 1.3, 0, 255); img = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2RGB).astype(np.float32) / 255
img = (img - 0.5) * 1.1 + 0.52
yy = np.mgrid[0:H, 0:W][0].astype(np.float32) / H
band = np.clip((np.abs(yy - 0.42) - 0.08) / 0.32, 0, 1)                 # sharp band through the two figures
blurs = [img] + [cv2.GaussianBlur(img, (0, 0), s) for s in (3, 7, 13, 22)]
idx = band * 4; i0 = np.floor(idx).astype(int); fr = (idx - i0)[..., None]
stack = np.stack(blurs, 0)
i1 = np.clip(i0 + 1, 0, 4)
out = np.take_along_axis(stack, i0[None, ..., None].repeat(3, -1), 0)[0] * (1 - fr) + np.take_along_axis(stack, i1[None, ..., None].repeat(3, -1), 0)[0] * fr
out = vignette(out, 0.3)
save("B-diorama", out); times["B"] = time.time() - t

# ---- C. Claymation: warm grade, soft ----
t = time.time()
P, b = load("v2_clay")
img = b * np.array([1.04, 1.0, 0.94]) + 0.015
img = vignette(img, 0.3)
save("C-clay", img); times["C"] = time.time() - t

# ---- D. Silhouettes: black shapes against a sunset field; only the scarf keeps colour ----
t = time.time()
P, b = load("v2_real")
OID, CHAR, SCARF, SKIN = masks(P)
H, W = b.shape[:2]
alb = np.clip(P["Diffuse Color"], 0, 1)
z = P["Depth.Z"]
glass = (lum(alb) < 0.012) & ~CHAR & ~SCARF
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
gy = yy / H
sky = np.stack([np.interp(gy, [0, .35, .6, 1], c) for c in ([0.25, 0.75, 1.0, 1.0], [0.18, 0.35, 0.55, 0.78], [0.42, 0.45, 0.35, 0.35])], -1)
sun = np.exp(-(((xx - W * 0.5) / (W * 0.06)) ** 2 + ((yy - H * 0.33) / (H * 0.09)) ** 2))[..., None] * np.array([1.0, 0.9, 0.6])
field = np.clip(sky + sun * 0.8, 0, 1)
far = (z > 9.5) | glass
dark = np.array([0.04, 0.03, 0.06])
fog = np.clip((z - 2.0) / 9.0, 0, 1)[..., None] * 0.35
sil = dark * (1 - fog) + field * fog
sil = np.where(far[..., None], field, sil)
sil = np.where(CHAR[..., None], dark * 0.6, sil)
# rim light on edges facing the window (thin bright outline) for shape reading
edge = cv2.Canny((far * 255).astype(np.uint8), 50, 150).astype(np.float32) / 255
sil = sil + cv2.GaussianBlur(edge, (0, 0), 1.2)[..., None] * np.array([1.0, 0.6, 0.35]) * 0.6
sil = np.where(SCARF[..., None], np.array([0.75, 0.05, 0.06]) * (0.6 + 0.4 * lum(b)[..., None]), sil)
save("D-silhouette", sil); times["D"] = time.time() - t

# ---- E. Watercolour on paper ----
t = time.time()
b8 = (b * 255).astype(np.uint8)
flat_ = cv2.pyrMeanShiftFiltering(cv2.cvtColor(b8, cv2.COLOR_RGB2BGR), 16, 34)
flat_ = cv2.cvtColor(flat_, cv2.COLOR_BGR2RGB).astype(np.float32) / 255
flat_ = 1 - (1 - flat_) * 0.68
_g = lum(flat_)[..., None]; flat_ = _g + (flat_ - _g) * 1.25                                            # lighter, transparent washes
# pigment pooling at region edges
gx = cv2.Sobel(lum(flat_), cv2.CV_32F, 1, 0, ksize=3); gy_ = cv2.Sobel(lum(flat_), cv2.CV_32F, 0, 1, ksize=3)
pool = np.clip(np.sqrt(gx ** 2 + gy_ ** 2) * 2.5, 0, 1)
pool = cv2.GaussianBlur(pool, (0, 0), 1.5)
wc = flat_ * (1 - 0.5 * pool[..., None])
# colour bleeding: displace by low-frequency noise
n1 = cv2.GaussianBlur(rng.normal(0, 1, (H, W)).astype(np.float32), (0, 0), 25) * 60
n2 = cv2.GaussianBlur(rng.normal(0, 1, (H, W)).astype(np.float32), (0, 0), 25) * 60
mx = (xx + n1).astype(np.float32); my = (yy + n2).astype(np.float32)
bleed = cv2.remap(wc, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
wc = 0.45 * wc + 0.55 * bleed
# granulation + paper
gran = cv2.GaussianBlur(rng.normal(0, 1, (H, W)).astype(np.float32), (0, 0), 1.1)
paper = cv2.GaussianBlur(rng.normal(0, 1, (H, W)).astype(np.float32), (0, 0), 3.0)
wc = wc * (1 + 0.08 * gran[..., None]) * (1 + 0.06 * paper[..., None])
# accurate faces: keep the render under the wash
wc = np.where(SKIN[..., None], 0.45 * wc + 0.55 * (1 - (1 - b) * 0.75), wc)
wc = np.where(SCARF[..., None], 0.5 * wc + 0.5 * b, wc)
ln = lines(P, CHAR, SKIN, 1.0)
wc = wc * (1 - 0.45 * ln[..., None]) + np.array([0.3, 0.28, 0.3]) * 0.45 * ln[..., None]
# soft paper border
border = np.clip(np.minimum(np.minimum(xx, W - xx), np.minimum(yy, H - yy)) / 40 + 0.15 * paper, 0, 1)[..., None]
wc = wc * border + np.array([0.96, 0.94, 0.89]) * (1 - border)
save("E-watercolour", wc); times["E"] = time.time() - t

# ---- F. Mixed: reality (realistic, cold) | dream (anime, warm) ----
t = time.time()
real = b.copy()
pair = np.concatenate([cv2.resize(real, (W // 2, H // 2)), cv2.resize(np.clip(anime, 0, 1), (W // 2, H // 2))], 1)
pair = np.concatenate([np.full((H // 2 // 10, W, 3), 0.05, np.float32), pair, np.full((H // 2 // 10, W, 3), 0.05, np.float32)], 0)
save("F-mixed", pair)
save("F-reality", real); times["F"] = time.time() - t
json.dump(times, open(OUTD + "/post_times.json", "w")); print(times)
