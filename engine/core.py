# core.py — render settings, materials, lights, world haze, camera moves. Runs inside Blender (bpy).
import bpy, math, os
from mathutils import Vector, Euler

HERE = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------- scene + render
def reset():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.images, bpy.data.lights, bpy.data.cameras, bpy.data.curves):
        for d in list(coll):
            if d.users == 0: coll.remove(d)
    return bpy.context.scene

QUALITY = {   # spp, volumetric samples, raytracing, long side in px (16:9 final = 1600x900, compose scales to 1080p)
    "draft": dict(spp=12, vol=24, rt=False, w=800),
    "check": dict(spp=16, vol=48, rt=False, w=1280),
    "final": dict(spp=24, vol=64, rt=False, w=1600),
    "max":   dict(spp=48, vol=96, rt=False, w=1920),
}

def setup(fps=24, quality="final", aspect=(9, 16)):
    sc = bpy.context.scene
    eng = [i.identifier for i in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    sc.render.engine = next(e for e in eng if "EEVEE" in e)
    q = QUALITY[quality]
    ee = sc.eevee
    for k, v in dict(taa_render_samples=q["spp"], use_shadows=True, use_raytracing=q["rt"],
                     volumetric_tile_size='8', volumetric_samples=q["vol"], use_volumetric_shadows=True,
                     volumetric_start=0.05, volumetric_end=40.0, shadow_ray_count=2, shadow_step_count=8,
                     use_gtao=True, gtao_distance=0.4, fast_gi_distance=0.6).items():
        try: setattr(ee, k, v)
        except Exception: pass
    if aspect[0] >= aspect[1]: sc.render.resolution_x = q["w"]; sc.render.resolution_y = round(q["w"] * aspect[1] / aspect[0])
    else: sc.render.resolution_y = q["w"]; sc.render.resolution_x = round(q["w"] * aspect[0] / aspect[1])
    sc.render.resolution_percentage = 100
    sc.render.fps = fps
    sc.render.film_transparent = False
    sc.view_settings.view_transform = 'AgX'
    for look in ('AgX - Medium High Contrast', 'Medium High Contrast'):
        try: sc.view_settings.look = look; break
        except Exception: pass
    sc.view_settings.exposure = 0.0
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_depth = '8'
    sc.render.use_motion_blur = True
    sc.render.motion_blur_shutter = 0.35
    return sc

# ---------------------------------------------------------------- helpers
def look_at(obj, target, up='Y'):
    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat('-Z', up).to_euler()

def bsdf(m):
    return next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")

def link(nt, a, b): nt.links.new(a, b)

def smooth(obj, angle=35):
    try:
        with bpy.context.temp_override(selected_editable_objects=[obj], active_object=obj, object=obj):
            bpy.ops.object.shade_auto_smooth(angle=math.radians(angle))
    except Exception:
        try:
            for p in obj.data.polygons: p.use_smooth = True
        except Exception: pass

def bevel(obj, w=0.004, seg=3):
    m = obj.modifiers.new("bevel", 'BEVEL'); m.width = w; m.segments = seg; m.limit_method = 'ANGLE'
    m.harden_normals = False
    return m

# ---------------------------------------------------------------- materials
_cache = {}
def mat(name, col=(0.5, 0.5, 0.5), rough=0.5, metal=0.0, emit=None, estr=0.0, alpha=1.0, coat=0.0, spec=0.5, trans=0.0, ior=1.45):
    key = (name, tuple(col), rough, metal, tuple(emit) if emit else None, estr, alpha, coat, trans)
    if key in _cache: return _cache[key]
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = bsdf(m)
    b.inputs["Base Color"].default_value = (*col, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["IOR"].default_value = ior
    if trans: b.inputs["Transmission Weight"].default_value = trans
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = estr
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha
        try: m.surface_render_method = 'BLENDED'
        except Exception: pass
    _cache[key] = m
    return m

def hexc(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c)   # sRGB -> linear

def noise_mat(name, c0, c1, scale=4.0, stretch=(1, 1, 1), rough=(0.4, 0.6), detail=8, distort=0.0, bump=0.15, metal=0.0, coat=0.0):
    """Two-colour procedural surface: wood (stretch y), concrete, brushed metal (stretch x hard), fabric..."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = bsdf(m)
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = stretch
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = scale
    nz.inputs["Detail"].default_value = detail; nz.inputs["Distortion"].default_value = distort
    cr = nt.nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].color = (*c0, 1); cr.color_ramp.elements[1].color = (*c1, 1)
    rr = nt.nodes.new("ShaderNodeMapRange"); rr.inputs["To Min"].default_value = rough[0]; rr.inputs["To Max"].default_value = rough[1]
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = 0.002
    link(nt, tc.outputs["Object"], mp.inputs["Vector"]); link(nt, mp.outputs["Vector"], nz.inputs["Vector"])
    link(nt, nz.outputs["Fac"], cr.inputs["Fac"]); link(nt, cr.outputs["Color"], b.inputs["Base Color"])
    link(nt, nz.outputs["Fac"], rr.inputs["Value"]); link(nt, rr.outputs["Result"], b.inputs["Roughness"])
    link(nt, nz.outputs["Fac"], bp.inputs["Height"]); link(nt, bp.outputs["Normal"], b.inputs["Normal"])
    b.inputs["Metallic"].default_value = metal; b.inputs["Coat Weight"].default_value = coat
    return m

def wood_grain(c0, c1, name="wood", scale=1.4, rings=7.0, coat=0.2, rough=(0.3, 0.5)):
    """Plank wood: wave bands along x, broken up by noise, plus fine pores. Reads as grain at any distance."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = bsdf(m)
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (scale * 0.25, scale * 4.0, scale)
    wv = nt.nodes.new("ShaderNodeTexWave"); wv.wave_type = 'BANDS'; wv.bands_direction = 'Y'
    wv.inputs["Scale"].default_value = rings; wv.inputs["Distortion"].default_value = 9.0
    wv.inputs["Detail"].default_value = 6; wv.inputs["Detail Scale"].default_value = 1.6
    pore = nt.nodes.new("ShaderNodeTexNoise"); pore.inputs["Scale"].default_value = 160; pore.inputs["Detail"].default_value = 2
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = 'FLOAT'; mx.inputs[0].default_value = 0.18
    cr = nt.nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].color = (*c0, 1); cr.color_ramp.elements[1].color = (*c1, 1)
    cr.color_ramp.elements[0].position = 0.15; cr.color_ramp.elements[1].position = 0.85
    rr = nt.nodes.new("ShaderNodeMapRange"); rr.inputs["To Min"].default_value = rough[1]; rr.inputs["To Max"].default_value = rough[0]
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.05; bp.inputs["Distance"].default_value = 0.001
    link(nt, tc.outputs["Object"], mp.inputs["Vector"]); link(nt, mp.outputs["Vector"], wv.inputs["Vector"])
    link(nt, mp.outputs["Vector"], pore.inputs["Vector"])
    link(nt, wv.outputs["Fac"], mx.inputs[2]); link(nt, pore.outputs["Fac"], mx.inputs[3])
    link(nt, mx.outputs[0], cr.inputs["Fac"]); link(nt, cr.outputs["Color"], b.inputs["Base Color"])
    link(nt, mx.outputs[0], rr.inputs["Value"]); link(nt, rr.outputs["Result"], b.inputs["Roughness"])
    link(nt, pore.outputs["Fac"], bp.inputs["Height"]); link(nt, bp.outputs["Normal"], b.inputs["Normal"])
    b.inputs["Coat Weight"].default_value = coat; b.inputs["Coat Roughness"].default_value = 0.15
    return m

def wood(dark=True):
    if dark: return wood_grain(hexc("#140b06"), hexc("#5a351c"))
    return wood_grain(hexc("#5a3a22"), hexc("#b0804f"), name="wood_l")

def _old_wood(dark=True):
    if dark: return noise_mat("wood", hexc("#1a0f08"), hexc("#4a2c18"), scale=3.0, stretch=(1, 16, 1), rough=(0.32, 0.5), detail=12, distort=3.5, bump=0.08, coat=0.15)
    return noise_mat("wood_l", hexc("#5a3a22"), hexc("#a8784c"), scale=3.0, stretch=(1, 16, 1), rough=(0.35, 0.55), detail=12, distort=3.5, bump=0.08)

def concrete(): return noise_mat("concrete", hexc("#3a3c40"), hexc("#5d6066"), scale=18, rough=(0.75, 0.95), detail=10, bump=0.25)
def brushed(c="#8a8f96"): return noise_mat("brushed", hexc(c), tuple(min(1, x * 1.35) for x in hexc(c)), scale=40, stretch=(60, 1, 1), rough=(0.22, 0.38), detail=4, bump=0.02, metal=1.0)
def fabric(c="#2a2f3a"): return noise_mat("fabric", hexc(c), tuple(x * 1.4 for x in hexc(c)), scale=220, rough=(0.85, 1.0), detail=3, bump=0.3)

def image_mat(name, path, emit=0.0, rough=0.35, coat=0.0, alpha_from_image=False, metal=0.0):
    """Image-textured surface (HTML-rendered textures: screens, cards, papers). emit>0 = glowing screen."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = bsdf(m)
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(path, check_existing=True)
    tx.interpolation = 'Cubic'; tx.extension = 'CLIP'
    link(nt, tx.outputs["Color"], b.inputs["Base Color"])
    if emit:
        link(nt, tx.outputs["Color"], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = emit
    if alpha_from_image:
        link(nt, tx.outputs["Alpha"], b.inputs["Alpha"])
        try: m.surface_render_method = 'BLENDED'
        except Exception: pass
    b.inputs["Roughness"].default_value = rough; b.inputs["Coat Weight"].default_value = coat
    b.inputs["Metallic"].default_value = metal
    return m

# ---------------------------------------------------------------- primitives
def box(size, loc=(0, 0, 0), m=None, bev=0.0, seg=3, name="box", rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot); o = bpy.context.object; o.name = name
    o.scale = size; bpy.ops.object.transform_apply(scale=True)
    if bev: bevel(o, bev, seg)
    if m: o.data.materials.append(m)
    return o

def plane(size, loc=(0, 0, 0), m=None, rot=(0, 0, 0), name="plane"):
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc, rotation=rot); o = bpy.context.object; o.name = name
    o.scale = (size[0], size[1], 1); bpy.ops.object.transform_apply(scale=True)
    if m: o.data.materials.append(m)
    return o

def cyl(r, h, loc=(0, 0, 0), m=None, verts=48, rot=(0, 0, 0), name="cyl", bev=0.0):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, vertices=verts, location=loc, rotation=rot); o = bpy.context.object
    o.name = name
    if bev: bevel(o, bev, 3)
    smooth(o)
    if m: o.data.materials.append(m)
    return o

def sphere(r, loc=(0, 0, 0), m=None, seg=64, name="sphere"):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=seg, ring_count=seg // 2, location=loc); o = bpy.context.object
    o.name = name
    for p in o.data.polygons: p.use_smooth = True
    if m: o.data.materials.append(m)
    return o

def empty(name="empty", loc=(0, 0, 0)):
    o = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(o); o.location = loc
    return o

def parent(child, par):
    child.parent = par; child.matrix_parent_inverse = par.matrix_world.inverted()

# ---------------------------------------------------------------- world + lights
def world(color="#05070b", haze=0.04, haze_color=(1, 1, 1), anis=0.35, strength=1.0):
    sc = bpy.context.scene
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
    nt = w.node_tree
    bg = next(n for n in nt.nodes if n.type == "BACKGROUND"); bg.inputs["Color"].default_value = (*hexc(color), 1)
    bg.inputs["Strength"].default_value = strength
    if haze > 0:
        v = nt.nodes.new("ShaderNodeVolumePrincipled"); v.inputs["Density"].default_value = haze
        v.inputs["Anisotropy"].default_value = anis; v.inputs["Color"].default_value = (*haze_color, 1)
        out = next(n for n in nt.nodes if n.type == "OUTPUT_WORLD"); link(nt, v.outputs[0], out.inputs["Volume"])
    return w

def light(kind, loc, target=(0, 0, 0), energy=100, color="#ffffff", size=0.1, spot=45, blend=0.15, name=None, shadow=True):
    bpy.ops.object.light_add(type=kind, location=loc); L = bpy.context.object
    if name: L.name = name
    L.data.energy = energy; L.data.color = hexc(color) if isinstance(color, str) else color
    if kind == 'AREA': L.data.size = size
    elif kind in ('SPOT', 'POINT'): L.data.shadow_soft_size = size
    elif kind == 'SUN': L.data.angle = size
    if kind == 'SPOT': L.data.spot_size = math.radians(spot); L.data.spot_blend = blend
    L.data.use_shadow = shadow
    if kind != 'POINT': look_at(L, target)
    try: L.data.volume_factor = 1.0
    except Exception: pass
    return L

def blinds(light_obj, target, n=14, gap=0.075, depth=0.045, dist=0.45, width=1.4, tilt=35, m=None, roll=0.0):
    """Venetian-blind slats between a light and its target: crisp stripes of light on the set + rays in the haze."""
    lp = Vector(light_obj.location); d = (Vector(target) - lp).normalized()
    c = lp + d * dist
    from mathutils import Quaternion
    root = empty("blinds", c); root.rotation_euler = (d.to_track_quat('Y', 'Z') @ Quaternion((0, 1, 0), math.radians(roll))).to_euler()
    m = m or mat("slat", hexc("#0a0a0a"), 0.9)
    for i in range(n):
        s = box((width, depth, 0.006), (0, 0, 0), m, name=f"slat{i}")
        s.parent = root; s.location = (0, 0, (i - n / 2) * gap); s.rotation_euler = (math.radians(tilt), 0, 0)
        s.visible_camera = False
    return root

# ---------------------------------------------------------------- camera + animation
def camera(loc, target, lens=40, fstop=2.8, focus=None, name="cam"):
    bpy.ops.object.camera_add(location=loc); C = bpy.context.object; C.name = name
    bpy.context.scene.camera = C
    C.data.lens = lens; C.data.sensor_width = 36; C.data.clip_start = 0.01; C.data.clip_end = 500
    look_at(C, target)
    C.data.dof.use_dof = fstop is not None
    if fstop: C.data.dof.aperture_fstop = fstop; C.data.dof.aperture_blades = 7
    if isinstance(focus, bpy.types.Object): C.data.dof.focus_object = focus
    else: C.data.dof.focus_distance = (Vector(focus or target) - Vector(loc)).length
    return C

def key(obj, path, frame, value=None, interp='BEZIER', ease='AUTO'):
    if value is not None:
        cur = obj.path_resolve(path)
        if hasattr(cur, "__len__") and not isinstance(value, (int, float)):
            for i, v in enumerate(value): cur[i] = v
        else:
            parts = path.rsplit('.', 1)
            tgt = obj.path_resolve(parts[0]) if len(parts) == 2 else obj
            setattr(tgt, parts[-1], value)
    obj.keyframe_insert(data_path=path, frame=frame)
    ad = obj.animation_data
    if ad and ad.action:
        for fc in _fcurves(ad.action):
            if fc.data_path == path:
                for kp in fc.keyframe_points:
                    if abs(kp.co.x - frame) < 0.01: kp.interpolation = interp; kp.easing = ease

def _fcurves(action):
    try: return list(action.fcurves)
    except Exception:
        out = []
        for layer in action.layers:
            for strip in layer.strips:
                for cb in strip.channelbags: out += list(cb.fcurves)
        return out

def drift(obj, amount=0.004, speed=60, seed=1, rot=0.0015):
    """Subtle handheld 'breathing' on a camera: F-curve noise on location + rotation."""
    if not obj.animation_data or not obj.animation_data.action:
        obj.keyframe_insert("location", frame=1); obj.keyframe_insert("rotation_euler", frame=1)
    for fc in _fcurves(obj.animation_data.action):
        if fc.data_path in ("location", "rotation_euler"):
            n = fc.modifiers.new('NOISE'); n.scale = speed; n.phase = seed * 7 + fc.array_index * 13
            n.strength = amount if fc.data_path == "location" else rot

def ease_frames(f0, f1, n):
    """Evenly spaced key frames (for path moves)."""
    return [f0 + (f1 - f0) * i / (n - 1) for i in range(n)]
