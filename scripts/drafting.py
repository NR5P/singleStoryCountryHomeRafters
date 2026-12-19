"""Small drafting library: a Plan holds walls, rooms, doors, windows, fixtures and porches in inches;
render() draws it on a matplotlib axes; sheet() lays out a 24 x 18 sheet with a title block.

Coordinates: x runs west to east, y runs south (front) to north (back). Interior walls are given by their
centerlines. Exterior walls are EXT thick, inside the house outline.
"""
import math

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Ellipse, Circle, Arc, FancyBboxPatch, Polygon
from matplotlib.transforms import Affine2D

EXT = 6.5      # 7/16 sheathing + 2x6 + 1/2 drywall
INT = 4.5      # 2x4 + 1/2 drywall both sides
H = INT / 2

WALL_EXT = "#2b2b2b"
WALL_INT = "#555555"
FIX = "#222222"
FURN = "#a0a0a0"

WINDOW_TYPES = {
    "A": "4'-0\" x 5'-0\" single-hung",
    "B": "3'-0\" x 5'-0\" single-hung, egress: 5.7 sf net clear by the maker's data",
    "C": "4'-0\" x 3'-6\" over the kitchen sink",
    "D": "2'-0\" x 3'-0\" tempered obscure glass (in the shower, R308.4.5)",
}


def ft_in(v):
    v = round(v * 2) / 2
    f = int(v // 12)
    i = v - f * 12
    istr = f"{int(i)}-1/2" if i != int(i) else f"{int(i)}"
    return f"{f}'-{istr}\""


def ft(v):
    """whole-foot label, for overall sizes"""
    return f"{v / 12:g}'"


class Plan:
    def __init__(self, key, name, tagline, L, D, span_note=None):
        self.key, self.name, self.tagline = key, name, tagline
        self.L, self.D = float(L), float(D)
        self.walls = []          # interior wall rectangles
        self.rooms = []
        self.windows = []
        self.doors = []
        self.items = []          # (kind, x, y, facing, kw)
        self.porches = []
        self.labels = []
        self.dims_h = []         # (xs, y, size)
        self.dims_v = []
        self.highlights = []
        self.notes = []
        self.span_note = span_note
        self.extra_areas = []    # (label, sqft)

    # ---- walls
    def wx(self, x, y0, y1):
        self.walls.append((x - H, y0 - H, x + H, y1 + H))

    def wy(self, y, x0, x1):
        self.walls.append((x0 - H, y - H, x1 + H, y + H))

    def wrect(self, x0, y0, x1, y1):
        self.walls.append((x0, y0, x1, y1))

    # ---- rooms
    def room(self, name, x0, y0, x1, y1, at=None, size=True, big=False, small=False):
        self.rooms.append(dict(name=name, r=(x0, y0, x1, y1), at=at, size=size, big=big, small=small))

    def clear(self, r):
        """the room's clear size: each side's actual wall half-thickness (2x6 plumbing walls are thicker)"""
        x0, y0, x1, y1 = r

        def half(v, vertical, lo, hi):
            hs = []
            for w in self.walls:
                if vertical and abs((w[0] + w[2]) / 2 - v) < 1.0 and (w[3] - w[1]) > (w[2] - w[0]) and min(w[3], hi) - max(w[1], lo) > 6:
                    hs.append((w[2] - w[0]) / 2)
                if not vertical and abs((w[1] + w[3]) / 2 - v) < 1.0 and (w[2] - w[0]) > (w[3] - w[1]) and min(w[2], hi) - max(w[0], lo) > 6:
                    hs.append((w[3] - w[1]) / 2)
            return max(hs) if hs else H
        a = x0 + (EXT if x0 == 0 else half(x0, True, y0, y1))
        b = x1 - (EXT if x1 == self.L else half(x1, True, y0, y1))
        c = y0 + (EXT if y0 == 0 else half(y0, False, x0, x1))
        d = y1 - (EXT if y1 == self.D else half(y1, False, x0, x1))
        return a, c, b, d

    # ---- openings
    def win(self, side, c, w, mark):
        self.windows.append((side, c, w, mark))

    def door(self, orient, c, a, b, hinge="a", swing=1, kind="swing"):
        self.doors.append(dict(orient=orient, c=c, a=a, b=b, hinge=hinge, swing=swing, kind=kind))

    def fx(self, kind, x, y, facing="N", **kw):
        self.items.append((kind, x, y, facing, kw))

    def porch(self, r, name, posts=(), steps=(), note=None):
        self.porches.append(dict(r=r, name=name, posts=posts, steps=steps, note=note))

    def label(self, x, y, s, size=7, weight="bold", c="#111"):
        self.labels.append((x, y, s, size, weight, c))

    def dim_h(self, xs, y, size=7.5):
        self.dims_h.append((xs, y, size))

    def dim_v(self, ys, x, size=7.5):
        self.dims_v.append((ys, x, size))

    @property
    def heated(self):
        return self.L * self.D / 144.0

    def porch_area(self):
        return sum((p["r"][2] - p["r"][0]) * (p["r"][3] - p["r"][1]) / 144.0 for p in self.porches
                   if "STOOP" not in p["name"])

    def extents(self):
        xs = [0, self.L]
        ys = [0, self.D]
        for p in self.porches:
            xs += [p["r"][0], p["r"][2]]
            ys += [p["r"][1], p["r"][3]]
        return min(xs), min(ys), max(xs), max(ys)


# ====================================================================== rendering
class R:
    """renderer state for one axes"""

    def __init__(self, ax, plan, fs=1.0, lw=1.0, furniture=True, dims=True, tags=True):
        self.ax, self.p, self.fs, self.lwm = ax, plan, fs, lw
        self.furniture, self.show_dims, self.tags = furniture, dims, tags
        self.min_pt = 0.0          # smallest font size drawn (points); a sheet sets it so no text prints under ~3/32 in.

    def rect(self, x0, y0, x1, y1, fc="none", ec=FIX, lw=0.7, ls="-", z=3, tr=None):
        kw = {}
        if tr is not None:
            kw["transform"] = tr
        self.ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc=fc, ec=ec, lw=lw * self.lwm, ls=ls, zorder=z, **kw))

    def line(self, pts, c=FIX, lw=0.7, ls="-", z=4, tr=None):
        xs, ys = zip(*pts)
        kw = {}
        if tr is not None:
            kw["transform"] = tr
        self.ax.plot(xs, ys, color=c, lw=lw * self.lwm, ls=ls, zorder=z, solid_capstyle="butt", **kw)

    def text(self, x, y, s, size=8, weight="normal", ha="center", va="center", c="#111", z=9, rot=0, style="normal"):
        self.ax.text(x, y, s, fontsize=max(size * self.fs, self.min_pt), fontweight=weight, ha=ha, va=va, color=c, zorder=z,
                     rotation=rot, fontstyle=style, family="DejaVu Sans")

    def cut(self, x0, y0, x1, y1):
        self.rect(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1), fc="white", ec="white", lw=0.2, z=6)


ROT = {"N": 0, "S": 180, "E": -90, "W": 90}


def _local(x, y, facing):
    a = math.radians(ROT[facing])
    ca, sa = math.cos(a), math.sin(a)
    return lambda px, py: (x + px * ca - py * sa, y + px * sa + py * ca)


