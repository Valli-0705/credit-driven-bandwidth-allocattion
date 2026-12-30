import itertools
import math
import unittest

from bandwidth_sharing.feasibility import Model, dynamic_curve, marginal_curve, residual, solve_region


class SolverChecks(unittest.TestCase):
    def test_balanced_service_requires_one_transfer(self):
        # Strict concavity gives equal service to four identical clients.
        model = Model(slots=2)
        expected = 4 * math.log(5.1 / 0.4) / 0.8
        for curve in (dynamic_curve, marginal_curve):
            result = solve_region(model, [[0, 0, 0], [0]], [0, 0], curve)
            self.assertEqual(result.net_to_a, 1)
            self.assertEqual(result.assigned, ((1, 1, 1), (1,)))
            self.assertAlmostEqual(result.objective, expected, places=12)
            self.assertEqual(residual(model, result), 0)

    def test_independent_enumeration_with_threshold_and_sharing_debt(self):
        model = Model(slots=2, capacity=0.6)
        # Enumerate both directional transfers, including idle and reciprocal slots.
        best = -math.inf
        for ab, ba in itertools.product(range(3), repeat=2):
            for x, y, z in itertools.product(range(5), repeat=3):
                if x + y > 2 - ab + ba or z > 2 - ba + ab:
                    continue
                value = -0.75 * (ba - ab) - 0.25 * (ab - ba)
                for count, debt in zip((x, y, z), (4, 1, 2)):
                    q = math.log((0.3 * count + 0.1) / 0.4) / 0.8
                    value += q + (debt if q >= 0.3 else 0)
                best = max(best, value)
        for curve in (dynamic_curve, marginal_curve):
            result = solve_region(model, [[4, 1], [2]], [0.75, 0.25], curve)
            self.assertAlmostEqual(result.objective, best, places=12)
            self.assertEqual(residual(model, result), 0)

    def test_idle_region(self):
        for curve in (dynamic_curve, marginal_curve):
            result = solve_region(Model(), [[], []], [0, 0], curve)
            self.assertEqual((result.objective, result.net_to_a), (0, 0))

    def test_fractional_grid(self):
        result = solve_region(Model(slots=1, subdivisions=2), [[0, 0], [0, 0]], [0, 0])
        self.assertEqual(result.assigned, ((1, 1), (1, 1)))
