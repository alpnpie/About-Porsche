"""Tampilan live: mobil berputar bolak-balik di jendela Blender. Dipakai: blender adegan.blend -P live.py"""
import bpy, math

s = bpy.context.scene; poros = bpy.data.objects['poros']
s.frame_start, s.frame_end, s.render.fps = 1, 144, 24
for f, deg in ((1, 0), (60, 40), (84, 40), (144, 0)):
    poros.rotation_euler.z = math.radians(deg); poros.keyframe_insert('rotation_euler', index=2, frame=f)
s.render.engine = next(e for e in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT') if e in s.render.bl_rna.properties['engine'].enum_items.keys() or e == 'BLENDER_EEVEE_NEXT')
s.render.film_transparent = False
for o in bpy.data.objects:
    if o.type == 'MESH' and o.is_shadow_catcher:   # lantai gelap, EEVEE tidak punya shadow catcher
        o.is_shadow_catcher = False
        m = bpy.data.materials.new('lantai'); m.use_nodes = True
        b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        b.inputs['Base Color'].default_value = (.03, .03, .035, 1); b.inputs['Roughness'].default_value = .5
        o.data.materials.clear(); o.data.materials.append(m)

def show():
    w = bpy.context.window_manager.windows[0]
    for a in w.screen.areas:
        if a.type != 'VIEW_3D': continue
        v = a.spaces.active; v.region_3d.view_perspective = 'CAMERA'; v.shading.type = 'RENDERED'; v.overlay.show_overlays = False
        r = next(r for r in a.regions if r.type == 'WINDOW')
        with bpy.context.temp_override(window=w, area=a, region=r):
            bpy.ops.view3d.view_center_camera()
            if not w.screen.is_animation_playing: bpy.ops.screen.animation_play()
        print('LIVE OK', flush=True); break
bpy.app.timers.register(show, first_interval=1.5)
