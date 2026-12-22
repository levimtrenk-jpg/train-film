# tileable transit moquette: deep blue-grey base, woven twill, small repeating motif with sparse warm/cool flecks
import numpy as np, cv2
N = 1024; rng = np.random.default_rng(3)
y, x = np.mgrid[0:N, 0:N]
base = np.array([0.075, 0.10, 0.16])
twill = ((x + y) // 3 % 4 < 2).astype(np.float32) * 0.18 - 0.09
img = np.ones((N, N, 3)) * base * (1 + twill[..., None])
# motif grid every 64 px: small diamond in lighter blue, offset rows
c = 64
for gy in range(0, N, c):
    for gx in range(0, N, c):
        ox = gx + (c // 2 if (gy // c) % 2 else 0)
        cx, cy = ox % N + c // 2, gy + c // 2
        d = np.abs((x - cx + N // 2) % N - N // 2) + np.abs(y - cy)
        m = d < 9
        img[m] = img[m] * 0.4 + np.array([0.17, 0.24, 0.36]) * 0.6
        m2 = (d >= 9) & (d < 12)
        img[m2] = img[m2] * 0.5 + np.array([0.03, 0.04, 0.07]) * 0.5
# fleck yarns
for col, n in (([0.42, 0.09, 0.07], 900), ([0.55, 0.45, 0.2], 500), ([0.3, 0.42, 0.55], 1500)):
    px = rng.integers(0, N, n); py = rng.integers(0, N, n)
    for a, b in zip(px, py):
        img[b:b + 2, a:a + 3] = col
img += rng.normal(0, 0.012, img.shape)
img = np.clip(img, 0, 1) ** (1 / 2.2)
cv2.imwrite("posters/moquette.png", (img[..., ::-1] * 255).astype(np.uint8))
# speckled vinyl floor (tileable): blue-grey with white/black chips
N = 1024; img = np.ones((N, N, 3)) * np.array([0.05, 0.055, 0.065])
img *= (1 + cv2.GaussianBlur(rng.normal(0, 1, (N, N)), (0, 0), 25)[..., None] * 0.6)
for col, n, s in (([0.13, 0.13, 0.14], 6000, 4), ([0.015, 0.015, 0.015], 6000, 4), ([0.09, 0.1, 0.11], 5000, 5)):
    px = rng.integers(0, N - 5, n); py = rng.integers(0, N - 5, n)
    for a, b in zip(px, py):
        img[b:b + rng.integers(1, s), a:a + rng.integers(1, s)] = col
img = np.clip(img, 0, 1) ** (1 / 2.2)
cv2.imwrite("posters/floor.png", (img[..., ::-1] * 255).astype(np.uint8))
print("ok")
