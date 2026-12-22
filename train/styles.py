"""Five looks from ONE Cycles render (beauty.png + base.exr passes). Usage: python3 styles.py DIR"""
import sys, time, json
sys.path.insert(0, "/home/claude/tools")
import numpy as np, cv2, exr
from PIL import Image

D = sys.argv[1]
P = exr.load(D + "/base.exr")
beauty = np.asarray(Image.open(D + "/beauty.png").convert("RGB")).astype(np.float32) / 255.0
H, W = beauty.shape[:2]
rng = np.random.default_rng(3)
times = {}

def srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.power(x, 1 / 2.4) - 0.055)

def lum(x):
    return x[..., 0] * 0.2126 + x[..., 1] * 0.7152 + x[..., 2] * 0.0722

def save(name, img):
    Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)).save(f"{D}/{name}.png")

def vignette(img, k=0.35):
    yy, xx = np.mgrid[0:H, 0:W]
    r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
    v = 1 - k * np.clip(r - 0.45, 0, 1) ** 1.6
    return img * v[..., None]

def grain(img, amt=0.025, size=1.0):
    g = rng.normal(0, 1, (int(H / size), int(W / size))).astype(np.float32)
    if size != 1.0:
        g = cv2.resize(g, (W, H))
    g = cv2.GaussianBlur(g, (0, 0), 0.6)
    return img + amt * g[..., None] * (0.4 + 0.6 * (1 - lum(img)))[..., None]

