"""
Generates ready-to-use input files for OpenVSP, XFLR5 and AVL describing the SR-1 fin (fin + mirror image about the body = full 'wing'), plus the
reference results from the project's own vortex-lattice code, so you can compare your OpenVSP / XFLR5 / AVL results.
STATUS: these input files were written from the formats' documentation and could NOT be opened in OpenVSP/XFLR5/AVL in the build environment.
Output folder: 08_extensions/aircraft_openvsp/vsp_xflr5_inputs/
"""
import csv, json, math, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import params as P
import fin_aero_check as F

OUT = Path(__file__).resolve().parent / "vsp_xflr5_inputs"; OUT.mkdir(exist_ok=True)
b, cr, ct, sw, t = P.FIN_SPAN, P.FIN_ROOT, P.FIN_TIP, P.FIN_SWEEP, P.FIN_T
A_fin = P.fin_area_planform(); S_full = 2 * A_fin; c_mean = S_full / (2 * b); b_full = 2 * b
tc = t / (0.5 * (cr + ct))                          # mean thickness ratio (fin is a flat plate 3 mm thick)

# ---------------------------------------------------------------- airfoil (Selig .dat): symmetric NACA 00xx with t/c of the fin
def naca00(tcr, n=61):
    x = (1 - np.cos(np.linspace(0, np.pi, n))) / 2
    yt = 5 * tcr * (0.2969 * np.sqrt(x) - 0.1260 * x - 0.3516 * x ** 2 + 0.2843 * x ** 3 - 0.1036 * x ** 4)
    return x, yt
x, yt = naca00(tc)
AFOIL = "fin_symmetric_tc%.1fpct.dat" % (tc * 100)
with open(OUT / AFOIL, "w") as f:
    f.write("SR1 fin section, symmetric, t/c = %.3f\n" % tc)
    for xi, yi in list(zip(x[::-1], yt[::-1])) + list(zip(x[1:], -yt[1:])): f.write(f"{xi:.6f} {yi:.6f}\n")

