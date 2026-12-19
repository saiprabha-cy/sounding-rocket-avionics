"""
SINGLE SOURCE OF TRUTH for the SR-1 sounding-rocket capstone.
All lengths in metres, masses in kg, angles in degrees unless stated.
Axial coordinate x is measured from the nose tip, positive towards the tail.
Every stage (CEA, CAD, trajectory, CFD, FEA, avionics, Monte Carlo) imports this file.
"""
import math

NAME = "SR-1 Kestrel (capstone sounding rocket)"

# ----------------------------------------------------------------- mission
TARGET_APOGEE_AGL_M = 3000.0
APOGEE_TOLERANCE_M = 300.0
PAYLOAD_MASS_KG = 1.0
RAIL_LENGTH_M = 4.0
LAUNCH_ELEVATION_DEG = 87.0          # angle above horizon
MAIN_DEPLOY_ALT_AGL_M = 300.0
NOMINAL_WIND_MS = 3.0                # horizontal, +x direction
LAUNCH_SITE_ELEV_M = 0.0             # keep 0: all altitudes are AGL, ISA sea-level

# ----------------------------------------------------------------- airframe geometry
D_OUT = 0.100
T_WALL = 0.002
D_IN = D_OUT - 2 * T_WALL
R_OUT = D_OUT / 2.0
R_IN = D_IN / 2.0
NOSE_L = 0.350
NOSE_T = 0.002                       # nose shell thickness
BODY_L = 1.650
TOTAL_L = NOSE_L + BODY_L            # 2.000 m
S_REF = math.pi * R_OUT ** 2         # reference area (m^2)
FINENESS = TOTAL_L / D_OUT

# internal stations (x of forward face), thickness, material
BH1_X, BH1_T = 0.800, 0.008          # recovery bulkhead (main chute shock load)
BH2_X, BH2_T = 1.080, 0.008          # recovery bulkhead (drogue)
BH3_X, BH3_T = 1.300, 0.010          # thrust bulkhead
AVBAY_X0, AVBAY_X1 = BH1_X + BH1_T, BH2_X          # avionics bay (coupler)
MOTOR_TUBE_OD, MOTOR_TUBE_T = 0.060, 0.002
MOTOR_TUBE_X0 = BH3_X + BH3_T        # 1.310
MOTOR_TUBE_X1 = TOTAL_L              # aft end flush
CR1_X, CR2_X, CR_T = 1.330, 1.940, 0.010   # centering rings
SHOULDER_L = 0.050                   # nose shoulder length (inside body tube)

# fins (4x trapezoidal, flush at tail)
N_FINS = 4
FIN_ROOT = 0.180
FIN_TIP = 0.060
FIN_SPAN = 0.070
FIN_SWEEP = 0.090                    # leading-edge sweep distance (axial)
FIN_T = 0.003
FIN_LE_ROOT_X = TOTAL_L - FIN_ROOT   # x of fin root leading edge

# ----------------------------------------------------------------- materials (ASSUMED typical values - verify with supplier)
MATERIALS = {
    # name: density kg/m3, E Pa, nu, allowable (yield or design allowable) Pa
    "G10_fiberglass": dict(rho=1850.0, E=18.6e9, nu=0.136, allow=240e6),
    "Al6061_T6":      dict(rho=2700.0, E=68.9e9, nu=0.33,  allow=276e6),
}
AIRFRAME_MAT = "G10_fiberglass"
FIN_MAT = "G10_fiberglass"
BULKHEAD_MAT = "Al6061_T6"

# ----------------------------------------------------------------- lumped masses (kg) and CG (x, m from nose tip)
LUMPED = {
    "payload":       dict(m=PAYLOAD_MASS_KG, x=0.20),
    "avionics":      dict(m=0.45, x=0.5 * (AVBAY_X0 + AVBAY_X1)),
    "recovery_main": dict(m=0.30, x=0.60),
    "recovery_drogue": dict(m=0.15, x=1.20),
    "hardware_misc": dict(m=0.30, x=1.00),   # fasteners, all-thread, eyebolts, wiring
}
MOTOR_CASE_MASS = 0.95               # kg  case + closures + liner + nozzle hardware (aluminium 54 mm class)
MOTOR_CASE_OD = 0.054
MOTOR_LENGTH_MAX = 0.62              # m  that fits the motor bay

# ----------------------------------------------------------------- recovery
CDA_DROGUE = 0.25                    # m^2  (Cd*A)
CDA_MAIN = 2.50

# ----------------------------------------------------------------- propulsion design inputs (APCP solid)
PROPELLANT = dict(AP=0.70, AL=0.15, HTPB=0.15)   # mass fractions
PC_BAR = 50.0                        # design chamber pressure
EPS_EXIT = 6.0                       # nozzle exit/throat area ratio
ETA_CSTAR = 0.96                      # combustion (c*) efficiency
ETA_CF = 0.97                         # nozzle (Cf) efficiency
GRAIN_DENSITY_FRACTION = 0.94        # of theoretical density
PROP_THEORETICAL_DENSITY = 1800.0    # kg/m3

# ----------------------------------------------------------------- avionics
IMU_RATE_HZ = 100.0
BARO_RATE_HZ = 25.0
TELEMETRY_RATE_HZ = 10.0
ACCEL_NOISE_STD = 0.25               # m/s^2 per sample
ACCEL_BIAS_STD = 0.15                # m/s^2 turn-on bias (1 sigma)
GYRO_NOISE_STD = math.radians(0.15)  # rad/s per sample
GYRO_BIAS_STD = math.radians(0.3)    # rad/s turn-on bias (1 sigma)
BARO_NOISE_STD_PA = 12.0             # Pa (about 1 m at low altitude)
GRAVITY = 9.80665

def mat(name):
    return MATERIALS[name]

def fin_area_planform():
    return 0.5 * (FIN_ROOT + FIN_TIP) * FIN_SPAN

# ----------------------------------------------------------------- BATES grain assumptions (ASSUMED - verify with propellant data)
GRAIN_OD = 0.049                     # m  (54 mm case, ~2.5 mm liner)
GRAIN_CORE_D0 = 0.010                # m  initial core diameter
N_GRAINS = 3
BURN_RATE_REF_MS = 0.0060            # m/s at 50 bar (slow-burn APCP)
BURN_RATE_P_REF_BAR = 50.0
BURN_RATE_EXP = 0.35
MOTOR_CASE_ID = 0.0525
MAX_EXPECTED_PRESSURE_BAR = 80.0     # case design pressure
