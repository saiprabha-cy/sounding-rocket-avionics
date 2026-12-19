"""
Stage 1b - BATES-grain solid motor design + sizing to the apogee requirement.
  CEA (c*, gamma, Isp) -> internal ballistics (quasi-steady) -> thrust curve -> flight sim -> iterate grain length
Outputs: thrust_curve.csv, capstone_K.eng (RASP, for OpenRocket/RocketPy), motor_design.json, plots.
ASSUMPTIONS (flagged in docs/assumptions.md): burn-rate law, propellant density, efficiencies. A real motor needs static-fire data.
"""
import json, math, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from common import params as P, cd_model, mass_budget, motor as motor_mod, sim2d
from common.results import update_results

OUT = ROOT / "01_propulsion"
RHO_P = P.PROP_THEORETICAL_DENSITY * P.GRAIN_DENSITY_FRACTION
N_BR = P.BURN_RATE_EXP
A_BR = P.BURN_RATE_REF_MS / (P.BURN_RATE_P_REF_BAR * 1e5) ** N_BR      # r = A_BR * Pc[Pa]^n

def impulse_class(total_impulse):
    """NAR/TRA letter class: A = 1.26-2.5 N s, every following letter doubles the upper limit."""
    upper = 2.5
    for letter in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
        if total_impulse <= upper:
            return letter
        upper *= 2.0
    return "?"

def cf_ideal(gamma, eps, pc, pa):
    """Ideal thrust coefficient for given chamber pressure, area ratio and ambient pressure (Pa)."""
    g = gamma
    def area_ratio(pr):   # pr = pe/pc
        return ((2 / (g + 1)) ** (1 / (g - 1)) * pr ** (-1 / g)) / math.sqrt((g + 1) / (g - 1) * (1 - pr ** ((g - 1) / g)))
    lo, hi = 1e-6, 0.5283                     # supersonic branch: pe/pc below critical ratio
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if area_ratio(mid) > eps: lo = mid
        else: hi = mid
    pr = 0.5 * (lo + hi)
    mom = math.sqrt(2 * g * g / (g - 1) * (2 / (g + 1)) ** ((g + 1) / (g - 1)) * (1 - pr ** ((g - 1) / g)))
    return mom + (pr * pc - pa) / pc * eps, pr * pc

def burn(cea, Lg, n=2000):
    """Quasi-steady BATES burn. Returns dict of histories and design numbers."""
    D, d0, N = P.GRAIN_OD, P.GRAIN_CORE_D0, P.N_GRAINS
    web = (D - d0) / 2.0
    cstar = cea["cstar_ms"] * P.ETA_CSTAR
    gam = 0.5 * (cea["gamma_throat"] + cea["gamma_exit"])
    def Ab_of(w):
        d, L = d0 + 2 * w, Lg - 2 * w
        if L <= 0: return 0.0
        return N * (math.pi * d * L + 2 * math.pi / 4 * (D * D - d * d))
    def pc_of(Ab, At):
        return (RHO_P * A_BR * cstar * Ab / At) ** (1.0 / (1.0 - N_BR))
    # size throat so that mid-web chamber pressure == design pressure
    At = RHO_P * A_BR * cstar * Ab_of(0.5 * min(web, Lg / 2)) / (P.PC_BAR * 1e5) ** (1.0 - N_BR)
    t, w = 0.0, 0.0
    T, PC, F, MDOT, AB = [0.0], [], [], [], []
    dt = 0.002
    wmax = min(web, Lg / 2) * 0.995
    while w < wmax:
        Ab = Ab_of(w); pc = pc_of(Ab, At); r = A_BR * pc ** N_BR
        cf, pe = cf_ideal(gam, P.EPS_EXIT, pc, 101325.0)
        thrust = P.ETA_CF * cf * pc * At
        PC.append(pc); F.append(thrust); MDOT.append(RHO_P * Ab * r); AB.append(Ab)
        w += r * dt; t += dt; T.append(t)
    T = T[:-1]
    # tail-off: linear decay over 0.15 s (sliver burn-out, chamber blow-down)
    tail = 0.15
    T2 = T + [T[-1] + tail]; F2 = F + [0.0]; PC2 = PC + [101325.0]
    imp = sum(0.5 * (F2[i] + F2[i-1]) * (T2[i] - T2[i-1]) for i in range(1, len(T2)))
    m_burned = sum(MDOT[i] * dt for i in range(len(MDOT)))
    m_grain = N * math.pi / 4 * (D * D - d0 * d0) * Lg * RHO_P
    return dict(t=T2, F=F2, Pc=PC2, At=At, impulse=imp, m_burned=m_burned, m_grain=m_grain, web=web, gamma=gam,
                cstar=cstar, burn_time=T2[-1])

def flight_apogee(cea, Lg, m_dry, table):
    b = burn(cea, Lg)
    mot = motor_mod.Motor(b["t"], b["F"], b["m_grain"])
    f = sim2d.Flight2D(mot, m_dry, table)
    f.run_open_loop(dt=0.01)
    return f.max_z, b, f

