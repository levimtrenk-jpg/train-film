"""Painted anime backdrop (refs: Shinkai / Ghibli backgrounds): the real HDRI view is simplified into paint strokes
(edge-preserving + oil), pushed warm and saturated, a soft glow on bright sky, then the cel-shaded characters/props go on top."""
import sys, cv2, numpy as np
fg_p, bg_p, out_p = sys.argv[1:4]
fg = cv2.imread(fg_p, cv2.IMREAD_UNCHANGED); bg = cv2.imread(bg_p)
bg = cv2.resize(bg, (fg.shape[1], fg.shape[0]))
p = cv2.edgePreservingFilter(bg, flags=cv2.RECURS_FILTER, sigma_s=40, sigma_r=0.35)
try: p = cv2.xphoto.oilPainting(p, 5, 1)
except Exception: pass
hsv = cv2.cvtColor(p, cv2.COLOR_BGR2HSV).astype(np.float32)
hsv[..., 1] = np.clip(hsv[..., 1] * 1.55 + 10, 0, 255); hsv[..., 2] = np.clip(hsv[..., 2] * 1.12 + 8, 0, 255)
p = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR).astype(np.float32)
p *= np.array([0.88, 1.0, 1.1])   # BGR: warm
import os
if os.environ.get("BGSUNSET") == "1":   # his decision Dec 21: garden ceremony at SUNSET (the garden HDRI read as midday, r15 07a)
    H_ = p.shape[0]; t = np.linspace(0, 1, H_)[:, None, None]   # 0 top -> 1 bottom
    sky = (1 - t) * np.array([150, 120, 200]) + t * np.array([70, 150, 255])   # BGR: lilac high -> deep orange low
    lum = p.mean(2, keepdims=True) / 255
    p = np.clip(p * 0.55 * np.array([0.6, 0.85, 1.25]) + sky * (0.35 + 0.4 * lum), 0, 255)
    if fg.shape[2] == 4:   # warm the cel-shaded people/props too (sunset light on them)
        fg = fg.astype(np.float32); fg[..., :3] = np.clip(fg[..., :3] * np.array([0.82, 0.95, 1.12]), 0, 255)
br = np.clip((p.mean(2, keepdims=True) - 170) / 85, 0, 1); glow = cv2.GaussianBlur(p * br, (0, 0), fg.shape[1] / 60)
p = np.clip(p + glow * 0.6, 0, 255)
if len(sys.argv) > 4 and os.path.exists(sys.argv[4]):   # a middle layer (wedding guests behind the couple in reverse shots): over the paint, under the leads
    g = cv2.imread(sys.argv[4], cv2.IMREAD_UNCHANGED); g = cv2.resize(g, (fg.shape[1], fg.shape[0]))
    ga = g[..., 3:4].astype(np.float32) / 255; p = g[..., :3].astype(np.float32) * ga + p * (1 - ga)
    m = (g[..., 3] > 128).astype(np.uint8); k = max(1, int(round(fg.shape[1] / 900)))
    e = cv2.dilate(m, np.ones((2 * k + 1, 2 * k + 1), np.uint8)) - cv2.erode(m, np.ones((3, 3), np.uint8)); p[e > 0] = (30, 26, 51)
a = fg[..., 3:4].astype(np.float32) / 255; out = fg[..., :3].astype(np.float32) * a + p * (1 - a)
if os.environ.get("GRADE", "1") == "1":   # the director Dec 24 03:25: warmer colours everywhere. A gentle global warm grade
    # (refs: Shinkai / Hosoda night and dusk frames keep a warm cast in the mid-tones, cool only in deep shadow)
    lum = out.mean(2, keepdims=True) / 255.0; mid = np.clip(1 - np.abs(lum - 0.55) * 1.8, 0, 1)
    out = out * (1 + mid * (np.array([-0.05, 0.0, 0.06]) * float(os.environ.get("WARM", "1.0"))))
    hsv_ = cv2.cvtColor(np.clip(out, 0, 255).astype(np.uint8), cv2.COLOR_BGR2HSV).astype(np.float32); hsv_[..., 1] = np.clip(hsv_[..., 1] * 1.06, 0, 255)
    out = cv2.cvtColor(hsv_.astype(np.uint8), cv2.COLOR_HSV2BGR).astype(np.float32)
cv2.imwrite(out_p, np.clip(out, 0, 255).astype(np.uint8)); print("PAINTBG ok", out_p)
