from pathlib import Path
import argparse, sys, json

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import numpy as np
from PIL import Image
from gripper_cv.inference import PadInspector, instance_maps


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--image", type=Path, required=True)
    p.add_argument("--detector", type=Path, required=True)
    p.add_argument("--segmenter", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--device", default="auto")
    p.add_argument("--conf", type=float, default=0.25)
    a = p.parse_args()
    a.output.mkdir(parents=True, exist_ok=True)
    image = Image.open(a.image).convert("RGB")
    model = PadInspector(a.segmenter, a.detector, a.device, conf=a.conf)
    pred = model.predict(image)
    body, contact = instance_maps(pred, image.size)
    Image.fromarray(body).save(a.output / "component_instances.png")
    Image.fromarray(contact).save(a.output / "contact_instances.png")
    ov = np.asarray(image).astype(float)
    ov[body > 0] = 0.6 * ov[body > 0] + 0.4 * np.array([20, 170, 245])
    ov[contact > 0] = 0.4 * ov[contact > 0] + 0.6 * np.array([255, 130, 25])
    Image.fromarray(ov.astype("uint8")).save(a.output / "overlay.jpg", quality=95)
    info = [
        {
            "box": x["box"],
            "detector_confidence": x["score"],
            "component_pixels": int(x["component"].sum()),
            "contact_pixels": int(x["contact"].sum()),
            "raw_contact_outside_body_pixels": x["raw_contact_outside_body_pixels"],
        }
        for x in pred
    ]
    (a.output / "predictions.json").write_text(json.dumps(info, indent=2))
    print(json.dumps(info, indent=2))


if __name__ == "__main__":
    main()
