"""Car modelling kit for side-view renders.

Each car is a height field: half width y(x, z) over the side silhouette, meshed
with a constrained triangulation so outlines stay exact. Windows, lamps and
vents are patches cut to a polygon and laid on the same surface.
All reference coordinates are pixels; Frame converts them to metres.
"""
import bpy, math
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
import studio


def pchip(pts, x):
    a = np.array(pts, float); xs, ys = a[:, 0], a[:, 1]
    h = np.diff(xs); d = np.diff(ys) / h; m = np.zeros(len(xs))
    for i in range(1, len(xs) - 1):
        if d[i-1] * d[i] > 0:
            w1, w2 = 2*h[i] + h[i-1], h[i] + 2*h[i-1]; m[i] = (w1+w2) / (w1/d[i-1] + w2/d[i])
    m[0], m[-1] = d[0], d[-1]
    x = np.clip(x, xs[0], xs[-1])
    i = np.clip(np.searchsorted(xs, x) - 1, 0, len(h) - 1); t = (x - xs[i]) / h[i]
    return (2*t**3-3*t**2+1)*ys[i] + (t**3-2*t**2+t)*h[i]*m[i] + (-2*t**3+3*t**2)*ys[i+1] + (t**3-t**2)*h[i]*m[i+1]


def spline(pts, k=10, closed=False):
    """Centripetal Catmull-Rom through the points. A repeated point makes a corner."""
    runs, cur = [], [pts[0]]
    for p in pts[1:]:
        if p == cur[-1]: runs.append(cur); cur = [p]
        else: cur.append(p)
    runs.append(cur)
    if closed and len(runs) == 1: runs[0] = runs[0] + [runs[0][0]]
    elif closed: runs[-1] = runs[-1] + [runs[0][0]]
    out = []
    for r in runs:
        r = [np.array(p, float) for p in r]
        if len(r) < 2: continue
        loop = closed and len(runs) == 1
        q = [r[-2] if loop else 2*r[0]-r[1]] + r + [r[1] if loop else 2*r[-1]-r[-2]]
        for a, b, c, d in zip(q, q[1:], q[2:], q[3:]):
            t1 = max(np.linalg.norm(b-a)**.5, 1e-6); t2 = t1 + max(np.linalg.norm(c-b)**.5, 1e-6); t3 = t2 + max(np.linalg.norm(d-c)**.5, 1e-6)
            for t in np.linspace(t1, t2, k, endpoint=False):
                A1 = a*(t1-t)/t1 + b*t/t1; A2 = b*(t2-t)/(t2-t1) + c*(t-t1)/(t2-t1); A3 = c*(t3-t)/(t3-t2) + d*(t-t2)/(t3-t2)
                B1 = A1*(t2-t)/t2 + A2*t/t2; B2 = A2*(t3-t)/(t3-t1) + A3*(t-t1)/(t3-t1)
                out.append(tuple(B1*(t2-t)/(t2-t1) + B2*(t-t1)/(t2-t1)))
    if not closed: out.append(tuple(map(float, pts[-1])))
    return out


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t*t*(3 - 2*t)


class Frame:
    """Pixels to metres. Photos have perspective, so the overhangs are stretched to the real length."""
    def __init__(s, front, rear, ground, wheelbase, nose, tail, length):
        s.f, s.r, s.g = front, rear, ground; s.k = wheelbase / (rear - front); s.wb = wheelbase
        s.a, s.b = (front - nose) * s.k, (tail - rear) * s.k
        s.e = (length - wheelbase) / (s.a + s.b) - 1; s.mid = 0
        s.mid = (s.x(nose) + s.x(tail)) / 2
    def x(s, p):
        p = np.asarray(p, float); u = (p - s.f) * s.k
        r = np.where(u < 0, u * (1 + s.e * np.clip(-u/s.a, 0, 1.2)), u); v = u - s.wb
        return np.where(v > 0, s.wb + v * (1 + s.e * np.clip(v/s.b, 0, 1.2)), r) - s.mid
    def z(s, p): return (s.g - np.asarray(p, float)) * s.k
    def pts(s, l): return [(float(s.x(a)), float(s.z(b))) for a, b in l]


