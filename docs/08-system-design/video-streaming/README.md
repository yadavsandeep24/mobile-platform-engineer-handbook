# Video Streaming

> **Volume 8 – System Design**
>
> *"The best video quality is the highest one that never stops."*

---

## 1. Introduction

EduVerse's 45-minute Biology lesson is watched by three students at the same time. One is on home Wi-Fi and wants a sharp 1080p picture. One is on a bus, where the mobile connection swings between 0.5 and 3 Mbps every few minutes. One wants to download the lesson tonight and watch it offline in a village with no signal.

If EduVerse simply served one 720p file, the student on Wi-Fi would get less than she could, the student on the bus would watch a spinner every few minutes, and everyone would spend 1.26 GB of data per hour.

Modern **video streaming** solves this with **adaptive bitrate streaming**: the video is encoded at several qualities, cut into short segments, and delivered through CDNs; the player measures the network and picks the best quality it can sustain, segment by segment. Around that core sit transcoding pipelines, DRM for paid content, offline downloads, live streaming, and quality-of-experience metrics.

For EduVerse, video is the product; for PayFlow, video appears in video-based customer verification (KYC). Either way, it's one of the most demanding workloads a mobile app handles — in bandwidth, battery, storage, and backend cost.

<!-- diagram: diagrams/01-problem.mmd -->
```mermaid
flowchart TB
    V["EduVerse lesson · 45 min"] --> W["student A · home Wi-Fi<br/>wants sharp 1080p"]
    V --> M["student B · 3G on a bus<br/>bandwidth swings 0.5–3 Mbps"]
    V --> O["student C · offline later<br/>wants a download"]
    M --> G["goal: start fast, never stall,<br/>best quality the network allows"]
```

### Learning Objectives

After completing this chapter, you will be able to:

* Explain adaptive bitrate streaming with HLS and DASH: ladders, segments, and playlists.
* Describe the pipeline from upload to transcoding, packaging, DRM, CDN, and player.
* Explain how players choose quality using throughput and buffer levels.
* Estimate bandwidth, CDN, and storage costs.
* Design offline downloads, live streaming, and DRM for mobile apps.
* Measure quality of experience: startup time, rebuffering, bitrate, and failures.

---

## 2. Why Did Video Streaming Evolve?

### From Downloads to Progressive Playback

Early internet video meant downloading a whole file before watching. **Progressive download** let playback start while the file downloaded, but the quality was fixed: one file, one bitrate, whatever the viewer's connection.

### Adaptive Streaming

In 2009 Apple introduced **HTTP Live Streaming (HLS)**, and in 2012 the industry standardized **MPEG-DASH**. Both use the same idea: encode the video at several bitrates, split each into short segments served as ordinary HTTP files, and let the player switch between bitrates at segment boundaries. Because segments are plain files, ordinary CDNs can cache and serve them at enormous scale.

### Mobile Made It Essential

Phones move between networks constantly, screens vary from small to large, and many users pay per gigabyte. Adaptive streaming lets each device get the best quality its network and screen justify — and lets apps offer data-saver modes and downloads.

> **Clarification:** **HLS** (`.m3u8` playlists) is required for streaming on Apple devices and widely supported elsewhere; **DASH** (`.mpd` manifests) is common on Android and the web. **CMAF** segments let one set of encoded files serve both.

<!-- diagram: diagrams/02-progressive-vs-adaptive.mmd -->
```mermaid
flowchart TB
    subgraph P["progressive MP4"]
        p1["one 720p file"] --> p2["stalls on slow networks<br/>wastes data on small screens"]
    end
    subgraph A["adaptive HLS / DASH"]
        a1["many renditions in<br/>short segments"] --> a2["player picks quality<br/>for each segment"]
    end
    P ~~~ A
```

---

## 3. Problem Statement

> **How can a service deliver video that starts quickly, rarely stalls, and looks as good as each viewer's network and device allow — at manageable cost, with content protection and offline support?**

### EduVerse

Thousands of hours of recorded lessons, live classes with tens of thousands of students, offline downloads, paid courses that need DRM, and students on slow, expensive mobile data.

### PayFlow

Video KYC calls between customers and verification agents: low latency, recorded for audit, working on modest connections.

