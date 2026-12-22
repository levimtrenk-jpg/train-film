import sys
from PIL import Image
im=Image.open(sys.argv[1]); w,h=im.size; f=w/1920
im.crop((int(1150*f),int(400*f),int(1500*f),int(800*f))).resize((525,600)).save(sys.argv[2])
