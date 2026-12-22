"""Materials, studio and rendering in Blender."""
import math
import numpy as np, bpy
from mathutils import Matrix, Vector


def _bsdf(name, color, rough, metal=0., **k):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    for key, v in k.items():
        b.inputs[key.replace('_', ' ')].default_value = v
    return m


def paint_material(rgb=(.795, .800, .785)):
    """Tri-coat: white ground, fine mica layer that shifts with angle, clear lacquer."""
    m = _bsdf('Paint_Body', rgb, .34, 0., Coat_Weight=1., Coat_Roughness=.018, Coat_IOR=1.52)
    nt = m.node_tree
    if 'pearl' in nt.nodes: return m
    b = nt.nodes['Principled BSDF']
    lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.name = 'pearl'; lw.inputs['Blend'].default_value = .35
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'
    mix.inputs['A'].default_value = (*rgb, 1)
    mix.inputs['B'].default_value = (rgb[0] * .93, rgb[1] * .955, rgb[2] * 1.02, 1)
    nt.links.new(lw.outputs['Facing'], mix.inputs['Factor'])
    nt.links.new(mix.outputs['Result'], b.inputs['Base Color'])
    b.inputs['Sheen Weight'].default_value = .0
    b.inputs['Specular IOR Level'].default_value = .55
    b.inputs['Metallic'].default_value = .10
    return m


def _emit(name, color, strength):
    m = bpy.data.materials.get(name)
    if m: return m
    m = _bsdf(name, color, .3)
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Emission Color'].default_value = (*color, 1); b.inputs['Emission Strength'].default_value = strength
    return m


def materials():
    return dict(
        paint=paint_material(),
        glass=_bsdf('Glass_Tinted', (.010, .012, .013), .015, 0., Coat_Weight=1., Coat_Roughness=.0),
        chrome=_bsdf('Metal_Brightwork', (.80, .79, .77), .10, 1.),
        dark_chrome=_bsdf('Metal_Dark', (.20, .20, .21), .16, 1.),
        gold=_bsdf('Metal_Champagne', (.83, .62, .36), .16, 1.),
        trim_black=_bsdf('Trim_Black', (.012, .012, .013), .16, 0., Coat_Weight=1.),
        void=_bsdf('Void', (.004, .004, .004), .9),
        lamp_black=_bsdf('Lamp_Housing', (.018, .019, .021), .22, .6),
        lamp_glass=_bsdf('Lamp_Glass', (1, 1, 1), .0, 0., Transmission_Weight=1., IOR=1.12),
        lens=_emit('Lamp_Lens', (.80, .90, 1.), 1.6),
        light_white=_emit('Light_White', (.86, .93, 1.), 7.),
        light_red=_emit('Light_Red', (1., .015, .010), 6.),
        red_glass=_bsdf('Lamp_Red_Glass', (.62, .012, .012), .0, 0., Transmission_Weight=.92, IOR=1.12, Coat_Weight=1.),
        lamp_red_dark=_bsdf('Lamp_Red_Housing', (.045, .004, .004), .25, .3),
        rubber=_bsdf('Rubber', (.014, .014, .015), .62),
        wheel=_bsdf('Wheel_Polished', (.62, .62, .62), .17, 1.),
        disc=_bsdf('Brake_Disc', (.30, .30, .30), .32, 1.),
        caliper=_bsdf('Caliper', (.055, .055, .058), .25, .2, Coat_Weight=1.),
        plate=_bsdf('Plate', (.70, .70, .68), .35),
        mirror=_bsdf('Mirror_Glass', (.85, .87, .88), .01, 1.),
    )


def srgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in c)


def library():
    """Blender versions of blender/materials/materials.json, shared with the website."""
    import json, os
    out = {}
    for k, d in json.load(open(os.path.join(os.path.dirname(__file__), '..', '..', 'materials', 'materials.json'))).items():
        if d.get('slot') == 'paint':
            m = paint_material(srgb(d['color'])); m = m if k == 'paint_body' else (bpy.data.materials.get(k) or m.copy())
            m.name = k; out[k] = m; continue
        extra = {}
        if d.get('coat'): extra['Coat_Weight'] = d['coat']
        if d.get('alpha', 1) < 1: extra['Alpha'] = d['alpha']
        m = _bsdf(k, srgb(d['color']), d['rough'], d['metal'], **extra)
        b = m.node_tree.nodes['Principled BSDF']
        if d.get('emit'):
            b.inputs['Emission Color'].default_value = (*srgb(d['emit']), 1); b.inputs['Emission Strength'].default_value = d['power']
        out[k] = m
    return out


