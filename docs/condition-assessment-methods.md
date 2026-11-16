# From pad damage to functional condition and load capacity

Research checked: **16 November 2026**. This is a method selection and validation
plan. The proposed force predictors below are not implemented or experimentally
validated in this repository.

## Recommendation

Use the existing camera pipeline to locate the pad and flag unusual appearance.
Register the measured laser surface to the correct CAD and an undamaged scan of
the same specimen. Extract damage geometry with measurement uncertainty. Start
with one controlled **force-at-first-slip** experiment, then fit an interpretable
regression model using those measured forces. Add structural simulation for a
separately defined deformation, fracture or tear limit.

The key distinction is between **the object slipping** and **the pad failing**.
Material name, CAD and visible scratch size alone do not determine either limit.
Load direction, contact object, grip preload, mounting, manufacturing history and
test conditions are part of the prediction input. A force in N, a torque in N·m,
impact resistance and fatigue life are different targets.

## What the repository has

- [Camera anomaly stage](surface-damage.md): contact-masked PatchCore in
  [`src/gripper_cv/anomaly.py`](../src/gripper_cv/anomaly.py). It measures appearance
  novelty; its score is neither damage severity nor a force prediction.
- [Scan analysis](../src/gripper_station/surface.py): height statistics, plane
  residual and stream quality. It does not yet register scan data to CAD, measure
  individual scratches or estimate remaining strength.
- [Fingertip CAD assets](../assets/) and a
  [confirmed contact-face reference](hand-e-contact-rule.md). A manufacturer's
  model name does not establish the material or mechanical properties of a
  locally printed replica; match the physical specimen to its actual file and
  manufacturing record. Verify CAD units and scale.
- The reviewed images and masks support vision training. They are not a dataset
  of paired damage measurements and mechanical outcomes. No load-capacity model,
  material-characterisation pipeline or validated force labels were found in the
  inspected `src`, `scripts`, `configs` and `docs`.

## Candidate algorithms and their roles

| Method | What it produces | Inputs still needed | Selection |
| --- | --- | --- | --- |
| PatchCore [1] | Appearance anomaly map and score | Representative undamaged images and independent damaged-pad evaluation | Keep the existing implementation; calibrate by material/session |
| Constrained point-to-plane ICP [2], followed by surface residual analysis | Pose alignment, local surface loss, groove geometry | Physical scan coordinates, CAD scale, fixtures/features and reference scans | First geometry baseline |
| Coulomb friction cones and bounded grasp-wrench optimisation [3] | Maximum modelled disturbance in a specified direction before slip | Measured friction for both contacting materials, contact geometry and normal-force limits | First mechanics baseline |
| Xydas–Kao soft-finger contact / friction limit surfaces [4] | Coupled shear-force and torsional resistance of a compliant contact | Contact-area-versus-load and friction measurements | Relevant extension for flexible pads |
| Nonlinear contact FEA with fitted Neo-Hookean, Mooney–Rivlin or Ogden response [5] | Deformation, contact pressure and stress under load | Stress–strain data, mounting/contact conditions and friction; separate failure law | Flexible-pad structural/contact study |
| Print-aware FEA and material-specific failure criteria [6] | Structural deformation and failure-load estimates | Actual print orientation, interfaces, material response and failure calibration | PLA/rigid-print study; do not assume isotropic bulk plastic |
| Equivalent Material Concept (EMC) combined with a J-integral criterion [13] | Notched-part fracture-load estimates | Material response, notch geometry and validation against the relevant load mode | Published printed-polymer precedent; investigate after baseline tests |
| J-integral / fracture criteria; later cohesive-zone or phase-field models [7,8] | Crack-driving force or simulated crack progression | Crack geometry, fracture/tear data, appropriate constitutive law and mesh convergence | Later, for observed structural cracking |
| Gaussian-process regression (GPR), compared with a simple regression baseline [9] | Experimental force prediction and model uncertainty | Paired scans, materials, test conditions and measured outcomes | First force predictor after tests |
| Split conformal prediction [10] | Calibrated prediction intervals under its sampling assumptions | Independent calibration specimens and sufficient data | Evaluate after the force model; not a universal guarantee |
| M3DM RGB–3D anomaly fusion [11] | Joint appearance/shape anomaly localisation | Registered RGB and 3D data plus representative normal examples | Later comparison; does not itself predict force |

