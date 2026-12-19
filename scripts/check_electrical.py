"""Electrical layout checks against the NEC, measured on the plan (inches):

  210.52(A)  no point along a wall line of a habitable room more than 6 ft from a receptacle; wall spaces under 2 ft and door
             openings break the line; counter frontage is left to 210.52(C)
  210.52(C)  no point along the counter wall line more than 24 in. from a counter receptacle; each counter space 12 in. or wider
             gets one (the sink and range break the line)
  door openings: no wall device (receptacle, switch, thermostat, junction box) inside a door's rough opening or a pocket
  R314.3     smoke alarms at least 3 ft from a bathroom door and from a supply register or the return grille

    .venv/bin/python scripts/check_electrical.py        prints the problems (none when the layout passes)
"""
import math
import os
import sys
from collections import deque

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mep as E  # noqa: E402
import options  # noqa: E402

FT = 12.0
# rooms checked for 210.52(A): seed point inside each (the kitchen/dining/living is one open room)
ROOMS_A = {"Master bedroom": (90, 120), "Bedroom 2": (310, 90), "Bedroom 3": (310, 290), "Great room": (540, 150)}
WALL_DEV = ("R", "RG", "RC", "RW", "R240", "S", "S3", "J", "TS")


def grid(p):
    """1 in. grid of the floor: 0 open, 1 wall, 2 door (a break), 3 counter / fixed appliance (a break)"""
    G = np.zeros((p.D + 1, p.L + 1), dtype=np.int8) if isinstance(p.D, int) else np.zeros((int(p.D) + 1, int(p.L) + 1), dtype=np.int8)
    H, W = G.shape
    G[:6, :] = 1; G[-6:, :] = 1; G[:, :6] = 1; G[:, -6:] = 1          # exterior walls (5-1/2 in. + drywall)
    for (x0, y0, x1, y1) in p.walls:
        G[max(int(math.floor(y0)), 0):int(math.ceil(y1)) + 1, max(int(math.floor(x0)), 0):int(math.ceil(x1)) + 1] = 1
    for d in p.doors:
        if d["kind"] == "slider":
            continue
        a, b = d["a"], d["b"]
        if d["kind"] == "pocket":
            w = b - a
            a, b = (a - w, b) if d["hinge"] == "a" else (a, b + w)
        c = d["c"]
        if d["orient"] == "h":
            G[max(int(c - 7), 0):int(c + 7) + 1, int(a):int(math.ceil(b)) + 1] = 2
        else:
            G[int(a):int(math.ceil(b)) + 1, max(int(c - 7), 0):int(c + 7) + 1] = 2
    for (kind, x, y, facing, kw) in p.items:
        if kind not in ("counter", "fridge", "tallcab", "range", "dw", "sink2"):
            continue
        w = kw.get("w", {"fridge": 36, "tallcab": 24, "range": 30, "dw": 24, "sink2": 33}.get(kind, 24))
        d_ = 25.5
        if facing in ("S", "N"):
            ya, yb = (y - d_, y + 2) if facing == "S" else (y - 2, y + d_)
            G[int(ya):int(yb) + 1, int(x - w / 2):int(x + w / 2) + 1] = 3
        else:
            xa, xb = (x - d_, x + 2) if facing == "W" else (x - 2, x + d_)
            G[int(y - w / 2):int(y + w / 2) + 1, int(xa):int(xb) + 1] = 3
    return G


def flood(G, seed):
    H, W = G.shape
    seen = np.zeros_like(G, dtype=bool)
    q = deque([(int(seed[1]), int(seed[0]))])
    seen[q[0]] = True
    while q:
        r, c = q.popleft()
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            rr, cc = r + dr, c + dc
            if 0 <= rr < H and 0 <= cc < W and not seen[rr, cc] and G[rr, cc] == 0:
                seen[rr, cc] = True
                q.append((rr, cc))
    return seen


