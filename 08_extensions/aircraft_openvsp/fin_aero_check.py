"""
Stage 8b - fin / small-wing aerodynamics with a compact vortex-lattice method (stand-in for OpenVSP-VSPAERO / XFLR5 / AVL).
  1. validates the VLM on a rectangular wing (AR=5, lifting-line/theory ~ 4.3-4.5 per rad)
  2. computes CL_alpha of the SR-1 fin (fin + mirror image = body acts as a reflection plane) and compares with
     Helmbold (low-AR) and Barrowman (with body interference).
Planar horseshoe-vortex VLM, incompressible, no sweep correction beyond geometry, 6 chordwise x 16 spanwise panels (full wing).
"""
import json, math, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from common import params as P, stability
from common.results import update_results
from common.vlog import log_validation

def vlm_cl_alpha(xle, chord, ys, nc=6, ns=16):
    """Wing defined by a function: for span station y -> (x_leading_edge, chord). Returns (CLalpha per rad, area, AR)."""
    b2 = ys[1]                                     # full span half-width: ys = (y_min, y_max)
    yv = np.linspace(ys[0], ys[1], ns + 1)
    # panel corner coordinates (planar, z = 0)
    X = np.zeros((nc + 1, ns + 1)); Y = np.zeros((nc + 1, ns + 1))
    for j, y in enumerate(yv):
        x0, c = xle(y), chord(y)
        X[:, j] = x0 + c * np.linspace(0, 1, nc + 1); Y[:, j] = y
    n = nc * ns
    cp = np.zeros((n, 3)); A = np.zeros((n, 3)); B = np.zeros((n, 3)); area = 0.0
    k = 0
    for i in range(nc):
        for j in range(ns):
            # bound vortex at 1/4 panel chord, control point at 3/4 panel chord (mid-span)
            xa = lambda jj: X[i, jj] + 0.25 * (X[i + 1, jj] - X[i, jj])
            xc = lambda jj: X[i, jj] + 0.75 * (X[i + 1, jj] - X[i, jj])
            A[k] = [xa(j), Y[i, j], 0]; B[k] = [xa(j + 1), Y[i, j + 1], 0]
            cp[k] = [0.5 * (xc(j) + xc(j + 1)), 0.5 * (Y[i, j] + Y[i, j + 1]), 0]
            area += 0.5 * ((X[i + 1, j] - X[i, j]) + (X[i + 1, j + 1] - X[i, j + 1])) * (Y[i, j + 1] - Y[i, j]); k += 1
    def seg(P1, P2, Q):                                # Biot-Savart of a finite segment (unit circulation)
        r1, r2 = Q - P1, Q - P2; cr = np.cross(r1, r2); n2 = np.dot(cr, cr)
        if n2 < 1e-14: return np.zeros(3)
        r0 = P2 - P1
        return cr / (4 * math.pi * n2) * np.dot(r0, r1 / np.linalg.norm(r1) - r2 / np.linalg.norm(r2))
    far = 1e3
    M = np.zeros((n, n))
    for i in range(n):
        for j in range(n):
            Aj, Bj = A[j], B[j]
            Ainf = Aj + np.array([far, 0, 0]); Binf = Bj + np.array([far, 0, 0])
            v = seg(Ainf, Aj, cp[i]) + seg(Aj, Bj, cp[i]) + seg(Bj, Binf, cp[i])
            M[i, j] = v[2]
    gamma = np.linalg.solve(M, -np.ones(n))            # alpha = 1 rad: V = 1, normal-wash condition  w + alpha = 0
    dy = (B[:, 1] - A[:, 1])
    L = float(np.sum(gamma * dy))                      # rho = V = 1  ->  L = rho V sum(Gamma dy)
    cla = 2 * L / area
    return cla, area, (ys[1] - ys[0]) ** 2 / area

def main():
    # 1. validation: rectangular wing AR 5 (half span 2.5, chord 1)
    cla_rect, A_r, AR_r = vlm_cl_alpha(lambda y: 0.0, lambda y: 1.0, (-2.5, 2.5))
    ref_rect = 2 * math.pi * AR_r / (2 + math.sqrt(4 + AR_r ** 2))   # Helmbold: the correct low/moderate-AR formula for a RECTANGULAR wing (4.25)
    log_validation("08_EXT", "VLM rectangular wing AR=5 CLalpha vs Helmbold", "Helmbold", ref_rect, "VLM", cla_rect, 5.0, "/rad")
    # 2. SR-1 fin + mirror image about the body surface
    b, cr, ct, sw = P.FIN_SPAN, P.FIN_ROOT, P.FIN_TIP, P.FIN_SWEEP
    def xle(y): return abs(y) / b * sw
    def chord(y): return cr + (ct - cr) * abs(y) / b
    cla_fin, A_full, AR_full = vlm_cl_alpha(xle, chord, (-b, b), nc=6, ns=16)
    A_fin = P.fin_area_planform(); AR_single = b * b / A_fin; AR_eff = 2 * AR_single
    helm_single = 2 * math.pi * AR_single / (2 + math.sqrt(4 + AR_single ** 2))
    helm_eff = 2 * math.pi * AR_eff / (2 + math.sqrt(4 + AR_eff ** 2))
    br = stability.barrowman()
    # Barrowman's total fin CNalpha counts N/2 'fully loaded' fins (cos^2 averaging) and includes the body-interference factor (1+R/(s+R));
    # divide both out to get the lift of ONE fully loaded fin alone, referenced to its own area -> comparable with the VLM.
    R_ = P.D_OUT / 2
    cla_barrowman = br["cn_alpha_fins"] / (P.N_FINS / 2.0) * P.S_REF / A_fin / (1 + R_ / (b + R_))
    out = dict(fin_AR_single=AR_single, fin_AR_with_reflection=AR_eff, CLalpha_VLM_per_rad=cla_fin, CLalpha_Helmbold_AR_eff=helm_eff,
               CLalpha_Helmbold_AR_single=helm_single, CLalpha_Barrowman_fin_alone=cla_barrowman)
    (ROOT / "08_extensions" / "aircraft_openvsp" / "fin_aero_summary.json").write_text(json.dumps(out, indent=2))
    update_results("fin_aero", {k: round(v, 3) for k, v in out.items()})
    log_validation("08_EXT", "Fin CLalpha (with reflection): VLM vs Helmbold", "Helmbold", helm_eff, "VLM", cla_fin, 15.0, "/rad")
    log_validation("08_EXT", "Fin CLalpha (fin alone): Barrowman vs VLM", "VLM", cla_fin, "Barrowman", cla_barrowman, 10.0, "/rad")
    for k, v in out.items(): print(f"{k:42s} {v:.3f}")

if __name__ == "__main__":
    main()
