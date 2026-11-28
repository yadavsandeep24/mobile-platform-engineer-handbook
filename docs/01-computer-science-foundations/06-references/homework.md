# References — Homework

## Exercise 1

What does this program print, and why?

```kotlin
data class Score(val student: String, var value: Int)

fun bump(s: Score) { s.value += 10 }
fun replace(s: Score) { var local = s; local = Score("X", 0) }

fun main() {
    val a = Score("Rahul", 70)
    val b = a
    val c = a.copy()
    bump(b)
    replace(a)
    println("${a.value} ${b.value} ${c.value}")
    println("${a == c} ${a === b} ${a === c}")
}
```

## Exercise 2

An EduVerse screen copies a list of quiz questions so a teacher can reorder and edit them, then cancel:

```kotlin
class Question(var text: String, var marks: Int)

val draft = questions.toMutableList()
draft[0].text = "Edited"
```

The teacher taps Cancel, but the original question text has changed. Explain why, and give two different fixes.

## Exercise 3

This class is used as a `HashMap` key, but lookups fail:

```kotlin
class StudentKey(val schoolId: String, val rollNo: Int) {
    override fun equals(other: Any?) =
        other is StudentKey && other.schoolId == schoolId && other.rollNo == rollNo
}
```

Explain the bug and fix it in two ways.

## Exercise 4

Find the leak in this Android code and fix it.

```kotlin
object LocationTracker {
    var onUpdate: ((Location) -> Unit)? = null
}

class MapActivity : AppCompatActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        LocationTracker.onUpdate = { loc -> binding.mapView.moveTo(loc) }
    }
}
```

## Exercise 5

A Swift `ProfileViewModel` stores a closure that refers to `self`, and the view model is never deallocated:

```swift
final class ProfileViewModel {
    var onLoaded: (() -> Void)?
    var name = ""
    func load() { onLoaded = { print(self.name) } }
}
```

Explain the retain cycle and fix it. When would `[unowned self]` be acceptable instead of `[weak self]`?

---

# Model Homework Answers

### Exercise 1

Output:

```
80 80 70
false true false
```

* `b = a` copies the reference, so `a` and `b` are the same object. `bump(b)` adds 10 to that object: `a.value` and `b.value` are both 80.
* `c = a.copy()` was created **before** `bump`, as a separate object with value 70.
* `replace(a)` only reassigns its local variable; the caller's `a` is unaffected.
* `a == c` compares fields: `("Rahul", 80)` vs `("Rahul", 70)` → `false`. `a === b` → `true` (same object). `a === c` → `false` (different objects).

---

### Exercise 2

`toMutableList()` is a **shallow** copy: the new list holds references to the same `Question` objects. `draft[0].text = "Edited"` changes the shared object, so the original list sees it.

Fixes:

1. **Make `Question` immutable** and replace elements instead of mutating them:
   ```kotlin
   data class Question(val text: String, val marks: Int)
   draft[0] = draft[0].copy(text = "Edited")
   ```
2. **Deep copy** the draft: `val draft = questions.map { Question(it.text, it.marks) }.toMutableList()`.

Option 1 is preferred: it removes the whole class of bug instead of relying on every screen to deep-copy.

---

### Exercise 3

The class overrides `equals` but not `hashCode`, so two equal keys usually have different identity-based hash codes. `HashMap` looks in the wrong bucket and never calls `equals`.

Fixes:

1. Add a consistent `hashCode`:
   ```kotlin
   override fun hashCode() = 31 * schoolId.hashCode() + rollNo
   ```
2. Make it a `data class`, which generates matching `equals` and `hashCode`:
   ```kotlin
   data class StudentKey(val schoolId: String, val rollNo: Int)
   ```

---

### Exercise 4

`LocationTracker` is a singleton that lives for the whole process. Its `onUpdate` lambda captures `binding`, and therefore the `MapActivity`. After the Activity is destroyed (for example, on rotation), the singleton still references it, so the Activity and its whole view tree leak — and each rotation leaks another one.

Fix: tie the reference to the lifecycle and clear it.

```kotlin
class MapActivity : AppCompatActivity() {
    private val listener: (Location) -> Unit = { loc -> binding.mapView.moveTo(loc) }

    override fun onStart() { super.onStart(); LocationTracker.onUpdate = listener }
    override fun onStop() {
        if (LocationTracker.onUpdate === listener) LocationTracker.onUpdate = null
        super.onStop()
    }
}
```

Better still, have `LocationTracker` expose a `Flow<Location>` and collect it with `repeatOnLifecycle(Lifecycle.State.STARTED)`, so the subscription stops automatically.

---

### Exercise 5

`self` strongly owns `onLoaded`, and the closure strongly captures `self`. Each keeps the other's reference count above zero, so ARC never frees either — a retain cycle.

```swift
func load() {
    onLoaded = { [weak self] in
        guard let self else { return }
        print(self.name)
    }
}
```

`[unowned self]` is acceptable only when the closure can never run after the view model is deallocated — for example, a closure stored on the view model and only ever called by the view model itself. If the closure could be called later by someone else (a network callback, a timer), `unowned` would crash; use `weak`.
