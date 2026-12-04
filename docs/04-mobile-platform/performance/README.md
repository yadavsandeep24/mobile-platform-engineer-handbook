# Performance

> **Volume 4 – Mobile Platform**
>
> *"Performance is a feature you ship every release — or lose every release."*

---

## 1. Introduction

EduVerse's growth team notices a strange pattern: in cities where students mostly use budget Android phones, far fewer people who install the app ever open a second lesson.

The performance dashboard explains it:

* **Cold start** — from tapping the icon to seeing the timetable — takes 4.2 seconds at the 90th percentile on budget phones.
* **The download** is 140 MB, a big ask on a prepaid data pack.
* **Battery** drops noticeably during a 40-minute video lesson.

None of these was a single bad decision. Each release added a little: a new SDK initialized at startup, a larger image, a background refresh. No one was measuring the total, and no gate stopped a regression.

That's **mobile performance engineering**: measuring how fast, small and efficient the app is for real users, setting **budgets**, finding what's on the **critical path**, fixing it, and **guarding** the result so it doesn't regress. It's less about clever tricks than about discipline: measure, budget, fix, guard.

This chapter covers the dimensions of mobile performance — startup, responsiveness, memory, app size, network and power — the tools for measuring them in the lab and in the field, and how teams keep them from regressing. [Rendering](../rendering/README.md) covers frame smoothness in depth, and [Observability](../../08-system-design/observability/README.md) covers telemetry pipelines.

<!-- diagram: diagrams/01-scenario.mmd -->
```mermaid
flowchart TB
    S["cold start p90<br/>4.2 s on budget phones"] --> U["students give up<br/>before the timetable shows"]
    D["140 MB download"] --> U
    B["battery drains<br/>during video lessons"] --> U
    U --> P["performance program:<br/>measure · budget · fix · guard"]
```

### Learning Objectives

After completing this chapter, you will be able to:

* Name the dimensions of mobile performance and their key metrics.
* Explain cold, warm and hot starts, and the phases of a cold start.
* Find and shorten the startup critical path.
* Explain Baseline Profiles, R8 and pre-main work on iOS.
* Measure in the lab and in the field, with percentiles rather than averages.
* Build a regression gate and a performance budget.
* Reason about app size, memory, network and battery costs.

---

## 2. Why Does Mobile Performance Matter So Much?

### Users Are Impatient — and Phones Vary Enormously

A flagship phone can be several times faster than the budget phones many students and small merchants use, with a fraction of the memory. An app that feels instant on the team's test devices can be painfully slow for a large share of users. In markets like India, budget devices, prepaid data and patchy networks are the norm, not the edge case.

### Slowness Costs Real Outcomes

Slow starts and janky screens mean fewer sessions, fewer completed lessons and abandoned checkouts. App stores also measure quality: Google Play's **Android vitals** tracks crash and ANR rates, slow starts and excessive battery use, and poor results can reduce an app's visibility. Apple surfaces launch time, hangs, memory and battery metrics in Xcode Organizer and MetricKit.

### Performance Erodes Unless It's Guarded

Every feature adds code at startup, bytes to the download and work to the main thread. Each addition is small; the sum isn't. Teams learned that one-off "performance sprints" fix things temporarily, and that lasting performance needs **budgets and automated gates**, just like tests.

### The Tools Grew Up

* **Tracing:** Android's Systrace evolved into **Perfetto**; Apple's **Instruments** records detailed traces on device.
* **Field metrics:** Android vitals (Play Console), Firebase Performance Monitoring, and Apple's **MetricKit** (2019) deliver real-user data.
* **Benchmarks:** Jetpack **Macrobenchmark** and XCTest performance metrics measure startup and scrolling on real devices in CI.
* **Compilation:** Android's **Baseline Profiles** (2022) let apps ship a list of hot code to be compiled ahead of time at install.

---

## 3. Problem Statement

> **How can a team keep an app fast to start, smooth to use, small to download and light on the battery for real users on real devices — release after release?**

### EduVerse

Cold start on budget phones, a 140 MB download, memory pressure from video and AI models, and battery use during long lessons.

### PayFlow

The PayFlow SDK runs inside merchants' apps, so its startup cost and size become the merchant's problem. The checkout must feel instant, and payment API latency must be predictable.

### Engineering Challenge

| Application     | Main performance risk | Key metric |
| --------------- | --------------------- | ---------- |
| Messaging App | Startup with large local history | Cold start, time to full display |
| Video Streaming | Battery and thermal during playback | Power per hour, dropped frames |
| FinTech App | Checkout latency, SDK overhead | Time to interactive, p90 API latency |
| EdTech App | Budget devices, download size | Cold start p90, download size |
| AI Assistant | Model load time and memory | Time to first token, peak memory |

Engineers must decide:

* Which metrics matter, measured how, on which devices?
* What are the budgets, and who owns each?
* What runs on the critical path, and what can wait?
* How do regressions get caught before users see them?

---

## 4. Internal Working

### The Dimensions

