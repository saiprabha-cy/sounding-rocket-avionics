"""Stress / displacement contour figures from the CalculiX results exported by fem_analysis_freecad.py (results/*_nodes.csv)."""
import sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt

R = ROOT / "05_fea" / "results"; OUT = ROOT / "05_fea" / "figures"; OUT.mkdir(exist_ok=True)

def load(case):
    return np.loadtxt(R / f"{case}_nodes.csv", delimiter=",", skiprows=1)

def panel(ax, d, xi, yi, col, title, label, cmap="turbo", sort_col=2, s=7):
    order = np.argsort(d[:, sort_col]); d = d[order]
    sc = ax.scatter(d[:, xi], d[:, yi], c=d[:, col], s=s, cmap=cmap, linewidths=0); ax.set_aspect("equal"); ax.set_title(title, fontsize=10)
    plt.colorbar(sc, ax=ax, label=label, shrink=0.85)

def main():
    d = load("A_fin_limit_load")
    fig, ax = plt.subplots(1, 2, figsize=(12, 4.2))
    panel(ax[0], d, 0, 1, 3, f"Fin: von Mises stress (max {d[:,3].max():.1f} MPa)", "MPa"); panel(ax[1], d, 0, 1, 4, f"Fin: displacement (max {d[:,4].max():.2f} mm)", "mm")
    for a in ax: a.set_xlabel("x [mm]"); a.set_ylabel("r [mm]")
    fig.suptitle("A - Fin at limit load x 1.5 (FreeCAD FEM + CalculiX, root fixed, G10)", fontsize=11); fig.tight_layout(); fig.savefig(OUT / "fea_fin.png", dpi=140); plt.close(fig)
    b = load("B_thrust_bulkhead")
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.6))
    panel(ax[0], b, 1, 2, 3, f"Thrust bulkhead: von Mises (max {b[:,3].max():.1f} MPa)", "MPa", sort_col=0, s=4); panel(ax[1], b, 1, 2, 4, f"displacement (max {b[:,4].max()*1000:.1f} um)", "mm", sort_col=0, s=4)
    for a in ax: a.set_xlabel("y [mm]"); a.set_ylabel("z [mm]")
    fig.suptitle("B - Thrust bulkhead BH3, Al 6061-T6, rim clamped, 1.5 x max thrust on the motor footprint", fontsize=11); fig.tight_layout(); fig.savefig(OUT / "fea_bulkhead.png", dpi=140); plt.close(fig)
    c = load("C_verification_plate")
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.6))
    panel(ax[0], c, 1, 2, 3, f"Verification plate: von Mises (max {c[:,3].max():.1f} MPa; theory 17.3)", "MPa", sort_col=0, s=4); panel(ax[1], c, 1, 2, 4, f"displacement (max {c[:,4].max()*1000:.2f} um; theory 15.5)", "mm", sort_col=0, s=4)
    fig.suptitle("C - Verification: clamped disc, uniform 1 MPa vs closed-form plate theory (FEM -1.7 %)", fontsize=11); fig.tight_layout(); fig.savefig(OUT / "fea_verification.png", dpi=140); plt.close(fig)
    print("FEA figures ->", OUT)

if __name__ == "__main__":
    main()
