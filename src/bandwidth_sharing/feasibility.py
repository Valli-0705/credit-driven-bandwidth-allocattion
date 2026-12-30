"""FYP-16: two-operator solver feasibility for IEEE equations 7–11."""

import argparse
import heapq
import json
import math
import platform
import resource
import statistics
import sys
import time
from dataclasses import dataclass

if __package__:
    from .simulation.workload import Scenario, arrival_frames
else:
    from simulation.workload import Scenario, arrival_frames


@dataclass(frozen=True)
class Model:
    slots: int = 20
    subdivisions: int = 1
    weight: float = 1.0
    capacity: float = 10.0  # millions of bits per slot, a normalization assumption
    gamma: float = 0.8
    threshold: float = 0.3
    target: float = 0.95
    imbalance: float = 0.001

    def __post_init__(self):
        if self.slots < 1 or self.subdivisions < 1:
            raise ValueError("Slot count and subdivisions must be positive")
        if not all(math.isfinite(x) and x > 0 for x in (self.weight, self.capacity, self.gamma)):
            raise ValueError("Weight, capacity and gamma must be finite and positive")

    def quality(self, units):
        slots = units / self.subdivisions
        return math.log((slots * self.capacity / self.slots + 0.1) / 0.4) / self.gamma


@dataclass(frozen=True)
class Allocation:
    objective: float
    net_to_a: int  # signed grid units, positive when B supplies A
    assigned: tuple[tuple[int, ...], tuple[int, ...]]


def dynamic_curve(rewards, budget):
    """Best utility at every budget, with backpointers for the winning split."""
    values = [0.0] * (budget + 1)
    choices = []
    for reward in rewards:
        previous = values
        values = []
        row = []
        for limit in range(budget + 1):
            score, units = max(
                (previous[limit - n] + reward[n], n) for n in range(limit + 1)
            )
            values.append(score)
            row.append(units)
        choices.append(row)

    def recover(limit):
        assigned = []
        for row in reversed(choices):
            units = row[limit]
            assigned.append(units)
            limit -= units
        return tuple(reversed(assigned))

    return values, recover


def marginal_curve(rewards, budget):
    """Merge diminishing marginal utilities. Fall back on threshold jumps."""
    gains = []
    for row in rewards:
        increments = [right - left for left, right in zip(row, row[1:])]
        if any(b > a for a, b in zip(increments, increments[1:])):
            return dynamic_curve(rewards, budget)
        gains.append(increments)

    values = [sum(row[0] for row in rewards)]
    order = []
    queue = [(-row[0], i, 0) for i, row in enumerate(gains)]
    heapq.heapify(queue)
    for _ in range(budget):
        if not queue:
            values.append(values[-1])
            continue
        negative_gain, client, index = heapq.heappop(queue)
        values.append(values[-1] - negative_gain)
        order.append(client)
        if index + 1 < budget:
            heapq.heappush(queue, (-gains[client][index + 1], client, index + 1))

    def recover(limit):
        assigned = [0] * len(rewards)
        for client in order[:limit]:
            assigned[client] += 1
        return tuple(assigned)

    return values, recover


def solve_region(model, active_debts, sharing, curve=dynamic_curve):
    """Solve one region at fixed opening debts. Only active clients are passed."""
    own = model.slots * model.subdivisions
    quality = [model.quality(n) for n in range(2 * own + 1)]
    curves = []
    for debts in active_debts:
        rewards = [
            [model.weight * q + debt * (q >= model.threshold) for q in quality]
            for debt in debts
        ]
        curves.append(curve(rewards, 2 * own))
    (a, recover_a), (b, recover_b) = curves

    # Opposing transfers cancel in both the budgets and the sharing penalty.
    def objective(net):
        penalty = (sharing[0] - sharing[1]) * net / model.subdivisions
        return a[own + net] + b[own - net] - penalty

    net = max(range(-own, own + 1), key=lambda x: (objective(x), -abs(x)))
    return Allocation(objective(net), net, (recover_a(own + net), recover_b(own - net)))


