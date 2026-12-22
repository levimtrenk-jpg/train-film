"""Post-only anime variants from one anime render (seconds each). the director 19:58: more anime variants, vivid + warm."""
import sys, cv2, numpy as np
src, outdir = sys.argv[1], sys.argv[2]
im = cv2.imread(src).astype(np.float32) / 255.0; H, W = im.shape[:2]
def save(name, x): cv2.imwrite(f"{outdir}/style-anime-{name}-carriage.jpg", np.clip(x * 255, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 92])
def sat(x, k):
    hsv = cv2.cvtColor((x * 255).astype(np.uint8), cv2.COLOR_BGR2HSV).astype(np.float32); hsv[..., 1] = np.clip(hsv[..., 1] * k, 0, 255)
    return cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR).astype(np.float32) / 255
rng = np.random.default_rng(3)
# 1. oil paint: Kuwahara-like brush flattening (OpenCV xphoto oilPainting) + canvas weave + impasto relief
op = cv2.xphoto.oilPainting((im * 255).astype(np.uint8), 4, 1).astype(np.float32) / 255
canvas = (np.sin(np.arange(W)[None, :] * 1.3) * np.sin(np.arange(H)[:, None] * 1.3) * 0.5 + 0.5)[..., None]
gray = cv2.cvtColor((op * 255).astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
relief = cv2.filter2D(gray, -1, np.array([[-1, -1, 0], [-1, 0, 1], [0, 1, 1]], np.float32)) * 0.6
oil = sat(np.clip(op * (0.93 + 0.07 * canvas) + relief[..., None] * 0.25, 0, 1), 1.15)
save("oil", oil)
# 3. painted cinematic light: bloom from the sunset, light rays from the windows, warm glow, vignette
bright = np.clip((im - 0.62) * 2.6, 0, 1); bright[int(H * 0.47):] *= 0.3
bloom = cv2.GaussianBlur(bright, (0, 0), 14) * 0.8 + cv2.GaussianBlur(bright, (0, 0), 40) * 0.6
cx, cy = int(W * 0.78), int(H * 0.05); rays = np.zeros_like(bright)
for k in range(1, 36):   # radial blur of the bright mask = god rays
    s = 1 - k * 0.012; M = np.float32([[s, 0, cx * (1 - s)], [0, s, cy * (1 - s)]])
    rays += cv2.warpAffine(bright, M, (W, H)) * (1 - k / 36)
rays = rays / 12 * np.array((0.55, 0.8, 1.0))   # BGR: warm orange rays
yy, xx = np.mgrid[0:H, 0:W]; vig = 1 - 0.35 * (((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
warm = np.array((0.88, 0.97, 1.08))
cine = np.clip((1 - (1 - im) * (1 - np.clip(bloom + rays, 0, 1))) * warm * vig[..., None], 0, 1)
save("cinematic-light", sat(cine, 1.1))
# 4. retro 90s cel anime: softer line, halation, teal shadows + warm highlights, film grain, gate weave
soft = cv2.GaussianBlur(im, (0, 0), 0.9)
hal = cv2.GaussianBlur(np.clip((soft - 0.7) * 3, 0, 1), (0, 0), 6) * np.array((0.2, 0.35, 0.6))
lum = soft.mean(2, keepdims=True)
tone = soft + (1 - lum) * np.array((0.05, 0.03, -0.02)) * 0.8 + lum * np.array((-0.03, 0.0, 0.04))
grain = rng.normal(0, 0.045, (H, W, 1)).astype(np.float32)
retro = np.clip(sat(np.clip(tone + hal, 0, 1), 1.2) + grain, 0, 1)
retro = np.roll(retro, 1, axis=1)
save("retro90s", retro)
print("POST_DONE")
