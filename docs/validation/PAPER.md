# Draft methodology and results

## Methodology

We evaluated end-of-day binary detection on the original CERT r4.2 corpus. After grouping events into 330,452 active account-days, we matched ground-truth event identifiers, requiring the logged actor to equal the attributed insider. Training comprised 209,182 days (565 positive) through October 2010. Validation comprised 37,241 days (157 positive) in November and December. Testing comprised 84,029 days (244 positive) from January through 17 May 2011. An account could recur across periods. The target therefore concerns future observations of monitored users.

Inputs included five daily source counts, the corresponding off-hours counts, logon, logoff, connection and disconnection counts, email size and attachment totals. We standardized log-transformed values with training moments. For each variable we appended the deviation from the prior account mean and the mean over up to seven previous active days using unstandardized log counts. We used zero prior means for empty histories.

Five clients received either randomly allocated accounts or entire departments from the pre-period directory. We compared pooled XGBoost and a two-hidden-layer neural network with FedAvg, FedProx, cyclic boosting and concurrent federated bagging. We fixed 120 trees or ten passes and maximized validation F1 independently for each fit. We timed preparation, model fitting, service inference and transport separately. Five paired seeds formed the primary experiment. Tree comparisons used five additional seeds for sensitivity. We resampled accounts rather than individual days to quantify conditional test variability.

## Results

Under department skew, pooled boosting reached 99.980% accuracy and .965 F1. Concurrent bagging attained 99.936% and .889, requiring 1.474 s on average, compared with 2.477 s for cyclic boosting at 99.914% and .865. Bagging raised fewer false alarms (25 versus 56). Cyclic detected more positive days (227.4 versus 215.6). Across ten seeds, the F1 gap narrowed to .005. The paired primary account-bootstrap interval for the difference included zero. The neural federated baselines trained in under one second on average but produced over 4,000 false alarms each.

The observed bagging time advantage relative to the pooled five-thread control depends on local data volume. Each bagged tree processes one shard. At fixed tree budget, increasing department clients from five to twenty reduced mean F1 to .585. Adding a simulated eligibility gate raised bagging recall from .884 to .934 while reducing precision from .900 to .126. These results motivate separate validation of detection and access policy. The synthetic data, previously observed test window and single-host simulation preclude claims of operational or cross-study superiority.

[Protocol and supporting results](REPORT.md) · [Sources](RELATED.md)
