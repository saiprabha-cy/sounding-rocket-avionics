"""International Standard Atmosphere (0-20 km) with simple helpers."""
import math

G0 = 9.80665
R_AIR = 287.058
GAMMA = 1.4
T0, P0, RHO0 = 288.15, 101325.0, 1.225
LAPSE = -0.0065

def isa(h):
    """h = geometric altitude (m, ASL). Returns (T, P, rho, a, mu)."""
    h = max(-500.0, min(h, 11000.0)) if h < 11000.0 else h
    if h <= 11000.0:
        T = T0 + LAPSE * h
        P = P0 * (T / T0) ** (-G0 / (LAPSE * R_AIR))
    else:
        T = 216.65
        P11 = P0 * (216.65 / T0) ** (-G0 / (LAPSE * R_AIR))
        P = P11 * math.exp(-G0 * (h - 11000.0) / (R_AIR * T))
    rho = P / (R_AIR * T)
    a = math.sqrt(GAMMA * R_AIR * T)
    mu = 1.458e-6 * T ** 1.5 / (T + 110.4)          # Sutherland
    return T, P, rho, a, mu

def pressure_to_altitude(p):
    """Invert ISA troposphere: pressure (Pa) -> altitude (m)."""
    if p <= 0.0:
        return 0.0
    return (T0 / LAPSE) * ((p / P0) ** (-LAPSE * R_AIR / G0) - 1.0)