### Engineering Challenge

| Application     | Video need | Key constraint |
| --------------- | ---------- | -------------- |
| Messaging App | Video messages, calls | Upload speed, real-time latency |
| Video Streaming | VOD catalog, live events | CDN cost, ABR quality |
| FinTech App | Video KYC | Sub-second latency, audit recording |
| EdTech App | Lessons, live classes, downloads | Slow networks, DRM, data cost |
| AI Assistant | Generated explainer videos | Processing time, captions |

Engineers must decide:

* Which renditions to encode, and with which codecs?
* VOD, live with a few seconds of delay, or real-time interactive?
* How to protect paid content without breaking offline viewing?
* Which metrics define a good viewing experience?

---

## 4. Internal Working

### The Pipeline

<!-- diagram: diagrams/03-pipeline.mmd -->
```mermaid
flowchart TB
    U["teacher uploads lesson"] --> T["transcode → bitrate ladder"]
    T --> S["segment · 4 s chunks"]
    S --> P["package · HLS + DASH (CMAF)"]
    P --> E["encrypt · DRM for paid courses"]
    E --> C["origin storage → CDN"]
    C --> Pl["player on device"]
```

1. **Upload:** the source file goes to object storage (often via pre-signed URLs, so uploads bypass app servers).
2. **Transcode:** a job encodes the source into a **bitrate ladder** — several resolutions and bitrates, typically H.264 for compatibility and HEVC or AV1 for efficiency on supported devices.
3. **Segment and package:** each rendition is cut into segments of a few seconds and described by playlists (HLS) or manifests (DASH).
4. **Encrypt:** paid content is encrypted; keys are released only through DRM licenses.
5. **Deliver:** segments live in origin storage and are served by CDNs.
6. **Play:** the player fetches playlists, then segments, choosing quality as it goes.

### The Bitrate Ladder

<!-- diagram: diagrams/04-ladder.mmd -->
```mermaid
flowchart TB
    L1["1080p · 5,000 kbps · 2.25 GB/h"] --> L2["720p · 2,800 kbps · 1.26 GB/h"]
    L2 --> L3["480p · 1,400 kbps · 630 MB/h"]
    L3 --> L4["360p · 800 kbps · 360 MB/h"]
    L4 --> L5["240p · 400 kbps · 180 MB/h"]
```

The ladder's rungs balance quality against data. Content-aware (per-title) encoding adjusts rungs per video: a lecture with a static slide needs far fewer bits than a fast-moving lab demonstration.

### Playlists and Segments

<!-- diagram: diagrams/05-playlists.mmd -->
```mermaid
flowchart TB
    M["master.m3u8"] --> R1["720p/index.m3u8"]
    M --> R2["480p/index.m3u8"]
    M --> R3["360p/index.m3u8"]
    R2 --> S1["seg_001.m4s · 4 s"]
    R2 --> S2["seg_002.m4s · 4 s"]
    R2 --> S3["…"]
```

The player first downloads the **master playlist** listing renditions, then one rendition's **media playlist** listing its segments, then the segments themselves. Switching quality means continuing with the next segment from a different rendition's list.

### Adaptive Bitrate (ABR) Selection

Before each segment, the player decides which rendition to fetch:

* **Throughput-based:** estimate bandwidth from recent segment downloads (often a moving average) and pick the highest bitrate below a safety fraction of it.
* **Buffer-based:** pick quality from how many seconds of video are already buffered — a full buffer can afford higher quality; a draining buffer must step down.
* **Hybrid:** combine both, and abandon a slow download mid-segment if the buffer is at risk.

<!-- diagram: diagrams/06-abr-loop.mmd -->
```mermaid
flowchart TB
    D["download segment"] --> M["measure throughput"]
    M --> E["update estimate · EWMA"]
    E --> B["check buffer level"]
    B --> C["choose next rendition<br/>≤ 80% of estimate · step down if buffer low"]
    C --> D
```

<!-- diagram: diagrams/07-buffer.mmd -->
```mermaid
flowchart TB
    Dl["downloads add 4 s per segment"] --> Buf["buffer · seconds of video ready"]
    Buf --> Play["playback drains 1 s per second"]
    Buf --> Low{"buffer empty?"}
    Low -->|"yes"| St["stall · spinner"]
    Low -->|"no"| Ok["smooth playback"]
```

