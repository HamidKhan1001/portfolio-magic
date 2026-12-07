"""Builds the portfolio's 3D models in Blender and exports GLB files.
Run:  /Applications/Blender.app/Contents/MacOS/Blender -b -P tools/build_models.py -- [camera laptop football cricket bat] [--preview DIR]
Convention: model front faces -Y in Blender (=> +Z in glTF)."""
import bpy, bmesh, math, sys, os, random
from mathutils import Matrix, Vector, Euler

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'assets', 'models')
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
PREVIEW = None
if '--preview' in argv:
    i = argv.index('--preview'); PREVIEW = argv[i + 1]; del argv[i:i + 2]
WHICH = argv or ['camera', 'laptop', 'football', 'cricket', 'pool', 'gaming', 'bat']

# ---------------------------------------------------------------- helpers
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def mat(name, color, metal=0.0, rough=0.5, coat=0.0, emit=None, emit_s=0.0, trans=0.0, ior=1.45, image=None, coat_rough=0.05):
    m = bpy.data.materials.new(name); m.use_nodes = True
    n = m.node_tree.nodes; b = n['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Metallic'].default_value = metal
    b.inputs['Roughness'].default_value = rough
    b.inputs['IOR'].default_value = ior
    if coat: b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = coat_rough
    if trans: b.inputs['Transmission Weight'].default_value = trans
    if emit: b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = emit_s
    if image:
        t = n.new('ShaderNodeTexImage'); t.image = image
        m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
    return m

def M(loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    return Matrix.Translation(loc) @ Euler(rot).to_matrix().to_4x4() @ Matrix.Diagonal((*scale, 1))

class B:
    """Merged-geometry builder: many primitives -> one object with one material."""
    def __init__(self, name, material, bevel=0.0015, seg=3, smooth=True, wn=True):
        self.name, self.mat, self.bevel, self.seg, self.smooth, self.wn = name, material, bevel, seg, smooth, wn
        self.bm = bmesh.new()
    def cube(self, size, loc=(0, 0, 0), rot=(0, 0, 0)):
        r = bmesh.ops.create_cube(self.bm, size=1.0, matrix=M(loc, rot, size)); return r
    def cyl(self, r1, r2, depth, loc=(0, 0, 0), rot=(0, 0, 0), segs=48, caps=True):
        return bmesh.ops.create_cone(self.bm, cap_ends=caps, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=depth, matrix=M(loc, rot))
    def sphere(self, r, loc=(0, 0, 0), scale=(1, 1, 1), u=32, v=20):
        return bmesh.ops.create_uvsphere(self.bm, u_segments=u, v_segments=v, radius=r, matrix=M(loc, (0, 0, 0), scale))
    def torus(self, R, r, loc=(0, 0, 0), rot=(0, 0, 0), RS=64, rs=12):
        bm = self.bm; me = bpy.data.meshes.new('t')
        verts = []; faces = []
        for i in range(RS):
            a = i / RS * math.tau
            for j in range(rs):
                b = j / rs * math.tau
                verts.append(Vector(((R + r * math.cos(b)) * math.cos(a), (R + r * math.cos(b)) * math.sin(a), r * math.sin(b))))
        vs = [bm.verts.new(M(loc, rot) @ v) for v in verts]
        for i in range(RS):
            for j in range(rs):
                bm.faces.new((vs[i * rs + j], vs[((i + 1) % RS) * rs + j], vs[((i + 1) % RS) * rs + (j + 1) % rs], vs[i * rs + (j + 1) % rs]))
    def build(self, parent=None, subsurf=0):
        me = bpy.data.meshes.new(self.name); bm = self.bm
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me); bm.free()
        for p in me.polygons: p.use_smooth = self.smooth
        me.materials.append(self.mat)
        ob = bpy.data.objects.new(self.name, me); bpy.context.collection.objects.link(ob)
        if self.bevel:
            md = ob.modifiers.new('bevel', 'BEVEL'); md.width = self.bevel; md.segments = self.seg; md.limit_method = 'ANGLE'; md.angle_limit = math.radians(32)
        if subsurf:
            md = ob.modifiers.new('sub', 'SUBSURF'); md.levels = subsurf; md.render_levels = subsurf
        if self.wn and self.smooth:
            md = ob.modifiers.new('wn', 'WEIGHTED_NORMAL'); md.keep_sharp = True
        if parent: ob.parent = parent
        return ob

def obj_from_bm(name, bm, materials, smooth=True, subsurf=0, solid=0, loc=(0, 0, 0), rot=(0, 0, 0)):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = smooth
    for m in materials: me.materials.append(m)
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    ob.location = loc; ob.rotation_euler = rot
    if solid:
        md = ob.modifiers.new('solid', 'SOLIDIFY'); md.thickness = solid; md.offset = 0
    if subsurf:
        md = ob.modifiers.new('sub', 'SUBSURF'); md.levels = subsurf; md.render_levels = subsurf
    return ob

def smoothstep(a, b, x):
    t = min(1, max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t)

def mat_info(m):
    b = m.node_tree.nodes['Principled BSDF']; g = lambda k: b.inputs[k].default_value
    info = {'color': [round(c, 4) for c in g('Base Color')[:3]], 'metal': g('Metallic'), 'rough': g('Roughness'),
            'coat': g('Coat Weight'), 'coatRough': g('Coat Roughness'), 'emit': [round(c, 4) for c in g('Emission Color')[:3]],
            'emitS': g('Emission Strength'), 'ior': g('IOR')}
    for n in m.node_tree.nodes:
        if n.type == 'TEX_IMAGE' and n.image:
            os.makedirs(os.path.join(OUT, 'tex'), exist_ok=True)
            fn = n.image.name + '.jpg'; n.image.filepath_raw = os.path.join(OUT, 'tex', fn); n.image.file_format = 'JPEG'; n.image.save()
            info['map'] = 'tex/' + fn
    return info

def export(name):
    """Dependency-free exporter (Blender's glTF exporter needs numpy, unusable here).
    Writes NAME.bin (float32 pos/normal/uv + uint32 indices) and NAME.json (parts + PBR materials). Y-up, front = +Z."""
    import json, struct
    from array import array
    os.makedirs(OUT, exist_ok=True)
    dg = bpy.context.evaluated_depsgraph_get()
    pos, nor, uvs, idx = array('f'), array('f'), array('f'), array('I')
    parts, mats = [], {}
    def yup(v): return (v.x, v.z, -v.y)
    for ob in bpy.context.scene.objects:
        if ob.type != 'MESH': continue
        eo = ob.evaluated_get(dg); me = eo.to_mesh()
        me.calc_loop_triangles()
        mw = eo.matrix_world; nm = mw.to_3x3().inverted_safe().transposed()
        uvl = me.uv_layers[0].data if len(me.uv_layers) else None
        cn = me.corner_normals
        groups = {}
        for t in me.loop_triangles: groups.setdefault(t.material_index, []).append(t)
        for mi, tris in groups.items():
            m = me.materials[mi] if mi < len(me.materials) and me.materials[mi] else None
            if m and m.name not in mats: mats[m.name] = mat_info(m)
            start = len(idx); base = len(pos) // 3; cache = {}; verts = 0
            for t in tris:
                for l in t.loops:
                    v = me.vertices[me.loops[l].vertex_index].co
                    p = yup(mw @ v); n = yup((nm @ cn[l].vector).normalized())
                    uv = tuple(uvl[l].uv) if uvl else (0.0, 0.0)
                    key = (round(p[0], 5), round(p[1], 5), round(p[2], 5), round(n[0], 3), round(n[1], 3), round(n[2], 3), round(uv[0], 4), round(uv[1], 4))
                    i = cache.get(key)
                    if i is None:
                        i = cache[key] = verts; verts += 1
                        pos.extend(p); nor.extend(n); uvs.extend(uv)
                    idx.append(base + i)
            parts.append({'name': ob.name, 'material': m.name if m else None, 'start': start, 'count': len(idx) - start, 'pivot': [round(c, 4) for c in yup(ob.matrix_world.translation)]})
        eo.to_mesh_clear()
    with open(os.path.join(OUT, name + '.bin'), 'wb') as f:
        counts = {'pos': len(pos), 'nor': len(nor), 'uv': len(uvs), 'idx': len(idx)}
        for a in (pos, nor, uvs, idx): f.write(a.tobytes())
    json.dump({'counts': counts, 'parts': parts, 'materials': mats}, open(os.path.join(OUT, name + '.json'), 'w'), separators=(',', ':'))
    xs = [pos[i] for i in range(0, len(pos), 3)]; ys = [pos[i] for i in range(1, len(pos), 3)]; zs = [pos[i] for i in range(2, len(pos), 3)]
    print('EXPORTED', name, 'verts', len(pos) // 3, 'tris', len(idx) // 3, 'KB', round(os.path.getsize(os.path.join(OUT, name + '.bin')) / 1024),
          'bbox', [round(min(a), 3) for a in (xs, ys, zs)], [round(max(a), 3) for a in (xs, ys, zs)])
    if PREVIEW:
        render(name)
        if name == 'bat': render(name, '_top', (.2, -.4, 1), 2.4)

