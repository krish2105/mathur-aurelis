"""Build the complete Aurelis: Blender master file, baked shading, GLB exports and part database.

blender -b --factory-startup --python blender/scripts/build_master.py -- [fast] [pose_out=<dir>]
fast skips baking and the .blend file; pose_out renders the doors-open and exploded poses for checking.
"""
import json, math, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE); sys.dont_write_bytecode = True
import numpy as np, bpy
from mathutils import Matrix, Vector, Euler
from aurelis import exterior, registry, scene
from aurelis.car import AXLES, TRACK
from aurelis.wheels import TYRE_R

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
fast = 'fast' in args
opt = dict(a.split('=', 1) for a in args if '=' in a)
T0 = time.time()
log = lambda *a: print('MASTER %5.1fs' % (time.time() - T0), *a, flush=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
master = bpy.data.collections.new('00_MATHUR_MASTER'); sc.collection.children.link(master)
for n in ('01_BRAND_EMBLEM', '02_EXTERIOR_BODY', '03_FRONT_DESIGN', '04_REAR_DESIGN', '05_DOORS_AND_WINDOWS', '06_WHEELS_AND_TYRES', '07_LIGHTING',
          '08_INTERIOR', '09_ENGINE', '10_TRANSMISSION', '11_CHASSIS', '12_SUSPENSION', '13_BRAKING', '14_GLASS', '15_PAINT_MATERIALS',
          '16_INTERIOR_MATERIALS', '17_ANIMATION_PIVOTS', '18_EXPLODED_VIEW', '19_CAMERAS', '20_STUDIO_ENVIRONMENT'):
    c = bpy.data.collections.new(n); sc.collection.children.link(c)

sets = {'exterior': exterior.components()}; log('exterior', len(sets['exterior']))
for name in ('interior', 'mechanical'):
    try:
        mod = __import__('aurelis.' + name, fromlist=['components']); sets[name] = mod.components(); log(name, len(sets[name]))
    except ImportError as e: log(name, 'not available:', e)
wheels = exterior.wheel_components()
allc = [c for v in sets.values() for c in v]
problems = registry.check(allc + wheels)
for p in problems: print('CONTRACT', p)
if problems and not fast: sys.exit(1)

mats = scene.library()
made = scene.add_components(allc, mats)
wmade = scene.add_components(wheels, mats, 'SET_')
tri = lambda cs: sum(m.tris() for c in cs for m, _, _ in c.parts)
log('triangles', {k: tri(v) for k, v in sets.items()}, 'wheel set', tri(wheels))

# ---------------------------------------------------------------- one wheel set on the car, the others kept in the library
corners = [(f'{a}_{s}', x, sg) for a, x in zip(('front', 'rear'), AXLES) for s, sg in (('left', 1), ('right', -1))]
for tag, x, sg in corners:
    for k in ('wheel_precision_20', 'tyre_precision_20', 'brake_disc', 'brake_caliper'):
        src = wmade[k]; o = src.copy(); o.name = f"{k.replace('_precision_20', '')}_{tag}"
        sx = -1 if (k == 'brake_caliper' and tag.startswith('rear')) else 1
        o.location = (x, TRACK * sg, TYRE_R); o.scale = (sx, sg, 1) if k != 'brake_caliper' else (sx, sg, 1)
        src.users_collection[0].objects.link(o)
for o in wmade.values(): o.hide_render = True; o.hide_set(True)

# ---------------------------------------------------------------- bake soft occlusion into vertex colours
def even(a, P, F, me, rounds=3):
    """Remove the grain of the bake: average each point with its neighbours on the same smooth surface."""
    _, w = np.unique(np.round(P / 2e-4).astype(np.int64), axis=0, return_inverse=True); w = w.ravel()    # points in the same place count as one
    N = np.empty(len(P) * 3, np.float32); me.vertices.foreach_get('normal', N); N = N.reshape(-1, 3)
    E = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get('vertices', E); E = E.reshape(-1, 2)
    E = E[(N[E[:, 0]] * N[E[:, 1]]).sum(1) > .55]
    size = np.maximum(np.linalg.norm(P[E[:, 0]] - P[E[:, 1]], axis=1), .002); k = 1 / size
    i, j = np.concatenate([w[E[:, 0]], w[E[:, 1]]]), np.concatenate([w[E[:, 1]], w[E[:, 0]]]); k = np.concatenate([k, k]); n = w.max() + 1
    v = np.bincount(w, a, n) / np.maximum(np.bincount(w, minlength=n), 1); total = np.bincount(i, k, n)
    for _ in range(rounds): v = np.where(total > 0, .4 * v + .6 * np.bincount(i, k * v[j], n) / np.maximum(total, 1e-9), v)
    return v[w].astype(np.float32)


def bake(ids, occluders, distance):
    """Join the parts, bake once, hand the result back. Far quicker than one bake per part."""
    objs = [made.get(i) or wmade[i] for i in ids]
    V, F, spans, n = [], [], [], 0
    dg = bpy.context.evaluated_depsgraph_get(); dg.update()
    for o in objs:
        me = o.data; co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co)
        M = np.array(o.matrix_world); co = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
        V.append(co); F += [tuple(v + n for v in p.vertices) for p in me.polygons]; spans.append((n, len(co))); n += len(co)
    me = bpy.data.meshes.new('bake'); me.from_pydata(np.concatenate(V).tolist(), [], F); me.update()
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); me.set_sharp_from_angle(angle=.6)
    at = me.color_attributes.new('ao', 'FLOAT_COLOR', 'POINT'); me.color_attributes.active_color = at
    me.materials.append(mats['plastic_dark'])
    b = bpy.data.objects.new('bake', me); sc.collection.objects.link(b)
    hide = [o for o in bpy.data.objects if o.type == 'MESH' and o is not b and o not in occluders and not o.hide_render]
    for o in hide: o.hide_render = True
    for o in bpy.context.selected_objects: o.select_set(False)
    b.select_set(True); bpy.context.view_layer.objects.active = b
    sc.world.light_settings.distance = distance
    sc.cycles.samples = 256; sc.render.bake.target = 'VERTEX_COLORS'
    bpy.ops.object.bake(type='AO')
    a = np.empty(len(me.vertices) * 4, np.float32); at.data.foreach_get('color', a); a = a.reshape(-1, 4)[:, 0]; a = even(a, np.concatenate(V), F, me)
    for o in hide: o.hide_render = False
    bpy.data.objects.remove(b)
    for o, (s, k) in zip(objs, spans):
        c = np.ones((k, 4), np.float32); c[:, :3] = np.clip(a[s:s + k] * 1.12, .06, 1)[:, None] ** .9
        at = o.data.color_attributes.get('Color') or o.data.color_attributes.new('Color', 'BYTE_COLOR', 'POINT')
        at.data.foreach_set('color', c.ravel())

