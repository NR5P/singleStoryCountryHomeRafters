"""Board-by-board model checks (3D-model/model.json):

  overlaps   no two solid framing parts (foundation, floor, walls, roof, porches, sheathing) occupy the same space by more than
             1/8 in. in all three directions; notched parts (cutbox holes) are allowed around what passes through the notch
  support    every joist, girder, post and wall member has something directly under it

    .venv/bin/python scripts/check_model.py [3D-model/model.json]
"""
import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = ("Foundation", "Floor", "Walls", "Roof", "Porches", "Sheathing")
T = 0.12


def inter(a, b):
    lo = [max(a["min"][i], b["min"][i]) for i in range(3)]
    hi = [min(a["max"][i], b["max"][i]) for i in range(3)]
    return lo, hi


def in_hole(m, lo, hi):
    for h in m.get("holes", []):
        if all(lo[i] >= h[i] - 0.01 and hi[i] <= h[i + 3] + 0.01 for i in range(3)):
            return True
    return False


def overlaps(M):
    S = [m for m in M if m["kind"] in ("box", "cutbox") and m["group"].split("/")[0] in TOP and m["group"] != "Foundation/Saddles"]
    grid = collections.defaultdict(list)
    for i, m in enumerate(S):
        for gx in range(int(m["min"][0] // 24), int(m["max"][0] // 24) + 1):
            for gy in range(int(m["min"][1] // 24), int(m["max"][1] // 24) + 1):
                grid[(gx, gy)].append(i)
    seen, out = set(), []
    for cell in grid.values():
        for a in range(len(cell)):
            for b in range(a + 1, len(cell)):
                i, j = cell[a], cell[b]
                if (i, j) in seen:
                    continue
                seen.add((i, j))
                lo, hi = inter(S[i], S[j])
                if all(hi[k] - lo[k] > T for k in range(3)) and not in_hole(S[i], lo, hi) and not in_hole(S[j], lo, hi):
                    out.append(f"{S[i]['group']} / {S[i]['name']}  overlaps  {S[j]['group']} / {S[j]['name']}  at {[round(v, 1) for v in lo]}")
    return out


def unsupported(M):
    for m in M:
        if m["kind"] == "cyl" and "min" not in m:
            (cx, cy), r = m["c"], m["r"]
            m["min"], m["max"] = [cx - r * 0.7, cy - r * 0.7, m["z0"]], [cx + r * 0.7, cy + r * 0.7, m["z1"]]
    parts = [m for m in M if m["kind"] in ("box", "cutbox", "cyl", "prism") and "min" in m]
    want = ("Floor/Joists", "Floor/Girders", "Porches/East/Joists", "Porches/Front/Joists", "Porches/East/Girders", "Porches/Front/Girders",
            "Porches/East/Posts", "Porches/Front/Posts", "Walls/")
    skip = ("Header", "Top plate", "Cripple", "Header foam", "Thimble header", "Blocking behind", "Porch rim", "Thimble sill")
    out = []
    for m in parts:
        if not m["group"].startswith(want) or m["name"].startswith(skip):
            continue
        z = m["min"][2]
        if not any(n is not m and abs(n["max"][2] - z) < 0.08 and min(n["max"][0], m["max"][0]) - max(n["min"][0], m["min"][0]) > 0.2
                   and min(n["max"][1], m["max"][1]) - max(n["min"][1], m["min"][1]) > 0.2 for n in parts):
            out.append(f"nothing under {m['group']} / {m['name']} at {[round(v, 1) for v in m['min']]}")
    return out


if __name__ == "__main__":
    M = json.load(open(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "3D-model", "model.json")))
    pr = overlaps(M) + unsupported(M)
    for s in pr:
        print(s)
    print(len(pr), "model problems")
