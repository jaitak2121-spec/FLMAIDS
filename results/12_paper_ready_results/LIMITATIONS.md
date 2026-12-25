# Experimental limitations

[Dashboard](../README.md) · [Study report](../../docs/paper/REPORT.md) · [Protocol](../../docs/paper/METHODS.md)

1. **Population.** The test period has been examined before. Ten department partitions reuse the same people and dates. New temporal or organizational data would test generalization. Only two scenario-3 days occurred in the test set.
2. **Prediction time.** Day-end features reflect activity through close of day. The system can inform subsequent requests. It cannot retroactively prevent an earlier incident. Actual user prompts, denials and review outcomes require an operational trial.
3. **Objectives.** The 90-tree checkpoint reached 94.61% balanced accuracy and 86.91% F1. Memory rose by about 5 MB from the 120-tree reference. Storage and fit savings include a batch-aggregation implementation change. Validation constraints are averages. Precision and false alarms can vary by site.
4. **Transfer.** TCP loopback excludes WAN delay and packet loss. The shared host had desktop activity during some trials. Transport measurements cannot be added to the employee replay to estimate live response times. Compare FL jobs only at the same scope.
5. **Trust.** The trusted server reads trees. Local training leaves possible update inference and model poisoning outside the tested controls. Real revocation infrastructure, durable anti-replay state and live identity workflows need independent review.
6. **Prior art.** The published MAIDS experiment uses a different population and task. Our ordinary accuracy cannot establish an improvement over the paper. Its precision and F1 exceed the efficient federated point estimates numerically.
