# Quiz Engine

> **Volume 6 – EdTech**
>
> *"A test is only as fair as its clock, its key and its arithmetic."*

---

## 1. Introduction

Saturday, 10:00. EduVerse runs **Mock Test 3** for 2,000 students preparing for an entrance exam. It has 10 questions and lasts 30 minutes. Correct answers earn 4 marks; wrong answers on single-choice questions cost 1 mark.

In the first minute:

* Ravi and Meera, sitting next to each other in a coaching centre, see the questions in **different orders**.
* Ravi's phone clock is four minutes fast. His countdown must still show the true remaining time.
* Meera's train enters a tunnel at minute 12. Her answers must not be lost.
* Kabir tries to keep answering after time is up by putting his phone in airplane mode.

At 10:31, every student's score must be computed with the same rules, and the teacher wants to know which questions were badly written.

That is a **quiz engine**: the system that assembles questions into attempts, keeps time fairly, saves answers reliably, scores them correctly, and analyses the results. It powers everything from a five-question practice quiz to a high-stakes mock exam and live classroom games.

<!-- diagram: diagrams/01-scenario.mmd -->
```mermaid
flowchart TB
    S["10:00 · 2,000 students<br/>start Mock Test 3"] --> E["quiz engine"]
    E --> A["shuffled questions<br/>per attempt"]
    E --> T["one server-side<br/>deadline each"]
    E --> G["scores computed<br/>on the server"]
    A ~~~ T
```

### Learning Objectives

After completing this chapter, you will be able to:

* Separate question banks, quiz templates and attempts.
* Model question types and their scoring rules, including negative marking and partial credit.
* Implement a server-authoritative timer with a client clock offset.
* Autosave answers idempotently, including offline.
* Shuffle questions deterministically so every platform produces the same order.
* Decide where answer keys live and where scoring happens.
* Analyse items (difficulty and discrimination) and explain the basics of adaptive testing.

---

## 2. Why Was the Quiz Engine Invented?

### Paper Tests and Answer Sheets

Paper tests are graded by hand, which is slow and error-prone for large groups. **Optical mark recognition (OMR)** sheets, where students fill in bubbles that a scanner reads, made large multiple-choice exams fast to grade from the mid-20th century onwards.

### Computer-Based Testing

Computers could grade instantly, randomise order and draw questions from a large bank. Standards such as **IMS QTI** let question banks move between systems. Large exams moved to test centres with locked-down computers.

### Adaptive Tests

**Item response theory (IRT)** models the probability that a student of a given ability answers a question of a given difficulty correctly. It made **computerised adaptive testing** possible: each student gets questions near their level, so a shorter test measures ability just as precisely.

### Phones Everywhere

Today most practice happens on phones, often on unreliable networks. A quiz engine must handle offline answering, untrustworthy device clocks, and apps that can be inspected or modified.

### Why Earlier Approaches Failed

* **Client-side timers** — students changed the device clock to get more time.
* **Answer keys in the app** — extracted from the app bundle and shared.
* **Online-only answering** — a network blip lost answers or ended the attempt.
* **`Random()` per platform** — Android and iOS produced different orders for the same attempt, confusing support and review.

---

## 3. Problem Statement

> **How do we deliver timed quizzes that are fair, robust to bad networks and untrusted devices, scored correctly, and analysable afterwards?**

### EduVerse

* Practice quizzes inside lessons (instant feedback, offline).
* Graded chapter tests and timed mock exams (scores matter, rankings published).
* Live classroom quizzes with a leaderboard.

### PayFlow

* Payment links and OTPs expire on **server time**, exactly like quiz deadlines.
* The server, not the client, computes totals: a client never decides its own price, just as it never decides its own score.

### Engineering Challenge

| Requirement | Why it is hard |
| ----------- | -------------- |
| Fair timing | Device clocks are wrong or manipulated |
| No lost answers | Networks drop mid-test |
| Consistent order per attempt | Must be reproducible on any platform and on the server |
| Secure keys | Apps can be decompiled |
| Correct scoring | Negative marking, partial credit, numeric tolerance |
| Start-time spikes | Thousands start at exactly 10:00 |
| Quality | Bad questions must be found and fixed |

Engineers must decide:

* Which parts of an attempt are fixed at start, and which change?
* Who decides when time is up?
* Where are answers scored?
* How is randomisation made reproducible?

---

## 4. Internal Working

### Bank, Template, Attempt

<!-- diagram: diagrams/02-bank-template-attempt.mmd -->
```mermaid
flowchart TB
    B["question bank<br/>tagged by topic, difficulty"] --> T["quiz template<br/>rules: 10 questions, 30 min"]
    T --> A1["attempt · Ravi<br/>frozen question list + seed"]
    T --> A2["attempt · Meera<br/>different order"]
```

| Concept | What it is |
| ------- | ---------- |
| **Question bank** | All questions, each with type, content, key, tags (topic, difficulty) and versions |
| **Quiz template** | Rules: which questions or pools, how many, duration, marking scheme, shuffle on/off |
| **Attempt** | One student's instance: the frozen question list (IDs and versions), the shuffle seed, start time, deadline and answers |

Freezing the attempt at start matters. If a teacher fixes a typo in a question during the test, attempts already started keep the version they were shown, so scoring and review stay consistent.

