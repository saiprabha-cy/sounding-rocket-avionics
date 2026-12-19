"""
Stage 7 - Monte-Carlo of the whole chain: dispersed vehicle + wind + sensor noise + injected sensor faults -> avionics-in-the-loop flights.
Usage:
  python 07_monte_carlo/run_mc.py                      # all runs (about 1.5 s each; use --workers N to parallelise)
  python 07_monte_carlo/run_mc.py --start 0 --count 60 # run a chunk and append to mc_results.csv (seeds already done are skipped)
  python 07_monte_carlo/run_mc.py --summary            # only (re)build summary + plots from mc_results.csv
"""
import argparse, csv, json, math, os, random, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "06_avionics"))
from common import params as P
from common.results import update_results
from common.vlog import log_note

CSV = HERE / "mc_results.csv"
FIELDS = ["run", "seed", "thrust_scale", "cd_scale", "mass_scale", "wind_ms", "elevation_deg", "baro_dropout", "accel_fail_after", "glitch",
          "apogee_true_m", "drogue_delay_after_apogee_s", "drogue_alt_loss_m", "drogue_airspeed_ms", "drogue_reason", "main_deploy_alt_m", "landing_vspeed_ms",
          "drift_m", "kf_rms_alt_err_coast_m", "kf_max_abs_alt_err_m", "max_mach", "max_q_Pa", "max_g", "packets_rx", "packets_sent", "success"]

def load_cfg():
    d = dict(n_runs=200, base_seed=20261214, thrust_scale_sigma=0.03, cd_scale_sigma=0.07, mass_scale_sigma=0.02, wind_max_ms=8.0,
             elevation_deg_mean=87.0, elevation_deg_sigma=1.5, p_baro_dropout=0.05, p_accel_failure=0.02, p_transonic_glitch=0.2,
             require_success_rate=0.95, apogee_window_m=[2700, 3300])
    try:
        import yaml
        d.update(yaml.safe_load(open(HERE / "mc_config.yaml")))
    except Exception as e:
        print("[INFO] PyYAML not available or config unreadable -> built-in defaults", e)
    return d

def sample(cfg, i):
    seed = cfg["base_seed"] + i
    r = random.Random(seed)
    s = dict(run=i, seed=seed, thrust_scale=r.gauss(1, cfg["thrust_scale_sigma"]), cd_scale=r.gauss(1, cfg["cd_scale_sigma"]),
             mass_scale=r.gauss(1, cfg["mass_scale_sigma"]), wind_ms=r.uniform(0, cfg["wind_max_ms"]) * r.choice([-1, 1]),
             elevation_deg=min(89.5, max(80.0, r.gauss(cfg["elevation_deg_mean"], cfg["elevation_deg_sigma"]))),
             baro_dropout=None, accel_fail_after=None, glitch=r.random() < cfg["p_transonic_glitch"])
    if r.random() < cfg["p_baro_dropout"]:
        t0 = r.uniform(4, 20); s["baro_dropout"] = (round(t0, 2), round(t0 + r.uniform(3, 10), 2))
    if r.random() < cfg["p_accel_failure"]:
        s["accel_fail_after"] = round(r.uniform(12, 20), 2)
    return s

def one(args):
    cfg, i = args
    from run_avionics_in_loop import fly
    s = sample(cfg, i)
    m = fly(seed=s["seed"], wind=s["wind_ms"], thrust_scale=s["thrust_scale"], cd_scale=s["cd_scale"], mass_scale=s["mass_scale"],
            elevation=s["elevation_deg"], baro_dropout=s["baro_dropout"], accel_fail_after=s["accel_fail_after"], transonic_glitch=s["glitch"], telemetry=True)
    row = dict(s); row.update(apogee_true_m=m["apogee_true_m"], drogue_delay_after_apogee_s=m["drogue_delay_after_apogee_s"],
        drogue_alt_loss_m=m["drogue_alt_loss_m"], drogue_airspeed_ms=m["drogue_airspeed_ms"], drogue_reason=m["drogue_reason"], main_deploy_alt_m=m["main_deploy_alt_m"],
        landing_vspeed_ms=m["landing_speed_ms"], drift_m=m["drift_m"], kf_rms_alt_err_coast_m=m["kf_rms_alt_err_coast_m"],
        kf_max_abs_alt_err_m=m["kf_max_abs_alt_err_m"], max_mach=m["max_mach"], max_q_Pa=m["max_q_Pa"], max_g=m["max_g"],
        packets_rx=m["packets_rx"], packets_sent=m["packets_sent"], success=int(m["success"]))
    return row

def wilson(k, n, z=1.96):
    if n == 0: return (float("nan"), float("nan"))
    p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h

