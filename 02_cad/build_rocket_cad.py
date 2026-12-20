# =============================================================================
# SR-1 Kestrel  -  FreeCAD parametric build  (Stage 2: CAD & mass properties)
# Run ANY of these ways (FreeCAD 0.21 / 1.0 / 1.1+):
#   GUI python console:   exec(open(r"C:/path/to/02_cad/build_rocket_cad.py").read())
#                         (or paste the whole file into the console)
#   Headless:             freecadcmd build_rocket_cad.py
# Output folder: env var ROCKET_OUT, else the folder of this file, else ~/SR1_CAD_output
# Units inside FreeCAD = mm.  Mass properties are written in SI.
# =============================================================================
import os, math, json, csv
import FreeCAD as App
import Part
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
        try:
            d = os.path.dirname(os.path.abspath(__file__))
        except NameError:
            d = os.path.join(os.path.expanduser("~"), "SR1_CAD_output")
    return d

OUT = _out_dir()
for sub in ("freecad", "step", "stl", "drawings"):
    os.makedirs(os.path.join(OUT, sub), exist_ok=True)

MM = 1000.0
R = PARAMS["R_OUT"] * MM;  RI = PARAMS["R_IN"] * MM
L_NOSE = PARAMS["NOSE_L"] * MM;  T_NOSE = PARAMS["NOSE_T"] * MM
L_TOT = PARAMS["TOTAL_L"] * MM
X_AXIS = Vector(1, 0, 0)
ORIGIN = Vector(0, 0, 0)

doc = App.newDocument("SR1_Kestrel")
parts = {}          # name -> (shape, material key)

def add_part(name, shape, mat):
    obj = doc.addObject("Part::Feature", name)
    obj.Shape = shape
    parts[name] = (obj, mat)
    return obj

def revolve_profile(edges):
    wire = Part.Wire(edges)
    face = Part.Face(wire)
    return face.revolve(ORIGIN, X_AXIS, 360)

# ---------------------------------------------------------------- nose cone (tangent ogive = circular arc)
rho = (R * R + L_NOSE * L_NOSE) / (2.0 * R)           # ogive radius
def ogive_r(x, Lx=L_NOSE, Rx=R):
    rho_ = (Rx * Rx + Lx * Lx) / (2.0 * Rx)
    return math.sqrt(max(rho_ * rho_ - (Lx - x) ** 2, 0.0)) + Rx - rho_

# outer solid: arc (0,0)->(L,R), lines down to the axis and back
arc_o = Part.Arc(Vector(0, 0, 0), Vector(L_NOSE / 2, ogive_r(L_NOSE / 2), 0), Vector(L_NOSE, R, 0)).toShape()
ln1 = Part.makeLine(Vector(L_NOSE, R, 0), Vector(L_NOSE, 0, 0))
ln2 = Part.makeLine(Vector(L_NOSE, 0, 0), Vector(0, 0, 0))
nose_outer = revolve_profile([arc_o, ln1, ln2])

# inner cavity: concentric arc (radius rho - t); extended 1 mm past the aft face so the cut leaves an open shell
rho_i = rho - T_NOSE
xi_tip = L_NOSE - math.sqrt(rho_i ** 2 - (rho - R) ** 2)        # where inner arc meets the axis
yc = R - rho
xm = 0.5 * (xi_tip + L_NOSE)
ym = math.sqrt(max(rho_i ** 2 - (L_NOSE - xm) ** 2, 0.0)) + yc
arc_i = Part.Arc(Vector(xi_tip, 0, 0), Vector(xm, ym, 0), Vector(L_NOSE, R - T_NOSE, 0)).toShape()
li1 = Part.makeLine(Vector(L_NOSE, R - T_NOSE, 0), Vector(L_NOSE + 1.0, R - T_NOSE, 0))
li2 = Part.makeLine(Vector(L_NOSE + 1.0, R - T_NOSE, 0), Vector(L_NOSE + 1.0, 0, 0))
li3 = Part.makeLine(Vector(L_NOSE + 1.0, 0, 0), Vector(xi_tip, 0, 0))
nose_inner = revolve_profile([arc_i, li1, li2, li3])
nose_shell = nose_outer.cut(nose_inner)

# shoulder (coupler) that slides into the body tube
sh_ro = RI - 0.2; sh_ri = sh_ro - 2.0; sh_L = PARAMS["SHOULDER_L"] * MM
shoulder = Part.makeCylinder(sh_ro, sh_L, Vector(L_NOSE, 0, 0), X_AXIS).cut(
    Part.makeCylinder(sh_ri, sh_L, Vector(L_NOSE, 0, 0), X_AXIS))
add_part("NoseCone", nose_shell.fuse(shoulder).removeSplitter(), PARAMS["AIRFRAME_MAT"])

