"""Collects vehicle data for the simulators: CAD mass properties if available, otherwise the analytic budget."""
import json
from pathlib import Path
from . import params as P, mass_budget
ROOT = Path(__file__).resolve().parents[1]

def load_vehicle():
    v = dict(source="analytic mass budget", m_dry=mass_budget.dry_mass_without_propellant(), x_cg_dry=None)
    mp = ROOT / "02_cad" / "mass_properties.json"
    if mp.exists():
        d = json.loads(mp.read_text())
        v.update(source="FreeCAD mass properties", m_dry=d["dry"]["mass_kg"], x_cg_dry=d["dry"]["x_cg_m"],
                 airframe=d["airframe_no_motor"], motor_case=d["motor_case"], loaded=d["loaded"], dry=d["dry"])
    md = ROOT / "01_propulsion" / "motor_design.json"
    v["motor_design"] = json.loads(md.read_text()) if md.exists() else None
    return v
