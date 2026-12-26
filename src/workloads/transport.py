"""Trusted, serial local replay of archived blend trees. No employee input."""

import os
import random
import socket
import tempfile
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from time import perf_counter, sleep

import pandas as pd

from src.security.identity import generate
from src.security.target import BAG, CONFIGS, OUT, PLUS, SEEDS, WORK, tree
from src.security.tls import Context

DEST = Path("results/13_two_layer")
PRIVATE = Path("results/synthetic_private")
GEN = 42026
MODES = ["A", "B", "C", "D-persistent", "D-resume"]


def checkpoints(seed):
    base = (
        WORK / ("primary" if seed in SEEDS[:5] else "repeat") / f"{seed}-department-5"
    )
    paths = [base / f"{BAG}.model"] + [
        OUT / f"{seed}-{key}.model" for key in [*CONFIGS, *PLUS]
    ]
    return [tree(path.read_bytes()) for path in paths]


def workload(seed):
    rng = random.Random(GEN + seed)
    rows = []
    folder = PRIVATE / str(seed)
    folder.mkdir(parents=True, exist_ok=True)
    for component, model in enumerate(checkpoints(seed)):
        n = model.num_boosted_rounds()
        assert n % 5 == 0
        for start in range(0, n, 5):
            down = bytes(model[:start].save_raw("ubj")) if start else b""
            for j in range(5):
                up = bytes(model[start + j : start + j + 1].save_raw("ubj"))
                key = f"{component}-{start // 5 + 1}-{j + 1}"
                (folder / f"{key}.up").write_bytes(up)
                (folder / f"{key}.down").write_bytes(down)
                rows.append(
                    (
                        component,
                        start // 5 + 1,
                        j + 1,
                        start == 75,
                        rng.choice([0, 1]),
                        key,
                        down,
                        up,
                    )
                )
    assert len(rows) == 900
    return rows


def connect(pool, a, b, run, site, seq, resume):
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen()
        client = socket.create_connection(listener.getsockname())
        server, _ = listener.accept()
    jobs = [
        pool.submit(ctx.open, sock, run, site, side, seq)
        for ctx, sock, side in [(a, server, True), (b, client, False)]
    ]
    s, c = [job.result() for job in jobs]
    if not (s.reused == c.reused == resume):
        raise ConnectionError("Unexpected handshake mode")
    return s, c


def replay(root, pool, seed, mode, rows):
    tickets = mode in ("C", "D-resume")
    persistent = mode in ("B", "D-persistent")
    log = []
    conns = {}

    def close(site):
        s, c, index = conns.pop(site)
        c.close()
        s.close()
        log[index]["connection_bytes"] = s.count

    for comp, r, site, expired, delay, key, down, up in rows:
        if r == 1 and site == 1:
            for old in list(conns):
                close(old)
            run = os.urandom(16)
            contexts = {}
        reset = r == 1 or expired
        if reset:
            if site in conns:
                close(site)
            contexts[site] = (
                Context(root, "H1", "server", resume=tickets),
                Context(root, "H1", f"client{site}", resume=tickets),
            )
        new = site not in conns
        start = perf_counter()
        if new:
            s, c = connect(
                pool,
                *contexts[site],
                run,
                site,
                1 if reset else r,
                tickets and not reset,
            )
            conns[site] = (s, c, len(log))
        else:
            s, c, _ = conns[site]

        def exchange(sender, receiver, data):
            sender.send(data)
            if receiver.receive() != data:
                raise ValueError("Payload mismatch")

        job = pool.submit(s.send, down)
        if delay:
            sleep(delay / 1000)
        if c.receive() != down:
            raise ValueError("Downlink mismatch")
        job.result()
        exchange(c, s, up)
        elapsed = (perf_counter() - start) * 1000
        log.append(
            {
                "seed": seed,
                "mode": mode,
                "component": comp,
                "round": r,
                "client": site,
                "payload": key,
                "upload_bytes": len(up),
                "download_bytes": len(down),
                "expired": expired,
                "reconnect": new and r > 1,
                "delay_ms": delay,
                "status": ("resumed" if c.reused else "full") if new else "open",
                "handshake_ms": 1000 * max(c.handshake, s.handshake) if new else None,
                "exchange_ms": elapsed,
                "connection_bytes": 0,
            }
        )
        if not persistent:
            close(site)
    for site in list(conns):
        close(site)
    return pd.DataFrame(log)


def main():
    DEST.mkdir(parents=True, exist_ok=True)
    summary = []
    with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(2) as pool:
        root = Path(tmp)
        generate(root, 5, ["H1"])
        for seed in SEEDS:
            rows = workload(seed)
            digest = sha256()
            for *_, down, up in rows:
                for data in (down, up):
                    digest.update(len(data).to_bytes(8, "big") + data)
            order = MODES.copy()
            random.Random(GEN + seed).shuffle(order)
            for mode in order:
                t = replay(root, pool, seed, mode, rows)
                t.to_csv(PRIVATE / f"{seed}-{mode}.csv", index=False)
                if seed == SEEDS[0] and mode == "C":
                    t.iloc[:85].to_csv("synthetic/l2_sample.csv", index=False)
                payload = t.upload_bytes.sum() + t.download_bytes.sum()
                wire = t.connection_bytes.sum()
                summary.append(
                    {
                        "seed": seed,
                        "mode": mode,
                        "digest": digest.hexdigest(),
                        "events": len(t),
                        "full": (t.status == "full").sum(),
                        "resumed": (t.status == "resumed").sum(),
                        "open_events": (t.status == "open").sum(),
                        "expired": t.expired.sum(),
                        "reconnects": t.reconnect.sum(),
                        "payload_bytes": payload,
                        "wire_bytes": wire,
                        "overhead_bytes": wire - payload,
                        "full_ms": t[t.status == "full"].handshake_ms.mean(),
                        "resumed_ms": t[t.status == "resumed"].handshake_ms.mean(),
                        "mean_ms": t.exchange_ms.mean(),
                        "p95_ms": t.exchange_ms.quantile(0.95),
                        "local_ms": t[t.delay_ms == 0].exchange_ms.mean(),
                        "delayed_ms": t[t.delay_ms == 1].exchange_ms.mean(),
                    }
                )
                print(seed, mode, wire, flush=True)
                pd.DataFrame(summary).to_csv(DEST / "l2.csv", index=False)


if __name__ == "__main__":
    main()