def check_A(p, G, devs):
    probs = []
    H, W = G.shape
    for room, seed in ROOMS_A.items():
        inside = flood(G, seed)
        # wall-face cells: inside cells with a wall cell beside them (not a door or counter)
        face = np.zeros_like(inside)
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            sh = np.zeros_like(G)
            sh[max(dr, 0):H + min(dr, 0), max(dc, 0):W + min(dc, 0)] = G[max(-dr, 0):H + min(-dr, 0), max(-dc, 0):W + min(-dc, 0)]
            face |= inside & (sh == 1)
        cells = set(zip(*np.nonzero(face)))
        # chains of face cells (8-connected): each is a wall space; under 24 in. long is not a wall space
        adj = lambda rc: [(rc[0] + a, rc[1] + b) for a in (-1, 0, 1) for b in (-1, 0, 1) if (a or b) and (rc[0] + a, rc[1] + b) in cells]
        rec = [d for d in devs if d["t"] in ("R", "RG", "RW") and d["z"] - E.FF < 66]
        left = set(cells)
        while left:
            start = left.pop()
            comp = {start}
            q = deque([start])
            while q:
                for n in adj(q.popleft()):
                    if n in left:
                        left.discard(n)
                        comp.add(n)
                        q.append(n)
            if len(comp) < 24:
                continue
            # distance along the wall face from each receptacle (snapped to its nearest face cell within 8 in.)
            dist = {}
            q = deque()
            for d in rec:
                best = min(comp, key=lambda rc: (rc[1] - d["x"]) ** 2 + (rc[0] - d["y"]) ** 2)
                if math.hypot(best[1] - d["x"], best[0] - d["y"]) < 8:
                    dist[best] = 0.0
                    q.append(best)
            while q:
                rc = q.popleft()
                for n in adj(rc):
                    if n in comp:
                        nd = dist[rc] + math.hypot(n[0] - rc[0], n[1] - rc[1])
                        if nd < dist.get(n, 1e9) - 1e-6:
                            dist[n] = nd
                            q.append(n)
            worst = max(comp, key=lambda rc: dist.get(rc, 1e9))
            dw = dist.get(worst, 1e9)
            if dw > 72.5:
                ys, xs = zip(*comp)
                probs.append(f"210.52(A) {room}: wall at ({worst[1]}, {worst[0]}) is {'not reached' if dw > 1e8 else f'{dw:.0f} in.'} from a receptacle "
                             f"(wall space x {min(xs)}-{max(xs)}, y {min(ys)}-{max(ys)}, {len(comp)} in. long)")
    return probs


def check_C(p, devs):
    """counter wall line: north run along y = 377.5 from the tall cabinet to the corner, east run along x = 665.5"""
    probs = []
    rc = [d for d in devs if d["t"] == "RC"]
    items = {k: (x, y, f, kw) for (k, x, y, f, kw) in p.items if k in ("range", "tallcab", "sink2", "fridge")}
    xr = items["range"][0]
    xt = items["tallcab"][0] + 12 if "tallcab" in items else items["fridge"][0] + 18     # the counter starts beside the tall cabinet or the fridge
    ys = items["sink2"][1]
    # points along the wall line, as (s, x, y): north run west to east, then around the corner and south along the east run
    north = [(x, 377.5) for x in np.arange(xt, 665.5 + 0.1, 1.0)]
    east = [(665.5, y) for y in np.arange(377.5, 236.0 - 0.1, -1.0)]
    line = north + east[1:]
    s = np.concatenate([[0.0], np.cumsum([math.dist(line[i], line[i + 1]) for i in range(len(line) - 1)])])
    breaks = [(xr - 15, xr + 15, "n"), (ys - 16.5, ys + 16.5, "e")]

    def broken(pt):
        for (a, b, side) in breaks:
            if side == "n" and pt[1] == 377.5 and a <= pt[0] <= b:
                return True
            if side == "e" and pt[0] == 665.5 and a <= pt[1] <= b:
                return True
        return False
    srec = []
    for d in rc:
        k = min(range(len(line)), key=lambda i: math.dist(line[i], (d["x"], d["y"])))
        srec.append(s[k])
    # spaces between breaks
    spaces, cur = [], []
    for i, pt in enumerate(line):
        if broken(pt):
            if cur:
                spaces.append(cur)
            cur = []
        else:
            cur.append(i)
    if cur:
        spaces.append(cur)
    for sp in spaces:
        a, b = s[sp[0]], s[sp[-1]]
        if b - a < 12:
            continue
        inside = [v for v in srec if a - 0.5 <= v <= b + 0.5]
        if not inside:
            probs.append(f"210.52(C) counter space {line[sp[0]]}-{line[sp[-1]]} ({b - a:.0f} in.) has no receptacle")
            continue
        worst = max(sp, key=lambda i: min(abs(s[i] - v) for v in inside))
        dw = min(abs(s[worst] - v) for v in inside)
        if dw > 24.5:
            probs.append(f"210.52(C) counter point {tuple(round(v, 1) for v in line[worst])} is {dw:.0f} in. from a counter receptacle")
    return probs


