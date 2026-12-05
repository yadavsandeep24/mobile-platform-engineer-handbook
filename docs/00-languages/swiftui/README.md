# SwiftUI

> **Volume 0 – Languages**
>
> *"In SwiftUI you don't change the screen. You change the state, and describe the screen that state deserves."*

---

## 1. Introduction

PayFlow's iOS checkout had a bug that only appeared on Fridays.

The marketing team ran a "₹50 off" coupon every Friday. When a customer applied it, the UIKit code updated the total label, re-enabled the Pay button and showed a green banner. But one code path — applying the coupon *while* the card form was validating — updated the label and forgot the button. Customers saw the discounted total next to a disabled Pay button, and tapped it again and again.

Nothing was wrong with any single line. The problem was that the screen had five pieces of state and twelve places that changed them, and every place had to remember to update every view.

The team rewrote the screen in **SwiftUI**. The new code has no "update the button" line at all. It has one description:

* the Pay button is disabled when `isPaying` is true or the form is invalid;
* the total is `amount − discount`;
* the banner is shown when a coupon is applied.

When any of that state changes, SwiftUI re-runs the description and updates only the views whose output changed. The Friday bug can't be written any more, because there is no list of views to forget.

**SwiftUI** is Apple's **declarative** UI framework, introduced in 2019. You describe *what* the UI looks like for a given state; the framework decides *how* to create, update and remove the underlying views. It runs on iOS, iPadOS, macOS, watchOS, tvOS and visionOS.

This chapter is a SwiftUI primer for mobile platform engineers. It explains how SwiftUI really works — view values, identity, state, dependency tracking, layout — because those internals decide whether a SwiftUI screen is correct and fast. Every idea is compared with Jetpack Compose, Flutter, Android Views, UIKit and React Native, so you can carry your intuition between platforms.

<!-- diagram: diagrams/01-imperative-vs-declarative.mmd -->
```mermaid
flowchart TB
    subgraph I["UIKit · imperative"]
        direction TB
        I1["coupon applied"] --> I2["find label,<br/>button, banner"]
        I2 --> I3["set each property<br/>in the right order"]
        I3 --> I4["risk: one view<br/>not updated"]
    end
    subgraph D["SwiftUI · declarative"]
        direction TB
        D1["coupon applied"] --> D2["change state"]
        D2 --> D3["body re-run<br/>UI = f of state"]
        D3 --> D4["framework updates<br/>only what changed"]
    end
    I4 ~~~ D1
```

> **Note:** This chapter assumes basic Swift (structs, classes, closures, `async`/`await`). The iOS platform itself — app lifecycle, the main run loop, memory limits — is covered in [Volume 4: iOS](../../04-mobile-platform/ios/README.md), and how frames reach the screen is covered in [Rendering](../../04-mobile-platform/rendering/README.md). This chapter links to them instead of repeating them.

### Learning Objectives

After completing this chapter, you will be able to:

* Explain the difference between UIKit's imperative model and SwiftUI's declarative model.
* Describe a `View` as a value-type description, and explain what `body` and `some View` mean.
* Predict when a view keeps or loses its state, using structural and explicit identity.
* Choose between `@State`, `@Binding`, `@Observable`, `@Bindable` and `@Environment`, and recognise the older `ObservableObject` API.
* Explain how SwiftUI decides which `body` to re-run, and why fine-grained observation matters.
* Apply modifiers in the right order and reason about layout with propose → measure → place.
* Build lists, navigation and async loading that are correct, cancellable and fast.
* Embed UIKit in SwiftUI and SwiftUI in UIKit.
* Recognise the common SwiftUI performance pitfalls in a code review.

---

## 2. Why Was SwiftUI Invented?

### The Problem: Keeping Views in Sync with State

UIKit, Apple's UI framework since the first iPhone, is **imperative**. You create view objects (`UILabel`, `UIButton`), keep references to them, and change their properties when something happens:

```swift
import UIKit

final class CheckoutViewController: UIViewController {
    private let totalLabel = UILabel()
    private let payButton = UIButton(type: .system)
    private var amountPaise = 49_900
    private var discountPaise = 0
    private var isPaying = false

    func applyCoupon(discountPaise: Int) {
        self.discountPaise = discountPaise
        totalLabel.text = "₹\((amountPaise - discountPaise) / 100)"
        // Easy to forget: does the button state depend on the discount too?
        payButton.isEnabled = !isPaying
    }

    func startPayment() {
        isPaying = true
        payButton.isEnabled = false
        payButton.setTitle("Paying…", for: .normal)
    }
}
```

What happens internally:

* Each `UILabel` and `UIButton` is a long-lived **reference type** object that owns its own copy of the data it displays.
* The view controller's properties are a second copy of the same truth. Every method must push changes into every view that depends on them.
* With *n* pieces of state and *m* views, the number of "if this changes, update that" paths grows roughly as *n × m*. Each missed path is a stale-UI bug.

### What Earlier Approaches Tried

| Approach | Idea | Why it wasn't enough |
| -------- | ---- | -------------------- |
| Manual updates (MVC) | Update views in each event handler | Every handler must know every dependent view |
| Single `render()` method | Re-apply all state to all views on every change | Correct but wasteful; animations and scroll positions reset |
| KVO / Combine / RxSwift bindings | Bind a view property to an observable value | Works, but lots of glue code, and lifetimes are easy to leak |
| React (2013, web) | Describe the UI as a function of state; diff the result | Proved the declarative idea at scale |

React's idea spread to mobile: React Native (2015), Flutter (2017), SwiftUI (2019) and Jetpack Compose (2021, stable). All four share one rule: **UI = f(state)**.

### SwiftUI's Timeline

| Year | Release | What changed |
| ---- | ------- | ------------ |
| 2019 | SwiftUI 1 (iOS 13) | Declarative views, `@State`, `@Binding`, `ObservableObject` |
| 2020 | iOS 14 | `@StateObject`, `LazyVStack`, `App` protocol (no UIKit app delegate required) |
| 2021 | iOS 15 | `.task`, `AsyncImage`, `.refreshable`, `@FocusState` |
| 2022 | iOS 16 | `NavigationStack` with value-based paths, `Layout` protocol, `ImageRenderer` |
| 2023 | iOS 17 | **Observation** framework: `@Observable`, `@Bindable`; `#Preview` macro |
| 2024+ | iOS 18 and later | More animation, scrolling and container APIs on the same model |

> **Clarification:** SwiftUI didn't replace UIKit. On iOS, SwiftUI views are still drawn through Apple's lower layers, and SwiftUI uses UIKit views internally for some controls. Real apps mix both, as §14 shows.

### Why Mobile Platform Engineers Care

* New Apple APIs (widgets, Live Activities, watchOS, visionOS) are SwiftUI-first or SwiftUI-only.
* SwiftUI's model is the same model as Compose, Flutter and React. Learn it once and you can review UI code on every platform.
* SwiftUI is easy to write and easy to make slow. Platform engineers set the rules — identity, observation, list design — that keep large SwiftUI codebases at 60/120 frames per second.

---

## 3. Problem Statement

> **How can a UI framework keep thousands of views exactly in sync with changing state — without the developer writing update code, and without redoing all the work on every change?**

### EduVerse

EduVerse's lesson screen shows a video, a transcript, a quiz with a countdown timer, and an AI tutor that streams answers token by token. A naïve SwiftUI implementation re-evaluates the whole screen 30 times per second while tokens arrive, the quiz timer resets when the lesson title changes, and the transcript list stutters when a new lesson loads.

### PayFlow

PayFlow's checkout must never show a stale total, must disable Pay while a payment is in flight, must cancel the status-polling request when the user leaves the screen, and must be embeddable as an SDK screen inside merchants' UIKit apps.

### Engineering Challenge

| Application | SwiftUI risk | Consequence |
| ----------- | ------------ | ----------- |
| Messaging App | `ForEach` keyed by array index | Typing state jumps to the wrong row when a message is inserted |
| Video Streaming | Player wrapped without a stable identity | Player is recreated and playback restarts on unrelated updates |
| FinTech App | Pay button state duplicated in two places | Enabled button during an in-flight payment, double charge |
| EdTech App | One big model object read by every view | Every keystroke re-evaluates the whole lesson screen |
| AI Assistant | One state update per streamed token | `body` runs hundreds of times per second, scrolling janks |

Engineers must decide:

* Where does each piece of state live, and who owns it?
* What is each view's identity, and when should its state reset?
* Which views depend on which properties, so only they update?
* What work runs in `body`, and what runs in `.task` or a model?

---

## 4. Internal Working

This section explains the SwiftUI model from the inside: what a view is, how identity and state work, how updates are tracked, and how layout, lists, navigation and async work fit in.

<!-- diagram: diagrams/02-view-to-pixels.mmd -->
```mermaid
flowchart TB
    S["your View structs<br/>cheap values · rebuilt often"] --> G["attribute graph<br/>identity · state storage<br/>dependencies"]
    G --> L["layout<br/>propose · measure · place"]
    L --> R["render tree<br/>CALayers · UIKit/AppKit views<br/>Metal drawing"]
    R --> P["Core Animation<br/>render server → screen"]
    St["@State · @Observable<br/>model changes"] -->|"invalidate"| G
```

| Component | Role | Lifetime |
| --------- | ---- | -------- |
| **View struct** | A cheap description of part of the UI | Created and thrown away on every update |
| **`body`** | Computed property that returns child views | Runs whenever the view's inputs change |
| **Attribute graph** | SwiftUI's internal graph of view identities, state storage and dependencies | Lives while the view's identity lives |
| **State storage** | Memory behind `@State` and observed models | Tied to identity, not to the struct |
| **Layout system** | Sizes and positions views (propose → measure → place) | Runs after `body` updates |
| **Render tree** | Platform layers and views that actually draw | Updated incrementally |

> **Simplified model:** "Attribute graph" is the name Apple engineers have used publicly for SwiftUI's internal dependency graph. Its exact design is private and changes between OS releases. Treat the diagram above as a mental model, not a specification.

### 4.1 A View Is a Value, Not an Object

In SwiftUI a **view** is any type that conforms to the `View` protocol. Almost always it is a `struct` — a **value type** that is copied, not shared.

```swift
import SwiftUI

struct LessonRow: View {
    let title: String
    let minutes: Int

    var body: some View {
        VStack(alignment: .leading) {
            Text(title).font(.headline)
            Text("\(minutes) min")
                .foregroundStyle(.secondary)
        }
    }
}
```

What happens internally:

* `LessonRow` is just two stored properties. Creating one allocates nothing on the heap beyond what `String` itself needs.
* `body` is a **computed property**. It doesn't draw anything; it returns *more* view values (`VStack`, `Text`).
* SwiftUI calls `body` when it needs to know what `LessonRow` contains, then keeps going down until it reaches **primitive views** (`Text`, `Image`, `Color`, shapes), which have no `body` of their own and are rendered by the framework.
* `some View` is an **opaque return type**: the function returns one specific concrete type, but the caller only knows it is "some `View`". The compiler still knows the full type, which lets SwiftUI compare old and new trees cheaply.

> **Clarification:** a `View` value is **not** the thing on screen. It is closer to a blueprint. The thing on screen is owned by SwiftUI and lives much longer than any one blueprint. This is the single most important idea in the chapter.

The `VStack { ... }` syntax works because `body` is implicitly marked with `@ViewBuilder`, a **result builder** that turns a list of statements into one value. `if`/`else` becomes a two-case container, and a list of children becomes a tuple-like container. §5 shows the real types it produces.

### 4.2 Identity: Which View Is Which?

When `body` runs again, SwiftUI gets a brand-new tree of values. It has to decide, for each new value, *"is this the same view as before, updated — or a different view?"* The answer is the view's **identity**.

There are two kinds:

