#!/usr/bin/env python3
"""
Run the whole capstone pipeline (all platforms).
    python scripts/run_all.py                 # everything whose tools are installed; missing optional tools are SKIPPED with a reason
    python scripts/run_all.py --install       # first pip-install missing Python packages (requirements.txt)
    python scripts/run_all.py --only 1,2,3    # selected stages
    python scripts/run_all.py --mc-runs 50    # smaller Monte Carlo
    python scripts/run_all.py --mesh-study    # also the CFD mesh-convergence study (+3 min)
    python scripts/run_all.py --check         # only report what is installed / missing
Stages: 1 propulsion | 2 CAD | 3 trajectory (+OpenRocket) | 4 CFD | 5 FEA | 6 avionics | 7 Monte Carlo | 8 extensions | 9 report | 10 gallery (pictures)
Tool locations are auto-detected (PATH + usual Windows/macOS/Linux install folders). Override with environment variables:
    FREECADCMD (FreeCADCmd.exe)  FREECAD_GUI (FreeCAD.exe)  SU2_CFD  PVBATCH  CCX_BIN  GMSH_BIN  OPENROCKET_JAR  JAVA
"""
import argparse, glob, importlib, os, re, shutil, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable
ENV_BASE = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")      # Windows: avoid cp1252 problems in the child scripts
IS_WIN = os.name == "nt"

# ------------------------------------------------------------------------------------------------ tool detection
def _glob_first(patterns):
    for pat in patterns:
        hits = sorted(glob.glob(pat))
        if hits: return hits[-1]                  # newest-looking version string last
    return None

def find_tool(env, names, patterns=()):
    v = os.environ.get(env)
    if v and Path(v).exists(): return v
    for n in names:
        p = shutil.which(n)
        if p: return p
    return _glob_first(patterns)

PF = [r"C:\Program Files", r"C:\Program Files (x86)", os.path.expandvars(r"%LOCALAPPDATA%\Programs"), str(Path.home())]
FREECADCMD = find_tool("FREECADCMD", ["freecadcmd", "FreeCADCmd", "FreeCADCmd.exe"],
                       [f"{p}/FreeCAD*/bin/FreeCADCmd.exe" for p in PF] + ["/Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd", "/usr/bin/freecadcmd"])
FREECAD_GUI = find_tool("FREECAD_GUI", ["freecad", "FreeCAD", "FreeCAD.exe"], [f"{p}/FreeCAD*/bin/FreeCAD.exe" for p in PF] + ["/Applications/FreeCAD.app/Contents/Resources/bin/freecad"])
SU2 = find_tool("SU2_CFD", ["SU2_CFD", "SU2_CFD.exe"], [f"{p}/SU2*/bin/SU2_CFD.exe" for p in PF] + [r"C:\SU2*\bin\SU2_CFD.exe", str(Path.home() / "SU2*/bin/SU2_CFD*")])
PVBATCH = find_tool("PVBATCH", ["pvbatch", "pvbatch.exe"], [f"{p}/ParaView*/bin/pvbatch.exe" for p in PF] + ["/Applications/ParaView*.app/Contents/bin/pvbatch", "/opt/ParaView*/bin/pvbatch"])
JAVA = find_tool("JAVA", ["java", "java.exe"], [f"{p}/Java/*/bin/java.exe" for p in PF] + [f"{p}/Eclipse Adoptium/*/bin/java.exe" for p in PF] + [f"{p}/OpenRocket*/runtime/bin/java.exe" for p in PF])
OR_JAR = find_tool("OPENROCKET_JAR", [], [f"{p}/OpenRocket*/*.jar" for p in PF] + [str(Path.home() / "Downloads/OpenRocket*.jar"), str(ROOT / "OpenRocket*.jar"), str(ROOT / "03_trajectory/openrocket/*.jar")])

# ------------------------------------------------------------------------------------------------ python packages
PKGS = [  # (import name, pip name, needed for, required-for-stage list)
    ("numpy", "numpy", "everything", [1, 2, 3, 4, 5, 6, 7, 8]), ("matplotlib", "matplotlib", "plots", [1, 3, 4, 5, 6, 7, 8, 9, 10]),
    ("scipy", "scipy", "RocketPy", [3]), ("yaml", "pyyaml", "Monte-Carlo config (optional: defaults used)", []),
    ("cea", "cea", "NASA CEA (stage 1; cached results used if missing)", []), ("rocketpy", "rocketpy", "6-DoF flight (stage 3b)", [3]),
    ("gmsh", "gmsh", "CFD meshing (stage 4)", [4]), ("meshio", "meshio", "CFD figures (stage 4/10)", []), ("PIL", "pillow", "GIFs / screenshot cropping", []),
    ("pytest", "pytest", "tests (stage 6)", []),
]
def have(mod):
    try: importlib.import_module(mod); return True
    except Exception: return False
