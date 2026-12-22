"""Look at one module on its own, optionally with the car body as a dark ghost.

blender -b --factory-startup --python blender/scripts/preview.py -- <module> <out_dir> <view,view> [width] [samples] [ghost] [only=id,id]
A view is a name from VIEWS below or x:y:z:tx:ty:tz:lens. Prints triangle counts and contract errors.
"""
import fcntl, importlib, os, sys, tempfile, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import bpy
from aurelis import scene, registry

VIEWS = dict(cabin=((3.2, 2.6, 2.6), (-.25, 0, .65), 45), cabin_top=((0, .01, 5.0), (-.25, 0, .6), 45),
             driver=((-.62, .40, 1.14), (.9, .10, .82), 20), rear_seat=((.10, .0, 1.18), (-1.5, 0, .72), 20),
             cabin_side=((0, 6, .9), (-.3, 0, .75), 60), engine=((3.6, 1.5, 1.9), (1.45, 0, .55), 60),
             under=((3.4, 3.4, 2.6), (-.1, 0, .35), 40), engine_side=((1.5, 4, .7), (1.45, 0, .55), 70),
             chassis_top=((0, .01, 9), (0, 0, .3), 60))
args = sys.argv[sys.argv.index('--') + 1:]
mod, out, views = args[:3]
nums = [a for a in args[3:] if a.isdigit()]; w = int(nums[0]) if nums else 1000; spp = int(nums[1]) if len(nums) > 1 else 24
only = next((a[5:].split(',') for a in args if a.startswith('only=')), None)
bpy.ops.wm.read_factory_settings(use_empty=True)
t = time.time(); comps = importlib.import_module('aurelis.' + mod).components()
tris = {c.id: sum(m.tris() for m, _, _ in c.parts) for c in comps}
print('BUILD %s %.1fs components %d tris %d' % (mod, time.time() - t, len(comps), sum(tris.values())))
print('HEAVIEST', sorted(tris.items(), key=lambda kv: -kv[1])[:8])
for e in registry.check([c for c in comps]): print('CONTRACT', e)
if only: comps = [c for c in comps if c.id in only]
for c in comps: c.parent = c.parent if c.parent in {k.id for k in comps} else None
scene.add_components(comps, scene.library())
if 'ghost' in args:
    from aurelis.car import Car
    ghost = scene._bsdf('ghost', (.5, .6, .7), .3, Alpha=.10)
    c = Car('executive', .08); m = c.c.cut(lambda A: A['x'] * 0 - 1, levels=0, hem=None).whole()
    scene.to_object('ghost', m, ghost, bpy.context.scene.collection)
scene.setup_render(w, int(w * 9 / 16), spp)
bpy.context.scene.view_settings.view_transform = 'Khronos PBR Neutral'
scene.studio(); bpy.context.scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value = 14.
lock = open(os.path.join(tempfile.gettempdir(), 'aurelis_gpu.lock'), 'w'); fcntl.flock(lock, fcntl.LOCK_EX)
os.makedirs(out, exist_ok=True)
for v in views.split(','):
    if ':' in v:
        n = [float(k) for k in v.split(':')]; scene.VIEWS[v] = (n[:3], n[3:6], n[6]); name = 'custom_%d' % (abs(hash(v)) % 9999)
    else: scene.VIEWS[v] = VIEWS.get(v) or scene.VIEWS[v]; name = v
    scene.render(v, os.path.join(out, f'{mod}_{name}.png')); print('IMAGE', os.path.join(out, f'{mod}_{name}.png'))
