# Dart

> **Volume 0 – Languages**
>
> *"Dart is the language Flutter speaks: typed like Kotlin, single-threaded like JavaScript, compiled like Swift."*

---

## 1. Introduction

Priya is an Android engineer who has just joined the EduVerse Flutter team. Her first pull request adds a "download this lesson" button. It passes code review, and then the crash reports arrive.

* `LateInitializationError: Field 'lesson' has not been initialized.` She had marked a field `late` because the compiler complained it might be null.
* The screen froze for 900 ms on low-end phones. She had decoded a 6 MB JSON lesson file inside an `async` function and assumed `async` meant "in the background".
* A tap on "Download" sometimes did nothing. A `Future` was started and never awaited, so its error vanished.

None of these are Flutter bugs. They are **Dart** bugs: misunderstandings of null safety, the event loop and futures. Every one of them would have been caught by a reviewer who knew the language well.

**Dart** is a general-purpose, object-oriented, statically typed programming language created at Google. It is the language of **Flutter**, Google's UI toolkit for building Android, iOS, web and desktop apps from one codebase. If you build or review Flutter code, if you write a Flutter plugin for a PayFlow SDK, or if you interview for a mobile platform role, you need Dart at the level of its runtime, not only its syntax.

This chapter is a primer to read **before Volume 1**. It teaches Dart from first principles, always through the mobile lens: what each feature costs on a phone, and how it compares with Kotlin, Swift and TypeScript.

<!-- diagram: diagrams/01-where-dart-runs.mmd -->
```mermaid
flowchart TB
    S["Dart source"] --> CFE["Common front end<br/>parse · type-check"]
    CFE --> JIT["Dart VM · JIT<br/>debug builds, hot reload"]
    CFE --> AOT["AOT machine code<br/>Android and iOS release"]
    JIT ~~~ JS["JavaScript / Wasm<br/>Flutter web"]
    AOT ~~~ EXE["native executables<br/>CLIs, servers"]
    CFE --> JS
    CFE --> EXE
```

> **Note:** Code in this chapter targets **Dart 3** (the version Flutter has shipped since 2023). Features that need a later minor version say so. All runnable snippets were checked with `dart run`, and Flutter snippets with `flutter analyze`.

### Learning Objectives

After completing this chapter, you will be able to:

* Write idiomatic Dart: `var`, `final`, `const`, type inference, functions, closures and collection literals.
* Use sound null safety correctly: `?`, `!`, `??`, `late` and flow analysis.
* Model data with classes, mixins, extension methods, enhanced enums, sealed classes, records and patterns.
* Explain Dart's concurrency model: the event loop, microtasks, `Future`, `Stream` and isolates.
* Explain JIT vs AOT compilation, hot reload, platform channels and FFI.
* Configure a package with `pubspec.yaml` and `analysis_options.yaml`.
* Compare Dart with Kotlin, Swift and TypeScript, and avoid the classic interview pitfalls.

---

## 2. Why Was Dart Invented?

### The Original Problem: Large Web Apps in JavaScript

Dart was announced by Google in **2011**. Its designers, Lars Bak and Kasper Lund, had built the V8 JavaScript engine. They wanted a language for large web applications that was easier to structure, tool and optimize than the JavaScript of that time: classes, a real module system, optional types and a fast VM.

Dart never replaced JavaScript in browsers. It compiled *to* JavaScript instead, and found a smaller following.

### The Second Life: Flutter

When the Flutter team looked for a language, Dart offered an unusual combination:

| Need of a UI toolkit | What Dart offered |
| -------------------- | ----------------- |
| Instant edit-and-see during development | A **JIT** (just-in-time) VM that can swap code while the app runs: **hot reload** |
| Fast startup and smooth frames in release | An **AOT** (ahead-of-time) compiler that produces native ARM code |
| Millions of short-lived widget objects | A generational garbage collector with very cheap allocation |
| No UI freezes caused by locks | **Isolates**: no shared mutable memory between threads, so no locks in app code |
| One team owns language, VM and toolkit | Both lived at Google and could evolve together |

> **Clarification:** "Hot reload" and "fast release builds" usually pull in opposite directions. Interpreted or JIT languages give fast iteration; AOT-compiled languages give fast startup. Dart supports both modes from one compiler front end, which is a big reason Flutter chose it.

### How the Language Grew Up

<!-- diagram: diagrams/02-dart-history.mmd -->
```mermaid
flowchart TB
    A["2011 · Dart announced<br/>web language, optional types"] --> B["2013 · Dart 1.0"]
    B --> C["2018 · Dart 2<br/>sound type system"]
    C --> D["2018 · Flutter 1.0<br/>Dart becomes a mobile language"]
    D --> E["2021 · Dart 2.12<br/>sound null safety, opt-in"]
    E --> F["2023 · Dart 3<br/>null safety required, records,<br/>patterns, sealed classes"]
    F --> G["Dart 3.x<br/>extension types, null-aware elements …"]
```

* **Dart 2 (2018)** made the type system **sound**: if the compiler says a variable is a `String`, it can never hold anything else at runtime.
* **Dart 2.12 (2021)** added **sound null safety** as an opt-in. Types became non-nullable by default.
* **Dart 3 (2023)** made null safety mandatory and added **records**, **patterns**, **sealed classes** and other class modifiers.
* Later 3.x releases added smaller features, such as **extension types** (3.3) and **null-aware collection elements** (3.8).

---

## 3. Problem Statement

> **How do you write UI-heavy mobile code that is fast to iterate on, fast at runtime, safe from null crashes, and never freezes the screen, in one language that runs on Android, iOS and the web?**

### EduVerse

EduVerse's Flutter app shows timetables, quizzes, video lessons and an AI tutor. It must parse large lesson files without dropping frames, survive missing data from older APIs, and call native code for downloads and storage checks.

### PayFlow

PayFlow ships a Flutter plugin to merchants. Its Dart API must make illegal payment states impossible to represent, never lose an error from an asynchronous call, and call native Kotlin and Swift SDKs safely.

### Engineering Challenge

| Application | Language feature that matters | What goes wrong without it |
| ----------- | ----------------------------- | -------------------------- |
| Messaging App | Streams and subscriptions | Leaked listeners keep screens alive |
| Video Streaming | Isolates for decoding metadata | Frozen UI while parsing manifests |
| FinTech App | Sealed classes, exhaustive `switch` | A new payment state is silently ignored |
| EdTech App | Null safety | A missing field crashes the quiz screen |
| AI Assistant | `Stream` cancellation | Tokens keep downloading after "Stop" |

Engineers must decide:

* Which values may be absent, and how the type system should say so?
* Which work is I/O (use `async`) and which is CPU (use an isolate)?
* How to model states so the compiler checks every case?
* When to call native code through a channel, and when through FFI?

---

## 4. Internal Working

This section explains how a Dart program actually runs on a phone. The language features come in Section 5.

### From Source to Running Code

| Component | Role |
| --------- | ---- |
| **Common front end (CFE)** | Parses Dart, checks types, and produces **kernel**, an intermediate binary format (`.dill`) |
| **Dart VM** | Runs kernel code with a JIT compiler; used in debug builds and `dart run` |
| **AOT compiler** (`gen_snapshot`) | Compiles kernel to native machine code for release builds |
| **Runtime** | Garbage collector, isolates, event loop, and the `dart:` core libraries |
| **dart2js / dart2wasm** | Compile Dart to JavaScript or WebAssembly for the web |

<!-- diagram: diagrams/03-jit-vs-aot.mmd -->
```mermaid
flowchart TB
    Src["lib/*.dart"] --> K["kernel binary .dill"]
    K --> Dbg["Debug: JIT VM on device"]
    K --> Rel["Release: gen_snapshot AOT"]
    Dbg --> D1["compiles hot methods at run time"]
    D1 --> D2["hot reload · asserts on<br/>slower start, bigger memory"]
    Rel --> R1["ARM machine code in app binary"]
    R1 --> R2["fast start · tree-shaken<br/>no runtime code generation"]
```

**Debug builds** run on the JIT VM. Code is compiled to machine code lazily, as it runs, and the VM can replace code while the app is running. Assertions are enabled. Startup is slower and memory use is higher.

**Release builds** are compiled ahead of time. All Dart code becomes ARM machine code inside the app binary. Unused code is removed (**tree shaking**). There is no JIT at runtime. This matters on iOS, where apps from the App Store are not allowed to generate executable code at runtime.

> **Real hardware caveat:** Profile your app's speed only in **profile** or **release** mode. A debug build runs on the JIT with extra checks, so its frame times can be several times worse and tell you little about production.

### Hot Reload

**Hot reload** injects changed code into the running VM. The heap, and therefore your app's state, survives. Flutter then rebuilds the widget tree using the new code.

<!-- diagram: diagrams/04-hot-reload.mmd -->
```mermaid
sequenceDiagram
    participant T as flutter tool
    participant VM as Dart VM
    participant UI as Widgets
    T->>T: file saved · recompile
    T->>VM: kernel delta
    VM->>VM: swap code, keep heap
    VM->>UI: reassemble
    UI-->>T: new UI, same state
```

Hot reload cannot apply every change. Changes to `main()`, to global or static field initializers, turning an enum into a class, or changing a generic type declaration need a **hot restart** (new heap, state lost). Native Kotlin or Swift changes need a full rebuild.

### Isolates: Dart's Unit of Concurrency

An **isolate** is an independent worker with its own heap, its own event loop and (while it runs) one thread of execution. Isolates do not share mutable objects. They communicate only by sending **messages**, which are copied (or, for a final result, moved).

<!-- diagram: diagrams/05-isolate-anatomy.mmd -->
```mermaid
flowchart TB
    subgraph Main["Main isolate · UI"]
        H1["own heap"] ~~~ L1["event loop"]
        L1 ~~~ Q1["microtask + event queues"]
    end
    subgraph Worker["Worker isolate"]
        H2["own heap"] ~~~ L2["event loop"]
    end
    Main -->|"message: copied"| Worker
    Worker -->|"result: copied or moved<br/>via Isolate.exit"| Main
```

Because no other isolate can touch your objects, ordinary Dart code never needs locks, and the garbage collector can clean one isolate's heap without stopping the others. A Flutter app's UI code runs in the **main isolate**.

