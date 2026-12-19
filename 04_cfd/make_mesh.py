"""
Stage 4a - Gmsh mesh for the 2-D AXISYMMETRIC SU2 case (body of revolution about the x axis, fins NOT included).
Domain (x,r): nose tip at x=0, far-field ~ 30 body lengths radius, wake region 20 L downstream.
Mesh: boundary-layer prism-like quads on the wall (for RANS) + refined triangles near body/wake.
Markers: 'rocket' (wall), 'farfield', 'symmetry' (axis, r=0).
Outputs: mesh/rocket_axi.msh, mesh/rocket_axi.su2 (+ mesh/rocket_axi.vtk for a quick ParaView look)
Usage  : python 04_cfd/make_mesh.py [--level coarse|medium|fine] [--rans]
"""
import argparse, math, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from common import params as P, profile

OUT = ROOT / "04_cfd" / "mesh"; OUT.mkdir(parents=True, exist_ok=True)
LEVELS = {"coarse": 1.0, "medium": 0.6, "fine": 0.4}      # multiplier on element sizes

def build(level="coarse", rans=False, name="rocket_axi"):
    import gmsh
    s = LEVELS[level]
    L, R = P.TOTAL_L, P.R_OUT
    far_r, x_up, x_dn = 25 * L / 2, -12 * L / 2, 20 * L / 2 + L      # far-field extents
    gmsh.initialize(); gmsh.option.setNumber("General.Terminal", 0)
    gmsh.model.add(name); g = gmsh.model.geo
    h_wall, h_far = 0.012 * s, 4.0
    # body profile points (nose arc sampled) + base
    pts = profile.oml_points(n_nose=40)
    ids = [g.addPoint(x, r, 0, 0.02 * s if i < 5 else 0.03 * s) for i, (x, r) in enumerate(pts)]
    nose_spline = g.addSpline(ids[:-1][:])                         # nose arc (tip .. x=NOSE_L)
    p_body_end = g.addPoint(P.TOTAL_L, R, 0, 0.02 * s)
    body = g.addLine(ids[-2], p_body_end)
    p_base_ax = g.addPoint(P.TOTAL_L, 0, 0, 0.02 * s)
    base = g.addLine(p_body_end, p_base_ax)
    # far-field box
    pa = g.addPoint(x_dn, 0, 0, h_far); pb = g.addPoint(x_dn, far_r, 0, h_far)
    pc = g.addPoint(x_up, far_r, 0, h_far); pd = g.addPoint(x_up, 0, 0, h_far)
    l_wake_out = g.addLine(p_base_ax, pa)       # axis behind base
    l_out = g.addLine(pa, pb); l_top = g.addLine(pb, pc); l_in = g.addLine(pc, pd)
    l_ax_up = g.addLine(pd, ids[0])             # axis ahead of the nose
    loop = g.addCurveLoop([nose_spline, body, base, l_wake_out, l_out, l_top, l_in, l_ax_up])
    surf = g.addPlaneSurface([loop])
    g.synchronize()
    # size fields: fine near body/wake, coarse far away
    f_dist = gmsh.model.mesh.field.add("Distance")
    gmsh.model.mesh.field.setNumbers(f_dist, "CurvesList", [nose_spline, body, base])
    gmsh.model.mesh.field.setNumber(f_dist, "Sampling", 200)
    f_th = gmsh.model.mesh.field.add("Threshold")
    gmsh.model.mesh.field.setNumber(f_th, "InField", f_dist)
    gmsh.model.mesh.field.setNumber(f_th, "SizeMin", 0.025 * s); gmsh.model.mesh.field.setNumber(f_th, "SizeMax", h_far)
    gmsh.model.mesh.field.setNumber(f_th, "DistMin", 0.15); gmsh.model.mesh.field.setNumber(f_th, "DistMax", far_r * 0.6)
    fields = [f_th]
    # wake box
    f_box = gmsh.model.mesh.field.add("Box")
    gmsh.model.mesh.field.setNumber(f_box, "VIn", 0.05 * s); gmsh.model.mesh.field.setNumber(f_box, "VOut", h_far)
    gmsh.model.mesh.field.setNumber(f_box, "XMin", -0.3); gmsh.model.mesh.field.setNumber(f_box, "XMax", L + 2.5)
    gmsh.model.mesh.field.setNumber(f_box, "YMin", 0.0); gmsh.model.mesh.field.setNumber(f_box, "YMax", 0.5)
    gmsh.model.mesh.field.setNumber(f_box, "Thickness", 1.5)
    fields.append(f_box)
    if rans:   # boundary layer on the rocket wall (quads), first cell height ~ y+ 1 at cruise
        f_bl = gmsh.model.mesh.field.add("BoundaryLayer")
        gmsh.model.mesh.field.setNumbers(f_bl, "CurvesList", [nose_spline, body, base])
        gmsh.model.mesh.field.setNumber(f_bl, "Size", 2.0e-5); gmsh.model.mesh.field.setNumber(f_bl, "Ratio", 1.2)
        gmsh.model.mesh.field.setNumber(f_bl, "Quads", 1); gmsh.model.mesh.field.setNumber(f_bl, "Thickness", 0.008)
        gmsh.model.mesh.field.setNumber(f_bl, "NbLayers", 22 if level == "coarse" else 28)
        gmsh.model.mesh.field.setAsBoundaryLayer(f_bl)
    f_min = gmsh.model.mesh.field.add("Min"); gmsh.model.mesh.field.setNumbers(f_min, "FieldsList", fields)
    gmsh.model.mesh.field.setAsBackgroundMesh(f_min)
    gmsh.option.setNumber("Mesh.MeshSizeExtendFromBoundary", 0); gmsh.option.setNumber("Mesh.MeshSizeFromPoints", 0)
    gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", 0)
    gmsh.option.setNumber("Mesh.Algorithm", 6)
    gmsh.model.addPhysicalGroup(1, [nose_spline, body, base], 1, "rocket")
    gmsh.model.addPhysicalGroup(1, [l_out, l_top, l_in], 2, "farfield")
    gmsh.model.addPhysicalGroup(1, [l_wake_out, l_ax_up], 3, "symmetry")
    gmsh.model.addPhysicalGroup(2, [surf], 4, "fluid")
    gmsh.model.mesh.generate(2)
    nn = len(gmsh.model.mesh.getNodes()[0]); ne = len(gmsh.model.mesh.getElements(2)[1][0]) if gmsh.model.mesh.getElements(2)[1] else 0
    gmsh.write(str(OUT / f"{name}.msh"))
    write_su2(gmsh, OUT / f"{name}.su2")
    gmsh.write(str(OUT / f"{name}.vtk"))
    gmsh.finalize()
    return nn, ne

