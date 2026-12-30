"""Generate or reopen a trace and compare two replay probes."""

import argparse
import hashlib
import json
import statistics
from pathlib import Path

from .engine import lend_spare, local, replay
from .workload import Scenario, Trace


def summarize(trace, policy, delay):
    observed = hashlib.sha256()
    transferred = 0
    for result in replay(trace, policy, delay):
        observed.update(b"".join(result.arrivals))
        observed.update(json.dumps(result.channels).encode())
        for owner, row in enumerate(result.grants):
            transferred += sum(row) - row[owner]
    return {"event_sha256": observed.hexdigest(), "transferred_slots": transferred}


def rates_and_correlations(trace):
    config = trace.scenario
    groups = []
    for start in range(0, config.population, config.clients):
        series = [frame[start:start + config.clients] for frame in trace.arrivals]
        samples = b"".join(series)
        lag = None
        if len(series) > 1:
            before, after = samples[:-config.clients], samples[config.clients:]
            if min(before) != max(before) and min(after) != max(after):
                lag = statistics.correlation(before, after)
        groups.append({"rate": statistics.mean(samples), "lag_one": lag})
    return groups


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    generate = commands.add_parser("generate")
    generate.add_argument("--periods", type=int, default=10_000)
    generate.add_argument("--seed", type=int, default=16)
    generate.add_argument("--beta", type=float, default=0.15)
    generate.add_argument("--scale", type=float, default=1.0)
    generate.add_argument("--correlation", type=float, default=0.0)
    generate.add_argument("--capacities", nargs="+", type=float, default=[10.0])
    for command in (generate, commands.add_parser("replay")):
        command.add_argument("path", type=Path)
        command.add_argument("--delay", type=int, default=0)
    args = parser.parse_args()
    if args.delay < 0:
        parser.error("Delay must be nonnegative")
    if args.command == "generate":
        scenario = Scenario.mirrored(args.beta, args.scale, periods=args.periods, seed=args.seed,
                                     correlation=args.correlation, capacities=tuple(args.capacities))
        Trace.generate(scenario).save(args.path)
    trace = Trace.load(args.path)
    runs = {policy.__name__: summarize(trace, policy, args.delay) for policy in (local, lend_spare)}
    if runs["local"]["event_sha256"] != runs["lend_spare"]["event_sha256"]:
        raise RuntimeError("Policies saw different external events")
    print(json.dumps({
        "trace_sha256": trace.checksum(),
        "periods": trace.scenario.periods,
        "population": trace.scenario.population,
        "delay": args.delay,
        "groups_in_region_order": rates_and_correlations(trace),
        "policies": runs,
    }, indent=2))


if __name__ == "__main__":
    main()
