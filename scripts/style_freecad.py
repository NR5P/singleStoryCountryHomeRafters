"""Run inside the FreeCAD GUI: colour every part by material, hide the finish layers (siding, roofing, windows), set an
isometric view, save, quit.

    HOUSE_OUT=<repo>/3D-model /Applications/FreeCAD.app/Contents/MacOS/FreeCAD scripts/style_freecad.py
A document saved by the headless builder opens with nothing shown until this has run once.
"""
import json
import os

import FreeCAD as App
import FreeCADGui as Gui

OUT = os.environ["HOUSE_OUT"]
doc = App.openDocument(os.path.join(OUT, "OptionC_Structure.FCStd"))
with open(os.path.join(OUT, "model.json")) as f:
    members = json.load(f)

COL = {"concrete": (0.80, 0.80, 0.78), "steel": (0.45, 0.47, 0.50), "cmu": (0.60, 0.55, 0.48), "grout": (0.42, 0.43, 0.47), "drywall": (0.95, 0.95, 0.93), "pt": (0.55, 0.64, 0.42),
       "lumber": (0.93, 0.80, 0.52), "lvl": (0.90, 0.55, 0.20), "truss": (0.86, 0.70, 0.45), "foam": (0.70, 0.85, 0.95),
       "osb": (0.80, 0.70, 0.50), "plywood": (0.86, 0.76, 0.56), "decking": (0.62, 0.55, 0.40),
       "siding": (0.66, 0.26, 0.23), "roof": (0.36, 0.38, 0.40), "frame": (0.96, 0.96, 0.95), "glass": (0.70, 0.82, 0.90),
       "door": (0.92, 0.92, 0.90), "lattice": (0.74, 0.66, 0.50), "pvc": (0.93, 0.93, 0.90), "vent": (0.70, 0.55, 0.85),
       "cold": (0.15, 0.40, 0.95), "hot": (0.90, 0.15, 0.12), "duct": (0.70, 0.75, 0.80), "exhaust": (0.60, 0.60, 0.62),
       "equipment": (0.82, 0.84, 0.86), "device": (0.98, 0.85, 0.15), "wire": (1.0, 0.82, 0.10), "wire240": (1.0, 0.48, 0.10),
       "feeder": (0.10, 0.10, 0.10), "black": (0.15, 0.15, 0.16)}
HIDE = {"siding", "roof", "frame", "glass", "door"}

for o in doc.Objects:
    try:
        o.ViewObject.Visibility = True
    except Exception:
        pass
for i, m in enumerate(members):
    o = doc.getObject("M%04d" % i)
    if o is None:
        continue
    vo = o.ViewObject
    vo.ShapeColor = COL.get(m["mat"], (0.8, 0.8, 0.8))
    vo.LineColor = (0.25, 0.22, 0.18)
    if m["mat"] in HIDE:
        vo.Visibility = False
    if m["mat"] == "glass":
        vo.Transparency = 60
v = Gui.ActiveDocument.ActiveView
v.viewIsometric()
v.fitAll()
doc.save()

from PySide import QtCore  # noqa: E402
QtCore.QTimer.singleShot(1500, lambda: os._exit(0))