def write_su2(gmsh, path):
    """Write the 2-D mesh in native SU2 format (we do it ourselves so marker names are exactly rocket/farfield/symmetry)."""
    tags, coords, _ = gmsh.model.mesh.getNodes()
    etypes, etags, enodes = gmsh.model.mesh.getElements(2)
    used = sorted({int(n) for nodes in enodes for n in nodes})          # drop orphan nodes (SU2 requires every point in an element)
    pos = {int(t): (coords[3*i], coords[3*i+1]) for i, t in enumerate(tags)}
    idx = {t: i for i, t in enumerate(used)}
    xyz = [pos[t] for t in used]
    elems = []
    for et, nodes in zip(etypes, enodes):
        npe = {2: 3, 3: 4}[et]; code = {2: 5, 3: 9}[et]          # SU2: 5 triangle, 9 quad
        for k in range(0, len(nodes), npe):
            elems.append((code, [idx[int(n)] for n in nodes[k:k+npe]]))
    marks = {}
    for dim, ptag in gmsh.model.getPhysicalGroups(1):
        nm = gmsh.model.getPhysicalName(dim, ptag); lines = []
        for ent in gmsh.model.getEntitiesForPhysicalGroup(dim, ptag):
            et, _, en = gmsh.model.mesh.getElements(1, ent)
            for t, nodes in zip(et, en):
                for k in range(0, len(nodes), 2):
                    lines.append((3, [idx[int(nodes[k])], idx[int(nodes[k+1])]]))
        marks[nm] = lines
    with open(path, "w") as f:
        f.write("NDIME= 2\n")
        f.write(f"NELEM= {len(elems)}\n")
        for i, (c, n) in enumerate(elems): f.write(f"{c} " + " ".join(map(str, n)) + f" {i}\n")
        f.write(f"NPOIN= {len(xyz)}\n")
        for i, (x, y) in enumerate(xyz): f.write(f"{x:.10e} {y:.10e} {i}\n")
        f.write(f"NMARK= {len(marks)}\n")
        for nm, lines in marks.items():
            f.write(f"MARKER_TAG= {nm}\nMARKER_ELEMS= {len(lines)}\n")
            for c, n in lines: f.write(f"{c} {n[0]} {n[1]}\n")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--level", default="coarse", choices=list(LEVELS)); ap.add_argument("--rans", action="store_true")
    ap.add_argument("--name", default="rocket_axi")
    a = ap.parse_args()
    nn, ne = build(a.level, a.rans, a.name)
    print(f"mesh '{a.name}' ({a.level}{', RANS BL' if a.rans else ', Euler'}): {nn} nodes, {ne} cells -> {OUT}")
