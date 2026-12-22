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
br = np.clip((p.mean(2, keepdims=True) - 170) / 85, 0, 1); glow = cv2.GaussianBlur(p * br, (0, 0), fg.shape[1] / 60)
p = np.clip(p + glow * 0.6, 0, 255)
a = fg[..., 3:4].astype(np.float32) / 255; out = fg[..., :3].astype(np.float32) * a + p * (1 - a)
cv2.imwrite(out_p, np.clip(out, 0, 255).astype(np.uint8)); print("PAINTBG ok", out_p)
