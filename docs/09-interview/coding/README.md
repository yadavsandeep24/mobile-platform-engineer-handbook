# Coding Interviews

> **Volume 9 – Interview**
>
> *"The interviewer isn't grading your answer. They're grading the path you took to reach it."*

---

## 1. Introduction

PayFlow is hiring a mobile engineer for its checkout SDK team. Two candidates get the same 45-minute problem:

> *Given a list of payment requests, each with an idempotency key and a timestamp, return the requests that repeat a key seen less than 10 minutes earlier.*

**Candidate A** starts typing within a minute. They write two nested loops, go quiet for fifteen minutes, and finish with code that flags every repeated key — including repeats from hours earlier. When the interviewer asks about the 10-minute rule, there's no time left to fix it.

**Candidate B** spends the first five minutes asking questions. Is the list sorted by time? Can it be empty? Does a flagged duplicate restart the 10-minute window? Then they say: *"The brute force compares each request with every earlier one — O(n²). The repeated question is 'when did I last see this key?', so a HashMap from key to last timestamp makes it O(n)."* They code it in twelve minutes, trace an example by hand, find one off-by-one bug themselves, and spend the last five minutes discussing how to bound memory for an endless stream.

Both candidates knew what a HashMap is. Only one of them **showed** the interviewer how they think.

<!-- diagram: diagrams/01-two-candidates.mmd -->
```mermaid
flowchart TB
    P["Problem: flag duplicate payment<br/>requests within 10 minutes"]
    P --> A["Candidate A<br/>starts typing at minute 1"]
    P --> B["Candidate B<br/>asks 3 questions first"]
    A --> A2["Nested loops · silent ·<br/>misses the window rule"]
    B --> B2["States brute force · optimizes<br/>to a HashMap · tests edges"]
    A2 --> AR["No hire · interviewer<br/>saw no reasoning"]
    B2 --> BR["Hire · interviewer saw<br/>how B thinks"]
```

A **coding interview** is a timed session — usually 45 to 60 minutes — in which you solve a programming problem while an engineer watches, asks questions and writes feedback. This chapter treats it as an engineering problem with known inputs, a known scoring system and a repeatable method.

The data-structure and complexity knowledge comes from earlier volumes: [Big O](../../01-computer-science-foundations/04-big-o/README.md), [Space Complexity](../../01-computer-science-foundations/05-space-complexity/README.md), [Arrays](../../02-data-structures/01-arrays/README.md) and [Dynamic Arrays](../../02-data-structures/02-dynamic-arrays/README.md). This chapter is about using that knowledge under interview conditions.

### Learning Objectives

After completing this chapter, you will be able to:

* Explain what a coding round measures, and why process matters as much as the final code.
* Recognize the main round formats a mobile engineer meets: algorithms, practical, take-home and debugging.
* Apply a seven-step framework, from clarifying the problem to analyzing complexity.
* Map problem signals ("sorted", "window", "top k") to standard techniques.
* Use input constraints to choose a target complexity before writing code.
* Avoid the common mistakes that sink otherwise capable candidates.
* Solve classic mobile-flavoured problems — LRU caches, debounced search, money splitting, timetable clashes — in Kotlin, Dart, Swift and TypeScript.

---

## 2. Why Do Companies Run Coding Interviews?

### The Hiring Problem

A company hiring an engineer wants to predict one thing: **will this person write good software here?** It can't watch a candidate work for six months, so it needs a short, repeatable **proxy** — a small task that correlates with the real job.

Early tech interviews often used **brainteasers** ("how many golf balls fit in a bus?"). Over time, many companies concluded these predicted little. Google's then head of people operations said publicly in 2013 that brainteasers were "a complete waste of time" for predicting performance. The industry largely moved to asking candidates to **write real code for a small, well-defined problem**.

### What a Coding Round Can and Can't Show

| A coding round can show | A coding round can't show well |
| ----------------------- | ------------------------------ |
| Breaking a vague problem into precise steps | Designing a large system over months |
| Choosing a suitable data structure | Working with a team and a codebase |
| Writing correct code without an IDE's help | Debugging a production incident |
| Reasoning about time and space cost | Product judgement and prioritization |
| Explaining your thinking and taking hints | Long-term ownership and mentoring |

That's why a full interview **loop** combines coding with other rounds: mobile platform depth, system design, SDK design and behavioural rounds, each covered in this volume.

> **Clarification:** Coding interviews are an imperfect proxy, and critics point out that they reward practice with a particular problem style. That doesn't change how you prepare. It does mean that, as an interviewer, you should score the reasoning, not whether the candidate recognized the problem.

---

## 3. Problem Statement

> **How can an engineer reliably show their real problem-solving ability in 45 minutes, under observation, on an unfamiliar problem?**

### EduVerse

EduVerse is hiring for its offline-sync team. The work involves merging attendance records edited on several devices, detecting timetable clashes and keeping a local cache within a memory budget. The team's coding round uses exactly those kinds of problems, because an engineer who can't reason about intervals and caches in a 45-minute round will struggle with them in the codebase too.

### PayFlow

PayFlow's SDK runs inside thousands of merchant apps. A bug that double-charges or loses a paisa is a production incident with money attached. Its coding round leans on correctness: idempotency, integer money arithmetic, edge cases (empty input, duplicate keys, clock skew) and clear verification.

### Engineering Challenge

| Round style | What the interviewer is really checking |
| ----------- | --------------------------------------- |
| Algorithms (arrays, maps, graphs) | Can you choose a data structure and reason about cost? |
| Practical mobile (build a screen) | Do you know the platform's lifecycle, threading and state tools? |
| Take-home project | Do you structure, test and document code like a professional? |
| Debugging an existing codebase | Can you read unfamiliar code and form hypotheses? |
| Pair programming | Do you collaborate, ask for input and accept suggestions? |

Candidates must decide:

* How much time to spend clarifying before writing code?
* When to stop at a brute-force solution and when to push for the optimal one?
* How much to talk while coding?
* How to recover when stuck or when a test fails?