These are building blocks, not a published end-to-end predictor validated on our
printed pads. The selections and sequence are this project's engineering proposal.

### Geometry: compare against both CAD and the actual pristine specimen

1. Reconstruct physical scan coordinates from verified motion/trigger information;
   host receive time alone does not establish position. Keep original profiles,
   invalid samples and the extra data before/after the pad.
2. Establish coarse pose from fixtures, known edges or camera/CAD correspondences.
   Refine rigid alignment using intact regions and point-to-plane ICP. A flat
   contact patch alone cannot constrain every pose degree of freedom; report
   ambiguous alignment rather than manufacturing a confident registration.
3. Use CAD to locate the intended contact patch, thickness, mounting and local
   geometry. Use a repeatable undamaged scan to separate existing print texture
   and dimensional error from newly introduced damage. Do not use non-rigid
   registration that can deform a defect away.
4. Subtract the appropriate reference surface along its normal. Segment residual
   regions only above an experimentally established detection limit; estimate
   scratch length, depth, width, orientation, removed volume, position relative to
   mounts/edges and remaining local thickness where observable. Retain missing
   regions as unknown, not zero damage or interpolated evidence of an intact face.
5. Repeat scans to quantify registration and measurement variability. Report
   bounded/unknown values for features narrower than the sampling or optical
   capability. An open surface scan cannot establish hidden crack depth, internal
   delamination or an intact underside.

ICP is a registration algorithm [2]; the residual extraction above is a proposed
project workflow, not a force-capacity theorem. The scanner's
[sampling and interface limits](integration/scancontrol-2700.md) still apply.

### Slip: an explicit force model before a complicated predictor

For a single idealised dry contact, the basic bound is
`|F_t| <= mu_s * N`, with measured static coefficient `mu_s` and normal load `N` [3].
For two identical opposed contacts, a centred tangential pull, equal **per-pad**
normal load `N`, no significant moment and no adhesion, the simple total bound is
`F_pull <= 2 * mu_s * N`. It does not apply unchanged to off-centre loads, soft
torsional contacts, mechanical interlocking or a failing pad/mount.

For a general grasp, maximise a multiplier of a specified disturbance wrench
subject to force/moment equilibrium, each contact's friction cone, measured
normal-force limits and actuator limits. Polyhedral cones permit linear
programming; quadratic cones permit second-order cone formulations. Force
closure alone does not provide a finite load rating: realistic force limits must
be included [3]. Soft-contact limit surfaces can add resistance to twisting [4].

Fit friction or direct slip force against damage and conditions. Do not assume
that every scratch reduces friction monotonically: a relevant soft-pad study
found a trade-off between friction magnitude and stick–slip stability across
textures and conditions [12]. Its silicone results do not supply coefficients
for our PLA/resin/Flexible 50A specimens. If the measured force trace exhibits
stick–slip, retain its fluctuations as an additional stability outcome.

### Structural capacity: simulate the correct material and loading

For a flexible specimen, fit a suitable hyperelastic model to measured data and
include large deformation and contact [5]. A hyperelastic stress result by itself
is not a tear or failure prediction. Time-dependent response may also need a
viscoelastic model for the selected speed/dwell range.

For a rigid printed specimen, use measured elastic/plastic response and an
appropriate failure criterion. Print-direction effects and interface failure can
matter [6]. A single datasheet tensile strength or Shore hardness is insufficient
to define every required constitutive/failure parameter.

For a genuine crack, compare a valid crack-driving quantity with measured
resistance; advanced J-integral and phase-field implementations exist [7,8]. A
particularly relevant paper combined the Equivalent Material Concept with a
J-integral criterion and tested U-notched FDM polycarbonate and nylon under
mode-I and mixed-mode loading [13]. This establishes a useful precedent, not
transferable strength coefficients for PLA, resin or Flexible 50A. The
choice must match the material, deformation regime and crack mode. Notch/fracture
research on other printed polymers is supporting methodology, not calibration
for these pads. Check local mesh convergence around the measured defect; do not
invent a sub-resolution crack-tip radius to obtain a precise failure force.

