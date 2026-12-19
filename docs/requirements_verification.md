# Requirements verification (auto-generated)

| ID | Requirement | Result | Status | Where |
|---|---|---|---|---|
| R1 | Nominal apogee 3000 m AGL ± 300 m | sim2d 3001 m, RocketPy 3005 m, OpenRocket 2814 m | PASS | 03_trajectory |
| R2 | Payload >= 1 kg in the nose | 1.0 kg lumped payload | PASS | common/params.py |
| R3 | Static margin >= 1.5 cal at liftoff and <= 4.0 cal at burnout | 2.24 / 3.28 cal (RocketPy) | PASS | 03_trajectory |
| R4 | Rail-exit speed >= 15 m/s | 19.9 m/s on a 4 m rail | PASS | 03_trajectory |
| R5 | Max Mach <= 1.2 (fin / supersonic effects not modelled beyond this) | nominal 1.00, Monte-Carlo max 1.11 | PASS | 07_monte_carlo |
| R6 | Fin flutter margin >= 1.5 over the trajectory | 1.68 | PASS | 05_fea/fin_flutter.py |
| R7 | Structural safety factor >= 2 on limit load x 1.5 | fin 8.6, thrust bulkhead 39.2 | PASS | 05_fea |
| R8 | Avionics: correct drogue/main/touchdown in >= 95 % of dispersed flights incl. injected sensor faults | 100.0 % of 200 (95 % CI 98.1-100.0 %) | PASS | 07_monte_carlo |
| R9 | Kalman altitude RMS error < 3 m during ascent | nominal 1.25 m, MC mean 2.00 m | PASS | 06_avionics |
| R10 | Chamber pressure <= 80 bar | 60.3 bar | PASS | 01_propulsion |