class Car:
    def __init__(s, y): s.y = y       # y(x, z) -> half width, numpy arrays in metres

    def patch(s, name, outline, m, lift=0.0, step=.014, holes=(), both=True, y=None):
        """Fill a polygon with a triangulated sheet lying on the body surface."""
        y = y or s.y; loops = [outline, *holes]
        P, faces = [], []
        for l in loops:
            faces.append(list(range(len(P), len(P) + len(l)))); P += [tuple(p) for p in l]
        a = np.array(outline); lo, hi = a.min(0), a.max(0)
        gx = np.arange(lo[0] + step/2, hi[0], step); gz = np.arange(lo[1] + step/2, hi[1], step)
        G = np.array([(x + (step/2 if j % 2 else 0), z) for j, z in enumerate(gz) for x in gx])
        if len(G):
            ok = inside(G, outline)
            for h in holes: ok &= ~inside(G, h)
            ok &= clear(G, loops, step * .45)
            P += [tuple(p) for p in G[ok]]
        edges = [(f[i], f[(i+1) % len(f)]) for f in faces for i in range(len(f))]
        v, _, f, *_ = delaunay_2d_cdt([Vector(p) for p in P], edges, [], 0, 1e-6)
        V = np.array([(p.x, p.y) for p in v]); T = np.array([t for t in f if len(t) == 3])
        c = V[T].mean(1); ok = inside(c, outline)
        for h in holes: ok &= ~inside(c, h)
        T = T[ok]; Y = y(V[:, 0], V[:, 1]) + lift
        for side in (-1, 1) if both else (-1,):
            vv = np.stack([V[:, 0], side * Y, V[:, 1]], 1)
            mesh(name, vv.tolist(), (T if side < 0 else T[:, ::-1]).tolist(), m)

    def cap(s, pts, mats, n=20):
        """Close the shell between both sides along an open outline. mats: function x -> material."""
        a = np.array(pts); Y = s.y(a[:, 0], a[:, 1]); t = np.linspace(-1, 1, n)
        for i0, i1, m in runs([mats(x) for x in (a[:-1, 0] + a[1:, 0])/2]):
            b, w = a[i0:i1+1], Y[i0:i1+1]
            v = [(x, k*q, z + .012*(1 - k*k)) for (x, z), q in zip(b, w) for k in t]
            f = [(i*n+j, (i+1)*n+j, (i+1)*n+j+1, i*n+j+1) for i in range(len(b)-1) for j in range(n-1)]
            mesh('cap', v, f, m)

    def line(s, name, pts, r, m, lift=0.0, cyclic=False):
        a = np.array(pts); Y = s.y(a[:, 0], a[:, 1]) + lift
        return tube(name, [(x, -y, z) for (x, z), y in zip(pts, Y)], r, m, cyclic)


def runs(l):
    out, i = [], 0
    for j in range(1, len(l) + 1):
        if j == len(l) or l[j] is not l[i]: out.append((i, j, l[i])); i = j
    return out

def inside(p, poly):
    a = np.array(poly); b = np.roll(a, -1, 0); x, z = p[:, 0:1], p[:, 1:2]
    c = (a[:, 1] > z) != (b[:, 1] > z)
    with np.errstate(divide='ignore', invalid='ignore'):
        xi = (b[:, 0]-a[:, 0]) * (z-a[:, 1]) / (b[:, 1]-a[:, 1]) + a[:, 0]
    return ((c & (x < xi)).sum(1) % 2) == 1

def clear(p, loops, d):
    ok = np.ones(len(p), bool)
    for l in loops:
        a = np.array(l); b = np.roll(a, -1, 0); e = b - a; n = (e**2).sum(1) + 1e-12
        for i in range(0, len(p), 4000):
            q = p[i:i+4000, None] - a; t = np.clip((q*e).sum(2)/n, 0, 1)
            ok[i:i+4000] &= (((q - t[..., None]*e)**2).sum(2).min(1) > d*d)
    return ok

def mesh(name, v, f, m, smooth=True):
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f); me.update()
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); me.materials.append(m)
    if smooth: me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    return o

def tube(name, pts, r, m, cyclic=False):
    c = bpy.data.curves.new(name, 'CURVE'); c.dimensions = '3D'; c.bevel_depth = r; c.bevel_resolution = 4
    s = c.splines.new('POLY'); s.points.add(len(pts) - 1); s.use_cyclic_u = cyclic
    for q, p in zip(s.points, pts): q.co = (*map(float, p), 1)
    c.materials.append(m); o = bpy.data.objects.new(name, c); bpy.context.collection.objects.link(o); return o

