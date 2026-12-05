# Java — Homework

## Exercise 1

Predict each line of output, then explain each one.

```java
public class Ex1 {
    public static void main(String[] args) {
        Integer a = 100, b = 100, c = 200, d = 200;
        String s = "UPI", t = "U" + "PI", u = new String("UPI");
        Long fee = 0L;
        System.out.println(a == b);
        System.out.println(c == d);
        System.out.println(s == t);
        System.out.println(s == u);
        System.out.println(s.equals(u));
        System.out.println(fee.equals(0));
    }
}
```

## Exercise 2

PayFlow blocks fraudulent merchants with a `HashSet`. The check never seems to work. Predict the output, explain the bug, and fix it.

```java
import java.util.HashSet;
import java.util.Set;

public class Ex2 {
    static final class MerchantId {
        final String value;
        MerchantId(String value) { this.value = value; }
        @Override public boolean equals(Object o) {
            return o instanceof MerchantId m && m.value.equals(value);
        }
    }

    public static void main(String[] args) {
        Set<MerchantId> blocked = new HashSet<>();
        blocked.add(new MerchantId("m_42"));
        System.out.println(blocked.contains(new MerchantId("m_42")));
        System.out.println(blocked.size());
    }
}
```

## Exercise 3

Write a generic method `copyInto(src, dst)` that copies every element of `src` into `dst`, such that all of these compile, given `CardPayment implements Payment`:

```java
List<CardPayment> cards = …;
List<Payment> ledger = new ArrayList<>();
List<Object> audit = new ArrayList<>();
copyInto(cards, ledger);
copyInto(cards, audit);
```

Explain your choice of wildcards.

## Exercise 4

This EduVerse screen sometimes stays in memory after the user leaves it. Find the leak, explain the reference chain, and give two fixes.

```java
public class LessonActivity extends AppCompatActivity {
    private final Handler handler = new Handler(Looper.getMainLooper());

    @Override protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_lesson);
        handler.postDelayed(new Runnable() {
            @Override public void run() {
                findViewById(R.id.reminder).setVisibility(View.VISIBLE);
            }
        }, 10 * 60 * 1000);   // show a reminder after 10 minutes
    }
}
```

## Exercise 5

PayFlow's SDK supports Android API 21 and up, built with a recent AGP and Java 17 source compatibility. For each item, say whether it's safe to use in the SDK and why: (a) lambdas; (b) `var`; (c) `java.time.Instant`; (d) switch expressions; (e) `Executors.newVirtualThreadPerTaskExecutor()`.

---

# Model Homework Answers

### Exercise 1

```text
true
false
true
false
true
false
```

* `a == b` → **true**: autoboxing uses `Integer.valueOf`, which returns cached objects for −128 to 127, so both are the same object.
* `c == d` → **false**: 200 is outside the cache, so two different `Integer` objects are created.
* `s == t` → **true**: `"U" + "PI"` is a compile-time constant, so the compiler folds it to `"UPI"` and both refer to the same interned string.
* `s == u` → **false**: `new String` always creates a new object.
* `s.equals(u)` → **true**: same characters.
* `fee.equals(0)` → **false**: `0` is boxed to an `Integer`, and `Long.equals` returns `false` for any non-`Long` — a classic trap with mixed boxed types.

The lesson: use `equals` (with matching types) for boxed values and strings; `==` results depend on caching and compiler details.

---

### Exercise 2

Output (in practice):

```text
false
1
```

`MerchantId` overrides `equals` but not `hashCode`, so it inherits identity-based `Object.hashCode`. The two `MerchantId("m_42")` objects are equal but (almost always) have different hash codes, so `contains` searches a different bucket and never calls `equals`. The blocked merchant gets through.

Fix: override `hashCode` consistently with `equals`, or — simplest — use a record:

```java
record MerchantId(String value) { }
```

Records generate `equals`, `hashCode` and `toString` from their components, so `contains` now prints `true`. Keep key fields immutable too: changing a field used by `hashCode` after insertion strands the object in the wrong bucket.

---

### Exercise 3

```java
/** Copies every element of src into dst. */
static <T> void copyInto(List<? extends T> src, List<? super T> dst) {
    for (T item : src) dst.add(item);
}
```

* `src` only **produces** values, so it's `? extends T` — a list of any subtype of `T` can be read as `T`.
* `dst` only **consumes** values, so it's `? super T` — any list that can hold a `T` can receive it.
* For `copyInto(cards, ledger)`, `T` is inferred so that `List<CardPayment>` fits `? extends T` and `List<Payment>` fits `? super T` (for example `T = CardPayment`). `List<Object>` works for the same reason.

Without wildcards (`List<T> src, List<T> dst`), both lists would need exactly the same element type, and neither call would compile. This is PECS: Producer `extends`, Consumer `super`.

---

### Exercise 4

**The chain:** the anonymous `Runnable` is an inner class, so it holds an implicit reference to `LessonActivity`. `postDelayed` puts a `Message` holding the `Runnable` in the main thread's `MessageQueue` for 10 minutes. The main `Looper` is a GC root, so: `Looper` → `MessageQueue` → `Message` → `Runnable` → `LessonActivity` → its whole view hierarchy. If the user leaves after 1 minute, the `Activity` can't be collected for another 9 minutes. LeakCanary would report exactly this chain.

**Fix 1 — remove callbacks with the lifecycle:**

```java
@Override protected void onDestroy() {
    handler.removeCallbacksAndMessages(null);   // drop pending messages for this handler
    super.onDestroy();
}
```

**Fix 2 — don't capture the `Activity`:** use a static nested class holding a `WeakReference<LessonActivity>`, and do nothing if it has been cleared or the `Activity` is finishing. Better still in modern code, move the timer into a `ViewModel` (or use a lifecycle-aware coroutine in Kotlin) so it's cancelled automatically.

---

### Exercise 5

| Item | Safe on API 21+? | Why |
| ---- | ---------------- | --- |
| (a) Lambdas | **Yes** | D8 desugars them into synthetic classes for every API level |
| (b) `var` | **Yes** | Pure compile-time type inference; no runtime trace |
| (c) `java.time.Instant` | **Only with core library desugaring** | Built in from API 26; for 21–25 enable `isCoreLibraryDesugaringEnabled`, which adds a backport to the DEX (and to merchants' apps) |
| (d) Switch expressions | **Yes** | Compile to ordinary switch bytecode with Java 14+ source level supported by the AGP |
| (e) Virtual threads | **No** | Not part of Android's API surface; use executors in Java or coroutines in Kotlin |

For an SDK, (c) has an extra cost: core library desugaring must also be enabled in every merchant's app build if the SDK relies on it, so many SDKs avoid `java.time` in public APIs or document the requirement clearly.
