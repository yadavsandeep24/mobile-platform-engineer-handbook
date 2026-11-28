# Memory Fundamentals — Homework

## Exercise 1

Explain in your own words why computers need RAM at all, when they already have permanent storage. Use the memory hierarchy in your answer.

## Exercise 2

A phone has a 64-bit CPU. Explain what "byte-addressable" and "64-bit" each mean, and why a 32-bit process cannot use more than 4 GB of memory.

## Exercise 3

Describe what the hardware does when the CPU reads `student.name`, which is already in RAM. Which component translates the address, and when does the operating system get involved?

## Exercise 4

EduVerse shows a gallery of 50 lesson thumbnails, each displayed at 300 × 300 pixels. The original images are 3000 × 2000 pixels.

1. How much memory does one image use if decoded at full size as `ARGB_8888`?
2. How much does it use if decoded at display size?
3. What happens on a 3 GB phone if all 50 are decoded at full size, and what would you change?

## Exercise 5

PayFlow wants to keep merchant configuration in memory for the whole session, and also keep the last card number the user typed "so they don't have to type it again". Evaluate both ideas from a performance, memory, and security perspective. What would you recommend?

---

# Model Homework Answers

### Exercise 1

The CPU executes billions of instructions per second, while flash storage takes tens of microseconds to return data — tens of thousands of times slower. If the CPU worked directly from storage, it would spend almost all its time waiting. RAM sits between them in the memory hierarchy (registers → cache → RAM → flash → network): it is about 1,000× faster than flash but volatile and smaller. Data is loaded from storage into RAM once, then processed at memory speed.

---

### Exercise 2

Byte-addressable means every individual byte of memory has its own address. "64-bit" means the CPU naturally works with 64-bit values, including 64-bit addresses. A 32-bit address can only express 2³² different values, so it can only name 2³² bytes = 4 GB. A 64-bit address space is so large that the limit on a phone is physical RAM and OS policy, not the address size.

---

### Exercise 3

The CPU issues a load using a virtual address. The MMU, a hardware unit, translates it to a physical address — usually via the TLB, a small cache of recent translations. The CPU cache is checked: on a hit, the value arrives in a few cycles; on a miss, a 64-byte cache line is fetched from RAM (~100 ns). The OS is involved only if a page fault occurs — for example, the page has never been touched or has been compressed or dropped.

---

### Exercise 4

1. Full size: 3000 × 2000 × 4 bytes = 24,000,000 bytes ≈ **24 MB** per image.
2. Display size: 300 × 300 × 4 bytes = 360,000 bytes ≈ **0.36 MB** per image — about 67× less.
3. Fifty full-size images need ~1.2 GB. On a 3 GB phone shared with the OS and other apps, that will trigger heavy memory pressure, low-memory kills of other apps, and likely an OOM crash or termination of EduVerse itself. Fix: decode at display size (Coil/Glide do this automatically on Android; use `cacheWidth`/`cacheHeight` in Flutter), recycle views so only visible thumbnails are decoded, and use a bounded in-memory LRU image cache. At display size all 50 need only ~18 MB.

---

### Exercise 5

**Merchant configuration in memory — good idea, with limits.** It is small, read on every checkout, and not secret. Caching it for the session avoids network calls and speeds up checkout. Add a TTL so routing changes reach clients, a clear owner that releases it when the SDK shuts down, and a fallback to refetch after process death.

**Keeping the last card number — reject it.** A card number is sensitive cardholder data. Holding it in memory (especially as an immutable `String`) means it can show up in heap dumps, crash reports, or logs, and it expands PCI DSS scope. The memory saved is trivial; the risk is large. Instead, tokenize the card immediately, wipe the input buffer (`CharArray.fill('0')`), and offer "saved cards" through server-side tokens that the user explicitly opts into.
