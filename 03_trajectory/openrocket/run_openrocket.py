"""
Stage 3d - build the SR-1 in the REAL OpenRocket engine (headless, via its Java API), simulate it, save SR1_Kestrel.ork,
export openrocket_export.csv and log cross-checks against CAD / RocketPy / Barrowman.
Needs: Java JDK 17+ (java on PATH) and the OpenRocket jar:
   https://github.com/openrocket/openrocket/releases  (OpenRocket-23.09.jar)   -> set env OPENROCKET_JAR=/path/OpenRocket-23.09.jar
   (the generated SR1_Kestrel.ork also opens in the OpenRocket GUI: File > Open)
"""
import json, os, shutil, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]; sys.path.insert(0, str(ROOT))
from common import stability, params as P
from common.vlog import log_validation, log_note
from common.results import update_results
from common.vehicle import load_vehicle
import make_properties

def find_jar():
    cands = [os.environ.get("OPENROCKET_JAR")] + [str(p) for p in list(HERE.glob("*.jar")) + list(Path.home().glob("**/OpenRocket*.jar"))[:3]]
    for c in cands:
        if c and Path(c).exists(): return c
    return None

def main():
    jar = find_jar(); java = shutil.which("java")
    if not jar or not java:
        print("[SKIP] OpenRocket stage: need 'java' and OPENROCKET_JAR (see docstring). Manual alternative: OPENROCKET_BUILD_SHEET.md"); return 2
    make_properties.main()
    xvfb = [shutil.which('xvfb-run'), '-a'] if (sys.platform.startswith('linux') and not os.environ.get('DISPLAY') and shutil.which('xvfb-run')) else []   # virtual display for OpenRocket's figure renderer
    out_dir = HERE / "_tmp"; out_dir.mkdir(exist_ok=True)
    ork = HERE / "SR1_Kestrel.ork"
    r = subprocess.run(xvfb + [java, "-cp", jar, str(HERE / "BuildSR1.java"), str(HERE / "sr1.properties"), str(ork), str(out_dir), str(HERE / "images")],
                       capture_output=True, text=True)
    res = {}
    for line in r.stdout.splitlines():
        if line.startswith("RESULT "):
            k, v = line[7:].split("=", 1); res[k] = float(v)
    if not res:
        print(r.stdout[-1500:], r.stderr[-1500:]); raise SystemExit("OpenRocket run failed")
    shutil.copy(out_dir / "openrocket_export.csv", HERE / "openrocket_export.csv"); shutil.rmtree(out_dir, ignore_errors=True)
    (ROOT / "03_trajectory" / "outputs" / "openrocket_summary.json").write_text(json.dumps(res, indent=2))
    update_results("trajectory_openrocket", {k: round(v, 3) for k, v in res.items()})
    rp = json.loads((ROOT / "03_trajectory" / "outputs" / "rocketpy_summary_empirical.json").read_text())
    v = load_vehicle()
    log_validation("03_OR", "Apogee AGL: OpenRocket vs RocketPy", "RocketPy", rp["apogee_agl_m"], "OpenRocket", res["max_altitude_m"], 6.0, "m")
    log_validation("03_OR", "Rail-exit speed: OpenRocket vs RocketPy", "RocketPy", rp["rail_exit_speed_ms"], "OpenRocket", res["launch_rod_velocity_ms"], 3.0, "m/s")
    log_validation("03_OR", "Max Mach: OpenRocket vs RocketPy", "RocketPy", rp["max_mach"], "OpenRocket", res["max_mach"], 6.0)
    log_validation("03_OR", "Liftoff mass: OpenRocket vs FreeCAD", "FreeCAD", v["loaded"]["mass_kg"], "OpenRocket", res["liftoff_mass_kg"], 2.0, "kg")
    log_validation("03_OR", "CG at liftoff: OpenRocket vs FreeCAD", "FreeCAD", v["loaded"]["x_cg_m"], "OpenRocket", res["cg_initial_m"], 3.0, "m")
    # OpenRocket's CP depends on angle of attack and speed (at rail exit AoA is 4-9 deg), so compare at the first sample with AoA < 1 deg
    sm_b, b = stability.static_margin(res["cg_at_low_aoa_m"])
    log_validation("03_OR", "CP position (AoA<1 deg): OpenRocket vs Barrowman", "Barrowman", b["x_cp"], "OpenRocket", res["cp_low_aoa_m"], 3.0, "m")
    log_validation("03_OR", "Static margin (AoA<1 deg): OpenRocket vs Barrowman", "Barrowman", sm_b, "OpenRocket", res["stability_low_aoa_cal"], 10.0, "cal")
    log_note("03_OR", "Apogee gap OpenRocket vs RocketPy/sim2d", "OpenRocket's drag (incl. transonic rise and AoA effects) is higher than the empirical Cd used by sim2d/RocketPy; "
             "treat the apogee as uncertain by about -6 %. MC cd_scale sigma = 7 % covers this.", "INFO")
    print(json.dumps(res, indent=2))

if __name__ == "__main__":
    sys.exit(main() or 0)
