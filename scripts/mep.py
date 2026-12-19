"""Plumbing, electrical and heating/cooling for Option C. Positions in house inches (x east, y north, z above grade).

Design rules the routes follow (IRC 2021 / NEC 2023):
  * Drains under the floor in the crawl space. The main runs east-west between girders G3 and G4 (parallel to them, so it never
    crosses one) in a bedded trench, as does the hall bath branch. The branches run directly under the two 2x6 plumbing walls (an LVL under each
    wall's west edge, the rest open below) and pass the girder lines where the blocking is replaced by A35s (never through a
    girder). 1/8 in. per ft on 3 in. and larger, 1/4 in. per ft on smaller (P3005.3).
  * One vent stack through the roof, in the wet wall between the master bath and the laundry; every other vent rises straight
    up a plumbing wall off its drain and joins it in the attic. The kitchen sink uses an air admittance valve (P3114).
  * Water: PEX home runs from a manifold in the mechanical closet; supply lines run below the joists east-west and up in the
    joist bays north-south, like the drains.
  * Ducts in the attic above the ceiling insulation; the air handler stands beside the water heater at the laundry's north end; its ducts run in a dropped ceiling there, the return grille in the hall ceiling.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import structure as S  # noqa: E402

FF = S.FF
ZJ = S.Z_PIER + S.GIR_D          # bottom of floor joists (23.25)
ZA = S.PLATE + S.BC              # top of the ceiling joists: attic floor (149.625)
CEIL = FF + S.WALL_H - 0.625     # finished ceiling (about 140)
L, D = S.L, S.D

# where the house sits on the lot (feet, lot coordinates: u along the road fence west to east, v from the road fence north)
SITE_ORIGIN = (70.0, 112.0)                     # the south-west corner of the house walls: the cabin's spot, 4 ft further east
TANK_SITE = (130.0, 163.0)                      # existing septic tank (owner-marked, same as the cabin)
TANK = ((TANK_SITE[0] - SITE_ORIGIN[0]) * 12.0, (TANK_SITE[1] - SITE_ORIGIN[1]) * 12.0)

OD = {'4" PVC': 4.5, '3" PVC': 3.5, '2" PVC': 2.375, '1-1/2" PVC': 1.9, '3/4" PEX': 0.875, '1/2" PEX': 0.625, '1" PEX': 1.125,
      '3/4" PVC': 1.05, '3/4" CPVC': 0.875}

PIPES = []          # dict(sys, size, p0, p1, desc)
FIX = []            # plumbing fixtures


def seg(sys_, size, p0, p1, desc):
    PIPES.append(dict(sys=sys_, size=size, p0=tuple(round(v, 2) for v in p0), p1=tuple(round(v, 2) for v in p1), desc=desc))


def poly(sys_, size, pts, desc):
    for a, b in zip(pts[:-1], pts[1:]):
        seg(sys_, size, a, b, desc)


# ====================================================================== fixtures
# name, fixture point, (hot, cold), trap size, DFU (IRC Table P3004.1); stubs: where each supply comes up (x, y, top z, in a wall?)
FIXTURES = [
    dict(n="Master toilet", x=93.25, y=302.0, hc=(0, 1), trap='3" PVC', dfu=3, room="Master bath", stubs={"C": (87.0, 296.0, FF + 6, False)}, zb=21.5),
    dict(n="Master lav 1", x=160.0, y=289.0, hc=(1, 1), trap='1-1/2" PVC', dfu=1, room="Master bath",
         stubs={"H": (161.8, 284.0, FF + 18, False), "C": (163.0, 294.0, FF + 18, False)}),
    dict(n="Master lav 2", x=160.0, y=319.0, hc=(1, 1), trap='1-1/2" PVC', dfu=1, room="Master bath",
         stubs={"H": (165.6, 314.0, FF + 18, False), "C": (166.8, 324.0, FF + 18, False)}),
    dict(n="Master shower", x=92.0, y=359.0, hc=(1, 1), trap='2" PVC', dfu=2, room="Master bath",
         stubs={"H": (78.0, 357.5, FF + 44, True), "C": (79.6, 360.5, FF + 44, True)}, xr=(86.6, 88.4), zb=21.5),
    dict(n="Hall tub/shower", x=182.5, y=89.0, hc=(1, 1), trap='2" PVC', dfu=2, room="Bath 2",
         stubs={"H": (174.0, 90.5, FF + 30, True), "C": (175.9, 88.0, FF + 30, True)}, bay=(181.0, 182.2), zb=24.8),
    dict(n="Hall toilet", x=189.0, y=120.0, hc=(0, 1), trap='3" PVC', dfu=3, room="Bath 2", stubs={"C": (195.0, 124.0, FF + 6, False)}),
    dict(n="Hall lav", x=187.0, y=150.75, hc=(1, 1), trap='1-1/2" PVC', dfu=1, room="Bath 2",
         stubs={"H": (197.0, 146.0, FF + 18, False), "C": (199.0, 155.0, FF + 18, False)}),
    dict(n="Washer box", x=175.5, y=271.5, hc=(1, 1), trap='2" PVC', dfu=2, room="Laundry",
         stubs={"H": (174.3, 271.5, FF + 42, True), "C": (176.0, 271.5, FF + 42, True)}, wall=True),       # behind the washer (side-by-side pair)
    dict(n="Kitchen sink + dishwasher", x=648.0, y=300.0, hc=(1, 1), trap='1-1/2" PVC', dfu=3, room="Kitchen",
         stubs={"H": (644.0, 292.0, FF + 18, False), "C": (652.0, 292.0, FF + 18, False)}),
    dict(n="Refrigerator ice maker box", x=452.0, y=377.5, hc=(0, 1), trap=None, dfu=0, room="Kitchen", stubs={"C": (450.0, 380.5, FF + 40, True)}),
    dict(n="Water heater 50 gal electric", x=190.5, y=364.0, hc=(0, 1), trap=None, dfu=0, room="Laundry", stubs={}),
    dict(n="Sillcock, north (garden)", x=150.0, y=384.0, hc=(0, 1), trap=None, dfu=0, room="Outside", stubs={"C": (150.0, 380.5, FF + 18, True)}),
    dict(n="Sillcock, east porch", x=672.0, y=200.0, hc=(0, 1), trap=None, dfu=0, room="Outside", stubs={"C": (667.75, 200.0, FF + 18, True)}),
    dict(n="Sillcock, south (front)", x=376.0, y=0.0, hc=(0, 1), trap=None, dfu=0, room="Outside", stubs={"C": (376.0, 3.5, FF + 18, True)}),
]
MANIFOLD = (178.75, 334.5, FF + 33.0)          # hot and cold PEX manifolds on the wet wall at the laundry's north end, main shut-off beside them
MANIFOLD_BOX = (177.25, 321.5, FF + 27.0, 180.25, 349.0, FF + 39.0)
SERVICE_IN = (176.0, D + 12.0, -14.0)          # water service, 14 in. deep, passes through its sleeve in the north stem wall and rises inside it
RISER = (178.5, 312.0)                         # service comes up in the closet's south-west corner, against the wet wall: shut-off,
                                               # then along the wall under the manifold box (the heater's working space stays clear)
WH_C = (190.5, 364.0)                          # water heater centre (50 gal, 22 in. dia): its 26 in. pan clear of the wet and north walls

# ====================================================================== drains (DWV) and vent
Y_MAIN = 320.0
X_HEAD = 66.0
Y_OUT = D + 16.0         # 3 to 4 in. increaser and the two-way cleanout, outside the north stem wall            # head of the main (its cleanout rises here, by the west crawl door between G3 and G4)
X_TURN = 610.0           # the main turns north here, to its sleeve in the north stem wall (footing stepped down there)
Z_PEX = 25.8             # PEX in the joist bays (bored holes centred 2 in. clear of the joist edges)
Z_VB = 27.4              # small vents bored through joists


def z_main(x):
    """centre of the 3 in. main: in a bedded trench in the crawl, 4 in. below grade at its head (x 79), falling 1/8 in. per ft
    east, so nothing rests on the ground cover and the hall bath branch (under girders G2 and G3) falls into it"""
    return -4.0 - (x - 79.0) / 12.0 * 0.125


# cleanouts at the heads of the main and of the hall bath branch: the crawl is under 24 in. high, so each is extended out
# through the stem wall to a plug flush with its outside face (IRC P3005.2 / IPC 708.1.10), about a foot above grade
CO_MAIN = (0.0, Y_MAIN, 11.2)         # west stem wall, course 4 (between the vents and the crawl doors)
CO_HALL = (175.0, 0.0, 12.6)          # south stem wall, under the wet wall


def build_plumbing():
    PIPES.clear()
    zf = FF - S.SUB - 0.5            # just under the subfloor
    # --- building drain: in a trench between girder G3 and the north wall, then north through the stem wall and out to the tank
    XW, X78, XS = 175.0, 79.0, 174.75          # under the wet wall; under the bath / closet wall; the stack (its hole stays in the plate)
    seg("DWV", '3" PVC', (X_HEAD, Y_MAIN, z_main(X_HEAD)), (X_TURN, Y_MAIN, z_main(X_TURN)),
        "Building drain (main), in a bedded trench in the crawl, 1/8 in. per ft (cleanout at its head, x 66, by the west crawl door)")
    zh = z_main(X_HEAD)
    poly("DWV", '3" PVC', [(CO_MAIN[0] - 0.5, Y_MAIN, CO_MAIN[2]), (28.0, Y_MAIN, CO_MAIN[2] - 1.2), (40.0, Y_MAIN, zh + 0.4), (X_HEAD, Y_MAIN, zh)],
         "Cleanout extension at the head of the main (wye there, two 1/8 bends up), out through its sleeve in the west stem wall to a plug flush with the block")
    z_t = z_main(X_TURN)
    # the main turns north, drops into a trench in the crawl and leaves through a sleeve laid in the stem wall over its stepped footing, buried
    poly("DWV", '3" PVC', [(X_TURN, Y_MAIN, z_t), (X_TURN, 372.0, -14.6), (X_TURN, Y_OUT, -16.0)],
         "Main north (long-sweep 90), deeper in its trench, through its sleeve in the north stem wall")
    tx, ty = TANK
    ln_ = math.hypot(tx - X_TURN, ty - Y_OUT) / 12.0
    seg("SEWER", '4" PVC', (X_TURN, Y_OUT, -16.0), (tx, ty, -16.0 - 0.25 * ln_),
        "Building sewer to the septic tank inlet, buried, 1/4 in. per ft (12 in. or more under the swale bottom; pothole the inlet first)")
    # --- fixture drains at real fitting heights: traps and closet bends come out about 6 in. under the floor (z about 25). Every
    #     vent rises off the top of a drain straight up into a plumbing wall (P3104.4/P3104.5); then the drains drop to the main.
    zf = FF - S.SUB - 0.5
    # master bath: toilet and shower drains run under the bath / closet wall (x 78), a vent up the wall off each, then down to
    # the head of the main
    # each drops straight down over the main and enters it through a 1/8 bend into a wye rolled up 45 degrees, pointing downstream
    poly("DWV", '3" PVC', [(93.25, 302.0, zf), (93.25, 302.0, 24.75), (X78, 302.0, 24.5), (X78, 312.0, 24.35), (X78, Y_MAIN, 24.23),
                           (X78, Y_MAIN, z_main(85.0) + 6.0), (85.0, Y_MAIN, z_main(85.0))],
         "Master toilet closet bend, under the bath / closet wall, then straight down into the main (1/8 bend + wye)")
    poly("DWV", '2" PVC', [(92.0, 359.0, zf), (92.0, 359.0, 26.0), (X78, 345.0, 25.6), (X78, 324.0, 25.1), (92.0, Y_MAIN, 24.78),
                           (92.0, Y_MAIN, z_main(97.0) + 5.0), (97.0, Y_MAIN, z_main(97.0))],
         "Master shower trap arm to the wall, along under it, then straight down into the main (1/8 bend + wye)")
    for y in (289.0, 319.0):
        poly("DWV", '1-1/2" PVC', [(161.0, y, FF + 19.0), (XS, y, FF + 18.5), (XS, 300.0, FF + 18.0)], "Lav trap arm in the wet wall to the stack")
    # hall bath group: a horizontal wet vent (P3108) in the floor framing: the tub is dry-vented at its head, the toilet joins
    # horizontally downstream; then the 3 in. branch drops below the joists (before G2) and runs north under G2 and G3 to the main.
    # The lav, the washer and the stack drop into it further down, each with its own vent.
    zw = lambda y: 25.0 - (y - 96.0) / 12.0 * 0.125
    yd = 117.0
    zj = z_main(183.0)
    zl = lambda y: zj + 0.15 + (312.0 - y) / 12.0 * 0.125      # in its own trench under G2 and G3, then a wye into the main
    poly("DWV", '2" PVC', [(182.5, 89.0, zf), (182.5, 89.0, 26.2), (XW, 96.0, zw(96.0))], "Tub drain, trap and trap arm to the head of the branch")
    poly("DWV", '3" PVC', [(XW, 96.0, zw(96.0)), (XW, yd, zw(yd))], "Hall bath horizontal wet vent, tub to toilet, under the wet wall")
    poly("DWV", '3" PVC', [(XW, CO_HALL[1] - 0.5, CO_HALL[2]), (XW, 96.0, CO_HALL[2] - 1.5), (XW, 96.0, zw(96.0))],
         "Cleanout extension at the head of the hall bath branch (a wye there, rolled straight down, then a long-sweep 1/4 bend south under the tub lines), out through its sleeve in the south stem wall to a flush plug")
    poly("DWV", '3" PVC', [(XW, yd, zw(yd)), (XW, yd, zl(yd)), (XW, 312.0, zl(312.0)), (183.0, Y_MAIN, zj)],
         "Hall bath branch: straight down into a bedded trench, north under G2 and G3, 1/8 in. per ft, into the main (wye and 1/8 bend)")
    poly("DWV", '3" PVC', [(189.0, 120.0, zf), (189.0, 120.0, zw(108.0) + 0.3), (XW, 108.0, zw(108.0))], "Hall toilet closet bend to the wet vent (horizontal)")
    poly("DWV", '1-1/2" PVC', [(186.0, 150.75, FF + 16.0), (XW, 156.0, FF + 15.7)], "Hall lav trap (in the vanity) and trap arm into the wall, 1/4 in. per ft")
    seg("DWV", '1-1/2" PVC', (XW, 156.0, FF + 15.7), (XW, 156.0, zl(156.0)), "Hall lav drain down the wall into the branch")
    poly("DWV", '2" PVC', [(175.5, 274.5, FF + 42.0), (175.5, 274.5, FF + 12.0), (XW, 269.5, FF + 11.8)], "Washer standpipe and trap in the wall box")
    seg("DWV", '2" PVC', (XW, 269.5, FF + 11.8), (XW, 269.5, zl(269.5)), "Washer drain down the wall into the branch")
    seg("DWV", '3" PVC', (XS, 300.0, FF + 18.0), (XS, 300.0, zl(300.0)), "Stack base, down the wet wall into the branch")
    # --- kitchen sink (dishwasher through the sink tailpiece; air admittance valve under the sink, P3114)
    poly("DWV", '2" PVC', [(648.0, 300.0, FF + 16.0), (648.0, 300.0, 25.0), (648.0, 312.0, 22.0), (595.0, Y_MAIN, 20.7),
                           (595.0, Y_MAIN, z_main(600.0) + 5.0), (600.0, Y_MAIN, z_main(600.0))],
         "Kitchen sink drain under the floor, then straight down into the main upstream of its turn (1/8 bend + wye)")
    # --- vents: the stack through the roof; the others rise straight up the plumbing walls and tie in, in the attic
    # (rafter study) the stack jogs 6-3/4 in. west in the attic with two 45s, so it goes up through the roof between the rafters at
    # x 160 and 176
    XR = 168.0
    poly("VENT", '3" PVC', [(XS, 300.0, FF + 18.0), (XS, 300.0, ZA + 20.0), (XR, 300.0, ZA + 20.0 + (XS - XR)),
                           (XR, 300.0, S.PLATE + S.HEEL + (D - 300.0) * S.PITCH + 14.0)], "Main vent stack, through the roof (north slope)")
    zh = lambda y: ZA + 5.0 + (y - 96.0) / 204.0 * 6.0              # low over the chords, under the west supply trunk, rising to the stack
    poly("VENT", '2" PVC', [(XW, 96.0, zh(96.0)), (XS, 300.0, zh(300.0))], "Hall bath vent header, in the attic, rising to the stack")
    seg("VENT", '2" PVC', (XW, 96.0, zw(96.0)), (XW, 96.0, zh(96.0)), "Tub (dry) vent, straight up the wet wall off the head of the branch")
    seg("VENT", '1-1/2" PVC', (XW, 156.0, FF + 15.7), (XW, 156.0, zh(156.0)), "Hall lav vent, up the wet wall from its sanitary tee")
    seg("VENT", '1-1/2" PVC', (XW, 269.5, FF + 11.8), (XW, 269.5, zh(269.5)), "Washer vent, up the wet wall from its sanitary tee")
    seg("VENT", '2" PVC', (X78, 345.0, 25.6), (X78, 345.0, ZA + 4.0), "Shower vent, straight up the bath / closet wall off the trap arm")
    seg("VENT", '2" PVC', (X78, 312.0, 24.35), (X78, 312.0, ZA + 5.0), "Master toilet vent, straight up the bath / closet wall off its drain")
    poly("VENT", '2" PVC', [(X78, 345.0, ZA + 4.0), (X78, 312.0, ZA + 5.0), (XS, 300.0, ZA + 15.0)], "Master bath vent header, in the attic, to the stack")
    # --- water: service through the north stem wall to the riser in the closet; shut-off, manifold, water heater
    sx, sy, sz = SERVICE_IN
    rx, ry = RISER
    poly("COLD", '1" PEX', [(sx, sy, sz), (sx, 371.0, sz), (sx, 371.0, 8.0), (rx, 356.0, 15.0), (rx, ry, 15.0), (rx, ry, FF + 24.0), (rx, MANIFOLD_BOX[1] + 4.0, FF + 24.0),
                            (rx, MANIFOLD_BOX[1] + 4.0, MANIFOLD_BOX[2])],
         "Water service to the main shut-off (closet corner) and along the wall into the bottom of the cold manifold")
    wx, wy = WH_C
    poly("COLD", '3/4" PEX', [(rx, ry, FF + 24.0), (rx, ry, FF + 66.0), (rx, wy, FF + 66.0), (wx - 6.0, wy, FF + 66.0), (wx - 6.0, wy, FF + 60.0)],
         "Cold to the water heater, up and along the wet wall")
    poly("HOT", '3/4" PEX', [(wx + 6.0, wy, FF + 60.0), (wx + 6.0, wy, FF + 70.0), (MANIFOLD_BOX[3] + 1.0, MANIFOLD_BOX[4] - 3.0, FF + 70.0),
                              (MANIFOLD_BOX[3] + 1.0, MANIFOLD_BOX[4] - 3.0, FF + 37.0)], "Hot from the water heater to the hot manifold")
    # --- home runs: one PEX line per fixture from the manifold.  The two that stay in the joist bay below the closet go straight
    #     down and south in it; the rest drop to a lane under the joists (strapped to each joist), run east or west, rise into
    #     the fixture's joist bay and run to it in the bay, then up through the floor or the wall plate.
    jl = 0
    kb = 0
    # washer box: both lines inside the wet wall from the manifold, bored through the studs (west of the stack), down into the box
    fw = [f for f in FIXTURES if f.get("wall")][0]
    for k_, sysn, xw_, zw_ in (("H", "HOT", 172.5, FF + 37.0), ("C", "COLD", 172.5, FF + 34.0)):   # under the master bath receptacle box
        sx_, sy_, sz_, _ = fw["stubs"][k_]
        y0_ = 330.0 if sysn == "HOT" else 332.0
        zm_ = FF + (36.0 if sysn == "HOT" else 30.0)
        poly(sysn, '1/2" PEX', [(MANIFOLD_BOX[0] + 1.5, y0_, zm_), (xw_, y0_, zm_), (xw_, y0_, zw_), (xw_, sy_ + 1.0, zw_), (sx_, sy_ + 1.0, zw_), (sx_, sy_, sz_)],
             f"{fw['n']} ({'hot' if sysn == 'HOT' else 'cold'}), inside the wet wall")
    for f in sorted([f for f in FIXTURES if f["stubs"] and not f.get("wall")], key=lambda f: 0 if f.get("bay") else 1):
        for k_, sysn in (("H", "HOT"), ("C", "COLD")):
            if k_ not in f["stubs"]:
                continue
            sx_, sy_, sz_, inwall = f["stubs"][k_]
            size = '3/4" PEX' if f["n"].startswith(("Hall tub", "Master shower", "Sillcock, east", "Sillcock, south")) else '1/2" PEX'
            label = f"{f['n']} ({'hot' if sysn == 'HOT' else 'cold'})"
            zman = FF + (36.0 if sysn == "HOT" else 30.0)
            if f.get("bay"):
                xd = f["bay"][0 if sysn == "HOT" else 1]
                yl = 322.4 + 0.95 * kb
                kb += 1
                zz = f.get("zb", Z_PEX)
                zu = 21.1 if sysn == "HOT" else 22.4            # under the closet bend and the tub trap, below the joists
                yu = sy_ - (4.0 if sysn == "HOT" else 6.0)
                poly(sysn, size, [(MANIFOLD_BOX[3], yl, zman), (xd, yl, zman), (xd, yl, zz), (xd, 126.0, zz), (xd, 124.0, zu), (xd, yu, zu),
                                  (sx_, yu, zu), (sx_, sy_, zu), (sx_, sy_, sz_)], label)
                continue
            yl = 327.0 + 2.0 * jl + (0.0 if sysn == "HOT" else 1.0)
            xd = 179.0 if sysn == "HOT" else 180.4
            zl = 19.0 if sysn == "HOT" else 20.6
            bx0, bx1 = S.joist_bay(sx_, sy_ - (6.0 if sy_ > D - 6 else 0.0) + (6.0 if sy_ < 6 else 0.0))
            if f.get("xr"):
                xr = f["xr"][0 if sysn == "HOT" else 1]
            elif bx1 - bx0 < 9.0:
                xr = sx_
            else:
                xr = min(max(sx_, bx0 + 1.2), bx1 - 1.2)
            zq = f.get("zb", Z_PEX)
            xr = min(max(xr, S.BLK + 2.0), L - S.BLK - 2.0)        # climb into the joists inside the stem walls
            pts = [(MANIFOLD_BOX[3], yl, zman), (xd, yl, zman), (xd, yl, zl), (xr, yl, zl), (xr, yl, zq), (xr, sy_, zq)]
            if abs(xr - sx_) > 0.01:
                pts.append((sx_, sy_, zq))
            pts.append((sx_, sy_, sz_))
            if f["n"].startswith("Sillcock"):
                out = {"north": (sx_, D + 3.0), "east": (L + 3.0, sy_), "south": (sx_, -3.0)}[f["n"].split()[1].strip(",")]
                pts.append((out[0], out[1], sz_))
            poly(sysn, size, pts, label)
        if not f.get("bay"):
            jl += 1
    # --- air handler condensate (trapped), water heater T&P and pan drains: each its own line, down through the floor, sloped
    #     in the crawl and out through sleeves in the north stem wall
    poly("COND", '3/4" PVC', [(232.0, AH_STAND[1] - 0.6, FF + 28.0), (232.0, AH_STAND[1] - 0.6, 22.0), (237.0, 360.0, 13.0), (237.0, 372.0, 9.6), (237.0, D + 12.0, 9.0)],
         "Air handler condensate (trapped) down through the laundry floor and out through the north stem wall to daylight")
    poly("COND", '3/4" CPVC', [(202.25, 364.0, FF + 50.0), (202.25, 364.0, FF + 6.0), (212.0, 376.0, FF + 5.6), (212.0, D + 3.0, FF + 5.0), (212.0, D + 3.0, 5.0)],
         "Water heater T&P relief (CPVC, rated 180 F / 100 psi): down beside the heater over the pan, out the north wall, down to 5 in. above grade")
    poly("COND", '3/4" PVC', [(194.0, 352.0, FF + 1.0), (194.0, 352.0, 19.0), (160.0, 371.0, 9.0), (160.0, D + 12.0, 7.0)], "Water heater pan drain to daylight")
    return PIPES


def dfu_total():
    return sum(f["dfu"] for f in FIXTURES)


# ====================================================================== electrical
DEV = []            # dict(t, x, y, z, room, ckt)
CIRCUITS = []
PANEL = dict(x0=273.5, x1=288.0, y0=208.0, y1=211.75, z0=FF + 36.0, z1=FF + 66.0, face=207.75,
             name="200 A, 40-space panel (main lug), hall north wall, flush in the stud bay")
METER = dict(x=232.0, y=D + 1.0, z=FF + 30.0, name="200 A meter-main (utility meter + 200 A main breaker), outside the north wall")


# mounting heights (to the centre of the box, above the finished floor): receptacles 16 in., counter and bath receptacles 44 in.
# (8 in. over a 36 in. counter), outdoor 18 in., switches and the thermostat 48 / 54 in., wall lights 78 in. (porch) and
# 80 in. (over a vanity), range 8 in., washer 42 in. and dryer 36 in. (behind the side-by-side machines)
HEIGHTS = {"R": 16, "RG": 44, "RC": 44, "RW": 18, "R240": 8, "S": 48, "S3": 48, "LX": 78, "LV": 80, "J": 18, "TS": 54}


def dev(t, x, y, room, ckt, z=None, id=None, ctl=(), gang=None, note=""):
    """one box. id names it; ctl = the ids of the lights a switch controls; gang = the id of the box it shares (a 2-gang box)"""
    zz = FF + HEIGHTS[t] if t in HEIGHTS else {"L": CEIL, "LR": CEIL, "FAN": CEIL, "EF": CEIL, "SD": CEIL, "LP": CEIL, "LA": ZA + 30}[t]
    DEV.append(dict(t=t, x=round(x, 2), y=round(y, 2), z=z if z is not None else zz, room=room, ckt=ckt, zset=z is not None,
                    id=id or f"{t}{len(DEV)}", ctl=list(ctl), gang=gang, note=note))


def wall_run(t, room, ckt, x0, y0, x1, y1, skip=(), first=24.0, step=120.0):
    """receptacles along one wall face from (x0,y0) to (x1,y1): first one 2 ft in, then every 10 ft or less, so no point along
    the wall is more than 6 ft from one (NEC 210.52(A)); skip = list of (a, b) ranges along the wall (doors)"""
    Lw = math.hypot(x1 - x0, y1 - y0)
    if Lw < 24:
        return
    ux, uy = (x1 - x0) / Lw, (y1 - y0) / Lw
    s = first
    last = None
    while s < Lw - 6:
        if not any(a - 6 <= s <= b + 6 for a, b in skip):
            dev(t, x0 + ux * s, y0 + uy * s, room, ckt)
            last = s
            s += step
        else:
            s += 12
    end = Lw - 24
    if Lw > 96 and (last is None or end - last > 48) and not any(a - 6 <= end <= b + 6 for a, b in skip):
        dev(t, x0 + ux * end, y0 + uy * end, room, ckt)


WET = 177.25          # face of the 2x6 wet wall on the hall-bath / laundry side
WETW = 170.75         # face of the wet wall on the master side


def build_electrical():
    DEV.clear()
    CIRCUITS.clear()

    def ckt(n, name, amps, poles, wire, prot, va):
        CIRCUITS.append(dict(n=n, name=name, amps=amps, poles=poles, wire=wire, prot=prot, va=va))

    # ---- receptacles
    # (scripts/check_electrical.py measures every wall line against 210.52(A) and (C))
    wall_run("R", "Master bedroom", 13, 6.5, 6.5, WETW, 6.5)
    for (x, y) in [(6.5, 66.0), (6.5, 186.0), (74.0, 237.75), (WETW, 50.0), (WETW, 152.0), (WETW, 222.0)]:
        dev("R", x, y, "Master bedroom", 13)                   # west wall, between the closet and bath doors, both sides of the bed
    wall_run("R", "Bedroom 2", 14, 242.25, 6.5, 381.75, 6.5)
    wall_run("R", "Bedroom 2", 14, 242.25, 165.75, 381.75, 165.75, skip=[(57.75, 87.75)])
    wall_run("R", "Bedroom 2", 14, 381.75, 6.5, 381.75, 165.75)
    dev("R", 242.25, 62.0, "Bedroom 2", 14)                    # west wall: one each side of the bed head (bed at y 70-130)
    dev("R", 242.25, 138.0, "Bedroom 2", 14)
    wall_run("R", "Bedroom 3", 15, 282.75, 377.5, 381.75, 377.5)   # north wall east of the reach-in closet
    wall_run("R", "Bedroom 3", 15, 381.75, 212.25, 381.75, 377.5)
    dev("R", 268.0, 212.25, "Bedroom 3", 15)                   # south wall, between the laundry and the door (the feeder rises at x 283)
    dev("R", 254.25, 268.0, "Bedroom 3", 15)                   # west wall, south of the closet
    # living: west wall, front wall east of the stove, piano, pantry wall
    dev("R", 386.25, 64.0, "Living", 16)                       # TV
    dev("R", 386.25, 112.0, "Living", 16)                      # west wall
    dev("R", 386.25, 252.0, "Living", 16)                      # behind the piano
    dev("R", 470.0, 6.5, "Living", 16)
    dev("R", 410.0, 297.75, "Living", 16)                      # pantry wall, south face
    # dining: on a small-appliance circuit (NEC 210.52(B)(1): dining room receptacles are served by the 20 A kitchen circuits)
    dev("R", 590.0, 6.5, "Dining", 2)
    dev("R", 665.5, 70.0, "Dining", 2)
    dev("R", 665.5, 203.0, "Dining", 2)                        # behind the buffet
    # kitchen counters: each counter space between the range, sink and fridge, no point more than 24 in. from a receptacle
    # (NEC 210.52(C)); GFCI (210.8(A)); 20 in. or less above the counter
    for x in (492.0, 530.0, 590.0, 630.0):            # the counter now starts at the fridge (x 473)
        dev("RC", x, 377.5, "Kitchen", 1)
    for y in (260.0, 335.0, 365.0):
        dev("RC", 665.5, y, "Kitchen", 2)
    dev("R", 455.0, 377.5, "Kitchen", 4, z=FF + 44)           # refrigerator
    dev("J", 665.5, 266.0, "Kitchen", 3, z=FF + 6)            # dishwasher
    dev("R240", 560.0, 377.5, "Kitchen", 5)                   # range
    dev("R", 560.0, 377.5, "Kitchen", 6, z=FF + 78)           # microwave-hood, inside the cabinet above it
    # baths (GFCI, one 20 A circuit for both bathrooms' receptacles, NEC 210.11(C)(3)); within 3 ft of each basin (210.52(D))
    dev("RG", WETW, 304.0, "Master bath", 9)
    dev("RG", 190.0, 165.75, "Bath 2", 9, z=FF + 42)          # beside the vanity mirror, more than 3 ft from the tub (406.9(C))
    # laundry and mech
    dev("RG", WET, 266.0, "Laundry", 7, z=FF + 42)            # washer, behind it beside the washer box
    dev("R240", WET, 305.0, "Laundry", 8, z=FF + 36)          # dryer, behind it
    dev("RG", 249.75, 336.0, "Laundry", 7)                    # service receptacle for the air handler (NEC 210.63)
    dev("J", 196.0, 377.5, "Laundry", 10, z=FF + 66)            # water heater junction box (disconnect: the lockable breaker)
    dev("J", 249.75, 345.0, "Laundry", 11, z=FF + 66)         # air handler junction box; its disconnect is the heat kit's built-in breakers
    dev("R", 270.0, 170.25, "Hall", 14)                       # hall south wall, between the bath 2 and bedroom 2 doors
    # outside (GFCI, weatherproof in-use covers): front porch, east porch x2, north at the heat pump (NEC 210.52(E), 210.63)
    dev("RW", 570.0, -0.5, "Front porch", 19)                  # between the front door and the dining window
    dev("RW", 342.0, -0.5, "Front yard", 19)                   # front, reachable standing at grade (210.52(E)(1)); clear of window B (294-330)
    dev("RW", 672.5, 76.0, "East porch", 19)                   # clear of the window above it (28-64)
    dev("RW", 672.5, 330.0, "East porch", 19)
    dev("RW", 250.0, D + 0.5, "North side", 19)
    dev("J", 500.0, D + 0.5, "North side", 12, z=FF + 18)     # heat pump disconnect, in sight of the unit, its 30 x 36 in. space clear of the pad
    # ---- lights, fans, smoke/CO alarms: every ceiling box between two trusses (trusses at every 24 in.)
    L_ = [("FAN", 89.0, 122.0, "Master bedroom", 18, "m_fan"), ("L", 36.0, 311.0, "Walk-in closet", 18, "wic_l"),
          ("L", 132.0, 300.0, "Master bath", 18, "mb_l"), ("LV", WETW, 304.0, "Master bath", 18, "mb_lv"), ("EF", 108.0, 330.0, "Master bath", 18, "mb_ef"),
          ("FAN", 300.0, 86.0, "Bedroom 2", 14, "b2_fan"), ("FAN", 318.0, 294.0, "Bedroom 3", 15, "b3_fan"),
          ("L", 204.0, 140.0, "Bath 2", 18, "ba2_l"), ("LV", WET, 150.75, "Bath 2", 18, "ba2_lv"), ("EF", 204.0, 100.0, "Bath 2", 18, "ba2_ef"),
          ("L", 252.0, 189.0, "Hall", 17, "hall_l1"), ("L", 348.0, 189.0, "Hall", 17, "hall_l2"), ("L", 204.0, 240.0, "Laundry", 17, "lau_l"),
          ("L", 232.0, 280.0, "Laundry", 17, "mech_l"), ("L", 408.0, 340.0, "Pantry", 20, "pan_l"),
          ("L", 204.0, 36.0, "Bedroom 2 closet", 14, "b2c_l"), ("FAN", 492.0, 120.0, "Living", 17, "liv_fan"), ("LP", 598.0, 142.0, "Dining", 20, "din_lp"),
          ("LR", 476.0, 330.0, "Kitchen", 20, "kit_1"), ("LR", 540.0, 330.0, "Kitchen", 20, "kit_2"), ("LR", 612.0, 330.0, "Kitchen", 20, "kit_3"),
          ("LR", 636.0, 260.0, "Kitchen", 20, "kit_4"), ("LR", 636.0, 310.0, "Kitchen", 20, "kit_5"), ("LR", 540.0, 262.0, "Kitchen", 20, "kit_6"),
          ("LR", 588.0, 262.0, "Kitchen", 20, "kit_7"),
          ("LX", 508.0, -0.5, "Front porch", 21, "fp_lx"), ("LP", S.FP_LIGHT[0], S.FP_LIGHT[1], "Front porch", 21, "fp_lp"), ("LP", *S.EP_LIGHTS[0], "East porch", 21, "ep_lp1"),
          ("LP", *S.EP_LIGHTS[1], "East porch", 21, "ep_lp2"), ("LX", 672.5, 98.0, "East porch", 21, "ep_lx"), ("LX", 266.0, D + 0.5, "North side", 21, "n_lx")]
    for (t, x, y, room, c, i) in L_:
        dev(t, x, y, room, c, id=i, z=(S.FP_LEDGER_TOP + (y + 1.9375) * S.FP_PITCH - S.FP_RAFTER_D * math.sqrt(1 + S.FP_PITCH ** 2) - 0.5)
            if (t == "LP" and y < 0) else (S.PLATE - 0.5) if (t == "LP" and x > L) else None)
        # porches (no ceilings): a 1/2 in. pancake box under a block, its top at the rafter / bottom-chord bottoms
    dev("LA", 481.0, 74.0, "Attic", 17, id="attic_la")       # pull-chain lampholder near the attic stair (NEC 210.70(C)), on the rafter at x 480
    # switches, each on the latch side of its door; a 3-way pair names the same lights; a bath fan has its own switch in a
    # 2-gang box with the light switch
    S_ = [("S3", WETW, 210.0, "Master bedroom", 18, "m_s3a", ["m_fan"], None),           # at the hall door
          ("S3", WETW, 144.0, "Master bedroom", 18, "m_s3b", ["m_fan"], None),          # bedside, over the nightstand
          ("S", 124.0, 242.25, "Master bath", 18, "mb_s", ["mb_l", "mb_lv"], None),
          ("S", 126.0, 242.25, "Master bath", 18, "mb_sf", ["mb_ef"], "mb_s"),
          ("S", 24.0, 237.75, "Master bedroom", 18, "wic_s", ["wic_l"], None),           # outside the walk-in closet door
          ("S", 294.0, 165.75, "Bedroom 2", 14, "b2_s", ["b2_fan"], None),
          ("S", 242.25, 54.0, "Bedroom 2", 14, "b2c_s", ["b2c_l"], None),                # outside the closet door
          ("S", 294.0, 212.25, "Bedroom 3", 15, "b3_s", ["b3_fan"], None),
          ("S", 198.0, 165.75, "Bath 2", 18, "ba2_s", ["ba2_l", "ba2_lv"], None),
          ("S", 196.0, 165.75, "Bath 2", 18, "ba2_sf", ["ba2_ef"], "ba2_s"),
          ("S3", 378.0, 207.75, "Hall", 17, "hall_a", ["hall_l1", "hall_l2"], None),     # east end of the hall
          ("S3", 180.0, 170.25, "Hall", 17, "hall_b", ["hall_l1", "hall_l2"], None),    # west end, by the master and bath doors
          ("S", WET, 222.0, "Laundry", 17, "lau_s", ["lau_l", "mech_l"], None),          # both laundry lights (the water heater end too)
          ("S", 249.75, 250.0, "Laundry", 21, "n_s", ["n_lx"], None),                   # the north light (photocell fixture), from the laundry
          ("S", 429.75, 347.0, "Pantry", 20, "pan_s", ["pan_l"], None),                 # inside the pantry, latch side
          ("S3", 507.0, 6.5, "Living", 17, "liv_a", ["liv_fan"], None),                  # by the front door, in the stud bay west of the joist and rafter on the plate
          ("S3", 386.25, 216.0, "Living", 17, "liv_b", ["liv_fan"], None),               # at the hall
          ("S", 510.0, 6.5, "Living", 21, "fp_s", ["fp_lx", "fp_lp"], "liv_a"),         # front porch lights, 2-gang with the living 3-way
          # 3-gang south of the French doors, clear of the open leaves: dining pendant, porch lights, kitchen lights
          ("S3", 665.5, 80.0, "Dining", 20, "din_a", ["din_lp"], None),
          ("S", 665.5, 82.0, "Dining", 21, "ep_s", ["ep_lp1", "ep_lp2", "ep_lx"], "din_a"),
          ("S3", 665.5, 78.0, "Dining", 20, "kit_a", [f"kit_{i}" for i in range(1, 8)], "din_a"),
          # 2-gang at the pantry corner, where you walk into the kitchen from the living room
          ("S3", 434.25, 304.0, "Kitchen", 20, "kit_b", [f"kit_{i}" for i in range(1, 8)], None),
          ("S3", 434.25, 306.0, "Kitchen", 20, "din_b", ["din_lp"], "kit_b")]
    for (t, x, y, room, c, i, ctl, g) in S_:
        dev(t, x, y, room, c, id=i, ctl=ctl, gang=g)
    # combination smoke / carbon-monoxide alarms (the wood stove is a fuel-burning appliance: R314 + R315), interconnected
    # photoelectric (the living room alarm is about 19 ft from the range); 3 ft or more from bath doors, registers, the return
    # grille and ceiling-fan blades (R314.3, NFPA 72 29.11.3.4)
    for (x, y, room) in [(108.0, 196.0, "Master bedroom"), (300.0, 150.0, "Bedroom 2"), (300.0, 230.0, "Bedroom 3"), (324.0, 189.0, "Hall"),
                         (444.0, 180.0, "Living")]:
        dev("SD", x, y, room, 17)
    dev("TS", 355.0, 207.75, "Hall", 0, id="ts")             # thermostat (Class 2, 18/8 to the air handler) on the hall's inside wall
    # ---- circuits (NEC 2023: AFCI 210.12, GFCI 210.8)
    ckt(1, "Kitchen counter receptacles (north)", 20, 1, "12/2", "AFCI/GFCI", 1500)
    ckt(2, "Kitchen counter (east) + dining receptacles", 20, 1, "12/2", "AFCI/GFCI", 1500)
    ckt(3, "Dishwasher", 20, 1, "12/2", "AFCI/GFCI", 1200)
    ckt(4, "Refrigerator", 20, 1, "12/2", "AFCI/GFCI", 800)
    ckt(5, "Range (electric)", 50, 2, "6/3", "GFCI", 12000)
    ckt(6, "Microwave-hood over the range", 20, 1, "12/2", "AFCI/GFCI", 1500)
    ckt(7, "Laundry: washer + air handler service receptacle", 20, 1, "12/2", "AFCI/GFCI", 1500)
    ckt(8, "Dryer", 30, 2, "10/3", "GFCI", 5000)
    ckt(9, "Bathroom receptacles (both baths)", 20, 1, "12/2", "GFCI", 1500)
    ckt(10, "Water heater, 4,500 W (lock-off breaker)", 30, 2, "10/2", "-", 4500)
    ckt(11, "Air handler + 5 kW heat strip (breaker per nameplate MOCP)", 35, 2, "8/2", "-", 6000)
    ckt(12, "Heat pump outdoor unit, 2-1/2 ton (breaker per nameplate MOCP)", 25, 2, "10/2", "GFCI", 3600)
    ckt(13, "Master bedroom receptacles", 15, 1, "14/2", "AFCI", 1200)
    ckt(14, "Bedroom 2 receptacles, fan/light, hall receptacle", 15, 1, "14/2", "AFCI", 1100)
    ckt(15, "Bedroom 3 receptacles, fan/light", 15, 1, "14/2", "AFCI", 1000)
    ckt(16, "Living room receptacles", 20, 1, "12/2", "AFCI/GFCI", 1500)
    ckt(17, "Lights: living, hall, laundry, attic; smoke/CO alarms", 15, 1, "14/2", "AFCI", 700)
    ckt(18, "Lights: master suite, baths, bath fans (fan over the tub)", 15, 1, "14/2", "AFCI/GFCI", 900)
    ckt(19, "Outdoor receptacles (front, east porch, north)", 20, 1, "12/2", "GFCI", 1000)
    ckt(20, "Lights: kitchen, dining, pantry", 15, 1, "14/2", "AFCI", 500)
    ckt(21, "Outside lights: porches, wall lights, north light", 15, 1, "14/2", "AFCI", 300)
    ckt(22, "Spare (future)", 20, 1, "-", "-", 0)
    return DEV, CIRCUITS


PANEL_SPACES = 40


def panel_slots():
    """breaker positions in the 40-space panel: odd slots down the left, even down the right; each row of two slots is on one bus
    leg, the legs alternating row by row. 2-pole breakers (both legs) go first down the left; then the 120 V circuits, biggest load
    first, each onto the leg carrying less, so the two legs stay about even (and the two kitchen circuits land on opposite legs)"""
    free = list(range(1, PANEL_SPACES + 1))
    leg = lambda k: ((k - 1) // 2) % 2                     # 0 = leg A, 1 = leg B
    out, load = {}, [0.0, 0.0]
    k = 1
    for c in [c for c in CIRCUITS if c["poles"] == 2]:
        out[c["n"]] = f"{k}, {k + 2}"
        free.remove(k); free.remove(k + 2)
        k += 4
    for c in sorted([c for c in CIRCUITS if c["poles"] == 1], key=lambda c: -c["va"]):
        lg = 0 if load[0] <= load[1] else 1
        cand = [s_ for s_ in free if leg(s_) == lg] or free
        s_ = cand[0]
        free.remove(s_)
        out[c["n"]] = f"{s_}"
        load[leg(s_)] += c["va"]
    return out


def load_calc():
    """NEC 220.82 optional method, 240 V"""
    gen = L * D / 144 * 3 + 2 * 1500 + 1500
    appl = 12000 + 5000 + 4500 + 1200 + 800
    rest = gen + appl
    a = 10000 + 0.4 * (rest - 10000)
    appl += 1500                       # microwave-hood
    rest = gen + appl
    a = 10000 + 0.4 * (rest - 10000)
    hvac = 3600 + 0.65 * 5000          # heat pump (MCA 15 A x 240 V, 2-1/2 ton) + 65% of the supplemental heat (220.82(C)(3))
    va = a + hvac
    return dict(general=gen, appliances=appl, first=10000, rest=0.4 * (rest - 10000), hvac=hvac, total=va, amps=va / 240)


# ---------------------------------------------------------------- cable routing
# Every box is fed from the attic: home runs leave the top of the panel through their own holes in the top plate and run on
# listed cable stackers along the truss bottom chords (NEC 334.80: spaced, so no bundling derate), across the trusses in one
# chase with 1x2 guard strips (NEC 334.23 / 320.23(A): the attic has a pull-down stair), along the side of a bottom chord to
# the box's wall or ceiling bay, and down. Holes are bored in the middle of the plates and studs; any hole closer than
# 1-1/4 in. to a face gets a steel nail plate (NEC 300.4(A)). Nothing passes through a truss, header, girder or joist.
CABLES = []          # dict(ckt, wire, p0, p1, desc)
CABLE_R = {"14/2": 0.2, "14/3": 0.24, "12/2": 0.22, "12/3": 0.26, "10/2": 0.27, "10/3": 0.3, "8/2": 0.32, "6/3": 0.42, "12/2 UF-B": 0.22, "14/2 UF-B": 0.2,
           "18/8 thermostat": 0.15, "18/2 control": 0.1, "4/0 Al XHHW, 2-1/2 in. PVC": 1.44, "LFMC": 0.4}
CHASE_Y0 = 308.0                     # the cross-attic chase, on top of the bottom chords (guard strips each side)
CHASE_PITCH = 1.2                    # every cable in it 1.2 in. from the next: spaced, not bundled (NEC 334.80, 310.15(C)(1))
CHASE_N = 24                         # (rafter study: 24, so crossings still fit between the chase and the north eave)
CHASE_Y1 = CHASE_Y0 + CHASE_PITCH * (CHASE_N - 1)
Z_CH = ZA + 0.45                     # cables lying across the tops of the chords
Z_RUN = S.PLATE + 2.4                # cables stapled along the side of a bottom chord: the first of three levels
Z_LEVELS = [S.PLATE + 2.4, S.PLATE + 1.8, S.PLATE + 3.2, S.PLATE + 0.7, S.PLATE + 4.4, S.PLATE + 5.6, S.PLATE + 6.8, S.PLATE + 8.0]   # 1.8 and up clear the flat blocks over partitions; the 2x10 joists leave room for more
STAIR = (S.ATTIC_STAIR[0], S.ATTIC_STAIR[2], S.ATTIC_STAIR[1], S.ATTIC_STAIR[3])    # the pull-down attic stair's opening
GUARDS = [(0.0, CHASE_Y0 - 1.6, 800.0, CHASE_Y0 - 0.85), (0.0, CHASE_Y1 + 0.85, 800.0, CHASE_Y1 + 1.6)]
_FRAME = None


def _frame():
    """the framing from the model (walls, trusses, porches), built once without the systems"""
    global _FRAME
    if _FRAME is None:
        import model as MD
        saved = MD.M[:]
        MD.M.clear()
        for f in (MD.foundation, MD.floor, MD.exterior_walls, MD.interior_walls, MD.roof_framing, MD.attic_stair, MD.east_porch, MD.front_porch):
            f()
        _FRAME = MD.M[:]
        MD.M.clear()
        MD.M.extend(saved)
    return _FRAME


_RUN = [0]


def cab(c, wire, pts, desc):
    """one cable (run), box to box, as straight pieces"""
    _RUN[0] += 1
    for a, b in zip(pts[:-1], pts[1:]):
        if math.dist(a, b) > 0.01:
            CABLES.append(dict(ckt=c, wire=wire, p0=tuple(round(v, 3) for v in a), p1=tuple(round(v, 3) for v in b), desc=desc, run=_RUN[0]))


_CH = []


def _chords():
    """(x0, x1) of the members running north-south on the attic floor (ceiling joists, gable frame and porch truss chords)"""
    if not _CH:
        _CH.extend(S.chord_lines())
    return _CH


def _cc(i):
    a, b = _chords()[i]
    return (a + b) / 2


def _chord(k):
    """x faces of chord k (west to east)"""
    ch = _chords()
    return ch[max(0, min(k, len(ch) - 1))]


def _ci(x):
    """index of the chord nearest x"""
    ch = _chords()
    return min(range(len(ch)), key=lambda i: abs(_cc(i) - x))


def _bay(x):
    """index of the chord on the west side of the bay that holds x"""
    ch = _chords()
    i = 0
    while i + 1 < len(ch) and _cc(i + 1) <= x:
        i += 1
    return i


def _chord_side(x, toward=None, r=0.25):
    """the x of a cable stapled to the side of the nearest chord, in the bay that holds x"""
    k = _bay(x)
    w, e = _chord(k)[1] + r + 0.15, _chord(k + 1)[0] - r - 0.15
    if toward is None:
        toward = x
    return w if toward < (_cc(k) + _cc(k + 1)) / 2 else e


def _in_chord(x, pad):
    a, b = _chord(_ci(x))
    return a - pad < x < b + pad


def _in_rafter(x, pad):
    """x within pad of a rafter (they sit on the long walls' plates and run down beside a ceiling joist's west face)"""
    k = round(x / S.RAFTER_OC)
    return 1 <= k <= len(S.RAFTER_XS) and abs(x - S.RAFTER_OC * k) < 0.75 + pad


def _rafter_room(y):
    """underside of the rafters at plan y (they sit on the plates over the walls' width)"""
    m = min(y, D - y)
    return S.PLATE if m < S.SEAT else S.PLATE + (m - S.SEAT) * S.PITCH


EAVE_CROSS = (ZA + 0.45 + 0.35 + 0.25 - S.PLATE) / S.PITCH + S.SEAT    # nearest a crossing on the joist tops comes to a wall


def _host(x, y):
    """the wall a device sits in: (orientation 'h'|'v', centre line, half thickness, exterior?, plate min, plate max)"""
    best = None
    for m in _frame():
        if m["name"] != "Top plate" or not m["group"].startswith("Walls/"):
            continue
        lo, hi = m["min"], m["max"]
        dx, dy = hi[0] - lo[0], hi[1] - lo[1]
        horiz = dx > dy
        if horiz:
            if not (lo[0] - 1 <= x <= hi[0] + 1):
                continue
            c, h = (lo[1] + hi[1]) / 2, dy / 2
            d = abs(y - c)
        else:
            if not (lo[1] - 1 <= y <= hi[1] + 1):
                continue
            c, h = (lo[0] + hi[0]) / 2, dx / 2
            d = abs(x - c)
        if d < h + 3.5 and (best is None or d < best[0]):
            best = (d, "h" if horiz else "v", c, h, m["group"].startswith("Walls/Exterior"))
    if best is None:
        raise ValueError(f"no wall at ({x}, {y})")
    return best[1:]


def _wall_members(o, c, h):
    out = []
    for m in _frame():
        if not (m["group"].startswith("Walls/") or m["group"].startswith("Roof/Great room beam")) or m["name"] in ("Top plate", "Bottom plate"):
            continue
        lo, hi = m["min"], m["max"]
        if o == "h" and lo[1] < c + h - 0.1 and hi[1] > c - h + 0.1:
            out.append((lo[0], hi[0], lo[2], hi[2], m["name"]))
        if o == "v" and lo[0] < c + h - 0.1 and hi[0] > c - h + 0.1:
            out.append((lo[1], hi[1], lo[2], hi[2], m["name"]))
    return out


def _wall_route(d, r):
    """drop point in the top plate and the path down to the box: returns (x_top, y_top, [points below the plate...])"""
    o, c, h, ext = _host(d["x"], d["y"])
    mem = _wall_members(o, c, h)
    u = d["x"] if o == "h" else d["y"]
    zb = d["z"] + 2.0
    # the box goes beside a stud, never in one
    for (a, b, z0, z1, nm) in mem:
        if a - 1.6 < u < b + 1.6 and z0 < d["z"] < z1:
            u = a - 1.6 if u < (a + b) / 2 else b + 1.6
    # cable position across the wall: the middle, or beside a truss chord that sits on this plate, or off the wet-wall pipes
    cc = c
    if o == "v" and _in_chord(c, r + 0.1):
        a_, b_ = _chord(_ci(c))
        cc = (b_ + r + 0.15) if (d["x"] > c and b_ + r + 0.15 < c + h) or a_ - r - 0.15 < c - h else (a_ - r - 0.15)
    elif o == "v" and h > 2.5 and not ext:
        cc = c + (1.4 if d["x"] > c else -1.4)
    def clear(uu):
        if o == "h" and (_in_chord(uu, r + 0.15) or (ext and _in_rafter(uu, r + 0.15))):
            return False
        return not any(a - r - 0.1 < uu < b + r + 0.1 and z1 > zb and z0 < S.PLATE - 3.0 for (a, b, z0, z1, nm) in mem)
    if clear(u):
        ut, below = u, []
    else:
        cands = sorted((abs(v - u), v) for v in [u + k * 0.5 for k in range(-80, 81)] if clear(v))
        ut = cands[0][1]
        below = [(ut, zb), (u, zb)]
    P = (lambda uu, zz: (uu, cc, zz)) if o == "h" else (lambda uu, zz: (cc, uu, zz))
    pts = [P(ut, S.PLATE + r + 0.1)] + ([P(ut, zb)] if not below else [P(ut, below[0][1]), P(u, zb)])
    if o == "h":
        d["x"] = round(u, 2)
    else:
        d["y"] = round(u, 2)
    d["_wr"] = dict(o=o, cc=cc, zb=zb, mem=mem, u=u, r=r, P=P, ext=ext)
    return pts


def _drop_offsets(d, width=1.1, xt=None):
    """where further cables can come down into the same box, each through its own hole, 1.1 in. apart (spaced, not bundled):
    within the box's width, clear of studs and (in a wall along x) of the truss chords over the plate"""
    w = d["_wr"]
    o, zb, mem, r = w["o"], w["zb"], w["mem"], w["r"]
    def clear(uu):
        if o == "h" and (_in_chord(uu, r + 0.15) or (w.get("ext") and _in_rafter(uu, r + 0.15)) or (xt is not None and _bay(uu) != _bay(xt))):
            return False
        return not any(a - r - 0.1 < uu < b + r + 0.1 and z1 > zb - 2.0 and z0 < S.PLATE + 0.1 for (a, b, z0, z1, nm) in mem)
    cands = sorted({round(k * 1.1, 2) for k in range(-int(width / 1.1), int(width / 1.1) + 1)}, key=lambda v: (abs(v), v))
    return [du for du in cands if du == 0 or clear(w["u"] + du)]


def _attic_obstacles():
    """pipes and ducts that pass through the attic floor zone: points every 1.5 in. along each run (x, y, z, radius)"""
    out = []
    for p in PIPES + DUCTS:
        rad = (OD.get(p.get("size"), 2.0) / 2) if "size" in p else p["d"] / 2
        a, b = p["p0"], p["p1"]
        n = max(1, int(math.dist(a, b) / 1.5))
        for i in range(n + 1):
            q = [a[j] + (b[j] - a[j]) * i / n for j in range(3)]
            if S.PLATE - 3.0 < q[2] < ZA + 4.0:
                out.append((q[0], q[1], q[2], rad))
    return out


class _Router:
    """box-to-box cable paths through the attic. Along a chord side a cable takes one of three stapling levels (so cables
    sharing a chord are spaced, never bundled); across the trusses it lies on the chord tops at its own y, at least 1/2 in.
    clear of any other, never within 6 ft of the attic stair opening (no guard strips there) and never at the eaves; where it
    must cross near the stair it uses the guarded chase."""

    def __init__(self):
        self.obst = _attic_obstacles()
        self.boxes = []         # framing in the attic floor zone other than the chords: partition blocking, stair headers, web feet
        for m in _frame():
            g = m["group"]
            if not g.startswith("Roof/"):
                continue
            if m.get("kind") == "prism" and m["name"] == "Web" and m.get("plane") == "yz":
                feet = [p for p in m["pts"] if p[1] < ZA + 3.0]
                if feet:
                    self.boxes.append((m["a0"], m["a1"], min(p[0] for p in feet) - 1.0, max(p[0] for p in feet) + 1.0, ZA, ZA + 3.0))
                continue
            if "min" not in m or "chord" in m["name"].lower():
                continue
            lo, hi = m["min"], m["max"]
            if hi[2] > S.PLATE - 0.5 and lo[2] < ZA + 3.0 and hi[1] - lo[1] < 120 and hi[0] - lo[0] < 120:
                self.boxes.append((lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]))
        for m in _frame():                    # flat 2x4 blocks between the ceiling joists over partitions that run between them
            if not (m["group"].startswith("Walls/Interior") and m["name"] == "Top plate" and m["min"][2] > S.PLATE - 2):
                continue
            lo, hi = m["min"], m["max"]
            cx = (lo[0] + hi[0]) / 2
            hw = (hi[0] - lo[0]) / 2
            if hi[0] - lo[0] > hi[1] - lo[1] or any(min(b_, cx + hw) - max(a_, cx - hw) >= 0.75 for (a_, b_) in _chords()):
                continue                      # a joist over the plate: the plate nails up into it
            k = _bay(cx)
            y = lo[1] + 12.0
            while y < hi[1] - 6.0:
                self.boxes.append((_chord(k)[1], _chord(k + 1)[0], y, y + 3.5, S.PLATE, S.PLATE + 1.5))
                y += 24.0
        self.runs = {}          # round(xc, 1) -> [(y0, y1, level, r)]
        self.cross = []         # (y, x0, x1, r)
        self.slots = {i: [] for i in range(CHASE_N)}
        self.rises = {}         # round(xc, 1) -> [(y, level)]: where a cable climbs from its level to the chord tops
        self.hz = []            # (y, x0, x1, level): cables crossing a truss bay from one chord to the other

    # ---- tests
    def _hit(self, x0, y0, x1, y1, z, r):
        for (bx0, bx1, by0, by1, bz0, bz1) in self.boxes:
            e = r + 0.08
            if bz0 - e < z < bz1 + e and min(x0, x1) < bx1 + e and bx0 - e < max(x0, x1) and min(y0, y1) < by1 + e and by0 - e < max(y0, y1):
                return True
        for (ox, oy, oz, orad) in self.obst:
            m_ = 0.9                       # boots and collars are wider than the duct
            if abs(oz - z) > orad + r + m_:
                continue
            if min(x0, x1) - orad - r - m_ < ox < max(x0, x1) + orad + r + m_ and min(y0, y1) - orad - r - m_ < oy < max(y0, y1) + orad + r + m_:
                return True
        return False

    def level_free(self, xc, ya, yb, li, r):
        lo, hi = min(ya, yb), max(ya, yb)
        if (xc > L - 2.5 or xc < 2.5) and Z_LEVELS[li] + r > S.PLATE + S.P_BC - 0.1:
            return False                      # the gable frames' and porch trusses' bottom chords are only 3-1/2 in. deep
        if _in_rafter(xc, r + 0.1) and min(_rafter_room(lo), _rafter_room(hi)) < Z_LEVELS[li] + r + 0.2:
            return False                      # beside a joist's west face, where the rafter comes down to the plate
        for (a, b, l2, r2) in self.runs.get(round(xc, 1), []):
            if l2 == li and a < hi + 1.0 and lo - 1.0 < b:
                return False
        for (y, l2) in self.rises.get(round(xc, 1), []):
            if Z_LEVELS[l2] < Z_LEVELS[li] and lo - 1.0 < y < hi + 1.0:
                return False
        if STAIR[0] - 1.0 < xc < STAIR[2] + 1.0 and lo < STAIR[3] + 4.0 and STAIR[1] - 4.0 < hi:
            return False            # the stair opening's headers span that bay
        return not self._hit(xc, lo, xc, hi, Z_LEVELS[li], r)

    def rise_free(self, xc, y, li):
        """a cable rising at (xc, y) from level li to the chord tops crosses no cable on a higher level"""
        for (a, b, l2, r2) in self.runs.get(round(xc, 1), []):
            if Z_LEVELS[l2] > Z_LEVELS[li] and a - 1.0 < y < b + 1.0:
                return False
        return True

    def pick_level(self, xc, ya, yb, r, rise_at=()):
        # a run that rises to the joist tops: the shorter it is, the higher its level (so a longer run from the same box, lower
        # down, never has a shorter one's rise cross it); one that stays on its face takes the lowest free level
        if rise_at:
            zt_, zb_ = max(Z_LEVELS), min(Z_LEVELS)
            target = zt_ - (zt_ - zb_) * min(1.0, abs(yb - ya) / 160.0)
            order = sorted(range(len(Z_LEVELS)), key=lambda i: abs(Z_LEVELS[i] - target))
        else:
            order = range(len(Z_LEVELS))
        for li in order:
            if self.level_free(xc, ya, yb, li, r) and all(self.rise_free(xc, y, li) for y in rise_at):
                return li
        return None

    def cross_free(self, y, xa, xb, r):
        lo, hi = min(xa, xb), max(xa, xb)
        if not (EAVE_CROSS < y < D - EAVE_CROSS):
            return False
        if CHASE_Y0 - 2.5 < y < CHASE_Y1 + 2.5:
            return False
        if lo < STAIR[2] + 72.0 and STAIR[0] - 72.0 < hi and STAIR[1] - 72.0 < y < STAIR[3] + 72.0:
            return False
        for (y2, a, b, r2) in self.cross:
            if a < hi + 1.0 and lo - 1.0 < b and abs(y2 - y) < r + r2 + 0.6:
                return False
        return not self._hit(lo, y, hi, y, Z_CH, r)

    def slot_free(self, i, xa, xb):
        lo, hi = min(xa, xb), max(xa, xb)
        return all(not (a < hi + 1.0 and lo - 1.0 < b) for (a, b) in self.slots[i])

    # ---- claims
    def take_run(self, xc, ya, yb, li, r):
        if abs(ya - yb) > 0.01:
            self.runs.setdefault(round(xc, 1), []).append((min(ya, yb), max(ya, yb), li, r))

    def connect(self, A, B, r):
        """points from the box A up into the attic, across, and down into box B (A, B: stubs)"""
        best = None
        for xa in A["xcs"]:
            for xb in B["xcs"]:
                if abs(xa - xb) < 0.05:
                    li = self.pick_level(xa, A["y"], B["y"], r)
                    if li is not None:
                        self.take_run(xa, A["y"], B["y"], li, r)
                        z = Z_LEVELS[li]
                        return A["local"](z, xa)[::-1] + B["local"](z, xb)
                    continue
                lo, hi = min(A["y"], B["y"]), max(A["y"], B["y"])
                if _bay(xa) == _bay(xb):                                  # same joist bay: straight across it at one level
                    for yx in [A["y"], B["y"]] + [c for k in range(1, 60) for c in (A["y"] + 1.25 * k, B["y"] - 1.25 * k, A["y"] - 1.25 * k, B["y"] + 1.25 * k)]:
                        for li in range(len(Z_LEVELS)):
                            z = Z_LEVELS[li]
                            if not (self.level_free(xa, A["y"], yx, li, r) and self.level_free(xb, yx, B["y"], li, r)):
                                continue
                            if self._hit(xa, yx, xb, yx, z, r) or any(l2 == li and abs(y2 - yx) < 1.0 + r and a < max(xa, xb) and min(xa, xb) < b
                                                                     for (y2, a, b, l2) in self.hz):
                                continue
                            self.take_run(xa, A["y"], yx, li, r)
                            self.take_run(xb, yx, B["y"], li, r)
                            self.hz.append((yx, min(xa, xb), max(xa, xb), li))
                            return A["local"](z, xa)[::-1] + [(xa, yx, z), (xb, yx, z)] + B["local"](z, xb)
                cands = [A["y"], B["y"]] + [c for k in range(1, 160) for c in (A["y"] + 1.25 * k, A["y"] - 1.25 * k, B["y"] + 1.25 * k, B["y"] - 1.25 * k)
                                            if lo - 200.0 <= c <= hi + 200.0]
                for yx in cands:
                    if not self.cross_free(yx, xa, xb, r):
                        continue
                    la = self.pick_level(xa, A["y"], yx, r, rise_at=(yx,))
                    lb = self.pick_level(xb, yx, B["y"], r, rise_at=(yx,)) if la is not None else None
                    if lb is None:
                        continue
                    cost = abs(yx - A["y"]) + abs(yx - B["y"])
                    if best is None or cost < best[0]:
                        best = (cost, xa, xb, yx, la, lb, None)
                    break
        if best is None:                      # through the guarded chase
            for xa in A["xcs"]:
                for xb in B["xcs"]:
                    for i in range(CHASE_N):
                        yx = CHASE_Y0 + CHASE_PITCH * i
                        if not self.slot_free(i, xa, xb):
                            continue
                        la = self.pick_level(xa, A["y"], yx, r, rise_at=(yx,))
                        lb = self.pick_level(xb, yx, B["y"], r, rise_at=(yx,)) if la is not None else None
                        if lb is not None:
                            best = (0, xa, xb, yx, la, lb, i)
                            break
                    if best:
                        break
                if best:
                    break
        if best is None:
            raise ValueError(f"no attic path from {A['name']} to {B['name']}")
        _, xa, xb, yx, la, lb, slot = best
        self.take_run(xa, A["y"], yx, la, r)
        self.take_run(xb, yx, B["y"], lb, r)
        self.rises.setdefault(round(xa, 1), []).append((yx, la))
        self.rises.setdefault(round(xb, 1), []).append((yx, lb))
        if slot is None:
            self.cross.append((yx, min(xa, xb), max(xa, xb), r))
        else:
            self.slots[slot].append((min(xa, xb), max(xa, xb)))
        za, zb = Z_LEVELS[la], Z_LEVELS[lb]
        if max(xa, xb) > L and min(xa, xb) < L:          # onto the porch: down off the house joists in the last bay, then over the
            zp = S.PLATE + S.P_BC + 0.45                 # gable frame's bottom chord, through the closure's notch, across the porch chords
            xh_, xp_ = (xa, xb) if xa < xb else (xb, xa)
            mid = [(xh_, yx, Z_CH), (L - 6.0, yx, Z_CH), (L - 6.0, yx, zp), (xp_, yx, zp)]
            if xa > xb:
                mid = mid[::-1]
            return A["local"](za, xa)[::-1] + [(xa, yx, za)] + mid + [(xb, yx, zb)] + B["local"](zb, xb)
        return A["local"](za, xa)[::-1] + [(xa, yx, za), (xa, yx, Z_CH), (xb, yx, Z_CH), (xb, yx, zb)] + B["local"](zb, xb)


