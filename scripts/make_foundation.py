"""Foundation detail sheets F-1 to F-5: the 8 in. CMU stem wall on a continuous footing under the four outside walls, the piers
on the two inside girder lines (G2, G3) and under both porches, how to lay it out, dig, form, pour and lay it.

Every size comes from structure.py (S.STEM_*, S.BLK*, S.corner_footing(), S.SEWER_STEP, S.END_PIER_IN, S.BOLT_*, S.HOLDDOWN) and the
counts from the 3D model (model.py), so these sheets, S-1 and the model agree.

    .venv/bin/python scripts/make_foundation.py plans/structure
writes F-1 .. F-5 as PDF + PNG (make_structure.py also draws them, after S-1, into Structure_Option_C.pdf)
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.backends.backend_pdf import PdfPages  # noqa: E402
from matplotlib.patches import Circle, Rectangle, Polygon  # noqa: E402

import make_structure as MS  # noqa: E402
import model as MD  # noqa: E402
import structure as S  # noqa: E402

plt.rcParams["hatch.linewidth"] = 0.45
fi = MS.fi

# ---------------------------------------------------------------- the stem wall (inches, 0 = finished pad), from structure.py
BLK = S.BLK              # 8 in. CMU, actual
COURSE = S.COURSE        # 7-5/8 block + 3/8 joint
N_COURSE = S.N_COURSE    # 4 hollow + a bond-beam course on top
SILL_T = S.SILL_T        # 2x8 PT sill, flat
BLK_TOP = S.BLK_TOP
JOIST_BOT = BLK_TOP + SILL_T              # 23.25: the joists bear on the sill
FTG_TOP = S.STEM_FTG_TOP
FTG_T = S.STEM_FTG_T
FTG_BOT = S.STEM_FTG_BOT
FTG_W = S.STEM_FTG_W
WC = S.STEM_WC                            # wall / footing centreline, in from the outside face of the framing
F_OUT = S.STEM_F_OUT                      # footing edge outside the framing line
F_IN = S.STEM_F_IN
TR_W = FTG_W + 14.0                       # trench dug for board forms: 2x12 board + stake + kick block each side
T_OUT = WC - TR_W / 2
T_IN = WC + TR_W / 2
STEP = S.SEWER_STEP                       # north wall: footing stepped down one course at the building drain
STEP_TOP, STEP_BOT = FTG_TOP - COURSE, FTG_BOT - COURSE
END_PIER_IN = S.END_PIER_IN               # G2 / G3 end piers: column centre in from the end wall
BOLT_OC = S.BOLT_OC
BOLT = f"{MS.frac16(S.BOLT_D)[:-1]} in."  # 5/8 in.
CF = [tuple(S.corner_footing()[:4]), tuple(S.corner_footing(True)[:4])]   # combined footings at the SE / NE corners (x0, y0, x1, y1)
CF_BAR_OC = 12.0                          # #4 @ 12 in. each way, bottom mat
SHOULDER = (120.0, 6.0)                   # outside the stem walls the grade falls 6 in. in the first 10 ft (R401.3)
PORCH_LEVEL = 24.0                        # the pad stays level 2 ft past the porch deck edges (over the outer post footings)
PORCH_FALL = (36.0, 5.0)                  # then falls only 5 in. in the next 3 ft, then a swale
BB_OFF = 72.0                             # batter boards 6 ft outside the wall lines
PIER_BOT = S.FTG_BOT                      # pier footing bottoms

CONC = MS.CONC
PT = MS.PT
WOOD = MS.WOOD
CMU = "#c9c9c9"
SOIL = "#8a6d4b"
DIG = "#efe3cf"
RED = "#b03a2e"
STR = "#1f5fa8"          # string lines

_M = None


def model():
    global _M
    if _M is None:
        _M = MD.build()
    return _M


def ftin(v):
    """feet-inches to 1/8 in. for elevations and small sizes"""
    s = "-" if v < 0 else "+"
    v = abs(v)
    e = round(v * 8) / 8
    f = int(e // 12)
    i = e - f * 12
    whole = int(i)
    frac = i - whole
    fr = {0: "", 0.125: "1/8", 0.25: "1/4", 0.375: "3/8", 0.5: "1/2", 0.625: "5/8", 0.75: "3/4", 0.875: "7/8"}[round(frac, 3)]
    ins = f"{whole}-{fr}" if (fr and whole) else (fr if fr else f"{whole}")
    return f"{s}{f}'-{ins}\"" if f else f"{s}{ins}\""


def inch(v):
    """plain inches with eighths, no sign: 30-1/4\""""
    return ftin(v)[1:] if v >= 0 else ftin(-v)[1:]


# ---------------------------------------------------------------- piers, pads, sleeves, dowels (shared with S-1)
def piers():
    """every pier (structure.footings()): G2 / G3 house piers and all porch piers; 'combined' = pad poured with the wall footing"""
    return S.footings()


def on_corner(p):
    """a pier standing on a combined corner footing (no footing of its own; model.py flags it f['corner'])"""
    return any(c[0] < p["x"] < c[2] and c[1] < p["y"] < c[3] for c in CF)


def tag(p):
    if on_corner(p):
        return "CF"
    return p["ftg"] + ("-C" if p.get("combined") else "")


def pier_depth(p):
    """bottom of a pier's footing below the pad: the wall-footing pours (-C, CF) bottom out with the wall footing"""
    return -FTG_BOT if (p.get("combined") or on_corner(p)) else -PIER_BOT


def corner_footings():
    """plan rectangles (x0, y0, x1, y1) of the two combined corner footings, south-east then north-east"""
    return CF


