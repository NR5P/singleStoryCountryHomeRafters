"""The floor plan options. Each function returns a drafting.Plan. All dimensions in inches.

North is up, the front (south) wall is y = 0, west is x = 0.
"""
from drafting import Plan, EXT, H
import drafting as d


def coat_closet(p, x_west, y_front=0.0, depth=26.0, length=42.0):
    """reach-in coat closet against a west wall face at x_west, front wall at y = 0; door faces east"""
    x0, y0 = x_west, EXT
    x1, y1 = x0 + depth, y0 + length
    p.wrect(x1, y0, x1 + 4.5, y1 + 4.5)
    p.wrect(x0 - 2.25, y1, x1 + 4.5, y1 + 4.5)
    p.door("v", x1 + 2.25, y0 + 4, y1 - 2, swing=1, kind="bifold")
    p.fx("rod", x0, (y0 + y1) / 2, "E", w=length, d=depth)
    p.label((x0 + x1) / 2 + 2, y1 + 13, "COAT", size=5.2, weight="normal", c="#333")


# ============================================================ Plan 1, revised
def plan_1():
    p = Plan("1", "Plan 1 - Original, revised",
             "The split plan you liked, with the master bath\noff the bedroom and no laundry door to the outside.",
             648, 384)
    L, D = p.L, p.D
    p.wx(192, 0, D); p.wx(456, 0, D)
    p.wy(188, 0, 192); p.wx(108, 188, 300); p.wy(300, 0, 192); p.wx(72, 300, D)
    p.wy(144, 456, L); p.wy(244.5, 456, L); p.wx(496.5, 144, 244.5); p.wx(561, 144, 244.5); p.wy(194.25, 561, L)
    coat_closet(p, 194.25)

    p.room("MASTER BEDROOM", 0, 0, 192, 188, big=True, at=(96, 160))
    p.room("MASTER BATH", 0, 188, 108, 300, at=(58, 240))
    p.room("WALK-IN CLOSET", 108, 188, 192, 300, at=(140, 240))
    p.room("MECH.", 0, 300, 72, D, small=True, at=(38, 336))
    p.room("LAUNDRY", 72, 300, 192, D, at=(132, 326))
    p.room("BEDROOM 2", 456, 0, L, 144, big=True, at=(560, 118))
    p.room("BEDROOM 3", 456, 244.5, L, D, big=True, at=(570, 268))
    p.room("BATH 2", 496.5, 144, 561, 244.5, at=(519, 197))
    p.room("HALL", 456, 144, 496.5, 244.5, size=False, small=True, at=(476.5, 214))
    p.label(602, 172, "CLOSET", 5, "normal", "#333")
    p.label(602, 220, "CLOSET", 5, "normal", "#333")
    p.label(318, 165, "LIVING", 10)
    p.label(318, 150, "GREAT ROOM 21'-7-1/2\" x 30'-11\"", 6.2, "normal", "#333")
    p.label(290, 236, "KITCHEN", 10)
    p.label(398, 356, "DINING", 10)

    for (s, c, w, m) in [("F", 98, 48, "A"), ("L", 96, 48, "A"), ("F", 258, 48, "A"), ("F", 390, 48, "A"),
                         ("F", 550, 36, "B"), ("R", 74, 36, "B"), ("B", 550, 36, "B"), ("R", 312, 36, "B"),
                         ("B", 312.5, 48, "C"), ("L", 280, 24, "D")]:
        p.win(s, c, w, m)

    p.door("h", 0, 306, 342, "b", 1)
    p.door("h", D, 372, 444, kind="slider")
    p.door("v", 192, 148, 180, "b", -1)                 # master from living
    p.door("h", 188, 74, 104, "b", 1)                   # master bath from bedroom
    p.door("h", 188, 116, 146, "a", 1)                  # walk-in closet from bedroom
    p.door("v", 192, 306, 338, "b", -1)                 # laundry from kitchen
    p.door("v", 72, 312, 342, "a", -1)                  # mech closet from laundry
    p.door("h", 144, 462, 492, "b", -1)
    p.door("h", 244.5, 462, 492, "b", 1)
    p.door("v", 496.5, 150, 180, "b", 1)
    p.door("h", 144, 570, 636, swing=-1, kind="bypass")
    p.door("h", 244.5, 570, 636, swing=1, kind="bypass")
    p.door("v", 456, 164, 200, kind="opening")

    # master bath
    p.fx("shower", 36.5, 297.75, "S", w=60, d=36)
    p.fx("vanity", 6.5, 225, "E", w=60, sinks=2)
    p.fx("toilet", 105.75, 278, "W")
    # walk-in closet
    p.fx("rod", 189.75, 244, "W", w=107.5)
    p.fx("rod", 138, 297.75, "S", w=55.5)
    # mech + laundry
    p.fx("wh", 6.5, 318, "E")
    p.fx("ah", 6.5, 355, "E")
    p.fx("wd", 108, 377.5, "S")
    p.fx("utilsink", 158, 377.5, "S")
    # kitchen
    p.fx("counter", 277.1, 377.5, "S", w=165.75)
    p.fx("fridge", 212.25, 377.5, "S")
    p.fx("range", 263, 377.5, "S")
    p.fx("sink2", 312.5, 377.5, "S")
    p.fx("dw", 341, 377.5, "S")
    p.fx("island", 286, 289, w=72, d=42, stools=3)
    p.fx("table", 395, 298, "E", w=72, d=42)
    # living
    p.fx("tv", 194.25, 94, "E")
    p.fx("sofa", 366, 94, "W")
    p.fx("ctable", 278, 94)
    p.fx("chair", 278, 165)
    # bedrooms
    p.fx("bed", 189.75, 96, "W", w=76, l=80)
    p.fx("dresser", 6.5, 35, "E")
    p.fx("bed", 458.25, 74, "E")
    p.fx("bed", 458.25, 320, "E")
    # bath 2 + closets
    p.fx("tub", 528.75, 242.25, "S")
    p.fx("vanity", 558.75, 162, "W", w=30)
    p.fx("toilet", 558.75, 196, "W")
    p.fx("rod", 602.4, 192, "S", w=78.25)
    p.fx("rod", 602.4, 196.5, "N", w=78.25)
    p.fx("attic", 132, 230, "N", w=21, l=30)          # scuttle in the walk-in closet, between the trusses at x 120 and 144

    p.porch((192, -96, 456, 0), "COVERED FRONT PORCH", posts=[(198, -90), (258, -90), (390, -90), (450, -90)],
            steps=[(288, -118, 360, -96)])
    p.porch((192, D, 456, D + 120), "COVERED BACK PORCH", posts=[(198, D + 114), (324, D + 114), (450, D + 114)],
            steps=[(372, D + 120, 444, D + 142)])
    p.dim_h([0, 192, 456, L], -150); p.dim_h([0, L], -190, 9)
    p.dim_v([0, 188, 300, D], -60); p.dim_v([0, D], -100, 9)
    p.dim_v([0, 144, 244.5, D], L + 60)
    p.highlights = [
        "Master bath now has its own door from the bedroom;\nthe closet is beside it, not in the way.",
        "Laundry has no outside door; the washer and dryer\nsit on the back wall under a high window.",
        "Bedrooms at opposite ends for privacy.",
    ]
    p.notes = ["Site: this plan puts bedrooms 2 and 3 on the east end.\nFlip it left-for-right to put them west; the kitchen\nthen still faces north (back), not east."]
    p.win("B", 108, 24, "D")   # laundry, high window over the washer and dryer
    return p


