# Swift

> **Volume 0 – Languages**
>
> *"Make the safe thing the easy thing, and the fast thing the default."*

---

## 1. Introduction

PayFlow's iOS SDK crashes in a merchant's app. The stack trace points at one line: `let token = response.token!`. The server returned an error body without a token, the `!` forced the missing value open, and the whole app went down mid-checkout.

The same week, EduVerse's quiz screen leaks memory. Every time a student opens a quiz, a timer closure keeps the screen alive after it closes. After twenty quizzes the app is using hundreds of megabytes and iOS kills it.

Both bugs are **language** bugs. They aren't about algorithms or architecture; they come from not knowing exactly what one Swift symbol (`!`) or one Swift rule (closures capture strongly) does.

**Swift** is the language Apple created for iOS, iPadOS, macOS, watchOS, tvOS and visionOS apps. It compiles ahead of time to native machine code, manages memory with **Automatic Reference Counting (ARC)** instead of a garbage collector, and uses its type system to catch whole classes of bugs — missing values, unhandled states, data races — before the app ships.

This chapter is a language primer. It teaches the parts of Swift a mobile platform engineer uses every day, explains what each feature does at runtime, and compares it with Kotlin, Dart and TypeScript so you can move between platforms.

<!-- diagram: diagrams/01-swift-in-the-stack.mmd -->
```mermaid
flowchart TB
    A["EduVerse / PayFlow app code<br/>Swift"] --> F["Apple frameworks<br/>SwiftUI · UIKit · Foundation"]
    A --> O["Objective-C code<br/>legacy SDKs"]
    A --> C["C libraries<br/>crypto · sqlite"]
    F --> R["Swift runtime + ARC<br/>no VM, no GC"]
    O --> R
    R --> M["native ARM64 machine code<br/>on iPhone / iPad / Mac"]
```

> **Note:** Code in this chapter targets **Swift 6** compilers. Where a feature needs a minimum version, the text says so. Swift 6 compilers can still build code in the older **Swift 5 language mode**; the stricter checks described in §4.8 apply only in the Swift 6 language mode.

### Learning Objectives

After completing this chapter, you will be able to:

* Read and write everyday Swift: constants, variables, type inference, functions, collections and `switch`.
* Handle missing values safely with optionals, `if let`, `guard let`, optional chaining and `??`.
* Choose between structs, enums and classes, and explain copy-on-write.
* Design with protocols, protocol extensions, generics, associated types, `some` and `any`.
* Use closures and capture lists without creating retain cycles under ARC.
* Handle errors with `throws`, `do`/`catch`, `try?`, `Result` and typed throws.
* Write concurrent code with `async`/`await`, `Task`, task groups, actors, `Sendable` and `@MainActor`.
* Call Objective-C and C from Swift and expose Swift to Objective-C.
* Recognise the language features behind SwiftUI — result builders and property wrappers — and structure code with Swift Package Manager.

---

## 2. Why Was Swift Invented?

### The Problem: Objective-C Was Showing Its Age

Before Swift, Apple apps were written in **Objective-C**, a 1980s language that adds Smalltalk-style messaging on top of C. It was flexible and powerful, but it carried C's sharp edges:

| Objective-C trait | Consequence in apps |
| ----------------- | ------------------- |
| Sending a message to `nil` silently returns zero/`nil` | Bugs hide instead of failing loudly; a missing value flows through the app |
| Raw C pointers and manual buffer handling | Memory-safety bugs and security vulnerabilities |
| Header (`.h`) and implementation (`.m`) files | Duplicated declarations and slow builds |
| Untyped collections (before lightweight generics) | `NSArray` of "anything"; type errors at runtime |
| Verbose syntax | More code to read, review and maintain |
| Every method call is a dynamic message | Hard for the compiler to optimise |

Manual reference counting (`retain`/`release`) was replaced by ARC in 2011, but the rest of the language could not change without breaking millions of lines of existing code.

### Swift's Answer

Apple announced Swift at WWDC in 2014 with three goals: **safe**, **fast** and **expressive**.

* **Safe:** variables must be initialised, arrays are bounds-checked, integer overflow traps, and "no value" is a separate type (`Optional`) that the compiler forces you to handle.
* **Fast:** ahead-of-time compilation through LLVM, value types that live inline, and static dispatch wherever possible.
* **Expressive:** type inference, closures, enums with data, protocol-oriented design and generics.

Crucially, Swift can call Objective-C and C code directly, so teams could adopt it one file at a time.

<!-- diagram: diagrams/02-swift-history.mmd -->
```mermaid
flowchart TB
    S1["2014 · Swift 1<br/>announced at WWDC"] --> S2["2015 · Swift 2<br/>open-sourced, throws"]
    S2 --> S3["2016 · Swift 3<br/>API naming overhaul"]
    S3 --> S5["2019 · Swift 5<br/>ABI stability"]
    S5 --> S55["2021 · Swift 5.5<br/>async/await, actors"]
    S55 --> S59["2023 · Swift 5.9<br/>macros, package access"]
    S59 --> S6["2024 · Swift 6<br/>data-race safety mode"]
```

> **Clarification:** **ABI stability** (Swift 5, 2019) means the compiled binary interface no longer changes between compiler versions on Apple platforms. Since then the Swift runtime ships inside the operating system, so apps no longer bundle their own copy — which made apps smaller and made binary SDK frameworks practical.

> **Note:** Swift is open source (since late 2015) and also runs on Linux, Windows and servers. Work on Android support is under way in the Swift project, but this chapter treats Swift as the language of Apple platforms.

---

## 3. Problem Statement

> **How can a language let mobile engineers write fast native code for Apple devices while making missing values, unhandled states, memory leaks and data races hard to write by accident?**

### EduVerse

The EduVerse iOS app shows timetables, downloads video lessons for offline viewing, runs timed quizzes and streams answers from an AI tutor. It needs responsive UI on the main thread, background downloads, and no leaks across hundreds of screen visits per day.

### PayFlow

The PayFlow iOS SDK runs inside other companies' apps. It must never crash its host, never double-charge, represent money exactly, and expose an API that works from Swift, Objective-C, Flutter and React Native hosts.

### Engineering Challenge

| Application | Language risk | Swift feature that addresses it |
| ----------- | ------------- | ------------------------------- |
| Messaging App | A missing avatar URL crashes the chat list | Optionals and `if let` |
| Video Streaming | A closure keeps a player alive after the screen closes | Capture lists, `weak` |
| FinTech App | Two threads update a payment state at once | Actors, `Sendable`, Swift 6 checks |
| EdTech App | A new download state is added but one screen ignores it | Exhaustive `switch` on enums |
| AI Assistant | Token stream keeps running after the user leaves | Structured concurrency, cancellation |

Engineers must decide:

* Is this data a **value** (copied) or an **identity** (shared)?
* Who **owns** this object, and who only **observes** it?
* Which code runs on the **main actor**, and which may run anywhere?
* Which API surface must be visible to **Objective-C**?

---

## 4. Internal Working — The Language Tour

### How Swift Runs

Swift has no virtual machine and no garbage collector. `swiftc` compiles source code ahead of time, in stages:

| Stage | What happens |
| ----- | ------------ |
| Parse and type check | Builds a syntax tree, infers types, checks optionals, exhaustiveness and access control |
| **SIL** (Swift Intermediate Language) | A Swift-specific representation where ARC `retain`/`release` calls are inserted and generics are specialised |
| SIL optimiser | Removes redundant retain/release pairs, inlines small functions, devirtualises calls |
| LLVM | Turns the result into optimised machine code for ARM64 |
| Runtime | A small library for type metadata, dynamic casts, reference counting and the concurrency scheduler |

<!-- diagram: diagrams/03-compile-pipeline.mmd -->
```mermaid
flowchart TB
    Src[".swift source"] --> P["parse + type check<br/>inference, optionals"]
    P --> SIL["SIL · Swift Intermediate Language<br/>ARC inserted, generics specialised"]
    SIL --> Opt["SIL optimiser<br/>remove redundant retain/release"]
    Opt --> LL["LLVM IR"]
    LL --> Bin["ARM64 machine code<br/>linked into the app binary"]
```

> **Simplified model:** "ARC is inserted at compile time" is the right mental model, but the counts themselves change at runtime. Every `retain` and `release` is a real atomic memory operation the CPU executes. See [References](../../01-computer-science-foundations/06-references/README.md) for how reference counts work and [Stack vs Heap](../../01-computer-science-foundations/03-stack-vs-heap/README.md) for where objects live.

### 4.1 Syntax Essentials and Type Inference

`let` declares a constant, `var` a variable. Types are **inferred** from the initial value, so annotations are only needed when inference can't decide or when you want a different type.

```swift
let appName = "EduVerse"          // constant, inferred as String
var streak = 3                    // variable, inferred as Int
streak += 1
let average: Double = 87.5        // explicit annotation
let scores = [72, 91, 85]         // [Int]
let byStudent = ["asha": 91, "ravi": 72]   // [String: Int]

func grade(for score: Int) -> String {
    switch score {
    case 90...: return "A"
    case 75..<90: return "B"
    default: return "C"
    }
}

let report = scores.map { grade(for: $0) }.joined(separator: ",")
print("\(appName): streak \(streak), average \(average), grades \(report)")
print(byStudent["asha", default: 0], type(of: byStudent))
```

Output:

```
EduVerse: streak 4, average 87.5, grades C,A,B
91 Dictionary<String, Int>
```

What happens internally:

* Type inference runs at compile time. `streak` is an `Int` exactly as if you had written `: Int`; there is no runtime type lookup.
* `90...` is a one-sided range and `75..<90` a half-open range; `switch` must be **exhaustive**, which is why `default` is required for `Int`.
* `{ grade(for: $0) }` is a closure; `$0` is its first argument. `map` creates a new array.
* `byStudent["asha", default: 0]` returns a non-optional `Int`; plain subscripting returns `Int?` because the key may be missing.

> **Note:** Swift prefers `let`. The compiler warns when a `var` is never mutated, and immutable values are easier to reason about across threads.

### 4.2 Optionals

An **optional** (`T?`) is a value that is either a `T` or `nil`. It is not a nullable pointer: it is the enum `Optional<T>` with two cases, `.some(T)` and `.none`. A plain `String` can never be `nil`, so the compiler knows exactly where missing values are possible.

