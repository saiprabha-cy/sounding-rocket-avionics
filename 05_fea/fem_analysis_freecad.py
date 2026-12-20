# =============================================================================
# SR-1 Kestrel - Stage 5: FEM with FreeCAD FEM workbench + Gmsh + CalculiX   (static, linear, 2nd-order tets)
# Run:   GUI python console:  exec(open(r"C:/path/05_fea/fem_analysis_freecad.py").read())
#        headless:            freecadcmd fem_analysis_freecad.py
# Needs: FreeCAD FEM workbench, `ccx` (CalculiX) and `gmsh` binaries (FreeCAD bundles them on Windows; Linux: apt install calculix-ccx gmsh)
# Cases:  A  fin under limit aerodynamic load        (root fixed, pressure on one face)
#         B  thrust bulkhead BH3 under motor thrust  (rim fixed, pressure on the motor-tube footprint)
#         C  VERIFICATION: clamped disc, uniform pressure  -> compare with closed-form plate theory
# Units: mm, N, MPa (FreeCAD FEM convention).  Results -> CSV + FCStd + .inp in the output folder.
# =============================================================================
import os, sys, math, csv, json, shutil
import FreeCAD as App
import Part, ObjectsFem
from FreeCAD import Vector

# ---- parameters (auto-generated from common/params.py; edit common/params.py then re-run sync script) ----
PARAMS = {'AIRFRAME_MAT': 'G10_fiberglass',
 'BH1_T': 0.008,
 'BH1_X': 0.8,
 'BH2_T': 0.008,
 'BH2_X': 1.08,
 'BH3_T': 0.01,
 'BH3_X': 1.3,
 'BODY_L': 1.65,
 'BULKHEAD_MAT': 'Al6061_T6',
 'CR1_X': 1.33,
 'CR2_X': 1.94,
 'CR_T': 0.01,
 'FIN_LE_ROOT_X': 1.82,
 'FIN_MAT': 'G10_fiberglass',
 'FIN_ROOT': 0.18,
 'FIN_SPAN': 0.07,
 'FIN_SWEEP': 0.09,
 'FIN_T': 0.003,
 'FIN_TIP': 0.06,
 'GRAIN_LENGTH': 0.1354,
 'GRAIN_OD': 0.049,
 'LUMPED': {'avionics': {'m': 0.45, 'x': 0.9440000000000001},
            'hardware_misc': {'m': 0.3, 'x': 1.0},
            'payload': {'m': 1.0, 'x': 0.2},
            'recovery_drogue': {'m': 0.15, 'x': 1.2},
            'recovery_main': {'m': 0.3, 'x': 0.6}},
 'MAIN_DEPLOY_ALT_AGL_M': 300.0,
 'MATERIALS': {'Al6061_T6': {'E': 68900000000.0, 'allow': 276000000.0, 'nu': 0.33, 'rho': 2700.0},
               'G10_fiberglass': {'E': 18600000000.0, 'allow': 240000000.0, 'nu': 0.136, 'rho': 1850.0}},
 'MAX_Q_PA': 66825.227,
 'MAX_THRUST_N': 1121.2,
 'MOTOR_CASE_MASS': 0.95,
 'MOTOR_CASE_OD': 0.054,
 'MOTOR_LENGTH_EST': 0.526,
 'MOTOR_TUBE_OD': 0.06,
 'MOTOR_TUBE_T': 0.002,
 'MOTOR_TUBE_X0': 1.31,
 'NOSE_L': 0.35,
 'NOSE_T': 0.002,
 'N_FINS': 4,
 'N_GRAINS': 3,
 'PROP_MASS': 1.242,
 'R_IN': 0.048,
 'R_OUT': 0.05,
 'SHOULDER_L': 0.05,
 'TOTAL_L': 2.0}

def _out_dir():
    d = os.environ.get("ROCKET_OUT")
    if not d:
        try: d = os.path.dirname(os.path.abspath(__file__))
        except NameError: d = os.path.join(os.path.expanduser("~"), "SR1_FEA_output")
    return d
OUT = _out_dir()
for sub in ("freecad_fem", "calculix_inp", "results"):
    os.makedirs(os.path.join(OUT, sub), exist_ok=True)

