"""Sensor models: 2-axis accelerometer + gyro (IMU) and barometer, with turn-on bias, white noise, range clipping and dropouts."""
import math, random
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import params as P, atmosphere as A

class Imu:
    def __init__(self, rng, range_g=16.0, accel_failed_after=None):
        self.rng = rng
        self.ba_ax = rng.gauss(0, P.ACCEL_BIAS_STD); self.ba_lat = rng.gauss(0, P.ACCEL_BIAS_STD)
        self.bg = rng.gauss(0, P.GYRO_BIAS_STD)
        self.lim = range_g * P.GRAVITY
        self.accel_failed_after = accel_failed_after      # time [s] after which the accelerometer outputs constant garbage
        self._stuck = None

    def read(self, t, f_ax, f_lat, pitch_rate):
        if self.accel_failed_after is not None and t >= self.accel_failed_after:
            if self._stuck is None: self._stuck = (f_ax, f_lat)
            a_ax, a_lat = self._stuck
        else:
            a_ax = f_ax + self.ba_ax + self.rng.gauss(0, P.ACCEL_NOISE_STD)
            a_lat = f_lat + self.ba_lat + self.rng.gauss(0, P.ACCEL_NOISE_STD)
        a_ax = max(-self.lim, min(self.lim, a_ax)); a_lat = max(-self.lim, min(self.lim, a_lat))
        gyro = pitch_rate + self.bg + self.rng.gauss(0, P.GYRO_NOISE_STD)
        return a_ax, a_lat, gyro

class Baro:
    def __init__(self, rng, dropout=None, transonic_glitch=False):
        self.rng = rng; self.dropout = dropout; self.glitch = transonic_glitch
        self.last = None
        self.offset = rng.gauss(0, 20.0)                 # Pa  turn-on offset (removed by pad calibration)

    def read(self, t, z_true, mach=0.0):
        """Returns pressure in Pa (or the stale last value during a dropout)."""
        if self.dropout and self.dropout[0] <= t < self.dropout[1] and self.last is not None:
            return self.last
        p = A.isa(max(z_true, 0.0))[1] + self.offset + self.rng.gauss(0, P.BARO_NOISE_STD_PA)
        if self.glitch and 0.85 < mach < 1.15:          # static-port pressure disturbance near Mach 1
            p += 600.0 * math.sin(40 * t)
        self.last = p
        return p
