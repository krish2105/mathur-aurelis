"""Film shots from the master file. The master is only read: every change here stays in memory.

blender -b blender/Mathur_Aurelis_Master.blend --python film/shots.py -- only=reveal out=<folder> [engine=cycles] [samples=64] [size=1440] [step=1] [from=0] [to=999]
Pictures are portrait, 9 by 16, 30 a second, with real motion blur (half-frame shutter).
"""
import math, os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'blender', 'scripts')); sys.dont_write_bytecode = True
import bpy
import numpy as np
from mathutils import Matrix, Vector
from aurelis import scene

opt = dict(a.split('=', 1) for a in sys.argv[sys.argv.index('--') + 1:] if '=' in a)
W = int(opt.get('size', 1440)); H = W * 16 // 9; samples = int(opt.get('samples', 64)); step = int(opt.get('step', 1)); out = os.path.abspath(opt['out'])
sc = bpy.context.scene; O = bpy.data.objects

# positions of every part, closed and open, then the animation is dropped so the car stands still
moving = [o for o in O if o.animation_data]
sc.frame_set(1); bpy.context.view_layer.update(); closed = {o.name: o.matrix_basis.copy() for o in moving}
sc.frame_set(60); bpy.context.view_layer.update(); opened = {o.name: o.matrix_basis.copy() for o in moving}
sc.frame_set(1)
for o in moving: o.animation_data_clear(); o.matrix_basis = closed[o.name]
turns = [n for n in closed if (closed[n].inverted() @ opened[n]).to_quaternion().angle > .02 or (closed[n].translation - opened[n].translation).length > .02]

scene.setup_render(W, H, samples)
if opt.get('engine') == 'eevee':
    sc.render.engine = 'BLENDER_EEVEE'; e = sc.eevee; e.taa_render_samples = samples; e.use_raytracing = True; e.use_shadows = True
    e.ray_tracing_options.resolution_scale = '1'; e.fast_gi_method = 'GLOBAL_ILLUMINATION'
sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = float(opt.get('noise', .04)); sc.cycles.max_bounces = int(opt.get('bounces', 8)); sc.cycles.seed = 0; sc.render.use_persistent_data = opt.get('keep', '1') == '1'  # keep the car in memory between frames
sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = .5; sc.render.fps = 30
sc.render.image_settings.color_depth = '8'; sc.render.image_settings.compression = 15
for k in dir(sc.render):
    if k.startswith('use_stamp_'): setattr(sc.render, k, False)

ease = lambda t: t * t * (3 - 2 * t)
soft = lambda t: t + .16 * math.sin(2 * math.pi * t) / (2 * math.pi) * -1  # almost even, eased a little at both ends
mix = lambda a, b, t: a + (b - a) * t
ramp = lambda t, a, b: max(0., min(1., (t - a) / (b - a)))


def light(name):
    """The brightness control of a studio light panel."""
    return [n for n in bpy.data.materials[name].node_tree.nodes if n.type == 'MATH' and n.operation == 'MULTIPLY' and not n.inputs[1].is_linked][-1].inputs[1]
