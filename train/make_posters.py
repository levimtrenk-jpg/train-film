"""Poster images for the ad frames (invented, no real brands). Hebrew text reversed for LTR drawing."""
import cv2, numpy as np, random, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
OUT = "/home/claude/train/posters"; os.makedirs(OUT, exist_ok=True)
F = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"; FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
SER = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
HD = "/home/claude/anim-engine/films/violin/assets/hdri/"
R = lambda s: s
random.seed(7)
def font(p, s): return ImageFont.truetype(p, s)
def hdr_photo(name, x0, y0, w, h, ev=0.0, size=(900, 600)):
    im = cv2.imread(HD + name, cv2.IMREAD_UNCHANGED)[..., ::-1].astype(np.float32)
    H, W = im.shape[:2]
    c = im[int(y0 * H):int((y0 + h) * H), int(x0 * W):int((x0 + w) * W)] * (2 ** ev)
    c = c / (1 + c); c = np.clip(c ** (1 / 2.2) * 1.15, 0, 1)
    return Image.fromarray((c * 255).astype(np.uint8)).resize(size, Image.LANCZOS)
def text_lines(d, x, y, w, n, size, col, rtl=True):
    for i in range(n):
        lw = int(w * random.uniform(0.55, 1.0))
        x0 = x + w - lw if rtl else x
        d.rounded_rectangle([x0, y + i * size * 1.7, x0 + lw, y + i * size * 1.7 + size * 0.55], radius=2, fill=col)
def rtext(d, xy_right, s, f, col):
    w = d.textlength(R(s), font=f); d.text((xy_right[0] - w, xy_right[1]), R(s), font=f, fill=col)

W_, H_ = 1500, 1000   # 3:2 like the frames
# 1 travel: snowy field photo, big title
p = Image.new("RGB", (W_, H_), (245, 243, 238)); d = ImageDraw.Draw(p)
p.paste(hdr_photo("snowy_field.hdr", 0.3, 0.3, 0.3, 0.3, ev=-0.5, size=(W_, 640)), (0, 0))
d.rectangle([0, 640, W_, H_], fill=(22, 52, 88))
rtext(d, (W_ - 60, 670), "החורף מחכה לכם בצפון", font(FB, 92), (250, 250, 245))
text_lines(d, 60, 820, 900, 3, 30, (160, 180, 205))
d.ellipse([60, 690, 200, 830], outline=(250, 250, 245), width=6)
p.save(OUT + "/p1_travel.jpg", quality=92)
# 2 bookstore: warm, big book shapes
p = Image.new("RGB", (W_, H_), (236, 222, 196)); d = ImageDraw.Draw(p)
for i, c in enumerate([(150, 40, 35), (40, 70, 60), (200, 150, 60), (60, 60, 90), (120, 80, 50)]):
    x = 120 + i * 150; d.rectangle([x, 300 - i * 15, x + 120, 820], fill=c); d.rectangle([x + 15, 360, x + 105, 380], fill=(240, 225, 190))
rtext(d, (W_ - 70, 90), "שבוע הספר", font(SER, 120), (60, 35, 25))
rtext(d, (W_ - 70, 260), "כל ספר שני בחצי מחיר", font(F, 56), (90, 60, 40))
text_lines(d, 900, 420, 520, 6, 26, (150, 120, 90))
d.rectangle([900, 760, W_ - 70, 860], fill=(150, 40, 35)); rtext(d, (W_ - 110, 785), "רק עד סוף החודש", font(FB, 50), (250, 240, 220))
p.save(OUT + "/p2_books.jpg", quality=92)
# 3 concert: dark, spotlight, violin-ish silhouette
p = Image.new("RGB", (W_, H_), (18, 16, 28)); d = ImageDraw.Draw(p)
g = Image.new("L", (W_, H_), 0); gd = ImageDraw.Draw(g); gd.ellipse([350, -200, 1150, 900], fill=255)
g = g.filter(ImageFilter.GaussianBlur(160)); p = Image.composite(Image.new("RGB", (W_, H_), (120, 70, 140)), p, g); d = ImageDraw.Draw(p)
d.ellipse([650, 380, 850, 700], fill=(25, 15, 20)); d.rectangle([735, 120, 765, 400], fill=(25, 15, 20))
rtext(d, (W_ - 70, 760), "ערב מיתרים", font(FB, 110), (245, 220, 170))
text_lines(d, 70, 800, 600, 3, 30, (170, 150, 180), rtl=False)
p.save(OUT + "/p3_concert.jpg", quality=92)
# 4 public notice: white, icons, safety (keep belongings)
p = Image.new("RGB", (W_, H_), (250, 250, 248)); d = ImageDraw.Draw(p)
d.rectangle([0, 0, W_, 150], fill=(0, 102, 70)); rtext(d, (W_ - 60, 30), "נוסעים יקרים", font(FB, 80), (255, 255, 255))
for i in range(3):
    cx = 250 + i * 500; d.ellipse([cx - 120, 230, cx + 120, 470], outline=(0, 102, 70), width=14)
    d.rectangle([cx - 50, 300, cx + 50, 400], fill=(0, 102, 70))
    text_lines(d, cx - 190, 540, 380, 4, 26, (110, 110, 110))
