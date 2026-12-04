# Performance — Interview Questions

## Beginner

1. What is the difference between a cold, warm and hot start?
2. Why should performance be measured on low-end devices?
3. Why use percentiles instead of averages?
4. What is app size, and why does it matter?
5. Why must you profile release builds, not debug builds?

## Intermediate

1. What is the startup critical path, and how do you shorten it?
2. What are Baseline Profiles?
3. What's the difference between lab and field performance data?
4. What are TTID and TTFD?
5. How do network requests affect battery life?

## Senior

1. How would you build a performance regression gate in CI?
2. Cold start regressed 15% in the field after a release. How do you investigate?
3. How would you reduce app download size significantly?
4. How do you keep third-party SDKs from hurting startup?
5. How do you measure and manage on-device AI performance?

## Staff Engineer

1. Design a performance program for an app with 20 feature teams.
2. Set performance budgets for PayFlow's SDK and explain how you'd enforce them across merchant apps.
3. How do you decide how much engineering time to invest in performance versus features?

---

# Model Interview Answers

## Beginner

### Q1. What is the difference between a cold, warm and hot start?

**Answer**

A **cold start** happens when the app's process doesn't exist: the system must create the process, initialize the app and build the first screen, so it's the slowest. A **warm start** happens when the process is still alive but the screen must be recreated, for example after the user backed out of the app. A **hot start** just brings an existing process and screen back to the front. Teams focus on cold start because it's the slowest and happens after every process death.

---

### Q2. Why should performance be measured on low-end devices?

**Answer**

Low-end phones can be several times slower than flagships, with less memory and slower storage. An app that feels instant on the team's flagship test phones can be slow or janky for the many users who own budget devices. Measuring on representative low-end devices shows the experience those users actually get, and fixes that help them usually help everyone.

---

### Q3. Why use percentiles instead of averages?

**Answer**

Performance data usually has a long tail: most measurements are fine, but some are much worse. An average mixes them together and can describe no real user, while a single extreme value can distort it. Percentiles describe the distribution: p50 is the typical experience, and p90 or p99 show what the slowest 10% or 1% experience. Users remember the slow moments, so teams track p90 and p99.

---

### Q4. What is app size, and why does it matter?

**Answer**

App size has two parts: the **download size**, which is how much data the user downloads from the store, and the **install size**, which is how much storage the app takes once installed. Large downloads put off users on limited or expensive data plans and fail more often on poor networks, and large install sizes compete with photos and other apps for storage. Smaller apps get installed and kept more often.

---

### Q5. Why must you profile release builds, not debug builds?

**Answer**

Debug builds are built for development, not speed: they disable compiler optimizations, include extra checks and logging, and on some frameworks use a slower execution mode (Flutter's debug JIT, React Native's development mode). Release builds are optimized and shrunk (R8 on Android, compiler optimizations on iOS). Measuring a debug build gives numbers that don't match what users experience and can send you chasing problems that don't exist in production.

---

## Intermediate

### Q1. What is the startup critical path, and how do you shorten it?

**Answer**

The critical path is the longest chain of dependent work that must finish before the first frame appears. Only work on that chain delays startup; work on other threads or after the first frame doesn't. You shorten it by **deferring** work the first screen doesn't need (analytics upload, remote-config refresh), **parallelizing** independent work (reading the session on an I/O thread while dependency injection runs), and **shrinking** what remains (lazy DI, cached data, simpler first layout). Computing it is a longest-path calculation over a task dependency graph, O(tasks + dependencies), and after each change the critical path may move to another chain, so you re-measure.

---

### Q2. What are Baseline Profiles?

**Answer**

A Baseline Profile is a list of classes and methods used on an app's important journeys, such as startup and scrolling a key list, shipped inside the app. When the app is installed from the Play Store, ART compiles those methods to machine code ahead of time instead of interpreting and JIT-compiling them during the first runs. That makes first launches and first use of key screens faster, often by a substantial margin on lower-end devices. Profiles are generated with Macrobenchmark's `BaselineProfileRule` and verified by comparing benchmarks with `CompilationMode.None()` and `Partial()`. Libraries can ship their own profiles, which are merged into the app's.

---

