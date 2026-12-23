"""Panamera (G3), modelled by eye from official proportions. args: output samples"""
import bpy, sys, os, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from carkit import *
out, samples = sys.argv[-2], int(sys.argv[-1])
bpy.ops.wm.read_factory_settings(use_empty=True)
F = Frame(477, 1885, 677, 2.950, 85, 2350, 5.052)
M = Mats((.035, .05, .062), .6, .3, rim=(.30, .32, .35), rim_rough=.3)

top = [(85,384),(92,368),(108,356),(130,346),(160,325),(200,298),(250,269),(300,250),(350,238),(420,226),(500,217),(600,208),(700,203),(752,205),(800,177),(860,142),(920,109),(980,79),(1040,54),(1100,36),(1160,23),(1220,15),(1300,9),(1380,7),(1460,9),(1540,15),(1620,25),(1700,37),(1760,49),(1830,66),(1900,90),(1980,117),(2060,143),(2140,168),(2200,186),(2240,198),(2268,206),(2276,212)]
back = [(2276,212),(2276,212),(2272,240),(2290,254),(2312,272),(2324,296),(2327,330),(2323,370),(2322,392),(2322,392),(2348,402),(2350,425),(2348,455),(2336,485),(2300,515),(2250,540),(2180,562),(2120,576),(2060,586)]
nose = [(290,588),(240,580),(170,563),(110,551),(86,545),(86,545),(100,522),(98,490),(92,440),(86,405),(85,384)]
zf = float(F.z(505)); xf, xr = float(F.x(477)), float(F.x(1885)); RA = .428
sill = float(F.z(588))
af = arch(xf, zf, RA*.985, sill); ar = arch(xr, zf, RA, sill)
outline = F.pts([(p, float(pchip(top, p))) for p in np.linspace(85, 2276, 260)]) + F.pts(spline(back))[2:] + ar + af + F.pts(spline(nose))[1:-1]
outline = [p for i, p in enumerate(outline) if math.dist(p, outline[i-1]) > .002]

TX = np.linspace(85, 2276, 600); TXm = F.x(TX); TZ = F.z(pchip(top, TX))
x0, x1 = float(F.x(85)), float(F.x(2350))
def ztop(x): return np.interp(x, TXm, TZ)
def y(x, z):
    x, z = np.asarray(x, float), np.asarray(z, float)
    # plan view: rounded corners at both ends
    a = np.clip((x0 + .95 - x)/.95, 0, 1); b = np.clip((x - (x1 - .85))/.85, 0, 1)
    w = .962 - .40*a**2.6 - .30*b**2.8
    # flanks: widest at hub height, tucked under towards the sill
    w = w - .10*np.clip((.52 - z)/.40, 0, 1)**2.2 - .055*np.clip((z - .60)/.35, 0, 1)**1.8
    # fenders swell over the wheels, doors pull in between them
    for c, h, s in ((xf, .035, .46), (xr, .058, .55)): w = w + h*np.exp(-((x-c)/s)**2)*np.exp(-((z-.70)/.26)**2)
    w = w - .022*np.exp(-((x - (xf+xr)/2)/.80)**4)*np.exp(-((z-.40)/.11)**2)
    # cabin leans in above the belt line
    belt = .965 + .03*np.clip(x, -1, 1.2); w = w - .50*np.clip(z - belt, 0, 1)**1.15
    # roll over into bonnet, roof and rear lid
    R = np.interp(x, [x0, xf, xf+.8, xf+1.5, xr, x1], [.10, .16, .13, .10, .13, .10])
    t = np.clip((z - (ztop(x) - R))/R, 0, 1); d = np.interp(x, [x0, xf, xf+.8, xf+1.5, xr, x1], [.25, .42, .34, .24, .30, .22])
    return np.maximum(w - d*(1 - np.sqrt(np.clip(1 - t**2, 0, 1)))**.9, .05)
C = Car(y)
C.patch('body', outline, M.paint, 0, .013)
core(M, x0+.35, x1-.4, .22, .80, .55); core(M, xf+.62, xr-.62, .17, .9, .80)

TOPLINE = F.pts([(p, float(pchip(top, p))) for p in np.linspace(85, 2276, 260)])
gx = [(float(F.x(a)), float(F.x(b))) for a, b in ((768, 1105), (1868, 2160))]
C.cap(TOPLINE, lambda x: M.screen if any(a < x < b for a, b in gx) else M.deck)
C.cap(F.pts(spline(back))[2:], lambda x: M.paint); C.cap(F.pts(spline(nose)), lambda x: M.plastic)

P = lambda l, c=True, k=10: F.pts(spline(l, k, c))
dlo = P([(845,212),(845,212),(900,166),(960,126),(1030,87),(1100,61),(1180,46),(1260,40),(1360,37),(1450,41),(1550,51),(1640,65),(1720,81),(1790,104),(1840,132),(1857,150),(1840,162),(1790,172),(1700,183),(1580,192),(1450,198),(1300,204),(1100,209),(950,212)])
C.patch('dlo', dlo, M.glass, .004, .012)
C.line('trim', dlo, .0062, M.chrome, .006, True)
for a, b, w in (((1340,204),(1384,38),24), ((1655,186),(1668,70),7)):
    C.patch('pillar', F.pts([(a[0]-w,a[1]),(a[0]+w*.4,a[1]),(b[0]+w*.4,b[1]+2),(b[0]-w,b[1]+2)]), M.black, .006, .01)