def door_spans(p):
    out = []
    for d in p.doors:
        a, b = d["a"] - 1.0, d["b"] + 1.0
        if d["kind"] == "pocket":
            w = d["b"] - d["a"]
            a, b = (d["a"] - w - 1, d["b"] + 1) if d["hinge"] == "a" else (d["a"] - 1, d["b"] + w + 1)
        out.append((d["orient"], d["c"], a - 1.5, b + 1.5))      # out to the jack studs' far faces
    return out


def check_doors(p, devs):
    probs = []
    for d in devs:
        if d["t"] not in WALL_DEV:
            continue
        for (o, c, a, b) in door_spans(p):
            if o == "h" and abs(d["y"] - c) < 4 and a < d["x"] < b:
                probs.append(f"{d['t']} at ({d['x']}, {d['y']}) ({d['room']}) is inside the door opening x {a + 1.5:.1f}-{b - 1.5:.1f} on wall y {c}")
            if o == "v" and abs(d["x"] - c) < 4 and a < d["y"] < b:
                probs.append(f"{d['t']} at ({d['x']}, {d['y']}) ({d['room']}) is inside the door opening y {a + 1.5:.1f}-{b - 1.5:.1f} on wall x {c}")
    return probs


def check_alarms(p, devs):
    probs = []
    baths = [d for d in p.doors if d["kind"] == "swing"]
    bath_doors = [(204, 234, 168, "h"), (88, 118, 240, "h")]        # bath 2, master bath
    for d in [d for d in devs if d["t"] == "SD"]:
        for (a, b, c, o) in bath_doors:
            px, py = (min(max(d["x"], a), b), c) if o == "h" else (c, min(max(d["y"], a), b))
            if math.hypot(d["x"] - px, d["y"] - py) < 36:
                probs.append(f"R314.3 smoke alarm at ({d['x']}, {d['y']}) is {math.hypot(d['x'] - px, d['y'] - py):.0f} in. from a bathroom door")
        for r in E.REGISTERS:
            rx, ry = r[1], r[2]
            if math.hypot(d["x"] - rx, d["y"] - ry) < 36:
                probs.append(f"smoke alarm at ({d['x']}, {d['y']}) is {math.hypot(d['x'] - rx, d['y'] - ry):.0f} in. from the {r[0]} register")
        for f in [d_ for d_ in devs if d_["t"] == "FAN"]:
            if math.hypot(d["x"] - f["x"], d["y"] - f["y"]) < 36 + 26:
                probs.append(f"smoke alarm at ({d['x']}, {d['y']}) is within 3 ft of the {f['room']} ceiling fan's blades")
    return probs


def _seg_dist(p, a, b):
    ab = [b[i] - a[i] for i in range(3)]
    L2 = sum(v * v for v in ab)
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, sum((p[i] - a[i]) * ab[i] for i in range(3)) / L2))
    q = [a[i] + ab[i] * t for i in range(3)]
    return math.dist(p, q), q


