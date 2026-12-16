# props.py — hero props built in code. Sizes in metres (real-world scale: a phone is 0.147 m tall).
import bpy, bmesh, math, os
from mathutils import Vector
from core import (mat, hexc, image_mat, box, cyl, sphere, empty, parent, smooth, bevel, brushed, noise_mat)
FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")

def rrect_pts(w, h, r, seg=10):
    pts = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for i in range(seg + 1):
            a = math.radians(a0 + 90 * i / seg); pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts

def rrect_prism(w, h, r, depth, name="rr", m=None, seg=10, edge=0.0):
    """Rounded-rectangle slab (phone body, card, tablet). Bottom at z=0, top at z=depth. UVs = top-face xy in 0..1."""
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    pts = rrect_pts(w, h, r, seg)
    bot = [bm.verts.new((x, y, 0)) for x, y in pts]; top = [bm.verts.new((x, y, depth)) for x, y in pts]
    n = len(pts)
    fb = bm.faces.new(list(reversed(bot))); ft = bm.faces.new(top)
    for i in range(n):
        bm.faces.new((bot[i], bot[(i + 1) % n], top[(i + 1) % n], top[i]))
    uv = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        for l in f.loops:
            x, y, _ = l.vert.co; l[uv].uv = (x / w + 0.5, y / h + 0.5)
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    for p in me.polygons: p.use_smooth = False
    if edge: bevel(o, edge, 3)
    if m: me.materials.append(m)
    return o

def rrect_face(w, h, r, name="face", m=None, seg=10):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    vs = [bm.verts.new((x, y, 0)) for x, y in rrect_pts(w, h, r, seg)]
    f = bm.faces.new(vs); uv = bm.loops.layers.uv.new("UVMap")
    for l in f.loops:
        x, y, _ = l.vert.co; l[uv].uv = (x / w + 0.5, y / h + 0.5)
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    if m: me.materials.append(m)
    return o

# ------------------------------------------------------------------ phone
def card(front_png, name="card", back_color="#20242c", metal=0.0, rough=0.35):
    """ISO bank card 85.6 x 53.98 x 0.76 mm, 3.2 mm corners. Origin = centre of the bottom face."""
    W, H, D, R = 0.0856, 0.05398, 0.00076, 0.0032
    root = empty(name)
    body = rrect_prism(W, H, R, D, name + "_body", mat("cardedge", hexc(back_color), 0.4, metal))
    face = rrect_face(W - 0.0002, H - 0.0002, R - 0.0001, name + "_face", image_mat(name + "_f", front_png, rough=rough, coat=0.4, metal=metal))
    face.location.z = D + 0.00005
    parent(body, root); parent(face, root)
    return root

def paper(png, w=0.210, h=0.297, name="paper", curl=0.0, rough=0.85, thick=0.0003):
    """Sheet of paper / document / ID page with an HTML texture. curl bends it slightly (subdivided + deform)."""
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=24, y_subdivisions=32, size=1); o = bpy.context.object; o.name = name
    o.scale = (w, h, 1); bpy.ops.object.transform_apply(scale=True)
    if curl:
        for v in o.data.vertices:
            v.co.z = curl * (v.co.x / w * 2) ** 2 * w * 0.5 + curl * 0.3 * math.sin(v.co.y / h * math.pi) * w * 0.05
    sol = o.modifiers.new("solid", 'SOLIDIFY'); sol.thickness = thick
    o.data.materials.append(image_mat(name + "_m", png, rough=rough))
    for p in o.data.polygons: p.use_smooth = True
    return o

import os
def font(name):
    p = os.path.join(FONTS, name)
    return bpy.data.fonts.load(p, check_existing=True)

def text3d(s, size=0.2, depth=0.02, bev=0.002, fnt="Playfair-Black.ttf", m=None, align='LEFT', name="txt", spacing=1.0, flat=False):
    """Extruded 3D text lying on the floor (rotate x=0) or standing (rotate x=90deg). Origin = baseline start/centre."""
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = s; cu.font = font(fnt); cu.size = size
    cu.extrude = 0 if flat else depth / 2; cu.bevel_depth = 0 if flat else bev; cu.bevel_resolution = 3
    cu.align_x = {'LEFT': 'LEFT', 'CENTER': 'CENTER', 'RIGHT': 'RIGHT'}[align]; cu.space_character = spacing
    o = bpy.data.objects.new(name, cu); bpy.context.scene.collection.objects.link(o)
    if m: cu.materials.append(m)
    return o

