# Verifiable Multi-Step Reasoning for Multi-Constraint Scheduling (VMS-Bench)

## 1. Problem Statement
Standard Large Language Models perform reliably on short-horizon logic and small scheduling instances, yet degrade sharply when solving multi-constraint combinatorial scheduling problems over long derivation chains. When tasked with assigning integer start times $s_i \in \mathbb{Z}_{\ge 0}$ for $N$ interdependent tasks subject to precedence DAGs, cumulative resource capacities, strict time windows, and pairwise cooldown intervals, single-pass models exhibit **global state tracking collapse**—satisfying local precedence and time windows while violating cumulative capacity invariants across overlapping time steps.

## 2. Research Objective
This repository implements a deterministic verification harness and an iterative self-correction workflow designed to evaluate extended-thinking models (**Gemini 4 Carbon**) on multi-stage constraint satisfaction tasks. Our benchmark measures:
1. **Zero-shot `pass@1` validity** across scaling task horizons ($N \in \{6, 12, 20\}$).
2. **Failure mode taxonomy** (`RESOURCE_OVERFLOW`, `PRECEDENCE_FAIL`, `DEADLINE_MISS`, `COOLDOWN_FAIL`).
3. **Iterative error-recovery rate** when feeding structured verifier counterexamples back into a multi-step reasoning loop.

## 3. Repository Structure
* `benchmark_harness.py` — Deterministic instance generator (3 difficulty tiers) and formal invariant verifier.
* `evaluate.py` — Automated evaluation script computing `pass@1` validity and violation traces.
* `benchmark_prompts.json` — Standardized benchmark instances and prompts (`seed=2026`).
* `baseline_outputs.json` — Logged schedule predictions from a fast baseline LLM.

## 4. Empirical Baseline Results
Evaluated on deterministic instances (`seed=2026`) with strict cumulative resource caps:

| Difficulty Tier | Tasks ($N$) | Baseline `pass@1` | Total Violations | Primary Failure Mode |
| :--- | :---: | :---: | :---: | :--- |
| `tier1_short` | 6 | 100% (1/1) | 0 | `None` |
| `tier2_medium` | 12 | 100% (1/1) | 0 | `None` |
| `tier3_long` | 20 | 0% (0/1) | 11 | `RESOURCE_OVERFLOW` |

### Failure Trace Analysis (`tier3_long`, Max Capacity = 10)
While the baseline model achieved 100% validity up to $N=12$, scaling to $N=20$ triggered 11 consecutive cumulative capacity violations as tasks were greedily packed into early time steps without global resource bookkeeping:
```text
[tier3_long]: 11 violations
- RESOURCE_OVERFLOW at t=1: used 18 > max 10
- RESOURCE_OVERFLOW at t=2: used 27 > max 10
- RESOURCE_OVERFLOW at t=3: used 29 > max 10
- RESOURCE_OVERFLOW at t=4: used 22 > max 10
- RESOURCE_OVERFLOW at t=5: used 18 > max 10