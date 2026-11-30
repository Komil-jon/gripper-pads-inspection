# Dummy-load and stability check

This procedure screens the **complete assembled station**, including its old bridge, centre splices, columns and bench restraint. Passing it is not a certified load rating or proof of micrometre scanning accuracy. Keep the real scanner off the prototype until the dummy checks are satisfactory.

1. Check the printed parts for cracks, poor layer bonding, warp and loose fasteners. Secure the frame on the bench, stop/disconnect conveyor motion and keep the laser unpowered. Fit the tethers. Test over a protected area so a failed prototype cannot damage equipment.
2. Use a rigid inert dummy that bolts to the three scanner holes of panel 06 and puts the ballast near the real scanner's nominal centre: approximately **X0, Y119.5, Z531.5 mm** in the CAD frame. An unshaped hanging bag at the panel edge does not reproduce the same moment. Make the dummy so it cannot slide off; do not test with the borrowed instrument as ballast.
3. Use an indicator or equivalent instrument with sufficient resolution to measure vertical deflection **and** roll at two points on the scanner/dummy. Record the unloaded baseline against a bench-fixed reference. Track the bridge centre and a column too, so frame movement can be distinguished from fixture movement.
4. Add ballast gradually: **0.21, 0.43, 0.64 and 0.85 kg instrument-equivalent mass**, pausing and recording motion at each stage. The printed panel stays fitted, so its own weight is already present. Stop immediately for cracking, opening layer lines, rocking, slipping, accelerating movement or loss of bench stability. Correct the cause before continuing.
5. At 0.85 kg, record deflection and roll after **1 minute, 10 minutes, 1 hour and 8 hours** in a controlled test. Remove the load and record the residual offset. Increasing sag, non-recovering set or an unstable joint means the PLA/frame arrangement needs reinforcement or a metal support.
6. Only after a stable service-load test, a supervised test can progress to **1.28 kg and then 1.70 kg instrument-equivalent mass**. This is 1.5× and 2× the scanner mass, **not** a claimed factor of safety for the entire assembly. Avoid shocks and do not leave an overload unattended. Unload and inspect all joints afterwards.
7. Check camera refitting by removing and reseating its cassette at least five times without touching the M5 slide/clamp screws. Record the displacement of a fixed target in the actual camera stream. Test the selected height pair, not just the middle pair.
8. With a stable dummy at service load, run the conveyor and compare movement with the stationary-belt baseline. After the real sensor is permitted and fitted, scan a reference plane repeatedly to establish the actual dynamic noise and drift. Surface-damage resolution depends on this measured noise as well as the sensor's specification.

Choose allowable displacement/roll and drift from the required measurement error budget **before treating the mount as accepted**. If the smallest relevant defect depth is tens of micrometres, a test that merely shows sub-millimetre sag is insufficient. Static sag can be calibrated only while it remains stable; varying sag, vibration and creep cannot be assumed away.

| Load / condition | Vertical deflection | Roll / two-point difference | Time / temperature | Residual after unloading | Observation |
|---|---|---|---|---|---|
| Unloaded | | | | | |
| 0.21 kg | | | | | |
| 0.43 kg | | | | | |
| 0.64 kg | | | | | |
| 0.85 kg · 1 min | | | | | |
| 0.85 kg · 10 min | | | | | |
| 0.85 kg · 1 hour | | | | | |
| 0.85 kg · 8 hours | | | | | |
| 1.28 kg, if appropriate | | | | | |
| 1.70 kg, if appropriate | | | | | |
| Service dummy + moving belt | | | | | |
| Five camera refits | | | | | |

These entries are intentionally blank: no physical test has been performed by the CAD generator.
