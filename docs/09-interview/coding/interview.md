# Coding Interviews — Interview Questions

## Beginner

1. What should you do in the first five minutes of a coding interview?
2. Why should you describe a brute-force solution before an optimal one?
3. How do you choose test cases for your own code during the round?
4. Why should you state both time and space complexity?
5. Why should money never be stored in a floating-point variable in a coding answer?

## Intermediate

1. How do you recognize that a problem needs a sliding window?
2. Design an LRU cache with O(1) get and put. What data structures do you use and why?
3. The problem says n can be up to 10⁵. What complexity should you aim for, and why?
4. Your code fails the example you traced. How do you debug it live?
5. What should you do if you've seen the interview problem before?

## Senior

1. How does a practical mobile coding round differ from an algorithms round, and how do you show seniority in it?
2. The interviewer asks you to make your LRU cache thread-safe. What are your options on Android and iOS?
3. Implement debounced search on mobile. What lifecycle and cancellation issues must the code handle?
4. As an interviewer, how do you assess code quality in a 45-minute round?
5. How do you approach a take-home assignment for a senior mobile role?

## Staff Engineer

1. How would you design the coding portion of an interview loop for a mobile platform team?
2. Interviewers on your team disagree wildly on the same candidates. How do you reduce that noise?
3. Should candidates be allowed to use AI coding assistants in coding rounds? How would you decide and design for it?

---

# Model Interview Answers

## Beginner

### Q1. What should you do in the first five minutes of a coding interview?

**Answer**

Restate the problem in your own words and ask clarifying questions: how large the input can be, whether it's sorted, whether it can be empty or contain duplicates, and what exactly to return. Then write one normal example and one edge case with their expected outputs. This prevents the most expensive mistake — solving a different problem from the one asked — and shows the interviewer how you approach ambiguity.

---

### Q2. Why should you describe a brute-force solution before an optimal one?

**Answer**

The brute force proves you understand the problem and gives you a correct fallback if the optimal idea doesn't work out. It also makes optimization easier: you look at the brute force and ask which work it repeats. Interviewers give credit for that progression, and stating the brute-force cost (for example O(n²)) sets up a clear comparison with the improved version.

---

### Q3. How do you choose test cases for your own code during the round?

**Answer**

Start with the normal example you wrote during clarification and trace it through the code line by line, saying the variable values aloud. Then check edge cases: empty input, one element, all elements equal, duplicates, and values at the exact boundary of a condition (such as a timestamp exactly at the window limit). Finally consider large or extreme values that might overflow an `Int`.

---

### Q4. Why should you state both time and space complexity?

**Answer**

Time tells the interviewer how the solution scales with input size; space tells them how much extra memory it needs. Many optimizations trade one for the other, such as using a HashSet (O(n) memory) to turn an O(n²) scan into O(n). On mobile, memory is often the tighter limit, so mentioning space shows you think about the real device, not just the algorithm. See [Space Complexity](../../01-computer-science-foundations/05-space-complexity/README.md).

---

### Q5. Why should money never be stored in a floating-point variable in a coding answer?

**Answer**

Floating-point numbers store binary fractions, so most decimal amounts like 0.10 can't be represented exactly, and small errors build up when you add or split them. A payment system must be exact to the smallest unit. Store amounts as integers in minor units (paise or cents) in a `Long`, and handle rounding explicitly — for example, when splitting ₹100 three ways, give the leftover paisa to one person so the parts still add up to the total.

---

## Intermediate

### Q1. How do you recognize that a problem needs a sliding window?

**Answer**

Look for words like "contiguous", "subarray", "substring" or a time window ("in the last 10 minutes"), combined with a goal like "longest", "shortest" or "count". The brute force checks every start and end — O(n²) or worse — while a window keeps a running state (a sum, a count map or a deque) and moves two pointers forward, each at most n times, for O(n) total. The PayFlow velocity check — more than five payments in ten minutes — is a sliding window over a timestamp deque.

---

### Q2. Design an LRU cache with O(1) get and put. What data structures do you use and why?

**Answer**

Combine a hash map from key to node with a doubly linked list ordered by recency. The map finds any node in O(1) average. The doubly linked list moves a node to the front, or removes the least recently used node from the back, in O(1) by rewiring pointers — a singly linked list can't remove a node in O(1) without knowing its predecessor. On `get`, move the node to the front; on `put` when full, evict the tail. In Swift, make `prev` weak to avoid retain cycles under ARC; in Kotlin, `LinkedHashMap(capacity, 0.75f, true)` with `removeEldestEntry` gives the same behaviour, but interviewers usually want you to build it.

---

### Q3. The problem says n can be up to 10⁵. What complexity should you aim for, and why?

**Answer**

Aim for O(n log n) or better. At n = 10⁵, O(n²) is about 10¹⁰ steps — far too slow for typical time limits, which allow very roughly 10⁷–10⁸ simple steps per second. O(n log n) is about 1.7 million steps and O(n) is 100,000, both comfortable. So the constraint suggests sorting, hashing, a heap or a sliding window, not nested loops. These are rules of thumb for picking a direction, not exact timings.

---

### Q4. Your code fails the example you traced. How do you debug it live?

**Answer**

Stay calm and keep talking. Re-trace the failing example slowly, writing down variable values after each line, and find the first line where the actual value differs from what you expected. Common culprits are off-by-one loop bounds, updating state in the wrong order, and wrong comparison operators (`<` vs `<=`). Fix the specific line, explain why it was wrong, and re-run the trace — then check whether the same bug affects any edge cases. Finding your own bug is a positive signal.