def render(name, tag='', view=(.55, -1, .35), zoom=2.6, focus=None):
    os.makedirs(PREVIEW, exist_ok=True)
    sc = bpy.context.scene
    for o in [o for o in sc.objects if o.type in ('CAMERA', 'LIGHT', 'EMPTY')]: bpy.data.objects.remove(o)
    pts = [ob.matrix_world @ Vector(c) for ob in sc.objects if ob.type == 'MESH' for c in ob.bound_box]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))); mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    c = (mn + mx) / 2; rad = (mx - mn).length / 2
    if focus: c = Vector(focus[:3]); rad = focus[3]
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam)
    cam.location = c + Vector(view).normalized() * rad * zoom
    tgt = bpy.data.objects.new('t', None); tgt.location = c; sc.collection.objects.link(tgt)
    tc = cam.constraints.new('TRACK_TO'); tc.target = tgt; tc.track_axis = 'TRACK_NEGATIVE_Z'; tc.up_axis = 'UP_Y'
    sc.camera = cam
    w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.04, .045, .06, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 1.2; sc.world = w
    for loc, col, e in [((3, -4, 4), (1, .9, .8), 900), ((-4, -2, 2), (.5, .7, 1), 500), ((0, 4, 3), (1, .4, .25), 600)]:
        l = bpy.data.lights.new('l', 'AREA'); l.energy = e * rad * rad * 1.6; l.color = col; l.size = rad * 2
        lo = bpy.data.objects.new('l', l); lo.location = c + Vector(loc) * rad; sc.collection.objects.link(lo)
        lc = lo.constraints.new('TRACK_TO'); lc.target = tgt; lc.track_axis = 'TRACK_NEGATIVE_Z'; lc.up_axis = 'UP_Y'
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 40; sc.cycles.use_denoising = False
    sc.render.resolution_x, sc.render.resolution_y = 720, 540
    sc.render.filepath = os.path.join(PREVIEW, name + tag + '.png'); bpy.ops.render.render(write_still=True)

# ---------------------------------------------------------------- CAMERA
def build_camera():
    reset()
    rubber = mat('rubber', (.02, .02, .022), rough=.62, coat=.1, coat_rough=.4)
    leather = mat('grip', (.015, .015, .016), rough=.85)
    alu = mat('alu', (.75, .76, .78), metal=1, rough=.28)
    red = mat('red_ring', (.8, .05, .03), rough=.3, coat=.6)
    glass = mat('lens_glass', (.02, .035, .09), rough=.02, coat=1, metal=.2, ior=1.6)
    glass2 = mat('lens_coat', (.12, .02, .18), rough=.05, metal=.6, coat=1)
    lcd = mat('lcd', (.005, .006, .008), rough=.08, coat=1)
    white = mat('print', (.9, .9, .9), rough=.5)

    body = B('body', rubber, .004, 4)
    body.cube((.146, .074, .098), (0, 0, 0))
    body.cube((.052, .06, .03), (-.0, 0, .06))                                   # prism hump base
    body.cube((.036, .046, .028), (0, .012, .074), (.0, .0, 0))                    # prism top
    body.cube((.05, .026, .012), (0, .035, .088))                                 # viewfinder eyecup block
    body.cyl(.017, .017, .014, (.042, 0, .055), segs=40)                          # mode dial base
    body.cube((.03, .018, .008), (-.045, -.005, .052))                           # top LCD frame
    body.build()
    grip = B('grip', leather, .005, 4)
    grip.cube((.044, .068, .1), (-.0615, -.004, -.0), (0, 0, 0))
    grip.cube((.02, .04, .04), (-.078, -.01, .0))
    grip.build()
    trim = B('trim', alu, .0012, 3)
    trim.cyl(.0335, .0335, .009, (0, -.0415, 0), (math.pi / 2, 0, 0), 64)       # lens mount
    trim.cyl(.015, .015, .005, (.042, 0, .0635), segs=40)                        # dial cap
    trim.cube((.022, .014, .004), (0, .012, .0895))                                # hot shoe plate
    trim.cyl(.008, .008, .006, (-.052, -.003, .052), segs=24)                      # shutter button
    trim.cyl(.011, .011, .004, (-.052, -.003, .0485), segs=32)                   # shutter collar
    trim.cyl(.007, .007, .005, (.062, .018, .052), segs=24)                        # power switch
    for sx in (-1, 1): trim.torus(.0045, .0013, (sx * .0745, -.01, .03), (0, math.pi / 2, 0), 24, 8)  # strap lugs
    trim.build()
    # lens
    lens = B('lens_barrel', rubber, .0015, 3)
    lens.cyl(.0385, .0385, .052, (0, -.072, 0), (math.pi / 2, 0, 0), 72)
    lens.cyl(.0325, .0325, .03, (0, -.112, 0), (math.pi / 2, 0, 0), 72)
    lens.build()
    ribs = B('focus_ring', rubber, .0007, 2)
    n = 72
    ribs.cyl(.0415, .0415, .028, (0, -.0885, 0), (math.pi / 2, 0, 0), 72)
    for i in range(n):
        a = i / n * math.tau
        ribs.cube((.0016, .026, .0023), (math.cos(a) * .0418, -.0885, math.sin(a) * .0418), (0, 0, 0))
        ribs.bm.verts.ensure_lookup_table()
    # rotate each rib to face outward (cube was axis aligned: rebuild with rotation instead)
    ribs.bm.clear()
    ribs.cyl(.0415, .0415, .028, (0, -.0885, 0), (math.pi / 2, 0, 0), 72)
    for i in range(n):
        a = i / n * math.tau
        ribs.cube((.0017, .027, .0024), (math.cos(a) * .0419, -.0885, math.sin(a) * .0419), (0, a + math.pi / 2, 0))
    ribs.build()
    rings = B('lens_trim', alu, .0006, 2)
    rings.cyl(.0345, .0345, .003, (0, -.1255, 0), (math.pi / 2, 0, 0), 72)
    rings.build()
    rr = B('lens_red', red, .0004, 2)
    rr.cyl(.0368, .0368, .0028, (0, -.1225, 0), (math.pi / 2, 0, 0), 72)
    rr.build()
    # glass: dished front element + inner coated elements
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=32, radius=.031, matrix=M((0, -.125, 0), (math.pi / 2, 0, 0), (1, 1, .38)))
    obj_from_bm('lens_front', bm, [glass], True)
    bm = bmesh.new()
    for k, (r, d) in enumerate([(.026, -.118), (.021, -.113), (.015, -.108)]):
        bmesh.ops.create_cone(bm, cap_ends=True, segments=48, radius1=r, radius2=r * .94, depth=.002, matrix=M((0, d, 0), (math.pi / 2, 0, 0)))
    obj_from_bm('lens_inner', bm, [glass2], True)
    # back: screen and eyecup rubber
    back = B('back_screen', lcd, .0008, 2)
    back.cube((.092, .003, .056), (-.006, .0375, -.004))
    back.cube((.032, .004, .008), (-.045, -.005, .0525))
    back.build()
    btn = B('back_buttons', alu, .0006, 2)
    for i in range(5): btn.cyl(.0035, .0035, .002, (.052, .0385, -.032 + i * .0105), (math.pi / 2, 0, 0), 20)
    btn.cyl(.012, .012, .002, (.04, .0385, -.02), (math.pi / 2, 0, 0), 32)
    btn.build()
    # tiny print: white brand strip on the lens barrel
    pr = B('lens_marks', white, .0002, 1)
    for i in range(4): pr.cube((.0036, .0006, .0026), (.0, -.0725, .0388), (0, 0, 0)); pr.bm.verts.ensure_lookup_table()
    pr.bm.clear()
    pr.cube((.012, .0009, .0016), (.0, -.098, .0386)); pr.cube((.006, .0009, .0016), (.02, -.098, .0338)); pr.cube((.006, .0009, .0016), (-.02, -.098, .0338))
    pr.build()
    export('camera')

