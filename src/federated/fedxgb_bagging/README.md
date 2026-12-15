# Bagging integration

Use Flower's FedXgbBagging with the existing per-node NPZ files and Recorder. Send only newly fitted trees back from each client in a round. Verify that existing trees are never duplicated and change the tree-count check to reflect all participating clients. For five clients and two new trees per client, four rounds match the 40-tree experiment. Record traffic for every participating client. This extension is unimplemented.
