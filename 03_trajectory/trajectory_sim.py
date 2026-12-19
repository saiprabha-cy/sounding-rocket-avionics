"""
Stage 3a - fast 2-D flight simulation (common/sim2d.py) using CAD mass + CFD or empirical Cd.
Outputs: outputs/sim2d_summary.json, outputs/sim2d_flight.csv, outputs/sim2d_flight.png
Usage  : python 03_trajectory/trajectory_sim.py [--cd empirical|cfd]
"""
import argparse, csv, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from common import params as P, cd_model, motor as motor_mod, sim2d
from common.vehicle import load_vehicle
from common.results import update_results

OUT = ROOT / "03_trajectory" / "outputs"; OUT.mkdir(parents=True, exist_ok=True)

def make_flight(cd_source="empirical", **kw):
    v = load_vehicle(); md = v["motor_design"]
    mot = motor_mod.Motor.from_csv(ROOT / "01_propulsion" / "thrust_curve.csv", md["propellant_mass_kg"])
    cfd = cd_model.load_cfd_curve(ROOT / "04_cfd" / "cd_vs_mach.csv") if cd_source == "cfd" else None
    if cd_source == "cfd" and cfd is None:
        print("[WARN] 04_cfd/cd_vs_mach.csv not found -> empirical Cd used"); cd_source = "empirical"
    return sim2d.Flight2D(mot, v["m_dry"], cd_model.make_table(cfd=cfd), **kw), cd_source, v

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cd", default="empirical", choices=["empirical", "cfd"]); a = ap.parse_args()
    f, src, v = make_flight(a.cd)
    rec = f.run_open_loop(dt=0.01, record_every=5)
    s = f.summary(); s["cd_source"] = src; s["mass_source"] = v["source"]
    (OUT / f"sim2d_summary_{src}.json").write_text(json.dumps(s, indent=2))
    with open(OUT / f"sim2d_flight_{src}.csv", "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["t_s", "x_m", "z_agl_m", "vx", "vz", "pitch_rad"])
        for r in rec: w.writerow([f"{x:.4f}" for x in r])
    update_results("trajectory_sim2d_" + src, {k: (round(x, 3) if isinstance(x, float) else x) for k, x in s.items()})
    if src == "empirical":
        update_results("trajectory_sim2d", {k: (round(x, 3) if isinstance(x, float) else x) for k, x in s.items()})
    try:
        import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
        t = [r[0] for r in rec]; z = [r[2] for r in rec]; vz = [r[4] for r in rec]
        fig, ax = plt.subplots(1, 2, figsize=(10, 3.8))
        ax[0].plot(t, z); ax[0].set_xlabel("t [s]"); ax[0].set_ylabel("Altitude AGL [m]"); ax[0].grid(alpha=.3)
        ax[0].set_title(f"2-D sim: apogee {s['apogee_m']:.0f} m @ {s['t_apogee_s']:.1f} s")
        ax[1].plot(t, vz); ax[1].set_xlabel("t [s]"); ax[1].set_ylabel("Vertical speed [m/s]"); ax[1].grid(alpha=.3)
        fig.tight_layout(); fig.savefig(OUT / f"sim2d_flight_{src}.png", dpi=140)
    except Exception as e:
        print("plot skipped", e)
    print(json.dumps(s, indent=2))

if __name__ == "__main__":
    main()
