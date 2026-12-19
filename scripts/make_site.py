"""A-0 Site Plan: the house on the lot (the cabin's spot), with the septic tank, sewer, water and electric service, equipment, drainage
and the separations that matter. Lot coordinates in feet: u along the road fence west to east, v north from the road fence.
Every separation in the table is measured from the geometry drawn on the sheet; the sewer and the outlets come from mep.py.

    .venv/bin/python scripts/make_site.py plans
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import matplotlib  # noqa: E402

matplotlib.use("Agg")
from matplotlib.backends.backend_pdf import PdfPages  # noqa: E402
from matplotlib.patches import Circle, Polygon, Wedge  # noqa: E402

import make_structure as MS  # noqa: E402
import make_walkthrough as W  # noqa: E402
import mep as E  # noqa: E402
import structure as S  # noqa: E402

SITE = W.SITE
OX, OY = E.SITE_ORIGIN
TANK_W, TANK_L = 5.0, 10.0          # existing tank footprint, ft (u x v), long axis north-south, inlet at the south end
FIELD = (150.0, 110.0, 200.0, 150.0)  # the cabin's guess at the drain field (u0, v0, u1, v1)
RED = "#c62828"

# the drainage swale, routed to stay 10 ft or more off the tank (the walkthrough uses the same route): west side as traced, then south of the tank between the house and the tank, then east
# north of the drain field to the low north-east corner
SWALE = [(46, 92), (48, 104), (48, 148), (54, 156), (70, 158), (104, 158), (118, 150), (124, 148), (140, 148), (150, 155),
         (200, 159), (228, 163)]

# trees traced on or past the fence or the frame (T1, T5, T8, T16): drawn just inside the fence, full size. T5 (north of the
# tank, across the fence) is drawn west of the tank, clear of the tank, the sewer and the swale.
TREE_MOVE = {0: (22.0, 161.5), 4: (40.0, 158.5), 7: (229.0, 151.5), 15: (229.0, 8.0)}


def H(x, y):
    """house inches -> lot feet"""
    return OX + x / 12.0, OY + y / 12.0


# ---------------------------------------------------------------------- plan geometry
def d_pt_seg(p, a, b):
    (px, py), (ax_, ay), (bx, by) = p, a, b
    dx, dy = bx - ax_, by - ay
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - ax_) * dx + (py - ay) * dy) / L2))
    return math.hypot(px - ax_ - t * dx, py - ay - t * dy)


def _cross(a, b, c, d_):
    def orient(p, q, r_):
        return (q[0] - p[0]) * (r_[1] - p[1]) - (q[1] - p[1]) * (r_[0] - p[0])
    o1, o2, o3, o4 = orient(a, b, c), orient(a, b, d_), orient(c, d_, a), orient(c, d_, b)
    return o1 * o2 < 0 and o3 * o4 < 0


def d_seg_seg(a, b, c, d_):
    if _cross(a, b, c, d_):
        return 0.0
    return min(d_pt_seg(a, c, d_), d_pt_seg(b, c, d_), d_pt_seg(c, a, b), d_pt_seg(d_, a, b))


def rect_edges(rc):
    u0, v0, u1, v1 = rc
    pts = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    return list(zip(pts, pts[1:] + pts[:1]))


def inside(p, rc):
    return rc[0] <= p[0] <= rc[2] and rc[1] <= p[1] <= rc[3]


def d_poly_poly(pa, pb):
    return min(d_seg_seg(a, b, c, d_) for a, b in zip(pa[:-1], pa[1:]) for c, d_ in zip(pb[:-1], pb[1:]))


def d_poly_rect(pl, rc):
    if any(inside(p, rc) for p in pl):
        return 0.0
    return min(d_seg_seg(a, b, c, d_) for a, b in zip(pl[:-1], pl[1:]) for c, d_ in rect_edges(rc))


def d_rect_rect(a, b):
    return math.hypot(max(b[0] - a[2], a[0] - b[2], 0.0), max(b[1] - a[3], a[1] - b[3], 0.0))


def plen(pl):
    return sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pl[:-1], pl[1:]))


def model_runs():
    """sewer and the drain outlets as mep.py models them"""
    pipes = E.build_plumbing()
    ducts = E.build_hvac()
    sewer = [p for p in pipes if p["sys"] == "SEWER"]
    runs = {}
    for p in pipes:
        if p["sys"] == "COND":
            runs.setdefault(p["desc"], []).append(p)
    outlets = []
    for desc, segs in runs.items():
        x, y = segs[-1]["p1"][:2]
        lab = "T&P" if "T&P" in desc else ("pan drain" if "pan drain" in desc else ("condensate" if "condensate" in desc else desc[:12]))
        outlets.append((x, y, lab))
    for p in ducts:
        if p["sys"] == "DRY" and p["p1"][1] > S.D:
            outlets.append((p["p1"][0], p["p1"][1], "dryer cap"))
    return sewer, outlets


def table(sh, cols, rows, widths, size=6.2, rowh=0.16):
    """like Sheet.table, with a colour per row: rows are (cells, colour)"""
    r = sh.r
    x0 = sh.TB0 + 0.22
    yy = sh.y
    xx = x0
    for c, w in zip(cols, widths):
        r.text(sh.X(xx), sh.Y(yy), c, size=size, weight="bold", ha="left")
        xx += w
    yy -= 0.05
    r.line([(sh.X(x0), sh.Y(yy)), (sh.X(x0 + sum(widths) - 0.05), sh.Y(yy))], c="#555", lw=0.5, z=9)
    yy -= rowh - 0.02
    for cells, col in rows:
        xx = x0
        nl = 1
        for c, w in zip(cells, widths):
            lines = str(c).split("\n")
            nl = max(nl, len(lines))
            for k, ln in enumerate(lines):
                r.text(sh.X(xx), sh.Y(yy - k * 0.13), ln, size=size, ha="left", c=col, weight="bold" if col == RED else "normal")
            xx += w
        yy -= rowh + (nl - 1) * 0.13
    sh.y = yy - 0.05


SCALE_FT = 20.0                     # 1" = 20'-0" (engineering scale): lot feet per paper inch
SWALE_C = "#6b7a1f"                 # swale: olive green-brown dash-dot with flow arrows (the water line is blue dashed)
SWALE_LS = (0, (9, 3, 2, 3))
LBL = 8.0                           # drawing labels, points (the sheet floor is 7 pt)


def ft_in_q(v):
    """inches to feet-inches to the quarter inch: 31.25 -> 2'-7-1/4\""""
    q = round(v * 4)
    f, rem = divmod(q, 48)
    i, fr = divmod(rem, 4)
    frs = {0: "", 1: "-1/4", 2: "-1/2", 3: "-3/4"}[fr]
    return f"{f}'-{i}{frs}\""


