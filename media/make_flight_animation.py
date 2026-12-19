"""Animated GIF of the nominal closed-loop flight (for LinkedIn / README).  python media/make_flight_animation.py  (needs matplotlib + pillow)"""
import csv, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation, PillowWriter
rows = list(csv.DictReader(open(ROOT / "06_avionics" / "outputs" / "avionics_nominal_log.csv")))
t = [float(r["t_s"]) for r in rows]; z = [float(r["alt_true_m"]) for r in rows]; zk = [float(r["alt_kf_m"]) for r in rows]; st = [r["state"] for r in rows]
vz = [float(r["vz_true"]) for r in rows]
idx = [i for i in range(len(t)) if (t[i] < 30 and i % 6 == 0) or (t[i] >= 30 and i % 40 == 0)]
fig, (ax, ax2) = plt.subplots(1, 2, figsize=(9, 4.6), gridspec_kw={"width_ratios": [1, 2.2]})
ax.set_xlim(-1, 1); ax.set_ylim(-100, 3300); ax.set_xticks([]); ax.set_ylabel("altitude AGL [m]"); ax.axhline(0, color="k", lw=2)
rocket, = ax.plot([], [], "^", ms=14, color="#c0392b"); label = ax.text(0, 3150, "", ha="center", fontsize=11, weight="bold")
ax2.plot(t, z, color="#bbb", lw=1); line_t, = ax2.plot([], [], color="#1f4e79", lw=2, label="true"); line_k, = ax2.plot([], [], "--", color="#e67e22", lw=1.5, label="Kalman")
ax2.set_xlim(0, t[-1]); ax2.set_ylim(-100, 3300); ax2.set_xlabel("t [s]"); ax2.legend(loc="center right"); ax2.grid(alpha=.3)
txt = ax2.text(0.02, 0.92, "", transform=ax2.transAxes, fontsize=10)
def upd(f):
    i = idx[f]; rocket.set_data([0], [z[i]]); label.set_text(st[i])
    line_t.set_data(t[:i + 1], z[:i + 1]); line_k.set_data(t[:i + 1], zk[:i + 1]); txt.set_text(f"t = {t[i]:.1f} s   alt = {z[i]:.0f} m   v = {vz[i]:.0f} m/s"); return rocket, label, line_t, line_k, txt
ani = FuncAnimation(fig, upd, frames=len(idx), blit=False)
out = ROOT / "media" / "figures_for_linkedin" / "flight_animation.gif"; out.parent.mkdir(parents=True, exist_ok=True)
ani.save(out, writer=PillowWriter(fps=15), dpi=70); print("wrote", out, f"{out.stat().st_size/1e6:.1f} MB")
