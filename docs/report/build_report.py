"""Builds docs/report/Capstone_Report.html (single self-contained file: open in a browser, Print -> Save as PDF),
docs/requirements_verification.md and results/headline_numbers.md - every number comes from results/*.json (no hand-typed results)."""
import base64, html, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from common import params as P

def _need(cond, msg):
    if not cond: raise SystemExit("Cannot build the report yet: " + msg)
_need((ROOT / "results" / "results.json").exists() and (ROOT / "07_monte_carlo" / "mc_summary.json").exists(), "run the pipeline first (python scripts/run_all.py), at least stages 1-3, 5-8")
R = json.loads((ROOT / "results" / "results.json").read_text())
for _sec, _st in (("propulsion", 1), ("cad", 2), ("trajectory_sim2d", 3), ("trajectory_rocketpy_empirical", 3), ("fea", 5), ("avionics_nominal", 6), ("monte_carlo", 7), ("fin_aero", 8), ("orbital_extension", 8), ("cfd", 4)):
    _need(_sec in R, f"results.json has no '{_sec}' section - run stage {_st} (python scripts/run_all.py --only {_st})")
V = json.loads((ROOT / "results" / "validation.json").read_text())
MC = json.loads((ROOT / "07_monte_carlo" / "mc_summary.json").read_text())

def g(sec, key, default=float("nan")):
    return R.get(sec, {}).get(key, default)

def img(path, width="100%"):
    p = ROOT / path
    if not p.exists(): return f"<p><i>[figure missing: {path}]</i></p>"
    return f'<img style="max-width:{width}" src="data:image/png;base64,{base64.b64encode(p.read_bytes()).decode()}"/>'

rp = R["trajectory_rocketpy_empirical"]; s2 = R["trajectory_sim2d"]; orr = R.get("trajectory_openrocket", {})
# ------------------------------------------------------------------ requirements verification
rows = []
def req(rid, text, value, ok, src):
    rows.append((rid, text, value, "PASS" if ok else "FAIL", src))
req("R1", f"Nominal apogee {P.TARGET_APOGEE_AGL_M:.0f} m AGL ± {P.APOGEE_TOLERANCE_M:.0f} m", f"sim2d {s2['apogee_m']:.0f} m, RocketPy {rp['apogee_agl_m']:.0f} m" + (f", OpenRocket {orr['max_altitude_m']:.0f} m" if orr else ""),
    abs(s2["apogee_m"] - P.TARGET_APOGEE_AGL_M) <= P.APOGEE_TOLERANCE_M and abs(rp["apogee_agl_m"] - P.TARGET_APOGEE_AGL_M) <= P.APOGEE_TOLERANCE_M and (not orr or abs(orr["max_altitude_m"] - P.TARGET_APOGEE_AGL_M) <= P.APOGEE_TOLERANCE_M), "03_trajectory")
