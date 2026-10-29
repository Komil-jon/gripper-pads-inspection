# Baseline: synthetic and real tests

Completed synthetic-only run: `20261028_184429_507931`. Confidence 0.25; matching box IoU 0.5. These precision/recall values are not mAP.

| Test set | Images | Detection precision | Recall | Body IoU | Contact IoU |
| --- | ---: | ---: | ---: | ---: | ---: |
| Synthetic diagnostic | 60 | 91.0% | 97.8% | 81.2% | 69.8% |
| Held-out real, drafted labels | 17 | 72.7% | 80.0% | 48.4% | 30.5% |

Real detections: 40 true positives, 15 false positives, 10 missed targets. One of two hardware-only negative scenes produced detections.

With oracle boxes, real body IoU is 94.3% and contact IoU 74.9%. This points to localisation as a major source of end-to-end errors. Supplying oracle boxes is not a real detector result.

All real metrics are provisional agreement with assistant-drafted masks, not independently human-audited ground truth. The same session, backgrounds and physical specimens recur. The test has only 17 photographs; it does not establish unseen-specimen/material accuracy.

A 30-epoch mixed-data adaptation notebook is prepared but has not been run. The one-epoch tiny CPU development check validates execution/checkpoint handling only and is not a research result.