# ---------------------------------------------------------------- body tube
body = Part.makeCylinder(R, L_TOT - L_NOSE, Vector(L_NOSE, 0, 0), X_AXIS).cut(
    Part.makeCylinder(RI, L_TOT - L_NOSE, Vector(L_NOSE, 0, 0), X_AXIS))
add_part("BodyTube", body, PARAMS["AIRFRAME_MAT"])

# ---------------------------------------------------------------- bulkheads (aluminium discs)
for key in ("BH1", "BH2", "BH3"):
    x0 = PARAMS[key + "_X"] * MM; t = PARAMS[key + "_T"] * MM
    add_part("Bulkhead_" + key, Part.makeCylinder(RI, t, Vector(x0, 0, 0), X_AXIS), PARAMS["BULKHEAD_MAT"])

# ---------------------------------------------------------------- motor mount tube + centering rings
rmo = PARAMS["MOTOR_TUBE_OD"] * MM / 2; rmi = rmo - PARAMS["MOTOR_TUBE_T"] * MM
mt_x0 = PARAMS["MOTOR_TUBE_X0"] * MM; mt_L = L_TOT - mt_x0
add_part("MotorTube", Part.makeCylinder(rmo, mt_L, Vector(mt_x0, 0, 0), X_AXIS).cut(
    Part.makeCylinder(rmi, mt_L, Vector(mt_x0, 0, 0), X_AXIS)), PARAMS["AIRFRAME_MAT"])
for key in ("CR1", "CR2"):
    x0 = PARAMS[key + "_X"] * MM; t = PARAMS["CR_T"] * MM
    add_part("CenteringRing_" + key, Part.makeCylinder(RI, t, Vector(x0, 0, 0), X_AXIS).cut(
        Part.makeCylinder(rmo, t, Vector(x0, 0, 0), X_AXIS)), PARAMS["AIRFRAME_MAT"])

# ---------------------------------------------------------------- fins (4x trapezoid, sits on the tube surface)
fx0 = PARAMS["FIN_LE_ROOT_X"] * MM
cr, ct = PARAMS["FIN_ROOT"] * MM, PARAMS["FIN_TIP"] * MM
span, sweep, tfin = PARAMS["FIN_SPAN"] * MM, PARAMS["FIN_SWEEP"] * MM, PARAMS["FIN_T"] * MM
poly = [Vector(fx0, R, -tfin / 2), Vector(fx0 + cr, R, -tfin / 2),
        Vector(fx0 + sweep + ct, R + span, -tfin / 2), Vector(fx0 + sweep, R + span, -tfin / 2)]
poly.append(poly[0])
fin0 = Part.Face(Part.makePolygon(poly)).extrude(Vector(0, 0, tfin))
for k in range(PARAMS["N_FINS"]):
    f = fin0.copy(); f.rotate(ORIGIN, X_AXIS, 360.0 / PARAMS["N_FINS"] * k)
    add_part("Fin_%d" % (k + 1), f, PARAMS["FIN_MAT"])

doc.recompute()

# ---------------------------------------------------------------- mass properties
MATS = PARAMS["MATERIALS"]
rows = []            # (name, mass kg, x_cg m, Ixx_cm, Iyy_cm, Izz_cm  kg m^2, volume cm3)
def _solid_props(shape):
    """volume (mm3), centre of mass (Vector, mm), inertia matrix entries about COM (mm^5, unit density) for any shape."""
    solids = shape.Solids if shape.ShapeType != "Solid" else [shape]
    V = sum(s_.Volume for s_ in solids)
    com = Vector(0, 0, 0)
    for s_ in solids:
        com = com + s_.CenterOfMass * s_.Volume
    com = com * (1.0 / V)
    Ixx = Iyy = Izz = 0.0
    for s_ in solids:
        mi = s_.MatrixOfInertia
        d = s_.CenterOfMass - com
        Ixx += mi.A11 + s_.Volume * (d.y ** 2 + d.z ** 2)
        Iyy += mi.A22 + s_.Volume * (d.x ** 2 + d.z ** 2)
        Izz += mi.A33 + s_.Volume * (d.x ** 2 + d.y ** 2)
    return V, com, Ixx, Iyy, Izz

def struct_row(name, shape, mat):
    rho_ = MATS[mat]["rho"]
    V, com, jx, jy, jz = _solid_props(shape)
    m = V * 1e-9 * rho_
    scale = rho_ * 1e-9 * 1e-6           # unit-density mm^5 -> kg m^2
    return (name, m, com.x / MM, jx * scale, jy * scale, jz * scale, V / 1000.0, com.y / MM, com.z / MM)

for name, (obj, mat) in parts.items():
    rows.append(struct_row(name, obj.Shape, mat))

