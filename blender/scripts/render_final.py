"""Finished pictures from the master file. Works on a Mac (Metal) and on a Windows or Linux PC with an NVIDIA RTX card (OptiX).

blender -b blender/Mathur_Aurelis_Master.blend --python blender/scripts/render_final.py -- <what> [size=1920] [samples=128] [only=name,name] [frames=120] [out=dir]
what: stills, wheels, drawings or turntable
"""
import math, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import bpy
from mathutils import Vector
from aurelis import scene
try: import fcntl                                          # one render at a time on Mac and Linux; Windows has no fcntl
except ImportError: fcntl = None

args = sys.argv[sys.argv.index('--') + 1:]; opt = dict(a.split('=', 1) for a in args if '=' in a)
what = args[0]; size = int(opt.get('size', 1920)); samples = int(opt.get('samples', 128))
ROOT = os.path.abspath(os.path.join(os.path.dirname(bpy.data.filepath), '..'))
out = os.path.abspath(opt.get('out', os.path.join(ROOT, 'blender', 'renders', 'final'))); os.makedirs(out, exist_ok=True)
sc = bpy.context.scene; only = opt.get('only', '').split(',') if opt.get('only') else None
if fcntl: lock = open(os.path.join(tempfile.gettempdir(), 'aurelis_gpu.lock'), 'w'); fcntl.flock(lock, fcntl.LOCK_EX)
CLOSED, OPEN, APART = 1, 60, 220                           # frames keyed in the master file


def look(loc, tgt, lens, ortho=None):
    c = scene.camera(loc, tgt, lens); c.data.type = 'ORTHO' if ortho else 'PERSP'; c.data.clip_end = 200
    if ortho: c.data.ortho_scale = ortho
    return c


def shoot(name, w, h):
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100
    for k in dir(sc.render):  # keep folder names and dates out of the pictures
        if k.startswith('use_stamp_'): setattr(sc.render, k, False)
    sc.render.filepath = os.path.join(out, name + '.png'); bpy.ops.render.render(write_still=True); print('IMAGE', sc.render.filepath, flush=True)


