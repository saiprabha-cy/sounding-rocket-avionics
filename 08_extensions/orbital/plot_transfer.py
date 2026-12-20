"""Hohmann transfer picture (LEO 400 km -> GEO) computed with the same numbers as the GMAT script. Python-only equivalent of the GMAT OrbitView."""
import math, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
RE = 6378.137; r1 = RE + 400; r2 = 42164.0; a = 0.5 * (r1 + r2); e = (r2 - r1) / (r2 + r1)
th = np.linspace(0, 2 * np.pi, 400)
fig, ax = plt.subplots(figsize=(6.4, 6.4))
ax.fill(RE * np.cos(th), RE * np.sin(th), color="#4a90c2"); ax.text(0, 0, "Earth", ha="center", color="w")
ax.plot(r1 * np.cos(th), r1 * np.sin(th), "g", lw=1, label="LEO 400 km")
ax.plot(r2 * np.cos(th), r2 * np.sin(th), "r", lw=1, label="GEO")
nu = np.linspace(0, np.pi, 300); r = a * (1 - e * e) / (1 + e * np.cos(nu)); ax.plot(r * np.cos(nu), r * np.sin(nu), "k--", lw=1.5, label="Hohmann transfer")
ax.plot([r1], [0], "ko"); ax.annotate("burn 1 (TOI) 2.40 km/s", (r1, 0), (14000, -9000), arrowprops=dict(arrowstyle="->"))
ax.plot([-r2], [0], "ko"); ax.annotate("burn 2 (GOI) 1.46 km/s", (-r2, 0), (-38000, 8000), arrowprops=dict(arrowstyle="->"))
ax.set_aspect("equal"); ax.legend(loc="upper right"); ax.set_title("LEO -> GEO Hohmann transfer (same numbers as the GMAT script)"); ax.set_xlabel("km"); ax.set_ylabel("km")
fig.tight_layout(); fig.savefig(ROOT / "08_extensions" / "orbital" / "hohmann_transfer.png", dpi=140); print("ok")
