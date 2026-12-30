# FYP-16 — Wireless model and solver feasibility

[Ticket](https://mdcix.atlassian.net/browse/FYP-16) · [IEEE paper](ieee_base_paper.pdf) · [Companion work, Section V-A](https://arxiv.org/pdf/2401.10681#page=6) · [Benchmark](../src/bandwidth_sharing/feasibility.py)

**Decision.** Use the finite-grid dynamic program as a two-operator reference and the marginal-gain implementation as a fast path when the discrete gains decrease. Both handle the original logarithm and hard quality threshold on the selected grid. Continuous optimality, the authors' exact numerical settings and agreement with their published curves remain open.

## Source and parameter register

Table 1 and Section III define operator i, region r, client n and scheduling period k. Each operator owns T slots in each region, and each client belongs to one operator-region group. Capacity c is the amount deliverable to that client per slot. The main settings below come from [Table 2 and Section V-A, PDF page 7](ieee_base_paper.pdf#page=7).

| Input | Published value | Benchmark interpretation |
| --- | --- | --- |
| Operators, regions, clients | 2, 2, 30 per operator **per region** | 4 groups, 120 clients total |
| T | 20 slots per owner per region per period | 40 slots per region, 80 per period |
| Timely delivery target q | 0.95 | Fraction of arrived packets per client |
| c | 10 × 10⁶ bits per timeslot | Test 10 in million-bit units and 10⁷ literally |
| Minimum quality | 0.3 | Inclusive comparison against unrounded quality |
| Quality scale γ | 0.8 | Dimensionless |
| Pairwise bound ζ | 0.001 | Mean net slots per period across all regions |
| Periods | 10,000 in Section V-A | 100 in the short timing run |
| Weight V | Positive, value absent from Table 2 | Pilot 1, sensitivity 10 and 100 |
| Slot divisibility | No explicit integer domain in (3)–(5) | Whole and half slots as separate finite grids |

The companion study motivates a roughly 20 ms video period and a fit using Mbps. The IEEE table labels c in bits per slot. Converting the constants in the fit to physical units requires confirmation. The two inputs above probe numerical sensitivity. Neither establishes the authors' exact implementation. Follow the IEEE paper for replication.

### Equation map

| Equation | Responsibility and check |
| --- | --- |
| 1 | For each client compare timely successes per period with q times its arrival probability in the long run. Also report successes per arrival, excluding empty denominators. |
| 2 | For each pair, bound the absolute long-run average of net transfers summed across regions by ζ. Individual periods may exceed it. |
| 3–5 | S[i,j,r] is supplied by i to j, including diagonal retention. Nonnegative row sums are at most T. Allocations to j's clients fit its column sum. Check these budgets in slot units. |
| 6 | Average the sum of modeled client qualities over periods. The short run reports a per-arrival diagnostic separately. |
| 7–8 | Maximize the sum of quality debt times timely success plus V times quality, less each directional sharing debt times net slots received. Optimize with opening debts and current arrivals. |
| 9 | Active clients update debt to max(0, old + q − success). Inactive clients keep their debt. Initialize at zero. |
| 10 | Once per period, update each direction to max(0, old + net received across regions − ζ). Initialize at zero. |
| 11 | Q(t) = ln((t c / T + 0.1) / 0.4) / γ for t allocated slots. Use the logarithm directly, including negative scores for active unserved clients. |
| 12 | The printed marginal quality is 0.4 / [γ (t + 0.1 T / c)]. Differentiating (11) gives 1 / [γ (t + 0.1 T / c)]. At t = 1, T = 20, c = 10, γ = 0.8 these are 0.416667 and 1.041667. Use (11) for optimization and compare both conventions for Figure 3c. |

An absent client receives zero slots, has no success and contributes no utility in this pilot. Including Q(0) for inactive clients would shift the objective by a trace-dependent constant and could change percentage gains. Check both conventions before comparing Figure 3a. An active packet expires at period end. With the pilot parameters Q(0) ≈ −1.733 and Q(1) ≈ 0.507. One whole slot suffices. Half a slot falls below threshold. A miss raises quality debt even when no slots are available.

## Figure register and cost estimates

For Figures 3–9, a pair (a,b) gives the arrival probabilities for operators A and B in region 1. Swap them in region 2. Each client independently draws a Bernoulli arrival except in the correlated experiment. For scale s, set a = sβ and b = s(1−β). Section V-A gives β = 0, 0.05, …, 0.50. The plotted imbalance b/a − 1 is undefined at zero and equals 18 at 0.05, outside the plots ending at 8. Preserve these configurations separately. The cost estimates use all 11 settings where applicable.

| Figure | Inputs read from the paper | Budget per seed, in 10,000-period runs |
| --- | --- | --- |
| 2 | Analytical deadline sweep, (service rate, intensity) in {0.1, 0.9} × {0.1, 0.9} | Direct formula, no allocation solves |
| 3a–c | s = 0.1, 0.25, 0.5, 0.75, 1. Record QoE gain, sharing and marginal quality together | 55 pairs of sharing and local runs |
| 4 | (0.1,0.9), (0.4,0.6), (0.2,0.3), (0.05,0.45). Half the clients have c = 10, others 8 through 20 in million-bit units | 52 pairs |
| 5 | Same five scales as Figure 3. Equal thirds with γ = 1, 0.8, 0.6 | 55 pairs |
| 6 | (0.1,0.4), (0.2,0.8), (0.25,1). First capacity 10, second 10 through 6 in unit steps. Use the legend's last pair directly | 15 pairs |
| 7 | s = 0.1, 0.5, 1. Compare hard indicator with capped Q / Qmin approximation | 33 triples including local control |
| 8 | s = 1, 0.1. AR(1) coefficient 0.5, coordination delay 0, 1, 5 periods. Plotted imbalance markers at 0, 0.5, 1.33, 3, 8 | 30 sharing runs plus 10 reusable local controls |
| 9 | Ten regions. A probabilities 0.95, 0.85, …, 0.05 and B probabilities 1 − A | One pair at five times the two-region work |
| Guard intervals | Section V-B repeats Figure 3a up to 71 μs. Pilot endpoints 0 and 71 μs, reuse zero | 55 additional pairs per nonzero duration |

Sources are the [Figure 2 legend](ieee_base_paper.pdf#page=3), [Figures 3–4](ieee_base_paper.pdf#page=8), [Figures 5–9](ieee_base_paper.pdf#page=9) and [guard-interval discussion](ieee_base_paper.pdf#page=10). Figure 8's exact continuous-to-binary arrival conversion and the guard-time rounding procedure require explicit assumptions in the replication.

## Solver verification

For two owners in one region let x be net slots received by A from B. Opposite transfers cancel in the objective and budgets. Enumerate −T ≤ x ≤ T on the chosen grid. Retain untransferred slots locally. With opening directional debts dA and dB, maximize

```text
best_A(T + x) + best_B(T − x) − (dA − dB) x
```

Regions separate at fixed opening debts. Update the sharing queues only after summing the chosen x values. At equal scores prefer the smallest absolute net transfer. Equations 3–5 allow the recipient to leave slots unused. This prototype counts assigned ownership transfers, including any idle portion. Later credit settlement requires verified use.

- **Dynamic program.** For each client and budget, try every affordable grid quantity and add its reward to the best value for preceding clients at the remaining budget. Backtrack the winning assignments. For N active clients and G grid units per region, time is O(NG²).
- **Marginal gains.** Compute each client's increments including threshold rewards. If every sequence is nonincreasing, merge the largest currently available increments with a heap. Otherwise use the dynamic program for that group. Smaller grid steps can introduce a threshold jump and remove the speed advantage. This is an exact grid optimization, distinct from the approximation in Figure 7.
- **Independent check.** With T = 2, three active clients at A and one at B, equal channels, zero debts and V = 1, strict concavity makes one slot per client optimal even for continuous allocations. B supplies one slot to A. The analytical value 4 ln(5.1 / 0.4) / 0.8 evaluates to 12.727656358022173. The dynamic program matches that value exactly in Python. The marginal solver returns 12.727656358022172, an absolute error of 1.78 × 10⁻¹⁵. Both have zero maximum budget violation. A second test enumerates both directional transfers and all client quantities with nonzero debts and a two-slot success threshold.

## Measured pilot

Run from the repository root on Linux using the Python standard library.

```bash
PYTHONPATH=src python3 -B -m unittest discover -s tests -v
PYTHONPATH=src python3 -B -m bandwidth_sharing.feasibility
PYTHONPATH=src python3 -B -m bandwidth_sharing.feasibility --subdivisions 2
PYTHONPATH=src python3 -B -m bandwidth_sharing.feasibility --weight 10
PYTHONPATH=src python3 -B -m bandwidth_sharing.feasibility --weight 100
PYTHONPATH=src python3 -B -m bandwidth_sharing.feasibility --capacity 10000000
```

Python 3.12.3, Linux 6.6.87.2 WSL2 x86-64, glibc 2.39. Both solvers are implemented in this repository. Seed 16, β = 0.15, s = 1, 100 periods, 5,955 arrivals. Each solver sees the same opening state. The dynamic program drives subsequent debts. The objective comparison tolerance is 10⁻⁹ absolute and the integer budget tolerance is zero. No timeout limit was imposed. All 400 regional solves in the default pilot completed, with zero capacity violations, zero timeouts and maximum objective difference 9.10 × 10⁻¹³ (rounded up). Peak process RSS was 14.38 MiB.

| Default pilot | Median ms per two-region period | p95 ms | Projected seconds per 10,000 periods |
| --- | ---: | ---: | ---: |
| Dynamic program | 3.400 | 4.064 | 34.43 |
| Marginal gains with fallback | 0.402 | 0.527 | 4.17 |

| Change from default | Successful arrivals out of 5,955 | Mean slots transferred per region per period |
| --- | ---: | ---: |
| Whole slots, V = 1, c = 10 | 3,260 | 19.305 |
| Half slots | 3,260 | 19.3125 |
| V = 10 | 4,624 | 15.02 |
| V = 100 | 5,955 | 13.58 |
| Literal c = 10⁷ | 4,530 | 15.31 |

The half-slot pilot projected 116.87 seconds for the dynamic program and 115.26 seconds for the marginal solver with fallback. The sensitivity to V warrants a longer sweep with per-client delivery checks. These aggregate pilot counts cannot establish the long-run 95% client requirement.

For preliminary budgeting, charge every run the same solver cost as the two-region pilot and scale Figure 9 by five. The matrix above totals 613 two-region equivalents per seed including one extra guard duration. That implies approximately 43 minutes for the fast path or 5.9 hours for the dynamic program per seed. Local controls, heterogeneous clients, the Figure 7 approximation, lower loads and fallback frequency can change these estimates. The timings cover allocation only and exclude trace generation, debt updates, persistence and plotting. Benchmark those paths before scheduling a full sweep.
