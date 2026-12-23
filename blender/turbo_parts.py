from mathutils import Vector
from mathutils.bvhtree import BVHTree
M = Mats((.33, .38, .44), .7, .3, rim=(.55, .56, .58), rim_rough=.25, caliper=(.62, .42, .01))
def first(o): return o.data.materials[0].name if o.data.materials and o.data.materials[0] else ''
for o in KEEP:
    n = first(o)
    if n == 'Material.009': o.data.materials[0] = M.paint
    elif n == 'Material.018': o.data.materials[0] = M.glass
    elif n in ('Material.001', 'Material.019'): o.data.materials[0] = M.black
V, P_ = [], []
for o in KEEP:
    b = len(V); V += [tuple(p) for p in co(o)]; P_ += [tuple(b+i for i in p.vertices) for p in o.data.polygons]
tree = BVHTree.FromPolygons(V, P_)
def y(x, z):
    r, last = [], .8
    for a, b in zip(np.ravel(x), np.ravel(z)):
        h = tree.ray_cast(Vector((float(a), -3, float(b))), Vector((0, 1, 0)))[0]
        if h is not None and h.y < -.3: last = -h.y
        r.append(last)
    return np.array(r)
C = Car(y)
# pixel positions read from a 1200 px wide render of the bare body
W = lambda l: [((a-600)*.0045, ((400.5-b)*.0045+.9*.0558)/.9984) for a, b in l]
C.line('tailbar', W(spline([(1000,242),(1030,241),(1060,238),(1078,234)])), .0085, M.redlit, .004)
C.patch('marker', W([(220,282),(268,280),(264,287),(222,287)]), M.lens, .006, .006)
C.patch('lampin', W(spline([(194,274),(202,256),(222,243),(240,239),(238,246),(222,262),(206,275)], 8, True)), M.black, .006, .006)
for a, b in ((210,262),(219,259),(216,251),(226,249)): C.line('led', W([(a-2,b+1),(a+2,b-1)]), .0065, M.led, .008)
mx, mz = -.33, .925
bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=(mx, -.965, mz), segments=48, ring_count=24)
o = bpy.context.object; o.scale = (.115, .085, .066); o.rotation_euler = (0, math.radians(5), 0); o.data.materials.append(M.paint); bpy.ops.object.shade_smooth()
tube('mirrorfoot', [(mx-.05, -.80, mz-.10), (mx-.03, -.89, mz-.07), (mx+.02, -.95, mz-.045)], .022, M.black)
wheel(M, -1.222, .345, .345, .266, .905, 'y', 1)
wheel(M, 1.215, .357, .357, .280, .925, 'y', -1)
