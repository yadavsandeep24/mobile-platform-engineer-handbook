# Kotlin Multiplatform — Homework

## Exercise 1

A Swift implementation converts amounts with `Int64(Double(text)! * 100)`. For each input — `"19.99"`, `"0.29"`, `"1.15"`, `"4.35"`, `"10.10"`, `"0.07"` — compute what it produces and whether it's correct. Would rounding instead of truncating fix it completely? What does the shared `parseRupeesToPaise` do differently?

## Exercise 2

Place each piece of PayFlow code in a source set (`commonMain`, `androidMain`, `iosMain`, or native app code), and justify: (a) the UPI ID regex; (b) reading a key from the Android Keystore; (c) the checkout state machine; (d) the SwiftUI payment sheet; (e) generating a UUID; (f) JSON models for the payments API.

## Exercise 3

Write down how Swift sees this Kotlin API when exported through the Objective-C header (without SKIE). Mention types, default arguments, sealed results and the suspend function.

```kotlin
class RetryPolicy(val maxAttempts: Int = 3, val baseDelayMs: Long = 500)

sealed interface SyncResult {
    data object UpToDate : SyncResult
    data class Updated(val changes: Int) : SyncResult
}

class SyncEngine(private val policy: RetryPolicy) {
    suspend fun sync(): SyncResult = SyncResult.UpToDate
}
```

## Exercise 4

An iOS `QuizScreenModel` (Swift class) holds a shared Kotlin `QuizTimer`. It sets `timer.onTick = { seconds in self.remaining = seconds }`, and the Kotlin timer stores that closure. When the quiz screen closes, neither object is freed. Explain why, and fix it.

## Exercise 5

EduVerse ships three separate Kotlin/Native frameworks to iOS: `Scoring`, `Sync` and `Networking`, and `Sync` exposes a `Networking.HttpClient` type in its API. Assume each framework embeds about 2 MB of Kotlin/Native runtime and standard library (illustrative). What are the size and type-compatibility problems, and what's the fix?

---

# Model Homework Answers

### Exercise 1

| Input | `Double × 100` | Truncated | Correct? |
| ----- | -------------: | --------: | :------: |
| 19.99 | 1998.9999999999998 | 1998 | No (1999) |
| 0.29 | 28.999999999999996 | 28 | No (29) |
| 1.15 | 114.99999999999999 | 114 | No (115) |
| 4.35 | 434.99999999999994 | 434 | No (435) |
| 10.10 | 1010.0 | 1010 | Yes |
| 0.07 | 7.000000000000001 | 7 | Yes |

Four of six inputs lose a paisa, because most decimal fractions can't be represented exactly in binary floating point. Rounding to the nearest integer fixes these cases, but it's still fragile: it depends on every developer remembering to round, on every platform, after every calculation — and any arithmetic done on `Double` before rounding can accumulate error.

`parseRupeesToPaise` never creates a `Double`: it splits the text into whole rupees and at most two paise digits, and computes `rupees × 100 + paise` with integers. It's exact by construction, and it's one implementation for both platforms.

---

### Exercise 2

| Code | Source set | Why |
| ---- | ---------- | --- |
| (a) UPI ID regex | `commonMain` | Pure logic that must be identical |
| (b) Keystore read | `androidMain` (behind a common interface) | Android-only API |
| (c) Checkout state machine | `commonMain` | Same transitions and rules everywhere |
| (d) SwiftUI sheet | Native iOS app | UI stays native |
| (e) UUID | `expect` in `commonMain`; `actual` in `androidMain` and `iosMain` | Each platform has its own secure UUID API |
| (f) JSON models | `commonMain` with kotlinx.serialization | One schema |

---

### Exercise 3

* `RetryPolicy` becomes a Swift class with `init(maxAttempts: Int32, baseDelayMs: Int64)`. Kotlin `Int` is 32-bit, so Swift sees `Int32`. **Default arguments aren't exported**, so Swift must pass both values: `RetryPolicy(maxAttempts: 3, baseDelayMs: 500)`.
* `SyncResult` becomes a protocol. `UpToDate` becomes a class `SyncResultUpToDate` with a `shared` instance; `Updated` becomes `SyncResultUpdated` with a `changes: Int32` property.
* `sync()` becomes `func sync() async throws -> any SyncResult` (backed by a completion-handler method in Objective-C).
* Swift must use `if let u = result as? SyncResultUpdated` or a `switch` with type patterns and a `default` case, since Swift can't know the hierarchy is closed. SKIE would generate an exhaustive Swift enum and default-argument overloads.

---

### Exercise 4

It's a **cross-boundary retain cycle**: the Swift model strongly holds the Kotlin timer, and the Kotlin timer holds a closure that strongly captures the Swift model (`self`). Kotlin's GC can't collect the timer because Swift holds an ARC reference to it, and ARC can't free the model because the closure, owned by a Kotlin object, holds it.

Fix: capture weakly — `timer.onTick = { [weak self] seconds in self?.remaining = seconds }` — and also stop the timer and clear `onTick` when the screen disappears. Better still, expose ticks as a cancellable stream that the screen's `Task` consumes, so cancellation ends the subscription automatically.

---

### Exercise 5

* **Size:** each framework embeds its own runtime and standard library: about 3 × 2 MB = 6 MB instead of about 2 MB — roughly 4 MB wasted (with the illustrative figure).
* **Types:** each framework gets its own copy of every Kotlin type it uses. `Networking.HttpClient` and the `HttpClient` that `Sync` was compiled against are different, incompatible types in Swift. You can't pass one framework's object to another.
* **Fix:** build **one umbrella framework** that depends on the `Scoring`, `Sync` and `Networking` Gradle modules and exports the APIs Swift needs (`export(project(":networking"))`). One runtime, one set of types.