def _faces(x, r):
    """the two chord faces of the truss bay that holds x, nearer first"""
    k = _bay(x)
    w, e = _chord(k)[1] + r + 0.15, _chord(k + 1)[0] - r - 0.15
    return [w, e] if x < (_cc(k) + _cc(k + 1)) / 2 else [e, w]


WIRING = {}          # circuit -> [dict(a, b, wire, kind)] in pulling order (a = "panel" for the home run)


def _stub(d, r, pts=None):
    """where a box's cable meets the attic, and its path down to the box"""
    t = d["t"]
    name = f"{d['room']} {t} ({d['id']})"
    if t == "LP" and d["y"] < 0:                       # front porch light (exposed rafters): down the front wall, out through the ledger
        xw = 568.5                                     # wall bay east of the door's kings, inside the rafter bay x 565.5-588
        zl = S.FP_LEDGER_TOP - 3.25
        dd = S.FP_RAFTER_D * math.sqrt(1 + S.FP_PITCH ** 2)
        zr = lambda y_: S.FP_LEDGER_TOP + (y_ + 1.9375) * S.FP_PITCH - dd / 2       # mid-depth of the rafters
        xf = S.FRONT[0] + 24.0 * math.floor((d["x"] - S.FRONT[0]) / 24.0) + 1.5 + r + 0.05   # stapled to the bay's west rafter
        yf = d["y"] + 0.75 + r + 0.05                  # then along the light block's north face, down into the box
        loc = lambda z, xc: [(xc, 2.75, z), (xw, 2.75, z), (xw, 2.75, S.PLATE + r + 0.1), (xw, 2.75, zl), (xw, -3.0, zl),
                             (xf, -3.0, zr(-3.0)), (xf, yf, zr(yf)), (d["x"], yf, zr(yf)), (d["x"], yf, d["z"] + 0.5)]
        return dict(name=name, xcs=_faces(xw, r), y=2.75, local=loc)
    if t == "LA":                                      # attic lampholder on the east face of the rafter at x 480, by the stair
        xc = _chord(_ci(d["x"]))[1] + r + 0.15
        return dict(name=name, xcs=[xc], y=d["y"], local=lambda z, xc_: [(xc_, d["y"], z), (xc_, d["y"], ZA + 0.6), (d["x"], d["y"], d["z"])])
    if t in ("L", "LR", "FAN", "EF", "SD", "LP"):
        if _in_chord(d["x"], 2.4):
            c_ = _cc(_ci(d["x"]))
            d["x"] = c_ + (3.25 if d["x"] >= c_ else -3.25)
        ztop = S.PLATE if (d["t"] == "LP" and d["x"] > L) else (S.PLATE - 0.625 if d["x"] > L or d["y"] < 0 else CEIL) + 2.125

        # east porch lights (open to the trusses): the cable runs along the north face of the light block, down into the box
        yr = d["y"] + 0.75 + r + 0.05 if (d["t"] == "LP" and d["x"] > L) else d["y"]

        def loc(z, xc, d=d, ztop=ztop, yr=yr):
            xe = d["x"] + (3.5 if xc > d["x"] else -3.5) if d["t"] == "EF" else d["x"]     # bath fans: into the housing beside the collar
            return [(xc, yr, z), (xe, yr, z), (xe, yr, ztop)]
        return dict(name=name, xcs=_faces(d["x"], r), y=yr, local=loc)
    if pts is None:
        pts = _wall_route(d, r)
    xt, yt = pts[0][0], pts[0][1]
    box = d.get("_box") or d
    box.setdefault("_uses", [0])
    if "_wr" in box:
        offs = _drop_offsets(box, 4.4 if any(e.get("gang") == box["id"] for e in DEV) else 1.1, xt=xt)
    else:
        offs = [0.0]
    ci_ = _ci(xt)
    a_, b_ = _chord(ci_)
    if a_ - 1.2 - r < xt < b_ + 1.2 + r:              # beside a chord already (a wall under a joist): that face, or the far side of its bay
        far = (_chord(ci_ + 1)[0] - r - 0.15) if xt > (a_ + b_) / 2 else (_chord(ci_ - 1)[1] + r + 0.15)
        xcs = [xt, far]
    else:
        xcs = _faces(xt, r)
    def loc(z, xc, xt=xt, yt=yt, pts=pts, box=box, offs=offs, d=d):
        k = box["_uses"][0]
        box["_uses"][0] += 1
        du = offs[k % len(offs)] if k else 0.0
        if du == 0.0:
            return [(xc, yt, z), (xt, yt, z)] + pts
        w = box["_wr"]
        P = w["P"]
        u = w["u"] + du
        p0, p1 = P(u, S.PLATE + w["r"] + 0.1), P(u, d["z"] + 2.0)
        return [(xc, p0[1], z), (p0[0], p0[1], z), p0, p1]
    return dict(name=name, xcs=xcs, y=yt, pts=pts, local=loc)


