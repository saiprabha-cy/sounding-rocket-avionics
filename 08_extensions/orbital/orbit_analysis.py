"""
Stage 8a - 'Why is this a sounding rocket and not a launcher?'  Orbital mechanics sanity numbers (pure python, no GMAT needed):
  * delta-v this rocket actually delivers (Tsiolkovsky) vs what a 400 km orbit needs
  * mass ratio a single stage would need
  * Hohmann transfer 400 km LEO -> GEO, orbital period, J2 nodal regression
Outputs 08_extensions/orbital/orbital_summary.json and delta_v_budget.png
"""
import json, math, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from common import params as P
from common.results import update_results

MU = 3.986004418e14; RE = 6378137.0; J2 = 1.08263e-3; G0 = 9.80665

def circ_v(r): return math.sqrt(MU / r)
def hohmann(r1, r2):
    a = 0.5 * (r1 + r2)
    dv1 = math.sqrt(MU / r1) * (math.sqrt(2 * r2 / (r1 + r2)) - 1)
    dv2 = math.sqrt(MU / r2) * (1 - math.sqrt(2 * r1 / (r1 + r2)))
    return dv1, dv2, 2 * math.pi * math.sqrt(a ** 3 / MU) / 2
def nodal_regression_deg_per_day(a, inc_deg, e=0.0):
    n = math.sqrt(MU / a ** 3)
    return math.degrees(-1.5 * J2 * (RE / (a * (1 - e * e))) ** 2 * n * math.cos(math.radians(inc_deg))) * 86400

def main():
    md = json.loads((ROOT / "01_propulsion" / "motor_design.json").read_text())
    cad = json.loads((ROOT / "02_cad" / "mass_properties.json").read_text())
    m0 = cad["loaded"]["mass_kg"]; mf = cad["dry"]["mass_kg"]; isp = md["delivered_isp_s"]
    dv_ideal = isp * G0 * math.log(m0 / mf)
    r_leo = RE + 400e3; r_geo = 42164e3
    v_orb = circ_v(r_leo); v_rot = 465.1 * math.cos(math.radians(13.0))    # Earth rotation bonus at ~13 deg latitude (Kanchipuram-ish)
    losses = 1500.0                                                          # typical gravity + drag + steering losses to LEO (m/s)
    dv_req = v_orb - v_rot + losses
    mr_needed = math.exp(dv_req / (280.0 * G0))
    dv1, dv2, t_half = hohmann(r_leo, r_geo)
    out = dict(rocket_isp_s=isp, mass_ratio_this_rocket=m0 / mf, ideal_dv_this_rocket_ms=dv_ideal,
               leo_400km_circular_velocity_ms=v_orb, earth_rotation_bonus_ms=v_rot, estimated_dv_required_to_LEO_ms=dv_req,
               single_stage_mass_ratio_needed_isp280=mr_needed, propellant_fraction_needed=1 - 1 / mr_needed,
               ratio_required_to_available=dv_req / dv_ideal, hohmann_leo400_to_geo_dv1_ms=dv1, hohmann_dv2_ms=dv2, hohmann_total_ms=dv1 + dv2,
               hohmann_transfer_time_h=t_half / 3600, leo_period_min=2 * math.pi * math.sqrt(r_leo ** 3 / MU) / 60,
               nodal_regression_sso_like_deg_day=nodal_regression_deg_per_day(r_leo, 97.0), nodal_regression_28p5deg_deg_day=nodal_regression_deg_per_day(r_leo, 28.5))
    (ROOT / "08_extensions" / "orbital" / "orbital_summary.json").write_text(json.dumps(out, indent=2))
    update_results("orbital_extension", {k: round(v, 2) for k, v in out.items() if k in ("ideal_dv_this_rocket_ms", "estimated_dv_required_to_LEO_ms", "ratio_required_to_available", "single_stage_mass_ratio_needed_isp280", "hohmann_total_ms")})
    for k, v in out.items(): print(f"{k:42s} {v:,.2f}")
    try:
        import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(7, 3.8))
        names = ["SR-1 (ideal dv)", "to 400 km LEO", "LEO -> GEO (Hohmann)"]; vals = [dv_ideal, dv_req, dv1 + dv2]
        ax.barh(names, vals, color=["#2c7a4b", "#3b6ea5", "#8e5ea2"]); ax.set_xlabel("delta-v [m/s]"); ax.grid(axis="x", alpha=.3)
        for i, v in enumerate(vals): ax.text(v + 80, i, f"{v:,.0f}", va="center")
        fig.tight_layout(); fig.savefig(ROOT / "08_extensions" / "orbital" / "delta_v_budget.png", dpi=140)
    except Exception as e:
        print("plot skipped", e)

if __name__ == "__main__":
    main()