### Q3. What's the difference between lab and field performance data?

**Answer**

Lab data comes from controlled benchmarks on known devices — Macrobenchmark, XCTest metrics, Perfetto or Instruments traces — usually in CI before release. It's repeatable and detailed, so it can catch a regression from a single change, but it covers few devices and synthetic journeys. Field data comes from real users after release — Android vitals, MetricKit, Firebase Performance or custom telemetry — and shows true impact across devices, networks and behaviour, but it's noisy, delayed and less detailed. You need both: the lab to prevent regressions, the field to confirm reality and set priorities.

---

### Q4. What are TTID and TTFD?

**Answer**

Time to initial display (TTID) is the time from launch until the app draws its first frame. Time to full display (TTFD) is the time until the screen shows the content the user actually came for — for example, the timetable loaded from cache or the network. An app can have a fast TTID by showing an empty shell, so TTFD captures whether the user can act. On Android, the app signals full display by calling `reportFullyDrawn()`; Macrobenchmark's `StartupTimingMetric` reports both, and Android vitals uses them too.

---

### Q5. How do network requests affect battery life?

**Answer**

A cellular radio uses much more power when active, and after each transfer it stays in a high-power state for a few seconds (the "tail") before dropping back. Many small requests spread over time keep waking the radio and paying the tail each time, so the battery cost is dominated by how often you transfer, not how many bytes. Batching non-urgent requests together, deferring them with WorkManager or `BGTaskScheduler`, prefetching on Wi-Fi or while charging, and avoiding polling all reduce radio time significantly.

---

## Senior

### Q1. How would you build a performance regression gate in CI?

**Answer**

**Measure consistently:** run benchmarks (Macrobenchmark for startup and scrolling, XCTest metrics on iOS, Flutter `integration_test` with timeline summaries) on dedicated reference devices — a budget phone and a high-refresh phone — using release-like builds, with the device charged, cool and in a fixed state. Each run does enough iterations (for example 10–20) to compute p50 and p90.

**Compare:** against a rolling baseline from recent main-branch builds, with a tolerance tuned to observed noise (for example 5%). Optionally use a statistical test to avoid flaky failures.

**Act:** on failure, attach traces from both builds so the author can see what changed. Because device benchmarks are slow, run them nightly or on merge with bisection, and run fast checks (size, static rules) on every pull request. Track gate flakiness itself, since a noisy gate gets ignored.

---

### Q2. Cold start regressed 15% in the field after a release. How do you investigate?

**Answer**

**Confirm and scope:** compare the new version with the previous one on the same device tiers and OS versions in Android vitals or MetricKit, and check whether the regression is everywhere or limited to some devices, OS versions or first launches after update (Baseline Profiles and compiled code can be missing right after an update).

**Diff:** compare the release's changes that touch startup — new SDKs, dependency updates, DI changes, new content providers, larger layouts, a remote-config change that enabled something at launch.

**Reproduce:** run the startup benchmark on both versions, capture Perfetto or Instruments traces, and compare main-thread slices before the first frame.

**Fix and protect:** roll back the change or move the offending work off the critical path, ship a fix, and add or tighten the CI gate so the same class of regression can't pass again. If a remote flag caused it, the fix is a config change and a new rule that flags can't add startup work without review.

---

### Q3. How would you reduce app download size significantly?

**Answer**

**Measure first:** use Play Console's size breakdown, the APK Analyzer and App Store Connect's size report to see which parts are biggest — native libraries, resources, assets, code.

**Common wins:**

* Ship an Android App Bundle so each device gets only its ABI, density and language.
* Enable R8 with resource shrinking.
* Convert images to WebP or AVIF and use vector drawables.
* Remove unused dependencies and duplicate libraries.
* Move large, rarely used features and assets to on-demand delivery (Play Feature Delivery, iOS On-Demand Resources).
* Stream or download media and ML models instead of bundling them.

**Guard:** add a size budget check on every merge, with an owner for each module's contribution, so size doesn't creep back.

---

### Q4. How do you keep third-party SDKs from hurting startup?

**Answer**

**Audit:** look at what SDKs do at launch — many initialize automatically through content providers or static initializers, so a startup trace shows their real cost.