def dim_ft(sh, a, b, at, horiz, label, side=1, size=8.5):
    """a dimension string in lot feet, a..b along u (horiz) or v, at v (or u) = at; ticks and text sized on paper"""
    r = sh.r
    t = 0.06 * sh.scale                 # tick half-length
    if horiz:
        r.line([(a - t, at), (b + t, at)], c="#333", lw=0.5, z=8)
        for x in (a, b):
            r.line([(x, at - 1.6 * t), (x, at + 1.6 * t)], c="#333", lw=0.4, z=8)
            r.line([(x - t, at - t), (x + t, at + t)], c="#333", lw=1.0, z=8)
        r.text((a + b) / 2, at + side * 0.1 * sh.scale, label, size=size, va="bottom" if side > 0 else "top", z=9)
    else:
        r.line([(at, a - t), (at, b + t)], c="#333", lw=0.5, z=8)
        for y in (a, b):
            r.line([(at - 1.6 * t, y), (at + 1.6 * t, y)], c="#333", lw=0.4, z=8)
            r.line([(at - t, y - t), (at + t, y + t)], c="#333", lw=1.0, z=8)
        r.text(at - side * 0.1 * sh.scale, (a + b) / 2, label, size=size, rot=90, ha="center", va="bottom" if side > 0 else "top", z=9)