scene.setup_render(1280, 720, 32)
sc.world = bpy.data.worlds.new('bake')
bodies = [made[c.id] for c in sets['exterior'] if c.group != 'glass']
if not fast:
    if 'interior' in sets:
        ids = [c.id for c in sets['interior']]; bake(ids, [made[i] for i in ids] + bodies, .45); log('baked interior')
    if 'mechanical' in sets:
        ids = [c.id for c in sets['mechanical']]; bake(ids, [made[i] for i in ids], .28); log('baked mechanical')
    for k in ('wheel_multispoke_19', 'wheel_precision_20', 'wheel_turbine_21', 'wheel_disc_21'):
        bake([k], [wmade[k], wmade[k.replace('wheel_', 'tyre_')]], .10)
    # contact shadow on the floor
    me = bpy.data.meshes.new('floor'); me.from_pydata([(-3.6, -2, 0), (3.6, -2, 0), (3.6, 2, 0), (-3.6, 2, 0)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new(name='UVMap'); uv.data.foreach_set('uv', [0, 0, 1, 0, 1, 1, 0, 1])
    fl = bpy.data.objects.new('floor', me); sc.collection.objects.link(fl)
    m = bpy.data.materials.new('floor'); m.use_nodes = True; img = bpy.data.images.new('contact', 900, 500, float_buffer=True)
    t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = img; m.node_tree.nodes.active = t; me.materials.append(m)
    for o in bpy.context.selected_objects: o.select_set(False)
    fl.select_set(True); bpy.context.view_layer.objects.active = fl
    sc.world.light_settings.distance = 1.1; sc.cycles.samples = 256; sc.render.bake.target = 'IMAGE_TEXTURES'; sc.render.bake.margin = 0
    bpy.ops.object.bake(type='AO')
    px = np.array(img.pixels, np.float32).reshape(500, 900, 4); a = 1 - np.clip(px[..., 0], 0, 1)
    X, Y = np.meshgrid(np.linspace(-1, 1, 900), np.linspace(-1, 1, 500)); a *= np.clip((1 - np.maximum(np.abs(X), np.abs(Y))) * 6, 0, 1)
    out = bpy.data.images.new('contact_out', 900, 500, alpha=True); px[..., :3] = 0; px[..., 3] = a; out.pixels = px.ravel().tolist()
    os.makedirs(ROOT + '/build', exist_ok=True); out.filepath_raw = ROOT + '/build/contact.png'; out.file_format = 'PNG'; out.save()
    bpy.data.objects.remove(fl); log('baked wheels and floor')

# ---------------------------------------------------------------- database
db, G = [], registry.GROUPS
kinds = {id(c): k for k, v in sets.items() for c in v}; mj = json.load(open(ROOT + '/blender/materials/materials.json'))
r3 = lambda v: [round(float(x), 4) for x in v]
yup = lambda p: r3((p[0], p[2], -p[1]))       # Blender Z-up to glTF Y-up
for c in allc + wheels:
    P = np.concatenate([m.P for m, _, _ in c.parts]); lo, hi = P.min(0), P.max(0)
    piv = c.pivot if c.pivot is not None else (lo + hi) / 2
    a, b = yup(lo), yup(hi)
    db.append(dict(id=c.id, name=c.name, group=c.group, file=kinds.get(id(c), 'wheels'), description=c.description, function=c.function,
                   material=c.material_text, specs=c.specs, materials=sorted({m for _, m, _ in c.parts}), pivot=yup(piv),
                   min=[min(x, y) for x, y in zip(a, b)], max=[max(x, y) for x, y in zip(a, b)],
                   motion=c.motion and dict(kind=c.motion['kind'], axis=yup(c.motion['axis']), amount=c.motion['amount']),
                   explode=yup(c.explode), parent=c.parent, illustrative=c.illustrative, selectable=c.selectable,
                   triangles=sum(m.tris() for m, _, _ in c.parts)))
os.makedirs(ROOT + '/src/data', exist_ok=True)
json.dump(dict(groups={k: v[0] for k, v in G.items()}, components=db), open(ROOT + '/src/data/components.json', 'w'), indent=1)
json.dump(mj, open(ROOT + '/src/data/materials.json', 'w'), indent=1); log('database', len(db))

# ---------------------------------------------------------------- GLB export
def export(name, objs):
    for o in bpy.context.selected_objects: o.select_set(False)
    hidden = [o for o in objs if o.hide_get()]
    for o in hidden: o.hide_set(False)
    for o in objs: o.select_set(True)
    names = {o: o.name for o in objs}
    for o in objs: o.name = o['component_id']
    os.makedirs(ROOT + '/build', exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=f'{ROOT}/build/{name}.glb', export_format='GLB', use_selection=True, export_apply=False, export_animations=False,
                              export_yup=True, export_normals=True, export_texcoords=True, export_vertex_color='ACTIVE' if not fast else 'NONE',
                              export_all_vertex_colors=False, export_active_vertex_color_when_no_material=True, export_extras=False, export_materials='EXPORT', export_cameras=False, export_lights=False)
    for o, n in names.items(): o.name = n
    for o in hidden: o.hide_set(True)
    log('exported', name, '%.1f MB' % (os.path.getsize(f'{ROOT}/build/{name}.glb') / 1e6))
# parts whose parent lives in another file are exported at the top level; the site re-attaches them
for k, cs in sets.items():
    cross = [(made[c.id], made[c.parent]) for c in cs if c.parent and kinds[id(c)] != kinds[id(next(x for x in allc if x.id == c.parent))]]
    for o, p in cross: w = o.location + p.location; o.parent = None; o.location = w
    export(k, [made[c.id] for c in cs])
    for o, p in cross: o.parent = p; o.location = o.location - p.location
export('wheels', list(wmade.values()))

# ---------------------------------------------------------------- hinges, exploded view and cameras inside the .blend
byid = {c.id: c for c in allc}
def pose(open_=0., explode=0.):
    for c in allc:
        o = made[c.id]; base = np.array(o['rest']) + np.array(c.explode) * explode
        if c.motion:
            ax, amt = Vector(c.motion['axis']).normalized(), c.motion['amount'] * open_
            if c.motion['kind'] == 'slide': base = base + np.array(ax) * amt
            else: o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Matrix.Rotation(math.radians(amt), 3, ax).to_quaternion()
        o.location = base
for c in allc: made[c.id]['rest'] = list(made[c.id].location)
def key(frame):
    for c in allc:
        o = made[c.id]; o.keyframe_insert('location', frame=frame)
        if c.motion and c.motion['kind'] != 'slide': o.keyframe_insert('rotation_quaternion', frame=frame)
piv = bpy.data.collections['17_ANIMATION_PIVOTS']
for c in allc:
    if c.motion:
        e = bpy.data.objects.new('PIVOT_' + c.id, None); e.empty_display_type = 'SINGLE_ARROW'; e.empty_display_size = .25
        e.location = c.pivot if c.pivot else made[c.id].matrix_world.translation; e.rotation_euler = Vector(c.motion['axis']).to_track_quat('Z', 'Y').to_euler(); piv.objects.link(e)
sc.world = None; scene.studio(); scene.add_surfaces(); cams = bpy.data.collections['19_CAMERAS']
for n, (loc, tgt, lens) in scene.VIEWS.items():
    cd = bpy.data.cameras.new('CAM_' + n); cd.lens = lens; o = bpy.data.objects.new('CAM_' + n, cd); o.location = loc
    o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); cams.objects.link(o)
st = bpy.data.collections['Studio']; bpy.data.collections['20_STUDIO_ENVIRONMENT'].children.link(st); sc.collection.children.unlink(st)
sc.view_settings.view_transform = 'Khronos PBR Neutral'; sc.view_settings.exposure = .45
if 'pose_out' in opt:
    import fcntl, tempfile; lock = open(os.path.join(tempfile.gettempdir(), 'aurelis_gpu.lock'), 'w'); fcntl.flock(lock, fcntl.LOCK_EX)
    os.makedirs(opt['pose_out'], exist_ok=True); scene.setup_render(1200, 675, 24)
    wide = ((7.6, 5.6, 3.0), (0, .2, .75), 42); scene.VIEWS['open'] = wide; scene.VIEWS['openrear'] = ((-7.6, 5.2, 2.8), (-.3, .2, .75), 42); scene.VIEWS['explode'] = ((9.5, 7.5, 5.0), (0, 0, 1.0), 38)
    if 'views' in opt:
        for i, v in enumerate(opt['views'].split(',')):
            po, v = v.split('@'); n = [float(k) for k in v.split(':')]; scene.VIEWS['v'] = (n[:3], n[3:6], n[6]); pose(float(po), 0); scene.render('v', f"{opt['pose_out']}/v{i}.png")
        log('views'); sys.exit(0)
    pose(1, 0); scene.render('open', opt['pose_out'] + '/open.png'); scene.render('openrear', opt['pose_out'] + '/openrear.png')
    pose(0, 1); scene.render('explode', opt['pose_out'] + '/explode.png'); pose(0, 0)
    scene.render('front34', opt['pose_out'] + '/front34.png'); log('pose renders')
if not fast:
    sc.timeline_markers.new('CLOSED', frame=1); sc.timeline_markers.new('OPEN', frame=60); sc.timeline_markers.new('ASSEMBLED', frame=120); sc.timeline_markers.new('EXPLODED', frame=220)
    pose(0, 0); key(1); pose(1, 0); key(60); pose(0, 0); key(120); pose(0, 1); key(220); pose(0, 0)
    sc.frame_end = 240; sc.frame_set(1)
    for coll, test in (('15_PAINT_MATERIALS', lambda d: d.get('slot') == 'paint'), ('16_INTERIOR_MATERIALS', lambda d: d.get('tex'))):   # material swatches
        for i, (k, d) in enumerate((k, d) for k, d in mj.items() if test(d)):
            bpy.ops.mesh.primitive_uv_sphere_add(radius=.12, location=(4.2, -1.6 + .3 * i, .12)); o = bpy.context.object; o.name = 'SWATCH_' + k; o.data.materials.append(mats[k])
            bpy.ops.object.shade_smooth(); o.hide_render = True
            for c in o.users_collection: c.objects.unlink(o)
            bpy.data.collections[coll].objects.link(o)
    e = bpy.data.objects.new('EXPLODE_INFO', None); e['how_to'] = 'Frames 1 to 60 open the doors. Frames 120 to 220 take the car apart.'; bpy.data.collections['18_EXPLODED_VIEW'].objects.link(e)
    for n in [c.name for c in sc.collection.children if c is not master]:
        c = bpy.data.collections[n]; sc.collection.children.unlink(c); master.children.link(c)
    bpy.ops.wm.save_as_mainfile(filepath=ROOT + '/blender/Mathur_Aurelis_Master.blend', compress=True); log('saved .blend %.0f MB' % (os.path.getsize(ROOT + '/blender/Mathur_Aurelis_Master.blend') / 1e6))
log('done')
