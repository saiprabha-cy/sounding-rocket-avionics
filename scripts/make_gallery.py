#!/usr/bin/env python3
"""Collects/creates every output picture and writes docs/GALLERY.md.
Real tool output (FreeCAD GUI, FreeCAD FEM GUI, ParaView, OpenRocket, your own screenshots) is listed separately from plots that this project
generates with matplotlib from the computed data. Missing tools are skipped silently (the gallery just lists what exists)."""
import json, os, shutil, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable
ENV = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")

def sh(cmd, label, env=None):
    r = subprocess.run(cmd, cwd=ROOT, env=env or ENV, capture_output=True, text=True)
    print(f"  {'ok  ' if r.returncode == 0 else 'FAIL'} {label}")
    return r.returncode == 0

def tool(env, names, globs=()):
    if os.environ.get(env) and Path(os.environ[env]).exists(): return os.environ[env]
    for n in names:
        p = shutil.which(n)
        if p: return p
    for g in globs:
        base, pat = g
        for hit in sorted(Path(base).glob(pat)) if Path(base).exists() else []:
            return str(hit)
    return None

def make_all():
    print("Generating pictures:")
    sh([PY, "02_cad/make_cad_renders.py"], "CAD renders + rotation GIF (matplotlib)") if (ROOT / "02_cad/stl/parts").exists() else None
    sh([PY, "05_fea/make_fea_figures.py"], "FEA contour figures (matplotlib)") if (ROOT / "05_fea/results/A_fin_limit_load_nodes.csv").exists() else None
    sh([PY, "08_extensions/orbital/plot_transfer.py"], "orbit transfer plot")
    sh([PY, "08_extensions/aircraft_openvsp/make_vsp_xflr5_inputs.py"], "OpenVSP/XFLR5/AVL inputs + expected polar")
    sh([PY, "media/make_flight_animation.py"], "flight GIF") if (ROOT / "06_avionics/outputs/avionics_nominal_log.csv").exists() else None
    if (ROOT / "04_cfd/su2_cases/euler_fine/M2.00/flow.vtu").exists():
        sh([PY, "04_cfd/make_figures.py", "2.0"], "CFD flow-field figure (matplotlib)")
        pvb = tool("PVBATCH", ["pvbatch", "pvbatch.exe"], [(r"C:\Program Files", "ParaView*/bin/pvbatch.exe"), ("/opt", "ParaView*/bin/pvbatch"), ("/Applications", "ParaView*.app/Contents/bin/pvbatch")])
        if pvb: sh([pvb, "--force-offscreen-rendering", "04_cfd/paraview_render.py"], "ParaView renders (REAL ParaView)")
        else: print("  --   ParaView not found (set PVBATCH=...): skipping real ParaView renders; the shipped ones stay")
    fc = tool("FREECAD_GUI", ["freecad", "FreeCAD", "FreeCAD.exe"], [(r"C:\Program Files", "FreeCAD*/bin/FreeCAD.exe")])
    if fc and (ROOT / "02_cad/freecad/SR1_Kestrel.FCStd").exists():
        e = dict(ENV, ROCKET_GUI_BATCH="1", ROCKET_OUT=str(ROOT / "02_cad"))
        xv = [shutil.which("xvfb-run"), "-a", "-s", "-screen 0 1920x1080x24"] if (sys.platform.startswith("linux") and not os.environ.get("DISPLAY") and shutil.which("xvfb-run")) else []
        sh(xv + [fc, str(ROOT / "02_cad/freecad_gui_screenshots.py")], "FreeCAD GUI screenshots (REAL FreeCAD)", e)
        if (ROOT / "05_fea/freecad_fem").exists():
            e["ROCKET_OUT"] = str(ROOT / "05_fea")
            sh(xv + [fc, str(ROOT / "05_fea/freecad_fem_gui_screenshots.py")], "FreeCAD FEM GUI screenshots (REAL FreeCAD FEM)", e)
    # CFD Mach-sweep GIF from the ParaView frames
    try:
        from PIL import Image
        frames = [ROOT / "04_cfd/paraview" / f"paraview_mach_M{m}.png" for m in ("1.1", "1.3", "1.6", "2.0")]
        if all(f.exists() for f in frames):
            ims = [Image.open(f).convert("RGB").resize((1000, 388)) for f in frames]
            ims[0].save(ROOT / "04_cfd/paraview/paraview_mach_sweep.gif", save_all=True, append_images=ims[1:], duration=900, loop=0); print("  ok   ParaView Mach-sweep GIF")
    except Exception as ex: print("  --   GIF skipped:", ex)

