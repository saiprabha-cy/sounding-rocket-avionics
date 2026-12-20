# REAL FreeCAD GUI screenshots of the model. Run inside FreeCAD GUI console:  exec(open(r"PATH\02_cad\freecad_gui_screenshots.py").read())
# or on a server with a virtual display:  xvfb-run -a freecad 02_cad/freecad_gui_screenshots.py     (set ROCKET_OUT to the 02_cad folder)
import os, time
import FreeCAD as App, FreeCADGui as Gui
from PySide import QtGui

OUT = os.environ.get("ROCKET_OUT", os.path.join(os.path.expanduser("~"), "SR1_CAD_output"))
os.makedirs(os.path.join(OUT, "screenshots"), exist_ok=True)
if not App.GuiUp:
    Gui.showMainWindow()
path = os.path.join(OUT, "freecad", "SR1_Kestrel.FCStd")
doc = App.openDocument(path); Gui.ActiveDocument = Gui.getDocument(doc.Name)
COL = {"NoseCone": (0.78, 0.83, 0.88), "BodyTube": (0.62, 0.71, 0.80), "Bulkhead": (0.85, 0.64, 0.25), "MotorTube": (0.50, 0.56, 0.64),
       "CenteringRing": (0.69, 0.55, 0.34), "Fin": (0.23, 0.43, 0.65)}
for o in doc.Objects:
    vo = o.ViewObject
    if vo is None: continue
    vo.Visibility = not o.Name.startswith("OML"); vo.DisplayMode = "Flat Lines"
    for k, c in COL.items():
        if o.Name.startswith(k): vo.ShapeColor = c
mw = Gui.getMainWindow(); mw.resize(1900, 1000); mw.showMaximized()
view = Gui.ActiveDocument.ActiveView
def pump(n=25):
    for _ in range(n):
        QtGui.QApplication.processEvents(); time.sleep(0.04)
doc.recompute(); pump(40)
def autocrop(fn, pad=30):
    try:
        from PIL import Image, ImageChops
        im = Image.open(fn).convert("RGB"); W, H = im.size
        probe = im.copy(); probe.paste((255, 255, 255), (W - 230, 0, W, 230))      # ignore the navigation cube in the corner
        box = ImageChops.difference(probe, Image.new("RGB", probe.size, (255, 255, 255))).getbbox()
        if box: im.crop((max(box[0] - pad, 0), max(box[1] - pad, 0), min(box[2] + pad, W), min(box[3] + pad, H))).save(fn)
    except Exception as e:
        print("autocrop skipped:", e)

def shot(name, setup, w=1800, h=640, transparency=None):
    for o in doc.Objects:
        if o.Name.startswith(("NoseCone", "BodyTube")) and o.ViewObject: o.ViewObject.Transparency = transparency or 0
    setup(); pump(); view.fitAll(); pump()
    fn = os.path.join(OUT, "screenshots", name); view.saveImage(fn, w, h, "White"); autocrop(fn); print("saved", name)
shot("freecad_isometric.png", view.viewIsometric, 1500, 1100)
shot("freecad_xray.png", view.viewIsometric, 1500, 1100, transparency=80)         # see bulkheads / motor tube through the shell
# tail close-up: only the parts at the aft end (fins, centering rings, motor tube)
for o in doc.Objects:
    if o.ViewObject: o.ViewObject.Visibility = o.Name.startswith(("Fin", "CenteringRing", "MotorTube"))
shot("freecad_tail_closeup.png", view.viewIsometric, 1300, 1000)
for o in doc.Objects:                                                              # internal hardware only
    if o.ViewObject: o.ViewObject.Visibility = o.Name.startswith(("Bulkhead", "CenteringRing", "MotorTube"))
shot("freecad_internals.png", view.viewIsometric, 1500, 800)
if os.environ.get("ROCKET_GUI_BATCH"):
    Gui.getMainWindow().close()
