"""
Stage 5b - fin flutter boundary (NACA TN D-4197, Martin 1958 - the standard hobby-rocketry flutter estimate)
    V_f = a * sqrt( G / ( 1.337 * AR^3 * P * (lambda + 1) / ( 2 * (AR + 2) * (t/c)^3 ) ) )
AR = b^2 / S (exposed fin), lambda = tip/root chord, t/c = thickness / root chord, P = static pressure, a = speed of sound.
Evaluated along the simulated trajectory; reports the minimum flutter margin V_f / V.
Shear modulus of G10 is ASSUMED 4 GPa (through-thickness-ish, conservative; in-plane isotropic estimate would be ~8 GPa).
"""
import csv, json, math, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from common import params as P, atmosphere as A
from common.results import update_results
from common.vlog import log_note

G_FIN = 4.0e9

def flutter_speed(h, G=G_FIN):
    T, p, rho, a, mu = A.isa(h)
    S = P.fin_area_planform(); AR = P.FIN_SPAN ** 2 / S
    lam = P.FIN_TIP / P.FIN_ROOT; tc = P.FIN_T / P.FIN_ROOT
    denom = 1.337 * AR ** 3 * p * (lam + 1.0) / (2.0 * (AR + 2.0) * tc ** 3)
    return a * math.sqrt(G / denom)

def main():
    f = ROOT / "03_trajectory" / "outputs" / "sim2d_flight_empirical.csv"
    rows = list(csv.DictReader(open(f)))
    worst = (1e9, None, None, None)
    for r in rows:
        t, z, vx, vz = float(r["t_s"]), float(r["z_agl_m"]), float(r["vx"]), float(r["vz"])
        if t > 40: break
        T, p, rho, a, mu = A.isa(max(z, 0.0))
        v = math.hypot(vx - P.NOMINAL_WIND_MS, vz)
        if v < 20: continue
        m = flutter_speed(max(z, 0.0)) / v
        if m < worst[0]: worst = (m, t, z, v)
    margin, t, z, v = worst
    # sensitivity: halve the shear modulus
    log_note("05_FEA", "Fin flutter (Martin/NACA TN D-4197), min V_f/V along trajectory",
             f"min margin {margin:.1f} at t={t:.1f} s, h={z:.0f} m, V={v:.0f} m/s (requirement >= 1.5)", "PASS" if margin >= 1.5 else "FAIL")
    update_results("fea", dict(fin_flutter_min_margin=round(margin, 2), fin_flutter_at_t_s=round(t, 1), fin_flutter_speed_ms=round(flutter_speed(z), 0)))
    print(f"fin flutter: V_f={flutter_speed(z):.0f} m/s vs V={v:.0f} m/s at h={z:.0f} m -> margin {margin:.2f}")

if __name__ == "__main__":
    main()