# ============================================================ bedroom zone shared by A and C (32' wide, D = 384)
def bedroom_zone_32(p, X=384.0, master_south=False):
    """master on the west gable, hall in the middle, bedrooms 2 and 3 along the east side of the zone.
    Zone runs x 0..X (X = 384). master_south puts the master bedroom at the front (south) with its bath and
    walk-in closet behind it on the north wall; otherwise the bedroom is north and the bath and closet south."""
    D = p.D
    # master_south (Option C): the laundry is one utility room with the water heater and the air handler (no mech closet
    # wall), 1 ft wider than the other plans' laundry so a side-by-side washer and dryer leave a 3 ft aisle; bedroom 3 gives the foot
    XL = 252.0 if master_south else 240.0
    p.wx(X, 0, D)
    p.wy(168, 174, X); p.wy(210, 174, X)
    p.wx(240, 0, 168); p.wx(XL, 210, D)
    p.wrect(174 - 3.25, -H, 174 + 3.25, D + H)          # 2x6 wet wall: the 3 in. vent stack and the drains need the deeper wall
    if master_south:
        p.wy(240, 0, 174); p.wrect(78 - 3.25, 240 - H, 78 + 3.25, D + H)      # 2x6 plumbing wall: the shower and toilet vents rise in it
    else:
        p.wy(144, 0, 174); p.wx(78, 0, 144)
    p.wy(72, 174, 240)
    if not master_south:
        p.wy(306, 174, 240)
    # bedroom 3 reach-in closet along its west wall
    p.wrect(XL + 26.25, 297.75, XL + 30.75, D - EXT); p.wrect(XL, 295.5, XL + 30.75, 300)

    if master_south:
        p.room("MASTER BEDROOM", 0, 0, 174, 240, big=True, at=(70, 196))
        p.room("MASTER BATH", 78, 240, 174, D, at=(140, 262))
        p.room("WALK-IN CLOSET", 0, 240, 78, D, at=(44, 300))
    else:
        p.room("MASTER BEDROOM", 0, 144, 174, D, big=True, at=(87, 210))
        p.room("MASTER BATH", 78, 0, 174, 144, at=(126, 125))
        p.room("WALK-IN CLOSET", 0, 0, 78, 144, at=(44, 90))
    p.room("BATH 2", 174, 72, 240, 168, size=False, small=True, at=(221, 120))
    p.room("CL.", 174, 0, 240, 72, small=True, at=(214, 60))
    if master_south:
        p.room("LAUNDRY", 174, 210, XL, D, size=False, small=True, at=(232, 330))
    else:
        p.room("LAUNDRY", 174, 210, 240, 306, size=False, small=True, at=(221, 262))
        p.room("MECH.", 174, 306, 240, D, small=True, at=(207, 323))
    p.room("BEDROOM 2", 240, 0, X, 168, big=True, at=(320, 40))
    p.room("BEDROOM 3", XL, 210, X, D, big=True, at=(330, 255))
    p.room("HALL", 174, 168, X, 210, size=False, small=True, at=(270, 189))

    if master_south:
        p.win("B", 110, 24, "D")   # master bath, in the shower
        p.win("L", 130, 48, "A")
        p.win("F", 87, 48, "A")    # master bedroom looks out to the front yard
    else:
        p.win("F", 110, 24, "D")   # master bath, in the shower
        p.win("L", 192, 48, "A")
        p.win("B", 100, 48, "A")
    p.win("F", 312, 36, "B")
    p.win("B", 318, 36, "B")

    p.door("v", 174, 174, 204, "a", -1)           # master from the end of the hall
    if master_south:
        p.door("h", 240, 88, 118, "a", 1)         # master bath from bedroom
        p.door("h", 240, 30, 60, "b", 1)          # walk-in closet from bedroom
    else:
        p.door("h", 144, 88, 118, "a", -1)
        p.door("h", 144, 30, 60, "b", -1)
    p.door("h", 168, 204, 234, "b", -1)           # bath 2 from hall
    p.door("h", 168, 300, 330, "b", -1)           # bedroom 2
    p.door("h", 210, 300, 330, "b", 1)            # bedroom 3
    p.door("v", 240, 18, 48, "a", -1)             # bedroom 2 walk-in closet
    if master_south:                                  # laundry, 2'-6" (a washer or dryer fits through): hinged by the plumbing wall, opens back against it
        p.door("h", 210, 181, 211, "a", 1)
    else:
        p.door("h", 210, 181, 211, "b", 1)
    p.grilles = [] if master_south else [("h", 210.0, 217.0, 236.0, 28.0)]   # Option C: the return grille is in the hall ceiling
    if not master_south:
        p.door("h", 306, 206, 236, "b", 1)        # mech from laundry
    p.door("v", XL + 28.5, 304, 372, swing=1, kind="bypass")
    p.door("v", X, 172, 206, kind="opening")

    if master_south:
        p.fx("shower", 111.25, D - EXT, "S", w=60, d=36, drain=19.25)   # end-drain base: drain 11 in. from the valve wall
        p.fx("vanity", 171.75, 304, "W", w=60, sinks=2)
        p.fx("toilet", 81.25, 302, "E")
        p.fx("rod", 6.5, 310, "E", w=135)
        p.fx("rod", 52, D - EXT, "S", w=44.5)
        p.fx("shelf", 74.75, 314, "W", w=70, d=12)
    else:
        p.fx("shower", 110.25, 6.5, "N", w=60, d=36)
        p.fx("vanity", 171.75, 80, "W", w=60, sinks=2)
        p.fx("toilet", 80.25, 82, "E")
        p.fx("rod", 6.5, 74, "E", w=135)
        p.fx("rod", 53, 6.5, "N", w=45.5)
        p.fx("shelf", 75.75, 70, "W", w=70, d=12)
    # bath 2
    p.fx("tub", 207, 74.25, "N")
    p.fx("toilet", 176.25, 120, "E")
    p.fx("vanity", 176.25, 150.75, "E", w=30)
    # closets, laundry, mech
    p.fx("rod", 176.25, 38, "E", w=63)
    p.fx("rod", XL + 2.25, 338.75, "E", w=77.5)
    if master_south:                                # side-by-side washer and dryer on the plumbing wall, 6 in. off it for the hoses and the vent
        p.fx("wd", 183.25, 285, "E")
    else:
        p.fx("wd", 176.25, 270, "E")
    p.fx("wh", 189, D - EXT, "S")
    if master_south:                                # air handler beside the water heater at the north end, its ducts in the dropped ceiling
        p.fx("ah", 237.75, D - EXT, "S")
    else:
        p.fx("ah", 225.75, 212.25, "N")
    # furniture
    if master_south:
        p.fx("bed", 171.75, 100, "W", w=76, l=80)   # headboard on the east wall, facing the front window
        p.fx("dresser", 6.5, 55, "E")
    else:
        p.fx("bed", 6.5, 288, "E", w=76, l=80)
        p.fx("dresser", 171.75, 300, "W")
    if master_south:
        p.fx("bed", X - H, 90, "W")                 # bedroom 2: head on the east wall, clear of the door and its swing
    else:
        p.fx("bed", 242.25, 100, "E")
    p.fx("bed", X - H, 300, "W")
    if not master_south:
        p.fx("attic", 258, 174, "N", w=22.5, l=30)    # 22-1/2 x 30 scuttle between two trusses (trusses run north-south)