### Question Types

<!-- diagram: diagrams/03-question-types.mmd -->
```mermaid
flowchart TB
    Q["question"] --> S["single choice<br/>+4 / −1"]
    Q --> M["multi-select<br/>partial credit"]
    Q --> N["numeric<br/>with tolerance"]
    S ~~~ F["fill in the blank<br/>normalised text"]
    M ~~~ X["matching<br/>pairs"]
    Q --> F
    Q --> X
```

| Type | Answer | Illustrative scoring |
| ---- | ------ | -------------------- |
| Single choice | One option ID | +4 correct, −1 wrong, 0 unanswered |
| Multi-select | Set of option IDs | +4 if exact; +1 per correct option if no wrong option chosen; −1 if any wrong option chosen |
| Numeric | Number | +4 if within tolerance of the key, else 0 |
| Fill in the blank | Text | Correct if the normalised text matches an accepted answer |
| Matching | Pairs | Points per correct pair |

> **Note:** Marking schemes differ across exams. Store the scheme on the template, never hard-coded, and show it to students before they start.

### The Attempt Lifecycle

<!-- diagram: diagrams/04-attempt-lifecycle.mmd -->
```mermaid
flowchart TB
    N["not started"] -->|"start · deadline fixed"| P["in progress"]
    P -->|"student submits"| S["submitted"]
    P -->|"deadline passes"| A["auto-submitted"]
    S --> G["graded"]
    A --> G
    G -->|"results released"| R["visible to student"]
```

### Server-Authoritative Time

When the student taps **Start**, the server records `startedAt` and computes `deadline = startedAt + duration`. The app receives the deadline and the server's current time, computes a **clock offset** (`serverNow − deviceNow`), and displays `deadline − (deviceNow + offset)`.

<!-- diagram: diagrams/05-server-timer.mmd -->
```mermaid
flowchart TB
    St["POST start"] --> D["server: deadline =<br/>start + 30 min"]
    D --> C["app stores deadline<br/>and clock offset"]
    C --> T["countdown =<br/>deadline − now − offset"]
    T --> Z{"reached zero?"}
    Z -->|"yes"| A["app submits · server<br/>rejects later answers"]
```

* Changing the device clock changes nothing: the server rejects answers that arrive after `deadline + grace`.
* The **grace** period (for example 30 seconds, illustrative) absorbs network latency for answers sent just before the deadline.
* If the app is killed and reopened, it fetches the attempt and resumes with the same deadline.

> **Clarification:** "Server-authoritative" doesn't mean the app needs the network every second. The deadline is fixed once; the countdown runs locally. Only accepting answers requires the server.

### Autosave

Each answer change is saved locally, then sent with a per-attempt **sequence number**. The server keeps the answer with the highest sequence for each question, so duplicates and out-of-order deliveries are harmless.

<!-- diagram: diagrams/06-autosave.mmd -->
```mermaid
flowchart TB
    Ch["student picks B on Q4"] --> L["save locally<br/>seq 7"]
    L --> Q["send when online<br/>attemptId · Q4 · B · seq 7"]
    Q --> S{"seq greater than<br/>stored seq?"}
    S -->|"yes"| W["store answer"]
    S -->|"no"| I["ignore stale<br/>or duplicate"]
```

This is the outbox pattern from [Offline Sync](../../08-system-design/offline-sync/README.md), plus one quiz-specific rule: answers with a server receive time after the deadline + grace are rejected, even if the device claims they were made earlier. Offline exams that must accept late-arriving answers need a different design (section 17).

### Deterministic Shuffling

To show students different orders, the engine shuffles questions and options per attempt. But the order must be **reproducible**: the server needs it for review, support needs to see what the student saw, and the same attempt must look the same on a phone and a tablet.

So the shuffle is driven by a **seed** derived from the attempt ID, and by a tiny pseudo-random generator implemented identically on every platform.

<!-- diagram: diagrams/07-seeded-shuffle.mmd -->
```mermaid
flowchart TB
    A["attemptId<br/>attempt-ravi-mock3"] --> H["FNV-1a hash<br/>seed 26007363"]
    H --> R["xorshift32<br/>random stream"]
    R --> F["Fisher–Yates shuffle"]
    F --> O["Q1 Q5 Q3 Q6 Q4 Q8 Q7 Q2<br/>same on every device"]
```

* **FNV-1a** turns the attempt ID string into a 32-bit number (the seed).
* **xorshift32** produces a repeatable stream of numbers from the seed using shifts and XORs.
* **Fisher–Yates** walks the list from the end, swapping each position with a random earlier position (or itself). Every permutation is equally likely if the random numbers are uniform.

> **Simplified model:** `random % (i + 1)` has a tiny bias towards smaller numbers when 2³² isn't a multiple of i + 1. For shuffling a quiz this is negligible. Never use xorshift for security; it's predictable by design.

### Where the Answer Key Lives

<!-- diagram: diagrams/09-answer-key-placement.mmd -->
```mermaid
flowchart TB
    Q{"does the score<br/>matter?"} -->|"graded exam"| S["key stays on server<br/>score after submit"]
    Q -->|"practice"| D["key shipped to device<br/>instant feedback"]
    S --> R["release results<br/>after the window closes"]
    D --> O["works offline"]
```

