"""
Stage 3b - RocketPy 6-DoF reference flight (pip install rocketpy).
Inputs : CAD mass properties (02_cad), motor (01_propulsion), drag curve (empirical or CFD-corrected).
Outputs: outputs/rocketpy_summary.json, outputs/rocketpy_flight.csv, outputs/rocketpy_flight.png
Usage  : python 03_trajectory/rocketpy_sim.py [--cd empirical|cfd]
"""
import argparse, csv, json, math, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from common import params as P, cd_model
from common.vehicle import load_vehicle
from common.results import update_results

OUT = ROOT / "03_trajectory" / "outputs"; OUT.mkdir(parents=True, exist_ok=True)

def write_drag_csvs(source):
    cfd = cd_model.load_cfd_curve(ROOT / "04_cfd" / "cd_vs_mach.csv") if source == "cfd" else None
    if source == "cfd" and cfd is None:
        print("[WARN] no CFD curve found - using empirical Cd"); source = "empirical"
    off, on = OUT / f"cd_power_off_{source}.csv", OUT / f"cd_power_on_{source}.csv"
    for path, powered in ((off, False), (on, True)):
        with open(path, "w", newline="") as fh:
            w = csv.writer(fh)
            for i in range(0, 126):
                m = 2.5 * i / 125
                w.writerow([f"{m:.4f}", f"{cd_model.cd_total(m, powered, cfd=cfd):.5f}"])
    return str(off), str(on), source

def build_and_fly(cd_source="empirical", wind=P.NOMINAL_WIND_MS, inclination=P.LAUNCH_ELEVATION_DEG, plots=True, quiet=False):
    from rocketpy import Environment, SolidMotor, Rocket, Flight
    v = load_vehicle(); md = v["motor_design"]
    if md is None or "airframe" not in v:
        raise SystemExit("Run 01_propulsion/motor_sizing.py and the FreeCAD build (02_cad) first.")
    off_csv, on_csv, used = write_drag_csvs(cd_source)
    env = Environment(latitude=13.0, longitude=79.7, elevation=0)
    env.set_atmospheric_model(type="custom_atmosphere", pressure=None, temperature=None, wind_u=wind, wind_v=0)
    mot_len = md["motor_length_estimate_m"]
    Lg, N = md["grain_length_m"], md["n_grains"]
    motor = SolidMotor(
        thrust_source=str(ROOT / "01_propulsion" / "thrust_curve_rocketpy.csv"),
        dry_mass=P.MOTOR_CASE_MASS, dry_inertia=(0.0003, 0.0194, 0.0194),
        nozzle_radius=md["exit_diameter_mm"] / 2000.0, grain_number=N,
        grain_density=P.PROP_THEORETICAL_DENSITY * P.GRAIN_DENSITY_FRACTION,
        grain_outer_radius=md["grain_od_m"] / 2.0, grain_initial_inner_radius=md["core_d0_m"] / 2.0,
        grain_initial_height=Lg, grain_separation=0.0,
        grains_center_of_mass_position=0.06 + 0.5 * N * Lg, center_of_dry_mass_position=0.5 * mot_len,
        nozzle_position=0.0, burn_time=md["burn_time_s"], throat_radius=md["throat_diameter_mm"] / 2000.0,
        coordinate_system_orientation="nozzle_to_combustion_chamber")
    af = v["airframe"]
    rocket = Rocket(radius=P.R_OUT, mass=af["mass_kg"], inertia=(af["Ixx"], af["Iyy"], af["Izz"]),
                    power_off_drag=off_csv, power_on_drag=on_csv,
                    center_of_mass_without_motor=af["x_cg_m"], coordinate_system_orientation="nose_to_tail")
    rocket.add_motor(motor, position=P.TOTAL_L)
    rocket.add_nose(length=P.NOSE_L, kind="ogive", position=0.0)
    rocket.add_trapezoidal_fins(n=P.N_FINS, root_chord=P.FIN_ROOT, tip_chord=P.FIN_TIP, span=P.FIN_SPAN,
                                position=P.FIN_LE_ROOT_X, sweep_length=P.FIN_SWEEP)
    rocket.add_parachute("Drogue", cd_s=P.CDA_DROGUE, trigger="apogee", sampling_rate=100, lag=0.5, noise=(0, 0, 0))
    rocket.add_parachute("Main", cd_s=P.CDA_MAIN, trigger=P.MAIN_DEPLOY_ALT_AGL_M, sampling_rate=100, lag=0.5, noise=(0, 0, 0))
    flight = Flight(rocket=rocket, environment=env, rail_length=P.RAIL_LENGTH_M, inclination=inclination,
                    heading=90, terminate_on_apogee=False, max_time=600)
    return rocket, motor, env, flight, used

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cd", default="empirical", choices=["empirical", "cfd"])
    a = ap.parse_args()
    # RocketPy wants a 2-column csv (time, thrust) without header -> derive from our curve
    src = ROOT / "01_propulsion" / "thrust_curve.csv"
    with open(src) as fi, open(ROOT / "01_propulsion" / "thrust_curve_rocketpy.csv", "w") as fo:
        next(fi)
        for line in fi:
            t, f, _ = line.strip().split(","); fo.write(f"{t},{f}\n")
    rocket, motor, env, fl, used = build_and_fly(a.cd)
    sm_rail = fl.out_of_rail_stability_margin
    summ = dict(cd_source=used, apogee_agl_m=float(fl.apogee - env.elevation), apogee_time_s=float(fl.apogee_time),
                max_speed_ms=float(fl.max_speed), max_mach=float(fl.max_mach_number),
                max_acceleration_g=float(fl.max_acceleration / P.GRAVITY),
                max_dynamic_pressure_Pa=float(fl.max_dynamic_pressure), rail_exit_speed_ms=float(fl.out_of_rail_velocity),
                static_margin_rail_exit_cal=float(sm_rail), static_margin_initial_cal=float(rocket.static_margin(0)),
                static_margin_burnout_cal=float(rocket.static_margin(motor.burn_out_time)),
                impact_speed_ms=float(fl.impact_velocity), lateral_distance_m=float(fl.lateral_surface_wind if False else math.hypot(fl.x(fl.t_final), fl.y(fl.t_final))),
                total_impulse_Ns=float(motor.total_impulse))
    (OUT / f"rocketpy_summary_{used}.json").write_text(json.dumps(summ, indent=2))
    (OUT / "rocketpy_summary.json").write_text(json.dumps(summ, indent=2))
    ts = [i * 0.05 for i in range(int(fl.t_final / 0.05))]
    with open(OUT / "rocketpy_flight.csv", "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["t_s", "x_m", "y_m", "z_agl_m", "vx", "vy", "vz", "mach"])
        for t in ts:
            w.writerow([f"{t:.2f}", f"{fl.x(t):.2f}", f"{fl.y(t):.2f}", f"{fl.z(t) - env.elevation:.2f}",
                        f"{fl.vx(t):.2f}", f"{fl.vy(t):.2f}", f"{fl.vz(t):.2f}", f"{fl.mach_number(t):.3f}"])
    update_results("trajectory_rocketpy_" + used, {k: round(v, 3) if isinstance(v, float) else v for k, v in summ.items()})
    print(json.dumps(summ, indent=2))

if __name__ == "__main__":
    main()