def great_room_A(p, X=384.0):
    """kitchen in the northeast corner (sink on the east wall), dining northwest by the patio door, living south"""
    L, D = p.L, p.D
    xe = L - EXT
    yn = D - EXT
    coat_closet(p, X + H)
    p.label((X + L) / 2, 150, "LIVING", 10)
    p.label(560, 225, "KITCHEN", 10)
    p.label(436, 356, "DINING", 10)
    p.label(470, 236, "GREAT ROOM 21'-3\" x 30'-11\"", 6.2, "normal", "#333")
    p.win("R", 300, 48, "C")
    p.win("R", 70, 48, "A"); p.win("R", 168, 48, "A")
    p.win("F", 560, 48, "A")
    p.door("h", 0, 432, 468, "b", 1)
    p.door("h", D, 400, 472, kind="slider")
    # east run with the sink under the east window
    p.fx("counter", xe, 303.75, "W", w=147.5)
    p.fx("sink2", xe, 300, "W")
    p.fx("dw", xe, 271.5, "W")
    # north run
    p.fx("counter", 558.25, yn, "S", w=116.5)
    p.fx("fridge", 518, yn, "S")
    p.fx("tallcab", 548, yn, "S")
    p.fx("range", 586, yn, "S")
    p.fx("island", 536, 289, w=72, d=42, stools=3)
    p.fx("table", 436, 300, "E", w=72, d=42)
    p.fx("tv", X + H, 110, "E")
    p.fx("sofa", 560, 110, "W")
    p.fx("ctable", 470, 110)
    p.fx("chair", 470, 190)