* **Structural identity** — the view's position in the `body`'s structure. The first child of a `VStack` is always "the first child". The `true` branch of an `if` is a different identity from the `false` branch.
* **Explicit identity** — an identifier you give: the `id` of each element in `ForEach`/`List`, or the `.id(_:)` modifier.

<!-- diagram: diagrams/03-identity.mmd -->
```mermaid
flowchart TB
    B["body"] --> C{"if isPaid"}
    C -->|"true"| T["Text Paid<br/>branch 0"]
    C -->|"false"| Im["Image clock<br/>branch 1"]
    B --> F["ForEach<br/>id: payment.id"]
    F --> R1["row pay_1"]
    F --> R2["row pay_2"]
    B --> X[".id lessonID"]
    X --> N["id changes →<br/>new view,<br/>fresh @State"]
```

```swift
import SwiftUI

struct PaymentBadge: View {
    let isPaid: Bool

    var body: some View {
        if isPaid {
            Text("Paid")                   // identity: "true branch"
        } else {
            Image(systemName: "clock")     // identity: "false branch"
        }
    }
}

struct PaymentBadgeStable: View {
    let isPaid: Bool

    var body: some View {
        // One identity; only the value of a modifier changes.
        Image(systemName: isPaid ? "checkmark.circle" : "clock")
            .foregroundStyle(isPaid ? .green : .orange)
    }
}
```

What happens internally:

* In `PaymentBadge`, flipping `isPaid` destroys the `Text` and creates an `Image`. Any state inside the old branch is lost, and a transition (fade, by default) is used.
* In `PaymentBadgeStable`, the view keeps its identity. SwiftUI only updates the symbol name and colour, and an animation can **interpolate** between them.

> **Rule:** prefer one view with changing inputs over `if`/`else` that swaps views — unless you *want* a fresh view and fresh state.

### 4.3 Lifetime: The Struct Dies, the Identity Lives

Because view structs are recreated on every update, they can't hold state themselves. A view's **lifetime** is the lifetime of its *identity*: from the moment SwiftUI first sees that identity until it disappears from the tree.

<!-- diagram: diagrams/04-lifetime.mmd -->
```mermaid
flowchart TB
    A["identity appears<br/>onAppear · .task starts<br/>@State allocated"] --> U1["parent update<br/>new struct value"]
    U1 --> U2["parent update<br/>new struct value"]
    U2 --> U3["parent update<br/>new struct value"]
    U3 --> E["identity disappears<br/>onDisappear · .task cancelled<br/>@State freed"]
    K["@State survives<br/>every update in between"] ~~~ U2
```

We ran the following view on macOS inside an `NSHostingView` and changed its inputs from outside:

```swift
import SwiftUI

@Observable final class LessonScreenModel {
    var lessonID = "L1"
    var title = "Fractions"
    var compact = false
}

struct QuizTimer: View {
    let title: String
    @State private var secondsLeft = 60

    var body: some View {
        let _ = print("  QuizTimer.body title=\(title) secondsLeft=\(secondsLeft)")
        Text("\(title): \(secondsLeft)s")
            .onAppear { print("  onAppear"); secondsLeft -= 1 }
            .onDisappear { print("  onDisappear") }
    }
}

struct LessonScreen: View {
    let screen: LessonScreenModel

    var body: some View {
        if screen.compact {
            QuizTimer(title: screen.title).id(screen.lessonID)
        } else {
            VStack { QuizTimer(title: screen.title).id(screen.lessonID) }
        }
    }
}
```

Output (macOS 27 SDK; steps 2–4 change `title`, then `lessonID`, then `compact`):

```text
1. first render
  QuizTimer.body title=Fractions secondsLeft=60
  onAppear
  QuizTimer.body title=Fractions secondsLeft=59
2. same identity, new title
  QuizTimer.body title=Fractions II secondsLeft=59
3. new explicit id
  QuizTimer.body title=Fractions II secondsLeft=60
  onAppear
  QuizTimer.body title=Fractions II secondsLeft=59
  onDisappear
4. other if/else branch
  QuizTimer.body title=Fractions II secondsLeft=60
  onAppear
  QuizTimer.body title=Fractions II secondsLeft=59
  onDisappear
```

What the output proves:

* **Step 2:** a new `QuizTimer` struct was created with a new title, but `secondsLeft` stayed at 59. `@State` belongs to the identity, not the struct.
* **Step 3:** changing `.id(lessonID)` made a *new* identity. The old view disappeared, the new one started again at 60.
* **Step 4:** switching `if`/`else` branches is also a new identity, even though both branches contain a `QuizTimer` with the same id.

> **Note:** the new view's `onAppear` printed before the old view's `onDisappear`. SwiftUI doesn't promise an order between the two, so never write code that depends on it. `let _ = print(...)` inside `body` is a debugging trick only. `Self._printChanges()`, an underscored helper Apple has shown in WWDC talks, prints *why* a body ran; remove both before shipping.

### 4.4 State and Data Flow

SwiftUI gives you **property wrappers** — attributes like `@State` that add behaviour to a stored property — to say who owns each piece of data.

<!-- diagram: diagrams/05-data-flow.mmd -->
```mermaid
flowchart TB
    Q["what is this data?"] --> V{"simple value owned<br/>by this view?"}
    V -->|"yes"| S["@State"]
    V -->|"no"| P{"value owned by<br/>a parent, needs writes?"}
    P -->|"yes"| Bd["@Binding"]
    P -->|"no"| M{"reference model?"}
    M -->|"this view creates it"| SM["@State var model = Model"]
    M -->|"passed in, read only"| L["let model"]
    M -->|"passed in, need $bindings"| Bb["@Bindable"]
    M -->|"shared by many screens"| E["@Environment"]
```

| Wrapper | Who owns the data | Typical use | Since |
| ------- | ----------------- | ----------- | ----- |
| `@State` | This view (storage tied to its identity) | Toggle, text field text, selected tab, a model the view creates | iOS 13 |
| `@Binding` | A parent; this view reads and writes it | A reusable control (stepper, toggle row) | iOS 13 |
| `@Observable` class | Whoever holds the reference | Screen and app models with logic | iOS 17 |
| `@Bindable` | Someone else's `@Observable` object | Get `$model.field` bindings from a passed-in model | iOS 17 |
| `@Environment` | An ancestor view or the system | App-wide services, colour scheme, dismiss action | iOS 13 (object form iOS 17) |
| `ObservableObject` + `@StateObject` / `@ObservedObject` / `@EnvironmentObject` | Older API for reference models | Code that must support iOS 13–16 | iOS 13/14 |

**`@State` and `@Binding`** — local value state and a two-way reference to it:

```swift
import SwiftUI

struct TipPicker: View {
    @Binding var tipPaise: Int          // reads and writes the parent's value

    var body: some View {
        Stepper("Tip: ₹\(tipPaise / 100)", value: $tipPaise, in: 0...50_000, step: 1_000)
    }
}

struct CheckoutSummary: View {
    @State private var tipPaise = 0     // the source of truth lives here
    let amountPaise: Int

    var body: some View {
        VStack {
            TipPicker(tipPaise: $tipPaise)              // $ passes a Binding<Int>
            Text("Total: ₹\((amountPaise + tipPaise) / 100)")
        }
    }
}
```

What happens internally:

* `@State private var tipPaise` asks SwiftUI to allocate storage for an `Int` tied to `CheckoutSummary`'s identity. The struct only holds a handle to it.
* `$tipPaise` is the wrapper's **projected value**: a `Binding<Int>`, which is a pair of get/set closures pointing at that storage.
* When the `Stepper` writes through the binding, SwiftUI marks every view that *read* `tipPaise` as needing a new `body` — here, `CheckoutSummary` (for the total) and `TipPicker` (for its label).
* `@State` should be `private`: it is owned by this view. Passing an initial value from outside only works the *first* time the identity appears.

**`@Observable`, `@Bindable` and `@Environment`** — reference models, the iOS 17+ way:

```swift
import SwiftUI
import Observation

@Observable
final class QuizModel {
    var answer = ""
    var score = 0
    var questionCount = 10
}

struct AnswerField: View {
    @Bindable var quiz: QuizModel        // lets us write $quiz.answer

    var body: some View {
        TextField("Your answer", text: $quiz.answer)
    }
}

struct ScoreLabel: View {
    let quiz: QuizModel                  // plain reference: reading is enough to observe

    var body: some View {
        Text("Score \(quiz.score)/\(quiz.questionCount)")
    }
}

struct QuizScreen: View {
    @State private var quiz = QuizModel()          // this view creates and owns the model
    @Environment(\.dismiss) private var dismiss    // a value provided by the system

    var body: some View {
        VStack {
            ScoreLabel(quiz: quiz)
            AnswerField(quiz: quiz)
            Button("Close") { dismiss() }
        }
    }
}
```

What happens internally:

