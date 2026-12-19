"""Render preview pictures of the Option C model with Blender (Workbench engine), from 3D-model/model.json.

    /Applications/Blender.app/Contents/MacOS/Blender -b -P scripts/render_model.py -- 3D-model
writes 3D-model/preview_*.png
"""
import json
import math
import os
import sys

import bpy
import bmesh
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["3D-model"]
OUT = argv[0]
with open(os.path.join(OUT, "model.json")) as f:
    MEMBERS = json.load(f)

FT = 1 / 12.0
COL = {"concrete": (0.80, 0.80, 0.78), "steel": (0.40, 0.42, 0.45), "cmu": (0.60, 0.55, 0.48), "grout": (0.42, 0.43, 0.47), "drywall": (0.95, 0.95, 0.93), "pt": (0.52, 0.62, 0.40),
       "lumber": (0.93, 0.79, 0.52), "lvl": (0.92, 0.55, 0.18), "truss": (0.86, 0.69, 0.43), "foam": (0.65, 0.82, 0.95),
       "osb": (0.78, 0.67, 0.47), "plywood": (0.86, 0.75, 0.55), "decking": (0.60, 0.52, 0.38),
       "siding": (0.62, 0.20, 0.17), "roof": (0.30, 0.32, 0.34), "frame": (0.95, 0.95, 0.94), "glass": (0.55, 0.68, 0.78),
       "door": (0.90, 0.90, 0.88), "lattice": (0.74, 0.66, 0.50), "ground": (0.55, 0.60, 0.45), "pvc": (0.93, 0.93, 0.90),
       "vent": (0.70, 0.55, 0.85), "cold": (0.15, 0.40, 0.95), "hot": (0.90, 0.15, 0.12), "duct": (0.70, 0.75, 0.80),
       "exhaust": (0.60, 0.60, 0.62), "equipment": (0.82, 0.84, 0.86), "device": (0.98, 0.85, 0.15),
       "wire": (1.0, 0.76, 0.10), "wire240": (1.0, 0.48, 0.10), "feeder": (0.12, 0.12, 0.12), "black": (0.10, 0.10, 0.11),
       "tile": (0.55, 0.45, 0.38), "gas": (0.95, 0.85, 0.20)}


def boxes_minus_holes(mn, mx, holes):
    """split a box with rectangular through-holes into boxes (grid decomposition in the two long axes)"""
    dims = [mx[i] - mn[i] for i in range(3)]
    thin = dims.index(min(dims))
    ax = [i for i in range(3) if i != thin]
    cuts = [sorted({mn[a], mx[a]} | {min(max(h[a], mn[a]), mx[a]) for h in holes} | {min(max(h[a + 3], mn[a]), mx[a]) for h in holes}) for a in ax]
    out = []
    for i in range(len(cuts[0]) - 1):
        for j in range(len(cuts[1]) - 1):
            a0, a1 = cuts[0][i], cuts[0][i + 1]
            b0, b1 = cuts[1][j], cuts[1][j + 1]
            ca, cb = (a0 + a1) / 2, (b0 + b1) / 2
            inside = any(h[ax[0]] <= ca <= h[ax[0] + 3] and h[ax[1]] <= cb <= h[ax[1] + 3] for h in holes)
            if inside or a1 - a0 < 1e-6 or b1 - b0 < 1e-6:
                continue
            lo, hi = list(mn), list(mx)
            lo[ax[0]], hi[ax[0]], lo[ax[1]], hi[ax[1]] = a0, a1, b0, b1
            out.append((lo, hi))
    return out


def add_box(bm, lo, hi):
    x0, y0, z0 = [v * FT for v in lo]
    x1, y1, z1 = [v * FT for v in hi]
    vs = [bm.verts.new(p) for p in [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]]
    for f in [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]:
        bm.faces.new([vs[i] for i in f])


def add_prism(bm, m):
    pts = m["pts"]
    n = len(pts)
    if m["plane"] == "yz":
        P = lambda a, u, v: (a * FT, u * FT, v * FT)
    elif m["plane"] == "xy":
        P = lambda a, u, v: (u * FT, v * FT, a * FT)
    else:
        P = lambda a, u, v: (u * FT, a * FT, v * FT)
    v0 = [bm.verts.new(P(m["a0"], u, v)) for u, v in pts]
    v1 = [bm.verts.new(P(m["a1"], u, v)) for u, v in pts]
    try:
        bm.faces.new(v0[::-1])
        bm.faces.new(v1)
    except ValueError:
        pass
    for i in range(n):
        j = (i + 1) % n
        try:
            bm.faces.new([v0[i], v0[j], v1[j], v1[i]])
        except ValueError:
            pass


def add_cyl(bm, m, seg=16):
    x, y = m["c"]
    r = m["r"]
    bot, top = [], []
    for k in range(seg):
        a = 2 * math.pi * k / seg
        bot.append(bm.verts.new(((x + r * math.cos(a)) * FT, (y + r * math.sin(a)) * FT, m["z0"] * FT)))
        top.append(bm.verts.new(((x + r * math.cos(a)) * FT, (y + r * math.sin(a)) * FT, m["z1"] * FT)))
    bm.faces.new(bot[::-1])
    bm.faces.new(top)
    for k in range(seg):
        j = (k + 1) % seg
        bm.faces.new([bot[k], bot[j], top[j], top[k]])