# ============================================================ A: Bedroom Wing
def plan_A():
    p = Plan("A", "Option A - Bedroom Wing",
             "All three bedrooms together on the west end;\nkitchen, dining and living share the east end.", 648, 384)
    bedroom_zone_32(p)
    great_room_A(p)
    L, D = p.L, p.D
    p.porch((384, -96, L, 0), "COVERED FRONT PORCH", posts=[(390, -90), (516, -90), (L - 6, -90)],
            steps=[(414, -118, 486, -96)])
    p.porch((384, D, 576, D + 120), "COVERED BACK PORCH", posts=[(390, D + 114), (570, D + 114)],
            steps=[(476, D + 120, 548, D + 142)])
    p.dim_h([0, 174, 240, 384, L], -150); p.dim_h([0, L], -190, 9)
    p.dim_v([0, 144, 168, 210, D], -60); p.dim_v([0, D], -100, 9)
    p.highlights = [
        "One short hall serves every bedroom, both baths\nand the laundry: least walking, least wasted floor.",
        "Bath 2 and the master bath share one wet wall;\nlaundry and water heater are across the hall.",
        "Kitchen sink looks east; living room has windows\nsouth and east.",
        "Master on the quiet west gable, entered at the\nend of the hall.",
    ]
    return p


# ============================================================ B: Compact
def plan_B():
    p = Plan("B", "Option B - Compact",
             "The bedroom-wing idea in the smallest box that\nstill gives every bedroom a real closet.", 600, 360)
    L, D = p.L, p.D
    X = 360.0
    p.wx(X, 0, D)
    p.wy(156, 156, X); p.wy(198, 156, X)
    p.wx(222, 0, 156); p.wx(222, 198, D)
    p.wx(156, 0, D)
    p.wy(132, 0, 156); p.wx(66, 0, 132)
    p.wy(60, 156, 222); p.wy(282, 156, 222)
    p.wrect(248.25, 277.75, 252.75, D - EXT); p.wrect(222, 275.5, 252.75, 280)

    p.room("MASTER BEDROOM", 0, 132, 156, D, big=True, at=(80, 200))
    p.room("MASTER BATH", 66, 0, 156, 132, at=(124, 112))
    p.room("W.I.C.", 0, 0, 66, 132, small=True, at=(40, 100))
    p.room("BATH 2", 156, 60, 222, 156, size=False, small=True, at=(203, 108))
    p.room("CL.", 156, 0, 222, 60, small=True, at=(196, 50))
    p.room("LAUNDRY", 156, 198, 222, 282, size=False, small=True, at=(203, 240))
    p.room("MECH.", 156, 282, 222, D, small=True, at=(189, 298))
    p.room("BEDROOM 2", 222, 0, X, 156, big=True, at=(291, 30))
    p.room("BEDROOM 3", 222, 198, X, D, big=True, at=(306, 240))
    p.room("HALL", 156, 156, X, 198, size=False, small=True, at=(250, 177))

    p.win("F", 98, 24, "D"); p.win("B", 80, 48, "A"); p.win("L", 180, 36, "B")
    p.win("F", 291, 36, "B"); p.win("B", 300, 36, "B")
    p.door("v", 156, 160, 190, "a", -1)
    p.door("h", 132, 74, 104, "a", -1)
    p.door("h", 132, 30, 60, "b", -1)
    p.door("h", 156, 186, 216, "b", -1)
    p.door("h", 156, 300, 330, "b", -1)
    p.door("h", 198, 300, 330, "b", 1)
    p.door("v", 222, 14, 44, "a", -1)
    p.door("h", 198, 190, 218, "b", kind="pocket")
    p.door("h", 282, 188, 218, "b", 1)
    p.door("v", 250.5, 284, 350, swing=1, kind="bypass")
    p.door("v", X, 160, 194, kind="opening")

    p.fx("shower", 98.25, 6.5, "N", w=60, d=36)
    p.fx("vanity", 153.75, 75, "W", w=48, sinks=1)
    p.fx("toilet", 68.25, 70, "E")
    p.fx("rod", 6.5, 68, "E", w=123)
    p.fx("shelf", 63.75, 50, "W", w=80, d=12)
    p.fx("tub", 189, 62.25, "N")
    p.fx("toilet", 158.25, 108, "E")
    p.fx("vanity", 158.25, 138.75, "E", w=30)
    p.fx("rod", 158.25, 32, "E", w=51)
    p.fx("wd", 158.25, 240, "E")
    p.fx("wh", 171, D - EXT, "S")
    p.fx("ah", 204, D - EXT, "S")
    p.fx("rod", 224.25, 316.75, "E", w=73.5)
    p.fx("bed", 6.5, 260, "E", w=76, l=80)
    p.fx("dresser", 153.75, 280, "W")
    p.fx("bed", 224.25, 90, "E")
    p.fx("bed", X - H, 260, "W")
    p.fx("attic", 246, 162, "N", w=22.5, l=30)

    # great room x 360..600
    xe, yn = L - EXT, D - EXT
    p.label(470, 120, "LIVING", 10)
    p.label(470, 106, "GREAT ROOM 19'-3\" x 28'-11\"", 6.2, "normal", "#333")
    p.label(545, 185, "DINING", 9)
    p.label(520, 300, "KITCHEN", 9)
    p.win("R", 280, 48, "C"); p.win("R", 80, 48, "A"); p.win("F", 480, 48, "A"); p.win("R", 175, 36, "B")
    p.door("h", 0, 380, 416, "a", 1)
    p.door("h", D, 380, 416, "a", -1)
    p.fx("counter", xe, 286.75, "W", w=133.5)
    p.fx("sink2", xe, 280, "W")
    p.fx("dw", xe, 251.5, "W")
    p.fx("counter", 504.25, yn, "S", w=128.5)
    p.fx("fridge", 458, yn, "S")
    p.fx("range", 530, yn, "S")
    p.fx("island", 500, 270, w=60, d=36, stools=2)
    p.fx("table", 450, 172, "N", w=72, d=42)
    p.fx("tv", X + H, 75, "E")
    p.fx("sofa", 556, 75, "W")
    p.fx("ctable", 450, 75, w=36, d=36)

    p.porch((360, -96, L, 0), "COVERED FRONT PORCH", posts=[(366, -90), (480, -90), (L - 6, -90)],
            steps=[(444, -118, 516, -96)])
    p.porch((366, D, 438, D + 48), "STOOP", steps=[(366, D + 48, 438, D + 66)])
    p.dim_h([0, 156, 222, X, L], -150); p.dim_h([0, L], -190, 9)
    p.dim_v([0, 132, 156, 198, D], -60); p.dim_v([0, D], -100, 9)
    p.highlights = [
        "About 230 sq ft smaller than Plan 1: less to build,\nheat and cool.",
        "30 ft trusses: a lighter, cheaper truss than 32 ft.",
        "Same flow as Option A: one short hall, shared\nwet wall, laundry across the hall.",
        "Tradeoffs: smaller living room, a 5-ft island,\nand a narrow master closet.",
    ]
    return p