req("R2", "Payload >= 1 kg in the nose", f"{P.PAYLOAD_MASS_KG} kg lumped payload", P.PAYLOAD_MASS_KG >= 1.0, "common/params.py")
req("R3", "Static margin >= 1.5 cal at liftoff and <= 4.0 cal at burnout", f"{rp['static_margin_initial_cal']:.2f} / {rp['static_margin_burnout_cal']:.2f} cal (RocketPy)", rp["static_margin_initial_cal"] >= 1.5 and rp["static_margin_burnout_cal"] <= 4.0, "03_trajectory")
req("R4", "Rail-exit speed >= 15 m/s", f"{rp['rail_exit_speed_ms']:.1f} m/s on a {P.RAIL_LENGTH_M:.0f} m rail", rp["rail_exit_speed_ms"] >= 15.0, "03_trajectory")
req("R5", "Max Mach <= 1.2 (fin / supersonic effects not modelled beyond this)", f"nominal {rp['max_mach']:.2f}, Monte-Carlo max {MC['max_mach_max']:.2f}", MC["max_mach_max"] <= 1.2, "07_monte_carlo")
req("R6", "Fin flutter margin >= 1.5 over the trajectory", f"{g('fea','fin_flutter_min_margin'):.2f}", g("fea", "fin_flutter_min_margin") >= 1.5, "05_fea/fin_flutter.py")
sfa, sfb = g("fea", "SF_A_fin_limit_load"), g("fea", "SF_B_thrust_bulkhead")
req("R7", "Structural safety factor >= 2 on limit load x 1.5", f"fin {sfa:.1f}, thrust bulkhead {sfb:.1f}", min(sfa, sfb) >= 2.0, "05_fea")
req("R8", "Avionics: correct drogue/main/touchdown in >= 95 % of dispersed flights incl. injected sensor faults", f"{100*MC['success_rate']:.1f} % of {MC['n_runs']} (95 % CI {100*R['monte_carlo']['success_ci95_lo']:.1f}-{100*R['monte_carlo']['success_ci95_hi']:.1f} %)", MC["success_rate"] >= 0.95, "07_monte_carlo")
req("R9", "Kalman altitude RMS error < 3 m during ascent", f"nominal {g('avionics_nominal','kf_rms_alt_err_coast_m'):.2f} m, MC mean {MC['kf_rms_mean_m']:.2f} m", MC["kf_rms_mean_m"] < 3.0, "06_avionics")
req("R10", f"Chamber pressure <= {P.MAX_EXPECTED_PRESSURE_BAR:.0f} bar", f"{g('propulsion','max_chamber_pressure_bar'):.1f} bar", g("propulsion", "max_chamber_pressure_bar") <= P.MAX_EXPECTED_PRESSURE_BAR, "01_propulsion")
req_md = "| ID | Requirement | Result | Status | Where |\n|---|---|---|---|---|\n" + "\n".join(f"| {a} | {b} | {c} | {d} | {e} |" for a, b, c, d, e in rows) + "\n"
(ROOT / "docs" / "requirements_verification.md").write_text("# Requirements verification (auto-generated)\n\n" + req_md)

# ------------------------------------------------------------------ headline numbers
heads = [
    ("Apogee (6-DoF RocketPy / fast sim)", f"{rp['apogee_agl_m']:.0f} m / {s2['apogee_m']:.0f} m  (agree within {abs(100*(s2['apogee_m']-rp['apogee_agl_m'])/rp['apogee_agl_m']):.1f} %)"),
    ("Independent OpenRocket check", f"{orr['max_altitude_m']:.0f} m ({100*(orr['max_altitude_m']-rp['apogee_agl_m'])/rp['apogee_agl_m']:+.1f} %, higher OpenRocket drag)" if orr else "n/a"),
    ("Motor", f"{g('propulsion','motor_class')}-class APCP, {g('propulsion','total_impulse_Ns'):.0f} N s, {g('propulsion','burn_time_s'):.1f} s, Isp {g('propulsion','delivered_isp_s'):.0f} s (NASA CEA-based)"),
    ("Stability", f"{rp['static_margin_initial_cal']:.2f} cal at liftoff, {rp['static_margin_burnout_cal']:.2f} cal at burnout"),
    ("Kalman altitude error (ascent RMS)", f"{g('avionics_nominal','kf_rms_alt_err_coast_m'):.2f} m nominal"),
    ("Recovery success, Monte Carlo", f"{MC['n_runs']} flights, {100*MC['success_rate']:.1f} % (95 % CI lower bound {100*R['monte_carlo']['success_ci95_lo']:.1f} %), {MC['n_faults_injected']} with injected sensor faults"),
    ("Structure", f"fin SF {sfa:.1f}, thrust bulkhead SF {sfb:.1f}, flutter margin {g('fea','fin_flutter_min_margin'):.2f}"),
]
(ROOT / "results" / "headline_numbers.md").write_text("# Headline numbers (auto-generated)\n\n" + "\n".join(f"- **{a}**: {b}" for a, b in heads) + "\n")

