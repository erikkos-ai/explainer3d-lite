# film.py — runs ONE shot of a story inside Blender and renders its frames (resumable).
#   blender -b --factory-startup -P engine/film.py -- <story_dir> <shot_id> <quality> [from_frame to_frame] [--still=sec]
# The story's shots.py defines functions named like the shot ids: def city(ctx): ...  (build the scene + animate).
import bpy, sys, os, json, math, importlib.util, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import core
from mathutils import Vector

def ease_io(u): u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)
def ease_out(u): u = max(0.0, min(1.0, u)); return 1 - (1 - u) ** 3
def ease_in(u): u = max(0.0, min(1.0, u)); return u ** 3
def lerp(a, b, u): return [x + (y - x) * u for x, y in zip(a, b)] if hasattr(a, "__len__") else a + (b - a) * u

class Ctx:
    """What a shot function gets. Times are seconds from the start of THIS shot."""
    def __init__(self, story, shot, plan, timing, quality, aspect):
        self.story, self.id, self.quality, self.aspect = story, shot["id"], quality, aspect
        self.fps = plan["fps"]; self.s, self.e = shot["s"], shot["e"]; self.dur = self.e - self.s
        self.frames = shot["frames"]; self.shot = shot; self.plan = plan
        self.words = [w for w in plan.get("words", []) if self.s - 0.5 <= w["s"] <= self.e + 0.5]
        self.args = shot.get("args", {})
        self.dir = story
    def F(self, t):            # seconds-in-shot -> Blender frame number (1-based)
        return 1 + t * self.fps
    def w(self, word, nth=0, end=False, default=None):
        """Time (in shot seconds) the voice says `word` (case-insensitive prefix match). default if not found."""
        k = word.lower().strip(); hits = [x for x in self.words if x["w"].lower().strip(".,!?:;\"'").startswith(k)]
        if len(hits) > nth: return (hits[nth]["e"] if end else hits[nth]["s"]) - self.s
        return default if default is not None else 0.0
    def tex(self, rel):        # path to a texture the story pre-rendered (stories/<x>/tex/...)
        return os.path.join(self.dir, "tex", rel)

    # ---- camera rig: camera follows `cam` keys, looks at an empty that follows `look` keys; focus = the empty
    def camera(self, keys, lens=40, fstop=2.8, roll=0.0, drift=0.003, ease=ease_io, lens_keys=None, focus_offset=0.0):
        """keys: [(t, (x,y,z) cam, (x,y,z) target), ...] in shot seconds. Piecewise eased between keys,
        baked to every frame (no Bezier overshoot). drift adds a soft handheld breathe."""
        C = core.camera(keys[0][1], keys[0][2], lens=lens, fstop=fstop)
        tgt = core.empty("cam_target", keys[0][2])
        con = C.constraints.new('TRACK_TO'); con.target = tgt; con.track_axis = 'TRACK_NEGATIVE_Z'; con.up_axis = 'UP_Y'
        C.data.dof.focus_object = tgt
        n = self.frames
        for i in range(n + 1):
            t = i / self.fps
            j = max([k for k in range(len(keys)) if keys[k][0] <= t] or [0])
            if j >= len(keys) - 1: cp, tp = keys[-1][1], keys[-1][2]
            else:
                (t0, c0, g0), (t1, c1, g1) = keys[j], keys[j + 1]
                u = ease((t - t0) / max(1e-6, t1 - t0)); cp, tp = lerp(c0, c1, u), lerp(g0, g1, u)
            if drift:
                ph = t * 0.9
                cp = [cp[0] + drift * math.sin(ph * 1.3 + 0.4), cp[1] + drift * 0.6 * math.sin(ph * 0.9 + 1.7), cp[2] + drift * 0.8 * math.sin(ph * 1.1 + 2.9)]
            C.location = cp; C.keyframe_insert("location", frame=i + 1)
            tgt.location = tp; tgt.keyframe_insert("location", frame=i + 1)
            if lens_keys:
                C.data.lens = interp(lens_keys, t, ease); C.data.keyframe_insert("lens", frame=i + 1)
        if roll: C.rotation_euler.z = roll
        linear(C); linear(tgt); linear(C.data)
        return C, tgt

    def animate(self, obj, path, keys, ease=ease_io, index=None):
        """Bake keys [(t, value), ...] onto obj.path for every frame of the shot (values may be tuples)."""
        for i in range(self.frames + 1):
            v = interp(keys, i / self.fps, ease)
            target, attr = resolve(obj, path)
            if index is None: setattr(target, attr, v)
            else:
                arr = getattr(target, attr); arr[index] = v
            obj.keyframe_insert(path, frame=i + 1, index=-1 if index is None else index)
        linear(obj)

def interp(keys, t, ease=ease_io):
    if t <= keys[0][0]: return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t <= t1:
            u = ease((t - t0) / max(1e-6, t1 - t0)); return lerp(v0, v1, u)
    return keys[-1][1]

def resolve(obj, path):
    parts = path.split(".")
    tgt = obj
    for p in parts[:-1]: tgt = getattr(tgt, p)
    return tgt, parts[-1]

def linear(idb):
    ad = getattr(idb, "animation_data", None)
    if not ad or not ad.action: return
    for fc in core._fcurves(ad.action):
        for k in fc.keyframe_points: k.interpolation = 'LINEAR'

def main():
    a = sys.argv[sys.argv.index("--") + 1:]
    story, sid, quality = a[0], a[1], a[2]
    opts = {x.split("=")[0][2:]: x.split("=")[1] for x in a if x.startswith("--") and "=" in x}
    rng = [int(x) for x in a[3:5] if not x.startswith("--")] if len(a) > 3 else []
    plan = json.load(open(os.path.join(story, "plan.json")))
    timing = {}
    shot = next(s for s in plan["shots"] if s["uid"] == sid)
    aspect = tuple(plan.get("aspect", [16, 9]))
    spec = importlib.util.spec_from_file_location("shots", os.path.join(story, "shots.py"))
    mod = importlib.util.module_from_spec(spec); sys.path.insert(0, story); spec.loader.exec_module(mod)
    core.reset(); sc = core.setup(fps=plan["fps"], quality=quality, aspect=aspect)
    ctx = Ctx(story, shot, plan, timing, quality, aspect)
    getattr(mod, shot["id"])(ctx)
    sc.frame_start, sc.frame_end = 1, max(1, ctx.frames)
    outdir = os.path.join(story, "render", quality, sid); os.makedirs(outdir, exist_ok=True)
    if "still" in opts:
        sc.frame_set(int(round(ctx.F(float(opts["still"])))))
        sc.render.filepath = opts.get("out", os.path.join(outdir, "still.png")); bpy.ops.render.render(write_still=True); return
    f0, f1 = (rng + [1, ctx.frames])[:2] if rng else (1, ctx.frames)
    t0 = time.time(); n = 0
    for f in range(f0, f1 + 1):
        p = os.path.join(outdir, f"f_{f:04d}.png")
        if os.path.exists(p) and os.path.getsize(p) > 0: continue
        sc.frame_set(f); sc.render.filepath = p; bpy.ops.render.render(write_still=True); n += 1
    print(f"SHOT_DONE {sid} frames {f0}-{f1} rendered {n} in {time.time() - t0:.1f}s")

if __name__ == "__main__":
    main()
