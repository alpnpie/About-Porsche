"""Render tampak samping mobil dari model Sketchfab, tanpa logo.

blender -b --factory-startup -P render_cars.py -- <mobil> <folder GLB> <keluar.png> [sampel]
mobil: turbo | panamera | 918 | gt3sc | carrera | taycan
Gambar putaran: PUTAR=0,2,...,40 LEBAR=1600, lalu <keluar> adalah folder. SIMPAN=adegan.blend menyimpan adegan
untuk dilihat live: blender adegan.blend -P live.py
Lisensi dan pembuat model tercatat di footer index.html.
"""
import bmesh
import bpy, sys, os, glob, math
import numpy as np
from mathutils import Matrix, Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import studio

args = sys.argv[sys.argv.index('--') + 1:]
car, folder, out = args[:3]
samples = int(args[3]) if len(args) > 3 else 64
for o in list(bpy.data.objects): bpy.data.objects.remove(o)

def verts(o):
    v = np.empty(len(o.data.vertices) * 3, 'f'); o.data.vertices.foreach_get('co', v)
    m = np.array(o.matrix_world); return v.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]

def load(pattern, length):
    """Impor GLB, hadapkan ke kiri, samakan skala ke panjang asli (m), roda di z=0."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=glob.glob(os.path.join(folder, pattern))[0])
    bpy.context.view_layer.update()
    ms = [o for o in bpy.data.objects if o not in before and o.type == 'MESH'
          and not o.name.startswith('Icosphere') and len(o.data.vertices)]
    a = np.concatenate([verts(o) for o in ms]); lo, hi = a.min(0), a.max(0); c = (lo + hi) / 2
    t = Matrix.Rotation(-math.pi / 2, 4, 'Z') @ Matrix.Scale(length / (hi[1] - lo[1]), 4) \
        @ Matrix.Translation((-c[0], -c[1], -lo[2]))
    for o in ms:
        w = o.matrix_world.copy(); o.parent = None; o.modifiers.clear(); o.matrix_world = t @ w
    bpy.context.view_layer.update()
    return ms

def box(o): v = verts(o); return v.min(0), v.max(0)
def matname(o): return o.data.materials[0].name if o.data.materials and o.data.materials[0] else ''
def drop(ms, test):
    for o in [o for o in ms if test(o)]: ms.remove(o); bpy.data.objects.remove(o)
def paint(ms, test, m):
    for o in ms:
        if test(o): o.data.materials.clear(); o.data.materials.append(m)

def keep_parts(o, test):
    """Sisakan hanya potongan mesh terpisah yang kotaknya lolos test(lo, hi)."""
    import bmesh
    v = verts(o); bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
    # gabungkan titik berhimpit dulu: ekspor glTF memecah titik di tiap tepi tajam
    key = {}; parent = list(range(len(v)))
    def find(i):
        while parent[i] != i: parent[i] = parent[parent[i]]; i = parent[i]
        return i
    for i, k in enumerate(map(tuple, np.round(v, 4).tolist())):
        if k in key: parent[find(i)] = find(key[k])
        else: key[k] = i
    for e in bm.edges: parent[find(e.verts[0].index)] = find(e.verts[1].index)
    roots = np.array([find(i) for i in range(len(v))]); bad = set()
    for r in np.unique(roots):
        p = v[roots == r]
        if not test(p.min(0), p.max(0)): bad.add(r)
    bmesh.ops.delete(bm, geom=[x for x in bm.verts if roots[x.index] in bad], context='VERTS')
    bm.to_mesh(o.data); bm.free()

def cut_faces(o, test):
    """Sisakan hanya sisi yang titik tengahnya lolos test(pusat)."""
    import bmesh
    bm = bmesh.new(); bm.from_mesh(o.data); m = o.matrix_world
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if not test(m @ f.calc_center_median())], context='FACES')
    bm.to_mesh(o.data); bm.free()

black = studio.mat('polos', (.012, .012, .014), rough=.3)
window = studio.mat('kaca', (.012, .014, .017), rough=.06, coat=1)
width = 5.4

if car == 'turbo':
    ms = load('2021_porsche_911_turbo_s*.glb', 4.535)
    drop(ms, lambda o: 'Hood_a_Badges' in o.name or 'CalliperBadging' in o.name or 'Rim_a_Badges' in o.name)
    paint(ms, lambda o: matname(o) == 'glass' and 'LightRear' not in o.name, window)
elif car == 'panamera':
    ms = load('porsche_panamera*.glb', 5.052); width = 5.9
    drop(ms, lambda o: matname(o).startswith('badge1'))
    paint(ms, lambda o: matname(o).startswith('logo'), black)
    def ehybrid(o):   # tulisan e-hybrid tidak cocok dengan spesifikasi model dasar
        lo, hi = box(o); hit = 'door-F' in o.name and -1.0 < lo[0] and hi[0] < -.6 and .6 < lo[2] and hi[2] < .8 and max(abs(lo[1]), abs(hi[1])) > .85 and min(abs(lo[1]), abs(hi[1])) > .8
        return hit
    drop(ms, ehybrid)
    paint(ms, lambda o: matname(o) == 'glass', window)
    paint(ms, lambda o: matname(o) == 'paint', studio.mat('cat', (.018, .035, .075), metal=.55, rough=.3, coat=1))
elif car == '918':
    ms = load('porsche_918*.glb', 4.643)
    def hub(o):
        lo, hi = box(o); return matname(o) == 'Detail' and hi[0]-lo[0] < .12 and hi[2] < .5 and max(abs(lo[1]), abs(hi[1])) > .8
    paint(ms, hub, black)
    for o in ms:   # lambang kap mesin
        if matname(o) == 'Detail': keep_parts(o, lambda lo, hi: not (hi[0] < -1.7 and max(abs(lo[1]), abs(hi[1])) < .15))
    paint(ms, lambda o: matname(o).startswith('Window_Glass') and 'Red' not in matname(o), window)
elif car == 'carrera':
    ms = load('2019_porsche_911_carrera_4s*.glb', 4.542)
    paint(ms, lambda o: 'vpnt' in matname(o), studio.mat('cat', (.3, .001, .003), metal=.3, rough=.32, coat=.35))
    paint(ms, lambda o: 'vgla' in matname(o), window)
    paint(ms, lambda o: 'CALIP' in matname(o), black)
    paint(ms, lambda o: 'vwhl' in matname(o), studio.mat('velg', (.30, .31, .33), metal=.85, rough=.3))
elif car == 'taycan':
    ms = load('porsche_taycan.glb', 4.963); width = 5.8
    glassy = ('Windows', 'steklo')
    for o in ms:   # tulisan electric di spatbor
        if matname(o).startswith('Carrara'): continue
        cut_faces(o, lambda c: not (-.93 < c.x < -.70 and .70 < c.z < .775 and abs(c.y) > .88))
    paint(ms, lambda o: any(k in matname(o) for k in glassy), window)
    paint(ms, lambda o: matname(o).startswith('Carrara'), studio.mat('cat', (.62, .64, .66), metal=.1, rough=.28, coat=1))
    paint(ms, lambda o: matname(o) == 'Rims1', studio.mat('velg', (.16, .165, .175), metal=.8, rough=.3))
    dull = studio.mat('pudar', (.006, .006, .007), rough=.9)
    next(n for n in dull.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Specular IOR Level'].default_value = 0
    for o in ms:   # sisi rusak di bawah tiang tengah
        if matname(o) != 'Black': continue
        o.data.materials.append(dull); k = len(o.data.materials) - 1
        for f in o.data.polygons:
            c = o.matrix_world @ f.center
            if .14 < c.x < .42 and .945 < c.z < 1.06 and .7 < abs(c.y) < .9: f.material_index = k
else:
    red = studio.mat('cat', (.3, .002, .004), metal=.35, rough=.3, coat=1)
    ms = load('2019*.glb', 4.519)
    drop(ms, lambda o: 'Logo' in matname(o) or 'Bumper_F' in o.name or any(k in matname(o) for k in ('Tyre', 'Rim', 'Brake')))
    paint(ms, lambda o: '1228010001' in matname(o), red)
    paint(ms, lambda o: matname(o) == 'SMI_Glass1', window)
    g = load('2025*.glb', 4.570)
    wheel = lambda o: '3DWheel' in matname(o) or 'CalliperA_Zone' in matname(o)
    drop(g, lambda o: not wheel(o) and not any(k in matname(o) for k in ('Paint', 'Coloured', 'Base', 'Grille', 'Carbon1')) or 'SeatBelt' in o.name)
    # samakan sumbu roda depan: panjang bumper kedua mobil beda
    for o in g: o.matrix_world = Matrix.Translation((.01, 0, 0)) @ o.matrix_world
    bpy.context.view_layer.update()
    for o in g:
        if not wheel(o): cut_faces(o, lambda c: c.x < (-1.5 if 'Paint' in matname(o) else -1.42) and c.z < .6)
    paint(g, lambda o: 'GrilleAlpha' in matname(o), black)
    paint(g, lambda o: 'Paint' in matname(o), red)

def drop_doubles(o):
    """Model Taycan menyimpan tiap permukaan dua kali (bolak-balik) di tempat yang sama, sehingga bayangannya belang.
    Sisakan satu, yang menghadap ke luar."""
    d = o.data; m = o.matrix_world; best = {}; drop = []
    P = [m @ v.co for v in d.vertices]; mid = sum(P, Vector()) / len(P)
    for f in d.polygons:
        q = [P[i] for i in f.vertices]; key = tuple(sorted(tuple(round(x, 5) for x in v) for v in q))
        out_ = (q[1]-q[0]).cross(q[2]-q[0]).dot(q[0] - mid)
        if key in best:
            if out_ > best[key][0]: drop.append(best[key][1]); best[key] = (out_, f.index)
            else: drop.append(f.index)
        else: best[key] = (out_, f.index)
    drop = set(drop); b = bmesh.new(); b.from_mesh(d); b.faces.ensure_lookup_table()
    bmesh.ops.delete(b, geom=[b.faces[i] for i in drop], context='FACES_ONLY'); b.to_mesh(d); b.free()
    return len(drop)

if car == 'taycan': print('DOBEL', sum(drop_doubles(o) for o in ms))

def patch(centre, half, ring, normal, lift, name):
    """Tutup cacat atau lambang dengan bidang halus yang mengikuti lengkung bodi di sekelilingnya.
    normal: sumbu tembak (1 = samping kiri, 2 = dari atas). centre/half: dua sumbu lainnya."""
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); dg.update()
    a, b = (0, 2) if normal == 1 else (0, 1)
    def shoot(u, w):
        o = [0, 0, 0]; o[a], o[b] = u, w; o[normal] = -3 if normal == 1 else 3
        d = (0, 1, 0) if normal == 1 else (0, 0, -1)
        h = bpy.context.scene.ray_cast(dg, o, d); return (h[1][normal], h[4]) if h[0] else (None, None)
    pts = []; mats = {}
    for u in np.linspace(-half[0]-ring, half[0]+ring, 33):
        for w in np.linspace(-half[1]-ring, half[1]+ring, 33):
            if (u/half[0])**2 + (w/half[1])**2 < 1.05: continue
            y, o = shoot(centre[0]+u, centre[1]+w)
            if y is not None: pts.append((u, w, y)); mats[o.data.materials[0].name] = mats.get(o.data.materials[0].name, 0) + 1
    m = max(mats, key=mats.get); p = np.array(pts); B = lambda u, w: np.stack([u**0, u, w, u*w, u*u, w*w, u**3, w**3, u*u*w, u*w*w], -1)
    keep = np.ones(len(p), bool)
    for _ in range(5):
        k = np.linalg.lstsq(B(p[keep, 0], p[keep, 1]), p[keep, 2], rcond=None)[0]; r = np.abs(B(p[:, 0], p[:, 1]) @ k - p[:, 2]); keep = r < max(.0012, 2.5*np.median(r))
    R, T = np.meshgrid(np.linspace(0, 1, 14), np.linspace(0, 2*math.pi, 49)[:-1], indexing='ij'); u, w = R*np.cos(T)*half[0], R*np.sin(T)*half[1]
    out_ = -1 if normal == 1 else 1; z = B(u, w) @ k + out_*lift*np.sqrt(1 - R*.98)
    inner = [shoot(centre[0]+x, centre[1]+y)[0] - float(B(np.array(x), np.array(y)) @ k) for x, y in zip(u[::3, ::6].ravel(), w[::3, ::6].ravel())]
    print('TAMBAL', name, m, 'ring', round(float(r[keep].max()), 4), 'isi', round(min(inner), 4), round(max(inner), 4))
    if normal == 2:
        for o in ms:
            q = verts(o); du, dw = q[:, 0]-centre[0], q[:, 1]-centre[1]; fit = B(du, dw) @ k
            hit = np.nonzero(((du/half[0])**2 + (dw/half[1])**2 < .95) & (np.abs(q[:, 2]-fit) < .02))[0]
            if not len(hit): continue
            inv = o.matrix_world.inverted()
            for h in hit: o.data.vertices[h].co = inv @ Vector((q[h, 0], q[h, 1], fit[h] - .003))
            o.data.update()
    v = np.zeros((u.size, 3)); v[:, a] = centre[0]+u.ravel(); v[:, b] = centre[1]+w.ravel(); v[:, normal] = z.ravel()
    n = 48; f = [(i*n+j, i*n+(j+1) % n, (i+1)*n+(j+1) % n, (i+1)*n+j) for i in range(13) for j in range(n)]
    d = bpy.data.meshes.new(name); d.from_pydata(v.tolist(), [], f); d.update()
    if d.polygons[200].normal[normal]*out_ < 0: d.flip_normals()
    d.shade_smooth(); d.materials.append(bpy.data.materials[m]); bpy.context.collection.objects.link(bpy.data.objects.new(name, d))

crest = {'turbo': -2.10, 'carrera': -2.07, 'panamera': -2.27, 'taycan': -2.25}.get(car)
if crest: patch((crest, 0), (.055, .05), .05, 2, .0015, 'kap')
if car in ('carrera', 'taycan'):   # tutup lambang di tengah velg
    tyre, hub = ('3DWheel', 'velg') if car == 'carrera' else ('Tyres', 'Black')
    rim, mid = (np.concatenate([verts(o) for o in ms if k in matname(o)]) for k in (tyre, hub))
    for sx in (-1, 1):
        r = rim[(rim[:, 0] * sx > 0) & (rim[:, 1] < 0)]; lo, hi = r.min(0), r.max(0); cx, cz = (lo[0] + hi[0]) / 2, (lo[2] + hi[2]) / 2
        h = mid[(np.hypot(mid[:, 0] - cx, mid[:, 2] - cz) < .05) & (mid[:, 1] < 0)]
        bpy.ops.mesh.primitive_cylinder_add(radius=.037, depth=.012, location=(cx, h[:, 1].min() - .004, cz), rotation=(math.pi / 2, 0, 0), vertices=64)
        bpy.context.object.data.materials.append(black)
if os.environ.get('LIST'):
    for o in sorted(ms, key=matname):
        lo, hi = box(o); print('PART', o.name[:44], '|', [m.name if m else None for m in o.data.materials], '|', len(o.data.vertices), '|', *(f'{x:.2f}' for x in (*lo, *hi)))
def drop_letters(o, x0=1.95, half=.32, z=(.68, .87)):
    """Buang tulisan di buritan: potongan mesh terpisah yang seluruhnya ada di area tulisan."""
    q = verts(o)
    if not len(q) or not ((q[:, 0] > x0) & (np.abs(q[:, 1]) < half) & (q[:, 2] > z[0]) & (q[:, 2] < z[1])).any(): return 0
    _, idx = np.unique(q.round(4), axis=0, return_inverse=True); idx = idx.ravel(); up = list(range(idx.max() + 1))
    def root(a):
        while up[a] != a: up[a] = up[up[a]]; a = up[a]
        return a
    for f in o.data.polygons:
        r = root(idx[f.vertices[0]])
        for v in f.vertices[1:]: up[root(idx[v])] = r
    lab = np.array([root(a) for a in idx]); drop = []
    inside = (q[:, 0] > x0) & (np.abs(q[:, 1]) < half) & (q[:, 2] > z[0]) & (q[:, 2] < z[1])
    bad = set(np.unique(lab[inside])) - set(np.unique(lab[~inside]))
    bad = {b for b in bad if np.ptp(q[lab == b][:, 1]) < .2 and np.ptp(q[lab == b][:, 2]) < .06}
    drop = [f.index for f in o.data.polygons if lab[f.vertices[0]] in bad]
    if drop:
        b = bmesh.new(); b.from_mesh(o.data); b.faces.ensure_lookup_table()
        bmesh.ops.delete(b, geom=[b.faces[i] for i in drop], context='FACES'); b.to_mesh(o.data); b.free()
        print('HURUF', o.name[:50], matname(o)[:30], len(bad), len(drop))
    return len(drop)

if car in ('turbo', 'carrera', 'panamera', 'taycan'):
    for o in ms:
        if not matname(o).startswith('cat') and 'RegionA' not in matname(o): drop_letters(o, z=(.68, .905 if car == 'panamera' else .87))
        if 'ManufacturerPlate' in o.name: o.data.materials.clear(); m = studio.mat('pelat', (.01, .01, .012), rough=.6); next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Specular IOR Level'].default_value = .1; o.data.materials.append(m)

if os.environ.get('PUTAR'):
    # Mobil berputar di tempat, 0 = samping, 90 = depan, -90 = belakang. Sisi sebaliknya dicerminkan di browser. PUTAR = daftar sudut, keluaran = folder.
    poros = bpy.data.objects.new('poros', None); bpy.context.collection.objects.link(poros); bpy.context.view_layer.update()
    for o in [o for o in bpy.data.objects if o.type == 'MESH' and o.parent is None]:
        o.parent = poros; o.matrix_parent_inverse = Matrix()
    wide = int(os.environ.get('LEBAR', 1200))
    studio.setup(width, samples=samples, res=(wide, wide // 2)); studio.near(width * 1.05); studio.even_lights()
    if car == 'carrera': bpy.context.scene.view_settings.look = 'AgX - Punchy'
    bpy.context.scene.render.use_persistent_data = True
    if os.environ.get('SIMPAN'):   # simpan adegan .blend untuk dibuka di Blender
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(os.environ['SIMPAN']), compress=True)
    for deg in map(int, os.environ['PUTAR'].split(',')):
        f = os.path.join(os.path.abspath(out), f'{deg}.png')
        if os.path.exists(f): continue
        poros.rotation_euler.z = math.radians(deg); studio.render(f)
    sys.exit()
studio.setup(width, samples=samples, res=(2400, 900) if samples > 40 else (1200, 450))
if car == 'carrera': bpy.context.scene.view_settings.look = 'AgX - Punchy'
studio.render(out)
