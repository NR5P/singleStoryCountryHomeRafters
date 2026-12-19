"""The Option C plan set: the sheet list (used by every title block for "sheet N of M", by the cover sheet's index and by
scripts/make_public.sh) and the merge into plans/Option_C_Plan_Set.pdf (run after the sheet scripts).

    .venv/bin/python scripts/make_plan_set.py              merge the sheets
    .venv/bin/python scripts/make_plan_set.py --list       print "path:public-name" per sheet (for make_public.sh)
"""
import os
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "plans")
DATE = "2026-12-17"          # the one issue date on every sheet
REVISION = ("R1", DATE, "RAFTER STUDY: the roof stick-framed with 2x10 rafters @ 16 in. on a 2x12 ridge board and 2x10 ceiling joists (the rafter ties) in place of the stock trusses, for an open attic with no webs; a dropped, exposed 5-1/8 x 16-1/2 glulam beam across the great room on posts in the walls; the hall north wall and the master suite wall made bearing; girder G2A and its piers; porch trusses raised-heel; ceiling openings framed for the ducts, return grille and attic stair (earlier, rev 6: Both porches open to their framing (no ceilings, stained, rated plywood decks), attic closure at the east wall, ridge vent over the house only; front porch ledger screws on the studs, beam fillers and caps, end rafters; porch beam-end straps; anchor bolts clear of the hold-down rods; porch lights on blocks in UF-B; review fixes (earlier, rev 5: Plan-check fixes (cover, A-1 with door schedule, dimensions, chimney detail); building pad and datum; trench drains and sewer sleeve; box-to-box wiring with E-3, lighting split onto circuits 17/20/21; 2-1/2 ton HVAC with return paths; attic stair and water heater moved; kitchen island, pantry shelving; block stem wall under the outside walls (girders G1 / G4 and their piers removed), foundation sheets F-1 to F-5))")

# (sheet id, title, file under plans/ without extension), in set order
SHEETS = [
    ("G-0", "Cover and Sheet Index", "G-0_Cover_and_Sheet_Index"),
    ("A-0", "Site Plan", "A-0_Site_Plan"),
    ("A-1", "Floor Plan", "A-1_Floor_Plan"),
    ("A-2", "Exterior Elevations", "A-2_Exterior_Elevations"),
    ("S-1", "Foundation Plan", "structure/S-1_Foundation_Plan"),
    ("F-1", "Dig and Pier Plan", "structure/F-1_Dig_and_Pier_Plan"),
    ("F-2", "Stem Wall and Forms", "structure/F-2_Stem_Wall_and_Forms"),
    ("F-3", "Forms Plan and Block", "structure/F-3_Forms_Plan_and_Block"),
    ("F-4", "Piers and Layout", "structure/F-4_Piers_and_Layout"),
    ("F-5", "Site Prep and Order of Work", "structure/F-5_Site_Prep_and_Order_of_Work"),
    ("S-2", "Floor Framing Plan", "structure/S-2_Floor_Framing_Plan"),
    ("S-3", "Roof Framing Plan", "structure/S-3_Roof_Framing_Plan"),
    ("S-4", "Building Sections", "structure/S-4_Building_Sections"),
    ("S-5", "Structural Schedules", "structure/S-5_Structural_Schedules"),
    ("S-6", "Exterior Wall Framing", "structure/S-6_Exterior_Wall_Framing"),
    ("S-7", "Connectors and Fastening", "structure/S-7_Connectors_and_Fastening"),
    ("P-1", "Plumbing Plan", "mep/P-1_Plumbing_Plan"),
    ("P-2", "Plumbing Schedule", "mep/P-2_Plumbing_Schedule"),
    ("E-1", "Electrical Plan", "mep/E-1_Electrical_Plan"),
    ("E-2", "Panel Schedule and Load", "mep/E-2_Panel_Schedule_and_Load"),
    ("E-3", "Circuit Runs", "mep/E-3_Circuit_Runs"),
    ("M-1", "Heating and Cooling", "mep/M-1_Heating_and_Cooling"),
]


def sheet_number(sheet_id):
    """'sheet N of M' for a sheet id, or '' for a sheet that is not in the set (option studies)"""
    ids = [s[0] for s in SHEETS]
    return f"sheet {ids.index(sheet_id) + 1} of {len(ids)}" if sheet_id in ids else ""


def main():
    if "--list" in sys.argv:
        for _, _, f in SHEETS:
            print(f"{f}:{os.path.basename(f)}")
        return
    from pypdf import PdfWriter
    w = PdfWriter()
    for _, _, f in SHEETS:
        w.append(os.path.join(ROOT, f + ".pdf"))
    out = os.path.join(ROOT, "Option_C_Plan_Set.pdf")
    with open(out, "wb") as fh:
        w.write(fh)
    print("wrote", out, len(SHEETS), "sheets")


if __name__ == "__main__":
    main()
