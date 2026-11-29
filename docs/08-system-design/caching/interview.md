# Caching — Interview Questions

## Beginner

1. What is a cache?
2. What is a cache hit, a miss, and the hit rate?
3. What is a TTL?
4. Name four layers where a mobile request can be cached.
5. Why is data that must survive not a cache?

## Intermediate

1. Explain the cache-aside pattern.
2. Compare write-through, write-back, and write-around.
3. How do `Cache-Control`, `ETag`, and `304 Not Modified` work together?
4. What is stale-while-revalidate, and why is it good for mobile UX?
5. Why does going from 90% to 99% hit rate matter so much?

## Senior

1. What is a cache stampede, and how do you prevent it?
2. How do you design cache keys, and what goes wrong when you get them wrong?
3. Compare TTL-based, versioned-key, and event-based invalidation.
4. How do you size and bound in-memory image caches on Android and iOS?
5. Which data in a payments app should never be cached, and why?

## Staff Engineer

1. Design the caching strategy for EduVerse's catalog, thumbnails, and video across device, CDN, and server.
2. A CDN served one user's account page to another user. How did it happen, and how do you prevent it?
3. Design a semantic cache for an AI tutor, including its risks.

---

# Model Interview Answers

## Beginner

### Q1. What is a cache?

**Answer**

A cache is a fast store that keeps copies of data or results so they can be reused instead of fetched or computed again. Examples include decoded images kept in memory, HTTP responses saved on disk, files stored on CDN servers near users, and database query results held in Redis. Caches trade a little staleness and memory for much lower latency and load. Losing a cache should only make things slower, never wrong.

---

### Q2. What is a cache hit, a miss, and the hit rate?

**Answer**

A hit happens when the requested data is in the cache and can be returned directly; a miss happens when it isn't, so the system must fetch it from the slower source (and usually store it). The hit rate is hits divided by total requests. A higher hit rate means lower average latency and less load on the source — the source only handles the misses.

---

### Q3. What is a TTL?

**Answer**

TTL (time to live) is how long a cache entry is considered fresh. After the TTL expires, the entry is removed or treated as stale and must be refreshed or revalidated. TTLs bound how stale data can get: a 5-minute TTL on a catalog means users see changes within 5 minutes at most. Choosing a TTL balances freshness against load.

---

### Q4. Name four layers where a mobile request can be cached.

**Answer**

In the app's memory (for example decoded images in an LRU cache), on the device's disk (the HTTP client's cache, such as OkHttp's cache or `URLCache`), at a CDN edge server near the user, and in a server-side cache such as Redis in front of the database. The database also caches pages in memory. Each layer closer to the user is faster and protects the layers behind it.

---

### Q5. Why is data that must survive not a cache?

**Answer**

A cache can be emptied at any time — the OS clears cache directories when storage is low, users clear app data, and eviction removes entries when space runs out. If losing the data would lose user work, such as unsynced notes, an offline payment outbox, or downloaded lessons a student paid for, it must be stored durably in app storage or a database, with its own lifecycle. Treating durable data as a cache leads to data loss.

---

## Intermediate

### Q1. Explain the cache-aside pattern.

**Answer**

In cache-aside (lazy loading), the application owns the logic: on a read, it checks the cache; on a hit it returns the value; on a miss it loads from the source, stores the result in the cache with a TTL, and returns it. On writes, it updates the source and invalidates (or updates) the cache entry. It's simple and caches only data that's actually requested, but the first request for each key is slow, and concurrent misses can cause stampedes without coalescing.

---

### Q2. Compare write-through, write-back, and write-around.

**Answer**

Write-through writes to the cache and the source in the same operation, so the cache is always consistent, but each write pays both costs. Write-back writes to the cache immediately and flushes to the source later, giving fast writes and batching, but data can be lost if the cache fails before flushing. Write-around writes only to the source and invalidates the cached entry, avoiding filling the cache with data that may never be read, at the cost of a miss on the next read. Choose based on how critical the data is and how often written data is read back.

---

### Q3. How do `Cache-Control`, `ETag`, and `304 Not Modified` work together?

**Answer**

`Cache-Control` tells caches how long a response is fresh (`max-age`), whether shared caches may store it (`public`, `private`, `no-store`), and whether stale copies may be served while revalidating. The `ETag` header gives the response a version identifier. When a cached copy becomes stale, the client sends `If-None-Match` with that ETag; if the resource hasn't changed, the server replies `304 Not Modified` with no body and the client keeps using its copy, extending its freshness. This saves bandwidth and server work for large, rarely changing responses.

---

### Q4. What is stale-while-revalidate, and why is it good for mobile UX?

**Answer**

Stale-while-revalidate means serving a cached value immediately even if it's slightly stale, while fetching a fresh version in the background, then updating the UI if it changed. Users see content instantly instead of a spinner, the app works offline or on bad networks with the last known data, and freshness is restored within seconds. It suits data where brief staleness is acceptable — catalogs, feeds, profiles — but not data where acting on a stale value is harmful, such as payment status.

---

### Q5. Why does going from 90% to 99% hit rate matter so much?

**Answer**

The origin only handles misses. At 90% hits, 10% of requests reach the origin; at 99%, only 1% — a tenfold reduction in origin load, even though the hit rate rose by just 9 points. Average latency drops similarly, because it's dominated by the slow misses: with 2 ms hits and 200 ms misses, average latency falls from about 22 ms to 4 ms. Improving key design, TTLs, and cache size to win those last percentage points is often the cheapest scaling work available.

