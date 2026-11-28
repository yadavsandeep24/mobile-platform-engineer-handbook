# Staff Engineer Interviews — Cheat Sheet

## At a Glance

| Step | Do | Shows |
| ---- | -- | ----- |
| 1. Context | Ask about teams, history, constraints | Understanding before action |
| 2. Diagnose | Root cause with data | Judgement |
| 3. Options | 2–3 real alternatives, incl. "do less" | Honest trade-offs |
| 4. Decide | Choose; prefer reversible steps | Decisiveness |
| 5. Plan | Phases that each deliver value | Execution |
| 6. Align | RFC, pre-wire, review, record | Influence |
| 7. Measure and sustain | Baselines, targets, owners | Durable impact |

## Staff Loop Rounds

| Round | Prepare |
| ----- | ------- |
| Architecture | Large, cross-team designs; platform thinking |
| Strategy | The framework above, practised aloud |
| Past project deep dive | One or two projects you can discuss for an hour |
| Leadership | Influence, conflict, mentoring, failure at staff scope |
| Coding / depth | Stay sharp; usually one round |

## System-Level Toolkit

| Tool | Example |
| ---- | ------- |
| SLI / SLO | 99.9% of checkouts without unrecoverable client error, 28 days |
| Error budget | 0.1% → decides rollout speed |
| Performance budgets | Cold start P90, frozen frames, size, memory per tier |
| Observability | Crash, ANR, journey SLIs by version, OS, device tier |
| Rollout | Staged rollout, phased release, remote flags, automatic gates |
| Guardrails | Module boundaries, lint rules, CI checks, templates |

## Trade-offs

| Choice | Lean A when… | Lean B when… |
| ------ | ------------ | ------------ |
| Consolidate / federate | Consistency and shared risk matter | Teams' needs genuinely differ |
| Build / buy | Domain-specific, core to the business | Commodity, vendor is mature |
| Big-bang / incremental | Old and new can't coexist | Almost always otherwise |
| Mandate / paved road | Security or compliance requires it | Adoption and buy-in matter |

## Preparation Checklist

- [ ] Two past projects outlined in seven parts, with numbers
- [ ] Strategy framework practised on three open-ended prompts
- [ ] Stories show cross-team scope and multiplying others
- [ ] Comfortable discussing SLOs, error budgets, budgets and rollout gates
- [ ] One example each of an RFC you wrote and a decision you aligned
- [ ] Clear on which staff archetype the role needs