def add_tube(bm, m, seg=10):
    a = Vector([v * FT for v in m["p0"]])
    b = Vector([v * FT for v in m["p1"]])
    d = b - a
    if d.length < 1e-6:
        return
    n = d.normalized()
    u = n.orthogonal().normalized()
    w = n.cross(u)
    r = m["r"] * FT
    ra, rb = [], []
    for k in range(seg):
        t = 2 * math.pi * k / seg
        off = u * math.cos(t) * r + w * math.sin(t) * r
        ra.append(bm.verts.new(a + off))
        rb.append(bm.verts.new(b + off))
    for k in range(seg):
        j = (k + 1) % seg
        bm.faces.new([ra[k], ra[j], rb[j], rb[k]])


def build(select):
    """one object per material for the members select() accepts"""
    for o in list(bpy.data.objects):
        if o.type == "MESH":
            bpy.data.objects.remove(o, do_unlink=True)
    per = {}
    for m in MEMBERS:
        if not select(m):
            continue
        bm = per.setdefault(m["mat"], bmesh.new())
        k = m["kind"]
        if k == "box":
            add_box(bm, m["min"], m["max"])
        elif k == "cutbox":
            hs_ = m["holes"]
            if m["name"].startswith(("CMU block", "Bond-beam block")):      # block cores are hidden inside: only openings and sleeves
                t_ = 0 if m["max"][0] - m["min"][0] < m["max"][1] - m["min"][1] else 1
                hs_ = [h for h in hs_ if h[t_] <= m["min"][t_] + 0.01 and h[t_ + 3] >= m["max"][t_] - 0.01]
            for lo, hi in boxes_minus_holes(m["min"], m["max"], hs_):
                add_box(bm, lo, hi)
        elif k == "prism":
            add_prism(bm, m)
        elif k == "cyl":
            add_cyl(bm, m)
        elif k == "tube":
            add_tube(bm, m)
    for mat, bm in per.items():
        me = bpy.data.meshes.new(mat)
        bm.to_mesh(me)
        bm.free()
        ob = bpy.data.objects.new(mat, me)
        bpy.context.scene.collection.objects.link(ob)
        mt = bpy.data.materials.get(mat) or bpy.data.materials.new(mat)
        c = COL.get(mat, (0.8, 0.8, 0.8))
        mt.diffuse_color = (c[0], c[1], c[2], 0.55 if mat == "glass" else 1.0)
        ob.data.materials.append(mt)


def camera(loc, target, lens=32):
    cam = bpy.data.objects.get("Cam")
    if cam is None:
        cd = bpy.data.cameras.new("Cam")
        cam = bpy.data.objects.new("Cam", cd)
        bpy.context.scene.collection.objects.link(cam)
    cam.location = Vector(loc)
    d = Vector(target) - Vector(loc)
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    cam.data.clip_end = 1000
    bpy.context.scene.camera = cam


def render(name):
    sc = bpy.context.scene
    sc.render.filepath = os.path.join(OUT, f"preview_{name}.png")
    bpy.ops.render.render(write_still=True)
    print("wrote", sc.render.filepath)


sc = bpy.context.scene
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
sc.render.engine = "BLENDER_WORKBENCH"
sh = sc.display.shading
sh.light = "STUDIO"
sh.color_type = "MATERIAL"
sh.show_cavity = True
sh.show_object_outline = True
sh.show_shadows = True
sc.render.resolution_x, sc.render.resolution_y = 1800, 1200
sc.render.film_transparent = False
sc.view_settings.view_transform = "Standard"
try:
    sc.world.color = (0.93, 0.95, 0.97)
except Exception:
    pass

C = (34.0, 16.0, 6.0)        # about the middle of the building, feet
# framing views: no finishes and no systems. The chimney's wall thimble, roof brace and flashing go with the chimney
# (drawn alone, the brace kit floats over the roof like a stray pipe)
frame_only = lambda m: (m["group"].split("/")[0] not in ("Envelope", "Openings", "Plumbing", "HVAC", "Electrical", "Wiring", "Wood stove")
                        and not m["group"].startswith("Hardware/Chimney"))

build(frame_only)
camera((84, -46, 52), C, lens=30)
render("1_framing_from_southeast")

build(lambda m: frame_only(m) and not m["group"].startswith(("Sheathing/Roof", "Roof", "Sheathing/Walls", "Sheathing/Gables")))
camera((70, -38, 62), (30, 16, 2), lens=30)
render("2_walls_and_floor_from_above")

build(lambda m: m["group"].startswith(("Foundation", "Floor/Girders", "Porches/East/Girders", "Porches/Front/Girders", "Porches/East/Posts", "Porches/Front/Posts")))
camera((66, -34, 40), (30, 16, -1), lens=30)
render("3_foundation_and_girders")

MEMBERS.append(dict(group="Ground", name="Ground", nom="", mat="ground", kind="box", min=[-600, -600, -0.6], max=[1450, 1000, -0.05]))
build(lambda m: not m["group"].startswith(("Foundation/Footings", "Foundation/Piers", "Foundation/Saddles")) or m["mat"] == "x")
camera((-26, -62, 16), (30, 14, 8), lens=34)
render("4_finished_from_southwest")
camera((96, -30, 12), (40, 16, 7), lens=32)
render("5_finished_east_porch")

build(lambda m: m["group"].startswith(("Plumbing", "HVAC", "Foundation/Piers", "Floor/Girders")) or m["group"] == "Ground")
camera((62, -34, 42), (30, 18, 4), lens=30)
render("6_plumbing_and_ducts")

build(lambda m: m["group"].startswith(("Wiring", "Electrical", "Floor/Girders", "Foundation/Piers")) or m["group"] == "Ground")
camera((62, -34, 42), (30, 18, 4), lens=30)
render("7_wiring")
