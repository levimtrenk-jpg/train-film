import sys
from PIL import Image
im=Image.open(sys.argv[1]).convert('RGB'); W,H=im.size; out=sys.argv[2]
im.resize((W//2,H//2)).save(out+'_full.jpg',quality=85)
# 6 overlapping tiles at ~1.3x of a 1920 frame for zoomed scanning
tw,th=W*5//12,H//2
k=0
for y in (0,H-th):
    for x in (0,(W-tw)//2,W-tw):
        im.crop((x,y,x+tw,y+th)).save(out+'_t%d.jpg'%k,quality=85); k+=1
