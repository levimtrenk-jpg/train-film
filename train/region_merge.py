"""Paste a region render over the approved full frame with a soft (feathered) edge.
usage: python3 region_merge.py base.png region.png x0,y0,x1,y1 out.jpg [feather_px]"""
import sys
from PIL import Image, ImageFilter, ImageDraw
base = Image.open(sys.argv[1]).convert("RGB"); reg = Image.open(sys.argv[2]).convert("RGB").resize(base.size)
x0, y0, x1, y1 = [float(v) for v in sys.argv[3].split(",")]; W, H = base.size
f = int(sys.argv[5]) if len(sys.argv) > 5 else 40
m = Image.new("L", base.size, 0); d = ImageDraw.Draw(m)
d.rectangle([x0 * W + f, (1 - y1) * H + f, x1 * W - f, (1 - y0) * H - f], fill=255)
m = m.filter(ImageFilter.GaussianBlur(f / 2))
Image.composite(reg, base, m).save(sys.argv[4], quality=92)
print("merged", sys.argv[4])
