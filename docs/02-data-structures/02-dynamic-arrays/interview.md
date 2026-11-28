# Dynamic Arrays — Interview Questions

## Beginner

1. What is a dynamic array, and how is it different from a fixed array?
2. What is the difference between size and capacity?
3. What happens when you append to a full dynamic array?
4. What is the time complexity of `get(i)` on an `ArrayList`?
5. Why is `removeAt(0)` slow on an `ArrayList`?

## Intermediate

1. What does "amortized O(1)" mean for `add()`, and why isn't every add O(1)?
2. Why must a dynamic array grow by a factor rather than a fixed amount?
3. What growth factor does Java's `ArrayList` use, and why might someone choose 1.5× over 2×?
4. Why does removing elements inside a for-each loop throw `ConcurrentModificationException`?
5. When should you pass an initial capacity to `ArrayList`?

## Senior

1. Prove that appending n elements with doubling costs O(n) total.
2. How much memory can a dynamic array waste, and what happens to memory during a resize?
3. Why can automatic shrinking at half-full cause thrashing, and how do you avoid it?
4. How would you implement a queue efficiently on top of an array?
5. What hidden costs can make a Swift `append` or a Kotlin immutable `list + item` slower than expected?

## Staff Engineer

1. A screen shows occasional frame drops when a large list gets new items. How do you diagnose and fix it?
2. Design a bounded, growable buffer for analytics events in an SDK that runs inside many host apps.
3. When would you replace a standard dynamic array with a different structure in a production mobile app?

---

# Model Interview Answers

## Beginner

### Q1. What is a dynamic array, and how is it different from a fixed array?

**Answer**

A dynamic array is a list backed by a fixed array with spare capacity. Unlike a fixed array, it can grow: when the backing array is full, it allocates a larger one and copies the elements over. It keeps the fixed array's strengths — O(1) access by index and fast, contiguous iteration — while letting you add elements without knowing the final size. Kotlin's `ArrayList`, Dart's `List`, Swift's `Array`, and JavaScript's `Array` are all dynamic arrays.

---

### Q2. What is the difference between size and capacity?

**Answer**

Size is the number of elements in the list; valid indexes are `0 until size`. Capacity is the length of the backing array — how many elements fit before it must grow. Size is always less than or equal to capacity, and the difference is spare room for future appends.

---

### Q3. What happens when you append to a full dynamic array?

**Answer**

It allocates a new backing array that's larger by a constant factor (1.5× for Java's `ArrayList`), copies all existing elements into it, switches to the new array (the old one becomes garbage), and then writes the new element. That append costs O(n) because of the copy; appends with spare room cost O(1).

---

### Q4. What is the time complexity of `get(i)` on an `ArrayList`?

**Answer**

O(1). It checks that `i` is less than the size, then reads the backing array at index `i` using address arithmetic, exactly like a plain array.

---

### Q5. Why is `removeAt(0)` slow on an `ArrayList`?

**Answer**

The elements must stay contiguous starting at index 0, so removing the first element shifts every remaining element one slot left — O(n). Doing it in a loop to process a queue makes the whole loop O(n²). Use `ArrayDeque`, which tracks a moving head index and removes from the front in O(1).

---

## Intermediate

### Q1. What does "amortized O(1)" mean for `add()`, and why isn't every add O(1)?

**Answer**

Amortized cost is the average cost per operation over a long sequence. Most appends write into spare capacity in O(1), but occasionally an append triggers a resize that copies all n elements — O(n). Because the capacity grows geometrically, those resizes are rare enough that the total cost of n appends is O(n), so the average is O(1). Any individual append can still be expensive.

---

### Q2. Why must a dynamic array grow by a factor rather than a fixed amount?

**Answer**

Growing by a fixed amount k means a resize every k appends, each copying everything so far, for a total of about n²/(2k) copies — O(n) per append on average. For 100,000 appends with +10 growth, that's about 500 million copies. Growing by a factor makes resizes exponentially rarer, so total copies stay proportional to n — about 213,000 for `ArrayList`'s 1.5× growth.

---

### Q3. What growth factor does Java's `ArrayList` use, and why might someone choose 1.5× over 2×?

**Answer**

`ArrayList` grows to `old + old / 2` — 1.5× — starting from 10 slots on the first add. A smaller factor wastes less spare capacity (up to about a third, versus a half for 2×), and factors below the golden ratio (~1.618) let freed earlier blocks eventually combine to fit a new one, which helps the allocator reuse memory. The cost is more frequent resizes. Both factors give amortized O(1) appends.

---

### Q4. Why does removing elements inside a for-each loop throw `ConcurrentModificationException`?

**Answer**

A for-each loop uses an iterator that walks positions in order. Removing an element shifts later elements left, so the iterator's position no longer matches the list and it could skip an element. `ArrayList` tracks structural changes in a `modCount` field; the iterator checks it and throws as soon as it detects a change it didn't make. Fix it with `removeAll { }` / `removeIf`, or by calling `iterator.remove()`.

