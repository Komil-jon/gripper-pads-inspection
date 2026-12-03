# OpenReview form: text to paste

## Title

Toward Load-Capacity Assessment of Robotic Gripper Pads via Camera-Guided Laser Profiling

## Keywords (decreasing order of importance)

1. Robot Perception, Sensing & Vision
2. Grasping & Manipulation
3. Assembly, Logistics and Manufacturing

## TL;DR

A conveyor cell finds gripper pads with a camera and brings each to a laser profiler, to test whether measured damage geometry predicts the load a worn pad can still carry better than its appearance does.

## Abstract

Two-finger robot grippers hold parts through replaceable pads, and where the parts are hard, as in machine tending or the handling of castings, sheet metal and glass, those pads scratch, cut and wear. A worn pad can let a part slip or drop, a risk to people, products and uptime, yet pads are replaced on a schedule or after a visual check. Visual anomaly detection measures how unusual a pad looks, while its condition is the load it can still carry, which depends on the depth and orientation of damage. This paper tests three hypotheses: an image anomaly score does not predict load capacity (H1); laser-measured damage geometry, registered to the pad's CAD model, does (H2); and a camera-guided conveyor without an encoder can present each pad to a laser line within a millimetre, with its residual errors caused by perception (H3). On a conveyor cell built for these tests, the vision pipeline found 21 of 22 printed pads in a fresh session with no false detections, and camera-guided positioning stopped all 20 ruler-checked pads before the laser line, 15 within $\pm 1$ mm of target. The same data show where appearance fails: intact translucent pads score as high as scratched ones, and a finer image does not help. Stage 2 adds laser metrology, CAD registration and robot-arm load tests on 48 pads, judged by decision rules fixed in this paper.
