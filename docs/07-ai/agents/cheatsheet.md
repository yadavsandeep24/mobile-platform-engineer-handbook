# AI Agents — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Loop | Decide → act → observe → repeat |
| Who executes | Your code, never the model |
| Default | Workflow unless steps genuinely vary |
| Writes | Confirm the exact effect; idempotent execution |
| Money | Rules engine + human; never the model alone |
| Bounds | Steps, tokens, time, per-tool rate limits |

## Cost Quick Reference

| Factor | Grows with | Why |
| ------ | ---------: | --- |
| Latency | Number of steps | Sequential model + tool calls |
| Input tokens | K² | Transcript re-sent every turn |
| Base prompt | Tool definitions | Sent on every step |
| Tool quotas | Steps × calls | Downstream services |

## Tool Tiers

| Tier | Examples | Control |
| ---- | -------- | ------- |
| Read | Status, timetable | Scoped; auto-run |
| Reversible write | Reminders, drafts | User confirms; undo |
| Irreversible / money | Refund, submit, send, delete | Rules + human, or not exposed |

## Approvals by Platform

| Platform | Pattern |
| -------- | ------- |
| Android | `ApprovalState` in a ViewModel; double-tap guard |
| iOS | App Intents with `requestConfirmation` |
| Flutter | `showDialog<bool>`, dismiss = no |
| React Native | Poll run by `runId`; `decide(actionId)` once |

## Production Checklist

- [ ] Workflow considered first; agent only where paths vary
- [ ] Every tool tiered, scoped to the user, and rate-limited
- [ ] Irreversible and money actions behind rules and humans
- [ ] Server-issued `actionId` as idempotency key
- [ ] Step, token, time limits and loop detection
- [ ] Untrusted tool results labelled; injection red-team in evals
- [ ] Run records with steps, approvals, versions, cost; traces per step