# parts that are 'valid solids' check
bad = [n for n, (o, m) in parts.items() if (not o.Shape.isValid()) or o.Shape.Volume <= 0]
assert not bad, "Invalid shapes: %s" % bad

lumped_rows = []
for name, d in PARAMS["LUMPED"].items():
    m, x = d["m"], d["x"]
    r_, Lc = 0.040, 0.100
    lumped_rows.append((name, m, x, 0.5 * m * r_ ** 2, m * (3 * r_ ** 2 + Lc ** 2) / 12.0, m * (3 * r_ ** 2 + Lc ** 2) / 12.0, 0.0, 0.0, 0.0))
lumped_nomotor = list(lumped_rows)          # everything except motor case / propellant (RocketPy wants the airframe without motor)
case_m = PARAMS["MOTOR_CASE_MASS"]
mot_len = PARAMS["MOTOR_LENGTH_EST"]
case_x = PARAMS["TOTAL_L"] - 0.5 * mot_len
rc = PARAMS["MOTOR_CASE_OD"] / 2
lumped_rows.append(("motor_case", case_m, case_x, 0.5 * case_m * rc ** 2, case_m * (3 * rc ** 2 + mot_len ** 2) / 12.0,
                    case_m * (3 * rc ** 2 + mot_len ** 2) / 12.0, 0.0, 0.0, 0.0))
prop_m = PARAMS["PROP_MASS"]
prop_x = PARAMS["TOTAL_L"] - mot_len + 0.05 + 0.5 * PARAMS["N_GRAINS"] * PARAMS["GRAIN_LENGTH"]
pr_o = PARAMS["GRAIN_OD"] / 2
prop_row = ("propellant", prop_m, prop_x, 0.5 * prop_m * (pr_o ** 2), prop_m * (3 * pr_o ** 2 + (PARAMS["N_GRAINS"] * PARAMS["GRAIN_LENGTH"]) ** 2) / 12.0,
            prop_m * (3 * pr_o ** 2 + (PARAMS["N_GRAINS"] * PARAMS["GRAIN_LENGTH"]) ** 2) / 12.0, 0.0, 0.0, 0.0)

def assemble(items):
    M = sum(i[1] for i in items)
    xcg = sum(i[1] * i[2] for i in items) / M
    ycg = sum(i[1] * i[7] for i in items) / M
    zcg = sum(i[1] * i[8] for i in items) / M
    Ixx = sum(i[3] + i[1] * ((i[7] - ycg) ** 2 + (i[8] - zcg) ** 2) for i in items)
    Iyy = sum(i[4] + i[1] * ((i[2] - xcg) ** 2 + (i[8] - zcg) ** 2) for i in items)
    Izz = sum(i[5] + i[1] * ((i[2] - xcg) ** 2 + (i[7] - ycg) ** 2) for i in items)
    return M, xcg, ycg, zcg, Ixx, Iyy, Izz

dry_items = rows + lumped_rows
loaded_items = dry_items + [prop_row]
dry = assemble(dry_items); loaded = assemble(loaded_items)
nomotor = assemble(rows + lumped_nomotor)
struct_mass = sum(r_[1] for r_ in rows)

