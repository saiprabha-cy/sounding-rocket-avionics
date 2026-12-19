"""
Vertical-channel estimator.
  PitchEstimator : integrates the gyro (bias calibrated on the pad); initial pitch from the 2-axis accelerometer on the pad.
  AltitudeKF     : 3-state linear Kalman filter  x = [height, vertical velocity, accelerometer bias]
                   predict with tilt-compensated accelerometer, correct with barometric altitude (25 Hz).
Written in plain python floats (no numpy) so it is also easy to port to C / a microcontroller.
"""
import math

class PitchEstimator:
    def __init__(self):
        self.theta = math.radians(90.0); self.bias = 0.0
        self._n = 0; self._sa = 0.0; self._sl = 0.0; self._sg = 0.0

    def calibrate_sample(self, a_ax, a_lat, gyro):
        self._n += 1; self._sa += a_ax; self._sl += a_lat; self._sg += gyro
        self.bias = self._sg / self._n
        # on the pad  f_ax = g sin(theta),  f_lat = g cos(theta)   -> well conditioned even at 87 deg
        self.theta = math.atan2(self._sa / self._n, self._sl / self._n)

    def propagate(self, gyro, dt):
        self.theta += (gyro - self.bias) * dt
        return self.theta

class AltitudeKF:
    def __init__(self, sigma_a=0.35, sigma_bias_rw=0.002, sigma_baro_m=1.6, p_bias0=0.3):
        self.h = 0.0; self.v = 0.0; self.b = 0.0
        self.P = [[1.0, 0, 0], [0, 1.0, 0], [0, 0, p_bias0 ** 2]]
        self.sa2 = sigma_a ** 2; self.sb2 = sigma_bias_rw ** 2; self.r = sigma_baro_m ** 2

    def predict(self, a_meas_z, dt):
        """a_meas_z = vertical specific force - g  (m/s^2, accelerometer derived, tilt compensated)"""
        a = a_meas_z - self.b
        self.h += self.v * dt + 0.5 * a * dt * dt
        self.v += a * dt
        F = [[1, dt, -0.5 * dt * dt], [0, 1, -dt], [0, 0, 1]]
        P = self.P
        FP = [[sum(F[i][k] * P[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
        Pn = [[sum(FP[i][k] * F[j][k] for k in range(3)) for j in range(3)] for i in range(3)]
        g = [0.5 * dt * dt, dt, 0.0]
        for i in range(3):
            for j in range(3):
                Pn[i][j] += g[i] * g[j] * self.sa2
        Pn[2][2] += self.sb2 * dt
        self.P = Pn

    def update_baro(self, h_meas, gate_m=60.0):
        """Scalar update. Returns True if accepted. Measurements further than gate_m from the prediction are rejected
        (outlier / glitch protection); after 25 consecutive rejections (1 s) the gate is released so the filter cannot lock up."""
        P = self.P
        if abs(h_meas - self.h) > gate_m:
            self.rej = getattr(self, "rej", 0) + 1
            if self.rej < 25:
                return False
        self.rej = 0
        S = P[0][0] + self.r
        K = [P[0][0] / S, P[1][0] / S, P[2][0] / S]
        y = h_meas - self.h
        self.h += K[0] * y; self.v += K[1] * y; self.b += K[2] * y
        row0 = [P[0][0], P[0][1], P[0][2]]
        self.P = [[P[i][j] - K[i] * row0[j] for j in range(3)] for i in range(3)]
        return True
