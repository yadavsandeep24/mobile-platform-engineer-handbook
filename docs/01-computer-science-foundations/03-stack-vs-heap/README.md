# Chapter 3 – Stack vs Heap

> **Volume 1 – Computer Science Foundations**
>
> *"The stack remembers where you are. The heap remembers what you made."*

---

## 1. Introduction

The EduVerse team receives two crash reports on the same day.

The first comes from a course with deeply nested modules — a teacher had built a module inside a module inside a module, hundreds of levels deep. Opening the course crashes with:

```
java.lang.StackOverflowError
    at com.eduverse.course.ModuleRenderer.render(ModuleRenderer.kt:42)
    at com.eduverse.course.ModuleRenderer.render(ModuleRenderer.kt:48)
    at com.eduverse.course.ModuleRenderer.render(ModuleRenderer.kt:48)
    ...
```

The second comes from a student who scrolled through a long video library:

```
java.lang.OutOfMemoryError: Failed to allocate a 41943056 byte allocation
```

Both are "out of memory" crashes. But they come from **two different kinds of memory** with completely different rules:

* The **stack** ran out because a function called itself too many times.
* The **heap** ran out because too many large objects stayed alive.

Every running program uses both. The **stack** tracks *where the program is* — which function is running and what its local variables are. The **heap** holds *what the program has made* — objects whose size or lifetime can't be tied to a single function call.

[Chapter 1](../01-memory-fundamentals/README.md) showed that objects live on the heap and are reached through references. This chapter explains the other half: where those references live, why each thread has its own stack, and how the two memories work together.

<!-- diagram: diagrams/01-two-memories.mmd -->
```mermaid
flowchart TB
    subgraph Stack["Stack — one per thread"]
        direction TB
        F2["frame: validate(card)<br/>locals · return address"]
        F1["frame: checkout()<br/>locals · return address"]
        F0["frame: main()"]
        F2 --- F1 --- F0
    end

    subgraph Heap["Heap — shared by all threads"]
        direction TB
        P["Payment object"]
        C["Card object"]
    end

    F1 -->|"reference"| P
    F2 -->|"reference"| C
    P --> C
```

### Learning Objectives

After completing this chapter, you will be able to:

* Explain what the stack and the heap are, and why programs need both.
* Describe a process's memory layout and why each thread has its own stack.
* Trace what happens to stack frames and heap objects during a sequence of calls.
* Explain why stack allocation is almost free and what heap allocation really costs.
* Diagnose stack overflows and convert deep recursion into iteration.
* Explain how Kotlin, Dart, Swift, and JavaScript decide where values live.
* Apply this to coroutines, closures, per-frame allocations, parsers, and AI runtimes.

---

## 2. Why Were the Stack and the Heap Invented?

### Before the Stack: Fixed Storage per Function

Early programming languages gave every function a **fixed block of memory**, decided when the program was compiled. The first versions of FORTRAN worked this way.

That was simple and fast, but it had a hard limit: a function could not call itself. If it did, the second call would overwrite the first call's variables, because both used the same fixed block. **Recursion was impossible.**

### The Stack: Memory That Follows Function Calls

ALGOL 60 required recursion, and in 1960 Edsger Dijkstra described how to implement it with a **stack**. The idea is simple:

* When a function is called, reserve a fresh block — a **stack frame** — on top of the stack.
* When it returns, discard that block.

Function calls are naturally **last in, first out**: the most recently called function always returns first. A stack has exactly that shape. Every call gets its own copy of its variables, so recursion just works.

### The Heap: Memory That Outlives Function Calls

A stack frame vanishes when its function returns. But programs constantly create data that must **outlive the function that created it**, or whose **size isn't known in advance**:

* An API response parsed in one function and displayed by another.
* A list that grows as the user scrolls.
* A payment object handed to a callback that runs seconds later.

For these, programs need a region where blocks can be allocated and freed **in any order**, independent of function calls. That region is the **heap**. LISP, around 1960, paired heap allocation with automatic **garbage collection**, the approach Kotlin, Dart, and JavaScript use today.

| Need | Memory | Why |
| ---- | ------ | --- |
| Track the current call chain and its locals | **Stack** | Lifetimes follow calls exactly — last in, first out |
| Keep data after a function returns, or data of unknown size | **Heap** | Lifetimes are independent of calls |

> **Clarification:** "Heap" here has nothing to do with the heap *data structure* (a priority queue). It's just a pool of memory. The two share a name by historical accident.

---

## 3. Problem Statement

> **Where should each piece of data live, and for how long?**

### EduVerse

EduVerse renders nested course structures — courses, modules, lessons, sub-lessons — and threaded discussions with replies to replies. Recursive rendering code is natural to write, but its stack use grows with nesting depth, and the depth is controlled by users. Meanwhile, the quiz screen's timer animation runs 60–120 times per second; any objects it creates per frame become heap garbage.

### PayFlow

The PayFlow SDK receives offer and routing configuration as nested JSON from the server. A payment request object is created in one function, handed to a network callback, and must survive until the response arrives. The SDK also runs work on multiple threads, and each thread has its own stack.

### Engineering Challenge

