# Historical studies and contributor archive

[Dashboard](../README.md) · [All original CSVs by study](INDEX.md) · [Research log](../../RESEARCH_LOG.md) · [Original README at the study freeze](https://github.com/jaitak2121-spec/FLMAIDS/blob/c5cf682f9f4d5e5d50dbde4c9b32ce8e480c0048/README.md)

| Experiment | How to read it | Source |
|---|---|---|
| Retrospective account | An employee is classified once from accumulated history | [Original report](../../docs/RESULTS.md) |
| Daily benchmark | CERT days under alternative site assignments | [Chronological controls](../../docs/daily/REPORT.md) · [Full analysis](../../docs/daily/analysis/README.md) · [Six controls](../../docs/daily/primary/README.md) |
| Assigned comparison | Shared presentation for the original three assigned models | [Four panels](../../docs/daily/assigned/README.md) |
| Parallel tree study | Five-site budgets and original sampling decisions | [Benchmark](../../docs/daily/parallel/README.md) |
| Cyclic, employee access and protection | Different thresholds, eligibility assumptions and component microbenchmarks | [Department study](../../docs/daily/org_aee/README.md) · [Checks](../../docs/validation/REPORT.md) · [Timing](../../docs/validation/SPEED.md) |
| Security and blend | Connector profiles, larger models, component costs, risk gates | [Security report](../../docs/security/REPORT.md) · [Figures](../../docs/security/FIGURES.md) · [Threats](../../docs/security/THREATS.md) |
| Contributor controls | User-disjoint control versus chronological replay, earlier PSK work | [Integrated report](../../docs/team/REPORT.md) · [Protocol comparison](../../docs/team/RECONCILIATION.md) |
| Earlier final study | Ten 120-tree seeds and three 900-tree transport seeds | [Comparison](../../FINAL_COMPARISON.md) · [Timing](../../docs/final/transport_seeds.csv) · [Earlier speaking notes](../../docs/final/SPEAKING.md) |

### Original implementations

* Krish's [employee access study](../../krish/README.md) and [hybrid session study](../../hybrid_krish/README.md) hold out users over overlapping dates. Their 66,189 test days cover 197 positives. They use seven sites, 62 fields and different threshold rules. The figures labeled 0-RTT refer to the submitted prototype. The new measured ticket study verifies reuse and disables early data.
* Anurag’s [original pull request](https://github.com/jaitak2121-spec/FLMAIDS/pull/1), [workflow](../../docs/aee/README.md) and [shared code](../../flmaids/) underpin the integrated employee replay. [Contributor reconciliation](../../docs/team/RECONCILIATION.md) explains the shared code.
* Jai Tak's [validation record](../../docs/validation/AUDIT.md) and [earlier benchmark](../../docs/daily/REPORT.md) describe how label granularity, budgets and communication scope changed.

Use the [current paper](../12_paper_ready_results/FINAL_RESULTS.md) when discussing the branch's headline figures. Earlier specificity, F1, F2 and test ROC maxima answer different operating questions. All original tables remain in their source directories.
