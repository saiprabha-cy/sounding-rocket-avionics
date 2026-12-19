I spent a week building something I wanted to understand end to end: the *avionics* of a small sounding rocket - in simulation.

What's inside (all open-source tools):
- NASA CEA -> BATES solid motor (L-class, 2895 N s) sized to a 3 km apogee
- FreeCAD parametric model + CalculiX FEM (fin SF 8.6, flutter margin 1.68)
- SU2 supersonic CFD of the nose, RocketPy 6-DoF + OpenRocket cross-checks
- My part: sensor models, a 3-state Kalman filter, flight state machine, CRC telemetry - flown in closed loop

Results: apogee 3005 m, Kalman error 1.3 m RMS, 200 Monte-Carlo flights with random sensor faults -> 100 % correct recovery.

What I'm proudest of is what the testing *broke*: a frozen barometer fooled my filter into firing the drogue 3 s early, and barometer noise + a running maximum triggered a false "apogee". Both fixed and now regression tests.
Honest limits: simulation only, assumptions documented, and OpenRocket disagrees with my drag by ~6 % on apogee (it's in the report).

Repo + report: https://github.com/<your-username>/sounding-rocket-avionics-capstone
I'm looking for avionics / simulation / GNC roles - happy to chat.
#aerospace #avionics #GNC #embedded #simulation #rocketry #opensource
