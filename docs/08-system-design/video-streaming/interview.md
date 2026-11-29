# Video Streaming — Interview Questions

## Beginner

1. What is adaptive bitrate streaming?
2. What is a bitrate ladder?
3. What are HLS and DASH?
4. Why is video split into short segments?
5. What causes a video to stall, and what is rebuffering?

## Intermediate

1. Describe the pipeline from a teacher's upload to playback on a phone.
2. How does a player choose which rendition to download next?
3. How do CDNs make video streaming scalable?
4. How do you estimate the data a viewer uses per hour?
5. What is DRM, and how does it work for offline downloads?

## Senior

1. Why can a throughput-only ABR algorithm stall, and how do production players avoid it?
2. How do you choose segment length, and what are the trade-offs?
3. Compare WebRTC, low-latency HLS, and standard HLS for live classes.
4. Which QoE metrics would you track, and how would you use them?
5. How would you reduce CDN costs without hurting user experience?

## Staff Engineer

1. Design EduVerse's video platform for recorded lessons, live classes, and offline downloads.
2. Design video KYC for PayFlow.
3. Students in one region report constant buffering. How do you investigate and fix it?

---

# Model Interview Answers

## Beginner

### Q1. What is adaptive bitrate streaming?

**Answer**

Adaptive bitrate streaming encodes the same video at several qualities and splits each into short segments. While playing, the player measures network conditions and chooses, for each segment, the highest quality it can download in time. If the network slows, it switches to a lower quality instead of stalling; when the network improves, it switches back up. This lets one video play smoothly on everything from slow mobile networks to fast Wi-Fi.

---

### Q2. What is a bitrate ladder?

**Answer**

A bitrate ladder is the set of renditions a video is encoded into — for example 240p at 400 kbps, 360p at 800 kbps, 480p at 1.4 Mbps, 720p at 2.8 Mbps, and 1080p at 5 Mbps. Each rung trades picture quality against data use. Low rungs keep video playing on slow networks; high rungs give sharp pictures on fast connections and large screens. Good ladders are tuned to the content and the audience's networks.

---

### Q3. What are HLS and DASH?

**Answer**

HLS (HTTP Live Streaming), introduced by Apple in 2009, and MPEG-DASH, standardized in 2012, are protocols for adaptive streaming over ordinary HTTP. Both describe the available renditions and their segments in text files — `.m3u8` playlists for HLS and `.mpd` manifests for DASH — that the player reads to decide what to fetch. HLS is required on Apple platforms; DASH is common on Android and the web; CMAF segments can be shared by both.

---

### Q4. Why is video split into short segments?

**Answer**

Segments of a few seconds let the player switch quality at segment boundaries, so it can react quickly to changing networks. They also let playback start after downloading just one small segment, and because each segment is an ordinary, immutable file, CDNs can cache and serve them efficiently. Segments make downloads resumable too, since an interrupted download can continue from the next missing segment.

---

### Q5. What causes a video to stall, and what is rebuffering?

**Answer**

The player keeps a buffer of video downloaded ahead of the playback position. Playback consumes it in real time while downloads refill it. If downloads are slower than playback for long enough — because the network slowed or the chosen quality is too high — the buffer empties and playback stops until more data arrives. That stop is a stall, or rebuffering event. Rebuffering is one of the strongest predictors of viewers abandoning a video.

---

## Intermediate

### Q1. Describe the pipeline from a teacher's upload to playback on a phone.

**Answer**

The app uploads the source file to object storage, often directly using a pre-signed URL. A transcoding job encodes it into the bitrate ladder (H.264 for compatibility, optionally HEVC or AV1), cuts each rendition into segments, and packages them with HLS playlists and DASH manifests. Paid content is encrypted, with keys registered in the DRM system. Outputs are stored at the origin and served through a CDN. The player fetches the master playlist, chooses a rendition, requests a DRM license if needed, and downloads segments while adapting quality.

---

### Q2. How does a player choose which rendition to download next?

**Answer**

It combines a bandwidth estimate with the buffer level. The estimate comes from recent segment downloads, smoothed with a moving average; the player picks the highest bitrate below a safety fraction of it (for example 80%). Buffer-based logic adjusts that choice: with a large buffer it can afford higher quality, and with a draining buffer it must step down. Many players also abandon a download that's taking too long and refetch the segment at a lower rendition. Limits such as screen size and data-saver settings cap the choice.

---

### Q3. How do CDNs make video streaming scalable?

**Answer**

Video segments are immutable files, so CDNs can cache them at edge servers close to viewers with very long cache lifetimes. Popular content is served almost entirely from the edge, with the origin handling only misses, often through an intermediate origin shield. This spreads enormous bandwidth — hundreds of gigabits per second for popular events — across the CDN's network, lowers latency for viewers, and protects the origin. Cache hit rate and egress cost are the key CDN metrics.

---

### Q4. How do you estimate the data a viewer uses per hour?

**Answer**

Multiply the bitrate by the duration and divide by 8 to convert bits to bytes: a 2.8 Mbps 720p stream uses 2,800,000 × 3,600 ÷ 8 = 1.26 GB per hour, and an 800 kbps 360p stream uses 360 MB per hour. Add audio and a small overhead for playlists and containers. Real usage depends on which renditions the player selects, so measure average delivered bitrate per session.

---

### Q5. What is DRM, and how does it work for offline downloads?

**Answer**