# ---- locate solver binaries (set CCX_BIN / GMSH_BIN env vars if they are not on PATH)
ccx = os.environ.get("CCX_BIN") or shutil.which("ccx") or shutil.which("ccx.exe") or shutil.which("ccx_static")
gmsh_bin = os.environ.get("GMSH_BIN") or shutil.which("gmsh") or shutil.which("gmsh.exe")
if ccx:
    p = App.ParamGet("User parameter:BaseApp/Preferences/Mod/Fem/Ccx")
    p.SetBool("UseStandardCcxLocation", False); p.SetString("ccxBinaryPath", ccx)
if gmsh_bin:
    p = App.ParamGet("User parameter:BaseApp/Preferences/Mod/Fem/Gmsh")
    p.SetBool("UseStandardGmshLocation", False); p.SetString("gmshBinaryPath", gmsh_bin)
print("ccx:", ccx, "| gmsh:", gmsh_bin)

MM = 1000.0
MATS = PARAMS["MATERIALS"]
R_IN = PARAMS["R_IN"] * MM
results_rows = []

def material(doc, key):
    m = MATS[key]
    mo = ObjectsFem.makeMaterialSolid(doc, "Mat_" + key)
    mo.Material = {"Name": key, "YoungsModulus": "%g MPa" % (m["E"] / 1e6), "PoissonRatio": "%g" % m["nu"],
                   "Density": "%g kg/m^3" % m["rho"]}
    return mo

def face_name(shape, pred):
    for i, f in enumerate(shape.Faces, start=1):
        if pred(f): return "Face%d" % i
    raise RuntimeError("face not found")

def run_fea(case, shape, mat_key, fixed_face, pressure_face, pressure_mpa, max_len_mm, note=""):
    import femmesh.gmshtools as gt
    from femtools import ccxtools
    doc = App.newDocument(case)
    part = doc.addObject("Part::Feature", case + "_part"); part.Shape = shape
    ana = ObjectsFem.makeAnalysis(doc, "Analysis")
    solver = ObjectsFem.makeSolverCalculiXCcxTools(doc, "CalculiXccxTools")
    # defaults are static + linear in every FreeCAD version (property types of GeometricalNonlinearity differ between versions, so not set)
    solver.WorkingDir = os.path.join(OUT, "calculix_inp", case); os.makedirs(solver.WorkingDir, exist_ok=True)
    ana.addObject(solver)
    ana.addObject(material(doc, mat_key))
    fx = ObjectsFem.makeConstraintFixed(doc, "Fixed"); fx.References = [(part, fixed_face)]; ana.addObject(fx)
    pr = ObjectsFem.makeConstraintPressure(doc, "Pressure"); pr.References = [(part, pressure_face)]
    pr.Pressure = "%.6f MPa" % pressure_mpa; pr.Reversed = False; ana.addObject(pr)
    mesh = ObjectsFem.makeMeshGmsh(doc, "Mesh"); mesh.Shape = part
    mesh.CharacteristicLengthMax = "%g mm" % max_len_mm; mesh.CharacteristicLengthMin = "%g mm" % (max_len_mm / 4)
    mesh.ElementOrder = "2nd"; ana.addObject(mesh)
    doc.recompute()
    gt.GmshTools(mesh).create_mesh()
    doc.recompute()
    n_nodes, n_elem = mesh.FemMesh.NodeCount, mesh.FemMesh.VolumeCount
    fea = ccxtools.FemToolsCcx(ana, solver)
    fea.update_objects(); fea.setup_working_dir(); fea.setup_ccx()
    msg = fea.check_prerequisites()
    if msg: raise RuntimeError("FEM prerequisites failed: %s" % msg)
    fea.purge_results(); fea.write_inp_file(); fea.ccx_run(); fea.load_results()
    res = [o for o in doc.Objects if o.isDerivedFrom("Fem::FemResultObject")]
    if not res: raise RuntimeError("no result object - CalculiX did not finish (see %s)" % solver.WorkingDir)
    r = res[0]
    vm = max(r.vonMises); disp = max(r.DisplacementLengths)
    inp = fea.inp_file_name
    shutil.copy(inp, os.path.join(OUT, "calculix_inp", case + ".inp"))
    # dump nodal results (x,y,z in mm, von Mises in MPa, displacement magnitude in mm) for plotting with matplotlib (05_fea/make_fea_figures.py)
    nodes = r.Mesh.FemMesh.Nodes
    with open(os.path.join(OUT, "results", case + "_nodes.csv"), "w") as fh:
        fh.write("x_mm,y_mm,z_mm,vonmises_MPa,disp_mm\n")
        for i, nid in enumerate(r.NodeNumbers):
            p_ = nodes[nid]
            fh.write("%.4f,%.4f,%.4f,%.5f,%.6f\n" % (p_.x, p_.y, p_.z, r.vonMises[i], r.DisplacementLengths[i]))
    doc.saveAs(os.path.join(OUT, "freecad_fem", case + ".FCStd"))
    allow = MATS[mat_key]["allow"] / 1e6
    row = dict(case=case, material=mat_key, nodes=n_nodes, tets=n_elem, pressure_MPa=pressure_mpa, vonmises_max_MPa=vm,
               displacement_max_mm=disp, allowable_MPa=allow, safety_factor=allow / vm if vm > 0 else float("inf"), note=note)
    results_rows.append(row)
    print("[%s] nodes=%d tets=%d  sigma_vm,max=%.2f MPa  u_max=%.4f mm  SF=%.1f" % (case, n_nodes, n_elem, vm, disp, row["safety_factor"]))
    return row

