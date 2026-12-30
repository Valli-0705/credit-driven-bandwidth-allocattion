# Credit-Based Incentive Mechanism for QoE-Aware Inter-Operator Bandwidth Sharing

**Real-time video over shared wireless networks · Phase 2 in progress**

We propose to reproduce the online bandwidth-sharing policy published by George and Joseph in IEEE Access in 2025. We will then let simulated network operators earn virtual credits for lending wireless timeslots and spend those credits with any participating operator. Both policies will run on the same traffic and channel traces.

**Research question**

When operators can choose whether to lend, do redeemable credits encourage them to share more often while their own video clients continue to receive acceptable quality on time?

[Approval questions](#project-approval-questions) · [Architecture](#proposed-architecture) · [Algorithm](#how-credit-based-sharing-would-work) · [Experiments](#experimental-design) · [Roadmap](#implementation-roadmap) · [Implementation plan](IMPLEMENTATION_PLAN.md) · [References](#references)

## Generate and replay a wireless workload

Run these commands from the repository root using Python 3.12 on Linux. The simulator uses the standard library. Choose a new trace path to keep an earlier run.

```bash
PYTHONPATH=src python3 -B -m bandwidth_sharing.simulation generate /tmp/fyp17-main.trace
PYTHONPATH=src python3 -B -m bandwidth_sharing.simulation replay /tmp/fyp17-main.trace
PYTHONPATH=src python3 -B -m bandwidth_sharing.simulation generate /tmp/fyp17-ar.trace --capacities 8 10 --correlation 0.5 --delay 5
PYTHONPATH=src python3 -B -m bandwidth_sharing.simulation replay /tmp/fyp17-ar.trace --delay 1
```

The main preset runs 10,000 periods with 30 clients per operator per region, two operators and two regions. Each operator owns 20 slots in each region at the start of each period. Unused slots expire. Client order is region, operator, then local client ID.

- **Demand.** With seed 16, the default Bernoulli probabilities are 0.15 and 0.85 in the first region and reversed in the second. The correlated variant uses a binary first-order model. Given previous arrival x, probability p and correlation ρ, the next arrival probability is (1 − ρ)p + ρx. This is our interpretation of the paper's correlated workload.
- **Channels.** Capacities use the Phase 1 million-bit convention. A separate random stream shuffles the listed capacities evenly within each group. Clients keep their assigned channel throughout the trace.
- **Observations.** Delay applies to remote arrival reports. Local arrivals are current and remote reports are unavailable until enough history exists. Delay is a replay setting, so the same saved traffic can test different coordination delays.
- **Verification.** The trace stores its configuration, capacities and actual arrivals with a SHA-256 checksum. Compare the event hashes from two diagnostic policies. One keeps slots local. The other lends spare slots assuming one slot per visible arrival. These probes check replay and regional accounting. Client-level QoE optimization follows in Phases 3–4.

The default run produced group arrival rates of 0.1511, 0.8497, 0.8501 and 0.1500. Both policies processed the same events and transferred 0 and 110,008 slots respectively. The correlated run produced lag-one correlations from 0.4990 to 0.5042. Use the test command below to verify the clock, workloads, budget limits, trace integrity and solver checks.

## Run the solver feasibility check

From the repository root on Linux with Python 3.12, run the tests and the 100-period pilot using the standard library.

```bash
PYTHONPATH=src python3 -B -m unittest discover -s tests -v
PYTHONPATH=src python3 -B -m bandwidth_sharing.feasibility
```

The pilot compares two allocation solvers on the same 120-client trace. See the [FYP-16 model specification and benchmark](documents/FYP-16.md) for assumptions, timing, sensitivity tests and the replication budget.

## Project approval questions

### 1. Why did we select this project and choose this base paper?

Suppose operator B has spare capacity during a live event and lends it to A. Later, B needs extra capacity, but only C has spare resources. Should B's earlier contribution help it obtain service from C? This matters when competing operators serve different populations and the same two operators rarely have matching opportunities to return a favor.

The base paper gives us a concrete way to study this problem. It jointly decides how operators share wireless transmission opportunities and how clients receive them. It also defines a long-term balance requirement for each pair of operators. In Section VI, the authors identify monetary incentives as a future direction. We will study that direction using a simulated currency and measure the consequences for individual video clients. [Base paper, Sections III–VI](documents/ieee_base_paper.pdf)

### 2. What did the base paper implement?

Sushi Anna George and Vinay Joseph developed an **online joint allocation and sharing policy** for real-time video across multiple operators and regions. Their simulator divides time into periods, each containing a fixed number of transmission slots per operator in each region.

1. **Observe arrivals.** A client can receive a new packet at the beginning of a period. It must be served by the end of that period. The client's channel capacity determines how many bits each slot carries.
2. **Estimate video quality.** The paper models perceived quality as a function of allocated resources with diminishing returns. A packet counts toward the client's timely delivery target only if it meets the deadline and the minimum quality threshold.
3. **Choose the allocation.** The controller jointly chooses local service and transfers between operators in the same region. A timeslot can be used only once. The objective weighs total modeled quality, clients' delivery shortfalls and operators' sharing obligations.
4. **Update the debts.** Quality debt tracks how far a client falls behind its delivery target. Sharing debt tracks the imbalance between a pair of operators across all regions. These running values influence the next decision.

The authors compared sharing against a no-sharing baseline. They reported up to **90% improvement in aggregate modeled quality of experience (QoE)** in particular simulations. Gains depended on differences in traffic arrival rates and channel conditions. The paper also evaluated a lower-complexity approximation, delayed coordination and scalability. [Base paper, Sections IV–V, equations 7–12 and Figures 3–9](documents/ieee_base_paper.pdf)

### 3. How will our implementation differ from the base paper?

| Decision | Published policy | Proposed extension |
| --- | --- | --- |
| Who can benefit from a past contribution? | The policy balances exchanges between each pair of operators over time | A donor can spend credits with a third operator that has spare capacity |
| Who agrees to a transfer? | The joint optimizer selects feasible exchanges | Each prospective donor may decline based on local service costs and the future value of credits |
| What limits borrowing? | Regional capacity and long-term pairwise sharing constraints | Available resources, donor consent, price and the borrower's available balance |
| How is reciprocity enforced? | Pairwise sharing debt | Compare a hybrid that keeps this debt with a policy that settles exchanges through a common ledger |
| How is client service protected? | Client quality debt and timely delivery requirements | Keep client quality debt and check the effect on the donor's clients before accepting a transfer |
| How do we evaluate the policy? | QoE gain over no sharing under different traffic and channel conditions | Repeat the published comparisons, then measure participation, access to credit, service quality and fairness |

### 4. What additional work will we do beyond the base paper?

- **Model voluntary cooperation.** Give each operator a rule for accepting or declining requests. Use the same local service costs and reciprocal benefits in the voluntary controls.
- **Implement a common ledger.** Move credits from borrower to lender once verified slots have been used. Prevent double spending across regions and duplicate settlement on replay.
- **Evaluate three-party exchanges.** Construct workloads where A can borrow from B and B can later borrow from C. Include cases where reciprocal lending remains easy between the same two operators.
- **Study economic trade-offs.** Vary starting balances, prices and the value operators place on future borrowing. Record who gains service and who runs out of credits.
- **Trace decisions.** Let the panel inspect a packet deadline, a rejected loan or a completed transaction alongside the corresponding quality and balance histories.

### 5. What improvements do we expect, and how will we prove them?

| Proposed benefit | Controlled experiment | Evidence to look for |
| --- | --- | --- |
| More voluntary participation | Replay the same eligible opportunities with and without compensation | More accepted requests and verified slots supplied at comparable donor service quality |
| More useful contributions across operators | Rotate shortages and surpluses among three operators | More shortages served by third parties and fewer missed deadlines |
| Better protection for donors | Compare each donor's service with its local-only allocation on the same arrivals | Timely delivery targets met and smaller losses in donor QoE |
| Fairer access to shared resources | Vary initial balances and include persistent borrowers | Fewer prolonged service deficits, reported alongside credit exhaustion and rejected requests |

The cooperative IEEE policy is the reference for achievable video quality under its assumptions. The voluntary comparison tests the incentive. Operators could trade more while some clients receive worse service. We will report these outcomes together. Earlier research has studied virtual currency for spectrum sharing, so originality depends on the specific design and evaluation. [Related work](#references)

## Proposed architecture

![Wireless simulator, regional timeslot and credit exchanges, allocation policies and experiment monitoring](documents/architecture.svg)

[4K PNG](documents/architecture.png) · [Editable SVG](documents/architecture.svg)

The diagram shows a two-region example. B earns eight credits by supplying A in Region 1. In the next period, B spends six credits with C in Region 2. Credits carry across regions while each wireless timeslot stays in its original region.

<details>
<summary>View the simulation flow, including the no-sharing baseline</summary>

```mermaid
flowchart TD
    T["Seeded arrivals and wireless channels"] --> S["Operators, regions and video clients"]
    S --> P{"Policy selected for this run"}
    P --> N["Local service only"]
    P --> I["IEEE joint optimizer"]
    P --> V["Voluntary offers and donor safeguards"]
    L[("Credit ledger")] -->|Available balances| V
    V -->|Eligible exchanges| A["Allocate and validate timeslots"]
    N --> A
    I --> A
    A -->|Verified paid transfers| L
    A --> Q["Video quality, deadlines and debt updates"]
    Q -->|Next period| S
    Q --> R["Matched comparisons and dashboard"]
    L --> R
```

</details>

Each run has independent state. All policies see the same external arrivals and channel conditions. Only paid policies use the ledger.

## How credit-based sharing would work

### Pricing and settlement

Start with 100 bandwidth credits (BC) per operator and a fixed price of 1 BC per verified timeslot. These are pilot settings. The simulation gives BC purchasing power within the participating group. A balance allows an operator to bid for available service, subject to the donor's consent.

1. Calculate the service each operator could provide locally. Identify clients whose packets need additional slots to meet the deadline at acceptable quality.
2. Consider donors in the same region. Protect their local delivery commitments and estimate the quality cost of lending.
3. Check whether the donor accepts the offer and reserve the borrower's credits across all regions. Select a feasible joint allocation.
4. Verify the slots actually used by the borrower. Debit the borrower and credit the donor in one transaction. Release unused reservations and update client quality debt.

### Worked example

Each operator owns 20 slots per period in one region. Assume both donors accept and all transferred slots are used.

| Period | Slots needed by A / B / C | Transfer | Slots available after sharing, A / B / C | Closing balances, A / B / C |
| --- | --- | --- | --- | --- |
| Opening | — | — | 20 / 20 / 20 | 100 / 100 / 100 BC |
| 1 | 28 / 10 / 18 | B lends A 8 slots. A pays B 8 BC | 28 / 12 / 20 | 92 / 108 / 100 BC |
| 2 | 20 / 26 / 12 | C lends B 6 slots. B pays C 6 BC | 20 / 26 / 14 | 92 / 102 / 106 BC |

Every period has 60 slots. The ledger always contains 300 BC. B earns eight credits and spends six with C. To show that earning credits actually changes access, repeat the example with B starting at zero. B can then afford the second transfer only after the first one settles.

## Experimental design

### Baselines and fair comparisons

1. **Reproduce the paper.** Implement no sharing, the original joint policy and its published approximation. Recreate Figures 2–9 and the guard-interval study. Track numerical differences and assumptions for each figure.
2. **Isolate voluntary participation.** Compare voluntary sharing under the pairwise rule with and without credit payments. Include the original cooperative optimizer as a reference.
3. **Test multilateral redemption.** Compare the hybrid policy against a common ledger that replaces pairwise sharing debt. Add a pair-restricted credit control to measure the value of spending credits with another operator.
4. **Match the runs.** Replay identical seeded workloads, capacities and client targets. Tune on pilot traces, freeze the rules and report paired differences with confidence intervals on independent evaluation traces.

### Measurements

| Metric | What we will record |
| --- | --- |
| Video QoE | Aggregate perceived quality using the paper's model, plus results by operator |
| Timely delivery | Fraction of arrivals served on time at acceptable quality for each client |
| Participation | Accepted requests relative to eligible requests before credit and consent checks |
| Utilization | Slots carrying client data relative to total available slots |
| Credit access | Spending, earning, balance histories and affordable requests rejected for other reasons |
| Fairness | Distribution of service across operators, worst-served clients and duration of credit shortages |
| Cost | Solve time per period, ledger activity and total experiment runtime |

## Implementation roadmap

The proposed 16-week schedule begins after approval. The solver benchmark in Week 1 will determine how long the full replication runs take.

| Week | Work | Deliverable |
| --- | --- | --- |
| 1–3 | Verify equations and solver feasibility, build the simulator and local baseline | Reproducible traces and hand-checked packet outcomes |
| 4–7 | Implement joint optimization, debt updates and the approximation | Validated original policies and runtime measurements |
| 8–9 | Repeat published experiments | Figure-by-figure replication report |
| 10–12 | Implement voluntary decisions, credit settlement and cross-operator redemption | Auditable transactions and policy comparisons |
| 13–14 | Evaluate fairness, limited balances and changing demand | Paired results and sensitivity plots |
| 15–16 | Build the demonstration and prepare the report | Dashboard, reproducible runs and panel presentation |

**Proposed tools.** Python and NumPy for the simulator, an optimization solver selected through benchmarking, SQLite for credit transactions, pandas and Matplotlib for analysis, and FastAPI with React for the dashboard.

### Verification and demonstration

Replay the same imbalance with sharing disabled and with the original policy. Inspect one client's delivery history. Then run the three-operator example, show both payments and repeat it with insufficient credit and an overloaded donor. Finish by comparing service quality and participation across the full experiment set. [Detailed implementation plan](IMPLEMENTATION_PLAN.md)

## References

- S. A. George and V. Joseph, *Optimizing QoE of Real-Time Video Using Bandwidth Sharing*, IEEE Access, vol. 13, pp. 50953–50966, 2025. [Base paper](documents/ieee_base_paper.pdf) · [DOI](https://doi.org/10.1109/ACCESS.2025.3552944)
- S. A. George and V. Joseph, *Adaptive Bandwidth-Sharing for Optimizing QoE of Real-Time Video*, IEEE Access, vol. 14, pp. 43824–43840, 2026. The authors study less frequent coordination. [DOI](https://doi.org/10.1109/ACCESS.2026.3675804)
- B. Singh et al., *Coordination Protocol for Inter-Operator Spectrum Sharing in Co-Primary 5G Small Cell Networks*, 2015. The authors study virtual currency and reciprocal spectrum favors. [Paper](https://arxiv.org/abs/1505.01823)
- [Earlier project proposal](documents/dynamic_bandwidth_allocation_project.pdf) describing the initial single-link application-level controller. The revised scope uses the IEEE wireless timeslot model.
