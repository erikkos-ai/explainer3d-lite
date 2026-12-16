# shots.py — "Lost to a unit" (Mars Climate Orbiter, 1999). 35 s demo that uses only the evidence room + props.
import math, bpy
from core import *
from props import *
from sets import void
from film import ease_io, ease_out, ease_in

D = math.radians
ACC = "#7fd0ff"          # the film's accent (cyan) -> light bars + glows
room = lambda: void(warm=ACC)

def probe_model():
    """A simple stand-in spacecraft: gold-foil body, two solar wings, a white dish. ~0.5 m wide. Origin = body centre."""
    root = empty("probe")
    foil = noise_mat("foil", hexc("#8f6420"), hexc("#f4cc6a"), scale=14, rough=(0.12, 0.45), bump=1.2, metal=1.0, distort=1.5)
    body = box((0.16, 0.14, 0.15), (0, 0, 0), foil, bev=0.004, name="body"); parent(body, root)
    cellm = noise_mat("cells", hexc("#141d3a"), hexc("#26386b"), scale=90, stretch=(1, 6, 1), rough=(0.15, 0.3), metal=0.4, coat=0.6)
    for sx in (-1, 1):
        arm = cyl(0.004, 0.06, (sx * 0.11, 0, 0), brushed(), rot=(0, D(90), 0)); parent(arm, root)
        w = box((0.22, 0.12, 0.006), (sx * 0.25, 0, 0), cellm, bev=0.001, name=f"wing{sx}"); parent(w, root)
        fr = box((0.224, 0.124, 0.004), (sx * 0.25, 0, -0.002), brushed("#c9ccd1")); parent(fr, root)
    stem = cyl(0.012, 0.04, (0, 0, 0.09), brushed("#b9bcc2")); parent(stem, root)
    dish = sphere(0.085, (0, 0, 0.115), mat("dish", hexc("#e9e6df"), 0.35), name="dish"); dish.scale = (1, 1, 0.22); parent(dish, root)
    feed = cyl(0.004, 0.06, (0, 0, 0.15), brushed()); parent(feed, root)
    for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):          # thruster nozzles + a silver instrument box
        nz = cyl(0.012, 0.025, (sx * 0.05, sy * 0.045, -0.085), brushed("#5c6068")); parent(nz, root)
    ib = box((0.06, 0.05, 0.04), (0.05, -0.075, 0.03), brushed("#c9ccd1"), bev=0.002); parent(ib, root)
    return root

def probe(ctx):
    room()
    p = probe_model(); p.location = (0, 0.1, 0.24); p.scale = (1.5, 1.5, 1.5)
    ctx.animate(p, "rotation_euler", [(0, (D(-28), D(8), D(-18))), (ctx.dur, (D(-28), D(8), D(-8)))], ease=ease_io)
    T = ctx.dur
    if ctx.args.get("close"):
        ctx.camera([(0, (0.75, -0.5, 0.2), (0.0, 0.1, 0.3)), (T, (0.62, -0.62, 0.22), (0.0, 0.1, 0.3))], lens=40, fstop=3.0)
    else:
        ctx.camera([(0, (-0.75, -1.0, 0.42), (0, 0.1, 0.24)), (T, (-0.5, -0.78, 0.36), (0, 0.1, 0.24))], lens=38, fstop=3.2)

def status(ctx):
    room()
    s = slab(ctx.tex("status.png"), 0.7, 0.43, 0.016, edge="#7fd0ff"); s.location = (0, 0.05, 0); s.rotation_euler.z = D(6)
    T = ctx.dur
    if ctx.args.get("end"):
        ctx.camera([(0, (0.3, -0.7, 0.32), (0.0, 0.05, 0.0)), (T, (0.5, -1.15, 0.6), (0.0, 0.05, 0.0))], lens=40, fstop=3.0)
    else:
        ctx.camera([(0, (0.35, -0.8, 0.38), (0.0, 0.05, 0.0)), (T, (0.15, -0.68, 0.32), (-0.03, 0.06, 0.0))], lens=38, fstop=2.6)

