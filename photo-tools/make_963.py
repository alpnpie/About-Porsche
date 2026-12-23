"""Prepare the Porsche 963 pictures from Wikimedia Commons originals.
usage: make_963.py <photo folder> <cutout png 3000px> <front 3000px jpg> <out folder>
"""
import sys, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
src, cut, front, out = sys.argv[1:5]
K = 3000 / 1400
z1 = lambda x, y: ((340 + x/6)*K, (540 + y/6)*K)
z2 = lambda x, y: ((740 + x*520/1115)*K, (70 + y*170/364)*K)
z3 = lambda x, y: ((80 + x/1.609)*K, (520 + y/1.609)*K)
rng = np.random.default_rng(3)

base = Image.open(front).convert('RGB'); W, H = base.size
# paint over the brand crest on the bonnet, then redraw the two stripes under it
patch = Image.new('RGB', (W, H), (0, 0, 0)); d = ImageDraw.Draw(patch)
px = base.load(); r = [px[int(a), int(b)] for a, b in (z1(330, 300), z1(600, 330), z1(430, 460), z1(420, 250))]
d.rectangle((0, 0, W, H), fill=tuple(int(np.median([c[i] for c in r])) for i in range(3)))
for a, b in (((490, 210), (270, 515)), ((625, 225), (380, 530))): d.line([z1(*a), z1(*b)], fill=(24, 10, 14), width=6)
patch = patch.filter(ImageFilter.GaussianBlur(1.1))
patch = Image.fromarray(np.clip(np.asarray(patch, 'f') + rng.normal(0, 3, (H, W, 1)), 0, 255).astype('uint8'))
m = Image.new('L', (W, H)); ImageDraw.Draw(m).polygon([z1(*p) for p in ((405, 262), (590, 282), (560, 360), (490, 408), (405, 424), (355, 385), (375, 320))], fill=255)
base.paste(patch, mask=m.filter(ImageFilter.GaussianBlur(2)))

# the automatic matte loses the thin rear wing: add it back by hand
a = Image.open(cut).split()[3]; w = Image.new('L', (W, H)); d = ImageDraw.Draw(w)
for poly in (((30, 45), (88, 35), (88, 195), (30, 195)), ((88, 112), (520, 122), (1045, 140), (1045, 190), (88, 165)),
             ((400, 80), (536, 50), (538, 180), (505, 182), (500, 364), (440, 330), (335, 195)),
             ((1042, 70), (1065, 60), (1060, 200), (1050, 320), (1036, 320), (1040, 200))): d.polygon([z2(*p) for p in poly], fill=255)
alpha = np.maximum(np.asarray(a.filter(ImageFilter.GaussianBlur(1.2)), 'f'), np.asarray(w.filter(ImageFilter.GaussianBlur(1.5)), 'f'))
alpha = np.clip((alpha - 60) / 170, 0, 1)

# daylight to night
x = np.asarray(base, 'f') / 255; lum = x @ np.array([.3, .59, .11], 'f'); sat = x.max(2) - x.min(2)
grey = lum[..., None] * np.array([.93, .97, 1.06], 'f'); k = np.clip(sat*2.2, 0, 1)[..., None]
x = grey*(1-k) + x*k; x = x**1.75 * .80
yy = np.linspace(0, 1, H)[:, None]; xx = np.linspace(0, 1, W)[None]
light = 1.05 - .75*np.clip((yy-.50)/.42, 0, 1)**1.3 - .55*np.clip((xx-.62)/.3, 0, 1) - .25*np.clip((.16-xx)/.16, 0, 1)
x = np.clip(x * light[..., None], 0, 1)
box = tuple(int(v*K) for v in (20, 60, 1270, 880))
car = Image.fromarray((np.dstack([x, alpha])*255).astype('uint8'), 'RGBA').crop(box)
car.resize((2000, round(2000*car.height/car.width)), Image.LANCZOS).save(f'{out}/963-front.webp', quality=86, method=6)

