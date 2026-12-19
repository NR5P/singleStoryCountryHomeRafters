"""Build explorer/index.html: an orbit-view explorer of the plumbing, wiring and ducts, from the same model as the plans.

Run:  ../.venv/bin/python make_explorer.py [output_dir]

The house is drawn as a see-through ghost and the systems in colour (the page is the Cozy Cabin's explorer, fed this house's data).
Each system is turned into a network: drains and vents lead to the septic tank, cold water back to the service, hot water back to
the water heater, every circuit back to the panel, and each duct run to its source or its outside cap.  Every node gets a parent
pointer one step closer to that source, so the page can light the path from anything you click and animate the flow.
"""
import heapq
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import drafting  # noqa: E402
import structure as S  # noqa: E402
import mep as E  # noqa: E402
import options  # noqa: E402
import walls as Wl  # noqa: E402
import model as MD  # noqa: E402

TOL = 0.75


def _r(v):
    return round(v, 2)


class Net:
    def __init__(self):
        self.pts = []
        self.edges = []

    def node(self, p):
        for i, q in enumerate(self.pts):
            if math.dist(p, q) < TOL:
                return i
        self.pts.append(tuple(p))
        return len(self.pts) - 1

    def build(self, segs):
        ends = [(self.node(a), self.node(b), k) for a, b, k in segs]
        for a, b, k in ends:
            pa, pb = self.pts[a], self.pts[b]
            L = math.dist(pa, pb)
            if L < 1e-6:
                continue
            inner = []
            for i, q in enumerate(self.pts):
                if i in (a, b):
                    continue
                t = sum((q[j] - pa[j]) * (pb[j] - pa[j]) for j in range(3)) / (L * L)
                if 0.0 < t < 1.0:
                    c = [pa[j] + (pb[j] - pa[j]) * t for j in range(3)]
                    if math.dist(c, q) < TOL:
                        inner.append((t, i))
            chain = [a] + [i for _t, i in sorted(inner)] + [b]
            for u, v in zip(chain[:-1], chain[1:]):
                self.edges.append((u, v, k))

    def tree(self, src_of_component):
        adj = {i: [] for i in range(len(self.pts))}
        for u, v, _k in self.edges:
            d = math.dist(self.pts[u], self.pts[v])
            adj[u].append((v, d))
            adj[v].append((u, d))
        parent = [-1] * len(self.pts)
        dist = [None] * len(self.pts)
        seen = set()
        for start in range(len(self.pts)):
            if start in seen:
                continue
            comp, stack = [], [start]
            seen.add(start)
            while stack:
                u = stack.pop()
                comp.append(u)
                for v, _d in adj[u]:
                    if v not in seen:
                        seen.add(v)
                        stack.append(v)
            s = src_of_component(comp)
            dist[s] = 0.0
            pq = [(0.0, s)]
            while pq:
                d, u = heapq.heappop(pq)
                if d > dist[u]:
                    continue
                for v, w in adj[u]:
                    if dist[v] is None or d + w < dist[v]:
                        dist[v] = d + w
                        parent[v] = u
                        heapq.heappush(pq, (d + w, v))
        return parent, dist


def item_rect(x, y, facing, lx0, ly0, lx1, ly1):
    """plan rectangle of a fixture drawn in its own frame (local +y away from the wall it stands on), as the plans draw it"""
    a = math.radians(drafting.ROT[facing])
    ca, sa = math.cos(a), math.sin(a)
    pts = [(x + px * ca - py * sa, y + px * sa + py * ca) for px in (lx0, lx1) for py in (ly0, ly1)]
    return (min(q[0] for q in pts), min(q[1] for q in pts), max(q[0] for q in pts), max(q[1] for q in pts))


def run_name(desc):
    """one display name per duct run: 'X (a: b)' reads as 'X: a from the b', so the list and the info box split it cleanly"""
    m = re.match(r"^(.*?) \((.*?): (.*)\)$", desc)
    return f"{m.group(1)}: {m.group(2)} from the {m.group(3)}" if m else desc