PANELS = ['Softbox_Top', 'Strip_Left', 'Strip_Right', 'Key_Front', 'Card_Front', 'Key_Rear']
base = {n: light(n).default_value for n in PANELS}; glow = bpy.data.materials['Studio_Cove'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
def lights(k=1., backdrop=1., **own):
    for n in PANELS: light(n).default_value = base[n] * own.get(n, k)
    glow.default_value = backdrop; sc.world.node_tree.nodes['Background'].inputs['Strength'].default_value = .8 * max(k, .02)

# the light panels light the car only. On the floor of a tall picture they would show up as white patches
only_car = bpy.data.collections.new('LitByPanels')
for o in O:
    if o.type == 'MESH' and not any(c.name == 'Studio' for c in o.users_collection): only_car.objects.link(o)
# and they stay out of the windows, where they would show up as white blobs
no_glass = bpy.data.collections.new('LitByPanelsNoGlass')
for o in only_car.objects:
    if not any(m.material and 'glass' in m.material.name.lower() for m in o.material_slots): no_glass.objects.link(o)
for n in PANELS: O[n].light_linking.receiver_collection = no_glass

def lamp(name, size, at, to=None, glossy=False):
    d = bpy.data.lights.new(name, 'AREA'); d.size = size; o = O.new(name, d); sc.collection.objects.link(o); o.location = at
    if to: o.rotation_euler = (Vector(to) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()
    o.visible_camera = False; o.visible_glossy = glossy; d.energy = 0; return o
cabin = lamp('CabinFill', .9, (-.35, 0, 1.33)); cabin.data.color = (1, .93, .84)
bay = lamp('BayLight', 1.4, (3.4, .6, 2.7), (1.5, 0, .7))
# the moving strip of light in the first shot: long, thin, across the car
sweep = lamp('Sweep', .5, (0, 0, 3.2), (0, 0, 0), True); sweep.data.shape = 'RECTANGLE'; sweep.data.size, sweep.data.size_y = .34, 7.5; sweep.light_linking.receiver_collection = only_car

def pose(names, t):
    for n in names:
        a, b = closed[n], opened[n]; q = a.to_quaternion().slerp(b.to_quaternion(), t)
        O[n].matrix_basis = Matrix.LocRotScale(a.translation.lerp(b.translation, t), q, a.to_scale())
def group(*words): return [n for n in turns if any(w in n for w in words)]

# camera: look at `at`, from heading `yaw` (0 = in front, 90 = its left side) and `pitch`, `far` metres away
def C(at, yaw, pitch, far, lens, f=0): return dict(at=at, yaw=yaw, pitch=pitch, far=far, lens=lens, f=f)
def P(eye, at, lens, f=0): return dict(eye=eye, at=at, lens=lens, f=f)
SHOTS = {
    'teaser': dict(n=96, a=C((.0, 0, .95), 58, 2.5, 12.6, 38), b=C((.0, 0, .95), 50, 2.5, 12.2, 38), exposure=.35),
    'reveal': dict(n=160, a=C((.10, 0, .84), 41, 5.5, 12.6, 46), b=C((.14, 0, .82), 31, 4.5, 11.0, 46), exposure=.42),
    'grille': dict(n=48, a=C((2.40, .10, .74), 24, 5, 3.6, 50, 5.6), b=C((2.42, .02, .78), 14, 5, 3.1, 50, 5.6), exposure=.30),
    'lamp': dict(n=48, a=C((2.25, .66, .74), 50, 6, 2.7, 62, 5.6), b=C((2.25, .60, .74), 38, 5, 2.5, 62, 5.6), exposure=.30),
    'shoulder': dict(n=48, a=C((1.10, .85, .86), 28, 9, 3.4, 60, 5.6), b=C((.10, .85, .88), 33, 8, 3.4, 60, 5.6), exposure=.22),
    'wheel': dict(n=48, a=C((1.6, .85, .46), 74, 3, 3.5, 60, 6.3), b=C((1.6, .85, .44), 60, 3, 3.2, 60, 6.3), exposure=.85),
    'tail': dict(n=54, a=C((-2.25, .34, .78), 136, 7, 4.5, 54, 6.3), b=C((-2.30, .08, .80), 160, 6, 4.2, 54, 6.3), exposure=.40),
    'doors': dict(n=60, a=C((-.10, .30, .86), 62, 9, 10.8, 40), b=C((-.10, .30, .84), 54, 8, 9.2, 40), exposure=.42),
    'cabin': dict(n=60, a=P((-.74, .02, 1.14), (.9, .02, .27), 15), b=P((-.50, .02, 1.13), (.9, .03, .40), 15), exposure=.10, cabin=9),
    'seats': dict(n=54, a=P((.42, -.30, 1.14), (-.30, .34, .74), 20, 0), b=P((.36, -.12, 1.13), (-.30, .36, .72), 20, 0), exposure=.10, cabin=9),
    'rear': dict(n=54, a=P((.14, -.20, 1.17), (-1.5, .10, .72), 15), b=P((-.02, .04, 1.15), (-1.5, 0, .74), 15), exposure=.10, cabin=9),
    'engine': dict(n=60, a=C((1.35, 0, .82), 24, 15, 8.4, 46), b=C((1.50, 0, .80), 20, 33, 5.0, 46), exposure=.24),
    'hero': dict(n=150, a=C((.10, 0, .82), 27, 4.2, 10.8, 46), b=C((.10, 0, .84), 34, 5.0, 11.8, 46), exposure=.42),
}
def eye(c):
    if 'eye' in c: return Vector(c['eye'])
    y, p = math.radians(c['yaw']), math.radians(c['pitch']); return Vector(c['at']) + c['far'] * Vector((math.cos(p) * math.cos(y), math.cos(p) * math.sin(y), math.sin(p)))
def between(a, b, t):
    if 'eye' in a: return dict(eye=Vector(a['eye']).lerp(Vector(b['eye']), t), at=Vector(a['at']).lerp(Vector(b['at']), t), lens=mix(a['lens'], b['lens'], t), f=a['f'])
    return dict(at=Vector(a['at']).lerp(Vector(b['at']), t), lens=mix(a['lens'], b['lens'], t), f=a['f'], **{k: mix(a[k], b[k], t) for k in ('yaw', 'pitch', 'far')})

cam = scene.camera((9, 0, 1), (0, 0, .7), 40); cam.data.sensor_fit = 'AUTO'; cam.data.sensor_width = 36; cam.data.clip_start = .01; cam.data.clip_end = 200; cam.rotation_mode = 'QUATERNION'

def small(path):
    im = bpy.data.images.load(path); im.scale(45, 80); q = np.empty(45 * 80 * 4, np.float32); im.pixels.foreach_get(q); bpy.data.images.remove(im); return q
def whole(path, before):
    """Blender can write black or torn pictures without saying so, most likely when graphics memory runs short. They jump away from the frame before."""
    return not os.path.exists(before) or float(np.abs(small(path) - small(before)).mean()) < .035
for name in opt['only'].split(','):
    s = SHOTS[name]; n = s['n']; folder = os.path.join(out, name); os.makedirs(folder, exist_ok=True)
    cam.animation_data_clear(); last = None
    for i in range(-1, n + 1):                             # the camera path, one key a frame, so motion blur is right
        c = between(s['a'], s['b'], soft(max(0, min(1, i / (n - 1))))) if 0 <= i < n else between(s['a'], s['b'], i / (n - 1)); e = eye(c); d = Vector(c['at']) - e
        q = d.to_track_quat('-Z', 'Y'); q = -q if last and q.dot(last) < 0 else q; last = q
        cam.location, cam.rotation_quaternion, cam.data.lens = e, q, c['lens']; cam.keyframe_insert('location', frame=i + 10); cam.keyframe_insert('rotation_quaternion', frame=i + 10)
    cam.data.dof.use_dof = s['a']['f'] > 0
    if s['a']['f']: cam.data.dof.aperture_fstop = s['a']['f']; cam.data.dof.focus_distance = s['a']['far'] * .97
    for nme in turns: O[nme].matrix_basis = closed[nme]
    cabin.data.energy = s.get('cabin', 0); bay.data.energy = 0; sweep.data.energy = 0; lights(); sc.view_settings.exposure = s['exposure']
    if name in ('cabin', 'seats', 'rear'): pose(group('sunroof_shade'), 1)
    for i in range(int(opt.get('from', 0)), min(n, int(opt.get('to', 9999))), step):
        path = os.path.join(folder, f'{i:04d}.png')
        if os.path.exists(path) and os.path.getsize(path) > 5000 and 'again' not in opt: continue
        t = i / (n - 1)
        if name == 'teaser':                               # dark, then one strip of light travels the length of the car
            u = ramp(t, .10, .92); sweep.location.x = mix(-4.6, 4.4, ease(u)); sweep.data.energy = 200 * math.sin(math.pi * min(1, u * 1.02)) ** .7 if u > 0 else 0
            lights(.012 + .05 * ramp(t, .55, 1), .035 + .05 * ramp(t, .5, 1))
        if name == 'reveal': k = ease(ramp(t, .0, .30)); lights(mix(.06, 1, k), mix(.09, 1, k), Softbox_Top=mix(.02, 1, ease(ramp(t, .04, .36))))
        if name == 'doors': pose(group('door'), ease(ramp(t, .06, .82)))
        if name == 'engine': k = ease(ramp(t, .04, .70)); pose(group('bonnet'), k); bay.data.energy = 230 * k
        if name == 'hero': k = 1 - ease(ramp(t, .80, 1)); lights(mix(.05, 1, k), mix(.02, 1, k))
        sc.frame_set(i + 10); sc.render.filepath = path; t0 = time.time(); bpy.ops.render.render(write_still=True); print('FRAME', name, i, f'{time.time() - t0:.1f}s', flush=True)
        if step == 1 and i and not whole(path, os.path.join(folder, f'{i - 1:04d}.png')): os.remove(path); print('FRAME', name, i, 'broken, thrown away; starting again', flush=True); os._exit(3)
