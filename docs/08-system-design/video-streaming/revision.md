# Video Streaming — Revision Sheet

## Remember These Concepts

* Adaptive streaming: bitrate ladder + short segments + player-side quality choice.
* HLS (`.m3u8`) and DASH (`.mpd`); CMAF segments serve both.
* Pipeline: upload → transcode → segment → package → encrypt → CDN → player.
* ABR: throughput estimate × safety factor, adjusted by buffer level; abandon slow downloads.
* Throughput averages lag sudden drops — buffer rules prevent stalls.
* Data per hour = bitrate × 3,600 ÷ 8.
* CDN egress dominates cost; immutable segments cache well.
* DRM licenses (FairPlay, Widevine); persistent licenses with expiry for downloads.
* Live latency: WebRTC < 1 s, LL-HLS ~2–5 s, HLS ~10–30 s.
* QoE: startup time, rebuffer ratio, bitrate, failures, exits before start.

## Important Terms

| Term | Meaning |
| ---- | ------- |
| Rendition | One encoding of the video at a bitrate/resolution |
| Bitrate ladder | The set of renditions |
| Segment | A few seconds of video in one file |
| Master / media playlist | List of renditions / list of segments |
| ABR | Adaptive bitrate selection |
| Buffer | Seconds of video downloaded ahead |
| Rebuffer ratio | Stall time ÷ total viewing time |
| Per-title encoding | Ladder tuned to each video's complexity |
| DRM license | Grants keys to decrypt protected content |
| CMAF | Common segment format for HLS and DASH |

## Key Formulas / Rules

```
data (bytes) = bitrate (bits/s) × seconds ÷ 8
segment download time = bitrate × segment length ÷ bandwidth
stall if download time > buffered seconds
choose highest rendition ≤ safety × estimate (e.g. 0.8)
CDN bandwidth = concurrent viewers × average delivered bitrate
```

## Related Chapters

* [Caching](../caching/README.md) — CDN caching of immutable segments
* [Offline Sync](../offline-sync/README.md) — downloads as durable storage
* [Observability](../observability/README.md) — QoE telemetry
* [Scalability](../scalability/README.md) — live-event spikes
