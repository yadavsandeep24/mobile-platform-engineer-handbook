# Attendance — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Record model | Append-only events + current view + summaries |
| Ordering | Server sequence, never device time |
| Schools | Teacher roll call, offline, all-present default |
| Colleges | Rotating QR, 15 s windows |
| Notifications | After finalisation + grace period |
| Privacy | No biometrics or location by default |

## Capture Methods

| Method | Proof | Offline | Privacy risk |
| ------ | ----- | ------- | ------------ |
| Teacher roll call | Teacher's judgement | Yes | Low |
| Rotating QR | Code seen recently | Partly | Low |
| BLE beacon | Near beacon | Partly | Medium |
| Geofence | Coarse location | No | High |
| Face recognition | Biometric match | Depends | Very high |

## Complexity

| Operation | Complexity |
| --------- | ---------: |
| Mark one student | O(1) |
| Roll call with default | O(absentees) |
| Verify QR check-in | O(1) |
| Percentage from summary | O(1) |
| Percentage from events | O(events) |
| Classes needed | O(1) |

## Production Checklist

- [ ] Rosters cached for offline roll call
- [ ] Events + outbox in one transaction; client UUIDs; idempotent inserts
- [ ] "All present" explicit; sessions finalised deliberately
- [ ] Server sequence orders events; device time kept for audit
- [ ] QR secrets per session; short windows; constant-time compare; rate limits
- [ ] Display clock offset measured at session start
- [ ] Absence alerts after finalisation and grace period; follow-up on corrections
- [ ] Threshold math in integers
- [ ] No biometrics or location for minors without legal review and alternatives
- [ ] Monitoring: outbox age, unsubmitted sessions, QR rejection reasons, alert corrections