For graded tests, the key never leaves the server. Anything shipped in an app — even encrypted — can be extracted by a determined student, because the app must be able to decrypt it.

---

## 5. Quiz Data Representation

| Table | Key columns |
| ----- | ----------- |
| `question` | `id`, `version`, `type`, `body_json`, `key_json`, `topic`, `difficulty`, `irt_b` |
| `quiz_template` | `id`, `selection_json`, `duration_s`, `scheme_json`, `shuffle` |
| `attempt` | `id`, `template_id`, `student_id`, `question_refs` (ID + version list), `seed`, `started_at`, `deadline`, `state` |
| `answer` | `attempt_id`, `question_id`, `value_json`, `seq`, `received_at` |
| `score` | `attempt_id`, `per_question_json`, `total`, `scheme_version` |
| `item_stats` | `question_id`, `version`, `attempts`, `p_value`, `discrimination` |

**Payload to the device** for a graded attempt: question bodies and options (in shuffled order), the deadline and server time. **Not** sent: keys, explanations (until results are released), or other students' data.

**Answer values** are typed JSON: `{"choice": "B"}`, `{"choices": ["A", "C"]}`, `{"number": 9.81}`, `{"text": "photosynthesis"}`.

> **Runtime caveat:** Floating-point numbers can't represent most decimals exactly (9.81 is stored as a nearby binary value). Numeric questions therefore always compare with a tolerance: `|answer − key| ≤ tolerance`. On the JVM, Dart VM, Swift and JavaScript, `double` is the same IEEE 754 64-bit format, so the comparison behaves identically on every platform.

---

## 6. Step-by-Step Execution

Ravi's attempt `attempt-ravi-mock3` has 10 questions.

**Step 1: Start.** At 10:00:00 server time, the server creates the attempt: seed = FNV-1a(`attempt-ravi-mock3`) = **26007363**, deadline = **10:30:00**. Ravi's phone, four minutes fast, shows 10:04:00; the computed offset is −4 minutes, so the countdown shows 30:00.

**Step 2: Shuffle.** xorshift32 seeded with 26007363 drives Fisher–Yates over Q1…Q8 (the first eight questions; Q9 and Q10 stay last as numeric questions in this template). Order: **Q1, Q5, Q3, Q6, Q4, Q8, Q7, Q2**. Meera's attempt ID gives a different seed and the order Q2, Q7, Q8, Q6, Q1, Q5, Q4, Q3.

**Step 3: Answer and autosave.** Each choice is saved locally with an increasing sequence number and sent. At minute 12, a tunnel: answers queue locally and flush at minute 14. The server accepts them, since they arrive before the deadline.

