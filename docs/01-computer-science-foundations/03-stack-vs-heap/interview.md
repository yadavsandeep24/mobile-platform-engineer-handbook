# Stack vs Heap — Interview Questions

## Beginner

1. What is the stack, and what is the heap?
2. What is stored in a stack frame?
3. Why does each thread have its own stack?
4. What causes a stack overflow?
5. In Kotlin, where do a local `Int` and a local `Student` object live?

## Intermediate

1. Why is stack allocation faster than heap allocation?
2. How does the garbage collector use the stack to decide which objects are alive?
3. What is the difference between copying a value and copying a reference?
4. How would you rewrite a recursive tree traversal so it can't overflow the stack?
5. What does Kotlin's `tailrec` do, and when can't it be used?

## Senior

1. Why are coroutines cheaper than threads in terms of memory?
2. Why should you avoid allocating objects in `onDraw`, per-frame callbacks, or tight loops?
3. In Swift, when does a value type end up on the heap?
4. How do Kotlin value classes avoid allocation, and when do they get boxed?
5. How would you protect an app against deeply nested JSON from a server?

## Staff Engineer

1. Design the memory strategy for an on-device inference loop that must not cause GC pauses or allocation spikes.
2. Your SDK is embedded in thousands of apps. What rules would you set around threads, stack usage, and allocation?
3. A crash dashboard shows `StackOverflowError` spikes after a content release. How do you investigate, fix, and prevent recurrence?

---

# Model Interview Answers

## Beginner

### Q1. What is the stack, and what is the heap?

**Answer**

The stack is a region of memory, one per thread, that tracks function calls: each call pushes a frame with its local variables and return address, and each return pops it. The heap is a large region shared by all threads where objects are allocated when their size or lifetime isn't tied to a single call. The stack is small, fast, and automatic; the heap is large and flexible but needs a garbage collector or reference counting to free memory.

---

### Q2. What is stored in a stack frame?

**Answer**

A frame holds what one function call needs: the return address (where to continue in the caller), saved registers and the caller's frame pointer, arguments that didn't fit in registers, and local variables — primitive values directly, and references to heap objects. Many locals actually live in CPU registers and only spill into the frame when needed.

---

### Q3. Why does each thread have its own stack?

**Answer**

Each thread runs its own sequence of function calls independently. If threads shared a stack, their frames would interleave and overwrite each other's return addresses and locals. A private stack per thread keeps every thread's call chain separate. The heap is shared, which is how threads exchange objects.

---

### Q4. What causes a stack overflow?

**Answer**

A stack overflow happens when the call chain needs more stack memory than the thread has — almost always because of deep or infinite recursion. Each call adds a frame, so the depth times the frame size eventually exceeds the stack size (about 1 MB for typical threads). In Kotlin it shows up as `StackOverflowError`, in JavaScript as `RangeError: Maximum call stack size exceeded`.

---

### Q5. In Kotlin, where do a local `Int` and a local `Student` object live?

**Answer**

The local `Int` lives in the function's stack frame or a CPU register — its value is stored directly. The `Student` object lives on the heap; the local variable holds only a reference to it. When the function returns, the variable disappears, but the object stays alive as long as something else still references it.

---

## Intermediate

### Q1. Why is stack allocation faster than heap allocation?

**Answer**

Allocating a frame is a single adjustment of the stack pointer, and freeing it is the reverse adjustment on return — no searching, no bookkeeping. The top of the stack is also almost always in L1 cache. Heap allocation has to find space (cheap with bump-pointer allocation in managed runtimes, but still more work), and the memory must later be reclaimed by a garbage collector or by reference counting, which is where most of the cost lies.

---

### Q2. How does the garbage collector use the stack to decide which objects are alive?

**Answer**

The collector starts from roots: every thread's stack slots and registers, plus static fields. It follows references from those roots to objects, and from those objects to others. Anything reachable is kept; anything unreachable is reclaimed. So an object stays alive as long as a running function, a static, or another live object refers to it.

---

### Q3. What is the difference between copying a value and copying a reference?

**Answer**

Copying a value — an `Int`, a Swift `struct` — duplicates the data, so the copies are independent. Copying a reference duplicates only the address; both variables then point to the same heap object, and changes through one are visible through the other. Passing an object to a function copies the reference, not the object.

---

### Q4. How would you rewrite a recursive tree traversal so it can't overflow the stack?

**Answer**

Replace the call stack with an explicit stack on the heap. Push the root onto an `ArrayDeque`, then loop: pop a node, process it, push its children. The time complexity stays O(n), but the bookkeeping now lives on the heap, which is far larger than the ~1 MB thread stack. For input you don't control, also enforce a maximum depth or size.

---

### Q5. What does Kotlin's `tailrec` do, and when can't it be used?

**Answer**

