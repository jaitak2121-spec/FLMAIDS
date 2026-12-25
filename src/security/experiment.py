"""Two processes on one host. Only serialized models cross the measured TCP links."""

import argparse
import hashlib
import json
import multiprocessing as mp
import os
import random
import socket
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from time import perf_counter as clock
from time import process_time

import numpy as np
import pandas as pd
import psutil
import xgboost as xgb

from src.security.identity import SUITES, generate
from src.security.tls import Context
from src.validation.bench import (
    BAG,
    FRAME,
    SEEDS,
    WORK,
    aggregate_bagging,
    local_tree,
    metrics,
    prepare,
    threshold,
    tree,
)
from src.validation.eligibility import inputs

PRIVATE = Path("results/security")
PUB = Path("docs/security")
OPTIONS = [*SUITES, "HA"]


def policy(mode, profiles):
    if mode not in OPTIONS:
        raise ValueError(mode)
    # Historical site risk only, fixed before validation or test inference.
    return [
        ("H2" if r["positive"] / r["days"] >= 0.003 else "H1") if mode == "HA" else mode
        for r in profiles
    ]


def reference(seed, n):
    arm = "scale" if n != 5 else ("primary" if seed in SEEDS[:5] else "repeat")
    return WORK / f"{arm}/{seed}-department-{n}" / BAG


def coordinator(pipe, root, merge=None):
    with ThreadPoolExecutor(10) as pool:
        while True:
            spec = pipe.recv()
            if spec is None:
                return
            names, run, rounds, fresh, resume = spec
            full_ms, resumed_ms = [], []
            channels = [Context(root, name, "server", resume=resume) for name in names]
            listeners = [socket.socket() for _ in names]
            for s in listeners:
                s.bind(("127.0.0.1", 0))
                s.listen()
                s.settimeout(30)
            pipe.send([s.getsockname() for s in listeners])
            ids = range(len(names))
            events = []
            volume = payload = enc = dec = 0
            digest = hashlib.sha256() if merge else None
            aggregate = setup = 0.0
            raw = b""
            start_cpu = process_time()
            for step in range(1, rounds + 1):
                if step == 1 or fresh:

                    def accept(
                        i, seq=step, contexts=channels, servers=listeners, token=run
                    ):
                        conn, _ = servers[i].accept()
                        return contexts[i].open(conn, token, i + 1, True, seq)

                    streams = list(pool.map(accept, ids))
                    for connection in streams:
                        if hasattr(connection, "handshake"):
                            (resumed_ms if connection.reused else full_ms).append(
                                connection.handshake * 1000
                            )
                    setup += sum(getattr(s, "handshake", 0) for s in streams)
                payload += len(raw) * len(names)
                down = clock()
                list(pool.map(lambda s, data=raw: s.send(data), streams))
                packets = list(pool.map(lambda s: (s.receive(), clock()), streams))
                updates = [pair[0] for pair in packets]
                events.append((down, [pair[1] for pair in packets]))
                payload += sum(map(len, updates))
                t = clock()
                if merge is not None:
                    raw = merge(raw, updates)
                    for packet in [*updates, raw]:
                        digest.update(len(packet).to_bytes(8, "big"))
                        digest.update(packet)
                else:
                    for data in updates:
                        if (
                            json.loads(data)["learner"]["gradient_booster"]["model"][
                                "gbtree_model_param"
                            ]["num_trees"]
                            != "1"
                        ):
                            raise ValueError("Expected one tree")
                        raw = aggregate_bagging(raw, data)
                aggregate += clock() - t
                if step == rounds:
                    final_send = clock()
                    list(pool.map(lambda s, data=raw: s.send(data), streams))
                    payload += len(raw) * len(names)
                if fresh or step == rounds:
                    for s in streams:
                        s.close()
                        volume += s.count
                        enc += getattr(s, "write_ns", 0)
                        dec += getattr(s, "read_ns", 0)
            for s in listeners:
                s.close()
            pipe.send(
                {
                    **({"payload_hash": digest.hexdigest()} if digest else {}),
                    "events": events,
                    "final_send": final_send,
                    "aggregate_s": aggregate,
                    "write_ns": enc,
                    "read_ns": dec,
                    "wire_bytes": volume,
                    "payload_bytes": payload,
                    "handshake_sum_s": setup or None,
                    "full_n": len(full_ms),
                    "resumed_n": len(resumed_ms),
                    "full_ms": np.mean(full_ms) if full_ms else None,
                    "resumed_ms": np.mean(resumed_ms) if resumed_ms else None,
                    "server_cpu": process_time() - start_cpu,
                }
            )


