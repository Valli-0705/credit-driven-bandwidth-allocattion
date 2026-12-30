"""Seeded external workload. Clients are ordered by region, operator, then local ID."""

import hashlib
import json
import math
import random
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass(frozen=True)
class Scenario:
    rates: tuple[tuple[float, ...], ...] = ((0.15, 0.85), (0.85, 0.15))
    clients: int = 30
    slots: int = 20
    periods: int = 10_000
    seed: int = 16
    correlation: float = 0.0
    capacities: tuple[float, ...] = (10.0,)  # million bits per slot

    def __post_init__(self):
        if any(type(n) is not int or n <= 0 for n in (self.clients, self.slots, self.periods)):
            raise ValueError("Clients, slots and periods must be positive integers")
        if not self.rates or not self.rates[0] or any(len(row) != self.operators for row in self.rates):
            raise ValueError("Expected a rectangular region by operator rate matrix")
        if not 0 <= self.correlation <= 1 or any(
            not 0 <= rate <= 1 for row in self.rates for rate in row
        ):
            raise ValueError("Rates and correlation must lie in [0, 1]")
        if not self.capacities or any(not math.isfinite(c) or c <= 0 for c in self.capacities):
            raise ValueError("Channel capacities must be finite and positive")

    @property
    def operators(self):
        return len(self.rates[0])

    @property
    def population(self):
        return len(self.rates) * self.operators * self.clients

    @classmethod
    def mirrored(cls, beta=0.15, scale=1.0, **settings):
        if not 0 <= beta <= 0.5 or not 0 <= scale <= 1:
            raise ValueError("Require beta in [0, 0.5] and scale in [0, 1]")
        low, high = scale * beta, scale * (1 - beta)
        return cls(rates=((low, high), (high, low)), **settings)


def arrival_frames(scenario):
    """Binary AR(1) with stationary probability p and lag-one correlation rho."""
    rng = random.Random(scenario.seed)
    rates = [rate for row in scenario.rates for rate in row for _ in range(scenario.clients)]
    previous = None
    rho = scenario.correlation
    for _ in range(scenario.periods):
        if previous is None or rho == 0:
            frame = bytes(rng.random() < rate for rate in rates)
        else:
            frame = bytes(
                rng.random() < (1 - rho) * rate + rho * last
                for rate, last in zip(rates, previous, strict=True)
            )
        yield frame
        previous = frame


@dataclass(frozen=True)
class Trace:
    scenario: Scenario
    channels: tuple[float, ...]
    arrivals: tuple[bytes, ...]

    def __post_init__(self):
        size = self.scenario.population
        if len(self.channels) != size or any(c not in self.scenario.capacities for c in self.channels):
            raise ValueError("Invalid channel vector")
        if len(self.arrivals) != self.scenario.periods or any(
            len(frame) != size or max(frame) > 1 for frame in self.arrivals
        ):
            raise ValueError("Invalid arrival frames")

    @classmethod
    def generate(cls, scenario):
        rng = random.Random(f"channels:{scenario.seed}")
        channels = []
        for _ in range(len(scenario.rates) * scenario.operators):
            group = [scenario.capacities[i % len(scenario.capacities)] for i in range(scenario.clients)]
            rng.shuffle(group)
            channels.extend(group)
        return cls(scenario, tuple(channels), tuple(arrival_frames(scenario)))

    def _payload(self):
        return json.dumps({
            "version": 1,
            "scenario": asdict(self.scenario),
            "channels": self.channels,
            "arrivals": [frame.hex() for frame in self.arrivals],
        }, sort_keys=True, separators=(",", ":")).encode()

    def checksum(self):
        return hashlib.sha256(self._payload()).hexdigest()

    def save(self, path):
        path = Path(path)
        payload = self._payload()
        digest = hashlib.sha256(payload).hexdigest().encode()
        with tempfile.TemporaryDirectory(dir=path.parent) as staging:
            temp = Path(staging) / "trace"
            with temp.open("wb") as output:
                output.write(digest + b"\n" + payload)
            temp.replace(path)

    @classmethod
    def load(cls, path):
        digest, _, payload = Path(path).read_bytes().partition(b"\n")
        if hashlib.sha256(payload).hexdigest().encode() != digest:
            raise ValueError("Trace checksum mismatch")
        data = json.loads(payload)
        if data["version"] != 1:
            raise ValueError("Unsupported trace version")
        settings = data["scenario"]
        settings["rates"] = tuple(tuple(row) for row in settings["rates"])
        settings["capacities"] = tuple(settings["capacities"])
        return cls(Scenario(**settings), tuple(data["channels"]),
                   tuple(bytes.fromhex(frame) for frame in data["arrivals"]))
