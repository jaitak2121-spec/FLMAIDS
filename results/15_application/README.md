# FLMAIDS application results

[Run the demonstration](../../docs/application/README.md) · [Paper audit](../../docs/application/AUDIT.md) · [LaTeX tables](tables.tex) · [Means and sample SDs](summary.csv)

Five synthetic departments, 22,094 test days and 154 positives. Results below are separate from the [CERT benchmark](../../docs/blend/README.md). All detection means use five model seeds. The synthetic test window appeared in earlier research. These are retrospective results.

### Screening controls

| Model | Acc. | BA | Prec. | Recall | F1 | FPR | PR-AUC | ROC-AUC |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| FedAvg | 0.9900 | 0.6835 | 0.3261 | 0.3727 | 0.3429 | 0.0057 | 0.3227 | 0.9373 |
| FedProx | 0.9898 | 0.6821 | 0.3289 | 0.3701 | 0.3379 | 0.0058 | 0.3146 | 0.9358 |
| MLP | 0.9923 | 0.7608 | 0.4550 | 0.5260 | 0.4872 | 0.0044 | 0.4505 | 0.9653 |
| XGBoost | 0.9931 | 0.7354 | 0.5069 | 0.4740 | 0.4899 | 0.0032 | 0.4879 | 0.9749 |

### Equal budget, 120 trees each

| Model | Acc. | BA | Prec. | Recall | F1 | FPR | PR-AUC | ROC-AUC |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| FedXgbBagging | 0.9915 | 0.7881 | 0.4257 | 0.5818 | 0.4886 | 0.0056 | 0.4448 | 0.9584 |
| FedXgbCyclic | 0.9902 | 0.7075 | 0.3576 | 0.4208 | 0.3806 | 0.0058 | 0.3203 | 0.9304 |

### Validation-selected ensembles

| Model | Acc. | BA | Prec. | Recall | F1 | FPR | PR-AUC | ROC-AUC |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| FedXgbBagging | 0.9924 | 0.7743 | 0.4670 | 0.5532 | 0.5044 | 0.0045 | 0.4522 | 0.9641 |
| FedXgbCyclic | 0.9919 | 0.7625 | 0.4484 | 0.5299 | 0.4804 | 0.0048 | 0.4382 | 0.9473 |

### EWMA risk at 0.70 before persistent holds

| Model | Acc. | BA | Prec. | Recall | F1 | FPR | PR-AUC | ROC-AUC |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| FedXgbBagging | 0.9923 | 0.7743 | 0.4618 | 0.5532 | 0.5014 | 0.0046 | 0.4542 | 0.9573 |
| FedXgbCyclic | 0.9919 | 0.7631 | 0.4446 | 0.5312 | 0.4787 | 0.0049 | 0.4404 | 0.9352 |

[Screening](controls.csv) · [Validation](validation.csv) · [Frozen configuration](lock.json) · [Matched](matched.csv) · [Ensembles](detection.csv) · [EWMA](temporal.csv) · [Curve points](curves.csv)

All rates are fractions. PR-AUC uses trapezoidal integration. Average precision is separately recorded. The ensemble comparison permits different tree counts. At 120 trees each, Bagging achieved higher mean F1 and balanced accuracy while Cyclic sent fewer bytes. Neither achieved the target of 97% balanced accuracy and 90% F1. Predicting benign throughout yields 99.30% accuracy and zero F1.

### Offline model costs

| Study | Method | Fit s | Infer ms | Model kB | Traffic MB |
|---|---:|---:|---:|---:|---:|
| Control | FedAvg | 0.286 | 0.80 | 11.16 | 1.116 |
| Control | FedProx | 0.385 | 0.80 | 11.16 | 1.116 |
| Control | MLP | 0.392 | 0.82 | 11.16 | 0.000 |
| Control | XGBoost | 0.985 | 16.84 | 264.06 | 0.000 |
| Matched | FedXgbBagging | 0.725 | 17.71 | 189.96 | 11.279 |
| Matched | FedXgbCyclic | 0.970 | 14.63 | 138.66 | 8.365 |
| Ensemble | FedXgbBagging | 1.052 | 37.65 | 452.88 | 20.995 |
| Ensemble | FedXgbCyclic | 4.563 | 70.23 | 768.31 | 73.988 |

Inference covers the entire test batch. Federated tree inference includes five local model loads per component. Controls use loaded models. Traffic excludes final deployment here. Each curve shows one seed. Legends give mean full-domain AUC. Bars in panel D show the daily risk tier before account holds.

![Detection](detection.png)

[Vector detection figure](detection.pdf)

### Authenticated loopback delivery, three seeds

| Mode | Full n | PSK n | Full ms | PSK ms | FL s | Total s | Wire MB | Extra MB |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Classical PSK | 5 | 185 | 1.351 | 0.626 | 1.128 | 1.383 | 23.718 | 0.416 |
| Lattice full | 190 | 0 | 2.616 | -- | 1.214 | 1.487 | 29.354 | 6.052 |
| Hybrid full | 190 | 0 | 2.820 | -- | 1.213 | 1.475 | 29.366 | 6.064 |
| Hybrid PSK | 5 | 185 | 3.138 | 0.798 | 1.161 | 1.422 | 26.204 | 2.902 |
| Hybrid PSK + AEE | 5 | 185 | 3.179 | 0.784 | 1.177 | 1.511 | 26.204 | 2.902 |
| Persistent | 5 | 0 | 3.298 | -- | 1.115 | 1.406 | 23.519 | 0.217 |
| Recovery | 5 | 15 | 3.077 | 0.832 | 1.102 | 1.366 | 23.763 | 0.461 |

### TLS CPU and employee policy

| Mode | Write ms | Read ms | Policy us/day | Allow | Monitor | Hold | Deny |
|---|---:|---:|---:|---:|---:|---:|---:|
| Classical PSK | 16.95 | 28.71 | 3.30 | 18345.7 | 620.7 | 149.7 | 2978.0 |
| Lattice full | 18.88 | 28.40 | 3.83 | 18345.7 | 620.7 | 149.7 | 2978.0 |
| Hybrid full | 18.93 | 28.70 | 3.28 | 18345.7 | 620.7 | 149.7 | 2978.0 |
| Hybrid PSK | 17.22 | 30.76 | 3.33 | 18345.7 | 620.7 | 149.7 | 2978.0 |
| Hybrid PSK + AEE | 17.19 | 30.07 | 6.73 | 18345.7 | 620.7 | 149.7 | 2978.0 |
| Persistent | 17.46 | 28.77 | 3.30 | 18345.7 | 620.7 | 149.7 | 2978.0 |
| Recovery | 17.19 | 28.26 | 3.29 | 18345.7 | 620.7 | 149.7 | 2978.0 |

All 21 secured runs verified the same update transcript per seed and reproduced model and prediction digests. Hybrid PSK reduced overhead from 6.064 to 2.902 MB on the same reconnect schedule. Persistent links had the smallest overhead. Recovery exercises ticket reuse after planned disconnects. AEE changes resource key handling only. All modes produced the same access outcomes per seed.

Across 200 isolated AES-256-GCM operations on component models, mean encryption was 31.28 µs and decryption 30.78 µs. These timings exclude TLS. TLS read/write CPU includes protocol processing. Policy latency includes denials and holds. No remote employee network or human MFA delay was measured.

[Transport measurements](security.csv) · [AES trials](aes.csv) · [Vector security figure](transport.pdf)

![Security](transport.png)

Bars show means and sample SDs across three runs. The histogram counts run means, excluding absent resumptions. Different connection lifetimes change the handshake count. Small wall-time differences on this shared host are descriptive.
