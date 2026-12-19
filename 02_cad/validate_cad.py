"""Stage 2 validation: CAD mass properties vs the independent analytic mass budget (common/mass_budget.py)."""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from common import mass_budget, params as P
from common.vlog import log_validation
from common.results import update_results

d = json.loads((ROOT / "02_cad" / "mass_properties.json").read_text())
ana = mass_budget.total_structure()
r1 = log_validation("02_CAD", "Structure mass: CAD vs analytic budget", "analytic", ana, "CAD", d["structure_mass_kg"], 3.0, "kg")
an = mass_budget.structure()
r2 = log_validation("02_CAD", "Body tube mass: CAD vs analytic", "analytic", an["body_tube"][0], "CAD", d["per_part"]["BodyTube"]["mass_kg"], 1.0, "kg")
r3 = log_validation("02_CAD", "Fin mass (4x): CAD vs analytic", "analytic", an["fins"][0], "CAD", sum(d["per_part"][f"Fin_{i}"]["mass_kg"] for i in range(1, 5)), 1.0, "kg")
update_results("cad", dict(structure_mass_kg=round(d["structure_mass_kg"], 3), dry_mass_kg=round(d["dry"]["mass_kg"], 3),
                           loaded_mass_kg=round(d["loaded"]["mass_kg"], 3), cg_dry_m=round(d["dry"]["x_cg_m"], 3),
                           cg_loaded_m=round(d["loaded"]["x_cg_m"], 3), Iyy_loaded_kgm2=round(d["loaded"]["Iyy"], 3)))
for r in (r1, r2, r3): print(r["item"], f"{r['diff_pct']:+.2f}%", r["status"])
