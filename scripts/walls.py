"""Exterior wall framing of Option C, stud by stud.

Each wall runs along its own coordinate u (inches) measured as seen from OUTSIDE, left to right:
    South: u = x            (looking north)       North: u = L - x   (looking south)
    East : u = y            (looking west)        West : u = D - y   (looking east)
z is measured up from the top of the subfloor.  The south and north walls run the full 56 ft; the east and west walls
fit between them (5-1/2 in. in from each end).  Studs are on a 24 in. layout taken from the south-west corner of the
house, so on the long walls every stud lands under a truss.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import options  # noqa: E402
import structure as S  # noqa: E402

T = 1.5                     # stud thickness
W = 5.5                     # 2x6 depth (wall thickness)
BP = 1.5                    # bottom plate
TP = 3.0                    # double top plate
STUD = S.STUD
TOP = BP + STUD             # underside of the top plates: 106-1/8
H = S.WALL_H                # 109-1/8
RO_HEAD = 82.5              # head of every rough opening above the subfloor
HDR_D = 9.25                # (2) 2x10 header

WIN_H = {"A": 60.0, "B": 60.0, "C": 42.0, "D": 36.0}


def _openings_C():
    p = options.plan_C()
    out = {"South": [], "North": [], "East": [], "West": []}
    for (side, c, w, mark) in p.windows:
        wall = {"F": "South", "B": "North", "R": "East", "L": "West"}[side]
        out[wall].append(dict(kind="window", mark=mark, c=c, ro_w=w + 0.5, ro_h=WIN_H[mark] + 0.5, unit_w=w, unit_h=WIN_H[mark]))
    # door rough openings come from structure.openings() (the S-5 schedule), so the frames and the schedule agree
    ro = {(o["wall"], round(o["where"], 2)): o["ro_w"] for o in S.openings() if not o["kind"].startswith("Window")}
    for d in p.doors:
        c = (d["a"] + d["b"]) / 2
        if d["orient"] == "h" and d["c"] == 0 and d["kind"] == "swing":
            out["South"].append(dict(kind="door", mark="front door", c=c, ro_w=ro[("South", round(c, 2))], ro_h=RO_HEAD,
                                     unit_w=d["b"] - d["a"], unit_h=80))
        if d["orient"] == "v" and d["c"] == p.L and d["kind"] == "french":
            out["East"].append(dict(kind="door", mark="French doors", c=c, ro_w=ro[("East", round(c, 2))], ro_h=RO_HEAD,
                                    unit_w=d["b"] - d["a"], unit_h=80))
    return out


def _to_u(wall, v):
    """plan coordinate along the wall (x for S/N, y for E/W) -> u seen from outside"""
    return {"South": v, "North": S.L - v, "East": v, "West": S.D - v}[wall]


def wall_extent(wall):
    """(u0, u1) of the wall framing"""
    if wall in ("South", "North"):
        return 0.0, S.L
    return W, S.D - W            # E and W walls fit between the long walls (same in u, since they are symmetric)


def partitions(wall):
    """u positions (centre) where interior walls meet this wall's inside face"""
    p = options.plan_C()
    out = []
    for (x0, y0, x1, y1) in p.walls:
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        hx, hy = (x1 - x0 - 1.0) / 2, (y1 - y0 - 1.0) / 2          # half the stud depth (wall less 1/2 in. drywall each side)
        if wall == "South" and y0 <= 6.6 and (x1 - x0) < 10:
            out.append((_to_u(wall, cx), hx))
        if wall == "North" and y1 >= S.D - 6.6 and (x1 - x0) < 10:
            out.append((_to_u(wall, cx), hx))
        if wall == "West" and x0 <= 6.6 and (y1 - y0) < 10:
            out.append((_to_u(wall, cy), hy))
        if wall == "East" and x1 >= S.L - 6.6 and (y1 - y0) < 10:
            out.append((_to_u(wall, cy), hy))
    return sorted(set((round(u, 2), round(h, 2)) for u, h in out))


