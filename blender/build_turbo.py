"""911 Turbo S: body from a CC BY model, every part that its author imported replaced by our own.

args after --: model.glb output samples
The GLB contains a subtree named '<hash>.fbx' (wheels, tyres, brakes, mirrors, badges)
and parts named after it, all from another model without a stated source. None of them is used.
"""
import bpy, sys, os, math
import numpy as np
from mathutils import Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from carkit import *
a = sys.argv[sys.argv.index('--') + 1:]; src, out, samples = a[0], a[1], int(a[2])
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
bpy.ops.import_scene.gltf(filepath=src); bpy.context.view_layer.update()
own = []
def co(o):
    v = np.empty(len(o.data.vertices)*3, 'f'); o.data.vertices.foreach_get('co', v); m = np.array(o.matrix_world); return v.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
ms = [o for o in bpy.data.objects if o.type == 'MESH' and not o.name.startswith('Icosphere') and len(o.data.vertices)]
A = np.concatenate([co(o) for o in ms]); lo, hi = A.min(0), A.max(0); c = (lo+hi)/2
T = Matrix.Rotation(-math.pi/2, 4, 'Z') @ Matrix.Scale(4.535/(hi[1]-lo[1]), 4) @ Matrix.Translation((-c[0], -c[1], -lo[2]))
keep = []
for o in ms:
    p, names = o.parent, []
    while p: names.append(p.name); p = p.parent
    if any(n.startswith('Cube') for n in names): keep.append((o, T @ o.matrix_world))
    else: bpy.data.objects.remove(o)
for o, w in keep: o.parent = None; o.modifiers.clear(); o.matrix_world = w
bpy.context.view_layer.update()
KEEP = [o for o, _ in keep]
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'turbo_parts.py')).read())
studio.setup(5.4, samples=samples, res=(2400, 900) if samples > 40 else (1200, 450))
studio.render(out)
