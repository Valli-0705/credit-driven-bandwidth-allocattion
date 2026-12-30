# Project Implementation Plan

## Credit-Based Incentive Mechanism for QoE-Aware Inter-Operator Bandwidth Sharing

**Proposed extension — Redeemable bandwidth credits for voluntary inter-operator sharing**

[Project proposal](README.md) · [IEEE base paper](documents/ieee_base_paper.pdf) · [Architecture](#4-system-architecture) · [Evaluation](#11-phase-9--experimental-evaluation) · [Timeline](#13-implementation-timeline)

**Status — Phase 2 in progress.** See the [model specification and solver benchmark](documents/FYP-16.md) and [workload replay instructions](README.md#generate-and-replay-a-wireless-workload). The proposed schedule assumes 16 weeks of part-time work. The solver benchmark and the availability of simulation details will determine the final experiment budget.

The panel requires the project to retain the base paper's research scope and extend it. We will reproduce the published wireless model and experiments, then test whether operators gain a practical reason to lend when a contribution can purchase future service from another operator.

---

# 1. Project overview

George and Joseph study a network in which operators serve real-time video clients across several regions. The controller chooses both the number of slots operators exchange and the number each client receives. The original policy tracks two obligations over time. Clients need enough timely deliveries at acceptable quality, and pairs of operators must keep their exchanges within a long-term imbalance bound.

Our extension introduces a common virtual currency. A simulated operator can decline a proposal, earn credits for slots it supplies and later spend its balance with a participating operator in a region where it needs service.

### Core deliverables

- A reproducible, discrete-time wireless simulator with multiple operators, regions and clients.
- A no-sharing baseline, the published joint optimizer and the authors' lower-complexity variant.
- A replication report covering Figures 2–9 and the guard-interval experiment.
- A voluntary sharing model with explicit donor decisions and safeguards for video clients.
- A credit ledger with reservations, settlement, replay protection and balance reconciliation.
- Controlled comparisons of pairwise reciprocity, paid sharing and multilateral redemption.
- A dashboard for inspecting saved runs, a final report and panel demonstrations.

---

# 2. Implementation scope

| Feature | IEEE base paper | Our implementation |
| --- | --- | --- |
| Wireless downlink | Multiple operators and regions | Same configurable model, plus three-party redemption scenarios |
| Packet arrivals | Period-based arrivals with deadlines | Seeded arrivals replayed across policies |
| Channel capacity | Client-specific bits delivered per slot | Preserve channel differences and published sweeps |
| Client utility | Modeled perceived video quality | Same quality function for every comparable policy |
| Client protection | Timely delivery constraint and quality debt | Retain both and evaluate local donor service before lending |
| Sharing | Joint decision for all operators | Reproduce it, then model voluntary offers and refusals |
| Reciprocity | Pairwise imbalance bound across regions | Retain in the hybrid and replace with common settlement in a separate variant |
| Economic incentives | Future direction in Section VI | Fixed-price virtual payments, followed by optional price sensitivity studies |
| Validation | Analysis and simulations | Compare published curves, validate small instances and run matched experiments |
| Theory | Near-optimality under stated assumptions | Check feasibility and measure the extensions empirically |

The base policy remains independently runnable. A run configuration will identify the exact policy, solver, parameter set and traffic trace. The proposed credit rules change the feasible decisions, so the paper's optimality theorem applies to its original formulation.

---

# 3. Technology stack

| Technology | Purpose |
| --- | --- |
| Python | Simulation clock, policies, scenario runner and command-line interface |
| NumPy | Independent random streams, channel arrays and numerical checks |
| SciPy | Analytical checks, numerical calculations and paired statistics |
| CVXPY and compatible solvers | Prototype the convex approximation and benchmark suitable mixed-integer formulations |
| Small exhaustive or analytical reference solver | Check optimal allocations on tiny instances under the selected slot convention |
| SQLite | Atomic credit settlement, unique transaction records and run metadata |
| pandas and CSV or Parquet | Process experiment summaries and selected period traces |
| Matplotlib | Recreate published figures and export new comparisons |
| pytest | Model, solver, accounting and replay checks |
| FastAPI, React and Chart.js | Browse completed runs and inspect decisions during the demonstration |

### Hardware requirements

Start on a development laptop with a CPU-based solver. Measure peak memory and elapsed time for a short run before scheduling larger experiments. Estimate the batch cost from the number of policy, parameter and seed combinations. Parallelize independent runs only after checking memory and solver licensing limits.

The critical dependency is a solver capable of handling the original quality threshold and logarithmic objective. Check the selected solver's supported constraints, numerical tolerances and licensing in Week 1. Keep a separate run label for every approximation.

---

# 4. System architecture

![Wireless simulator, regional timeslot and credit exchanges, allocation policies and experiment monitoring](documents/architecture.png)

[4K PNG](documents/architecture.png) · [Editable SVG](documents/architecture.svg)

The diagram shows a two-region example. B earns eight credits by supplying A in Region 1. In the next period, B spends six credits with C in Region 2. Credits carry across regions while each wireless timeslot stays in its original region.

<details>
<summary>View the simulation flow, including the no-sharing baseline</summary>

```mermaid
flowchart TD
    C["Scenario, seed and policy"] --> G["Generate or load trace"]
    G --> S["Current arrivals, channels and regional budgets"]
    S --> O["Local service and eligible requests"]
    O --> P{"Policy"}
    P --> A["No sharing or IEEE optimization"]
    P --> V["Voluntary participation and donor checks"]
    V --> B["Budget checks for paid variants"]
    B --> J["Constrained joint allocation"]
    J --> X["Verify capacity, deadlines and delivered slots"]
    A --> X
    X --> D["Update quality and applicable sharing debts"]
    X -->|Paid runs| L[("Settle verified transfers")]
    L -->|Next opening balances| B
    D -->|Next period| S
    D --> M["Metrics, run traces and comparisons"]
    L --> M
    M --> H["Dashboard and report"]
```

</details>

| Module | Responsibility |
| --- | --- |
| 1. Scenario runner | Validate parameters, seed generators and control the simulation clock |
| 2. Wireless model | Define operators, regions, client membership, channel capacity and slot ownership |
| 3. Traffic generator | Produce immutable arrival and channel traces |
| 4. Quality evaluator | Calculate per-client quality, timely deliveries and debts |
| 5. Reference policies | Solve local-only, original joint and approximate allocation problems |
| 6. Participation policy | Identify donors, estimate costs and record reasons for acceptance or refusal |
| 7. Credit manager | Reserve funds, validate payments and reconcile balances |
| 8. Experiment runner | Run policies on matched traces and collect estimates with uncertainty |
| 9. Dashboard | Replay decisions and display policy comparisons using saved results |

Each run owns its queues, balances, reservations and ledger. The trace generator supplies only external events. Sharing decisions and service outcomes evolve independently within each run.

---

# 5. Proposed project folder structure

The following tree describes the planned implementation. The approval documents and source PDFs are the starting materials.

```text
dynamic-bandwidth-allocation/
├── README.md
├── IMPLEMENTATION_PLAN.md
├── documents/
│   ├── architecture.svg
│   ├── architecture.png
│   ├── ieee_base_paper.pdf
│   └── dynamic_bandwidth_allocation_project.pdf
├── pyproject.toml
├── configs/
│   ├── replication/
│   ├── credit_experiments/
│   └── demonstrations/
├── src/
│   └── bandwidth_sharing/
│       ├── simulation/
│       │   ├── engine.py
│       │   ├── network.py
│       │   ├── arrivals.py
│       │   └── channels.py
│       ├── model/
│       │   ├── quality.py
│       │   ├── debts.py
│       │   └── constraints.py
│       ├── policies/
│       │   ├── local.py
│       │   ├── joint.py
│       │   ├── approximation.py
│       │   └── voluntary.py
│       ├── incentives/
│       │   ├── offers.py
│       │   ├── pricing.py
│       │   └── ledger.py
│       ├── experiments/
│       │   ├── runner.py
│       │   ├── metrics.py
│       │   └── analysis.py
│       └── cli.py
├── tests/
│   ├── fixtures/
│   ├── test_model.py
│   ├── test_policies.py
│   ├── test_ledger.py
│   └── test_replay.py
├── dashboard/
│   ├── api/
│   └── frontend/
└── results/
    ├── manifests/
    ├── traces/
    ├── tables/
    └── figures/
```

Save a compact manifest for each run. It should identify the code revision, scenario, trace checksum, seed, software versions, solver settings, completion status and output paths. Retain detailed logs for demonstrations and failed checks. Aggregate the larger sweeps to control storage.

---

# 6. Detailed implementation phases

## Phase 1 — Model specification and solver feasibility

**Estimated duration — Week 1**

### Objective

Translate the paper into a specification precise enough for two independent implementations to agree on a small example.

### 6.1 Map the mathematical model

| Paper reference | Implementation responsibility |
| --- | --- |
| Section III and Table 1 | Define indices, units, time periods, arrivals and channel capacity |
| Equation 1 | Measure each client's timely deliveries against its target |
| Equation 2 | Bound long-term net sharing for each operator pair across all regions |
| Equations 3–5 | Enforce nonnegative transfers and per-region ownership limits |
| Equation 6 | Aggregate modeled video quality over clients and time |
| Equations 7–8 | Choose the joint allocation for the current period |
| Equations 9–10 | Update quality debt and directional sharing debt |
| Equations 11–12 | Evaluate video quality and marginal quality |
| Table 2 and Section V | Configure the replication scenarios |

### 6.2 Resolve assumptions before large runs

- Transcribe Table 2 and the legends of Figures 3–9 from the PDF. Record the source of each value.
- Verify the mapping of clients to operator-region groups, arrival-rate scaling, channel units, quality normalization and the weight V.
- Confirm whether each experiment permits fractional resource allocations. Use the same convention in the solver, checks and plots.
- Define treatment of an absent packet, a present packet receiving zero service, and a quality value exactly at the threshold.
- Record any unresolved detail, the chosen interpretation and a sensitivity run that could expose its effect. Consult the authors' companion work where Section V points to it.

### 6.3 Benchmark the optimization

Build a one-region case with two operators and a few clients. Compare a candidate solver's answer with an independently checked optimum. Repeat at the main configuration for a short trace. Record solve times, feasible solutions, numerical gaps and timeouts.

### Phase completion criteria

- Each formula and simulation parameter has a source or an explicit assumption.
- At least one small original-policy instance has a verified solution.
- The team can estimate the cost of reproducing each figure and identify solver risks early.

---

## Phase 2 — Network model and repeatable workloads

**Estimated duration — Weeks 2–3**

### Objective

Generate the same sequence of network conditions for every policy while keeping all decisions independent.

### 6.4 Build the simulation state

Each operator owns T slots in each region per period. A client belongs to one operator and region. A transfer changes which operator may use a slot in that region. Regions can balance obligations over time, while transmission opportunities remain local.

| Parameter | Starting replication setting |
| --- | --- |
| Operators and regions | Two operators and two regions for the main case |
| Client population | 30 per operator per region, 120 total in the main case (Table 2) |
| Period length | 20 timeslots |
| Main run length | 10,000 periods |
| Target timely delivery fraction | 0.95 |
| Minimum acceptable quality | 0.3 |
| Pairwise sharing bound | 0.001 |
| Default quality scaling factor | 0.8 |
| Arrival distribution | Independent Bernoulli arrivals in the main experiment |
| Extensions within the paper | Correlated traffic, delayed observations and up to ten regions |

Use separate configurations for figures that override these defaults. Keep the paper's channel and quality units consistent throughout the calculations.

### 6.5 Generate arrivals and channel conditions

1. Assign an independent random stream to each source of external variation.
2. Generate one arrival indicator per client per period for the primary workload.
3. Mirror high and low arrival rates across regions as in the published imbalance study.
4. Save the realized arrivals and channel capacities. For delayed decisions, supply only observations available at that point.
5. Verify empirical arrival rates, correlation and the location of demand peaks before running the optimizer.

### Phase completion criteria

Replaying a stored trace reproduces the same arrivals and channel states. Operators cannot move a slot between regions or carry an unused slot into a future period. Tests cover no arrivals, one active client and simultaneous overload.

---

## Phase 3 — Video service and the no-sharing baseline

**Estimated duration — Weeks 3–4**

### 6.6 Implement quality and timely delivery

Implement Equation 11 directly from the PDF. Compare results at selected slot counts with hand calculations. Compare Equation 12 with numerical changes in Equation 11, recording any discrepancy in units or scaling.

A successful packet requires an arrival, service by the end of the period and quality at or above the threshold. Discard expired packets. Count all arrivals in the denominator of the timely delivery rate, including failed deliveries.

### 6.7 Implement quality debt

Initialize each client's debt to zero. For an active client with target q, use the following update.

```text
next quality debt = max(0, current quality debt + q − timely success)
```

An inactive client's debt stays at its previous value. With q = 0.95 and starting debt zero, a miss produces 0.95. The next successful arrival reduces that debt to 0.90. This example checks the sign and timing of the update.

### 6.8 Implement local allocation

Use the same client objective and channel model as the joint policy. Constrain transfers between distinct operators to zero. Solve independently within the available operator-region budgets. This also provides the local reference against which the donor evaluates a proposed loan.

### Phase completion criteria

Every packet has one final outcome. No inactive client receives slots. A run with all transfers disabled agrees with the local baseline in objective value under identical solver settings.

---

## Phase 4 — Original IEEE joint allocation policy

**Estimated duration — Weeks 4–7**

### 6.9 Model ownership and allocation

Represent the slots supplied by operator i to operator j in region r as S[i,j,r]. The diagonal represents slots kept for local service. Each client's allocation is measured in the same slot units.

- Each entry is nonnegative.
- The sum supplied by an owner in a region cannot exceed T.
- The sum allocated to an operator's clients in a region cannot exceed what it retains and receives there.
- A slot assigned to another operator cannot also serve its original owner.
- Unused capacity is permitted. Record it independently from actual delivered service.

### 6.10 Implement the original objective

At each period, solve Equations 7–8 using the current arrivals and opening debts. The objective rewards timely successes weighted by quality debt, adds V times the sum of client quality and accounts for directional sharing debt.

Represent the minimum-quality success indicator explicitly in the original formulation. For small integer-slot instances, precompute quality and success for every feasible client allocation and compare with enumeration. For continuous resources, test a compatible formulation with threshold indicators and the exact quality function. Confirm that the chosen representation preserves the source model.

### 6.11 Update pairwise sharing debt

For an ordered pair i, j, use the paper's convention for the debt owed by i to j. Sum transfers across regions before updating the queue.

```text
net received by i = slots received from j − slots supplied to j
next sharing debt = max(0, current sharing debt + net received by i − allowed imbalance)
```

For example, if A receives eight slots from B in one region and returns eight in another during the same period, their net exchange is zero. A one-way loan increases the receiving side's debt. Apply each update once, after solving.

### 6.12 Implement the authors' lower-complexity policy

Reproduce the Figure 7 approximation using the capped ratio of achieved quality to minimum quality in the decision objective. Evaluate actual timely delivery using the original threshold. Document how the paper handles the queue update and test any ambiguous interpretation separately.

Store the solver outcome, objective, residuals and runtime for both variants. A timeout or failed solution must be visible in the run summary. Any fallback receives its own policy label.

### Phase completion criteria

- Small cases agree with an independent reference within documented tolerances.
- Ownership limits, queue directions and threshold boundaries pass deterministic checks.
- Exact and approximate runs can be reproduced separately on the same traces.
- The report identifies the conditions of the original theorem and the assumptions changed by subsequent policies.

---

## Phase 5 — Reproduce the published experiments

**Estimated duration — Weeks 8–9**

### 6.13 Replication matrix

| Target | Parameter varied | Output to compare |
| --- | --- | --- |
| Figure 2 | Customer deadline in the analytical queue model | Relative gain in successful service from pooling |
| Figure 3a–c | Arrival imbalance and offered load | Percentage QoE gain, shared slots and marginal quality |
| Figure 4 | Capacity of one client group | Sensitivity of QoE gain to heterogeneous channels |
| Figure 5 | Quality scaling factors across clients | QoE gain with different video characteristics |
| Figure 6 | Channel imbalance between operators | Gain as operator channel conditions diverge |
| Figure 7 | Original versus approximate optimization | Published performance curves and measured runtime |
| Figure 8 | Correlated arrivals and information delays | Gains with one-period and five-period delays |
| Figure 9 | Ten regions with different traffic mixes | Per-region improvement and computation time |
| Section V-B | Guard intervals up to the reported 71 microseconds | Change in gain as usable transmission time decreases |

### 6.14 Verify the results

Start with Figure 3. Check the no-sharing denominator, channel units, number of active clients, scaling of arrival rates and averaging conventions before expanding the sweep. For Figure 2, handle limiting cases where the analytical expression gives an indeterminate ratio.

For each figure, keep the paper's axes, units and legends. Save the simulated series and any manually extracted reference points separately. Document reading uncertainty for values estimated from a plot. Compare numerical differences, confidence intervals and direction of trends.

### Phase completion criteria

Each figure and the guard-interval study has a configuration, a run record, a generated result and a comparison with the publication. Classify outcomes as reproduced within a stated tolerance, trend agreement only, unresolved discrepancy or blocked by missing information. A figure with missing inputs remains an open replication item.

The first academic milestone is a review of the original model and these comparisons before interpreting any credit results.

---

# 7. Phase 6 — Monetary credit mechanism

**Estimated duration — Week 10**

## 7.1 Define the unit of exchange

Start with a single virtual currency, the bandwidth credit (BC). A verified timeslot is the sale unit. If an agreement covers several periods, settle the slots actually supplied in each period. Each slot already represents transmission time, so charging for its duration again would overstate the price.

| Parameter | Pilot rule | Purpose |
| --- | --- | --- |
| Opening balance | 100 BC per operator | Allow borrowing before the first contribution |
| Price | 1 BC per verified slot | Make the first exchanges easy to audit |
| Credit floor | 0 BC | Prevent overdrafts |
| Availability of earnings | Next scheduling period | Prevent circular spending within the same decision |
| Redemption | Participating donors with safe surplus in the requested region | Support multilateral exchange |
| Expiration and fees | None during a run | Preserve total balances for reconciliation |

Each slot can deliver a different number of bits depending on the client channel. Record both slots and delivered quality. Equal prices per slot may produce different service value across operators.

## 7.2 Reserve, verify and settle

Let C be an operator's opening balance, P the price, L the verified slots lent and B the verified slots borrowed during a period. At a common fixed price the update is

```text
available funds = opening balance − outstanding purchase reservations
payment         = price × verified slots
closing balance = opening balance + P × L − P × B
```

For multiple prices, sum transaction amounts individually. Represent credit values in fixed subunits and specify the settlement precision for fractional allocations. Use the same settled amount for both sides of a transaction.

1. Check that the requested slots, region, identities, price and remaining balance are valid.
2. Reserve the maximum cost of accepted purchases against the operator's shared balance across all regions.
3. Allocate service, identify the source of each delivered slot and verify borrower use. Charge only the verified transfer.
4. Debit the borrower, credit the donor and mark the transfer settled in one database transaction.
5. Release excess reservations and reconcile the period. Make the closing balances available at the next decision.

## 7.3 Ledger and recovery

| Record | Required fields |
| --- | --- |
| Run | Run ID, policy, scenario, seed, initial balances and price rules |
| Offer | Period, region, donor, requester, proposed quantity, quoted price and decision |
| Reservation | Unique offer ID, amount held, amount released and state |
| Settlement | Unique transfer ID, delivered quantity, price, amount and both operator IDs |
| Period checkpoint | Last committed period, closing balances, debt state and trace position |

Use a unique run and transfer key. Reject conflicting retries. Replaying a completed transfer must return the recorded result. Commit the period checkpoint and its accounting changes together so a restart can resume from the last completed period. Roll back a failed period before retrying it.

## 7.4 Worked settlement example

| Event | A | B | C | Total |
| --- | ---:| ---:| ---:| ---:|
| Opening credits | 100 | 100 | 100 | 300 |
| A pays B for eight slots | 92 | 108 | 100 | 300 |
| B pays C for six slots next period | 92 | 102 | 106 | 300 |

Repeat with opening balances of 100, 0 and 100. After the two transfers, balances must be 92, 2 and 106. In a paired run where the first sale never occurs, B cannot afford six slots from C. This checks whether past contribution enables future service.

### Phase completion criteria

Every settled transfer has one debit and one matching credit. No balance becomes negative. The opening and closing system totals agree. Repeated requests, partial delivery, cancellation and recovery from an interrupted settlement pass their tests.

---

# 8. Phase 7 — Voluntary cooperation and multilateral redemption

**Estimated duration — Weeks 11–12**

## 8.1 Determine which offers are feasible

Calculate each operator's local service using its own slots. A borrower requests additional slots that could bring an active packet to the quality threshold or improve its quality. A candidate donor must operate in the same region.

For the first donor safeguard, preserve the success of each donor packet that would have met its deadline and quality target under local service. A loan may reduce excess quality above the threshold. Record that cost. Check combined offers again after optimization because two individually safe loans can conflict.

This safeguard is a proposed per-period rule. The paper measures long-term delivery. Track both outcomes, including clients who missed their target even under local service.

## 8.2 Model the donor's decision

Estimate the donor's local quality loss by comparing the local optimum with the best allocation after releasing the requested slots. Use the same quality scale for all terms. A proposed pilot decision is

```text
accept if the service safeguard holds and
expected reciprocal benefit + expected credit value
    ≥ local quality loss + participation cost
```

- **Expected reciprocal benefit.** Estimate the future service value of a bilateral favor from past exchanges with that partner. Use the same estimator in both voluntary pairwise variants.
- **Expected credit value.** Estimate the future value of the offered payment using the donor's previous shortage frequency and observed quality gain per affordable slot. Set this term to zero in the unpaid control.
- **Participation cost.** Use a declared simulated cost per accepted offer. Sweep low, medium and high costs, including zero. All valuations must use current or earlier observations.
- **Cold start.** Specify initial estimates from pilot data and freeze them for the matched evaluation. Include a zero-value control and a run with no usable redemption opportunities.

Record the terms and the final decision for each offer. A positive payment can make acceptance easier by construction. To evaluate actual benefit, follow the earned credits through later purchases and measure realized donor service, unused balances and total quality. Conclusions about willingness apply to the simulated behavior assumptions.

## 8.3 Compare reciprocity rules

| Variant | Pairwise sharing debt | Credit rule |
| --- | --- | --- |
| Voluntary reciprocal sharing | Active | Unpaid exchanges |
| Hybrid | Active | Common credits alongside the original obligation |
| Pair-restricted credits | Replaced | A donor can redeem earnings only with the operator it helped |
| Multilateral credits | Replaced | A donor can spend earnings with any eligible participating operator |

For the two ledger-only variants, the reciprocal benefit term for bilateral favors is zero. Use identical total opening purchasing power, price, donor safeguards and valuation rules. In the restricted control, tag earned credits with the paying partner. Apply the same initial unrestricted allowance in both runs and spend eligible earned credits first. Report which payments used initial funds.

The hybrid can charge a borrower and still impose a future obligation to return slots. Measure how often this restricts trades. Removing the pairwise constraint in the multilateral policy changes the optimization problem. Report directional imbalances even when they are no longer constrained.

## 8.4 Select between competing requests

Use candidate offers to constrain the joint allocation. Among feasible accepted offers, choose an allocation maximizing the applicable quality and debt objective. Cap purchases by available funds. Use verified donor acceptance for the selected quantity. Break equal objective values by lower transferred volume, then a reproducible rotating operator order. Log rejected alternatives for small demonstrations.

### Phase completion criteria

The controller can decline an unsafe transfer even if a borrower has ample funds. A donor can spend earnings with a third operator under the common currency rule. The restricted policy blocks the same use of partner-specific earnings. All variants expose explicit reasons for refusals.

---

# 9. Complete scheduling-period flow

```mermaid
flowchart TD
    A["Read arrivals, channel state and opening debts"] --> B["Compute local service"]
    B --> C{"Policy for this run"}
    C -->|No sharing| D["Keep local allocation"]
    C -->|IEEE reference| E["Solve joint policy"]
    C -->|Voluntary| F["Generate eligible requests"]
    F --> G["Check donor consent and service safeguards"]
    G --> H{"Paid policy?"}
    H -->|Yes| I["Check funds and reserve affordable offers"]
    H -->|No| J["Solve voluntary allocation"]
    I --> J
    J --> K["Verify combined loans and local service"]
    K -->|Conflict| M["Release affected holds and exclude infeasible offers"]
    M --> J
    K -->|Feasible| N["Verify delivered service"]
    D --> N
    E --> N
    N --> O["Settle paid transfers and release holds"]
    O --> P["Update applicable debts and commit metrics"]
    P --> Q["Advance to next period"]
```

Each retry must remove at least one infeasible candidate or combination and respect any remaining holds. If no feasible voluntary offer remains, serve clients locally. Record a solver failure separately from an ordinary refusal. A payment can occur only after successful service verification.

### One-period audit

For a selected period, show arrivals, ownership, requested transfers, local outcomes, accepted offers, actual client allocations, payment amounts and closing debts. The sum of transferred and retained resources for each owner must fit its budget. The net financial change across the participating operators must be zero.

---

# 10. Phase 8 — Performance monitoring and dashboard

**Estimated duration — Instrumentation during Weeks 10–12, presentation during Weeks 15–16**

Use saved runs for the demonstration. The dashboard reads stored results so inspecting a chart cannot change an experiment.

## Dashboard page 1 — Simulation configuration

Show the policy, seed, duration, operator and region counts, channel settings, quality targets, starting balances and selected price. Display the run status and active solver.

## Dashboard page 2 — Network visualization

Select a region and period. Show owned, lent, borrowed, used and idle slots. Draw transfers in the direction of resource flow. Label payments separately so the opposite direction is clear.

## Dashboard page 3 — Client and operator inspection

Display an individual client's arrival, allocation, quality, threshold outcome and debt history. Show the donor's local reference alongside its realized service after sharing.

## Dashboard page 4 — Credit ledger

Filter offers by operator, region, period and decision. Show the price, reserved amount, delivered quantity, final debit and credit, and rejection reason. Reconcile opening and closing totals.

## Dashboard page 5 — Algorithm comparison

Show the paper's reference curves and simulated curves using the same axes. For voluntary policies, display paired differences in participation, timely delivery, QoE and fairness. Include confidence intervals and sample counts.

## Dashboard page 6 — Experiment history

Allow reviewers to retrieve the run manifest, parameter file, trace checksum, summary table and plot. Flag incomplete results and assumptions that affect comparability.

### Phase completion criteria

A reviewer can follow a transfer from request to settlement and trace each plotted result to its scenario and policy. Larger runs use summaries with a few detailed periods for inspection.

---

# 11. Phase 9 — Experimental evaluation

**Estimated duration — Weeks 13–14, following the replication runs in Weeks 8–9**

## 11.1 Algorithms and variants

| ID | Policy | Purpose |
| --- | --- | --- |
| A | Local service only | Reference for the paper's percentage gain |
| B | Original IEEE joint policy | Cooperative benchmark |
| B1 | Published lower-complexity approximation | Figure 7 and computational comparison |
| C | Voluntary sharing with pairwise reciprocity | Unpaid participation control |
| D | Hybrid with voluntary participation and credits | Estimate the effect of adding payment under the same reciprocity rule |
| E | Multilateral credit settlement | Study common purchasing power across operators |
| E1 | Pair-restricted credit settlement | Isolate the value of third-party redemption |
| F | Optional variable price | Study sensitivity after validation of fixed-price runs |

Compare B against A for replication, D against C for compensation and E against E1 for redemption flexibility. Compare E against B to quantify the overall service trade-off. Changes between B and E include consent and accounting, so that comparison alone cannot establish the effect of payment.

## 11.2 Network configurations

| Configuration | Purpose |
| --- | --- |
| Two operators, two regions | Published core experiments and reciprocal traffic |
| Two operators, ten regions | Reproduce the scalability study |
| Three operators, one region | Hand-check a sequence of payments and redemptions |
| Three operators, multiple regions | Verify cross-region budgets and rotating demand |
| Five and ten operators | Stress-test transaction volume and runtime, subject to measured solver cost |

## 11.3 Experimental scenarios

| Scenario | Controlled change | Observation |
| --- | --- | --- |
| Matched demand | Similar arrivals at every operator | Cost of running the mechanism when exchange has little value |
| Mirrored imbalance | One operator is busy where another is idle | Benefit of ordinary bilateral exchange |
| Rotating shortage | Shift demand from A to B while C has surplus | Value of spending earlier earnings with C |
| Persistent borrower | Keep one operator overloaded across periods | Credit exhaustion and effects on its video clients |
| Unequal starting balances | Redistribute a fixed total credit supply | Sensitivity of service to initial wealth |
| Reluctant donors | Vary participation cost and expected future value | Conditions under which credits change decisions |
| Severe overload | Remove all safe surplus | Rejections caused by physical shortage |
| Cross-region competition | Send simultaneous requests against one balance | Budget enforcement and distribution of accepted offers |
| Limited redemption | Reduce future opportunities to spend earned credits | Accumulation, reduced purchasing value and realized donor benefit |

Start with one factor at a time. Include a small set of combined stress cases after the principal comparisons. Treat additional model variants as exploratory.

## 11.4 Performance metrics

### Video quality and timely delivery

Use the time average of the sum of modeled client quality from Equation 6. For the replication plots, calculate the percentage gain against the matching no-sharing result.

```text
QoE gain (%) = 100 × (sharing QoE − local QoE) / local QoE
timely delivery fraction = successful arrivals / total arrivals
```

When the reference QoE is zero, report the absolute difference and mark the percentage undefined. Report per-client delivery fractions for clients with arrivals, the share below target and the distribution by operator.

### Participation and eligibility

Count unique requests once per period before consent or balance checks. Define an eligible request by borrower need and locally safe supply in that region. Report accepted requests divided by eligible requests, fulfilled slots divided by requested eligible slots and the number of eligible opportunities. Record partial fulfillment separately.

Run a second comparison on a frozen set of candidate offers and local states to isolate immediate donor decisions. In complete simulations, balances and debts can change later opportunities.

### Service utilization and economic outcomes

| Metric | Calculation |
| --- | --- |
| Slot utilization | Client-service slots divided by total owned slots across regions and periods |
| Sharing volume | Verified cross-operator slots used by borrowers |
| Credit exhaustion | Otherwise feasible requests blocked by insufficient funds, with partial denials reported separately |
| Redemption | Earned credits spent divided by earned credits, tracking initial allowances separately |
| Donor outcome | Paired change in donor quality and timely delivery during lending and later redemption periods |
| Fairness | Jain's index over per-operator timely delivery fractions, plus the lowest fraction and each operator's target shortfall |
| Ledger integrity | Sum of closing balances minus total opening balances, expected to equal zero |
| Runtime | Median and 95th-percentile solve time, total wall time, memory and transaction count |

For a ratio with no eligible observations, show the denominator and mark the result unavailable. Jain's index for n observed service fractions is the square of their sum divided by n times the sum of their squares. Report all-zero service separately. Equal service at a poor level can still produce a high fairness score.

## 11.5 Fair comparison methodology

1. Freeze workload generation, solver settings, price, initial credit supply and consent parameters before final evaluation.
2. Reuse the same client populations, seeds, channel states, deadlines and traffic traces across policies. Start each run from fresh policy state.
3. Start with five pilot seeds. Target at least ten independent evaluation seeds for principal comparisons, adjusting sample size using observed variability and runtime.
4. Compute each difference within a matched seed. Report means and 95% confidence intervals across independent seed pairs. Keep time-correlated periods together.
5. Predefine an acceptable donor-service degradation margin for the incentive experiment. Report both the measured difference and uncertainty against that margin.
6. Include failed solves, unresolved replication differences, unsuccessful trades and cases where credit rules reduce service.

Support for the participation hypothesis requires an increase in acceptance under the stated voluntary model together with acceptable donor outcomes. The simulation describes the behavior of modeled operators. Evidence about commercial operators would require separate observations.

---

# 12. Testing strategy

| Test case | Expected result |
| --- | --- |
| No packet arrives | No allocation to that client, no new quality debt |
| Arrival meets the threshold exactly | Successful delivery if served on time |
| Packet misses the deadline | Failure recorded once and packet expires |
| Successful packet follows a miss | Quality debt falls according to Equation 9 |
| Equal opposite loans in two regions | Pairwise net transfer is zero |
| One-way transfer | Receiver's directional sharing debt updates according to Equation 10 |
| Transfers disabled | Objective agrees with local allocation |
| Tiny solvable instance | Solver matches independently checked objective and constraints |
| Approximation gives partial quality credit | Actual success metric still uses the hard threshold |
| Two offers draw on the same slots | Final allocation respects the owner's regional capacity |
| Donor would lose a protected success | Offer rejected with a recorded reason |
| Borrower cannot afford the entire offer | Reduce to an accepted affordable quantity or reject and release holds |
| Two regions use one account | Combined reservations cannot overdraw the account |
| Only part of a reservation is delivered | Settle verified quantity and release the remainder |
| Duplicate settlement or crash during payment | Replay produces one complete payment with balanced accounts |
| B earns from A and spends with C | Common credits permit redemption when C consents and has spare slots |
| Same transaction with partner-restricted earnings | A-specific earnings cannot purchase service from C |
| All operators lack spare capacity | No transfer or charge |
| Same trace and configuration | Reproducible input, deterministic tie handling and comparable numerical results |

Run these checks before expanding the experiment matrix. Save the smallest failing scenario and its run manifest when a check fails.

---

# 13. Implementation timeline

| Week | Activities | Expected deliverable |
| --- | --- | --- |
| 1 | Review related work, verify parameters and benchmark solvers | Equation map, assumption log and feasibility measurements |
| 2 | Build wireless model and trace generator | Reproducible operators, clients and arrivals |
| 3 | Implement quality, deadlines and local service | Checked client-level outcomes |
| 4 | Validate baseline and define joint decision variables | Hand-verified allocation cases |
| 5–6 | Implement original joint optimization and debt updates | Runnable IEEE reference policy |
| 7 | Implement and benchmark the Figure 7 approximation | Side-by-side accuracy and runtime report |
| 8–9 | Run Figures 2–9 and guard-interval scenarios | Replication results and discrepancy log |
| 10 | Build the account and settlement system | Verified credit lifecycle |
| 11 | Add voluntary decisions and donor protection | Accepted and rejected offer traces |
| 12 | Integrate the hybrid, restricted and multilateral policies | Working three-operator exchange |
| 13 | Run matched policy comparisons | Per-seed outputs and initial graphs |
| 14 | Evaluate sensitivity, fairness, uncertainty and runtime | Final tables and trade-off analysis |
| 15 | Build dashboard views over recorded experiments | Rehearsed demonstration |
| 16 | Review reproducibility, report and presentation | Final project submission |

### Suggested academic review milestones

| Review | Demonstration |
| --- | --- |
| Zeroth review | Research question, paper scope, prior incentive work and proposed experiments |
| First review | Original simulator, allocation trace, published figure comparisons and limitations |
| Second review | Voluntary cooperation, settlement, third-party redemption and rejected transactions |
| Final review | Full comparisons, confidence intervals, dashboard and reproducible run instructions |

---

# 14. How we will demonstrate the project to the panel

## Demonstration 1 — Original IEEE policy

Replay one traffic trace with and without sharing. Show how an overloaded operator receives slots in one region and contributes in another. Inspect the quality debt of a client that missed a deadline.

## Demonstration 2 — Replication evidence

Show the original Figure 3 alongside the recreated curves. Explain the arrival imbalance, reference denominator and largest discrepancy. Open the Figure 7 comparison to show the cost of the original optimization.

## Demonstration 3 — Monetary settlement

Use Section 7.4 to trace an eight-slot transfer from B to A and the payment in the opposite direction. Show the total credit supply before and after settlement.

## Demonstration 4 — Redeeming credits with another operator

Start B at zero. Let it earn eight credits from A and request six slots from C in the next period. Replay with restricted credits and show why the outcome changes.

## Demonstration 5 — Safeguards

Offer a high payment when lending would cause a donor's timely delivery to fail. Show the refusal and its effect on the ledger. Then repeat with a borrower whose account has insufficient funds.

## Demonstration 6 — Final comparison

Show participation, client quality, timely delivery and credit shortages for the matched experiments. Explain which conditions favor paid exchange and where ordinary cooperative sharing performs better.

---

# 15. What we should avoid adding initially

| Deferred feature | Reason |
| --- | --- |
| Demand forecasting or reinforcement learning | The initial experiments need to isolate the incentive effect |
| Dynamic prices | Establish the fixed-price result and accounting checks first |
| Blockchain and real payment processing | A simulated common ledger supports the proposed evaluation |
| Mininet and physical wireless equipment | The replication relies on period-based wireless slots and channel-dependent quality |
| Gaming, downloads and other traffic classes | Each additional class needs a separate service model and validation |
| A proof of optimality for the new policies | The new constraints and voluntary decisions require a separate theoretical study |

---

# 16. Final recommendation

### Milestone 1 — Reproduce the base algorithm

Deliver a validated simulator, the original and approximate policies, and a comparison record for every targeted experiment. Track unresolved differences explicitly. Use the original paper as the authority for the model. [IEEE base paper](documents/ieee_base_paper.pdf)

### Milestone 2 — Implement the research contribution

Demonstrate the first payment, subsequent third-party redemption, donor refusal and balance exhaustion. Compare voluntary unpaid and paid exchanges under matching assumptions. Review the contribution against earlier virtual-currency protocols and the authors' coordination follow-up. [Singh et al.](https://arxiv.org/abs/1505.01823) · [George and Joseph, 2026](https://doi.org/10.1109/ACCESS.2026.3675804)

### Milestone 3 — Evaluate and demonstrate the outcome

Deliver the matched results, uncertainty estimates, audit trails, source configurations, dashboard and report. The panel should be able to trace a reported benefit or regression back to the original client arrivals, allocation and payment decisions.

**Approval scope.** The 16-week estimate, initial credit endowment, price, participation rule, donor safeguard and dashboard tools are proposed design choices. The Week 1 feasibility review will establish the solver budget. Pilot experiments will determine the economic parameters before the final comparisons.
