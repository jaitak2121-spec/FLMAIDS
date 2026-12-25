# 01 · What each prediction means

[Dashboard](../README.md) · [Data audit and feature definitions](../../docs/paper/METHODS.md) · [Exact search settings](../../configs/paper.json) · [Partition counts by client](../../docs/paper/clients.csv)

We ask whether a **completed active account-day** contains an answer-key event attributed to that same insider. Restricting positives to the correct actor leaves the other observed activities intact. The dataset is synthetic. This retrospective decision can govern the next simulated request. Events occurring early in the day cannot benefit from information recorded later that day.

| CERT r4.2 window | Active days | Malicious | Purpose |
|---|---:|---:|---|
| Through October 2010 | 209,182 | 565 | Train within client |
| November and December 2010 | 37,241 | 157 | Hyperparameters, EWMA calibration and thresholds |
| 2011 | 84,029 | 244 | Locked evaluation at natural prevalence |

Five clients each receive entire departments. An employee can return in a later window. Log counts use training-only scaling. Active-day history uses observations strictly earlier than today. The 48 predictors comprise 16 present-day counts, 16 deviations from past account means and 16 trailing seven-active-day averages. The service computes risk after scoring, outside the department transport.

Training weights raise the loss of malicious examples. Balanced accuracy gives equal weight to sensitivity and specificity on the original population. A 50–50 sampled population changes the false-alarm burden, so we report it only in the [earlier sensitivity analysis](../../docs/security/balance.csv).

[Preprocessing](../../src/unified/daily.py) · [Training and validation](../../src/paper/study.py) · [Frozen thresholds](../../docs/paper/lock.json) · [Prefix and partition audit](../../src/team/final.py) · [Historical split crosswalk](../../docs/team/RECONCILIATION.md)
