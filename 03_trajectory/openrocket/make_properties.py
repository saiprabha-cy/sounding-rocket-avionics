"""Writes sr1.properties (all geometry/mass inputs for the OpenRocket builder) from common/params.py + CAD results."""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from common import params as P
from common.vehicle import load_vehicle

def main():
    v = load_vehicle(); md = v["motor_design"]
    L = {}
    L.update(NOSE_L=P.NOSE_L, NOSE_T=P.NOSE_T, R_OUT=P.R_OUT, T_WALL=P.T_WALL, BODY_L=P.BODY_L, SHOULDER_L=P.SHOULDER_L,
             SHOULDER_R=P.R_IN - 0.0002, R_IN=P.R_IN, BH1_X=P.BH1_X, BH1_T=P.BH1_T, BH2_X=P.BH2_X, BH2_T=P.BH2_T, BH3_X=P.BH3_X, BH3_T=P.BH3_T,
             MT_OD=P.MOTOR_TUBE_OD, MT_T=P.MOTOR_TUBE_T, MT_L=P.TOTAL_L - P.MOTOR_TUBE_X0, CR1_X=P.CR1_X, CR2_X=P.CR2_X, CR_T=P.CR_T,
             N_FINS=P.N_FINS, FIN_ROOT=P.FIN_ROOT, FIN_TIP=P.FIN_TIP, FIN_SPAN=P.FIN_SPAN, FIN_SWEEP=P.FIN_SWEEP, FIN_T=P.FIN_T,
             RHO_G10=P.mat("G10_fiberglass")["rho"], RHO_AL=P.mat("Al6061_T6")["rho"],
             CDA_DROGUE=P.CDA_DROGUE, CDA_MAIN=P.CDA_MAIN, MAIN_ALT=P.MAIN_DEPLOY_ALT_AGL_M,
             RAIL_L=P.RAIL_LENGTH_M, TILT_DEG=90.0 - P.LAUNCH_ELEVATION_DEG, WIND=P.NOMINAL_WIND_MS, TOP_OF_BODY=P.NOSE_L,
             MOTOR_ENG=str(ROOT / "01_propulsion" / "capstone_K.eng"))
    for k, d in P.LUMPED.items():
        L["M_" + k] = d["m"]; L["X_" + k] = d["x"]
    out = ROOT / "03_trajectory" / "openrocket" / "sr1.properties"
    out.write_text("\n".join(f"{k}={v}" for k, v in L.items()) + "\n"); print("wrote", out)

if __name__ == "__main__":
    main()