> **Clarification:** An isolate is not the same as an OS thread. The VM runs isolates on a pool of threads. A Dart program with one isolate is single-threaded *from your code's point of view*, although the engine itself uses other threads for rendering and I/O.

### The Event Loop

Each isolate runs an **event loop**. It has two queues:

* The **microtask queue**: short internal follow-ups, such as resuming an `async` function after its awaited future has completed.
* The **event queue**: outside events, such as timers, I/O results, taps, platform messages and frame callbacks.

<!-- diagram: diagrams/06-event-loop.mmd -->
```mermaid
flowchart TB
    Start["run main synchronously"] --> MQ{"microtask<br/>queue empty?"}
    MQ -->|"no"| RunM["run next microtask"]
    RunM --> MQ
    MQ -->|"yes"| EQ{"event<br/>queue empty?"}
    EQ -->|"no"| RunE["run next event<br/>timer · I/O · tap · frame"]
    RunE --> MQ
    EQ -->|"yes"| Idle["wait or exit"]
```

After the current synchronous code finishes, the loop runs **every** microtask before it takes the next event. So a long chain of microtasks, or one long synchronous function, delays every tap and every frame. A frame at 60 Hz has about 16 ms. Whatever runs on the main isolate must fit inside that budget.

### Talking to Native Code

Dart cannot call Kotlin or Swift directly. There are two bridges:

* **Platform channels** send an encoded message (method name plus arguments) to a handler written in Kotlin or Swift, and return a `Future` that completes with the reply. They are asynchronous and are used for platform APIs: storage, sensors, payments SDKs.
* **FFI** (`dart:ffi`, foreign function interface) calls **C** functions directly and synchronously. It is used for C or C++ libraries: crypto, image codecs, on-device ML runtimes, databases.

<!-- diagram: diagrams/12-channels-vs-ffi.mmd -->
```mermaid
flowchart TB
    D["Dart code"] --> MC["MethodChannel<br/>invokeMethod"]
    D --> FFI["dart:ffi<br/>lookupFunction"]
    MC --> Enc["encode args<br/>StandardMessageCodec"]
    Enc --> Plat["Kotlin / Swift handler<br/>platform main thread"]
    Plat --> Back["reply encoded<br/>Future completes"]
    FFI --> C["C function in .so / binary"]
    C --> Ret["returns directly<br/>same thread, no codec"]
```

```dart
import 'dart:ffi';
import 'package:ffi/ffi.dart';

// C signature:    size_t strlen(const char *s);
typedef StrlenC = Size Function(Pointer<Utf8> s);
// Dart signature: what we call from Dart.
typedef StrlenDart = int Function(Pointer<Utf8> s);

void main() {
  // Look up a symbol already linked into the process (libc here; your own
  // C library on Android would be DynamicLibrary.open('libtokenizer.so')).
  final strlen = DynamicLibrary.process()
      .lookupFunction<StrlenC, StrlenDart>('strlen');

  final text = 'PayFlow'.toNativeUtf8();   // copies the string into C memory
  try {
    print(strlen(text));                     // a direct, synchronous C call
  } finally {
    malloc.free(text);                       // native memory is not GC-managed
  }
}
```

What happens internally:

* `lookupFunction` finds the `strlen` symbol and creates a Dart function that calls it with the C calling convention.
* `toNativeUtf8()` allocates C memory with `malloc` and copies the bytes into it. The Dart garbage collector does not know about that memory, so `malloc.free` in `finally` is required.
* The call is synchronous: the main isolate waits for the C function, so long-running C calls belong in a worker isolate.
* The program prints `7`.

> **Note:** For bigger bindings, `package:ffigen` generates these typedefs from C headers. Code generators such as **Pigeon** do the same job for platform channels, producing type-safe Dart, Kotlin and Swift stubs from one definition.

---

## 5. Language Representation

This section is the language tour. Each subsection shows a feature, then explains what it means at runtime.

### 5.1 Syntax Essentials, `var`, `final` and `const`

```dart
// Top-level `main` is the entry point. Semicolons are required.
void main() {
  var lessons = 12;              // inferred as int — the type is fixed
  final student = 'Asha';        // assigned once, value computed at runtime
  const maxAttempts = 3;         // compile-time constant
  final double progress = 0.75;        // explicit type annotation

  // lessons = 'twelve';         // compile error: String isn't an int
  lessons += 1;

  final now = DateTime.now();    // OK: final can hold a runtime value
  // const later = DateTime.now(); // compile error: not a constant expression

  print('$student finished ${(progress * 100).round()}% of $lessons lessons');
  print('Attempts allowed: $maxAttempts');
  print(lessons.runtimeType);    // everything is an object, even ints
  print(now.isBefore(DateTime(9999)));

  const a = [1, 2];
  const b = [1, 2];
  print(identical(a, b));        // const values are canonicalized
  final c = [1, 2];
  print(identical(a, c));
}
```

Output:

```
Asha finished 75% of 13 lessons
Attempts allowed: 3
int
true
true
false
```

| Keyword | Reassignable? | When is the value known? | Typical use |
| ------- | ------------- | ------------------------ | ----------- |
| `var` | Yes | Runtime | Local counters, builders |
| `final` | No (assigned once) | Runtime | Most locals and fields |
| `const` | No | **Compile time** | Literals, configuration, `const` widgets |
| explicit type | Depends on `final` | — | Public APIs, clarity |

* **Type inference** means the compiler works out the type from the initializer. `var lessons = 12` is an `int` forever. It is not dynamic typing.
* **`dynamic`** turns static checking off for a variable. Avoid it, except at the boundary where you decode JSON.
* `const` objects are **canonicalized**: two identical `const` expressions produce one shared object. That is why `identical(a, b)` is `true`, while a `final` list with the same contents is a separate object.
* **Everything is an object**, including `int`, `bool` and `null`. You can call methods on `5`.

> **Runtime caveat:** "Everything is an object" is the language model. The Dart VM stores small integers unboxed (as tagged values called **Smis**) and keeps numbers in CPU registers where it can, so `int` arithmetic does not allocate. The JVM uses primitives (`int`) next to boxed objects (`Integer`); Swift's `Int` is a value type.

### 5.2 Sound Null Safety

Since Dart 3, a type without `?` **cannot** hold `null`. `String` means "always a string"; `String?` means "a string or null". The compiler enforces this, and because the type system is **sound**, the runtime can trust it.

```dart
class Student {
  Student(this.name, {this.email});

  final String name;     // non-nullable: can never hold null
  final String? email;   // nullable: String or null
  late final String avatarUrl = 'https://cdn.example/${name.toLowerCase()}.png';
}

int emailLength(Student s) {
  final email = s.email;
  if (email == null) return 0;    // flow analysis: after this line...
  return email.length;            // ...email is promoted to String
}

void main() {
  final asha = Student('Asha', email: 'asha@eduverse.app');
  final ravi = Student('Ravi');

  print(ravi.email?.length);                // ?. short-circuits on null
  print(ravi.email ?? 'no email');          // ?? supplies a default
  print(emailLength(asha));
  print(asha.avatarUrl);                    // late initializer runs on first read

  String? cached;
  cached ??= 'loaded once';                 // assign only if null
  print(cached);

  try {
    print(ravi.email!.length);              // ! asserts non-null: throws here
  } on TypeError {
    print('Caught a TypeError');
  }
}
```

Output:

```
null
no email
17
https://cdn.example/asha.png
loaded once
Caught a TypeError
```

| Operator | Meaning | Example |
| -------- | ------- | ------- |
| `T?` | Nullable type | `String? email` |
| `?.` | Call only if not null; otherwise the whole expression is `null` | `email?.length` |
| `??` | Use the right side if the left is null | `name ?? 'Guest'` |
| `??=` | Assign only if currently null | `cache ??= load()` |
| `!` | "Trust me, it's not null"; throws at runtime if it is | `email!.length` |
| `late` | Non-nullable, initialized later; throws if read too early | `late final String token;` |

**Flow analysis** follows every path through a function. After `if (email == null) return 0;`, the compiler knows `email` is non-null and **promotes** it to `String`.

<!-- diagram: diagrams/08-flow-promotion.mmd -->
```mermaid
flowchart TB
    A["final email = s.email<br/>type: String?"] --> C{"email == null?"}
    C -->|"yes"| R["return 0"]
    C -->|"no"| P["email promoted to String"]
    P --> U["email.length compiles"]
    F["s.email.length directly"] --> E["compile error:<br/>property may be null"]
```

<!-- diagram: diagrams/07-type-hierarchy.mmd -->
```mermaid
flowchart TB
    Top["Object?"] --> Obj["Object"]
    Top --> Null["Null"]
    Obj --> Str["String"]
    Obj --> Num["num"]
    Num --> Int["int"]
    Num --> Dbl["double"]
    Top --> SQ["String?<br/>= String or Null"]
    Str --> Never["Never"]
    Int --> Never
    Dbl --> Never
    Null --> Never
```

* `Object?` is the top of the type hierarchy; every value fits in it. `Null` has exactly one value, `null`.
* `Never` is the bottom type: an expression of type `Never` never produces a value. A function that always throws returns `Never`.
* Promotion works on **local variables**. Since Dart 3.2 it also works on private `final` fields of the same library. It does not work on public fields or getters, because another class could override them to return a different value each time. That's why `d02` copies `s.email` into a local first.

> **Clarification:** `!` and `late` don't make code safer. They move a compile-time check to runtime, where it can crash. Use them only when you can explain why the value can't be null. A `late` field read before assignment throws `LateInitializationError`, which is exactly Priya's crash from Section 1.

### 5.3 Classes and Constructors

