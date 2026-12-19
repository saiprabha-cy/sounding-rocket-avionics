"""
Fast 2-D (vertical plane) point-mass flight simulator with:
  * ISA atmosphere, constant horizontal wind, launch rail,
  * Mach-dependent drag (power-on / power-off),
  * first-order weather-cocking attitude model (attitude chases the relative-wind direction, rate ~ dynamic pressure),
  * drogue/main parachutes triggered by external commands (so avionics can fly the vehicle in the loop).
Pure python (no numpy) so a Monte-Carlo of hundreds of flights stays quick.
It is a LOW-FIDELITY model: it is validated against RocketPy (6-DoF) in 03_trajectory.
"""
import math, bisect
from . import params as P
from . import atmosphere as A

def _wrap(a):
    while a > math.pi: a -= 2 * math.pi
    while a < -math.pi: a += 2 * math.pi
    return a

class Flight2D:
    def __init__(self, motor, m_dry, cd_table, wind=P.NOMINAL_WIND_MS, elevation_deg=P.LAUNCH_ELEVATION_DEG,
                 rail_len=P.RAIL_LENGTH_M, cds_drogue=P.CDA_DROGUE, cds_main=P.CDA_MAIN,
                 thrust_scale=1.0, cd_scale=1.0, mass_scale=1.0, s_ref=P.S_REF):
        self.motor = motor; self.m_dry = m_dry * mass_scale
        self.mach_tab, self.cd_off, self.cd_on = cd_table
        self.wind = wind; self.th0 = math.radians(elevation_deg); self.rail = rail_len
        self.cda_d, self.cda_m = cds_drogue, cds_main
        self.ts, self.cs = thrust_scale, cd_scale
        self.S = s_ref
        self.t = 0.0
        self.s_rail = 0.0; self.v_rail = 0.0; self.on_rail = True
        self.x = 0.0; self.z = 0.0; self.vx = 0.0; self.vz = 0.0; self.th = self.th0
        self.drogue = False; self.main = False; self.landed = False
        self.ax = 0.0; self.az = 0.0           # last true acceleration (m/s^2)
        self.f_ax = P.GRAVITY * math.sin(self.th0); self.f_lat = P.GRAVITY * math.cos(self.th0)
        self.th_dot = 0.0
        self.max_z = 0.0; self.t_apogee = None; self.max_mach = 0.0; self.max_q = 0.0; self.max_acc_g = 0.0
        self.t_burnout = motor.burn_time
        self.land_speed = None; self.land_vspeed = None; self.t_land = None

    # -- helpers
    def mass(self, t=None):
        t = self.t if t is None else t
        return self.m_dry + self.motor.prop_mass(t)

    def _cd(self, mach, t):
        tab = self.cd_on if t < self.motor.burn_time else self.cd_off
        mach = min(max(mach, 0.0), self.mach_tab[-1])
        i = bisect.bisect_right(self.mach_tab, mach)
        if i >= len(self.mach_tab): return tab[-1]
        if i == 0: return tab[0]
        m0, m1 = self.mach_tab[i-1], self.mach_tab[i]
        return tab[i-1] + (tab[i] - tab[i-1]) * (mach - m0) / (m1 - m0)

    def _forces(self, t, z, vx, vz, th):
        """Return (Fx, Fz non-gravitational specific force numerators /m handled by caller), q, mach"""
        T, p, rho, a, mu = A.isa(max(z, 0.0))
        rx, rz = vx - self.wind, vz
        vr = math.hypot(rx, rz)
        q = 0.5 * rho * vr * vr
        mach = vr / a
        if self.main:
            cds = self.cda_m
        elif self.drogue:
            cds = self.cda_d
        else:
            cds = self._cd(mach, t) * self.cs * self.S
        D = q * cds
        if vr > 1e-6:
            dx, dz = -rx / vr, -rz / vr
        else:
            dx, dz = 0.0, 0.0
        thr = self.motor.thrust(t) * self.ts
        Fx = thr * math.cos(th) + D * dx
        Fz = thr * math.sin(th) + D * dz
        return Fx, Fz, q, mach, rx, rz, vr

    def _deriv(self, t, y):
        x, z, vx, vz, th = y
        m = self.mass(t)
        Fx, Fz, q, mach, rx, rz, vr = self._forces(t, z, vx, vz, th)
        ax = Fx / m
        az = Fz / m - P.GRAVITY
        if vr > 0.5:
            thv = math.atan2(rz, rx)
            k = min(max(q / 2500.0, 0.05), 20.0)
            thd = k * _wrap(thv - th)
        else:
            thd = 0.0
        return [vx, vz, ax, az, thd], (ax, az, thd, q, mach)

    # -- public stepping API
    def step(self, dt, deploy_drogue=False, deploy_main=False):
        if self.landed:
            self.t += dt
            return
        if deploy_drogue and not self.drogue and not self.main:
            self.drogue = True
        if deploy_main and not self.main:
            self.main = True
        t = self.t
        if self.on_rail:
            m = self.mass(t)
            thr = self.motor.thrust(t) * self.ts
            T, p, rho, a, mu = A.isa(max(self.z, 0.0))
            vr = abs(self.v_rail - self.wind * math.cos(self.th0))
            cds = self._cd(vr / a, t) * self.cs * self.S
            D = 0.5 * rho * vr * vr * cds * (1 if self.v_rail >= self.wind * math.cos(self.th0) else -1)
            acc = (thr - D) / m - P.GRAVITY * math.sin(self.th0)
            if acc < 0.0 and self.v_rail <= 1e-9:
                acc = 0.0; self.v_rail = 0.0
            self.v_rail += acc * dt; self.s_rail += self.v_rail * dt + 0.5 * acc * dt * dt
            if self.v_rail < 0.0: self.v_rail = 0.0
            self.t += dt
            self.x = self.s_rail * math.cos(self.th0); self.z = self.s_rail * math.sin(self.th0)
            self.vx = self.v_rail * math.cos(self.th0); self.vz = self.v_rail * math.sin(self.th0)
            self.ax = acc * math.cos(self.th0); self.az = acc * math.sin(self.th0)
            self.f_ax = acc + P.GRAVITY * math.sin(self.th0)
            self.f_lat = P.GRAVITY * math.cos(self.th0)
            self.th_dot = 0.0
            self.max_acc_g = max(self.max_acc_g, abs(self.f_ax) / P.GRAVITY)
            if self.s_rail >= self.rail:
                self.on_rail = False
            return
        y = [self.x, self.z, self.vx, self.vz, self.th]
        k1, aux = self._deriv(t, y)
        k2, _ = self._deriv(t + dt / 2, [y[i] + dt / 2 * k1[i] for i in range(5)])
        k3, _ = self._deriv(t + dt / 2, [y[i] + dt / 2 * k2[i] for i in range(5)])
        k4, _ = self._deriv(t + dt, [y[i] + dt * k3[i] for i in range(5)])
        yn = [y[i] + dt / 6 * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]) for i in range(5)]
        self.x, self.z, self.vx, self.vz, self.th = yn
        self.th = _wrap(self.th)
        ax, az, thd, q, mach = aux
        self.ax, self.az, self.th_dot = ax, az, thd
        fx, fz = ax, az + P.GRAVITY            # specific force = a - g_vec
        self.f_ax = fx * math.cos(self.th) + fz * math.sin(self.th)
        self.f_lat = -fx * math.sin(self.th) + fz * math.cos(self.th)
        self.t += dt
        self.max_q = max(self.max_q, q); self.max_mach = max(self.max_mach, mach)
        self.max_acc_g = max(self.max_acc_g, abs(self.f_ax) / P.GRAVITY)
        if self.z > self.max_z:
            self.max_z = self.z; self.t_apogee = self.t
        if self.z <= 0.0 and self.vz < 0.0 and self.t > 1.0:
            self.z = 0.0; self.landed = True; self.t_land = self.t
            self.land_speed = math.hypot(self.vx - 0.0, self.vz); self.land_vspeed = abs(self.vz)
            self.vx = self.vz = 0.0; self.th_dot = 0.0; self.ax = self.az = 0.0
            self.f_ax = P.GRAVITY * math.sin(self.th); self.f_lat = P.GRAVITY * math.cos(self.th)   # resting on the ground

    # -- convenience: open-loop flight with ideal deployments
    def run_open_loop(self, dt=0.01, t_max=600.0, record_every=10):
        rec = []
        n = 0
        while not self.landed and self.t < t_max:
            dd = (not self.drogue) and (not self.on_rail) and self.vz < 0.0 and self.t > self.motor.burn_time
            dm = self.drogue and (not self.main) and self.z < P.MAIN_DEPLOY_ALT_AGL_M and self.vz < 0.0
            self.step(dt, dd, dm)
            if n % record_every == 0:
                rec.append((self.t, self.x, self.z, self.vx, self.vz, self.th))
            n += 1
        return rec

    def summary(self):
        return dict(apogee_m=self.max_z, t_apogee_s=self.t_apogee, max_mach=self.max_mach, max_q_Pa=self.max_q,
                    max_accel_g=self.max_acc_g, drift_m=self.x, t_land_s=self.t_land, land_speed_ms=self.land_speed, land_vertical_speed_ms=self.land_vspeed)
