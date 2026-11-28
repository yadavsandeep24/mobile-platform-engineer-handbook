# Memory Fundamentals — Revision Sheet

## Remember These Concepts

* RAM is fast, temporary working memory; storage keeps data permanently but is ~1,000× slower.
* RAM exists to bridge the speed gap between the CPU and storage.
* Memory is a hierarchy: registers → cache → RAM → flash → network.
* Memory is byte-addressable; every byte has a unique address.
* Apps use virtual addresses; the MMU translates them in hardware. The OS is involved only on page faults.
* Random access enables direct retrieval; contiguous layout enables O(1) array indexing.
* Objects live on the heap and are reached through references; GC or ARC reclaims them.
* Mobile OSes cap app memory and kill processes under pressure — design for process death.
* Every data structure is a different way of organizing memory.

## Important Terms

| Term           | Meaning                                        |
| -------------- | ---------------------------------------------- |
| RAM            | Temporary memory used while a program executes |
| Storage        | Permanent data storage                         |
| Byte           | 8 bits; the smallest addressable unit          |
| Memory Address | Unique identifier of one byte of memory        |
| Word size      | Data/address width the CPU handles natively (64-bit on phones) |
| Virtual memory | Per-process address space mapped onto RAM in pages |
| MMU / TLB      | Hardware translating virtual → physical addresses / cache of translations |
| Page fault     | Access to a page that isn't mapped or resident; handled by the OS |
| Variable       | Programmer-friendly name used to access data   |
| Random Access  | Direct access to a memory location             |
| Volatile       | Data lost when power is removed (RAM)          |
| Contiguous     | Elements stored in adjacent memory locations   |
| GC / ARC       | Tracing garbage collection / automatic reference counting |
| Retain cycle   | Objects strongly referencing each other so ARC never frees them |
| Hermes         | React Native's JavaScript engine, with its own garbage-collected JS heap |
| JSI            | React Native interface letting JS hold direct references to native objects |
| lmkd / jetsam  | Android / iOS mechanisms that kill processes under memory pressure |
| Process death  | The OS kills the app; all in-memory state is lost |

## Key Formulas / Rules

```
Array index address   = Base + Index × ElementSize
Max addressable bytes = 2^(address bits)
Bitmap memory         = width × height × bytes per pixel
Model weights         = parameters × bits ÷ 8
```

## Related Chapters

* [02 – CPU Cache](../02-cpu-cache/README.md) — why O(1) RAM is an abstraction
* [03 – Stack vs Heap](../03-stack-vs-heap/README.md) — where values actually live
* [04 – Big O](../04-big-o/README.md) — formal time complexity
* [05 – Space Complexity](../05-space-complexity/README.md) — formal space analysis