if what == 'stills':
    scene.setup_render(size, size * 9 // 16, samples)
    V = dict(
        front34=(CLOSED, (7.0, 4.4, 1.25), (.15, 0, .66), 58), rear34=(CLOSED, (-7.3, 4.5, 1.5), (-.52, 0, .70), 54), side=(CLOSED, (0, 11.5, 1.1), (-.05, 0, .72), 72),
        front=(CLOSED, (9.5, .0, .95), (0, 0, .72), 92), headlamp=(CLOSED, (4.3, 1.75, .95), (2.25, .62, .72), 70), wheel=(CLOSED, (2.5, 3.6, .55), (1.6, .8, .42), 85),
        doors_open=(OPEN, (7.4, 5.8, 2.9), (.1, .35, .80), 58), engine=(OPEN, (4.6, 1.9, 2.35), (1.5, 0, .66), 48), rear_open=(OPEN, (-7.4, 5.4, 2.7), (-.3, .25, .85), 56),
        exploded=(APART, (10.0, 8.0, 4.9), (0, 0, 1.18), 47),
        cabin_driver=(CLOSED, (-.42, .40, 1.15), (.9, .26, .78), 19), cabin_front=(CLOSED, (-.62, 0, 1.13), (.9, 0, .72), 19), cabin_rear=(CLOSED, (.12, 0, 1.17), (-1.5, 0, .70), 18), cabin_seat=(CLOSED, (.52, -.12, 1.16), (-.22, .36, .66), 20))
    lamp = bpy.data.lights.new('CabinFill', 'AREA'); lamp.size = .9; lamp.color = (1, .93, .84); fill = bpy.data.objects.new('CabinFill', lamp); sc.collection.objects.link(fill); fill.location = (-.35, 0, 1.33)
    bay = bpy.data.lights.new('BayLight', 'AREA'); bay.size = 1.4; work = bpy.data.objects.new('BayLight', bay); sc.collection.objects.link(work)
    work.location = (3.4, .6, 2.7); work.rotation_euler = (Vector((1.5, 0, .7)) - work.location).to_track_quat('-Z', 'Y').to_euler(); work.visible_camera = work.visible_glossy = False
    for n, (f, a, b, lens) in V.items():
        if only and n not in only: continue
        sc.frame_set(f); look(a, b, lens).data.clip_start = .01; lamp.energy = 9 if n.startswith('cabin') else 0; bay.energy = 85 if n in ('engine', 'exploded') else 0; sc.view_settings.exposure = .1 if n.startswith('cabin') else .95 if n == 'wheel' else .5; shoot(n, size, size * 9 // 16)

elif what == 'wheels':                                     # cut-out pictures for the configurator
    scene.setup_render(480, 480, samples); sc.render.film_transparent = True; sc.render.image_settings.color_mode = 'RGBA'
    keep = [o for o in bpy.data.objects if o.name in {f'SET_{k}_{d}' for k in ('wheel', 'tyre') for d in ('multispoke_19', 'precision_20', 'turbine_21', 'disc_21')}]
    if not keep: keep = [o for o in bpy.data.objects if o.name.startswith(('SET_wheel', 'SET_tyre'))]
    for o in bpy.data.objects:
        if o.type == 'MESH' and not any(c.name == 'Studio' for c in o.users_collection): o.hide_render = True
    bpy.data.objects['Cove'].visible_camera = False; sc.view_settings.exposure = 1.5; sc.world.node_tree.nodes['Background'].inputs['Strength'].default_value = 7
    for d in ('multispoke_19', 'precision_20', 'turbine_21', 'disc_21'):
        pair = [o for o in keep if o.name.endswith(d)]
        for o in pair: o.hide_render = False; o.hide_set(False); o.location = (0, 0, .5)
        look((1.0, 4.2, .72), (0, 0, .5), 170); shoot('wheel_' + d, 480, 480)
        for o in pair: o.hide_render = True

elif what == 'drawings':                                   # straight-on views without perspective, for the drawing sheet
    sc.frame_set(CLOSED); sc.render.engine = 'BLENDER_WORKBENCH'; sc.render.film_transparent = True
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'; sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = 0
    s = sc.display.shading; s.light, s.color_type, s.single_color = 'STUDIO', 'SINGLE', (.93, .92, .90)
    s.show_object_outline, s.object_outline_color, s.show_cavity, s.cavity_type = True, (.12, .10, .09), True, 'BOTH'
    s.cavity_valley_factor, s.cavity_ridge_factor, s.curvature_valley_factor, s.curvature_ridge_factor, s.show_shadows = 2.5, .4, 2., .6, False
    sc.display.render_aa = '32'
    for o in bpy.data.collections['Studio'].objects: o.hide_render = True
    px = size / 5.6                                        # same scale for every view
    for n, a, b, w, h in (('left', (0, 20, .75), (0, 0, .75), 5.6, 1.9), ('right', (0, -20, .75), (0, 0, .75), 5.6, 1.9), ('front', (20, 0, .75), (0, 0, .75), 2.5, 1.9), ('rear', (-20, 0, .75), (0, 0, .75), 2.5, 1.9), ('top', (0, .001, 20), (0, 0, 0), 5.6, 2.5)):
        c = look(a, b, 50, ortho=w)
        if n == 'top': c.rotation_euler = (0, 0, 0)
        shoot('drawing_' + n, int(w * px), int(h * px))
    look((8.2, 6.0, 3.6), (0, 0, .6), 60); shoot('drawing_three_quarter', int(5.6 * px), int(3.2 * px))

elif what == 'turntable':                                  # one full turn; join the frames with ffmpeg afterwards
    scene.setup_render(size, size * 9 // 16, samples); n = int(opt.get('frames', 120)); sc.frame_set(CLOSED)
    out = os.path.join(out, 'turntable'); os.makedirs(out, exist_ok=True)
    for i in range(n):
        name = f'frame_{i:04d}'
        if os.path.exists(os.path.join(out, name + '.png')): continue          # carry on after an interruption
        a = math.radians(32 + 360 * i / n); look((8.4 * math.cos(a), 8.4 * math.sin(a), 1.35), (0, 0, .68), 52); shoot(name, size, size * 9 // 16)