---

## 4. How the Round Works

### A Typical 45-Minute Round

<!-- diagram: diagrams/02-round-timeline.mmd -->
```mermaid
flowchart TB
    T1["0–5 min · introductions"]
    T2["5–10 min · clarify the problem<br/>inputs, outputs, edge cases"]
    T3["10–15 min · approach<br/>brute force, then better, agree"]
    T4["15–35 min · write the code<br/>narrate as you go"]
    T5["35–40 min · test by hand<br/>fix bugs, state complexity"]
    T6["40–45 min · follow-ups and<br/>your questions"]
    T1 --> T2 --> T3 --> T4 --> T5 --> T6
```

The minutes are approximate, but the shape is stable: roughly **a third of the time before code**, roughly half writing code, and the rest testing and discussing.

### Who Is in the Room

* **The interviewer** — usually an engineer at your level or above. They have a problem, a set of hints and a feedback form.
* **The shared editor** — often a plain online editor without autocomplete, sometimes a whiteboard, sometimes a real IDE (more common in practical rounds).
* **The hiring committee or hiring manager** — doesn't attend, but reads the interviewer's written notes. Everything you want credit for must be **said out loud**, so the interviewer can write it down.

### Round Formats

<!-- diagram: diagrams/03-round-formats.mmd -->
```mermaid
flowchart TB
    R["Coding rounds for mobile roles"]
    R --> D["Algorithms round<br/>arrays, maps, graphs<br/>measures problem solving"]
    R --> P["Practical round<br/>build a screen or a component<br/>measures platform fluency"]
    D ~~~ T["Take-home<br/>small app in days<br/>measures structure and taste"]
    P ~~~ G["Debugging round<br/>fix a broken codebase<br/>measures reading code"]
    R --> T
    R --> G
```

| Format | Typical length | What to optimize for |
| ------ | -------------: | -------------------- |
| Phone or video screen | 45–60 min | One medium problem, clean and tested |
| Onsite algorithms round | 45–60 min | One medium-hard problem, or two shorter ones |
| Practical mobile round | 60–90 min | A working screen with correct lifecycle and state handling |
| Take-home | a few hours, over a few days | Structure, tests, README, sensible trade-offs |
| Debugging round | 45–60 min | Hypotheses, logging, narrowing the cause |

> **Note:** Formats differ between companies and change over time. When you're invited to a round, it's normal and smart to ask the recruiter: "What format is this round, which languages are allowed, and is there an IDE?"

### Hints Are Part of the Design

Interviewers plan hints in advance. Taking a hint well — acknowledging it, applying it and explaining why it helps — is a positive signal. Ignoring hints, or needing the same hint twice, is a negative one.

---

## 5. The Framework, Step by Step

A **framework** is a fixed sequence of steps you follow on every problem. Its purpose isn't to look organized; it's to stop your nerves from skipping the steps that prevent mistakes.

<!-- diagram: diagrams/04-framework.mmd -->
```mermaid
flowchart TB
    S1["1 · Clarify<br/>restate, ask about inputs and limits"]
    S2["2 · Examples<br/>one normal, one edge case"]
    S3["3 · Brute force<br/>say it and its cost"]
    S4["4 · Optimize<br/>find the wasted work"]
    S5["5 · Code<br/>small functions, real names"]
    S6["6 · Test<br/>trace an example by hand"]
    S7["7 · Analyze<br/>time, space, follow-ups"]
    S1 --> S2 --> S3 --> S4 --> S5 --> S6 --> S7
    S6 -.->|"bug found"| S5
```

| Step | What you do | What you say out loud |
| ---- | ----------- | --------------------- |
| **1. Clarify** | Restate the problem; ask about input size, types, order, duplicates, empty input | "Let me make sure I understand…" |
| **2. Examples** | Write one normal example and one edge case, with expected output | "For this input I'd expect…" |
| **3. Brute force** | Describe the simplest correct approach and its cost | "The simplest version is O(n²) because…" |
| **4. Optimize** | Find the repeated or wasted work; pick a data structure that removes it | "The repeated work is…, so a HashMap…" |
| **5. Code** | Write in small, named pieces; narrate decisions | "I'll handle the empty case first…" |
| **6. Test** | Trace your example through the code line by line; then edge cases | "With k1 at 0 seconds, the map is empty, so…" |
| **7. Analyze** | State time and space complexity, and how you'd extend it | "O(n) time, O(u) space for u distinct keys…" |

### Recognizing the Pattern

Most interview problems are variations of a small set of techniques. The problem statement usually contains a signal pointing to one of them.

<!-- diagram: diagrams/05-pattern-picker.mmd -->
```mermaid
flowchart TB
    Q["Read the problem for signals"]
    Q --> I["What does the input look like?"]
    I --> A["Sorted<br/>→ binary search,<br/>two pointers"]
    I --> B["Contiguous range,<br/>time window<br/>→ sliding window"]
    I --> E["Dependencies, grid<br/>→ graph BFS / DFS"]
    A ~~~ G
    G["What is the goal?"]
    G --> C["Seen before? counts?<br/>→ HashMap / HashSet"]
    G --> D["Top k, smallest k<br/>→ heap"]
    G --> F["Count ways, best total<br/>→ dynamic programming"]
    Q --> G
```

| Signal in the problem | Likely technique | Typical complexity |
| --------------------- | ---------------- | -----------------: |
| Input is sorted, or "find a pair that sums to…" | Binary search / two pointers | O(log n) / O(n) |
| "Contiguous", "subarray", "within the last 10 minutes" | Sliding window | O(n) |
| "Have we seen…", "count", "duplicates", "anagram" | HashMap / HashSet | O(n) average |
| "Top k", "k smallest", "median of a stream" | Heap | O(n log k) |
| "Dependencies", "order of tasks", "grid", "shortest path" | Graph with BFS / DFS / topological sort | O(V + E) |
| "Number of ways", "minimum cost", choices that overlap | Dynamic programming | Varies |
| "All combinations", "all permutations" | Backtracking | Exponential |
| "Recently used", "evict the oldest" | HashMap + linked list (LRU) | O(1) per operation |