def altitude(ctx):
    """Digit tiles with the orbit height; ok = cream tiles, else the tiles sink and turn red."""
    room()
    ok = ctx.args.get("ok", True)
    glyph = cream() if ok else mat("redg", hexc("#ee5f55"), 0.35, emit=hexc("#ee5f55"), estr=1.5)
    t = digit_tiles(ctx.args.get("n", "150"), 0.16, glyph_m=glyph); t.location = (0, 0.05, 0)
    u = text3d("KM", 0.06, 0.008, fnt="JetBrainsMono-Bold.ttf", m=cream(), name="km"); u.location = (0.31, -0.06, 0.0)
    if not ok:
        ctx.animate(t, "location", [(0, (0, 0.05, 0.03)), (ctx.dur * 0.5, (0, 0.05, 0.03)), (ctx.dur * 0.5 + 0.5, (0, 0.05, -0.012))], ease=ease_in)
    T = ctx.dur
    ctx.camera([(0, (-0.12, -0.62, 0.62), (0.04, 0.0, 0.0)), (T, (0.04, -0.5, 0.52), (0.05, 0.0, 0.0))], lens=40, fstop=3.2)

def signal(ctx):
    room()
    t_off = ctx.w("drops", default=0.4)
    a = glass_panel(0.3, 0.4, ctx.tex("ok.png"), edge="#7fd0ff", name="ok"); a.location = (0, 0.05, 0.2); a.rotation_euler = (D(90), 0, 0)
    b = glass_panel(0.3, 0.4, ctx.tex("lost.png"), edge="#ee5f55", name="lost"); b.location = (0, 0.05, 0.2); b.rotation_euler = (D(90), 0, 0)
    ctx.animate(a, "scale", [(0, (1, 1, 1)), (t_off, (1, 1, 1)), (t_off + 0.1, (1, 0.001, 1))], ease=lambda u: u)
    ctx.animate(b, "scale", [(0, (1, 0.001, 1)), (t_off + 0.08, (1, 0.001, 1)), (t_off + 0.2, (1, 1, 1))], ease=ease_out)
    T = ctx.dur
    ctx.camera([(0, (-0.3, -0.9, 0.24), (0, 0.05, 0.2)), (T, (-0.1, -0.75, 0.22), (0, 0.05, 0.2))], lens=42, fstop=2.6)

def docs(ctx):
    """Two orders side by side: Team A (pounds, cream) and Team B (newtons, navy). side=a/b = which one the camera reads."""
    room()
    a = paper(ctx.tex("doc_a.png"), 0.42, 0.3, "docA", curl=0.01); a.location = (-0.24, 0.05, 0.001); a.rotation_euler.z = D(6)
    b = paper(ctx.tex("doc_b.png"), 0.42, 0.3, "docB", curl=0.01); b.location = (0.24, 0.02, 0.001); b.rotation_euler.z = D(-5)
    T = ctx.dur; x = -0.24 if ctx.args.get("side", "a") == "a" else 0.24
    ctx.camera([(0, (x - 0.08, -0.42, 0.34), (x, 0.03, 0.0)), (T, (x + 0.02, -0.33, 0.27), (x, 0.03, 0.0))], lens=42, fstop=2.6)

def cost(ctx):
    room()
    s = slab(ctx.tex("cost.png"), 0.62, 0.38, 0.016, edge="#7fd0ff"); s.location = (0.1, 0.55, 0); s.rotation_euler.z = D(-4)
    n = text3d("$327M", 0.2, 0.06, m=gold(), align='CENTER', name="num"); n.location = (0, -0.1, 0.0); n.rotation_euler.x = D(90)
    light('AREA', (0.2, -1.2, 0.5), (0, -0.1, 0.1), energy=60, color="#fff1da", size=0.8)
    t_l = ctx.w("lost", default=ctx.dur * 0.7)
    ctx.animate(n, "rotation_euler", [(0, (D(90), 0, 0)), (t_l, (D(90), 0, 0)), (t_l + 0.7, (D(4), 0, 0))], ease=ease_in)
    T = ctx.dur
    ctx.camera([(0, (-0.25, -1.05, 0.16), (0, -0.05, 0.1)), (T, (-0.08, -0.9, 0.2), (0, -0.05, 0.08))], lens=38, fstop=4.0)