def draw_item(r, kind, x, y, facing, kw):
    ax = r.ax
    tr = Affine2D().rotate_deg(ROT[facing]).translate(x, y) + ax.transData
    P = _local(x, y, facing)
    furn = kind in ("bed", "sofa", "chair", "ctable", "table", "tv", "dresser", "car", "piano", "buffet")
    if furn and not r.furniture:
        return
    ec = FURN if furn else FIX
    lw = 0.5 if furn else 0.7

    def rect(x0, y0, x1, y1, fc="white", ls="-", z=None, e=None, w=None):
        r.rect(x0, y0, x1, y1, fc=fc, ec=e or ec, lw=w or lw, ls=ls, z=z or (2 if furn else 4), tr=tr)

    def ell(cx, cy, w, h, z=5):
        ax.add_patch(Ellipse((cx, cy), w, h, fc="white", ec=ec, lw=lw * r.lwm, zorder=z, transform=tr))

    def circ(cx, cy, rad, fc="white", z=5, e=None, w=None):
        ax.add_patch(Circle((cx, cy), rad, fc=fc, ec=e or ec, lw=(w or lw) * r.lwm, zorder=z, transform=tr))

    def lbl(px, py, s, size=5, weight="normal", c="#333", rot=0):
        if r.fs < 0.75 and size < 6:
            return
        tx, ty = P(px, py)
        r.text(tx, ty, s, size=size, weight=weight, c=c, rot=rot)

    if kind == "toilet":
        rect(-10, 0, 10, 8)
        ell(0, 18, 15, 19)
    elif kind == "vanity":
        w = kw.get("w", 36)
        rect(-w / 2, 0, w / 2, 22, fc="#f6f6f6")
        n = kw.get("sinks", 1)
        for i in range(n):
            cx = -w / 2 + w * (i + 0.5) / n
            ell(cx, 11, 14, 12)
    elif kind == "shower":
        w, d = kw.get("w", 60), kw.get("d", 36)
        rect(-w / 2, 0, w / 2, d)
        r.line([(-w / 2, 0), (w / 2, d)], c="#888", lw=0.35, tr=tr)
        r.line([(-w / 2, d), (w / 2, 0)], c="#888", lw=0.35, tr=tr)
        circ(kw.get("drain", 0.0), d / 2, 2)            # drain (an end-drain base has it off centre)
        r.line([(-w / 2, d), (w / 2, d)], c="#5d86a8", lw=1.5, tr=tr, z=6)
        lbl(0, d / 2 + 7, "SHOWER", size=4.8)
    elif kind == "tub":
        w, d = kw.get("w", 60), kw.get("d", 30)
        rect(-w / 2, 0, w / 2, d)
        ax.add_patch(FancyBboxPatch((-w / 2 + 3, 3), w - 6, d - 6, boxstyle="round,pad=0,rounding_size=7",
                                    fc="white", ec=FIX, lw=0.7 * r.lwm, zorder=5, transform=tr))
        lbl(0, d / 2, kw.get("label", "TUB / SHOWER"), size=4.6)
    elif kind == "counter":
        w, d = kw.get("w", 48), kw.get("d", 25)
        rect(-w / 2, 0, w / 2, d, fc="#f4f4f4", z=3)
    elif kind == "range":
        rect(-15, 0, 15, 25, z=4)
        for dx in (-7, 7):
            for dy in (7, 18):
                circ(dx, dy, 4, fc="none")
    elif kind == "sink2":
        rect(-16.5, 2, 16.5, 22, z=5)
        rect(-15, 4, -1, 20, z=6)
        rect(1, 4, 15, 20, z=6)
    elif kind == "dw":
        rect(-12, 0, 12, 25, fc="none", ls=(0, (2, 1.5)), z=5)
        lbl(0, 12.5, "DW", size=4.6)
    elif kind == "fridge":
        rect(-18, 0, 18, 30, z=4)
        lbl(0, 15, "REF", size=5.5, weight="bold")
    elif kind == "tallcab":
        w = kw.get("w", 24)
        rect(-w / 2, 0, w / 2, 25, fc="#e8e8e8", z=4)
        lbl(0, 12.5, kw.get("label", "PANTRY"), size=4.2)
    elif kind == "wd" and kw.get("stacked"):
        rect(-13.5, 0, 13.5, 30, z=4)
        r.line([P(-13.5, 0), P(13.5, 30)], lw=0.4, tr=None, z=4) if False else None
        lbl(0, 15, "W/D", size=5.5, weight="bold")
    elif kind == "wd":
        rect(-27, 0, 0, 28, z=4)
        rect(0, 0, 27, 28, z=4)
        lbl(-13.5, 14, "D", size=6, weight="bold")
        lbl(13.5, 14, "W", size=6, weight="bold")
    elif kind == "utilsink":
        rect(-12, 0, 12, 22, fc="#f6f6f6", z=4)
        ell(0, 11, 14, 12)
    elif kind == "wh":
        circ(0, 12, 11, w=0.9)
        lbl(0, 12, "WH", size=5.2, weight="bold", c="#111")
    elif kind == "ah":
        rect(-12, 1, 12, 23, w=0.9, z=5)
        lbl(0, 12, "AH", size=5.2, weight="bold", c="#111")
    elif kind == "rod":
        w, d = kw.get("w", 48), kw.get("d", 24)
        rect(-w / 2, 0, w / 2, d, fc="none", e="#777", w=0.45, ls=(0, (4, 2)), z=3)
        r.line([(-w / 2 + 2, d / 2), (w / 2 - 2, d / 2)], lw=0.6, ls=(0, (8, 2, 1, 2)), tr=tr)
    elif kind == "shelf":
        w, d = kw.get("w", 48), kw.get("d", 14)
        rect(-w / 2, 0, w / 2, d, fc="none", e="#777", w=0.45, ls=(0, (4, 2)), z=3)
        # the label runs along the shelf, and only where it fits
        fx = max(4.2 * r.fs, r.min_pt) / 72.0 * 7 * 0.72 * (64 if r.min_pt else 48)
        if fx < w or not r.min_pt:
            lbl(0, d / 2, "SHELVES", size=4.2, rot=0 if facing in ("N", "S") else 90)
    elif kind == "bed":
        w, l = kw.get("w", 60), kw.get("l", 80)
        rect(-w / 2, 0, w / 2, l)
        rect(-w / 2 + 4, 3, -2, 14)
        rect(2, 3, w / 2 - 4, 14)
        r.line([(-w / 2, 30), (w / 2, 30)], c=FURN, lw=0.5, tr=tr, z=2)
    elif kind == "dresser":
        w = kw.get("w", 50)
        rect(-w / 2, 0, w / 2, 20)
    elif kind == "sofa":
        w = kw.get("w", 84)
        rt = kw.get("ret")
        if rt:                                    # an L sectional: the return (chaise) on the +x end, coming forward to rt
            rect(-w / 2, 0, w / 2, 36)
            rect(w / 2 - 36, 36, w / 2, rt)
            rect(-w / 2 + 8, 0, w / 2 - 11, 11)
            rect(w / 2 - 11, 0, w / 2, rt - 8)
        else:
            rect(-w / 2, 0, w / 2, 36)
            rect(-w / 2 + 8, 0, w / 2 - 8, 11)
    elif kind == "chair":
        ax.add_patch(FancyBboxPatch((-16, -16), 32, 32, boxstyle="round,pad=0,rounding_size=4", fc="none",
                                    ec=FURN, lw=0.5 * r.lwm, zorder=2, transform=tr))
    elif kind == "ctable":
        w, d = kw.get("w", 40), kw.get("d", 40)
        rect(-w / 2, -d / 2, w / 2, d / 2, fc="none")
    elif kind == "table":
        w, d = kw.get("w", 72), kw.get("d", 42)     # w along local x
        rect(-w / 2, -d / 2, w / 2, d / 2, fc="none")
        n = max(1, int(w // 26))
        for i in range(n):
            cx = -w / 2 + w * (i + 0.5) / n
            rect(cx - 8, d / 2 + 3, cx + 8, d / 2 + 14, fc="none")
            rect(cx - 8, -d / 2 - 14, cx + 8, -d / 2 - 3, fc="none")
    elif kind == "tv":
        w = kw.get("w", 50)
        rect(-w / 2, 0, w / 2, 5, fc="#ddd")
    elif kind == "island":
        w, d = kw.get("w", 72), kw.get("d", 42)
        rect(-w / 2, -d / 2, w / 2, d / 2, fc="#f4f4f4", z=3)
        lbl(0, 0, kw.get("label", "ISLAND"), size=4.8)
        n = kw.get("stools", 0)
        for i in range(n):
            cx = -w / 2 + w * (i + 0.5) / n
            if r.furniture:
                ax.add_patch(Circle((cx, -d / 2 - 11), 6.5, fc="none", ec=FURN, lw=0.5 * r.lwm, zorder=2,
                                    transform=tr))
    elif kind == "woodstove":
        rect(-27, 0, 27, 56, fc="#e9e4dc", z=3)                       # non-combustible hearth pad
        for k in range(-24, 27, 6):
            r.line([P(k, 0), P(min(27, k + 6), 6)], lw=0.2, z=3.5)
        rect(-11, 14, 11, 36, fc="#555", z=4)                          # stove body
        if r.fs >= 0.75:
            ax.add_patch(Circle((0, 21.5), 3.3, fc="#999", ec="#222", lw=0.4, zorder=5, transform=tr))
        lbl(0, 46, "WOOD STOVE", size=4.6, c="#333")
    elif kind == "piano":
        rect(-30, 0, 30, 28)
        rect(-29, 22, 29, 28, fc="#eee")          # keyboard edge
        lbl(0, 11, "PIANO", size=5, c="#777")
        rect(-18, 36, 18, 50)                     # bench
    elif kind == "buffet":
        rect(-30, 0, 30, 21)
        lbl(0, 10.5, "BUFFET", size=4.6, c="#777")
    elif kind == "car":
        ax.add_patch(FancyBboxPatch((-36, 0), 72, 186, boxstyle="round,pad=0,rounding_size=14", fc="none",
                                    ec=FURN, lw=0.6 * r.lwm, zorder=2, transform=tr))
    elif kind == "grille":
        rect(-14, -3, 14, 6, z=8)
        for k in range(-12, 14, 4):
            r.line([(k, -3), (k, 6)], lw=0.3, tr=tr, z=9)
    elif kind == "beamabove":                      # a beam overhead (rafter study): dashed outline, its name along it
        w, l = kw.get("w", 5.125), kw.get("l", 280)
        rect(-w / 2, 0, w / 2, l, fc="none", ls=(0, (6, 3)), w=0.9, z=8)
        lbl(-w / 2 - 5.5, l / 2, kw.get("label", "BEAM ABOVE"), size=4.8, c="#333", rot=0 if facing in ("E", "W") else 90)
    elif kind == "attic":
        w, l = kw.get("w", 25), kw.get("l", 54)
        rect(-w / 2, 0, w / 2, l, fc="none", ls=(0, (3, 2)), w=0.6, z=8)
        r.line([(-w / 2, 0), (w / 2, l)], lw=0.35, ls=(0, (3, 2)), tr=tr, z=8)
        r.line([(-w / 2, l), (w / 2, 0)], lw=0.35, ls=(0, (3, 2)), tr=tr, z=8)
    else:
        raise ValueError(kind)


def render(ax, p, fs=1.0, lw=1.0, furniture=True, dims=True, tags=True, room_pt=None, min_pt=0.0, label_at=None):
    """room_pt: draw room names, sizes and labels at least this size (points), wrapping a name that would not fit
    its room; min_pt: the smallest text drawn; label_at: {room or label text: dict(at=(x, y), rot=deg)} overrides"""
    label_at = label_at or {}
    r = R(ax, p, fs, lw, furniture, dims, tags)
    r.min_pt = min_pt
    L, D = p.L, p.D

    # porches
    for po in p.porches:
        x0, y0, x1, y1 = po["r"]
        r.rect(x0, y0, x1, y1, fc="#f4f1ea", ec="#555", lw=0.8, z=1)
        horiz = (x1 - x0) >= (y1 - y0)
        if horiz:
            yy = y0 + 6
            while yy < y1 - 3:
                r.line([(x0 + 2, yy), (x1 - 2, yy)], c="#dcd6c8", lw=0.3, z=1.5)
                yy += 6
        else:
            xx = x0 + 6
            while xx < x1 - 3:
                r.line([(xx, y0 + 2), (xx, y1 - 2)], c="#dcd6c8", lw=0.3, z=1.5)
                xx += 6
        for (px, py) in po["posts"]:
            r.rect(px - 3, py - 3, px + 3, py + 3, fc="#555", ec="#555", lw=0.5, z=2)
        for (sx0, sy0, sx1, sy1) in po["steps"]:
            r.rect(sx0, sy0, sx1, sy1, fc="#ece7dc", ec="#666", lw=0.5, z=1)
            # tread lines every 11 in. across the short direction
            if (sx1 - sx0) > (sy1 - sy0):
                yy = sy0 + 11
                while yy < sy1 - 1:
                    r.line([(sx0, yy), (sx1, yy)], c="#666", lw=0.4, z=1.2)
                    yy += 11
            else:
                xx = sx0 + 11
                while xx < sx1 - 1:
                    r.line([(xx, sy0), (xx, sy1)], c="#666", lw=0.4, z=1.2)
                    xx += 11
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        txt = po["name"] + f"\n{ft(x1 - x0)} x {ft(y1 - y0)}" if horiz else po["name"] + f"\n{ft(y1 - y0)} x {ft(x1 - x0)}"
        if po.get("note"):
            txt += "\n" + po["note"]
        r.text(cx, cy, txt, size=8 if "STOOP" not in po["name"] else 6, weight="bold", c="#4a4a4a",
               rot=0 if horiz or (x1 - x0) > 100 else 90)

    # walls
    for (x0, y0, x1, y1) in [(0, 0, L, EXT), (0, D - EXT, L, D), (0, 0, EXT, D), (L - EXT, 0, L, D)]:
        r.rect(x0, y0, x1, y1, fc=WALL_EXT, ec=WALL_EXT, lw=0.3, z=5)
    for (x0, y0, x1, y1) in p.walls:
        r.rect(x0, y0, x1, y1, fc=WALL_INT, ec=WALL_INT, lw=0.3, z=5)

    # windows
    for (side, c, w, mark) in p.windows:
        a, b = c - w / 2, c + w / 2
        if side == "F":
            x0, y0, x1, y1 = a, 0, b, EXT
        elif side == "B":
            x0, y0, x1, y1 = a, D - EXT, b, D
        elif side == "L":
            x0, y0, x1, y1 = 0, a, EXT, b
        else:
            x0, y0, x1, y1 = L - EXT, a, L, b
        r.rect(x0, y0, x1, y1, fc="white", ec=FIX, lw=0.6, z=6)
        if side in "FB":
            r.line([(x0, (y0 + y1) / 2), (x1, (y0 + y1) / 2)], lw=0.6, z=7)
            tx, ty = c, (-13 if side == "F" else D + 13)
        else:
            r.line([((x0 + x1) / 2, y0), ((x0 + x1) / 2, y1)], lw=0.6, z=7)
            tx, ty = (-13 if side == "L" else L + 13), c
        if r.tags:
            ax.add_patch(Circle((tx, ty), 6.5, fc="white", ec="#333", lw=0.6 * r.lwm, zorder=9))
            r.text(tx, ty, mark, size=6.2, weight="bold", z=10)

    # doors
    for d in p.doors:
        draw_door(r, d)

    # fixtures and furniture
    for (kind, x, y, facing, kw) in p.items:
        draw_item(r, kind, x, y, facing, kw)

    # room labels
    for rm in p.rooms:
        x0, y0, x1, y1 = rm["r"]
        cx, cy = rm["at"] if rm["at"] else ((x0 + x1) / 2, (y0 + y1) / 2)
        name = rm["name"]
        ov = label_at.get(name, {})
        cx, cy = ov.get("at", (cx, cy))
        if room_pt:
            # larger text: break a name onto two lines when it is wider than the room
            a, c_, b, d_ = p.clear(rm["r"])
            pt = room_pt - 0.5 if rm["small"] else (room_pt + 2.5 if rm["big"] else room_pt)
            if " " in name and "\n" not in name and len(name) * 0.66 * pt / 72 * 64 > (b - a) - 4:
                name = name.replace(" ", "\n", 1)
            if rm["small"]:
                r.text(cx, cy, name, size=pt, weight="bold", rot=ov.get("rot", 0))
                continue
            nl = name.count("\n")
            off = (9 if rm["big"] else 7) + nl * 4.5
            if rm["size"] and ov.get("stack"):
                # a narrow spot: name and size each on two lines
                r.text(cx, cy + 11, name.replace(" ", "\n").replace("\n\n", "\n"), size=pt, weight="bold")
                r.text(cx, cy - 11, f"{ft_in(b - a)}\nx {ft_in(d_ - c_)}", size=room_pt)
                continue
            if rm["size"]:
                r.text(cx, cy + off, name, size=pt, weight="bold")
                r.text(cx, cy - off + nl * 4.5, f"{ft_in(b - a)} x {ft_in(d_ - c_)}", size=room_pt)
            else:
                r.text(cx, cy, name, size=pt, weight="bold")
            continue
        if rm["small"]:
            r.text(cx, cy, name, size=5.2, weight="bold")
            continue
        size = 10 if rm["big"] else 6.8
        if rm["size"]:
            a, c_, b, d_ = p.clear(rm["r"])
            off = 7 if rm["big"] else 5
            r.text(cx, cy + off, name, size=size, weight="bold")
            r.text(cx, cy - off, f"{ft_in(b - a)} x {ft_in(d_ - c_)}", size=size - 2.6)
        else:
            r.text(cx, cy, name, size=size, weight="bold")
    for (x, y, s, size, weight, c) in p.labels:
        x, y = label_at.get(s, {}).get("at", (x, y))
        r.text(x, y, s, size=max(size, room_pt or 0), weight=weight, c=c)

    if r.show_dims:
        for (xs, y, size) in p.dims_h:
            dim_h(r, xs, y, size)
        for (ys, x, size) in p.dims_v:
            dim_v(r, ys, x, size)
    return r


def draw_door(r, d):
    p = r.p
    o, c, a, b = d["orient"], d["c"], d["a"], d["b"]
    kind, hinge, swing = d["kind"], d["hinge"], d["swing"]
    t = INT
    # exterior walls: centre the opening in the exterior wall
    if o == "h" and c in (0, p.D):
        t = EXT
        c = EXT / 2 if c == 0 else p.D - EXT / 2
    if o == "v" and c in (0, p.L):
        t = EXT
        c = EXT / 2 if c == 0 else p.L - EXT / 2
    w = b - a

    def P(u, v):
        """u along the wall, v across it"""
        return (u, v) if o == "h" else (v, u)

    # cut + jambs
    x0, y0 = P(a, c - t / 2)
    x1, y1 = P(b, c + t / 2)
    r.cut(x0, y0, x1, y1)
    for u in (a, b):
        r.line([P(u, c - t / 2), P(u, c + t / 2)], lw=0.6, z=7)

    if kind == "swing" or kind == "french":
        leaves = [(a, 1, w), ] if hinge == "a" else [(b, -1, w)]
        if kind == "french":
            leaves = [(a, 1, w / 2), (b, -1, w / 2)]
        for (hu, dirn, lw_) in leaves:
            hv = c + swing * t / 2
            tip = P(hu, hv + swing * lw_)
            r.line([P(hu, hv), tip], lw=1.0, z=7)
            # arc from closed position (along wall) to open
            cx, cy = P(hu, hv)
            if o == "h":
                a0 = 0 if dirn > 0 else 180
                a1 = 90 if swing > 0 else 270
            else:
                a0 = 90 if dirn > 0 else 270
                a1 = 0 if swing > 0 else 180
            lo, hi = sorted([a0, a1])
            if hi - lo > 180:
                lo, hi = hi, lo + 360
            r.ax.add_patch(Arc((cx, cy), 2 * lw_, 2 * lw_, theta1=lo, theta2=hi, color=FIX, lw=0.45 * r.lwm, zorder=7))
    elif kind == "pocket":
        # leaf half drawn out of the pocket, pocket dashed inside the wall on the hinge side
        if hinge == "a":
            r.line([P(a - w * 0.5, c), P(a + w * 0.5, c)], lw=1.4, z=8)
            r.line([P(a - w, c), P(a, c)], lw=0.6, ls=(0, (3, 2)), z=8)
        else:
            r.line([P(b - w * 0.5, c), P(b + w * 0.5, c)], lw=1.4, z=8)
            r.line([P(b, c), P(b + w, c)], lw=0.6, ls=(0, (3, 2)), z=8)
    elif kind == "bifold":
        n = 4 if w > 40 else 2
        pw = w / n
        for i in range(n):
            ua = a + i * pw
            peak = 0.45 * pw * swing
            if i % 2 == 0:
                r.line([P(ua, c), P(ua + pw, c + peak)], lw=0.8, z=8)
            else:
                r.line([P(ua, c + peak), P(ua + pw, c)], lw=0.8, z=8)
    elif kind == "bypass":
        mid = (a + b) / 2
        r.line([P(a, c - 1.2), P(mid + 3, c - 1.2)], lw=1.0, z=8)
        r.line([P(mid - 3, c + 1.2), P(b, c + 1.2)], lw=1.0, z=8)
    elif kind == "slider":
        mid = (a + b) / 2
        x0, y0 = P(a, c - 2.2)
        x1, y1 = P(mid + 2, c - 0.4)
        r.rect(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1), fc="white", lw=0.6, z=7)
        x0, y0 = P(mid - 2, c + 0.4)
        x1, y1 = P(b, c + 2.2)
        r.rect(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1), fc="white", lw=0.6, z=7)
    elif kind == "opening":
        r.line([P(a, c), P(b, c)], lw=0.4, ls=(0, (2, 2)), z=7)
    elif kind == "overhead":
        r.line([P(a, c + t / 2 + 4), P(b, c + t / 2 + 4)], lw=0.5, ls=(0, (6, 3)), z=7)


