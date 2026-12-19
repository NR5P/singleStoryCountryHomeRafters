"""Build book for Option C: every job in order, what must come before it, the work, the checks, and its parts and spend.

    .venv/bin/python scripts/make_build_book.py build-book
Parts come from the 3D model (scripts/model.py) and the priced lines of the cost estimate (scripts/make_estimate.py), so a
change to the design changes the book.
"""
import contextlib
import html
import io
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(__file__))
import make_estimate as ES  # noqa: E402
import model as MD  # noqa: E402
import structure as S  # noqa: E402
from make_structure import fi as _fi  # noqa: E402
import structure as S  # noqa: E402

STEPS = [
    dict(t="Lay out the house and order long-lead items", needs=[],
         work=["Call 811 before digging. Get spot grades or a topo and set the finished floor (S-1 notes). Pump and inspect the septic tank, get its permit file, pothole its inlet (the sewer arrives about 20 in. down), locate the drain field and fence it off; permit the system for the new house (TCEQ 285).",
               "Install the silt fence on the low (north-east) side. Then build the pad (S-1): strip the topsoil, place and compact select fill in 8 in. lifts to the datum, level under the house and porches, its shoulders falling 6 in. in the first 10 ft from the stem walls (R401.3; beside the porches level for 2 ft past their edges (over the outer post footings), then only 5 in. in the next 3 ft, then a swale, so the decks stay 30 in. or less over grade); about 16 in. of fill at the north-east; get the density test. Then locate the corners from the site layout (house south-west corner 70 ft from the west fence, 112 ft from the road fence) and set batter boards off the pad",
               "Confirm with the utility where the electric service comes from and where the meter goes, and where the water comes from; plan both trenches up the west side (P-1, E-2).",
               "Order: the 6 porch trusses (5 PT commons with a 7-5/8 in. RAISED HEEL + 1 GE2 structural gable for the open east end, S-3; exposure C; tell the yard about the open porch), the great room beam (5-1/8 x 16-1/2 x 24 ft glulam 24F-V4, ARCHITECTURAL appearance, sealed; lead time can be weeks), the 2x10 rafters and ceiling joists (SP No. 2, and ten 20 ft SP No. 1 for the master suite), 38 pier saddles from a fabricator (26 for G2 / G2A / G3, 12 for the porch girders) (inside width 4-7/8 in. for the 3-ply girders, 3-1/4 in. for the porch girders: wet PT plies run 1-9/16 to 1-5/8 in.; HDG shims take up the slack), a 20 yd dumpster, windows (low-E, U 0.30 / SHGC 0.23; egress-rated bedroom units; tempered obscure shower window) and doors (A-2).",
               "Apply early for the electric service (the co-op's lead time can be weeks) and any county / OSSF permits; where the county has no building inspections, line up a third-party inspector for the HOLD points. Set up temporary power (a pole with GFCI outlets), water and a portable toilet."],
         checks=["Diagonals equal within 1/2 in. (56 x 32 ft: 64 ft 6 in.).", "Front wall faces south, the long walls run east-west."],
         groups=[], keys=["Select fill", "Skid steer", "compaction test", "Dumpster", "Silt fence"]),
    dict(t="Dig and pour the stem wall footing and the pier footings", needs=[1],
         work=["Strings back on (batter boards off the pad). Dig the stem wall trench 34 in. wide (20 in. footing + forms), centred on the wall line (S-1, F-sheets), to 30-1/4 in. below the pad (38-1/4 in. at the sewer step on the north wall, x 49'-6\" to 52'-2\"), and out to the two combined corner footings at the east corners (each takes the porch beam post and the nearest porch piers, S-1); then the G2 / G2A / G3 and porch pier holes to 30 in., into undisturbed soil under the fill. The G2 / G3 end piers and the front porch back row are poured with the wall footing.",
               "Form the wall footing (2x12 forms both sides, 20 in. apart, tops level all round 18-1/4 in. below the pad, the step one course lower); (2) #4 continuous on chairs with corner bars; #4 dowels on templates at every corner, both jambs of each crawl door and 8 ft o.c.; a #4 bar tied to the continuous bars stubbing up under the meter (x 19'-4\") for the grounding electrode; pier mats and verticals in their holes.",
               "Set the lower pieces of the 8 hold-down rods on templates before the pour (5/8 in. all-thread, heavy hex nut on a 2-1/2 x 2-1/2 x 1/4 in. plate washer 5 in. up, above the mat): 2 at the east corners on the porch beam posts' west faces, 6 at the east wall's segment ends beside its openings, each at a block-cell centre (S-1, F-3). At the sewer step, the upper footing's ends go 8 in. deeper for 12 in. and pour with the lower footing.",
               "Pour the wall footing, the two combined corner footings and the pier footings; screed level.",
               "Right after the pour, while a machine can still reach in (no block yet): dig the bedded trenches inside the wall line for the 3 in. main (4 in. below grade at its head, x 5'-6\", falling 1/8 in. per ft east, then north and deeper at the kitchen) and for the hall bath branch (P-1); 4 in. of sand in the bottom. Cover or rope them off."],
         checks=["HOLD: footing and rebar inspection before the pour.", "Trench and hole bottoms firm and dry; no loose soil.", "Footing top level within 1/4 in. (it sets the block coursing)."],
         groups=["Foundation/Footings", "Foundation/Stem wall footing"], keys=["Concrete", "#4 rebar", "#3 rebar", "Footing forms", "Concrete pump", "all-thread", "plate washer"]),
    dict(t="Pour the piers, lay the stem wall and set the sill", needs=[2],
         work=["Brace a 12 in. form tube on each G2 / G2A / G3 footing, plumb, on the girder lines (S-1; G2A: 4 piers under the hall's north wall, y 17 ft 7 in., its east one under the great room beam's post); 16 in. tubes under the 6 porch posts: the 4 front porch piers each with a 5/8 in. HDG headed anchor bolt cast in, 15 in. deep and tied to the pier's verticals (ABU66Z bases later); the 2 east corner piers with a CBSQ66-SDS2 column base cast in, set to its line and height.",
               "Pour each pier 1/2 in. low; set each steel saddle (two welded anchor legs into the wet concrete) on shims to the laser at its datum elevation (G2 / G2A / G3 piers +12.0 in., porch piers +7.5 in. over the pad datum, shot from the benchmark), aligned on a string; dry-pack non-shrink grout under the base plate.",
               "Lay the stem wall (8 x 8 x 16 block, type S mortar, running bond): first course in a full mortar bed; courses 1-2 below grade, 3 crosses grade, 4 takes the nine vents, 4-5 the three crawl doors in the west wall; the sewer step gets one extra course. Lay in every sleeve as you go (north wall: building drain 6 in. at x 50'-10\", water service 2 in., service conduit 3 in., line set 6 in., condensate and pan drain; west wall: the main's 4 in. cleanout sleeve at y 26'-8\", course 4; south wall: the hall branch's 4 in. cleanout sleeve at x 14'-7\", course 4): nothing gets cut through the wall later.",
               "Thread the block over the 8 hold-down rods so each stands in a cell; grout those cells full; each rod ends in a coupler nut 2 in. below the subfloor line (the top pieces go in after the walls stand).",
               "HOLD: pre-grout inspection (dowels, hold-down rods, bond-beam bar, bolt template). Grout the dowel, door-jamb and corner cells every two courses, rodded (grout screen under the bond-beam course except at those cells); top course bond-beam block with (1) #4, grouted full and level; push the 5/8 x 10 in. J-bolts in while wet at 4 ft o.c. and 10 in. from each sill end and splice (template).",
               "Sill: 2x8 PT flat on a foam sill gasket, drilled to the bolts, 3 x 4-1/2 x 0.229 slotted plate washers reaching to within 1/2 in. of the sheathed face, nuts snug; no bolt over a crawl door (one in each grouted jamb cell); at the two east corners the 5/8 in. hold-down rods cast into the corner footings come up the grouted corner cells; top within 1/4 in. of level all round (it is the joists' bearing: +23-1/4 in.)."],
         checks=["Saddle seats within 1/8 in. of a laser line on each girder line; saddles square to the girder lines.",
                 "Cast-in post bases turned the right way (they can't turn later): the east corner posts' CBSQ66 straps on the east and west faces (the girder butts the north / south face, the edge joist hangs on the west); the front porch ABU66Z bases with their straps north and south (the girders butt the east and west faces).",
                 "Backfill: once the grout has cured 3 days, licensed termite treatment of the trench and the block (R318, hollow block), then backfill both sides of the stem wall in tamped 6 in. lifts, outside to the finished-grade marks (F-5).", "Sill top level with the saddle line + 11-1/4 in. (the girder depth) all round.", "Every sleeve in before the next course goes on."],
         groups=["Foundation/Bond beam", "Foundation/Grout", "Foundation/Piers", "Foundation/Saddles", "Foundation/Stem wall", "Foundation/Sill"], keys=["Form tube", "Steel saddle", "Post base ABU66Z", "Column base CBSQ66", "CMU", "Mortar", "Grout / pea-gravel", "sill gasket", "PVC sleeves laid", "Anchor bolt", "coupler"]),
    dict(t="Lay the buried sewer and services", needs=[3],
         work=["Inside the stem wall, before the girders go on: clean out and re-level the sand in the trenches dug in step 2.",
               "Trench and lay the 4 in. PVC building sewer from just outside the north stem wall (its sleeve is in the block) to the septic tank at 1/4 in. per ft; increaser and two-way cleanout just outside the footing.",
               "Lay the 3 in. main and the hall bath branch in their trenches with the wyes for every drop (P-1); at the head of the main a wye and its cleanout extension out through the 4 in. sleeve in the west stem wall to a plug flush with the block (the crawl is under 24 in. high, P3005.2), and the hall branch's cleanout extension laid in from its sleeve in the south wall, capped, to join its head at rough-in; and the long-sweep turn north through the footing sleeve; stub each drop up above grade and cap it.",
               "Water service (1 in.) and the electric service conduit to the north side; through their sleeves in the north stem wall.",
               "Test the underground drain (10 ft head), inspect, then backfill and compact; mark the drop stubs."],
         checks=["Sewer and main fall the whole way (no bellies).", "Water line 12 in. below grade minimum.", "HOLD: underground plumbing inspection before backfill."],
         groups=["Plumbing/Building sewer"], keys=["Buried drain", "Bedding sand", "Trencher", '4" PVC', '3" PVC', "DWV fittings below grade"]),
    dict(t="Set the girders", needs=[3, 4],
         work=["Rim joists and the doubled end joists sit over the sill bolts' nuts and plate washers: notch the bottom of each over its washer, about 1-1/4 in. deep x 5 in. long (well inside R502.8.1's end-notch limit; they bear on the sill full length). The long walls' bolts are set between the joists (F-3 template).", "Build each 3-ply 2x12 PT girder (G2, G3 and the short G2A: the outside walls sit on the stem wall) in place in the saddles, ending 1/2 in. off the stem walls: splice every ply over a pier, never two plies at the same pier (pattern in the 3D model).",
               "Nail plies 2 rows of 20d at 32 in., staggered, 2-20d at ends and each splice (S-1, S-7); through-bolt to every saddle (2 - 1/2 in. HDG)."],
         checks=["Girder tops level end to end and line to line (string or laser).", "Crowns up."],
         groups=["Floor/Girders"], keys=["through-bolts", "2x12 PT", "20d HDG", "Framing nails"]),
    dict(t="Frame the floor", needs=[5],
         work=["Rims and doubled end joists on the sills; 2x8 joists @ 16 in. from the west end, bearing on the sills at the outside walls, lapped 3 in. over G2 and G3.",
               "Doubled joists under the north-south walls, each running the whole bay girder to girder (S-2); two extra joists under the hall tub (at 16'-8\" and 18'), three under the wood stove and hearth (at 34', 35'-4\" and 36'-8\": 8 in. o.c. there); two 2x8 blocks between the LVLs under the water heater; under the two 2x6 plumbing walls (at 6'-6\" and 14'-6\") a 1-3/4 x 7-1/4 LVL under the wall's west edge and another as the next joist east (about 21-1/2 in. o.c.), so the drains can run under the wall and the vents rise straight off them (S-2, P-1). Where two joists meet in the same spot over G2 / G3, butt them on the girder's centre and strap them with an LSTA18.",
               "Subfloor: every sheet end lands on a joist; where a row crosses G2 or G3 the short 2x8 nailers carry the joint (S-2). Solid blocking over G2 and G3 in every bay (the drains now pass below, in trenches).",
               "H2.5AZ at every joist end on the front and back sills."],
         checks=["Joist layout 16 in. o.c. (sheet edges land on joists).", "Square: diagonals equal."],
         groups=["Floor/Joists", "Floor/Rim", "Floor/Blocking"], keys=["2x8 x", "2x8 PT", "Hurricane tie H2.5AZ", "7-1/4 LVL", "Strap LSTA18", "Connector nails"]),
    dict(t="Lay the subfloor", needs=[6],
         work=["3/4 in. T&G plywood, long edges across the joists, end joints staggered 4 ft, glued and screwed (S-2 note 2).", "Before each sheet over a hold-down rod goes down, mark the rod's coupler on the sheet and bore 3/4 in. through it, so the upper rod pieces drop straight in later (step 8): the 2 corner rods and the 6 on the east wall."],
         checks=["Tongue-and-groove seated; 1/8 in. gaps at ends."],
         groups=["Floor/Subfloor"], keys=["3/4 T&G plywood", "Subfloor ring-shank"]),
    dict(t="Frame, sheathe and stand the outside walls", needs=[7],
         work=["Build each wall flat (front wall: the chimney thimble's flat 2x6 header and sill in the stud bay at 34'-0-3/4\" to 35'-11-1/4\", and flat 2x6 blocks for the tee bracket and the wall band): 2x6 @ 24 in. from the south-west corner (rafters at 16 in. on the double top plate), headers, kings, two jacks each side at every opening over 30 in. in the front and back walls, sills, cripples (S-6). At the two east corners of the front and back walls, a 3-ply 2x6 post cut to the porch beam's underside, and the top plates stop there.",
               "Sheathe flat with 7/16 OSB 4x10 standing, lapping down over the rim; cut openings after. Leave the corner sheets and the top 16 in. of the west wall and east-corner sheets tacked only, until the CMSTC16 corner straps (this step), the LSTA36 beam straps (step 10) and the LSTA24 gable straps (step 11) are on under them",
               "Stand, plumb, brace; double top plate: the front and back walls' upper plate stops at the end walls and the west wall's runs over the corners; upper-plate splices half a piece from the lower ones; CMSTC16 corner straps.",
               "Nail the OSB as uplift sheathing (exposure C): 8d at 3 in. into the top plates, the rim and the sill, 6 in. on the other edges (4 in. on the east wall: it carries the porch roof's wind), 12 in. in the field (S-5, S-7); east wall hold-downs: drop each rod's top piece through the plate and subfloor into its coupler; HDU2-SDS2.5 on the 6 segment end posts (the king stud plus a stud nailed on where S-7 shows one) and HDU5-SDS2.5 on the west face of the two 3-ply corner posts; nuts snug."],
         checks=["Walls plumb and straight to a string; top plates level.", "Rough openings to S-5."],
         groups=["Walls/Exterior", "Sheathing/Walls"], keys=["2x6 precut", "2x6 x", "2x10 x", "7/16 OSB 4x10", "rigid foam", "Sheathing nails", "CMSTC16", "HDU2", "HDU5", "coupler nut"]),
    dict(t="Frame the inside walls", needs=[8],
         work=["2x4 @ 16 in., double top plate, full-height 104-5/8 precut studs (the ceiling joists sit on or nail to every partition); top-plate joints in the two plies 8 ft apart; the two plumbing walls (between the baths and the laundry, and between the master bath and closet) are 2x6; flat headers at doors, EXCEPT in the two BEARING walls: the hall's north wall (on girder G2A) and the master suite's bath / closet wall (over the 8 in. o.c. floor joists) get (2) 2x6 headers on edge with a 1/2 in. spacer.",
               "Great room beam posts, built up as you frame: (4) 2x4 nailed in the x 32 ft wall north of the hall's cased opening (y 17'-5-1/2\" to 17'-11-1/2\"), standing on the doubled joist over G2A's east pier; (4) 2x6 in the east wall at the same y (framed with the east wall, step 8). Leave the top plates out over each post: the beam drops in there.",
               "Bore the plates and studs only where S-7 and the clash report show, centred; nail plates and plate straps as listed.",
               "Partitions across the ceiling joists nail up into each joist; those that run between joists get flat 2x4 blocks every 24 in. for their plates and the drywall's edge. Fur the hall tub alcove\'s end to 60-1/4 in. clear for the 60 in. tub"],
         checks=["Door rough openings: door + 2 in. wide, 82-1/2 in. high."],
         groups=["Walls/Interior"], keys=["2x4 precut", "2x4 x"]),
    dict(t="Build the porch decks, posts and porch beams", needs=[3, 8],
         work=["Porch girders on their saddles, 2x8 PT joists @ 16 in., 5/4 PT decking (east porch boards run north-south; front porch east-west).",
               "Stand the 6x6 posts on their 16 in. piers: the front porch posts in ABU66Z bases on the 5/8 in. headed anchor bolt cast into the pier; the two east corner posts in CBSQ66-SDS2 bases cast into the pier, on F5 footings (wind uplift); the porch girders butt the posts, bear on the pier beside them, and get two A35s each; set the east porch LVL beams flush with the wall plates in two LCE4 caps per post, on the 3-ply posts in the house corners; LSTA36 from each beam to the wall plates, and a 1212L flat L strap on top from the east wall plate to each beam end (before the roof framing).",
               "Front porch: four posts and the flush (2) 2x8 beam (the rafters come after the main roof), brought out to the 6x6's width with 1-1/4 in. fillers (3/4 + 1/2 in. PT plywood, glued and nailed): full length on the south face (the gutter goes on it), over each post on the north face; LCE4 caps on the post faces the beam runs across. East porch corner posts from 12 ft 6x6 (they cut to 10 ft exactly).",
               "East porch: over each outer corner post bolt a 2 in. filler (2x12 + 1/2 in. plywood) to the inside face of the LVL so both LCE4 caps nail to the beam. At the house corners, a 30 in. CMST12 strap on the outside face from the LVL down onto its 3-ply post, every hole filled (before the sheathing). The LVLs are left out in the open porch: wrap them (and the fillers) in 1x PT or cedar trim, or metal fascia, after the porch trusses are on; LVL is not made for the weather."],
         checks=["LVL tops exactly at the wall-plate height (the porch trusses bear on them).", "Deck 7-1/4 in. below the door thresholds."],
         groups=["Porches/East/Girders", "Porches/East/Joists", "Porches/East/Decking", "Porches/East/Posts", "Porches/East/Beams",
                 "Porches/Front/Girders", "Porches/Front/Joists", "Porches/Front/Decking", "Porches/Front/Posts", "Porches/Front/Beam"],
         keys=["Coil strap CMST12", "Trim wrap", "PT plywood 3/4", "Bolts: the east porch beam", "1-3/4 x 11-7/8 LVL", "2x10 PT", "5/4x6 PT", "6x6 PT", "Post cap LCE4", "Flat L strap", "Strap LSTA36", "LUC26Z", "2x12 x"]),
    dict(t="Frame the roof: beam, ceiling joists, rafters, porch trusses", needs=[9, 10],
         work=["Great room beam first: lift the 24 ft glulam (about 700 lb: a rented material lift or a crew of four on two ladders and a lift) into the pockets over its two posts, top flush with the plates; 2 structural screws down into each post; CS16 strap over each pocket tying the cut top plates across (R602.6.1). Keep its finished faces wrapped until the drywall is done.",
               "Ceiling joists, 2x10 @ 16 in. from the west end (x 17-1/2 in. first), each on the east face of its rafter's layout mark: the south ones from the south wall to the bearing line (the master suite wall at y 20 ft for the first 11, the hall's north wall at y 17'-6\" to x 32 ft, the beam at y 17'-8-1/2\" in the great room), the north ones from there to the north wall; butt them on the bearing line and strap each joint with an MSTA36 on both faces. The 20 ft joists over the master suite are SP No. 1 (check the stamp). Clip each outside end to the roof slope. Frame the attic stair opening and the two duct / grille openings (S-3) with doubled 2x10 headers in LUS210 hangers.",
               "Ridge: set the 2x12 ridge board on temporary posts at the gables and every 8 ft, level at the height on S-4. Rafters 2x10 @ 16 in., cut from one pattern: birdsmouth with the full 5-1/2 in. seat, plumb cut at the ridge, tails ripped to 5-1/2 in. deep and cut to length on a string line. Set them in pairs, directly opposite, each beside its ceiling joist: (6) 16d through the heel into the joist (the rafter tie), 3-16d toe nails to the plate, an H2.5A on the rafter's other face, an LSTA18 over the ridge at every pair (no collar ties). Leave the south tail off the rafter at 34'-8\" (the chimney passes there).",
               "Gable frames: build the west one (2x4, dropped 3-1/2 in. for the rake outlookers) and the east one (full height; it closes the attic from the porch) flat on the deck and stand them on the end walls; A35 every 24 in. west, every 16 in. east; LSTA24 across the west plate line at the gable studs. Gable bracing at all three gables (BCSI-B3): 2x6 strongback flat at mid-height of the gable studs, 2x4 diagonals down to 2x4 laterals on the ceiling joists (or the porch truss chords) about every 4 ft.",
               "Porch trusses: 5 PT commons and the GE2 on the porch LVL beams at 24 in. (set by hand), H10A each end; brace per the truss drawings. 2x4 rake ladders; 2x6 sub-fascia on the tails, every joint on a tail (breaks at x 12, 25'-4\", 40 and 53'-4\")."],
         checks=["Rafters plumb and at 16 in.; ridge straight and level; every heel nailed to its joist before the temporary ridge posts come out.",
                 "No rafter or ceiling joist notched or bored; nothing passes through them (S-7).",
                 "Safety: brace the gable frames and the first rafter pairs before working off them; harness on a roof anchor from here through roofing (the eave is about 12 ft up, the roof 6/12 metal)."],
         groups=["Roof/Rafters", "Roof/Ceiling joists", "Roof/Ridge board", "Roof/Gable frames", "Roof/Great room beam", "Roof/Ceiling openings",
                 "Roof/Trusses", "Roof/Rake ladders", "Roof/Fascia", "Sheathing/Gables", "Roof/Partition blocking", "Roof/Porch truss bracing", "Roof/Attic stair", "Roof/Gable bracing"],
         keys=["Porch truss", "Truss GE2", "glulam", "Truss bracing", "Temporary rafter", "gable studs", "2x10 x", "2x10 No. 1", "2x12 x", "Hurricane tie H2.5A ", "Hurricane tie H10A", "Strap LSTA24", "Strap MSTA36", "Framing angle A35", "LUS210", "Structural screws", "Coiled strap CS16", "7/16 OSB 4x8"]),
    dict(t="Sheathe the roof and dry it in", needs=[11],
         work=["Front porch roof FIRST, before the main roof's south eave is sheathed over x 36 to 54 ft: under the rafter tails there is only about 3 in. at the eave and 10 in. at the wall, so frame it, deck it, lay its underlayment and set its R-panel top ends, closures and endwall flashing while you can still reach down between the tails from above; then sheathe that stretch of the main eave.", "5/8 in. roof sheathing, staggered, H-clips or blocking at unsupported edges per the panel stamp; stop it 1-1/2 in. each side of the ridge for the ridge vent slot from 2 ft in from the west end to 2 ft short of the east wall (x 2 ft to 54 ft, the house only: solid over the porch and the last 2 ft, so the ridge stays 40-50% of the attic's vents); synthetic underlayment.",
               "Front porch: a self-adhered membrane on the OSB behind the ledger first (the house wrap laps over it later); 2x8 PT ledger as long as the beam (16 ft 6 in.), 2 LedgerLOK screws into every stud, king and cripple it crosses (find them; never into a bay); 2x6 rafters in LSSRZ sloped hangers at the ledger and at the flush beam (the hangers take the uplift; no ties on top), the end rafters 1-1/2 in. past the porch ends, clear of the corner posts' caps; 5/8 rated 32/16 plywood deck with its sanded face down; flash the ledger over the top (R703.4). The porch roof stays open underneath (no ceiling): pick straight, clean 2x6s for the rafters, stain them, the ledger and the plywood's sanded face on the ground before they go up (2 coats, exterior semi-transparent), set the 2x6 light block between the rafters at x 47 ft / 49 ft, 4 ft out from the wall, flush with their bottoms, and drive nails and staples from above or into the hidden faces.",
               "Open east-end truss: 2x4 laterals flat on the bottom chords at the quarter points and four 2x4 diagonals back to the house's east gable frame (BCSI-B3; an A35 through the closure into its bottom chord at each).",
               "The east porch has no ceiling: you look up at its trusses. Stain the 6 porch trusses (x 58 ft to 68 ft) on the ground before they are set, and the bracing before it goes up. Over the porch the roof deck is 5/8 APA-rated 32/16 plywood with a sanded face (BC), face down, stained on the ground first; the house sheets stop on the east gable frame. Close the attic off there: 5/8 plywood on the gable frame's east (porch) face, from the bottom of its bottom chord to the roof deck and out over the tails to the sub-fascia at both eaves, notched around the bracing ends; seal the notches and the porch-light cable's hole with foam (the insulation dam; keeps birds and wasps out of the attic). 2x4 blocks between the bottom chords for the two porch lights (x 63 ft, 8 ft and 24 ft from the south side), flush with the chord bottoms.",
               "On both open porch roofs the roofing screws' points come through the plywood (about 3/4 in. with the 1-1/2 in. screws). Over the porches use the shortest screw the panel maker's 115 mph table allows; leave the points (cutting them strips the coating and they rust-streak the stain)."],
         checks=["Porch roofing about 2 in. under the 2x6 sub-fascia (4 in. below the rafter tails).", "Nailing 6 in. edges, 12 in. field."],
         groups=["Sheathing/Roof", "Porches/Front/Roof", "Porches/East/Closure", "Porches/East/Light blocks"], keys=["5/8 roof sheathing", "5/8 rated 32/16", "Sloped rafter hanger", "Open porch roofs", "LedgerLOK", "underlayment"]),
    dict(t="Roof it", needs=[12],
         work=["Eave drip and fascia trim, R-panel from the downwind end, screws per the panel maker's 115 mph pattern; closures; ridge cap.",
               "Front porch at 2/12: sealant tape in every lap; endwall flashing up the wall; gutter on the beam.",
               "Vented ridge closure (8 sq in./ft NFA or more), vented soffit both eaves (more intake than the ridge); gutters on both eaves (the south one stops at the front porch ends; the porch gutter is sized for both roofs), downspouts to splash blocks 5 ft out, clear of the porch steps.",
               "Mark the four roof penetrations on the deck at their S-3 locations (the 3 in. vent stack, the two bath fan caps, the range hood cap) and keep panel side laps and screws clear of them; the plumber and the HVAC tech cut them in from the roof in steps 15 and 16, each with a retrofit (split) EPDM boot for R-panel sealed to the ribs, or the cap's own flashing. The chimney goes up in step 20 (right after the siding): leave only that eave panel loose until then; check its boot's base fits between the pipe and the drip edge (the chimney is about 3-1/2 in. from the roof edge), or have a custom eave flashing bent.", "Over the front porch roof the truss-tail bays get screened blocking (bird and insect closures) at the wall line, since there is no soffit there."],
         checks=["Panels square to the eave; screws snug, not crushed."],
         groups=["Envelope/Roofing"], keys=["R-panel roofing", "Ridge cap", "Eave drip", "Rake trim", "Roof screws", "Gutter", "Metal soffit"]),
    dict(t="House wrap, windows and doors", needs=[8, 13],
         work=["HOLD: wall sheathing nailing inspection (uplift / shear nailing, straps) before the wrap covers it.", "House wrap shingle-fashion; flash each rough opening (sill pan, jambs, head) before setting windows and doors.",
               "Set windows and doors level and plumb; flash heads under the wrap; metal head flashing over each before the siding.",
               "Front door sill on the subfloor: the porch deck is 6-1/4 in. below the floor, so the step down from the threshold stays under 7-3/4 in.", "East French doors: order an out-swing pair (they open onto the porch, A-1), with non-removable hinge pins. Both exterior doors: thresholds 1-1/4 in. or less above the subfloor (1/2 in. over the oak), so the 6-1/4 in. drop to the porch deck stays under 7-3/4 in. (R311.3.1)."],
         checks=["Egress windows: sills at or under 44 in. in bedrooms; NFRC labels left on for the inspector.", "Shower window tempered (etched mark)."],
         groups=["Openings"], keys=["Window", "Front door", "French doors", "locksets", "House wrap", "head flashing"]),
    dict(t="Rough-in plumbing", needs=[7, 9, 13],
         work=["First, behind the master shower (north wall) and the hall tub: insulate the wall and seal an air barrier (OSB or rigid board) over it; then set the tub on its ledger and mortar bed and the shower pan, and protect them.", "Drains per P-1: the 3 in. main lies in its bedded trench in the crawl and turns north at the kitchen to its sleeve in the north stem wall above the stepped footing; the hall bath drains run under the wet wall (tub head dry-vented, toilet wet-vented, P3108), then the branch drops straight down into its own trench under G2 and G3 and wyes into the main; every drop rises from its capped stub (step 4) and enters the main through a 1/8 bend and a wye rolled up 45 degrees, pointing downstream; the master toilet and shower drains run under the bath / closet wall; the lav and washer traps sit above the floor with sanitary tees in the wall; every vent rises straight up a plumbing wall.",
               "PEX home runs from the manifold: under the joists on their own lanes, up into the fixture's joist bay, through bored holes (2 in. from the joist edges) to the stub; condensate and pan drains each on its own line out through their sleeves in the north stem wall; the T&P through a listed air-gap fitting in the laundry (P2804.6.1), then full size out through the wall above the floor. Cut the 3 in. stack up through the roof at its mark and seal its boot (step 13).",
               "Follow the explorer and P-1 exactly: the routes are clash-checked against every board. Test drains and supply before covering.",
               "Support every run where the explorer's Supports layer shows it (P-2 counts them): PEX J-hooks on the joist bottoms and nail-on clips in the bays every 32 in., a grommet and clip where each PEX riser comes through the floor, a drop-ear bracket at every stub-out; PVC strap hangers every 4 ft and a riser clamp at every floor and plate; adjustable pipe stands on pavers under anything lower than 15 in. in the crawl; the buried pipes bedded."],
         checks=["Slopes 1/8 in. per ft (3 in.) and 1/4 in. per ft (smaller).", "No girder notched or bored.",
                 "Tests before anything is covered: drains and vents filled to 10 ft of head (or 5 psi air) for 15 min with no drop (P2503.5); water lines at working pressure (or 60 psi air if the PEX maker allows) for 15 min (P2503.7). Shield plates where S-7 lists them."],
         groups=["Plumbing/Drains", "Plumbing/Vents", "Plumbing/Cold", "Plumbing/Hot", "Plumbing/Manifold", "Plumbing/Condensate and relief",
                 "Supports/PEX", "Supports/Drain", "Supports/Low pipe"],
         keys=["DWV", "DWV fittings", "PEX", "Pipe insulation", "Pressure-balancing", "Washer box", "sillcocks", "PEX J-hook", "PEX clips", "floor grommets", "Stub-out brackets", "PVC strap", "riser clamps", "pipe stands", "shower pan", "nail plates", "16 ga x 1-1/2"]),
    dict(t="Rough-in heating, cooling and exhaust", needs=[9, 11, 13],
         work=["Before buying: Manual J / S / D by the HVAC contractor (about 2-1/2 tons expected, M-1).", "First, at the laundry's north end: hang and tape the ceiling board over the area the dropped ceiling will cover, sealed to the top plates (it is the attic's air barrier above the dropped ceiling, IECC R402.4.1.1).", "Pour (or set a composite) 42 x 42 heat pump pad behind the kitchen (M-1) before the outdoor unit goes on.", "Air handler (upflow) on its return stand beside the water heater at the laundry's north end; the 16 in. supply and the 16 in. return run in the dropped ceiling under that board (about 7 ft 6 in.), south to where the attic is high enough, then up through the ceiling into the attic (seal both where they pass); frame the 2x4 dropped ceiling around them. In the attic, trunks stepping 14-12-10 in. east and 10-8 in. west above the insulation, R-8 branches to the ceiling boxes (M-1).",
               "Return: 20 x 30 filter grille in the hall ceiling, its 16 in. R-8 duct up over the trunks and down into the dropped ceiling, north to the side of the stand; the master suite's 12 in. insulated return jumper over the trunks to the hall ceiling; 14 x 6 transfer grille pairs for bedrooms 2 and 3 (high on the bedroom side, low on the hall side, one stud bay). Bath fans (the master one continuous-rated, the house's fresh-air ventilation) and the range hood to roof caps; dryer 4 in. rigid from its floor box straight down into its joist bay and north out the rim (no low spot); line set under the floor to the heat pump outside the kitchen's north wall.", "Hang the trunks, branches and the return jumper on 1-1/2 in. duct straps from the trusses every 4 ft (no sags, nothing resting on the insulation), the line set on cushioned hangers every 4 ft, the dryer duct strapped in its bay (the explorer's Supports layer shows each one)."],
         checks=["Every joint sealed with mastic or UL 181 tape.", "Condensate trapped and pitched."],
         groups=["HVAC", "Supports/Duct", "Supports/Dryer", "Supports/Line set"], keys=["Heat pump", "Air handler", "Line set", "plenum", "duct", "Takeoffs", "Transfer grilles", "Return jumper", "Manual J", "Duct straps", "Galvanized straps", "line-set hangers", "Mastic", "Return:", "return duct", "Dropped ceiling", "fan upgrade", "Condensate:"]),
    dict(t="Rough-in electrical", needs=[9, 13, 15],
         work=["Meter-main outside the north wall (where the utility says); 4/0 Al XHHW-2 + #4 Al ground in 2-1/2 in. Schedule 80 PVC down the outside of the north wall, through its sleeve in the stem wall, on the ground (the ground cover laps around it in step 19) under girder G3, and straight up in the joist bay into the bottom of the hall panel. Bond the stem-wall footing electrode and two ground rods.",
               "Pull every circuit box to box in the order on E-3: home runs leave the top of the panel through their own holes (two rows), ride cable stackers along the ceiling joists either side of the panel bay, cross the attic in the chase between 1x2 guard strips (y 25'-8\" to 28'-8\"), 1.2 in. apart; along a chord each cable gets its own staple line; into each box every cable through its own hole. No splices outside boxes.",
               "3-way travelers and the smoke / CO interconnect in 14/3; the three porch lights in UF-B (sunlight-resistant), each its own cable from its porch's wall-light box (the east porch's two each home to that box), stapled along a rafter, joist or chord within 12 in. of the box and every 4-1/2 ft, into a 1/2 in. pancake box (6 cu in., external connector, one cable only) screwed to its block; where the front porch cable leaves the wall through the ledger, bore it sloping down to the outside and seal it; thermostat 18/8 from the air handler; 18/2 control cable strapped to the line set; a 3/4 in. conduit from the crawl into the island's base to a blank box (a future island receptacle). Nail plates where cable is within 1-1/4 in. of a stud face (S-7 lists each).", "Staple NM with insulated staples within 12 in. of every box and every 4-1/2 ft along the joists and studs (bored holes count as support); strap the service conduit every 6 ft."],
         checks=["Box heights per E-3: receptacles 16 in., switches 48 in., counters and baths 44 in., outdoor 18 in., thermostat 54 in.", "No more than three cables touching anywhere (334.80).", "The panel stays dead until the rough-in passes inspection and the utility sets the meter; then energize one circuit at a time."],
         groups=["Electrical", "Wiring", "Supports/Cable", "Supports/Conduit"], keys=["NM staples", "conduit straps", "NM-B", "receptacle", "Switch", "switch", "light", "Ceiling fan", "Bath exhaust", "Smoke / CO", "thermostat", "Thermostat cable", "2-gang", "UF-B", "Cable stackers", "lampholder",
                                      "meter-main", "breakers", "breaker", "Service:", "Outdoor disconnect", "Junction", "GFCI", "2-pole", "nail plates", "16 ga x 1-1/2", "1x2 x"]),
    dict(t="Insulate", needs=[14, 15, 16, 17],
         work=["From below, before any ceiling board: staple a rafter-vent baffle in every rafter bay over the outside walls (the heel is about 7-1/2 in.; from the attic later the eaves are out of reach), with its eave dam, so the R-49 stays off the soffit vents.", "Sound: mineral-wool R-15 batts in the 2x6 wet wall (master side), the laundry / air-handler wall of bedroom 3 and the wall between bedrooms 2 and 3 and the great room.", "R-21 batts in the 2x6 walls; R-13 in the floor on wire supports, tight to the subfloor; R-13 at every rim, rims sealed to the subfloor and the sill; foam every penetration (dryer, line set, service conduit, boxes in outside walls); the chimney thimble sealed only per its listing (sheet-metal collar and high-temperature sealant, no foam in its clearance).",
               "The ceiling's R-49 blown fiberglass goes in after the ceiling drywall (step 21)."],
         checks=["Batts fill the bays without compressing; no gaps at the rim.",
                 "HOLD before drywall: framing, plumbing, mechanical and electrical rough-in inspections, the pressure tests, and the insulation inspection."],
         groups=[], keys=["R-21", "R-13", "Rim joists", "mineral-wool", "Rafter vents", "Rafter-bay baffles"]),
    dict(t="Close the crawl", needs=[4, 15, 16, 17, 18],
         work=["Rough-grade so the crawl floor is not below the ground outside (R408.6), sloped to the north-east.",
               "Termite pre-treatment by a licensed applicator, with the certificate (R318): the crawl soil before the ground cover (the trench and block were treated before backfill, step 3).",
               "Set the nine 16 x 8 foundation vents in their course-4 openings (one within 3 ft of every corner; net free area 1/1,500 with the ground cover) and hang the three 24 x 16 crawl doors face-mounted on the block (16 in. clear) in the west wall (between the south wall and G2, G2 and G3, G3 and the north wall).",
               "6-mil poly ground cover lapped 6 in., up the stem wall 6 in., taped around every drain drop, pier and conduit; porch lattice skirts."],
         checks=["Vents open; access doors 24 x 16 minimum with nothing behind them."],
         groups=["Foundation/Stem wall openings", "Envelope/Lattice"], keys=["Foundation vents", "ground cover", "Termite", "lattice"]),
    dict(t="Metal siding", needs=[14, 19],
         work=["1x4 PT girts at 24 in. o.c. over the house wrap, kerfed on the back every 16 in. so water behind them drains, screwed into the studs; a Z-flashing on the sill line over the block, corner trim, J-trim at openings; R-panel siding plumb, screwed to the girts per the maker's 115 mph pattern; gable trim.", "Right after the siding: the Class A chimney outside (step 25 lists the parts and details), so the loose eave panel gets its flashing boot and storm collar and the roof is closed.", "Along the porch decks the siding stops 1 in. above the deck on a Z-flashing, with a self-adhered membrane strip on the wall below it (the deck boards stop 1/2 in. off the sheathing)."],
         checks=["Panel ribs line up corner to corner."],
         groups=["Envelope/Siding", "Envelope/Flashing"], keys=["R-panel siding", "Scissor lift", "Z-flashing", "Class A chimney", "thimble", "brace kit", "Chimney R-panel", "membrane strip", "Siding trims", "Siding foam", "furring girts"]),
    dict(t="Drywall", needs=[18, 20],
         work=["Ceilings first (5/8 in.; order the 54 in. wide board from a drywall supplier), sealed to the top plates, then walls (54 in. x 12 ft, two rows on the 9 ft walls); moisture-resistant and cement board at the baths; board the dropped ceiling at the laundry's north end (its ceiling above was boarded in step 16).",
               "Duct leakage test (72 cfm25 or less) while the ducts are still reachable; then from the attic: a dam at the attic stair (the plywood closure over the east wall is the dam on the porch side), the attic stair with its gasketed R-49 cover, and R-49 blown fiberglass to the bag chart depth (about 18-20 in., under the ducts). Storage only on raised decking above it."],
         checks=["Screws 12 in. o.c. ceilings, 16 in. walls."],
         groups=[], keys=["drywall", "ceiling board", "Joint compound", "R-49", "Attic stair", "Insulation dams", "backer board", "Duct leakage"]),
    dict(t="Finishes", needs=[21],
         work=["Paint, flooring, trim and doors; cabinets and counters; tile; shelving."],
         checks=[], groups=[], keys=["Flooring", "tile", "Primer", "Interior doors", "Interior door hardware", "Solid-core", "Baseboard", "casing", "Window casing", "cabinets", "Countertop", "shelving", "Shiplap", "Open shelves", "backsplash"]),
    dict(t="Trim out the plumbing, electrical and heating; start up", needs=[22],
         work=["Set the water heater first (fill it before power), then fixtures and appliances; take the laundry door slab off to bring the washer and dryer through (about 28 in. clear for a 27 in. unit); devices and fixtures; panel labelled.",
               "Start up the heat pump (vacuum and charge by a licensed tech), balance the registers, test every GFCI/AFCI and smoke alarm."],
         checks=["Water heater filled before power.", "Every circuit labelled.",
                 "Blower-door test 5 ACH50 or less (about 1,330 cfm50), with the REScheck report; final inspections."],
         groups=["Plumbing/Water heater"], keys=["Vanities", "Toilets", "glass door", "Faucets", "Appliances", "Water heater", "Blower-door", "Kitchen sink", "Cover plates"]),
    dict(t="Steps, walks and punch list", needs=[23],
         work=["Pour the porch step landing pads (S-1; the heat pump pad went in at step 16); porch steps (3 risers onto the pads), front walk to the drive; final grading away from the house; seed or sod the bare ground and keep the silt fence until it takes.",
               "Final inspections (building, electrical, plumbing, mechanical) and the certificate of occupancy; final cleanup and dumpster out."],
         checks=["Risers equal within 3/8 in.; grade falls 6 in. in the first 10 ft from the stem walls (IRC R401.3); beside the porches level for 2 ft past the deck edges, then only 5 in. in the next 3 ft, then a swale, so the decks stay 30 in. or less above grade (no guards)."],
         groups=["Porches/East/Steps", "Porches/Front/Steps"], keys=["Porch stair stringers", "Seed and straw", "Front walk"]),
    dict(t="Wood stove, hearth and chimney", needs=[13, 20, 22],
         work=["Framing (done with the front wall): flat 2x6 header and sill around the 14-1/2 in. thimble opening in the stud bay at 34'-0-3/4\" to 35'-11-1/4\"; flat 2x6 blocks behind the tee bracket and the wall band.",
               "Outside (done in step 20, right after the siding): set the insulated wall thimble; tee with cleanout cap on its wall support bracket outside; Class A chimney up through the eave overhang where the rafter tail was left off with the maker's firestop / attic radiation shield where it passes the soffit (flashing for R-panel, storm collar), wall band, roof brace kit 5 ft above the roof, cap with spark screen.",
               "Hearth pad (non-combustible) 54 x 56 in.; the wall heat shield is the stone surround, an L around the corner (the stove is only about 23 in. off the living room's west wall): along the front wall behind the stove, and along the west wall from the corner to 18 in. past the stove's front (about 5 ft); cement board on 1 in. non-combustible spacers, open 1 in. at the floor and at the top so air moves behind it, the thin stone on its face; a stone (not wood) mantel shelf; nothing combustible within the stove's listed clearances (no firewood on the hearth). Set the stove and its double-wall connector to the thimble."],
         checks=["2 in. air space from the chimney to every board.", "Top at least 3 ft over the eave and 2 ft over any roof within 10 ft.",
                 "Clearances per the stove's own label: its side is about 15 in. from the living room window frame, so the stove (with its side shield) must be listed for that, or add a listed wall shield; outside-air kit connected; CO alarm working."],
         groups=["Wood stove", "Hardware/Chimney"], keys=["Wood stove", "Stove surround", "stovepipe", "Hearth pad"]),
]