Run separate models/tests for mounting failure, excessive deformation, fracture
and tear where relevant. Combine limits only for the same specified load case.
A one-time surface scan cannot establish remaining fatigue life without usage
history, cyclic tests and a validated degradation model.

### Experimental prediction: small, traceable inputs before a large network

Start with a few measured features: depth/thickness, affected area, orientation
relative to pull, proximity to an edge or mount, material/build batch, normal
preload and counterpart surface. Compare a simple linear/ridge baseline with
GPR [9]. Separate material models may be preferable until cross-material transfer
is demonstrated. CAD and FEA features can later inform a surrogate or a model of
the discrepancy between simulated and measured load.

Keep all views, repeated scans and progressive damage states of one physical
specimen in the same data partition. Hold out physical specimens and capture/
manufacturing sessions; fit preprocessing only on training data. If generalising
to a new design is claimed, also hold out designs. A large count of photos does
not increase the count of independent force-tested specimens.

Evaluate force error in N, bias, interval coverage/width and errors near the
chosen operating limit. Check that material/preload-only baselines are improved
by adding damage measurements. GPR posterior uncertainty is model-dependent.
Conformal intervals require suitable independent/exchangeable calibration cases
and provide marginal coverage, not guaranteed coverage for each pad or a new
material [10]. Repeated measurements of one pad are not independent calibration
specimens. Abstain outside the validated material/design/load envelope.

## First experiment and records

Proposed initial scope: **one geometry, one material, one counterpart surface,
one controlled pull direction and a measured preload**, expanded only after a
repeatable baseline is established. Start with undamaged and deliberately
damaged spare specimens; retain undamaged controls and multiple physical
replicates. Choose sample count after a pilot estimates variability and the
smallest functional change worth resolving, not by counting repeated images.

For every observation retain:

| Record | Required contents |
| --- | --- |
| Specimen | Physical ID, actual material/product/batch, print process/orientation/layers/infill where applicable, cure/postprocessing, CAD file hash/units and measured dimensions |
| Material | Property source and test conditions, measured stress–strain/friction/failure data as needed; distinguish handbook, datasheet, assumed and measured values |
| Inspection | Before/after image and raw scan IDs; camera/scanner/motion calibration IDs; reference scan; visible coverage, registration error, defect measurements and uncertainty |
| Load case | Counterpart material/finish/geometry, per-pad versus total preload, load direction/location, speed, dwell, temperature/environment and mounting |
| Outcome | Calibrated force/displacement/time trace, first-slip criterion and measured force, maximum applied force, fracture/tear/deformation outcome, repeat number and acquisition quality |

Inspect before each trial; repeated tests can themselves change condition.
Record test order and cumulative exposure. If no slip/failure occurs before the
test limit, store a lower bound (`capacity > applied load`) rather than labelling
the maximum applied force as the actual capacity. Destructive tests need separate
specimens or an explicit end-of-life test stage. Use independent dimensional/
microscopy/profilometry evidence where needed to validate defect measurements.

## What the interface should eventually report

- Measured defect geometry and uncertainty, tied to the CAD and reference scan.
- Predicted force at first slip **for a named load case**, with prediction interval
  and validation status. Structural limits remain separate outputs.
- Relative capacity versus an undamaged baseline under matched conditions.
  Define the denominator and uncertainty; do not equate anomaly score or damaged
  area percentage with percentage strength lost.
- Condition categories such as within tested envelope, review required, or
  insufficient evidence. Acceptance requires a stated task demand and a justified
  decision policy. A lower prediction bound is not automatically a certified safe
  working load, and an unmeasured/unsupported case should show no force number.

## Implementation order and continuation

1. Finish live scanner acquisition and repeated reference scans; validate the
   observable defect scale. Preserve the complete stream around the analysis ROI.
2. Add a specimen/material/CAD registry and load-test records with units and
   provenance. Keep missing properties unknown.
