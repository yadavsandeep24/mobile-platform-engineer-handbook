# UPI — Cheat Sheet

## At a Glance

| Concept | Rule |
| ------- | ---- |
| Default mobile flow | Intent (Android), app scheme (iOS) |
| Default web flow | Dynamic QR |
| Collect | Fallback only, where allowed |
| URI | Built on the server; `am` from integer paise |
| Result | Hint only; server status decides |
| Pending | "Don't pay again"; capped backoff |
| PIN | Only in the UPI app's secure screen |
| Recurring | AutoPay mandate + pre-debit notice |

## Complexity

| Operation | Cost | Why |
| --------- | ---------: | --- |
| Build URI | O(L) | Encode *L* characters of parameters |
| Parse result string | O(L) | Split *L* characters into fields |
| Match by `tr` | O(1) | Hash or index lookup |
| Static-QR matching | O(k) | Compare *k* candidates in the time window |
| Polling one payment | O(log T) + T/cap | Backoff steps, then one per cap interval |

## Android vs iOS

| | Android | iOS |
| - | ------- | --- |
| Launch | `ACTION_VIEW upi://pay` | App-specific scheme |
| Detection | `<queries>` + `queryIntentActivities` | `LSApplicationQueriesSchemes` + `canOpenURL` |
| Result | Activity result string (hint) | None |
| Return detection | Activity result | `scenePhase` / foreground |

## Production Checklist

- [ ] `tr` = attempt ID, used in callbacks and reconciliation
- [ ] URIs and amounts built server-side from integer paise
- [ ] `<queries>` declared; iOS schemes listed
- [ ] Pending state designed in UI; polling with capped backoff
- [ ] Check-status scheduler respects partner-bank rate limits
- [ ] Daily reconciliation by RRN and `tr`; static QR exceptions reviewed
- [ ] AutoPay mandates modelled with pause/revoke handling
- [ ] No PIN fields anywhere in merchant apps