# ---------------------------------------------------------------- LAPTOP
def build_laptop():
    reset()
    alu = mat('alu_body', (.46, .47, .5), metal=1, rough=.32)
    dark = mat('keys', (.012, .012, .014), rough=.45, coat=.2)
    well = mat('key_well', (.02, .02, .022), rough=.6)
    pad = mat('trackpad', (.38, .39, .42), metal=1, rough=.2, coat=.3)
    scr = mat('SCREEN', (0, 0, 0), rough=.1, emit=(1, 1, 1), emit_s=1.0)
    bezel = mat('bezel', (.004, .004, .005), rough=.2, coat=.4)
    logo = mat('logo', (.9, .9, .92), rough=.2, emit=(1, 1, 1), emit_s=2.0)
    W, D, T = .31, .215, .0145
    base = B('base', alu, .0025, 5); base.cube((W, D, T), (0, 0, T / 2)); base.build()
    wl = B('key_well', well, .0006, 2); wl.cube((.285, .098, .001), (0, .026, T + .0002)); wl.build()
    ks = B('keys', dark, .0012, 3)
    cols = 14
    kw = .0188
    y0 = .067
    for r in range(6):
        for c in range(cols):
            w = kw
            x = -(cols - 1) * (kw + .0012) / 2 + c * (kw + .0012)
            if r == 0: ks.cube((w, .0105, .003), (x, y0 + .0035 - 0 * r, T + .0017))
            else: ks.cube((w, .0165, .0034), (x, y0 - .0225 - (r - 1) * .0195, T + .0018))
    ks.cube((.095, .0165, .0034), (0, y0 - .0225 - 5 * .0195 + .0, T + .0018))   # spacebar overlays last row
    ks.build()
    tp = B('trackpad', pad, .0015, 3); tp.cube((.118, .078, .0008), (0, -.068, T + .0003)); tp.build()
    # lid, hinge at back edge
    hinge_y, hinge_z = D / 2 - .004, T + .002
    lid = B('lid', alu, .0022, 5); lid.cube((W, D - .002, .0062), (0, -(D - .002) / 2, .0031)); lid.build()
    lidob = bpy.data.objects['lid']
    bz = B('bezel', bezel, .0004, 2); bz.cube((W - .012, D - .014, .0006), (0, -(D - .002) / 2 - .001, -.0001)); bz.build()
    bzob = bpy.data.objects['bezel']
    # screen plane with UVs, facing -Z in lid-local space (inner face)
    sw, sh = W - .02, D - .028
    bm = bmesh.new(); uv = bm.loops.layers.uv.new()
    zz = -.0014
    v = [bm.verts.new((-sw / 2, -.004, zz)), bm.verts.new((sw / 2, -.004, zz)), bm.verts.new((sw / 2, -.004 - sh, zz)), bm.verts.new((-sw / 2, -.004 - sh, zz))]
    f = bm.faces.new((v[0], v[1], v[2], v[3]))  # normal -Z (toward the viewer when the lid is open)
    for l, (u, w_) in zip(f.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]): l[uv].uv = (u, w_)
    scrob = obj_from_bm('screen', bm, [scr], False)
    # back logo
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=48, radius1=.0105, radius2=.0105, depth=.0004, matrix=M((0, -(D) / 2, .0064)))
    lg = obj_from_bm('logo', bm, [logo], True)
    # hinge barrel
    hb = B('hinge', mat('hinge_m', (.2, .2, .22), metal=1, rough=.4), .0004, 2); hb.cyl(.0035, .0035, W * .8, (0, 0, 0), (0, math.pi / 2, 0), 24); hb.build()
    hg = bpy.data.objects['hinge']; hg.location = (0, hinge_y, hinge_z)
    for ob in (lidob, bzob, scrob, lg):
        ob.parent = None
    pivot = bpy.data.objects.new('lid_pivot', None); bpy.context.collection.objects.link(pivot)
    pivot.location = (0, hinge_y, hinge_z); pivot.rotation_euler = (math.radians(-107), 0, 0)
    for ob in (lidob, bzob, scrob, lg): ob.parent = pivot
    bpy.context.view_layer.update()
    export('laptop')

# ---------------------------------------------------------------- FOOTBALL
def build_football():
    reset()
    white = mat('leather_white', (.93, .93, .91), rough=.38, coat=.6, coat_rough=.15)
    black = mat('leather_black', (.015, .015, .018), rough=.38, coat=.6, coat_rough=.15)
    seam = mat('seam', (.12, .12, .13), rough=.7)
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
    bmesh.ops.bevel(bm, geom=list(bm.verts), offset=33.3333, offset_type='PERCENT', affect='VERTICES', segments=1, profile=.5)
    pent = [f for f in bm.faces if len(f.verts) == 5]; hexa = [f for f in bm.faces if len(f.verts) == 6]
    for f in pent: f.material_index = 1
    for f in hexa: f.material_index = 0
    # panel grooves: inset each panel, push the border inward so seams read as channels
    bmesh.ops.inset_individual(bm, faces=list(bm.faces), thickness=.035, depth=-.018, use_even_offset=True)
    for f in bm.faces: f.smooth = True
    ob = obj_from_bm('football', bm, [white, black], True)
    c = ob.modifiers.new('sub', 'SUBSURF'); c.levels = 3; c.render_levels = 3
    ca = ob.modifiers.new('sphere', 'CAST'); ca.cast_type = 'SPHERE'; ca.factor = .9
    ob.scale = (.11, .11, .11)
    bpy.context.view_layer.objects.active = ob; ob.select_set(True); bpy.ops.object.transform_apply(scale=True)
    export('football')