3. Implement constrained registration and damage features; test with known
   geometric references, then verify real scan repeatability.
4. Run the controlled first-slip experiment. Fit the simple mechanics and
   regression baselines, then evaluate held-out specimens and uncertainty.
5. Add selected FEA cases and RGB–3D fusion only where they improve the measured
   prediction or explain a failure mode. Extend to additional materials and load
   cases through separate validation.

No new dependencies, trained force model, synthetic force labels, FEA solver or
dashboard force estimate were added by this research update.

## Primary sources

1. Roth et al., **Towards Total Recall in Industrial Anomaly Detection**, CVPR
   2022. [Paper](https://arxiv.org/abs/2106.08265). PatchCore; supports anomaly
   localisation, not mechanical capacity.
2. Open3D, **ICP registration**.
   [Official documentation](https://www.open3d.org/docs/latest/tutorial/pipelines/icp_registration.html).
   Existing point-to-point and point-to-plane implementations.
3. Lynch and Park, **Modern Robotics**, chapter 12:
   [friction](https://modernrobotics.northwestern.edu/nu-gm-book-resource/12-2-1-friction/)
   and [force closure](https://modernrobotics.northwestern.edu/nu-gm-book-resource/12-2-3-force-closure/).
   Friction/wrench cones and the distinction between closure and bounded capacity.
4. Xydas and Kao, **Modeling of Contact Mechanics and Friction Limit Surfaces for
   Soft Fingers in Robotics, with Experimental Results**, IJRR 18(9), 1999.
   [Publisher abstract](https://journals.sagepub.com/doi/10.1177/02783649922066673).
   Full text is access-restricted; conclusions here use the available abstract.
5. FEBio, [solid module](https://febiosoftware.github.io/febio-docs/features/modules/module_solid/)
   and [elastic materials](https://febiosoftware.github.io/febio-docs/user/chapter4/4.1-elastic-solids/).
   Official nonlinear contact and constitutive-model documentation.
6. Seibel and Kiendl, **A finite element approach for modelling the fracture
   behaviour of unidirectional FFF-printed parts**, 2025.
   [Author manuscript](https://arxiv.org/html/2502.19911v1). Evidence for the
   importance of print orientation and choice of failure representation; its
   fitted specimen model is not transferable unchanged to our prints.
7. MOOSE, [Fracture Integrals](https://mooseframework.inl.gov/modules/solid_mechanics/FractureIntegrals.html).
   Official J-integral implementation guidance.
8. MOOSE, [Compute Cracked Stress](https://mooseframework.inl.gov/moose/source/materials/ComputeCrackedStress.html).
   Official phase-field fracture implementation, including material parameters.
9. scikit-learn, [GaussianProcessRegressor](https://scikit-learn.org/stable/modules/generated/sklearn.gaussian_process.GaussianProcessRegressor.html).
   Official regression implementation with predictive standard deviation.
10. Lei et al., **Distribution-Free Predictive Inference for Regression**, JASA,
    2018. [Author manuscript](https://arxiv.org/abs/1604.04173). Conformal inference
    and marginal prediction coverage under its sampling conditions.
11. Wang et al., **Multimodal Industrial Anomaly Detection via Hybrid Fusion**,
    CVPR 2023. [Author paper](https://arxiv.org/abs/2303.00601).
    M3DM combines point-cloud and RGB evidence for anomaly detection.
12. Kargar and Berselli, **Enhancing gripping stability for delicate object
    handling: frictional insights into textured soft pads**, 2025.
    [Publisher article](https://link.springer.com/article/10.1007/s00170-025-16625-1).
    Relevant pad-friction experiments and Friction Stability Index; different
    materials and test conditions from our project.
13. Khosravani and Zolfagharian, **Fracture and load-carrying capacity of 3D-printed
    cracked components**, Extreme Mechanics Letters 37, 100692, 2020.
    [Publisher abstract and section summaries](https://www.sciencedirect.com/science/article/abs/pii/S2352431620300602).
    DOI: 10.1016/j.eml.2020.100692. The accessible abstract and summaries establish
    the method and tested materials; the full article was not retrieved here.
