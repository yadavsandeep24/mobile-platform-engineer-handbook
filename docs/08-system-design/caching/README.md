# Caching

> **Volume 8 – System Design**
>
> *"The fastest request is the one you never send."*

---

## 1. Introduction

Every time a student opens EduVerse, the home screen requests the course catalog. The request takes about 800 ms on a typical mobile connection, returns 300 KB, and — almost every time — returns exactly what it returned an hour ago. The catalog changes a few times a day.

Multiply that by millions of app opens and the waste is enormous: users wait, data plans drain, batteries spend energy on the radio, and servers do the same work over and over.

A **cache** stores the result of an expensive operation so later requests can reuse it. Caches exist at every layer: the CPU caches memory ([Chapter 2](../../01-computer-science-foundations/02-cpu-cache/README.md)), the app caches decoded images in memory, HTTP responses are cached on disk, CDNs cache files near users, servers cache database results in Redis, and databases cache pages in RAM.

Caching is the most powerful performance and scalability tool there is — and the source of some of the hardest bugs. The famous joke says there are only two hard things in computer science: cache invalidation and naming things. This chapter is about getting the first one right.

<!-- diagram: diagrams/01-layers.mmd -->
```mermaid
flowchart TB
    U["screen asks for courses"] --> M["in-memory cache · ~µs"]
    M -->|"miss"| D["on-device disk / HTTP cache · ~ms"]
    D -->|"miss"| C["CDN edge · ~20 ms"]
    C -->|"miss"| S["server cache · Redis"]
    S -->|"miss"| DB["database"]
```

### Learning Objectives

After completing this chapter, you will be able to:

* Place caches at the right layers: in-memory, on-device disk, HTTP, CDN, and server.
* Use cache-aside, read-through, write-through, write-back, and write-around patterns.
* Choose eviction policies and TTLs, and invalidate caches correctly.
* Use HTTP caching headers, ETags, and stale-while-revalidate.
* Prevent cache stampedes and privacy leaks.
* Calculate how hit rate drives latency and origin load.

---

## 2. Why Was Caching Invented?

### The Problem: Fast Storage Is Small, Big Storage Is Slow

From the earliest computers, fast memory has been expensive and small while large storage has been slow. In the 1960s, IBM's System/360 Model 85 introduced a small, fast cache memory in front of main memory — exploiting the fact that programs reuse recently used data (**temporal locality**) and nearby data (**spatial locality**).

### The Same Idea at Every Scale

The pattern repeats everywhere: keep a small, fast copy of data that is likely to be needed again, close to where it's used.

| Layer | Slow source | Fast copy |
| ----- | ----------- | --------- |
| CPU | Main memory | L1/L2/L3 caches |
| App | Network | In-memory and disk caches |
| Internet | Origin server | CDN edge |
| Backend | Database | Redis / Memcached |
| Database | Disk | Buffer pool in RAM |

### The Price: Staleness

A cache is a copy, and copies go out of date. Every caching decision answers one question: **how stale may this data be, and who decides when it's replaced?**

> **Clarification:** A cache is **disposable**: losing it makes things slower, never wrong. Data that must survive — an offline outbox, unsynced notes — isn't a cache; it's storage ([Offline Sync](../offline-sync/README.md)).

---

## 3. Problem Statement

> **How can a system reuse previous results to cut latency, bandwidth, and server load — without serving data that is wrong, stale beyond what users accept, or private to someone else?**

### EduVerse

The course catalog, thumbnails, lesson metadata, timetable, and video segments — mostly read-heavy and slowly changing.

### PayFlow

Merchant configuration, exchange rates, bank lists, and logos can be cached; balances, payment status, and anything personal need great care.

### Engineering Challenge

| Application     | Cache | Acceptable staleness |
| --------------- | ----- | -------------------- |
| Messaging App | Avatars, chat list | Minutes for avatars; seconds for the list |
| Video Streaming | Video segments on CDN | Immutable — cache forever |
| FinTech App | FX rates | Seconds to minutes, always labeled "as of" |
| EdTech App | Course catalog | Minutes to hours |
| AI Assistant | Answers to repeated questions | Until the content changes |

Engineers must decide:

* Which layer should cache this, and for how long?
* What's in the cache key?
* How does the cache learn the data changed?
* Is the response the same for every user, or private?

---

## 4. Internal Working