```swift
struct Student { let name: String; let guardianPhone: String? }

let roster: [String: Student] = [
    "s1": Student(name: "Asha", guardianPhone: "+91-98xxxx"),
    "s2": Student(name: "Ravi", guardianPhone: nil),
]

// 1. if let — unwrap into a new constant for one branch
if let asha = roster["s1"], let phone = asha.guardianPhone {
    print("Call \(phone)")
}

// 2. guard let — unwrap or leave early; the value stays in scope afterwards
func notifyGuardian(of id: String) -> String {
    guard let student = roster[id] else { return "unknown student" }
    guard let phone = student.guardianPhone else { return "\(student.name): no phone" }
    return "SMS to \(phone)"
}
print(notifyGuardian(of: "s2"))
print(notifyGuardian(of: "s9"))

// 3. optional chaining + nil-coalescing
let digits = roster["s2"]?.guardianPhone?.count ?? 0
print(digits)

// 4. map on an optional, and the shorthand `if let x` (Swift 5.7+)
let upper: String? = roster["s1"]?.name.uppercased()
if let upper { print(upper) }

// 5. force unwrap — crashes if nil, so keep it out of production paths
let name = roster["s1"]!.name
print(name)
```

Output:

```
Call +91-98xxxx
Ravi: no phone
unknown student
0
ASHA
Asha
```

What happens internally:

* `if let` and `guard let` check the enum's case and bind the payload to a new non-optional constant.
* `guard` requires the `else` branch to leave the scope (`return`, `throw`, `break`), so after it the value is guaranteed present — ideal for early exits at the top of a function.
* `a?.b?.c` stops at the first `nil` and the whole expression becomes `nil`; `??` supplies a fallback.
* `!` checks the case at runtime and **traps** (crashes the process) on `nil`. That is the PayFlow crash from §1.

<!-- diagram: diagrams/04-optional-unwrapping.mmd -->
```mermaid
flowchart TB
    Q["value: T?"] --> N{"need it only<br/>in one branch?"}
    N -->|"yes"| IL["if let value { … }"]
    N -->|"no"| G{"must exit<br/>when nil?"}
    G -->|"yes"| GL["guard let value else { return }"]
    G -->|"no"| D{"have a default?"}
    D -->|"yes"| NC["value ?? default"]
    D -->|"no"| CH["value?.member<br/>optional chaining"]
    Q -.->|"avoid"| F["value!<br/>crash if nil"]
```

> **Clarification:** Implicitly unwrapped optionals (`String!`) still exist, mostly for `@IBOutlet`s and Objective-C APIs without nullability annotations. They behave like optionals but are force-unwrapped automatically when used, so they carry the same crash risk.

### 4.3 Value Types and Reference Types

Swift has two families of types:

| | Value types | Reference types |
| - | ----------- | --------------- |
| Kinds | `struct`, `enum`, tuples; also `Int`, `String`, `Array`, `Dictionary` | `class`, `actor`, closures |
| Assignment | Copies the value | Copies a reference; both names share one object |
| Identity | None — two equal values are interchangeable | Yes — `===` checks "same object" |
| Memory | Inline (stack, registers or inside another object) | Heap object managed by ARC |
| Inheritance | No | Classes: yes |

```swift
struct QuizScore {               // value type: copied on assignment
    var points: Int
}
final class QuizSession {        // reference type: assignment shares one object
    var points: Int
    init(points: Int) { self.points = points }
}

var a = QuizScore(points: 10)
var b = a                        // independent copy
b.points = 99
print(a.points, b.points)        // 10 99

let s1 = QuizSession(points: 10)
let s2 = s1                      // second reference to the same object
s2.points = 99                   // allowed: `let` fixes the reference, not the object
print(s1.points, s2.points)      // 99 99
print(s1 === s2)                 // true — identity check

// Enums with associated values model "exactly one of these states"
enum LessonDownload {
    case notStarted
    case downloading(progress: Double)
    case finished(fileURL: String, bytes: Int)
    case failed(reason: String)
}

func label(_ state: LessonDownload) -> String {
    switch state {               // exhaustive: the compiler rejects a missing case
    case .notStarted: return "Download"
    case .downloading(let p): return "\(Int(p * 100))%"
    case .finished(_, let bytes) where bytes > 50_000_000: return "Saved (large)"
    case .finished: return "Saved"
    case .failed(let reason): return "Retry — \(reason)"
    }
}
print(label(.downloading(progress: 0.42)))
print(label(.finished(fileURL: "l1.mp4", bytes: 80_000_000)))
```

Output:

```
10 99
99 99
true
42%
Saved (large)
```

What happens internally:

* `var b = a` copies the struct's bytes; `a` and `b` are independent.
* `let s2 = s1` copies an 8-byte pointer and increments the object's reference count; both names reach one heap object. `let` on a class reference stops you reassigning the reference, not mutating the object.
* An enum with **associated values** stores a tag plus the payload of the active case. `switch` must cover every case; adding `.paused` later turns every incomplete `switch` into a compile error — exactly the safety the EdTech row in §3 needs.
* `where` adds a condition to a case pattern.

<!-- diagram: diagrams/05-value-vs-reference.mmd -->
```mermaid
flowchart TB
    subgraph V["struct QuizScore — value"]
        a["a · points 10"]
        b["b · points 99"]
    end
    subgraph R["class QuizSession — reference"]
        s1["s1"] --> obj["heap object<br/>points 99"]
        s2["s2"] --> obj
    end
    V ~~~ R
```

#### Copy-on-Write

If copying a struct copied all its data, passing a 10,000-element array around would be slow. Standard collections use **copy-on-write (COW)**: the struct holds a reference to a heap buffer, copies share that buffer, and the buffer is duplicated only when a shared copy is mutated.

```swift
// Arrays share storage until one copy is mutated (copy-on-write).
var lessons = Array(repeating: "lesson", count: 3)
var offline = lessons                       // O(1): both point at one buffer
lessons.withUnsafeBufferPointer { p in
    offline.withUnsafeBufferPointer { q in print(p.baseAddress == q.baseAddress) }  // true
}
offline.append("quiz")                      // first write copies the buffer
lessons.withUnsafeBufferPointer { p in
    offline.withUnsafeBufferPointer { q in print(p.baseAddress == q.baseAddress) }  // false
}

// Building copy-on-write for your own type
final class Storage { var answers: [Int: String]; init(_ a: [Int: String]) { answers = a } }

struct AnswerSheet {
    private var storage = Storage([:])
    var count: Int { storage.answers.count }

    mutating func answer(_ q: Int, _ choice: String) {
        if !isKnownUniquelyReferenced(&storage) {      // shared? copy first
            storage = Storage(storage.answers)
            print("copied before write")
        }
        storage.answers[q] = choice
    }
}

var draft = AnswerSheet()
draft.answer(1, "B")                // unique: no copy
let submitted = draft               // shares Storage
draft.answer(2, "C")                // shared: copies
print(submitted.count, draft.count) // 1 2
```

Output:

```
true
false
copied before write
1 2
```

What happens internally:

* `var offline = lessons` copies only the array's 8-byte reference and bumps the buffer's reference count — O(1).
* `append` checks whether the buffer is **uniquely referenced**. It isn't, so it allocates a new buffer, copies the elements (O(n)), then writes.
* `isKnownUniquelyReferenced(&storage)` is the same check, available for your own types. The standard library does this for `Array`, `Dictionary`, `Set` and `String`.

<!-- diagram: diagrams/06-copy-on-write.mmd -->
```mermaid
flowchart TB
    S1["var offline = lessons"] --> Sh["both point at one buffer<br/>refcount 2 · O(1)"]
    Sh --> W["offline.append(…)"]
    W --> U{"buffer uniquely<br/>referenced?"}
    U -->|"no"| C["copy buffer · O(n)<br/>then write"]
    U -->|"yes"| I["write in place · O(1)"]
```

> **Real hardware caveat:** COW only applies to types that implement it. A plain struct of five `Int`s is copied byte by byte (cheap); a struct containing class references copies the references and retains each one.

### 4.4 Protocols, Extensions and Generics

A **protocol** declares requirements (properties and methods) that conforming types must provide — like an interface in Kotlin or Java. A **protocol extension** adds default implementations, so every conformer gets them for free. Swift's standard library is built this way, which is why Swift is often described as **protocol-oriented**.

```swift
protocol PaymentMethod {
    var id: String { get }
    func fee(onPaise amount: Int) -> Int
}

extension PaymentMethod {                         // default implementation for every conformer
    func total(forPaise amount: Int) -> Int { amount + fee(onPaise: amount) }
}

struct UPI: PaymentMethod {
    let id = "upi"
    func fee(onPaise amount: Int) -> Int { 0 }
}
struct Card: PaymentMethod {
    let id = "card"
    func fee(onPaise amount: Int) -> Int { amount * 2 / 100 }   // 2%
}

// Generic function: specialised per concrete type at compile time
func cheapest<M: PaymentMethod>(_ methods: [M], amount: Int) -> M? {
    methods.min { $0.total(forPaise: amount) < $1.total(forPaise: amount) }
}

// `any` — an existential box that can hold different conforming types
let methods: [any PaymentMethod] = [Card(), UPI()]
for m in methods { print(m.id, m.total(forPaise: 10_000)) }

// `some` — one specific type, hidden from the caller (opaque result type)
func defaultMethod() -> some PaymentMethod { UPI() }
print(defaultMethod().id)
print(cheapest([Card(), Card()], amount: 500)?.id ?? "none")

// Protocol with an associated type
protocol Repository {
    associatedtype Item
    func all() -> [Item]
}
struct CourseRepository: Repository {
    func all() -> [String] { ["Algebra", "Physics"] }   // Item inferred as String
}
func countItems<R: Repository>(in repo: R) -> Int { repo.all().count }
print(countItems(in: CourseRepository()))
```

Output:

```
card 10200
upi 10000
upi
card
2
```

What happens internally:

* `total(forPaise:)` is written once in the extension and works for `UPI`, `Card` and any future method.
* `cheapest<M: PaymentMethod>` is **generic**: in optimised builds the compiler can generate a specialised copy for `Card`, so calls are direct and can be inlined.
* `any PaymentMethod` is an **existential**: a fixed-size box holding the value (or a pointer to it), its type metadata and a **witness table** — a table of function pointers for the protocol's requirements. Calls go through that table.
* `some PaymentMethod` is an **opaque type**: the function returns one specific type the caller can't name. The compiler still knows it, so there is no box. SwiftUI's `var body: some View` uses this.
* `associatedtype` lets a protocol talk about a type chosen by each conformer (`Item = String` here). `Collection.Element` is the standard-library example.