### DRM

Paid courses are encrypted. To play, the player requests a **license** from a DRM server — FairPlay on Apple platforms, Widevine on Android — which checks that the student is entitled and that the device is allowed, then returns keys held in secure hardware where available. Offline downloads use **persistent licenses** with expiry, so downloaded lessons stop playing when a subscription ends.

<!-- diagram: diagrams/10-drm.mmd -->
```mermaid
flowchart TB
    Pl["player loads encrypted segments"] --> L["requests license from DRM server"]
    L --> A{"student enrolled<br/>and device allowed?"}
    A -->|"yes"| K["license with keys<br/>stored in secure hardware"]
    A -->|"no"| D["denied"]
    K --> Play["decrypt and play"]
```

### Live Streaming

Live video is encoded in real time and segments are published as they're produced. Latency depends on the protocol:

<!-- diagram: diagrams/11-latency.mmd -->
```mermaid
flowchart TB
    W["WebRTC · under 1 s<br/>interactive · costly at scale"] --> LL["low-latency HLS / DASH · ~2–5 s<br/>large audiences"]
    LL --> H["standard HLS · ~10–30 s<br/>cheapest · most compatible"]
```

Lectures with Q&A over chat can use low-latency HLS (a few seconds). Truly interactive sessions — a teacher calling on a student, or a video KYC call — need WebRTC, with sub-second latency but more expensive infrastructure per viewer.

---

## 5. Stream Representation

### An HLS Master Playlist

```
#EXTM3U
#EXT-X-STREAM-INF:BANDWIDTH=800000,RESOLUTION=640x360,CODECS="avc1.4d401e,mp4a.40.2"
360p/index.m3u8
#EXT-X-STREAM-INF:BANDWIDTH=1400000,RESOLUTION=854x480,CODECS="avc1.4d401f,mp4a.40.2"
480p/index.m3u8
#EXT-X-STREAM-INF:BANDWIDTH=2800000,RESOLUTION=1280x720,CODECS="avc1.4d401f,mp4a.40.2"
720p/index.m3u8
```

### The Ladder Used in This Chapter

| Rendition | Video bitrate | Data per hour |
| --------- | ------------: | ------------: |
| 240p | 400 kbps | 180 MB |
| 360p | 800 kbps | 360 MB |
| 480p | 1,400 kbps | 630 MB |
| 720p | 2,800 kbps | 1.26 GB |
| 1080p | 5,000 kbps | 2.25 GB |

Data per hour = bitrate × 3,600 s ÷ 8 bits per byte. These are representative values; real ladders depend on codec and content.

### Segment Length

Short segments (2–4 s) let the player adapt quickly and start faster; longer segments (6–10 s) compress slightly better and mean fewer requests. VOD often uses 4–6 s; low-latency live uses shorter segments or partial segments.

---

## 6. Step-by-Step Execution

A student on a bus watches the lesson with 4-second segments. The player's rule: choose the highest rendition at or below 80% of a smoothed throughput estimate (new estimate = 0.7 × old + 0.3 × latest measurement), never step up while the buffer holds less than 8 s, and step down if it falls below 4 s.

<!-- diagram: diagrams/08-abr-trace.mmd -->
```mermaid
flowchart TB
    S1["segs 1–3 · 360p · ~3 Mbps · buffer builds to 10 s"] --> S2["seg 4 · 480p · 6 Mbps measured"]
    S2 --> S3["segs 5–6 · 720p · network drops to 1.2 Mbps"]
    S3 --> S4["seg 7 · 720p at 0.9 Mbps · takes 12 s<br/>buffer runs out → 2.3 s stall"]
    S4 --> S5["seg 8 · down to 480p · recovers"]
```

**Step 1 — start:** The player starts at 360p to begin quickly. Segment 1 (3.2 Mb) downloads at 3 Mbps in about 1.1 s; playback starts with 4 s buffered.

**Step 2 — build buffer:** Segments 2–3 stay at 360p while the buffer grows to about 10 s; the throughput estimate is about 3.2 Mbps.

