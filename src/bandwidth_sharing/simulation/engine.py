"""Replay a workload with owner-level allocation decisions in each region."""

from dataclasses import dataclass

from .workload import Trace


@dataclass(frozen=True)
class Observation:
    period: int
    region: int
    owner: int
    slots: int
    peer_period: int | None
    arrivals: tuple[bytes | None, ...]
    channels: tuple[tuple[float, ...], ...]


@dataclass(frozen=True)
class RegionResult:
    period: int
    region: int
    arrivals: tuple[bytes, ...]
    channels: tuple[tuple[float, ...], ...]
    grants: tuple[tuple[int, ...], ...]  # owner rows, recipient columns

    @property
    def budgets(self):
        return tuple(sum(column) for column in zip(*self.grants, strict=True))


def replay(trace: Trace, policy, delay=0):
    """Call policy(observation) for each owner, then publish the regional outcome."""
    if type(delay) is not int or delay < 0:
        raise ValueError("Delay must be a nonnegative integer")
    config = trace.scenario
    operators = range(config.operators)
    groups = []
    for region in range(len(config.rates)):
        start = region * config.operators * config.clients
        groups.append(tuple(
            slice(start + i * config.clients, start + (i + 1) * config.clients)
            for i in operators
        ))

    for period, frame in enumerate(trace.arrivals):
        peer_period = period - delay if period >= delay else None
        for region, slices in enumerate(groups):
            actual = tuple(frame[group] for group in slices)
            channels = tuple(trace.channels[group] for group in slices)
            grants = []
            for owner in operators:
                visible = list(actual)
                if delay:
                    for peer in operators:
                        if peer != owner:
                            visible[peer] = (None if peer_period is None
                                             else trace.arrivals[peer_period][slices[peer]])
                observation = Observation(period, region, owner, config.slots, peer_period,
                                          tuple(visible), channels)
                # Each owner's entire row expires at this region-period boundary.
                row = tuple(policy(observation))
                if len(row) != config.operators or any(type(n) is not int or n < 0 for n in row):
                    raise ValueError("Expected one nonnegative integer grant per regional operator")
                if sum(row) > config.slots:
                    raise ValueError(f"Slot budget exceeded at period {period}, region {region}, owner {owner}")
                grants.append(row)
            yield RegionResult(period, region, actual, channels, tuple(grants))


def local(view):
    return tuple(view.slots if i == view.owner else 0 for i in range(len(view.arrivals)))


def lend_spare(view):
    """Replay probe with one requested slot per visible arrival, for two operators."""
    if len(view.arrivals) != 2:
        raise ValueError("The lending probe requires two operators")
    peer = 1 - view.owner
    spare = max(0, view.slots - sum(view.arrivals[view.owner]))
    need = max(0, sum(view.arrivals[peer] or b"") - view.slots)
    row = list(local(view))
    row[peer] = min(spare, need)
    row[view.owner] -= row[peer]
    return tuple(row)