# ---------------------------------------------------------------- CRICKET
def grain_image(name, base, var, seed=3, size=256, streak=True):
    rnd = random.Random(seed)
    # low-frequency noise per column + row (cheap wood grain), pure python (bundled numpy is unusable on old macOS)
    col = [rnd.random() for _ in range(size)]; row = [rnd.random() for _ in range(size)]
    sm = lambda a: [sum(a[(i + k) % size] for k in range(-4, 5)) / 9 for i in range(size)]
    col, row = sm(sm(col)), sm(sm(row))
    px = []
    for y in range(size):
        for x in range(size):
            low = col[x] * .6 + row[y] * .4
            lines = .5 + .5 * math.sin(x / size * 260 + low * 9 + row[y] * 3)
            v = (lines * .6 + low * .4 - .5) * var + (rnd.random() - .5) * .04
            px += [min(1, max(0, base[0] + v)), min(1, max(0, base[1] + v)), min(1, max(0, base[2] + v)), 1.0]
    img = bpy.data.images.new(name, size, size)
    img.pixels.foreach_set(px); img.pack(); return img

def planar_uv(bm, fx, fy):
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        for l in f.loops: l[uv].uv = fx(l.vert.co), fy(l.vert.co)

def build_cricket():
    reset()
    leather = mat('ball_leather', (.5, .02, .03), rough=.4, coat=.7, coat_rough=.12)
    stitch = mat('ball_stitch', (.85, .8, .7), rough=.8)
    willow = mat('willow', (1, 1, 1), rough=.55, coat=.25, coat_rough=.3, image=grain_image('willow_grain', (.82, .64, .42), .22))
    handle = mat('cane_handle', (.6, .45, .28), rough=.7, image=grain_image('cane', (.62, .44, .26), .18, seed=9))
    rubber = mat('grip_rubber', (.02, .35, .12), rough=.8)
    tape = mat('tape', (.9, .9, .88), rough=.6)
    # ball (r=35.5mm) with raised seam along the equator and stitches
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=96, v_segments=48, radius=.0355)
    ball = obj_from_bm('ball', bm, [leather], True)
    seamb = B('ball_seam', stitch, 0, 1, True, False)
    seamb.torus(.0356, .0014, (0, 0, 0), (0, 0, 0), 128, 8)
    seamb.torus(.0356, .0010, (0, 0, .0030), (0, 0, 0), 128, 8); seamb.torus(.0356, .0010, (0, 0, -.0030), (0, 0, 0), 128, 8)
    seamb.build()
    st = B('ball_stitches', stitch, 0, 1, True, False)
    for side in (-1, 1):
        for i in range(60):
            a = i / 60 * math.tau
            st.cube((.0007, .0035, .0007), (math.cos(a) * .0357, math.sin(a) * .0357, side * .0044), (side * .55, 0, a))
    st.build()
    # bat (length .85, blade .108 wide) — modelled lying along Z, front face toward -Y
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(.108, .052, .56), verts=bm.verts)
    bmesh.ops.subdivide_edges(bm, edges=list(bm.edges), cuts=14, use_grid_fill=True)
    for v in bm.verts:
        z = v.co.z / .56 + .5       # 0 toe .. 1 shoulder
        x = v.co.x / .108           # -.5..5
        back = v.co.y > 0
        # taper blade toward the shoulder, rounded toe
        half = .054 * (1 - .46 * smoothstep(.72, 1.0, z)) * (1 - .5 * smoothstep(.0, .06, 0) )
        v.co.x = x * 2 * half
        if back:
            ridge = .036 * (1 - (abs(x) * 2) ** 2.2) * (1 - .35 * smoothstep(.0, .3, 1 - z)) + .012
            v.co.y = .0 + max(.006, ridge * (1 - .55 * smoothstep(.85, 1, z)))
        else:
            v.co.y = -.0045 * (1 - (abs(x) * 2) ** 3)                # slight face curve
        v.co.z += .0
        if z < .045: v.co.z = -.28 + (v.co.z + .28) * .6 if False else v.co.z
    planar_uv(bm, lambda c: c.x / .108 + .5, lambda c: c.z / .56 + .5)
    blade = obj_from_bm('bat_blade', bm, [willow], True, subsurf=1)
    bv = blade.modifiers.new('bev', 'BEVEL'); bv.width = .0016; bv.segments = 2; bv.limit_method = 'ANGLE'; bv.angle_limit = math.radians(40)
    # splice (V) and handle with grip
    h = B('bat_handle', handle, .0008, 2)
    h.cyl(.0155, .0125, .12, (0, 0, .36), segs=40)
    h.cyl(.0125, .0125, .26, (0, 0, .53), segs=40)
    h.cube((.034, .04, .07), (0, 0, .31), (0, 0, 0))
    h.build()
    g = B('bat_grip', rubber, .0006, 2)
    g.cyl(.0143, .0143, .24, (0, 0, .54), segs=48)
    for i in range(16): g.torus(.0143, .0016, (0, 0, .43 + i * .0115), (0, 0, 0), 40, 6)
    g.cyl(.0165, .0165, .012, (0, 0, .66), segs=40)
    g.build()
    t = B('bat_tape', tape, .0003, 1); t.torus(.0127, .0014, (0, 0, .405), (0, 0, 0), 40, 8); t.build()
    # lay the bat beside the ball
    for ob in bpy.data.objects:
        if ob.name.startswith('bat_'):
            ob.location.x += .0
    export('cricket')

# ---------------------------------------------------------------- BAT
def bone(b, p0, p1, r0, r1, segs=10):
    p0, p1 = Vector(p0), Vector(p1); d = p1 - p0
    rot = d.to_track_quat('Z', 'Y').to_euler()
    b.cyl(r0, r1, d.length, tuple((p0 + p1) / 2), tuple(rot), segs)