```dart
/// An immutable money amount in minor units (paise), so no floating-point error.
class Money {
  const Money(this.minor, this.currency)
      : assert(minor >= 0, 'amount cannot be negative');

  /// Named constructor.
  const Money.zero(String currency) : this(0, currency);

  /// Factory constructor: may validate, cache or return a subtype.
  factory Money.parse(String text) {
    final [amount, currency] = text.split(' ');   // list pattern (Dart 3)
    final parts = amount.split('.');
    final rupees = int.parse(parts[0]);
    final paise = parts.length > 1 ? int.parse(parts[1].padRight(2, '0')) : 0;
    return Money(rupees * 100 + paise, currency);
  }

  final int minor;
  final String currency;

  Money operator +(Money other) {
    if (other.currency != currency) throw ArgumentError('currency mismatch');
    return Money(minor + other.minor, currency);
  }

  @override
  bool operator ==(Object other) =>
      other is Money && other.minor == minor && other.currency == currency;

  @override
  int get hashCode => Object.hash(minor, currency);

  @override
  String toString() =>
      '$currency ${minor ~/ 100}.${(minor % 100).toString().padLeft(2, '0')}';
}

void main() {
  final fee = Money.parse('12.5 INR');
  final total = fee + const Money(9950, 'INR');
  print(total);                                   // INR 112.00
  print(fee == Money(1250, 'INR'));               // value equality
  print(identical(const Money.zero('INR'), const Money.zero('INR')));
  print({fee, Money(1250, 'INR')}.length);        // hashCode agrees with ==
}
```

Output:

```
INR 112.00
true
true
1
```

* `this.minor` in the parameter list is an **initializing formal**: it assigns the field directly.
* The part after `:` is the **initializer list**, which runs before the constructor body. It can call `assert` or another constructor (`: this(0, currency)` is a **redirecting constructor**).
* A **`const` constructor** requires all fields to be `final`. Calling it with `const` creates a canonical compile-time object.
* A **`factory` constructor** doesn't have to create a new instance. It can parse, validate, return a cached object or a subtype.
* Dart has no `new` requirement (the keyword is optional) and no `data class`. Value equality needs `==` and `hashCode`, and they must agree, or `Set` and `Map` break. Packages such as `freezed` or `equatable` generate this boilerplate.
* Names starting with `_` are **private to the library** (the file), not to the class.
* Every class implicitly defines an **interface**. Another class can `implements Money` without inheriting its code.

Dart 3 added **class modifiers** that say how a class may be used outside its library:

| Modifier | Outside its library you can… |
| -------- | ---------------------------- |
| (none) | Construct, extend and implement it |
| `abstract` | Extend or implement it, but not construct it |
| `base` | Extend it, but not implement it |
| `interface` | Implement it, but not extend it |
| `final` | Only use it: no extending, no implementing |
| `sealed` | Not extend, implement or construct it; its subtypes are all known (see 5.5) |
| `mixin class` | Use it both as a class and as a mixin |

For an SDK like PayFlow's, `final class` and `interface class` are how you keep merchants from subclassing internals you may change later.

### 5.4 Mixins and Extension Methods

A **mixin** is a bundle of members that several classes can reuse without sharing a parent class. `mixin Analytics on Screen` says the mixin can only be applied to subclasses of `Screen`, so it may call `super.log`.

```dart
abstract class Screen {
  void log(String event) => print('Screen: $event');
}

mixin Analytics on Screen {
  @override
  void log(String event) {
    print('Analytics: $event');
    super.log(event);                 // calls the next class in the chain
  }
}

mixin Retry on Screen {
  @override
  void log(String event) {
    print('Retry: $event');
    super.log(event);
  }
}

// Linearized as Screen -> Analytics -> Retry -> CheckoutScreen.
class CheckoutScreen extends Screen with Analytics, Retry {}

extension RupeeFormat on int {
  /// Formats an amount in paise as rupees.
  String get rupees => '₹${this ~/ 100}.${(this % 100).toString().padLeft(2, '0')}';
}

void main() {
  CheckoutScreen().log('pay_tapped');
  print(4999.rupees);

  dynamic amount = 4999;
  try {
    print(amount.rupees);            // extensions are resolved statically
  } on NoSuchMethodError {
    print('No extension on dynamic');
  }
}
```

Output:

```
Retry: pay_tapped
Analytics: pay_tapped
Screen: pay_tapped
₹49.99
No extension on dynamic
```

<!-- diagram: diagrams/09-mixin-linearization.mmd -->
```mermaid
flowchart TB
    C["CheckoutScreen.log"] --> R["Retry.log<br/>applied last"]
    R -->|"super.log"| A["Analytics.log"]
    A -->|"super.log"| S["Screen.log<br/>base class"]
    D["class CheckoutScreen extends Screen<br/>with Analytics, Retry"] -.-> C
```

* Mixins are **linearized**: `Screen with Analytics, Retry` builds a chain in which `Retry` comes last, so its method runs first, and each `super` call moves one step towards `Screen`.
* An **extension** adds methods to a type you don't own, such as `int`. It is resolved **statically**, from the static type of the expression. On a `dynamic` value the extension isn't found, and the call fails at runtime with `NoSuchMethodError`.
* Extensions can't add fields or override existing members.

> **Note:** An **extension type** (Dart 3.3+) is different: it is a zero-cost compile-time wrapper around another type, such as `extension type IdempotencyKey(String value)`. At runtime it *is* the `String`; at compile time it's a distinct type. Section 16 uses one.

### 5.5 Enums, Sealed Classes, Patterns and Records

These Dart 3 features let you **model data so that illegal states can't be written**, and let the compiler check you handled every case.

```dart
// Requires Dart 3.0+: sealed classes, records, patterns, switch expressions.

enum PaymentMethod {
  upi(feePercent: 0.0),
  card(feePercent: 1.8),
  netBanking(feePercent: 0.9);

  const PaymentMethod({required this.feePercent});
  final double feePercent;

  int feeFor(int amountMinor) => (amountMinor * feePercent / 100).round();
}

sealed class PaymentState {}

class Idle extends PaymentState {}

class Processing extends PaymentState {
  Processing(this.attempt);
  final int attempt;
}

class Succeeded extends PaymentState {
  Succeeded(this.receiptId);
  final String receiptId;
}

class Failed extends PaymentState {
  Failed(this.code, {required this.retryable});
  final String code;
  final bool retryable;
}

// The compiler knows every subtype, so a missing case is a compile error.
String label(PaymentState state) => switch (state) {
      Idle() => 'Pay now',
      Processing(attempt: 1) => 'Processing…',
      Processing(:final attempt) => 'Retrying (attempt $attempt)…',
      Succeeded(:final receiptId) => 'Paid · $receiptId',
      Failed(retryable: true) => 'Try again',
      Failed(:final code) => 'Payment failed ($code)',
    };

// A record: an anonymous, immutable, structurally typed value.
(int fee, int total) quote(int amount, PaymentMethod method) {
  final fee = method.feeFor(amount);
  return (fee, amount + fee);
}

void main() {
  for (final s in [Idle(), Processing(1), Processing(2), Succeeded('R-881'),
      Failed('NETWORK', retryable: true), Failed('DECLINED', retryable: false)]) {
    print(label(s));
  }

  final (fee, total) = quote(50000, PaymentMethod.card);   // destructuring
  print('fee=$fee total=$total');
  print(quote(50000, PaymentMethod.upi) == (0, 50000));    // records compare by value

  final json = {'status': 'ok', 'items': [3, 5]};
  if (json case {'status': 'ok', 'items': [final first, ...]}) {
    print('first item: $first');
  }
}
```

Output:

```
Pay now
Processing…
Retrying (attempt 2)…
Paid · R-881
Try again
Payment failed (DECLINED)
fee=900 total=50900
true
first item: 3
```

* **Enhanced enums** can have fields, constructors and methods. Each value is a `const` singleton.
* A **`sealed` class** can only be extended in its own library, so the compiler knows the complete list of subtypes. A `switch` over it is **exhaustive**: add a `Refunded` state, and every `switch` that doesn't handle it becomes a compile error.
* **Patterns** match and destructure values: `Processing(:final attempt)` checks the type *and* binds the field; `Processing(attempt: 1)` matches a constant; `[final first, ...]` matches a list; map patterns match JSON-like maps. The `if (x case pattern)` form tests one pattern.
* Cases are tried top to bottom, so the more specific `Processing(attempt: 1)` must come before `Processing(:final attempt)`.
* A **record** such as `(int fee, int total)` is an anonymous, immutable group of values. It has value equality for free. Records are ideal for returning several values; use a class when the data has behaviour or a name worth sharing.

<!-- diagram: diagrams/10-sealed-switch.mmd -->
```mermaid
flowchart TB
    PS["sealed class PaymentState"] --> I["Idle"]
    PS --> P["Processing"]
    PS --> S["Succeeded"]
    PS --> F["Failed"]
    I --> SW["switch state"]
    P --> SW
    S --> SW
    F --> SW
    SW --> OK["all cases covered: compiles"]
    SW --> Miss["case missing: compile error"]
```

### 5.6 Generics and Collections

```dart
/// A tiny cache keyed by any type, holding values of a bounded type.
class Cache<K, V extends Object> {
  final _map = <K, V>{};
  V putIfAbsent(K key, V Function() load) => _map.putIfAbsent(key, load);
  int get size => _map.length;
}

T firstOr<T>(List<T> items, T fallback) => items.isEmpty ? fallback : items.first;

void main() {
  final cache = Cache<String, List<int>>();
  cache.putIfAbsent('scores', () => [90, 72]);
  print(cache.size);
  print(firstOr(<String>[], 'none'));

  // Generics are reified: the type argument exists at runtime.
  final Object scores = <int>[1, 2, 3];
  print(scores is List<int>);
  print(scores is List<String>);

  // Collection literals with if, for and spread.
  const isPremium = true;
  final pinned = ['Timetable'];
  String? banner;                      // null this time
  final menu = [
    'Home',
    ...pinned,
    if (isPremium) 'AI Tutor',
    for (final day in ['Mon', 'Tue']) 'Quiz · $day',
    ?banner,                           // null-aware element (Dart 3.8+)
  ];
  print(menu);

  final byGrade = {for (final g in [8, 9]) g: 'Grade $g'};
  print(byGrade);
  final unique = {...[1, 2, 2, 3]};
  print(unique);
}
```

Output:

```
1
none
true
false
[Home, Timetable, AI Tutor, Quiz · Mon, Quiz · Tue]
{8: Grade 8, 9: Grade 9}
{1, 2, 3}
```