def _dist(A, B):
    return abs(A["xcs"][0] - B["xcs"][0]) + abs(A["y"] - B["y"])


def _best_order(start, items, stubs):
    """the order of a chain (lights on a switch leg, alarms) with the least total cable, from the box it starts at"""
    import itertools
    if len(items) > 7:
        out, here, rest = [], start, items[:]
        while rest:
            q = min(rest, key=lambda d: _dist(stubs[here["id"]], stubs[d["id"]]))
            rest.remove(q)
            out.append(q)
            here = q
        return out
    best = None
    for perm in itertools.permutations(items):
        L_ = sum(_dist(stubs[a["id"]], stubs[b["id"]]) for a, b in zip((start,) + perm[:-1], perm))
        if best is None or L_ < best[0]:
            best = (L_, list(perm))
    return best[1]


def build_wiring():
    """every circuit from its breaker, box to box in pulling order: receptacles and switch boxes in a chain, each switch's lights
    on a switch leg from its box, a 3-way pair joined by 3-wire travelers, the smoke/CO alarms in a chain with a 3-wire
    interconnect"""
    CABLES.clear()
    WIRING.clear()
    R = _Router()
    byid = {d["id"]: d for d in DEV}
    circuits = [c for c in CIRCUITS if c["wire"] != "-"]
    order = {c["n"]: i for i, c in enumerate(circuits)}
    # home runs: two rows of holes in the top plate over the panel, 1.35 in. apart; up to listed cable stackers on the chords
    # either side of the panel bay; each to its own place in the chase
    ja, jb = _chord(_bay(PANEL["x0"] + 2.0))[1], _chord(_bay(PANEL["x0"] + 2.0) + 1)[0]      # the joist faces either side of the panel bay
    slots = [(ja + 0.6 + 1.25 * j, S.PLATE + 0.8 + 1.25 * i) for i in range(3) for j in range(4)] + \
            [(jb - 0.6 - 1.25 * j, S.PLATE + 0.8 + 1.25 * i) for i in range(3) for j in range(4)]
    ypan = (PANEL["y0"] + PANEL["y1"]) / 2
    stubs = {}
    wall = [d for d in DEV if d["ckt"] in order and not d["gang"]]
    for d in wall:
        stubs[d["id"]] = _stub(d, CABLE_R[next(c["wire"] for c in circuits if c["n"] == d["ckt"])])
    for d in DEV:                                     # a switch sharing a 2-gang box: beside its partner, through the same hole
        if d["gang"] and d["ckt"] in order:
            A = byid[d["gang"]]
            o = _host(A["x"], A["y"])[0]
            sg = 1.0 if (d["x"] - A["x"] if o == "h" else d["y"] - A["y"]) >= 0 else -1.0
            if o == "h":
                d["x"], d["y"] = round(A["x"] + 2.0 * sg, 2), A["y"]
            else:
                d["x"], d["y"] = A["x"], round(A["y"] + 2.0 * sg, 2)
            pa = stubs[A["id"]]["pts"]
            last = pa[-1]
            pts = pa[:-1] + [((last[0] + 2.0 * sg) if o == "h" else last[0], (last[1] + 2.0 * sg) if o == "v" else last[1], last[2])]
            d["_box"] = A
            stubs[d["id"]] = _stub(d, 0.25, pts=pts)
    for c in circuits:
        n, wire = c["n"], c["wire"]
        r = CABLE_R[wire]
        k = order[n]
        devs = [d for d in DEV if d["ckt"] == n]
        links = []
        sw = [d for d in devs if d["t"] in ("S", "S3")]
        ctl = {i for d in sw for i in d["ctl"]}
        for d in devs:
            if d["t"] in ("L", "LR", "FAN", "EF", "LP", "LX", "LV"):
                assert d["id"] in ctl, f"light {d['id']} has no switch"
            for i in d["ctl"]:
                assert byid[i]["ckt"] == n, f"{d['id']} switches {i} on another circuit"
        same_gang = [d for d in sw if d["gang"] and byid[d["gang"]]["ckt"] == n]
        feeds = [d for d in devs if d["t"] not in ("L", "LR", "FAN", "EF", "LP", "LX", "LV", "SD") and d not in same_gang]
        sds = [d for d in devs if d["t"] == "SD"]
        feeds += sds                       # the alarm nearest the chain gets the feed; the rest hang off it on 3-wire
        # pull order: nearest next box, starting where the home run reaches the attic
        xh = PANEL["x0"] + 1.6 + 1.3 * (k % 10)          # in the joist bay over the panel (the joist at x 273-1/2 sits on the plate)
        yh = PANEL["y0"] + (0.95 if k < 10 else 2.85)
        sx, sz = slots[k]
        yk = CHASE_Y0 + CHASE_PITCH * k
        R.slots[k].append((min(sx, sx), max(sx, sx)))
        here = dict(xcs=[sx], y=yk)
        todo = feeds[:]
        prev = None
        while todo:
            nxt = min(todo, key=lambda d: _dist(here, stubs[d["id"]]))
            todo.remove(nxt)
            B = stubs[nxt["id"]]
            if prev is None:              # home run: panel, stacker, chase, then along a chord to the first box
                head = [(xh, yh, PANEL["z1"]), (xh, yh, S.PLATE + r + 0.1), (sx, ypan, sz), (sx, yk, sz)]
                xb, lb = None, None
                for xb_ in B["xcs"]:
                    lb = R.pick_level(xb_, yk, B["y"], r, rise_at=(yk,))
                    if lb is not None:
                        xb = xb_
                        break
                if lb is not None:                # along its chase slot, then along a chord to the box
                    R.take_run(xb, yk, B["y"], lb, r)
                    R.rises.setdefault(round(xb, 1), []).append((yk, lb))
                    R.slots[k][-1] = (min(sx, xb), max(sx, xb))
                    zb = Z_LEVELS[lb]
                    path = head + [(sx, yk, Z_CH), (xb, yk, Z_CH), (xb, yk, zb)] + B["local"](zb, xb)
                else:                             # chord full there: leave the stacker along its own chord and cross elsewhere
                    A0 = dict(name="the panel stacker", xcs=[sx], y=yk, local=lambda z, xc: [(xc, yk, z)])
                    path = head + R.connect(A0, B, r)
                cab(n, wire, path, f"Circuit {n} home run from the panel to {B['name']}")
                links.append(dict(a="panel", b=nxt["id"], wire=wire, kind="home run"))
            else:
                w_ = f"{wire} UF-B" if (nxt["t"] == "LP" and (nxt["y"] < 0 or nxt["x"] > L)) else wire
                src = prev
                try:
                    path = R.connect(stubs[prev["id"]], B, r)
                except ValueError:                # that way is full: feed it from the nearest box already on the circuit that can reach it
                    done = [byid[i] for l_ in links for i in (l_["a"], l_["b"]) if i in stubs and i != prev["id"]]
                    path = None
                    for alt in sorted({d_["id"]: d_ for d_ in done}.values(), key=lambda d_: _dist(stubs[d_["id"]], B)):
                        try:
                            path = R.connect(stubs[alt["id"]], B, r)
                            src = alt
                            break
                        except ValueError:
                            continue
                    if path is None:
                        raise
                cab(n, w_, path, f"Circuit {n}: {stubs[src['id']]['name']} to {B['name']}")
                links.append(dict(a=src["id"], b=nxt["id"], wire=w_, kind="feed"))
            # what hangs off this box
            if nxt["t"] == "SD":           # the rest of the alarms, chained with the 3-wire interconnect: a branch off the box before
                p_ = nxt
                todo = [d for d in todo if d["t"] != "SD"]
                for q in _best_order(nxt, [d for d in sds if d is not nxt], stubs):
                    w3 = wire.replace("/2", "/3")
                    cab(n, w3, R.connect(stubs[p_["id"]], stubs[q["id"]], CABLE_R[w3]), f"Circuit {n}: alarm interconnect {stubs[p_['id']]['name']} to {stubs[q['id']]['name']}")
                    links.append(dict(a=p_["id"], b=q["id"], wire=w3, kind="alarm interconnect"))
                    p_ = q
            boxes = [nxt] + [d for d in same_gang if d["gang"] == nxt["id"]]
            for s_ in [d for d in boxes if d["t"] in ("S", "S3")]:
                leg_from = s_
                if s_["t"] == "S3":        # its partner: travelers, then the lights from the far switch
                    mate = next(d for d in sw if d is not s_ and d["t"] == "S3" and set(d["ctl"]) == set(s_["ctl"]))
                    if mate in todo:
                        todo.remove(mate)
                    w3 = wire.replace("/2", "/3")
                    cab(n, w3, R.connect(stubs[s_["id"]], stubs[mate["id"]], CABLE_R[w3]), f"Circuit {n}: 3-way travelers {stubs[s_['id']]['name']} to {stubs[mate['id']]['name']}")
                    links.append(dict(a=s_["id"], b=mate["id"], wire=w3, kind="3-way travelers"))
                    leg_from = mate
                p_ = leg_from
                for q in _best_order(leg_from, [byid[i] for i in s_["ctl"]], stubs):
                    w_ = f"{wire} UF-B" if (q["t"] == "LP" and (q["y"] < 0 or q["x"] > L)) else (wire.replace("/2", "/3") if q["t"] == "FAN" else wire)
                    cab(n, w_, R.connect(stubs[p_["id"]], stubs[q["id"]], r), f"Circuit {n}: switch leg {stubs[p_['id']]['name']} to {stubs[q['id']]['name']}")
                    links.append(dict(a=p_["id"], b=q["id"], wire=w_, kind="switched" if p_ is leg_from else "switched, next light"))
                    # an open porch's pendant takes one cable only (a 1/2 in. pancake, 6 cu in.): the next light is fed from the
                    # porch's wall-light box again, not through this one
                    if not (q["t"] == "LP" and (q["y"] < 0 or q["x"] > L) and p_["t"] == "LX"):
                        p_ = q
            if nxt["t"] != "SD" or prev is None:
                prev = nxt
                here = B
            if nxt["t"] == "J" and n == 12:                                  # liquidtight whip from the disconnect to the heat pump
                x0, y0, z0 = nxt["x"], D + 3.0, nxt["z"]
                cab(n, "LFMC", [(x0, y0, z0), (x0, y0, 20.0), (HP["box"][3] - 2.0, HP["box"][1], 20.0)],
                    "Heat pump whip, 3/4 in. liquidtight with a #10 green ground wire, under 6 ft")
        WIRING[n] = links
    # Class 2: thermostat cable from the air handler's low-voltage board to the thermostat, and the control cable to the heat pump
    ts = byid["ts"]
    lve = dict(t="J", x=249.75, y=349.0, z=FF + 72.0, room="Laundry", ckt=0, id="ah_lv", ctl=[], gang=None)
    A = _stub(lve, 0.15)
    B = _stub(ts, 0.15)
    cab(0, "18/8 thermostat", [(248.6, 356.0, FF + 72.0), (lve["x"] - 0.5, 356.0, lve["z"]), (lve["x"] - 0.5, lve["y"], lve["z"])] + R.connect(A, B, 0.15), "Thermostat cable, air handler to the thermostat (Class 2)")
    WIRING["LV"] = [dict(a="air handler", b="ts", wire="18/8 thermostat", kind="Class 2"), dict(a="air handler", b="heat pump", wire="18/2 control", kind="Class 2, strapped to the line set")]
    ls = [dd for dd in DUCTS if dd["sys"] == "LS"]
    pts = [ls[0]["p0"]] + [dd["p1"] for dd in ls]
    off = [(p[0] - 2.0, p[1] + 2.0, p[2]) for p in pts]
    cab(0, "18/2 control", off, "Heat pump control cable (Class 2), strapped to the line set")
    # service: meter-main on the north wall; 4/0 Al XHHW-2 in 2-1/2 in. Schedule 80 PVC down the outside of the north wall, through a sleeve in the stem wall, on the
    # ground cover under girder G3 (so nothing hangs in the crawl), then straight up in the joist bay into the panel
    mx = METER["x"]
    xp = 283.0
    zc = 2.0
    yc = METER["y"] + 1.0
    yr = 370.0                                  # just inside the north stem wall
    cab(0, "4/0 Al XHHW, 2-1/2 in. PVC", [(mx, yc, METER["z"] - 15.0), (mx, yc, zc), (mx, yr, zc), (xp, yr, zc), (xp, ypan, zc), (xp, ypan, PANEL["z0"])],
        "Service feeder, meter-main to panel (4/0 Al XHHW-2, 4 wire, in 2-1/2 in. Schedule 80 PVC)")
    return CABLES


