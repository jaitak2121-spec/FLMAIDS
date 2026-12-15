from time import perf_counter

import numpy as np
import torch
from sklearn import metrics as m


def score(y, p, threshold):
    pred = p >= threshold
    tn, fp, fn, tp = m.confusion_matrix(y, pred, labels=[0, 1]).ravel()
    precision, recall, _ = m.precision_recall_curve(y, p)
    return {
        "accuracy": m.accuracy_score(y, pred),
        "precision": m.precision_score(y, pred, zero_division=0),
        "recall": m.recall_score(y, pred),
        "f1": m.f1_score(y, pred),
        "pr_auc": m.auc(recall, precision),
        "ap": m.average_precision_score(y, p),
        "roc_auc": m.roc_auc_score(y, p),
        "fpr": fp / (tn + fp),
        "tn": int(tn),
        "fp": int(fp),
        "fn": int(fn),
        "tp": int(tp),
    }


class Recorder:
    def __init__(self, folder, out, c):
        self.out = out
        out.mkdir(parents=True, exist_ok=True)
        with np.load(folder / "test.npz") as d:
            self.x, self.y = d["x"], d["y"]
        self.width = self.x.shape[1]
        self.cfg = c
        self.rows = []
        self.elapsed = self.volume = 0

    def record(self, start, model, r, up, down, clients, loss):
        self.elapsed += perf_counter() - start
        self.volume += up + down
        if isinstance(model, torch.nn.Module):
            path = self.out / f"{r}.pt"
            torch.save(model.state_dict(), path)
            model.eval()
            with torch.no_grad():
                p = model(torch.from_numpy(self.x)).flatten().sigmoid().numpy()
            trees = 0
        else:
            path = self.out / f"{r}.ubj"
            model.save_model(path)
            p = model.inplace_predict(self.x)
            trees = model.num_boosted_rounds()
            assert trees == self.cfg["trees"] * (r or self.cfg["rounds"])
        np.savez(self.out / "scores.npz", y=self.y, p=p)
        self.rows.append(
            dict(
                round=r,
                trees=trees,
                up=up,
                down=down,
                bytes=self.volume,
                seconds=self.elapsed,
                model_bytes=path.stat().st_size,
                clients=clients,
                train_loss=loss,
                **score(self.y, p, self.cfg["threshold"]),
            )
        )
