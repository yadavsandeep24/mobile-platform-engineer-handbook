# Staff Engineer Interviews

> **Volume 9 – Interview**
>
> *"A senior engineer solves the problem in front of them. A staff engineer decides which problems the organization should be solving."*

---

## 1. Introduction

PayFlow is hiring a staff mobile engineer. In the strategy round, the interviewer — a director — describes a real situation:

> *"We have three apps: the consumer wallet, the merchant dashboard and the checkout SDK. Each has its own networking stack. We had three networking-related incidents last quarter, and every new API integration takes weeks. You join next month. What do you do in your first six months?"*

**Candidate A** answers in one breath: "I'd build one shared networking library with the best of all three and migrate everything to it. I've done this before; it should take about a quarter." Confident, technically capable — and missing almost everything a staff engineer does. Who agreed to this? What if the three stacks differ for good reasons? What happens to feature work during a quarter-long migration? How would anyone know it worked?

**Candidate B** starts differently. "First I'd want to understand why there are three stacks — they may have different constraints, like the SDK needing tiny dependencies. I'd spend the first month listening to each team and gathering data: incident root causes, integration times, where the code diverges. If the diagnosis is that retries, auth and timeouts behave inconsistently with no one owning them, I'd start by agreeing a shared policy and applying it in all three stacks — cheap and immediately useful. Then pilot one platform client in one app on one feature, measure it, and migrate incrementally behind flags. I'd write it up as an RFC, pre-wire it with the three tech leads and the director, and define success up front: fewer networking incidents and faster integrations. And I'd find an engineer on each team to own their migration, so it doesn't depend on me."

<!-- diagram: diagrams/01-two-answers.mmd -->
```mermaid
flowchart TB
    Q["Three apps, three networking stacks,<br/>repeated incidents. Your first 6 months?"]
    Q --> A["Answer A<br/>rewrite all three onto<br/>one library now"]
    Q --> B["Answer B<br/>listen, measure, diagnose,<br/>phase, align, measure again"]
    A --> AR["Big risk, no buy-in,<br/>no evidence"]
    B --> BR["A plan teams can follow<br/>and leaders can fund"]
```

Both candidates could build the library. Only Candidate B described **staff-level work**: diagnosing, sequencing, aligning, measuring and multiplying others.

**Staff engineer** is typically the first level above senior on an individual-contributor career track. A staff interview loop tests whether you can operate at that scope: technical leadership across teams, strategy under ambiguity and impact through other people. This chapter covers how staff loops differ, how to answer strategy and past-project questions, and the system-level thinking — budgets, SLOs, observability, rollout — that staff answers are expected to include.

### Learning Objectives

After completing this chapter, you will be able to:

* Explain what changes at staff level, and how the interview loop reflects it.
* Answer open-ended strategy questions with a seven-step framework.
* Present a past project deep dive at staff scope.
* Use SLOs, error budgets, performance budgets and rollout strategy in answers.
* Describe how you align teams through writing and pre-wiring.
* Choose between big-bang and incremental change, and explain why.
* Show staff-level thinking in Android, iOS, Flutter, React Native, FinTech, EdTech and AI contexts.

---

## 2. Why Do Companies Run Staff Loops?

### The Job Is Different

At senior level, impact mostly comes from your own excellent work and leading your team's projects. At staff level, impact comes from **changing what many engineers do**: setting technical direction, resolving cross-team problems nobody owns, raising the quality bar and growing other engineers.

<!-- diagram: diagrams/02-staff-scope.mmd -->
```mermaid
flowchart TB
    Se["Senior engineer<br/>leads a team's project ·<br/>deep in one area"]
    Se --> St["Staff engineer<br/>sets direction across teams ·<br/>multiplies others"]
    St --> O1["Strategy<br/>where we go, why"]
    St --> O2["Alignment<br/>getting teams to agree"]
    O1 ~~~ O3
    O2 ~~~ O4
    St --> O3["Execution<br/>phased, measured"]
    St --> O4["People<br/>mentoring, sponsoring"]
```

