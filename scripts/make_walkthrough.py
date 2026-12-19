"""First-person walkthrough of Option C on the lot: writes walkthrough/index.html (three.js from a CDN, so it needs internet).

    .venv/bin/python scripts/make_walkthrough.py walkthrough
The house comes from the same data as the drawings and the 3D model (scripts/model.py, options.py, mep.py); the lot (fences,
trees, drive, road, the kept wing of the old house, the septic tank) is the Cozy Cabin's traced site layout, with this house
in the cabin's spot (4 ft further east so it clears the west tree and the swale).

The interior is dressed as a finished country home: site-finished white oak floors (tile in the wet rooms), wide painted
trim, a shiplap accent wall behind the TV and the master bed, a stone surround and mantel at the wood stove, a shaker kitchen
with soapstone counters, a farmhouse sink and a butcher-block island, rugs, curtains, pictures and furniture.  Every piece is
placed from the plan's fixture list (options.plan_C().items), its rooms, walls, doors and windows, and the light fixtures from
the electrical devices, so it follows the plan when the plan changes.
"""
import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import drafting  # noqa: E402
import mep as E  # noqa: E402
import model as MD  # noqa: E402
import options  # noqa: E402
import structure as S  # noqa: E402
import walls as Wl  # noqa: E402

# lot layout in feet (u along the road fence west to east, v from the road fence north), from the Cozy Cabin project
# (~/Desktop/cozyCabinPlans/scripts/make_walkthrough.py SITE, traced from the aerial photos 2026-12-13)
SITE = dict(
    lot=[238.0, 168.0],
    house_origin=list(E.SITE_ORIGIN),
    road=dict(v=-53.0, width=26.0),
    drive=[[111, -40], [101, 0], [93, 40], [87, 76]],
    spur=[[87, 76], [81, 86]],
    gate=[93.0, 111.0],
    swale=[[46, 92], [48, 104], [48, 148], [54, 156], [70, 158], [104, 158], [118, 150], [124, 148], [140, 148], [150, 155], [200, 159], [228, 163]],   # as on A-0: 10 ft off the tank
    kept_house=dict(u0=153.0, v0=24.0, u1=171.5, v1=59.0, h=10.0),
    tank=list(E.TANK_SITE),
    trees=[
        ['cedar', 24, 169, 13], ['cedar', 18, 139, 19], ['bare', 49, 123, 13], ['cedar', 24, 82, 14], ['bare', 124, 176, 19],
        ['bare', 168, 137, 21], ['bare', 184, 77, 40], ['bare', 229, 170, 17], ['cedar', 28, 27, 22], ['cedar', 66, 3, 25],
        ['cedar', 52, 56, 14], ['cedar', 92, 59, 10], ['oak', 130, -5, 25], ['oak', 171, -23, 30], ['oak', 201, 14, 22],
        ['bare', 234, -2, 15]],
)


def front_walk():
    """concrete front walk like the cabin's: a smooth curve from the end of the gravel turn-out, straight into the front steps"""
    ox, oy = SITE["house_origin"]
    pad = (498.0, -154.0, 582.0, -118.0)
    cx, yf = (pad[0] + pad[2]) / 2, pad[1]
    (au, av), (su, sv) = SITE["spur"][-2], SITE["spur"][-1]
    eu, ev = ox + cx / 12.0, oy + yf / 12.0
    L_ = math.hypot(su - au, sv - av)
    du, dv = (su - au) / L_, (sv - av) / L_
    sv2 = ev - 4.0
    p0, p1, p2, p3 = (su, sv), (su + du * 4.0, sv + dv * 4.0), (eu, sv2 - 4.0), (eu, sv2)
    pts = []
    for i in range(17):
        t = i / 16.0
        pts.append([round((1 - t) ** 3 * p0[k] + 3 * (1 - t) ** 2 * t * p1[k] + 3 * (1 - t) * t * t * p2[k] + t ** 3 * p3[k], 3) for k in range(2)])
    SITE["walk"] = pts + [[round(eu, 3), round(ev, 3)]]
    SITE["walk_width"] = 6.0


# primitives, all in house inches (x east, y north, z up from grade)
BOX, PRISM, TUBE, CYL = [], [], [], []
OBOX, CONE, BLOB, CURT, RUG, PIC, LIGHTS = [], [], [], [], [], [], []
FIRE = {}


def box(x0, y0, z0, x1, y1, z1, mat, xr=0, col=0):
    if abs(x1 - x0) < 0.01 or abs(y1 - y0) < 0.01 or abs(z1 - z0) < 0.01:
        return
    BOX.append([round(min(x0, x1), 2), round(min(y0, y1), 2), round(min(z0, z1), 2), round(max(x0, x1), 2), round(max(y0, y1), 2),
                round(max(z0, z1), 2), mat, xr])


def obox(cx, cy, cz, sx, sy, sz, ang, mat, r=0.0):
    """a box of size sx, sy, sz centred at cx, cy, cz, turned ang radians about z; r > 0 rounds its edges (cushions)"""
    if sx < 0.01 or sy < 0.01 or sz < 0.01:
        return
    OBOX.append([round(cx, 2), round(cy, 2), round(cz, 2), round(sx, 2), round(sy, 2), round(sz, 2), round(ang, 4), round(r, 2), mat])


def cone(x, y, r0, r1, z0, z1, mat, seg=16, open_=0):
    """vertical cylinder / cone: radius r0 at z0, r1 at z1"""
    CONE.append([round(x, 2), round(y, 2), round(r0, 2), round(r1, 2), round(z0, 2), round(z1, 2), mat, seg, open_])


def blob(x, y, z, sx, sy, sz, mat):
    BLOB.append([round(x, 2), round(y, 2), round(z, 2), round(sx, 2), round(sy, 2), round(sz, 2), mat])


def tube(p0, p1, r, mat):
    TUBE.append([[round(v, 2) for v in p0], [round(v, 2) for v in p1], round(r, 2), mat, 0])


def split_holes(mn, mx, holes):
    dims = [mx[i] - mn[i] for i in range(3)]
    thin = dims.index(min(dims))
    ax = [i for i in range(3) if i != thin]
    cuts = [sorted({mn[a], mx[a]} | {min(max(h[a], mn[a]), mx[a]) for h in holes} | {min(max(h[a + 3], mn[a]), mx[a]) for h in holes}) for a in ax]
    out = []
    for i in range(len(cuts[0]) - 1):
        for j in range(len(cuts[1]) - 1):
            a0, a1, b0, b1 = cuts[0][i], cuts[0][i + 1], cuts[1][j], cuts[1][j + 1]
            ca, cb = (a0 + a1) / 2, (b0 + b1) / 2
            if a1 - a0 < 1e-6 or b1 - b0 < 1e-6:
                continue
            if any(h[ax[0]] <= ca <= h[ax[0] + 3] and h[ax[1]] <= cb <= h[ax[1] + 3] for h in holes):
                continue
            lo, hi = list(mn), list(mx)
            lo[ax[0]], hi[ax[0]], lo[ax[1]], hi[ax[1]] = a0, a1, b0, b1
            out.append((lo, hi))
    return out


FF, CEIL = S.FF, E.CEIL
HC = CEIL - FF                 # ceiling height above the finished floor
COLL = []          # 2D colliders [x0, y0, x1, y1] (house inches)


def coll(x0, y0, x1, y1, z0=None, z1=None):
    """a solid you bump into, from z0 to z1 inches above grade (default: floor to ceiling)"""
    z0 = FF if z0 is None else z0
    z1 = CEIL if z1 is None else z1
    COLL.append([round(min(x0, x1), 2), round(min(y0, y1), 2), round(max(x0, x1), 2), round(max(y0, y1), 2), round(z0, 2), round(z1, 2)])


class Fr:
    """a local frame on the plan: origin x, y, turned a radians; local +y points away from the wall the piece stands on"""

    def __init__(s, x, y, a):
        s.x, s.y, s.a = x, y, a
        s.ca, s.sa = math.cos(a), math.sin(a)

    @staticmethod
    def facing(x, y, f):
        return Fr(x, y, math.radians(drafting.ROT[f]))

    def p(s, px, py):
        return (s.x + px * s.ca - py * s.sa, s.y + px * s.sa + py * s.ca)

    def inv(s, X, Y):
        dx, dy = X - s.x, Y - s.y
        return (dx * s.ca + dy * s.sa, -dx * s.sa + dy * s.ca)

    def sub(s, px, py, da=0.0):
        X, Y = s.p(px, py)
        return Fr(X, Y, s.a + da)

    def rect(s, x0, y0, x1, y1):
        pts = [s.p(a, b) for a in (x0, x1) for b in (y0, y1)]
        return (min(q[0] for q in pts), min(q[1] for q in pts), max(q[0] for q in pts), max(q[1] for q in pts))

    def b(s, x0, y0, x1, y1, z0, z1, mat, r=0.0, solid=False):
        cx, cy = s.p((x0 + x1) / 2, (y0 + y1) / 2)
        obox(cx, cy, FF + (z0 + z1) / 2, abs(x1 - x0), abs(y1 - y0), abs(z1 - z0), s.a, mat, r)
        if solid:
            s.coll(x0, y0, x1, y1, z0, z1)

    def coll(s, x0, y0, x1, y1, z0, z1):
        r = s.rect(x0, y0, x1, y1)
        coll(r[0], r[1], r[2], r[3], FF + z0, FF + z1)

    def t(s, a, b, r, mat):
        A, B = s.p(a[0], a[1]), s.p(b[0], b[1])
        tube((A[0], A[1], FF + a[2]), (B[0], B[1], FF + b[2]), r, mat)

    def c(s, px, py, r0, r1, z0, z1, mat, seg=16, open_=0):
        X, Y = s.p(px, py)
        cone(X, Y, r0, r1, FF + z0, FF + z1, mat, seg, open_)

    def bl(s, px, py, z, sx, sy, sz, mat):
        X, Y = s.p(px, py)
        blob(X, Y, FF + z, sx, sy, sz, mat)


# ====================================================================== from the model: envelope, porches, skirt, fascia, MEP
MATMAP = {"siding": "siding", "roof": "roof", "lattice": "lattice", "frame": "frame", "glass": "glass", "cmu": "cmu", "pt": "pt",
          "decking": "decking", "lvl": "lvl", "lumber": "lumber", "osb": "osb", "concrete": "concrete", "pvc": "pvc", "vent": "vent",
          "cold": "cold", "hot": "hot", "duct": "duct", "exhaust": "exhaust", "equipment": "equipment", "device": "device", "steel": "steel",
          "drywall": "ceiling"}
FIXTURES = []      # light fixtures from the electrical devices: (type, x, y, z0, z1)


CEIL_DEV = []      # ceiling-mounted devices (smoke alarms, bath fans, the attic light): (type, x, y, z0)
# the attic (rafters, ceiling joists, ridge board, bracing, the roof deck's underside, the gables' sheathing) and the crawl space (piers, saddles, girders,
# joists, blocking, the subfloor's underside): drawn as built, in raw lumber, plywood and OSB
STRUCT = {"Roof/Great room beam/Posts": None, "Roof/Great room beam": "porchRafter", "Roof/Rafters": "truss", "Roof/Ceiling joists": "truss",
          "Roof/Ridge board": "truss", "Roof/Gable frames": "truss", "Roof/Ceiling openings": "truss",
          "Roof/Trusses": "truss", "Roof/Gable bracing": "truss", "Roof/Porch truss bracing": "truss", "Roof/Partition blocking": "truss", "Roof/Attic stair": "truss",
          "Sheathing/Roof": "roofDeck", "Sheathing/Gables": "osbIn", "Foundation/Piers": "pier", "Foundation/Saddles": "galv",
          "Floor/Girders": "ptWood", "Foundation/Sill": "ptWood", "Floor/Rim": "ptWood", "Floor/Joists": "joist", "Floor/Blocking": "joist", "Floor/Subfloor": "subfloor"}


def xmin_of(m):
    """the west edge of a model part (boxes, and prisms in any plane)"""
    if "min" in m:
        return m["min"][0]
    if m.get("plane") == "yz":
        return m["a0"]
    if m.get("plane") in ("xy", "xz"):
        return min(p[0] for p in m["pts"])
    return -1e9


def from_model(members):
    for m in members:
        g = m["group"]
        sk = next((k for k in STRUCT if g.startswith(k)), None)
        if sk:
            mat = STRUCT[sk]
            if mat is None:
                continue                          # inside a wall
            if sk in ("Roof/Trusses", "Roof/Porch truss bracing", "Sheathing/Roof", "Sheathing/Gables") and xmin_of(m) >= S.L - 0.8:
                # over the open east porch: stained framing and the stained sanded face of the plywood
                mat = "porchPly" if sk.startswith("Sheathing") else "porchRafter"
            if sk == "Floor/Joists" and m["mat"] in ("pt", "lvl"):
                mat = "ptWood" if m["mat"] == "pt" else "lvlRaw"
            if sk == "Floor/Subfloor":
                # only the underside skin: the oak floor sits on it (no coplanar faces with the floor or the wall bottoms)
                box(m["min"][0], m["min"][1], m["min"][2] - 0.05, m["max"][0], m["max"][1], m["min"][2] + 0.2, mat)
                continue
            if m["kind"] == "box":
                box(*m["min"], *m["max"], mat)
            elif m["kind"] == "prism":
                PRISM.append([m["plane"], [[round(a, 3), round(b, 3)] for a, b in m["pts"]], round(m["a0"], 3), round(m["a1"], 3), mat, 0])
            elif m["kind"] == "cyl":
                CYL.append([m["c"][0], m["c"][1], m["r"], max(m["z0"], -1.0), m["z1"], mat, 0])
            continue
        keep = g.startswith(("Envelope", "Openings", "Porches", "Foundation/Stem wall", "Foundation/Bond beam", "Roof/Fascia", "Roof/Rake ladders", "Plumbing", "HVAC",
                             "Electrical/Devices", "Electrical/Panel", "Electrical/Meter", "Wiring", "Wood stove", "Hardware/Chimney", "Supports"))
        if not keep or g == "Foundation/Stem wall footing":
            continue
        if g == "Openings":
            continue                              # windows and doors are drawn in shell(): frames with glass, doors open
        if g.startswith(("HVAC/Air handler", "HVAC/Heat pump", "Plumbing/Water heater", "Electrical/Panel")):
            continue                              # drawn as real equipment in equipment()
        if g == "Electrical/Devices" and m["nom"] in ("L", "LR", "LP", "FAN", "LX", "LV"):
            FIXTURES.append((m["nom"], (m["min"][0] + m["max"][0]) / 2, (m["min"][1] + m["max"][1]) / 2, m["min"][2], m["max"][2]))
            continue                              # drawn as real fixtures in fixtures()
        if g == "Electrical/Devices" and m["min"][2] >= CEIL - 0.01:
            # boxes in the ceiling: drawn as what you see below it (the alarm, the fan grille), never above the drywall
            CEIL_DEV.append((m["nom"], (m["min"][0] + m["max"][0]) / 2, (m["min"][1] + m["max"][1]) / 2, m["min"][2]))
            continue
        if g == "Electrical/Devices" and m["nom"] == "J":
            continue                              # equipment connections: drawn with the equipment they feed
        xr = 1 if g.startswith(("Plumbing", "HVAC", "Wiring", "Supports")) else 0      # hangers, clips and staples show with the pipes in x-ray
        mat = MATMAP.get(m["mat"], "lumber")
        if g.startswith("Wiring"):
            mat = m["mat"]
        if g.startswith(("Wood stove", "Hardware/Chimney")) or g.startswith("Electrical/Meter") or g.startswith("Electrical/Panel"):
            mat = {"concrete": "concrete", "black": "black"}.get(m["mat"], "steel")
            if m["name"].startswith("Hearth"):
                mat = "slate"
            if g.startswith("Wood stove") and m["mat"] == "black":
                mat = "castiron"
            if g == "Wood stove/Pipe" and not m["name"].startswith("Class A"):
                mat = "castiron"                  # black stovepipe inside; the Class A chimney outside stays steel
        if g == "Wood stove" and m["name"].startswith("Wall heat shield"):
            # the non-combustible shield behind the stove, finished as a dry-stacked stone surround, floor to ceiling
            FIRE["shield"] = (m["min"][0], m["max"][0])
            continue
        if g == "Wood stove" and m["name"].startswith("Side wall heat shield"):
            FIRE["side"] = (m["min"][0] - 1.0, m["max"][1])
            continue
        if g.startswith(("Roof/Fascia", "Roof/Rake ladders")):
            mat = "trim"
        if g.startswith(("Porches/East/Posts", "Porches/Front/Posts", "Porches/East/Beams")):
            mat = "post"
        if g.startswith("Porches/East/Closure"):
            mat = "porchPly"
        if g.startswith("Porches/East/Light blocks"):
            mat = "porchRafter"
        if g.startswith("Porches/Front/Beam"):
            mat = "trim"
        if g.startswith("Porches/Front/Roof"):
            # exposed porch roof, no ceiling: stained rafters, ledger and block; the plywood's stained sanded face above them
            mat = "porchPly" if m["mat"] == "osb" else ("trim" if m["name"] == "Beam ply" else "porchRafter")
        if g.startswith(("Porches/East/Girders", "Porches/Front/Girders", "Porches/East/Joists", "Porches/Front/Joists")):
            mat = "girder"
        if g.startswith("Porches/East/Decking"):
            mat = "deckNS"
        if g.startswith("Porches/Front/Decking") or (g.endswith("Steps") and m["name"] == "Step tread"):
            mat = "deckEW"
        if g.endswith("Steps") and m["name"] == "Stringer":
            mat = "girder"
        k = m["kind"]
        if k == "box":
            box(*m["min"], *m["max"], mat, xr)
        elif k == "cutbox":
            hs_ = m["holes"]
            if m["name"].startswith(("CMU block", "Bond-beam block")):      # the block's cores stay hidden: only openings and sleeves show
                t_ = 0 if m["max"][0] - m["min"][0] < m["max"][1] - m["min"][1] else 1
                hs_ = [h for h in hs_ if h[t_] <= m["min"][t_] + 0.01 and h[t_ + 3] >= m["max"][t_] - 0.01]
            for lo, hi in split_holes(m["min"], m["max"], hs_):
                box(*lo, *hi, mat, xr)
        elif k == "prism":
            PRISM.append([m["plane"], [[round(a, 2), round(b, 2)] for a, b in m["pts"]], round(m["a0"], 2), round(m["a1"], 2), mat, xr])
        elif k == "tube":
            TUBE.append([[round(v, 1) for v in m["p0"]], [round(v, 1) for v in m["p1"]], round(m["r"], 2), mat, xr])
        elif k == "cyl":
            CYL.append([m["c"][0], m["c"][1], m["r"], m["z0"], m["z1"], mat, xr])
        if g.startswith(("Porches/East/Posts", "Porches/Front/Posts")):
            coll(m["min"][0], m["min"][1], m["max"][0], m["max"][1], m["min"][2], m["max"][2])
        if g == "Wood stove" and m["name"] == "Wood stove body":
            coll(m["min"][0], m["min"][1], m["max"][0], m["max"][1], FF, m["max"][2])
            FIRE["body"] = (m["min"], m["max"])
        if g == "Wood stove" and m["name"].startswith("Hearth"):
            FIRE["hearth"] = (m["min"], m["max"])


# ====================================================================== plan geometry helpers: obstacles, marching, rooms
PLAN = None
OBST = []          # plan rectangles that block decor: walls, door swings, furniture footprints
WALLR = []         # walls only (interior walls + the exterior wall bands), for marching along a face


def ext_bands():
    L, D = S.L, S.D
    return [(-1.0, -1.0, L + 1, 6.5), (-1.0, D - 6.5, L + 1, D + 1), (-1.0, -1.0, 6.5, D + 1), (L - 6.5, -1.0, L + 1, D + 1)]


def inside(px, py, r, pad=0.0):
    return r[0] - pad < px < r[2] + pad and r[1] - pad < py < r[3] + pad


def overlaps(a, b, pad=0.0):
    return a[0] < b[2] + pad and b[0] < a[2] + pad and a[1] < b[3] + pad and b[1] < a[3] + pad


def free(r, ignore=()):
    return not any(overlaps(r, o) for o in OBST if o not in ignore)


def march(x, y, dx, dy, maxd=400.0, rects=None, step=0.5):
    """distance from (x, y) along (dx, dy) to the first wall (or rect) hit"""
    rects = WALLR if rects is None else rects
    d = 0.0
    while d < maxd:
        d += step
        if any(inside(x + dx * d, y + dy * d, r) for r in rects):
            return d - step
    return maxd


def room_at(x, y):
    """(name, clear rect) of the plan room containing the point; the open great room when none"""
    best = None
    for (nm, r) in CLOSETS:
        if r[0] <= x <= r[2] and r[1] <= y <= r[3]:
            return nm, r
    for rm in PLAN.rooms:
        r = rm["r"]
        if r[0] <= x <= r[2] and r[1] <= y <= r[3]:
            a = (r[2] - r[0]) * (r[3] - r[1])
            if best is None or a < best[0]:
                best = (a, rm["name"].replace("\n", " "), PLAN.clear(r))
    if best:
        return best[1], best[2]
    if 0 <= x <= S.L and 0 <= y <= S.D:
        return "GREAT ROOM", GREAT
    return "OUTSIDE", None