def build_bat():
    reset()
    fur = mat('fur', (.05, .035, .03), rough=.92)
    furlite = mat('fur_belly', (.11, .08, .06), rough=.95)
    skin = mat('wing_membrane', (.05, .022, .035), rough=.55, coat=.25, coat_rough=.35)
    bonem = mat('wing_bone', (.035, .022, .02), rough=.5, coat=.3)
    eyem = mat('eyes', (1, .05, .02), rough=.2, emit=(1, .08, .02), emit_s=9.0)
    tooth = mat('fangs', (.95, .93, .85), rough=.3, coat=.5)
    earin = mat('ear_inner', (.5, .13, .2), rough=.7)
    # ---- body: furry ellipsoid, front = -Y
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=40, radius=1)
    for v in bm.verts:
        x, y, z = v.co
        x *= .05; y *= .085; z *= .048
        if y > 0: x *= 1 - .35 * (y / .085); z *= 1 - .3 * (y / .085)        # tapered hips
        if z < 0: z *= .85
        fur_n = .0016 * math.sin(x * 400 + y * 260) * math.sin(z * 330 - y * 190)
        v.co = (x + fur_n, y, z + fur_n)
    for f in bm.faces: f.smooth = True
    obj_from_bm('body', bm, [fur], True, subsurf=1)
    # chest fur ruff
    ch = B('chest_ruff', furlite, 0, 1, True, False)
    ch.sphere(.034, (0, -.05, -.008), (1.15, 1.2, .85), 32, 20); ch.build()
    # ---- head
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=40, radius=1)
    for v in bm.verts:
        x, y, z = v.co
        x *= .031; y *= .034; z *= .029
        if y < 0:                                       # snout pushes forward & narrows
            k = -y / .034
            y -= .014 * k * k; x *= 1 - .38 * k; z *= 1 - .22 * k
        v.co = (x, y, z)
    for f in bm.faces: f.smooth = True
    head = obj_from_bm('head', bm, [fur], True, subsurf=1, loc=(0, -.106, .012))
    # nose, eyes, fangs, ears
    nb = B('nose', blk if False else bonem, .0006, 2); nb.sphere(.0075, (0, -.147, .011), (1.3, .8, .8), 20, 12); nb.build()
    eb = B('eyes', eyem, 0, 1, True, False)
    for sx in (-1, 1): eb.sphere(.0058, (sx * .0165, -.129, .0235), (1, .7, 1), 16, 10)
    eb.build()
    fb = B('fangs', tooth, .0002, 1)
    for sx in (-1, 1):
        fb.cyl(.0032, .0004, .016, (sx * .0072, -.1445, -.0085), (math.radians(8), 0, 0), 12)
        fb.cyl(.0019, .0003, .008, (sx * .0158, -.1385, -.0065), (math.radians(6), 0, 0), 10)
    fb.build()
    for sx in (-1, 1):
        # outer ear: flattened tall cone with a slight lean outward
        e = B('ear_%d' % sx, fur, .0004, 2, True, False)
        e.cyl(.017, .0016, .062, (0, 0, 0), (0, 0, 0), 14); e.bm.verts.ensure_lookup_table()
        bmesh.ops.scale(e.bm, vec=(1, .32, 1), verts=e.bm.verts)
        eo = e.build(); eo.location = (sx * .02, -.1, .047); eo.rotation_euler = (math.radians(-12), math.radians(sx * 16), 0)
        e2 = B('ear_in_%d' % sx, earin, .0003, 1, True, False)
        e2.cyl(.0125, .0012, .055, (0, 0, 0), (0, 0, 0), 14); bmesh.ops.scale(e2.bm, vec=(1, .2, 1), verts=e2.bm.verts)
        eo = e2.build(); eo.location = (sx * .0205, -.1035, .0465); eo.rotation_euler = (math.radians(-12), math.radians(sx * 16), 0)
    # ---- legs & claws
    lg = B('legs', bonem, .0004, 2)
    for sx in (-1, 1):
        bone(lg, (sx * .012, .075, -.012), (sx * .03, .105, -.045), .006, .0035)
        bone(lg, (sx * .03, .105, -.045), (sx * .032, .095, -.075), .0035, .002)
        bone(lg, (sx * .032, .095, -.075), (sx * .03, .085, -.083), .002, .0004)
    lg.build()
    # ---- wings (right wing built, left is mirrored in XY)
    def wing(side, name):
        s_ = side
        P = lambda x, y, z=0: (s_ * x, y, z)
        K = .78
        k2 = lambda p: (p[0] * K, p[1] * K)
        S = k2((0, -.02)); E = k2((.14, .03)); Wr = k2((.30, -.11))
        tips = [k2(t) for t in [(.56, -.34), (.66, -.14), (.64, .08), (.52, .22)]]
        H = k2((.04, .125))
        # trailing edge points between finger tips pulled toward the wrist (scalloped membrane)
        pull = lambda a, b: ((a[0] + b[0]) / 2 + (Wr[0] - (a[0] + b[0]) / 2) * .22, (a[1] + b[1]) / 2 + (Wr[1] - (a[1] + b[1]) / 2) * .22)
        mids = [pull(tips[i], tips[i + 1]) for i in range(3)] + [pull(tips[3], H)]
        bm = bmesh.new()
        def V(pt): return bm.verts.new(P(pt[0], pt[1] + .0, 0))
        vW, vE, vS, vH = V(Wr), V(E), V(S), V(H)
        vt = [V(t) for t in tips]; vm = [V(m) for m in mids]
        tris = [(vW, vt[0], vm[0]), (vW, vm[0], vt[1]), (vW, vt[1], vm[1]), (vW, vm[1], vt[2]), (vW, vt[2], vm[2]), (vW, vm[2], vt[3]), (vW, vt[3], vm[3]), (vW, vm[3], vH), (vW, vH, vE), (vE, vH, vS)]
        for t in tris:
            tt = t if s_ > 0 else (t[0], t[2], t[1])
            bm.faces.new(tt)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bmesh.ops.subdivide_edges(bm, edges=list(bm.edges), cuts=7, use_grid_fill=True)
        fingers = [(Wr, t) for t in tips] + [(E, Wr), (S, E)]
        def seg_d(p, a, b):
            ax, ay = a; bx, by = b; px, py = p; dx, dy = bx - ax, by - ay
            t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy))); return math.hypot(px - ax - t * dx, py - ay - t * dy)
        for v in bm.verts:
            px, py = abs(v.co.x), v.co.y
            d = min(seg_d((px, py), a, b) for a, b in fingers)
            R = math.hypot(px - Wr[0], py - Wr[1])
            v.co.z = .028 * smoothstep(.0, .085, d) * (1 - .35 * smoothstep(.25, .45, R)) + .05 * smoothstep(.0, .6, px) - .012 + .012 * math.sin(px * 25 + py * 12) * smoothstep(.0, .08, d)
        for f in bm.faces: f.smooth = True
        w = obj_from_bm(name + '_membrane', bm, [skin], True, solid=.0012)
        # bones
        bb = B(name + '_bones', bonem, .0003, 2)
        z = lambda pt, k: (s_ * pt[0], pt[1], .05 * pt[0] / .6 + k)
        bone(bb, z(S, -.006), z(E, -.0), .009, .006)
        bone(bb, z(E, 0), z(Wr, .02), .006, .0045)
        for t in tips: bone(bb, z(Wr, .02), z(t, .045 + .0), .0042, .0012, 8)
        bb.cyl(.004, .0006, .028, (s_ * (Wr[0] - .015), Wr[1] - .014, .03), (math.radians(60), 0, math.radians(s_ * 45)), 8)   # thumb claw
        return w, bb.build()
    wr = wing(1, 'wingR'); wl = wing(-1, 'wingL')
    export('bat')


