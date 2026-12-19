"""Loading, splitting, scaling and federated partitioning of the user-day table."""
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

from . import config as C


def load(path=C.FEATURES_CSV):
    df = pd.read_csv(path)
    feat_cols = [c for c in df.columns if c not in C.META_COLS]
    return df, feat_cols


def transform(df, feat_cols):
    X = df[feat_cols].astype(float).copy()
    for c in feat_cols:
        if c not in C.NO_LOG and not c.startswith(C.NO_LOG_PREFIXES):
            X[c] = np.log1p(X[c].clip(lower=0))
    return X.values.astype(np.float32)


def split(df, mode=C.SPLIT_MODE, seed=C.SEED):
    """Return train / val / test DataFrames (`user_stratified`, `temporal`, or `stratified`)."""
    if mode == "user_stratified":
        # Group by user so zero user history leaks between train/val/test and timelines stay intact!
        u_scen = df.groupby("user")["scenario"].max().reset_index()
        strat_u = u_scen["scenario"] if (u_scen["scenario"].value_counts().min() >= 2) else (u_scen["scenario"] > 0).astype(int)
        pool_u, test_u = train_test_split(u_scen, test_size=C.TEST_SIZE, stratify=strat_u, random_state=seed)
        strat_p = pool_u["scenario"] if (pool_u["scenario"].value_counts().min() >= 2) else (pool_u["scenario"] > 0).astype(int)
        tr_u, va_u = train_test_split(pool_u, test_size=C.VAL_SIZE, stratify=strat_p, random_state=seed)
        train = df[df["user"].isin(set(tr_u["user"]))]
        val = df[df["user"].isin(set(va_u["user"]))]
        test = df[df["user"].isin(set(test_u["user"]))]
        return train.reset_index(drop=True), val.reset_index(drop=True), test.reset_index(drop=True)
    if mode == "temporal":
        days = np.sort(df["day"].unique())
        c1 = days[int(len(days) * (1 - C.TEST_SIZE) * (1 - C.VAL_SIZE))]
        c2 = days[int(len(days) * (1 - C.TEST_SIZE))]
        train = df[df["day"] < c1]
        val = df[(df["day"] >= c1) & (df["day"] < c2)]
        test = df[df["day"] >= c2]
        return train.reset_index(drop=True), val.reset_index(drop=True), test.reset_index(drop=True)
    pool, test = train_test_split(df, test_size=C.TEST_SIZE, stratify=df["label"], random_state=seed)
    strat = pool["label"] if pool["label"].sum() >= 2 else None
    train, val = train_test_split(pool, test_size=C.VAL_SIZE, stratify=strat, random_state=seed)
    return train.reset_index(drop=True), val.reset_index(drop=True), test.reset_index(drop=True)


def prepare(path=C.FEATURES_CSV, mode=C.SPLIT_MODE):
    df, feat_cols = load(path)
    tr, va, te = split(df, mode)
    scaler = StandardScaler().fit(transform(tr, feat_cols))
    out = {}
    for name, d in [("train", tr), ("val", va), ("test", te)]:
        out[name] = dict(df=d, X=scaler.transform(transform(d, feat_cols)).astype(np.float32),
                         y=d["label"].values.astype(np.float32))
    out["feat_cols"] = feat_cols
    return out


def partition(train_df, scheme=C.FL["partition"], num_clients=C.FL["num_clients"],
              alpha=C.FL["dirichlet_alpha"], seed=C.SEED):
    """Return list of index arrays, one per data owner (FL client).

    org       : each LDAP functional unit is a data owner (realistic cross-silo, non-IID)
    iid       : users shuffled uniformly into num_clients groups
    dirichlet : users assigned to clients with Dir(alpha) skew (label-skew via insider users)
    Partitioning is always by *user* so one user's history never spans two owners.
    """
    rng = np.random.default_rng(seed)
    users = train_df["user"].unique()
    if scheme == "org":
        groups = [np.where(train_df["org_unit"].values == u)[0] for u in sorted(train_df["org_unit"].unique())]
        groups = [g for g in groups if len(g)]
        if num_clients and num_clients < len(groups):  # merge smallest
            groups = sorted(groups, key=len)
            while len(groups) > num_clients:
                a, b = groups.pop(0), groups.pop(0)
                groups.append(np.concatenate([a, b]))
                groups = sorted(groups, key=len)
        return groups
    k = num_clients or 5
    if scheme == "iid":
        assign = {u: i % k for i, u in enumerate(rng.permutation(users))}
    else:
        bad = set(train_df.loc[train_df["label"] == 1, "user"])
        assign = {}
        for pool in (list(bad), [u for u in users if u not in bad]):
            p = rng.dirichlet([alpha] * k)
            for u in pool:
                assign[u] = rng.choice(k, p=p)
    cid = train_df["user"].map(assign).values
    return [np.where(cid == i)[0] for i in range(k) if (cid == i).any()]
