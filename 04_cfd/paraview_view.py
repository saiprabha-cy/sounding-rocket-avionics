# ParaView helper.  In ParaView: View > Python Shell > "Run Script", or:  pvpython paraview_view.py
# Opens the SU2 volume solution (flow.vtu), colours by Mach and applies a "warp-free" 2-D view.
from paraview.simple import *
import os
case = os.environ.get("SU2_CASE", os.path.join(os.path.dirname(os.path.abspath(__file__)), "su2_cases", "euler_fine", "M2.00"))
src = XMLUnstructuredGridReader(FileName=[os.path.join(case, "flow.vtu")])
view = GetActiveViewOrCreate("RenderView")
disp = Show(src, view)
ColorBy(disp, ("POINTS", "Mach"))
disp.RescaleTransferFunctionToDataRange(True, False)
disp.SetScalarBarVisibility(view, True)
view.InteractionMode = "2D"
view.ResetCamera()
Render()
# to export a picture:  SaveScreenshot("mach.png", view, ImageResolution=[1600, 800])