---

### Q5. When should you pass an initial capacity to `ArrayList`?

**Answer**

When you know or can estimate the final size — for example from a file header, a server's total count, or the size of a source list you're transforming. It avoids every resize: no repeated copies, no discarded arrays for the GC, and no 2.5× memory spike during a late resize. If the estimate is wrong, the list still grows correctly. Don't pass huge speculative capacities, which waste memory.

---

## Senior

### Q1. Prove that appending n elements with doubling costs O(n) total.

**Answer**

Starting from capacity 1, resizes happen when the size reaches 1, 2, 4, …, 2^k, the largest power of two below n, copying that many elements each time. The total copies are 1 + 2 + 4 + … + 2^k = 2^(k+1) − 1, and since 2^k < n, that's less than 2n. Adding the n writes, the total is under 3n, so O(n) — amortized O(1) per append. Equivalently, charge each append 3 units: one for its write and two saved to pay for copying itself and one older element at the next doubling.

---

### Q2. How much memory can a dynamic array waste, and what happens to memory during a resize?

**Answer**

Right after growing by a factor f, the array is about 1/f full: up to ~33% unused for 1.5× growth, ~50% for 2×. Java's `ArrayList` also never shrinks automatically, so a list that once held a million items keeps that capacity until `trimToSize()`. During a resize, the old array and the new, larger one coexist while elements are copied — about 2.5n slots for 1.5× growth — so growing a large list can cause an out-of-memory error even when the final list would fit.

---

### Q3. Why can automatic shrinking at half-full cause thrashing, and how do you avoid it?

**Answer**

If an array doubles when full and halves when half full, then right at the boundary an append triggers a grow and the next removal triggers a shrink, repeatedly — every operation costs O(n). The fix is hysteresis: shrink only when the array falls to a quarter full (and then halve). After any resize, the array is half full, so it takes many operations to reach either threshold again, which keeps both operations amortized O(1).

---

### Q4. How would you implement a queue efficiently on top of an array?

**Answer**

Use a circular buffer: keep a head index and a size, and compute positions modulo the capacity. Enqueue writes at `(head + size) % capacity`; dequeue reads at `head` and advances `head = (head + 1) % capacity`. Both are O(1) and nothing shifts. When the buffer fills, allocate a larger array and copy the elements in logical order, starting at head — growing geometrically keeps that amortized O(1). This is how Kotlin's `ArrayDeque` and Dart's `ListQueue` work.

---

### Q5. What hidden costs can make a Swift `append` or a Kotlin immutable `list + item` slower than expected?

**Answer**

In Swift, arrays are copy-on-write: if the buffer is shared with another variable or a closure, the first mutation copies the whole buffer — an O(n) step inside an "O(1)" append. In Kotlin, `list + item` always creates a new list with all existing elements plus one, so building a list that way in a loop is O(n²). Both are fixed by mutating a uniquely owned buffer — reserving capacity in Swift, and using `buildList` or a `MutableList` in Kotlin — then exposing it read-only.

---

## Staff Engineer

### Q1. A screen shows occasional frame drops when a large list gets new items. How do you diagnose and fix it?

**Answer**

Profile the frames with Android Studio's CPU profiler, Instruments, or Flutter DevTools, and look for spikes aligned with list updates: array copies (`Arrays.copyOf`, buffer reallocations), full-list copies from immutable updates, diffing on the main thread, and GC pauses from discarded arrays. Typical fixes: append in place behind a read-only view instead of copying the list per update; reserve capacity when the size is known; run diffing off the main thread (`ListAdapter`, `AsyncListDiffer`); page the data so the in-memory list stays bounded; and batch many small appends into one update. Verify with frame-time metrics on a low-end device.

---

### Q2. Design a bounded, growable buffer for analytics events in an SDK that runs inside many host apps.

**Answer**

Use an array-backed queue (circular buffer) with a small initial capacity that grows geometrically up to a hard cap set by a memory budget. Enqueue is O(1); flushing removes a batch from the head. When the cap is reached, apply an explicit policy: drop the oldest events, sample low-priority ones, or persist overflow to disk in compact form. Flush on size or time thresholds and on app background; after flushing, shrink back toward the initial capacity if the buffer stayed mostly empty, so the SDK doesn't permanently hold peak memory in the host app. Make it thread-safe with a single writer or a lock, expose metrics on drops and buffer size, and test with long offline periods.

---

### Q3. When would you replace a standard dynamic array with a different structure in a production mobile app?

**Answer**

When the access pattern fights it at a size where it matters. Frequent removal or insertion at the front → a deque. Frequent insertion in the middle of large ordered data → a balanced tree, a gap buffer (text editing), or an append-only log with an index. Large numeric data → primitive arrays to avoid boxing. Fixed "last N" windows → a ring buffer. Very large datasets → paging or a database cursor instead of an in-memory list. Small maps → array-based maps such as `ArrayMap` for memory. The default stays the dynamic array; replacements should be justified by measurement at realistic sizes.