def dim_h(r, xs, y, size):
    for x in xs:
        r.line([(x, y + (14 if y < 0 else -14)), (x, y + (5 if y < 0 else -5) * -1)], c="#333", lw=0.4, z=4)
        r.line([(x - 4, y - 4), (x + 4, y + 4)], c="#333", lw=0.9, z=4)
    r.line([(xs[0] - 8, y), (xs[-1] + 8, y)], c="#333", lw=0.5, z=4)
    for a, b in zip(xs[:-1], xs[1:]):
        r.text((a + b) / 2, y + 7, ft_in(b - a), size=size, va="bottom")


def dim_v(r, ys, x, size):
    for y in ys:
        r.line([(x + (14 if x < 0 else -14), y), (x + (5 if x < 0 else -5) * -1, y)], c="#333", lw=0.4, z=4)
        r.line([(x - 4, y - 4), (x + 4, y + 4)], c="#333", lw=0.9, z=4)
    r.line([(x, ys[0] - 8), (x, ys[-1] + 8)], c="#333", lw=0.5, z=4)
    for a, b in zip(ys[:-1], ys[1:]):
        r.text(x - 7, (a + b) / 2, ft_in(b - a), size=size, rot=90, va="bottom")


def north_arrow(r, x, y, size=1.0):
    s = 22 * size
    r.ax.add_patch(Polygon([(x, y + s), (x - s * 0.45, y - s * 0.6), (x, y - s * 0.25)], closed=True, fc="#222",
                           ec="#222", lw=0.5, zorder=9))
    r.ax.add_patch(Polygon([(x, y + s), (x + s * 0.45, y - s * 0.6), (x, y - s * 0.25)], closed=True, fc="white",
                           ec="#222", lw=0.5, zorder=9))
    r.text(x, y + s + 11 * size, "N", size=10 * size, weight="bold")