def check_bundles():
    """NEC 334.80 / 310.15(C)(1): more than three current-carrying cables in contact (clear gap under 3/8 in.) for more than
    24 in. would have to be derated. Walks every NM / UF cable in 2 in. steps and counts the cables touching it, and the cables
    touching those."""
    segs = [c for c in E.CABLES if "/" in c["wire"] and not c["wire"].startswith("18/")]
    cell = 6.0
    H = {}
    for i, c in enumerate(segs):
        a, b = c["p0"], c["p1"]
        lo = [min(a[j], b[j]) - 1.5 for j in range(3)]
        hi = [max(a[j], b[j]) + 1.5 for j in range(3)]
        for gx in range(int(lo[0] // cell), int(hi[0] // cell) + 1):
            for gy in range(int(lo[1] // cell), int(hi[1] // cell) + 1):
                for gz in range(int(lo[2] // cell), int(hi[2] // cell) + 1):
                    H.setdefault((gx, gy, gz), []).append(i)
    R = lambda c: E.CABLE_R[c["wire"]]
    probs, seen = [], set()
    for i, c in enumerate(segs):
        a, b = c["p0"], c["p1"]
        Ln = math.dist(a, b)
        n = max(1, int(Ln / 2.0))
        streak = 0.0
        for k in range(n + 1):
            p = [a[j] + (b[j] - a[j]) * k / n for j in range(3)]
            near = {}
            for j in H.get(tuple(int(v // cell) for v in p), []):
                d, q = _seg_dist(p, segs[j]["p0"], segs[j]["p1"])
                if d < R(c) + R(segs[j]) + 0.375 + 1.5:
                    near.setdefault(segs[j]["run"], (q, R(segs[j])))
            comp, frontier = {c["run"]}, [c["run"]]
            pts = dict(near)
            pts[c["run"]] = (p, R(c))
            while frontier:
                u = frontier.pop()
                for v, (qv, rv) in pts.items():
                    if v not in comp and math.dist(pts[u][0], qv) < pts[u][1] + rv + 0.375:
                        comp.add(v)
                        frontier.append(v)
            streak = streak + Ln / n if len(comp) > 3 else 0.0
            if streak > 24.0:
                key = (round(p[0] / 24), round(p[1] / 24), round(p[2] / 12))
                if key not in seen:
                    seen.add(key)
                    probs.append(f"{len(comp)} cables bundled for more than 24 in. near ({p[0]:.0f}, {p[1]:.0f}, {p[2]:.0f}): "
                                 f"circuits {sorted({x['ckt'] for x in segs if x['run'] in comp})} (derate, or space them)")
                break
    return probs


def check_circuits():
    """every box is on a breaker and reached by a cable; every switch works a light on its own circuit; every light has a
    switch; heights by type"""
    probs = []
    slots = E.panel_slots()
    cn = {c["n"] for c in E.CIRCUITS}
    for c in E.CIRCUITS:
        if c["n"] not in slots:
            probs.append(f"circuit {c['n']} has no breaker space")
    reached = {l["b"] for n, ls in E.WIRING.items() for l in ls} | {l["a"] for n, ls in E.WIRING.items() for l in ls}
    byid = {d["id"]: d for d in E.DEV}
    for d in E.DEV:
        if d["t"] == "TS":
            continue
        if d["ckt"] not in cn:
            probs.append(f"{d['room']} {d['t']} ({d['id']}) is on circuit {d['ckt']}, which is not in the panel")
        if d["id"] not in reached and not (d["gang"] and byid[d["gang"]]["ckt"] == d["ckt"]):
            probs.append(f"{d['room']} {d['t']} ({d['id']}) has no cable")
        if d["t"] in E.HEIGHTS and abs(d["z"] - E.FF - E.HEIGHTS[d["t"]]) > 0.01 and not d.get("zset"):
            probs.append(f"{d['room']} {d['t']} ({d['id']}) at {d['z'] - E.FF:.0f} in., the standard for that box is {E.HEIGHTS[d['t']]} in.")
        if d["t"] in ("S", "S3") and not d["ctl"]:
            probs.append(f"switch {d['id']} in the {d['room']} controls nothing")
    s3 = [d for d in E.DEV if d["t"] == "S3"]
    for d in s3:
        if sum(1 for e in s3 if set(e["ctl"]) == set(d["ctl"])) != 2:
            probs.append(f"3-way {d['id']} has no partner")
    return probs


def check():
    p = options.plan_C()
    E.build()
    devs = E.DEV
    G = grid(p)
    return check_A(p, G, devs) + check_C(p, devs) + check_doors(p, devs) + check_alarms(p, devs) + check_circuits() + check_bundles()


if __name__ == "__main__":
    pr = check()
    for s in pr:
        print(s)
    print(len(pr), "problems")
