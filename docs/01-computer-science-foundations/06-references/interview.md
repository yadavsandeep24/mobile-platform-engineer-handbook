# References — Interview Questions

## Beginner

1. What is a reference, and how is it different from a value?
2. What happens when you assign one object variable to another?
3. What is the difference between `==` and `===` in Kotlin?
4. Is Kotlin (or Java) pass-by-value or pass-by-reference?
5. What is a null reference, and how do Kotlin, Dart, and Swift handle it?

## Intermediate

1. What is the difference between a shallow copy and a deep copy?
2. Why is a Kotlin `List` not necessarily immutable?
3. Why must `equals` and `hashCode` be overridden together?
4. What is the difference between strong, weak, and soft references?
5. In Swift, what's the difference between `weak` and `unowned`?

## Senior

1. How do memory leaks happen in a garbage-collected language like Kotlin?
2. Why does mutating a list in place fail to update Compose, Flutter, or React UIs?
3. How would you find and fix an Activity leak on Android?
4. Why is shared mutable state dangerous, and what are the alternatives?
5. When is it appropriate to use `WeakReference`, and when is it a code smell?

## Staff Engineer

1. Design the public API of a payments SDK so host apps can't corrupt its state or leak through it.
2. How would you introduce an "immutable by default" culture into a large codebase without hurting performance?
3. A long-running app shows memory growing slowly over days. How do you approach finding reference-related leaks at scale?

---

# Model Interview Answers

## Beginner

### Q1. What is a reference, and how is it different from a value?

**Answer**

A value holds the data itself — an `Int` variable contains the number. A reference holds a handle to an object stored elsewhere on the heap. Copying a value creates independent data; copying a reference creates another handle to the same object, so a change made through one reference is visible through the other.

---

### Q2. What happens when you assign one object variable to another?

**Answer**

Only the reference is copied. Both variables now point to the same object — they're aliases. Mutating the object through either variable changes what both see. Reassigning one variable to a new object doesn't affect the other. To get an independent object, you must copy it explicitly.

---

### Q3. What is the difference between `==` and `===` in Kotlin?

**Answer**

`===` checks identity: are both references pointing to the same object? `==` checks equality by calling `equals()`, which compares values if the class overrides it (as `data class` does), and otherwise falls back to identity. Two separately created `Student(101, "Rahul")` data class instances are `==` but not `===`.

---

### Q4. Is Kotlin (or Java) pass-by-value or pass-by-reference?

**Answer**

Always pass-by-value — but for objects, the value passed is the reference. So the function can mutate the caller's object through that reference, and the caller will see the change, but reassigning the parameter to a new object only changes the function's local copy. This is sometimes called "call by sharing".

---

### Q5. What is a null reference, and how do Kotlin, Dart, and Swift handle it?

**Answer**

A null reference points to no object; using it as if it did causes a crash such as `NullPointerException`. Kotlin separates nullable (`String?`) and non-null (`String`) types and requires safe calls or checks before use. Dart's sound null safety does the same, and Swift uses optionals (`String?`) that must be unwrapped. All three move "might be missing" from a runtime crash to a compile-time check.

---

## Intermediate

### Q1. What is the difference between a shallow copy and a deep copy?

**Answer**

A shallow copy duplicates the container but shares the elements — `list.toMutableList()` and `data class copy()` are shallow. A deep copy duplicates the container and every object reachable from it. A shallow copy is fully independent only when the elements are immutable; if they're mutable, changing an element through the copy changes the original too.

---

### Q2. Why is a Kotlin `List` not necessarily immutable?

**Answer**

`List` is a read-only interface: it offers no methods to modify the list through that reference. But the underlying object may be a `MutableList` that someone else still holds and modifies — and you'll see those changes. For a true snapshot, copy it with `toList()`, or use an immutable collection type such as those in `kotlinx.collections.immutable`.

---

### Q3. Why must `equals` and `hashCode` be overridden together?

**Answer**

Hash-based collections use `hashCode` to find the bucket and `equals` to find the match within it. The contract says equal objects must have equal hash codes. If you override `equals` but not `hashCode`, two equal objects can land in different buckets, so `set.contains(x)` returns false even though an equal element is present, and maps can hold duplicate keys. Kotlin `data class` generates both consistently.

---

### Q4. What is the difference between strong, weak, and soft references?

**Answer**

A strong reference keeps its object alive as long as the reference is reachable — that's every ordinary variable. A weak reference doesn't keep the object alive; once no strong references remain, the object can be collected and the weak reference returns null. A soft reference (JVM) is cleared only when memory runs low; Android's documentation recommends `LruCache` over soft references for caches, because the runtime gives you little control over when they're cleared.

---

### Q5. In Swift, what's the difference between `weak` and `unowned`?

**Answer**