* **Generics** let one class or function work with many types: `Cache<K, V extends Object>` bounds `V` to non-nullable types.
* Dart generics are **reified**: the type argument is kept at runtime, so `scores is List<int>` really checks the element type. Kotlin and Java **erase** type arguments on the JVM, and TypeScript erases all types.
* The core collections are `List` (ordered, growable array), `Set` (unique values, insertion-ordered `LinkedHashSet` by default) and `Map` (insertion-ordered `LinkedHashMap` by default).
* **Collection literals** can contain `if`, `for` and the **spread** operator `...`. They build the collection in one expression, which is why Flutter `build` methods read so cleanly: `children: [Header(), if (loggedIn) Profile(), ...items]`.
* `?banner` is a **null-aware element** (Dart 3.8+): it is added only if it isn't null.

### 5.7 Functions and Closures

```dart
// Named parameters are optional unless marked `required`.
String greet(String name, {String greeting = 'Hello', required bool formal}) =>
    formal ? '$greeting, $name.' : '$greeting $name!';

// Optional positional parameters go in [].
String range(int from, [int? to]) => to == null ? '$from+' : '$from–$to';

typedef Validator = String? Function(String input);

String? validate(String input, Validator rule) => rule(input);

/// Returns a closure that remembers how many times it was called.
int Function() counter() {
  var count = 0;              // captured by the closure below
  return () => ++count;
}

void main() {
  print(greet('Asha', formal: false));
  print(greet('Dr Rao', greeting: 'Good morning', formal: true));
  print(range(5));
  print(range(5, 9));

  print(validate('', (s) => s.isEmpty ? 'required' : null)); // lambda

  final next = counter();
  next();
  next();
  print(next());              // the captured `count` lives on the heap

  // Each loop iteration gets a fresh `i`, so closures see 0, 1, 2.
  final callbacks = <void Function()>[];
  for (var i = 0; i < 3; i++) {
    callbacks.add(() => print('lesson $i'));
  }
  for (final cb in callbacks) {
    cb();
  }

  final names = ['ravi', 'asha'];
  print(names.map((n) => n.toUpperCase()).toList()); // closure
  names.sort();
  names.forEach(print);                                // tear-off
}
```

Output:

```
Hello Asha!
Good morning, Dr Rao.
5+
5–9
required
3
lesson 0
lesson 1
lesson 2
[RAVI, ASHA]
asha
ravi
```

* Functions are objects. They can be stored, passed and returned. `=>` is shorthand for a one-expression body.
* Parameters are **positional** (`range(5, 9)`), **optional positional** in `[ ]`, or **named** in `{ }`. Named parameters are optional unless marked `required`. Flutter uses named parameters everywhere: `Text('Hi', maxLines: 1)`.
* A **closure** is a function that captures variables from the scope around it. `count` outlives `counter()` because the closure keeps it alive on the heap.
* In a `for (var i = 0; …)` loop, Dart creates a **fresh `i` for each iteration**, so the callbacks print 0, 1, 2. (In JavaScript, the same code with `var` would print 3, 3, 3.)
* A **tear-off** like `names.forEach(print)` passes an existing function without wrapping it in a lambda.

### 5.8 Error Handling

```dart
class PaymentException implements Exception {
  PaymentException(this.code);
  final String code;
  @override
  String toString() => 'PaymentException($code)';
}

int charge(int amount) {
  if (amount <= 0) throw ArgumentError.value(amount, 'amount', 'must be positive');
  if (amount > 100000) throw PaymentException('LIMIT_EXCEEDED');
  return amount;
}

Future<String> fetchReceipt() async {
  await Future<void>.delayed(const Duration(milliseconds: 10));
  throw PaymentException('TIMEOUT');
}

Future<void> main() async {
  for (final amount in [500, 250000, -1]) {
    try {
      print('charged ${charge(amount)}');
    } on PaymentException catch (e) {
      print('recoverable: ${e.code}');          // Exception: expected failure
    } on ArgumentError catch (e) {
      print('bug: ${e.message}');               // Error: programmer mistake
    } finally {
      print('done $amount');
    }
  }

  try {
    await fetchReceipt();                        // async errors surface at await
  } on PaymentException catch (e, stack) {
    print('async: $e, has stack: ${stack.toString().isNotEmpty}');
  }
}
```

Output:

```
charged 500
done 500
recoverable: LIMIT_EXCEEDED
done 250000
bug: must be positive
done -1
async: PaymentException(TIMEOUT), has stack: true
```

Dart has two families of throwables, and the difference matters:

| Kind | Meaning | Examples | Should you catch it? |
| ---- | ------- | -------- | -------------------- |
| `Exception` | An expected failure the program should handle | `FormatException`, `TimeoutException`, your `PaymentException` | Yes, specifically, with `on Type catch (e)` |
| `Error` | A programming bug | `ArgumentError`, `StateError`, `RangeError`, `TypeError` | Usually no: fix the code |

* `on Type` filters by type; `catch (e, stack)` also captures the **stack trace**; `finally` always runs; `rethrow` re-throws while keeping the original stack.
* Dart has **no checked exceptions**. Nothing in a function signature says what it throws, so document it.
* An error thrown inside an `async` function is delivered through its `Future`. It is caught only if someone **awaits** the future (or attaches an error handler). A future nobody awaits loses its error: Priya's third bug.

### 5.9 Memory and Garbage Collection

Memory is covered in depth in [Volume 1](../../01-computer-science-foundations/01-memory-fundamentals/README.md) and [Stack vs Heap](../../01-computer-science-foundations/03-stack-vs-heap/README.md). The Dart-specific points:

* Each isolate has its own heap and its own garbage collector.
* The heap is **generational**. New objects are bump-allocated in a small **new space** and collected by a fast **scavenger** that copies the few survivors. Long-lived objects move to **old space**, collected by a mostly concurrent mark-sweep (with compaction when needed).
* This design suits Flutter, where every frame may create thousands of short-lived widget objects that die young.
* `const` objects are created once and live forever, so a `const` widget costs nothing per rebuild.
* Memory leaks in Dart are **reachability leaks**: a listener, `StreamSubscription`, `Timer` or global cache that still references a disposed screen. See [References](../../01-computer-science-foundations/06-references/README.md).

---

## 6. Step-by-Step Execution

To use `async` correctly, you must be able to predict the order of output. Here is the program, then a step-by-step trace.

```dart
import 'dart:async';

Future<void> loadLesson() async {
  print('3. loadLesson starts (synchronously)');
  await Future<void>.value();                  // suspend; resume as a microtask
  print('7. loadLesson resumes');
}

void main() {
  print('1. main starts');

  Timer.run(() => print('8. timer (event queue)'));
  Future(() => print('9. Future() (event queue)'));
  scheduleMicrotask(() => print('5. microtask'));
  Future.microtask(() => print('6. Future.microtask'));

  print('2. calling loadLesson');
  loadLesson();
  print('4. main ends');
}
```

Output (the labels are numbered in the order they print):

```
1. main starts
2. calling loadLesson
3. loadLesson starts (synchronously)
4. main ends
5. microtask
6. Future.microtask
7. loadLesson resumes
8. timer (event queue)
9. Future() (event queue)
```

**Step 1:** `main` runs synchronously and prints line 1.

**Step 2:** `Timer.run` and `Future(...)` each add an entry to the **event queue**. Nothing runs yet. Event queue: `[timer, Future()]`.

**Step 3:** `scheduleMicrotask` and `Future.microtask` add two entries to the **microtask queue**. Microtask queue: `[5, 6]`.

**Step 4:** `main` prints line 2 and calls `loadLesson()`. An `async` function **runs synchronously until its first `await`**, so line 3 prints immediately.

**Step 5:** `Future<void>.value()` creates a future that completes in a microtask, which is queued behind the two already there. `await` suspends `loadLesson` and returns an uncompleted `Future` to `main`. Microtask queue: `[5, 6, complete value]`.

**Step 6:** `main` prints line 4 and returns. The synchronous phase is over.

**Step 7:** The event loop drains the microtask queue in order: line 5, then line 6, then the value future completes, which resumes `loadLesson` and prints line 7.

**Step 8:** Only when the microtask queue is empty does the loop take the first event: the timer prints line 8. It drains microtasks again (none), then runs the next event: line 9.

<!-- diagram: diagrams/11-future-stream.mmd -->
```mermaid
flowchart TB
    F["Future · one value later"] --> FU["uncompleted"]
    FU --> FV["completes with value"]
    FU --> FE["completes with error"]
    S["Stream · many values over time"] --> SL["listen"]
    SL --> SD["data, data, data …"]
    SD --> SE["error events possible"]
    SD --> SC["done · or cancel()"]
```

The lesson: **`async` is not "background"**. It schedules continuations on the *same* isolate. Waiting for the network costs nothing because the isolate is free while it waits, but CPU work inside an `async` function still blocks every frame.

### Streams

A `Future` gives one result. A **`Stream`** gives many results over time: download progress, search-as-you-type, chat messages, AI tokens.

```dart
import 'dart:async';

/// An async generator: yields one attendance mark per student, lazily.
Stream<String> attendance(List<String> students) async* {
  for (final s in students) {
    await Future<void>.delayed(const Duration(milliseconds: 5));
    yield '$s ✓';
  }
}

Future<void> main() async {
  // Single-subscription stream consumed with await for.
  await for (final mark in attendance(['Asha', 'Ravi'])) {
    print(mark);
  }

  // Broadcast controller: many listeners, events pushed by the producer.
  final scores = StreamController<int>.broadcast();
  final sub = scores.stream.where((s) => s >= 50).listen((s) => print('pass $s'));
  scores
    ..add(72)
    ..add(31)
    ..add(50);
  await Future<void>.delayed(Duration.zero);   // let the events be delivered
  await sub.cancel();                          // always cancel subscriptions
  await scores.close();

  final total = await Stream.fromIterable([3, 4, 5]).fold<int>(0, (a, b) => a + b);
  print('total $total');
}
```

Output:

```
Asha ✓
Ravi ✓
pass 72
pass 50
total 12
```

* `async*` with `yield` creates a lazy stream; `await for` consumes it.
* A **single-subscription** stream (the default) allows one listener and buffers events until someone listens. A **broadcast** stream allows many listeners and drops events nobody is listening to.
* `listen` returns a **`StreamSubscription`**. Cancel it when the screen goes away. A forgotten subscription keeps its callback, and everything the callback captures, alive.

### Isolates in Practice

