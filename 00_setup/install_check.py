"""Stage 0 - checks every tool of the project and tells you exactly what is missing.   python 00_setup/install_check.py"""
import importlib, os, platform, shutil, subprocess, sys

def py(mod, pipname=None):
    try:
        m = importlib.import_module(mod); v = getattr(m, "__version__", "")
        return True, f"{v}"
    except Exception as e:
        return False, f"missing -> pip install {pipname or mod}  ({type(e).__name__}: {str(e)[:70]})"

def exe(names, env=None):
    cands = [os.environ.get(env)] if env and os.environ.get(env) else []
    for n in names:
        p = shutil.which(n)
        if p: cands.append(p)
    for c in cands:
        if c and os.path.exists(c): return True, c
    return False, "not found on PATH"

checks = [
    ("Python >= 3.9", (sys.version_info >= (3, 9), platform.python_version())),
    ("numpy", py("numpy")), ("scipy", py("scipy")), ("matplotlib", py("matplotlib")), ("pyyaml", py("yaml", "pyyaml")),
    ("pytest", py("pytest")), ("NASA CEA (pip install cea)", py("cea", "cea")),
    ("RocketPy", py("rocketpy")), ("gmsh (python API)", py("gmsh")), ("meshio", py("meshio")),
    ("SU2_CFD (needed for 04_cfd)", exe(["SU2_CFD", "SU2_CFD.exe"], "SU2_CFD")),
    ("FreeCAD cmd (needed for 02_cad, 05_fea headless)", exe(["freecadcmd", "FreeCADCmd", "FreeCADCmd.exe", "freecadcmd.exe"], "FREECADCMD")),
    ("CalculiX ccx (FreeCAD usually bundles it)", exe(["ccx", "ccx.exe", "ccx_static"], "CCX_BIN")),
    ("ParaView (optional)", exe(["paraview", "pvpython", "paraview.exe"])),
    ("GMAT (optional)", exe(["GMAT", "GmatConsole", "GMAT.exe"])),
    ("Java for OpenRocket (optional)", exe(["java", "java.exe"])),
]
width = max(len(c[0]) for c in checks)
bad = 0
for name, (ok, info) in checks:
    print(f"[{'OK ' if ok else '-- '}] {name:{width}s}  {info}")
    bad += 0 if ok else 1
print()
print("Everything marked '--' is optional EXCEPT: numpy, matplotlib, pytest, cea (stage 1) and rocketpy (stage 3).")
print("Pipeline degrades gracefully: scripts/run_all.py skips stages whose tools are missing and tells you which.")
