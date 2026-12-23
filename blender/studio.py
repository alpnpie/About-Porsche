"""Studio bersama: lampu, kamera samping ortografik, bayangan, PNG transparan."""
import bpy, math
from mathutils import Vector

def mat(name, color, metal=0.0, rough=0.4, coat=0.0, alpha=1.0, trans=0.0, emit=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Metallic'].default_value = metal
    b.inputs['Roughness'].default_value = rough
    b.inputs['Coat Weight'].default_value = coat
    b.inputs['Coat Roughness'].default_value = .04
    b.inputs['Alpha'].default_value = alpha
    b.inputs['Transmission Weight'].default_value = trans
    if emit:
        b.inputs['Emission Color'].default_value = (*color, 1); b.inputs['Emission Strength'].default_value = emit
    return m

def area(loc, target, sx, sy, power):
    l = bpy.data.lights.new('softbox', 'AREA'); l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.energy = power
    o = bpy.data.objects.new('softbox', l); bpy.context.collection.objects.link(o)
    o.location = loc; o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o

def setup(width, center=(0, 0), samples=96, res=(2400, 900), ground=.11, side=-1):
    """width = lebar bidang gambar (m). Lantai di z=0, muncul 11% dari bawah."""
    s = bpy.context.scene
    s.render.engine = 'CYCLES'; s.cycles.samples = samples; s.cycles.use_denoising = True
    try:
        p = bpy.context.preferences.addons['cycles'].preferences
        p.compute_device_type = 'METAL'; p.get_devices()
        for d in p.devices: d.use = d.type != 'CPU'
        s.cycles.device = 'GPU'; s.cycles.denoising_use_gpu = True
    except Exception as e: print('CPU', e)
    s.render.film_transparent = True
    s.render.resolution_x, s.render.resolution_y = res; s.render.resolution_percentage = 100
    s.render.image_settings.file_format = 'PNG'; s.render.image_settings.color_mode = 'RGBA'
    s.view_settings.view_transform = 'AgX'
    w = s.world or bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs[0].default_value = (.82, .85, .9, 1); bg.inputs[1].default_value = .3
    area((0, side*1.2, 5), (0, 0, .3), 7, 3, 420)
    area((-1.5, side*6.5, 2.4), (0, 0, .7), 6, .7, 170)
    area((4.5, side*3, 2.2), (0, 0, .6), 1.2, 2.6, 90)
    bpy.ops.mesh.primitive_plane_add(size=60); bpy.context.object.is_shadow_catcher = True
    c = bpy.data.cameras.new('cam'); c.type = 'ORTHO'; c.ortho_scale = width
    o = bpy.data.objects.new('cam', c); bpy.context.collection.objects.link(o); s.camera = o
    h = width * res[1] / res[0]
    # sedikit dari atas supaya bayangan lantai terbaca
    tilt = math.radians(3.2); z = h * (.5 - ground)
    o.location = (center[0], side*20*math.cos(tilt), z + 20*math.sin(tilt))
    o.rotation_euler = (math.pi/2 - tilt, 0, 0 if side < 0 else math.pi)
    return o

def near(width, dist=8.5, height=1.45, ground=.29):
    """Kamera berperspektif di depan sisi kiri mobil, untuk gambar berputar."""
    s = bpy.context.scene; o = s.camera; c = o.data; c.type = 'PERSP'; c.sensor_width = 36
    c.lens = 36 * dist / width
    h = width * s.render.resolution_y / s.render.resolution_x; aim = h * (.5 - ground)
    o.location = (0, -dist, height); o.rotation_euler = (math.pi/2 - math.atan2(height - aim, dist), 0, 0)

def even_lights():
    """Lampu simetris kiri-kanan, supaya gambar yang dicerminkan menyambung tanpa kedip."""
    for o in [o for o in bpy.data.objects if o.type == 'LIGHT']:
        if abs(o.location.x) < 2: o.location.x = 0; o.rotation_euler = (Vector((0, 0, .5)) - o.location).to_track_quat('-Z', 'Y').to_euler(); continue
        o.data.energy *= .6; c = o.copy(); c.data = o.data; bpy.context.collection.objects.link(c)
        c.location.x *= -1; c.rotation_euler = (Vector((0, 0, .6)) - c.location).to_track_quat('-Z', 'Y').to_euler()

def render(path):
    bpy.context.scene.render.filepath = path; bpy.ops.render.render(write_still=True)
