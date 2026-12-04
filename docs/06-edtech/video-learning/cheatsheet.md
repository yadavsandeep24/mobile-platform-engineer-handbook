# Video Learning — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Completion | Unique coverage ≥ threshold (+ quiz) |
| Resume | Last position, latest by server order |
| Tracking | Content-time ranges in batched heartbeats |
| Merge | Sort + extend overlaps; idempotent |
| Quizzes | Sorted cue points; binary search after seeks |
| Accessibility | Reviewed captions, transcripts, speed control |
| Paid access | Server-issued short-lived tokens |

## Metrics

| Metric | Measures | Use for |
| ------ | -------- | ------- |
| Watch time | Wall-clock playing | Engagement |
| Furthest position | How far they got | Resume |
| Unique coverage | Content seen | Completion |

## Complexity

| Operation | Complexity |
| --------- | ---------: |
| Extend range per tick | O(1) |
| Merge n ranges | O(n log n) |
| Insert one range into k intervals | O(log k + m) |
| Coverage | O(k) |
| Next cue after seek | O(log c) |

## Platform Hooks

| Platform | Position source | Cleanup |
| -------- | --------------- | ------- |
| Android | Media3 `Player.Listener` + periodic read | Release player; flush on `onStop` |
| iOS | `addPeriodicTimeObserver` | `removeTimeObserver` in `deinit`; `[weak self]` |
| Flutter | `video_player` controller listener | `removeListener` + `dispose` |
| React Native | `onProgress` (modest interval) | Clear interval, remove AppState listener, flush |

## Production Checklist

- [ ] Ranges in content time; seeks close ranges
- [ ] Heartbeats batched, persisted, sent on pause/seek/exit
- [ ] Server merges intervals; completion monotonic
- [ ] Gaps shown to students
- [ ] Cue policy chosen per course
- [ ] Reviewed captions and searchable transcripts
- [ ] Playback tokens check entitlements; previews limited server-side
- [ ] Live chat filtered, no student DMs, moderator tools
- [ ] Raw heartbeats aggregated then deleted; dashboards aggregate
- [ ] Monitoring: ingestion lag, client vs server coverage mismatch, token denials
