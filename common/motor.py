"""Thrust-curve container shared by the simulators."""
import csv, bisect

class Motor:
    def __init__(self, times, thrusts, m_prop):
        self.t = list(times); self.F = list(thrusts); self.m_prop = float(m_prop)
        self.cum = [0.0]
        for i in range(1, len(self.t)):
            self.cum.append(self.cum[-1] + 0.5 * (self.F[i] + self.F[i-1]) * (self.t[i] - self.t[i-1]))
        self.total_impulse = self.cum[-1]
        self.burn_time = self.t[-1]

    @classmethod
    def from_csv(cls, path, m_prop):
        t, f = [], []
        with open(path) as fh:
            for r in csv.DictReader(fh):
                t.append(float(r["time_s"])); f.append(float(r["thrust_N"]))
        return cls(t, f, m_prop)

    def thrust(self, t):
        if t <= self.t[0] or t >= self.t[-1]:
            return 0.0 if (t >= self.t[-1] or t < 0) else self.F[0]
        i = bisect.bisect_right(self.t, t)
        t0, t1 = self.t[i-1], self.t[i]
        return self.F[i-1] + (self.F[i] - self.F[i-1]) * (t - t0) / (t1 - t0)

    def prop_mass(self, t):
        """Propellant remaining at time t (mass flow proportional to thrust)."""
        if t <= 0: return self.m_prop
        if self.total_impulse <= 0.0: return 0.0 if t >= self.t[-1] else self.m_prop
        if t >= self.t[-1]: return 0.0
        i = bisect.bisect_right(self.t, t)
        t0, t1 = self.t[i-1], self.t[i]
        F = self.F[i-1] + (self.F[i] - self.F[i-1]) * (t - t0) / (t1 - t0)
        c = self.cum[i-1] + 0.5 * (self.F[i-1] + F) * (t - t0)
        return self.m_prop * (1.0 - c / self.total_impulse)

    @property
    def avg_thrust(self):
        return self.total_impulse / self.burn_time

    @property
    def max_thrust(self):
        return max(self.F)
