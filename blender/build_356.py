import bpy, sys, os, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from studio import mat, setup, render
out, samples = sys.argv[-2], int(sys.argv[-1])
bpy.ops.wm.read_factory_settings(use_empty=True)
K = 2.15 / 471                       # meter per piksel acuan
X = lambda p: (p - 446) * K
Z = lambda p: (390 - p) * K

def smooth(pts, x):
    """interpolasi monoton (PCHIP)"""
    a = np.array(pts, float); xs, ys = a[:, 0], a[:, 1]
    h = np.diff(xs); d = np.diff(ys) / h; m = np.zeros(len(xs))
    for i in range(1, len(xs)-1):
        if d[i-1]*d[i] > 0:
            w1, w2 = 2*h[i]+h[i-1], h[i]+2*h[i-1]; m[i] = (w1+w2)/(w1/d[i-1]+w2/d[i])
    m[0], m[-1] = d[0], d[-1]
    i = np.clip(np.searchsorted(xs, x)-1, 0, len(h)-1); t = (x-xs[i])/h[i]
    return (2*t**3-3*t**2+1)*ys[i]+(t**3-2*t**2+t)*h[i]*m[i]+(-2*t**3+3*t**2)*ys[i+1]+(t**3-t**2)*h[i]*m[i+1]

top = [(62,292),(64,274),(68,260),(76,246),(90,232),(112,220),(145,211),(200,204),(270,199),(340,197),(430,198),(545,196),(600,197),(650,201),(700,210),(750,223),(790,239),(818,257),(834,276),(840,287),(843,300)]
bot = [(62,292),(64,308),(70,320),(84,328),(110,333),(200,338),(280,343),(600,343),(740,338),(800,331),(830,318),(840,309),(843,300)]
wid = [(62,.0),(64,.27),(68,.40),(76,.52),(90,.62),(112,.69),(150,.755),(250,.815),(430,.83),(600,.82),(690,.79),(750,.73),(795,.63),(820,.51),(834,.35),(840,.2),(843,.0)]

def surf_y(px, z):
    """setengah lebar bodi pada stasiun px, ketinggian z"""
    zt, zb, w = Z(smooth(top, px)), Z(smooth(bot, px)), smooth(wid, px); zm = zb + (zt-zb)*.44
    r = (z-zm)/((zt-zm) if z > zm else (zb-zm)); e = .62 if z > zm else .5
    s = np.clip(r, 0, 1)**(1/e); return w*np.sqrt(np.clip(1-s*s, 0, 1))**e

def mesh(name, v, f, m, smooth_=True):
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f); me.update()
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    if m: me.materials.append(m)
    if smooth_: me.polygons.foreach_set('use_smooth', [True]*len(me.polygons))
    return o

silver = mat('perak', (.60,.63,.62), .78, .29, 1)
chrome = mat('krom', (.86,.86,.87), 1, .1)
alu = mat('aluminium', (.72,.73,.74), 1, .3)
rubber = mat('ban', (.018,.018,.02), 0, .62)
dark = mat('gelap', (.008,.008,.009), 0, .8)
red = mat('kulit', (.13,.004,.007), 0, .6)
cream = mat('krem', (.75,.68,.5), 0, .35)
glass = mat('kaca', (.75,.82,.84), 0, .03, 0, .32)
lens = mat('lensa', (.8,.83,.85), .3, .08, 1)
amber = mat('lampu', (.75,.12,.01), 0, .2, 1)
gap = mat('celah', (.05,.055,.055), .2, .6)

# Bodi
N, R = 220, 96
u = (1-np.cos(np.linspace(0, math.pi, N)))/2
px = 62 + u*(843-62); v, f = [], []
for p in px:
    zt, zb, w = Z(smooth(top, p)), Z(smooth(bot, p)), smooth(wid, p); zm = zb+(zt-zb)*.44
    for k in range(R):
        a = 2*math.pi*k/R; c, s = math.cos(a), math.sin(a); e = .62 if s > 0 else .5
        v.append((X(p), w*math.copysign(abs(c)**e, c), zm+((zt-zm) if s > 0 else (zm-zb))*math.copysign(abs(s)**e, s)))
