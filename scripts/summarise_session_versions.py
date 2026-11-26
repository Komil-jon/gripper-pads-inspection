"""Per-stage results of every CV version on the 26 Nov 2026 session (from compare_versions_on_session.py).

Detection is scored at one operating confidence for all versions (default 0.75, the
station setting), by counts against the operator's capture list: one box per pad,
none on empty/non-pad photos. Boxes are matched by count only (no reference boxes yet),
so a box on the wrong object is not caught here; the overlays are the visual check.
Stage 2 (body/contact) has no reference masks yet: only coverage is reported.
Stage 3 is reported per detected pad: flagged / within normal against each version's
own threshold. Unknown photos (operator withheld) are reported, not scored.
"""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSIONS = ["synthetic_baseline", "reviewed_v2", "v3", "v4"]
NAMES = {"synthetic_baseline": "Synthetic baseline", "reviewed_v2": "Reviewed-v2", "v3": "v3", "v4": "v4"}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--results", type=Path, default=ROOT / "results/cv_versions_2026-11-26")
    parser.add_argument("--plan", type=Path, default=ROOT / "data/field_tests/2026-11-26_cv_plan.json")
    parser.add_argument("--conf", type=float, default=0.75)
    args = parser.parse_args()
    plan = {p["photo"]: p for p in json.loads(args.plan.read_text())["photos"]}
    table, summary = {}, {}
    for version in VERSIONS:
        s = {"tp": 0, "fp": 0, "fn": 0, "nonpad_photos_clean": 0, "nonpad_photos": 0, "scratched_flagged": 0,
             "scratched_detected": 0, "intact_flagged": 0, "intact_scored": 0, "contact_found": 0, "seconds": []}
        for path in sorted((args.results / version / "inspections").glob("*.json")):
            number = int(path.name[:2])
            record = json.loads(path.read_text())
            objects = [o for o in record["objects"] if o["detection_score"] >= args.conf]
            expected = plan[number]["pads"]
            status = [((o.get("surface_damage") or {}).get("status") or "not_scored") for o in objects]
            scores = [(o.get("surface_damage") or {}).get("score") for o in objects]
            table[(number, version)] = {"n": len(objects), "det": [o["detection_score"] for o in objects],
                                        "status": status, "score": scores}
            if expected is None:
                continue
            s["tp"] += min(expected, len(objects)); s["fp"] += max(0, len(objects) - expected); s["fn"] += max(0, expected - len(objects))
            if expected == 0:
                s["nonpad_photos"] += 1; s["nonpad_photos_clean"] += not objects
            for o, st in zip(objects[:expected], status[:expected]):
                s["contact_found"] += (o.get("contact_surface") or {}).get("area_px", 0) > 0
                if plan[number]["condition"] == "damaged":
                    s["scratched_detected"] += 1; s["scratched_flagged"] += st == "flagged"
                elif st in ("flagged", "within_normal"):
                    s["intact_scored"] += 1; s["intact_flagged"] += st == "flagged"
        summary[version] = s
    lines = ["# CV versions on the station session of 26 November 2026", "", __doc__.strip().split("\n\n")[1], "",
             f"26 phone photos (12 MP) of the station belt: 18 single pads (A01-A03 scratched), 2 photos with two pads, "
             f"an empty belt, 3 non-pad objects and 2 objects the operator did not name. Confidence {args.conf} for every version.", "",
             "## Summary", "",
             "| Version | Pads found (of 22) | Missed | Extra boxes | Non-pad/empty photos with no box | Contact face found | Scratched pads flagged | Intact pads flagged |",
             "| --- | ---: | ---: | ---: | --- | ---: | --- | --- |"]
    for v in VERSIONS:
        s = summary[v]
        lines.append(f"| {NAMES[v]} | {s['tp']} | {s['fn']} | {s['fp']} | {s['nonpad_photos_clean']}/{s['nonpad_photos']} | "
                     f"{s['contact_found']}/{s['tp']} | {s['scratched_flagged']}/3 (detected {s['scratched_detected']}) | "
                     f"{s['intact_flagged']}/{s['intact_scored']} |")
    lines += ["", "## Every photo", "", "Cells: boxes at the operating confidence (detection scores); stage 3 per box: F = flagged, ok = within normal, – = not scored.", "",
              "| # | Content | " + " | ".join(NAMES[v] for v in VERSIONS) + " |", "| ---: | --- | " + " | ".join("---" for _ in VERSIONS) + " |"]
    short = {"flagged": "F", "within_normal": "ok", "not_scored": "–"}
    for number in sorted(plan):
        cells = []
        for v in VERSIONS:
            c = table[(number, v)]
            cells.append("none" if not c["n"] else ", ".join(f"{d:.2f} {short.get(st, st)}" for d, st in zip(c["det"], c["status"])))
        lines.append(f"| {number} | {plan[number]['content']} | " + " | ".join(cells) + " |")
    import csv, statistics
    timing = {}
    for row in csv.DictReader((args.results / "per_photo.csv").open()):
        timing.setdefault(row["version"], []).append(float(row["seconds"]))
    lines += ["", "## Unnamed photos (22, 23)", "",
              "The operator did not say what these show; the versions' verdicts at the operating confidence:", ""]
    for number in sorted(n for n in plan if plan[n]["pads"] is None):
        verdicts = []
        for v in VERSIONS:
            c = table[(number, v)]
            verdicts.append(f"{NAMES[v]}: " + ("no pad" if not c["n"] else f"{c['n']} pad box(es), score {max(c['det']):.2f}"))
        lines.append(f"- Photo {number}: " + "; ".join(verdicts) + ".")
    lines += ["", "## Time per photo (12 MP, this Mac, all three stages)", "",
              "| Version | Median s | Max s |", "| --- | ---: | ---: |"]
    for v in VERSIONS:
        lines.append(f"| {NAMES[v]} | {statistics.median(timing[v]):.2f} | {max(timing[v]):.2f} |")
    lines += ["", "Caveats: one session, 22 pads; detection matched by count; v4 was trained on station photos of these same "
              "physical pads (new photos, not seen images), the other versions never saw the station. Body/contact accuracy "
              "needs these photos labelled in the label editor."]
    (args.results / "SUMMARY.md").write_text("\n".join(lines) + "\n")
    (args.results / "summary.json").write_text(json.dumps({"confidence": args.conf, "versions": summary}, indent=1) + "\n")
    print("\n".join(lines[:16]))


if __name__ == "__main__":
    main()
