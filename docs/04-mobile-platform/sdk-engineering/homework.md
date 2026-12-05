# SDK Engineering — Homework

## Exercise 1

For each change to PayFlow's public Kotlin API, say whether it is source compatible, binary compatible, and which version part (major, minor, patch) it requires:

(a) Add a new method `PayFlow.refund(paymentId: String)`.
(b) Add `currency: String = "INR"` to `charge(amountPaise: Long)` without annotations.
(c) Same as (b), with `@JvmOverloads`.
(d) Add an abstract method `onRetry()` to the public interface `CheckoutListener`.
(e) Add a property `fee: Long` to the public `data class Receipt(val id: String, val amount: Long)`.
(f) Fix a bug where `Failed.message` was empty.

## Exercise 2

PayFlow is at 2.4.1. Using the rules in the [Dart example](./README.md#11-dart-example), what version should each release have: (a) two bug fixes; (b) one bug fix and a new optional API; (c) a new API and the removal of a deprecated one? A merchant declares `^2.4.0`. Which of 2.3.9, 2.4.0, 2.9.3 and 3.0.0 can their package manager pick?

## Exercise 3

PayFlow's Android SDK wants to upgrade from OkHttp 4.12 to OkHttp 5. A large merchant's app uses OkHttp 4.12 directly, and so does another SDK it embeds. What does Gradle do when the app is built, what can go wrong, and what are PayFlow's options?

## Exercise 4

A reference merchant app is 18.2 MB to download without PayFlow and 20.9 MB with it (release build, R8). PayFlow's size budget is 2.0 MB. The SDK's measured contributions are: core 0.9 MB, cards 0.5 MB, UPI 0.3 MB, wallets 0.6 MB, net banking 0.4 MB. Is the SDK within budget? What would a merchant that only accepts cards and UPI download if PayFlow shipped modular artifacts?

## Exercise 5

Review this proposed Android SDK API and list every problem you can find:

```kotlin
data class PaymentResult(val id: String, val status: String)

object PayFlowSdk {
    fun init(activity: Activity, key: String) {
        val config = OkHttpClient().newCall(Request.Builder().url(CONFIG_URL).build()).execute()
        // ... parse config, keep `activity` for later
    }

    fun pay(amount: Double, listener: (PaymentResult) -> Unit, client: OkHttpClient) {
        // throws IllegalStateException if init wasn't called
        // listener is invoked on the SDK's network thread
    }
}
```

---

# Model Homework Answers

### Exercise 1

| Change | Source | Binary | Version |
| ------ | :----: | :----: | ------- |
| (a) New method | ✓ | ✓ | Minor |
| (b) Default parameter, no annotation | ✓ (Kotlin callers) | ✗ — `charge(long)` disappears | Major (or fix it as in c) |
| (c) With `@JvmOverloads` | ✓ | ✓ | Minor |
| (d) Abstract interface method | ✗ for implementers | ✗ | Major — or add it with a default implementation |
| (e) Property on a public data class | ✗ | ✗ — constructor, `copy`, `componentN` change | Major — avoid public data classes in SDK APIs |
| (f) Bug fix | ✓ | ✓ | Patch |

---

### Exercise 2

(a) **2.4.2** (b) **2.5.0** (c) **3.0.0** — the most serious change decides.

`^2.4.0` means `>=2.4.0 <3.0.0`:

| Version | Allowed? |
| ------- | :------: |
| 2.3.9 | No (below 2.4.0) |
| 2.4.0 | Yes |
| 2.9.3 | Yes |
| 3.0.0 | No (new major) |

---

### Exercise 3

Gradle builds one dependency graph for the whole app and, by default, resolves each library to the **highest requested version** — OkHttp 5. The merchant's own code and the other SDK were compiled against OkHttp 4.12 and now run against 5. Any API they use that changed or was removed between majors can fail at compile time (for the merchant's code) or at runtime with `NoSuchMethodError` or `NoClassDefFoundError` (for the precompiled SDK) — in production, possibly only on rarely used paths.

PayFlow's options:

* **Stay on the compatible range** (4.x) during the 2.x line, and move to OkHttp 5 in PayFlow 3.0, announced in advance — the usual choice.
* **Reduce the dependency**: use platform networking (`HttpURLConnection`) for PayFlow's few requests, removing the conflict entirely.
* **Shade** a private, relocated copy of OkHttp — avoids the conflict but duplicates code and size, and PayFlow must patch it for security issues itself.
* Never expose OkHttp types in PayFlow's public API, so the choice can change later without breaking merchants.

---

### Exercise 4

* Measured increase: 20.9 − 18.2 = **2.7 MB**, which is **over** the 2.0 MB budget (and matches the module sum 0.9 + 0.5 + 0.3 + 0.6 + 0.4 = 2.7 MB).
* With modular artifacts, a cards-and-UPI merchant downloads core + cards + UPI = 0.9 + 0.5 + 0.3 = **1.7 MB**, within budget.

Modularity moves the cost to merchants who actually use each payment method, at the price of more artifact combinations to test.

---

### Exercise 5

* **`data class PaymentResult`**: adding a field later breaks binaries; `status: String` is stringly typed. Use a sealed class of result types.
* **`init` takes an `Activity`** and keeps it: leaks the Activity and its views. Use `context.applicationContext`.
* **`init` does a synchronous network call**: blocks the caller (probably the main thread at app start, causing an ANR or `NetworkOnMainThreadException`) and adds to cold start. Store config only; fetch lazily in the background, with cached defaults.
* **`OkHttpClient()` created per call**: wasteful (each client has its own connection pool and threads).
* **OkHttp type in the public API** (`client: OkHttpClient`): ties the SDK's API to a dependency's major version.
* **`amount: Double`**: floating-point money; use `Long` paise or a server-created order token.
* **Kotlin lambda for the listener**: awkward from Java; prefer a `fun interface`.
* **Throws `IllegalStateException`** into host code: return a `Failed("NOT_INITIALIZED")` result instead.
* **Listener on the SDK's network thread**: hosts will update UI from the wrong thread and crash. Deliver on the main thread, exactly once.
* **No idempotency key and no threading or error documentation**, so retries can double-charge and hosts must guess the contract.
