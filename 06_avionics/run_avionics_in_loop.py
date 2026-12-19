"""
Stage 6 - flight software in the loop.
The simulated rocket (common/sim2d.py) produces TRUE motion; sensors.py turns it into noisy IMU/baro data; kalman.py estimates
height/velocity; state_machine.py decides when to fire the drogue and main parachutes (with a 0.3 s pyro delay); the commands are fed
back into the simulation, so the flight really depends on the avionics.  Telemetry goes through a lossy radio model to a ground station.
Usage:  python 06_avionics/run_avionics_in_loop.py [--seed 1] [--wind 3] [--plot]
"""
import argparse, csv, json, math, random, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(HERE))
from common import params as P, cd_model, motor as motor_mod, sim2d, atmosphere as A
from common.vehicle import load_vehicle
from common.results import update_results
from sensors import Imu, Baro
from kalman import PitchEstimator, AltitudeKF
from state_machine import FlightStateMachine, NAMES, PAD, DROGUE, MAIN, LANDED
import telemetry as tm

DT = 0.01
PAD_CAL_S = 2.0
PYRO_DELAY_S = 0.3
OUT = HERE / "outputs"

def load_vehicle_assets(cd_source="empirical"):
    v = load_vehicle(); md = v["motor_design"]
    mot = motor_mod.Motor.from_csv(ROOT / "01_propulsion" / "thrust_curve.csv", md["propellant_mass_kg"])
    cfd = cd_model.load_cfd_curve(ROOT / "04_cfd" / "cd_vs_mach.csv") if cd_source == "cfd" else None
    return mot, v["m_dry"], cd_model.make_table(cfd=cfd)

_ASSETS = {}
def assets(cd_source="empirical"):
    if cd_source not in _ASSETS: _ASSETS[cd_source] = load_vehicle_assets(cd_source)
    return _ASSETS[cd_source]