**Step 3 — step up:** With 80% of the estimate at about 2.55 Mbps and a healthy buffer, segment 4 comes at 480p; it downloads fast (6 Mbps measured), so segment 5 steps up to 720p.

**Step 4 — the tunnel:** Throughput drops to 1.2 Mbps. Segment 6 at 720p (11.2 Mb) takes over 9 s, draining the buffer from about 15 s to 10 s. The smoothed estimate (~3.7 Mbps) still says 720p is affordable, so the player stays there.

**Step 5 — stall:** Segment 7 downloads at 0.9 Mbps and takes about 12.4 s. The buffer runs out after about 10 s, and playback **stalls for about 2.3 s**.

**Step 6 — recover:** The estimate falls and the buffer is low, so segment 8 drops to 480p; it arrives in about 2.2 s. When the network improves, the player climbs back to 720p.

**Lesson:** a throughput average reacts too slowly to sudden drops. Production ABR algorithms add buffer-based rules and **abandon** a segment download that's taking too long, refetching it at a lower rung — which here would have avoided the stall at the cost of a few seconds of lower quality.

---

## 7. Bandwidth and Cost

### Per Viewer

At 720p, one viewer uses about 1.26 GB per hour; at 360p, 360 MB. For students on prepaid data plans, a data-saver mode that caps quality at 360p or 480p cuts usage by two-thirds or more.

### At Scale

| Scenario | Bandwidth |
| -------- | --------: |
| 100,000 concurrent viewers × 2 Mbps average | 200 Gbps from the CDN |
| One live class, 50,000 students × 1.4 Mbps | 70 Gbps |

CDN egress is usually the largest video cost. Levers: efficient codecs (HEVC, AV1) on supporting devices, per-title encoding, sensible default quality, and high CDN hit rates — easy for VOD, because segments are immutable files cached with long lifetimes ([Caching](../caching/README.md)).

<!-- diagram: diagrams/09-cdn.mmd -->
```mermaid
flowchart TB
    P["player requests seg_042.m4s"] --> E["nearest CDN edge"]
    E -->|"hit · most requests"| P2["served in milliseconds"]
    E -->|"miss"| S["origin shield"]
    S --> O["origin storage"]
```

### Startup Time

Startup requires the playlist(s), possibly a DRM license, and at least one segment. Techniques: start at a lower rendition, keep playlists small and cached, prefetch the first segment of the next lesson, and fetch the license in parallel.

---

## 8. Storage

| Data | Estimate | Notes |
| ---- | -------- | ----- |
| All renditions per hour of content | 10.4 Mbps total ≈ 4.7 GB | Five rungs from the ladder |
| 10,000-hour library | ≈ 47 TB | Plus source files and extra codecs |
| A downloaded 45-minute lesson at 480p | ≈ 470 MB | On the student's device |

On devices, downloads are user-managed: show sizes before downloading, let students pick quality, download on Wi-Fi by default, and resume interrupted downloads segment by segment. Downloads belong in app storage, not cache directories, and they're governed by DRM license expiry for paid content ([Offline Sync](../offline-sync/README.md)).

---

## 9. Advantages and Risks

**Advantages of adaptive streaming:**

* Plays on any network, with quality following bandwidth.
* Fast startup with low initial renditions.
* CDN-friendly: segments are ordinary, immutable HTTP files.
* One pipeline serves phones, tablets, TVs, and the web.

**Risks:**

* **Poor ABR tuning** — stalls from overly optimistic choices, or needlessly low quality from pessimistic ones.
* **Bad ladders** — missing low rungs for slow networks, wasteful high rungs for static content.
* **CDN cost** — runaway egress without codec and quality controls.
* **DRM failures** — license errors that block paying users, especially offline.
* **Device fragmentation** — codec and DRM support varies by device and OS version.
* **Battery and data** — high bitrates and background prefetching drain both.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