---

### Q5. What should you do if you've seen the interview problem before?

**Answer**

Tell the interviewer briefly — "I've seen a similar problem before." Most interviewers appreciate the honesty and either switch problems or move faster to harder follow-ups. Pretending to discover a memorized solution usually backfires, because you'll struggle to explain why it works or to adapt it when the follow-up changes a constraint. Whatever happens, still walk through the reasoning rather than reciting code.

---

## Senior

### Q1. How does a practical mobile coding round differ from an algorithms round, and how do you show seniority in it?

**Answer**

A practical round asks you to build something real — a search screen, a paginated list, an image loader — often in a real IDE. It measures platform fluency: lifecycle, threading, state management and testing, rather than algorithm choice. Seniority shows in what you handle without being asked: cancelling stale requests (`mapLatest`, `AbortController`), surviving configuration changes (`ViewModel`, `stateIn`), keeping work off the main thread, handling errors and empty states, and structuring code so it can be tested with a fake repository. Explain trade-offs as you go, and mention what you'd add with more time: instrumentation, accessibility and offline caching.

---

### Q2. The interviewer asks you to make your LRU cache thread-safe. What are your options on Android and iOS?

**Answer**

The simplest correct option is a single lock around every operation, because even `get` mutates the recency list. On Android, that's `synchronized` or a `ReentrantLock`; on iOS, an `NSLock` or `OSAllocatedUnfairLock`, or an `actor`, which serializes access and makes callers `await`. A read-write lock doesn't help much here, since reads also write. Alternatives: confine the cache to one thread or dispatcher so no lock is needed, or shard it into several smaller caches by key hash to reduce contention. Measure contention with Android Studio Profiler's CPU view or Instruments before reaching for anything more complex. See [Concurrency Basics](../../01-computer-science-foundations/07-concurrency-basics/README.md).

---

### Q3. Implement debounced search on mobile. What lifecycle and cancellation issues must the code handle?

**Answer**

Debounce input so a burst of keystrokes triggers one request. Cancel or ignore stale requests, so a slow response for "alg" can't overwrite results for "algebra": `mapLatest` in Kotlin Flow, `AbortController` in React Native, a request counter in Dart (futures can't be cancelled). Tie the work to the screen's lifecycle: `viewModelScope` on Android, `dispose` on a Flutter `ChangeNotifier`, effect cleanup in React. Never call `notifyListeners` or `setState` after disposal. Also handle the empty query, errors and loading state, and keep filtering of large local lists off the main thread. LeakCanary, Flutter DevTools and React Native DevTools can confirm nothing outlives the screen.

---

### Q4. As an interviewer, how do you assess code quality in a 45-minute round?

**Answer**

Judge it against what's realistic in 45 minutes, not production standards. Look for clear names, small functions, correct handling of null and edge cases, idiomatic use of the standard library, and no pseudo-APIs. Note whether the candidate tests unprompted and finds their own bugs. Write down concrete evidence ("used `!!` on a map lookup that can be null", "extracted an `evictOlderThan` helper") rather than impressions, so the hiring committee can calibrate. Don't penalize syntax slips that an IDE would catch, unless they show a misunderstanding.

---

### Q5. How do you approach a take-home assignment for a senior mobile role?

**Answer**

Treat it like a small production project with a clear scope. Read the brief carefully and ask questions early. Choose a simple, conventional architecture (for example ViewModel + repository + StateFlow, or Riverpod) and apply it consistently. Cover the key logic with unit tests, handle loading, error and empty states, and avoid over-engineering. Write a README explaining how to run it, the decisions you made, the trade-offs and what you'd do with more time. Respect the suggested time box; reviewers usually value a focused, well-explained solution over a sprawling one.

---

## Staff Engineer

### Q1. How would you design the coding portion of an interview loop for a mobile platform team?

**Answer**

Start from the job: list the skills the role needs (data structures for caches and sync, concurrency, platform lifecycle, API design) and map each to one round, so no signal is measured twice and none is missed. A typical design is one algorithms round with mobile-flavoured problems and layered follow-ups, plus one practical round in a real IDE. Write a rubric with observable signals per level, plan hints in advance, and pilot each problem on current team members to calibrate timing. Track outcomes — pass rates per problem, interviewer agreement, and later on-the-job performance where you can — and retire problems that leak online or don't discriminate between levels.

---

### Q2. Interviewers on your team disagree wildly on the same candidates. How do you reduce that noise?

**Answer**

Standardize inputs: a shared problem bank with model solutions, planned hints and a rubric that defines what "strong" looks like for each dimension at each level. Require written evidence-based feedback submitted before interviewers see each other's opinions, to avoid anchoring. Train new interviewers by shadowing and reverse-shadowing, and run periodic calibration sessions on recorded or written-up interviews. Measure per-interviewer pass rates and agreement with the final decision, and coach outliers. Structured interviews with consistent questions and rubrics are generally considered more reliable than unstructured ones.

---

### Q3. Should candidates be allowed to use AI coding assistants in coding rounds? How would you decide and design for it?

**Answer**

Decide based on the job: if engineers use AI assistants daily, banning them measures a skill the job no longer needs in isolation, but allowing them without changing the round makes simple problems meaningless. Either way, state the policy clearly to candidates in advance. If allowed, redesign the round around what still differentiates: specifying the problem precisely, critically reviewing generated code, finding planted or subtle bugs, testing and extending an existing codebase. If banned, use an environment you can observe and explain why. Pilot the format, compare signal quality against the old format, and revisit the policy regularly because the tools change fast.
