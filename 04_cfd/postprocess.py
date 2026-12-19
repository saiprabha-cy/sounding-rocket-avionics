"""
Stage 4c - post-process an SU2 surface_flow.csv of the axisymmetric body:
  CD_pressure = (2*pi/Aref) * INTEGRAL Cp * r dr        (nose + cylinder + flat base, derived analytically below)
  CD_friction = (2*pi/Aref) * INTEGRAL Cf_x * r dl      (only if SU2 wrote skin friction, i.e. RANS; else flat-plate correlation)
We do NOT use SU2's own CD for the axisymmetric case (it is a 2-D force per unit depth, not the 3-D body drag).
Derivation: outward-to-fluid normal n=(-dr,dx)/|dl|, dA=2*pi*r*|dl|, dFx=-(p-pinf) n_x dA = (p-pinf) 2*pi*r dr.
"""
import csv, math, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from common import params as P, atmosphere as A

def read_wall(path):
    with open(path) as fh:
        rd = csv.reader(fh); head = [h.strip().strip('"') for h in next(rd)]
        rows = [[float(x) for x in r] for r in rd if r]
    return head, rows

def cd_from_surface(path, mach, h=1500.0, gamma=1.4):
    head, rows = read_wall(path)
    col = {n: i for i, n in enumerate(head)}
    T, pinf, rho, a, mu = A.isa(h)
    qinf = 0.5 * gamma * pinf * mach ** 2
    pts = []
    for r in rows:
        x, y = r[col["x"]], r[col["y"]]
        if "Pressure" in col:
            p = r[col["Pressure"]]
        else:
            rho_, mx, my, E = r[col["Density"]], r[col["Momentum_x"]], r[col["Momentum_y"]], r[col["Energy"]]
            p = (gamma - 1.0) * (E - 0.5 * (mx * mx + my * my) / rho_)
        cfx = r[col["Skin_Friction_Coefficient_x"]] if "Skin_Friction_Coefficient_x" in col else None
        pts.append((x, y, (p - pinf) / qinf, cfx))
    L = P.TOTAL_L
    side = sorted([p for p in pts if p[0] < L - 1e-6], key=lambda t: t[0])
    base = sorted([p for p in pts if p[0] >= L - 1e-6], key=lambda t: -t[1])
    path_pts = side + base
    # pressure drag: segments from nose tip -> base axis
    dp = 0.0; dp_nose = 0.0; dp_base = 0.0; df = 0.0; have_cf = all(p[3] is not None for p in pts)
    for (x0, r0, c0, f0), (x1, r1, c1, f1) in zip(path_pts[:-1], path_pts[1:]):
        cp = 0.5 * (c0 + c1); rm = 0.5 * (r0 + r1); dr = r1 - r0
        seg = cp * rm * dr
        dp += seg
        if x0 >= L - 1e-6: dp_base += seg
        else: dp_nose += seg
        if have_cf:
            df += 0.5 * (f0 + f1) * rm * math.hypot(x1 - x0, dr)
    k = 2.0 * math.pi / P.S_REF
    return dict(cd_pressure=k * dp, cd_pressure_forebody_side=k * dp_nose, cd_pressure_base=k * dp_base,
                cd_friction=(k * df if have_cf else None), n_wall_points=len(pts))

if __name__ == "__main__":
    print(cd_from_surface(sys.argv[1], float(sys.argv[2])))