# ============================================================ C: East porch under one roof
def plan_C():
    p = Plan("C", "Option C - East Porch",
             "Bedroom wing west with the master facing the front\nyard; kitchen and dining open onto a big east porch.", 672, 384,
             span_note="(same trusses run over the porch)")
    L, D = p.L, p.D
    X = 384.0
    bedroom_zone_32(p, X, master_south=True)
    xe, yn = L - EXT, D - EXT
    # no coat closet (owner, 2026-12-15): the living room runs to the bedroom-wing wall
    # wood stove on the front wall: pipe straight out through an insulated wall thimble to a Class A chimney outside
    p.fx("woodstove", 420.0, EXT, "N")
    # pantry in the northwest corner of the great room
    p.wx(432, 300, D); p.wy(300, X, 432)
    p.room("PANTRY", X, 300, 432, D, small=True, at=(408, 362))
    p.door("v", 432, 312, 342, "a", -1)
    # pantry shelving in an L, clear of the door's swing: 16 in. deep down the west wall, 12 in. across the north wall,
    # five shelves each from 18 in. to 84 in.; a 27 in. aisle
    p.fx("shelf", X + H, (300 + H + D - EXT) / 2, "E", w=D - EXT - 300 - H, d=16)
    p.fx("shelf", (X + H + 16 + 432 - H) / 2, D - EXT, "S", w=432 - H - X - H - 16, d=12)
    p.label(460, 160, "LIVING", 10)
    p.label(540, 225, "KITCHEN", 10)
    p.label(590, 75, "DINING", 10)
    p.label(590, 60, "GREAT ROOM 23'-3\" x 30'-11\"", 6.2, "normal", "#333")
    p.win("R", 300, 48, "C"); p.win("F", 470, 48, "A"); p.win("F", 607, 48, "A"); p.win("R", 46, 36, "B")
    p.door("h", 0, 522, 558, "b", 1)               # centred on the front porch
    p.door("v", L, 110, 170, swing=1, kind="french")          # out onto the covered porch, clear of the dining chairs
    p.fx("counter", 537.4, yn, "S", w=206.25)
    p.fx("fridge", 455.25, yn, "S")                  # 3 in. filler at the pantry wall so a French-door fridge opens; counter beside it
    p.fx("range", 560, yn, "S")
    p.fx("counter", xe, 294.25, "W", w=116.5)
    p.fx("dw", xe, 271.5, "W")
    p.fx("sink2", xe, 300, "W")
    p.fx("island", 556, 288, "N", w=72, d=36, stools=3, label="ISLAND")   # prep space mid-kitchen; 4 ft aisles to the counters, stools to the south
    p.fx("table", 598, 142, "E", w=72, d=42)          # long way north-south between the kitchen and the French doors, clear of their swing
    p.fx("buffet", xe, 203, "W")                  # owner's antique buffet, 60 x 21, between the French doors and the kitchen counter
    p.fx("piano", X + H + 1, 252, "E")            # owner's upright piano, 60 x 28, on the interior wall (bedroom 3 behind), out of the sun and off the outside walls
    p.fx("beamabove", 386.25, 212.5, "E", w=5.125, l=279.75, label="GLULAM BEAM ABOVE (dropped, exposed), 7'-8\" clear under it")   # rafter study: the great room beam
    p.fx("attic", 463, 140, "N", w=22.5, l=54)      # pull-down attic stair in a framed opening in the ceiling joists (x 451-3/4 - 474-1/4), south of the beam
    p.fx("tv", X + H, 92, "E")
    # an L sectional (owner, 2026-12-16): the long side's back to the walk from the front door to the kitchen (x 506-555), facing
    # the TV; the short leg along the north, where the chair was, facing the stove. South end 18 in. past the hearth's corner.
    p.fx("sofa", 506, 112, "W", w=104, ret=72)
    p.fx("ctable", 440, 98, w=28, d=40)

    p.porch((L, 0, L + 144, D), "COVERED EAST PORCH", note="under the main roof\nposts at the two outer corners only",
            posts=[(L + 141.25, 2.75), (L + 141.25, D - 2.75)],
            steps=[(L + 144, 104, L + 166, 176)])
    p.porch((444, -96, 636, 0), "FRONT PORCH", posts=[(447, -93), (497, -93), (583, -93), (633, -93)], steps=[(504, -118, 576, -96)])
    p.dim_h([0, 174, 240, X, L, L + 144], -150); p.dim_h([0, L], -190, 9)
    p.dim_v([0, 240, D], -60); p.dim_v([0, D], -100, 9)
    p.highlights = [
        "The east porch is just more of the same stock\ntrusses on a beam and posts: a 12 x 32 outdoor\nroom facing the view, very little extra cost.",
        "French doors from the dining area onto the porch;\nkitchen sink window looks out across it.",
        "Walk-in pantry beside the refrigerator. Your piano\non the inside wall by the hall; the buffet in the\ndining area between the French doors and the kitchen.",
        "Wood stove in the front corner of the living room:\nthe pipe goes straight out the front wall to an\ninsulated chimney up the outside (no roof cut\ninside the house).",
        "Master bedroom on the south, with a window out\nto the front yard; its bath and closet are behind it\non the quiet north side, beside the laundry plumbing.",
    ]
    p.common_notes = [dr_notes for dr_notes in d.COMMON_NOTES[:2]] + [
        "Water heater (WH) and air handler (AH) side by side at the\nlaundry's north end; the return filter grille is in the hall\nceiling. WH pan drained to daylight.",
        "Pier-and-beam floor. Exterior walls 2x6 @ 24, interior 2x4\nexcept the two 2x6 plumbing walls; 9 ft walls (8'-11\" ceilings).",
        d.COMMON_NOTES[4]]
    p.notes = ["Rev. 1 (2026-12-14): master bedroom moved to the\nsouth side, bath and walk-in closet to the north.",
               "Roof is one gable 68 ft long: 56 ft over the house\nplus 12 ft over the east porch."]
    return p