# ---------------------------------------------------------------- geometry table
with open(OUT / "fin_geometry.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["section", "y_m", "x_leading_edge_m", "chord_m", "twist_deg"])
    w.writerow(["root (body surface)", 0.0, 0.0, cr, 0.0]); w.writerow(["tip", b, sw, ct, 0.0])
    w.writerow([]); w.writerow(["note", "model the full wing symmetric about y=0 (fin + mirror image); span_full_m", b_full, "S_full_m2", round(S_full, 6)])

# ---------------------------------------------------------------- AVL
avl = f"""SR1 fin with mirror image (body = reflection plane)
0.0                         | Mach
0   0   0.0                 | iYsym  iZsym  Zsym
{S_full:.6f}  {c_mean:.5f}  {b_full:.4f}   | Sref  Cref  Bref
0.0  0.0  0.0               | Xref  Yref  Zref
0.0                         | CDp
#
SURFACE
Fin
8  1.0  16  1.0             | Nchord Cspace Nspan Sspace
YDUPLICATE
0.0
SECTION
#Xle   Yle    Zle   Chord   Ainc
0.0    0.0    0.0   {cr:.4f}   0.0
SECTION
{sw:.4f}  {b:.4f}  0.0   {ct:.4f}   0.0
"""
(OUT / "fin.avl").write_text(avl)
(OUT / "avl_commands.txt").write_text("avl fin.avl\noper\na a 5\nx\nst\n\nquit\n# CLa = CLtot/alpha(rad) -> compare with fin_expected_results.csv\n")

# ---------------------------------------------------------------- OpenVSP script (AngelScript, run via  File > Run Script)
vsp = f"""// SR-1 fin + mirror image -> OpenVSP wing.  File > Run Script.  (written from the OpenVSP scripting docs; if a parameter name
// is rejected in your version, set that value in the GUI: Wing > Planform/XSec tab. The numbers are in fin_geometry.csv.)
void main()
{{
    string w = AddGeom( "WING", "" );
    SetGeomName( w, "SR1_fin" );
    SetParmVal( w, "Sym_Planar_Flag", "Sym", SYM_XZ );
    SetParmVal( w, "Span", "XSec_1", {b:.4f} );            // semi-span (fin height)
    SetParmVal( w, "Root_Chord", "XSec_1", {cr:.4f} );
    SetParmVal( w, "Tip_Chord", "XSec_1", {ct:.4f} );
    SetParmVal( w, "Sweep", "XSec_1", {math.degrees(math.atan2(sw, b)):.3f} );   // leading-edge sweep angle
    SetParmVal( w, "Sweep_Location", "XSec_1", 0.0 );
    SetParmVal( w, "Tess_W", "Shape", 33 );
    Update();
    WriteVSPFile( GetVSPFileName(), SET_ALL );
    // VSPAERO vortex lattice sweep (Mach 0.3, alpha 0..8):
    SetAnalysisInputDefaults( "VSPAEROSweep" );
    SetDoubleAnalysisInput( "VSPAEROSweep", "MachStart", {{0.3}} );
    SetIntAnalysisInput( "VSPAEROSweep", "MachNpts", {{1}} );
    SetDoubleAnalysisInput( "VSPAEROSweep", "AlphaStart", {{0.0}} );
    SetDoubleAnalysisInput( "VSPAEROSweep", "AlphaEnd", {{8.0}} );
    SetIntAnalysisInput( "VSPAEROSweep", "AlphaNpts", {{5}} );
    SetDoubleAnalysisInput( "VSPAEROSweep", "Sref", {{{S_full:.6f}}} );
    SetDoubleAnalysisInput( "VSPAEROSweep", "bref", {{{b_full:.4f}}} );
    SetDoubleAnalysisInput( "VSPAEROSweep", "cref", {{{c_mean:.5f}}} );
    string res = ExecAnalysis( "VSPAEROSweep" );
}}
"""
(OUT / "fin_wing.vspscript").write_text(vsp)

# ---------------------------------------------------------------- expected results (project VLM, 6x16 panels)
cla, A_full, AR_full = F.vlm_cl_alpha(lambda y: abs(y) / b * sw, lambda y: cr + (ct - cr) * abs(y) / b, (-b, b), nc=6, ns=16)
rows = [(a, cla * math.radians(a)) for a in (0, 2, 4, 6, 8, 10)]
with open(OUT / "fin_expected_results.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["alpha_deg", "CL_expected_VLM", "note"])
    for a, cl in rows: w.writerow([a, f"{cl:.4f}", "linear VLM, reference area S_full = %.5f m2, Mach 0 (incompressible)" % S_full])
    w.writerow(["CL_alpha_per_rad", f"{cla:.3f}", "Helmbold %.3f, Barrowman(fin alone) %.3f" % (json.loads((OUT.parent / 'fin_aero_summary.json').read_text())['CLalpha_Helmbold_AR_eff'], json.loads((OUT.parent / 'fin_aero_summary.json').read_text())['CLalpha_Barrowman_fin_alone'])])
try:
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(11, 4))
    ax[0].plot([r[0] for r in rows], [r[1] for r in rows], "o-"); ax[0].set_xlabel("alpha [deg]"); ax[0].set_ylabel("CL (S_full)"); ax[0].grid(alpha=.3)
    ax[0].set_title(f"Expected lift curve (project VLM): CLalpha = {cla:.2f}/rad"); ax[0].text(0.05, 0.8, "overlay your OpenVSP / XFLR5 / AVL\nresult on this line", transform=ax[0].transAxes)
    pts = [(0, 0), (cr, 0), (sw + ct, b), (sw, b)]; pts2 = [(x_, -y_) for x_, y_ in pts]
    for p_ in (pts, pts2): ax[1].fill([q[0] for q in p_], [q[1] for q in p_], color="#c9d6ea", ec="k")
    ax[1].set_aspect("equal"); ax[1].set_title("Planform to model (fin + mirror image), m"); ax[1].set_xlabel("x"); ax[1].set_ylabel("y")
    fig.tight_layout(); fig.savefig(OUT / "fin_expected_polar_and_planform.png", dpi=140)
except Exception as e: print("plot skipped", e)

(OUT / "README_OPENVSP_XFLR5_AVL.md").write_text(f"""# SR-1 fin in OpenVSP / XFLR5 / AVL

Common geometry (fin + mirror image about the body = full wing): semi-span {b*1000:.0f} mm, root chord {cr*1000:.0f} mm, tip chord {ct*1000:.0f} mm, leading-edge sweep distance {sw*1000:.0f} mm
(= {math.degrees(math.atan2(sw, b)):.1f} deg), thickness {t*1000:.0f} mm (t/c about {tc*100:.1f} %), reference area {S_full:.5f} m2, span {b_full:.3f} m.
**Expected result** (project vortex-lattice code): CL_alpha = **{cla:.2f} per rad** (CL = {cla*math.radians(5):.3f} at 5 deg). Agreement within about 10 % is a pass.

## OpenVSP
* Quick way: `File > Run Script` -> `fin_wing.vspscript` (builds the wing and starts a VSPAERO sweep). Untested; if a parameter name fails, enter the values from `fin_geometry.csv` in the Wing tab.
* Manual: Geom > Add > Wing; Sym: XZ planar; section 1: Span {b:.3f} (semi-span), Root chord {cr:.3f}, Tip chord {ct:.3f}, Sweep (LE) {math.degrees(math.atan2(sw, b)):.1f} deg; airfoil: import `{AFOIL}`.
* Analysis: VSPAERO > Vortex Lattice, Mach 0.3, alpha 0-8 deg, Sref {S_full:.5f}, bref {b_full:.3f}, cref {c_mean:.4f}. Read CL_alpha from the polar.
* The fin STL from the CAD (`02_cad/stl/parts/Fin_1.stl`) can be imported (File > Import > STL) for geometry checking, but VSPAERO needs the wing geometry above.

## XFLR5
1. Direct foil design > File > Load > `{AFOIL}`.
2. Wing and plane design > New wing: 2 sections - y=0 mm: chord {cr*1000:.0f}, offset 0; y={b*1000:.0f} mm: chord {ct*1000:.0f}, offset {sw*1000:.0f}; dihedral 0, twist 0; both sections that foil; "Symmetric" ticked (the half wing you enter is mirrored).
3. Analysis: type 1 or 2, V = 30 m/s, alpha 0 to 10 step 2, method VLM2 (or Lifting-line), ignore viscous / body. Read CL vs alpha: slope should be about {cla:.2f}/rad = {cla*math.pi/180:.4f} per degree.

## AVL
`avl fin.avl` then the commands in `avl_commands.txt` (`oper`, `a a 5`, `x`). CL_alpha = CLtot / (5 deg in rad).

Compare, then add one line to your report: "OpenVSP/XFLR5/AVL gives CL_alpha = ... vs project VLM {cla:.2f} (diff ...%)".
""")
print("wrote", OUT, "| expected CLalpha", round(cla, 3))