**Step 4: Submit.** Ravi submits at 10:27. The server marks the attempt submitted. (If he hadn't, the server would auto-submit at 10:30:30, deadline plus grace.)

**Step 5: Score single-choice questions (Q1–Q5).** Correct, correct, wrong, unanswered, correct → 4 + 4 − 1 + 0 + 4 = **11**.

**Step 6: Score multi-select questions (Q6–Q8).**

* Q6 key {A, C}, chosen {A, C} → exact → **+4**.
* Q7 key {A, B, D}, chosen {A, B} → two correct, none wrong → **+2**.
* Q8 key {B, C}, chosen {B, D} → D is wrong → **−1**.

Subtotal **5**.

**Step 7: Score numeric questions (Q9–Q10).** Q9 key 9.8, tolerance 0.1, answer 9.81 → |9.81 − 9.8| ≈ 0.01 ≤ 0.1 → **+4**. Q10 key 3.0, tolerance 0.1, answer 3.5 → **0**. Subtotal **4**.

**Step 8: Total.** 11 + 5 + 4 = **20 out of 40**.

<!-- diagram: diagrams/08-scoring-walkthrough.mmd -->
```mermaid
flowchart TB
    S["single choice<br/>Q1–Q5: 4 + 4 − 1 + 0 + 4 = 11"] --> T["total 20 / 40"]
    M["multi-select<br/>Q6–Q8: 4 + 2 − 1 = 5"] --> T
    N["numeric<br/>Q9–Q10: 4 + 0 = 4"] --> T
```

**Step 9: Kabir's late answers.** Kabir switched to airplane mode at 10:29 and kept answering, then reconnected at 10:35. His answers arrive at 10:35, after deadline + grace. The server rejects them; his attempt was auto-submitted at 10:30:30 with the answers received before then.

---

## 7. Time Complexity

| Operation | Cost | Why |
| --------- | ---: | --- |
| Create attempt | O(q) | Select q questions and compute the shuffle |
| Fisher–Yates shuffle | O(q) | One pass with one swap per position |
| Save one answer | O(1) | Upsert keyed by `(attempt, question)` with a sequence check |
| Score an attempt | O(q · k) | Each of q questions; multi-select compares up to k options using sets |
| Score all attempts | O(n · q · k) | n students |
| Item difficulty for one question | O(n) | Count correct responses |
| Discrimination | O(n log n) | Sort students by total score to form upper and lower groups |
| Live leaderboard update | O(log k) | Heap of the top k players |

**Why Fisher–Yates is O(q) and not O(q²):** each step picks one random index and swaps — constant work — instead of searching or removing from the middle of a list.

**Best case:** a practice quiz scored on the device: microseconds.

**Worst case:** the start spike. 2,000 students pressing Start within seconds means 2,000 attempt creations plus question payload downloads at once. Pre-generate question payloads per template (cacheable, identical for everyone; only the order differs, and the client can apply the seeded shuffle itself), so the server work per start is small. See [Scalability](../../08-system-design/scalability/README.md) for spike handling.

---

## 8. Space Complexity

| Data | Grows with | Note |
| ---- | ---------- | ---- |
| Question bank | Questions × versions | Old versions kept while attempts reference them |
| Attempts | Students × quizzes | Small: IDs, seed, times |
| Answers | Students × questions × changes | Only the latest per question is kept in the hot table; history optional |
| Device payload | Questions in one attempt | Text and small images; large media loaded lazily |
| Leaderboard heap | k entries | O(k), independent of the number of players |
| Shuffle | O(q) | One copy of the question list |

The seed makes the shuffled order **free to store**: instead of saving the permutation (q numbers), the engine saves one 32-bit seed and recomputes the order when needed.

---

## 9. Advantages and Risks

**Advantages of a well-designed engine:**

* Fair timing that device clocks can't change.
* No lost answers through local saves and idempotent sequence-numbered uploads.
* Reproducible, cross-platform shuffles from a single seed.
* Trusted scores computed where the key is safe.
* Data to improve question quality over time.

**Risks:**

* **Client-side timers or scoring** for tests that matter.
* **Keys or explanations shipped early** to the device.
* **Platform-specific randomness** that makes reviews and support impossible.
* **Floating-point equality** for numeric answers.
* **Editing questions in place** during a live test.
* **The 10:00 spike** overloading attempt creation.
* **Over-surveillance** — invasive proctoring (camera, screen recording) of children without strong justification and consent.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

A deterministic shuffle that produces the same order on every platform:

```kotlin
/** 32-bit FNV-1a hash of the UTF-8 bytes of [s]. */
fun fnv1a(s: String): Int {
    var h = 0x811c9dc5.toInt()
    for (b in s.toByteArray(Charsets.UTF_8)) {
        h = h xor (b.toInt() and 0xff)
        h *= 16777619                       // Int multiplication wraps modulo 2^32
    }
    return h
}

/** xorshift32: tiny, fast, identical on every platform. Not for security. */
class XorShift32(seed: Int) {
    private var x = if (seed == 0) 1 else seed
    fun next(): UInt {
        x = x xor (x shl 13); x = x xor (x ushr 17); x = x xor (x shl 5)
        return x.toUInt()
    }
}

/** Fisher–Yates shuffle driven by a seed, so the same attempt always gets the same order. */
fun <T> seededShuffle(items: List<T>, seed: Int): List<T> {
    val out = items.toMutableList()
    val rng = XorShift32(seed)
    for (i in out.lastIndex downTo 1) {
        val j = (rng.next() % (i + 1).toUInt()).toInt()
        out[i] = out[j].also { out[j] = out[i] }
    }
    return out
}

fun main() {
    val questions = (1..8).map { "Q$it" }
    val seed = fnv1a("attempt-ravi-mock3")
    println("seed ${seed.toUInt()}")
    println(seededShuffle(questions, seed))
    println(seededShuffle(questions, seed))                     // same seed → same order
    println(seededShuffle(questions, fnv1a("attempt-meera-mock3")))
}
```

Output:

```text
seed 26007363
[Q1, Q5, Q3, Q6, Q4, Q8, Q7, Q2]
[Q1, Q5, Q3, Q6, Q4, Q8, Q7, Q2]
[Q2, Q7, Q8, Q6, Q1, Q5, Q4, Q3]
```

What happens internally:

* Kotlin `Int` arithmetic wraps on overflow (two's complement), which is exactly the "modulo 2³²" behaviour FNV-1a and xorshift32 need. `ushr` is the unsigned right shift, so the sign bit doesn't smear in.
* `UInt` makes the modulo treat the 32 bits as unsigned, matching `>>> 0` in JavaScript and masked integers in Dart.
* `out[i] = out[j].also { out[j] = out[i] }` is the idiomatic Kotlin swap.
* `kotlin.random.Random(seed)` would also be deterministic, but its algorithm isn't the same as Dart's `Random(seed)` or Swift's generators. Owning the algorithm is what makes the order identical everywhere — the TypeScript port in section 15 prints the same lists.

---

## 11. Dart Example

Scoring an attempt with negative marking, partial credit and numeric tolerance, using Dart 3 sealed classes:

```dart
sealed class Question {
  const Question(this.id);
  final String id;
}

class Single extends Question {
  const Single(super.id, this.key);
  final String key;
}

class Multi extends Question {
  const Multi(super.id, this.key);
  final Set<String> key;
}

class Numeric extends Question {
  const Numeric(super.id, this.key, this.tolerance);
  final double key;
  final double tolerance;
}

/// Illustrative scheme: single +4/−1, multi exact +4 / +1 per correct pick / −1 if any wrong,
/// numeric +4 within tolerance. Unanswered (null) scores 0.
int score(Question q, Object? answer) {
  if (answer == null) return 0;
  return switch (q) {
    Single(:final key) => answer == key ? 4 : -1,
    Multi(:final key) => () {
        final picked = answer as Set<String>;
        if (picked.difference(key).isNotEmpty) return -1;
        if (picked.length == key.length) return 4;
        return picked.length;
      }(),
    Numeric(:final key, :final tolerance) => ((answer as double) - key).abs() <= tolerance ? 4 : 0,
  };
}

void main() {
  final quiz = <Question>[
    const Single('Q1', 'A'), const Single('Q2', 'C'), const Single('Q3', 'B'),
    const Single('Q4', 'D'), const Single('Q5', 'A'),
    const Multi('Q6', {'A', 'C'}), const Multi('Q7', {'A', 'B', 'D'}), const Multi('Q8', {'B', 'C'}),
    const Numeric('Q9', 9.8, 0.1), const Numeric('Q10', 3.0, 0.1),
  ];
  final answers = <String, Object?>{
    'Q1': 'A', 'Q2': 'C', 'Q3': 'D', 'Q4': null, 'Q5': 'A',
    'Q6': {'A', 'C'}, 'Q7': {'A', 'B'}, 'Q8': {'B', 'D'},
    'Q9': 9.81, 'Q10': 3.5,
  };
  final perQuestion = [for (final q in quiz) score(q, answers[q.id])];
  print(perQuestion);
  print('total ${perQuestion.reduce((a, b) => a + b)} / ${quiz.length * 4}');
}
```

Output:

```text
[4, 4, -1, 0, 4, 4, 2, -1, 4, 0]
total 20 / 40
```

* The `switch` expression over a `sealed` class is exhaustive: adding a new question type without a scoring rule fails to compile.
* Destructuring patterns like `Single(:final key)` read fields directly in the case.
* `Set.difference` finds wrongly chosen options in O(k) with hashing.
* This code runs on the **server** for graded tests (Dart can run server-side too), and in the app only for practice quizzes whose keys are allowed on the device.

---

## 12. Android Example

A question screen whose answers survive process death, using `SavedStateHandle`:

```kotlin
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.selection.selectable
import androidx.compose.material3.RadioButton
import androidx.compose.material3.Text
import androidx.compose.foundation.layout.Row
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.ui.Modifier
import androidx.lifecycle.SavedStateHandle
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.launch

/** Persists answers locally and in the outbox; the app-level sync sends them with sequence numbers. */
interface AnswerStore {
    suspend fun save(attemptId: String, questionId: String, choice: String, seq: Long)
}

class QuestionViewModel(
    private val handle: SavedStateHandle,
    private val store: AnswerStore,
    private val attemptId: String,
) : ViewModel() {
    /** Restored automatically after the OS kills the process in the background. */
    val answers: StateFlow<Map<String, String>> = handle.getStateFlow("answers", emptyMap())

    fun choose(questionId: String, choice: String) {
        handle["answers"] = answers.value + (questionId to choice)
        val seq: Long = (handle.get<Long>("seq") ?: 0L) + 1
        handle["seq"] = seq
        viewModelScope.launch { store.save(attemptId, questionId, choice, seq) }
    }
}

@Composable
fun SingleChoice(vm: QuestionViewModel, questionId: String, prompt: String, options: List<Pair<String, String>>) {
    val answers by vm.answers.collectAsState()
    Column {
        Text(prompt)
        options.forEach { (id, label) ->
            Row(Modifier.selectable(selected = answers[questionId] == id, onClick = { vm.choose(questionId, id) })) {
                RadioButton(selected = answers[questionId] == id, onClick = null)
                Text(label)
            }
        }
    }
}
```

What happens internally:

* `SavedStateHandle` writes its values into the activity's saved-instance-state `Bundle`. If Android kills the backgrounded process (common on low-RAM phones when the student switches apps), the values are restored when the student returns.
* `getStateFlow` exposes a key as a `StateFlow`, so Compose recomposes when an answer changes.
* The saved state is a **fast-restore cache**, not the source of truth: `AnswerStore` writes to Room and the outbox, and the server holds the authoritative answers. Bundles have size limits, so only small values (answer IDs, a counter) go there.
* `Modifier.selectable` makes the whole row the tap target with the correct accessibility role, and `RadioButton(onClick = null)` avoids a second, competing click handler.

---

## 13. Flutter Example

A countdown driven by the server deadline and clock offset, with proper timer cleanup:

```dart
import 'dart:async';
import 'package:flutter/material.dart';

class QuizCountdown extends StatefulWidget {
  const QuizCountdown({super.key, required this.deadline, required this.serverOffset, required this.onTimeUp});
  final DateTime deadline;        // from the server, UTC
  final Duration serverOffset;    // server time − device time, measured at start
  final VoidCallback onTimeUp;

  @override
  State<QuizCountdown> createState() => _QuizCountdownState();
}

class _QuizCountdownState extends State<QuizCountdown> {
  Timer? _timer;
  Duration _left = Duration.zero;
  bool _fired = false;

  Duration _remaining() {
    final serverNow = DateTime.now().toUtc().add(widget.serverOffset);
    final left = widget.deadline.difference(serverNow);
    return left.isNegative ? Duration.zero : left;
  }

  @override
  void initState() {
    super.initState();
    _left = _remaining();
    _timer = Timer.periodic(const Duration(seconds: 1), (_) {
      setState(() => _left = _remaining());
      if (_left == Duration.zero && !_fired) {
        _fired = true;
        widget.onTimeUp();          // submit what we have; the server enforces the deadline anyway
      }
    });
  }

  @override
  void dispose() {
    _timer?.cancel();               // no ticks after the widget is gone
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final m = _left.inMinutes.toString().padLeft(2, '0');
    final s = (_left.inSeconds % 60).toString().padLeft(2, '0');
    return Semantics(
      label: '$m minutes $s seconds left',
      child: Text('$m:$s', style: const TextStyle(fontFeatures: [FontFeature.tabularFigures()])),
    );
  }
}
```

* Remaining time is **recomputed** from the deadline every tick, not decremented. A decrementing counter drifts when the app is backgrounded and timers pause; recomputing always shows the truth.
* `dispose` cancels the timer; otherwise it would keep calling `setState` on a disposed widget and throw.
* `_fired` ensures `onTimeUp` runs once even though the timer keeps ticking at zero.
* Tabular figures stop the digits from jiggling as they change width, and `Semantics` gives screen readers a meaningful label instead of "zero five colon two one".

---

## 14. iOS Example

A SwiftUI countdown using `TimelineView`, with auto-submit when time runs out:

```swift
import SwiftUI

struct AttemptTimer: View {
    let deadline: Date                 // from the server
    let serverOffset: TimeInterval     // server time − device time
    let onTimeUp: () -> Void
    @State private var submitted = false

    private func remaining(at date: Date) -> Int {
        max(0, Int(deadline.timeIntervalSince(date.addingTimeInterval(serverOffset)).rounded(.up)))
    }

    var body: some View {
        TimelineView(.periodic(from: .now, by: 1)) { context in
            let left = remaining(at: context.date)
            Text(String(format: "%02d:%02d", left / 60, left % 60))
                .monospacedDigit()
                .foregroundStyle(left < 60 ? .red : .primary)
                .accessibilityLabel("\(left / 60) minutes \(left % 60) seconds left")
                .onChange(of: left == 0) { _, isZero in
                    if isZero && !submitted {
                        submitted = true
                        onTimeUp()
                    }
                }
        }
    }
}
```

* `TimelineView(.periodic(by: 1))` asks SwiftUI to re-evaluate the body every second with a fresh `context.date`; there's no `Timer` to invalidate, so nothing leaks when the view disappears.
* `onChange(of:)` with the two-parameter closure (iOS 17) fires when "time is up" flips to true; `@State submitted` prevents double submission.
* `AttemptTimer` is a struct holding values and a closure. If the closure captures a view model, capture it weakly or make sure the view model doesn't also hold the view, to avoid a retain cycle.
* The red colour under one minute is paired with the spoken label, so it isn't the only signal.

---

## 15. React Native Example

The same seeded shuffle in TypeScript, so a React Native app shows the same order as Android, iOS and the server:

```ts
/** UTF-8 bytes of a string, without relying on TextEncoder being available. */
function utf8(s: string): number[] {
  const out: number[] = [];
  for (const ch of s) {
    const c = ch.codePointAt(0) ?? 0;
    if (c < 0x80) out.push(c);
    else if (c < 0x800) out.push(0xc0 | (c >> 6), 0x80 | (c & 63));
    else if (c < 0x10000) out.push(0xe0 | (c >> 12), 0x80 | ((c >> 6) & 63), 0x80 | (c & 63));
    else out.push(0xf0 | (c >> 18), 0x80 | ((c >> 12) & 63), 0x80 | ((c >> 6) & 63), 0x80 | (c & 63));
  }
  return out;
}

/** 32-bit FNV-1a over UTF-8 bytes. */
export function fnv1a(s: string): number {
  let h = 0x811c9dc5;
  for (const b of utf8(s)) {
    h ^= b;
    h = Math.imul(h, 16777619) >>> 0;   // 32-bit multiply, kept unsigned
  }
  return h;
}

/** Fisher–Yates with xorshift32; must match the Kotlin and Dart versions bit for bit. */
export function seededShuffle<T>(items: readonly T[], seed: number): T[] {
  const out = [...items];
  let x = seed | 0 || 1;
  for (let i = out.length - 1; i > 0; i--) {
    x ^= x << 13;
    x ^= x >>> 17;
    x ^= x << 5;
    const j = (x >>> 0) % (i + 1);
    [out[i], out[j]] = [out[j], out[i]];
  }
  return out;
}

const qs = Array.from({ length: 8 }, (_, i) => `Q${i + 1}`);
console.log(fnv1a('attempt-ravi-mock3'));
console.log(seededShuffle(qs, fnv1a('attempt-ravi-mock3')).join(', '));
console.log(seededShuffle(qs, fnv1a('attempt-meera-mock3')).join(', '));
```

Output:

```text
26007363
Q1, Q5, Q3, Q6, Q4, Q8, Q7, Q2
Q2, Q7, Q8, Q6, Q1, Q5, Q4, Q3
```

And a countdown hook that recomputes from the deadline and cleans up its interval:

```tsx
import { useEffect, useRef, useState } from 'react';

export function useCountdown(deadlineMs: number, serverOffsetMs: number, onTimeUp: () => void) {
  const compute = () => Math.max(0, Math.ceil((deadlineMs - (Date.now() + serverOffsetMs)) / 1000));
  const [secondsLeft, setSecondsLeft] = useState(compute);
  const onTimeUpRef = useRef(onTimeUp);
  onTimeUpRef.current = onTimeUp;            // always call the latest callback

  useEffect(() => {
    let fired = false;
    const id = setInterval(() => {
      const left = compute();
      setSecondsLeft(left);
      if (left === 0 && !fired) {
        fired = true;
        onTimeUpRef.current();
      }
    }, 1000);
    return () => clearInterval(id);          // stop when the quiz screen unmounts
  }, [deadlineMs, serverOffsetMs]);

  return secondsLeft;
}
```

What happens internally:

* JavaScript bitwise operators work on 32-bit signed integers; `Math.imul` multiplies with 32-bit wrap-around and `>>> 0` reinterprets the result as unsigned — the same arithmetic as Kotlin's `Int`/`UInt`.
* Numbers here are small JS heap values; the shuffle allocates one array copy per call.
* `utf8` encodes code points by hand so the hash sees the same bytes as Kotlin's `toByteArray(Charsets.UTF_8)` without depending on `TextEncoder`, which React Native's TypeScript types don't declare and older Hermes builds lack.
* The hook's cleanup clears the interval, so leaving the quiz screen stops the timer. Storing `onTimeUp` in a ref avoids restarting the interval whenever the parent re-renders with a new callback.

---

## 16. FinTech Example

### Server Time Decides

| Quiz engine | PayFlow |
| ----------- | ------- |
| Attempt deadline fixed at start | Payment link or OTP expiry fixed at creation |
| Client shows countdown with an offset | Checkout shows "link expires in 9:41" |
| Late answers rejected by the server | Expired OTPs and links rejected by the server |
| Grace period for latency | Short tolerance windows for OTPs |

### The Client Never Computes Its Own Result

A student's app never decides its own score for a graded test, and a checkout page never decides its own price. The client sends **inputs** — answers, cart items, coupon codes — and the server computes the **outcome** from data the client can't change: the answer key, the price list, the discount rules. The client may preview a total for UX, but the authoritative value comes from the server and is what gets charged or recorded. See [Payment System](../../08-system-design/payment-system/README.md).

### Leaderboards and Money

Live quiz contests that award prizes become regulated in many places when entry is paid. If EduVerse ever offered paid contests with prizes, they would need legal review; for children, simply don't. Keep classroom leaderboards free and focused on learning.

---

## 17. EdTech Example

| EduVerse quiz | Design |
| ------------- | ------ |
| Lesson practice | Key on device; instant feedback and explanations; works offline |
| Chapter test | Server scoring; results after the window closes |
| Mock exam | Server deadline, autosave, seeded shuffle, negative marking per template |
| Offline school exam | Pre-downloaded encrypted paper unlocked at start time; answers signed and synced later; results computed on the server |
| Live class quiz | WebSocket answers; top-10 heap; one broadcast per second |
| Question quality | Item analysis after each test; flagged items reviewed |

<!-- diagram: diagrams/12-live-leaderboard.mmd -->
```mermaid
flowchart TB
    A["answers stream in"] --> S["update player score"]
    S --> H["min-heap of top 10"]
    H --> B["broadcast leaderboard<br/>once per second"]
    B --> C["clients render<br/>top 10 + own rank"]
```

**Item analysis.** After Mock Test 3, the engine computes for each question:

* **Difficulty (p-value)** — the fraction of students who answered correctly. Q3: 6 of 10 → p = 0.6.
* **Discrimination (D)** — the correct rate in the top-scoring group minus the bottom group. Q3: 0.8 − 0.4 = 0.4, a healthy positive value.

Questions with p near 0 or 1 tell you little; questions with D ≤ 0 (weaker students do as well or better) are often ambiguous or have a wrong key.

<!-- diagram: diagrams/10-item-analysis.mmd -->
```mermaid
flowchart TB
    R["responses to Q3"] --> P["difficulty p<br/>6 of 10 correct = 0.6"]
    R --> D["discrimination D<br/>upper 0.8 − lower 0.4 = 0.4"]
    P --> V["review questions with<br/>p near 0 or 1, or D ≤ 0"]
    D --> V
```

**Offline exams.** Some schools hold tests where connectivity is unreliable. The paper is downloaded in advance, encrypted, and unlocked by a key released at the start time (or entered by the invigilator). Answers are stored on the device with device timestamps and signed, then synced. Because device time can't be fully trusted, these exams rely on supervision in the room, not on the app alone. See [Offline Learning](../offline-learning/README.md).

---

## 18. AI Example

* **Question generation needs validation.** A model can draft questions and distractors from a lesson, but drafts must be checked by a teacher for correctness, ambiguity and bias, then field-tested; item analysis catches what review misses.
* **Adaptive testing with IRT.** In the Rasch (one-parameter) model, the probability that a student with ability θ answers a question of difficulty b correctly is P = 1 ÷ (1 + e^−(θ − b)). For θ = 0.5: b = −1 gives about 0.818, b = 0 gives 0.622, b = 1 gives 0.378. An adaptive test picks the question that is most informative at the current θ (difficulty close to θ), then updates θ.
* **AI explanations after submission.** Personalised explanations of wrong answers are useful once results are released; during a graded attempt, the AI tutor must be unavailable for that quiz.
* **Free-text answers.** Models can grade short answers against a rubric, with the same human-confirmation rules as [Assignments](../assignments/README.md#18-ai-example).
* **Proctoring with restraint.** AI-based webcam proctoring is invasive, error-prone and stressful, especially for minors. Prefer lower-stakes designs, question pools, randomisation and supervised settings.

<!-- diagram: diagrams/11-adaptive-loop.mmd -->
```mermaid
flowchart TB
    E["ability estimate θ"] --> P["pick question with<br/>difficulty b near θ"]
    P --> A["student answers"]
    A --> U["update θ<br/>up if correct, down if wrong"]
    U --> S{"precise enough<br/>or max length?"}
    S -->|"no"| E
    S -->|"yes"| F["finish"]
```

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Physics Wallah** | If designing large timed mock tests, you would fix each attempt's deadline on the server and pre-generate cacheable question payloads to absorb the start spike. |
| **Teachmint** | If designing classroom quizzes on shared school tablets, you would autosave answers locally with sequence numbers so a network drop loses nothing. |
| **Google** | If designing a forms-based quiz product, you would keep answer keys server-side for graded quizzes and release feedback only when the teacher allows. |
| **Razorpay** | If designing payment links, you would enforce expiry with server time and show clients a countdown based on a measured offset. |
| **Juspay** | If designing a checkout SDK used across platforms, you would implement any client-side deterministic logic once per platform with shared test vectors, as with a seeded shuffle. |
| **PhonePe** | If designing a rewards quiz inside a payments app, you would compute outcomes only on the server and rate-limit attempts per user. |

---

## 20. Architecture Insight

A Staff Engineer separates **what must be trusted** (time, keys, scores) from **what can be local** (rendering, countdowns, practice).

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Timer | Client — works offline, cheatable | Server deadline + client display — fair |
| Scoring | Device — instant, insecure | Server — trusted, results after submit |
| Randomness | Platform RNG — easy, inconsistent | Own seeded PRNG — reproducible |
| Answer storage | Only at submit — simple, lossy | Autosave with sequence numbers — robust |
| Question edits | In place — simple | Versioned, frozen per attempt — consistent |
| Proctoring | Invasive monitoring — strong signals | Design-based integrity — respectful |

How experienced teams apply this:

* **Fix the deadline at start on the server**; display it with a measured offset.
* **Autosave idempotently**; reject answers after deadline + grace.
* **Derive randomness from a seed** with an algorithm you own and test across platforms.
* **Keep graded keys on the server**; ship keys only for practice.
* **Version questions** and freeze them per attempt.
* **Analyse items after every test**, and fix or retire bad questions.

Experienced engineers ask:

> "What would a motivated student with a modified app and a fast-forwarded clock be able to change?"

---

## 21. Design Decision Lab

**Scenario:** EduVerse's mock tests currently ship the answer key inside the question payload and score on the device, so results appear instantly even offline. Rankings from these tests are published to students and parents. Teachers report suspiciously perfect scores, and a "key extractor" is circulating in student groups.

**Should the team:**

* **Option A** — Keep on-device scoring but encrypt the key in the payload and add root/jailbreak detection?
* **Option B** — Move the key and scoring to the server for graded tests; show results after submission (or after the test window closes), and keep on-device scoring only for practice quizzes?

<!-- diagram: diagrams/13-scoring-decision.mmd -->
```mermaid
flowchart TB
    Start["graded mock test<br/>scores affect rankings"] --> A
    Start --> B
    subgraph A["Option A — score on device"]
        A1["answer key ships<br/>in the app"] --> A2["key extractable,<br/>scores forgeable"]
    end
    subgraph B["Option B — score on server"]
        B1["key never leaves<br/>the server"] --> B2["results after submit,<br/>trusted totals"]
    end
    A ~~~ B
    B --> Pick["Choose B"]
```

**Discussion:** Option A raises the bar slightly, but the app must decrypt the key to score, so the key and the decryption logic are both on the device. Root detection is bypassable, and one successful extraction is shared with everyone. The scores remain whatever the device reports, so rankings can't be trusted.

Option B removes the key from the device entirely. The client sends answers; the server scores them with the frozen question versions and the template's marking scheme. Results appear a moment after submission — or, for fairness, after the window closes so early finishers can't share answers. Offline practice keeps instant feedback because nothing important depends on it.

Production systems choose **Option B** for anything whose score matters.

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

* A quiz engine separates the question bank, quiz templates and frozen per-student attempts.
* Each question type has its own scoring rule; numeric answers always use a tolerance.
* The server fixes the deadline at start; apps display it with a clock offset and the server rejects late answers.
* Answers autosave locally and upload idempotently with sequence numbers.
* Seeded Fisher–Yates with an owned PRNG gives the same order on every platform and on the server, in O(q).
* Graded keys and scoring stay on the server; practice quizzes can score on the device.
* Item analysis (difficulty, discrimination) and IRT-based adaptive testing improve measurement over time.

**Next chapters:** [Video Learning](../video-learning/README.md) · [Recommendation System](../recommendation-system/README.md) · [Heap](../../02-data-structures/13-heap/README.md)
