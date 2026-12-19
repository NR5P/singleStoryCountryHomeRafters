"""Board-by-board 3D model of Option C, written as plain data (inches, z up from grade).

    .venv/bin/python scripts/model.py 3D-model        -> 3D-model/model.json + lumber_schedule.csv + model_summary.txt
Then FreeCAD (scripts/make_3d_freecad.py) turns model.json into solids, and Blender (scripts/render_model.py) renders it.

Member kinds:
    box    min=(x,y,z) max=(x,y,z)
    cutbox box with rectangular holes (list of min+max)
    prism  a polygon in the 'yz' plane (pts = (y,z)) extruded along x from a0 to a1, or in the 'xz' plane (pts = (x,z))
           extruded along y
    cyl    vertical cylinder: c=(x,y), r, z0, z1
Each member: group (path), name, nom (nominal size), mat (render material), stock (purchase item or None), len (in.)
"""
import csv
import json
import math
import os
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(__file__))
import options  # noqa: E402
import structure as S  # noqa: E402
import walls as Wl  # noqa: E402

L, D = S.L, S.D
FF = S.FF
M = []


def add(group, name, nom, mat, kind, stock=None, length=None, **geo):
    m = dict(group=group, name=name, nom=nom, mat=mat, kind=kind, stock=stock, len=length)
    m.update(geo)
    M.append(m)
    return m


def box(group, name, nom, mat, x0, y0, z0, x1, y1, z1, stock=None, length=None):
    return add(group, name, nom, mat, "box", stock, length, min=[min(x0, x1), min(y0, y1), min(z0, z1)],
               max=[max(x0, x1), max(y0, y1), max(z0, z1)])


def prism(group, name, nom, mat, plane, pts, a0, a1, stock=None, length=None):
    return add(group, name, nom, mat, "prism", stock, length, plane=plane, pts=[list(p) for p in pts], a0=a0, a1=a1)


def split(a, b, maxlen=192.0, joints=None):
    """split a run into pieces no longer than maxlen (or at the given joints)"""
    cuts = [a] + [j for j in (joints or []) if a < j < b] + [b]
    out = []
    for p, q in zip(cuts[:-1], cuts[1:]):
        n = max(1, math.ceil((q - p) / maxlen - 1e-9))
        step = (q - p) / n
        out += [(p + i * step, p + (i + 1) * step) for i in range(n)]
    return out


# ====================================================================== foundation
def foundation():
    for f in S.footings():
        B, t = f["B"], f["t"]
        x0_, y0_, x1_, y1_ = f["x"] - B / 2, f["y"] - B / 2, f["x"] + B / 2, f["y"] + B / 2
        z0_, z1_ = S.FTG_BOT, S.FTG_BOT + t
        cfs = (S.corner_footing(), S.corner_footing(True))
        if any(c[0] < f["x"] < c[2] and c[1] < f["y"] < c[3] for c in cfs):
            f["corner"] = True                                  # a porch pier inside a combined corner footing
        if f.get("corner"):                                     # east porch pier at a corner: it stands on the combined corner footing
            t = S.STEM_FTG_TOP - S.FTG_BOT
        elif f.get("combined") and f["kind"] == "house":          # G2 / G3 end pier: its pad is poured with the wall footing
            x0_, x1_ = (S.STEM_F_IN, x1_) if f["x"] < L / 2 else (x0_, L - S.STEM_F_IN)
            z0_, z1_ = S.STEM_FTG_BOT, S.STEM_FTG_TOP
            t = z1_ - S.FTG_BOT
        elif f.get("combined"):                                 # front porch back row: pad poured against, and flush with, the wall footing
            y1_ = S.STEM_F_OUT
            z0_, z1_ = S.STEM_FTG_BOT, S.STEM_FTG_TOP
            t = z1_ - S.FTG_BOT
        if not f.get("corner"):
            box("Foundation/Footings", f"Footing {f['mark']} ({f['ftg']}{', with the wall footing' if f.get('combined') else ''})",
                f"{int(B)}x{int(B)}x{int(f['t'])} concrete", "concrete", x0_, y0_, z0_, x1_, y1_, z1_)
        top = S.Z_PIER if f["kind"] == "house" else S.Z_PPIER
        add("Foundation/Piers", f"Pier {f['mark']}", f"{f.get('pier_d', 12.0):.0f} in. round concrete column", "concrete", "cyl",
            c=[f["x"], f["y"]], r=f.get("pier_d", 12.0) / 2, z0=S.FTG_BOT + t, z1=top)
        if f["kind"] != "house" and f.get("uplift", 0) > 0:
            continue                             # porch post pier: the post's ABU66Z base takes the top (hardware())
        # steel saddle: base plate + two side plates
        w = 4.875 if f["kind"] == "house" else 3.25     # inside width: wet PT plies run 1-9/16 to 1-5/8 in.; HDG shims take up the slack
        if f["kind"] == "house":
            along = "x"
        else:
            along = "y" if f["line"] == "EP" else "x"
        th = 3 / 16
        if along == "x":
            box("Foundation/Saddles", f"Saddle {f['mark']}", "3/16 HDG saddle", "steel", f["x"] - 5, f["y"] - w / 2 - th, top - th,
                f["x"] + 5, f["y"] + w / 2 + th, top)
            for sgn in (-1, 1):
                yy = f["y"] + sgn * (w / 2 + th / 2)
                box("Foundation/Saddles", f"Saddle side {f['mark']}", "3/16 HDG saddle", "steel", f["x"] - 5, yy - th / 2, top,
                    f["x"] + 5, yy + th / 2, top + 4)
        else:
            box("Foundation/Saddles", f"Saddle {f['mark']}", "3/16 HDG saddle", "steel", f["x"] - w / 2 - th, f["y"] - 5, top - th,
                f["x"] + w / 2 + th, f["y"] + 5, top)
            for sgn in (-1, 1):
                xx = f["x"] + sgn * (w / 2 + th / 2)
                box("Foundation/Saddles", f"Saddle side {f['mark']}", "3/16 HDG saddle", "steel", xx - th / 2, f["y"] - 5, top,
                    xx + th / 2, f["y"] + 5, top + 4)
    # perimeter: continuous footing (stepped down one course at the building drain, combined footings at the two east corners), five
    # courses of 8 in. CMU (bond beam on top, grouted), a 2x8 PT sill flat on it with 5/8 in. J-bolts @ 4 ft
    fo, fi_, bk = S.STEM_F_OUT, S.STEM_F_IN, S.BLK
    zf0, zf1, zb = S.STEM_FTG_BOT, S.STEM_FTG_TOP, S.BLK_TOP
    sa, sb = S.SEWER_STEP
    cs, cn = S.corner_footing(), S.corner_footing(True)     # the east corners: one footing with the porch pier at x 700
    ring = [("S", fo, fo, cs[0], fi_), ("N", fo, D - fi_, cn[0], D - fo), ("W", fo, fi_, fi_, D - fi_), ("E", L - fi_, cs[3], L - fo, cn[1])]
    for (side, x0, y0, x1, y1) in ring:
        if side == "N":
            for (a, b) in _minus(x0, x1, [(sa, sb)]):
                box("Foundation/Stem wall footing", "Stem wall footing (20 x 12, (2) #4 continuous)", "20 x 12 concrete", "concrete", a, y0, zf0, b, y1, zf1)
            box("Foundation/Stem wall footing", "Stem wall footing, stepped down one course at the building drain", "20 x 12 concrete", "concrete",
                sa, y0, zf0 - S.COURSE, sb, y1, zf1 - S.COURSE)
            for (a2, b2) in ((sa - 12.0, sa), (sb, sb + 12.0)):     # the upper footing's ends thickened down to the lower one, poured together
                box("Foundation/Stem wall footing", "Footing step: upper footing end thickened 8 in. to the lower footing (R403.1.5), poured with it",
                    "20 x 8 concrete", "concrete", a2, y0, zf0 - S.COURSE, b2, y1, zf0)
        else:
            box("Foundation/Stem wall footing", "Stem wall footing (20 x 12, (2) #4 continuous)", "20 x 12 concrete", "concrete", x0, y0, zf0, x1, y1, zf1)
    for cf in (cs, cn):                                  # centred on the porch beam's 3-ply post, the porch pier at x 700 in it
        box("Foundation/Stem wall footing", f"Combined corner footing {cf[2] - cf[0]:.0f} x {cf[3] - cf[1]:.0f} x 12 (porch beam post + porch pier), with the wall footing",
            f"{cf[2] - cf[0]:.0f} x {cf[3] - cf[1]:.0f} x 12 concrete", "concrete", cf[0], cf[1], zf0, cf[2], cf[3], zf1)
        yp = 2.75 if cf is cs else D - 2.75
        # on the post's west face (the post is x 667.5-672): the rod at x 666.2 stands in the block's corner cell whichever way
        # the corner block runs, and in the open joist bay west of the doubled end joist. Two pieces: the lower one cast in with
        # its nut 5 in. up (above the bottom mat), up the grouted cell, through the sill into a coupler nut 2 in. under the
        # subfloor; the upper piece goes in after the wall is stood up, down through the plate and subfloor into the coupler
        rx_, ry_ = L - 5.8, yp
        z_cp = S.FF - 0.75 - 2.0 - 1.9
        add("Hardware/Hold-downs", "Hold-down rod, lower piece: 5/8 in. all-thread cast into the corner footing (heavy hex nut on a 2-1/2 x 2-1/2 x 1/4 in. plate washer, 5 in. up), up the grouted corner cell and through the sill", "5/8 all-thread", "steel", "tube",
            p0=[rx_, ry_, zf0 + 5.0], p1=[rx_, ry_, z_cp], r=0.3125)
        add("Hardware/Hold-downs", "Coupler nut 5/8 in., 2 in. under the subfloor (the rod's two pieces)", "5/8 coupler nut", "steel", "tube",
            p0=[rx_, ry_, z_cp], p1=[rx_, ry_, z_cp + 1.875], r=0.5)
        add("Hardware/Hold-downs", "Hold-down rod, upper piece: 5/8 in. all-thread, after the wall is up: down through the plate and subfloor into the coupler, nut and washer on the HDU5", "5/8 all-thread", "steel", "tube",
            p0=[rx_, ry_, z_cp + 1.875], p1=[rx_, ry_, S.FF + 1.5 + 10.5], r=0.3125)
        box("Hardware/Hold-downs", "HDU5-SDS2.5 hold-down on the west face of the porch beam's 3-ply corner post (14 SDS 1/4 x 2-1/2 screws)", "Simpson HDU5-SDS2.5", "steel",
            L - 7.7, yp - 1.6, S.FF + 1.5, L - 4.5, yp + 1.6, S.FF + 1.5 + 8.9)
    walls_ = [("S", 0.0, 0.0, L, bk), ("N", 0.0, D - bk, L, D), ("W", 0.0, bk, bk, D - bk), ("E", L - bk, bk, L, D - bk)]
    stem = []
    for (side, x0, y0, x1, y1) in walls_:
        if side == "N":
            for (a, b) in _minus(x0, x1, [(sa, sb)]):
                stem.append(box("Foundation/Stem wall", "CMU stem wall, 4 courses of 8 in. block", "8 in. CMU", "cmu", a, y0, zf1, b, y1, zb - S.COURSE))
            stem.append(box("Foundation/Stem wall", "CMU stem wall at the sewer step (5 courses)", "8 in. CMU", "cmu", sa, y0, zf1 - S.COURSE, sb, y1, zb - S.COURSE))
        else:
            stem.append(box("Foundation/Stem wall", "CMU stem wall, 4 courses of 8 in. block", "8 in. CMU", "cmu", x0, y0, zf1, x1, y1, zb - S.COURSE))
        stem.append(box("Foundation/Stem wall", "Bond beam course (8 in. bond-beam block, (1) #4, grouted)", "8 in. bond beam", "cmu", x0, y0, zb - S.COURSE, x1, y1, zb))
    # sleeves laid in with the block: the building drain, the water service, the service conduit, the line set, the small drains
    import mep as E
    sleeves = [("N", 610.0, -15.6, 3.3, "Building drain sleeve (6 in. PVC)"), ("N", 176.0, -14.0, 1.2, "Water service sleeve (2 in. PVC)"),
               ("N", 232.0, 2.0, 1.9, "Service conduit sleeve (3 in. PVC)"), ("N", 456.0, 10.0, 3.3, "Line set sleeve (6 in. PVC, the control cable with it)"),
               ("N", 237.0, 9.0, 0.9, "Condensate sleeve (1-1/2 in. PVC)"), ("N", 160.0, 8.2, 1.2, "Pan drain sleeve (2 in. PVC)"),
               ("W", E.CO_MAIN[1], E.CO_MAIN[2], 2.3, "Cleanout extension sleeve, head of the main (4 in. PVC)"),
               ("S", E.CO_HALL[0], E.CO_HALL[2], 2.3, "Cleanout extension sleeve, head of the hall bath branch (4 in. PVC)")]
    for (side, c, zc, rr, nm) in sleeves:
        for m in stem:
            lo, hi = m["min"], m["max"]
            if side == "N":
                ok_ = lo[1] > D - bk - 1 and lo[0] <= c <= hi[0]
                hole = [c - rr - 0.2, D - bk - 0.5, zc - rr - 0.2, c + rr + 0.2, D + 0.5, zc + rr + 0.2]
            elif side == "S":
                ok_ = hi[1] < bk + 1 and lo[0] <= c <= hi[0]
                hole = [c - rr - 0.2, -0.5, zc - rr - 0.2, c + rr + 0.2, bk + 0.5, zc + rr + 0.2]
            else:
                ok_ = hi[0] < bk + 1 and lo[1] <= c <= hi[1]
                hole = [-0.5, c - rr - 0.2, zc - rr - 0.2, bk + 0.5, c + rr + 0.2, zc + rr + 0.2]
            if ok_ and lo[2] <= zc <= hi[2]:
                m["kind"] = "cutbox"
                m.setdefault("holes", []).append(hole)
        if side == "N":
            p0_, p1_ = [c, D - bk, zc], [c, D, zc]
        elif side == "S":
            p0_, p1_ = [c, 0.0, zc], [c, bk, zc]
        else:
            p0_, p1_ = [0.0, c, zc], [bk, c, zc]
        add("Foundation/Stem wall", nm, nm.split("(")[1].rstrip(")"), "pvc", "tube", p0=p0_, p1=p1_, r=rr)
    # the sill: 2x8 PT flat on the bond beam, gasket under; south and north run the full length, the end walls between
    sills = [("S", 0.0, 0.0, L, 7.25), ("N", 0.0, D - 7.25, L, D), ("W", 0.0, 7.25, 7.25, D - 7.25), ("E", L - 7.25, 7.25, L, D - 7.25)]
    for (side, x0, y0, x1, y1) in sills:
        along_x = side in "SN"
        a_, b_ = (x0, x1) if along_x else (y0, y1)
        for (a, b) in split(a_, b_, 192.0):
            if along_x:
                box("Foundation/Sill", "Sill, 2x8 PT flat on the bond beam (foam gasket under)", "2x8 PT", "pt", a, y0, zb, b, y1, zb + S.SILL_T, stock="2x8 PT", length=b - a)
            else:
                box("Foundation/Sill", "Sill, 2x8 PT flat on the bond beam (foam gasket under)", "2x8 PT", "pt", x0, a, zb, x1, b, zb + S.SILL_T, stock="2x8 PT", length=b - a)
            fixed = [a + 10.0, b - 10.0]
            if side == "W":                               # a bolt in each crawl door's grouted jamb cell, none over the openings
                for (da, db) in CRAWL_DOORS:
                    fixed += [u for u in (da - 4.0, db + 4.0) if a + 6 < u < b - 6]
            fixed = sorted(fixed)
            us = []
            for u0, u1 in zip(fixed[:-1], fixed[1:]):
                if side == "W" and any(da - 1 <= (u0 + u1) / 2 <= db + 1 and u1 - u0 < 40 for (da, db) in CRAWL_DOORS):
                    us.append(u0)                         # across a door: its two jamb bolts only
                    continue
                n = max(1, math.ceil((u1 - u0) / S.BOLT_OC))
                us += [u0 + (u1 - u0) * k / n for k in range(n)]
            us.append(fixed[-1])
            if side in "SN":                              # long walls: bolts between the joists, never under one's bearing
                jc = [(j[0] + j[1]) / 2 for j in S.floor_joists() if (j[2] < 6.0 if side == "S" else j[3] > D - 6.0)]
                for i_, u in enumerate(us):
                    if any(abs(u - c) < 3.0 for c in jc):
                        cand = sorted((abs(d_), u + d_) for d_ in [k * 0.5 for k in range(-24, 25)]
                                      if a + 6 <= u + d_ <= b - 6 and all(abs(u + d_ - c) >= 3.0 for c in jc))
                        if cand:
                            us[i_] = cand[0][1]
            if side == "E":
                rods = east_rod_ys() + [2.8, D - 2.8]
                for i_, u in enumerate(us):
                    for ry in rods:
                        if abs(u - ry) < 4.5:
                            us[i_] = u = ry + (4.5 if u >= ry else -4.5)
            for u in us:
                cx, cy = (u, (y0 + y1) / 2) if along_x else ((x0 + x1) / 2, u)
                box("Hardware/Anchor bolts", "Anchor bolt 5/8 x 10 J-bolt in the grouted bond beam, 3 x 4-1/2 x 0.229 slotted plate washer (to within 1/2 in. of the sheathed face)",
                    "5/8 J-bolt", "steel", cx - 1.5, cy - 1.5, zb - 7.0, cx + 1.5, cy + 1.5, zb + S.SILL_T + 0.5)
    # crawl-space vents (course 4) and access doors (courses 4-5) in the stem wall (S-1, A-2)
    for (side, c) in SKIRT_VENTS:
        _stem_hole(stem, side, c - 8.0, c + 8.0, VENT_Z[0], VENT_Z[1], "Foundation vent 16 x 8 (screened, louvered), course 4", "16x8 foundation vent")
    for (ya, yb) in CRAWL_DOORS:
        _stem_hole(stem, "W", ya, yb, CRAWL_SILL, CRAWL_SILL + 16.0, "Crawl access door 24 x 16, face-mounted on the block (16 in. clear, R408.4), courses 4-5, jambs grouted", "24x16 crawl door")
    _lay_blocks(stem)


