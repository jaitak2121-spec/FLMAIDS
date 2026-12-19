# Accuracy and execution time

[Primary results](REPORT.md) · [Raw timings](primary/runs.csv) · [Distributions](summary.csv) · [Paired ratios](paired.csv) · [Intervals](effects.csv)

## Measurement boundaries

Apple M2, eight CPU cores, 16 GiB, macOS 27.2.1, Python 3.11.15, XGBoost 3.2.0, PyTorch 2.15.0, Flower 1.46.0. [Pinned packages](../../requirements.txt). Single CPU host, no GPU. OpenMP and BLAS limited to one, PyTorch intra-op one, XGBoost one thread per site. Five-thread control requests nthread=5 on the pooled matrix and booster. CPU affinity and actual thread utilization were not instrumented.

* [Archive scan](raw.json) through aggregation and event matching took 152.82 s once, including decompression with concurrent audit activity. Primary preparation from an in-memory frame took .242 s on average per department assignment. It includes partitioning, feature history, scaling and matrix assembly before XGBoost conversion. It is shared across methods. Raw parsing and aggregation are interleaved.
* The main clock sums perf_counter intervals for matrix/model setup, local computation, copying update bytes, server aggregation, pool shutdown and final export. It excludes input preparation, scheduling configuration before setup, validation and test scoring, checkpoint disk I/O and network. The runner reuses training matrices, performs a small warmup and shuffles jobs each seed. Validation callbacks can still affect caches. No other benchmark ran intentionally alongside the primary fits.
* Client time sums local fit calls. Bagging averages 2.738 worker seconds during 1.474 s elapsed because threads overlap. Mean server work .464 s includes Flower JSON operations. Local encoding and final export .021 s, local decoding .295 s, in-memory copying .00039 s. Central client_s is pooled fit. Server conversion is included in aggregation. Cyclic passes bytes onward. Fields overlap and should never be added to elapsed seconds.
* Payload counts both directions, including repeated global ensembles. Bagging transmits JSON, cyclic UBJ and neural models serialized state. This implementation choice affects overhead. Model size measures final UBJ or PyTorch bytes. No synthetic WAN delays enter training. Bulk inference times for all 84,029 prepared rows averaged 56.8 ms for bagging, 57.1 ms cyclic and 59.7 ms pooled trees. Single-item [service latency](AEE.md) and [loopback transport](SECURITY.md) have their own boundaries.

## Budgets

The tree configuration uses histogram binary logistic loss, base .5, depth five, positive weight five, L2 one, nominal rate .4. Bagging appends one local tree per site, rate .08 at five clients. Twenty-four simultaneous-update rounds produce 120 trees. Cyclic follows a seeded permutation 24 times, one .4-rate tree per visit. Central XGBoost performs 120 pooled updates. Local tree exposures are 5,020,368 versus 25,101,840 pooled. Serial bagging replicated the concurrent score arrays exactly and averaged 2.994 s, giving a ratio of means of 2.03× and 50.8% less elapsed time for the same work.

The pooled control averaged 1.656 s with five requested threads versus 1.693 s with one. Mean paired pooled-five/bagging ratio was 1.13×. Different exposures prevent interpreting this as a general distributed speed gain. Under a one-worker limit serial bagging and cyclic both took longer than pooled XGBoost. The five-seed comparison has no network transport.

MLPs use 48–32–16–1, ReLU hidden layers, weighted logit loss with square-root negative/positive count ratio, shuffled batches of 1,024 and SGD .05. Ten passes, one per federated round, full participation and sample-weighted aggregation. FedProx adds half of .1 times squared parameter displacement. Client loops here are sequential. Pooled, IID and department optimizer steps averaged 2,050, 2,064 and 2,070. Each processes 2,091,820 examples. Config columns include unused family defaults. Use updates, exposures and rounds for realized budgets.

## Validation-only sensitivity

Each primary method received one additional candidate on pooled or department data. Neurals used .01, trees depth four, nominal rate .3, positive weight ten and L2 two. [Checkpoint results](budgets.csv) preserve final and best validation AP. No alternative was promoted or tested. The primary setting had benefited from earlier history-aware bagging research, so cumulative tuning effort differs.

| Method | Fixed AP | Alternative AP | AP by 1 s | AP by 1,045,910 exposures | First AP ≥ .8 (s) |
|---|---:|---:|---:|---:|---:|
| Pooled XGBoost | .986 | .987 | .984 | .930 | .456 |
| Cyclic | .905 | .918 | .909 | .847 | .489 |
| Bagging | .932 | .880 | .910 | .694 | .379 |
| MLP | .139 | .029 | .139 | .081 | — |
| FedAvg | .041 | .018 | .041 | .024 | — |
| FedProx | .038 | .018 | .038 | .024 | — |

Budgets use the latest available observation at or below the cap, without interpolation. Pooled exposure AP uses a saved five-tree prefix. Other observations occur each round or every ten sequential trees. Cyclic's mean best AP .929 occurred at mean step 80. This suggests validation stopping merits prospective study. [Two local steps](local_steps.csv) per bagging visit at fixed 120 trees gave mean final validation AP .906 over 12 rounds. An initial multi-tree aggregation attempt failed the tree-count assertion. The corrected experiment sends each local tree separately to Flower in order. Its update timer excludes setup and uses a separate implementation. Neither validation sensitivity changed the test configuration.
