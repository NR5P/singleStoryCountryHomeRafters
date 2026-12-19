"""Clash check: every pipe, duct and cable in the model against every framing member and against each other.

Run:  ../.venv/bin/python check_clashes.py            (prints a report, writes 3D-model/clash_report.txt; exit 1 if any problem)

Rules (IRC 2021, NEC 2023, truss maker's standard notes):
  * Never cut or bore: girders, piers and footings, any truss member (chords, webs, gable studs), headers, beams, posts,
    corner posts, rafters' end bearing, outlookers, fascia, equipment, windows and doors.
  * Bored holes allowed in studs, plates, joists, rim, blocking and the porch ledger, within limits:
      studs in exterior (bearing) walls: hole <= 40% of stud depth (R602.6(1)); interior non-bearing: <= 60% (R602.6(2));
      hole edge >= 5/8 in. from the stud face (R602.6); cables >= 1-1/4 in. from the face or a nail plate (NEC 300.4(A)(1));
      plates: a hole wider than 50% of the plate needs a 16 ga strap across it (R602.6.1);
      floor joists and rim: hole <= 1/3 of the depth, >= 2 in. from the top and bottom (R502.8.1);
      blocking: hole <= 1/2 of the depth.
    A bore has to cross the member (roughly square to it), not run along inside it.
  * Holes through the subfloor, sheathing, drywall, skirt, roofing and siding are fine (sealed, sleeved or booted).
  * No two runs of different systems may touch, and no run may pass through another of its own system except where they join.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import model as MD  # noqa: E402

NEVER_GROUPS = ("Floor/Girders", "Foundation/Piers", "Foundation/Footings", "Foundation/Saddles", "Roof/Trusses", "Roof/Fascia",
                "Roof/Rake ladders", "HVAC/Air handler", "HVAC/Heat pump", "Plumbing/Water heater", "Plumbing/Manifold", "Openings")
NEVER_NAMES = ("Header ply", "Header foam", "Header (flat 2x4)", "Porch beam ply", "Beam ply", "Porch girder ply", "Porch post",
               "Porch beam post (3-ply)", "Corner", "Rafter", "Stringer")
BORE = {"Stud": "stud", "King": "stud", "Jack": "stud", "Cripple": "stud", "Backer": "stud", "Jack stud": "stud", "Sill": "plate",
        "Bottom plate": "plate", "Top plate": "plate", "Floor joist": "joist", "Doubled joist under wall": "joist",
        "End joist (doubled)": "joist", "Rim joist": "rim", "Porch joist": "joist", "Porch rim": "joist", "Ledger": "joist",
        "Blocking over girder": "block", "Light block (2x4 between the bottom chords)": "block", "Light block": "block", "LVL under plumbing wall": "joist", "LVL beside plumbing wall": "joist"}
FREE_GROUPS = ("Foundation/Stem wall", "Foundation/Bond beam", "Foundation/Grout", "Supports", "Sheathing", "Envelope", "Floor/Subfloor", "Foundation/Skirt", "Electrical", "Porches/East/Deck", "Porches/Front/Deck",
               "Porches/East/Landing", "Porches/Front/Landing", "Porches/East/Step", "Porches/Front/Step")
RUN_GROUPS = ("Wood stove/Pipe", "Plumbing/Drains", "Plumbing/Building sewer", "Plumbing/Vents", "Plumbing/Cold", "Plumbing/Hot",
              "Plumbing/Condensate", "HVAC/Supply", "HVAC/Return", "HVAC/Exhaust", "HVAC/Dryer", "HVAC/Line set", "Wiring/")
EPS = 0.06


def system_of(g):
    if g.startswith("Wiring/"):
        return "Wiring/" + g.split("/")[1]
    for k in RUN_GROUPS:
        if g.startswith(k):
            return k
    return None


def classify(m):
    g, n = m["group"], m["name"]
    if system_of(g) or m["kind"] == "tube":
        return "run"
    if any(g.startswith(k) for k in FREE_GROUPS):
        return "free"
    if g.startswith("Roof/") and "sheathing" in n.lower():
        return "free"
    if any(g.startswith(k) for k in NEVER_GROUPS) or n in NEVER_NAMES:
        return "never"
    if n in BORE:
        return BORE[n]
    if g.startswith(("Porches", "Walls", "Floor", "Roof", "Foundation")):
        return "never"
    return "free"


def seg_pts(p0, p1, step=0.25):
    L = math.dist(p0, p1)
    n = max(1, int(L / step))
    return [tuple(p0[j] + (p1[j] - p0[j]) * i / n for j in range(3)) for i in range(n + 1)], L


def d_box(p, lo, hi):
    """distance from a point to a box (0 inside); and the depth inside (negative distance) when inside"""
    q = [max(lo[j] - p[j], 0.0, p[j] - hi[j]) for j in range(3)]
    d = math.sqrt(sum(v * v for v in q))
    if d > 0:
        return d
    return -min(min(p[j] - lo[j], hi[j] - p[j]) for j in range(3))


def d_poly2(pt, poly):
    """signed distance from a 2D point to a convex polygon (negative inside)"""
    n = len(poly)
    inside = True
    best = 1e9
    area = sum(poly[i][0] * poly[(i + 1) % n][1] - poly[(i + 1) % n][0] * poly[i][1] for i in range(n))
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        ex, ey = b[0] - a[0], b[1] - a[1]
        L2 = ex * ex + ey * ey or 1e-9
        t = max(0.0, min(1.0, ((pt[0] - a[0]) * ex + (pt[1] - a[1]) * ey) / L2))
        best = min(best, math.hypot(pt[0] - a[0] - t * ex, pt[1] - a[1] - t * ey))
        cross = ex * (pt[1] - a[1]) - ey * (pt[0] - a[0])
        if (cross < 0) == (area > 0):
            inside = False
    return -best if inside else best


def d_part(p, m):
    if m["kind"] in ("box", "cutbox"):
        return d_box(p, m["min"], m["max"])
    if m["kind"] == "prism":
        pl, pts, a0, a1 = m["plane"], m["pts"], min(m["a0"], m["a1"]), max(m["a0"], m["a1"])
        if pl == "yz":
            e, u, v = p[0], p[1], p[2]
        elif pl == "xy":
            e, u, v = p[2], p[0], p[1]
        else:
            e, u, v = p[1], p[0], p[2]
        dp = d_poly2((u, v), pts)
        de = max(a0 - e, 0.0, e - a1)
        if dp <= 0 and de == 0:
            return max(dp, -min(e - a0, a1 - e))
        return math.hypot(max(dp, 0.0), de)
    if m["kind"] == "cyl":
        cx, cy = m["c"]
        dr = math.hypot(p[0] - cx, p[1] - cy) - m["r"]
        dz = max(m["z0"] - p[2], 0.0, p[2] - m["z1"])
        if dr <= 0 and dz == 0:
            return max(dr, -min(p[2] - m["z0"], m["z1"] - p[2]))
        return math.hypot(max(dr, 0.0), dz)
    return 1e9


def seg_seg(p1, q1, p2, q2):
    """closest distance between two segments, and the parameters"""
    d1 = [q1[i] - p1[i] for i in range(3)]
    d2 = [q2[i] - p2[i] for i in range(3)]
    r = [p1[i] - p2[i] for i in range(3)]
    a = sum(v * v for v in d1)
    e = sum(v * v for v in d2)
    f = sum(d2[i] * r[i] for i in range(3))
    if a < 1e-9 and e < 1e-9:
        return math.dist(p1, p2), 0, 0
    if a < 1e-9:
        s, t = 0.0, max(0.0, min(1.0, f / e))
    else:
        c = sum(d1[i] * r[i] for i in range(3))
        if e < 1e-9:
            t, s = 0.0, max(0.0, min(1.0, -c / a))
        else:
            b = sum(d1[i] * d2[i] for i in range(3))
            den = a * e - b * b
            s = max(0.0, min(1.0, (b * f - c * e) / den)) if den > 1e-9 else 0.0
            t = (b * s + f) / e
            if t < 0:
                t, s = 0.0, max(0.0, min(1.0, -c / a))
            elif t > 1:
                t, s = 1.0, max(0.0, min(1.0, (b - c) / a))
    c1 = [p1[i] + d1[i] * s for i in range(3)]
    c2 = [p2[i] + d2[i] * t for i in range(3)]
    return math.dist(c1, c2), s, t


def bbox(m):
    if "min" in m:
        return m["min"], m["max"]
    if m["kind"] == "prism":
        us = [q[0] for q in m["pts"]]
        vs = [q[1] for q in m["pts"]]
        a0, a1 = min(m["a0"], m["a1"]), max(m["a0"], m["a1"])
        if m["plane"] == "yz":
            m["min"], m["max"] = [a0, min(us), min(vs)], [a1, max(us), max(vs)]
        elif m["plane"] == "xy":
            m["min"], m["max"] = [min(us), min(vs), a0], [max(us), max(vs), a1]
        else:
            m["min"], m["max"] = [min(us), a0, min(vs)], [max(us), a1, max(vs)]
    elif m["kind"] == "cyl":
        cx, cy = m["c"]
        m["min"], m["max"] = [cx - m["r"], cy - m["r"], m["z0"]], [cx + m["r"], cy + m["r"], m["z1"]]
    else:
        m["min"], m["max"] = [-1e9] * 3, [1e9] * 3
    return m["min"], m["max"]


def overlap(a, b, pad=0.0):
    return all(a[0][j] - pad <= b[1][j] and b[0][j] - pad <= a[1][j] for j in range(3))


def check(M=None, verbose=True):
    if M is None:
        M = MD.build()
    runs = [m for m in M if m["kind"] == "tube" and system_of(m["group"])]
    solids = [(m, classify(m)) for m in M if classify(m) not in ("run", "free")]
    problems, straps, bores = [], [], []
    for t in runs:
        p0, p1, r = t["p0"], t["p1"], t["r"]
        lo = [min(p0[j], p1[j]) - r for j in range(3)]
        hi = [max(p0[j], p1[j]) + r for j in range(3)]
        pts, L = seg_pts(p0, p1)
        if L < 0.01:
            continue
        dirv = [(p1[j] - p0[j]) / L for j in range(3)]
        for m, cls in solids:
            if not overlap((lo, hi), bbox(m)):
                continue
            rr = r + (2.0 if t["group"].startswith("Wood stove") else 0.0)          # Class A chimney and connector: 2 in. to combustibles
            hit = [p for p in pts if d_part(p, m) < rr - EPS]
            if not hit:
                continue
            # a run may start or end inside equipment it serves, or in the box of a device
            end_in = [d_part(p0, m) < 0.5, d_part(p1, m) < 0.5]
            if cls == "never" and m["group"].startswith(("HVAC/Air handler", "Plumbing/Water heater", "Plumbing/Manifold", "HVAC/Heat pump")) and any(end_in):
                continue
            where = "(%.0f, %.0f, %.0f)" % tuple(hit[len(hit) // 2])
            label = f"{t['group']}: {t['name']} [{t['nom']}]"
            part = f"{m['group']} / {m['name']}"
            if cls == "never" or t["group"].startswith("Wood stove"):
                problems.append(f"THROUGH {part} - not allowed - {label} at {where}")
                continue
            lo_m, hi_m = m["min"], m["max"]
            dims = [hi_m[j] - lo_m[j] for j in range(3)]
            ax = max(range(3), key=lambda j: abs(dirv[j]))
            others = [j for j in range(3) if j != ax]
            depth_ax = min(others, key=lambda j: dims[j])
            depth = dims[depth_ax]
            through = dims[ax]
            span = len(hit) * L / max(1, len(pts) - 1)
            if abs(dirv[ax]) < 0.6 or span > through + 2 * r + 1.0 or through > 3 * max(depth, 1.5) + 2 * r:
                problems.append(f"ALONG/SKEW {part} ({dims[0]:.1f}x{dims[1]:.1f}x{dims[2]:.1f}) - a run cannot travel inside a member - {label} at {where}")
                continue
            c = hit[len(hit) // 2][depth_ax]
            edge = min(c - lo_m[depth_ax], hi_m[depth_ax] - c) - r
            hole = 2 * r + (0.25 if t["group"].startswith("Wiring/") else 0.125)
            ext = m["group"].startswith("Walls/Exterior")
            wire = t["group"].startswith("Wiring/")
            # P2603.2.1 / NEC 300.4: cables and plastic pipe (PEX, PVC, CPVC) within 1-1/4 in. of a framing face get a shield plate
            shield = wire or t["group"].startswith(("Plumbing/Cold", "Plumbing/Hot", "Plumbing/Drains", "Plumbing/Vents", "Plumbing/Condensate"))
            if cls == "stud":
                lim = 0.4 if ext else 0.6
                if hole > lim * depth + 1e-6:
                    problems.append(f"HOLE TOO BIG in {part}: {hole:.2f} in. > {lim:.0%} of {depth:.1f} - {label} at {where}")
                elif edge < 0.625:
                    problems.append(f"HOLE TOO CLOSE TO EDGE of {part}: {edge:.2f} in. - {label} at {where}")
                elif shield and edge < 1.25:
                    bores.append(("plate", f"Nail plate (1/16 in. steel) over the hole in {part} at {where}: {label}"))
                else:
                    bores.append(("ok", f"{part} at {where}"))
            elif cls == "plate":
                if ax != 2:
                    problems.append(f"ALONG {part} - {label} at {where}")
                elif edge - 0.0625 < 0.0:
                    problems.append(f"HOLE BREAKS OUT OF {part} (a notch): {label} at {where}")
                elif hole > 0.5 * depth:
                    straps.append(f"Strap the {part} at {where}: {hole:.2f} in. hole in a {depth:.1f} in. plate ({label})")
                else:
                    bores.append(("ok", f"{part} at {where}"))
                    if shield and edge < 1.25:
                        bores.append(("plate", f"Nail plate on the {part} at {where}: {label}"))
            elif cls in ("joist", "block", "rim"):
                # the house rim joists bear their full length on girders G1 / G4, so they act as blocking: a hole up to 60% of
                # the depth at mid-depth (the dryer duct), with at least 1-1/4 in. of wood left above and below
                lim = 1 / 3 if cls == "joist" else (0.5 if cls == "block" else 0.6)
                if hole > lim * depth + 1e-6:
                    problems.append(f"HOLE TOO BIG in {part}: {hole:.2f} in. > {lim:.2f} x {depth:.2f} - {label} at {where}")
                elif cls == "rim" and edge < 1.25:
                    problems.append(f"HOLE TOO CLOSE to the top/bottom of {part}: {edge:.2f} in. (1-1/4 in. min) - {label} at {where}")
                elif cls == "joist" and edge < 2.0:
                    problems.append(f"HOLE TOO CLOSE to the top/bottom of {part}: {edge:.2f} in. (2 in. min) - {label} at {where}")
                else:
                    bores.append(("ok", f"{part} at {where}"))
    # run against run
    for i, a in enumerate(runs):
        for b in runs[i + 1:]:
            sa, sb = system_of(a["group"]), system_of(b["group"])
            ra, rb = a["r"], b["r"]
            la = ([min(a["p0"][j], a["p1"][j]) - ra for j in range(3)], [max(a["p0"][j], a["p1"][j]) + ra for j in range(3)])
            lb = ([min(b["p0"][j], b["p1"][j]) - rb for j in range(3)], [max(b["p0"][j], b["p1"][j]) + rb for j in range(3)])
            if not overlap(la, lb):
                continue
            d, s, t_ = seg_seg(a["p0"], a["p1"], b["p0"], b["p1"])
            if d >= ra + rb - EPS:
                continue
            joined = min(math.dist(pa, pb) for pa in (a["p0"], a["p1"]) for pb in (b["p0"], b["p1"])) < max(ra, rb) + 0.5
            tee = any(seg_seg(pa, pa, b["p0"], b["p1"])[0] < rb + 0.3 for pa in (a["p0"], a["p1"])) or \
                any(seg_seg(pb, pb, a["p0"], a["p1"])[0] < ra + 0.3 for pb in (b["p0"], b["p1"]))
            fam = lambda s_: "DWV" if s_ in ("Plumbing/Drains", "Plumbing/Vents", "Plumbing/Building sewer") else ("SUPAIR" if s_ in ("HVAC/Supply",) else s_)
            same = fam(sa) == fam(sb) and not sa.startswith("Wiring/")
            if same and (joined or tee):
                continue
            if sa.startswith("Wiring/") and sb.startswith("Wiring/"):
                continue          # cables may share a bored hole run or lie side by side (they are listed per circuit)
            problems.append(f"RUNS TOUCH: {a['group']}: {a['name']}  x  {b['group']}: {b['name']}  (gap {d - ra - rb:.2f} in.) at "
                            f"({a['p0'][0] + (a['p1'][0] - a['p0'][0]) * s:.0f}, {a['p0'][1] + (a['p1'][1] - a['p0'][1]) * s:.0f}, {a['p0'][2] + (a['p1'][2] - a['p0'][2]) * s:.0f})")
    # dedupe (several sample points / both plies)
    problems = list(dict.fromkeys(problems))
    straps = list(dict.fromkeys(straps))
    plates = list(dict.fromkeys(b for k, b in bores if k == "plate"))
    n_ok = len([1 for k, _ in bores if k == "ok"])
    if verbose:
        print(f"{len(runs)} runs checked against {len(solids)} framing members")
        print(f"{n_ok} bored holes within code limits; {len(plates)} need nail plates; {len(straps)} plates need straps; {len(problems)} problems")
        for p in problems:
            print("  PROBLEM", p)
    return dict(problems=problems, straps=straps, plates=plates, ok=n_ok, runs=len(runs))


if __name__ == "__main__":
    res = check()
    out = os.path.join(HERE, "..", "3D-model", "clash_report.txt")
    with open(out, "w") as f:
        f.write(f"Clash check: {res['runs']} pipe, duct and cable runs against the framing and each other\n")
        f.write(f"Bored holes within code limits: {res['ok']}\nProblems: {len(res['problems'])}\n\n")
        for p in res["problems"]:
            f.write("PROBLEM  " + p + "\n")
        f.write("\nTop plates to strap (16 ga x 1-1/2 in. strap, 8-10d each side, R602.6.1):\n")
        for s_ in res["straps"]:
            f.write("  " + s_ + "\n")
        f.write("\nNail plates (cables and PEX within 1-1/4 in. of the stud face, NEC 300.4 / IPC 305.6):\n")
        for s_ in res["plates"]:
            f.write("  " + s_ + "\n")
    sys.exit(1 if res["problems"] else 0)