<!-- diagram: diagrams/02-dimensions.mmd -->
```mermaid
flowchart TB
    P["app performance"] --> ST["startup<br/>TTID · TTFD"]
    P --> RE["responsiveness<br/>jank · hangs · ANRs"]
    ST ~~~ ME["memory<br/>footprint · leaks"]
    RE ~~~ SZ["app size<br/>download · install"]
    P --> ME
    P --> SZ
    ME ~~~ NW["network<br/>latency · bytes"]
    SZ ~~~ PW["power · thermal"]
    P --> NW
    P --> PW
```

| Dimension | Key metrics | Typical tools |
| --------- | ----------- | ------------- |
| Startup | Time to initial display (TTID), time to full display (TTFD) | Macrobenchmark, Perfetto, Instruments App Launch, MetricKit |
| Responsiveness | Janky frames, hangs, ANRs | JankStats, Android vitals, MetricKit, Flutter DevTools ([Rendering](../rendering/README.md)) |
| Memory | Peak footprint, leaks, low-memory kills | Android Studio Profiler, LeakCanary, Instruments, Hermes heap snapshots |
| App size | Download size, install size | Play Console, App Store Connect size reports, Android Studio APK Analyzer |
| Network | Request latency percentiles, bytes transferred | OkHttp/URLSession metrics, server logs |
| Power | Battery drain per session, wakelocks, radio use | Android vitals, Battery Historian, Xcode Energy Organizer |

### Cold, Warm and Hot Starts

<!-- diagram: diagrams/03-startup-types.mmd -->
```mermaid
flowchart TB
    C["cold<br/>process + app init + first screen"] --> W["warm<br/>process alive · screen recreated"]
    W --> H["hot<br/>process and screen alive"]
    C --> M["measure and budget<br/>cold start first"]
```

| Start | What already exists | Android vitals "excessive" threshold (approximate) |
| ----- | ------------------- | -------------------------------------------------: |
| Cold | Nothing — process must be created | 5 s |
| Warm | Process alive; Activity recreated | 2 s |
| Hot | Process and Activity alive | 1.5 s |

Cold start matters most: it's the slowest, it happens after every process death, and it's the first impression.

### Phases of a Cold Start

<!-- diagram: diagrams/04-startup-phases.mmd -->
```mermaid
flowchart TB
    T["tap icon"] --> P["process start<br/>Zygote fork · dyld"]
    P --> A["app init<br/>Application.onCreate · didFinishLaunching"]
    A --> F["first screen<br/>inflate · layout · draw"]
    F --> ID["time to initial display"]
    ID --> D["content loaded"]
    D --> FD["time to full display<br/>reportFullyDrawn"]
```

