# Navigation — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Model | Back stack of typed route entries |
| Links | Verified https (App Links / Universal Links) |
| Deep link flow | Parse → validate → auth → synthetic stack → server data |
| Guards | In the router, one place |
| Tabs | One stack per tab |
| Restoration | Save routes; screens reload data |

## Operations

| Operation | Cost | Use |
| --------- | ---: | --- |
| Push | O(1) | Open a screen |
| Pop | O(1) | Back |
| Pop up to | O(removed) | Finish a flow |
| Single top | O(1) | Avoid duplicates |
| Match link (list / trie) | O(patterns × segments) / O(segments) | Deep links |

## Platform Tools

| Platform | Navigation | Links |
| -------- | ---------- | ----- |
| Android | Navigation Compose, type-safe routes | Intent filter `autoVerify` + `assetlinks.json` |
| iOS | `NavigationStack(path:)` | Associated Domains + AASA, `onOpenURL` |
| Flutter | `go_router` (`redirect`, `StatefulShellRoute`) | Same platform setup |
| React Native | React Navigation + `linking` | Same platform setup |

## Link Security

| Do | Don't |
| -- | ----- |
| Opaque random IDs | Amounts or recipients in the URL |
| Server checks ownership | Trust the link to grant access |
| Exact host match | Prefix or "contains" host checks |
| Internal-only redirects | `from=` any URL |
| Confirmation screen | Act directly from a link |

## Production Checklist

- [ ] Typed routes for every destination
- [ ] Verified https links for sensitive flows; no custom scheme for payments
- [ ] Every link parameter validated; malicious-link tests in CI
- [ ] Synthetic back stacks for links and notifications
- [ ] Auth and role guards in the router
- [ ] Completed flows popped
- [ ] Navigation state restored after process death
- [ ] Verification files monitored; link-open success tracked
