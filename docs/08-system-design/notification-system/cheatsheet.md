# Notification System — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Transport | APNs (Apple), FCM (Google) |
| Addressing | Device tokens per install |
| Policy | Preferences, quiet hours, caps, dedupe |
| Delivery | Best-effort — inbox + server truth |
| Payload | Generic text; deep link; no secrets |
| Permission | Ask in context; provisional on iOS |

## Delivery Options

| Option | APNs | FCM |
| ------ | ---- | --- |
| Visible | `aps.alert` | `notification` |
| Background | `content-available: 1` | `data` |
| Priority | `apns-priority` 10 / 5 | `high` / `normal` |
| Expiry | `apns-expiration` | `ttl` |
| Replace | `apns-collapse-id` | collapse key |

## Platform APIs

| Platform | APIs |
| -------- | ---- |
| Android | `FirebaseMessagingService`, `NotificationChannel`, `POST_NOTIFICATIONS` |
| iOS | `UNUserNotificationCenter`, categories/actions, `registerForRemoteNotifications` |
| Flutter | Push plugin + navigator-key router |
| React Native | Push module behind an interface; token refresh listener |

## Production Checklist

- [ ] One central service enforces preferences, caps, quiet hours, dedupe
- [ ] Tokens re-uploaded on refresh; invalid tokens deleted
- [ ] TTLs and collapse keys set per category
- [ ] High priority only for time-sensitive messages
- [ ] Push treated as a hint; inbox and server state are truth
- [ ] Deep links validated; cold-start back stack built
- [ ] No sensitive data in notification text or logs
- [ ] Disable / mute rates monitored with opens
