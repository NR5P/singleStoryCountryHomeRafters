"""Power company packet: what the electric utility (or co-op) usually asks for when you apply for a new service.
Not the plan set: a one-page service request and load summary (from mep.py), then the site plan (A-0) and the panel
schedule and load calculation (E-2). Writes plans/mep/Power_Company_Service_Request.pdf

    .venv/bin/python scripts/make_power_packet.py
"""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from pypdf import PdfReader, PdfWriter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mep as E          # noqa: E402
import structure as S    # noqa: E402

ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "plans", "mep", "Power_Company_Service_Request.pdf")


def ft_in(v):
    f, i = divmod(round(v), 12)
    return f"{f}'-{i}\""


def page1(path):
    E.build()
    lc = E.load_calc()
    big = [c for c in E.CIRCUITS if c["va"] >= 3000]
    meter_h = E.METER["z"]                      # grade at the north wall = datum 0
    fig = plt.figure(figsize=(8.5, 11))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.axis("off")
    y = [0.955]

    def t(s, size=9.5, weight="normal", dy=0.022, x=0.08, c="#111"):
        ax.text(x, y[0], s, size=size, weight=weight, va="top", ha="left", color=c, family="DejaVu Sans")
        y[0] -= dy

    t("New electric service request: summary for the utility", 15, "bold", 0.04)
    t("Single-story house, 56' x 32' (1,792 sq ft), with covered porches. Bring this page, the site plan (A-0, page 2) and the", 9)
    t("panel schedule and load calculation (E-2, page 3). The utility, not this page, sets the final meter spot and route.", 9, dy=0.035)

    t("To fill in", 11, "bold", 0.026)
    for s in ["Service address / 911 address: ______________________________________________",
              "Owner name and phone: ______________________________________________________",
              "Nearest pole or pad-mount transformer number (tag on the pole): _______________",
              "Existing account on the lot (the kept house), if any: ___________________________",
              "Permit number (county / city): _______________________   Wanted on date: ___________"]:
        t(s, 9.5, dy=0.026)
    y[0] -= 0.01

    t("Service wanted", 11, "bold", 0.026)
    for s in ["200 A, 120/240 V, single phase, 3-wire (new, permanent residential service)",
              "Underground service lateral from the utility's pole or transformer (overhead is possible if the utility prefers: ask)",
              f"Meter: 200 A meter-main (meter socket + 200 A main breaker in one listed enclosure, from the utility's approved list),",
              f"    on the north wall, {ft_in(E.METER['x'])} from the west corner, centre about {ft_in(meter_h)} above finished grade",
              "    (set to the utility's height range), clear and reachable for the meter reader, not behind a fence or gate.",
              "From the meter-main into the house: 4/0 Al XHHW-2, 4 wire, in 2-1/2 in. Schedule 80 PVC to a 200 A, 40-space panel",
              "    inside (owner side: built to the NEC and inspected)."]:
        t(s, 9.2, dy=0.022)
    y[0] -= 0.01

    t("Load (NEC 220.82 optional method)", 11, "bold", 0.026)
    t(f"Calculated load: {lc['total']:,.0f} VA = {lc['amps']:.0f} A at 240 V  (fits a 200 A service with room for later loads)", 9.5, "bold")
    t(f"General lighting and receptacles {lc['general']:,.0f} VA; fixed appliances {lc['appliances']:,.0f} VA; heating / cooling {lc['hvac']:,.0f} VA", 9.2)
    t("Large loads:", 9.5, dy=0.02)
    for c in sorted(big, key=lambda c: -c["va"]):
        t(f"    {c['name']}: {c['va']:,} W, {c['amps']} A {c['poles']}-pole", 9.0, dy=0.019)
    t("    Heat pump: 2-1/2 ton, inverter compressor (low starting current; give the utility the nameplate LRA / MCA when bought)", 9.0, dy=0.019)
    t("    No electric-vehicle charger, well pump, shop or pool is planned now (tell the utility if that changes).", 9.0, dy=0.028)

    t("Ask the utility", 11, "bold", 0.026)
    for s in ["1. Where they want the meter (wall, side of the house) and the route from their pole or transformer: then fix A-0.",
              "2. Who digs and who supplies the conduit for the lateral, its size and depth, and the sweeps at each end.",
              "3. Their meter-socket / meter-main approved list, mounting height, and clearances (gas, windows, A/C unit, doors).",
              "4. Fees: line extension, transformer, deposit; how long from application to power.",
              "5. Temporary power for building (a temp pole): what they need and where it can stand.",
              "6. What release they need before they set the meter (usually the county or city electrical inspection; in areas",
              "    without inspection, ask what form they need)."]:
        t(s, 9.2, dy=0.021)
    y[0] -= 0.01
    t("Why ask first: the utility owns everything up to the meter and decides where it goes. Settling the meter spot and the", 8.6, c="#444", dy=0.018)
    t("lateral route before the walls go up keeps the service tidy: one meter-main on the wall, one buried conduit, nothing", 8.6, c="#444", dy=0.018)
    t("strung across the yard or patched on later.", 8.6, c="#444", dy=0.018)
    ax.text(0.92, 0.03, "Option C  |  power company packet, page 1 of 3", size=7.5, ha="right", color="#666")
    with PdfPages(path) as pdf:
        pdf.savefig(fig)
    plt.close(fig)


def main():
    tmp = OUT + ".p1.pdf"
    page1(tmp)
    w = PdfWriter()
    for p in [tmp, os.path.join(ROOT, "plans", "A-0_Site_Plan.pdf"), os.path.join(ROOT, "plans", "mep", "E-2_Panel_Schedule_and_Load.pdf")]:
        for pg in PdfReader(p).pages:
            w.add_page(pg)
    with open(OUT, "wb") as f:
        w.write(f)
    os.remove(tmp)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