# lamps as their own layer
g = Image.new('L', (W, H)); d = ImageDraw.Draw(g)
for p, q, t in (((948, 240), (1118, 229), 15), ((925, 299), (1092, 295), 15), ((1180, 211), (1335, 204), 15), ((1152, 272), (1308, 270), 15),
                ((52, 96), (124, 118), 13), ((132, 98), (172, 118), 11), ((112, 158), (192, 178), 13)): d.line([z3(*p), z3(*q)], fill=255, width=int(t*K/1.609))
core = np.asarray(g.filter(ImageFilter.GaussianBlur(3)), 'f')/255
glow = sum(np.asarray(g.filter(ImageFilter.GaussianBlur(s)), 'f')/255*v for s, v in ((16, 1.1), (55, 1.5), (150, 1.9)))
al = np.clip(core + glow, 0, 1); hot = np.clip(core*1.4 + glow*.5, 0, 1)[..., None]
rgb = np.array([1, .80, .62])*(1-hot) + hot
lamp = Image.fromarray((np.dstack([rgb, al])*255).astype('uint8'), 'RGBA').crop(box)
lamp.resize((1200, round(1200*lamp.height/lamp.width)), Image.LANCZOS).save(f'{out}/963-lamps.webp', quality=80, method=6)

def grade(i, gamma=1.45, gain=.95, keep=.18):
    """Pull everything but the reds towards grey and darken, so the photos read as one set."""
    x = np.asarray(i.convert('RGB'), 'f')/255; l = (x @ np.array([.3, .59, .11], 'f'))[..., None]
    red = np.clip((x[..., 0:1] - np.maximum(x[..., 1:2], x[..., 2:3]))*3, 0, 1); k = keep + (1-keep)*red
    return Image.fromarray((np.clip((l*(1-k) + x*k)**gamma*gain, 0, 1)*255).astype('uint8'))
def hide(i, x, y, r):
    """Blur a small brand crest."""
    b = i.filter(ImageFilter.GaussianBlur(r*.7)); m = Image.new('L', i.size)
    ImageDraw.Draw(m).ellipse((x-r, y-r, x+r, y+r), fill=255); i.paste(b, mask=m.filter(ImageFilter.GaussianBlur(r*.15)))
for name, w_, box_, crest, g_ in (('night', 2200, None, None, (1.15, 1, .75)), ('lemans', 1700, (500, 300, 3000, 2000), (1380, 1440, 34), (1.45, .95, .18)),
                                  ('spa', 2000, (0, 250, 5310, 2700), (562, 1897, 60), (1.45, .95, .18)), ('glen', 1500, (0, 200, 3008, 2000), None, (1.45, .95, .18)),
                                  ('engine', 1500, (700, 250, 3000, 2500), None, (1.6, .95, .3))):
    i = Image.open(f'{src}/{name}.jpg').convert('RGB')
    if crest: hide(i, *crest)
    if box_: i = i.crop(box_)
    i = i.resize((w_, round(w_*i.height/i.width)), Image.LANCZOS)
    grade(i, *g_).save(f'{out}/{name}.jpg', quality=82, optimize=True, progressive=True)
b = Image.new('RGB', car.size, (9, 9, 11)); b.paste(car, mask=car.split()[3]); l = lamp.resize(car.size); b.paste(l, mask=l.split()[3]); b.resize((1250, 820)).save(sys.argv[5])
L = car.width; f = Image.new('RGB', car.size, (9, 9, 11)); f.paste(car, mask=car.split()[3]); f.paste(lamp.resize(car.size), mask=lamp.resize(car.size).split()[3])
f.crop((int(L*.40), int(L*.36), int(L*.86), int(L*.62))).resize((1500, 848), Image.LANCZOS).save(f'{out}/lamp.jpg', quality=84, optimize=True, progressive=True)