with open(os.path.join(OUT, "mass_properties.csv"), "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["component", "mass_kg", "x_cg_m_from_nose", "Ixx_kgm2", "Iyy_kgm2", "Izz_kgm2", "volume_cm3"])
    for r_ in dry_items + [prop_row]:
        w.writerow([r_[0], "%.5f" % r_[1], "%.4f" % r_[2], "%.6f" % r_[3], "%.6f" % r_[4], "%.6f" % r_[5], "%.2f" % r_[6]])
    w.writerow([])
    w.writerow(["TOTAL_DRY(no propellant)", "%.4f" % dry[0], "%.4f" % dry[1], "%.5f" % dry[4], "%.5f" % dry[5], "%.5f" % dry[6], ""])
    w.writerow(["TOTAL_LOADED(liftoff)", "%.4f" % loaded[0], "%.4f" % loaded[1], "%.5f" % loaded[4], "%.5f" % loaded[5], "%.5f" % loaded[6], ""])

summary = dict(structure_mass_kg=struct_mass,
               dry=dict(mass_kg=dry[0], x_cg_m=dry[1], Ixx=dry[4], Iyy=dry[5], Izz=dry[6]),
               loaded=dict(mass_kg=loaded[0], x_cg_m=loaded[1], Ixx=loaded[4], Iyy=loaded[5], Izz=loaded[6]),
               airframe_no_motor=dict(mass_kg=nomotor[0], x_cg_m=nomotor[1], Ixx=nomotor[4], Iyy=nomotor[5], Izz=nomotor[6]),
               motor_case=dict(mass_kg=case_m, x_cg_m=case_x),
               per_part={r_[0]: dict(mass_kg=r_[1], x_cg_m=r_[2]) for r_ in rows})
with open(os.path.join(OUT, "mass_properties.json"), "w") as fh:
    json.dump(summary, fh, indent=2)

# ---------------------------------------------------------------- interference QA (touching is OK, overlap is not)
pairs = [("NoseCone", "BodyTube"), ("BodyTube", "Bulkhead_BH1"), ("BodyTube", "Bulkhead_BH2"), ("BodyTube", "Bulkhead_BH3"),
         ("MotorTube", "Bulkhead_BH3"), ("MotorTube", "CenteringRing_CR1"), ("MotorTube", "CenteringRing_CR2"),
         ("BodyTube", "CenteringRing_CR1"), ("BodyTube", "CenteringRing_CR2"), ("BodyTube", "Fin_1"), ("Fin_1", "Fin_2")]
qa = []
for a, b in pairs:
    v = parts[a][0].Shape.common(parts[b][0].Shape).Volume
    qa.append((a, b, v))
with open(os.path.join(OUT, "interference_check.csv"), "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["part_a", "part_b", "overlap_mm3"])
    for a, b, v in qa: w.writerow([a, b, "%.4f" % v])
overl = [(a, b, v) for a, b, v in qa if v > 1.0]

# ---------------------------------------------------------------- outer mold line solid (for CFD / OpenVSP reference)
arc_oml = Part.Arc(Vector(0, 0, 0), Vector(L_NOSE / 2, ogive_r(L_NOSE / 2), 0), Vector(L_NOSE, R, 0)).toShape()
e2 = Part.makeLine(Vector(L_NOSE, R, 0), Vector(L_TOT, R, 0))
e3 = Part.makeLine(Vector(L_TOT, R, 0), Vector(L_TOT, 0, 0))
e4 = Part.makeLine(Vector(L_TOT, 0, 0), Vector(0, 0, 0))
oml = revolve_profile([arc_oml, e2, e3, e4])
oml_obj = doc.addObject("Part::Feature", "OML_Body_for_CFD"); oml_obj.Shape = oml
if App.GuiUp:
    oml_obj.ViewObject.Visibility = False

doc.recompute()

# ---------------------------------------------------------------- exports
asm_shapes = [o.Shape for n, (o, m) in parts.items()]
asm = Part.makeCompound(asm_shapes)
asm.exportStep(os.path.join(OUT, "step", "SR1_Kestrel_assembly.step"))
oml.exportStep(os.path.join(OUT, "step", "SR1_OML_body_only.step"))
for n, (o, m) in parts.items():
    o.Shape.exportStep(os.path.join(OUT, "step", "%s.step" % n))

def write_ascii_stl(shape, path, tol=0.3):
    verts, facets = shape.tessellate(tol)
    with open(path, "w") as fh:
        fh.write("solid sr1\n")
        for (i, j, k) in facets:
            a, b, c = verts[i], verts[j], verts[k]
            n = (b - a).cross(c - a)
            if n.Length > 0: n.normalize()
            fh.write(" facet normal %.6e %.6e %.6e\n  outer loop\n" % (n.x, n.y, n.z))
            for p in (a, b, c):
                fh.write("   vertex %.6e %.6e %.6e\n" % (p.x, p.y, p.z))
            fh.write("  endloop\n endfacet\n")
        fh.write("endsolid sr1\n")
write_ascii_stl(asm, os.path.join(OUT, "stl", "SR1_Kestrel_assembly.stl"))
write_ascii_stl(oml, os.path.join(OUT, "stl", "SR1_OML_body_only.stl"), 0.15)
os.makedirs(os.path.join(OUT, "stl", "parts"), exist_ok=True)
for n, (o, m) in parts.items():                      # one STL per part (also used by 02_cad/make_cad_renders.py)
    write_ascii_stl(o.Shape, os.path.join(OUT, "stl", "parts", "%s.stl" % n), 0.4)

doc.saveAs(os.path.join(OUT, "freecad", "SR1_Kestrel.FCStd"))

try:
    import FreeCADGui as Gui
    if App.GuiUp:
        Gui.ActiveDocument.ActiveView.viewIsometric(); Gui.SendMsgToActiveView("ViewFit")
except Exception:
    pass

print("=" * 70)
print("SR-1 CAD build OK  ->", OUT)
print("parts: %d | structure mass %.3f kg | DRY %.3f kg xcg %.3f m | LOADED %.3f kg xcg %.3f m" %
      (len(parts), struct_mass, dry[0], dry[1], loaded[0], loaded[1]))
print("Ixx/Iyy dry: %.4f / %.4f kg m2" % (dry[4], dry[5]))
print("interference overlaps > 1 mm3:", overl if overl else "none")
print("=" * 70)
