"""A-2 Exterior Elevations and S-6 Exterior Wall Framing for Option C.

    .venv/bin/python scripts/make_elevations.py plans
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import matplotlib  # noqa: E402
matplotlib.use("Agg")
from matplotlib.backends.backend_pdf import PdfPages  # noqa: E402
from matplotlib.patches import Polygon, Rectangle  # noqa: E402

import make_structure as MS  # noqa: E402
import mep as E  # noqa: E402
import model as MD  # noqa: E402
import structure as S  # noqa: E402
import walls as Wl  # noqa: E402

SIDING = "#a9443c"          # red R-panel, like the cabin
SIDING_RIB = "#7e2d27"
ROOF = "#5d6166"            # charcoal R-panel roof
ROOF_RIB = "#474a4e"
TRIM = "#2f3236"
GLASS = "#c9d8e3"
FRAME = "#f4f4f2"
CMU = "#c4c1bb"
WOODC = "#b48a5a"
LATT = "#9c8a6c"
SHADE = "#3a3a3a"

FF = S.FF
EAVE_TOP = S.PLATE + S.HEEL - S.EAVE * S.PITCH + S.DECK_T + 0.75        # roof surface at the eave edge
FASCIA_BOT = S.PLATE + S.HEEL - S.EAVE * S.PITCH - 5.5                  # bottom of the 2x6 sub-fascia
RIDGE_TOP = S.RIDGE + S.DECK_T + 0.75
SID_BOT = S.SID_BOT                                      # siding stops at the top of the block, over the drip flashing (model)
BLK_TOP = S.BLK_TOP                                                     # top of the CMU stem wall (bond beam), the sill on it
SID_PORCH = MD.SIDING_PORCH_BOT                                        # behind the porch decks: 1 in. above the deck, on a Z-flashing


GUTTER = "#9aa0a6"          # 5 in. K-style aluminium gutter and 2x3 downspouts
TAG = 8.5                   # window tag text, points


def fi8(v):
    """feet-inches to the nearest 1/8 in., e.g. 31.25 -> 2'-7-1/4\" (one form for every height on A-2)"""
    from fractions import Fraction
    v = round(v * 8) / 8
    f = int(v // 12)
    i = v - f * 12
    whole = int(i)
    frac = Fraction(i - whole).limit_denominator(8)
    return f"{f}'-{whole}" + (f"-{frac.numerator}/{frac.denominator}" if frac else "") + '"'


def z_roof(y):
    """top of the roofing at plan y (outside the walls too: the eave overhang)"""
    return S.PLATE + S.HEEL + min(y, S.D - y) * S.PITCH + S.DECK_T + 0.75


class V:
    """draw in elevation coordinates (u, z) at an offset on a sheet"""

    def __init__(self, sh, ox, oz, flip=False):
        self.sh, self.r, self.ox, self.oz = sh, sh.r, ox, oz

    def P(self, u, z):
        return (self.ox + u, self.oz + z)

    def rect(self, u0, z0, u1, z1, fc="none", ec="#222", lw=0.5, z=3, alpha=1.0, hatch=None):
        a, b = self.P(min(u0, u1), min(z0, z1))
        self.r.ax.add_patch(Rectangle((a, b), abs(u1 - u0), abs(z1 - z0), fc=fc, ec=ec, lw=lw, zorder=z, alpha=alpha,
                                      hatch=hatch))

    def poly(self, pts, fc="none", ec="#222", lw=0.5, z=3, alpha=1.0):
        self.r.ax.add_patch(Polygon([self.P(*p) for p in pts], closed=True, fc=fc, ec=ec, lw=lw, zorder=z, alpha=alpha))

    def line(self, pts, c="#222", lw=0.5, z=4, ls="-"):
        self.r.line([self.P(*p) for p in pts], c=c, lw=lw, z=z, ls=ls)

    def text(self, u, z, s, **kw):
        self.r.text(*self.P(u, z), s, **kw)

    def leader(self, u, z, u2, z2, s, ha="left", size=6.2):
        MS.leader(self.r, *self.P(u, z), *self.P(u2, z2), s, size=size, ha=ha)


# ---------------------------------------------------------------- pieces
def ground(v, a, b):
    v.line([(a, 0), (b, 0)], c="#5b4a2f", lw=1.2, z=8)


def stem_wall(v, a, b, vents=(), doors=()):
    """the 8 in. CMU stem wall from grade to the sill, its block coursing faint (8 in. courses up from the footing top,
    16 in. blocks in running bond), the vents (course 4) and crawl doors in it; the siding laps over its top"""
    v.rect(a, 0, b, BLK_TOP, fc=CMU, ec="#888", lw=0.4, z=2)
    for i in range(S.N_COURSE):
        z0 = S.STEM_FTG_TOP + i * S.COURSE
        z1 = z0 + S.COURSE
        if z1 <= 0:
            continue
        if z0 > 0:
            v.line([(a, z0), (b, z0)], c="#aaa69e", lw=0.25, z=2.5)
        u = a + (0.0 if i % 2 == 0 else 8.0) + 16.0
        while u < b:
            v.line([(u, max(z0, 0)), (u, min(z1, BLK_TOP))], c="#aaa69e", lw=0.25, z=2.5)
            u += 16.0
    for c in vents:
        v.rect(c - 8, MD.VENT_Z[0], c + 8, MD.VENT_Z[1], fc="#555", ec="#333", lw=0.4, z=3)
    for (da, db) in doors:
        v.rect(da, MD.CRAWL_SILL, db, MD.CRAWL_SILL + 16.0, fc="#6b6b6b", ec="#333", lw=0.5, z=3)


def vents_on(side, to_u):
    return [to_u(c) for (sd, c) in MD.SKIRT_VENTS if sd == side]


def siding_rect(v, a, b, z0, z1, z=3, shade=False):
    v.rect(a, z0, b, z1, fc=SIDING, ec=SIDING_RIB, lw=0.4, z=z)
    u = math.ceil(a / 12) * 12
    while u < b:
        v.line([(u, z0), (u, z1)], c=SIDING_RIB, lw=0.35, z=z + 0.1)
        u += 12
    v.line([(a, z0), (b, z0)], c=TRIM, lw=1.2, z=z + 0.2)          # base trim
    if shade:
        v.rect(a, z0, b, z1, fc="black", ec="none", lw=0, z=z + 0.3, alpha=0.28)


def gable(v, a, b, z_base, z=3, shade=False):
    """siding triangle on a gable from z_base up under the rake"""
    mid = (a + b) / 2
    top = lambda u: RIDGE_TOP - 7 - abs(u - mid) * S.PITCH
    pts = [(a, z_base), (b, z_base)]
    ub = mid + (top(mid) - z_base) / S.PITCH
    ua = mid - (top(mid) - z_base) / S.PITCH
    poly = [(max(a, ua), z_base), (mid, top(mid)), (min(b, ub), z_base)]
    v.poly(poly, fc=SIDING, ec=SIDING_RIB, lw=0.4, z=z)
    u = math.ceil(a / 12) * 12
    while u < b:
        zt = top(u)
        if zt > z_base:
            v.line([(u, z_base), (u, zt)], c=SIDING_RIB, lw=0.35, z=z + 0.1)
        u += 12
    if shade:
        v.poly(poly, fc="black", ec="none", lw=0, z=z + 0.3, alpha=0.28)


def roof_long(v, a, b):
    """long side: fascia band and the roof plane up to the ridge, R-panel ribs"""
    v.rect(a, EAVE_TOP, b, RIDGE_TOP, fc=ROOF, ec=TRIM, lw=0.6, z=6)
    u = math.ceil(a / 12) * 12
    while u < b:
        v.line([(u, EAVE_TOP), (u, RIDGE_TOP - 2)], c=ROOF_RIB, lw=0.3, z=6.1)
        u += 12
    v.rect(a, RIDGE_TOP - 2.5, b, RIDGE_TOP + 1.0, fc=TRIM, ec=TRIM, lw=0.4, z=6.2)      # vented ridge cap
    v.rect(a, FASCIA_BOT, b, EAVE_TOP, fc=TRIM, ec=TRIM, lw=0.4, z=6.3)                   # fascia + drip edge


def roof_gable(v, a, b):
    """gable end: rake band (fascia) and the roof edge"""
    mid = (a + b) / 2
    top = lambda u: RIDGE_TOP - abs(u - mid) * S.PITCH
    pts_top = [(a, top(a)), (mid, top(mid) + 1), (b, top(b))]
    pts_bot = [(b, top(b) - 7), (mid, top(mid) - 7), (a, top(a) - 7)]
    v.poly(pts_top + pts_bot, fc=TRIM, ec=TRIM, lw=0.4, z=6)
    # eave fascia returns at the two ends
    v.rect(a, FASCIA_BOT, a + 16, EAVE_TOP, fc=TRIM, ec=TRIM, lw=0.3, z=6)
    v.rect(b - 16, FASCIA_BOT, b, EAVE_TOP, fc=TRIM, ec=TRIM, lw=0.3, z=6)


def window(v, ua, ub, sill, head, mark, shade=False):
    v.rect(ua - 1.5, sill - 1.5, ub + 1.5, head + 1.5, fc=TRIM, ec=TRIM, lw=0.3, z=5)     # J-trim
    v.rect(ua, sill, ub, head, fc=FRAME, ec="#666", lw=0.4, z=5.1)
    if mark in ("A", "B"):                                            # single-hung: two sashes
        mid = (sill + head) / 2
        v.rect(ua + 2, mid + 1, ub - 2, head - 2, fc=GLASS, ec="#777", lw=0.3, z=5.2)
        v.rect(ua + 2, sill + 2, ub - 2, mid - 1, fc=GLASS, ec="#777", lw=0.3, z=5.2)
    else:
        v.rect(ua + 2, sill + 2, ub - 2, head - 2, fc=GLASS, ec="#777", lw=0.3, z=5.2)
    if shade:
        v.rect(ua - 1.5, sill - 1.5, ub + 1.5, head + 1.5, fc="black", ec="none", lw=0, z=5.3, alpha=0.28)
    tag(v, (ua + ub) / 2, sill - 13, mark)


def tag(v, u, z, mark):
    """window mark (A-D, drafting.WINDOW_TYPES / A-1) in a circle"""
    from matplotlib.patches import Circle
    v.r.ax.add_patch(Circle(v.P(u, z), 8.0, fc="white", ec="#222", lw=0.7, zorder=8))
    v.r.text(*v.P(u, z), mark, size=TAG, weight="bold", z=8.5)


def gutter_long(v, a, b):
    """5 in. K-style gutter hung on the fascia, seen face-on"""
    v.rect(a, EAVE_TOP - 6.5, b, EAVE_TOP - 0.5, fc=GUTTER, ec="#555", lw=0.5, z=6.6)
    v.line([(a, EAVE_TOP - 2.0), (b, EAVE_TOP - 2.0)], c="#6c7278", lw=0.35, z=6.7)


def downspout(v, u, z_top, z_bot=0.0, width=3.0):
    v.rect(u - width / 2, z_bot + 2, u + width / 2, z_top, fc=GUTTER, ec="#555", lw=0.45, z=6.65)
    v.rect(u - 6, z_bot, u + 6, z_bot + 2, fc=CMU, ec="#777", lw=0.4, z=6.65)         # splash block


def gutter_end(v, u, direction):
    """a gutter seen end-on at the eave edge (side elevations): profile beyond the fascia"""
    v.poly([(u, EAVE_TOP - 0.5), (u + direction * 5, EAVE_TOP - 0.5), (u + direction * 4, EAVE_TOP - 6.5), (u, EAVE_TOP - 6.5)],
           fc=GUTTER, ec="#555", lw=0.45, z=6.6)


def door(v, ua, ub, z0, glass=True, pair=False, shade=False):
    v.rect(ua - 1.5, z0, ub + 1.5, z0 + 81.5, fc=TRIM, ec=TRIM, lw=0.3, z=5)
    leaves = [(ua, ub)] if not pair else [(ua, (ua + ub) / 2), ((ua + ub) / 2, ub)]
    for (a, b) in leaves:
        v.rect(a, z0, b, z0 + 80, fc=FRAME, ec="#666", lw=0.4, z=5.1)
        if glass:
            v.rect(a + 4, z0 + (10 if pair else 42), b - 4, z0 + 74, fc=GLASS, ec="#777", lw=0.3, z=5.2)
        else:
            for (zz0, zz1) in [(z0 + 8, z0 + 36), (z0 + 44, z0 + 72)]:
                v.rect(a + 5, zz0, b - 5, zz1, fc="none", ec="#999", lw=0.3, z=5.2)
    if shade:
        v.rect(ua - 1.5, z0, ub + 1.5, z0 + 81.5, fc="black", ec="none", lw=0, z=5.3, alpha=0.28)


def lattice(v, a, b, z0=0.0, z1=16.0):
    v.rect(a, z0, b, z1, fc="#d9cdb4", ec=LATT, lw=0.4, z=2, hatch="xxx")


def deck_edge(v, a, b):
    v.rect(a, S.PORCH_DECK - S.DECKING - S.PJ_D, b, S.PORCH_DECK, fc="#9c8763", ec="#6b5a3a", lw=0.5, z=4)


def post(v, ua, ub, z0, z1):
    v.rect(ua, z0, ub, z1, fc=WOODC, ec="#6b5a3a", lw=0.5, z=5)


def steps_front(v, ua, ub):
    """steps seen from the front: risers as bands"""
    for k in range(S.STEP_RISERS):
        zt = S.PORCH_DECK - S.RISER * (k + 1)
        v.rect(ua, zt, ub, zt + S.RISER, fc="#b9a47c" if k % 2 == 0 else "#a89169", ec="#6b5a3a", lw=0.4, z=4)
    v.rect(ua - 6, -2, ub + 6, S.STEP_PAD, fc=CMU, ec="#777", lw=0.4, z=4)


def steps_side(v, u_edge, direction):
    """steps in profile from u_edge (porch edge) going out in +/- direction"""
    for k in range(S.STEP_RISERS - 1):
        zt = S.PORCH_DECK - S.RISER * (k + 1)
        a = u_edge + direction * S.TREAD * k
        b = u_edge + direction * S.TREAD * (k + 1)
        v.rect(min(a, b), zt - 1.5, max(a, b), zt, fc="#b9a47c", ec="#6b5a3a", lw=0.4, z=4)
        v.rect(min(a, b), S.STEP_PAD, max(a, b), zt - 1.5, fc="none", ec="#6b5a3a", lw=0.3, z=4)
    a = u_edge + direction * S.TREAD * (S.STEP_RISERS - 1)
    v.rect(min(u_edge, a + direction * 6), -2, max(u_edge, a + direction * 6), S.STEP_PAD, fc=CMU, ec="#777", lw=0.4, z=4)


def openings_on(wall):
    m, ops = Wl.frame(wall)
    out = []
    for o in ops:
        ua, ub = o["u_ro"]
        ua += 0.25
        ub -= 0.25
        head = FF + Wl.RO_HEAD - 0.25
        if o["kind"] == "window":
            out.append(("window", ua, ub, head - o["unit_h"], head, o["mark"]))
        else:
            out.append(("door", ua, ub, FF, FF + 80, o["mark"]))
    return out


def chimney(v, u, zorder=7, label=None, lu=None, boot_z=None):
    """the wood stove's Class A chimney: tee and bracket below the thimble, the pipe up through the eave overhang between two
    rafter tails, flashing boot and storm collar where it leaves the roofing, cap. boot_z: draw the boot at that height."""
    zt = S.THIMBLE_Z
    v.rect(u - 4, zt - 14, u + 4, S.CHIM_TOP, fc="#b9bec3", ec="#555", lw=0.5, z=zorder)
    v.rect(u - 5.5, S.CHIM_TOP, u + 5.5, S.CHIM_TOP + 6, fc="#8a9096", ec="#444", lw=0.5, z=zorder)
    v.rect(u - 6, zt - 16, u + 6, zt - 14, fc="#666", ec="#444", lw=0.4, z=zorder)
    v.rect(u - 5, S.PLATE - 14, u + 5, S.PLATE - 12.5, fc="#666", ec="#444", lw=0.4, z=zorder)
    if boot_z is not None:
        v.poly([(u - 9, boot_z - 1), (u + 9, boot_z - 1), (u + 5, boot_z + 5), (u - 5, boot_z + 5)], fc="#4b4f54", ec="#222",
               lw=0.4, z=zorder + 0.1)                                                       # flashing boot on the R-panel
        v.rect(u - 6, boot_z + 5, u + 6, boot_z + 7, fc="#666", ec="#333", lw=0.4, z=zorder + 0.1)   # storm collar
    if label:
        v.leader(u + 4, S.CHIM_TOP - 20, lu, S.RIDGE + 52, label)


# ---------------------------------------------------------------- the four elevations
def south(v):
    ground(v, -80, S.L + 160)
    stem_wall(v, 0, S.L, vents=vents_on("S", lambda x: x))
    siding_rect(v, 0, S.FRONT[0], SID_BOT, FASCIA_BOT)
    siding_rect(v, S.FRONT[2], S.L, SID_BOT, FASCIA_BOT)
    siding_rect(v, S.FRONT[0], S.FRONT[2], SID_PORCH, FASCIA_BOT)           # behind the front porch deck: stops above it
    v.line([(S.FRONT[0], SID_PORCH), (S.FRONT[2], SID_PORCH)], c=TRIM, lw=1.6, z=4.5)      # Z-flashing / trim
    for (k, ua, ub, z0, z1, mark) in openings_on("South"):
        if k == "window":
            window(v, ua, ub, z0, z1, mark)
        else:
            door(v, ua, ub, z0, glass=False)
    # east porch, seen from the south: open, beam, corner post, deck
    v.rect(S.L, S.PORCH_DECK, S.L + 144, FASCIA_BOT, fc=SHADE, ec="none", lw=0, z=2.5, alpha=0.55)
    v.rect(S.L - 5.5, S.LVL_BOT, S.L + 144, FASCIA_BOT, fc="#d6b77d", ec="#7a5a3a", lw=0.5, z=5)
    post(v, S.L + 144 - 5.5, S.L + 144, S.PORCH_DECK + 1, S.LVL_BOT)
    deck_edge(v, S.L, S.L + 144)
    lattice(v, S.L, S.L + 144)
    steps_side(v, S.L + 144, 1)
    # front porch
    fx0, fx1 = S.FRONT[0] - 6, S.FRONT[2] + 6
    v.poly([(fx0, S.FP_BEAM_TOP + 1.4), (fx1, S.FP_BEAM_TOP + 1.4), (fx1, FASCIA_BOT), (fx0, FASCIA_BOT)], fc=ROOF, ec=TRIM, lw=0.5, z=5.5)
    u = math.ceil(fx0 / 12) * 12
    while u < fx1:
        v.line([(u, S.FP_BEAM_TOP + 1.4), (u, FASCIA_BOT)], c=ROOF_RIB, lw=0.3, z=5.6)
        u += 12
    v.rect(S.FRONT[0] - 3, S.FP_BEAM_BOT, S.FRONT[2] + 3, S.FP_BEAM_TOP, fc="#d6b77d", ec="#7a5a3a", lw=0.5, z=5.7)
    v.rect(fx0, S.FP_BEAM_TOP - 3, fx1, S.FP_BEAM_TOP + 3, fc=TRIM, ec=TRIM, lw=0.4, z=5.8)      # gutter
    for (x, _) in S.FP_POSTS:
        post(v, x - 2.75, x + 2.75, S.PORCH_DECK + 1, S.FP_BEAM_BOT)
    deck_edge(v, S.FRONT[0], S.FRONT[2])
    lattice(v, S.FRONT[0], 504)
    lattice(v, 576, S.FRONT[2])
    steps_front(v, 504, 576)
    roof_long(v, -S.RAKE, S.L + 144 + S.RAKE)
    # gutters: the main eave's stops at the front porch ends (the porch gutter takes that roof); downspouts at the ends
    gutter_long(v, -S.RAKE, S.FRONT[0] - 6)
    gutter_long(v, S.FRONT[2] + 6, S.L + 144 + S.RAKE)
    for u in (4.0, S.L + 144 + 5):
        downspout(v, u, EAVE_TOP - 6.5)
    for u in (S.FRONT[0] - 3, S.FRONT[2] + 3):
        downspout(v, u, S.FP_BEAM_TOP - 3, 0.0)
    v.rect(S.STOVE_X - 7.25, S.THIMBLE_Z - 7.25, S.STOVE_X + 7.25, S.THIMBLE_Z + 7.25, fc="#777", ec="#444", lw=0.4, z=6.5)      # wall thimble
    chimney(v, S.STOVE_X, label="WOOD STOVE CHIMNEY: 6 in. Class A, out the front wall\nthrough an insulated thimble, then up through the eave\n"
            "overhang where a rafter tail is cut off (S-3 detail): listed\nradiation shield + firestop, 2 in. to combustibles,\n"
            "flashing boot + storm collar on the R-panel; top 3 ft\nabove the roof penetration, 2 ft above anything\nwithin 10 ft; roof brace",
            lu=S.STOVE_X + 70, boot_z=z_roof(S.CHIM_Y))
    # labels
    v.leader(300, 200, 260, 262, "26 ga R-PANEL ROOF, charcoal, vented ridge cap", ha="right")
    v.leader(120, 100, 60, 170, "26 ga R-PANEL SIDING, red (like the cabin)", ha="right")
    v.leader(200, 10, 200, -30, "8 in. CMU STEM WALL (coursing faint) with vents; base trim\nand drip flashing at the sill line, +" + fi8(SID_BOT) + " (S-4 detail 1)")
    v.leader(583, 70, 610, -32, "FRONT PORCH: four 6x6 posts, 2/12 shed roof, gutter")
    v.leader(744, 70, 760, -58, "COVERED EAST PORCH under the main roof", ha="left")
    v.leader(4, 40, 20, -35, "GUTTERS: 5 in. K-style,\n2x3 downspouts, splash blocks")
    levels(v, S.L + 175)


def levels(v, u):
    """level marks beside an elevation; text sits above its line, clear of the grade line"""
    for (z, lab) in [(0, "FINISHED PAD 0'-0\" (datum)"), (FF, f"FINISHED FLOOR {fi8(FF)}"), (S.PLATE, f"TOP OF PLATES {fi8(S.PLATE)}"),
                     (RIDGE_TOP, f"RIDGE {fi8(RIDGE_TOP)} (top of ridge cap)")]:
        v.line([(u, z), (u + 30, z)], c="#555", lw=0.5)
        v.line([(u, z), (u + 4, z + 4), (u + 8, z)], c="#555", lw=0.5)
        v.text(u + 2, z + 4, lab, size=7.5, ha="left", va="bottom")




def north(v):
    """u = L - x : east (porch) on the left"""
    ground(v, -230, 760)
    stem_wall(v, 0, S.L, vents=vents_on("N", lambda x: S.L - x))
    siding_rect(v, 0, S.L, SID_BOT, FASCIA_BOT)
    for (k, ua, ub, z0, z1, mark) in openings_on("North"):
        window(v, ua, ub, z0, z1, mark)
    v.rect(-144, S.PORCH_DECK, 0, FASCIA_BOT, fc=SHADE, ec="none", lw=0, z=2.5, alpha=0.55)
    v.rect(-144, S.LVL_BOT, 5.5, FASCIA_BOT, fc="#d6b77d", ec="#7a5a3a", lw=0.5, z=5)
    post(v, -144, -144 + 5.5, S.PORCH_DECK + 1, S.LVL_BOT)
    deck_edge(v, -144, 0)
    lattice(v, -144, 0)
    steps_side(v, -144, -1)
    roof_long(v, -144 - S.RAKE, S.L + S.RAKE)
    gutter_long(v, -144 - S.RAKE, S.L + S.RAKE)
    for u in (-144 - 5, S.L - 4.0):
        downspout(v, u, EAVE_TOP - 6.5)
    # electric meter-main on the north wall (mep.METER) and the heat pump on its pad 30 in. out (mep.HP)
    mt = E.METER
    mu = S.L - mt["x"]
    v.rect(mu - 7, mt["z"] - 15, mu + 7, mt["z"] + 15, fc="#b7bcc1", ec="#333", lw=0.6, z=7)
    from matplotlib.patches import Circle
    v.r.ax.add_patch(Circle(v.P(mu, mt["z"] + 5), 4.5, fc="#e8eef2", ec="#333", lw=0.5, zorder=7.1))
    v.rect(mu - 1.5, 0.5, mu + 1.5, mt["z"] - 15, fc="#8a8f94", ec="#444", lw=0.4, z=6.9)     # service conduit down to its sleeve in the stem wall
    x0, _, z0, x1, _, z1 = E.HP["box"]
    px0, _, _, px1, _, pz1 = E.HP_PAD
    v.rect(S.L - px1, 0, S.L - px0, pz1, fc=CMU, ec="#666", lw=0.5, z=7)
    v.rect(S.L - x1, z0, S.L - x0, z1, fc="#d9dcdf", ec="#333", lw=0.6, z=7.1)
    for k in range(1, 8):
        zz = z0 + k * (z1 - z0) / 8
        v.line([(S.L - x1 + 3, zz), (S.L - x0 - 3, zz)], c="#8a8f94", lw=0.35, z=7.2)
    v.rect(S.L - 500 - 5, FF + 12, S.L - 500 + 5, FF + 24, fc="#b7bcc1", ec="#333", lw=0.5, z=7)      # disconnect
    v.leader(mu, mt["z"] + 15, mu + 40, RIDGE_TOP + 14, f"200 A METER-MAIN, centre {fi8(mt['x'])} from\nthe west corner (E-2); ground rod stub-up (S-1)")
    v.leader((S.L - x1 + S.L - x0) / 2, z1, S.L - x0 - 60, RIDGE_TOP + 14, "HEAT PUMP on a pad 30 in. off the wall\n"
             f"(x {fi8(x0)} - {fi8(x1)}, M-1); disconnect in sight", ha="right")
    v.leader(S.L - 110, 85, S.L + 20, RIDGE_TOP + 14, "master bath (obscure glass)")
    v.leader(S.L - 318, 85, S.L - 318 - 60, RIDGE_TOP + 14, "bedroom 3 (egress)", ha="right")


def east(v):
    """u = y : south on the left. The porch is in front; the house's east wall is 12 ft behind it."""
    ground(v, -150, 470)
    # house east wall behind the porch (in the porch's shade)
    siding_rect(v, 0, S.D, SID_PORCH, S.PLATE, z=2, shade=True)          # stops 1 in. above the deck on a Z-flashing
    for (k, ua, ub, z0, z1, mark) in openings_on("East"):
        if k == "window":
            window(v, ua, ub, z0, z1, mark, shade=True)
        else:
            door(v, ua, ub, z0, glass=True, pair=True, shade=True)
    # porch in front
    deck_edge(v, 0, S.D)
    lattice(v, 0, 104)
    lattice(v, 176, S.D)
    steps_front(v, 104, 176)
    post(v, 0, 5.5, S.PORCH_DECK + 1, S.LVL_BOT)
    post(v, S.D - 5.5, S.D, S.PORCH_DECK + 1, S.LVL_BOT)
    v.rect(0, S.LVL_BOT, 3.5, S.PLATE, fc="#d6b77d", ec="#7a5a3a", lw=0.5, z=5)
    v.rect(S.D - 3.5, S.LVL_BOT, S.D, S.PLATE, fc="#d6b77d", ec="#7a5a3a", lw=0.5, z=5)
    v.rect(0, S.PLATE - 1.0, S.D, S.PLATE + 2.0, fc=TRIM, ec=TRIM, lw=0.3, z=5.5)          # trim board at the bottom chord line (the porch is open to its trusses)
    gable(v, 0, S.D, S.PLATE + 2.0, z=4)
    roof_gable(v, -S.EAVE, S.D + S.EAVE)
    chimney(v, S.CHIM_Y, zorder=3.5)
    chim_side(v, S.CHIM_Y, -1)
    side_gutters(v)          # (the heat pump, beyond the north wall, is left off this view: it would sit on the west view)
    # front porch in profile on the left (south)
    yb = S.FP_POST_Y
    v.poly([(0, S.FP_LEDGER_TOP + 1.4), (yb - 1.5, S.FP_BEAM_TOP + 1.4), (yb - 1.5, S.FP_BEAM_BOT), (0, S.FP_LEDGER_TOP - 7.25)],
           fc=ROOF, ec=TRIM, lw=0.5, z=5)
    post(v, yb - 2.75, yb + 2.75, S.PORCH_DECK + 1, S.FP_BEAM_BOT)
    deck_edge(v, -96, 0)
    lattice(v, -96, 0)
    steps_side(v, -96, -1)
    v.leader(140, S.PLATE + 50, 150, S.PLATE + 120, "END TRUSS (GE2): gable truss with\nstuds; R-panel siding on it", ha="right")
    v.leader(3, 95, -60, 150, "6x6 corner post", ha="right")
    v.leader(140, 60, 230, -40, "FRENCH DOORS and kitchen window\nunder the porch")
    v.text(192, -52, "the east side stays open between the two corner posts", size=6.3, c="#333")


def chim_side(v, u, direction):
    """side view: flashing boot where the chimney leaves the eave overhang, and a label"""
    zb = z_roof(S.CHIM_Y)
    v.poly([(u - 9, zb - 1 - 4.5), (u + 9, zb - 1 + 4.5), (u + 5, zb + 5 + 2.5), (u - 5, zb + 5 - 2.5)][::1], fc="#4b4f54",
           ec="#222", lw=0.4, z=6.5)
    v.rect(u - 6, zb + 6, u + 6, zb + 8, fc="#666", ec="#333", lw=0.4, z=6.5)
    if direction < 0:
        v.leader(u, S.CHIM_TOP - 30, u - 50, S.CHIM_TOP + 12, "CHIMNEY through\nthe eave overhang", ha="right")
    else:
        v.leader(u, S.CHIM_TOP - 30, S.D - 60, S.CHIM_TOP + 20, "CHIMNEY through\nthe eave overhang", ha="right")


def side_gutters(v):
    """gutters end-on at both eaves and the downspouts at the corners, seen from a gable end"""
    gutter_end(v, -S.EAVE, -1)
    gutter_end(v, S.D + S.EAVE, 1)


def heat_pump_side(v, to_u):
    """the heat pump beyond the north wall, seen from a gable end"""
    _, y0, z0, _, y1, z1 = E.HP["box"]
    _, py0, _, _, py1, pz1 = E.HP_PAD
    a, b = sorted((to_u(y0), to_u(y1)))
    pa, pb = sorted((to_u(py0), to_u(py1)))
    v.rect(pa, 0, pb, pz1, fc=CMU, ec="#666", lw=0.5, z=7)
    v.rect(a, z0, b, z1, fc="#d9dcdf", ec="#333", lw=0.6, z=7.1)
    v.rect(a + 3, z0 + 4, b - 3, z1 - 4, fc="none", ec="#8a8f94", lw=0.4, z=7.2)


def west(v):
    """u = D - y : north on the left"""
    ground(v, -90, 540)
    stem_wall(v, 0, S.D, vents=vents_on("W", lambda y: S.D - y), doors=[(S.D - b, S.D - a) for (a, b) in MD.CRAWL_DOORS])
    v.leader(S.D - 162, 12, S.D - 120, -30, f"{len(MD.CRAWL_DOORS)} CRAWL DOORS 24 x 16, face-mounted on the block\n(16 in. clear, R408.4), sills +{fi8(MD.CRAWL_SILL)[3:]} (one per bay)")
    siding_rect(v, 0, S.D, SID_BOT, S.PLATE + 2)
    gable(v, 0, S.D, S.PLATE + 1.9, z=3)
    for (k, ua, ub, z0, z1, mark) in openings_on("West"):
        window(v, ua, ub, z0, z1, mark)
    roof_gable(v, -S.EAVE, S.D + S.EAVE)
    chimney(v, S.D - S.CHIM_Y, zorder=3.5)
    chim_side(v, S.D - S.CHIM_Y, 1)
    side_gutters(v)
    heat_pump_side(v, lambda y: S.D - y)
    v.leader(-48, 40, -62, 95, "HEAT PUMP\n(beyond)", ha="right")
    # front porch in profile on the right
    yb = S.D - S.FP_POST_Y
    v.poly([(S.D, S.FP_LEDGER_TOP + 1.4), (yb + 1.5, S.FP_BEAM_TOP + 1.4), (yb + 1.5, S.FP_BEAM_BOT), (S.D, S.FP_LEDGER_TOP - 7.25)],
           fc=ROOF, ec=TRIM, lw=0.5, z=5)
    post(v, yb - 2.75, yb + 2.75, S.PORCH_DECK + 1, S.FP_BEAM_BOT)
    deck_edge(v, S.D, S.D + 96)
    lattice(v, S.D, S.D + 96)
    steps_side(v, S.D + 96, 1)
    v.leader(250, 85, 300, 200, "master bedroom window")
    v.leader(192, 200, 120, 245, "SITE-BUILT GABLE FRAME behind the siding", ha="right")


def sheet_elevations(out, pdf):
    sh = MS.Sheet("A-2", "Exterior Elevations", scale=64.0, center=(0, 0), min_pt=7.0)
    r = sh.r
    rows = [
        ("SOUTH ELEVATION (front)", south, sh.X(1.9), sh.Y(12.35), 0),
        ("NORTH ELEVATION (back)", north, sh.X(4.4), sh.Y(7.0), 0),
        ("EAST ELEVATION (porch end)", east, sh.X(3.0), sh.Y(1.85), 0),
        ("WEST ELEVATION", west, sh.X(10.9), sh.Y(1.85), 0),
    ]
    for (title, fn, ox, oz, _) in rows:
        v = V(sh, ox, oz)
        fn(v)
        v.text(-60 if fn in (south,) else (-200 if fn is north else (-130 if fn is east else -40)), RIDGE_TOP + 22, title,
               size=10, weight="bold", ha="left")
    sh.scalebar("SCALE 3/16\" = 1'-0\"")
    sh.head("MATERIALS")
    sh.notes([
        "Roof: 26 ga R-panel (charcoal shown) on synthetic\nunderlayment and 5/8 in. sheathing; metal fascia and\nrake trim. Attic vents (R806, 1/300, 40-50% high): the\nattic is the house only (both porches are open to their\nframing): vented ridge over the house, 8 sq in./ft NFA\n(about 450 sq in.), vented soffit along both house eaves\n(450 to 670 sq in.), baffles in every bay. Gutters on both eaves (the south\none stops at the porch ends) and the porch; downspouts to\nsplash blocks 5 ft out, clear of the porch steps; the\nnorth eave's downspouts to the west end or the swale,\n10 ft or more from the septic tank and the sewer\ntrench. Splash blocks under the condensate, pan and\nT&P outlets.",
        "Walls: 26 ga R-panel siding (red shown, like the cabin)\non 1x4 PT girts at 24 in. screwed to the studs, kerfed\non the back at 16 in. so the wrap drains (R703.1.1), over\nhouse wrap and 7/16 in. OSB; base trim over a drip\nflashing at the sill line, corner trim, J-trim and a\nmetal head flashing at every opening (R703.4). Girt layout and trims: S-6.",
        f"Foundation: 8 in. CMU stem wall, top {fi8(BLK_TOP)}, {len(MD.SKIRT_VENTS)} vents\n16 x 8 in course 4 (ground cover: 1/1500 rule, S-1) and\n{len(MD.CRAWL_DOORS)} crawl doors in the west wall (face-mounted on the\nblock, 16 in. clear, R408.4); porch decks skirted\nwith PT lattice. Behind the porch decks the siding\nstops 1 in. above the deck on a Z-flashing (deck\nboards 1/2 in. off the sheathing; membrane on the\nOSB below).",
        "Porches: 6x6 PT posts, 5/4 PT decking. East porch\nunder the main roof; front porch 2/12 shed roof\nwith a gutter.",
        "Windows and the French doors: NFRC-labelled low-E,\nU 0.30 / SHGC 0.23 or better (IECC zone 2;\n0.23 for the R408.2.1 enhanced envelope). Bedroom\nwindows: published net clear opening 5.7 sq ft or more\n(R310; a 3050 casement if the single-hung falls short).\nShower window tempered obscure (R308.4.5); French\ndoor glass tempered (R308.4.1); no other glass within\n24 in. of a door. Insulated steel front door.",
        "Grade: a level, compacted building pad under the house\nand porches (S-1: about 16 in. of fill at the north-east);\nits shoulders fall 6 in. in the first 10 ft from the stem\nwalls (R401.3), beside the porches level 2 ft past their\nedges (over the post footings), then 5 in. in 3 ft, a swale, so the decks stay\n30 in. or less above grade (no guards). Step landing pads\ntops +2 in. (thickened edges). Main gutter stops at the\nfront porch ends; the porch gutter takes that roof too.",
        "Colours are placeholders: pick yours.",
    ])
    sh.head("HEIGHTS (above datum 0 = the finished building pad, S-1)")
    sh.table(["", ""], [("Top of the stem wall (block)", fi8(BLK_TOP)), ("Finished floor (top of subfloor)", fi8(FF)), ("Top of wall plates", fi8(S.PLATE)),
                        ("Ridge: top of the ridge cap", fi8(RIDGE_TOP)),
                        ("Porch decks", fi8(S.PORCH_DECK)), ("Under the front porch beam", fi8(S.FP_BEAM_BOT)),
                        ("Under the east porch beams", fi8(S.LVL_BOT))], widths=[2.6, 1.6], header=False)
    sh.t("Ridge = pad + stem wall and sill, joists, subfloor, 9 ft wall, rafters", 7.0)
    sh.t("heel and rise (6/12 over 16 ft), 5/8 deck and the R-panel + cap.", 7.0)
    sh.head("WINDOWS (tags on the elevations, A-1)")
    import drafting as DR
    for m in sorted(DR.WINDOW_TYPES):
        sh.t(f"{m}   {DR.WINDOW_TYPES[m]}", 7.0)
    sh.save(out, "A-2_Exterior_Elevations", pdf)


# ---------------------------------------------------------------- S-6 wall framing
COLORS = {"stud": "#e9d3a6", "king": "#d9b77a", "jack": "#c79a55", "cripple": "#f0dfbd", "header": "#a87a3c",
          "sill": "#c79a55", "top plate": "#d2ae73", "bottom plate": "#d2ae73", "corner": "#d9b77a", "post": "#a87a3c",
          "backer": "#b9cfe0", "beam post": "#7a4a1a"}


# the set-wide reference for opening locations (S-5 and S-6): the outside framing corner (the plan origin); north and south
# walls from the west corner, east and west walls from the south corner
REF_CORNER = {"South": "west", "North": "west", "East": "south", "West": "south"}


def draw_wall(sh, wall, ox, oz):
    v = V(sh, ox, oz)
    m, ops = Wl.frame(wall)
    for e in m:
        v.rect(e["u0"], e["z0"], e["u1"], e["z1"], fc=COLORS[e["kind"]], ec="#5a4a3a", lw=0.35, z=4 if e["kind"] != "header" else 5)
    u0, u1 = Wl.wall_extent(wall)
    # the reference corner: the outside face of the wall framing at the west (S, N) or south (E, W) end. On the end walls it is
    # the outside face of the long wall the end wall fits against, drawn dashed.
    u_ref = Wl._to_u(wall, 0.0)
    if wall in ("East", "West"):
        a, b = sorted((u_ref, u0 if wall == "East" else u1))
        v.rect(a, 0, b, Wl.H, fc="none", ec="#777", lw=0.5, z=3.5)
        v.r.ax.add_patch(Rectangle(v.P(a, 0), b - a, Wl.H, fc="none", ec="#777", lw=0.5, ls=(0, (3, 2)), zorder=3.6))
    for o in ops:
        ra, rb = o["u_ro"]
        top = Wl.RO_HEAD
        bot = (top - o["ro_h"]) if o["kind"] == "window" else 0.0
        v.line([(ra, bot), (rb, top)], c="#999", lw=0.4, z=3)
        v.line([(ra, top), (rb, bot)], c="#999", lw=0.4, z=3)
        lab = f"{o['mark'] if o['kind'] == 'door' else 'Window ' + o['mark']}\nRO {o['ro_w']:g} x {o['ro_h']:g}"
        sh.r.ax.text(*v.P((ra + rb) / 2, (top + bot) / 2), lab, fontsize=8, ha="center", va="center", color="#222", zorder=9,
                     family="DejaVu Sans", bbox=dict(fc="white", ec="none", alpha=0.85, pad=1.0))
    # opening centres, ordinate dimensions from the reference corner (the same numbers as S-5's "Centre at" column)
    v.line([(u_ref, 2), (u_ref, -30)], c="#111", lw=0.9)
    v.text(u_ref + (-3 if u_ref > (u0 + u1) / 2 else 3), -24, f"0 = outside framing corner ({REF_CORNER[wall]})", size=8.5,
           weight="bold", ha="right" if u_ref > (u0 + u1) / 2 else "left", va="center")
    for o in ops:
        c = (o["u_ro"][0] + o["u_ro"][1]) / 2
        v.line([(c, 0), (c, -7)], c="#333", lw=0.6)
        v.text(c, -12, MS.fi(o["c"]), size=8.5, c="#111", va="center")
    # overall framing length
    y = -38
    v.line([(u0, y), (u1, y)], c="#333", lw=0.5)
    for u in (u0, u1):
        v.line([(u, y - 4), (u, y + 4)], c="#333", lw=0.5)
        v.line([(u - 2.5, y - 2.5), (u + 2.5, y + 2.5)], c="#333", lw=0.9)
    full = MS.fi(u1 - u0) + " framing" + ("" if wall in ("South", "North") else " (fits between the long walls; 32'-0\" outside)")
    v.text((u0 + u1) / 2, y - 7, full, size=8.5)
    seen = {"South": "seen from outside, looking north", "North": "seen from outside, looking south: west corner on the RIGHT",
            "East": "seen from outside, looking west", "West": "seen from outside, looking east: south corner on the RIGHT"}[wall]
    v.text(u0, Wl.H + 12, f"{wall.upper()} WALL", size=10, weight="bold", ha="left", va="bottom")
    v.text(u0 + 25 * 4.4, Wl.H + 12, f"({seen})", size=8.5, ha="left", va="bottom", c="#333")
    # heights at the right end: text above / below its line so nothing overprints
    ur = max(u1, u_ref) + 8
    for (z, lab, dz) in [(0, "subfloor 0\"", 5), (Wl.RO_HEAD, "6'-10-1/2\" rough opening heads", -5),
                         (Wl.TOP, f"under top plates {fi8(Wl.TOP)}", -5), (Wl.H, f"top of plates {fi8(Wl.H)}", 5)]:
        v.line([(ur, z), (ur + 30, z)], c="#555", lw=0.5)
        v.text(ur + 2, z + dz, lab, size=8.5, ha="left", va="bottom" if dz > 0 else "top")


# ---------------------------------------------------------------- S-6 chimney thimble framing and siding girts
def thimble_pieces():
    """the flat 2x6 framing of the chimney thimble in the front wall, as model.wood_stove() builds it: (name, u0, u1, z0, z1)
    with z above the subfloor (S-6 coordinates). Stud bay x 408.75 - 431.25 (studs at 408 and 432)."""
    zt = S.THIMBLE_Z - FF
    pl = S.PLATE - FF
    a, b = 408.75, 431.25
    return [("Thimble header (flat 2x6)", a, b, zt + 7.25, zt + 8.75), ("Thimble sill (flat 2x6)", a, b, zt - 8.75, zt - 7.25),
            ("Block for the tee support bracket (flat 2x6)", a, b, zt - 17.0, zt - 15.5),
            ("Block for the wall band (flat 2x6)", a, b, pl - 14.0, pl - 12.5)]


def thimble_on_wall(sh, ox, oz):
    """the four flat 2x6s and the 14-1/2 in. thimble on the S-6 south wall, with a leader"""
    v = V(sh, ox, oz)
    zt = S.THIMBLE_Z - FF
    for (_, a, b, z0, z1) in thimble_pieces():
        v.rect(a, z0, b, z1, fc="#a87a3c", ec="#3a2a1a", lw=0.4, z=6)
    v.rect(S.STOVE_X - 7.25, zt - 7.25, S.STOVE_X + 7.25, zt + 7.25, fc="#9a9a9a", ec="#333", lw=0.5, z=6)
    v.leader(S.STOVE_X + 7, zt + 3, S.STOVE_X + 30, Wl.H + 19,
             "CHIMNEY THIMBLE (detail, lower right): flat 2x6 header + sill, 14-1/2 in. opening,\n"
             "bay 34'-0-3/4\" to 35'-11-1/4\"; flat 2x6 blocks for the tee bracket and wall band", size=7.5)


def thimble_detail(sh, px, py):
    """enlarged thimble framing, 3/8" = 1'-0" (x1.5 on this sheet), seen from outside; (px, py) paper inches of x 404, z 60"""
    from matplotlib.patches import Circle
    r = sh.r
    k = 1.5
    X = lambda x: sh.X(px) + (x - 404.0) * k
    Z = lambda z: sh.Y(py) + (z - 60.0) * k

    def rc(x0, z0, x1, z1, **kw):
        r.rect(X(x0), Z(z0), X(x1), Z(z1), **kw)
    r.text(sh.X(px - 0.05), Z(101) + 46, "CHIMNEY THIMBLE FRAMING (3/8\" = 1'-0\")", size=9.5, weight="bold", ha="left", va="bottom")
    r.text(sh.X(px - 0.05), Z(101) + 22, "south wall from outside: flat 2x6 header, sill\nand blocks; heights above the subfloor", size=8.5,
           ha="left", va="bottom")
    for (a, b) in ((407.25, 408.75), (431.25, 432.75)):                  # the layout studs either side of the bay
        rc(a, 61, b, 101, fc=COLORS["stud"], ec="#5a4a3a", lw=0.4, z=4)
    zt = S.THIMBLE_Z - FF
    ps = thimble_pieces()
    for (nm, a, b, z0, z1) in ps:
        rc(a, z0, b, z1, fc="#a87a3c", ec="#3a2a1a", lw=0.5, z=5)
    rc(S.STOVE_X - 7.25, zt - 7.25, S.STOVE_X + 7.25, zt + 7.25, fc="#d0d0d0", ec="#333", lw=0.6, z=5)
    r.ax.add_patch(Circle((X(S.STOVE_X), Z(zt)), 3.3 * k, fc="#777", ec="#222", lw=0.5, zorder=6))
    zb = Z(103.0)
    for x in (408.75, 431.25):
        r.line([(X(x), zb + 3), (X(x), Z(101))], c="#777", lw=0.35, z=6)
        r.line([(X(x) - 2, zb - 2), (X(x) + 2, zb + 2)], c="#333", lw=0.8, z=6)
    r.line([(X(407.5), zb), (X(432.5), zb)], c="#333", lw=0.5, z=6)
    r.text(X(404), zb + 3, "22-1/2\" bay, x 34'-0-3/4\" to 35'-11-1/4\" (studs @ 24)", size=7.5, ha="left", va="bottom")
    f = MS.frac16
    hd, sl, tee, band = ps[0], ps[1], ps[2], ps[3]
    labs = [(426, band[4], f"WALL BAND block\n{f(band[3])[:-1]} to {f(band[4])}"),
            (426, hd[4], f"HEADER {f(hd[3])[:-1]} to {f(hd[4])}"),
            (S.STOVE_X + 6, zt + 3, f"THIMBLE 14-1/2\" sq. (listed);\nopening {f(sl[4])[:-1]} to {f(hd[3])}"),
            (426, sl[3], f"SILL {f(sl[3])[:-1]} to {f(sl[4])}"),
            (426, tee[3], f"TEE BRACKET block\n{f(tee[3])[:-1]} to {f(tee[4])}")]
    lx = X(440)
    y = Z(101) + 2
    for (x, z, s) in labs:
        n = s.count("\n") + 1
        y -= 4 * n
        r.line([(X(x), Z(z)), (lx - 4, y), (lx - 2, y)], c="#333", lw=0.4, z=7)
        r.ax.add_patch(Circle((X(x), Z(z)), 0.9, fc="#333", ec="#333", zorder=7))
        r.text(lx, y, s, size=7.5, ha="left", va="center", z=7)
        y -= 4 * n + 6


GIRT = "#7fa36b"


def girt_layout(sh, px, py):
    """SIDING GIRT LAYOUT on the south wall, 1/8" = 1'-0" (x 0.5 on this sheet): 1x4 PT girts level at 24 in. o.c. or less, a
    continuous row at the window heads and sills, 1x4 verticals at the jambs and the corners; R-panel trims.
    (px, py) = paper inches of the wall's west corner at grade (datum 0). z here is above the pad datum."""
    r = sh.r
    k = 0.5
    X = lambda x: sh.X(px) + x * k
    Z = lambda z: sh.Y(py) + z * k

    def rc(x0, z0, x1, z1, **kw):
        r.rect(X(x0), Z(z0), X(x1), Z(z1), **kw)
    T = 3.5                                              # 1x4 face
    ops = []
    for (kind, ua, ub, z0, z1, mark) in openings_on("South"):
        ops.append((ua - 1.5, ub + 1.5, (SID_PORCH if kind == "door" else z0 - 1.5), z1 + 1.5, kind))   # opening + J-trim
    zt = S.THIMBLE_Z
    th = (S.STOVE_X - 7.25 - 1.5, S.STOVE_X + 7.25 + 1.5, zt - 7.25 - 1.5, zt + 7.25 + 1.5, "thimble")
    led_bot = S.FP_LEDGER_TOP - 7.25
    pa, pb = S.FRONT[0], S.FRONT[2]
    top = FASCIA_BOT
    # wall, stem wall, porch ledger, openings
    r.line([(X(-30), Z(0)), (X(S.L + 30), Z(0))], c="#5b4a2f", lw=1.0, z=8)
    rc(0, 0, S.L, BLK_TOP, fc=CMU, ec="#888", lw=0.4, z=2)                                  # stem wall
    rc(0, SID_BOT, pa, top, fc="#f3eee6", ec="#555", lw=0.5, z=2.5)
    rc(pb, SID_BOT, S.L, top, fc="#f3eee6", ec="#555", lw=0.5, z=2.5)
    rc(pa, SID_PORCH, pb, led_bot, fc="#f3eee6", ec="#555", lw=0.5, z=2.5)
    rc(pa, led_bot, pb, S.FP_LEDGER_TOP, fc="#6b8f5a", ec="#333", lw=0.4, z=4)           # porch ledger (no girts behind it)
    rc(pa, S.PORCH_DECK - S.DECKING - S.PJ_D, pb, S.PORCH_DECK, fc="#9c8763", ec="#6b5a3a", lw=0.3, z=3)
    for (a, b, z0, z1, kind) in ops + [th]:
        rc(a, z0, b, z1, fc="white", ec="#333", lw=0.6, z=5)                               # J-trim outline
        if kind != "door":
            pass
        r.line([(X(a - 2), Z(z1 + 1.0)), (X(b + 2), Z(z1 + 1.0))], c="#1f4e8a", lw=1.1, z=6)   # head flashing
    # rows: a continuous row at the sill line and the head line, rows between at 24 in. or less
    sill_row = min(o[2] for o in ops if o[4] == "window") - T
    head_row = max(o[3] for o in ops)
    rows = [SID_BOT]
    for (lo, hi) in ((SID_BOT, sill_row), (sill_row, head_row), (head_row, top - T)):
        n = max(1, math.ceil((hi - lo) / 24.0 - 1e-6))
        rows += [lo + (hi - lo) * i / n for i in range(1, n + 1)]
    rows = sorted(set(round(z, 3) for z in rows))
    cuts_all = ops + [th]

    def spans(z):
        segs = [(T, S.L - T)]
        cut = []
        for (a, b, z0, z1, kind) in cuts_all:
            if z < z1 and z + T > z0:
                cut.append((a - T, b + T))
        if z < SID_PORCH or z + T > led_bot:
            cut.append((pa, pb))
        out = []
        for (s0, s1) in segs:
            cur = s0
            for (c0, c1) in sorted(cut):
                if c1 <= cur or c0 >= s1:
                    continue
                if c0 > cur:
                    out.append((cur, c0))
                cur = max(cur, c1)
            if cur < s1:
                out.append((cur, s1))
        return out
    for z in rows:
        for (a, b) in spans(z):
            rc(a, z, b, z + T, fc=GIRT, ec="#3f5f30", lw=0.25, z=4.5)
    # bottom girt behind the porch deck, just above the Z-flashing
    for (a0, b0) in [(pa, pb)]:
        cut = sorted((o[0] - T, o[1] + T) for o in ops if o[4] == "door" and pa <= o[0] <= pb)
        cur = a0
        for (c0, c1) in cut + [(b0, b0)]:
            if c0 > cur:
                rc(cur, SID_PORCH, c0, SID_PORCH + T, fc=GIRT, ec="#3f5f30", lw=0.25, z=4.5)
            cur = max(cur, c1)
    # verticals: corners full height, jambs from the sill row (door: porch siding bottom) to the head row
    for (a, b) in ((0, T), (S.L - T, S.L)):
        rc(a, SID_BOT, b, top, fc=GIRT, ec="#3f5f30", lw=0.25, z=4.6)
    for (a, b, z0, z1, kind) in ops:
        zb = sill_row if kind == "window" else SID_PORCH
        for (c0, c1) in ((a - T, a), (b, b + T)):
            rc(c0, zb, c1, head_row + T, fc=GIRT, ec="#3f5f30", lw=0.25, z=4.6)
    a, b, z0, z1, _ = th
    for (c0, c1) in ((a - T, a), (b, b + T)):
        rc(c0, z0 - T, c1, z1 + T, fc=GIRT, ec="#3f5f30", lw=0.25, z=4.6)
    for zz in (z0 - T, z1):
        rc(a - T, zz, b + T, zz + T, fc=GIRT, ec="#3f5f30", lw=0.25, z=4.6)
    # trims
    r.line([(X(0), Z(SID_BOT)), (X(S.L), Z(SID_BOT))], c=TRIM, lw=1.6, z=7)                   # base trim over the drip flashing
    r.line([(X(pa), Z(SID_PORCH)), (X(pb), Z(SID_PORCH))], c=TRIM, lw=1.6, z=7)              # Z-flashing at the porch deck
    for x in (0, S.L):
        r.line([(X(x), Z(SID_BOT)), (X(x), Z(top))], c=TRIM, lw=2.2, z=7)                    # outside corner trim
    # title and labels
    r.text(X(-10), Z(top) + 70, "SIDING GIRT LAYOUT, SOUTH WALL (1/8\" = 1'-0\"; the other walls the same way)",
           size=9.5, weight="bold", ha="left", va="bottom")
    r.text(X(-10), Z(top) + 58, "seen from outside; girts green, trims dark, head flashing blue; heights from the pad datum (S-1)",
           size=8.5, ha="left", va="bottom")
    from matplotlib.patches import Circle

    def lab(x, z, tx, ty, s, ha="left"):
        r.line([(X(x), Z(z)), (tx, ty)], c="#333", lw=0.4, z=9)
        r.ax.add_patch(Circle((X(x), Z(z)), 0.9, fc="#333", ec="#333", zorder=9))
        r.text(tx + (2 if ha == "left" else -2), ty, s, size=7.5, ha=ha, va="center", z=9)
    ya, yb_ = Z(top) + 42, Z(top) + 20
    lab(160, rows[3] + 1.75, X(-10), ya, f"1x4 PT GIRTS, level, {len(rows)} rows 24 in. o.c. max.; full rows\nat the sill line ({fi8(sill_row)}) and the head line ({fi8(head_row)})")
    lab(111 + 1.5 + 1.75, 90, X(-10), yb_, "1x4 VERTICALS at every jamb and both corners")
    lab(320, 113.5 + 2.5, X(380), ya, "metal HEAD FLASHING over every opening")
    lab(S.STOVE_X + 9.5, zt + 6, X(380), yb_, "girts frame the chimney thimble (detail above)")
    yb = Z(0) - 16
    lab(2, 60, X(-10), yb, "OUTSIDE CORNER TRIM")
    lab(200, SID_BOT, X(110), yb, "BASE TRIM over the drip flashing")
    lab(294, 80, X(290), yb, "J-TRIM at openings")
    lab(540, SID_PORCH, X(420), yb - 13, "Z-FLASHING 1 in. over the porch deck")
    lab(600, led_bot + 3, X(470), yb, "porch ledger: no girts behind it")


def stud_compare():
    """2x4 @ 16 vs 2x6 @ 24 for the exterior walls of this house"""
    perim = 2 * (S.L + S.D) / 12                       # ft
    wall_area = perim * S.WALL_H / 12 - 230            # net of windows and doors, sq ft
    ops = sum(len(Wl.frame(w)[1]) for w in ("South", "North", "East", "West"))
    n24 = sum(1 for w in ("South", "North", "East", "West") for e in Wl.frame(w)[0] if e["kind"] in ("stud", "king", "jack", "corner", "backer", "post"))
    n16 = int(n24 * 1.42)
    plates_lf = 3 * perim * 1.08
    c6 = n24 * 7.40 + plates_lf / 16 * 13.50 + wall_area * 1.05 + ops * 18
    c4 = n16 * 5.15 + plates_lf / 16 * 9.50 + wall_area * 0.70
    # whole-wall U (framing fraction 25% at 16 o.c., 22% at 24 o.c., includes sheathing, drywall, films)
    u4 = 1 / 11.6
    u6 = 1 / 17.0
    deg_hr = (3000 + 1800) * 24                        # Central Texas cooling + heating degree-days, base 65 F
    kwh = (u4 - u6) * wall_area * deg_hr / 3412 / 3.0
    return dict(n24=n24, n16=n16, c6=c6, c4=c4, kwh=kwh, dollars=kwh * 0.13, area=wall_area)


def sheet_walls(out, pdf):
    sh = MS.Sheet("S-6", "Exterior Wall Framing", scale=48.0, center=(0, 0), min_pt=7.0)
    draw_wall(sh, "South", sh.X(1.0), sh.Y(14.55))
    thimble_on_wall(sh, sh.X(1.0), sh.Y(14.55))
    thimble_detail(sh, 15.2, 6.45)
    girt_layout(sh, 11.5, 1.45)
    draw_wall(sh, "North", sh.X(1.0), sh.Y(10.6))
    draw_wall(sh, "East", sh.X(1.0), sh.Y(6.65))
    draw_wall(sh, "West", sh.X(1.0), sh.Y(2.7))
    # opening reference note, beside the end walls
    nx, ny = 11.3, 8.3
    for i, ln in enumerate(["OPENING LOCATIONS (S-5 and S-6)",
                            "Numbers under each wall: centre of the rough opening,",
                            "measured from the OUTSIDE FRAMING CORNER (the outside",
                            "face of the wall framing, the plan origin):",
                            "  - south and north walls: from the west corner",
                            "  - east and west walls: from the south corner",
                            "The same numbers as the \"Centre at\" column on S-5.",
                            "The north and west walls are drawn from outside, so",
                            "their reference corner is at the right end.",
                            "On the east and west walls the corner is the outside",
                            "face of the long wall (dashed), 5-1/2 in. past the",
                            "end of the end wall's plates."]):
        sh.r.text(sh.X(nx), sh.Y(ny - i * 0.2), ln, size=9.5 if i == 0 else 8.5, weight="bold" if i == 0 else "normal", ha="left")
    sh.scalebar("SCALE 1/4\" = 1'-0\"")
    c = Wl.counts()
    sh.head("MEMBERS (four exterior walls)")
    sh.table(["Member", "Qty", "Stock"], [
        ("Layout studs @ 24\"", c["stud"], "2x6 precut 104-5/8"),
        ("King studs", c["king"], "2x6 precut 104-5/8"),
        ("Jack studs", c["jack"], "2x6, cut to 81\""),
        ("Corner + backer studs", c["corner"] + c["backer"], "2x6 precut 104-5/8"),
        ("3-ply posts (porch beams)", c["post"], "3 - 2x6 precut"),
        ("Cripples", c["cripple"], "2x6 offcuts"),
        ("Headers (2) 2x10 + foam", c["header"], "2x10"),
        ("Rough sills", c["sill"], "2x6"),
    ], widths=[2.0, 0.5, 1.9])
    sh.head("NOTES")
    sh.notes([
        "Opening locations (both S-5 and S-6): centre of the\nrough opening from the outside framing corner; N and S\nwalls from the west corner, E and W walls from the south.",
        "Studs on a 24 in. layout from the south-west corner;\nthe rafters at 16 in. bear on the double top plate\nbetween studs (IRC R602.3.2).",
        "Double top plate; splice joints 48 in. apart, the upper\nplate laps the corners. Single bottom plate, cut out\nat the door openings after the walls are stood.",
        "Every opening: (2) 2x10 header with 2 in. foam, kings\nand jacks per S-5. Window heads 6'-10-1/2\" above\nthe subfloor to line up with the doors.",
        "Blue: backer studs where an inside wall meets an\noutside wall (drywall nailing both sides).",
        "East wall corners: 3-ply 2x6 posts carry the east\nporch beams; strap the beam to the plates (LSTA36).",
        "7/16 OSB on the outside of every wall (S-4), nailed\nto every stud, plate, header and the rim.",
        "Chimney thimble (front wall): flat 2x6 header and sill\naround the 14-1/2 in. opening in the bay x 34'-0-3/4\"\nto 35'-11-1/4\", flat 2x6 blocks for the tee bracket and\nthe wall band (detail, lower right; model.py).",
        "Siding girts (layout, lower right): 1x4 PT, level,\n24 in. o.c. max. over the house wrap, kerfed on the back,\nscrewed into every stud; full rows at the window sill\nand head lines, 1x4 verticals at jambs and corners.\nR-panel trims: base trim over the drip flashing, outside\ncorners, J-trim at openings, metal head flashing over\neach, Z-flashing at the porch decks (A-2 note 2).",
    ])
    k = stud_compare()
    sh.head("2x4 OR 2x6 WALLS?")
    sh.table(["", "2x4 @ 16 in.", "2x6 @ 24 in. (drawn)"], [
        ("Studs (outside walls)", f"about {k['n16']}", f"{k['n24']}"),
        ("Insulation", "R-15 batts", "R-21 batts"),
        ("Whole-wall R (with studs)", "about R-11.6", "about R-17"),
        ("Lumber + batts, outside walls", f"about ${k['c4']:,.0f}", f"about ${k['c6']:,.0f}"),
        ("Energy saved per year", "", f"about {k['kwh']:,.0f} kWh (${k['dollars']:,.0f})"),
        ("Code (IRC zone 2)", "meets (R-13 needed)", "meets"),
    ], widths=[1.75, 1.15, 1.5], size=6.0)
    sh.t("Both are allowed for a 9 ft one-story bearing wall (IRC Table", 6.1)
    sh.t("R602.3(5)). 2x6 @ 24 costs about the same in wood, a few hundred", 6.1)
    sh.t("more in batts and jamb extensions, and gives deeper bays for", 6.1)
    sh.t("insulation, pipes and wiring. Owner's choice (2026-12-14): 2x6 @ 24.", 6.1)
    sh.save(out, "S-6_Exterior_Wall_Framing", pdf)
    return k


def main(out):
    os.makedirs(out, exist_ok=True)
    os.makedirs(os.path.join(out, "structure"), exist_ok=True)
    with PdfPages(os.path.join(out, "A-2_Exterior_Elevations_all.pdf")) as pdf:
        sheet_elevations(out, pdf)
    with PdfPages(os.path.join(out, "structure", "S-6_all.pdf")) as pdf:
        k = sheet_walls(os.path.join(out, "structure"), pdf)
    os.remove(os.path.join(out, "A-2_Exterior_Elevations_all.pdf"))
    os.remove(os.path.join(out, "structure", "S-6_all.pdf"))
    print("2x4 vs 2x6:", {a: round(b) for a, b in k.items()})


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "plans")
