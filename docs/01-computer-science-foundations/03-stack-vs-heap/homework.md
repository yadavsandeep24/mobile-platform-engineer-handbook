# Stack vs Heap — Homework

## Exercise 1

In your own words, explain why programs need both a stack and a heap. Give one example of data that belongs on each, and explain why.

## Exercise 2

For the following Kotlin function, list every value involved and say whether it lives on the stack (or in a register) or on the heap. What survives after the function returns?

```kotlin
fun buildReceipt(amountPaise: Long, merchant: String): Receipt {
    val tax = amountPaise * 18 / 100
    val items = listOf("Course fee", "GST")
    return Receipt(amountPaise + tax, merchant, items)
}
```

## Exercise 3

A worker thread has a 1 MB stack. A recursive function uses about 200 bytes per call. Roughly how deep can the recursion go before the thread overflows? What changes if the same code runs on an iOS secondary thread with a 512 KB stack?

## Exercise 4

EduVerse renders a discussion thread with this recursive function:

```kotlin
fun render(comment: Comment, depth: Int, out: MutableList<Row>) {
    out.add(Row(comment, depth))
    for (reply in comment.replies) render(reply, depth + 1, out)
}
```

Rewrite it iteratively so that very deep reply chains can't overflow the stack, keeping the same output order (each comment followed by its replies, in order).

## Exercise 5

PayFlow needs to run 500 concurrent status checks against its backend. One engineer proposes 500 threads; another proposes 500 coroutines on `Dispatchers.IO`. Compare the two in terms of stack memory and overall cost, and recommend one.

---

# Model Homework Answers

### Exercise 1

The stack fits data whose lifetime matches a function call: it's allocated on call and freed on return, almost for free. Example: a loop counter or a local subtotal inside `calculateTotal()`. The heap fits data that must outlive the call that created it, or whose size isn't known in advance. Example: a parsed API response created in a repository function and displayed later by the UI. A program needs both because most data is either short-lived and call-scoped, or long-lived and shared.

---

### Exercise 2

| Value | Location |
| ----- | -------- |
| `amountPaise` | Stack frame or register (primitive `Long`) |
| `merchant` | The parameter is a reference on the stack; the `String` object is on the heap |
| `tax` | Stack frame or register (primitive `Long`) |
| `items` | Reference on the stack; the `List` and its two `String` elements are on the heap |
| The `Receipt` | Heap object; the returned value is a reference to it |

After the function returns, its frame — `amountPaise`, `tax`, and the local references — is gone. The `Receipt` survives because the caller holds the returned reference, and through it the `merchant` string and the `items` list stay reachable too.

---

### Exercise 3

1 MB ≈ 1,048,576 bytes. 1,048,576 ÷ 200 ≈ **5,200 calls** — in practice somewhat fewer, because the thread's other frames also use stack space. On a 512 KB iOS secondary thread the limit halves to roughly **2,600 calls**. The same code can work on one thread and crash on another, which is why depth must be bounded by design, not by luck.

---

### Exercise 4

Use an explicit stack of (comment, depth) pairs. Push replies in **reverse** order so that the first reply is popped first, preserving the original order.

```kotlin
fun render(root: Comment, out: MutableList<Row>) {
    val pending = ArrayDeque<Pair<Comment, Int>>()
    pending.addLast(root to 0)
    while (pending.isNotEmpty()) {
        val (comment, depth) = pending.removeLast()
        out.add(Row(comment, depth))
        for (i in comment.replies.indices.reversed()) {
            pending.addLast(comment.replies[i] to depth + 1)
        }
    }
}
```

The output order is identical to the recursive version, the time is still O(n), and the pending work now lives on the heap instead of the call stack.

---

### Exercise 5

**500 threads:** each reserves its own stack (around 1 MB of address space on Android, about 500 MB reserved in total) plus kernel bookkeeping and scheduling overhead. Most of them spend their time blocked waiting on the network, holding that memory.

**500 coroutines:** while waiting on the network they're suspended — no thread, no stack. Each keeps its state in a small continuation object on the heap, and they share `Dispatchers.IO`'s thread pool.

Recommend **coroutines**, ideally with a concurrency limit (for example `Semaphore` or `limitedParallelism`) so the backend isn't hit with 500 simultaneous requests from one device.