def lathe(name, prof, m, cx, cz, side, n=128):
    """prof: (radius, |y|) pairs around the wheel axis."""
    A = np.linspace(0, 2*math.pi, n, endpoint=False)
    v = [(cx + r*math.cos(a), side*y, cz + r*math.sin(a)) for r, y in prof for a in A]
    f = [(i*n+k, i*n+(k+1) % n, (i+1)*n+(k+1) % n, (i+1)*n+k) for i in range(len(prof)-1) for k in range(n)]
    return mesh(name, v, f if side < 0 else [q[::-1] for q in f], m)

def bar(name, a, b, wa, wb, ya, yb, depth, m, cx, cz, side):
    """Tapered spoke from polar point a to b, given as (radius, angle)."""
    p = [np.array((r*math.cos(t), r*math.sin(t))) for r, t in (a, b)]; d = p[1]-p[0]; d /= np.linalg.norm(d); n = np.array((-d[1], d[0]))
    v = []
    for q, w, y in ((p[0], wa, ya), (p[1], wb, yb)):
        for s1, dy in ((-1, 0), (1, 0), (1, -depth), (-1, -depth)):
            e = q + n*s1*w/2; v.append((cx+e[0], side*(y+dy), cz+e[1]))
    o = mesh(name, v, [(0,1,2,3), (7,6,5,4), (0,4,5,1), (1,5,6,2), (2,6,7,3), (3,7,4,0)], m, False)
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode='OBJECT'); o.select_set(False)
    b = o.modifiers.new('b', 'BEVEL'); b.width = min(wa, wb)*.22; b.segments = 3; o.data.polygons.foreach_set('use_smooth', [True]*6)
    w = o.modifiers.new('n', 'WEIGHTED_NORMAL'); w.keep_sharp = True
    return o