for i in range(N-1):
    for k in range(R):
        f.append((i*R+k, i*R+(k+1)%R, (i+1)*R+(k+1)%R, (i+1)*R+k))
f += [tuple(range(R))[::-1], tuple((N-1)*R+k for k in range(R))]
body = mesh('bodi', v, f, silver); body.data.materials.append(dark); body.data.materials.append(red)

def cut(obj):
    m = body.modifiers.new('cut', 'BOOLEAN'); m.object = obj; m.operation = 'DIFFERENCE'; m.solver = 'EXACT'; m.material_mode = 'TRANSFER'
    obj.hide_render = True
def prism(poly, y0, y1, m):
    n = len(poly); vv = [(X(a), y0, Z(b)) for a, b in poly]+[(X(a), y1, Z(b)) for a, b in poly]
    ff = [tuple(range(n)), tuple(range(2*n-1, n-1, -1))]+[(i, i+n, (i+1)%n+n, (i+1)%n) for i in range(n)]
    o = mesh('potong', vv, ff, m, False)
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode='OBJECT'); o.select_set(False)
    return o
WH = [(201, 326), (672, 326)]
for cx, cy in WH:
    arch = [(cx+82*math.cos(t), cy+8-72*math.sin(t)) for t in np.linspace(-.35, math.pi+.35, 60)]
    for s in (-1, 1): cut(prism(arch, s*.42, s*1.0, dark))
# kokpit
n = 48; tub = [(cos_x, y) for cos_x, y in ((447+104*math.copysign(abs(math.cos(a))**.55, math.cos(a)), .59*math.copysign(abs(math.sin(a))**.6, math.sin(a))) for a in np.linspace(0, 2*math.pi, n, endpoint=False))]
vv = [(X(a), y, Z(300)) for a, y in tub]+[(X(a), y, Z(150)) for a, y in tub]
ff = [tuple(range(n))[::-1], tuple(range(n, 2*n))]+[(i, (i+1)%n, (i+1)%n+n, i+n) for i in range(n)]
cut(mesh('tub', vv, ff, red, False))

def tube(name, pts, r, m, cyclic=False):
    c = bpy.data.curves.new(name, 'CURVE'); c.dimensions = '3D'; c.bevel_depth = r; c.bevel_resolution = 4
    s = c.splines.new('POLY'); s.points.add(len(pts)-1); s.use_cyclic_u = cyclic
    for q, p in zip(s.points, pts): q.co = (*p, 1)
    c.materials.append(m); o = bpy.data.objects.new(name, c); bpy.context.collection.objects.link(o); return o
def on_body(pts, lift=.0):
    return [(X(a), -(surf_y(a, Z(b))+lift), Z(b)) for a, b in pts]
def dense(pts, k=24):
    r = []
    for (a, b), (c, d) in zip(pts, pts[1:]): r += [(a+(c-a)*t, b+(d-b)*t) for t in np.linspace(0, 1, k, endpoint=False)]
    return r+[pts[-1]]
# pintu
dx = [(b, float(smooth([(212,-342),(222,-331),(240,-319),(265,-312),(295,-309),(318,-308)], b))) for b in np.linspace(212,318,40)]
door = [(-a, b) for b, a in dx]+dense([(308,318),(309,322),(312,324),(505,322),(509,321),(510,317),(510,214)])
tube('pintu', on_body(door), .0032, gap)
tube('gagang', on_body(dense([(466,256),(500,256)]), .014), .0075, chrome)

