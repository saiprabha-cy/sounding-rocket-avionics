# Scope coverage: the 9 programme titles -> modules (with honest depth)

The brochure listed nine training tracks. This capstone does **not** claim equal depth in all nine; it builds one integrated project in which each topic has a clearly bounded module.

| Programme title | Where it lives | Depth | What exists / what does not |
|---|---|---|---|
| Advanced Rocket Design & Propulsion Technology | `01_propulsion` | **Deep** | NASA CEA analysis, BATES grain, nozzle, internal ballistics, sized to apogee. No real motor testing. |
| Flight Vehicle Design & Computational Analysis | `03_trajectory` | **Deep** | Fast 2-D sim + RocketPy 6-DoF + OpenRocket, Barrowman stability, cross-validation. |
| Advanced CFD & Flow Simulation | `04_cfd` | **Medium-deep** | Gmsh axisymmetric mesh, SU2 Euler, mesh study, post-processing. No viscous/fin CFD. |
| Advanced Aerospace & Space Vehicle CFD Simulation | `04_cfd` (M = 1.1-2.0 nose wave drag, flow-field figures) | Medium | Supersonic inviscid only; no heating analysis. |
| Advanced FEA, Stress & Structural Performance | `05_fea` | **Deep** | FreeCAD FEM + CalculiX, 3 cases incl. a closed-form verification, flutter. |
| Advanced CAD, CAE & Product Development | `02_cad` | Medium | Parametric FreeCAD assembly (12 parts), mass properties, STEP/STL, interference check, drawings. No tolerances/manufacturing drawings. |
| Autonomous Aerial Systems Design (UAV, autonomy, mission planning) | `06_avionics`, `07_monte_carlo` | **Deep (for rockets)** | Autonomous flight logic, estimation, fault handling, telemetry. The UAV itself is not designed. |
| Orbital Vehicle Design & Simulation | `08_extensions/orbital`, `08_extensions/gmat` | Light | delta-v / Hohmann / J2 analysis; GMAT script provided (not run in the build environment). |
| Advanced Aircraft Design & Aerodynamic Simulation | `08_extensions/aircraft_openvsp` | Light | Vortex-lattice analysis of the fin (OpenVSP/XFLR5 stand-in) + step-by-step OpenVSP/XFLR5 instructions. No aircraft designed. |

How to describe this on a CV: *"capstone integrating propulsion, CAD, CFD, FEA, trajectory and flight-software modules; deep on propulsion sizing, trajectory validation, FEA and avionics; introductory on orbital and aircraft aerodynamics."*