class Mats:
    def __init__(s, paint, metal=.6, rough=.28, rim=(.62, .63, .65), rim_rough=.28, caliper=(.03, .03, .032)):
        k = studio.mat
        s.paint = k('paint', paint, metal, rough, 1); s.black = k('black', (.012, .012, .014), 0, .3)
        s.deck = k('deck', paint, metal*.6, .5)      # upper surfaces seen at a grazing angle
        next(n for n in s.deck.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Specular IOR Level'].default_value = .12
        s.glass = k('glass', (.012, .014, .017), 0, .06, 1); s.screen = k('screen', (.004, .005, .006), 0, .16); s.dark = k('dark', (.004, .004, .005), 0, .9)
        s.plastic = k('plastic', (.02, .02, .022), 0, .5); s.gap = k('gap', (.006, .006, .007), 0, .7)
        s.chrome = k('chrome', (.8, .8, .81), 1, .14); s.rim = k('rim', rim, 1, rim_rough)
        s.rubber = k('rubber', (.009, .009, .01), 0, .55); s.disc = k('disc', (.16, .16, .17), 1, .4)
        s.caliper = k('caliper', caliper, 0, .3, 1); s.red = k('lamp', (.45, .006, .008), 0, .15, 1)
        s.redlit = k('lamplit', (.55, .004, .004), 0, .25, 1, emit=.35)
        s.lens = k('lens', (.20, .22, .24), .5, .12, 1); s.led = k('led', (.95, .97, 1), 0, .3, 0, emit=1.6)


def wheel(M, cx, cz, R, rim, y, spokes='ten', caliper_side=1, rims=None):
    """R tyre radius, rim rim radius, y outer half track. Both sides, detail on the camera side."""
    rm = rims or M.rim
    for s in (-1, 1):
        lathe('tyre', [(rim-.012, y-.24), (rim, y-.03), (rim+.008, y-.008), (rim+.35*(R-rim), y+.002), (rim+.7*(R-rim), y-.004), (R-.012, y-.022), (R-.003, y-.036), (R, y-.06), (R, y-.23), (R-.03, y-.26)], M.rubber, cx, cz, s)
        lathe('lip', [(rim-.03, y-.2), (rim-.022, y-.05), (rim-.016, y-.018), (rim-.004, y-.011), (rim+.002, y-.014), (rim+.003, y-.03)], rm, cx, cz, s)
        lathe('barrel', [(rim-.028, y-.05), (rim-.034, y-.24), (.0005, y-.245)], M.dark, cx, cz, s)
        if s > 0: continue
        lathe('disc', [(rim*.40, y-.13), (rim*.42, y-.118), (rim*.80, y-.118), (rim*.80, y-.14)], M.disc, cx, cz, s)
        lathe('bell', [(rim*.41, y-.115), (rim*.36, y-.10), (.0005, y-.10)], M.black, cx, cz, s)
        A = np.linspace(-.62, .62, 24) + (0 if caliper_side > 0 else math.pi)
        v = [(cx+r*math.cos(a), -(y-d), cz+r*math.sin(a)) for a in A for r, d in ((rim*.58, .1), (rim*.60, .078), (rim*.86, .078), (rim*.88, .1))]
        c = mesh('caliper', v, [(i*4+j, i*4+j+1, i*4+j+5, i*4+j+4) for i in range(23) for j in range(3)], M.caliper)
        lathe('hub', [(rim*.30, y-.075), (rim*.27, y-.045), (rim*.20, y-.036), (rim*.13, y-.034), (rim*.125, y-.028), (.0005, y-.026)], rm, cx, cz, s)
        lathe('cap', [(rim*.115, y-.026), (rim*.105, y-.022), (.0005, y-.021)], M.black, cx, cz, s)
        n0, n1, yo, yi = rim*.16, rim-.016, y-.02, y-.045
        for i in range(5):
            t = math.pi/2 + i*2*math.pi/5
            if spokes == 'ten':        # ten slim blades with a groove
                for j in (0, 1):
                    a = t + j*math.pi/5
                    bar('spoke', (n0, a), (n1, a), .036, .022, yi, yo, .04, rm, cx, cz, s)
                    bar('groove', (n0*2.0, a), (n1*.97, a), .007, .005, yi+.0075, yo+.002, .003, M.dark, cx, cz, s)
            elif spokes == 'y':        # five pairs that fork towards the rim
                for d in (-1, 1):
                    bar('spoke', (n0, t+d*.30), (n1, t+d*.17), .026, .019, yi, yo, .045, rm, cx, cz, s)
            elif spokes == 'v':        # five wide V arms with evenly spaced tips
                bar('stub', (n0*.8, t), (rim*.42, t), .075, .046, yi, yi+.006, .045, rm, cx, cz, s)
                for d in (-1, 1): bar('spoke', (rim*.36, t+d*.035), (n1, t+d*math.pi/10), .027, .016, yi+.007, yo, .045, rm, cx, cz, s)
            elif spokes == 'mesh':     # ten forked arms, motorsport style
                for j in (0, 1):
                    a = t + j*math.pi/5; m = rim*.50
                    bar('spoke', (n0, a), (m+.01, a), .034, .024, yi, y-.034, .04, rm, cx, cz, s)
                    for d in (-1, 1): bar('spoke', (m-.004, a+d*.012), (n1, a+d*.155), .019, .013, y-.034, yo, .036, rm, cx, cz, s)
            a = t + math.pi/5
            if spokes not in ('mesh', 'v'):
                r = rim*.20; q = lathe('bolt', [(rim*.034, y-.033), (.0005, y-.033)], M.dark, cx+r*math.cos(a), cz+r*math.sin(a), s, 24)


def core(M, x0, x1, z0, z1, y):
    """Dark block inside the shell so wheel arches do not show daylight."""
    v = [(x, s*y, z) for x in (x0, x1) for s in (-1, 1) for z in (z0, z1)]
    mesh('core', v, [(0,1,3,2), (4,6,7,5), (0,4,5,1), (2,3,7,6), (0,2,6,4), (1,5,7,3)], M.dark, False)

def arch(cx, cz, r, z_end, k=48, legs=False):
    """Arch opening, from the rear foot over the top to the front foot (metres). legs: straight below the axle."""
    if legs:
        return [(cx+r, z_end)] + [(cx + r*math.cos(t), cz + r*math.sin(t)) for t in np.linspace(0, math.pi, k)] + [(cx-r, z_end)]
    a = math.asin(max(-1, min(1, (z_end - cz) / r)))
    return [(cx + r*math.cos(t), cz + r*math.sin(t)) for t in np.linspace(a, math.pi - a, k)]