---

## Senior

### Q1. What is a cache stampede, and how do you prevent it?

**Answer**

A stampede happens when a popular entry expires (or the cache restarts) and many concurrent requests miss at once, all hitting the source together and possibly overloading it. Prevention: request coalescing or single-flight, where the first miss loads the value and others wait for its result; serving the stale value while one request refreshes; refreshing popular entries before they expire (early or probabilistic refresh); adding random jitter to TTLs so entries don't expire together; and warming caches before traffic arrives. On clients, deduplicating in-flight requests prevents a screen from triggering the same request many times.

---

### Q2. How do you design cache keys, and what goes wrong when you get them wrong?

**Answer**

The key must include everything that changes the response — resource ID, user or role for personalized data, locale, device class if responses differ, and API or schema version — and nothing that doesn't. Missing a dimension serves wrong data: one user's personalized content to another, Hindi text to an English user, or a new response format to an old app that can't parse it. Including irrelevant dimensions (timestamps, tracking parameters, full user agents) fragments the cache and destroys hit rate. Normalize keys (sorted parameters, lowercase) and document them.

---

### Q3. Compare TTL-based, versioned-key, and event-based invalidation.

**Answer**

TTL-based invalidation lets entries expire after a fixed time: simple and robust, but data can be stale for up to the TTL, and short TTLs raise load. Versioned keys embed a version or content hash in the key or URL (`app.3f9a.js`, `catalog:v43`), so new content gets a new key and old entries are simply never requested again — perfect for immutable assets, and it lets you cache forever. Event-based invalidation publishes a change event so caches purge specific entries immediately, giving fast freshness but requiring reliable event delivery to every layer, including CDNs and devices. Many systems combine them: versioned assets, event purges for important changes, and TTLs as a safety net.

---

### Q4. How do you size and bound in-memory image caches on Android and iOS?

**Answer**

Bound by bytes of decoded image data, not entry count, because a decoded image costs width × height × 4 bytes regardless of file size. On Android, use `LruCache` with `sizeOf` returning `bitmap.byteCount`, sized to a fraction (often around 1/8) of the app's memory class, and trim it in `onTrimMemory`. On iOS, use `NSCache` with `totalCostLimit` and the decoded size as cost; it also evicts under memory pressure. Decode at display size rather than full resolution, and verify with Android Studio's Memory Profiler or Instruments. Image libraries (Coil, Glide, Kingfisher) implement these policies.

---

### Q5. Which data in a payments app should never be cached, and why?

**Answer**

Never cache, or at least never in shared caches: payment status while it's pending (acting on a stale "failed" can lead to double payments), balances used for decisions, one-time codes, authentication tokens in HTTP caches, and any personal response at a CDN or proxy. Mark personal responses `Cache-Control: no-store` or `private`, store tokens in the Keychain or Keystore, and re-validate any cached value used for a financial decision on the server at execution time. Display-only data such as a balance can be cached on device if it's clearly timestamped and refreshed before payments.

---

## Staff Engineer

### Q1. Design the caching strategy for EduVerse's catalog, thumbnails, and video across device, CDN, and server.

**Answer**

Classify by staleness tolerance and mutability. Video segments and thumbnails are immutable: use content-hashed URLs, `Cache-Control: public, max-age=31536000, immutable` at the CDN, plus device memory and disk caches bounded by bytes. The catalog changes a few times a day: serve it with `max-age=300, stale-while-revalidate=86400` and ETags, vary only on grade and locale, and purge the CDN entry by event when teachers publish. The device caches the catalog with stale-while-revalidate and shows "updated" timestamps offline. On the server, cache catalog assembly in Redis keyed by grade, locale, and version, with request coalescing and jittered TTLs. Monitor hit rates per layer, CDN egress, origin requests per second, and time-to-first-render on devices.

---

### Q2. A CDN served one user's account page to another user. How did it happen, and how do you prevent it?

**Answer**

Typically, a personalized response was sent with cacheable headers — `Cache-Control: public` or `max-age` without `private`, or no headers on a CDN configured to cache by default — and the CDN's cache key didn't include the user (it doesn't include auth headers or cookies by default). The first user's response was stored and served to everyone requesting the same URL. Prevent it by marking personal responses `private` or `no-store` at the framework level by default, configuring the CDN to bypass caching for authenticated paths, separating public and personal content onto different paths or domains, and adding automated tests that assert caching headers on every endpoint. Respond to an incident by purging the CDN immediately, rotating exposed tokens, and notifying affected users as required.

---

### Q3. Design a semantic cache for an AI tutor, including its risks.

**Answer**

Normalize each question, embed it, and search a vector index of previous questions scoped by lesson, language, model version, and prompt version — answers depend on all of them. If the nearest neighbor exceeds a high similarity threshold, return its stored answer; otherwise call the model and store the new question and answer. Risks: semantically close questions with different answers ("boiling point of water at sea level" vs "on Everest") produce wrong results, so tune the threshold with labeled pairs, exclude questions with numbers or personal context, and let users flag wrong answers. Invalidate entries when lesson content or prompts change, never share personalized answers across users, and expire entries over time. Track cache hit rate, cost saved, and the flagged-answer rate for cached versus fresh responses.