# ------------------------------------------------------------------ geometry builders (mm)
def make_fin():
    R = PARAMS["R_OUT"] * MM; cr, ct = PARAMS["FIN_ROOT"] * MM, PARAMS["FIN_TIP"] * MM
    span, sweep, t = PARAMS["FIN_SPAN"] * MM, PARAMS["FIN_SWEEP"] * MM, PARAMS["FIN_T"] * MM
    pts = [Vector(0, R, -t / 2), Vector(cr, R, -t / 2), Vector(sweep + ct, R + span, -t / 2), Vector(sweep, R + span, -t / 2)]
    pts.append(pts[0])
    return Part.Face(Part.makePolygon(pts)).extrude(Vector(0, 0, t)), R, t

def make_disc(x0, t, with_footprint_r=None):
    X = Vector(1, 0, 0)
    disc = Part.makeCylinder(R_IN, t, Vector(x0, 0, 0), X)
    if with_footprint_r:       # split the aft face with a circular footprint so a load can be put on part of it
        core = Part.makeCylinder(with_footprint_r, t, Vector(x0, 0, 0), X)
        ring = disc.cut(core)
        return ring.fuse(core)           # fuse WITHOUT refine -> inner circle edge is kept on the faces
    return disc

# ------------------------------------------------------------------ Case A : fin
q_max = PARAMS["MAX_Q_PA"]
span_m, ar_ = PARAMS["FIN_SPAN"], None
A_fin = 0.5 * (PARAMS["FIN_ROOT"] + PARAMS["FIN_TIP"]) * PARAMS["FIN_SPAN"]
AR = 2.0 * PARAMS["FIN_SPAN"] ** 2 / A_fin                           # effective AR: the body acts as a reflection plane (checked with a VLM in 08_extensions)
alpha = math.radians(8.0)                                              # gust / angle-of-attack allowance
CLa = 2 * math.pi * AR / (2 + math.sqrt(4 + AR ** 2))                  # Helmbold low-AR approximation (per rad); ~1.7 (VLM: 1.74)
design_factor = 1.5
p_fin_mpa = q_max * CLa * alpha * design_factor / 1e6
fin, R_, t_ = make_fin()
f_root = face_name(fin, lambda f: abs(f.BoundBox.YMin - R_) < 1e-6 and abs(f.BoundBox.YMax - R_) < 1e-6)
f_side = face_name(fin, lambda f: abs(f.BoundBox.ZMin - t_ / 2) < 1e-6 and abs(f.BoundBox.ZMax - t_ / 2) < 1e-6)
run_fea("A_fin_limit_load", fin, PARAMS["FIN_MAT"], f_root, f_side, p_fin_mpa, 2.0,
        "q_max=%.0f Pa, CLalpha=%.2f/rad, alpha=8 deg, factor 1.5 -> dp=%.4f MPa" % (q_max, CLa, p_fin_mpa))

