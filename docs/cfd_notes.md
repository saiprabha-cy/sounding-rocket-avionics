# CFD notes - what the SU2 results can and cannot tell you

* Geometry: body of revolution (nose + cylinder + flat base), **no fins**, zero angle of attack, 2-D axisymmetric (`AXISYMMETRIC= YES`), axis = `MARKER_SYM`.
* Solver: Euler (inviscid), Roe + Venkatakrishnan limiter, implicit, CFL adaptation. 2000 iterations on the fine mesh (~21 000 cells, ~75 s/case on one core).
* SU2's own `CD` in axisymmetric mode is a 2-D force per unit depth, not the 3-D drag. `postprocess.py` therefore integrates pressure from the wall nodes itself: `CD_p = (2 pi / Aref) * integral(Cp r dr)`.
* **Why only the nose wave drag?** For a body with a flat base, the inviscid side/base split of pressure drag is not physical (no pressure recovery, d'Alembert). Only in supersonic flow is the nose pressure integral a well-defined wave drag (disturbances do not travel upstream). So SU2 is run for M = 1.1, 1.3, 1.6, 2.0; below that, the empirical hump is rescaled to the SU2 value at M = 1.1.
* Skin friction (flat-plate correlation) and base drag (empirical) are added from `common/cd_model.py`; fin drag is empirical.
* Mesh study at M = 2: coarse 0.0203, medium 0.0476, fine 0.0580 -> not fully converged (treat as +/- 15 %). Run `python 04_cfd/run_sweep.py --mesh-study` to reproduce.
* Viscous (RANS-SA) path: `python 04_cfd/run_sweep.py --model rans --level coarse --mach 0.8` generates a boundary-layer mesh and the config. It **runs but converges slowly** (residual only about -4 after 1500 iterations with first-order, CFL 0.5) and was *not* used for any result. Treat it as a starting point.
* Nominal flight peaks at M = 1.0 (Monte-Carlo max 1.11), so the supersonic CFD points mainly bound the design space; the transonic drag rise (where this rocket actually flies) is the largest uncertainty.
* Flow-field figure: `python 04_cfd/make_figures.py 2.0`; in ParaView open `04_cfd/su2_cases/euler_fine/M2.00/flow.vtu`, colour by `Mach` (or run `04_cfd/paraview_view.py`).
