"""Structure of Option C: foundation, floor framing, walls, trusses and porches. Every structural dimension lives here;
make_structure.py draws the S-sheets from it.

Units: inches.  Plan origin: outside south-west corner of the wall framing (the floor plan's origin).
x runs east, y runs north, z is height above finished grade (grade taken level at the house).

Design basis (same as the Cozy Cabin, Central Texas):
    IRC 2021 prescriptive framing where a table applies; members outside the tables checked with the 2018 NDS
    (Southern Pine No. 2 values after the 2013 change; LVL 2.0E).
    Wind 115 mph (ultimate), exposure C (open country).  Seismic Design Category A.  Ground snow 5 psf (roof live 20 psf governs).
    Soil: sandy loam, footings sized for 1,500 psf (IRC Table R401.4.1 presumptive value for the weakest soil class),
    every footing bottom 30 in. below grade on undisturbed soil (no frost in Central Texas).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))

# ------------------------------------------------------------------ overall
L, D = 672.0, 384.0                  # house wall framing, outside to outside: 56'-0" x 32'-0"
PORCH_E = (L, 0.0, L + 144.0, D)     # east porch, 12' x 32', under the main roof
FRONT = (444.0, -96.0, 636.0, 0.0)   # front (south) porch, 16' x 8', shed roof

# ------------------------------------------------------------------ heights (z above grade)
Z_PIER = 12.0                        # top of house piers
GIR_D = 11.25                        # (3) 2x12 PT girders
JST_D = 7.25                         # 2x8 floor joists
SUB = 0.75                           # 3/4 T&G plywood subfloor
FF = Z_PIER + GIR_D + JST_D + SUB    # 31.25: top of subfloor
STUD = 104.625                       # precut 9 ft stud
WALL_H = STUD + 4.5                  # single bottom plate + double top plate: 109-1/8
PLATE = FF + WALL_H                  # 140.375: top of wall plates = truss bearing
PITCH = 6.0 / 12.0
# ROOF FRAMING (rafter study, 2026-12-17): stick-framed rafters on a ridge board, ceiling joists as the rafter ties, instead of
# the stock trusses. The east porch keeps 6 stock trusses (no wall under them to tie rafters), ordered with a raised heel so
# their top chords lie in the rafters' roof plane.
RAFTER = "2x10"
RAFTER_D = 9.25                      # 2x10 rafters, Southern Pine No. 2
RAFTER_OC = 16.0
SEAT = 5.5                           # birdsmouth seat cut: full bearing on the 2x6 wall's plates
_COS = math.cos(math.atan(PITCH))
HEEL = RAFTER_D / _COS - SEAT * PITCH    # 7.59: top of rafter above the plate at the wall's outside face (a truss's "heel")
EAVE, RAKE = 16.0, 12.0              # horizontal eave overhang (rafter tails), rake overhang (ladder)
SPAN = 384.0
RISE = SPAN / 2 * PITCH              # 96 in.
RIDGE = PLATE + HEEL + RISE          # top of the rafters at the ridge
TC = RAFTER_D                        # roof member depth under the deck (rafters; the porch trusses' 2x4 chords are P_TC)
CJ = "2x10"
CJ_D = 9.25                          # ceiling joists 2x10 @ 16 in. (the rafter ties), on the plates; their tops are the attic floor
BC = CJ_D
P_TC = 3.5                           # porch trusses: 2x4 top and bottom chords
P_BC = 3.5
TAIL_D = 5.5                         # the rafter tails past the wall are ripped down to 5-1/2 in. deep (a level cut under the tail,
                                     # from the sheathing out), so the soffit, the sub-fascia and the front porch roof sit as with the trusses
RIDGE_BOARD = "2x12"                 # deeper than the rafters' 10-3/8 in. plumb cut (R802.4.2)
RIDGE_D = 11.25
ATTIC_CLEAR = RISE + HEEL - TC / _COS - BC          # attic floor (top of the ceiling joists) to the rafters' underside at the ridge
ATTIC_CLEAR_RIDGE = RIDGE - RIDGE_D - (PLATE + BC)  # to the bottom of the ridge board
# bearing lines for the ceiling joists (they lap over them; the rafter thrust goes through the laps, R802.5.2)
CJ_BEAR_MASTER = 240.0               # the master suite's bath / closet wall (x 0 - 174)
CJ_BEAR_HALL = 210.0                 # the hall's north wall (x 174 - 384)
GR_BEAM_Y = 212.5                    # great room: a dropped, exposed glulam beam (x 384 - 672)
GR_BEAM = dict(nom="5-1/8 x 16-1/2 glulam 24F-V4 DF, architectural appearance, stained", b=5.125, d=16.5)
GR_BEAM_TOP = PLATE                  # the ceiling joists lap on its top, like on a wall's plates
GR_BEAM_BOT = GR_BEAM_TOP - GR_BEAM["d"]
GR_BEAM_X = (382.25, 670.0)       # 3-1/2 in. into each wall, on a post in the wall: the west wall's studs, the east wall's inner 3-1/2 in.
GR_POST_W = dict(nom="(4) 2x4 built-up post in the wall", x0=382.25, x1=385.75, y0=GR_BEAM_Y - 3.0, y1=GR_BEAM_Y + 3.0)   # beside the hall opening's north king
GR_POST_E = dict(nom="(4) 2x6 built-up post in the wall", x0=666.5, x1=672.0, y0=GR_BEAM_Y - 3.0, y1=GR_BEAM_Y + 3.0)
DECK_T = 0.625                       # 5/8 roof sheathing

# porches
PORCH_DECK = FF - 6.25               # 25.0: porch deck, 6-1/4 in. below the floor: with the door sill about 1 in. up, the
                                     # step down from the threshold stays under 7-3/4 in. (R311.3.1)
DECKING = 1.0                        # 5/4 x 6 PT decking
PJ_D = 7.25                          # 2x8 PT porch joists
PG_D = 9.25                          # (2) 2x10 PT porch girders
Z_PPIER = PORCH_DECK - DECKING - PJ_D - PG_D       # 7.5: top of porch piers
STEP_RISERS = 3
STEP_PAD = 2.0                       # concrete landing pad at the foot of the steps, top 2 in. above grade
RISER = (PORCH_DECK - STEP_PAD) / STEP_RISERS      # 7-2/3 in. (IRC max 7-3/4)
TREAD = 11.0                         # IRC min 10 in.

LVL = dict(nom="(2) 1-3/4 x 11-7/8 LVL 2.0E", b=3.5, d=11.875)   # east porch beams, front and back lines
LVL_TOP = PLATE                      # flush with the wall plates: porch trusses bear at the same height as the house trusses
LVL_BOT = LVL_TOP - LVL["d"]
EP_POST_X = L + 144.0 - 2.75         # east porch posts: centre 2-3/4 in. in from the porch corners
EP_POSTS = [(EP_POST_X, 2.75), (EP_POST_X, D - 2.75)]

FP_PITCH = 2.0 / 12.0
FP_RAFTER = "2x6"
FP_RAFTER_D = 5.5
FP_POST_Y = -93.0
FP_POSTS = [(447.0, FP_POST_Y), (497.0, FP_POST_Y), (583.0, FP_POST_Y), (633.0, FP_POST_Y)]   # two at the corners, two framing the front door
FP_OVER = 0.0                        # no overhang past the beam: the porch roof edge and gutter sit on the beam line
# The porch roof tucks under the 16 in. rafter tails: at the tail ends the porch roof surface
# stays 1-1/2 in. below the underside of the tails, which sets the rafter tops at the wall.
TAIL_BOT_AT_EAVE = PLATE + HEEL - EAVE * PITCH - TAIL_D / math.cos(math.atan(PITCH))
# and 2-1/2 in. more, so the porch roofing and its ribs clear the 2x6 sub-fascia on the tail ends (and the main gutter stops at the
# porch ends)
FP_LEDGER_TOP = math.floor((TAIL_BOT_AT_EAVE - 1.5 - 2.5 - (DECK_T + 0.75) + EAVE * FP_PITCH) * 4) / 4
FP_RAFTER_TOP_AT_BEAM = FP_LEDGER_TOP - (0 - FP_POST_Y) * FP_PITCH
RIDGE_SLOT = (24.0, 648.0)        # ridge vent slot: over the house only, 2 ft in from each end (R806.2: ridge 40-50%)
RIDGE_NFA = (RIDGE_SLOT[1] - RIDGE_SLOT[0]) / 12 * 8.0
LIVING_WEST_FACE = 386.25            # the living room's west wall face (drywall), beside the wood stove
FP_LIGHT = (576.0, -48.0)           # porch light: pancake box on a 2x6 block between the rafters at x 564 / 588 (exposed roof)
EP_LIGHTS = [(756.0, 96.0), (756.0, 288.0)]   # east porch lights: pancake boxes on 2x4 blocks between the bottom chords (open to the trusses)
FP_BEAM = dict(nom="(2) 2x8 flush beam", d=7.25)
FP_BEAM_TOP = FP_RAFTER_TOP_AT_BEAM
FP_BEAM_BOT = FP_BEAM_TOP - FP_BEAM["d"]
FP_HEADROOM = FP_BEAM_BOT - PORCH_DECK

# ------------------------------------------------------------------ girders and piers (house)
GIRDER = "(3) 2x12 PT (UC4A), Southern Pine No. 2"
GIRDER_W = 4.5
GIRDER_LINES = [2.25, 128.0, 256.0, D - 2.25]          # bearing lines, front to back: the front / back stem walls (the joists' ends) and girders G2, G3
GIRDER_NAMES = ["G1", "G2", "G3", "G4"]
PERIM_SPACING = 66.0                                   # 5'-6": the outside girders carry the walls, roof and ceiling
INTER_SPACING = 66.0                                   # same grid as the outside lines: one layout, girder plies stay 18 ft or shorter
PIER_D = 12.0                                          # round concrete column, cardboard form tube
PIER_D_POST = 16.0                                     # under a porch post: the girder ends bear on the pier beside the post
# G2A (rafter study): a short girder in the middle bay under the hall's north wall (it carries the ceiling joists now) and the
# great room beam's west post; the floor joists run on over it. Its top is level with G2 / G3.
EXTRA_GIRDERS = [dict(name="G2A", y=211.0, x0=180.0, x1=390.0, xs=[186.0, 252.0, 318.0, 384.0])]


# ------------------------------------------------------------------ perimeter foundation: continuous footing + 8 in. CMU stem wall
# under all four outside walls; a 2x8 PT sill flat on the bond beam carries the joist ends (the sill top is where the old outside
# girders' tops were, so the floor and everything above stay put). Piers only on the two inside girder lines and the porches.
STEM = True
BLK = 7.625              # 8 in. CMU, actual width; outside face on the framing line
COURSE = 8.0
N_COURSE = 5             # 4 hollow + a grouted bond-beam course on top
SILL_T = 1.5             # 2x8 PT sill, flat
BLK_TOP = 12.0 + 11.25 - SILL_T                  # 21.75 (Z_PIER + GIR_D - sill)
STEM_FTG_TOP = BLK_TOP - N_COURSE * COURSE       # -18.25
STEM_FTG_T = 12.0
STEM_FTG_BOT = STEM_FTG_TOP - STEM_FTG_T         # -30.25
STEM_FTG_W = 20.0       # 16 in. would bear about 1,560 psf on 1,500 psf soil under the walls' 1,480 plf (roof, ceiling, wall, floor)
STEM_WC = BLK / 2                                # wall / footing centreline, in from the outside face of the framing
STEM_F_OUT = STEM_WC - STEM_FTG_W / 2            # -6.19: footing edge outside the framing line
STEM_F_IN = STEM_WC + STEM_FTG_W / 2             # 13.81
SEWER_STEP = (594.0, 626.0)                      # north wall: the footing steps down one course where the building drain passes
END_PIER_IN = 18.0                               # G2 / G3 end piers: centred 18 in. in from the end walls (4-3/8 in. off the block), pads poured with the wall footing
BOLT_OC = 48.0                                   # 5/8 in. J-bolts in the grouted bond beam, 10 in. from each sill end
BOLT_D = 0.625
HOLDDOWN = "HDU5-SDS2.5"     # at the two east corner posts: a 5/8 in. rod cast into the corner footing, up the grouted corner cell
HOLDDOWN_CAP = 5645.0        # lb allowable (catalogue, wind)
HD_SEG = "HDU2-SDS2.5"       # at each east-wall shear segment end (beside the three openings): rod cast into the wall footing
HD_SEG_CAP = 3075.0          # lb allowable (catalogue, wind)
SID_BOT = BLK_TOP        # the siding (and its drip flashing) stops at the top of the block, so the crawl doors keep 16 in. clear
CMU_PLF = 160.0          # 5 courses of 8 in. block, bond beam grouted, cells at dowels grouted (about 48 psf x 3.33 ft)


def _xs(step):
    n = int(round(660.0 / step))
    return [round((6.0 + i * 660.0 / n) * 4) / 4 for i in range(n + 1)]


def house_piers():
    """piers on the inside girder lines G2, G3 (the outside walls stand on the stem wall); the end piers sit END_PIER_IN (18 in.) in from the
    end walls, clear of the wall, their pads poured with the wall footing"""
    out = []
    for gi, y in enumerate(GIRDER_LINES):
        if gi in (0, 3):
            continue
        xs = _xs(INTER_SPACING)
        xs[0], xs[-1] = END_PIER_IN, L - END_PIER_IN
        for x in xs:
            out.append(dict(x=x, y=y, line=GIRDER_NAMES[gi], kind="house", combined=x in (END_PIER_IN, L - END_PIER_IN)))
    for g in EXTRA_GIRDERS:
        for x in g["xs"]:
            out.append(dict(x=x, y=g["y"], line=g["name"], kind="house", combined=False))
    return out


# ------------------------------------------------------------------ porch framing
EP_GIRDERS = [700.0, EP_POST_X]                        # east porch girders run north-south
EP_PIER_YS = {700.0: [6.0, 99.0, 192.0, 285.0, 378.0], EP_POST_X: [2.75, 99.0, 192.0, 285.0, D - 2.75]}
FP_GIRDERS = [-20.0, FP_POST_Y]                        # front porch girders run east-west
FP_PIER_XS = {-20.0: [435.0, 501.0, 567.0, 633.0], FP_POST_Y: [447.0, 497.0, 583.0, 633.0]}   # back row: pads poured against the south wall footing
FP_GIRDER_X = {-20.0: (432.0, 636.0), FP_POST_Y: (444.0, 636.0)}


def porch_piers():
    out = []
    for x in EP_GIRDERS:
        for y in EP_PIER_YS[x]:
            out.append(dict(x=x, y=y, line="EP", kind="porch", corner=(x == 700.0 and y in (6.0, 378.0)), combined=(x == 700.0 and y in (6.0, 378.0))))
    for y in FP_GIRDERS:
        for x in FP_PIER_XS[y]:
            out.append(dict(x=x, y=y, line="FP", kind="porch", combined=(y == FP_GIRDERS[0])))   # back row: pad poured against the wall footing
    return out


# ------------------------------------------------------------------ floor joists
JOIST = "2x8 Southern Pine No. 2 @ 16 in. o.c."
JOIST_OC = 16.0
# north-south partitions get a doubled joist centred under them (x of wall centreline, y ranges the wall covers).  Wherever a
# wall overlaps a bay the doubled joist runs the whole bay, girder to girder (a joist never ends mid-span under a wall).
PARTITIONS_NS = [(78.0, 240.0, D), (174.0, 0.0, D), (240.0, 0.0, 168.0), (252.0, 210.0, D), (384.0, 0.0, D),
                 (432.0, 300.0, D), (280.5, 298.0, 378.0)]
# extra full-span joists (x centre, bay index): under the hall tub (about 1,000 lb filled, with a bather, x 177-238, y 74-104)
# the joists go to 8 in. o.c. (checked in checks())
TUB = dict(x0=177.0, x1=238.0, y0=74.0, y1=104.0, W=1000.0, bay=0)
# and under the wood stove and its 54 x 56 hearth: stove up to 600 lb (the owner's stove: weigh or read the manual) + a
# masonry hearth pad about 400 lb, on four legs; the joists go to 8 in. o.c. there too
HEARTH = dict(x0=393.0, x1=447.0, y0=6.5, y1=62.5, W=1000.0, bay=0)
EXTRA_JOISTS = [(200.0, 0), (216.0, 0), (408.0, 0), (424.0, 0), (440.0, 0)]
# rafter study: the master suite's bath / closet wall (y 240, x 0 - 174) now carries ceiling joists; it stands 16 in. off G3, so
# the middle bay's joists under it go to 8 in. o.c. (checked in checks() like the tub)
MASTER_WALL = dict(x0=5.5, x1=174.0, y0=238.25, y1=241.75, bay=1)
EXTRA_JOISTS += [(x, 1) for x in (9.5, 25.5, 41.5, 57.5, 89.5, 105.5, 121.5, 137.5, 153.5)]


# ---- wood stove (owner's, from the cabin): front corner of the living room; pipe straight out the front wall through an
#      insulated thimble to a Class A chimney up the outside, through the eave overhang between two truss tails
STOVE_X = 420.0                # centre of stove, thimble and chimney: centred in the stud bay x 408.75-431.25 and between truss tails 408 / 432
STOVE_Y = 6.5 + 14.0 + 11.0    # stove centre: 14 in. off the wall (with the wall shield), 22 in. deep
CHIM_Y = -8.5                  # centre of the outside chimney (8 in. OD Class A, 2 in. clear of the siding ribs)
THIMBLE_Z = FF + 84.0          # centre of the wall thimble
CHIM_R = 4.0
# 3-2-10 rule (the chimney's listing and IRC R1005; NFPA 211): 3 ft above where it passes the roof, and 2 ft above any roof within 10 ft
_zroof = lambda y: PLATE + HEEL + min(y, D - y) * PITCH + DECK_T + 1.25
CHIM_TOP = max(_zroof(CHIM_Y) + 36.0, _zroof(CHIM_Y + 120.0) + 24.0) + 2.0

WET_WALLS = [(78.0, 3.25), (174.0, 3.25)]          # plumbing walls (x, half-thickness incl. drywall): spaced joists under them, not doubled


def floor_joists():
    """every floor joist as (x0, x1, y0, y1, kind), per bay between girders.  Field joists at 16 in.; doubled joists under the
    other north-south partitions; under each of the two 2x6 plumbing walls one joist under the plates' west edge (the plates nail
    to it) and the rest of the wall's width open, so the drains run straight under the wall and the vents rise off them into it;
    the joists either side of a plumbing wall are about 21-1/2 in. o.c. (checked in checks())."""
    g = GIRDER_LINES
    bay_y = [(1.5, g[1] + 3.0), (g[1] - 3.0, g[2] + 3.0), (g[2] - 3.0, D - 1.5)]
    out = []
    for bi, (ya, yb) in enumerate(bay_y):
        off = 0.0 if bi % 2 == 0 else 1.5
        flanks, clear = [], []
        for (wx, hh) in WET_WALLS:
            for (pa_x, pa, pb) in PARTITIONS_NS:
                if pa_x == wx and min(yb, pb) - max(ya, pa) > 12:
                    w0, w1 = wx - hh + 0.5, wx + hh - 0.5            # the wall's plates
                    flanks.append((w0, w0 + 1.75))                    # one LVL under the plates' west edge carries and nails the wall
                    clear.append((w0, w1 + 3.0))                      # the rest of the wall's width is open: drains run under it
        dbl_x = sorted(set(x for (x, pa, pb) in PARTITIONS_NS
                           if not any(x == wx for wx, _ in WET_WALLS) and min(yb, pb) - max(ya, pa) > 12))
        doubled = [(x - 1.5, x + 1.5) for x in dbl_x]
        for x in joist_xs():
            xa = x - 0.75 + off
            if any(fa - 3.0 < xa + 1.5 and xa < fb for fa, fb in clear):
                continue
            if any(da - 3.0 < xa + 1.5 and xa < db + 3.0 for da, db in doubled):   # the doubled joist under the wall takes its place
                continue
            if any(cb <= xa < cb + 16.5 for ca, cb in clear):             # first joist east of a plumbing wall: wider spacing, LVL
                out.append((xa, xa + 1.75, ya, yb, "LVL beside plumbing wall", bi))
                continue
            out.append((xa, xa + 1.5, ya, yb, "Floor joist", bi))
        for (fa, fb) in flanks:
            out.append((fa, fa + 1.75, ya, yb, "LVL under plumbing wall", bi))
        for (xa, xb) in [(0.0, 1.5), (1.5, 3.0), (L - 3.0, L - 1.5), (L - 1.5, L)]:
            out.append((xa, xb, max(ya, 1.5), min(yb, D - 1.5), "End joist (doubled)", bi))
        for x in dbl_x:                                                   # full bay, girder to girder
            for (xa, xb) in [(x - 1.5, x), (x, x + 1.5)]:
                out.append((xa, xb, ya, yb, "Doubled joist under wall", bi))
        for (x, b_) in EXTRA_JOISTS:
            if b_ == bi:
                out.append((x - 0.75, x + 0.75, ya, yb, "Floor joist", bi))
    # joists of neighbouring bays lap side by side over the girders (the field joists are offset 1-1/2 in. for that); where two
    # land in the same place (end joists, the joists beside the plumbing walls, doubled joists) they butt over the girder's
    # centre instead, 2-1/4 in. of bearing each, and are tied across with a strap (IRC R502.6.1)
    out = [list(j) for j in out]
    for i, a in enumerate(out):
        for b in out[i + 1:]:
            if abs(a[5] - b[5]) != 1 or not (a[0] < b[1] - 0.01 and b[0] < a[1] - 0.01):
                continue
            lo, hi = (a, b) if a[5] < b[5] else (b, a)
            if lo[3] <= hi[2]:
                continue
            gc = g[lo[5] + 1]
            lo[3], hi[2] = gc, gc
    return [tuple(j) for j in out]


def butted_joists():
    """(x0, x1, y) of each pair of joists butted over a girder"""
    js = floor_joists()
    out = []
    for a in js:
        for b in js:
            if b[5] == a[5] + 1 and abs(a[3] - b[2]) < 0.01 and a[0] < b[1] and b[0] < a[1]:
                out.append((max(a[0], b[0]), min(a[1], b[1]), a[3]))
    return out


def _joist_gaps():
    """(centre, next centre) of neighbouring joists in each bay, for the widest spacing"""
    out = []
    for bi in range(3):
        xs = sorted(set((a + b) / 2 for (a, b, ya, yb, k, b_) in floor_joists() if b_ == bi))
        out += list(zip(xs[:-1], xs[1:]))
    return out


def joist_bay(x, y):
    """(x0, x1) of the clear space between joists at plan point (x, y)"""
    lo, hi = -1e9, 1e9
    for (a, b, ya, yb, k, bi) in floor_joists():
        if ya <= y <= yb:
            if b <= x:
                lo = max(lo, b)
            elif a >= x:
                hi = min(hi, a)
            else:
                return None
    return lo, hi


def joist_xs():
    """field joists: 16 in. o.c. from the west end; end joists are doubled at both ends"""
    xs = [16.0 * k for k in range(1, int(L // 16))]
    return [x for x in xs if 4 < x < L - 4]


def bays():
    g = GIRDER_LINES
    face = [7.25, g[1] - GIRDER_W / 2, g[1] + GIRDER_W / 2, g[2] - GIRDER_W / 2, g[2] + GIRDER_W / 2, D - 7.25]   # sill inside edges, girder faces
    return [(face[0], face[1]), (face[2], face[3]), (face[4], face[5])]                  # clear spans


# ------------------------------------------------------------------ rafters, ceiling joists and the porch trusses
# Rafters 2x10 @ 16 in. on a 2x12 ridge board, directly opposite each other; ceiling joists 2x10 @ 16 in. on each rafter's east
# face as the rafter ties (R802.5.2), butted over the bearing walls and the great room beam and spliced there with an MSTA36
# strap on each face (thin, so the attic wiring still runs along both faces of every joist).
RAFTER_XS = [16.0 * k for k in range(1, int(L // 16))]           # 16 .. 656: rafter centres (the gables are framed apart)
TRUSS_OC = 24.0
TRUSS_XS = [L + 24.0 * i for i in range(1, 7)]                    # porch trusses only: 696 .. 816
CHIMNEY_TAIL_CUT = 416.0            # the rafter whose south tail would sit 4 in. from the Class A chimney: its tail is cut off at the wall


def cj_bearing(x):
    """y of the bearing line the ceiling joists butt over at plan x, and what it is"""
    if x < 174.0:
        return CJ_BEAR_MASTER, "wall"
    if x < 384.0:
        return CJ_BEAR_HALL, "wall"
    return GR_BEAM_Y, "beam"


SPLICE_CAP = 2 * 1500.0             # two MSTA36 straps (catalogue tension about 1,500 lb or more each, SP, 16d nails), conservative


def rafters():
    """every rafter pair: x of the rafters (both slopes), their ceiling joist and its bearing"""
    out = []
    for x in RAFTER_XS:
        yb, kind = cj_bearing(x)
        out.append(dict(x=x, xs=x, xn=x, cj=x + 1.5, cj_s=x + 1.5, cj_n=x + 1.5, bear=yb, bear_kind=kind,
                        grade_s="No. 1" if x < 174.0 else "No. 2"))
    return out


# framed openings in the ceiling joists (x0, x1, y0, y1, what): a joist cut and headed off with doubled 2x10 headers in hangers;
# the attic stair has its own (ATTIC_STAIR)
CEIL_OPENINGS = [(194.25, 224.75, 172.75, 207.25, "return filter grille, hall ceiling (north header on the hall's bearing wall)"),
                 (194.25, 240.75, 286.0, 314.0, "supply plenum and return duct over the laundry's dropped ceiling")]


def ceiling_joists(cut=True):
    """(x centre, y0, y1, side, grade) of every ceiling joist: the south one from the south wall to the bearing line's centre,
    the north one from there to the north wall; with cut, the pieces left where a framed opening takes a joist out"""
    out = []
    ops = [(o[0], o[1], o[2] - 3.0, o[3] + 3.0) for o in CEIL_OPENINGS] + [(ATTIC_STAIR[0], ATTIC_STAIR[1], ATTIC_STAIR[2] - 3.0, ATTIC_STAIR[3] + 3.0)]
    for r in rafters():
        yb = r["bear"]
        for (y0, y1, sd, gr) in ((0.0, yb, "S", r["grade_s"]), (yb, D, "N", "No. 2")):
            pieces = [(y0, y1)]
            if cut:
                for (ox0, ox1, oy0, oy1) in ops:
                    if ox0 < r["cj"] < ox1:
                        nxt = []
                        for (a, b) in pieces:
                            if oy1 <= a or oy0 >= b:
                                nxt.append((a, b))
                            else:
                                nxt += [q for q in ((a, oy0), (oy1, b)) if q[1] - q[0] > 1.0]
                        pieces = nxt
            for (a, b) in pieces:
                out.append((r["cj"], a, b, sd, gr))
    return out


def chord_lines():
    """(x0, x1) of every member running north-south on the attic floor, west to east: the gable frames' bottom chords, the ceiling
    joists (with the attic stair's sister and trimmers merged in) and the porch trusses' bottom chords"""
    xs = [(0.0, 1.5)] + [(r["cj"] - 0.75, r["cj"] + 0.75) for r in rafters()] + [(L - 1.5, L)]
    xs += [(x - 0.75, x + 0.75) if x < L + 144.0 else (L + 142.5, L + 144.0) for x in TRUSS_XS]
    sa = ATTIC_STAIR
    xs += [(sa[0] - 1.5, sa[0]), (sa[1], sa[1] + 3.0)]
    xs.sort()
    out = []
    for a, b in xs:
        if out and a <= out[-1][1] + 0.01:
            out[-1] = (out[-1][0], max(out[-1][1], b))
        else:
            out.append((a, b))
    return out


ATTIC_STAIR = (451.75, 474.25, 140.0, 194.0)   # clear opening 22-1/2 x 54 (x0, x1, y0, y1): south of the beam, a joist headed off


def trusses():
    """the east porch's stock trusses (bear on the porch LVL beams); the last one, at the open end, is the GE2 structural gable"""
    return [dict(x=x, kind="GE2" if x == TRUSS_XS[-1] else "PT", bearing="porch beams") for x in TRUSS_XS]


# ------------------------------------------------------------------ loads (psf), service level
ROOF = 15.0 + 20.0          # metal roof, 5/8 deck, underlayment, top chords + 20 psf roof live
CEIL = 10.0 + 20.0          # 5/8 drywall, R-49 blown fiberglass (about 1.2 psf), bottom chords + 20 psf limited attic storage
CEIL_PORCH = 10.0 + 10.0    # porch bottom chord: 10 dead (no ceiling now; kept for lights, bracing, stain) + 10 live (no storage)
FLOOR = 15.0 + 40.0         # framing, subfloor, finishes, partitions + 40 psf live
DECK = 10.0 + 40.0
WALL = 12.0                 # per sq ft of wall
TRIB_ROOF = SPAN / 2 / 12 + EAVE / 12      # ft of roof per foot of bearing wall


def truss_reaction(porch=False, end=False):
    """lb at one bearing of one porch truss"""
    trib = 2.0
    ceil = CEIL_PORCH * (SPAN / 2 / 12) * (1.0 if end else 2.0)
    roof = ROOF * TRIB_ROOF * trib
    gable = 5.0 * (SPAN * RISE / 2 / 144) / 2 if end else 0.0     # siding and framing on the open end truss
    return roof + ceil + gable


CJ_TRIB_WALL = max(CJ_BEAR_MASTER, CJ_BEAR_HALL, GR_BEAM_Y) / 2 / 12   # ft of ceiling on the outside walls (worst: the master's 20 ft joists)


def rafter_reaction():
    """lb at the wall of one rafter and its ceiling joist (16 in. strip)"""
    return (ROOF * TRIB_ROOF + CEIL * CJ_TRIB_WALL) * RAFTER_OC / 12


def bearing_wall_plf(yb):
    """ceiling load (plf) on a bearing line at y, plus the wall's own weight"""
    return CEIL * (yb / 2 + (D - yb) / 2) / 12 + WALL * WALL_H / 12


def gr_beam():
    """great room beam: span (in., post centre to post centre), load (plf), end reaction (lb)"""
    xa = (GR_POST_W["x0"] + GR_POST_W["x1"]) / 2
    xb = (GR_BEAM_X[1] + GR_POST_E["x0"]) / 2
    span = xb - xa
    w = CEIL * (D / 2) / 12 + GR_BEAM["b"] * GR_BEAM["d"] / 144 * 35.0
    return span, w, w * span / 12 / 2


def line_loads():
    """plf on each house girder line"""
    half1 = (GIRDER_LINES[1] - GIRDER_LINES[0]) / 2 / 12
    half2 = (GIRDER_LINES[2] - GIRDER_LINES[1]) / 2 / 12
    wall = WALL * WALL_H / 12
    perim = ROOF * TRIB_ROOF + CEIL * CJ_TRIB_WALL + wall + FLOOR * half1
    inner = FLOOR * (half1 + half2)
    g2a = FLOOR * half2 + bearing_wall_plf(CJ_BEAR_HALL)          # its share of the middle bay's floor and the hall wall
    return {"G1": perim, "G4": perim, "G2": inner, "G3": inner, "G2A": g2a}


def lvl_reactions():
    """east porch beam: (house-end reaction, post-end reaction) in lb, per beam"""
    x_house, x_post = L - 2.75, EP_POST_X
    span = x_post - x_house
    rh = rp = 0.0
    for t in trusses():
        if t["x"] <= L:
            continue
        P = truss_reaction(porch=True, end=(t["x"] == TRUSS_XS[-1]))
        a = t["x"] - x_house
        if a >= span:
            rp += P
            continue
        rp += P * a / span
        rh += P * (span - a) / span
    self_w = 9.0 * span / 12           # LVL weight
    return rh + self_w / 2, rp + self_w / 2


def fp_reactions():
    """front porch: rafter load on the ledger (plf) and post loads (lb)"""
    run = -FP_POST_Y
    ledger = ROOF * (run / 2) / 12
    w_beam = ROOF * (run / 2 + FP_OVER) / 12
    xs = [x for x, _ in FP_POSTS]
    posts = []
    for i, x in enumerate(xs):
        a = FRONT[0] - 6 if i == 0 else (xs[i - 1] + x) / 2
        b = FRONT[2] + 6 if i == len(xs) - 1 else (x + xs[i + 1]) / 2
        f = 1.0 if i in (0, len(xs) - 1) else 1.25
        posts.append(w_beam * (b - a) / 12 * f)
    return ledger, w_beam, posts


# ------------------------------------------------------------------ pier loads and footings
Q_ALLOW = 1500.0
FTG_BOT = -30.0
FTG_TYPES = [("F0", 18.0, 10.0), ("F1", 24.0, 10.0), ("F2", 30.0, 10.0), ("F3", 36.0, 12.0), ("F4", 42.0, 12.0),
             ("F5", 48.0, 12.0)]


def _trib(vals, v, lo, hi):
    s = sorted(vals)
    i = s.index(v)
    a = lo if i == 0 else (s[i - 1] + v) / 2
    b = hi if i == len(s) - 1 else (v + s[i + 1]) / 2
    return a, b


def pier_loads():
    lines = line_loads()
    piers = house_piers() + porch_piers()
    rh, rp = lvl_reactions()
    ledger, w_fp, fp_posts = fp_reactions()
    gable_w = WALL * WALL_H / 12 + 5.0 * (RISE / 2) / 12 + ROOF * (12 + RAKE) / 144 + CEIL * 1.0
    east_w = WALL * WALL_H / 12 + 10.0
    for p in piers:
        P = 0.0
        if p["kind"] == "house":
            xs = [q["x"] for q in piers if q["kind"] == "house" and q["line"] == p["line"]]
            eg = next((g for g in EXTRA_GIRDERS if g["name"] == p["line"]), None)
            a, b = _trib(xs, p["x"], *((eg["x0"], eg["x1"]) if eg else (0.0, L)))
            P += lines[p["line"]] * (b - a) / 12
            if p["line"] == "G3":                          # the master suite's bearing wall, 16 in. off G3: most of it comes here
                lo, hi = max(a, MASTER_WALL["x0"]), min(b, MASTER_WALL["x1"])
                if hi > lo:
                    P += bearing_wall_plf(CJ_BEAR_MASTER) * (GIRDER_LINES[2] - GIRDER_LINES[1] - 16.0) / (GIRDER_LINES[2] - GIRDER_LINES[1]) * (hi - lo) / 12
            if p["line"] == "G2A" and abs(p["x"] - (GR_POST_W["x0"] + GR_POST_W["x1"]) / 2) < 3.0:
                P += gr_beam()[2]                          # the great room beam's west post stands over this pier
            if p["line"] == "G1":                          # front porch ledger on the front wall over this girder
                lo, hi = max(a, FRONT[0]), min(b, FRONT[2])
                if hi > lo:
                    P += ledger * (hi - lo) / 12
            # (the end walls, the gable and the porch beams' house ends stand on the stem wall)
            P += GIR_D / 12 * 4.5 / 12 * 35 * (b - a) / 12     # girder weight
        else:
            if p["line"] == "EP":
                ys = EP_PIER_YS[p["x"]]
                a, b = _trib(ys, p["y"], 0.0, D)
                trib_x = (EP_GIRDERS[1] - EP_GIRDERS[0]) / 2 + ((EP_GIRDERS[0] - L) if p["x"] == EP_GIRDERS[0] else 3.0)
                P += DECK * trib_x / 12 * (b - a) / 12
                if (p["x"], p["y"]) in [tuple(q) for q in EP_POSTS]:
                    P += rp
            else:
                xs = FP_PIER_XS[p["y"]]
                a, b = _trib(xs, p["x"], *FP_GIRDER_X[p["y"]])
                trib_y = (FP_GIRDERS[0] - FP_GIRDERS[1]) / 2 + (abs(FP_GIRDERS[0]) if p["y"] == FP_GIRDERS[0] else 3.0)
                P += DECK * trib_y / 12 * (b - a) / 12
                if p["y"] == FP_POST_Y:
                    P += fp_posts[FP_PIER_XS[FP_POST_Y].index(p["x"])]
        p["load"] = P
    return piers


def footing_for(P, top):
    """smallest square footing that carries P (lb) plus its own weight, the pier column and the soil over it"""
    for (mk, B, t) in FTG_TYPES:
        a = (B / 12) ** 2
        col_h = (top - FTG_BOT - t) / 12
        w = a * t / 12 * 150 + math.pi * 0.25 * col_h * 150 + (a - math.pi * 0.25) * max(0.0, (-FTG_BOT - t) / 12) * 100
        if (P + w) / a <= Q_ALLOW:
            return mk, B, t, (P + w) / a
    raise ValueError(P)


# ------------------------------------------------------------------ wind: porch post uplift and pier overturning (115 mph, exposure C)
UPLIFT_NET_PSF = 15.0      # open porch roof: ASCE 7 roof suction plus pressure under it, 115 mph exposure C, ASD, less 0.6 x dead
UPLIFT_END_PSF = 21.0      # the same in the roof's end zone (the east porch, within about 12 ft of the open east end)
WIND_WALL_PSF = 16.0       # ASD horizontal MWFRS pressure on the walls (windward + leeward), exposure C, about 15 ft high
WIND_ROOF_PSF = 8.0        # on the roof's vertical projection
WIND_CC_WALL_PSF = 24.6    # ASD components and cladding on a gable-end stud: 0.6 x qh 25.9 psf (Kz 0.90 at the gable top,
                           # Kd 0.85) x (GCp 1.40 corner zone + GCpi 0.18)
# connector capacities used in the checks (allowable, DF/SP, wind CD 1.6, catalogue values)
CAP = {"H2.5A": 600.0, "H10A": 1140.0, "A35": 295.0, "ABU66Z": 2300.0, "CBSQ66-SDS2": 4000.0}
EP_POST_BASE = "CBSQ66-SDS2"     # east porch corner posts: cast-in column base (the ABU66Z's 2,300 lb is short of the end-zone uplift)
EAST_A35_OC = 16.0               # A35s from the truss at x 672 to the east wall's top plate


def post_uplift():
    """net wind uplift (lb) at each porch roof post"""
    out = {}
    area_half = ((D / 2 + 16.0) / 12) * ((144.0 + 12.0) / 12)          # each LVL's half of the porch roof, tails and rake included
    span = EP_POST_X - (L - 2.25)
    share = (span / 2 + (L + 156.0 - EP_POST_X)) / 156.0
    for p in EP_POSTS:
        out[tuple(p)] = UPLIFT_END_PSF * area_half * share             # the east porch is the roof's end zone
    _, w_beam, posts = fp_reactions()
    for p, P in zip(FP_POSTS, posts):
        out[tuple(p)] = P * UPLIFT_NET_PSF / ROOF
    return out


def footing_weight(B, t, top, dia=12.0):
    """footing + pier column + the soil standing on the footing (lb)"""
    a = (B / 12) ** 2
    col_h = (top - FTG_BOT - t) / 12
    ac = math.pi * (dia / 24) ** 2
    return a * t / 12 * 150 + ac * col_h * 150 + (a - ac) * max(0.0, (-FTG_BOT - t) / 12) * 100


def base_shear():
    """total horizontal wind on the long side (lb, ASD): walls from grade to the plate, the roof's projection, the porch end"""
    h_wall = (PLATE) / 12
    h_roof = (D / 2) * PITCH / 12
    return WIND_WALL_PSF * (L + 144.0) / 12 * h_wall + WIND_ROOF_PSF * (L + 144.0) / 12 * h_roof


def pier_overturn(p, B, t):
    """(moment, resisting moment) in in-lb for a house pier under its share of the base shear, passive soil ignored"""
    n = sum(1 for q in pier_loads() if q["kind"] == "house")
    H = 0.0 if STEM else base_shear() / n          # the floor diaphragm takes the wind to the stem walls (far stiffer than a pier)
    M = H * (Z_PIER - FTG_BOT)
    dead = p["load"] * (0.45 if p["line"] in ("G1", "G4") else 0.3)
    Mr = 0.6 * (dead + footing_weight(B, t, Z_PIER)) * B / 2
    return M, Mr


def footings():
    out = []
    up = post_uplift()
    for i, p in enumerate(pier_loads()):
        top = Z_PIER if p["kind"] == "house" else Z_PPIER
        mk, B, t, q = footing_for(p["load"], top)
        if (p["kind"] == "house" or up.get((p["x"], p["y"]), 0.0)) and mk == "F0":
            mk, B, t = "F1", 24.0, 10.0           # house piers and the 16 in. post piers: 24 in. minimum (2 in. projection, R403.1.1)
        k = [f[0] for f in FTG_TYPES].index(mk)
        # wind: a porch post's pier and footing must outweigh its uplift (0.6 x weight), a house pier must not tip over
        while True:
            u = up.get((p["x"], p["y"]), 0.0)
            ok_up = 0.6 * footing_weight(B, t, top, PIER_D_POST if u else PIER_D) >= u
            ok_ot = True
            if p["kind"] == "house":
                M, Mr = pier_overturn(p, B, t)
                ok_ot = Mr >= M
            if ok_up and ok_ot:
                break
            k += 1
            mk, B, t = FTG_TYPES[k]
            q = (p["load"] + footing_weight(B, t, top)) / (B / 12) ** 2
        p.update(ftg=mk, B=B, t=t, q=q, mark=f"P{i + 1}", uplift=up.get((p["x"], p["y"]), 0.0),
                 pier_d=PIER_D_POST if up.get((p["x"], p["y"]), 0.0) else PIER_D)
        out.append(p)
    return out


# ------------------------------------------------------------------ member checks (NDS ASD)
SP = {"2x6": (1000, 175, 1.4e6, 1.5, 5.5), "2x8": (925, 175, 1.4e6, 1.5, 7.25), "2x10": (800, 175, 1.4e6, 1.5, 9.25),
      "2x12": (750, 175, 1.4e6, 1.5, 11.25),
      "LVL7": (2600, 285, 2.0e6, 1.75, 7.25),
      "2x10N1": (1050, 175, 1.6e6, 1.5, 9.25)}       # Southern Pine No. 1 (the 20 ft ceiling joists over the master suite)      # 1-3/4 x 7-1/4 LVL 2.0E (the two joists at each plumbing wall)
WET_WALL_PLF = 120.0        # 2x6 plumbing wall: studs, plates, drywall both sides, tile at the tub and shower, pipes


def bend(nom, plies, span_in, w_plf, CD=1.0, Cr=1.0, cont=False):
    Fb, Fv, E, b, d = SP[nom]
    S = plies * b * d * d / 6
    I = plies * b * d ** 3 / 12
    M = w_plf * (span_in / 12) ** 2 / (10 if cont else 8) * 12
    fb = M / S
    V = w_plf * span_in / 12 / 2
    fv = 1.5 * V / (plies * b * d)
    return fb / (Fb * CD * Cr), fv / (Fv * CD)


def tub_joist_check(TUB=TUB):
    """(bending ratio, shear ratio, joists counted) for the worst joist under the hall tub (or another heavy load given the
    same way, e.g. HEARTH): floor load plus the load's weight spread over its footprint, each joist taking the width halfway
    to its neighbours"""
    bi = TUB["bay"]
    a_, b_ = bays()[bi]
    ys, span = a_ - 1.5, b_ - a_ + 3.0
    js = sorted(((xa + xb) / 2, xb - xa, k) for (xa, xb, ya, yb, k, b2) in floor_joists() if b2 == bi)
    cs = [c for c, _, _ in js]
    worst, n = (0.0, 0.0), 0
    for i, (c, w_, k) in enumerate(js):
        lo = (cs[i - 1] + c) / 2 if i else c - 8
        hi = (c + cs[i + 1]) / 2 if i + 1 < len(cs) else c + 8
        ov = min(hi, TUB["x1"]) - max(lo, TUB["x0"])
        if ov <= 0 or not k in ("Floor joist", "LVL beside plumbing wall", "LVL under plumbing wall"):
            continue
        n += 1
        nom = "LVL7" if k.startswith("LVL") else "2x8"
        Fb, Fv, E, b, d = SP[nom]
        Fb *= 1.0 if nom == "LVL7" else 1.15
        wf = FLOOR * (hi - lo) / 12 / 12 + (WET_WALL_PLF / 12 * (0.9 if "under" in k else 0.1) if k.startswith("LVL") else 0.0)  # lb/in
        P = TUB["W"] * ov / (TUB["x1"] - TUB["x0"])
        t0, t1 = TUB["y0"] - ys, TUB["y1"] - ys
        wt = P / (t1 - t0)
        R1 = wf * span / 2 + P * (span - (t0 + t1) / 2) / span
        R2 = wf * span / 2 + P * ((t0 + t1) / 2) / span
        M = 0.0
        for s in range(0, 201):
            x = span * s / 200
            m = R1 * x - wf * x * x / 2 - wt * max(0.0, min(x, t1) - t0) * (x - (t0 + min(max(x, t0), t1)) / 2)
            M = max(M, m)
        fb = M / (b * d * d / 6) / Fb
        fv = 1.5 * max(R1, R2) / (b * d) / Fv
        if fb > worst[0]:
            worst = (fb, fv)
    return worst[0], worst[1], n


def porch_truss_uplift():
    """net wind uplift (lb) at one bearing of a porch truss in the end zone (2 ft wide strip; the end truss: 1 ft + the rake)"""
    return UPLIFT_END_PSF * 2.0 * (D / 2 + EAVE) / 12


def east_wall_shear():
    """wind across the long side: the roof diaphragm spans from the west wall to the east wall and cantilevers 12 ft over the
    open porch; the east wall takes its reaction (lb), shared by its full-height sheathed segments (SDPWS 4.3.3.4.1)"""
    w_house = WIND_WALL_PSF * (WALL_H / 2) / 12 + WIND_ROOF_PSF * (D / 2 * PITCH) / 12       # plf along x: top half of the walls + roof
    w_porch = WIND_ROOF_PSF * (D / 2 * PITCH) / 12
    a, c = L / 12, 144.0 / 12
    V = (w_house * a * a / 2 + w_porch * c * (a + c / 2)) / a
    ops = sorted((o["where"] - o["ro_w"] / 2, o["where"] + o["ro_w"] / 2) for o in openings() if o["wall"] == "East")
    edges = [0.0] + [e for o in ops for e in o] + [D]
    segs = [edges[i + 1] - edges[i] for i in range(0, len(edges), 2)]
    h = WALL_H
    leff = sum(0.0 if h / s > 3.5 else (s * 2 * s / h if h / s > 2.0 else s) for s in segs)
    return dict(V=V, segs=segs, Leff=leff, v=V / (leff / 12))


def gable_stud_check():
    """(bending ratio, tallest stud in.) for the 2x4 gable studs @ 24 in., braced by the strongback at mid-height"""
    th = TC / math.cos(math.atan(PITCH))
    hs = [PLATE + HEEL + min(y, D - y) * PITCH - th - 0.5 - (PLATE + P_BC) for y in range(24, int(D), 24) if abs(y - D / 2) > 2]
    hmax = max(hs)
    span = hmax / 2
    w = WIND_CC_WALL_PSF * 2.0 / 12                     # lb/in on a stud
    M = w * span ** 2 / 8
    return M / (3.5 * 1.5 ** 2 / 6) / (1100 * 1.6 * 1.15), hmax     # the wind bends a gable stud about its weak (1-1/2 in.) axis


def corner_footing(north=False):
    """the combined footing at an east corner: centred on the porch beam's 3-ply post, taking in the porch pier at x 700 and the
    corner of both wall footings; sized by a rigid-footing biaxial check, P/A (1 + 6ex/Lx + 6ey/Ly), to the allowable bearing.
    returns (x0, y0, x1, y1, q_max)"""
    lines = line_loads()
    wplf = lines["G1"] + CMU_PLF
    rh, _ = lvl_reactions()
    py = D - 2.75 if north else 2.75
    pier = next(p for p in pier_loads() if p["kind"] == "porch" and p["x"] == 700.0 and abs(p["y"] - (D - 6.0 if north else 6.0)) < 0.5)
    for hy in range(24, 73, 3):
        for hx in range(24, 61, 3):
            x0, x1 = L - 2.25 - hx, 712.0
            if north and x0 < SEWER_STEP[1] + 2.0:
                continue                                  # keep clear of the stepped footing at the building drain
            y0, y1 = py - hy, py + hy
            loads = [(rh, L - 2.25, py), (pier["load"], 700.0, pier["y"])]
            for q_ in pier_loads():                       # any other porch pier whose footing it reaches: taken in whole
                if q_["kind"] == "porch" and q_ is not pier and q_["line"] == "FP":
                    hb = 9.0 + 3.0
                    if x0 - hb < q_["x"] < x1 + hb and y0 - hb < q_["y"] < y1 + hb:
                        x0, x1 = min(x0, q_["x"] - hb), max(x1, q_["x"] + hb)
                        y0, y1 = min(y0, q_["y"] - hb), max(y1, q_["y"] + hb)
                        loads.append((q_["load"], q_["x"], q_["y"]))
            a = (x1 - x0) * (y1 - y0) / 144
            for xx in range(int(x0), int(L), 12):
                loads.append((wplf, xx + 6.0, py))
            for yy in range(int(max(y0, 0.0)), int(min(y1, D)), 12):
                loads.append((wplf, L - STEM_WC, yy + 6.0))
            w_pad = a * (STEM_FTG_T / 12 * 150.0 + (-STEM_FTG_TOP) / 12 * 100.0)
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            P = sum(w for w, _, _ in loads) + w_pad
            ex = sum(w * (x - cx) for w, x, _ in loads) / P
            ey = sum(w * (y - cy) for w, _, y in loads) / P
            q = P / a * (1 + 6 * abs(ex) / (x1 - x0) + 6 * abs(ey) / (y1 - y0))
            if q <= 0.97 * Q_ALLOW:
                return (x0, y0, x1, y1, q)
    raise ValueError("corner footing")


def stem_checks():
    """the perimeter footing and stem wall: soil bearing (along a wall and at the porch beam corners), the sill anchor bolts in
    shear (wind on the long side, taken by the two end walls) and the wall's weight against the roof's net uplift"""
    lines = line_loads()
    w = STEM_FTG_W / 12
    ftg = w * STEM_FTG_T / 12 * 150.0
    soil = (STEM_FTG_W - BLK) / 12 * (-STEM_FTG_TOP) / 12 * 100.0
    led, _, _ = fp_reactions()
    q_line = (lines["G1"] + led + CMU_PLF + ftg + soil) / w
    rh, _ = lvl_reactions()
    cf = corner_footing()
    q_corner = cf[4]
    sh = east_wall_shear()
    t_seg = sh["v"] * WALL_H / 12
    w_hold = 8.0 * (CMU_PLF + STEM_FTG_W * STEM_FTG_T / 144 * 150.0 + (STEM_FTG_W - BLK) / 12 * (-STEM_FTG_TOP) / 12 * 100.0)
    up_corner = UPLIFT_END_PSF * ((D / 2 + 16.0) / 12) * ((144.0 + 12.0) / 12) * (1 - ((EP_POST_X - (L - 2.25)) / 2 + (L + 156.0 - EP_POST_X)) / 156.0)
    nb = math.ceil((D - 20.0) / BOLT_OC) + 1
    v_bolt = base_shear() / 2 / nb
    z_bolt = {0.5: 650.0, 0.625: 860.0}[BOLT_D] * 1.6          # NDS Table 12E, 1-1/2 in. SP sill on concrete, parallel to grain, wind
    up_plf = 175.0                                               # net roof uplift along the long walls, 115 mph exposure C (truss ties)
    resist = 0.6 * (CMU_PLF + ftg + soil)
    return [(f"Stem wall footing ({STEM_FTG_W:.0f} x {STEM_FTG_T:.0f} continuous; combined {(cf[2] - cf[0]):.0f} x {(cf[3] - cf[1]):.0f} footings at the east corners)",
             f"{q_line:,.0f} psf along the walls, {q_corner:,.0f} psf max under the porch beam corners (biaxial, rigid footing)",
             max(q_line, q_corner) / Q_ALLOW, 0.0, f"soil {Q_ALLOW:,.0f} psf"),
            ("East corner hold-downs", f"{HOLDDOWN} on each porch beam's 3-ply post, 5/8 in. rod cast into the corner footing: {up_corner:,.0f} lb "
             f"porch uplift + {t_seg:,.0f} lb shear-wall overturning = {up_corner + t_seg:,.0f} lb", (up_corner + t_seg) / HOLDDOWN_CAP, 0.0, "catalogue, wind"),
            ("East wall segment-end hold-downs", f"{HD_SEG} at the 6 segment ends beside the openings, 5/8 in. rod cast into the wall footing: "
             f"{t_seg:,.0f} lb ({sh['v']:,.0f} plf x {WALL_H / 12:.1f} ft, no dead load counted); the wall and footing over 8 ft hold "
             f"0.6 x {w_hold:,.0f} lb", t_seg / HD_SEG_CAP, t_seg / (0.6 * w_hold), "catalogue, wind; 0.6 D"),
            ("Sill anchor bolts", f"{BOLT_D * 8:.0f}/8 in. J-bolts @ {BOLT_OC / 12:.0f} ft, {v_bolt:,.0f} lb each (wind on the long side, end walls)",
             v_bolt / z_bolt, 0.0, "NDS 12.3, CD 1.6"),
            ("Stem wall against uplift", f"{up_plf:.0f} plf net uplift vs 0.6 x {CMU_PLF + ftg + soil:,.0f} plf of wall, footing and soil",
             up_plf / resist, 0.0, "IRC R403.1.6 / ASCE 7 0.6D")]


def column(nom_d, plies_w, le, P, Fc=1450.0, Emin=510000.0, b=1.5):
    """built-up stud post (NDS 3.7, nailed plies taken as solid x 0.6 per 15.3.2): ratio of load to capacity, buckling about d"""
    FcE = 0.822 * Emin / (le / nom_d) ** 2
    c = 0.8
    r = FcE / Fc
    Cp = (1 + r) / (2 * c) - math.sqrt(((1 + r) / (2 * c)) ** 2 - r / c)
    Kf = 0.6
    return P / (Fc * Cp * Kf * plies_w * b * nom_d)


def roof_checks():
    """rafters, ceiling joists, the great room beam and its posts, the master suite wall's floor joists, the heel joints"""
    out = []
    run = SPAN / 2
    fb, fv = bend("2x10", 1, run, ROOF * RAFTER_OC / 12, CD=1.25, Cr=1.15)
    Fb_, Fv_, E_, b_, d_ = SP["2x10"]
    defl = 5 * (20 * RAFTER_OC / 144 / 12) * run ** 4 / (384 * E_ * b_ * d_ ** 3 / 12)
    out.append(("Rafters", f"2x10 SP No. 2 @ {RAFTER_OC:g} in., {run / 12:.0f} ft horizontal run, ridge board {RIDGE_BOARD}",
                fb, fv, f"live-load deflection L/{run / defl:.0f} (L/180); IRC R802.4.1"))
    for (label, nom, grade, span) in (("Ceiling joists, master suite", "2x10N1", "No. 1", CJ_BEAR_MASTER - 2.75),
                                      ("Ceiling joists, great room", "2x10", "No. 2", GR_BEAM_Y - 2.75),
                                      ("Ceiling joists, hall wing", "2x10", "No. 2", CJ_BEAR_HALL - 2.75)):
        fb, fv = bend(nom, 1, span, CEIL * RAFTER_OC / 12, CD=1.0, Cr=1.15)
        Fb_, Fv_, E_, b_, d_ = SP[nom]
        defl = 5 * (20 * RAFTER_OC / 144 / 12) * span ** 4 / (384 * E_ * b_ * d_ ** 3 / 12)
        out.append((label, f"2x10 SP {grade} @ {RAFTER_OC:g} in., {span / 12:.1f} ft, limited attic storage 20 psf + 10 psf dead",
                    fb, fv, f"live-load deflection L/{span / defl:.0f} (L/240); IRC R802.5"))
    span, w, R = gr_beam()
    b, d = GR_BEAM["b"], GR_BEAM["d"]
    Cv = min(1.0, (21 * 12 / span) ** 0.1 * (12 / d) ** 0.1 * (5.125 / b) ** 0.1)
    M = w * (span / 12) ** 2 / 8 * 12
    I = b * d ** 3 / 12
    dl = 5 * (CEIL - 10.0) * (D / 2) / 144 / 12 * span ** 4 / (384 * 1.8e6 * I)
    out.append(("Great room beam (dropped, exposed)", f"{GR_BEAM['nom']}, {span / 12:.2f} ft, {w:,.0f} plf, {R:,.0f} lb each end",
                M / (b * d * d / 6) / (2400 * Cv), 1.5 * R / (b * d) / 265.0, f"NDS 5.3, Cv {Cv:.2f}; live-load deflection L/{span / dl:.0f} (L/360)"))
    le = GR_BEAM_BOT - FF - 1.5
    out.append(("Beam posts in the walls", f"west {GR_POST_W['nom']}, east {GR_POST_E['nom']}, {le / 12:.1f} ft, {R:,.0f} lb; the beam bears "
                f"3-1/2 in. on each", max(column(3.5, 4, le, R), column(5.5, 4, le, R, Fc=1450.0)),
                R / (3.5 * b * 565.0), "NDS 3.7 (built-up, Kf 0.6); bearing 565 psi on the post"))
    fb_m, fv_m, n_m = tub_joist_check(dict(x0=MASTER_WALL["x0"], x1=MASTER_WALL["x1"], y0=MASTER_WALL["y0"], y1=MASTER_WALL["y1"],
                                           W=bearing_wall_plf(CJ_BEAR_MASTER) * (MASTER_WALL["x1"] - MASTER_WALL["x0"]) / 12, bay=MASTER_WALL["bay"]))
    out.append(("Floor joists under the master suite wall", f"2x8 @ 8 in. o.c. in the middle bay, the wall 16 in. off G3 with "
                f"{bearing_wall_plf(CJ_BEAR_MASTER):,.0f} plf + {FLOOR:g} psf, worst of {n_m}", fb_m, fv_m, "NDS; simple span, partial uniform load"))
    H = ROOF * TRIB_ROOF * RAFTER_OC / 12 * (run / 12) / 2 / (RISE / 12)
    z16 = 141.0 * 1.25
    out.append(("Heel joints and splices (rafter ties)", f"(6) 16d common, rafter to ceiling joist; (2) MSTA36 across each butt splice: {H:,.0f} lb thrust",
                H / (6 * z16), H / SPLICE_CAP, f"16d common {z16:.0f} lb each (NDS, SP, CD 1.25); IRC Table R802.5.2; splice: straps"))
    return out


def checks():
    lines = line_loads()
    out = stem_checks()
    fb, fv = bend("2x12", 3, INTER_SPACING, lines["G2"], CD=1.0, Cr=1.15)
    out.append(("Inside girders G2, G3", f"{GIRDER}, piers {INTER_SPACING / 12:.1f} ft o.c., {lines['G2']:,.0f} plf",
                fb, fv, "NDS; simple span"))
    fb, fv = bend("2x12", 3, 66.0, lines["G2A"], CD=1.0, Cr=1.15)
    out.append(("Girder G2A (hall wall, beam post)", f"{GIRDER}, piers 5.5 ft o.c. under the hall's north wall, {lines['G2A']:,.0f} plf; "
                f"the beam post stands over the end pier", fb, fv, "NDS; simple span"))
    out += roof_checks()
    span = max(b - a for a, b in bays()) + 3.0          # clear span plus half of each bearing
    w = FLOOR * JOIST_OC / 12
    fb, fv = bend("2x8", 1, span, w, CD=1.0, Cr=1.15)
    Fb, Fv, E, b_, d = SP["2x8"]
    I = b_ * d ** 3 / 12
    defl = 5 * (40 * JOIST_OC / 12 / 12) * span ** 4 / (384 * E * I)
    out.append(("Floor joists", f"2x8 SP No. 2 @ 16 in., {span / 12:.1f} ft span (IRC R502.3.1(2): over 12 ft OK)",
                fb, fv, f"live-load deflection L/{span / defl:.0f} (L/360 required)"))
    # at each plumbing wall: an LVL under the wall's west edge carries the wall (about 90% of it) and its floor strip; the next
    # joist east, about 21-1/2 in. away, is an LVL too (the drains run between them, under the wall)
    js = floor_joists()
    for kind, share in (("LVL under plumbing wall", 0.9), ("LVL beside plumbing wall", 0.1)):
        worst = None
        for (a, b, ya, yb, k, bi) in js:
            if k != kind:
                continue
            same = sorted((p[0] + p[1]) / 2 for p in js if p[5] == bi and p[2] < (ya + yb) / 2 < p[3])
            c = (a + b) / 2
            lo = max([v for v in same if v < c - 0.1], default=c - 16)
            hi = min([v for v in same if v > c + 0.1], default=c + 16)
            trib = (hi - lo) / 2
            if worst is None or trib > worst:
                worst = trib
        w = FLOOR * worst / 12 + share * WET_WALL_PLF
        fb2, fv2 = bend("LVL7", 1, span, w)
        Fb_, Fv_, E_, b2, d2 = SP["LVL7"]
        defl2 = 5 * (40 * worst / 12 / 12) * span ** 4 / (384 * E_ * b2 * d2 ** 3 / 12)
        out.append((kind, f"1-3/4 x 7-1/4 LVL 2.0E, {worst:.1f} in. of floor + {share:.0%} of the {WET_WALL_PLF:.0f} plf wall, "
                    f"{span / 12:.1f} ft span", fb2, fv2, f"live-load deflection L/{span / defl2:.0f} (L/360 required)"))
    # jack studs under the (2) 2x10 headers: the plies bear on 3 in. of the jacks' 5-1/2 in. (the foam carries nothing),
    # SP perpendicular-to-grain 565 psi (NDS Supplement Table 4B)
    led, _, _ = fp_reactions()
    worst = (0.0, None)
    for o in openings():
        if not o["bearing"]:
            continue
        ha, hb = o["where"] - o["ro_w"] / 2 - 1.5 * o["jacks"], o["where"] + o["ro_w"] / 2 + 1.5 * o["jacks"]
        R = rafter_reaction() / (RAFTER_OC / 12) * (hb - ha) / 12 / 2      # rafters and ceiling joists @ 16 in. on the header
        if o["wall"] == "South" and FRONT[0] < o["where"] < FRONT[2]:
            R += led * (hb - ha) / 12 / 2
        ratio = R / (565.0 * 3.0 * 1.5 * o["jacks"])
        if ratio > worst[0]:
            worst = (ratio, o, R)
    if worst[1] is not None:
        r_, o, R = worst
        out.append(("Jack studs under headers", f"{o['jacks']} jack{'s' if o['jacks'] > 1 else ''} each end, worst {o['kind']} on the {o['wall'].lower()} wall at {o['where']:.0f} in., "
                    f"{R:,.0f} lb end reaction", r_, 0.0, "bearing 565 psi on 3 in. x jacks (NDS)"))
    fts = footings()
    fw = lambda f: 0.6 * footing_weight(f["B"], f["t"], Z_PPIER, f["pier_d"])
    worst = max((f for f in fts if f["uplift"] > 0), key=lambda f: f["uplift"] / fw(f))
    out.append(("Porch posts: wind uplift", f"{worst['uplift']:,.0f} lb net uplift ({UPLIFT_END_PSF:g} psf end zone), east corner post; {worst['ftg']} footing", worst["uplift"] / fw(worst), 0.0,
                "0.6 x (footing + pier + soil on it)"))
    up = post_uplift()
    u_e = max(up[tuple(p)] for p in EP_POSTS)
    u_f = max(up[tuple(p)] for p in FP_POSTS)
    r_e, r_f = u_e / CAP[EP_POST_BASE], u_f / CAP["ABU66Z"]
    out.append(("Porch post bases", f"east corners {EP_POST_BASE} {u_e:,.0f} / {CAP[EP_POST_BASE]:,.0f} lb; front porch ABU66Z "
                f"{u_f:,.0f} / {CAP['ABU66Z']:,.0f} lb", max(r_e, r_f), 0.0, "net uplift / catalogue allowable"))
    P_t = porch_truss_uplift()
    out.append(("Porch truss ties", f"H10A both ends, trusses on the porch beams: {P_t:,.0f} lb net uplift ({UPLIFT_END_PSF:g} psf end zone)",
                P_t / CAP["H10A"], 0.0,
                f"H10A {CAP['H10A']:,.0f} lb (an H2.5A, {CAP['H2.5A']:.0f} lb, is not enough)"))
    fb_t, fv_t, n_t = tub_joist_check()
    out.append(("Joists under the hall tub", f"2x8 @ 8 in. o.c., tub {TUB['W']:,.0f} lb on {TUB['x1'] - TUB['x0']:.0f} x "
                f"{TUB['y1'] - TUB['y0']:.0f} in. + {FLOOR:g} psf, worst of {n_t}", fb_t, fv_t, "NDS; simple span, partial uniform load"))
    fb_h, fv_h, n_h = tub_joist_check(HEARTH)
    out.append(("Joists under the wood stove and hearth", f"2x8 @ 8 in. o.c., stove up to 600 lb + masonry hearth, {HEARTH['W']:,.0f} lb on "
                f"{HEARTH['x1'] - HEARTH['x0']:.0f} x {HEARTH['y1'] - HEARTH['y0']:.0f} in. + {FLOOR:g} psf, worst of {n_h}", fb_h, fv_h,
                "NDS; simple span, partial uniform load"))
    sh = east_wall_shear()
    out.append(("East wall: roof to wall", f"A35 @ {EAST_A35_OC:g} in., east gable frame's bottom plate to the top plate: {sh['V']:,.0f} lb over "
                f"{D / 12:.0f} ft = {sh['V'] / (D / 12):,.0f} plf", (sh["V"] / (D / 12)) / (CAP["A35"] * 12 / EAST_A35_OC), 0.0,
                f"A35 {CAP['A35']:.0f} lb each = {CAP['A35'] * 12 / EAST_A35_OC:.0f} plf"))
    out.append(("East wall shear (SDPWS 4.3)", f"7/16 OSB, {sh['Leff'] / 12:.1f} ft of full-height segments (2b/h for 2:1-3.5:1): "
                f"{sh['v']:,.0f} plf", sh["v"] / 357.0, 0.0, "8d @ 6 in. edges = 357 plf ASD wind (715 / 2.0); 8d @ 4 drawn"))
    fb_g, n_g = gable_stud_check()
    out.append(("Gable-end studs", f"2x4 @ 24 in., {n_g / 12:.1f} ft tallest, strongback at mid-height (BCSI-B3), "
                f"{WIND_CC_WALL_PSF:g} psf", fb_g, 0.0, "NDS, Fb 1,100 x 1.6 x 1.15 repetitive"))
    hs = [f for f in fts if f["kind"] == "house"]
    wr = max(hs, key=lambda f: pier_overturn(f, f["B"], f["t"])[0] / pier_overturn(f, f["B"], f["t"])[1])
    M, Mr = pier_overturn(wr, wr["B"], wr["t"])
    if STEM:
        out.append(("House piers: wind", f"{len(hs)} G2, G2A and G3 piers carry gravity only: the floor takes the {base_shear():,.0f} lb base shear "
                    "to the stem walls through the sill bolts", 0.0, 0.0, "see the sill anchor bolts"))
    else:
        out.append(("House piers: wind overturning", f"{base_shear():,.0f} lb base shear over {len(hs)} piers; worst {wr['mark']} ({wr['ftg']})",
                    M / Mr, 0.0, "0.6 x dead x B/2, passive soil ignored"))
    rh, rp = lvl_reactions()
    span = EP_POST_X - (L - 2.75)
    wl = (rh + rp) * 2 / (span / 12)
    M = (rh + rp) * span / 8 * 12 / 12 * 1.0
    Fb_lvl, S_lvl = 2600 * 1.25, 2 * 1.75 * LVL["d"] ** 2 / 6
    w_lvl = (rh + rp) / (span / 12)
    M = w_lvl * (span / 12) ** 2 / 8 * 12
    out.append(("East porch beams", f"{LVL['nom']}, {span / 12:.1f} ft between the house corner and the post",
                M / S_lvl / Fb_lvl, (w_lvl * span / 12 / 2) * 1.5 / (3.5 * LVL["d"]) / (285 * 1.25),
                "NDS / LVL 2.0E: Fb 2,600, Fv 285 psi; roof live CD 1.25"))
    ledger, w_fp, posts = fp_reactions()
    span = max(b[0] - a[0] for a, b in zip(FP_POSTS, FP_POSTS[1:]))
    fb, fv = bend("2x8", 2, span, w_fp, CD=1.25)
    out.append(("Front porch beam", f"{FP_BEAM['nom']} on four 6x6 posts, longest span {span / 12:.2f} ft", fb, fv, "NDS; roof live CD 1.25"))
    fb, fv = bend("2x6", 1, -FP_POST_Y + FP_OVER, ROOF * 2, CD=1.25, Cr=1.15)
    out.append(("Front porch rafters", f"2x6 @ 24 in. o.c., 2/12, {(-FP_POST_Y) / 12:.1f} ft span in hangers",
                fb, fv, "IRC Table R802.4.1(1) allows about 11 ft"))
    w = DECK * (EP_GIRDERS[1] - EP_GIRDERS[0]) / 2 / 12 + DECK * (EP_GIRDERS[0] - L) / 12
    fb, fv = bend("2x10", 2, 93.0, w, CD=1.0)
    out.append(("Porch girders", f"(2) 2x10 PT on piers 7 ft 9 in. o.c., {w:,.0f} plf", fb, fv, "NDS"))
    w = DECK * 16 / 12
    fb, fv = bend("2x8", 1, EP_GIRDERS[1] - EP_GIRDERS[0], w, CD=1.0, Cr=1.15)
    out.append(("Porch joists", f"2x8 PT @ 16 in., {(EP_GIRDERS[1] - EP_GIRDERS[0]) / 12:.1f} ft span", fb, fv,
                "IRC Table R507.6 allows 11 ft 10 in."))
    return out


# ------------------------------------------------------------------ exterior openings and headers
HEADER_EXT = "(2) 2x10 + 2 in. rigid foam (fills the 2x6 wall)"


def openings():
    """every exterior opening of Option C with its rough opening and header"""
    import options
    p = options.plan_C()
    out = []
    names = {"F": "South", "B": "North", "L": "West", "R": "East"}
    for (side, c, w, mark) in p.windows:
        h = {"A": 60, "B": 60, "C": 42, "D": 36}[mark]
        out.append(dict(wall=names[side], where=c, kind=f"Window {mark}", w=w, ro_w=w + 0.5, ro_h=h + 0.5))
    for d in p.doors:
        if d["kind"] in ("swing", "french", "slider") and (
                (d["orient"] == "h" and d["c"] in (0, p.D)) or (d["orient"] == "v" and d["c"] in (0, p.L))):
            side = ("F" if d["c"] == 0 else "B") if d["orient"] == "h" else ("L" if d["c"] == 0 else "R")
            w = d["b"] - d["a"]
            kind = "French doors" if d["kind"] == "french" else ("Front door" if side == "F" else "Door")
            out.append(dict(wall=names[side], where=(d["a"] + d["b"]) / 2, kind=kind, w=w, ro_w=w + 2.0 + (1.5 if d["kind"] == "french" else 0.5), ro_h=82.5))
    for o in out:
        o["bearing"] = o["wall"] in ("South", "North")
        o["header"] = HEADER_EXT
        o["kings"] = 2 if o["ro_w"] > 36.5 else 1
        o["jacks"] = 2 if (o["ro_w"] > 30.0 and o["bearing"]) or o["ro_w"] > 36.5 else 1
    out.sort(key=lambda o: (o["wall"], o["where"]))
    return out


if __name__ == "__main__":
    print(f"FF {FF}  plate {PLATE}  ridge {RIDGE:.1f}  attic clear {ATTIC_CLEAR:.1f}")
    print(f"porch deck {PORCH_DECK}  porch pier top {Z_PPIER}  riser {RISER:.2f}")
    print(f"front porch: rafter top at wall {FP_LEDGER_TOP:.1f}, at beam {FP_RAFTER_TOP_AT_BEAM:.1f}, beam bottom {FP_BEAM_BOT:.1f}, "
          f"headroom {FP_HEADROOM:.1f} in = {FP_HEADROOM / 12:.2f} ft")
    print("line loads", {k: round(v) for k, v in line_loads().items()})
    print("truss reaction", round(truss_reaction()), "porch", round(truss_reaction(True)), "end", round(truss_reaction(True, True)))
    print("lvl reactions", [round(v) for v in lvl_reactions()])
    print("front porch", [round(v) if not isinstance(v, list) else [round(x) for x in v] for v in fp_reactions()])
    fs = footings()
    from collections import Counter
    print(Counter(f["ftg"] for f in fs), len(fs), "piers")
    for f in fs:
        if f["load"] > 6000 or f["kind"] == "porch":
            print(f["mark"], f["line"], f["x"], f["y"], round(f["load"]), f["ftg"], round(f["q"]))
    for c in checks():
        print(f"{c[0]:26s} bending {c[2]:.2f}  shear {c[3]:.2f}   {c[1]}")
    print(len(trusses()), "trusses", sum(1 for t in trusses() if t['kind'] == 'T1'), "commons")
    for o in openings():
        print(o["wall"], o["kind"], o["where"], o["ro_w"], o["kings"])


def footing_clearances(min_gap=6.0):
    """pairs of footings with less than min_gap of undisturbed soil between them (should be none); a pier pad poured with the
    wall footing (the G2 / G3 end piers) is one footing with it"""
    fs = footings()
    bad = []
    for a in fs:
        if a.get("combined"):
            continue
        for (x0, y0, x1, y1) in ((STEM_F_OUT, STEM_F_OUT, L - STEM_F_OUT, STEM_F_IN), (STEM_F_OUT, D - STEM_F_IN, L - STEM_F_OUT, D - STEM_F_OUT),
                                 (STEM_F_OUT, STEM_F_OUT, STEM_F_IN, D - STEM_F_OUT), (L - STEM_F_IN, STEM_F_OUT, L - STEM_F_OUT, D - STEM_F_OUT)):
            gx = max(x0 - (a["x"] + a["B"] / 2), (a["x"] - a["B"] / 2) - x1)
            gy = max(y0 - (a["y"] + a["B"] / 2), (a["y"] - a["B"] / 2) - y1)
            if gx < min_gap and gy < min_gap:
                bad.append((a["mark"], "stem wall footing", round(max(gx, gy), 1)))
    for i, a in enumerate(fs):
        for b in fs[i + 1:]:
            gx = abs(a["x"] - b["x"]) - (a["B"] + b["B"]) / 2
            gy = abs(a["y"] - b["y"]) - (a["B"] + b["B"]) / 2
            if gx < min_gap and gy < min_gap:
                bad.append((a["mark"], b["mark"], round(max(gx, gy), 1)))
    return bad
