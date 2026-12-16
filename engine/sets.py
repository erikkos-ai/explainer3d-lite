# sets.py — the recurring worlds. Each set builds floor/walls/lights/haze and returns anchor info.
import bpy, math
from mathutils import Vector
from core import (mat, hexc, world, light, blinds, box, plane, cyl, sphere, empty, parent, link, bsdf, wood, fabric, noise_mat)

PAL = dict(navy="#1b2333", navy2="#243049", ink="#0d121c", amber="#f0b450", cream="#eadcc0", red="#e8635a",
           white="#f4f1ea", green="#46c58a", steel="#8b95a7")

def grid_floor_mat(base="#1e2635", line="#171d29", tile=0.16, gloss=0.45, name="gridfloor"):
    """Dark navy floor with faint rounded 'keyboard' tiles (the evidence-room floor)."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = bsdf(m)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    br = nt.nodes.new("ShaderNodeTexBrick"); br.offset = 0.0; br.squash = 1.0
    br.inputs["Scale"].default_value = 1.0 / tile; br.inputs["Mortar Size"].default_value = 0.05
    br.inputs["Mortar Smooth"].default_value = 0.6; br.inputs["Brick Width"].default_value = 1.0; br.inputs["Row Height"].default_value = 0.72
    br.inputs["Color1"].default_value = (*hexc(base), 1); br.inputs["Color2"].default_value = (*hexc(base), 1)
    br.inputs["Mortar"].default_value = (*hexc(line), 1)
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3.0; nz.inputs["Detail"].default_value = 3
    rr = nt.nodes.new("ShaderNodeMapRange"); rr.inputs["To Min"].default_value = gloss - 0.08; rr.inputs["To Max"].default_value = gloss + 0.12
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.0; bp.inputs["Distance"].default_value = 0.001
    link(nt, tc.outputs["Object"], br.inputs["Vector"]); link(nt, br.outputs["Color"], b.inputs["Base Color"])
    link(nt, tc.outputs["Object"], nz.inputs["Vector"]); link(nt, nz.outputs["Fac"], rr.inputs["Value"])
    link(nt, rr.outputs["Result"], b.inputs["Roughness"])
    link(nt, br.outputs["Fac"], bp.inputs["Height"]); link(nt, bp.outputs["Normal"], b.inputs["Normal"])
    b.inputs["Specular IOR Level"].default_value = 0.5
    return m

def streak_light(direction, target, color, energy, bars=6, pitch=0.16, bar_w=0.04, span=1.2, far=30.0, soft=0.02, spread=None, wd=7.0):
    """Signature light bars: PARALLEL bright bars raking across the floor (like low sun through blinds).
    A spot lamp `far` metres away along `direction` (a vector pointing FROM the light TO the target) shines through
    vertical slits 1.5 m before the target, so the rays are almost parallel. bars = number of slits, pitch = spacing
    between bars on the floor, bar_w = bar width, span = how long the window is (taller window = longer bars).
    Works with world haze (sun lamps do not). Occluders are invisible to the camera."""
    d = Vector(direction).normalized(); t = Vector(target)
    lp = t - d * far
    ang = spread or 2 * math.degrees(math.atan2(max(bars * pitch, span) * 0.62, far))
    L = light('SPOT', tuple(lp), tuple(t), energy=energy, color=color, size=soft, spot=ang, blend=0.35)
    c = t - d * wd
    root = empty("window", c); root.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    occ = mat("occ", hexc("#000000"), 1.0)
    W = bars * pitch; H = span; big = 40.0
    def blk(x0, x1, y0, y1):
        b = box((x1 - x0, y1 - y0, 0.004), (0, 0, 0), occ, name="occ")
        b.parent = root; b.location = ((x0 + x1) / 2, (y0 + y1) / 2, 0); b.visible_camera = False
        for k in ("visible_glossy", "visible_diffuse", "visible_transmission", "visible_volume_scatter"):
            try: setattr(b, k, False)
            except Exception: pass
    blk(-big, big, H / 2, big); blk(-big, big, -big, -H / 2)
    blk(-big, -W / 2, -H / 2, H / 2); blk(W / 2, big, -H / 2, H / 2)
    for i in range(bars):
        x0 = -W / 2 + i * pitch + bar_w; x1 = -W / 2 + (i + 1) * pitch
        if x1 > x0: blk(x0, x1, -H / 2, H / 2)
    return L

def void(floor=None, haze=0.0, amber=True, white=True, fill=0.6, bg="#18202e", streak_dir=1.0, tile=0.14, warm="#ffb85a", bars=1.0):
    """The evidence room: endless navy floor, soft navy fill, parallel amber + white light bars raking across it.
    Subject area ~ 1 m around the origin. streak_dir flips which side the bars come from.
    bars = brightness of the light bars (0.6 for shots where paper/text lies in them, so the text keeps its contrast).
    warm = colour of the main bars: keep it the film's accent (amber #ffb85a, cyan #7fd0ff, orange #ff9a4a, violet #b99cff)."""
    world(bg, haze=haze, anis=0.4, strength=fill)
    f = plane((60, 60), (0, 0, 0), floor or grid_floor_mat(tile=tile), name="floor")
    s = streak_dir
    if amber:   # low warm sun from back-left: long amber bars running toward front-right
        streak_light((1.0 * s, -0.75, -0.16), (0.25 * s, -0.1, 0), warm, 160000 * bars, bars=6, pitch=0.15, bar_w=0.03, span=0.5)
    if white:   # cool bars from back-right
        streak_light((-1.0 * s, -0.8, -0.18), (-0.3 * s, 0.1, 0), "#e9eef8", 130000 * bars, bars=7, pitch=0.13, bar_w=0.025, span=0.5)
    light('AREA', (0.4, -1.2, 2.6), (0, 0, 0), energy=90, color="#e6e9f2", size=3.0)
    light('AREA', (0.0, 3.5, 1.2), (0, 0, 0.2), energy=45, color="#9fb2e0", size=2.0)
    return f