def summarize(cfg):
    import statistics as st
    rows = list(csv.DictReader(open(CSV)))
    n = len(rows)
    f = lambda k: [float(r[k]) for r in rows if r[k] not in ("", "nan")]
    ok = sum(int(r["success"]) for r in rows); lo, hi = wilson(ok, n)
    apo = f("apogee_true_m"); inwin = sum(1 for a in apo if cfg["apogee_window_m"][0] <= a <= cfg["apogee_window_m"][1])
    fails = [r for r in rows if r["success"] == "0"]
    summ = dict(n_runs=n, success_rate=ok / n, success_ci95=[lo, hi], apogee_mean_m=st.mean(apo), apogee_std_m=st.pstdev(apo),
                apogee_min_m=min(apo), apogee_max_m=max(apo), apogee_in_window_pct=100 * inwin / n,
                drift_abs_p95_m=sorted(abs(x) for x in f("drift_m"))[int(0.95 * n) - 1], landing_vspeed_max_ms=max(f("landing_vspeed_ms")),
                drogue_airspeed_max_ms=max(f("drogue_airspeed_ms")), drogue_delay_mean_s=st.mean(f("drogue_delay_after_apogee_s")), drogue_delay_max_s=max(f("drogue_delay_after_apogee_s")),
                kf_rms_mean_m=st.mean(f("kf_rms_alt_err_coast_m")), max_mach_max=max(f("max_mach")), max_g_max=max(f("max_g")),
                n_faults_injected=sum(1 for r in rows if r["baro_dropout"] not in ("", "None") or r["accel_fail_after"] not in ("", "None")),
                failed_runs=[dict(run=r["run"], seed=r["seed"], baro_dropout=r["baro_dropout"], accel_fail=r["accel_fail_after"], wind=r["wind_ms"],
                                  apogee=r["apogee_true_m"], reason=r["drogue_reason"], delay=r["drogue_delay_after_apogee_s"], vland=r["landing_vspeed_ms"]) for r in fails][:20])
    (HERE / "mc_summary.json").write_text(json.dumps(summ, indent=2))
    update_results("monte_carlo", {k: (round(v, 4) if isinstance(v, float) else v) for k, v in summ.items() if k not in ("failed_runs", "success_ci95")} |
                  {"success_ci95_lo": round(lo, 4), "success_ci95_hi": round(hi, 4)})
    log_note("07_MC", f"Avionics success rate over {n} dispersed flights (incl. injected faults)",
             f"{100*ok/n:.1f} % (95 % CI {100*lo:.1f}-{100*hi:.1f} %), requirement >= {100*cfg['require_success_rate']:.0f} %",
             "PASS" if ok / n >= cfg["require_success_rate"] else "FAIL")
    try:
        import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
        (HERE / "plots").mkdir(exist_ok=True)
        fig, ax = plt.subplots(2, 2, figsize=(11, 7.5))
        ax[0, 0].hist(apo, bins=25, color="#3b6ea5"); ax[0, 0].axvline(P.TARGET_APOGEE_AGL_M, color="k", ls="--")
        ax[0, 0].axvspan(*cfg["apogee_window_m"], color="g", alpha=.1); ax[0, 0].set_xlabel("apogee AGL [m]"); ax[0, 0].set_title(f"Apogee dispersion (mean {st.mean(apo):.0f}, sd {st.pstdev(apo):.0f} m)")
        w = f("wind_ms"); dr = f("drift_m"); col = ["#c0392b" if r["success"] == "0" else "#2c7a4b" for r in rows]
        ax[0, 1].scatter(w, dr, c=col, s=14); ax[0, 1].set_xlabel("wind [m/s] (+ = blowing in +x)"); ax[0, 1].set_ylabel("landing downrange [m]"); ax[0, 1].set_title("Landing dispersion (red = avionics failure)"); ax[0, 1].grid(alpha=.3)
        ax[1, 0].hist(f("drogue_delay_after_apogee_s"), bins=25, color="#8e5ea2"); ax[1, 0].set_xlabel("drogue deployment delay after true apogee [s]"); ax[1, 0].set_title("Recovery timing")
        ax[1, 1].hist(f("kf_rms_alt_err_coast_m"), bins=25, color="#d68910"); ax[1, 1].set_xlabel("Kalman RMS altitude error during ascent [m]"); ax[1, 1].set_title("Estimator accuracy")
        fig.suptitle(f"Monte Carlo, {n} flights: success {100*ok/n:.1f} % (95% CI {100*lo:.1f}-{100*hi:.1f} %)"); fig.tight_layout()
        fig.savefig(HERE / "plots" / "mc_overview.png", dpi=140)
    except Exception as e:
        print("plots skipped", e)
    print(json.dumps({k: v for k, v in summ.items() if k != "failed_runs"}, indent=2)); print("failed runs:", summ["failed_runs"])

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--start", type=int, default=0); ap.add_argument("--count", type=int)
    ap.add_argument("--workers", type=int, default=1); ap.add_argument("--summary", action="store_true"); ap.add_argument("--reset", action="store_true")
    a = ap.parse_args(); cfg = load_cfg()
    if a.reset and CSV.exists(): CSV.unlink()
    if not a.summary:
        done = set()
        if CSV.exists(): done = {int(r["run"]) for r in csv.DictReader(open(CSV))}
        idx = [i for i in range(a.start, min(cfg["n_runs"], a.start + (a.count or cfg["n_runs"]))) if i not in done]
        new = not CSV.exists()
        with open(CSV, "a", newline="") as fh:
            w = csv.DictWriter(fh, FIELDS); 
            if new: w.writeheader()
            if a.workers > 1:
                from multiprocessing import Pool
                with Pool(a.workers) as pool:
                    for row in pool.imap(one, [(cfg, i) for i in idx]): w.writerow(row); fh.flush()
            else:
                for i in idx:
                    w.writerow(one((cfg, i))); fh.flush()
        print(f"ran {len(idx)} flights")
    if CSV.exists(): summarize(cfg)

if __name__ == "__main__":
    main()
