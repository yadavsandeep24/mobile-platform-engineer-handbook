# Memory Fundamentals — Interview Questions

## Beginner

1. What is RAM?
2. Why is RAM called Random Access Memory?
3. What is a memory address?
4. What is the difference between RAM and storage?
5. Why can't applications execute directly from storage?

## Intermediate

1. Why does memory organization affect performance?
2. Why is array indexing generally O(1)?
3. What is contiguous memory?
4. How does the CPU access data stored in RAM?
5. Why is efficient memory usage important on mobile devices?

## Senior

1. How would you reduce unnecessary memory allocations in a mobile application?
2. What trade-offs exist between memory usage and performance?
3. How would you design an in-memory cache for an offline-first application?
4. How can poor memory management affect user experience?
5. What factors influence memory usage in a large mobile application?

## Staff Engineer

1. Design a memory strategy for a payment SDK that minimizes latency while avoiding excessive memory usage.
2. How would you balance memory consumption, scalability, and responsiveness in a large mobile platform?
3. What metrics would you monitor in production to identify memory-related performance issues?

---

# Model Interview Answers

## Beginner

### Q1. What is RAM?

**Answer**

RAM (Random Access Memory) is the computer's temporary working memory. While an application runs, it stores active data — objects, UI state, API responses, and variables — so the CPU can read and write quickly. RAM is volatile: its contents are lost when power is removed.

---

### Q2. Why is RAM called Random Access Memory?

**Answer**

RAM allows the processor to directly access any memory location using its address. Access time is approximately independent of the location being accessed, making it significantly faster than sequential media such as magnetic tape, where data must be read in order.

---

### Q3. What is a memory address?

**Answer**

A memory address is a unique numeric identifier for a specific location in RAM. It tells the CPU exactly where to read or write data, enabling direct access instead of scanning every location sequentially.

---

### Q4. What is the difference between RAM and storage?

**Answer**

RAM is temporary and fast — used while a program executes. Storage (SSD, HDD, database files) is persistent and slower — data survives power-off. Applications load data from storage into RAM before the CPU can process it.

---

### Q5. Why can't applications execute directly from storage?

**Answer**

Storage is optimized for capacity and persistence, not speed. Read/write latency is orders of magnitude higher than RAM. The CPU needs data in RAM to execute instructions efficiently. On mobile, data may arrive from the network first, but it still must be copied into RAM before processing.

---

## Intermediate

### Q1. Why does memory organization affect performance?

**Answer**

Performance depends on how quickly the CPU can locate data. Contiguous layouts (arrays) allow O(1) index access via address arithmetic. Unorganized collections require O(n) sequential scans. HashMaps, trees, and indexes are engineering responses to specific memory layout problems.

---

### Q2. Why is array indexing generally O(1)?

**Answer**

Array elements are stored in contiguous memory. Given a base address and element size, the address of any index is computed as `base + index × elementSize` — a fixed number of arithmetic steps regardless of array length.

---

### Q3. What is contiguous memory?

**Answer**

Contiguous memory means data elements are stored in adjacent address locations without gaps. Arrays use contiguous layout, which enables O(1) index access through address calculation. Linked lists, by contrast, store nodes at scattered addresses connected by pointers.

---

### Q4. How does the CPU access data stored in RAM?

**Answer**

The CPU issues a load with a virtual address. The MMU — a hardware unit — translates it to a physical address, usually via the TLB (a cache of recent translations). The CPU cache is checked first; on a hit the value arrives in a few cycles, and on a miss a 64-byte cache line is fetched from RAM (~100 ns). The value lands in a register. The operating system is not involved on this path — it only steps in on a page fault, when the page isn't mapped or resident.

---

### Q5. Why is efficient memory usage important on mobile devices?

**Answer**

Mobile devices have limited RAM compared to desktops. Excessive memory causes slow startup, UI jank, frequent garbage collection pauses, battery drain, and OS process termination. Android's `onTrimMemory` and iOS memory warnings exist because the OS will kill apps that consume too much RAM.

---

## Senior

### Q1. How would you reduce unnecessary memory allocations in a mobile application?

