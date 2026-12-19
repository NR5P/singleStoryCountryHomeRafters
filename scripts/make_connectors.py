"""S-7 Connectors and Fastening: every metal connector in the board-by-board model (where it goes and how many), the nailing
schedule (IRC 2021 Table R602.3(1) and the parts this house uses), and the results of the clash check.

Run:  ../.venv/bin/python make_connectors.py [out_dir]      (default plans/structure)
"""
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import matplotlib  # noqa: E402
matplotlib.use("Agg")

import make_structure as MS  # noqa: E402
import model as MD  # noqa: E402
import structure as S  # noqa: E402
import check_clashes as CC  # noqa: E402

KEY = {  # nom: (mark, colour, what it does, fasteners)
    "5/8 J-bolt": ("N", "#111111", f"Anchor bolt {S.BOLT_D * 8:.0f}/8 x 10 in. J-bolt, 7 in. into the grouted bond beam: 2x8 PT sill to the stem wall, @ {S.BOLT_OC / 12:.0f} ft and 10 in. from each sill end; one in each crawl door's grouted jamb cell, none over a door (S-2)",
                   "nut, 3 x 4-1/2 x 0.229 slotted plate washer to within 1/2 in. of the sheathed face (SDPWS 4.4)"),
    "Simpson H2.5A": ("H", "#d62728", "Hurricane tie H2.5A: each house rafter's seat to the wall plate, on the face away from its ceiling joist (the front porch rafters hang in LSSRZ hangers, which take their uplift)",
                      "5-8d x 1-1/2 into the rafter, 5-8d x 1-1/2 into the plate"),
    "Simpson H10A": ("h", "#ff9896", "Hurricane tie H10A: each end of every truss on the east porch LVL beams (end-zone uplift, about 730 lb; H10A 1,140 lb)",
                     "9-10d x 1-1/2 into the truss, 9-10d x 1-1/2 into the beam"),
    "Simpson H2.5AZ": ("Z", "#ff7f0e", "Hurricane tie H2.5AZ (ZMAX, for PT): each floor joist end on the sill (front and back stem walls), joist to sill",
                       "5-8d x 1-1/2 HDG each way"),
    "Simpson A35": ("A", "#2ca02c", "Framing angle A35: the west gable frame to the wall plate every 24 in.; the east gable frame to the east wall plate every 16 in. (roof shear, S-5); both joists beside each drain that crosses G2 / G3 (in place of the blocking); 2 at each porch girder end that butts a post",
                    "12-8d x 1-1/2 (6 each leg)"),
    "Simpson MSTA36": ("S", "#1f77b4", "Strap MSTA36: each ceiling joist splice over a bearing wall or the great room beam, one on each face (the rafter tie runs on across the joint)",
                       "every hole, 10d x 1-1/2 into each joist"),
    "Simpson CS16": ("D", "#17becf", "Coil strap CS16, 36 in.: over each great room beam pocket, tying the cut top plates across (R602.6.1)",
                     "10d each side of the pocket, every hole within 12 in."),
    "Simpson ABU66Z": ("B", "#8c564b", "Post base ABU66Z: each front porch post on its pier, on a 5/8 in. HDG headed anchor bolt cast 15 in. into the 16 in. pier, tied to its verticals (wind uplift; the girders butt the post)", "12-16d HDG"),
    "Simpson HDU5-SDS2.5": ("W", "#6a1b9a", f"Hold-down {S.HOLDDOWN} (HD1, HD8): on the west face of each porch beam's 3-ply post in the east house corners, on the 5/8 in. rod ({S.HOLDDOWN_CAP:,.0f} lb allowable; S-5, F-2 1A)",
                            "14 SDS 1/4 x 2-1/2 into the post; nut and washer on the rod"),
    "Simpson HDU2-SDS2.5": ("V", "#b05fd6", f"Hold-down {S.HD_SEG} (HD2-HD7): the east wall's shear-segment end posts beside its 3 openings, on the 5/8 in. rod ({S.HD_SEG_CAP:,.0f} lb allowable; S-1, S-5)",
                            "6 SDS 1/4 x 2-1/2 into the post; nut and washer on the rod"),
    "5/8 all-thread": ("R", "#393b79", "Hold-down rod 5/8 in. all-thread, 2 pieces a rod: the lower cast in the footing (nut on a plate washer 5 in. up), up a grouted cell; the upper in after the wall is up (F-2 1A)",
                       "heavy hex nut + 2-1/2 sq. plate washer cast in; nut on the HDU"),
    "5/8 coupler nut": ("O", "#17a589", "Coupler nut 5/8 in.: joins each rod's two pieces, 2 in. under the subfloor (F-2 1A)",
                        "each piece threaded half way in"),
    "Simpson CBSQ66-SDS2": ("Q", "#c49c94", "Column base CBSQ66-SDS2: the two east porch corner posts, cast into the top of the 16 in. pier (end-zone uplift about 2,620 lb; the ABU66Z's 2,300 lb is short)", "SDS 1/4 x 2-1/2 screws per catalogue"),
    "Simpson LCE4": ("C", "#9467bd", "Post cap LCE4, two per post, on the post faces the beam runs across: east porch on the LVL and its 2 in. filler; front porch on the beam's 1-1/4 in. fillers", "14-16d HDG each"),
    "Simpson CMST12": ("M", "#8c564b", "Coil strap CMST12, 30 in.: each east porch LVL end down onto its 3-ply corner post, outside face (porch uplift, S-5)", "every hole on the LVL, the same number into the post, 16d sinkers"),
    "Simpson LSTA36": ("T", "#e377c2", "Strap LSTA36: each east porch LVL beam to the long wall's top plates (outside face, under the sheathing)", "12-10d each end"),
    "Simpson 1212L": ("t", "#f7b6d2", "Flat L strap 1212L on top of the plates: the east wall's top plate to the porch beam end, both east corners (before the roof framing)", "10-10d x 1-1/2"),
    "Simpson LSTA18": ("J", "#aec7e8", "Strap LSTA18: across each pair of floor joists butted over G2 / G3 (where they can't lap); and over the ridge board at every rafter pair (the ridge strap, R802.4.6)", "7-10d x 1-1/2 each end"),
    "Simpson CMSTC16": ("K", "#98df8a", "Coiled strap CMSTC16: down each house corner on the long wall's face, corner studs to the rim (wind uplift); the rim to the sill is the OSB's uplift nailing, which laps the sill (S-5)", "25-10d above, 12-10d into the rim"),

    "Simpson LSTA24": ("g", "#6b6ecf", "Strap LSTA24: west gable, each gable stud to the wall stud under it across the plate line (outside face, under the sheathing)", "6-10d x 1-1/2 each side of the joint"),
    "Simpson LSSRZ": ("U", "#bcbd22", "Sloped rafter hanger LSSRZ (ZMAX): each front porch rafter at the ledger and at the flush beam", "per catalogue, every hole"),
    "Simpson LUC26Z": ("u", "#dbdb8d", "Concealed-flange hanger LUC26Z (confirm the 2x8 fit with Simpson): the porch edge joists that stop at a corner post", "per catalogue"),
    "FastenMaster LedgerLOK 5": ("L", "#7f7f7f", "LedgerLOK 5 in. screws: front porch ledger, 2 into every stud, king and cripple it crosses (3 in. apart), never into a bay", "-"),
}
NAILS = [
    ("Floor", "Joist to sill or girder", "3-8d toe nail (and an H2.5AZ at the sill)"),
    ("", "Rim joist to sill", "8d toe nail @ 6 in. (the OSB lapped onto the sill takes the uplift)"),
    ("", "Joists lapped over G2 / G3", "3-16d face nail through the lap (butted pairs: LSTA18)"),
    ("", "Blocking over girders to joists", "2-8d toe nail each end; 3-16d to the girder"),
    ("", "Rim joist to joist ends", "3-16d end nail"),
    ("", "Built-up girder plies (3) 2x12", "2 rows 20d at 32 in. staggered, 2-20d at ends and each splice"),
    ("", "3/4 T&G subfloor to joists", "8d ring shank 6 in. edges / 12 in. field + subfloor adhesive"),
    ("Walls", "Bottom plate to joist or rim", "16d at 16 in. (2 per 16 in. at braced panels)"),
    ("", "Stud to plate", "2-16d end nail or 4-8d toe nail"),
    ("", "Double top plate", "16d at 16 in. face nail; laps 24 in. min. with 8-16d each side"),
    ("", "Top plates at corners and partitions", "2-16d face nail at each lap"),
    ("", "King, jack, corner and built-up studs", "16d at 24 in. face nail"),
    ("", "Header (2) 2x10 + foam", "16d at 16 in. each edge, through both plies"),
    ("", "7/16 OSB wall sheathing (uplift + shear)", "8d common 3 in. o.c. into the top plates, rim and sill; 6 in. other edges, 12 in. field (SDPWS 4.4)"),
    ("", "East wall OSB (shear wall, S-5)", "8d common 4 in. o.c. on every vertical panel edge (3 in. at plates, rim, sill); 12 in. field"),
    ("", "West gable sheathing at the plate line", "LSTA24 at each gable stud; gable OSB edges 8d at 6 in. into the chord and studs"),
    ("Roof", "Rafter to plate", "3-16d toe nails (R602.3(1)) + an H2.5A"),
    ("", "Ceiling joist to rafter at the heel (rafter tie)", "6-16d common (IRC Table R802.5.2, 6/12, 32 ft span, 16 in. o.c.)"),
    ("", "Ceiling joist to plate", "3-8d toe nails"),
    ("", "Ceiling joist splice over a bearing line", "butt joint centred on the plate or beam; MSTA36 each face"),
    ("", "Rafter to ridge board", "3-16d end nail or 4-8d toe nail; LSTA18 over the ridge at each pair"),
    ("", "Great room beam to its posts", "beam bears 3-1/2 in.; 2 - 1/4 x 6 in. structural screws down into each post"),
    ("", "Porch truss to LVL beam", "H10A each end + 2-16d toe nails (truss maker's notes); permanent bracing per the truss maker"),
    ("", "Gable bracing (BCSI-B3), all three gables", "2x6 strongback flat on a 2x4 scab at each stud, 3-16d; diagonals @ about 4 ft, 4-16d each end; laterals 2-16d per joist"),
    ("", "Openings in the ceiling joists (2) 2x10 headers", "in face-mount joist hangers (LUS210) each end; plies 16d at 12 in."),
    ("", "5/8 roof sheathing", "8d common 6 in. edges / 12 in. field; 6 in. field within 4 ft of gable ends"),
    ("", "R-panel roofing and siding", "#10 x 1-1/2 wood-grip screws with washers, pattern per the panel maker"),
    ("Porches", "Rafter to ledger and beam", "LSSRZ sloped hangers; ledger: 2 LedgerLOKs into every stud, king and cripple"),
    ("", "Deck boards (5/4 x 6 PT)", "2 coated deck screws at each joist"),
    ("Hardware", "Every Simpson part", "the exact nails or SD screws the catalogue lists, every hole"),
]


