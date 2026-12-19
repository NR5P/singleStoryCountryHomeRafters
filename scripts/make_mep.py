"""P-1 Plumbing Plan, P-2 Plumbing Schedule, E-1 Electrical Plan, E-2 Panel Schedule and Load, M-1 Heating and Cooling.

    .venv/bin/python scripts/make_mep.py plans/mep
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import matplotlib  # noqa: E402
matplotlib.use("Agg")
from matplotlib.backends.backend_pdf import PdfPages  # noqa: E402
from matplotlib.patches import Circle, Polygon, Rectangle, RegularPolygon  # noqa: E402

import drafting as d  # noqa: E402
import make_structure as MS  # noqa: E402
import mep as E  # noqa: E402
import options  # noqa: E402
import structure as S  # noqa: E402


def _leader(r, *a, **k):
    k.setdefault('z', 16)
    return MS.leader_(r, *a, **k)


MS.leader_ = MS.leader
MS.leader = _leader

PLAN = options.plan_C()
COL = {"DWV": "#2e7d32", "SEWER": "#2e7d32", "VENT": "#8e44ad", "COLD": "#1565c0", "HOT": "#c62828", "COND": "#6d6d6d"}
WID = {'4" PVC': 3.0, '3" PVC': 2.6, '2" PVC': 1.9, '1-1/2" PVC': 1.5, '1" PEX': 1.6, '3/4" PEX': 1.3, '1/2" PEX': 0.9, '3/4" PVC': 1.0}


def base(sh):
    r = sh.r
    d.render(sh.ax, PLAN, furniture=False, dims=False, tags=False)
    r.ax.add_patch(Rectangle((-60, -140), S.L + 260, S.D + 300, fc="white", ec="none", alpha=0.55, zorder=10))
    sh.north()
    sh.scalebar("SCALE 3/16\" = 1'-0\"")


def lines2d(r, p0, p1, c, lw, ls="-", z=12):
    r.line([(p0[0], p0[1]), (p1[0], p1[1])], c=c, lw=lw, ls=ls, z=z)


# ====================================================================== P-1
def sheet_p1(out, pdf):
    sh = MS.Sheet("P-1", "Plumbing Plan", scale=64.0, center=(380, 200), min_pt=7)
    r = sh.r
    base(sh)
    pipes = E.build_plumbing()
    for p in pipes:
        if abs(p["p0"][0] - p["p1"][0]) < 0.01 and abs(p["p0"][1] - p["p1"][1]) < 0.01:
            continue                      # vertical: shown by its fixture symbol
        ls = (0, (5, 2)) if p["sys"] in ("VENT",) else ((0, (2, 1.5)) if p["sys"] == "SEWER" else "-")
        lines2d(r, p["p0"], p["p1"], COL[p["sys"]], WID.get(p["size"], 1.0), ls=ls, z=12 if p["sys"] in ("DWV", "SEWER") else 13)
    for i_, f in enumerate(E.FIXTURES):            # numbered as the rows of P-2
        r.ax.add_patch(Circle((f["x"], f["y"]), 5.5, fc="white", ec="#111", lw=0.8, zorder=14))
        r.text(f["x"], f["y"], str(i_ + 1), size=5.6, weight="bold", z=15)
    mx, my, _ = E.MANIFOLD
    r.rect(mx - 4, my - 12, mx + 4, my + 12, fc="#1565c0", ec="#111", lw=0.6, z=14)
    MS.leader(r, mx + 4, my, 300, 450, "PEX MANIFOLD (laundry, by the water heater), a valve on every home run;\nMAIN SHUT-OFF on the riser below the water heater's tee,\nand a full-open valve on the heater's cold line")
    # cleanouts extended out through the stem wall (the crawl is under 24 in.): flush plugs in 4 in. sleeves
    import make_foundation as MF
    slv = MF.sleeves()
    tag_ = {sd: f"S{i + 1}" for i, (nm, sz, u, z, rr, sd) in enumerate(slv) if nm.startswith("Cleanout")}
    for (cx, cy, _z) in (E.CO_MAIN, E.CO_HALL):
        r.ax.add_patch(Rectangle((cx - 4.5, cy - 4.5), 9, 9, fc="white", ec="#2e7d32", lw=1.0, zorder=14))
        r.ax.add_patch(Circle((cx, cy), 2.6, fc="#2e7d32", ec="#111", lw=0.4, zorder=14.5))
    MS.leader(r, E.CO_MAIN[0] - 4.5, E.CO_MAIN[1], 30, 410, f"CLEANOUT, head of the main: a wye, two 1/8 bends,\nextended west to a FLUSH PLUG in a 4 in. sleeve in\nthe west stem wall, course 4 (S-1 sleeve {tag_.get('W', '')})", ha="right")
    MS.leader(r, E.CO_HALL[0], E.CO_HALL[1] - 4.5, 120, -105, f"CLEANOUT, head of the hall bath branch: a wye rolled\ndown, a long-sweep 1/4 bend, extended south to a FLUSH\nPLUG in a 4 in. sleeve in the south stem wall, course 4\n(S-1 sleeve {tag_.get('S', '')})", ha="right")
    MS.leader(r, 175, 300, 140, 470, "3\" VENT STACK in the 2x6 wet wall, one roof penetration;\nevery other vent rises straight up a plumbing wall\noff its drain and ties in in the attic", ha="right")
    MS.leader(r, 400, 320, 420, 430, "3\" BUILDING DRAIN in a bedded trench in the crawl, between G3 and G4, 1/8\" per ft")
    MS.leader(r, 175, 160, 120, -60, "3\" HALL BATH BRANCH under the wet wall (horizontal wet\nvent, P3108): tub dry-vented at its head, toilet wet-vented", ha="right")
    MS.leader(r, 660, 300, 720, 250, "KITCHEN SINK: air admittance valve\nunder the sink (IRC P3114)")
    tx, ty = E.TANK
    r.ax.add_patch(Rectangle((tx - 30, ty - 48), 60, 96, fc="#e0e0e0", ec="#333", lw=0.8, zorder=12))
    r.text(tx, ty, "SEPTIC\nTANK\n(existing)", size=5.5, weight="bold", z=15)
    MS.leader(r, (630 + tx) / 2, (E.Y_OUT + ty) / 2, 760, 470, "4\" PVC BUILDING SEWER, buried,\n1/4\" per ft, two-way cleanout outside the footing")
    for (sname, c, lab) in [("DWV", COL["DWV"], "Drain (DWV), PVC"), ("VENT", COL["VENT"], "Vent, PVC (dashed)"), ("COLD", COL["COLD"], "Cold, PEX"),
                            ("HOT", COL["HOT"], "Hot, PEX"), ("COND", COL["COND"], "Condensate / relief drain")]:
        pass
    sh.head("LEGEND")
    for (c, lab, ls) in [(COL["DWV"], "Drain (DWV), PVC: line width = size", "-"), (COL["VENT"], "Vent, PVC", (0, (5, 2))), (COL["COLD"], "Cold water, PEX", "-"),
                         (COL["HOT"], "Hot water, PEX", "-"), (COL["COND"], "Condensate / T&P relief drain", "-")]:
        yy = sh.Y(sh.y)
        r.line([(sh.X(sh.TB0 + 0.25), yy), (sh.X(sh.TB0 + 0.75), yy)], c=c, lw=1.8, ls=ls, z=9)
        r.text(sh.X(sh.TB0 + 0.85), yy, lab, size=6.4, ha="left")
        sh.y -= 0.18
    sh.t("F = fixture (see P-2)", 6.4, indent=0.05)
    sh.head("NOTES")
    sh.notes([
        "Drains in the crawl: the 3 in. main and the hall bath\nbranch lie in bedded trenches (dug right after the footing\npour, before any block, F-5), so nothing hangs in the\ncrawl. Each fixture drain runs under its 2x6 plumbing wall\n(an LVL under each wall's west edge), then drops straight\ndown and enters the main through a 1/8 bend and a wye\nrolled 45 degrees up, pointing downstream; seal the ground\ncover around each drop. Never notch or bore a girder.",
        "Slopes (IRC P3005.3): 1/8 in. per ft for 3 in. and larger,\n1/4 in. per ft for 2-1/2 in. and smaller. Hangers at 4 ft o.c.\n(P2605) with riser clamps at each floor penetration.",
        f"Cleanouts (P3005.2): the crawl is under 24 in., so the\ncleanouts at the head of the main and the head of the\nhall branch are extended out through the stem wall to\nflush plugs in 4 in. sleeves (course 4): the main's west\nat y {MS.fi(E.CO_MAIN[1])}, the hall branch's south at x {MS.fi(E.CO_HALL[0])}.\nAlso the base of the stack, and a two-way cleanout\nwhere the drain leaves the house (it also serves the\nlong-sweep turn north at the kitchen).",
        "The main's trench: 4 in. below grade at its head, falling\n1/8 in. per ft, on 4 in. of sand bedding; at the kitchen it\nturns north, deepens and passes its sleeve in the north\nstem wall over the stepped footing (pipe 16 in. down); the increaser\nand the two-way cleanout sit just outside the footing. The\nsewer falls 1/4 in. per ft to the tank inlet. The water\nservice comes in through its 2 in. sleeve in the north\nstem wall, course 1.",
        "Vents: one 3 in. stack (P3103: through the roof 6 in.\nminimum). Every other vent leaves the top of its drain and\nrises straight up a plumbing wall above the flood rims\nbefore turning (P3104.4, P3104.5). Lav and washer traps\nabove the floor with sanitary tees in the wall (no S-traps).\nKitchen sink on an air admittance valve, kept accessible\nin the sink cabinet.",
        "Water: 1 in. PEX service to the main shut-off and a\nmanifold; 1/2 in. home runs (3/4 in. to the tub, the shower\nand the long east and south sillcocks) with a valve at the\nmanifold for each (washer lines run inside the wet wall).\nWater-hammer arrestors at the washer box (built in), the\ndishwasher and the ice maker (P2903.5). Hot to the kitchen sink about 49 ft.\nR-3 insulation on the hot lines in the crawl and the\nheater-to-manifold line (IECC R403.5.3).",
        "Water heater 50 gal electric at the laundry's north end, tight to\nthe wet wall with a clear 30 x 30 in. working space in front\n(M1305.1): pan (P2801.6) to daylight; T&P relief in CPVC\n(P2804.6.1), through a listed air gap in the laundry,\nthen full size, falling all the way, ending 6 in. or\nless above grade. Expansion tank if there is a check or PRV.",
        "Showers and tub: pressure-balanced valves (P2708.4),\nset on the inside walls (none on an outside wall).",
        "Freeze care: PEX in the crawl gets pipe insulation;\nfrost-free sillcocks; the ice-maker line stays on the warm\nside of the wall insulation (P2603.5).",
        "Septic: existing tank (owner marked). Before building,\npump and inspect it, get its permit file from the county,\npothole the inlet (the sewer arrives about 20 in. down),\nlocate the drain field, and permit the system for the new\n3-bedroom house (TCEQ 30 TAC 285: 240 gpd). Keep traffic\noff the tank and field; keep the swale off the tank lid.",
        "Water source to be confirmed (road meter, well or the\nkept house's line): route it up the west side, 12 in. deep\nor more, 5 ft or more from the sewer and 10 ft from the\ntank and field, with a yard valve where it tees off.",
    ])
    sh.save(out, "P-1_Plumbing_Plan", pdf)


def sheet_p2(out, pdf):
    sh = MS.Sheet("P-2", "Plumbing Schedule", scale=48.0, center=(0, 0), min_pt=7)
    r = sh.r
    rows = []
    for f in E.FIXTURES:
        sup = ("1/2\" hot + cold" if f["hc"] == (1, 1) else "1/2\" cold") if not f["n"].startswith(("Hall tub", "Master shower", "Sillcock, east", "Sillcock, south")) else ("3/4\" hot + cold" if f["hc"] == (1, 1) else "3/4\" cold")
        if f["n"].startswith("Water heater"):
            sup = "3/4\" cold in, 3/4\" hot out"
        rows.append((f["n"], f["room"], sup, f["trap"] or "-", f["dfu"] or "-"))
    r.text(sh.X(0.8), sh.Y(16.9), "FIXTURES", size=10, weight="bold", ha="left")
    y = sh.table(["Fixture", "Room", "Supply", "Trap / drain", "DFU"], rows, x0=0.8, y=16.6, widths=[2.6, 1.3, 2.0, 1.2, 0.5], size=6.6, rowh=0.2)
    r.text(sh.X(0.8), sh.Y(y - 0.15), f"Total {E.dfu_total()} drainage fixture units (IRC Table P3004.1): a 3 in. building drain at 1/8 in. per ft carries 36 (Table P3005.4.2).",
           size=6.6, ha="left")
    pl, dl, dv = E.counts()
    rows = [(k[0], k[1], f"{v:,.0f} ft") for k, v in sorted(pl.items())]
    r.text(sh.X(0.8), sh.Y(y - 0.6), "PIPE (measured from the routes on P-1 and the 3D model, before fittings and waste)", size=10, weight="bold", ha="left")
    sh.table(["System", "Size", "Length"], rows, x0=0.8, y=y - 0.9, widths=[1.2, 1.4, 1.0], size=6.6, rowh=0.2)
    xr = 10.0
    r.text(sh.X(xr), sh.Y(16.9), "PIPING MATERIALS", size=10, weight="bold", ha="left")
    sh.table(["Use", "Material"], [
        ("Drain, waste, vent", "Schedule 40 PVC-DWV, solvent welded"),
        ("Building sewer", "4 in. PVC Sch 40 (or SDR 26), bedded, 1/4 in./ft (TCEQ)"),
        ("Water distribution", "PEX-A with expansion fittings, manifold home runs"),
        ("Water service", "1 in. PEX (PE only outdoors), 12 in. cover, sleeved"),
        ("Condensate", "3/4 in. PVC to daylight"),
        ("T&P relief", "3/4 in. CPVC (180 F / 100 psi rated, P2906.5)"),
        ("Valves", "1/4-turn at the manifold, stops at every fixture"),
    ], x0=xr, y=16.6, widths=[1.7, 3.8], size=6.6, rowh=0.2)
    # supports: every one is placed in the 3D model and the explorer (mep.build_supports); here the rule and the count
    from collections import Counter as _C
    sc = _C(sp_["cat"] for sp_ in E.SUPPORTS)
    y2 = 16.6 - 0.2 * 9 - 0.5
    r.text(sh.X(xr), sh.Y(y2), "SUPPORTS: HANGERS, CLIPS, STRAPS, CLAMPS, STAPLES (each one placed in the 3D model and the explorer)", size=10, weight="bold", ha="left")
    sh.table(["Where", "What", "Spacing", "Count"], [(c_, w_ if len(w_) < 60 else w_[:58] + "..", sp_, f"{sc.get(c_, 0)}" if sc.get(c_) else "-")
                                                     for (c_, w_, where_, sp_) in E.SUP_RULES],
             x0=xr, y=y2 - 0.3, widths=[1.75, 4.6, 0.75, 0.55], size=6.4, rowh=0.2)
    sh.head("NOTES")
    sh.notes([
        "Supports (IRC P2605): PEX every 32 in. horizontal and\nat each floor; PVC every 4 ft and at each floor or plate;\nCPVC every 3 ft; nothing hung from a girder by nails\nalone. Bored holes count as support. A hanger within\n12 in. of every fitting change of direction.",
        "Pressure-test the drains (water or air, P2503.5) and the\nwater lines (working pressure, P2503.7) before insulating.",
        "Shower pan liner flood test 24 h (P2503.6).",
        "Label every manifold valve with its fixture.",
    ])
    sh.save(out, "P-2_Plumbing_Schedule", pdf)


# ====================================================================== E-1
def sym(r, t, x, y):
    ax = r.ax
    z = 14
    if t in ("R", "RG", "RC", "RW", "R240"):
        ax.add_patch(Circle((x, y), 4.0, fc="white", ec="#111", lw=0.7, zorder=z))
        r.line([(x - 2.2, y - 1.6), (x - 2.2, y + 1.6)], lw=0.6, z=z + 1)
        r.line([(x + 2.2, y - 1.6), (x + 2.2, y + 1.6)], lw=0.6, z=z + 1)
        lab = {"RG": "GF", "RC": "GF", "RW": "WP", "R240": "240"}.get(t)
        if lab:
            r.text(x, y + 7.5, lab, size=4.2, weight="bold", z=z + 1)
    elif t == "J":
        ax.add_patch(Rectangle((x - 3.5, y - 3.5), 7, 7, fc="white", ec="#111", lw=0.7, zorder=z))
        r.text(x, y, "J", size=4.4, weight="bold", z=z + 1)
    elif t in ("S", "S3"):
        r.text(x, y, "$" if t == "S" else "$3", size=6.5, weight="bold", c="#8a3b00", z=z)
    elif t in ("L", "LP", "LX", "LA"):
        ax.add_patch(Circle((x, y), 4.5, fc="#ffe066" if t != "LX" else "#ffc107", ec="#111", lw=0.7, zorder=z))
        if t == "L":
            r.line([(x - 3, y - 3), (x + 3, y + 3)], lw=0.5, z=z + 1)
            r.line([(x - 3, y + 3), (x + 3, y - 3)], lw=0.5, z=z + 1)
    elif t == "LR":
        ax.add_patch(Circle((x, y), 3.0, fc="#ffe066", ec="#111", lw=0.6, zorder=z))
    elif t == "LV":
        ax.add_patch(Rectangle((x - 2, y - 10), 4, 20, fc="#ffe066", ec="#111", lw=0.6, zorder=z))
    elif t == "FAN":
        ax.add_patch(Circle((x, y), 6.5, fc="white", ec="#111", lw=0.7, zorder=z))
        for a in (0, 90):
            r.line([(x - 6 * math.cos(math.radians(a)), y - 6 * math.sin(math.radians(a))),
                    (x + 6 * math.cos(math.radians(a)), y + 6 * math.sin(math.radians(a)))], lw=0.6, z=z + 1)
        ax.add_patch(Circle((x, y), 2.5, fc="#ffe066", ec="#111", lw=0.5, zorder=z + 1))
    elif t == "EF":
        ax.add_patch(Rectangle((x - 5, y - 5), 10, 10, fc="white", ec="#111", lw=0.7, zorder=z))
        ax.add_patch(Circle((x, y), 3.5, fc="none", ec="#111", lw=0.5, zorder=z + 1))
    elif t == "SD":
        ax.add_patch(RegularPolygon((x, y), 6, radius=5.5, fc="#ff8a80", ec="#111", lw=0.6, zorder=z))
        r.text(x, y, "SD", size=3.8, weight="bold", z=z + 1)
    elif t == "TS":
        ax.add_patch(Rectangle((x - 3, y - 4), 6, 8, fc="white", ec="#111", lw=0.6, zorder=z))
        r.text(x, y, "T", size=4.4, weight="bold", z=z + 1)


def sheet_e1(out, pdf):
    sh = MS.Sheet("E-1", "Electrical Plan", scale=64.0, center=(380, 150), min_pt=7)
    r = sh.r
    base(sh)
    E.build()
    devs, cks = E.DEV, E.CIRCUITS
    byid = {dv["id"]: dv for dv in devs}
    shown = {}
    for dv in devs:
        x, y = dv["x"], dv["y"]
        if dv["gang"]:                                   # second switch in a 2-gang box: drawn beside its partner
            A = byid[dv["gang"]]
            dx, dy = x - A["x"], y - A["y"]
            n_ = math.hypot(dx, dy) or 1.0
            x, y = A["x"] + dx / n_ * 8.0, A["y"] + dy / n_ * 8.0
        if dv["t"] in ("RW", "LX", "J") and (y > S.D - 1 or y < 1 or S.L - 1 < x < S.L + 3):     # outside boxes drawn outside the wall line
            x, y = x + (7.0 if S.L - 1 < x < S.L + 3 else 0.0), y + (7.0 if y > S.D - 1 else (-7.0 if y < 1 else 0.0))
        try:
            o_ = E._host(dv["x"], dv["y"])[0]
        except ValueError:
            o_ = "h"
        k_ = 0
        while any(math.hypot(x - a_, y - b_) < 9.0 for (a_, b_) in shown.values()) and k_ < 6:    # keep symbols apart
            x, y = (x + 9.0, y) if o_ == "h" else (x, y + 9.0)
            k_ += 1
        shown[dv["id"]] = (x, y)
        sym(r, dv["t"], x, y)
        if dv["t"] not in ("S", "S3", "SD", "LR", "TS"):
            r.text(x + 7, y - 6, str(dv["ckt"]), size=5.6, c="#0d47a1", z=15, ha="left")
    # switch legs: a dashed arc from each switch to each light it works (the usual electrical-plan convention)
    from matplotlib.patches import FancyArrowPatch
    for dv in devs:
        for i in dv["ctl"]:
            a, b = shown[dv["id"]], shown[i]
            r.ax.add_patch(FancyArrowPatch(a, b, connectionstyle="arc3,rad=0.25", arrowstyle="-", ls=(0, (3, 2)), lw=0.5, color="#8a3b00", zorder=13))
    # panel and meter
    P_, M_ = E.PANEL, E.METER
    r.rect(P_["x0"], P_["face"] - 2.75, P_["x1"], P_["face"], fc="#333", ec="#111", lw=0.6, z=14)
    MS.leader(r, (P_["x0"] + P_["x1"]) / 2, P_["face"] - 1.5, 330, S.D + 75, "200 A PANEL, 40 spaces (hall, north wall)")
    r.rect(M_["x"] - 7, S.D, M_["x"] + 7, S.D + 4, fc="#333", ec="#111", lw=0.6, z=14)
    MS.leader(r, M_["x"], S.D + 4, 140, S.D + 60, "200 A METER-MAIN outside the north wall\n(emergency disconnect); feeder in conduit\nunder the floor to the panel", ha="right")
    sh.head("LEGEND")
    leg = [("R", "Receptacle 15/20 A (number = circuit)"), ("RG", "GFCI receptacle"), ("RW", "Weatherproof GFCI, in-use cover"),
           ("R240", "240 V receptacle (range, dryer)"), ("J", "Junction / disconnect"), ("S", "Switch ($3 = 3-way)"),
           ("L", "Ceiling light"), ("LR", "Recessed light"), ("LP", "Pendant / porch light"), ("FAN", "Ceiling fan with light"),
           ("EF", "Bath exhaust fan"), ("SD", "Smoke/CO alarm, interconnected"), ("TS", "Thermostat")]
    for (t, lab) in leg:
        sym(r, t, sh.X(sh.TB0 + 0.4), sh.Y(sh.y))
        r.text(sh.X(sh.TB0 + 0.65), sh.Y(sh.y), lab, size=6.3, ha="left")
        sh.y -= 0.22
    sh.head("NOTES")
    sh.notes([
        "NEC 2023. Receptacles: no point along a wall more than\n6 ft from one (210.52(A)); counters every 4 ft, within 2 ft\nof each end (210.52(C)); GFCI in kitchen, baths, laundry,\noutside (210.8); AFCI on every 120 V living circuit (210.12).",
        "Tamper-resistant receptacles throughout (406.12).",
        "Combination smoke/CO alarms (photoelectric) in each\nbedroom, the hall outside them and the living room,\nhard-wired, interconnected, battery backup (IRC R314,\nR315: the wood stove is a fuel-burning appliance). 3 ft\nor more from bath doors, registers and fan blades.",
        "Service receptacle within 25 ft of the heat pump and of\nthe air handler (210.63). Disconnects in sight of each.",
        "Bath fans 80 cfm, ducted outdoors (IRC M1505); range\nhood ducted outdoors.",
        "Wiring box to box in the order on E-3. Cables spaced,\nnever bundled: each its own hole and staple (stackers on\nthe chords, 1.2 in. apart in the guarded attic chase), so\nno derating (334.80, 310.15(C)(1)). Splices only in boxes.\nPorch lights (open porches, damp): UF-B, sunlight-\nresistant, one cable per pancake box from the wall-light box.\nDashed arcs: switch to the lights it works; 3-ways 14/3,\nalarm interconnect 14/3. Thermostat 18/8, heat pump\ncontrol 18/2 strapped to the line set (Class 2, 725).",
        "Recessed lights IC-rated and airtight-labelled (2.0 cfm\nor less), gasketed; boxes in outside walls and the\nceiling sealed (IECC R402.4.5). North light with a\nphotocell; ceiling fans on 14/3 (fan and light apart).",
        "Kitchen island: no receptacle; a 3/4 in. conduit from the\ncrawl stubbed into its base to a blank box, for a future\none (210.52(C)(2)).",
        "Closet lights: LED fixtures listed for closet storage\nspace (410.16). Dining pendant box fan-rated (314.27(C)). Porch lights:\n1/2 in. pancake on a 2x block, 6 cu in., one cable, external\nconnector; damp-listed fixtures (410.10(A)).\nOutdoor receptacles WR type; outdoor boxes, meter and\ndisconnect mounted on blocks over the R-panel ribs.",
    ])
    sh.save(out, "E-1_Electrical_Plan", pdf)


def sheet_e2(out, pdf):
    sh = MS.Sheet("E-2", "Panel Schedule and Load", scale=48.0, center=(0, 0), min_pt=7)
    r = sh.r
    devs, cks = E.build_electrical()
    from collections import Counter
    n_dev = Counter(dv["ckt"] for dv in devs)
    slots = E.panel_slots()
    leg = lambda k: "AB"[((k - 1) // 2) % 2]
    legs = lambda c: "A+B" if c["poles"] == 2 else leg(int(slots[c["n"]]))
    rows = [(c["n"], slots[c["n"]], legs(c), c["name"], f"{c['amps']} A {c['poles']}P", c["wire"], c["prot"], n_dev.get(c["n"], 0) or "-", f"{c['va']:,}") for c in cks]
    va_leg = {"A": sum(c["va"] for c in cks if legs(c) == "A"), "B": sum(c["va"] for c in cks if legs(c) == "B")}
    r.text(sh.X(0.8), sh.Y(16.9), f"PANEL SCHEDULE: 200 A main, {E.PANEL_SPACES}-space panel in the hall", size=10, weight="bold", ha="left")
    y = sh.table(["Ckt", "Slot", "Leg", "Serves", "Breaker", "Cable", "Protection", "Devices", "VA"], rows, x0=0.8, y=16.6,
                 widths=[0.45, 0.55, 0.45, 4.0, 0.9, 0.6, 0.9, 0.65, 0.7], size=6.5, rowh=0.2)
    r.text(sh.X(0.8), sh.Y(y - 0.1), f"120 V loads by bus leg: A {va_leg['A']:,} VA, B {va_leg['B']:,} VA (the 240 V loads use both). "
           "Odd slots down the left, even down the right; each row of two is one leg.", size=6.5, ha="left")
    y -= 0.25
    sp = sum(c["poles"] for c in cks)
    r.text(sh.X(0.8), sh.Y(y - 0.1), f"{sp} breaker spaces used + 2 for the surge protector, of {E.PANEL_SPACES}; the rest stay spare (well pump, shop, EV charger later).",
           size=6.5, ha="left")
    lc = E.load_calc()
    r.text(sh.X(0.8), sh.Y(y - 0.6), "SERVICE LOAD (NEC 220.82 optional method, 240 V)", size=10, weight="bold", ha="left")
    sh.table(["", "VA"], [
        ("General lighting 3 VA x 1,792 sq ft + 2 kitchen + 1 laundry circuit", f"{lc['general']:,.0f}"),
        ("Appliances: range, dryer, water heater, dishwasher, refrigerator, hood", f"{lc['appliances']:,.0f}"),
        ("First 10 kVA at 100%", f"{lc['first']:,.0f}"),
        ("Remainder at 40%", f"{lc['rest']:,.0f}"),
        ("Heat pump (MCA 15 A) + 65% of the 5 kW strip (220.82(C)(3))", f"{lc['hvac']:,.0f}"),
        ("Total", f"{lc['total']:,.0f} VA = {lc['amps']:,.0f} A"),
    ], x0=0.8, y=y - 0.9, widths=[5.0, 1.6], size=6.6, rowh=0.2)
    sh.head("SERVICE")
    sh.notes([
        f"Calculated {lc['amps']:.0f} A: a 200 A service leaves\nroom for a shop or well later.",
        "Meter-main outside on the north wall, labelled\nEMERGENCY DISCONNECT, SERVICE DISCONNECT (230.85).\nFeeder: 4/0 Al XHHW-2, 4 wire (#4 Al ground), in 2-1/2 in.\nSchedule 80 PVC on the ground cover under the floor to\nthe panel (Chapter 9 fill under 40%; 310.12).\nGrounds and neutrals separate at the panel.",
        "Surge protective device, Type 2, at the panel (230.67).\nLock-off provisions on the water heater and dishwasher\nbreakers (their disconnects, 422.31). Air handler and heat\npump breakers sized to their nameplate MOCP (440.22); the\nheat pump GFCI breaker listed for its inverter (210.8(F)).",
        "Grounding electrodes (250.50): the continuous #4 bars in\nthe north stem wall footing under the meter are the concrete-\nencased electrode (20 ft and more, 250.52(A)(3)): a #4 bar\ntied to them stubs up inside the stem wall, #4 Cu to the\nmeter-main; plus two ground rods 6 ft apart, #6 Cu.",
        "Utility sets the service point and the meter location:\nconfirm before framing. An underground lateral up the\nwest side is assumed (sleeved under the drive, 12 in. or\nmore from the water line); an overhead drop over the\nroof needs 3 ft of clearance (230.24).",
    ])
    sh.save(out, "E-2_Panel_Schedule_and_Load", pdf)


BOX_NAME = {"R": "Receptacle", "RG": "GFCI receptacle", "RC": "Counter receptacle", "RW": "Outdoor GFCI receptacle, in-use cover",
            "R240": "240 V receptacle", "J": "Junction box", "S": "Switch", "S3": "3-way switch", "L": "Ceiling light", "LR": "Recessed light",
            "LP": "Pendant / porch light", "LX": "Wall light", "LV": "Vanity light", "FAN": "Ceiling fan + light", "EF": "Bath fan",
            "SD": "Smoke / CO alarm", "LA": "Lampholder, pull chain", "TS": "Thermostat"}


def _where(dv, centers):
    t, x, y = dv["t"], dv["x"], dv["y"]
    if t in ("L", "LR", "FAN", "EF", "SD", "LP") and not (t == "LP" and (y < 0 or x > S.L)):
        return "ceiling"
    if t == "LP":
        return "pancake on a block"
    if t == "LA":
        return "rafter by the attic stair"
    if y < 1 or y > S.D - 0.1 or x > S.L:
        side = "south" if y < 1 else ("north" if y > S.D else "east")
        return f"outside, {side} wall"
    try:
        o = E._host(x, y)[0]
    except ValueError:
        return ""
    cx, cy = centers.get(dv["room"], (x, y))
    if o == "h":
        return "south wall" if y < cy else "north wall"
    return "west wall" if x < cx else "east wall"


def sheet_e3(out, pdf):
    """every circuit, box by box in the order the cable is pulled"""
    sh = MS.Sheet("E-3", "Circuit Runs, Box by Box", scale=48.0, center=(0, 0), min_pt=7)
    r = sh.r
    E.build()
    byid = {dv["id"]: dv for dv in E.DEV}
    centers = {rm["name"].capitalize(): ((rm["r"][0] + rm["r"][2]) / 2, (rm["r"][1] + rm["r"][3]) / 2) for rm in options.plan_C().rooms}
    centers.update({"Living": (520.0, 110.0), "Dining": (600.0, 140.0), "Kitchen": (560.0, 320.0), "Hall": (280.0, 189.0)})
    slots = E.panel_slots()
    rows = []
    for c in E.CIRCUITS:
        if c["wire"] == "-":
            continue
        rows.append(("H", f"CIRCUIT {c['n']}  (breaker {c['amps']} A {c['poles']}-pole{' ' + c['prot'] if c['prot'] != '-' else ''}, slot {slots[c['n']]}):  {c['name']}"))
        for k, l in enumerate(E.WIRING[c["n"]]):
            dv = byid[l["b"]]
            frm = "panel" if l["a"] == "panel" else f"{byid[l['a']]['room']} {BOX_NAME[byid[l['a']]['t']].lower()}"
            ht = "ceiling" if dv["t"] in ("L", "LR", "FAN", "EF", "SD", "LP", "LA") else f"{dv['z'] - E.FF:.0f} in."
            def ft_(v):
                a_ = abs(v)
                f_, i_ = int(a_ // 12), round(a_ - 12 * int(a_ // 12))
                if i_ == 12:
                    f_, i_ = f_ + 1, 0
                return f"{'-' if v < 0 and (f_ or i_) else ''}{f_}'-{i_}\""
            what = f"{dv['room']}: {BOX_NAME[dv['t']]}, {_where(dv, centers)}  [{dv['id']} at {ft_(dv['x'])}, {ft_(dv['y'])}]"
            mates = [e for e in E.DEV if e.get("gang") == dv["id"] and e["ckt"] == c["n"]]
            if mates or dv.get("gang"):
                n_g = 1 + sum(1 for e in E.DEV if e.get("gang") == (dv["gang"] or dv["id"]))
                what += f" ({n_g}-gang box)"
            rows.append((f"{k + 1}", what, ht, l["wire"], f"{l['kind']}, from {frm}"))
    rows.append(("H", "CLASS 2 (low voltage, not on a breaker)"))
    rows.append(("1", "Hall: Thermostat, north wall (from the air handler's control board)", "54 in.", "18/8", "thermostat cable"))
    rows.append(("2", "Heat pump outdoor unit (from the air handler)", "-", "18/2", "control, strapped to the line set"))
    blocks, cur = [], []
    RH, HH, FS = 0.185, 0.3, 6.3
    for row in rows:                       # whole circuits per column
        if row[0] == "H" and cur:
            blocks.append(cur)
            cur = []
        cur.append(row)
    blocks.append(cur)
    cols, col, used = [], [], 0.0
    for b in blocks:
        h = sum(HH if r_[0] == "H" else RH for r_ in b)
        if used + h > 16.6 and col:
            cols.append(col)
            col, used = [], 0.0
        col += b
        used += h
    cols.append(col)
    if len(cols) > 4:
        raise ValueError("E-3 runs onto a fifth column")
    pages = [cols[i:i + 2] for i in range(0, len(cols), 2)]
    for pi, page in enumerate(pages):
        if pi:
            sh = MS.Sheet(f"E-{3 + pi}", f"Circuit Runs, Box by Box ({pi + 1} of {len(pages)})", scale=48.0, center=(0, 0), min_pt=7)
            r = sh.r
        for ci, chunk in enumerate(page):
            x0 = 0.45 + ci * 9.25
            y = 17.3
            for row in chunk:
                if row[0] == "H":
                    y -= 0.08
                    r.text(sh.X(x0), sh.Y(y), row[1], size=FS + 0.6, weight="bold", ha="left", c="#0d47a1")
                    y -= HH - 0.08
                    continue
                n_, what, ht, w_, how = row
                r.text(sh.X(x0 + 0.05), sh.Y(y), n_, size=FS, ha="left")
                r.text(sh.X(x0 + 0.3), sh.Y(y), what, size=FS, ha="left")
                r.text(sh.X(x0 + 5.45), sh.Y(y), ht, size=FS, ha="left")
                r.text(sh.X(x0 + 6.0), sh.Y(y), w_, size=FS, ha="left")
                r.text(sh.X(x0 + 6.75), sh.Y(y), how, size=FS - 0.8, ha="left", c="#444")
                y -= RH
            if y < 0.5:
                raise ValueError(f"E-3 column {ci} runs off the sheet ({y:.2f})")
        sh.head("HOW TO READ IT")
        sh.notes([
            "Each circuit starts at its breaker and goes box to box\nin this order (the cable count in a box is the number of\nlines that name it). Heights are to the centre of the box\nabove the finished floor.",
            "Standard heights: receptacles 16 in.; counter and bath\n44 in. (8 in. over the counter); outdoor 18 in.; switches\n48 in.; thermostat 54 in.; porch wall lights 78 in.; vanity\nlights 80 in.; range 8 in.; washer 42 in. and dryer 36 in. (side by side);\nmicrowave-hood 78 in. (inside its cabinet).",
            "\"switched\" = the switch leg from a switch box to its\nlights (14/3 to the ceiling fans, so fan and light can be\nswitched apart); \"3-way travelers\" = 14/3 or 12/3 between the two\n3-way switches; \"alarm interconnect\" = 14/3 alarm to\nalarm (R314.4).",
            "Box fill (314.16): 3-way and 2-gang switch boxes 20.3 in.3\nor more per gang; ceiling fan and dining pendant boxes fan-rated; porch\npancakes one cable each; the east porch wall-light box\n(three cables) 18 cu in. or more. No splices outside boxes.\nSwitch boxes shared by two circuits (living / front\nporch; dining / kitchen / east porch): group each circuit's\nneutral with its hots (200.4(B)).",
            "Every receptacle tamper-resistant; GFCI and AFCI at the\nbreakers as scheduled on E-2.",
        ])
        sh.save(out, f"E-{3 + pi}_Circuit_Runs" if pi else "E-3_Circuit_Runs", pdf)


# ====================================================================== M-1
def sheet_m1(out, pdf):
    sh = MS.Sheet("M-1", "Heating and Cooling", scale=64.0, center=(380, 180), min_pt=7)
    r = sh.r
    base(sh)
    E.build_hvac()
    col = {"SUP": "#1565c0", "RET": "#2e7d32", "EXH": "#757575", "DRY": "#8d6e63", "LS": "#8e24aa"}
    for du in E.DUCTS:
        if abs(du["p0"][0] - du["p1"][0]) < 0.01 and abs(du["p0"][1] - du["p1"][1]) < 0.01:
            continue
        r.line([du["p0"][:2], du["p1"][:2]], c=col[du["sys"]], lw=max(0.8, du["d"] * 0.28), z=6)
        if "trunk" in du["desc"]:                   # trunk sizes
            r.text((du["p0"][0] + du["p1"][0]) / 2, du["p0"][1] + 9, f"{du['d']}\"", size=5.8, c="#0d47a1", weight="bold", z=15)
        if du["sys"] == "EXH" and "roof cap" in du["desc"]:
            r.ax.add_patch(Circle(du["p1"][:2], 4.0, fc="white", ec="#757575", lw=0.8, zorder=14))
            r.text(du["p1"][0] + 6, du["p1"][1], "CAP", size=5.0, c="#555", z=15, ha="left")
    for (room, x, y, dd, cfm) in E.REGISTERS:
        r.rect(x - 6, y - 4, x + 6, y + 4, fc="white", ec="#1565c0", lw=0.8, z=14)
        r.text(x, y - 11, f"{dd}\" {cfm}", size=5.6, c="#0d47a1", z=15)
    for (nm, a_, b_, dj) in E.JUMPERS:
        for (x, y) in (a_, b_):
            r.rect(x - 7, y - 7, x + 7, y + 7, fc="white", ec="#2e7d32", lw=0.9, z=14)
            r.text(x, y, "RJ", size=5.0, weight="bold", c="#2e7d32", z=15)
        r.text((a_[0] + b_[0]) / 2 + 30, (a_[1] + b_[1]) / 2 - 14, f"{dj}\" return jumper (attic)", size=5.2, c="#2e7d32", z=15)
    for (nm, o_, c_, x) in E.TRANSFERS:
        r.rect(x - 7, c_ - 3, x + 7, c_ + 3, fc="white", ec="#2e7d32", lw=0.9, z=14)
        r.text(x, c_ + (9 if nm == "Bedroom 3" else -9), "TG", size=5.0, weight="bold", c="#2e7d32", z=15)
    rx, ry, rw, rl = E.RETURN
    r.rect(rx - rl / 2, ry - rw / 2, rx + rl / 2, ry + rw / 2, fc="white", ec="#2e7d32", lw=1.0, z=14)
    bx0, by0, bx1, by1, _bz = E.BULKHEAD
    r.rect(bx0, by0, bx1, by1, fc="none", ec="#555", lw=0.7, ls=(0, (4, 2)), z=13)
    r.text(rx, ry, "RA", size=5, weight="bold", c="#2e7d32", z=15)
    a = E.AH["box"]
    r.rect(a[0], a[1], a[3], a[4], fc="#cfd8dc", ec="#111", lw=0.8, z=14)
    r.text((a[0] + a[3]) / 2, (a[1] + a[4]) / 2, "AH", size=5.5, weight="bold", z=15)
    h = E.HP["box"]
    r.rect(h[0], h[1], h[3], h[4], fc="#cfd8dc", ec="#111", lw=0.8, z=14)
    r.text((h[0] + h[3]) / 2, (h[1] + h[4]) / 2, "HP", size=5.5, weight="bold", z=15)
    MS.leader(r, (a[0] + a[3]) / 2, a[4], 300, 470, "AIR HANDLER (upflow) beside the water heater on its return stand;\nsupply and return in a DROPPED CEILING (dashed, about 7'-6\") to where\nthe attic is high enough, then up into it")
    MS.leader(r, (h[0] + h[3]) / 2, h[4], 560, S.D + 100, "HEAT PUMP on a pad behind the kitchen, 30 in. off\nthe wall (pad 27 in.), clear of every window; line set under the floor")
    MS.leader(r, 160, 228, 40, -70, "SUPPLY TRUNKS in the attic, above the insulation, stepping\n14-12-10 in. east and 10-8 in. west; R-8 flex branches to\nceiling registers (size\" and cfm under each)", ha="right")
    MS.leader(r, rx, ry, 300, -110, f"RETURN FILTER GRILLE {rw} x {rl} in the hall ceiling; 16 in.\nR-8 duct over the trunks and down into the dropped ceiling,\nthen beside the water heater into the side of the stand")
    sh.head("EQUIPMENT")
    sh.table(["", ""], [
        ("Heat pump", "2-1/2 ton, variable speed, SEER2 16+ / HSPF2 8+;\nMCA about 15 A, MOCP 25 A (nameplate rules)"),
        ("Air handler", "multi-position upflow, ECM, about 875 cfm;\nMCA about 32 A with the strip, MOCP 35 A"),
        ("Back-up heat", "5 kW strip (staged)"),
        ("Supply", f"{sum(rg[4] for rg in E.REGISTERS):,} cfm, {len(E.REGISTERS)} registers"),
        ("Return", "20 x 30 filter grille, hall ceiling (MERV 8, 1 in.);\nmaster jumper RJ 12 in.; bedroom grilles TG"),
        ("Ducts", "attic, R-8, above the insulation, sealed"),
        ("Ventilation", "master bath fan, continuous 60 cfm"),
    ], widths=[1.3, 3.1], header=False, size=6.4)
    sh.head("NOTES")
    sh.notes([
        "Size by Manual J / S and lay out by Manual D before\nbuying (IRC M1401.3). This envelope (U 0.30 windows,\nR-49, porch shade) estimates about 20-24k Btu/h: a\n2-1/2 ton variable-speed unit at about 350 cfm per ton\n(better dehumidifying than an oversized 3 ton).",
        "All ducts in the attic above the insulation (trunk\nbottoms about 20 in. over the drywall, on the R-49),\nmastic-sealed; duct test 72 cfm25 or less (N1103.3). No ducts in the crawl or in\noutside walls. Air handler in the laundry: 30 in. clear\nin front; its heat-kit breakers are its disconnect.",
        "Whole-house ventilation (M1505.4, R303.4): the master\nbath fan is continuous-rated, 60 cfm continuous / 80 cfm\nboost (2.8 cfm/W or better, IECC R403.6.2), on a controller\n(Table M1505.4.3(1): 60 cfm, 3 bedrooms); hall bath fan\n80 cfm. Airflow tested at the end (R403.6.3). Seal the\nfloor plane well so it doesn't pull crawl air in.",
        "Wood stove: fit the maker's outside combustion-air kit.\nRange hood 400 cfm or less (no makeup air needed,\nM1503.6), smooth metal duct with a backdraft damper.",
        "Return paths (one central return): master suite by a\n12 in. insulated jumper duct through the attic (RJ, ceiling\ngrilles); bedrooms 2 and 3 by through-wall transfer grille\npairs (TG: 14 x 6, high on the bedroom side, low on the\nhall side, the stud bay lined with a sealed sheet-metal\nsleeve boot to boot: no bare cavity as a duct, R403.3); every door undercut 3/4 in.",
        "Bath fans and the 6 in. range hood to roof caps.\nDryer: transition behind it and past its north end to a\nfloor box, then 4 in. rigid metal in the joist bay north out the\nrim to a hooded cap 27 in. above grade, 23 ft from the\nheat pump; about 9 ft of rigid duct, two elbows and an\noffset, about 18 ft equivalent (M1502.4.5.1: 35 ft).",
        "Condensate trapped and piped to daylight; float switch\non the air handler's secondary drain port (M1411.3.1).\nLine set about 38 ft, high in the joist bays, dipping under\nG3 and to its stem-wall sleeve: adjust the charge per the maker.\nSide-by-side washer and dryer on the wet wall, south of\nthe water heater, so the 30 in. space in front of the air\nhandler stays clear (M1305.1); laundry door 2'-6\".",
    ])
    sh.save(out, "M-1_Heating_and_Cooling", pdf)


def main(out):
    os.makedirs(out, exist_ok=True)
    with PdfPages(os.path.join(out, "MEP_Option_C.pdf")) as pdf:
        sheet_p1(out, pdf)
        sheet_p2(out, pdf)
        sheet_e1(out, pdf)
        sheet_e2(out, pdf)
        sheet_e3(out, pdf)
        sheet_m1(out, pdf)
    print("wrote", out)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "plans/mep")