# ====================================================================== heating, cooling, exhaust
# the air handler stands beside the water heater at the laundry's north end (owner, 2026-12-15), its back to the north wall.
# Near that wall the roof leaves only about 10 in. over the ceiling, so its supply and return run in a dropped ceiling (BULKHEAD)
# over the north end, south to where the attic is high enough, then up into it
AH = dict(box=(227.25, 354.75, FF + 30, 248.25, 376.25, FF + 84), name="Air handler, multi-position, upflow, 2-1/2 ton, 21 in. cabinet, 5 kW heat strip")
AH_STAND = (225.75, 352.5, FF, 249.75, 378.5, FF + 30)          # return plenum / stand with the filter rack, 30 in. tall, the return in its west side
Z_BH = 130.5                       # duct centres in the dropped ceiling
BULKHEAD = (177.25, 286.0, 249.75, D - 5.5 - 0.5, Z_BH - 9.0)   # x0, y0, x1, y1, underside z (about 7 ft 6 in. over the floor)
# heat pump outside the pantry wall: no bedroom window beside it, and well away from the dryer cap
# heat pump outside the kitchen's north wall (no window there), 10 ft or more from bedroom 3's window, clear of the eave drip
HP = dict(box=(456.0, D + 30.0, 4.0, 492.0, D + 66.0, 40.0), name="Heat pump outdoor unit, 2-1/2 ton, variable speed")
HP_PAD = (453.0, D + 27.0, 0.0, 495.0, D + 69.0, 4.0)
ZD = S.PLATE + 3.5 + 23.0         # duct centres in the attic (as with the trusses, 26-1/2 in. over the plates): the 14 in. trunk's bottom clears the R-49 blown fiberglass (about 18-20 in. per the bag chart)
Y_TRUNK = 228.0                    # supply trunk, east-west over the laundry / bedroom 3 line
X_PLEN = 228.0                     # supply plenum and north-south trunk: up through a framed opening in the ceiling joists (S.CEIL_OPENINGS)
# 2-1/2 ton (Manual J to confirm: about 20-24k Btu/h cooling for this envelope), about 350 cfm per ton for dehumidification
_REG = [   # name, x, y, design cfm at 3 tons: every boot centred in a ceiling joist bay (x = 16k + 9-1/2), off the beds, tubs and fans
    ("Master bedroom", 57.5, 150.0, 110), ("Master bedroom", 89.5, 36.0, 110), ("Master bath", 105.5, 276.0, 70),
    ("Walk-in closet", 41.5, 280.0, 30),
    ("Bedroom 2", 345.5, 84.0, 110), ("Bedroom 3", 345.5, 270.0, 110), ("Bath 2", 233.5, 140.0, 40), ("Laundry", 201.5, 262.0, 30),
    ("Living", 425.5, 90.0, 160), ("Living", 521.5, 150.0, 110), ("Dining", 617.5, 60.0, 110), ("Kitchen", 617.5, 252.0, 110),
    ("Kitchen", 473.5, 296.0, 50)]