def missing_pkgs(): return [p for p in PKGS if not have(p[0])]

def preflight(install):
    miss = missing_pkgs()
    if miss and install:
        print("Installing:", " ".join(p[1] for p in miss), flush=True)
        subprocess.run([PY, "-m", "pip", "install", *[p[1] for p in miss]])
        importlib.invalidate_caches(); miss = missing_pkgs()
    print("\nPython packages:")
    for mod, pip, why, _ in PKGS: print(f"  [{'OK' if have(mod) else '--'}] {mod:10s} {'' if have(mod) else '-> pip install ' + pip + '   (' + why + ')'}")
    print("External tools (all optional - stages are skipped if missing):")
    for name, val, hint in (("FreeCADCmd (stages 2, 5)", FREECADCMD, "set FREECADCMD=C:\\Program Files\\FreeCAD x.y\\bin\\FreeCADCmd.exe"), ("FreeCAD GUI (screenshots)", FREECAD_GUI, "set FREECAD_GUI"),
                            ("SU2_CFD (stage 4)", SU2, "set SU2_CFD"), ("pvbatch / ParaView (renders)", PVBATCH, "set PVBATCH"),
                            ("Java (OpenRocket)", JAVA, "install a JDK 17+"), ("OpenRocket jar", OR_JAR, "set OPENROCKET_JAR")):
        print(f"  [{'OK' if val else '--'}] {name:30s} {val or hint}")
    return miss