```dart
import 'dart:convert';
import 'dart:isolate';

/// CPU-heavy work: parse a large JSON report and average the scores.
double averageScore(String json) {
  final rows = (jsonDecode(json) as List).cast<Map<String, dynamic>>();
  final total = rows.fold<int>(0, (sum, r) => sum + (r['score'] as int));
  return total / rows.length;
}

Future<void> main() async {
  final report = jsonEncode([
    for (var i = 0; i < 200000; i++) {'student': 'S$i', 'score': i % 101},
  ]);
  print('payload: ${(report.length / 1e6).toStringAsFixed(1)} MB of JSON text');

  // Isolate.run spawns a worker isolate, runs the closure there, sends the
  // result back and shuts the worker down. The main isolate stays free.
  final avg = await Isolate.run(() => averageScore(report));
  print('average: ${avg.toStringAsFixed(2)}');

  // Isolates share no mutable memory: the worker changed its own copy.
  var counter = 0;
  await Isolate.run(() => counter++);
  print('counter in main isolate: $counter');
}
```

Output:

```
payload: 6.5 MB of JSON text
average: 50.00
counter in main isolate: 0
```

<!-- diagram: diagrams/13-isolate-run.mmd -->
```mermaid
sequenceDiagram
    participant M as Main isolate
    participant W as New isolate
    M->>W: spawn + copy closure and captures
    Note over M: keeps rendering frames
    W->>W: run CPU-heavy work
    W-->>M: result via Isolate.exit
    Note over W: isolate shuts down
```

* `Isolate.run` (Dart 2.19+) spawns an isolate, runs a function there, returns its result and shuts the isolate down. Flutter's `compute()` is a thin wrapper around the same idea.
* The closure **and everything it captures** are copied to the new isolate. Here the 6.5 MB `report` string is copied in. The result comes back through `Isolate.exit`, which can hand over the result without a second copy.
* The worker incremented *its own copy* of `counter`; the main isolate's value stays 0. No shared memory means no data races.
* Spawning an isolate costs time and memory (roughly milliseconds and its own heap; it varies by device). Use isolates for work that takes longer than a frame, not for tiny tasks.

> **Pitfall:** In the VM, closures created in one scope can share one **context** object. If any other closure in the same function captures something unsendable (a `Completer`, a `StreamSubscription`, a `Socket`), `Isolate.run(() => …)` can fail with `object is unsendable`. The fix is to build the closure in a small helper function that captures only what it needs:

```dart
import 'dart:async';
import 'dart:isolate';

int sum(List<int> xs) => xs.fold(0, (a, b) => a + b);

Future<int> sumInIsolate(List<int> xs) => Isolate.run(() => sum(xs));

Future<void> main() async {
  final scores = [1, 2, 3];
  final done = Completer<void>();
  final timer = Timer(const Duration(seconds: 1), () => done.complete());

  try {
    // In the VM, closures in one scope can share a single context object.
    // This one sees `scores` — and also `done`, which can't be sent.
    print(await Isolate.run(() => sum(scores)));
  } on ArgumentError {
    print('unsendable object captured');
  }

  // Fix: create the closure in a small function that sees only what it needs.
  print(await sumInIsolate(scores));
  timer.cancel();
}
```

Output:

```
unsendable object captured
6
```

---

## 7. Time Complexity

For a language primer, time complexity means: **what do common Dart operations cost, and why?**

| Operation | Cost | Why |
| --------- | ---: | --- |
| `list[i]`, `list.add(x)` (amortized) | O(1) | `List` is a growable array; `add` occasionally copies to a bigger backing array |
| `list.insert(0, x)`, `list.removeAt(0)` | O(n) | Every later element shifts by one slot |
| `list.contains(x)`, `list.indexOf(x)` | O(n) | Linear scan, calling `==` on each element |
| `set.contains(x)`, `map[key]` | O(1) average | Hashing with `hashCode`, then `==` within the bucket |
| `[...a, ...b]` | O(n + m) | Every element is copied into a new list |
| `a + b` on strings in a loop of k steps | O(k²) total | Strings are immutable; each `+` copies everything so far |
| `StringBuffer.write` k times | O(total length) | Appends into a growing buffer, joins once |
| `jsonDecode(s)` | O(len(s)) | Every byte is read and objects are allocated, all on the calling isolate |
| Sending a message to an isolate | O(size of object graph) | The graph is copied; `Isolate.exit` can avoid the copy for the final result |
| `switch` over a sealed class | O(number of cases) worst | Cases are checked in order; in practice a few type checks |
| Platform channel call | O(size of arguments) + a fixed hop | Encode, hop to the platform thread, decode, reply |
| FFI call | O(1) fixed overhead | A direct native call, plus any copying you do yourself |

**Best and worst case.** `Map` lookups are O(1) on average but degrade towards O(n) if many keys share a hash code, for example a class that overrides `==` but returns a constant `hashCode`. A `List.add` is O(1) usually and O(n) on the rare call that grows the backing array, which averages out to O(1).

> **Mobile relevance:** The frame budget turns complexity into a product question. Decoding a 6 MB JSON string is linear, but linear in 6 million bytes on a low-end phone is long enough to drop many frames. Linear work that grows with server data belongs in an isolate.

---

## 8. Space Complexity

| Construct | Extra memory | Notes |
| --------- | -----------: | ----- |
| `const` object | O(1) once per program | Canonicalized; shared by every use |
| New object per `build` | O(widgets) per frame | Short-lived; cheap to collect in new space, but not free |
| Closure | O(captured variables) | Captured variables move into a heap **context** object |
| `[...a]`, `toList()`, `map(...).toList()` | O(n) | A full copy; `Iterable` chains without `toList()` are lazy |
| Message to an isolate | O(size of the graph) | The receiver gets a full copy in its own heap |
| A new isolate | Its own heap and stack | Fine for a few workers; don't spawn one per list item |
| Native memory from FFI | Your responsibility | Invisible to the Dart GC; free it or use `Arena`/finalizers |
| Records | Like a small object | `(a, b)` may be optimized, but treat it as an allocation |

Where Dart apps actually run out of memory is rarely the language itself:

* **Decoded images**, held by Flutter's image cache.
* **Reachability leaks**: a disposed screen kept alive by an uncancelled `StreamSubscription`, a `Timer`, an un-removed listener, or a static map.
* **Duplicated data across isolates**, because each isolate holds its own copy.

Use **Flutter DevTools**' Memory view to take heap snapshots and compare them.

---

## 9. Advantages and Risks

**Advantages:**

* **Sound null safety** removes a whole class of crashes at compile time.
* **Sealed classes, patterns and records** make state modelling concise and exhaustively checked.
* **JIT + AOT** gives hot reload in development and fast native code in release.
* **Isolates** give concurrency without locks or data races.
* **Reified generics** and a sound type system mean runtime type checks are trustworthy.
* A single, opinionated toolchain: `dart format`, `dart analyze`, `dart test`, `pub`.

**Risks:**

* **`async` is easy to misread as "background"**, which leads to janky UIs.
* **Unawaited futures** silently swallow errors unless lints catch them.
* **`!` and `late`** reintroduce runtime null crashes.
* **Isolate messages copy data**, and closures can accidentally capture unsendable objects.
* **No shared-memory threads**, so algorithms that need shared mutable state must be redesigned around messages.
* **Interop needs glue**: platform channels add encoding and an asynchronous hop, and FFI adds manual memory management.
* Dart is used mostly with Flutter, so its library ecosystem outside Flutter is smaller than Kotlin's or TypeScript's.

---

## Part II — Platform Examples

---

## 10. Kotlin Example — Dart vs Kotlin

Kotlin is the language most Flutter engineers on Android teams already know, and the two are close cousins. Here is the `PaymentState` model from Section 5.5, written in Kotlin:

```kotlin
sealed interface PaymentState {
    data object Idle : PaymentState
    data class Processing(val attempt: Int) : PaymentState
    data class Succeeded(val receiptId: String) : PaymentState
    data class Failed(val code: String, val retryable: Boolean) : PaymentState
}

/** Kotlin's `when` over a sealed type is exhaustive, like Dart's `switch`. */
fun label(state: PaymentState): String = when (state) {
    PaymentState.Idle -> "Pay now"
    is PaymentState.Processing ->
        if (state.attempt == 1) "Processing…" else "Retrying (attempt ${state.attempt})…"
    is PaymentState.Succeeded -> "Paid · ${state.receiptId}"   // smart cast
    is PaymentState.Failed -> if (state.retryable) "Try again" else "Payment failed (${state.code})"
}

fun emailLength(email: String?): Int = email?.length ?: 0   // same operators as Dart's ?. and ??

fun main() {
    println(label(PaymentState.Processing(2)))
    println(label(PaymentState.Failed("DECLINED", retryable = false)))
    println(emailLength(null))

    // Kotlin generics are erased on the JVM: this check is impossible.
    val scores: Any = listOf(1, 2, 3)
    println(scores is List<*>)          // only the raw type can be tested
}
```

Output:

```
Retrying (attempt 2)…
Payment failed (DECLINED)
0
true
```

What happens internally:

* `when` over a `sealed interface` is exhaustive, just like Dart's `switch` over a `sealed class`. Kotlin **smart-casts** `state` inside each branch; Dart's patterns destructure fields instead.
* `?.` and `?:` are Kotlin's versions of Dart's `?.` and `??`.
* On the JVM, `List<Int>` and `List<String>` are the same class at runtime (**type erasure**), so Kotlin can only test `is List<*>`. Dart keeps the type argument, so `is List<int>` is a real check.

| Concept | Dart | Kotlin |
| ------- | ---- | ------ |
| Nullable type | `String?` | `String?` |
| Default value | `a ?? b` | `a ?: b` |
| Non-null assertion | `a!` | `a!!` |
| Deferred init | `late` | `lateinit var` / `by lazy` |
| Value type with equality | class + `==`/`hashCode` (or `freezed`) | `data class` |
| Closed hierarchy | `sealed class` + `switch` | `sealed class` + `when` |
| Add methods to a type | `extension` | extension functions |
| Concurrency for I/O | `async`/`await` on one isolate | coroutines (`suspend`) on dispatchers |
| Concurrency for CPU | isolates (no shared memory) | `Dispatchers.Default` threads (shared memory) |
| Multiple values | records `(a, b)` | `Pair`, `Triple`, data classes |

