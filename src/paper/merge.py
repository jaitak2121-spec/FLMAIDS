"""Batch the ordered one-tree binary case of Flower aggregate_bagging."""

import json


def merge_round(previous, updates):
    if not updates:
        raise ValueError("Empty round")
    ensemble = json.loads(previous) if previous else None
    for raw in updates:
        item = json.loads(raw)
        learner = item["learner"]
        part = learner["gradient_booster"]["model"]
        if (
            learner["objective"]["name"] != "binary:logistic"
            or part["gbtree_model_param"]["num_parallel_tree"] != "1"
            or part["gbtree_model_param"]["num_trees"] != "1"
            or part["iteration_indptr"] != [0, 1]
            or part["tree_info"] != [0]
            or len(part["trees"]) != 1
        ):
            raise ValueError("Expected one binary tree")
        if ensemble is None:
            ensemble = item
            continue
        if learner["learner_model_param"] != ensemble["learner"]["learner_model_param"]:
            raise ValueError("Incompatible model")
        model = ensemble["learner"]["gradient_booster"]["model"]
        tree = part["trees"][0]
        tree["id"] = len(model["trees"])
        model["trees"].append(tree)
        model["tree_info"].append(0)
        model["iteration_indptr"].append(len(model["trees"]))
        model["gbtree_model_param"]["num_trees"] = str(len(model["trees"]))
    return json.dumps(ensemble).encode()
