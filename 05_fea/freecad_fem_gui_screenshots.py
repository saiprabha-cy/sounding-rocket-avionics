# REAL FreeCAD FEM-workbench screenshots (stress / displacement fields from the CalculiX results).
# GUI console:  os.environ["ROCKET_OUT"]=r"PATH\05_fea"; exec(open(r"PATH\05_fea\freecad_fem_gui_screenshots.py").read())
# server:       ROCKET_GUI_BATCH=1 ROCKET_OUT=.../05_fea xvfb-run -a freecad 05_fea/freecad_fem_gui_screenshots.py
import os, time, traceback
import FreeCAD as App, FreeCADGui as Gui, ObjectsFem
from PySide import QtGui

OUT = os.environ.get("ROCKET_OUT", os.path.join(os.path.expanduser("~"), "SR1_FEA_output"))
os.makedirs(os.path.join(OUT, "screenshots"), exist_ok=True)
LOG = open(os.path.join(OUT, "screenshots", "gui_log.txt"), "w")
def P(*a): LOG.write(" ".join(map(str, a)) + "\n"); LOG.flush()
if not App.GuiUp: Gui.showMainWindow()
mw = Gui.getMainWindow(); mw.resize(1900, 1000)
def pump(n=30):
    for _ in range(n): QtGui.QApplication.processEvents(); time.sleep(0.04)

def autocrop(fn, pad=25):
    try:
        from PIL import Image, ImageChops
        im = Image.open(fn).convert("RGB"); W, H = im.size
        probe = im.copy(); probe.paste((255, 255, 255), (W - 230, 0, W, 230))
        box = ImageChops.difference(probe, Image.new("RGB", probe.size, (255, 255, 255))).getbbox()
        if box: im.crop((max(box[0] - pad, 0), max(box[1] - pad, 0), min(box[2] + pad, W), min(box[3] + pad, H))).save(fn)
    except Exception as e: P("autocrop skipped", e)

for case, field_tags in (("A_fin_limit_load", ("von Mises", "Displacement")), ("B_thrust_bulkhead", ("von Mises",)), ("C_verification_plate", ("von Mises",))):
    try:
        doc = App.openDocument(os.path.join(OUT, "freecad_fem", case + ".FCStd")); Gui.ActiveDocument = Gui.getDocument(doc.Name); pump(30)
        res = doc.getObject("CCX_Results")
        for o in list(doc.Objects):
            if o.TypeId == "Fem::FemPostPipeline": doc.removeObject(o.Name)
        for o in doc.Objects:
            if o.ViewObject: o.ViewObject.Visibility = False
        post = ObjectsFem.makePostVtkResult(doc, (res,)); doc.recompute(); pump(40)
        vo = post.ViewObject; vo.Visibility = True; vo.DisplayMode = "Surface"
        fields = vo.getEnumerationsOfProperty("Field"); P(case, "fields:", fields)
        view = Gui.ActiveDocument.ActiveView
        for tag in field_tags:
            name = next((f for f in fields if tag.lower() in f.lower()), None)
            if not name: P("no field for", tag); continue
            vo.Field = name; pump(20)
            view.viewIsometric(); view.fitAll(); pump(25)
            fn = os.path.join(OUT, "screenshots", "freecad_fem_%s_%s.png" % (case.split("_")[0], "vm" if "mises" in tag.lower() else "disp"))
            view.saveImage(fn, 1500, 900, "White"); autocrop(fn); P("saved", fn)
        App.closeDocument(doc.Name)
    except Exception:
        P(traceback.format_exc())
if os.environ.get("ROCKET_GUI_BATCH"): Gui.getMainWindow().close()