* The `@Observable` **macro** rewrites each stored property so that its getter records "this property was read" and its setter announces "this property changed". It also makes the class conform to the `Observable` protocol.
* `ScoreLabel` holds a plain `let`. No wrapper is needed: while its `body` runs, SwiftUI records that it read `quiz.score` and `quiz.questionCount`.
* `@State private var quiz = QuizModel()` keeps the *same* model instance for the lifetime of `QuizScreen`'s identity. Without `@State`, a new `QuizModel` would be created every time the parent re-created the struct.
* `@Environment(\.dismiss)` reads a value that an ancestor (here the system's presentation) placed in the **environment**, a key–value store passed down the view tree. You can put your own `@Observable` object in it with `.environment(model)` and read it with `@Environment(Model.self)`.

> **Clarification:** `@State var model = Model()` still evaluates `Model()` each time the struct is initialised; SwiftUI just keeps the first instance and discards the rest. Keep model initialisers cheap, and do loading work in `.task`, not in `init`.

**The older API**, still common in codebases that support iOS 16 and earlier:

```swift
import SwiftUI
import Combine

final class LegacyQuizModel: ObservableObject {
    @Published var answer = ""
    @Published var score = 0
}

struct LegacyQuizScreen: View {
    @StateObject private var quiz = LegacyQuizModel()   // owner: created once per identity

    var body: some View {
        LegacyScoreLabel(quiz: quiz)
    }
}

struct LegacyScoreLabel: View {
    @ObservedObject var quiz: LegacyQuizModel           // non-owner: observes a passed-in model

    var body: some View {
        Text("Score \(quiz.score)")
    }
}
```

The difference that matters: `ObservableObject` publishes **one** `objectWillChange` signal for the whole object. Any view observing it re-runs `body` when *any* `@Published` property changes — even ones it never reads. `@Observable` tracks **individual properties**. §4.5 measures the difference.

### 4.5 How SwiftUI Decides What to Re-Evaluate

SwiftUI doesn't re-run every `body` on every change. It re-runs a view's `body` when one of its **dependencies** changes:

1. **Inputs** — the view's stored properties, compared with the previous struct value.
2. **State it read** — `@State`, `@Binding`, `@Environment` values, and `@Observable` properties read during the last `body` call.

<!-- diagram: diagrams/06-dependency-tracking.mmd -->
```mermaid
flowchart TB
    B1["TotalLabel.body runs"] -->|"reads"| P1["cart.totalPaise"]
    B2["CouponField.body runs"] -->|"reads"| P2["cart.coupon"]
    P1 --> R["registry: property → views"]
    P2 --> R
    W["cart.coupon = SAVE10"] --> R
    R -->|"only reader of coupon"| I["invalidate CouponField"]
    R -.->|"no change"| T["TotalLabel untouched"]
```

The Observation framework exposes the tracking mechanism directly, so we can see it work without SwiftUI:

```swift
import Observation

@Observable
final class CheckoutModel {
    var amountPaise = 49_900
    var couponCode = ""
    var isPaying = false
}

let model = CheckoutModel()

// Pretend this closure is a view's body: it reads only amountPaise.
@MainActor func trackTotalLabel() {
    withObservationTracking {
        print("total label reads amount: \(model.amountPaise)")
    } onChange: {
        print("total label invalidated")
    }
}

trackTotalLabel()
model.couponCode = "SAVE10"     // not read above: nothing happens
model.amountPaise = 44_910      // read above: onChange fires once
model.amountPaise = 40_000      // tracking is one-shot: re-register to hear again
trackTotalLabel()
model.isPaying = true
model.amountPaise = 39_000
```

Output:

```text
total label reads amount: 49900
total label invalidated
total label reads amount: 40000
total label invalidated
```

> **Note:** This runs as a script in the **Swift 6 language mode**, where top-level code is isolated to the main actor, so it can call the `@MainActor` function directly. In the Swift 5 language mode the compiler rejects those calls; there, put the calls inside a `@MainActor` function or a SwiftUI view instead.

What happens internally:

* `withObservationTracking` runs the first closure and records every observable property it reads — here only `amountPaise`.
* Changing `couponCode` or `isPaying` does nothing, because they weren't read.
* The first change to `amountPaise` calls `onChange` once, *before* the new value is stored ("will set"). Tracking then stops; the second write is silent until the closure runs again and re-registers.
* SwiftUI does exactly this around each `body`: run, record reads, invalidate on change, re-run, re-record.

Now the same idea inside real SwiftUI. Two child views read different properties of one cart model:

```swift
import SwiftUI
import Combine

@Observable final class Cart {
    var totalPaise = 49_900
    var coupon = ""
}

struct TotalLabel: View {
    let cart: Cart
    var body: some View {
        let _ = print("  TotalLabel.body")
        Text("₹\(cart.totalPaise / 100)")
    }
}

struct CouponField: View {
    let cart: Cart
    var body: some View {
        let _ = print("  CouponField.body")
        Text(cart.coupon)
    }
}

struct CheckoutScreen: View {
    let cart: Cart
    var body: some View {
        let _ = print("  CheckoutScreen.body")
        VStack { TotalLabel(cart: cart); CouponField(cart: cart) }
    }
}

// The same screen with the older ObservableObject API
final class LegacyCart: ObservableObject {
    @Published var totalPaise = 49_900
    @Published var coupon = ""
}

struct LegacyTotal: View {
    @ObservedObject var cart: LegacyCart
    var body: some View {
        let _ = print("  LegacyTotal.body")
        Text("₹\(cart.totalPaise / 100)")
    }
}

struct LegacyCoupon: View {
    @ObservedObject var cart: LegacyCart
    var body: some View {
        let _ = print("  LegacyCoupon.body")
        Text(cart.coupon)
    }
}

struct LegacyScreen: View {
    let cart: LegacyCart
    var body: some View {
        let _ = print("  LegacyScreen.body")
        VStack { LegacyTotal(cart: cart); LegacyCoupon(cart: cart) }
    }
}
```

We rendered each screen in an `NSHostingView` on macOS, then set `coupon = "SAVE10"`:

```text
@Observable — first render:
  CheckoutScreen.body
  CouponField.body
  TotalLabel.body
@Observable — coupon changed:
  CouponField.body
ObservableObject — first render:
  LegacyScreen.body
  LegacyCoupon.body
  LegacyTotal.body
ObservableObject — coupon changed:
  LegacyTotal.body
  LegacyCoupon.body
```

What the output proves:

* With `@Observable`, only `CouponField` re-ran — the only view that read `coupon`. `CheckoutScreen` didn't re-run because it read no cart property.
* With `ObservableObject`, *both* observing children re-ran, because `objectWillChange` doesn't say which property changed.
* On a screen with 40 views reading one big model, that difference is 1 body versus 40 bodies per keystroke.

> **Note:** the order in which sibling bodies run (`CouponField` before `TotalLabel` above) is an implementation detail. Don't rely on it.

### 4.6 One Update Cycle

Putting it together, here is what happens between a tap and the next frame:

<!-- diagram: diagrams/07-update-cycle.mmd -->
```mermaid
sequenceDiagram
    participant U as User
    participant M as Model
    participant S as SwiftUI
    U->>M: tap: isPaying = true
    M->>S: invalidate readers
    S->>S: re-run PayButton body
    S->>S: diff old vs new
    S->>S: layout · update layers
    S-->>U: next frame
```

1. A gesture or system event runs your action closure on the **main actor** (the main thread).
2. The closure changes state. SwiftUI records the change inside a **transaction**, which also carries animation information.
3. Every view that depended on the changed state is marked **invalid**. Nothing runs yet; multiple changes in the same event are batched.
4. Before the next frame, SwiftUI re-runs `body` for invalid views only, top-down.
5. It compares new child values with old ones by identity. Children whose inputs are equal are skipped; their `body` doesn't run.
6. Layout runs for the parts whose size inputs changed.
7. The render tree is updated and Core Animation commits the frame (see [Rendering](../../04-mobile-platform/rendering/README.md)).

> **Clarification:** step 5 compares view values field by field. For simple fields (numbers, strings, `Equatable` types) this is cheap and reliable. Closures can't be compared, so a view whose input is a freshly created closure usually looks "changed". You can make a view `Equatable` to control this, but measure first.

### 4.7 Modifiers and Their Order

A **modifier** is a method like `.padding()` or `.background(_:)` that returns a *new* view wrapping the old one. Chaining modifiers builds layers from the inside out, so **order matters**.

<!-- diagram: diagrams/08-modifier-order.mmd -->
```mermaid
flowchart TB
    subgraph A["padding then background"]
        A1["Text"] --> A2["padding<br/>bigger box"]
        A2 --> A3["background<br/>fills padded box"]
    end
    subgraph B["background then padding"]
        B1["Text"] --> B2["background<br/>fills text only"]
        B2 --> B3["padding<br/>clear space outside"]
    end
    A ~~~ B
```

```swift
import SwiftUI

struct AmountChip: View {
    var body: some View {
        VStack(spacing: 16) {
            Text("₹499")
                .padding()                 // 1. grow the box by 16 pt on every side
                .background(Color.yellow)  // 2. fill the grown box

            Text("₹499")
                .background(Color.yellow)  // 1. fill only the text's own box
                .padding()                 // 2. add clear space around it
        }
    }
}
```

What happens internally:

* Each call returns a `ModifiedContent<Content, Modifier>` value wrapping the previous view (§5 shows the printed types).
* Layout goes outside-in: the outer modifier proposes a size to the inner one. `background` takes the size of whatever it wraps, so it fills the padded box in the first chip and only the text in the second.
* Rules of thumb: put `.padding` before `.background` for a filled chip; put `.frame` before `.background` to colour the whole frame; put `.onTapGesture` after `.contentShape` and `.padding` so the whole area is tappable.

### 4.8 Layout: Propose, Measure, Place

SwiftUI layout is a negotiation in three steps:

1. **Propose:** the parent offers each child a size (width and height, either of which may be "unspecified").
2. **Measure:** the child picks its own size. A `Text` fits its string; an `Image` uses its natural size unless made `.resizable()`; `Spacer` and `Color` take whatever they are offered.
3. **Place:** the parent positions each child within its own bounds, using alignment.

<!-- diagram: diagrams/09-layout-process.mmd -->
```mermaid
sequenceDiagram
    participant P as Parent HStack
    participant A as Text total
    participant S as Spacer
    P->>A: propose 300 × nil
    A-->>P: I need 80 × 20
    P->>S: propose remaining 220
    S-->>P: I take 220
    P->>A: place at x 0
    P->>S: place at x 80
```

> **Simplified model:** stacks actually propose in a smarter order — they offer space to the least flexible children first, then divide what is left among flexible ones like `Spacer`. The rule "children choose their size; parents can only propose" is the part to remember.

The building blocks:

| Tool | What it does |
| ---- | ------------ |
| `VStack` / `HStack` / `ZStack` | Arrange children vertically, horizontally or on top of each other |
| `Spacer()` | Flexible empty space; pushes siblings apart in a stack |
| `.frame(width:height:)` | Proposes a fixed size to its child and reports that size to its parent |
| `.frame(maxWidth: .infinity)` | Takes all the width offered, then aligns the child inside |
| `.fixedSize()` | Lets a child ignore the proposal and use its ideal size |
| `.layoutPriority(1)` | Gets space before siblings when space is short |
| `GeometryReader` | Reads the proposed size; use sparingly, it takes all offered space |
| `Layout` protocol | Write your own container with the same propose/place steps |

A custom container using the `Layout` protocol (iOS 16+). It gives every child the width of the widest one — useful for a row of equal payment-method buttons:

```swift
import SwiftUI

struct EqualWidthHStack: Layout {
    var spacing: CGFloat = 8

    func sizeThatFits(proposal: ProposedViewSize, subviews: Subviews, cache: inout ()) -> CGSize {
        let sizes = subviews.map { $0.sizeThatFits(.unspecified) }          // measure each child
        let maxWidth = sizes.map(\.width).max() ?? 0
        let maxHeight = sizes.map(\.height).max() ?? 0
        let totalSpacing = spacing * CGFloat(max(subviews.count - 1, 0))
        return CGSize(width: maxWidth * CGFloat(subviews.count) + totalSpacing, height: maxHeight)
    }

    func placeSubviews(in bounds: CGRect, proposal: ProposedViewSize, subviews: Subviews, cache: inout ()) {
        let maxWidth = subviews.map { $0.sizeThatFits(.unspecified).width }.max() ?? 0
        var x = bounds.minX
        for subview in subviews {
            subview.place(at: CGPoint(x: x, y: bounds.midY), anchor: .leading,
                          proposal: ProposedViewSize(width: maxWidth, height: bounds.height))
            x += maxWidth + spacing
        }
    }
}

struct PaymentMethodBar: View {
    var body: some View {
        EqualWidthHStack {
            Button("UPI") {}.buttonStyle(.bordered)
            Button("Card") {}.buttonStyle(.bordered)
            Button("Net banking") {}.buttonStyle(.bordered)
        }
    }
}
```

What happens internally:

* `sizeThatFits` is the **measure** step for the container: it asks each child for its ideal size (`.unspecified` proposal) and reports the total.
* `placeSubviews` is the **place** step: it proposes the shared width to each child and positions it.
* A `Layout` is a value type too, and it is used with the same `{ ... }` builder syntax as `HStack`.

### 4.9 Lists and Lazy Containers

`VStack` creates every child immediately. For long or unbounded content, use a **lazy** container, which creates rows only when they are about to appear on screen.

<!-- diagram: diagrams/10-lazy-containers.mmd -->
```mermaid
flowchart TB
    D["10,000 transactions"] --> V["VStack in ScrollView<br/>creates all 10,000 rows"]
    D --> L["List / LazyVStack<br/>creates visible rows + buffer"]
    V --> V2["slow first frame<br/>high memory"]
    L --> L2["fast first frame<br/>rows made on scroll"]
    L2 --> K["needs stable ids<br/>to reuse state correctly"]
```

```swift
import SwiftUI

struct Transaction: Identifiable, Hashable {
    let id: String              // stable server id, e.g. "txn_8f2a"
    let merchant: String
    let amountPaise: Int
}

struct TransactionList: View {
    let transactions: [Transaction]

    var body: some View {
        List(transactions) { txn in            // Identifiable → uses txn.id
            HStack {
                Text(txn.merchant)
                Spacer()
                Text("₹\(txn.amountPaise / 100)").monospacedDigit()
            }
        }
    }
}

struct TransactionFeed: View {
    let transactions: [Transaction]

    var body: some View {
        ScrollView {
            LazyVStack(alignment: .leading) {
                ForEach(transactions) { txn in
                    Text(txn.merchant).padding(.vertical, 4)
                }
            }
        }
    }
}
```

What happens internally:

* `List` is backed by a platform list (a collection view on iOS) and reuses cells. `LazyVStack` builds row views on demand as you scroll; rows it has created may be kept.
* `ForEach` needs a stable **id** per element. It diffs the old and new id lists to find inserts, deletes and moves, and keeps each row's state with its id.
* Using the array index as the id (`ForEach(0..<items.count, id: \.self)`) breaks this: insert at the top and every row's identity shifts by one, so state, animations and focus move to the wrong rows.
* Never generate ids in the view (`id: UUID()`): every update creates new ids, so every row is destroyed and rebuilt.

### 4.10 Navigation with Value-Based Paths

`NavigationStack` (iOS 16+) shows a root view and a stack of pushed screens. With a **path**, the stack is just an array of values: append to push, remove to pop.

<!-- diagram: diagrams/11-navigation-path.mmd -->
```mermaid
flowchart TB
    P["path: [Route]"] --> R["root: course list"]
    P --> A["append .lesson L7<br/>push lesson screen"]
    A --> B["append .quiz Q3<br/>push quiz screen"]
    B --> C["removeLast<br/>pop to lesson"]
    C --> D["path = []<br/>pop to root"]
    DL["deep link /quiz/Q3"] -->|"set path directly"| B
```

```swift
import SwiftUI

enum Route: Hashable {
    case lesson(id: String)
    case quiz(id: String)
}

@Observable
final class Router {
    var path: [Route] = []

    func open(_ url: URL) {                 // eduverse://quiz/Q3
        guard url.host() == "quiz" else { return }
        path = [.lesson(id: "L7"), .quiz(id: url.lastPathComponent)]
    }
}

struct CourseRoot: View {
    @State private var router = Router()

    var body: some View {
        NavigationStack(path: $router.path) {
            List {
                Button("Lesson 7 · Fractions") { router.path.append(.lesson(id: "L7")) }
            }
            .navigationTitle("Maths")
            .navigationDestination(for: Route.self) { route in
                switch route {
                case .lesson(let id):
                    Button("Start quiz") { router.path.append(.quiz(id: "Q3-\(id)")) }
                        .navigationTitle("Lesson \(id)")
                case .quiz(let id):
                    Button("Finish") { router.path.removeAll() }   // pop to root
                        .navigationTitle("Quiz \(id)")
                }
            }
        }
        .onOpenURL { router.open($0) }
    }
}
```

What happens internally:

* `$router.path` is a binding: `NavigationStack` reads it to decide which screens exist and writes to it when the user swipes back.
* `.navigationDestination(for:)` maps each value type to a screen. The values are data, so a deep link or a saved session restores navigation by setting the array.
* Because `Route` is `Hashable`, each pushed value gives that screen its identity in the stack.

> **Note:** for paths with mixed types, or to save navigation with `Codable`, use the type-erased `NavigationPath` instead of an array.

### 4.11 Async Work: `.task`, Cancellation and `@MainActor`

The `.task` modifier starts an `async` operation when a view appears and **cancels it automatically** when the view disappears. `.task(id:)` also cancels and restarts it when the id changes.

<!-- diagram: diagrams/12-task-lifecycle.mmd -->
```mermaid
flowchart TB
    A["view appears"] --> S["task starts<br/>on the main actor"]
    S --> W["await network"]
    W -->|"returns"| U["update @State"]
    W -->|"id changed"| C1["cancel · restart<br/>with new id"]
    W -->|"view removed"| C2["cancel<br/>CancellationError"]
    C1 --> S
```

```swift
import SwiftUI

struct LessonDetail: View {
    let lessonID: String
    @State private var status = "loading"

    var body: some View {
        Text(status)
            .task(id: lessonID) {
                print("  task started for \(lessonID)")
                do {
                    try await Task.sleep(for: .seconds(5))   // pretend network call
                    status = "loaded \(lessonID)"
                } catch {
                    print("  task for \(lessonID) cancelled: \(error is CancellationError)")
                }
            }
    }
}
```

Output, after rendering on macOS, then changing `lessonID` from `L1` to `L2`, then removing the view (each step well before the 5-second sleep ends):

```text
1. appear
  task started for L1
2. id changes
  task started for L2
  task for L1 cancelled: true
3. view removed
  task for L2 cancelled: true
```

What happens internally:

* SwiftUI creates a Swift **`Task`** tied to the view's identity. `View` is isolated to the **main actor**, so the closure runs on the main thread and can update `@State` directly. Awaiting a network call doesn't block the main thread; the task is suspended.
* Changing the id cancels the old task and starts a new one, so a slow response for lesson L1 can't overwrite lesson L2's screen.
* Cancellation is **cooperative**: `Task.sleep` and `URLSession` throw `CancellationError` when cancelled, but your own loops must check `Task.isCancelled` or call `try Task.checkCancellation()`.

Models that update UI state should be `@MainActor`, so the compiler checks that every write to them happens on the main thread:

```swift
import SwiftUI

struct Lesson: Decodable, Sendable {
    let id: String
    let title: String
}

@MainActor
@Observable
final class LessonLoader {
    private(set) var lesson: Lesson?
    private(set) var errorMessage: String?

    func load(id: String) async {
        do {
            let url = URL(string: "https://api.eduverse.example/lessons/\(id)")!
            let (data, _) = try await URLSession.shared.data(from: url)   // suspends, main thread free
            lesson = try JSONDecoder().decode(Lesson.self, from: data)    // back on the main actor
        } catch is CancellationError {
            // The view went away: do nothing.
        } catch {
            errorMessage = error.localizedDescription
        }
    }
}

struct LessonScreenView: View {
    let id: String
    @State private var loader = LessonLoader()

    var body: some View {
        Group {
            if let lesson = loader.lesson {
                Text(lesson.title)
            } else if let message = loader.errorMessage {
                Text(message)
            } else {
                ProgressView()
            }
        }
        .task(id: id) { await loader.load(id: id) }
    }
}
```

> **Note:** the `URL(string:)!` force-unwrap is acceptable here only because the string is a compile-time constant shape; in production, build URLs with `URLComponents`. Concurrency rules in depth — actors, `Sendable`, isolation — belong to the Swift language and to [Concurrency Basics](../../01-computer-science-foundations/07-concurrency-basics/README.md).

### 4.12 Animations and Transitions

Because the UI is a function of state, an **animation** is just "move from the old output to the new output smoothly". You wrap a state change in `withAnimation`, or attach `.animation(_:value:)` to a view.

```swift
import SwiftUI

struct PaySuccessBanner: View {
    @State private var showReceipt = false
    @State private var scaled = false

    var body: some View {
        VStack(spacing: 12) {
            Image(systemName: "checkmark.circle.fill")
                .font(.largeTitle)
                .scaleEffect(scaled ? 1.2 : 1.0)
                .animation(.spring(duration: 0.3), value: scaled)   // animate when scaled changes

            Button("Show receipt") {
                withAnimation(.easeInOut) { showReceipt.toggle() }  // animate this transaction
                scaled.toggle()
            }

            if showReceipt {
                Text("Paid ₹499 to EduVerse")
                    .transition(.move(edge: .bottom).combined(with: .opacity))
            }
        }
    }
}
```

What happens internally:

* An **animation** interpolates properties of a view that keeps its identity (`scaleEffect` from 1.0 to 1.2).
* A **transition** describes how a view *enters or leaves* — which only happens when identity is created or destroyed (the `if showReceipt` branch).
* `.animation(_:value:)` animates only when `value` changes, which avoids accidentally animating unrelated updates. The old `.animation(_:)` without `value` is deprecated for that reason.

### 4.13 UIKit Interop

Most production iOS apps are part UIKit, part SwiftUI. Interop works in both directions.

<!-- diagram: diagrams/13-uikit-interop.mmd -->
```mermaid
flowchart TB
    subgraph S1["UIKit inside SwiftUI"]
        A1["SwiftUI body"] --> A2["UIViewRepresentable<br/>makeUIView · updateUIView"]
        A2 --> A3["Coordinator<br/>delegate callbacks"]
    end
    subgraph S2["SwiftUI inside UIKit"]
        B1["UIViewController"] --> B2["UIHostingController<br/>rootView: CheckoutView"]
        B2 --> B3["SwiftUI graph"]
    end
    S1 ~~~ S2
```

**UIKit inside SwiftUI** with `UIViewRepresentable`:

```swift
import SwiftUI
import UIKit

/// Wraps a UIKit text field that only accepts digits, for card number entry.
struct CardNumberField: UIViewRepresentable {
    @Binding var digits: String

    func makeUIView(context: Context) -> UITextField {
        let field = UITextField()
        field.keyboardType = .numberPad
        field.textContentType = .creditCardNumber
        field.delegate = context.coordinator
        return field                                    // created once per identity
    }

    func updateUIView(_ field: UITextField, context: Context) {
        if field.text != digits { field.text = digits } // called on every SwiftUI update
    }

    func makeCoordinator() -> Coordinator { Coordinator(digits: $digits) }

    final class Coordinator: NSObject, UITextFieldDelegate {
        var digits: Binding<String>
        init(digits: Binding<String>) { self.digits = digits }

        func textField(_ textField: UITextField, shouldChangeCharactersIn range: NSRange,
                       replacementString string: String) -> Bool {
            guard string.allSatisfy(\.isNumber),
                  let current = textField.text,
                  let swiftRange = Range(range, in: current) else { return false }
            let updated = current.replacingCharacters(in: swiftRange, with: string)
            guard updated.count <= 19 else { return false }
            digits.wrappedValue = updated
            return true
        }
    }
}
```

What happens internally:

* `makeUIView` runs once when the identity appears; SwiftUI keeps the `UITextField` alive as long as that identity lives.
* `updateUIView` runs whenever the representable's inputs change. It must be cheap and **idempotent** (safe to run many times), so it compares before writing.
* The **coordinator** is a long-lived object for delegate callbacks. It holds a `Binding`, not the struct, because the struct is recreated on every update.

**SwiftUI inside UIKit** with `UIHostingController`:

```swift
import SwiftUI
import UIKit

struct ReceiptView: View {
    let amountPaise: Int
    var body: some View { Text("Paid ₹\(amountPaise / 100)").padding() }
}

final class MerchantOrderViewController: UIViewController {
    override func viewDidLoad() {
        super.viewDidLoad()
        let host = UIHostingController(rootView: ReceiptView(amountPaise: 49_900))
        host.sizingOptions = .intrinsicContentSize        // report SwiftUI's size to Auto Layout
        addChild(host)                                    // view controller containment
        view.addSubview(host.view)
        host.view.translatesAutoresizingMaskIntoConstraints = false
        NSLayoutConstraint.activate([
            host.view.leadingAnchor.constraint(equalTo: view.leadingAnchor),
            host.view.trailingAnchor.constraint(equalTo: view.trailingAnchor),
            host.view.topAnchor.constraint(equalTo: view.safeAreaLayoutGuide.topAnchor),
        ])
        host.didMove(toParent: self)
    }
}
```

What happens internally:

* `UIHostingController` is a real `UIViewController` that owns a SwiftUI graph. Its `view` can be placed with Auto Layout like any other view.
* The `addChild` / `didMove(toParent:)` calls forward lifecycle and trait changes (dark mode, size class) to SwiftUI.
* To change what's shown later, assign `host.rootView = ReceiptView(...)`, or better, pass an `@Observable` model the SwiftUI view reads.

### 4.14 Previews and Testing

The `#Preview` macro (iOS 17+) renders a view live in Xcode's canvas:

```swift
import SwiftUI

struct OrderStatusView: View {
    enum Status { case paying, paid, failed(String) }
    let status: Status

    var body: some View {
        switch status {
        case .paying: ProgressView("Paying…")
        case .paid: Label("Paid", systemImage: "checkmark.circle")
        case .failed(let reason): Label(reason, systemImage: "xmark.octagon")
        }
    }
}

#Preview("Paying") { OrderStatusView(status: .paying) }
#Preview("Failed") { OrderStatusView(status: .failed("Bank declined")) }
#Preview("Dark") {
    OrderStatusView(status: .paid).preferredColorScheme(.dark)
}
```

How to test SwiftUI code:

* **Previews** catch visual regressions while you type. Write one per important state; they double as documentation.
* **Unit tests** test models, not views: put logic in `@Observable` classes and plain functions, and test them with XCTest or Swift Testing. Views that are thin functions of state need little testing.
* **UI tests** (XCUITest) drive the real app through accessibility identifiers (`.accessibilityIdentifier("pay-button")`).
* **Snapshot tests** render views to images (for example with `ImageRenderer` or a snapshot library) and compare them with stored references.

---

## 5. View Representation

A SwiftUI view tree is represented as **nested generic value types**. Because `body` returns `some View`, the compiler knows the full concrete type. Printing `type(of:)` reveals it:

```swift
import SwiftUI

struct LessonRow: View {
    let title: String
    let minutes: Int

    var body: some View {
        VStack(alignment: .leading) {
            Text(title).font(.headline)
            Text("\(minutes) min")
        }
    }
}

struct Badge: View {
    let isPaid: Bool
    var body: some View {
        if isPaid {
            Text("Paid")
        } else {
            Image(systemName: "clock")
        }
    }
}

let row = LessonRow(title: "Fractions", minutes: 12)
print(MemoryLayout<LessonRow>.size)
print(type(of: row.body))
print(type(of: Badge(isPaid: true).body))
let a = Text("₹499").padding().background(Color.yellow)
let b = Text("₹499").background(Color.yellow).padding()
print(type(of: a))
print(type(of: b))
print(type(of: AnyView(row)))
```

Output (macOS 27 SDK, 64-bit):

```text
24
VStack<TupleContent<Pack{Text, Text}>>
_ConditionalContent<Text, Image>
ModifiedContent<ModifiedContent<Text, _PaddingLayout>, _BackgroundStyleModifier<Color>>
ModifiedContent<ModifiedContent<Text, _BackgroundStyleModifier<Color>>, _PaddingLayout>
AnyView
```

What this shows:

* **24 bytes.** `LessonRow` is a `String` (16 bytes) plus an `Int` (8 bytes). A view is as small as its stored properties; creating thousands of them per second is cheap.
* **The structure is in the type.** The `VStack` with two `Text`s, the `if`/`else` as `_ConditionalContent<Text, Image>`, and each modifier as a `ModifiedContent` layer. This is how SwiftUI knows structural identity without comparing anything at runtime: position in the type *is* the identity.
* **Order is in the type.** The two chips from §4.7 have different types, nested in opposite order.
* **`AnyView` erases all of it.** SwiftUI can no longer see the structure statically and must compare at runtime, and a change of the wrapped type replaces the whole subtree.

> **Real hardware caveat:** the underscore-prefixed names (`_PaddingLayout`, `_ConditionalContent`) are private implementation details and change between SDKs. Older SDKs printed the two-`Text` stack as `VStack<TupleView<(Text, Text)>>`; this SDK prints `TupleContent<Pack{…}>`. Never write code that depends on these names.

### Where the Real Data Lives

| Data | Where it lives | Lifetime |
| ---- | -------------- | -------- |
| View struct fields | Wherever the struct is (stack, or inside the parent's value) | One update |
| `@State` storage | Heap, inside SwiftUI's graph, keyed by identity | Identity lifetime |
| `@Observable` model | Heap (it's a class); reference-counted by ARC | As long as someone holds a strong reference |
| Environment values | Propagated down the graph | While the providing ancestor exists |
| Platform views / layers | `UIView`s and `CALayer`s owned by SwiftUI | Identity lifetime (some are reused) |

### Runtime Caveats

* **ARC still applies to models.** An `@Observable` class that captures `self` strongly in a stored closure or a long-running `Task` forms a **retain cycle**: neither is freed. Use `[weak self]` in stored closures and cancel tasks when the owner goes away.
* **Views are value types, so `[weak self]` in a view is meaningless.** A view's closures capture a *copy* of the struct; there is nothing to leak.
* **`body` must be pure.** It can run many times, at times you don't control. Side effects (network calls, analytics, mutating state) in `body` cause loops and duplicated work. Use `.task`, `.onAppear`, `.onChange` or action closures instead.

---

## 6. Step-by-Step Execution

Let's follow one tap through a PayFlow checkout screen.

```swift
import SwiftUI

@MainActor
@Observable
final class PayModel {
    var amountPaise = 49_900
    var isPaying = false

    func pay() async {
        isPaying = true
        defer { isPaying = false }
        try? await Task.sleep(for: .seconds(2))   // stand-in for the payment API
    }
}

struct PayButton: View {
    let model: PayModel
    var body: some View {
        Button(model.isPaying ? "Paying…" : "Pay ₹\(model.amountPaise / 100)") {
            Task { await model.pay() }
        }
        .disabled(model.isPaying)
    }
}

struct AmountHeader: View {
    let model: PayModel
    var body: some View { Text("₹\(model.amountPaise / 100)").font(.largeTitle) }
}

struct PayScreen: View {
    @State private var model = PayModel()
    var body: some View {
        VStack(spacing: 24) {
            AmountHeader(model: model)
            PayButton(model: model)
        }
    }
}
```

**Step 1: First render.**
SwiftUI creates `PayScreen`, allocates `@State` storage, and calls `PayModel()` once. It runs `PayScreen.body`, which creates `AmountHeader` and `PayButton` values.

**Step 2: Dependencies are recorded.**
`AmountHeader.body` reads `amountPaise`. `PayButton.body` reads `isPaying` and `amountPaise`. `PayScreen.body` reads no model property. SwiftUI stores these dependencies.

**Step 3: Layout and first frame.**
The `VStack` proposes sizes, each `Text`/`Button` measures itself, the stack places them, and the frame is committed.

**Step 4: The user taps Pay.**
The button's action runs on the main actor and starts a `Task` that calls `model.pay()`. Inside, `isPaying = true` runs synchronously before the first `await`.

**Step 5: Invalidation.**
The setter for `isPaying` notifies observers. Only `PayButton` read it, so only `PayButton` is marked invalid. `AmountHeader` and `PayScreen` are untouched.

**Step 6: Re-evaluation.**
Before the next frame, SwiftUI runs `PayButton.body` again. The new value has the title `"Paying…"` and `.disabled(true)`.

**Step 7: Diff and render.**
The button keeps its identity (same position, same type). SwiftUI updates its label text and disabled state in place and commits one frame. A second tap now does nothing, so the payment can't be sent twice.

**Step 8: The await finishes.**
After two seconds, `defer` sets `isPaying = false` on the main actor. Steps 5–7 repeat: only `PayButton` re-runs, and the button is enabled again.

> **Note:** in a real checkout, "disabled while paying" is only the UI half of double-payment protection. The server still needs an **idempotency key** per payment attempt (§16 and [Idempotency](../../05-fintech/idempotency/README.md)).

---

## 7. Performance of Updates

Big-O isn't usually discussed for UI frameworks, but the cost of a SwiftUI update has a clear shape: **work grows with the number of views whose dependencies changed, plus the size of what they return.**

| Operation | Cost | Why |
| --------- | ---: | --- |
| Create a view struct | O(1) | A few stored properties, usually on the stack |
| Re-run one `body` | O(size of its output) | Builds that many child values |
| Change one `@Observable` property | O(readers of that property) | Only views that read it are invalidated |
| Change one `@Published` property | O(observers of the whole object) | `objectWillChange` invalidates every observer |
| Diff a `ForEach` of n elements | O(n) | Compares old and new id lists (hash-based) |
| First render of `VStack` with n rows | O(n) | Every row is created and laid out |
| First render of `List`/`LazyVStack` with n rows | O(visible rows) | Rows are created on demand |
| Swap an `AnyView`'s wrapped type | O(subtree size) | Whole subtree destroyed and rebuilt |

**Best case:** a property read by one small leaf view changes; one `body` runs, one layer updates.

**Worst case:** a property read at the root of the screen changes (or the root observes an `ObservableObject` that changes often). The root `body` runs, every child gets new inputs, and every child whose inputs aren't equal re-runs too — potentially the whole screen, every frame.

The frame budget is the limit: about 16.7 ms per frame at 60 Hz and about 8.3 ms at 120 Hz (ProMotion), shared between your `body` code, SwiftUI's diffing and layout, and rendering. See [Rendering](../../04-mobile-platform/rendering/README.md) for where the rest of that time goes.

### Common Performance Pitfalls

| Pitfall | Why it's slow | Fix |
| ------- | ------------- | --- |
| Unstable identity (`id: UUID()`, index ids, `.id(Date())`) | Views and their state are destroyed and rebuilt | Use stable model ids |
| Heavy work in `body` (sorting, formatting, decoding) | Runs on every re-evaluation | Precompute in the model; cache formatters |
| Over-broad observation (root reads everything, or `ObservableObject`) | Many bodies re-run per change | Read state as low in the tree as possible; use `@Observable`; split views |
| `AnyView` everywhere | Loses static structure; type swaps rebuild subtrees | `@ViewBuilder`, `some View`, `Group`, enums with `switch` |
| Big `VStack` in a `ScrollView` | Builds every row up front | `List` or `LazyVStack` |
| `GeometryReader` in every row | Extra layout passes and full-width rows | Use `Layout`, `containerRelativeFrame` or measure once |
| One state update per streamed item | `body` runs hundreds of times a second | Batch updates (§18) |

---

## 8. Memory and Lifetimes

SwiftUI's memory model has two halves.

**View values are cheap and short-lived.** They are value types, usually small, and discarded after each update. You don't manage their memory.

**Identity-backed storage is long-lived.** `@State` storage, platform views, `.task` tasks and the dependency graph stay alive while the identity exists. That is where memory problems come from:

| Problem | Cause | Fix |
| ------- | ----- | --- |
| Model never freed | `@Observable` model captures `self` in a stored closure or in a `Task` it stores | `[weak self]`; cancel stored tasks in a `stop()` method |
| State kept for off-screen rows | Lazy containers may keep rows they've created | Keep row state small; put large data (images) in a cache with limits |
| Duplicate models | Model created in `init` or as a plain `let` default, re-created on every parent update | `@State private var model = Model()` for owned models |
| Work continues after leaving a screen | Unstructured `Task { }` in `onAppear` | Use `.task`, which is cancelled with the view |
| Images held at full resolution | Decoded images are large (width × height × 4 bytes) | Downsample before display |

Tools for finding these:

* **Xcode Memory Graph Debugger** — shows which objects are alive and the reference that keeps them alive.
* **Instruments → Allocations / Leaks** — tracks growth when you open and close a screen repeatedly.
* **Instruments → SwiftUI template** — shows how often each view's `body` runs and how long it takes.

iOS memory limits and jetsam are covered in [Volume 4: iOS](../../04-mobile-platform/ios/README.md).

---

## 9. Advantages and Risks

| Advantages | Risks |
| ---------- | ----- |
| UI can't drift from state: one description per screen | Easy to write views that are slow without noticing |
| Far less code than UIKit for the same screen | Identity rules are invisible until state resets unexpectedly |
| Animations come almost for free from state changes | Some UIKit features still need interop |
| Previews give instant feedback | API availability depends on the user's iOS version |
| Same model as Compose, Flutter and React | Debugging happens through SwiftUI's private internals |
| Fine-grained observation scales to large screens (iOS 17+) | Mixed old (`ObservableObject`) and new (`@Observable`) code confuses teams |

### Interview Pitfalls Checklist

* Saying a `View` *is* the thing on screen. It is a description; SwiftUI owns the real thing.
* Thinking `@State` lives in the struct. It lives in SwiftUI's storage, keyed by identity.
* Passing a changing value into `@State`'s initial value and expecting it to update.
* Using array indices or `UUID()` as `ForEach` ids.
* Doing network calls or mutating state in `body`.
* Using `@ObservedObject` for a model the view creates (it gets re-created; use `@StateObject`, or `@State` with `@Observable`).
* Forgetting that `.task` cancels on disappear — and that your own loops must check for cancellation.
* Reaching for `AnyView` to "fix" a type error instead of `@ViewBuilder` or `Group`.

---

## Part II — Platform Examples

Sections 10–15 compare SwiftUI with the other UI toolkits in this book. Sections 16–18 build production-style screens in SwiftUI.

---

## 10. SwiftUI vs Jetpack Compose (Kotlin)

Jetpack Compose is Android's declarative toolkit, and it is SwiftUI's closest relative. Both describe UI as functions of state, both track which state each piece of UI read, and both skip work whose inputs didn't change.

| Idea | SwiftUI | Jetpack Compose |
| ---- | ------- | --------------- |
| Unit of UI | `struct` conforming to `View`, with `body` | `@Composable` function |
| Re-running UI code | `body` re-evaluation | **Recomposition** |
| Local state | `@State private var x = 0` | `var x by remember { mutableStateOf(0) }` |
| Child writes parent's state | `@Binding` | State hoisting: `value` + `onValueChange` lambda |
| Observable model | `@Observable` class | `mutableStateOf` properties in a class, or `StateFlow` + `collectAsStateWithLifecycle()` |
| Survives the screen being recreated | `@State` (identity lifetime) | `rememberSaveable` / `ViewModel` (survive configuration changes) |
| Pass down implicitly | `@Environment` | `CompositionLocal` |
| Explicit identity | `.id(x)`, `ForEach` ids | `key(x) { }`, `items(key = { it.id })` |
| Async tied to UI | `.task(id:)` | `LaunchedEffect(key)` |
| Modifiers | Methods that wrap, order matters | `Modifier` chain, order matters |
| Lazy list | `List`, `LazyVStack` | `LazyColumn` |

The same tip picker in Compose:

```kotlin
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.material3.Button
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue

/** Stateless: receives the value and reports changes, like a SwiftUI view with @Binding. */
@Composable
fun TipPicker(tipPaise: Int, onTipChange: (Int) -> Unit) {
    Row {
        Text("Tip: ₹${tipPaise / 100}")
        Button(onClick = { onTipChange(tipPaise + 1_000) }) { Text("+ ₹10") }
    }
}

/** Owns the state, like a SwiftUI view with @State. */
@Composable
fun CheckoutSummary(amountPaise: Int) {
    var tipPaise by remember { mutableIntStateOf(0) }
    Column {
        TipPicker(tipPaise = tipPaise, onTipChange = { tipPaise = it })
        Text("Total: ₹${(amountPaise + tipPaise) / 100}")
    }
}
```

What happens internally, compared with SwiftUI:

* `remember` stores the state object in the **slot table** at this call's position in the composition — Compose's version of structural identity. SwiftUI stores `@State` in its graph at the view's identity.
* Reading `tipPaise` during composition records a dependency, just like reading an `@Observable` property in `body`. Writing it schedules recomposition of the scopes that read it.
* Compose has no `@Binding` type. It prefers **state hoisting**: pass the value down and a lambda up. SwiftUI's `Binding` is the same two things packaged as one value.
* Compose's compiler plugin decides which composables can be **skipped** by checking whether their parameters are *stable* and unchanged. SwiftUI compares view struct fields. In both, passing unstable or ever-changing inputs (new lambdas, mutable collections) defeats skipping.

> **Clarification:** on Android, `remember` state is lost when the Activity is recreated (rotation, dark-mode switch) unless you use `rememberSaveable` or a `ViewModel`. iOS doesn't recreate the view hierarchy on rotation, so SwiftUI's `@State` simply survives. For process death, SwiftUI has `@SceneStorage`.

---

## 11. SwiftUI vs Flutter (Dart)

Flutter's widgets are the closest match to SwiftUI's view structs: **immutable configuration objects** rebuilt often, while long-lived **Elements** and **State** objects hold identity and state.

| Idea | SwiftUI | Flutter |
| ---- | ------- | ------- |
| Description object | `View` struct (value type) | `Widget` (immutable class, heap-allocated) |
| Long-lived identity holder | Attribute graph node | `Element` |
| Re-running UI code | `body` | `build(BuildContext)` |
| Local state | `@State` | `State<T>` object + `setState` |
| Shared model | `@Observable` | `ChangeNotifier` / Riverpod / Bloc |
| Implicit pass-down | `@Environment` | `InheritedWidget` / `Provider` |
| Explicit identity | `.id(x)`, `ForEach` ids | `Key` (`ValueKey`, `ObjectKey`) |
| Dependency tracking | Automatic per property read | Coarse: `setState` rebuilds the whole `State`'s subtree; `context.watch`/`select` narrows it |

```dart
import 'package:flutter/material.dart';

class CheckoutSummary extends StatefulWidget {
  const CheckoutSummary({super.key, required this.amountPaise});
  final int amountPaise;

  @override
  State<CheckoutSummary> createState() => _CheckoutSummaryState();
}

class _CheckoutSummaryState extends State<CheckoutSummary> {
  int _tipPaise = 0; // like @State: lives in the State object, not the widget

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        Row(
          children: [
            Text('Tip: ₹${_tipPaise ~/ 100}'),
            ElevatedButton(
              onPressed: () => setState(() => _tipPaise += 1000),
              child: const Text('+ ₹10'),
            ),
          ],
        ),
        Text('Total: ₹${(widget.amountPaise + _tipPaise) ~/ 100}'),
      ],
    );
  }
}
```

What happens internally, compared with SwiftUI:

* The `StatefulWidget` is rebuilt by its parent like a SwiftUI struct; the `State` object survives because Flutter's `Element` keeps it, matched by widget type and position (or `Key`). That is SwiftUI's identity rule in different words.
* `setState` marks the whole `State` dirty, so `build` re-runs for everything below it. SwiftUI's `@Observable` tracking is finer: only views that read the changed property re-run. Flutter apps get similar precision by splitting widgets and using `const` constructors, `ValueListenableBuilder`, or `context.select`.
* `const Text('+ ₹10')` is a compile-time constant; Flutter can skip rebuilding it entirely. The SwiftUI equivalent is a view with no changing inputs, which SwiftUI skips by comparison.

---

## 12. SwiftUI vs Android Views

Classic Android Views (XML layouts, `TextView`, `RecyclerView`) are imperative, like UIKit. The PayFlow Friday bug from §1 is just as easy to write in them:

```kotlin
import android.app.Activity
import android.os.Bundle
import android.widget.Button
import android.widget.LinearLayout
import android.widget.TextView

/** Imperative checkout: every handler must remember every dependent view. */
class CheckoutActivity : Activity() {
    private lateinit var totalText: TextView
    private lateinit var payButton: Button
    private var amountPaise = 49_900
    private var discountPaise = 0
    private var isPaying = false

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        totalText = TextView(this)
        payButton = Button(this).apply { setOnClickListener { startPayment() } }
        setContentView(LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            addView(totalText)
            addView(payButton)
        })
        render()
    }

    fun applyCoupon(discount: Int) {
        discountPaise = discount
        render()
    }

    private fun startPayment() {
        isPaying = true
        render()
    }

    /** One render() that re-applies all state is the hand-made version of a declarative body. */
    private fun render() {
        totalText.text = "₹${(amountPaise - discountPaise) / 100}"
        payButton.isEnabled = !isPaying
        payButton.text = if (isPaying) "Paying…" else "Pay"
    }
}
```

What this shows:

* The `render()` method fixes the stale-UI bug by re-applying *all* state every time — the "single render method" from §2. It works for a small screen but re-sets every property on every change, and it can't animate between states or skip unchanged views.
* SwiftUI (and Compose) are that `render()` idea done properly: the framework diffs the output, skips unchanged views and animates changes.
* Android's `RecyclerView` + `DiffUtil` with stable item ids is the imperative ancestor of `ForEach` with ids: both compare old and new lists by identity to compute inserts, deletes and moves.

> **Note:** a `TextView` here and a `UILabel` in §2 are both long-lived objects that hold their own copy of the text. In SwiftUI, `Text("…")` is a throwaway value; the long-lived object is SwiftUI's.

---

## 13. SwiftUI vs Flutter in Practice: Keys, Lists and Async

Three everyday Flutter patterns map directly onto SwiftUI:

```dart
import 'package:flutter/material.dart';

class Txn {
  const Txn(this.id, this.merchant);
  final String id;
  final String merchant;
}

Future<List<Txn>> fetchTransactions() async => const [Txn('txn_1', 'EduVerse')];

class TransactionScreen extends StatefulWidget {
  const TransactionScreen({super.key});

  @override
  State<TransactionScreen> createState() => _TransactionScreenState();
}

class _TransactionScreenState extends State<TransactionScreen> {
  // Created once per State, like .task running once per identity.
  late final Future<List<Txn>> _future = fetchTransactions();

  @override
  Widget build(BuildContext context) {
    return FutureBuilder<List<Txn>>(
      future: _future,
      builder: (context, snapshot) {
        final txns = snapshot.data;
        if (txns == null) return const CircularProgressIndicator();
        return ListView.builder(                 // lazy, like List / LazyVStack
          itemCount: txns.length,
          itemBuilder: (context, i) => ListTile(
            key: ValueKey(txns[i].id),            // stable identity, like ForEach ids
            title: Text(txns[i].merchant),
          ),
        );
      },
    );
  }
}
```

| Flutter | SwiftUI | Shared lesson |
| ------- | ------- | ------------- |
| `ValueKey(txn.id)` | `ForEach(txns)` with `Identifiable` | Identity must come from the data, not the position |
| `ListView.builder` | `List` / `LazyVStack` | Build rows on demand |
| `FutureBuilder` with a future stored in `State` | `.task` writing `@State` | Start async work once per identity, not per build |
| `dispose()` cancelling a subscription | `.task` cancelled automatically | Tie async work to the UI lifetime |
| `AnimatedSwitcher` | `.transition` on an `if` branch | Animating identity changes |
| `Navigator` 2.0 / `go_router` pages list | `NavigationStack(path:)` | Navigation as data |

> **Clarification:** creating the future inside `build` (`future: fetchTransactions()`) is the Flutter version of doing network calls in SwiftUI's `body`: every rebuild starts a new request.

---

## 14. iOS Example: Incremental UIKit → SwiftUI Migration

Large iOS apps rarely rewrite everything. They adopt SwiftUI screen by screen, or even cell by cell, sharing models between both worlds.

```swift
import SwiftUI
import UIKit

@MainActor
@Observable
final class WalletModel {
    var balancePaise = 125_000
    var recent: [String] = ["EduVerse ₹499", "Metro ₹40"]
}

/// A SwiftUI row used inside a UIKit collection view.
struct RecentPaymentRow: View {
    let text: String
    var body: some View {
        HStack {
            Image(systemName: "indianrupeesign.circle")
            Text(text)
            Spacer()
        }
    }
}

/// A SwiftUI header that observes the same model the UIKit screen owns.
struct BalanceHeader: View {
    let wallet: WalletModel
    var body: some View {
        Text("Balance ₹\(wallet.balancePaise / 100)").font(.title2.bold())
    }
}

final class WalletViewController: UICollectionViewController {
    private let wallet = WalletModel()
    private let cellID = "row"

    init() {
        super.init(collectionViewLayout: UICollectionViewCompositionalLayout.list(
            using: UICollectionLayoutListConfiguration(appearance: .insetGrouped)))
    }

    required init?(coder: NSCoder) { fatalError("init(coder:) is not supported") }

    override func viewDidLoad() {
        super.viewDidLoad()
        collectionView.register(UICollectionViewCell.self, forCellWithReuseIdentifier: cellID)
        let header = UIHostingController(rootView: BalanceHeader(wallet: wallet))
        header.sizingOptions = .intrinsicContentSize
        navigationItem.titleView = header.view
    }

    override func collectionView(_ collectionView: UICollectionView,
                                 numberOfItemsInSection section: Int) -> Int {
        wallet.recent.count
    }

    override func collectionView(_ collectionView: UICollectionView,
                                 cellForItemAt indexPath: IndexPath) -> UICollectionViewCell {
        let cell = collectionView.dequeueReusableCell(withReuseIdentifier: cellID, for: indexPath)
        let text = wallet.recent[indexPath.item]
        cell.contentConfiguration = UIHostingConfiguration { RecentPaymentRow(text: text) }  // iOS 16+
        return cell
    }
}
```

What happens internally:

* `UIHostingConfiguration` (iOS 16+) renders a SwiftUI view as a cell's content while UIKit keeps owning cell reuse and scrolling.
* `BalanceHeader` reads `wallet.balancePaise`, so when UIKit code changes the balance, only the header's `body` re-runs. The `@Observable` model is plain Swift, so UIKit and SwiftUI can share it.
* Migration order that works in practice: leaf views and cells first, then whole screens via `UIHostingController`, and navigation last, because navigation ties screens together.

> **Note:** the lifecycle, run loop and memory rules of the iOS app around these views are in [Volume 4: iOS](../../04-mobile-platform/ios/README.md).

---

## 15. SwiftUI vs React Native

React (and React Native) introduced the model SwiftUI follows. The vocabulary differs; the rules are the same.

| Idea | SwiftUI | React Native |
| ---- | ------- | ------------ |
| Unit of UI | `View` struct + `body` | Function component returning JSX |
| Re-running UI code | `body` re-evaluation | Re-render |
| Local state | `@State` | `useState` |
| Child writes parent state | `@Binding` | Props: `value` + `onChange` callback |
| Shared model | `@Observable` | Context, Zustand, Redux, `useSyncExternalStore` |
| Implicit pass-down | `@Environment` | `React.createContext` / `useContext` |
| Explicit identity | `.id(x)`, `ForEach` ids | `key` prop |
| Async tied to UI | `.task(id:)` (auto-cancel) | `useEffect` with cleanup (manual cancel) |
| Lazy list | `List` / `LazyVStack` | `FlatList` with `keyExtractor` |
| Skipping unchanged children | Automatic field comparison | `React.memo`, `useMemo`, `useCallback` |

```tsx
import React, { useEffect, useState } from 'react';
import { FlatList, Text, View } from 'react-native';

type Txn = { id: string; merchant: string; amountPaise: number };

async function fetchTransactions(signal: AbortSignal): Promise<Txn[]> {
  const res = await fetch('https://api.payflow.example/txns', { signal });
  return (await res.json()) as Txn[];
}

export function TransactionList({ accountId }: { accountId: string }) {
  const [txns, setTxns] = useState<Txn[] | null>(null); // like @State

  useEffect(() => {
    const controller = new AbortController();           // like .task(id: accountId)
    fetchTransactions(controller.signal)
      .then(setTxns)
      .catch(() => { /* aborted or failed */ });
    return () => controller.abort();                    // cleanup = cancellation
  }, [accountId]);

  if (txns === null) return <Text>Loading…</Text>;
  return (
    <FlatList
      data={txns}
      keyExtractor={(t) => t.id}                         // stable identity, like ForEach ids
      renderItem={({ item }) => (
        <View>
          <Text>{item.merchant} ₹{item.amountPaise / 100}</Text>
        </View>
      )}
    />
  );
}
```

What happens internally, compared with SwiftUI:

* `useState` stores state in React's **fiber** for this component instance, matched by position and `key` — React's identity. SwiftUI stores `@State` in its graph by identity.
* `useEffect`'s cleanup must be written by hand; SwiftUI's `.task` cancels automatically. Forgetting the cleanup is the most common React Native leak.
* React Native has two heaps: the component tree, state and closures live in the **JavaScript heap** (Hermes); the actual views are native `UIView`s and Android `View`s on the **native heap**, created by the Fabric renderer through JSI. A SwiftUI app has one Swift heap plus the views SwiftUI creates.
* React re-renders a component and all its children by default when its state changes; children skip only if wrapped in `React.memo` with equal props. SwiftUI skips unchanged children automatically, and `@Observable` narrows updates further.

---

## 16. FinTech Example

### PayFlow: A Checkout That Can't Double-Charge

The checkout logic lives in a `@MainActor @Observable` model. The view only describes each phase.

```swift
import SwiftUI

enum PaymentError: Error, Equatable {
    case declined(reason: String)
    case network
}

protocol PaymentClient: Sendable {
    func charge(amountPaise: Int, idempotencyKey: String) async throws -> String
}

@MainActor
@Observable
final class CheckoutModel {
    enum Phase: Equatable {
        case ready
        case paying
        case paid(paymentID: String)
        case failed(message: String, canRetry: Bool)
    }

    let amountPaise: Int
    private(set) var phase: Phase = .ready
    private var attemptKey: String?          // one key per logical payment attempt
    private let client: any PaymentClient

    init(amountPaise: Int, client: any PaymentClient) {
        self.amountPaise = amountPaise
        self.client = client
    }

    var canPay: Bool {
        switch phase {
        case .ready: true
        case .failed(_, let canRetry): canRetry
        case .paying, .paid: false
        }
    }

    func pay() async {
        guard canPay else { return }                 // ignores double taps
        let key = attemptKey ?? UUID().uuidString    // reuse the key on retry
        attemptKey = key
        phase = .paying
        do {
            let id = try await client.charge(amountPaise: amountPaise, idempotencyKey: key)
            phase = .paid(paymentID: id)
        } catch PaymentError.declined(let reason) {
            attemptKey = nil                         // a decline is final: next try is a new attempt
            phase = .failed(message: reason, canRetry: true)
        } catch {
            phase = .failed(message: "Network problem. Try again.", canRetry: true)
        }
    }
}

struct CheckoutView: View {
    let model: CheckoutModel

    var body: some View {
        VStack(spacing: 16) {
            Text("₹\(model.amountPaise / 100)").font(.largeTitle.bold())
            switch model.phase {
            case .ready, .failed:
                if case .failed(let message, _) = model.phase {
                    Text(message).foregroundStyle(.red)
                }
                Button("Pay") { Task { await model.pay() } }
                    .buttonStyle(.borderedProminent)
                    .disabled(!model.canPay)
            case .paying:
                ProgressView("Paying…")
            case .paid(let id):
                Label("Paid · \(id)", systemImage: "checkmark.seal.fill")
            }
        }
        .animation(.default, value: model.phase)
    }
}
```

We drove the model on macOS with a fake client whose first call fails with a network error. The harness called `pay()` twice at once (a double tap), then once more (a retry):

```text
ready true
failed(message: "Network problem. Try again.", canRetry: true) true
paid(paymentID: "pay_2") false
same idempotency key on retry: true
```

What happens internally:

* The double tap sent **one** charge: the second `pay()` saw `phase == .paying` and returned. Both calls run on the main actor, so they can't interleave between the `guard` and `phase = .paying`.
* The retry after the network error reused the **same idempotency key**, so if the first request had actually reached the server, the server returns the original result instead of charging again. A decline clears the key, because the next attempt is a new payment.
* The view has no "enable the button" code. `disabled(!model.canPay)` is derived from one source of truth, so the Friday bug from §1 can't happen.

Idempotency and retries in depth: [Idempotency](../../05-fintech/idempotency/README.md) and [Retry](../../05-fintech/retry/README.md).

---

## 17. EdTech Example

### EduVerse: A Timed Quiz with Per-Question Identity

```swift
import SwiftUI

struct Question: Identifiable, Hashable, Sendable {
    let id: String
    let prompt: String
    let options: [String]
    let correctIndex: Int
}

@MainActor
@Observable
final class QuizSession {
    let questions: [Question]
    private(set) var index = 0
    private(set) var answers: [String: Int] = [:]    // question id → chosen option
    var secondsLeft = 30

    init(questions: [Question]) { self.questions = questions }

    var current: Question? { questions.indices.contains(index) ? questions[index] : nil }
    var isFinished: Bool { current == nil }
    var score: Int { questions.filter { answers[$0.id] == $0.correctIndex }.count }

    func choose(_ option: Int) {
        guard let q = current, answers[q.id] == nil else { return }  // one answer per question
        answers[q.id] = option
    }

    func next() {
        index += 1
        secondsLeft = 30
    }
}

struct QuestionCard: View {
    let question: Question
    let session: QuizSession

    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            Text(question.prompt).font(.title3)
            ForEach(question.options.indices, id: \.self) { i in   // options never reorder
                Button(question.options[i]) { session.choose(i) }
                    .buttonStyle(.bordered)
            }
        }
    }
}

struct QuizView: View {
    @State private var session: QuizSession

    init(questions: [Question]) {
        _session = State(initialValue: QuizSession(questions: questions))
    }

    var body: some View {
        VStack(spacing: 20) {
            if let q = session.current {
                Text("\(session.secondsLeft)s").monospacedDigit()
                QuestionCard(question: q, session: session)
                    .id(q.id)                                   // new question → new identity
                    .transition(.push(from: .trailing))
                Button("Next") { withAnimation { session.next() } }
            } else {
                Text("Score \(session.score)/\(session.questions.count)").font(.largeTitle)
            }
        }
        .task(id: session.current?.id) {                       // restarts per question
            while session.secondsLeft > 0, !Task.isCancelled {
                try? await Task.sleep(for: .seconds(1))
                if !Task.isCancelled { session.secondsLeft -= 1 }
            }
            if !Task.isCancelled, !session.isFinished { withAnimation { session.next() } }
        }
    }
}
```

The quiz logic run on macOS (answer q1 correctly then tap again, answer q2 wrongly, answer q3 correctly):

```text
true score 2/3
```

What happens internally:

* `.id(q.id)` gives each question card its own identity, so moving to the next question is a removal plus an insertion — which is what makes `.transition(.push(from:))` play.
* `.task(id: session.current?.id)` restarts the countdown for each question and cancels the old loop, so two timers never run at once. The loop checks `Task.isCancelled`, because cancellation is cooperative.
* `QuizView.body` reads `secondsLeft` for the countdown label, so `QuizView.body` re-runs every second. `QuestionCard` gets equal inputs and is skipped. To narrow it further, move the countdown `Text` into its own small view that reads `session.secondsLeft`.
* `ForEach(question.options.indices, id: \.self)` is safe here only because a question's options never change order while it is shown. For data that can be inserted or reordered, use real ids.

More on quiz design: [Quiz Engine](../../06-edtech/quiz-engine/README.md).

---

## 18. AI Example

### EduVerse AI Tutor: Streaming an Answer Without Flooding `body`

A language model streams its answer as **tokens** (word pieces), often dozens per second. Appending each token to `@Observable` state re-runs every reading `body` per token. Batching them caps UI updates to a fixed rate.

```swift
/// Collects streamed tokens and releases them in batches, so the UI updates
/// at most once per `interval` instead of once per token.
struct TokenBatcher {
    let interval: Duration
    private var pending = ""
    private var lastFlush: ContinuousClock.Instant

    init(interval: Duration, start: ContinuousClock.Instant) {
        self.interval = interval
        self.lastFlush = start
    }

    /// Adds a token. Returns text to show if enough time has passed, otherwise nil.
    mutating func append(_ token: String, at now: ContinuousClock.Instant) -> String? {
        pending += token
        guard now - lastFlush >= interval else { return nil }
        return flush(at: now)
    }

    /// Returns whatever is left (call when the stream ends).
    mutating func flush(at now: ContinuousClock.Instant) -> String? {
        lastFlush = now
        guard !pending.isEmpty else { return nil }
        defer { pending = "" }
        return pending
    }
}

let start = ContinuousClock.now
var batcher = TokenBatcher(interval: .milliseconds(50), start: start)
let tokens = "A fraction names a part of a whole and one half means one of two equal parts".split(separator: " ")
var shown = ""
var uiUpdates = 0
for (i, token) in tokens.enumerated() {
    let arrival = start + .milliseconds(12 * (i + 1))      // simulated: a token every 12 ms
    if let chunk = batcher.append(token + " ", at: arrival) {
        shown += chunk; uiUpdates += 1
    }
}
if let rest = batcher.flush(at: start + .seconds(1)) { shown += rest; uiUpdates += 1 }
print("tokens: \(tokens.count), UI updates: \(uiUpdates)")
print(shown)
```

Output:

```text
tokens: 17, UI updates: 4
A fraction names a part of a whole and one half means one of two equal parts
```

The batcher takes the time as a parameter, so it can be tested with simulated clocks, as above. The SwiftUI side:

```swift
import SwiftUI

protocol TutorService: Sendable {
    func answer(_ question: String) -> AsyncThrowingStream<String, Error>
}

@MainActor
@Observable
final class TutorChat {
    private(set) var answer = ""
    private(set) var isStreaming = false
    private let service: any TutorService

    init(service: any TutorService) { self.service = service }

    func ask(_ question: String) async {
        answer = ""
        isStreaming = true
        defer { isStreaming = false }
        let clock = ContinuousClock()
        var batcher = TokenBatcher(interval: .milliseconds(50), start: clock.now)
        do {
            for try await token in service.answer(question) {   // cancelled with the view's .task
                if let chunk = batcher.append(token, at: clock.now) { answer += chunk }
            }
        } catch {
            answer += "\n[stopped]"
        }
        if let rest = batcher.flush(at: clock.now) { answer += rest }
    }
}

struct TutorAnswerView: View {
    let chat: TutorChat
    let question: String

    var body: some View {
        ScrollView {
            Text(chat.answer)
                .frame(maxWidth: .infinity, alignment: .leading)
                .textSelection(.enabled)
            if chat.isStreaming { ProgressView() }
        }
        .task(id: question) { await chat.ask(question) }        // leaving the screen stops the stream
    }
}
```

What happens internally:

* 17 tokens produced 4 UI updates. At a realistic 30–60 tokens per second, a 50 ms interval caps updates at about 20 per second regardless of model speed.
* `for try await` over the stream runs on the main actor but suspends between tokens, so scrolling stays smooth. Leaving the screen cancels `.task`, which ends the loop and (with a well-behaved stream) closes the network connection — no tokens are paid for after the student leaves.
* Only views that read `chat.answer` re-run on each flush. Put the rest of the chat screen (history, input box) in views that don't read it.

More on the tutor: [AI Tutor](../../06-edtech/ai-tutor/README.md) and [LLM](../../07-ai/llm/README.md).

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Stripe** | If designing a drop-in SwiftUI payment sheet for merchants, you would ship it as a SwiftUI view *and* a `UIHostingController` wrapper, keep all payment state in an internal `@MainActor` model, and expose only a completion callback so merchants can't put the sheet into an invalid state. |
| **Razorpay** | If designing a checkout SDK that supports iOS 15+, you would write models with `ObservableObject` behind a small internal protocol, so the SDK can switch to `@Observable` when the minimum iOS version reaches 17 without changing the public API. |
| **PhonePe** | If designing a transaction history screen with years of data, you would use `List` with server ids, paginate in a `.task` triggered by the last row's `onAppear`, and keep formatted amount strings in the model rather than formatting in `body`. |
| **Physics Wallah** | If designing a live-class screen with chat, polls and a video player, you would give the player a stable identity outside any `if`/`else`, and feed chat through a batched update like §18 so a busy chat never re-renders the player. |
| **Teachmint** | If designing an attendance screen for a 60-student class, you would key each row by student id, keep each row's toggle as a `@Binding` into one model, and test the model with unit tests rather than testing views. |
| **Google** | If designing a shared design system for iOS and Android teams, you would define the same component API (state in, events out) for SwiftUI and Compose, and review both against the same identity and state-hoisting rules. |

---

## 20. Architecture Insight

A Staff Engineer treats a SwiftUI codebase as a **state architecture** first and a view library second.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| State location | Local `@State` — simple, private | Shared `@Observable` model — testable, shareable |
| Model granularity | One app-wide store — one source of truth | Per-feature models — narrower updates, clearer ownership |
| Observation API | `ObservableObject` — runs on iOS 13+ | `@Observable` — fine-grained, iOS 17+ |
| Navigation | Per-screen `NavigationLink`s — easy | Central `[Route]` path — deep links, restoration, tests |
| Type erasure | `AnyView` — flexible | `@ViewBuilder` / enums — fast diffing, compiler-checked |
| Adoption | Full rewrite — consistent | Incremental via hosting controllers — lower risk |

How experienced teams apply this:

* **Push state reads down the tree.** A parent passes the model; the leaf that displays a value reads it. This keeps invalidation local.
* **Keep `body` boring.** No I/O, no sorting, no date formatting with new formatters. Precompute in models.
* **Own identity on purpose.** Every list has stable server ids; every `.id(_:)` is a deliberate "reset this view".
* **Make async work lifetime-bound.** `.task` by default; unstructured `Task {}` only for user-initiated actions whose model guards re-entry.
* **Set the minimum iOS version deliberately.** It decides `@Observable`, `NavigationStack` and `Layout` availability, so it is an architecture decision, not just a product one.
* **Measure.** The Instruments SwiftUI template and hitch metrics (see [Rendering](../../04-mobile-platform/rendering/README.md)) on real older devices, not only the latest simulator.

Experienced engineers ask:

> "When this property changes, which bodies run — and is that the smallest possible set?"

---

## 21. Design Decision Lab

**Scenario:** EduVerse lessons are now **server-driven**: the backend sends a list of blocks (heading, paragraph, image, quiz, video) as JSON, and the app renders them in order. New block types may be added on the server before old app versions are updated.

**Should the team:**

* **Option A** — Decode JSON into `[AnyView]` with a factory that returns an `AnyView` per block, and render with `ForEach(blocks.indices, id: \.self)`?
* **Option B** — Decode into an `enum LessonBlock: Identifiable` with an `unknown` case, and render with a `switch` inside a `@ViewBuilder`, keyed by a server-provided block id?

<!-- diagram: diagrams/14-decision-lab.mmd -->
```mermaid
flowchart TB
    Start["server sends<br/>lesson blocks JSON"] --> A
    Start --> B
    subgraph A["Option A — AnyView"]
        A1["[AnyView] built<br/>from JSON"] --> A2["types erased<br/>weaker diffing"]
    end
    subgraph B["Option B — enum + ViewBuilder"]
        B1["enum Block · Identifiable"] --> B2["switch in body<br/>static types · stable ids"]
    end
    A ~~~ B
    B --> Pick["Choose B<br/>unknown block → fallback"]
```

```swift
import SwiftUI

enum LessonBlock: Identifiable, Decodable {
    case heading(id: String, text: String)
    case paragraph(id: String, text: String)
    case image(id: String, url: URL)
    case unknown(id: String)

    var id: String {
        switch self {
        case .heading(let id, _), .paragraph(let id, _), .image(let id, _), .unknown(let id): id
        }
    }

    private enum CodingKeys: String, CodingKey { case id, type, text, url }

    init(from decoder: any Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        let id = try c.decode(String.self, forKey: .id)
        switch try c.decode(String.self, forKey: .type) {
        case "heading": self = .heading(id: id, text: try c.decode(String.self, forKey: .text))
        case "paragraph": self = .paragraph(id: id, text: try c.decode(String.self, forKey: .text))
        case "image": self = .image(id: id, url: try c.decode(URL.self, forKey: .url))
        default: self = .unknown(id: id)                 // newer server, older app
        }
    }
}

struct LessonBlockView: View {
    let block: LessonBlock

    @ViewBuilder
    var body: some View {
        switch block {
        case .heading(_, let text): Text(text).font(.title2.bold())
        case .paragraph(_, let text): Text(text)
        case .image(_, let url): AsyncImage(url: url) { $0.resizable().scaledToFit() } placeholder: { ProgressView() }
        case .unknown: EmptyView()
        }
    }
}

struct LessonPage: View {
    let blocks: [LessonBlock]
    var body: some View {
        ScrollView {
            LazyVStack(alignment: .leading, spacing: 12) {
                ForEach(blocks) { LessonBlockView(block: $0) }
            }
            .padding()
        }
    }
}
```

**Discussion:** Option A is quick to build, and `AnyView` isn't banned — SwiftUI handles a few of them fine. But it stacks two problems. Index ids mean that when the server inserts a block at the top, every block's identity shifts: images reload, quiz state jumps to the wrong block, and animations misfire. `AnyView` hides each block's type, so SwiftUI must compare at runtime and replaces the whole subtree whenever a position's wrapped type changes.

Option B keeps static types: `switch` in a `@ViewBuilder` becomes a conditional container SwiftUI understands. Server ids keep identity stable across inserts and reorders. The `unknown` case makes the decoder forward-compatible, so an old app shows nothing (or a "please update" row) instead of failing to decode the whole lesson. The enum also forces every new block type through code review and a test.

EduVerse chooses **Option B**. `AnyView` stays acceptable in rare places where types genuinely can't be known at compile time, such as a plug-in screen supplied by another module — and even there, give it a stable id.

---

## Further Study

| Resource | Description |
| -------- | ----------- |
| [Interview Questions](./interview.md) | 18 questions with model answers |
| [Homework](./homework.md) | 5 exercises with solutions |
| [Revision Sheet](./revision.md) | One-page concept summary |
| [Cheat Sheet](./cheatsheet.md) | Quick-reference tables |
| [Volume 4: iOS](../../04-mobile-platform/ios/README.md) | App lifecycle, run loop, memory limits and Instruments |
| [Rendering](../../04-mobile-platform/rendering/README.md) | Frame budgets, hitches and the render pipeline |
| Apple: *SwiftUI* documentation and WWDC sessions *Demystify SwiftUI*, *Discover Observation in SwiftUI*, *Demystify SwiftUI performance* | First-party explanations of identity, lifetime, dependencies and Observation |

---

## Chapter Summary

* SwiftUI is declarative: you describe the UI for the current state, and the framework creates, updates and removes the real views.
* A `View` is a small value-type description; `body` returns more descriptions, and the full structure is encoded in the type.
* Identity — structural position or an explicit id — decides which view is which; `@State`, `.task` and platform views live as long as the identity.
* Use `@State` for owned values, `@Binding` to write a parent's value, `@Observable` for models, `@Bindable` for bindings into passed-in models, and `@Environment` for shared services.
* SwiftUI re-runs only the bodies that read changed state; `@Observable` tracks individual properties, while `ObservableObject` invalidates every observer.
* Modifiers wrap views, so order matters; layout is propose → measure → place.
* Use lazy containers with stable ids, value-based `NavigationStack` paths, and `.task` for cancellable async work on the main actor.
* Performance problems come from unstable identity, heavy `body`, over-broad observation and unnecessary `AnyView`.

**Next chapters:** [Volume 4: iOS](../../04-mobile-platform/ios/README.md) · [Rendering](../../04-mobile-platform/rendering/README.md) · [Memory Fundamentals](../../01-computer-science-foundations/01-memory-fundamentals/README.md)