_CFM_TOTAL = 875.0                 # 2.5 tons x 350 cfm
REGISTERS = []                     # name, x, y, branch duct diameter (in.), cfm
for (_n, _x, _y, _c) in _REG:
    _c = round(_c * _CFM_TOTAL / sum(r_[3] for r_ in _REG) / 5.0) * 5
    REGISTERS.append((_n, _x, _y, 4 if _c <= 25 else 5 if _c <= 45 else 6 if _c <= 95 else 7, _c))
# return air from the closed rooms (one central return): a 12 in. insulated jumper duct from the master bedroom's ceiling over the
# trunks to the hall ceiling; through-wall transfer grille pairs (14 x 6, one high on the bedroom side, one low on the hall side,
# in one stud bay) for bedrooms 2 and 3
JUMPERS = [("Master suite", (153.5, 160.0), (281.5, 189.0), 12)]
TRANSFERS = [("Bedroom 2", "h", 168.0, 352.0), ("Bedroom 3", "h", 210.0, 345.0)]
RETURN = (204.0, 189.0, 30, 20)    # return filter grille in the hall ceiling (x, y, width along y, length along x): 4.2 sq ft, about 210 fpm
DUCTS = []                         # dict(sys, d, p0, p1, desc)
ROOF_GAP = 1.5                     # air between a duct and the underside of the rafters
_TH = S.TC / math.cos(math.atan(S.PITCH))