# ---------------------------------------------------------------- POOL / SNOOKER
def build_pool():
    reset()
    felt = mat('felt', (.015, .22, .11), rough=.97)
    wood = mat('rail_wood', (.16, .06, .025), rough=.35, coat=.7, coat_rough=.15)
    cush = mat('cushion', (.01, .16, .08), rough=.9)
    pocket = mat('pocket', (.003, .003, .004), rough=.9)
    gold = mat('diamond', (.9, .75, .35), metal=1, rough=.3)
    t = B('table_top', felt, .002, 2); t.cube((1.5, .8, .04), (0, 0, -.02)); t.build()
    r = B('table_rails', wood, .006, 4)
    r.cube((1.72, .11, .07), (0, .455, .0)); r.cube((1.72, .11, .07), (0, -.455, .0))
    r.cube((.11, .8, .07), (.805, 0, .0)); r.cube((.11, .8, .07), (-.805, 0, .0))
    r.cube((1.9, .98, .11), (0, 0, -.095))
    r.build()
    c = B('table_cushions', cush, .004, 3)
    for sy in (-1, 1): c.cube((1.34, .035, .035), (0, sy * .383, .0175)); 
    for sx in (-1, 1): c.cube((.035, .66, .035), (sx * .73, 0, .0175))
    c.build()
    p = B('table_pockets', pocket, .001, 1)
    for sx in (-1, 1):
        for sy in (-1, 1): p.cyl(.05, .05, .006, (sx * .74, sy * .39, .002), segs=32)
        p.cyl(.045, .045, .006, (0, sx * .41, .002), segs=32)
    p.build()
    d = B('table_diamonds', gold, .0005, 1)
    for i in range(-3, 4):
        if i: d.cube((.014, .014, .003), (i * .2, .455, .036), (0, 0, .78)); d.cube((.014, .014, .003), (i * .2, -.455, .036), (0, 0, .78))
    for i in (-1, 1): d.cube((.014, .014, .003), (.805, i * .2, .036), (0, 0, .78)); d.cube((.014, .014, .003), (-.805, i * .2, .036), (0, 0, .78))
    d.build()
    R = .0286
    colors = {1: (.9, .7, .02), 2: (.02, .05, .55), 3: (.75, .03, .02), 4: (.25, .03, .35), 5: (.9, .25, .02), 6: (.02, .35, .08), 7: (.3, .02, .02), 8: (.005, .005, .006)}
    bm_mats = {}
    white = mat('ball_white', (.92, .9, .84), rough=.12, coat=1, coat_rough=.03)
    def ball(n, loc, face_front=True):
        col = colors[n if n <= 8 else n - 8] if n else None
        base = mat('ball_%s' % (n if n else 'cue'), col or (.93, .92, .88), rough=.12, coat=1, coat_rough=.03)
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=56, v_segments=28, radius=R)
        mats = [base, white]
        for f in bm.faces:
            cc = f.calc_center_median(); f.smooth = True; f.material_index = 0
            if n and n > 8 and abs(cc.z) > .42 * R: f.material_index = 1
            if n == 8 and cc.y < -.86 * R: f.material_index = 1
        ob = obj_from_bm('ball_%s' % (n if n else 'cue'), bm, mats, True, loc=loc)
        if n == 8:
            num = B('ball_8_num', mat('ball_8_ink', (.01, .01, .01), rough=.4), 0, 1, True, False)
            num.torus(.0032, .0008, (loc[0], loc[1] - R * .985, loc[2] + .0045), (math.pi / 2, 0, 0), 24, 8)
            num.torus(.0038, .0008, (loc[0], loc[1] - R * .985, loc[2] - .0042), (math.pi / 2, 0, 0), 24, 8)
            num.build()
    ball(0, (-.5, 0, R))
    rows = [[1], [9, 2], [10, 8, 3], [11, 4, 12, 5], [13, 6, 14, 7, 15]]
    for i, row in enumerate(rows):
        for j, n in enumerate(row):
            ball(n, (.3 + i * .0575 * .866, (j - i / 2) * .0575, R))
    # cue
    tip = Vector((-.5 - R - .03, 0, R + .004)); back = Vector((-math.cos(.14), 0, math.sin(.14)))
    rot = (0, -(math.pi / 2 - .14), 0)
    cue_mats = {'tip': mat('cue_tip', (.1, .3, .75), rough=.9), 'fer': mat('cue_ferrule', (.9, .9, .88), rough=.3), 'shaft': mat('cue_shaft', (.78, .6, .38), rough=.3, coat=.8, coat_rough=.15),
                'butt': mat('cue_butt', (.06, .02, .015), rough=.3, coat=.9, coat_rough=.1), 'ring': mat('cue_ring', (.85, .7, .3), metal=1, rough=.25)}
    def seg(a, b, r0, r1, key):
        bb = B('cue_' + key + '_%d' % int(a * 100), cue_mats[key], .0002, 1)
        mid = tip + back * ((a + b) / 2)
        bb.cyl(r0, r1, b - a, tuple(mid), rot, 28); bb.build()
    seg(0, .012, .0052, .0052, 'tip'); seg(.012, .03, .0058, .0062, 'fer'); seg(.03, .85, .0065, .0098, 'shaft')
    seg(.85, .93, .0105, .0105, 'ring'); seg(.93, 1.5, .0105, .0155, 'butt'); seg(1.5, 1.52, .0158, .0158, 'ring')
    export('pool')

# ---------------------------------------------------------------- GAMING (controller, level-3 helmet, frying pan)
def build_gaming():
    reset()
    shell = mat('pad_shell', (.03, .03, .036), rough=.4, coat=.6, coat_rough=.2)
    padlite = mat('pad_plastic', (.7, .7, .74), rough=.35, coat=.4)
    stickm = mat('pad_stick', (.012, .012, .014), rough=.7)
    glow = mat('pad_glow', (.1, .6, 1), rough=.3, emit=(.1, .6, 1), emit_s=4)
    bcols = [(.1, .65, .25), (.85, .08, .1), (.1, .3, .9), (.95, .75, .1)]
    # --- controller body (superellipsoid-ish with two grips), lying on the XY plane, front = -Y
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=40, radius=1)
    for v in bm.verts:
        x, y, z = v.co
        x *= .085; y *= .052; z *= .02
        if z < 0: z *= .7
        v.co = (x, y, z)
    for f in bm.faces: f.smooth = True
    obj_from_bm('pad_body', bm, [shell], True, subsurf=1, loc=(0, 0, .02))
    for sx in (-1, 1):
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=28, radius=1)
        for v in bm.verts:
            x, y, z = v.co
            v.co = (x * .028, y * .035, z * .058)
        for f in bm.faces: f.smooth = True
        obj_from_bm('pad_grip_%d' % sx, bm, [shell], True, subsurf=1, loc=(sx * .068, .02, .006), rot=(0, 0, math.radians(sx * -14)))
    sb = B('pad_sticks', stickm, .001, 3)
    for sx, sy in ((-.036, .0), (.022, .02)):
        sb.cyl(.0105, .0105, .006, (sx, sy, .043), segs=32); sb.cyl(.0075, .0095, .006, (sx, sy, .048), segs=32)
    sb.build()
    dp = B('pad_dpad', padlite, .0012, 2)
    dp.cube((.0255, .0085, .005), (-.022, .02, .042)); dp.cube((.0085, .0255, .005), (-.022, .02, .042)); dp.build()
    for i, (dx, dy) in enumerate(((0, -.0125), (.0125, 0), (0, .0125), (-.0125, 0))):
        b = B('pad_btn_%d' % i, mat('pad_btn_%d' % i, bcols[i], rough=.3, coat=.8, emit=bcols[i], emit_s=.5), .0006, 2)
        b.cyl(.0062, .0062, .004, (.036 + dx, -.02 + dy * -1 + 0, .042), segs=24); b.build()
    ba = B('pad_bumpers', shell, .002, 3)
    for sx in (-1, 1): ba.cube((.035, .012, .012), (sx * .05, -.05, .028), (0, 0, math.radians(sx * 8)))
    ba.build()
    pl = B('pad_touchbar', padlite, .001, 2); pl.cube((.04, .022, .002), (0, -.014, .0415)); pl.build()
    gl = B('pad_lightbar', glow, 0, 1, True, False); gl.cube((.046, .002, .002), (0, -.027, .0405)); gl.build()
    # --- level-3 helmet
    olive = mat('helmet_shell', (.2, .24, .12), rough=.55, coat=.2, coat_rough=.4)
    strap = mat('helmet_strap', (.05, .05, .045), rough=.9)
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=40, radius=1)
    for v in bm.verts:
        x, y, z = v.co; v.co = (x * .13, y * .15, z * .115)
    geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0, 0), plane_no=(0, 0, 1), clear_inner=True)
    for f in bm.faces: f.smooth = True
    obj_from_bm('helmet_dome', bm, [olive], True, solid=.008, loc=(.34, .0, .0))
    hb = B('helmet_brim', olive, .003, 3)
    hb.torus(.135, .007, (.34, 0, .001), (0, 0, 0), 64, 10)
    hb.cube((.05, .035, .006), (.34, -.158, .012), (math.radians(8), 0, 0))
    hb.build()
    hs = B('helmet_strap', strap, .0015, 2); hs.torus(.07, .006, (.34, .0, -.02), (math.pi / 2 + .25, 0, 0), 48, 8)
    for sx in (-1, 1): hs.cube((.012, .008, .075), (.34 + sx * .095, -.01, -.035), (0, 0, 0))
    hs.build()
    # --- frying pan (the legendary PUBG weapon)
    steel = mat('pan_steel', (.12, .12, .13), metal=.9, rough=.35)
    inner = mat('pan_inner', (.015, .015, .016), rough=.5, coat=.3)
    hnd = mat('pan_handle', (.04, .035, .03), rough=.5)
    pn = B('pan_body', steel, .003, 3); pn.cyl(.14, .125, .04, (-.34, 0, .02), segs=64); pn.build()
    pi = B('pan_inner', inner, .001, 2); pi.cyl(.122, .122, .004, (-.34, 0, .0405), segs=64); pi.build()
    ph = B('pan_handle', hnd, .002, 3); ph.cube((.26, .032, .018), (-.34, .27, .028), (0, 0, math.pi / 2)); ph.cyl(.008, .008, .02, (-.34, .39, .028), (0, 0, 0), 20); ph.build()
    pr = B('pan_rivets', steel, .0005, 1)
    for k in (-1, 1): pr.cyl(.0055, .0055, .004, (-.34 + k * .0, .16 + .012 * k, .037), segs=16)
    pr.build()
    export('gaming')