> **Clarification:** Kotlin coroutines on `Dispatchers.Default` run on real threads that **share the same heap**, so shared mutable state needs `Mutex`, atomics or confinement ([Concurrency Basics](../../01-computer-science-foundations/07-concurrency-basics/README.md)). Dart isolates cannot share mutable objects at all, so there's nothing to lock, but every exchange is a copied message.

---

## 11. Dart Example — Packages, `pubspec.yaml` and `analysis_options.yaml`

Every Dart project is a **package**, described by `pubspec.yaml`. Packages are published to and downloaded from **pub.dev** using the `dart pub` (or `flutter pub`) command.

```yaml
name: payflow_core
description: Payment models and retry logic shared by PayFlow apps.
version: 1.4.0

environment:
  sdk: ^3.5.0            # minimum Dart SDK; records and patterns need 3.0+

dependencies:
  http: ^1.2.0            # caret: >=1.2.0 <2.0.0 (compatible updates only)

dev_dependencies:
  lints: ^6.0.0
  test: ^1.25.0
```

* `^1.2.0` allows any version up to, but not including, `2.0.0`, following **semantic versioning**: a major bump signals breaking changes.
* `dart pub get` resolves one version of each package for the whole app and writes the exact choices into `pubspec.lock`. Commit the lock file for apps, so every build uses the same versions.
* The `environment.sdk` lower bound also sets the **language version** of your package. A package with `sdk: ^2.19.0` doesn't get Dart 3 syntax even on a Dart 3 SDK.

`analysis_options.yaml` configures the analyzer and linter. Strict settings catch most of the bugs from Section 1 at compile time:

```yaml
include: package:lints/recommended.yaml

analyzer:
  language:
    strict-casts: true        # no implicit casts from dynamic
    strict-raw-types: true    # `List` must say `List<T>`
    strict-inference: true    # inference may not silently fall back to dynamic
  errors:
    unused_result: error

linter:
  rules:
    - avoid_dynamic_calls
    - discarded_futures
    - unawaited_futures
    - prefer_final_locals
```

* `strict-casts`, `strict-inference` and `strict-raw-types` stop `dynamic` from leaking in silently.
* `unawaited_futures` and `discarded_futures` flag futures whose errors would be lost. When you really mean fire-and-forget, wrap the call in `unawaited(...)` from `dart:async` to say so.
* `avoid_dynamic_calls` catches the "extension on `dynamic`" failure from Section 5.4.

A library and its test:

```dart
/// Converts a percentage into a letter grade.
String letterGrade(int percent) => switch (percent) {
      >= 90 => 'A',
      >= 75 => 'B',
      >= 50 => 'C',
      _ => 'F',
    };
```

```dart
import 'package:dartsn/grading.dart';
import 'package:test/test.dart';

void main() {
  test('boundaries map to the right grade', () {
    expect(letterGrade(90), 'A');
    expect(letterGrade(89), 'B');
    expect(letterGrade(49), 'F');
  });
}
```

`dart test` prints `+1: All tests passed!`. The `switch` uses **relational patterns** (`>= 90`) and the wildcard `_`.

| Command | What it does |
| ------- | ------------ |
| `dart run` | Runs on the JIT VM |
| `dart compile exe` | Produces an AOT-compiled native executable |
| `dart analyze` | Static analysis using `analysis_options.yaml` |
| `dart format` | Formats code in the one official style |
| `dart fix --apply` | Applies automated fixes, including migrations |
| `dart test` | Runs tests from `test/` |
| `dart pub outdated` | Shows which dependencies have newer versions |

---

## 12. Android Example — A Platform Channel in Kotlin

EduVerse must check free storage before downloading a lesson. Flutter has no API for that, so the app calls Android through a platform channel. This is the Kotlin side, packaged as a Flutter plugin:

```kotlin
package app.eduverse.storage

import android.os.StatFs
import io.flutter.embedding.engine.plugins.FlutterPlugin
import io.flutter.plugin.common.MethodCall
import io.flutter.plugin.common.MethodChannel

/** Answers `eduverse/storage` calls from Dart on Android's main thread. */
class StoragePlugin : FlutterPlugin, MethodChannel.MethodCallHandler {
    private var channel: MethodChannel? = null
    private var filesDir: String? = null

    override fun onAttachedToEngine(binding: FlutterPlugin.FlutterPluginBinding) {
        filesDir = binding.applicationContext.filesDir.path
        channel = MethodChannel(binding.binaryMessenger, "eduverse/storage").also {
            it.setMethodCallHandler(this)
        }
    }

    override fun onMethodCall(call: MethodCall, result: MethodChannel.Result) {
        when (call.method) {
            "freeBytes" -> {
                val path = filesDir
                if (path == null) result.error("NO_DIR", "Plugin not attached", null)
                else result.success(StatFs(path).availableBytes)   // Long → Dart int
            }
            else -> result.notImplemented()
        }
    }

    override fun onDetachedFromEngine(binding: FlutterPlugin.FlutterPluginBinding) {
        channel?.setMethodCallHandler(null)
        channel = null
    }
}
```

And the Dart side, shared by Android and iOS:

```dart
import 'package:flutter/foundation.dart';
import 'package:flutter/services.dart';

class DeviceStorage {
  static const _channel = MethodChannel('eduverse/storage');

  /// Free bytes on the device, or null if the platform can't tell us.
  Future<int?> freeBytes() async {
    try {
      return await _channel.invokeMethod<int>('freeBytes');
    } on PlatformException catch (e) {
      debugPrint('storage check failed: ${e.code}');
      return null;
    } on MissingPluginException {
      return null;                     // e.g. running on a platform without it
    }
  }

  /// Can we download a lesson of [bytes] and keep a 200 MB safety margin?
  Future<bool> canDownload(int bytes) async {
    final free = await freeBytes();
    return free != null && free - bytes > 200 * 1024 * 1024;
  }
}
```

What happens internally:

* `invokeMethod<int>('freeBytes')` encodes the method name with **`StandardMessageCodec`**, a compact binary format that understands null, booleans, numbers, strings, byte arrays, lists and maps.
* The engine delivers the message to Android's **main (UI) thread**, where `onMethodCall` runs. A Kotlin `Long` arrives in Dart as an `int` (Dart's native `int` is 64-bit).
* `result.success`, `result.error` and `result.notImplemented` complete the Dart `Future` normally, with a `PlatformException`, or with a `MissingPluginException`.
* The handler runs on the platform's main thread, so slow native work there freezes Android's UI thread too. Move it to a background executor, and call `result` when done.
* `onDetachedFromEngine` clears the handler, so a destroyed engine doesn't keep the plugin alive.

> **Note:** Hand-written channels are stringly typed: a typo in `'freeBytes'` is only found at runtime. For anything larger than a couple of methods, generate the code with **Pigeon**, which produces matching typed APIs for Dart, Kotlin and Swift.

---

## 13. Flutter Example — Language Features That Shape Flutter Code

Flutter code is ordinary Dart, but some language features show up on every screen. This EduVerse quiz screen uses a sealed state, an exhaustive `switch` expression in `build`, `const` widgets, a `ChangeNotifier`, and an isolate for parsing:

```dart
import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';

sealed class QuizState {
  const QuizState();
}

class QuizLoading extends QuizState {
  const QuizLoading();
}

class QuizReady extends QuizState {
  const QuizReady(this.questions);
  final List<String> questions;
}

class QuizError extends QuizState {
  const QuizError(this.message);
  final String message;
}

List<String> parseQuestions(String raw) =>
    raw.split('\n').where((line) => line.trim().isNotEmpty).toList();

class QuizController extends ChangeNotifier {
  QuizState _state = const QuizLoading();
  QuizState get state => _state;

  Future<void> load(Future<String> Function() fetch) async {
    try {
      final raw = await fetch();                         // I/O: async, same isolate
      final questions = await compute(parseQuestions, raw); // CPU: worker isolate
      _state = QuizReady(questions);
    } on Exception catch (e) {
      _state = QuizError('Could not load quiz: $e');
    }
    notifyListeners();
  }
}

class QuizScreen extends StatelessWidget {
  const QuizScreen({super.key, required this.controller});
  final QuizController controller;

  @override
  Widget build(BuildContext context) {
    return ListenableBuilder(
      listenable: controller,
      builder: (context, _) => switch (controller.state) {
        QuizLoading() => const Center(child: CircularProgressIndicator()),
        QuizError(:final message) => Center(child: Text(message)),
        QuizReady(:final questions) => ListView.builder(
            itemCount: questions.length,
            itemBuilder: (context, i) => ListTile(
              leading: const Icon(Icons.quiz),   // const: built once, reused
              title: Text(questions[i]),
            ),
          ),
      },
    );
  }
}
```

What happens internally:

* `QuizState` is sealed, so the `switch` in `builder` must handle loading, error and ready. Adding a new state forces every screen to handle it.
* `const Center(child: CircularProgressIndicator())` and `const Icon(Icons.quiz)` are canonical objects created at compile time. On rebuild, Flutter sees the *identical* widget and skips rebuilding that subtree.
* `await fetch()` is I/O: the main isolate is free while it waits. `compute(parseQuestions, raw)` is CPU work: it runs in another isolate. `parseQuestions` is a top-level function, so it captures nothing unexpected.
* `notifyListeners()` tells `ListenableBuilder` to call `builder` again. Whoever creates the controller must call its `dispose()` when the screen goes away.
* The constructor uses `super.key`, a **super parameter** (Dart 2.17+) that forwards the argument to the parent constructor.

For how Flutter turns these widgets into pixels, see the [Flutter chapter](../../04-mobile-platform/flutter/README.md).

---

## 14. iOS Example — Swift Interop and Swift vs Dart

The same `eduverse/storage` channel needs an iOS implementation, written in Swift:

```swift
import Flutter
import Foundation

/// iOS side of the same `eduverse/storage` channel.
public final class StoragePlugin: NSObject, FlutterPlugin {
    public static func register(with registrar: FlutterPluginRegistrar) {
        let channel = FlutterMethodChannel(name: "eduverse/storage",
                                           binaryMessenger: registrar.messenger())
        registrar.addMethodCallDelegate(StoragePlugin(), channel: channel)
    }

    public func handle(_ call: FlutterMethodCall, result: @escaping FlutterResult) {
        switch call.method {
        case "freeBytes":
            let home = URL(fileURLWithPath: NSHomeDirectory())
            do {
                let values = try home.resourceValues(
                    forKeys: [.volumeAvailableCapacityForImportantUsageKey])
                // Int64 is delivered to Dart as an int.
                result(values.volumeAvailableCapacityForImportantUsage)
            } catch {
                result(FlutterError(code: "NO_DIR", message: error.localizedDescription,
                                    details: nil))
            }
        default:
            result(FlutterMethodNotImplemented)
        }
    }
}
```

