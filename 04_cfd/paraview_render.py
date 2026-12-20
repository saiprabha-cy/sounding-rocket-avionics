# ParaView batch renderer for the SU2 solutions (real ParaView images, no GUI needed).
#   pvbatch --force-offscreen-rendering 04_cfd/paraview_render.py          (Linux/macOS)
#   "C:\Program Files\ParaView 5.13\bin\pvbatch.exe" 04_cfd\paraview_render.py     (Windows)
# or inside the ParaView GUI: View > Python Shell > Run Script.   Output: 04_cfd/paraview/*.png
import os
from paraview.simple import *

HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
CASES = os.path.join(HERE, "su2_cases", "euler_fine")
OUT = os.path.join(HERE, "paraview"); os.makedirs(OUT, exist_ok=True)
L, R = 2.0, 0.05                                   # rocket length / radius (m)

def body_outline(view):
    """draw the rocket as a dark polygon on top of the field (ogive nose + cylinder)"""
    pts = []
    n = 60; Ln = 0.35; rho = (R * R + Ln * Ln) / (2 * R)
    for i in range(n + 1):
        x = Ln * i / n
        r_ = ((rho * rho - (Ln - x) ** 2) ** 0.5) + R - rho     # (note: 'from paraview.simple import *' shadows the builtin max)
        pts.append((x, r_ if r_ > 0.0 else 0.0, 0.001))
    pts.append((L, R, 0.001)); pts.append((L, 0.0, 0.001)); pts.append((0.0, 0.0, 0.001))
    src = ProgrammableSource(); src.OutputDataSetType = "vtkPolyData"
    src.Script = ("import vtk\nout=self.GetPolyDataOutput();pts=vtk.vtkPoints();poly=vtk.vtkPolygon()\n"
                  "P=%r\nfor i,p in enumerate(P):\n    pts.InsertNextPoint(*p);poly.GetPointIds().InsertNextId(i)\n"
                  "cells=vtk.vtkCellArray();cells.InsertNextCell(poly);out.SetPoints(pts);out.SetPolys(cells)\n" % (pts,))
    d = Show(src, view); d.ColorArrayName = [None, ""]; d.AmbientColor = d.DiffuseColor = [0.05, 0.05, 0.05]
    return src

def render(mach, field, fname, lut_name, rng=None, title=""):
    case = os.path.join(CASES, "M%.2f" % mach, "flow.vtu")
    if not os.path.exists(case):
        print("skip (no solution)", case); return
    src = XMLUnstructuredGridReader(FileName=[case]); src.UpdatePipeline()
    view = CreateRenderView(); view.ViewSize = [1600, 620]; view.OrientationAxesVisibility = 0
    view.Background = [1, 1, 1]; view.UseColorPaletteForBackground = 0
    d = Show(src, view); ColorBy(d, ("POINTS", field))
    lut = GetColorTransferFunction(field); lut.ApplyPreset(lut_name, True)
    if rng: lut.RescaleTransferFunction(rng[0], rng[1])
    else: d.RescaleTransferFunctionToDataRange(False, True)
    d.SetScalarBarVisibility(view, True)
    bar = GetScalarBar(lut, view); bar.Title = title or field; bar.ComponentTitle = ""; bar.TitleColor = bar.LabelColor = [0, 0, 0]
    bar.WindowLocation = "Any Location"; bar.Position = [0.93, 0.15]; bar.ScalarBarLength = 0.7
    body_outline(view)
    t = Text(Text="SR-1 Kestrel   SU2 Euler axisymmetric   M = %.1f" % mach); td = Show(t, view)
    td.Color = [0, 0, 0]; td.FontSize = 18; td.WindowLocation = "Upper Left Corner"
    view.InteractionMode = "2D"; view.CameraPosition = [1.05, 0.22, 8]; view.CameraFocalPoint = [1.05, 0.22, 0]; view.CameraParallelScale = 0.5
    Render(view); SaveScreenshot(os.path.join(OUT, fname), view, ImageResolution=[1600, 620])
    Delete(t); print("wrote", fname)

for m in (1.1, 1.3, 1.6, 2.0):
    render(m, "Mach", "paraview_mach_M%.1f.png" % m, "Turbo", (0.0, 2.3), "Mach number")
    render(m, "Pressure_Coefficient", "paraview_cp_M%.1f.png" % m, "Cool to Warm", (-0.08, 0.12), "Cp")

# close-up of the mesh at the nose
case = os.path.join(CASES, "M2.00", "flow.vtu")
if os.path.exists(case):
    src = XMLUnstructuredGridReader(FileName=[case]); view = CreateRenderView(); view.ViewSize = [1400, 700]; view.OrientationAxesVisibility = 0
    view.Background = [1, 1, 1]; view.UseColorPaletteForBackground = 0
    d = Show(src, view); d.SetRepresentationType("Surface With Edges"); ColorBy(d, ("POINTS", "Mach"))
    GetColorTransferFunction("Mach").ApplyPreset("Turbo", True); GetColorTransferFunction("Mach").RescaleTransferFunction(0, 2.3); d.EdgeColor = [0.2, 0.2, 0.2]
    d.SetScalarBarVisibility(view, False)
    view.InteractionMode = "2D"; view.CameraPosition = [0.25, 0.08, 8]; view.CameraFocalPoint = [0.25, 0.08, 0]; view.CameraParallelScale = 0.16
    Render(view); SaveScreenshot(os.path.join(OUT, "paraview_mesh_nose.png"), view, ImageResolution=[1400, 700]); print("wrote paraview_mesh_nose.png")