**Answer**

Reuse objects where safe (object pools for buffers), prefer in-place operations over copying collections, use pagination instead of loading entire datasets, avoid retaining large bitmaps off-screen, profile with Android Studio Memory Profiler, Xcode Instruments, or Hermes heap snapshots for React Native, and fix leak sources such as static references and retain cycles.

---

### Q2. What trade-offs exist between memory usage and performance?

**Answer**

Caching data in memory improves speed but increases RAM consumption. Pre-computing results saves CPU time but uses more storage. Larger in-memory indexes speed lookups but raise OOM risk. Engineers balance latency, freshness, and memory limits — especially on mobile where the OS enforces hard caps.

---

### Q3. How would you design an in-memory cache for an offline-first application?

**Answer**

Define cache tiers: hot data (current screen) in RAM, warm data (recent sessions) in local DB (Room/Core Data/SQLite), cold data on server. Set TTL and size limits per tier. Use LRU eviction. Invalidate on sync events. On memory pressure, evict warm data first. Expose cache hit/miss metrics. Never cache sensitive data without encryption.

---

### Q4. How can poor memory management affect user experience?

**Answer**

Users experience slow app launch, stuttering scroll, dropped frames during heavy GC, unexpected crashes (`OutOfMemoryError`), and battery drain. Memory leaks cause gradual degradation — the app feels fine initially but becomes unusable after extended use. Under device-wide pressure the OS kills processes — Android's low-memory killer (`lmkd`), iOS's jetsam — so users return to an app that has lost its state, or that was killed in the foreground. (iOS's *watchdog* is different: it kills apps that hang the main thread or launch too slowly.)

---

### Q5. What factors influence memory usage in a large mobile application?

**Answer**

Image and media resolution, number of cached API responses, size of in-memory collections, retained ViewModels/state holders, third-party SDK footprint, AI model size, number of concurrent screens in navigation stack, and leak accumulation over long sessions.

---

## Staff Engineer

### Q1. Design a memory strategy for a payment SDK that minimizes latency while avoiding excessive memory usage.

**Answer**

Load merchant configuration once at SDK initialization and hold it in a session-scoped cache with a defined TTL. Keep only the active payment session state in memory — not historical transactions. Use lazy loading for optional assets (branding images). Define explicit eviction when the checkout session ends. Monitor heap growth and GC pause times in production. Cap in-memory queue sizes for retry buffers.

---

### Q2. How would you balance memory consumption, scalability, and responsiveness in a large mobile platform?

**Answer**

Establish per-feature memory budgets (e.g., checkout SDK ≤ 20 MB, feed cache ≤ 50 MB). Use tiered caching with automatic eviction under pressure. Lazy-load non-critical data. Paginate large lists. Share immutable data across features via a central cache instead of duplicating. Profile on low-RAM devices (2 GB). Define SLOs for startup time and GC pause P99. Document memory contracts for each SDK module.

---

### Q3. What metrics would you monitor in production to identify memory-related performance issues?

**Answer**

**Footprint:** on Android, total PSS from `ActivityManager.getProcessMemoryInfo()` plus Java heap use (`Runtime.totalMemory() - freeMemory()`) against `getMemoryClass()`; native heap via `Debug.getNativeHeapAllocatedSize()` (bitmaps live here on Android 8+). On iOS, `phys_footprint` from `task_vm_info` (the number jetsam uses) and `os_proc_available_memory()` for headroom.

**Kills and crashes:** `OutOfMemoryError` crash rate; low-memory kills from `ApplicationExitInfo` (`REASON_LOW_MEMORY`, Android 11+); jetsam terminations via MetricKit (`MXAppExitMetric`) on iOS.

**Pressure and behavior:** count of `onTrimMemory` / memory warnings, GC frequency and pause time, footprint growth over session length (a leak signal), per-screen memory delta, and startup time P50/P99.

Segment everything by device RAM tier — a 2 GB phone and a 12 GB phone behave very differently. Alert on regressions against a per-release baseline, e.g. P90 footprint up 20% or low-memory kill rate doubled.