def gold(): return mat("gold", hexc("#e7a43c"), 0.28, 1.0, coat=0.3)
def cream(): return mat("cream", hexc("#f2e8d2"), 0.32, 0.0, coat=0.35)
def ivory_metal(): return mat("ivory", hexc("#efe3c8"), 0.3, 0.55, coat=0.4)

def glass_panel(w=0.24, h=0.34, icon_png=None, edge="#f0b450", name="panel", tint="#1f3050", alpha=0.35, glow=4.0):
    """Frosted navy glass card with a thin glowing amber outline and an optional icon/text texture on it."""
    root = empty(name)
    g = rrect_prism(w, h, 0.012, 0.004, name + "_glass", mat("pglass", hexc(tint), 0.18, 0.0, alpha=alpha, coat=1.0, trans=0.0))
    parent(g, root)
    # outline: a thin rounded frame made from the difference of two rrects -> use 4 thin boxes + corner-less look
    em = mat("edge", hexc(edge), 0.4, emit=hexc(edge), estr=glow)
    t = 0.0016
    for (sx, sy, x, y) in ((w, t, 0, h / 2), (w, t, 0, -h / 2), (t, h, w / 2, 0), (t, h, -w / 2, 0)):
        e = box((sx, sy, 0.0045), (x, y, 0.0023), em); parent(e, root)
    if icon_png:
        f = rrect_face(w * 0.92, h * 0.92, 0.01, name + "_ico", image_mat(name + "_im", icon_png, emit=1.2, alpha_from_image=True, rough=0.3))
        f.location.z = 0.0046; parent(f, root)
    return root

def slab(png, w=0.42, h=0.26, d=0.012, name="slab", chamfer=True, edge="#d9a24a", rough=0.4, glow=0.0):
    """The 'account card' evidence slab: navy slab with a printed face (HTML texture), thin gold edge, one clipped corner."""
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    c = 0.09 * w if chamfer else 0.0
    pts = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2 - c), (w / 2 - c * 1.4, h / 2), (-w / 2, h / 2)]
    bot = [bm.verts.new((x, y, 0)) for x, y in pts]; top = [bm.verts.new((x, y, d)) for x, y in pts]
    n = len(pts); ft = bm.faces.new(top); bm.faces.new(list(reversed(bot)))
    for i in range(n): bm.faces.new((bot[i], bot[(i + 1) % n], top[(i + 1) % n], top[i]))
    uv = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        for l in f.loops:
            x, y, _ = l.vert.co; l[uv].uv = (x / w + 0.5, y / h + 0.5)
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    me.materials.append(mat("slabedge", hexc(edge), 0.3, 1.0))
    me.materials.append(image_mat(name + "_face", png, rough=rough, coat=0.08, emit=glow))
    me.polygons[0].material_index = 1
    bevel(o, 0.0015, 2)
    return o

def receipt(png, w=0.16, length=1.2, name="receipt", curl=0.03):
    """Long cream paper strip (transaction list) lying on the floor with a gentle curl at the far end."""
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=6, y_subdivisions=80, size=1); o = bpy.context.object; o.name = name
    o.scale = (w, length, 1); bpy.ops.object.transform_apply(scale=True)
    for v in o.data.vertices:
        u = (v.co.y / length) + 0.5
        v.co.z = 0.0012 + curl * max(0, u - 0.8) ** 2 * 25 + 0.0005 * (1 + math.sin(v.co.y * 40))
    o.modifiers.new("s", 'SOLIDIFY').thickness = 0.0004
    o.data.materials.append(image_mat(name + "_m", png, rough=0.8))
    for p in o.data.polygons: p.use_smooth = True
    return o

def digit_tiles(s, size=0.11, gap=0.016, name="tiles", m=None, glyph_m=None):
    """Row of rounded tiles with raised serif digits (OTP codes, PINs, counters). Origin = row centre."""
    root = empty(name); n = len(s)
    m = m or mat("tile", hexc("#b9ad93"), 0.45, 0.0, alpha=0.85, coat=0.5)
    glyph_m = glyph_m or cream()
    for i, ch in enumerate(s):
        x = (i - (n - 1) / 2) * (size + gap)
        t = rrect_prism(size, size * 1.2, size * 0.14, size * 0.08, f"{name}{i}", m, edge=0.002); t.location = (x, 0, 0); parent(t, root)
        g = text3d(ch, size * 0.95, depth=size * 0.05, fnt="Playfair-Black.ttf", m=glyph_m, align='CENTER', name=f"{name}g{i}")
        g.location = (x, -size * 0.36, size * 0.08); parent(g, root)
    return root

def plane(size, loc=(0, 0, 0), m=None, rot=(0, 0, 0), name="plane"):
    from core import plane as _p
    return _p(size, loc, m, rot, name)

