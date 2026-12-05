# Jetpack Compose

> **Volume 0 – Languages**
>
> *"Describe the screen for the state you have. Let the runtime work out what changed."*

---

## 1. Introduction

EduVerse's Android quiz screen had a bug that only appeared on Fridays, when weekly tests ran. A student picked answer **B** on question 4, scrolled down, scrolled back up — and question 4 now showed answer **C** selected.

The screen was built with `RecyclerView` and XML. Each row's click listener updated a field on a recycled `ViewHolder`, a separate `HashMap` tracked answers, and a third piece of code set the radio buttons when a row was bound. Three copies of the same fact had drifted apart.

The team rewrote the screen in **Jetpack Compose**. The answer now lives in one place, the screen is a function of that state, and every row is drawn from it. There is no second copy to forget to update.

**Jetpack Compose** is Android's modern UI toolkit. You write the UI as Kotlin functions marked `@Composable`. Each function describes what the UI should look like **for the current state**. When state changes, Compose calls the affected functions again and updates only the parts of the screen that changed.

This chapter is a Compose primer for mobile platform engineers, written to be read before Volume 1. It explains what the compiler and runtime actually do, how state and recomposition work, how to keep screens fast, and how Compose compares with Flutter, SwiftUI and React Native. The Android platform itself (processes, lifecycles, the main thread) is covered in [Android](../../04-mobile-platform/android/README.md), and the frame pipeline below Compose in [Rendering](../../04-mobile-platform/rendering/README.md).

<!-- diagram: diagrams/01-views-vs-compose.mmd -->
```mermaid
flowchart TB
    subgraph V["Android Views — imperative"]
        V1["inflate XML<br/>view objects"] --> V2["findViewById"]
        V2 --> V3["on each event: setText ·<br/>setVisibility by hand"]
        V3 --> V4["UI = sum of all<br/>past mutations"]
    end
    subgraph C["Compose — declarative"]
        C1["state: QuizUiState"] --> C2["QuizScreen with state<br/>describes the UI"]
        C2 --> C3["runtime diffs the description<br/>updates only what changed"]
        C3 --> C4["UI = f of current state"]
    end
    V4 ~~~ C1
```