# ---------- line art from depth, normals and object ids ----------
def lines(width=1.5, depth_k=0.012, normal_k=0.35):
    z = P["Depth.Z"].copy(); z[z > 1e4] = 1e4
    n = np.stack([P["Normal.X"], P["Normal.Y"], P["Normal.Z"]], -1)
    oid = P["Object Index.X"]
    lz = np.log(z + 1e-3)
    dz = np.maximum(np.abs(cv2.Sobel(lz, cv2.CV_32F, 1, 0, ksize=3)), np.abs(cv2.Sobel(lz, cv2.CV_32F, 0, 1, ksize=3)))
    e1 = np.clip((dz - depth_k * 8) / (depth_k * 8), 0, 1)
    dn = sum(np.abs(cv2.Sobel(n[..., i], cv2.CV_32F, 1, 0, ksize=3)) + np.abs(cv2.Sobel(n[..., i], cv2.CV_32F, 0, 1, ksize=3)) for i in range(3))
    e2 = np.clip((dn - normal_k * 4) / (normal_k * 4), 0, 1)
    do = (np.abs(cv2.Sobel(oid, cv2.CV_32F, 1, 0, ksize=3)) + np.abs(cv2.Sobel(oid, cv2.CV_32F, 0, 1, ksize=3))) > 0.5
    inner = np.maximum(e1, e2 * 0.8)
    inner = np.where(SKIN, 0.0, np.where(CHAR, inner * 0.6, inner))
    e = np.maximum(inner, do.astype(np.float32))
    # thinner lines far away (depth), thicker near: dilate by width then soften
    k = max(1, int(round(width)))
    if k > 1:
        e = cv2.dilate(e, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    e = cv2.GaussianBlur(e, (0, 0), 0.6 + 0.25 * width)
    near = np.clip(1.6 - lz / 2.2, 0.35, 1.0)
    return np.clip(e * near, 0, 1)

albedo = np.clip(P["Diffuse Color"], 0, 1)
OID = P["Object Index.X"]
CHAR = (np.abs(OID - 210) < 0.5) | (np.abs(OID - 220) < 0.5)
SCARF = np.abs(OID - 230) < 0.5
_a8 = (srgb(albedo) * 255).astype(np.uint8)
_hsv = cv2.cvtColor(_a8, cv2.COLOR_RGB2HSV).astype(np.float32)
SKIN = CHAR & (_hsv[..., 0] < 20) & (_hsv[..., 1] > 50) & (_hsv[..., 1] < 190) & (_hsv[..., 2] > 70)
SKIN = cv2.dilate(SKIN.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool) & CHAR
GLASS = (lum(albedo) < 0.015) & ~CHAR & ~SCARF
light = P["Diffuse Direct"] + P["Diffuse Indirect"]
gloss = P["Glossy Direct"]
light_l = lum(light)

# 1. realistic, channel look (our matte 3D) -----------------------------------------------
t = time.time()
img = beauty.copy()
img = (img - 0.5) * 1.06 + 0.5
img = vignette(img, 0.28)
img = grain(img, 0.012)
save("style1-realistic", img); times["1"] = time.time() - t

# 2. violin-film look: warm, lifted blacks, halation, film grain ----------------------------
t = time.time()
img = beauty.copy()
l = lum(img)
warm = np.stack([img[..., 0] * 1.10 + 0.03, img[..., 1] * 0.98 + 0.015, img[..., 2] * 0.78], -1)
img = 0.04 + warm * 0.93
bright = np.clip(l - 0.7, 0, 1)[..., None] * np.array([1.0, 0.55, 0.3])
img = img + cv2.GaussianBlur(bright.astype(np.float32), (0, 0), 18) * 0.35
img = vignette(img, 0.5)
img = grain(img, 0.03, 1.5)
save("style2-violin", img); times["2"] = time.time() - t

# 3. Paperman in colour: soft toon shading + clean thin ink line + paper -------------------
t = time.time()
L = np.clip(light_l / (np.percentile(light_l, 98) + 1e-6), 0, 1.5)
def soft_steps(x, steps=(0.18, 0.55), vals=(0.42, 0.72, 1.0), soft=0.05):
    out = np.full_like(x, vals[0])
    for th, v0, v1 in zip(steps, vals[:-1], vals[1:]):
        out += (v1 - v0) * np.clip((x - th) / soft + 0.5, 0, 1)
    return out
shade = soft_steps(L)
tint = light / (light_l[..., None] + 1e-4)          # keep the light's colour (cool fluorescent)
tint = 0.6 + 0.4 * np.clip(tint, 0, 2)
tint = np.where(SCARF[..., None], 1.0, tint)
col = albedo * shade[..., None] * tint * 1.12 + 0.25 * np.clip(gloss, 0, 1)
col = srgb(col * 0.95)
# skin and faces keep a little real shading for accuracy (no flat masks)
skin = SKIN
real = beauty
col = np.where(skin[..., None], 0.5 * col + 0.5 * real, col)
col = np.where(GLASS[..., None], real, col)
col = np.where(SCARF[..., None], 0.25 * col + 0.75 * real, col)
_med = cv2.medianBlur((np.clip(col, 0, 1) * 255).astype(np.uint8), 5).astype(np.float32) / 255
col = np.where((CHAR & ~SKIN)[..., None], 0.5 * _med + 0.5 * real, col)
g = lum(col)[..., None]; col = np.where(SCARF[..., None], col, g + (col - g) * 0.85)   # muted palette, scarf stays red
ln = lines(1.6)
ink = np.array([0.10, 0.10, 0.13])
col = col * (1 - ln[..., None] * 0.9) + ink * ln[..., None] * 0.9
paper = cv2.GaussianBlur(rng.normal(0, 1, (H, W)).astype(np.float32), (0, 0), 1.2)
col = col * (1 + 0.025 * paper[..., None])
col = vignette(col, 0.22)
save("style3-paperman", col); times["3"] = time.time() - t

# 4. Arcane-like painterly: oil strokes, painted light, coloured lines ---------------------
t = time.time()
b8 = (np.clip(beauty, 0, 1) * 255).astype(np.uint8)
ep = cv2.edgePreservingFilter(cv2.cvtColor(b8, cv2.COLOR_RGB2BGR), flags=2, sigma_s=30, sigma_r=0.25)
paint = cv2.xphoto.oilPainting(ep, 3, 1)
paint = cv2.cvtColor(paint, cv2.COLOR_BGR2RGB).astype(np.float32) / 255
# keep faces sharper (accuracy): blend in the original on skin
_ep = cv2.cvtColor(ep, cv2.COLOR_BGR2RGB).astype(np.float32) / 255
paint = np.where(CHAR[..., None], 0.6 * _ep + 0.4 * beauty, paint)
paint = np.where(SKIN[..., None], 0.35 * paint + 0.65 * beauty, paint)
# painted light: push teal in shadows, warm in lights
l = lum(paint)[..., None]
paint = paint + (1 - l) * np.array([-0.02, 0.02, 0.05]) + l * np.array([0.05, 0.02, -0.03])
paint = (paint - 0.5) * 1.12 + 0.5
# brush canvas texture (directional strokes)
n = rng.normal(0, 1, (H, W)).astype(np.float32)
strokes = cv2.filter2D(n, -1, np.eye(15, dtype=np.float32) / 15)
paint = paint * (1 + 0.05 * strokes[..., None])
ln = lines(1.2)
paint = paint * (1 - ln[..., None] * 0.55) + np.array([0.18, 0.08, 0.06]) * ln[..., None] * 0.55
paint = vignette(paint, 0.35)
save("style4-arcane", paint); times["4"] = time.time() - t

# 5. Comic (Spider-Verse-like): 2-tone shading, halftone dots, thick ink, print offset ------
t = time.time()
shade = soft_steps(L, steps=(0.35,), vals=(0.55, 1.0), soft=0.015)
col = srgb(albedo * shade[..., None] * 1.3 * np.where(SCARF[..., None], 1.0, (0.7 + 0.3 * np.clip(tint, 0, 2))))
col = np.where(SKIN[..., None], 0.45 * col + 0.55 * beauty, col)
col = np.where(GLASS[..., None], beauty * 0.9, col)
hsv = cv2.cvtColor((np.clip(col, 0, 1) * 255).astype(np.uint8), cv2.COLOR_RGB2HSV).astype(np.float32)
hsv[..., 1] = np.clip(hsv[..., 1] * 1.35, 0, 255)
col = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2RGB).astype(np.float32) / 255
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
a = np.radians(45); per = 7.0
u = (xx * np.cos(a) + yy * np.sin(a)) / per; v = (-xx * np.sin(a) + yy * np.cos(a)) / per
d = np.sqrt((u - np.round(u)) ** 2 + (v - np.round(v)) ** 2)
dark = np.clip(1 - L / 0.7, 0, 1)
dots = ((d < 0.48 * np.sqrt(dark)) & ~SKIN).astype(np.float32) * np.where(CHAR | SCARF, 0.35, 1.0)
dots = cv2.GaussianBlur(dots, (0, 0), 0.5)
col = col * (1 - 0.45 * dots[..., None])
# print misregistration on the far background only
z = P["Depth.Z"]; far = np.clip((z - 4.0) / 3.0, 0, 1)[..., None]
shifted = col.copy(); shifted[..., 0] = np.roll(col[..., 0], 3, axis=1); shifted[..., 2] = np.roll(col[..., 2], -3, axis=1)
col = col * (1 - far) + shifted * far
ln = lines(3.0, depth_k=0.01, normal_k=0.3)
col = col * (1 - ln[..., None])
save("style5-comic", col); times["5"] = time.time() - t
json.dump(times, open(D + "/style_times.json", "w"))
print(times)
