# tileable stockinette knit height map: columns of V stitches (each stitch = two leaning loops)
import numpy as np, cv2
CW, CH, NX, NY = 24, 28, 16, 14          # cell size px, cells
W, H = CW * NX, CH * NY
y, x = np.mgrid[0:H, 0:W].astype(np.float32)
cx = (x % CW) / CW - 0.5                  # -0.5..0.5 within column
cy = (y % CH) / CH                        # 0..1 within row
# each half of the V is an ellipse leaning toward the column centre
def loop(sgn):
    u = cx - sgn * 0.24
    v = cy - 0.5
    ang = sgn * 0.55
    ru = u * np.cos(ang) - v * np.sin(ang)
    rv = u * np.sin(ang) + v * np.cos(ang)
    d = (ru / 0.2) ** 2 + (rv / 0.62) ** 2
    return np.clip(1 - d, 0, 1) ** 0.6
h = np.maximum(loop(-1), loop(1))
# yarn twist: fine diagonal ply lines inside each loop
h = h * (0.85 + 0.15 * np.sin((x * 0.9 + y * 1.3)))
h = cv2.GaussianBlur(h, (0, 0), 0.8)
h = (h - h.min()) / (h.max() - h.min())
cv2.imwrite("posters/knit_h.png", (h * 255).astype(np.uint8))
print(W, H)