def dowel_pts():
    """plan points of the #4 dowel cells: every corner, both jambs of each crawl door, and no more than 8 ft apart between"""
    wc = S.BLK / 2
    pts = []
    walls = [("S", L, lambda u: (u, wc)), ("N", L, lambda u: (u, D - wc)), ("W", D, lambda u: (wc, u)), ("E", D, lambda u: (L - wc, u))]
    for side, n, xy in walls:
        fixed = [4.0, n - 4.0]
        if side == "W":
            for (a, b) in CRAWL_DOORS:
                fixed += [a - 4.0, b + 4.0]
        fixed.sort()
        us = []
        for a, b in zip(fixed[:-1], fixed[1:]):
            k = max(1, math.ceil((b - a) / 96.0 - 1e-9))
            us += [a + (b - a) * i / k for i in range(k)]
        us.append(fixed[-1])
        if side in "WE":
            us = us[1:-1]            # the corners are counted on the long walls
        pts += [xy(u) for u in us]
    return pts


def _lay_blocks(stem):
    """replace the stem wall's course boxes with the real block: 8 x 8 x 16 (7-5/8 x 7-5/8 x 15-5/8 with 3/8 in. joints) in
    running bond, the corners woven course by course; courses 1-4 hollow (two cores a block), the cores with a dowel or a
    hold-down rod grouted solid; the top course bond-beam block grouted full around its #4 bar. Openings and sleeves cut
    the blocks they pass through (the mason cuts those blocks)."""
    holes = [h for m in stem for h in m.get("holes", [])]
    ids = {id(m) for m in stem}
    M[:] = [m for m in M if id(m) not in ids]
    bk, j, ln = S.BLK, 0.375, 15.625
    zf = S.STEM_FTG_TOP
    sa, sb = S.SEWER_STEP
    # cells grouted full height: the dowel cells and the east wall's hold-down rod cells (the rods go in later, in hardware())
    grout_pts = dowel_pts() + [(L - 4.0, y_) for y_ in east_rod_ys()]

    def runs(c):
        """(side, along-x?, fixed coordinate range, slot starts) for course c"""
        ev = c % 2 == 0
        sn = [16.0 * k for k in range(42)] if ev else [8.0 + 16.0 * k for k in range(41)]
        we = [8.0 + 16.0 * k for k in range(23)] if ev else [16.0 * k for k in range(24)]
        return [("S", True, (0.0, bk), sn), ("N", True, (D - bk, D), sn), ("W", False, (0.0, bk), we), ("E", False, (L - bk, L), we)]

    def cut(lo, hi):
        hs = [h for h in holes if h[0] < hi[0] - 0.01 and lo[0] < h[3] - 0.01 and h[1] < hi[1] - 0.01 and lo[1] < h[4] - 0.01
              and h[2] < hi[2] - 0.01 and lo[2] < h[5] - 0.01]
        return hs

    def place(side, along, u0, u1, c0, c1, z0, z1, course, top):
        lo = [u0, c0, z0] if along else [c0, u0, z0]
        hi = [u1, c1, z1] if along else [c1, u1, z1]
        # an opening that takes the whole block (a vent or door the block's full height): no block
        for h in holes:
            if h[2] <= z0 + 0.01 and h[5] >= z1 - 0.01 and (h[0] <= lo[0] + 0.01 and h[3] >= hi[0] - 0.01) and (h[1] <= lo[1] + 0.01 and h[4] >= hi[1] - 0.01):
                return
        hs = cut(lo, hi)
        full = u1 - u0 > 15.0
        if top:
            nm, nom = f"Bond-beam block, course {course}, grouted full around (1) #4", "8 in. bond-beam block"
        else:
            nm, nom = (f"CMU block 8 x 8 x 16, course {course}" if full else f"CMU block, cut to {u1 - u0:.1f} in., course {course}"), "8 in. CMU"
        cores = []
        if not top and full:
            w0 = 1.0
            cl = (ln - 3 * w0) / 2
            for k in range(2):
                a_ = u0 + w0 + k * (cl + w0)
                cores.append((a_, a_ + cl))
        geo_holes = list(hs)
        for (a_, b_) in cores:
            if along:
                core = [a_, c0 + 1.25, z0 - 0.01, b_, c1 - 1.25, z1 + 0.01]
            else:
                core = [c0 + 1.25, a_, z0 - 0.01, c1 - 1.25, b_, z1 + 0.01]
            geo_holes.append(core)
            mid = ((a_ + b_) / 2, (c0 + c1) / 2) if along else ((c0 + c1) / 2, (a_ + b_) / 2)
            if any(math.hypot(px - mid[0], py - mid[1]) < 4.2 for (px, py) in grout_pts):
                box("Foundation/Grout", "Grout in a block cell (with its #4 dowel or the hold-down rod), rodded", "grout", "grout",
                    core[0], core[1], z0, core[3], core[4], z1)
        mm = box("Foundation/Bond beam" if top else "Foundation/Stem wall", nm, nom, "cmu", *lo, *hi)
        if geo_holes:
            mm["kind"] = "cutbox"
            mm["holes"] = geo_holes

    for c in range(5):
        z0 = zf + S.COURSE * c + j
        z1 = zf + S.COURSE * (c + 1)
        top = c == 4
        for (side, along, (c0, c1), starts) in runs(c):
            n = L if along else D
            for u in starts:
                u0, u1 = u, min(u + ln, n)
                if side == "N" and c == 0 and u1 > sa and u0 < sb:
                    pass                                  # over the step the courses below come up one course lower: same blocks
                place(side, along, u0, u1, c0, c1, z0, z1, c + 1, top)
    # the sewer step: one more course under course 1 where the footing drops (x 594-626)
    for u in (sa, sa + 16.0):
        place("N", True, u, u + ln, D - bk, D, zf - S.COURSE + j, zf, 0, False)

# crawl ventilation (IRC R408.2): 6-mil poly ground cover, so 1 sq ft of net free area per 1,500 sq ft of crawl (172 sq in. for
# the 1,792 sq ft crawl), cross-ventilated, one vent within 3 ft of every corner.  16 x 8 vents (45 sq in. net free area or more each)
SKIRT_VENTS = [("S", 32.0), ("S", 304.0), ("N", 32.0), ("N", 368.0), ("N", 648.0), ("E", 32.0), ("E", 344.0), ("W", 96.0), ("W", 240.0)]   # on the 8 in. block module
VENT_NFA = 45.0
VENT_Z = (S.BLK_TOP - 2 * S.COURSE, S.BLK_TOP - S.COURSE)       # course 4
CRAWL_DOORS = [(40.0, 64.0), (144.0, 168.0), (272.0, 296.0)]   # west stem wall: bays G1-G2 (hall bath cleanout), G2-G3, G3-G4
CRAWL_SILL = S.BLK_TOP - 2 * S.COURSE                            # courses 4-5


def _stem_hole(stem, side, a, b, z0, z1, name, nom):
    """cut an opening in whichever stem-wall box holds it and put the vent or door in it"""
    bk = S.BLK
    if side in "SN":
        y0, y1 = (0.0, bk) if side == "S" else (D - bk, D)
        hole = [a, y0 - 0.5, z0, b, y1 + 0.5, z1]
        part = (a, y0 + 0.5, z0, b, y0 + 1.5, z1) if side == "S" else (a, y1 - 1.5, z0, b, y1 - 0.5, z1)
    else:
        x0, x1 = (0.0, bk) if side == "W" else (L - bk, L)
        hole = [x0 - 0.5, a, z0, x1 + 0.5, b, z1]
        part = (x0 + 0.5, a, z0, x0 + 1.5, b, z1) if side == "W" else (x1 - 1.5, a, z0, x1 - 0.5, b, z1)
    hit = False
    for m in stem:
        lo, hi = m["min"], m["max"]
        ovx = lo[0] < hole[3] - 0.5 and hole[0] + 0.5 < hi[0]
        ovy = lo[1] < hole[4] - 0.5 and hole[1] + 0.5 < hi[1]
        if ovx and ovy and hi[2] > z0 and lo[2] < z1:
            m["kind"] = "cutbox"
            m.setdefault("holes", []).append(hole)
            hit = True
    if not hit:
        raise ValueError(f"no stem wall box for the opening {side} {a}-{b}")
    box("Foundation/Stem wall openings", name, nom, "steel", *part)

# ====================================================================== girders, joists, subfloor
def floor():
    z0, z1 = S.Z_PIER, S.Z_PIER + S.GIR_D
    piers = S.house_piers()
    for gi, y in enumerate(S.GIRDER_LINES):
        if gi in (0, 3):
            continue                              # the outside walls stand on the stem wall and its sill
        xs = sorted(p["x"] for p in piers if p["line"] == S.GIRDER_NAMES[gi])
        g0, g1 = S.BLK + 0.5, L - S.BLK - 0.5     # stops 1/2 in. off the stem walls' inside faces
        for k in range(3):
            joints = [xs[i] for i in range(1, len(xs) - 1) if i % 3 == (k + 1) % 3]
            yy = y - S.GIRDER_W / 2 + 1.5 * k
            for (a, b) in split(g0, g1, 240.0, joints):
                box(f"Floor/Girders/{S.GIRDER_NAMES[gi]}", f"{S.GIRDER_NAMES[gi]} ply {k + 1}", "2x12 PT", "pt", a, yy, z0, b, yy + 1.5, z1,
                    stock="2x12 PT", length=b - a)
    zj0, zj1 = z1, z1 + S.JST_D
    g = S.GIRDER_LINES
    for (xa, xb, ya, yb, kind, bi) in S.floor_joists():
        nom_ = "1-3/4 x 7-1/4 LVL" if kind.startswith("LVL") else ("2x8 PT" if kind.startswith("End joist") else "2x8")   # end joists PT like the rims
        box(f"Floor/Joists/Bay {bi + 1}", kind, nom_, "lvl" if kind.startswith("LVL") else ("pt" if nom_.endswith("PT") else "lumber"), xa, ya, zj0, xb, yb, zj1,
            stock=nom_, length=yb - ya)
    # (no ladder blocks: each plumbing wall's plates nail to the joist under their west edge, S.floor_joists)
    import mep as E_
    E_.build_plumbing()
    for (ya, yb) in [(0.0, 1.5), (D - 1.5, D)]:
        for (a, b) in split(0.0, L, 192.0):
            box("Floor/Rim", "Rim joist", "2x8 PT", "pt", a, ya, zj0, b, yb, zj1, stock="2x8 PT", length=b - a)   # PT: the porch decks sit above its bottom
    crossings = []          # drains that pass over a girder line inside the joist depth
    for p_ in E_.PIPES:
        (x0_, y0_, z0_), (x1_, y1_, z1_) = p_["p0"], p_["p1"]
        for gy in g[1:3]:
            if min(y0_, y1_) < gy < max(y0_, y1_) and abs(x1_ - x0_) < 0.1:
                t_ = (gy - y0_) / (y1_ - y0_)
                if z0_ + (z1_ - z0_) * t_ > zj0 - 1.0 and p_["sys"] in ("DWV",):
                    crossings.append((x0_, gy))
    for gy in g[1:3]:
        js = sorted(set((a_, b_) for (a_, b_, ya, yb, k, bi) in S.floor_joists() if ya - 0.01 <= gy <= yb + 0.01))   # butted ones too
        for (a0_, a1_), (b0_, b1_) in zip(js[:-1], js[1:]):
            if b0_ - a1_ < 2:
                continue
            if any(a1_ < cx < b0_ and abs(cy - gy) < 1 for cx, cy in crossings):
                for xx in (a1_, b0_ - 1.5):
                    box("Hardware/Framing angles", "A35 framing angle (joist to girder, in place of blocking)", "Simpson A35", "steel",
                        xx, gy - 1.5, zj0, xx + 1.5, gy + 1.5, zj0 + 3.0)
                continue
            box("Floor/Blocking", "Blocking over girder", "2x8", "lumber", a1_, gy - 0.75, zj0, b0_, gy + 0.75, zj1, stock="2x8", length=b0_ - a1_)
    # two flat-on-edge 2x8 blocks between the LVLs of the x 174 plumbing wall under the 50 gal water heater (about 600 lb full)
    for (xa, xb, ya_, yb_) in wh_blocks():
        box("Floor/Blocking", "Block under the water heater (2x8, between the LVLs)", "2x8", "lumber", xa, ya_, zj0, xb, yb_, zj1,
            stock="2x8", length=xb - xa)
    # subfloor sheets: 8 ft across the joists, rows staggered about 4 ft; every end joint is cut back onto a joist of the row's
    # main bay, and where a row crosses G2 / G3 a 2x8 nailer beside the other bay's joist carries the joint the rest of the way
    panels, nailers = subfloor_layout()
    for (a, y0, b, y1) in panels:
        box("Floor/Subfloor", "Subfloor sheet", "3/4 T&G plywood 4x8", "plywood", a, y0, FF - S.SUB, b, y1, FF,
            stock="3/4 T&G plywood 4x8", length=None)
    for (xa, xb, ya_, yb_) in nailers:
        box("Floor/Blocking", "Subfloor nailer (2x8, nailed to the joist beside it)", "2x8", "lumber", xa, ya_, zj0, xb, yb_, zj1,
            stock="2x8", length=yb_ - ya_)


def wh_blocks():
    """(x0, x1, y0, y1) of the two 2x8 blocks between the plumbing-wall LVLs under the water heater tank (clear of the drains)"""
    import mep as E_
    wx, wy = E_.WH_C
    js = [j for j in S.floor_joists() if j[2] < wy < j[3]]
    lo = max(j[1] for j in js if j[1] <= wx)
    hi = min(j[0] for j in js if j[0] >= wx)
    return [(lo, hi, wy - 7.75, wy - 6.25), (lo, hi, wy + 6.25, wy + 7.75)]


