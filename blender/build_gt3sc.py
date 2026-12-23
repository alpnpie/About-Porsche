"""911 GT3 S/C with the roof open, modelled by eye from official proportions. args: output samples"""
import bpy, sys, os, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from carkit import *
out, samples = sys.argv[-2], int(sys.argv[-1])
bpy.ops.wm.read_factory_settings(use_empty=True)
F = Frame(525, 1886, 733, 2.457, 18, 2420, 4.570)
M = Mats((.30, .001, .002), .35, .32, rim=(.50, .39, .22), rim_rough=.32)
cloth = studio.mat('cloth', (.010, .010, .011), 0, .75)
shield = studio.mat('windscreen', (.03, .035, .04), 0, .05, 1, alpha=.62)

top = [(18,462),(28,450),(50,435),(100,405),(160,370),(220,338),(280,310),(350,284),(420,266),(500,253),(580,243),(650,236),(700,234),(750,242),(800,248),(900,250),(1100,247),(1300,241),(1440,234),(1500,222),(1600,199),(1690,180),(1740,155),(1800,144),(1850,141),(1920,145),(1970,150),(2004,146),(2050,153),(2095,165),(2150,190),(2220,222),(2300,258),(2335,272),(2350,282)]
back = [(2350,282),(2350,282),(2356,298),(2384,324),(2406,342),(2418,362),(2418,405),(2408,480),(2404,502),(2404,502),(2415,508),(2412,542),(2382,600),(2360,618),(2300,632),(2240,640),(2115,646)]
nose = [(326,668),(210,667),(130,656),(60,645),(18,626),(18,626),(24,612),(62,601),(62,601),(50,560),(38,526),(20,500),(18,462)]
z1, z2 = float(F.z(541)), float(F.z(531)); xf, xr = float(F.x(525)), float(F.x(1886))
sill = float(F.z(661)); R1, R2 = .384, .394; X = lambda p: float(F.x(p))
topz = lambda p: float(pchip(top, p))
outline = F.pts([(p, topz(p)) for p in np.linspace(18, 2350, 280)]) + F.pts(spline(back))[2:] + arch(xr, z2, R2, sill, legs=True) + arch(xf, z1, R1, sill, legs=True) + F.pts(spline(nose))[1:-1]
outline = [p for i, p in enumerate(outline) if math.dist(p, outline[i-1]) > .002]
TX = np.linspace(18, 2350, 700); TXm = F.x(TX); TZ = F.z(pchip(top, TX))
x0, x1 = X(18), X(2420)
CR = [(1450,262),(1600,240),(1750,232),(1900,232),(2050,242),(2200,262),(2300,284),(2420,330)]
CX = F.x(np.linspace(1450, 2420, 150)); CZ = F.z(pchip(CR, np.linspace(1450, 2420, 150)))
def y(x, z):
    x, z = np.asarray(x, float), np.asarray(z, float)
    a = np.clip((x0 + .95 - x)/.95, 0, 1); b = np.clip((x - (x1 - .85))/.85, 0, 1)
    w = .905 - .40*a**2.6 - .30*b**2.6
    w = w - .08*np.clip((.50 - z)/.38, 0, 1)**2 - .05*np.clip((z - .58)/.3, 0, 1)**1.8
    for c, h, s in ((xf, .030, .42), (xr, .062, .58)): w = w + h*np.exp(-((x-c)/s)**2)*np.exp(-((z-.64)/.26)**2)
    # door crease: the flank tucks in just below it
    cr = np.interp(x, [X(690), X(817), X(1280), X(1600)], F.z(np.array([404, 388, 362, 350])))
    m = smoothstep(xf+.36, xf+.60, x)*(1 - smoothstep(xr-.75, xr-.45, x))
    w = w - .020*m*(1 - smoothstep(cr-.035, cr+.004, z))
    q = smoothstep(X(1450), X(1720), x); belt = np.interp(x, CX, CZ)
    w = w - q*.95*np.clip(z - belt, 0, 1)**.78
    k = [x0, xf-.35, xf, xf+.5, X(1300), X(1600), xr, x1]
    R = np.interp(x, k, [.07, .14, .15, .06, .05, .05, .06, .06]); d = np.interp(x, k, [.20, .34, .36, .13, .09, .09, .12, .10])
    t = np.clip((z - (np.interp(x, TXm, TZ) - R))/R, 0, 1)
    return np.maximum(w - d*(1 - np.sqrt(np.clip(1 - t**2, 0, 1)))**.9, .05)