def cf_bars(c, oc=CF_BAR_OC, cover=3.0):
    """the bottom mat of a corner footing: (bars running east-west, their length), (bars running north-south, their length)"""
    w, h = c[2] - c[0], c[3] - c[1]
    return (int((h - 2 * cover) // oc) + 1, w - 2 * cover), (int((w - 2 * cover) // oc) + 1, h - 2 * cover)


def _rods(where):
    return sorted((m["p0"][:2] for m in model() if m["group"] == "Hardware/Hold-downs" and m["name"].startswith("Hold-down rod, lower")
                   and where in m["name"]), key=lambda q: q[1])


def holddowns():
    """plan points of the two east-corner hold-down rods (model.py: HDU5 on the porch beam posts), south-east then north-east"""
    return _rods("corner footing")


def seg_holddowns():
    """plan points of the six east-wall segment-end hold-down rods (model.py: HDU2), south to north"""
    return _rods("wall footing")


def all_holddowns():
    """every hold-down rod, south to north: (mark, x, y, hold-down) - HD1 the south-east corner ... HD8 the north-east"""
    pts = [(x, y, S.HOLDDOWN) for (x, y) in holddowns()] + [(x, y, S.HD_SEG) for (x, y) in seg_holddowns()]
    pts.sort(key=lambda t: t[1])
    return [(f"HD{i + 1}", x, y, h) for i, (x, y, h) in enumerate(pts)]


def rod_z():
    """heights of the hold-down rod parts (model.py): nut and plate washer, coupler bottom / top, rod top"""
    m = model()
    lo = [q for q in m if q["group"] == "Hardware/Hold-downs" and q["name"].startswith("Hold-down rod, lower")][0]
    cp = [q for q in m if q["group"] == "Hardware/Hold-downs" and q["nom"] == "5/8 coupler nut"][0]
    up = [q for q in m if q["group"] == "Hardware/Hold-downs" and q["name"].startswith("Hold-down rod, upper")][0]
    return lo["p0"][2], cp["p0"][2], cp["p1"][2], up["p1"][2]


def pad_rect(p):
    """plan rectangle (x0, y0, x1, y1) of a pier's footing as poured (model.py): a G2 / G3 end pier's pad runs out to the
    wall footing, a front porch back-row pad back against it"""
    B = p["B"]
    x0, y0, x1, y1 = p["x"] - B / 2, p["y"] - B / 2, p["x"] + B / 2, p["y"] + B / 2
    if on_corner(p):
        return None
    if p.get("combined") and p["kind"] == "house":
        x0, x1 = (F_IN, x1) if p["x"] < S.L / 2 else (x0, S.L - F_IN)
    elif p.get("combined"):
        y1 = F_OUT
    return x0, y0, x1, y1


def sleeves():
    """the sleeves laid in with the block (model.py): (name, size, u along its wall, z centre, radius, wall), wall 'N', 'S', 'W'
    or 'E'; u is x on the north and south walls, y on the west and east walls. Clockwise from the west wall's south end."""
    out = []
    for m in model():
        if m["group"] == "Foundation/Stem wall" and m["kind"] == "tube":
            nm = m["name"].split(" (")[0]
            (x0, y0, z0), (x1, y1, _) = m["p0"], m["p1"]
            if abs(x0 - x1) > abs(y0 - y1):                 # runs east-west: through an end wall
                side, u = ("W" if x0 < S.L / 2 else "E"), y0
            else:
                side, u = ("S" if y0 < S.D / 2 else "N"), x0
            out.append((nm, m["nom"].split(",")[0], u, z0, m["r"], side))
    order = {"W": 0, "N": 1, "E": 2, "S": 3}
    return sorted(out, key=lambda t: (order[t[5]], t[2] if t[5] in "WN" else -t[2]))


def rod_marks(r, size=7.0, dx=8.0, in_dy=-4.0):
    """the eight hold-down rods on a plan sheet: a purple dot each, tagged HD1-HD8 just outside the east wall"""
    ep = [p for p in S.footings() if p["line"] == "EP" and abs(p["x"] - S.L) < 60]
    for (mk, x, y, h) in all_holddowns():
        r.ax.add_patch(Circle((x, y), 2.4, fc="#6a1b9a", ec="#111", lw=0.5, zorder=8))
        if h == S.HOLDDOWN:                                   # the corners: off the string line, clear of the corner pier
            r.text(S.L + dx, y + (-9 if y < S.D / 2 else 9), mk, size=size, weight="bold", c="#6a1b9a", ha="left", z=9)
        elif any(abs(p["y"] - y) < p["B"] / 2 + 4 for p in ep if not p.get("corner")):
            r.text(S.L - BLK - 3, y + in_dy, mk, size=size, weight="bold", c="#6a1b9a", ha="right", z=9)    # a porch pier pad outside: inside
        else:
            r.text(S.L + dx, y, mk, size=size, weight="bold", c="#6a1b9a", ha="left", z=9)


def short_sleeve(nm):
    """a sleeve's name, short enough for a table"""
    return (nm.replace(" sleeve", "").replace("Cleanout extension, head of the main", "Cleanout ext., head of main")
            .replace("Cleanout extension, head of the hall bath branch", "Cleanout ext., hall branch"))


def sleeve_at(side, u):
    """where a sleeve sits along its wall: x on the north and south walls, y on the end walls"""
    return f"{'x' if side in 'NS' else 'y'} {MS.fi8(u)}"


def pad_size(p):
    """a pier pad as poured, 'W x L' in whole inches (a -C pad runs out to the wall footing)"""
    x0, y0, x1, y1 = pad_rect(p)
    return f"{x1 - x0:.0f} x {y1 - y0:.0f}"


def course_of(z):
    """block course (1 = bottom) a height falls in; 0 below the footing top"""
    return int((z - FTG_TOP) // COURSE) + 1 if z >= FTG_TOP else 0


def dowels():
    """plan points of the #4 dowel cells: every corner, both jambs of each crawl door, and no more than 8 ft apart between
    (one list, shared with the model's grouted cells)"""
    return MD.dowel_pts()


def ring_len(off):
    """length (in.) of a rectangle line drawn `off` inches inside the outside face of the framing"""
    return 2 * ((S.L - 2 * off) + (S.D - 2 * off))


def _vol(m):
    if m["kind"] == "cyl":
        return math.pi * m["r"] ** 2 * (m["z1"] - m["z0"]) / 1728
    lo, hi = m["min"], m["max"]
    return (hi[0] - lo[0]) * (hi[1] - lo[1]) * (hi[2] - lo[2]) / 1728


def quantities():
    """material counts: concrete from the model's footings and piers, bolts and sill from the model, block and bars counted
    along the wall"""
    q = {}
    M = model()
    ps = piers()
    cl = ring_len(WC)                          # wall / footing centreline
    q["wall_lf"] = cl / 12
    wall_ftg = sum(_vol(m) for m in M if m["group"] == "Foundation/Stem wall footing")
    comb = sum(_vol(m) for m in M if m["group"] == "Foundation/Footings" and "with the wall footing" in m["name"])
    pier_ftg = sum(_vol(m) for m in M if m["group"] == "Foundation/Footings" and "with the wall footing" not in m["name"])
    q["cy_wall_ftg"] = (wall_ftg + comb) / 27
    q["n_corner"] = sum(1 for p in ps if on_corner(p))           # columns standing on a combined corner footing
    q["n_comb"] = sum(1 for p in ps if p.get("combined") and not on_corner(p))
    q["n_sep"] = len(ps) - q["n_comb"] - q["n_corner"]
    q["n_cf"] = len(CF)
    q["cy_pier_ftg"] = pier_ftg / 27
    q["cy_cols"] = sum(_vol(m) for m in M if m["group"] == "Foundation/Piers") / 27
    q["cy_total"] = q["cy_wall_ftg"] + q["cy_pier_ftg"] + q["cy_cols"]
    per_course = cl / 16.0
    n_vent = len(MD.SKIRT_VENTS)
    n_door = len(MD.CRAWL_DOORS)
    hollow = per_course * (N_COURSE - 1) - n_vent - n_door * 1.5 + (STEP[1] - STEP[0]) / 16.0     # + the extra course at the step
    bond = per_course - n_door * 1.5
    q["blk_hollow"] = math.ceil(hollow * 1.05)
    q["blk_bond"] = math.ceil(bond * 1.05)
    q["mortar_bags"] = math.ceil((q["blk_hollow"] + q["blk_bond"]) / 13)     # type S premix, about 13 block a bag (as the estimate)
    n_dowel = len(dowels())
    q["dowels"] = n_dowel
    grout_cf = cl / 12 * 0.26 + n_dowel * (N_COURSE - 1) * COURSE / 12 * 0.21
    q["cy_grout"] = grout_cf / 27
    q["bolts"] = sum(1 for m in M if m["group"] == "Hardware/Anchor bolts")
    sills = [m for m in M if m["group"] == "Foundation/Sill"]
    q["sill_lf"] = sum(max(m["max"][0] - m["min"][0], m["max"][1] - m["min"][1]) for m in sills) / 12
    q["sill_pcs"] = len(sills)
    q["saddles"] = sum(1 for m in M if m["group"] == "Foundation/Saddles" and m["name"].startswith("Saddle P"))
    bars_ftg = 2 * cl / 12 * 1.10 + 8 * 4          # (2) #4, laps, (4) corner bars x2
    bars_bb = cl / 12 * 1.10
    bars_v = n_dowel * (2.0 + 1.0 + (N_COURSE - 1) * COURSE / 12 + 2.0)   # dowel + lap bar
    bars_pads = sum(n * ln / 12 for c in CF for (n, ln) in cf_bars(c))  # corner footings: #4 @ 12 e.w., bottom mat
    bars_piers = 0.0
    for p in ps:
        n = 2 if p["B"] <= 24 else 3
        top = S.Z_PIER if p["kind"] == "house" else S.Z_PPIER
        mat = 0.0 if on_corner(p) else 2 * n * (p["B"] - 6) / 12      # a column on a corner footing uses that footing's mat
        bars_piers += mat + 4 * (top + pier_depth(p)) / 12
    q["rebar4_bars"] = math.ceil((bars_ftg + bars_bb + bars_v + bars_pads + bars_piers) * 1.1 / 20)
    q["tubes12"] = sum(1 for p in ps if p["pier_d"] == 12)
    q["tubes16"] = sum(1 for p in ps if p["pier_d"] > 12)
    # forms: both sides of the wall footing, less the stretch of each side that falls inside a corner footing, plus each corner
    # footing's own edges (its perimeter less the two {FTG_W} in. mouths where the wall footing runs in)
    inside = 0.0
    for c in CF:
        inside += (S.L - WC - c[0]) + (min(c[3], S.D - WC) - max(c[1], WC))
    q["form_lf"] = (2 * cl - 2 * inside) / 12 + 8 + sum(2 * ((c[2] - c[0]) + (c[3] - c[1])) - 2 * FTG_W for c in CF) / 12
    q["form_2x12"] = math.ceil(q["form_lf"] / 16 * 1.05)
    q["stakes"] = math.ceil(q["form_lf"] / 3) + 16
    q["stake_2x4"] = math.ceil(q["stakes"] / 4)
    q["spreaders"] = math.ceil(cl / 12 / 4)
    # the trench, plus each corner footing's dig (7 in. round it for the forms) outside the trench band
    def _ov(a, b):
        return max(0.0, min(a[2], b[2]) - max(a[0], b[0])) * max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    extra = 0.0
    m_ = (TR_W - FTG_W) / 2
    for c in CF:
        dg = (c[0] - m_, c[1] - m_, c[2] + m_, c[3] + m_)
        bands = [(T_OUT, T_OUT, S.L - T_OUT, T_IN), (T_OUT, S.D - T_IN, S.L - T_OUT, S.D - T_OUT), (S.L - T_IN, T_IN, S.L - T_OUT, S.D - T_IN)]
        extra += (dg[2] - dg[0]) * (dg[3] - dg[1]) - sum(_ov(dg, b) for b in bands)
    q["trench_cy"] = (cl * TR_W + extra) * (-FTG_BOT) / 1728 / 27
    q["n_piers"] = len(ps)
    q["n_house"] = sum(1 for p in ps if p["kind"] == "house")
    return q


# ---------------------------------------------------------------- detail drawing helper
class Det:
    """draw in real inches (x right, z up) at k sheet units per inch, origin at paper point (px, py)"""

    def __init__(self, sh, px, py, k):
        self.sh, self.r, self.ax = sh, sh.r, sh.r.ax
        self.ox, self.oy, self.k = sh.X(px), sh.Y(py), k
        self.u = sh.scale / 48.0

    def P(self, x, z):
        return self.ox + x * self.k, self.oy + z * self.k

    def rect(self, x0, z0, x1, z1, fc="none", ec="#222", lw=0.6, ls="-", z=3, hatch=None):
        a = self.P(min(x0, x1), min(z0, z1))
        self.ax.add_patch(Rectangle(a, abs(x1 - x0) * self.k, abs(z1 - z0) * self.k, fc=fc, ec=ec, lw=lw, ls=ls,
                                    zorder=z, hatch=hatch))

    def poly(self, pts, fc="none", ec="#222", lw=0.6, z=3, hatch=None, closed=True):
        self.ax.add_patch(Polygon([self.P(*p) for p in pts], closed=closed, fc=fc, ec=ec, lw=lw, zorder=z, hatch=hatch))

    def line(self, pts, c="#222", lw=0.6, ls="-", z=4):
        xs, ys = zip(*[self.P(*p) for p in pts])
        self.ax.plot(xs, ys, color=c, lw=lw, ls=ls, zorder=z, solid_capstyle="butt")

    def circ(self, x, z, rad, fc="none", ec="#222", lw=0.6, z_=5, ls="-"):
        self.ax.add_patch(Circle(self.P(x, z), rad * self.k, fc=fc, ec=ec, lw=lw, zorder=z_, ls=ls))

    def dot(self, x, z, d=0.5, c="#111"):
        self.ax.add_patch(Circle(self.P(x, z), max(d / 2 * self.k, 1.1 * self.u), fc=c, ec=c, lw=0.3, zorder=8))

    def text(self, x, z, s, size=6.5, ha="center", va="center", weight="normal", c="#111", rot=0, z_=9):
        X, Y = self.P(x, z)
        self.r.text(X, Y, s, size=size, ha=ha, va=va, weight=weight, c=c, rot=rot, z=z_)

    def lead(self, x, z, tx, tz, s, size=6.3, ha="left"):
        X0, Y0 = self.P(x, z)
        X1, Y1 = self.P(tx, tz)
        self.ax.plot([X0, X1], [Y0, Y1], color="#333", lw=0.45, zorder=9)
        self.ax.add_patch(Circle((X0, Y0), 1.0 * self.u, fc="#333", ec="#333", zorder=9))
        gap = 3 * self.u
        self.r.text(X1 + (gap if ha == "left" else -gap), Y1, s, size=size, ha=ha, va="center", z=9)

    def dim_h(self, x0, x1, z, s, size=6.3, below=False):
        t = 2.2 * self.u
        self.line([(x0, z), (x1, z)], c="#333", lw=0.45)
        for x in (x0, x1):
            X, Y = self.P(x, z)
            self.ax.plot([X - t, X + t], [Y - t, Y + t], color="#333", lw=0.8, zorder=4)
            self.ax.plot([X, X], [Y - 1.6 * t, Y + 1.6 * t], color="#333", lw=0.4, zorder=4)
        X, Y = self.P((x0 + x1) / 2, z)
        self.r.text(X, Y + (-1.6 if below else 1.6) * t, s, size=size, va="top" if below else "bottom", z=9)

    def dim_v(self, z0, z1, x, s, size=6.3, left=True):
        t = 2.2 * self.u
        self.line([(x, z0), (x, z1)], c="#333", lw=0.45)
        for z in (z0, z1):
            X, Y = self.P(x, z)
            self.ax.plot([X - t, X + t], [Y - t, Y + t], color="#333", lw=0.8, zorder=4)
            self.ax.plot([X - 1.6 * t, X + 1.6 * t], [Y, Y], color="#333", lw=0.4, zorder=4)
        X, Y = self.P(x, (z0 + z1) / 2)
        self.r.text(X + (-1.6 if left else 1.6) * t, Y, s, size=size, rot=90, ha="center",
                    va="bottom" if left else "top", z=9)

    def elev(self, x, z, s, size=6.0):
        """elevation tag: a small triangle on the line, the value to its right"""
        X, Y = self.P(x, z)
        u = 3.0 * self.u
        self.ax.add_patch(Polygon([(X, Y), (X - u, Y + 1.4 * u), (X + u, Y + 1.4 * u)], closed=True, fc="white",
                                  ec="#222", lw=0.6, zorder=9.5))
        if s:
            self.r.text(X + 1.6 * u, Y + 0.8 * u, s, size=size, ha="left", va="center", z=9.5)

    def title(self, x, z, num, s, scale_txt):
        X, Y = self.P(x, z)
        u = self.u
        self.ax.add_patch(Circle((X + 9 * u, Y), 9 * u, fc="white", ec="#111", lw=0.9, zorder=9))
        self.r.text(X + 9 * u, Y, str(num), size=8.5 if len(str(num)) < 2 else 7.5, weight="bold", z=10)
        self.r.text(X + 22 * u, Y + 3 * u, s, size=9, weight="bold", ha="left", z=10)
        w = len(s) * 9 * 0.63 / 72 * self.sh.scale
        self.ax.plot([X + 22 * u, X + 22 * u + w], [Y - 2 * u, Y - 2 * u], color="#111", lw=0.9, zorder=10)
        self.r.text(X + 22 * u, Y - 8 * u, scale_txt, size=6.8, ha="left", z=10, c="#333")

    # materials
    def soil(self, x0, z0, x1, z1):
        self.rect(x0, z0, x1, z1, fc="none", ec=SOIL, lw=0.0, z=1.5, hatch="////")

    def backfill(self, x0, z0, x1, z1):
        self.rect(x0, z0, x1, z1, fc="#f6f0e6", ec="#b9a487", lw=0.0, z=1.6, hatch="..")

    def concrete(self, x0, z0, x1, z1, z=3):
        self.rect(x0, z0, x1, z1, fc=CONC, ec="#222", lw=0.8, z=z, hatch="..")

    def board(self, x0, z0, x1, z1, fc=WOOD, x_mark=True, z=5):
        self.rect(x0, z0, x1, z1, fc=fc, ec="#5a4630", lw=0.7, z=z)
        if x_mark:
            self.line([(x0, z0), (x1, z1)], c="#7a6448", lw=0.4, z=z + 0.1)
            self.line([(x0, z1), (x1, z0)], c="#7a6448", lw=0.4, z=z + 0.1)


def paper_notes(sh, px, py, head, items, size=6.4, width_note=None, numbered=True, lh=0.135):
    """a block of notes at a paper position on the drawing side of the sheet"""
    r = sh.r
    y = py
    r.text(sh.X(px), sh.Y(y), head, size=8.5, weight="bold", ha="left")
    y -= 0.24
    for i, n in enumerate(items):
        first = True
        for ln in n.split("\n"):
            lab = (f"{i + 1}. " if numbered else "") if first else ""
            r.text(sh.X(px + (0 if first else 0.17)), sh.Y(y), lab + ln, size=size, ha="left")
            first = False
            y -= lh
        y -= 0.045
    return y


# ====================================================================== F-1 dig and pier plan
def ring(r, off, **kw):
    """rectangle `off` inches inside the framing line (negative = outside)"""
    r.rect(off, off, S.L - off, S.D - off, **kw)


def band(r, a, b, fc, ec="none", lw=0.0, hatch=None, z=2.2):
    """the band between offsets a < b (a outside), as four rectangles"""
    for (x0, y0, x1, y1) in [(a, a, S.L - a, b), (a, S.D - b, S.L - a, S.D - a), (a, b, b, S.D - b), (S.L - b, b, S.L - a, S.D - b)]:
        r.ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc=fc, ec=ec, lw=lw, hatch=hatch, zorder=z))


def sheet_f1(out, pdf):
    sh = MS.Sheet("F-1", "Dig and Pier Plan", scale=64.0, center=(372, 160), min_pt=7.0)
    r = sh.r
    leader = MS.leader
    ps = piers()

    # finished pad: level under the house and both porches (its shoulders fall away outside them, F-5)
    ex0, ey0, ex1, ey1 = -60.0, S.FRONT[1] - 60.0, S.PORCH_E[2] + 60.0, S.D + 60.0
    for (x0, y0, x1, y1) in [(0, 0, S.L, S.D), S.FRONT, S.PORCH_E]:
        r.rect(x0, y0, x1, y1, fc="#fbf8f2", ec="none", lw=0, z=1)
    r.text(12, ey1 - 12, "FINISHED PAD = 0, LEVEL UNDER THE HOUSE AND PORCHES (shoulders fall away, F-5).\nEVERY DEPTH ON THIS SHEET IS MEASURED DOWN FROM IT.",
           size=7, ha="left", va="top", c="#6b5a40")

    # trench, footing, combined corner footings, block
    band(r, T_OUT, T_IN, DIG, z=2.0)
    ring(r, T_OUT, ec="#8a6d4b", lw=0.6, ls=(0, (5, 2)), z=2.1)
    ring(r, T_IN, ec="#8a6d4b", lw=0.6, ls=(0, (5, 2)), z=2.1)
    m_ = (TR_W - FTG_W) / 2                   # dug 7 in. round the footing for the forms, as the trench
    for (x0, y0, x1, y1) in CF:
        r.rect(x0 - m_, y0 - m_, x1 + m_, y1 + m_, fc=DIG, ec="#8a6d4b", lw=0.6, ls=(0, (5, 2)), z=2.05)
        r.rect(x0, y0, x1, y1, fc=CONC, ec="#222", lw=0.7, z=2.45)
    band(r, F_OUT, F_IN, CONC, z=2.4)
    ring(r, F_OUT, ec="#555", lw=0.5, z=2.5)
    ring(r, F_IN, ec="#555", lw=0.5, z=2.5)
    band(r, 0, BLK, "#8f8f8f", z=2.8)
    r.rect(STEP[0] - 12, S.D - F_IN, STEP[1] + 12, S.D - F_OUT, fc="#9a9a9a", ec="#222", lw=0.5, ls=(0, (3, 2)), z=2.85)
    r.rect(STEP[0], S.D - F_IN, STEP[1], S.D - F_OUT, fc="#6e6e6e", ec="#222", lw=0.6, z=2.9)
    rod_marks(r, in_dy=-13.0)

    # pier holes
    for p in ps:
        B = p["B"]
        r.ax.add_patch(Circle((p["x"], p["y"]), p["pier_d"] / 2, fc="white", ec="#222", lw=0.7, zorder=4))
        if on_corner(p):
            continue                          # its column stands on the corner footing: no hole of its own
        x0, y0, x1, y1 = pad_rect(p)
        if p.get("combined"):
            r.rect(x0, y0, x1, y1, fc=CONC, ec="#222", lw=0.7, z=3)
        else:
            r.rect(x0, y0, x1, y1, fc=DIG, ec="#8a6d4b", lw=0.7, z=3)
        tg = tag(p)
        dep = inch(pier_depth(p))
        if p["kind"] == "porch" and p["line"] == "EP":
            r.text(p["x"] + B / 2 + 6, p["y"] + 5, tg, size=7.5, ha="left", c="#222")
            r.text(p["x"] + B / 2 + 6, p["y"] - 7, dep, size=7, ha="left", c=RED)
        elif p["kind"] == "porch":
            yy = p["y"] - B / 2 - 9
            xx = p["x"] + (10 if p.get("combined") else 0)
            r.text(xx, yy, tg, size=7.5, c="#222")
            r.text(xx, yy - 11, dep, size=7, c=RED)
        else:
            up = p["line"] == "G3"
            yy = p["y"] + (B / 2 + 8 if up else -B / 2 - 8)
            r.text(p["x"], yy, tg, size=7.5, c="#222")
            r.text(p["x"], yy + (11 if up else -11), dep, size=7, c=RED)
    for (x, y) in S.EP_POSTS + S.FP_POSTS:
        r.rect(x - 2.75, y - 2.75, x + 2.75, y + 2.75, fc="#7a5a3a", ec="#222", lw=0.5, z=5)

    # test holes: one mid-house beside a G2 pier hole, one at the north-east corner where the fill is deepest
    hp = sorted((p for p in ps if p["line"] == "G2"), key=lambda p: abs(p["x"] - 402))[0]
    th = [("TH-1", hp["x"], hp["y"] + hp["B"] / 2 + 36 + 6), ("TH-2", S.L + 92.0, S.D + 40.0)]
    for (nm, x, y) in th:
        r.ax.add_patch(Circle((x, y), 5, fc="#3d2b1a", ec="#111", lw=0.6, zorder=6))
        r.text(x + 9, y, nm, size=8, weight="bold", ha="left")
    leader(r, th[0][1], th[0][2], 440, 222, f"TH-1: TEST HOLE 7 FT DEEP, 3 FT FROM\nTHE {hp['mark']} HOLE (MID-HOUSE). DIG IT FIRST\n(F-5, STEP 2)", size=7)
    leader(r, th[1][1], th[1][2], 790, S.D + 92, "TH-2: TEST HOLE 7 FT DEEP AT THE NORTH-EAST\nCORNER, WHERE THE PAD FILL IS DEEPEST", size=7)

    # batter boards and strings
    def bb_corner(cx, cy, sx, sy):
        bx, by = cx + sx * BB_OFF, cy + sy * BB_OFF
        for (x0, y0, x1, y1) in [(min(bx, bx - sx * 96), by - 1, max(bx, bx - sx * 96), by + 1),
                                 (bx - 1, min(by, by - sy * 96), bx + 1, max(by, by - sy * 96))]:
            r.rect(x0, y0, x1, y1, fc="#7a5a3a", ec="#3b2b1a", lw=0.5, z=6)
        for (x, y) in [(bx, by), (bx - sx * 96, by), (bx, by - sy * 96)]:
            r.rect(x - 2, y - 2, x + 2, y + 2, fc="#3b2b1a", ec="#111", lw=0.4, z=6.5)

    for (cx, cy, sx, sy) in [(0, 0, -1, -1), (S.L, 0, 1, -1), (0, S.D, -1, 1), (S.L, S.D, 1, 1)]:
        bb_corner(cx, cy, sx, sy)
    for y in (S.GIRDER_LINES[1], S.GIRDER_LINES[2]):
        for x in (-BB_OFF, S.L + BB_OFF):
            r.rect(x - 1, y - 30, x + 1, y + 30, fc="#7a5a3a", ec="#3b2b1a", lw=0.5, z=6)
            for yy in (y - 30, y + 30):
                r.rect(x - 2, yy - 2, x + 2, yy + 2, fc="#3b2b1a", ec="#111", lw=0.4, z=6.5)
    for y in (0.0, S.D):
        r.line([(-BB_OFF, y), (S.L + BB_OFF, y)], c=STR, lw=0.7, ls=(0, (6, 2)), z=7)
    for x in (0.0, S.L):
        r.line([(x, -BB_OFF), (x, S.D + BB_OFF)], c=STR, lw=0.7, ls=(0, (6, 2)), z=7)
    for y in (S.GIRDER_LINES[1], S.GIRDER_LINES[2]):
        r.line([(-BB_OFF, y), (S.L + BB_OFF, y)], c=STR, lw=0.6, ls=(0, (2, 2)), z=7)
        r.text(-BB_OFF - 22, y, "G2" if y < 200 else "G3", size=9, weight="bold")
    for g_ in S.EXTRA_GIRDERS:                  # G2A: its own string line, from the G2 / G3 batter boards' measurements
        r.line([(g_["x0"] - 24, g_["y"]), (g_["x1"] + 24, g_["y"])], c=STR, lw=0.6, ls=(0, (2, 2)), z=7)
        r.text(g_["x0"] - 40, g_["y"], g_["name"], size=9, weight="bold")
    r.line([(0, 0), (S.L, S.D)], c=STR, lw=0.5, ls=(0, (10, 3, 2, 3)), z=7)
    diag = math.hypot(S.L, S.D)
    ang = math.degrees(math.atan2(S.D, S.L))
    xd = 64.0
    r.text(xd, xd * S.D / S.L + 9, f"DIAGONAL {fi(diag)}, BOTH WAYS", size=7.5, c=STR, rot=ang)

    # labels
    n_g = sum(1 for p in ps if p["line"] == "G2")
    leader(r, -BB_OFF, -BB_OFF, -60, -175, "BATTER BOARDS (F-4, DETAIL 7): 6 FT OUTSIDE\nEACH CORNER, PLUS ONE AT EACH END OF G2 AND G3", size=7)
    leader(r, 140, 0, 140, -60, "STRING = OUTSIDE FACE OF THE BLOCK\n= OUTSIDE FACE OF THE WALL FRAMING", size=7)
    leader(r, 300, T_OUT, 20, -128, f"TRENCH {TR_W:g} IN. WIDE (tan), BOTTOM {inch(-FTG_BOT)} BELOW THE PAD:\n{inch(-T_OUT)} outside the string, {inch(T_IN)} inside it", size=7)
    leader(r, 330, S.D - F_IN + 4, 330, S.D - 70, f"FOOTING {FTG_W:g} x {FTG_T:g} IN. (gray), {inch(-F_OUT)} OUTSIDE THE STRING;\n8 IN. BLOCK (dark) FLUSH WITH THE STRING", size=7)
    leader(r, (STEP[0] + STEP[1]) / 2, S.D - 2, 560, S.D + 100, f"SEWER STEP: FOOTING DROPS ONE COURSE FOR {fi(STEP[1] - STEP[0])},\nBOTTOM {inch(-STEP_BOT)} DOWN; THE UPPER FOOTING'S ENDS THICKENED\nDOWN TO IT 12 IN. EACH SIDE (dashed), ONE POUR (F-3, DETAIL 6B)", size=7, ha="right")
    ep = [p for p in ps if p.get("combined") and p["kind"] == "house"][0]
    leader(r, END_PIER_IN + 6, S.GIRDER_LINES[2] + 6, 40, 330, f"F1-C: END PIERS OF G2 / G3, {fi(END_PIER_IN)} IN FROM THE END WALL;\n{ep['B']:.0f} x {ep['B']:.0f} PADS POURED WITH THE WALL FOOTING (F-4, DETAIL 8)", size=7)
    cs, cn = CF
    leader(r, cs[0] + 8, cs[3] - 6, 600, 74, f"COMBINED CORNER FOOTINGS {cs[2] - cs[0]:.0f} x {cs[3] - cs[1]:.0f} (SE), {cn[2] - cn[0]:.0f} x {cn[3] - cn[1]:.0f} (NE), {FTG_T:g} IN.\n"
           f"THICK, BOTTOM {inch(-FTG_BOT)}, DUG WITH THE TRENCH AND POURED WITH THE\nWALL FOOTING (F-4, DETAIL 9). THE PORCH BEAM POSTS AND THE\n"
           "PORCH PIERS ON THEM (CF) HAVE NO HOLE OF THEIR OWN", size=7, ha="right")
    for c in CF:                                  # the corner footings' edges from the strings
        yh = c[1] - 21 if c[1] < 0 else c[1] - 14
        MS.chain_h(r, [c[0], S.L, c[2]], yh, [MS.fi8(S.L - c[0]), MS.fi8(c[2] - S.L)], size=7)
        ys_ = [c[1], 0.0, c[3]] if c[1] < 0 else [c[1], S.D, c[3]]
        labs_ = [MS.fi8(ys_[1] - ys_[0]), MS.fi8(ys_[2] - ys_[1])]
        if c[1] < 0:
            MS.chain_v(r, ys_, c[2] + 20, labs_, size=7)
        else:                                     # spans too short for their text: the labels go past the ends
            MS.chain_v(r, ys_, c[2] + 20, [None, None], size=7)
            r.text(c[2] + 15, ys_[0] - 8, labs_[0], size=7, rot=90, ha="center", va="top")
            r.text(c[2] + 15, ys_[2] + 8, labs_[1], size=7, rot=90, ha="center", va="bottom")
    leader(r, 336, S.GIRDER_LINES[1] - 12, 336, 40, "PIER HOLES: FOOTING SIZE, SIDES STRAIGHT, BOTTOM FLAT;\nCOLUMN (circle) CENTRED ON THE STRING GRID", size=7)
    r.text(S.L / 2 + 60, S.GIRDER_LINES[1] + 22, f"{n_g} PIERS ON G2, {n_g} ON G3, {len(S.EXTRA_GIRDERS[0]['xs'])} ON G2A; THE OUTSIDE WALLS STAND ON THE STEM WALL", size=7.5, c="#333")
    fp = [p for p in ps if p["line"] == "FP" and p.get("combined") and not on_corner(p)]
    if fp:
        leader(r, fp[0]["x"] - 4, F_OUT - 2, 335, -95, f"F0-C: FRONT PORCH BACK ROW, PADS POURED OUT TO\nAND FLUSH WITH THE WALL FOOTING, ABOUT {pad_size(fp[0])} IN., {FTG_T:g} IN. THICK", size=7, ha="right")

    # dims
    xs = sorted(p["x"] for p in ps if p["line"] == "G2")
    mid = f"{len(xs) - 3} spaces @ {fi(xs[2] - xs[1])} = {fi(xs[-2] - xs[1])}"
    MS.dim_chain_h(r, [0, xs[0], xs[1], xs[-2], xs[-1], S.L], S.D + 150,
                   [fi(xs[0]), fi(xs[1] - xs[0]), mid, fi(xs[-1] - xs[-2]), fi(S.L - xs[-1])], size=7)
    MS.dim_chain_h(r, [0, S.L, S.PORCH_E[2]], ey0 - 30, [fi(S.L), "12'-0\" porch"], size=8)
    MS.dim_chain_v(r, [0, S.GIRDER_LINES[1], S.GIRDER_LINES[2], S.D], -158, None, size=7)
    MS.dim_chain_v(r, [0, S.D], -186, None, size=8)
    sh.north(x=17.6, y=16.4)
    sh.scalebar("SCALE 3/16\" = 1'-0\"")

    # legend
    lx, ly = 900, 40
    items = [(DIG, "#8a6d4b", "DIG (trench and pier holes)"), (CONC, "#555", "CONCRETE FOOTING"),
             ("#8f8f8f", "#555", "8 IN. CMU STEM WALL"), ("white", "#222", "PIER COLUMN (form tube)")]
    for i, (fc, ec, s_) in enumerate(items):
        yy = ly - i * 22
        r.rect(lx, yy - 6, lx + 22, yy + 6, fc=fc, ec=ec, lw=0.6, z=6)
        r.text(lx + 30, yy, s_, size=7, ha="left")
    yy = ly - 4 * 22
    r.line([(lx, yy), (lx + 22, yy)], c=STR, lw=0.8, ls=(0, (6, 2)), z=6)
    r.text(lx + 30, yy, "STRING LINE", size=7, ha="left")
    r.rect(lx + 6, yy - 28, lx + 16, yy - 18, fc="#7a5a3a", ec="#3b2b1a", lw=0.5, z=6)
    r.text(lx + 30, yy - 22, "BATTER BOARD", size=7, ha="left")
    r.text(lx + 4, yy - 44, inch(-PIER_BOT), size=7, c=RED, ha="left")
    r.text(lx + 30, yy - 44, "HOLE DEPTH BELOW THE PAD", size=7, ha="left")

    # title column
    q = quantities()
    groups = {}
    for p in ps:
        if not on_corner(p):
            groups.setdefault(tag(p), []).append(p)
    sh.head("WHAT GETS DUG (depths below the finished pad)")
    rows = [("Wall trench", f"{q['wall_lf']:.0f} lf", f"{TR_W:g} in. wide", inch(-FTG_BOT), f"{FTG_W:g} x {FTG_T:g} cont.", f"{N_COURSE} crs block")]
    rows.append(("Sewer step", "1", f"{fi(STEP[1] - STEP[0] + 24)} long *", inch(-STEP_BOT), f"{FTG_W:g} x {FTG_T:g}", f"{N_COURSE + 1} crs block"))
    rows.append(("Corner ftg", str(len(CF)), "/".join(f"{c[2] - c[0]:.0f}x{c[3] - c[1]:.0f}" for c in CF), inch(-FTG_BOT),
                 f"{FTG_T:g} thick, w/ wall", f"post + {q['n_corner']} CF"))
    for key in sorted(groups, key=lambda k: (k[:2], len(k))):
        lst = groups[key]
        B, t = lst[0]["B"], lst[0]["t"]
        comb_ = key.endswith("-C")
        col = " / ".join(f"{c}" for c in sorted(set(int(p["pier_d"]) for p in lst))) + " in. tube"
        size_ = pad_size(lst[0]) if (comb_ and lst[0]["kind"] == "porch") else f"{int(B)} x {int(B)}"
        rows.append((key, str(len(lst)), size_, inch(pier_depth(lst[0])),
                     f"{FTG_T:g} thick, w/ wall" if comb_ else f"{int(t)} thick", col))
    rows.append(("Test holes", "2", "4-6 in. auger", "7 ft", "refill, tamp", "-"))
    sh.table(["Hole", "Qty", "Size", "Bottom", "Footing", "Above it"], rows,
             widths=[0.74, 0.42, 0.8, 0.58, 1.02, 0.84], size=7)
    sh.t(f"{q['n_piers']} piers in all: {q['n_house']} house (G2 / G3), {q['n_piers'] - q['n_house']} porch; -C = pad", 7)
    sh.t(f"poured with the wall footing; CF = column on a corner footing", 7)
    sh.t(f"({q['n_corner']}). Trench and corner footings: about {q['trench_cy']:.0f} cu yd of dirt.", 7)
    sh.t(f"* the {fi(STEP[1] - STEP[0])} step and 12 in. each side for the thickened ends.", 7)
    sh.head("LAYOUT NOTES")
    sh.notes([
        "Foundation plan: S-1. This sheet: the layout and the\ndig. F-2, F-3: the wall, forms and block; F-4: piers,\nbatter boards, pads; F-5: site prep, order, quantities.",
        "Measure every depth from a string or a laser set to the\nfinished pad (0), never from the ground as it is today.\nAt the north-east corner the pad is up to 16 in. of fill:\ndig through it into undisturbed soil (S-1).",
        "Strings: the four outside faces of the block (= framing\nline), G2 and G3 centrelines, all off the batter boards.\nSquare the outline: the diagonals match within 1/4 in.\nbefore anything is marked on the ground.",
        f"Mark the trench with paint {inch(-T_OUT)} outside and {inch(T_IN)}\ninside the strings; take the strings down to dig and put\nthem back to set the forms and the pier tubes.",
        "Pier grid: measure along the G2 / G3 strings from the\nwest string (dims above). Porch piers: from the house\nstrings, positions as S-1.",
        "Every hole bottom firm: a 1/2 in. bar pushed by hand\ngoes in less than 2 in. If not, dig on to firm soil and fill\nthe extra depth with concrete, never loose soil.",
        "Pads marked -C are dug with the trench and poured\nwith the wall footing, their bars tied to its bars: the\nG2 / G3 end piers, the front porch back row and the\ntwo combined corner footings (the porch beam posts\nand the CF columns stand on those).",
        f"HD1-HD8 (purple): the hold-down rods cast in the\nfootings along the east wall, {S.HOLDDOWN} at the two\ncorners, {S.HD_SEG} at the shear-wall segment ends\n(F-3 table, F-2 1A). Keep the trench clear there.",
        "Call Texas 811 at least 2 business days before digging.",
    ], size=7)
    sh.save(out, "F-1_Dig_and_Pier_Plan", pdf)


# ====================================================================== details
def detail_wall_section(sh, px, py, k=1.0):
    """1: stem wall section at a long wall, finished"""
    D = Det(sh, px, py, k)
    x_out, x_in = -30.0, 46.0
    D.soil(x_out, FTG_BOT - 10, x_in, FTG_BOT)
    D.soil(x_out, FTG_BOT, T_OUT, -0.6)
    D.soil(T_IN, FTG_BOT, x_in, 0)
    D.backfill(T_OUT, FTG_TOP, 0, -0.2)
    D.backfill(T_OUT, FTG_BOT, F_OUT, FTG_TOP)
    D.backfill(BLK, FTG_TOP, T_IN, 0)
    D.backfill(F_IN, FTG_BOT, T_IN, FTG_TOP)
    D.line([(x_out, -1.5), (0, 0)], c="#3b2b1a", lw=1.0)
    D.line([(BLK, 0), (x_in, 0)], c="#3b2b1a", lw=1.0)
    # footing
    D.concrete(F_OUT, FTG_BOT, F_IN, FTG_TOP)
    for x in (F_OUT + 3.25, F_IN - 3.25):
        D.dot(x, FTG_BOT + 3.25, 0.5)
    # block
    for i in range(N_COURSE):
        z0 = FTG_TOP + i * COURSE
        z1 = z0 + COURSE - 0.375
        if i < N_COURSE - 1:
            D.rect(0, z0, 1.25, z1, fc=CMU, ec="#222", lw=0.6, z=4)
            D.rect(BLK - 1.25, z0, BLK, z1, fc=CMU, ec="#222", lw=0.6, z=4)
            D.rect(1.25, z0, BLK - 1.25, z1, fc="white", ec="#999", lw=0.3, z=3.9)
        else:
            D.rect(0, z0, BLK, z1, fc="#b5b5b5", ec="#222", lw=0.6, z=4, hatch="..")
            D.dot(WC - 1.5, z0 + 2.5, 0.5)
        D.rect(0, z1, BLK, z1 + 0.375, fc="#e8e8e8", ec="#777", lw=0.3, z=4)
    # anchor bolt
    bx = WC + 1.2
    D.line([(bx, BLK_TOP - 7.5), (bx, JOIST_BOT + 1.0)], c="#333", lw=1.3, z=7)
    D.line([(bx, BLK_TOP - 7.5), (bx - 2.0, BLK_TOP - 7.5)], c="#333", lw=1.3, z=7)
    D.rect(bx - 1.5, JOIST_BOT, bx + 1.5, JOIST_BOT + 0.25, fc="#555", ec="#111", lw=0.4, z=7.5)
    D.rect(bx - 0.5, JOIST_BOT + 0.25, bx + 0.5, JOIST_BOT + 0.75, fc="#333", ec="#111", lw=0.4, z=7.5)
    # sill, gasket, rim, joist beyond, subfloor
    D.rect(0, BLK_TOP, 7.25, JOIST_BOT, fc=PT, ec="#4a6b3a", lw=0.7, z=5)
    D.line([(0, BLK_TOP + 0.1), (7.25, BLK_TOP + 0.1)], c="#1c3f8a", lw=1.2, z=5.5)
    zj1 = JOIST_BOT + 7.25
    D.board(0, JOIST_BOT, 1.5, zj1, fc=WOOD, x_mark=False)
    D.rect(1.5, JOIST_BOT, x_in, zj1, fc="none", ec="#7a6448", lw=0.5, ls=(0, (4, 2)), z=4.5)
    D.rect(0, zj1, x_in, zj1 + 0.75, fc=WOOD, ec="#5a4630", lw=0.6, z=5)
    zp = zj1 + 0.75
    D.board(0, zp, 5.5, zp + 1.5)
    D.rect(0, zp + 1.5, 5.5, zp + 14, fc=WOOD, ec="#5a4630", lw=0.6, z=5)
    D.rect(5.5, zp + 1.5, 6.0, zp + 14, fc="#f4f4f4", ec="#777", lw=0.4, z=5)
    D.rect(-0.44, BLK_TOP, 0, zp + 14, fc="#e7c98f", ec="#8a6d3b", lw=0.5, z=5)
    D.rect(-1.4, BLK_TOP + 0.75, -0.44, zp + 14, fc="#c0392b", ec="#7a1f16", lw=0.5, z=5.2)
    D.line([(-0.44, BLK_TOP + 1.0), (-2.2, BLK_TOP - 0.4), (-2.2, BLK_TOP - 1.2)], c="#333", lw=0.9, z=6)
    D.line([(x_in, 0.15), (BLK + 0.15, 0.15), (BLK + 0.15, 6)], c="#1c3f8a", lw=1.0, z=6)
    # labels, outside (left)
    lx = x_out - 3
    D.lead(-1.4, zp + 8, lx, zp + 9, "R-PANEL SIDING over house wrap and\n7/16 OSB; the OSB runs down over the\nrim to the sill bottom (uplift nailing, S-7)", ha="right")
    D.lead(-2.0, BLK_TOP - 0.8, lx, BLK_TOP - 1, "26 GA DRIP FLASHING over the top\nof the block, under the siding", ha="right")
    D.lead(0, 9, lx, 9, "BLOCK FACE ABOVE GRADE: parge coat\nif you like; no damp-proofing (the\ncrawl is not below the ground, R406.1)", ha="right")
    D.lead(-14, -0.8, lx, -5, "FINISHED GRADE falls 6 in. in the first\n10 ft (R401.3); beside the porches level\n2 ft, then 5 in. in 3 ft, a swale (F-5)", ha="right")
    D.lead(-6, -12, lx, -15, "BACKFILL (dots): site soil in 6 in.\nlifts, tamped, after the block is up", ha="right")
    D.lead(F_OUT + 3.25, FTG_BOT + 3.25, lx, FTG_BOT + 1, "(2) #4 CONTINUOUS, 3 in. cover,\non dobie chairs; lap 24 in.", ha="right")
    D.lead(x_out + 4, FTG_BOT - 5, lx, FTG_BOT - 8, "UNDISTURBED SOIL (hatched)", ha="right")
    # labels, inside (right)
    rx = x_in + 3
    D.lead(3, zp + 0.8, rx, zp + 11, "2x6 BOTTOM PLATE, studs @ 24 (unchanged)")
    D.lead(0.75, JOIST_BOT + 4, rx, zp + 3, "2x8 RIM; 2x8 JOISTS @ 16 bear on the sill\n(dashed: the joist beyond); H2.5AZ joist to sill")
    D.lead(5.5, JOIST_BOT - 0.7, rx, JOIST_BOT - 3, "2x8 PT SILL, flat, on a foam sill gasket,\nflush with the outside of the block")
    D.lead(bx, BLK_TOP - 4, rx, BLK_TOP - 9.5, f"{BOLT} x 10 J-BOLT @ {BOLT_OC / 12:.0f} FT, 7 in. into the grout;\n3 x 4-1/2 x 0.229 SLOTTED plate washer, its edge within\n1/2 in. of the sheathed face (SDPWS 4.4)")
    D.lead(WC - 1.5, BLK_TOP - 5.2, rx, 5.0, "BOND BEAM: 8 in. bond-beam block,\n(1) #4 continuous, grouted solid")
    D.lead(BLK - 0.6, FTG_TOP + 9, rx, -14.0, "8 IN. CMU, 4 courses below the bond\nbeam; running bond, type S mortar")
    D.lead(BLK + 0.15, 3.5, rx, -4.5, "6-MIL GROUND COVER turned 6 in. up\nthe wall (R408.3)")
    D.lead(F_IN - 2, FTG_BOT + 7, rx, FTG_BOT + 3, f"FOOTING {FTG_W:g} x {FTG_T:g} IN., 3,000 psi,\ncentred under the block")
    # elevations (inside the crawl, left of the labels)
    for z, s in [(zp, "FLOOR +31-1/4\""), (BLK_TOP, f"+{inch(BLK_TOP)} TOP OF BLOCK"),
                 (FTG_TOP, f"{ftin(FTG_TOP)} TOP OF FOOTING"), (FTG_BOT, f"{ftin(FTG_BOT)} BOTTOM")]:
        D.elev(19 if z > 0 else 21, z, s)
    D.elev(30, 0, "PAD 0")
    # dims
    D.dim_h(F_OUT, F_IN, FTG_BOT - 13, f"{FTG_W:g}\" FOOTING", below=True)
    D.dim_h(F_OUT, 0, FTG_TOP + 3, inch(-F_OUT), size=5.8)
    D.dim_v(FTG_TOP, BLK_TOP, -6.0, f"{N_COURSE} COURSES = {N_COURSE * COURSE:g}\"", size=6.0)
    D.dim_v(FTG_BOT, FTG_TOP, F_OUT - 2.2, f"{FTG_T:g}\"", size=6.0)
    D.title(x_out - 4, FTG_BOT - 25, 1, "STEM WALL SECTION, LONG WALL (FINISHED)", "SCALE 1\" = 1'-0\"")


def detail_forms_section(sh, px, py, k=1.5):
    """2: footing forms in the trench, ready to pour"""
    D = Det(sh, px, py, k)
    zb = FTG_BOT
    ht = TR_W / 2
    hw = FTG_W / 2                  # inside face of the form board
    hs = hw + 1.5 + 3.5             # outside of the stake
    D.soil(-ht - 10, zb - 8, ht + 10, zb)
    D.soil(-ht - 10, zb, -ht, 0)
    D.soil(ht, zb, ht + 10, 0)
    D.line([(-ht - 10, 0), (-ht, 0), (-ht, zb), (ht, zb), (ht, 0), (ht + 10, 0)], c="#3b2b1a", lw=0.9)
    D.rect(-hw, zb, hw, FTG_TOP, fc="#e6e6e6", ec="none", lw=0, z=2.5, hatch="..")
    b_bot = zb + 0.75
    for s_ in (-1, 1):
        x0, x1 = (hw, hw + 1.5) if s_ > 0 else (-hw - 1.5, -hw)
        D.board(x0, b_bot, x1, FTG_TOP, fc=WOOD, x_mark=False)
        sx0, sx1 = (hw + 1.5, hs) if s_ > 0 else (-hs, -hw - 1.5)
        D.rect(sx0, zb - 10, sx1, FTG_TOP, fc="#d9c3a0", ec="#5a4630", lw=0.6, z=5.5)
        D.poly([(sx0, zb - 10), (sx1, zb - 10), ((sx0 + sx1) / 2, zb - 13)], fc="#d9c3a0", ec="#5a4630", lw=0.6, z=5.5)
        for zz in (FTG_TOP - 2.5, b_bot + 3):
            D.line([(sx1 if s_ > 0 else sx0, zz), (hw if s_ > 0 else -hw, zz)], c="#222", lw=0.9, z=6)
        kx0, kx1 = (hs, ht) if s_ > 0 else (-ht, -hs)
        D.board(kx0, zb + 4.5, kx1, zb + 8.0, fc="#d9c3a0")
        D.poly([(x0 if s_ > 0 else x1, zb), (x1 + 2 if s_ > 0 else x0 - 2, zb), (x1 if s_ > 0 else x0, b_bot + 0.6)],
               fc="#cdb48e", ec="none", z=5.2)
    D.rect(-hs, FTG_TOP, hs, FTG_TOP + 0.75, fc="#d9c3a0", ec="#5a4630", lw=0.6, z=6)
    for x in (-hw + 3.0, hw - 3.0):
        D.rect(x - 1.5, zb, x + 1.5, zb + 3.0, fc="#bbb", ec="#555", lw=0.4, z=4)
        D.dot(x, zb + 3.25, 0.6)
    # dowel hung from a template
    D.line([(0.5, zb + 3.5), (0.5, FTG_TOP + 15)], c=RED, lw=1.4, z=6.5)
    D.line([(0.5, zb + 3.5), (6.5, zb + 3.5)], c=RED, lw=1.4, z=6.5)
    D.rect(-hs, FTG_TOP + 6, hs, FTG_TOP + 7.5, fc="#d9c3a0", ec="#5a4630", lw=0.6, z=6.2)
    D.rect(-hs, FTG_TOP + 0.75, -hs + 1.5, FTG_TOP + 6, fc="#d9c3a0", ec="#5a4630", lw=0.5, z=6.2)
    D.rect(hs - 1.5, FTG_TOP + 0.75, hs, FTG_TOP + 6, fc="#d9c3a0", ec="#5a4630", lw=0.5, z=6.2)
    rx, lx = ht + 13, -ht - 13
    D.lead(hw + 1.5, FTG_TOP - 1.0, rx, -9, "2 DUPLEX 16d through each stake into\nthe board (they pull out to strip)")
    D.lead(hw + 0.8, FTG_TOP - 6, rx, -17, f"2x12 FORM BOARD on edge, inside faces\n{FTG_W:g} in. apart; tops level, {inch(-FTG_TOP)} below\nthe pad: strike the concrete off flush")
    D.lead(hs + 1.5, zb + 6.2, rx, -26, "2x4 KICK BLOCK wedged between the\nstake and the trench wall")
    D.lead((hw + 1.5 + hs) / 2, zb - 6, rx, -36, "2x4 STAKE x 24 in., pointed, driven 10 in.\ninto the trench bottom: every 3 ft, and\n6 in. each side of a splice or corner;\ntop cut flush with the board")
    D.lead(0.5, FTG_TOP + 11, lx, -4, "#4 DOWEL (corners, door jambs, 8 ft\no.c.) wired to a 2x4 template across\nthe forms, at a block-cell centre", ha="right")
    D.lead(-4, FTG_TOP + 0.4, lx, -15, f"1x4 SPREADER nailed across the tops\nevery 4 ft holds the {FTG_W:g} in.; lift it\nout as you strike off", ha="right")
    D.lead(-hw + 3.0, zb + 3.25, lx, -25, "(2) #4 on 3 in. dobie chairs\nor whole bricks, tied", ha="right")
    D.lead(-hw - 1.0, zb + 0.3, lx, -34, "3/4 in. gap under the board:\nbank soil against it", ha="right")
    D.dim_h(-hw, hw, zb - 16, f"{FTG_W:g}\"", below=True)
    D.dim_h(-ht, ht, zb - 21, f"{TR_W:g}\" TRENCH", below=True)
    D.dim_v(zb, FTG_TOP, ht + 4, f"{FTG_T:g}\"", left=False)
    D.elev(-ht - 6, 0, "PAD 0")
    D.elev(2.2, FTG_TOP, ftin(FTG_TOP))
    D.title(-ht - 10, zb - 31, 2, "FOOTING FORMS, READY TO POUR", "SCALE 1\" = 1'-0\"")


def detail_trench_pour(sh, px, py, k=0.75):
    """2A: no-lumber option, poured against a neat trench the footing's width"""
    D = Det(sh, px, py, k)
    zb = FTG_BOT
    hw = FTG_W / 2
    D.soil(-hw - 14, zb - 6, hw + 14, zb)
    D.soil(-hw - 14, zb, -hw, 0)
    D.soil(hw, zb, hw + 14, 0)
    D.line([(-hw - 14, 0), (-hw, 0), (-hw, zb), (hw, zb), (hw, 0), (hw + 14, 0)], c="#3b2b1a", lw=0.9)
    D.rect(-hw, zb, hw, FTG_TOP, fc="#e6e6e6", ec="#222", lw=0.6, z=3, hatch="..")
    D.line([(0, zb - 3), (0, FTG_TOP)], c=RED, lw=1.3, z=6)
    for x in (-hw + 3, hw - 3):
        D.dot(x, zb + 3.25, 0.6)
    D.lead(0, FTG_TOP - 1, hw + 18, -14, "#4 GRADE PIN every 4 ft, top shot\nto the footing top; pour and\nstrike off to the pins")
    D.lead(hw, -6, hw + 18, -2, f"Dig exactly {FTG_W:g} in. wide, all the way\nup; pour against the earth")
    D.title(-hw - 14, zb - 17, "2A", "OPTION: TRENCH POUR, NO BOARDS", "SCALE 3/4\" = 1'-0\"")
    D.text(-hw - 14, zb - 30, f"Only where the trench walls stand clean and straight (no sand\nrunning in). Saves the form lumber and the wider dig, but the\nfirst two courses are laid down in a {FTG_W:g} in. slot, and any\nbulge in the trench becomes a bulge in the footing.",
           size=6.2, ha="left", va="top")


def detail_forms_plan(sh, px, py, k=0.5):
    """3: the forms from above, at a corner and a splice"""
    D = Det(sh, px, py, k)
    run = 216.0
    W = FTG_W
    tw = (TR_W - W) / 2
    for pts in ([(-tw, 90), (-tw, -tw), (run, -tw)], [(W + tw, 90), (W + tw, W + tw), (run, W + tw)]):
        D.line(pts, c="#8a6d4b", lw=0.6, ls=(0, (5, 2)))
    D.poly([(0, 0), (run, 0), (run, W), (W, W), (W, 90), (0, 90)], fc="#ededed", ec="none", z=2)
    D.board(-1.5, -1.5, run, 0, x_mark=False)
    D.board(-1.5, 0, 0, 90, x_mark=False)
    D.board(W, W, run, W + 1.5, x_mark=False)
    D.board(W, W + 1.5, W + 1.5, 90, x_mark=False)
    for yy, yc in ((-1.5, -3.0), (W + 1.5, W + 3.0)):
        D.line([(192, yy), (192, yy + 1.5 if yy < 0 else yy - 1.5)], c="#111", lw=1.2, z=7)
        D.board(180, min(yy, yc), 204, max(yy, yc), fc="#d9c3a0", x_mark=False, z=6)
    for x in [6, 42, 78, 114, 150, 186, 198, 210]:
        D.rect(x - 1.75, -4.5 if 180 < x < 204 else -3.0, x + 1.75, -1.5 if not 180 < x < 204 else -3.0,
               fc="#7a5a3a", ec="#3b2b1a", lw=0.4, z=6.5)
        if x > W + 4:
            D.rect(x - 1.75, W + 1.5 if not 180 < x < 204 else W + 3.0, x + 1.75, W + 3.0 if not 180 < x < 204 else W + 4.5,
                   fc="#7a5a3a", ec="#3b2b1a", lw=0.4, z=6.5)
    for y in [6, 42, 78]:
        D.rect(-3.0, y - 1.75, -1.5, y + 1.75, fc="#7a5a3a", ec="#3b2b1a", lw=0.4, z=6.5)
        if y > W + 4:
            D.rect(W + 1.5, y - 1.75, W + 3.0, y + 1.75, fc="#7a5a3a", ec="#3b2b1a", lw=0.4, z=6.5)
    D.rect(-3.0, -3.0, -1.5, -1.5, fc="#7a5a3a", ec="#3b2b1a", lw=0.4, z=6.5)
    for x in (60, 108, 156):
        D.rect(x - 1.75, -3.0, x + 1.75, W + 3.0, fc="#d9c3a0", ec="#5a4630", lw=0.5, z=6.8)
    D.rect(-3.0, 60 - 1.75, W + 3.0, 60 + 1.75, fc="#d9c3a0", ec="#5a4630", lw=0.5, z=6.8)
    for a_ in (3.0, W - 3.0):
        D.line([(a_ + 20, a_), (run, a_)], c=RED, lw=0.9, z=6, ls=(0, (6, 2)))
        D.line([(a_, a_ + 20), (a_, 90)], c=RED, lw=0.9, z=6, ls=(0, (6, 2)))
        D.line([(a_, a_ + 27), (a_, a_), (a_ + 27, a_)], c=RED, lw=1.7, z=6.1)
    D.text(run + 4, W / 2, f"FOOTING\n{W:g} in.", size=6.0, ha="left")
    D.lead(42, -3, 42, -22, "2x4 STAKES @ 3 FT, outside every board", size=6.2)
    D.lead(192, -3.5, 165, -32, "SPLICE: butt the boards over a 2x4 x 24 in. CLEAT\non the outside, 3 duplex nails each side; a stake\n6 in. each side of the joint", size=6.2, ha="right")
    D.lead(108, W + 3, 108, 44, "1x4 SPREADERS @ 4 FT across the tops", size=6.2)
    D.lead(-1.5, 80, -14, 98, "CORNER: the outside board runs past; nail\nthrough it into the end of the other (3\nduplex); a stake at the corner both ways", size=6.2, ha="right")
    D.lead(W - 3, 34, 44, 66, "CORNER BARS (heavy red): #4 bent 24 x 24 in.,\nlapped 24 in. to both straight bars (dashed)", size=6.2)
    D.text(60, W / 2 - 1.5, "FOOTING CONCRETE", size=5.8, c="#555")
    D.title(-10, -58, 3, "FOOTING FORMS, PLAN AT A CORNER", "SCALE 1/2\" = 1'-0\"")


def detail_wall_elev(sh, px, py, k=0.5):
    """6: inside elevation of the wall from the south-west corner, with the reinforcing"""
    D = Det(sh, px, py, k)
    run = 168.0
    D.soil(-6, FTG_BOT - 6, run, FTG_BOT)
    D.concrete(-6, FTG_BOT, run, FTG_TOP)
    D.line([(-6, FTG_BOT + 3.25), (run, FTG_BOT + 3.25)], c=RED, lw=0.9, z=6, ls=(0, (6, 2)))
    for i in range(N_COURSE):
        z0 = FTG_TOP + i * COURSE
        x = -(0 if i % 2 == 0 else 8)
        while x < run:
            a, b = max(x, 0), min(x + 16, run)
            top = i == N_COURSE - 1
            D.rect(a, z0, b, z0 + COURSE, fc="#b5b5b5" if top else CMU, ec="#555", lw=0.45, z=3, hatch=".." if top else None)
            x += 16
    D.line([(0, BLK_TOP - 5.5), (run, BLK_TOP - 5.5)], c=RED, lw=1.1, z=6)
    vz0 = FTG_TOP + 3 * COURSE
    D.rect(28, vz0, 44, vz0 + COURSE, fc="white", ec="#111", lw=0.8, z=5)
    for xx in range(30, 44, 3):
        D.line([(xx, vz0 + 1), (xx, vz0 + COURSE - 1)], c="#777", lw=0.4, z=5.2)
    for x in (4.0, 100.0):
        D.rect(x - 2.8, FTG_TOP, x + 2.8, BLK_TOP, fc="#9e9e9e", ec="none", z=3.5, hatch="..")
        D.line([(x, FTG_BOT + 3.5), (x, FTG_TOP + 24)], c=RED, lw=1.3, z=6.2)
        D.line([(x, FTG_BOT + 3.5), (x + 6, FTG_BOT + 3.5)], c=RED, lw=1.3, z=6.2)
        D.line([(x + 0.8, FTG_TOP + 2), (x + 0.8, BLK_TOP - 4)], c=RED, lw=1.3, z=6.2)
    for x in (10.0, 58.0, 106.0, 154.0):
        D.line([(x, BLK_TOP - 7), (x, BLK_TOP + 2.5)], c="#222", lw=1.4, z=7)
    D.rect(0, BLK_TOP, run, BLK_TOP + 1.5, fc=PT, ec="#4a6b3a", lw=0.6, z=6)
    D.line([(0, 0), (run, 0)], c="#3b2b1a", lw=0.8, ls=(0, (6, 3)), z=7)
    D.text(run - 2, 2.2, "PAD 0", size=6.0, ha="right")
    D.lead(36, vz0 + 4, 30, BLK_TOP + 13, f"16 x 8 VENT in course {course_of(MD.VENT_Z[0])} (bottom +{inch(MD.VENT_Z[0])}), {len(MD.SKIRT_VENTS)} in all, as S-1", size=6.2)
    D.lead(4, FTG_TOP + 30, -4, BLK_TOP + 31, "DOWEL CELL (gray) at each corner, both jambs of each crawl door, 8 ft o.c.:\n#4 dowel hooked in the footing, 24 in. up, lapped with a #4 up into the\nbond beam; grout the cell full", size=6.2)
    D.lead(106, BLK_TOP + 2, 118, BLK_TOP + 13, f"J-BOLTS @ {BOLT_OC / 12:.0f} FT, 10 in. from each end\nand from each sill splice", size=6.2)
    D.lead(150, BLK_TOP - 5.5, run + 5, BLK_TOP - 3, "BOND BEAM #4, continuous,\nlap 24 in., bent round corners", size=6.2)
    D.lead(150, FTG_TOP + 4, run + 5, FTG_TOP + 6, "8 IN. CMU, RUNNING BOND", size=6.2)
    D.lead(150, FTG_BOT + 3.25, run + 5, FTG_BOT + 2, "(2) #4 FOOTING BARS", size=6.2)
    D.dim_h(4, 100, FTG_BOT - 9, "8'-0\" max. between dowels", below=True, size=6.0)
    D.title(-6, FTG_BOT - 25, 6, "WALL ELEVATION FROM INSIDE, SW CORNER", "SCALE 1/2\" = 1'-0\"")


def detail_door(sh, px, py, k=0.5):
    """6A: crawl door, west wall"""
    D = Det(sh, px, py, k)
    run = 64.0
    D.concrete(0, FTG_BOT, run, FTG_TOP)
    for i in range(N_COURSE):
        z0 = FTG_TOP + i * COURSE
        top = i == N_COURSE - 1
        D.rect(0, z0, run, z0 + COURSE, fc="#b5b5b5" if top else CMU, ec="#555", lw=0.45, z=3, hatch=".." if top else None)
    dz0 = FTG_TOP + 3 * COURSE
    D.rect(20, dz0, 44, BLK_TOP, fc="white", ec="#111", lw=0.9, z=5)
    for x in (16, 48):
        D.rect(x - 4, FTG_TOP, x + 4, BLK_TOP, fc="#9e9e9e", ec="none", z=3.5, hatch="..")
        D.line([(x, FTG_BOT + 3.5), (x, BLK_TOP - 3)], c=RED, lw=1.3, z=6)
    D.line([(0, BLK_TOP - 5.5), (14, BLK_TOP - 5.5), (14, BLK_TOP - 14)], c=RED, lw=1.1, z=6)
    D.line([(run, BLK_TOP - 5.5), (50, BLK_TOP - 5.5), (50, BLK_TOP - 14)], c=RED, lw=1.1, z=6)
    D.rect(0, BLK_TOP, run, BLK_TOP + 1.5, fc=PT, ec="#4a6b3a", lw=0.6, z=6)
    D.line([(0, 0), (run, 0)], c="#3b2b1a", lw=0.8, ls=(0, (6, 3)), z=7)
    D.text(32, dz0 + 8, "24 x 16\nDOOR", size=6.0)
    D.lead(50, BLK_TOP - 10, run + 5, BLK_TOP - 4, "bond beam stops at the jambs; its\nbar hooks down into the grouted\njamb cell. The sill and the end joist\nspan the 24 in. (gable wall); a J-bolt\nin each jamb cell, none over the door", size=6.0)
    D.lead(48, FTG_TOP + 8, run + 5, FTG_TOP + 4, f"JAMB CELLS grouted, #4 dowel\neach side (door sill +{inch(MD.CRAWL_SILL)})", size=6.0)
    D.lead(42, dz0 + 3, run + 5, FTG_TOP + 15, "DOOR FRAME FACE-MOUNTED on the\nblock, 16 in. clear (R408.4)", size=6.0)
    D.title(-4, FTG_BOT - 18, "6A", f"CRAWL DOOR, WEST WALL ({len(MD.CRAWL_DOORS)})", "SCALE 1/2\" = 1'-0\"")


def detail_sewer_step(sh, px, py, k=0.5):
    """6B: footing stepped down at the building sewer"""
    D = Det(sh, px, py, k)
    D.soil(-4, STEP_BOT - 5, 84, FTG_BOT)
    # the upper footing's ends are thickened down to the lower footing's bottom for 12 in. each side, all one pour (R403.1.5)
    D.poly([(0, FTG_BOT), (12, FTG_BOT), (12, STEP_BOT), (68, STEP_BOT), (68, FTG_BOT), (80, FTG_BOT), (80, FTG_TOP), (56, FTG_TOP),
            (56, STEP_TOP), (24, STEP_TOP), (24, FTG_TOP), (0, FTG_TOP)], fc=CONC, ec="#222", lw=0.8, z=3, hatch="..")
    for x in (12, 68):
        D.line([(x, FTG_BOT), (x, STEP_BOT)], c="#222", lw=0.8, z=3.1)
    D.rect(24, STEP_TOP, 56, FTG_TOP, fc=CMU, ec="#555", lw=0.45, z=3)
    for i in range(3):
        z0 = FTG_TOP + i * COURSE
        D.rect(0, z0, 80, z0 + COURSE, fc=CMU, ec="#555", lw=0.45, z=3)
    D.line([(0, FTG_BOT + 3.25), (16, FTG_BOT + 3.25), (24, STEP_BOT + 3.25), (56, STEP_BOT + 3.25), (64, FTG_BOT + 3.25),
            (80, FTG_BOT + 3.25)], c=RED, lw=1.0, z=6)
    D.dim_h(12, 24, STEP_BOT - 3, "12\"", below=True, size=6.0)
    D.dim_h(56, 68, STEP_BOT - 3, "12\"", below=True, size=6.0)
    sl = [t for t in sleeves() if t[0].startswith("Building drain")][0]
    D.circ(40, sl[3], sl[4], fc="white", ec="#111", lw=0.9, z_=6)
    D.line([(0, 0), (80, 0)], c="#3b2b1a", lw=0.8, ls=(0, (6, 3)), z=7)
    D.lead(40, sl[3] + sl[4], 88, 0, f"{sl[1].upper()} SLEEVE for the building drain, centre\n{inch(-sl[3])} below the pad (x {fi(sl[2])}): cut the\nblocks round it and grout solid", size=6.0)
    D.lead(50, STEP_BOT + 4, 88, STEP_BOT + 9, f"FOOTING STEPPED DOWN ONE COURSE\nfor {fi(STEP[1] - STEP[0])}, bottom {inch(-STEP_BOT)}; bars bent\ndown through the step", size=6.0)
    D.lead(64, STEP_BOT + 2, 88, STEP_BOT - 4, "UPPER FOOTING ENDS THICKENED 8 in. down\nto the lower footing, 12 in. each side;\nall poured together (IRC R403.1.5)", size=6.0)
    D.title(-4, STEP_BOT - 17, "6B", "DRAIN STEP, NORTH WALL", "SCALE 1/2\" = 1'-0\"")


def detail_pier_section(sh, px, py, k=1.0):
    """4: an inside pier (F1) as poured, tube braced"""
    D = Det(sh, px, py, k)
    zb, zt = -30.0, -20.0
    D.soil(-44, zb - 8, 44, zb)
    D.soil(-44, zb, -18, 0)
    D.soil(18, zb, 44, 0)
    D.soil(-18, zb, -12, zt)
    D.soil(12, zb, 18, zt)
    D.line([(-44, 0), (-18, 0), (-18, zt), (-12, zt), (-12, zb), (12, zb), (12, zt), (18, zt), (18, 0), (44, 0)],
           c="#3b2b1a", lw=0.9)
    D.concrete(-12, zb, 12, zt)
    for x in (-6, 6):
        D.dot(x, zb + 3.25, 0.6)
    D.line([(-9, zb + 3.8), (9, zb + 3.8)], c=RED, lw=1.0, z=6)
    D.rect(-6, zt - 0.5, 6, S.Z_PIER, fc="#e6e6e6", ec="#222", lw=0.6, z=3.5, hatch="..")
    D.rect(-6.3, zt - 0.5, -6, S.Z_PIER, fc="#b08a5a", ec="#5a4630", lw=0.4, z=3.6)
    D.rect(6, zt - 0.5, 6.3, S.Z_PIER, fc="#b08a5a", ec="#5a4630", lw=0.4, z=3.6)
    for x in (-3.5, 3.5):
        D.line([(x, zb + 4.3), (x, S.Z_PIER - 3)], c=RED, lw=1.2, z=6)
        D.line([(x, zb + 4.3), (x + (6 if x > 0 else -6), zb + 4.3)], c=RED, lw=1.2, z=6)
    for zz in range(int(zt) + 6, int(S.Z_PIER) - 2, 12):
        D.line([(-4, zz), (4, zz)], c=RED, lw=0.7, z=6)
    D.poly([(-2.5, S.Z_PIER), (2.5, S.Z_PIER), (2.5, S.Z_PIER + 6), (2.3, S.Z_PIER + 6), (2.3, S.Z_PIER + 0.19),
            (-2.3, S.Z_PIER + 0.19), (-2.3, S.Z_PIER + 6), (-2.5, S.Z_PIER + 6)], fc="#666", ec="#111", lw=0.5, z=7)
    for x in (-1.5, 1.5):
        D.line([(x, S.Z_PIER), (x, S.Z_PIER - 6)], c="#666", lw=1.2, z=7)
    D.rect(-2.25, S.Z_PIER + 0.19, 2.25, S.Z_PIER + S.GIR_D, fc="none", ec="#4a6b3a", lw=0.7, ls=(0, (4, 2)), z=6)
    zy = 4.0
    for s in (-1, 1):
        a, b = (6.3, 36.0) if s > 0 else (-36.0, -6.3)
        D.board(a, zy, b, zy + 3.5, fc="#d9c3a0", x_mark=False, z=7)
        D.rect(s * 36 - 1.75, -14, s * 36 + 1.75, zy + 5, fc="#7a5a3a", ec="#3b2b1a", lw=0.5, z=7.2)
        D.poly([(s * 36 - 1.75, -14), (s * 36 + 1.75, -14), (s * 36, -17)], fc="#7a5a3a", ec="#3b2b1a", lw=0.5, z=7.2)
    rx = 48
    D.lead(2.5, S.Z_PIER + 4, rx, S.Z_PIER + 15, "3/16 IN. HDG STEEL SADDLE set on the pier\ntop (S-1, detail 2); girder G2 / G3 dashed")
    D.lead(0, S.Z_PIER, rx, S.Z_PIER + 4, "TOP OF PIER +12 in. (porch +7-1/2), level\nwith the line: string or laser")
    D.lead(30, zy + 2, rx, zy - 6, "BRACE: 2x4 YOKE both sides of the tube at\ngrade, screwed to it, ends on 2x4 stakes;\nplumb both ways before filling (detail 5)")
    D.lead(6.2, -12, rx, -17, "12 IN. FORM TUBE, set on the hardened footing\nfor pour 2 (F-5); peel above grade")
    D.lead(3.5, zb + 9, rx, -27, "(4) #4 VERTICALS hooked on the mat, 3 in.\nbelow the top; #3 TIES @ 12 in.")
    D.lead(9, zb + 3.8, rx, zb - 4, "FOOTING 24 x 24 x 10 (F1): (2) #4 each\nway on brick chairs, 3 in. cover")
    D.lead(-15, -10, -48, -6, "DIG: footing size\nat the bottom, wider\nabove so you can work", ha="right")
    D.lead(-30, zb - 4, -48, zb - 4, "UNDISTURBED SOIL", ha="right")
    D.elev(-40, 0, "PAD 0")
    D.elev(20, zt, "-20\"")
    D.elev(20, zb, "-30\"")
    D.dim_h(-12, 12, zb - 12, "24\"", below=True)
    D.title(-46, zb - 24, 4, "INSIDE PIER (F1), AS POURED", "SCALE 1\" = 1'-0\"")


def detail_tube_plan(sh, px, py, k=0.75):
    """5: tube bracing from above"""
    D = Det(sh, px, py, k)
    D.rect(-18, -18, 18, 18, fc=DIG, ec="#8a6d4b", lw=0.6, ls=(0, (4, 2)), z=2)
    D.rect(-12, -12, 12, 12, fc="#ededed", ec="#555", lw=0.5, z=2.2)
    D.line([(-46, 0), (46, 0)], c=STR, lw=0.8, ls=(0, (6, 2)), z=8)
    D.line([(0, -46), (0, 46)], c=STR, lw=0.8, ls=(0, (6, 2)), z=8)
    D.circ(0, 0, 6.3, fc="#d6b48a", ec="#5a4630", lw=0.7, z_=5)
    D.circ(0, 0, 6.0, fc="#e6e6e6", ec="#5a4630", lw=0.5, z_=5.1)
    for s in (-1, 1):
        y0, y1 = (6.3, 9.8) if s > 0 else (-9.8, -6.3)
        D.board(-40, y0, 40, y1, fc="#d9c3a0", x_mark=False, z=6)
        for x in (-38, 38):
            D.rect(x - 1.75, s * 11.5 - 0.75, x + 1.75, s * 11.5 + 0.75, fc="#7a5a3a", ec="#3b2b1a", lw=0.4, z=6.5)
    D.lead(30, 9.8, 30, 30, "2x4 YOKE both sides, screwed\nto the tube, ends on stakes", size=6.2)
    D.lead(-44, 0, -44, 26, "STRINGS: girder line and\npier grid cross at the centre", size=6.2, ha="right")
    D.lead(14, -14, 30, -30, "DIG (dashed), footing (gray)", size=6.2)
    D.title(-46, -56, 5, "TUBE BRACING, PLAN", "SCALE 1/2\" = 1'-0\"")


def detail_batter(sh, px, py, k=0.25):
    """7: batter boards at a corner"""
    D = Det(sh, px, py, k)
    D.poly([(T_OUT, T_OUT), (150, T_OUT), (150, T_IN), (T_IN, T_IN), (T_IN, 150), (T_OUT, 150)], fc=DIG,
           ec="#8a6d4b", lw=0.5, z=2)
    D.poly([(0, 0), (150, 0), (150, BLK), (BLK, BLK), (BLK, 150), (0, 150)], fc="#8f8f8f", ec="#222", lw=0.5, z=3)
    o = -BB_OFF
    for (x0, y0, x1, y1) in [(o - 1, o - 1, o + 96, o + 1), (o - 1, o - 1, o + 1, o + 96)]:
        D.rect(x0, y0, x1, y1, fc="#7a5a3a", ec="#3b2b1a", lw=0.6, z=6)
    for (x, y) in [(o, o), (o + 96, o), (o, o + 96)]:
        D.rect(x - 2, y - 2, x + 2, y + 2, fc="#3b2b1a", ec="#111", lw=0.4, z=6.5)
    D.line([(0, o), (0, 160)], c=STR, lw=0.9, ls=(0, (6, 2)), z=8)
    D.line([(o, 0), (160, 0)], c=STR, lw=0.9, ls=(0, (6, 2)), z=8)
    for v in (0.0, T_OUT, T_IN):
        D.circ(v, o, 1.8, fc="#111", ec="#111", z_=8)
        D.circ(o, v, 1.8, fc="#111", ec="#111", z_=8)
    D.line([(8, 8), (130, 130 * S.D / S.L)], c=STR, lw=0.6, ls=(0, (8, 3, 2, 3)), z=8)
    D.text(120, 50, f"DIAGONAL TO THE\nFAR CORNER {fi(math.hypot(S.L, S.D))}", size=6.0, c=STR, ha="left")
    D.lead(o + 50, o, o + 110, o - 26, "2x6 LEDGERS on 2x4 STAKES, 6 ft outside the corner:\ntops level and all one height (e.g. +24 in. over the pad)", size=6.2)
    D.lead(T_IN, o, o + 110, o - 62, "NAILS or SAW KERFS on the ledgers: the block face\n(string) and both trench edges; the strings come\noff to dig and go back on to form and lay block", size=6.2)
    D.lead(0, 120, 30, 175, "STRING = OUTSIDE FACE OF THE BLOCK", size=6.2)
    D.title(o - 20, o - 110, 7, "BATTER BOARDS AT A CORNER", "SCALE 1/4\" = 1'-0\"")


def detail_end_pier(sh, px, py, k=0.75):
    """8: end pier of G2 / G3 on a pad poured with the wall footing"""
    D = Det(sh, px, py, k)
    ep = [p for p in piers() if p.get("combined") and p["kind"] == "house"][0]
    B = ep["B"]
    D.rect(F_OUT, -40, F_IN, 40, fc=CONC, ec="#555", lw=0.6, z=2, hatch="..")
    D.rect(F_OUT, -B / 2, END_PIER_IN + B / 2, B / 2, fc=CONC, ec="#222", lw=0.8, z=2.2, hatch="..")
    D.rect(0, -40, BLK, 40, fc="#8f8f8f", ec="#222", lw=0.6, z=3)
    D.circ(END_PIER_IN, 0, ep["pier_d"] / 2, fc="white", ec="#222", lw=0.8, z_=4)
    D.rect(BLK + 0.5, -2.25, 60, 2.25, fc=PT, ec="#4a6b3a", lw=0.6, z=5)
    D.line([(-14, 0), (64, 0)], c=STR, lw=0.7, ls=(0, (2, 2)), z=8)
    D.lead(END_PIER_IN + 10, -10, 40, -24, f"{B:.0f} x {B:.0f} PAD poured with the wall footing,\n{FTG_T:g} in. thick, its mat tied to the footing bars", size=6.2)
    D.lead(END_PIER_IN + 3, 4, 40, 22, f"PIER COLUMN {fi(END_PIER_IN)} in from the end wall\n({inch(END_PIER_IN - ep['pier_d'] / 2 - BLK)} clear of the block), {ep['pier_d']:g} in. tube", size=6.2)
    D.lead(BLK + 0.5, 2.25, 26, 38, "GIRDER END 1/2 in. clear of the block", size=6.2)
    D.lead(3.8, -32, -10, -44, "8 IN. BLOCK END WALL", size=6.2, ha="right")
    D.title(-26, -62, 8, "END PIER OF G2 / G3, PLAN", "SCALE 3/4\" = 1'-0\"")


def keytag(D, x, z, n, tx=None, tz=None):
    """a numbered key tag at (tx, tz) with a short leader to the point (x, z) it names (detail coordinates)"""
    tx, tz = (x, z) if tx is None else (tx, tz)
    if (tx, tz) != (x, z):
        D.line([(x, z), (tx, tz)], c="#333", lw=0.45, z=9)
        D.dot(x, z, 0.4, c="#333")
    D.circ(tx, tz, 5.0 * D.u / D.k, fc="white", ec="#111", lw=0.6, z_=9.5)
    D.text(tx, tz, str(n), size=7, weight="bold", z_=10)


def _corner_plan(D, c, south=True, wall_run=70.0, bars=True):
    """plan of the SE corner footing in detail coordinates u = x - L (east +), v = y (north +): footing, wall footings
    running in, block, the porch beam post, the porch columns on it, the hold-down rod; returns the piers on it"""
    u0, v0, u1, v1 = c[0] - S.L, c[1], c[2] - S.L, c[3]
    D.rect(u0, v0, u1, v1, fc=CONC, ec="#222", lw=0.9, z=2.2, hatch="..")
    D.rect(u0 - wall_run, F_OUT, u0, F_IN, fc=CONC, ec="#555", lw=0.5, z=2.1, hatch="..")           # south wall footing
    D.rect(-F_IN, v1, -F_OUT, v1 + wall_run * 0.6, fc=CONC, ec="#555", lw=0.5, z=2.1, hatch="..")   # east wall footing
    D.poly([(u0 - wall_run, 0), (0, 0), (0, v1 + wall_run * 0.6), (-BLK, v1 + wall_run * 0.6), (-BLK, BLK), (u0 - wall_run, BLK)],
           fc="#8f8f8f", ec="#222", lw=0.6, z=3)
    D.rect(-4.5, 0.0, 0.0, 5.5, fc="#b9935d", ec="#5a4630", lw=0.6, z=4)        # 3-ply post above, on the floor framing
    for u in (-1.5, -3.0):
        D.line([(u, 0.0), (u, 5.5)], c="#5a4630", lw=0.4, z=4.1)
    if bars:
        (ne, le), (nn, ln) = cf_bars(c)
        for i in range(ne):
            v = v0 + 3 + i * (v1 - v0 - 6) / max(1, ne - 1)
            D.line([(u0 + 3, v), (u1 - 3, v)], c=RED, lw=1.0, z=5)
        for i in range(nn):
            u = u0 + 3 + i * (u1 - u0 - 6) / max(1, nn - 1)
            D.line([(u, v0 + 3), (u, v1 - 3)], c=RED, lw=1.0, z=5)
    on = [p for p in piers() if on_corner(p) and c[0] < p["x"] < c[2] and c[1] < p["y"] < c[3]]
    for p in on:
        D.circ(p["x"] - S.L, p["y"], p["pier_d"] / 2, fc="white", ec="#222", lw=0.7, z_=6)
        D.text(p["x"] - S.L, p["y"], p["mark"], size=7, z_=6.5)
    hd = holddowns()[0 if south else 1]
    D.circ(hd[0] - S.L, hd[1] if south else S.D - hd[1], 1.1, fc="#111", ec="#111", z_=7)
    return on


def detail_corner_footing(sh, px, py, k=0.375):
    """9: the combined footing at the south-east corner (north-east mirrored), plan; u from the east framing line"""
    D = Det(sh, px, py, k)
    c = CF[0]
    u0, v0, u1, v1 = c[0] - S.L, c[1], c[2] - S.L, c[3]
    on = _corner_plan(D, c, wall_run=50.0)
    D.line([(0, v0 - 30), (0, v1 + 40)], c=STR, lw=0.6, ls=(0, (6, 2)), z=8)
    D.line([(u0 - 50, 0), (u1 + 4, 0)], c=STR, lw=0.6, ls=(0, (6, 2)), z=8)
    # dims: edges from the strings, then overall
    D.dim_h(u0, 0, v0 - 8, MS.fi8(-u0), below=True)
    D.dim_h(0, u1, v0 - 8, MS.fi8(u1), below=True)
    D.dim_h(u0, u1, v0 - 22, f"{MS.fi8(u1 - u0)} ({u1 - u0:.0f}\")", below=True)
    D.dim_v(v0, 0, u1 + 8, MS.fi8(-v0), left=False)
    D.dim_v(0, v1, u1 + 8, MS.fi8(v1), left=False)
    D.dim_v(v0, v1, u1 + 20, f"{MS.fi8(v1 - v0)} ({v1 - v0:.0f}\")", left=False)
    # key tags
    hd = holddowns()[0]
    p_ep = [p for p in on if p["line"] == "EP"][0]
    keytag(D, u0 + 14, v0 + 10, 1, u0 - 12, v0 - 6)
    keytag(D, u0 + 3, (v0 + v1) / 2 + 3, 2, u0 - 12, v0 + 22)
    keytag(D, -2.2, 2.6, 3, -20, v1 + 14)
    keytag(D, hd[0] - S.L, hd[1], 4, -32, v1 + 30)
    keytag(D, p_ep["x"] - S.L + 4, p_ep["y"] + 4, 5, 14, v1 + 18)
    keytag(D, u0 - 30, BLK / 2, 6, u0 - 30, BLK + 14)
    cn = CF[1]
    kx, ky = px + (u0 - 60) * k / sh.scale, py + (v0 - 34) * k / sh.scale
    y_end = paper_notes(sh, kx, ky, "KEY", [
        f"COMBINED CORNER FOOTING {c[2] - c[0]:.0f} x {c[3] - c[1]:.0f} x {FTG_T:g} IN. (south-east), top flush with the wall\n"
        f"footing ({ftin(FTG_TOP)}), bottom {ftin(FTG_BOT)}; dug and poured with it, its bars tied in.",
        f"BOTTOM MAT #4 @ {CF_BAR_OC:g} IN. EACH WAY (red), 3 in. cover, on chairs: {cf_bars(c)[0][0]} bars x {MS.fi8(cf_bars(c)[0][1])}\n"
        f"east-west, {cf_bars(c)[1][0]} x {MS.fi8(cf_bars(c)[1][1])} north-south; the wall bars run 24 in. into it.",
        "3-PLY 2x6 POST in the house corner, under the porch beam (above, on the floor; S-3, S-7).",
        f"HOLD-DOWN ROD 5/8 in. all-thread (black dot), heavy hex nut on a 2-1/2 x 2-1/2 x 1/4 plate washer\n5 in. up, up the grouted "
        f"corner cell, coupled 2 in. under the subfloor, to the {S.HOLDDOWN}\non the post's west face (F-2 1A, F-3 3A).",
        "PORCH PIERS ON THE FOOTING (" + ", ".join(p["mark"] for p in on) + "): no footing of their own; the 12 in.\n"
        "columns stand on it, their verticals hooked on the mat (tubes set for pour 2, F-5).",
        "8 IN. BLOCK, outside face on the framing line (strings, dashed blue).",
        f"NORTH-EAST, mirrored: {cn[2] - cn[0]:.0f} x {cn[3] - cn[1]:.0f} x {FTG_T:g}, {MS.fi8(S.L - cn[0])} W and {MS.fi8(cn[2] - S.L)} E of the east\n"
        f"string, {MS.fi8(S.D - cn[1])} S and {MS.fi8(cn[3] - S.D)} N of the north string; "
        + ", ".join(p["mark"] for p in piers() if on_corner(p) and p["y"] > S.D / 2) + f" on it; mat {cf_bars(cn)[0][0]} x {cf_bars(cn)[1][0]} bars.",
    ], size=7, lh=0.13)
    D.title(u0 - 60, (y_end - 0.2 - py) * sh.scale / k, 9, "COMBINED CORNER FOOTING, SOUTH-EAST",
            "SCALE 3/8\" = 1'-0\" (north-east mirrored, note 7)")


def detail_corner_forms(sh, px, py, k=0.375):
    """3A: forms, mat and hold-down rod at the south-east corner footing, plan (north-east mirrored)"""
    D = Det(sh, px, py, k)
    c = CF[0]
    u0, v0, u1, v1 = c[0] - S.L, c[1], c[2] - S.L, c[3]
    m_ = (TR_W - FTG_W) / 2
    run = 36.0
    # dig (dashed): the trench and the corner footing's hole, 7 in. round
    D.poly([(u0 - run, F_OUT - m_), (u0 - m_, F_OUT - m_), (u0 - m_, v0 - m_), (u1 + m_, v0 - m_),
            (u1 + m_, v1 + m_), (-F_OUT + m_, v1 + m_), (-F_OUT + m_, v1 + run), (-F_IN - m_, v1 + run), (-F_IN - m_, v1 + m_),
            (u0 - m_, v1 + m_), (u0 - m_, F_IN + m_), (u0 - run, F_IN + m_)], fc=DIG, ec="#8a6d4b", lw=0.6, z=1.8, closed=True)
    # concrete area
    D.poly([(u0 - run, F_OUT), (u0, F_OUT), (u0, v0), (u1, v0), (u1, v1), (-F_OUT, v1), (-F_OUT, v1 + run), (-F_IN, v1 + run),
            (-F_IN, v1), (u0, v1), (u0, F_IN), (u0 - run, F_IN)], fc="#ededed", ec="none", z=2)
    # 2x12 form boards (1-1/2 in.) round the outside of every edge; the wall footing's boards butt into them
    bw = 1.5
    for (a, b) in [((u0 - run, F_OUT - bw), (u0, F_OUT)), ((u0 - run, F_IN), (u0 - bw, F_IN + bw)),
                   ((u0 - bw, F_IN), (u0, v1 + bw)), ((u0 - bw, v0 - bw), (u0, F_OUT)), ((u0 - bw, v0 - bw), (u1 + bw, v0)),
                   ((u1, v0 - bw), (u1 + bw, v1 + bw)), ((-F_OUT, v1), (u1 + bw, v1 + bw)), ((u0, v1), (-F_IN, v1 + bw)),
                   ((-F_IN - bw, v1 + bw), (-F_IN, v1 + run)), ((-F_OUT, v1 + bw), (-F_OUT + bw, v1 + run))]:
        D.board(a[0], a[1], b[0], b[1], x_mark=False)
    # stakes @ about 3 ft outside the boards, and at each corner
    def stakes(pa, pb, side):
        (ax, az), (bx, bz) = pa, pb
        n = max(1, round(math.hypot(bx - ax, bz - az) / 36.0))
        for i in range(n + 1):
            x = ax + (bx - ax) * i / n + side[0] * 2.5
            z = az + (bz - az) * i / n + side[1] * 2.5
            D.rect(x - 1.75 if side[0] == 0 else x - 0.75, z - 0.75 if side[0] == 0 else z - 1.75,
                   x + 1.75 if side[0] == 0 else x + 0.75, z + 0.75 if side[0] == 0 else z + 1.75, fc="#7a5a3a", ec="#3b2b1a", lw=0.4, z=6.5)
    stakes((u0 - 1, v0 - 1), (u1 + 1, v0 - 1), (0, -1))
    stakes((u1 + 1, v0 - 1), (u1 + 1, v1 + 1), (1, 0))
    stakes((u0 - 1, v0 - 1), (u0 - 1, F_OUT - 2), (-1, 0))
    # bottom mat, the wall bars running in, the hold-down rod and its template, the pier columns to come
    (ne, le), (nn, ln) = cf_bars(c)
    for i in range(ne):
        v = v0 + 3 + i * (v1 - v0 - 6) / max(1, ne - 1)
        D.line([(u0 + 3, v), (u1 - 3, v)], c=RED, lw=1.0, z=5)
    for i in range(nn):
        u = u0 + 3 + i * (u1 - u0 - 6) / max(1, nn - 1)
        D.line([(u, v0 + 3), (u, v1 - 3)], c=RED, lw=1.0, z=5)
    for a_ in (F_OUT + 3.25, F_IN - 3.25):
        D.line([(u0 - run, a_), (u0 + 24, a_)], c=RED, lw=0.9, ls=(0, (6, 2)), z=5.2)
    for a_ in (-F_IN + 3.25, -F_OUT - 3.25):
        D.line([(a_, v1 + run), (a_, v1 - 24)], c=RED, lw=0.9, ls=(0, (6, 2)), z=5.2)
    on = [p for p in piers() if on_corner(p) and c[0] < p["x"] < c[2] and c[1] < p["y"] < c[3]]
    for p in on:
        D.circ(p["x"] - S.L, p["y"], p["pier_d"] / 2, fc="none", ec="#222", lw=0.6, z_=6, ls=(0, (3, 2)))
        for (du, dv) in ((-3.5, -3.5), (3.5, -3.5), (-3.5, 3.5), (3.5, 3.5)):
            D.circ(p["x"] - S.L + du, p["y"] + dv, 0.5, fc=RED, ec=RED, z_=6.2)
        D.text(p["x"] - S.L, p["y"] - p["pier_d"] / 2 - 4, p["mark"], size=7, z_=6.5)
    hd = holddowns()[0]
    hu, hv = hd[0] - S.L, hd[1]
    D.rect(u0 - 4, hv - 1.75, u1 + 4, hv + 1.75, fc="#d9c3a0", ec="#5a4630", lw=0.5, z=6.8)          # 2x4 template across the forms
    D.circ(hu, hv, 1.2, fc="#111", ec="#111", z_=7)
    D.rect(-BLK, 0, 0, BLK, fc="none", ec="#555", lw=0.6, ls=(0, (3, 2)), z=7)                        # corner block to come (dashed)
    D.line([(0, v0 - 20), (0, v1 + run)], c=STR, lw=0.6, ls=(0, (6, 2)), z=8)
    D.line([(u0 - run, 0), (u1 + 4, 0)], c=STR, lw=0.6, ls=(0, (6, 2)), z=8)
    # dims
    D.dim_h(u0, u1, v0 - 14, f"{MS.fi8(u1 - u0)}", below=True)
    D.dim_v(v0, v1, u1 + 12, f"{MS.fi8(v1 - v0)}", left=False)
    D.dim_h(hu, 0, v1 + 10, inch(-hu), size=6.5)
    # key
    keytag(D, u0 + 10, v0 - 0.75, 1, u0 + 10, v0 - 30)
    keytag(D, u0 + 3 + 3 * (u1 - u0 - 6) / max(1, nn - 1), v0 + 6, 2, u0 + 3 + 3 * (u1 - u0 - 6) / max(1, nn - 1), v0 - 30)
    keytag(D, u0 - 30, F_IN - 3.25, 3, u0 - 30, F_IN + 16)
    keytag(D, hu, hv, 4, -24, v1 + 34)
    keytag(D, u1 - 8, hv, 5, u1 + 26, hv + 14)
    p_ep = [p for p in on if p["line"] == "EP"][0]
    keytag(D, p_ep["x"] - S.L + 5, p_ep["y"] - 5, 6, u1 + 26, v0 + 8)
    kx, ky = px + (u0 - run) * k / sh.scale, py + (v0 - 42) * k / sh.scale
    y_end = paper_notes(sh, kx, ky, "KEY", [
        f"2x12 FORM BOARDS round the corner footing, tops level with the wall footing's ({ftin(FTG_TOP)});\n"
        "the wall footing's boards butt into them. 2x4 stakes about 3 ft apart and at every corner;\n"
        f"dig 7 in. outside the boards, as the trench (tan, dashed).",
        f"BOTTOM MAT #4 @ {CF_BAR_OC:g} IN. EACH WAY, on 3 in. chairs, tied at every crossing.",
        "WALL FOOTING (2) #4 run 24 in. into the corner footing (dashed red), tied to the mat.",
        f"HOLD-DOWN ROD (lower piece) 5/8 in. all-thread, heavy hex nut on a 2-1/2 x 2-1/2 x 1/4 in. plate washer 5 in. up\n"
        f"(above the mat), held plumb in the corner block cell by the 2x4 template; {inch(-hu)} in from the east string, {inch(hv)}\n"
        f"from the south one (west of the post). Up through the sill to a coupler nut 2 in. under the subfloor (F-2 1A).",
        "2x4 TEMPLATE across the forms (it also holds the corner cell's dowel); out after the strike-off.",
        "PORCH COLUMNS ON THE FOOTING (" + ", ".join(p["mark"] for p in on) + "): (4) #4 verticals hooked on the mat;\n"
        "the 12 in. tubes go on the footing for pour 2, a later day (F-4, F-5).",
    ], size=7, lh=0.13)
    D.title(u0 - run, (y_end - 0.2 - py) * sh.scale / k, "3A", "FORMS AT THE EAST CORNER FOOTINGS, PLAN",
            "SCALE 3/8\" = 1'-0\" (south-east shown, north-east mirrored)")


def detail_holddown(sh, px, py, k=0.75):
    """1A: section through the south-east corner hold-down rod, looking north (cut along the south wall at the rod); u from the
    east framing line. Rod, coupler, HDU and post from the model."""
    D = Det(sh, px, py, k)
    hd = holddowns()[0]
    hu = hd[0] - S.L
    z_nut, z_c0, z_c1, z_top = rod_z()
    hdu = [m for m in model() if m["group"] == "Hardware/Hold-downs" and m["nom"] == "Simpson " + S.HOLDDOWN][0]
    a0, a1 = hdu["min"][0] - S.L, hdu["max"][0] - S.L
    hz0, hz1 = hdu["min"][2], hdu["max"][2]
    zb = FTG_BOT
    ul, ur = -24.0, 24.0                       # the footing runs on past both ends (break lines)
    zs = BLK_TOP + SILL_T
    zj = zs + S.JST_D
    zff = zj + S.SUB
    zt = zff + 16.0
    D.soil(ul - 4, zb - 6, ur + 4, zb)
    D.backfill(0, FTG_TOP, ur + 4, 0)
    D.line([(0, 0), (ur + 4, 0)], c="#3b2b1a", lw=1.0)
    D.concrete(ul, zb, ur, FTG_TOP)
    for x in (ul, ur):
        D.line([(x, zb - 2), (x, FTG_TOP + 2)], c="#222", lw=0.6, ls=(0, (6, 2, 1, 2)), z=6)
    D.line([(ul, FTG_TOP), (ul, zt)], c="#222", lw=0.6, ls=(0, (6, 2, 1, 2)), z=6)
    for i in range(int((ur - ul - 6) // CF_BAR_OC) + 1):
        D.dot(ul + 3 + i * CF_BAR_OC, zb + 3.25, 0.5, c=RED)
    D.line([(ul, zb + 3.8), (ur, zb + 3.8)], c=RED, lw=0.9, z=5.5)
    # the south wall's block, cut along its length; the rod's cell grouted (the bond beam is grouted solid anyway)
    for i in range(N_COURSE):
        z0 = FTG_TOP + i * COURSE
        top = i == N_COURSE - 1
        D.rect(ul, z0, 0, z0 + COURSE - 0.375, fc="#b5b5b5" if top else CMU, ec="#222", lw=0.6, z=4, hatch=".." if top else None)
        D.rect(ul, z0 + COURSE - 0.375, 0, z0 + COURSE, fc="#e8e8e8", ec="#777", lw=0.3, z=4)
    D.rect(hu - 2.6, FTG_TOP, hu + 2.6, BLK_TOP - COURSE + 0.0, fc="#a9a9a9", ec="#555", lw=0.4, z=4.2, hatch="..")
    # sill and subfloor and the south wall's bottom plate (cut along), the doubled end joist and the 3-ply post (cut across)
    D.rect(ul, BLK_TOP, 0, zs, fc=PT, ec="#4a6b3a", lw=0.7, z=5)
    for u in (-3.0, -1.5):
        D.board(u, zs, u + 1.5, zj, x_mark=True)
    D.rect(ul, zj, 0, zff, fc=WOOD, ec="#5a4630", lw=0.6, z=5)
    D.rect(ul, zff, 0, zff + 1.5, fc=WOOD, ec="#5a4630", lw=0.6, z=5)
    D.rect(-4.5, zff + 1.5, 0, zt, fc="#d8b98a", ec="#5a4630", lw=0.6, z=4.8)
    for u in (-1.5, -3.0):
        D.line([(u, zff + 1.5), (u, zt)], c="#5a4630", lw=0.4, z=4.9)
    D.rect(0, BLK_TOP, 0.44, zt, fc="#e7c98f", ec="#8a6d3b", lw=0.5, z=5)
    D.rect(0.44, S.SID_BOT, 1.25, zt, fc="#c0392b", ec="#7a1f16", lw=0.5, z=5.2)
    # the rod: lower piece cast in (heavy hex nut on the plate washer 5 in. up), coupler 2 in. under the subfloor, upper
    # piece through the plate and subfloor into it, nut and washer on the HDU5 on the post's west face
    D.line([(hu, z_nut - 0.9), (hu, z_c0)], c="#111", lw=1.6, z=8)
    D.line([(hu, z_c1), (hu, z_top)], c="#111", lw=1.6, z=8)
    D.rect(hu - 1.25, z_nut, hu + 1.25, z_nut + 0.25, fc="#555", ec="#111", lw=0.4, z=8.2)
    D.rect(hu - 0.55, z_nut - 0.6, hu + 0.55, z_nut, fc="#333", ec="#111", lw=0.4, z=8.2)
    D.rect(hu - 0.5, z_c0, hu + 0.5, z_c1, fc="#444", ec="#111", lw=0.5, z=8.3)
    D.rect(a0, hz0, a1, hz1, fc="#8c8c8c", ec="#111", lw=0.7, z=8.1)
    D.rect(hu - 1.1, hz1, hu + 1.1, hz1 + 0.6, fc="#333", ec="#111", lw=0.4, z=8.3)
    for zz in (hz0 + 2.0, hz0 + 4.0, hz0 + 6.0, hz0 + 8.0):
        D.line([(a1 - 0.6, zz), (a1 + 1.6, zz)], c="#222", lw=0.8, z=8.3)
    D.elev(-21, FTG_TOP, ftin(FTG_TOP))
    D.elev(10, 0, "PAD 0")
    rx = ur + 6
    labs = [
        ((a0 + a1) / 2, hz1 - 2, f"{S.HOLDDOWN} on the WEST face of the 3-ply corner post (under the\nporch beam), 14 SDS screws; nut and washer on the rod"),
        (hu, zff + 2.4, "ROD, UPPER PIECE: 5/8 in. all-thread, after the wall is up, down\nthrough the bottom plate and subfloor (drill 3/4 in.) into the coupler"),
        (hu, (z_c0 + z_c1) / 2, "5/8 in. COUPLER NUT, 2 in. under the subfloor, in the joist bay\nwest of the doubled end joist"),
        (-6.5, BLK_TOP + 0.7, "2x8 PT SILL (drilled), on the gasket"),
        (hu, BLK_TOP - 12, f"ROD, LOWER PIECE: up a block cell grouted solid, full height\nwith the bond beam ({S.N_COURSE} courses), and through the sill"),
        (-14.0, FTG_TOP + 4, "8 IN. CMU, the south wall's corner (cut along it)"),
        (hu, z_nut + 0.1, "HEAVY HEX NUT on a 2-1/2 x 2-1/2 x 1/4 plate washer, 5 in.\nup (above the bottom mat), set on the template (F-3, 3A)"),
        (ul + 8, zb + 3.8, f"CORNER FOOTING {FTG_T:g} in., #4 @ {CF_BAR_OC:g} e.w. bottom mat (F-4, 9)"),
    ]
    z_top, z_bot = zt, zb + 1.5
    for i, (x, z, txt) in enumerate(labs):
        zl = z_top - i * (z_top - z_bot) / (len(labs) - 1)
        D.lead(x, z, rx, zl, txt, size=7)
    D.title(ul - 4, zb - 13, "1A", "HOLD-DOWN AT AN EAST CORNER, SECTION",
            f"SCALE 3/4\" = 1'-0\" (looking north at the south-east corner; north-east mirrored)")
    D.text(rx + 4, zb - 3, f"The six east-wall rods (HD2-HD7, {S.HD_SEG} on the segment end\n"
           "posts) are the same, cast in the wall footing; the HDU2's face\n"
           "1-5/16 in. from the rod (an added end-post stud where needed).", size=7, ha="left", va="top")


# ====================================================================== sheets F-2 to F-4
def sheet_f2(out, pdf):
    sh = MS.Sheet("F-2", "Stem Wall and Forms", scale=12.0, center=(0, 0), min_pt=7.0)
    detail_wall_section(sh, 6.0, 13.15, k=1.0)
    detail_forms_section(sh, 6.3, 7.75, k=1.0)
    detail_trench_pour(sh, 14.6, 15.4, k=0.75)
    detail_holddown(sh, 12.9, 3.75, k=0.75)
    paper_notes(sh, 13.6, 10.55, "BEFORE THE TRUCK COMES (forms and steel)", [
        f"Strings back on. Board tops level all round,\n{inch(-FTG_TOP)} below the pad (laser, or a water level\noff the batter boards); inside faces {FTG_W:g} in. apart.",
        "Every stake driven, top flush; kick blocks tight;\nspreaders on; the corners nailed and staked.",
        "Bars on chairs, tied at every crossing and lap;\ncorner bars in; the corner footing mats and the\neight hold-down rods (HD1-HD8, lower pieces) on\ntheir templates (1A, F-3); dowels at the corners,\ndoor jambs and 8 ft o.c.; the #4 ground-rod stub\nat the meter (E-2).",
        "Trench bottom clean and firm, no water, no\nloose dirt; forms oiled.",
        "Pier holes ready too: one truck does the wall\nfooting and every pier footing (pour 1, F-5); the\npier columns are pour 2, another day.",
        "Pour, rod and tap the forms, strike off on the\nboard tops. Keep it damp 3 days; strip at\n24-48 h; lay block after 3 days.",
    ], size=7)
    sh.head("MATERIALS")
    sh.notes([
        "Concrete 3,000 psi, 4-5 in. slump, no water added on\nsite. Rebar A615 grade 60, #4 unless noted; laps 24 in.;\n3 in. cover against soil.",
        "Block: 8 x 8 x 16 hollow CMU (ASTM C90), 8 in.\nbond-beam block for the top course; type S mortar,\nfull bed joints, 3/8 in., running bond.",
        "Grout (ASTM C476, or 3,000 psi pea-gravel concrete\nat 8-11 in. slump): bond beam, dowel cells, door jambs,\ncells round the drain sleeve. Rod each lift.",
        f"Anchor bolts: {BOLT} x 10 in. J-bolts, 7 in. into grout,\n{BOLT_OC / 12:.0f} ft o.c. and 10 in. from each sill end. The code\nallows 6 ft (R403.1.6); {BOLT_OC / 12:.0f} ft here because the wall OSB\ncarries the wind uplift into the sill (S-5, S-7). Plate\nwashers 3 x 4-1/2 x 0.229, slotted, reaching within\n1/2 in. of the sheathed face (SDPWS 4.4). No bolt over\na crawl door: one in each grouted jamb cell.",
        "Sill: 2x8 PT (UC4A), flat, foam sill gasket under it;\nthe floor joists bear on it (H2.5AZ ties).",
        "Plain block is allowed: the ground is the same height\non both sides, so the wall holds back no soil (IRC\nR404.1). Dowels, bond beam and bolts tie it together\nfor wind.",
        "Form lumber: 2x12 #2 (not PT; reuse it), 2x4 stakes,\n1x4 spreaders, 16d duplex nails, form oil.",
        f"Sill top +{inch(JOIST_BOT)} = the bottom of the floor joists and the\ntop of the G2 / G3 girders (S-4).",
    ], size=7)
    sh.save(out, "F-2_Stem_Wall_and_Forms", pdf)


def sheet_f3(out, pdf):
    sh = MS.Sheet("F-3", "Forms Plan and Block", scale=12.0, center=(0, 0), min_pt=7.0)
    detail_forms_plan(sh, 3.4, 13.0, k=0.5)
    detail_corner_forms(sh, 15.7, 15.0, k=0.375)
    detail_wall_elev(sh, 1.2, 7.0, k=0.5)
    detail_door(sh, 12.7, 7.0, k=0.5)
    detail_sewer_step(sh, 12.7, 3.0, k=0.5)
    paper_notes(sh, 1.2, 3.6, "LAYING THE BLOCK", [
        "Footing at least 3 days old. Snap the outside face of the block on it from the\nstrings; check the diagonals again on the footing.",
        "Lay the four corners first, 3 courses high, level and plumb, then run a mason's line\ncorner to corner for every course between. Dry-lay the first course to set the cut\nblocks before mortaring.",
        "First course in a full mortar bed (it takes up small bumps in the footing). Fill the\ndowel cells as you go up: grout every 2 courses, rod it; a cleanout hole in the bottom\nblock of each grouted cell lets you clean out mortar droppings first.",
        f"Vents in course {course_of(MD.VENT_Z[0])}, crawl doors in courses {course_of(MD.CRAWL_SILL)}-{N_COURSE}, the sleeves (table) set as you lay:\nnothing gets cut through the wall later.",
        f"Top course: bond-beam blocks, bar on chairs, grout full and level, J-bolts pushed in\nwhile wet at the marks ({BOLT_OC / 12:.0f} ft) using a template; top within 1/4 in. of level.",
        "Sill: drill the 2x8s to the bolts (long-wall bolts between the joists), gasket under, nut and\nslotted plate washer (3 x 4-1/2, edge within 1/2 in. of the sheathed face) snug; notch the rim /\nend joists over each later. No bolt over a crawl door: one in each jamb cell.",
        f"East wall: the 8 hold-down rods (HD1-HD8, table) stand up out of the footings (3A). Lay the block\nover them, grout those cells full height, drill the sill; a coupler 2 in. under the subfloor (F-2 1A).",
    ], size=7)
    sh.head("THE BLOCK WALL")
    q = quantities()
    sh.notes([
        f"{N_COURSE} courses: {N_COURSE - 1} hollow + the bond beam, {COURSE * N_COURSE:g} in. from the\nfooting top ({ftin(FTG_TOP)}) to the block top (+{inch(BLK_TOP)}).",
        f"Courses from the bottom: 1 and 2 are below grade,\n3 crosses grade, {course_of(MD.VENT_Z[0])} has the vents, {N_COURSE} is the bond beam.",
        f"Dowel cells ({q['dowels']}): every corner, both jambs of each crawl\ndoor, and no more than 8 ft apart between them (S-1).",
        f"Crawl doors ({len(MD.CRAWL_DOORS)}, west wall) and vents ({len(MD.SKIRT_VENTS)}) are where S-1\nshows them ({S.L * S.D / 1500:.0f} sq in. net free area needed).",
        "Block is laid running bond, so the first course at a\ncorner alternates direction each course (detail 6).",
    ], size=7)
    sh.head("SLEEVES LAID IN WITH THE BLOCK (S-1)")
    rows = [(short_sleeve(nm), sz, side, sleeve_at(side, u), ftin(z), str(course_of(z))) for (nm, sz, u, z, rr, side) in sleeves()]
    sh.table(["Sleeve", "Size", "Wall", "At", "Centre", "Crs"], rows, widths=[1.6, 0.75, 0.38, 0.72, 0.6, 0.35], size=7)
    sh.t("At: centre, x from the west framing line, y from the south one;", 7)
    sh.t("centre: height over the pad. Grout the cells round each solid (6B).", 7)
    sh.head("HOLD-DOWN RODS (lower pieces, cast in on 2x4 templates)")
    rows = [(mk, h, inch(S.L - x), MS.fi8(y), "corner ftg" if h == S.HOLDDOWN else "wall ftg") for (mk, x, y, h) in all_holddowns()]
    sh.table(["Rod", "Hold-down", "In from E", "N of S string", "Cast in"], rows, widths=[0.45, 1.25, 0.8, 1.05, 0.85], size=7)
    sh.t("5/8 in. all-thread, heavy hex nut on a 2-1/2 x 2-1/2 x 1/4 plate washer", 7)
    sh.t("5 in. up; up a grouted cell and through the sill to a 5/8 coupler nut", 7)
    sh.t("2 in. under the subfloor. The upper piece goes in after the wall is", 7)
    sh.t("up, through the plate and subfloor, nut on the HDU (F-2 1A, S-1).", 7)
    sh.save(out, "F-3_Forms_Plan_and_Block", pdf)


def sheet_f4(out, pdf):
    sh = MS.Sheet("F-4", "Piers and Layout", scale=12.0, center=(0, 0), min_pt=7.0)
    detail_pier_section(sh, 5.6, 13.6, k=1.0)
    detail_tube_plan(sh, 4.2, 4.6, k=0.5)
    detail_batter(sh, 13.5, 12.8, k=0.25)
    detail_end_pier(sh, 8.3, 4.9, k=0.75)
    detail_corner_footing(sh, 16.6, 6.4, k=0.375)
    sh.head("PIERS (G2, G3 AND BOTH PORCHES)")
    n16 = sum(1 for p in piers() if p["pier_d"] > 12)
    sh.notes([
        f"Square spread footing, 12 in. round column in a form\ntube ({n16} at 16 in. under the porch posts), steel saddle\nset on the top (S-1 detail 2).",
        f"Dig each hole the footing size, or up to 2 in. bigger,\nto {inch(-PIER_BOT)}. Sides straight, bottom flat and firm. Above the\nfooting the hole can be any size you need to work.",
        "Pour 1: the footing, with the wall footing, struck level,\nthe cage's verticals standing up out of it. Pour 2, a\nlater day: set the tube over the cage on the footing,\ncentre it on the strings, plumb and brace (F-5).",
        "Fill the tube in 12 in. lifts, rodding each and tapping\nthe tube. Strike off at the top-of-pier string and set\nthe saddle with a jig on the girder string.",
        "Keep it covered and damp 7 days before the girders\ngo on. Backfill in tamped 6 in. lifts, peel the tube\nabove grade.",
        "Form tubes: cut each to length so its top is level\nwith the string; the hole depth sets the length.",
        "End piers (detail 8) and the combined corner footings\n(detail 9): poured with the wall footing, bars tied in.\nA column on a corner footing (CF) has no footing of\nits own: its tube goes on that footing for pour 2.",
    ], size=7)
    sh.save(out, "F-4_Piers_and_Layout", pdf)


# ====================================================================== F-5 site prep, order of work, quantities
def site_profile(sh, px, py):
    """schematic W-E section through the pad near the north wall: 1/8 in. = 1 ft across, 4x that up and down"""
    ax = sh.ax if hasattr(sh, "ax") else sh.r.ax
    r = sh.r
    kx = sh.scale / 96.0          # 1/8 in. = 1 ft
    kz = kx * 4.0
    ox, oy = sh.X(px), sh.Y(py)

    def P(x, z):
        return ox + x * kx, oy + z * kz

    x0, x1 = -240.0, S.PORCH_E[2] + 240.0

    def eg(x):                      # existing ground (S-1 note 6: falls to the north-east, ~16 in. of fill at the NE porch corner)
        return 6.0 - 22.0 * (x - x0) / (x1 - x0)

    pe = S.PORCH_E[2]                 # east edge of the east porch deck

    def fg(x):                      # finished grade: level under the house and porch, shoulders falling away (R401.3)
        if x < 0:
            return -SHOULDER[1] * min(-x, SHOULDER[0]) / SHOULDER[0] - 0.02 * max(0.0, -x - SHOULDER[0])
        if x <= pe:
            return 0.0
        d_ = x - pe - PORCH_LEVEL
        if d_ <= 0:
            return 0.0
        if d_ <= PORCH_FALL[0]:
            return -PORCH_FALL[1] * d_ / PORCH_FALL[0]
        if d_ <= PORCH_FALL[0] + 24:                        # the swale
            return -PORCH_FALL[1] - 5.0 * (d_ - PORCH_FALL[0]) / 24
        if d_ <= PORCH_FALL[0] + 48:
            return -PORCH_FALL[1] - 5.0 + 3.0 * (d_ - PORCH_FALL[0] - 24) / 24
        return -PORCH_FALL[1] - 2.0 - 0.02 * (d_ - PORCH_FALL[0] - 48)

    xs = sorted(set([x0 + i * (x1 - x0) / 120 for i in range(121)] + [0.0, pe, pe + PORCH_LEVEL, pe + PORCH_LEVEL + PORCH_FALL[0],
                                                                       pe + PORCH_LEVEL + PORCH_FALL[0] + 24, pe + PORCH_LEVEL + PORCH_FALL[0] + 48, -SHOULDER[0]]))
    # native soil
    poly = [P(x, eg(x) - 5) for x in xs] + [P(x1, -46), P(x0, -46)]
    r.ax.add_patch(Polygon(poly, closed=True, fc="none", ec=SOIL, lw=0, hatch="////", zorder=1.5))
    # topsoil stripped (5 in.)
    top = [P(x, eg(x)) for x in xs] + [P(x, eg(x) - 5) for x in reversed(xs)]
    r.ax.add_patch(Polygon(top, closed=True, fc="#5b4636", ec="none", alpha=0.35, zorder=1.6))
    # fill where the pad is above the stripped ground
    fill = [x for x in xs if fg(x) > eg(x) - 5]
    if fill:
        fp = [P(x, fg(x)) for x in fill] + [P(x, eg(x) - 5) for x in reversed(fill)]
        r.ax.add_patch(Polygon(fp, closed=True, fc="#e9dcc0", ec="#8a6d4b", lw=0.5, hatch="..", zorder=1.8))
    # finished grade: the level pad, the shoulders and the swale past the porch
    r.ax.plot(*zip(*[P(x, fg(x)) for x in xs]), color="#222", lw=1.1, zorder=3)
    # the east porch deck (30 in. or less over grade) and its piers
    r.ax.add_patch(Rectangle(P(S.L, S.PORCH_DECK - S.DECKING - S.PJ_D), (pe - S.L) * kx, (S.DECKING + S.PJ_D) * kz,
                             fc=WOOD, ec="#5a4630", lw=0.4, zorder=4))
    for gx in S.EP_GIRDERS:                                   # the (2) 2x10 porch girders on the piers
        r.ax.add_patch(Rectangle(P(gx - 1.5, S.Z_PPIER), 3.0 * kx, S.PG_D * kz, fc=PT, ec="#4a6b3a", lw=0.4, zorder=4))
    r.ax.plot(*zip(*[P(x, eg(x)) for x in xs]), color="#5b4636", lw=0.8, ls=(0, (5, 2)), zorder=3)
    # house, footings, piers
    for (xa, xb, bot) in [(F_OUT, F_IN, FTG_BOT), (S.L - F_IN, S.L - F_OUT, FTG_BOT)]:
        r.ax.add_patch(Rectangle(P(xa, bot), (xb - xa) * kx, FTG_T * kz, fc=CONC, ec="#222", lw=0.5, zorder=4))
    for xa in (0, S.L - BLK):
        r.ax.add_patch(Rectangle(P(xa, FTG_TOP), BLK * kx, (BLK_TOP - FTG_TOP) * kz, fc="#8f8f8f", ec="#222", lw=0.5, zorder=4))
    for p in piers():
        if p["kind"] == "house" and p["line"] == "G3" or (p["kind"] == "porch" and p["line"] == "EP" and abs(p["y"] - 285) < 1):
            B, t = p["B"], (FTG_T if p.get("combined") else p["t"])
            bot = -pier_depth(p)
            r.ax.add_patch(Rectangle(P(p["x"] - B / 2, bot), B * kx, t * kz, fc=CONC, ec="#222", lw=0.4, zorder=4))
            top = S.Z_PIER if p["kind"] == "house" else S.Z_PPIER
            r.ax.add_patch(Rectangle(P(p["x"] - 6, bot + t), 12 * kx, (top - bot - t) * kz, fc="white", ec="#222", lw=0.4, zorder=4))
    r.ax.add_patch(Rectangle(P(BLK + 0.5, S.Z_PIER), (S.L - 2 * BLK - 1) * kx, S.GIR_D * kz, fc=PT, ec="#4a6b3a", lw=0.4, zorder=4))
    r.ax.add_patch(Rectangle(P(0, JOIST_BOT), S.L * kx, (31.25 - JOIST_BOT) * kz, fc=WOOD, ec="#5a4630", lw=0.4, zorder=4))
    r.ax.add_patch(Rectangle(P(0, 31.25), S.L * kx, 14 * kz, fc="none", ec="#999", lw=0.4, ls=(0, (3, 2)), zorder=4))

    def lab(x, z, tx, tz, s, ha="left"):
        X0, Y0 = P(x, z)
        X1, Y1 = P(tx, tz)
        r.ax.plot([X0, X1], [Y0, Y1], color="#333", lw=0.45, zorder=9)
        r.ax.add_patch(Circle((X0, Y0), 0.25 * sh.scale / 12 * 0.1 + 0.3, fc="#333", ec="#333", zorder=9))
        r.text(X1 + (3 if ha == "left" else -3) * sh.scale / 48, Y1, s, size=6.3, ha=ha, va="center", z=9)

    lab(x0 + 8, eg(x0 + 8) - 2.5, x0 + 4, 50, "STRIP 4-6 IN. OF TOPSOIL (dark), stockpile it\nfor the final grading and seeding", ha="left")
    lab(560, -6, 470, -58, "SELECT FILL (dots) where the pad is above the\nstripped ground: 8 in. lifts, each compacted\n(95% std. Proctor) - up to about 16 in. at the NE", ha="left")
    lab(200, 0, 160, 52, "FINISHED PAD = 0, level under the house and both\nporches (crawl included)", ha="left")
    lab(-60, fg(-60), -64, 30, f"SHOULDER: falls {SHOULDER[1]:g} in. in the first\n{SHOULDER[0] / 12:g} ft from the stem wall (R401.3)", ha="right")
    lab(pe + PORCH_LEVEL + 18, fg(pe + PORCH_LEVEL + 18), 830, 52, f"BESIDE THE PORCHES: level {PORCH_LEVEL / 12:g} ft past the deck\nedge (over the post footings), then only {PORCH_FALL[1]:g} in. in {PORCH_FALL[0] / 12:g} ft,\nthen a swale: decks {S.PORCH_DECK - fg(pe + 36.0):.0f} in. or less over grade within 3 ft (no guards)", ha="left")
    lab(pe + PORCH_LEVEL + PORCH_FALL[0] + 24, fg(pe + PORCH_LEVEL + PORCH_FALL[0] + 24), 900, -40, "SWALE carries the water\naround (A-0)", ha="left")
    lab(-100, eg(-100), -230, -56, "EXISTING GROUND (dashed): falls about\n1.9% to the north-east (A-0)", ha="left")
    lab(4, FTG_BOT, 90, -56, f"WALL FOOTINGS: through the fill, into undisturbed\nsoil, bottom {inch(-FTG_BOT)} below the pad", ha="left")
    lab(S.L, BLK_TOP, 640, 60, "BLOCK WALL + FLOOR", ha="left")
    X, Y = P(x0, -78)
    r.text(X, Y, "SITE PROFILE, WEST TO EAST ALONG G3 (SCHEMATIC)", size=9, weight="bold", ha="left")
    r.text(X, Y - 0.2 * sh.scale, "1/8\" = 1'-0\" across, heights exaggerated 4 times", size=6.8, ha="left", c="#333")


def sheet_f5(out, pdf):
    sh = MS.Sheet("F-5", "Site Prep and Order of Work", scale=12.0, center=(0, 0), min_pt=7.0)
    site_profile(sh, 3.3, 14.2)
    y = paper_notes(sh, 0.9, 10.3, "ORDER OF WORK", [
        "Call Texas 811 (free) 2 business days before any digging; flag the marks.",
        "TEST HOLES FIRST (TH-1, TH-2 on F-1), 7 ft deep with a hand bucket auger. Every foot, squeeze\na wet lump into a ribbon. Gritty, breaks off under 1 in.: sandy loam, these footings apply. Sticky,\nsmooth ribbon over 2 in. (often dark gray or red-brown, cracks when dry): CLAY. If clay starts\nanywhere in the 7 ft, or water stands in the hole a day later, STOP: get a geotechnical engineer\n(drilled piers). A continuous wall footing suffers in swelling clay more than separate piers do.",
        "Clear brush and roots over the pad. Strip 4-6 in. of topsoil, stockpile it.",
        "Build the pad: benchmark (A-0), then select fill in 8 in. lifts, each compacted with a plate\ncompactor or roller, level under the house and porches; shoulders fall 6 in. in the first 10 ft\nfrom the stem walls; beside the porches level 2 ft, then 5 in. in 3 ft, then a swale (profile; S-1 note 7).",
        "Layout: batter boards and strings (F-4, detail 7); square with the diagonals; paint the trench\nedges and the pier holes; strings off.",
        f"Dig: the wall trench {TR_W:g} in. wide to {inch(-FTG_BOT)} below the pad (drain step {inch(-STEP_BOT)}), the two corner footings\nwith it, then the inside and porch pier holes to {inch(-PIER_BOT)}. Clean the bottoms by hand; probe them firm (F-1 note 6).\nKeep the spoil 2 ft back from the edges. Rain in an open trench: pump it, let it firm, re-clean.",
        "Strings back on. Form the wall footing and the corner footings (F-2 detail 2, F-3 details 3, 3A);\nbars, chairs, dowels, the eight hold-down rods (lower pieces, HD1-HD8) on their templates; pier mats\nand cages in their holes, the -C pads' mats tied to the wall footing bars.",
        "Inspection, if the county asks for one, before the concrete.",
        "POUR 1 (footings only): the wall footing (the drain step and its thickened ends with it, F-3 6B), the two\ncombined corner footings, the G2 / G3 end-pier pads and front porch back-row pads (-C), and every pier\nfooting (about the amount in the table). Strike them level, cage verticals standing up. Cure damp;\nstrip the forms at 24-48 h.",
        "CRAWL DRAIN TRENCHES right after pour 1, before any block (a machine can't get in once the wall\nis up): the building drain's trench and the hall bath branch's, to the P-1 depths, sand bedding in.",
        "POUR 2 (a separate day): the pier columns. Set the tubes over the cages on the footings (CF ones\non the corner footings), plumb and brace (F-4), fill in 12 in. lifts, set the saddles to the laser.",
        "Block, days 3 onward (F-3): corners (over the hold-down rods), courses, vents, doors, sleeves, grout,\nbond beam, bolts. Backfill both sides in tamped 6 in. lifts; grade the shoulders (step 4). TERMITE\n(R318): a licensed applicator treats the soil both sides of the hollow-block wall along the backfill.",
        "Buried services under the crawl (sewer, water, conduit) and the drains in their trenches before the\nfloor goes on (P-1, E-1).",
        "Sill and gasket, then the G2 / G3 girders in their saddles (pier concrete 7 days old), joists.",
        "TERMITE: licensed treatment of the crawl soil, then the ground cover; vents and crawl doors in.\nStep landing pads (tops +2 in., thickened edges). Topsoil back on the yard, seed.",
    ], size=7.0, lh=0.16)
    paper_notes(sh, 11.6, 10.3, "EQUIPMENT AND TOOLS", [
        "Digging: a compact tractor backhoe or a rented mini\nexcavator (about $300 a day), 24 in. bucket for the\ntrench, 12-16 in. for the pier holes; plus a flat shovel.",
        "Plate compactor or jumping jack (pad fill, backfill).",
        "Laser level with a grade rod (or a builder's level or a\nwater level) for every height on these sheets.",
        "Hand bucket auger with extensions (test holes).",
        "Mason's tools: trowels, 4 ft level, mason's line and line\nblocks, mortar mixer (rent) or a wheelbarrow and hoe.",
        "Rebar cutter-bender, tie wire and twister.",
        "Concrete: ready-mix truck (a pump or chute access\nall round the trench), rod, screed board, float.",
    ], size=6.4)
    q = quantities()
    sh.head("QUANTITIES (foundation)")
    rows = [
        ("Concrete, wall footing, end and F0-C pads, 2 corner ftgs", f"{q['cy_wall_ftg']:.1f} cu yd"),
        (f"Concrete, {q['n_sep']} pier footings", f"{q['cy_pier_ftg']:.1f} cu yd"),
        (f"Concrete, {q['n_piers']} pier columns", f"{q['cy_cols']:.1f} cu yd"),
        ("Order (all, +10%)", f"{math.ceil(q['cy_total'] * 1.1 * 2) / 2:.1f} cu yd"),
        ("Grout, cells + bond beam", f"{q['cy_grout']:.1f} cu yd"),
        ("CMU 8x8x16 hollow", f"{q['blk_hollow']}"),
        ("CMU 8 in. bond beam", f"{q['blk_bond']}"),
        ("Mortar, type S premix, 80 lb (13 block a bag)", f"{q['mortar_bags']} bags"),
        ("#4 rebar, 20 ft", f"{q['rebar4_bars']} bars"),
        ("Form tubes 12 in. / 16 in.", f"{q['tubes12']} / {q['tubes16']}"),
        ("Steel saddles (G2, G3, porch)", f"{q['saddles']} (S-5)"),
        (f"J-bolts {BOLT} x 10 + plate washers", f"{q['bolts']}"),
        ("#4 dowels (cells)", f"{q['dowels']}"),
        ("2x8 PT sill + gasket", f"{q['sill_lf']:.0f} lf ({q['sill_pcs']} pcs)"),
        ("2x12 x 16 form boards", f"{q['form_2x12']}"),
        ("2x4 x 8 for stakes (4 each)", f"{q['stake_2x4']} ({q['stakes']} stakes)"),
        ("1x4 spreaders, 2 ft", f"{q['spreaders']}"),
        ("Batter boards: 2x6 x 8 / 2x4 x 8", "12 / 10"),
        ("Duplex nails 16d, form oil", "5 lb, 1 gal"),
        ("Trench dirt (dig, most goes back)", f"{q['trench_cy']:.0f} cu yd"),
    ]
    sh.table(["Item", "Qty"], rows, widths=[2.9, 1.5], size=6.7)
    sh.t("Concrete, bolts, sill and saddles from the 3D model; block", 7)
    sh.t("and bars counted along the wall, +5% on block, +10% on bars.", 7)
    sh.save(out, "F-5_Site_Prep_and_Order_of_Work", pdf)


SHEETS = [sheet_f1, sheet_f2, sheet_f3, sheet_f4, sheet_f5]


def draw_all(out, pdf):
    """F-1 .. F-5 into `out` and the open PdfPages `pdf` (make_structure.py calls this after S-1)"""
    for fn in SHEETS:
        fn(out, pdf)


def main(out):
    os.makedirs(out, exist_ok=True)
    with PdfPages(os.path.join(out, "_foundation_sheets.pdf")) as pdf:
        draw_all(out, pdf)
    os.remove(os.path.join(out, "_foundation_sheets.pdf"))
    for k_, v in quantities().items():
        print(f"{k_:14s} {v:.2f}" if isinstance(v, float) else f"{k_:14s} {v}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "plans/structure")