**Control initialization:**

* Disable auto-initialization where possible (manifest `tools:node="remove"` for their providers) and initialize through App Startup or on first use, after the first frame.
* Prefer SDKs that initialize lazily, don't do I/O or network on the main thread, and ship Baseline Profiles.
* Wrap each SDK behind your own interface, so you control when it starts and can stub it in benchmarks.

**Govern:** make SDK additions go through a review with a startup and size impact measurement, and track each SDK's cost in CI. Contracts with vendors can include performance requirements.

---

### Q5. How do you measure and manage on-device AI performance?

**Answer**

**Metrics per device tier:**

* Model download size and success rate.
* Time to load the model.
* Peak memory.
* Time to first token and tokens per second.
* Battery per session and thermal state over sustained use.

**Managing it:**

* Pick the model size and quantization (INT8 or INT4) to fit memory, and memory-map weights so they're clean pages.
* Load lazily and release the model when the feature closes or on memory warnings.
* Run on the NPU or GPU where available with a CPU fallback.
* Measure over minutes to catch thermal throttling.

**Guardrails:** device capability checks gate which model variant (or a server fallback) each device gets, and a remote flag can change the policy without a release. In the lab, benchmarks run on budget and flagship devices; in the field, telemetry reports these metrics by model version.

---

## Staff Engineer

### Q1. Design a performance program for an app with 20 feature teams.

**Answer**

**Budgets:** define a small set of user-centred budgets per device tier — cold start TTID and TTFD p90, janky-frame rate on key screens, ANR and hang rates, peak memory on key journeys, download size and battery per typical session. Base them on field data and ratchet them over time.

**Ownership:** each budget has an owner; each team owns its screens' frame and memory metrics and its modules' size contribution.

**Tooling:**

* A platform team provides benchmark infrastructure on a device lab, CI gates (size on every PR; startup and scroll nightly with bisection) and trace tooling with app-level slices.
* Dashboards break field metrics down by version, tier and screen.

**Process:** performance review for changes touching startup or shared components, an SDK intake process, and rollout gates on field metrics. A monthly review covers the worst offenders, with fixes funded from team roadmaps.

**Culture:** publish wins and regressions, and make performance part of the definition of done.

---

### Q2. Set performance budgets for PayFlow's SDK and explain how you'd enforce them across merchant apps.

**Answer**

**Budgets:**

* Zero main-thread work at merchant app launch (lazy initialization).
* Added download size under a fixed limit per ABI.
* Checkout screen visible within a p90 target after the call.
* Added memory during checkout under a limit.
* No background work when idle.
* Payment API latency p90 and p99 targets on the server side.

**Enforcement:**

* **Internal CI:** every SDK build is measured inside a reference merchant app on budget and flagship devices — size diff, startup benchmark with and without the SDK, checkout timing, memory — failing on regressions.
* **Release notes:** each release publishes these numbers, so merchants can see the cost.
* **SDK design:** the SDK ships a consumer Baseline Profile and R8 rules, avoids auto-initializing content providers, and offers modular artifacts so merchants include only the payment methods they use.

**Field:** opt-in SDK telemetry reports checkout timings and errors by SDK version and device tier, so regressions found in the wild are tied to releases. Large merchants get early access builds to test in their own apps before general release.

---

### Q3. How do you decide how much engineering time to invest in performance versus features?

**Answer**

Treat performance as a product property with measurable business impact, and compare it with features on the same terms.

**Quantify:** correlate performance with outcomes from your own data — for example, cold-start p90 by device tier against day-7 retention or checkout conversion — and run experiments where possible (a holdout with a deliberately deferred SDK, or a staged performance improvement).

**Reserve capacity:** keep a steady budget, such as a fixed percentage of each team's capacity, for keeping metrics within budget. Regressions beyond budget are treated like bugs that block release, not as roadmap items.

**Invest beyond that:** larger performance projects compete with features using the estimated impact (users affected × outcome improvement) against cost.

**Factor in risk:** store visibility thresholds (Android vitals) and expansion into markets with budget devices can make performance work urgent.

**Review:** revisit the allocation quarterly based on whether metrics are improving and what they're worth.