> **Simplified model:** Real problems sometimes combine techniques — a sliding window that uses a HashMap, or a graph search with a heap. Treat the table as a list of first guesses, not a lookup that always works.

---

## 6. Worked Example

Let's run the framework on the PayFlow problem from the introduction.

**Step 1 — Clarify.** The candidate asks, and the interviewer answers:

* Is the list sorted by timestamp? → *Yes, ascending.*
* How large can it be? → *Up to about a million requests.*
* What's the window exactly? → *A repeat is a duplicate if it's less than 600 seconds after the previous request with the same key.*
* Does a flagged duplicate restart the window? → *Yes — compare with the most recent request for that key.*
* What do I return? → *The duplicate requests, in order.*

**Step 2 — Examples.**

```
(k1, 0s) (k2, 30s) (k1, 200s) (k1, 900s)
→ flag (k1, 200s)          200 − 0   < 600
→ don't flag (k1, 900s)    900 − 200 ≥ 600
Empty list → empty result
```

**Step 3 — Brute force.** For each request, scan backwards through earlier requests until finding the same key, then compare times. Worst case, every request scans all earlier ones: n(n − 1)/2 comparisons → **O(n²)**. For a million requests, that's about 5 × 10¹¹ comparisons — far too slow.

**Step 4 — Optimize.** The brute force keeps asking the same question: *"when did I last see this key?"* Remember the answer instead of recomputing it.

<!-- diagram: diagrams/06-brute-to-optimal.mmd -->
```mermaid
flowchart TB
    B["Brute force: for each request,<br/>scan every earlier request"]
    B --> W["Wasted work: the same question<br/>asked again and again —<br/>when did I last see this key?"]
    W --> R["Remember the answer:<br/>HashMap key → last timestamp"]
    R --> C["n requests · O(1) average each<br/>O(n²) becomes O(n)"]
```

**Step 5 — Code.**

```kotlin
data class PaymentRequest(val idempotencyKey: String, val timestampSec: Long)

/**
 * Returns the requests that repeat an idempotency key seen less than [windowSec]
 * seconds after the previous request with that key. [requests] must be sorted by time.
 */
fun findDuplicates(requests: List<PaymentRequest>, windowSec: Long = 600): List<PaymentRequest> {
    val lastSeen = HashMap<String, Long>()
    val flagged = mutableListOf<PaymentRequest>()
    for (r in requests) {
        val previous = lastSeen[r.idempotencyKey]
        if (previous != null && r.timestampSec - previous < windowSec) {
            flagged += r
        }
        lastSeen[r.idempotencyKey] = r.timestampSec   // a duplicate restarts the window
    }
    return flagged
}
```

What happens internally: `lastSeen[key]` hashes the string and looks in one bucket — O(1) on average. Each request does one lookup and one write, so the loop is O(n). The `null` check handles the first time a key appears without `!!`.

**Step 6 — Test.** Trace the example, out loud:

<!-- diagram: diagrams/07-dedupe-trace.mmd -->
```mermaid
sequenceDiagram
    participant In as Requests
    participant M as lastSeen map
    participant Out as Flagged
    In->>M: k1 at 0s · not in map
    M-->>M: store k1 → 0
    In->>M: k2 at 30s · not in map
    M-->>M: store k2 → 30
    In->>M: k1 at 200s · 200 − 0 #lt; 600
    M->>Out: flag k1 at 200s
    M-->>M: store k1 → 200
    In->>M: k1 at 900s · 900 − 200 ≥ 600
    M-->>M: store k1 → 900 · not flagged
```