C = Car(y)
hole = F.pts([(p, topz(p)+1.5) for p in np.linspace(1560, 1985, 50)] + spline([(1980,160),(1955,171),(1900,184),(1800,203),(1720,215),(1640,218),(1560,222)], 8))
C.patch('body', outline, M.paint, 0, .013, holes=(hole,))
core(M, x0+.35, x1-.45, .165, .62, .5); core(M, xf+.52, xr-.55, .15, .78, .72)
TOP = F.pts([(p, topz(p)) for p in np.linspace(18, 2350, 280)])
C.cap(TOP, lambda x: M.dark if X(765) < x < X(1500) else cloth if X(1500) < x < X(2002) else M.black if X(2092) < x < X(2225) else M.deck)
C.cap(F.pts(spline(back))[2:], lambda x: M.plastic); C.cap(F.pts(spline(nose)), lambda x: M.plastic)

P = lambda l, c=True, k=10: F.pts(spline(l, k, c))
# folded roof cover and belt trim
C.patch('cover', F.pts([(p, topz(p)+.6) for p in np.linspace(1492, 2003, 70)] + spline([(1998,160),(1960,176),(1900,190),(1800,209),(1720,221),(1640,224),(1492,236)], 10)), cloth, .014, .010)
C.line('belt', F.pts([(p, topz(p)+3) for p in np.linspace(800, 1500, 60)]), .010, M.black, .001)
# windscreen, lofted between cowl and header
s_ = np.linspace(-1, 1, 41); q_ = np.abs(s_)**2.4
lo = np.stack([X(765)+(X(935)-X(765))*q_, .72*s_, np.full(41, float(F.z(246)))], 1)
hi = np.stack([X(1122)+(X(1180)-X(1122))*q_, .56*s_, float(F.z(52))-(float(F.z(52))-float(F.z(92)))*q_], 1)
G = [lo+(hi-lo)*t + np.array([-.035*math.sin(math.pi*t), 0, .012*math.sin(math.pi*t)]) for t in np.linspace(0, 1, 16)]
mesh('shield', np.concatenate(G).tolist(), [(i*41+j, i*41+j+1, (i+1)*41+j+1, (i+1)*41+j) for i in range(15) for j in range(40)], shield)
for j in (0, 40): tube('pillar', [g[j] for g in G], .024, M.black)
tube('header', hi, .022, M.black)
# seats
for s in (-1, 1):
    for loc, sc in (((X(1468), s*.36, float(F.z(172))), (.044, .115, .092)), ((X(1475), s*.36, float(F.z(240))), (.055, .20, .10))):
        bpy.ops.mesh.primitive_cube_add(size=2, location=loc); o = bpy.context.object; o.scale = sc; o.rotation_euler = (0, math.radians(6), 0); o.data.materials.append(M.plastic)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        b = o.modifiers.new('b', 'BEVEL'); b.width = .032; b.segments = 6; bpy.ops.object.shade_smooth()

