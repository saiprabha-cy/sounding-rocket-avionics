"""
Stage 4b - drive SU2: mesh -> cfg -> SU2_CFD -> post-process -> cd_vs_mach.csv   (feeds Stage 3 via --cd cfd)
Usage:
  python 04_cfd/run_sweep.py                      # Euler, medium mesh, Mach sweep
  python 04_cfd/run_sweep.py --mesh-study         # coarse/medium/fine at Mach 1.3
  python 04_cfd/run_sweep.py --model rans --level coarse --mach 0.8   # experimental viscous run
SU2 executable is found via $SU2_CFD, or PATH (SU2_CFD / SU2_CFD.exe).  Run with MPI:  --np 4  (needs mpirun)
Drag model used for the trajectory ('cd_body_cfd'):
   nose wave drag  : SU2 Euler, integrated over the nose (physically meaningful only for M > 1 -> only supersonic points are run;
                     below M=1.1 the empirical hump shape is rescaled to the SU2 value)
   skin friction   : turbulent flat-plate correlation (cd_model)      [Euler has no viscosity]
   base drag       : empirical (cd_model)                              [Euler cannot predict wake/base separation]
Fins are NOT in the axisymmetric mesh; fin drag stays empirical (cd_model).
Why not total Euler pressure drag?  A flat-base body has no pressure recovery in inviscid flow (d'Alembert paradox), so the
side/base split of Euler drag is not physical - see docs/cfd_notes.md.
"""
import argparse, csv, os, shutil, subprocess, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import params as P, cd_model
from common.results import update_results
from common.vlog import log_validation, log_note
import make_mesh, su2_cfg, postprocess

CFD = ROOT / "04_cfd"
MACHS = [1.1, 1.3, 1.6, 2.0]    # supersonic points run in SU2; subsonic/transonic shape is calibrated to them

def find_su2():
    for c in (os.environ.get("SU2_CFD"), shutil.which("SU2_CFD"), shutil.which("SU2_CFD.exe")):
        if c and Path(c).exists(): return c
    raise SystemExit("SU2_CFD not found. Install SU2 (https://su2code.github.io/download.html), then either add it to PATH "
                     "or set the environment variable SU2_CFD=/full/path/to/SU2_CFD")

def run_case(mach, model, level, nproc=1, iters=None, force=False, reuse=False):
    name = f"rocket_axi_{level}_{model}"
    mesh = CFD / "mesh" / f"{name}.su2"
    if not mesh.exists() or force:
        make_mesh.build(level, rans=(model == "rans"), name=name)
    case = CFD / "su2_cases" / f"{model}_{level}" / f"M{mach:.2f}"
    case.mkdir(parents=True, exist_ok=True)
    if reuse and (case / 'result.json').exists():
        import json; print(f'  (reusing cached result for M={mach})'); return json.loads((case / 'result.json').read_text())
    cfg, tag = su2_cfg.make_cfg(mach, model, mesh=os.path.relpath(mesh, case).replace("\\", "/"), iters=iters)
    (case / "case.cfg").write_text(cfg)
    exe = find_su2()
    cmd = ([shutil.which("mpirun") or "mpirun", "-np", str(nproc)] if nproc > 1 else []) + [exe, "case.cfg"]
    t0 = time.time()
    with open(case / "su2.log", "w") as log:
        rc = subprocess.run(cmd, cwd=case, stdout=log, stderr=subprocess.STDOUT).returncode
    if rc != 0 or not (case / "surface_flow.csv").exists():
        raise RuntimeError(f"SU2 failed for {tag} (see {case/'su2.log'})")
    r = postprocess.cd_from_surface(case / "surface_flow.csv", mach)
    r.update(mach=mach, model=model, level=level, wall_s=round(time.time() - t0, 1), case=str(case))
    return r

def _smooth(M, m0, m1):
    t = min(max((M - m0) / (m1 - m0), 0.0), 1.0); return t * t * (3 - 2 * t)

def save_result(r):
    import json
    (Path(r["case"]) / "result.json").write_text(json.dumps(r, indent=2))