def subfloor_layout():
    """panels (x0, y0, x1, y1) and nailers (x0, x1, y0, y1).  Rows 4 ft wide; in each row the sheets run west to east, each cut
    back to the centre of the last joist of the row's main bay within 8 ft, so every end joint lands on a joist; odd rows start
    with a half sheet (stagger)."""
    js = S.floor_joists()
    panels, nailers = [], []
    for r in range(8):
        y0, y1 = 48.0 * r, 48.0 * r + 48.0
        # bays the row covers and how much of it
        cover = {}
        for (xa, xb, ya, yb, k, bi) in js:
            cover[bi] = max(cover.get(bi, 0.0), min(yb, y1) - max(ya, y0))
        main = max(cover, key=lambda b_: cover[b_])
        pa = max(y0, min(j[2] for j in js if j[5] == main))
        pb = min(y1, max(j[3] for j in js if j[5] == main))
        centres = sorted(set(round((xa + xb) / 2, 4) for (xa, xb, ya, yb, k, bi) in js
                             if bi == main and ya <= pa + 3.1 and yb >= pb - 3.1 and xb - xa <= 3.01
                             and 3.0 < (xa + xb) / 2 < L - 3.0))
        def nailers_for(c):
            """nailers a joint at c needs (the main bay's member under it stops short of the row's edge), or None if one
            would run into another member"""
            m = [j for j in js if j[5] == main and j[0] <= c - 0.5 and j[1] >= c + 0.5 and j[2] < (y0 + y1) / 2 + 24 and j[3] > (y0 + y1) / 2 - 24]
            m = max(m, key=lambda j: min(j[3], y1) - max(j[2], y0))
            out = []
            for (ga, gb) in ((max(y0, 1.5), m[2]), (m[3], min(y1, D - 1.5))):      # (the rims carry the outer edges)
                if gb - ga < 0.5:
                    continue
                if any(j[0] <= c - 0.5 and j[1] >= c + 0.5 and j[2] <= ga + 0.01 and j[3] >= gb - 0.01 for j in js):
                    continue
                if any(j[0] < c + 0.75 - 0.01 and j[1] > c - 0.75 + 0.01 and j[2] < gb and j[3] > ga for j in js):
                    return None
                out.append((c - 0.75, c + 0.75, ga, gb))
            return out

        joints = []
        x = 0.0
        first = 48.0 if r % 2 else 96.0
        while L - x > 96.0 or (not joints and r % 2):
            reach = x + (first if not joints else 96.0)
            cands = sorted((v for v in centres if x + 12.0 < v <= reach + 1e-6), reverse=True)
            c = next(v for v in cands if nailers_for(v) is not None)
            joints.append(c)
            nailers += nailers_for(c)
            x = c
        xs = [0.0] + joints + [L]
        for a, b in zip(xs[:-1], xs[1:]):
            panels.append((a, y0, b, y1))
    return panels, nailers


# ====================================================================== walls
def ext_wall_xy(wall, u0, u1, t0=0.0, t1=Wl.W):
    """u range along the wall (seen from outside), depth t from the outside face -> x0, y0, x1, y1"""
    if wall == "South":
        return u0, t0, u1, t1
    if wall == "North":
        return L - u1, D - t1, L - u0, D - t0
    if wall == "East":
        return L - t1, u0, L - t0, u1
    return t0, D - u1, t1, D - u0          # West


STOCK = {"stud": ("2x6 precut 104-5/8", None), "king": ("2x6 precut 104-5/8", None), "corner": ("2x6 precut 104-5/8", None),
         "backer": ("2x6 precut 104-5/8", None), "post": ("2x6 precut 104-5/8", None), "jack": ("2x6", True), "cripple": ("2x6", True),
         "sill": ("2x6", True), "top plate": ("2x6", True), "bottom plate": ("2x6", True), "header": ("2x10", True), "beam post": ("2x6", True)}


def exterior_walls():
    for wall in ("South", "North", "East", "West"):
        m, ops = Wl.frame(wall)
        g = f"Walls/Exterior/{wall}"
        for e in m:
            k = e["kind"]
            stock, cut = STOCK[k]
            if k == "header":
                for (t0, t1) in [(0.0, 1.5), (4.0, 5.5)]:
                    x0, y0, x1, y1 = ext_wall_xy(wall, e["u0"], e["u1"], t0, t1)
                    box(g, "Header ply", "2x10", "lumber", x0, y0, FF + e["z0"], x1, y1, FF + e["z1"], stock="2x10", length=e["u1"] - e["u0"])
                x0, y0, x1, y1 = ext_wall_xy(wall, e["u0"], e["u1"], 1.5, 4.0)
                box(g, "Header foam", "2 in. rigid foam", "foam", x0, y0, FF + e["z0"], x1, y1, FF + e["z1"])
                continue
            if k == "beam post":
                for i in range(4):
                    x0, y0, x1, y1 = ext_wall_xy(wall, e["u0"] + 1.5 * i, e["u0"] + 1.5 * (i + 1))
                    box("Roof/Great room beam/Posts", "Beam post ply (2x6, nailed, 4-ply, in the east wall)", "2x6", "lumber", x0, y0, FF + e["z0"], x1, y1,
                        FF + e["z1"], stock="2x6", length=e["z1"] - e["z0"])
                continue
            if k == "post":
                for i in range(3):
                    x0, y0, x1, y1 = ext_wall_xy(wall, e["u0"] + 1.5 * i, e["u0"] + 1.5 * (i + 1))
                    box(g, "Porch beam post (3-ply)", "2x6", "lumber", x0, y0, FF + e["z0"], x1, y1, FF + e["z1"], stock=stock,
                        length=e["z1"] - e["z0"])
                continue
            if k == "top plate" and e["z0"] > Wl.TOP + 0.5:
                # upper top plate: its joints fall halfway along the lower plate's pieces, so splices are 6 ft or more apart
                lo_ = [q for q in m if q["kind"] == "top plate" and q["z0"] < Wl.TOP + 0.5][0]
                mids = [(p_ + q_) / 2 for (p_, q_) in split(lo_["u0"], lo_["u1"], 192.0)]
                pieces = split(e["u0"], e["u1"], 192.0, joints=mids)
            else:
                pieces = split(e["u0"], e["u1"], 192.0) if k in ("top plate", "bottom plate") else [(e["u0"], e["u1"])]
            if wall == "East" and k == "top plate":
                pa_, pb_ = S.GR_BEAM_Y - S.GR_BEAM["b"] / 2 - 0.0625, S.GR_BEAM_Y + S.GR_BEAM["b"] / 2 + 0.0625
                nxt = []
                for (a, b) in pieces:
                    if b <= pa_ or a >= pb_:
                        nxt.append((a, b))
                        continue
                    nxt += [q for q in ((a, pa_), (pb_, b)) if q[1] - q[0] > 0.5]
                    x0, y0, x1, y1 = ext_wall_xy(wall, max(a, pa_), min(b, pb_), 0.0, 2.0)      # the outer 2 in. runs on over the pocket
                    box(g, "Top plate (outer 2 in. over the beam pocket)", "2x6", "lumber", x0, y0, FF + e["z0"], x1, y1, FF + e["z1"])
                pieces = nxt
            for (a, b) in pieces:
                x0, y0, x1, y1 = ext_wall_xy(wall, a, b)
                length = (b - a) if k in ("top plate", "bottom plate", "sill") else e["z1"] - e["z0"]
                box(g, k.capitalize(), "2x6", "lumber", x0, y0, FF + e["z0"], x1, y1, FF + e["z1"], stock=stock,
                    length=(STUD_LEN if cut is None else length))


STUD_LEN = 104.625


def interior_walls():
    p = options.plan_C()
    doors = p.doors
    n = 0
    rects = list(p.walls)
    for (x0, y0, x1, y1) in p.walls:
        horiz = (x1 - x0) > (y1 - y0)
        n += 1
        # a wall that dies into the side of another (a T) stops at that wall's studs
        for (u0, v0, u1, v1) in rects:
            if horiz and (v1 - v0) > (u1 - u0):
                cy = (y0 + y1) / 2
                if v0 + 3 < cy < v1 - 3:
                    if u0 - 0.1 <= x0 < u1 and x1 > u1 + 2:
                        x0 = u1 - 0.5
                    if u0 < x1 <= u1 + 0.1 and x0 < u0 - 2:
                        x1 = u0 + 0.5
            if not horiz and (u1 - u0) > (v1 - v0):
                cx = (x0 + x1) / 2
                if u0 + 3 < cx < u1 - 3:
                    if v0 - 0.1 <= y0 < v1 and y1 > v1 + 2:
                        y0 = v1 - 0.5
                    if v0 < y1 <= v1 + 0.1 and y0 < v0 - 2:
                        y1 = v0 + 0.5
        # an L corner (the two walls end in the same spot): the east-west wall stops at the north-south wall's face
        if horiz:
            cy = (y0 + y1) / 2
            for (u0, v0, u1, v1) in rects:
                if (v1 - v0) > (u1 - u0) and v0 - 0.1 <= cy <= v1 + 0.1 and not (v0 + 3 < cy < v1 - 3):
                    if u0 < x1 <= u1 + 0.1 and x0 < u0 - 2:
                        x1 = u0 + 0.5
                    if u0 - 0.1 <= x0 < u1 and x1 > u1 + 2:
                        x0 = u1 - 0.5
        # clip to the inside of the exterior walls
        x0, x1 = max(x0, 5.5), min(x1, L - 5.5)
        y0, y1 = max(y0, 5.5), min(y1, D - 5.5)
        if horiz:
            a, b, c = x0, x1, (y0 + y1) / 2
        else:
            a, b, c = y0, y1, (x0 + x1) / 2
        thick = min(x1 - x0, y1 - y0) - 1.0          # stud depth: the drawn wall less 1/2 in. drywall each side
        nomw = "2x6" if thick > 4.5 else "2x4"
        hd = 2.75 if nomw == "2x6" else 1.75
        if b - a < 6:
            continue
        g = f"Walls/Interior/W{n:02d}"
        # openings on this wall
        ops = []
        for d_ in doors:
            if d_["kind"] in ("slider",):
                continue
            if (d_["orient"] == "h") != horiz:
                continue
            if abs(d_["c"] - c) > 2.5:
                continue
            if not (a - 1 < d_["a"] and d_["b"] < b + 1):
                continue
            w = d_["b"] - d_["a"]
            if d_["kind"] == "pocket":
                ra, rb = (d_["a"] - w - 1, d_["b"] + 1) if d_["hinge"] == "a" else (d_["a"] - 1, d_["b"] + w + 1)
            elif d_["kind"] in ("bifold", "bypass", "opening"):
                ra, rb = d_["a"] - 0.5, d_["b"] + 0.5
            else:
                ra, rb = d_["a"] - 1.0, d_["b"] + 1.0
            ops.append((max(ra, a + 1.5), min(rb, b - 1.5), d_["kind"]))
        grl = []                                      # low framed openings (the return-air grille): plate stays whole
        for (o_, c_, ga, gb, gz) in getattr(p, "grilles", []):
            if (o_ == "h") == horiz and abs(c_ - c) < 2.5 and a - 1 < ga and gb < b + 1:
                grl.append((ga - 0.5, gb + 0.5, gz))

        def put(u0, u1, z0, z1, name, stock, length, t0=None, t1=None, nom=None):
            t0 = -hd if t0 is None else t0
            t1 = hd if t1 is None else t1
            stock = stock.replace("2x4", nomw)
            if horiz:
                box(g, name, nom or nomw, "lumber", u0, c + t0, FF + z0, u1, c + t1, FF + z1, stock=stock, length=length)
            else:
                box(g, name, nom or nomw, "lumber", c + t0, u0, FF + z0, c + t1, u1, FF + z1, stock=stock, length=length)

        top = 1.5 + STUD_LEN                  # full height: the ceiling joists sit on (or nail to) every partition's top plates
        # the two walls the ceiling joists lap over carry the ceiling: real headers over their doors
        bearing = horiz and ((abs(c - S.CJ_BEAR_HALL) < 2.5 and a > 170.0) or (abs(c - S.CJ_BEAR_MASTER) < 2.5 and b < 180.0))
        # the great room beam's west end sits in a pocket in the x 384 wall on a 4-ply post (drawn with the beam)
        pocket = None
        if not horiz and abs(c - 384.0) < 2.5 and a < S.GR_BEAM_Y < b:
            pocket = (S.GR_POST_W["y0"], S.GR_POST_W["y1"])
        cuts = sorted((ra, rb) for (ra, rb, k) in ops)
        s0 = a
        for (ra, rb) in cuts:
            if ra - s0 > 1:
                put(s0, ra, 0, 1.5, "Bottom plate", "2x4", ra - s0)
            s0 = rb
        if b - s0 > 1:
            put(s0, b, 0, 1.5, "Bottom plate", "2x4", b - s0)
        pcut = [(S.GR_BEAM_Y - S.GR_BEAM["b"] / 2 - 0.0625, S.GR_BEAM_Y + S.GR_BEAM["b"] / 2 + 0.0625)] if pocket else []
        for (pa, pb) in split(a, b, 192.0):
            for (qa, qb) in _minus(pa, pb, pcut):
                put(qa, qb, top, top + 1.5, "Top plate", "2x4", qb - qa)
        ups = [a] + [u_ for u_ in (a + 96.0 + 192.0 * k for k in range(8)) if a + 24 < u_ < b - 24] + [b]   # joints 8 ft off the lower ply's
        for (pa, pb) in zip(ups[:-1], ups[1:]):
            for (qa, qb) in _minus(pa, pb, pcut):
                put(qa, qb, top + 1.5, top + 3.0, "Top plate", "2x4", qb - qa)
        # studs @ 16 from the wall start, plus end studs
        u = a
        studs = [a]
        while u + 16 < b - 1.5:
            u += 16
            studs.append(u - 0.75)
        studs.append(b - 1.5)
        for (ra, rb, gz) in grl:
            studs = [s for s in studs if not (ra - 4.5 < s < rb + 3.0)]
            studs += [ra - 3.0, rb + 1.5]                                 # kings
            put(ra - 1.5, ra, 1.5, gz, "Jack stud", "2x4", gz - 1.5)
            put(rb, rb + 1.5, 1.5, gz, "Jack stud", "2x4", gz - 1.5)
            put(ra - 1.5, rb + 1.5, gz, gz + 1.5, "Header (flat 2x4)", "2x4", rb - ra + 3)
            uc = ra + 14.5
            while uc < rb - 1:
                put(uc, uc + 1.5, gz + 1.5, top, "Cripple", "2x4", top - gz - 1.5)
                uc += 16
        for (ra, rb, k) in ops:
            studs = [s for s in studs if not (ra - 4.5 < s < rb + 3.0)]          # nothing overlapping the jacks or kings
            studs += [ra - 3.0, rb + 1.5]                                 # kings
            put(ra - 1.5, ra, 1.5, 82.5, "Jack stud", "2x4", 81.0)
            put(rb, rb + 1.5, 1.5, 82.5, "Jack stud", "2x4", 81.0)
            if bearing:                                                   # (2) 2x6 on edge with a 1/2 in. spacer (R602.7(2))
                hh_ = 82.5 + 5.5
                for (t0, t1) in ((-1.75, -0.25), (0.25, 1.75)):
                    put(ra - 1.5, rb + 1.5, 82.5, hh_, "Header ply (2x6, bearing wall)", "2x6", rb - ra + 3, t0=t0, t1=t1, nom="2x6")
            else:
                hh_ = 84.0
                put(ra - 1.5, rb + 1.5, 82.5, 84.0, "Header (flat 2x4)", "2x4", rb - ra + 3)
            uc = ra + 14.5
            while uc < rb - 1:
                put(uc, uc + 1.5, hh_, top, "Cripple", "2x4", top - hh_)
                uc += 16
        if pocket:                                                         # the post takes the studs' place under the beam
            studs = [s_ for s_ in studs if not (pocket[0] - 1.5 < s_ < pocket[1])]
        for s in sorted(set(round(v, 2) for v in studs)):
            if a - 0.01 <= s <= b - 1.49:
                put(s, s + 1.5, 1.5, top, "Stud", "2x4 precut 104-5/8", STUD_LEN)


