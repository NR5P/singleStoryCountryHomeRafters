"""Drain, vent and outside-pipe checks on the routed plumbing (mep.PIPES), inches:

  drains    every drain segment runs downhill in the direction it is drawn (fixture to sewer); horizontal runs at
            1/4 in. per ft or more under 3 in., 1/8 in. per ft or more at 3 in. and up (P3005.3); nothing steeper than
            45 degrees counts as horizontal
  vents     a vent runs horizontally only above the flood rims (6 in. over the highest, here FF + 42; P3104.5), and
            horizontal vents grade back toward the drain (1/8 in. per ft or more, so they drain)
  outside   past the house's skirt, drains, the sewer and water lines are buried (top 6 in. or more below grade), and the
            sewer falls 1/8 in. per ft or more to the tank (TCEQ 285.32)

    .venv/bin/python scripts/check_plumbing.py
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mep as E  # noqa: E402
import structure as S  # noqa: E402

SKIRT_OUT = 9.875            # outside face of the CMU skirt from the framing line


def horiz(p):
    return math.hypot(p["p1"][0] - p["p0"][0], p["p1"][1] - p["p0"][1])


def outside(x, y):
    return x < -SKIRT_OUT or x > S.L + SKIRT_OUT or y < -SKIRT_OUT or y > S.D + SKIRT_OUT


def check():
    E.build()
    probs = []
    for p in E.PIPES:
        h = horiz(p)
        dz = p["p1"][2] - p["p0"][2]
        size = float(eval(p["size"].split('"')[0].replace("-", "+"))) if p["size"][0].isdigit() else 0.0
        r = E.OD.get(p["size"], 1.0) / 2
        where = f"{p['desc']} ({tuple(round(v, 1) for v in p['p0'])} -> {tuple(round(v, 1) for v in p['p1'])})"
        if p["sys"] in ("DWV", "SEWER", "COND") and h > 2.0 and abs(dz) <= h:
            need = 0.125 if (size >= 3 or p["sys"] == "SEWER") else 0.25
            if p["sys"] == "COND":
                need = 0.125
            slope = -dz / h * 12.0
            if slope < need - 0.002:
                probs.append(f"{'runs uphill' if slope < 0 else f'too flat ({slope:.3f} in./ft, {need} min)'}: {where}")
        if p["sys"] == "VENT" and h > 2.0 and abs(dz) <= h:
            if min(p["p0"][2], p["p1"][2]) < E.FF + 42.0:
                probs.append(f"horizontal vent below the flood rims (P3104.5): {where}")
            if abs(dz) / h * 12.0 < 0.125 - 1e-6:
                probs.append(f"horizontal vent too flat to drain back ({abs(dz) / h * 12:.3f} in./ft): {where}")
        for q in (p["p0"], p["p1"]):
            if outside(q[0], q[1]) and p["sys"] in ("DWV", "SEWER", "COLD", "HOT") and q[2] + r > -6.0:
                probs.append(f"not buried outside the house (top at {q[2] + r:.1f} in., 6 in. below grade or more): {where}")
                break
    probs += check_sleeves()
    probs += check_roof()
    return probs


def check_sleeves():
    """every pipe, duct, conduit or cable that passes through the CMU stem wall below its sill does it through a sleeve laid in
    with the block (model.py's sleeves)"""
    import model as MD
    sleeves = [m for m in MD.build() if m["group"] == "Foundation/Stem wall" and m.get("kind") == "tube"]
    bk, top = S.BLK, S.BLK_TOP
    out = []
    for r in E.PIPES + E.DUCTS + [c for c in E.CABLES if c["ckt"] == 0]:
        a, b = r["p0"], r["p1"]
        n = max(2, int(math.dist(a, b) / 0.5))
        for k in range(n + 1):
            q = [a[i] + (b[i] - a[i]) * k / n for i in range(3)]
            inwall = q[2] < top and S.STEM_FTG_TOP - S.COURSE <= q[2] and (
                (0 <= q[1] <= bk and 0 <= q[0] <= S.L) or (S.D - bk <= q[1] <= S.D and 0 <= q[0] <= S.L) or
                (0 <= q[0] <= bk and 0 <= q[1] <= S.D) or (S.L - bk <= q[0] <= S.L and 0 <= q[1] <= S.D))
            if not inwall:
                continue
            ok = any(math.hypot(q[0] - m["p0"][0], q[2] - m["p0"][2]) < m["r"] + 0.05 and min(m["p0"][1], m["p1"][1]) - 0.6 <= q[1] <= max(m["p0"][1], m["p1"][1]) + 0.6
                     for m in sleeves if abs(m["p0"][0] - m["p1"][0]) < 0.01) or any(
                     math.hypot(q[1] - m["p0"][1], q[2] - m["p0"][2]) < m["r"] + 0.05 and min(m["p0"][0], m["p1"][0]) - 0.6 <= q[0] <= max(m["p0"][0], m["p1"][0]) + 0.6
                     for m in sleeves if abs(m["p0"][1] - m["p1"][1]) < 0.01)
            if not ok:
                out.append(f"no sleeve where {r['desc'][:60]} passes the stem wall at ({q[0]:.0f}, {q[1]:.0f}, {q[2]:.0f})")
                break
    return out


def check_roof():
    """nothing in the attic rises into the roof deck (except what is meant to go out through the roof: the vent stack, the
    fan and hood ducts to their roof caps). Between the trusses the limit is the underside of the sheathing; the trusses
    themselves are check_clashes' job"""
    out = []
    runs = [(r, (E.OD.get(r["size"], 1.0) / 2) if "size" in r else r["d"] / 2) for r in E.PIPES + E.DUCTS]
    runs += [(c, E.CABLE_R.get(c.get("wire"), 0.25)) for c in E.CABLES]
    for r, rad in runs:
        d_ = r.get("desc", "")
        if "through the roof" in d_ or "roof cap" in d_:
            continue
        a, b = r["p0"], r["p1"]
        n = max(2, int(math.dist(a, b) / 1.0))
        for k in range(n + 1):
            q = [a[i] + (b[i] - a[i]) * k / n for i in range(3)]
            if not (0.0 < q[0] < S.L and 0.0 < q[1] < S.D) or q[2] < S.PLATE:
                continue
            under = S.PLATE + S.HEEL + min(q[1], S.D - q[1]) * S.PITCH
            if q[2] + rad > under - 0.25:
                out.append(f"into the roof deck by {q[2] + rad - under:.1f} in.: {d_[:70]} at ({q[0]:.0f}, {q[1]:.0f}, {q[2]:.0f})")
                break
    return out


if __name__ == "__main__":
    pr = check()
    for s in pr:
        print("PROBLEM", s)
    print(len(pr), "problems")