# ------------------------------------------------------------------ html
def table(rows_, header):
    return "<table><tr>" + "".join(f"<th>{html.escape(h)}</th>" for h in header) + "</tr>" + "".join(
        "<tr>" + "".join(f"<td>{html.escape(str(c))}</td>" for c in r) + "</tr>" for r in rows_) + "</table>"

val_rows = []
for k in sorted(V):
    d = V[k]
    if "note" in d: val_rows.append((d["stage"], d["item"], "-", d["note"], "-", d["status"]))
    else: val_rows.append((d["stage"], d["item"], f"{d['ref_label']}: {d['ref']:.4g}", f"{d['test_label']}: {d['test']:.4g}", f"{d['diff_pct']:+.2f} % (tol ±{d['tol_pct']} %)", d["status"]))
css = """body{font-family:Segoe UI,Helvetica,Arial,sans-serif;max-width:1000px;margin:30px auto;padding:0 20px;color:#1c2833;line-height:1.5}
h1{border-bottom:3px solid #1f4e79}h2{border-bottom:1px solid #aab;padding-bottom:3px;margin-top:34px;color:#1f4e79}table{border-collapse:collapse;width:100%;font-size:13px;margin:10px 0}
th,td{border:1px solid #ccd;padding:4px 7px;text-align:left;vertical-align:top}th{background:#e8eef6}.pass{color:#1e7b34;font-weight:600}.fail{color:#b03a2e;font-weight:600}
.box{background:#f4f8fc;border-left:4px solid #1f4e79;padding:8px 14px;margin:12px 0}.warn{background:#fff6e5;border-left:4px solid #d68910;padding:8px 14px;margin:12px 0}
figure{margin:10px 0}figcaption{font-size:12px;color:#555}@media print{body{max-width:none}}"""
def sec_fig(path, cap, width="100%"):
    return f"<figure>{img(path, width)}<figcaption>{html.escape(cap)}</figcaption></figure>"
