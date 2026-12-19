"""
Stage 3c - cross-validation of trajectory + stability.
Compares: fast 2-D sim  vs  RocketPy 6-DoF  vs  (optional) OpenRocket export  vs  Barrowman hand calculation.
OpenRocket is optional: export your OpenRocket flight data as CSV (Simulate -> Export data) to
03_trajectory/openrocket/openrocket_export.csv  (needs columns 'Time (s)' and 'Altitude (m)').
"""
import csv, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from common import params as P, stability
from common.vlog import log_validation, log_note
from common.vehicle import load_vehicle

OUT = ROOT / "03_trajectory" / "outputs"

def read_or_csv(path):
    t, z = [], []
    with open(path, newline="", errors="ignore") as fh:
        header = None
        for row in csv.reader(fh):
            if not row: continue
            if row[0].startswith("#"):
                cand = [c.strip().lstrip("# ").strip() for c in row]
                if any("Altitude" in c for c in cand): header = cand
                continue
            if header is None: header = [c.strip() for c in row]; continue
            try:
                ti = next(i for i, c in enumerate(header) if c.startswith("Time"))
                zi = next(i for i, c in enumerate(header) if c.startswith("Altitude"))
                t.append(float(row[ti])); z.append(float(row[zi]))
            except (StopIteration, ValueError, IndexError):
                continue
    return t, z

def main():
    s2 = json.loads((OUT / "sim2d_summary_empirical.json").read_text())
    rp = json.loads((OUT / "rocketpy_summary_empirical.json").read_text())
    log_validation("03_TRAJ", "Apogee AGL: 2-D sim vs RocketPy 6-DoF", "RocketPy", rp["apogee_agl_m"], "sim2d", s2["apogee_m"], 2.0, "m")
    log_validation("03_TRAJ", "Time to apogee: 2-D sim vs RocketPy", "RocketPy", rp["apogee_time_s"], "sim2d", s2["t_apogee_s"], 3.0, "s")
    log_validation("03_TRAJ", "Max Mach: 2-D sim vs RocketPy", "RocketPy", rp["max_mach"], "sim2d", s2["max_mach"], 3.0)
    log_validation("03_TRAJ", "Max dynamic pressure: 2-D sim vs RocketPy", "RocketPy", rp["max_dynamic_pressure_Pa"], "sim2d", s2["max_q_Pa"], 6.0, "Pa")
    log_validation("03_TRAJ", "Touchdown speed: 2-D sim vs RocketPy", "RocketPy", abs(rp["impact_speed_ms"]), "sim2d", s2["land_vertical_speed_ms"], 15.0, "m/s")
    v = load_vehicle()
    sm_l, b = stability.static_margin(v["loaded"]["x_cg_m"])
    log_validation("03_TRAJ", "Static margin (liftoff): Barrowman vs RocketPy", "RocketPy", rp["static_margin_initial_cal"], "Barrowman", sm_l, 5.0, "cal")
    sm_d, _ = stability.static_margin(v["dry"]["x_cg_m"])
    log_validation("03_TRAJ", "Static margin (burnout): Barrowman vs RocketPy", "RocketPy", rp["static_margin_burnout_cal"], "Barrowman", sm_d, 5.0, "cal")
    ok = 1.5 <= sm_l <= 3.0 and sm_d <= 4.0
    log_note("03_TRAJ", "Stability requirement (>=1.5 cal at liftoff, <=4 at burnout)", f"liftoff {sm_l:.2f} cal, burnout {sm_d:.2f} cal", "PASS" if ok else "FAIL")
    orf = ROOT / "03_trajectory" / "openrocket" / "openrocket_export.csv"
    if orf.exists():
        t, z = read_or_csv(orf)
        if z:
            apo = max(z)
            print(f"OpenRocket apogee {apo:.0f} m")
        else:
            print("openrocket_export.csv found but no 'Time'/'Altitude' columns parsed")
    else:
        print("[INFO] no OpenRocket export found (optional) - see 03_trajectory/openrocket/OPENROCKET_BUILD_SHEET.md")
    print(f"apogee: sim2d {s2['apogee_m']:.0f} m | RocketPy {rp['apogee_agl_m']:.0f} m ; SM liftoff {sm_l:.2f} cal, burnout {sm_d:.2f} cal")
    try:
        import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(6.5, 4))
        r = list(csv.DictReader(open(OUT / "rocketpy_flight.csv")))
        ax.plot([float(x["t_s"]) for x in r], [float(x["z_agl_m"]) for x in r], label="RocketPy 6-DoF")
        r2 = list(csv.DictReader(open(OUT / "sim2d_flight_empirical.csv")))
        ax.plot([float(x["t_s"]) for x in r2], [float(x["z_agl_m"]) for x in r2], "--", label="2-D point-mass sim")
        ax.set_xlim(0, 60); ax.set_xlabel("t [s]"); ax.set_ylabel("Altitude AGL [m]"); ax.grid(alpha=.3); ax.legend()
        fig.tight_layout(); fig.savefig(OUT / "compare_trajectories.png", dpi=140)
    except Exception as e:
        print("plot skipped", e)

if __name__ == "__main__":
    main()
