# Chapter 6 – References

> **Volume 1 – Computer Science Foundations**
>
> *"A reference is a promise to find something — and a reason for it to stay alive."*

---

## 1. Introduction

EduVerse adds a "Mark attendance" screen with a **Cancel** button. The teacher edits a draft; Cancel should throw the draft away, and Save should keep it.

```kotlin
val attendance: MutableList<Boolean> = loadAttendance(classId)
val draft = attendance              // "make a draft"

draft[3] = false                    // teacher unticks a student
// teacher taps Cancel…
```

But Cancel doesn't work. The original attendance has already changed. There was never a draft — `draft` and `attendance` are **two names for the same list**.

A week later, the same team sees memory grow every time a teacher opens and closes the screen. LeakCanary shows that a destroyed `AttendanceActivity` is still alive: a singleton event bus holds a listener, the listener captures the Activity, and the Activity holds its entire view tree.

Both bugs come from the same concept. A **reference** is a handle to an object on the heap ([Chapter 3](../03-stack-vs-heap/README.md#5-stack-and-heap-representation)). References cause two families of bugs:

* **Sharing bugs** — two references to one object, and a change through one surprises the other.
* **Lifetime bugs** — an object stays alive as long as anything references it, even when nobody needs it anymore.

This chapter explains how references work, how each platform lets you control sharing and lifetime, and the habits that prevent both kinds of bug.

<!-- diagram: diagrams/01-two-problems.mmd -->
```mermaid
flowchart TB
    R["A reference points to a heap object"]
    R --> A["Sharing<br/>two references, one object"]
    R --> L["Lifetime<br/>an object lives while referenced"]
    A --> AB["Aliasing bug<br/>editing the 'draft' changes the original"]
    L --> LB["Leak<br/>a forgotten reference keeps a screen alive"]
```

### Learning Objectives

After completing this chapter, you will be able to:

* Explain what a reference is and how it differs from a value.
* Predict what assignment, parameter passing, and copying do to shared objects.
* Distinguish identity from equality, and implement equality correctly.
* Explain shallow vs deep copies, and read-only vs truly immutable data.
* Use strong, weak, soft, and unowned references appropriately.
* Find and fix reference-related leaks on Android and iOS.
* Explain why UI frameworks need new references to detect changes.
* Design SDK and module boundaries that don't share mutable state.

---

## 2. Why Were References Invented?

### The Need: Share Without Copying

Programs constantly need to refer to data stored somewhere else:

* Passing a 10 MB image to a function without copying 10 MB.
* Letting several screens show the same student profile.
* Building linked structures — lists, trees, graphs — where one node points to the next.

The original answer was the **pointer**: a variable holding a raw memory address. Assembly programmers used addresses directly, and C (1972) made pointers a core language feature.

### The Problem: Raw Pointers Are Dangerous

A raw pointer is just a number. Nothing stops a program from:

* **Pointing at freed memory** (a *dangling pointer*) and reading garbage or corrupting other data.
* **Doing arithmetic past the end** of an array (a *buffer overrun*) — the root of many security vulnerabilities.
* **Freeing the same memory twice**, or never freeing it.

### Managed References

Languages such as Simula 67, LISP, and later Java (1995) introduced **managed references**: opaque handles that can only point at valid objects. You can't do arithmetic on them, and the runtime guarantees that an object exists as long as any reference to it does — by garbage collection, or in Swift by reference counting.

Kotlin, Dart, Swift, and JavaScript all use managed references. They remove dangling pointers and buffer overruns from everyday code — but not sharing bugs or leaks, which are the subject of this chapter.

<!-- diagram: diagrams/02-pointers-to-references.mmd -->
```mermaid
flowchart TB
    P["Raw pointers · assembly, C<br/>any address, arithmetic allowed"]
    P --> Risk["Dangling pointers · buffer overruns<br/>use-after-free"]
    Risk --> M["Managed references · Java, Kotlin, Dart, Swift<br/>opaque handles, no arithmetic"]
    M --> Safe["Runtime guarantees the target exists<br/>while any reference to it remains"]
```

> **Clarification:** Tony Hoare introduced the **null reference** in ALGOL W in 1965, and later called it his "billion-dollar mistake". Kotlin's nullable types, Dart's sound null safety, and Swift's optionals all exist to make "this reference might point at nothing" explicit in the type system.

---

## 3. Problem Statement

> **Who can see and change this object — and how long will it live?**

### EduVerse

Drafts that must be cancellable, offline edits that sync later, and course data shared across many screens. Every one of these needs a clear answer: is this screen working on *its own copy*, or on *the shared object*?

### PayFlow

The SDK receives a cart from the merchant app, keeps payment state while the user authenticates, and calls the merchant back when the payment finishes. If the SDK holds the merchant's mutable cart, the merchant can change it mid-payment. If a callback holds an `Activity`, the SDK leaks the merchant's screens.

### Engineering Challenge

| Application     | Sharing risk | Lifetime risk |
| --------------- | ------------ | ------------- |
| Messaging App   | Editing a message model shared by several screens | Chat listeners kept after leaving a conversation |
| Video Streaming | Playback state mutated by player and UI | Player holding a destroyed view |
| FinTech App     | Cart or payment changed by two components | Payment callbacks holding Activities |
| EdTech App      | Drafts aliasing the original data | Event buses holding destroyed screens |
| AI Assistant    | Reading a reused output buffer after it's overwritten | Model sessions held after the feature closes |

Engineers must decide:

* Should this code **share** the object or **copy** it?
* Should the type be **mutable** or **immutable**?
* Which references should keep the object **alive**, and which should not?
* What does **"equal"** mean for this type?

---

## 4. Internal Working

### What a Reference Is

A reference is a small value — usually 4 or 8 bytes — that identifies an object on the heap. On ART it is typically a compressed 32-bit handle to the object's location; in Swift it is a pointer to the object, whose header contains the reference count.

| Operation | What actually happens |
| --------- | --------------------- |
| `val b = a` | Copies the reference. `a` and `b` now point to the **same** object. |
| `f(a)` | Copies the reference into the parameter. The function sees the same object. |
| `a.name = "X"` | Follows the reference and changes the object. Everyone holding a reference sees it. |
| `a = Student(...)` | Points `a` at a different object. Other references are unaffected. |

<!-- diagram: diagrams/03-assignment-aliasing.mmd -->
```mermaid
flowchart TB
    subgraph Vars["Variables"]
        direction LR
        A["attendance"]
        D["draft"]
    end
    Obj["MutableList @ 0x7A10<br/>true · true · false · true"]
    A --> Obj
    D --> Obj
    Obj -.- Note["draft[3] = false changes what<br/>attendance sees too"]
```

Two references to the same object are called **aliases**.

### Passing References to Functions

Kotlin, Java, Dart, JavaScript, and Swift classes all pass object references **by value**: the function receives a copy of the reference. This is sometimes called *call by sharing*.

```kotlin
fun addFee(cart: MutableList<Item>) {
    cart.add(Item("Convenience fee", 1_000))   // visible to the caller — same list
}

fun replace(cart: MutableList<Item>) {
    var local = cart
    local = mutableListOf()                    // only the local copy of the reference changes
}
```

* **Mutating** the object through the parameter is visible to the caller.
* **Reassigning** the parameter only changes the function's copy of the reference.

<!-- diagram: diagrams/04-call-by-sharing.mmd -->
```mermaid
flowchart TB
    Caller["Caller: cart → Cart object"] --> Call["addFee(cart)"]
    Call --> Param["Parameter: a copy of the reference<br/>→ same Cart object"]
    Param --> Mut["cart.items.add(fee)<br/>caller sees the change"]
    Param --> Reassign["cart = Cart()<br/>caller does not see it"]
```

### Identity vs Equality

| Question | Kotlin | Dart | Swift | JavaScript |
| -------- | ------ | ---- | ----- | ---------- |
| Same object? (identity) | `a === b` | `identical(a, b)` | `a === b` (classes only) | `a === b` (objects) |
| Same value? (equality) | `a == b` → `equals()` | `a == b` → `operator ==` | `a == b` → `Equatable` | no built-in deep equality |

By default, a class's equality **is** identity. Kotlin `data class`, Dart records, and Swift structs that conform to `Equatable` compare by value instead.

<!-- diagram: diagrams/05-identity-vs-equality.mmd -->
```mermaid
flowchart TB
    subgraph Objects["Heap"]
        direction LR
        O1["Student(101, Rahul)<br/>@ 0x10"]
        O2["Student(101, Rahul)<br/>@ 0x20"]
    end

    a["a"] --> O1
    c["c = a"] --> O1
    b["b"] --> O2

    Objects --> R1["a === b → false · different objects"]
    R1 --> R2["a == b → true · equal fields (data class)"]
    R2 --> R3["a === c → true · same object"]
```

> **Note:** If you override equality, you must also override hashing consistently: equal objects must have equal hash codes. Otherwise `HashMap`, `HashSet`, Dart `Set`, and Swift `Set` silently misbehave. Kotlin `data class` generates both for you.

### Reference Strength and Lifetime

A garbage collector keeps every object that is reachable through **strong** references from a root ([Chapter 3](../03-stack-vs-heap/README.md#4-internal-working)). Platforms also offer references that **don't** keep an object alive:

| Kind | Keeps the object alive? | Platforms | Typical use |
| ---- | ----------------------- | --------- | ----------- |
| Strong | Yes | Every ordinary variable or field | Default |
| Weak | No — becomes `null` / `nil` once the object is collected | `WeakReference` (JVM), `weak` (Swift), `WeakReference` (Dart), `WeakMap` / `WeakRef` (JS, where supported) | Back-references, observers, metadata attached to objects |
| Soft | Until memory is low (JVM) | `SoftReference` | Rarely recommended on Android — use `LruCache` instead |
| Unowned | No — and doesn't become `nil` | `unowned` (Swift) | References that must never outlive their target |

<!-- diagram: diagrams/06-reference-strengths.mmd -->
```mermaid
flowchart TB
    Obj["Heap object"]
    S["Strong reference<br/>keeps it alive"] --> Obj
    W["Weak reference<br/>doesn't keep it alive"] -.-> Obj
    Obj --> Q{"Any strong references left?"}
    Q -->|"yes"| Alive["Object stays"]
    Q -->|"no"| Gone["Object can be reclaimed<br/>weak references now read null / nil"]
```

---

## 5. Reference Representation

### Shallow vs Deep Copies

| Copy | What it duplicates | Example |
| ---- | ------------------ | ------- |
| Reference copy | Nothing — just another handle | `val b = a` |
| Shallow copy | The container; elements are shared | `list.toMutableList()`, `data class copy()` |
| Deep copy | The container and everything inside it | Manual, or serialize and deserialize |

A shallow copy is enough when the elements are **immutable** (`Int`, `String`, an immutable data class). It isn't enough when the elements are themselves mutable objects.

```kotlin
class StudentRecord(var present: Boolean)        // mutable element

val original = listOf(StudentRecord(true), StudentRecord(true))
val shallow = original.toMutableList()           // new list, same records
shallow[0].present = false
println(original[0].present)                     // false — the record is shared
```

<!-- diagram: diagrams/07-shallow-vs-deep.mmd -->
```mermaid
flowchart TB
    Orig["Original list"] --> R1["Record A"]
    Orig --> R2["Record B"]

    Shallow["Shallow copy<br/>new list"] --> R1
    Shallow --> R2

    Deep["Deep copy<br/>new list"] --> D1["Copy of A"]
    Deep --> D2["Copy of B"]

    R1 -.- N["Editing Record A through the shallow copy<br/>also changes the original"]
```

### Read-Only Is Not Immutable

Kotlin's `List` interface is **read-only**: it has no `add` or `remove`. But a `List` reference can point to an object that *someone else* can still change through a `MutableList` reference.

```kotlin
val source = mutableListOf("Maths", "Physics")
val view: List<String> = source        // read-only view of the same object
source.add("Chemistry")
println(view)                          // [Maths, Physics, Chemistry]

val snapshot = source.toList()         // a separate list — later changes don't affect it
```

| Guarantee | Kotlin | Dart | Swift |
| --------- | ------ | ---- | ----- |
| Can't reassign the variable | `val` | `final` | `let` (classes) |
| Can't modify through this reference | `List`, `Map`, `Set` interfaces | `List.unmodifiable` | `let` on a struct |
| The object itself can never change | Immutable classes; `kotlinx.collections.immutable` | `const`, `List.unmodifiable` of immutable items | Value types (`struct`, `enum`) |

<!-- diagram: diagrams/09-read-only-vs-immutable.mmd -->
```mermaid
flowchart TB
    ML["MutableList object"]
    W["holder A: MutableList<br/>can add and remove"] --> ML
    R["holder B: List (read-only view)<br/>can only read"] --> ML
    W -->|"adds an item"| ML
    ML -.- N["B sees the change — the object was never immutable"]
    ML -->|"toList()"| Snap["Separate snapshot<br/>later changes don't affect it"]
```

### Value Types Avoid Sharing Entirely

Swift structs, Kotlin primitives and `value class`es, and Dart records with immutable fields behave like **values**: assigning them gives an independent copy. Swift's `Array`, `Dictionary`, and `String` are value types implemented with **copy-on-write** — copying is O(1), and the buffer is only duplicated when one copy is modified.

---

## 6. Step-by-Step Execution

Let's trace the EduVerse draft bug and fix it.

**Step 1:** `loadAttendance` returns a `MutableList<Boolean>` of 40 values. `attendance` holds a reference to it — say `0x7A10`.

**Step 2:** `val draft = attendance` copies the **reference**. Both variables now hold `0x7A10`. Only one list exists.

**Step 3:** `draft[3] = false` follows `0x7A10` and changes element 3 of that one list.

**Step 4:** The screen shows `attendance[3]` as `false` too — it reads the same list.

**Step 5:** The teacher taps Cancel. There is no original left to restore.

<!-- diagram: diagrams/08-draft-bug-trace.mmd -->
```mermaid
flowchart TB
    S1["1 · attendance = loaded list"] --> S2["2 · draft = attendance<br/>alias — same list"]
    S2 --> S3["3 · teacher unticks a student in draft"]
    S3 --> S4["4 · attendance changed too"]
    S4 --> S5["5 · teacher taps Cancel<br/>nothing to revert to"]
    S5 --> Fix["Fix: draft = attendance.toMutableList()<br/>a separate list"]
```

**The fix:**

```kotlin
val attendance: List<Boolean> = loadAttendance(classId)   // expose as read-only
val draft = attendance.toMutableList()                    // a separate list (shallow copy)

draft[3] = false                                          // only the draft changes

fun onSave() = repository.save(classId, draft.toList())  // hand over an immutable snapshot
fun onCancel() = Unit                                     // nothing to undo
```

**Step 6:** `toMutableList()` creates a new list containing the same 40 `Boolean` values. Booleans are immutable, so a shallow copy is fully independent.

**Step 7:** On Save, `toList()` hands the repository a snapshot. If the screen keeps editing `draft`, the saved data doesn't change underneath the repository.

If the draft held mutable `StudentRecord` objects instead of `Boolean`s, a shallow copy would share them. The better fix is to make the records immutable and change them with `copy()`:

```kotlin
data class StudentRecord(val studentId: String, val present: Boolean)

draft[3] = draft[3].copy(present = false)   // replaces one element; the original record is untouched
```

---

## 7. Time Complexity

| Operation | Cost | Why |
| --------- | ---: | --- |
| Copy a reference | O(1) | Copies 4–8 bytes |
| Shallow copy of n elements | O(n) | New container, n references copied |
| Deep copy | O(total size of the object graph) | Every reachable object is duplicated |
| Identity check (`===`) | O(1) | Compares two references |
| Equality check (`==`) of a data class | O(size of its fields) | Compares fields, recursively for nested values |
| `hashCode()` of a list or nested data class | O(size) | Hashes every element |
| Swift array copy (copy-on-write) | O(1), then O(n) on first mutation | Buffer shared until written |

> **Real hardware caveat:** Using a large data class — say, one containing a list — as a `HashMap` key means its `hashCode()` and `equals()` walk the whole list on every lookup. Prefer small, stable keys such as IDs.

---

## 8. Space Complexity

References are how programs **avoid** copying. Sharing an immutable object between ten screens costs ten references (40–80 bytes), not ten copies.

| Approach | Extra memory |
| -------- | -----------: |
| Share one immutable object | O(1) per extra holder |
| Shallow copy | O(n) |
| Deep copy | O(size of the graph) |
| Persistent (structurally shared) collection after one change | O(log n) typically |

**Persistent collections** (for example `kotlinx.collections.immutable`) make immutable updates cheap: adding an element creates a new version that shares most of its structure with the old one.

### Leaks Are a Reference Problem

A memory leak in a garbage-collected language is simply an object that is **still reachable but no longer needed**. The garbage collector is working correctly — something still holds a strong reference.

| Common leak | The reference that shouldn't exist |
| ----------- | ---------------------------------- |
| Singleton or `object` holding an `Activity` / `Context` | Static field → Activity |
| Listener registered and never removed | Event bus list → listener → screen |
| Long-running coroutine or thread capturing a screen | Job → lambda → screen |
| Swift closure capturing `self` stored on `self` | Object ↔ closure retain cycle |
| Cache without a bound | Map → every value ever cached |

The fix is always the same: remove the reference, tie it to a lifecycle, or make it weak.

---

## 9. Advantages and Risks

**Benefits of references:**

* Share large data without copying it.
* Build linked structures: lists, trees, graphs, object models.
* Pass objects to functions in O(1).
* Let several parts of an app observe the same state.

**Risks:**

* **Aliasing surprises** — a "copy" that isn't one.
* **Shared mutable state** — two components changing the same object, especially from different threads ([Ch. 07 – Concurrency Basics](../07-concurrency-basics/README.md)).
* **Leaks** — strong references from long-lived objects to short-lived ones.
* **Wrong equality** — comparing by identity when you meant value, or overriding `equals` without `hashCode`.
* **Missed UI updates** — mutating an object in place when the framework detects changes by reference.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

```kotlin
data class Item(val name: String, val pricePaise: Long)

/** Immutable cart: every change returns a new Cart; old versions stay valid. */
data class Cart(val items: List<Item>) {
    val totalPaise: Long get() = items.sumOf { it.pricePaise }
    fun add(item: Item): Cart = copy(items = items + item)   // new list; original untouched
}

/** Defensive copy at a boundary: callers can't change our state later. */
class CheckoutSession(items: List<Item>) {
    private val items: List<Item> = items.toList()
    val totalPaise: Long = this.items.sumOf { it.pricePaise }
}

fun main() {
    val a = Cart(listOf(Item("Course", 49_900)))
    val b = a.add(Item("GST", 8_982))
    println(a.items.size)          // 1 — a is unchanged
    println(a == Cart(listOf(Item("Course", 49_900))))   // true — data class equality
    println(a === b)               // false — different objects
}
```

What happens internally:

* `items + item` creates a new list containing the old elements plus one. `a` and `b` share the `Item` objects, which is safe because `Item` is immutable.
* `data class` generates `equals`, `hashCode`, `toString`, and `copy` from the constructor properties.
* `CheckoutSession` copies the incoming list. If the caller passed a `MutableList` and changes it afterwards, the session's total stays correct.

---

## 11. Dart Example

```dart
class Item {
  const Item(this.name, this.pricePaise);
  final String name;
  final int pricePaise;

  @override
  bool operator ==(Object other) =>
      other is Item && other.name == name && other.pricePaise == pricePaise;

  @override
  int get hashCode => Object.hash(name, pricePaise);
}

void main() {
  final a = [const Item('Course', 49900)];
  final view = List<Item>.unmodifiable(a);   // a separate, unmodifiable copy
  a.add(const Item('GST', 8982));
  print(view.length);                        // 1 — the copy didn't change

  print(const Item('A', 1) == const Item('A', 1));          // true — value equality
  print(identical(const Item('A', 1), const Item('A', 1))); // true — const objects are canonicalized
  print(identical(Item('A', 1), Item('A', 1)));             // false — two separate objects
}
```

Dart specifics:

* `final` means the variable can't be reassigned; the object can still be mutated. `const` creates a deeply immutable, compile-time constant — and identical `const` expressions share one instance.
* `List.unmodifiable` makes a new list that throws on modification; `UnmodifiableListView` wraps an existing list without copying, so it still reflects changes to the original.
* Dart 3 **records** like `(id: 101, name: 'Rahul')` have value equality built in.
* `WeakReference<T>` and `Finalizer` (Dart 2.17+) let you observe objects without keeping them alive.

---

## 12. Android Example

### Leaks Through Long-Lived References

```kotlin
object PaymentStatusBus {
    private val listeners = mutableListOf<(PaymentStatus) -> Unit>()
    fun register(l: (PaymentStatus) -> Unit) { listeners += l }
    fun unregister(l: (PaymentStatus) -> Unit) { listeners -= l }
    fun publish(status: PaymentStatus) = listeners.forEach { it(status) }
}

class CheckoutActivity : AppCompatActivity() {
    private val onStatus: (PaymentStatus) -> Unit = { status -> showStatus(status) } // captures this Activity

    override fun onStart() { super.onStart(); PaymentStatusBus.register(onStatus) }
    override fun onStop() { PaymentStatusBus.unregister(onStatus); super.onStop() }  // without this: leak
}
```

The singleton lives as long as the process. Its list holds the lambda, the lambda holds the Activity, and the Activity holds its whole view tree. Unregistering in the matching lifecycle callback removes the reference. Better still, expose state as a `StateFlow` and collect it with `repeatOnLifecycle`, which stops collecting automatically.

<!-- diagram: diagrams/11-android-singleton-leak.mmd -->
```mermaid
flowchart TB
    App["PaymentStatusBus · singleton<br/>lives as long as the process"]
    App -->|"listeners list holds"| L["Listener lambda"]
    L -->|"captures"| Act["CheckoutActivity<br/>already destroyed"]
    Act --> Views["entire view tree · bitmaps"]
    Views -.- Fix["Fix: unregister in onDestroy, or a<br/>lifecycle-aware listener"]
```

Other habits: pass `applicationContext` to long-lived objects, never store a `View` or `Activity` in a `ViewModel`, and launch work in `viewModelScope` / `lifecycleScope` so it's cancelled with its owner. LeakCanary detects destroyed Activities, Fragments, and ViewModels that are still reachable, and shows the reference chain keeping them alive.

### Compose Detects Changes by Reference and Equality

```kotlin
// ❌ The state holds a MutableList; adding to it doesn't assign a new value,
//    so Compose isn't notified and the screen doesn't update.
val studentsWrong = remember { mutableStateOf(mutableListOf<Student>()) }
studentsWrong.value.add(newStudent)

// ✅ Immutable list in state; assigning a new list notifies Compose.
var students by remember { mutableStateOf(listOf<Student>()) }
students = students + newStudent
```

`mutableStateOf` notifies Compose when you assign a **different** value. Mutating the object it already holds doesn't count as an assignment. Use immutable values with new copies, or `mutableStateListOf` when you genuinely need an observable mutable list.

<!-- diagram: diagrams/12-same-reference-no-update.mmd -->
```mermaid
flowchart TB
    Old["state = list @ 0x10"]
    Old --> Mut["list.add(item)<br/>state = same list @ 0x10"]
    Old --> New["state = list + item<br/>new list @ 0x20"]
    Mut --> MR["Framework sees the same reference<br/>skips the update"]
    New --> NR["Framework sees a new reference<br/>updates the UI"]
```

---

## 13. Flutter Example

```dart
class CartModel {
  final ValueNotifier<List<Item>> items = ValueNotifier(<Item>[]);

  void addWrong(Item item) {
    items.value.add(item);                // mutates the list in place…
    items.value = items.value;            // …and assigns the same object: no notification
  }

  void add(Item item) {
    items.value = [...items.value, item]; // new list → listeners are notified
  }
}
```

* `ValueNotifier` only notifies when the new value is **not equal** to the old one. Reassigning the same mutated list is "no change".
* The same applies to `setState` patterns in providers and Riverpod notifiers: emit a new immutable object instead of mutating the current one.
* Lifetime: cancel `StreamSubscription`s and dispose `AnimationController`, `TextEditingController`, and `ScrollController` in `dispose()`. A forgotten subscription keeps its closure — and everything it captures — reachable.

---

## 14. iOS Example

```swift
protocol CheckoutDelegate: AnyObject {
    func checkoutDidFinish(success: Bool)
}

final class CheckoutViewModel {
    weak var delegate: CheckoutDelegate?          // weak: the controller owns the view model, not the reverse
    private var onStatus: ((Bool) -> Void)?

    func start() {
        onStatus = { [weak self] success in       // weak capture: no retain cycle with self.onStatus
            self?.delegate?.checkoutDidFinish(success: success)
        }
    }
}

final class CheckoutViewController: CheckoutDelegate {
    let viewModel = CheckoutViewModel()            // strong: the controller owns its view model
    init() { viewModel.delegate = self }
    func checkoutDidFinish(success: Bool) { print("done:", success) }
}
```

<!-- diagram: diagrams/10-swift-weak-unowned.mmd -->
```mermaid
flowchart TB
    VC["CheckoutViewController"] -->|"strong"| VM["CheckoutViewModel"]
    VM -->|"weak var delegate"| VC
    VM -->|"closure with [weak self]"| VM2["no extra retain"]
    U["unowned reference"] -.-> X["must not outlive its target<br/>access after dealloc crashes"]
```

* **Strong** (default): keeps the object alive. ARC frees an object when its strong count reaches zero.
* **`weak`**: doesn't keep it alive and becomes `nil` when the object is freed. It must be an optional `var`. Use it for delegates, parent pointers, and closures stored on `self`.
* **`unowned`**: doesn't keep it alive and does **not** become `nil` — accessing it after the object is freed crashes. Use it only when the referenced object is guaranteed to outlive the reference.
* **Classes vs structs:** a class instance is shared by reference (`===` checks identity); a struct is copied on assignment, which removes sharing bugs entirely for model data.

**Tools:** Xcode's Memory Graph Debugger shows retain cycles and leaked objects visually.

---

## 15. React Native Example

```tsx
function CartScreen() {
  const [items, setItems] = useState<Item[]>([]);

  const addWrong = (item: Item) => {
    items.push(item);           // mutates the current array…
    setItems(items);            // …same reference: React bails out, no re-render
  };

  const add = (item: Item) => {
    setItems(prev => [...prev, item]);   // new array → re-render
  };

  useEffect(() => {
    const sub = paymentEvents.addListener('status', onStatus);
    return () => sub.remove();           // remove the listener, or it keeps this closure alive
  }, []);

  return <FlatList data={items} renderItem={({ item }) => <ItemRow item={item} />} />;
}
```

* React compares state with `Object.is`. Setting the same array or object reference is treated as "no change", and the component doesn't re-render.
* `useEffect`, `useMemo`, and `useCallback` dependency arrays are compared by reference too. An object literal created during render is a new reference every time, so an effect that depends on it runs on every render.
* `React.memo` skips re-rendering a row when its props are the same references — which only works if unchanged items keep their identity.

---

## 16. FinTech Example

### Immutable Payment State with One Owner

If the checkout UI and the retry worker both hold the same mutable `Payment` and change its `status`, the result depends on timing: a user's Cancel can be overwritten by a late Success. Make payment state an **immutable value** owned by a single store, and change it only through explicit transitions.

```kotlin
data class PaymentState(val id: String, val amountPaise: Long, val status: Status) {
    enum class Status { PENDING, SUCCESS, FAILED, CANCELLED }
}

class PaymentStore(initial: PaymentState) {
    private val _state = MutableStateFlow(initial)
    val state: StateFlow<PaymentState> = _state.asStateFlow()

    /** Terminal states never change: a late SUCCESS can't overwrite CANCELLED. */
    fun transition(to: PaymentState.Status) = _state.update { current ->
        if (current.status == PaymentState.Status.PENDING) current.copy(status = to) else current
    }
}
```

`MutableStateFlow.update` applies the change atomically, and every observer receives a new, immutable `PaymentState`.

<!-- diagram: diagrams/13-shared-mutable-payment.mmd -->
```mermaid
flowchart TB
    subgraph Shared["Shared mutable object"]
        direction TB
        UI["Checkout UI"] -->|"payment.status = CANCELLED"| P["Payment"]
        Retry["Retry worker"] -->|"payment.status = SUCCESS"| P
    end

    subgraph Immutable["Immutable value + single owner"]
        direction TB
        Store["PaymentStore owns state"] --> S1["Pending"]
        S1 -->|"copy(status = SUCCESS)"| S2["Success"]
    end

    Shared ~~~ Immutable
```

### Defensive Copies at the SDK Boundary

A payment SDK must not keep references to the merchant's mutable objects. If it stores the merchant's `MutableList<Item>` and the merchant edits its cart during authentication, the amount charged can differ from the amount shown. Copy inputs into immutable snapshots when they cross the boundary, and return immutable results.

### Callbacks Must Not Outlive Screens

Payment results arrive seconds or minutes later. A callback that captures an `Activity` keeps it alive until then — or forever, if the payment never completes. Deliver results through lifecycle-aware channels (`StateFlow`, Activity Result APIs) rather than raw callbacks stored by the SDK.

---

## 17. EdTech Example

| EduVerse situation | Reference decision |
| ------------------ | ------------------ |
| Cancellable attendance draft | Copy the list; save an immutable snapshot |
| Course tree with parent links (module ↔ lesson) | Kotlin/Dart/JS: GC frees unreachable cycles. Swift: make the parent reference `weak` |
| Offline edits merged with server data | Compare records by **ID** (identity in the domain), then by content to detect changes |
| Lesson thumbnails cached in memory | `LruCache` with a size limit — not `SoftReference`s or an unbounded map |
| Quiz screen listening to a timer service | Unsubscribe in the matching lifecycle callback |

<!-- diagram: diagrams/14-parent-child-cycle.mmd -->
```mermaid
flowchart TB
    Course["Course module"] -->|"children · strong"| Lesson["Lesson"]
    Lesson -->|"parent"| Course
    Lesson -.- GC["Kotlin, Dart, JS: tracing GC frees the<br/>whole cycle once it's unreachable"]
    Lesson -.- ARC["Swift: make parent weak,<br/>or the pair never frees"]
```

Note the difference between kinds of identity: two `Student` objects loaded at different times are different objects (`===` is false), may be unequal (one is stale), and yet represent the same student (same `id`). Sync logic should be explicit about which of those it means.

---

## 18. AI Example

On-device inference runtimes reuse memory aggressively, which creates aliasing traps.

* **Output buffers are reused.** Runtimes such as TensorFlow Lite own their tensor buffers and overwrite them on the next run. If the app keeps a reference to an output buffer as "result 1" and then runs inference again, "result 1" silently changes. Copy results out (for example into a `FloatArray` or a Kotlin data class) before the next run.
* **Views share memory.** Slicing a tensor or wrapping a `ByteBuffer` usually creates a **view** onto the same memory, not a copy. Writing through the view changes the original.
* **Sessions hold large memory.** A model session referenced by a singleton stays loaded for the life of the process. Tie it to the feature's lifecycle and release it when the feature closes.

<!-- diagram: diagrams/15-tensor-buffer-aliasing.mmd -->
```mermaid
flowchart TB
    R1["Run 1 → output buffer"] --> Keep["App keeps a reference<br/>to the buffer as 'answer 1'"]
    Keep --> R2["Run 2 overwrites the same buffer"]
    R2 --> Bug["'answer 1' now shows run 2's values"]
    R1 --> Copy["Copy results out after each run"]
    Copy --> OK["Each answer stays correct"]
```

| Object | Share or copy? |
| ------ | -------------- |
| Model weights | Share — read-only, large, memory-mapped |
| Input buffer you fill each run | Reuse — but only one run at a time |
| Output buffer | Copy out the values you need after each run |
| Conversation history shown in UI | Immutable list, new copy per message |

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing a document editor with undo, you would keep immutable document snapshots that share unchanged parts, so undo is just pointing back to the previous version. |
| **Stripe** | If designing a payments SDK, you would copy every merchant-provided object into an immutable snapshot at the API boundary. |
| **Adyen** | If designing a terminal app's payment flow, you would keep payment state in a single store with explicit, terminal-safe transitions. |
| **PhonePe** | If designing payment status updates, you would deliver results through lifecycle-aware streams so no callback holds a destroyed screen. |
| **Juspay** | If designing a checkout SDK used inside many apps, you would audit every long-lived object for references to host Activities or Views. |
| **Physics Wallah** | If designing an offline notes editor, you would edit a copy and commit an immutable snapshot on save, making cancel trivial. |
| **Teachmint** | If designing a classroom roster shared by many screens, you would publish immutable roster versions instead of letting screens mutate a shared list. |

---

## 20. Architecture Insight

A Staff Engineer thinks about **ownership**: for every mutable object, exactly one component owns it and may change it. Everyone else gets a read-only view or an immutable snapshot.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Sharing vs safety | Share mutable objects — no copies | Share immutable values — copy on change |
| Speed vs predictability | Mutate in place | New versions, structural sharing |
| Convenience vs lifetime safety | Strong references everywhere | Lifecycle-scoped references, weak back-references |
| Simple equality vs correct equality | Identity by default | Value equality for data, ID equality for entities |

How experienced teams apply this:

* **Immutable by default.** Data classes with `val` properties, read-only collections, Swift structs. Mutability is a deliberate, local choice.
* **One owner per piece of mutable state.** A store, ViewModel, or actor. Others observe.
* **Copy at boundaries.** Module and SDK APIs accept and return snapshots.
* **Scope references to lifecycles.** No long-lived object holds a short-lived one; listeners are removed by the lifecycle that added them.
* **Make equality explicit.** Value types compare by content; entities compare by ID.

Experienced engineers ask:

> "Who else holds a reference to this object — and what happens if they change it, or never let it go?"

---

## 21. Design Decision Lab

**Scenario:** The PayFlow SDK exposes `startCheckout(cart: MutableList<Item>, listener: CheckoutListener)`. A merchant app passes its live cart list and keeps updating it as the user changes quantities. During a slow 3-D Secure authentication, the user goes back and adds an item. The SDK then charges an amount that doesn't match the confirmation screen.

**Should the team:**

* **Option A** — Keep storing the merchant's list reference, and document "don't modify the cart during checkout"?
* **Option B** — Change the API to accept `List<Item>`, copy it into an immutable snapshot on entry, compute the amount once, and show and charge only that snapshot?

<!-- diagram: diagrams/16-defensive-copy-decision.mmd -->
```mermaid
flowchart TB
    In["startCheckout(cart: MutableList#lt;Item#gt;)"] --> D{"What does the SDK store?"}
    D -->|"Option A"| A["The caller's list reference"]
    D -->|"Option B"| B["An immutable snapshot<br/>cart.toList() + amount computed once"]
    A --> AR["Merchant edits its cart mid-payment<br/>→ charged total ≠ displayed total"]
    B --> BR["SDK state can't change underneath it"]
```

**Discussion:** Option A relies on every merchant reading and following the documentation. One merchant who doesn't creates a payment-integrity bug — charging an amount the user never confirmed — and it will be very hard to reproduce.

Option B makes the bug impossible. Copying a cart is O(n) for a handful of items — negligible next to a network call. The SDK's state can't change underneath it, and the amount displayed is, by construction, the amount charged.

Production SDKs choose **Option B**: accept read-only types, copy at the boundary, keep internal state immutable, and never retain the host app's mutable objects or screens.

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

* A reference is a small handle to a heap object; assigning or passing it copies the handle, not the object.
* Two references to one object are aliases — a change through one is visible through the other.
* Identity (`===`) asks "same object?"; equality (`==`) asks "same value?" — override `equals` and `hashCode` together.
* Shallow copies share elements; they're only independent when the elements are immutable.
* Read-only views aren't immutable: someone else may still change the object.
* Strong references keep objects alive; weak references don't. Leaks are strong references that shouldn't exist.
* UI frameworks (Compose, Flutter notifiers, React) detect changes by reference — emit new immutable values instead of mutating.
* Immutable values, single ownership, copies at boundaries, and lifecycle-scoped references prevent most reference bugs.

**Next chapters:** [Space Complexity](../05-space-complexity/README.md) · [Concurrency Basics](../07-concurrency-basics/README.md) · [Arrays](../../02-data-structures/01-arrays/README.md)
