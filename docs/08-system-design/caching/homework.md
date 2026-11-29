# Caching — Homework

## Exercise 1

A cache has a 1 ms hit latency and a 120 ms miss latency. Compute the average latency at hit rates of 70%, 90%, and 98%. If the system serves 20,000 requests per second, how many reach the origin at each hit rate?

## Exercise 2

A response is served at 10:00 with `Cache-Control: max-age=600, stale-while-revalidate=3600` and `ETag: "v7"`. For requests at 10:05, 10:20, 10:50, and 11:30, say whether the cache serves it without a request, serves it stale while revalidating, or must fetch before responding.

## Exercise 3

Using a TTL-LRU cache with capacity 2 and a TTL of 60 seconds, trace: `put(A)` at 0 s, `put(B)` at 10 s, `get(A)` at 20 s, `put(C)` at 30 s, `get(B)` at 40 s, `get(A)` at 85 s. Which gets hit, and which entries are evicted or expired?

## Exercise 4

An endpoint `/api/courses?lang=hi&ts=1712345678&grade=8` is cached at the CDN by full URL. The `ts` parameter is added by the app for "cache busting". What happens to the hit rate, and how would you fix the key?

## Exercise 5

For each item in a payments app, decide where (if anywhere) to cache it and for how long: (a) bank logos; (b) the user's balance; (c) a pending payment's status; (d) the list of supported UPI apps; (e) a USD→INR rate shown on a quote screen.

---

# Model Homework Answers

### Exercise 1

| Hit rate | Average latency | Origin requests/s |
| -------: | --------------: | ----------------: |
| 70% | 0.7 × 1 + 0.3 × 120 = **36.7 ms** | 6,000 |
| 90% | 0.9 + 12 = **12.9 ms** | 2,000 |
| 98% | 0.98 + 2.4 = **3.38 ms** | 400 |

Moving from 90% to 98% cuts origin load fivefold.

---

### Exercise 2

| Request | Age | Result |
| ------- | --: | ------ |
| 10:05 | 5 min | Fresh (< 10 min) → served, **no request** |
| 10:20 | 20 min | Stale but within 10 + 60 min → **serve stale, revalidate** with `If-None-Match: "v7"` |
| 10:50 | 50 min | Still within the stale window → **serve stale, revalidate** |
| 11:30 | 90 min | Beyond 70 min → **must fetch** before responding |

(If an earlier revalidation returned 304, the copy's age resets, so the later requests could be fresh again.)

---

### Exercise 3

| Time | Operation | Result | Cache (LRU → MRU) |
| ---: | --------- | ------ | ----------------- |
| 0 s | put(A) | — | A (exp 60) |
| 10 s | put(B) | — | A, B (exp 70) |
| 20 s | get(A) | **hit** | B, A |
| 30 s | put(C) | B evicted (LRU) | A, C (exp 90) |
| 40 s | get(B) | **miss** (evicted) | A, C |
| 85 s | get(A) | **miss** — A expired at 60 s | C |

---

### Exercise 4

The `ts` value changes on every request, so every URL is unique: the hit rate drops to roughly **0%**, and every request goes to the origin. Fix it by removing `ts` (use `Cache-Control` and ETags to control freshness instead), keying the CDN only on the parameters that change the response (`lang`, `grade`), normalizing their order, and using versioned keys when content truly changes.

---

### Exercise 5

| Item | Cache? | Where / how long |
| ---- | ------ | ---------------- |
| (a) Bank logos | Yes | CDN + device, versioned URLs, cache "forever" |
| (b) Balance | Display only | Device, with a visible timestamp; refresh before any payment; never in a shared cache |
| (c) Pending payment status | **No** | Always query the server or receive pushes until final |
| (d) Supported UPI apps | Yes | Device + CDN, hours to a day, versioned config |
| (e) USD→INR rate on a quote | Briefly | Device for display (seconds to a minute) with "as of" time; the server re-validates the rate when executing |