GREAT = None
CLOSETS = []       # closets that are not rooms of their own on the plan (the coat closet, bedroom 3's): (name, clear rect)


def footprint(kind, x, y, f, kw):
    F = Fr.facing(x, y, f)
    w = kw.get("w")
    R = {"bed": (-(w or 60) / 2 - 1, 0, (w or 60) / 2 + 1, kw.get("l", 80)), "sofa": (-(w or 84) / 2, 0, (w or 84) / 2, max(36, kw.get("ret", 36))),
         "chair": (-18, -18, 18, 18), "ctable": (-(w or 40) / 2, -kw.get("d", 40) / 2, (w or 40) / 2, kw.get("d", 40) / 2),
         "table": (-(w or 72) / 2 - 16, -kw.get("d", 42) / 2 - 15, (w or 72) / 2 + 16, kw.get("d", 42) / 2 + 15),
         "tv": (-30, 0, 30, 16), "piano": (-30, 0, 30, 50), "buffet": (-30, 0, 30, 21), "dresser": (-(w or 50) / 2, 0, (w or 50) / 2, 20),
         "counter": (-(w or 48) / 2, 0, (w or 48) / 2, kw.get("d", 25)), "island": (-(w or 72) / 2, -kw.get("d", 42) / 2 - 24, (w or 72) / 2, kw.get("d", 42) / 2),
         "fridge": (-18, 0, 18, 30), "tallcab": (-(w or 24) / 2, 0, (w or 24) / 2, 25), "range": (-15, 0, 15, 25),
         "toilet": (-10, 0, 10, 28), "vanity": (-(w or 36) / 2, 0, (w or 36) / 2, 22), "tub": (-(w or 60) / 2, 0, (w or 60) / 2, kw.get("d", 30)),
         "shower": (-(w or 60) / 2, 0, (w or 60) / 2, kw.get("d", 36)), "wd": (-13.5, 0, 13.5, 30) if kw.get("stacked") else (-27, 0, 27, 28), "rod": (-(w or 48) / 2, 0, (w or 48) / 2, kw.get("d", 24)),
         "shelf": (-(w or 48) / 2, 0, (w or 48) / 2, kw.get("d", 14)), "woodstove": (-27, 0, 27, 56), "wh": (-12, 0, 12, 24)}.get(kind)
    return F.rect(*R) if R else None


def plan_setup():
    global PLAN, GREAT
    PLAN = options.plan_C()
    p = PLAN
    WALLR[:] = [tuple(w) for w in p.walls] + ext_bands()
    # the great room: the open living / dining / kitchen space east of the bedroom wing
    xs = max(w[2] for w in p.walls if (w[3] - w[1]) > 200 and w[2] < S.L - 100)
    GREAT = (xs, 6.5, S.L - 6.5, S.D - 6.5)
    OBST[:] = list(WALLR)
    for d in p.doors:
        o, c, a, b, kind = d["orient"], d["c"], d["a"], d["b"], d["kind"]
        span = (b - a) / (2 if kind == "french" else 1)
        if kind in ("swing", "french"):
            s0, s1 = sorted([c, c + d["swing"] * (span + 6)])
            OBST.append((a, s0, b, s1) if o == "h" else (s0, a, s1, b))
        else:
            OBST.append((a, c - 8, b, c + 8) if o == "h" else (c - 8, a, c + 8, b))
    for (kind, x, y, f, kw) in p.items:
        r = footprint(kind, x, y, f, kw)
        if r:
            OBST.append(r)
    CLOSETS[:] = []
    for (kind, x, y, f, kw) in p.items:
        if kind != "rod":
            continue
        fp = footprint(kind, x, y, f, kw)
        cx, cy = (fp[0] + fp[2]) / 2, (fp[1] + fp[3]) / 2
        r = (cx - march(cx, cy, -1, 0), cy - march(cx, cy, 0, -1), cx + march(cx, cy, 1, 0), cy + march(cx, cy, 0, 1))
        name, rc = room_at(cx, cy)
        a_r = (r[2] - r[0]) * (r[3] - r[1])
        if rc is None or a_r > 0.8 * (rc[2] - rc[0]) * (rc[3] - rc[1]):
            continue
        CLOSETS.append(("COAT CLOSET" if name == "GREAT ROOM" else name + " CLOSET", tuple(round(v, 2) for v in r)))


# ====================================================================== walls, floors, ceilings, doors, trim
BASE_H, BASE_T = 7.25, 0.75          # wide painted baseboard
CAS_W, CAS_T = 3.5, 0.875            # flat country casing


def shaker(F, x0, x1, z0, z1, yf, mat, rail=2.25, hw=None, hwz=None, flip=False, hwmat="brass"):
    """a shaker door or drawer front on the face py = yf of frame F (front faces +py, or -py when flip): recessed panel in a
    square frame, with a knob ('knob') or a cup pull ('cup')"""
    s = -1 if flip else 1
    g = 0.07
    x0, x1, z0, z1 = x0 + g, x1 - g, z0 + g, z1 - g
    F.b(x0 + 0.3, yf, x1 - 0.3, yf + s * 0.45, z0 + 0.3, z1 - 0.3, mat)
    rl = min(rail, (x1 - x0) / 4, (z1 - z0) / 4)
    for (a, b, c, d) in ((x0, x0 + rl, z0, z1), (x1 - rl, x1, z0, z1), (x0 + rl, x1 - rl, z0, z0 + rl), (x0 + rl, x1 - rl, z1 - rl, z1)):
        F.b(a, yf, b, yf + s * 0.75, c, d, mat)
    if hw:
        hx = (x0 + x1) / 2 if hw in ("cup", "bar") else hw_x(x0, x1)
        hz = hwz if hwz is not None else (z0 + z1) / 2
        if hw == "knob" or isinstance(hw, (int, float)):
            F.b(hx - 0.6, yf + s * 0.75, hx + 0.6, yf + s * 1.9, hz - 0.6, hz + 0.6, hwmat, 0.55)
        elif hw == "cup":
            F.b(hx - 1.6, yf + s * 0.75, hx + 1.6, yf + s * 1.55, hz - 0.7, hz + 0.6, hwmat, 0.35)
        elif hw == "bar":
            F.b(hx - 3.5, yf + s * 1.35, hx + 3.5, yf + s * 1.85, hz - 0.3, hz + 0.3, hwmat, 0.2)
            for e in (-3.2, 3.2):
                F.b(hx + e - 0.3, yf + s * 0.75, hx + e + 0.3, yf + s * 1.6, hz - 0.3, hz + 0.3, hwmat)


HW_SIDE = [0.0]


def hw_x(x0, x1):
    return x1 - 2.0 if HW_SIDE[0] >= 0 else x0 + 2.0


def door_leaf(hx, hy, phi, w, z0, z1, style, mat):
    """an open door leaf hinged at (hx, hy), running w inches in the direction phi"""
    T = 0.69
    F = Fr(hx, hy, phi)                     # local x along the leaf from the hinge, local y through its thickness
    s0, s1 = 0.0, w
    zz0, zz1 = z0 - FF, z1 - FF
    knob_s = s1 - 2.6
    if style == "french":
        st, tr, br = 4.5, 4.5, 9.0
        for (a, b, c, d) in ((s0, s0 + st, zz0, zz1), (s1 - st, s1, zz0, zz1), (s0 + st, s1 - st, zz0, zz0 + br), (s0 + st, s1 - st, zz1 - tr, zz1)):
            F.b(a, -T, b, T, c, d, mat)
        F.b(s0 + st, -0.12, s1 - st, 0.12, zz0 + br, zz1 - tr, "glass")
        gw, gh = (w - 2 * st), (zz1 - tr - zz0 - br)
        for k in (1,):
            xm = s0 + st + gw * k / 2
            F.b(xm - 0.4, -0.55, xm + 0.4, 0.55, zz0 + br, zz1 - tr, mat)
        for k in range(1, 5):
            zm = zz0 + br + gh * k / 5
            F.b(s0 + st, -0.55, s1 - st, 0.55, zm - 0.4, zm + 0.4, mat)
    elif style == "front":
        F.b(s0, -T, s1, T, zz0, zz0 + 42, mat)
        st = 4.5
        for (a, b, c, d) in ((s0, s0 + st, zz0 + 42, zz1), (s1 - st, s1, zz0 + 42, zz1), (s0 + st, s1 - st, zz1 - 4.5, zz1)):
            F.b(a, -T, b, T, c, d, mat)
        F.b(s0 + st, -0.12, s1 - st, 0.12, zz0 + 42, zz1 - 4.5, "glass")
        gw = w - 2 * st
        for k in (1, 2):
            xm = s0 + st + gw * k / 3
            F.b(xm - 0.4, -0.55, xm + 0.4, 0.55, zz0 + 42, zz1 - 4.5, mat)
        zm = zz0 + 42 + (zz1 - 4.5 - zz0 - 42) / 2
        F.b(s0 + st, -0.55, s1 - st, 0.55, zm - 0.4, zm + 0.4, mat)
        for sgn in (1, -1):
            shaker(F, s0 + 0.2, s1 - 0.2, zz0 + 0.5, zz0 + 41.5, sgn * T, mat, rail=4.5, flip=sgn < 0)
    else:                                    # two-panel shaker interior door
        F.b(s0, -T + 0.2, s1, T - 0.2, zz0, zz1, mat)
        for sgn in (1, -1):
            for (a, b, c, d) in ((s0, s0 + 4.5, zz0, zz1), (s1 - 4.5, s1, zz0, zz1), (s0 + 4.5, s1 - 4.5, zz0, zz0 + 9),
                                 (s0 + 4.5, s1 - 4.5, zz0 + 36, zz0 + 41), (s0 + 4.5, s1 - 4.5, zz1 - 4.5, zz1)):
                F.b(a, sgn * (T - 0.2), b, sgn * T, c, d, mat)
    for sgn in (1, -1):
        F.b(knob_s - 1.0, sgn * T, knob_s + 1.0, sgn * (T + 0.5), 35.0, 37.0, "bronze", 0.3)
        F.b(knob_s - 0.9, sgn * (T + 0.5), knob_s + 0.9, sgn * (T + 2.3), 35.1, 36.9, "bronze", 0.85)


def shell():
    p = PLAN
    # exterior walls: body from the sheathing face in 6-1/2 in., floor to ceiling, holes at the openings
    for wall in ("South", "North", "East", "West"):
        m_, ops = Wl.frame(wall)
        lo_u, hi_u = (0.0, S.L) if wall in ("South", "North") else (0.0, S.D)
        x0, y0, x1, y1 = MD.ext_wall_xy(wall, lo_u, hi_u, 0.0, 6.5)
        holes = []
        for o in ops:
            ha, hb = o["u_ro"]
            hz0 = FF + (Wl.RO_HEAD - o["ro_h"] if o["kind"] == "window" else -1.0)
            hx0, hy0, hx1, hy1 = MD.ext_wall_xy(wall, ha, hb, -1.0, 7.5)
            holes.append([hx0, hy0, hz0, hx1, hy1, FF + Wl.RO_HEAD])
        for o in ops:
            ha, hb = o["u_ro"]
            z0 = FF + (Wl.RO_HEAD - o["ro_h"] if o["kind"] == "window" else 0.0)
            z1 = FF + Wl.RO_HEAD
            fw = 2.0

            def fr(ua, ub, za, zb, t0=0.8, t1=4.2, mat="frame"):
                bx0, by0, bx1, by1 = MD.ext_wall_xy(wall, ua, ub, t0, t1)
                box(bx0, by0, za, bx1, by1, zb, mat)
            fr(ha, ha + fw, z0, z1)
            fr(hb - fw, hb, z0, z1)
            fr(ha, hb, z1 - fw, z1)
            # jamb extensions to the inside face, then the casing: side casings, a head casing with a cap
            fr(ha, ha + 0.75, z0, z1, 4.2, 6.5, "trimIn")
            fr(hb - 0.75, hb, z0, z1, 4.2, 6.5, "trimIn")
            fr(ha, hb, z1 - 0.75, z1, 4.2, 6.5, "trimIn")
            zb = z0 - 1.0 if o["kind"] == "window" else FF
            fr(ha - CAS_W, ha, zb, z1, 6.5, 6.5 + CAS_T, "trimIn")
            fr(hb, hb + CAS_W, zb, z1, 6.5, 6.5 + CAS_T, "trimIn")
            fr(ha - CAS_W - 0.25, hb + CAS_W + 0.25, z1, z1 + 5.0, 6.5, 6.5 + CAS_T, "trimIn")
            fr(ha - CAS_W - 0.75, hb + CAS_W + 0.75, z1 + 5.0, z1 + 5.75, 6.5, 6.5 + CAS_T + 0.6, "trimIn")
            if o["kind"] == "window":
                fr(ha, hb, z0, z0 + fw)
                fr(ha + fw, hb - fw, z0 + fw, z1 - fw, 2.2, 2.6, "glass")
                fr(ha - CAS_W - 0.75, hb + CAS_W + 0.75, z0 - 1.0, z0, 4.2, 6.5 + CAS_T + 0.9, "trimIn")   # stool
                fr(ha - CAS_W + 0.5, hb + CAS_W - 0.5, z0 - 4.5, z0 - 1.0, 6.5, 6.5 + 0.75, "trimIn")    # apron
                W_, H_ = hb - ha - 2 * fw, z1 - z0 - 2 * fw
                if o["mark"] in ("A", "B"):
                    zm = (z0 + z1) / 2
                    fr(ha, hb, zm - 1.0, zm + 1.0)
                    sashes = [(z0 + fw, zm - 1.0), (zm + 1.0, z1 - fw)]
                elif o["mark"] == "C":
                    sashes = [(z0 + fw, z1 - fw)]
                else:
                    sashes = []
                ncol = 3 if W_ > 40 else 2
                for (sa, sb) in sashes:                                       # simulated divided lites, 6 over 6
                    for k in range(1, ncol):
                        u = ha + fw + W_ * k / ncol
                        fr(u - 0.375, u + 0.375, sa, sb, 1.9, 2.9)
                    zm2 = (sa + sb) / 2
                    fr(ha + fw, hb - fw, zm2 - 0.375, zm2 + 0.375, 1.9, 2.9)
                WINS.append(dict(wall=wall, mark=o["mark"], ha=ha, hb=hb, z0=z0, z1=z1, xy=MD.ext_wall_xy(wall, ha, hb, 0.0, 6.5)))
        pieces = split_holes([x0, y0, FF - 0.75], [x1, y1, CEIL], holes)
        for lo, hi in pieces:
            box(*lo, *hi, "drywall")
            coll(lo[0], lo[1], hi[0], hi[1], lo[2], hi[2])
            if lo[2] < FF:                                                    # baseboard on the inside face
                if wall == "South":
                    box(lo[0], 6.5, FF, hi[0], 6.5 + BASE_T, FF + BASE_H, "trimIn")
                elif wall == "North":
                    box(lo[0], S.D - 6.5 - BASE_T, FF, hi[0], S.D - 6.5, FF + BASE_H, "trimIn")
                elif wall == "West":
                    box(6.5, lo[1], FF, 6.5 + BASE_T, hi[1], FF + BASE_H, "trimIn")
                else:
                    box(S.L - 6.5 - BASE_T, lo[1], FF, S.L - 6.5, hi[1], FF + BASE_H, "trimIn")
    # interior walls with door openings
    for (x0, y0, x1, y1) in p.walls:
        horiz = (x1 - x0) > (y1 - y0)
        x0c, x1c, y0c, y1c = max(x0, 6.5), min(x1, S.L - 6.5), max(y0, 6.5), min(y1, S.D - 6.5)
        a, b = (x0c, x1c) if horiz else (y0c, y1c)
        c = (y0 + y1) / 2 if horiz else (x0 + x1) / 2
        cuts = []
        for d in p.doors:
            if (d["orient"] == "h") != horiz or abs(d["c"] - c) > 2.5 or d["kind"] == "slider":
                continue
            if d["a"] < a - 1 or d["b"] > b + 1:
                continue
            cuts.append((d["a"], d["b"]))
        s0 = a
        for (ca, cb) in sorted(cuts):
            if ca - s0 > 0.1:
                seg(horiz, s0, ca, x0, y0, x1, y1, FF - 0.75, CEIL, True, s0 != a, True)
            seg(horiz, ca, cb, x0, y0, x1, y1, FF + 82.5, CEIL, False)
            s0 = cb
        if b - s0 > 0.1:
            seg(horiz, s0, b, x0, y0, x1, y1, FF - 0.75, CEIL, True, s0 != a, False)
    # doors (open) and closet doors (closed), with jambs and casings
    for d in p.doors:
        o, c, a, b, kind = d["orient"], d["c"], d["a"], d["b"], d["kind"]
        ext = (o == "h" and c in (0, S.D)) or (o == "v" and c in (0, S.L))
        t = 6.5 if ext else 4.5
        cc = (6.5 if c == 0 else (S.D - 6.5 if o == "h" else S.L - 6.5)) if ext else c
        if not ext:
            half = max(2.25, wall_half(o, c, a, b))

            def B(u0, u1, v0, v1, z0, z1, mat="trimIn"):
                if o == "h":
                    box(u0, v0, z0, u1, v1, z1, mat)
                else:
                    box(v0, u0, z0, v1, u1, z1, mat)
            B(a, a + 0.75, c - half, c + half, FF, FF + 82.5)
            B(b - 0.75, b, c - half, c + half, FF, FF + 82.5)
            B(a, b, c - half, c + half, FF + 81.75, FF + 82.5)
            for sg in (1, -1):
                f0, f1 = sorted([c + sg * half, c + sg * (half + CAS_T)])
                B(a - CAS_W, a, f0, f1, FF, FF + 82.5)
                B(b, b + CAS_W, f0, f1, FF, FF + 82.5)
                B(a - CAS_W - 0.25, b + CAS_W + 0.25, f0, f1, FF + 82.5, FF + 87.5)
                g0, g1 = sorted([c + sg * half, c + sg * (half + CAS_T + 0.6)])
                B(a - CAS_W - 0.75, b + CAS_W + 0.75, g0, g1, FF + 87.5, FF + 88.25)
        if kind in ("swing", "french"):
            leaves = [(a, 1, b - a)] if d["hinge"] == "a" else [(b, -1, b - a)]
            if kind == "french":
                leaves = [(a, 1, (b - a) / 2), (b, -1, (b - a) / 2)]
            items_fp = OBST[len(WALLR) + len(p.doors):]
            for (hu, dirn, w) in leaves:
                face = cc + d["swing"] * (0 if ext else t / 2)
                if o == "h":
                    hx, hy, closed, openv = hu, face, (dirn, 0.0), (0.0, d["swing"])
                else:
                    hx, hy, closed, openv = face, hu, (0.0, dirn), (d["swing"], 0.0)
                th = 90.0
                while True:                          # open it fully, or as far as the furniture lets it
                    c_, s_ = math.cos(math.radians(th)), math.sin(math.radians(th))
                    dx, dy = closed[0] * c_ + openv[0] * s_, closed[1] * c_ + openv[1] * s_
                    ex, ey = hx + dx * w, hy + dy * w
                    r = (min(hx, ex) - 0.7, min(hy, ey) - 0.7, max(hx, ex) + 0.7, max(hy, ey) + 0.7)
                    if th <= 45 or not any(overlaps(r, q) for q in items_fp):
                        break
                    th -= 5.0
                style = "french" if kind == "french" else ("front" if ext else "shaker")
                dmat = "frontdoor" if style == "front" else ("trim" if style == "french" else "door")
                door_leaf(hx, hy, math.atan2(dy, dx), w, FF, FF + 80, style, dmat)
                for k in range(4):
                    ax_, ay_, bx_, by_ = hx + dx * w * k / 4, hy + dy * w * k / 4, hx + dx * w * (k + 1) / 4, hy + dy * w * (k + 1) / 4
                    coll(min(ax_, bx_) - 0.7, min(ay_, by_) - 0.7, max(ax_, bx_) + 0.7, max(ay_, by_) + 0.7, FF, FF + 80)
                if th < 90:
                    print("door at", (hx, hy), "opened", th, "deg to clear the furniture")
        elif kind in ("bifold", "bypass"):
            n = 4 if kind == "bifold" else 2
            F = Fr(0.0, c, 0.0) if o == "h" else Fr(c, 0.0, math.pi / 2)
            # F local x runs along the wall (x for 'h', y for 'v'), local y across it
            for i in range(n):
                u0, u1 = a + (b - a) * i / n, a + (b - a) * (i + 1) / n
                if o == "h":
                    lx0, lx1 = u0, u1
                else:
                    lx0, lx1 = u0, u1
                off = (0.8 if (kind == "bypass" and i % 2) else 0.0)
                F.b(lx0 + 0.06, -0.55 + off, lx1 - 0.06, 0.55 + off, 0.0, 80.0, "door")
                for sg in (1, -1):
                    shaker(F, lx0, lx1, 0.0, 80.0, sg * 0.55 + off, "door", rail=3.5, flip=sg < 0)
                if i % 2 == (0 if kind == "bifold" else 1) or kind == "bypass":
                    kx = u1 - 2.0 if (i % 2 == 0) else u0 + 2.0
                    for sg in (1, -1):
                        F.b(kx - 0.6, sg * 1.3 + off, kx + 0.6, sg * 2.6 + off, 35.4, 36.6, "bronze", 0.55)
            if o == "h":
                coll(a, c - 0.7, b, c + 0.7)
            else:
                coll(c - 0.7, a, c + 0.7, b)
    # floors: site-finished white oak everywhere, porcelain tile in the baths, laundry and mechanical closet
    box(6.5, 6.5, FF - 0.55, S.L - 6.5, S.D - 6.5, FF, "floor")
    for rm in p.rooms:
        if any(k in rm["name"] for k in ("BATH", "LAUNDRY", "MECH")):
            x0, y0, x1, y1 = p.clear(rm["r"])
            box(x0, y0, FF, x1, y1, FF + 0.06, "tile")
    hatch = []
    for (kind, x, y, f, kw) in p.items:                                       # attic stair panel, from the plan's fixture
        if kind == "attic":
            r = Fr.facing(x, y, f).rect(-kw.get("w", 22.5) / 2, 0, kw.get("w", 22.5) / 2, kw.get("l", 54))
            hatch.append([r[0], r[1], CEIL - 1.0, r[2], r[3], CEIL + 1.0])
            box(r[0], r[1], CEIL - 0.25, r[2], r[3], CEIL, "trimIn")
            box(r[0] - 2.5, r[1] - 2.5, CEIL - 0.6, r[2] + 2.5, r[3] + 2.5, CEIL - 0.25, "trimIn")
    for lo, hi in split_holes([6.5, 6.5, CEIL], [S.L - 6.5, S.D - 6.5, CEIL + 0.5], hatch):
        box(*lo, *hi, "ceiling")
    # the east porch has no ceiling (owner, 2026-12-16): its trusses and roof deck are drawn from the model, stained
    # sloped soffits under the rafter tails (ripped to 5-1/2 in.)
    SOF_E = S.TAIL_BOT_AT_EAVE - 0.5
    SOF_W = S.PLATE + S.HEEL - S.TAIL_D / math.cos(math.atan(S.PITCH)) - 0.5
    for side in (0, 1):
        if side == 0:
            pts = [(0.0, SOF_W + 0.5), (-16.0, SOF_E + 0.5), (-16.0, SOF_E), (0.0, SOF_W)]
        else:
            pts = [(S.D, SOF_W + 0.5), (S.D + 16.0, SOF_E + 0.5), (S.D + 16.0, SOF_E), (S.D, SOF_W)]
        PRISM.append(["yz", [list(q) for q in pts], -12.0, S.L + 156.0, "soffit", 0])