def main(out):
    os.makedirs(out, exist_ok=True)
    M = MD.build()
    res = CC.check(M, verbose=False)
    hw = [m for m in M if m["group"].startswith("Hardware/") and m["nom"] in KEY]
    cnt = Counter(m["nom"] for m in hw)
    cnt["Simpson 1212L"] //= 2                       # each L strap is modelled as its two legs
    sh = MS.Sheet("S-7", "Connectors and Fastening", scale=64.0, center=(537.6, -121.6), min_pt=7.0)
    r = sh.r
    # ---- plan: house and porches, truss lines, interior walls, every connector as a coloured mark
    MS.outline(r, faint=False)
    for x in list(S.RAFTER_XS) + [t["x"] for t in S.trusses()]:
        r.line([(x, 0), (x, S.D)], c="#cfcfcf", lw=0.4, z=2)
    for m in M:
        if m["group"].startswith("Walls/Interior") and m["name"] == "Top plate" and m["min"][2] > S.PLATE - 2:
            r.rect(m["min"][0], m["min"][1], m["max"][0], m["max"][1], fc="#bbbbbb", ec="#999", lw=0.3, z=2)
    for m in hw:
        mk, col = KEY[m["nom"]][:2]
        if "min" in m:
            cx, cy = (m["min"][0] + m["max"][0]) / 2, (m["min"][1] + m["max"][1]) / 2
        else:                                        # a rod or coupler (tube): its plan point, set off so it shows beside the HDU
            cx, cy = m["p0"][0] - (12.0 if m["nom"] == "5/8 coupler nut" else 6.0), m["p0"][1]
        r.rect(cx - 2.6, cy - 2.6, cx + 2.6, cy + 2.6, fc=col, ec=col, lw=0.2, z=6)
    r.text(sh.X(0.8), S.D + 24, "WHERE EVERY CONNECTOR GOES (from the model; one square per part)", size=10, weight="bold", ha="left")
    sh.north(x=17.9, y=16.4)
    # scale bar under the house, west of the front porch (the schedule below runs to the foot of the sheet)
    sx, sy = sh.X(1.2), sh.Y(10.05)
    for i in range(4):
        r.rect(sx + i * 48, sy, sx + (i + 1) * 48, sy + 0.07 * sh.scale, fc="#222" if i % 2 == 0 else "white", ec="#222", lw=0.5, z=9)
    for i, lab in enumerate(["0", "4'", "8'", "12'", "16'"]):
        r.text(sx + i * 48, sy + 0.2 * sh.scale, lab, size=6)
    r.text(sx, sy - 0.16 * sh.scale, "SCALE 3/16\" = 1'-0\" (plan above)", size=6.5, ha="left")
    # legend beside the plan
    for i, (nom, (mk, col, what, nails)) in enumerate(KEY.items()):
        x = sh.X(14.25)
        y = sh.Y(16.0 - 0.29 * i)
        r.rect(x, y - 4, x + 9, y + 5, fc=col, ec=col, lw=0.2, z=6)
        r.text(x + 16, y, f"{nom.replace('Simpson ', '').replace('FastenMaster ', '')}  x {cnt.get(nom, 0)}", size=7.5, ha="left")
    # ---- schedule tables
    n_sh = sum(1 for f_ in S.footings() if f_["kind"] == "house")
    n_sad = n_sh + sum(1 for f_ in S.footings() if f_["kind"] != "house" and not f_.get("uplift"))
    rows = [(nom.replace("Simpson ", "Simpson\n").replace("FastenMaster ", "FastenMaster\n"), str(cnt.get(nom, 0)), what_wrap(what, 84), what_wrap(nails, 34))
            for nom, (mk, col, what, nails) in KEY.items()]
    rows += [("Steel nail plate\n1-1/2 x 3, 16 ga", str(len(res["plates"])), what_wrap("Over every bored hole closer than 1-1/4 in. to a stud face: cables (NEC 300.4(A)) and PEX", 84), "4-8d or the plate's prongs"),
             ("16 ga strap\n1-1/2 x 16", str(len(res["straps"])), what_wrap("Across a top plate bored more than half its width (vent stack, drains: R602.6.1)", 84), "8-10d each side of the hole"),
             ("Girder saddle\n3/16 HDG", f"{n_sad}", what_wrap(f"Each girder on its pier ({n_sh} house, {n_sad - n_sh} porch; the porch post piers take ABU66Z bases at the front, CBSQ66-SDS2 at the east corners). Inside width 4-7/8 in. for the 3-ply house girders, 3-1/4 in. for the 2-ply porch girders, HDG shims to fill; set on non-shrink grout to the laser at its datum elevation (S-1)", 84), "2 - 1/2 in. through-bolts")]
    y = 8.9
    r.text(sh.X(0.8), sh.Y(y + 0.3), "CONNECTOR SCHEDULE", size=10, weight="bold", ha="left")
    y = sh.table(["Part", "Qty", "Where", "Fasteners"], rows, x0=0.8, y=y, widths=[1.25, 0.38, 5.05, 2.05], size=6.0, rowh=0.16)
    r.text(sh.X(10.0), sh.Y(9.2), "NAILING SCHEDULE (IRC 2021 Table R602.3(1) unless noted)", size=10, weight="bold", ha="left")
    yn = sh.table(["", "Connection", "Nailing"], NAILS, x0=10.0, y=8.9, widths=[0.7, 2.6, 5.3], size=6.0, rowh=0.19)
    r.text(sh.X(10.0), sh.Y(yn - 0.12), "Nails: 16d = 3-1/2 x .162 common or 3-1/4 x .131 gun nail; 8d = 2-1/2 x .131 common or 2-3/8 x .113 gun nail; 10d = 3 x .148.",
           size=6.0, ha="left")
    r.text(sh.X(10.0), sh.Y(yn - 0.30), "Gun nails at the closer spacing IRC Table R602.3(1) gives for them. HDG or stainless in contact with PT lumber (R317.3).",
           size=6.0, ha="left")
    # ---- title block
    sh.head("CLASH CHECK")
    sh.notes([
        f"Every pipe, duct and cable in the model ({res['runs']}\nruns) was checked against every board: no run\npasses through a girder, rafter, joist, header,\nbeam, post or another run.",
        f"{res['ok']} bored holes are inside the code limits\n(studs 40% bearing / 60% other, joists 1/3 of depth\nand 2 in. from the edges, R602.6 and R502.8).",
        f"{len(res['plates'])} holes get a nail plate; {len(res['straps'])} top plates get a strap.",
        "Where a drain crosses G2 or G3 the blocking over\nthe girder is left out and both joists get an A35\n(lateral support per R502.7).",
        "Rafters and ceiling joists are never notched or\nbored for the systems; ducts go up through framed\nopenings, cables run along the joist faces.",
    ])
    sh.head("WIND LOAD PATH")
    sh.notes([
        f"115 mph, exposure C (open country). Roofing screws\nto sheathing to rafters; H2.5A at every rafter;\nthe wall OSB runs from the top plate over the rim to\nthe sill bottom, nailed as uplift sheathing (SDPWS\n4.4, schedule above); CMSTC16 at the corners; H2.5AZ\njoist to sill; {S.BOLT_D * 8:.0f}/8 in. J-bolts @ {S.BOLT_OC / 12:.0f} ft into the stem\nwall (S-5). G2 / G3 in saddles bolted to the piers.",
        "Porches: H10A at the porch trusses, H2.5A at the\nfront rafters, LCE4 caps, ABU66Z bases (CBSQ66-SDS2\nat the east corners); each post's footing outweighs\nits uplift (S-5). East porch beams sit on 3-ply posts\nin the wall corners, strapped to the plates. Ledger\nflashed over the top (R703.4).",
        "Sideways: roof to the end walls (A35s @ 16 in. at the\neast gable frame), OSB shear walls; gable ends braced\n(BCSI-B3) and strapped at the plate line.",
    ], start=6)
    sh.head("WOOD STOVE AND CHIMNEY")
    sh.notes([
        "Listed Class A chimney: insulated wall thimble in the\nstud bay x 34'-0-3/4\" to 35'-11-1/4\", flat 2x6 header\nand sill around it; tee with support bracket and a wall\nband into flat 2x6 blocking (S-6); 2 in. to all framing.",
        f"Top {S.CHIM_TOP / 12:.1f} ft above grade: 3 ft over the eave and\n2 ft over the roof 10 ft away (3-2-10 rule); one roof\nbrace kit 5 ft up. It passes through the south eave\noverhang where one rafter tail is cut off: S-3, detail 1.",
    ], start=9)
    sh.fig.savefig(os.path.join(out, "S-7_Connectors_and_Fastening.pdf"))
    sh.fig.savefig(os.path.join(out, "S-7_Connectors_and_Fastening.png"), dpi=100)
    print("wrote S-7;", dict(cnt), "plates", len(res["plates"]), "straps", len(res["straps"]), "problems", len(res["problems"]))


def what_wrap(s, n):
    words, lines, cur = s.split(), [], ""
    for w in words:
        if len(cur) + len(w) + 1 > n:
            lines.append(cur)
            cur = w
        else:
            cur = (cur + " " + w).strip()
    lines.append(cur)
    return "\n".join(lines)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "plans", "structure"))