<!-- diagram: diagrams/08-some-vs-any.mmd -->
```mermaid
flowchart TB
    P["protocol PaymentMethod"] --> S["some PaymentMethod<br/>one hidden concrete type"]
    P --> A["any PaymentMethod<br/>existential box"]
    S --> S2["static dispatch<br/>no box, specialisable"]
    A --> A2["witness-table dispatch<br/>may heap-allocate large values"]
    A2 --> A3["needed for mixed arrays<br/>[any PaymentMethod]"]
```

> **Note:** The `any` keyword arrived in Swift 5.6 and `some` in parameter position in Swift 5.7. A protocol with associated types or `Self` requirements must be written `any P` when used as a type; for other protocols `any` is still optional, and the upcoming-feature flag `ExistentialAny` makes it mandatory everywhere. Opaque return types (`some`) need Swift 5.1+.

#### Method Dispatch

Which implementation runs is decided in one of four ways. Knowing them explains performance and some surprising bugs.

<!-- diagram: diagrams/07-method-dispatch.mmd -->
```mermaid
flowchart TB
    Call["obj.method()"] --> St["static dispatch<br/>structs, final, specialised generics<br/>inlinable"]
    St -->|"more dynamic"| VT["vtable dispatch<br/>overridable class methods"]
    VT -->|"more dynamic"| WT["witness table<br/>calls through any Protocol"]
    WT -->|"most dynamic"| MS["objc_msgSend<br/>@objc dynamic, NSObject<br/>runtime lookup, swizzlable"]
```

| Dispatch | Used for | Cost |
| -------- | -------- | ---: |
| Static | Structs, enums, `final` classes, specialised generics, protocol-extension methods not declared in the protocol | Lowest; inlinable |
| Vtable | Overridable class methods | One indirect call |
| Witness table | Calls on `any P` or unspecialised generics | One indirect call, plus boxing |
| `objc_msgSend` | `@objc dynamic` members, Objective-C classes | Runtime method lookup (cached) |

> **Clarification:** A method that exists only in a protocol extension (not in the protocol itself) is dispatched statically. If a conformer defines a method with the same name, calling it through `any P` still runs the extension's version. Declare a method in the protocol when conformers should be able to customise it.

### 4.5 Closures and Capture Lists

A **closure** is a function value that can capture variables from the surrounding scope. Swift closures capture **variables by reference** unless you list them in a **capture list**, which copies the current value.

```swift
// A closure is a function value that can capture variables from its surroundings.
let fees = [499, 1_250, 99]
let sorted = fees.sorted { $0 > $1 }            // trailing closure, $0/$1 shorthand
print(sorted)

// Non-escaping (default): runs before the function returns, no heap allocation needed.
func measure(_ work: () -> Int) -> Int { work() }
print(measure { fees.reduce(0, +) })

// @escaping: stored and called later, so its captures must stay alive.
final class PaymentEvents {
    private var handlers: [() -> Void] = []
    func onComplete(_ handler: @escaping () -> Void) { handlers.append(handler) }
    func fire() { handlers.forEach { $0() } }
}
let events = PaymentEvents()

var attempt = 1
events.onComplete { print("by reference, attempt", attempt) }   // captures the variable
events.onComplete { [attempt] in print("by value, attempt", attempt) }  // copies it now
attempt = 3
events.fire()
```

Output:

```
[1250, 499, 99]
1848
by reference, attempt 3
by value, attempt 1
```

What happens internally:

* Closure parameters are **non-escaping** by default: they must run before the function returns, so their captured variables can stay on the stack.
* `@escaping` closures are stored for later. Captured variables are moved into a heap **context** that the closure retains.
* The first handler captured the variable `attempt`, so it sees `3`. The capture list `[attempt]` copied the value `1` when the closure was created.
* Capture lists also change reference strength: `[weak self]` and `[unowned self]`, covered next.

### 4.6 Error Handling

A function marked `throws` can exit by throwing an error instead of returning. Callers must write `try`, which makes every failure point visible in the code.

```swift
enum PaymentError: Error, Equatable {
    case insufficientFunds(shortByPaise: Int)
    case bankTimeout
    case invalidAmount
}

func debit(paise: Int, balance: Int) throws -> Int {
    guard paise > 0 else { throw PaymentError.invalidAmount }
    guard paise <= balance else {
        throw PaymentError.insufficientFunds(shortByPaise: paise - balance)
    }
    return balance - paise
}

// 1. do / try / catch with pattern matching
do {
    let left = try debit(paise: 50_000, balance: 30_000)
    print("left", left)
} catch PaymentError.insufficientFunds(let short) {
    print("short by", short)
} catch {
    print("other error:", error)
}

// 2. try? turns any error into nil (the reason is lost)
let maybe = try? debit(paise: -1, balance: 100)
print(maybe as Any)

// 3. Result stores success or failure as a value, e.g. to pass across callbacks
let result = Result { try debit(paise: 100, balance: 500) }
switch result {
case .success(let left): print("ok", left)
case .failure(let error): print("failed", error)
}

// 4. Typed throws (Swift 6): callers know the exact error type
func validate(vpa: String) throws(PaymentError) -> String {
    guard vpa.contains("@") else { throw .invalidAmount }
    return vpa
}
do {
    _ = try validate(vpa: "asha.upi")
} catch {
    print(error == .invalidAmount)   // `error` is PaymentError, not any Error
}
```

Output:

```
short by 20000
nil
ok 400
true
```

What happens internally:

* Swift errors are not exceptions with stack unwinding tables. A throwing function returns the error through a dedicated register, and the caller checks it — about as cheap as returning an extra value.
* `catch PaymentError.insufficientFunds(let short)` pattern-matches the error; a final bare `catch` binds `error`.
* `try?` maps any error to `nil`: convenient, but the reason is lost — avoid it for payments.
* `Result<Success, Failure>` stores the outcome as a value, which is useful for callbacks, caching or crossing into Objective-C.
* **Typed throws** (`throws(PaymentError)`, Swift 6+) tells callers the exact error type, so `catch` gets a `PaymentError` instead of `any Error`.

<!-- diagram: diagrams/09-error-handling.mmd -->
```mermaid
flowchart TB
    T["try debit(…)"] --> K["keep the error"]
    T --> Dr["drop the error"]
    K --> DC["do / catch<br/>by pattern"]
    K --> RE["Result<br/>as a value"]
    K --> RT["rethrow<br/>caller throws"]
    Dr --> TQ["try?<br/>becomes nil"]
    Dr --> TB["try!<br/>crash"]
```

> **Note:** `try!` crashes on error and `fatalError()` always crashes. Both have the same place as `!`: only where failure is truly impossible, such as loading a resource bundled with the app.

### 4.7 Memory Management with ARC

Every class instance has a **reference count**. Each **strong** reference adds one; when the count reaches zero, `deinit` runs and the memory is freed immediately — no collector pauses. [References](../../01-computer-science-foundations/06-references/README.md) explains strong, weak and reference counting in depth; here we focus on Swift's syntax and the classic mobile bug.

| Reference | Keeps object alive? | Type | When the object dies |
| --------- | ------------------- | ---- | -------------------- |
| `strong` (default) | Yes | `T` | — |
| `weak` | No | `T?` (must be `var`) | Becomes `nil` |
| `unowned` | No | `T` | Accessing it traps |

```swift
final class QuizTimer {
    var onTick: (() -> Void)?
    deinit { print("QuizTimer freed") }
}

final class QuizScreen {
    let timer = QuizTimer()
    var secondsLeft = 60
    init() {
        // Strong capture: screen → timer → closure → screen. A retain cycle.
        timer.onTick = { self.secondsLeft -= 1 }
    }
    deinit { print("QuizScreen freed") }
}

final class SafeQuizScreen {
    let timer = QuizTimer()
    var secondsLeft = 60
    init() {
        // Weak capture breaks the cycle; self becomes an Optional inside the closure.
        timer.onTick = { [weak self] in
            guard let self else { return }
            self.secondsLeft -= 1
        }
    }
    deinit { print("SafeQuizScreen freed") }
}

do { _ = QuizScreen() }        // prints nothing: both objects leak
print("--")
do { _ = SafeQuizScreen() }    // prints both deinit messages

// unowned: non-optional, but crashes if the object is already gone
final class Lesson { let title = "Optics"; deinit { print("Lesson freed") } }
final class Player {
    unowned let lesson: Lesson          // a player never outlives its lesson
    init(lesson: Lesson) { self.lesson = lesson }
}
let lesson = Lesson()
let player = Player(lesson: lesson)
print(player.lesson.title)
```

Output:

```
--
SafeQuizScreen freed
QuizTimer freed
Optics
```

What happens internally:

* `QuizScreen` owns `timer`, the timer owns its `onTick` closure, and the closure strongly captures `self`. That loop is a **retain cycle**: no count ever reaches zero, so neither `deinit` runs.
* `[weak self]` stores a weak reference instead. When the screen's last strong reference goes, the screen is freed, then the timer it owned.
* `unowned` is for references that must never outlive their target — here a player inside its lesson. It avoids the optional, but if the assumption is wrong the app crashes.

<!-- diagram: diagrams/10-retain-cycle.mmd -->
```mermaid
flowchart TB
    subgraph Leak["strong capture — leak"]
        S["QuizScreen"] -->|"strong"| T["QuizTimer"]
        T -->|"strong"| C["onTick closure"]
        C -->|"strong self"| S
    end
    subgraph Fix["[weak self] — freed"]
        S2["SafeQuizScreen"] -->|"strong"| T2["QuizTimer"]
        T2 -->|"strong"| C2["onTick closure"]
        C2 -.->|"weak"| S2
    end
    Leak ~~~ Fix
```

