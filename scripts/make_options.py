"""Draw every floor plan option.

    .venv/bin/python scripts/make_options.py plans
writes, in plans/:
    Floor_Plan_Options.pdf          overview page + one sheet per plan
    00_Overview.png                 all six side by side
    <id>_<name>.pdf / .png          each plan on its own 24 x 18 sheet (option studies)
    A-1_Floor_Plan.pdf / .png       the chosen plan (C) as the plan set's construction floor plan
"""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.backends.backend_pdf import PdfPages  # noqa: E402

import drafting as d  # noqa: E402
import options  # noqa: E402


def slug(p):
    return p.name.split(" - ")[0].replace(" ", "_") + "_" + p.name.split(" - ")[1].replace(" ", "_").replace(",", "")


def overview(plans):
    fig = plt.figure(figsize=(24, 18))
    S = 116.0                      # house inches per paper inch on the overview
    tw, th = 7.6, 7.9
    for i, p in enumerate(plans):
        col, row = i % 3, i // 3
        x_in = 0.5 + col * (tw + 0.15)
        y_in = 18 - 1.25 - (row + 1) * th - row * 0.1
        ax = fig.add_axes([x_in / 24, y_in / 18, tw / 24, th / 18])
        ex0, ey0, ex1, ey1 = p.extents()
        cx, cy = (ex0 + ex1) / 2, (ey0 + ey1) / 2 - 30
        ax.set_xlim(cx - tw * S / 2, cx + tw * S / 2)
        ax.set_ylim(cy - th * S / 2, cy + th * S / 2)
        ax.set_aspect("equal")
        ax.axis("off")
        r = d.render(ax, p, fs=0.56, lw=0.7, furniture=True, dims=False, tags=False)
        top = cy + th * S / 2 - 20
        r.text(cx - tw * S / 2 + 20, top, p.name.upper(), size=13, weight="bold", ha="left", va="top")
        span = f"{d.ft(p.D)} stock trusses"
        r.text(cx - tw * S / 2 + 20, top - 46, f"{p.heated:,.0f} sq ft   |   {d.ft(p.L)} x {d.ft(p.D)}   |   {span}",
               size=9.5, ha="left", va="top", c="#333")
        r.text(cx - tw * S / 2 + 20, top - 82, p.tagline.replace("\n", " "), size=8.2, ha="left", va="top",
               c="#555", style="italic")
        ax.add_patch(plt.Rectangle((cx - tw * S / 2 + 4, cy - th * S / 2 + 4), tw * S - 8, th * S - 8, fill=False,
                                   ec="#bbb", lw=0.8, zorder=0))
    fig.text(0.5 / 24, 1 - 0.55 / 18, "SINGLE-STORY COUNTRY HOME  -  FLOOR PLAN OPTIONS", fontsize=20,
             fontweight="bold", va="center", family="DejaVu Sans")
    fig.text(0.5 / 24, 1 - 0.95 / 18,
             "3 bedrooms, 2 baths, block stem wall and piers, stock trusses, storage attic.  North is up on every plan: "
             "front door and porch south, bedrooms west, kitchen east (Plan 1 excepted).  All at the same scale.",
             fontsize=10.5, va="center", family="DejaVu Sans", color="#333")
    # north arrow
    ax = fig.add_axes([22.6 / 24, 16.75 / 18, 0.8 / 24, 0.9 / 18])
    ax.set_xlim(-40, 40); ax.set_ylim(-40, 50); ax.axis("off"); ax.set_aspect("equal")
    d.north_arrow(d.R(ax, plans[0]), 0, 0, 1.1)
    return fig