def roof_room(y):
    """the underside of the rafters at plan y, less ROOF_GAP: nothing in the attic goes higher"""
    return S.PLATE + S.HEEL + min(y, D - y) * S.PITCH - _TH - ROOF_GAP


def duct(sys_, d, p0, p1, desc):
    DUCTS.append(dict(sys=sys_, d=d, p0=tuple(round(v, 2) for v in p0), p1=tuple(round(v, 2) for v in p1), desc=desc))


def build_hvac():
    DUCTS.clear()
    xa, yc = (AH["box"][0] + AH["box"][3]) / 2, (AH["box"][1] + AH["box"][4]) / 2
    duct("SUP", 16, (xa, yc, AH["box"][5]), (xa, yc, Z_BH), "Supply plenum up out of the air handler into the dropped ceiling")
    duct("SUP", 16, (xa, yc, Z_BH), (xa, 330.0, Z_BH), "Supply duct south in the dropped ceiling")
    duct("SUP", 16, (xa, 330.0, Z_BH), (X_PLEN, 300.0, Z_BH), "Supply duct in the dropped ceiling, over to its framed opening in the ceiling joists")
    duct("SUP", 16, (X_PLEN, 300.0, Z_BH), (X_PLEN, 300.0, ZD), "Supply duct up through the ceiling into the attic (the roof is high enough here)")
    duct("SUP", 16, (X_PLEN, 300.0, ZD), (X_PLEN, Y_TRUNK, ZD), "Supply plenum to the trunks")
    regs_w = [r_ for r_ in REGISTERS if r_[1] < X_PLEN]
    regs_e = [r_ for r_ in REGISTERS if r_[1] > X_PLEN]
    # trunks reduce as the takeoffs carry the air away: 14 / 12 / 10 / 8 in. by the air still downstream
    td = lambda cfm: 14 if cfm > 450 else 12 if cfm > 300 else 10 if cfm > 150 else 8
    for regs, sgn, nm in ((regs_e, 1, "east"), (regs_w, -1, "west")):
        xs = sorted({r_[1] for r_ in regs}, key=lambda v: sgn * v)
        x0 = X_PLEN
        for xk in xs:
            down = sum(r_[4] for r_ in regs if sgn * r_[1] >= sgn * xk)
            if abs(xk - x0) > 0.01:
                duct("SUP", td(down), (x0, Y_TRUNK, ZD), (xk, Y_TRUNK, ZD), f"Supply trunk {nm}, {td(down)} in. ({down} cfm on)")
            x0 = xk
    for (room, x, y, d, cfm) in REGISTERS:
        where = "" if sum(1 for r_ in REGISTERS if r_[0] == room) == 1 else f" at {x / 12:.0f} ft, {y / 12:.0f} ft"
        zc = roof_room(y) - d / 2.0                     # the highest the duct's centre can be under the top chords there
        if zc >= ZD:
            duct("SUP", d, (x, Y_TRUNK, ZD), (x, y, ZD), f"Branch to {room}{where} ({cfm} cfm)")
            duct("SUP", d, (x, y, ZD), (x, y, CEIL), f"Boot and ceiling register, {room}{where}")
        else:                                           # toward the eave: it follows the roof slope down to its boot
            m_s = (ZD + d / 2.0 + ROOF_GAP + _TH - S.PLATE - S.HEEL) / S.PITCH
            y_s = m_s if y < D / 2 else D - m_s
            duct("SUP", d, (x, Y_TRUNK, ZD), (x, y_s, ZD), f"Branch to {room}{where} ({cfm} cfm)")
            duct("SUP", d, (x, y_s, ZD), (x, y, zc), f"Branch to {room}{where}, down under the roof toward the eave")
            duct("SUP", d, (x, y, zc), (x, y, CEIL), f"Boot and ceiling register, {room}{where}")
    # return: one filter grille in the hall ceiling, 16 in. R-8 duct up over the jumper and the supply trunk, down into the
    # dropped ceiling, north in it and down beside the water heater into the side of the stand
    rx, ry = RETURN[0], RETURN[1]
    zr = S.PLATE + 3.5 + 56.0
    rd = "Return duct, 16 in. (hall ceiling filter grille to the air handler)"
    for a_, b_ in [((rx, ry, CEIL), (rx, ry, zr)), ((rx, ry, zr), (rx, 230.0, zr)), ((rx, 230.0, zr), (rx, 296.0, 172.0)),
                   ((rx, 296.0, 172.0), (rx, 296.0, Z_BH)), ((rx, 296.0, Z_BH), (rx, 340.0, Z_BH)), ((rx, 340.0, Z_BH), (214.5, 366.0, Z_BH)),
                   ((214.5, 366.0, Z_BH), (214.5, 366.0, FF + 18.0)), ((214.5, 366.0, FF + 18.0), (AH_STAND[0] + 3.0, 366.0, FF + 18.0))]:
        duct("RET", 16, a_, b_, rd)
    zj = S.PLATE + 3.5 + 40.0      # over the supply trunks and branches
    for (nm, a, b, dj) in JUMPERS:
        nmj = f"{nm} return jumper (12 in. R-8 flex: bedroom ceiling grille, over the trunks, to the hall ceiling grille)"
        duct("RET", dj, (a[0], a[1], CEIL), (a[0], a[1], zj), nmj)
        duct("RET", dj, (a[0], a[1], zj), (b[0], b[1], zj), nmj)
        duct("RET", dj, (b[0], b[1], zj), (b[0], b[1], CEIL), nmj)
    # exhaust: bath fans and the range hood to roof caps, the dryer in a joist bay and out through the rim
    zroof = lambda y: S.PLATE + S.HEEL + min(y, D - y) * S.PITCH
    duct("EXH", 4, (108.0, 330.0, CEIL), (108.0, 330.0, ZA + 6), "Master bath fan")
    duct("EXH", 4, (108.0, 330.0, ZA + 6), (108.0, 340.0, zroof(340.0)), "to a roof cap (north slope)")
    duct("EXH", 4, (204.0, 100.0, CEIL), (204.0, 100.0, ZA + 6), "Hall bath fan")
    duct("EXH", 4, (204.0, 100.0, ZA + 6), (204.0, 88.0, zroof(88.0)), "to a roof cap (south slope)")
    duct("EXH", 6, (569.5, 366.0, FF + 66), (569.5, 366.0, ZA + 2.5), "Range hood, 6 in., up through the ceiling (in the joist bay beside the range's centre)")
    duct("EXH", 6, (569.5, 366.0, ZA + 2.5), (569.5, 342.0, zroof(342.0) + 1.0), "to a roof cap 3 ft or more up the slope from the soffit vents")
    # dryer: 4 in. rigid metal, from a floor box beside the dryer straight down into its joist bay, north in the bay and out through
    # the rim to a hooded cap 27 in. above grade (M1502): about 9 ft of rigid duct, two elbows and an offset, about 18 ft equivalent (M1502.4.5.1)
    # the transition runs behind the dryer and past its north end to a floor box (still reachable, between it and the water heater); the
    # rigid duct runs north in the joist bay east of the plumbing-wall LVLs (the west bay has the water heater's blocking)
    duct("DRY", 4, (181.4, 300.0, FF + 10), (181.4, 316.0, FF + 10), "Dryer transition behind the dryer, past its north end (semi-rigid, under 8 ft)")
    duct("DRY", 4, (181.4, 316.0, FF + 10), (201.0, 318.0, FF + 4), "Dryer transition to the floor box between the dryer and the water heater")
    duct("DRY", 4, (201.0, 318.0, FF + 4), (201.0, 318.0, 26.9), "Dryer duct down through the floor into the joist bay")
    duct("DRY", 4, (201.0, 318.0, 26.9), (201.0, D + 6.0, 26.9), "Dryer duct north in the joist bay (no low spot) and through the rim to a hooded wall cap")
    # line set: from the air handler down through the laundry floor, east under the joists, north under girders G3 and G4
    xl_ = 456.0
    yl = AH_STAND[1] - 2.5                      # clear of the stand, the control cable strapped beside it
    duct("LS", 2.5, (247.0, yl, FF + 40.0), (247.0, yl, 19.0), "Line set from the air handler coil down through the laundry floor, tight to the stand's front corner")
    duct("LS", 2.5, (247.0, yl, 19.0), (xl_, yl, 19.0), "Line set east under the joists (insulated, strapped)")
    duct("LS", 2.5, (xl_, yl, 19.0), (xl_, 368.0, 16.0), "Line set north under the water lines, strapped to hangers")
    duct("LS", 2.5, (xl_, 368.0, 16.0), (xl_, 374.0, 10.0), "Line set down to its sleeve in the stem wall (course 4)")
    duct("LS", 2.5, (xl_, 374.0, 10.0), (xl_, D + 10.0, 10.0), "Line set out through its sleeve in the north stem wall")
    duct("LS", 2.5, (xl_, D + 10.0, 10.0), (xl_ + 2.0, HP["box"][1], 12.0), "Line set to the heat pump")
    return DUCTS