def wall_sheathing():
    """7/16 OSB, 4 x 10 standing, from the top plate down over the rim and the sill (its bottom edge nailed to the sill); holes at openings"""
    top = FF + S.WALL_H
    bot = S.BLK_TOP
    for wall in ("South", "North", "East", "West"):
        m, ops = Wl.frame(wall)
        u_lo, u_hi = (0.0, L) if wall in ("South", "North") else (0.0, D)
        holes_u = [(o["u_ro"][0], o["u_ro"][1], FF + (Wl.RO_HEAD - o["ro_h"] if o["kind"] == "window" else 0.0), FF + Wl.RO_HEAD) for o in ops]
        if wall == "East":                       # notched around the ends of the two east porch beams
            holes_u += [(0.0, 3.5, S.LVL_BOT, S.PLATE + 1.0), (D - 3.5, D, S.LVL_BOT, S.PLATE + 1.0)]
        u = u_lo
        while u < u_hi - 0.1:
            a, b = u, min(u + 48.0, u_hi)
            x0, y0, x1, y1 = ext_wall_xy(wall, a, b, -0.4375, 0.0)
            holes = []
            for (ha, hb, hz0, hz1) in holes_u:
                if hb > a and ha < b:
                    hx0, hy0, hx1, hy1 = ext_wall_xy(wall, max(ha, a), min(hb, b), -1.0, 0.5)
                    holes.append([hx0, hy0, hz0, hx1, hy1, hz1])
            mm = box("Sheathing/Walls", f"Wall sheathing ({wall})", "7/16 OSB 4x10", "osb", x0, y0, bot, x1, y1, top, stock="7/16 OSB 4x10")
            if holes:
                mm["kind"] = "cutbox"
                mm["holes"] = holes
            u += 48.0
    # gable sheathing: the west gable frame and the open east end truss
    zt = lambda y: S.PLATE + S.HEEL + min(y, D - y) * S.PITCH - 3.9
    pts = [(0.0, S.PLATE), (D, S.PLATE), (D, zt(D)), (D / 2, zt(D / 2)), (0.0, zt(0))]
    prism("Sheathing/Gables", "Gable sheathing (west)", "7/16 OSB", "osb", "yz", pts, -0.4375, 0.0, stock="7/16 OSB 4x8 (gables)")
    prism("Sheathing/Gables", "Gable sheathing (east porch end)", "7/16 OSB", "osb", "yz", pts, L + 144.0, L + 144.4375,
          stock="7/16 OSB 4x8 (gables)")


# ====================================================================== roof
def zt_top(y):
    """top of the rafters (and the porch trusses' top chords) at plan y, eave tails included"""
    return S.PLATE + S.HEEL + min(y, D - y) * S.PITCH


TH = S.TC / math.cos(math.atan(S.PITCH))


def web(g, x0, x1, p, q, name):
    (ya, za), (yb, zb) = p, q
    dy, dz = yb - ya, zb - za
    n = math.hypot(dy, dz)
    oy, oz = -dz / n * 1.75, dy / n * 1.75
    pts = [(ya + oy, za + oz), (yb + oy, zb + oz), (yb - oy, zb - oz), (ya - oy, za - oz)]
    prism(g, name, "2x4", "truss", "yz", pts, x0, x1)


PTH = S.P_TC / math.cos(math.atan(S.PITCH))     # the porch trusses' 2x4 top chords
TAIL_TH = S.TAIL_D / math.cos(math.atan(S.PITCH))


def _rafter(g, x0, south, tail=True, name="Rafter"):
    """one 2x10 rafter, x0 its west face: the main piece with its birdsmouth (full 5-1/2 in. seat on the wall plates) from the
    wall's outside face to the ridge board, and its tail, ripped to 5-1/2 in. deep, out to the sub-fascia"""
    mid = D / 2
    if south:
        yw, yi, yr, ye = 0.0, S.SEAT, mid - 0.75, -S.EAVE
    else:
        yw, yi, yr, ye = D, D - S.SEAT, mid + 0.75, D + S.EAVE
    pts = [(yw, zt_top(yw)), (yr, zt_top(yr)), (yr, zt_top(yr) - TH), (yi, S.PLATE), (yw, S.PLATE)]
    ln = (abs(yr - yw) + (S.EAVE if tail else 0.0)) / math.cos(math.atan(S.PITCH))
    prism(g, name, "2x10", "lumber", "yz", pts, x0, x0 + 1.5, stock="2x10", length=ln)
    if tail:
        pts = [(ye, zt_top(ye)), (yw, zt_top(yw)), (yw, zt_top(yw) - TAIL_TH), (ye, zt_top(ye) - TAIL_TH)]
        prism(g, name + " tail (ripped to 5-1/2 in.)", "2x10", "lumber", "yz", pts, x0, x0 + 1.5)


def _ceiling_joist(g, xc, y0, y1, grade):
    """a 2x10 ceiling joist on the plates (or lapped over a bearing line); an end on an outside wall is clipped to the roof's slope"""
    za, zb = S.PLATE, S.PLATE + S.CJ_D
    clip = lambda y: zt_top(y) - 0.75                                  # stays 3/4 in. under the roof deck
    pts = []
    if y0 < 1.0:
        yc = (zb - clip(0.0)) / S.PITCH
        pts = [(0.0, za), (y1, za), (y1, zb), (yc, zb), (0.0, clip(0.0))]
    elif y1 > D - 1.0:
        yc = D - (zb - clip(D)) / S.PITCH
        pts = [(y0, za), (D, za), (D, clip(D)), (yc, zb), (y0, zb)]
    if pts:
        prism(g, f"Ceiling joist (2x10 SP {grade}, the rafter tie)", "2x10", "lumber", "yz", pts, xc - 0.75, xc + 0.75,
              stock="2x10" + (" No. 1" if grade == "No. 1" else ""), length=y1 - y0)
    else:
        box(g, f"Ceiling joist (2x10 SP {grade}, the rafter tie)", "2x10", "lumber", xc - 0.75, y0, za, xc + 0.75, y1, zb,
            stock="2x10" + (" No. 1" if grade == "No. 1" else ""), length=y1 - y0)


def _gable_frame(g, x0, drop):
    """site-built 2x4 gable-end frame on an end wall: bottom chord on edge on the top plate, a top chord under each slope (dropped
    3-1/2 in. for the rake outlookers at the west gable), studs @ 24 in."""
    mid = D / 2
    x1 = x0 + 1.5
    top = lambda y: zt_top(y) - drop
    for (ya, yb) in ((0.0, mid), (mid, D)):
        box(g, "Gable frame bottom chord (2x4 on edge, nailed to the top plate)", "2x4", "lumber", x0, ya, S.PLATE, x1, yb, S.PLATE + S.P_BC,
            stock="2x4", length=yb - ya)
    for (ya, yb) in [(0.0, mid), (mid, D)]:
        pts = [(ya, top(ya)), (yb, top(yb)), (yb, top(yb) - PTH), (ya, top(ya) - PTH)]
        prism(g, "Gable frame top chord (2x4)", "2x4", "lumber", "yz", pts, x0, x1, stock="2x4", length=mid / math.cos(math.atan(S.PITCH)))
    for yy in range(24, int(D), 24):
        if abs(yy - mid) < 2:
            continue
        h = top(yy) - PTH - 0.5 - (S.PLATE + S.P_BC)
        box(g, "Gable stud", "2x4", "lumber", x0, yy - 0.75, S.PLATE + S.P_BC, x1, yy + 0.75, top(yy) - PTH - 0.5, stock="2x4", length=h)
    box(g, "Ridge post (2x4 under the ridge board's end)", "2x4", "lumber", x0, mid - 1.75, S.PLATE + S.P_BC, x1, mid + 1.75,
        top(mid) - PTH - 0.5, stock="2x4", length=top(mid) - PTH - 0.5 - S.PLATE - S.P_BC)


def roof_framing():
    """rafters 2x10 @ 16 in. on a 2x12 ridge board, 2x10 ceiling joists beside them as the rafter ties, butted and scabbed over the bearing
    walls and the great room beam; gable-end frames at the west wall and at the east wall (the porch side, closed off with plywood)"""
    mid = D / 2
    for r in S.rafters():
        x = r["x"]
        g = f"Roof/Rafters/Pair at {x / 12:g} ft"
        _rafter(g, r["xs"] - 0.75, True, tail=abs(r["xs"] - S.CHIMNEY_TAIL_CUT) > 1.0)
        _rafter(g, r["xn"] - 0.75, False)

    for (xc, y0, y1, side, grade) in S.ceiling_joists():        # (headed off at the attic stair and the framed openings)
        _ceiling_joist(f"Roof/Ceiling joists/{'South' if side == 'S' else 'North'}", xc, y0, y1, grade)
    for (ox0, ox1, oy0, oy1, what) in S.CEIL_OPENINGS:
        for (ya, yb) in ((oy0 - 3.0, oy0), (oy1, oy1 + 3.0)):
            for k in range(2):
                box("Roof/Ceiling openings", f"Header ply (2x10, in joist hangers): {what}", "2x10", "lumber", ox0, ya + 1.5 * k, S.PLATE, ox1,
                    ya + 1.5 * (k + 1), S.PLATE + S.CJ_D, stock="2x10", length=ox1 - ox0)
    # ridge board: 2x12 between the gable frames, the rafters' plumb cuts nailed to it; its top in line with the rafters' tops
    zr = zt_top(mid - 0.75)
    for (a, b) in split(1.5, L - 1.5, 192.0, [192.0, 384.0, 576.0]):
        box("Roof/Ridge board", "Ridge board (2x12)", "2x12", "lumber", a, mid - 0.75, zr - S.RIDGE_D, b, mid + 0.75, zr, stock="2x12", length=b - a)
    _gable_frame("Roof/Gable frames/West", 0.0, 3.5)
    _gable_frame("Roof/Gable frames/East (porch side)", L - 1.5, 0.0)
    # the great room beam: dropped and exposed below the ceiling, both ends in pockets on posts in the walls
    xa, xb = S.GR_BEAM_X
    yb0, yb1 = S.GR_BEAM_Y - S.GR_BEAM["b"] / 2, S.GR_BEAM_Y + S.GR_BEAM["b"] / 2
    box("Roof/Great room beam", "Great room beam: 5-1/8 x 16-1/2 glulam, architectural appearance, stained (dropped, exposed)",
        "5-1/8 x 16-1/2 glulam 24F-V4", "glulam", xa, yb0, S.GR_BEAM_BOT, xb, yb1, S.GR_BEAM_TOP, stock="5-1/8 x 16-1/2 glulam", length=xb - xa)
    for (pd, nom, nply, axis_w) in ((S.GR_POST_W, "2x4", 4, 3.5),):          # (the east post is framed in the east wall, exterior_walls)
        for k in range(nply):
            ya = pd["y0"] + 1.5 * k
            box("Roof/Great room beam/Posts", f"Beam post ply ({nom}, nailed, {nply}-ply, in the wall)", nom, "lumber", pd["x0"], ya, FF + 1.5,
                pd["x1"], ya + 1.5, S.GR_BEAM_BOT, stock=nom, length=S.GR_BEAM_BOT - FF - 1.5)
    # porch trusses: stock commons with a raised heel (top chords in the rafters' plane), the last one the GE2 structural gable
    for t in S.trusses():
        x = t["x"]
        x0 = min(x - 0.75, L + 144.0 - 1.5)
        x1 = x0 + 1.5
        g = f"Roof/Trusses/{t['kind']} at {x / 12:g} ft"
        box(g, "Bottom chord", "2x4", "truss", x0, 0, S.PLATE, x1, D, S.PLATE + S.P_BC)
        for (ya, yb) in [(-S.EAVE, mid), (mid, D + S.EAVE)]:
            pts = [(ya, zt_top(ya)), (yb, zt_top(yb)), (yb, zt_top(yb) - PTH), (ya, zt_top(ya) - PTH)]
            prism(g, "Top chord", "2x4", "truss", "yz", pts, x0, x1)
        box(g, "Heel block (raised heel)", "2x4", "truss", x0, 0.0, S.PLATE + S.P_BC, x1, 3.5, zt_top(3.5) - PTH)
        box(g, "Heel block (raised heel)", "2x4", "truss", x0, D - 3.5, S.PLATE + S.P_BC, x1, D, zt_top(3.5) - PTH)
        if t["kind"] == "GE2":
            for yy in range(24, int(D), 24):
                if abs(yy - mid) < 2:
                    continue
                box(g, "Gable stud", "2x4", "truss", x0, yy - 0.75, S.PLATE + S.P_BC, x1, yy + 0.75, zt_top(yy) - PTH - 0.5)
        else:
            zb = S.PLATE + S.P_BC
            for (ya, yb) in [(D / 3, D / 4), (D / 3, mid), (2 * D / 3, mid), (2 * D / 3, 3 * D / 4)]:
                web(g, x0, x1, (ya, zb), (yb, zt_top(yb) - PTH), "Web")
    # roof sheathing: 4 ft rows up each slope, 8 ft along the house, staggered
    run = D / 2 + S.EAVE
    slope_len = run / math.cos(math.atan(S.PITCH))
    xa_all, xb_all = -S.RAKE, L + 144.0 + S.RAKE
    cosA, sinA = math.cos(math.atan(S.PITCH)), math.sin(math.atan(S.PITCH))
    for side in (0, 1):
        s = 0.0
        row = 0
        while s < slope_len - 0.1:
            s1 = min(s + 48.0, slope_len)
            ya = -S.EAVE + s * cosA
            yb = -S.EAVE + s1 * cosA
            if side == 1:
                ya, yb = D + S.EAVE - s * cosA, D + S.EAVE - s1 * cosA
            za, zb = zt_top(ya), zt_top(yb)
            pts = [(ya, za), (yb, zb), (yb - (sinA * S.DECK_T if side == 0 else -sinA * S.DECK_T), zb + cosA * S.DECK_T),
                   (ya - (sinA * S.DECK_T if side == 0 else -sinA * S.DECK_T), za + cosA * S.DECK_T)]
            # house sheets stop on the east gable frame's top chord (x = L - 3/4); over the open east porch (no ceiling, owner 2026-12-16) the deck is
            # sanded plywood, good face down and stained, laid from x = L
            for (lo, hi, porch) in ((xa_all, L - 0.75, False), (L - 0.75, xb_all, True)):
                x = lo - (48.0 if row % 2 else 0.0)
                while x < hi:
                    a, b = max(x, lo), min(x + 96.0, hi)
                    if porch:
                        prism("Sheathing/Roof", "Porch roof sheathing (east, sanded face down)", "5/8 APA-rated 32/16 plywood, sanded face down", "osb", "yz", pts, a, b,
                              stock="5/8 rated 32/16 plywood 4x8, sanded")
                    else:
                        prism("Sheathing/Roof", "Roof sheathing", "5/8 roof sheathing 4x8", "osb", "yz", pts, a, b, stock="5/8 roof sheathing 4x8")
                    x += 96.0
            s = s1
            row += 1
    # sub-fascia on the rafter tails (and the porch trusses'), rake ladders
    for yy, sgn in [(-S.EAVE, -1), (D + S.EAVE, 1)]:
        z = zt_top(yy)
        y0, y1 = (yy - 1.5, yy) if sgn < 0 else (yy, yy + 1.5)
        cuts_ = [xa_all, 144.0, 304.0, 480.0, 640.0, xb_all]           # every joint centred on a rafter tail
        for (a, b) in zip(cuts_[:-1], cuts_[1:]):
            box("Roof/Fascia", "Sub-fascia", "2x6", "lumber", a, y0, z - 5.5, b, y1, z, stock="2x6", length=b - a)
    for (xa, xb) in [(-S.RAKE, 0.0), (L + 144.0, L + 144.0 + S.RAKE)]:
        for yy in range(0, int(D) + 1, 24):
            box("Roof/Rake ladders", "Outlooker", "2x4", "lumber", xa, yy - 0.75, zt_top(yy) - 3.5, xb, yy + 0.75, zt_top(yy),
                stock="2x4", length=S.RAKE)
        fx0, fx1 = (xa, xa + 1.5) if xa < 0 else (xb - 1.5, xb)
        for (ya, yb) in [(-S.EAVE, D / 2), (D / 2, D + S.EAVE)]:
            pts = [(ya, zt_top(ya)), (yb, zt_top(yb)), (yb, zt_top(yb) - 5.5), (ya, zt_top(ya) - 5.5)]
            prism("Roof/Rake ladders", "Fly rafter", "2x6", "lumber", "yz", pts, fx0, fx1, stock="2x6", length=slope_len)


# ====================================================================== porches
def _minus(a, b, cuts):
    """the pieces of [a, b] left after taking out each (c0, c1) in cuts"""
    out = [(a, b)]
    for (c0, c1) in cuts:
        nxt = []
        for (p0, p1) in out:
            if c1 <= p0 or c0 >= p1:
                nxt.append((p0, p1))
                continue
            if c0 - p0 > 0.5:
                nxt.append((p0, c0))
            if p1 - c1 > 0.5:
                nxt.append((c1, p1))
        out = nxt
    return out