**Process start:** on Android, Zygote forks the process ([Android](../android/README.md#4-internal-working)); on iOS, `dyld` loads the binary and its dynamic frameworks ([iOS](../ios/README.md#4-internal-working)). Apps influence this phase mainly by binary size and, on iOS, by the number of dynamic frameworks and static initializers.

**App initialization:** `Application.onCreate` on Android, `application(_:didFinishLaunchingWithOptions:)` on iOS. This is where SDKs, dependency injection and configuration often pile up — and where most avoidable startup time lives.

**First screen:** the first Activity or scene is created, its layout inflated or composed, laid out and drawn. This marks **time to initial display (TTID)**.

**Content:** the screen loads its real content (from cache or network). When it's useful, the app reports **time to full display (TTFD)** — on Android with `reportFullyDrawn()`.

> **Note:** Apple recommends that the first frame appear in under about 400 ms. Budget Android phones rarely hit that, which is exactly why budgets must be set per device tier.

### The Critical Path

Startup time is determined by the **critical path**: the longest chain of work that must finish before the first frame. Work off that chain — on other threads, or after the first frame — doesn't delay it.

<!-- diagram: diagrams/05-critical-path.mmd -->
```mermaid
flowchart TB
    CR["crash reporter 30"] --> DI["DI graph 120"]
    DI --> AN["analytics 180"]
    AN --> RC["remote config 400"]
    RC --> SE["read session 60"]
    SE --> FF["first frame 150<br/>at 940 ms"]
```

Three moves shorten it:

* **Defer:** work that the first screen doesn't need runs after the first frame (analytics upload, remote-config refresh, prefetching).
* **Parallelize:** independent work (reading the session from disk) runs on background threads at the same time.
* **Shrink:** make the remaining work cheaper (lazy dependency injection, smaller layouts, cached data).

<!-- diagram: diagrams/06-critical-path-after.mmd -->
```mermaid
flowchart TB
    CR["crash reporter 30"] --> DI["DI graph 80"]
    SE["read session 60<br/>I/O thread"] --> FF["first frame 150<br/>at 260 ms"]
    DI --> FF
    FF --> AN["analytics 180 · later"]
    FF --> RC["remote config 400 · later"]
```

Finding the critical path is a longest-path computation over a dependency graph ([Topological Sort](../../03-algorithms/09-topological-sort/README.md)) — the [Kotlin example](#10-kotlin-example) computes it.

### Making Code Itself Start Faster

| Technique | Platform | What it does |
| --------- | -------- | ------------ |
| **Baseline Profiles** | Android | Ship a list of methods used on key journeys; ART compiles them ahead of time at install, so first launches don't interpret or JIT them |
| **R8** | Android | Shrinks, optimizes and obfuscates code; less code to load and verify |
| **App Startup library** | Android | One content provider initializes libraries in dependency order instead of many providers |
| Fewer dynamic frameworks, static linking | iOS | Less `dyld` work before `main` |
| Removing static initializers | iOS / C++ | Less work before `main` |
| Lazy SDK initialization | All | Initialize on first use, not at launch |

<!-- diagram: diagrams/07-baseline-profiles.mmd -->
```mermaid
flowchart TB
    G["benchmark records code<br/>used on key journeys"] --> BP["baseline-prof.txt<br/>shipped in the app"]
    BP --> I["install: ART compiles<br/>listed methods to native"]
    I --> R["first launches run<br/>compiled code · faster"]
```

### Lab and Field Measurement

<!-- diagram: diagrams/08-lab-vs-field.mmd -->
```mermaid
flowchart TB
    L["lab · before release<br/>Macrobenchmark · XCTest · Perfetto"] --> G["CI gates on<br/>reference devices"]
    F["field · after release<br/>Android vitals · MetricKit"] --> D["dashboards and alerts<br/>by device and version"]
    G --> REL["staged release"]
    REL --> F
```

| | Lab | Field |
| --- | --- | --- |
| Where | Reference devices in CI or a device lab | Real users' phones |
| When | Before release | After release |
| Strength | Repeatable; catches regressions per change; full traces | Real devices, networks and usage; true user impact |
| Weakness | A few devices; synthetic journeys | Noisy; arrives late; limited detail |
| Tools | Macrobenchmark, Perfetto, XCTest metrics, Instruments, Flutter `integration_test` | Android vitals, Firebase Performance, MetricKit, custom telemetry |

Both are needed. The lab tells you a change made startup 9% slower; the field tells you how many users that affects.

### Percentiles, Not Averages

Performance distributions have long tails: most starts are fine, a few are terrible. Averages hide the tail; percentiles expose it. Dashboards track **p50** (typical), **p90** and **p99** (bad experiences), split by device tier and app version. [Observability](../../08-system-design/observability/README.md#percentiles-not-averages) explains why.

### Regression Gates

<!-- diagram: diagrams/09-regression-gate.mmd -->
```mermaid
flowchart TB
    PR["pull request"] --> B["benchmark 10 runs<br/>on reference device"]
    B --> C{"p50 and p90 within<br/>5% of baseline?"}
    C -->|"yes"| M["merge"]
    C -->|"no"| X["block · show trace diff"]
```

A gate benchmarks each change (or each nightly build) several times on the same reference device and compares percentiles with a baseline. Because benchmarks are noisy, gates use multiple iterations, fixed device state (charged, cool, airplane mode where possible) and a tolerance — for example, fail if p50 or p90 regresses by more than 5%.

---

## 5. Performance Budget Representation

A **performance budget** is a table of limits, each with an owner, a measurement method and an enforcement point.

| Metric | Budget (example) | Device tier | Measured by | Enforced at |
| ------ | ---------------: | ----------- | ----------- | ----------- |
| Cold start TTID p90 | 1.5 s | Budget reference phone | Macrobenchmark, 10 runs | Nightly CI |
| Cold start TTID p90 | 2.5 s | Field, budget tier | Android vitals / MetricKit | Staged rollout |
| Janky frames on timetable scroll | < 1% | 120 Hz reference phone | Macrobenchmark `FrameTimingMetric` | Nightly CI |
| Download size | 40 MB | arm64, xxhdpi, English | Play Console / bundletool | Every merge |
| Peak memory during video | 300 MB | Budget phone | Profiler, test journey | Release candidate |
| Battery per 40-min lesson | 6% | Budget phone | Lab measurement | Release candidate |

> **Clarification:** These numbers are illustrative. Real budgets come from your own field data: start from today's p90 per tier and ratchet down.

### Traces

A **trace** records timed **slices** (spans) on each thread — "`Application.onCreate` 420 ms", "`inflate home` 85 ms" — plus scheduling, I/O and binder calls. Perfetto and Instruments display them on a timeline. Apps add their own slices with `androidx.tracing.trace { }`, `os_signpost`, or Dart's `Timeline` APIs, so traces show app-level phases.

### Runtime Caveats

* **JVM / ART:** debug builds are not compiled the same way as release builds; benchmark only release (or benchmark-variant) builds with R8 enabled.
* **Swift / ARC:** debug builds disable optimizations; Instruments should profile Release builds.
* **Dart VM:** debug mode uses the JIT and runs far slower; profile Flutter in profile mode.
* **Hermes:** React Native debug builds load JS differently and enable dev checks; measure release builds.

---

## 6. Step-by-Step Execution

EduVerse's team sets out to cut cold start on budget phones.

<!-- diagram: diagrams/10-worked-example.mmd -->
```mermaid
flowchart TB
    T["trace cold start<br/>on a budget phone"] --> F["find serial work<br/>before first frame"]
    F --> D["defer analytics · remote config"]
    D --> P["read session in parallel<br/>lazy DI bindings"]
    P --> B["add Baseline Profile"]
    B --> G["gate in CI · watch vitals"]
```

**Step 1 — Measure in the field:** Android vitals and MetricKit confirm cold start p90 of 4.2 s on the budget tier versus 1.6 s on flagships. Budget phones are 60% of EduVerse's users, so this tier gets the budget.

**Step 2 — Reproduce in the lab:** A Macrobenchmark cold-start test runs on a budget reference phone in CI: 10 iterations, release build. The baseline matches the field's shape.

**Step 3 — Trace:** A Perfetto trace of one cold start shows the main thread busy in `Application.onCreate` for most of a second: crash reporter, dependency-injection graph, analytics SDK, then a **blocking remote-config fetch**, then reading the session — all serial, before the first Activity even starts.

**Step 4 — Model the critical path:** The team writes the startup tasks and dependencies down. App-level work before the first frame takes 940 ms, all on one chain ([Kotlin example](#10-kotlin-example)).

**Step 5 — Defer:** Analytics initializes with a cheap queue and uploads later; remote config uses cached values at startup and refreshes after the first frame.

**Step 6 — Parallelize and shrink:** The session is read on an I/O thread while dependency injection runs; DI bindings become lazy, shrinking the graph built at launch. App-level work before the first frame drops to 260 ms — 680 ms off this phase.

**Step 7 — Compile ahead:** A Baseline Profile generated from the startup and timetable journeys is added; the benchmark compares `CompilationMode.None()` and `Partial()` to confirm the gain on cold starts.

**Step 8 — Guard and verify:** The benchmark becomes a nightly CI gate with a 5% tolerance ([Dart example](#11-dart-example)). After release, the team watches the field p90 for the budget tier during staged rollout to confirm users see the improvement.

---

## 7. Time Complexity

### Critical Path

With dependencies, startup time is the **longest path** through the task graph, not the sum of all tasks:

* **Serial on one thread:** time = Σ task costs.
* **With parallelism:** time = max over paths of Σ costs along the path.
* Computing it is O(tasks + dependencies) with memoization or a topological order.

### Amdahl's Law

If a fraction **p** of startup time is sped up by a factor **s**, the overall speedup is 1 ÷ ((1 − p) + p ÷ s). Optimizing a task that is 10% of the critical path by 2× saves only 5%. Optimize what dominates the critical path first — and remember that work off the critical path doesn't count at all.

| Change | Effect on first frame |
| ------ | --------------------- |
| Speed up work on the critical path | Reduces it directly |
| Speed up work off the critical path | None |
| Move critical work to a background thread with nothing waiting on it | Removes it from the path |
| Add a dependency from the first frame to a slow task | Lengthens the path |

### Other Costs

| Operation | Cost | Grows with |
| --------- | ---: | ---------- |
| Class loading and verification | O(classes touched at startup) | Code size on the startup path |
| Layout inflation | O(views in the first screen) | Screen complexity |
| Reading cached data | O(bytes read) | Cache size — read only what the first screen shows |
| Network on the critical path | Round-trip time × requests | Network quality — avoid entirely |

---

## 8. Space Complexity

### App Size

<!-- diagram: diagrams/11-app-size.mmd -->
```mermaid
flowchart TB
    AAB["App Bundle"] --> SPLIT["store builds per device<br/>ABI · density · language"]
    SPLIT --> DL["download size<br/>compressed"]
    DL --> INST["install size<br/>extracted + compiled code"]
    INST --> DATA["plus data and caches<br/>over time"]
```

| Size | What it is | How to reduce |
| ---- | ---------- | ------------- |
| Download size | Compressed package for one device | App Bundles (per-ABI, per-density, per-language splits), R8, WebP/AVIF images |
| Install size | Extracted code, resources and compiled code on the device | Fewer native libraries, smaller assets, on-demand modules |
| Data over time | Databases, caches, downloads | Cache limits, user controls ([Offline-First](../offline-first/README.md)) |

On-demand delivery — **Play Feature Delivery** on Android and **On-Demand Resources** on iOS — keeps rarely used features and large assets out of the initial download.

### Memory

Memory is several budgets ([Android](../android/README.md#8-memory-budgets), [iOS](../ios/README.md#8-memory-budgets)). Large consumers are decoded images (width × height × 4 bytes), video buffers, ML models and leaked screens. A smaller footprint means fewer background kills and fewer cold starts.

---

## 9. Advantages and Risks

**Advantages of a performance program:**

* Users on every device tier get a usable app; engagement and conversion improve.
* Regressions are caught per change, when they're cheap to fix.
* Budgets turn vague "make it faster" requests into concrete, owned targets.
* Store quality signals stay healthy.

**Risks:**

* **Measuring the wrong build** — debug builds, emulators or flagships only.
* **Averages** — hiding the tail where users suffer.
* **Noisy benchmarks** — false alarms erode trust in the gate; too-loose tolerances miss real regressions.
* **Optimizing off the critical path** — effort with no user-visible gain.
* **Hidden startup work** — SDKs that auto-initialize through content providers or static initializers.
* **One-off sprints** — gains that erode without gates.
* **Thermal and battery state** — results that change as the device heats up.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

Computing the startup critical path for a task graph, before and after deferring and parallelizing work. Durations are illustrative milliseconds of app-level work on a budget phone.

```kotlin
/** One piece of startup work with its cost and what must finish before it can start. */
data class Task(val name: String, val ms: Int, val deps: List<String> = emptyList())

/**
 * Earliest finish time of [target] if independent tasks run in parallel:
 * finish(t) = t.ms + max(finish(dep)). The chain that sets the maximum is the critical path.
 */
fun criticalPath(tasks: List<Task>, target: String): Pair<Int, List<String>> {
    val byName = tasks.associateBy { it.name }
    val memo = mutableMapOf<String, Pair<Int, List<String>>>()
    fun finish(name: String): Pair<Int, List<String>> = memo.getOrPut(name) {
        val t = byName.getValue(name)
        val slowestDep = t.deps.map(::finish).maxByOrNull { it.first } ?: (0 to emptyList())
        (slowestDep.first + t.ms) to (slowestDep.second + name)
    }
    return finish(target)
}

fun main() {
    val before = listOf(
        Task("crashReporter", 30),
        Task("diGraph", 120, listOf("crashReporter")),
        Task("analyticsSdk", 180, listOf("diGraph")),
        Task("remoteConfig", 400, listOf("analyticsSdk")),     // network fetch blocking startup
        Task("readSession", 60, listOf("remoteConfig")),
        Task("firstFrame", 150, listOf("readSession")),
    )
    val after = listOf(
        Task("crashReporter", 30),
        Task("diGraph", 80, listOf("crashReporter")),         // lazy bindings: smaller graph at startup
        Task("readSession", 60),                              // starts at once on an I/O thread
        Task("firstFrame", 150, listOf("diGraph", "readSession")),
        Task("analyticsSdk", 180, listOf("firstFrame")),       // deferred until after first frame
        Task("remoteConfig", 400, listOf("firstFrame")),       // cached values now; refresh later
    )
    for ((label, plan) in listOf("before" to before, "after" to after)) {
        val (ms, path) = criticalPath(plan, "firstFrame")
        println("$label: first frame at $ms ms via ${path.joinToString(" → ")}")
    }
}
```

Output:

```
before: first frame at 940 ms via crashReporter → diGraph → analyticsSdk → remoteConfig → readSession → firstFrame
after: first frame at 260 ms via crashReporter → diGraph → firstFrame
```

What happens internally:

* `finish` is memoized depth-first search: each task's earliest finish is its cost plus the latest-finishing dependency. Each task is computed once, so the cost is O(tasks + dependencies).
* Before: everything is one chain, so the first frame waits for the sum, 940 ms.
* After: `readSession` (60 ms) runs alongside `crashReporter → diGraph` (110 ms), so the first frame starts at 110 ms and finishes at 260 ms. Analytics and remote config still run — just after the user sees something.
* Notice that `readSession` is no longer on the critical path: making it faster now would save nothing. That's the practical lesson of critical-path thinking.

---

## 11. Dart Example

A CI regression gate: compare a candidate build's cold-start samples with the baseline at p50 and p90.

```dart
/// Nearest-rank percentile: the smallest sample with at least p% of samples at or below it.
int percentile(List<int> samples, double p) {
  final sorted = [...samples]..sort();
  final rank = (p / 100 * sorted.length).ceil().clamp(1, sorted.length);
  return sorted[rank - 1];
}

/// CI gate: fail if the candidate's median or p90 regresses by more than [tolerance].
String gate(List<int> baseline, List<int> candidate, {double tolerance = 0.05}) {
  final report = <String>[];
  var failed = false;
  for (final p in [50.0, 90.0]) {
    final b = percentile(baseline, p);
    final c = percentile(candidate, p);
    final change = (c - b) / b;
    final bad = change > tolerance;
    failed |= bad;
    report.add('p${p.toInt()}: $b → $c ms (${(change * 100).toStringAsFixed(1)}%)${bad ? ' ✗' : ''}');
  }
  return '${report.join(', ')} → ${failed ? 'FAIL' : 'PASS'}';
}

void main() {
  // Cold-start times (ms) from 10 runs each on the same reference device.
  const baseline = [812, 798, 845, 790, 830, 805, 1020, 815, 801, 822];
  const candidateA = [805, 810, 799, 840, 795, 818, 990, 808, 812, 803];
  const candidateB = [880, 905, 872, 1150, 890, 868, 915, 899, 884, 1102];
  print('A: ${gate(baseline, candidateA)}');
  print('B: ${gate(baseline, candidateB)}');
}
```

Output:

```
A: p50: 812 → 808 ms (-0.5%), p90: 845 → 840 ms (-0.6%) → PASS
B: p50: 812 → 890 ms (9.6%) ✗, p90: 845 → 1102 ms (30.4%) ✗ → FAIL
```

* With 10 samples, nearest-rank p50 is the 5th smallest value and p90 the 9th, so a single outlier (the 1020 ms baseline run) doesn't move them — robustness that a mean wouldn't have.
* Candidate A is within noise and passes. Candidate B is slower everywhere and much slower in the tail, so it fails.
* Real gates add more iterations, compare against a rolling baseline and may use statistical tests; a 5% tolerance is a starting point to tune against observed noise on your devices.

---

## 12. Android Example

Measuring cold start with Macrobenchmark, generating a Baseline Profile, and keeping SDK initialization cheap with App Startup.

```kotlin
import androidx.benchmark.macro.CompilationMode
import androidx.benchmark.macro.StartupMode
import androidx.benchmark.macro.StartupTimingMetric
import androidx.benchmark.macro.junit4.BaselineProfileRule
import androidx.benchmark.macro.junit4.MacrobenchmarkRule
import androidx.test.ext.junit.runners.AndroidJUnit4
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

/** Measures EduVerse cold start on a real device, with and without a Baseline Profile. */
@RunWith(AndroidJUnit4::class)
class StartupBenchmark {
    @get:Rule val rule = MacrobenchmarkRule()

    @Test fun coldStartNoProfile() = startup(CompilationMode.None())
    @Test fun coldStartWithProfile() = startup(CompilationMode.Partial())   // uses the app's Baseline Profile

    private fun startup(mode: CompilationMode) = rule.measureRepeated(
        packageName = "com.eduverse.app",
        metrics = listOf(StartupTimingMetric()),      // timeToInitialDisplay, timeToFullDisplay
        compilationMode = mode,
        startupMode = StartupMode.COLD,
        iterations = 10,
    ) {
        pressHome()
        startActivityAndWait()
    }
}

/** Generates the Baseline Profile by recording which code the critical journeys run. */
@RunWith(AndroidJUnit4::class)
class BaselineProfileGenerator {
    @get:Rule val rule = BaselineProfileRule()

    @Test fun generate() = rule.collect(packageName = "com.eduverse.app") {
        pressHome()
        startActivityAndWait()            // startup path
        // then scroll the timetable and open a lesson, so those paths are compiled too
    }
}
```

```kotlin
import android.content.Context
import androidx.startup.Initializer

/** Analytics needs to exist at startup, but cheaply: it only queues events until later. */
class AnalyticsInitializer : Initializer<Analytics> {
    override fun create(context: Context): Analytics = Analytics(context.applicationContext)
    override fun dependencies(): List<Class<out Initializer<*>>> = emptyList()
}

class Analytics(private val context: Context) {
    private val queue = ArrayDeque<String>()
    fun log(event: String) { queue += event }          // network upload happens later, in WorkManager
}
```

What happens internally:

* The benchmark runs in a separate test module against a release-like build of the app. Each iteration kills the process, launches the app and reads startup timings from a system trace, so the measurement includes process creation.
* `CompilationMode.None()` measures the worst case (no ahead-of-time compilation); `Partial()` installs the app's Baseline Profile first, showing what users get after installing from the Play Store.
* `BaselineProfileRule.collect` records the classes and methods executed during the journey and writes them as a profile, which the Baseline Profile Gradle plugin packages into the app.
* App Startup's `Initializer` replaces per-library content providers with one, and its `dependencies()` makes initialization order explicit. The analytics object itself does almost nothing at creation; uploads are scheduled later.
* In the app, call `reportFullyDrawn()` once real content is on screen, so `timeToFullDisplay` is measured too.

---

## 13. Flutter Example

Starting with only what the first screen needs, deferring the rest until after the first frame, and marking phases in the timeline.

```dart
import 'dart:developer';

import 'package:flutter/widgets.dart';

/// Starts the app with only what the first screen needs; everything else waits for the first frame.
Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  final session = await Timeline.timeSync('readSession', loadSession);   // visible in DevTools' timeline
  runApp(EduVerseApp(session: session));

  WidgetsBinding.instance.addPostFrameCallback((_) {
    // The first frame is on screen: now warm up non-critical services.
    final task = TimelineTask()..start('deferredInit');
    Future.wait([initAnalytics(), refreshRemoteConfig()]).whenComplete(task.finish);
  });
}

Future<String?> loadSession() async => null;        // read a small token from secure storage
Future<void> initAnalytics() async {}
Future<void> refreshRemoteConfig() async {}         // cached values are used until this completes

class EduVerseApp extends StatelessWidget {
  const EduVerseApp({super.key, required this.session});
  final String? session;

  @override
  Widget build(BuildContext context) => Directionality(
        textDirection: TextDirection.ltr,
        child: Center(child: Text(session == null ? 'Sign in' : 'Timetable')),
      );
}
```

* Every `await` before `runApp` delays the first frame; here only the session read remains, because the first screen depends on it.
* `addPostFrameCallback` runs once the first frame has been produced, the natural place to start deferred work.
* `Timeline.timeSync` and `TimelineTask` add named slices that appear in DevTools' performance view and in `flutter run --trace-startup` output, so app-level phases are visible next to the engine's.
* Flutter's own startup (loading the engine and AOT snapshot) is fixed per app; keeping `main()` lean and the first screen simple is what the app controls.

---

## 14. iOS Example

Custom intervals with `os_signpost`, and real-user launch and hang metrics from MetricKit.

```swift
import MetricKit
import os

/// Custom intervals show up in Instruments and in MetricKit's signpost metrics.
let startupLog = OSLog(subsystem: "com.eduverse.app", category: .pointsOfInterest)

func loadTimetable() {
    let id = OSSignpostID(log: startupLog)
    os_signpost(.begin, log: startupLog, name: "LoadTimetable", signpostID: id)
    // ... read cached timetable, build view models ...
    os_signpost(.end, log: startupLog, name: "LoadTimetable", signpostID: id)
}

/// Receives daily aggregated metrics and diagnostics from real users' devices.
final class MetricsReceiver: NSObject, MXMetricManagerSubscriber {
    func start() { MXMetricManager.shared.add(self) }

    func didReceive(_ payloads: [MXMetricPayload]) {
        for payload in payloads {
            if let launch = payload.applicationLaunchMetrics {
                upload(name: "launch", json: launch.jsonRepresentation())   // time-to-first-draw histogram
            }
            if let hangs = payload.applicationResponsivenessMetrics {
                upload(name: "hangs", json: hangs.jsonRepresentation())
            }
        }
    }

    func didReceive(_ payloads: [MXDiagnosticPayload]) {
        payloads.forEach { upload(name: "diagnostics", json: $0.jsonRepresentation()) }   // hang and crash call stacks
    }

    private func upload(name: String, json: Data) { /* send to the observability backend */ }
}
```

* The `pointsOfInterest` category makes signposts appear in Instruments' Points of Interest track, aligned with the App Launch template's phases.
* MetricKit delivers aggregated payloads — launch-time histograms, hang rates, memory, disk writes, battery — about once a day, and diagnostic payloads with call stacks for hangs and crashes. They come from real devices, with no sampling code in the app.
* `XCTApplicationLaunchMetric` in XCTest performance tests measures launch in CI, and Xcode Organizer shows the same field metrics without any code.

---

## 15. React Native Example

Deferring non-critical setup until after the first screen's interactions and animations finish.

```tsx
import { useEffect } from 'react';
import { InteractionManager } from 'react-native';

/** Runs non-critical setup after the first screen's animations and interactions have finished. */
export function useDeferredInit(init: () => void) {
  useEffect(() => {
    const task = InteractionManager.runAfterInteractions(init);
    return () => task.cancel();                    // skip it if the screen unmounts first
  }, [init]);
}
```

* `runAfterInteractions` waits until running animations and touch interactions complete, so deferred work doesn't compete with the first screen's transitions on the JS thread.
* The returned handle's `cancel()` runs in the effect cleanup, so leaving the screen early doesn't run stale setup.
* Other React Native startup levers: Hermes bytecode (no parsing at launch), lazy TurboModules ([React Native](../react-native/README.md#11-dart-example)), inline `require` for rarely used modules, and fewer native modules initializing eagerly.

---

## 16. FinTech Example

### PayFlow's Budgets Live in Other People's Apps

Because the PayFlow SDK runs inside merchants' apps, its costs become theirs.

| PayFlow budget | Target (example) | Why |
| -------------- | ---------------: | --- |
| SDK cost at merchant app launch | ~0 ms on the main thread | Initialize lazily on first checkout, never at app start |
| SDK download size contribution | < 1.5 MB per ABI | Merchants are judged on app size |
| Checkout screen visible after tap | < 300 ms p90 | Users abandon slow checkouts |
| Payment API latency | p90 < 800 ms, p99 < 2 s | Predictable confirmation; timeouts and retries designed around it ([Reliability](../../08-system-design/reliability/README.md)) |
| Memory during checkout | < 30 MB added | Merchant apps may already be large |

* The checkout screen's assets and code paths are in the SDK's own Baseline Profile (consumer profiles are merged into the app's).
* The SDK pre-connects to the payment API (TLS handshake) when the cart screen appears, so the first request doesn't pay the connection cost on the critical path.
* Each SDK release publishes its size and startup impact, measured in a sample merchant app ([SDK Engineering](../sdk-engineering/README.md)).

---

## 17. EdTech Example

| EduVerse problem | Fix |
| ---------------- | --- |
| 140 MB download | App Bundle splits, WebP images, video tutorials streamed instead of bundled, AI model downloaded on demand |
| Cold start on budget phones | Critical-path work deferred; Baseline Profile; cached timetable shown first |
| Battery during video lessons | Hardware decoding, adaptive bitrate tuned for small screens, no polling while playing, screen-off audio mode |
| Background drain | Sync batched with WorkManager constraints; no exact alarms for non-urgent work |
| Memory with video + AI tutor | Release the model when the tutor closes; downsample thumbnails |

<!-- diagram: diagrams/12-power.mmd -->
```mermaid
flowchart TB
    W["work"] --> R["radio wake-up<br/>stays on after transfer"]
    W --> C["CPU · wakelocks"]
    W --> G["GPU · screen"]
    W --> L["GPS · sensors"]
    R --> B["batch requests ·<br/>prefetch on Wi-Fi"]
```

The radio is a large, hidden battery cost: after each transfer, a cellular radio stays in a high-power state for a few seconds before dropping back. Many small requests spread out keep it awake; batching requests together and prefetching on Wi-Fi lets it sleep.

---

## 18. AI Example

### On-Device Models Are a Performance Problem First

Model size is parameters × bits per parameter:

| 1-billion-parameter model | Bits per weight | Size |
| ------------------------- | --------------: | ---: |
| FP32 | 32 | 4 GB |
| FP16 | 16 | 2 GB |
| INT8 | 8 | 1 GB |
| INT4 | 4 | 0.5 GB |

* **Download:** a model this size can't ship in the app; it's downloaded on demand, on Wi-Fi, with resume support.
* **Memory:** loading even a 0.5 GB model can trigger background kills on a 3–4 GB phone ([Android §18](../android/README.md#18-ai-example), [iOS §18](../ios/README.md#18-ai-example)). Memory-mapping weights keeps them as clean, reloadable pages.
* **Latency metrics:** time to load the model, **time to first token**, and tokens per second — each with percentiles per device tier.
* **Thermal:** sustained inference heats the phone; the OS lowers clock speeds and tokens per second drop. Measure over minutes, not seconds, and watch thermal state APIs.
* **Fallbacks:** if a device is too slow or too hot, use a smaller model or a server model.

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing app-quality signals for a store, you would measure cold start, ANRs and battery from real devices and compare apps by device tier. |
| **Razorpay** | If designing a checkout SDK, you would initialize lazily on first payment and publish each release's size and startup impact. |
| **Juspay** | If designing a payments SDK used by large merchant apps, you would pre-warm network connections on the cart screen to keep checkout off the critical path. |
| **PhonePe** | If designing for entry-level phones, you would set cold-start budgets per device tier and gate releases on field metrics. |
| **Physics Wallah** | If designing long video lessons, you would track battery drain per hour and use hardware decoding with adaptive bitrate. |
| **Teachmint** | If designing for schools with limited data, you would keep the download small with on-demand modules and streamed media. |

---

## 20. Architecture Insight

A Staff Engineer runs performance as a **continuous program with budgets**, not as occasional heroics.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Startup work | Initialize everything early — simple, later screens instant | Lazy and deferred — fast first screen, more care |
| Measurement | Lab only — repeatable | Field only — real; best: both |
| Gates | Strict tolerance — catches small regressions, noisy | Loose tolerance — quiet, misses creeping regressions |
| Size | Bundle everything — works offline at install | On-demand delivery — small download, more states |
| Ownership | Central performance team fixes things | Feature teams own budgets — scales, needs tooling |

How experienced teams apply this:

* **Budgets per device tier**, derived from field data, owned by named teams.
* **Release builds only**, on reference devices, for every measurement.
* **Gates in CI** (startup, scroll, size) and **gates in rollout** (field p90, ANR, crash rate).
* **Critical-path reviews** for any change that touches startup, and a rule that SDKs initialize lazily.
* **Dashboards by version and tier**, reviewed weekly, so regressions are noticed within days.

Experienced engineers ask:

> "What is on the critical path for the slowest 10% of our users — and who owns it?"

---

## 21. Design Decision Lab

**Scenario:** EduVerse's cold start p90 on budget phones is 4.2 s. A product manager proposes a branded splash screen that stays up while the app loads everything — analytics, remote config, the timetable and recommendations — so the home screen appears "complete".

**Should the team:**

* **Option A** — Keep the startup work as it is and show a longer, nicer splash screen while it runs?
* **Option B** — Shorten the critical path: show a cached timetable as soon as possible, defer analytics and remote-config refresh, parallelize independent work, add a Baseline Profile, and guard cold start with a CI benchmark?

<!-- diagram: diagrams/13-startup-decision.mmd -->
```mermaid
flowchart TB
    Start["cold start too slow<br/>on budget phones"] --> A
    Start --> B
    subgraph A["Option A — longer splash"]
        A1["preload everything<br/>behind branding"] --> A2["same wait · looks<br/>intentional · still slow"]
    end
    subgraph B["Option B — shorten the path"]
        B1["defer · parallelize ·<br/>Baseline Profiles"] --> B2["first screen sooner ·<br/>guarded in CI"]
    end
    A ~~~ B
    B --> Pick["Choose B"]
```

**Discussion:** Option A changes how the wait looks, not how long it is. Students still wait four seconds on budget phones; worse, everything (including a network fetch) now blocks the first screen, so a slow network makes startup even slower. A splash screen is fine for brand display during the unavoidable part of startup — Android 12+ and iOS show one anyway — but it isn't a fix.

Option B removes work from the path the user waits on. The cached timetable appears in a fraction of the time; fresh data and non-critical services arrive moments later without blocking. The Baseline Profile speeds up the code that remains, and the CI gate keeps the next SDK from quietly undoing the work.

Production teams choose **Option B**.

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

* Mobile performance spans startup, responsiveness, memory, app size, network and power; each needs its own metrics.
* Cold start matters most; its time is set by the critical path, not the sum of all work.
* Defer, parallelize and shrink critical-path work; Baseline Profiles, R8 and fewer dynamic frameworks make remaining code start faster.
* Measure release builds in the lab (repeatable, per change) and in the field (real users), using percentiles by device tier.
* Budgets with owners, CI regression gates and rollout gates keep performance from eroding.
* App size, memory and battery are budgets too: split and stream assets, release memory, batch network work.
* On-device AI is a performance problem first: size, memory, time to first token and thermal limits.

**Next chapters:** [Offline-First](../offline-first/README.md) · [SDK Engineering](../sdk-engineering/README.md) · [Rendering](../rendering/README.md)
