"""Barrowman (1967) subsonic stability: CN_alpha and centre of pressure. Independent cross-check for RocketPy / OpenRocket."""
import math
from . import params as P

def barrowman(fin_root=None, fin_tip=None, span=None, sweep=None, fin_x=None, n=None, d=None, nose_l=None):
    fin_root = P.FIN_ROOT if fin_root is None else fin_root
    fin_tip = P.FIN_TIP if fin_tip is None else fin_tip
    span = P.FIN_SPAN if span is None else span
    sweep = P.FIN_SWEEP if sweep is None else sweep
    fin_x = P.FIN_LE_ROOT_X if fin_x is None else fin_x
    n = P.N_FINS if n is None else n
    d = P.D_OUT if d is None else d
    nose_l = P.NOSE_L if nose_l is None else nose_l
    R = d / 2
    cn_nose = 2.0; x_nose = 0.466 * nose_l                # tangent ogive
    # mid-chord line length
    lf = math.sqrt(span ** 2 + (sweep + 0.5 * fin_tip - 0.5 * fin_root) ** 2)
    cn_fin = (4 * n * (span / d) ** 2) / (1 + math.sqrt(1 + (2 * lf / (fin_root + fin_tip)) ** 2))
    cn_fin *= (1 + R / (span + R))                         # fin-body interference
    x_fin = fin_x + sweep * (fin_root + 2 * fin_tip) / (3 * (fin_root + fin_tip)) \
        + (fin_root + fin_tip - fin_root * fin_tip / (fin_root + fin_tip)) / 6.0
    cn = cn_nose + cn_fin
    xcp = (cn_nose * x_nose + cn_fin * x_fin) / cn
    return dict(cn_alpha=cn, cn_alpha_fins=cn_fin, x_cp=xcp)

def static_margin(x_cg, **kw):
    b = barrowman(**kw)
    return (b["x_cp"] - x_cg) / (kw.get("d") or P.D_OUT), b