def leader_ft(sh, p0, p1, s, ha="left", size=LBL, c="#111"):
    r = sh.r
    r.line([p0, p1], c="#444", lw=0.45, z=8)
    sh.ax.add_patch(Circle(p0, 0.03 * sh.scale, fc="#444", ec="none", zorder=8))
    r.text(p1[0] + (0.05 if ha == "left" else -0.05) * sh.scale, p1[1], s, size=size, ha=ha, va="center", c=c, z=9)


def flow_arrows(sh, pts, every=40.0, c=SWALE_C):
    """filled arrowheads along a polyline, pointing downstream (the point order)"""
    s = 0.09 * sh.scale
    run = every / 2
    for a, b in zip(pts[:-1], pts[1:]):
        L_ = math.dist(a, b)
        ux, uy = (b[0] - a[0]) / L_, (b[1] - a[1]) / L_
        while run < L_:
            x, y = a[0] + ux * run, a[1] + uy * run
            sh.ax.add_patch(Polygon([(x + ux * s, y + uy * s), (x - ux * s - uy * s * 0.55, y - uy * s + ux * s * 0.55),
                                     (x - ux * s + uy * s * 0.55, y - uy * s - ux * s * 0.55)], closed=True, fc=c, ec=c, lw=0.3, zorder=5))
            run += every
        run -= L_


def north_arrow_paper(sh, px, py, true_deg=10.0):
    """north arrow about 0.9 in. tall with a bold N, and a thin true-north line"""
    r, X, Y, k = sh.r, sh.X, sh.Y, sh.scale
    x, y, s = X(px), Y(py), 0.45 * k
    sh.ax.add_patch(Polygon([(x, y + s), (x - s * 0.45, y - s * 0.6), (x, y - s * 0.25)], closed=True, fc="#222", ec="#222", lw=0.5, zorder=9))
    sh.ax.add_patch(Polygon([(x, y + s), (x + s * 0.45, y - s * 0.6), (x, y - s * 0.25)], closed=True, fc="white", ec="#222", lw=0.5, zorder=9))
    r.text(x, y + s + 0.18 * k, "N", size=14, weight="bold")
    a = math.radians(true_deg)
    r.line([(x, y - s * 0.25), (x - math.sin(a) * 1.25 * s, y - s * 0.25 + math.cos(a) * 1.25 * s)], c="#666", lw=0.6, ls=(0, (4, 2)), z=9)
    r.text(x - math.sin(a) * 1.25 * s - 0.08 * k, y - s * 0.25 + math.cos(a) * 1.25 * s, "TN", size=7.5, ha="right", c="#555")


def benchmark(sh, u, v):
    r = sh.r
    rad = 0.09 * sh.scale
    sh.ax.add_patch(Circle((u, v), rad, fc="white", ec="#111", lw=0.8, zorder=9))
    sh.ax.add_patch(Wedge((u, v), rad, 0, 90, fc="#111", ec="none", zorder=9))
    sh.ax.add_patch(Wedge((u, v), rad, 180, 270, fc="#111", ec="none", zorder=9))