# ============================================================ D: Farmhouse
def plan_D():
    p = Plan("D", "Option D - Farmhouse",
             "Roomier bedroom wing, a big kitchen with a walk-in\npantry, and a porch the full length of the front.",
             720, 384)
    L, D = p.L, p.D
    X = 408.0
    p.wx(X, 0, D)
    p.wy(168, 180, X); p.wy(210, 180, X)
    p.wx(252, 0, 168); p.wx(252, 210, D)
    p.wx(180, 0, D)
    p.wy(156, 0, 180); p.wx(84, 0, 156)
    p.wy(72, 180, 252); p.wy(318, 180, 252)
    p.wrect(278.25, 287.75, 282.75, D - EXT); p.wrect(252, 285.5, 282.75, 290)

    p.room("MASTER BEDROOM", 0, 156, 180, D, big=True, at=(90, 215))
    p.room("MASTER BATH", 84, 0, 180, 156, at=(125, 132))
    p.room("WALK-IN CLOSET", 0, 0, 84, 156, at=(44, 100))
    p.room("BATH 2", 180, 72, 252, 168, size=False, small=True, at=(226, 120))
    p.room("CL.", 180, 0, 252, 72, small=True, at=(222, 60))
    p.room("LAUNDRY", 180, 210, 252, 318, size=False, small=True, at=(232, 250))
    p.room("MECH.", 180, 318, 252, D, small=True, at=(216, 336))
    p.room("BEDROOM 2", 252, 0, X, 168, big=True, at=(340, 40))
    p.room("BEDROOM 3", 252, 210, X, D, big=True, at=(350, 250))
    p.room("HALL", 180, 168, X, 210, size=False, small=True, at=(290, 189))

    p.win("F", 116, 24, "D"); p.win("B", 90, 48, "A"); p.win("L", 210, 36, "B")
    p.win("F", 330, 36, "B"); p.win("F", 285, 36, "B"); p.win("B", 345, 36, "B")
    p.door("v", 180, 174, 204, "a", -1)
    p.door("h", 156, 90, 120, "a", -1)
    p.door("h", 156, 36, 66, "b", -1)
    p.door("h", 168, 212, 242, "b", -1)
    p.door("h", 168, 340, 370, "b", -1)
    p.door("h", 210, 340, 370, "b", 1)
    p.door("v", 252, 18, 48, "a", -1)
    p.door("h", 210, 214, 244, "b", kind="pocket")
    p.door("h", 318, 214, 244, "b", 1)
    p.door("v", 280.5, 296, 372, swing=1, kind="bypass")
    p.door("v", X, 172, 206, kind="opening")

    p.fx("shower", 116.25, 6.5, "N", w=60, d=42)
    p.fx("vanity", 177.75, 90, "W", w=72, sinks=2)
    p.fx("toilet", 86.25, 90, "E")
    p.fx("tallcab", 177.75, 140, "W", w=24, label="LINEN")
    p.fx("rod", 6.5, 80, "E", w=147)
    p.fx("shelf", 81.75, 70, "W", w=110, d=14)
    p.fx("tub", 216, 74.25, "N")
    p.fx("toilet", 182.25, 120, "E")
    p.fx("vanity", 182.25, 150.75, "E", w=30)
    p.fx("rod", 182.25, 38, "E", w=63)
    p.fx("wd", 182.25, 258, "E")
    p.fx("utilsink", 249.75, 290, "W")
    p.fx("wh", 182.25, 350, "E")
    p.fx("ah", 228, D - EXT, "S")
    p.fx("rod", 254.25, 333.75, "E", w=87.5)
    p.fx("bed", 6.5, 268, "E", w=76, l=80)
    p.fx("dresser", 177.75, 300, "W")
    p.fx("bed", 254.25, 90, "E")
    p.fx("bed", X - H, 300, "W")
    p.fx("attic", 270, 174, "N", w=22.5, l=30)

    # great room x 408..720
    xe, yn = L - EXT, D - EXT
    coat_closet(p, X + H)
    p.wx(480, 288, D); p.wy(288, X, 480)
    p.room("WALK-IN\nPANTRY", X, 288, 480, D, small=True, at=(444, 340))
    p.door("v", 480, 300, 330, "a", -1)
    p.label(500, 150, "LIVING", 10)
    p.label(600, 220, "KITCHEN", 10)
    p.label(620, 75, "DINING", 10)
    p.label(480, 240, "GREAT ROOM 25'-3\" x 30'-11\"", 6.2, "normal", "#333")
    p.win("R", 292.5, 48, "C"); p.win("F", 520, 48, "A"); p.win("F", 640, 48, "A"); p.win("R", 80, 48, "A")
    p.door("h", 0, 452, 488, "b", 1)
    p.door("v", L, 192, 228, "b", -1)             # back door to the east porch
    p.fx("counter", 597.9, yn, "S", w=231.25)
    p.fx("fridge", 500.25, yn, "S")
    p.fx("tallcab", 530.25, yn, "S")
    p.fx("range", 605, yn, "S")
    p.fx("counter", xe, 294.25, "W", w=116.5)
    p.fx("dw", xe, 264, "W")
    p.fx("sink2", xe, 292.5, "W")
    p.fx("island", 600, 285, w=96, d=42, stools=4)
    p.fx("table", 620, 140, "N", w=84, d=42)
    p.fx("tv", X + H, 100, "E")
    p.fx("sofa", 560, 100, "W")
    p.fx("ctable", 470, 100)
    p.fx("chair", 480, 200)

    p.porch((0, -96, L, 0), "COVERED FRONT PORCH (FULL LENGTH)",
            posts=[(6, -90), (150, -90), (294, -90), (438, -90), (582, -90), (L - 6, -90)],
            steps=[(434, -118, 506, -96)])
    p.porch((L, 150, L + 96, 270), "EAST PORCH", posts=[(L + 90, 156), (L + 90, 264)],
            steps=[(L + 96, 174, L + 118, 246)])
    p.dim_h([0, 180, 252, X, L], -150); p.dim_h([0, L], -190, 9)
    p.dim_v([0, 156, D], -60); p.dim_v([0, D], -100, 9)
    p.highlights = [
        "Largest of the six: 15-ft master, 12'-7\" kids' rooms,\nbig shower and 6-ft double vanity in the master bath.",
        "Walk-in pantry, 8-ft island, laundry with a\nutility sink.",
        "Back door from the kitchen to a small east porch.",
        "Full-length front porch: the classic farmhouse look.",
    ]
    return p


