# Validation log (auto-generated - do not edit by hand)

Every cross-check in the project. A PASS means agreement within the stated tolerance; it does NOT mean the design is flight-qualified.

| Stage | Check | Reference | Value | Diff | Tol | Status |
|---|---|---|---|---|---|---|
| 05_FEA | Fin flutter (Martin/NACA TN D-4197), min V_f/V along trajectory | - | min margin 1.7 at t=3.5 s, h=491 m, V=338 m/s (requirement >= 1.5) | - | - | PASS |
| 07_MC | Avionics success rate over 200 dispersed flights (incl. injected faults) | - | 100.0 % (95 % CI 98.1-100.0 %), requirement >= 95 % | - | - | PASS |
| 08_EXT | Fin CLalpha (fin alone): Barrowman vs VLM | VLM: 1.743 /rad | Barrowman: 1.678 /rad | -3.75 % | ±10.0 % | PASS |
| 08_EXT | Fin CLalpha (with reflection): VLM vs Helmbold | Helmbold: 1.699 /rad | VLM: 1.743 /rad | +2.62 % | ±15.0 % | PASS |
| 08_EXT | VLM rectangular wing AR=5 CLalpha vs Helmbold | Helmbold: 4.254 /rad | VLM: 4.114 /rad | -3.29 % | ±5.0 % | PASS |
