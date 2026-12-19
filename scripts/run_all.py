#!/usr/bin/env python3
"""
Run the whole capstone pipeline in the right order.  Stages whose tools are missing are SKIPPED with a message (not a crash).
    python scripts/run_all.py                    # everything available
    python scripts/run_all.py --only 1,2,3       # selected stages (numbers below)
    python scripts/run_all.py --mc-runs 50       # smaller Monte Carlo
    python scripts/run_all.py --mesh-study       # also run the CFD mesh-convergence study (+ ~3 min)
Stages: 1 propulsion | 2 CAD | 3 trajectory (+OpenRocket) | 4 CFD | 5 FEA | 6 avionics | 7 Monte Carlo | 8 extensions | 9 report
Environment overrides: FREECADCMD, SU2_CFD, CCX_BIN, GMSH_BIN, OPENROCKET_JAR, ROCKET_PY (python for gmsh/pip packages)
"""
import argparse, os, shutil, subprocess, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable

def which(env, names):
    if os.environ.get(env) and Path(os.environ[env]).exists(): return os.environ[env]
    for n in names:
        p = shutil.which(n)
        if p: return p
    return None

FREECAD = which("FREECADCMD", ["freecadcmd", "FreeCADCmd", "FreeCADCmd.exe", "freecadcmd.exe"])
SU2 = which("SU2_CFD", ["SU2_CFD", "SU2_CFD.exe"])

def run(cmd, label, env=None, must_make=None, cwd=ROOT):
    t0 = time.time(); e = dict(os.environ); e.update(env or {})
    print(f"\n=== {label}\n    $ {' '.join(map(str, cmd))}", flush=True)
    r = subprocess.run(cmd, cwd=cwd, env=e, capture_output=True, text=True)
    out = (r.stdout or "") + (r.stderr or "")
    tail = "\n".join(l for l in out.strip().splitlines()[-12:] if "UCX" not in l)
    ok = r.returncode == 0 and "Exception while processing" not in out and "Traceback" not in out
    if ok and must_make:
        for f in must_make:
            if not (ROOT / f).exists() or (ROOT / f).stat().st_mtime < t0 - 1: ok = False; tail += f"\n[missing/stale output: {f}]"
    print(tail); print(f"    -> {'OK' if ok else 'FAILED'} ({time.time()-t0:.0f} s)")
    if not ok: raise SystemExit(f"stage failed: {label}")
    return out

def py(script, *args, **kw):
    return run([PY, str(ROOT / script), *map(str, args)], script, **kw)

def freecad(script, outdir, label, expect):
    return run([FREECAD, str(ROOT / script)], label, env={"ROCKET_OUT": str(ROOT / outdir)}, must_make=expect)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--only", default="1,2,3,4,5,6,7,8,9"); ap.add_argument("--mc-runs", type=int, default=200)
    ap.add_argument("--mc-workers", type=int, default=1); ap.add_argument("--mesh-study", action="store_true"); ap.add_argument("--cfd-level", default="fine")
    a = ap.parse_args(); st = {int(x) for x in a.only.split(",")}
    skipped = []
    if 1 in st:
        if st >= set(range(1, 10)):          # only a FULL run starts from a clean slate (partial runs keep other stages' results)
            for f in (ROOT / 'results' / 'results.json', ROOT / 'results' / 'validation.json'): f.unlink(missing_ok=True)
        py("01_propulsion/cea_run.py"); py("01_propulsion/motor_sizing.py")
    if 2 in st:
        py("scripts/sync_freecad_scripts.py")
        if FREECAD:
            freecad("02_cad/build_rocket_cad.py", "02_cad", "FreeCAD: build CAD (headless)", ["02_cad/mass_properties.json", "02_cad/step/SR1_Kestrel_assembly.step", "02_cad/freecad/SR1_Kestrel.FCStd"])
            py("02_cad/validate_cad.py")
        else: skipped.append("2 CAD (FreeCAD not found: set FREECADCMD or run 02_cad/build_rocket_cad.py inside FreeCAD)")
        py("02_cad/make_drawings.py")
    if 3 in st:
        py("03_trajectory/trajectory_sim.py"); py("03_trajectory/rocketpy_sim.py")
        r = subprocess.run([PY, str(ROOT / "03_trajectory/openrocket/run_openrocket.py")], cwd=ROOT, capture_output=True, text=True)
        print("\n=== OpenRocket\n" + "\n".join(r.stdout.strip().splitlines()[-6:]))
        if r.returncode == 2: skipped.append("3d OpenRocket (java / OPENROCKET_JAR missing)")
        elif r.returncode != 0: print(r.stderr[-800:]); raise SystemExit("OpenRocket stage failed")
        py("03_trajectory/compare_ork_vs_rocketpy.py")
    if 4 in st:
        if SU2:
            py("04_cfd/run_sweep.py", "--level", a.cfd_level, "--iters", 2000, "--reuse", env={"SU2_CFD": SU2})
            if a.mesh_study: py("04_cfd/run_sweep.py", "--mesh-study", "--iters", 2000, env={"SU2_CFD": SU2})
            py("04_cfd/make_figures.py", 2.0)
            py("03_trajectory/trajectory_sim.py", "--cd", "cfd"); py("03_trajectory/rocketpy_sim.py", "--cd", "cfd")
        else: skipped.append("4 CFD (SU2_CFD not found: set SU2_CFD=/path/to/SU2_CFD)")
    if 5 in st:
        py("scripts/sync_freecad_scripts.py")
        if FREECAD:
            freecad("05_fea/fem_analysis_freecad.py", "05_fea", "FreeCAD FEM + CalculiX (headless)", ["05_fea/safety_factors.csv"])
            py("05_fea/validate_fea.py")
        else: skipped.append("5 FEA (FreeCAD not found)")
        py("05_fea/fin_flutter.py")
    if 6 in st:
        py("06_avionics/run_avionics_in_loop.py", "--plot")
        run([PY, "-m", "pytest", "06_avionics/tests", "tests", "-q"], "pytest (avionics + core)")
    if 7 in st:
        cfgp = ROOT / "07_monte_carlo" / "mc_config.yaml"
        txt = cfgp.read_text(); import re
        cfgp.write_text(re.sub(r"n_runs:\s*\d+", f"n_runs: {a.mc_runs}", txt))
        py("07_monte_carlo/run_mc.py", "--reset", "--workers", a.mc_workers)
    if 8 in st:
        py("08_extensions/orbital/orbit_analysis.py"); py("08_extensions/aircraft_openvsp/fin_aero_check.py")
    if 9 in st:
        py("docs/report/build_report.py")
    print("\n" + "=" * 70); print("PIPELINE FINISHED"); 
    if skipped: print("SKIPPED stages:\n  - " + "\n  - ".join(skipped))
    print("Key numbers: results/results.json | validation: docs/validation_log.md | report: docs/report/Capstone_Report.html")

if __name__ == "__main__":
    main()
