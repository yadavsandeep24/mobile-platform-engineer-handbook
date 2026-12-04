# Navigation — Revision Sheet

## Remember These Concepts

* Navigation is a back stack: push to open, pop on Back; each entry holds route, arguments and state.
* Navigation graphs and typed routes describe destinations as data.
* Custom schemes can be claimed by any app; verified https links (App Links, Universal Links) can't, and fall back to the web.
* Verification: `assetlinks.json` (package + signing fingerprint) and `apple-app-site-association` (team + bundle ID + paths).
* Deep link handling: parse → validate → auth redirect → synthetic back stack → load data from the server.
* Guards live in the router, not in screens; remember the destination through login.
* Tabs keep one back stack each.
* Completed flows are popped (`popUpTo`, replace) so Back can't reopen them.
* Navigation state is saved as routes; screens reload their own data.
* Links are untrusted input: opaque IDs, server-side access checks, no actions without confirmation.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Back stack | Ordered history of screens |
| Route | Typed identifier of a destination plus arguments |
| Navigation graph | Destinations and their connections |
| Deep link | URL that opens a specific screen |
| App Link / Universal Link | Domain-verified https deep link |
| Synthetic back stack | Parents inserted below a deep-linked screen |
| Single top | Don't push a destination already on top |
| Pop up to | Remove entries until a destination |
| Auth redirect | Router sends protected routes to login first |
| Open redirect | Redirect to an attacker-controlled target |
| Predictive back | Android's preview of the Back destination |

## Key Formulas / Rules

```
push / pop: O(1); pop up to: O(entries removed)
naive link matching: O(patterns × segments); trie: O(segments)
deep link → [start destination, …parents, target]
after a completed flow: popUpTo(Home) so Back can't reopen it
never trust link parameters for amounts, recipients or permissions
```

## Related Chapters

* [Stack](../../02-data-structures/06-stack/README.md) — the back stack's data structure
* [Trie](../../02-data-structures/15-trie/README.md) — matching many URL patterns
* [Android](../android/README.md) and [iOS](../ios/README.md) — saved state and restoration
* [Payment System](../../08-system-design/payment-system/README.md) — what happens after the link
