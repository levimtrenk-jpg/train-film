"""paste_region.py OLD NEW BORDER OUT: paste NEW's border rect (x0,y0,x1,y1 0..1, y from bottom) onto OLD with an 8 px feather."""
import sys
from PIL import Image, ImageFilter, ImageDraw
old, new, b, out = sys.argv[1:5]
A = Image.open(old).convert("RGB"); B = Image.open(new).convert("RGB")
x0, y0, x1, y1 = [float(v) for v in b.split(",")]; W, H = A.size
if B.size != A.size:   # 12f: scene.py crops to the border -> place the crop at its rect (resizing it zoomed the whole frame)
    C = A.copy(); C.paste(B.resize((int(round((x1 - x0) * W)), int(round((y1 - y0) * H)))), (int(round(x0 * W)), int(round((1 - y1) * H)))); B = C
r = (int(x0 * W) + 6, int((1 - y1) * H) + 6, int(x1 * W) - 6, int((1 - y0) * H) - 6)
m = Image.new("L", A.size, 0); ImageDraw.Draw(m).rectangle(r, fill=255); m = m.filter(ImageFilter.GaussianBlur(4))
A.paste(B, (0, 0), m); A.save(out, quality=92); print("PASTED", r)
