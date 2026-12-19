# Environment in which the shipped results were produced

Linux x86-64 sandbox, 1 CPU core, 3 GB RAM, Python 3.12.3 

- numpy 2.5.4
- scipy 1.18.1
- matplotlib 3.11.2
- rocketpy 1.14.0
- gmsh 4.15.2
- meshio 5.3.5
- cea 3.3.4
- pytest 9.2.0
- yaml 6.0.3
- FreeCAD 26.3 (conda-forge, headless freecadcmd) with its Fem workbench
- CalculiX ccx 2.24 (conda-forge)
- SU2 8.x (conda-forge), executed serially
- OpenRocket 23.09 (jar from GitHub releases), OpenJDK 21, run headless through its core API
- NOT available: GMAT, OpenVSP, XFLR5, ParaView (files/instructions only)

Total wall time of the full pipeline on this machine: about 15-20 minutes (CFD ~6 min, Monte Carlo ~2.5 min).
