"""Draw sheet G-0, the cover and sheet index of the Option C plan set.

    .venv/bin/python scripts/make_cover.py plans
writes plans/G-0_Cover_and_Sheet_Index.pdf and .png. The sheet index comes from make_plan_set.SHEETS and the design loads
from structure.py, so the cover stays in step with the set.
"""
import os
import sys
import textwrap

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

import drafting as d  # noqa: E402
import make_plan_set as PS  # noqa: E402
import make_structure as MS  # noqa: E402
import options  # noqa: E402
import structure as S  # noqa: E402

PICTURE = os.path.join(HERE, "..", "3D-model", "preview_4_finished_from_southwest.png")
BLANK = "_" * 34


def block(sh, x0, y, title, rows, widths, size=8.0, rowh=0.21):
    """a headed key/value table at paper (x0, y); returns the y under it"""
    sh.r.text(sh.X(x0), sh.Y(y), title, size=10.5, weight="bold", ha="left")
    return sh.table([], rows, x0=x0, y=y - 0.27, size=size, widths=widths, header=False, rowh=rowh) - 0.2


def wrap(s, n):
    return "\n".join(textwrap.wrap(s, n))


def main(out):
    os.makedirs(out, exist_ok=True)
    sh = MS.Sheet("G-0", "Cover and Sheet Index", scale=48.0, center=(0, 0), min_pt=7.0)
    r = sh.r
    p = options.plan_C()

    # ---- project title
    r.text(sh.X(0.9), sh.Y(16.85), "SINGLE-STORY COUNTRY HOME", size=30, weight="bold", ha="left")
    r.text(sh.X(0.9), sh.Y(16.3), "Owner-builder construction set  |  Option C plan", size=14, ha="left", c="#333")
    r.text(sh.X(0.9), sh.Y(15.92),
           f"3 bedrooms, 2 baths  |  {d.ft(p.L)} x {d.ft(p.D)} crawl space on a block stem wall  |  {p.heated:,.0f} sq ft heated  |  "
           f"{p.porch_area():,.0f} sq ft covered porches  |  6/12 rafters, open attic, metal roof and siding", size=10, ha="left", c="#333")
    r.line([(sh.X(0.9), sh.Y(15.7)), (sh.X(18.5), sh.Y(15.7))], c="#222", lw=1.0, z=2)

    # ---- left column: project, building data, code basis, design loads
    xl, wk, wv = 0.9, 2.05, 6.3
    y = block(sh, xl, 15.3, "PROJECT", [
        ("Project", "New single-family dwelling, one story, 3 bedrooms / 2 baths"),
        ("Owner-builder", BLANK + " (owner acts as the builder)"),
        ("Site", "Rural Central Texas, outside city limits"),
        ("Address", BLANK + BLANK),
        ("Parcel / legal description", BLANK + BLANK),
        ("Permit / septic authority", BLANK + BLANK),
    ], [wk, wv])
    y = block(sh, xl, y - 0.05, "BUILDING DATA", [
        ("Use and type", "One-family dwelling under the IRC; 1 story; wood frame (type V-B)"),
        ("Areas", f"{p.heated:,.0f} sq ft heated (outside of framing, {d.ft(p.L)} x {d.ft(p.D)}); porches {p.porch_area():,.0f} sq ft:\n"
                  "east 12' x 32' under the main roof, front 16' x 8' shed roof"),
        ("Foundation", f"8 in. CMU stem wall on a {S.STEM_FTG_W:.0f} x {S.STEM_FTG_T:.0f} in. continuous footing under the outside walls, 2x8 PT sill;\n"
                       "(3) 2x12 PT girders G2, G3 on concrete piers; crawl space (S-1, F-1 to F-5)"),
        ("Floor", f"2x8 joists @ 16 in., 3/4 in. T&G plywood; finished floor +{d.ft_in4(S.FF)} above the pad"),
        ("Walls", "2x6 @ 24 in., 9 ft, 7/16 in. OSB, house wrap, 1x4 PT girts, 26 ga R-panel siding"),
        ("Roof", f"2x10 rafters @ 16 in. on a 2x12 ridge, 2x10 ceiling joists, 6/12 (porch: 6 stock trusses); 26 ga R-panel; ridge +{d.ft_in4(S.RIDGE)}"),
        ("Great room", f"dropped, exposed {S.GR_BEAM['nom'].split(',')[0]}, {d.ft_in4(S.GR_BEAM_BOT - S.FF)} clear under it"),
        ("Heat and cooling", "Heat pump with an air handler in the laundry; wood stove (owner's) with a Class A chimney"),
        ("Water / sewage / power", "Service per A-0; on-site sewage facility (septic); 200 A electric service"),
    ], [wk, wv])
    y = block(sh, xl, y - 0.05, "CODE BASIS", [
        ("Building", "IRC 2021 (International Residential Code), prescriptive where a table applies;\nNDS 2018 for the beams outside the tables"),
        ("Energy", "IECC 2021, climate zone 2A: walls R-21, ceiling R-49, floor R-13,\nwindows U 0.30 / SHGC 0.23 (REScheck)"),
        ("Electrical", "NEC 2023 (NFPA 70)"),
        ("Septic", "TCEQ 30 TAC Chapter 285 (on-site sewage facilities)"),
        ("Local", "County / utility amendments and adopted editions govern: verify with the\nbuilding official before construction"),
    ], [wk, wv])
    snow = 5
    y = block(sh, xl, y - 0.05, "DESIGN LOADS (structure.py, S-5)", [
        ("Wind", "115 mph ultimate design wind speed, exposure C (open country)"),
        ("Seismic", "Seismic Design Category A"),
        ("Snow", f"{snow} psf ground snow (roof live load 20 psf governs)"),
        ("Roof", f"{S.ROOF:g} psf (15 dead + 20 live)"),
        ("Ceiling / attic", f"{S.CEIL:g} psf (10 dead + 20 limited attic storage); over the porch {S.CEIL_PORCH:g} psf"),
        ("Floor", f"{S.FLOOR:g} psf (15 dead + 40 live)"),
        ("Porch decks", f"{S.DECK:g} psf (10 dead + 40 live)"),
        ("Soil", f"{S.Q_ALLOW:,.0f} psf allowable (IRC Table R401.4.1 presumptive); footing bottoms {d.ft_in4(-S.STEM_FTG_BOT)} (wall)\nand {d.ft_in4(-S.FTG_BOT)} (piers) below grade on undisturbed soil (no frost depth)"),
        ("Materials", "Southern Pine No. 2 (2013+ values); LVL 2.0E; concrete 3,000 psi; #4 bars; 8 in. CMU, type S mortar"),
        ("Decay / termites", "Pressure-treated lumber within 12 in. of grade (R317); termite treatment (R318)"),
    ], [wk, wv])

    # ---- key plan (bottom left), 3/32" = 1'-0"
    kx, ky, kw, kh, ks = 0.9, 0.75, 8.4, 4.3, 128.0
    ex0, ey0, ex1, ey1 = p.extents()
    kax = sh.fig.add_axes([kx / 24, ky / 18, kw / 24, kh / 18])
    cx, cy = (ex0 + ex1) / 2 - 60, (ey0 + ey1) / 2 - 10
    kax.set_xlim(cx - kw * ks / 2, cx + kw * ks / 2)
    kax.set_ylim(cy - kh * ks / 2, cy + kh * ks / 2)
    kax.set_aspect("equal")
    kax.axis("off")
    kr = d.render(kax, p, fs=0.8, lw=0.6, furniture=False, dims=False, tags=False, min_pt=7.0)
    kr.min_pt = 7.0
    for t_ in list(kax.texts):            # a key plan: the main rooms only, no fixture or size text
        t_.remove()
    for (x_, y_, s_) in ((87, 120, "MASTER\nBEDROOM"), (125, 312, "MASTER\nBATH"), (312, 84, "BEDROOM 2"), (312, 255, "BEDROOM 3"),
                         (207, 120, "BATH 2"), (290, 189, "HALL"), (528, 200, "GREAT ROOM\nliving, kitchen, dining"),
                         (p.L + 72, 192, "EAST\nPORCH"), (540, -48, "FRONT PORCH")):
        kr.text(x_, y_, s_, size=7.5, weight="bold", c="#333")
    d.north_arrow(kr, cx - kw * ks / 2 + 70, cy + kh * ks / 2 - 110, 1.6)
    r.text(sh.X(kx), sh.Y(ky + kh + 0.15), "KEY PLAN  (3/32\" = 1'-0\"; build from A-1)", size=10.5, weight="bold", ha="left")

    # ---- right column: picture and sheet index
    xr = 10.2
    from PIL import Image
    im = Image.open(PICTURE)
    w_in = 8.3
    h_in = w_in * im.size[1] / im.size[0]
    top = 15.4
    ax = sh.fig.add_axes([xr / 24, (top - h_in) / 18, w_in / 24, h_in / 18])
    ax.imshow(im)
    ax.axis("off")
    r.text(sh.X(xr), sh.Y(top - h_in - 0.2), "From the south-west: front (south) porch and door, west gable; the east porch beyond. "
           "Rendered from the 3D model.", size=7.5, ha="left", c="#333")

    yi = top - h_in - 0.7
    r.text(sh.X(xr), sh.Y(yi), "SHEET INDEX", size=10.5, weight="bold", ha="left")
    rows = [(sid, title, f"{i + 1} of {len(PS.SHEETS)}") for i, (sid, title, _) in enumerate(PS.SHEETS)]
    yi = sh.table(["Sheet", "Title", "Sheet no."], rows, x0=xr, y=yi - 0.3, size=8.0, widths=[0.9, 3.6, 1.2], rowh=0.215)
    r.text(sh.X(xr), sh.Y(yi - 0.08), f"{len(PS.SHEETS)} sheets. The floor plan option studies (Floor_Plan_Options.pdf) are not part of this set.",
           size=7.5, ha="left", c="#333")

    # ---- title-block column: general notes, revisions
    sh.head("GENERAL NOTES")
    sh.notes([
        "Owner-builder set: verify every requirement with the\nbuilding official, the county and the utilities before\nconstruction; adopted editions and amendments govern.",
        "Written dimensions govern; do not scale. Plan\ndimensions are to the outside face of the exterior wall\nframing; the plan origin is the outside south-west\nframing corner.",
        "Openings are located by the centre of the rough\nopening from that corner: north and south walls from\nthe west corner, east and west walls from the south\ncorner (A-1, S-5, S-6).",
        f"Heights: datum 0 = the finished building pad; finished\nfloor +{d.ft_in4(S.FF)}. Set from the benchmark (A-0, S-1).",
        "Check dimensions and site conditions before starting\neach part of the work; settle any conflict between\nsheets before building it.",
        "Porch trusses, windows, connectors, roofing, the chimney\nand the stove are installed to their listings and the\nmaker's instructions. Keep the truss design drawings\nand bracing plan on site for the inspector.",
        "Septic: designed by a licensed designer / site\nevaluator and permitted under 30 TAC 285 before the\nhouse is staked (A-0 separations).",
        "Electrical, plumbing and mechanical work by licensed\ntrades, or by the owner where the jurisdiction allows;\ncall for every required inspection.",
        "Smoke and CO alarms per IRC R314 / R315 (E-1).",
    ], size=7.2)
    sh.head("REVISIONS")
    sh.table(["Rev", "Date", "Description"], [(PS.REVISION[0], PS.REVISION[1], wrap(PS.REVISION[2], 44))],
             widths=[0.45, 1.0, 3.0], size=7.2)

    sh.fig.savefig(os.path.join(out, "G-0_Cover_and_Sheet_Index.pdf"))
    sh.fig.savefig(os.path.join(out, "G-0_Cover_and_Sheet_Index.png"), dpi=100)
    plt.close(sh.fig)
    print("wrote G-0")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "plans"))
