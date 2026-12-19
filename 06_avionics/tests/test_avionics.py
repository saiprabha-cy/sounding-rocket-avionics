"""pytest suite: unit tests + failure-mode (fault-injection) tests of the flight software.   Run:  pytest 06_avionics/tests -q"""
import math, random
import pytest
import telemetry as tm
from kalman import AltitudeKF, PitchEstimator
from state_machine import FlightStateMachine, PAD, BOOST, COAST, DROGUE, MAIN, LANDED
from run_avionics_in_loop import fly

G = 9.80665

# ----------------------------------------------------------------------------- telemetry
def test_packet_roundtrip():
    pkt = tm.encode(7, 12.345, COAST, 1234.56, -45.67, 2.5 * G, 90123.0, flags=3)
    assert len(pkt) == tm.PACKET_LEN == 24
    d = tm.decode(pkt)
    assert d["seq"] == 7 and d["state"] == COAST and d["flags"] == 3
    assert d["alt_m"] == pytest.approx(1234.56, abs=0.01) and d["vel_ms"] == pytest.approx(-45.67, abs=0.01)
    assert d["accel_g"] == pytest.approx(2.5, abs=0.001)

def test_crc_detects_every_single_bit_error():
    pkt = tm.encode(1, 1.0, BOOST, 100.0, 50.0, 3 * G, 100000.0)
    for byte in range(len(pkt)):
        for bit in range(8):
            b = bytearray(pkt); b[byte] ^= 1 << bit
            assert tm.decode(bytes(b)) is None, f"undetected error at byte {byte} bit {bit}"

def test_packet_clipping_does_not_crash():
    d = tm.decode(tm.encode(0, 0, 0, 1e9, 1e6, 1e6, 1e12))
    assert d is not None

# ----------------------------------------------------------------------------- estimator
def test_pitch_calibration_on_pad_87deg():
    th0 = math.radians(87.0); pe = PitchEstimator(); rng = random.Random(3)
    for _ in range(200):
        pe.calibrate_sample(G * math.sin(th0) + rng.gauss(0, 0.25), G * math.cos(th0) + rng.gauss(0, 0.25), rng.gauss(0, 0.003))
    assert math.degrees(pe.theta) == pytest.approx(87.0, abs=1.0)

def test_kalman_tracks_constant_acceleration_with_baro():
    kf = AltitudeKF(); rng = random.Random(5); dt = 0.01; h = v = 0.0; a = 20.0
    for k in range(1, 501):
        h += v * dt + 0.5 * a * dt * dt; v += a * dt
        kf.predict(a + rng.gauss(0, 0.25) + 0.1, dt)               # 0.1 m/s^2 bias
        if k % 4 == 0: kf.update_baro(h + rng.gauss(0, 1.0))
    assert abs(kf.h - h) < 3.0 and abs(kf.v - v) < 2.0

def test_kalman_estimates_accelerometer_bias():
    kf = AltitudeKF(); rng = random.Random(9); dt = 0.01
    for k in range(1, 3001):                                        # hovering at 100 m, biased accelerometer
        kf.predict(0.3 + rng.gauss(0, 0.2), dt)
        if k % 4 == 0: kf.update_baro(100.0 + rng.gauss(0, 1.0))
    assert kf.b == pytest.approx(0.3, abs=0.15)

# ----------------------------------------------------------------------------- state machine (synthetic inputs)
def _feed(sm, t0, t1, f_ax, h, v, hb=None, dt=0.01):
    t = t0
    while t < t1:
        sm.update(t, f_ax, h, v, h if hb is None else hb); t += dt
    return t

def test_state_sequence_and_lockout():
    sm = FlightStateMachine()
    t = _feed(sm, 0, 1, G, 0, 0); assert sm.state == PAD
    t = _feed(sm, t, t + 0.3, 5 * G, 5, 20); assert sm.state == BOOST
    t = _feed(sm, t, t + 2.0, 5 * G, 50, 100)
    t = _feed(sm, t, t + 0.3, -1.0, 400, 150); assert sm.state == COAST
    # negative velocity immediately after burnout must NOT fire the drogue (lockout)
    t = _feed(sm, t, t + 0.5, -1.0, 400, -5.0); assert sm.state == COAST and not sm.cmd_drogue
    t = _feed(sm, t, t + 8.0, -1.0, 800, 50.0); assert sm.state == COAST
    t = _feed(sm, t, t + 0.5, -1.0, 3000, -1.0); assert sm.state == DROGUE and sm.cmd_drogue
    t = _feed(sm, t, t + 1.0, -1.0, 600, -25.0); assert sm.state == DROGUE and not sm.cmd_main
    t = _feed(sm, t, t + 0.5, -1.0, 250, -25.0); assert sm.state == MAIN and sm.cmd_main
    t = _feed(sm, t, t + 4.0, G, 5, 0.0); assert sm.state == LANDED

def test_fallback_timer_deploys_drogue_if_estimator_is_dead():
    sm = FlightStateMachine(fallback_apogee_s=30.0)
    t = _feed(sm, 0, 0.3, 5 * G, 5, 20); t = _feed(sm, t, t + 2.0, 5 * G, 50, 100); t = _feed(sm, t, t + 0.3, -1, 400, 150)
    t = _feed(sm, t, 31.0, -1.0, 1000, +80.0, hb=1000)          # velocity estimate stuck positive, baro flat -> only the timer can save us
    assert sm.state == DROGUE and sm.drogue_reason == "fallback_timer"

# ----------------------------------------------------------------------------- closed-loop flights
def test_nominal_flight_succeeds():
    m = fly(seed=1)
    assert m["success"] and m["landed_state"]
    assert m["kf_rms_alt_err_coast_m"] < 3.0
    assert m["ground_apogee_m"] == pytest.approx(m["apogee_true_m"], abs=15.0)

def test_baro_dropout_during_coast():
    m = fly(seed=2, baro_dropout=(8.0, 20.0))                       # 12 s of frozen barometer
    assert m["success"]

def test_accelerometer_failure_in_coast_still_recovers():
    m = fly(seed=3, accel_fail_after=12.0)                          # accelerometer freezes 12 s after power-up (in coast)
    assert m["drogue_delay_after_apogee_s"] < 6.0                   # baro-drop / fallback path must still deploy near apogee
    assert m["landing_speed_ms"] < 9.5

def test_transonic_baro_glitch_does_not_cause_early_deployment():
    m = fly(seed=4, transonic_glitch=True, thrust_scale=1.1)
    assert m["drogue_delay_after_apogee_s"] > -3.0 and m["drogue_airspeed_ms"] < 40.0

def test_strong_wind_and_low_thrust():
    m = fly(seed=5, wind=8.0, thrust_scale=0.95, cd_scale=1.1)
    assert m["success"]
