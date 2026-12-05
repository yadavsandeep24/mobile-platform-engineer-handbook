# Jetpack Compose — Homework

## Exercise 1

EduVerse's attendance screen uses the composables below. Using the harness from [§10](./README.md#10-compose-vs-plain-kotlin-the-runtime-is-a-tree-manager), predict the exact output, then explain each line. Which line shows a bug a teacher would notice?

```kotlin
data class Student(val id: String, val name: String)
class Mark(var present: Boolean)

@Composable fun Name(s: Student) { println("Name(${s.name})") }
@Composable fun Status(m: Mark) { println("Status(${m.present})") }
@Composable fun Count(n: Int) { println("Count($n)") }

@Composable
fun Roll(present: Int, mark: Mark) {
    println("Roll")
    Name(Student("s1", "Asha"))
    Status(mark)
    Status(Mark(true))
    Count(present)
}

fun main() {
    val present = mutableIntStateOf(10)
    val mark = Mark(true)
    runComposition(
        content = { Roll(present.intValue, mark) },
        steps = listOf(
            { println("-- mark absent"); mark.present = false },
            { println("-- count changes"); present.intValue = 11 },
        ),
    )
}
```

## Exercise 2

PayFlow's order-tracking screen animates a delivery scooter across a map-like strip. The scooter's position comes from an animation that updates every frame. Profiling shows `TrackingScreen` recomposing 120 times a second. Rewrite it so the animation doesn't recompose anything, and explain which phase now does the work.

```kotlin
@Composable
fun TrackingScreen(progress: Float, eta: String) {
    Column(Modifier.padding(16.dp)) {
        Text("Arriving in $eta")
        Box(Modifier.fillMaxWidth().height(40.dp)) {
            Text("🛵", modifier = Modifier.offset(x = (progress * 300).dp))
        }
    }
}
```

## Exercise 3

This EduVerse question list has two bugs. When a teacher inserts a new question at the top, every selected answer jumps to the question below it. And after scrolling a question off screen and back, its selection is gone. Find both causes and fix them.

```kotlin
data class Question(val id: String, val text: String, val options: List<String>)

@Composable
fun QuestionList(questions: List<Question>) {
    LazyColumn {
        items(questions) { q ->
            var selected by remember { mutableStateOf<String?>(null) }
            Column(Modifier.padding(16.dp)) {
                Text(q.text)
                q.options.forEach { opt ->
                    FilterChip(selected = opt == selected, onClick = { selected = opt }, label = { Text(opt) })
                }
            }
        }
    }
}
```

## Exercise 4

Find the three side-effect bugs in this lesson screen and fix them.

```kotlin
@Composable
fun LessonScreen(lessonId: String, analytics: Analytics, onFinished: () -> Unit) {
    analytics.log("lesson_viewed:$lessonId")                 // bug?
    LaunchedEffect(Unit) {                                   // bug?
        delay(30_000)
        onFinished()                                         // bug?
    }
    Text("Lesson $lessonId")
}

fun interface Analytics { fun log(event: String) }
```

## Exercise 5

Design the state layer for EduVerse's "Mark attendance" screen: a list of up to 60 students, each present or absent, a "Mark all present" button, a live count of present students and a **Save** button that must not save twice. Write the `UiState`, the `ViewModel` and the stateless screen signature, and explain where each piece of state lives and why.

---

# Model Homework Answers

### Exercise 1

```kotlin
fun main() {
    val present = mutableIntStateOf(10)
    val mark = Mark(true)
    runComposition(
        content = { Roll(present.intValue, mark) },
        steps = listOf(
            { println("-- mark absent"); mark.present = false },
            { println("-- count changes"); present.intValue = 11 },
        ),
    )
}
// Output:
// Roll
// Name(Asha)
// Status(true)
// Status(true)
// Count(10)
// -- mark absent
// -- count changes
// Roll
// Status(true)
// Count(11)
```

(Using the same composables as the exercise.)