def pack(n, tr):
    par, dist = tr
    return dict(pts=[[_r(v) for v in q] for q in n.pts], parent=par, dist=[_r(d or 0.0) for d in dist], edges=[list(e) for e in n.edges])


def main(out):
    MD.build()          # runs the systems and the routing (and the joist layout the routes use)
    FF = S.FF
    SYSMAP = {"DWV": "DWV", "SEWER": "DWV", "VENT": "VENT", "COLD": "CW", "HOT": "HW", "COND": "CD"}
    plumb = [p for p in E.PIPES if p["sys"] != "COND" and math.dist(p["p0"], p["p1"]) > 0.05]
    pipes = [[SYSMAP[p["sys"]], p["size"], p["desc"], _r(E.OD[p["size"]] / 2.0), [_r(v) for v in p["p0"]], [_r(v) for v in p["p1"]]] for p in plumb]
    nets, trees = {}, {}
    tank = (E.TANK[0], E.TANK[1], -14.0)
    service = E.SERVICE_IN
    heater = (E.WH_C[0] + 6.0, E.WH_C[1], FF + 60.0)
    for key, systems, target, low in (("D", ("DWV", "SEWER", "VENT"), tank, True), ("C", ("COLD",), service, False), ("H", ("HOT",), heater, False)):
        n = Net()
        n.build([(p["p0"], p["p1"], i) for i, p in enumerate(plumb) if p["sys"] in systems])

        def pick(comp, n=n, target=target, low=low):
            best = min(comp, key=lambda i: math.dist(n.pts[i], target))
            if math.dist(n.pts[best], target) < (80.0 if low else 6.0):
                return best
            if low:
                return min(comp, key=lambda i: n.pts[i][2])
            # a home run on its own: it starts at the manifold, so the water comes in at its manifold end (one of its two ends)
            deg = {}
            for (u_, v_, _k) in n.edges:
                deg[u_] = deg.get(u_, 0) + 1
                deg[v_] = deg.get(v_, 0) + 1
            ends = [i for i in comp if deg.get(i, 0) == 1] or list(comp)
            return min(ends, key=lambda i: math.dist(n.pts[i], E.MANIFOLD))
        nets[key], trees[key] = n, n.tree(pick)

    # ducts, line set and the condensate / relief drains: appended after the pipes; one network, each run rooted at its source
    # or its outside end (supply air from the air handler; return air, exhaust, dryer and drains to where they end)
    npipe = len(pipes)
    arow = []
    for d in E.DUCTS:
        if math.dist(d["p0"], d["p1"]) > 0.05:
            r = d["d"] / 2 + (1.0 if d["sys"] in ("SUP", "RET") else 0.0)
            arow.append((d["sys"], f'{d["d"]} in.' if d["sys"] != "LS" else '3/4 + 3/8 in. line set', run_name(d["desc"]), r, d["p0"], d["p1"]))
    for p in E.PIPES:
        if p["sys"] == "COND" and math.dist(p["p0"], p["p1"]) > 0.05:
            arow.append(("CD", p["size"], p["desc"], E.OD[p["size"]] / 2, p["p0"], p["p1"]))
    na = Net()
    na.build([(a[4], a[5], npipe + i) for i, a in enumerate(arow)])
    yc = (E.AH["box"][1] + E.AH["box"][4]) / 2
    # sources and ends: the supply plenum; return air ends in the stand (the filter grille's duct) and, for the master suite's
    # jumper, at the hall ceiling grille (one run from the bedroom grille, over the trunks, down to the hall)
    roots = [((E.AH["box"][0] + E.AH["box"][3]) / 2, yc, E.AH["box"][5])]
    roots += [((E.AH_STAND[0] + E.AH_STAND[3]) / 2, (E.AH_STAND[1] + E.AH_STAND[4]) / 2, FF + 18.0)]     # the return ends in the stand
    roots += [d_["p1"] for d_ in E.DUCTS if d_["sys"] == "RET" and d_["desc"].startswith("Return filter grille")]
    roots += [(b[0], b[1], E.CEIL) for (_nm, _a, b, _dj) in E.JUMPERS]
    # exhaust, dryer and drains end outside: each run's outlet is the end of a segment that no other segment of it starts from
    for sys_ in ("EXH", "DRY", "CD"):
        segs = [a for a in arow if a[0] == sys_]
        for a in segs:
            if not any(math.dist(a[5], o[4]) < 0.5 for o in segs if o is not a):
                roots.append(a[5])
    roots += [a[4] for a in arow if a[0] == "LS" and a[2].startswith("Line set from")]
    atree = na.tree(lambda comp: min(comp, key=lambda i: min(math.dist(na.pts[i], q) for q in roots)))
    pipes += [[a[0], a[1], a[2], _r(a[3]), [_r(v) for v in a[4]], [_r(v) for v in a[5]]] for a in arow]

    # wiring: one network per circuit, rooted at the panel (the service feeder rooted at the panel too)
    P = E.PANEL
    panel_pt = ((P["x0"] + P["x1"]) / 2, (P["y0"] + P["y1"]) / 2, P["z1"])
    enodes, eedges, eparent, edist = [], [], [], []
    base_of = {}
    for ckt in sorted({c["ckt"] for c in E.CABLES}):
        n = Net()
        # every cable that ends in a box joins there: the ends sit a little apart (spaced, never bundled), so tie them to
        # the box's point, or the circuit falls apart into pieces whose power seems to start at a box
        boxes = [(d["x"], d["y"], d["z"]) for d in E.DEV if d["ckt"] == ckt]
        if ckt == 0:
            boxes += [(dd["x"], dd["y"], dd["z"]) for dd in E.DEV]

        def snap(p, boxes=boxes):
            if not boxes:
                return p
            q = min(boxes, key=lambda b: math.dist(b, p))
            return q if math.dist(q, p) < 5.0 else p
        n.build([(snap(c["p0"]), snap(c["p1"]), i) for i, c in enumerate(E.CABLES) if c["ckt"] == ckt])
        meter_pt = (E.METER["x"], E.METER["y"], E.METER["z"])
        lv_src = [(d["x"], d["y"], d["z"]) for d in E.DEV if d.get("id") == "ah_lv"]

        def src(comp, n=n, ckt=ckt):
            m_ = min(comp, key=lambda i: math.dist(n.pts[i], meter_pt))
            if ckt == 0 and math.dist(n.pts[m_], meter_pt) < 24.0:
                return m_                                 # the service feeder: power comes from the meter into the panel
            return min(comp, key=lambda i: math.dist(n.pts[i], panel_pt))
        par, dist = n.tree(src)
        base = len(enodes)
        base_of[ckt] = (base, n)
        enodes += [[_r(v) for v in q] for q in n.pts]
        eparent += [(p + base) if p >= 0 else -1 for p in par]
        edist += [_r(d or 0.0) for d in dist]
        eedges += [[u + base, v + base, k] for u, v, k in n.edges]
    devices = []
    for d in E.DEV:
        node = -1
        if d["ckt"] in base_of:
            base, n = base_of[d["ckt"]]
            p = (d["x"], d["y"], d["z"])
            node = base + min(range(len(n.pts)), key=lambda i: math.dist(n.pts[i], p))
        devices.append([d["t"], 2 if d["t"] == "LA" else 1, _r(d["x"]), _r(d["y"]), _r(d["z"]), d["room"], d["ckt"], node])
    slots = E.panel_slots()
    circuits = [[c["n"], c["name"], c["amps"], c["poles"], c["wire"], c["prot"], slots[c["n"]]] for c in E.CIRCUITS]
    circuits.append([0, "Service feeder, meter-main to panel", 200, 2, "4/0 Al XHHW-2 in PVC", "-", "main"])
    cables = [[c["ckt"], c["wire"], [_r(v) for v in c["p0"]], [_r(v) for v in c["p1"]]] for c in E.CABLES]

    # fixtures: boxes around each plumbing fixture, linked to the top of its own drain, cold and hot lines
    drain_pt = {"Master toilet": (92.25, 302.0), "Master lav 1": (161.0, 289.0), "Master lav 2": (161.0, 319.0), "Master shower": (92.0, 359.0),
                "Hall tub/shower": (182.5, 89.0), "Hall toilet": (189.0, 120.0), "Hall lav": (184.75, 150.75), "Washer box": (175.5, 287.0),
                "Kitchen sink + dishwasher": (648.0, 300.0)}
    size = {"toilet": (20, 28), "lav": (21, 22), "shower": (36, 60), "tub": (60, 30), "washer": (27, 27), "sink": (25, 33), "box": (8, 4), "heater": (22, 22)}
    plan = options.plan_C()
    # fixtures drawn where the plan puts them (its fixture list), not around their supply stubs: the shower, the tub, the stacked pair
    from_plan = {}
    for (k_, x_, y_, f_, kw_) in plan.items:
        if k_ == "shower":
            from_plan["shower"] = item_rect(x_, y_, f_, -kw_.get("w", 60) / 2, 0, kw_.get("w", 60) / 2, kw_.get("d", 36))
        elif k_ == "tub":
            from_plan["tub"] = item_rect(x_, y_, f_, -kw_.get("w", 60) / 2, 0, kw_.get("w", 60) / 2, kw_.get("d", 30))
        elif k_ == "wd":
            from_plan["washer"] = item_rect(x_, y_, f_, -13.5, 0, 13.5, 30) if kw_.get("stacked") else item_rect(x_, y_, f_, -27, 0, 27, 28)
    fixtures = []
    for f in E.FIXTURES:
        nm = f["n"]
        kind = ("toilet" if "toilet" in nm else "lav" if "lav" in nm else "shower" if "shower" in nm and "tub" not in nm else "tub" if "tub" in nm
                else "washer" if "Washer" in nm else "sink2" if "sink" in nm else "heater" if "heater" in nm else "box")
        w, d = size.get(kind if kind != "sink2" else "sink", (10, 10))
        x, y = (f["x"], f["y"])
        if kind in from_plan:
            r_ = from_plan[kind]
            x, y, w, d = (r_[0] + r_[2]) / 2, (r_[1] + r_[3]) / 2, r_[2] - r_[0], r_[3] - r_[1]
        links = {}
        if nm in drain_pt:
            q = drain_pt[nm]
            n = nets["D"]
            links["D"] = min(range(len(n.pts)), key=lambda i: math.dist(n.pts[i][:2], q) + 0.01 * abs(n.pts[i][2] - FF))
        for k_, key in (("C", "C"), ("H", "H")):
            st = f["stubs"].get(k_)
            if st:
                n = nets[key]
                links[key] = min(range(len(n.pts)), key=lambda i: math.dist(n.pts[i], st[:3]))
        if kind == "heater":
            n = nets["C"]
            links["C"] = min(range(len(n.pts)), key=lambda i: math.dist(n.pts[i], (E.WH_C[0] - 6.0, E.WH_C[1], FF + 60.0)))
        fixtures.append([kind, 1, _r(x - w / 2), _r(y - d / 2), _r(x + w / 2), _r(y + d / 2), nm, f["room"], links])
    items = [["Air handler", "b", [_r(v) for v in E.AH["box"]]], ["Return stand and filter", "b", [_r(v) for v in E.AH_STAND]],
             ["Heat pump (outdoor unit)", "b", [_r(v) for v in E.HP["box"]]], ["Water heater, 50 gal", "c", [E.WH_C[0], E.WH_C[1], FF + 1.5, FF + 60.0, 11.0]],
             ["PEX manifolds and main shut-off", "b", [_r(v) for v in E.MANIFOLD_BOX]],
             ["Panel, 200 A", "b", [P["x0"], P["y0"], P["z0"], P["x1"], P["y1"], P["z1"]]],
             ["Meter-main, 200 A", "b", [E.METER["x"] - 7, E.METER["y"], E.METER["z"] - 15, E.METER["x"] + 7, E.METER["y"] + 5, E.METER["z"] + 15]],
             ["Septic tank (existing)", "c", [E.TANK[0], E.TANK[1], -60.0, -10.0, 30.0]],
             ["Wood stove", "b", [S.STOVE_X - 11, S.STOVE_Y - 11, FF + 1.5, S.STOVE_X + 11, S.STOVE_Y + 11, FF + 33]]]
    # return air: the hall's filter grille, the jumper's two ceiling grilles, the transfer grille pairs (14 x 6: high on the
    # bedroom side, low on the hall side)
    rx, ry, rw, rl = E.RETURN
    hall = plan.clear(next(rm["r"] for rm in plan.rooms if rm["name"] == "HALL"))
    items.append([f"Return filter grille, {rw} x {rl}, hall ceiling", "b", [_r(rx - rl / 2), _r(ry - rw / 2), _r(E.CEIL - 0.75), _r(rx + rl / 2), _r(ry + rw / 2), _r(E.CEIL)]])
    for (nm, a, b, dj) in E.JUMPERS:
        for (q, where) in ((a, "bedroom"), (b, "hall")):
            items.append([f"{nm} return jumper, {where} ceiling grille", "b", [_r(q[0] - dj / 2 - 1), _r(q[1] - dj / 2 - 1), _r(E.CEIL - 0.75), _r(q[0] + dj / 2 + 1), _r(q[1] + dj / 2 + 1), _r(E.CEIL)]])
    for (room, o, c, x) in E.TRANSFERS:
        half = next(((w_[3] - w_[1]) / 2 for w_ in plan.walls if o == "h" and (w_[2] - w_[0]) > (w_[3] - w_[1]) and abs((w_[1] + w_[3]) / 2 - c) < 2.5
                     and w_[0] <= x <= w_[2]), 2.25)
        for side in (-1, 1):
            fy = c + side * half
            into_hall = hall[1] - 0.1 <= fy <= hall[3] + 0.1
            zc = FF + 12.0 if into_hall else E.CEIL - 11.0
            y0_, y1_ = (fy, fy + 0.75) if side > 0 else (fy - 0.75, fy)
            items.append([f"Transfer grille 14 x 6, {room} ({'hall side, low' if into_hall else 'bedroom side, high'})", "b",
                          [_r(x - 7), _r(y0_), _r(zc - 3), _r(x + 7), _r(y1_), _r(zc + 3)]])

    # walls for the ghost: exterior walls with their windows and doors, interior walls with their doors
    walls = []
    for wall in ("South", "North", "East", "West"):
        _, ops = Wl.frame(wall)
        x0, y0, x1, y1 = MD.ext_wall_xy(wall, 0.0, S.D if wall in ("East", "West") else S.L)
        oo = []
        for o in ops:
            a, b = o["u_ro"]
            oo.append(["window" if o["kind"] == "window" else "door", _r(a), _r(b), _r(Wl.RO_HEAD - o["ro_h"]) if o["kind"] == "window" else 0.0, Wl.RO_HEAD])
        walls.append([wall, 1, _r(x0), _r(y0), _r(x1), _r(y1), S.WALL_H, True, False, oo])
    for i, (x0, y0, x1, y1) in enumerate(plan.walls):
        x0, x1 = max(x0, 5.5), min(x1, S.L - 5.5)
        y0, y1 = max(y0, 5.5), min(y1, S.D - 5.5)
        if x1 - x0 < 1 or y1 - y0 < 1:
            continue
        horiz = (x1 - x0) > (y1 - y0)
        c = (y0 + y1) / 2 if horiz else (x0 + x1) / 2
        oo = [["door", d_["a"], d_["b"], 0.0, 82.5] for d_ in plan.doors if (d_["orient"] == "h") == horiz and abs(d_["c"] - c) < 3.5 and d_["kind"] != "slider"]
        walls.append([f"I{i}", 1, _r(x0), _r(y0), _r(x1), _r(y1), S.WALL_H - 0.625, False, False, oo])
    # room names: the plan's rooms (the master bath's name moved off the laundry's), the open great room's three parts, the coat closet
    at = {"MASTER BATH": (120.0, 356.0)}
    rooms = []
    for rm in plan.rooms:
        nm = rm["name"].replace("\n", " ")
        x_, y_ = at.get(nm) or rm["at"] or ((rm["r"][0] + rm["r"][2]) / 2, (rm["r"][1] + rm["r"][3]) / 2)
        rooms.append([1, nm.title(), x_, y_])
    for (k_, x_, y_, f_, kw_) in plan.items:
        if k_ == "rod" and kw_.get("w", 48) <= 44 and 384 < x_ < 420:          # the coat closet's rod, behind the bifold doors
            r_ = item_rect(x_, y_, f_, -kw_.get("w", 48) / 2, 0, kw_.get("w", 48) / 2, kw_.get("d", 24))
            rooms.append([1, "Coat Closet", (r_[0] + r_[2]) / 2, (r_[1] + r_[3]) / 2])
    rooms += [[1, "Living", 455.0, 190.0], [1, "Dining", 600.0, 60.0], [1, "Kitchen", 560.0, 340.0]]

    # what the info box says about a lit duct run (the page's default says the dots run out to where it ends outside)
    notes_sys = {"SUP": "The whole run is lit; the dots run from the air handler out to the register.",
                 "RET": "The whole run is lit; the dots run with the return air, back toward the air handler."}
    notes = {}
    for (nm, a, b, dj) in E.JUMPERS:
        for d_ in E.DUCTS:
            if d_["sys"] == "RET" and "jumper" in d_["desc"] and d_["desc"].startswith(nm):
                notes[run_name(d_["desc"])] = ("One run, lit end to end: return air goes in at the bedroom's ceiling grille, over the supply trunks "
                                               "in the attic and out at the hall ceiling grille, on to the hall's filter grille (it stays inside the house).")
    data = dict(
        c=dict(W=S.L, D=S.D, Y0=0.0, FF1=FF, FF2=E.ZA - 2.0, ATT_FF=1e6, H1=S.WALL_H, PLATE=S.PLATE, HEEL=S.HEEL, PITCH=S.PITCH, EAVE=S.EAVE,
               RAKE=S.RAKE, PORCH_E=S.L + 144.0, FRONT=list(S.FRONT), PORCH_DECK=S.PORCH_DECK, SK_T=0.0, SK_TOP=S.BLK_TOP, TANK=list(E.TANK)),
        walls=walls, rooms=rooms, fixtures=fixtures, items=items, pipes=pipes,
        D=pack(nets["D"], trees["D"]), C=pack(nets["C"], trees["C"]), H=pack(nets["H"], trees["H"]), A=pack(na, atree),
        cables=cables, E=dict(pts=enodes, parent=eparent, dist=edist, edges=eedges), devices=devices, circuits=circuits,
        notes=notes, notesSys=notes_sys,
        supports=[[sp_["cat"], sp_["nom"], sp_["x"], sp_["y"], sp_["z"], run_name(sp_["run"]) if sp_["run"] else ""] for sp_ in E.SUPPORTS],
    )
    tpl = open(os.path.join(HERE, "explorer_template.html")).read()
    # the info box: a run's own note first (the jumper stays indoors), then the system's, then the page's default
    old = "'The whole run is lit; the dots run out to where it ends outside.')"
    if old in tpl:
        tpl = tpl.replace(old, "((DATA.notes || {})[o.name] || (DATA.notesSys || {})[o.sys] || 'The whole run is lit; the dots run out to where it ends outside.'))")
    else:
        print("note: the explorer page's duct info text has changed; run notes not wired in")
    html = tpl.replace("/*DATA*/null", json.dumps(data, separators=(",", ":")))
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "index.html"), "w") as f:
        f.write(html)
    print("wrote", os.path.join(out, "index.html"), len(html) // 1024, "KB;", len(pipes), "pipe/duct runs,", len(cables), "cable runs,", len(devices), "devices")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "explorer"))