> **Clarification:** Not every closure needs `[weak self]`. A non-escaping closure (like `map`'s) can't create a cycle, and a closure that isn't stored by anything `self` owns won't either. The danger is an escaping closure stored — directly or indirectly — by the object it captures. Find leaks with Xcode's **Memory Graph Debugger** and the **Leaks** instrument in Instruments.

### 4.8 Swift Concurrency

Swift 5.5 introduced language-level concurrency. The core ideas:

| Feature | What it does |
| ------- | ------------ |
| `async` / `await` | An `async` function can **suspend** at each `await` without blocking its thread |
| `Task { … }` | Starts a new top-level unit of asynchronous work |
| `async let`, task groups | Start **child tasks** that run in parallel and are awaited before the parent finishes (**structured concurrency**) |
| `actor` | A reference type whose mutable state is accessed by one task at a time |
| `@MainActor` | A global actor representing the main thread; UI code runs here |
| `Sendable` | Marks types that are safe to share across concurrency domains |
| Cancellation | Cooperative: tasks check `Task.isCancelled` / `Task.checkCancellation()`; `Task.sleep` throws `CancellationError` |

```swift
struct Lesson: Sendable { let id: Int; let title: String }

// An actor protects its mutable state: one task at a time runs inside it.
actor DownloadTracker {
    private var finished: [Int] = []
    func markFinished(_ id: Int) { finished.append(id) }
    var count: Int { finished.count }
}

func fetchLesson(id: Int) async throws -> Lesson {
    try await Task.sleep(for: .milliseconds(10 * (4 - id)))   // simulated network
    return Lesson(id: id, title: "Lesson \(id)")
}

@main
struct App {
    static func main() async throws {
        // Sequential: each await suspends this task until the result is ready.
        let first = try await fetchLesson(id: 1)
        print("first:", first.title)

        // Parallel child tasks with async let
        async let a = fetchLesson(id: 2)
        async let b = fetchLesson(id: 3)
        let pair = try await [a, b]
        print("pair:", pair.map(\.id))

        // A task group for a dynamic number of children
        let tracker = DownloadTracker()
        let titles = try await withThrowingTaskGroup(of: Lesson.self) { group in
            for id in 1...3 { group.addTask { try await fetchLesson(id: id) } }
            var collected: [String] = []
            for try await lesson in group {        // completion order, not submission order
                await tracker.markFinished(lesson.id)   // hop onto the actor
                collected.append(lesson.title)
            }
            return collected.sorted()
        }
        print(titles, await tracker.count)

        // Cancellation is cooperative
        let task = Task { try await fetchLesson(id: 1) }
        task.cancel()
        do { _ = try await task.value } catch is CancellationError { print("cancelled") }
    }
}
```

Output:

```
first: Lesson 1
pair: [2, 3]
["Lesson 1", "Lesson 2", "Lesson 3"] 3
cancelled
```

What happens internally:

* Async functions run on a **cooperative thread pool** with roughly one thread per CPU core. At an `await`, the task's state is saved in a heap-allocated frame and the thread picks up other work; nothing blocks.
* `async let` starts child tasks immediately; `try await [a, b]` waits for both.
* In the task group, results arrive in **completion** order; sorting makes the output deterministic.
* `await tracker.markFinished(...)` is a hop onto the actor. If another task is inside the actor, this one waits in line — so `finished.append` never races.
* `task.cancel()` sets a flag. `Task.sleep` notices it and throws `CancellationError`. Code that never checks keeps running.

<!-- diagram: diagrams/11-actor-isolation.mmd -->
```mermaid
sequenceDiagram
    participant UI as MainActor UI
    participant T as Task
    participant A as DownloadTracker actor
    UI->>T: start load
    T->>T: await fetchLesson
    T->>A: await markFinished(1)
    Note over A: one caller at a time
    A-->>T: done
    T->>UI: update state
    Note over UI: UI updates on main thread
```

#### Swift 6 Data-Race Safety

In the **Swift 6 language mode**, the compiler proves at compile time that non-`Sendable` mutable state isn't shared between concurrent contexts. This code compiles in Swift 5 mode but is rejected in Swift 6 mode:

```swift
final class Cart { var items: [String] = [] }   // mutable class, not Sendable

func addInBackground(_ cart: Cart) {
    Task.detached {
        cart.items.append("course")              // Swift 6: compile-time error
    }
    cart.items.append("quiz")
}
```

The Swift 6.4 compiler reports:

```
error: passing closure as a 'sending' parameter risks causing data races between
code in the current isolation context and concurrent execution of the closure
```

Fixes, from best to worst: make `Cart` a struct (a value is copied, not shared), make it an `actor`, or mark it `@unchecked Sendable` and protect it with a lock yourself.

> **Note:** Version guide — `async`/`await`, actors and `Sendable`: Swift 5.5 (deployable to iOS 13+ with Xcode 13.2 or later). Strict data-race errors: Swift 6 language mode. `Task.sleep(for:)` with a `Duration` needs iOS 16 / macOS 13. Later Swift 6.x releases keep refining the defaults (for example, a setting to make code main-actor-isolated by default), so check your toolchain's release notes.

See [Concurrency Basics](../../01-computer-science-foundations/07-concurrency-basics/README.md) for threads, races and locks in general.

### 4.9 Interop with Objective-C and C

Swift imports C and Objective-C headers directly — through a **bridging header** in an app target, or a **module map** in a framework or package. No wrapper code is generated by hand.

The legacy header PayFlow wants to call:

```objc
#include <stdint.h>
#include <stddef.h>
#import <Foundation/Foundation.h>

// C: a legacy checksum routine
uint32_t pf_checksum(const uint8_t * _Nullable bytes, size_t length);

// Objective-C: a legacy fraud SDK
NS_ASSUME_NONNULL_BEGIN
@interface PFRiskEngine : NSObject
- (nullable NSString *)riskReasonForAmount:(NSInteger)paise;
- (void)scoreAmount:(NSInteger)paise completion:(void (^)(double score))completion;
@end
NS_ASSUME_NONNULL_END
```

Calling it from Swift:

```swift
import Foundation

// C function: Swift passes a buffer pointer for the duration of the closure
let payload = Array("txn_123|49900".utf8)
let sum = payload.withUnsafeBufferPointer { buf in
    pf_checksum(buf.baseAddress, buf.count)
}
print(sum)

// Objective-C class: `nullable` becomes String?, nonnull becomes String
let engine = PFRiskEngine()
print(engine.riskReason(forAmount: 500) ?? "no risk")
print(engine.riskReason(forAmount: 20_000_000) ?? "no risk")

// A completion-handler method is also imported as `async`
let score = await engine.scoreAmount(500)
print(score)

// Swift → Objective-C: @objc exposes members to the Objective-C runtime
@objc final class PFReceipt: NSObject {
    @objc let amountPaise: Int
    @objc init(amountPaise: Int) { self.amountPaise = amountPaise }
}
let r = PFReceipt(amountPaise: 49_900)
print(r.responds(to: #selector(getter: PFReceipt.amountPaise)))
```

Output:

```
1538034037
no risk
amount above limit
0.1
true
```

What happens internally:

* C functions are called directly with the C calling convention. Pointers become `UnsafePointer` types; `withUnsafeBufferPointer` lends the array's storage only for the closure's duration.
* Objective-C **nullability** annotations decide the Swift type: `nullable NSString *` → `String?`, nonnull → `String`. Without annotations, Swift imports `String!`.
* Objective-C names are translated to Swift style (`riskReasonForAmount:` → `riskReason(forAmount:)`), and a method whose last parameter is a completion block is also imported as an `async` function (Swift 5.5+).
* `@objc` on a Swift member registers it with the Objective-C runtime so Objective-C code, selectors and KVO can use it. Swift-only features — enums with associated values, generics, structs — can't cross that boundary.

> **Note:** Swift 5.9 added direct **C++ interoperability** (opt-in). Many teams still wrap C++ behind C or Objective-C++ (`.mm`) files, which is also how React Native's TurboModules reach Swift (§15).

### 4.10 SwiftUI's Language Features

SwiftUI looks like a special syntax, but it is ordinary Swift using two features any type can use.

A **property wrapper** moves the storage logic of a property into a reusable type. SwiftUI's `@State`, `@Binding` and `@Environment` are property wrappers. A **result builder** turns a block of statements into one value; SwiftUI's `@ViewBuilder` is one.

```swift
// A property wrapper moves get/set logic into a reusable type.
@propertyWrapper
struct Clamped {
    private var value: Int
    let range: ClosedRange<Int>
    init(wrappedValue: Int, _ range: ClosedRange<Int>) {
        self.range = range
        self.value = min(max(wrappedValue, range.lowerBound), range.upperBound)
    }
    var wrappedValue: Int {
        get { value }
        set { value = min(max(newValue, range.lowerBound), range.upperBound) }
    }
    var projectedValue: Bool { value == range.upperBound }   // accessed as $name
}

struct QuizSettings {
    @Clamped(1...50) var questionCount: Int = 10
}
var settings = QuizSettings()
settings.questionCount = 400
print(settings.questionCount, settings.$questionCount)   // 50 true

// A result builder turns a block of expressions into one value.
@resultBuilder
enum ReceiptBuilder {
    static func buildBlock(_ lines: [String]...) -> [String] { lines.flatMap { $0 } }
    static func buildExpression(_ line: String) -> [String] { [line] }
    static func buildOptional(_ lines: [String]?) -> [String] { lines ?? [] }
    static func buildEither(first lines: [String]) -> [String] { lines }
    static func buildEither(second lines: [String]) -> [String] { lines }
}

func receipt(@ReceiptBuilder _ content: () -> [String]) -> String {
    content().joined(separator: "\n")
}

let couponApplied = true
let method = "UPI"
print(receipt {
    "PayFlow receipt"
    "Amount: ₹499"
    if couponApplied { "Coupon: -₹50" }
    if method == "UPI" { "Paid via UPI" } else { "Paid via card" }
})
```

Output:

```
50 true
PayFlow receipt
Amount: ₹499
Coupon: -₹50
Paid via UPI
```

What happens internally:

* `@Clamped(1...50) var questionCount` makes the compiler generate a hidden stored property of type `Clamped`; `questionCount` reads and writes its `wrappedValue`, and `$questionCount` reads `projectedValue`. In SwiftUI, `$name` on `@State` gives a `Binding`.
* Inside `receipt { … }`, each expression goes through `buildExpression`, `if` without `else` through `buildOptional`, `if`/`else` through `buildEither`, and `buildBlock` combines them. SwiftUI's `VStack { Text(…); if x { Image(…) } }` is the same transformation, producing a nested generic view type.

> **Note:** Property wrappers arrived in Swift 5.1 and result builders were standardised in Swift 5.4. Swift 5.9 added **macros**; the `@Observable` macro (iOS 17+) generates observation code for a class, replacing `ObservableObject` + `@Published` in new code (§14).

### 4.11 Swift Package Manager

**Swift Package Manager (SPM)** is Swift's built-in build and dependency tool. A package is a folder with a `Package.swift` manifest — itself Swift code.

```swift
// swift-tools-version: 6.0
import PackageDescription

let package = Package(
    name: "PayFlowSDK",
    platforms: [.iOS(.v15), .macOS(.v12)],
    products: [
        .library(name: "PayFlowCore", targets: ["PayFlowCore"]),   // what apps import
        .library(name: "PayFlowUI", targets: ["PayFlowUI"]),
    ],
    targets: [
        .target(name: "PayFlowCore"),                              // pure Swift, no UI
        .target(name: "PayFlowUI", dependencies: ["PayFlowCore"]),
        .testTarget(name: "PayFlowCoreTests", dependencies: ["PayFlowCore"]),
    ]
)
```

What happens internally:

* Each **target** is a module: a unit of compilation and of access control. `PayFlowUI` must `import PayFlowCore` to use it.
* **Products** are what other packages and apps can depend on.
* Access levels control what crosses module boundaries: `private` (enclosing declaration), `fileprivate` (file), `internal` (module, the default), `package` (all modules in this package, Swift 5.9+), `public` (anyone) and `open` (anyone, and subclassable/overridable).
* `swift build` and `swift test` work from the command line; Xcode opens packages directly. The test target here uses **Swift Testing** (`@Test`, `#expect`), which ships with Swift 6 toolchains alongside XCTest.

<!-- diagram: diagrams/14-spm-modules.mmd -->
```mermaid
flowchart TB
    App["EduVerse / merchant app"] --> UI["PayFlowUI<br/>product + target"]
    App --> Core["PayFlowCore<br/>product + target"]
    UI --> Core
    Tests["PayFlowCoreTests"] -.->|"@testable"| Core
    Core --> Acc["public · package · internal · private"]
```

---

## 5. Swift Type Representation

How a value is laid out in memory explains most Swift performance advice.

```swift
import Foundation   // for class_getInstanceSize (Apple platforms)
struct Point { var x: Double; var y: Double }
final class Box { var value = 0 }
protocol Shape {}
extension Point: Shape {}

print(MemoryLayout<Int>.size)              // 8
print(MemoryLayout<Point>.size)            // 16 — stored inline, no header
print(MemoryLayout<Int?>.size)             // 9  — 8 bytes + 1 tag byte
print(MemoryLayout<Box>.size)              // 8  — just a pointer to the heap object
print(MemoryLayout<Box?>.size)             // 8  — nil uses the null pointer, no extra byte
print(MemoryLayout<any Shape>.size)        // 40 — existential container
print(MemoryLayout<String>.size)           // 16
print(MemoryLayout<[Int]>.size)            // 8  — pointer to a heap buffer
print(class_getInstanceSize(Box.self))     // 24 — 16-byte header + 8-byte Int
```

Measured on a 64-bit Apple Silicon Mac:

| Type | Size | Why |
| ---- | ---: | --- |
| `Int` | 8 B | One 64-bit word |
| `struct Point { Double, Double }` | 16 B | Fields stored inline, no header |
| `Int?` | 9 B | 8-byte payload + 1-byte tag (stride 16 in arrays) |
| `Box` (class) variable | 8 B | A pointer |
| `Box?` | 8 B | `nil` is the null pointer — no extra tag |
| `any Shape` | 40 B | Existential: 3-word inline buffer + type metadata + witness table |
| `String` | 16 B | Small strings (up to 15 UTF-8 bytes) inline; longer ones point to a heap buffer |
| `[Int]` | 8 B | Pointer to a COW heap buffer (count, capacity, elements) |
| `Box` heap object | 24 B | 16-byte header (metadata pointer + reference counts) + 8-byte `Int` |

<!-- diagram: diagrams/12-memory-layout.mmd -->
```mermaid
flowchart TB
    P["struct Point · 16 B<br/>x · y inline"] ~~~ O["Int? · 9 B<br/>8 B value + 1 B tag"]
    B["class Box variable · 8 B<br/>pointer"] --> H["heap object · 24 B<br/>metadata · refcount · value"]
    E["any Shape · 40 B<br/>3-word buffer · type · witness table"] ~~~ B
    P ~~~ B
```

Runtime caveats when comparing platforms:

* **JVM (Kotlin/Java):** every object, including a `data class`, lives on the heap with a header, and a variable holds a reference. Only primitives (`Int`, `Double`) are inline. Memory is reclaimed by a tracing garbage collector.
* **Dart VM:** all values are objects (small integers are tagged inline as an optimisation); there are no user-defined value types. Memory is reclaimed by a generational garbage collector.
* **Swift:** structs and enums are inline values; classes are ARC-managed heap objects. A value bigger than the existential's 3-word buffer is moved to the heap when boxed in `any P`.

> **Real hardware caveat:** Sizes are an implementation detail of the current compiler and 64-bit platforms. Use `MemoryLayout` to measure; never hard-code them.

---

## 6. Step-by-Step Execution

EduVerse's lesson list (the full code is in §14) loads lessons when the screen appears. Follow one load through the language features from §4.

<!-- diagram: diagrams/13-step-by-step.mmd -->
```mermaid
sequenceDiagram
    participant V as LessonListView
    participant M as Model @MainActor
    participant S as LessonService
    V->>M: .task → load(42)
    M->>M: state = .loading
    M->>S: await lessons(42)
    Note over M: main thread free
    S-->>M: [LessonSummary]
    M->>M: state = .loaded
    M-->>V: Observation re-renders
```

**Step 1:** SwiftUI creates `LessonListView`. Its `@State` property wrapper creates the `LessonListModel` once and keeps it alive (reference count 1) across re-renders of the view struct.

**Step 2:** The view appears, and the `.task(id:)` modifier starts a task bound to the view's lifetime. Because the model is `@MainActor`, `load(courseID:)` begins on the main thread and sets `state = .loading`. The `@Observable` macro records that the view read `state`, so it re-renders with a `ProgressView`.

**Step 3:** `try await service.lessons(courseID:)` calls a non-isolated async function. The model's task **suspends**; its frame is saved on the heap, and the main thread is free to scroll and animate.

**Step 4:** The service runs on the cooperative thread pool, decodes JSON into `[LessonSummary]` — an array of `Sendable` structs, so it can safely cross from the pool back to the main actor.

**Step 5:** The task resumes **on the main actor** (the compiler guarantees it, because `load` is main-actor-isolated) and sets `state = .loaded(lessons)`. The enum's associated value holds the array — no copy of the elements, just one more reference to the COW buffer.

**Step 6:** Observation notices `state` changed and SwiftUI re-runs `body`. The `switch` over `State` is exhaustive, so there is no "forgotten" case.

**Step 7:** The student navigates away mid-load. SwiftUI cancels the `.task`; the in-flight call throws (`Task.sleep` throws `CancellationError`, `URLSession` throws `URLError(.cancelled)`), the model's `guard !Task.isCancelled` leaves the state alone, and when the view's storage goes away the model's reference count drops to zero and it is freed.

---

## 7. Time Complexity

For a language, "complexity" means the cost of language operations — what work grows with the size of the data, and what is constant overhead.

| Operation | Cost | Why |
| --------- | ---: | --- |
| Assign / pass a struct of fixed size | O(1) | Copies a fixed number of bytes |
| Assign / pass an `Array`, `Dictionary`, `String` | O(1) | Copies one reference + retain (COW) |
| First mutation of a shared collection | O(n) | Copies all n elements into a new buffer |
| `retain` / `release` | O(1) | One atomic increment/decrement — but frequent ones add up |
| Static or vtable call | O(1) | Direct or one indirect jump |
| Call through `any P` | O(1) | Witness-table lookup; can't be inlined |
| `array.append` | O(1) amortised | Buffer doubles occasionally ([Dynamic Arrays](../../02-data-structures/02-dynamic-arrays/README.md)) |
| `string.count` | O(n) | Must walk the string to count grapheme clusters (user-visible characters) |
| `string[string.index(…, offsetBy: k)]` | O(k) | No random access by character position |
| `await` on an actor | O(1) | Enqueue + possible thread hop; waits if the actor is busy |

**Best case:** value types are specialised, inlined and kept in registers, with no ARC traffic — Swift performs like C.

**Worst case:** code that boxes everything in `any P`, creates classes in tight loops and accidentally triggers COW copies inside loops (for example, mutating a copy of an array instead of the original) does O(n) work per iteration and turns an O(n) loop into O(n²).

> **Clarification:** `String` is Unicode-correct: `count` counts **grapheme clusters** — what a user sees as one character. On the Swift 6.4 toolchain, `"नमस्ते"` has 3 characters, 6 Unicode scalars and 18 UTF-8 bytes, and the emoji `"👍🏽"` is 1 character made of 2 scalars. That correctness is why character indexing isn't O(1). Use the `utf8` view when you need byte-level speed.

---

## 8. Space Complexity

| Feature | Extra space | Notes |
| ------- | ----------: | ----- |
| Struct | Size of its fields | Inline; no header |
| Class instance | 16 B header + fields | Heap allocation, ARC-managed |
| `weak` reference | Side table per object (allocated on first weak ref) | Lets weak refs become `nil` safely |
| Escaping closure | Heap context for captured variables | Non-escaping closures can avoid it |
| `any P` existential | 40 B + heap box if the value exceeds 24 B | `some P` and generics avoid the box |
| Async function | Heap frame for state across `await` | Released when the task finishes |
| COW collections | Shared until mutation | Two "copies" cost one buffer until written |

Key consequences for mobile:

* An array of structs is one contiguous buffer, which is cache-friendly ([CPU Cache](../../01-computer-science-foundations/02-cpu-cache/README.md)); an array of class instances is a buffer of pointers to scattered heap objects.
* ARC frees memory as soon as the last reference goes, so peak memory stays close to live memory — no garbage waiting for a collector. The trade-off is leaks from cycles, which a tracing GC would have collected.
* Memory leaks in Swift are almost always retain cycles: closures capturing `self`, delegates declared `strong`, or timers and observers that are never invalidated.

---

## 9. Advantages and Risks

### Advantages

* **Safety by default:** no uninitialised variables, no implicit `nil`, bounds-checked arrays, exhaustive `switch`, and (in Swift 6 mode) compile-time data-race checks.
* **Performance:** native code, value types, generics specialisation, and deterministic memory release without GC pauses.
* **Expressiveness:** enums with associated values, protocol extensions, closures, result builders and macros keep code short.
* **Interop:** direct calls into decades of Objective-C and C code.
* **First-class Apple support:** SwiftUI, Swift Concurrency and new Apple frameworks are designed Swift-first.

### Risks

| Risk | How it bites | Mitigation |
| ---- | ------------ | ---------- |
| `!`, `try!`, `as!` | Crash on unexpected input | Lint rules; `guard let` / `as?` |
| Retain cycles | Screens and players never freed | `[weak self]`, Memory Graph Debugger, leak tests |
| Accidental COW copies | O(n) copy in a hot loop | Mutate in place; measure with Instruments |
| Existential overuse | Boxing and dynamic calls | Prefer generics / `some` in hot paths |
| Swift 6 migration | Many new concurrency errors | Migrate module by module; enable checks as warnings first |
| Long compile times | Complex type inference in big expressions | Add type annotations; split expressions |
| Binary SDK compatibility | Frameworks built with one compiler break others | Build with library evolution enabled (`BUILD_LIBRARY_FOR_DISTRIBUTION`) and ship XCFrameworks |

---

## Part II — Platform Examples

---

## 10. Swift vs Kotlin

Kotlin is the closest language to Swift. Most concepts map one-to-one; the differences are in the runtime.

```kotlin
// Kotlin equivalents of the Swift ideas in this chapter.
data class QuizScore(val points: Int)            // like a Swift struct, but still a heap reference

sealed interface LessonDownload {                // like a Swift enum with associated values
    data object NotStarted : LessonDownload
    data class Downloading(val progress: Double) : LessonDownload
    data class Finished(val fileUrl: String, val bytes: Long) : LessonDownload
}

fun label(state: LessonDownload): String = when (state) {   // exhaustive like Swift's switch
    LessonDownload.NotStarted -> "Download"
    is LessonDownload.Downloading -> "${(state.progress * 100).toInt()}%"
    is LessonDownload.Finished -> "Saved"
}

interface PaymentMethod {                        // interface default method ≈ protocol extension
    val id: String
    fun fee(amount: Int): Int
    fun total(amount: Int): Int = amount + fee(amount)
}
object Upi : PaymentMethod {
    override val id = "upi"
    override fun fee(amount: Int) = 0
}

fun main() {
    val phone: String? = null                    // Swift: let phone: String? = nil
    println(phone?.length ?: 0)                  // Swift: phone?.count ?? 0
    phone?.let { println("Call $it") }           // Swift: if let phone { ... }

    val a = QuizScore(10)
    val b = a.copy(points = 99)                  // explicit copy; `val b = a` would share
    println("${a.points} ${b.points}")

    println(label(LessonDownload.Downloading(0.42)))
    println(Upi.total(10_000))
}
```

Output:

```
0
10 99
42%
10000
```

| Concept | Swift | Kotlin |
| ------- | ----- | ------ |
| Missing values | `String?`, `if let`, `guard let`, `?.`, `??` | `String?`, `?.let`, `?.`, `?:` |
| Force unwrap | `x!` | `x!!` |
| Value types | `struct` — copied on assignment | None for user types (`value class` wraps one field); `data class` is a reference with `copy()` |
| Sum types | `enum` with associated values | `sealed interface` / `sealed class` |
| Interfaces | `protocol` + extensions | `interface` with default methods + extension functions |
| Async | `async`/`await`, `Task` | `suspend`, coroutines, `launch` |
| Structured concurrency | Task groups, `async let` | `coroutineScope`, `async` |
| Shared mutable state | `actor` | `Mutex`, single-threaded dispatcher, or `StateFlow` |
| UI thread | `@MainActor` | `Dispatchers.Main` |
| Memory | ARC — deterministic, leaks on cycles | Tracing GC — collects cycles, non-deterministic pauses |

What happens internally:

* `data class` gives Kotlin value-like equality and `copy`, but `val b = a` still shares one heap object. Swift's struct copy is real.
* `sealed interface` + `when` gives the same exhaustiveness check as Swift's `enum` + `switch`.
* In a Swift codebase a retain cycle is a leak; in Kotlin the GC collects it — but Android has its own leak shape: a long-lived object holding an `Activity` (found with LeakCanary).

> **Note:** **Kotlin Multiplatform** compiles shared Kotlin to a native framework that Swift imports through an Objective-C header. Kotlin classes appear as Swift classes, and `suspend` functions are exposed as completion-handler methods, which Swift can call as `async`. See [Kotlin Multiplatform](../../04-mobile-platform/kotlin-multiplatform/README.md).

---

## 11. Swift vs Dart

```dart
// Dart equivalents of the Swift ideas in this chapter (Dart 3).
sealed class LessonDownload {}                      // ≈ Swift enum with associated values
class NotStarted extends LessonDownload {}
class Downloading extends LessonDownload {
  Downloading(this.progress);
  final double progress;
}
class Finished extends LessonDownload {
  Finished(this.bytes);
  final int bytes;
}

String label(LessonDownload s) => switch (s) {      // exhaustive, like Swift's switch
      NotStarted() => 'Download',
      Downloading(:final progress) => '${(progress * 100).round()}%',
      Finished() => 'Saved',
    };

class QuizScore {                                   // every Dart object is a reference
  QuizScore(this.points);
  int points;
}

void main() {
  String? phone;                                    // Swift: var phone: String?
  print(phone?.length ?? 0);                        // Swift: phone?.count ?? 0
  if (phone case final p?) print('Call $p');        // Swift: if let phone { ... }

  final a = QuizScore(10);
  final b = a;                                      // shares the object (Swift struct would copy)
  b.points = 99;
  print('${a.points} ${b.points}');                 // 99 99

  final (name, score) = ('Asha', 91);               // records are immutable values
  print('$name $score');
  print(label(Downloading(0.42)));
}
```

Output:

```
0
99 99
Asha 91
42%
```

| Concept | Swift | Dart 3 |
| ------- | ----- | ------ |
| Null safety | `String?`, sound | `String?`, sound |
| Unwrap patterns | `if let x`, `guard let` | `if (x case final p?)`, flow analysis promotion, `!` |
| Value types | `struct`, `enum` | None; every object is a reference. Records are immutable |
| Sum types | `enum` with associated values | `sealed class` + `switch` expression |
| Concurrency | Shared memory, protected by actors | **Isolates**: separate heaps, communicate by messages |
| Async | `async`/`await` on a thread pool | `async`/`await` on a single-threaded event loop per isolate |
| Memory | ARC | Generational GC |

What happens internally:

* In Dart, `final b = a` shares the object, exactly like a Swift class. Dart has no equivalent of a Swift struct, so immutability (final fields, records) is how Dart code avoids shared-state bugs.
* Dart's `async` code never runs in parallel inside one isolate, so data races are impossible there by construction; Swift achieves similar safety with actors and compile-time checks while still using multiple threads.

---

## 12. Swift and Android

A platform team often ships the same feature on both platforms. Here is the Android twin of the Swift `LessonListModel` from §14, using real Jetpack APIs.

```kotlin
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch

data class LessonSummary(val id: Int, val title: String)

interface LessonService {
    suspend fun lessons(courseId: Int): List<LessonSummary>   // Swift: async throws
}

/** Android twin of the Swift `@MainActor @Observable` LessonListModel. */
class LessonListViewModel(private val service: LessonService) : ViewModel() {
    sealed interface State {
        data object Loading : State
        data class Loaded(val lessons: List<LessonSummary>) : State
        data class Failed(val message: String) : State
    }

    private val _state = MutableStateFlow<State>(State.Loading)
    val state: StateFlow<State> = _state.asStateFlow()

    /** Launched in viewModelScope: cancelled automatically when the ViewModel is cleared. */
    fun load(courseId: Int) {
        viewModelScope.launch {                   // Dispatchers.Main.immediate ≈ @MainActor
            _state.value = State.Loading
            try {
                _state.value = State.Loaded(service.lessons(courseId))
            } catch (e: CancellationException) {
                throw e                           // never swallow cancellation
            } catch (e: Exception) {
                _state.value = State.Failed(e.message ?: "error")
            }
        }
    }
}
```

| Swift / iOS | Kotlin / Android |
| ----------- | ---------------- |
| `@MainActor @Observable final class` | `ViewModel` + `StateFlow` |
| `enum State` with associated values | `sealed interface State` |
| `.task(id:)` cancels when the view disappears | `viewModelScope` cancels in `onCleared()` |
| `catch is CancellationError` | Rethrow `CancellationException` |
| `async throws` | `suspend` + exceptions |
| `Sendable` checked by the compiler | No compile-time race checks; rely on dispatchers and immutability |

What happens internally:

* `viewModelScope.launch` starts a coroutine on `Dispatchers.Main.immediate` — the Android counterpart of starting a task on the main actor.
* Both platforms suspend at the network call without blocking the UI thread and resume on it afterwards.
* The key difference is lifetime: Swift frees the model when its last reference goes; Android keeps the `ViewModel` across configuration changes (rotation) and the GC reclaims it later.

---

## 13. Swift and Flutter

Flutter apps call iOS APIs through **platform channels**. The Dart side sends a message; Swift handles it in the iOS host app.

Swift side (`ios/Runner/AppDelegate.swift`):

```swift
import Flutter
import UIKit

/// Native Swift service the Flutter UI calls through a platform channel.
struct DeviceSecurity {
    func isPasscodeSet() -> Bool {
        // A real app would use LocalAuthentication's LAContext here.
        true
    }
}

@main
@objc class AppDelegate: FlutterAppDelegate {
    private let security = DeviceSecurity()

    override func application(
        _ application: UIApplication,
        didFinishLaunchingWithOptions launchOptions: [UIApplication.LaunchOptionsKey: Any]?
    ) -> Bool {
        let controller = window?.rootViewController as? FlutterViewController
        if let messenger = controller?.binaryMessenger {
            let channel = FlutterMethodChannel(name: "payflow/security", binaryMessenger: messenger)
            channel.setMethodCallHandler { [weak self] call, result in   // called on the main thread
                guard let self else { return }
                switch call.method {
                case "isPasscodeSet":
                    result(self.security.isPasscodeSet())                // Bool → Dart bool
                default:
                    result(FlutterMethodNotImplemented)
                }
            }
        }
        GeneratedPluginRegistrant.register(with: self)
        return super.application(application, didFinishLaunchingWithOptions: launchOptions)
    }
}
```

Dart side:

```dart
import 'package:flutter/services.dart';

/// Dart side of the `payflow/security` channel implemented in Swift.
class DeviceSecurity {
  static const _channel = MethodChannel('payflow/security');

  Future<bool> isPasscodeSet() async {
    try {
      return await _channel.invokeMethod<bool>('isPasscodeSet') ?? false;
    } on MissingPluginException {
      return false;            // e.g. running on a platform without the Swift handler
    }
  }
}
```

What happens internally:

* `invokeMethod` encodes the method name and arguments with the standard message codec and sends them over the binary messenger to the iOS host.
* The Swift handler runs on the iOS main thread and replies with `result(...)`. A Swift `Bool` arrives as a Dart `bool`; `FlutterMethodNotImplemented` becomes `MissingPluginException`.
* `[weak self]` keeps the channel's stored closure from extending the app delegate's lifetime — the same capture rule as §4.7.
* Two heaps are involved: Dart objects live in the Dart VM heap (GC), Swift objects in the native heap (ARC). Only encoded messages cross between them. Type-safe code generators such as Pigeon produce both sides from one definition.

---

## 14. iOS Example

The EduVerse lesson list in SwiftUI and UIKit, using `@MainActor`, `@Observable` (iOS 17+), structured cancellation and `[weak self]`.

```swift
import SwiftUI
import Observation
import UIKit

struct LessonSummary: Identifiable, Sendable, Decodable {
    let id: Int
    let title: String
}

protocol LessonService: Sendable {
    func lessons(courseID: Int) async throws -> [LessonSummary]
}

@MainActor
@Observable
final class LessonListModel {
    enum State { case loading, loaded([LessonSummary]), failed(String) }

    private(set) var state: State = .loading
    private let service: any LessonService

    init(service: any LessonService) { self.service = service }

    func load(courseID: Int) async {
        state = .loading
        do {
            let lessons = try await service.lessons(courseID: courseID)  // runs off the main actor
            state = .loaded(lessons)                                     // back on the main actor
        } catch {
            // Cancelled because the view went away? Leave the state alone.
            // (URLSession throws URLError(.cancelled), not CancellationError, so check the task.)
            guard !Task.isCancelled else { return }
            state = .failed(error.localizedDescription)
        }
    }
}

struct LessonListView: View {
    @State private var model: LessonListModel
    let courseID: Int

    init(service: any LessonService, courseID: Int) {
        _model = State(initialValue: LessonListModel(service: service))
        self.courseID = courseID
    }

    var body: some View {
        Group {
            switch model.state {
            case .loading: ProgressView()
            case .loaded(let lessons): List(lessons) { Text($0.title) }
            case .failed(let message): Text(message).foregroundStyle(.red)
            }
        }
        .task(id: courseID) { await model.load(courseID: courseID) }  // cancelled when the view goes away
    }
}

// UIKit: the same model driven from a view controller
final class LessonListViewController: UIViewController {
    private let model: LessonListModel
    private var loadTask: Task<Void, Never>?

    init(model: LessonListModel) {
        self.model = model
        super.init(nibName: nil, bundle: nil)
    }
    required init?(coder: NSCoder) { fatalError("not used") }

    override func viewDidAppear(_ animated: Bool) {
        super.viewDidAppear(animated)
        loadTask = Task { [weak self] in
            await self?.model.load(courseID: 42)
            self?.render()
        }
    }

    override func viewDidDisappear(_ animated: Bool) {
        super.viewDidDisappear(animated)
        loadTask?.cancel()                       // stop work the user no longer needs
    }

    private func render() {
        if case .loaded(let lessons) = model.state { title = "\(lessons.count) lessons" }
    }
}
```

What happens internally:

* `@MainActor` on the class makes every property and method main-actor-isolated, so UI state can only be changed on the main thread — checked at compile time.
* `@Observable` (a Swift 5.9 macro) rewrites the stored properties to record reads and notify on writes; SwiftUI re-renders only views that read `state`.
* `LessonSummary` is a `Sendable` struct, so the array can safely cross from the service's concurrency domain back to the main actor.
* In UIKit there is no `.task` modifier, so the view controller stores the `Task` and cancels it in `viewDidDisappear`. `[weak self]` stops the task from keeping a dismissed controller alive until the network call returns.

> **Note:** For iOS 13–16, use `ObservableObject` with `@Published` properties and `@StateObject` in the view instead of `@Observable` and `@State`. Profile leaks with the Memory Graph Debugger and main-thread hangs with Instruments' Time Profiler and Hangs instrument.

---

## 15. Swift and React Native

React Native's New Architecture calls native code through **TurboModules** over JSI (the JavaScript Interface, a C++ API). The TypeScript spec defines the module, Codegen generates C++/Objective-C++ glue, and that glue can call Swift.

TypeScript spec (`NativePaySecurity.ts`):

```ts
import type { TurboModule } from 'react-native';
import { TurboModuleRegistry } from 'react-native';

// Codegen spec: the native iOS side implements this in Swift (behind a thin Objective-C++ shim).
export interface Spec extends TurboModule {
  riskScore(amountPaise: number): Promise<number>;
  readonly getConstants: () => { sdkVersion: string };
}

export default TurboModuleRegistry.getEnforcing<Spec>('PaySecurity');
```

Swift implementation called by the module's Objective-C++ shim:

```swift
import Foundation

enum RiskError: Error { case invalidAmount }

/// Swift implementation called by the module's Objective-C++ (.mm) TurboModule shim.
/// TurboModule glue is C++/Objective-C++, so Swift exposes an @objc surface it can call.
@objc(PaySecurityImpl)
public final class PaySecurityImpl: NSObject {
    @objc public static let sdkVersion = "2.4.0"

    /// Completion-handler shape so Objective-C++ can resolve or reject the JS Promise.
    @objc public func riskScore(amountPaise: Double,
                                completion: @escaping @Sendable (NSNumber?, NSError?) -> Void) {
        Task {
            do {
                let score = try await Self.score(paise: Int64(amountPaise))
                completion(NSNumber(value: score), nil)
            } catch {
                completion(nil, error as NSError)
            }
        }
    }

    private static func score(paise: Int64) async throws -> Double {
        guard paise > 0 else { throw RiskError.invalidAmount }
        return paise > 10_000_000 ? 0.9 : 0.1
    }
}
```

TypeScript features next to their Swift equivalents:

```ts
// TypeScript equivalents of Swift ideas.
type LessonDownload =                                   // ≈ Swift enum with associated values
  | { kind: 'notStarted' }
  | { kind: 'downloading'; progress: number }
  | { kind: 'finished'; bytes: number };

export function label(s: LessonDownload): string {
  switch (s.kind) {
    case 'notStarted': return 'Download';
    case 'downloading': return `${Math.round(s.progress * 100)}%`;
    case 'finished': return 'Saved';
    default: {
      const unreachable: never = s;                     // exhaustiveness check, like Swift's switch
      return unreachable;
    }
  }
}

type Student = { name: string; guardianPhone?: string };
export const digits = (s?: Student): number => s?.guardianPhone?.length ?? 0;   // Swift: s?.guardianPhone?.count ?? 0

// Structural typing: any object with the right shape fits. Swift needs an explicit `: PaymentMethod`.
interface PaymentMethod { id: string; fee(amountPaise: number): number }
export const upi: PaymentMethod = { id: 'upi', fee: () => 0 };
```

What happens internally:

* At startup the TurboModule is loaded lazily when JS first calls `getEnforcing('PaySecurity')`. A JS call goes through JSI into C++, then into the Objective-C++ module class, which calls the Swift `@objc` method.
* The Swift method runs work in a `Task` and calls the completion handler; the Objective-C++ shim resolves or rejects the JS `Promise`.
* The **JS heap** (Hermes, garbage-collected) and the **native heap** (Swift objects, ARC) are separate. JS objects are converted at the boundary; holding large native objects from JS keeps them alive until the JS GC releases the handle.
* TypeScript is **structurally** typed — any object of the right shape matches an interface — while Swift is **nominally** typed: a type conforms only if it declares `: PaymentMethod`.

> **Note:** Expo Modules offer a Swift-only module API that avoids writing Objective-C++. Which approach a team uses depends on whether it uses Expo.

---

## 16. FinTech Example

PayFlow's payment core: exact money, explicit states, typed errors and an actor that makes retries idempotent.

```swift
import Foundation

/// Money in minor units (paise). Never use Double for money.
struct Money: Sendable, Hashable, CustomStringConvertible {
    let paise: Int64
    var description: String {
        "₹\(paise / 100).\(String(format: "%02d", paise % 100))"
    }
    static func + (l: Money, r: Money) -> Money { Money(paise: l.paise + r.paise) }
}

enum PaymentState: Sendable {
    case created
    case processing(attempt: Int)
    case succeeded(transactionID: String)
    case failed(PaymentFailure)
}

enum PaymentFailure: Error, Sendable {
    case declined(code: String)   // permanent: don't retry
    case timeout                  // transient: safe to retry with the same key
}

protocol PaymentGateway: Sendable {
    func charge(_ amount: Money, idempotencyKey: String) async throws(PaymentFailure) -> String
}

/// Serialises payment attempts so a double tap can't create two charges.
actor PaymentCoordinator {
    private let gateway: any PaymentGateway
    private var results: [String: PaymentState] = [:]   // keyed by idempotency key

    init(gateway: any PaymentGateway) { self.gateway = gateway }

    func pay(_ amount: Money, key: String, maxAttempts: Int = 3) async -> PaymentState {
        if let done = results[key], case .succeeded = done { return done }   // replay, no new charge
        var attempt = 1
        while true {
            results[key] = .processing(attempt: attempt)
            do {
                let txn = try await gateway.charge(amount, idempotencyKey: key)
                results[key] = .succeeded(transactionID: txn)
                return .succeeded(transactionID: txn)
            } catch .timeout where attempt < maxAttempts {
                attempt += 1                                    // same key → server deduplicates
            } catch {
                results[key] = .failed(error)
                return .failed(error)
            }
        }
    }
}

/// Test double: times out once, then succeeds.
actor FlakyGateway: PaymentGateway {
    private var calls = 0
    func charge(_ amount: Money, idempotencyKey: String) async throws(PaymentFailure) -> String {
        calls += 1
        if calls == 1 { throw .timeout }
        return "txn_\(idempotencyKey)_\(calls)"
    }
}

@main
struct Demo {
    static func main() async {
        let order = Money(paise: 49_900) + Money(paise: 1_250)
        print(order)                                        // ₹511.50
        let coordinator = PaymentCoordinator(gateway: FlakyGateway())
        print(await coordinator.pay(order, key: "ord_7"))   // succeeded on attempt 2
        print(await coordinator.pay(order, key: "ord_7"))   // replayed, no third call
    }
}
```

Output:

```
₹511.50
succeeded(transactionID: "txn_ord_7_2")
succeeded(transactionID: "txn_ord_7_2")
```

What happens internally:

* `Money` stores **paise** in an `Int64`. Binary floating point can't represent 0.1 exactly, so `Double` money drifts; integer minor units never do. (The `description` here assumes non-negative amounts.)
* `PaymentState` makes impossible states unrepresentable: a payment can't be both `succeeded` and `failed`, and a `transactionID` exists only in `.succeeded`.
* `throws(PaymentFailure)` lets `catch .timeout where attempt < maxAttempts` match without casting. Timeouts retry with the **same idempotency key**, so the server can deduplicate.
* Because `PaymentCoordinator` is an actor, two taps on "Pay" queue up instead of racing. The second call sees the recorded success and returns it without contacting the gateway.

> **Note:** Code inside an actor can suspend at `await`, and other calls may run in between (**actor reentrancy**). Check state again after each `await` before acting on it — here, by writing `results[key]` before each attempt.

---

## 17. EdTech Example

EduVerse downloads a course for offline use, at most two files at a time so it doesn't saturate a student's connection.

```swift
struct LessonFile: Sendable { let id: Int; let megabytes: Int }

actor ProgressStore {
    private(set) var savedMB = 0
    private(set) var completed: [Int] = []
    func record(_ file: LessonFile) {
        savedMB += file.megabytes
        completed.append(file.id)
    }
}

func download(_ file: LessonFile) async throws -> LessonFile {
    try Task.checkCancellation()                       // stop early if the user cancelled
    try await Task.sleep(for: .milliseconds(file.megabytes))
    return file
}

/// Downloads a course for offline use, at most `limit` files at a time.
func downloadCourse(_ files: [LessonFile], limit: Int, store: ProgressStore) async throws {
    try await withThrowingTaskGroup(of: LessonFile.self) { group in
        var pending = files[...]
        for _ in 0..<min(limit, pending.count) {            // start the first `limit` downloads
            let next = pending.removeFirst()
            group.addTask { try await download(next) }
        }
        while let done = try await group.next() {           // each finish frees one slot
            await store.record(done)
            if let next = pending.popFirst() {
                group.addTask { try await download(next) }
            }
        }
    }
}

@main
struct Demo {
    static func main() async throws {
        let files = (1...6).map { LessonFile(id: $0, megabytes: 10 * $0) }
        let store = ProgressStore()
        try await downloadCourse(files, limit: 2, store: store)
        print(await store.savedMB, await store.completed.sorted())   // 210 [1, 2, 3, 4, 5, 6]
    }
}
```

Output:

```
210 [1, 2, 3, 4, 5, 6]
```

What happens internally:

* The task group starts two child tasks; each time one finishes, `group.next()` returns it and the loop starts the next file. This is a **sliding window** that keeps exactly two downloads in flight.
* Cancelling the parent (the student leaves the screen) cancels every child; `Task.checkCancellation()` and `Task.sleep` throw, and the group rethrows.
* `ProgressStore` is an actor, so progress updates from concurrent downloads never race.
* For downloads that must continue in the background after the app is suspended, use a background `URLSession`; task groups only run while the process is running.

---

## 18. AI Example

EduVerse's AI tutor streams its answer token by token, and stops the network work when the student stops reading.

```swift
/// Streams an AI tutor's answer token by token.
func tutorAnswer(to question: String) -> AsyncThrowingStream<String, Error> {
    AsyncThrowingStream { continuation in
        let producer = Task {
            let tokens = ["Photosynthesis ", "turns ", "light ", "into ", "sugar."]
            for token in tokens {
                try await Task.sleep(for: .milliseconds(20))   // simulated network chunk
                continuation.yield(token)
            }
            continuation.finish()
        }
        // Runs when the consumer stops listening: cancel the network work too.
        continuation.onTermination = { _ in producer.cancel() }
    }
}

@MainActor
final class ChatModel {
    private(set) var transcript = ""
    func ask(_ question: String, maxTokens: Int) async throws {
        var received = 0
        for try await token in tutorAnswer(to: question) {   // resumes on the main actor
            transcript += token
            received += 1
            if received == maxTokens { break }               // break → onTermination → cancel
        }
    }
}

@main
struct Demo {
    @MainActor
    static func main() async throws {
        let full = ChatModel()
        try await full.ask("What is photosynthesis?", maxTokens: 100)
        print(full.transcript)
        let short = ChatModel()
        try await short.ask("What is photosynthesis?", maxTokens: 2)
        print(short.transcript)
    }
}
```

Output:

```
Photosynthesis turns light into sugar.
Photosynthesis turns 
```

What happens internally:

* `AsyncThrowingStream` adapts a producer (here a task; in production a streaming HTTP response) into an `AsyncSequence` that `for try await` can consume.
* `ChatModel` is `@MainActor`, so each token is appended on the main thread and the UI can update incrementally.
* `break` ends the loop, which terminates the stream; `onTermination` cancels the producer task. Without it, the model would keep downloading (and billing) tokens nobody sees.
* The same pattern wraps on-device inference that produces tokens one at a time.

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing an iOS app that shares logic with Android, you would weigh Kotlin Multiplatform or C++ cores against native Swift, and keep the Swift API surface idiomatic either way. |
| **Stripe** | If designing an iOS payments SDK, you would expose Swift-first `async` APIs with enums for payment states, plus a thin `@objc` layer for Objective-C hosts. |
| **Razorpay** | If designing a checkout SDK used by Flutter and React Native apps, you would implement the core once in Swift and wrap it with platform-channel and TurboModule shims. |
| **PhonePe** | If designing a UPI flow, you would model each transaction state as an enum with associated values and serialise state changes through an actor. |
| **Juspay** | If designing a payment orchestration SDK, you would ship it as an XCFramework built with library evolution so merchants on newer compilers can still link it. |
| **Physics Wallah** | If designing offline lecture downloads, you would use task groups with bounded concurrency for foreground downloads and background `URLSession` for long ones. |
| **Teachmint** | If designing a live-class screen, you would audit every stored closure for `[weak self]` and add leak checks to UI tests. |

---

## 20. Architecture Insight

A Staff Engineer treats the language's rules as architecture tools: value types for data, actors for shared state, protocols for seams, and modules for boundaries.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Data modelling | Structs + enums — copies, no shared mutation | Classes — identity, shared state, inheritance |
| Abstraction | Generics / `some` — fast, specialised | `any` — flexible, mixed collections, boxing |
| Shared state | Actors — compiler-checked, async access | Locks — synchronous, manual discipline |
| Errors | Typed throws — precise, rigid API | `any Error` — flexible, less precise |
| SDK surface | Swift-first — idiomatic, rich types | `@objc`-compatible — reaches more hosts |
| Concurrency mode | Swift 6 — races are compile errors | Swift 5 mode — faster migration, runtime risk |

How experienced teams apply this:

* **Default to structs and enums** for models and state; reserve classes for identity and lifecycle (view models, coordinators, caches).
* **Mark UI-facing types `@MainActor`** and keep model types `Sendable`, so the compiler enforces the threading model.
* **Split code into packages** (`Core`, `Networking`, `UI`, `Feature*`) so build times stay low and access control enforces boundaries; use `package` for cross-module internals.
* **Migrate to Swift 6 bottom-up**: leaf modules first, with strict concurrency checking enabled as warnings before switching the language mode.
* **Ban force-unwraps in SDK code** with a linter, because an SDK crash is the host app's crash.

Experienced engineers ask:

> "Is this a value or an identity — and which actor owns it?"

---

## 21. Design Decision Lab

**Scenario:** PayFlow is building version 3 of its iOS SDK. Merchants integrate it from Swift apps, a few legacy Objective-C apps, and Flutter and React Native apps via wrapper plugins.

**Should the team:**

* **Option A** — Design the public API as `@objc` `NSObject` subclasses with completion handlers, so every host can call it directly?
* **Option B** — Design a Swift-first API (`async` functions, `Sendable` structs, enums with associated values, typed errors) and add a thin `@objc` shim for Objective-C, Flutter and React Native wrappers?

<!-- diagram: diagrams/15-sdk-decision.mmd -->
```mermaid
flowchart TB
    Start["PayFlow iOS SDK<br/>public API"] --> A
    Start --> B
    subgraph A["Option A — @objc classes + callbacks"]
        A1["works from Obj-C"] --> A2["no enums with payloads<br/>no async, no Sendable"]
    end
    subgraph B["Option B — Swift-first + @objc shim"]
        B1["async, enums, value types"] --> B2["small shim for<br/>Obj-C and RN hosts"]
    end
    A ~~~ B
    B --> Pick["Choose B"]
```

**Discussion:** Option A reaches every host with one API, but it gives up most of what makes Swift safe. Objective-C can't see enums with associated values, so payment states become integer codes plus optional fields that can contradict each other. Completion handlers can be called twice or never, and nothing checks thread-safety. Swift merchants — the majority — get an API that feels foreign.

Option B gives Swift merchants compile-time guarantees: exhaustive `switch` over payment states, `async` calls that can't "forget" to complete, and `Sendable` models that are safe across threads. The `@objc` shim is small, mechanical code that converts states to Objective-C-friendly shapes; the Flutter and React Native wrappers call that shim anyway (§13, §15). The cost is maintaining two surfaces and testing the shim.

Production SDKs usually choose **Option B**: a Swift-first core with a thin compatibility layer, distributed as an XCFramework built with library evolution so it survives compiler upgrades.

---

## Further Study

| Resource | Description |
| -------- | ----------- |
| [Interview Questions](./interview.md) | 18 questions with model answers |
| [Homework](./homework.md) | 5 exercises with solutions |
| [Revision Sheet](./revision.md) | One-page concept summary |
| [Cheat Sheet](./cheatsheet.md) | Quick-reference tables |
| [References](../../01-computer-science-foundations/06-references/README.md) | Strong, weak and reference counting in depth |
| [iOS](../../04-mobile-platform/ios/README.md) | The iOS platform: app lifecycle, UIKit and SwiftUI |
| *The Swift Programming Language* (swift.org) | The official language guide and reference |
| Swift Evolution proposals (github.com/swiftlang/swift-evolution) | Design rationale for every language feature |

---

## Chapter Summary

* Swift compiles ahead of time to native code and manages memory with ARC: no VM, no GC pauses, but retain cycles leak.
* Optionals make missing values explicit; prefer `guard let`, `if let`, `?.` and `??`, and keep `!` out of production paths.
* Structs and enums are values (copied, with copy-on-write for collections); classes and actors are references with identity.
* Protocols with extensions, generics, associated types, `some` and `any` are the main abstraction tools — generics and `some` are faster, `any` is more flexible.
* Closures capture variables by reference; capture lists copy values and choose `weak` or `unowned` to break cycles.
* Errors are typed values thrown through `throws`, handled with `do`/`catch`, `try?`, `Result` or typed throws.
* `async`/`await`, structured concurrency, actors, `Sendable` and `@MainActor` make concurrency explicit; Swift 6 mode turns data races into compile errors.
* Swift interoperates directly with Objective-C and C, and SwiftUI is built from ordinary language features: result builders, property wrappers and macros.

**Next chapters:** [Memory Fundamentals](../../01-computer-science-foundations/01-memory-fundamentals/README.md) · [References](../../01-computer-science-foundations/06-references/README.md) · [Concurrency Basics](../../01-computer-science-foundations/07-concurrency-basics/README.md)
