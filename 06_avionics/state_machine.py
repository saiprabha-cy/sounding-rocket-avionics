"""Flight state machine:  PAD -> BOOST -> COAST -> DROGUE -> MAIN -> LANDED   (+ safety lockouts and fallbacks)"""
import math
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import params as P

PAD, BOOST, COAST, DROGUE, MAIN, LANDED = range(6)
NAMES = ["PAD", "BOOST", "COAST", "DROGUE", "MAIN", "LANDED"]

class FlightStateMachine:
    def __init__(self, main_alt=P.MAIN_DEPLOY_ALT_AGL_M, launch_g=3.0, burnout_g=0.5, boost_min_s=1.0,
                 lockout_after_launch_s=5.0, apogee_v_hold_s=0.2, fallback_apogee_s=45.0, baro_drop_m=8.0,
                 fast_lockout_ms=120.0, fast_lockout_max_s=15.0):
        self.state = PAD; self.main_alt = main_alt
        self.launch_g, self.burnout_g, self.boost_min = launch_g * P.GRAVITY, burnout_g * P.GRAVITY, boost_min_s
        self.lockout = lockout_after_launch_s; self.v_hold = apogee_v_hold_s
        self.fallback = fallback_apogee_s; self.baro_drop = baro_drop_m
        self.fast_v = fast_lockout_ms; self.fast_max = fast_lockout_max_s     # speed lockout (transonic baro disturbances)
        self.t_launch = None; self.t_burnout = None; self.t_drogue_cmd = None; self.t_main_cmd = None; self.t_landed = None
        self._t_above = None; self._t_neg_v = None; self._t_burn_low = None; self._t_main_cond = None; self._t_land_cond = None
        self.max_baro = -1e9; self._baro_ema = None; self._t_baro_drop = None; self.baro_tau = 0.4
        self.log = [(0.0, PAD)]
        self.cmd_drogue = False; self.cmd_main = False; self.drogue_reason = None

    def _go(self, t, s):
        self.state = s; self.log.append((t, s))

    def update(self, t, f_ax_filt, h_kf, v_kf, h_baro, dt=0.01, baro_valid=True):
        """Call every IMU sample. f_ax_filt: low-passed axial specific force [m/s^2]. Returns (cmd_drogue, cmd_main)."""
        if self.state == PAD:
            if f_ax_filt > self.launch_g:
                self._t_above = t if self._t_above is None else self._t_above
                if t - self._t_above >= 0.1:
                    self.t_launch = self._t_above; self._go(t, BOOST)
            else:
                self._t_above = None
        elif self.state == BOOST:
            if t - self.t_launch > self.boost_min and f_ax_filt < self.burnout_g:
                self._t_burn_low = t if self._t_burn_low is None else self._t_burn_low
                if t - self._t_burn_low >= 0.05:
                    self.t_burnout = t; self._go(t, COAST)
            else:
                self._t_burn_low = None
        elif self.state == COAST:
            if baro_valid:                                   # smooth the 25 Hz baro (EMA ~0.4 s) before tracking its maximum
                a = dt / (self.baro_tau + dt)
                self._baro_ema = h_baro if self._baro_ema is None else self._baro_ema + a * (h_baro - self._baro_ema)
                self.max_baro = max(self.max_baro, self._baro_ema)
            # lockouts: time since launch, time since burnout, and 'still fast' (v_kf > fast_v) - the last one stops transonic static-port
            # pressure disturbances from looking like apogee; it times out so that a dead estimator cannot block deployment forever.
            still_fast = v_kf > self.fast_v and (t - self.t_burnout) < self.fast_max
            armed = (t - self.t_launch) > self.lockout and (t - self.t_burnout) > 1.0 and not still_fast
            self._t_neg_v = (t if self._t_neg_v is None else self._t_neg_v) if v_kf <= 0.0 else None
            by_v = self._t_neg_v is not None and (t - self._t_neg_v) >= self.v_hold
            dropped = baro_valid and self._baro_ema is not None and self._baro_ema < self.max_baro - self.baro_drop
            self._t_baro_drop = (t if self._t_baro_drop is None else self._t_baro_drop) if dropped else None
            by_baro = self._t_baro_drop is not None and (t - self._t_baro_drop) >= 0.2
            by_timer = (t - self.t_launch) > self.fallback
            if armed and (by_v or by_baro or by_timer):
                self.drogue_reason = "kf_velocity" if by_v else ("baro_drop" if by_baro else "fallback_timer")
                self.cmd_drogue = True; self.t_drogue_cmd = t; self._go(t, DROGUE)
        elif self.state == DROGUE:
            cond = h_kf < self.main_alt and v_kf < 0.0
            self._t_main_cond = (t if self._t_main_cond is None else self._t_main_cond) if cond else None
            # baro altitude is an independent second opinion for the main-chute decision
            cond2 = baro_valid and h_baro < self.main_alt - 15.0
            if (self._t_main_cond is not None and t - self._t_main_cond >= 0.2) or cond2:
                self.cmd_main = True; self.t_main_cmd = t; self._go(t, MAIN)
        elif self.state == MAIN:
            cond = abs(v_kf) < 1.0 and h_kf < 25.0
            self._t_land_cond = (t if self._t_land_cond is None else self._t_land_cond) if cond else None
            if self._t_land_cond is not None and t - self._t_land_cond >= 3.0:
                self.t_landed = t; self._go(t, LANDED)
        return self.cmd_drogue, self.cmd_main
