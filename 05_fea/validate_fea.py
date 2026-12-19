"""Logs the FEM results into the validation log / results.json (run after fem_analysis_freecad.py)."""
import csv, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from common.vlog import log_validation, log_note
from common.results import update_results

rows = {r["case"]: r for r in csv.DictReader(open(ROOT / "05_fea" / "safety_factors.csv"))}
res = json.loads((ROOT / "05_fea" / "results" / "fea_results.json").read_text())
c = next(r for r in res if r["case"] == "C_verification_plate")
log_validation("05_FEA", "Clamped plate deflection: FEM vs closed form (thin plate + shear)", "analytic", c["analytic_w_mm"], "FEM", c["displacement_max_mm"], 5.0, "mm")
log_validation("05_FEA", "Clamped plate edge stress: FEM vs thin-plate theory", "analytic", c["analytic_edge_stress_MPa"], "FEM von Mises", c["vonmises_max_MPa"], 5.0, "MPa")
for r in res[:2]:
    log_note("05_FEA", f"Safety factor {r['case']}", f"sigma_vm {r['vonmises_max_MPa']:.1f} MPa vs allowable {r['allowable_MPa']:.0f} MPa -> SF {r['safety_factor']:.1f} (requirement >= 2)",
             "PASS" if r["safety_factor"] >= 2 else "FAIL")
update_results("fea", {"SF_" + r["case"]: round(r["safety_factor"], 1) for r in res[:2]})
print("FEA validation logged")
