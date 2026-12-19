"""Analytic structural mass budget (independent of CAD) -> used to validate the CAD mass properties."""
import math
from . import params as P, profile

def _shell_nose():
    n = 2000
    m = 0.0; mx = 0.0
    rho = P.mat(P.AIRFRAME_MAT)["rho"]
    for i in range(n):
        x0, x1 = P.NOSE_L * i / n, P.NOSE_L * (i + 1) / n
        r0, r1 = profile.ogive_radius(x0), profile.ogive_radius(x1)
        dA = math.pi * (r0 + r1) * math.hypot(x1 - x0, r1 - r0)
        dm = dA * P.NOSE_T * rho
        m += dm; mx += dm * 0.5 * (x0 + x1)
    return m, mx / m

def structure():
    """dict name -> (mass kg, x_cg m)"""
    g10 = P.mat(P.AIRFRAME_MAT)["rho"]; al = P.mat(P.BULKHEAD_MAT)["rho"]; fin = P.mat(P.FIN_MAT)["rho"]
    d = {}
    d["nose_shell"] = _shell_nose()
    rs_o, rs_i = P.R_IN - 0.0002, P.R_IN - 0.0002 - 0.002
    d["nose_shoulder"] = (math.pi * (rs_o**2 - rs_i**2) * P.SHOULDER_L * g10, P.NOSE_L + 0.5 * P.SHOULDER_L)
    d["body_tube"] = (math.pi * (P.R_OUT**2 - P.R_IN**2) * P.BODY_L * g10, P.NOSE_L + 0.5 * P.BODY_L)
    for k, (x, t) in dict(BH1=(P.BH1_X, P.BH1_T), BH2=(P.BH2_X, P.BH2_T), BH3=(P.BH3_X, P.BH3_T)).items():
        d["bulkhead_" + k] = (math.pi * P.R_IN**2 * t * al, x + 0.5 * t)
    rmt_o = P.MOTOR_TUBE_OD / 2; rmt_i = rmt_o - P.MOTOR_TUBE_T
    L_mt = P.MOTOR_TUBE_X1 - P.MOTOR_TUBE_X0
    d["motor_tube"] = (math.pi * (rmt_o**2 - rmt_i**2) * L_mt * g10, P.MOTOR_TUBE_X0 + 0.5 * L_mt)
    for k, x in dict(CR1=P.CR1_X, CR2=P.CR2_X).items():
        d["centering_" + k] = (math.pi * (P.R_IN**2 - rmt_o**2) * P.CR_T * g10, x + 0.5 * P.CR_T)
    d["fins"] = (P.N_FINS * P.fin_area_planform() * P.FIN_T * fin,
                 P.FIN_LE_ROOT_X + 0.45 * P.FIN_ROOT)  # approx centroid
    return d

def total_structure():
    d = structure()
    return sum(v[0] for v in d.values())

def total_lumped():
    return sum(v["m"] for v in P.LUMPED.values())

def dry_mass_without_propellant():
    return total_structure() + total_lumped() + P.MOTOR_CASE_MASS