def _textured():
    import json, os
    d = json.load(open(os.path.join(os.path.dirname(__file__), '..', '..', 'materials', 'materials.json')))
    return {k: v.get('tex') for k, v in d.items()}


TEXTURED = _textured()


def add_surfaces():
    """Give the library its grain: walnut from the picture the website uses, leather, carpet and fabric drawn by nodes.
    Called after the web export, so the exported files stay free of pictures."""
    import json, os
    here = os.path.dirname(os.path.abspath(__file__)); root = os.path.join(here, '..', '..', '..')
    for k, d in json.load(open(os.path.join(here, '..', '..', 'materials', 'materials.json'))).items():
        kind, m = d.get('tex'), bpy.data.materials.get(k)
        if not kind or not m: continue
        nt = m.node_tree; b = nt.nodes['Principled BSDF']; new = nt.nodes.new
        at = new('ShaderNodeTexCoord'); size = new('ShaderNodeMapping'); nt.links.new(at.outputs['Object'], size.inputs['Vector'])
        if kind == 'wood':
            img = bpy.data.images.load(os.path.join(root, 'public', 'textures', 'walnut.webp'), check_existing=True)
            if not img.packed_file: img.pack()              # the .blend then needs no other file
            px = np.array(img.pixels, np.float32).reshape(-1, 4)[:, :3]; mean = np.where(px <= .04045, px / 12.92, ((px + .055) / 1.055) ** 2.4).mean(0)
            nt.links.new(at.outputs['UV'], size.inputs['Vector']); size.inputs['Scale'].default_value = (4 / .62,) * 3    # 1 UV unit is 4 m
            t = new('ShaderNodeTexImage'); t.image = img; nt.links.new(size.outputs[0], t.inputs[0])
            mul = new('ShaderNodeVectorMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = [c / a for c, a in zip(srgb(d['color']), mean)]
            nt.links.new(t.outputs['Color'], mul.inputs[0]); nt.links.new(mul.outputs[0], b.inputs['Base Color'])
            height, strength, depth = t.outputs['Color'], .12, .0006
        else:
            scale, strength, depth = {'leather': (620, .22, .0005), 'carpet': (900, .7, .0025), 'fabric': (1500, .3, .0005)}[kind]
            t = new('ShaderNodeTexVoronoi' if kind == 'leather' else 'ShaderNodeTexNoise'); t.inputs['Scale'].default_value = scale; nt.links.new(size.outputs[0], t.inputs['Vector'])
            height = t.outputs[0]
        bump = new('ShaderNodeBump'); bump.inputs['Strength'].default_value, bump.inputs['Distance'].default_value = strength, depth
        nt.links.new(height, bump.inputs['Height']); nt.links.new(bump.outputs[0], b.inputs['Normal'])




def add_components(comps, mats, prefix=''):
    """Create one object per component, origin at its pivot, in the collection for its group."""
    from .registry import GROUPS
    import bmesh
    made = {}
    for c in comps:
        coll = bpy.data.collections.get(GROUPS[c.group][1]) or bpy.data.collections.new(GROUPS[c.group][1])
        if coll.name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(coll)
        slots, P, F, mi, sm, off = [], [], [], [], [], 0
        allP = np.concatenate([m.P for m, _, _ in c.parts])
        o0 = np.array(c.pivot if c.pivot is not None else (allP.min(0) + allP.max(0)) / 2, float)
        nrm = []
        for m, mat, ang in c.parts:
            for name in ([mat, 'void'] if m.M is not None else [mat]):
                if name not in slots: slots.append(name)
            base = slots.index(mat)
            P.append(m.P - o0); F += [tuple(i + off for i in f) for f in m.F]
            mi += [base if not (m.M and m.M[i]) else slots.index('void') for i in range(len(m.F))]
            # exact normals where the surface knows them, otherwise smooth within the given angle
            tmp = bpy.data.meshes.new('t'); tmp.from_pydata(m.P.tolist(), [], m.F); tmp.update()
            if m.N is not None: nrm.append(m.N[[i for f in m.F for i in f]])
            else:
                tmp.polygons.foreach_set('use_smooth', np.ones(len(tmp.polygons), bool))
                tmp.set_sharp_from_angle(angle=math.radians(ang if ang is not None else 30)); tmp.update()
                a = np.zeros(len(tmp.loops) * 3, np.float32); tmp.corner_normals.foreach_get('vector', a); nrm.append(a.reshape(-1, 3))
            bpy.data.meshes.remove(tmp); off += len(m.P)
        me = bpy.data.meshes.new(c.id); me.from_pydata(np.concatenate(P).tolist(), [], F); me.update()
        me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
        for s_ in slots: me.materials.append(mats[s_])
        me.polygons.foreach_set('material_index', mi)
        me.normals_split_custom_set(np.concatenate(nrm).tolist())
        if any(TEXTURED.get(s_) for s_ in slots):          # box-projected UVs at real scale: 1 UV unit = 4 m
            uv = me.uv_layers.new(name='UVMap'); allp = np.concatenate(P); data = np.full((len(me.loops), 2), .5)
            k = 0
            for f, poly in zip(F, me.polygons):
                n_ = np.abs(np.array(poly.normal)); ax = [(1, 2), (1, 0), (0, 2)]
                a_, b_ = ax[0] if n_[0] >= max(n_[1], n_[2]) else (ax[1] if n_[2] >= n_[1] else ax[2])
                for v in f: data[k] = allp[v][a_] / 4 + .5, allp[v][b_] / 4 + .5; k += 1
            uv.data.foreach_set('uv', data.ravel())
        o = bpy.data.objects.new(prefix + c.id, me); o.location = o0
        o['component_id'] = c.id; coll.objects.link(o); made[c.id] = o
    for c in comps:
        if c.parent and c.parent in made:
            o = made[c.id]; p = made[c.parent]; o.parent = p; o.location = o.location - p.location
    return made


def to_object(name, mesh, mat, coll, smooth=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(mesh.P.tolist(), [], mesh.F); me.update()
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    me.materials.append(mat)
    if mesh.M is not None:
        me.materials.append(materials()['void']); me.polygons.foreach_set('material_index', mesh.M)
    if mesh.N is not None: me.normals_split_custom_set_from_vertices(mesh.N.tolist())
    elif smooth: me.set_sharp_from_angle(angle=math.radians(smooth))
    o = bpy.data.objects.new(name, me); coll.objects.link(o)
    return o


def add_car(car, coll_name):
    root = bpy.data.collections.new(coll_name); bpy.context.scene.collection.children.link(root)
    M = materials(); subs = {}
    for n, (mesh, mat, group, smooth) in car.parts.items():
        if group not in subs:
            subs[group] = bpy.data.collections.new(f'{coll_name}_{group}'); root.children.link(subs[group])
        to_object(f'{coll_name}_{n}', mesh, M[mat], subs[group], smooth)
    def word(tag, text, size, at, mat, spacing, depth):
        p, n = at
        cu = bpy.data.curves.new(f'{coll_name}_{tag}', 'FONT')
        cu.body, cu.size, cu.extrude, cu.space_character = text, size, depth, spacing
        cu.align_x, cu.align_y, cu.bevel_depth, cu.resolution_u = 'CENTER', 'CENTER', .0003, 6
        cu.materials.append(M[mat])
        o = bpy.data.objects.new(cu.name, cu); root.objects.link(o)
        n = Vector(n).normalized(); up = (Vector((0, 0, 1)) - n * n.z).normalized(); r = up.cross(n)
        o.matrix_world = Matrix((r, up, n)).transposed().to_4x4()
        o.location = Vector(p) + n * depth
    word('badge_mathur', 'MATHUR', .050, car.word, 'dark_chrome', 1.9, .0022)
    word('plate_text', 'AURELIS', .066, car.plate_text, 'trim_black', 1.25, .0004)
    return root


def setup_render(w, h, samples):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    pr = bpy.context.preferences.addons['cycles'].preferences
    # best backend this computer has: OptiX on NVIDIA RTX, Metal on a Mac, otherwise the processor
    kind = 'NONE'
    for k in ('OPTIX', 'CUDA', 'HIP', 'METAL', 'ONEAPI'):
        try: pr.compute_device_type = k
        except TypeError: continue                        # not built into this copy of Blender
        pr.refresh_devices()
        if any(d.type == k for d in pr.devices): kind = k; break
    for d in pr.devices: d.use = d.type == kind
    sc.cycles.device, sc.cycles.samples, sc.cycles.use_denoising = 'GPU' if kind != 'NONE' else 'CPU', samples, True
    sc.cycles.denoiser = 'OPENIMAGEDENOISE'; sc.cycles.denoising_use_gpu = kind != 'NONE'
    print('RENDER', kind, [d.name for d in pr.devices if d.use], flush=True)
    sc.cycles.adaptive_threshold, sc.cycles.max_bounces = .02, 10
    sc.cycles.sample_clamp_indirect = 6
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.image_settings.file_format = 'PNG'
    sc.render.use_persistent_data = True


def studio(dark=True):
    """Seamless cove, large overhead softbox and long side strips to draw the body lines."""
    sc = bpy.context.scene
    coll = bpy.data.collections.new('Studio'); sc.collection.children.link(coll)
    # cove revolved round the car so every camera sees a clean horizon
    seg, V, F = 96, [], []
    ring = [(0.01, 0)] + [(9 + 5 * math.sin(a), 5 - 5 * math.cos(a)) for a in np.linspace(0, math.pi / 2, 24)] + [(14, 14)]
    for i in range(seg):
        a = 2 * math.pi * i / seg
        V += [(r * math.cos(a), r * math.sin(a), z) for r, z in ring]
    k = len(ring)
    F = [(i * k + j, i * k + j + 1, ((i + 1) % seg) * k + j + 1, ((i + 1) % seg) * k + j) for i in range(seg) for j in range(k - 1)]
    me = bpy.data.meshes.new('Cove'); me.from_pydata(V, [], F); me.update()
    me.polygons.foreach_set('use_smooth', np.ones(len(F), bool))
    m = _bsdf('Studio_Cove', (.020, .018, .016) if dark else (.62, .62, .61), .24 if dark else .5)
    if dark and 'glow' not in m.node_tree.nodes:          # warm glow above a sharp horizon, fading to dark
        nt = m.node_tree
        geo = nt.nodes.new('ShaderNodeNewGeometry'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
        div = nt.nodes.new('ShaderNodeMath'); div.operation = 'DIVIDE'; div.inputs[1].default_value = 8.
        ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.name = 'glow'
        el = ramp.color_ramp.elements
        el[0].position, el[0].color = .004, (0, 0, 0, 1)
        el[1].position, el[1].color = 1., (.004, .006, .008, 1)
        for pos, c in ((.008, (.42, .33, .245)), (.12, (.27, .212, .160)), (.34, (.085, .070, .056)), (.62, (.016, .016, .016))):
            e = el.new(pos); e.color = (*c, 1)
        nt.links.new(geo.outputs['Position'], sep.inputs[0]); nt.links.new(sep.outputs['Z'], div.inputs[0])
        nt.links.new(div.outputs[0], ramp.inputs[0])
        b = nt.nodes['Principled BSDF']
        nt.links.new(ramp.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 1.
    me.materials.append(m)
    coll.objects.link(bpy.data.objects.new('Cove', me))

    def panel(name, loc, tgt, sx, sy, strength, color=(1, 1, 1), edge=.35):
        """A light panel whose brightness fades to nothing at its edges, so reflections stay soft."""
        m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
        tc, sep = nt.nodes.new('ShaderNodeTexCoord'), nt.nodes.new('ShaderNodeSeparateXYZ')
        nt.links.new(tc.outputs['Generated'], sep.inputs[0])
        outs = []
        for ax in ('X', 'Y'):                              # distance from the nearer edge, eased
            pp = nt.nodes.new('ShaderNodeMath'); pp.operation = 'PINGPONG'; pp.inputs[1].default_value = .5
            mr = nt.nodes.new('ShaderNodeMapRange'); mr.interpolation_type = 'SMOOTHERSTEP'; mr.inputs['From Max'].default_value = edge
            nt.links.new(sep.outputs[ax], pp.inputs[0]); nt.links.new(pp.outputs[0], mr.inputs['Value']); outs.append(mr.outputs[0])
        mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = 1
        nt.links.new(outs[0], mul.inputs[0]); nt.links.new(outs[1], mul.inputs[1])
        st = nt.nodes.new('ShaderNodeMath'); st.operation = 'MULTIPLY'; st.inputs[1].default_value = strength
        nt.links.new(mul.outputs[0], st.inputs[0])
        em, out = nt.nodes.new('ShaderNodeEmission'), nt.nodes.new('ShaderNodeOutputMaterial')
        em.inputs['Color'].default_value = (*color, 1)
        nt.links.new(st.outputs[0], em.inputs['Strength']); nt.links.new(em.outputs[0], out.inputs[0])
        me = bpy.data.meshes.new(name)
        me.from_pydata([(-sx / 2, -sy / 2, 0), (sx / 2, -sy / 2, 0), (sx / 2, sy / 2, 0), (-sx / 2, sy / 2, 0)], [], [(0, 1, 2, 3)])
        me.materials.append(m)
        o = bpy.data.objects.new(name, me); o.location = loc
        o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        o.visible_camera = o.visible_shadow = False
        coll.objects.link(o); return o
    k = 1. if dark else .6
    panel('Softbox_Top', (-.1, 0, 5.0), (-.1, 0, 0), 7.6, 3.0, 13 * k, edge=.42).rotation_euler = (math.pi, 0, 0)
    panel('Strip_Left', (.2, 7.0, 3.0), (0, 0, .7), 9.0, 1.3, 8 * k, (1, .985, .965), .5)
    panel('Strip_Right', (.2, -7.0, 3.0), (0, 0, .7), 9.0, 1.3, 7 * k, (1, .985, .965), .5)
    panel('Key_Front', (8.0, 2.6, 2.6), (1.5, 0, .5), 4.0, 1.6, 7 * k, edge=.5)
    panel('Card_Front', (8.5, -1.5, 1.1), (2.3, 0, .6), 5.0, 1.0, 5.5 * k, edge=.5)
    panel('Key_Rear', (-8.0, 2.6, 2.6), (-1.5, 0, .6), 4.0, 1.6, 7 * k, edge=.5)
    w = bpy.data.worlds.new('Studio'); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (.020, .018, .016, 1) if dark else (.8, .8, .8, 1)
    bg.inputs['Strength'].default_value = .8 if dark else .5


def camera(loc, tgt, lens):
    sc = bpy.context.scene
    if not sc.camera:
        sc.camera = bpy.data.objects.new('Camera', bpy.data.cameras.new('Camera')); sc.collection.objects.link(sc.camera)
    c = sc.camera; c.location = loc; c.data.lens = lens
    c.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return c


VIEWS = dict(
    front34=((6.6, 3.9, 1.35), (.30, .05, .66), 58), side=((0, 11.5, 1.15), (-.13, 0, .72), 72),
    rear34=((-6.7, 3.9, 1.55), (-.35, .05, .70), 58), front=((9.5, 0, 1.05), (0, 0, .72), 95),
    rear=((-9.5, 0, 1.2), (0, 0, .75), 95), tail=((-4.9, 1.5, 1.05), (-2.2, .15, .62), 52), top=((0, .01, 13), (0, 0, 0), 70),
    face=((4.6, 1.5, .95), (2.0, .25, .62), 60),
)


def render(view, path):
    camera(*VIEWS[view]); sc = bpy.context.scene
    quiet(sc); sc.render.filepath = path; bpy.ops.render.render(write_still=True)


def quiet(sc):
    """Keep folder names, dates and computer details out of the saved pictures."""
    for k in dir(sc.render):
        if k.startswith('use_stamp_'): setattr(sc.render, k, False)