# ====================================================================== title block (every sheet in the set)
ISSUE_DATE = "2026-12-17"
ISSUE_NOTE = "Owner-builder set: verify with the building official before construction"


def title_block(r, X, Y, sheet_id, title, line2, tb0=18.9, date=ISSUE_DATE):
    """the bottom of the right-hand column: sheet title, a project line, the issue note, date, revision and
    'sheet N of M' from the set list in make_plan_set.py. X, Y map paper inches to drawing units."""
    import make_plan_set as PS
    r.line([(X(tb0), Y(1.55)), (X(23.6), Y(1.55))], c="#222", lw=1.0, z=1)
    tx = X(tb0 + 0.22)
    r.text(tx, Y(1.30), title.upper(), size=10.5, weight="bold", ha="left")
    r.text(tx, Y(1.08), line2, size=7.2, ha="left")
    r.text(tx, Y(0.88), ISSUE_NOTE, size=7.2, ha="left", c="#111", style="italic")
    r.text(tx, Y(0.68), f"Issued {date}  |  Rev {PS.REVISION[0]}", size=7.2, ha="left", c="#333")
    r.text(X(23.35), Y(1.20), sheet_id, size=22, weight="bold", ha="right")
    num = PS.sheet_number(sheet_id)
    if num:
        r.text(X(23.35), Y(0.68), num.upper(), size=7.5, weight="bold", ha="right", c="#333")


