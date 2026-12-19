"""Draw the structural sheets for Option C from scripts/structure.py.

    .venv/bin/python scripts/make_structure.py plans/structure
writes S-1 .. S-5 and the foundation sheets F-1 .. F-5 (make_foundation.py) as PDF + PNG, and Structure_Option_C.pdf (all sheets)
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

import drafting as d  # noqa: E402
import options  # noqa: E402
import structure as S  # noqa: E402

DATE = d.ISSUE_DATE
PLAN = options.plan_C()
PT = "#d8e4cf"        # pressure-treated wood fill
WOOD = "#f2e2c4"
CONC = "#d9d9d9"
STEEL = "#8a8a8a"
INS = "#f6d9e6"


def fi(v):
    return d.ft_in(v)


# ====================================================================== sheet frame
class Sheet:
    TB0 = 18.9

    def __init__(self, sheet_id, title, scale=64.0, center=(408, 150), min_pt=0.0):
        self.fig = plt.figure(figsize=(24, 18))
        self.ax = self.fig.add_axes([0, 0, 1, 1])
        self.scale = scale
        cx, cy = center
        self.X0 = cx - 9.4 * scale
        self.Y0 = cy - 9.0 * scale
        self.ax.set_xlim(self.X0, self.X0 + 24 * scale)
        self.ax.set_ylim(self.Y0, self.Y0 + 18 * scale)
        self.ax.set_aspect("equal")
        self.ax.axis("off")
        self.r = d.R(self.ax, PLAN)
        self.r.min_pt = min_pt          # sheets drawn to the 3/32 in. text rule pass about 7 or more
        self.id, self.title = sheet_id, title
        self.y = 17.05
        self._frame()

    def X(self, xin):
        return self.X0 + xin * self.scale

    def Y(self, yin):
        return self.Y0 + yin * self.scale

    def _frame(self):
        r = self.r
        r.rect(self.X(0.4), self.Y(0.4), self.X(23.6), self.Y(17.6), ec="#222", lw=1.2, z=1)
        r.line([(self.X(self.TB0), self.Y(0.4)), (self.X(self.TB0), self.Y(17.6))], c="#222", lw=1.0, z=1)
        d.title_block(r, self.X, self.Y, self.id, self.title,
                      "Option C  |  56' x 32', CMU stem wall  |  9 ft walls  |  6/12 rafters", self.TB0)
        self.t("SINGLE-STORY COUNTRY HOME", 11.5, "bold", dy=0.32)
        self.t(self.title.upper(), 13, "bold", dy=0.3)

    def t(self, s, size=7.0, weight="normal", c="#111", dy=0.17, indent=0.0):
        self.r.text(self.X(self.TB0 + 0.22 + indent), self.Y(self.y), s, size=size, weight=weight, ha="left", c=c)
        self.y -= dy

    def head(self, s):
        self.y -= 0.12
        self.t(s, 8.5, "bold", dy=0.2)

    def notes(self, items, size=6.2, start=1):
        for i, n in enumerate(items):
            first = True
            for ln in n.split("\n"):
                self.r.text(self.X(self.TB0 + 0.22 + (0 if first else 0.17)), self.Y(self.y),
                            (f"{i + start}. " if first else "") + ln, size=size, ha="left")
                first = False
                self.y -= 0.14
            self.y -= 0.045

    def table(self, cols, rows, x0=None, size=6.2, widths=None, y=None, header=True, rowh=0.16):
        """cols: header labels; widths in paper inches; drawn at the current y in the title block unless x0/y given"""
        r = self.r
        x0 = self.TB0 + 0.22 if x0 is None else x0
        yy = self.y if y is None else y
        widths = widths or [4.4 / len(cols)] * len(cols)
        if header:
            xx = x0
            for c, w in zip(cols, widths):
                r.text(self.X(xx), self.Y(yy), c, size=size, weight="bold", ha="left")
                xx += w
            yy -= 0.05
            r.line([(self.X(x0), self.Y(yy)), (self.X(x0 + sum(widths) - 0.05), self.Y(yy))], c="#555", lw=0.5, z=9)
            yy -= rowh - 0.02
        for row in rows:
            xx = x0
            nl = 1
            for c, w in zip(row, widths):
                lines = str(c).split("\n")
                nl = max(nl, len(lines))
                for k, ln in enumerate(lines):
                    r.text(self.X(xx), self.Y(yy - k * 0.13), ln, size=size, ha="left")
                xx += w
            yy -= rowh + (nl - 1) * 0.13
        if y is None:
            self.y = yy - 0.05
        return yy

    def north(self, x=17.9, y=16.5):
        d.north_arrow(self.r, self.X(x), self.Y(y), 1.0 * self.scale / 48)

    def scalebar(self, label):
        r = self.r
        sx, sy = self.X(0.9), self.Y(0.85)
        for i in range(4):
            r.rect(sx + i * 48, sy, sx + (i + 1) * 48, sy + 0.07 * self.scale, fc="#222" if i % 2 == 0 else "white",
                   ec="#222", lw=0.5, z=9)
        for i, lab in enumerate(["0", "4'", "8'", "12'", "16'"]):
            r.text(sx + i * 48, sy + 0.2 * self.scale, lab, size=6)
        r.text(sx, sy - 0.16 * self.scale, label, size=6.5, ha="left")

    def save(self, out, name, pdf):
        self.fig.savefig(os.path.join(out, name + ".pdf"))
        self.fig.savefig(os.path.join(out, name + ".png"), dpi=100)
        pdf.savefig(self.fig)
        plt.close(self.fig)


def outline(r, faint=True, porches=True):
    c = "#9a9a9a" if faint else "#222"
    r.rect(0, 0, S.L, S.D, ec=c, lw=0.8, z=2)
    if porches:
        for (x0, y0, x1, y1) in (S.PORCH_E, S.FRONT):
            r.rect(x0, y0, x1, y1, ec="#9a9a9a", lw=0.6, ls=(0, (6, 3)), z=2)


def walls_faint(r):
    for (x0, y0, x1, y1) in PLAN.walls:
        r.rect(x0, y0, x1, y1, fc="#ececec", ec="#cfcfcf", lw=0.3, z=1.5)
    for (x0, y0, x1, y1) in [(0, 0, S.L, 6.5), (0, S.D - 6.5, S.L, S.D), (0, 0, 6.5, S.D), (S.L - 6.5, 0, S.L, S.D)]:
        r.rect(x0, y0, x1, y1, fc="#e2e2e2", ec="#cfcfcf", lw=0.3, z=1.5)


def dim_chain_h(r, xs, y, labels=None, size=7.0):
    for x in xs:
        r.line([(x, y - 6), (x, y + 6)], c="#333", lw=0.4, z=4)
        r.line([(x - 4, y - 4), (x + 4, y + 4)], c="#333", lw=0.9, z=4)
    r.line([(xs[0] - 8, y), (xs[-1] + 8, y)], c="#333", lw=0.5, z=4)
    for i, (a, b) in enumerate(zip(xs[:-1], xs[1:])):
        r.text((a + b) / 2, y + 6, labels[i] if labels else fi(b - a), size=size, va="bottom")


def dim_chain_v(r, ys, x, labels=None, size=7.0):
    for y in ys:
        r.line([(x - 6, y), (x + 6, y)], c="#333", lw=0.4, z=4)
        r.line([(x - 4, y - 4), (x + 4, y + 4)], c="#333", lw=0.9, z=4)
    r.line([(x, ys[0] - 8), (x, ys[-1] + 8)], c="#333", lw=0.5, z=4)
    for i, (a, b) in enumerate(zip(ys[:-1], ys[1:])):
        r.text(x - 6, (a + b) / 2, labels[i] if labels else fi(b - a), size=size, rot=90, va="bottom")


def leader(r, x0, y0, x1, y1, s, size=6.3, ha="left", z=9):
    r.line([(x0, y0), (x1, y1)], c="#333", lw=0.45, z=z)
    r.ax.add_patch(Circle((x0, y0), 1.2 * r.lwm, fc="#333", ec="#333", zorder=z))
    r.text(x1 + (3 if ha == "left" else -3), y1, s, size=size, ha=ha, va="center", z=z)


def fi8(v):
    """feet-inches to the nearest 1/8 in., e.g. 113.25 -> 9'-5-1/4\""""
    from fractions import Fraction
    v = round(v * 8) / 8
    f = int(v // 12)
    i = v - f * 12
    whole = int(i)
    frac = Fraction(i - whole).limit_denominator(8)
    return f"{f}'-{whole}" + (f"-{frac.numerator}/{frac.denominator}" if frac else "") + '"'


def chain_h(r, xs, y, labels, size=7.0, ext_from=None):
    """horizontal dimension chain; labels[i] None = no label; ext_from: {x: y the extension line starts at}"""
    for x in xs:
        if ext_from and x in ext_from:
            r.line([(x, ext_from[x]), (x, y - 3 if ext_from[x] < y else y + 3)], c="#666", lw=0.35, ls=(0, (3, 2)), z=4)
        r.line([(x, y - 5), (x, y + 5)], c="#333", lw=0.4, z=4)
        r.line([(x - 3.5, y - 3.5), (x + 3.5, y + 3.5)], c="#333", lw=0.9, z=4)
    r.line([(xs[0] - 6, y), (xs[-1] + 6, y)], c="#333", lw=0.5, z=4)
    for a, b, lab in zip(xs[:-1], xs[1:], labels):
        if lab:
            r.text((a + b) / 2, y + 5, lab, size=size, va="bottom")


def chain_v(r, ys, x, labels, size=7.0, ext_from=None):
    """vertical dimension chain, labels read from the right (rotated 90, left of the line)"""
    for y in ys:
        if ext_from and y in ext_from:
            r.line([(ext_from[y], y), (x - 3 if ext_from[y] < x else x + 3, y)], c="#666", lw=0.35, ls=(0, (3, 2)), z=4)
        r.line([(x - 5, y), (x + 5, y)], c="#333", lw=0.4, z=4)
        r.line([(x - 3.5, y - 3.5), (x + 3.5, y + 3.5)], c="#333", lw=0.9, z=4)
    r.line([(x, ys[0] - 6), (x, ys[-1] + 6)], c="#333", lw=0.5, z=4)
    for a, b, lab in zip(ys[:-1], ys[1:], labels):
        if lab:
            r.text(x - 5, (a + b) / 2, lab, size=size, rot=90, va="bottom")


def porch_piers(fts):
    """the 18 porch piers, from structure.footings(): {'FP': {y: [x..]}, 'EP': {x: [y..]}}"""
    out = {"FP": {}, "EP": {}}
    for f in fts:
        if f["kind"] == "house":
            continue
        if f["line"] == "FP":
            out["FP"].setdefault(f["y"], []).append(f["x"])
        else:
            out["EP"].setdefault(f["x"], []).append(f["y"])
    for k in out:
        for c in out[k]:
            out[k][c].sort()
    return out


def porch_pier_dims(r, fts):
    """S-1: every porch pier centre dimensioned from the outside framing lines (x from the west corner for the front porch,
    from the house's east framing line for the east porch; y from the south framing line)"""
    pp = porch_piers(fts)
    B = {(f["x"], f["y"]): f["B"] for f in fts}
    fp_rows = sorted(pp["FP"], reverse=True)               # -20 (back row), -93 (front row)
    for (yr, yc) in zip(fp_rows, (-75.0, -135.0)):
        xs = pp["FP"][yr]
        chain_h(r, [0.0] + xs, yc, [fi8(b - a) for a, b in zip([0.0] + xs, xs)],
                ext_from={x: yr - B[(x, yr)] / 2 for x in xs})
        r.text(-12, yc, f"{'BACK' if yr == fp_rows[0] else 'FRONT'} ROW, CL {fi8(-yr)} S. of the\nsouth framing line: piers from the\nWEST framing corner (x 0)",
               size=7, ha="right", va="center")
    # rows from the south framing line, at x 420 (just west of the front porch's first pier)
    ys = sorted(fp_rows) + [0.0]
    chain_v(r, ys, 420.0, [fi8(ys[1] - ys[0]), None])
    r.text(416, -22, fi8(-ys[1]), size=7, ha="right", va="top")
    # east porch: columns from the house's east framing line, rows from the south framing line
    cols = sorted(pp["EP"])
    xs = [S.L] + cols + [S.L + 144.0]
    chain_h(r, xs, -45.0, [fi8(xs[1] - xs[0]), fi8(xs[2] - xs[1]), None])
    r.text(xs[-1] + 9, -45.0, inch(xs[-1] - xs[-2]), size=7, ha="left", va="center")
    r.text(S.L + 72, -53.0, "EAST PORCH COLUMNS from the east framing line", size=7, ha="center", va="top")
    for (xc, xd) in zip(cols, (765.0, 868.0)):
        ys = [0.0] + pp["EP"][xc] + [S.D]
        labs = [fi8(b - a) if b - a > 12 else None for a, b in zip(ys[:-1], ys[1:])]
        chain_v(r, ys, xd, labs, ext_from={y: xc + B[(xc, y)] / 2 for y in ys[1:-1]})
        r.text(xd + 2, -13, inch(ys[1] - ys[0]), size=7, ha="center", va="top")
        r.text(xd + 2, S.D + 13, inch(ys[-1] - ys[-2]), size=7, ha="center", va="bottom")


def frac16(v):
    """inches to the nearest 1/16, e.g. 2.6875 -> 2-11/16\", 0.3125 -> 5/16\""""
    from fractions import Fraction
    q = Fraction(round(v * 16), 16)
    w, fr = int(q), q - int(q)
    return (f"{w}-" if w and fr else (f"{w}" if w else "")) + (f"{fr.numerator}/{fr.denominator}" if fr else "") + '"'


def inch(v):
    """short inch label for small dimensions: 6 -> 6", 2.75 -> 2-3/4"; 12 in. and over in feet-inches"""
    return fi8(v) if v >= 12 else fi8(v)[3:]


def saddle_detail(sh):
    """S-1 detail 2 above the plan: the girder saddle (inside widths per the build book)."""
    r = sh.r
    yt = sh.Y(17.35)

    def title(x, n, t):
        r.text(x, yt, f"{n}  {t}", size=8.5, weight="bold", ha="left", va="top")

    def lab(x0, y0, x1, y1, s):
        r.line([(x0, y0), (x1 - 4, y1), (x1 - 2, y1)], c="#333", lw=0.4, z=10)
        r.ax.add_patch(Circle((x0, y0), 1.0, fc="#333", ec="#333", zorder=10))
        r.text(x1, y1, s, size=7, ha="left", va="center", z=10)

    # girder saddle, 1" = 1'-0"
    f4 = 64.0 / 12.0
    ox4, oz4 = sh.X(1.6), sh.Y(15.0) - 7 * f4
    T = lambda v, z: (ox4 + v * f4, oz4 + z * f4)

    def tr4(v0, z0, v1, z1, **kw):
        a, b = T(v0, z0)
        c, e = T(v1, z1)
        r.rect(a, b, c, e, **kw)
    title(sh.X(0.9), 2, "GIRDER SADDLE (1\" = 1'-0\")")
    tr4(-6, 7, 6, 11.5, fc=CONC, ec="#222", lw=0.7, z=5)
    tr4(-5.5, 11.5, 5.5, 11.8125, fc="#7d7d7d", ec="#555", lw=0.3, z=6)
    w = 4.875
    tr4(-w / 2 - 0.1875, 11.8125, w / 2 + 0.1875, 12.0, fc=STEEL, ec="#333", lw=0.4, z=7)
    for sg in (-1, 1):
        tr4(sg * w / 2, 12.0, sg * (w / 2 + 0.1875), 16.0, fc=STEEL, ec="#333", lw=0.4, z=7)
    for k in range(3):
        v0 = -2.34 + k * 1.5625
        tr4(v0, 12.0, v0 + 1.5625, 12.0 + S.GIR_D, fc=PT, ec="#4a6b3a", lw=0.5, z=6.8)
    for sg in (-1, 1):
        tr4(sg * 2.34, 12.6, sg * w / 2, 15.6, fc="#c9a26b", ec="#555", lw=0.3, z=7.2)                      # shims
    r.line([T(-w / 2 - 1.0, 14), T(w / 2 + 1.0, 14)], c="#222", lw=1.3, z=8)                             # bolt
    za = 24.2
    for sg in (-1, 1):
        r.line([T(sg * w / 2, 16.2), T(sg * w / 2, za + 0.6)], c="#666", lw=0.35, z=9)
        r.line([T(sg * w / 2 - 0.5, za - 0.5), T(sg * w / 2 + 0.5, za + 0.5)], c="#333", lw=0.8, z=9)
    r.line([T(-w / 2 - 0.8, za), T(w / 2 + 0.8, za)], c="#333", lw=0.5, z=9)
    r.text(*T(0, za + 0.5), "4-7/8\"", size=7, va="bottom")
    lx4 = T(8, 0)[0]
    lab(*T(-0.8, 20), lx4, T(0, 25.5)[1], "(3) 2x12 PT girder: wet plies 1-9/16 to 1-5/8 in.")
    lab(*T(2.5, 15.2), lx4, T(0, 23.4)[1], "HDG shims to fill, both sides")
    lab(*T(w / 2 + 0.9, 14), lx4, T(0, 21.3)[1], "2 - 1/2 in. HDG through-bolts")
    lab(*T(w / 2 + 0.1, 15.5), lx4, T(0, 18.4)[1], "3/16 HDG saddle, 4-7/8 in. inside (3-ply girders);\n3-1/4 in. inside for the (2) 2x10 porch girders")
    lab(*T(4.6, 11.65), lx4, T(0, 14.2)[1], f"non-shrink grout, saddle set to the laser: seat\nEL +{S.Z_PIER:.1f} in. house, +{S.Z_PPIER:.1f} in. porch (from the benchmark)")
    lab(*T(4, 9), lx4, T(0, 10.3)[1], f"{S.PIER_D:g} in. pier column, poured 1/2 in. low")


# ====================================================================== S-1 foundation
def sheet_foundation(out, pdf):
    import make_foundation as MF
    import model as MD
    import mep as E
    sh = Sheet("S-1", "Foundation Plan", scale=64.0, center=(380, 150), min_pt=7.0)
    r = sh.r
    fts = S.footings()
    outline(r)
    fo, fin, bk = S.STEM_F_OUT, S.STEM_F_IN, S.BLK
    # continuous wall footing (dashed edges: below the block), the drain step and the two combined corner footings
    MF.band(r, fo, fin, "#e6e6e6", z=2.4)
    for off in (fo, fin):
        MF.ring(r, off, ec="#555", lw=0.55, ls=(0, (4, 3)), z=2.6)
    for (x0, y0, x1, y1) in MF.corner_footings():
        r.rect(x0, y0, x1, y1, fc="#e6e6e6", ec="#555", lw=0.55, ls=(0, (4, 3)), z=2.45)
        r.rect(x0, y0, x1, y1, fc="none", ec="none", lw=0, z=2.46)
    sa, sb = S.SEWER_STEP
    r.rect(sa, S.D - fin, sb, S.D - fo, fc="#b5b5b5", ec="#333", lw=0.6, ls=(0, (4, 3)), z=2.7)
    for off in (fo + 3.0, fin - 3.0):                                    # (2) #4 continuous
        MF.ring(r, off, ec="#b03a2e", lw=0.6, ls=(0, (10, 2, 2, 2)), z=2.8)
    # 8 in. CMU stem wall, outside face on the framing line
    MF.band(r, 0.0, bk, "#9a9a9a", ec="none", z=3.0)
    MF.ring(r, 0.0, ec="#222", lw=0.7, z=3.1)
    MF.ring(r, bk, ec="#222", lw=0.7, z=3.1)
    for (x, y) in MF.dowels():                                           # grouted dowel cells
        r.rect(x - 2.6, y - 2.6, x + 2.6, y + 2.6, fc="#111", ec="#111", lw=0.2, z=3.3)
    for (side, c) in MD.SKIRT_VENTS:                                     # the same vents and doors as the model and A-2
        if side in "SN":
            yy = 0.0 if side == "S" else S.D - bk
            r.rect(c - 8, yy, c + 8, yy + bk, fc="white", ec="#333", lw=0.6, z=3.4)
            r.text(c, -14 if side == "S" else S.D + 14, "V", size=8, weight="bold")
        else:
            xx = 0.0 if side == "W" else S.L - bk
            r.rect(xx, c - 8, xx + bk, c + 8, fc="white", ec="#333", lw=0.6, z=3.4)
            r.text(-14 if side == "W" else S.L + 14, c, "V", size=8, weight="bold")
    for (ya, yb) in MD.CRAWL_DOORS:
        r.rect(0.0, ya, bk, yb, fc="white", ec="#111", lw=1.0, z=3.4)
        r.line([(-3, ya), (-3, yb)], c="#111", lw=1.4, z=3.5)
    # sleeves laid in with the block (north wall, and the two cleanout extensions in the west and south walls), tagged S1..
    slv = MF.sleeves()
    k_n = 0
    for i, (nm, sz, u, z, rr, side) in enumerate(slv):
        w_ = max(rr, 1.5)
        if side == "N":
            r.rect(u - w_, S.D - bk - 2, u + w_, S.D + 2, fc="#2a6fb0", ec="#123", lw=0.4, z=3.6)
            ty = S.D + 26 + (12 if k_n % 2 else 0)
            k_n += 1
            r.line([(u, S.D + 2), (u, ty - 5)], c="#2a6fb0", lw=0.5, z=3.6)
            r.text(u, ty, f"S{i + 1}", size=7, weight="bold", c="#1f4e8a")
        elif side == "S":
            r.rect(u - w_, -2, u + w_, bk + 2, fc="#2a6fb0", ec="#123", lw=0.4, z=3.6)
            r.line([(u, -2), (u, -21)], c="#2a6fb0", lw=0.5, z=3.6)
            r.text(u, -27, f"S{i + 1}", size=7, weight="bold", c="#1f4e8a")
        else:
            xw = 0.0 if side == "W" else S.L - bk
            r.rect(xw - 2, u - w_, xw + bk + 2, u + w_, fc="#2a6fb0", ec="#123", lw=0.4, z=3.6)
            xt = -26 if side == "W" else S.L + 26
            r.line([(xw - 2 if side == "W" else xw + bk + 2, u), (xt + (8 if side == "W" else -8), u)], c="#2a6fb0", lw=0.5, z=3.6)
            r.text(xt, u, f"S{i + 1}", size=7, weight="bold", c="#1f4e8a")
    # grounding electrode: a #4 bar tied to the footing bars under the meter
    gx = E.METER["x"]
    r.ax.add_patch(Circle((gx + 14, S.D - S.STEM_WC), 3.2, fc="#b03a2e", ec="#222", lw=0.5, zorder=8))
    leader(r, gx + 14, S.D - S.STEM_WC, 250, 340, f"GROUNDING ELECTRODE (E-2): a #4 bar tied to the\nfooting bars stubs up inside the wall beside the\nmeter at x {fi(gx)} (concrete-encased, NEC 250.52(A)(3))", size=7.5)

    # inside girders G2, G3 (they stop 1/2 in. short of the block) and the porch girders
    for gi, y in enumerate(S.GIRDER_LINES):
        if gi in (0, 3):
            continue
        r.rect(bk + 0.5, y - 2.25, S.L - bk - 0.5, y + 2.25, fc=PT, ec="#4a6b3a", lw=0.6, z=5)
        r.text(-34, y, S.GIRDER_NAMES[gi], size=9, weight="bold")
    for g_ in S.EXTRA_GIRDERS:                  # rafter study: G2A under the hall's north wall and the beam's west post
        r.rect(g_["x0"], g_["y"] - 2.25, g_["x1"], g_["y"] + 2.25, fc=PT, ec="#4a6b3a", lw=0.6, z=5)
        r.text(g_["x0"] - 16, g_["y"] + 9, g_["name"], size=9, weight="bold")
    g2a = S.EXTRA_GIRDERS[0]
    leader(r, g2a["x0"] + 40, g2a["y"] + 2, 22, 330, f"G2A (rafter study): {S.GIRDER.split(' (')[0]},\n{fi(g2a['x1'] - g2a['x0'])} on {len(g2a['xs'])} piers; carries the hall's\nbearing wall and the beam's west post", size=7, ha="left")
    for x in S.EP_GIRDERS:
        r.rect(x - 1.5, 0, x + 1.5, S.D, fc=PT, ec="#4a6b3a", lw=0.6, z=5)
    for y in S.FP_GIRDERS:
        gx0, gx1 = S.FP_GIRDER_X[y]
        r.rect(gx0, y - 1.5, gx1, y + 1.5, fc=PT, ec="#4a6b3a", lw=0.6, z=5)
    # piers and footings (as poured: an end pier's pad runs to the wall footing, a porch back-row pad back to it)
    for f in fts:
        B = f["B"]
        r.ax.add_patch(Circle((f["x"], f["y"]), f["pier_d"] / 2, fc=CONC, ec="#222", lw=0.7, zorder=6))
        if MF.on_corner(f):
            continue                                  # its column stands on a combined corner footing (tagged below)
        x0, y0, x1, y1 = MF.pad_rect(f)
        if f.get("combined"):
            r.rect(x0, y0, x1, y1, fc="#e6e6e6", ec="#555", lw=0.5, ls=(0, (3, 2)), z=4)
        else:
            r.rect(x0, y0, x1, y1, ec="#555", lw=0.5, ls=(0, (3, 2)), z=4)
        dy = B / 2 + 8
        tg = MF.tag(f)
        if f["kind"] == "porch" and f["line"] == "EP":
            r.text(f["x"] + B / 2 + 11, f["y"] + 10, tg, size=8.5, c="#333")       # above the dimension extension line
        elif f["kind"] == "porch" and f.get("combined"):
            r.text(f["x"] + B / 2 + 4, f["y"] - B / 2 - 6, tg, size=8.5, c="#333", ha="left")
        elif f["kind"] == "porch":
            r.text(f["x"] + B / 2 + 8, f["y"] - B / 2 + 6, tg, size=8.5, c="#333")
        else:
            r.text(f["x"] + (6 if f.get("combined") and f["x"] < 100 else (-6 if f.get("combined") else 0)),
                   f["y"] + (dy if f["y"] > 200 else -dy), tg, size=8.5, c="#333")
    for (x, y) in S.EP_POSTS + S.FP_POSTS:
        r.rect(x - 2.75, y - 2.75, x + 2.75, y + 2.75, fc="#7a5a3a", ec="#222", lw=0.5, z=7)

    # labels
    xs = sorted(f["x"] for f in fts if f["line"] == "G2")
    leader(r, 150, S.GIRDER_LINES[1] + 2, 150, 172, f"G2, G3: {S.GIRDER}\n{len(xs) - 1} spaces, piers @ {fi(xs[2] - xs[1])} o.c.; pier tops (saddle seats) EL +{S.Z_PIER:.1f} in.;\nend piers {fi(S.END_PIER_IN)} in from the end walls, pads poured with the wall footing (F1-C)")
    leader(r, 90, bk / 2, 110, 44, f"STEM WALL (dark): 8 in. CMU, {S.N_COURSE} courses, outside face on the framing line,\ntop EL +{d.ft_in4(S.BLK_TOP)}; bond beam (1) #4, grouted; #4 DOWEL CELLS (black)\nat the corners, the door jambs and 8 ft o.c. Sill and J-bolts: S-2. Section: S-4, F-2", size=7)
    leader(r, 40, fo + 2, 50, 86, f"WALL FOOTING {S.STEM_FTG_W:.0f} x {S.STEM_FTG_T:.0f} in. (dashed, gray), centred under the block, bottom\n{inch(-S.STEM_FTG_BOT)} below the pad, (2) #4 CONTINUOUS (red), 3 in. cover, lapped 24 in.", size=7)
    cs, cn = MF.corner_footings()
    cfp = [f for f in fts if MF.on_corner(f)]
    leader(r, 652, cs[3] - 10, 640, 64, f"CF: COMBINED CORNER FOOTINGS {cs[2] - cs[0]:.0f} x {cs[3] - cs[1]:.0f} (SE),\n"
           f"{cn[2] - cn[0]:.0f} x {cn[3] - cn[1]:.0f} (NE) x {S.STEM_FTG_T:.0f}, #4 @ 12 e.w. bottom mat, poured\nwith the wall footing under the porch beam posts;\n"
           f"piers {', '.join(f['mark'] for f in cfp)} stand on them (F-4, 9).", ha="right", size=7)
    MF.rod_marks(r)                                                       # the eight hold-down rods, HD1-HD8
    hd5 = [h for h in MF.all_holddowns() if h[0] == "HD5"][0]
    leader(r, hd5[1], hd5[2], 640, 205, f"HD1-HD8 (purple): HOLD-DOWN RODS. HD1, HD8: {S.HOLDDOWN} on the west\n"
           f"face of each porch beam's 3-ply post; HD2-HD7: {S.HD_SEG} at the east\nwall's shear-segment ends beside its openings. 5/8 in. rods cast in\n"
           "the footing, up grouted cells, coupled 2 in. under the subfloor\n(F-2 1A, F-3 table)", ha="right", size=7)
    leader(r, (sa + sb) / 2, S.D - fin + 2, 640, 342, f"DRAIN STEP: footing down one\ncourse for {fi(sb - sa)}, the upper ends\nthickened to it 12 in. each side (F-3, 6B)", ha="right", size=7)
    leader(r, -3, (MD.CRAWL_DOORS[1][0] + MD.CRAWL_DOORS[1][1]) / 2, 40, 212, f"CRAWL ACCESS DOORS 24 W x 16 H, face-mounted on the block (16 in. clear,\nR408.4), {len(MD.CRAWL_DOORS)} in the west wall, courses 4-5, one in each bay, jambs grouted (F-3, 6A)", ha="left", size=7)
    leader(r, 700, 240, 640, 298, f"EAST PORCH GIRDERS\n(2) 2x10 PT; pier tops\nEL +{S.Z_PPIER:.1f} in.", ha="right")
    leader(r, S.EP_POST_X, S.D - 2.75, 885, S.D - 110, f"6x6 PT POST under the\nporch roof beam, in a\n{S.EP_POST_BASE} base (S-7)")
    leader(r, 600, -93, 655, -118, f"FRONT PORCH GIRDERS (2) 2x10 PT;\npier tops EL +{S.Z_PPIER:.1f} in.", size=6.3)
    # dims
    dim_chain_h(r, [0, xs[0], xs[1], xs[-2], xs[-1], S.L], S.D + 62,
                [inch(xs[0]), fi(xs[1] - xs[0]), f"{len(xs) - 3} spaces @ {fi(xs[2] - xs[1])} = {fi(xs[-2] - xs[1])}  (G2 and G3 piers)",
                 fi(xs[-1] - xs[-2]), inch(S.L - xs[-1])])
    dim_chain_h(r, [0, S.L, S.L + 144], -190, [fi(S.L), "12'-0\" porch"], size=8)
    dim_chain_v(r, [0, S.GIRDER_LINES[1], S.GIRDER_LINES[2], S.D], -110, None, size=7)
    dim_chain_v(r, [0, S.D], -150, size=8)
    porch_pier_dims(r, fts)
    saddle_detail(sh)
    # section marks: A and B (S-4), and the stem wall section (F-2 detail 1, S-4 detail 1) through the south wall
    for (x, lab) in [(540, "A"), (744, "B")]:
        for yy, rot in [(-215, 0), (S.D + 120, 0)]:
            r.ax.add_patch(Circle((x, yy), 9, fc="white", ec="#111", lw=0.8, zorder=9))
            r.text(x, yy, lab, size=7, weight="bold", z=10)
        r.line([(x, -205), (x, -160)], c="#111", lw=1.2, ls=(0, (8, 3, 2, 3)), z=8)
        r.line([(x, S.D + 70), (x, S.D + 110)], c="#111", lw=1.2, ls=(0, (8, 3, 2, 3)), z=8)
    r.text(540, -234, "SECTION A, S-4", size=8, c="#333")
    r.text(744, -234, "SECTION B, S-4", size=8, c="#333")
    xs1 = 330.0
    r.line([(xs1, 18), (xs1, -40)], c="#111", lw=1.2, ls=(0, (8, 3, 2, 3)), z=8)
    r.ax.add_patch(Circle((xs1, -50), 10, fc="white", ec="#111", lw=0.8, zorder=9))
    r.line([(xs1 - 10, -50), (xs1 + 10, -50)], c="#111", lw=0.6, z=10)
    r.text(xs1, -45, "1", size=7, weight="bold", z=10)
    r.text(xs1, -55, "F-2", size=7, z=10)
    r.text(xs1 - 14, -50, "STEM WALL SECTION: F-2 det. 1, S-4 det. 1", size=7, ha="right", c="#333")
    sh.north()
    sh.scalebar("SCALE 3/16\" = 1'-0\"")
    # sleeves table (drawing area, lower right)
    x0t, y0t = 6.0, 17.25
    r.text(sh.X(x0t), sh.Y(y0t), "SLEEVES IN THE STEM WALL (blue, S1-S%d)" % len(slv), size=8.5, weight="bold", ha="left")
    yt = sh.table(["", "Sleeve", "Wall", "At", "Centre"], [(f"S{i + 1}", f"{MF.short_sleeve(nm)}, {sz}", side, MF.sleeve_at(side, u), MF.ftin(z))
                                                          for i, (nm, sz, u, z, rr, side) in enumerate(slv)],
                  x0=x0t, y=y0t - 0.25, size=7, widths=[0.3, 2.35, 0.4, 0.75, 0.65], rowh=0.17)
    r.text(sh.X(x0t), sh.Y(yt - 0.05), "Laid in with the block (F-3); x from the west framing line, y from\nthe south one; centre height over the pad.", size=7, ha="left", va="top")

    # title block
    sh.head("FOOTINGS (#4 bars, 3 in. cover)")
    from collections import Counter
    cnt = Counter(MF.tag(f) for f in fts)
    rows = [("Wall", f"{S.STEM_FTG_W:.0f} x {S.STEM_FTG_T:.0f} cont.", "(2) #4 cont.", "8 in. CMU", f"{MF.ring_len(S.STEM_WC) / 12:.0f} lf",
             f"{S.line_loads()['G1']:,.0f} plf wall"),
            ]
    for nm_, c_, q_ in (("CF-SE", MF.corner_footings()[0], S.corner_footing()[4]), ("CF-NE", MF.corner_footings()[1], S.corner_footing(True)[4])):
        on_ = [f for f in fts if MF.on_corner(f) and c_[0] < f["x"] < c_[2] and c_[1] < f["y"] < c_[3]]
        rows.append((nm_, f"{c_[2] - c_[0]:.0f} x {c_[3] - c_[1]:.0f} x {S.STEM_FTG_T:.0f}", "#4 @ 12 e.w.", f"post + {len(on_)} @ 12", "1", f"{q_:,.0f} psf max"))
    for (mk, B, t) in S.FTG_TYPES:
        for key in (mk, mk + "-C"):
            if not cnt.get(key):
                continue
            sel = [f for f in fts if MF.tag(f) == key]
            loads = [f["load"] for f in sel]
            bars = max(2, int(B // 10))
            cols = Counter(f["pier_d"] for f in sel)
            col = ", ".join(f"{n} @ {dd:g}" for dd, n in sorted(cols.items())) if len(cols) > 1 else f"{list(cols)[0]:g}"
            tt = S.STEM_FTG_T if key.endswith("-C") else t
            size_ = MF.pad_size(sel[0]) if (key.endswith("-C") and sel[0]["kind"] == "porch") else f"{int(B)} x {int(B)}"
            rows.append((key, f"{size_} x {int(tt)}", f"{bars} #4 e.w.", col, len(sel), f"{min(loads):,.0f} - {max(loads):,.0f}"))
    sh.table(["Type", "Footing, in.", "Bars", "Column, in.", "Qty", "Load, lb"], rows,
             widths=[0.45, 0.92, 0.74, 1.02, 0.4, 0.87], size=7)
    nh = sum(1 for f in fts if f["kind"] == "house")
    n16 = sum(1 for f in fts if f["pier_d"] > 12)
    sh.t(f"{len(fts)} piers: {nh} house (G2, G3), {len(fts) - nh} porch. -C: pad poured with the", 7)
    sh.t(f"wall footing; {len(cfp)} porch columns stand on the CF footings (no pad of", 7)
    sh.t(f"their own). Columns 12 in. round, 16 in. under the {n16} porch posts.", 7)
    st = S.stem_checks()
    sh.notes([
        f"Footing bottoms on undisturbed soil, sized for\n{S.Q_ALLOW:,.0f} psf (IRC Table R401.4.1): wall footing and its\npads {inch(-S.STEM_FTG_BOT)}, pier footings {inch(-S.FTG_BOT)} below the pad\n({st[0][1].split(', ')[0]}; {st[0][1].split(', ')[1].split(' under')[0]} under\nthe porch beam corners, biaxial). Concrete 3,000 psi.",
        f"Stem wall: 8 in. CMU on the wall footing, {S.N_COURSE} courses\n({S.N_COURSE - 1} hollow + a bond beam, (1) #4, grouted), top EL +{inch(S.BLK_TOP)};\n{len(MF.dowels())} #4 dowel cells grouted (black). Plain block: the ground\nis level both sides (R404.1). Layout, dig, forms: F-1 to F-5.",
        f"Pier tops (saddle seats) are DATUM ELEVATIONS (note 7),\nset with a laser from the benchmark: house piers\nEL +{S.Z_PIER:.1f} in., porch piers EL +{S.Z_PPIER:.1f} in. over the pad datum.\nGirders are pressure-treated (within 12 in. of the\nground, IRC R317.1).",
        "G2, G3 and the porch girders sit in 3/16 in. HDG steel\nsaddles, 4-7/8 in. inside for the 3-ply girders, 3-1/4 in.\nfor the 2-ply porch girders, HDG shims to fill, set on\nnon-shrink grout to the laser (detail 2); 2 - 1/2 in.\nthrough-bolts. The outside walls bear on the sill.",
        "Girder plies: splice each ply only over a pier, never\ntwo plies over the same pier (every third pier, offset\none pier per ply; longest ply 18 ft). Nail plies with\n2 rows of 20d at 32 in., staggered, and 2-20d at the\nends and each splice (IRC Table R602.3(1)).",
        f"Crawl space: 6-mil poly ground cover lapped 6 in.,\nturned up the stem wall 6 in. (R408.3), so vents need\n1 sq ft per 1,500 sq ft (R408.2 exc.): {S.L * S.D / 1500:.0f} sq in. NFA.\n{len(MD.SKIRT_VENTS)} vents marked V, 16 x 8 in., {MD.VENT_NFA:.0f} sq in. NFA or more\neach ({len(MD.SKIRT_VENTS) * MD.VENT_NFA:.0f} sq in.), in course 4 (bottoms +{inch(MD.VENT_Z[0])}),\none within 3 ft of every corner. {len(MD.CRAWL_DOORS)} crawl doors,\nsills +{inch(MD.CRAWL_SILL)}. Joists 23 in. above grade (R317.1).",
        "Datum: 0 = the finished building pad, level under the\nhouse and both porches; FF = +2'-7-1/4\" (31-1/4 in.). Set\nit from a benchmark (A-0): the lot falls about 1.9% to\nthe north-east, so the pad takes about 16 in. of\ncompacted select fill (95% std. Proctor, 8 in. lifts) at\nthe east porch's north-east corner, crawl included (so\nthe crawl is never below the ground outside, R408.6).\nShoulders fall 6 in. in the first 10 ft from the stem\nwalls (R401.3); beside the porches level 2 ft past their\nedges (over the post footings), then 5 in. in 3 ft, a swale, so the decks\nstay 30 in. or less over grade (no guards). Step landing\npads: tops +2 in., thickened edges. Footings go through\nthe fill into undisturbed soil (F-5 profile).",
        "This house uses the cabin's spot on the lot: it is an\nalternative to the cabin, not a second building.",
        f"Porch framing is ground-contact treated (UC4A). Front\nporch posts in ABU66Z bases on 5/8 in. headed bolts\ncast into 16 in. piers; the east corner posts in\n{S.EP_POST_BASE} bases cast into the pier (S-5, S-7). The\nporch beams' 3-ply posts in the house corners: {S.HOLDDOWN}\nhold-downs on their west faces; {S.HD_SEG} at the east\nwall's segment ends; 5/8 in. rods cast into the footings\n(HD1-HD8; F-2 1A).",
        "Termite protection (IRC R318): licensed soil treatment\nof the crawl before the ground cover goes down, and of\nboth sides of the stem wall along the backfilled trench\n(hollow block).",
        f"Porch piers are dimensioned to their centres from the\noutside framing lines (front porch from the west corner,\neast porch from the east wall line; rows from the south\nline). House piers from the west framing line (above).",
    ], size=7)
    sh.save(out, "S-1_Foundation_Plan", pdf)


# ====================================================================== S-2 floor framing
def sheet_floor(out, pdf):
    sh = Sheet("S-2", "Floor Framing Plan", scale=64.0, center=(380, 150), min_pt=7.0)
    r = sh.r
    walls_faint(r)
    outline(r, faint=False)
    # under the floor, dashed: the 2x8 PT sill on the stem wall (all four walls) and the inside girders G2, G3, which stop
    # 1/2 in. short of the block; anchor bolts (from the model) as dots
    import model as MD
    MD.build()
    sl = 7.25
    for (x0, y0, x1, y1) in [(0, 0, S.L, sl), (0, S.D - sl, S.L, S.D), (0, sl, sl, S.D - sl), (S.L - sl, sl, S.L, S.D - sl)]:
        r.rect(x0, y0, x1, y1, fc=PT, ec="#4a6b3a", lw=0.45, ls=(0, (4, 3)), z=3)
    for gi, y in enumerate(S.GIRDER_LINES):
        if gi in (1, 2):
            r.rect(S.BLK + 0.5, y - 2.25, S.L - S.BLK - 0.5, y + 2.25, ec="#4a6b3a", lw=0.5, ls=(0, (4, 3)), z=3)
    for g_ in S.EXTRA_GIRDERS:
        r.rect(g_["x0"], g_["y"] - 2.25, g_["x1"], g_["y"] + 2.25, ec="#4a6b3a", lw=0.5, ls=(0, (4, 3)), z=3)
    for m in MD.M:
        if m["group"] == "Hardware/Anchor bolts":
            cx, cy = (m["min"][0] + m["max"][0]) / 2, (m["min"][1] + m["max"][1]) / 2
            r.ax.add_patch(Circle((cx, cy), 1.7, fc="#111", ec="#111", lw=0.3, zorder=7.5))
    # rim joists and end joists
    r.rect(0, 0, S.L, 1.5, fc=WOOD, ec="#7a5a3a", lw=0.6, z=6)
    r.rect(0, S.D - 1.5, S.L, S.D, fc=WOOD, ec="#7a5a3a", lw=0.6, z=6)
    r.rect(0, 0, 3.0, S.D, fc=WOOD, ec="#7a5a3a", lw=0.8, z=6)
    r.rect(S.L - 3.0, 0, S.L, S.D, fc=WOOD, ec="#7a5a3a", lw=0.8, z=6)
    # joists exactly as built (S.floor_joists): field joists lap side by side over G2 / G3, joists that meet in one spot butt on
    # the girder's centre (LSTA18); doubled joists under the north-south walls; LVLs at the two plumbing walls
    g = S.GIRDER_LINES
    for (xa, xb, ya, yb, kind, bi) in S.floor_joists():
        if kind.startswith("LVL"):
            r.rect(xa, ya, xb, yb, fc="#e8a33c", ec="#8a5a10", lw=0.6, z=6)
        elif kind.startswith("Doubled"):
            r.rect(xa, ya, xb, yb, fc="#c9a26b", ec="#7a5a3a", lw=0.5, z=6)
        elif kind == "Floor joist":
            r.line([((xa + xb) / 2, ya), ((xa + xb) / 2, yb)], c="#7a5a3a", lw=0.6, z=5)
    for (xa, xb, yg) in S.butted_joists():
        r.rect(xa - 1, yg - 6, xb + 1, yg + 6, fc="none", ec="#c62828", lw=0.6, z=7)
    # solid blocking over the inside girders (as in the model; left out where a drain crosses, A35s there)
    for m in MD.M:
        if m["group"] == "Floor/Blocking":
            r.rect(m["min"][0], m["min"][1], m["max"][0], m["max"][1], fc="#7a5a3a", ec="#7a5a3a", lw=0.3, z=6)
    # porch framing
    yy = 0.0
    while yy <= S.D:
        r.line([(S.L + 2, yy), (S.L + 144, yy)], c="#4a6b3a", lw=0.55, z=5)
        yy += 16
    for x in S.EP_GIRDERS:
        r.rect(x - 1.5, 0, x + 1.5, S.D, ec="#4a6b3a", lw=0.5, ls=(0, (4, 3)), z=3)
    xx = S.FRONT[0]
    while xx <= S.FRONT[2]:
        r.line([(xx, -96), (xx, -1.0)], c="#4a6b3a", lw=0.55, z=5)
        xx += 16
    for y in S.FP_GIRDERS:
        gx0, gx1 = S.FP_GIRDER_X[y]
        r.rect(gx0, y - 1.5, gx1, y + 1.5, ec="#4a6b3a", lw=0.5, ls=(0, (4, 3)), z=3)
    # span arrows and labels
    g_ = S.GIRDER_LINES
    clear = [(sl, g_[1] - 2.25), (g_[1] + 2.25, g_[2] - 2.25), (g_[2] + 2.25, S.D - sl)]      # sill / girder faces
    for bi, (a, b) in enumerate(clear):
        xm = 120 + bi * 190
        r.ax.annotate("", xy=(xm, b - 4), xytext=(xm, a + 4), arrowprops=dict(arrowstyle="<->", lw=0.6, color="#222"), zorder=9)
        r.text(xm + 5, (a + b) / 2, f"2x8 @ 16\" o.c.\n{fi(b - a)} clear", size=6.3, ha="left", rot=0)
    leader(r, 384, 330, 470, 350, "DOUBLED JOIST under every\nnorth-south wall (shaded)")
    leader(r, 172, 300, 120, 470, "PLUMBING WALLS (x 6'-6\" and 14'-6\"): 1-3/4 x 7-1/4 LVL under\nthe wall's west edge and an LVL as the next joist east\n(orange); the drains run under the wall between them", ha="right")
    leader(r, 398, 252, 470, 245, "PIANO here: within 28 in. of the\ndoubled joist under the wall")
    leader(r, 1.5, 360, 40, 440, "DOUBLED END JOIST (2) 2x8 PT at both end walls")
    leader(r, 300, 0.7, 300, -60, f"RIM JOIST 2x8 PT on the 2x8 PT SILL (dashed), all four walls;\n{S.BOLT_D * 8:.0f}/8 in. J-BOLTS @ {S.BOLT_OC / 12:.0f} ft (dots), 10 in. from each sill end")
    leader(r, 300, g[1], 300, 160, "SOLID 2x8 BLOCKING over G2 and G3; joists lap\nside by side, or butt on the girder with an\nLSTA18 strap where two meet (red boxes)")
    leader(r, 760, 200, 845, 230, "EAST PORCH: 2x8 PT @ 16\" o.c.\n5/4 x 6 PT decking, top 6-1/4\" below\nthe house floor; joists stop 1/2 in.\noff the siding (free-standing deck)")
    leader(r, 600, -50, 700, -112, "FRONT PORCH: 2x8 PT @ 16\" o.c.,\nfree-standing, no ledger on the house")
    dim_chain_v(r, [0, S.GIRDER_LINES[1], S.GIRDER_LINES[2], S.D], -110, None, size=7)
    dim_chain_h(r, [0, S.L, S.L + 144], -190, [fi(S.L), "12'-0\""], size=8)
    # porch girder centrelines (the piers under them are dimensioned on S-1)
    xs = [S.L] + list(S.EP_GIRDERS) + [S.L + 144.0]
    chain_h(r, xs, -45.0, [fi8(xs[1] - xs[0]), fi8(xs[2] - xs[1]), None])
    r.text(xs[-1] + 9, -45.0, inch(xs[-1] - xs[-2]), size=7, ha="left", va="center")
    r.text(S.L + 72, -53.0, "EAST PORCH GIRDER CLs from the east framing line", size=7, ha="center", va="top")
    ys = sorted(S.FP_GIRDERS) + [0.0]
    chain_v(r, ys, 652.0, [fi8(ys[1] - ys[0]), None], ext_from={y: S.FRONT[2] for y in ys[:-1]})
    r.text(656, -10, fi8(-ys[1]), size=7, ha="left", va="center")
    r.text(658, -80, "FRONT PORCH GIRDER CLs from the south\nframing line (piers dimensioned on S-1)", size=7, ha="left", va="center")
    sh.north()
    sh.scalebar("SCALE 3/16\" = 1'-0\"")

    sh.head("FLOOR FRAMING")
    sh.table(["Member", "Size and spacing"], [
        ("Floor joists", "2x8 SP No. 2 @ 16 in. o.c., kiln dried"),
        ("Sill", f"2x8 PT flat on the bond beam, foam gasket;\n{S.BOLT_D * 8:.0f}/8 in. J-bolts @ {S.BOLT_OC / 12:.0f} ft, 10 in. from ends"),
        ("Rim joists", "2x8 PT (UC4A) SP No. 2 on the sill"),
        ("End joists", "(2) 2x8 PT (UC4A) at the east and west walls"),
        ("Under N-S walls", "(2) 2x8 centred under the wall, bearing to bearing"),
        ("Under the hall tub", f"2 extra 2x8 joists (x {' and '.join(fi(x) for (x, b_) in S.EXTRA_JOISTS if S.TUB['x0'] < x < S.TUB['x1'])}): 8 in. o.c."),
        ("Under the wood stove", f"3 extra 2x8 joists (x {', '.join(fi(x) for (x, b_) in S.EXTRA_JOISTS if S.HEARTH['x0'] < x < S.HEARTH['x1'])}):\n8 in. o.c. under the 54 x 56 hearth, south wall to G2"),
        ("Water heater", "(2) 2x8 blocks between the x 14'-6\" LVLs"),
        ("Plumbing walls", "1-3/4 x 7-1/4 LVL under the west edge +\nLVL as the next joist east (~21-1/2 in. o.c.)"),
        ("Subfloor", "3/4 T&G plywood, glued and screwed"),
        ("Porch joists", "2x8 PT (UC4A) @ 16 in. o.c."),
        ("Porch decking", "5/4 x 6 PT, 1/8 in. gaps"),
    ], widths=[1.2, 3.2])
    sh.head("NOTES")
    sh.notes([
        "Joists bear on the sill at the front and back walls and\non G2 / G3, 1-1/2 in. minimum (IRC R502.6); lapped 3 in.\nover G2 and G3 and nailed 3-16d through the lap; joists\nthat meet in one spot butt on the girder's centre with an\nLSTA18 strap (R502.6.1). H2.5AZ tie at every joist end,\njoist to sill (wind uplift); rim to sill 8d toe nails @ 6 in.",
        "Subfloor long edges across the joists; each sheet cut\nback to the centre of the last joist it reaches, so every\nend joint bears on a joist (the joists between G2 and G3\nsit 1-1/2 in. east of the others). Where a row crosses\nG2 or G3, a 2x8 nailer beside the other bay's joist\ncarries the joint (dark marks). Joints staggered;\n1/4 in. bead of adhesive on every joist; 8d ring-shank\n(or 2-3/8 in. screws) 6 in. edges, 12 in. field.",
        "Holes and notches (IRC R502.8): holes no larger than\n2-3/8 in. (1/3 of 7-1/4) and 2 in. from the edges;\nno notches in the middle third of a span; never cut\na girder. Drain lines run between joists or below them.",
        "Floor insulation: R-13 between joists (climate zone 2,\nIRC N1102), held with wire supports.",
        "Every north-south interior wall gets a doubled joist\nunder it, bearing to bearing through each bay the wall\nreaches, except the two 2x6 plumbing walls (LVLs,\nabove); east-west walls cross the joists and need none.\nThe piano wall (great room west wall) has one.",
        "Porch decks are free-standing on their own piers:\nno ledger bolted to the house, so no water traps at the\nrim (IRC R507 allows either).",
        "Bath fixtures: the tub, toilets and shower drain to the\nplumbing walls, in the open bay beside each wall's LVL;\nno joist is cut or dropped. Under the hall tub and the\nwood stove's hearth the joists are 8 in. o.c. (S-5); the\nwater heater sits on two 2x8 blocks between the LVLs,\nclear of the drains.",
    ])
    sh.save(out, "S-2_Floor_Framing_Plan", pdf)


# ====================================================================== S-3 roof framing
def sheet_roof(out, pdf):
    sh = Sheet("S-3", "Roof Framing Plan", scale=64.0, center=(380, 150), min_pt=7.0)
    r = sh.r
    walls_faint(r)
    outline(r, faint=False)
    E, Rk = S.EAVE, S.RAKE
    x0, x1 = -Rk, S.L + 144 + Rk
    r.rect(x0, -E, x1, S.D + E, ec="#222", lw=1.0, z=7)
    r.line([(x0, S.D / 2), (x1, S.D / 2)], c="#222", lw=1.0, ls=(0, (12, 3, 2, 3)), z=7)
    # ridge vent slot over the house only (the attic): 2 ft in from the west end to 2 ft short of the east wall, so the ridge gives
    # 40-50% of the attic's vent area (R806.2 exc.); none over the open east porch
    r.rect(S.RIDGE_SLOT[0], S.D / 2 - 1.5, S.RIDGE_SLOT[1], S.D / 2 + 1.5, fc="#f0c419", ec="#8a6d00", lw=0.5, z=7.5)
    r.text(x1 + 6, S.D / 2, f"RIDGE: vented ridge cap over a 3 in.\nSLOT (yellow): sheathing stops 1-1/2 in.\neach side of the ridge, x {fi(S.RIDGE_SLOT[0])} to\n{fi(S.RIDGE_SLOT[1])} (house only; solid over the porch)", size=7, ha="left")
    roof_penetrations(sh)
    # rafters 2x10 @ 16 in. (both slopes), the ridge board, the gable frames and the porch trusses
    for x in S.RAFTER_XS:
        tail0 = 0.0 if abs(x - S.CHIMNEY_TAIL_CUT) < 1.0 else -E
        r.line([(x, tail0), (x, S.D + E)], c="#3c3c3c", lw=0.45, z=6)
    r.rect(1.5, S.D / 2 - 0.75, S.L - 1.5, S.D / 2 + 0.75, fc="#7a5a3a", ec="#7a5a3a", lw=0.5, z=6.5)
    for xg in (0.75, S.L - 0.75):
        r.line([(xg, -E), (xg, S.D + E)], c="#3c3c3c", lw=1.4, z=6)
    for t in S.trusses():
        r.line([(t["x"], -E), (t["x"], S.D + E)], c="#3c3c3c", lw=1.4 if t["kind"] == "GE2" else 0.6, ls=(0, (6, 2)), z=6)
    # bearing lines for the ceiling joists (dash-dot) and the great room beam
    r.line([(5.5, S.CJ_BEAR_MASTER), (174.0, S.CJ_BEAR_MASTER)], c="#b03a2e", lw=1.0, ls=(0, (8, 2, 2, 2)), z=7)
    r.line([(174.0, S.CJ_BEAR_HALL), (384.0, S.CJ_BEAR_HALL)], c="#b03a2e", lw=1.0, ls=(0, (8, 2, 2, 2)), z=7)
    r.rect(S.GR_BEAM_X[0], S.GR_BEAM_Y - S.GR_BEAM["b"] / 2, S.GR_BEAM_X[1], S.GR_BEAM_Y + S.GR_BEAM["b"] / 2, fc="#b07a3a", ec="#5a3a1a", lw=0.8, z=8)
    for pd in (S.GR_POST_W, S.GR_POST_E):
        r.rect(pd["x0"], pd["y0"], pd["x1"], pd["y1"], fc="#5a3a1a", ec="#222", lw=0.5, z=9)
    leader(r, 530, S.GR_BEAM_Y, 560, 268, f"GREAT ROOM BEAM, DROPPED AND EXPOSED:\n{S.GR_BEAM['nom']}\n"
           f"top at the plates, bottom {fi(S.GR_BEAM_BOT - S.FF)} over the floor; ends in\npockets 3-1/2 in. into each wall on a built-up post\n"
           "(west (4) 2x4, east (4) 2x6), cut plates tied across\nwith a CS16 strap. Ceiling joists butt on its top.")
    leader(r, 90, S.CJ_BEAR_MASTER, -40, 262, "BEARING WALL (master suite): the\nceiling joists butt over it; floor\njoists under it at 8 in. o.c.", ha="right")
    leader(r, 300, S.CJ_BEAR_HALL, -40, 175, "BEARING WALL (hall north wall):\nthe ceiling joists butt over it;\ngirder G2A under it (S-1)", ha="right")
    # tags
    for (x, tag) in ((0.75, "GF"), (96, "R1"), (336, "R1"), (576, "R1"), (S.L - 0.75, "GF"), (744, "PT"), (816, "GE2")):
        r.ax.add_patch(Rectangle((x - 12, S.D + E + 6), 24, 15, fc="white", ec="#222", lw=0.6, zorder=9))
        r.text(x, S.D + E + 13.5, tag, size=8, weight="bold", z=10)
    # ladder rakes
    for xr in (x0, x1):
        for yy in range(int(-E), int(S.D + E) + 1, 24):
            xa, xb = (xr, 0) if xr < 0 else (S.L + 144, xr)
            r.line([(xa, yy), (xb, yy)], c="#777", lw=0.4, z=6)
    # east porch beams and posts
    for (yb0, yb1) in [(0, 3.5), (S.D - 3.5, S.D)]:
        r.rect(S.L - 5.5, yb0, S.L + 144, yb1, fc="#e5c98f", ec="#7a5a3a", lw=0.8, z=8)
    for (x, y) in S.EP_POSTS:
        r.rect(x - 2.75, y - 2.75, x + 2.75, y + 2.75, fc="#7a5a3a", ec="#222", lw=0.6, z=9)
    leader(r, 740, 1.7, 760, -60, f"PORCH BEAM {S.LVL['nom']}\ntop flush with the wall plates; post cap on\nthe 6x6 post, 3-2x6 post in the house corner")
    leader(r, 816, 300, 870, 300, "GE2 GABLE TRUSS at the open\nend (structural, studs @ 24 in.\nfor the siding); bottom chord\nbraced back to the house: 2x4\nlaterals and diagonals in the\nbottom-chord plane (BCSI-B3)")
    leader(r, 0, 330, -40, 345, "GF: SITE-BUILT 2x4 GABLE\nFRAME on the west wall\n(dropped 3-1/2 in. for the\nrake outlookers)", ha="right")
    # front porch shed roof
    fx0, fx1 = S.FRONT[0] - 6, S.FRONT[2] + 6
    r.rect(fx0, S.FP_POST_Y - 1.5, fx1, 0, ec="#222", lw=0.9, z=7)
    r.rect(S.FRONT[0], -1.5, S.FRONT[2], 0, fc="#e5c98f", ec="#7a5a3a", lw=0.6, z=8)
    for xr in [S.FRONT[0] - 0.75] + [S.FRONT[0] + 24.0 * k + 0.75 for k in range(1, int((S.FRONT[2] - S.FRONT[0]) // 24))] + [S.FRONT[2] + 0.75]:
        r.line([(xr, S.FP_POST_Y + 1.5), (xr, -1.5)], c="#3c3c3c", lw=0.6, z=8)
    r.rect(S.FRONT[0], S.FP_POST_Y - 1.5, S.FRONT[2], S.FP_POST_Y + 1.5, fc="#e5c98f", ec="#7a5a3a", lw=0.6, z=8)
    for (x, y) in S.FP_POSTS:
        r.rect(x - 2.75, y - 2.75, x + 2.75, y + 2.75, fc="#7a5a3a", ec="#222", lw=0.6, z=9)
    leader(r, 470, -40, 380, -102, "FRONT PORCH SHED ROOF, 2/12, tucked under the\nrafter tails: 2x6 rafters @ 24 in. in sloped hangers\nfrom a 2x8 PT ledger (2 LedgerLOKs in every stud and\ncripple) to a flush (2) 2x8 beam on four 6x6 posts\n(1-1/4 in. fillers: south face full length, north at\nthe posts; LCE4 caps on the faces along the beam).\nEnd rafters 1-1/2 in. past the porch ends. OPEN\nUNDERNEATH: rated 32/16 plywood, sanded face down", ha="right")
    # attic access and the framed openings in the ceiling joists: doubled 2x10 headers in hangers
    import model as MD
    ax0, ax1, ay0, ay1 = MD.ATTIC_STAIR
    r.rect(ax0, ay0, ax1, ay1, ec="#222", lw=0.8, ls=(0, (3, 2)), z=9)
    for (ya, yb) in ((ay0 - 3, ay0), (ay1, ay1 + 3)):
        r.rect(ax0, ya, ax1, yb, fc="#c9a26b", ec="#7a5a3a", lw=0.5, z=9)
    leader(r, 462, 150, 500, 120, "PULL-DOWN ATTIC STAIR 22-1/2 x 54: the ceiling\njoist at 38'-9-1/2\" headed off, doubled 2x10\nheaders in hangers, doubled trimmers")
    for (ox0, ox1, oy0, oy1, what) in S.CEIL_OPENINGS:
        r.rect(ox0, oy0, ox1, oy1, ec="#222", lw=0.8, ls=(0, (3, 2)), z=9)
        for (ya, yb) in ((oy0 - 3, oy0), (oy1, oy1 + 3)):
            r.rect(ox0, ya, ox1, yb, fc="#c9a26b", ec="#7a5a3a", lw=0.5, z=9)
    leader(r, 200, 190, -40, 95, "FRAMED OPENINGS in the ceiling\njoists: the return grille (hall),\nthe 16 in. ducts over the laundry", ha="right")
    # gable-end bracing (BCSI-B3): strongback at mid-height of the gable studs, diagonals down to the bottom-chord plane
    for (xs0, xs1, sgn) in ((1.5, 7.0, 1), (S.L - 7.0, S.L - 1.5, -1), (S.L + 144 - 7.0, S.L + 144 - 1.5, -1)):          # 2x6 strongback, depth into the attic
        r.rect(xs0, MD.GABLE_BRACE_YS[0], xs1, MD.GABLE_BRACE_YS[-1], fc="#2a6fb0", ec="#2a6fb0", lw=0.4, z=9)
        xf = xs1 if sgn > 0 else xs0
        for y in MD.GABLE_BRACE_YS:
            r.line([(xf, y), (xf + sgn * 45, y)], c="#2a6fb0", lw=1.2, z=9)
            if xs0 < S.L:
                r.line([(xs0 if sgn > 0 else xs1 - 74, y), (xs0 + 74 if sgn > 0 else xs1, y)], c="#2a6fb0", lw=0.5, ls=(0, (3, 2)), z=9)
    leader(r, 30, 96, 60, -150, "GABLE BRACING (BCSI-B3), all three gables: 2x6 strongback\nflat across the gable studs at mid-height (depth into the\nattic, on 2x4 scabs), 2x4 diagonals @ about 4 ft down to\n2x4 laterals on the ceiling joists or porch chords (blue)", ha="left")
    # dims
    dim_chain_h(r, [x0, 0, S.L, S.L + 144, x1], -190, ["1'-0\"", fi(S.L), "12'-0\"", "1'-0\""], size=7)
    dim_chain_h(r, [0, 16, 32, 48], S.D + 60, ["16\"", "16\"", "16\""], size=8)
    # wood stove chimney through the south eave overhang: the rafter tail at 34'-8" is cut off at the wall
    r.ax.add_patch(Circle((S.STOVE_X, S.CHIM_Y), S.CHIM_R + 2.0, fc="none", ec="#b03a2e", lw=0.5, ls=(0, (2, 1.5)), zorder=10))
    r.ax.add_patch(Circle((S.STOVE_X, S.CHIM_Y), S.CHIM_R, fc="#9a9a9a", ec="#222", lw=0.7, zorder=10))
    leader(r, S.STOVE_X - 3, S.CHIM_Y - 2, 345, -42, f"WOOD STOVE CHIMNEY (8 in. OD Class A) through the eave\noverhang: the rafter tail at {fi(S.CHIMNEY_TAIL_CUT)} is cut off at the wall,\nso the tails either side are {fi(S.CHIMNEY_TAIL_CUT - 16)} and {fi(S.CHIMNEY_TAIL_CUT + 16)}. DETAIL 1", size=7.5, ha="right")
    chimney_detail(sh, 4.9, 13.88)
    dim_chain_v(r, [-E, 0, S.D, S.D + E], -110, ["1'-4\"", "32'-0\" span", "1'-4\""], size=7)
    sh.north()
    sh.scalebar("SCALE 3/16\" = 1'-0\"")

    sh.head("ROOF FRAMING (rafter study)")
    nr = len(S.RAFTER_XS)
    sh.table(["Mark", "Qty", "Description"], [
        ("R1", 2 * nr, "2x10 SP No. 2 rafter @ 16\" o.c., 6/12, birdsmouth with a\nfull 5-1/2\" seat, 16\" tail ripped to 5-1/2\" deep"),
        ("CJ", 2 * nr, "2x10 ceiling joist @ 16\" beside each rafter (the rafter tie):\nSP No. 1 over the master suite (20 ft), No. 2 elsewhere"),
        ("RB", 1, f"2x12 ridge board, {fi(S.L - 3.0)}"),
        ("GF", 2, "site-built 2x4 gable frame, studs @ 24\" (west wall;\neast wall, closed with plywood on its porch face)"),
        ("BM", 1, f"{S.GR_BEAM['nom'].split(',')[0]}, {fi(S.GR_BEAM_X[1] - S.GR_BEAM_X[0])}"),
        ("PT", len(S.TRUSS_XS) - 1, "porch: 32'-0\" stock common truss, 6/12, 24\" o.c.,\n16\" tails, RAISED HEEL 7-5/8\" (top chord in the rafters' plane)"),
        ("GE2", 1, "32'-0\" structural gable truss at 68 ft, the open end"),
    ], widths=[0.5, 0.45, 3.4])
    sh.t("Rafters, joists and ridge: IRC R802 prescriptive (checks on S-5). The six porch", 6.2)
    sh.t("trusses: give the truss yard 20 live + 15 dead top chord, 10 + 10 bottom chord,", 6.2)
    sh.t("115 mph exposure C; they are over an OPEN porch (exposed, stained).", 6.2)
    sh.head("NOTES")
    sh.notes([
        "Roof: 5/8 in. roof sheathing (8d ring-shank @ 6 in. edges,\n12 in. field), stopped 1-1/2 in. each side of the ridge for\nthe vent slot (house only), synthetic underlayment, 26 ga\nR-panel per the maker's 115 mph schedule. Over both\nporches (open, no ceilings): 5/8 APA-rated 32/16 plywood,\nsanded face down, stained.",
        "Rafter ties (R802.5.2): every rafter's ceiling joist nailed to\nit at the heel with (6) 16d; the joists butt over the bearing\nwalls and the beam, spliced with an MSTA36 strap each face.\nRidge: an LSTA18 strap over the ridge board at every pair\n(R802.4.6, in place of collar ties: the attic keeps its\nheadroom). Every rafter: H2.5A to the plate.",
        "Bearing walls: the hall's north wall and the master suite's\nbath / closet wall carry the ceiling joists (full-height studs,\n(2) 2x6 headers over their doors). The other partitions\nnail up into the joists or to flat 2x4 blocks between them.",
        "East gable frame (on the east wall's plates): A35 angles\n@ 16 in. to the top plate (S-5). 5/8 plywood on its porch\nface, bottom chord to roof deck and out over the tails,\nnotched at the porch bracing and sealed, closes the attic\noff from the open porch (insulation dam; birds and wasps).",
        "Rakes: 12 in. ladder of 2x4 outlookers @ 24 in. on the\nwest gable frame and the GE2. Eaves: 2x6 sub-fascia on\nthe tails. West gable: LSTA24 from each gable stud to\nthe wall stud under it across the plate line (S-7).",
        f"Attic ventilation (IRC R806.2, 1/300 with 40-50% high):\nhouse only: 860 sq in. NFA. Ridge vent slot x {fi(S.RIDGE_SLOT[0])} to\n{fi(S.RIDGE_SLOT[1])} at 8 sq in./ft = {S.RIDGE_NFA:.0f} sq in.; vented soffit\nalong the house eaves {S.RIDGE_NFA:.0f} to {S.RIDGE_NFA * 1.5:.0f} sq in. A baffle in every\nrafter bay at the eaves.",
        f"Attic: open the full length, no webs. Clear height {fi(S.ATTIC_CLEAR)}\nunder the rafters at the ridge ({fi(S.ATTIC_CLEAR_RIDGE)} under the\nridge board), 6 ft or more over a 4 ft wide aisle. Store on\nraised decking above the R-49, clear of the ducts.",
        "Roof penetrations P1-P4 (table): each between two\nrafters, never through one; cut in through the finished\npanels (steps 15-16) with a retrofit EPDM boot for R-panel\nor the cap's own flashing, sealed to the ribs.",
        "Ceiling: 5/8 in. drywall on the 2x10 joists at 16 in., R-49\nblown FIBERGLASS over it.",
    ])
    sh.save(out, "S-3_Roof_Framing_Plan", pdf)


def roof_penetrations(sh):
    """S-3: every pipe and duct through the roof, read from mep.py (PIPES / DUCTS after mep.build()): marked on the plan
    and listed with its location from the outside framing corner"""
    import mep as E
    r = sh.r
    E.build()
    pens = []
    for p in E.PIPES:
        top = max((p["p0"], p["p1"]), key=lambda q: q[2])
        if "through the roof" in p["desc"] and top[2] > S.PLATE + S.HEEL + min(top[1], S.D - top[1]) * S.PITCH:
            pens.append((top[0], top[1], f"{p['size']} vent stack", "pipe boot (EPDM, for R-panel)"))
    for dct in E.DUCTS:
        if dct["sys"] == "EXH" and "roof cap" in dct["desc"]:
            src = [q["desc"] for q in E.DUCTS if q["sys"] == "EXH" and q["p1"] == dct["p0"]]
            what = (src[0].split(",")[0] if src else "exhaust")
            pens.append((dct["p1"][0], dct["p1"][1], f"{what}, {dct['d']} in. duct", "roof cap with its flashing flange"))
    pens.sort(key=lambda t: t[0])
    trs = sorted([0.0, S.L] + list(S.RAFTER_XS))
    rows = []
    for i, (x, y, what, part) in enumerate(pens):
        tag = f"P{i + 1}"
        r.ax.add_patch(Circle((x, y), 4.5, fc="#2a6fb0", ec="#111", lw=0.6, zorder=11))
        r.ax.text(x + 8, y + 7, tag, fontsize=8, fontweight="bold", ha="left", va="center", zorder=11, family="DejaVu Sans",
                  bbox=dict(fc="white", ec="#2a6fb0", lw=0.6, pad=1.2))
        lo = max(t for t in trs if t < x)
        hi = min(t for t in trs if t > x)
        slope = "north" if y > S.D / 2 else "south"
        up = abs(y - S.D / 2)
        rows.append((tag, what, fi8(x), fi8(y), f"{slope}, {fi(up)} from the ridge", f"rafters {fi(lo)} / {fi(hi)}", part))
    y0 = 3.3
    r.text(sh.X(5.6), sh.Y(y0), "ROOF PENETRATIONS (blue, P1-P4): x from the WEST framing corner, y from the SOUTH framing line (plan origin)",
           size=8.5, weight="bold", ha="left")
    yy = sh.table(["Tag", "What", "x", "y", "Slope", "Between", "Flashing (cut in, steps 15-16)"], rows, x0=5.6,
                  y=y0 - 0.25, size=7, widths=[0.4, 2.15, 0.85, 0.85, 1.9, 1.5, 2.6], rowh=0.17)
    r.text(sh.X(5.6), sh.Y(yy - 0.06), "Marked on the deck in step 13; each cut in through the finished panels by its trade (steps 15-16): a retrofit (split) EPDM boot "
           "made for R-panel ribs, or the cap's own flashing, sealed to the ribs.", size=7, ha="left")


def chimney_detail(sh, px, py):
    """DETAIL 1 on S-3: section through the south eave at the chimney (x = STOVE_X), looking west, 3/8" = 1'-0".
    (px, py): paper inches of the detail's origin (outside face of the wall framing at the top of the plates)."""
    r = sh.r
    k = sh.scale / 32.0
    z0 = S.PLATE

    def P(u, z):            # u: inches north of the outside framing face (negative = outside), z: height above grade
        return (sh.X(px) + u * k, sh.Y(py) + (z - z0 + 18) * k)

    def poly(pts, **kw):
        r.ax.add_patch(Polygon([P(*q) for q in pts], closed=True, zorder=kw.pop("z", 6), **kw))

    pitch, E = S.PITCH, S.EAVE
    tc_t = S.TC / math.cos(math.atan(pitch))
    zt = lambda u: S.PLATE + S.HEEL + u * pitch            # top of top chord
    zr = lambda u: zt(u) + S.DECK_T + 1.25                  # top of the R-panel ribs (the roof surface for the 3-2-10 rule)
    zb = z0 - 18
    # wall: 2x6 studs, double top plate, sheathing, siding (beyond the cut, the stud bay is open: the cut is between studs)
    poly([(0, zb), (5.5, zb), (5.5, z0), (0, z0)], fc=WOOD, ec="#7a5a3a", lw=0.5)
    for zz in (z0 - 3.0, z0 - 1.5):
        r.line([P(0, zz), P(5.5, zz)], c="#7a5a3a", lw=0.5, z=7)
    poly([(-0.44, zb), (0, zb), (0, z0), (-0.44, z0)], fc="#e8d7a8", ec="#7a5a3a", lw=0.3)
    poly([(-1.6, zb), (-0.44, zb), (-0.44, z0 - 2), (-1.6, z0 - 2)], fc="#c8553d", ec="#7a2a1a", lw=0.3)
    # rafter beyond: over the wall out to the (ripped) tail, its ceiling joist, the birdsmouth seat
    uin = 120.0
    tl_t = S.TAIL_D / math.cos(math.atan(pitch))
    poly([(-E, zt(-E) - tl_t), (0, zt(0) - tl_t), (0, z0), (S.SEAT, z0), (uin, zt(uin) - tc_t), (uin, zt(uin)), (-E, zt(-E))], fc="#efe3c8", ec="#9a8a6a", lw=0.4, z=5)
    yc_ = (z0 + S.BC - 0.75 - zt(0)) / pitch
    poly([(0, z0), (uin, z0), (uin, z0 + S.BC), (yc_, z0 + S.BC), (0, zt(0) - 0.75)], fc="#efe3c8", ec="#9a8a6a", lw=0.4, z=4.5)
    # sub-fascia, soffit, sheathing and R-panel
    poly([(-E - 1.5, zt(-E) - 5.5), (-E, zt(-E) - 5.5), (-E, zt(-E)), (-E - 1.5, zt(-E))], fc=WOOD, ec="#7a5a3a", lw=0.5)
    r.line([P(-E, zt(-E) - 5.5), P(-1.6, zt(-E) - 5.5)], c="#555", lw=1.2, z=6)
    poly([(-E - 1.5, zt(-E)), (uin, zt(uin)), (uin, zt(uin) + S.DECK_T), (-E - 1.5, zt(-E - 1.5) + S.DECK_T)], fc="#e8d7a8", ec="#7a5a3a", lw=0.3)
    r.line([P(-E - 2.5, zr(-E - 2.5) - 0.3), P(uin, zr(uin) - 0.3)], c="#8a1f1f", lw=1.6, z=7)
    # chimney: 8 in. OD Class A, centre CHIM_Y, from below the soffit to the cap
    ca, cb = S.CHIM_Y - S.CHIM_R, S.CHIM_Y + S.CHIM_R
    zc_low = zb + 4
    poly([(ca, zc_low), (cb, zc_low), (cb, S.CHIM_TOP), (ca, S.CHIM_TOP)], fc="#c9c9c9", ec="#222", lw=0.6, z=8)
    poly([(ca - 1.5, S.CHIM_TOP), (cb + 1.5, S.CHIM_TOP), (cb + 1.5, S.CHIM_TOP + 3), (S.CHIM_Y, S.CHIM_TOP + 6), (ca - 1.5, S.CHIM_TOP + 3)],
         fc="#9a9a9a", ec="#222", lw=0.6, z=8)
    # 2 in. clearance to combustibles (dashed), radiation shield + firestop at the soffit, flashing boot + storm collar at the roof
    for u in (ca - 2, cb + 2):
        r.line([P(u, zc_low), P(u, zr(u) + 3)], c="#b03a2e", lw=0.6, ls=(0, (3, 2)), z=9)
    zs = zt(-E) - 5.5
    poly([(ca - 3.5, zs - 1.0), (cb + 3.5, zs - 1.0), (cb + 3.5, zs + 6.0), (ca - 3.5, zs + 6.0)], fc="none", ec="#1f4e8a", lw=1.0, z=9)
    zp = zr(cb)
    poly([(ca - 5, zr(ca - 5)), (cb + 5, zr(cb + 5)), (cb + 0.6, zr(cb) + 4), (ca - 0.6, zr(cb) + 4)], fc="#6a6a6a", ec="#222", lw=0.5, z=9)
    poly([(ca - 2.2, zr(cb) + 5), (cb + 2.2, zr(cb) + 5), (cb + 0.6, zr(cb) + 7), (ca - 0.6, zr(cb) + 7)], fc="#444", ec="#222", lw=0.5, z=9)
    # 3-2-10: 3 ft over the highest point where it passes the roof; 2 ft over the roof 10 ft away (horizontally)
    u10 = S.CHIM_Y + 120.0
    r.line([P(cb, S.CHIM_TOP), P(u10 + 6, S.CHIM_TOP)], c="#333", lw=0.4, ls=(0, (4, 3)), z=9)
    r.line([P(S.CHIM_Y, zp), P(ca - 26, zp)], c="#333", lw=0.4, ls=(0, (4, 3)), z=9)
    r.line([P(S.CHIM_Y, zr(u10) + 1), P(u10, zr(u10) + 1)], c="#333", lw=0.4, z=9)
    for (u, za, zb_, lab) in ((ca - 22, zp, S.CHIM_TOP, f"{fi(S.CHIM_TOP - zp)}\n(3'-0\" min.)"),
                              (u10, zr(u10), S.CHIM_TOP, f"{fi(S.CHIM_TOP - zr(u10))}\n(2'-0\" min.)")):
        xa, ya = P(u, za)
        _, yb2 = P(u, zb_)
        r.line([(xa, ya), (xa, yb2)], c="#333", lw=0.5, z=9)
        for yy in (ya, yb2):
            r.line([(xa - 4, yy - 4), (xa + 4, yy + 4)], c="#333", lw=0.9, z=9)
        r.text(xa - 5, (ya + yb2) / 2, lab, size=7.5, ha="right")
    xa, ya = P(S.CHIM_Y, zr(u10) - 4)
    xb, _ = P(u10, 0)
    r.text((xa + xb) / 2 + 20, ya - 4, "10'-0\" horizontal", size=7.5, va="top")
    # labels (right of the detail)
    lx = P(uin + 14, 0)[0]
    labs = [(S.CHIM_Y, S.CHIM_TOP + 4, "CHIMNEY CAP (listed, with spark screen); roof brace kit\nabove 5 ft over the roof, per the chimney maker"),
            (cb + 1, zr(cb) + 6, "STORM COLLAR over a FLASHING BOOT made for R-panel\n(sealed to the ribs, upslope edge under the panel)"),
            (cb + 3.5, zs + 3, "listed ATTIC/EAVE RADIATION SHIELD + FIRESTOP at the\nsoffit, where the rafter tail is cut off at the wall"),
            (ca - 2, zs - 9, "2 in. CLEARANCE to combustibles (dashed red),\nkept from the soffit up through the roof"),
            (-E - 0.75, zt(-E) - 5, "2x6 sub-fascia on the 16 in. rafter tails, vented soffit")]
    pts = [P(u, z) for (u, z, _) in labs]
    ys = [p[1] for p in pts]
    # spread the label rows at least 26 units apart, top down
    order = sorted(range(len(labs)), key=lambda i: -ys[i])
    yl = {}
    last = None
    for i in order:
        y = ys[i] if last is None else min(ys[i], last - 26)
        yl[i] = y
        last = y
    for i, (u, z, txt) in enumerate(labs):
        x0, y0 = pts[i]
        r.line([(x0, y0), (lx - 16, yl[i]), (lx - 4, yl[i])], c="#333", lw=0.45, z=10)
        r.ax.add_patch(Circle((x0, y0), 1.2, fc="#333", ec="#333", zorder=10))
        r.text(lx, yl[i], txt, size=7.5, ha="left", va="center", z=10)
    tx, ty = sh.X(0.9), sh.Y(17.2)
    r.text(tx, ty, "1  CHIMNEY THROUGH THE\n    SOUTH EAVE OVERHANG", size=9.5, weight="bold", ha="left", va="top")
    r.text(tx, ty - 38, "Section at x 35'-0\" at the cut-off\nrafter tail, looking west.\nSCALE 3/8\" = 1'-0\".\nWall thimble, tee and wall\nbracket below the soffit: A-2.", size=7.5, ha="left", va="top")


# ====================================================================== S-4 sections
def rafter_profile(r, y0, y1, z_plate, bear):
    """a rafter pair in elevation on the ridge board, with its ceiling joists butted over the bearing line at bear"""
    mid = (y0 + y1) / 2
    zt = lambda y: z_plate + S.HEEL + (min(y - y0, y1 - y)) * S.PITCH      # top of the rafters
    c = "#5a4a3a"
    th = S.TC / math.cos(math.atan(S.PITCH))
    tl = S.TAIL_D / math.cos(math.atan(S.PITCH))
    for sgn, yw in ((1, y0), (-1, y1)):
        ye, yi, yr = yw - sgn * S.EAVE, yw + sgn * S.SEAT, mid - sgn * 0.75
        pts = [(ye, zt(ye)), (yr, zt(yr)), (yr, zt(yr) - th), (yi, z_plate), (yw, z_plate), (yw, zt(yw) - tl), (ye, zt(ye) - tl)]
        r.ax.add_patch(Polygon(pts, closed=True, fc=WOOD, ec=c, lw=0.6, zorder=5))
        r.line([(ye, zt(ye) + 0.8), (mid, zt(mid) + 0.8)], c="#333", lw=1.6, z=6)
    r.rect(mid - 0.75, zt(mid - 0.75) - S.RIDGE_D, mid + 0.75, zt(mid - 0.75), fc=WOOD, ec=c, lw=0.6, z=5.5)
    zb = z_plate + S.BC
    for (a, b) in ((y0, bear), (bear, y1)):
        r.rect(a + (0.0 if a > y0 else 4.0), z_plate, b - (0.0 if b < y1 else 4.0), zb, fc=WOOD, ec=c, lw=0.5, z=4.8)
    r.line([(bear, z_plate), (bear, zb)], c=c, lw=0.8, z=5)
    return zt


def truss_profile(r, y0, y1, z_plate, porch=True, faint=False):
    """a porch common truss in elevation (raised heel, 2x4 chords), bearing at y0 and y1"""
    span = y1 - y0
    mid = (y0 + y1) / 2
    zt = lambda y: z_plate + S.HEEL + (min(y - y0, y1 - y)) * S.PITCH      # top of top chord
    c = "#5a4a3a" if not faint else "#aaa"
    # bottom chord
    r.rect(y0, z_plate, y1, z_plate + S.P_BC, fc=WOOD if not faint else "none", ec=c, lw=0.6, z=5)
    # top chord as a band, with tails
    th = S.P_TC / math.cos(math.atan(S.PITCH))
    pts_top = [(y0 - S.EAVE, zt(y0) - S.EAVE * S.PITCH), (mid, zt(mid)), (y1 + S.EAVE, zt(y1) - S.EAVE * S.PITCH)]
    pts_bot = [(p[0], p[1] - th) for p in pts_top]
    poly = pts_top + pts_bot[::-1]
    r.ax.add_patch(Polygon(poly, closed=True, fc=WOOD if not faint else "none", ec=c, lw=0.6, zorder=5))
    # webs (Fink)
    for (ya, yb) in [(y0 + span / 3, y0 + span / 4), (y0 + span / 3, mid), (y0 + 2 * span / 3, mid), (y0 + 2 * span / 3, y0 + 3 * span / 4)]:
        r.line([(ya, z_plate + S.P_BC), (yb, zt(yb) - th)], c=c, lw=1.0, z=5)
    # roof deck + panel
    pts = [(p[0], p[1] + 0.8) for p in pts_top]
    r.line(pts, c="#333", lw=1.6, z=6)
    return zt


def section_A(sh, ox, oz):
    """N-S section at x = 540: front porch, living / kitchen, north wall. Local coords: (y + ox, z + oz)"""
    r = sh.r
    tr = lambda y, z: (y + ox, z + oz)

    def R(y0, z0, y1, z1, **kw):
        a, b = tr(y0, z0)
        c, e = tr(y1, z1)
        r.rect(min(a, c), min(b, e), max(a, c), max(b, e), **kw)

    def Ln(pts, **kw):
        r.line([tr(*p) for p in pts], **kw)

    # grade, footings, piers (G2, G3 and the front porch rows; the outside walls stand on the stem wall)
    Ln([(-170, 0), (S.D + 60, 0)], c="#5b4a2f", lw=1.2, z=4)
    from collections import Counter as _Cn
    fts_ = S.footings()
    typ = lambda sel: (_Cn((f["B"], f["t"]) for f in fts_ if sel(f)).most_common(1) or [((18.0, 10.0), 0)])[0][0]   # the usual footing on that line
    for (y, (B, t)) in [(yy, typ(lambda f, yy=yy: f["kind"] != "house" and abs(f["y"] - yy) < 1)) for yy in S.FP_GIRDERS] + \
            [(gy, typ(lambda f, gy=gy: f["kind"] == "house" and abs(f["y"] - gy) < 1)) for gy in S.GIRDER_LINES[1:3]]:
        y1 = S.STEM_F_OUT if y == S.FP_GIRDERS[0] else y + B / 2          # front porch back row: pad poured against the wall footing
        R(y - B / 2, S.FTG_BOT, y1, S.FTG_BOT + t, fc=CONC, ec="#444", lw=0.6, z=3)
        top = S.Z_PIER if y >= 0 else S.Z_PPIER
        R(y - 6, S.FTG_BOT + t, y + 6, top, fc=CONC, ec="#444", lw=0.6, z=3)
    # stem walls: footing, 5 courses of block (bond beam on top), J-bolt, 2x8 PT sill on its gasket
    for sgn, y0 in ((1, 0.0), (-1, S.D)):
        Y = lambda v: y0 + sgn * v
        R(Y(S.STEM_F_OUT), S.STEM_FTG_BOT, Y(S.STEM_F_IN), S.STEM_FTG_TOP, fc=CONC, ec="#444", lw=0.6, z=3)
        for i in range(S.N_COURSE):
            z0 = S.STEM_FTG_TOP + i * S.COURSE
            R(Y(0), z0, Y(S.BLK), z0 + S.COURSE, fc="#b5b5b5" if i == S.N_COURSE - 1 else "#cfcfcf", ec="#555", lw=0.4, z=3.2)
        Ln([(Y(S.STEM_WC), S.BLK_TOP - 6), (Y(S.STEM_WC), S.BLK_TOP + S.SILL_T + 0.6)], c="#222", lw=0.9, z=6)
        R(Y(0), S.BLK_TOP, Y(7.25), S.BLK_TOP + S.SILL_T, fc=PT, ec="#4a6b3a", lw=0.5, z=4.5)
        Ln([(Y(0), S.BLK_TOP + 0.15), (Y(7.25), S.BLK_TOP + 0.15)], c="#1c3f8a", lw=0.9, z=4.6)
        R(Y(0), S.BLK_TOP + S.SILL_T, Y(1.5), S.BLK_TOP + S.SILL_T + S.JST_D, fc=WOOD, ec="#7a5a3a", lw=0.5, z=4.6)   # rim
        Ln([(Y(S.BLK + 0.15), 6.0), (Y(S.BLK + 0.15), 0.15), (Y(60.0), 0.15)], c="#1c3f8a", lw=0.8, z=4.6)          # ground cover
    # house girders G2, G3 (cut) in their saddles, joists (along the cut) on the sills and girders, subfloor
    for g in S.GIRDER_LINES[1:3]:
        R(g - 2.25, S.Z_PIER, g + 2.25, S.Z_PIER + S.GIR_D, fc=PT, ec="#4a6b3a", lw=0.6, z=4)
        R(g - 2.625, S.Z_PIER - 0.19, g + 2.625, S.Z_PIER + 4, fc="none", ec=STEEL, lw=0.8, z=5)   # saddle: 4-7/8 inside + 3/16 sides
    zj = S.Z_PIER + S.GIR_D
    R(1.5, zj, S.D - 1.5, zj + S.JST_D, fc=WOOD, ec="#7a5a3a", lw=0.5, z=4)
    R(0, S.FF - S.SUB, S.D, S.FF, fc="#c9a26b", ec="#7a5a3a", lw=0.5, z=4)
    # walls (front wall at the door: show the door opening; back wall solid)
    R(0, S.FF, 5.5, S.FF + 1.5, fc=WOOD, ec="#7a5a3a", lw=0.5, z=4)
    R(0, S.FF + 82.5, 5.5, S.PLATE, fc=WOOD, ec="#7a5a3a", lw=0.5, z=4)
    Ln([(0, S.FF + 1.5), (0, S.FF + 82.5)], c="#7a5a3a", lw=0.5, z=4)
    R(S.D - 5.5, S.FF, S.D, S.PLATE, fc=WOOD, ec="#7a5a3a", lw=0.5, z=4)
    # sheathing (down over the rim to the sill bottom) and siding (to the drip flashing at the sill line; behind the front porch
    # deck it stops 1 in. above the deck on a Z-flashing)
    import model as MD
    for (yy, sgn) in [(0, -1), (S.D, 1)]:
        Ln([(yy + sgn * 0.44, S.BLK_TOP), (yy + sgn * 0.44, S.PLATE)], c="#333", lw=0.8, z=5)
        zs = MD.SIDING_PORCH_BOT if yy == 0 else S.SID_BOT
        Ln([(yy + sgn * 1.7, zs), (yy + sgn * 1.7, S.PLATE - 1)], c="#9b2d20", lw=1.2, z=5)
        if yy == S.D:
            Ln([(yy + 0.44, S.BLK_TOP + 1.0), (yy + 2.4, S.BLK_TOP - 0.6), (yy + 2.4, S.BLK_TOP - 1.4)], c="#333", lw=0.8, z=5.2)
    # rafters, ceiling joists, the great room beam (cut), ceiling, insulation
    zt = rafter_profile(_Shift(r, ox, oz), 0, S.D, S.PLATE, S.GR_BEAM_Y)
    yb0, yb1 = S.GR_BEAM_Y - S.GR_BEAM["b"] / 2, S.GR_BEAM_Y + S.GR_BEAM["b"] / 2
    R(5.5, S.PLATE - 0.625, yb0, S.PLATE, fc="#eee", ec="#999", lw=0.4, z=4)
    R(yb1, S.PLATE - 0.625, S.D - 5.5, S.PLATE, fc="#eee", ec="#999", lw=0.4, z=4)
    R(yb0, S.GR_BEAM_BOT, yb1, S.GR_BEAM_TOP, fc="#b07a3a", ec="#5a3a1a", lw=0.7, z=5)
    R(5.5, S.PLATE + 0.0, S.D - 5.5, S.PLATE + 18, fc=INS, ec="none", lw=0.0, z=3)
    # front porch: deck, girders, post, beam, rafters, ledger
    pd = S.PORCH_DECK
    R(-96, pd - S.DECKING, -0.94, pd, fc="#c9a26b", ec="#4a6b3a", lw=0.5, z=4)
    R(-96, pd - S.DECKING - S.PJ_D, -1.0, pd - S.DECKING, fc=PT, ec="#4a6b3a", lw=0.5, z=4)
    for y in S.FP_GIRDERS:
        R(y - 1.5, S.Z_PPIER, y + 1.5, S.Z_PPIER + S.PG_D, fc=PT, ec="#4a6b3a", lw=0.5, z=4)
    R(S.FP_POST_Y - 2.75, pd + 1, S.FP_POST_Y + 2.75, S.FP_BEAM_BOT, fc="#b9935d", ec="#7a5a3a", lw=0.5, z=4)
    R(S.FP_POST_Y - 1.5, S.FP_BEAM_BOT, S.FP_POST_Y + 1.5, S.FP_BEAM_TOP, fc=WOOD, ec="#7a5a3a", lw=0.6, z=5)
    rt0 = (-1.94, S.FP_LEDGER_TOP)
    run = -(S.FP_POST_Y + 1.5)                      # rafters hang on the flush beam
    rt1 = (-run, S.FP_LEDGER_TOP - run * S.FP_PITCH)
    dd = S.FP_RAFTER_D * math.sqrt(1 + S.FP_PITCH ** 2)
    pts = [rt0, rt1, (rt1[0], rt1[1] - dd), (rt0[0], rt0[1] - dd)]
    r.ax.add_patch(Polygon([tr(*p) for p in pts], closed=True, fc=WOOD, ec="#7a5a3a", lw=0.6, zorder=5))
    Ln([(rt0[0], rt0[1] + 0.8), (rt1[0], rt1[1] + 0.8)], c="#333", lw=1.6, z=6)
    R(-1.94, S.FP_LEDGER_TOP - 7.25, -0.44, S.FP_LEDGER_TOP, fc=PT, ec="#4a6b3a", lw=0.5, z=6)   # ledger on the outside of the sheathing
    # steps
    for k in range(S.STEP_RISERS):
        zt_ = S.STEP_PAD + S.RISER * k
        R(-96 - S.TREAD * (S.STEP_RISERS - k - 1) - S.TREAD, zt_, -96 - S.TREAD * (S.STEP_RISERS - k - 1), zt_ + S.RISER,
          fc="#ece7dc", ec="#666", lw=0.5, z=3) if k < S.STEP_RISERS - 1 else None
    R(-96 - 2 * S.TREAD - 36, -4, -96 - 2 * S.TREAD + 6, S.STEP_PAD, fc=CONC, ec="#444", lw=0.5, z=3)
    for k in range(S.STEP_RISERS - 1):
        y_front = -96 - S.TREAD * (k + 1)
        z_top = S.PORCH_DECK - S.RISER * (k + 1)
        R(y_front, z_top - 1.5, y_front + S.TREAD, z_top, fc="#ece7dc", ec="#666", lw=0.5, z=4)
    return tr


class _Shift:
    """wrap an R so a drawing made in (y, z) lands at (y + ox, z + oz)"""

    def __init__(self, r, ox, oz):
        self.r, self.ox, self.oz = r, ox, oz
        self.ax = _AxShift(r.ax, ox, oz)
        self.lwm = r.lwm

    def rect(self, x0, y0, x1, y1, **kw):
        self.r.rect(x0 + self.ox, y0 + self.oz, x1 + self.ox, y1 + self.oz, **kw)

    def line(self, pts, **kw):
        self.r.line([(a + self.ox, b + self.oz) for a, b in pts], **kw)

    def text(self, x, y, s, **kw):
        self.r.text(x + self.ox, y + self.oz, s, **kw)


class _AxShift:
    def __init__(self, ax, ox, oz):
        self._ax, self.ox, self.oz = ax, ox, oz

    def add_patch(self, p):
        if isinstance(p, Polygon):
            xy = p.get_xy()
            p.set_xy([(a + self.ox, b + self.oz) for a, b in xy])
        return self._ax.add_patch(p)


def section_B(sh, ox, oz):
    """east porch, looking east, at x = 744: deck, corner posts, LVL beams (cut), the open-end truss beyond"""
    r = sh.r
    tr = lambda y, z: (y + ox, z + oz)

    def R(y0, z0, y1, z1, **kw):
        a, b = tr(y0, z0)
        c, e = tr(y1, z1)
        r.rect(min(a, c), min(b, e), max(a, c), max(b, e), **kw)

    r.line([tr(-60, 0), tr(S.D + 30, 0)], c="#5b4a2f", lw=1.2, z=4)
    for f in [f for f in S.footings() if f["kind"] != "house" and abs(f["x"] - S.EP_POST_X) < 1]:
        y, B, t = f["y"], f["B"], f["t"]
        R(y - B / 2, S.FTG_BOT, y + B / 2, S.FTG_BOT + t, fc=CONC, ec="#444", lw=0.6, z=3)
        R(y - 6, S.FTG_BOT + t, y + 6, S.Z_PPIER, fc=CONC, ec="#444", lw=0.6, z=3)
    R(0, S.Z_PPIER, S.D, S.Z_PPIER + S.PG_D, fc=PT, ec="#4a6b3a", lw=0.5, z=4)        # girder beyond, in elevation
    yy = 0.0
    while yy <= S.D:                                                                    # joists cut
        R(yy, S.Z_PPIER + S.PG_D, yy + 1.5, S.Z_PPIER + S.PG_D + S.PJ_D, fc=PT, ec="#4a6b3a", lw=0.4, z=5)
        yy += 16
    R(0, S.PORCH_DECK - S.DECKING, S.D, S.PORCH_DECK, fc="#c9a26b", ec="#4a6b3a", lw=0.5, z=5)
    for (x, y) in S.EP_POSTS:
        R(y - 2.75, S.PORCH_DECK + 1, y + 2.75, S.LVL_BOT, fc="#b9935d", ec="#7a5a3a", lw=0.5, z=4)
    R(0, S.LVL_BOT, 3.5, S.LVL_TOP, fc="#e5c98f", ec="#7a5a3a", lw=0.7, z=6)
    R(S.D - 3.5, S.LVL_BOT, S.D, S.LVL_TOP, fc="#e5c98f", ec="#7a5a3a", lw=0.7, z=6)
    truss_profile(_Shift(r, ox, oz), 0, S.D, S.PLATE)
    return tr


def stem_wall_detail(sh, px, py, k):
    """S-4 detail 1: the stem wall at the north wall (section A's right end), k sheet units per inch; (px, py) paper inches of
    the outside face of the block at the finished pad (datum 0). Outside to the left."""
    import make_foundation as MF
    import model as MD
    D = MF.Det(sh, px, py, k)
    fo, fin, bk, wc = S.STEM_F_OUT, S.STEM_F_IN, S.BLK, S.STEM_WC
    zf0, zf1, zb = S.STEM_FTG_BOT, S.STEM_FTG_TOP, S.BLK_TOP
    zs = zb + S.SILL_T
    zj = zs + S.JST_D
    zff = zj + S.SUB
    xo, xi, zt = -8.0, 20.0, zff + 14.0
    # ground: undisturbed below, backfill beside the wall, grade falling away outside
    D.soil(xo, zf0 - 5, xi, zf0)
    D.soil(xo, zf0, fo - 3, -0.8) if fo - 3 > xo else None
    D.soil(fin + 3, zf0, xi, 0)
    D.backfill(max(xo, fo - 3), zf0, 0, -0.3)
    D.backfill(bk, zf0, fin + 3, 0)
    D.line([(xo, -0.6), (0, 0)], c="#3b2b1a", lw=1.0)
    D.line([(bk, 0), (xi, 0)], c="#3b2b1a", lw=1.0)
    # footing and bars
    D.concrete(fo, zf0, fin, zf1)
    for x in (fo + 3.25, fin - 3.25):
        D.dot(x, zf0 + 3.25, 0.5)
    # block: hollow courses, bond beam on top with its bar
    for i in range(S.N_COURSE):
        z0 = zf1 + i * S.COURSE
        z1 = z0 + S.COURSE - 0.375
        if i < S.N_COURSE - 1:
            D.rect(0, z0, 1.25, z1, fc=MF.CMU, ec="#222", lw=0.5, z=4)
            D.rect(bk - 1.25, z0, bk, z1, fc=MF.CMU, ec="#222", lw=0.5, z=4)
            D.rect(1.25, z0, bk - 1.25, z1, fc="white", ec="#999", lw=0.3, z=3.9)
        else:
            D.rect(0, z0, bk, z1, fc="#b5b5b5", ec="#222", lw=0.5, z=4, hatch="..")
            D.dot(wc - 1.5, z0 + 2.5, 0.5)
        D.rect(0, z1, bk, z1 + 0.375, fc="#e8e8e8", ec="#777", lw=0.3, z=4)
    # J-bolt, washer, nut
    bx = wc + 1.2
    D.line([(bx, zb - 7.0), (bx, zs + 1.0)], c="#333", lw=1.2, z=7)
    D.line([(bx, zb - 7.0), (bx - 2.0, zb - 7.0)], c="#333", lw=1.2, z=7)
    D.rect(bx - 1.5, zs, bx + 1.5, zs + 0.25, fc="#555", ec="#111", lw=0.4, z=7.5)
    D.rect(bx - 0.5, zs + 0.25, bx + 0.5, zs + 0.75, fc="#333", ec="#111", lw=0.4, z=7.5)
    # sill on its gasket, rim, joist beyond, subfloor, plate and stud
    D.rect(0, zb, 7.25, zs, fc=PT, ec="#4a6b3a", lw=0.6, z=5)
    D.line([(0, zb + 0.1), (7.25, zb + 0.1)], c="#1c3f8a", lw=1.2, z=5.5)
    D.board(0, zs, 1.5, zj, fc=WOOD, x_mark=False)
    D.rect(1.5, zs, xi, zj, fc="none", ec="#7a6448", lw=0.5, ls=(0, (4, 2)), z=4.5)
    D.rect(7.25, zs, 7.55, zs + 4.5, fc="#777", ec="#333", lw=0.3, z=6)                      # H2.5AZ on the joist side
    D.rect(0, zj, xi, zff, fc=WOOD, ec="#5a4630", lw=0.6, z=5)
    D.board(0, zff, 5.5, zff + 1.5)
    D.rect(0, zff + 1.5, 5.5, zt, fc=WOOD, ec="#5a4630", lw=0.6, z=5)
    D.rect(5.5, zff + 1.5, 6.0, zt, fc="#f4f4f4", ec="#777", lw=0.4, z=5)
    # OSB down to the sill bottom, wrap and girts, siding to the drip flashing at the sill line
    zsid = S.SID_BOT                       # siding bottom (model.envelope())
    D.rect(-0.44, zb, 0, zt, fc="#e7c98f", ec="#8a6d3b", lw=0.5, z=5)
    D.rect(-1.25, zsid, -0.44, zt, fc="#c0392b", ec="#7a1f16", lw=0.5, z=5.2)
    D.line([(-0.44, zb + 1.0), (-2.2, zb - 0.4), (-2.2, zb - 1.2)], c="#333", lw=0.9, z=6)
    # ground cover turned up the wall
    D.line([(xi, 0.15), (bk + 0.15, 0.15), (bk + 0.15, 6)], c="#1c3f8a", lw=1.0, z=6)
    # labels: one column on the right, top down (points ordered top down so the leaders don't cross)
    rx = xi + 3
    labs = [
        (3.0, zff + 8, "2x6 STUDS @ 24 on a 2x6 bottom plate,\n3/4 T&G subfloor"),
        (-0.22, zj - 2, f"7/16 OSB from the top plate down over the rim\nto the sill bottom (+{inch(zb)}), uplift nailing (S-7)"),
        (-0.85, zj - 5.5, f"R-PANEL SIDING on 1x4 PT girts and house wrap,\nbottom +{inch(zsid)} over the drip flashing"),
        (0.75, zs + 3.5, "2x8 PT RIM; 2x8 JOISTS @ 16 bear on the sill\n(dashed: joist beyond); H2.5AZ joist to sill"),
        (5.0, zs - 0.7, f"2x8 PT SILL on a foam gasket (blue),\ntop +{inch(zs)}"),
        (-2.2, zb - 1.0, "26 GA DRIP FLASHING at the sill line"),
        (bx, zb - 4.0, f"{S.BOLT_D * 8:.0f}/8 x 10 J-BOLT @ {S.BOLT_OC / 12:.0f} FT, 3 x 4-1/2 x 0.229\nslotted plate washer to within 1/2 in. of the OSB"),
        (wc - 1.5, zb - 5.5, f"BOND BEAM, (1) #4, grouted; top +{inch(zb)}"),
        (bk - 0.6, 6.0, f"8 IN. CMU, {S.N_COURSE} courses; vents in course 4"),
        (bk + 0.15, 3.0, "6-MIL GROUND COVER, up the\nwall 6 in.; CRAWL"),
        (-4.0, -0.4, "GRADE 0 (pad); falls 6 in. in 10 ft outside\n(5 in. in 3 ft beside the porches, then a swale)"),
        (fin - 2.0, zf0 + 7.0, f"FOOTING {S.STEM_FTG_W:.0f} x {S.STEM_FTG_T:.0f}, (2) #4 cont.,\nbottom -{inch(-zf0)}"),
    ]
    z_top, z_bot = zt + 4, zf0 - 6
    for i, (x, z, txt) in enumerate(labs):
        zl = z_top - i * (z_top - z_bot) / (len(labs) - 1)
        D.lead(x, z, rx, zl, txt, size=7)
    D.title(2.0, zf0 - 17, 1, "STEM WALL, NORTH WALL", "SCALE 3/4\" = 1'-0\" (also F-2 detail 1)")


def sheet_sections(out, pdf):
    sh = Sheet("S-4", "Building Sections", scale=48.0, center=(0, 0), min_pt=7.0)
    r = sh.r
    # Section A at top
    oxA, ozA = sh.X(6.0), sh.Y(10.4)
    tr = section_A(sh, oxA, ozA)
    r.text(*tr(-150, 275), "SECTION A", size=12, weight="bold", ha="left")
    r.text(*tr(-150, 262), "north-south through the front porch, living room and kitchen (x = 45'), looking west", size=7, ha="left")
    # elevation marks on the right
    xe = S.D + 70
    for (z, lab) in [(0, "FINISHED PAD (datum 0, S-1)"), (S.Z_PIER, "TOP OF HOUSE PIERS"), (S.FF, "FINISHED FLOOR (top of subfloor)"),
                     (S.PORCH_DECK, "PORCH DECK"), (S.PLATE, "TOP OF WALL PLATES / RAFTER BEARING"), (S.RIDGE, "TOP OF RAFTERS AT RIDGE"),
                     (S.FTG_BOT, f"BOTTOM OF PIER FOOTINGS (wall footing {d.ft_in4(-S.STEM_FTG_BOT)} down)")]:
        r.line([tr(S.D + 10, z), tr(xe, z)], c="#777", lw=0.4, ls=(0, (3, 2)), z=3)
        r.text(*tr(xe + 4, z), f"{d.ft_in4(z) if z >= 0 else '-' + d.ft_in4(-z)}  {lab}", size=7, ha="left")
    # labels A
    L_ = lambda y, z, y2, z2, s, ha="left": leader(r, *tr(y, z), *tr(y2, z2), s, size=6.2, ha=ha)
    L_(192, S.RIDGE - 10, 230, S.RIDGE + 25, "R-panel on synthetic underlayment on 5/8\" sheathing; vented ridge cap")
    L_(100, S.PLATE + 45, 120, S.PLATE + 80, "2x10 rafters @ 16\" on a 2x12 ridge board, 6/12;\nLSTA18 ridge strap at each pair (no collar ties)")
    L_(60, S.PLATE + 4.6, 20, S.PLATE + 38, "2x10 ceiling joists @ 16\" (the rafter ties), (6) 16d\nat each heel; butted over the beam, MSTA36 each face")
    L_(S.GR_BEAM_Y, S.GR_BEAM_BOT + 4, 150, S.FF + 70, f"GREAT ROOM BEAM (cut), dropped and exposed:\n{S.GR_BEAM['nom']}\n{fi(S.GR_BEAM_BOT - S.FF)} clear under it", ha="right")
    L_(300, S.PLATE + 6, 330, S.PLATE + 40, "R-49 blown fiberglass (about 1.2 psf)")
    L_(300, S.PLATE - 0.3, 330, S.PLATE - 25, "5/8\" drywall ceiling")
    L_(S.D - 2.75, S.FF + 70, S.D + 30, S.FF + 95, "2x6 @ 24\" studs, 9 ft, 7/16\" OSB, house wrap,\n1x4 PT girts @ 24\" o.c. (kerfed on the back),\nR-panel siding screwed to the girts")
    L_(S.D - 4, S.BLK_TOP - 12, S.D + 30, S.Z_PIER + 46, f"STEM WALL (detail 1): 8 in. CMU, {S.N_COURSE} courses, on a\n{S.STEM_FTG_W:.0f} x {S.STEM_FTG_T:.0f} footing; 2x8 PT sill, {S.BOLT_D * 8:.0f}/8 in. J-bolts @ {S.BOLT_OC / 12:.0f} ft")
    L_(250, S.FF - 4, 250, S.FF + 40, "2x8 joists @ 16\" + 3/4\" T&G plywood")
    from collections import Counter as _Cn
    _g3 = _Cn((f["B"], f["t"]) for f in S.footings() if f["kind"] == "house" and abs(f["y"] - S.GIRDER_LINES[2]) < 1).most_common(1)[0][0]
    L_(256, -24, 290, -45, f"{_g3[0]:.0f}\" footing, 12\" column")
    L_(-40, S.FP_LEDGER_TOP - 6, -90, S.FP_LEDGER_TOP + 30, "2/12 porch roof under the rafter tails:\n2x6 rafters @ 24\" in sloped hangers on a\n2x8 PT ledger; R-panel with sealed laps.\nExposed, no ceiling: rated plywood sanded\nface down, all stained", ha="right")
    L_(S.FP_POST_Y, S.FP_BEAM_BOT + 3, -120, S.FP_BEAM_BOT - 14, f"flush (2) 2x8 beam + 1-1/4\" fillers on\n6x6 PT post, gutter on its face; {fi(S.FP_HEADROOM)} clear", ha="right")
    L_(-60, S.PORCH_DECK - 4, -120, S.PORCH_DECK + 52, "5/4 PT deck on 2x8 PT joists,\n6-1/4\" below the floor (about 7-1/4\" below\nthe door sill, R311.3.1)", ha="right")
    L_(-125, 10, -150, 34, f"{S.STEP_RISERS} risers @ {S.RISER:.2f}\" to a\nconcrete pad (no rail needed\nunder 4 risers, IRC R311.7.8)", ha="right")
    L_(3.8, -5, 40, -14, "stem wall (detail 1)")
    L_(130.25, S.Z_PIER + 6, 160, 5, "G2, G3 in steel saddles")
    # dims
    dim_chain_h(_Shift(r, oxA, ozA), [-S.EAVE, 0, S.D, S.D + S.EAVE], -55, ["1'-4\"", "32'-0\" span (rafters 16'-0\" run each side)", "1'-4\""], size=6.5)
    dim_chain_h(_Shift(r, oxA, ozA), [-96, 0], -80, ["8'-0\" porch"], size=6.5)
    r.text(*tr(192, S.PLATE + 50), f"open attic, no webs:\n{fi(S.ATTIC_CLEAR)} clear at the ridge", size=6.4, c="#333")
    r.text(*tr(192, S.FF + 50), f"9'-1-1/8\" wall\n(8'-11\" ceiling)", size=6.6, c="#333")

    # Section B lower
    oxB, ozB = sh.X(6.0), sh.Y(1.9)
    trb = section_B(sh, oxB, ozB)
    r.text(*trb(-150, 270), "SECTION B", size=12, weight="bold", ha="left")
    r.text(*trb(-150, 257), "north-south through the east porch (x = 62'), looking east to the open end", size=7, ha="left")
    LB = lambda y, z, y2, z2, s, ha="left": leader(r, *trb(y, z), *trb(y2, z2), s, size=6.2, ha=ha)
    LB(1.75, S.LVL_BOT + 6, -40, S.LVL_BOT + 30, f"{S.LVL['nom']} porch beam\n(cut), top flush with the house plates", ha="right")
    _fc = [f for f in S.footings() if f.get("uplift") and abs(f["x"] - S.EP_POST_X) < 1][0]
    LB(2.75, 80, -40, 70, f"6x6 PT post in a {S.EP_POST_BASE} column base\ncast into the 16\" pier, {_fc['B']:.0f}\" ({_fc['ftg']}) footing", ha="right")
    LB(200, S.PLATE + 20, 240, S.PLATE + 60, "GE2 gable truss at the open end (raised heel, top\nchord in the rafters' plane), gable studs and siding\non its outside face; bottom chord braced back to\nthe house's east gable frame (BCSI-B3)")
    LB(200, S.PLATE - 0.3, 240, S.PLATE - 25, f"no ceiling: open to the stained porch trusses and\nplywood roof deck; bottom chords {fi(S.PLATE - S.PORCH_DECK)} above the deck")
    LB(100, S.PORCH_DECK - 4, 140, S.PORCH_DECK + 30, "5/4 PT decking, 2x8 PT joists @ 16\" (cut),\n(2) 2x10 PT girder beyond")
    r.text(*trb(192, S.LVL_BOT - 30), f"open: {fi(S.D - 11.0)} clear between the posts,\n{fi(S.LVL_BOT - S.PORCH_DECK)} clear under the beams", size=7, c="#333")
    stem_wall_detail(sh, 14.75, 4.5, 3.0)
    sh.scalebar("SCALE 1/4\" = 1'-0\" (sections A and B)")

    sh.head("HEIGHTS")
    sh.table(["", "Datum elev.", "Above floor"], [
        ("Wall footing bottoms", "-" + d.ft_in4(-S.STEM_FTG_BOT), ""),
        ("Pier footing bottoms", "-" + d.ft_in4(-S.FTG_BOT), ""),
        ("House pier tops", d.ft_in4(S.Z_PIER), ""),
        ("Top of block", d.ft_in4(S.BLK_TOP), ""),
        ("Top of sill / G2, G3", d.ft_in4(S.BLK_TOP + S.SILL_T), ""),
        ("Finished floor", d.ft_in4(S.FF), "0"),
        ("Porch decks", d.ft_in4(S.PORCH_DECK), "-6-1/4\""),
        ("Wall plates", d.ft_in4(S.PLATE), d.ft_in4(S.WALL_H)),
        ("Ridge (rafter tops)", d.ft_in4(S.RIDGE), d.ft_in4(S.RIDGE - S.FF)),
        ("Under the great room beam", d.ft_in4(S.GR_BEAM_BOT), d.ft_in4(S.GR_BEAM_BOT - S.FF)),
    ], widths=[1.5, 1.3, 1.3])
    sh.t("Heights above the finished building pad (datum 0 = grade at the house, S-1).", 7)
    sh.head("WALLS")
    sh.notes([
        "Exterior: 2x6 SP No. 2 @ 24 in. o.c., precut 104-5/8 in.,\none bottom plate, double top plate, rafters @ 16 in. on\nthe double top plate (IRC Table R602.3(5), R602.3.2).",
        "7/16 in. OSB on every exterior wall from top plate\ndown over the rim to the sill bottom (continuous\nsheathing bracing, IRC R602.10), nailed as uplift\nsheathing for exposure C (R602.3.5, SDPWS 4.4): 8d at\n3 in. into the top plates, rim and sill, 6 in. other\nedges, 12 in. field. 4 x 10 sheets standing up. EAST\nWALL (shear wall, S-5): 8d at 4 in. on every panel\nedge; HDU2 hold-down at each segment end beside the\nopenings, on a 5/8 in. rod cast in the footing (S-1).",
        "House wrap, then 1x4 PT girts (furring) at 24 in. o.c.,\nlevel, screwed through the OSB into every stud and\nkerfed on the back every 16 in. so water behind them\ndrains (R703.1.1); 26 ga R-panel siding screwed to the\ngirts, with base trim, corner trim and J-trim at\nopenings. Behind the porch decks the siding\nstops 1 in. above the deck on a Z-flashing; membrane\non the OSB below; deck boards 1/2 in. off the sheathing.",
        "Interior walls 2x4 @ 16 in. o.c., full height to the\nceiling joists. BEARING: the hall's north wall (on girder\nG2A) and the master suite's bath / closet wall (on floor\njoists at 8 in., 16 in. off G3) carry the ceiling joists;\n(2) 2x6 headers over their doors. The great room beam's\nposts are built up in the walls at its ends.",
        "Energy (IECC 2021, zone 2): walls R-21, ceiling R-49\n(a baffle in every rafter bay), floor R-13, rims R-13\nand sealed, windows U 0.30 / SHGC 0.23. Additional\nefficiency package (R401.2.5 / R408.2.1): enhanced\nenvelope, UA 95% or less of code, shown by the\nREScheck report. The 2x10 rafters' heel is about\n7-1/2 in. over the plates, so the eaves hold a little\nmore insulation than the standard-heel trusses did.",
        "Air sealing: plates, rims, penetrations and the attic\nstair (gasketed R-49 cover) sealed; blower-door test\n5 ACH50 or less (N1102.4.1.2); ducts tested 4 cfm25\nper 100 sq ft or less, 72 cfm25 (N1103.3.3).",
        "Window sills no higher than 44 in. in bedrooms\n(IRC R310); window heads 6'-10-1/2\" to match the doors.",
    ])
    sh.save(out, "S-4_Building_Sections", pdf)


# ====================================================================== S-5 schedules
def sheet_schedules(out, pdf):
    sh = Sheet("S-5", "Structural Schedules", scale=48.0, center=(0, 0), min_pt=7.0)
    r = sh.r

    def col_table(x0, y0, title, cols, rows, widths, size=6.6, rowh=0.2):
        r.text(sh.X(x0), sh.Y(y0), title, size=10, weight="bold", ha="left")
        return sh.table(cols, rows, x0=x0, y=y0 - 0.3, size=size, widths=widths, rowh=rowh)

    # headers
    ops = S.openings()
    rows = [(o["wall"], o["kind"], fi(o["where"]), f"{o['ro_w']:g}\" x {o['ro_h']:g}\"",
             "yes" if o["bearing"] else "no", "(2) 2x10", o["kings"], o["jacks"]) for o in ops]
    y = col_table(0.8, 16.9, "EXTERIOR OPENINGS AND HEADERS",
                  ["Wall", "Opening", "Centre at *", "Rough opening", "Bearing", "Header", "Kings/side", "Jacks/side"],
                  rows, [0.75, 1.15, 0.85, 1.25, 0.7, 0.8, 0.85, 0.8])
    for k, ln in enumerate([
            "* Centre of the rough opening from the OUTSIDE FRAMING CORNER (the plan origin): north and south walls measured",
            "from the west corner, east and west walls from the south corner. The same reference is used on A-1 and S-6.",
            "Header in every exterior opening: (2) 2x10 SP No. 2 with 2 in. rigid foam between the plies (insulated header),",
            "at the rough-opening head with cripples up to the double top plate (S-6). The largest opening in a bearing wall is",
            "4 ft, well inside IRC Table R602.7(1) for a 32 ft building. King studs per IRC R602.7.5 (studs at 24 in.).",
            "Interior doors: flat 2x4 header; in the two bearing walls (hall north, master suite) (2) 2x6 on edge (R602.7(2))."]):
        r.text(sh.X(0.8), sh.Y(y - 0.1 - 0.16 * k), ln, size=7, ha="left", weight="bold" if k < 2 else "normal")
    y -= 0.82

    # connectors
    n_joists = len(S.joist_xs())
    fp_rafters = int((S.FRONT[2] - S.FRONT[0]) // 24) + 1
    # connectors: counted part by part from the 3D model's hardware (the same counts as S-7 and the estimate)
    import model as MD
    from collections import Counter
    MD.build()
    hw = [m for m in MD.M if m["group"].startswith("Hardware/") and m["group"] != "Hardware/Chimney"]
    cnt = Counter(m["nom"] for m in hw)
    cnt["Simpson 1212L"] //= 2                       # each L strap is modelled as its two legs
    names = {}
    for m in hw:
        names.setdefault(m["nom"], Counter())[m["name"]] += 1
    sad = Counter("house" if f["kind"] == "house" else "porch" for f in S.footings() if f["kind"] == "house" or not f.get("uplift"))
    conn = [("Girder saddle, 3-ply: 3/16 HDG, 4-7/8\" inside", "girder to every house pier; HDG shims; set on non-shrink grout to the laser", sad["house"], "2 - 1/2\" through-bolts"),
            ("Girder saddle, 2-ply: 3/16 HDG, 3-1/4\" inside", "porch girders to porch piers (not under posts); HDG shims; on grout", sad["porch"], "2 - 1/2\" through-bolts")]
    for nom, q in sorted(cnt.items(), key=lambda kv: -kv[1]):
        where = " / ".join(n_.split("(", 1)[1].rstrip(")") if "(" in n_ else n_ for n_ in names[nom])
        if nom == "5/8 J-bolt":                      # the model's name carries the washer note in brackets
            where = f"sill to the grouted bond beam @ {S.BOLT_OC / 12:.0f} ft, slotted 3 x 4-1/2 washers; one in each crawl door jamb cell"
        elif nom == "5/8 all-thread":
            where = "hold-down rods, 2 pieces each: the lower cast in the footing (nut on a plate washer 5 in. up), up a grouted cell; the upper in after the wall is up"
        elif nom == "5/8 coupler nut":
            where = "joins each hold-down rod's two pieces, 2 in. under the subfloor"
        elif nom == "Simpson " + S.HD_SEG:
            where = "east wall shear-segment end posts beside its three openings, on the 5/8 in. rods"
        elif nom == "Simpson " + S.HOLDDOWN:
            where = "west face of each porch beam's 3-ply corner post, on the 5/8 in. rod"
        conn.append((nom.replace("Simpson ", "").replace("FastenMaster ", ""), where, q, "see S-7"))
    import textwrap
    conn = [(a, "\n".join(textwrap.wrap(b, 62)), q, f) for (a, b, q, f) in conn]
    y = col_table(0.8, y - 0.6, "CONNECTORS (115 mph wind: tie roof to walls to floor to the foundation)",
                  ["Connector", "Where", "Qty", "Fasteners"], conn, [2.75, 4.0, 0.45, 1.3], size=7, rowh=0.18)

    # lumber: the purchase list counted from the 3D model (scripts/model.py), so the sheet and the model agree
    lum = [(m, u.replace(" (short pieces nested)", ", short cuts nested"), q) for (m, u, q) in MD.lumber_schedule()]
    lum.append(("Porch trusses (stock 32 ft, 6/12, raised heel)", "PT / GE2 (S-3)", f"{len(S.TRUSS_XS) - 1} / 1"))
    # siding girts are not in the 3D model: counted from the siding area, the same way as the cost estimate
    wall_sf = 2 * (S.L + S.D) / 12 * 10.0 + 2 * 128 - 230
    lum.append(("1x4 PT siding girts @ 24\"", "16 ft, kerfed on the back *", math.ceil(wall_sf / 2 / 16 * 1.1)))
    half = (len(lum) + 1) // 2
    r.text(sh.X(0.8), sh.Y(y - 0.55), "LUMBER AND SHEET GOODS (counted from the 3D model, no spares added)", size=10, weight="bold", ha="left")
    yl = min(sh.table(["Material", "Stock", "Qty"], lum[:half], x0=0.8, y=y - 0.85, size=7, widths=[1.75, 1.9, 0.45], rowh=0.165),
             sh.table(["Material", "Stock", "Qty"], lum[half:], x0=5.0, y=y - 0.85, size=7, widths=[1.75, 1.9, 0.45], rowh=0.165))
    r.text(sh.X(0.8), sh.Y(yl - 0.08), "* Girts: not in the 3D model; counted from the siding area (as the cost estimate). 1x4 PT, level at 24 in. o.c. over the house wrap,",
           size=7, ha="left")
    r.text(sh.X(0.8), sh.Y(yl - 0.24), "screwed through the OSB into the studs, kerfed on the back every 16 in. so water behind them drains (S-4 walls note 3).", size=7, ha="left")

    # design basis and checks (right column of the drawing area)
    xr = 10.3
    basis = [
        ("Code", "IRC 2021 prescriptive framing; NDS 2018 for beams"),
        ("Wind", "115 mph ultimate, exposure C (open country)"),
        ("Uplift path", "H2.5A rafters (H10A porch trusses); OSB nailed as uplift\nsheathing (SDPWS 4.4) top plate to sill; CMSTC16 corners;\nsill J-bolted to the grouted bond beam of the stem wall"),
        ("Snow / roof live", "5 psf ground snow; 20 psf roof live governs"),
        ("Seismic", "Design Category A"),
        ("Roof", f"{S.ROOF:g} psf (15 dead + 20 live)"),
        ("Ceiling / attic", f"{S.CEIL:g} psf (10 dead + 20 limited storage)"),
        ("Floor", f"{S.FLOOR:g} psf (15 dead + 40 live)"),
        ("Porch decks", f"{S.DECK:g} psf (10 dead + 40 live)"),
        ("Soil", f"{S.Q_ALLOW:,.0f} psf allowable; wall footing {d.ft_in4(-S.STEM_FTG_BOT)}, pier footings {d.ft_in4(-S.FTG_BOT)} down"),
        ("Lumber", "Southern Pine No. 2 (2013+ values; No. 1 for the master\nsuite's ceiling joists); LVL 2.0E; glulam 24F-V4 DF"),
    ]
    yb = col_table(xr, 16.9, "DESIGN BASIS", ["Item", "Value"], basis, [1.5, 4.5], size=6.6)
    import textwrap as _tw
    rows = [("\n".join(_tw.wrap(c[0], 30)), "\n".join(_tw.wrap(c[1], 84)), f"{c[2] * 100:.0f}%", f"{c[3] * 100:.0f}%" if c[3] else "-") for c in S.checks()]
    yb = col_table(xr, yb - 0.4, "MEMBER CHECKS (stress / allowable; under 100% passes)",
                   ["Member", "Size and load", "Ratio *", "Shear"], rows, [1.7, 4.3, 0.65, 0.6], size=6.2, rowh=0.19)
    r.text(sh.X(xr), sh.Y(yb - 0.05), "* bending for members; soil bearing, bolt shear or uplift for the stem wall rows, as named.", size=7, ha="left")
    yb -= 0.2
    rh, rp = S.lvl_reactions()
    loads = [
        ("Rafter + joist at the wall", f"{S.rafter_reaction():,.0f} lb per 16 in.; porch truss {S.truss_reaction(True):,.0f} lb each end"),
        ("Great room beam ends", f"{S.gr_beam()[2]:,.0f} lb on each post (west over a G2A pier, east on the stem wall)"),
        ("Bearing wall line load", f"{S.line_loads()['G1']:,.0f} plf on the front and back stem walls"),
        ("Inside girder line load", f"{S.line_loads()['G2']:,.0f} plf on G2 and G3; {S.line_loads()['G2A']:,.0f} plf on G2A"),
        ("East porch beam ends", f"{rh:,.0f} lb at the house corner, {rp:,.0f} lb at the post"),
        ("Heaviest pier", (lambda f: f"{f['load']:,.0f} lb, {f['mark']} ({f['ftg']}) under an east porch corner post" if f["line"] == "EP"
                           else f"{f['load']:,.0f} lb, {f['mark']} on {f['line']}")(max(S.footings(), key=lambda f: f["load"]))),
    ]
    col_table(xr, yb - 0.4, "KEY LOADS (service)", ["Load", "Value"], loads, [2.0, 4.4], size=6.4)

    sh.head("WHAT THIS SHEET IS")
    sh.notes([
        "Schedules for the Option C structure: every exterior\nopening's header, the hardware that ties the house\ntogether for wind, a rough framing takeoff, the loads\nand the member checks behind the sizes on S-1 to S-4.",
        "Member sizes follow IRC tables where one applies; the\nbeams outside the tables (girders, porch beams) are\nchecked with the NDS as listed.",
        "Load path in wind: R-panel to sheathing to rafters,\nH2.5A to the plates (H10A on the porch beams), OSB\nfrom the top plate down over the rim to the sill,\nJ-bolts into the grouted bond beam, the block wall\nand its footing. Sideways: roof to the end walls (A35s\nat the gable frames), OSB shear walls to the floor and\nthe sill bolts.",
        "The outside walls stand on a block stem wall (S-1,\nF-1 to F-5); the inside girders, piers, saddles and\npost bases are the Cozy Cabin's details."
    ])
    sh.save(out, "S-5_Structural_Schedules", pdf)


def main(out):
    os.makedirs(out, exist_ok=True)
    with PdfPages(os.path.join(out, "Structure_Option_C.pdf")) as pdf:
        sheet_foundation(out, pdf)
        import make_foundation as MF            # F-1 .. F-5 (foundation details) follow S-1 in the set
        MF.draw_all(out, pdf)
        sheet_floor(out, pdf)
        sheet_roof(out, pdf)
        sheet_sections(out, pdf)
        sheet_schedules(out, pdf)
    print("wrote", out)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "plans/structure")