WINS = []


def wall_half(o, c, a, b):
    """half-thickness of the wall a door sits in (2x6 plumbing walls are thicker)"""
    for w in PLAN.walls:
        if o == "h" and (w[2] - w[0]) > (w[3] - w[1]) and abs((w[1] + w[3]) / 2 - c) < 2.5 and w[0] <= a + 1 and w[2] >= b - 1:
            return (w[3] - w[1]) / 2
        if o == "v" and (w[3] - w[1]) > (w[2] - w[0]) and abs((w[0] + w[2]) / 2 - c) < 2.5 and w[1] <= a + 1 and w[3] >= b - 1:
            return (w[2] - w[0]) / 2
    return 2.25


def seg(horiz, a, b, x0, y0, x1, y1, z0, z1, solid, door_a=False, door_b=False):
    if horiz:
        box(a, y0, z0, b, y1, z1, "drywall")
        coll(a, y0, b, y1, z0, z1)
    else:
        box(x0, a, z0, x1, b, z1, "drywall")
        coll(x0, a, x1, b, z0, z1)
    if solid and z0 < FF:                       # baseboards both faces, stopping at the door casings
        ba = a + (CAS_W if door_a else 0.0)
        bb = b - (CAS_W if door_b else 0.0)
        if bb - ba < 0.5:
            return
        if horiz:
            box(ba, y0 - BASE_T, FF, bb, y0, FF + BASE_H, "trimIn")
            box(ba, y1, FF, bb, y1 + BASE_T, FF + BASE_H, "trimIn")
        else:
            box(x0 - BASE_T, ba, FF, x0, bb, FF + BASE_H, "trimIn")
            box(x1, ba, FF, x1 + BASE_T, bb, FF + BASE_H, "trimIn")


def wall_frame(F):
    """F moved onto the actual wall face behind it (plan items sit on a nominal 4-1/2 in. wall; plumbing walls are thicker)"""
    X, Y = F.p(0, 8.0)
    d = march(X, Y, F.sa, -F.ca, 16.0, step=0.125)
    return F.sub(0.0, 8.0 - d) if d < 16.0 else F


def wall_panel(F, lx0, lx1, z0, z1, mat, t=0.5):
    """a finish panel (shiplap, tile) on the wall face behind frame F (the face is at local py = 0)"""
    F.b(lx0, 0.0, lx1, t, z0, z1, mat)


def face_extent(F, maxd=400.0):
    """how far the wall face behind frame F runs each way before a corner, a door or a window: (lx0, lx1)"""
    rects = list(WALLR)
    for d in PLAN.doors:
        o, c, a, b = d["orient"], d["c"], d["a"], d["b"]
        rects.append((a - CAS_W, c - 6, b + CAS_W, c + 6) if o == "h" else (c - 6, a - CAS_W, c + 6, b + CAS_W))
    for wv in WINS:
        x0, y0, x1, y1 = wv["xy"]
        rects.append((x0 - 0.5, y0 - 2, x1 + 0.5, y1 + 2) if wv["wall"] in ("South", "North") else (x0 - 2, y0 - 0.5, x1 + 2, y1 + 0.5))
    X, Y = F.p(0, 1.0)
    dx, dy = F.ca, F.sa
    return (-march(X, Y, -dx, -dy, maxd, rects), march(X, Y, dx, dy, maxd, rects))


# ====================================================================== fixtures and furniture (plan items lifted into 3D)
RNG = random.Random(11)


def lamp(F, px, py, z, shade="shade", base="ceramic", h=17.0):
    """a table lamp standing on a surface at height z (above the floor): turned base, linen drum shade"""
    F.c(px, py, 2.8, 2.4, z, z + 1.0, base)
    F.c(px, py, 2.4, 3.4, z + 1.0, z + 6.0, base, 14)
    F.c(px, py, 3.4, 1.4, z + 6.0, z + 9.5, base, 14)
    F.c(px, py, 0.35, 0.35, z + 9.5, z + h - 5.0, "brass", 8)
    F.c(px, py, 6.0, 4.6, z + h - 7.5, z + h, shade, 20, 1)
    F.c(px, py, 1.0, 1.0, z + h - 6.0, z + h - 3.5, "bulb", 8)
    X, Y = F.p(px, py)
    LAMPS.append((X, Y, FF + z + h - 4.0))


LAMPS = []


def plant(F, px, py, z, s=1.0, pot="terracotta", kind="leafy"):
    F.c(px, py, 3.0 * s, 3.8 * s, z, z + 5.5 * s, pot, 14)
    F.c(px, py, 3.5 * s, 3.5 * s, z + 5.0 * s, z + 5.6 * s, "soil", 14)
    rr = random.Random(int(px * 7 + py * 13 + z))
    n = 7 if kind == "leafy" else 5
    for i in range(n):
        a = i * 2.4 + rr.random()
        d = (1.5 + rr.random() * 2.5) * s
        zz = z + (7.5 + rr.random() * 5.0) * s
        F.bl(px + math.cos(a) * d, py + math.sin(a) * d, zz, 3.2 * s, 3.2 * s, 2.6 * s, "leaf" if i % 3 else "leaf2")


def books(F, x0, py0, py1, z, n, lean=False):
    rr = random.Random(int(x0 * 31 + z * 7))
    x = x0
    for i in range(n):
        w = 0.8 + rr.random() * 0.9
        h = 7.5 + rr.random() * 3.0
        F.b(x, py0, x + w, py0 + (py1 - py0) * (0.8 + rr.random() * 0.2), z, z + h, "book%d" % rr.randint(1, 4))
        x += w + 0.05
    return x


def picture(F, px, z, w, h, variant, frame="frameWood", depth=1.2, off=0.0):
    """a framed picture hung on the wall behind frame F (face at py = 0), centred at px, bottom at z above the floor"""
    fw = 1.6
    if off:
        F = F.sub(0.0, off)
    F.b(px - w / 2, 0.0, px + w / 2, depth, z, z + fw, frame)
    F.b(px - w / 2, 0.0, px + w / 2, depth, z + h - fw, z + h, frame)
    F.b(px - w / 2, 0.0, px - w / 2 + fw, depth, z + fw, z + h - fw, frame)
    F.b(px + w / 2 - fw, 0.0, px + w / 2, depth, z + fw, z + h - fw, frame)
    F.b(px - w / 2 + fw, 0.0, px + w / 2 - fw, 0.4, z + fw, z + h - fw, "mat")
    X, Y = F.p(px, 0.45)
    PIC.append([round(X, 2), round(Y, 2), round(FF + z + h / 2, 2), round(w - 2 * fw - 3.0, 2), round(h - 2 * fw - 3.0, 2), round(F.a, 4), variant])


def stool(F):
    """counter stool: round wood seat on black iron legs with a footring and a low back (front faces +py)"""
    F.c(0, 0, 7.6, 7.6, 24.0, 25.6, "oak", 20)
    feet = [(-7.5, -7.5), (7.5, -7.5), (7.5, 7.5), (-7.5, 7.5)]
    tops = [(-5.0, -5.0), (5.0, -5.0), (5.0, 5.0), (-5.0, 5.0)]
    for (fx, fy), (tx, ty) in zip(feet, tops):
        F.t((fx, fy, 0.0), (tx, ty, 24.0), 0.55, "iron")
    ring = [(fx * 0.85, fy * 0.85) for fx, fy in feet]
    for i in range(4):
        a, b = ring[i], ring[(i + 1) % 4]
        F.t((a[0], a[1], 9.0), (b[0], b[1], 9.0), 0.4, "iron")
    for sx in (-5.0, 5.0):
        F.t((sx, -5.5, 25.0), (sx * 1.1, -7.0, 32.0), 0.45, "iron")
    F.b(-7.0, -8.2, 7.0, -6.4, 30.0, 33.5, "oak", 0.6)


def windsor(F):
    """black windsor dining chair (front faces +py)"""
    F.b(-8.5, -7.5, 8.5, 8.0, 17.0, 18.6, "paintBlack", 0.7)
    for (fx, fy), (tx, ty) in zip([(-8.0, -8.5), (8.0, -8.5), (8.0, 8.5), (-8.0, 8.5)], [(-6.5, -6.0), (6.5, -6.0), (6.5, 6.0), (-6.5, 6.0)]):
        F.t((fx, fy, 0.0), (tx, ty, 17.2), 0.62, "paintBlack")
    F.t((-7.6, -7.0, 6.5), (-7.6, 7.0, 6.5), 0.38, "paintBlack")
    F.t((7.6, -7.0, 6.5), (7.6, 7.0, 6.5), 0.38, "paintBlack")
    F.t((-7.6, 0.0, 6.5), (7.6, 0.0, 6.5), 0.38, "paintBlack")
    for k in range(-3, 4):
        x = k * 2.1
        F.t((x * 0.85, -6.3, 18.4), (x, -8.4, 36.0), 0.3 if abs(k) < 3 else 0.55, "paintBlack")
    F.b(-8.6, -9.4, 8.6, -7.6, 35.0, 38.2, "paintBlack", 0.6)
    F.b(-7.5, -6.5, 7.5, 7.0, 18.6, 19.6, "cushionCheck", 0.5)


def bed(F, w, l):
    """bed with a panel headboard, low footboard, mattress, duvet, a folded quilt and pillows; head at py = 0"""
    wood = "walnut"
    for sx in (-w / 2 - 1.5, w / 2 + 1.5):
        F.b(sx - 1.75, 0.0, sx + 1.75, 3.5, 0.0, 52.0, wood, 0.3)
        F.b(sx - 1.75, l - 2.5, sx + 1.75, l + 1.0, 0.0, 28.0, wood, 0.3)
    F.b(-w / 2, 0.6, w / 2, 2.9, 16.0, 48.0, wood)                      # headboard panel
    F.b(-w / 2 - 2.5, 0.0, w / 2 + 2.5, 3.5, 48.0, 50.5, wood, 0.4)     # cap
    for k in range(1, 4):
        x = -w / 2 + w * k / 4
        F.b(x - 1.0, 2.9, x + 1.0, 3.4, 16.0, 48.0, wood)                # battens
    F.b(-w / 2, l - 2.2, w / 2, l + 0.4, 10.0, 24.0, wood)                # footboard
    F.b(-w / 2 - 2.5, l - 2.5, w / 2 + 2.5, l + 1.0, 24.0, 26.5, wood, 0.4)
    F.b(-w / 2, 3.0, -w / 2 + 1.2, l - 2.5, 8.0, 15.0, wood)
    F.b(w / 2 - 1.2, 3.0, w / 2, l - 2.5, 8.0, 15.0, wood)
    F.b(-w / 2 + 0.6, 3.2, w / 2 - 0.6, l - 2.6, 12.0, 22.5, "sheet", 2.0)    # mattress
    F.b(-w / 2 - 0.8, l * 0.36, w / 2 + 0.8, l - 1.6, 13.0, 24.0, BED_QUILT[0], 2.4)   # duvet
    F.b(-w / 2 + 0.2, l * 0.30, w / 2 - 0.2, l * 0.40, 21.0, 24.6, "sheet", 2.0)     # turned-down sheet
    F.b(-w / 2 - 1.2, l - 18.0, w / 2 + 1.2, l - 3.0, 23.6, 25.6, "plaid", 0.8)       # folded quilt at the foot
    npil = 3 if w >= 72 else 2
    pw = (w - 4) / npil
    for i in range(npil):
        x = -w / 2 + 2 + pw * i
        F.b(x + 0.5, 4.0, x + pw - 0.5, 19.0, 22.0, 28.0, "sheet", 2.6)
    for i in range(npil):
        x = -w / 2 + 2 + pw * i
        F.b(x + 1.5, 13.0, x + pw - 1.5, 19.0, 23.0, 38.0, "pillowA" if i % 2 == 0 else "pillowB", 2.6)
    F.coll(-w / 2 - 3, 0, w / 2 + 3, l + 1, 0, 26)


BED_QUILT = ["quilt1"]


def nightstand(F, px):
    """nightstand beside a bed head (F: the bed's frame); px its centre"""
    F.b(px - 11, 0.5, px + 11, 17.0, 3.0, 25.0, "walnut")
    for sx in (px - 10.5, px + 9.0):
        for sy in (1.0, 15.0):
            F.b(sx, sy, sx + 1.5, sy + 1.5, 0.0, 3.0, "walnut")
    F.b(px - 11.5, 0.0, px + 11.5, 17.5, 25.0, 26.2, "walnut", 0.3)
    shaker(F, px - 10, px + 10, 18.0, 24.0, 17.0, "walnut", rail=1.5, hw="knob", hwz=21.0)
    F.b(px - 10, 12.0, px + 10, 17.0, 3.5, 4.2, "walnut")
    books(F, px - 8, 3.0, 12.0, 4.2, 5)
    lamp(F, px - 2, 8.0, 26.2)
    F.b(px + 4, 10.0, px + 9, 14.5, 26.2, 27.4, "book2")


def sofa(F, w):
    """a deep three-seat sofa in oatmeal linen, back at py = 0, front at py = 36"""
    m = "linen"
    for sx in (-w / 2 + 2, w / 2 - 4):
        for sy in (2.0, 32.0):
            F.b(sx, sy, sx + 2.2, sy + 2.2, 0.0, 4.0, "walnut")
    F.b(-w / 2 + 0.5, 0.5, w / 2 - 0.5, 35.5, 4.0, 15.0, m, 1.5)
    for sx in (-w / 2, w / 2 - 7.5):
        F.b(sx, 0.0, sx + 7.5, 36.0, 4.0, 25.5, m, 3.2)
    F.b(-w / 2 + 6, 0.0, w / 2 - 6, 9.0, 13.0, 31.0, m, 3.0)
    n = 3
    cw = (w - 15) / n
    for i in range(n):
        x = -w / 2 + 7.5 + cw * i
        F.b(x + 0.2, 8.0, x + cw - 0.2, 35.0, 14.5, 20.5, m, 2.6)
        F.b(x + 0.4, 7.0, x + cw - 0.4, 14.5, 19.0, 34.0, m, 3.6)
    F.b(-w / 2 + 8.5, 13.0, -w / 2 + 25.5, 18.0, 19.5, 36.0, "plaid", 2.8)
    F.b(w / 2 - 25.5, 13.0, w / 2 - 8.5, 18.0, 19.5, 36.0, "pillowA", 2.8)
    F.b(w / 2 - 21.0, 15.5, w / 2 - 6.0, 19.5, 19.0, 31.0, "pillowB", 2.6)
    F.b(-w / 2 - 0.4, 4.0, -w / 2 + 8.0, 22.0, 25.0, 26.8, "throw", 0.8)        # a knit throw over the arm
    F.b(-w / 2 - 0.9, 4.0, -w / 2 + 0.6, 22.0, 13.0, 26.0, "throw", 0.5)
    F.coll(-w / 2, 0, w / 2, 36, 0, 26)


def sectional(F, w, rt):
    """an L sectional in oatmeal linen: the long side's back at py = 0 (front at 36), the return (chaise) on the +px end coming
    forward to py = rt, its back on the +px side; an arm at each free end"""
    m = "linen"
    xr = w / 2 - 36                                    # the return's inside edge
    for (sx, sy) in ((-w / 2 + 2, 2.0), (-w / 2 + 2, 32.0), (w / 2 - 4, 2.0), (w / 2 - 4, rt - 4), (xr + 2, rt - 4)):
        F.b(sx, sy, sx + 2.2, sy + 2.2, 0.0, 4.0, "walnut")
    F.b(-w / 2 + 0.5, 0.5, w / 2 - 0.5, 35.5, 4.0, 15.0, m, 1.5)                  # bases
    F.b(xr + 0.5, 35.5, w / 2 - 0.5, rt - 0.5, 4.0, 15.0, m, 1.5)
    F.b(-w / 2, 0.0, -w / 2 + 7.5, 36.0, 4.0, 25.5, m, 3.2)                       # arms at the two free ends
    F.b(xr, rt - 7.5, w / 2, rt, 4.0, 25.5, m, 3.2)
    F.b(-w / 2 + 6, 0.0, w / 2, 9.0, 13.0, 31.0, m, 3.0)                          # backs: along the long side, then down the return
    F.b(w / 2 - 9.0, 9.0, w / 2, rt - 6, 13.0, 31.0, m, 3.0)
    n = 3                                                                        # seat cushions on the long side (the corner seat last)
    cw = (w - 7.5 - 9.0) / n
    for i in range(n):
        x = -w / 2 + 7.5 + cw * i
        F.b(x + 0.2, 8.0, x + cw - 0.2, 35.0, 14.5, 20.5, m, 2.6)
        F.b(x + 0.4, 7.0, x + cw - 0.4, 14.5, 19.0, 34.0, m, 3.6)
    F.b(xr + 0.2, 35.2, w / 2 - 9.2, rt - 7.7, 14.5, 20.5, m, 2.6)               # the chaise cushion
    F.b(w / 2 - 14.5, 35.5, w / 2 - 7.0, rt - 8.0, 19.0, 34.0, m, 3.6)           # its back cushion
    F.b(-w / 2 + 8.5, 13.0, -w / 2 + 25.5, 18.0, 19.5, 36.0, "plaid", 2.8)
    F.b(w / 2 - 25.5, 13.0, w / 2 - 12.0, 18.0, 19.5, 36.0, "pillowA", 2.8)
    F.b(w / 2 - 19.0, 40.0, w / 2 - 14.0, 54.0, 19.5, 35.0, "pillowB", 2.6)
    F.b(-w / 2 - 0.4, 4.0, -w / 2 + 8.0, 22.0, 25.0, 26.8, "throw", 0.8)        # a knit throw over the arm
    F.b(-w / 2 - 0.9, 4.0, -w / 2 + 0.6, 22.0, 13.0, 26.0, "throw", 0.5)
    F.coll(-w / 2, 0, w / 2, 36, 0, 26)
    F.coll(xr, 36, w / 2, rt, 0, 26)


def armchair(F):
    """leather club chair, centred, front at +py"""
    m = "leather"
    for sx in (-15.0, 13.0):
        for sy in (-15.0, 13.0):
            F.b(sx, sy, sx + 2, sy + 2, 0.0, 4.0, "walnut")
    F.b(-16, -16, 16, 16, 4.0, 15.0, m, 2.0)
    for sx in (-16.0, 10.0):
        F.b(sx, -16, sx + 6, 16, 4.0, 25.0, m, 2.8)
    F.b(-12, -16, 12, -8, 13.0, 33.0, m, 3.0)
    F.b(-10.2, -9.0, 10.2, 15.5, 14.5, 20.0, m, 2.4)
    F.b(-8.0, -9.0, 8.0, -4.0, 19.0, 31.0, "pillowB", 2.4)


