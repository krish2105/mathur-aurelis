"""Quick look at the bare body form: side, front three-quarter and rear three-quarter."""
import sys, os, math
import numpy as np, bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from aurelis.surface import build_net, Surface
from aurelis.designs import DESIGNS

out = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
prefs = bpy.context.preferences.addons['cycles'].preferences if 'cycles' in bpy.context.preferences.addons else None
sc.render.engine = 'CYCLES'
prefs = bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type = 'METAL'; prefs.get_devices()
for dv in prefs.devices: dv.use = True
sc.cycles.device = 'GPU'; sc.cycles.samples = 24; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 900, 420
mat = bpy.data.materials.new('clay'); mat.use_nodes = True
b = mat.node_tree.nodes['Principled BSDF']
b.inputs['Base Color'].default_value = (.35, .37, .40, 1); b.inputs['Roughness'].default_value = .18
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
nt = w.node_tree
# striped sky: straight stripes that stay smooth in the reflection mean a smooth surface
tc = nt.nodes.new('ShaderNodeTexCoord'); wv = nt.nodes.new('ShaderNodeTexWave')
wv.inputs['Scale'].default_value = 2.2; wv.bands_direction = 'Z'
nt.links.new(tc.outputs['Generated'], wv.inputs['Vector'])
nt.links.new(wv.outputs['Color'], nt.nodes['Background'].inputs['Color'])
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
from mathutils import Vector

def look(loc, tgt, lens):
    cam.location = loc; cam.data.lens = lens
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()

for name, d in DESIGNS.items():
    s = Surface(build_net(d))
    u, v = np.meshgrid(np.linspace(0, s.nu, 280), np.linspace(0, s.nv, 180), indexing='ij')
    P, N, _, _ = s.frame(u.ravel(), v.ravel())
    nu, nv = u.shape
    i = np.arange(nu * nv).reshape(nu, nv)
    F = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
    obs = []
    for sgn in (1, -1):
        me = bpy.data.meshes.new(name); fl = np.array([1, sgn, 1])
        me.from_pydata((P * fl).tolist(), [], (F if sgn > 0 else F[:, ::-1]).tolist())
        me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
        me.normals_split_custom_set_from_vertices((N * fl).tolist())
        me.materials.append(mat)
        o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); obs.append(o)
    for x in (1.6, -1.6):
        for y in (.86, -.86):
            bpy.ops.mesh.primitive_cylinder_add(radius=.372, depth=.3, location=(x, y, .372), rotation=(math.pi / 2, 0, 0), vertices=64)
            obs.append(bpy.context.object)
    print('DIM', name, 'L %.3f W %.3f H %.3f' % (np.ptp(P[:, 0]), 2 * P[:, 1].max(), P[:, 2].max()))
    for vn, a in dict(side=((0, 14, .9), (0, 0, .75), 85), f34=((6.2, 4.6, 1.7), (.25, 0, .7), 50),
                      r34=((-6.4, 4.4, 1.9), (-.3, 0, .72), 50)).items():
        look(*a); sc.render.filepath = f'{out}/{name}_{vn}.png'
        bpy.ops.render.render(write_still=True)
    for o in obs: bpy.data.objects.remove(o)