Both avoid increasing the strong reference count, so they break retain cycles. `weak` must be an optional `var` and automatically becomes `nil` when the object is freed — safe to use when the object might go away first. `unowned` is non-optional and does not become `nil`; accessing it after the object is freed crashes. Use `unowned` only when the referenced object is guaranteed to outlive the reference, such as a child pointing to a parent that owns it.

---

## Senior

### Q1. How do memory leaks happen in a garbage-collected language like Kotlin?

**Answer**

The GC frees only unreachable objects, so a leak is an object that is still reachable but no longer needed. Typical causes: a singleton or static field holding an `Activity` or `View`; listeners registered with a long-lived object and never removed; coroutines or threads outliving the screen that started them while capturing it; and unbounded caches. The fix is to remove or scope the reference: unregister in the matching lifecycle callback, use `viewModelScope` / `lifecycleScope`, pass `applicationContext`, and bound caches.

---

### Q2. Why does mutating a list in place fail to update Compose, Flutter, or React UIs?

**Answer**

These frameworks detect changes by comparing the new state with the old — by reference or by equality. Mutating a list doesn't create a new value: Compose's `mutableStateOf` isn't assigned a new object, Flutter's `ValueNotifier` sees the same object and skips notifying, and React's `Object.is` comparison sees the same array and bails out. The fix is to treat state as immutable and assign a new list (`list + item`, `[...list, item]`), or use framework collections designed to be observed, like `mutableStateListOf`.

---

### Q3. How would you find and fix an Activity leak on Android?

**Answer**

Add LeakCanary to debug builds; it detects destroyed Activities, Fragments, and ViewModels that are still reachable and prints the reference chain from a GC root. Alternatively, rotate or navigate repeatedly and take a heap dump in Android Studio, filtering for destroyed Activity instances. Read the chain to find the offending reference — commonly a singleton, a static field, a registered listener, an anonymous inner class, or a running job. Fix it by removing the reference or scoping it to the lifecycle, then add a regression test or keep LeakCanary in CI instrumentation runs.

---

### Q4. Why is shared mutable state dangerous, and what are the alternatives?

**Answer**

When several components can change the same object, any of them can break the others' assumptions, and the order of changes decides the result — on multiple threads that becomes a data race. It also makes bugs hard to trace because the change can come from anywhere. Alternatives: immutable values that are replaced rather than modified; a single owner (store, ViewModel, actor) that applies changes through explicit operations; and passing snapshots across boundaries. `StateFlow` with immutable data classes is the standard Android pattern.

---

### Q5. When is it appropriate to use `WeakReference`, and when is it a code smell?

**Answer**

It's appropriate when an object must refer to something it doesn't own and must not keep alive: a cache of metadata keyed by objects (`WeakHashMap`), observer registries in libraries that can't rely on callers to unregister, or back-references in object graphs under ARC. It's a code smell when used to paper over unclear lifecycles — wrapping an `Activity` in a `WeakReference` inside a singleton instead of scoping the work to the lifecycle. If you know when something should stop, model that explicitly; weak references make lifetime nondeterministic.

---

## Staff Engineer

### Q1. Design the public API of a payments SDK so host apps can't corrupt its state or leak through it.

**Answer**

Inputs: accept read-only types (`List`, immutable data classes) and copy them into internal snapshots on entry; validate and compute derived values such as the total once. Internal state: immutable values owned by a single store with explicit transitions, so late events can't overwrite terminal states. Outputs: return immutable results and never expose internal mutable collections. Lifetime: never retain host `Activity`, `View`, or `Context` beyond `applicationContext`; deliver results through lifecycle-aware mechanisms (Activity Result APIs, `Flow`) rather than stored callbacks, and clear everything on completion or cancellation. Enforce with API review checklists, LeakCanary in sample-app tests, and contract tests that mutate inputs after calling the SDK.

---

### Q2. How would you introduce an "immutable by default" culture into a large codebase without hurting performance?

**Answer**

Start with conventions and tooling: `val` and read-only types by default, data classes for state, lint rules flagging public mutable collections and `var` in state classes. Apply it first where bugs cluster — UI state, cross-module APIs, and concurrency boundaries. Address performance with evidence: immutable updates of small objects are cheap, persistent collections handle large ones, and genuinely hot paths can keep local mutability hidden behind an immutable interface. Measure allocation rate and frame times before and after. Document the "one owner, immutable snapshots" pattern with reference implementations so it spreads through code review.

---

### Q3. A long-running app shows memory growing slowly over days. How do you approach finding reference-related leaks at scale?

**Answer**

Confirm with production telemetry: memory footprint by session length and app uptime, and low-memory kills by uptime. Reproduce with automated long-running scenarios — repeated navigation, background/foreground cycles, many payments — and take periodic heap dumps, comparing instance counts and retained sizes between them to find classes that only grow. Typical culprits: listener registries, caches without bounds, global maps keyed by IDs that never expire, and leaked screens. Fix by bounding or scoping each, add LeakCanary and heap-growth assertions to the long-running tests in CI, and track footprint versus uptime as a release metric.