# ------------------------------------------------------------------------------------------------ running things
STATUS = []                       # (stage, status, note)
def run(cmd, label, env=None, must_make=None, cwd=ROOT, show=10):
    t0 = time.time(); e = dict(ENV_BASE); e.update(env or {})
    print(f"\n=== {label}\n    $ {' '.join(map(str, cmd))}", flush=True)
    r = subprocess.run([str(c) for c in cmd], cwd=cwd, env=e, capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = (r.stdout or "") + (r.stderr or "")
    ok = r.returncode == 0 and "Exception while processing" not in out and "Traceback" not in out
    if ok and must_make:
        for f in must_make:
            if not (ROOT / f).exists() or (ROOT / f).stat().st_mtime < t0 - 2: ok = False; out += f"\n[missing/stale output: {f}]"
    lines = [l for l in out.strip().splitlines() if "UCX" not in l and "Singular update" not in l]
    print("\n".join(lines[-show:] if ok else lines[-25:])); print(f"    -> {'OK' if ok else 'FAILED'} ({time.time()-t0:.0f} s)", flush=True)
    return ok, out

def stage_run(stage, label, cmd, **kw):
    ok, out = run(cmd, label, **kw)
    STATUS.append((stage, "OK" if ok else "FAILED", label))
    if not ok: finish(1)
    return out

def py(stage, script, *args, **kw):
    return stage_run(stage, script, [PY, str(ROOT / script), *args], **kw)

def skip(stage, why):
    print(f"\n--- SKIPPED: {why}"); STATUS.append((stage, "SKIPPED", why))

def finish(code=0):
    print("\n" + "=" * 78 + "\nSTATUS"); 
    for st, s, note in STATUS: print(f"  stage {str(st):>3s}  {s:8s} {note}")
    print("\nKey numbers: results/results.json | validation: docs/validation_log.md | report: docs/report/Capstone_Report.html | pictures: docs/GALLERY.md")
    sys.exit(code)

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", default="1,2,3,4,5,6,7,8,9,10"); ap.add_argument("--mc-runs", type=int, default=200); ap.add_argument("--mc-workers", type=int, default=1)
    ap.add_argument("--mesh-study", action="store_true"); ap.add_argument("--cfd-level", default="fine"); ap.add_argument("--install", action="store_true"); ap.add_argument("--check", action="store_true")
    a = ap.parse_args(); st = {int(x) for x in a.only.split(",")}
    miss = preflight(a.install)
    if a.check: sys.exit(0)
    hard = [p for p in miss if p[0] in ("numpy", "matplotlib")]
    if hard: print("\nCannot continue without:", ", ".join(p[1] for p in hard), "\n-> run:  python scripts/run_all.py --install   (or pip install -r requirements.txt)"); sys.exit(2)
    have_rp = have("rocketpy"); have_gmsh = have("gmsh")
    if 1 in st and st >= set(range(1, 10)):
        for f in (ROOT / "results" / "results.json", ROOT / "results" / "validation.json"): f.unlink(missing_ok=True)       # only a FULL run starts clean
    cad_env = {"ROCKET_OUT": str(ROOT / "02_cad")}; fea_env = {"ROCKET_OUT": str(ROOT / "05_fea")}

    if 1 in st:
        py(1, "01_propulsion/cea_run.py"); py(1, "01_propulsion/motor_sizing.py")
    if 2 in st:
        py(2, "scripts/sync_freecad_scripts.py")
        if FREECADCMD:
            stage_run(2, "FreeCAD: build CAD (headless)", [FREECADCMD, str(ROOT / "02_cad/build_rocket_cad.py")], env=cad_env,
                      must_make=["02_cad/mass_properties.json", "02_cad/step/SR1_Kestrel_assembly.step", "02_cad/freecad/SR1_Kestrel.FCStd"])
            py(2, "02_cad/validate_cad.py")
        else: skip(2, "FreeCAD CAD build (FreeCADCmd not found; set FREECADCMD, or paste 02_cad/build_rocket_cad.py in FreeCAD's console)")
        py(2, "02_cad/make_drawings.py")
    if 3 in st:
        py(3, "03_trajectory/trajectory_sim.py")
        if have_rp:
            py(3, "03_trajectory/rocketpy_sim.py")
            if JAVA and OR_JAR:
                stage_run(3, "OpenRocket (real engine)", [PY, str(ROOT / "03_trajectory/openrocket/run_openrocket.py")], env={"OPENROCKET_JAR": OR_JAR, "JAVA": JAVA}, show=4)
            else: skip("3d", "OpenRocket (need Java JDK + OpenRocket-23.09.jar; set OPENROCKET_JAR)")
            py(3, "03_trajectory/compare_ork_vs_rocketpy.py")
        else: skip("3b/3d", "RocketPy comparison, OpenRocket check (pip install rocketpy, or run with --install)")
    if 4 in st:
        if SU2 and have_gmsh:
            py(4, "04_cfd/run_sweep.py", "--level", a.cfd_level, "--iters", 2000, "--reuse", env={"SU2_CFD": SU2})
            if a.mesh_study: py(4, "04_cfd/run_sweep.py", "--mesh-study", "--iters", 2000, env={"SU2_CFD": SU2})
            py(4, "04_cfd/make_figures.py", "2.0")
            py(4, "03_trajectory/trajectory_sim.py", "--cd", "cfd")
            if have_rp: py(4, "03_trajectory/rocketpy_sim.py", "--cd", "cfd")
        else: skip(4, "CFD (needs SU2_CFD " + ("OK" if SU2 else "MISSING: set SU2_CFD") + " and the gmsh python package " + ("OK" if have_gmsh else "MISSING: pip install gmsh") + ")")
    if 5 in st:
        py(5, "scripts/sync_freecad_scripts.py")
        if FREECADCMD:
            stage_run(5, "FreeCAD FEM + CalculiX (headless)", [FREECADCMD, str(ROOT / "05_fea/fem_analysis_freecad.py")], env=fea_env, must_make=["05_fea/safety_factors.csv"])
            py(5, "05_fea/validate_fea.py")
        else: skip(5, "FEM (FreeCADCmd not found)")
        py(5, "05_fea/fin_flutter.py")
    if 6 in st:
        py(6, "06_avionics/run_avionics_in_loop.py", "--plot")
        if have("pytest"): stage_run(6, "pytest (avionics + core)", [PY, "-m", "pytest", "06_avionics/tests", "tests", "-q"], show=3)
        else: skip("6t", "pytest (pip install pytest)")
    if 7 in st:
        cfg = ROOT / "07_monte_carlo" / "mc_config.yaml"; cfg.write_text(re.sub(r"n_runs:\s*\d+", f"n_runs: {a.mc_runs}", cfg.read_text(encoding="utf-8")), encoding="utf-8")
        py(7, "07_monte_carlo/run_mc.py", "--reset", "--workers", a.mc_workers, show=6)
    if 8 in st:
        py(8, "08_extensions/orbital/orbit_analysis.py", show=4); py(8, "08_extensions/aircraft_openvsp/fin_aero_check.py", show=4)
    if 9 in st:
        py(9, "docs/report/build_report.py", show=3)
    if 10 in st:
        stage_run(10, "gallery (all pictures; real ParaView/FreeCAD shots when those tools exist)", [PY, str(ROOT / "scripts/make_gallery.py")],
                  env={k: v for k, v in (("PVBATCH", PVBATCH), ("FREECAD_GUI", FREECAD_GUI)) if v})
    finish(0)

if __name__ == "__main__":
    main()