d.rectangle([60, 880, W_ - 60, 900], fill=(230, 180, 30))
p.save(OUT + "/p4_notice.jpg", quality=92)
# 5 museum: winter sky photo, minimal
p = hdr_photo("winter_sky.hdr", 0.05, 0.38, 0.4, 0.3, ev=0.3, size=(W_, H_)); d = ImageDraw.Draw(p)
d.rectangle([0, H_ - 260, W_, H_], fill=(240, 236, 228))
rtext(d, (W_ - 70, H_ - 230), "אור אחרון", font(SER, 100), (30, 30, 35))
text_lines(d, 70, H_ - 200, 600, 3, 28, (120, 120, 125), rtl=False)
p.save(OUT + "/p5_museum.jpg", quality=92)
# 6 clinic/insurance style ad: pastel, family silhouette (abstract)
p = Image.new("RGB", (W_, H_), (215, 232, 240)); d = ImageDraw.Draw(p)
for cx, r in ((350, 110), (560, 90), (450, 60)):
    d.ellipse([cx - r * 0.45, 330 - r, cx + r * 0.45, 330 - r * 0.1], fill=(70, 110, 140))
    d.rounded_rectangle([cx - r * 0.7, 330, cx + r * 0.7, 330 + r * 3], radius=40, fill=(70, 110, 140))
rtext(d, (W_ - 70, 150), "דואגים לכל המשפחה", font(FB, 78), (30, 60, 90))
text_lines(d, 820, 320, 600, 5, 28, (100, 130, 150))
p.save(OUT + "/p6_family.jpg", quality=92)
# 7 line map strip (long, 6:1)
p = Image.new("RGB", (2400, 400), (246, 246, 242)); d = ImageDraw.Draw(p)
d.rectangle([0, 0, 2400, 70], fill=(40, 40, 45))
rtext(d, (2350, 10), "קו הלילה", font(FB, 46), (255, 255, 255))
d.rectangle([100, 215, 2300, 235], fill=(200, 40, 40))
for i in range(12):
    x = 120 + i * 196; last = i == 0
    d.ellipse([x - 22, 203, x + 22, 247], fill=(255, 255, 255), outline=(200, 40, 40), width=7)
    if last: d.ellipse([x - 30, 195, x + 30, 255], outline=(20, 20, 20), width=6)
    text_lines(d, x - 60, 290 if i % 2 else 130, 120, 1, 26, (60, 60, 60))
p.save(OUT + "/map_strip.jpg", quality=92)
# 8 door stickers: caution hand, priority seat
p = Image.new("RGBA", (400, 400), (0, 0, 0, 0)); d = ImageDraw.Draw(p)
d.rounded_rectangle([10, 10, 390, 390], radius=40, fill=(250, 200, 20)); d.rounded_rectangle([40, 40, 360, 360], radius=30, outline=(20, 20, 20), width=10)
d.rounded_rectangle([150, 110, 250, 300], radius=40, fill=(20, 20, 20)); d.polygon([(250, 140), (320, 180), (250, 230)], fill=(20, 20, 20))
p.save(OUT + "/st_caution.png")
p = Image.new("RGBA", (400, 400), (0, 0, 0, 0)); d = ImageDraw.Draw(p)
d.rounded_rectangle([10, 10, 390, 390], radius=30, fill=(30, 90, 160))
d.ellipse([170, 60, 230, 120], fill=(255, 255, 255)); d.rounded_rectangle([160, 130, 240, 260], radius=20, fill=(255, 255, 255)); d.rectangle([150, 250, 270, 290], fill=(255, 255, 255))
p.save(OUT + "/st_priority.png")
# 9 LCD next station screen
p = Image.new("RGB", (1200, 300), (8, 10, 14)); d = ImageDraw.Draw(p)
d.rectangle([0, 0, 1200, 60], fill=(200, 40, 40)); rtext(d, (1170, 6), "התחנה הבאה", font(FB, 40), (255, 255, 255))
rtext(d, (1170, 100), "תחנה אחרונה", font(FB, 110), (255, 200, 90))
p.save(OUT + "/lcd.jpg", quality=92)
print("ok", sorted(os.listdir(OUT)))