# ============================================================ E: Long and narrow
def plan_E():
    p = Plan("E", "Option E - Long and Narrow",
             "28 ft trusses (the lightest and cheapest), both\nbaths with windows, long farmhouse porch.",
             720, 336)
    L, D = p.L, p.D
    X = 396.0
    p.wx(X, 0, D)
    p.wy(144, 168, X); p.wy(186, 168, X)
    p.wx(168, 0, D)
    p.wy(144, 0, 168); p.wx(96, 0, 144)
    p.wx(312, 0, 144); p.wx(312, 186, D)
    p.wy(276, 312, X)
    # reach-in closets in bedrooms 2 and 3, along their west walls
    p.wrect(194.25, 27.75, 198.75, 116.75); p.wrect(168, 23.25, 198.75, 27.75); p.wrect(168, 112.25, 198.75, 116.75)
    p.wrect(194.25, 210, 198.75, 304.5); p.wrect(168, 210, 198.75, 214.5); p.wrect(168, 300, 198.75, 304.5)

    p.room("MASTER BEDROOM", 0, 144, 168, D, big=True, at=(84, 300))
    p.room("MASTER BATH", 0, 0, 96, 144, at=(38, 128))
    p.room("W.I.C.", 96, 0, 168, 144, small=True, at=(140, 125))
    p.room("BEDROOM 2", 168, 0, 312, 144, big=True, at=(272, 124))
    p.room("BATH 2", 312, 0, X, 144, size=False, small=True, at=(345, 50))
    p.room("BEDROOM 3", 168, 186, 312, D, big=True, at=(272, 210))
    p.room("LAUNDRY", 312, 186, X, 276, size=False, small=True, at=(338, 250))
    p.room("MECH.", 312, 276, X, D, small=True, at=(326, 318))
    p.room("HALL", 168, 144, X, 186, size=False, small=True, at=(240, 165))

    p.win("F", 36.5, 24, "D"); p.win("B", 84, 48, "A"); p.win("L", 175, 36, "B")
    p.win("F", 255, 36, "B"); p.win("B", 255, 36, "B"); p.win("F", 344, 24, "D")
    p.door("v", 168, 148, 182, "a", -1)
    p.door("h", 144, 60, 90, "b", -1)
    p.door("h", 144, 104, 134, "a", -1)
    p.door("h", 144, 202, 232, "b", -1)
    p.door("h", 144, 320, 350, "a", -1)
    p.door("h", 186, 202, 232, "b", 1)
    p.door("h", 186, 352, 380, "a", kind="pocket")
    p.door("h", 276, 318, 348, "a", 1)
    p.door("v", 196.5, 32, 108, swing=1, kind="bypass")
    p.door("v", 196.5, 218, 296, swing=1, kind="bypass")
    p.door("v", X, 148, 182, kind="opening")

    p.fx("shower", 36.5, 6.5, "N", w=60, d=36)
    p.fx("vanity", 6.5, 90, "E", w=48)
    p.fx("toilet", 93.75, 62, "W")
    p.fx("rod", 165.75, 70, "W", w=126)
    p.fx("shelf", 98.25, 60, "E", w=100, d=14)
    p.fx("tub", 344.25, 6.5, "N")
    p.fx("toilet", 393.75, 70, "W")
    p.fx("vanity", 393.75, 108, "W", w=36)
    p.fx("tallcab", 314.25, 90, "E", w=24, label="LINEN")
    p.fx("rod", 170.25, 70, "E", w=84)
    p.fx("rod", 170.25, 257, "E", w=85.5)
    p.fx("wd", 393.75, 235, "W")
    p.fx("wh", 393.75, 296, "W")
    p.fx("ah", 358, D - EXT, "S")
    p.fx("bed", 6.5, 250, "E", w=76, l=80)
    p.fx("dresser", 165.75, 260, "W")
    p.fx("bed", 309.75, 70, "W")
    p.fx("bed", 309.75, 260, "W")
    p.fx("attic", 222, 150, "N", w=22.5, l=30)

    # great room x 396..720
    xe, yn = L - EXT, D - EXT
    p.wx(444, 276, D); p.wy(276, X, 444)
    p.room("PANTRY", X, 276, 444, D, small=True, at=(420, 318))
    p.door("h", 276, 404, 434, "a", 1)
    coat_closet(p, X + H)
    p.label(470, 150, "LIVING", 10)
    p.label(600, 200, "KITCHEN", 10)
    p.label(630, 140, "DINING", 9)
    p.label(470, 135, "GREAT ROOM 26'-3\" x 26'-11\"", 6.2, "normal", "#333")
    p.win("R", 270.5, 48, "C"); p.win("F", 520, 48, "A"); p.win("F", 630, 48, "A"); p.win("R", 70, 48, "A")
    p.door("h", 0, 446, 482, "b", 1)
    p.door("v", L, 140, 176, "b", -1)
    p.fx("counter", 567.4, yn, "S", w=242.25)
    p.fx("fridge", 464.25, yn, "S")
    p.fx("tallcab", 494.25, yn, "S")
    p.fx("range", 575, yn, "S")
    p.fx("counter", xe, 247.25, "W", w=114.5)
    p.fx("dw", xe, 242, "W")
    p.fx("sink2", xe, 270.5, "W")
    p.fx("island", 600, 240, w=84, d=42, stools=3)
    p.fx("table", 630, 80, "N", w=72, d=42)
    p.fx("tv", X + H, 100, "E")
    p.fx("sofa", 556, 100, "W")
    p.fx("ctable", 470, 100)

    p.porch((0, -96, L, 0), "COVERED FRONT PORCH (FULL LENGTH)",
            posts=[(6, -90), (150, -90), (294, -90), (438, -90), (582, -90), (L - 6, -90)],
            steps=[(428, -118, 500, -96)])
    p.porch((L, 110, L + 72, 206), "STOOP", steps=[(L + 72, 122, L + 90, 194)])
    p.dim_h([0, 168, 312, X, L], -150); p.dim_h([0, L], -190, 9)
    p.dim_v([0, 144, 186, D], -60); p.dim_v([0, D], -100, 9)
    p.highlights = [
        "28 ft trusses are the lightest and cheapest common\nsize, and easy for two people to set.",
        "Both baths have windows. Bath 2 has a linen cabinet.",
        "Kitchen sink on the east wall, back door to an east\nstoop, pantry closet by the refrigerator.",
        "Tradeoffs: kids' rooms 11'-7\" with reach-in closets,\nmaster bath is 7 ft wide.",
    ]
    return p


ALL = [plan_1, plan_A, plan_B, plan_C, plan_D, plan_E]
