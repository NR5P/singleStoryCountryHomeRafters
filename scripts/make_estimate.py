"""Materials cost estimate for Option C, priced the same way as the Cozy Cabin estimate so the two compare.

    .venv/bin/python scripts/make_estimate.py cost-estimate
writes cost-estimate/Cost_Estimate_Option_C.csv and cost-estimate/Summary.md

Basis: materials only, owner labour, December 2026 US retail. Unit prices are the cabin estimate's prices
(~/Desktop/cozyCabinPlans/cost-estimate/Cost_Estimate.csv, every line sourced there) wherever the same item appears;
items the cabin does not have (trusses, the porch LVL, some window sizes) are estimates and marked so.
Quantities come from this project's model: 3D-model/lumber_schedule.csv, scripts/structure.py, scripts/walls.py,
the Option C floor plan.
"""
import csv
import math
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import model as MD  # noqa: E402
import options  # noqa: E402
import structure as S  # noqa: E402

# low / high multipliers by how solid the price is (the cabin estimate's spreads)
SPREAD = {"cabin price": (0.85, 1.20), "estimate": (0.80, 1.35), "allowance": (0.70, 1.60), "scaled from cabin": (0.76, 1.51)}
TAX = 0.0825
DELIVERY = (300, 600, 1000)

CABIN = dict(area="1,664 sq ft on two floors plus the attic office", materials=(107775, 140001, 197771),
             total=(116966, 152152, 215087),
             trades={"Foundation, connectors and fasteners": 21020, "Lumber and sheet goods": 29775,
                     "Envelope, windows and finishes": 62403, "Plumbing, electrical, heating and stove": 26803})

LINES = []


def line(trade, item, qty, unit, price, basis="cabin price", note=""):
    lo, hi = SPREAD[basis]
    t = qty * price
    LINES.append(dict(trade=trade, item=item, qty=qty, unit=unit, price=price, low=t * lo, typ=t, high=t * hi, basis=basis, note=note))


def concrete_cy(members):
    v = 0.0
    for m in members:
        if m["mat"] != "concrete":
            continue
        if m["kind"] == "box":
            a, b = m["min"], m["max"]
            v += (b[0] - a[0]) * (b[1] - a[1]) * (b[2] - a[2])
        elif m["kind"] == "cyl":
            v += math.pi * m["r"] ** 2 * (m["z1"] - m["z0"])
    return v / 46656.0