WALLED = ("vanity", "toilet", "wd", "tv", "piano", "buffet", "dresser", "bed", "rod", "shelf", "counter")


def item(kind, x, y, facing, kw):
    F = Fr.facing(x, y, facing)
    if kind in WALLED:
        F = wall_frame(F)

    def B(lx0, ly0, lx1, ly1, z0, z1, mat, solid=True, r=0.0):
        F.b(lx0, ly0, lx1, ly1, z0, z1, mat, r, solid and z0 < 30)

    if kind == "counter":
        kitchen_run(F, kw.get("w", 48), kw.get("d", 25), kw)
    elif kind == "island":
        w, d = kw.get("w", 72), kw.get("d", 42)
        y0, y1 = -d / 2 + 10, d / 2 - 1.5
        B(-w / 2 + 0.75, y0 + 0.75, w / 2 - 0.75, y1 - 0.75, 4.0, 34.25, "cabIsland")
        B(-w / 2 + 3, y0 + 3, w / 2 - 3, y1 - 3, 0.0, 4.0, "cabIsland", False)
        F.b(-w / 2, y0, -w / 2 + 0.75, y1, 0.0, 34.25, "cabIsland")
        F.b(w / 2 - 0.75, y0, w / 2, y1, 0.0, 34.25, "cabIsland")
        n = max(2, round((w - 1.5) / 18))
        uw = (w - 1.5) / n
        HW_SIDE[0] = 1
        for i in range(n):
            u0 = -w / 2 + 0.75 + uw * i
            shaker(F, u0, u0 + uw, 27.5, 33.5, y1 - 0.75, "cabIsland", rail=1.5, hw="cup", hwz=31.0, hwmat="brassOld")
            shaker(F, u0, u0 + uw, 4.5, 27.25, y1 - 0.75, "cabIsland", hw="knob", hwz=24.0, hwmat="brassOld")
            HW_SIDE[0] = -HW_SIDE[0]
            shaker(F, u0, u0 + uw, 4.5, 33.5, y0 + 0.75, "cabIsland", rail=3.0, flip=True)     # paneled seating side
        for sx in (-w / 2, w / 2):                                                       # end panels
            G = F.sub(sx, (y0 + y1) / 2, -math.pi / 2 if sx > 0 else math.pi / 2)
            shaker(G, -(y1 - y0) / 2 + 0.5, (y1 - y0) / 2 - 0.5, 4.5, 33.5, 0.0, "cabIsland", rail=3.0)
        F.b(-w / 2 - 1.0, -d / 2, w / 2 + 1.0, d / 2, 34.25, 36.0, "butcher")
        for i in range(kw.get("stools", 0)):
            cx = -w / 2 + w * (i + 0.5) / kw["stools"]
            stool(F.sub(cx, -d / 2 - 10.0))
            F.coll(cx - 8, -d / 2 - 18, cx + 8, -d / 2 - 2, 0, 26)
        F.c(w / 2 - 18, 4.0, 4.0, 6.5, 36.0, 39.0, "walnut", 24, 1)       # a wooden bowl of fruit
        F.c(w / 2 - 18, 4.0, 4.0, 4.2, 36.0, 37.2, "walnut", 24)
        for (fx, fy, fm) in ((-2.0, 0.5, "fruitR"), (1.6, 1.0, "fruitO"), (0.0, -2.0, "fruitG"), (-1.2, 2.6, "fruitR"), (2.0, -1.8, "fruitO"), (-2.8, -1.6, "fruitG")):
            F.bl(w / 2 - 18 + fx, 4.0 + fy, 38.6, 1.5, 1.5, 1.4, fm)
        F.b(-w / 2 + 6, -2.0, -w / 2 + 22, 9.0, 36.0, 37.0, "oak", 0.3)    # cutting board
        F.c(-w / 2 + 30, 4.0, 2.3, 2.3, 36.0, 44.0, "ceramic", 14)          # a pitcher of flowers
        for k in range(5):
            F.bl(-w / 2 + 30 + math.cos(k * 1.3) * 2.0, 4.0 + math.sin(k * 1.3) * 2.0, 46.5 + (k % 2) * 1.5, 2.2, 2.2, 1.8, "flower" if k % 2 else "leaf")
    elif kind == "wh":
        pass                                     # drawn from the plumbing model in water_heater()
    elif kind == "vanity":
        w = kw.get("w", 36)
        B(-w / 2 + 0.5, 0, w / 2 - 0.5, 20.5, 4.0, 33.0, "walnut")
        B(-w / 2 + 3, 0, w / 2 - 3, 18.0, 0.0, 4.0, "walnut", False)
        for sx in (-w / 2, w / 2 - 2.5):
            F.b(sx, 0.0, sx + 2.5, 21.0, 0.0, 33.0, "walnut")
        ns = kw.get("sinks", 1)
        n = max(1, round(w / 20))
        uw = (w - 5) / n
        for i in range(n):
            u0 = -w / 2 + 2.5 + uw * i
            shaker(F, u0, u0 + uw, 25.0, 32.0, 20.5, "walnut", rail=1.5, hw="cup", hwz=28.5, hwmat="bronze")
            shaker(F, u0, u0 + uw, 5.0, 24.5, 20.5, "walnut", hw="knob", hwz=21.0, hwmat="bronze")
        F.b(-w / 2, 0, w / 2, 22.0, 33.0, 34.5, "marble")
        F.b(-w / 2, 0, w / 2, 0.75, 34.5, 38.5, "marble")
        for i in range(ns):
            sx = -w / 2 + w * (i + 0.5) / ns
            F.c(sx, 11.5, 5.2, 7.2, 34.5, 39.5, "porcelain", 24, 1)
            F.c(sx, 11.5, 5.2, 5.4, 34.5, 35.3, "porcelain", 24)
            F.t((sx, 2.5, 34.5), (sx, 2.5, 44.0), 0.5, "bronze")
            F.t((sx, 2.5, 44.0), (sx, 7.0, 43.0), 0.4, "bronze")
            mw = min(24.0, w / ns - 6)
            F.b(sx - mw / 2, 0.0, sx + mw / 2, 1.2, 44.0, 76.0, "frameWood", 0.3)        # framed mirror
            F.b(sx - mw / 2 + 1.6, 1.2, sx + mw / 2 - 1.6, 1.35, 45.6, 74.4, "mirror")
        F.c(-w / 2 + 4, 16.0, 1.6, 1.6, 34.5, 39.0, "ceramic", 10)
        F.b(w / 2 - 9, 14.0, w / 2 - 3, 20.0, 34.5, 36.5, "towel", 0.6)
    elif kind == "toilet":
        F.b(-9.5, 0.5, 9.5, 8.5, 16.0, 30.0, "porcelain", 1.4)
        F.b(-10.0, 0.0, 10.0, 9.0, 30.0, 31.2, "porcelain", 0.5)
        F.c(0, 16.0, 4.6, 5.5, 0.0, 9.0, "porcelain", 18)
        F.b(-7.5, 7.5, 7.5, 27.5, 9.0, 15.0, "porcelain", 3.2)
        F.b(-7.8, 8.0, 7.8, 27.8, 15.0, 16.0, "porcelain", 2.5)
        F.b(5.0, 8.6, 7.0, 9.6, 27.0, 28.0, "chrome", 0.3)
        F.coll(-10, 0, 10, 28, 0, 30)
    elif kind == "tub":
        w, d = kw.get("w", 60), kw.get("d", 30)
        B(-w / 2, d - 2.5, w / 2, d, 0, 16, "porcelain", True, 0.6)
        F.b(-w / 2, 0, w / 2, 2.5, 0, 16, "porcelain")
        F.b(-w / 2, 0, -w / 2 + 3.0, d, 0, 16, "porcelain")
        F.b(w / 2 - 3.0, 0, w / 2, d, 0, 16, "porcelain")
        F.b(-w / 2, 0, w / 2, d, 0, 2.5, "porcelain")
        F.b(-w / 2 + 3, 2.5, w / 2 - 3, d - 2.5, 2.4, 3.0, "porcelain")
        F.coll(-w / 2, 0, w / 2, d, 0, 16)
        surround(F, -w / 2, w / 2, d, 0.0, 84.0)
        F.t((-w / 2 + 1.0, d / 2, 22.0), (-w / 2 + 6.0, d / 2, 22.0), 0.6, "chrome")
        F.t((-w / 2 + 1.0, d / 2, 70.0), (-w / 2 + 6.0, d / 2, 72.0), 0.4, "chrome")
        F.b(-w / 2 + 5.0, d / 2 - 2.0, -w / 2 + 6.5, d / 2 + 2.0, 69.0, 73.0, "chrome", 0.6)
        F.t((-w / 2, d - 1.0, 78.0), (w / 2, d - 1.0, 78.0), 0.5, "chrome")          # shower rod and curtain
        A, Bp = F.p(-w / 2 + 1.0, d - 0.5), F.p(w / 2 - 14.0, d - 0.5)
        nx, ny = F.p(0, 1)[0] - F.p(0, 0)[0], F.p(0, 1)[1] - F.p(0, 0)[1]
        CURT.append([round(A[0], 2), round(A[1], 2), round(Bp[0], 2), round(Bp[1], 2), round(nx, 3), round(ny, 3), round(FF + 14.0, 2), round(FF + 77.5, 2), "curtainBath", 10])
    elif kind == "shower":
        w, d = kw.get("w", 60), kw.get("d", 36)
        B(-w / 2, 0, w / 2, d, 0, 3.5, "porcelain", False, 0.5)
        B(-w / 2, d - 0.5, w / 2, d, 3.5, 76, "glassIn")
        F.b(-w / 2, d - 0.9, w / 2, d - 0.5, 75.5, 76.5, "chrome")
        surround(F, -w / 2, w / 2, d, 3.5, 84.0, open_side_glass=True)
        F.t((0.0, 1.0, 72.0), (0.0, 6.0, 74.0), 0.45, "chrome")
        X, Y = F.p(0.0, 7.0)
        cone(X, Y, 3.5, 2.0, FF + 72.5, FF + 74.0, "chrome", 18)
        F.b(-1.8, 0.5, 1.8, 1.6, 44.0, 50.0, "chrome", 0.8)
        F.b(w / 2 - 12, 0.5, w / 2 - 4, 4.5, 40.0, 40.8, "chrome")
        for k in range(3):
            F.c(w / 2 - 10.5 + k * 2.6, 2.5, 1.0, 1.0, 40.8, 46.0 + k, "pc%d" % (k + 1), 10)
    elif kind == "wd" and kw.get("stacked"):                                  # stacked front-loaders: washer below, dryer above
        F.b(-13.5, 0, 13.5, 30, 0, 76, "porcelain", 1.0)
        F.coll(-13.5, 0, 13.5, 30, 0, 76)
        for (z0, z1) in ((0, 37.5), (38.5, 76)):
            F.b(-8, 29.6, 8, 31.4, z0 + 9.0, z0 + 25.0, "chrome", 7.6)
            F.b(-6.2, 31.0, 6.2, 31.8, z0 + 10.8, z0 + 23.2, "screen", 5.9)
            F.b(-12.5, 29.6, 12.5, 30.6, z1 - 6.0, z1 - 1.5, "screen", 0.4)
        F.b(-15, 0, 15, 12, 82.0, 82.75, "oak")                                 # shelf with baskets above
        for k in range(2):
            F.b(-13 + k * 14, 1.0, -1 + k * 14, 11.0, 82.75, 89.0, "wicker", 0.8)
    elif kind == "wd":
        for (a, b) in ((-27, -0.5), (0.5, 27)):
            F.b(a, 0, b, 28, 0, 38, "porcelain", 1.0)
            F.coll(a, 0, b, 28, 0, 38)
            cx = (a + b) / 2
            F.b(cx - 8, 27.6, cx + 8, 29.4, 9.0, 25.0, "chrome", 7.6)
            F.b(cx - 6.2, 29.0, cx + 6.2, 29.8, 10.8, 23.2, "screen", 5.9)
            F.b(a + 1, 27.6, b - 1, 28.6, 31.0, 36.5, "screen", 0.4)
            F.b(b - 6, 28.2, b - 3, 29.4, 32.5, 35.5, "chrome", 1.4)
        F.b(-27, 0, 27, 12, 56.0, 56.75, "oak")                                    # shelf with baskets above
        for k in range(3):
            F.b(-24 + k * 17, 1.0, -10 + k * 17, 11.0, 56.75, 63.0, "wicker", 0.8)
    elif kind == "utilsink":
        B(-12, 0, 12, 22, 0, 34, "porcelain")
    elif kind == "rod":
        w, dd = kw.get("w", 48), kw.get("d", 24)
        F.t((-w / 2, dd / 2, 66.0), (w / 2, dd / 2, 66.0), 0.6, "chrome")
        B(-w / 2, 0, w / 2, 12, 68, 68.75, "trimIn", False)
        if dd >= 20 and HC > 70:
            closet_clothes(F, w, dd)
    elif kind == "shelf":
        name, _ = room_at(*F.p(0, kw.get("d", 14) / 2))
        if "PANTRY" in name:
            pantry_shelves(F, kw.get("w", 48), kw.get("d", 14))
        else:
            closet_shelves(F, kw.get("w", 48), kw.get("d", 14))
    elif kind == "bed":
        w, l = kw.get("w", 60), kw.get("l", 80)
        BED_QUILT[0] = {0: "quilt1", 1: "quilt2", 2: "quilt3"}[BEDN[0] % 3]
        BEDN[0] += 1
        bed(F, w, l)
        for sgn in (-1, 1):
            px = sgn * (w / 2 + 3.5 + 11.5)
            if free(F.rect(px - 11.5, 0, px + 11.5, 18)):
                nightstand(F, px)
        Fw = wall_frame(F)
        ex = face_extent(Fw)
        if ex[1] - ex[0] > w + 30 and (ex[1] - ex[0]) < 300:
            if BEDN[0] == 1:                                           # the master bed: a shiplap accent wall behind it
                wall_panel(Fw, ex[0], ex[1], BASE_H, HC, "shiplap")
            picture(Fw, 0.0, 57.0, min(44.0, w * 0.6), 26.0, BEDN[0] % 4, "frameWood", 1.0, 0.5 if BEDN[0] == 1 else 0.0)
        rug(F, -w / 2 - 24, l * 0.38, w / 2 + 24, l + 26, 2)
    elif kind == "dresser":
        w = kw.get("w", 50)
        B(-w / 2, 0, w / 2, 19.5, 4.0, 35.0, "oakDark")
        for sx in (-w / 2 + 0.5, w / 2 - 2.5):
            for sy in (0.5, 16.5):
                F.b(sx, sy, sx + 2, sy + 2.5, 0.0, 4.0, "oakDark")
        F.b(-w / 2 - 0.75, 0, w / 2 + 0.75, 20.5, 35.0, 36.25, "oakDark", 0.3)
        for r_ in range(3):
            z0 = 5.0 + r_ * 10.0
            for c_ in range(2):
                u0 = -w / 2 + 0.5 + (w - 1) * c_ / 2
                shaker(F, u0, u0 + (w - 1) / 2, z0, z0 + 9.6, 19.5, "oakDark", rail=1.5, hw="cup", hwz=z0 + 6.0, hwmat="bronze")
        lamp(F, -w / 2 + 9, 10.0, 36.25, h=19.0)
        plant(F, w / 2 - 8, 10.0, 36.25, 0.8, "ceramic")
        F.b(-4.0, 6.0, 6.0, 14.0, 36.25, 38.0, "walnut", 0.4)
        picture(F, 0.0, 48.0, min(36.0, w - 10), 26.0, 0)
    elif kind == "sofa":
        if kw.get("ret"):
            sectional(F, kw.get("w", 104), kw["ret"])
        else:
            sofa(F, kw.get("w", 84))
    elif kind == "chair":
        G = F
        for (k2, x2, y2, f2, kw2) in PLAN.items:          # turn the chair toward the coffee table it sits by
            if k2 == "ctable" and math.hypot(x2 - x, y2 - y) < 140:
                G = Fr(x, y, math.atan2(-(x2 - x), (y2 - y)))
        armchair(G)
        G.coll(-16, -16, 16, 16, 0, 25)
    elif kind == "ctable":
        w, d = kw.get("w", 40), kw.get("d", 40)
        B(-w / 2, -d / 2, w / 2, d / 2, 15.75, 17.75, "oak", True, 0.3)
        for sx in (-w / 2 + 1.0, w / 2 - 3.5):
            for sy in (-d / 2 + 1.0, d / 2 - 3.5):
                F.b(sx, sy, sx + 2.5, sy + 2.5, 0.0, 15.75, "oakDark")
        F.b(-w / 2 + 2, -d / 2 + 2, w / 2 - 2, d / 2 - 2, 4.0, 5.0, "oakDark")
        F.b(-w / 2 + 2, -d / 2 + 2.5, w / 2 - 2, -d / 2 + 3.5, 12.5, 15.75, "oakDark")
        F.b(-w / 2 + 2, d / 2 - 3.5, w / 2 - 2, d / 2 - 2.5, 12.5, 15.75, "oakDark")
        books(Fr(F.x, F.y, F.a), -w / 2 + 4, -d / 2 + 4, -d / 2 + 13, 5.0, 6)
        F.b(-8.0, -4.0, 8.0, 8.0, 17.75, 18.5, "walnut", 0.3)                       # tray with a candle and a little plant
        F.c(-3.5, 2.0, 1.8, 1.8, 18.5, 23.0, "candle", 14)
        plant(F, 4.0, 2.0, 18.5, 0.55, "ceramic")
        F.b(-5.0, d / 2 - 14.0, 6.0, d / 2 - 6.0, 17.75, 19.0, "book3", 0.1)
        F.b(-4.0, d / 2 - 13.5, 5.0, d / 2 - 6.5, 19.0, 20.0, "book1", 0.1)
    elif kind == "table":
        w, d = kw.get("w", 72), kw.get("d", 42)
        B(-w / 2, -d / 2, w / 2, d / 2, 28.5, 30.25, "oak", False, 0.4)
        F.b(-w / 2 + 3, -d / 2 + 3, w / 2 - 3, -d / 2 + 4, 24.0, 28.5, "cream")
        F.b(-w / 2 + 3, d / 2 - 4, w / 2 - 3, d / 2 - 3, 24.0, 28.5, "cream")
        F.b(-w / 2 + 3, -d / 2 + 3, -w / 2 + 4, d / 2 - 3, 24.0, 28.5, "cream")
        F.b(w / 2 - 4, -d / 2 + 3, w / 2 - 3, d / 2 - 3, 24.0, 28.5, "cream")
        for (lx, ly) in [(-w / 2 + 4.5, -d / 2 + 4.5), (w / 2 - 4.5, -d / 2 + 4.5), (-w / 2 + 4.5, d / 2 - 4.5), (w / 2 - 4.5, d / 2 - 4.5)]:
            F.b(lx - 1.7, ly - 1.7, lx + 1.7, ly + 1.7, 21.0, 28.5, "cream")      # turned legs
            for (z0, z1, r0, r1) in ((19.5, 21.0, 1.25, 1.7), (11.0, 19.5, 1.5, 1.2), (9.0, 11.0, 1.3, 1.8), (1.0, 9.0, 1.7, 1.15), (0.0, 1.0, 1.15, 1.25)):
                F.c(lx, ly, r0, r1, z0, z1, "cream", 12)
        F.coll(-w / 2, -d / 2, w / 2, d / 2, 0, 30)
        n = max(1, int(w // 26))
        for i in range(n):
            cx = -w / 2 + w * (i + 0.5) / n
            for sgn in (-1, 1):
                windsor(F.sub(cx, sgn * (d / 2 + 6.0), math.pi if sgn > 0 else 0.0))
        for sgn in (-1, 1):                                            # a chair at each end: six in all
            windsor(F.sub(sgn * (w / 2 + 6.0), 0.0, math.pi / 2 if sgn > 0 else -math.pi / 2))
        F.b(-12, -4.5, 12, 4.5, 30.25, 32.5, "walnut", 1.5)                # a dough bowl of greenery and candles
        for k in range(7):
            F.bl(-9 + k * 3.0, (k % 2) * 1.5 - 0.7, 33.5, 3.0, 2.4, 1.8, "leaf" if k % 3 else "leaf2")
        for k in (-6.0, 0.0, 6.0):
            F.c(k, 0.0, 1.3, 1.3, 32.5, 36.5 + (k == 0) * 2, "candle", 12)
        rug(F, -w / 2 - 26, -d / 2 - 22, w / 2 + 26, d / 2 + 22, 1)
    elif kind == "tv":
        cw = 56.0
        Fw = wall_frame(F)
        lo, hi = face_extent(Fw)
        cw = min(cw, (hi - lo) - 2)
        F.b(-cw / 2, 0.5, cw / 2, 16.0, 3.0, 23.0, "walnut", 0, True)
        F.b(-cw / 2 - 0.5, 0.0, cw / 2 + 0.5, 16.5, 23.0, 24.25, "walnut", 0.3)
        for sx in (-cw / 2 + 0.5, cw / 2 - 2.5):
            for sy in (1.0, 13.0):
                F.b(sx, sy, sx + 2, sy + 2, 0, 3.0, "walnut")
        HW_SIDE[0] = -1
        shaker(F, -cw / 2 + 0.5, -cw / 2 + cw / 3, 3.5, 22.5, 16.0, "walnut", rail=2.0, hw="knob", hwz=13.0, hwmat="iron")
        HW_SIDE[0] = 1
        shaker(F, cw / 2 - cw / 3, cw / 2 - 0.5, 3.5, 22.5, 16.0, "walnut", rail=2.0, hw="knob", hwz=13.0, hwmat="iron")
        F.b(-cw / 6, 1.0, cw / 6, 15.0, 12.5, 13.25, "walnut")
        books(F, -cw / 6 + 1.0, 3.0, 13.0, 3.0, 9)
        F.b(-cw / 6 + 2.0, 4.0, cw / 6 - 2.0, 12.0, 13.25, 18.5, "wicker", 0.8)
        F.b(-25.5, 0.6, 25.5, 2.0, 38.0, 67.0, "black", 0.3)                     # 55 in. TV, wall-mounted
        F.b(-24.8, 2.0, 24.8, 2.1, 38.6, 66.4, "screen")
        lamp(F, -cw / 2 + 7, 8.0, 24.25, h=20.0)
        plant(F, cw / 2 - 8, 8.0, 24.25, 0.9, "terracotta")
        if hi - lo > 60:
            wall_panel(Fw, lo, hi, BASE_H, HC, "shiplap")
        rug_living(F)
    elif kind == "piano":
        m = "piano"
        F.b(-29.5, 0.0, 29.5, 14.0, 2.0, 49.0, m, 0.4)
        F.b(-30.0, -0.5, 30.0, 14.5, 49.0, 50.2, m, 0.4)
        for sx in (-29.5, 26.5):
            F.b(sx, 0.0, sx + 3.0, 26.0, 2.0, 30.0, m, 0.3)
            F.b(sx + 0.5, 22.0, sx + 2.5, 25.5, 0.0, 2.0, "brass", 0.3)
        F.b(-26.5, 0.0, 26.5, 24.5, 26.5, 28.5, m)
        F.b(-26.5, 14.0, 26.5, 20.0, 28.5, 28.9, "keys")
        for k in range(36):
            oct_, n_ = divmod(k, 5)
            pos = [1, 2, 4, 5, 6][n_]
            kx = -26.0 + (oct_ * 7 + pos) * (52.0 / 52) - 0.25
            if kx > 25.5:
                break
            F.b(kx - 0.25, 14.0, kx + 0.25, 17.5, 28.9, 29.5, "black")
        F.b(-26.5, 13.0, 26.5, 14.2, 28.5, 33.0, m)
        F.b(-26.5, 12.5, 26.5, 13.5, 36.0, 44.0, m)                                # music desk
        F.b(-8.0, 11.5, 8.0, 12.6, 36.5, 46.5, "paper")
        F.b(-27.5, 14.0, 27.5, 26.0, 2.0, 3.0, m)
        F.b(-27.5, 14.0, -26.5, 16.0, 3.0, 26.5, m)
        F.b(26.5, 14.0, 27.5, 16.0, 3.0, 26.5, m)
        F.b(-18, 36, 18, 50, 17.0, 19.5, m, 0.6, True)                             # bench
        F.b(-17.0, 37.0, 17.0, 49.0, 19.5, 20.5, "leather", 0.5)
        for sx in (-16.5, 14.5):
            for sy in (37.0, 47.0):
                F.b(sx, sy, sx + 2, sy + 2, 0.0, 17.0, m)
        F.coll(-30, 0, 30, 28, 0, 48)
        lamp(F, -22.0, 7.0, 50.2, h=16.0)
        plant(F, 21.0, 7.0, 50.2, 0.75, "ceramic", "trailing")
        F.b(4.0, 3.0, 12.0, 4.0, 50.2, 60.0, "frameWood", 0.2)
        picture(wall_frame(F), 0.0, 69.0, 30.0, 22.0, 2)
    elif kind == "buffet":
        m = "walnut"
        for sx in (-29.0, 27.0):
            for sy in (1.0, 18.0):
                F.c(sx + 1.0, sy + 1.0, 1.0, 1.3, 0.0, 6.0, m, 10)
        B(-30, 0, 30, 20.5, 6, 34, m)
        F.b(-31.0, -0.5, 31.0, 21.5, 34.0, 35.5, m, 0.4)
        for c_ in range(3):
            u0 = -29.5 + 59.0 * c_ / 3
            shaker(F, u0, u0 + 59.0 / 3, 28.5, 33.5, 20.5, m, rail=1.2, hw="cup", hwz=31.0, hwmat="brassOld")
            HW_SIDE[0] = 1 if c_ != 0 else -1
            shaker(F, u0, u0 + 59.0 / 3, 7.0, 28.0, 20.5, m, rail=2.5, hw="knob", hwz=19.0, hwmat="brassOld")
        lamp(F, -22.0, 10.0, 35.5, h=22.0)
        for k in (-4.0, 4.0):
            F.c(k, 10.0, 1.4, 1.0, 35.5, 45.0, "brassOld", 10)
            F.c(k, 10.0, 0.6, 0.6, 45.0, 52.0, "candle", 8)
        F.c(19.0, 11.0, 4.5, 7.0, 35.5, 39.0, "ceramic", 24, 1)
        F.c(19.0, 11.0, 4.5, 4.6, 35.5, 37.0, "ceramic", 24)
        for (fx, fy, fm) in ((-1.5, 0.5, "fruitG"), (1.8, 0.8, "fruitG"), (0.0, -1.8, "fruitO")):
            F.bl(19.0 + fx, 11.0 + fy, 38.6, 1.5, 1.5, 1.4, fm)
        picture(wall_frame(F), 0.0, 50.0, 40.0, 28.0, 0)
    elif kind == "woodstove":
        hearth_dressing(F)
    elif kind in ("fridge", "tallcab", "range", "sink2", "dw", "ah", "attic", "beamabove"):
        pass                                     # appliances are drawn in their counter run; the AH from the HVAC group


BEDN = [0]


def surround(F, x0, x1, d, z0, z1, open_side_glass=False):
    """subway-tile surround on the walls around a tub or shower (F local: back wall at py = 0, open toward +py)"""
    t = 1.0
    holes = []
    for wv in WINS:                                   # leave the window openings (with their casings) clear
        X0, Y0, X1, Y1 = wv["xy"]
        a_, b_ = F.inv(X0, Y0), F.inv(X1, Y1)
        if min(abs(a_[1]), abs(b_[1])) > 10:
            continue
        lo, hi = sorted([a_[0], b_[0]])
        holes.append((lo - CAS_W, hi + CAS_W, wv["z0"] - FF - 5.0, wv["z1"] - FF + 5.75))
    xs = sorted({x0, x1} | {min(max(v, x0), x1) for h in holes for v in h[:2]})
    for i in range(len(xs) - 1):
        a_, b_ = xs[i], xs[i + 1]
        hs = [h for h in holes if h[0] < (a_ + b_) / 2 < h[1]]
        if not hs:
            F.b(a_, -t + 0.6, b_, 0.6, z0, z1, "subway")
            continue
        h = hs[0]
        if h[2] > z0:
            F.b(a_, -t + 0.6, b_, 0.6, z0, min(h[2], z1), "subway")
        if h[3] < z1:
            F.b(a_, -t + 0.6, b_, 0.6, max(h[3], z0), z1, "subway")
    for (xe, sgn) in ((x0, -1), (x1, 1)):
        X, Y = F.p(xe - sgn * 1.0, d / 2)
        dist = march(X, Y, F.ca * sgn, F.sa * sgn, 8.0)
        if dist < 7.0:
            face = xe - sgn * 1.0 + sgn * dist
            a, b = sorted([face, face - sgn * t])
            F.b(a, 0.6, b, d, z0, z1, "subway")
        elif open_side_glass:
            F.b(xe - sgn * 0.5 if sgn > 0 else xe, 0.0, xe if sgn > 0 else xe + 0.5, d, z0, 76.0, "glassIn")


def closet_clothes(F, w, dd):
    rr = random.Random(int(F.x * 3 + F.y * 7))
    cols = ["cl1", "cl2", "cl3", "cl4", "cl5", "cl6"]
    x = -w / 2 + 3.0
    while x < w / 2 - 5:
        t = 1.0 + rr.random() * 1.6
        if rr.random() < 0.18:
            x += 3.0 + rr.random() * 4
            continue
        ln = 28.0 + rr.random() * 18.0
        F.b(x, dd / 2 - 9.5, x + t, dd / 2 + 9.5, 66.0 - ln, 64.8, cols[rr.randint(0, 5)], 0.4)
        x += t + 0.3
    for k in range(3):                                                     # boxes and bins on the shelf
        bx = -w / 2 + 6 + k * (w - 12) / 3
        if bx + 14 < w / 2:
            F.b(bx, 1.0, bx + 13, 11.0, 68.75, 76.0, "wicker" if k % 2 == 0 else "linenBox", 0.6)


def closet_shelves(F, w, dd):
    """closet shelving: painted shelves with folded clothes, shoes below, a few bins"""
    rr = random.Random(int(F.x * 5 + F.y * 3))
    for z in (12.0, 30.0, 48.0, 66.0, 84.0):
        F.b(-w / 2, 0, w / 2, dd, z, z + 0.75, "trimIn")
    for sx in (-w / 2, w / 2 - 0.75):
        F.b(sx, 0, sx + 0.75, dd, 0.0, 84.75, "trimIn")
    x = -w / 2 + 2
    while x < w / 2 - 6:                                                    # shoes on the bottom shelf
        F.b(x, 2.0, x + 3.4, 10.5, 12.75, 16.0, "leather" if rr.random() < 0.5 else "cl%d" % rr.randint(1, 6), 1.2)
        x += 4.2
    for z in (30.75, 48.75):
        x = -w / 2 + 2
        while x < w / 2 - 12:
            h = 4.0 + rr.random() * 7.0
            c_ = "cl%d" % rr.randint(1, 6)
            n = int(h / 1.5)
            for k in range(n):
                F.b(x, 1.0, x + 11.0, 11.0, z + k * 1.5, z + k * 1.5 + 1.45, c_, 0.6)
            x += 13.0
    x = -w / 2 + 2
    while x < w / 2 - 14:
        F.b(x, 1.0, x + 13.0, dd - 1.0, 66.75, 74.0, "wicker" if rr.random() < 0.5 else "linenBox", 0.6)
        x += 15.0
    for z in (84.75,):
        x = -w / 2 + 3
        while x < w / 2 - 12:
            F.b(x, 1.0, x + 11.0, 11.0, z, z + 6.0, "cl%d" % rr.randint(1, 6), 0.6)
            x += 14.0


def pantry_shelves(F, w, dd):
    """a stocked country pantry: painted wood shelves on cleats, five levels from 18 to 84 in., jars, crocks, cans, baskets"""
    rr = random.Random(int(F.x * 11 + F.y * 17))
    levels = [18.0, 34.5, 51.0, 67.5, 84.0]
    for z in levels:
        F.b(-w / 2, 0, w / 2, dd, z - 0.75, z, "cream")
        F.b(-w / 2, 0, w / 2, 0.75, z - 2.5, z - 0.75, "cream")                  # cleat on the back wall
        F.b(-w / 2, dd - 0.75, w / 2, dd, z - 1.5, z, "cream")                    # nosing
    # the floor: a crock and a couple of baskets of potatoes and onions
    x = -w / 2 + 3
    k = 0
    while x < w / 2 - 14:
        if k % 3 == 1:
            F.c(x + 6, dd / 2, 5.5, 5.0, 0.0, 12.0, "crock", 18)
        else:
            F.b(x, 1.5, x + 13, dd - 1.5, 0.0, 9.0, "wicker", 0.8)
            for j in range(5):
                F.bl(x + 2.5 + j * 2.0, dd / 2 + (j % 2) * 2 - 1, 9.4, 1.5, 1.3, 1.2, "potato" if k % 2 == 0 else "onion")
        x += 15.5
        k += 1
    for li, z in enumerate(levels):
        if z + 12 > HC - 6:
            hmax = HC - z - 2
        else:
            hmax = levels[li + 1] - z - 2.5 if li + 1 < len(levels) else 14.0
        x = -w / 2 + 1.5
        while x < w / 2 - 3:
            r = rr.random()
            if r < 0.28:                                     # glass canning jars with beans, flour, pasta, preserves
                rad = 1.8 + rr.random() * 0.8
                h = min(hmax - 1, 5.0 + rr.random() * 4.5)
                cx = x + rad
                for row in (dd * 0.3, dd * 0.68):
                    if row + rad > dd - 0.5:
                        continue
                    fill = "pc%d" % rr.randint(0, 6)
                    F.c(cx, row, rad - 0.15, rad - 0.15, z + 0.1, z + h * (0.5 + rr.random() * 0.4), fill, 12)
                    F.c(cx, row, rad, rad, z, z + h, "jar", 14)
                    F.c(cx, row, rad * 0.85, rad * 0.85, z + h, z + h + 0.7, "tin", 12)
                x += 2 * rad + 0.6
            elif r < 0.45:                                   # cans, two deep
                rad = 1.6
                for row in (dd * 0.3, dd * 0.7):
                    if row + rad > dd - 0.5:
                        continue
                    for st in range(2 if hmax > 10 else 1):
                        F.c(x + rad, row, rad, rad, z + st * 4.6, z + st * 4.6 + 4.5, "can%d" % rr.randint(1, 4), 12)
                x += 2 * rad + 0.4
            elif r < 0.62:                                   # boxes (cereal, crackers, pasta)
                bw = 2.4 + rr.random() * 1.5
                h = min(hmax - 1, 7.0 + rr.random() * 4.0)
                F.b(x, 1.0, x + bw, min(dd - 1.0, 8.5), z, z + h, "pc%d" % rr.randint(0, 6))
                x += bw + 0.3
            elif r < 0.80:                                   # a wire or woven basket
                bw = 9.0 + rr.random() * 3
                if x + bw > w / 2 - 1:
                    x += 2
                    continue
                F.b(x, 1.0, x + bw, dd - 1.0, z, z + min(hmax - 1, 5.5), "wicker", 0.7)
                x += bw + 0.8
            elif r < 0.92:                                   # enamel canisters
                rad = 2.6
                h = min(hmax - 1, 7.0)
                F.c(x + rad, dd / 2, rad, rad, z, z + h, "enamelW", 16)
                F.c(x + rad, dd / 2, rad * 0.95, rad * 0.6, z + h, z + h + 1.0, "enamelW", 16)
                x += 2 * rad + 0.8
            else:
                x += 2.0 + rr.random() * 3.0


def kitchen_run(F, w, d, kw):
    """a shaker run along a wall: base cabinets with drawers, soapstone counter, subway backsplash, uppers (or open shelves
    when a window is over the run), with the appliances that stand in it (fridge, pantry cabinet, range and hood, farmhouse
    sink, dishwasher) cut out of it"""
    cuts = []
    for (k2, x2, y2, f2, kw2) in PLAN.items:
        if k2 not in ("fridge", "tallcab", "range", "sink2", "dw"):
            continue
        lx, ly = F.inv(x2, y2)
        if abs(ly) > 6 or abs(lx) > w / 2 + 1:
            continue
        hw = {"fridge": 18, "tallcab": kw2.get("w", 24) / 2, "range": 15, "sink2": 16.5, "dw": 12}[k2]
        cuts.append((k2, lx - hw, lx + hw))
    wins = []
    for wv in WINS:
        x0, y0, x1, y1 = wv["xy"]
        a = F.inv(x0, y0)
        b = F.inv(x1, y1)
        if min(abs(a[1]), abs(b[1])) > 10:
            continue
        lo, hi = sorted([a[0], b[0]])
        if hi > -w / 2 and lo < w / 2:
            wins.append((lo, hi, wv["z0"] - FF, wv["z1"] - FF))
    X0, X1 = -w / 2, w / 2
    full = [(a, b) for k, a, b in cuts if k in ("fridge", "tallcab", "range")]

    def minus(spans, holes):
        out = []
        for (s0, s1) in spans:
            cur = [(s0, s1)]
            for (h0, h1) in holes:
                nxt = []
                for (c0, c1) in cur:
                    if h1 <= c0 or h0 >= c1:
                        nxt.append((c0, c1))
                        continue
                    if h0 > c0:
                        nxt.append((c0, h0))
                    if h1 < c1:
                        nxt.append((h1, c1))
                cur = nxt
            out += [c for c in cur if c[1] - c[0] > 0.5]
        return out
    base = minus([(X0, X1)], full)
    sinks = [(a, b) for k, a, b in cuts if k == "sink2"]
    dws = [(a, b) for k, a, b in cuts if k == "dw"]
    CAB, TOP = "cabinet", "counter"
    yf = d - 1.5 - 0.75                       # face of the cabinet boxes
    for (s0, s1) in base:
        for (c0, c1) in minus([(s0, s1)], sinks):
            F.b(c0, 0.0, c1, yf, 4.0, 34.5, CAB)
        for (a, b) in sinks:
            if s0 <= a and b <= s1:
                F.b(a, 0.0, b, yf, 4.0, 25.0, CAB)
        F.b(s0, 0.0, s1, yf - 3.0, 0.0, 4.0, "toe")
        for (u0, u1) in minus([(s0, s1)], sinks + dws):
            n = max(1, round((u1 - u0) / 19.0))
            uw = (u1 - u0) / n
            for i in range(n):
                a = u0 + uw * i
                HW_SIDE[0] = 1 if i % 2 == 0 else -1
                shaker(F, a, a + uw, 28.0, 33.75, yf, CAB, rail=1.5, hw="cup", hwz=31.0, hwmat="brassOld")
                shaker(F, a, a + uw, 4.25, 27.6, yf, CAB, hw="knob", hwz=24.0, hwmat="brassOld")
        for (a, b) in dws:
            F.b(a + 0.1, yf, b - 0.1, yf + 0.75, 4.25, 33.75, "stainless", 0.2)
            F.b(a + 1.5, yf + 1.3, b - 1.5, yf + 1.9, 31.0, 31.8, "stainless", 0.25)
            for e in (a + 2.0, b - 2.5):
                F.b(e, yf + 0.75, e + 0.5, yf + 1.5, 31.0, 31.8, "stainless")
        for (a, b) in sinks:
            shaker(F, a, b, 4.25, 25.0, yf, CAB, hw=None)
            F.b((a + b) / 2 - 0.1, yf, (a + b) / 2 + 0.1, yf + 0.8, 4.25, 25.0, "toe")
            for e in ((a + b) / 2 - 2.0, (a + b) / 2 + 2.0):
                F.b(e - 0.6, yf + 0.75, e + 0.6, yf + 1.9, 21.5, 22.7, "brassOld", 0.55)
    # countertop: soapstone, 1-1/2 in. over the doors, cut around the farmhouse sink
    for (s0, s1) in base:
        segs = minus([(s0, s1)], [(a + 0.5, b - 0.5) for (a, b) in sinks])
        for (c0, c1) in segs:
            F.b(c0, 0.0, c1, d, 34.5, 36.0, TOP)
        for (a, b) in sinks:
            if s0 <= a and b <= s1:
                F.b(a + 0.5, 0.0, b - 0.5, 2.0, 34.5, 36.0, TOP)
                # apron-front fireclay sink, a bridge faucet in unlacquered brass
                F.b(a, yf - 0.5, b, d + 0.6, 25.5, 35.6, "porcelain", 0.4)
                F.b(a + 0.5, 2.0, a + 1.5, yf - 0.5, 25.5, 35.9, "porcelain")
                F.b(b - 1.5, 2.0, b - 0.5, yf - 0.5, 25.5, 35.9, "porcelain")
                F.b(a + 0.5, 2.0, b - 0.5, 3.0, 25.5, 35.9, "porcelain")
                F.b(a + 1.5, 3.0, b - 1.5, yf - 0.5, 25.5, 27.0, "porcelain")
                cx = (a + b) / 2
                for e in (-4.0, 4.0):
                    F.t((cx + e, 1.2, 36.0), (cx + e, 1.2, 41.0), 0.55, "brassOld")
                    F.b(cx + e - 0.8, 0.4, cx + e + 0.8, 2.0, 41.5, 42.5, "brassOld", 0.3)
                F.t((cx - 4.0, 1.2, 39.0), (cx + 4.0, 1.2, 39.0), 0.45, "brassOld")
                F.t((cx, 1.2, 39.0), (cx, 1.2, 48.0), 0.5, "brassOld")
                F.t((cx, 1.2, 48.0), (cx, 5.0, 50.5), 0.5, "brassOld")
                F.t((cx, 5.0, 50.5), (cx, 9.0, 48.0), 0.5, "brassOld")
                F.t((cx, 9.0, 48.0), (cx, 9.5, 44.0), 0.5, "brassOld")
    # backsplash: 3 x 6 subway tile to the uppers (or under the window stool)
    tile_top = 54.0
    for (s0, s1) in minus([(X0, X1)], [(a, b) for k, a, b in cuts if k in ("fridge", "tallcab")]):
        cut_pts = sorted({s0, s1} | {min(max(v, s0), s1) for (lo, hi, z0, z1) in wins for v in (lo - 4.5, hi + 4.5)})
        for i in range(len(cut_pts) - 1):
            a, b = cut_pts[i], cut_pts[i + 1]
            m = (a + b) / 2
            top = tile_top
            for (lo, hi, z0, z1) in wins:
                if lo - 4.5 < m < hi + 4.5:
                    top = min(top, z0 - 4.6)
            for (r0, r1) in [(a2, b2) for k, a2, b2 in cuts if k == "range"]:
                if r0 - 3 < m < r1 + 3:
                    top = max(top, 64.0)
            if top > 36.05:
                F.b(a, 0.0, b, 0.4, 36.0, top, "subway")
    # tall pantry cabinet and fridge
    for (k, a, b) in cuts:
        if k == "tallcab":
            F.b(a, 0.0, b, yf, 4.0, 92.0, CAB, 0, True)
            F.b(a, 0.0, b, yf - 3, 0.0, 4.0, "toe")
            HW_SIDE[0] = -1
            shaker(F, a, b, 4.25, 52.0, yf, CAB, rail=2.5, hw="knob", hwz=40.0, hwmat="brassOld")
            shaker(F, a, b, 52.5, 91.75, yf, CAB, rail=2.5, hw="knob", hwz=56.0, hwmat="brassOld")
        elif k == "fridge":
            F.b(a + 1.0, 0.0, b - 1.0, 28.0, 0.0, 70.0, "dark", 0, True)
            F.b(a + 1.1, 28.0, (a + b) / 2 - 0.1, 29.5, 30.0, 69.5, "stainless", 0.3)
            F.b((a + b) / 2 + 0.1, 28.0, b - 1.1, 29.5, 30.0, 69.5, "stainless", 0.3)
            F.b(a + 1.1, 28.0, b - 1.1, 29.5, 3.5, 29.7, "stainless", 0.3)
            for e in ((a + b) / 2 - 2.0, (a + b) / 2 + 2.0):
                F.t((e, 31.2, 36.0), (e, 31.2, 62.0), 0.45, "stainless")
            F.t((a + 6.0, 31.2, 26.0), (b - 6.0, 31.2, 26.0), 0.45, "stainless")
            F.b(a + 0.75, 0.0, b - 0.75, yf, 72.0, 92.0, CAB)
            HW_SIDE[0] = 1
            shaker(F, a + 0.75, (a + b) / 2, 72.25, 91.75, yf, CAB, rail=2.25, hw="knob", hwz=75.0, hwmat="brassOld")
            HW_SIDE[0] = -1
            shaker(F, (a + b) / 2, b - 0.75, 72.25, 91.75, yf, CAB, rail=2.25, hw="knob", hwz=75.0, hwmat="brassOld")
            for sx in (a, b - 0.75):
                F.b(sx, 0.0, sx + 0.75, d - 0.5, 0.0, 92.0, CAB)
        elif k == "range":
            cx = (a + b) / 2
            F.b(a, 0.0, b, 26.0, 0.0, 35.75, "stainless", 0, True)
            F.b(a + 0.3, 0.5, b - 0.3, 26.5, 35.75, 36.25, "dark")
            for gx in (cx - 7.3, cx + 7.3):
                for gy in (6.0, 18.0):
                    F.b(gx - 6.6, gy - 5.6, gx + 6.6, gy + 5.6, 36.25, 37.0, "castiron")
                    X, Y = F.p(gx, gy)
                    cone(X, Y, 1.8, 1.6, FF + 36.25, FF + 37.1, "castiron", 10)
            F.b(a + 1.0, 26.0, b - 1.0, 27.2, 4.0, 27.0, "stainless", 0.3)
            F.b(a + 5.0, 27.0, b - 5.0, 27.4, 10.0, 23.0, "screen", 0.2)
            F.t((a + 3.0, 29.0, 25.0), (b - 3.0, 29.0, 25.0), 0.5, "stainless")
            for k2 in range(5):
                kx = a + 4.0 + k2 * (b - a - 8.0) / 4
                F.b(kx - 0.9, 26.0, kx + 0.9, 28.0, 30.2, 32.0, "castiron", 0.8)
            # a painted hood with a white oak band
            F.b(cx - 17.9, 0.0, cx + 17.9, 21.0, 64.0, 68.5, "oak")
            F.b(cx - 17.4, 0.0, cx + 17.4, 20.0, 68.5, 74.0, CAB)
            F.b(cx - 15.0, 0.0, cx + 15.0, 15.0, 74.0, 92.0, CAB)
            F.b(cx - 16.0, 0.0, cx + 16.0, 16.0, 91.0, 93.5, CAB, 0.3)
    # uppers: shaker wall cabinets to 92 in. with a crown, or open white-oak shelves where a window sits over the run
    up_spans = minus([(X0, X1)], [(a - 0.1, b + 0.1) if k != "range" else ((a + b) / 2 - 18.0, (a + b) / 2 + 18.0) for k, a, b in cuts if k in ("fridge", "tallcab", "range")])
    if wins:
        for (s0, s1) in minus(up_spans, [(lo - 5.0, hi + 5.0) for (lo, hi, z0, z1) in wins]):
            if s1 - s0 < 10:
                continue
            for z in (58.0, 72.0):
                F.b(s0 + 0.5, 0.0, s1 - 0.5, 10.0, z, z + 1.5, "oak")
                for e in (s0 + 3.0, s1 - 4.0):
                    F.b(e, 0.0, e + 1.0, 6.0, z - 5.0, z, "iron")
                open_shelf_dishes(F, s0 + 1.5, s1 - 1.5, z + 1.5)
    else:
        for (s0, s1) in up_spans:
            F.b(s0, 0.0, s1, 12.25, 54.0, 92.0, CAB)
            n = max(1, round((s1 - s0) / 18.0))
            uw = (s1 - s0) / n
            for i in range(n):
                HW_SIDE[0] = -1 if i % 2 == 0 else 1
                shaker(F, s0 + uw * i, s0 + uw * (i + 1), 54.25, 91.75, 12.25, CAB, rail=2.25, hw="knob", hwz=57.0, hwmat="brassOld")
            F.b(s0 - 0.5, 0.0, s1 + 0.5, 14.5, 92.0, 94.0, CAB, 0.3)
            F.b(s0, 0.0, s1, 12.25, 53.0, 54.0, CAB)
    # a few things on the counters: a crock of utensils by the range, canisters, a cutting board and a bowl
    rng = [(a, b) for k, a, b in cuts if k == "range"]
    snk = [(a, b) for k, a, b in cuts if k == "sink2"]
    if rng:
        a, b = rng[0]
        side = b + 6.0 if b + 14 < X1 else a - 6.0
        F.c(side, 7.0, 2.8, 2.6, 36.0, 43.0, "crock", 14)
        for k in range(5):
            F.t((side + (k - 2) * 0.6, 7.0, 42.0), (side + (k - 2) * 1.6, 7.0 + (k % 2) * 1.5, 50.0 + (k % 3)), 0.25, "oak")
        cs = a - 22.0 if a - 30 > X0 else b + 16
        F.b(cs, 0.6, cs + 14.0, 1.4, 36.0, 51.0, "butcher", 0.6)
        F.b(cs + 6.0, 0.4, cs + 8.0, 1.0, 48.0, 50.0, "butcher")
        cx0, sg = None, 1
        for (s0, s1) in base:
            for (k, a2, b2) in cuts:
                if k in ("tallcab", "fridge") and abs(s1 - a2) < 1.0 and s1 - s0 > 30:
                    cx0, sg = s1 - 4.0, -1
                if k in ("tallcab", "fridge") and abs(s0 - b2) < 1.0 and s1 - s0 > 30:
                    cx0, sg = s0 + 4.0, 1
        if cx0 is not None:
            for k, (r_, h) in enumerate(((3.0, 9.0), (2.6, 7.5), (2.2, 6.0))):
                F.c(cx0 + sg * (3.0 + k * 6.5), 6.0, r_, r_, 36.0, 36.0 + h, "enamelW", 18)
                F.c(cx0 + sg * (3.0 + k * 6.5), 6.0, r_ * 0.9, r_ * 0.5, 36.0 + h, 37.0 + h, "enamelW", 18)
    if snk:
        a, b = snk[0]
        F.c(b + 5.0, 4.0, 1.4, 1.4, 36.0, 42.0, "ceramic", 12)
        plant(F, a - 7.0, 6.0, 36.0, 0.7, "terracotta")
        F.b(a - 18.0, 8.0, a - 12.0, 16.0, 36.0, 37.6, "towel", 0.5)
    F.coll(X0, 0, X1, d, 0, 36)


def open_shelf_dishes(F, s0, s1, z):
    rr = random.Random(int(s0 * 13 + z))
    x = s0 + 1.0
    while x < s1 - 5:
        r = rr.random()
        if r < 0.35:
            for k in range(6):
                F.c(x + 5.0, 5.0, 5.0, 5.0, z + k * 0.6, z + k * 0.6 + 0.5, "plate", 24)
            x += 11.0
        elif r < 0.6:
            for k in range(3):
                F.c(x + 3.0, 5.0, 2.2, 3.2, z + k * 2.2, z + k * 2.2 + 2.1, "plate", 18)
            x += 7.0
        elif r < 0.85:
            for k in range(2):
                F.c(x + 1.9 + k * 4.0, 5.0, 1.7, 1.7, z, z + 3.8, "crock" if k else "plate", 12)
            x += 8.0
        else:
            F.c(x + 2.5, 5.0, 2.3, 2.3, z, z + 7.0, "jar", 14)
            F.c(x + 2.5, 5.0, 2.1, 2.1, z + 0.1, z + 5.0, "pc%d" % rr.randint(0, 6), 12)
            x += 5.5


def hearth_dressing(F):
    """the stove corner: the stone surround (the face of the ventilated heat shield), a stone mantel shelf, the fire glow"""
    if "shield" in FIRE:
        # the stone runs along the wall behind the stove, from the corner (or 6 in. past the shield) to the window casing
        sx0, sx1 = FIRE["shield"]
        X, Y = (sx0 + sx1) / 2, 8.0
        lo = X - march(X, Y, -1, 0, 80.0)
        hi = X + march(X, Y, 1, 0, 80.0)
        for wv in WINS:
            if wv["wall"] == "South":
                a_, b_ = wv["xy"][0] - CAS_W - 0.2, wv["xy"][2] + CAS_W + 0.2
                if a_ >= X:
                    hi = min(hi, a_)
                if b_ <= X:
                    lo = max(lo, b_)
        x0 = lo if (sx0 - 6.0) - lo < 8.0 else sx0 - 6.0
        x1 = hi if hi - (sx1 + 6.0) < 8.0 else min(hi, sx1 + 6.0)
        # the stone is the face of the heat shield: cement board on 1 in. non-combustible spacers, open 1 in. at the bottom and the top
        box(x0, 7.5, FF + 2.5, x1, 10.5, CEIL - 1.0, "stone")
        box(x0, 6.5, FF + 2.5, x1, 7.5, CEIL - 1.0, "dark")
        FIRE["surround"] = (x0, x1)
        box(x0, 10.5, FF + 60.0, x1 - 1.0, 16.0, FF + 63.0, "stone")        # a stone mantel shelf (nothing combustible near the stove)
        if "side" in FIRE:                                                  # around the corner: the side wall's shield, the same stone
            xw, ye = FIRE["side"]
            box(xw + 1.0, 10.5, FF + 2.5, xw + 4.0, ye, CEIL - 1.0, "stone")
            box(xw, 10.5, FF + 2.5, xw + 1.0, ye, CEIL - 1.0, "dark")
        for (cx, h) in ((x0 + 6, 7.0), (x0 + 10, 5.0)):
            cone(cx, 13.0, 1.6, 1.4, FF + 63.0, FF + 63.0 + h, "brassOld", 10)          # brass candlesticks (no candles)
    if "body" in FIRE:
        mn, mx = FIRE["body"]
        cx = (mn[0] + mx[0]) / 2
        yfr = mx[1]
        box(cx - 8.5, yfr, mn[2] + 5.0, cx + 8.5, yfr + 0.6, mn[2] + 20.0, "castiron")
        box(cx - 6.8, yfr + 0.6, mn[2] + 6.5, cx + 6.8, yfr + 0.75, mn[2] + 18.5, "fire")
        box(cx + 8.5, yfr + 0.6, mn[2] + 11.0, cx + 9.5, yfr + 2.6, mn[2] + 13.0, "brass")
        FIRE["light"] = (cx, yfr + 10.0, mn[2] + 12.0)
    # (no firewood on the hearth: it stays clear of the stove; keep the wood box outside the hearth's clearances)


def rug(F, x0, y0, x1, y1, pat):
    """an area rug, its rectangle in F's local frame, trimmed off walls, the hearth, doors and fixed cabinets"""
    r = list(F.rect(x0, y0, x1, y1))
    blocks = list(WALLR) + [o for o in OBST[len(WALLR):] if o in DOOR_OBST]
    if "hearth" in FIRE:
        mn, mx = FIRE["hearth"]
        blocks.append((mn[0] - 4, mn[1] - 4, mx[0] + 4, mx[1] + 4))
    for (kind, x, y, f, kw) in PLAN.items:
        if kind in ("counter", "island", "tv", "piano", "buffet", "dresser", "woodstove", "fridge", "tallcab", "range", "rod", "shelf"):
            fp = footprint(kind, x, y, f, kw)
            if fp:
                blocks.append(fp)
    cx, cy = F.p((x0 + x1) / 2, (y0 + y1) / 2)
    for _ in range(6):
        for o in blocks:
            if not overlaps(r, o, -0.1):
                continue
            opts = []
            if o[0] > cx:
                opts.append((2, o[0] - 3.0))
            if o[2] < cx:
                opts.append((0, o[2] + 3.0))
            if o[1] > cy:
                opts.append((3, o[1] - 3.0))
            if o[3] < cy:
                opts.append((1, o[3] + 3.0))
            if not opts:
                continue

            def loss(op):
                k, v = op
                return abs(r[k] - v) * ((r[3] - r[1]) if k in (0, 2) else (r[2] - r[0]))
            k, v = min(opts, key=loss)
            r[k] = v
    if r[2] - r[0] < 30 or r[3] - r[1] < 30:
        return
    RUG.append([round((r[0] + r[2]) / 2, 2), round((r[1] + r[3]) / 2, 2), round(r[2] - r[0], 2), round(r[3] - r[1], 2), pat])


DOOR_OBST = []


def rug_living(F_tv):
    """the living room rug: under the coffee table and the front legs of the sofa"""
    items = {k: (x, y, f, kw) for (k, x, y, f, kw) in PLAN.items}
    if "sofa" not in items or "ctable" not in items:
        return
    sx, sy, sf, skw = items["sofa"]
    S_ = Fr.facing(sx, sy, sf)
    w = skw.get("w", 84)
    RUG_ = (-w / 2 - 14, 22.0, w / 2 + 14, 36.0 + 56.0)
    rug(S_, *RUG_, 0)


# ====================================================================== curtains, pictures in the halls
def curtains():
    """linen drapery panels on a black iron rod each side of the windows in the bedrooms, living and dining rooms"""
    for wv in WINS:
        if wv["mark"] not in ("A", "B"):
            continue
        x0, y0, x1, y1 = wv["xy"]
        wall = wv["wall"]
        if wall == "South":
            F = Fr(0.0, 6.5, 0.0)
            a, b = x0, x1
        elif wall == "North":
            F = Fr(0.0, S.D - 6.5, math.pi)
            a, b = -x1, -x0
        elif wall == "East":
            F = Fr(S.L - 6.5, 0.0, math.pi / 2)
            a, b = y0, y1
        else:
            F = Fr(6.5, 0.0, -math.pi / 2)
            a, b = -y1, -y0
        mx, my = F.p((a + b) / 2, 24.0)
        name, _ = room_at(mx, my)
        if any(k in name for k in ("BATH", "LAUNDRY", "MECH", "CL", "PANTRY")):
            continue
        zr = wv["z1"] - FF + 8.0
        pw = 20.0                                   # each panel, gathered, beside the casing
        panels = []
        for (pa, pb) in ((a - CAS_W - pw + 5, a - CAS_W + 5), (b + CAS_W - 5, b + CAS_W + pw - 5)):
            r = F.rect(pa, 1.0, pb, 6.0)
            bad = any(overlaps(r, o, -0.2) for o in WALLR)
            if "surround" in FIRE:
                bad = bad or overlaps(r, (FIRE["surround"][0] - 14, 0, FIRE["surround"][1] + 14, 80))
            panels.append(None if bad else (pa, pb))
        if not any(panels):
            continue
        ra = panels[0][0] - 2 if panels[0] else a - CAS_W
        rb = panels[1][1] + 2 if panels[1] else b + CAS_W
        F.t((ra, 3.8, zr), (rb, 3.8, zr), 0.55, "iron")
        for e in (ra, rb):
            F.bl(e, 3.8, zr, 1.0, 1.0, 1.0, "iron")
        for e in (ra + 4, rb - 4):
            F.b(e - 0.4, 0.0, e + 0.4, 3.8, zr - 0.5, zr + 0.5, "iron")
        nx, ny = F.p(0, 1)[0] - F.x, F.p(0, 1)[1] - F.y
        for pn in panels:
            if not pn:
                continue
            A, B_ = F.p(pn[0], 3.9), F.p(pn[1], 3.9)
            CURT.append([round(A[0], 2), round(A[1], 2), round(B_[0], 2), round(B_[1], 2), round(nx, 3), round(ny, 3), round(FF + 0.6, 2), round(FF + zr - 0.7, 2), "drape", 7])


def hall_gallery():
    """a few framed pictures along the hall's long walls, between the doors"""
    for rm in PLAN.rooms:
        if rm["name"].replace("\n", " ") != "HALL":
            continue
        x0, y0, x1, y1 = PLAN.clear(rm["r"])
        for (yy, ang) in ((y0, 0.0), (y1, math.pi)):
            F = Fr((x0 + x1) / 2, yy, ang)
            spans = []
            # free stretches of the wall between door casings
            stops = sorted([(d["a"] - CAS_W - 4, d["b"] + CAS_W + 4) for d in PLAN.doors if d["orient"] == "h" and abs(d["c"] - yy) < 6])
            cur = x0 + 6
            for (sa, sb) in stops + [(x1 - 6, x1)]:
                if sa - cur > 26:
                    spans.append((cur, sa))
                cur = max(cur, sb)
            # keep clear of every switch, receptacle, the thermostat, the panel and the grilles on this face
            pz0, pz1 = FF + 54.0 - 4.0, FF + 54.0 + 30.0 + 4.0        # the pictures' band on the wall, with a margin
            things = [(d_["x"] - 1.5, d_["x"] + 1.5) for d_ in E.DEV if abs(d_["y"] - yy) < 4.5 and x0 <= d_["x"] <= x1
                      and d_["z"] + 2.0 > pz0 and d_["z"] - 2.0 < pz1]
            things += [(w_[0], w_[2]) for w_ in WALLDEV if w_[1] - 1 <= yy <= w_[3] + 1 and w_[5] > pz0 and w_[4] < pz1]
            out = []
            for (sa, sb) in spans:
                cur = [(sa, sb)]
                for (ta, tb) in things:
                    nxt = []
                    for (ca, cb) in cur:
                        if tb + 5 <= ca or ta - 5 >= cb:
                            nxt.append((ca, cb))
                            continue
                        nxt += [q for q in ((ca, ta - 5), (tb + 5, cb)) if q[1] - q[0] > 0]
                    cur = nxt
                out += [q for q in cur if q[1] - q[0] > 26]
            for i, (sa, sb) in enumerate(out):
                wdt = min(24.0, sb - sa - 6)
                cxw = (sa + sb) / 2
                lx, _ = F.inv(cxw, yy)
                picture(F, lx, 54.0, wdt, wdt * 1.25, (i + (1 if ang else 0)) % 4, "frameBlack")


# ====================================================================== equipment, grilles, the attic and the crawl space
LABELS = []        # printed labels: [cx, cy, cz, w, h, ang, [lines], style]
WALLDEV = []       # things on the wall faces pictures must keep clear of: (x0, y0, x1, y1, z0, z1)
PADS = []          # concrete pads the grass keeps off: [x0, y0, x1, y1] house inches
EXTRA = {}         # insulation and crawl-space ground cover specs for the page


def plate(F, px, z, w, h, lines, style="plate", off=0.0):
    """a printed label on the face py = off of frame F, centred at px, bottom at z above the floor"""
    X, Y = F.p(px, off)
    LABELS.append([round(X, 2), round(Y, 2), round(FF + z + h / 2, 2), round(w, 2), round(h, 2), round(F.a, 4), lines, style])


def grille(F, w, h, zc, blades, horiz=True, mat="regW", depth=0.45, border=1.0, dark=True):
    """a stamped-steel grille on the face py = 0 of frame F (face toward +py): border frame, dark throat, fixed blades"""
    x0, x1, z0, z1 = -w / 2, w / 2, zc - h / 2, zc + h / 2
    for (a, b, c, d) in ((x0, x1, z0, z0 + border), (x0, x1, z1 - border, z1), (x0, x0 + border, z0, z1), (x1 - border, x1, z0, z1)):
        F.b(a, 0.0, b, depth, c, d, mat)
    if dark:
        F.b(x0 + border, 0.02, x1 - border, 0.08, z0 + border, z1 - border, "regDark")
    n = blades
    for k in range(1, n + 1):
        if horiz:
            zz = z0 + border + (h - 2 * border) * k / (n + 1)
            F.b(x0 + border, 0.05, x1 - border, depth * 0.8, zz - 0.22, zz + 0.22, mat)
        else:
            xx = x0 + border + (w - 2 * border) * k / (n + 1)
            F.b(xx - 0.22, 0.05, xx + 0.22, depth * 0.8, z0 + border, z1 - border, mat)


def ceiling_grille(x, y, s, mat="regW", egg=False):
    """a ceiling register or return grille, s inches square face, flush under the drywall"""
    b = 1.1 if s < 12 else 1.4
    z0, z1 = CEIL - 0.4, CEIL
    for (a, c, d, e) in ((x - s / 2, y - s / 2, x + s / 2, y - s / 2 + b), (x - s / 2, y + s / 2 - b, x + s / 2, y + s / 2),
                         (x - s / 2, y - s / 2 + b, x - s / 2 + b, y + s / 2 - b), (x + s / 2 - b, y - s / 2 + b, x + s / 2, y + s / 2 - b)):
        box(a, c, z0, d, e, z1, mat)
    box(x - s / 2 + b, y - s / 2 + b, CEIL - 0.08, x + s / 2 - b, y + s / 2 - b, CEIL - 0.02, "regDark")
    inner = s - 2 * b
    if egg:                                                       # return: a square-cell eggcrate
        n = int(inner // 1.0)
        for k in range(1, n):
            u = -inner / 2 + inner * k / n
            box(x + u - 0.1, y - inner / 2, CEIL - 0.35, x + u + 0.1, y + inner / 2, CEIL - 0.05, mat)
            box(x - inner / 2, y + u - 0.1, CEIL - 0.35, x + inner / 2, y + u + 0.1, CEIL - 0.05, mat)
    else:                                                         # supply: stepped square louvers throwing four ways, a centre plate
        n = max(2, int((inner / 2 - 1.2) // 1.35))
        for k in range(n):
            r1 = inner / 2 - 0.35 - k * 1.35
            r0 = r1 - 0.95
            zb = CEIL - 0.45 - 0.25 * k
            box(x - r1, y - r1, zb, x + r1, y - r0, zb + 0.3, mat)
            box(x - r1, y + r0, zb, x + r1, y + r1, zb + 0.3, mat)
            box(x - r1, y - r0, zb, x - r0, y + r0, zb + 0.3, mat)
            box(x + r0, y - r0, zb, x + r1, y + r0, zb + 0.3, mat)
        rc = inner / 2 - 0.35 - n * 1.35
        if rc > 0.3:
            box(x - rc, y - rc, CEIL - 0.5 - 0.25 * n, x + rc, y + rc, CEIL - 0.2 - 0.25 * n, mat)


def registers():
    """supply registers (mep.REGISTERS), the hall return filter grille, the jumper's ceiling grilles, the transfer grilles"""
    for (room, x, y, d, cfm) in E.REGISTERS:
        ceiling_grille(x, y, {4: 8.0, 5: 10.0, 6: 10.0, 7: 12.0}.get(d, 10.0) + 2.0)
    for (nm, a, b, dj) in E.JUMPERS:
        for (x, y) in (a, b):
            ceiling_grille(x, y, dj + 2.0, egg=True)
    # the return filter grille in the hall ceiling (the filter behind it), ducted to the air handler
    rx, ry, rw, rl = E.RETURN
    ceiling_grille(rx, ry, max(rw, rl) + 2.0, egg=True)
    # transfer grilles: 14 x 6, high on the bedroom side, low on the hall side
    for (room, o, c, x) in E.TRANSFERS:
        half = wall_half(o, c, x - 1, x + 1)
        hall_y = PLAN.clear((174, 168, 384, 210))
        for side in (-1, 1):
            fy = c + side * half
            into_hall = hall_y[1] - 0.1 <= fy <= hall_y[3] + 0.1
            F = Fr(x, fy, 0.0 if side > 0 else math.pi)
            zc = 12.0 if into_hall else HC - 11.0
            grille(F, 15.5, 7.5, zc, 3, True, depth=0.4, border=0.9)
            WALLDEV.append((x - 10, fy - 2, x + 10, fy + 2, FF + zc - 6, FF + zc + 6))


def ceiling_devices():
    for (t, x, y, z0) in CEIL_DEV:
        if t == "SD":
            cone(x, y, 2.7, 2.9, CEIL - 1.6, CEIL - 0.3, "device", 24)
            cone(x, y, 3.0, 3.0, CEIL - 0.3, CEIL, "device", 24)
            cone(x, y, 0.25, 0.25, CEIL - 1.66, CEIL - 1.6, "ledGreen", 8)
        elif t == "EF":
            box(x - 6.0, y - 6.0, CEIL - 0.3, x + 6.0, y + 6.0, CEIL, "regW")
            box(x - 4.6, y - 4.6, CEIL - 0.9, x + 4.6, y + 4.6, CEIL - 0.3, "regW")
            for k in range(-3, 4):
                box(x - 4.0, y + k * 1.15 - 0.3, CEIL - 0.95, x + 4.0, y + k * 1.15 + 0.3, CEIL - 0.9, "regDark")
        elif t == "LA":
            # the attic's pull-chain light, on a block on the rafter near the stair
            box(x - 2.0, y - 2.0, z0 + 2.0, x + 2.0, y + 2.0, z0 + 4.0, "galv")
            cone(x, y, 1.9, 1.6, z0 + 0.6, z0 + 2.0, "porcelain", 16)
            blob(x, y, z0 - 0.8, 1.3, 1.3, 1.7, "bulb")
            tube((x + 1.0, y, z0 + 0.8), (x + 1.0, y, z0 - 9.0), 0.08, "brass")
            light(x, y, z0 - 1.0, 9.0, "attic", (0.0, 0.0, S.L + 144.0, S.D))


def air_handler():
    x0, y0, z0, x1, y1, z1 = E.AH["box"]
    sx0, sy0, sz0, sx1, sy1, sz1 = E.AH_STAND
    south = (y0 + y1) / 2 > S.D / 2                # at the laundry's north end it faces south, into the room
    fy, sfy = (y0, sy0) if south else (y1, sy1)    # the cabinet's and the stand's front faces
    sgn = -1.0 if south else 1.0                   # toward the room
    # return stand: galvanized sheet metal on the floor; filter door on its front
    box(sx0, sy0, sz0, sx1, sy1, sz1, "galv")
    box(sx0 + 0.5, min(sfy, sfy + sgn * 0.15), sz0 + 0.5, sx1 - 0.5, max(sfy, sfy + sgn * 0.15), sz0 + 1.5, "galv")
    for (a, b) in ((sz0 + 9.0, sz0 + 9.4), (sz0 + 20.0, sz0 + 20.4)):        # standing seams
        box(sx0 - 0.1, sy0 - 0.1, a, sx1 + 0.1, sy1 + 0.1, b, "galv")
    coll(sx0, sy0, sx1, sy1)
    # the air handler: painted cabinet, two front access doors with screws, a nameplate, the supply plenum up into the ceiling
    box(x0, y0, z0, x1, y1, z1, "ahCab")
    F = Fr((x0 + x1) / 2, fy, math.pi if south else 0.0)
    w = x1 - x0
    for (a, b) in ((0.5, 22.0), (22.6, z1 - z0 - 0.5)):
        F.b(-w / 2 + 0.6, 0.0, w / 2 - 0.6, 0.35, z0 - FF + a, z0 - FF + b, "ahCab")
        for sx in (-w / 2 + 1.4, w / 2 - 1.4):
            for sz in (a + 0.9, b - 0.9):
                F.b(sx - 0.3, 0.35, sx + 0.3, 0.55, z0 - FF + sz - 0.3, z0 - FF + sz + 0.3, "panelGray", 0.2)
    plate(F, 0.0, z0 - FF + 34.0, 9.0, 6.0, ["AIR HANDLER", "2-1/2 TON  5 kW HEAT", "208/240 V  1 PH", "MULTI-POSITION UPFLOW"], "plate", 0.4)
    plate(F, 0.0, z0 - FF + 10.0, 8.0, 3.0, ["CAUTION: DISCONNECT", "POWER BEFORE SERVICING"], "warn", 0.4)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    ztop = getattr(E, "BULKHEAD", None)[4] if getattr(E, "BULKHEAD", None) else CEIL       # into the dropped ceiling
    box(cx - 9.0, cy - 9.0, z1, cx + 9.0, cy + 9.0, ztop, "galv")
    box(cx - 9.6, cy - 9.6, z1, cx + 9.6, cy + 9.6, z1 + 1.0, "galv")                 # flange onto the cabinet
    tube((cx - 9.05, cy - 9.05, z1 + 6), (cx - 9.05, cy + 9.05, z1 + 6), 0.25, "foilTape")
    coll(x0, y0, x1, y1)
    # line set from the coil: insulated suction line and bare liquid line, out of the cabinet's front corner and down into the floor
    ls0 = next(d_ for d_ in E.DUCTS if d_["sys"] == "LS" and d_["desc"].startswith("Line set from"))
    lx, ly = ls0["p0"][0], ls0["p0"][1]
    tube((lx, fy - sgn * 0.5, FF + 40.0), (lx, ly, FF + 40.0), 1.1, "lineIns")
    tube((lx, ly, FF + 40.0), (lx, ly, FF), 1.1, "lineIns")
    tube((lx - 2.2, fy - sgn * 0.5, FF + 37.0), (lx - 2.2, ly - sgn * 0.4, FF + 37.0), 0.22, "copper")
    tube((lx - 2.2, ly - sgn * 0.4, FF + 37.0), (lx - 2.2, ly - sgn * 0.4, FF), 0.22, "copper")
    # disconnect for the air handler on the wall beside it (its J device) and the whip into the cabinet
    jd = next(d_ for d_ in E.DEV if d_["t"] == "J" and d_["ckt"] == 11)
    jx, jy, jz = jd["x"], jd["y"], jd["z"]
    box(jx - 3.6, jy - 4.5, jz - 7.0, jx, jy + 4.5, jz + 5.0, "panelGray")
    box(jx - 4.0, jy - 0.8, jz - 2.5, jx - 3.6, jy + 0.8, jz + 2.5, "black")
    tube((jx - 1.8, jy - sgn * 2.5, jz - 7.0), (jx - 1.8, fy + sgn * 2.0, jz - 13.0), 0.4, "flexCond")
    tube((jx - 1.8, fy + sgn * 2.0, jz - 13.0), (jx - 1.8, fy - sgn * 1.0, jz - 13.0), 0.4, "flexCond")
    WALLDEV.append((jx - 5, jy - 6, jx + 1, jy + 6, jz - 8, jz + 6))


def heat_pump():
    x0, y0, z0, x1, y1, z1 = E.HP["box"]
    px0, py0, pz0, px1, py1, pz1 = E.HP_PAD
    box(px0, py0, pz0, px1, py1, pz1, "concrete")
    PADS.append([px0, py0, px1, py1])
    box(x0 + 0.5, y0 + 0.5, z0, x1 - 0.5, y1 - 0.5, z0 + 2.5, "hpCab")                 # base pan
    box(x0 + 2.0, y0 + 2.0, z0 + 2.5, x1 - 2.0, y1 - 2.0, z1 - 6.5, "coilFin")        # the coil inside
    for (cx, cy) in ((x0, y0), (x1 - 2.5, y0), (x0, y1 - 2.5), (x1 - 2.5, y1 - 2.5)):  # corner posts
        box(cx, cy, z0, cx + 2.5, cy + 2.5, z1 - 1.5, "hpCab")
    # coil guards: horizontal louvers on the west, north and east sides
    for zz in [z0 + 4.0 + k * 2.4 for k in range(int((z1 - z0 - 7.0) / 2.4))]:
        box(x0 + 2.5, y1 - 0.9, zz, x1 - 2.5, y1 - 0.3, zz + 0.7, "hpCab")
        box(x0 + 0.3, y0 + 2.5, zz, x0 + 0.9, y1 - 2.5, zz + 0.7, "hpCab")
        box(x1 - 0.9, y0 + 2.5, zz, x1 - 0.3, y1 - 2.5, zz + 0.7, "hpCab")
    # the service side faces the house: a solid panel with the service valves, the nameplate
    box(x0 + 2.5, y0 + 0.3, z0 + 2.5, x1 - 2.5, y0 + 1.0, z1 - 1.5, "hpCab")
    box(x0 + 3.0, y0 + 0.0, z0 + 6.0, x0 + 15.0, y0 + 0.3, z1 - 6.0, "hpCab")
    F = Fr((x0 + x1) / 2, y0, math.pi)
    plate(F, 6.0, z0 - FF + 22.0, 8.0, 5.0, ["HEAT PUMP", "2-1/2 TON  VARIABLE SPEED", "208/230 V  R-454B"], "plate", 0.05)
    # top: the fan shroud with its wire guard
    for (a, b, c, d) in ((x0, y0, x1, y0 + 3.5), (x0, y1 - 3.5, x1, y1), (x0, y0 + 3.5, x0 + 3.5, y1 - 3.5), (x1 - 3.5, y0 + 3.5, x1, y1 - 3.5)):
        box(a, b, z1 - 1.5, c, d, z1, "hpCab")
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    rr = min(x1 - x0, y1 - y0) / 2 - 0.1
    cone(cx, cy, 14.6, rr, z1 - 1.3, z1 - 1.25, "hpCab", 48, 1)                    # top panel round the fan opening
    for (sx, sy) in ((-1, -1), (1, -1), (-1, 1), (1, 1)):                            # and its corners
        ex, ey = cx + sx * (rr - 3.4), cy + sy * (rr - 3.4)
        box(min(ex, ex + sx * 4.5), min(ey, ey + sy * 4.5), z1 - 1.35, max(ex, ex + sx * 4.5), max(ey, ey + sy * 4.5), z1 - 1.2, "hpCab")
    cone(cx, cy, 14.6, 14.6, z1 - 6.0, z1 - 1.25, "fanBlade", 48, 1)               # the shroud
    cone(cx, cy, 14.6, 14.6, z1 - 6.2, z1 - 6.0, "whTrim", 40)                     # the motor mount and coil space under the fan
    cone(cx, cy, 2.6, 2.6, z1 - 4.0, z1 - 2.0, "fanBlade", 16)
    for k in range(4):
        a = k * math.pi / 2 + 0.3
        obox(cx + math.cos(a) * 7.5, cy + math.sin(a) * 7.5, z1 - 3.2, 11.5, 5.5, 0.3, a + 0.25, "galv", 1.5)
    for r in (3.0, 5.2, 7.4, 9.6, 11.8, 14.0):
        cone(cx, cy, r, r + 0.5, z1 - 0.9, z1 - 0.5, "grilleWire", 40, 1)
    for k in range(8):
        a = k * math.pi / 4
        obox(cx + math.cos(a) * 8.8, cy + math.sin(a) * 8.8, z1 - 0.6, 12.0, 0.45, 0.45, a, "grilleWire")
    coll(x0, y0, x1, y1, 0.0, z1)
    # line set out of the skirt sleeve to the service valves; the disconnect on the wall behind it and its liquidtight whip
    sx = 456.0
    tube((sx, S.D + 9.9, 10.0), (sx, y0 - 8.0, 10.0), 1.1, "lineIns")
    tube((sx, y0 - 8.0, 10.0), (x0 + 5.0, y0 - 0.5, 12.0), 1.1, "lineIns")
    tube((sx + 2.4, S.D + 9.9, 9.0), (sx + 2.4, y0 - 7.0, 9.0), 0.22, "copper")
    tube((sx + 2.4, y0 - 7.0, 9.0), (x0 + 9.0, y0 - 0.5, 9.0), 0.22, "copper")
    for (vx, vz) in ((x0 + 5.0, 12.0), (x0 + 9.0, 9.0)):
        box(vx - 0.9, y0 - 1.4, vz - 0.9, vx + 0.9, y0, vz + 0.9, "brass")
    dx, dz = 500.0, 49.25
    yw = S.D + 3.2
    box(dx - 5.0, yw, dz - 8.0, dx + 5.0, yw + 4.0, dz + 6.0, "panelGray")
    box(dx - 4.6, yw + 4.0, dz - 7.6, dx + 4.6, yw + 4.3, dz + 5.6, "panelGray")
    box(dx + 1.5, yw + 4.3, dz - 1.0, dx + 2.5, yw + 5.5, dz + 3.0, "black")
    Fd = Fr(dx, yw + 4.3, 0.0)
    plate(Fd, -1.5, dz - FF + 0.0, 5.0, 3.0, ["A/C DISCONNECT", "60 A  240 V"], "warn", 0.05)
    tube((dx - 2.0, yw + 2.0, dz - 8.0), (dx - 2.0, yw + 2.0, 24.0), 0.45, "flexCond")
    tube((dx - 2.0, yw + 2.0, 24.0), (x1 - 4.0, y0 - 0.4, 24.0), 0.45, "flexCond")


def water_heater():
    """the 50 gal electric water heater: white enamel jacket on its pan, element covers, the rating label, cold and hot at the
    top, the T&P valve and its CPVC line, the pan drain, the power whip; and the exposed PEX in the mechanical closet"""
    cx, cy = E.WH_C
    cone(cx, cy, 13.0, 13.0, FF, FF + 0.2, "panPlastic", 36)
    cone(cx, cy, 13.0, 13.25, FF + 0.2, FF + 2.0, "panPlastic", 36, 1)
    cone(cx, cy, 12.6, 12.85, FF + 0.2, FF + 1.9, "panPlastic", 36, 1)
    cone(cx, cy, 11.05, 11.05, FF + 1.5, FF + 3.5, "whTrim", 36)
    cone(cx, cy, 11.0, 11.0, FF + 3.5, FF + 57.0, "whJacket", 36)
    cone(cx, cy, 11.0, 10.2, FF + 57.0, FF + 58.6, "whJacket", 36)
    cone(cx, cy, 10.2, 8.0, FF + 58.6, FF + 59.3, "whTrim", 36)
    # face the closet door (the door is in the closet's south wall)
    door = [d for d in PLAN.doors if d["orient"] == "h" and d["c"] == 306]
    tx, ty = ((door[0]["a"] + door[0]["b"]) / 2, 306.0) if door else (cx + 30.0, cy - 40.0)
    a = math.atan2(-(tx - cx), ty - cy)
    F = Fr(cx, cy, a)
    for (z0, z1) in ((9.0, 17.0), (41.0, 49.0)):                    # element and thermostat covers
        F.b(-3.6, 10.9, 3.6, 11.35, z0, z1, "whJacket", 0.4)
    plate(F, 0.0, 22.0, 8.5, 12.0, ["50 GAL  ELECTRIC", "4500 W  240 V", "UPPER / LOWER ELEMENTS", "", "ENERGY GUIDE", "$ 520 / yr"], "energy", 11.05)
    # cold in and hot out on top: brass nipples, dielectric unions, PEX
    for (dx_, col) in ((-6.0, "pexBlue"), (6.0, "pexRed")):
        cone(cx + dx_, cy, 0.55, 0.55, FF + 59.3, FF + 61.5, "brassOld", 10)
        cone(cx + dx_, cy, 0.95, 0.95, FF + 61.0, FF + 62.4, "brassOld", 6)
    # T&P valve on the east side near the top
    tx0 = cx + 11.0
    box(tx0, cy - 1.0, FF + 48.5, tx0 + 2.2, cy + 1.0, FF + 51.5, "brassOld")
    box(tx0 + 0.4, cy - 0.8, FF + 51.5, tx0 + 1.6, cy + 0.8, FF + 53.0, "brassOld")
    box(tx0 + 1.6, cy - 0.35, FF + 52.4, tx0 + 4.0, cy + 0.35, FF + 52.8, "brassOld")      # test lever
    # junction box on the wall and the flex whip to the heater's top junction box
    for (t, jx, jy, jz) in [(d_["t"], d_["x"], d_["y"], d_["z"]) for d_ in E.DEV if d_["t"] == "J"]:
        if abs(jx - cx) < 20 and abs(jy - cy) < 20:
            box(jx - 2.0, jy - 2.0, jz - 2.0, jx + 2.0, jy, jz + 2.0, "panelGray")
            tube((jx, jy - 1.0, jz - 2.0), (cx + 2.0, cy + 9.0, FF + 66.0), 0.35, "flexCond")
            tube((cx + 2.0, cy + 9.0, FF + 66.0), (cx + 2.0, cy + 6.5, FF + 59.3), 0.35, "flexCond")
            box(cx + 0.5, cy + 5.0, FF + 58.6, cx + 3.5, cy + 8.0, FF + 59.6, "whTrim")
    # exposed piping in the closet (from the plumbing model): PEX, the CPVC relief line, the pan drain
    mc = PLAN.clear((174, 306, 240, 384))
    col = {"COLD": "pexBlue", "HOT": "pexRed", "COND": "cpvc"}
    for p in E.PIPES:
        a_, b_ = p["p0"], p["p1"]
        if p["sys"] not in col:
            continue
        tp = p["desc"].startswith("Water heater T&P")
        inside = all(mc[0] - 1 <= q[0] <= mc[2] + 1 and mc[1] - 1 <= q[1] <= mc[3] + 1 for q in (a_, b_))
        if not (tp or inside) or (min(a_[2], b_[2]) < FF - 0.1 and not tp and max(a_[2], b_[2]) < FF + 0.1):
            continue
        za, zb = max(a_[2], FF) if not tp else a_[2], max(b_[2], FF) if not tp else b_[2]
        r = E.OD.get(p["size"], 0.875) / 2
        tube((a_[0], a_[1], za), (b_[0], b_[1], zb), r, col[p["sys"]] if not p["desc"].startswith("Water heater pan") else "pvcW")
    mx0, my0, mz0, mx1, my1, mz1 = E.MANIFOLD_BOX
    box(mx0 + 0.6, my0, mz0 + 7.0, mx1, my1, mz0 + 9.0, "pexRed")              # hot manifold bar
    box(mx0 + 0.6, my0, mz0 + 1.0, mx1, my1, mz0 + 3.0, "pexBlue")             # cold manifold bar
    for k in range(int((my1 - my0) // 2.0)):
        yy = my0 + 1.0 + k * 2.0
        box(mx1 - 0.2, yy - 0.5, mz0 + 0.6, mx1 + 0.4, yy + 0.5, mz0 + 3.4, "brass")
        box(mx1 - 0.2, yy - 0.5, mz0 + 6.6, mx1 + 0.4, yy + 0.5, mz0 + 9.4, "brass")
    coll(cx - 13, cy - 13, cx + 13, cy + 13, FF, FF + 60)


def panel_cover():
    """the 200 A panel's flush trim and door, proud of the hall wall's drywall"""
    P = E.PANEL
    face = P["face"]
    F = Fr((P["x0"] + P["x1"]) / 2, face, math.pi)                # local +y into the hall (south)
    w, z0, z1 = P["x1"] - P["x0"], P["z0"] - FF, P["z1"] - FF
    F.b(-w / 2 - 1.25, 0.0, w / 2 + 1.25, 0.25, z0 - 1.25, z1 + 1.25, "panelGray")       # flush trim
    F.b(-w / 2 + 0.25, 0.25, w / 2 - 0.25, 0.55, z0 + 0.25, z1 - 0.25, "panelGray")       # door
    F.b(w / 2 - 1.6, 0.55, w / 2 - 0.9, 0.95, (z0 + z1) / 2 - 1.8, (z0 + z1) / 2 + 1.8, "black", 0.2)   # latch
    for (sx, sz) in ((-w / 2 - 0.6, z0 - 0.6), (w / 2 + 0.6, z0 - 0.6), (-w / 2 - 0.6, z1 + 0.6), (w / 2 + 0.6, z1 + 0.6)):
        F.b(sx - 0.25, 0.25, sx + 0.25, 0.4, sz - 0.25, sz + 0.25, "panelGray", 0.2)
    plate(F, 0.0, z1 - 7.5, 9.0, 5.0, ["ELECTRICAL PANEL", "200 A MAIN  120/240 V", "40 SPACES", "DIRECTORY INSIDE DOOR"], "plate", 0.57)
    WALLDEV.append((P["x0"] - 2, face - 3, P["x1"] + 2, face + 1, P["z0"] - 2, P["z1"] + 2))


def attic_and_crawl(members):
    """the attic stair seen from above, the blown insulation and its dam; the crawl's ground cover and lights"""
    for (kind, x, y, f, kw) in PLAN.items:
        if kind != "attic":
            continue
        r = Fr.facing(x, y, f).rect(-kw.get("w", 22.5) / 2, 0, kw.get("w", 22.5) / 2, kw.get("l", 54))
        EXTRA["hatch"] = r
        box(r[0], r[1], CEIL, r[2], r[3], CEIL + 0.5, "deckPly")                       # the hatch panel's top
        # the folded ladder on it: three sections of stiles stacked, treads between, spring arms at the hinge end
        for k in range(3):
            zb = CEIL + 0.5 + k * 1.3
            for sx in (r[0] + 1.0, r[2] - 2.25):
                box(sx, r[1] + 2.0 + k * 1.0, zb, sx + 1.25, r[3] - 2.0 - k * 8.0, zb + 1.25, "joist")
            for t in range(3):
                ty = r[1] + 8.0 + k * 1.0 + t * 11.0
                if ty < r[3] - 4.0 - k * 8.0:
                    box(r[0] + 2.25, ty, zb + 0.1, r[2] - 2.25, ty + 3.5, zb + 0.85, "joist")
        for sx in (r[0] + 0.6, r[2] - 1.0):
            tube((sx, r[1] + 3.0, CEIL + 1.0), (sx, r[1] + 16.0, CEIL + 9.0), 0.35, "galv")
            tube((sx, r[1] + 16.0, CEIL + 9.0), (sx, r[1] + 26.0, CEIL + 4.0), 0.35, "galv")
        # plywood dam around the opening, standing above the blown insulation
        d0 = (r[0] - 1.5, r[1] - 3.5, r[2] + 1.5, r[3] + 3.5)
        top = CEIL + 0.5 + 20.0
        for (a, b, c, d) in ((d0[0], d0[1], d0[2], d0[1] + 0.75), (d0[0], d0[3] - 0.75, d0[2], d0[3]),
                             (d0[0], d0[1], d0[0] + 0.75, d0[3]), (d0[2] - 0.75, d0[1], d0[2], d0[3])):
            box(a, b, CEIL + 0.5, c, d, top, "damPly")
        EXTRA["dam"] = d0
    # blown fiberglass, about 18 in. (R-49), held off the roof deck at the eaves by the baffles
    tc = [m for m in members if m["group"].startswith("Roof/Rafters") and m["name"] == "Rafter"][0]
    (y_a, z_a), (y_b, z_b) = tc["pts"][3], tc["pts"][2]            # the rafter's underside: z = z_a + (y - y_a) * slope
    slope = (z_b - z_a) / (y_b - y_a)
    EXTRA["insul"] = dict(x0=1.5, y0=1.5, x1=S.L - 1.5, y1=S.D - 1.5, z0=CEIL + 0.5, top=CEIL + 0.5 + 18.0,
                          eave=round(z_a + (0.0 - y_a) * slope, 3), slope=round(slope, 4), D=S.D,
                          holes=[[round(v, 2) for v in EXTRA["dam"]]] if "dam" in EXTRA else [])
    # crawl: 6-mil poly ground cover over the soil inside the stem walls, lapped up the block; two work lights while you're down there
    xi0, yi0, xi1, yi1 = S.BLK, S.BLK, S.L - S.BLK, S.D - S.BLK
    piers = [[m["c"][0], m["c"][1], m["r"]] for m in members if m["group"] == "Foundation/Piers"]
    EXTRA["crawl"] = dict(x0=xi0, y0=yi0, x1=xi1, y1=yi1, piers=piers)
    for (lx, ly) in ((S.L * 0.28, S.D * 0.5), (S.L * 0.72, S.D * 0.5)):
        light(lx, ly, 20.0, 6.0, "crawl", (xi0, yi0, xi1, yi1))
    for m in members:                                               # the steps' landing pads
        if m["group"].endswith("Steps") and m["mat"] == "concrete":
            PADS.append([m["min"][0], m["min"][1], m["max"][0], m["max"][1]])


# ====================================================================== light fixtures and the lights they give
def fixtures():
    """draw every light fixture from the electrical devices and list the lights for the page: [x, y, z, cd, kind, box]"""
    p = PLAN
    lr = []
    for (t, x, y, z0, z1) in FIXTURES:
        name, rc = room_at(x, y)
        outside = name == "OUTSIDE" or t in ("LX",) or y < 0 or x > S.L
        if t == "LR":
            cone(x, y, 3.6, 3.6, CEIL - 0.3, CEIL, "trimIn", 20)
            cone(x, y, 2.6, 2.6, CEIL - 0.35, CEIL - 0.2, "glow", 20)
            lr.append((x, y, rc))
            continue
        if t == "L":
            cone(x, y, 2.6, 2.6, CEIL - 1.0, CEIL, "bronze", 14)
            cone(x, y, 0.4, 0.4, CEIL - 4.0, CEIL - 1.0, "bronze", 8)
            cone(x, y, 2.0, 2.4, CEIL - 5.0, CEIL - 4.0, "bronze", 14)
            cone(x, y, 4.0, 2.3, CEIL - 10.5, CEIL - 5.0, "glow", 20)       # schoolhouse milk-glass shade
            cd = 9.0 if any(k in name for k in ("CL", "MECH")) else 16.0
            light(x, y, CEIL - 10.0, cd, "down", rc)                        # from the shade's open bottom, downward
        elif t == "FAN":
            cone(x, y, 2.8, 2.8, CEIL - 1.0, CEIL, "bronze", 14)
            cone(x, y, 0.5, 0.5, CEIL - 7.0, CEIL - 1.0, "bronze", 8)
            cone(x, y, 4.2, 3.2, CEIL - 12.0, CEIL - 7.0, "bronze", 18)
            for k in range(5):
                a = k * 2 * math.pi / 5 + 0.3
                cx, cy = x + math.cos(a) * 14.0, y + math.sin(a) * 14.0
                obox(cx, cy, CEIL - 10.0, 22.0, 5.2, 0.35, a, "walnut", 0.1)
                obox(x + math.cos(a) * 4.5, y + math.sin(a) * 4.5, CEIL - 10.0, 6.0, 1.2, 0.5, a, "bronze")
            cone(x, y, 3.3, 3.6, CEIL - 14.5, CEIL - 12.0, "bronze", 16)
            blob(x, y, CEIL - 15.5, 3.6, 3.6, 2.4, "glow")
            light(x, y, CEIL - 17.0, 24.0, "lamp", rc)
        elif t == "LP" and not outside:
            zb = FF + 62.0
            for (k2, x2, y2, f2, kw2) in p.items:
                if k2 == "island" and abs(x2 - x) < 40 and abs(y2 - y) < 30:
                    zb = FF + 66.0
            tube((x, y, CEIL), (x, y, zb + 7.5), 0.25, "iron")
            cone(x, y, 2.6, 2.6, CEIL - 0.8, CEIL, "iron", 14)
            cone(x, y, 7.5, 1.6, zb + 0.5, zb + 7.5, "enamel", 24, 1)          # barn pendant
            cone(x, y, 1.6, 1.6, zb + 7.5, zb + 9.0, "enamel", 12)
            cone(x, y, 7.0, 7.0, zb + 0.45, zb + 0.6, "glow", 24)
            blob(x, y, zb + 3.5, 2.0, 2.0, 2.6, "bulb")
            light(x, y, zb - 1.0, 20.0, "lamp", rc)
        elif t == "LV":
            # the vanity light over the mirror(s), from the vanity it serves
            van = [(math.hypot(x2 - x, y2 - y), x2, y2, f2, kw2) for (k2, x2, y2, f2, kw2) in p.items if k2 == "vanity"]
            van = [v for v in van if v[0] < 24]
            if van:
                _, x2, y2, f2, kw2 = min(van)
                Fv = Fr.facing(x2, y2, f2)
                lx, _ = Fv.inv(x, y)
                vw = kw2.get("w", 30) * (0.8 if kw2.get("sinks", 1) > 1 else 0.7)
                zz = z0 - FF + 3.0
                Fv.b(lx - vw / 2, 0.0, lx + vw / 2, 1.2, zz - 0.8, zz + 0.8, "bronze", 0.4)
                n = 3 if vw > 30 else 2
                for k in range(n):
                    sx = lx - vw / 2 + vw * (k + 0.5) / n
                    Fv.b(sx - 0.6, 0.0, sx + 0.6, 4.5, zz - 0.5, zz + 0.5, "bronze")
                    Fv.c(sx, 4.5, 2.4, 3.4, zz + 0.5, zz + 5.5, "glow", 16)
                X, Y = Fv.p(lx, 12)
                light(X, Y, z0 + 2.0, 8.0, "lamp", rc)
        elif t == "LX":
            best = None
            for (dx, dy) in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if any(inside(x + dx * 4.0, y + dy * 4.0, r) for r in ext_bands()):
                    continue
                dd = march(x + dx * 4.0, y + dy * 4.0, -dx, -dy, 10.0, ext_bands())
                if best is None or dd < best[0]:
                    best = (dd, dx, dy)
            _, dx, dy = best
            ox, oy = x + dx * 2.6, y + dy * 2.6
            Fx = Fr(ox, oy, math.atan2(-dx, dy))
            zz = (z0 + z1) / 2 - FF
            Fx.b(-2.5, -0.5, 2.5, 0.6, zz - 5, zz + 5, "iron", 0.3)
            Fx.b(-0.5, 0.6, 0.5, 5.0, zz - 0.5, zz + 0.5, "iron")
            Fx.c(0, 6.5, 3.0, 3.0, zz - 6.0, zz - 5.0, "iron", 4)
            Fx.c(0, 6.5, 2.6, 2.6, zz - 5.0, zz + 4.0, "glowOut", 4)
            Fx.c(0, 6.5, 3.6, 0.6, zz + 4.0, zz + 7.0, "iron", 4)
            X, Y = Fx.p(0, 9.0)
            light(X, Y, FF + zz, 6.0, "ext", None)
        elif t == "LP":
            cone(x, y, 4.5, 4.5, z1 - 1.0, z1, "iron", 4)
            cone(x, y, 3.8, 4.2, z1 - 7.0, z1 - 1.0, "glowOut", 4)
            cone(x, y, 4.8, 4.8, z1 - 7.6, z1 - 7.0, "iron", 4)
            light(x, y, z1 - 9.0, 8.0, "ext", None)
    # recessed kitchen lights: each can throws its own cone of light down from just below its trim
    for (x, y, rc) in lr:
        light(x, y, CEIL - 1.0, 18.0, "can", rc)
    if lr:
        light(sum(q[0] for q in lr) / len(lr), sum(q[1] for q in lr) / len(lr), FF + 20.0, 1.3 * len(lr), "lamp", lr[0][2])
    for (X, Y, Z) in LAMPS:
        name, rc = room_at(X, Y)
        light(X, Y, Z, 5.0, "lamp", rc)
    if "light" in FIRE:
        x, y, z = FIRE["light"]
        light(x, y, z, 10.0, "fire", GREAT)
    # daylight bounce: a soft light just inside each window so rooms brighten toward their windows by day
    for wv in WINS:
        x0, y0, x1, y1 = wv["xy"]
        wall = wv["wall"]
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        n = {"South": (0, 1), "North": (0, -1), "East": (-1, 0), "West": (1, 0)}[wall]
        px, py = cx + n[0] * 40.0, cy + n[1] * 40.0
        name, rc = room_at(px, py)
        area = (wv["hb"] - wv["ha"]) * (wv["z1"] - wv["z0"]) / 144.0
        light(px, py, (wv["z0"] + wv["z1"]) / 2, 1.6 * area, "win", rc)


def light(x, y, z, cd, kind, rc):
    if kind == "ext":
        # outside: everything on the light's side of the house wall it hangs on, within 30 ft
        L, D = S.L, S.D
        bx = [x - 360, y - 360, z - 400, x + 360, y + 360, z + 200]
        if y < 0.5 and 0 <= x <= L:
            bx[4] = 0.5
        elif y > D - 0.5 and 0 <= x <= L:
            bx[1] = D - 0.5
        elif x > L - 0.5:
            bx[0] = L - 0.5
        elif x < 0.5:
            bx[3] = 0.5
        bx[2] = 0.0
    elif kind == "attic":
        bx = [rc[0], rc[1], CEIL + 0.2, rc[2], rc[3], S.RIDGE + 6.0]
    elif kind == "crawl":
        bx = [rc[0], rc[1], -2.0, rc[2], rc[3], FF - 0.3]
    else:
        r = rc or GREAT
        bx = [r[0] - 1.5, r[1] - 1.5, FF - 2.0, r[2] + 1.5, r[3] + 1.5, CEIL + 1.0]
    LIGHTS.append([round(x, 2), round(y, 2), round(z, 2), round(cd, 2), kind] + [round(v, 2) for v in bx])


def furnishings():
    p = PLAN
    DOOR_OBST[:] = OBST[len(WALLR):len(WALLR) + len(p.doors)]
    for (kind, x, y, facing, kw) in p.items:
        item(kind, x, y, facing, kw)


# ====================================================================== walking surfaces (house inches; z of the floor)
def floors():
    Z = []
    Z.append([0.0, 0.0, S.L, S.D, FF])
    Z.append([S.L, 0.0, S.L + 144.0, S.D, S.PORCH_DECK])
    Z.append([S.FRONT[0], S.FRONT[1], S.FRONT[2], 0.0, S.PORCH_DECK])
    r = S.RISER
    Z.append([504.0, -107.0, 576.0, -96.0, S.PORCH_DECK - r])
    Z.append([504.0, -118.0, 576.0, -107.0, S.PORCH_DECK - 2 * r])
    Z.append([S.L + 144.0, 104.0, S.L + 155.0, 176.0, S.PORCH_DECK - r])
    Z.append([S.L + 155.0, 104.0, S.L + 166.0, 176.0, S.PORCH_DECK - 2 * r])
    return Z


def rooms():
    p = PLAN
    out = []
    for rm in p.rooms:
        x0, y0, x1, y1 = rm["r"]
        nm = rm["name"].replace("\n", " ").title().replace("Cl.", "Closet").replace("Mech.", "Mechanical closet")
        out.append([nm, x0, y0, x1, y1])
    for (nm, r) in CLOSETS:
        out.append([nm.capitalize(), *r])
    out.append(["Kitchen", 432.0, 236.0, S.L, S.D])
    out.append(["Dining", 528.0, 0.0, S.L, 236.0])
    out.append(["Living room", 384.0, 0.0, 528.0, 236.0])
    out.append(["Living room", 384.0, 236.0, 432.0, 300.0])
    out.append(["East porch", S.L, 0.0, S.L + 144.0, S.D])
    out.append(["Front porch", S.FRONT[0], S.FRONT[1], S.FRONT[2], 0.0])
    return out


def main(out):
    members = MD.build()
    for L_ in (BOX, PRISM, TUBE, CYL, COLL, OBOX, CONE, BLOB, CURT, RUG, PIC, LIGHTS, FIXTURES, WINS, LAMPS, CEIL_DEV, LABELS, WALLDEV, PADS):
        L_.clear()
    FIRE.clear()
    EXTRA.clear()
    BEDN[0] = 0
    plan_setup()
    from_model(members)
    shell()
    furnishings()
    curtains()
    registers()
    panel_cover()
    air_handler()
    heat_pump()
    water_heater()
    ceiling_devices()
    attic_and_crawl(members)
    hall_gallery()
    fixtures()
    for b in [mm for mm in members if mm["group"] in ("Foundation/Stem wall", "Foundation/Bond beam") and mm["name"].startswith(("CMU block", "Bond-beam block"))]:
        coll(b["min"][0], b["min"][1], b["max"][0], b["max"][1], max(b["min"][2], 0.0), b["max"][2])
    front_walk()
    ops = []
    for wall in ("South", "North", "East", "West"):
        _, wops = Wl.frame(wall)
        for o in wops:
            ha, hb = o["u_ro"]
            x0, y0, x1, y1 = MD.ext_wall_xy(wall, ha, hb)
            a, b = (x0, x1) if wall in ("South", "North") else (y0, y1)
            z0 = FF + (Wl.RO_HEAD - o["ro_h"] if o["kind"] == "window" else 0.0)
            ops.append([wall[0], round(a, 2), round(b, 2), round(z0, 2), round(FF + Wl.RO_HEAD, 2)])
    data = dict(site=SITE, box=BOX, prism=PRISM, tube=TUBE, cyl=CYL, obox=OBOX, cone=CONE, blob=BLOB, curt=CURT, rug=RUG, pic=PIC,
                coll=COLL, floors=floors(), rooms=rooms(), ops=ops, lights=LIGHTS, labels=LABELS, pads=PADS, insul=EXTRA.get("insul"),
                crawl=EXTRA.get("crawl"),
                interior=[[round(v, 2) for v in r] for r in ([GREAT] + [PLAN.clear(rm["r"]) for rm in PLAN.rooms])],
                c=dict(L=S.L, D=S.D, FF=FF, CEIL=CEIL, PLATE=S.PLATE, HEEL=S.HEEL, PITCH=S.PITCH, EAVE=S.EAVE, RAKE=S.RAKE, DECK_T=S.DECK_T,
                       RIDGE=S.RIDGE, SID_BOT=S.SID_BOT, PORCH_DECK=S.PORCH_DECK, FRONT=list(S.FRONT),
                       FP_PITCH=S.FP_PITCH, FP_LEDGER_TOP=S.FP_LEDGER_TOP, FP_BEAM_TOP=S.FP_RAFTER_TOP_AT_BEAM, FP_POST_Y=S.FP_POST_Y,
                       PORCH_E=S.L + 144.0))
    tpl = open(os.path.join(HERE, "walkthrough_template.html")).read()
    html = tpl.replace("/*DATA*/null", json.dumps(data, separators=(",", ":")))
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "index.html"), "w") as f:
        f.write(html)
    print("wrote", os.path.join(out, "index.html"), f"{len(html) / 1e6:.1f} MB", "boxes", len(BOX), "parts", len(OBOX) + len(CONE) + len(BLOB),
          "lights", len(LIGHTS), "colliders", len(COLL))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "walkthrough"))
