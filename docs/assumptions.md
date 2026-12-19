# Assumptions register

Everything below is an **assumption or model choice**, not a measured fact. Check them before quoting results.

| # | Item | Value used | Where | Why it matters / how to improve |
|---|---|---|---|---|
| A1 | Propellant | AP/Al/HTPB 70/15/15 wt %; HTPB card: C7.3165 H10.3360 O0.1063, dHf -1860 cal/100 g | `01_propulsion/cea_run.py` | CEA result is only as good as the formulation. Replace with your own formulation or supplier data. |
| A2 | Burn rate | 6 mm/s at 50 bar, n = 0.35 (slow-burn APCP) | `common/params.py` | Dominates burn time/thrust shape. Needs static-fire / strand-burner data. |
| A3 | Propellant density | 1800 kg/m3 theoretical x 0.94 | params | Sets propellant mass. |
| A4 | Efficiencies | c* 0.96, Cf 0.97 | params | Typical for small APCP motors; Isp check vs CEA is a self-consistency check only. |
| A5 | Motor case mass | 0.95 kg (54 mm aluminium case + closures + nozzle) | params | Lumped; not designed in this project. |
| A6 | Materials | G10 (E 18.6 GPa, allow 240 MPa), Al6061-T6 (E 68.9 GPa, allow 276 MPa) | params | Typical datasheet values; fibre-glass is not isotropic - FEA uses an isotropic approximation. Verify with supplier. |
| A7 | G10 shear modulus (flutter) | 4 GPa | `05_fea/fin_flutter.py` | Conservative; halving G halves flutter speed by ~30 %. |
| A8 | Drag | empirical (flat-plate friction, humps, base, fin-edge) + SU2 nose wave drag for M>1 | `common/cd_model.py` | OpenRocket's Cd is higher in the transonic range: apogee uncertainty about -6 %. |
| A9 | Parachutes | Cd*A drogue 0.25 m2, main 2.5 m2; instant opening after 0.3 s pyro delay | params / avionics | Real opening shock and inflation time not modelled. |
| A10 | Atmosphere | ISA, constant horizontal wind, no gusts/shear | `common/atmosphere.py` | Real wind profiles matter for drift. |
| A11 | Flight dynamics (fast sim) | 2-D point mass, attitude follows relative wind with a q-dependent lag | `common/sim2d.py` | RocketPy (6-DoF) cross-checks apogee within 0.3 %. Roll, fin misalignment, thrust offset: not modelled. |
| A12 | Sensors | noise/bias values typical of MEMS IMU + barometer | params | Replace by datasheet values of your chosen parts (e.g. ICM-42688, BMP388). |
| A13 | Fin load | limit load = q_max x CL_alpha x 8 deg x 1.5 (design factor); CL_alpha from Helmbold with reflection-plane AR, confirmed by VLM | FEM script | Static only; no flutter in FEM (analytic Martin estimate instead). |
| A14 | Thrust bulkhead | thrust x 1.5 over the motor-tube footprint, rim fully clamped | FEM script | Clamped rim is stiffer than reality (lower stress). Verification case shows the solver is right; the boundary condition is the assumption. |
| A15 | CFD | axisymmetric Euler, no fins, no viscosity, no angle of attack | `04_cfd` | Nose wave drag only; mesh study shows +/-15 % convergence uncertainty. |
| A16 | Launch site | sea level ISA, latitude 13 deg N | RocketPy/OpenRocket inputs | Change `LAUNCH_SITE_ELEV_M` etc. if flying at altitude. |