What happens internally:

* `FlutterMethodChannel` must use the same name as the Dart side. The Dart code from Section 12 works unchanged on both platforms.
* `handle(_:result:)` runs on the iOS **main thread**. `FlutterResult` is a closure you call exactly once, with a value, a `FlutterError` or `FlutterMethodNotImplemented`.
* A Swift `Int64` (or `nil`) is encoded with the standard codec and arrives in Dart as `int` (or `null`).

Swift models the payment state as an enum with **associated values**, where Dart uses a sealed class hierarchy:

```swift
// Swift enums carry data directly; Dart models the same thing with sealed classes.
enum PaymentState {
    case idle
    case processing(attempt: Int)
    case succeeded(receiptId: String)
    case failed(code: String, retryable: Bool)
}

func label(_ state: PaymentState) -> String {
    switch state {                       // exhaustive, like Dart's switch
    case .idle: return "Pay now"
    case .processing(1): return "Processing…"
    case .processing(let attempt): return "Retrying (attempt \(attempt))…"
    case .succeeded(let id): return "Paid · \(id)"
    case .failed(_, true): return "Try again"
    case .failed(let code, _): return "Payment failed (\(code))"
    }
}

final class Student {                    // a class: reference type, managed by ARC
    let name: String
    let email: String?                   // Optional, like Dart's String?
    init(name: String, email: String? = nil) { self.name = name; self.email = email }
}

let ravi = Student(name: "Ravi")
print(label(.processing(attempt: 2)))
print(ravi.email?.count ?? 0)            // same ?. and ?? shape as Dart
if let email = ravi.email { print(email) } else { print("no email") }
```

Output:

```
Retrying (attempt 2)…
0
no email
```

| Concept | Dart | Swift |
| ------- | ---- | ----- |
| Absent value | `String?` (union with `Null`) | `String?` (`Optional<String>` enum) |
| Unwrap safely | promotion after `if (x != null)` | `if let x` / `guard let x` |
| Force unwrap | `x!` | `x!` |
| Closed set of cases with data | `sealed class` + subclasses | `enum` with associated values |
| Value types | none for classes (records are immutable values) | `struct`, `enum` (copied on assignment) |
| Memory management | tracing GC per isolate | **ARC** (reference counting) |
| Leak to watch for | reachable listeners and subscriptions | retain cycles between closures and `self` |
| Concurrency | isolates, no shared memory | actors and `async`/`await`, with `Sendable` checking |

> **Clarification:** Swift's ARC frees an object the moment its last strong reference disappears, so a cycle (a closure holding `self` that holds the closure) leaks unless one side is `weak`. Dart's tracing GC collects cycles automatically. Dart leaks happen when something *reachable from a root* still points at the object, such as a stream subscription in a global service.

---

## 15. React Native Example — Dart vs TypeScript

React Native engineers write TypeScript running on the **Hermes** JavaScript engine. TypeScript models a sealed class as a **discriminated union**:

```typescript
// TypeScript models Dart's sealed class as a discriminated union.
type PaymentState =
  | { kind: 'idle' }
  | { kind: 'processing'; attempt: number }
  | { kind: 'succeeded'; receiptId: string }
  | { kind: 'failed'; code: string; retryable: boolean };

function label(state: PaymentState): string {
  switch (state.kind) {
    case 'idle': return 'Pay now';
    case 'processing':
      return state.attempt === 1 ? 'Processing…' : `Retrying (attempt ${state.attempt})…`;
    case 'succeeded': return `Paid · ${state.receiptId}`;
    case 'failed': return state.retryable ? 'Try again' : `Payment failed (${state.code})`;
    default: {
      const unreachable: never = state;   // compile error if a case is missing
      return unreachable;
    }
  }
}

// Structural typing: any object with the right shape fits — unlike Dart,
// where a class must be declared to implement an interface.
interface HasEmail { email?: string | null }
const ravi = { name: 'Ravi', email: null };   // never declared as HasEmail
const emailLength = (s: HasEmail): number => s.email?.length ?? 0;

console.log(label({ kind: 'processing', attempt: 2 }));
console.log(emailLength(ravi));

// Types are erased: at runtime this is just an array.
const scores: unknown = [1, 2, 3];
console.log(Array.isArray(scores));
```

Output:

```
Retrying (attempt 2)…
0
true
```

What happens internally:

* The `never` assignment in `default` is TypeScript's exhaustiveness trick: if a new `kind` is added, `state` is no longer `never` there and compilation fails. Dart builds this check into `switch`.
* TypeScript types are **structural**: `ravi` was never declared as `HasEmail`, but it fits because its shape matches. Dart types are **nominal**: a class must say `implements` to fit an interface.
* All TypeScript types are **erased** when compiled to JavaScript, so runtime checks can only look at shapes (`Array.isArray`). Dart keeps types at runtime, and its soundness means a `String` variable really holds a `String`.

| Concept | Dart | TypeScript (React Native) |
| ------- | ---- | ------------------------- |
| Typing | Nominal, sound, reified | Structural, unsound by design, erased |
| Absent values | one `null` | `null` *and* `undefined` |
| Closed hierarchy | `sealed class` | discriminated union |
| Runtime | Dart VM (debug) / AOT machine code (release) | Hermes, with bytecode precompiled at build time |
| UI thread model | event loop on the main isolate | event loop on the JS thread |
| CPU parallelism | isolates | worklets/threads from libraries, or native modules |
| Native calls | platform channels (async), FFI (sync C) | TurboModules over **JSI** (sync or async C++) |
| Heap | Dart heap per isolate | JS heap in Hermes, separate from the native heap |

> **Note:** Both languages run app logic on one event loop and both use `async`/`await` over promises/futures. The big runtime difference is that JS objects live in the Hermes heap while native views live in the native heap, so React Native must manage two heaps. Flutter draws its own UI from Dart, so almost all app objects live in the Dart heap.

---

## 16. FinTech Example — Retries with One Idempotency Key

PayFlow's Dart SDK retries transient failures. Each retry must reuse the **same idempotency key**, so if the first attempt actually reached the server, the server returns the original result instead of charging twice ([Idempotency](../../05-fintech/idempotency/README.md)).

```dart
import 'dart:async';
import 'dart:math';

/// An extension type (Dart 3.3+): a zero-cost wrapper that stops a raw
/// String being passed where an idempotency key is expected.
extension type const IdempotencyKey(String value) {}

sealed class ChargeResult {}

class Charged extends ChargeResult {
  Charged(this.paymentId);
  final String paymentId;
}

class Declined extends ChargeResult {
  Declined(this.reason);
  final String reason;
}

class TransientFailure implements Exception {}

/// Retries transient failures with exponential backoff, reusing ONE key so
/// the server can deduplicate if an earlier attempt actually succeeded.
Future<ChargeResult> chargeWithRetry(
  Future<ChargeResult> Function(IdempotencyKey key) send, {
  required IdempotencyKey key,
  int maxAttempts = 3,
  Duration baseDelay = const Duration(milliseconds: 10),
}) async {
  for (var attempt = 1; ; attempt++) {
    try {
      return await send(key).timeout(const Duration(seconds: 2));
    } on TransientFailure {
      if (attempt == maxAttempts) rethrow;
      final delay = baseDelay * pow(2, attempt - 1).toInt();
      print('attempt $attempt failed; retrying in ${delay.inMilliseconds} ms');
      await Future<void>.delayed(delay);
    }
  }
}

Future<void> main() async {
  var calls = 0;
  final seenKeys = <String>{};

  Future<ChargeResult> fakeGateway(IdempotencyKey key) async {
    calls++;
    seenKeys.add(key.value);
    if (calls < 3) throw TransientFailure();
    return Charged('pay_123');
  }

  final result = await chargeWithRetry(fakeGateway,
      key: const IdempotencyKey('order-42-attempt'));

  final message = switch (result) {
    Charged(:final paymentId) => 'charged $paymentId',
    Declined(:final reason) => 'declined: $reason',
  };
  print('$message after $calls calls, keys used: ${seenKeys.length}');
}
```

Output:

```
attempt 1 failed; retrying in 10 ms
attempt 2 failed; retrying in 20 ms
charged pay_123 after 3 calls, keys used: 1
```

Language features at work:

* `extension type IdempotencyKey(String value)` (Dart 3.3+) costs nothing at runtime but stops a raw string, or the wrong string, being passed as the key.
* `ChargeResult` is sealed. If the team adds `RequiresAuthentication` for 3-D Secure, every `switch` over results stops compiling until it's handled.
* `.timeout(...)` turns a hung request into a `TimeoutException` instead of a spinner that never ends.
* Only `TransientFailure` is retried. A `Declined` result is a *value*, not an exception: a decline is a normal business outcome, never retried.
* `rethrow` after the last attempt keeps the original stack trace for crash reporting.

---

## 17. EdTech Example — An Offline Answer Outbox

Students take quizzes on unreliable connections. EduVerse records answers locally and uploads them in batches when the network returns ([Offline Learning](../../06-edtech/offline-learning/README.md)).

```dart
import 'dart:async';

typedef Answer = ({String quizId, int question, String choice});

/// Offline quiz answers queue up locally and sync in batches when online.
class AnswerOutbox {
  final _pending = <Answer>[];
  final _synced = StreamController<int>.broadcast();

  Stream<int> get syncedCounts => _synced.stream;
  int get pendingCount => _pending.length;

  void record(Answer a) => _pending.add(a);

  Future<void> flush(Future<bool> Function(List<Answer>) upload,
      {int batchSize = 2}) async {
    while (_pending.isNotEmpty) {
      final batch = _pending.take(batchSize).toList();
      if (!await upload(batch)) return;          // keep answers; retry later
      _pending.removeRange(0, batch.length);
      _synced.add(batch.length);
    }
  }

  Future<void> dispose() => _synced.close();
}

Future<void> main() async {
  final outbox = AnswerOutbox();
  final sub = outbox.syncedCounts.listen((n) => print('synced $n'));

  for (var q = 1; q <= 5; q++) {
    outbox.record((quizId: 'algebra-1', question: q, choice: 'B'));
  }

  var online = false;
  Future<bool> upload(List<Answer> batch) async => online;

  await outbox.flush(upload);
  print('offline, pending ${outbox.pendingCount}');

  online = true;
  await outbox.flush(upload);
  await Future<void>.delayed(Duration.zero);
  print('online, pending ${outbox.pendingCount}');

  await sub.cancel();
  await outbox.dispose();
}
```