def main():
    cea = json.loads((OUT / "cea" / "cea_results.json").read_text())
    m_dry = mass_budget.dry_mass_without_propellant()
    table = cd_model.make_table()
    lo, hi = 0.05, 0.19
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        apo, _, _ = flight_apogee(cea, mid, m_dry, table)
        if apo < P.TARGET_APOGEE_AGL_M: lo = mid
        else: hi = mid
    Lg = round(0.5 * (lo + hi), 4)
    apo, b, f = flight_apogee(cea, Lg, m_dry, table)
    # ---------------- checks
    m_prop = b["m_grain"]
    Isp_deliv = b["impulse"] / (m_prop * P.GRAVITY)
    # CEA Isp is for pe = pa(=exit pressure); at sea level the nozzle is under-expanded -> add (pe-pa)/pc*eps to Cf
    cf_sl = cea["Cf_opt"] + (cea["p_exit_bar"] * 1e5 - 101325.0) / (P.PC_BAR * 1e5) * P.EPS_EXIT
    Isp_pred = P.ETA_CSTAR * P.ETA_CF * cea["cstar_ms"] * cf_sl / P.GRAVITY
    thr_len = P.N_GRAINS * Lg
    motor_len = thr_len + 0.12                     # + forward closure, nozzle, liner allowance
    pc_max = max(b["Pc"][:-1]) / 1e5
    m_loaded = m_dry + m_prop
    tw0 = b["F"][0] / (m_loaded * P.GRAVITY)
    mot = motor_mod.Motor(b["t"], b["F"], m_prop)
    f2 = sim2d.Flight2D(mot, m_dry, table)
    v_rail = None
    while f2.on_rail: f2.step(0.001)
    v_rail = math.hypot(f2.vx, f2.vz)
    d = dict(grain_length_m=Lg, n_grains=P.N_GRAINS, grain_od_m=P.GRAIN_OD, core_d0_m=P.GRAIN_CORE_D0,
             propellant_mass_kg=round(m_prop, 3), throat_diameter_mm=round(2000 * math.sqrt(b["At"] / math.pi), 2),
             exit_diameter_mm=round(2000 * math.sqrt(P.EPS_EXIT * b["At"] / math.pi), 2),
             expansion_ratio=P.EPS_EXIT, burn_time_s=round(b["burn_time"], 3), total_impulse_Ns=round(b["impulse"], 1),
             avg_thrust_N=round(b["impulse"] / b["burn_time"], 1), max_thrust_N=round(max(b["F"]), 1),
             max_chamber_pressure_bar=round(pc_max, 1), delivered_isp_s=round(Isp_deliv, 1),
             predicted_isp_from_cea_s=round(Isp_pred, 1),
             isp_check_pct=round(100 * (Isp_deliv - Isp_pred) / Isp_pred, 2),
             motor_class=impulse_class(b["impulse"]),
             motor_length_estimate_m=round(motor_len, 3), fits_motor_bay=motor_len <= P.MOTOR_LENGTH_MAX,
             dry_mass_without_propellant_kg=round(m_dry, 3), liftoff_mass_kg=round(m_loaded, 3),
             thrust_to_weight_liftoff=round(tw0, 1), rail_exit_speed_ms=round(v_rail, 1),
             sized_apogee_agl_m=round(apo, 1), sized_max_mach=round(f.max_mach, 2),
             sized_max_q_Pa=round(f.max_q, 0), sized_max_accel_g=round(f.max_acc_g, 1),
             pc_within_case_limit=pc_max <= P.MAX_EXPECTED_PRESSURE_BAR)
    (OUT / "motor_design.json").write_text(json.dumps(d, indent=2))
    with open(OUT / "thrust_curve.csv", "w") as fh:
        fh.write("time_s,thrust_N,chamber_pressure_bar\n")
        for i in range(len(b["t"])):
            fh.write(f"{b['t'][i]:.4f},{b['F'][i]:.2f},{b['Pc'][i]/1e5:.2f}\n")
    # RASP .eng (decimated)
    step = max(1, len(b["t"]) // 40)
    pts = list(range(0, len(b["t"]), step));
    if pts[-1] != len(b["t"]) - 1: pts.append(len(b["t"]) - 1)
    with open(OUT / "capstone_K.eng", "w") as fh:
        fh.write("; SR-1 capstone K-class BATES motor - generated by motor_sizing.py (APCP, CEA-based, NOT a certified motor)\n")
        fh.write(f"SR1K 54 {int(round(motor_len*1000))} P {m_prop:.4f} {m_prop + P.MOTOR_CASE_MASS:.4f} CAPSTONE\n")
        for i in pts:
            t = b["t"][i] if b["t"][i] > 0 else 0.001
            fh.write(f"   {t:.3f} {b['F'][i]:.1f}\n")
    update_results("propulsion", {k: d[k] for k in ("total_impulse_Ns", "burn_time_s", "avg_thrust_N", "max_thrust_N",
        "propellant_mass_kg", "delivered_isp_s", "max_chamber_pressure_bar", "throat_diameter_mm",
        "thrust_to_weight_liftoff", "rail_exit_speed_ms", "sized_apogee_agl_m", "motor_class")})
    try:
        import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
        fig, ax = plt.subplots(1, 2, figsize=(10, 3.8))
        ax[0].plot(b["t"], b["F"]); ax[0].set_xlabel("t [s]"); ax[0].set_ylabel("Thrust [N]"); ax[0].grid(alpha=.3)
        ax[0].set_title(f"K-class thrust curve: I={b['impulse']:.0f} N s, tb={b['burn_time']:.2f} s")
        ax[1].plot(b["t"], [p / 1e5 for p in b["Pc"]]); ax[1].set_xlabel("t [s]"); ax[1].set_ylabel("Pc [bar]")
        ax[1].axhline(P.MAX_EXPECTED_PRESSURE_BAR, color="r", ls="--", lw=1, label="case limit"); ax[1].legend(); ax[1].grid(alpha=.3)
        fig.tight_layout(); fig.savefig(OUT / "motor_curves.png", dpi=140)
    except Exception as e:
        print("plot skipped", e)
    print(json.dumps(d, indent=2))
    if not d["fits_motor_bay"] or not d["pc_within_case_limit"]:
        print("[WARN] motor does not fit bay or exceeds pressure limit - adjust GRAIN_* / N_GRAINS in common/params.py")

if __name__ == "__main__":
    main()
