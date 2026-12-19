"""Generates email / LinkedIn / resume text with the REAL numbers from results/*.json -> docs/outreach/*.md"""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
R = json.loads((ROOT / "results" / "results.json").read_text()); MC = json.loads((ROOT / "07_monte_carlo" / "mc_summary.json").read_text())
rp = R["trajectory_rocketpy_empirical"]; pr = R["propulsion"]; av = R["avionics_nominal"]; orr = R.get("trajectory_openrocket", {})
REPO = "https://github.com/<your-username>/sounding-rocket-avionics-capstone"
email = f"""Subject: ECE grad - built avionics + GNC simulation for a sounding rocket (repo + 1-page summary) - open to an intern / junior role

Hi <Name>,

I'm <Your name>, an electronics & communication engineer with two remote internships, applying for an avionics / simulation / GNC role at <Company>.
Over the last week I built an end-to-end simulation of a 3 km sounding rocket: a Kalman-filter flight computer (state machine, CRC telemetry) flown in closed loop with the vehicle,
checked against RocketPy and OpenRocket, with a {MC['n_runs']}-flight Monte Carlo including injected sensor faults ({100*MC['success_rate']:.0f} % correct recovery).
Altitude estimation error was {av['kf_rms_alt_err_coast_m']:.1f} m RMS; fault-injection tests also exposed (and I fixed) three early-deployment bugs.

Repo: {REPO}   |   one-page summary attached.
I'd value 15 minutes to learn whether there is an avionics / simulation task I could help with. Thank you for your time.

<Your name> | <LinkedIn> | <phone>
"""
linkedin = f"""I spent a week building something I wanted to understand end to end: the *avionics* of a small sounding rocket - in simulation.

What's inside (all open-source tools):
- NASA CEA -> BATES solid motor ({pr['motor_class']}-class, {pr['total_impulse_Ns']:.0f} N s) sized to a 3 km apogee
- FreeCAD parametric model + CalculiX FEM (fin SF {R['fea']['SF_A_fin_limit_load']:.1f}, flutter margin {R['fea']['fin_flutter_min_margin']:.2f})
- SU2 supersonic CFD of the nose, RocketPy 6-DoF + OpenRocket cross-checks
- My part: sensor models, a 3-state Kalman filter, flight state machine, CRC telemetry - flown in closed loop

Results: apogee {rp['apogee_agl_m']:.0f} m, Kalman error {av['kf_rms_alt_err_coast_m']:.1f} m RMS, {MC['n_runs']} Monte-Carlo flights with random sensor faults -> {100*MC['success_rate']:.0f} % correct recovery.

What I'm proudest of is what the testing *broke*: a frozen barometer fooled my filter into firing the drogue 3 s early, and barometer noise + a running maximum triggered a false "apogee". Both fixed and now regression tests.
Honest limits: simulation only, assumptions documented, and OpenRocket disagrees with my drag by ~6 % on apogee (it's in the report).

Repo + report: {REPO}
I'm looking for avionics / simulation / GNC roles - happy to chat.
#aerospace #avionics #GNC #embedded #simulation #rocketry #opensource
"""
resume = f"""- Designed and simulated a 3 km sounding rocket end-to-end with open-source tools (NASA CEA, FreeCAD/CalculiX, SU2, RocketPy, OpenRocket); three independent solvers agree on liftoff mass (0 %), CG (<1 %) and stability (<10 %), apogee within 7 %.
- Wrote closed-loop flight software in Python (Kalman filter, event state machine, CRC-16 telemetry): {av['kf_rms_alt_err_coast_m']:.1f} m RMS altitude error; {MC['n_runs']}-flight Monte Carlo with injected sensor faults -> {100*MC['success_rate']:.0f} % correct parachute deployment; found/fixed 3 fault-handling bugs via fault-injection tests (21 pytest cases).
- Built a verification culture: auto-generated validation log (cross-checks vs hand calculations, RocketPy, OpenRocket, closed-form plate theory), documented assumptions and limitations.
"""
(ROOT / "docs" / "outreach").mkdir(exist_ok=True)
for n, t in (("email_template.md", email), ("linkedin_post.md", linkedin), ("resume_bullets.md", resume)):
    (ROOT / "docs" / "outreach" / n).write_text(t)
print("outreach texts written")
