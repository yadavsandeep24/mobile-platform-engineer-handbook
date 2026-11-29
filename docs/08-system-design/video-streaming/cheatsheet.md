# Video Streaming — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Delivery | HLS / DASH over CDN |
| Quality | Player chooses per segment (ABR) |
| Ladder | Low rungs for slow networks, high for big screens |
| Protection | DRM licenses; signed URLs for free content |
| Live | WebRTC (interactive) · LL-HLS · HLS |
| Measure | Startup, rebuffer ratio, bitrate, failures |

## Data per Hour

| Bitrate | Data / hour |
| ------: | ----------: |
| 400 kbps | 180 MB |
| 800 kbps | 360 MB |
| 1.4 Mbps | 630 MB |
| 2.8 Mbps | 1.26 GB |
| 5 Mbps | 2.25 GB |

## Players by Platform

| Platform | Player | Quality control |
| -------- | ------ | --------------- |
| Android | Media3 ExoPlayer | `trackSelectionParameters` (e.g. `setMaxVideoSizeSd`) |
| iOS | AVPlayer | `preferredPeakBitRate`, `preferredForwardBufferDuration` |
| Flutter | Player plugin | QoE tracker from player events |
| React Native | Video component wrapping native players | Event-based QoE hook |

## Production Checklist

- [ ] Ladder includes 240p/360p rungs; per-title encoding where possible
- [ ] 4–6 s segments for VOD; short/partial segments for low-latency live
- [ ] ABR uses buffer rules and download abandonment
- [ ] Data-saver cap on metered networks; user setting
- [ ] Segments cached with long lifetimes; CDN hit rate monitored
- [ ] DRM license errors monitored; persistent licenses for downloads
- [ ] QoE metrics by network, device, region, and version