* **First composition:** everything runs once.
* **`-- mark absent`:** `Mark.present` is a plain `var`, not snapshot state. Compose isn't told about the write, so **nothing recomposes**.
* **`-- count changes`:** `present` is snapshot state read in the `content` lambda, so `Roll` reruns.
  * `Name(Student("s1", "Asha"))`: `Student` is stable and the new instance is `equals` to the old one → skipped.
  * `Status(mark)`: `Mark` is unstable (a `var`), so it's compared by identity. It's the same instance → **skipped**. The screen still says "present" even though the student was marked absent. This is the bug a teacher would notice.
  * `Status(Mark(true))`: a new unstable instance → identity differs → runs.
  * `Count(11)`: the value changed → runs.

**Fix:** make attendance immutable data in a state holder: `data class Mark(val studentId: String, val present: Boolean)` and replace it with `copy(present = false)` in a `StateFlow` (or back the property with `mutableStateOf` and mark the class `@Stable`). Then the change is both observable and correctly compared.

### Exercise 2

```kotlin
@Composable
fun TrackingScreenFixed(progress: () -> Float, eta: String) {
    Column(Modifier.padding(16.dp)) {
        Text("Arriving in $eta")
        Box(Modifier.fillMaxWidth().height(40.dp)) {
            Text(
                "🛵",
                modifier = Modifier.offset {
                    IntOffset(x = (progress() * 300.dp.toPx()).roundToInt(), y = 0)
                },
            )
        }
    }
}

@Composable
fun TrackingRoute(eta: String) {
    val transition = rememberInfiniteTransition(label = "scooter")
    val progress = transition.animateFloat(
        initialValue = 0f,
        targetValue = 1f,
        animationSpec = infiniteRepeatable(tween(4_000)),
        label = "progress",
    )
    TrackingScreenFixed(progress = { progress.value }, eta = eta)   // State, read later
}
```

* The parameter becomes `() -> Float`, and the caller passes `{ progress.value }` without reading it. `TrackingRoute` never reads the animated value during composition, so it doesn't recompose per frame.
* `Modifier.offset { … }` runs its lambda during **placement** (the layout phase). The animated read happens there, so each frame only re-places the scooter and redraws; composition is skipped entirely.
* `toPx()` is available because the lambda's receiver is `Density`. Converting with `roundToInt()` gives whole pixels.
* An alternative is `Modifier.graphicsLayer { translationX = progress() * 300.dp.toPx() }`, which moves only the drawn layer in the **drawing** phase and skips layout too.

### Exercise 3

**Bug 1 — no key:** without `key`, each item's identity is its index. Remembered state belongs to "item 0", "item 1", and so on. Inserting at the top shifts the questions down, but the state stays at the old indexes, so selections appear one row too low.

**Bug 2 — state inside the row:** `remember` inside a lazy item lives only while the item is composed. When the row scrolls far enough off screen, it's disposed and its state is lost. (`rememberSaveable` would keep it in the list's saved state, but answers are business data and belong in a state holder.)

```kotlin
@Composable
fun QuestionListFixed(
    questions: List<Question>,
    answers: Map<String, String>,
    onAnswer: (questionId: String, option: String) -> Unit,
) {
    LazyColumn {
        items(questions, key = { it.id }) { q ->
            Column(Modifier.padding(16.dp)) {
                Text(q.text)
                q.options.forEach { opt ->
                    FilterChip(
                        selected = opt == answers[q.id],
                        onClick = { onAnswer(q.id, opt) },
                        label = { Text(opt) },
                    )
                }
            }
        }
    }
}
```

* `key = { it.id }` makes item identity follow the question, so inserting at the top moves state and scroll position correctly.
* Answers are hoisted into a `Map<String, String>` owned by the `ViewModel`, so they survive rows being disposed, rotation and reordering.

### Exercise 4

1. **`analytics.log` in the body** runs on every recomposition, and not at all when the composable is skipped. It must be an effect keyed on the lesson.
2. **`LaunchedEffect(Unit)`** doesn't restart when `lessonId` changes, so a new lesson inherits the old lesson's 30-second timer. It should be keyed on `lessonId`.
3. **`onFinished` captured by a long-running effect** is the value from the first composition. If the parent passes a new callback, the effect still calls the stale one. Use `rememberUpdatedState`.