```kotlin
data class Rendition(val label: String, val kbps: Int)

/** Throughput + buffer rule from Section 6. Renditions sorted by ascending bitrate. */
class AbrController(
    private val ladder: List<Rendition>,
    private val safety: Double = 0.8,
    private val alpha: Double = 0.3,
) {
    private var estimateKbps: Double? = null
    var current = 1
        private set

    fun onSegmentDownloaded(measuredKbps: Double, bufferSeconds: Double): Rendition {
        estimateKbps = estimateKbps?.let { (1 - alpha) * it + alpha * measuredKbps } ?: measuredKbps
        val affordable = ladder.indexOfLast { it.kbps <= safety * estimateKbps!! }.coerceAtLeast(0)
        current = when {
            bufferSeconds < 4 -> minOf(affordable, current - 1).coerceAtLeast(0)   // emergency step down
            bufferSeconds < 8 && affordable > current -> current                   // no step up on thin buffer
            else -> affordable
        }
        return ladder[current]
    }
}

fun main() {
    val ladder = listOf(Rendition("240p", 400), Rendition("360p", 800), Rendition("480p", 1400),
        Rendition("720p", 2800), Rendition("1080p", 5000))
    val abr = AbrController(ladder)
    val samples = listOf(3000.0 to 4.0, 3200.0 to 7.0, 3500.0 to 10.1, 6000.0 to 13.2, 900.0 to 3.0)
    println(samples.map { (kbps, buffer) -> abr.onSegmentDownloaded(kbps, buffer).label })
    // [360p, 360p, 480p, 720p, 480p]
}
```

What happens internally:

* The exponentially weighted estimate smooths noisy measurements; `alpha` controls how fast it reacts.
* The safety factor leaves headroom for fluctuations, and the buffer rules stop risky upgrades and force downgrades when a stall is near.
* Real players (Media3 ExoPlayer, AVPlayer) implement more sophisticated versions; this logic is useful for custom players, simulations, and understanding tuning parameters.

---

## 11. Dart Example

```dart
import 'dart:math' as math;

/// Bandwidth estimator: EWMA over segment downloads, weighting larger downloads more.
class BandwidthEstimator {
  BandwidthEstimator({this.halfLifeBytes = 2 * 1024 * 1024});
  final double halfLifeBytes;      // after this many bytes, an old estimate counts half
  double? _kbps;

  double? get kbps => _kbps;

  void addSample({required int bytes, required Duration elapsed}) {
    if (elapsed.inMicroseconds <= 0 || bytes <= 0) return;
    final sampleKbps = bytes * 8 / 1000 / (elapsed.inMicroseconds / 1e6);
    final current = _kbps;
    if (current == null) {
      _kbps = sampleKbps;
      return;
    }
    final weight = 1 - math.pow(0.5, bytes / halfLifeBytes);   // bigger downloads move it more
    _kbps = current + weight * (sampleKbps - current);
  }
}

void main() {
  final est = BandwidthEstimator();
  est.addSample(bytes: 400000, elapsed: const Duration(milliseconds: 1067));   // ≈ 3,000 kbps
  est.addSample(bytes: 1400000, elapsed: const Duration(milliseconds: 9333));  // ≈ 1,200 kbps
  print(est.kbps!.round());   // 2333 — pulled toward the larger, slower download
}
```

* Weighting by bytes means a large segment downloaded slowly counts more than a tiny fast one — closer to how real bandwidth behaves.
* Feeding this estimate into the selection rule from the Kotlin example gives a complete, testable ABR policy.

---

## 12. Android Example

```kotlin
import android.content.Context
import android.net.ConnectivityManager
import android.net.NetworkCapabilities
import androidx.media3.common.MediaItem
import androidx.media3.exoplayer.ExoPlayer

/** Plays an HLS lesson, capping quality on metered networks (data saver). */
fun createLessonPlayer(context: Context, hlsUrl: String, dataSaver: Boolean): ExoPlayer {
    val player = ExoPlayer.Builder(context).build()

    val cm = context.getSystemService(ConnectivityManager::class.java)
    val metered = cm.getNetworkCapabilities(cm.activeNetwork)
        ?.hasCapability(NetworkCapabilities.NET_CAPABILITY_NOT_METERED) != true

    if (dataSaver || metered) {
        player.trackSelectionParameters = player.trackSelectionParameters
            .buildUpon()
            .setMaxVideoSizeSd()             // cap at SD (≈ 480p) to save data
            .build()
    }

    player.setMediaItem(MediaItem.fromUri(hlsUrl))   // master playlist; ABR handled by Media3
    player.prepare()
    return player
}
```

