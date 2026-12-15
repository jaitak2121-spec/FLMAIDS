# Learning FLMAIDS

Start with [the data audit](docs/DATA.md). Each example represents one person at the end of the observation period. Think of five offices with different staff. Simulation makes separate files for them. A client opens one training file. A coordinator chooses clients and evaluates on 200 other people. The shared machine provides no access-control boundary.

## Follow one round

1. Run `python -m src.run --smoke`. Open `results/smoke/17/fedavg-iid/rounds.csv`. Each row describes a global model, evaluated after one update round. The last row is the prespecified endpoint.
2. In `src/models/train.py`, the MLP maps 16 measurements through two ReLU layers to one logit. A sigmoid gives a score. Weighted binary cross entropy makes a missed positive more costly. Adam adjusts the weights. The pooled MLP gets 40 epochs in the main study and retains optimizer state. Clients reset Adam on each visit.
3. In `src/federated/simulation.py`, Flower sends the same parameters to all five clients. A client returns updated parameters, example count and loss. If two clients have 20 and 40 users, their coefficients are one third and two thirds. FedAvg can struggle when the largest client has very few positives. See the unequal-size unit test. The pooled models send nothing.
4. The pooled XGBoost baseline adds 40 shallow trees to correct earlier errors. The cyclic run sends one complete booster to a single client, which adds two trees and returns the full updated UBJSON. Flower adopts that reply. Seed 17 visits clients 5, 4, 2, 3, 1, then repeats. Look for 2, 4, 6 and eventually 40 trees. Earlier rounds send less data. A round represents one client visit here and five visits in FedAvg.
5. Horizontal FedTree gives each party the same columns and different users. It combines gradient and curvature totals in feature bins to choose shared splits. Each depth can require another exchange. See [the implementation notes](docs/RESULTS.md). No privacy mechanism was enabled. Histogram outputs may expose small groups.

## Read results critically

At 7% prevalence, always predicting negative achieves 93% accuracy and misses every insider. Recall asks how many of the 14 positives were flagged. Precision asks how many flags were correct. F1 is their harmonic mean. False positive rate divides false alarms by 186. In the confusion plots the lower left cell counts misses. PR-AUC integrates precision against recall by trapezoids. AP uses stepwise average precision and may differ. ROC-AUC summarizes ranking across thresholds.

The 0.5 threshold is fixed. Weighted scores need not be calibrated. Never choose an epoch, threshold or feature using these holdouts. For follow-up work, reserve validation users within training, then use a fresh untouched evaluation set. A prospective version also needs an explicit prediction date, only earlier observations, a future incident horizon, and policies for already-active incidents and departed users.

Read [the run instructions](README.md), then change a copy of the configuration and use a new output folder. Compare matched seeds first. Shard size, ordering and label skew can change together. Isolate them individually before attributing a causal effect.
