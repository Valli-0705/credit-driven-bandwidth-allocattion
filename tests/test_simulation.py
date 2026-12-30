import tempfile
import unittest
from pathlib import Path

from bandwidth_sharing.simulation.__main__ import rates_and_correlations, summarize
from bandwidth_sharing.simulation.engine import lend_spare, local, replay
from bandwidth_sharing.simulation.workload import Scenario, Trace


class WorkloadChecks(unittest.TestCase):
    def test_main_preset_and_phase_one_sequence(self):
        trace = Trace.generate(Scenario())
        self.assertEqual(len(trace.arrivals), 10_000)
        self.assertEqual(trace.scenario.population, 120)
        self.assertEqual(trace.scenario.slots, 20)
        self.assertEqual(sum(map(sum, trace.arrivals[:100])), 5955)
        self.check_statistics(trace, 0)

    def check_statistics(self, trace, correlation):
        groups = rates_and_correlations(trace)
        for observed, expected in zip(groups, [0.15, 0.85, 0.85, 0.15], strict=True):
            self.assertAlmostEqual(observed["rate"], expected, delta=0.01)
            self.assertAlmostEqual(observed["lag_one"], correlation, delta=0.015)

    def test_correlated_demand_and_independent_channels(self):
        trace = Trace.generate(Scenario(correlation=0.5, capacities=(8, 10)))
        self.check_statistics(trace, 0.5)
        self.assertEqual(trace.arrivals, Trace.generate(Scenario(correlation=0.5)).arrivals)
        for i in range(0, 120, 30):
            self.assertEqual(sorted(trace.channels[i:i + 30]), [8] * 15 + [10] * 15)

    def test_round_trip_and_policy_independence(self):
        original = Trace.generate(Scenario(periods=20, capacities=(8, 10)))
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "pilot.trace"
            original.save(path)
            loaded = Trace.load(path)
            self.assertEqual(loaded, original)
            self.assertEqual(loaded.checksum(), original.checksum())
            first = summarize(loaded, local, 0)
            second = summarize(Trace.load(path), lend_spare, 0)
            self.assertEqual(first["event_sha256"], second["event_sha256"])
            self.assertEqual(first["transferred_slots"], 0)
            self.assertGreater(second["transferred_slots"], 0)
            path.write_bytes(path.read_bytes()[:-1])
            with self.assertRaisesRegex(ValueError, "checksum"):
                Trace.load(path)


class ClockChecks(unittest.TestCase):
    def test_idle_single_and_overload(self):
        for rates, clients, expected in [((0, 0), 30, 0), ((1, 0), 1, 1), ((1, 1), 30, 60)]:
            config = Scenario(rates=(rates,), periods=1, clients=clients)
            result, = replay(Trace.generate(config), lend_spare)
            self.assertEqual(sum(map(sum, result.arrivals)), expected)
            self.assertEqual(result.budgets, (20, 20))

    def test_lending_and_region_isolation(self):
        config = Scenario(rates=((0, 1), (1, 0)), periods=1)
        first, second = replay(Trace.generate(config), lend_spare)
        self.assertEqual(first.budgets, (10, 30))
        self.assertEqual(second.budgets, (30, 10))

    def test_no_banking_across_regions_or_periods(self):
        trace = Trace.generate(Scenario(periods=2))
        for target in [(0, 1), (1, 0)]:
            def spend(view):
                if (view.period, view.region) == target:
                    return (1, 20)
                return (0, 0)

            with self.assertRaisesRegex(ValueError, "budget exceeded"):
                list(replay(trace, spend))

    def test_delayed_peers_and_current_local_observations(self):
        trace = Trace.generate(Scenario(periods=9, clients=5))
        for delay in (0, 1, 5):
            seen = []

            def inspect(view):
                seen.append(view)
                return local(view)

            results = list(replay(trace, inspect, delay))
            self.assertEqual(len(seen), 36)
            for view in seen:
                index = 2 * view.period + view.region
                owner, peer = view.owner, 1 - view.owner
                self.assertEqual(view.arrivals[owner], results[index].arrivals[owner])
                if view.period < delay:
                    self.assertIsNone(view.peer_period)
                    self.assertIsNone(view.arrivals[peer])
                else:
                    self.assertEqual(view.peer_period, view.period - delay)
                    self.assertEqual(view.arrivals[peer], results[index - 2 * delay].arrivals[peer])

    def test_invalid_grants(self):
        trace = Trace.generate(Scenario(periods=1))
        for grants in ((-1, 20), (0, 0, 1), (0.5, 1)):
            with self.assertRaises(ValueError):
                list(replay(trace, lambda view: grants))
