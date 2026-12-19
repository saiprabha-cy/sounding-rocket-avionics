"""Stage 2c - 2-D general-arrangement and fin drawings (matplotlib -> PNG + PDF). Works anywhere, no FreeCAD needed.
(Real TechDraw sheets need the FreeCAD GUI; see docs/STEP_BY_STEP_GUIDE.md section 'TechDraw'.)"""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from common import params as P, profile

OUT = ROOT / "02_cad" / "drawings"; OUT.mkdir(exist_ok=True)

def dim(ax, x0, x1, y, text, off=0.0):
    ax.annotate("", xy=(x0, y), xytext=(x1, y), arrowprops=dict(arrowstyle="<->", lw=0.8))
    ax.text(0.5 * (x0 + x1), y + off, text, ha="center", va="bottom", fontsize=7)

def general_arrangement():
    fig, ax = plt.subplots(figsize=(13, 4.8))
    xs = [i * P.NOSE_L / 80 for i in range(81)]; rs = [profile.ogive_radius(x) for x in xs]
    X = [x * 1000 for x in xs] + [P.TOTAL_L * 1000]; R = [r * 1000 for r in rs] + [P.R_OUT * 1000]
    ax.plot(X, R, "k", lw=1.3); ax.plot(X, [-r for r in R], "k", lw=1.3)
    ax.plot([P.TOTAL_L * 1000] * 2, [-P.R_OUT * 1000, P.R_OUT * 1000], "k", lw=1.3)
    for key, name in (("BH1", "BH1"), ("BH2", "BH2"), ("BH3", "BH3 thrust")):
        x = getattr(P, key + "_X") * 1000; t = getattr(P, key + "_T") * 1000
        ax.fill([x, x + t, x + t, x], [-P.R_IN * 1000, -P.R_IN * 1000, P.R_IN * 1000, P.R_IN * 1000], color="#999")
        ax.text(x, P.R_OUT * 1000 + 8, name, fontsize=7, ha="center")
    rm = P.MOTOR_TUBE_OD * 500
    ax.plot([P.MOTOR_TUBE_X0 * 1000, P.TOTAL_L * 1000], [rm * 1] * 2, "b", lw=0.8); ax.plot([P.MOTOR_TUBE_X0 * 1000, P.TOTAL_L * 1000], [-rm] * 2, "b", lw=0.8)
    for key in ("CR1", "CR2"):
        x = getattr(P, key + "_X") * 1000
        ax.fill([x, x + 10, x + 10, x], [rm, rm, P.R_IN * 1000, P.R_IN * 1000], color="#bbb"); ax.fill([x, x + 10, x + 10, x], [-rm, -rm, -P.R_IN * 1000, -P.R_IN * 1000], color="#bbb")
    fx = P.FIN_LE_ROOT_X * 1000; r = P.R_OUT * 1000
    fin = [(fx, r), (fx + P.FIN_ROOT * 1000, r), (fx + (P.FIN_SWEEP + P.FIN_TIP) * 1000, r + P.FIN_SPAN * 1000), (fx + P.FIN_SWEEP * 1000, r + P.FIN_SPAN * 1000)]
    for sgn in (1, -1):
        ax.fill([p[0] for p in fin], [sgn * p[1] for p in fin], color="#c9d6ea", ec="k", lw=0.8)
    ax.axhline(0, color="r", lw=0.5, ls="-.")
    ax.text(P.AVBAY_X0 * 1000 + 20, 0, "AVIONICS BAY", fontsize=8, va="center"); ax.text(450, 0, "MAIN CHUTE BAY", fontsize=8, va="center")
    ax.text(1090 + 10, 0, "DROGUE", fontsize=8, va="center"); ax.text(1400, 0, "MOTOR MOUNT (54 mm motor)", fontsize=8, va="center", color="b")
    ax.text(150, 0, "PAYLOAD 1 kg", fontsize=8, va="center")
    dim(ax, 0, P.TOTAL_L * 1000, -P.R_OUT * 1000 - 70, f"overall length {P.TOTAL_L*1000:.0f} mm", 3)
    dim(ax, 0, P.NOSE_L * 1000, -P.R_OUT * 1000 - 40, f"nose {P.NOSE_L*1000:.0f} (tangent ogive)", 3)
    dim(ax, fx, P.TOTAL_L * 1000, P.R_OUT * 1000 + P.FIN_SPAN * 1000 + 15, f"fin root {P.FIN_ROOT*1000:.0f}", 3)
    ax.set_aspect("equal"); ax.set_xlim(-30, P.TOTAL_L * 1000 + 40); ax.set_ylim(-190, 190); ax.axis("off")
    ax.set_title(f"{P.NAME} - general arrangement (dimensions in mm, OD {P.D_OUT*1000:.0f})", fontsize=10)
    fig.tight_layout(); fig.savefig(OUT / "SR1_general_arrangement.png", dpi=170); fig.savefig(OUT / "SR1_general_arrangement.pdf")

def fin_drawing():
    fig, ax = plt.subplots(figsize=(6.5, 4.5))
    cr, ct, b, sw = P.FIN_ROOT * 1000, P.FIN_TIP * 1000, P.FIN_SPAN * 1000, P.FIN_SWEEP * 1000
    pts = [(0, 0), (cr, 0), (sw + ct, b), (sw, b), (0, 0)]
    ax.plot([p[0] for p in pts], [p[1] for p in pts], "k", lw=1.5)
    dim(ax, 0, cr, -9, f"root chord {cr:.0f}", 1); dim(ax, sw, sw + ct, b + 6, f"tip chord {ct:.0f}", 1)
    ax.annotate("", xy=(-8, 0), xytext=(-8, b), arrowprops=dict(arrowstyle="<->", lw=0.8)); ax.text(-10, b / 2, f"span {b:.0f}", rotation=90, ha="right", va="center", fontsize=7)
    dim(ax, 0, sw, b / 2 + 20, f"LE sweep {sw:.0f}", 1)
    ax.text(cr / 2, b / 2, f"G10 fibre-glass, t = {P.FIN_T*1000:.1f} mm\n4 off, 90 deg apart", ha="center", fontsize=8)
    ax.set_aspect("equal"); ax.axis("off"); ax.set_title("Fin (mm)", fontsize=10)
    fig.tight_layout(); fig.savefig(OUT / "SR1_fin.png", dpi=170); fig.savefig(OUT / "SR1_fin.pdf")

if __name__ == "__main__":
    general_arrangement(); fin_drawing(); print("drawings ->", OUT)
