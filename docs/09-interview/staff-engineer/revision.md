# Staff Engineer Interviews — Revision Sheet

## Remember These Concepts

* Staff engineers create impact across teams: direction, unowned problems, alignment and growing others.
* Common archetypes: Tech Lead, Architect, Solver, Right Hand.
* Principal is usually the level above staff: wider scope (organization or company) and a longer horizon (years). Titles vary by company.
* Staff loops add strategy and past project deep dive rounds; scope and judgement weigh most.
* Strategy framework: context → diagnose → options → decide → plan → align → measure and sustain.
* Diagnose before prescribing; root causes are often structural (no owner, no shared policy).
* Prefer reversible, incremental steps that deliver value on their own.
* Align through writing: RFCs, pre-wiring, recorded decisions with dissent noted.
* System-level tools: SLIs, SLOs, error budgets, performance budgets, version-segmented observability, gated rollouts.
* Make the right thing the easy thing: defaults, tooling and guardrails beat guidelines.
* Success means it keeps working after you move on.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Staff engineer | IC level above senior, with cross-team scope |
| Principal engineer | Usually the level above staff: organization-wide scope, multi-year direction |
| Archetype | A common shape of the staff role (Tech Lead, Architect, Solver, Right Hand) |
| RFC / design doc | Written proposal with context, options and a recommendation |
| Pre-wiring | Discussing a proposal one-to-one before the group review |
| SLI | A measured indicator of service quality |
| SLO | A target for an SLI over a time window |
| Error budget | The allowed shortfall under an SLO, spent on risk |
| Performance budget | A limit on a metric like startup time or app size |
| Incremental migration | Moving one slice at a time while old and new coexist |
| Paved road | A well-supported default path teams choose because it's easiest |
| Multiplier | Someone whose work makes many others more effective |

## Key Formulas / Rules

```
Error budget = 1 − SLO      (99.9% → 0.1% of events per window)
Budget plenty → ship normally · budget nearly spent → slow down, fix reliability
Each phase: valuable on its own + reversible
Proposal = problem with data + options + recommendation + metrics + owner
Staff test: impact across teams, and it lasts after you leave
```

## Related Chapters

* [System Design Interviews](../system-design/README.md) — the design foundation for strategy rounds
* [SDK Design Interviews](../sdk-design/README.md) — long-lived API commitments
* [Behavioral Interviews](../behavioral/README.md) — leadership stories with evidence
* [Mobile Platform Interviews](../mobile-platform/README.md) — the platform metrics behind budgets
* [Big O](../../01-computer-science-foundations/04-big-o/README.md) — asking "what happens at 100× scale?"
