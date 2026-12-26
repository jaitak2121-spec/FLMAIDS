# 07 · From a score to an employee decision

## Primary 900-tree employee gate

On the blend, both employee policies denied 237.9 malicious days on average, falsely denied 42.4 benign days and flagged 54.3 benign requests for step-up. The replay below applies to the 90-tree reference. [Primary study and data](../../docs/blend/README.md)

## Earlier study

[Dashboard](../README.md) · [Paired requests by seed](../../docs/paper/access.csv) · [Configuration](../../docs/paper/lock.json) · [Policy service](../../src/team/service.py) · [Policy statistics](../../docs/paper/summary.csv)

Take the raw validation F1 cutoff for the fitted model and map it to .70 using the two linear segments in [calibration](../../src/security/access.py). Smooth each employee’s calibrated scores independently. Today receives weight .75 and the previous average receives .25. Start at the first observation and take the maximum of today and the updated average. Map the validation-selected risk threshold to .70 for enforcement. History resets at the test boundary. This permits a sudden high score to take effect immediately after day end.

| Tier | Risk lower bound | Local action | Mean active days per 84,029 |
|---|---:|---|---:|
| 1 | 0 | Allow | 82,042.9 |
| 2 | .20 | Monitor | 1,662.1 |
| 3 | .45 | Require simulated approval | 65.6 |
| 4 | .70 | Deny, revoke session and authenticate alert | 258.4 |

Tiers can escalate when context is absent or adverse. Approvals are cached for up to three days and can expire when risk increases. An approved challenge remains an allowed request. The earlier fixed-key label E5 and adaptive label E6 refer to application-layer encryption. Both use AES-256-GCM. E6 additionally derives keys in tiers 2 and 3. The same held-day outcomes permit pairing across 10 partitions. Detection uses real dataset labels, enforcement uses scripted approvals and review.

![Enforcement outcomes](../../docs/paper/access.png)

| Matched ten-seed averages | E5 | E6 |
|---|---:|---:|
| Local access time | 4.856 µs | 4.894 µs |
| Tier enforcement | 3.834 µs | 3.889 µs |
| Malicious days blocked | 217.8 | 217.8 |
| Missed malicious days | 26.2 | 26.2 |
| False denials | 40.6 | 40.6 |
| Benign prompts | 47.6 | 47.6 |

The paired time difference was +.038 µs [−.215, +.292]. Both implementations issued the same action and challenge for each simulated request. Real step-up times, successful theft prevention and the value of per-request key separation remain unmeasured.

[Vector figure](../../docs/paper/access.pdf) · [EWMA study](../../docs/security/alpha.csv) · [Prior policy arms](../../docs/team/access.csv) · [Anurag’s shared workflow](../../docs/aee/README.md) · [Krish’s original AEE](../../krish/docs/aee/README.md) · [Historical access review](../../docs/validation/AEE.md)

## Tier verification

[Public tier totals by label](tiers.csv) · [Employee table and plots](../12_paper_ready_results/print/employee.pdf)