* Media3 ExoPlayer handles HLS and DASH, adaptive selection, buffering, and Widevine DRM; the app sets policy through track selection parameters.
* Capping quality on metered networks respects users' data plans; a settings toggle lets students choose.
* Release the player in `onStop` or when the screen leaves composition to free decoders and network resources.

---

## 13. Flutter Example

```dart
import 'package:flutter/foundation.dart';

/// Computes quality-of-experience metrics from player events (from any player plugin).
class QoeTracker extends ChangeNotifier {
  DateTime? _requestedAt, _stallStartedAt, _playStartedAt;
  Duration startupTime = Duration.zero, stallTime = Duration.zero, watchTime = Duration.zero;
  int stalls = 0;

  void onPlayRequested(DateTime t) => _requestedAt = t;

  void onFirstFrame(DateTime t) {
    if (_requestedAt != null) startupTime = t.difference(_requestedAt!);
    _playStartedAt = t;
    notifyListeners();
  }

  void onBufferingStart(DateTime t) {
    if (_playStartedAt == null) return;          // initial buffering counts as startup, not a stall
    _stallStartedAt = t;
    stalls++;
  }

  void onBufferingEnd(DateTime t) {
    if (_stallStartedAt == null) return;
    stallTime += t.difference(_stallStartedAt!);
    _stallStartedAt = null;
    notifyListeners();
  }

  void onPlaybackEnded(DateTime t) {
    if (_playStartedAt != null) watchTime = t.difference(_playStartedAt!) - stallTime;
    notifyListeners();
  }

  /// Share of time spent stalled while trying to watch.
  double get rebufferRatio {
    final total = watchTime + stallTime;
    return total == Duration.zero ? 0 : stallTime.inMilliseconds / total.inMilliseconds;
  }
}
```

* The tracker separates startup buffering from mid-playback stalls — they're different problems with different fixes.
* Rebuffer ratio (stall time ÷ total time) is the core smoothness metric; reported with network type and device class, it shows where ABR or the ladder needs work ([Observability](../observability/README.md)).
* Any Flutter player plugin that exposes buffering and playback events can feed it.

<!-- diagram: diagrams/12-qoe.mmd -->
```mermaid
flowchart TB
    Q["QoE"] --> S["startup time"]
    Q --> R["rebuffer ratio<br/>stall ÷ watch time"]
    S ~~~ B["average bitrate<br/>and switches"]
    R ~~~ F["playback failures"]
    Q --> B
    Q --> F
    B ~~~ E["exits before start"]
    Q --> E
```

---

## 14. iOS Example

```swift
import AVFoundation
import Network

final class LessonPlayer {
    let player = AVPlayer()
    private let monitor = NWPathMonitor()
    private var observation: NSKeyValueObservation?

    func play(url: URL) {
        let item = AVPlayerItem(url: url)                  // HLS master playlist
        item.preferredForwardBufferDuration = 20           // seconds to buffer ahead
        observation = item.observe(\.isPlaybackLikelyToKeepUp) { item, _ in
            print("likely to keep up: \(item.isPlaybackLikelyToKeepUp)")   // feed QoE metrics
        }
        monitor.pathUpdateHandler = { [weak item] path in
            // Data saver on cellular / expensive networks: cap around 480p.
            item?.preferredPeakBitRate = path.isExpensive ? 1_400_000 : 0   // 0 = no limit
        }
        monitor.start(queue: .main)
        player.replaceCurrentItem(with: item)
        player.play()
    }

    deinit { monitor.cancel() }
}
```

* AVPlayer performs HLS adaptive streaming natively; `preferredPeakBitRate` caps the renditions it chooses, and `NWPathMonitor` reports whether the current network is expensive (cellular or a personal hotspot).
* `isPlaybackLikelyToKeepUp` and access logs (`item.accessLog()`) provide stall and bitrate information for QoE reporting.
* Paid lessons use FairPlay through `AVContentKeySession`, and offline downloads use `AVAssetDownloadURLSession` with persistent keys.

