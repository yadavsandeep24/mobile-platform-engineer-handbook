# Volume 1 – Computer Science Foundations

> *"Every performance problem in a mobile app is, underneath, a question about memory, time, or both."*

Before data structures, algorithms, or system design, you need a working model of the machine your code runs on: where data lives, how fast each place is, how much work and memory an operation costs, and what happens when several things run at once. This volume builds that model from first principles and ties every idea to Android, iOS, Flutter, and React Native.

## Chapters

| Chapter | What you'll learn |
| ------- | ----------------- |
| [1. Memory Fundamentals](./01-memory-fundamentals/README.md) | What memory is, why RAM sits between the CPU and storage, and how mobile apps are limited by it |
| [2. CPU Cache](./02-cpu-cache/README.md) | Why caches exist, locality of reference, and why contiguous data is fast |
| [3. Stack vs Heap](./03-stack-vs-heap/README.md) | Call frames, heap allocation, garbage collection and ARC, and stack overflows |
| [4. Big O](./04-big-o/README.md) | Measuring how work grows with input size, and what Big O deliberately ignores |
| [5. Space Complexity](./05-space-complexity/README.md) | Input vs auxiliary space, peak memory vs allocation churn, and memory budgets on devices |
| [6. References](./06-references/README.md) | Values vs references, aliasing, copying, weak references, and leaks |
| [7. Concurrency Basics](./07-concurrency-basics/README.md) | Processes, threads, and coroutines; races, locks, and the main thread |

Each chapter comes with interview questions (18, with model answers), homework (5 exercises with solutions), a revision sheet, and a cheat sheet.

## How to Read This Volume

Read it in order: each chapter builds on the previous ones. Memory and the CPU cache explain *why* some code is fast; Big O and space complexity give you the vocabulary to *predict* it; references and concurrency explain the bugs that appear once real apps share data across objects and threads.

If one of the platform languages is new to you, read its primer in [Volume 0 – Languages](../00-languages/README.md) first. When you finish, continue with [Volume 2 – Data Structures](../02-data-structures/README.md).
