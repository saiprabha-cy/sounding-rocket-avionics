# SR-1 fin in OpenVSP / XFLR5 / AVL

Common geometry (fin + mirror image about the body = full wing): semi-span 70 mm, root chord 180 mm, tip chord 60 mm, leading-edge sweep distance 90 mm
(= 52.1 deg), thickness 3 mm (t/c about 2.5 %), reference area 0.01680 m2, span 0.140 m.
**Expected result** (project vortex-lattice code): CL_alpha = **1.74 per rad** (CL = 0.152 at 5 deg). Agreement within about 10 % is a pass.

## OpenVSP
* Quick way: `File > Run Script` -> `fin_wing.vspscript` (builds the wing and starts a VSPAERO sweep). Untested; if a parameter name fails, enter the values from `fin_geometry.csv` in the Wing tab.
* Manual: Geom > Add > Wing; Sym: XZ planar; section 1: Span 0.070 (semi-span), Root chord 0.180, Tip chord 0.060, Sweep (LE) 52.1 deg; airfoil: import `fin_symmetric_tc2.5pct.dat`.
* Analysis: VSPAERO > Vortex Lattice, Mach 0.3, alpha 0-8 deg, Sref 0.01680, bref 0.140, cref 0.1200. Read CL_alpha from the polar.
* The fin STL from the CAD (`02_cad/stl/parts/Fin_1.stl`) can be imported (File > Import > STL) for geometry checking, but VSPAERO needs the wing geometry above.

## XFLR5
1. Direct foil design > File > Load > `fin_symmetric_tc2.5pct.dat`.
2. Wing and plane design > New wing: 2 sections - y=0 mm: chord 180, offset 0; y=70 mm: chord 60, offset 90; dihedral 0, twist 0; both sections that foil; "Symmetric" ticked (the half wing you enter is mirrored).
3. Analysis: type 1 or 2, V = 30 m/s, alpha 0 to 10 step 2, method VLM2 (or Lifting-line), ignore viscous / body. Read CL vs alpha: slope should be about 1.74/rad = 0.0304 per degree.

## AVL
`avl fin.avl` then the commands in `avl_commands.txt` (`oper`, `a a 5`, `x`). CL_alpha = CLtot / (5 deg in rad).

Compare, then add one line to your report: "OpenVSP/XFLR5/AVL gives CL_alpha = ... vs project VLM 1.74 (diff ...%)".
