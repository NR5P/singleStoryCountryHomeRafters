# Single-Story Country Home: RAFTER STUDY

**Design study only.** [Other roof version on GitHub](https://github.com/NR5P/singleStoryCountryHome) (Truss design). These projects have separate revision histories. Private estimate outputs and website deployment tools stay local.

**This folder is a copy of `../singleStoryCountryHome` with the roof stick-framed instead of trussed** (owner's request, 2026-12-17).
Everything else (plan, foundation, walls, plumbing, wiring, HVAC) is the same design, adjusted where the roof change reaches it.
It is not on the website: don't run `make_public.sh` from here (it would overwrite the live truss version's pages).

What changed from the truss version:
- **Roof:** 2x10 rafters @ 16 in. on a 2x12 ridge board, 6/12, with 2x10 ceiling joists @ 16 in. as the rafter ties (SP No. 1 for
  the 20 ft joists over the master suite). LSTA18 ridge straps instead of collar ties. Tails ripped to 5-1/2 in. so the soffit and
  the front porch roof sit as before. The six east porch trusses stay (raised heel to match the rafters' plane).
- **Attic:** open the full length, no webs. About 7'-0" clear under the rafters at the ridge, 6 ft or more over a 4 ft wide aisle.
- **Great room:** a dropped, exposed 5-1/8 x 16-1/2 glulam beam (stained) across the great room at y 17'-8-1/2", about 7'-8-1/2"
  clear under it; its ends sit in pockets on built-up posts in the west (bedroom-wing) wall and the east wall.
- **Bearing walls:** the hall's north wall and the master suite's bath / closet wall now carry the ceiling joists (full-height
  studs, (2) 2x6 door headers). New girder **G2A** (4 piers) under the hall wall and the beam's west post; floor joists at 8 in. under
  the master suite wall.
- **Systems:** ducts and the return grille come up through framed openings in the ceiling joists; registers sit in the 16 in. joist
  bays; the vent stack jogs between rafters; the attic wiring was re-routed along the joists. All checks pass (0 clashes).
- Preview servers for this copy: walkthrough on port 8781, explorer on 8782 (`.claude/launch.json`).


3 bedrooms, 2 baths, 56' x 32' (1,792 sq ft heated) house over a crawl space (8 in. CMU stem wall under the outside walls, piers
and girders inside) with a simple gable roof stick-framed in 2x10 rafters (the porch on stock trusses),
an open storage attic, red R-panel siding and a metal R-panel roof. Front door and porch face south, bedrooms are west,
and the kitchen looks east onto a 12' x 32' porch under the main roof. Chosen plan: **Option C** (master bedroom on the south).

| Folder | What is in it |
|---|---|
| `plans/Option_C_Plan_Set.pdf` | **The whole set in one file (22 sheets):** G-0 cover and sheet index, A-0 site plan, A-1 floor plan (door schedule, framing dimensions), A-2 elevations, S-1 foundation plan, F-1 to F-5 foundation details, S-2 to S-7, P-1, P-2, E-1, E-2, E-3 (every circuit box by box, with heights), M-1 |
| `plans/mep/` | P-1 Plumbing Plan, P-2 Plumbing Schedule, E-1 Electrical Plan, E-2 Panel Schedule and Load, E-3 Circuit Runs, M-1 Heating and Cooling |
| `build-book/index.html` | Build book: 25 jobs in order (the wood stove and chimney last), what comes before each, the work, the checks, its parts (from the model) and its spend |
| `walkthrough/index.html` | First-person walkthrough on the lot, built on the Cozy Cabin's walkthrough: same lighting, sun study panel, metal ribs, yard, trees, drive and controls (arrow keys turn and walk). Needs internet for three.js. Serve: `python3 -m http.server 8771 --directory walkthrough` |
| `explorer/index.html` | Wiring, plumbing and duct explorer (the cabin's): click any wire, pipe, duct, outlet or fixture to trace it back to the panel, the water heater, the service or the septic tank, with animated flow. Serve: `python3 -m http.server 8772 --directory explorer` |
| `plans/` | G-0 Cover and Sheet Index, A-0 Site Plan, A-1 Floor Plan, A-2 Exterior Elevations; floor plan option studies (`Floor_Plan_Options.pdf`, overview PNG, each plan alone; not part of the set) |
| `plans/structure/` | S-1 Foundation Plan; F-1 Dig and Pier Plan, F-2 Stem Wall and Forms, F-3 Forms Plan and Block (sleeves table), F-4 Piers and Layout (end piers, corner pads), F-5 Site Prep and Order of Work (quantities); S-2 Floor Framing, S-3 Roof Framing, S-4 Building Sections, S-5 Schedules, S-6 Exterior Wall Framing, S-7 Connectors and Fastening |
| `plans/alternates/` | Superseded, not in the set: the owner's first study of the block stem wall (16 in. footing). The owner picked the stem wall; it is now S-1 and F-1 to F-5 (20 in. footing) |
| `3D-model/` | `OptionC_Structure.FCStd` (FreeCAD, every board its own named part, grouped; lumber schedule spreadsheet inside), `OptionC_Structure.step`, `lumber_schedule.csv`, `clash_report.txt`, `preview_*.png` renders |
| `cost-estimate/` | `Summary.md` (compared with the Cozy Cabin) and `Cost_Estimate_Option_C.csv` (every line) |
| `scripts/` | Generators; `structure.py` holds every structural size, load and check, `walls.py` the stud-by-stud wall layout, `mep.py` every pipe, duct, device, circuit and cable route, `model.py` the 3D model data, `check_clashes.py` the clash check |

## Regenerating

```bash
python3 -m venv .venv && .venv/bin/pip install matplotlib ezdxf pillow pypdf
.venv/bin/python scripts/make_options.py plans                    # A-1 floor plan + the option studies
.venv/bin/python scripts/make_structure.py plans/structure        # S-1 to S-5 and F-1 to F-5 (scripts/make_foundation.py)
.venv/bin/python scripts/make_elevations.py plans                 # A-2 and S-6
.venv/bin/python scripts/make_site.py plans                       # A-0 site plan
.venv/bin/python scripts/model.py 3D-model                        # model data + lumber schedule
HOUSE_OUT=$PWD/3D-model /Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd scripts/make_3d_freecad.py
HOUSE_OUT=$PWD/3D-model /Applications/FreeCAD.app/Contents/MacOS/FreeCAD scripts/style_freecad.py   # colours it; without this the file opens blank
HOUSE_OUT=$PWD/3D-model /Applications/FreeCAD.app/Contents/MacOS/FreeCAD scripts/foundation_view_freecad.py   # OptionC_Foundation.FCStd: the foundation alone, block by block
/Applications/Blender.app/Contents/MacOS/Blender -b -P scripts/render_model.py -- 3D-model           # preview pictures
.venv/bin/python scripts/make_mep.py plans/mep                     # P-, E-, M- sheets
.venv/bin/python scripts/make_connectors.py plans/structure         # S-7
.venv/bin/python scripts/make_foundation.py plans/structure       # F-1 to F-5 alone (make_structure.py draws them too)
.venv/bin/python scripts/make_cover.py plans                      # G-0 cover and sheet index (the list lives in make_plan_set.py)
.venv/bin/python scripts/make_plan_set.py                         # merge the 22 sheets
.venv/bin/python scripts/make_power_packet.py                     # power company packet: service request, A-0, E-2
.venv/bin/python scripts/check_clashes.py                         # every run against every board; writes 3D-model/clash_report.txt
.venv/bin/python scripts/check_electrical.py                      # receptacle spacing (210.52(A)/(C)), devices in door openings, alarm spacing
.venv/bin/python scripts/check_walk.py                            # you can walk from the front door into every room (walkthrough colliders)
.venv/bin/python scripts/make_explorer.py explorer
.venv/bin/python scripts/make_estimate.py cost-estimate
.venv/bin/python scripts/make_build_book.py build-book
.venv/bin/python scripts/make_walkthrough.py walkthrough
.venv/bin/python scripts/structure.py                             # prints loads, footing sizes and member checks
```

## In the 3D model

Stem wall footing (with its drain step and corner pads), CMU stem wall with its vents, crawl doors and sleeves, 2x8 PT sill and
anchor bolts; pier footings, piers, steel saddles; G2 / G3 girders ply by ply with the splice pattern; every joist, rim, block and subfloor
sheet; every stud, plate, header, sill and cripple in the exterior and interior walls; wall and gable sheathing sheet by
sheet; all 35 trusses with chords and webs; roof sheathing; fascia and rake ladders; both porches (beams, posts, girders,
joists, decking, steps); every drain, vent and water line, every duct, the air handler, heat pump and water heater, and
every electrical device and every cable route (home runs, attic chase with guard strips, drops), the service feeder, the
wood stove, hearth and Class A chimney, and every metal connector (H2.5A, H2.5AZ, H10A, A35, STC, DTC, ABU66Z, CBSQ66-SDS2, LCE4, LSTA36, 1212L, LSTA18, LSTA24, CS16, CMSTC16, LSSRZ,
LUC26Z, LedgerLOK) where it goes. Siding, roofing, windows and doors are in for looks and hidden in FreeCAD.

The clash check (`scripts/check_clashes.py`) tests every pipe, duct, cable and the chimney against every board and each other:
nothing passes through a girder, truss, header, beam or post, and every bored hole is within IRC R602.6 / R502.8 limits.
It lists the nail plates and plate straps needed (S-7).

## Status

Owner-builder set (Rev 5, 2026-12-15): verify with the building official before construction. Block stem wall under the outside walls;
the inside girders, piers, saddles and hardware are the Cozy Cabin's system.