def trial(
    pool,
    pipe,
    root,
    shards,
    profiles,
    seed,
    mode,
    fresh,
    rounds,
    monitor,
    *,
    resume=False,
    config=None,
):
    n = len(shards)
    run = os.urandom(16)
    names = policy(mode, profiles)
    pipe.send((names, run, rounds, fresh, resume))
    channels = [
        Context(root, name, f"client{i + 1}", resume=resume)
        for i, name in enumerate(names)
    ]
    ports = pipe.recv()
    params = {
        "objective": "binary:logistic",
        "tree_method": "hist",
        "seed": seed,
        "base_score": 0.5,
        "nthread": 1,
        "max_depth": 5,
        "eta": 0.4 / n,
        "scale_pos_weight": 5,
        "reg_lambda": 1,
    }
    if config:
        params.update(
            max_depth=config["depth"],
            reg_lambda=config.get("lambda", 1),
            eta=config["rate"] / n,
            scale_pos_weight=config["weight"],
            **config.get("sampling", {}),
        )
    gate = threading.Semaphore(5)

    def site(i):
        x, y = shards[i]
        mat = xgb.DMatrix(x, label=y, nthread=1)
        enc = dec = 0
        fit = encode = decode = 0.0
        spans = []
        network = []
        for step in range(1, rounds + 1):
            if step == 1 or fresh:
                t = clock()
                stream = channels[i].open(
                    socket.create_connection(ports[i]), run, i + 1, False, step
                )
                spans.append((t, clock()))
            raw = stream.receive()
            network.append(clock())
            with gate:
                t = clock()
                update, f, d, e = local_tree(
                    mat,
                    raw,
                    dict(params, seed=seed + 17 * step + i)
                    if config and config.get("sampling")
                    else params,
                    True,
                )
                spans.append((t, clock()))
            fit += f
            encode += e
            decode += d
            if (
                i == 0
                and step in (1, 8, 16, 24)
                and seed == 17
                and n == 5
                and mode == "S0"
                and rounds == 24
                and not config
                and not fresh
            ):
                (PRIVATE / f"update{step}.bin").write_bytes(update)
            network.append(clock())
            stream.send(update)
            if step == rounds:
                final = stream.receive()
                done = clock()
            if step == rounds or fresh:
                stream.close()
                enc += getattr(stream, "write_ns", 0)
                dec += getattr(stream, "read_ns", 0)
        return final, fit, encode, decode, spans, network, done, enc, dec

    monitor.reset()
    cpu = process_time()
    start = clock()
    results = list(pool.map(site, range(n)))
    row = pipe.recv()
    model = tree(results[0][0])
    exported = model.save_raw(raw_format="ubj")
    wall = clock() - start
    used = process_time() - cpu + row.pop("server_cpu")
    assert model.num_boosted_rounds() == n * rounds
    assert all(r[0] == results[0][0] for r in results)
    for j, key in enumerate(("write_ns", "read_ns"), 7):
        row[key] += sum(r[j] for r in results)
    row["connect_sum_s"] = sum(
        sum(end - start for start, end in (r[4][::2] if fresh else r[4][:1]))
        for r in results
    )
    row.update(
        seconds=wall,
        cpu_s=used,
        cpu_pct=100 * used / wall,
        rss_mb=monitor.peak / 1e6,
        model_bytes=len(exported),
        profile=mode,
        seed=seed,
        clients=n,
        rounds=rounds,
        connections="resumed" if resume else "fresh" if fresh else "persistent",
        high_sites=names.count("H2"),
    )
    for j, label in enumerate(["client_s", "encode_s", "decode_s"], 1):
        row[label] = sum(r[j] for r in results)
    # Each interval spans an application send to completed receive on the same host.
    row["transfer_s"] = sum(
        max(r[5][2 * j] for r in results)
        - down
        + max(stop - r[5][2 * j + 1] for stop, r in zip(up, results))
        for j, (down, up) in enumerate(row.pop("events"))
    )
    row["transfer_s"] += max(r[6] for r in results) - row.pop("final_send")
    return row, model