GABLE_BRACE_YS = (96.0, 144.0, 192.0, 236.0, 288.0)     # about every 4 ft (236: clear of a cable on the chords)        # diagonal braces (and, at the west gable, their bottom-chord laterals)
STRONGBACK_Z = 182.25                          # bottom of the 2x4 strongback: about mid-height of the tallest gable studs


def gable_bracing():
    """BCSI-B3-style bracing at the three gable frames (the west gable, the house's east gable frame over the porch, and the porch's
    open-end GE2 truss): a 2x6 strongback flat across the gable studs at mid-height, and 2x4 diagonals from it down at about 45 deg
    to 2x4 laterals flat on the ceiling joists (in the house) or on the porch trusses' bottom chords"""
    g = "Roof/Gable bracing"
    zs0, zs1 = STRONGBACK_Z, STRONGBACK_Z + 1.5
    for (xg, sgn, za, lat) in ((1.5, 1, S.PLATE + S.BC, True), (L - 1.5, -1, S.PLATE + S.BC, True),
                               (L + 144.0 - 1.5, -1, S.PLATE + S.P_BC, False)):
        xs0, xs1 = (xg, xg + 5.5) if sgn > 0 else (xg - 5.5, xg)
        box(g, "Gable strongback (2x6, its depth into the attic, on a 2x4 scab at each gable stud)", "2x6", "lumber", xs0, GABLE_BRACE_YS[0], zs0, xs1,
            GABLE_BRACE_YS[-1], zs1, stock="2x6", length=GABLE_BRACE_YS[-1] - GABLE_BRACE_YS[0])
        xf = xs1 if sgn > 0 else xs0
        run = zs0 - (za + 1.5) + 4.0                               # about 45 deg
        for y in GABLE_BRACE_YS:
            yb0 = y - 0.75
            pts = [(xf, zs0 + 1.5), (xf, zs0), (xf + sgn * run, za + 1.5), (xf + sgn * (run + 4.5), za + 1.5)]
            if sgn < 0:
                pts = pts[::-1]
            prism(g, "Gable brace diagonal (2x4)", "2x4", "lumber", "xz", pts, yb0, yb0 + 1.5, stock="2x4", length=math.hypot(run, zs0 - za))
            if lat:                                                # a lateral flat on the ceiling joists, across five of them
                xl0, xl1 = (xg, xg + 74.0) if sgn > 0 else (xg - 74.0, xg)
                box(g, "Lateral (2x4 flat on the ceiling joists, under the gable brace)", "2x4", "lumber", xl0, y - 1.75, za, xl1, y + 1.75, za + 1.5,
                    stock="2x4", length=74.0)


ATTIC_STAIR = S.ATTIC_STAIR                      # clear opening 22-1/2 x 54 between doubled trimmer joists, south of the beam


def attic_stair():
    """the opening is framed in the ceiling joists: the joist at x 465-1/2 is cut and headed off with doubled 2x10 headers into
    doubled trimmers (one joist sistered, one pair added); the stair hangs from the headers and trimmers"""
    x0, x1, y0, y1 = ATTIC_STAIR
    g = "Roof/Attic stair"
    za, zb = S.PLATE, S.PLATE + S.CJ_D
    ye = S.GR_BEAM_Y + 2.5                                   # south wall plate to 2-1/2 in. onto the beam
    _ceiling_joist(g, x0 - 0.75, 0.0, ye, "No. 2")           # sister on the joist west of the opening
    for k in range(2):
        _ceiling_joist(g, x1 + 0.75 + 1.5 * k, 0.0, ye, "No. 2")
    for (ya, yb) in ((y0 - 3.0, y0), (y1, y1 + 3.0)):
        for k in range(2):
            box(g, "Attic stair header ply (2x10, in joist hangers)", "2x10", "lumber", x0, ya + 1.5 * k, za, x1,
                ya + 1.5 * (k + 1), zb, stock="2x10", length=x1 - x0)


def attic_closure():
    """the east porch is open to its trusses: the attic over the house is closed off at the truss over the east wall (x = L)
    with plywood on its east (porch) face, from the bottom of its bottom chord to the roof deck. It holds the blown insulation
    (the dam) and keeps birds and wasps out of the attic. The plywood is notched around the porch bracing where the laterals and
    diagonals land on that truss's bottom chord (the gaps sealed with foam), so the bracing still laps onto the truss."""
    zt = lambda y: zt_top(y) - 0.05            # to the roof deck's underside
    za = S.PLATE + S.P_BC                      # top of the gable frame's bottom chord; the porch bracing lies on it, 3 in. deep with the diagonals
    zb = za + 3.0
    xa, xb = L, L + 0.625
    nm, nom, st = "Attic closure (east gable frame, porch face)", "5/8 rated plywood, sanded face east", "5/8 rated 32/16 plywood 4x8, sanded"
    yc = (zb - zt(0.0)) / S.PITCH                 # near the walls the roof deck comes down below the bracing band
    pts = [(yc, zb), (D - yc, zb), (D / 2, zt(D / 2))]
    prism("Porches/East/Closure", nm, nom, "osb", "yz", pts, xa, xb, stock=st)
    box("Porches/East/Closure", nm + ", over the bottom chord", nom, "osb", xa, 0.0, S.PLATE, xb, D, za, stock=st)
    cuts = [(y - 6.0, y + 6.0) for y in (96.0, 192.0, 288.0)]           # the bracing ends
    top = lambda y: min(zb, zt(y))
    for (a, b) in _minus(0.0, D, cuts):
        ys = [a] + [q for q in (yc, D - yc) if a < q < b] + [b]
        pts = [(a, za), (b, za)] + [(q, top(q)) for q in reversed(ys)]
        prism("Porches/East/Closure", nm + ", between the bracing", nom, "osb", "yz", pts, xa, xb, stock=st)
    # out over the truss tails at both eaves, from the soffit up to the roof deck: the eave bays over the house don't open onto the porch
    for (yw, ye) in ((0.0, -S.EAVE), (D, D + S.EAVE)):
        zw_ = S.PLATE + S.HEEL - TAIL_TH                     # the ripped tails' underside at the wall and at the eave
        pts = [(yw, zw_ + 0.05), (ye, S.TAIL_BOT_AT_EAVE + 0.05), (ye, zt(ye)), (yw, zt(yw))]
        prism("Porches/East/Closure", nm + ", over the eave tails", nom, "osb", "yz", pts, xa, xb, stock=st)


def porch_truss_bracing():
    """the open east-end truss has no wall under it: its bottom chord is braced back to the house in the bottom-chord plane
    (BCSI-B3): 2x4 laterals flat on the chords at the quarter points, and 2x4 diagonals from the end truss to the house's east gable frame"""
    g = "Roof/Porch truss bracing"
    za = S.PLATE + S.P_BC
    x0, x1 = L + 0.625, L + 144.0 - 1.5        # from the closure on the east gable frame (an A35 through it into the frame's bottom
    #                                            chord) to the gable studs on the end truss
    for y in (96.0, 192.0, 288.0):
        box(g, "Bottom-chord lateral (2x4 flat)", "2x4", "lumber", x0, y - 1.75, za, x1, y + 1.75, za + 1.5, stock="2x4", length=x1 - x0)
    for (ya, yb) in ((6.0, 96.0), (192.0, 96.0), (192.0, 288.0), (378.0, 288.0)):
        ax_, ay_, bx_, by_ = x1, ya, x0, yb
        ln = math.hypot(bx_ - ax_, by_ - ay_)
        nx, ny = -(by_ - ay_) / ln * 1.75, (bx_ - ax_) / ln * 1.75
        pts = [(ax_ + nx, ay_ + ny), (bx_ + nx, by_ + ny), (bx_ - nx, by_ - ny), (ax_ - nx, ay_ - ny)]
        prism(g, "Bottom-chord diagonal (2x4 flat over the laterals; V-cut where two meet)", "2x4", "lumber", "xy", pts, za + 1.5, za + 3.0, stock="2x4", length=ln)
        # where it crosses a chord between the laterals it would float 1-1/2 in. up: a 2x4 block on the chord under it, nailed both ways
        for tx in [t["x"] for t in S.trusses() if x0 + 6 < t["x"] < x1 - 6]:
            fy = ay_ + (by_ - ay_) * (tx - ax_) / (bx_ - ax_)
            if all(abs(fy - yl) > 6.0 for yl in (96.0, 192.0, 288.0)):
                box(g, "Block under a diagonal on a chord (2x4 flat, 6 in.)", "2x4", "lumber", tx - 0.75, fy - 3.0, za, tx + 0.75, fy + 3.0, za + 1.5,
                    stock="2x4", length=6.0)