> **Note:** Every Compose snippet in this chapter was compiled with the Kotlin 2.4 compiler and its Compose compiler plugin against Compose 1.7, Material 3 1.3, Lifecycle 2.8 and Navigation 2.8. Short snippets leave out their `import` lines; the larger examples show them. Snippets that print output were run on a real Compose runtime on the JVM (see [§10](#10-compose-vs-plain-kotlin-the-runtime-is-a-tree-manager)).

### Learning Objectives

After completing this chapter, you will be able to:

* Explain the difference between the imperative View system and declarative Compose.
* Describe what the Compose compiler plugin adds to a `@Composable` function, and what the slot table stores.
* Predict when a composable recomposes and when it is skipped, including how stability and strong skipping work.
* Choose between `remember`, `rememberSaveable`, `derivedStateOf`, a `ViewModel` and saved state.
* Build screens with state hoisting and unidirectional data flow using `StateFlow` and `collectAsStateWithLifecycle`.
* Use the side-effect APIs correctly: `LaunchedEffect`, `DisposableEffect`, `SideEffect`, `rememberCoroutineScope`, `rememberUpdatedState`.
* Explain the three phases (composition, layout, drawing) and defer state reads to the cheapest phase.
* Use modifiers, layouts, lazy lists, navigation, `CompositionLocal`, theming and View interop correctly.
* Find and fix the common Compose performance pitfalls, and test composables.

---

## 2. Why Was Compose Invented?

### The Problem: A UI Toolkit From 2008

Android's original UI toolkit is the **View system**. A screen is a tree of `View` objects (`TextView`, `Button`, `LinearLayout`), usually **inflated** from XML. Your code finds views by ID and **mutates** them: `setText`, `setVisibility`, `setEnabled`.

That model is **imperative**: you tell the UI *how* to change, step by step. The UI on screen is the sum of every mutation that ever ran.

### Why Imperative UI Breaks Down

| Problem | What happens in practice |
| ------- | ------------------------ |
| State lives in two places | Your data says "paid", but a `TextView` still says "Pending" because one code path forgot `setText` |
| Order-dependent updates | Showing an error, then a loading spinner, then a result must leave every view in the right state for every order of events |
| Huge base classes | `View.java` is tens of thousands of lines; fixing it means a platform release, and old phones never get the fix |
| XML plus code | Layout in XML, logic in Kotlin, glue in between (`findViewById`, View Binding, adapters) |
| Lists are hard | `RecyclerView` needs an adapter, view holders, view types and diffing — the source of EduVerse's answer bug |

### The Declarative Idea

React (2013) popularised a different model on the web: write a function from **state to UI**, and let a framework compute the difference between the old and new UI. Flutter (2017) and SwiftUI (2019) brought the idea to mobile.

Google announced Jetpack Compose at Google I/O 2019, and version 1.0 became stable in July 2021.

| Design choice | Why |
| ------------- | --- |
| Plain Kotlin functions, not classes | No base class to inherit; composition over inheritance |
| A **compiler plugin** | The runtime needs extra information (positions, change flags) that ordinary functions don't carry |
| An **unbundled library** | Ships inside your APK, so fixes reach every supported Android version without an OS update |
| Interop with Views | Large apps can migrate one screen, or one widget, at a time |

> **Clarification:** "Declarative" doesn't mean nothing changes. Compose still mutates a tree of nodes under the hood. The difference is *who* does the mutating: you describe the target, and the runtime applies the minimal changes.

Since Kotlin 2.0, the Compose compiler plugin lives in the Kotlin repository and ships with each Kotlin release, so the plugin version always matches the Kotlin version.

---

## 3. Problem Statement

> **How can a UI stay correct for every possible state, yet stay fast enough to redraw 60–120 times a second on a mid-range phone?**

### EduVerse

EduVerse shows timetables, quizzes, video lessons and an AI tutor. A quiz screen has hundreds of questions, a ticking timer and per-question answers that must survive scrolling, rotation and the app being killed in the background. The timer ticks every second; it must not redraw the whole quiz each time.

### PayFlow

PayFlow's checkout shows an amount, a coupon field, payment methods and a **Pay** button. The button must be disabled while a payment is in flight, the screen must survive rotation mid-payment, and the UI must never show a state the server doesn't agree with. A double-tapped Pay button that sends two charges is a real-money bug.

### Engineering Challenge

| Application | Compose risk | Consequence |
| ----------- | ------------ | ----------- |
| Messaging App | Message list without stable keys | Scroll position and drafts jump between rows |
| Video Streaming | Reading playback position at the top of the screen | Whole screen recomposes every frame, dropped frames |
| FinTech App | Payment status held in `remember` | Lost on rotation; user taps Pay again |
| EdTech App | Unstable lambdas and new objects per frame | Quiz rows never skip, list scroll janks |
| AI Assistant | Streaming tokens straight into state | Recomposition storm on every token |

Engineers must decide:

* Which state belongs to the screen, which to a `ViewModel`, and which must be saved?
* Which composables read which state — and therefore which ones recompose?
* In which phase is each value read: composition, layout or drawing?
* What must happen once, what on every change, and what when the screen leaves?

---

## 4. Internal Working

This section walks through Compose from the compiler up to the screen. Each part ends with what to remember.

### 4.1 Composable Functions

A **composable function** is a Kotlin function annotated with `@Composable`. It **emits** UI by calling other composables. It doesn't return a view.

```kotlin
@Composable
fun Greeting(name: String) {
    Text(text = "Hello, $name")
}

@Composable
fun LessonHeader(title: String, minutes: Int) {
    Column(modifier = Modifier.padding(16.dp)) {
        Text(text = title, style = MaterialTheme.typography.titleLarge)
        Text(text = "$minutes min")
    }
}
```

Rules that follow from the model:

* Composables can only be called from other composables (or from `setContent`, which starts a composition).
* They should be **idempotent** and free of side effects: called twice with the same inputs, they describe the same UI.
* They can run **often**, **in any order**, and may be **skipped**. Never rely on one running.
* By convention, a composable that emits UI is named like a noun (`LessonHeader`), starts with a capital letter, and returns `Unit`.

### 4.2 What the Compiler Plugin Does

A normal Kotlin function has no memory between calls. Compose needs each call to remember things (state, previous inputs) and to be restartable on its own. The **Compose compiler plugin** rewrites every `@Composable` function during compilation to make that possible.

<!-- diagram: diagrams/02-compiler-plugin.mmd -->
```mermaid
flowchart TB
    S["@Composable fun Greeting with name"] --> P["Compose compiler plugin<br/>Kotlin compiler phase"]
    P --> A["1 · adds hidden parameters<br/>$composer · $changed"]
    A --> G["2 · wraps the body in a group<br/>keyed by call-site position"]
    G --> K["3 · emits a skip check<br/>were the inputs unchanged?"]
    K --> R["4 · registers a restart lambda<br/>to rerun only this function"]
    R --> OUT["bytecode the runtime can<br/>record into the slot table"]
```

Conceptually, `Greeting` is compiled into something like this:

```text
fun Greeting(name: String, $composer: Composer, $changed: Int) {
    $composer.startRestartGroup(key = 0x1a2b)          // key from the call site
    if (inputs changed  ||  !$composer.skipping) {
        Text("Hello, $name", $composer, ...)
    } else {
        $composer.skipToGroupEnd()                       // reuse what was recorded last time
    }
    $composer.endRestartGroup()?.updateScope { c, _ -> Greeting(name, c, $changed or 1) }
}
```

> **Simplified model:** this is pseudocode. The real output also packs change bits for every parameter into `$changed`, handles default arguments and inlines some groups away. You can see the real result by decompiling the bytecode, and the compiler can write **reports** listing which functions are skippable and which parameters are stable.

What each addition is for:

| Addition | Purpose |
| -------- | ------- |
| `$composer` parameter | The runtime object that records what this call emitted |
| `$changed` bit mask | Tells the callee which arguments the caller already knows are unchanged or static |
| Group with a **key** | Marks where this call starts and ends in the recorded data; the key comes from the source location |
| Skip check | If every argument equals the stored value, skip the body |
| Restart lambda (`updateScope`) | Lets the runtime rerun *just this function* when state it read changes |

### 4.3 The Slot Table and Positional Memoization

The runtime records each composition in a data structure called the **slot table**: a flat array of **groups** (one per composable call, `remember`, `if` branch and so on) and **slots** (stored values: arguments, remembered objects, state).

<!-- diagram: diagrams/03-slot-table.mmd -->
```mermaid
flowchart TB
    T["slot table · flat array of groups"] --> G1["group QuizScreen · key 1201"]
    G1 --> S1["slot: seconds = 30"]
    G1 --> G2["group remember · key 1207"]
    G2 --> S2["slot: MutableState answer"]
    G2 --> G3["group Header · key 1215"]
    G3 --> S3["slot: title = Fractions"]
    G3 --> G4["group Timer · key 1222"]
    G4 --> S4["slot: seconds = 30"]
    G4 --> N["next run walks the same order<br/>same position = same value"]
```

**Positional memoization** means a value is found again by **where** it was created, not by a name. When `QuizScreen` runs again, the runtime walks the slot table in the same order. The `remember` call at the same position finds the same stored `MutableState`.

That is why:

* `remember` takes no ID — its position *is* its identity.
* Calling composables inside `if` or loops works: each branch and each loop iteration gets its own group.
* Inside loops whose items can move, you give items an explicit identity with `key(item.id) { … }` (or `key =` in lazy lists), so state moves with the item instead of staying at the old position.

> **Note:** internally the slot table uses a **gap buffer**, an array with a movable empty region, so inserting groups near the current position is cheap. You never touch it directly; the important idea is that composition data is stored by position.

### 4.4 Composition, Recomposition and Skipping

* **Composition** is the first run: the runtime calls your composables and builds the slot table and the UI tree.
* **Recomposition** is a later run of *some* composables because state they read has changed.
* **Skipping** is when recomposition reaches a composable whose inputs haven't changed, and doesn't call it.

Compose tracks **who read what**. When a composable reads a `State` object during composition, the runtime records that its **recompose scope** depends on that state. A write to the state **invalidates** only those scopes.

<!-- diagram: diagrams/04-recomposition-loop.mmd -->
```mermaid
flowchart TB
    E["tap: answer.value = B"] --> W["snapshot records the write"]
    W --> AP["apply · notify observers"]
    AP --> I["invalidate scopes<br/>that read answer"]
    I --> F["Choreographer frame<br/>Recomposer wakes"]
    F --> RC["rerun invalidated scopes<br/>skip unchanged children"]
    RC --> AC["apply changes to<br/>the LayoutNode tree"]
    AC --> L["layout: measure · place"]
    L --> D["draw: record display list"]
```

### 4.5 Stability and Strong Skipping

To skip a call, the runtime compares each new argument with the one stored in the slot table. How it compares depends on the parameter type's **stability**.

A type is **stable** when the compiler can prove that (1) `equals` always gives the same answer for the same two instances, and (2) if a public property changes, Compose will be told. In practice:

| Type | Stability | Why |
| ---- | --------- | --- |
| `Int`, `Long`, `Boolean`, `String`, `Float` | Stable | Immutable values |
| Function types (lambdas) | Stable | Treated as stable; strong skipping also remembers them |
| `data class Lesson(val id: String, val title: String)` | Stable | Only `val` properties of stable types |
| `class Draft(var text: String)` | **Unstable** | A `var` can change without Compose knowing |
| `MutableState<T>`, `State<T>` | Stable | Changes are tracked by the snapshot system |
| `List<T>`, `Map<K,V>`, other interfaces | **Uncertain** | The real object might be a mutable `ArrayList`; the compiler can't tell |
| Classes from a module built without the Compose compiler | Unstable | The compiler can't inspect them |

You can promise stability with annotations:

* `@Immutable` — "no public property ever changes after construction."
* `@Stable` — "if anything changes, it changes through snapshot state, so Compose is notified" (for example a class whose properties are backed by `mutableStateOf`).

These are **promises the compiler trusts**. Annotating a class that actually mutates hides bugs: the UI won't update.

**Strong skipping mode** (enabled by default since Kotlin 2.0.20) changed the rules:

* Every restartable composable becomes **skippable**, even with unstable parameters.
* **Stable** arguments are compared with `equals`. **Unstable** arguments are compared by **instance identity** (`===`).
* Lambdas inside composables are **remembered automatically**, keyed on what they capture.

<!-- diagram: diagrams/05-skip-decision.mmd -->
```mermaid
flowchart TB
    C["recomposing parent<br/>reaches Child with args"] --> Q1{"parameter stability?"}
    Q1 -->|"stable"| EQ["compare with equals"]
    Q1 -->|"unstable · strong skipping"| ID["compare by identity ==="]
    Q1 -->|"uncertain · interfaces"| RT["decided at runtime"]
    EQ --> Q2{"all args unchanged?"}
    ID --> Q2
    RT --> Q2
    Q2 -->|"yes"| SK["skip · reuse old output"]
    Q2 -->|"no"| RE["run Child again"]
```

This program runs a real Compose runtime (using the small harness from [§10](#10-compose-vs-plain-kotlin-the-runtime-is-a-tree-manager)) and prints every time a composable body actually runs:

```kotlin
data class Lesson(val id: String, val title: String)   // stable
class Draft(var text: String)                          // unstable: a var

@Composable fun LessonRow(lesson: Lesson) { println("  LessonRow(${lesson.title})") }
@Composable fun DraftBox(draft: Draft) { println("  DraftBox(${draft.text})") }
@Composable fun Timer(seconds: Int) { println("  Timer($seconds)") }

@Composable
fun QuizScreen(seconds: Int) {
    println("QuizScreen($seconds)")
    LessonRow(Lesson("l1", "Fractions"))   // new instance, but equal → skipped
    DraftBox(Draft("my answer"))           // unstable, new instance → runs again
    val draft = remember { Draft("saved") }
    DraftBox(draft)                        // unstable, same instance → skipped
    Timer(seconds)                         // value changed → runs again
}

fun main() {
    val seconds = mutableIntStateOf(30)
    runComposition(
        content = { QuizScreen(seconds.intValue) },
        steps = listOf({ println("-- tick --"); seconds.intValue = 29 }),
    )
}
// Output:
// QuizScreen(30)
//   LessonRow(Fractions)
//   DraftBox(my answer)
//   DraftBox(saved)
//   Timer(30)
// -- tick --
// QuizScreen(29)
//   DraftBox(my answer)
//   Timer(29)
```

* `QuizScreen` reads `seconds.intValue` in the `content` lambda, so the tick invalidates it and it runs again.
* `LessonRow` gets a brand-new `Lesson`, but `Lesson` is stable and `equals` says it's the same, so it's skipped.
* The first `DraftBox` gets a new unstable `Draft` each time. Identity differs, so it runs again — even though the text is identical.
* The second `DraftBox` gets the same remembered instance, so the identity check passes and it's skipped.

> **Clarification:** older advice says "`List` parameters make a composable unskippable." That was true before strong skipping. Today a `List` parameter is **uncertain**: the compiler emits a check whose outcome depends on the call site and the runtime value. In the compiler used for this chapter, a new list with equal contents was skipped. Don't build on that detail — if a list parameter matters for performance, use `kotlinx.collections.immutable`'s `ImmutableList`, wrap it in an `@Immutable` class, or list the type in a **stability configuration file**, and confirm with the compiler reports.

### 4.6 State and the Snapshot System

**State** in Compose is any value that, when it changes, should update the UI. Compose only notices changes to **observable** state: objects created by `mutableStateOf` and friends, which are backed by the **snapshot system**.

```kotlin
@Composable
fun AnswerPicker(options: List<String>) {
    var selected by remember { mutableStateOf<String?>(null) }   // survives recomposition
    Column {
        options.forEach { option ->
            Row(verticalAlignment = Alignment.CenterVertically) {
                RadioButton(selected = option == selected, onClick = { selected = option })
                Text(option)
            }
        }
    }
}
```

* `mutableStateOf(value)` creates an observable holder. Reading `.value` during composition subscribes the current scope; writing it invalidates subscribers.
* `remember { … }` stores the holder in the slot table, so the next recomposition gets the same object instead of a fresh `null`.
* `by` uses Kotlin property delegation (`getValue` / `setValue` imports) so you write `selected` instead of `selected.value`.
* Use `mutableIntStateOf`, `mutableLongStateOf`, `mutableFloatStateOf` for primitives (no boxing), and `mutableStateListOf` / `mutableStateMapOf` for observable collections.

A **snapshot** is an isolated view of all state objects, like a database transaction. Writes inside a snapshot are invisible to everyone else until the snapshot is **applied**, and then they all become visible at once.

```kotlin
fun main() {
    val balance = mutableIntStateOf(500)

    val snapshot = Snapshot.takeMutableSnapshot()
    snapshot.enter {
        balance.intValue = 450                    // write inside the snapshot
        println("inside: ${balance.intValue}")
    }
    println("outside before apply: ${balance.intValue}")
    snapshot.apply()                              // publish atomically
    snapshot.dispose()
    println("outside after apply: ${balance.intValue}")
}
// Output:
// inside: 450
// outside before apply: 500
// outside after apply: 450
```

Why snapshots exist:

* Composition can run while other code writes state; snapshots give it a **consistent** view, so a frame never shows half of an update.
* Compose can (in principle) compose on several threads, because each composition works in its own snapshot.
* The apply step is where the runtime learns *which* state objects changed, so it can invalidate exactly the scopes that read them.

> **Note:** you rarely create snapshots yourself. UI-thread writes go into the global snapshot, and Compose applies it before each frame. Writes from a background thread are safe too: the state object is thread-safe, and the change is picked up at the next apply.

**`rememberSaveable`** works like `remember` but also saves the value into the Activity's saved-instance state (a `Bundle`), so it survives rotation and **process death**. The value must be storable in a `Bundle` (primitives, `String`, `Parcelable`) or come with a custom `Saver`.

**`derivedStateOf`** creates state computed from other state. Its readers recompose only when the *result* changes, not when every input changes:

```kotlin
var directRuns = 0
var derivedRuns = 0

@Composable fun DirectFab(index: State<Int>) {
    directRuns++
    val show = index.value > 2                  // reads index: reruns on every change
    Leaf("fab=$show")
}

@Composable fun DerivedFab(index: State<Int>) {
    derivedRuns++
    val show by remember { derivedStateOf { index.value > 2 } }   // reads only the Boolean
    Leaf("fab=$show")
}

fun main() {
    val index = mutableIntStateOf(0)
    runComposition(
        content = { DirectFab(index); DerivedFab(index) },
        steps = (1..20).map { i -> { index.intValue = i } },     // scroll from item 0 to item 20
    )
    println("direct=$directRuns derived=$derivedRuns")
}
// Output:
// direct=21 derived=3
```

`DirectFab` ran for the first composition plus all 20 changes. `DerivedFab` ran once at the start, once when the answer flipped from `false` to `true`, and once more on the very first change while the runtime validated the new derived value. That extra run is an implementation detail; the point is that the count no longer grows with the number of scroll events.

> **Clarification:** `derivedStateOf` is for when inputs change **more often** than the output (scroll offset → "show button"). If the output changes as often as the input (`"$first $last"`), it only adds overhead; use plain code or `remember(first, last) { … }`.

### 4.7 State Hoisting and Unidirectional Data Flow

**State hoisting** means moving state *up* out of a composable, so the composable receives the value as a parameter and reports changes through a callback. The composable becomes **stateless**: easy to reuse, preview and test.

```kotlin
// Stateless: the caller owns the state
@Composable
fun CouponField(code: String, onCodeChange: (String) -> Unit, modifier: Modifier = Modifier) {
    OutlinedTextField(value = code, onValueChange = onCodeChange, label = { Text("Coupon") }, modifier = modifier)
}

// Stateful wrapper for simple cases
@Composable
fun CouponFieldWithState() {
    var code by rememberSaveable { mutableStateOf("") }
    CouponField(code = code, onCodeChange = { code = it.uppercase() })
}
```

For screens, the usual owner is a **`ViewModel`** exposing a `StateFlow` of an immutable UI state. This is **unidirectional data flow (UDF)**: state flows down, events flow up.

<!-- diagram: diagrams/07-udf.mmd -->
```mermaid
flowchart TB
    R["repository<br/>network · Room"] --> VM["CheckoutViewModel<br/>MutableStateFlow"]
    VM -->|"StateFlow of UiState"| CS["collectAsStateWithLifecycle"]
    CS --> SCR["CheckoutRoute · stateful"]
    SCR -->|"state down"| UI["CheckoutScreen<br/>stateless · previewable"]
    UI -->|"onPay · onCoupon<br/>events up"| VM
```

```kotlin
data class QuizUiState(
    val question: String = "",
    val options: List<String> = emptyList(),
    val selected: String? = null,
    val secondsLeft: Int = 60,
)

class QuizViewModel : ViewModel() {
    private val _uiState = MutableStateFlow(QuizUiState(question = "1/4 + 1/4 = ?", options = listOf("1/8", "1/2", "2/4")))
    val uiState: StateFlow<QuizUiState> = _uiState.asStateFlow()

    /** Records the student's choice; the UI never mutates state directly. */
    fun onSelect(option: String) = _uiState.update { it.copy(selected = option) }
}

@Composable
fun QuizRoute(viewModel: QuizViewModel = viewModel()) {
    val state by viewModel.uiState.collectAsStateWithLifecycle()
    QuizScreen(state = state, onSelect = viewModel::onSelect)
}

@Composable
fun QuizScreen(state: QuizUiState, onSelect: (String) -> Unit) {
    Column(Modifier.padding(16.dp)) {
        Text(state.question, style = MaterialTheme.typography.headlineSmall)
        state.options.forEach { option ->
            FilterChip(selected = option == state.selected, onClick = { onSelect(option) }, label = { Text(option) })
        }
        Text("${state.secondsLeft}s left")
    }
}
```

* `collectAsStateWithLifecycle()` (from `lifecycle-runtime-compose`) collects the flow only while the lifecycle is at least `STARTED`, so a backgrounded screen stops doing work. Plain `collectAsState()` keeps collecting in the background.
* `viewModel()` returns the same `ViewModel` across recompositions and rotation, scoped to the nearest `ViewModelStoreOwner` (the Activity, or a navigation destination).
* `QuizScreen` has no idea a `ViewModel` exists, so a `@Preview` or a test can call it with any state.
* `_uiState.update { … }` is an atomic compare-and-set, so concurrent updates don't lose writes.

> **Note:** `ViewModel` state survives rotation but not process death. For values the user would be upset to lose (a half-typed form, the current question), also store them in `SavedStateHandle` or on disk.

<!-- diagram: diagrams/06-state-lifetimes.mmd -->
```mermaid
flowchart TB
    L1["plain local val<br/>lost on every recomposition"] --> L2["remember<br/>survives recomposition<br/>lost when it leaves composition<br/>or on rotation"]
    L2 --> L3["rememberSaveable<br/>also survives rotation<br/>and process death · Bundle"]
    L3 --> L4["ViewModel<br/>survives rotation<br/>not process death by itself"]
    L4 --> L5["SavedStateHandle · disk · server<br/>survives process death<br/>and app restarts"]
```

### 4.8 Side Effects

A **side effect** is anything a composable does that's visible outside it: starting a network call, registering a listener, logging an analytics event. Since composables can run many times or be skipped, side effects in a composable body are bugs. Compose provides **effect APIs** that tie effects to the composition lifecycle.

| API | Runs when | Use for |
| --- | --------- | ------- |
| `LaunchedEffect(key) { … }` | Enters composition, and again when `key` changes (old coroutine is cancelled) | Suspending work tied to the screen: load data, animate, collect a flow |
| `DisposableEffect(key) { … onDispose { … } }` | Same, with a cleanup block | Register / unregister listeners, observers, callbacks |
| `SideEffect { … }` | After **every** successful recomposition | Publish Compose state to non-Compose code (analytics user properties) |
| `rememberCoroutineScope()` | You launch from an event callback | Work triggered by a click: scroll, show a snackbar |
| `rememberUpdatedState(value)` | Keeps the latest value without restarting an effect | A long-running effect that must call the newest callback |
| `produceState(initial, key) { … }` | Coroutine that sets a `State` | Turn a non-Compose source into state |
| `snapshotFlow { … }` | Flow of a state read | React to state changes inside a coroutine (e.g. scroll position → analytics) |

<!-- diagram: diagrams/08-effect-lifecycle.mmd -->
```mermaid
flowchart TB
    EN["composable enters composition"] --> LE["LaunchedEffect key<br/>starts a coroutine"]
    EN --> DE["DisposableEffect key<br/>runs setup"]
    LE ~~~ KC
    DE ~~~ KC
    KC["key changes"] --> RS["cancel or dispose old<br/>start new"]
    RS ~~~ LV
    LV["composable leaves composition"] --> CL["coroutine cancelled<br/>onDispose runs"]
    CL ~~~ RCP
    RCP["every successful recomposition"] --> SE["SideEffect<br/>publish state to other code"]
    SE ~~~ EV
    EV["user event · onClick"] --> SC["rememberCoroutineScope<br/>launch from the callback"]
```

```kotlin
@Composable
fun LessonTimer(lessonId: String) {
    SideEffect { println("SideEffect: composed with $lessonId") }
    DisposableEffect(lessonId) {
        println("start timer for $lessonId")
        onDispose { println("stop timer for $lessonId") }
    }
}

@Composable
fun Player(visible: Boolean, lessonId: String) {
    if (visible) LessonTimer(lessonId)
}

fun main() {
    val visible = mutableStateOf(true)
    val lesson = mutableStateOf("algebra-1")
    runComposition(
        content = { Player(visible.value, lesson.value) },
        steps = listOf(
            { println("-- next lesson"); lesson.value = "algebra-2" },
            { println("-- hide player"); visible.value = false },
        ),
    )
}
// Output:
// start timer for algebra-1
// SideEffect: composed with algebra-1
// -- next lesson
// stop timer for algebra-1
// start timer for algebra-2
// SideEffect: composed with algebra-2
// -- hide player
// stop timer for algebra-2
```

* Effects run **after** the composition is applied, in the order they were composed — that's why "start timer" prints before the `SideEffect` line.
* Changing the key (`lessonId`) disposes the old effect and starts a new one.
* When `visible` becomes `false`, `LessonTimer` leaves the composition and its `onDispose` runs. Nothing leaks.

The classic `rememberUpdatedState` case is a splash or timeout that must not restart when a callback changes:

```kotlin
@Composable
fun QuizTimeout(seconds: Long, onTimeout: () -> Unit) {
    val currentOnTimeout by rememberUpdatedState(onTimeout)
    LaunchedEffect(Unit) {               // start once, never restart
        delay(seconds * 1_000)
        currentOnTimeout()               // calls the newest lambda, not the first one
    }
}

@Composable
fun SubmitBar(onSubmit: suspend () -> Unit) {
    val scope = rememberCoroutineScope()  // cancelled when SubmitBar leaves composition
    Button(onClick = { scope.launch { onSubmit() } }) { Text("Submit") }
}
```

> **Note:** `LaunchedEffect(Unit)` or `LaunchedEffect(true)` means "once per entry into composition", not "once per app". Rotation recreates the Activity and runs it again — another reason one-time business work belongs in a `ViewModel`.

### 4.9 The Three Phases

Each frame, Compose runs up to three **phases**:

1. **Composition** — run composables, decide *what* to show, update the UI tree.
2. **Layout** — **measure** each node and **place** it (decide size and position).
3. **Drawing** — draw each node into a canvas, producing a display list for the [render pipeline](../../04-mobile-platform/rendering/README.md).

Compose tracks state reads **per phase**. A state read in a composable body invalidates composition. A state read inside a layout lambda invalidates only layout. A state read inside a draw lambda invalidates only drawing. So you can make a value change cheaper by **deferring the read** to a later phase.

<!-- diagram: diagrams/09-three-phases.mmd -->
```mermaid
flowchart TB
    P1["1 · Composition<br/>what to show"] --> P2["2 · Layout<br/>measure and place"]
    P2 --> P3["3 · Drawing<br/>pixels on a canvas"]
    R1["read in a composable body<br/>Modifier.offset with x.dp"] -.->|"change reruns 1 · 2 · 3"| P1
    R2["read in a layout lambda<br/>Modifier.offset with IntOffset lambda"] -.->|"change reruns 2 · 3"| P2
    R3["read in a draw lambda<br/>drawBehind · graphicsLayer"] -.->|"change reruns 3 only"| P3
```

```kotlin
// Reads scroll in composition: the whole header recomposes on every scroll pixel.
@Composable
fun SlowHeader(scroll: ScrollState) {
    Text("Lesson 4", modifier = Modifier.offset(y = (-scroll.value / 2).dp))
}

// Reads scroll in the layout phase: composition is skipped entirely.
@Composable
fun FastHeader(scroll: ScrollState) {
    Text("Lesson 4", modifier = Modifier.offset { IntOffset(x = 0, y = -scroll.value / 2) })
}

// Reads progress only while drawing: no composition, no layout.
@Composable
fun ProgressBar(progress: () -> Float, modifier: Modifier = Modifier) {
    Box(modifier.fillMaxWidth().height(4.dp).drawBehind {
        drawRect(Color(0xFF3F51B5), size = size.copy(width = size.width * progress()))
    })
}
```

* `Modifier.offset(y = …dp)` takes a value, so the read happens while building the modifier, during composition.
* `Modifier.offset { IntOffset(…) }` takes a lambda that runs during placement, so only layout and drawing rerun.
* `ProgressBar` takes `progress: () -> Float` instead of `Float`. The caller passes `{ playerState.progress }`, and the read happens inside `drawBehind`. `graphicsLayer { alpha = … }` works the same way for alpha, scale, rotation and translation.

### 4.10 Modifiers

A **`Modifier`** is an ordered chain of decorations and behaviours: size, padding, background, click handling, semantics. Each composable that emits UI should accept a `modifier: Modifier = Modifier` parameter and apply it to its root.

**Order matters**, because each modifier wraps everything after it:

```kotlin
@Composable
fun ModifierOrder() {
    Column {
        Text("A", Modifier.padding(16.dp).background(Color.Green))    // green only behind the text
        Text("B", Modifier.background(Color.Green).padding(16.dp))    // green fills the padding too
        Text("C", Modifier.clickable { }.padding(16.dp))              // padding is part of the touch target
        Text("D", Modifier.padding(16.dp).clickable { })              // padding is outside the touch target
    }
}
```

<!-- diagram: diagrams/10-modifier-order.mmd -->
```mermaid
flowchart TB
    subgraph A["padding then background"]
        A1["padding 16dp · outer"] --> A2["background green · inner"]
        A2 --> A3["Text"]
        A3 --> A4["green fills only<br/>inside the padding"]
    end
    subgraph B["background then padding"]
        B1["background green · outer"] --> B2["padding 16dp · inner"]
        B2 --> B3["Text"]
        B3 --> B4["green fills the<br/>padding too"]
    end
    A4 ~~~ B1
```

> **Note:** custom modifiers are built on the `Modifier.Node` API, which creates a long-lived node instead of rerunning composition. The older `Modifier.composed { }` is discouraged because it runs a composition for every use.

### 4.11 Layout: Constraints Down, Sizes Up

`Row`, `Column` and `Box` cover most layouts: horizontal, vertical and stacked. Under them, every layout follows the same protocol:

1. The parent passes **constraints** down: a minimum and maximum width and height.
2. Each child **measures** itself within those constraints and reports a size.
3. The parent decides its own size and **places** each child at an (x, y) position.

<!-- diagram: diagrams/11-constraints.mmd -->
```mermaid
sequenceDiagram
    participant P as Column
    participant A as Text title
    participant B as Button Pay
    P->>A: measure · maxWidth 360
    A-->>P: size 200 x 24
    P->>B: measure · maxWidth 360
    B-->>P: size 120 x 48
    Note over P: own size = 200 x 72
    P->>A: place at y 0
    P->>B: place at y 24
```

Compose allows **only one measurement per child per layout pass**. Measuring twice throws an exception. That rule keeps layout linear in the number of nodes; deeply nested Views that measure children twice (as some `RelativeLayout` and weighted `LinearLayout` configurations do) can grow exponentially. When a parent needs a child's size *before* measuring it, Compose offers **intrinsic measurements** (`Modifier.height(IntrinsicSize.Min)`), which are a cheaper query, not a second full measure.

A custom layout uses the same three steps directly:

```kotlin
/** Places children left to right and wraps to a new line when a row is full, like quiz tags. */
@Composable
fun TagFlow(modifier: Modifier = Modifier, spacing: Int = 8, content: @Composable () -> Unit) {
    Layout(content = content, modifier = modifier) { measurables, constraints ->
        val placeables = measurables.map { it.measure(constraints.copy(minWidth = 0, minHeight = 0)) }
        var x = 0
        var y = 0
        var rowHeight = 0
        val positions = placeables.map { p ->
            if (x + p.width > constraints.maxWidth && x > 0) { x = 0; y += rowHeight + spacing; rowHeight = 0 }
            val position = IntOffset(x, y)
            x += p.width + spacing
            rowHeight = maxOf(rowHeight, p.height)
            position
        }
        val height = (y + rowHeight).coerceIn(constraints.minHeight, constraints.maxHeight)
        layout(constraints.maxWidth, height) {
            placeables.forEachIndexed { i, p -> p.place(positions[i]) }
        }
    }
}
```

> **Note:** Compose's foundation library already ships `FlowRow` and `FlowColumn`; this example shows the protocol, not a replacement.

### 4.12 Lazy Lists

`Column` composes every child, so it suits short content. For long or unbounded content, **lazy** layouts (`LazyColumn`, `LazyRow`, `LazyVerticalGrid`) compose and lay out **only the visible items** plus a small prefetch window. They're Compose's equivalent of `RecyclerView`, and the general idea of virtualization is covered in [Rendering](../../04-mobile-platform/rendering/README.md).

```kotlin
sealed interface QuizItem {
    val id: String
    data class Mcq(override val id: String, val text: String, val options: List<String>) : QuizItem
    data class Essay(override val id: String, val prompt: String) : QuizItem
}

@Composable
fun QuizList(items: List<QuizItem>, answers: Map<String, String>, onAnswer: (String, String) -> Unit) {
    LazyColumn {
        items(
            items = items,
            key = { it.id },                                   // identity follows the data
            contentType = { if (it is QuizItem.Mcq) "mcq" else "essay" },  // reuse like-for-like
        ) { item ->
            when (item) {
                is QuizItem.Mcq -> McqRow(item, answers[item.id], onAnswer = { onAnswer(item.id, it) })
                is QuizItem.Essay -> Text(item.prompt, Modifier.padding(16.dp))
            }
        }
    }
}

@Composable
fun McqRow(item: QuizItem.Mcq, selected: String?, onAnswer: (String) -> Unit) {
    Column(Modifier.padding(16.dp)) {
        Text(item.text)
        item.options.forEach { opt ->
            FilterChip(selected = opt == selected, onClick = { onAnswer(opt) }, label = { Text(opt) })
        }
    }
}
```

<!-- diagram: diagrams/12-lazy-keys.mmd -->
```mermaid
flowchart TB
    D["1,000 quiz questions in memory"] --> LC["LazyColumn<br/>composes about 8 visible items"]
    LC --> K1["key = question.id<br/>state follows the item"]
    LC --> K2["no key = index<br/>insert at top shifts state"]
    LC --> CT["contentType = Mcq · Essay<br/>reuse only like-for-like"]
    K1 --> OK["selected answer stays<br/>on the right question"]
    K2 --> BAD["Q1 answer appears on Q2"]
```

* Without `key`, an item's identity is its **index**. Insert a question at the top and every item's remembered state shifts down by one — EduVerse's Friday bug again.
* With `key = { it.id }`, state, animations and scroll position follow the item. On Android, keys must be storable in a `Bundle` (strings and numbers are), because the list saves them to restore scroll position.
* `contentType` lets the list reuse an item's composition only for items of the same type, so an essay row is never recycled into an MCQ row.
* The answers live in hoisted state (`answers`), not in `remember` inside each row, so they survive the row scrolling off screen and being disposed.

### 4.13 Navigation

Most Compose apps use a **single Activity** and switch screens with **Navigation Compose**. Since Navigation 2.8, routes can be **type-safe** Kotlin classes, serialized with `kotlinx.serialization`, instead of URL-like strings. Navigation patterns in general are covered in [Navigation](../../04-mobile-platform/navigation/README.md).

```kotlin
@Serializable object Timetable
@Serializable data class LessonRoute(val lessonId: String)

@Composable
fun EduVerseNavHost(navController: NavHostController = rememberNavController()) {
    NavHost(navController = navController, startDestination = Timetable) {
        composable<Timetable> {
            TimetableScreen(onOpenLesson = { id -> navController.navigate(LessonRoute(id)) })
        }
        composable<LessonRoute> { backStackEntry ->
            val route: LessonRoute = backStackEntry.toRoute()
            LessonScreen(lessonId = route.lessonId, onBack = { navController.popBackStack() })
        }
    }
}

@Composable fun TimetableScreen(onOpenLesson: (String) -> Unit) {
    Button(onClick = { onOpenLesson("algebra-1") }) { Text("Open Algebra") }
}

@Composable fun LessonScreen(lessonId: String, onBack: () -> Unit) {
    Column { Text("Lesson $lessonId"); TextButton(onClick = onBack) { Text("Back") } }
}
```

* Each destination is a `NavBackStackEntry`, which is a lifecycle owner, a `ViewModelStoreOwner` and a saved-state owner. A `viewModel()` call inside `composable<LessonRoute>` is scoped to that destination and cleared when it's popped.
* Screens receive **callbacks** (`onOpenLesson`), not the `NavController`, so they stay previewable and testable.
* Pass IDs in routes, not whole objects; load the object from a repository in the destination's `ViewModel`.

> **Note:** a newer library, **Navigation 3**, models the back stack as a list the app owns and observes. This chapter uses Navigation 2.8's API, which is what most production apps run today; check the current status of both before starting a new app.

### 4.14 CompositionLocal

A **`CompositionLocal`** passes a value implicitly down the tree, so intermediate composables don't need a parameter for it. `MaterialTheme`, `LocalContext`, `LocalDensity` and `LocalLifecycleOwner` are all composition locals.

```kotlin
data class Currency(val code: String, val symbol: String)

val LocalCurrency = staticCompositionLocalOf { Currency("INR", "₹") }

@Composable
fun AmountText(paise: Long) {
    val currency = LocalCurrency.current
    Text("${currency.symbol}${paise / 100}.${(paise % 100).toString().padStart(2, '0')}")
}

@Composable
fun MerchantCheckout() {
    CompositionLocalProvider(LocalCurrency provides Currency("USD", "$")) {
        AmountText(paise = 49_999)          // shows $499.99
    }
}
```

* `compositionLocalOf` tracks which composables read the value, so only they recompose when it changes. Use it for values that change.
* `staticCompositionLocalOf` doesn't track reads; a change recomposes the whole provided subtree. Reads are cheaper, so use it for values that almost never change (currency, design tokens).
* Use composition locals sparingly: they're implicit dependencies. Data a composable needs to do its job should be a parameter.

### 4.15 Theming with Material 3

**Material 3** (`androidx.compose.material3`) provides components (`Button`, `TopAppBar`, `NavigationBar`) and a theme made of a **color scheme**, **typography** and **shapes**, all exposed through composition locals.

```kotlin
@Composable
fun EduVerseTheme(darkTheme: Boolean = isSystemInDarkTheme(), content: @Composable () -> Unit) {
    val context = LocalContext.current
    val colors = when {
        Build.VERSION.SDK_INT >= Build.VERSION_CODES.S ->
            if (darkTheme) dynamicDarkColorScheme(context) else dynamicLightColorScheme(context)
        darkTheme -> darkColorScheme(primary = Color(0xFF9FA8DA))
        else -> lightColorScheme(primary = Color(0xFF3F51B5))
    }
    MaterialTheme(colorScheme = colors, content = content)
}
```

* **Dynamic color** (Android 12+) derives the scheme from the user's wallpaper. Brands with strict colors, like PayFlow, usually skip it.
* Components read `MaterialTheme.colorScheme.primary` and friends, so switching themes recolors everything without touching screens.

### 4.16 View Interop

Compose and Views live in the same window and can nest in both directions.

<!-- diagram: diagrams/13-interop.mmd -->
```mermaid
flowchart TB
    subgraph X["Views app migrating screen by screen"]
        ACT["Activity · XML layout"] --> CV["ComposeView<br/>setContent"]
        CV --> NEW["new Compose screen"]
    end
    subgraph Y["Compose app reusing a View"]
        CS["Compose screen"] --> AV["AndroidView<br/>factory · update"]
        AV --> OLD["legacy View<br/>CalendarView · MapView"]
    end
    X ~~~ Y
```

* **`ComposeView`** is a `View` that hosts a composition. Add it to an XML layout or a `RecyclerView` row, then call `setContent { }`.
* **`AndroidView`** is a composable that hosts a `View`. `factory` creates it once; `update` runs on every recomposition where its state reads changed, to push new values into the view.

Full examples are in [§12](#12-compose-vs-android-views-interop-in-both-directions).

### 4.17 Testing and Previews

* **`@Preview`** renders a composable inside Android Studio without running the app. Because UDF screens are stateless, previews just pass sample state.
* **Compose UI tests** (`androidx.compose.ui:ui-test-junit4`) find nodes through the **semantics tree** — the same tree accessibility services use — and act on them.

```kotlin
@Preview(name = "Quiz · answered", showBackground = true)
@Composable
fun QuizScreenPreview() {
    MaterialTheme {
        QuizScreen(state = QuizUiState(question = "2 + 2 = ?", options = listOf("3", "4"), selected = "4"), onSelect = {})
    }
}
```

```kotlin
// androidTest — requires ui-test-junit4
class QuizScreenTest {
    @get:Rule val composeRule = createComposeRule()

    @Test fun selectingAnOptionCallsBack() {
        var picked: String? = null
        composeRule.setContent {
            QuizScreen(state = QuizUiState(question = "2 + 2 = ?", options = listOf("3", "4")), onSelect = { picked = it })
        }
        composeRule.onNodeWithText("4").performClick()
        assertEquals("4", picked)
    }
}
```

* `createComposeRule()` hosts content in a test Activity and **synchronises** with Compose: actions and assertions wait until recomposition and animations are idle.
* Find nodes by text, content description or `Modifier.testTag("pay-button")`. Testing through semantics also checks that your UI is accessible.

---

## 5. UI Representation

Compose keeps three related structures in memory for each composition. Knowing which is which explains most performance advice.

| Structure | What it holds | Created by | Changes when |
| --------- | ------------- | ---------- | ------------ |
| **Slot table** | Groups, remembered values, last arguments | Composition | A scope recomposes |
| **LayoutNode tree** | One node per emitted UI element, with its modifier chain | The `Applier` during composition | Elements are added, removed or moved |
| **Snapshot state objects** | `MutableState`, `SnapshotStateList`, … with per-snapshot records | Your code | You write to them |

Below the LayoutNode tree, Compose draws with **RenderNodes** — the same display-list objects the View system uses — so both toolkits share the platform's render thread and GPU path described in [Rendering](../../04-mobile-platform/rendering/README.md).

There's no `View` per composable. A whole Compose hierarchy usually lives inside **one** `AndroidComposeView`, which the system sees as a single View. Accessibility, autofill and testing work through the **semantics tree**, which Compose builds from semantics modifiers and exposes to the platform.

### Runtime Caveats

> **Real hardware caveat (Android ART):** Compose is a library inside your APK, not part of the OS. Code in the OS framework is precompiled on the device; library code starts **interpreted and JIT-compiled** until ART compiles it in the background. First launches and first scrolls are therefore slower unless the app ships **Baseline Profiles**, which tell ART to compile hot code ahead of time at install. See [Performance](../../04-mobile-platform/performance/README.md).

> **Clarification (debug builds):** debug builds run with extra checks, without R8 optimisation and often interpreted. Never judge Compose scroll performance from a debug build; measure a release build with a profile installed.

> **Note (Kotlin/JVM):** a lambda that captures variables is an object allocation. Strong skipping remembers lambdas inside composables, so a recomposition usually reuses the same instance; lambdas created outside composition (in a `ViewModel` function returning a new lambda each time) don't get that benefit.

---

## 6. Step-by-Step Execution

Let's trace a single tap through Compose. EduVerse shows a quiz question with a timer. The student taps option **B**.

```kotlin
@Composable
fun QuestionCard(question: String, options: List<String>, secondsLeft: () -> Int) {
    var selected by rememberSaveable { mutableStateOf<String?>(null) }   // [S]
    Card(Modifier.padding(16.dp)) {
        Text(question)                                                   // [Q]
        options.forEach { opt ->
            FilterChip(selected = opt == selected, onClick = { selected = opt }, label = { Text(opt) })  // [C]
        }
        TimerText(secondsLeft)                                           // [T]
    }
}

@Composable
fun TimerText(secondsLeft: () -> Int) {
    Text("${secondsLeft()}s")             // the timer's read lives inside this small scope
}
```

**Step 1: Input.** The touch arrives on the main thread. The `FilterChip` for **B** recognises a click and calls its `onClick` lambda.

**Step 2: State write.** `selected = "B"` writes to the `MutableState` stored at slot **[S]**. The write goes into the global snapshot. Nothing is redrawn yet.

**Step 3: Apply and invalidate.** Before the next frame, Compose applies the global snapshot. The apply observer learns that `selected` changed and looks up who read it: the `Card` content lambda inside `QuestionCard`, which read `selected` while building the chips. That scope is marked **invalid**.

**Step 4: Frame.** The `Recomposer` is waiting on the `Choreographer`. At the next vsync it wakes and recomposes invalid scopes, parents first.

**Step 5: Recompose the scope.** The `Card` content lambda runs again. `Text(question)` at **[Q]** gets the same `String`; it's stable and equal, so it's **skipped**. Each `FilterChip` at **[C]** is checked in turn. Nothing was selected before, so only chip **B**'s `selected` argument changed (`false` → `true`); it recomposes. Chips **A** and **C** still get `false` and the same remembered `onClick` lambda, so they're skipped. (If **A** had been selected before, it would recompose too.)

**Step 6: Timer stays out.** `TimerText` at **[T]** receives the same `secondsLeft` lambda instance (remembered by strong skipping), so it's skipped. When the timer ticks, only `TimerText`'s own scope recomposes, because only it reads the seconds.

**Step 7: Apply changes.** The recomposition produced a short list of changes: a new colour and a check icon for chip B. The `Applier` applies them to the LayoutNode tree.

**Step 8: Layout.** The chip with the new check icon is slightly wider, so it's remeasured; its parent repositions the chips after it. Nodes whose constraints and content didn't change keep their old measurements.

**Step 9: Draw.** Changed nodes re-record their drawing. The frame's display list goes to the render thread and then the GPU. The student sees **B** selected one or two refreshes after the tap.

**Step 10: Rotation.** If the student now rotates the phone, the Activity is recreated and composition starts from scratch. `rememberSaveable` restores `"B"` from the saved `Bundle`, so the selection is still there.

---

## 7. Cost of Recomposition

Big O for UI is about **how much work grows** with the size of the screen and the frequency of changes. (See [Big O](../../01-computer-science-foundations/04-big-o/README.md).)

| Operation | Cost | Why |
| --------- | ---: | --- |
| First composition of a screen | O(n) | Every composable in the tree runs once; n = number of calls |
| Recompose one invalid scope | O(k) | Only that scope's body runs; k = calls inside it, minus skipped subtrees |
| Skip check for one call | O(p) | Compare p parameters (each `equals` or `===`) |
| `remember` lookup | O(1) | The slot is found by position, not by searching |
| State write | O(r) | Invalidate the r scopes that read it |
| Layout pass | O(m) | Each node measured at most once; m = nodes needing remeasure |
| `LazyColumn` frame | O(visible) | Only visible items plus prefetch are composed, not the whole list |
| `Column` with `forEach` | O(N) | All N children are composed and laid out, visible or not |

**Best case.** A state is read by one small leaf composable, and its change only affects drawing. The work per change is O(1): one draw lambda reruns.

**Worst case.** A frequently changing value (scroll offset, animation, timer, streaming token) is read at the top of a screen, every child has an unstable parameter that's a new instance each time, and the list is a `Column` with 1,000 rows. Every frame, every row recomposes and remeasures: O(N) per frame, and the frame budget (about 16.7 ms at 60 Hz, 8.3 ms at 120 Hz) is gone.

**Why it matters on mobile.** Recomposition cost isn't paid once — it's paid **per change**. A value that changes every frame multiplies any O(N) mistake by 60 or 120 per second.

---

## 8. Memory Cost

| Cost | Grows with | Notes |
| ---- | ---------- | ----- |
| Slot table | Number of composable calls and remembered values on screen | Roughly proportional to the visible UI; released when content leaves composition |
| LayoutNode tree | Number of emitted elements | One node per element, much lighter than a `View` |
| Remembered objects | What you `remember` | A remembered bitmap or large list lives as long as the composable stays in composition |
| Snapshot records | Concurrent snapshots | Old records are freed once no snapshot can see them |
| Lazy list items | Visible items + prefetch + reuse pool | Off-screen items are disposed or kept for reuse; their `remember` state is lost |
| Saved state | `rememberSaveable` values | Stored in a `Bundle`; the whole saved state must stay well under the binder transaction limit (about 1 MB, shared across the process) |

Memory risks specific to Compose:

* **Remembering too much**: `remember { loadAllLessons() }` keeps the whole list for the screen's lifetime. Load in a `ViewModel` and expose what's visible.
* **Leaking through effects**: a listener registered in `LaunchedEffect` without cleanup, or a callback stored in a singleton, keeps the composable's captured objects alive. Use `DisposableEffect` with `onDispose`.
* **Holding a `Context` or `View`** in a `ViewModel` (for example from `LocalContext.current`) leaks the Activity across rotation. See [Android](../../04-mobile-platform/android/README.md) for lifecycle-safe patterns.
* **Large `rememberSaveable` values** risk a `TransactionTooLargeException` when the Activity is stopped. Save IDs, not data.

---

## 9. Advantages and Risks

| Advantages | Risks |
| ---------- | ----- |
| UI is a function of state: one source of truth, fewer drift bugs | Easy to read state too high and recompose too much |
| Less code than XML + adapters + view holders | Stability rules are subtle; small model changes can stop skipping |
| Kotlin all the way: types, refactoring, coroutines | Side effects in composable bodies cause repeated or missing work |
| Unbundled: fixes and features on every supported Android version | Library code is JIT-compiled at first; needs Baseline Profiles |
| Stateless composables are trivial to preview and test | Lazy list keys, `contentType` and `remember` scoping must be right |
| Interop lets big apps migrate one screen at a time | Two toolkits in one app during migration: more to learn, larger APK |
| Same mental model as Flutter, SwiftUI and React | Debugging "why did this recompose?" needs tooling (Layout Inspector, compiler reports) |

### Interview Pitfalls Checklist

* Saying "Compose redraws the whole screen on every change." It recomposes invalidated scopes and skips unchanged calls.
* Putting a network call or analytics event directly in a composable body.
* Using `remember` for state that must survive rotation or process death.
* Forgetting `key` in a `LazyColumn` whose items can be inserted, removed or reordered.
* Reading an animated or scrolling value in composition when a lambda modifier would defer the read.
* Annotating a mutable class `@Immutable` to "fix" skipping.
* Collecting flows with `collectAsState()` and wondering why work continues in the background.
* Judging performance in a debug build.

---

## Part II — Platform Examples

Sections 10–15 compare Compose with the other languages and UI toolkits in this book. Sections 16–18 build real screens for PayFlow and EduVerse.

---

## 10. Compose vs Plain Kotlin: The Runtime Is a Tree Manager

The Compose **runtime** (`androidx.compose.runtime`) knows nothing about pixels. It manages a tree of *any* node type, through an **`Applier`** you supply. Compose UI is one applier (for `LayoutNode`s); libraries use the same runtime to build other trees, such as state models or remote UI descriptions.

This tiny harness drives a real composition on a plain JVM. It's what produced the outputs in §4:

```kotlin
import androidx.compose.runtime.*
import androidx.compose.runtime.snapshots.Snapshot
import kotlinx.coroutines.*

/** A minimal node type: just a name and children. */
class Node(val name: String) { val children = mutableListOf<Node>() }

/** Tells the runtime how to insert, move and remove [Node]s. */
class NodeApplier(root: Node) : AbstractApplier<Node>(root) {
    override fun insertTopDown(index: Int, instance: Node) { current.children.add(index, instance) }
    override fun insertBottomUp(index: Int, instance: Node) {}
    override fun remove(index: Int, count: Int) { repeat(count) { current.children.removeAt(index) } }
    override fun move(from: Int, to: Int, count: Int) {}
    override fun onClear() { root.children.clear() }
}

/** Emits one [Node] into the tree, the way `Text` emits a LayoutNode. */
@Composable
fun Leaf(name: String) {
    ComposeNode<Node, NodeApplier>(factory = { Node(name) }, update = {})
}

/**
 * Composes [content], then runs each step (a state change) and lets the
 * Recomposer process it, like one frame per step.
 */
fun runComposition(content: @Composable () -> Unit, steps: List<() -> Unit>) = runBlocking {
    val clock = object : MonotonicFrameClock {               // stands in for Choreographer
        override suspend fun <R> withFrameNanos(onFrame: (Long) -> R): R {
            yield()
            return onFrame(System.nanoTime())
        }
    }
    val context = coroutineContext + clock
    val recomposer = Recomposer(context)
    val job = launch(context) { recomposer.runRecomposeAndApplyChanges() }
    val composition = Composition(NodeApplier(Node("root")), recomposer)
    composition.setContent(content)
    for (step in steps) {
        step()
        Snapshot.sendApplyNotifications()                    // what Compose UI does before a frame
        delay(20)
    }
    composition.dispose()
    recomposer.cancel()
    job.cancel()
}
```

What happens when it runs:

* `Composition(applier, recomposer)` creates an empty slot table bound to our applier. `setContent` runs the content once — the first composition — and `ComposeNode` asks the applier to insert `Node`s.
* `Recomposer.runRecomposeAndApplyChanges()` is a coroutine that waits for invalidations, then waits for a frame from the `MonotonicFrameClock`, then recomposes. On Android, the clock is backed by `Choreographer`.
* `Snapshot.sendApplyNotifications()` publishes writes made in the global snapshot, which is what wakes the recomposer.

| Plain Kotlin | Compose runtime |
| ------------ | --------------- |
| A function forgets everything when it returns | A composable's group in the slot table keeps remembered values |
| `val cache = lazy { … }` per object | `remember { … }` per **call position** |
| `Observable` / `Flow` you subscribe to | Snapshot state: reading subscribes automatically |
| You call functions | The runtime decides when to call, rerun or skip them |
| `coroutineScope { }` ties work to a block | `LaunchedEffect` ties work to a composable's time in composition |

> **Note:** the JVM run needed tiny stand-ins for three Android classes the runtime touches (`Looper`, `Trace`, `Parcelable`); the composition, snapshot and recomposition logic is the real library.

---

## 11. Compose vs Dart: Immutable Values and Cheap Equality

Skipping in Compose and rebuild-avoidance in Flutter both depend on **cheaply proving that inputs haven't changed**. Kotlin and Dart give you different tools for that.

```dart
class Lesson {
  const Lesson(this.id, this.title);
  final String id;
  final String title;

  @override
  bool operator ==(Object other) => other is Lesson && other.id == id && other.title == title;

  @override
  int get hashCode => Object.hash(id, title);
}

void main() {
  const a = Lesson('l1', 'Fractions');
  const b = Lesson('l1', 'Fractions');
  final c = Lesson('l1', 'Fractions');
  print(identical(a, b)); // true  — const objects are canonicalised
  print(identical(a, c)); // false — a new instance at runtime
  print(a == c);          // true  — value equality we wrote by hand
}
```

| Idea | Kotlin + Compose | Dart + Flutter |
| ---- | ---------------- | -------------- |
| Value equality | `data class` generates `equals`/`hashCode` | Write `==`/`hashCode` by hand (or generate with a package) |
| Immutability | `val` properties; `@Immutable` promise | `final` fields; `const` constructors |
| Compile-time constants | `const val` for primitives and strings only | `const` objects of any class with a `const` constructor |
| "Unchanged" check used by the UI | `equals` (stable) or `===` (unstable) per parameter | `identical(oldWidget, newWidget)` — a `const` widget is never rebuilt |
| Collections | `List` is a read-only *view*; use `ImmutableList` to promise immutability | `List.unmodifiable`, or `const [...]` |

* Dart's `const` gives you **one canonical instance** per distinct value, so an identity check is enough. Compose has no equivalent for arbitrary objects, which is why it compares stable parameters with `equals`.
* Kotlin's `data class` gives value equality for free, so passing a new-but-equal `Lesson` skips (as §4.5 showed). In Dart, a new non-`const` widget is always rebuilt unless you add your own checks.

---

## 12. Compose vs Android Views: Interop in Both Directions

Real apps migrate gradually. EduVerse has a View-based Activity with a legacy `CalendarView` timetable, and wants new screens in Compose.

```kotlin
import android.os.Bundle
import android.widget.CalendarView
import android.widget.LinearLayout
import androidx.activity.ComponentActivity
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableLongStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.ComposeView
import androidx.compose.ui.platform.ViewCompositionStrategy
import androidx.compose.ui.viewinterop.AndroidView

/** A Views screen that hosts one Compose banner: Compose inside Views. */
class LegacyTimetableActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val root = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }
        val banner = ComposeView(this).apply {
            setViewCompositionStrategy(ViewCompositionStrategy.DisposeOnViewTreeLifecycleDestroyed)
            setContent { MaterialTheme { Text("New: AI tutor is here") } }
        }
        root.addView(banner)
        root.addView(CalendarView(this))
        setContentView(root)
    }
}

/** A Compose screen that reuses the legacy CalendarView: Views inside Compose. */
@Composable
fun TimetablePicker(onDateSelected: (Long) -> Unit) {
    var selected by remember { mutableLongStateOf(System.currentTimeMillis()) }
    AndroidView(
        modifier = Modifier.fillMaxWidth(),
        factory = { context ->
            CalendarView(context).apply {
                setOnDateChangeListener { view, _, _, _ ->
                    selected = view.date
                    onDateSelected(view.date)
                }
            }
        },
        update = { view -> view.date = selected },   // push Compose state into the View
    )
}
```

* `ComposeView` is an ordinary `View`. When it's attached to a window, it starts a composition; the **composition strategy** decides when to dispose it. `DisposeOnViewTreeLifecycleDestroyed` ties it to the lifecycle owner (the Activity or a Fragment's view lifecycle), which avoids leaks when views are detached and reattached.
* `AndroidView`'s `factory` runs once, when the composable enters composition. `update` runs after that and again whenever state it reads (`selected`) changes. That's the only place to mutate the View.
* The View's listener writes Compose state, and `update` writes the View. Keep one direction authoritative to avoid feedback loops.

| Task | Views | Compose |
| ---- | ----- | ------- |
| Show / hide | `view.visibility = GONE` | `if (visible) { … }` |
| Update text | `textView.text = …` | Change state; `Text(state.title)` |
| List | `RecyclerView` + adapter + `DiffUtil` | `LazyColumn { items(list, key = …) }` |
| Custom drawing | Override `onDraw(Canvas)` | `Modifier.drawBehind { }` / `Canvas { }` |
| Custom layout | Override `onMeasure` / `onLayout` | `Layout { measurables, constraints -> }` |
| Lifecycle-aware work | `lifecycleScope` + `repeatOnLifecycle` | `LaunchedEffect` + `collectAsStateWithLifecycle` |

---

## 13. Compose vs Flutter: Recomposition vs Rebuild

Flutter and Compose share the same idea: UI as a function of state. The vocabulary differs.

```dart
import 'package:flutter/material.dart';

class AnswerPicker extends StatefulWidget {
  const AnswerPicker({super.key, required this.options});
  final List<String> options;

  @override
  State<AnswerPicker> createState() => _AnswerPickerState();
}

class _AnswerPickerState extends State<AnswerPicker> {
  String? _selected;

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        for (final option in widget.options)
          ChoiceChip(
            key: ValueKey(option),
            label: Text(option),
            selected: option == _selected,
            onSelected: (_) => setState(() => _selected = option),
          ),
        const Text('Pick one answer'),
      ],
    );
  }
}
```

| Concept | Jetpack Compose | Flutter |
| ------- | --------------- | ------- |
| UI unit | `@Composable` function | `Widget` class with `build()` |
| Local state | `var x by remember { mutableStateOf(…) }` | `State` object field + `setState(() { … })` |
| What reruns | Only scopes that **read** the changed state | The whole `build()` of the `State` that called `setState` |
| Skipping children | Automatic: equal stable args / identical unstable args | `const` widgets; otherwise child widgets are rebuilt and the element tree diffs them |
| Identity in lists | `key(id)` / `items(key = …)` | `Key` (`ValueKey`, `ObjectKey`) |
| Retained tree | Slot table + LayoutNode tree | Element tree + RenderObject tree |
| Side effects | `LaunchedEffect`, `DisposableEffect` | `initState` / `dispose`, `didUpdateWidget` |
| Shared state | `ViewModel` + `StateFlow` | `ChangeNotifier` / Riverpod / Bloc |
| Implicit values | `CompositionLocal` | `InheritedWidget` (`Theme.of(context)`) |

* `setState` marks the whole `State` dirty; Flutter reruns its `build()` and then diffs child widgets. Compose's per-read tracking can rerun a smaller part of a function.
* Flutter's `const Text('Pick one answer')` is canonicalised, so its element sees an **identical** widget and does no work. Compose gets a similar result by skipping calls whose arguments are equal.

---

## 14. Compose vs SwiftUI: Two Declarative Toolkits

SwiftUI (2019) is Apple's declarative toolkit. Its model is close to Compose, with Swift's value types at the centre.

```swift
import SwiftUI

struct AnswerPicker: View {
    let options: [String]
    @State private var selected: String?

    var body: some View {
        VStack(alignment: .leading) {
            ForEach(options, id: \.self) { option in
                Button(option) { selected = option }
                    .bold(option == selected)
            }
        }
    }
}

@Observable
final class QuizModel {
    var secondsLeft = 60
}

struct QuizView: View {
    @State private var model = QuizModel()

    var body: some View {
        VStack {
            Text("\(model.secondsLeft)s left")
            AnswerPicker(options: ["1/2", "2/4", "1/8"])
        }
        .task {                                   // like LaunchedEffect: cancelled on disappear
            while model.secondsLeft > 0 {
                try? await Task.sleep(for: .seconds(1))
                model.secondsLeft -= 1
            }
        }
    }
}
```

| Concept | Jetpack Compose | SwiftUI |
| ------- | --------------- | ------- |
| UI unit | `@Composable fun` | `struct` conforming to `View`, with `var body` |
| Local state | `remember { mutableStateOf(…) }` | `@State` |
| Screen model | `ViewModel` + `StateFlow` | `@Observable` class (iOS 17+), or `ObservableObject` + `@Published` |
| Fine-grained tracking | Snapshot reads are tracked per scope | `@Observable` tracks which properties each `body` reads |
| Passing a writable value | Value + `onChange` callback (hoisting) | `@Binding` (two-way) |
| Effect tied to the screen | `LaunchedEffect` | `.task { }` (cancelled on disappear) |
| Cleanup | `DisposableEffect { onDispose { } }` | `.onDisappear { }` |
| List identity | `key = { it.id }` | `ForEach(items, id: \.id)` or `Identifiable` |
| Implicit values | `CompositionLocal` | `@Environment` |
| Memory model | JVM garbage collector | ARC; views are value types, state is stored by the framework |

* SwiftUI view structs are cheap values recreated on every update; the framework keeps `@State` storage outside the struct, much as Compose keeps `remember` values in the slot table.
* Both toolkits favour **one-way data flow**, but SwiftUI's `@Binding` makes two-way binding idiomatic, while Compose prefers an explicit value plus callback.

---

## 15. Compose vs React Native: Hooks and Re-rendering

React (and therefore React Native) introduced the model the others followed. The mapping is direct, with one important difference: React reruns the whole component function and relies on you to memoise.

```tsx
import React, { memo, useCallback, useEffect, useState } from 'react';
import { FlatList, Pressable, StyleSheet, Text } from 'react-native';

type Question = { id: string; text: string; options: string[] };

type RowProps = { q: Question; selected?: string; onSelect: (id: string, option: string) => void };

const QuestionRow = memo(function QuestionRow({ q, selected, onSelect }: RowProps) {
  return (
    <>
      <Text>{q.text}</Text>
      {q.options.map((o) => (
        <Pressable key={o} onPress={() => onSelect(q.id, o)}>
          <Text style={o === selected ? styles.selected : undefined}>{o}</Text>
        </Pressable>
      ))}
    </>
  );
});

const styles = StyleSheet.create({ selected: { fontWeight: 'bold' } });

export function Quiz({ questions }: { questions: Question[] }) {
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [secondsLeft, setSecondsLeft] = useState(60);

  useEffect(() => {
    const id = setInterval(() => setSecondsLeft((s) => Math.max(0, s - 1)), 1000);
    return () => clearInterval(id);              // cleanup, like onDispose
  }, []);

  const onSelect = useCallback(
    (id: string, option: string) => setAnswers((a) => ({ ...a, [id]: option })),
    [],
  );

  return (
    <FlatList
      data={questions}
      keyExtractor={(q) => q.id}
      ListHeaderComponent={<Text>{secondsLeft}s left</Text>}
      renderItem={({ item }) => (
        <QuestionRow q={item} selected={answers[item.id]} onSelect={onSelect} />
      )}
    />
  );
}
```

| Concept | Jetpack Compose | React Native |
| ------- | --------------- | ------------ |
| Local state | `remember { mutableStateOf(…) }` | `useState` |
| Derived value | `remember(key) { … }` / `derivedStateOf` | `useMemo` |
| Stable callback | Remembered automatically (strong skipping) | `useCallback` (or the React Compiler) |
| Skip a child | Automatic for equal inputs | `React.memo` (shallow prop comparison) |
| Effect + cleanup | `DisposableEffect { onDispose { } }` / `LaunchedEffect` | `useEffect(() => { …; return cleanup }, deps)` |
| List | `LazyColumn` + `key` | `FlatList` + `keyExtractor` |
| What reruns on state change | Scopes that read the state | The whole component and, without `memo`, its children |

* Every second, `setSecondsLeft` re-renders `Quiz`. Because `QuestionRow` is wrapped in `memo` and `onSelect` keeps its identity through `useCallback`, rows with unchanged props skip — the same effect strong skipping gives Compose automatically.
* The `useEffect` cleanup clears the interval when `Quiz` unmounts, exactly like `onDispose`. Without it, the timer keeps the component's closure alive.
* **Two heaps:** in React Native, the component tree, state and closures live on the JavaScript heap (Hermes), while the real native views live on the native heap. A Compose app has one JVM heap for both state and UI nodes. See [React Native](../../04-mobile-platform/react-native/README.md).

---

## 16. FinTech Example

### PayFlow: A Checkout Screen That Can't Double-Charge

The checkout keeps all screen state in a `ViewModel`, disables **Pay** while a request is in flight, and reuses one **idempotency key** for every retry of the same checkout, so the server charges at most once ([Idempotency](../../05-fintech/idempotency/README.md)).

```kotlin
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.material3.Button
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.Immutable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.lifecycle.SavedStateHandle
import androidx.lifecycle.ViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.createSavedStateHandle
import androidx.lifecycle.viewModelScope
import androidx.lifecycle.viewmodel.compose.viewModel
import java.util.UUID
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

sealed interface PayStatus {
    data object Idle : PayStatus
    data object Submitting : PayStatus
    data class Success(val paymentId: String) : PayStatus
    data class Failed(val message: String) : PayStatus
}

@Immutable
data class CheckoutUiState(
    val amountPaise: Long,
    val coupon: String = "",
    val status: PayStatus = PayStatus.Idle,
) {
    val canPay: Boolean get() = status is PayStatus.Idle || status is PayStatus.Failed
}

/** The network boundary; a real implementation calls PayFlow's API. */
fun interface PaymentGateway {
    suspend fun pay(amountPaise: Long, idempotencyKey: String): Result<String>
}

class CheckoutViewModel(
    private val gateway: PaymentGateway,
    savedState: SavedStateHandle,
) : ViewModel() {
    // One key per checkout attempt, saved so it survives process death too.
    private val idempotencyKey: String =
        savedState.get<String>(KEY) ?: UUID.randomUUID().toString().also { savedState[KEY] = it }

    private val _uiState = MutableStateFlow(CheckoutUiState(amountPaise = 49_999))
    val uiState: StateFlow<CheckoutUiState> = _uiState.asStateFlow()

    /** Normalises the coupon; validation happens server-side. */
    fun onCouponChange(code: String) = _uiState.update { it.copy(coupon = code.trim().uppercase()) }

    /** Starts a payment unless one is already running or finished. */
    fun onPay() {
        if (!_uiState.value.canPay) return                 // second tap is ignored
        _uiState.update { it.copy(status = PayStatus.Submitting) }
        viewModelScope.launch {
            val result = gateway.pay(_uiState.value.amountPaise, idempotencyKey)
            _uiState.update { state ->
                result.fold(
                    onSuccess = { id -> state.copy(status = PayStatus.Success(id)) },
                    onFailure = { e -> state.copy(status = PayStatus.Failed(e.message ?: "Payment failed")) },
                )
            }
        }
    }

    private companion object { const val KEY = "idempotency_key" }
}

@Composable
fun CheckoutRoute(gateway: PaymentGateway, onPaid: (String) -> Unit) {
    val viewModel: CheckoutViewModel = viewModel { CheckoutViewModel(gateway, createSavedStateHandle()) }
    val state by viewModel.uiState.collectAsStateWithLifecycle()
    CheckoutScreen(state, onCouponChange = viewModel::onCouponChange, onPay = viewModel::onPay, onPaid = onPaid)
}

@Composable
fun CheckoutScreen(
    state: CheckoutUiState,
    onCouponChange: (String) -> Unit,
    onPay: () -> Unit,
    onPaid: (String) -> Unit,
    modifier: Modifier = Modifier,
) {
    Column(modifier.padding(24.dp), verticalArrangement = Arrangement.spacedBy(16.dp)) {
        Text(formatInr(state.amountPaise), style = MaterialTheme.typography.displaySmall)
        OutlinedTextField(value = state.coupon, onValueChange = onCouponChange, label = { Text("Coupon") })
        val status = state.status
        when (status) {
            is PayStatus.Failed -> Text(status.message, color = MaterialTheme.colorScheme.error)
            is PayStatus.Success -> Text("Paid · ${status.paymentId}")
            PayStatus.Idle, PayStatus.Submitting -> {}
        }
        val payLabel = if (status is PayStatus.Failed) "Retry" else "Pay"
        Button(onClick = onPay, enabled = state.canPay, modifier = Modifier.fillMaxWidth()) {
            if (status is PayStatus.Submitting) CircularProgressIndicator(Modifier.size(18.dp))
            else Text(payLabel)
        }
        if (status is PayStatus.Success) {
            LaunchedEffect(status.paymentId) { onPaid(status.paymentId) }
        }
    }
}

/** Formats integer paise for display only; amounts are never stored as Double. */
fun formatInr(paise: Long): String = "₹${paise / 100}.${(paise % 100).toString().padStart(2, '0')}"
```

* **One source of truth:** the composable never decides whether a payment is running. It renders `state.status`, and `canPay` is derived from it, so the button can't be enabled during `Submitting`.
* **Double-tap safety:** both taps arrive on the main thread. The first sets `Submitting` synchronously before the coroutine starts, so the second tap sees `canPay == false` and returns. The idempotency key covers the remaining case — a timeout followed by a retry.
* **Rotation and process death:** the `ViewModel` survives rotation with its in-flight coroutine; the idempotency key is in `SavedStateHandle`, so even a restored process retries with the same key.
* **Navigation as an effect:** on success, `LaunchedEffect(paymentId)` calls `onPaid` once per payment ID, not on every recomposition.
* **Money:** amounts are `Long` paise and formatted only for display, so no floating-point value ever represents money.

---

## 17. EdTech Example

### EduVerse: A Timed Quiz That Doesn't Recompose Every Second

A quiz with 200 questions and a one-second timer is the classic "state read too high" trap. The fix is to keep the timer in its own flow and read it in the smallest possible scope.

```kotlin
class TimedQuizViewModel(questions: List<QuizItem.Mcq>) : ViewModel() {
    private val _questions = MutableStateFlow(questions)
    val questions: StateFlow<List<QuizItem.Mcq>> = _questions.asStateFlow()

    private val _answers = MutableStateFlow<Map<String, String>>(emptyMap())
    val answers: StateFlow<Map<String, String>> = _answers.asStateFlow()

    // The timer is a separate flow, so ticks never touch the question list.
    val secondsLeft: StateFlow<Int> = flow {
        for (s in 600 downTo 0) { emit(s); delay(1_000) }
    }.stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), 600)

    /** Stores one answer; the map is replaced, never mutated in place. */
    fun onAnswer(questionId: String, option: String) = _answers.update { it + (questionId to option) }
}

@Composable
fun TimedQuizRoute(viewModel: TimedQuizViewModel) {
    val questions by viewModel.questions.collectAsStateWithLifecycle()
    val answers by viewModel.answers.collectAsStateWithLifecycle()
    val seconds = viewModel.secondsLeft.collectAsStateWithLifecycle()   // State, not its value

    Column {
        TimerChip(secondsLeft = { seconds.value })                     // read deferred into TimerChip
        val allAnswered by remember(questions, answers) {
            derivedStateOf { questions.all { it.id in answers } }
        }
        LazyColumn(Modifier.weight(1f)) {
            items(questions, key = { it.id }, contentType = { "mcq" }) { q ->
                McqRow(q, answers[q.id], onAnswer = { viewModel.onAnswer(q.id, it) })
            }
        }
        Button(onClick = { /* submit */ }, enabled = allAnswered) { Text("Submit") }
    }
}

@Composable
fun TimerChip(secondsLeft: () -> Int) {
    val s = secondsLeft()
    AssistChip(onClick = {}, label = { Text("%d:%02d".format(s / 60, s % 60)) })
}
```

* `TimedQuizRoute` holds `seconds` as a `State<Int>` and passes a lambda, so only `TimerChip` reads the value. Each tick recomposes one chip, not 200 rows.
* `SharingStarted.WhileSubscribed(5_000)` stops the timer flow five seconds after the screen stops collecting (for example, in the background) but keeps it across a quick rotation.
* Rows use `key = { it.id }`, so an answer stays attached to its question while scrolling. Answers live in the `ViewModel`, so they survive rows being disposed off-screen and rotation.
* `McqRow` gets a new `onAnswer` lambda per item, but strong skipping remembers it (it captures `viewModel` and `q`, both unchanged), so unanswered rows skip when another row is answered.

---

## 18. AI Example

### EduVerse AI Tutor: Streaming an Answer Without a Recomposition Storm

An LLM streams the tutor's answer token by token, sometimes dozens per second. Writing each token straight into state is fine for correctness, because Compose **batches** state writes: however many writes happen between two frames, the reader recomposes at most once per frame.

```kotlin
var renders = 0

@Composable
fun TutorAnswer(answer: State<String>) {
    renders++
    Leaf(answer.value)
}

fun main() {
    val answer = mutableStateOf("")
    val tokens = listOf("Photo", "synthesis ", "turns ", "light ", "into ", "chemical ", "energy.")
    runComposition(
        content = { TutorAnswer(answer) },
        // Each step is one frame; 7 tokens arrive within 2 frames.
        steps = listOf(
            { tokens.take(4).forEach { answer.value += it } },
            { tokens.drop(4).forEach { answer.value += it } },
        ),
    )
    println("final=\"${answer.value}\" renders=$renders")
}
// Output:
// final="Photosynthesis turns light into chemical energy." renders=3
```

Seven writes produced three compositions: the first one, and one per frame. In the app, the tutor screen looks like this:

```kotlin
data class TutorUiState(val question: String = "", val answer: String = "", val streaming: Boolean = false)

/** The model boundary: emits tokens as the server streams them. */
fun interface TutorModel {
    fun stream(question: String): Flow<String>
}

class TutorViewModel(private val model: TutorModel) : ViewModel() {
    private val _uiState = MutableStateFlow(TutorUiState())
    val uiState: StateFlow<TutorUiState> = _uiState.asStateFlow()
    private var job: Job? = null

    /** Starts a new answer, cancelling any answer still streaming. */
    fun ask(question: String) {
        job?.cancel()
        _uiState.value = TutorUiState(question = question, streaming = true)
        job = viewModelScope.launch {
            val buffer = StringBuilder()
            model.stream(question)
                .onCompletion { _uiState.update { it.copy(streaming = false) } }
                .collect { token ->
                    buffer.append(token)
                    _uiState.update { it.copy(answer = buffer.toString()) }
                }
        }
    }

    fun stop() { job?.cancel() }
}

@Composable
fun TutorScreen(state: TutorUiState, onStop: () -> Unit) {
    val scroll = rememberScrollState()
    LaunchedEffect(state.answer.length) { scroll.animateScrollTo(scroll.maxValue) }   // follow the text
    Column(Modifier.padding(16.dp)) {
        Text(state.question, style = MaterialTheme.typography.titleMedium)
        Text(state.answer, modifier = Modifier.weight(1f).verticalScroll(scroll))
        if (state.streaming) OutlinedButton(onClick = onStop) { Text("Stop") }
    }
}
```

* The stream runs in `viewModelScope`, so it survives rotation and is cancelled when the user leaves the tutor for good (the `ViewModel` is cleared) or taps **Stop**.
* `onCompletion` runs on normal completion, errors **and** cancellation, so `streaming` always returns to `false`.
* `LaunchedEffect(state.answer.length)` restarts on each new chunk and cancels the previous scroll animation, so the view follows the text smoothly.
* For very long answers, `buffer.toString()` on every token copies the whole answer (O(n²) total). Production code emits every few tokens or every frame (for example with `sample` or by chunking) and renders Markdown incrementally.

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing a Compose design system used by many apps, you would publish stateless components with `modifier` parameters, Material 3 tokens through composition locals, and compiler stability reports checked in CI. |
| **Stripe** | If designing a drop-in Compose payment sheet for merchants, you would expose one stateless composable plus a state holder, never require merchants to pass mutable objects, and keep the idempotency key inside the SDK. |
| **Razorpay** | If designing a Compose checkout used in low-end markets, you would ship Baseline Profiles for the checkout journey and measure cold start and first-frame time with Macrobenchmark on entry-level devices. |
| **PhonePe** | If designing a home screen with many independently updating widgets, you would give each widget its own state flow and defer frequently changing reads (balances animating, banners auto-scrolling) to layout or draw lambdas. |
| **Physics Wallah** | If designing a live-class screen with a video player, chat and polls, you would host the player through `AndroidView`, keep chat in a keyed `LazyColumn`, and batch incoming messages per frame. |
| **Teachmint** | If designing offline attendance marking for a class of 60, you would keep marks in a `ViewModel` backed by Room, use stable student IDs as lazy keys, and store only the class ID in saved state. |

---

## 20. Architecture Insight

A Staff Engineer treats Compose as a **rendering function** at the edge of the app, and keeps business logic out of it.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| State location | `remember` in composables — simple, local | `ViewModel` + `StateFlow` — survives rotation, testable |
| UI state shape | One `UiState` per screen — consistent snapshots | Several flows — finer recomposition (e.g. a separate timer) |
| Parameters | Pass whole models — fewer parameters | Pass primitives / immutable models — reliable skipping |
| Collections | `List<T>` — idiomatic | `ImmutableList<T>` — explicit stability |
| Navigation | One `NavHost` — simple | Nested graphs per feature — modular, scoped ViewModels |
| Migration | Big-bang rewrite — clean | Screen-by-screen via interop — safe, slower |

How experienced teams apply this:

* **Layers:** design-system module (theme, stateless components) → feature modules (stateless screens + route composables) → `ViewModel`s and repositories. Screens never see repositories.
* **Stateless by default:** every screen has a stateless `XScreen(state, callbacks)` and a thin `XRoute` that wires the `ViewModel`. Previews and UI tests target `XScreen`.
* **Make performance visible:** enable Compose compiler reports in CI and fail the build when a hot composable loses skippability; check recomposition counts in Android Studio's Layout Inspector; capture composition traces in Perfetto.
* **Measure release builds:** Macrobenchmark for startup and scroll jank on real devices; Baseline Profiles generated for key journeys and verified in CI ([Performance](../../04-mobile-platform/performance/README.md)).
* **Guard side effects:** lint for composables that call suspend functions or repositories directly; one-time work goes in `ViewModel`s.
* **Accessibility through semantics:** content descriptions, `Modifier.semantics`, and touch targets of at least 48 dp; UI tests use the same semantics tree.

Experienced engineers ask:

> "When this value changes, which scopes read it — and which phase are they in?"

---

## 21. Design Decision Lab

**Scenario:** PayFlow is rewriting its checkout in Compose. The screen shows the amount, a coupon field, saved payment methods, a **Pay** button and the payment status. A junior engineer has prototyped it with `remember` state spread across composables. The team must choose where checkout state lives before the SDK ships to merchants.

**Should the team:**

* **Option A** — Keep state in composables: `remember { mutableStateOf(…) }` for the coupon, selected method and payment status, with a coroutine launched from the button's `onClick`?
* **Option B** — Move all screen state into a `CheckoutViewModel` exposing one `StateFlow<CheckoutUiState>`, keep composables stateless, and keep only pure UI-element state (focus, scroll, an expanded dropdown) local?

<!-- diagram: diagrams/14-checkout-decision.mmd -->
```mermaid
flowchart TB
    Start["PayFlow checkout<br/>amount · coupon · pay status"] --> A
    Start --> B
    subgraph A["Option A — remember in composables"]
        A1["state spread across<br/>many composables"] --> A2["lost on rotation · double pay<br/>hard to test"]
    end
    subgraph B["Option B — ViewModel UiState"]
        B1["one StateFlow · stateless UI"] --> B2["survives rotation · one source<br/>unit-testable"]
    end
    A ~~~ B
    B --> Pick["Choose B<br/>keep only UI-element state local"]
```

**Discussion:** Option A is quick to write and fine for a demo. In production it fails in exactly the moments payments care about. Rotation destroys `remember` state, so a payment in flight loses its "Submitting" status and the user sees an enabled **Pay** button. A coroutine launched from `rememberCoroutineScope` is cancelled when the composable leaves, possibly after the request was sent but before the result was recorded. State spread across several composables can disagree, and none of it can be unit-tested without a UI.

Option B gives one source of truth that survives rotation, keeps the in-flight request alive in `viewModelScope`, and lets the team unit-test every transition (`Idle → Submitting → Success / Failed`) with plain JUnit and fake gateways. The idempotency key and any values needed after process death go in `SavedStateHandle`. Stateless composables are previewable in every status and reusable inside merchant apps. The cost is a little more structure, and care that high-frequency values (like a countdown) don't live in the same `UiState` as rarely changing ones.

Production checkout screens choose **Option B**. Local `remember` stays for state that belongs to a UI element and is harmless to lose — whether a tooltip is open, a text field's focus, or a list's scroll position.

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

* Compose describes UI as Kotlin functions of state; the runtime applies only the differences, replacing hand-written View mutations.
* The compiler plugin adds `$composer` and `$changed`, wraps calls in keyed groups and makes them restartable and skippable; the slot table stores everything by position.
* A state write invalidates only the scopes that read it; recomposition skips calls whose arguments are unchanged — `equals` for stable types, identity for unstable ones under strong skipping.
* `remember` survives recomposition, `rememberSaveable` survives rotation and process death, `ViewModel` survives rotation, and saved state or disk survive the rest.
* Hoist state: stateless screens take state and callbacks; a `ViewModel` exposes a `StateFlow` collected with `collectAsStateWithLifecycle`.
* Side effects belong in `LaunchedEffect`, `DisposableEffect`, `SideEffect` or `rememberCoroutineScope`, never in a composable body.
* Defer frequently changing reads to layout or draw lambdas, give lazy items stable keys, and measure release builds with Baseline Profiles.

**Next chapters:** [Android](../../04-mobile-platform/android/README.md) · [Rendering](../../04-mobile-platform/rendering/README.md) · [Memory Fundamentals](../../01-computer-science-foundations/01-memory-fundamentals/README.md)
