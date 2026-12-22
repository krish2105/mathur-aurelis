"""blender -b --python build_study.py -- <design> <out_dir> <views,comma> <width> <samples> [save.blend]"""
import sys, os, time, fcntl, tempfile, hashlib, pickle, types
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import bpy
from aurelis.car import Car
from aurelis import scene

name, out, views, width, samples, *save = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
t = time.time()
# geometry only changes when its scripts do, so lighting tweaks reuse the last build
here = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'aurelis')
key = hashlib.sha1(b''.join(open(os.path.join(here, f + '.py'), 'rb').read()
                            for f in ('surface', 'meshops', 'wheels', 'designs', 'faces', 'car'))).hexdigest()[:12]
cache = os.path.join(tempfile.gettempdir(), f'aurelis_{name}_{key}.pkl')
if os.path.exists(cache):
    car = types.SimpleNamespace(**pickle.load(open(cache, 'rb')))
else:
    car = Car(name).build()
    pickle.dump(dict(parts=car.parts, word=car.word, plate_text=car.plate_text), open(cache, 'wb'))
print('BUILD %s %.1fs parts %d tris %d' % (name, time.time() - t, len(car.parts), sum(p[0].tris() for p in car.parts.values())))
scene.add_car(car, 'AURELIS_' + name)
scene.setup_render(int(width), int(int(width) * 9 / 16), int(samples))
sc = bpy.context.scene
sc.view_settings.view_transform = 'Khronos PBR Neutral'
sc.view_settings.exposure = .45
scene.studio()
# several designs build at once, but the GPU renders one at a time
gpu = open(os.path.join(tempfile.gettempdir(), 'aurelis_gpu.lock'), 'w'); fcntl.flock(gpu, fcntl.LOCK_EX)
for v in views.split(','):
    t = time.time(); scene.render(v, os.path.join(out, f'{name}_{v}.png')); print('RENDER', name, v, '%.1fs' % (time.time() - t))
fcntl.flock(gpu, fcntl.LOCK_UN)
if save:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(save[0]), compress=True)