def assemble_all(model, level):
    """Build 04_cfd/cd_vs_mach.csv from the cached supersonic SU2 results (+ SU2-calibrated transonic shape)."""
    import json
    res = []
    for f in sorted((CFD / "su2_cases" / f"{model}_{level}").glob("M*/result.json")):
        res.append(json.loads(f.read_text()))
    sup = sorted([r for r in res if r["mach"] >= 1.05], key=lambda r: r["mach"])
    if len(sup) < 2:
        print("[INFO] need >= 2 supersonic SU2 results before cd_vs_mach.csv is written (have %d)" % len(sup)); return None
    xs = [r["mach"] for r in sup]; ys = [r["cd_pressure_forebody_side"] for r in sup]
    def su2_nose(M):
        if M <= xs[0]: return ys[0]
        if M >= xs[-1]: return ys[-1]
        for i in range(1, len(xs)):
            if M <= xs[i]: return ys[i-1] + (ys[i] - ys[i-1]) * (M - xs[i-1]) / (xs[i] - xs[i-1])
    rows = []
    for M in [0.3, 0.6, 0.8, 0.9, 1.0] + [round(m, 2) for m in (1.1, 1.2, 1.3, 1.45, 1.6, 1.8, 2.0, 2.3, 2.5)]:
        c = cd_model.components(M)
        if M >= xs[0]:
            nose = su2_nose(M); src = "SU2 (interp)" if M not in xs else "SU2"
        else:     # transonic/subsonic: nose wave drag ramps from 0 (M=0.85) to the SU2 value at the first supersonic point
            nose = ys[0] * _smooth(M, 0.85, xs[0]); src = "SU2-calibrated ramp"
        body = c["body_friction"] + nose + c["base"]
        rows.append(dict(mach=M, cd_body_cfd=body, cd_nose_wave_su2=nose, cd_friction_corr=c["body_friction"], cd_base_emp=c["base"],
                         cd_body_empirical=c["body_friction"] + c["nose_wave"] + c["base"], source=src))
    with open(CFD / "cd_vs_mach.csv", "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["mach", "cd_body_cfd", "cd_nose_wave_su2", "cd_friction_corr", "cd_base_emp", "cd_body_empirical", "source"])
        for d in rows:
            w.writerow([d["mach"], f"{d['cd_body_cfd']:.5f}", f"{d['cd_nose_wave_su2']:.5f}", f"{d['cd_friction_corr']:.5f}",
                        f"{d['cd_base_emp']:.5f}", f"{d['cd_body_empirical']:.5f}", d["source"]])
    update_results("cfd", dict(model=model, mesh=level, n_su2_cases=len(sup), nose_wave_cd_M2=round(su2_nose(2.0), 4)))
    emp2 = cd_model.components(2.0)["nose_wave"]
    log_validation("04_CFD", "Nose wave drag M=2: SU2 Euler vs empirical", "empirical", emp2, "SU2", su2_nose(2.0), 30.0)
    try:
        import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(6.5, 4))
        ax.plot([d["mach"] for d in rows], [d["cd_body_cfd"] for d in rows], "o-", label="body Cd: SU2 wave + correlations")
        ax.plot([d["mach"] for d in rows], [d["cd_body_empirical"] for d in rows], "s--", label="body Cd: fully empirical")
        ax.set_xlabel("Mach"); ax.set_ylabel("Cd (body only, Sref = frontal area)"); ax.grid(alpha=.3); ax.legend()
        fig.tight_layout(); fig.savefig(CFD / "cd_vs_mach.png", dpi=140)
    except Exception as e:
        print("plot skipped", e)
    print("wrote 04_cfd/cd_vs_mach.csv")
    return rows

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="euler", choices=["euler", "rans"]); ap.add_argument("--level", default="fine", choices=list(make_mesh.LEVELS))
    ap.add_argument("--mach", type=float, nargs="*"); ap.add_argument("--np", type=int, default=1); ap.add_argument("--iters", type=int)
    ap.add_argument("--mesh-study", action="store_true"); ap.add_argument("--force-mesh", action="store_true")
    ap.add_argument("--assemble-only", action="store_true"); ap.add_argument("--reuse", action="store_true", help="skip cases that already have result.json")
    a = ap.parse_args()
    if a.mesh_study:
        rows = []
        for lvl in ("coarse", "medium", "fine"):
            r = run_case(2.0, "euler", lvl, a.np, a.iters, a.force_mesh); rows.append(r); save_result(r)
            print(f"{lvl:7s} M2.0  nose wave CDp={r['cd_pressure_forebody_side']:.5f}  ({r['wall_s']} s)")
        with open(CFD / "mesh_study.csv", "w", newline="") as fh:
            w = csv.writer(fh); w.writerow(["level", "mach", "cd_nose_wave", "wall_s"])
            for r in rows: w.writerow([r["level"], r["mach"], f"{r['cd_pressure_forebody_side']:.6f}", r["wall_s"]])
        f1, f2, f3 = [r["cd_pressure_forebody_side"] for r in rows]
        log_validation("04_CFD", "Mesh study M=2: medium vs fine nose wave CDp", "fine", f3, "medium", f2, 25.0)
        log_note("04_CFD", "Mesh study M=2: coarse mesh trend", f"coarse {f1:.4f} -> medium {f2:.4f} -> fine {f3:.4f} (not fully converged; coarse is NOT usable)", "INFO")
        return
    if not a.assemble_only:
        for m in (a.mach or [1.1, 1.3, 1.6, 2.0]):
            r = run_case(m, a.model, a.level, a.np, a.iters, a.force_mesh, a.reuse); save_result(r)
            print(f"M={m:4.2f}  nose wave CDp = {r['cd_pressure_forebody_side']:.4f}   [{r['wall_s']} s]  case: {r['case']}")
    assemble_all(a.model, a.level)

if __name__ == "__main__":
    main()