def build():
    pl, el, hv = build_plumbing(), build_electrical(), build_hvac()
    build_wiring()
    build_supports()
    return pl, el, hv


# ====================================================================== supports: every hanger, clip, strap, stand and staple
# IRC Table P2605.1 (PEX 32 in. horizontal, PVC 4 ft, CPVC 3 ft; vertical at each floor), M1601.4.4 / maker (ducts 4 ft, flex
# 5 ft max: 4 ft used), NEC 334.30 (NM within 12 in. of a box and every 4-1/2 ft), 352.30 (PVC conduit), line set per maker (4 ft)
SUPPORTS = []          # dict(cat, name, nom, x, y, z, run)
SUP_RULES = [          # (category, product, where, spacing) for the schedule on P-2
    ("PEX under the floor", "Plastic J-hook / PEX hanger, nailed to the joist bottom", "PEX lanes across the joists in the crawl", "32 in."),
    ("PEX in a joist bay", "Nail-on PEX clip on the joist side", "PEX running with the joists inside a bay", "32 in."),
    ("PEX through framing", "bored holes (no hanger); stub-out bracket at every fixture", "PEX through joists, studs and plates", "each stub"),
    ("PEX at the floor", "PEX floor grommet + clip under the subfloor", "every PEX riser through the floor", "each"),
    ("Drain or vent, horizontal", "Perforated plastic strap or J-hook hanger from the framing", "PVC drains and vents under the floor and in the attic", "4 ft"),
    ("Drain or vent, vertical", "PVC riser clamp at the floor / top plate", "every drain or vent riser through a floor or plate", "each"),
    ("Low pipe in the crawl", "Adjustable pipe stand on a paver over the ground cover", "condensate, pan drain, line set and pipes under 15 in. above grade", "3-4 ft"),
    ("Buried pipe", "4 in. sand bedding (continuous support)", "main, hall branch, sewer, water service", "continuous"),
    ("Duct", "1-1/2 in. duct strap from the rafters or a 2x4 cleat across them", "supply trunks, branches, return jumper, exhaust ducts", "4 ft"),
    ("Dryer duct", "Galvanized strap to the joist sides", "rigid dryer duct in its joist bay", "4 ft"),
    ("Line set", "Insulated line-set hanger (cushioned clamp)", "line set under the floor", "4 ft"),
    ("Conduit", "PVC conduit strap / stand", "service feeder in 2-1/2 in. PVC", "6 ft"),
    ("Cable", "Insulated NM staple", "NM along the chords and studs; within 12 in. of each box", "4-1/2 ft"),
]