def bez(p0, p1, p2, p3, n=10):
    return [tuple((1 - t) ** 3 * p0[i] + 3 * (1 - t) ** 2 * t * p1[i] + 3 * (1 - t) * t * t * p2[i] + t ** 3 * p3[i] for i in (0, 1)) for t in [k / n for k in range(n)]]

def bat_outline(s=1.0):
    P = [((0, -.55), (.08, -.75), (.14, -.8), (.17, -.65)), ((.17, -.65), (.3, -.42), (.75, -.55), (1, -.1)), ((1, -.1), (.78, -.18), (.62, -.05), (.5, .12)),
         ((.5, .12), (.42, -.02), (.3, .05), (.22, .28)), ((.22, .28), (.16, .12), (.08, .3), (0, .62))]
    right = []
    for p in P: right += bez(*p)
    pts = right + [(-x, y) for (x, y) in reversed(right[1:])]
    return [(x * s, -y * s) for x, y in pts]

# ---------------------------------------------------------------- NATURE (hiking camp under the mountains)
def build_nature():
    reset()
    rnd = random.Random(11)
    def H(x, y):
        h = 0.0
        for (px, py, ph, w) in [(-3.0, 1.9, 3.0, 1.1), (-.4, 2.4, 4.2, 1.2), (2.9, 2.0, 3.3, 1.1), (4.4, .6, 1.7, .9), (-4.4, .2, 1.6, .9), (1.2, 2.9, 2.6, .8), (-1.7, 2.6, 2.4, .8)]:
            h += ph * math.exp(-(((x - px) / w) ** 2 + ((y - py) / (w * .9)) ** 2))
        h += .12 * math.sin(1.7 * x) * math.sin(1.3 * y) + .08 * math.sin(3.1 * x + 1) * math.sin(2.7 * y)
        h += max(0, y - .2) * .07
        d = math.hypot(x - 0, y + 1.25); flat = smoothstep(1.3, 2.6, d)
        return max(0.0, h) * flat + .03 * (1 - flat)
    grass = mat('grass', (.06, .2, .06), rough=.95); forest = mat('slope', (.045, .13, .06), rough=.95)
    rock = mat('rock', (.2, .19, .2), rough=.9); snow = mat('snow', (.9, .93, .98), rough=.6, coat=.2)
    bm = bmesh.new(); nx, ny = 64, 40; X0, X1, Y0, Y1 = -5.2, 5.2, -3.0, 3.4
    grid = [[bm.verts.new((X0 + (X1 - X0) * i / nx, Y0 + (Y1 - Y0) * j / ny, H(X0 + (X1 - X0) * i / nx, Y0 + (Y1 - Y0) * j / ny))) for i in range(nx + 1)] for j in range(ny + 1)]
    for j in range(ny):
        for i in range(nx):
            f = bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
            hz = sum(v.co.z for v in f.verts) / 4
            f.material_index = 0 if hz < .35 else (1 if hz < .95 else (2 if hz < 2.7 else 3))
            f.smooth = False
    # skirt so the terrain reads as a diorama slab
    obj_from_bm('terrain', bm, [grass, forest, rock, snow], False)
    base = B('diorama_base', mat('soil', (.05, .035, .025), rough=1), 0, 1, False, False); base.cube((10.4, 6.4, .4), (0, .2, -.2)); base.build()
    fol = B('pine_foliage', mat('pine', (.03, .17, .07), rough=.9), 0, 1, False, False)
    trk = B('pine_trunk', mat('bark', (.1, .055, .03), rough=.95), 0, 1, False, False)
    placed = 0
    while placed < 46:
        x, y = rnd.uniform(-4.9, 4.9), rnd.uniform(-2.8, 2.6)
        z = H(x, y)
        if z > 1.05 or math.hypot(x, y + 1.25) < 1.8: continue
        s = rnd.uniform(.7, 1.35); placed += 1
        trk.cyl(.045 * s, .05 * s, .28 * s, (x, y, z + .12 * s), segs=6)
        for k, (r, hgt) in enumerate([(.34, .52), (.27, .46), (.19, .4)]):
            fol.cyl(r * s, .0, hgt * s, (x, y, z + (.3 + k * .27) * s), segs=7)
    fol.build(); trk.build()
    # camp: tent, fire, seat, backpack, lantern
    tent_m = mat('tent', (.9, .3, .04), rough=.8, emit=(.9, .25, .02), emit_s=.25); door = mat('tent_door', (.03, .02, .02), rough=.9)
    bm = bmesh.new(); w, d, hh = .5, .55, .48
    vs = [bm.verts.new(p) for p in [(-w, -d, 0), (w, -d, 0), (w, d, 0), (-w, d, 0), (0, -d, hh), (0, d, hh)]]
    for q in [(0, 1, 5, 4)[::1], (3, 2, 1, 0)]: pass
    f1 = bm.faces.new((vs[0], vs[4], vs[5], vs[3])); f2 = bm.faces.new((vs[1], vs[2], vs[5], vs[4]))
    f3 = bm.faces.new((vs[0], vs[1], vs[4])); f4 = bm.faces.new((vs[3], vs[5], vs[2]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj_from_bm('tent_body', bm, [tent_m], False, solid=.012, loc=(-.75, -1.3, .04), rot=(0, 0, math.radians(-18)))
    bm = bmesh.new(); vs = [bm.verts.new(p) for p in [(-.2, -.553, 0), (.2, -.553, 0), (0, -.553, .36)]]; bm.faces.new((vs[0], vs[2], vs[1]))
    obj_from_bm('tent_door', bm, [door], False, loc=(-.75, -1.3, .045), rot=(0, 0, math.radians(-18)))
    stones = B('fire_stones', mat('stone', (.25, .24, .24), rough=.95), .004, 2)
    for i in range(10):
        a = i / 10 * math.tau; stones.sphere(.055, (.45 + math.cos(a) * .2, -1.5 + math.sin(a) * .2, .05), (1, 1, .7), 10, 6)
    stones.build()
    logs = B('fire_logs', mat('log', (.14, .07, .035), rough=.9), .002, 2)
    for i in range(5):
        a = i / 5 * math.tau + .3
        logs.cyl(.028, .03, .3, (.45 + math.cos(a) * .07, -1.5 + math.sin(a) * .07, .09), (math.radians(65) * math.sin(a), math.radians(-65) * math.cos(a), 0), 10)
    logs.build()
    flames = [('flame_a', (1, .45, .05), 6, .11, .42, (.45, -1.5, .3)), ('flame_b', (1, .7, .1), 7, .08, .32, (.5, -1.47, .26)), ('flame_c', (1, .9, .45), 9, .045, .22, (.42, -1.53, .22))]
    for nm, col, es, r, hgt, loc in flames:
        fb = B(nm, mat(nm, col, rough=.4, emit=col, emit_s=es), 0, 1, True, False); fb.cyl(r, 0.0, hgt, loc, segs=10); fb.build()
    seat = B('log_seat', mat('log2', (.16, .08, .04), rough=.9), .004, 2); seat.cyl(.07, .07, .55, (.3, -.78, .08), (0, math.pi / 2, math.radians(20)), 12); seat.build()
    bp = B('backpack', mat('backpack', (.7, .12, .06), rough=.7), .015, 3); bp.cube((.22, .13, .34), (-1.35, -1.75, .2), (0, 0, .4)); bp.cube((.18, .06, .14), (-1.38, -1.84, .12), (0, 0, .4)); bp.build()
    bp2 = B('backpack_trim', mat('backpack_dark', (.05, .05, .05), rough=.8), .004, 2); bp2.cube((.04, .14, .3), (-1.27, -1.7, .2), (0, 0, .4)); bp2.cyl(.01, .01, .7, (-1.55, -1.6, .35), (math.radians(14), 0, 0), 8); bp2.build()
    lan = B('lantern', mat('lantern_glow', (1, .75, .3), rough=.3, emit=(1, .65, .2), emit_s=5), .002, 2); lan.cyl(.03, .03, .08, (1.0, -1.35, .08), segs=12); lan.build()
    lc = B('lantern_cap', mat('lantern_metal', (.05, .05, .05), metal=1, rough=.4), .002, 2); lc.cyl(.034, .034, .012, (1.0, -1.35, .13), segs=12); lc.cyl(.034, .034, .012, (1.0, -1.35, .035), segs=12); lc.build()
    export('nature')

# ---------------------------------------------------------------- EARTH / SOCIAL WORK (globe, sapling, watering can)
def earth_image(w=512, h=256):
    img = bpy.data.images.new('earth_tex', w, h); px = []
    def n(x, y, z): return (math.sin(x * 3.3 + 1.3) * math.sin(y * 3.1 - .7) + math.sin(y * 5.1 + z * 3.9) * .7 + math.sin(z * 5.3 - x * 4.1) * .5 + math.sin(x * 9.1 + y * 8.3 + z * 2) * .25 + math.sin(y * 13.0 - x * 11.0) * .1)
    for j in range(h):
        v = 1 - j / h; lat = (v - .5) * math.pi
        for i in range(w):
            lon = i / w * math.tau
            x, y, z = math.cos(lat) * math.cos(lon), math.cos(lat) * math.sin(lon), math.sin(lat)
            val = n(x, y, z)
            if abs(lat) > 1.25: px += [.92, .95, 1, 1]
            elif val > .55: px += [.1 + .12 * (val - .55), .38 + .1 * math.sin(val * 6), .09, 1]
            elif val > .48: px += [.7, .6, .35, 1]
            else: px += [.02, .13 + .06 * val, .42 + .1 * val, 1]
    img.pixels.foreach_set(px); img.pack(); return img
def build_earth():
    reset()
    globe_m = mat('globe', (1, 1, 1), rough=.35, coat=.5, coat_rough=.1, image=earth_image())
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=96, v_segments=48, radius=.5)
    for f in bm.faces: f.smooth = True
    g = obj_from_bm('globe', bm, [globe_m], True, loc=(0, 0, .78))
    stand = B('globe_stand', mat('globe_brass', (.8, .6, .25), metal=1, rough=.3), .003, 3)
    stand.torus(.54, .01, (0, 0, .78), (math.radians(23 + 90), 0, 0), 96, 10); stand.cyl(.16, .2, .05, (0, 0, .025), segs=40); stand.cyl(.025, .025, .3, (0, 0, .2), segs=16)
    stand.build()
    soil = B('sapling_mound', mat('sapling_soil', (.1, .055, .03), rough=1), 0, 1, True, False); soil.sphere(.24, (-1.0, 0, .04), (1, 1, .45), 32, 16); soil.build()
    st = B('sapling_stem', mat('sapling_bark', (.2, .12, .06), rough=.9), .002, 2); st.cyl(.016, .008, .42, (-1.0, 0, .27), (math.radians(4), 0, 0), 10); st.build()
    lv = B('sapling_leaves', mat('leaf', (.1, .55, .12), rough=.55, coat=.2), 0, 1, True, False)
    for i in range(9):
        a = i / 9 * math.tau * 1.7; zz = .32 + i * .035
        lv.sphere(.07, (-1.0 + math.cos(a) * .08, math.sin(a) * .08, zz + .05), (1.6, .35, .8), 14, 8)
    lv.build()
    # fix leaf orientation: leaves are ellipsoids already facing outward
    can_m = mat('can', (.08, .45, .35), metal=.6, rough=.35, coat=.4)
    wc = B('watering_can', can_m, .004, 3); wc.cyl(.1, .1, .17, (1.0, 0, .1), segs=32); wc.cyl(.012, .02, .29, (1.17, 0, .205), (0, math.radians(44), 0), 14); wc.torus(.075, .01, (.88, 0, .14), (math.pi / 2, 0, 0), 28, 8); wc.cyl(.045, .028, .02, (1.275, 0, .315), (0, math.radians(44), 0), 18); wc.build()
    drops = B('water_drops', mat('water', (.4, .7, 1), rough=.05, coat=1, trans=.0, emit=(.2, .5, 1), emit_s=.6), 0, 1, True, False)
    for k in range(5): drops.sphere(.012, (1.3 + k * .02, (k - 2) * .02, .26 - k * .05), (1, 1, 1.4), 10, 6)
    drops.build()
    export('earth')

# ---------------------------------------------------------------- EMBLEM (3D bat logo)
BAT_R = [(0, .242), (.053, .311), (.071, .180), (.12, .19), (.18, .20), (.237, .196), (.29, .26), (.334, .339), (1.0, .339), (.894, .288), (.802, .207), (.728, .104), (.691, 0), (.684, -.076), (.58, -.085), (.45, -.125), (.34, -.165), (.23, -.215), (.15, -.265), (.07, -.33), (0, -.369)]
def bat_logo_points(s=1.0):
    pts = BAT_R + [(-x, y) for (x, y) in reversed(BAT_R[1:-1])]
    return [(x * s, y * s) for x, y in pts]

def build_emblem():
    reset()
    yel = mat('emblem_yellow', (.95, .75, .04), rough=.25, metal=.3, coat=.8, emit=(1, .75, .05), emit_s=1.2)
    blk = mat('emblem_black', (.004, .004, .005), rough=.25, coat=.8, metal=.4)
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=96, radius1=.5, radius2=.5, depth=.04, matrix=M((0, 0, 0), (math.pi / 2, 0, 0), (1, 1, .6)))
    for f in bm.faces: f.smooth = True
    ring = obj_from_bm('emblem_ring', bm, [yel], True)
    md = ring.modifiers.new('bev', 'BEVEL'); md.width = .012; md.segments = 4; md.limit_method = 'ANGLE'
    bm = bmesh.new(); pts = bat_logo_points(.40)
    vs = [bm.verts.new((x, -.03, z)) for x, z in pts]
    f = bm.faces.new(vs); bmesh.ops.triangulate(bm, faces=[f], quad_method='BEAUTY', ngon_method='EAR_CLIP')
    em = obj_from_bm('emblem_bat', bm, [blk], False, solid=.03)
    md = em.modifiers.new('bev', 'BEVEL'); md.width = .004; md.segments = 2; md.limit_method = 'ANGLE'
    export('emblem')

# ----------------------------------------------------------------
for k in WHICH:
    globals()['build_' + k]()
