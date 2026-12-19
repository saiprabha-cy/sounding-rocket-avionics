"""
Empirical drag model, Cd(Mach), referenced to S_REF.  ENGINEERING ESTIMATE (Hoerner / Barrowman style; cross-checked against OpenRocket's Cd in 03_trajectory):
  - turbulent flat-plate skin friction with compressibility correction (body + fins)
  - smooth transonic/supersonic wave-drag humps for nose and fins (calibrated by judgement, NOT by CFD)
  - empirical base drag
The CFD stage (04_cfd) replaces the body terms with SU2 results and keeps the fin terms from here.
"""
import math, csv, os
from . import params as P, profile, atmosphere as A

def _smooth_wave(M, m_cr, m_pk, c_pk, k):
    if M <= m_cr:
        return 0.0
    if M <= m_pk:
        s = (M - m_cr) / (m_pk - m_cr)
        return c_pk * s * s * (3.0 - 2.0 * s)
    return c_pk * (m_pk / M) ** k

def _cf_turb(Re, M):
    Re = max(Re, 1.0e5)
    return 0.455 / (math.log10(Re) ** 2.58) / (1.0 + 0.144 * M * M) ** 0.65

def components(M, h=1500.0):
    """Return dict of drag-coefficient components at Mach M (evaluated at altitude h for Reynolds number)."""
    M = max(M, 0.05)
    T, p, rho, a, mu = A.isa(h)
    V = M * a
    # ---- body friction
    Re_b = rho * V * P.TOTAL_L / mu
    ff = 1.0 + 60.0 / P.FINENESS ** 3 + P.FINENESS / 400.0
    cd_fric_body = _cf_turb(Re_b, M) * profile.body_wetted_area() / P.S_REF * ff
    # ---- fin friction
    c_mean = 0.5 * (P.FIN_ROOT + P.FIN_TIP)
    Re_f = rho * V * c_mean / mu
    s_wet_fin = P.N_FINS * 2.0 * P.fin_area_planform() * (1.0 + 2.0 * P.FIN_T / c_mean)
    cd_fric_fin = _cf_turb(Re_f, M) * s_wet_fin / P.S_REF * 1.04      # 1.04 = interference allowance
    # ---- fin edge pressure drag: blunt (flat) leading edge, swept by sweep angle, plus blunt trailing-edge base drag
    lam_le = math.atan2(P.FIN_SWEEP, P.FIN_SPAN)
    a_edge = P.N_FINS * P.FIN_T * P.FIN_SPAN
    cd_fin_edge = a_edge * (0.8 * math.cos(lam_le) ** 2 + 0.2) / P.S_REF
    # ---- wave drag
    cd_wave_nose = _smooth_wave(M, 0.85, 1.10, 0.090, 0.9)
    cd_wave_fin = _smooth_wave(M, 0.88, 1.15, 0.060, 1.0)
    # ---- base drag (power-off)
    cd_base = (0.12 + 0.13 * M * M) if M < 1.0 else 0.25 / M
    # (power-on flight removes most of this term, see cd_total)
    return dict(mach=M, body_friction=cd_fric_body, fin_friction=cd_fric_fin, fin_edge=cd_fin_edge,
                nose_wave=cd_wave_nose, fin_wave=cd_wave_fin, base=cd_base)

def cd_total(M, powered=False, h=1500.0, cfd=None):
    """Total Cd. If cfd (callable M->cd_body) is given, it replaces body friction + nose wave + base."""
    c = components(M, h)
    if cfd is not None:
        body = cfd(M)
    else:
        body = c["body_friction"] + c["nose_wave"] + c["base"]
    fins = c["fin_friction"] + c["fin_wave"] + c["fin_edge"]
    cd = body + fins
    if powered:   # exhaust plume fills the wake -> remove most of the base drag
        cd -= 0.8 * c["base"]       # base drag is part of the body term in both cases
    return cd

def load_cfd_curve(path):
    """Read 04_cfd/cd_vs_mach.csv (column mach, cd_body_cfd) -> callable with linear interpolation."""
    if not os.path.exists(path):
        return None
    rows = []
    with open(path) as f:
        for r in csv.DictReader(f):
            try:
                rows.append((float(r["mach"]), float(r["cd_body_cfd"])))
            except (KeyError, ValueError):
                continue
    if len(rows) < 2:
        return None
    rows.sort()
    xs = [r[0] for r in rows]; ys = [r[1] for r in rows]
    def f(M):
        if M <= xs[0]: return ys[0]
        if M >= xs[-1]: return ys[-1]
        for i in range(1, len(xs)):
            if M <= xs[i]:
                t = (M - xs[i-1]) / (xs[i] - xs[i-1])
                return ys[i-1] + t * (ys[i] - ys[i-1])
    return f

def make_table(cfd=None, mach_max=2.5, n=126):
    """Pre-tabulated (mach list, cd_off list, cd_on list) for fast simulation."""
    ms = [mach_max * i / (n - 1) for i in range(n)]
    off = [cd_total(m, False, cfd=cfd) for m in ms]
    on = [cd_total(m, True, cfd=cfd) for m in ms]
    return ms, off, on