def _pts_along(a, b, sp, end=6.0):
    L_ = math.dist(a, b)
    if L_ < 6.0:
        return []
    if L_ < 24.0:
        return [[(a[i] + b[i]) / 2 for i in range(3)]]
    n = max(1, math.ceil((L_ - 2 * end) / sp))
    return [[a[i] + (b[i] - a[i]) * (end + (L_ - 2 * end) * k / n) / L_ for i in range(3)] for k in range(n + 1)]


def _joists_at(y):
    """x centres and faces of the floor joists (and LVLs) under a given y"""
    return sorted(((xa + xb) / 2, xa, xb) for (xa, xb, ya, yb, k, bi) in S.floor_joists() if ya - 0.5 <= y <= yb + 0.5)


def _in_crawl_reach(q):
    """a support point under the floor that is inside the stem walls, above the ground"""
    return S.BLK + 1.0 < q[0] < L - S.BLK - 1.0 and S.BLK + 1.0 < q[1] < D - S.BLK - 1.0 and q[2] > 0.5


def build_supports():
    """every hanger, clip, strap, clamp, stand and staple, each on something that can hold it"""
    SUPPORTS.clear()
    ZJT = ZJ + 7.25
    sup = lambda cat, nom, q, run: SUPPORTS.append(dict(cat=cat, name=f"{cat}: {nom}", nom=nom, x=round(q[0], 2), y=round(q[1], 2), z=round(q[2], 2), run=run))

    def floor_run(a, b, sp, pex, size, desc, zone):
        """a horizontal run under the floor (zone 'below') or in the joist depth (zone 'in')"""
        along_x = abs(b[0] - a[0]) > abs(b[1] - a[1])
        if along_x:                                   # across the joists: on the joists themselves, every other one or closer
            y = (a[1] + b[1]) / 2
            lo, hi = sorted((a[0], b[0]))
            js = [c for (c, xa, xb) in _joists_at(y) if lo - 0.1 <= c <= hi + 0.1]
            if zone == "in":
                if js:
                    return                            # through bored holes in each joist (16 in.)
                js = [min(_joists_at(y), key=lambda j: abs(j[0] - (lo + hi) / 2))[0]] if _joists_at(y) else []
                for c in js:                          # a short arm between two joists: a J-hook on the nearer one
                    zq = a[2] + (b[2] - a[2]) * ((c - a[0]) / (b[0] - a[0]) if abs(b[0] - a[0]) > 0.01 else 0.5)
                    sup("Drain or vent, horizontal" if not pex else "PEX in a joist bay", "J-hook on the nearest joist", (c, y, zq), desc)
                return
            keep, last = [], None
            for c in js:
                if last is None or c - last >= sp - 0.5 or c == js[-1]:
                    if last is not None and c - last > sp + 0.5 and keep:
                        pass
                    keep.append(c)
                    last = c
            for c in keep:
                t = (c - a[0]) / (b[0] - a[0])
                q = (c, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)
                if _in_crawl_reach(q):
                    sup("PEX under the floor" if pex else "Drain or vent, horizontal", "J-hook on the joist bottom" if pex else f"{size} J-hook / strap from the joist", q, desc)
            return
        for q in _pts_along(a, b, sp):                # along the joists: a clip on a joist face if it's close, else a strap across the bay
            if not _in_crawl_reach(q):
                continue
            js = _joists_at(q[1])
            near = min((min(abs(q[0] - xa), abs(q[0] - xb)) for (c, xa, xb) in js), default=99.0)
            if near <= 2.5:
                sup("PEX in a joist bay" if pex else "Drain or vent, horizontal", "nail-on PEX clip on the joist side" if pex else f"{size} J-hook on the joist side", q, desc)
            else:
                sup("PEX in a joist bay" if pex else "Drain or vent, horizontal", "strap across the bay, nailed to both joists", q, desc)

    for p in PIPES:
        a, b = p["p0"], p["p1"]
        if math.dist(a, b) < 1.0:
            continue
        pex, cpvc = "PEX" in p["size"], "CPVC" in p["size"]
        sp = 32.0 if pex else (36.0 if cpvc else 48.0)
        dxy = math.hypot(b[0] - a[0], b[1] - a[1])
        zlo, zhi = min(a[2], b[2]), max(a[2], b[2])
        inside = S.BLK < a[0] < L - S.BLK and S.BLK < a[1] < D - S.BLK
        if dxy < 0.5:                                          # vertical: a clamp where it passes the floor or a top plate (inside the house)
            if not inside:
                continue
            for zc, where in ((FF - S.SUB - 0.5, "floor"), (S.PLATE, "plate")):
                if zlo < zc - 1 < zc + 1 < zhi:
                    if pex:
                        sup("PEX at the floor" if where == "floor" else "PEX through framing", "PEX floor grommet + clip" if where == "floor" else "plate hole", (a[0], a[1], zc), p["desc"])
                    else:
                        sup("Drain or vent, vertical", f"{p['size']} riser clamp", (a[0], a[1], zc), p["desc"])
            continue
        if zhi < 0.0:
            continue                                           # bedded in its trench
        zm = (a[2] + b[2]) / 2
        if zhi < ZJ - 0.1:                                     # below the joists, in the crawl
            if zm <= 15.0:
                for q in _pts_along(a, b, 36.0):
                    if _in_crawl_reach(q):
                        sup("Low pipe in the crawl", "adjustable pipe stand on a paver", q, p["desc"])
            else:
                floor_run(a, b, sp, pex, p["size"], p["desc"], "below")
        elif zm <= ZJT and zlo >= ZJ - 2.0:                    # in the floor framing
            floor_run(a, b, sp, pex, p["size"], p["desc"], "in")
        elif zlo >= S.PLATE - 0.5:                             # in the attic: straps to the rafters and joists
            for q in _pts_along(a, b, 48.0):
                sup("Drain or vent, horizontal", f"{p['size']} strap hanger from a rafter or joist", q, p["desc"])
        elif FF < zm < S.PLATE and any(k in p["desc"] for k in ("heater", "T&P", "manifold", "Water heater")):
            for q in _pts_along(a, b, sp):                     # exposed on the closet walls: clipped to the studs
                sup("PEX through framing" if pex else "Drain or vent, horizontal", "pipe clip on the wall framing", q, p["desc"])
    for f in FIXTURES:                                         # stub-out brackets at the fixture supplies
        for k_, st in (f.get("stubs") or {}).items():
            sup("PEX through framing", "stub-out bracket (drop-ear)", st[:3], f["n"])
    for d_ in DUCTS:
        a, b = d_["p0"], d_["p1"]
        dxy = math.hypot(b[0] - a[0], b[1] - a[1])
        if dxy < 0.5 or math.dist(a, b) < 6:
            continue
        zm = (a[2] + b[2]) / 2
        if d_["sys"] == "LS":
            for q in _pts_along(a, b, 48.0):
                if not _in_crawl_reach(q):
                    continue
                if q[2] > 15:
                    js = _joists_at(q[1])
                    near = min((abs(q[0] - c) for (c, xa, xb) in js), default=99.0)
                    sup("Line set", "line-set hanger on the joist" if near < 3 else "line-set hanger on a strap across the bay", q, d_["desc"])
                else:
                    sup("Low pipe in the crawl", "adjustable pipe stand on a paver", q, d_["desc"])
        elif d_["sys"] == "DRY":
            if zm < FF:
                for q in _pts_along(a, b, 48.0):
                    if _in_crawl_reach(q):
                        sup("Dryer duct", "galvanized strap to the joist sides", q, d_["desc"])
        elif zm > S.PLATE:
            for q in _pts_along(a, b, 48.0):
                off = abs(q[0] - (S.RAFTER_OC * round(q[0] / S.RAFTER_OC)))
                sup("Duct", f"{d_['d']} in. duct strap from the rafter" if off < 4.0 else f"{d_['d']} in. duct strap from a 2x4 cleat across the rafter bay", q, d_["desc"])
    for c_ in CABLES:
        a, b = c_["p0"], c_["p1"]
        if c_["wire"].startswith("4/0"):
            dxy = math.hypot(b[0] - a[0], b[1] - a[1])
            for q in _pts_along(a, b, 72.0 if dxy > 0.5 else 36.0):
                if q[2] > -0.5 and (_in_crawl_reach(q) or q[2] > FF):
                    sup("Conduit", "2-1/2 in. PVC strap / stand", q, c_["desc"])
            continue
        if "/" not in c_["wire"] or c_["wire"].startswith("18/"):
            continue
        dxy = math.hypot(b[0] - a[0], b[1] - a[1])
        if "UF" in c_["wire"] and (min(a[1], b[1]) < 0.0 or min(a[0], b[0]) > L - 0.5):
            for q in _pts_along(a, b, 48.0, end=6.0):          # open porch: UF stapled along its rafter / chord / block, any slope (340.10, 334.30)
                sup("Cable", "UF staple", q, c_["desc"])
            continue
        if dxy > 0.5 and abs(a[2] - b[2]) < 0.1 and S.PLATE < a[2] < ZA and abs(a[0] - b[0]) < 0.05 and math.dist(a, b) > 30:
            for q in _pts_along(a, b, 54.0, end=10.0):         # stapled along the side of a chord
                sup("Cable", "insulated NM staple", q, c_["desc"])
        elif dxy < 0.1 and FF + 6 < min(a[2], b[2]) and max(a[2], b[2]) < S.PLATE and abs(a[2] - b[2]) > 66:
            for q in _pts_along(a, b, 54.0, end=12.0)[1:-1]:   # a long drop down a stud bay: stapled to the stud
                sup("Cable", "insulated NM staple", q, c_["desc"])
    for n_, links in WIRING.items():                           # within 12 in. of every box a cable enters, and of the panel
        for l_ in links:
            for i_ in (l_["a"], l_["b"]):
                if i_ == "panel":
                    sup("Cable", "insulated NM staple", (PANEL["x0"] + 4, (PANEL["y0"] + PANEL["y1"]) / 2, PANEL["z1"] + 8.0), f"Circuit {n_}: above the panel")
                    continue
                d_ = next((d for d in DEV if d["id"] == i_), None)
                if d_ is None:
                    continue
                if d_["t"] == "LP" and (d_["y"] < 0 or d_["x"] > L):
                    continue                                   # open porch pancakes: the UF staples along the run land within 12 in.
                if d_["t"] in ("L", "LR", "FAN", "EF", "SD", "LP", "LA"):
                    sup("Cable", "insulated NM staple", (d_["x"], d_["y"], CEIL + 4.0), f"Circuit {n_}: at the {d_['room']} {d_['t']} box")
                else:
                    sup("Cable", "insulated NM staple", (d_["x"], d_["y"], d_["z"] + 9.0), f"Circuit {n_}: at the {d_['room']} {d_['t']} box")
    return SUPPORTS

def counts():
    from collections import Counter
    build()
    pipe_len = Counter()
    for p in PIPES:
        pipe_len[(p["sys"], p["size"])] += math.dist(p["p0"], p["p1"]) / 12
    duct_len = Counter()
    for d_ in DUCTS:
        duct_len[(d_["sys"], d_["d"])] += math.dist(d_["p0"], d_["p1"]) / 12
    devs = Counter(d_["t"] for d_ in DEV)
    return pipe_len, duct_len, devs


if __name__ == "__main__":
    pl, dl, dv = counts()
    for k, v in sorted(pl.items()):
        print("pipe", k, round(v, 1), "ft")
    for k, v in sorted(dl.items()):
        print("duct", k, round(v, 1), "ft")
    print("devices", dict(dv))
    print("DFU", dfu_total(), "load", {k: round(v) for k, v in load_calc().items()})
    print("tank (house in.)", TANK)