# ====================================================================== sheets
SHEET_W, SHEET_H = 24.0, 18.0
COMMON_NOTES = [
    "Roof: one simple gable, 2x10 rafters @ 16 in. on a ridge board\nwith 2x10 ceiling joists as the ties. The hall's north wall and\nthe master suite wall carry the ceiling; a dropped, exposed\nglulam beam carries it across the great room.",
    "Attic: open the full length (no truss webs), storage on raised\ndecking. Attic access (dashed): a framed opening in the joists.",
    "Water heater (WH) and air handler (AH) side by side at the\nlaundry's north end; the return filter grille is in the hall\nceiling. WH pan drained to daylight.",
    "Pier-and-beam floor. Exterior walls 2x6 @ 24, interior 2x4\nexcept the 2x6 plumbing walls; 9 ft walls (8'-11\" ceilings).",
    "Furniture is light gray, for scale only.",
]


def sheet(p, sheet_id="", date=ISSUE_DATE):
    ex0, ey0, ex1, ey1 = p.extents()
    w_need = (ex1 - ex0) + 230          # dims both sides
    h_need = (ey1 - ey0) + 300
    plan_w_in, plan_h_in = 17.6, 16.6
    scale = 48.0 if (w_need / 48 <= plan_w_in and h_need / 48 <= plan_h_in) else 64.0
    fig = plt.figure(figsize=(SHEET_W, SHEET_H))
    ax = fig.add_axes([0, 0, 1, 1])
    # centre the drawing in the plan area (left 18.4 in of the sheet)
    cx = (ex0 + ex1) / 2
    cy = (ey0 + ey1) / 2 - 20
    X0 = cx - 9.3 * scale
    Y0 = cy - 9.0 * scale
    ax.set_xlim(X0, X0 + SHEET_W * scale)
    ax.set_ylim(Y0, Y0 + SHEET_H * scale)
    ax.set_aspect("equal")
    ax.axis("off")
    r = render(ax, p)

    # frame + title block (in paper inches converted)
    def X(xin):
        return X0 + xin * scale

    def Y(yin):
        return Y0 + yin * scale

    r.rect(X(0.4), Y(0.4), X(23.6), Y(17.6), ec="#222", lw=1.2, z=1)
    tb0 = 18.9
    r.line([(X(tb0), Y(0.4)), (X(tb0), Y(17.6))], c="#222", lw=1.0, z=1)
    tx = X(tb0 + 0.22)
    y = 17.05

    def t(s, size=8, weight="normal", c="#111", style="normal", dy=0.22, ha="left", xx=None):
        nonlocal y
        r.text(xx if xx is not None else tx, Y(y), s, size=size, weight=weight, ha=ha, c=c, style=style)
        y -= dy

    t("SINGLE-STORY COUNTRY HOME", 11.5, "bold", dy=0.34)
    t(p.name.upper(), 14, "bold", dy=0.28)
    for ln in p.tagline.split("\n"):
        t(ln, 7.6, c="#333", dy=0.17)
    y -= 0.18
    t("SIZE", 8.5, "bold", dy=0.2)
    rows = [("Heated (outside of walls)", f"{p.heated:,.0f} sq ft"),
            ("Footprint", f"{ft(p.L)} x {ft(p.D)}"),
            ("Truss span (stock size)", f"{ft(p.D)}" + (f"  {p.span_note}" if p.span_note else ""))]
    if p.porch_area():
        rows.append(("Covered porches", f"{p.porch_area():,.0f} sq ft"))
    for (k, v) in p.extra_areas:
        rows.append((k, v))
    for (k, v) in rows:
        r.text(tx + 0.05 * scale, Y(y), k, size=7, ha="left")
        r.text(X(23.35), Y(y), v, size=7, ha="right")
        y -= 0.18
    y -= 0.15
    t("WHY THIS ONE", 8.5, "bold", dy=0.2)
    for h in p.highlights:
        first = True
        for ln in h.split("\n"):
            r.text(tx + (0.0 if first else 0.13) * scale, Y(y), ("• " if first else "") + ln, size=6.9, ha="left")
            first = False
            y -= 0.16
        y -= 0.04
    y -= 0.15
    t("WINDOWS", 8.5, "bold", dy=0.2)
    used = sorted({w[3] for w in p.windows})
    for m in used:
        r.ax.add_patch(Circle((tx + 0.08 * scale, Y(y)), 0.075 * scale, fc="white", ec="#333", lw=0.6, zorder=9))
        r.text(tx + 0.08 * scale, Y(y), m, size=6, weight="bold", z=10)
        r.text(tx + 0.22 * scale, Y(y), WINDOW_TYPES[m], size=6.5, ha="left")
        y -= 0.19
    y -= 0.12
    t("NOTES", 8.5, "bold", dy=0.2)
    for i, n in enumerate(getattr(p, "common_notes", COMMON_NOTES) + p.notes):
        first = True
        for ln in n.split("\n"):
            r.text(tx + (0.0 if first else 0.16) * scale, Y(y), (f"{i + 1}. " if first else "") + ln, size=6.3, ha="left")
            first = False
            y -= 0.145
        y -= 0.05

    sc = "1/4\" = 1'-0\"" if scale == 48 else "3/16\" = 1'-0\""
    title_block(r, X, Y, sheet_id, "Floor Plan", f"{p.name}  |  scale {sc} on a 24 x 18 sheet", tb0, date)

    # north arrow and scale bar
    north_arrow(r, X(17.8), Y(16.4), size=1.0 if scale == 48 else 0.75 * 64 / 48)
    sx, sy = X(0.9), Y(0.85)
    step = 48.0
    for i in range(4):
        r.rect(sx + i * step, sy, sx + (i + 1) * step, sy + 0.07 * scale, fc="#222" if i % 2 == 0 else "white",
               ec="#222", lw=0.5, z=9)
    for i, lab in enumerate(["0", "4'", "8'", "12'", "16'"]):
        r.text(sx + i * step, sy + 0.2 * scale, lab, size=6)
    r.text(sx, sy - 0.16 * scale, f"SCALE {sc}", size=6.5, ha="left")

    return fig


