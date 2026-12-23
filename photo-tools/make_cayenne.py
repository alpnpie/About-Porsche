"""Cayenne Electric for the carousel, from a Wikimedia Commons photo.
usage: make_cayenne.py <cutout png 3000px> <out png>
"""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
im = Image.open(sys.argv[1]).convert('RGBA'); K = im.width / 1300
rgb = im.convert('RGB'); a = im.split()[3]
def cover(poly, fill, blur=2):
    m = Image.new('L', im.size); ImageDraw.Draw(m).polygon([(x*K, y*K) for x, y in poly], fill=255)
    rgb.paste(Image.new('RGB', im.size, fill), mask=m.filter(ImageFilter.GaussianBlur(blur)))
cover(((1055, 436), (1196, 431), (1197, 482), (1056, 490)), (15, 17, 22))   # number plate
def patch(x, y, w, h, dx, dy):
    """Copy nearby paint over a detail, with soft edges."""
    b = [int(v*K) for v in (x, y, x+w, y+h)]; s = [int(v*K) for v in (x+dx, y+dy)]
    src = rgb.crop((s[0], s[1], s[0]+b[2]-b[0], s[1]+b[3]-b[1])); m = Image.new('L', src.size)
    ImageDraw.Draw(m).ellipse((4, 4, src.width-4, src.height-4), fill=255); rgb.paste(src, b[:2], m.filter(ImageFilter.GaussianBlur(5)))
patch(1072, 324, 36, 26, 38, 0)   # bonnet crest
x = np.asarray(rgb, 'f')/255; al = np.asarray(a.filter(ImageFilter.GaussianBlur(1)), 'f')/255; al = np.clip((al-.35)/.55, 0, 1)
l = (x @ np.array([.3, .59, .11], 'f'))[..., None]
x = x*(1 - .28*np.clip((l-.45)/.5, 0, 1))                        # calm the bright sky reflections
x = np.clip(x**1.18*.96, 0, 1)
car = Image.fromarray((np.dstack([x, al])*255).astype('uint8'), 'RGBA').crop(im.getbbox() if False else a.point(lambda v: 255*(v > 128)).getbbox())
car = car.transpose(Image.FLIP_LEFT_RIGHT)
W, H = 2400, 900; w = 1800; car = car.resize((w, round(w*car.height/car.width)), Image.LANCZOS)
cv = Image.new('RGBA', (W, H)); x0 = (W-w)//2; y0 = H-car.height-34
sh = Image.new('L', (W, H)); d = ImageDraw.Draw(sh); sx = lambda f: x0+w*f; sy = lambda f: y0+car.height*f
d.polygon([(sx(.02), sy(.90)), (sx(.42), sy(1.0)), (sx(.98), sy(.80)), (sx(.94), sy(.72)), (sx(.3), sy(.82))], fill=235)
sh = sh.filter(ImageFilter.GaussianBlur(16)); cv.paste(Image.new('RGBA', (W, H), (0, 0, 0, 255)), mask=sh)
cv.alpha_composite(car, (x0, y0)); cv.save(sys.argv[2], optimize=True); print(car.size)