def fly(seed=0, wind=P.NOMINAL_WIND_MS, thrust_scale=1.0, cd_scale=1.0, mass_scale=1.0, elevation=P.LAUNCH_ELEVATION_DEG,
        baro_dropout=None, accel_fail_after=None, transonic_glitch=False, telemetry=True, record=False, cd_source="empirical",
        main_alt=P.MAIN_DEPLOY_ALT_AGL_M, t_max=500.0):
    rng = random.Random(seed)
    mot, m_dry, table = assets(cd_source)
    sim = sim2d.Flight2D(mot, m_dry, table, wind=wind, elevation_deg=elevation, thrust_scale=thrust_scale, cd_scale=cd_scale, mass_scale=mass_scale)
    imu = Imu(rng, accel_failed_after=accel_fail_after); baro = Baro(rng, baro_dropout, transonic_glitch)
    pitch = PitchEstimator(); kf = AltitudeKF(); sm = FlightStateMachine(main_alt=main_alt)
    link = tm.Downlink(random.Random(seed + 1000)); gs = tm.GroundStation()
    f_lp = P.GRAVITY * math.sin(math.radians(elevation)); alpha = DT / (0.05 + DT)
    pad_baro = []; h_pad = 0.0; t_av = 0.0; k = 0; seq = 0
    pend_d = pend_m = None; z_d = z_m = t_d = t_m = v_d = None
    rec = []; kf_err_coast = []; max_abs_err = 0.0; v_err_apogee = None
    baro_alt = 0.0; n_pad = int(PAD_CAL_S / DT); a_cal = []
    mach_now = 0.0; last_p = None; same_n = 0; baro_valid = True; baro_updates = 0; baro_rejected = 0
    while True:
        t_av = k * DT; t_sim = t_av - PAD_CAL_S
        in_cal = k < n_pad
        # ---- sensors (sim is frozen on the pad during calibration)
        a_ax, a_lat, gyro = imu.read(t_av, sim.f_ax, sim.f_lat, sim.th_dot)
        if k % 4 == 0:
            p = baro.read(t_av, sim.z, mach_now)
            same_n = same_n + 1 if p == last_p else 0       # real sensor noise never repeats exactly -> a frozen value means a dead sensor
            last_p = p; baro_valid = same_n < 3
            if in_cal: pad_baro.append(A.pressure_to_altitude(p))
            else: baro_alt = A.pressure_to_altitude(p) - h_pad
        # ---- estimation
        if in_cal:
            pitch.calibrate_sample(a_ax, a_lat, gyro); a_cal.append(math.hypot(a_ax, a_lat))
            if k == n_pad - 1:
                h_pad = sum(pad_baro) / len(pad_baro); kf.b = sum(a_cal) / len(a_cal) - P.GRAVITY
        else:
            if sm.state == PAD:          # still on the pad: keep re-calibrating attitude, zero-velocity update
                pitch.calibrate_sample(a_ax, a_lat, gyro); kf.h = baro_alt if k % 4 == 0 else kf.h * 0.0 + kf.h; kf.v = 0.0
            th = pitch.propagate(gyro, DT) if sm.state != PAD else pitch.theta
            f_z = a_ax * math.sin(th) + a_lat * math.cos(th)
            kf.predict(f_z - P.GRAVITY, DT)
            if k % 4 == 0 and baro_valid:
                if kf.update_baro(baro_alt): baro_updates += 1
                else: baro_rejected += 1
            f_lp += alpha * (a_ax - f_lp)
            d, m = sm.update(t_sim, f_lp, kf.h, kf.v, baro_alt, baro_valid=baro_valid)
            if d and pend_d is None: pend_d = t_sim + PYRO_DELAY_S
            if m and pend_m is None: pend_m = t_sim + PYRO_DELAY_S
            # ---- telemetry (10 Hz)
            if telemetry and k % int(1 / (P.TELEMETRY_RATE_HZ * DT)) == 0:
                pkt = tm.encode(seq, t_sim, sm.state, kf.h, kf.v, a_ax, A.isa(max(sim.z, 0))[1], flags=(1 if pend_d else 0) | (2 if pend_m else 0)); seq += 1
                gs.receive(link.transmit(pkt))
        # ---- actuate + step the world
        if not in_cal:
            fire_d = pend_d is not None and t_sim >= pend_d; fire_m = pend_m is not None and t_sim >= pend_m
            was_d, was_m = sim.drogue, sim.main
            sim.step(DT, fire_d, fire_m)
            if sim.drogue and not was_d: z_d, t_d, v_d = sim.z, sim.t, math.hypot(sim.vx - sim.wind, sim.vz)
            if sim.main and not was_m: z_m, t_m = sim.z, sim.t
            mach_now = math.hypot(sim.vx - sim.wind, sim.vz) / A.isa(max(sim.z, 0))[3]
            if sm.t_launch is not None:
                err = kf.h - sim.z; max_abs_err = max(max_abs_err, abs(err))
                if sm.t_burnout is not None and sim.t_apogee is not None and sim.vz > 0: kf_err_coast.append(err)
        if record and k % 5 == 0:
            rec.append((t_sim, sim.z, kf.h, baro_alt, sim.vz, kf.v, sm.state, sim.f_ax / P.GRAVITY))
        k += 1
        if (not in_cal and sim.landed and (sm.state == LANDED or t_sim > sim.t_land + 10.0)) or t_sim > t_max: break
    # post-flight metrics
    apogee = sim.max_z; ta = sim.t_apogee
    rms = math.sqrt(sum(e * e for e in kf_err_coast) / len(kf_err_coast)) if kf_err_coast else float("nan")
    ground_apogee = max((p["alt_m"] for p in gs.packets), default=float("nan"))
    t_cmd = (sm.t_drogue_cmd if sm.t_drogue_cmd is not None else float("nan"))
    m = dict(seed=seed, wind=wind, apogee_true_m=apogee, t_apogee_true_s=ta, t_drogue_cmd_s=t_cmd,
             drogue_delay_after_apogee_s=(t_d - ta) if (t_d is not None and ta is not None) else float("nan"),
             drogue_alt_loss_m=(apogee - z_d) if z_d is not None else float("nan"), drogue_airspeed_ms=v_d if v_d is not None else float("nan"), drogue_reason=sm.drogue_reason,
             main_deploy_alt_m=z_m if z_m is not None else float("nan"), landing_speed_ms=sim.land_vspeed if sim.land_vspeed is not None else float("nan"), baro_rejected=baro_rejected,
             landed_state=sm.state == LANDED, kf_rms_alt_err_coast_m=rms, kf_max_abs_alt_err_m=max_abs_err,
             packets_sent=link.sent, packets_rx=len(gs.packets), crc_rejects=gs.crc_rejects, seq_gaps=gs.gaps,
             ground_apogee_m=ground_apogee, drift_m=sim.x, max_mach=sim.max_mach, max_q_Pa=sim.max_q, max_g=sim.max_acc_g,
             t_launch_detect_s=sm.t_launch, t_burnout_detect_s=sm.t_burnout)
    ok = (z_d is not None and z_m is not None and ta is not None and -3.0 <= m["drogue_delay_after_apogee_s"] <= 2.5
          and m["drogue_alt_loss_m"] <= 100.0 and v_d < 40.0 and 200.0 <= z_m <= 400.0 and sim.land_vspeed is not None and sim.land_vspeed < 9.0)
    m["success"] = bool(ok)
    return (m, rec, sm.log) if record else m

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--seed", type=int, default=1); ap.add_argument("--wind", type=float, default=P.NOMINAL_WIND_MS)
    ap.add_argument("--plot", action="store_true"); ap.add_argument("--cd", default="empirical")
    a = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    m, rec, log = fly(seed=a.seed, wind=a.wind, record=True, cd_source=a.cd)
    (OUT / "avionics_nominal.json").write_text(json.dumps(m, indent=2, default=str))
    with open(OUT / "avionics_nominal_log.csv", "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["t_s", "alt_true_m", "alt_kf_m", "alt_baro_m", "vz_true", "vz_kf", "state", "accel_axial_g"])
        for r in rec: w.writerow([f"{r[0]:.2f}", f"{r[1]:.2f}", f"{r[2]:.2f}", f"{r[3]:.2f}", f"{r[4]:.2f}", f"{r[5]:.2f}", NAMES[r[6]], f"{r[7]:.3f}"])
    update_results("avionics_nominal", {k: (round(v, 3) if isinstance(v, float) else v) for k, v in m.items() if k in
        ("apogee_true_m", "drogue_delay_after_apogee_s", "drogue_alt_loss_m", "drogue_reason", "main_deploy_alt_m", "landing_speed_ms",
         "kf_rms_alt_err_coast_m", "kf_max_abs_alt_err_m", "packets_sent", "packets_rx", "crc_rejects", "success")})
    for k, v in m.items(): print(f"{k:32s} {v}")
    print("state log:", [(round(t, 2), NAMES[s]) for t, s in log])
    if a.plot:
        import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
        t = [r[0] for r in rec]
        fig, ax = plt.subplots(2, 2, figsize=(11, 7))
        ax[0, 0].plot(t, [r[1] for r in rec], label="true"); ax[0, 0].plot(t, [r[2] for r in rec], "--", label="Kalman"); ax[0, 0].plot(t, [r[3] for r in rec], ":", lw=0.8, label="baro")
        ax[0, 0].set_xlim(0, 60); ax[0, 0].set_ylabel("altitude AGL [m]"); ax[0, 0].legend(); ax[0, 0].grid(alpha=.3)
        ax[0, 1].plot(t, [r[4] for r in rec], label="true"); ax[0, 1].plot(t, [r[5] for r in rec], "--", label="Kalman"); ax[0, 1].set_xlim(0, 60)
        ax[0, 1].set_ylabel("vertical velocity [m/s]"); ax[0, 1].legend(); ax[0, 1].grid(alpha=.3)
        ax[1, 0].plot(t, [r[2] - r[1] for r in rec]); ax[1, 0].set_xlim(0, 60); ax[1, 0].set_ylabel("Kalman altitude error [m]"); ax[1, 0].set_xlabel("t [s]"); ax[1, 0].grid(alpha=.3)
        ax[1, 1].step(t, [r[6] for r in rec]); ax[1, 1].set_yticks(range(6)); ax[1, 1].set_yticklabels(NAMES); ax[1, 1].set_xlabel("t [s]"); ax[1, 1].grid(alpha=.3)
        ax[1, 1].set_title("flight state (full flight)")
        fig.tight_layout(); fig.savefig(OUT / "avionics_nominal.png", dpi=140)

if __name__ == "__main__":
    main()