# ====================================================================== A-1: the construction floor plan of the chosen plan
DOOR_H = 80.0          # 6'-8" doors throughout


def ft_in4(v):
    """feet-inches to the nearest 1/4 in., for framing dimensions"""
    q = int(round(v * 4))
    f, rem = divmod(q, 48)
    i, frac = divmod(rem, 4)
    fs = {0: "", 1: "-1/4", 2: "-1/2", 3: "-3/4"}[frac]
    return f"{f}'-{i}{fs}\""


def _tw(s, pt, scale):
    """rough width of a text line in drawing units"""
    return max(len(ln) for ln in s.split("\n")) * 0.6 * pt / 72.0 * scale


def _chain(r, pts, at, horiz, pt, scale, ext=None, name=None, name_end="lo"):
    """dimension chain through the points pts (along x if horiz, else along y) on the line at; labels that do not fit
    their space go to the other side of the line. ext: (from, to) to draw thin extension lines from the
    building face to the chain at each point. name: a caption at the low (or high) end of the chain."""
    pts = sorted(pts)
    P = (lambda u, v: (u, v)) if horiz else (lambda u, v: (v, u))
    for u in pts:
        r.line([P(u, at - 6), P(u, at + 6)], c="#333", lw=0.45, z=4)
        x, y = P(u, at)
        r.line([(x - 4, y - 4), (x + 4, y + 4)], c="#333", lw=0.9, z=4)
        if ext:
            r.line([P(u, ext[0]), P(u, ext[1])], c="#9a9a9a", lw=0.3, z=3.5)
    r.line([P(pts[0] - 8, at), P(pts[-1] + 8, at)], c="#333", lw=0.5, z=4)
    gap = pt / 72.0 * scale * 0.75
    for a, b in zip(pts[:-1], pts[1:]):
        lab = ft_in4(b - a)
        fits = _tw(lab, pt, scale) < (b - a) - 6
        off = gap if fits else -gap - 2
        if horiz:
            r.text((a + b) / 2, at + off, lab, size=pt, va="center")
        else:
            r.text(at - off, (a + b) / 2, lab, size=pt, rot=90, va="center")
    if name:
        u = pts[0] - 14 if name_end == "lo" else pts[-1] + 14
        x, y = P(u, at)
        if horiz:
            r.text(x, y, name, size=pt - 0.5, ha="right" if name_end == "lo" else "left", c="#444", style="italic")
        else:
            r.text(x, y, name, size=pt - 0.5, rot=90, va="top" if name_end == "lo" else "bottom", ha="center", c="#444",
                   style="italic")


def _door_tag(r, x, y, mark, rad=11.0, pt=8.5):
    hexa = [(x + rad * math.cos(math.radians(a)), y + rad * math.sin(math.radians(a))) for a in range(0, 360, 60)]
    r.ax.add_patch(Polygon(hexa, closed=True, fc="white", ec="#222", lw=0.7, zorder=11))
    r.text(x, y, mark, size=pt, weight="bold", z=12)


def _room_at(p, x, y):
    if not (0 < x < p.L and 0 < y < p.D):
        for po in p.porches:
            x0, y0, x1, y1 = po["r"]
            if x0 <= x <= x1 and y0 <= y <= y1:
                return po["name"].lower().replace("covered ", "")
        return "outside"
    for rm in p.rooms:
        x0, y0, x1, y1 = rm["r"]
        if x0 <= x <= x1 and y0 <= y <= y1:
            return rm["name"].replace("\n", " ").replace("CL.", "closet").lower()
    return "great room" if x > 384 else "hall"


