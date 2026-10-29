# Hand-E flat overmoulded fingertip: contact-label reference

![Exact saved CAD selection](hand_e_contact_reference.png)

The orange patch is rendered directly from the 74 saved contact-face indices for `hand-e-flat-rubber-overmolded-fingertips(1).stl` in `configs/confirmed_contact_faces.json`, confirmed on 28 October 2026. The STL's SHA-256 was checked against that configuration before rendering.

Label only the visible flat distal gripping face on the contact side. The opposite back face with the raised transition/ridge is body-only. Exclude the side walls, mounting neck, bracket and holes from the contact mask. Do not treat all black rubber as contact surface. When only the reverse face is visible, keep the target fingertip body label and leave its contact mask empty; do not infer the hidden contact face.

This image visualises the existing synthetic definition; it does not change the dataset or assign fresh real-image labels.