A1_NOTES = [
    "Plan origin (0, 0) is the outside south-west corner of the exterior wall framing, the same origin as the S-, P-, "
    "E- and M- sheets. Exterior walls are dimensioned to the outside face of framing (sheathing and siding are outside "
    "it); interior walls to the centreline of their studs.",
    "Windows and doors are located to the centre of the rough opening from the plan origin: north and south walls from "
    "the west corner, east and west walls from the south corner (the same reference as S-5 and S-6). Interior doors: "
    "see the LOCATION column of the door schedule.",
    "Verify every rough opening with the window and door maker's data before framing. Exterior headers per S-5; stud "
    "layout per S-6.",
    "Exterior walls 2x6 @ 24 in.; interior walls 2x4, except the two 2x6 plumbing walls at x 6'-6\" and 14'-6\" "
    "(drains and vents). 9 ft walls, 8'-11\" ceilings.",
    "Roof: 2x10 rafters @ 16 in. with 2x10 ceiling joists (S-3, S-4). The hall's north wall and the master suite wall are bearing walls; the great room ceiling rests on the dropped glulam beam (dashed).",
    "Attic: open the full length (no webs), storage on raised decking. Pull-down attic stair (dashed) in a framed opening in the ceiling joists.",
    "The laundry is the utility room: side-by-side washer and dryer on the plumbing wall (3 ft aisle in front), the "
    "water heater (WH) at its north end, pan drained to daylight, and the air handler (AH) on its return stand in the "
    "north end beside the water heater. Over that end the ceiling drops to about 7'-6\" to carry the ducts; the return "
    "filter grille is in the hall ceiling (M-1).",
    "Wood stove on a non-combustible hearth pad in the living room's front corner, clearances per its listing; pipe "
    "straight out the front wall through an insulated thimble to the Class A chimney (S-3, A-2).",
    "Window D is tempered (in the shower, IRC R308.4.5). Bedroom egress windows: maker's net clear opening at least "
    "5.7 sq ft, 20 in. wide, 24 in. high, sill no more than 44 in. above the floor (R310).",
    "Room sizes are clear, finished face to finished face. Plumbing: P-1; electrical, smoke and CO alarms: E-1; "
    "heating and cooling: M-1.",
]

# keyed by the door's index in options.plan_C().doors
A1_DOOR_NOTES = {
    0: "Hall to master bedroom; privacy lock", 1: "Master bedroom to master bath; privacy lock",
    3: "Hall to bath 2; privacy lock", 4: "Hall to bedroom 2; privacy lock", 5: "Hall to bedroom 3; privacy lock",
    6: "Bedroom 2 to its closet", 7: "Hall to laundry; 2'-6\" so the washer and dryer fit through",
    8: "Bedroom 3 reach-in closet, two panels on an overhead track",
    9: "Hall to great room, cased, no door",
    11: "Exterior, front porch: insulated, deadbolt; egress door, 32 in. clear (R311.2)",
    12: "Exterior, east porch: insulated, tempered glass (R308.4.2)"}
# door marks moved off the crowded hall: {door index: (x, y)}
A1_TAGS = {0: (158, 216), 7: (198, 189), 3: (228, 189), 4: (300, 189), 5: (330, 189)}
A1_LABELS = {"LAUNDRY": dict(at=(236, 300), rot=90), "MASTER BATH": dict(at=(129, 305), stack=True),
             "WALK-IN CLOSET": dict(at=(42, 300), stack=True),
             "PANTRY": dict(at=(410, 357)), "LIVING": dict(at=(482, 118))}


def main(out):
    os.makedirs(out, exist_ok=True)
    plans = [f() for f in options.ALL]
    with PdfPages(os.path.join(out, "Floor_Plan_Options.pdf")) as pdf:
        fig = overview(plans)
        fig.savefig(os.path.join(out, "00_Overview.png"), dpi=90)
        pdf.savefig(fig)
        plt.close(fig)
        for p in plans:
            fig = d.sheet(p, sheet_id=f"FP-{p.key}")
            name = slug(p)
            fig.savefig(os.path.join(out, f"{name}.pdf"))
            fig.savefig(os.path.join(out, f"{name}.png"), dpi=100)
            pdf.savefig(fig)
            plt.close(fig)
            print(f"{p.name:40s} {p.heated:6.0f} sq ft  {d.ft(p.L)} x {d.ft(p.D)}")
    # the chosen plan as the plan set's floor plan sheet
    fig = d.sheet_a1(options.plan_C(), "A-1", notes=A1_NOTES, door_notes=A1_DOOR_NOTES, tag_at=A1_TAGS, label_at=A1_LABELS)
    fig.savefig(os.path.join(out, "A-1_Floor_Plan.pdf"))
    fig.savefig(os.path.join(out, "A-1_Floor_Plan.png"), dpi=100)
    plt.close(fig)
    print("A-1 Floor Plan")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "plans")