class Monitor(threading.Thread):
    def __init__(self, pid):
        super().__init__(daemon=True)
        self.procs = [psutil.Process(), psutil.Process(pid)]
        self.stop = threading.Event()
        self.reset()
        self.start()

    def sample(self):
        return sum(p.memory_info().rss for p in self.procs)

    def reset(self):
        self.peak = self.sample()

    def run(self):
        while not self.stop.wait(0.02):
            self.peak = max(self.peak, self.sample())


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--profiles", nargs="+", choices=OPTIONS, default=OPTIONS)
    p.add_argument("--seeds", nargs="+", type=int, default=SEEDS)
    p.add_argument("--clients", nargs="+", type=int, default=[5])
    p.add_argument("--fresh", action="store_true")
    p.add_argument("--tag", default="training")
    p.add_argument(
        "--policy",
        action="store_true",
        help="Replay the locked validation policy after model delivery",
    )
    args = p.parse_args()
    if args.policy and (
        args.clients != [5] or args.tag in ("training", "fresh", "scale")
    ):
        p.error("Policy replay needs a separate --tag and five clients")
    if not args.tag.replace("_", "").isalnum():
        p.error("Invalid output tag")
    if not set(args.clients) <= {3, 5, 7, 10, 20}:
        p.error("Missing reference client count")
    file = PUB / (args.tag + ".csv")
    rows = pd.read_csv(file).to_dict("records") if file.exists() else []
    frame = pd.read_parquet(FRAME, filters=[("date", "<", pd.Timestamp("2011-01-01"))])
    test, tx, states = inputs()
    s = test.scenario.to_numpy()
    with tempfile.TemporaryDirectory() as folder, ThreadPoolExecutor(10) as pool:
        root = Path(folder)
        generate(root, max(args.clients))
        ctx = mp.get_context("spawn")
        parent, child = ctx.Pipe()
        server = ctx.Process(target=coordinator, args=(child, root), daemon=True)
        server.start()
        child.close()
        monitor = Monitor(server.pid)
        try:
            for n in args.clients:
                for seed in args.seeds:
                    shards, (vx, vy), profiles, _ = prepare(
                        frame, "department", seed, n
                    )
                    ref = reference(seed, n)
                    cutoff = json.loads(ref.with_suffix(".json").read_text())[
                        "threshold"
                    ]
                    order = args.profiles.copy()
                    random.Random(709 + seed + n).shuffle(order)
                    for pos, name in enumerate(order):
                        if any(
                            r["seed"] == seed
                            and r["clients"] == n
                            and r["profile"] == name
                            for r in rows
                        ):
                            continue
                        if seed == args.seeds[0]:
                            trial(
                                pool,
                                parent,
                                root,
                                shards,
                                profiles,
                                seed,
                                name,
                                args.fresh,
                                1,
                                monitor,
                            )
                        row, model = trial(
                            pool,
                            parent,
                            root,
                            shards,
                            profiles,
                            seed,
                            name,
                            args.fresh,
                            120 // n,
                            monitor,
                        )
                        np.testing.assert_allclose(
                            threshold(vy, model.inplace_predict(vx)),
                            cutoff,
                            rtol=0,
                            atol=1e-10,
                        )
                        scores = model.inplace_predict(tx)
                        np.testing.assert_array_equal(
                            scores, np.load(ref.with_suffix(".npy"))
                        )
                        row.update(
                            order=pos,
                            threshold=cutoff,
                            identical=True,
                            **metrics(s > 0, scores, cutoff, s),
                        )
                        if args.policy:
                            from src.security.access import replay

                            locks = pd.read_csv(
                                PUB / "alpha.csv",
                                converters={"cut": float, "raw_cut": float},
                            )
                            lock = locks[locks.selected & (locks.seed == seed)].iloc[0]
                            assert lock.raw_cut == cutoff
                            actions = replay(
                                test[["user", "date"]],
                                states,
                                scores,
                                cutoff,
                                lock.alpha,
                                lock.cut,
                            )
                            denies = np.array(actions) == 4
                            row.update(
                                policy_tp=int(denies[s > 0].sum()),
                                policy_fp=int(denies[s == 0].sum()),
                                challenges=actions.count(3),
                            )
                        rows.append(row)
                        pd.DataFrame(rows).to_csv(file, index=False)
                        print(
                            n,
                            seed,
                            name,
                            round(row["seconds"], 3),
                            row["wire_bytes"],
                            flush=True,
                        )
        finally:
            monitor.stop.set()
            monitor.join()
            if server.is_alive():
                parent.send(None)
            server.join(3)


if __name__ == "__main__":
    main()