Digital rights management encrypts video segments and releases decryption keys only through licenses issued by a license server after checking the user's entitlement and the device. On Apple platforms this is FairPlay; on Android, Widevine. Keys are held in secure hardware where available, so they can't easily be extracted. For offline viewing, the player obtains a persistent license with an expiry when downloading; the content plays offline until the license expires, and renewal requires going online — which is how downloads stop working when a subscription ends.

---

## Senior

### Q1. Why can a throughput-only ABR algorithm stall, and how do production players avoid it?

**Answer**

Throughput estimates are averages of past downloads, so they lag sudden drops — entering a tunnel, switching cells. The player keeps choosing a high rendition based on an outdated estimate, a segment takes far longer than its duration, and the buffer drains to zero. Production players combine throughput with buffer-based rules (step down as the buffer falls, never step up on a thin buffer), use conservative safety factors, measure throughput per chunk rather than per segment, and abandon in-flight downloads that are taking too long, refetching at a lower rung. They're tuned with real QoE data across networks and devices.

---

### Q2. How do you choose segment length, and what are the trade-offs?

**Answer**

Shorter segments (2–4 seconds) let the player adapt faster, start sooner, and keep live latency low, but they increase request count, playlist size, and per-segment overhead, and slightly reduce compression efficiency because each segment must start with a keyframe. Longer segments (6–10 seconds) compress a little better and mean fewer requests but adapt more slowly and delay startup. VOD for mobile commonly uses about 4–6 seconds; low-latency live uses short segments or partial segments.

---

### Q3. Compare WebRTC, low-latency HLS, and standard HLS for live classes.

**Answer**

WebRTC delivers sub-second latency, enabling real interaction — a teacher calling on a student — but it requires stateful media servers (SFUs) per group of viewers, so it's expensive at large scale and less CDN-friendly. Low-latency HLS (or LL-DASH) achieves a few seconds of latency over ordinary HTTP and CDNs, scaling to tens of thousands of viewers — good for lectures with chat-based questions. Standard HLS has 10–30 seconds of latency but is the cheapest and most compatible, fine for broadcasts without interaction. Many platforms use WebRTC for presenters and small groups, and LL-HLS for the large audience.

---

### Q4. Which QoE metrics would you track, and how would you use them?

**Answer**

Startup time (request to first frame), rebuffer ratio (stall time ÷ total time) and stalls per hour, average delivered bitrate and the number of quality switches, playback failure rate (including DRM errors), and exits before playback starts. Segment them by network type, carrier, region, device class, OS version, app version, and CDN. Use them to tune the bitrate ladder and ABR parameters, choose CDNs per region, detect regressions in app releases, and set SLOs (for example, rebuffer ratio below 1% for 95% of sessions). Correlate QoE with completion rates to quantify business impact.

---

### Q5. How would you reduce CDN costs without hurting user experience?

**Answer**

Use more efficient codecs (HEVC, AV1) on devices that support them, with H.264 as a fallback; adopt per-title encoding so simple content like slide lectures uses fewer bits; cap quality to the device's screen and offer a data-saver default on cellular networks; avoid prefetching content users are unlikely to watch; and keep CDN hit rates high with long cache lifetimes for immutable segments and an origin shield. Negotiate multi-CDN pricing and route by cost and performance per region. Validate every change by watching QoE and completion metrics, not just bandwidth.

---

## Staff Engineer

### Q1. Design EduVerse's video platform for recorded lessons, live classes, and offline downloads.

**Answer**

Ingest: direct uploads to object storage with resumable uploads; a transcoding workflow producing a content-aware ladder with low rungs (240p, 360p) for slow networks, CMAF segments for HLS and DASH, captions generated by speech recognition, and thumbnails. Protection: DRM (FairPlay and Widevine) for paid courses with entitlement-checking license servers; signed URLs for free content. Delivery: multi-CDN with origin shields. Players: Media3 ExoPlayer and AVPlayer with ABR tuning, data-saver caps, and QoE telemetry. Live: WebRTC for teachers and small interactive groups, LL-HLS for large audiences, recordings converted to VOD. Offline: resumable downloads of a chosen quality on Wi-Fi by default, persistent licenses with expiry, storage management in the app, and synced watch progress. Monitor QoE, license failures, CDN egress per hour watched, and completion rates.

---

### Q2. Design video KYC for PayFlow.

**Answer**

Use WebRTC between the customer app and agents, with media servers that support recording, TURN servers for restrictive networks, and adaptive resolution prioritizing audio. Before the call, check device and network quality and guide the customer (lighting, documents ready). During the call, the agent's console shows the live video, captured document images, and automated checks: face match against the ID, liveness detection, and location and device signals as regulations require. Record calls with encryption, tamper-evident storage, strict access control, and retention per regulation. Queue customers to available agents with estimated wait times, handle reconnects without restarting verification, and track completion rate, call quality, average handling time, and fraud detected.

---

### Q3. Students in one region report constant buffering. How do you investigate and fix it?

**Answer**

Confirm with QoE data: compare rebuffer ratio, startup time, and delivered bitrate for that region against others, broken down by carrier, network type, CDN, device, and app version, and check when it started relative to releases or CDN changes. Typical causes: a CDN performing poorly in that region (high segment download times or errors), a carrier network issue, an ABR change that's too aggressive, or a ladder lacking low rungs for slow networks. Mitigations include steering that region to a better-performing CDN, adjusting ABR safety factors and starting quality for slow networks, adding lower rungs, enabling data-saver defaults, and encouraging downloads over Wi-Fi. Confirm the fix with the same metrics, and add regional QoE alerts.
