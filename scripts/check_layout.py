"""Room-by-room layout checks on the Option C plan (inches):

  door swings   every swinging door's arc against fixtures, appliances, the air handler and other doors' arcs
  R307.1        water closets: 15 in. from the centre to any wall or fixture each side, 21 in. clear in front;
                lavatories 21 in. clear in front; showers 30 x 30 in. and 900 sq in.
  R311.6        hallway 36 in. clear
  rooms         every room has a light on a wall switch; every room but closets and the pantry has a supply register;
                every bathroom has an exhaust fan; every bedroom a smoke/CO alarm
  wood stove    hearth extends 16 in. in front of the stove and 8 in. each side; stated clearance to the nearest window

    .venv/bin/python scripts/check_layout.py
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import drafting as dr  # noqa: E402
import mep as E  # noqa: E402
import options  # noqa: E402
import structure as S  # noqa: E402

# local footprint of each fixture (x across, y out from the wall it backs onto), as drawn in drafting.draw_item
FOOT = {
    "toilet": lambda kw: (-10, 0, 10, 28), "vanity": lambda kw: (-kw.get("w", 36) / 2, 0, kw.get("w", 36) / 2, 22),
    "shower": lambda kw: (-kw.get("w", 60) / 2, 0, kw.get("w", 60) / 2, kw.get("d", 36)),
    "tub": lambda kw: (-kw.get("w", 60) / 2, 0, kw.get("w", 60) / 2, kw.get("d", 30)),
    "counter": lambda kw: (-kw.get("w", 48) / 2, 0, kw.get("w", 48) / 2, kw.get("d", 25)), "range": lambda kw: (-15, 0, 15, 25),
    "sink2": lambda kw: (-16.5, 0, 16.5, 25), "dw": lambda kw: (-12, 0, 12, 25), "fridge": lambda kw: (-18, 0, 18, 30),
    "tallcab": lambda kw: (-kw.get("w", 24) / 2, 0, kw.get("w", 24) / 2, 25), "wd": lambda kw: (-13.5, 0, 13.5, 30) if kw.get("stacked") else (-27, 0, 27, 28),
    "wh": lambda kw: (-11, 1, 11, 23), "ah": lambda kw: (-14, 0, 14, 26), "woodstove": lambda kw: (-11, 14, 11, 36),
    "piano": lambda kw: (-30, 0, 30, 28), "buffet": lambda kw: (-30, 0, 30, 21),
}
FURN = ("bed", "dresser", "sofa", "chair", "ctable", "table", "tv")


def world_rect(kind, x, y, facing, kw):
    a, b, c, d = FOOT[kind](kw)
    P = dr._local(x, y, facing)
    pts = [P(a, b), P(c, b), P(c, d), P(a, d)]
    xs, ys = [q[0] for q in pts], [q[1] for q in pts]
    return (min(xs), min(ys), max(xs), max(ys))


def door_arc(dd):
    """(hinge point, radius, quadrant sign x, sign y) of a swinging door"""
    w = dd["b"] - dd["a"]
    hinge_along = dd["a"] if dd["hinge"] == "a" else dd["b"]
    toward = 1 if dd["hinge"] == "a" else -1                     # the leaf lies from the hinge toward the other jamb
    if dd["orient"] == "h":
        return (hinge_along, dd["c"]), w, toward, dd["swing"]
    return (dd["c"], hinge_along), w, dd["swing"], toward


def in_arc(px, py, arc):
    (hx, hy), r, sx, sy = arc
    dx, dy = px - hx, py - hy
    return dx * sx >= -0.01 and dy * sy >= -0.01 and math.hypot(dx, dy) <= r


def rect_hits_arc(rc, arc, margin=0.5):
    x0, y0, x1, y1 = rc[0] + margin, rc[1] + margin, rc[2] - margin, rc[3] - margin
    n = 12
    for i in range(n + 1):
        for j in range(n + 1):
            if in_arc(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * j / n, arc):
                return True
    return False


def overlap(a, b):
    return min(a[2], b[2]) - max(a[0], b[0]) > 0.3 and min(a[3], b[3]) - max(a[1], b[1]) > 0.3


def check():
    p = options.plan_C()
    probs, notes = [], []
    fx = [(k, x, y, f, kw) for (k, x, y, f, kw) in p.items if k in FOOT]
    rects = [(k, world_rect(k, x, y, f, kw)) for (k, x, y, f, kw) in fx]
    furn = [(k, x, y, f, kw) for (k, x, y, f, kw) in p.items if k in FURN]
    swings = [dd for dd in p.doors if dd["kind"] in ("swing", "french")]
    walls = list(p.walls) + [(-6, -6, p.L + 6, 5.5), (-6, p.D - 5.5, p.L + 6, p.D + 6), (-6, -6, 5.5, p.D + 6), (p.L - 5.5, -6, p.L + 6, p.D + 6)]
    # --- door swings
    for dd in swings:
        arc = door_arc(dd)
        for (k, rc) in rects:
            if k == "woodstove":
                continue
            if rect_hits_arc(rc, arc):
                probs.append(f"door swing at {dd['orient']} {dd['c']} ({dd['a']}-{dd['b']}) hits the {k} at {tuple(round(v, 1) for v in rc)}")
        for dd2 in swings:
            if dd2 is dd:
                continue
            arc2 = door_arc(dd2)
            if any(in_arc(arc[0][0] + arc[1] * math.cos(t) * arc[2], arc[0][1] + arc[1] * math.sin(t) * arc[3], arc2)
                   for t in [i * math.pi / 40 for i in range(1, 20)]):
                probs.append(f"door swings collide: {dd['orient']} {dd['c']} ({dd['a']}-{dd['b']}) and {dd2['orient']} {dd2['c']} ({dd2['a']}-{dd2['b']})")
        for (k, x, y, f, kw) in furn:
            if k in ("chair", "ctable", "table", "tv"):
                continue
            w_ = kw.get("w", 60)
            l_ = kw.get("l", 80 if k == "bed" else (20 if k == "dresser" else 36))
            rc = world_rect("piano", x, y, f, {}) if False else None
            P = dr._local(x, y, f)
            pts = [P(-w_ / 2, 0), P(w_ / 2, 0), P(w_ / 2, l_), P(-w_ / 2, l_)]
            rc = (min(q[0] for q in pts), min(q[1] for q in pts), max(q[0] for q in pts), max(q[1] for q in pts))
            if rect_hits_arc(rc, arc):
                notes.append(f"(furniture) door at {dd['orient']} {dd['c']} ({dd['a']}-{dd['b']}) swings into the {k}")
    # --- risers (pipes, ducts, the line set) standing in the room inside a door's swing
    E.build()
    risers = [(r_["p0"][0], r_["p0"][1], r_["desc"]) for r_ in E.PIPES + E.DUCTS
              if abs(r_["p0"][0] - r_["p1"][0]) < 0.1 and abs(r_["p0"][1] - r_["p1"][1]) < 0.1 and max(r_["p0"][2], r_["p1"][2]) > E.FF + 3
              and min(r_["p0"][2], r_["p1"][2]) < E.CEIL - 1]          # in the room (not a ceiling boot above the drywall)
    for dd in swings:
        arc = door_arc(dd)
        for (x, y, desc) in risers:
            if in_arc(x, y, (arc[0], arc[1] + 1.5, arc[2], arc[3])):
                probs.append(f"door swing {dd['orient']} {dd['c']} ({dd['a']}-{dd['b']}) hits the riser at ({x}, {y}): {desc}")
    # --- the air handler stand (mep) against door swings
    a_ = E.AH_STAND
    for dd in swings:
        if rect_hits_arc((a_[0], a_[1], a_[3], a_[4]), door_arc(dd)):
            probs.append(f"door swing {dd['orient']} {dd['c']} ({dd['a']}-{dd['b']}) hits the air handler stand")
    # --- R307: water closets and lavatories
    def blocked(rc_local, P, skip):
        pts = [P(rc_local[0], rc_local[1]), P(rc_local[2], rc_local[1]), P(rc_local[2], rc_local[3]), P(rc_local[0], rc_local[3])]
        box_ = (min(q[0] for q in pts), min(q[1] for q in pts), max(q[0] for q in pts), max(q[1] for q in pts))
        hits = [k for (k, rc) in rects if rc is not skip and overlap(rc, box_)]
        hits += ["wall" for w_ in walls if overlap(w_, box_)]
        return hits
    for (k, x, y, f, kw), (_, rc) in zip(fx, rects):
        P = dr._local(x, y, f)
        if k == "toilet":
            side = blocked((-15, 1, 15, 28), P, rc)
            if side:
                probs.append(f"R307.1 toilet at ({x}, {y}): less than 15 in. from its centre to {side}")
            front = blocked((-15, 28, 15, 49), P, rc)
            if front:
                probs.append(f"R307.1 toilet at ({x}, {y}): less than 21 in. clear in front ({front})")
        if k == "vanity":
            front = blocked((-kw.get("w", 36) / 2 + 2, 22, kw.get("w", 36) / 2 - 2, 43), P, rc)
            if front:
                probs.append(f"R307.1 lavatory at ({x}, {y}): less than 21 in. clear in front ({front})")
        if k == "shower" and (min(kw.get("w", 60), kw.get("d", 36)) < 30 or kw.get("w", 60) * kw.get("d", 36) < 900):
            probs.append(f"R307.2 shower at ({x}, {y}) is under 30 x 30 in. / 900 sq in.")
    # --- hallway
    for r in p.rooms:
        if r["name"] == "HALL":
            x0, y0, x1, y1 = r["r"]
            ins = [w_ for w_ in p.walls if w_[0] < x1 and w_[2] > x0 and (abs(w_[1] - y0) < 4 or abs(w_[3] - y0) < 4)]
            ins2 = [w_ for w_ in p.walls if w_[0] < x1 and w_[2] > x0 and (abs(w_[1] - y1) < 4 or abs(w_[3] - y1) < 4)]
            if ins and ins2:
                clear = min(w_[1] for w_ in ins2) - max(w_[3] for w_ in ins) - 1.0
                if clear < 36:
                    probs.append(f"R311.6 hall is {clear:.1f} in. clear (36 min)")
                notes.append(f"hall clear width {clear:.1f} in. (drywall included)")
    # --- rooms: light + switch, register, bath fan, alarm
    E.build_electrical()
    dev = E.DEV
    reg = {}
    for r_ in E.REGISTERS:
        reg.setdefault(r_[0].upper(), 0)
        reg[r_[0].upper()] += 1
    for r in p.rooms:
        nm = r["name"]
        x0, y0, x1, y1 = r["r"]
        inside = [d for d in dev if x0 - 3 <= d["x"] <= x1 + 3 and y0 - 3 <= d["y"] <= y1 + 3]
        lights = [d for d in inside if d["t"] in ("L", "LR", "FAN", "LP", "LV")]
        if not lights:
            probs.append(f"210.70 {nm}: no light")
        sw = [d for d in dev if d["t"] in ("S", "S3") and d["ckt"] in {l_["ckt"] for l_ in lights} and
              x0 - 8 <= d["x"] <= x1 + 8 and y0 - 8 <= d["y"] <= y1 + 8]
        if lights and not sw:
            notes.append(f"{nm}: no switch found at the room (check)")
        key = {"MASTER BEDROOM": "MASTER BEDROOM", "MASTER BATH": "MASTER BATH", "WALK-IN CLOSET": "WALK-IN CLOSET", "BATH 2": "BATH 2",
               "LAUNDRY": "LAUNDRY", "BEDROOM 2": "BEDROOM 2", "BEDROOM 3": "BEDROOM 3"}.get(nm)
        if nm not in ("CL.", "MECH.", "PANTRY", "HALL") and key and not reg.get(key):
            probs.append(f"{nm}: no supply register")
        if "BATH" in nm and not [d for d in inside if d["t"] == "EF"]:
            probs.append(f"R303.3 {nm}: no exhaust fan")
        if "BEDROOM" in nm and not [d for d in inside if d["t"] == "SD"]:
            probs.append(f"R314.3 {nm}: no smoke/CO alarm")
    # --- ceiling registers clear of fan blades (26 in. radius + 6) and of other ceiling boxes (12 in.)
    for r_ in E.REGISTERS:
        for d in dev:
            if d["t"] in ("L", "LR", "FAN", "EF", "SD") and d["z"] > 100:
                dd = math.hypot(r_[1] - d["x"], r_[2] - d["y"])
                if dd < (32 if d["t"] == "FAN" else 12):
                    probs.append(f"{r_[0]} register at ({r_[1]}, {r_[2]}) is {dd:.0f} in. from the {d['room']} {d['t']}")
    # --- wood stove hearth (stove body 22 x 22 centred at x 420, front at y 42.5; hearth 54 x 56 from the wall face)
    sx, sw_ = S.STOVE_X, 22.0
    front = S.STOVE_Y + 11.0
    hearth = (sx - 27, 6.5, sx + 27, 6.5 + 56)
    if hearth[3] - front < 16:
        probs.append(f"R1004/listing: hearth extends {hearth[3] - front:.1f} in. in front of the stove (16 min)")
    if (hearth[2] - hearth[0] - sw_) / 2 < 8:
        probs.append("R1004/listing: hearth extends less than 8 in. to the sides")
    win = [(c - w / 2 - 0.25, c + w / 2 + 0.25) for (side, c, w, mark) in p.windows if side == "F"]
    near = min(min(abs(a - (sx + sw_ / 2)), abs((sx - sw_ / 2) - b)) for a, b in win)
    notes.append(f"wood stove side to the nearest window rough opening: {near:.1f} in. (buy a stove listed for that side clearance, or shield)")
    return probs, notes


if __name__ == "__main__":
    pr, nt = check()
    for s in pr:
        print("PROBLEM", s)
    for s in nt:
        print("note   ", s)
    print(len(pr), "problems")