| Application     | Stack concern | Heap concern |
| --------------- | ------------- | ------------ |
| Messaging App   | Recursive rendering of quoted replies | Message and image objects for long chats |
| Video Streaming | Deep callback chains in players | Frame buffers and decoded segments |
| FinTech App     | Parsing deeply nested untrusted JSON | Request objects that outlive their function |
| EdTech App      | Rendering nested modules and threads | Per-frame allocations in animations |
| AI Assistant    | Recursive agent / tool-call chains | Tensors, KV cache, token buffers |

Engineers must decide:

* Is recursion safe here, or can the depth be controlled by an attacker or a user?
* Which objects need to outlive the function that creates them?
* How many threads does this need, given each one carries its own stack?
* Which hot paths should avoid allocating on the heap at all?

---

## 4. Internal Working

### The Process Memory Layout

When an app starts, the OS gives its process a **virtual address space** ([Chapter 1](../01-memory-fundamentals/README.md#virtual-memory)). Inside it, memory is divided into regions:

| Region | Contents | Lifetime |
| ------ | -------- | -------- |
| Code (text) | Compiled machine instructions | Whole process |
| Data / BSS | Global and static variables | Whole process |
| Heap | Objects allocated at runtime | Until freed or garbage-collected |
| Memory-mapped regions | Shared libraries, mapped files, AI model weights | Until unmapped |
| Stacks | One per thread: frames for that thread's calls | While the thread runs |

<!-- diagram: diagrams/02-process-memory-layout.mmd -->
```mermaid
flowchart TB
    Hi["High addresses"]
    S1["Main thread stack<br/>grows downward ↓"]
    S2["Other thread stacks<br/>one per thread"]
    M["Memory-mapped files<br/>libraries · model weights"]
    H["Heap<br/>objects · grows as needed"]
    D["Data / BSS<br/>globals and statics"]
    T["Code (text)<br/>machine instructions"]
    Lo["Low addresses"]

    Hi --- S1 --- S2 --- M --- H --- D --- T --- Lo
```

**Every thread has its own stack.** Threads run independently, so each needs its own record of which function it's in. The **heap is shared** by all threads in the process — which is why objects can be handed from one thread to another, and also why concurrent access to them needs care ([Ch. 07 – Concurrency Basics](../07-concurrency-basics/README.md)).

Stacks are **small and fixed-size**:

| Platform | Typical stack size (approximate) |
| -------- | -------------------------------- |
| Android main thread | ~8 MB |
| Android threads your app creates | ~1 MB by default |
| iOS main thread | 1 MB |
| iOS secondary threads | 512 KB by default |

The heap, by contrast, can grow to hundreds of megabytes, up to the per-app limits from [Chapter 1](../01-memory-fundamentals/README.md#why-memory-is-scarce-on-mobile).

### How the Stack Works

The CPU keeps the address of the top of the current thread's stack in a register called the **stack pointer** (SP). On ARM64 the stack grows **downward**, toward lower addresses.

1. **Call:** the function's frame is reserved by moving SP down by the frame's size — one instruction.
2. **Run:** locals are read and written at fixed offsets from SP or the frame pointer.
3. **Return:** SP moves back up — the whole frame is discarded in one instruction. Nothing is "cleaned up"; the bytes are simply reused by the next call.

<!-- diagram: diagrams/03-call-stack.mmd -->
```mermaid
sequenceDiagram
    participant Main as main()
    participant Checkout as checkout()
    participant Validate as validate()

    Main->>Checkout: call · push frame
    Checkout->>Validate: call · push frame
    Validate-->>Checkout: return · pop frame
    Checkout-->>Main: return · pop frame
    Note over Main,Validate: Stack depth: 1 → 2 → 3 → 2 → 1
```

### Inside a Stack Frame

| Part | Purpose |
| ---- | ------- |
| Return address | Where to continue in the caller after this function returns |
| Saved frame pointer and registers | Restore the caller's state on return |
| Arguments | Parameters that didn't fit in registers (ARM64 passes the first eight in registers) |
| Local variables | Primitive values, and **references** to heap objects |

<!-- diagram: diagrams/04-stack-frame.mmd -->
```mermaid
flowchart TB
    Caller["Caller's frame · higher addresses"]
    RA["Return address<br/>where to continue in the caller"]
    FP["Saved frame pointer<br/>and saved registers"]
    Args["Arguments that didn't<br/>fit in registers"]
    Locals["Local variables<br/>primitives · references"]
    SP["Stack pointer (SP) → top of stack<br/>lower addresses · next call goes here"]

    Caller --- RA --- FP --- Args --- Locals --- SP
```

> **Simplified model:** Optimizing compilers keep many locals in CPU registers and never write them to the frame at all. The frame is where values go when registers run out, or when the function calls another one.

### How the Heap Works

Heap allocation must find a free block of the right size that won't conflict with anything still in use. Each runtime does this differently:

| Runtime | Allocation | Freeing |
| ------- | ---------- | ------- |
| ART (Android) | Each thread gets a private allocation buffer; allocating usually just bumps a pointer | **Concurrent copying garbage collector** reclaims unreachable objects |
| Dart VM (Flutter) | Bump-pointer allocation in a small "new space" | Fast **scavenger** for young objects; mark-sweep for old space |
| Hermes (React Native) | Bump-pointer allocation in a young generation | **Generational GC** |
| Swift (iOS) | `malloc`-style allocator with size classes | **ARC** frees an object as soon as its strong reference count reaches zero |

<!-- diagram: diagrams/08-heap-allocation.mmd -->
```mermaid
flowchart TB
    New["new Payment()"] --> TLAB{"Room left in this thread's<br/>allocation buffer?"}
    TLAB -->|"yes"| Bump["Bump the pointer<br/>a few instructions"]
    TLAB -->|"no"| Refill["Get a new buffer<br/>from the shared heap"]
    Refill --> Bump
    Refill -.->|"heap getting full"| GC["Trigger garbage collection"]
```

### Where Stack and Heap Meet: GC Roots

The stack and heap aren't independent. A garbage collector decides what's alive by starting from **roots** and following references:

* **Stack slots and registers** of every thread — the locals of every function currently running.
* **Static fields** (globals).

Anything reachable from a root stays alive. Everything else is garbage. That's why an object stays alive exactly as long as some running function, static field, or other live object still refers to it.

<!-- diagram: diagrams/09-gc-roots.mmd -->
```mermaid
flowchart TB
    subgraph Roots["GC roots"]
        direction LR
        SR["Stack slots<br/>and registers"]
        St["Static fields"]
    end

    SR --> A["Payment"]
    A --> B["Card"]
    St --> C["Merchant config"]
    D["Old receipt"] --> E["Image buffer"]

    Live["Reachable → kept"]
    Dead["Unreachable → reclaimed"]
    B -.- Live
    E -.- Dead
```

---

## 5. Stack and Heap Representation

### What Goes Where

| Language | Usually on the stack (or in registers) | Usually on the heap |
| -------- | -------------------------------------- | ------------------- |
| Kotlin / JVM / ART | Local primitives (`Int`, `Double`, `Boolean`) and local **references** | Every object: class instances, arrays, strings, lambdas that capture variables, boxed values |
| Dart | References and small integers (Smis are stored directly in the reference) | All other objects, including `double` values in the general case and closures' captured variables |
| Swift | Local `struct` and `enum` values that don't escape | `class` instances, captured variables of escaping closures, `Array` / `String` storage, large or type-erased values |
| JavaScript (Hermes) | Values held by the running function | Objects, arrays, closures, strings |

> **Note:** Optimizing compilers sometimes avoid heap allocation for an object that never escapes its function (HotSpot's escape analysis, ART's load-store elimination). This is an optimization the compiler *may* apply, never a guarantee you can rely on.

### A Frame and the Heap Together

```kotlin
fun loadProfile(): Student {
    val age = 17                       // primitive: lives in the frame (or a register)
    val student = Student(101, "Rahul") // reference in the frame; the object is on the heap
    return student                     // the reference is copied out; the frame disappears
}
```

| Variable | Where it lives | What it holds |
| -------- | -------------- | ------------- |
| `age` | `loadProfile`'s frame or a register | The value `17` itself |
| `student` | `loadProfile`'s frame or a register | A reference, e.g. `0x7A10` |
| The `Student` object | Heap, at `0x7A10` | Object header, `id`, a reference to the `String` |
| `"Rahul"` | Heap (string literals are interned) | The characters |

<!-- diagram: diagrams/05-stack-references-heap.mmd -->
```mermaid
flowchart TB
    subgraph Frame["Frame: loadProfile()"]
        direction TB
        Age["age: Int = 17<br/>value stored directly"]
        Ref["student: reference<br/>→ 0x7A10"]
    end

    subgraph Heap["Heap"]
        direction TB
        Obj["Student @ 0x7A10<br/>header · id · name ref"]
        Str["String 'Rahul'"]
    end

    Ref --> Obj
    Obj --> Str
```

### Value Semantics vs Reference Semantics

Where a value lives determines what happens when you **copy** it:

* Copying a **value** (an `Int`, a Swift `struct`) copies the data. The two copies are independent.
* Copying a **reference** copies only the address. Both variables now point to the **same** heap object, and a change through one is visible through the other.

```kotlin
val a = mutableListOf(1, 2)
val b = a          // copies the reference, not the list
b.add(3)
println(a)         // [1, 2, 3] — same heap object
```

Chapter [06 – References](../06-references/README.md) explores this in depth.

---

## 6. Step-by-Step Execution

Let's trace a PayFlow checkout call and watch both memories.

```kotlin
class Payment(val amountPaise: Long, val merchantId: String)

fun validate(payment: Payment): Boolean =
    payment.amountPaise > 0 && payment.merchantId.isNotBlank()

fun startCheckout(amountPaise: Long, merchantId: String): Payment? {
    val payment = Payment(amountPaise, merchantId)
    return if (validate(payment)) payment else null
}

fun onPayClicked() {
    val payment = startCheckout(49_900, "m_123")
    if (payment != null) submit(payment)
}
```

**Step 1:** `onPayClicked()` runs. Its frame is on the main thread's stack.

**Step 2:** It calls `startCheckout(49_900, "m_123")`. A new frame is pushed. `amountPaise` is a primitive `Long` held in the frame (or a register); `merchantId` is a reference to a `String` on the heap.

**Step 3:** `Payment(...)` allocates an object **on the heap**. `startCheckout`'s local `payment` holds a reference to it.

**Step 4:** `validate(payment)` pushes a third frame. Its parameter receives a **copy of the reference** — not a copy of the object. Both frames now point at the same `Payment`.

**Step 5:** `validate` returns `true`. Its frame is **popped**. The `Payment` is unaffected — `startCheckout`'s frame still refers to it.

**Step 6:** `startCheckout` returns the reference and its frame is popped. `onPayClicked`'s `payment` now holds the reference. The object survived its creator's frame — this is exactly why it had to be on the heap.

**Step 7:** After `submit(payment)` finishes and `onPayClicked` returns, no frame, static, or live object refers to the `Payment`. At the next collection, the **GC reclaims** it.

<!-- diagram: diagrams/06-execution-trace.mmd -->
```mermaid
flowchart TB
    S1["1 · startCheckout() frame pushed"] --> S2["2 · Payment allocated on heap<br/>frame holds its reference"]
    S2 --> S3["3 · validate(payment) frame pushed<br/>receives a copy of the reference"]
    S3 --> S4["4 · validate returns<br/>its frame is popped"]
    S4 --> S5["5 · startCheckout returns the Payment<br/>caller now holds the reference"]
    S5 --> S6["6 · Caller drops it<br/>no references left"]
    S6 --> S7["7 · GC reclaims the Payment"]
```

### When the Stack Runs Out

Every call pushes a frame, and frames are only popped when calls return. **Recursion** keeps pushing:

```kotlin
fun render(module: Module) {
    draw(module)
    for (child in module.children) render(child)   // one more frame per nesting level
}
```

With a nesting depth of `d` and a frame size of `f` bytes, the stack needs about `d × f` bytes. When that exceeds the thread's stack size, the thread crashes:

* Kotlin / Java: `StackOverflowError`
* JavaScript (Hermes): `RangeError: Maximum call stack size exceeded`
* Swift / native code: the process crashes with a stack overflow signal

<!-- diagram: diagrams/07-stack-overflow.mmd -->
```mermaid
flowchart TB
    R0["render(module) depth 1"] --> R1["render(child) depth 2"]
    R1 --> R2["render(child) depth 3"]
    R2 --> Dots["… one frame per level …"]
    Dots --> RN["depth × frame size<br/>exceeds the thread's stack"]
    RN --> Crash["StackOverflowError · stack overflow crash<br/>RangeError in JavaScript"]
```

---

## 7. Time Complexity

### Stack: Essentially Free

| Operation | Cost | Why |
| --------- | ---: | --- |
| Allocate a frame | O(1) | Move the stack pointer by the frame size — one instruction for the whole frame |
| Free a frame | O(1) | Move the stack pointer back on return |
| Access a local | O(1) | Fixed offset from the stack or frame pointer; usually in L1 cache |

The top of the stack is used constantly, so it is almost always in the CPU cache ([Chapter 2](../02-cpu-cache/README.md)).

### Heap: Cheap to Allocate, Costly to Clean Up

| Operation | Cost | Why |
| --------- | ---: | --- |
| Allocate (ART, Dart, Hermes) | O(1) typical | Bump a pointer in a thread-local buffer |
| Allocate (`malloc`-style, Swift) | O(1) average | Size-class free lists; occasionally slower |
| Reclaim with a tracing GC | Proportional to **live** data (copying) or heap size (mark-sweep), amortized over many allocations | The collector must find and possibly move every live object |
| Reclaim with ARC | O(1) per release, plus cascades | Each release decrements a counter; freeing one object can free everything it owned |

> **Real hardware caveat:** The costly part of heap memory is not usually the allocation itself. It's the **garbage collection work** it causes later, the **cache misses** from scattered objects, and on iOS the **reference-counting traffic** on every copy of a reference.

### Why This Matters on Mobile

A screen at 60 Hz has 16.7 ms per frame; at 120 Hz, 8.3 ms. Allocating many objects per frame — in `onDraw`, in a Compose recomposition, in a Flutter `build`, or in a React render — keeps the GC busy. Modern collectors run mostly concurrently, but they still use CPU time and battery, and allocation-heavy screens are more likely to drop frames on low-end phones.

---

## 8. Space Complexity

### Stack Space Grows with Call Depth

A recursive algorithm uses **O(depth)** stack space. For balanced trees that's O(log n) and harmless. For degenerate input — a linked-list-shaped tree, deeply nested JSON — it's O(n), and the stack is only about 1 MB.

**Approach 1 — Recursion (stack space O(depth)):**

```kotlin
fun countLessons(module: Module): Int =
    module.lessons.size + module.children.sumOf { countLessons(it) }
```

**Approach 2 — Explicit stack on the heap (heap space O(pending nodes)):**

```kotlin
fun countLessons(root: Module): Int {
    var total = 0
    val pending = ArrayDeque<Module>()
    pending.addLast(root)
    while (pending.isNotEmpty()) {
        val module = pending.removeLast()
        total += module.lessons.size
        module.children.forEach { pending.addLast(it) }
    }
    return total
}
```

Both visit every module once — O(n) time. Approach 2 moves the bookkeeping from the small, fixed call stack to the large heap, so deep nesting no longer crashes.

<!-- diagram: diagrams/10-recursion-vs-iteration.mmd -->
```mermaid
flowchart TB
    T["Walk a nested course tree"]

    T --> Rec["Recursive walk"]
    T --> Iter["Iterative walk"]

    Rec --> RecM["One stack frame per level<br/>limited to ~1 MB of stack"]
    Iter --> IterM["ArrayDeque on the heap<br/>one small entry per pending node"]

    RecM --> RecR["Deep input can crash"]
    IterM --> IterR["Depth limited only by heap<br/>still enforce a max depth"]
```

| Complexity | Meaning for the stack |
| ---------- | --------------------- |
| O(1) | Fixed call depth — loops, non-recursive code |
| O(log n) | Recursion on balanced structures — safe |
| O(n) | Recursion whose depth follows the input — risky for user-controlled input |

### Threads Cost Memory Too

Each thread reserves its own stack. 200 threads × ~1 MB means about 200 MB of reserved address space. Physical memory is only used for the stack pages a thread actually touches, but every thread also adds scheduling and bookkeeping cost.

**Kotlin coroutines** avoid this. A suspended coroutine does not hold a thread or a stack. Its state — the locals it needs after resuming — is saved in a small **continuation object on the heap**. Thousands of suspended coroutines can share a handful of threads.

<!-- diagram: diagrams/11-threads-vs-coroutines.mmd -->
```mermaid
flowchart TB
    subgraph Threads["1,000 blocking threads"]
        direction TB
        T1["1,000 stacks<br/>each reserves ~1 MB of address space"]
    end

    subgraph Coroutines["1,000 suspended coroutines"]
        direction TB
        C1["1,000 continuation objects<br/>on the heap · small each"]
        C2["Run on a few threads<br/>when resumed"]
        C1 --> C2
    end

    Threads -.- TR["Heavy: memory + scheduling cost"]
    Coroutines -.- CR["Light: cost grows with live state"]
```

### Heap Overhead

Every heap object carries a **header** (typically 8–16 bytes for class pointer, lock and GC state, or a reference count in Swift), and allocators round sizes up. A `Long` on the stack costs 8 bytes; a boxed `Long` on the heap costs a header plus 8 bytes, plus the reference that points to it.

---

## 9. Advantages and Risks

| | Stack | Heap |
| --- | --- | --- |
| Speed | Allocation and freeing are one instruction each | Allocation is fast; reclaiming costs GC or ARC work |
| Lifetime | Tied to the function call — automatic | Independent of calls — flexible |
| Size | Small and fixed (~0.5–8 MB per thread) | Large, up to the app's memory limit |
| Sharing | Private to one thread | Shared by all threads |
| Cache behavior | Excellent — the top of the stack stays in cache | Depends on layout; scattered objects miss more |
| Failure mode | Stack overflow from deep recursion | OutOfMemoryError, leaks, GC pressure |

**Risks of poor understanding:**

* **Unbounded recursion on user-controlled data** — nested modules, comment threads, JSON, file trees.
* **Allocation in hot paths** — creating objects in `onDraw`, per-frame callbacks, or tight loops.
* **Too many threads** — each with its own stack, instead of coroutines or a shared pool.
* **Assuming a copy is independent** — copying a reference shares the object.
* **Retaining stack-born objects forever** — a callback or static field that keeps a reference alive turns a short-lived object into a leak.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

```kotlin
/** Money as a type without a heap object in the common case. */
@JvmInline
value class Paise(val value: Long) {
    operator fun plus(other: Paise) = Paise(value + other.value)
}

/** Sums prices without allocating: Paise compiles to a plain Long here. */
fun total(prices: LongArray): Paise {
    var sum = Paise(0)
    for (p in prices) sum += Paise(p)
    return sum
}

/** Tail-recursive: the compiler turns this into a loop, so it uses O(1) stack. */
tailrec fun gcd(a: Long, b: Long): Long = if (b == 0L) a else gcd(b, a % b)
```

What happens internally:

* `Paise` is a **value class**. In a local variable or a field of a non-generic, non-null type, it compiles to a plain `Long` — no heap object. It is boxed only when used as a nullable type, a generic type argument, or an interface.
* `total` keeps `sum` in a register or stack slot. The loop allocates nothing.
* `tailrec` asks the compiler to turn self-recursion in tail position into a loop. Each "call" reuses the same frame, so even a huge recursion depth can't overflow the stack. The compiler warns if the function isn't actually tail-recursive.

<!-- diagram: diagrams/13-kotlin-value-class.mmd -->
```mermaid
flowchart TB
    subgraph Data["data class Rupees(val paise: Long)"]
        direction TB
        D1["Every value is a heap object<br/>header + 8-byte Long"]
    end

    subgraph Value["@JvmInline value class Rupees(val paise: Long)"]
        direction TB
        V1["Compiled to a plain Long<br/>in a local or field"]
        V2["Boxed only when used as a generic,<br/>nullable, or interface type"]
        V1 --- V2
    end

    Data -.- DR["Allocation per value"]
    Value -.- VR["Type safety, no allocation in the common case"]
```

---

## 11. Dart Example

```dart
/// Counts lessons in a nested course without recursion.
int countLessons(Module root) {
  var total = 0;
  final pending = <Module>[root];
  while (pending.isNotEmpty) {
    final module = pending.removeLast();
    total += module.lessons.length;
    pending.addAll(module.children);
  }
  return total;
}

class Module {
  Module(this.lessons, this.children);
  final List<String> lessons;
  final List<Module> children;
}
```

Dart specifics:

* **Every value is an object**, but small integers (Smis) are stored directly in the reference, so `total` costs no heap allocation.
* **Closures capture variables, not values.** If a closure captures a local variable, Dart moves that variable into a heap-allocated context so it can outlive the function.
* **Each isolate has its own stack and its own heap.** Isolates don't share objects. Sending a message to another isolate copies the data — or, with `Isolate.exit`, hands the result back without copying. That's why heavy JSON parsing in `Isolate.run` costs a transfer at the end.

<!-- diagram: diagrams/14-dart-isolates.mmd -->
```mermaid
flowchart TB
    subgraph Main["Main isolate · UI"]
        direction TB
        MS["Stack"]
        MH["Heap"]
    end

    subgraph Worker["Worker isolate"]
        direction TB
        WS["Stack"]
        WH["Heap"]
    end

    Main -->|"send message · data is copied"| Worker
    Worker -->|"result · copied, or moved with Isolate.exit"| Main
```

---

## 12. Android Example

**Don't allocate in drawing code.** `onDraw` can run on every frame. Android Lint's `DrawAllocation` check flags object creation there.

```kotlin
class AttendanceRingView(context: Context, attrs: AttributeSet?) : View(context, attrs) {

    // Allocated once, reused every frame.
    private val paint = Paint(Paint.ANTI_ALIAS_FLAG).apply { strokeWidth = 12f; style = Paint.Style.STROKE }
    private val bounds = RectF()

    var percent: Float = 0f
        set(value) { field = value; invalidate() }

    override fun onDraw(canvas: Canvas) {
        // ❌ val paint = Paint()  — a new heap object on every frame
        bounds.set(6f, 6f, width - 6f, height - 6f)
        canvas.drawArc(bounds, -90f, 360f * percent / 100f, false, paint)
    }
}
```

**Threads vs coroutines.** Prefer `viewModelScope.launch` / `Dispatchers.IO` over creating raw `Thread`s. Hundreds of concurrent network calls can be suspended coroutines on a few threads, instead of hundreds of thread stacks.

**Reading a `StackOverflowError`.** The stack trace shows the same frames repeating. That pattern points directly at the recursive function and the input that drove it too deep.

**The GC on Android.** ART's concurrent copying collector does most of its work while the app keeps running, with very short pauses. But it still competes for CPU, so allocation-heavy screens cost battery and can drop frames on low-end devices.

**Tools:** Android Studio Memory Profiler's allocation tracking shows which code allocates the most; heap dumps show what is retained.

---

## 13. Flutter Example

```dart
class QuizTimerBar extends StatelessWidget {
  const QuizTimerBar({super.key, required this.progress});
  final double progress;

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        const Text('Time left'),            // const: one shared instance, not rebuilt
        const SizedBox(height: 8),          // const: no new allocation per build
        LinearProgressIndicator(value: progress),
      ],
    );
  }
}
```

* `build` can run every frame during an animation. Each non-`const` widget is a new heap object in the Dart VM's **new space** — cheap to allocate and collected quickly, but not free.
* `const` widgets are created **once at compile time** and shared, so rebuilding doesn't allocate them again.
* Recursive widget builders for nested data (comment threads, course trees) have the same depth risk as any recursion. Flatten the tree into a list and render it with `ListView.builder`.

**Tools:** Flutter DevTools memory view — allocation tracing and heap snapshots.

---

## 14. iOS Example

Swift gives you direct control through **value types** and **reference types**.

```swift
struct Money {               // value type: inline, on the stack when it doesn't escape
    var paise: Int64
}

final class PaymentRequest { // reference type: always on the heap, managed by ARC
    let amount: Money
    init(amount: Money) { self.amount = amount }
}

func startTimer(onTick: @escaping (Int) -> Void) -> () -> Void {
    var seconds = 0                     // captured by an escaping closure → moved to a heap box
    let tick = {
        seconds += 1
        onTick(seconds)
    }
    return tick
}
```

* A local `Money` that never escapes typically lives in registers or on the stack. It has no header and no reference counting.
* Every `PaymentRequest` is a heap allocation with a reference count. Each retain and release is an atomic operation.
* `seconds` is captured by an **escaping** closure that outlives `startTimer`, so Swift moves it into a reference-counted **heap box**. Non-escaping closures (the default for function parameters) don't need this.

<!-- diagram: diagrams/12-swift-closure-boxing.mmd -->
```mermaid
flowchart TB
    F["func startTimer()<br/>var seconds = 0"] --> Q{"Captured by an<br/>escaping closure?"}
    Q -->|"no"| Stack["seconds stays on the stack<br/>freed on return"]
    Q -->|"yes"| Box["seconds moved to a heap box<br/>reference-counted"]
    Box --> Closure["Closure keeps the box alive<br/>after startTimer returns"]
```

Other details worth knowing:

* `Array` and `String` are value types, but their storage buffers live on the heap and are shared copy-on-write.
* `withUnsafeTemporaryAllocation` (Swift 5.6+) asks for a short-lived buffer on the stack when it's small enough, falling back to the heap otherwise.
* Secondary threads get 512 KB stacks by default, so deep recursion on background threads overflows sooner than on the main thread.

**Tools:** Instruments' Allocations template; the Memory Graph Debugger.

---

## 15. React Native Example

React Native runs your JavaScript on a dedicated **JS thread** with its own call stack, and stores objects in the **Hermes heap**.

```tsx
type Comment = { id: string; text: string; replies: Comment[] };

// Flatten a nested thread iteratively so very deep reply chains can't overflow the JS stack.
function flatten(root: Comment[]): { comment: Comment; depth: number }[] {
  const out: { comment: Comment; depth: number }[] = [];
  const pending = root.map(c => ({ comment: c, depth: 0 })).reverse();
  while (pending.length > 0) {
    const item = pending.pop()!;
    out.push(item);
    for (let i = item.comment.replies.length - 1; i >= 0; i--) {
      pending.push({ comment: item.comment.replies[i], depth: item.depth + 1 });
    }
  }
  return out;   // render with FlatList, indenting by depth
}
```

* Deep recursion on the JS thread ends with `RangeError: Maximum call stack size exceeded`. The iterative version keeps pending items in a heap array instead.
* Every render creates new closures and objects on the heap. That's usually fine, but `useMemo` / `useCallback` help in hot paths, such as large lists whose row props must stay stable.
* Native modules run on their own native threads, with their own stacks and native heap memory.

---

## 16. FinTech Example

### Untrusted Nested Data Can Crash a Recursive Parser

PayFlow receives offer and routing configuration as nested JSON. Most parsers handle nesting recursively — one stack frame per level of `[` or `{`. A malicious or corrupted payload such as 10,000 nested arrays can overflow the stack and crash the checkout.

```kotlin
/** Rejects JSON nested deeper than maxDepth before handing it to the real parser. */
fun checkNesting(json: String, maxDepth: Int = 64) {
    var depth = 0
    var inString = false
    var escaped = false
    for (ch in json) {
        when {
            escaped -> escaped = false
            inString && ch == '\\' -> escaped = true
            ch == '"' -> inString = !inString
            inString -> Unit
            ch == '{' || ch == '[' -> if (++depth > maxDepth) throw IllegalArgumentException("JSON nested too deeply")
            ch == '}' || ch == ']' -> depth--
        }
    }
}
```

This pre-check uses O(1) stack and O(1) extra heap. Whatever parser you use, enforce a maximum nesting depth for untrusted input.

### Money as a Value, Not an Object

`@JvmInline value class Paise(val value: Long)` gives amounts a distinct type — you can't accidentally pass a merchant ID where an amount is expected — without a heap object per amount. It also keeps money in integer paise, never floating point.

### Objects That Outlive the Call

A payment request handed to a network callback **must** be on the heap, because the function that created it returns long before the response arrives. That's also why the callback must not capture an `Activity` or a view: whatever it references stays reachable until the callback runs or is cancelled ([Chapter 1](../01-memory-fundamentals/README.md#9-advantages-and-risks)).

---

## 17. EdTech Example

| EduVerse feature | Stack/heap decision |
| ---------------- | ------------------- |
| Nested course modules | Flatten iteratively into a list for display; cap nesting depth when teachers author content |
| Threaded discussions | Iterative flattening with a depth for indentation; collapse threads below a maximum depth |
| Quiz timer animation | Reuse `Paint`, path, and formatter objects; `const` widgets in Flutter; no per-frame allocation |
| Offline sync of thousands of records | Coroutines on a small dispatcher, not one thread per record |
| Attendance analytics | Primitive arrays and loop counters — values in registers, no boxing |

Teachers create deep structures by accident — a module dragged into itself, a reply chain of hundreds. Code that renders user-generated trees should never assume the depth is small.

---

## 18. AI Example

On-device inference runs a tight loop for every token, so runtimes are designed to **avoid heap allocation inside that loop**.

* **Preallocated arenas.** Runtimes such as TensorFlow Lite plan all intermediate tensors ahead of time and place them in a single preallocated **tensor arena**. Running the model then reuses that memory instead of allocating per operation.
* **Reused buffers.** Token buffers, logits arrays, and sampling scratch space are allocated once per session and reused for every token.
* **Model weights are not on the heap at all.** As [Chapter 1](../01-memory-fundamentals/README.md#18-ai-example) explained, they're usually memory-mapped from the model file.
* **Agent loops and recursion.** An AI agent that calls tools, which trigger more planning, which call more tools, is a recursion. Implement it as a loop with an explicit step limit, never as unbounded recursive calls.

| Memory | Region | Lifetime |
| ------ | ------ | -------- |
| Model weights | Memory-mapped file | Whole session |
| Tensor arena, KV cache | Heap, allocated once | Whole session |
| Per-token locals (indexes, probabilities) | Stack / registers | One step |

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing a document editor's outline view, you would flatten deeply nested headings iteratively so pathological documents can't overflow the stack. |
| **Stripe** | If designing a mobile payments SDK, you would enforce nesting limits on all server-provided JSON and keep amounts as integer value types. |
| **Adyen** | If designing a point-of-sale app that handles many concurrent terminal events, you would use coroutines on a small thread pool rather than one thread per event. |
| **PhonePe** | If designing a transaction list with animated status rings, you would preallocate drawing objects and keep per-frame code allocation-free. |
| **Cashfree** | If designing a webhook-driven payment status screen, you would make sure callbacks hold only small, immutable data so completed requests are garbage-collected promptly. |
| **Physics Wallah** | If designing threaded doubt-solving discussions, you would render reply chains from a flattened list with a maximum display depth. |
| **Teachmint** | If designing a course builder for teachers, you would detect cycles and cap nesting depth when content is saved, not only when it's rendered. |

---

## 20. Architecture Insight

A Staff Engineer thinks about **lifetimes**: for each piece of data, who creates it, who needs it, and when it can go away.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Clarity vs safety | Recursive code — short and readable | Iterative code with an explicit stack — survives any depth |
| Simplicity vs scalability | One thread per task | Coroutines or a shared pool |
| Convenience vs allocation | New objects freely in hot paths | Reused objects, value types, primitive arrays |
| Flexibility vs predictability | Objects with open-ended lifetimes | Scoped lifetimes tied to a screen, session, or call |

How experienced teams apply this:

* **Bound every depth that users or servers control.** Nesting limits on parsers, content trees, and agent loops.
* **Keep hot paths allocation-free.** Drawing, animation, scrolling, and inference loops reuse objects.
* **Prefer structured concurrency.** Coroutines tied to a scope instead of free-running threads.
* **Scope lifetimes explicitly.** Data belongs to a function, a screen, or a session — and is released with it.
* **Measure allocation rate,** not only memory size. A screen that allocates 50 MB per second churns the GC even if its live memory is small.

Experienced engineers ask:

> "Does this data need to outlive the function that creates it — and if so, who is responsible for letting it go?"

---

## 21. Design Decision Lab

**Scenario:** PayFlow's checkout downloads an "offers" configuration from the server: nested groups of offers, conditions, and sub-conditions. The SDK parses it with a recursive JSON parser on every checkout. A security review asks what happens if the payload is corrupted or deliberately crafted with extreme nesting.

**Should the team:**

* **Option A** — Keep the recursive parser as-is, since normal configs are only a few levels deep?
* **Option B** — Keep a standard parser, but reject payloads nested deeper than a fixed limit (for example 64) before parsing, and treat a rejected config as "no offers" so checkout continues?

<!-- diagram: diagrams/15-json-depth-decision.mmd -->
```mermaid
flowchart TB
    In["Offer config JSON from server<br/>nesting depth unknown"] --> D{"How to parse?"}

    D -->|"Option A"| A["Recursive parser<br/>no depth limit"]
    D -->|"Option B"| B["Any parser +<br/>explicit max depth"]

    A --> AR["10,000 nested arrays<br/>→ stack overflow → checkout crash"]
    B --> BR["Too deep → reject with an error<br/>checkout keeps working"]
```

**Discussion:** Option A works for every payload the team has seen, but the input isn't under the SDK's control. A payload with thousands of nested arrays drives the recursion past the stack size, and a `StackOverflowError` in a payment SDK takes down the host app's checkout — a reliability and security failure. Catching `StackOverflowError` is not a safe fix; the thread may be left in an inconsistent state.

Option B bounds stack use regardless of input. The depth check is cheap (one pass, O(1) memory), the parser stays standard, and the failure mode becomes a controlled fallback.

Production SDKs choose **Option B**: every input the app doesn't control gets explicit limits on depth and size, and failures degrade gracefully.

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

* The stack tracks function calls: each call pushes a frame of locals and a return address; each return pops it.
* The heap holds data that outlives a function call or has an unknown size; it is shared by all threads.
* Every thread has its own small, fixed-size stack (~0.5–8 MB); the heap can be hundreds of megabytes.
* Stack allocation is one instruction; heap allocation is cheap in managed runtimes, but garbage collection or ARC does the real work later.
* Locals hold primitive values directly and references to heap objects; GC roots start from the stack.
* Deep recursion on user-controlled input causes stack overflows — use iteration with an explicit stack, `tailrec`, or depth limits.
* Value types (`value class`, Swift `struct`, Smis) avoid heap objects; escaping closures move captured variables to the heap.
* Coroutines keep suspended state in small heap objects instead of thread stacks, so they scale far better than threads.

**Next chapters:** [CPU Cache](../02-cpu-cache/README.md) · [Big O](../04-big-o/README.md) · [Space Complexity](../05-space-complexity/README.md)