### Reading Patterns

* **Cache-aside (lazy loading):** the application checks the cache; on a miss it loads from the source and stores the result. Simple and the most common.
* **Read-through:** the cache itself loads missing entries from the source (the application only talks to the cache).

<!-- diagram: diagrams/02-cache-aside.mmd -->
```mermaid
flowchart TB
    R["get course 42"] --> C{"in cache?"}
    C -->|"hit"| H["return cached value"]
    C -->|"miss"| L["load from database"]
    L --> P["put in cache with TTL"]
    P --> H2["return value"]
```

### Writing Patterns

| Pattern | How | Trade-off |
| ------- | --- | --------- |
| Write-through | Write to cache and source together | Consistent; every write pays both costs |
| Write-back (write-behind) | Write to cache now, source later | Fast writes; data loss if the cache dies first |
| Write-around | Write to source, invalidate the cache entry | Avoids filling the cache with rarely read data |

<!-- diagram: diagrams/03-write-strategies.mmd -->
```mermaid
flowchart TB
    W["write"] --> T["write-through<br/>cache + store together<br/>consistent, slower writes"]
    W --> B["write-back<br/>cache now, store later<br/>fast, risk of loss"]
    W --> A["write-around<br/>store only, evict cache entry<br/>avoids caching cold data"]
```

### Eviction