def main(out):
    os.makedirs(out, exist_ok=True)
    with contextlib.redirect_stdout(io.StringIO()):
        ES.main(os.path.join(os.path.dirname(out) or ".", "cost-estimate"))
    lines = list(ES.LINES)
    members = MD.build()
    used = set()
    assigned = {i: [] for i in range(len(STEPS))}
    # each purchase line goes to the step whose matching key is the most specific (longest); ties go to the earlier step
    for li, l in enumerate(lines):
        best = None
        for i, st in enumerate(STEPS):
            for k in st["keys"]:
                if k.lower() in l["item"].lower() and (best is None or len(k) > best[0]):
                    best = (len(k), i)
        if best:
            assigned[best[1]].append(l)
            used.add(li)
    for li, l in enumerate(lines):
        if li not in used:
            assigned[21].append(l)          # anything left lands in finishes
    parts = {i: Counter() for i in range(len(STEPS))}
    # hardware goes to the step that installs what it connects
    HW = [(("column base", "anchor bolt", "post base"), 3), (("joist to girder", "joist to sill", "joists butted", "drain", "in place of blocking"), 6), (("corner strap",), 8),
          (("truss", "gable-end", "gable stud", "gable frame", "rafter to plate", "ridge strap", "ceiling joist splice", "beam pocket"), 11), (("porch girder end", "post cap", "LVL", "porch beam", "edge joist"), 10), (("rafter", "ledger"), 12)]
    for m in members:
        if m["group"].startswith("Hardware/") and m["group"] != "Hardware/Chimney":
            nm = m["name"].lower()
            st_ = next((n for keys_, n in HW if any(k.lower() in nm for k in keys_)), 8)
            parts[st_ - 1][(m["name"], m["nom"])] += 1
            continue
        for i, st in enumerate(STEPS):
            if any(m["group"].startswith(g) for g in st["groups"]):
                parts[i][(m["name"], m["nom"])] += 1
                break
    total = sum(l["typ"] for l in lines)
    css = """
body{font:14px/1.45 -apple-system,Segoe UI,Helvetica,Arial,sans-serif;color:#1d1d1f;max-width:980px;margin:32px auto;padding:0 20px}
h1{font-size:28px;margin:0 0 4px}h2{font-size:19px;margin:30px 0 6px;border-top:2px solid #333;padding-top:14px}
.sub{color:#555}.need{color:#6b4f00;font-size:13px}table{border-collapse:collapse;width:100%;margin:6px 0 4px;font-size:13px}
td,th{border-bottom:1px solid #e3e3e3;padding:3px 6px;text-align:left;vertical-align:top}th{background:#f4f4f2}
td.n{text-align:right;white-space:nowrap}.cost{font-weight:600}.toc a{color:#1d1d1f;text-decoration:none}.toc li{margin:2px 0}
.chk{background:#f2f7ee;border-left:3px solid #6a9a46;padding:4px 10px;margin:6px 0}
@media print{h2{page-break-before:always}body{margin:0}}
"""
    h = [f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>Build Book: Single-Story Country Home</title><style>{css}</style></head><body>"]
    h.append("<h1>Build book: Single-Story Country Home</h1>")
    h.append(f"<p class='sub'>56 x 32 ft, block stem wall and piers, 9 ft walls, a stick-framed 6/12 roof (rafter study: open attic, exposed great room beam). {len(STEPS)} jobs in order. "
             f"Parts counted from the 3D model; spend from the cost estimate (materials, typical, before tax): ${total:,.0f}. "
             "Sheets referred to are in plans/Option_C_Plan_Set.pdf and plans/mep/.</p>")
    h.append("<ol class='toc'>")
    run = 0.0
    for i, st in enumerate(STEPS):
        c = sum(l["typ"] for l in assigned[i])
        h.append(f"<li><a href='#s{i + 1}'>{html.escape(st['t'])}</a> <span class='sub'>(${c:,.0f})</span></li>")
    h.append("</ol>")
    for i, st in enumerate(STEPS):
        c = sum(l["typ"] for l in assigned[i])
        run += c
        h.append(f"<h2 id='s{i + 1}'>{i + 1}. {html.escape(st['t'])}</h2>")
        if st["needs"]:
            h.append("<div class='need'>Before this: " + ", ".join(f"<a href='#s{n}'>{n}. {html.escape(STEPS[n - 1]['t'])}</a>" for n in st["needs"]) + "</div>")
        h.append("<ul>" + "".join(f"<li>{html.escape(w)}</li>" for w in st["work"]) + "</ul>")
        if st["checks"]:
            h.append("<div class='chk'><b>Check:</b> " + " ".join(html.escape(x) for x in st["checks"]) + "</div>")
        if parts[i]:
            h.append("<table><tr><th>Part in the 3D model</th><th>Size</th><th class='n'>Count</th></tr>")
            for (nm, nom), q in sorted(parts[i].items(), key=lambda kv: (-kv[1], kv[0])):
                h.append(f"<tr><td>{html.escape(nm)}</td><td>{html.escape(str(nom))}</td><td class='n'>{q}</td></tr>")
            h.append("</table>")
        if assigned[i]:
            h.append("<table><tr><th>Buy</th><th class='n'>Qty</th><th>Unit</th><th class='n'>Typical</th></tr>")
            for l in assigned[i]:
                h.append(f"<tr><td>{html.escape(l['item'])}</td><td class='n'>{l['qty']:g}</td><td>{html.escape(l['unit'])}</td><td class='n'>${l['typ']:,.0f}</td></tr>")
            h.append(f"<tr><td class='cost'>Step total</td><td></td><td></td><td class='n cost'>${c:,.0f}</td></tr>")
            h.append(f"<tr><td class='sub'>Running total</td><td></td><td></td><td class='n sub'>${run:,.0f}</td></tr></table>")
    h.append("<p class='sub'>Owner-builder drawings and build book: verify with the building official before construction. Hardware fasteners per the maker's schedule.</p></body></html>")
    with open(os.path.join(out, "index.html"), "w") as f:
        f.write("\n".join(h))
    print("wrote", os.path.join(out, "index.html"), "steps", len(STEPS), "total", round(total))
    unassigned = [l["item"] for li, l in enumerate(lines) if li not in used]
    if unassigned:
        print("into finishes by default:", unassigned)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "build-book")