```kotlin
@Composable
fun LessonScreenFixed(lessonId: String, analytics: Analytics, onFinished: () -> Unit) {
    val currentOnFinished by rememberUpdatedState(onFinished)
    LaunchedEffect(lessonId) {
        analytics.log("lesson_viewed:$lessonId")       // once per lesson shown
        delay(30_000)
        currentOnFinished()                             // always the newest callback
    }
    Text("Lesson $lessonId")
}
```

* Keying on `lessonId` cancels the old coroutine and starts a fresh timer (and a fresh log event) for each lesson.
* `rememberUpdatedState` updates a state holder on every recomposition without restarting the effect, so the timer keeps running but calls the latest callback.
* Note this still logs again after rotation, because the composable re-enters composition. If "viewed" must be logged exactly once per visit, do it in the destination's `ViewModel`.

### Exercise 5

```kotlin
@Immutable
data class StudentMark(val id: String, val name: String, val present: Boolean)

@Immutable
data class AttendanceUiState(
    val students: List<StudentMark> = emptyList(),
    val saving: Boolean = false,
    val saved: Boolean = false,
) {
    val presentCount: Int get() = students.count { it.present }
    val canSave: Boolean get() = !saving && !saved
}

fun interface AttendanceRepository { suspend fun save(classId: String, marks: List<StudentMark>) }

class AttendanceViewModel(
    private val classId: String,
    private val repository: AttendanceRepository,
    initial: List<StudentMark>,
) : ViewModel() {
    private val _uiState = MutableStateFlow(AttendanceUiState(students = initial))
    val uiState: StateFlow<AttendanceUiState> = _uiState.asStateFlow()

    /** Flips one student; the list is replaced, never mutated. */
    fun toggle(id: String) = _uiState.update { s ->
        s.copy(students = s.students.map { if (it.id == id) it.copy(present = !it.present) else it })
    }

    fun markAllPresent() = _uiState.update { s -> s.copy(students = s.students.map { it.copy(present = true) }) }

    /** Saves once; further taps are ignored while saving or after success. */
    fun save() {
        if (!_uiState.value.canSave) return
        _uiState.update { it.copy(saving = true) }
        viewModelScope.launch {
            runCatching { repository.save(classId, _uiState.value.students) }
                .onSuccess { _uiState.update { it.copy(saving = false, saved = true) } }
                .onFailure { _uiState.update { it.copy(saving = false) } }
        }
    }
}

@Composable
fun AttendanceScreen(
    state: AttendanceUiState,
    onToggle: (String) -> Unit,
    onMarkAll: () -> Unit,
    onSave: () -> Unit,
) {
    Column {
        Text("${state.presentCount} / ${state.students.size} present")
        TextButton(onClick = onMarkAll) { Text("Mark all present") }
        LazyColumn(Modifier.weight(1f)) {
            items(state.students, key = { it.id }) { s ->
                Row(Modifier.clickable { onToggle(s.id) }.padding(16.dp)) {
                    Checkbox(checked = s.present, onCheckedChange = null)
                    Text(s.name)
                }
            }
        }
        Button(onClick = onSave, enabled = state.canSave) { Text(if (state.saving) "Saving…" else "Save") }
    }
}
```

Where each piece of state lives:

* **Marks, saving status:** in the `ViewModel`'s `StateFlow`. They survive rotation and are unit-testable. Each toggle creates a new immutable list, so the screen and Compose see a clear "something changed" signal.
* **Present count:** derived from the list (`presentCount`), never stored separately, so it can't disagree with the marks. Counting 60 items is O(n) and trivial.
* **Double save:** `canSave` is false while `saving` or after `saved`; the first tap sets `saving` synchronously on the main thread, so a second tap returns early. For real network saves, add an idempotency key per attendance session on the server side too.
* **Scroll position:** local UI state inside `LazyColumn` (its `rememberLazyListState` is saveable by default). It doesn't belong in the `ViewModel`.
* **Process death:** the class ID belongs in `SavedStateHandle`; unsaved marks should also be written to Room so a teacher who switches apps mid-roll call doesn't lose work.
* **Keys:** `key = { it.id }` keeps each checkbox attached to its student even if the list is re-sorted.