Then edge cases: empty list (loop doesn't run, returns empty), one request (never flagged), the same key at exactly 600 seconds (`600 < 600` is false, so not flagged — matches the "less than" rule agreed in step 1).

**Step 7 — Analyze.** Time: **O(n)** average. Space: **O(u)** for u distinct keys, plus the output.

**The follow-up.** A strong interviewer will push: *"Now the requests arrive as an endless stream. Your map grows forever. Fix it."* Keys older than the window can never cause a flag again, so evict them:

```kotlin
/** Streaming version: memory is bounded by the number of requests inside one window. */
class DuplicateDetector(private val windowSec: Long = 600) {
    private val lastSeen = HashMap<String, Long>()
    private val inWindow = ArrayDeque<PaymentRequest>()

    /** Returns true if [r] repeats a key seen within the window. Amortized O(1). */
    fun isDuplicate(r: PaymentRequest): Boolean {
        evictOlderThan(r.timestampSec - windowSec)
        val duplicate = r.idempotencyKey in lastSeen
        lastSeen[r.idempotencyKey] = r.timestampSec
        inWindow.addLast(r)
        return duplicate
    }

    private fun evictOlderThan(cutoff: Long) {
        while (inWindow.isNotEmpty() && inWindow.first().timestampSec <= cutoff) {
            val old = inWindow.removeFirst()
            // Only remove the key if no newer request for it has arrived since.
            if (lastSeen[old.idempotencyKey] == old.timestampSec) lastSeen.remove(old.idempotencyKey)
        }
    }
}
```

Each request is added to the deque once and removed once, so the work per request is **amortized O(1)** — the same argument as [dynamic array growth](../../02-data-structures/02-dynamic-arrays/README.md#7-time-complexity). Memory is now proportional to the requests in the last 10 minutes, not to all time.

---

## 7. Time and Space Complexity in the Round

Interviewers expect you to state complexity **without being asked**, and to explain **why**, not just name a class. The full theory is in [Big O](../../01-computer-science-foundations/04-big-o/README.md#7-time-complexity) and [Space Complexity](../../01-computer-science-foundations/05-space-complexity/README.md).

### How to State It

A complete answer names the variables, the bound, the case and the reason:

> "O(n) average time, because each of the n requests does one HashMap lookup and one insert, both O(1) on average. O(u) extra space for u distinct keys. The worst case is O(n²) only if every key collides into one bucket, which a decent hash function makes very unlikely."

### Use the Constraints

Problem statements on many practice sites — and many interviewers — give an input limit. That limit hints at the complexity that will run in time.

<!-- diagram: diagrams/08-constraints-to-target.mmd -->
```mermaid
flowchart TB
    N{"Largest n in<br/>the constraints"}
    N -->|"about 10"| F["O(n!) or O(2ⁿ) ok<br/>try every ordering"]
    N -->|"about 20"| E["O(2ⁿ) ok<br/>try every subset"]
    N -->|"a few thousand"| Q["O(n²) ok<br/>compare pairs"]
    F ~~~ L
    E ~~~ S
    Q ~~~ C
    N -->|"10⁵ – 10⁶"| L["O(n log n) or O(n)<br/>sort, hash, window"]
    N -->|"10⁹ or more"| S["O(log n) or O(1)<br/>binary search, math"]
    N -->|"a stream"| C["O(1) per item<br/>bounded memory"]
```

| Largest n | Target complexity | Why |
| --------: | ----------------- | --- |
| ~10 | O(n!) | 10! ≈ 3.6 million orderings |
| ~20 | O(2ⁿ) | 2²⁰ ≈ 1 million subsets |
| ~500 | O(n³) | ~10⁸ steps |
| ~5,000 | O(n²) | ~2.5 × 10⁷ steps |
| 10⁵ – 10⁶ | O(n log n) or O(n) | ~10⁷ steps or fewer |
| 10⁹ and up | O(log n) or O(1) | You can't even read every value |

> **Simplified model:** These are rules of thumb that assume roughly 10⁷–10⁸ simple steps run in about a second (very approximate). They're for choosing a direction, not for exact timing.

### Space Counts Too

On mobile, memory is often the tighter constraint. Mention it: "This uses O(n) extra memory; if the list were a million items on a low-end phone, I'd consider sorting in place instead." That one sentence shows you think like a mobile engineer, not just a puzzle solver.

---

## 8. Common Mistakes

<!-- diagram: diagrams/09-mistakes.mmd -->
```mermaid
flowchart TB
    C["Clarify"] -->|"skipped"| M1["Solves the wrong problem"]
    O["Optimize"] -->|"rushed"| M2["Codes an idea that<br/>does not work"]
    K["Code"] -->|"silent"| M3["Interviewer cannot<br/>give hints or credit"]
    T["Test"] -->|"skipped"| M4["Bugs the interviewer<br/>finds instead of you"]
    C --> O --> K --> T
```

| Mistake | Why it hurts | What to do instead |
| ------- | ------------ | ------------------ |
| Coding in the first minute | You solve a different problem than the one asked | Spend 3–5 minutes clarifying and writing examples |
| Silent coding | The interviewer can't give hints or record your reasoning | Narrate decisions, not keystrokes |
| Jumping straight to "optimal" | You may code an idea that doesn't work and have nothing | State the brute force first; it's a safe fallback |
| Not testing | The interviewer finds your bugs, and scores you down for it | Trace one example line by line before saying "done" |
| Ignoring edge cases | Empty input, one element, duplicates, overflow | List them in step 2; check them in step 6 |
| Fighting the hint | Signals poor collaboration | Say "good point", apply it, explain why it helps |
| `!!`, unchecked casts, floats for money | Signals production habits you'll bring to the codebase | Handle null explicitly; use integer minor units for money |
| Freezing when stuck | Silence wastes time | Say what you've tried, solve a smaller case, ask a targeted question |

> **Note:** Memorizing a solution and reciting it is easy for interviewers to spot: the candidate can't explain why it works or adapt it to a follow-up. If you've seen a problem before, saying so is usually respected — interviewers can switch problems or go straight to harder follow-ups.

---

## 9. Scoring Rubric

Interviewers commonly write feedback against a few **dimensions** and then give an overall recommendation. The exact form varies by company, but these four appear almost everywhere.

<!-- diagram: diagrams/10-rubric.mmd -->
```mermaid
flowchart TB
    S["Interviewer's written feedback"]
    S --> P["Problem solving<br/>approach, optimization"]
    S --> K["Coding<br/>correct, clean, idiomatic"]
    P ~~~ V
    K ~~~ C
    S --> V["Verification<br/>tests, finds own bugs"]
    S --> C["Communication<br/>explains, takes hints"]
    V --> D["Overall: strong hire · hire ·<br/>no hire · strong no hire"]
    C --> D
```

| Dimension | Strong signal | Weak signal |
| --------- | ------------- | ----------- |
| **Problem solving** | Clarifies, finds the brute force, spots the waste, reaches a good solution with few hints | Needs the approach handed over; can't explain why it works |
| **Coding** | Correct, readable, idiomatic; good names; handles null and edge cases | Off-by-one errors, tangled logic, pseudo-APIs, `!!` everywhere |
| **Verification** | Traces examples unprompted; finds and fixes own bugs | Declares "done" without testing; bugs found by the interviewer |
| **Communication** | Explains trade-offs; adapts to hints; easy to follow | Silent, defensive or impossible to follow |

How seniority changes the bar:

| Level | Expectation |
| ----- | ----------- |
| Junior / new graduate | A correct solution with some hints; clear reasoning |
| Mid-level | An efficient solution with few hints; clean code; proactive testing |
| Senior | All of the above, plus production concerns: concurrency, memory, API shape, failure modes |
| Staff | Often fewer pure coding rounds; when present, expected to be fast and to drive the discussion toward design and trade-offs |

---

## Part II — Platform Examples

Mobile interviews often let you choose your language. Use the one you write every day, and use its standard library well — that's part of the "coding" score.

---

## 10. Kotlin Example

**Problem:** EduVerse logs the topic of every question students ask the AI tutor. Return the k most frequent topics.

```kotlin
import java.util.PriorityQueue

/** Returns the [k] most frequent topics, most frequent first. O(n + u log k) for u distinct topics. */
fun topKTopics(questions: List<String>, k: Int): List<String> {
    require(k >= 0) { "k must be non-negative" }
    val counts = HashMap<String, Int>()
    for (topic in questions) counts[topic] = counts.getOrDefault(topic, 0) + 1

    // Min-heap by count: the weakest of the current top k sits on top, ready to be evicted.
    val heap = PriorityQueue<Map.Entry<String, Int>>(compareBy { it.value })
    for (entry in counts.entries) {
        heap.add(entry)
        if (heap.size > k) heap.poll()
    }
    return heap.sortedByDescending { it.value }.map { it.key }
}
```

What happens internally:

* Counting is one pass: n HashMap updates, O(1) average each.
* The heap never holds more than k + 1 entries, so each `add` / `poll` is O(log k). Over u distinct topics, that's O(u log k).
* Sorting the final k entries is O(k log k), which is small.
* Saying "I'd sort all u topics in O(u log u) if k were close to u" shows you know when the heap stops paying off.

Kotlin tools worth knowing cold for interviews:

| Need | Kotlin |
| ---- | ------ |
| Queue / deque | `ArrayDeque` (`addLast`, `removeFirst`) |
| Heap | `java.util.PriorityQueue` with `compareBy { … }` |
| Sorted map | `java.util.TreeMap` (`floorKey`, `ceilingKey`) |
| Counting | `groupingBy { it }.eachCount()` |
| Build a list | `buildList { … }` |
| Fail fast on bad input | `require(…)`, `check(…)` |

---

## 11. Dart Example

The same problem in Dart. `dart:core` has no priority queue (one exists in `package:collection`), so in an interview without packages, sorting the distinct topics is a reasonable choice — if you say why.

```dart
/// Returns the [k] most frequent topics, most frequent first.
/// O(n + u log u) for n questions and u distinct topics.
List<String> topKTopics(List<String> questions, int k) {
  final counts = <String, int>{};
  for (final topic in questions) {
    counts.update(topic, (c) => c + 1, ifAbsent: () => 1);
  }
  final entries = counts.entries.toList()
    ..sort((a, b) {
      final byCount = b.value.compareTo(a.value);
      return byCount != 0 ? byCount : a.key.compareTo(b.key); // stable tie-break
    });
  return [for (final e in entries.take(k)) e.key];
}
```

What happens internally:

* `counts.update(..., ifAbsent: ...)` does one hash lookup per question.
* `entries.toList()` copies u entries; `sort` is O(u log u).
* The tie-break by name makes the output deterministic — a detail interviewers notice, because flaky ordering breaks tests.

Dart collection tools for interviews: `ListQueue` (`dart:collection`) for a queue, `SplayTreeMap` for a sorted map, `Set` for membership, and records such as `(int, String)` for small tuples (Dart 3).

---

## 12. Android Example

Practical Android rounds often ask you to **build a small feature end to end** — for example, "a search box over the student list that queries a repository as the user types". The interviewer watches for lifecycle and threading correctness, not just output.

```kotlin
@OptIn(FlowPreview::class, ExperimentalCoroutinesApi::class)
class StudentSearchViewModel(private val repo: StudentRepository) : ViewModel() {

    private val query = MutableStateFlow("")

    /** Search results, debounced and cancelled when a newer query arrives. */
    val results: StateFlow<List<Student>> = query
        .debounce(300)
        .map { it.trim() }
        .distinctUntilChanged()
        .mapLatest { q -> if (q.length < 2) emptyList() else repo.search(q) }
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), emptyList())

    fun onQueryChanged(text: String) {
        query.value = text
    }
}
```

What happens internally:

* `debounce(300)` waits until typing pauses for 300 ms, so "algebra" triggers one search, not seven.
* `mapLatest` cancels the in-flight `repo.search` coroutine when a newer query arrives, so stale results can never overwrite fresh ones.
* `stateIn(viewModelScope, …)` ties the work to the ViewModel: it survives rotation and is cancelled when the screen is finished.
* `WhileSubscribed(5_000)` stops the upstream flow five seconds after the UI stops collecting (for example, the app goes to the background), which saves work but survives a quick rotation.

Points that earn credit in the round: why `StateFlow` instead of `LiveData` (or either, with a reason), why the repository's `search` should be a `suspend` function that moves to `Dispatchers.IO` itself, and how you'd test it with a fake repository and `runTest`.

---

## 13. Flutter Example

The same practical problem in Flutter, using `ChangeNotifier`:

```dart
import 'dart:async';
import 'package:flutter/foundation.dart';

class Student {
  const Student(this.id, this.name);
  final String id;
  final String name;
}

abstract interface class StudentRepository {
  Future<List<Student>> search(String query);
}

class StudentSearch extends ChangeNotifier {
  StudentSearch(this._repo);

  final StudentRepository _repo;
  Timer? _debounce;
  int _latestRequest = 0;
  List<Student> results = const [];

  void onQueryChanged(String text) {
    _debounce?.cancel();
    _debounce = Timer(const Duration(milliseconds: 300), () => _run(text.trim()));
  }

  Future<void> _run(String query) async {
    final request = ++_latestRequest;
    final found = query.length < 2 ? const <Student>[] : await _repo.search(query);
    if (request != _latestRequest) return; // a newer query (or dispose) superseded this one
    results = found;
    notifyListeners();
  }

  @override
  void dispose() {
    _debounce?.cancel();
    _latestRequest++; // invalidate any search still in flight
    super.dispose();
  }
}
```

What happens internally:

* Each keystroke cancels the previous `Timer`, so only a pause of 300 ms starts a search.
* Dart `Future`s can't be cancelled, so the code uses a **request counter**: a result is applied only if no newer request started while it was in flight.
* `dispose` cancels the timer and bumps the counter, so a late result never calls `notifyListeners()` on a disposed notifier — which would throw.

That last bullet is exactly the kind of lifecycle detail practical Flutter rounds probe.

---

## 14. iOS Example

**Problem:** "Implement an LRU cache for decoded avatar images, with O(1) get and put." This is one of the most common mobile coding questions, because it's a real component every image-heavy app needs.

An **LRU (least recently used) cache** keeps at most `capacity` items and, when full, evicts the item that was used longest ago.

<!-- diagram: diagrams/11-lru-structure.mmd -->
```mermaid
flowchart TB
    M["Dictionary · key → node<br/>O(1) find"]
    M --> N2
    subgraph L["Doubly linked list · most recent first"]
        direction LR
        H["head"] --> N1["avatar-7"] --> N2["avatar-3"] --> N3["avatar-9"] --> Tl["tail"]
    end
    L -.- E["get: move node to front<br/>put when full: drop the node before tail"]
```

```swift
/// A fixed-capacity least-recently-used cache. Not thread-safe; confine it to one actor or queue.
final class LRUCache<Key: Hashable, Value> {
    private final class Node {
        let key: Key
        var value: Value
        weak var prev: Node?   // weak: next already owns the chain, so no retain cycle
        var next: Node?
        init(key: Key, value: Value) {
            self.key = key
            self.value = value
        }
    }

    private let capacity: Int
    private var nodes: [Key: Node] = [:]
    private var head: Node?        // most recently used
    private weak var tail: Node?   // least recently used

    init(capacity: Int) {
        precondition(capacity > 0, "capacity must be positive")
        self.capacity = capacity
    }

    func value(forKey key: Key) -> Value? {
        guard let node = nodes[key] else { return nil }
        moveToFront(node)
        return node.value
    }

    func setValue(_ value: Value, forKey key: Key) {
        if let node = nodes[key] {
            node.value = value
            moveToFront(node)
            return
        }
        if nodes.count == capacity, let lru = tail {
            unlink(lru)
            nodes[lru.key] = nil
        }
        let node = Node(key: key, value: value)
        nodes[key] = node
        insertAtFront(node)
    }

    private func moveToFront(_ node: Node) {
        guard node !== head else { return }
        unlink(node)
        insertAtFront(node)
    }

    private func insertAtFront(_ node: Node) {
        node.next = head
        head?.prev = node
        head = node
        if tail == nil { tail = node }
    }

    private func unlink(_ node: Node) {
        let before = node.prev
        let after = node.next
        before?.next = after
        after?.prev = before
        if node === head { head = after }
        if node === tail { tail = before }
        node.prev = nil
        node.next = nil
    }
}
```

What happens internally:

* The dictionary finds a node in O(1) average; the doubly linked list moves or removes it in O(1) by rewiring two pointers.
* `Node` is a **class** (a reference type), because the dictionary and the list must point at the same object. A `struct` would be copied.
* Under **ARC** (automatic reference counting), if both `prev` and `next` were strong, every pair of neighbours would keep each other alive, and the nodes would leak when the cache is released. Making `prev` `weak` breaks the cycle — see [References](../../01-computer-science-foundations/06-references/README.md).

Follow-ups to expect: "Make it thread-safe" (wrap it in an `actor`, or guard it with a lock — see [Concurrency Basics](../../01-computer-science-foundations/07-concurrency-basics/README.md)); "Why not `NSCache`?" (`NSCache` evicts automatically under memory pressure but doesn't promise LRU order); "Limit by bytes, not count" (track a running cost and evict until under budget).

---

## 15. React Native Example

A practical React Native round might ask for a debounced search hook in TypeScript.

```ts
import { useEffect, useState } from 'react';

type Student = { id: string; name: string };

export function useDebouncedValue<T>(value: T, delayMs = 300): T {
  const [debounced, setDebounced] = useState(value);
  useEffect(() => {
    const timer = setTimeout(() => setDebounced(value), delayMs);
    return () => clearTimeout(timer); // cleanup: a newer value cancels the pending update
  }, [value, delayMs]);
  return debounced;
}

export function useStudentSearch(
  query: string,
  search: (q: string, signal: AbortSignal) => Promise<Student[]>,
): Student[] {
  const debounced = useDebouncedValue(query.trim());
  const [results, setResults] = useState<Student[]>([]);

  useEffect(() => {
    if (debounced.length < 2) {
      setResults([]);
      return;
    }
    const controller = new AbortController();
    search(debounced, controller.signal)
      .then(setResults)
      .catch((e: unknown) => {
        if (!(e instanceof Error && e.name === 'AbortError')) console.warn(e);
      });
    return () => controller.abort(); // cleanup: cancel the request on a new query or unmount
  }, [debounced, search]);

  return results;
}
```

What happens internally:

* Each render with a new `value` schedules a timer; the effect's cleanup clears the previous timer, so only a pause produces an update.
* The search effect's cleanup calls `controller.abort()`, which cancels a `fetch` in flight. A late response can't overwrite newer results or update an unmounted component.
* `search` is in the dependency list, so the caller should pass a stable function (defined outside the component or wrapped in `useCallback`), or the effect reruns every render.
* The results array lives on the **JS heap** managed by Hermes's garbage collector; the native list views that `FlatList` renders live on the **native heap**. Keeping result arrays small and rendering with `FlatList` keeps both in check.

---

## 16. FinTech Example

**Problem:** "Split a bill of ₹100 between 3 friends."

The trap is `100.0 / 3 = 33.333…`. Floating-point numbers can't represent most decimal fractions exactly, so money must be stored as **integer minor units** (paise, cents) — a point every payments interviewer checks.

<!-- diagram: diagrams/12-split-paise.mmd -->
```mermaid
flowchart TB
    T["Total ₹100.00 = 10,000 paise<br/>split 3 ways"]
    T --> D["10,000 ÷ 3 = 3,333 each<br/>remainder 1 paisa"]
    D --> R["Give the remainder one paisa<br/>at a time to the first payers"]
    R --> O["3,334 + 3,333 + 3,333 = 10,000<br/>exact · no floats"]
```

```kotlin
/**
 * Splits [totalPaise] across [shares] people. Parts differ by at most one paisa
 * and always add up to exactly [totalPaise].
 */
fun splitEvenly(totalPaise: Long, shares: Int): List<Long> {
    require(totalPaise >= 0) { "total must be non-negative" }
    require(shares > 0) { "shares must be positive" }
    val base = totalPaise / shares
    val remainder = (totalPaise % shares).toInt()
    return List(shares) { i -> if (i < remainder) base + 1 else base }
}

// splitEvenly(10_000, 3) == [3334, 3333, 3333]
```

What happens internally: integer division gives the base share; the remainder (always less than `shares`) is handed out one paisa at a time. The invariant **sum of parts == total** holds for every input — say that invariant out loud, because it's what the interviewer is listening for.

Common PayFlow-style coding questions and their core idea:

| Question | Core idea |
| -------- | --------- |
| Detect duplicate requests | HashMap of idempotency key → last seen ([§6](#6-worked-example)) |
| Velocity check: "more than 5 payments in 10 minutes?" | Sliding window over a timestamp deque |
| Card number validation | Luhn checksum, one pass over the digits |
| Weighted split (60/40) | Integer shares plus largest-remainder distribution |
| Reconcile payments with settlements | HashMap by transaction ID, O(n + m) |

---

## 17. EdTech Example

**Problem:** "Given a student's classes as start and end times, report the classes that clash with an earlier one."

```dart
class ClassSlot {
  const ClassSlot(this.name, this.startMin, this.endMin);
  final String name;
  final int startMin; // minutes since midnight
  final int endMin; // exclusive: a class ending at 600 doesn't clash with one starting at 600
}

/// Returns (earlier, later) pairs where `later` starts before some earlier class ends.
/// O(n log n) for the sort, then one O(n) pass.
List<(ClassSlot, ClassSlot)> findClashes(List<ClassSlot> slots) {
  if (slots.isEmpty) return const [];
  final sorted = [...slots]..sort((a, b) => a.startMin.compareTo(b.startMin));
  final clashes = <(ClassSlot, ClassSlot)>[];
  var latestEnding = sorted.first;
  for (final slot in sorted.skip(1)) {
    if (slot.startMin < latestEnding.endMin) clashes.add((latestEnding, slot));
    if (slot.endMin > latestEnding.endMin) latestEnding = slot;
  }
  return clashes;
}
```

<!-- diagram: diagrams/13-clash-detection.mmd -->
```mermaid
flowchart TB
    In["Classes, unsorted<br/>Math 10–11 · Art 9–10 · Bio 10:30–12"]
    In --> S["Sort by start · O(n log n)<br/>Art 9–10 · Math 10–11 · Bio 10:30–12"]
    S --> C1["Math starts 10 · latest end so far 10<br/>no clash · latest end becomes 11"]
    C1 --> C2["Bio starts 10:30 · latest end 11<br/>clash with Math"]
```

What happens internally: after sorting, any class that overlaps an earlier class must start before the **latest end time seen so far**, so one pass with one variable finds every clashing class. `[...slots]` copies the input so the caller's list isn't reordered — a side effect worth mentioning.

The clarifying question that matters here: *"Do you want every clashing class, or every clashing pair?"* This code reports each clashing class once, paired with the earlier class that ends latest. Three mutually overlapping classes produce two pairs, not three. Listing every pair needs a different approach, and in the worst case (everything overlaps) the output alone is O(n²).

---

## 18. AI Example

### AI Assistants and the Interview Itself

AI coding assistants have changed how engineers work, and companies have responded differently: some ban them in interviews, some allow them openly, and some design rounds around reviewing or extending AI-generated code. Rules vary by company and change quickly.

* **Ask before the round** whether AI tools are allowed. Never use one secretly; it's usually treated as misconduct.
* **When allowed**, the skills being measured shift toward specifying the problem precisely, reviewing generated code critically, spotting subtle bugs and testing — the same verification skills in [§9](#9-scoring-rubric).

### AI-Flavoured Coding Questions

AI features bring their own interview problems. A common one: *"The EduVerse AI tutor calls a model API that allows bursts but limits sustained rate. Write a client-side rate limiter."*

```kotlin
/**
 * Token bucket: allows bursts up to [capacity] requests, refilling [refillPerSec] tokens per second.
 * [nowNanos] is injectable so tests can control time.
 */
class TokenBucket(
    private val capacity: Double,
    private val refillPerSec: Double,
    private val nowNanos: () -> Long = System::nanoTime,
) {
    private var tokens = capacity
    private var lastRefill = nowNanos()

    @Synchronized
    fun tryAcquire(cost: Double = 1.0): Boolean {
        val now = nowNanos()
        tokens = minOf(capacity, tokens + (now - lastRefill) / 1e9 * refillPerSec)
        lastRefill = now
        if (tokens < cost) return false
        tokens -= cost
        return true
    }
}
```

What happens internally: instead of a background timer, the bucket **refills lazily** — each call adds the tokens earned since the last call, capped at capacity. That makes every call O(1) with O(1) memory. `@Synchronized` makes the read-modify-write atomic when several coroutines on different threads call it. `System.nanoTime` is used because it's monotonic; wall-clock time can jump backwards when the user changes the clock. Injecting the clock is the detail that makes the class testable — interviewers love it.

Other AI-flavoured problems: top-k most similar embeddings (heap of size k, O(N log k)), trimming a chat history to fit a token budget (sliding window from the newest message backwards), and streaming-response parsing (a state machine over chunks).

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual interview process or internal implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing a coding round for a large Android platform team, you would pick problems with several follow-ups of rising difficulty, so one question can separate mid-level from senior candidates. |
| **Stripe** | If designing a coding round for a payments API team, you might prefer a practical problem in a small realistic codebase — parsing, validating and handling errors — over abstract puzzles, because that is the daily work. |
| **Razorpay** | If designing a round for a checkout SDK team, you would weight correctness heavily: integer money, idempotency and edge cases, with a rubric that rewards candidates who test unprompted. |
| **PhonePe** | If designing a round for a high-scale UPI app team, you would include a follow-up on memory and threading, such as making a cache bounded and thread-safe. |
| **Physics Wallah** | If designing a round for a video-learning app, you might use a problem about merging watched-time intervals, because it mirrors real progress-tracking code. |
| **Teachmint** | If designing a round for a school-management app, you might ask for timetable clash detection and score how well the candidate clarifies "pairs or classes?" before coding. |

---

## 20. Architecture Insight

Treat interview preparation like an engineering project: a goal, a feedback loop and metrics.

<!-- diagram: diagrams/14-practice-loop.mmd -->
```mermaid
flowchart TB
    P["Pick a pattern<br/>for example sliding window"]
    P --> S["Solve 3–5 problems aloud<br/>45-minute timer"]
    S --> R["Review: where did<br/>you get stuck?"]
    R --> W["Write the insight in<br/>your pattern notes"]
    W --> M["Mock interview with<br/>a peer weekly"]
    M -->|"weak spot found"| P
```

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Breadth vs depth | Hundreds of problems, shallow understanding | Fewer problems per pattern, explained aloud until you can teach them |
| Speed vs correctness | Fast first draft, more time for follow-ups | Slower, careful code with fewer bugs to fix |
| Brute force vs optimal | A working fallback early | Higher ceiling, higher risk |
| Your daily language vs the "interview" language | Fluent, idiomatic, fewer syntax slips | Maybe shorter syntax, but more slips under stress |

How experienced engineers prepare:

* **Practise aloud with a timer.** The skill being tested is solving *while explaining*, which silent practice doesn't train.
* **Organize by pattern, not by problem.** After each problem, write one line: "the signal was X, the technique was Y."
* **Rehearse the mobile practical.** Build a debounced search, a paginated list and an LRU cache from scratch in your main stack until you can do each in 30 minutes.
* **Do mock interviews.** A peer playing the interviewer catches habits you can't see: long silences, skipping tests, ignoring hints.
* **Review your feedback.** If you're rejected, ask the recruiter for feedback; some companies share it.

Experienced interviewers ask themselves:

> "If I joined this person's team tomorrow, would I trust the code they just wrote — and the way they checked it?"

---

## 21. Design Decision Lab

**Scenario:** You're 30 minutes into a 45-minute round. Your brute-force O(n²) solution works and you've traced one example. You have a half-formed idea for an O(n) solution using a HashMap, but you haven't worked through all the details.

**Should you:**

* **Option A** — Test and polish the brute force, then describe the optimization in words?
* **Option B** — Explain the optimization, then rewrite the code to implement it?

<!-- diagram: diagrams/15-time-left-decision.mmd -->
```mermaid
flowchart TB
    Q["15 min left · brute force works ·<br/>optimal idea half-formed"]
    Q --> K{"Can you explain the optimal<br/>idea clearly in one minute?"}
    K -->|"no"| A["Option A · test and polish<br/>the brute force, describe<br/>the optimization in words"]
    K -->|"yes, and it is small"| B["Option B · say the plan,<br/>then rewrite only the<br/>part that changes"]
    A --> AR["Working code plus a clear<br/>verbal path to better"]
    B --> BR["Optimal code, if it<br/>lands before time runs out"]
```

**Discussion:** If you can't yet explain the optimal idea clearly in a minute, a rewrite will probably run out of time half-finished — leaving you with neither working code nor a clear explanation. Option A banks a correct, tested solution and still earns problem-solving credit by describing the better approach and its complexity precisely.

If the optimization is clear and the change is small — replacing an inner loop with a map lookup — Option B is better: say the plan in one or two sentences, get the interviewer's nod, and change only the lines that differ. Don't delete the brute force until the new version works.

Either way, **say the decision out loud**: "I have 15 minutes. I'm confident about the HashMap version and it changes only the inner loop, so I'll switch." Interviewers score how you manage the time, not just what you finish. The real lesson: **a tested simple solution plus a clear path to a better one beats an untested clever one.**

---

## Further Study

| Resource | Description |
| -------- | ----------- |
| [Interview Questions](./interview.md) | 18 questions with model answers |
| [Homework](./homework.md) | 5 exercises with solutions |
| [Revision Sheet](./revision.md) | One-page concept summary |
| [Cheat Sheet](./cheatsheet.md) | Quick-reference tables |
| [Big O](../../01-computer-science-foundations/04-big-o/README.md) | The complexity analysis every round expects |
| [Arrays](../../02-data-structures/01-arrays/README.md) | Two pointers, prefix sums and binary search foundations |

---

## Chapter Summary

* A coding round measures problem solving, coding, verification and communication — and the interviewer can only credit what you say out loud.
* Mobile engineers meet four main formats: algorithms, practical mobile, take-home and debugging rounds.
* Follow a framework on every problem: clarify, examples, brute force, optimize, code, test, analyze.
* Problem signals ("sorted", "window", "top k", "dependencies") point to a small set of techniques; input constraints point to a target complexity.
* State time and space complexity with the reason, and mention memory, because on mobile it's often the tighter limit.
* Most failed rounds are lost to process mistakes — coding too early, staying silent, skipping tests — rather than missing knowledge.
* Classic mobile problems — LRU cache, debounced search, money splitting, interval clashes, rate limiting — reward platform knowledge: ARC, coroutine cancellation, effect cleanup and integer money.

**Next chapters:** [Mobile Platform Interviews](../mobile-platform/README.md) · [System Design Interviews](../system-design/README.md) · [Big O](../../01-computer-science-foundations/04-big-o/README.md)
