"""PNG hasil render putaran -> assets/spin. Pakai: python3 blender/frames_to_webp.py <folder berisi g_<mobil>/<sudut>.png>

Tiap gambar dipangkas ke isinya supaya hemat memori; posisinya dicatat di frames.json (piksel pada bidang 1400x700).
<mobil>-rest.webp dipakai tanpa JavaScript."""
import sys, os, json
from PIL import Image, ImageOps
from concurrent.futures import ThreadPoolExecutor

src = sys.argv[1]
REST = {'turbo': 42, 'carrera': 180, 'panamera': 138, 'taycan': 66}   # sama dengan data-rest di index.html
cars = [c for c in REST if len(os.listdir(f'{src}/g_{c}')) == 61]

def one(job):
    c, k = job
    m = Image.open(f'{src}/g_{c}/{k * 3 - 90}.png').convert('RGBA')
    # Lantai menyisakan kabut alpha tipis di seluruh bidang: dibuang halus, lalu dipangkas
    m.putalpha(m.getchannel('A').point(lambda a: max(0, round((a - 12) * 255 / 243))))
    box = m.getchannel('A').getbbox()
    os.makedirs(f'assets/spin/{c}', exist_ok=True)
    m.crop(box).save(f'assets/spin/{c}/{k}.webp', quality=78, alpha_quality=80, method=4)
    return c, k, [box[0], box[1], box[2] - box[0], box[3] - box[1]]

meta = {c: [None] * 61 for c in cars}
with ThreadPoolExecutor(4) as pool:
    for c, k, b in pool.map(one, [(c, k) for c in cars for k in range(61)]): meta[c][k] = b
for c in cars:
    a = REST[c]; flip = a > 90; m = Image.open(f'{src}/g_{c}/{180 - a if flip else a}.png').convert('RGBA')
    (ImageOps.mirror(m) if flip else m).save(f'assets/spin/{c}-rest.webp', quality=86, alpha_quality=90, method=4)
json.dump(meta, open('assets/spin/frames.json', 'w'), separators=(',', ':'))
print(cars)