def main(out):
    os.makedirs(out, exist_ok=True)
    members = MD.build()
    sched = MD.lumber_schedule()
    fts = S.footings()
    F = "Foundation, connectors and fasteners"
    SW = "Site work and equipment"
    LB = "Lumber and sheet goods"
    EN = "Envelope, windows and finishes"
    ME = "Plumbing, electrical and heating"

    # ---------------- foundation
    cy = concrete_cy(members) * 1.10
    line(F, "Concrete 3,000 psi ready-mix (stem wall footing, pier footings and columns, step pads, HP pad) +10%", round(cy, 1), "cu yd", 184.00,
         note="two pours like the cabin; short-load fees vary by plant")
    line(F, "Form tube 12 in. x 4 ft", sum(1 for f_ in fts if f_["pier_d"] == 12.0), "each", 19.75)
    line(F, "Form tube 16 in. x 4 ft (porch post piers)", sum(1 for f_ in fts if f_["pier_d"] > 12.0), "each", 32.00, "estimate")
    bars4 = 0.0
    for f in fts:
        n = 2 if f["B"] <= 24 else 3
        bars4 += 2 * n * (f["B"] - 6) / 12 + 4 * ((S.Z_PIER if f["kind"] == "house" else S.Z_PPIER) - S.FTG_BOT) / 12
    ring_lf = 2 * ((S.L - 2 * S.STEM_WC) + (S.D - 2 * S.STEM_WC)) / 12            # the stem wall's centreline
    n_dowel = 4 + 2 * 3 + int(ring_lf / 8)                                          # corners, crawl-door jambs, 8 ft o.c.
    bars4 += 2 * ring_lf * 1.10 + 8 * 4                                             # (2) #4 continuous in the footing, laps, corner bars
    bars4 += ring_lf * 1.10                                                         # (1) #4 in the bond beam
    bars4 += n_dowel * (2.0 + 1.0 + (S.N_COURSE - 1) * S.COURSE / 12 + 2.0)        # dowels hooked in the footing + lap bars up
    import make_foundation as MF                      # the F-5 takeoff: one count for the sheet and the estimate
    qf = MF.quantities()
    line(F, "#4 rebar, 20 ft bars (footings, bond beam, dowels, corner footing mats, piers)", qf["rebar4_bars"], "bar", 12.73, note="F-5 takeoff")
    line(F, "#3 rebar for pier ties, 20 ft bars", math.ceil(len(fts) * 4 * 2.8 / 20), "bar", 8.00, "estimate")
    n_sh = sum(1 for f_ in fts if f_["kind"] == "house")          # G2 / G3 piers only (the outside walls stand on the stem wall)
    n_sp = sum(1 for f_ in fts if f_["kind"] != "house" and not f_.get("uplift"))       # the post piers take ABU66Z bases instead
    line(F, "Steel saddle, 3-ply girder, 3/16 HDG (fabricated)", n_sh, "each", 55.00, "estimate", "get a fabricator's quote")
    line(F, "Steel saddle, 2-ply porch girder, 3/16 HDG (fabricated)", n_sp, "each", 45.00, "estimate", "get a fabricator's quote")
    line(F, "1/2 in. HDG through-bolts with nuts and washers", 2 * (n_sh + n_sp), "each", 2.50, "estimate")
    # the stem wall: 8 x 8 x 16 block, 4 hollow courses + a bond-beam course, (the sewer step adds a course for 32 in.)
    per_course = ring_lf / 1.333
    n_vent, n_door = len(MD.SKIRT_VENTS), len(MD.CRAWL_DOORS)
    line(F, "CMU 8x8x16 hollow (stem wall, 4 courses)", qf["blk_hollow"], "each", 2.35, note="F-5 takeoff")
    line(F, "CMU 8x8x16 bond-beam block (top course)", qf["blk_bond"], "each", 2.75, note="F-5 takeoff")
    line(F, "Mortar, type S premix, 80 lb (about 13 block a bag)", qf["mortar_bags"], "bag", 9.50, "estimate", "F-5 takeoff")
    line(F, "Grout / pea-gravel concrete for the bond beam, dowel, jamb and hold-down cells, around the sleeves", round(qf["cy_grout"] * 1.15, 1), "cu yd", 195.00, "estimate", "F-5 takeoff +15%")
    line(F, "Footing forms: 2x12 x 16 ft (both sides, corner footings; reused for nothing else), stakes, spreaders", qf["form_2x12"], "each", 30.50, "estimate", "F-5 takeoff")
    line(F, "Foam sill gasket, 5-1/2 in., 50 ft roll", math.ceil(ring_lf / 50), "roll", 15.00)
    line(F, "Sill-line flashing (Z-flashing where the siding stops over the block), 26 ga", math.ceil(ring_lf / 10), "10 ft pc", 30.00)
    line(F, "Foundation vents 16 x 8 + 3 crawl access doors (in the block)", 1, "lot", 440.00, "estimate", "9 vents + 3 doors")
    line(F, "PVC sleeves laid in the block (drain 6 in., line set 6 in., two cleanouts 4 in., conduit 3 in., water and drains 2 in.)", 8, "each", 12.00)
    line(F, "6-mil poly ground cover + seam tape", 1, "lot", 160.00, "estimate")
    line(F, "Termite pre-treatment by a licensed applicator, with the certificate (R318)", 1, "allow", 800.00, "allowance")
    line(F, "Buried drain, water and power service, backfill", 1, "allow", 1100.00, "scaled from cabin", "cabin steps 5-6: $910")
    # site work: the level building pad (datum 0 = the house's south-west corner grade; the lot falls about 1.9% to the
    # north-east, 0.01344 in. per in. along x and along y), house + porches + 5 ft all round
    fill_cf = 0.0
    for xi in range(-60, int(S.L + 144 + 60), 12):
        for yi in range(-96 - 60, int(S.D + 60), 12):
            fill_cf += max(0.0, 0.01344 * (xi + yi)) / 12.0          # 1 sq ft cell x the fill depth in feet
    fill_cf += (S.L + 144 + 120) * (S.D + 96 + 120) / 144 * 5.0 / 12.0     # + 5 in. to replace the stripped topsoil
    fill_cy = fill_cf / 27.0 * 1.25                                  # +25% for compaction
    line(SW, "Select fill for the building pad, delivered (compacted in 8 in. lifts)", round(fill_cy), "cu yd", 24.00, "estimate", f"about {fill_cf / 27:.0f} cu yd in place, +25% shrink")
    line(SW, "Skid steer + plate compactor rental for the pad, 2 days", 1, "lot", 750.00, "estimate")
    line(SW, "Pad compaction test (density) by a testing lab", 1, "each", 300.00, "estimate")
    line(SW, "Concrete pump or line pump: wall footing day, pier day", 2, "day", 750.00, "estimate")
    line(SW, "Dumpster, 20 yd, two pulls", 1, "lot", 900.00, "estimate")
    line(SW, "Porch truss delivery (6 trusses, set by hand from the porch beams)", 1, "each", 150.00, "estimate")
    line(SW, "Glulam beam delivery and a rented material lift to set it (about 700 lb)", 1, "lot", 350.00, "estimate")
    line(SW, "Silt fence, 100 ft, stakes (installed at the start, out at the end)", 2, "roll", 65.00, "estimate")
    line(SW, "Seed and straw (or sod by the porches) for the disturbed ground", 1, "lot", 350.00, "estimate")
    line(SW, "Front walk: crushed granite on fabric with steel edging, about 40 ft", 1, "lot", 420.00, "estimate")
    line(SW, "Scissor lift or scaffold for the east gable and the porch roof edge, 1 week", 1, "week", 450.00, "estimate")
    # connectors: counted part by part from the model (Hardware/... groups), Simpson-type parts at supply-house prices
    from collections import Counter as _C
    hwc = _C(m["nom"] for m in MD.M if m["group"].startswith("Hardware/") and m["group"] != "Hardware/Chimney")
    hwc["Simpson 1212L"] //= 2                                      # each L strap is modelled as its two legs
    hw_price = {"Simpson H2.5A": ("Hurricane tie H2.5A (each rafter to the plate)", 0.79), "Simpson CMST12": ("Coil strap CMST12, 30 in. (east porch beam ends to their corner posts)", 9.00), "Simpson H2.5AZ": ("Hurricane tie H2.5AZ (joist ends to the sills)", 0.95),
                "Simpson A35": ("Framing angle A35 (gable frames to the plates, east every 16 in.; porch girder ends at the posts)", 1.10),
                "Simpson H10A": ("Hurricane tie H10A (porch trusses on the LVL beams)", 2.10),
                "Simpson CBSQ66-SDS2": ("Column base CBSQ66-SDS2 cast into the pier, with SDS screws (east porch corner posts)", 65.00),
                "Simpson CS16": ("Coiled strap CS16 cut to length (over the great room beam pockets)", 3.50),
                "Simpson MSTA36": ("Strap MSTA36 (ceiling joist splices over the bearing lines, each face)", 3.90),
                "Simpson LSTA24": ("Strap LSTA24 (west gable studs across the plate line)", 2.40),
                "Simpson ABU66Z": ("Post base ABU66Z + 5/8 in. HDG headed anchor bolt cast into the pier (front porch posts)", 44.00),
                "Simpson LCE4": ("Post cap LCE4 (post to beam, 2 per post, on the beam fillers)", 6.00),
                "Simpson LSTA36": ("Strap LSTA36 (east porch beam to the wall plates)", 6.20), "Simpson 1212L": ("Flat L strap 1212L (east wall plate to porch beam)", 7.20),
                "Simpson LSTA18": ("Strap LSTA18 (butted floor joists over a girder; ridge strap at every rafter pair)", 3.20), "Simpson HDU5-SDS2.5": ("Hold-down HDU5-SDS2.5 on the east corner posts (porch beam uplift)", 32.00),
                "5/8 all-thread": ("5/8 in. all-thread rod piece (cast-in lower about 4-1/2 ft, upper about 1-1/2 ft), heavy hex nut, plate washer", 7.00),
                "5/8 coupler nut": ("5/8 in. coupler nut (hold-down rods)", 2.50),
                "Simpson HDU2-SDS2.5": ("Hold-down HDU2-SDS2.5 on the east wall segment end posts", 24.00),
                "Simpson CMSTC16": ("Coiled strap CMSTC16, cut to length (house corners, studs to the sill)", 14.00),
                "5/8 J-bolt": ("Anchor bolt 5/8 x 10 J-bolt with 3 x 4-1/2 x 0.229 slotted plate washer (sill to the bond beam)", 3.50),
                "Simpson LSSRZ": ("Sloped rafter hanger LSSRZ (front porch rafters, both ends)", 6.80), "Simpson LUC26Z": ("Concealed-flange hanger LUC26Z (porch edge joist to post)", 4.20),
                "FastenMaster LedgerLOK 5": ("LedgerLOK 5 in. screws (porch ledger)", 2.80)}
    for nom, q in sorted(hwc.items()):
        nm, pr = hw_price.get(nom, (nom, 2.00))
        line(F, nm, q, "each", pr, note="counted in the model")
    import check_clashes as CC
    cres = CC.check(MD.M, verbose=False)
    line(F, "Joist hanger LUS210 (headers at the attic stair and the ceiling openings)", 12, "each", 2.80, "estimate")
    line(F, "Structural screws 1/4 x 6 in. (great room beam down into its posts)", 4, "each", 2.50, "estimate")
    line(F, "Steel nail plates 1-1/2 x 3 (cables and PEX near a stud face)", len(cres["plates"]) + 10, "each", 0.35, note=f"{len(cres['plates'])} from the clash check + 10 spare")
    line(F, "16 ga x 1-1/2 in. strap over top plates cut more than half (R602.6.1)", len(cres["straps"]), "each", 3.00, note="from the clash check")
    line(F, "Connector nails, HDG / ZMAX, N10 and N8 mixed (about 3,400 for every hole in the schedule), 5 lb", 6, "box", 34.00)
    line(F, "20d HDG common nails for the girder plies (G2, G3), 5 lb", 1, "box", 28.00)
    line(F, "Framing nails 3-1/4 x .131 (16d), 5,000 ct", 2, "box", 72.00)
    line(F, "Sheathing nails 2-3/8 x .113 (8d), 4,000 ct (walls and roof)", 3, "box", 58.00)
    line(F, "Subfloor ring-shank 2-3/8 x .113 (8d) + adhesive (30 tubes)", 1, "lot", 290.00)
    line(F, "Other screws, sill gasket, misc. fasteners", 1, "lot", 900.00, "estimate")

    # ---------------- lumber and sheet goods (from the model's lumber schedule)
    price = {("2x4", 8): 3.98, ("2x4", 10): 5.40, ("2x4", 12): 6.60, ("2x4", 14): 8.20, ("2x4", 16): 9.50,
             ("2x6", 8): 6.90, ("2x6", 10): 8.60, ("2x6", 12): 10.30, ("2x6", 14): 11.90, ("2x6", 16): 13.50, ("2x6", 20): 17.50,
             ("2x8", 8): 9.20, ("2x8", 12): 13.90, ("2x8", 14): 16.20, ("2x8", 16): 18.50, ("2x8", 18): 21.50,
             ("2x10", 12): 17.90, ("2x10", 16): 23.50, ("2x10", 18): 27.50, ("2x10", 20): 31.50, ("2x10 No. 1", 20): 38.00,
             ("2x4", 18): 11.20, ("5-1/8 x 16-1/2 glulam", 24): 1150.00, ("2x8 PT", 8): 12.00, ("2x8 PT", 12): 17.60, ("2x8 PT", 16): 23.50, ("2x8 PT", 14): 20.50, ("2x8 PT", 18): 27.00,
             ("2x10 PT", 16): 29.18, ("2x10 PT", 18): 34.50, ("2x12 PT", 8): 20.00, ("2x12 PT", 12): 30.00,
             ("2x12 PT", 16): 38.72, ("2x12 PT", 18): 45.00, ("5/4x6 PT", 16): 15.19, ("6x6 PT", 10): 55.00,
             ("6x6 PT", 16): 88.00, ("6x6 PT", 12): 66.00, ("1-3/4 x 11-7/8 LVL", 14): 109.00,
             ("1-3/4 x 7-1/4 LVL", 12): 62.00, ("1-3/4 x 7-1/4 LVL", 14): 72.00, ("1-3/4 x 7-1/4 LVL", 16): 82.00, ("2x12", 8): 15.50, ("2x12", 12): 23.00, ("2x12", 16): 30.50, ("1x2", 16): 4.20, ("1x2", 14): 3.70, ("1x2", 12): 3.20, ("1x2", 10): 2.70, ("1x2", 8): 2.20}
    precut = {"2x4 precut 104-5/8": 5.15, "2x6 precut 104-5/8": 7.40}
    sheet = {"3/4 T&G plywood 4x8": 46.00, "5/8 roof sheathing 4x8": 32.50, "5/8 rated 32/16 plywood 4x8, sanded": 50.00, "7/16 OSB 4x10": 24.00, "7/16 OSB 4x8 (gables)": 18.00}
    estimated = {("2x6", 8), ("2x6", 10), ("2x6", 12), ("2x6", 14), ("2x4", 10), ("2x4", 12), ("2x4", 14), ("2x8", 12), ("2x8", 14),
                 ("2x8", 18), ("2x10 PT", 18), ("2x12 PT", 8), ("2x12 PT", 18), ("6x6 PT", 10), ("6x6 PT", 12), ("6x6 PT", 16), ("1-3/4 x 11-7/8 LVL", 14),
                 ("2x8 PT", 12), ("1-3/4 x 7-1/4 LVL", 12), ("1-3/4 x 7-1/4 LVL", 14), ("1-3/4 x 7-1/4 LVL", 16), ("2x12", 8), ("2x12", 12), ("2x12", 16),
                 ("2x10", 12), ("2x10", 18), ("2x10", 20), ("2x10 No. 1", 20), ("2x4", 18), ("5-1/8 x 16-1/2 glulam", 24)}
    for (mat, unit, q) in sched:
        if unit == "precut":
            line(LB, f"{mat}", math.ceil(q * 1.04), "each", precut[mat], note="+4% culls")
        elif unit == "sheet":
            line(LB, f"{mat}", math.ceil(q * 1.05), "sheet", sheet[mat], note="+5% spare")
        else:
            ft = int(unit.split()[0])
            p = price[(mat, ft)]
            cull = 1.0 if "glulam" in mat else 1.05
            line(LB, f"{mat} x {ft} ft" + (" (short pieces nested)" if "nested" in unit else ""), math.ceil(q * cull), "each", p,
                 "estimate" if (mat, ft) in estimated else "cabin price", "+5% culls" if cull > 1 else "ordered to length")
    line(LB, "Porch truss PT: 32 ft common, 6/12, 24 in. o.c., 16 in. tails, raised heel 7-5/8 in. (stock with a raised heel)", len(S.TRUSS_XS) - 1, "each", 215.00, "estimate",
         "the house roof is stick-framed (rafters and joists in the lumber lines above); get a truss yard quote")
    line(LB, "Truss GE2: 32 ft structural (clear-span) gable truss for the open east end, raised heel, studs @ 24 in.", 1, "each", 430.00, "estimate")
    line(LB, "Truss bracing, 2x4 x 16 ft (temporary bracing per the truss drawings for the porch trusses; the modelled bracing is in the 2x4 lines)", 8, "each", 9.50)
    line(LB, "Temporary rafter bracing and ridge shoring while the roof is stick-framed, 2x4 x 16 ft (reused for blocking)", 16, "each", 9.50, "estimate")
    # (the open east-end truss is ordered as a structural gable, GE2, with its studs: none bought loose)
    line(LB, "2 in. rigid foam 4x8 (insulated headers)", 2, "sheet", 40.00, "estimate")

    # ---------------- envelope, windows and finishes
    roof_lf = (2 * math.ceil((S.L + 144 + 2 * S.RAKE) / 36) * ((S.SPAN / 2 + S.EAVE) / math.cos(math.atan(S.PITCH)) / 12 + 0.25)
               + math.ceil((S.FRONT[2] - S.FRONT[0] + 12) / 36) * 8.5)
    line(EN, "R-panel roofing, 26 ga, 36 in. coverage, cut to length", round(roof_lf * 1.03), "lin ft", 4.30)
    line(EN, "Synthetic roof underlayment, 10-square roll", 4, "roll", 110.00, "estimate", "about 28.5 squares with the porch")
    line(EN, "Ridge cap, vented (profiled closure, 8 sq in./ft NFA or more)", 8, "10 ft pc", 60.00)
    line(EN, "Eave drip edge + fascia trim, metal", 17 + 17, "10 ft pc", 37.50)
    line(EN, "Rake trim (main roof + porch)", 10, "10 ft pc", 35.00)
    line(EN, "Roof screws, closures, sealant tape, endwall flashing", 1, "lot", 620.00, "estimate")
    soffit_sf = (2 * (S.L + 144 + 2 * S.RAKE) - (S.FRONT[2] - S.FRONT[0])) / 12 * S.EAVE / 12     # none over the front porch roof
    line(EN, "Metal soffit: both eaves (vented along the house, solid over the porches is fine)", round(soffit_sf), "sq ft", 2.10, "estimate")
    line(LB, "PT plywood 3/4 + 1/2 in. for the front porch beam's 1-1/4 in. fillers (and the 1/2 in. on the east beam fillers)", 3, "sheet", 52.00, "estimate", "1 of 3/4, 2 of 1/2")
    line(LB, "Bolts: the east porch beam fillers to the LVLs (1/2 in. x 7 in. carriage, washers)", 8, "each", 3.20, "estimate")
    line(LB, "Porch stair stringers: a Simpson LSCZ (or A35s) at each stringer top to the rim, PT-rated", 6, "each", 6.50, "estimate")
    line(EN, "Trim wrap on the east porch LVL beams and fillers (1x PT or cedar, or metal fascia): LVL is not for the weather", 1, "lot", 260.00, "estimate")
    line(EN, "Open porch roofs (no ceilings): exterior semi-transparent stain, 2 coats on the front porch rafters, ledger and blocks, the 6 east porch trusses, bracing and attic closure, and the plywood's sanded face (stained on the ground before it goes up)", 1, "lot", 520.00, "estimate")
    line(EN, "Gutters both long eaves + front porch, downspouts to splash blocks 5 ft out (porch downspouts at the corner posts)", 1, "lot", 620.00, "estimate")
    wall_sf = 2 * (S.L + S.D) / 12 * 10.0 + 2 * 128 - 230                 # siding runs 10 ft, skirt cap to the soffit
    line(EN, "R-panel siding, 26 ga, 36 in. coverage, cut to length", round(wall_sf * 1.10 / 3), "lin ft", 4.30)
    line(EN, "Siding trims: J-trim, corners, base trim, gable trim", 52, "10 ft pc", 38.00)
    line(EN, "Siding foam closures + screws", 1, "lot", 550.00, "estimate")
    line(EN, "1x4 PT furring girts @ 24 in. o.c. under the siding, screwed to the studs", math.ceil(wall_sf / 2 / 16 * 1.1), "16 ft pc", 9.50, "estimate")
    line(EN, "Metal head flashing over every window and door", 11, "each", 12.00, "estimate")
    line(EN, "House wrap + seam tape + window flashing tape", 1, "lot", 640.00)
    win = {"A": 330.0, "B": 270.17, "C": 300.0, "D": 290.0}
    from collections import Counter
    cnt = Counter(w[3] for w in options.plan_C().windows)
    for mk in sorted(cnt):
        line(EN, f"Window {mk} vinyl, low-E, NFRC U 0.30 / SHGC 0.23 or better" + (" (egress rated)" if mk == "B" else "") +
             (", tempered obscure" if mk == "D" else ""), cnt[mk], "each", win[mk] + (40.0 if mk == "D" else 0.0), "cabin price" if mk in "BD" else "estimate")
    line(EN, "Front door 36 x 80 insulated steel, prehung", 1, "each", 650.00)
    line(EN, "French doors 60 x 80, prehung, out-swing, non-removable hinge pins, low threshold (1-1/4 in. or less over the subfloor)", 1, "each", 1400.00, "estimate")
    line(EN, "Exterior locksets / handle sets", 2, "each", 90.00, "estimate")
    line(EN, "R-21 batts, 2x6 walls", 20, "bag", 80.00)
    line(EN, "R-49 blown fiberglass, about 1.2 psf (ceiling, IECC 2021 zone 2), blower loaned with purchase", 1792, "sq ft", 0.90, "estimate")
    line(EN, "Z-flashing at the porch decks (siding stops 1 in. above the deck), 10 ft", 5, "each", 30.00)
    line(EN, "Self-adhered membrane strip behind the deck line, roll", 1, "roll", 60.00)
    line(EN, "Pull-down attic stair 22-1/2 x 54, 9 ft ceiling", 1, "each", 320.00, "estimate")
    line(EN, "Insulation dams (attic stair, over the east wall at the porch)", 1, "lot", 40.00, "estimate")
    line(EN, "PT lattice porch skirts with 2x2 PT framing", 1, "lot", 300.00, "estimate")
    line(EN, "Cement backer board for the tub and shower walls, screws, tape", 1, "lot", 180.00, "estimate")
    line(EN, "R-13 batts (floor) + wire supports", 1, "lot", 1500.00, "estimate")
    line(EN, "Rafter vents (eave baffles) in every bay, air-sealing foam and caulk", 1, "lot", 300.00, "estimate")
    line(EN, "Sound: mineral-wool R-15 batts in the walls between the bedrooms and the baths, laundry and great room (x 14'-6\", 20', 32')", 640, "sq ft", 1.10, "estimate")
    line(EN, "Solid-core upgrade for the bedroom and bath doors (5)", 5, "each", 120.00, "estimate")
    line(EN, "Rim joists: R-13 batts (or cut foam) and sealant, rim to subfloor and rim to sill", 1, "lot", 180.00, "estimate")
    line(EN, "Attic stair cover: gasketed, R-49 insulated box + insulation dam", 1, "each", 160.00, "estimate")
    line(EN, "Duct leakage test at rough-in (4 cfm25 per 100 sq ft max)", 1, "each", 200.00, "estimate")
    line(EN, "Blower-door test at the end (5 ACH50 max), with the REScheck report", 1, "each", 250.00, "estimate")
    p = options.plan_C()
    int_len = sum(max(x1 - x0, y1 - y0) for (x0, y0, x1, y1) in p.walls) / 12
    wall_board = (int_len * 2 + 2 * (S.L + S.D) / 12) * 8.9 - 230
    line(EN, "1/2 in. drywall 54 in. x 12 ft (9 ft walls)", math.ceil(wall_board / 54 * 1.08), "sheet", 30.00)
    line(EN, "Stain and clear finish for the exposed great room beam (architectural glulam, sanded at the plant)", 1, "lot", 90.00, "estimate")
    line(EN, "Rafter-bay baffles at the eaves (one per bay, 2 sides)", 2 * (len(S.RAFTER_XS) + 1), "each", 1.60, "estimate")
    line(EN, "5/8 in. ceiling board 4 x 12 (2x10 joists at 16 in., blown fiberglass over it)", math.ceil(1792 / 48 * 1.08), "sheet", 29.00)
    line(EN, "Joint compound, tape, screws, corner bead", 1, "lot", 900.00, "scaled from cabin")
    import options as _op
    _pc = _op.plan_C()
    n_int_doors = sum(1 for d_ in _pc.doors if d_["kind"] in ("swing", "bifold", "bypass", "pocket")
                      and not ((d_["orient"] == "h" and d_["c"] in (0, _pc.D)) or (d_["orient"] == "v" and d_["c"] in (0, _pc.L))))
    allow = [("Flooring: 3/4 x 5 in. white oak, site-finished (sand, stain, 3 coats satin), whole house except baths, laundry, mech", 1560, "sq ft", 6.50),
             ("Floor tile (baths, laundry, mech) and tub-wall tile, thinset, grout", 330, "sq ft", 4.00),
             ("Kitchen backsplash, 3 x 6 subway tile", 32, "sq ft", 9.00),
             ("Shiplap accent walls (TV wall, master bed wall), 1x6 nickel-gap, painted", 210, "sq ft", 3.00),
             ("Stove surround = the heat shield, an L around the corner (front wall and about 5 ft of the west wall): thin fieldstone veneer on cement board over 1 in. non-combustible spacers (open top and bottom) + a stone mantel shelf", 1, "lot", 1250.00),
             ("Primer + 2 coats paint", 1, "lot", 1500.00),
             ("Interior doors (swing, bifold, bypass pair) with jambs", n_int_doors, "each", 200.00),
             ("Interior door hardware: lever passage / privacy sets, bifold and bypass hardware", n_int_doors, "each", 25.00),
             ("Baseboard, 7 in. painted", 640, "lin ft", 2.25),
             ("Door casing", 460, "lin ft", 1.00),
             ("Window casing and stools", 9, "window", 35.00),
             ("Kitchen base cabinets", 27, "lin ft", 95.00),
             ("Kitchen wall cabinets", 18, "lin ft", 90.00),
             ("Countertop: honed soapstone-look quartz (or soapstone)", 49, "sq ft", 55.00),
             ("Open shelves (oak) on brackets, kitchen", 1, "lot", 160.00),
             ("Kitchen island: base cabinets 6 ft, butcher-block top 7 x 3-1/2 ft (stools are furniture)", 1, "each", 1450.00),
             ("Pantry and closet shelving, rods", 1, "lot", 450.00),
             ("Vanities with tops: 60 in. double + 30 in.", 1, "lot", 1120.00),
             ("Toilets with seats and supplies", 2, "each", 200.00),
             ("Tub (hall bath) + master shower pan (set at rough-in)", 1, "lot", 1350.00),
             ("Shower walls and glass door (master), tub-shower glass door", 1, "lot", 500.00),
             ("Faucets, drains, mirrors, bath accessories", 1, "lot", 700.00),
             ("Kitchen sink: 33 in. fireclay farmhouse apron sink, strainer", 1, "each", 520.00),
             ("Appliances (range, refrigerator, dishwasher, microwave-hood, side-by-side washer and dryer)", 1, "set", 3500.00),
             ("Cover plates, door chimes, bath accessories wiring trim", 1, "lot", 150.00)]
    for (it, q, u, pr) in allow:
        line(EN, it, q, u, pr, "allowance")

    # ---------------- plumbing, electrical, heating: itemized from scripts/mep.py (cabin unit prices)
    import mep as E
    pl, dl, dv = E.counts()
    PL, EL, HV = ME, ME, ME
    for size, price10 in [('4" PVC', 31.00), ('3" PVC', 22.00), ('2" PVC', 15.00), ('1-1/2" PVC', 11.51)]:
        ft_ = sum(v for (sy, sz), v in pl.items() if sz == size and sy in ("DWV", "VENT", "SEWER"))
        if ft_:
            line(PL, f"{size} Sch 40 DWV, 10 ft sticks", math.ceil(ft_ * 1.15 / 10), "stick", price10, note=f"{ft_:.0f} ft routed")
    line(PL, "DWV fittings (bends, wyes, couplings, traps, closet flanges, cleanouts, AAV, roof boot), primer + cement", 1, "lot", 620.00,
         "estimate", "counted by fixture from the routes")
    line(PL, "DWV fittings below grade: 3 in. wyes + 1/8 bends (4 each), long-sweep 90, 3x4 increaser, 4 in. two-way cleanout; two 3 in. cleanout extensions (wyes, 1/8 bends, flush plugs at the stem wall)", 1, "lot", 230.00, "estimate")
    line(PL, "Bedding sand, drain and sewer trenches (about 90 ft)", 4, "cu yd", 45.00, "estimate")
    line(SW, "Trencher / mini-excavator rental: crawl trenches right after the footing pour; the sewer later", 2, "day", 300.00, "estimate")
    for size, unit, price in [('1/2" PEX', "100 ft coil", 45.00), ('3/4" PEX', "100 ft coil", 52.75), ('1" PEX', "10 ft stick", 16.00)]:
        ft_ = sum(v for (sy, sz), v in pl.items() if sz == size)
        n = math.ceil(ft_ * 1.1 / (100 if "coil" in unit else 10))
        line(PL, f"{size}", n, unit, price, note=f"{ft_:.0f} ft routed (home runs)")
    line(PL, "PEX manifolds, 14-port cold + 8-port hot with valves, + main shut-off", 1, "set", 585.00, "estimate")
    line(PL, "PEX crimp rings, elbows, angle stops (the clips and stub-out brackets are itemized below)", 1, "lot", 200.00)
    crawl_ft = sum(math.dist(p_["p0"], p_["p1"]) for p_ in E.PIPES if p_["sys"] in ("HOT", "COLD") and max(p_["p0"][2], p_["p1"][2]) < E.FF - 1) / 12
    line(PL, "Pipe insulation on the water lines in the crawl (R-3 on the hot)", math.ceil(crawl_ft / 6), "6 ft piece", 4.50, note=f"{crawl_ft:.0f} ft in the crawl")
    line(PL, "Pressure-balancing tub/shower valves", 2, "each", 97.03)
    line(PL, "Washer box (with hammer arrestors), ice maker box, dishwasher air gap; arrestors at the dishwasher and ice maker", 1, "lot", 120.00)
    line(PL, "Frost-free sillcocks with vacuum breakers", 3, "each", 54.00)
    line(PL, "Water heater 50 gal electric + pan, expansion tank, connectors, T&P line with a listed air-gap fitting (P2804.6.1)", 1, "lot", 816.00)
    line(PL, "Condensate: 3/4 PVC, trap, two float switches, secondary pan", 1, "lot", 190.00)
    # supports, each counted from the model (mep.build_supports), +10% spare
    from collections import Counter as _CS
    sc = _CS(sp_["cat"] for sp_ in E.SUPPORTS)
    sup_price = {"PEX under the floor": ("PEX J-hook hangers (plastic), joist bottoms, 32 in. o.c.", 0.45, PL),
                 "PEX in a joist bay": ("Nail-on PEX clips, joist sides, 32 in. o.c.", 0.25, PL),
                 "PEX at the floor": ("PEX floor grommets + clips at every riser through the floor", 0.80, PL),
                 "PEX through framing": ("Stub-out brackets (drop-ear) at the fixture supplies", 3.50, PL),
                 "Drain or vent, horizontal": ("PVC strap / J-hook hangers, drains and vents, 4 ft o.c.", 1.50, PL),
                 "Drain or vent, vertical": ("PVC riser clamps at floors and plates", 4.50, PL),
                 "Low pipe in the crawl": ("Adjustable pipe stands on pavers (low pipes and the line set in the crawl)", 9.00, PL),
                 "Duct": ("Duct straps 1-1/2 in. (hangers from the rafters, 4 ft o.c.)", 0.60, HV),
                 "Dryer duct": ("Galvanized straps for the dryer duct", 0.50, HV),
                 "Line set": ("Cushioned line-set hangers", 1.75, HV),
                 "Conduit": ("2-1/2 in. PVC conduit straps / stands", 1.25, EL),
                 "Cable": ("Insulated NM staples (within 12 in. of boxes, 4-1/2 ft o.c.)", 0.06, EL)}
    n_cleat = sum(1 for sp_ in E.SUPPORTS if "cleat" in sp_["nom"])
    if n_cleat:
        line(HV, "2x4 cleats across the rafter bays for the duct straps (4 ft each)", math.ceil(n_cleat * 1.1), "each", 2.20, note=f"{n_cleat} placed in the model")
    for cat_, (nm_, pr_, tr_) in sup_price.items():
        if sc.get(cat_):
            line(tr_, nm_, math.ceil(sc[cat_] * 1.1), "each", pr_, note=f"{sc[cat_]} placed in the model (+10%)")
    # electrical: cable lengths as routed in mep.build_wiring (attic home runs, drops), plus 1 ft at every box for make-up
    cable = {}
    for c_ in E.CABLES:
        if c_["ckt"] == 0 or c_["wire"] == "LFMC":
            continue
        cable[c_["wire"]] = cable.get(c_["wire"], 0.0) + math.dist(c_["p0"], c_["p1"]) / 12.0
    for n_, links in E.WIRING.items():           # 1 ft of make-up at each end of every cable
        for l_ in links:
            if l_["wire"] in cable:
                cable[l_["wire"]] += 2.0
    lv = {}
    for c_ in E.CABLES:
        if c_["wire"].startswith("18/"):
            lv[c_["wire"]] = lv.get(c_["wire"], 0.0) + math.dist(c_["p0"], c_["p1"]) / 12.0
    wire_price = {"14/2": (124.00, 250), "12/2": (150.00, 250), "14/3": (186.00, 250), "12/3": (215.00, 250), "10/2": (1.90, 1), "10/3": (2.60, 1),
                  "8/2": (3.00, 1), "6/3": (6.20, 1), "12/2 UF-B": (1.15, 1), "14/2 UF-B": (0.95, 1)}
    for w, ft_ in sorted(cable.items()):
        if w.startswith("18/"):
            continue
        pr, per = wire_price[w]
        kind = "" if "UF" in w else " NM-B"
        if per == 250:
            line(EL, f"{w}{kind}, 250 ft coil", math.ceil(ft_ * 1.1 / 250), "coil", pr, note=f"about {ft_:.0f} ft")
        else:
            line(EL, f"{w}{kind}, by the foot", math.ceil(ft_ * 1.15), "ft", pr)
    line(EL, f"Thermostat cable 18/8 (about {lv.get('18/8 thermostat', 0):.0f} ft) and heat pump control cable 18/2 (about {lv.get('18/2 control', 0):.0f} ft)",
         1, "lot", 65.00)
    line(EL, "Island: 3/4 in. PVC conduit from the crawl into the island base, blank box (future receptacle)", 1, "lot", 25.00)
    gangs = sum(1 for d_ in E.DEV if d_.get("gang"))
    line(EL, "2-gang switch box, 32 in.3, with its second switch", gangs, "each", 6.00)
    dev_price = [("R", "Duplex receptacle + box (tamper-resistant)", 4.00), ("RC", "TR receptacle + box, kitchen counter (GFCI at the breaker)", 4.00),
                 ("RG", "TR receptacle + box (GFCI at the breaker), 'GFCI protected' label", 4.50), ("RW", "WR/TR receptacle + in-use cover (GFCI at the breaker)", 17.00), ("R240", "240 V receptacle + box", 24.00),
                 ("S", "Switch + box", 4.00), ("S3", "3-way switch + box", 7.00), ("J", "Junction / disconnect box", 5.00),
                 ("L", "Ceiling light + box (allowance)", 57.50), ("LR", "Recessed LED wafer light", 35.00), ("LP", "Pendant / porch light, damp-listed (allowance)", 75.00),
                 ("LX", "Exterior wall light (allowance)", 60.00), ("LV", "Vanity light + box (allowance)", 92.50), ("FAN", "Ceiling fan with light + fan box", 194.00),
                 ("EF", "Bath exhaust fan 80 cfm, DC", 193.00), ("SD", "Smoke / CO combination alarm, hard-wired, interconnected", 55.00), ("LA", "Attic lampholder with pull chain", 8.00), ("TS", "Heat pump thermostat", 120.00)]
    for (t, nm, pr) in dev_price:
        if dv.get(t):
            q_ = dv[t] - (sum(1 for d_ in E.DEV if d_.get("gang") and d_["t"] == t) if t in ("S", "S3") else 0)
            line(EL, nm, q_, "each", pr, "allowance" if "allowance" in nm else "cabin price")
    line(EL, "200 A meter-main (outdoor) + 200 A 40-space panel", 1, "lot", 900.00, "estimate")
    # breakers counted from the panel schedule (E-2)
    from collections import Counter as _C2
    bk = _C2()
    for c_ in E.CIRCUITS:
        if c_["wire"] == "-":
            bk[("1-pole spare (plain)", 1, 0)] += 1
            continue
        bk[(c_["prot"], c_["amps"], c_["poles"])] += 1
    bprice = {("AFCI/GFCI", 1): 61.00, ("AFCI", 1): 48.00, ("GFCI", 1): 52.00, ("-", 1): 8.00, ("GFCI", 2): 125.00, ("-", 2): 18.00}
    for (prot, amps, poles), q in sorted(bk.items(), key=lambda kv: (kv[0][2], str(kv[0][0]), kv[0][1])):
        if isinstance(prot, str) and prot.startswith("1-pole spare"):
            line(EL, "1-pole 20 A breaker (spare)", q, "each", 8.00)
            continue
        nm = f"{amps} A {poles}-pole {'plain' if prot == '-' else prot} breaker"
        line(EL, nm, q, "each", bprice.get((prot, poles), 40.00))
    feeder = sum(math.dist(c_["p0"], c_["p1"]) for c_ in E.CABLES if c_["wire"].startswith("4/0")) / 12.0
    line(EL, "Service: 4/0 Al XHHW-2 feeder + #4 Al ground in 2-1/2 in. Sch 80 PVC, ground rods, clamps, #6 Cu, #4 Cu to the stem-wall footing electrode, Type 2 surge device", 1, "lot", 760.00, note=f"feeder about {feeder:.0f} ft")
    line(EL, "Cable stackers (attic home runs; the chase guard strips are in the 1x2 lumber)", 1, "lot", 40.00)
    line(EL, "Boxes for the alarms, lampholder, porch and wall lights (ceiling pans, outdoor blocks over the R-panel ribs)", sum(1 for d_ in E.DEV if d_["t"] in ("SD", "LA", "LX", "LP")), "each", 6.00)
    line(EL, "Outdoor disconnect + whip (heat pump), wire connectors", 1, "lot", 150.00)
    # wood stove (owner's stove, from the cabin): the chimney, thimble and hearth
    line(HV, "Wood stove: the owner's, moved from the cabin", 1, "each", 0.00, "cabin price")
    chim_ft = (S.CHIM_TOP - (S.THIMBLE_Z - 14.0)) / 12.0
    line(HV, "6 in. Class A chimney sections (18 in. / 36 in.)", math.ceil(chim_ft / 3.0), "36 in. section", 145.00, "estimate", f"{chim_ft:.0f} ft from the tee to the cap")
    line(HV, "Insulated wall thimble, tee with cleanout cap, wall support bracket", 1, "set", 330.00, "estimate")
    line(HV, "Wall band, eave firestop / attic radiation shield, roof brace kit, cap with spark screen", 1, "set", 290.00, "estimate")
    line(HV, "6 in. double-wall black stovepipe, 4 ft + adapter", 1, "set", 160.00, "estimate")
    line(HV, "Hearth pad (slate tile on cement board, 54 x 56) and the wall heat shield behind the stone surround", 1, "lot", 240.00, "estimate")
    line(HV, "Chimney R-panel roof flashing boot and storm collar", 1, "set", 85.00, "estimate")
    # heating and cooling
    line(HV, "Heat pump 2-1/2 ton, 16 SEER2, inverter (Goodman class; size by Manual J)", 1, "each", 3000.00)
    line(HV, "Air handler, variable speed, 5 kW heat kit", 1, "each", 2550.00)
    line(HV, "Line set 3/8 x 3/4 insulated (about 40 ft, under the floor), block sleeve (the pad is in the ready-mix)", 1, "lot", 500.00, "estimate")
    line(HV, "Supply plenum (insulated) + return stand with its side return opening", 1, "lot", 330.00)
    for d_, price25 in [(16, 165.0), (14, 140.0), (12, 115.0), (10, 95.0), (8, 75.0), (7, 66.0), (6, 58.0), (5, 50.0), (4, 42.0)]:
        ft_ = dl.get(("SUP", d_), 0.0)
        if ft_:
            line(HV, f"{d_} in. R-8 insulated duct (trunk: metal + R-8 wrap; branches: flex)", math.ceil(ft_ * 1.15 / 25), "25 ft", price25, "estimate",
                 f"{ft_:.0f} ft routed")
    for d_, price25 in [(16, 165.0), (14, 140.0), (12, 115.0), (10, 95.0)]:
        ft_ = dl.get(("RET", d_), 0.0)
        if ft_:
            line(HV, f"{d_} in. R-8 insulated return duct (hall ceiling grille to the stand; master jumper)", math.ceil(ft_ * 1.15 / 25), "25 ft", price25, "estimate",
                 f"{ft_:.0f} ft routed")
    line(HV, "Return: 20 x 30 filter grille in the hall ceiling + boot", 1, "lot", 95.00, "estimate")
    line(HV, "Dropped ceiling at the laundry's north end: 2x4 framing, board (the ceiling above it boarded first)", 1, "lot", 160.00, "estimate")
    line(HV, "Master bath fan upgrade: continuous-rated 60/80 cfm + ventilation controller (M1505.4)", 1, "each", 120.00, "estimate")
    line(HV, "Wood stove outside combustion-air kit (stove maker's)", 1, "each", 90.00, "estimate")
    line(HV, "Takeoffs with dampers, boots, ceiling registers", len(E.REGISTERS), "each", 45.00)
    line(HV, "Transfer grilles, 14 x 6 pairs (bedrooms 2 and 3), with a sealed sheet-metal sleeve lining the stud bay between them (R403.3)", 2, "pair", 60.00)
    line(HV, "Return jumper, master suite: 12 in. R-8 flex, 2 ceiling grilles, boots (about 16 ft)", 1, "lot", 160.00)
    line(HV, "Manual J / S / D design by the HVAC contractor", 1, "each", 250.00, "estimate")
    line(HV, "Bath fan ducts, range hood duct (metal, backdraft damper), 3 roof caps, dryer 4 in. rigid duct + floor box + wall cap", 1, "lot", 260.00, "estimate")
    line(HV, "Mastic and UL 181 tape (the duct straps are itemized)", 1, "lot", 85.00)

    # ---------------- totals
    trades = {}
    for l in LINES:
        t = trades.setdefault(l["trade"], [0.0, 0.0, 0.0])
        t[0] += l["low"]
        t[1] += l["typ"]
        t[2] += l["high"]
    mat = [round(sum(t[i] for t in trades.values())) for i in range(3)]
    tax = [round(m * TAX) for m in mat]
    tot = [mat[i] + tax[i] + DELIVERY[i] for i in range(3)]          # whole dollars, so the table adds up as printed
    cont = [round(t * 0.1) for t in tot]

    with open(os.path.join(out, "Cost_Estimate_Option_C.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Trade", "Item", "Qty", "Unit", "Unit price (typical)", "Cost low", "Cost typical", "Cost high", "Price basis", "Notes"])
        for l in LINES:
            w.writerow([l["trade"], l["item"], l["qty"], l["unit"], f"{l['price']:.2f}", round(l["low"]), round(l["typ"]), round(l["high"]),
                        l["basis"], l["note"]])

    heated = S.L * S.D / 144
    md = []
    md.append("# Option C: materials cost estimate, compared with the Cozy Cabin\n")
    md.append("Materials only (owner labour), December 2026 US retail, priced the same way as the cabin estimate: the cabin's sourced unit "
              "prices wherever the item is the same, estimates where it is new (the porch trusses, the glulam, the porch LVL, some window sizes), and the same "
              "allowances for things not chosen yet. Quantities come from this house's board-by-board model and plans. Every line is in "
              "Cost_Estimate_Option_C.csv.\n")
    md.append("| | Low | Typical | High |\n|---|---:|---:|---:|")
    md.append(f"| Materials | ${mat[0]:,.0f} | ${mat[1]:,.0f} | ${mat[2]:,.0f} |")
    md.append(f"| Sales tax (8.25%) | ${tax[0]:,.0f} | ${tax[1]:,.0f} | ${tax[2]:,.0f} |")
    md.append(f"| Delivery (allowance) | ${DELIVERY[0]:,} | ${DELIVERY[1]:,} | ${DELIVERY[2]:,} |")
    md.append(f"| **Total** | **${tot[0]:,.0f}** | **${tot[1]:,.0f}** | **${tot[2]:,.0f}** |")
    md.append(f"| Contingency, 10% (keep it in the budget) | ${cont[0]:,} | ${cont[1]:,} | ${cont[2]:,} |")
    md.append(f"| **Budget with contingency** | **${tot[0] + cont[0]:,}** | **${tot[1] + cont[1]:,}** | **${tot[2] + cont[2]:,}** |\n")
    md.append("## Compared with the Cozy Cabin (typical)\n")
    md.append("| | Option C (single story) | Cozy Cabin (two story) |\n|---|---:|---:|")
    order = [("Foundation, connectors and fasteners", "Foundation, connectors and fasteners"), ("Lumber and sheet goods", "Lumber and sheet goods"),
             ("Envelope, windows and finishes", "Envelope, windows and finishes"), ("Plumbing, electrical and heating", "Plumbing, electrical, heating and stove")]
    for (a, b) in order:
        md.append(f"| {a if a == b else a + ' (both with the wood stove)'} | ${trades[a][1]:,.0f} | ${CABIN['trades'][b]:,.0f} |")
    md.append(f"| {SW} (the cabin's were in its foundation line) | ${trades[SW][1]:,.0f} | - |")
    md.append(f"| **Total with tax and delivery** | **${tot[1]:,.0f}** | **${CABIN['total'][1]:,.0f}** |")
    md.append(f"| Heated floor area | {heated:,.0f} sq ft, one floor | {CABIN['area']} |")
    md.append("| Covered porches | 512 sq ft (east 384 + front 128) | front porch |")
    md.append(f"| Total (with tax and delivery) per heated sq ft | ${tot[1] / heated:,.0f} | about ${CABIN['total'][1] / 1664:,.0f} (on 1,664) |\n")
    md.append("## By trade (Option C)\n")
    md.append("| Trade | Low | Typical | High |\n|---|---:|---:|---:|")
    for k, v in sorted(trades.items(), key=lambda kv: -kv[1][1]):
        md.append(f"| {k} | ${v[0]:,.0f} | ${v[1]:,.0f} | ${v[2]:,.0f} |")
    md.append("\n## Why it lands where it does\n")
    md.append(f"- One floor means a bigger foundation and roof per square foot (a block stem wall, {len(fts)} piers, a stick-framed roof and 6 porch trusses over 1,792 sq ft, plus 512 sq ft of covered porch), "
              "but no second floor system, no stair and no attic office floor; one exposed glulam beam in the great room. The wood stove moves over from the cabin; its chimney goes straight out the front wall.")
    md.append("- RAFTER STUDY: the house roof is stick-framed like the cabin's (2x10 rafters and ceiling joists @ 16 in.), for an open attic; it needs the great room glulam, girder G2A and its piers, and more framing labour than trusses.")
    md.append("- Single-hung windows (the cabin's six egress casements were $600 each).")
    md.append("- The finishes allowances (flooring, cabinets, counters, doors, appliances) carry most of the low-high spread, as in the cabin.\n")
    md.append("## Least certain\n")
    md.append("- The glulam beam (about $1,150, architectural appearance) and the six raised-heel porch trusses (about $215 each): get quotes.")
    md.append(f"- Fabricated pier saddles ({sum(1 for f_ in S.footings() if f_['kind'] == 'house' or not f_.get('uplift'))} of them): fabricator's quote.")
    md.append("- Ready-mix: per-yard price and short-load fees vary by plant.")
    md.append("- Plumbing, electrical and heating are itemized from this house's routes (P-1, E-1, M-1); fittings are a counted allowance and the light fixtures are allowances.")
    md.append("- Included site work and equipment: the building pad's fill (with topsoil replacement), compaction and test, two concrete pump days, "
              "silt fence, porch truss and glulam delivery, a dumpster, a trencher day, a lift for the east gable, seed and straw, and a crushed-granite front walk.")
    md.append("- Not included: hand and power tools, a hired HVAC tech for the vacuum and charge, utility service and meter, septic or well, "
              "permits or third-party inspections, and labour.")
    with open(os.path.join(out, "Summary.md"), "w") as f:
        f.write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "cost-estimate")