Will Larson's book *Staff Engineer* describes four common shapes the role takes: the **Tech Lead** (guides one team's approach and execution), the **Architect** (owns direction for a critical area), the **Solver** (goes deep on hard problems wherever they arise) and the **Right Hand** (extends a senior leader's reach across an organization). Knowing which shape a role needs helps you choose which stories to tell.

### Mis-hiring Is Expensive

A staff engineer influences many teams' decisions. A strong one makes dozens of engineers more effective; a poor fit can push an organization in a costly direction. So staff loops look for evidence of judgement, influence and scope — not just technical skill, which is assumed.

> **Clarification:** Titles vary. Some companies call this level "Principal", "Lead" or "Senior Staff", and responsibilities differ. Ask the recruiter what the level means at that company and which archetype the team needs.

### Staff vs Principal

At most companies that use both titles, **principal** is the level above staff on the individual-contributor track. The difference is mainly **scope** — how far your impact reaches — and **time horizon** — how far ahead you plan.

<!-- diagram: diagrams/15-ic-ladder.mmd -->
```mermaid
flowchart TB
    Se["Senior · a team's project<br/>months ahead"]
    St["Staff · several teams or one large area<br/>about 6–18 months ahead"]
    Ss["Senior staff · at some companies<br/>a large area across many teams"]
    Pr["Principal · an organization or company<br/>multi-year direction"]
    Di["Distinguished / Fellow · rare<br/>industry-level impact"]
    Se --> St --> Ss --> Pr --> Di
```

| | Staff engineer | Principal engineer |
| --- | --- | --- |
| **Scope** | Several teams, or one large area such as mobile networking | An organization or the whole company, often several product lines |
| **Time horizon** | Roughly 6–18 months | Multi-year direction |
| **Typical problems** | Cross-team problems nobody owns: consolidating stacks, performance budgets, an SDK's API strategy | Company-level bets: platform and framework strategy, architecture across products, large build-vs-buy decisions |
| **Works most with** | Tech leads, engineering managers, directors | Directors, VPs, the CTO, sometimes customers and partners |
| **How impact happens** | Leading key initiatives, aligning teams, mentoring senior engineers | Setting technical vision, shaping which initiatives exist, growing staff engineers |
| **Hands-on work** | Still writes meaningful code and reviews deeply | Codes less; goes deep on the most critical or risky problems |
| **Rough management peer** | Senior manager or director | Director or senior director |

A PayFlow example: a **staff** engineer consolidates the three apps' networking stacks and sets up SLOs for checkout. A **principal** engineer decides PayFlow's multi-year mobile platform strategy — native or cross-platform, how the apps and the SDK share a core, where to invest — and coaches the staff engineers who lead each piece.

**In interviews**, a principal loop has the same shape as the staff loop in [§4](#4-how-the-loop-works), with a higher bar: strategy questions are company-wide, the past project deep dive must show organization-wide impact sustained over years, and there's more weight on technical vision and working with executives. Principal roles are few, so companies often look for an established track record at that scope, not only strong interviews.

> **Clarification:** Levels aren't standard across companies. At some, "Principal" is the level directly above senior — roughly what others call staff. Others add "Senior Staff" between staff and principal, and "Distinguished" or "Fellow" above it. "Developer" versus "engineer" in the title makes no real difference. Compare roles by scope and expectations, not by title.

---

## 3. Problem Statement

> **How does an engineer show, in a handful of interviews, that they can set direction and deliver impact across teams — not just do excellent work themselves?**

### EduVerse

EduVerse has grown from one app team to eight teams across Android, iOS and Flutter, plus an AI group. Offline sync is implemented three different ways, low-end device performance is nobody's job, and every team wants AI features. A staff engineer here must pick the few problems that matter most, get teams to agree on solutions and leave behind systems that work without them.

### PayFlow

PayFlow's mobile surface spans a consumer app, a merchant dashboard and an SDK embedded in thousands of other apps. Reliability problems cross team boundaries, and the SDK's API is a commitment for years. A staff engineer here balances reliability, compliance, developer experience and delivery speed, and must make the trade-offs explicit for leadership.

### Engineering Challenge

| Staff-level problem | What a strong answer covers |
| ------------------- | --------------------------- |
| Consolidating duplicated platforms | Diagnosis, phased migration, ownership, success metrics |
| Setting performance budgets | Metrics, targets, enforcement, team ownership |
| Choosing native vs cross-platform | Proof of concept, measurement, incremental adoption, exit criteria |
| Raising reliability | SLOs, error budgets, rollout gates, incident process |
| Introducing AI features safely | Shared platform, evaluation, cost controls, safety |
| Growing engineers | Mentoring, sponsoring, delegation, documentation |

Candidates must decide:

* How much to diagnose before proposing?
* How to sequence change so each step delivers value?
* How to get buy-in from teams they don't manage?
* How to measure success, and how to make the change outlast them?

---

## 4. How the Loop Works

<!-- diagram: diagrams/03-staff-loop.mmd -->
```mermaid
flowchart TB
    L["Staff interview loop"]
    L --> A["Architecture /<br/>system design"]
    L --> B["Technical strategy<br/>or org problem"]
    A ~~~ C
    B ~~~ D
    L --> C["Past project<br/>deep dive"]
    L --> D["Leadership /<br/>behavioural"]
    C ~~~ E
    L --> E["Coding or domain depth<br/>often lighter"]
```

| Round | What it looks like | What it measures |
| ----- | ------------------ | ---------------- |
| Architecture / system design | A larger, more ambiguous design, often cross-team | Breadth, trade-offs, platform thinking |
| Technical strategy | "Here's our situation. What would you do?" | Diagnosis, sequencing, alignment, judgement |
| Past project deep dive | You present your most significant project; the interviewer probes for 45–60 min | Real scope, your role, decisions and their outcomes |
| Leadership / behavioural | Influence, conflict, mentoring, failure — at staff scope | How you work through others ([Behavioral Interviews](../behavioral/README.md)) |
| Coding or domain depth | Often one round, sometimes lighter | Technical credibility |

Some companies also ask for a **writing sample** or a short written design, because staff engineers lead largely through documents.

### The Past Project Deep Dive

This round is unique to senior and staff loops. Prepare one or two projects you can discuss for an hour:

1. **Context** — the business problem and why it mattered.
2. **Your role** — precisely what you owned and led.
3. **The hard decisions** — alternatives considered and why you chose as you did.
4. **Alignment** — who disagreed, and how you got to a decision.
5. **Execution** — phases, setbacks and how you adapted.
6. **Results** — measured impact, and what happened after you moved on.
7. **Reflection** — what you'd do differently.

Interviewers will dig into any of these. If a decision was really someone else's, say so — the round is designed to find out.

---

## 5. The Framework: Answering Strategy Questions

<!-- diagram: diagrams/04-strategy-framework.mmd -->
```mermaid
flowchart TB
    S1["1 · Context<br/>who, what, constraints"]
    S2["2 · Diagnose<br/>root cause, with data"]
    S3["3 · Options<br/>2–3 real alternatives"]
    S4["4 · Decide<br/>trade-offs, reversibility"]
    S5["5 · Plan<br/>phases, milestones"]
    S6["6 · Align<br/>RFC, stakeholders"]
    S7["7 · Measure and sustain<br/>metrics, owners"]
    S1 --> S2 --> S3 --> S4 --> S5 --> S6 --> S7
```

| Step | What you do | What it shows |
| ---- | ----------- | ------------- |
| **1. Context** | Ask about teams, constraints, history, what's been tried | You don't solve problems you don't understand |
| **2. Diagnose** | Find the root cause with data, not the loudest symptom | Judgement |
| **3. Options** | Lay out two or three real alternatives, including "do less" | Breadth, honesty about trade-offs |
| **4. Decide** | Choose, with reasons; prefer reversible steps under uncertainty | Decisiveness |
| **5. Plan** | Phase the work so each phase delivers value | Execution skill |
| **6. Align** | Write it down, pre-wire stakeholders, run a review | Influence without authority |
| **7. Measure and sustain** | Define success metrics, owners and how it outlasts you | Durable impact |

### Diagnose Before You Prescribe

<!-- diagram: diagrams/05-diagnose.mmd -->
```mermaid
flowchart TB
    Sy["Symptoms<br/>3 networking incidents a quarter ·<br/>slow integrations · duplicated fixes"]
    Sy --> D1["Three stacks, three<br/>retry and auth behaviours"]
    D1 --> D2["No owner for shared<br/>networking concerns"]
    D2 --> RC["Root cause<br/>a cross-cutting concern<br/>with no platform owner"]
```

The most common staff-interview failure is jumping from a symptom to a favourite solution. Spend real time on diagnosis, out loud: "Before choosing a solution, I'd want to know whether these incidents share a cause."

### Align Through Writing

<!-- diagram: diagrams/08-rfc-flow.mmd -->
```mermaid
flowchart TB
    I["Problem with data"] --> D["Draft RFC<br/>context · options · proposal"]
    D --> P["Pre-wire key<br/>stakeholders 1:1"]
    P --> R["Open review<br/>comments, meeting"]
    R --> Dec["Decision recorded<br/>with dissent noted"]
    Dec --> E["Execution plan<br/>owners, milestones"]
```

A **design doc** or **RFC** (request for comments) states the problem with data, the options and the proposal, and invites critique. **Pre-wiring** — discussing the proposal one-to-one with key stakeholders before the group review — surfaces objections early and avoids public surprises. Record the decision and any dissent, so the reasoning is available later.

---

## 6. Worked Example

**Question:** the PayFlow networking question from the introduction.

**Step 1 — Context.** Ask: Why are there three stacks? (History: each app started separately; the SDK needs minimal dependencies.) Who owns each? (Each app team.) Is there leadership support for platform work? (Yes, if it's justified.) What's the time pressure? (The incidents are visible to leadership.)

**Step 2 — Diagnose.** In the first month, review the last year's incidents and integration timelines, and read the three stacks. Suppose the findings are: retry and timeout behaviour differ in all three; auth token refresh has three implementations, two with race conditions; nobody owns cross-cutting networking. The diagnosis: **a shared concern with no owner and no shared policy** — not "the code is bad".

**Step 3 — Options.**

| Option | Pros | Cons |
| ------ | ---- | ---- |
| A. Shared policy only (retries, auth, timeouts) applied in each stack | Fast, low risk, fixes most incidents | Still three codebases to maintain |
| B. One platform client, migrated incrementally | Long-term consistency, faster integrations | Months of work; needs an owner |
| C. Big-bang rewrite onto one client | Clean end state | High risk, value only at the end, stalls features |

**Step 4 — Decide.** A, then B. Option A addresses the incidents within weeks; Option B is the durable fix, started once A has built trust. C is rejected because its risk is concentrated and it's hard to reverse ([§21](#21-design-decision-lab)).

**Step 5 — Plan.**

<!-- diagram: diagrams/06-phased-plan.mmd -->
```mermaid
flowchart TB
    P0["Phase 0 · weeks 1–4<br/>listen, audit, baseline metrics"]
    P1["Phase 1 · months 2–3<br/>shared policy: retries, auth, timeouts<br/>applied in all three stacks"]
    P2["Phase 2 · months 3–5<br/>one platform client, piloted<br/>in one app on one feature"]
    P3["Phase 3 · month 6 onward<br/>migrate the rest incrementally,<br/>retire old stacks"]
    P0 --> P1 --> P2 --> P3
```

<!-- diagram: diagrams/07-strangler.mmd -->
```mermaid
flowchart TB
    C["Feature code"] --> F{"Remote flag<br/>per feature"}
    F -->|"migrated"| N["New platform client"]
    F -->|"not yet"| O["Old networking stack"]
    N --> M["Compare error rates<br/>and latency"]
    O --> M
    M -.- R["When the old path<br/>carries nothing · delete it"]
```

The SDK keeps a separate, dependency-free build of the client, because its constraint is real: merchant apps must not inherit PayFlow's dependency versions ([SDK Design Interviews](../sdk-design/README.md)).

**Step 6 — Align.** Write the RFC with the incident data. Pre-wire the three tech leads (what would make this work for your team?) and the director (what does success look like to you?). Agree on a small platform team, or a rotating owner from each app team, with explicit time allocated.

**Step 7 — Measure and sustain.**

| Metric | Baseline | Target |
| ------ | -------- | ------ |
| Networking-related incidents | 3 per quarter | Under 1 per quarter |
| Time to integrate a new API | Weeks | Days |
| Token refresh implementations | 3 | 1 |
| Client error rate on key endpoints | Measured per app | Tracked as an SLO |

Sustain it with an owner, documentation, a support channel and a rule that new features use the platform client. The final test of staff work: **it keeps working after you move to the next problem.**

---

## 7. Depth Expected: Budgets, SLOs, Observability and Rollout

Staff answers are expected to operate at system level. Four tools come up constantly.

### Service Level Objectives and Error Budgets

A **service level indicator (SLI)** is a measured quantity, such as the fraction of checkouts that complete without a client error. A **service level objective (SLO)** is a target for it over a window, such as 99.9% over 28 days. The **error budget** is the allowed shortfall — here 0.1% — which teams can "spend" on risky changes.

<!-- diagram: diagrams/09-error-budget.mmd -->
```mermaid
flowchart TB
    S["SLO · 99.9% of checkouts<br/>complete without a client error"]
    S --> B["Error budget · 0.1%<br/>of checkouts per 28 days"]
    B --> K{"Budget left?"}
    K -->|"plenty"| Ship["Ship features ·<br/>normal rollout speed"]
    K -->|"nearly spent"| Slow["Slow rollouts ·<br/>prioritize reliability work"]
```

Mobile SLOs differ from server SLOs: you measure on devices you don't control, data arrives late and sampled, and a fix may take weeks to reach users through app stores. So mobile SLOs lean on remote flags and staged rollouts to act quickly.

### Performance and Quality Budgets

| Budget | Example metric |
| ------ | -------------- |
| Startup | Cold start P90 on a reference mid-range device |
| Smoothness | Slow and frozen frame rates on key screens |
| Stability | Crash-free users and sessions; ANR rate |
| Size | Download size per release |
| Memory | Peak memory on key flows; out-of-memory kills |

For context, Google Play's Android vitals documentation has published "bad behaviour" thresholds — at the time of writing, about 1.09% for the user-perceived crash rate and 0.47% for the user-perceived ANR rate — above which an app's Play Store visibility may be affected. Check the current documentation before quoting them; the point is that store platforms make stability a business metric.

### Observability

Staff answers name the **signals**, not just "add monitoring": crash and ANR rates segmented by app version, OS and device tier; client-side SLIs for key flows; sync and network error rates; and alerts on version-segmented anomalies tied to rollout controls.

### Rollout Strategy

* **Staged rollouts** in the Play Console and **phased releases** in App Store Connect limit exposure.
* **Remote flags** decouple deploying code from releasing features, and act as kill switches.
* **Gates**: a rollout pauses automatically if crash rate or a key SLI regresses beyond a threshold.
* **Server-side changes** first: anything that can be fixed without an app release should be.

---

## 8. Common Mistakes

| Mistake | Why it hurts | What to do instead |
| ------- | ------------ | ------------------ |
| Prescribing before diagnosing | Signals solution-first thinking | Spend real time on context and root cause |
| "I'd rewrite it" | High risk, value only at the end | Phase the work; prefer reversible steps |
| Ignoring people and alignment | Staff impact runs through others | Describe how you'd get buy-in |
| Doing everything yourself | Doesn't scale; leaves a single point of failure | Delegate ownership; grow others |
| No success metrics | Nobody can tell if it worked | Baselines, targets and owners |
| Senior-scope stories | You may be levelled down | Stories spanning teams or the organization |
| Vague "we" in the deep dive | Hides your actual role | Be precise about what you led |
| Over-indexing on technology | Misses business context | Tie every proposal to a business or user outcome |
| Pretending there were no setbacks | Rings false | Describe setbacks and how you adapted |

---

## 9. Scoring Rubric

<!-- diagram: diagrams/10-rubric.mmd -->
```mermaid
flowchart TB
    F["Staff-level feedback"]
    F --> Sc["Scope<br/>cross-team impact"]
    F --> J["Judgement<br/>trade-offs, sequencing"]
    Sc ~~~ I
    J ~~~ M
    F --> I["Influence<br/>alignment, writing"]
    F --> M["Multiplier<br/>others get better"]
```

| Dimension | Strong signal | Weak signal |
| --------- | ------------- | ----------- |
| **Scope** | Impact across teams or the organization | Impact limited to own code or team |
| **Judgement** | Diagnoses before prescribing; sequences for value and reversibility | Jumps to favourite solutions |
| **Influence** | Aligns stakeholders through writing and pre-wiring; handles dissent | Relies on authority or persistence |
| **Multiplier** | Others grow; work continues without them | Hero who is always the bottleneck |
| **Technical depth** | Credible in the details when probed | Hand-waves at implementation |
| **Business awareness** | Connects work to users, revenue, risk and cost | Technology for its own sake |

---

## Part II — Platform Examples

At staff level, the "code" is often an architecture guardrail, a rollout mechanism or an observability hook that changes how many engineers work. Each section shows one.

---

## 10. Kotlin Example

**Staff-level artefact: module boundaries that enforce architecture.** When many teams share an Android codebase, dependency rules do more than any guideline document.

<!-- diagram: diagrams/11-module-boundaries.mmd -->
```mermaid
flowchart TB
    F1["feature:quiz"] --> API["core:network-api<br/>interfaces only"]
    F2["feature:payments"] --> API
    App["app module<br/>wires dependencies"] --> Impl["core:network-impl<br/>OkHttp, retries, auth"]
    Impl --> API
    F1 -.-x Impl
```

```kotlin
// feature/quiz/build.gradle.kts — features see only the API module.
dependencies {
    implementation(project(":core:network-api"))
}

// app/build.gradle.kts — only the app module knows the implementation.
dependencies {
    implementation(project(":feature:quiz"))
    implementation(project(":core:network-impl"))
}
```

```kotlin
// core/network-api — the contract every team codes against.
interface ApiClient {
    suspend fun <T : Any> get(path: String, decoder: (String) -> T): ApiResult<T>
}

sealed interface ApiResult<out T> {
    data class Ok<T>(val value: T) : ApiResult<T>
    data class Failure(val kind: Kind, val retryable: Boolean) : ApiResult<Nothing>
    enum class Kind { NETWORK, AUTH, SERVER, CLIENT }
}
```

What happens internally, and why it's staff work:

* Gradle won't let `feature:quiz` import anything from `core:network-impl`, because it isn't on its compile classpath. Retries, auth refresh and timeouts can be changed in one place without touching any feature.
* Because features depend on an interface, tests swap in fakes, and the implementation can be migrated (for example, to a new HTTP library) without coordinating eight teams.
* Build times improve too: changing the implementation doesn't recompile feature modules that only see the API.
* The staff move isn't writing these files; it's choosing the boundary, writing the RFC that justifies it, and making it the default for new modules.

---

## 11. Dart Example

**Staff-level artefact: a shared package with a deliberately small public surface.** EduVerse's eight teams share a Flutter design system package. Its entry file decides what's public:

```dart
// packages/edu_design/lib/edu_design.dart
library;

export 'src/buttons.dart' show EduPrimaryButton, EduSecondaryButton;
export 'src/theme.dart' show EduTheme, EduColors;
// Everything else under src/ stays private to the package.
```

What happens internally: Dart treats files under `lib/src/` as implementation details by convention, and `export … show` re-exports only the named types. Teams import `package:edu_design/edu_design.dart` and can't accidentally depend on internal helpers, so the design system team can refactor freely. Combined with semantic versioning of the package, this turns a shared folder that everyone edits into a **platform with an owner and a contract** — the organizational change is the point.

---

## 12. Android Example

**Staff-level artefact: release safety through remote flags and staged rollout.**

```kotlin
interface FeatureFlags {
    fun isEnabled(flag: Flag): Boolean
}

enum class Flag(val key: String, val defaultWhenUnknown: Boolean) {
    NEW_SYNC_ENGINE("new_sync_engine", defaultWhenUnknown = false),
}

class SyncScheduler(
    private val flags: FeatureFlags,
    private val newEngine: SyncEngine,
    private val legacyEngine: SyncEngine,
    private val metrics: Metrics,
) {
    suspend fun syncNow() {
        val useNew = flags.isEnabled(Flag.NEW_SYNC_ENGINE)
        val engine = if (useNew) newEngine else legacyEngine
        val result = engine.sync()
        metrics.record("sync_result", tags = mapOf("engine" to if (useNew) "new" else "legacy", "ok" to result.ok.toString()))
    }
}
```

What happens internally: the flag is evaluated at runtime from cached remote configuration, so the new engine can be enabled for 1%, then 10%, then everyone — and disabled within minutes if the error rate rises, without an app release. Tagging metrics by engine lets you compare the two paths directly. The staff-level part is the policy around it: every risky change ships behind a flag, the default for unknown flags is safe (`false`), the Play staged rollout pauses automatically if crash rate regresses, and flags have owners and expiry dates so they don't accumulate forever.

---

## 13. Flutter Example

**Staff-level decision: adopting Flutter incrementally in existing native apps** ("add-to-app"), rather than rewriting.

<!-- diagram: diagrams/12-add-to-app.mmd -->
```mermaid
flowchart TB
    N["Native Android / iOS app"]
    N --> W["At startup or idle time<br/>pre-warm a FlutterEngine"]
    W --> C["FlutterEngineCache<br/>key: main"]
    N --> S["User opens Lessons"]
    S --> FA["FlutterActivity /<br/>FlutterViewController<br/>with the cached engine"]
    C --> FA
```

```kotlin
// Android host app: pre-warm one engine and cache it, so the first Flutter screen opens quickly.
class EduVerseApp : Application() {
    override fun onCreate() {
        super.onCreate()
        val engine = FlutterEngine(this)
        engine.dartExecutor.executeDartEntrypoint(DartExecutor.DartEntrypoint.createDefault())
        FlutterEngineCache.getInstance().put(ENGINE_ID, engine)
    }

    companion object {
        const val ENGINE_ID = "main"
    }
}

// Opening a Flutter screen from native code.
fun openLessons(context: Context) {
    context.startActivity(FlutterActivity.withCachedEngine(EduVerseApp.ENGINE_ID).build(context))
}
```

What happens internally: starting a Flutter engine takes noticeable time and memory, so the host creates it once, runs the Dart entrypoint, and caches it. `FlutterActivity.withCachedEngine` reuses that engine, so the screen appears without the startup delay.

The staff-level discussion is the trade-off: pre-warming at app start costs memory and startup time for users who may never open a Flutter screen, so you might pre-warm later (after the first frame, or when the user nears the feature). Incremental adoption lets you measure real performance, developer productivity and hiring impact on one feature before committing the organization — with an exit path if the numbers don't support it.

---

## 14. iOS Example

**Staff-level artefact: field metrics that feed SLOs.** Apple's MetricKit delivers aggregated performance and diagnostic data from users' devices.

```swift
import MetricKit

final class FieldMetricsCollector: NSObject, MXMetricManagerSubscriber {
    private let upload: ([Data]) -> Void

    init(upload: @escaping ([Data]) -> Void) {
        self.upload = upload
        super.init()
        MXMetricManager.shared.add(self)
    }

    deinit {
        MXMetricManager.shared.remove(self)
    }

    /// Called by the system with aggregated metrics, typically about once a day.
    func didReceive(_ payloads: [MXMetricPayload]) {
        upload(payloads.map { $0.jsonRepresentation() })
    }

    /// Called with diagnostics such as crashes and hangs.
    func didReceive(_ payloads: [MXDiagnosticPayload]) {
        upload(payloads.map { $0.jsonRepresentation() })
    }
}
```

What happens internally: the system collects metrics such as launch time, hang rate, memory and battery usage, and delivers them to subscribers in daily aggregated payloads (and diagnostics such as crash and hang reports). The app forwards the JSON to its backend, where it's segmented by app version and device.

The staff-level work is turning that data into decisions: defining which metrics become SLOs for each team, setting targets, building version-segmented dashboards, and connecting them to phased-release decisions in App Store Connect.

---

## 15. React Native Example

**Staff-level decision: brownfield adoption.** EduVerse might decide that new features are built in React Native inside the existing native apps.

```ts
import { AppRegistry } from 'react-native';
import { LessonsScreen } from './src/LessonsScreen';

// Registers a root component the native app can host in its own screen.
AppRegistry.registerComponent('LessonsScreen', () => LessonsScreen);
```

What happens internally: the native app creates a React Native host view (using the platform's React Native host APIs) for the registered name `LessonsScreen`, and React Native renders that component into it. Native navigation stays in charge; React Native owns the screen's contents.

The staff questions around it matter more than the code: Which features are good candidates (content-heavy, frequently changing) and which aren't (performance-critical, deeply platform-integrated)? How are native modules owned and versioned? What's the upgrade cadence for React Native itself across teams? What metrics — startup, memory, crash rate, delivery speed — decide whether to expand or stop? A staff engineer turns a framework choice into a governed, measured programme.

---

## 16. FinTech Example

**Question:** *"PayFlow's leadership wants checkout reliability to be a company-level goal. How do you make that real?"*

| Step | Staff-level action |
| ---- | ------------------ |
| Define | One user-centred SLI across app, SDK and backend: "checkout attempts that end in a definitive success or failure, without an error the user can't recover from" |
| Target | An SLO (for example 99.9% over 28 days) agreed with product and leadership, based on current data |
| Measure | Client events from the app and SDK, joined with server outcomes by idempotency key |
| Budget | The error budget decides rollout speed: when it's nearly spent, risky launches slow and reliability work takes priority |
| Act | Rollout gates on the SLI; remote kill switches; incident reviews tied to budget consumption |
| Sustain | Quarterly SLO reviews; ownership per component; dashboards visible to leadership |

The strongest answers add the human side: getting product leaders to accept that an exhausted error budget slows features is a negotiation, best done before the first incident, not during it.

---

## 17. EdTech Example

**Question:** *"Most EduVerse students use low-end Android phones, but the engineering team tests on flagships. What do you do?"*

* **Make it visible.** Segment every quality metric — startup, frozen frames, crashes, memory kills — by device tier, and show leadership the gap with real numbers.
* **Define tiers.** For example by RAM and OS version, with a reference device per tier in every team's test setup.
* **Set budgets per tier.** Lower-tier budgets drive real decisions: lighter images, fewer animations, smaller AI models or cloud fallback.
* **Change defaults.** CI benchmarks run on low-end reference devices; design reviews ask "how does this behave on tier 3?".
* **Measure outcomes that matter.** Lesson completion and retention for low-end users, not just technical metrics.

This is staff work because no single team can fix it: it changes tools, processes and priorities across the organization.

---

## 18. AI Example

**Question:** *"Every product team at EduVerse and PayFlow wants AI features. How do you avoid eight inconsistent, risky implementations?"*

<!-- diagram: diagrams/13-ai-platform.mmd -->
```mermaid
flowchart TB
    T1["EduVerse tutor"] --> G["AI gateway<br/>auth · rate limits · routing"]
    T2["PayFlow support bot"] --> G
    G --> Sa["Safety filters"]
    G --> Co["Cost tracking<br/>per team, per feature"]
    G --> Ev["Evaluation and<br/>quality monitoring"]
    G --> Mo["Model providers<br/>and on-device fallback"]
```

| Concern | Staff-level approach |
| ------- | -------------------- |
| Access | One AI gateway owns provider keys, authentication, rate limits and routing between models |
| Safety | Shared input and output filters, with stricter policies for children's products |
| Cost | Usage attributed per team and feature, with budgets and alerts |
| Quality | Shared evaluation sets and quality dashboards; every prompt or model change runs through evaluation before rollout |
| Client SDK | One small mobile SDK for streaming, cancellation and error handling ([SDK Design Interviews](../sdk-design/README.md#18-ai-example)) |
| On-device | A shared policy for which device tiers run local models, with cloud fallback |
| Governance | A lightweight review for new AI features: data used, safety risks, evaluation plan |

Also be ready for questions about **AI in engineering work** itself: how you'd introduce AI coding assistants to an organization — guidelines on review, security and licensing, measured effects on quality and delivery, and training — rather than banning them outright or adopting them without guardrails.

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual interview process or internal implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing a staff loop for a large Android organization, you might include a past project deep dive and expect evidence of decisions that changed many teams' practices. |
| **Stripe** | If designing a staff loop for a payments platform, you might ask how a candidate would introduce SLOs and error budgets across client SDKs and backend services. |
| **Juspay** | If designing a staff loop for a payments SDK company, you would probe long-term API strategy: supporting merchants on old SDK versions while evolving the platform. |
| **PhonePe** | If designing a staff loop for a very large consumer app, you might ask how to set performance budgets across many feature teams sharing one app. |
| **Physics Wallah** | If designing a staff loop for an EdTech company, you might ask for a strategy to serve students on low-end devices without slowing every team down. |
| **Nimbbl** | If designing a staff loop for a checkout platform, you might ask how to consolidate integrations with many payment providers into one maintainable architecture. |

---

## 20. Architecture Insight

Staff engineering is the practice of making good decisions at organizational scale — and making them stick.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Consolidate vs federate | Consistency, one owner | Team autonomy, local optimization |
| Build vs buy | Fits exactly, ongoing cost | Faster, dependency on a vendor |
| Now vs later | Fixes the pain sooner | More information, less rework |
| Big-bang vs incremental | Clean end state | Continuous value, reversible |
| Do it yourself vs delegate | Faster this time | Scales; grows others |
| Mandate vs make it easy | Fast adoption on paper | Real adoption, lasting change |

How experienced staff engineers work:

* **Pick few problems.** The job is choosing the two or three problems that matter most, not working on everything.
* **Write things down.** Strategy, decisions and their reasons, in documents others can find later.
* **Prefer reversible steps** when uncertain, and big commitments only with evidence.
* **Make the right thing the easy thing.** Defaults, templates, tooling and guardrails beat guidelines.
* **Grow successors.** Every initiative should have owners who aren't you.
* **Connect to the business.** Every proposal states the user, revenue, risk or cost outcome it serves.

Experienced interviewers ask themselves:

> "If this person joined, which of our hardest cross-team problems would be meaningfully better in a year — and would it stay better after they moved on?"

---

## 21. Design Decision Lab

**Scenario:** You've diagnosed PayFlow's networking problems and have leadership support to consolidate the three stacks onto one platform client.

**Should you:**

* **Option A** — Do a **big-bang rewrite**: build the new client fully, then switch all three apps over in one coordinated release?
* **Option B** — **Migrate incrementally**: ship the new client, move one feature at a time behind remote flags, compare metrics, and delete each old path when it's empty?

<!-- diagram: diagrams/14-rewrite-decision.mmd -->
```mermaid
flowchart TB
    Q["Consolidate three<br/>networking stacks"]
    Q --> K{"Can the old and new<br/>run side by side?"}
    K -->|"no"| A["Option A · big-bang rewrite<br/>switch everything at once"]
    K -->|"yes"| B["Option B · incremental migration<br/>feature by feature, behind flags"]
    A --> AR["Value only at the end ·<br/>hard to reverse"]
    B --> BR["Value each phase ·<br/>reversible per feature"]
```

**Discussion:** Option A promises a clean cut-over, but value arrives only at the end, every team's feature work competes with the migration for months, and if the new client has a serious bug, it hits all three apps at once. Mobile makes it worse: a bad release can take weeks to fix through app stores, and old app versions keep running the old code anyway.

Option B delivers value from the first migrated feature, limits the blast radius of any bug to one feature behind a flag, and produces data — error rates and latency on both paths — that builds confidence and buy-in. It costs more coordination and a period where two stacks coexist, which needs discipline: a deadline for retiring old paths, and metrics on migration progress.

**Option B** is the better choice in almost every mobile context. Option A is defensible only when old and new genuinely can't coexist — for example, an incompatible protocol change forced by a third party. The real lesson: **sequence change so each step is valuable and reversible on its own** — that's what turns a risky bet into a plan an organization can follow.

---

## Further Study

| Resource | Description |
| -------- | ----------- |
| [Interview Questions](./interview.md) | 18 questions with model answers |
| [Homework](./homework.md) | 5 exercises with solutions |
| [Revision Sheet](./revision.md) | One-page concept summary |
| [Cheat Sheet](./cheatsheet.md) | Quick-reference tables |
| [System Design Interviews](../system-design/README.md) | The design skills staff loops build on |
| [Behavioral Interviews](../behavioral/README.md) | Telling leadership stories with evidence |
| *Staff Engineer* by Will Larson | A widely read book on the role and its archetypes |

---

## Chapter Summary

* Staff engineers create impact across teams: setting direction, solving unowned problems and multiplying others.
* Staff loops add technical strategy and past project deep dive rounds, and judge scope and judgement more than raw output.
* Answer strategy questions with context, diagnosis, options, decision, phased plan, alignment and measurement.
* Diagnose before prescribing, and prefer reversible, incremental steps that deliver value on their own.
* Align through writing: RFCs, pre-wiring and recorded decisions.
* Use system-level tools in answers: SLOs, error budgets, performance budgets, version-segmented observability and gated rollouts.
* Make change last: owners, defaults, guardrails and successors who aren't you.

**Next chapters:** [Interview volume overview](../README.md) · [System Design Interviews](../system-design/README.md) · [Behavioral Interviews](../behavioral/README.md)