def legend(sh, px=15.0, py=12.6):
    """line and symbol legend in the open area east of the lot (paper inches)"""
    r, X, Y, k = sh.r, sh.X, sh.Y, sh.scale
    r.text(X(px), Y(py), "LEGEND", size=9, weight="bold", ha="left")
    items = [
        ("line", dict(c="#6b5a3a", lw=1.0, ls=(0, (6, 3))), "fence / lot line"),
        ("line", dict(c="#1565c0", lw=1.2, ls=(0, (4, 2))), "water service (assumed)"),
        ("line", dict(c="#e65100", lw=1.2, ls=(0, (1, 2))), "underground power (assumed)"),
        ("line", dict(c="#2e7d32", lw=1.6), "4 in. sewer"),
        ("swale", None, "drainage swale, arrows = flow"),
        ("line", dict(c="#8a6d3b", lw=0.8, ls=(0, (2, 2))), "probable drain field"),
        ("tree", None, "tree (T-number)"),
        ("bm", None, "benchmark"),
    ]
    y = py - 0.32
    for kind, kw, lab in items:
        x0, x1 = X(px), X(px + 0.75)
        if kind == "line":
            r.line([(x0, Y(y)), (x1, Y(y))], z=9, **kw)
        elif kind == "swale":
            r.line([(x0, Y(y)), (x1, Y(y))], c=SWALE_C, lw=1.6, ls=SWALE_LS, z=9)
            flow_arrows(sh, [(x0, Y(y)), (x1, Y(y))], every=0.75 * k)
        elif kind == "tree":
            sh.ax.add_patch(Circle(((x0 + x1) / 2, Y(y)), 0.12 * k, fc="#cfe3c3", ec="#5a7d4a", lw=0.6, zorder=9))
        else:
            benchmark(sh, (x0 + x1) / 2, Y(y))
        r.text(X(px + 0.95), Y(y), lab, size=8, ha="left")
        y -= 0.3


