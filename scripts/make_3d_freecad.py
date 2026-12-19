"""Build the Option C board-by-board model in FreeCAD from 3D-model/model.json (written by scripts/model.py).

    /Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd scripts/make_3d_freecad.py
(set HOUSE_OUT to change the folder; default <repo>/3D-model)

Every member is its own named solid, grouped by assembly (Foundation, Floor, Walls, Sheathing, Roof, Porches, Openings,
Envelope). Model units are mm (FreeCAD native); the data is in inches. The lumber schedule goes into a spreadsheet in
the file. Writes OptionC_Structure.FCStd and OptionC_Structure.step.
"""
import csv
import json
import os

import FreeCAD as App
import Part

HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in dir() else os.getcwd()
OUT = os.environ.get("HOUSE_OUT", os.path.join(os.path.dirname(HERE), "3D-model"))
S = 25.4
V = App.Vector


def shape_of(m):
    k = m["kind"]
    if k in ("box", "cutbox"):
        a, b = m["min"], m["max"]
        sh = Part.makeBox((b[0] - a[0]) * S, (b[1] - a[1]) * S, (b[2] - a[2]) * S, V(a[0] * S, a[1] * S, a[2] * S))
        if k == "cutbox":
            for h in m["holes"]:
                cut = Part.makeBox((h[3] - h[0]) * S, (h[4] - h[1]) * S, (h[5] - h[2]) * S, V(h[0] * S, h[1] * S, h[2] * S))
                sh = sh.cut(cut)
        return sh
    if k == "tube":
        a, b = V(*[c * S for c in m["p0"]]), V(*[c * S for c in m["p1"]])
        return Part.makeCylinder(m["r"] * S, (b - a).Length, a, b - a)
    if k == "cyl":
        x, y = m["c"]
        return Part.makeCylinder(m["r"] * S, (m["z1"] - m["z0"]) * S, V(x * S, y * S, m["z0"] * S))
    if k == "prism":
        if m["plane"] == "yz":
            pts = [V(m["a0"] * S, u * S, v * S) for u, v in m["pts"]]
            ext = V((m["a1"] - m["a0"]) * S, 0, 0)
        elif m["plane"] == "xy":
            pts = [V(u * S, v * S, m["a0"] * S) for u, v in m["pts"]]
            ext = V(0, 0, (m["a1"] - m["a0"]) * S)
        else:
            pts = [V(u * S, m["a0"] * S, v * S) for u, v in m["pts"]]
            ext = V(0, (m["a1"] - m["a0"]) * S, 0)
        face = Part.Face(Part.makePolygon(pts + [pts[0]]))
        return face.extrude(ext)
    raise ValueError(k)


def main():
    with open(os.path.join(OUT, "model.json")) as f:
        members = json.load(f)
    doc = App.newDocument("OptionC")
    groups = {}

    def group(path):
        if path in groups:
            return groups[path]
        parts = path.split("/")
        g = doc.addObject("App::DocumentObjectGroup", "G")
        g.Label = parts[-1]
        if len(parts) > 1:
            group("/".join(parts[:-1])).addObject(g)
        groups[path] = g
        return g

    objs = []
    bad = 0
    for i, m in enumerate(members):
        sh = shape_of(m)
        if not sh.isValid() or sh.Volume <= 0:
            bad += 1
            print("BAD SHAPE", m["name"], m["group"])
            continue
        o = doc.addObject("Part::Feature", "M%04d" % i)
        o.Shape = sh
        o.Label = "%s [%s]" % (m["name"], m["nom"])
        group(m["group"]).addObject(o)
        objs.append(o)
    # lumber schedule as a spreadsheet inside the file
    sched = os.path.join(OUT, "lumber_schedule.csv")
    if os.path.exists(sched):
        sh = doc.addObject("Spreadsheet::Sheet", "Lumber_Schedule")
        sh.Label = "Lumber Schedule (count-up)"
        with open(sched) as f:
            for r, row in enumerate(csv.reader(f)):
                for c, v in zip("ABC", row):
                    sh.set("%s%d" % (c, r + 1), str(v))
    doc.recompute()
    try:
        doc.UnitSystem = "Building US (ft-in, sqft, cft)"
    except Exception:
        pass
    fc = os.path.join(OUT, "OptionC_Structure.FCStd")
    doc.saveAs(fc)
    print("saved", fc, "objects", len(objs), "bad", bad)
    framing = [o for o in objs if not o.Label.startswith(("R-panel", "Glass", "Door panel", "Window", "Door "))]
    try:
        import Import
        Import.export(framing, os.path.join(OUT, "OptionC_Structure.step"))
        print("STEP via Import")
    except Exception as e:
        print("Import.export failed (%s); writing a compound STEP" % e)
        Part.makeCompound([o.Shape for o in framing]).exportStep(os.path.join(OUT, "OptionC_Structure.step"))
    # quick totals for the check
    vol = {}
    for o, m in zip(objs, [m for m in members]):
        pass
    print("done")


main()