def door_schedule(p):
    """every door of the plan as a schedule row, marks numbered exterior first, then west to east, south to north.
    returns [(mark, door, centre (x, y), size, type, swing, location, notes)]"""
    L, D = p.L, p.D
    rows = []
    for dd in p.doors:
        o, c, a, b = dd["orient"], dd["c"], dd["a"], dd["b"]
        ext = (o == "h" and c in (0, D)) or (o == "v" and c in (0, L))
        m = (a + b) / 2
        x, y = (m, c) if o == "h" else (c, m)
        rows.append((0 if ext else 1, x, y, dd))
    rows.sort(key=lambda t: (t[0], round(t[1]), t[2]))
    out = []
    for i, (e, x, y, dd) in enumerate(rows):
        o, c, a, b, kind = dd["orient"], dd["c"], dd["a"], dd["b"], dd["kind"]
        w = b - a
        # the two sides of the door and the swing direction
        if o == "h":
            lo, hi = _room_at(p, x, c - 14), _room_at(p, x, c + 14)
            dirs = ("S", "N")
            hinge = "W" if dd["hinge"] == "a" else "E"
        else:
            lo, hi = _room_at(p, c - 14, y), _room_at(p, c + 14, y)
            dirs = ("W", "E")
            hinge = "S" if dd["hinge"] == "a" else "N"
        into = hi if dd["swing"] > 0 else lo
        frm = lo if dd["swing"] > 0 else hi
        sw_dir = dirs[1] if dd["swing"] > 0 else dirs[0]
        size = f"{ft_in(w)} x {ft_in(DOOR_H)}"
        typ = {"swing": "single swing", "french": "French pair", "bifold": "bifold", "bypass": "bypass pair",
               "pocket": "pocket", "opening": "cased opening", "slider": "sliding glass", "overhead": "overhead"}[kind]
        if kind == "swing":
            swing = f"hinge {hinge} jamb, swings {sw_dir}"
        elif kind == "french":
            out_ = into is None or any(k in str(into).upper() for k in ("OUTSIDE", "PORCH"))
            swing = f"both leaves swing {sw_dir} " + ("(out-swing unit)" if out_ else "(in)")
        elif kind == "opening":
            swing = "no door"
            size = f"{ft_in(w)} x {ft_in(DOOR_H)} RO"
        else:
            swing = "-"
        if e == 0:
            wall = ("south wall" if c == 0 else "north wall") if o == "h" else ("west wall" if c == 0 else "east wall")
            loc = f"{wall}, x {ft_in4(x)}" if o == "h" else f"{wall}, y {ft_in4(y)}"
        else:
            loc = f"wall at y {ft_in4(c)}, x {ft_in4(x)}" if o == "h" else f"wall at x {ft_in4(c)}, y {ft_in4(y)}"
        if kind in ("swing", "french"):
            note = f"{frm} to {into}" if e else f"exterior: {into} to {frm}"
        else:
            note = f"{lo} / {hi}" if lo != hi else lo
        note = note[0].upper() + note[1:]
        out.append([str(i + 1), dd, (x, y), size, typ, swing, loc, note])
    return out


