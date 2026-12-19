"""Generate the standalone (paste-able) FreeCAD scripts from the templates by embedding common/params.py values.
Run this whenever you change common/params.py or the motor design:   python scripts/sync_freecad_scripts.py"""
import json, sys, pprint
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from common import params as P

def build_params():
    d = {k: getattr(P, k) for k in (
        "R_OUT R_IN NOSE_L NOSE_T TOTAL_L BODY_L SHOULDER_L BH1_X BH1_T BH2_X BH2_T BH3_X BH3_T MOTOR_TUBE_OD MOTOR_TUBE_T "
        "MOTOR_TUBE_X0 CR1_X CR2_X CR_T N_FINS FIN_ROOT FIN_TIP FIN_SPAN FIN_SWEEP FIN_T FIN_LE_ROOT_X AIRFRAME_MAT FIN_MAT "
        "BULKHEAD_MAT MATERIALS LUMPED MOTOR_CASE_MASS MOTOR_CASE_OD N_GRAINS GRAIN_OD MAIN_DEPLOY_ALT_AGL_M".split())}
    md = ROOT / "01_propulsion" / "motor_design.json"
    m = json.loads(md.read_text()) if md.exists() else {}
    d["MOTOR_LENGTH_EST"] = m.get("motor_length_estimate_m", 0.5)
    d["PROP_MASS"] = m.get("propellant_mass_kg", 1.14)
    d["GRAIN_LENGTH"] = m.get("grain_length_m", 0.125)
    res = ROOT / "results" / "results.json"
    q = 0.0; thrust = 0.0
    if res.exists():
        r = json.loads(res.read_text())
        q = r.get("trajectory_sim2d", {}).get("max_q_Pa", 55000.0)
        thrust = r.get("propulsion", {}).get("max_thrust_N", 1000.0)
    d["MAX_Q_PA"] = q or 55000.0
    d["MAX_THRUST_N"] = thrust or 1000.0
    return d

def inject(template, target):
    src = (ROOT / template).read_text()
    block = "PARAMS = " + pprint.pformat(build_params(), width=110, sort_dicts=True)
    out = src.replace("# @@PARAMS@@   (auto-generated from common/params.py by scripts/sync_freecad_scripts.py)",
                      "# ---- parameters (auto-generated from common/params.py; edit common/params.py then re-run sync script) ----\n" + block)
    assert "@@PARAMS@@" not in out
    (ROOT / target).write_text(out)
    print("wrote", target)

if __name__ == "__main__":
    for tpl, tgt in (("02_cad/_template_build_rocket_cad.py", "02_cad/build_rocket_cad.py"),
                     ("05_fea/_template_fem_analysis.py", "05_fea/fem_analysis_freecad.py")):
        if (ROOT / tpl).exists():
            inject(tpl, tgt)