REAL = [
 ("FreeCAD (real GUI) - model, 12 parts", ["02_cad/screenshots/freecad_isometric.png", "02_cad/screenshots/freecad_xray.png", "02_cad/screenshots/freecad_tail_closeup.png", "02_cad/screenshots/freecad_internals.png"]),
 ("FreeCAD FEM workbench (real GUI) - CalculiX results", ["05_fea/screenshots/freecad_fem_A_vm.png", "05_fea/screenshots/freecad_fem_A_disp.png", "05_fea/screenshots/freecad_fem_B_vm.png", "05_fea/screenshots/freecad_fem_C_vm.png"]),
 ("ParaView (real) - SU2 solutions", ["04_cfd/paraview/paraview_mach_M1.1.png", "04_cfd/paraview/paraview_mach_M1.3.png", "04_cfd/paraview/paraview_mach_M1.6.png", "04_cfd/paraview/paraview_mach_M2.0.png", "04_cfd/paraview/paraview_cp_M2.0.png", "04_cfd/paraview/paraview_mesh_nose.png", "04_cfd/paraview/paraview_mach_sweep.gif"]),
 ("OpenRocket 23.09 (real engine, its own plot code)", ["03_trajectory/openrocket/images/openrocket_plot_vertical.png", "03_trajectory/openrocket/images/openrocket_plot_stability.png", "03_trajectory/openrocket/images/openrocket_plot_total.png", "03_trajectory/openrocket/images/openrocket_design_side.png"]),
 ("Screenshots from the author's Windows PC (real tools)", ["docs/images/user_screenshots/freecad_model_windows.png", "docs/images/user_screenshots/freecad_fem_fin_windows.png", "docs/images/user_screenshots/gmat_hohmann_windows.png"]),
]
GEN = [
 ("Propulsion (NASA CEA data, matplotlib)", ["01_propulsion/cea/cea_isp_vs_al.png", "01_propulsion/motor_curves.png"]),
 ("CAD renders (own projection of the STL files)", ["02_cad/drawings/SR1_general_arrangement.png", "02_cad/renders/cad_side.png", "02_cad/renders/cad_cutaway.png", "02_cad/renders/cad_iso.png", "02_cad/renders/cad_exploded.png", "02_cad/renders/cad_rotation.gif"]),
 ("Trajectory", ["03_trajectory/outputs/compare_trajectories.png"]),
 ("CFD (matplotlib)", ["04_cfd/flowfield_M2.0.png", "04_cfd/cd_vs_mach.png"]),
 ("FEA (matplotlib from CalculiX nodal data)", ["05_fea/figures/fea_fin.png", "05_fea/figures/fea_bulkhead.png", "05_fea/figures/fea_verification.png"]),
 ("Avionics / Monte Carlo", ["06_avionics/outputs/avionics_nominal.png", "07_monte_carlo/plots/mc_overview.png", "media/figures_for_linkedin/flight_animation.gif"]),
 ("Extensions", ["08_extensions/orbital/delta_v_budget.png", "08_extensions/orbital/hohmann_transfer.png", "08_extensions/aircraft_openvsp/vsp_xflr5_inputs/fin_expected_polar_and_planform.png"]),
]

def write_md():
    L = ["# Gallery of outputs\n", "Section A is **real output of the actual tools**. Section B are plots/renders produced by this project's Python scripts from the computed data (not tool screenshots).\n"]
    for title_, sec in (("A. Real tool output", REAL), ("B. Generated from the project data", GEN)):
        L.append(f"\n## {title_}\n")
        for name, files in sec:
            have = [f for f in files if (ROOT / f).exists()]
            if not have: continue
            L.append(f"\n### {name}\n")
            for f in have: L.append(f"![{Path(f).stem}](../{f})\n")
    (ROOT / "docs" / "GALLERY.md").write_text("\n".join(L), encoding="utf-8"); print("wrote docs/GALLERY.md")

if __name__ == "__main__":
    if "--no-generate" not in sys.argv: make_all()
    write_md()