`tailrec` tells the compiler to turn a self-recursive call in tail position — the very last operation of the function — into a loop that reuses the same frame, so stack use is O(1). It can't be used when there is work after the recursive call (like `n * factorial(n - 1)`), for mutual recursion, or for calls inside `try`/`catch`/`finally`. The compiler warns if a function marked `tailrec` isn't actually tail-recursive.

---

## Senior

### Q1. Why are coroutines cheaper than threads in terms of memory?

**Answer**

Each thread reserves its own stack (around 1 MB of address space on Android) plus kernel bookkeeping, whether it's working or blocked. A suspended coroutine holds no thread and no stack. Its state — the locals it needs after resuming and where to continue — is stored in a small continuation object on the heap. Thousands of suspended coroutines can share a few threads, so memory grows with actual live state, not with the number of tasks.

---

### Q2. Why should you avoid allocating objects in `onDraw`, per-frame callbacks, or tight loops?

**Answer**

These paths run up to 60–120 times per second or millions of times per operation. Each allocation is cheap, but together they create a high allocation rate that keeps the garbage collector busy. Even concurrent collectors consume CPU and battery and can contribute to dropped frames on low-end devices. Preallocate and reuse objects (`Paint`, `RectF`, buffers), use primitive arrays and value types, and let Lint's `DrawAllocation` check catch regressions.

---

### Q3. In Swift, when does a value type end up on the heap?

**Answer**

A struct or enum lives inline — in registers, on the stack, or inside its container — unless something forces it onto the heap: being captured by an escaping closure (the variable is moved into a heap box), being stored as an existential (`any Protocol`) when it's too large for the inline buffer, being an `indirect` enum case, or being a property of a class (it lives inside the class's heap object). The storage buffers of `Array`, `String`, and `Dictionary` are always on the heap, shared copy-on-write.

---

### Q4. How do Kotlin value classes avoid allocation, and when do they get boxed?

**Answer**

A `@JvmInline value class` wraps a single property. Where its static type is known and non-null, the compiler replaces it with the underlying value — a `Paise` becomes a plain `Long` in locals, fields, and parameters, with no heap object. It is boxed when used as a nullable type, as a generic type argument (for example in `List<Paise>`), or through an interface it implements. So it is ideal for domain types like money and IDs in hot code, but collections of them still box.

---

### Q5. How would you protect an app against deeply nested JSON from a server?

**Answer**

Treat nesting depth as untrusted input. Enforce a maximum depth — either with a parser option, or with a cheap one-pass pre-check that counts `{` and `[` outside strings and rejects payloads beyond a limit like 64. Also cap total payload size. Fail gracefully: fall back to defaults or cached config instead of crashing. Don't rely on catching `StackOverflowError`, which can leave the thread in an inconsistent state. Add fuzz tests with pathological payloads in CI.

---

## Staff Engineer

### Q1. Design the memory strategy for an on-device inference loop that must not cause GC pauses or allocation spikes.

**Answer**

Separate memory by lifetime. Model weights are memory-mapped once. Session-lifetime buffers — the tensor arena, KV cache, token and logits buffers, sampling scratch space — are allocated once at session start, sized for the maximum context, and reused for every token. The per-token loop uses only stack locals and these buffers, so it allocates nothing on the managed heap. Run inference on a dedicated worker with a known stack size, keep its recursion-free, and stream tokens to the UI through a bounded channel. Verify with allocation tracking and a test that asserts no allocations per token, and monitor peak memory per device tier.

---

### Q2. Your SDK is embedded in thousands of apps. What rules would you set around threads, stack usage, and allocation?

**Answer**

Threads: never create unbounded threads; use one small, named dispatcher or accept the host's executor, and use coroutines for concurrency. Stack: no unbounded recursion on any input — parsers, config trees, and retries must be iterative or depth-limited, and SDK code may run on 512 KB iOS background stacks. Allocation: no allocation in hot paths called per frame or per event; preallocate buffers; prefer value types for amounts and IDs. Lifetimes: callbacks hold only what they need, and everything is cancelled with the host's lifecycle. Back the rules with lint checks, allocation benchmarks in CI, and SDK footprint metrics in the release checklist.

---

### Q3. A crash dashboard shows `StackOverflowError` spikes after a content release. How do you investigate, fix, and prevent recurrence?

**Answer**

Group crashes by the repeating frames in the stack trace to find the recursive function, and correlate with the content released — likely an unusually deep or cyclic structure. Mitigate immediately on the server side by fixing or unpublishing that content. In the app, make the traversal iterative with an explicit stack, add a visited set to break cycles, and cap the displayed depth. Upstream, validate depth and cycles when content is authored. Add fuzz and property tests with deep and cyclic trees, and an alert on `StackOverflowError` rate per release so the next regression is caught within hours.