# windscreen and rear window edges seen side-on
C.patch('screen', P([(768,203),(768,203),(860,143),(960,89),(1050,52),(1105,36),(1105,36),(1108,44),(1050,64),(960,103),(870,155),(800,205),(800,205)]), M.screen, .003, .01)
C.patch('rearscreen', P([(1868,79),(1868,79),(2000,124),(2100,156),(2160,175),(2160,175),(2140,176),(2040,148),(1930,112),(1872,90)]), M.screen, .003, .01)
C.patch('sunroof', P([(1180,20),(1180,20),(1300,11),(1420,9),(1560,18),(1560,18),(1560,22),(1420,13),(1300,15),(1180,24)]), M.glass, .003, .01)

g = lambda l, r=.0028: C.line('gap', F.pts(spline(l, 12)), r, M.gap, .0)
g([(822,214),(796,250),(783,300),(778,400),(780,480),(792,558),(792,558),(1000,556),(1308,549)])
g([(1337,204),(1318,250),(1305,310),(1300,400),(1299,500),(1308,549),(1308,549),(1500,547),(1672,546)])
g([(1770,176),(1808,200),(1810,230),(1800,280),(1788,324)])
g([(1955,310),(2000,268),(2050,236),(2105,226)]); g([(255,316),(280,328),(330,331),(372,331)])
g([(1850,196),(1848,190),(1875,182),(1912,180),(1948,184),(1970,198),(1950,222),(1912,232),(1872,222),(1850,196)], .0022)
g([(2240,330),(2270,328),(2305,326)])
# handles
for a in (1240, 1665):
    e = 266 if a < 1400 else 252
    C.patch('scoop', P([(a-60,e),(a-20,e+16),(a+30,e+15),(a+58,e-8),(a,e-6)]), M.gap, .003, .008)
    pts = F.pts(spline([(a-64,e+4),(a-30,e-8),(a+20,e-13),(a+58,e-12)], 10)); C.line('handle', pts, .0125, M.paint, .014)
# vent behind the front wheel, sill, bumper details
C.patch('vent', P([(775,290),(775,290),(787,292),(784,360),(780,440),(776,440),(774,360)]), M.dark, .004, .008)
C.patch('sill', F.pts([(675,566),(1690,548),(1690,588),(675,592)]), M.plastic, .006, .012)
C.patch('intake', P([(97,396),(97,396),(166,402),(166,402),(172,470),(196,542),(196,542),(106,532),(106,532),(100,470)]), M.dark, .004, .01)
for q in ([(94,440),(130,444),(174,446)], [(98,488),(140,492),(180,492)]): C.line('blade', F.pts(spline(q)), .008, M.black, .012)
C.line('drl', F.pts(spline([(167,404),(172,450),(182,494)])), .0055, M.led, .009)
C.patch('lip', P([(86,545),(86,545),(150,548),(212,555),(290,572),(290,572),(290,590),(240,581),(170,565),(110,553)]), M.plastic, .006, .01)
lamp = P([(157,345),(157,345),(190,316),(240,284),(290,262),(330,250),(358,248),(354,260),(320,284),(270,310),(215,334)])
C.patch('lamp', lamp, M.lens, .004, .008); C.line('lampedge', lamp, .003, M.black, .004, True)
C.patch('lampin', P([(212,322),(240,298),(290,272),(336,256),(330,266),(290,290),(245,314)]), M.black, .007, .008)
for a, b in ((262,297),(290,281)): C.line('led', F.pts([(a-9,b+5),(a+9,b-5)]), .009, M.led, .009)
C.patch('tail', P([(2098,226),(2098,226),(2180,222),(2274,218),(2274,218),(2278,238),(2270,256),(2270,256),(2200,257),(2135,254)]), M.black, .004, .008)
C.patch('tailin', P([(2140,232),(2140,232),(2270,227),(2270,227),(2268,244),(2268,244),(2170,246)]), M.redlit, .008, .008)
C.patch('reflector', P([(2212,432),(2212,432),(2345,418),(2345,418),(2344,436),(2344,436),(2214,446),(2214,446)]), M.red, .005, .008)
C.patch('diffuser', P([(2085,532),(2085,532),(2200,515),(2215,448),(2215,448),(2348,440),(2348,455),(2336,485),(2300,515),(2250,540),(2180,562),(2120,576),(2075,585)]), M.plastic, .004, .012)
C.line('pipe', F.pts([(2268,528),(2338,474)]), .026, M.chrome, -.02)
for c, r in ((xf, RA*.985), (xr, RA)): C.line('archlip', arch(c, zf, r+.004, sill+.03), .005, M.paint, .002)
# mirror
mx, mz = F.pts([(985,183)])[0]
bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=(mx, -1.0, mz), segments=48, ring_count=24)
o = bpy.context.object; o.scale = (.128, .09, .070); o.rotation_euler = (0, math.radians(4), 0); o.data.materials.append(M.paint); bpy.ops.object.shade_smooth()
tube('mirrorfoot', [(mx-.05, -.90, mz-.11), (mx-.03, -.97, mz-.07), (mx+.02, -1.0, mz-.045)], .024, M.black)

for c, R in ((xf, .358), (xr, .360)): wheel(M, c, R, R, .270, .945, 'ten', 1 if c < 0 else -1)
studio.setup(5.9, samples=samples, res=(2400, 900) if samples > 40 else (1200, 450))
studio.render(out)
if samples > 40: bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'panamera.blend'))