---

## 15. React Native Example

```ts
import { useCallback, useRef } from 'react';

type Report = (m: { name: 'video_qoe'; startup_ms: number; stalls: number; stall_ms: number; rendition: string }) => void;

/** Wires player callbacks (e.g. from a video component's onLoadStart/onBuffer/onEnd props) into QoE metrics. */
export function useVideoQoe(report: Report) {
  const t = useRef({ requested: 0, started: 0, stallStart: 0, stalls: 0, stallMs: 0, rendition: 'unknown' });

  const onLoadStart = useCallback(() => { t.current.requested = performance.now(); }, []);
  const onReadyForDisplay = useCallback(() => { t.current.started = performance.now(); }, []);
  const onBuffer = useCallback(({ isBuffering }: { isBuffering: boolean }) => {
    const s = t.current;
    if (!s.started) return;                                  // startup buffering isn't a stall
    if (isBuffering) { s.stallStart = performance.now(); s.stalls++; }
    else if (s.stallStart) { s.stallMs += performance.now() - s.stallStart; s.stallStart = 0; }
  }, []);
  const onBandwidthUpdate = useCallback((label: string) => { t.current.rendition = label; }, []);
  const onEnd = useCallback(() => {
    const s = t.current;
    report({
      name: 'video_qoe',
      startup_ms: Math.round(s.started - s.requested),
      stalls: s.stalls,
      stall_ms: Math.round(s.stallMs),
      rendition: s.rendition,
    });
  }, [report]);

  return { onLoadStart, onReadyForDisplay, onBuffer, onBandwidthUpdate, onEnd };
}
```

* Video components in React Native (such as `react-native-video`) wrap ExoPlayer and AVPlayer and expose events like load start, buffering, and end; this hook converts them into one QoE event per playback.
* Using refs avoids re-rendering the player on every event; the metrics go to the app's batched telemetry queue.

---

## 16. FinTech Example

### Video KYC

PayFlow's video-based customer verification connects a customer and an agent in a live call: the agent checks identity documents and the customer's face. Requirements differ from lesson streaming:

* **Interactive latency** (under a second), so **WebRTC** rather than HLS.
* **Works on modest connections**: adaptive video resolution, audio prioritized over video.
* **Recorded and stored securely** for audit, with access controls and retention rules set by regulation.
* **Liveness and fraud checks** (detecting replayed or manipulated video) on the server.

### Merchant Video

Merchant onboarding tutorials and product videos are ordinary VOD: HLS from a CDN with a small ladder.

---

## 17. EdTech Example

| EduVerse video feature | Design |
| ---------------------- | ------ |
| Recorded lessons | HLS/DASH ladder with low rungs (240p, 360p) for slow networks |
| Data saver | Cap at 360p/480p on cellular; user setting |
| Live classes | Low-latency HLS for large classes; WebRTC for small interactive groups |
| Offline downloads | Chosen quality, Wi-Fi by default, resumable, DRM persistent licenses |
| Resume position | Synced across devices with max-position-wins |
| Playback speed | 1.25×–2× with pitch correction — a favorite for revision |

---

## 18. AI Example

* **Captions and transcripts.** Speech recognition generates captions in multiple languages, improving accessibility and enabling search inside lessons.
* **Chapters and summaries.** Models segment long lectures into chapters and write summaries, helping students jump to what they need.
* **Content-aware encoding.** Machine learning predicts how many bits each scene needs, producing per-title ladders that save bandwidth without visible quality loss.
* **On-device enhancement.** Some devices upscale lower renditions with neural networks, letting students on slow networks watch lower bitrates that still look acceptable.

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing a global video platform, you would use per-title encoding and efficient codecs to control CDN egress. |
| **Stripe** | If designing identity verification with video, you would use real-time protocols and store recordings under strict access control. |
| **Razorpay** | If designing merchant tutorials, you would serve a small HLS ladder from a CDN. |
| **PhonePe** | If designing in-app help videos, you would default to low renditions on cellular networks. |
| **Physics Wallah** | If designing lecture delivery for students on slow networks, you would include 240p and 360p rungs and a data-saver mode. |
| **Teachmint** | If designing live classes, you would choose low-latency HLS for large audiences and WebRTC for small interactive groups. |
| **Adyen** | If designing in-store training content, you would allow offline downloads with license expiry. |