def residual(model, result):
    """Maximum nonnegativity or capacity violation, measured in slots."""
    own = model.slots * model.subdivisions
    a, b = result.assigned
    return max(0, abs(result.net_to_a) - own,
               sum(a) - own - result.net_to_a, sum(b) - own + result.net_to_a,
               *(-x for x in a + b)) / model.subdivisions


def benchmark(model, periods, seed, beta, scale):
    """Replay mirrored Bernoulli arrivals with common opening debts for both solvers."""
    scenario = Scenario.mirrored(beta, scale, periods=periods, seed=seed, slots=model.slots,
                                 capacities=(model.capacity,))
    debts = [[[0.0] * scenario.clients for _ in row] for row in scenario.rates]
    sharing = [0.0, 0.0]
    timings = {dynamic_curve: [], marginal_curve: []}
    max_error = max_residual = 0.0
    arrivals = successes = 0
    total_quality = 0.0
    transfers = 0.0
    for frame in arrival_frames(scenario):
        net = 0
        for region in range(2):
            active = []
            for operator in range(2):
                start = (region * scenario.operators + operator) * scenario.clients
                active.append([i for i in range(scenario.clients) if frame[start + i]])
            opening = [[debts[region][op][i] for i in indices]
                       for op, indices in enumerate(active)]
            results = []
            for curve, samples in timings.items():
                start = time.perf_counter()
                result = solve_region(model, opening, sharing, curve)
                samples.append(time.perf_counter() - start)
                max_residual = max(max_residual, residual(model, result))
                results.append(result)
            reference, candidate = results
            error = abs(reference.objective - candidate.objective)
            max_error = max(max_error, error)
            if not math.isfinite(error) or error > 1e-9 or max_residual > 0:
                raise ArithmeticError("Solver disagreement or infeasible allocation")
            net += reference.net_to_a / model.subdivisions
            transfers += abs(reference.net_to_a) / model.subdivisions
            for op, indices in enumerate(active):
                for i, units in zip(indices, reference.assigned[op], strict=True):
                    quality = model.quality(units)
                    success = quality >= model.threshold
                    arrivals += 1
                    successes += success
                    total_quality += quality
                    old = debts[region][op][i]
                    debts[region][op][i] = max(0, old + model.target - success)
        sharing = [max(0, old + change - model.imbalance)
                   for old, change in zip(sharing, (net, -net))]

    summary = {}
    for curve, samples in timings.items():
        elapsed = [a + b for a, b in zip(samples[::2], samples[1::2])]
        summary[curve.__name__] = {
            "median_ms_per_period": statistics.median(elapsed) * 1000,
            "p95_ms_per_period": sorted(elapsed)[math.ceil(0.95 * periods) - 1] * 1000,
            "projected_seconds_per_10000": statistics.mean(elapsed) * 10000,
        }
    return {
        "python": platform.python_version(), "platform": platform.platform(),
        "model": vars(model), "seed": seed, "periods": periods, "beta": beta, "scale": scale,
        "solvers": summary, "max_absolute_objective_gap": max_error,
        "max_violation_slots": max_residual, "feasible_region_solves": periods * 4,
        "timeout_limit_seconds": None, "arrivals": arrivals, "successes": successes,
        "mean_quality_per_arrival": total_quality / arrivals if arrivals else None,
        "mean_slots_transferred_per_region": transfers / (2 * periods),
        "peak_process_rss_mib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        / (1024 ** 2 if sys.platform == "darwin" else 1024),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--periods", type=int, default=100)
    parser.add_argument("--seed", type=int, default=16)
    parser.add_argument("--beta", type=float, default=0.15)
    parser.add_argument("--scale", type=float, default=1.0)
    parser.add_argument("--weight", type=float, default=1.0)
    parser.add_argument("--capacity", type=float, default=10.0)
    parser.add_argument("--subdivisions", type=int, default=1)
    args = parser.parse_args()
    if args.periods < 1 or not 0 <= args.beta <= 0.5 or not 0 <= args.scale <= 1:
        parser.error("Require periods >= 1, beta in [0, 0.5] and scale in [0, 1]")
    settings = Model(subdivisions=args.subdivisions, weight=args.weight, capacity=args.capacity)
    print(json.dumps(benchmark(settings, args.periods, args.seed, args.beta, args.scale), indent=2))