def main(out):
    os.makedirs(out, exist_ok=True)
    # lot u = 0 at 2.6 in. from the sheet's left edge, the road fence (v = 0) 5.6 in. up: center = X0 + 9.4 in., Y0 + 9 in.
    sh = MS.Sheet("A-0", "Site Plan", scale=SCALE_FT, center=(-2.6 * SCALE_FT + 9.4 * SCALE_FT, -5.6 * SCALE_FT + 9.0 * SCALE_FT), min_pt=7.0)
    r, ax = sh.r, sh.ax
    lu, lv = SITE["lot"]
    LOT = (0.0, 0.0, lu, lv)
    fu0, fu1 = sh.X(0.4), sh.X(sh.TB0)          # drawing area inside the border, west of the title block
    # road (its true width, clipped to the drawing area), fences with the gate
    rv, rw = SITE["road"]["v"], SITE["road"]["width"]
    r.rect(fu0, rv - rw / 2, fu1, rv + rw / 2, fc="#d9d6cf", ec="none", lw=0.0, z=0.5)
    for vv in (rv - rw / 2, rv + rw / 2):
        r.line([(fu0, vv), (fu1, vv)], c="#999", lw=0.5, z=1)
    r.text(sh.X(16.8), rv, "COUNTY ROAD", size=9, weight="bold", c="#555")
    g0, g1 = SITE["gate"]                         # the gate: an opening in the road fence, u g0..g1 (as in the walkthrough)
    fence = dict(c="#6b5a3a", lw=1.0, ls=(0, (6, 3)), z=3)
    r.line([(0, 0), (g0, 0)], **fence)
    r.line([(g1, 0), (lu, 0), (lu, lv), (0, lv), (0, 0)], **fence)
    for gu in (g0, g1):
        ax.add_patch(Circle((gu, 0), 0.6, fc="#6b5a3a", ec="none", zorder=3))
    r.line([(g0, 0), (g0 + (g1 - g0) * math.cos(0.5), (g1 - g0) * math.sin(0.5))], c="#6b5a3a", lw=0.7, z=3)
    r.text((g0 + g1) / 2 + 1.0, -1.5, f"GATE ({g1 - g0:.0f} ft)", size=LBL, ha="center", va="top", z=6)
    r.text(-2.5, lv / 2, f"FENCE / LOT LINE (traced from aerial photos, {lu:.0f} x {lv:.0f} ft); get a survey for the true lines",
           size=7.5, rot=90, ha="center", va="bottom", c="#6b5a3a")
    # drive, spur, walk
    for key, w_, c in (("drive", 12.0, "#cbbd9e"), ("spur", 10.0, "#cbbd9e")):
        pts = SITE[key]
        for a, b in zip(pts[:-1], pts[1:]):
            r.line([a, b], c=c, lw=w_ * 72 / sh.scale / 1.8, z=2)
    W.front_walk()
    r.line(SITE["walk"], c="#bdbdbd", lw=6 * 72 / sh.scale / 1.8, z=2)
    r.text(104.5, 18, "GRAVEL DRIVE", size=LBL, rot=-76, c="#7a6a4a")
    # swale: its own style, arrows downstream
    r.line(SWALE, c=SWALE_C, lw=1.6, ls=SWALE_LS, z=4)
    flow_arrows(sh, SWALE)
    r.text(lu + 2.5, SWALE[-1][1] + 2, "SWALE: flows north, then east to\nthe low north-east corner", size=LBL, ha="left", va="center", c=SWALE_C)
    # trees
    for i, (kind, tu_, tv_, d_) in enumerate(SITE["trees"]):
        tu_, tv_ = TREE_MOVE.get(i, (tu_, tv_))
        if i in TREE_MOVE:
            assert d_ / 2 <= tu_ <= lu - d_ / 2 and d_ / 2 <= tv_ <= lv - d_ / 2, f"T{i + 1} still crosses the fence"
        ax.add_patch(Circle((tu_, tv_), d_ / 2, fc="#cfe3c3" if kind != "bare" else "none", ec="#5a7d4a", lw=0.6, zorder=3, alpha=0.8))
        r.text(tu_ + (2.5 if i == 2 else 0.0), tv_, f"T{i + 1}", size=7.5, c="#355a28")      # T3's label clear of the swale
    # kept house
    k = SITE["kept_house"]
    KEPT = (k["u0"], k["v0"], k["u1"], k["v1"])
    r.rect(*KEPT, fc="#e2e2e2", ec="#555", lw=0.8, z=4)
    r.text((k["u0"] + k["u1"]) / 2, (k["v0"] + k["v1"]) / 2, "EXISTING\nKEPT\nHOUSE", size=LBL, z=5)
    # house and porches
    hx0, hy0 = H(0, 0)
    hx1, hy1 = H(S.L, S.D)
    r.rect(hx0, hy0, hx1, hy1, fc="#f2e3d5", ec="#222", lw=1.2, z=5)
    ex0, ey0 = H(S.L, 0)
    ex1, ey1 = H(S.L + 144, S.D)
    r.rect(ex0, ey0, ex1, ey1, fc="#f6f1e6", ec="#444", lw=0.7, z=5)
    fx0, fy0 = H(S.FRONT[0], S.FRONT[1])
    fx1, fy1 = H(S.FRONT[2], 0)
    r.rect(fx0, fy0, fx1, fy1, fc="#f6f1e6", ec="#444", lw=0.7, z=5)
    BLDG = [(hx0, hy0, hx1, hy1), (ex0, ey0, ex1, ey1), (fx0, fy0, fx1, fy1)]      # house, east porch, front porch
    FF = ft_in_q(S.FF)
    r.text((hx0 + hx1) / 2, (hy0 + hy1) / 2 + 4, "HOUSE 56' x 32'\nstem wall + piers", size=9, weight="bold", z=6)
    r.text((hx0 + hx1) / 2, (hy0 + hy1) / 2 - 5, f"FF +{FF}\n(pad = 0'-0\")", size=LBL, z=6)
    r.text((ex0 + ex1) / 2, (ey0 + ey1) / 2, "EAST\nPORCH", size=7.5, z=6)
    r.text((fx0 + fx1) / 2, (fy0 + fy1) / 2, "FRONT PORCH", size=7, z=6)
    # septic tank and the (probable) field
    tu, tv = E.TANK_SITE
    TANK = (tu - TANK_W / 2, tv - TANK_L / 2, tu + TANK_W / 2, tv + TANK_L / 2)
    d_tank_line = min(TANK[0] - LOT[0], LOT[2] - TANK[2], TANK[1] - LOT[1], LOT[3] - TANK[3])
    r.rect(*TANK, fc="#c9c3b8", ec="#333", lw=0.8, z=5)
    ax.add_patch(Polygon([(FIELD[0], FIELD[1]), (FIELD[2], FIELD[1]), (FIELD[2], FIELD[3]), (FIELD[0], FIELD[3])], closed=True, fc="none",
                         ec="#8a6d3b", lw=0.8, ls=(0, (2, 2)), zorder=4))
    r.text(181, 117, "PROBABLE DRAIN FIELD\n(the cabin's guess: LOCATE\nBEFORE STAKING; no traffic)", size=LBL, c="#8a6d3b", z=6)
    # sewer, as modelled (mep.py SEWER): from the cleanout outside the north wall to the tank inlet (the model ends it at the
    # tank's centre line); drawn under the tank so it stops at the tank's south (inlet) end
    sewer, outlets = model_runs()
    sew = [H(*sewer[0]["p0"][:2])] + [H(*p["p1"][:2]) for p in sewer]
    sew_ln = sum(math.dist(p["p0"][:2], p["p1"][:2]) for p in sewer) / 12.0
    sew_drop = sewer[0]["p0"][2] - sewer[-1]["p1"][2]
    sew_slope = sew_drop / sew_ln
    crawl = [H(E.X_TURN, E.Y_MAIN), sew[0]]
    r.line(crawl, c="#2e7d32", lw=1.6, z=6)
    r.line(sew, c="#2e7d32", lw=1.6, z=4.5)
    ax.add_patch(Circle(sew[0], 0.8, fc="white", ec="#2e7d32", lw=0.8, zorder=7))
    sl = "1/4" if abs(sew_slope - 0.25) < 0.01 else f"{sew_slope:.2f}"
    # callouts for the crowded north strip, outside the north fence
    sm = ((sew[0][0] + sew[1][0]) / 2, (sew[0][1] + sew[1][1]) / 2)
    leader_ft(sh, sm, (150, 178), f"4\" SEWER {sew_ln:.1f} ft at {sl} in./ft (falls {sew_drop:.1f} in.)\nto the tank inlet; buried, two-way cleanout\nat the wall", c="#2e7d32")
    leader_ft(sh, (tu + 1, TANK[3]), (138, 192), "EXISTING SEPTIC TANK (owner marked;\npump, inspect, pothole the inlet)")
    # water service (source to be confirmed) and electric service (route per the utility)
    wx, wy = H(E.SERVICE_IN[0], E.SERVICE_IN[1])
    WATER = [(wx, wy), (hx0 - 8, wy), (hx0 - 8, hy0 - 20)]
    r.line(WATER, c="#1565c0", lw=1.2, ls=(0, (4, 2)), z=6)
    leader_ft(sh, (hx0 - 8, 100.0), (40.0, 100.0), "WATER SERVICE (assumed route;\nsource to confirm: road meter,\nwell or the kept house's line),\n12 in. deep", ha="right", c="#1565c0")
    mx, my = H(E.METER["x"], S.D)
    POWER = [(mx, my), (mx, my + 5), (hx0 - 12, my + 5), (hx0 - 12, hy0 - 30)]
    r.line(POWER, c="#e65100", lw=1.2, ls=(0, (1, 2)), z=6)
    ax.add_patch(Circle((mx, my + 0.6), 1.3, fc="#e65100", ec="#333", lw=0.5, zorder=7))
    leader_ft(sh, (mx, my + 1.5), (88, 194), "METER-MAIN (E-2)", ha="right", c="#e65100")
    r.text(hx0 - 12, hy0 - 37, "UNDERGROUND POWER\nLATERAL (assumed up the\nwest side: confirm with\nthe utility)", size=LBL, c="#e65100", z=6)
    # equipment and outlets on the north side
    hp = E.HP_PAD
    hpx0, hpy0 = H(hp[0], hp[1])
    hpx1, hpy1 = H(hp[3], hp[4])
    r.rect(hpx0, hpy0, hpx1, hpy1, fc="#cfd8dc", ec="#333", lw=0.6, z=6)
    leader_ft(sh, ((hpx0 + hpx1) / 2, hpy1), (112, 206), "HEAT PUMP on its pad")
    for (x_, y_, lab) in outlets:
        u_, v_ = H(x_, S.D)
        ax.add_patch(Circle((u_, v_ + 0.8), 0.5, fc="#555", ec="none", zorder=7))
    ou = [H(x_, 0)[0] for x_, _, _ in outlets]
    leader_ft(sh, ((min(ou) + max(ou)) / 2, my + 1.4), (66, 180), "DRAIN OUTLETS (T&P, pan,\ncondensate) and dryer cap;\nsplash blocks", ha="right")
    # chimney
    cu, cv = H(S.STOVE_X, S.CHIM_Y)
    ax.add_patch(Circle((cu, cv), 0.7, fc="#333", ec="none", zorder=7))
    r.text(cu - 1.5, cv - 2.5, "CHIMNEY", size=7, ha="right", z=6)
    # benchmark, by the gate
    BM = (114.0, 12.0)
    benchmark(sh, *BM)
    r.text(BM[0] + 2.5, BM[1] + 0.5, "BM: benchmark set by owner (iron rod);\nelevation to be recorded: ______", size=LBL, ha="left", va="center")

    # dimension strings: house to the fences (framing corners, lot feet)
    dim_ft(sh, 0, hx0, hy1 - 5, True, f"{hx0:.0f}'-0\"")
    dim_ft(sh, hy1, lv, hx0 + 6, False, f"{lv - hy1:.0f}'-0\"", side=-1)
    dim_ft(sh, 0, hy0, hx0 + 8, False, f"{hy0:.0f}'-0\" to the house", side=-1)
    dim_ft(sh, fy0, hy0, hx0 + 8, False, "", side=-1)
    dim_ft(sh, rv + rw / 2, 0, hx0 + 8, False, f"{-(rv + rw / 2):.0f}'", side=-1)
    dim_ft(sh, ex1, lu, 103, True, f"{lu - ex1:.0f}'-0\" porch to east fence")

    # ------------------------------------------------------------------ separations, all measured from the geometry above
    d_tank_bldg = min(d_rect_rect(TANK, b) for b in BLDG)
    d_w_sewer = d_poly_poly(WATER, crawl + sew[1:])
    d_w_tank = d_poly_rect(WATER, TANK)
    d_w_field = d_poly_rect(WATER, FIELD)
    d_w_power = d_poly_poly(WATER, POWER[1:])
    d_swale_tank = d_poly_rect(SWALE, TANK)
    d_kept = min(d_rect_rect(KEPT, b) for b in BLDG)
    d_west, d_back = hx0, lv - ey1

    def row(label, val, need, ok, fail_note=""):
        return ((label, f"{val:.0f}" if isinstance(val, float) else val, need if ok else need + fail_note), "#111" if ok else RED)

    sh.head("SEPARATIONS (measured on this plan)")
    sh.t("Source: TCEQ 30 TAC 285.91, Table X (\"Table X\" is the", 7, c="#444", dy=0.15)
    sh.t("rule's own table number, not a placeholder)", 7, c="#444", dy=0.2)
    rows = [
        row("Septic tank to the house or a porch", d_tank_bldg, "5 (Table X)", d_tank_bldg >= 5),
        row("Septic tank to the lot line (existing\ntank, already in place: no change)", d_tank_line, "existing", True),
        row("Water line to the sewer (and the\ncrawl drain where it leaves)", d_w_sewer, "5 (IRC P2906.4);\nconfirm Table X", d_w_sewer >= 5),
        row("Water line to the septic tank", d_w_tank, "10 (Table X)", d_w_tank >= 10),
        row("Water line to the drain field", d_w_field, "10 (Table X)", d_w_field >= 10),
        row("Water to power trench (west side)", d_w_power, "1 (note 6)", d_w_power >= 1),
        row("Swale to the septic tank", d_swale_tank, "10 (note 5)", d_swale_tank >= 9.95),
        row("House to the kept house", d_kept, "no fire separation", d_kept >= 10),
        row("House to the west / back fence", f"{d_west:.0f} / {d_back:.0f}", "county setbacks:\nverify (note 3)", True),
        row("House to the road fence", f"{hy0:.0f}", "county setbacks:\nverify (note 3)", True),
    ]
    table(sh, ["", "ft", "needed"], rows, widths=[2.6, 0.45, 1.35], size=7, rowh=0.17)
    sh.head("NOTES")
    sh.notes([
        "This house takes the cabin's spot on the lot (4 ft east):\nit is an alternative to the cabin, not a second building.",
        f"Datum and finished floor: 0'-0\" = the finished building\npad (level under the house and the porches);\nFF (top of subfloor) = +{ft_in_q(S.FF)} ({S.FF:g} in.). Set the pad,\npier and FF heights from benchmark BM (set by the owner\nbefore staking; record its elevation). See S-1 note 7.",
        "Setbacks: verify the county's (and any deed or easement)\nsetbacks before staking. Dimensions here are from the\nhouse framing corners to the fences as traced, not a survey.",
        "Grades: the lot falls about 1.9% to the north-east (about\n14 in. across the house, from the cabin's site notes). Get\nspot grades or a topo before staking. The pad's shoulders\nfall 6 in. in the first 10 ft from the stem walls (R401.3)\ntoward the swale; beside the porches level 2 ft past their\nedges (over the post footings), then 5 in. in 3 ft, a swale, so the decks stay\n30 in. or less over grade (no guards); step landing pads\ntops +2 in. (F-5 profile). North of the house the swale\nruns 4 ft out: the shoulder falls 6 in. to its bottom in\nthose 4 ft, and where it crosses the sewer it is kept\nshallow and lined with stone (12 in. cover kept).",
        "Septic: pump and inspect the tank, get its permit file,\npothole the inlet (the sewer arrives about 20 in. down),\nlocate the drain field and fence it during construction;\npermit the system for the new 3-bedroom house (TCEQ 285).\nKeep the swale 10 ft off the tank (routed south of it here).",
        "Water and power: confirm both sources and the meter\nlocation with the utility; both trenches assumed up the west\nside, 12 in. apart or more, sleeved under the drive.",
        "Roof water: gutters both eaves; the north downspouts go\nto the west end or the swale, 10 ft or more from the tank\nand the sewer trench.",
        "Call 811 before digging; private lines (the kept house's\nwater and power) are not located by 811.",
        f"Trees T1-T{len(SITE['trees'])} as traced from the aerial photos; protect\nthe ones within 20 ft of the work. T1, T5, T8 and T16 stand\non or past the fence: drawn just inside it here.",
    ])
    # scale bar (1" = 20'-0") and north arrow
    sx, sy = sh.X(1.0), sh.Y(0.95)
    for i in range(4):
        r.rect(sx + i * 20, sy, sx + (i + 1) * 20, sy + 0.08 * sh.scale, fc="#222" if i % 2 == 0 else "white", ec="#222", lw=0.5, z=9)
    for i in range(5):
        r.text(sx + i * 20, sy + 0.22 * sh.scale, f"{i * 20}'", size=7.5)
    r.text(sx, sy - 0.2 * sh.scale, "SCALE 1\" = 20'-0\" (engineering scale; lot dimensions in feet)", size=8, ha="left")
    north_arrow_paper(sh, 17.9, 16.2)
    r.text(sh.X(17.3), sh.Y(15.45), "plan north; true north (TN) is 10 degrees\nto the left (the front faces 190 degrees)", size=7.5, ha="right")
    legend(sh)
    with PdfPages(os.path.join(out, "A-0_Site_Plan_book.pdf")) as pdf:
        sh.save(out, "A-0_Site_Plan", pdf)
    os.remove(os.path.join(out, "A-0_Site_Plan_book.pdf"))
    print("separations: tank-bldg %.1f, tank-line %.1f, water-sewer %.1f, water-tank %.1f, water-field %.1f, water-power %.1f, "
          "swale-tank %.1f, kept %.1f; sewer %.2f ft, %.3f in/ft" % (d_tank_bldg, d_tank_line, d_w_sewer, d_w_tank, d_w_field, d_w_power,
                                                                   d_swale_tank, d_kept, sew_ln, sew_slope))
    print("wrote", os.path.join(out, "A-0_Site_Plan.pdf"))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "plans"))