Output:

```
offline, pending 5
synced 2
synced 2
synced 1
online, pending 0
```

* `typedef Answer = ({String quizId, int question, String choice});` is a **record type with named fields**. It's perfect for small, immutable value bundles, with equality included.
* `flush` stops at the first failed batch and keeps the remaining answers. Nothing is removed until the upload has succeeded.
* The `StreamController.broadcast()` lets several widgets (a badge, a progress bar) listen to sync progress. `dispose()` closes it, and the listener's subscription is cancelled.
* A real app persists the outbox in a database (such as `sqflite` or `drift`) so answers survive the app being killed. The in-memory list here shows the control flow only.

---

## 18. AI Example — Streaming Tokens and Ranking Off the Main Isolate

EduVerse's AI tutor streams its answer token by token, and ranks related lessons by embedding similarity ([Embeddings](../../07-ai/embeddings/README.md)).

```dart
import 'dart:async';
import 'dart:isolate';
import 'dart:math';

/// Simulates an AI tutor streaming tokens over the network.
Stream<String> tutorReply(String question) async* {
  for (final token in ['Photo', 'synthesis', ' turns', ' light', ' into', ' sugar.']) {
    await Future<void>.delayed(const Duration(milliseconds: 20));
    yield token;
  }
}

double cosine(List<double> a, List<double> b) {
  var dot = 0.0, na = 0.0, nb = 0.0;
  for (var i = 0; i < a.length; i++) {
    dot += a[i] * b[i];
    na += a[i] * a[i];
    nb += b[i] * b[i];
  }
  return dot / (sqrt(na) * sqrt(nb));
}

int rankClosest(List<double> query, List<List<double>> lessons) {
  var bestIndex = -1, bestScore = -1.0;
  for (var i = 0; i < lessons.length; i++) {
    final s = cosine(query, lessons[i]);
    if (s > bestScore) (bestIndex, bestScore) = (i, s);
  }
  return bestIndex;
}

/// Builds the isolate closure in its own small scope, so it captures only
/// [query] and [lessons] — not main's Completer or StreamSubscription.
Future<int> closestLesson(List<double> query, List<List<double>> lessons) =>
    Isolate.run(() => rankClosest(query, lessons));

Future<void> main() async {
  final buffer = StringBuffer();
  final done = Completer<void>();
  late final StreamSubscription<String> sub;

  sub = tutorReply('What is photosynthesis?').listen((token) {
    buffer.write(token);
    if (buffer.length > 25) {
      unawaited(sub.cancel());  // student tapped "Stop": stop consuming
      done.complete();
    }
  }, onDone: done.complete);
  await done.future;
  print('shown: "$buffer"');

  // Rank 2,000 cached lesson embeddings off the main isolate.
  final rng = Random(7);
  final lessons = [
    for (var i = 0; i < 2000; i++) [for (var d = 0; d < 64; d++) rng.nextDouble()],
  ];
  final query = lessons[123];
  final best = await closestLesson(query, lessons);
  print('closest lesson: $best');
}
```

Output:

```
shown: "Photosynthesis turns light"
closest lesson: 123
```

* Tokens arrive as a `Stream<String>` and are appended to a `StringBuffer`, which avoids the O(k²) cost of repeated string `+`.
* When the student taps "Stop", `sub.cancel()` stops the subscription. For an `async*` generator, cancelling also stops the generator at its next `yield`, so no more tokens are produced. With a real HTTP stream, cancelling closes the connection, which saves data and server cost.
* Ranking 2,000 embeddings of 64 dimensions is 128,000 multiply-adds: small here, but real indexes are much larger, so it runs in `Isolate.run`.
* `closestLesson` builds the isolate closure in its own small function. An earlier version created it inside `main`, captured the same context as the `Completer`, and failed with `object is unsendable`: the pitfall from Section 6.
* Lesson 123 is the closest to itself (cosine similarity 1.0), which is a quick sanity check.

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing a Flutter app used by millions, you would enable strict analysis options and lints for unawaited futures across every package, so async errors can't be dropped silently. |
| **Razorpay** | If designing a Flutter checkout plugin, you would model payment results as a sealed class so merchants' `switch` statements fail to compile when a new result type is added, rather than misbehaving at runtime. |
| **Juspay** | If designing a payments SDK that wraps native Kotlin and Swift SDKs, you would generate the platform channel code with Pigeon so the Dart, Kotlin and Swift APIs can't drift apart. |
| **PhonePe** | If designing a Flutter screen that verifies a signed QR payload, you would call a shared C crypto library through FFI rather than duplicating the logic in Kotlin and Swift behind a channel. |
| **Physics Wallah** | If designing offline lesson downloads, you would parse large lesson manifests in an isolate and stream download progress to the UI with a cancellable `Stream`. |
| **Teachmint** | If designing a classroom app for low-end devices, you would make widgets `const` wherever possible and keep CPU work off the main isolate to stay inside the frame budget. |

---

## 20. Architecture Insight

A Staff Engineer treats Dart's language features as **architecture tools**: they decide which mistakes are impossible, which are caught by the compiler, and which are left to tests and production.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| State modelling | Nullable fields and flags: quick, invalid combinations possible | Sealed classes: more types, impossible states unrepresentable |
| Null handling | `!` and `late`: less code, runtime crashes | Promotion and explicit handling: more code, compile-time safety |
| Concurrency | `async` on the main isolate: simple, can jank | Isolates: smooth UI, copying cost and more complexity |
| Native access | Platform channels: easy, async, any platform API | FFI: fast, synchronous, C only and manual memory |
| Type strictness | Default analyzer: friendlier | Strict casts and inference: more annotations, fewer `dynamic` bugs |
| Public SDK classes | Open classes: flexible for users | `final` / `interface` / `sealed`: freedom to evolve without breaking users |

How experienced teams apply this:

* **Make illegal states unrepresentable** with sealed classes, records and non-nullable types.
* **Turn on strict analysis and async lints on day one**; retrofitting them onto a large codebase is expensive.
* **Classify work as I/O or CPU**: I/O uses `async`; CPU work longer than about a frame goes to an isolate.
* **Own every subscription**: whoever calls `listen` cancels; whoever creates a controller closes it.
* **Use class modifiers in SDKs** so the public surface is deliberate.
* **Generate interop code** (Pigeon, ffigen) instead of hand-writing stringly typed glue.

Experienced engineers ask:

> "Which of these bugs can the compiler catch for us, and which have we left for our users to find?"

---

## 21. Design Decision Lab

**Scenario:** EduVerse's AI tutor needs to count tokens in the student's question as they type, to warn before they exceed the model's limit. The tokenizer is an existing C library, already compiled for Android and iOS. It is called on every keystroke.

**Should the team:**

* **Option A** — Expose the tokenizer through a platform channel: Dart calls Kotlin (which calls C through JNI) and Swift (which calls C directly), and awaits the reply?
* **Option B** — Call the C library directly from Dart with `dart:ffi`, using bindings generated by `ffigen`?

<!-- diagram: diagrams/14-ffi-decision.mmd -->
```mermaid
flowchart TB
    Start["tokenize on every keystroke<br/>C library on both platforms"] --> A
    Start --> B
    subgraph A["Option A — platform channel"]
        A1["Dart → Kotlin/Swift → JNI/C"] --> A2["async hop + codec<br/>per call, two glue layers"]
    end
    subgraph B["Option B — dart:ffi"]
        B1["Dart → C directly"] --> B2["synchronous call<br/>one binding, manual memory"]
    end
    A ~~~ B
    B --> Pick["Choose B<br/>channels stay for OS APIs"]
```

**Discussion:** Option A works, and is the right tool for platform APIs like storage or payments SDKs. But here it adds two layers of glue (Kotlin plus JNI, and Swift) that must stay in sync, and every keystroke pays for encoding the text, an asynchronous hop to the platform main thread, and decoding the reply. Results can also arrive out of order relative to fast typing unless the code tracks request IDs.

Option B calls the C function directly and synchronously, from one Dart binding shared by both platforms. There's no codec and no thread hop, and the result is available in the same frame. The costs are manual native memory management (`toNativeUtf8` plus `free`, or an `Arena`) and the fact that a slow C call blocks the calling isolate. Tokenizing a short question is quick, and a very long document can be tokenized in an isolate with the same binding.

Production teams choose **Option B** for high-frequency calls into C libraries, and keep **platform channels for OS and vendor SDK APIs** that only exist in Kotlin or Swift.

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

* Dart is a sound, statically typed, object-oriented language. Its JIT gives Flutter hot reload, and its AOT compiler gives fast native release builds.
* `var`, `final` and `const` control reassignment and compile-time constancy; type inference is static, not dynamic.
* Sound null safety makes types non-nullable by default; flow analysis promotes checked locals, while `!` and `late` move checks to runtime.
* Classes, mixins, extensions, enhanced enums, sealed classes, records and patterns let you model data so the compiler checks every case.
* Each isolate has its own heap and event loop. Microtasks run before events, and `async` code still runs on the same isolate.
* CPU-heavy work goes to `Isolate.run`; messages are copied, and closures must not capture unsendable objects.
* Platform channels call Kotlin and Swift asynchronously; FFI calls C synchronously.
* Strict `analysis_options.yaml` settings and async lints catch the most common Dart bugs before they ship.

**Next chapters:** [Memory Fundamentals](../../01-computer-science-foundations/01-memory-fundamentals/README.md) · [Concurrency Basics](../../01-computer-science-foundations/07-concurrency-basics/README.md) · [Flutter](../../04-mobile-platform/flutter/README.md)