Caches are bounded. When full, an eviction policy picks what to drop: **LRU** (least recently used, the usual default — [HashMap §21](../../02-data-structures/09-hashmap/README.md#21-design-decision-lab)), **LFU** (least frequently used), or **size-aware** policies that count bytes. Independently, a **TTL** (time to live) expires entries after a fixed age.

<!-- diagram: diagrams/04-eviction.mmd -->
```mermaid
flowchart TB
    E["cache full"] --> L["LRU<br/>drop least recently used"]
    E --> F["LFU<br/>drop least frequently used"]
    L ~~~ S["size-aware<br/>drop by bytes"]
    F ~~~ X["TTL<br/>drop when expired"]
    E --> S
    T["time passes"] --> X
```

### Invalidation

<!-- diagram: diagrams/05-invalidation.mmd -->
```mermaid
flowchart TB
    Ch["course price changes"] --> T["TTL<br/>stale until expiry"]
    Ch --> V["versioned key<br/>catalog:v42 → v43"]
    T ~~~ P["event purge<br/>'course 42 changed'"]
    Ch --> P
    T --> T2["simple · bounded staleness"]
    V --> V2["old entries never<br/>requested again"]
    P --> P2["fast · needs reliable events"]
```

| Strategy | How | Best for |
| -------- | --- | -------- |
| TTL | Entries expire after N seconds | Data where bounded staleness is fine |
| Versioned keys | Change the key when content changes (`catalog:v43`, hashed filenames) | Static assets, immutable content |
| Event-based purge | Publish a change event; caches delete the entry | Data that must update quickly |
| Validation | Ask the source "has it changed?" (ETag) | Large responses that change rarely |

### HTTP Caching

HTTP has caching built in, and the app's HTTP client, the OS, and CDNs all honor it:

* `Cache-Control: max-age=300` — fresh for 5 minutes; no request needed.
* `stale-while-revalidate=86400` — after that, a cache may serve the stale copy for up to a day while it revalidates in the background.
* `ETag` / `If-None-Match` — validate a stale copy; the server answers `304 Not Modified` with no body if it's unchanged.
* `public` / `private` / `no-store` — whether shared caches may store it at all.

<!-- diagram: diagrams/06-http-headers.mmd -->
```mermaid
flowchart TB
    R["response headers"] --> CC["Cache-Control: public, max-age=300,<br/>stale-while-revalidate=86400"]
    R --> ET["ETag: catalog-v42"]
    CC --> F["fresh for 5 min · serve stale up to a day<br/>while revalidating"]
    ET --> V["If-None-Match → 304 Not Modified"]
```

### Cache Stampedes

When a popular entry expires, every concurrent request misses at once and hits the source together — a **stampede** (or dog-pile). Defenses: **request coalescing** (one request refreshes; others wait for it), serving the stale value while one request refreshes, and adding random jitter to TTLs so entries don't all expire together.

<!-- diagram: diagrams/08-stampede.mmd -->
```mermaid
flowchart TB
    X["popular key expires"] --> M["10,000 requests miss<br/>at the same moment"]
    M --> Bad["all query the database"]
    X --> Co["coalesce: first miss refreshes<br/>others wait or get stale value"]
    Co --> Good["1 database query"]
```

---

## 5. Cache Entry Representation

| Field | Purpose |
| ----- | ------- |
| `key` | Uniquely identifies the response |
| `value` | The cached data (or bytes) |
| `storedAt` / `expiresAt` | Freshness |
| `staleUntil` | How long it may be served while revalidating |
| `etag` / `version` | Validator for conditional requests |
| `size` | For byte-bounded eviction |

### Key Design

Everything that changes the response must be part of the key. A catalog personalized by grade, translated by locale, and shaped by API version needs all three in its key — otherwise one user sees another's data, or an old app version parses a new format.

<!-- diagram: diagrams/10-key-design.mmd -->
```mermaid
flowchart TB
    K["cache key"] --> R["resource<br/>/courses/42"]
    K --> U["user or role<br/>if personalized"]
    R ~~~ L["locale<br/>hi-IN"]
    U ~~~ V["schema / app version<br/>v3"]
    K --> L
    K --> V
    L --> E["courses:42:hi-IN:v3"]
    V --> E
```

### Public vs Private

Shared caches (CDNs, proxies) must only store responses that are identical for every user. Anything personal — balances, profiles, payment history — must be `private` (device-only) or `no-store` (never cached). Getting this wrong leaks one user's data to another.

<!-- diagram: diagrams/11-public-private.mmd -->
```mermaid
flowchart TB
    R["response"] --> Q{"same for every user?"}
    Q -->|"yes · catalog, images"| P["Cache-Control: public<br/>CDN may cache"]
    Q -->|"no · balance, profile"| Pr["Cache-Control: private or no-store<br/>never in a shared cache"]
```

---

## 6. Step-by-Step Execution

EduVerse serves the catalog with `Cache-Control: max-age=300, stale-while-revalidate=86400` and an `ETag`. The app's cache honors it.

<!-- diagram: diagrams/07-swr-timeline.mmd -->
```mermaid
flowchart TB
    t0["0 min · miss → fetch 200 · cache v42"] --> t1["3 min · fresh hit · no request"]
    t1 --> t2["10 min · stale → show v42 instantly<br/>revalidate → 304 · still v42"]
    t2 --> t3["2 h · stale → show v42<br/>revalidate → 200 v43 · UI updates"]
    t3 --> t4["2 days · beyond stale window<br/>must fetch before showing"]
```

**Step 1 (0 min):** Cache empty → miss. The app shows a loading state, fetches the catalog (200 OK, 300 KB, ETag `v42`), stores it with `expiresAt = 5 min`, `staleUntil = 1 day`, and renders it.

**Step 2 (3 min):** The student reopens the app. The entry is **fresh** → render instantly from cache. **No network request.**

**Step 3 (10 min):** The entry is **stale but within the stale window** → render the cached catalog instantly, and in the background send `If-None-Match: v42`. The server replies **304 Not Modified** (no body). The app extends freshness for another 5 minutes.

**Step 4 (2 hours):** A teacher published a new course; the catalog is now `v43`. The app renders `v42` instantly, revalidates in the background, receives **200 OK** with `v43`, stores it, and updates the screen a moment later.

**Step 5 (2 days, app unused):** The entry is beyond the stale window. The app must fetch before trusting it — or show it clearly labeled as old if the device is offline.

The student sees an instant screen in steps 2–4; the network carries a full payload only twice.

---

## 7. Hit Rate and Latency

### Effective Latency

```
average latency = h × hit latency + (1 − h) × miss latency
```

With a 2 ms hit and a 200 ms miss:

<!-- diagram: diagrams/09-hit-rate.mmd -->
```mermaid
flowchart TB
    F["latency = h × 2 ms + (1 − h) × 200 ms"] --> A["h = 90% → 21.8 ms · origin 1,000 rps"]
    A --> B["h = 95% → 11.9 ms · origin 500 rps"]
    B --> C["h = 99% → 4.0 ms · origin 100 rps"]
    C --> N["of 10,000 rps total"]
```

| Hit rate | Average latency | Origin load (of 10,000 rps) |
| -------: | --------------: | --------------------------: |
| 50% | 101 ms | 5,000 rps |
| 80% | 41.6 ms | 2,000 rps |
| 90% | 21.8 ms | 1,000 rps |
| 95% | 11.9 ms | 500 rps |
| 99% | 4.0 ms | 100 rps |

### Why the Last Few Percent Matter

Origin load is proportional to the **miss rate**. Going from 90% to 99% hit rate looks like a 10% improvement but cuts origin traffic **tenfold**. That's why teams obsess over cache keys (fewer variants), TTLs (longer where safe), and warming popular entries.

### What Lowers Hit Rate

* Keys with needless variation (timestamps, random query parameters, full user agents).
* TTLs too short for how often data actually changes.
* Caches too small for the working set, causing constant eviction.
* Purging whole caches instead of the changed entries.

---

## 8. Memory and Storage Budgets

| Cache | Typical budget | Notes |
| ----- | -------------- | ----- |
| Decoded images in memory | A fraction of the app's heap (often ~1/8) | Count bytes, not entries; trim on memory warnings |
| HTTP disk cache | Tens to hundreds of MB | OS may clear the cache directory under storage pressure |
| CDN | Effectively large | Pay per byte served; set long TTLs on immutable assets |
| Server cache (Redis) | Sized to the working set | Eviction policy matters (e.g. `allkeys-lru`) |

On mobile, caches live in the platform's **cache directory** (`context.cacheDir`, `Caches/`), which the OS may purge — exactly right for disposable data. Data that must survive belongs in app storage or a database instead.

---

## 9. Advantages and Risks

**Advantages:**

* Dramatically lower latency — instant screens.
* Less bandwidth, battery, and data-plan use.
* Servers handle a fraction of the traffic.
* Apps keep working (with stale data) when the network or backend fails.

**Risks:**

* **Stale data** — users see old prices, scores, or statuses.
* **Invalidation bugs** — changes that never reach some caches.
* **Privacy leaks** — personal data stored in shared caches, or under keys missing the user.
* **Stampedes** — synchronized expiry overloading the source.
* **Memory pressure** — unbounded in-memory caches causing out-of-memory crashes.
* **Inconsistency** — different layers showing different versions at the same time.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

```kotlin
/** LRU cache with a per-entry time to live. [now] is injectable for tests. */
class TtlLruCache<K, V>(
    private val maxEntries: Int,
    private val ttlMillis: Long,
    private val now: () -> Long = System::currentTimeMillis,
) {
    private data class Entry<V>(val value: V, val expiresAt: Long)

    private val map = object : LinkedHashMap<K, Entry<V>>(16, 0.75f, true) {   // access order
        override fun removeEldestEntry(eldest: MutableMap.MutableEntry<K, Entry<V>>) = size > maxEntries
    }

    @Synchronized
    fun get(key: K): V? {
        val e = map[key] ?: return null
        if (now() >= e.expiresAt) { map.remove(key); return null }   // expired
        return e.value
    }

    @Synchronized
    fun put(key: K, value: V) { map[key] = Entry(value, now() + ttlMillis) }

    /** Cache-aside helper: returns the cached value or loads and stores it. */
    fun getOrLoad(key: K, load: () -> V): V = get(key) ?: load().also { put(key, it) }
}

fun main() {
    var t = 0L
    val rates = TtlLruCache<String, Double>(maxEntries = 2, ttlMillis = 60_000, now = { t })
    var loads = 0
    val fetch = { pair: String -> loads++; if (pair == "USD/INR") 83.1 else 90.2 }

    rates.getOrLoad("USD/INR") { fetch("USD/INR") }
    rates.getOrLoad("USD/INR") { fetch("USD/INR") }      // hit
    t = 61_000
    rates.getOrLoad("USD/INR") { fetch("USD/INR") }      // expired → reload
    println(loads)                                        // 2
}
```

What happens internally:

* `LinkedHashMap` in access order keeps the least recently used entry first; `removeEldestEntry` evicts it when the cache exceeds `maxEntries`.
* Each entry carries its own expiry, checked on read, so stale exchange rates are never returned.
* `@Synchronized` keeps it safe across threads; a production cache would also coalesce concurrent loads of the same key.

---

## 11. Dart Example

```dart
import 'dart:async';

/// Stale-while-revalidate: emits the cached value immediately, then the fresh one.
class SwrRepository<T> {
  SwrRepository(this._fetch, {this.maxAge = const Duration(minutes: 5)});
  final Future<T> Function() _fetch;
  final Duration maxAge;
  T? _value;
  DateTime? _fetchedAt;

  Stream<T> watch({DateTime Function()? clock}) async* {
    final now = (clock ?? DateTime.now)();
    final cached = _value;
    if (cached != null) yield cached;                                   // instant
    final fresh = _fetchedAt != null && now.difference(_fetchedAt!) < maxAge;
    if (cached != null && fresh) return;                                // no request needed
    try {
      final v = await _fetch();
      _value = v;
      _fetchedAt = now;
      if (v != cached) yield v;                                        // update only if changed
    } catch (_) {
      if (cached == null) rethrow;                                     // nothing to show
    }
  }
}

Future<void> main() async {
  var version = 42;
  final catalog = SwrRepository<String>(() async => 'catalog v$version');
  var t = DateTime(2026, 1, 1, 9);
  print(await catalog.watch(clock: () => t).toList());   // [catalog v42]
  t = t.add(const Duration(minutes: 3));
  print(await catalog.watch(clock: () => t).toList());   // [catalog v42]  (fresh, no fetch)
  version = 43;
  t = t.add(const Duration(minutes: 10));
  print(await catalog.watch(clock: () => t).toList());   // [catalog v42, catalog v43]
}
```

* A `StreamBuilder` listening to `watch()` renders the cached catalog immediately and rebuilds when the fresh one arrives.
* If the network fails, the user keeps seeing the cached value instead of an error screen.
* Persisting `_value` to disk (for example with a small database) makes the cache survive restarts.

---

## 12. Android Example

```kotlin
import android.content.Context
import android.net.ConnectivityManager
import okhttp3.Cache
import okhttp3.CacheControl
import okhttp3.OkHttpClient
import java.io.File

fun buildHttpClient(context: Context): OkHttpClient {
    val cache = Cache(File(context.cacheDir, "http"), maxSize = 50L * 1024 * 1024)   // 50 MB disk cache
    val connectivity = context.getSystemService(ConnectivityManager::class.java)

    return OkHttpClient.Builder()
        .cache(cache)                                   // honors Cache-Control, ETag, 304s
        .addInterceptor { chain ->
            val offline = connectivity.activeNetwork == null
            val request = if (offline) {
                chain.request().newBuilder().cacheControl(CacheControl.FORCE_CACHE).build()   // use any cached copy
            } else chain.request()
            chain.proceed(request)
        }
        .build()
}
```

* OkHttp's `Cache` stores responses on disk and applies HTTP caching rules automatically: fresh responses are served without a request, stale ones are revalidated with `If-None-Match`.
* When offline, `FORCE_CACHE` serves whatever is cached (or returns a `504` if nothing is), so screens still show content.
* The cache lives in `cacheDir`, which Android may clear under storage pressure — appropriate for disposable responses.

---

## 13. Flutter Example

```dart
import 'package:flutter/material.dart';

void configureImageCache() {
  final cache = PaintingBinding.instance.imageCache;
  cache.maximumSize = 200;                       // decoded images kept in memory
  cache.maximumSizeBytes = 100 << 20;            // 100 MB of decoded pixels
}

/// Warms the cache for the next screen's thumbnails so they appear instantly.
Future<void> prefetchThumbnails(BuildContext context, List<String> urls) async {
  for (final url in urls.take(12)) {
    await precacheImage(NetworkImage(url), context);
  }
}
```

* Flutter's `ImageCache` keeps **decoded** images in memory with an LRU policy; limiting bytes matters because a decoded 1080p image is several megabytes regardless of its compressed size.
* `precacheImage` decodes images before they're shown, so scrolling into the next row doesn't flash placeholders.
* Disk caching of network images typically comes from a package (such as `cached_network_image`) or from HTTP caching in the networking layer.

---

## 14. iOS Example

```swift
import Foundation
import UIKit

enum AppCaches {
    /// HTTP responses: 20 MB in memory, 200 MB on disk; honors Cache-Control and ETags.
    static let http = URLCache(memoryCapacity: 20 << 20, diskCapacity: 200 << 20,
                               directory: FileManager.default.urls(for: .cachesDirectory, in: .userDomainMask)
                                   .first?.appendingPathComponent("http"))

    /// Decoded images, evicted automatically under memory pressure.
    static let images: NSCache<NSURL, UIImage> = {
        let cache = NSCache<NSURL, UIImage>()
        cache.totalCostLimit = 80 << 20               // ~80 MB, cost = decoded byte size
        return cache
    }()

    static func store(_ image: UIImage, for url: URL) {
        let bytes = Int(image.size.width * image.scale * image.size.height * image.scale * 4)
        images.setObject(image, forKey: url as NSURL, cost: bytes)
    }
}

// At launch: URLCache.shared = AppCaches.http
```

* `URLCache` gives every `URLSession` request an HTTP cache that follows the server's headers.
* `NSCache` is thread-safe and evicts entries automatically when the system is low on memory; the cost is the decoded size (width × height × 4 bytes).
* Both live in the Caches directory, which iOS may purge when storage is low.

---

## 15. React Native Example

```ts
import { useEffect, useState } from 'react';

type Entry<T> = { value: T; fetchedAt: number };
const cache = new Map<string, Entry<unknown>>();
const inFlight = new Map<string, Promise<unknown>>();

/** Stale-while-revalidate hook with request deduplication. */
export function useSWR<T>(key: string, fetcher: () => Promise<T>, maxAgeMs = 5 * 60_000) {
  const cached = cache.get(key) as Entry<T> | undefined;
  const [data, setData] = useState<T | undefined>(cached?.value);

  useEffect(() => {
    let active = true;
    const entry = cache.get(key) as Entry<T> | undefined;
    if (entry) setData(entry.value);
    if (entry && Date.now() - entry.fetchedAt < maxAgeMs) return () => { active = false; };

    let p = inFlight.get(key) as Promise<T> | undefined;
    if (!p) {
      p = fetcher().finally(() => inFlight.delete(key));
      inFlight.set(key, p);
    }
    p.then((value) => {
      cache.set(key, { value, fetchedAt: Date.now() });
      if (active) setData(value);
    }).catch(() => { /* keep showing cached data */ });

    return () => { active = false; };        // ignore results after unmount or key change
  }, [key, fetcher, maxAgeMs]);

  return data;
}
```

* The first render uses cached data immediately; a background fetch updates it if it's stale.
* `inFlight` coalesces concurrent requests for the same key — ten components mounting together make one request.
* Libraries such as TanStack Query and SWR implement the same pattern with persistence, retries, and invalidation.

---

## 16. FinTech Example

### What PayFlow Caches

| Data | Cache? | How |
| ---- | ------ | --- |
| Bank list, logos, merchant config | Yes | CDN + device, long TTL, versioned |
| Exchange rates | Briefly | Short TTL, always shown "as of 14:32" |
| Balance | On device only | Shown with a timestamp; refreshed before any payment |
| Payment status | No (while pending) | Always ask the server; push updates |
| Auth tokens | Securely | Keychain / Keystore, never in HTTP caches |

### Rules

* Personal financial responses carry `Cache-Control: no-store` or `private` — never cached by a CDN.
* A cached value used for a **decision** (an FX rate in a quote) is re-validated on the server at execution time; the client cache is only for display.

---

## 17. EdTech Example

| EduVerse content | Caching approach |
| ---------------- | ---------------- |
| Course catalog | Stale-while-revalidate + ETag |
| Thumbnails | Memory LRU + disk cache; CDN with hashed URLs |
| Video segments | CDN, immutable, long max-age |
| Timetable | Device cache with "last updated" label |
| Downloaded lessons | Not a cache — durable offline storage ([Offline Sync](../offline-sync/README.md)) |

---

## 18. AI Example

* **Exact caches.** Identical prompts (same normalized question, same context, same model version) can reuse a stored answer — keyed by a hash of all inputs.
* **Semantic caches.** Questions that mean the same thing ("What's photosynthesis?" vs "Explain photosynthesis") can reuse an answer if their embeddings are similar enough. The threshold is a correctness trade-off: too loose returns wrong answers.
* **Prompt prefix caching.** Model providers and serving systems can cache the processing of a long shared prefix (system prompt, lesson text), cutting cost and latency for every request that reuses it.
* **Embedding caches.** Embeddings for unchanged documents are cached by content hash, so re-indexing only processes what changed.

<!-- diagram: diagrams/12-semantic-cache.mmd -->
```mermaid
flowchart TB
    Q["What is photosynthesis?"] --> E["embed question"]
    E --> S{"similar cached question<br/>cosine ≥ 0.95?"}
    S -->|"yes"| A["return cached answer"]
    S -->|"no"| L["call the model<br/>store question + answer"]
```

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing a feed, you would show cached content instantly and refresh it in the background with stale-while-revalidate. |
| **Stripe** | If designing a dashboard, you would mark financial responses `no-store` and cache only static assets on the CDN. |
| **Razorpay** | If designing checkout, you would cache bank lists and logos with versioned URLs and long TTLs. |
| **Cashfree** | If designing FX quotes, you would cache rates briefly for display and re-validate on the server at execution. |
| **Paytm** | If designing a passbook, you would cache recent entries on device with a clear "updated" timestamp. |
| **Physics Wallah** | If designing lecture delivery, you would serve immutable video segments from a CDN with long cache lifetimes. |
| **Teachmint** | If designing a timetable, you would keep the last good copy on device for offline viewing. |

---

## 20. Architecture Insight

A Staff Engineer chooses for each piece of data **how stale it may be**, then picks the layer and invalidation strategy to match.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Freshness | Short TTL — fresher, more load | Long TTL — faster, staler |
| Invalidation | TTL — simple | Events / versioned keys — precise, more moving parts |
| Location | Server cache — shared, consistent | Edge / device — fastest, harder to purge |
| Writes | Write-through — consistent | Write-back — fast, risk of loss |
| UX | Spinner until fresh | Show stale instantly, update in place |

How experienced teams apply this:

* **Classify data by staleness tolerance** before picking a cache.
* **Use immutable, versioned URLs** for static assets and cache them forever.
* **Put every response-shaping input in the key**, and mark personal data `private` or `no-store`.
* **Coalesce misses** and jitter TTLs to prevent stampedes.
* **Measure hit rates** per layer and treat drops as incidents.

Experienced engineers ask:

> "If this cached value is wrong for five minutes, what happens — and to whom?"

---

## 21. Design Decision Lab

**Scenario:** EduVerse's home screen loads a 300 KB course catalog that changes a few times a day. Students open the app several times daily, often on slow connections.

**Should the team:**

* **Option A** — Fetch the catalog on every app open, so students always see the newest version?
* **Option B** — Cache it with `max-age=300, stale-while-revalidate=86400` and an ETag, rendering cached data instantly and revalidating in the background?

<!-- diagram: diagrams/13-catalog-decision.mmd -->
```mermaid
flowchart TB
    Start["course catalog<br/>changes a few times a day"] --> A
    Start --> B
    subgraph A["Option A — fetch on every open"]
        A1["always fresh"] --> A2["800 ms spinner<br/>full payload each time"]
    end
    subgraph B["Option B — stale-while-revalidate + ETag"]
        B1["instant from cache"] --> B2["background 304s<br/>update within seconds"]
    end
    A ~~~ B
    B --> Pick["Choose B"]
```

**Discussion:** Option A is always fresh, but every open costs an 800 ms wait and 300 KB of data, even though the content usually hasn't changed. Offline or on a bad connection, the home screen fails entirely, and the server serves millions of identical responses.

Option B renders instantly from cache. Within 5 minutes, no request is made at all; after that, revalidation usually returns a tiny `304`. When a teacher publishes a new course, students see it within seconds of their next open. Offline, the app still shows the last catalog. Server traffic for the catalog drops by an order of magnitude.

Production apps choose **Option B**, reserving always-fresh fetches for data where staleness is harmful, such as payment status.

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

* A cache stores reusable results close to where they're needed; it's disposable by definition.
* Caches exist at every layer: memory, device disk, HTTP, CDN, server, and database.
* Cache-aside is the default read pattern; write-through, write-back, and write-around trade consistency for speed.
* LRU, LFU, size-aware eviction, and TTLs keep caches bounded and fresh.
* Invalidate with TTLs, versioned keys, events, or ETag validation; prevent stampedes with coalescing and jitter.
* Hit rate drives latency and origin load — the miss rate is what the origin pays.
* Put every response-shaping input in the key, and never cache personal data in shared caches.

**Next chapters:** [Reliability](../reliability/README.md) · [Observability](../observability/README.md) · [Offline Sync](../offline-sync/README.md)