g = lambda l, r=.0026: C.line('gap', F.pts(spline(l, 12)), r, M.gap, 0)
g([(872,256),(832,310),(817,390),(822,500),(835,598),(835,598),(1000,594),(1300,583),(1380,568),(1440,535),(1500,440),(1530,330),(1520,280),(1496,240)])
g([(644,307),(652,288),(702,275),(750,288),(760,307),(750,326),(702,339),(652,326),(644,307)], .0018)
g([(1700,223),(1740,237),(1900,240),(2050,248),(2190,260)], .002); g([(2196,222),(2200,245),(2238,296)], .002); g([(1950,330),(2000,317),(2120,306)], .002)
C.patch('scoop', P([(1352,350),(1380,366),(1450,362),(1482,340),(1420,338)]), M.gap, .002, .008)
C.line('handle', F.pts(spline([(1350,352),(1385,342),(1440,335),(1482,335)])), .012, M.paint, .013)
C.patch('blade', P([(672,404),(672,404),(706,402),(750,460),(768,530),(770,585),(770,585),(748,585),(748,585),(740,520),(715,455)]), M.plastic, .006, .008)
C.patch('sidevent', P([(1462,608),(1462,608),(1500,545),(1560,440),(1600,390),(1640,374),(1707,370),(1707,370),(1700,388),(1665,440),(1645,510),(1640,606),(1640,606)]), M.plastic, .005, .010)
C.patch('sill', F.pts([(736,640),(1672,630),(1672,661),(736,663)]), M.plastic, .014, .01)
C.line('skirt', F.pts([(752,603),(1000,599),(1300,592),(1455,588)]), .003, M.gap, 0)
# nose
lamp = P([(185,408),(185,408),(212,370),(262,324),(312,297),(357,282),(357,282),(350,304),(300,350),(240,392)])
C.patch('lamp', lamp, M.lens, .005, .008); C.line('lampedge', lamp, .003, M.black, .005, True)
C.patch('lampin', P([(232,378),(262,342),(312,310),(338,300),(328,318),(290,348),(250,378)]), M.black, .008, .008)
for a, b in ((268,350),(300,325)): C.line('led', F.pts([(a-10,b+5),(a+10,b-6)]), .0075, M.led, .010)
C.patch('marker', P([(262,419),(262,419),(278,404),(384,397),(384,397),(370,414),(340,419)]), M.black, .005, .007)
C.line('markerled', F.pts([(285,411),(350,409)]), .004, M.led, .008)
C.patch('intake', P([(38,492),(38,492),(110,492),(118,530),(132,633),(132,633),(66,604),(50,560)]), M.dark, .005, .010)
C.patch('flap', P([(262,636),(262,636),(262,530),(275,492),(326,484),(326,484),(330,640),(330,640)]), M.plastic, .005, .010)
C.patch('lip', P([(18,626),(18,626),(24,612),(66,604),(132,634),(330,634),(330,634),(330,667),(330,667),(210,666),(130,655),(60,644)]), M.plastic, .008, .010)
# tail
C.patch('tail', P([(2115,308),(2115,308),(2200,301),(2356,299),(2356,299),(2386,325),(2386,325),(2300,335),(2195,340),(2160,332)]), M.black, .005, .008)
C.line('tailbar', F.pts(spline([(2195,303),(2280,299),(2356,293)])), .0065, M.redlit, .010)
C.line('ducktail', F.pts(spline([(2312,262),(2330,264),(2349,274)])), .009, M.black, .002)
C.patch('reflector', P([(2276,438),(2276,438),(2292,420),(2398,404),(2398,404),(2394,424),(2350,432)]), M.red, .005, .008)
C.patch('diffuser', P([(2100,592),(2100,592),(2240,582),(2342,566),(2385,508),(2385,508),(2415,508),(2412,542),(2382,600),(2360,618),(2300,632),(2240,640),(2100,648),(2100,648)]), M.plastic, .006, .012)
for c, z, r in ((xf, z1, R1), (xr, z2, R2)): C.line('archlip', arch(c, z, r+.004, z), .004, M.paint, .001)
# mirror
mx, mz = F.pts([(1028,226)])[0]
bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=(mx, -.96, mz), segments=48, ring_count=24)
o = bpy.context.object; o.scale = (.125, .085, .062); o.rotation_euler = (0, math.radians(7), 0); o.data.materials.append(M.paint); bpy.ops.object.shade_smooth()
tube('mirrorfoot', [(mx-.07, -.84, mz-.105), (mx-.06, -.90, mz-.08), (mx-.01, -.95, mz-.045)], .026, M.black)

wheel(M, xf, z1, z1, .270, .900, 'v', 1); wheel(M, xr, z2, z2, .284, .925, 'v', -1)
studio.setup(5.4, samples=samples, res=(2400, 900) if samples > 40 else (1200, 450))
studio.render(out)
if samples > 40: bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.path.dirname(os.path.abspath(__file__)), '911-gt3-sc.blend'))