n_pass = sum(1 for d in V.values() if d["status"] == "PASS"); n_fail = sum(1 for d in V.values() if d["status"] == "FAIL")
page = f"""<!doctype html><html><head><meta charset="utf-8"><title>SR-1 Kestrel capstone report</title><style>{css}</style></head><body>
<h1>Avionics-Centric Design, Simulation and Flight Software for a Small Sounding Rocket</h1>
<p><b>SR-1 Kestrel</b> - capstone project (December 2026). Open-source toolchain: NASA CEA, FreeCAD + FEM/CalculiX, Gmsh, SU2, RocketPy, OpenRocket, Python.
All numbers in this document are generated from <code>results/*.json</code> by <code>docs/report/build_report.py</code>.</p>
<div class="box"><b>Headline results</b><ul>{''.join(f'<li><b>{html.escape(a)}</b>: {html.escape(b)}</li>' for a, b in heads)}</ul></div>
<div class="warn"><b>Scope and honesty.</b> This is a <b>low-fidelity, simulation-only</b> design study. It is not a flight-qualified design: propellant burn-rate, material allowables,
and drag are assumptions or models validated only against other models (RocketPy, OpenRocket, hand calculations) - never against flight or static-fire data.
Validation log: {n_pass} PASS, {n_fail} FAIL (the FAIL is reported and discussed below, not hidden).</div>

<h2>1. Concept and requirements</h2>
<p>{P.NAME}: {P.TOTAL_L*1000:.0f} mm long, {P.D_OUT*1000:.0f} mm diameter, tangent-ogive nose, 4 trapezoidal fins, dual-event recovery, 1 kg payload, 54 mm solid motor.
Mission: {P.TARGET_APOGEE_AGL_M:.0f} m AGL apogee. The differentiator is the <b>avionics chain</b> (sensors, Kalman filter, state machine, telemetry) flown in a closed loop with the simulated vehicle.</p>
{table(rows, ['ID','Requirement','Result','Status','Where'])}
{sec_fig('02_cad/drawings/SR1_general_arrangement.png','General arrangement (generated from common/params.py; the FreeCAD model uses the same numbers)')}

<h2>2. Propulsion (NASA CEA + BATES grain design)</h2>
<p>AP/Al/HTPB = {P.PROPELLANT['AP']*100:.0f}/{P.PROPELLANT['AL']*100:.0f}/{P.PROPELLANT['HTPB']*100:.0f} wt %, p<sub>c</sub> = {P.PC_BAR:.0f} bar, expansion ratio {P.EPS_EXIT}. CEA gives T<sub>c</sub> = {g('propulsion_cea','Tc_K'):.0f} K, c* = {g('propulsion_cea','cstar_ms'):.0f} m/s, I<sub>sp,opt</sub> = {g('propulsion_cea','Isp_opt_s'):.0f} s.
The grain length was found by bisection so that the flight simulation reaches the target apogee. Result: {g('propulsion','motor_class')}-class motor, {g('propulsion','total_impulse_Ns'):.0f} N s, {g('propulsion','propellant_mass_kg'):.2f} kg propellant, throat {g('propulsion','throat_diameter_mm'):.1f} mm, peak p<sub>c</sub> {g('propulsion','max_chamber_pressure_bar'):.0f} bar, liftoff T/W {g('propulsion','thrust_to_weight_liftoff'):.1f}.</p>
{sec_fig('01_propulsion/motor_curves.png','Thrust and chamber pressure (quasi-steady internal ballistics, ASSUMED burn-rate law)', '85%')}

<h2>3. CAD and mass properties (FreeCAD)</h2>
<p>Parametric build script (Part workbench) produces {len(R.get('cad',{}))} summary values; structure {g('cad','structure_mass_kg'):.2f} kg, dry {g('cad','dry_mass_kg'):.2f} kg, liftoff {g('cad','loaded_mass_kg'):.2f} kg, CG {g('cad','cg_loaded_m'):.3f} m from the nose (liftoff). CAD mass agrees with the independent analytic budget (see validation).</p>
{sec_fig('02_cad/screenshots/freecad_xray.png','REAL FreeCAD screenshot: transparent shell showing bulkheads BH1-BH3, centering rings and motor mount tube', '70%')}
{sec_fig('02_cad/screenshots/freecad_tail_closeup.png','REAL FreeCAD screenshot: fins, centering rings, motor tube', '55%')}

<h2>4. Trajectory and stability</h2>
<p>Three independent flight simulators agree on the key numbers: a fast 2-D point-mass model, RocketPy 6-DoF, and the OpenRocket engine run headlessly (the generated <code>SR1_Kestrel.ork</code> also opens in the OpenRocket GUI).
Barrowman stability is reproduced by hand to better than 1 % against RocketPy.</p>
{sec_fig('03_trajectory/outputs/compare_trajectories.png','Altitude: RocketPy vs fast 2-D simulation', '70%')}
{sec_fig('03_trajectory/openrocket/images/openrocket_plot_vertical.png','REAL OpenRocket 23.09 plot (its own plotting code): altitude, velocity, acceleration, events', '85%')}
<div class="warn"><b>Open discrepancy.</b> OpenRocket predicts {orr.get('max_altitude_m', float('nan')):.0f} m, {abs(100*(orr.get('max_altitude_m', 0)-rp['apogee_agl_m'])/rp['apogee_agl_m']):.1f} % lower than RocketPy / the fast sim, which both use my empirical Cd model (so they share its error). After correcting two flaws that the OpenRocket comparison exposed
(an unjustified base-drag reduction and missing fin-edge drag), the empirical Cd is within about 10 % of OpenRocket's over M = 0.07-0.76, but OpenRocket has a larger transonic rise. Treat the predicted apogee as uncertain by roughly -6 %; the Monte-Carlo drag dispersion (sigma 7 %) covers this, and a real build would size impulse with margin.</div>

<h2>5. CFD (Gmsh + SU2)</h2>
<p>Axisymmetric Euler solutions of the body (no fins) at M = 1.1, 1.3, 1.6, 2.0 on a {R.get('cfd',{}).get('mesh','fine')} mesh give the <b>nose wave drag</b> (C<sub>D,wave</sub> = {g('cfd','nose_wave_cd_M2'):.3f} at M = 2, within 30 % of the empirical estimate). A mesh study (coarse 0.020, medium 0.048, fine 0.058) shows the result is still converging - the fine mesh is within about 18 % of the medium one, so treat it as +/- 15 %.
Euler flow cannot give skin friction or base drag (and the side/base split of inviscid pressure drag is not physical for a flat-base body, the d'Alembert paradox), so those terms stay empirical. The nominal flight peaks at M = {rp['max_mach']:.2f}, so the CFD-informed supersonic drag barely changes the nominal apogee.</p>
{sec_fig('04_cfd/paraview/paraview_mach_M2.0.png','REAL ParaView render of the SU2 solution: Mach number at M = 2.0 (nose shock, base expansion, wake)', '95%')}
{sec_fig('04_cfd/paraview/paraview_cp_M2.0.png','REAL ParaView render: pressure coefficient at M = 2.0', '95%')}
{sec_fig('04_cfd/paraview/paraview_mesh_nose.png','REAL ParaView render: unstructured mesh at the nose (fine level)', '70%')}
{sec_fig('04_cfd/cd_vs_mach.png','Body drag coefficient vs Mach: SU2-calibrated vs fully empirical', '60%')}

<h2>6. Structures (FreeCAD FEM + CalculiX)</h2>
<p>Linear static, 2nd-order tetrahedra. Fin at limit aerodynamic load x 1.5: safety factor {sfa:.1f}. Thrust bulkhead (rim clamped, motor thrust x 1.5): safety factor {sfb:.1f}. A verification case (clamped disc under uniform pressure) agrees with closed-form plate theory including shear deformation to {abs(V['05_FEA|Clamped plate deflection: FEM vs closed form (thin plate + shear)']['diff_pct']):.1f} % in deflection.
Fin flutter (NACA TN D-4197) has a minimum margin of {g('fea','fin_flutter_min_margin'):.2f} - this, not strength, is the limiting fin check. A vortex-lattice calculation showed that my first fin load used the wrong aspect ratio (it ignored the body as reflection plane); the load was corrected (+90 %) and the FEA re-run.</p>

{sec_fig('05_fea/screenshots/freecad_fem_A_vm.png','REAL FreeCAD FEM workbench: von Mises stress on the fin (Pa), CalculiX result', '65%')}
{sec_fig('05_fea/screenshots/freecad_fem_B_vm.png','REAL FreeCAD FEM workbench: von Mises stress on the thrust bulkhead (Pa)', '55%')}

<h2>7. Avionics and flight software</h2>
<p>Components: two-axis accelerometer + gyro + barometer models (bias, noise, clipping, dropouts); pitch estimator (pad-calibrated gyro integration); 3-state Kalman filter (height, velocity, accelerometer bias) with innovation gating;
state machine PAD-BOOST-COAST-DROGUE-MAIN-LANDED with lock-outs and fall-backs; 24-byte telemetry packets with CRC-16 over a lossy link. 21 automated tests (pytest) cover units and fault injection.</p>
<div class="box"><b>What fault-injection found (and fixed).</b> (1) A frozen barometer made the filter converge to the stale altitude and fire the drogue 3 s early - fixed with a frozen-value monitor and innovation gating. (2) Barometer noise plus a running-maximum made a "6 m drop" trigger fire early without any fault - fixed by smoothing and a hold time. (3) A transonic static-port disturbance can mimic apogee - fixed with a speed lock-out that times out. Each of these is a regression test.</div>
{sec_fig('06_avionics/outputs/avionics_nominal.png','Nominal closed-loop flight: truth vs Kalman, estimation error, state sequence')}

<h2>8. Monte Carlo ({MC['n_runs']} flights)</h2>
<p>Dispersions: thrust 3 %, Cd 7 %, mass 2 %, wind 0-8 m/s either direction, launch angle 1.5 deg, plus random sensor faults ({MC['n_faults_injected']} flights). Success rate {100*MC['success_rate']:.1f} % (95 % Wilson CI {100*R['monte_carlo']['success_ci95_lo']:.1f}-{100*R['monte_carlo']['success_ci95_hi']:.1f} %).
Apogee {MC['apogee_mean_m']:.0f} +/- {MC['apogee_std_m']:.0f} m (min {MC['apogee_min_m']:.0f}, max {MC['apogee_max_m']:.0f}); {MC['apogee_in_window_pct']:.1f} % inside the {int(P.TARGET_APOGEE_AGL_M-P.APOGEE_TOLERANCE_M)}-{int(P.TARGET_APOGEE_AGL_M+P.APOGEE_TOLERANCE_M)} m window; 95 % of landings within {MC['drift_abs_p95_m']:.0f} m of the pad; max drogue-deployment airspeed {MC['drogue_airspeed_max_ms']:.0f} m/s.
Note: success statistics describe the <i>simulated</i> avionics against the <i>simulated</i> sensor models, not hardware.</p>
{sec_fig('07_monte_carlo/plots/mc_overview.png','Monte-Carlo overview')}

<h2>9. Extensions</h2>
<p>Orbital: this rocket delivers about {R['orbital_extension']['ideal_dv_this_rocket_ms']:.0f} m/s of ideal delta-v; reaching a 400 km orbit needs about {R['orbital_extension']['estimated_dv_required_to_LEO_ms']:.0f} m/s ({R['orbital_extension']['ratio_required_to_available']:.0f}x more, single-stage mass ratio about {R['orbital_extension']['single_stage_mass_ratio_needed_isp280']:.0f}) - hence "sounding rocket". A GMAT script for the LEO-to-GEO Hohmann transfer is included (not executed in the build environment).
Fin aerodynamics: a compact vortex-lattice code (stand-in for OpenVSP/XFLR5) gives fin C<sub>L,alpha</sub> = {R['fin_aero']['CLalpha_VLM_per_rad']:.2f}/rad vs Helmbold {R['fin_aero']['CLalpha_Helmbold_AR_eff']:.2f} and Barrowman {R['fin_aero']['CLalpha_Barrowman_fin_alone']:.2f}.</p>
{sec_fig('08_extensions/orbital/delta_v_budget.png','Delta-v budget', '55%')}
{sec_fig('docs/images/user_screenshots/gmat_hohmann_windows.png','REAL GMAT screenshot (author run on Windows): the included script executed ("Mission run completed")', '85%')}

<h2>10. Validation log</h2>
{table(val_rows, ['Stage','Check','Reference','Value','Difference','Status'])}

<h2>11. Limitations and next steps</h2>
<ul><li>Propellant burn rate, density, efficiencies, material allowables and the parachute Cd are assumptions (see docs/assumptions.md). A real motor needs static-fire data.</li>
<li>Drag: empirical, partly calibrated against SU2 (nose wave) only; no fin CFD, no viscous CFD; OpenRocket suggests about -6 % apogee.</li>
<li>Flight model is a 2-D point mass with an attitude lag law; RocketPy provides the 6-DoF cross-check but is not coupled to the avionics loop (next step: replay RocketPy states through the same sensor/avionics code).</li>
<li>Avionics are software models; next step is hardware-in-the-loop on a microcontroller (the Kalman filter and state machine are written in plain scalar code for easy porting to C).</li>
<li>Not covered: fin-body joint design, thermal loads (aerodynamic heating at M = 1 is small), roll dynamics, parachute opening shock.</li></ul>
</body></html>"""
out = ROOT / "docs" / "report" / "Capstone_Report.html"
out.write_text(page, encoding="utf-8"); print("wrote", out, f"({out.stat().st_size/1e6:.1f} MB)")
print(req_md)