def sheet_a1(p, sheet_id="A-1", date=ISSUE_DATE, notes=(), door_notes=None, tag_at=None, label_at=None):
    """the chosen plan as the set's construction floor plan: plan, framing dimension strings, door and window tags,
    door schedule, window legend and general notes.  door_notes and tag_at are keyed by the door's index in p.doors:
    {i: note in place of the generated "room to room" one}, {i: (x, y) of its mark}; label_at moves room names and labels (see render)."""
    scale = 64.0
    PT = 9.0                                   # dimension and tag text
    fig = plt.figure(figsize=(SHEET_W, SHEET_H))
    ax = fig.add_axes([0, 0, 1, 1])
    ox, oy = 2.95, 8.3                         # paper inches of the plan origin
    X0, Y0 = -ox * scale, -oy * scale
    ax.set_xlim(X0, X0 + SHEET_W * scale)
    ax.set_ylim(Y0, Y0 + SHEET_H * scale)
    ax.set_aspect("equal")
    ax.axis("off")
    r = render(ax, p, furniture=False, dims=False, tags=False, room_pt=9.0, min_pt=8.0, label_at=label_at)
    L, D = p.L, p.D

    def X(xin):
        return X0 + xin * scale

    def Y(yin):
        return Y0 + yin * scale

    # ---- window tags (bigger than the option sheets')
    for (side, c, w, mark) in p.windows:
        tx, ty = {"F": (c, -17), "B": (c, D + 17), "L": (-17, c), "R": (L + 17, c)}[side]
        if side == "F" and any(po["r"][0] <= c <= po["r"][2] and po["r"][1] < 0 for po in p.porches):
            ty = -19
        ax.add_patch(Circle((tx, ty), 9.5, fc="white", ec="#333", lw=0.7, zorder=11))
        r.text(tx, ty, mark, size=PT, weight="bold", z=12)

    # ---- door tags: on the side the door does not swing to, clear of the leaf
    sched = door_schedule(p)
    tag_at = tag_at or {}
    for (mark, dd, (x, y), *_rest) in sched:
        if p.doors.index(dd) in tag_at:
            tx, ty = tag_at[p.doors.index(dd)]
        else:
            s = -dd["swing"] if dd["kind"] in ("swing", "french") else 1
            off = 17 if dd["kind"] in ("swing", "french", "opening") else 15
            tx, ty = (x, y + s * off) if dd["orient"] == "h" else (x + s * off, y)
        _door_tag(r, tx, ty, mark, pt=PT)

    # ---- dimension strings: openings (centres of rough openings), interior walls (stud centrelines), overall
    def opening_centres(side):
        cs = [w[1] for w in p.windows if w[0] == side]
        for dd in p.doors:
            if side == "F" and dd["orient"] == "h" and dd["c"] == 0 or side == "B" and dd["orient"] == "h" and dd["c"] == D \
                    or side == "L" and dd["orient"] == "v" and dd["c"] == 0 or side == "R" and dd["orient"] == "v" and dd["c"] == L:
                cs.append((dd["a"] + dd["b"]) / 2)
        return cs

    ns = sorted({round((w[0] + w[2]) / 2, 2) for w in p.walls if (w[3] - w[1]) > (w[2] - w[0])})
    ew = sorted({round((w[1] + w[3]) / 2, 2) for w in p.walls if (w[2] - w[0]) > (w[3] - w[1])})

    def touches(x, side):
        """an N-S wall at x reaching the south (side 'S') or north wall"""
        for w in p.walls:
            if (w[3] - w[1]) > (w[2] - w[0]) and abs((w[0] + w[2]) / 2 - x) < 0.6:
                if side == "S" and w[1] <= 5:
                    return True
                if side == "N" and w[3] >= D - 10:
                    return True
        return False
    ns_s = [x for x in ns if touches(x, "S") or not touches(x, "N")]
    ns_n = [x for x in ns if touches(x, "N")]
    west_zone = [y for y in ew if any((w[2] - w[0]) > (w[3] - w[1]) and abs((w[1] + w[3]) / 2 - y) < 0.6 and w[0] < 380 for w in p.walls)]
    east_zone = [y for y in ew if any((w[2] - w[0]) > (w[3] - w[1]) and abs((w[1] + w[3]) / 2 - y) < 0.6 and w[2] > 386 for w in p.walls)]
    # the bedroom 3 closet wall sits 2-1/4 in. off the pantry line: dimension it inside the room instead
    close = [y for y in west_zone if any(0 < abs(y - z) < 12 for z in west_zone if z != y)]
    lone = [y for y in close if y < max(close)] if close else []
    west_zone = [y for y in west_zone if y not in lone]

    by = min(po["r"][1] for po in p.porches if po["r"][1] < 0)
    sy = min([by] + [s[1] for po in p.porches for s in po["steps"] if s[1] < 0])
    ex = max([L] + [po["r"][2] for po in p.porches] + [s[2] for po in p.porches for s in po["steps"]])
    # south
    _chain(r, [0, L] + opening_centres("F"), sy - 26, True, PT, scale, name="OPENINGS")
    _chain(r, [0, L] + ns_s, sy - 66, True, PT, scale, name="WALLS")
    fp = [po["r"] for po in p.porches if po["r"][1] < 0][0]
    _chain(r, [0, fp[0], fp[2], L, L + 144], sy - 106, True, PT, scale, name="OVERALL")
    # north
    _chain(r, [0, L] + opening_centres("B"), D + 46, True, PT, scale, name="OPENINGS")
    _chain(r, [0, L] + ns_n, D + 86, True, PT, scale, ext=(D + 8, D + 80), name="WALLS")
    _chain(r, [0, L, L + 144], D + 126, True, PT, scale, name="OVERALL")
    # west
    _chain(r, [0, D] + opening_centres("L"), -46, False, PT, scale, name="OPENINGS")
    _chain(r, [0, D] + west_zone, -86, False, PT, scale, name="WALLS")
    _chain(r, [0, D], -126, False, PT, scale, name="OVERALL")
    # east, past the porch steps
    _chain(r, [0, D] + opening_centres("R"), ex + 32, False, PT, scale, name="EAST WALL OPENINGS", name_end="hi")
    _chain(r, [0, D] + east_zone, ex + 72, False, PT, scale, name="GREAT ROOM WALLS", name_end="hi")
    # interior: walls not on the outside strings
    for y in lone:
        xs = [w for w in p.walls if (w[2] - w[0]) > (w[3] - w[1]) and abs((w[1] + w[3]) / 2 - y) < 0.6]
        xm = xs[0][2] + 34
        r.line([(xs[0][2] + 3, y), (xm + 8, y)], c="#9a9a9a", lw=0.3, z=3.5)
        _chain(r, [y, D], xm, False, PT, scale)

    # ---- north arrow, scale bar
    north_arrow(r, X(17.9), Y(16.45), size=0.75 * 64 / 48)
    sx, sy0 = X(0.9), Y(0.95)
    for i in range(4):
        r.rect(sx + i * 48, sy0, sx + (i + 1) * 48, sy0 + 0.07 * scale, fc="#222" if i % 2 == 0 else "white",
               ec="#222", lw=0.5, z=9)
    for i, lab in enumerate(["0", "4'", "8'", "12'", "16'"]):
        r.text(sx + i * 48, sy0 + 0.22 * scale, lab, size=8)
    r.text(sx, sy0 - 0.2 * scale, "SCALE 3/16\" = 1'-0\"", size=8.5, ha="left", weight="bold")
    r.text(X(0.9), Y(17.2), "FLOOR PLAN", size=14, weight="bold", ha="left")
    r.text(X(0.9), Y(16.95), "Dimensions: exterior walls to the outside face of framing; interior walls to stud centrelines; "
           "doors and windows to the centre of the rough opening.", size=8.5, ha="left", c="#333")

    # ---- door schedule, bottom of the drawing area
    door_notes = door_notes or {}
    x0, y0 = 4.35, 4.25
    cols = ["MARK", "SIZE (W x H)", "TYPE", "SWING", "LOCATION (centre of RO)", "NOTES"]
    widths = [0.55, 1.75, 1.3, 2.1, 2.55, 5.55]
    r.text(X(x0), Y(y0 + 0.3), "DOOR SCHEDULE", size=11, weight="bold", ha="left")
    xx = x0
    for c_, w_ in zip(cols, widths):
        r.text(X(xx), Y(y0), c_, size=8.5, weight="bold", ha="left")
        xx += w_
    r.line([(X(x0), Y(y0 - 0.09)), (X(x0 + sum(widths) - 0.1), Y(y0 - 0.09))], c="#444", lw=0.6, z=9)
    yy = y0 - 0.27
    for (mark, dd, _c, size, typ, swing, loc, note) in sched:
        note = door_notes.get(p.doors.index(dd), note)
        xx = x0
        for k, (v, w_) in enumerate(zip([mark, size, typ, swing, loc, note], widths)):
            if k == 0:
                _door_tag(r, X(xx + 0.15), Y(yy), v, rad=8.5, pt=7.5)
            else:
                r.text(X(xx), Y(yy), v, size=8.5, ha="left")
            xx += w_
        yy -= 0.2
    r.text(X(x0), Y(yy - 0.02), "Rough openings: swing and French doors door width + 2 in. x 82-1/2 in.; bifold and bypass "
           "per the maker. Headers in the exterior walls per S-5; interior doors flat 2x4, in the two bearing walls (2) 2x6 (S-5).",
           size=8.5, ha="left", c="#333")

    # ---- frame and right-hand column
    r.rect(X(0.4), Y(0.4), X(23.6), Y(17.6), ec="#222", lw=1.2, z=1)
    tb0 = 18.9
    r.line([(X(tb0), Y(0.4)), (X(tb0), Y(17.6))], c="#222", lw=1.0, z=1)
    tx = X(tb0 + 0.22)
    y = 17.05

    def t(s, size=8, weight="normal", c="#111", dy=0.2):
        nonlocal y
        r.text(tx, Y(y), s, size=size, weight=weight, ha="left", c=c)
        y -= dy

    t("SINGLE-STORY COUNTRY HOME", 11.5, "bold", dy=0.32)
    t("FLOOR PLAN", 13, "bold", dy=0.36)
    t("AREAS", 8.5, "bold", dy=0.21)
    rows = [("Heated (outside of wall framing)", f"{p.heated:,.0f} sq ft"), ("Footprint", f"{ft(p.L)} x {ft(p.D)}")]
    for po in p.porches:
        x0_, y0_, x1_, y1_ = po["r"]
        rows.append((po["name"].title().replace("Covered ", "Covered "), f"{ft(x1_ - x0_)} x {ft(y1_ - y0_)}, "
                     f"{(x1_ - x0_) * (y1_ - y0_) / 144:,.0f} sq ft"))
    for (k, v) in rows:
        r.text(tx + 0.05 * scale, Y(y), k, size=7.5, ha="left")
        r.text(X(23.35), Y(y), v, size=7.5, ha="right")
        y -= 0.18
    y -= 0.14
    t("WINDOWS", 8.5, "bold", dy=0.22)
    import textwrap
    for m in sorted({w[3] for w in p.windows}):
        n = sum(1 for w in p.windows if w[3] == m)
        ax.add_patch(Circle((tx + 0.09 * scale, Y(y)), 0.085 * scale, fc="white", ec="#333", lw=0.6, zorder=9))
        r.text(tx + 0.09 * scale, Y(y), m, size=7.5, weight="bold", z=10)
        for k, ln in enumerate(textwrap.wrap(f"{WINDOW_TYPES[m]}  ({n})", 58)):
            r.text(tx + 0.26 * scale, Y(y), ln, size=7.5, ha="left")
            y -= 0.165
        y -= 0.04
    y -= 0.12
    t("GENERAL NOTES", 8.5, "bold", dy=0.22)
    for i, n in enumerate(notes):
        lines = textwrap.wrap(n, 62)
        for k, ln in enumerate(lines):
            r.text(tx + (0.0 if k == 0 else 0.2) * scale, Y(y), (f"{i + 1}. " if k == 0 else "") + ln, size=7.5, ha="left")
            y -= 0.163
        y -= 0.05
    assert y > 1.7, f"A-1 notes run into the title block ({y:.2f})"
    title_block(r, X, Y, sheet_id, "Floor Plan", f"56' x 32', block stem wall + piers  |  scale 3/16\" = 1'-0\"", tb0, date)
    return fig