def frame(wall):
    """members of one exterior wall: list of dict(kind, u0, u1, z0, z1)"""
    ops = _openings_C()[wall]
    u0w, u1w = wall_extent(wall)
    m = []
    # plates (bottom plate cut out at door openings)
    doors = [(_to_u(wall, o["c"]) - o["ro_w"] / 2, _to_u(wall, o["c"]) + o["ro_w"] / 2) for o in ops if o["kind"] == "door"]
    cuts = sorted(doors)
    a = u0w
    for (da, db) in cuts:
        m.append(dict(kind="bottom plate", u0=a, u1=da, z0=0, z1=BP))
        a = db
    m.append(dict(kind="bottom plate", u0=a, u1=u1w, z0=0, z1=BP))
    # double top plate, lapped at the corners (R602.3.2): the long walls' lower plate runs to the corners and their upper plate
    # stops at the end walls; the west wall's upper plate runs over the corners onto the long walls' lower plates. (At the two
    # east corners the porch beams take the corner, and a 1212L L strap ties the east wall's plates to them, hardware() in model.py.)
    m.append(dict(kind="top plate", u0=u0w, u1=u1w, z0=TOP, z1=TOP + 1.5))
    if wall in ("South", "North"):
        m.append(dict(kind="top plate", u0=W, u1=S.L - W, z0=TOP + 1.5, z1=H))
    elif wall == "West":
        m.append(dict(kind="top plate", u0=0.0, u1=S.D, z0=TOP + 1.5, z1=H))
    else:
        m.append(dict(kind="top plate", u0=u0w, u1=u1w, z0=TOP + 1.5, z1=H))

    # opening frames
    blocked = []
    for o in ops:
        c = _to_u(wall, o["c"])
        ra, rb = c - o["ro_w"] / 2, c + o["ro_w"] / 2
        kings = 2 if o["ro_w"] > 36.5 else 1
        # the (2) 2x10 header bears on 3 in. of jack each end (565 psi): 2 jacks on the bearing walls for anything over 30 in.
        jacks = 2 if (o["ro_w"] > 30.0 and wall in ("South", "North")) or o["ro_w"] > 36.5 else 1
        # jacks
        for j in range(jacks):
            m.append(dict(kind="jack", u0=ra - T * (j + 1), u1=ra - T * j, z0=BP, z1=RO_HEAD))
            m.append(dict(kind="jack", u0=rb + T * j, u1=rb + T * (j + 1), z0=BP, z1=RO_HEAD))
        ka, kb = ra - T * jacks, rb + T * jacks
        for k in range(kings):
            m.append(dict(kind="king", u0=ka - T * (k + 1), u1=ka - T * k, z0=BP, z1=TOP))
            m.append(dict(kind="king", u0=kb + T * k, u1=kb + T * (k + 1), z0=BP, z1=TOP))
        ha, hb = ka, kb
        m.append(dict(kind="header", u0=ha, u1=hb, z0=RO_HEAD, z1=RO_HEAD + HDR_D))
        if o["kind"] == "window":
            sill_top = RO_HEAD - o["ro_h"]
            m.append(dict(kind="sill", u0=ra, u1=rb, z0=sill_top - T, z1=sill_top))
            o["sill_z"] = sill_top
        o["u_ro"] = (ra, rb)
        blocked.append((ka - T * kings, kb + T * kings, o))

    # layout studs at 24 in. from the south-west corner of the house
    def plan_v(u):
        return {"South": u, "North": S.L - u, "East": u, "West": S.D - u}[wall]

    lay = []
    k = 0
    while 24 * k <= (S.L if wall in ("South", "North") else S.D):      # the end walls are only 32 ft long
        lay.append(24.0 * k)
        k += 1
    for v in lay:
        u = _to_u(wall, v)
        us = min(max(u - T / 2, u0w), u1w - T)
        hit = None
        for (ba, bb, o) in blocked:
            if us + T > ba and us < bb:
                hit = (ba, bb, o)
        if hit is None:
            m.append(dict(kind="stud", u0=us, u1=us + T, z0=BP, z1=TOP))
            continue
        ba, bb, o = hit
        ra, rb = o["u_ro"]
        if ra <= us and us + T <= rb:            # inside the opening: cripples above the header, below the sill
            m.append(dict(kind="cripple", u0=us, u1=us + T, z0=RO_HEAD + HDR_D, z1=TOP))
            if o["kind"] == "window":
                m.append(dict(kind="cripple", u0=us, u1=us + T, z0=BP, z1=o["sill_z"] - T))
    # end studs, corners
    have = lambda u: any(e["kind"] in ("stud", "king", "jack") and abs(e["u0"] - u) < 0.6 for e in m)
    if wall in ("South", "North"):
        for (ua, ub) in [(0.0, T), (S.L - T, S.L)]:
            if not have(ua):
                m.append(dict(kind="stud", u0=ua, u1=ub, z0=BP, z1=TOP))
        for (ua, ub) in [(W - T, W), (S.L - W, S.L - W + T)]:       # corner stud that receives the end wall
            m.append(dict(kind="corner", u0=ua, u1=ub, z0=BP, z1=TOP))
    else:
        for (ua, ub) in [(W, W + T), (S.D - W - T, S.D - W)]:
            if not have(ua):
                m.append(dict(kind="stud", u0=ua, u1=ub, z0=BP, z1=TOP))
    if wall in ("South", "North"):
        # the east porch beam runs in the plane of this wall and ends over its last 5-1/2 in. at the east corner: the corner
        # framing there is a 3-ply 2x6 post cut to the beam's underside, and the top plates stop at the beam's end
        ea, eb = (S.L - W, S.L) if wall == "South" else (0.0, W)
        m[:] = [e for e in m if not (e["kind"] in ("stud", "corner") and ea - 0.01 <= e["u0"] and e["u1"] <= eb + 0.01)]
        pa = eb - 3 * T if wall == "South" else ea
        m.append(dict(kind="post", u0=pa, u1=pa + 3 * T, z0=BP, z1=S.LVL_BOT - S.FF))
        for e in m:
            if e["kind"] == "top plate":
                if wall == "South":
                    e["u1"] = min(e["u1"], ea)
                else:
                    e["u0"] = max(e["u0"], eb)
    if wall == "East":
        # the great room beam's east end sits in a pocket in the wall's inner 3-1/2 in. on a 4-ply 2x6 post (rafter study)
        pa, pb = S.GR_POST_E["y0"], S.GR_POST_E["y1"]
        m[:] = [e for e in m if not (e["kind"] in ("stud", "backer") and e["u0"] < pb and e["u1"] > pa)]
        m.append(dict(kind="beam post", u0=pa, u1=pb, z0=BP, z1=S.GR_BEAM_BOT - S.FF))
    # partition backers: two studs flanking each interior wall that meets this wall
    for pu, hh in partitions(wall):
        for (ua, ub) in [(pu - hh - 0.5 - T, pu - hh - 0.5), (pu + hh + 0.5, pu + hh + 0.5 + T)]:
            clash = any(e["kind"] in ("stud", "king", "jack", "corner", "post") and e["u0"] < ub and e["u1"] > ua for e in m)
            in_op = any(o["u_ro"][0] - 3 < ua < o["u_ro"][1] + 3 for (_, _, o) in blocked)
            if not clash and not in_op:
                m.append(dict(kind="backer", u0=ua, u1=ub, z0=BP, z1=TOP))
    # mid-height fire/nail blocking is not required in a 9 ft wall (IRC R602.8 blocking is at ceiling and floor lines)
    return m, ops


def counts():
    from collections import Counter
    c = Counter()
    for w in ("South", "North", "East", "West"):
        m, _ = frame(w)
        for e in m:
            c[e["kind"]] += 1
    return c


if __name__ == "__main__":
    for w in ("South", "North", "East", "West"):
        m, ops = frame(w)
        from collections import Counter
        print(w, dict(Counter(e["kind"] for e in m)), "partitions at", partitions(w))
    print(counts())