---

## 20. Architecture Insight

A Staff Engineer designs video around **quality of experience per network and device** — and cost per hour watched.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| ABR | Aggressive — higher quality, more stalls | Conservative — fewer stalls, lower quality |
| Segments | Short — faster adaptation, more requests | Long — better compression, slower reaction |
| Codecs | H.264 only — universal | HEVC / AV1 — smaller files, device-dependent |
| Live latency | WebRTC — interactive, costly | HLS — scalable, delayed |
| Protection | DRM — protects revenue, adds failure modes | Signed URLs — simpler, weaker |

How experienced teams apply this:

* **Design the ladder for real users**, including low rungs for slow networks.
* **Measure QoE** (startup, rebuffer ratio, bitrate, failures) by network type, device, and region.
* **Tune ABR from data**, including download abandonment.
* **Give users control** over data use and downloads.
* **Track CDN egress per hour watched** and optimize codecs and defaults.

Experienced engineers ask:

> "For our slowest 10% of students, what does this lesson look like — and does it ever stop?"

---

## 21. Design Decision Lab

**Scenario:** EduVerse currently serves each lesson as a single 720p MP4 file. Students on slow networks complain about constant buffering; others complain about data usage.

**Should the team:**

* **Option A** — Keep one MP4 per lesson but re-encode it at 480p to reduce buffering and data?
* **Option B** — Move to adaptive streaming: encode a five-rung ladder (240p–1080p) packaged as HLS/DASH with 4-second segments, served from a CDN, with a data-saver setting?

<!-- diagram: diagrams/13-format-decision.mmd -->
```mermaid
flowchart TB
    Start["lessons for students on<br/>2G to Wi-Fi"] --> A
    Start --> B
    subgraph A["Option A — one 720p MP4"]
        A1["simple encode"] --> A2["stalls on slow networks<br/>1.26 GB per hour for everyone"]
    end
    subgraph B["Option B — HLS/DASH ladder"]
        B1["5 renditions · 4 s segments"] --> B2["plays everywhere<br/>quality follows bandwidth"]
    end
    A ~~~ B
    B --> Pick["Choose B"]
```

**Discussion:** Option A is a compromise that fails everyone a little: students on very slow networks (below ~1.4 Mbps) still stall, students on Wi-Fi and tablets get a softer picture, and every viewer downloads 630 MB per hour regardless of need. There's no way to adapt when the network changes mid-lesson.

Option B lets each player choose per segment: the student on the bus drops to 360p or 240p in a tunnel and climbs back afterwards; the student on Wi-Fi gets 1080p; data-saver users cap their usage. Storage grows (about 4.7 GB per content hour for all rungs), but it's cheap compared with the improvement in completion rates, and immutable segments cache efficiently on the CDN. The same packaging supports DRM and offline downloads.

Production apps choose **Option B**.

---

## Further Study

| Resource | Description |
| -------- | ----------- |
| [Interview Questions](./interview.md) | 18 questions with model answers |
| [Homework](./homework.md) | 5 exercises with solutions |
| [Revision Sheet](./revision.md) | One-page concept summary |
| [Cheat Sheet](./cheatsheet.md) | Quick-reference tables |

---

## Chapter Summary

* Adaptive streaming encodes video into a bitrate ladder of short segments; the player chooses quality per segment.
* HLS and DASH describe renditions in playlists or manifests; CMAF segments can serve both.
* The pipeline is upload → transcode → segment → package → encrypt → CDN → player.
* ABR combines throughput estimates and buffer levels; throughput-only rules react slowly and can stall.
* Bandwidth and CDN egress dominate cost; codecs, ladders, and sensible defaults control it.
* DRM licenses protect paid content, including offline downloads with persistent, expiring licenses.
* Live latency ranges from WebRTC (sub-second) to standard HLS (tens of seconds); QoE metrics guide tuning.

**Next chapters:** [Caching](../caching/README.md) · [Offline Sync](../offline-sync/README.md) · [Payment System](../payment-system/README.md)
