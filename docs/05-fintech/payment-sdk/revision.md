# Payment SDK — Revision Sheet

## Remember These Concepts

* The SDK takes card collection, 3DS, UPI, wallets, idempotency and polling off merchants.
* It runs in someone else's app, process and release cycle.
* Layers: small public API → UI components → core → platform modules; telemetry and config alongside.
* Integration styles: drop-in, elements, headless (card fields always SDK-owned).
* Optional modules keep size and dependencies down.
* Checkout as a pure reducer with effects; ignore events that don't apply.
* Save a snapshot before app switches; resume polling the same attempt.
* Server-driven config and version-targeted kill switches with safe defaults.
* Budgets: size, startup, memory, crash-free rate as release gates.
* Redacted, documented telemetry; native cores with Flutter/RN wrappers.
* Merchants still verify on the server.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Drop-in / elements / headless | How much UI the SDK owns |
| Reducer | Pure (state, event) → (state, effects) function |
| Effect | Side effect the runner performs |
| Process death | OS killing a backgrounded app |
| `SavedStateHandle` | Android saved state for ViewModels |
| Kill switch | Remote flag disabling a flow |
| Semantic versioning | major.minor.patch compatibility rules |
| BOM | Bill of materials pinning compatible module versions |
| Long tail | Old SDK versions still in use |

## Key Formulas / Rules

```
share on old version after n months ≈ (1 − r)ⁿ
callbacks on main thread; work off it; nothing at app startup
public API small; breaking changes only in majors
remote config: defaults first, cache, never block checkout
fulfil only on server-verified status
```

## Related Chapters

* [SDK Design](../../09-interview/sdk-design/README.md) — public API design
* [Payment Gateway](../payment-gateway/README.md) — create on server, confirm on client
* [UPI](../upi/README.md) — app launching and returns
* [Cards](../cards/README.md) — secure card fields and 3DS
* [Idempotency](../idempotency/README.md) — keys the SDK manages
* [Merchant Integration](../merchant-integration/README.md) — the merchant's side
