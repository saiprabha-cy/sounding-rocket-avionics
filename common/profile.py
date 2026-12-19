"""Outer-mold-line (OML) of the rocket: tangent ogive nose + cylinder + flat base.
Used by the CAD script, the CFD mesher and the drag model, so geometry can never diverge."""
import math
from . import params as P

def ogive_radius(x, L=None, R=None):
    """Tangent-ogive radius at distance x from the tip."""
    L = P.NOSE_L if L is None else L
    R = P.R_OUT if R is None else R
    rho = (R * R + L * L) / (2.0 * R)
    x = min(max(x, 0.0), L)
    val = rho * rho - (L - x) ** 2
    return math.sqrt(max(val, 0.0)) + R - rho

def oml_points(n_nose=60):
    """Ordered (x, r) from nose tip along the body to the base corner, then base centre."""
    pts = [(P.NOSE_L * (i / n_nose), ogive_radius(P.NOSE_L * (i / n_nose))) for i in range(n_nose + 1)]
    pts[0] = (0.0, 0.0)
    pts.append((P.TOTAL_L, P.R_OUT))
    return pts

def nose_wetted_area(n=400):
    s = 0.0
    for i in range(n):
        x0, x1 = P.NOSE_L * i / n, P.NOSE_L * (i + 1) / n
        r0, r1 = ogive_radius(x0), ogive_radius(x1)
        s += math.pi * (r0 + r1) * math.hypot(x1 - x0, r1 - r0)
    return s

def body_wetted_area():
    return nose_wetted_area() + 2 * math.pi * P.R_OUT * P.BODY_L
