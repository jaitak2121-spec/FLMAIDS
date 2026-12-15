# FedProx integration

Use the local update signature in ../fedavg/client.py and the same sample-weighted server aggregation. Snapshot detached global weights before any local step. Add μ/2 times the sum of squared distances from those weights to each minibatch objective. With μ zero and fixed RNG state, test equivalence to FedAvg. Choose μ on an inner training split. Register the method in src/run.py and pass the existing Recorder. No results are claimed here.