# ------------------------------------------------------------------ Case B : thrust bulkhead
x0, tb = PARAMS["BH3_X"] * MM, PARAMS["BH3_T"] * MM
r_fp = (PARAMS["MOTOR_TUBE_OD"] * MM / 2) - PARAMS["MOTOR_TUBE_T"] * MM - 1.0        # motor forward-closure footprint (inside the tube)
bh = make_disc(x0, tb, r_fp)
f_rim = face_name(bh, lambda f: abs(f.Surface.Radius - R_IN) < 1e-6 if hasattr(f.Surface, "Radius") else False)
f_aft = face_name(bh, lambda f: f.Surface.__class__.__name__ == "Plane" and abs(f.BoundBox.XMin - (x0 + tb)) < 1e-6 and abs(f.Area - math.pi * r_fp ** 2) < 5.0)
F_thrust = PARAMS["MAX_THRUST_N"] * 1.5
p_bh = F_thrust / (math.pi * r_fp ** 2)
row_b = run_fea("B_thrust_bulkhead", bh, PARAMS["BULKHEAD_MAT"], f_rim, f_aft, p_bh, 3.0,
                "thrust %.0f N (x1.5) over r=%.1f mm footprint, rim fixed (conservative: stiffer than real)" % (F_thrust, r_fp))

# ------------------------------------------------------------------ Case C : verification plate (closed form)
disc = make_disc(x0, tb)
f_rim2 = face_name(disc, lambda f: hasattr(f.Surface, "Radius") and abs(f.Surface.Radius - R_IN) < 1e-6)
f_ft = face_name(disc, lambda f: f.Surface.__class__.__name__ == "Plane" and abs(f.BoundBox.XMin - (x0 + tb)) < 1e-6)
p_ver = 1.0
row_c = run_fea("C_verification_plate", disc, PARAMS["BULKHEAD_MAT"], f_rim2, f_ft, p_ver, 3.0, "uniform 1 MPa, clamped rim")
E = MATS[PARAMS["BULKHEAD_MAT"]]["E"] / 1e6; nu = MATS[PARAMS["BULKHEAD_MAT"]]["nu"]
D = E * tb ** 3 / (12 * (1 - nu ** 2))
w_thin = p_ver * R_IN ** 4 / (64 * D)                   # clamped circular plate, uniform pressure, thin-plate (Kirchhoff) theory
G = E / (2 * (1 + nu))
w_shear = p_ver * R_IN ** 2 / (4 * (5.0 / 6.0) * G * tb)   # first-order shear (Mindlin) correction - the disc is thick, t/a = 0.21
w_an = w_thin + w_shear
s_an = 0.75 * p_ver * (R_IN / tb) ** 2                  # radial stress at the clamped edge (thin-plate)
print("[verification] w_max thin-plate %.5f + shear %.5f = %.5f mm | FEM %.5f mm (%+.1f %%) ; edge stress analytic %.2f MPa, FEM von Mises %.2f MPa"
      % (w_thin, w_shear, w_an, row_c["displacement_max_mm"], 100 * (row_c["displacement_max_mm"] - w_an) / w_an, s_an, row_c["vonmises_max_MPa"]))
row_c.update(analytic_w_mm=w_an, analytic_edge_stress_MPa=s_an)

with open(os.path.join(OUT, "results", "fea_results.json"), "w") as fh:
    json.dump(results_rows, fh, indent=2)
with open(os.path.join(OUT, "safety_factors.csv"), "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["case", "material", "nodes", "tets", "pressure_MPa", "vonmises_max_MPa", "displacement_max_mm",
                                    "allowable_MPa", "safety_factor", "note"])
    for r in results_rows:
        w.writerow([r["case"], r["material"], r["nodes"], r["tets"], "%.5f" % r["pressure_MPa"], "%.3f" % r["vonmises_max_MPa"],
                    "%.5f" % r["displacement_max_mm"], "%.1f" % r["allowable_MPa"], "%.2f" % r["safety_factor"], r["note"]])
import glob
for bak in glob.glob(os.path.join(OUT, "freecad_fem", "*.FCBak")):
    try: os.remove(bak)
    except OSError: pass
print("FEM stage done ->", OUT)