# roda
for cx, cy in WH:
    for s in (-1, 1):
        def ring(prof, m, name):
            n = 96; vv = [(X(cx)+r*math.cos(a), s*y, Z(cy)+r*math.sin(a)) for r, y in prof for a in np.linspace(0, 2*math.pi, n, endpoint=False)]
            ff = [(i*n+k, i*n+(k+1)%n, (i+1)*n+(k+1)%n, (i+1)*n+k) for i in range(len(prof)-1) for k in range(n)]
            mesh(name, vv, ff, m)
        ring([(.215,.50),(.236,.64),(.262,.672),(.282,.668),(.291,.645),(.292,.53),(.27,.50)], rubber, 'ban')
        ring([(.236,.636),(.229,.652),(.212,.650),(.205,.636),(.196,.634),(.150,.640),(.142,.646),(.10,.651),(.04,.655),(.0005,.656)], alu if s < 0 else dark, 'dop')
        for a in np.linspace(0, 2*math.pi, 16, endpoint=False):
            if s < 0:
                bpy.ops.mesh.primitive_uv_sphere_add(radius=.0045, location=(X(cx)+.175*math.cos(a), s*.633, Z(cy)+.175*math.sin(a)), segments=12, ring_count=6); bpy.context.object.data.materials.append(dark)

# bumper: bilah yang mengikuti ujung bodi
def bumper(x_tip, x_in, z0, sgn):
    pts = []
    for t in np.linspace(-1, 1, 80):
        a = t*math.pi/2; pts.append((X(x_tip)+(X(x_in)-X(x_tip))*(1-abs(math.cos(a))**.55), .80*math.copysign(abs(math.sin(a))**.62, a), Z(z0)))
    for dz, r, m in ((0, .036, silver), (.030, .008, chrome)):
        o = tube('bumper', [(x-(sgn*.012 if dz else 0), y*1.012, z+dz) for x, y, z in pts], r, m); o.scale = (1, 1, 1)
bumper(47, 113, 325, 1); bumper(853, 752, 321, -1)

# lampu
for s in (-1, 1):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.078, location=(X(83), s*.50, Z(266)), segments=48, ring_count=24)
    o = bpy.context.object; o.scale = (.42, 1, 1.1); o.rotation_euler = (0, math.radians(14), s*math.radians(26)); o.data.materials.append(lens); bpy.ops.object.shade_smooth()
    for z, r, m in ((287, .021, amber), (297, .024, amber)):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=(X(829), s*.44, Z(z)), segments=24, ring_count=12); bpy.context.object.data.materials.append(m)

# kaca depan V, rangka krom
base = [(352,-.60,201),(338,0,197)]; tip = [(402,-.55,150),(384,0,148)]
P = lambda t: (X(t[0]), t[1], Z(t[2]))
for s in (1, -1):
    q = [P(base[0]), P(base[1]), P(tip[1]), P(tip[0])]; q = [(x, y*s, z) for x, y, z in q]
    mesh('kaca', q, [(0,1,2,3)], glass, False); tube('rangka', q, .0055, chrome, True)
# setir
cxs, czs, tilt = X(398), Z(196), math.radians(68)
tube('setir', [(cxs-.19*math.sin(a)*math.cos(tilt), -.30+.19*math.cos(a), czs+.19*math.sin(a)*math.sin(tilt)) for a in np.linspace(0, 2*math.pi, 64, endpoint=False)], .011, cream, True)
# jok dan sandaran
for loc, sc in (((X(533), 0, Z(209)), (.055, .52, .07)), ((X(480), 0, Z(262)), (.24, .55, .07))):
    bpy.ops.mesh.primitive_cube_add(size=2, location=loc); o = bpy.context.object; o.scale = sc; o.data.materials.append(red)
    b = o.modifiers.new('b', 'BEVEL'); b.width = .05; b.segments = 5; bpy.ops.object.shade_smooth()

res = (2400, 900) if samples > 40 else (1200, 450)
setup(4.3, (X(452), 0), samples, res)
render(out)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.path.dirname(os.path.abspath(__file__)), '356-no1.blend'))
