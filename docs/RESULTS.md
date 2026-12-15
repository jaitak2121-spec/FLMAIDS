# First comparison on r4.2

Values are arithmetic means across seeds 17, 29 and 43. Each holdout contains 14 positives, so a single additional miss changes that seed's recall by 7.14 percentage points. Users can reappear across seeds. The three splits are insufficient for a population-level superiority claim.

| Method | Precision | Recall | F1 | PR-AUC | FPR | Mean seconds | Mean payload MB | Model bytes |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Pooled XGBoost |.825|1.000|.904|.993|.016|.012|0|40038|
| Pooled MLP |.466|.810|.591|.635|.070|.209|0|6733|
| Cyclic IID |.762|.905|.826|.922|.022|.039|.787|38723|
| Cyclic skew |.771|.952|.851|.917|.022|.041|.748|36365|
| FedAvg IID |.165|.810|.273|.337|.308|.326|1.033|6873|
| FedAvg skew |.102|.262|.147|.263|.052|.325|1.033|6873|
| FedTree IID |.675|.405|.503|.638|.016|.428|7.282*|91713|
| FedTree skew |.675|.405|.503|.638|.016|.192|7.282*|91713|

Cyclic performed best among the federated methods on these splits. Skew coincided with better cyclic recall but slightly lower PR area. FedAvg made many false alarms on IID data and missed most positives under skew. The lower FedTree recall and larger saved model do not support the proposed advantages here. Its similar IID and skew scores warrant a broader comparison. No method was tuned.

## Controls and measurement limits

All tree methods used 40 trees, depth 3, shrinkage 0.1, gamma zero and one CPU thread. FedTree used unweighted reg:logistic to obtain continuous binary scores. In a separate unweighted XGBoost control, cyclic recall was .690 in both modes with F1 .752 IID and .773 skew. Pooled recall was .929 and F1 .897. The gap cannot be attributed solely to federation. Histogram construction, bin counts, library defaults and exposure per tree differ.

Flower costs sum ArrayRecord.count_bytes in both directions, including array encoding and keys. They exclude metrics, config, transport, setup and evaluation. The first empty booster still has an array header. The up and down CSV columns are per round for Flower, cumulative in the FedTree summary. The bytes field is always cumulative. Checkpoint sizes use native formats including serialization overhead.

\* FedTree is an in-process C++ simulation. Counters at histogram submission estimate 5,913,600 bytes for gradient and Hessian floats including missing bins. Node array copies to parties account for 1,368,000 estimated bytes based on native struct size, including padding. This omits cut setup and other messages. The 120 level exchanges differ from 20 Flower rounds. Neither estimate measures network traffic.

Flower and pooled times include local file reads, fitting and model construction, excluding test scoring and checkpoint writes. FedTree time includes subprocess startup, logging, input, training, evaluation and saving. The first IID process took .901 s, versus about .19 s subsequently. Do not infer a speed advantage from this difference.

## Official trainer integration

The build script pins [FedTree](https://github.com/Xtra-Computing/FedTree/tree/ba4ea5eb4a75742a8b1bc986868e3d310260dc97), disables CUDA and distributed gRPC, and uses Homebrew OpenMP. It maps the old Thrust _VSTD macro to std for Apple Clang. The local patch adds a virtual Metric destructor to handle a cleanup trap and exports sigmoid scores from predict_raw, tree counts and exchange counters. Training and split selection are upstream. Five dense one-based LIBSVM files preserve explicit zeros. partition=0 preserves client membership. Seeds control the supplied partitions. The upstream seed parser assigns the wrong field, so we omit that option. Default full sampling is used. Retain upstream licenses in the ignored checkout. Native model files are for size accounting only and portability has not been validated.