def east_porch():
    g = "Porches/East"
    for (yb0, yb1) in [(0.0, 3.5), (D - 3.5, D)]:
        for k in range(2):
            box(g + "/Beams", "Porch beam ply", "1-3/4 x 11-7/8 LVL", "lvl", L - 5.5, yb0 + 1.75 * k, S.LVL_BOT, L + 144.0,
                yb0 + 1.75 * (k + 1), S.LVL_TOP, stock="1-3/4 x 11-7/8 LVL", length=149.5)
        # the inside 1-1/2 in. of the wall corner beside the beam end: a 2x12 filler bolted to the beam, over the corner post
        yf = (3.5, 5.0) if yb0 == 0.0 else (D - 5.0, D - 3.5)
        box(g + "/Beams", "Beam end filler (2x12, bolted to the beam)", "2x12", "lumber", L - 5.5, yf[0], S.LVL_BOT, L, yf[1], S.LVL_TOP,
            stock="2x12", length=5.5)
    for (x, y) in S.EP_POSTS:                              # the 3-1/2 in. LVL on a 5-1/2 in. post: 2 in. filler inside, so both caps engage
        ya_, yb_ = (3.5, 5.5) if y < D / 2 else (D - 5.5, D - 3.5)
        box(g + "/Beams", "Beam filler over the outer post (2x12 + 1/2 in. plywood, bolted to the LVL)", "2x12", "lumber", x - 2.75, ya_, S.LVL_BOT,
            x + 2.75, yb_, S.LVL_TOP, stock="2x12", length=5.5)
    zpb = S.Z_PPIER + 1.0                                  # on the pier, in an ABU66Z standoff base
    for (x, y) in S.EP_POSTS:
        box(g + "/Posts", "Porch post", "6x6 PT", "pt", x - 2.75, y - 2.75, zpb, x + 2.75, y + 2.75,
            S.LVL_BOT, stock="6x6 PT", length=S.LVL_BOT - zpb)
    zg0 = S.Z_PPIER
    for x in S.EP_GIRDERS:
        ga, gb = (0.0, D) if x != S.EP_POST_X else (5.5, D - 5.5)      # the outer girder runs between the corner posts
        for k in range(2):
            for (a, b) in split(ga, gb, 192.0):
                box(g + "/Girders", "Porch girder ply", "2x10 PT", "pt", x - 1.5 + 1.5 * k, a, zg0, x + 1.5 * k, b, zg0 + S.PG_D,
                    stock="2x10 PT", length=b - a)
    zj0 = zg0 + S.PG_D
    posts = [(x - 2.75, y - 2.75, x + 2.75, y + 2.75) for (x, y) in S.EP_POSTS]
    yas = [16.0 * k for k in range(int(D // 16) + 1) if 16.0 * k < D - 1.5 - 8]
    yas.append(D - 1.5)                                  # the north edge joist (the deck boards end on it)
    for ya in yas:
        xe = L + 142.5                                   # to the rim's inside face
        if any(ya < q[3] and ya + 1.5 > q[1] for q in posts):
            xe = posts[0][0]                             # the edge joists stop at the corner post, in a concealed-flange hanger
            box("Hardware/Hangers", "Concealed-flange hanger (edge joist to corner post)", "Simpson LUC26Z", "steel", xe - 0.12, ya - 0.1, zj0 + 0.5,
                xe, ya + 1.6, zj0 + S.PJ_D - 0.5)
        box(g + "/Joists", "Porch joist", "2x8 PT", "pt", L + 2.0, ya, zj0, xe, ya + 1.5, zj0 + S.PJ_D, stock="2x8 PT", length=xe - L - 2.0)
    box(g + "/Joists", "Sister joist under the deck boards' end joint (each end bears 1-1/2 in.)", "2x8 PT", "pt", L + 2.0, 190.5, zj0,
        L + 142.5, 192.0, zj0 + S.PJ_D, stock="2x8 PT", length=140.5)
    for (a, b) in split(posts[0][3], posts[1][1], 192.0):          # the rim runs between the corner posts
        box(g + "/Joists", "Porch rim", "2x8 PT", "pt", L + 142.5, a, zj0, L + 144.0, b, zj0 + S.PJ_D, stock="2x8 PT", length=b - a)
    x = L + 0.4375 + DECK_GAP                      # 1/2 in. off the sheathing (siding stops above the deck)
    while x < L + 144.0 - 1:
        xb = min(x + 5.5, L + 144.0)
        cuts = [(q[1], q[3]) for q in posts if x < q[2] and xb > q[0]]        # notched around the posts
        for (a0, b0) in split(0.0, D, 192.0):
            for (a, b) in _minus(a0, b0, cuts):
                box(g + "/Decking", "Deck board", "5/4x6 PT", "decking", x, a, S.PORCH_DECK - S.DECKING, xb, b,
                    S.PORCH_DECK, stock="5/4x6 PT", length=b - a)
        x += 5.625
    steps(g + "/Steps", "x", L + 144.0, 104.0, 176.0, +1)
    # open to the trusses (no ceiling): each light's pancake box screws to a 2x4 block between two bottom chords, flush with
    # their bottoms, under the bracing lateral
    for (lx, ly) in S.EP_LIGHTS:
        k = math.floor(lx / 24.0)
        ba, bb = 24.0 * k + 0.75, 24.0 * (k + 1) - 0.75
        box(g + "/Light blocks", "Light block (2x4 between the bottom chords)", "2x4", "lumber", ba, ly - 0.75, S.PLATE, bb, ly + 0.75, S.PLATE + S.P_BC,
            stock="2x4", length=bb - ba)


def steps(g, axis, edge, a, b, sgn):
    """3 risers; two 2x12 treads (two boards each) on 3 PT 2x12 stringers; concrete pad"""
    run = S.TREAD * (S.STEP_RISERS - 1)
    for k in range(S.STEP_RISERS - 1):
        zt = S.PORCH_DECK - S.RISER * (k + 1)
        d0 = edge + sgn * S.TREAD * k
        d1 = edge + sgn * S.TREAD * (k + 1)
        if axis == "x":
            box(g, "Step tread", "2x12 PT", "decking", min(d0, d1), a, zt - 1.5, max(d0, d1), b, zt, stock="2x12 PT", length=b - a)
        else:
            box(g, "Step tread", "2x12 PT", "decking", a, min(d0, d1), zt - 1.5, b, max(d0, d1), zt, stock="2x12 PT", length=b - a)
    for s in (a + 1, (a + b) / 2, b - 2.5):
        if axis == "x":
            pts = [(edge, S.PORCH_DECK - 1), (edge + sgn * run, S.STEP_PAD), (edge + sgn * run, S.STEP_PAD + 4), (edge, S.PORCH_DECK - 1 - 0.1)]
            pts = [(edge, S.PORCH_DECK - 1.0), (edge + sgn * (run + 2), S.STEP_PAD), (edge, S.STEP_PAD)]
            prism(g, "Stringer", "2x12 PT", "pt", "xz", pts, s, s + 1.5, stock="2x12 PT", length=run * 1.25)
        else:
            pts = [(edge, S.PORCH_DECK - 1.0), (edge + sgn * (run + 2), S.STEP_PAD), (edge, S.STEP_PAD)]
            prism(g, "Stringer", "2x12 PT", "pt", "yz", pts, s, s + 1.5, stock="2x12 PT", length=run * 1.25)
    d0, d1 = edge + sgn * run, edge + sgn * (run + 36)
    if axis == "x":
        box(g, "Landing pad", "4 in. concrete", "concrete", min(d0, d1), a - 6, S.STEP_PAD - 4, max(d0, d1), b + 6, S.STEP_PAD)
    else:
        box(g, "Landing pad", "4 in. concrete", "concrete", a - 6, min(d0, d1), S.STEP_PAD - 4, b + 6, max(d0, d1), S.STEP_PAD)


def fp_rafter_xs():
    """front porch rafters (west faces): 24 in. o.c. inside, and the two end rafters set 1-1/2 in. past the porch ends so their
    beam hangers clear the corner posts' caps and fillers (end bays 25-1/2 in.: span-rated 32/16 deck)"""
    x0, x1 = S.FRONT[0], S.FRONT[2]
    inner = [x0 + 24.0 * k for k in range(1, int((x1 - x0) // 24))]
    # a hanger's face flange needs about 1-1/2 in. of clear beam beside the rafter: keep every rafter that far from a post's
    # filler and cap (post faces +-2-1/2 in.)
    for i, xa in enumerate(inner):
        for (px, _) in S.FP_POSTS:
            if px - 2.5 - 1.6 < xa + 1.5 and xa < px + 2.5 + 1.6:
                inner[i] = px - 2.5 - 1.6 - 1.5 if xa < px else px + 2.5 + 1.6
    return [x0 - 2.5] + inner + [x1 + 1.0]


def front_porch():
    g = "Porches/Front"
    x0, x1 = S.FRONT[0], S.FRONT[2]
    box(g + "/Roof", "Ledger", "2x8 PT", "pt", x0 - 4.5, -1.9375, S.FP_LEDGER_TOP - 7.25, x1 + 4.5, -0.4375, S.FP_LEDGER_TOP, stock="2x8 PT",
        length=x1 - x0 + 9.0)                  # as long as the beam, so the end rafters' hangers have ledger under both flanges
    yb = S.FP_POST_Y + 1.5
    for xa in fp_rafter_xs():
        dd = S.FP_RAFTER_D * math.sqrt(1 + S.FP_PITCH ** 2)
        zw, zb = S.FP_LEDGER_TOP, S.FP_LEDGER_TOP - (-yb - 1.9375) * S.FP_PITCH
        pts = [(-1.9375, zw), (yb, zb), (yb, zb - dd), (-1.9375, zw - dd)]
        prism(g + "/Roof", "Rafter", "2x6", "lumber", "yz", pts, xa, xa + 1.5, stock="2x6", length=-yb)
    # exposed porch roof (owner, 2026-12-16): no ceiling. The porch light's pancake box screws to a 2x6 block between two
    # rafters, flush with their bottoms, so nothing hangs in the open bay but the fixture.
    lx, ly = S.FP_LIGHT
    k = math.floor((lx - x0) / 24.0)
    ba, bb = x0 + 24.0 * k + 1.5, min(x0 + 24.0 * (k + 1), x1 - 1.5)
    ya, yb2 = ly - 0.75, ly + 0.75
    dd = S.FP_RAFTER_D * math.sqrt(1 + S.FP_PITCH ** 2)
    zt = lambda y_: S.FP_LEDGER_TOP + (y_ + 1.9375) * S.FP_PITCH
    pts = [(ya, zt(ya)), (yb2, zt(yb2)), (yb2, zt(yb2) - dd), (ya, zt(ya) - dd)]
    prism(g + "/Roof", "Light block", "2x6", "lumber", "yz", pts, ba, bb, stock="2x6", length=bb - ba)
    for k in range(2):
        box(g + "/Beam", "Beam ply", "2x8 PT", "pt", x0 - 4.5, S.FP_POST_Y - 1.5 + 1.5 * k, S.FP_BEAM_BOT, x1 + 4.5, S.FP_POST_Y + 1.5 * k,
            S.FP_BEAM_TOP, stock="2x8 PT", length=x1 - x0 + 9)
    # the beam is 3 in. on a 5-1/2 in. post: 1-1/4 in. fillers (3/4 + 1/2 in. PT plywood, glued and nailed) bring it out to the post
    # faces so both post caps nail to it: continuous on the south face (it also backs the gutter), at each post on the north face
    box(g + "/Beam", "Beam filler, south face, continuous (3/4 + 1/2 PT plywood)", "1-1/4 PT plywood", "pt", x0 - 4.5, S.FP_POST_Y - 2.75, S.FP_BEAM_BOT,
        x1 + 4.5, S.FP_POST_Y - 1.5, S.FP_BEAM_TOP)
    for (px, py) in S.FP_POSTS:
        box(g + "/Beam", "Beam filler over the post, north face (3/4 + 1/2 PT plywood)", "1-1/4 PT plywood", "pt", px - 2.5, py + 1.5, S.FP_BEAM_BOT,
            px + 2.5, py + 2.75, S.FP_BEAM_TOP)
    # roof sheathing on the rafters
    za = S.FP_LEDGER_TOP
    zb = S.FP_RAFTER_TOP_AT_BEAM
    pts = [(-0.4375, za), (S.FP_POST_Y - 1.5, zb), (S.FP_POST_Y - 1.5, zb + S.DECK_T), (-0.4375, za + S.DECK_T)]
    prism(g + "/Roof", "Porch roof sheathing", "5/8 APA-rated 32/16 plywood, sanded face down", "osb", "yz", pts, x0 - 6, x1 + 6, stock="5/8 rated 32/16 plywood 4x8, sanded")
    zpb = S.Z_PPIER + 1.0
    for (x, y) in S.FP_POSTS:
        box(g + "/Posts", "Porch post", "6x6 PT", "pt", x - 2.75, y - 2.75, zpb, x + 2.75, y + 2.75,
            S.FP_BEAM_BOT, stock="6x6 PT", length=S.FP_BEAM_BOT - zpb)
    zg0 = S.Z_PPIER
    for y in S.FP_GIRDERS:
        ga, gb = S.FP_GIRDER_X[y]
        cuts = [(px - 2.75, px + 2.75) for (px, py) in S.FP_POSTS if abs(py - y) < 1] if abs(y - S.FP_POST_Y) < 1 else []
        for (a, b) in _minus(ga, gb, cuts):                           # the post-line girder runs between the posts
            for k in range(2):
                box(g + "/Girders", "Porch girder ply", "2x10 PT", "pt", a, y - 1.5 + 1.5 * k, zg0, b, y + 1.5 * k, zg0 + S.PG_D,
                    stock="2x10 PT", length=b - a)
    zj0 = zg0 + S.PG_D
    posts = [(x - 2.75, y - 2.75, x + 2.75, y + 2.75) for (x, y) in S.FP_POSTS]
    xas = [x0 + 16.0 * k for k in range(int((x1 - x0) // 16) + 1) if x0 + 16.0 * k < x1 - 1.5 - 8]
    xas.append(x1 - 1.5)                                 # the east edge joist (the deck boards end on it)
    for xa in xas:
        ys = -94.5                                       # from the rim's inside face
        if any(xa < q[2] and xa + 1.5 > q[0] for q in posts):
            ys = posts[0][3]                             # the edge joists stop at the corner posts, in a concealed-flange hanger
            box("Hardware/Hangers", "Concealed-flange hanger (edge joist to corner post)", "Simpson LUC26Z", "steel", xa - 0.1, ys, zj0 + 0.5,
                xa + 1.6, ys + 0.12, zj0 + S.PJ_D - 0.5)
        box(g + "/Joists", "Porch joist", "2x8 PT", "pt", xa, ys, zj0, xa + 1.5, -1.75, zj0 + S.PJ_D, stock="2x8 PT", length=-1.75 - ys)
    for (a, b) in _minus(x0, x1, [(q[0], q[2]) for q in posts]):      # the rim runs between the posts
        box(g + "/Joists", "Porch rim", "2x8 PT", "pt", a, -96.0, zj0, b, -94.5, zj0 + S.PJ_D, stock="2x8 PT", length=b - a)
    y = -96.0
    while y < -0.4375 - DECK_GAP - 0.01:                 # stops 1/2 in. off the sheathing (the siding ends 1 in. above the deck)
        yb_ = min(y + 5.5, -0.4375 - DECK_GAP)
        for (a, b) in _minus(x0, x1, [(q[0], q[2]) for q in posts if y < q[3] and yb_ > q[1]]):     # notched around the posts
            box(g + "/Decking", "Deck board", "5/4x6 PT", "decking", a, y, S.PORCH_DECK - S.DECKING, b, yb_, S.PORCH_DECK,
                stock="5/4x6 PT", length=b - a)
        y += 5.625
    steps(g + "/Steps", "y", -96.0, 504.0, 576.0, -1)


# ====================================================================== envelope and openings (for looks; hidden by default in FreeCAD)
SIDING_PORCH_BOT = S.PORCH_DECK + 1.0        # bottom of the siding behind the porch decks (deck top + 1 in.)
DECK_GAP = 0.5                               # porch deck boards stop 1/2 in. off the wall sheathing


def envelope():
    for wall in ("South", "North", "East", "West"):
        m, ops = Wl.frame(wall)
        u_lo, u_hi = (0.0, L) if wall in ("South", "North") else (0.0, D)
        z0, z1 = S.SID_BOT, FF + S.WALL_H
        x0, y0, x1, y1 = ext_wall_xy(wall, u_lo, u_hi, -1.25, -0.4375)
        holes = []
        for o in ops:
            ha, hb = o["u_ro"]
            hz0 = FF + (Wl.RO_HEAD - o["ro_h"] if o["kind"] == "window" else 0.0)
            hx0, hy0, hx1, hy1 = ext_wall_xy(wall, ha, hb, -2.0, 0.5)
            holes.append([hx0, hy0, hz0, hx1, hy1, FF + Wl.RO_HEAD])
            # the unit itself: frame + glass
            fx0, fy0, fx1, fy1 = ext_wall_xy(wall, ha + 0.25, hb - 0.25, 0.5, 3.0)
            box("Openings", f"{o['kind'].capitalize()} {o['mark']}", o["kind"], "frame", fx0, fy0, hz0 + 0.25, fx1, fy1, FF + Wl.RO_HEAD - 0.25)
            gx0, gy0, gx1, gy1 = ext_wall_xy(wall, ha + 2.5, hb - 2.5, 0.2, 0.6)
            box("Openings", "Glass" if o["kind"] == "window" else "Door panel", o["kind"], "glass" if o["kind"] == "window" else "door",
                gx0, gy0, hz0 + 2.5, gx1, gy1, FF + Wl.RO_HEAD - 2.5)
        # behind the porch decks the siding stops 1 in. above the deck on a Z-flashing (deck boards 1/2 in. off the sheathing);
        # the sheathing below gets a self-adhered membrane down over the rim
        if wall == "East":
            z0 = SIDING_PORCH_BOT
        if wall == "South":
            hx0, hy0, hx1, hy1 = ext_wall_xy(wall, S.FRONT[0], S.FRONT[2], -2.0, 0.5)
            holes.append([hx0, hy0, z0 - 0.5, hx1, hy1, SIDING_PORCH_BOT])
        mm = box("Envelope/Siding", f"R-panel siding ({wall})", "26 ga R-panel", "siding", x0, y0, z0, x1, y1, z1)
        mm["kind"] = "cutbox"
        mm["holes"] = holes
        if wall in ("South", "East"):
            ua, ub = (S.FRONT[0], S.FRONT[2]) if wall == "South" else (0.0, D)
            fx0, fy0, fx1, fy1 = ext_wall_xy(wall, ua, ub, -1.5, -0.4375)
            box("Envelope/Flashing", f"Z-flashing and trim at the porch deck ({wall})", "Z-flashing + base trim", "siding",
                fx0, fy0, SIDING_PORCH_BOT - 0.5, fx1, fy1, SIDING_PORCH_BOT)
    zt = lambda y: S.PLATE + S.HEEL + min(y, D - y) * S.PITCH - 3.9
    pts = [(0.0, S.PLATE), (D, S.PLATE), (D, zt(D)), (D / 2, zt(D / 2)), (0.0, zt(0))]
    prism("Envelope/Siding", "R-panel siding (west gable)", "26 ga R-panel", "siding", "yz", pts, -1.25, -0.4375)
    prism("Envelope/Siding", "R-panel siding (east gable)", "26 ga R-panel", "siding", "yz", pts, L + 144.4375, L + 145.25)
    # roofing on both slopes
    for side in (0, 1):
        ya, yb = (-S.EAVE, D / 2) if side == 0 else (D / 2, D + S.EAVE)
        off = S.DECK_T + 0.1
        pts = [(ya, zt_top(ya) + off), (yb, zt_top(yb) + off), (yb, zt_top(yb) + off + 0.75), (ya, zt_top(ya) + off + 0.75)]
        prism("Envelope/Roofing", "R-panel roofing", "26 ga R-panel", "roof", "yz", pts, -S.RAKE, L + 144.0 + S.RAKE)
    # PT lattice skirts around the porch decks (left open at the steps)
    zl = S.PORCH_DECK - S.DECKING - S.PJ_D
    for (x0, y0, x1, y1) in [(L + 144.0, 0.0, L + 144.75, 104.0), (L + 144.0, 176.0, L + 144.75, D), (L, -0.75, L + 144.0, 0.0),
                             (L, D, L + 144.0, D + 0.75), (S.FRONT[0], -96.75, 504.0, -96.0), (576.0, -96.75, S.FRONT[2], -96.0),
                             (S.FRONT[0] - 0.75, -96.0, S.FRONT[0], -10.0), (S.FRONT[2], -96.0, S.FRONT[2] + 0.75, -10.0)]:
        box("Envelope/Lattice", "Lattice skirt", "PT lattice", "lattice", x0, y0, 0.0, x1, y1, zl)
    za, zb = S.FP_LEDGER_TOP + S.DECK_T + 0.1, S.FP_RAFTER_TOP_AT_BEAM + S.DECK_T + 0.1
    pts = [(-0.4375, za), (S.FP_POST_Y - 1.5, zb), (S.FP_POST_Y - 1.5, zb + 0.75), (-0.4375, za + 0.75)]
    prism("Envelope/Roofing", "R-panel roofing (front porch)", "26 ga R-panel", "roof", "yz", pts, S.FRONT[0] - 6, S.FRONT[2] + 6)


# ====================================================================== schedules
STOCK_LENGTHS = [96, 120, 144, 168, 192, 216, 240]


def lumber_schedule():
    """purchase list: sheets by count (gables by area), precut studs by count, and cut lumber nested onto stock boards:
    every piece over 8 ft buys its own board at the next stock length; shorter pieces are packed onto 16 ft boards
    (first-fit decreasing, 1/8 in. kerf)."""
    rows = defaultdict(int)
    sheets = Counter()
    short = defaultdict(list)
    for m in M:
        st = m.get("stock")
        if not st:
            continue
        if "gables" in st:
            ys = [p[0] for p in m["pts"]]
            zs = [p[1] for p in m["pts"]]
            area = 0.5 * abs(sum(ys[i] * zs[(i + 1) % len(ys)] - ys[(i + 1) % len(ys)] * zs[i] for i in range(len(ys)))) / 144
            sheets[st] += math.ceil(area / 32)
            continue
        if "4x8" in st or "4x10" in st:
            sheets[st] += 1
            continue
        if "precut" in st:
            rows[(st, "precut")] += 1
            continue
        ln = m.get("len") or 0
        if ln > 96.01:
            trim = 1.0 if st.startswith("6x6") else -0.01            # posts: an inch to square both ends
            buy = next((s_ for s_ in STOCK_LENGTHS if s_ >= ln + trim), math.ceil(ln / 24) * 24)
            rows[(st, f"{buy // 12} ft")] += 1
        else:
            short[st].append(ln + 0.125)
    for st, pieces in short.items():
        bins = []
        for ln in sorted(pieces, reverse=True):
            for i, rem in enumerate(bins):
                if rem >= ln:
                    bins[i] -= ln
                    break
            else:
                bins.append(192.0 - ln)
        rows[(st, "16 ft (short pieces nested)")] += len(bins)
    out = [(k[0], k[1], v) for k, v in sorted(rows.items())]
    out += [(k, "sheet", v) for k, v in sorted(sheets.items())]
    return out


def mep_parts():
    import mep as E
    E.build()
    grp = {"DWV": "Plumbing/Drains", "SEWER": "Plumbing/Building sewer", "VENT": "Plumbing/Vents", "COLD": "Plumbing/Cold", "HOT": "Plumbing/Hot",
           "COND": "Plumbing/Condensate and relief"}
    mat = {"DWV": "pvc", "SEWER": "pvc", "VENT": "vent", "COLD": "cold", "HOT": "hot", "COND": "pvc"}
    for p in E.PIPES:
        if math.dist(p["p0"], p["p1"]) < 0.5:
            continue
        add(grp[p["sys"]], p["desc"], p["size"], mat[p["sys"]], "tube", p0=list(p["p0"]), p1=list(p["p1"]), r=E.OD[p["size"]] / 2)
    dg = {"SUP": "HVAC/Supply ducts", "RET": "HVAC/Return duct", "EXH": "HVAC/Exhaust ducts", "DRY": "HVAC/Dryer duct", "LS": "HVAC/Line set"}
    for d_ in E.DUCTS:
        if math.dist(d_["p0"], d_["p1"]) < 0.5:
            continue
        add(dg[d_["sys"]], d_["desc"], f"{d_['d']} in.", "duct" if d_["sys"] in ("SUP", "RET") else "exhaust", "tube",
            p0=list(d_["p0"]), p1=list(d_["p1"]), r=d_["d"] / 2 + (1.0 if d_["sys"] in ("SUP", "RET") else 0.0))
    a = E.AH["box"]
    box("HVAC/Air handler", "Air handler", "2-1/2 ton, 5 kW", "equipment", *a)
    box("HVAC/Air handler", "Return stand with filter rack", "sheet metal", "equipment", *E.AH_STAND)
    # the dropped ceiling over the laundry's north end: 2x4 framing hung from the ceiling, 1/2 in. drywall, with the supply and
    # return ducts in it (they run south to where the attic is high enough)
    bx0, by0, bx1, by1, bz = E.BULKHEAD
    xa_, ya_ = (a[0] + a[3]) / 2, (a[1] + a[4]) / 2
    under = box("Envelope/Dropped ceiling", "Dropped ceiling over the water heater and air handler: 1/2 in. drywall on 2x4 framing", "1/2 in. drywall",
                "drywall", bx0, by0, bz - 0.5, bx1, by1, bz)
    under["kind"] = "cutbox"
    under["holes"] = [[xa_ - 9.0, ya_ - 9.0, bz - 1.0, xa_ + 9.0, ya_ + 9.0, bz + 1.0], [214.5 - 9.0, 366.0 - 9.0, bz - 1.0, 214.5 + 9.0, 366.0 + 9.0, bz + 1.0]]
    box("Envelope/Dropped ceiling", "Dropped ceiling, south face (1/2 in. drywall)", "1/2 in. drywall", "drywall", bx0, by0 - 0.5, bz - 0.5, bx1, by0, E.CEIL)
    h = E.HP["box"]
    box("HVAC/Heat pump", "Heat pump outdoor unit", "2-1/2 ton", "equipment", *h)
    box("HVAC/Heat pump", "Equipment pad", "42 x 42 pad", "concrete", *E.HP_PAD)
    add("Plumbing/Water heater", "Water heater 50 gal electric", "50 gal", "equipment", "cyl", c=list(E.WH_C), r=11.0, z0=FF + 1.5, z1=FF + 60)
    add("Plumbing/Water heater", "Water heater drain pan", "26 in. pan", "equipment", "cyl", c=list(E.WH_C), r=13.0, z0=FF, z1=FF + 1.5)
    box("Plumbing/Manifold", "PEX manifolds (hot over cold) with the main shut-off", "PEX manifold 14-port", "cold", *E.MANIFOLD_BOX)
    for c_ in E.CABLES:
        if math.dist(c_["p0"], c_["p1"]) < 0.05:
            continue
        w_ = c_["wire"]
        mat_ = "feeder" if c_["ckt"] == 0 else ("wire240" if w_ in ("6/3", "10/3", "10/2", "8/2", "LFMC") else "wire")
        grp_ = "Wiring/Service" if c_["ckt"] == 0 else f"Wiring/Circuit {c_['ckt']:02d}"
        add(grp_, c_["desc"], w_ + (" NM-B" if "/" in w_ and "UF" not in w_ and c_["ckt"] != 0 else ""), mat_, "tube", p0=list(c_["p0"]), p1=list(c_["p1"]), r=E.CABLE_R[w_])
    # every hanger, clip, strap, stand, riser clamp, stub-out bracket and cable staple (mep.build_supports)
    for sp_ in E.SUPPORTS:
        h_ = 0.6 if sp_["cat"] == "Cable" else 1.0
        box("Supports/" + sp_["cat"], sp_["name"], sp_["nom"], "steel" if "plastic" not in sp_["nom"] else "pvc",
            sp_["x"] - h_, sp_["y"] - h_, sp_["z"] - h_, sp_["x"] + h_, sp_["y"] + h_, sp_["z"] + h_)
    for (x0, y0, x1, y1) in E.GUARDS:
        for (a_, b_) in split(x0, x1, 192.0):
            box("Electrical/Guard strips", "Guard strip (1x2) along the attic cable chase", "1x2", "lumber", a_, y0, E.ZA, b_, y1, E.ZA + 1.5,
                stock="1x2", length=b_ - a_)
    P_ = E.PANEL
    box("Electrical/Panel", "Panel", "200 A 40-space", "equipment", P_["x0"], P_["y0"], P_["z0"], P_["x1"], P_["y1"], P_["z1"])
    Mt = E.METER
    box("Electrical/Meter-main", "Meter-main", "200 A meter-main", "equipment", Mt["x"] - 7, Mt["y"], Mt["z"] - 15, Mt["x"] + 7, Mt["y"] + 5, Mt["z"] + 15)
    for dv in E.DEV:
        t = dv["t"]
        w = 3.0 if t not in ("FAN",) else 12.0
        z = dv["z"]
        zt = (z, z + 2.125) if t in ("L", "LR", "FAN", "EF", "SD", "LP") else (z - 2.0, z + 2.0)
        if t == "LP" and (dv["y"] < 0 or dv["x"] > L):
            zt = (z, z + 0.5)                       # front porch: a 1/2 in. pancake box on the light block (exposed rafters)
        box("Electrical/Devices", f"{t} (circuit {dv['ckt']})", t, "device", dv["x"] - w / 2, dv["y"] - w / 2, zt[0], dv["x"] + w / 2, dv["y"] + w / 2, zt[1])


def wood_stove():
    g = "Wood stove"
    x, sy, cy, zt = S.STOVE_X, S.STOVE_Y, S.CHIM_Y, S.THIMBLE_Z
    box(g, "Hearth pad (non-combustible)", "hearth pad 54x56", "concrete", x - 27, 6.5, FF, x + 27, 62.5, FF + 1.5)
    box(g, "Wall heat shield (cement board on 1 in. non-combustible spacers, open 1 in. at the bottom and top; the stone is its face)", "wall heat shield 52x96", "steel", x - 26, 7.5, FF + 2.5, x + 26, 8.1, zt + 13.5)
    # the stove sits 22-3/4 in. off the living room's west wall: the shield turns the corner and runs along that wall too, from the
    # corner to 18 in. past the stove's front, built the same way (1 in. air space, open top and bottom)
    xw = S.LIVING_WEST_FACE
    box(g, "Side wall heat shield (west wall, around the corner; same build)", "wall heat shield, side", "steel", xw + 1.0, 8.1, FF + 2.5, xw + 1.6,
        sy + 11.0 + 18.0, zt + 13.5)
    box(g, "Wood stove body", "wood stove (by owner)", "black", x - 11, sy - 11, FF + 7.5, x + 11, sy + 11, FF + 33)
    for xa, ya in ((x - 10, sy - 10), (x + 8, sy - 10), (x - 10, sy + 8), (x + 8, sy + 8)):
        box(g, "Stove leg", "wood stove (by owner)", "black", xa, ya, FF + 1.5, xa + 2, ya + 2, FF + 7.5)
    add(g + "/Pipe", "Stove connector pipe (vertical)", '6" double-wall stovepipe', "steel", "tube", p0=[x, sy - 3.5, FF + 33], p1=[x, sy - 3.5, zt], r=3.3)
    add(g + "/Pipe", "Stove connector through the insulated wall thimble", '6" double-wall stovepipe', "steel", "tube", p0=[x, sy - 3.5, zt], p1=[x, cy, zt], r=3.3)
    add(g + "/Pipe", "Class A insulated chimney (outside)", '6" Class A chimney (8" OD)', "steel", "tube", p0=[x, cy, zt - 14], p1=[x, cy, S.CHIM_TOP], r=S.CHIM_R)
    add(g, "Chimney cap", "chimney cap", "steel", "cyl", c=[x, cy], r=5.5, z0=S.CHIM_TOP, z1=S.CHIM_TOP + 6)
    hw = "Hardware/Chimney"
    box(hw, "Insulated wall thimble", "Class A insulated wall thimble 14-1/2 in.", "steel", x - 7.25, -0.5, zt - 7.25, x + 7.25, 5.5, zt + 7.25)
    for nm, z in (("Thimble header (flat 2x6)", zt + 7.25), ("Thimble sill (flat 2x6)", zt - 8.75), ("Blocking behind the tee support (flat 2x6)", zt - 17.0),
                  ("Blocking behind the wall band (flat 2x6)", S.PLATE - 14.0)):
        box("Walls/Exterior/South", nm, "2x6", "lumber", 408.75, 0.0, z, 431.25, 5.5, z + 1.5, stock="2x6", length=22.5)
    box(hw, "Tee with cleanout and wall support bracket", "Chimney tee + wall support", "steel", x - 6, -1.0, zt - 16, x + 6, cy + 4.5, zt - 14)
    box(hw, "Wall band", "Chimney wall band", "steel", x - 5, -1.0, S.PLATE - 14.0, x + 5, cy + 4.5, S.PLATE - 12.5)
    zr_ = S.PLATE + S.HEEL + cy * S.PITCH + S.DECK_T + 1.25
    box(hw, "Roof flashing and storm collar where the chimney passes the eave", "Chimney flashing for R-panel + storm collar", "steel",
        x - 10, cy - 10, zr_ - 0.5, x + 10, cy + 10, zr_ + 1.0)
    zc = zr_ + 60.0
    box(hw, "Roof brace kit (collar 5 ft above the roof)", "Chimney roof brace kit", "steel", x - 4.6, cy - 4.6, zc, x + 4.6, cy + 4.6, zc + 1.5)
    for xf in (x - 24.0, x + 24.0):          # legs to feet screwed through the roofing into the truss top chords at 396 / 444
        add(hw, "Chimney brace leg", "chimney brace leg (part of the kit)", "steel", "tube", p0=[xf, cy + 40.0, S.PLATE + S.HEEL + (cy + 40.0) * S.PITCH + 2.0],
            p1=[x, cy, zc + 0.75], r=0.5)


def east_segment_ends():
    """(y0, y1) of the outer king stud at each side of every east-wall opening (segment ends of the shear wall)"""
    m, ops = Wl.frame("East")
    out = []
    for o in ops:
        ra, rb = o["u_ro"]
        ks = [e for e in m if e["kind"] == "king"]
        lo = min((e for e in ks if e["u1"] <= ra + 0.01), key=lambda e: e["u0"] if ra - e["u0"] < 8 else 1e9)
        hi = max((e for e in ks if e["u0"] >= rb - 0.01), key=lambda e: e["u1"] if e["u1"] - rb < 8 else -1e9)
        out += [(lo["u0"], lo["u1"]), (hi["u0"], hi["u1"])]
    return out


def _cable_in_box(x0, y0, z0, x1, y1, z1):
    """does any cable run pass through this box (sampled every 1/2 in.)"""
    import mep as E
    for c_ in E.CABLES:
        a, b = c_["p0"], c_["p1"]
        if max(a[0], b[0]) < x0 or min(a[0], b[0]) > x1 or max(a[1], b[1]) < y0 or min(a[1], b[1]) > y1 or max(a[2], b[2]) < z0 or min(a[2], b[2]) > z1:
            continue
        n = max(2, int(math.dist(a, b) / 0.5))
        for k in range(n + 1):
            q = [a[i] + (b[i] - a[i]) * k / n for i in range(3)]
            if x0 < q[0] < x1 and y0 < q[1] < y1 and z0 < q[2] < z1:
                return True
    return False


def _east_rod(i, yk0, yk1):
    """east wall hold-down i: (studs added to the king to reach the HDU face, rod y): the rod on a block cell centre (8n+4),
    within 3/4 in."""
    south = i % 2 == 0
    want = yk0 - 1.3125 if south else yk1 + 1.3125
    ry_ = 8.0 * round((want - 4.0) / 8.0) + 4.0
    face = ry_ + 1.3125 if south else ry_ - 1.3125
    n_add = round(abs((yk0 if south else yk1) - face) / 1.5)
    face = yk0 - 1.5 * n_add if south else yk1 + 1.5 * n_add
    return n_add, (face - 1.3125 if south else face + 1.3125)


def east_rod_ys():
    return [_east_rod(i, a, b)[1] for i, (a, b) in enumerate(east_segment_ends())]


def hardware():
    """metal connectors that tie the structure together, placed where they go (counts feed S-7 and the estimate)"""
    import mep as E
    # rafter to wall: an H2.5A at each rafter's seat (on the rafter's free face), H10A on the porch trusses on the LVL beams (the
    # open porch roof is the end zone: about 730 lb net uplift per bearing, S.checks()); LSTA18 ridge straps over the ridge board
    # at every pair (wind uplift at the ridge, R802.4.6, in place of collar ties so the attic keeps its headroom)
    for r in S.rafters():
        for (xr, xj, ya, yb) in ((r["xs"], r["cj_s"], 1.0, 4.5), (r["xn"], r["cj_n"], D - 4.5, D - 1.0)):
            xf = xr - 0.87 if xj > xr else xr + 0.75                      # the face away from the ceiling joist
            box("Hardware/Hurricane ties", "H2.5A hurricane tie (rafter to plate)", "Simpson H2.5A", "steel",
                xf, ya, S.PLATE - 1.5, xf + 0.12, yb, S.PLATE + 3.5)
        zr = zt_top(D / 2)
        box("Hardware/Straps", "LSTA18 ridge strap (south rafter to north rafter over the ridge board)", "Simpson LSTA18", "steel",
            r["xs"] - 0.6, D / 2 - 9.0, zr - 0.1, r["xn"] + 0.6, D / 2 + 9.0, zr)
        # the ceiling joists butt over the bearing line: an MSTA36 strap on each face across the joint is the rafter tie's splice
        for xf in (r["cj"] - 0.81, r["cj"] + 0.75):
            box("Hardware/Straps", "MSTA36 strap (ceiling joist splice over the bearing line, each face)", "Simpson MSTA36", "steel",
                xf, r["bear"] - 18.0, S.PLATE + 4.0, xf + 0.06, r["bear"] + 18.0, S.PLATE + 5.25)
    for t in S.trusses():
        x0 = min(t["x"] - 0.75, L + 144.0 - 1.5)
        for (ya, yb) in ((1.0, 4.5), (D - 4.5, D - 1.0)):
            box("Hardware/Hurricane ties", "H10A hurricane tie (porch truss to LVL beam)", "Simpson H10A", "steel",
                x0 + 1.5, ya, S.PLATE - 4.5, x0 + 1.62, yb, S.PLATE + 4.0)
    # gable frames to the end walls: A35 every 24 in. (west), every 16 in. on the east frame's attic face (the roof's shear into
    # the east wall, about 150 plf, S.checks())
    for y in range(12, int(D), 24):
        box("Hardware/Framing angles", "A35 framing angle (gable frame to top plate)", "Simpson A35", "steel", 1.5, y, S.PLATE - 1.5, 1.62, y + 1.5, S.PLATE + 1.5)
    y = 12.0
    while y < D - 12.0:
        box("Hardware/Framing angles", "A35 framing angle (east gable frame to the east wall's top plate, shear)", "Simpson A35", "steel",
            L - 1.62, y, S.PLATE - 1.5, L - 1.5, y + 1.5, S.PLATE + 1.5)
        y += S.EAST_A35_OC
    # the great room beam's ends sit in pockets in the walls' top plates: a CS16 strap ties the cut plates across each pocket
    # (R602.6.1), and the beam is toe-screwed down into its post
    for (xa_, xb_) in ((S.GR_POST_W["x0"], S.GR_POST_W["x1"]), (S.GR_POST_E["x0"] - 0.0, S.GR_BEAM_X[1])):
        box("Hardware/Straps", "CS16 coil strap over the beam pocket (cut top plates tied across, R602.6.1)", "Simpson CS16", "steel",
            (xa_ + xb_) / 2 - 0.625, S.GR_BEAM_Y - 18.0, S.PLATE, (xa_ + xb_) / 2 + 0.625, S.GR_BEAM_Y + 18.0, S.PLATE + 0.06)
    # west gable: the wall sheathing stops at the top plate and the gable sheathing starts there, so an LSTA24 strap ties each
    # gable stud to the wall stud under it across the plate line (outside face, under the sheathing)
    for yy in range(24, int(D), 24):
        if abs(yy - D / 2) < 2:
            continue
        box("Hardware/Straps", "LSTA24 strap (gable stud to wall stud across the plate line, west gable)", "Simpson LSTA24", "steel",
            -0.06, yy - 0.625, S.PLATE - 12.0, 0.0, yy + 0.625, S.PLATE + 12.0)
    # east wall: each full-height sheathed segment end beside an opening gets an HDU2 on its end post, its 5/8 in. rod cast into
    # the wall footing and up a grouted block cell (cells on the 8 in. module, centres at 8n+4), in two pieces with a coupler
    # 2 in. under the subfloor like the corner rods; the end post is the king stud plus studs nailed on so the HDU's face sits
    # 1-5/16 in. from the rod
    ends = east_segment_ends()
    for i, (yk0, yk1) in enumerate(ends):
        south = i % 2 == 0                                   # first of each pair: the king stud south of the opening
        n_add, ry_ = _east_rod(i, yk0, yk1)
        face = ry_ + 1.3125 if south else ry_ - 1.3125      # the HDU's back
        m_e, _ = Wl.frame("East")
        for k in range(n_add):
            ya = (yk0 - 1.5 * (k + 1)) if south else (yk1 + 1.5 * k)
            if any(e["u0"] < ya + 1.49 and ya + 0.01 < e["u1"] and e["kind"] not in ("header", "top plate", "bottom plate", "sill", "cripple")
                   and e["z0"] < 10 for e in m_e):
                continue                                     # a stud of the opening's framing is already there
            box("Walls/Exterior/East", "Hold-down end post stud (nailed to the king stud, 10d @ 6 staggered)", "2x6", "lumber",
                L - 5.5, ya, FF + 1.5, L, ya + 1.5, FF + 1.5 + S.STUD, stock="2x6 precut 104-5/8", length=S.STUD)
        rx_ = L - 4.0
        z_cp = FF - 0.75 - 2.0 - 1.9
        add("Hardware/Hold-downs", "Hold-down rod, lower piece: 5/8 in. all-thread cast into the wall footing (heavy hex nut on a 2-1/2 x 2-1/2 x 1/4 in. plate washer, 5 in. up), up a grouted cell and through the sill", "5/8 all-thread", "steel", "tube",
            p0=[rx_, ry_, S.STEM_FTG_BOT + 5.0], p1=[rx_, ry_, z_cp], r=0.3125)
        add("Hardware/Hold-downs", "Coupler nut 5/8 in., 2 in. under the subfloor (the rod's two pieces)", "5/8 coupler nut", "steel", "tube",
            p0=[rx_, ry_, z_cp], p1=[rx_, ry_, z_cp + 1.875], r=0.5)
        add("Hardware/Hold-downs", "Hold-down rod, upper piece: 5/8 in. all-thread, after the wall is up, into the coupler; nut and washer on the HDU2", "5/8 all-thread", "steel", "tube",
            p0=[rx_, ry_, z_cp + 1.875], p1=[rx_, ry_, FF + 1.5 + 10.5], r=0.3125)
        y0h, y1h = (face - 3.25, face) if south else (face, face + 3.25)
        box("Hardware/Hold-downs", "HDU2-SDS2.5 hold-down on the east wall segment's end post (6 SDS 1/4 x 2-1/2 screws)", "Simpson HDU2-SDS2.5", "steel",
            L - 5.4, y0h, FF + 1.5, L - 2.6, y1h, FF + 1.5 + 8.7)
    # partitions under the ceiling joists: the ones across the joists nail up into each joist; the ones along the joists (between
    # them) get flat 2x4 blocks between the two joists every 24 in. for the top plate and the drywall's edge
    drops = [(c_["p0"][0], c_["p0"][1]) for c_ in E.CABLES if abs(c_["p0"][2] - c_["p1"][2]) > 2 and math.dist(c_["p0"][:2], c_["p1"][:2]) < 0.1]
    drops += [(p_["p0"][0], p_["p0"][1]) for p_ in E.PIPES if p_["sys"] == "VENT" and abs(p_["p0"][2] - p_["p1"][2]) > 20]
    for d_ in E.DUCTS:
        if abs(d_["p0"][2] - d_["p1"][2]) > 5 and math.dist(d_["p0"][:2], d_["p1"][:2]) < 1:
            for oy in (-d_["d"] / 2 - 1, 0.0, d_["d"] / 2 + 1):
                drops.append((d_["p0"][0], d_["p0"][1] + oy))
    cjs = S.ceiling_joists()
    for m in [m for m in M if m["group"].startswith("Walls/Interior") and m["name"] == "Top plate" and m["min"][2] > S.PLATE - 1.6]:
        lo, hi = m["min"], m["max"]
        if hi[0] - lo[0] > hi[1] - lo[1]:
            continue
        cx = (lo[0] + hi[0]) / 2
        hw = (hi[0] - lo[0]) / 2
        if any(min(a_ + 1.5, cx + hw) - max(a_, cx - hw) >= 0.75 for (a_, b_) in S.chord_lines() if b_ - a_ < 2.0):
            continue                                              # a joist over the plate: the plate nails up into it
        y = lo[1] + 12.0
        while y < hi[1] - 6.0:
            here = sorted(c for (c, y0, y1, sd, gr) in cjs if y0 <= y <= y1)
            west = max([c for c in here if c + 0.75 <= cx - 0.5], default=None)
            east = min([c for c in here if c - 0.75 >= cx + 0.5], default=None)
            if west is not None and east is not None and east - west < 20:
                ba, bb = west + 0.75, east - 0.75
                if not any(ba < dx < bb and y - 4 < dy < y + 5.5 for dx, dy in drops) and not _cable_in_box(ba, y, S.PLATE, bb, y + 3.5, S.PLATE + 1.5):
                    box("Roof/Partition blocking", "Flat 2x4 block between ceiling joists over a partition", "2x4", "lumber",
                        ba, y, S.PLATE, bb, y + 3.5, S.PLATE + 1.5, stock="2x4", length=bb - ba)
            y += 24.0
    # floor joist ends on the stem walls' sills: H2.5AZ
    for (xa, xb, ya, yb, kind, bi) in S.floor_joists():
        for yy in ((ya + 0.5,) if ya < 6 else ()) + ((yb - 3.5,) if yb > D - 6 else ()):
            box("Hardware/Hurricane ties", "H2.5AZ hurricane tie (joist to sill)", "Simpson H2.5AZ", "steel", xb, yy, S.BLK_TOP, xb + 0.12, yy + 3.0, S.BLK_TOP + 4.5)
    # east porch: post bases on the girders, two LCE4 caps per post into the LVL beam, strap from each beam to the wall post
    for (x, y) in S.EP_POSTS:
        zb_ = S.Z_PPIER
        box("Hardware/Post bases and caps", "CBSQ66-SDS2 column base cast into the pier (end-zone wind uplift, east corner posts)", "Simpson CBSQ66-SDS2", "steel",
            x - 2.9, y - 2.9, zb_, x + 2.9, y + 2.9, zb_ + 1.0)
        yy = y + (2.75 if y < D / 2 else -2.75)                         # the girder end butts the post: two A35s tie it on
        for sgn in (-1, 1):
            box("Hardware/Framing angles", "A35 framing angle (porch girder end to post)", "Simpson A35", "steel", x + sgn * 1.5 - 0.06, yy - 1.5 if y > D / 2 else yy,
                zb_ + 2.0, x + sgn * 1.5 + 0.06, yy + 1.5 if y < D / 2 else yy, zb_ + 5.0)
        for sgn in (-1, 1):
            box("Hardware/Post bases and caps", "LCE4 post cap (post to LVL beam)", "Simpson LCE4", "steel", x - 2.9, y + sgn * 2.75, S.LVL_BOT - 5.0, x + 2.9, y + sgn * 2.87, S.LVL_BOT + 3.0)
        yo = (-0.06, 0.0) if y < D / 2 else (D, D + 0.06)
        box("Hardware/Straps", "LSTA36 strap (porch beam to the wall's top plates, outside face under the sheathing)", "Simpson LSTA36", "steel",
            L - 24.0, yo[0], S.PLATE - 2.9, L + 12.0, yo[1], S.PLATE - 1.6)
    # the east wall's top plates to the porch beam ends at the two east corners (the plates can't lap there): a 1212L flat L strap on top,
    # clear of the truss at x 672; and a CMSTC16 strap down each house corner, corner studs over the rim to the girder
    for yc in (0.0, D):
        # a flat 12 x 12 L strap on top, set before the trusses: one leg along the east wall's upper top plate, the other across the
        # beam end, its filler and the corner post plies (clear of the truss heel at x 671.25)
        ya_, yb_ = (5.5, 16.5) if yc == 0 else (D - 16.5, D - 5.5)
        box("Hardware/Straps", "1212L flat L strap (east wall top plate to the porch beam end)", "Simpson 1212L", "steel", L - 4.75, ya_, S.PLATE, L - 3.5, yb_, S.PLATE + 0.06)
        yy_ = (0.75, 5.5) if yc == 0 else (D - 5.5, D - 0.75)
        box("Hardware/Straps", "1212L flat L strap (east wall top plate to the porch beam end)", "Simpson 1212L", "steel", L - 4.75, yy_[0], S.PLATE + 0.06, L - 1.0, yy_[1], S.PLATE + 0.07)
    for yc in (0.0, D):
        # the porch beam's end lifts off its 3-ply corner post in wind: a CMST12 coil strap on the outside face (the only open one: the
        # east wall's framing is against the other), 30 in. long, every hole on the 11-7/8 in. LVL face and as many into the post
        ys_ = (-0.12, -0.06) if yc == 0 else (D + 0.06, D + 0.12)
        box("Hardware/Straps", "CMST12 coil strap (porch beam end down onto its corner post, uplift), over the LSTA36", "Simpson CMST12", "steel",
            L - 3.75, ys_[0], S.LVL_TOP - 30.0, L - 0.75, ys_[1], S.LVL_TOP - 0.25)
    for (xc, yc) in ((0.0, 0.0), (L, 0.0), (0.0, D), (L, D)):
        # on the long wall's face (south / north), 3/4 in. in from the corner: corner studs, over the rim, onto the sill
        xs_ = (xc + 0.75, xc + 3.75) if xc == 0 else (xc - 3.75, xc - 0.75)
        ys_ = (yc - 0.06, yc) if yc == 0 else (yc, yc + 0.06)
        box("Hardware/Straps", "CMSTC16 corner strap (corner studs over the rim to the sill, wind uplift)", "Simpson CMSTC16", "steel",
            xs_[0], ys_[0], S.BLK_TOP + 0.25, xs_[1], ys_[1], FF + 40.0)
    # joists butted over G2 / G3 (where two can't lap side by side): an LSTA18 strap across the joint on a free face
    js = S.floor_joists()
    for (xa, xb, yg) in S.butted_joists():
        west_free = not any(abs(j[1] - xa) < 0.01 and j[2] < yg < j[3] + 0.01 for j in js)
        xs_ = (xa - 0.06, xa) if west_free else (xb, xb + 0.06)
        box("Hardware/Straps", "LSTA18 strap (joists butted over a girder)", "Simpson LSTA18", "steel",
            xs_[0], yg - 9.0, S.FF - S.SUB - 4.6, xs_[1], yg + 9.0, S.FF - S.SUB - 3.35)
    # front porch: rafter hangers on the ledger, ties at the beam, post bases and caps, ledger screws
    for m in [m for m in M if m["name"] == "Rafter" and m["group"].startswith("Porches/Front")]:
        xa = m["a0"]
        box("Hardware/Hangers", "Sloped rafter hanger LSSRZ (porch rafter to ledger)", "Simpson LSSRZ", "steel", xa - 0.1, -2.0, S.FP_LEDGER_TOP - 6.0, xa + 1.6, -1.9375, S.FP_LEDGER_TOP - 0.5)
        yb_ = S.FP_POST_Y + 1.5
        box("Hardware/Hangers", "Sloped rafter hanger LSSRZ (porch rafter to the flush beam)", "Simpson LSSRZ", "steel", xa - 0.1, yb_, S.FP_BEAM_TOP - 6.0,
            xa + 1.6, yb_ + 0.06, S.FP_BEAM_TOP - 0.5)
    for (x, y) in S.FP_POSTS:
        zb_ = S.Z_PPIER
        box("Hardware/Post bases and caps", "ABU66Z post base on a 5/8 in. headed anchor bolt cast into the pier (wind uplift)", "Simpson ABU66Z", "steel",
            x - 2.9, y - 2.9, zb_, x + 2.9, y + 2.9, zb_ + 1.0)
        for side in (-1, 1):
            if (x + side * 2.75 > S.FRONT[0] + 1) and (x + side * 2.75 < S.FRONT[2] - 1):       # a girder end butts this face
                xx = x + side * 2.75
                box("Hardware/Framing angles", "A35 framing angle (porch girder end to post)", "Simpson A35", "steel", min(xx, xx + side * 1.5), y - 1.56,
                    zb_ + 2.0, max(xx, xx + side * 1.5), y - 1.5, zb_ + 5.0)
                box("Hardware/Framing angles", "A35 framing angle (porch girder end to post)", "Simpson A35", "steel", min(xx, xx + side * 1.5), y + 1.5,
                    zb_ + 2.0, max(xx, xx + side * 1.5), y + 1.56, zb_ + 5.0)
        for sgn in (-1, 1):                    # on the north and south faces: the beam (with its fillers) runs across them
            yf = y + sgn * 2.75
            box("Hardware/Post bases and caps", "LCE4 post cap (post to porch beam, on the face along the beam)", "Simpson LCE4", "steel",
                x - 2.0, min(yf, yf + sgn * 0.12), S.FP_BEAM_BOT - 5.0, x + 2.0, max(yf, yf + sgn * 0.12), S.FP_BEAM_BOT + 3.0)
    # ledger screws: two on every stud, king and cripple the ledger crosses (centreline, 3 in. apart), never in a bay
    zl0, zl1 = S.FP_LEDGER_TOP - 7.25, S.FP_LEDGER_TOP
    xs_ = sorted({round((m["min"][0] + m["max"][0]) / 2, 2) for m in M if m["group"] == "Walls/Exterior/South" and "min" in m
                  and m["name"] in ("Stud", "King", "Cripple", "Jack", "Corner", "Porch beam post (3-ply)")
                  and m["max"][0] - m["min"][0] < 1.6 and m["min"][2] < zl1 - 5.5 and m["max"][2] > zl1 - 1.5
                  and S.FRONT[0] - 3.0 + 0.7 <= (m["min"][0] + m["max"][0]) / 2 <= S.FRONT[2] + 3.0 - 0.7})
    for xs in xs_:
        for zz in (zl1 - 2.0, zl1 - 5.0):
            box("Hardware/Ledger screws", "5 in. LedgerLOK screw (porch ledger into a stud, king or cripple)", "FastenMaster LedgerLOK 5", "steel",
                xs - 0.2, -1.9375, zz - 0.2, xs + 0.2, 4.0, zz + 0.2)


def build():
    M.clear()
    foundation()
    floor()
    exterior_walls()
    interior_walls()
    wall_sheathing()
    roof_framing()
    gable_bracing()
    attic_stair()
    east_porch()
    porch_truss_bracing()
    attic_closure()
    front_porch()
    envelope()
    mep_parts()
    wood_stove()
    hardware()
    return M


def main(out):
    os.makedirs(out, exist_ok=True)
    build()
    with open(os.path.join(out, "model.json"), "w") as f:
        json.dump(M, f)
    rows = lumber_schedule()
    with open(os.path.join(out, "lumber_schedule.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Material", "Stock length / unit", "Qty (no waste added)"])
        w.writerows(rows)
    by_group = Counter(m["group"].split("/")[0] for m in M)
    with open(os.path.join(out, "model_summary.txt"), "w") as f:
        f.write(f"Option C board-by-board model: {len(M)} parts\n")
        for k, v in sorted(by_group.items()):
            f.write(f"  {k:12s} {v}\n")
    print(len(M), "parts", dict(by_group))
    for r in rows:
        print(r)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "3D-model")
