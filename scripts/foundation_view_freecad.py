"""Run inside the FreeCAD GUI after style_freecad.py: save a copy of the model with only the foundation showing (the footings,
piers, the stem wall block by block, its grout, sill, anchor bolts and hold-downs), isometric, then quit.

    HOUSE_OUT=<repo>/3D-model /Applications/FreeCAD.app/Contents/MacOS/FreeCAD scripts/foundation_view_freecad.py
writes 3D-model/OptionC_Foundation.FCStd
"""
import os

import FreeCAD as App
import FreeCADGui as Gui

OUT = os.environ["HOUSE_OUT"]
doc = App.openDocument(os.path.join(OUT, "OptionC_Structure.FCStd"))
SHOW = ("Foundation", "Hardware/Anchor bolts", "Hardware/Hold-downs")
for o in doc.Objects:
    if o.TypeId != "App::DocumentObjectGroup":
        continue
    path = o.Label
    p = o
    while p.getParentGroup():
        p = p.getParentGroup()
        path = p.Label + "/" + path
    keep = path.startswith(SHOW) or any(s_.startswith(path + "/") or s_ == path for s_ in SHOW)
    o.ViewObject.Visibility = keep
# parts directly in a kept group stay visible; everything in a hidden group goes with it
for o in doc.Objects:
    if o.TypeId == "App::DocumentObjectGroup":
        continue
    g = o.getParentGroup()
    vis = True
    while g:
        if not g.ViewObject.Visibility:
            vis = False
            break
        g = g.getParentGroup()
    o.ViewObject.Visibility = vis
v = Gui.ActiveDocument.ActiveView
v.viewIsometric()
v.fitAll()
doc.saveAs(os.path.join(OUT, "OptionC_Foundation.FCStd"))
App.closeDocument(doc.Name)
Gui.getMainWindow().close()
