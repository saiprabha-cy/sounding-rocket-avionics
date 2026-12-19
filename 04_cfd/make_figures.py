"""Stage 4d - flow-field pictures without ParaView (meshio + matplotlib) and a pvpython script for ParaView.
Usage: python 04_cfd/make_figures.py [mach]        (needs  pip install meshio)"""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from common import params as P

def main(mach=2.0, level="fine", model="euler"):
    import meshio, numpy as np
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, matplotlib.tri as mtri
    f = ROOT / "04_cfd" / "su2_cases" / f"{model}_{level}" / f"M{mach:.2f}" / "flow.vtu"
    m = meshio.read(str(f)); x, y = m.points[:, 0], m.points[:, 1]
    tri = mtri.Triangulation(x, y, m.cells_dict["triangle"])
    fig, axs = plt.subplots(2, 1, figsize=(9, 6), sharex=True)
    for ax, key, title, cmap in ((axs[0], "Mach", f"Mach number, M_inf = {mach}", "turbo"), (axs[1], "Pressure_Coefficient", "Pressure coefficient Cp", "coolwarm")):
        v = np.ravel(m.point_data[key]); lev = np.linspace(np.percentile(v, 0.5), np.percentile(v, 99.5), 40)
        cs = ax.tricontourf(tri, v, levels=lev, cmap=cmap, extend="both"); fig.colorbar(cs, ax=ax, pad=0.01)
        ax.fill([0, P.NOSE_L, P.TOTAL_L, P.TOTAL_L, 0], [0, P.R_OUT, P.R_OUT, 0, 0], color="k"); ax.set_aspect("equal")
        ax.set_xlim(-0.3, P.TOTAL_L + 1.2); ax.set_ylim(0, 0.9); ax.set_title(title); ax.set_ylabel("r [m]")
    axs[1].set_xlabel("x [m]"); fig.tight_layout()
    out = ROOT / "04_cfd" / f"flowfield_M{mach:.1f}.png"; fig.savefig(out, dpi=140); print("wrote", out)

if __name__ == "__main__":
    main(float(sys.argv[1]) if len(sys.argv) > 1 else 2.0)
