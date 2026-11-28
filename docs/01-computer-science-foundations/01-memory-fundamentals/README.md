# Chapter 1 – Memory Fundamentals

> **Volume 1 – Computer Science Foundations**
>
> *"Every data structure is simply a different way of organizing memory."*

---

## 1. Introduction

Imagine you open **EduVerse**, an AI-powered learning platform, on your mobile phone.

Within seconds, the application displays:

* Your profile
* Today's timetable
* Assignment list
* Recently watched lessons
* Attendance summary
* AI study recommendations

Everything appears almost instantly.

Have you ever wondered where all this information exists while the application is running?

Many new developers answer:

> "In the database."

That answer is only partially correct.

A database stores data permanently, but a running application cannot process information directly from storage. Before the CPU can execute any operation, the required data must first be loaded into **Random Access Memory (RAM)**.

Memory is the computer's working area.

Every screen you see, every button you tap, every API response you receive, every image displayed, and every object created by your application exists in memory while the program is running.

Without memory, an application cannot:

* Execute business logic
* Display the user interface
* Process user interactions
* Perform calculations
* Handle network responses
* Run AI models
* Render animations

Whether you are building Android, iOS, Flutter, or React Native applications, payment SDKs, EdTech platforms, or AI-powered applications — every application depends on memory.

Understanding memory is the first step toward understanding Computer Science. Every concept that follows in this handbook — Arrays, Linked Lists, HashMaps, Trees, Graphs, and Algorithms — is built upon how data is stored and accessed in memory.

<!-- diagram: diagrams/01-ram-vs-storage.mmd -->
```mermaid
flowchart TB
    App["Running application"]

    subgraph RAM["RAM — temporary, fast"]
        direction TB
        R1["Active app state"]
        R2["UI data & objects"]
        R3["Session cache"]
        R4["Lost on power-off"]
    end

    subgraph Storage["Storage — permanent, slow"]
        direction TB
        S1["Database files"]
        S2["App binaries"]
        S3["User documents"]
        S4["Survives power-off"]
    end

    App -->|"reads / writes"| RAM
    App -->|"loads · saves"| Storage
    Storage -->|"load first"| RAM
    RAM -->|"only RAM feeds the CPU"| CPU["CPU"]
```

### Learning Objectives

After completing this chapter, you will be able to:

* Explain what memory is and why RAM exists between the CPU and storage.
* Describe the memory hierarchy and the rough speed of each level.
* Explain byte-addressable memory, word size, and virtual memory.
* Trace what the hardware does when the CPU reads or writes a value.
* Explain random access and why array indexing is O(1).
* Explain why mobile operating systems limit and reclaim app memory, and how apps should respond.
* Apply memory thinking to caching, images, sensitive data, and on-device AI.

---

## 2. Why Was RAM Invented?

### The Speed Gap

A CPU core executes billions of instructions per second. Each instruction needs data — an operand to add, a field to compare, the next instruction itself.

Permanent storage cannot keep up. Even modern phone flash storage takes tens of microseconds to return a block. In that time a CPU core could have executed **hundreds of thousands** of instructions.

Early computers felt this gap directly. Programs and data lived on punched cards, magnetic drums, or tape. The processor spent most of its time waiting.

The **stored-program** design described by John von Neumann in 1945 made the solution explicit: keep *both* instructions and data in a fast, directly addressable working memory next to the processor. Load them from slow storage once, then work on them at memory speed.

That working memory is what we call **RAM** today.

> **Clarification:** RAM is *volatile* — it needs power to hold data. That is the price of its speed. Storage is *non-volatile* but slow. Every computer, including your phone, uses both.

### The Memory Hierarchy

One fast memory is not enough either. Faster memory is more expensive per byte and must sit physically closer to the CPU, so it is smaller. Computers therefore stack several levels:

| Level | Typical size on a phone | Approximate latency | Who manages it |
| ----- | ----------------------- | ------------------: | -------------- |
| Registers | bytes | ~0.3 ns | Compiler |
| L1 / L2 / L3 cache | KB to a few MB | ~1–10 ns | Hardware |
| RAM (LPDDR) | 4–16 GB | ~100 ns | OS + runtime |
| Flash storage (UFS) | 64 GB–1 TB | ~50–100 µs | OS file system |
| Network | unbounded | ~20–500 ms | Your app |

> **Note:** Latencies are rough orders of magnitude and vary by device. The *ratios* are what matter: RAM is roughly 1,000× faster than flash, and flash is roughly 1,000× faster than a network round trip.

<!-- diagram: diagrams/22-memory-hierarchy.mmd -->
```mermaid
flowchart TB
    R["Registers<br/>bytes · ~0.3 ns"] --> L1["L1 / L2 cache<br/>KB–MB · ~1–10 ns"]
    L1 --> RAM["RAM<br/>4–16 GB on phones · ~100 ns"]
    RAM --> Flash["Flash storage<br/>64 GB–1 TB · ~50–100 µs"]
    Flash --> Net["Network<br/>unbounded · ~20–500 ms"]

    Fast["Faster · smaller · costlier per byte"]
    Slow["Slower · larger · cheaper per byte"]
    Fast -.-> R
    Slow -.-> Net
```

Mobile engineering decisions map directly onto this table. Caching an API response in RAM saves a network round trip. Caching a decoded image in RAM saves a flash read *and* a decode.

### Addresses Make RAM Useful

Fast memory only helps if the CPU can find what it needs instantly.

Imagine a warehouse containing one million boxes, each assigned a unique location code. A customer asks for **Box #752,481**. Because every box has an address, the worker goes directly to that location. The worker does not inspect every box from 1 to 752,481.

Computers solve the same problem using **memory addresses**. Every memory location receives a unique address. The CPU can then request any address directly.

This concept is known as **Random Access** — named in contrast to *sequential* media (such as magnetic tape), where data must be read in order.

> **Clarification:** Addresses enable *random access* — reaching any location in approximately the same time. *Organizing* data into indexes, hash tables, or sorted structures is a separate engineering layer built on top of addressable memory. See [§7 – Time Complexity](#7-time-complexity) and the [Arrays chapter](../../02-data-structures/01-arrays/README.md).

<!-- diagram: diagrams/02-why-memory-addresses.mmd -->
```mermaid
flowchart LR
    subgraph Without["Without addresses"]
        direction TB
        W1["Search every location"] --> W2["Inspect each value"]
        W2 --> W3["Find required data"]
        W3 --> WNote["Time grows with memory size"]
    end

    subgraph With["With addresses"]
        direction TB
        A1["Know target address"] --> A2["Read data at address"]
        A2 --> ANote["Same time, whatever the memory size"]
    end

    Without -.->|"addresses fix this"| With
```

<!-- diagram: diagrams/03-random-access.mmd -->
```mermaid
flowchart TB
    CPU["CPU needs address 1008"]

    subgraph MemBlock["RAM — addressable locations"]
        direction LR
        M1000["1000<br/>25"]
        M1004["1004<br/>72"]
        M1008["1008<br/>91"]
        M1012["1012<br/>48"]
    end

    CPU -->|"read 1008"| M1008
    M1008 -.->|"returns 91"| CPU

    Note["1000 and 1004 are never visited<br/>any address takes about the same time"]
    MemBlock -.- Note
```

---

## 3. Problem Statement

Every software application faces the same challenge:

> **How can data be stored and retrieved efficiently while the application is running?**

Consider two applications used throughout this handbook.

### EduVerse

When a student logs in, the application loads student profile, attendance, assignments, timetable, course progress, and recently watched lessons. This information is stored in memory while the application is running so that screens can respond immediately.

Many students use entry-level phones with 2–4 GB of RAM, shared with the OS and every other app. EduVerse cannot simply keep everything in memory.

### PayFlow

When a customer opens the checkout page, the application loads merchant configuration, payment methods, theme configuration, gateway routing rules, and UPI settings. Keeping this information in memory allows checkout operations to execute quickly without repeatedly accessing permanent storage.

PayFlow also handles card numbers. *How long* sensitive data stays in memory is a security question, not only a performance one.

### Engineering Challenge

| Application     | Data Stored in Memory                               |
| --------------- | --------------------------------------------------- |
| Messaging App   | Conversations, contacts, images                     |
| Video Streaming | Video buffers, subtitles, playback state            |
| FinTech App     | Merchant configuration, payment state, session data |
| EdTech App      | Lessons, quizzes, attendance, progress              |
| AI Assistant    | Model weights, KV cache, conversation history       |

Engineers must decide:

* How should data be organized?
* How can it be accessed quickly?
* How much memory can each feature use before the OS steps in?
* What must survive if the OS kills the process?
* How long should sensitive data stay in memory?

These questions eventually lead to the design of data structures, algorithms, and modern software architecture.

---

## 4. Internal Working

Now that we understand why memory exists, let's see what actually happens inside a computer when a program accesses data.

For understanding memory, we focus on four parts:

| Component  | Responsibility                                  |
| ---------- | ----------------------------------------------- |
| CPU        | Executes instructions and performs calculations |
| RAM        | Stores data currently being used                |
| Storage    | Permanently stores data and applications        |
| Interconnect / System Bus | Moves addresses and data between components |

Think of these components as a team: the CPU is the worker, RAM is the worker's desk, Storage is the filing cabinet, and the bus is the hallway connecting everything.

On a phone, the CPU, caches, GPU, and memory controller sit on one **System-on-Chip (SoC)**. RAM is a separate LPDDR chip stacked on or beside it. Storage transfers data into RAM using **DMA** (Direct Memory Access), so the CPU does not copy every byte itself.

<!-- diagram: diagrams/04-computer-components.mmd -->
```mermaid
flowchart TB
    subgraph SoC["Phone System-on-Chip — simplified"]
        direction TB
        CPU["CPU cores + caches<br/>execute instructions"]
        Bus["Interconnect / bus<br/>moves addresses + data"]
        MC["Memory controller"]
        CPU <--> Bus
        Bus <--> MC
    end

    RAM["RAM — LPDDR<br/>the worker's desk"]
    Storage["Flash — UFS / NVMe<br/>the filing cabinet"]

    MC <-->|"read / write"| RAM
    Storage <-->|"DMA block transfers"| Bus
```

### The Journey of Data

Suppose a student opens EduVerse and the application needs to display the student's profile.

<!-- diagram: diagrams/05-data-journey.mmd -->
```mermaid
flowchart TD
    A["User opens EduVerse"] --> B["Application starts"]
    B --> C["Fetch student data<br/>from storage or network"]
    C --> D["Load data into RAM"]
    D --> E["CPU processes data<br/>from RAM"]
    E --> F["Render user interface"]

    Note["The CPU never works directly<br/>on storage or network data"]
    C -.- Note
```

Notice that the CPU never processes data directly from permanent storage or the network. It always works with data that has already been loaded into memory.

### Reading Data from Memory

Imagine the CPU needs the student's name, and the profile is already in RAM.

Your program uses **virtual addresses** (see [§5](#virtual-memory)). The hardware does three things on every load:

1. **Translate.** The **MMU** (Memory Management Unit) converts the virtual address to a physical RAM address. It first checks the **TLB** (Translation Lookaside Buffer), a tiny cache of recent translations.
2. **Check the cache.** The CPU cache is searched for that physical address. A **cache hit** returns the value in a few cycles.
3. **Go to RAM on a miss.** On a **cache miss**, a whole 64-byte *cache line* is fetched from RAM — roughly 100 ns — and the value is delivered to a register.

The operating system is **not** involved in this normal path. It steps in only on a **page fault**: when the page is not mapped yet, or has been moved out of RAM.

<!-- diagram: diagrams/06-cpu-read-memory.mmd -->
```mermaid
sequenceDiagram
    participant CPU as CPU core
    participant MMU as MMU + TLB
    participant Cache as Cache
    participant RAM as RAM
    participant OS as OS

    CPU->>MMU: load virtual addr X
    MMU->>Cache: physical addr
    alt cache hit
        Cache-->>CPU: value (~1 ns)
    else cache miss
        Cache->>RAM: fetch 64-byte line
        RAM-->>Cache: line
        Cache-->>CPU: value (~100 ns)
    end
    Note over MMU,OS: OS runs only on a page fault
```

> **Simplified model:** Cache levels, line sizes, and coherence between cores are covered in [Ch. 02 – CPU Cache](../02-cpu-cache/README.md).

### Writing Data to Memory

Suppose the student updates their profile picture. The application:

1. Receives the new image.
2. Stores the image data in memory.
3. Updates the application's objects.
4. Refreshes the user interface.
5. Saves the updated information to permanent storage if required.

Memory acts as the application's temporary workspace before changes are persisted.

<!-- diagram: diagrams/07-cpu-write-memory.mmd -->
```mermaid
flowchart TD
    A["Receive new data<br/>e.g. profile image"] --> B["Store bytes in RAM"]
    B --> C["Update in-memory objects"]
    C --> D["Refresh user interface"]
    D --> E{"Persist?"}
    E -->|Yes| F["Write to storage / API<br/>permanent copy"]
    E -->|No| G["Keep in RAM only<br/>lost when app ends"]
```

---

## 5. Memory Representation

### Bytes, Addresses, and Words

Memory is a long sequence of **bytes**. A byte is 8 **bits**, and each bit is a 0 or a 1.

Modern memory is **byte-addressable**: every single byte has its own address.

| Unit | Size | Example |
| ---- | ---- | ------- |
| Bit | 0 or 1 | One flag |
| Byte | 8 bits | One ASCII character |
| `Int` (Kotlin/Java) | 4 bytes | A student's marks |
| `Long` / `Double` | 8 bytes | A timestamp, an amount in paise |
| Reference / pointer | 4–8 bytes | Address of an object |

A CPU's **word size** is the amount of data it naturally handles in one step, and also the size of an address. Every current phone CPU is **64-bit**:

* A 32-bit address can name 2³² bytes = 4 GB. That is why old 32-bit systems could not use more than 4 GB per process.
* A 64-bit address can name far more memory than any phone will ever have.

> **Note:** The JVM and ART often store references in 32 bits even on 64-bit CPUs ("compressed references") to save memory. Sizes above are typical, not guaranteed.

| Memory Address | Value |
| -------------: | ----: |
|           1000 |    25 |
|           1004 |    72 |
|           1008 |    91 |
|           1012 |    48 |

> **Byte alignment:** Addresses increase by 4 because each value is a 4-byte integer occupying bytes 1000–1003, 1004–1007, and so on. CPUs read aligned values (an address divisible by the value's size) most efficiently, so runtimes lay out fields on aligned boundaries.

<!-- diagram: diagrams/08-memory-address-layout.mmd -->
```mermaid
flowchart LR
    subgraph Memory["Linear Memory Layout"]
        direction LR
        A1000["Address 1000<br/>Value: 25"]
        A1004["Address 1004<br/>Value: 72"]
        A1008["Address 1008<br/>Value: 91"]
        A1012["Address 1012<br/>Value: 48"]
    end

    CPU["CPU"] -->|"direct lookup<br/>address 1008"| A1008
    A1008 -->|"returns 91"| CPU

    Legend["Each location = unique address + stored value"]
    Memory -.-> Legend
```

### Virtual Memory

Your app never sees physical RAM addresses. Each process gets its own **virtual address space**.

* Memory is divided into fixed-size **pages** — 4 KB on most Android devices (newer devices are moving to 16 KB), 16 KB on iOS.
* A **page table**, maintained by the OS, maps each virtual page to a physical page.
* The MMU uses the page table (via the TLB) on every access, as shown in [§4](#reading-data-from-memory).

Virtual memory gives each app three things:

| Benefit | Why it matters on mobile |
| ------- | ------------------------ |
| Isolation | A banking app cannot read another app's memory |
| Simplicity | Every app sees a clean, contiguous address space |
| Flexibility | The OS can map files directly into memory (`mmap`) and load pages lazily |

> **Clarification:** Desktops can "swap" idle pages to disk. Phones mostly don't, because writing to flash constantly wears it out and is slow. Android compresses idle pages in RAM (zRAM) and iOS uses memory compression. When that is not enough, the OS **kills processes** instead. See [§8](#why-memory-is-scarce-on-mobile).

### Variables and Memory

Consider the following Kotlin code:

```kotlin
val age = 25
```

The variable `age` provides a meaningful name. Internally, the compiler and runtime decide where the value actually lives.

<!-- diagram: diagrams/09-variable-memory-mapping.mmd -->
```mermaid
flowchart TB
    Code["Source code<br/>val age = 25"] --> Var["Variable name<br/>age"]
    Var --> Addr["Location<br/>register, stack slot, or address 1000"]
    Addr --> Val["Stored value<br/>25"]

    Runtime["Compiler / runtime<br/>decides where the value lives"]
    Runtime -.-> Addr

    Note["Developers use names · hardware uses locations"]
    Val -.-> Note
```

> **Note:** On the JVM, a local primitive like `age` usually lives in a CPU register or a stack slot — and the compiler may replace a constant with its value entirely. The address model illustrates the concept. See [Ch. 03 – Stack vs Heap](../03-stack-vs-heap/README.md) for where values actually live.

### Why Contiguous Memory Matters

Arrays store elements in adjacent memory locations:

| Address | Value |
| ------: | ----: |
|    2000 |    10 |
|    2004 |    20 |
|    2008 |    30 |
|    2012 |    40 |

Because each element occupies a predictable amount of memory, the CPU can calculate the address of any element directly:

```
Address = Base Address + (Index × Element Size)
Address = 2000 + (2 × 4) = 2008   // index 2
```

<!-- diagram: diagrams/10-contiguous-memory-array.mmd -->
```mermaid
flowchart TB
    CPU["CPU requests index 2"] --> Formula["Address = Base + Index × Size<br/>2000 + 2 × 4 = 2008"]

    subgraph Array["Int array · base 2000 · 4 bytes each"]
        direction LR
        I0["[0]<br/>2000<br/>10"]
        I1["[1]<br/>2004<br/>20"]
        I2["[2]<br/>2008<br/>30"]
        I3["[3]<br/>2012<br/>40"]
    end

    Formula -->|"O(1) — no scanning"| I2
```

This calculation explains why arrays provide constant-time index access. We'll explore this in the [Arrays chapter](../../02-data-structures/01-arrays/README.md).

---

## 6. Step-by-Step Execution

Let's follow one object through its whole life. This is what happens thousands of times per second in a real app.

```kotlin
data class Student(val id: Int, val name: String, val attendance: Double)

fun showTopStudent() {
    val student = Student(101, "Rahul", 92.5)
    println(student.name)
}   // student goes out of scope here
```

**Step 1:** `showTopStudent()` is called. The runtime creates a **stack frame** for its local variables.

**Step 2:** `Student(101, "Rahul", 92.5)` asks the runtime for memory. ART/JVM reserves enough bytes on the **managed heap** for an object header plus the three fields — usually just by bumping a pointer, which is very fast.

**Step 3:** The constructor writes the field values into those bytes — conceptually at heap address `0x7A10`. `name` is itself a reference to a `String` object elsewhere on the heap.

**Step 4:** The local variable `student` stores the **reference** `0x7A10`, not the object itself.

**Step 5:** `student.name` follows the reference: load from `0x7A10` + the offset of the `name` field, then follow *that* reference to the String's characters.

**Step 6:** The function returns. Its stack frame disappears, so nothing references `0x7A10` anymore.

**Step 7:** At some later point the **garbage collector** finds the object unreachable and reclaims its bytes for new objects.

<!-- diagram: diagrams/11-object-allocation-lifecycle.mmd -->
```mermaid
flowchart TD
    S1["Step 1 · Call Student(101, Rahul, 92.5)"] --> S2["Step 2 · Runtime reserves bytes<br/>on the managed heap"]
    S2 --> S3["Step 3 · Header + fields written<br/>at heap address 0x7A10"]
    S3 --> S4["Step 4 · Local variable student<br/>stores the reference 0x7A10"]
    S4 --> S5["Step 5 · Reads follow the reference<br/>student.name → load at 0x7A10 + offset"]
    S5 --> S6["Step 6 · Function returns<br/>no references remain"]
    S6 --> S7["Step 7 · GC finds object unreachable<br/>and reclaims its bytes"]

    S3 -.-> Mem["Heap 0x7A10 → header · id · name ref · attendance"]
```

The same lifecycle applies to lists, images, payment requests, and AI tensors — the only differences are size and how long references keep them alive.

---

## 7. Time Complexity

The way data is organized in memory directly affects how quickly it can be accessed. Before learning [Big O notation](../04-big-o/README.md) in detail, understand two fundamental ideas.

### Case 1 – You Know the Memory Address

Suppose the CPU already knows the required value is at address **2008**:

1. Request address **2008**.
2. Read the value.
3. Continue execution.

Whether RAM stores 10 values or 10 million values, accessing a known address requires the same number of steps — **O(1)** constant time. The work does not depend on how much data exists.

> **Real hardware caveat:** Cache misses, TLB misses, and page faults make real latency vary by 100× or more. O(1) means "a constant number of steps", not "always equally fast". See [Ch. 02 – CPU Cache](../02-cpu-cache/README.md).

<!-- diagram: diagrams/12-time-complexity-o1.mmd -->
```mermaid
flowchart LR
    CPU["CPU"] -->|"1. Request address 2008"| RAM["RAM<br/>10M locations"]
    RAM -->|"2. Return value"| CPU
    CPU -->|"3. Continue execution"| Done["Done"]

    Scale["10 values or 10 million values<br/>~same number of steps"]
    RAM -.-> Scale

    Badge["Time Complexity: O(1)"]
    Done -.-> Badge
```

### Case 2 – You Don't Know Where the Data Is

To find student **Rahul** without knowing his record's location, you may inspect each record sequentially — **O(n)** linear time. With n records, the worst case checks all n, so work grows in direct proportion to the data.

<!-- diagram: diagrams/13-time-complexity-on.mmd -->
```mermaid
flowchart TD
    Start["Find student Rahul<br/>location unknown"] --> R1["Check record 1 · Amit"]
    R1 -->|not match| R2["Check record 2 · Priya"]
    R2 -->|not match| R3["Check record 3 · Neha"]
    R3 -->|not match| R4["Check record 4 · Rahul ✓"]
    R4 --> Found["Return result"]

    Worst["Worst case: inspect all n records"]
    Start -.-> Worst

    Badge["Time Complexity: O(n)"]
    Found -.-> Badge
```

### Why This Matters

| Operation                        | Complexity | Reason              |
| -------------------------------- | ---------: | ------------------- |
| Read a known memory address      |       O(1) | Direct access       |
| Search an unsorted collection    |       O(n) | Sequential search   |
| Access an array element by index |       O(1) | Address calculation |
| Find an object without an index  |       O(n) | Sequential lookup   |

If EduVerse stores one million students and every login searches every record, the application becomes slow. Engineers design data structures — Arrays, HashMaps, Trees, Tries — that turn "search for it" into "compute where it is".

<!-- diagram: diagrams/19-memory-organization-data-structures.mmd -->
```mermaid
flowchart TB
    Org{"How is data<br/>organized in memory?"}

    Org -->|"contiguous"| Array["Array<br/>O(1) by index"]
    Org -->|"hash → bucket"| HashMap["HashMap<br/>O(1) average lookup"]
    Org -->|"linked nodes"| LinkedList["Linked list<br/>O(1) insert at a known node"]
    Org -->|"sorted hierarchy"| Tree["Balanced tree<br/>O(log n) search"]
    Org -->|"no organization"| Linear["Unsorted list<br/>O(n) search"]
```

---

## 8. Space Complexity

While Time Complexity measures **how long** an operation takes, [Space Complexity](../05-space-complexity/README.md) measures **how much additional memory** an algorithm requires.

### Example

Both approaches find the student with the best attendance.

**Approach 1 — Single pass (O(1) extra space, O(n) time):**

```kotlin
fun topByAttendance(students: List<Student>): Student? =
    students.maxByOrNull { it.attendance }  // tracks the best so far; returns null for an empty list
```

**Approach 2 — Sort a copy (O(n) extra space, O(n log n) time):**

```kotlin
fun topByAttendanceSorted(students: List<Student>): Student? =
    students.sortedByDescending { it.attendance }  // allocates a full new sorted list
        .firstOrNull()
```

Approach 2 gives the same answer but allocates a second list of n references and does more work. On a list of 100,000 students that is hundreds of kilobytes of garbage per call.

<!-- diagram: diagrams/14-space-complexity-comparison.mmd -->
```mermaid
flowchart TB
    subgraph Approach1["Approach 1 — Single pass"]
        direction TB
        L1["Existing list in memory"]
        L1 --> S1["maxByOrNull: track best so far"]
        S1 --> R1["No second list allocated<br/>Extra space: O(1) · Time: O(n)"]
    end

    subgraph Approach2["Approach 2 — Sort a copy"]
        direction TB
        L2["Original list in memory"]
        L2 --> C2["sortedByDescending: allocates a new sorted list"]
        C2 --> R2["Second full list allocated<br/>Extra space: O(n) · Time: O(n log n)"]
    end

    Mobile["Mobile devices: limited RAM<br/>prefer O(1) extra space when possible"]
    Approach1 -.-> Mobile
```

| Complexity | Meaning                               |
| ---------- | ------------------------------------- |
| O(1)       | Constant extra memory                 |
| O(n)       | Memory grows linearly with input size |
| O(n²)      | Memory grows quadratically            |

### Why Memory Is Scarce on Mobile

A phone may have 8 GB of RAM, but your app does not get 8 GB. Mobile operating systems enforce two separate limits.

**1. A per-app limit.**

| Platform | Limit | What happens when exceeded |
| -------- | ----- | -------------------------- |
| Android | Each app's Java/Kotlin heap is capped (query `ActivityManager.getMemoryClass()`; often a few hundred MB). `android:largeHeap` raises it but should be a last resort. | `OutOfMemoryError` crash |
| iOS | Each app has a memory-footprint limit that depends on the device. | App is terminated by **jetsam** |

> **Note:** On Android 8.0+, bitmap pixel data lives in native memory, not the Java heap — so it does not count toward `getMemoryClass()`, but it still counts toward the device's total RAM and the kill decisions below.

**2. Device-wide memory pressure.** All apps share the same physical RAM. When free memory runs low:

1. The OS warns apps — `onTrimMemory()` on Android, `didReceiveMemoryWarning` / `UIApplication.didReceiveMemoryWarningNotification` on iOS.
2. Apps are expected to drop caches.
3. If that is not enough, the OS **kills processes** — Android's low-memory killer (`lmkd`) or iOS's jetsam. Background apps go first, but a foreground app using too much can be killed too.

When a process is killed, **all in-memory state is lost**. The user comes back to an app that must restore itself from saved state, disk, or the server. This is called **process death**, and every production app must handle it.

<!-- diagram: diagrams/23-mobile-memory-pressure.mmd -->
```mermaid
flowchart TD
    Normal["Plenty of free RAM"] --> Pressure["Free RAM drops<br/>other apps · camera · large images"]
    Pressure --> Warn["OS warns the app<br/>Android onTrimMemory · iOS didReceiveMemoryWarning"]
    Warn --> Release{"App releases caches?"}
    Release -->|Yes| Normal
    Release -->|No| Kill["OS kills a process<br/>Android lmkd · iOS jetsam"]
    Kill --> Death["Process death<br/>all in-memory state lost"]
    Death --> Restore["Next launch must restore<br/>from SavedStateHandle · disk · server"]

    Heap["Separate hard limit: per-app heap cap<br/>exceeding it → OutOfMemoryError"]
    Pressure -.-> Heap
```

> **Fast software is not enough. Efficient software is equally important.**

---

## 9. Advantages and Risks

Understanding memory provides practical benefits and helps avoid costly mistakes.

**Benefits:**

* Better data structure decisions grounded in how data lives in RAM
* Easier debugging of lifetime, reference, and leak bugs
* Improved mobile performance — startup time, scrolling, battery life
* Stronger system design skills — caching, indexing, pooling, buffering
* Stronger interview performance on arrays, linked lists, hash maps, stacks, queues, and trees

**Risks of poor management:**

* **Excessive allocations** — unnecessary objects increase GC work and can cause frame drops.
* **Memory leaks** — stale references, listeners, static caches, and retain cycles prevent reclamation (especially on Android and iOS).
* **Unnecessary copies** — duplicating large collections wastes RAM and CPU.
* **Oversized images** — decoding a photo at full resolution for a thumbnail is the most common cause of mobile OOM crashes.
* **Ignoring process death** — state held only in memory is silently lost when the OS kills the app.
* **Sensitive data lingering** — card numbers or tokens left in memory, logs, or crash reports.

<!-- diagram: diagrams/15-memory-leak.mmd -->
```mermaid
flowchart TB
    App["Screen closes<br/>drops its reference"] -.->|"no longer uses"| Obj["Object in RAM"]
    Ref["Forgotten reference<br/>listener · static cache · retain cycle"] -->|"still points to"| Obj
    GC["GC / ARC"] -.->|"sees it as reachable<br/>cannot reclaim"| Obj
    Obj --> Leak["Memory leak<br/>RAM usage grows over time"]
    Leak --> Symptoms["Slower app · more GC work<br/>OS may kill the process"]
```

---

## Part II — Platform Examples

---

## 10. Kotlin Example

```kotlin
data class Student(
    val id: Int,
    val name: String,
    val attendance: Double
)

fun main() {
    val student = Student(
        id = 101,
        name = "Rahul",
        attendance = 92.5
    )
    println(student)
}
```

When this program executes:

1. The JVM (or ART on Android) starts the application.
2. Memory is allocated for the `Student` object on the managed heap.
3. The object's fields are written into that memory; `name` is a reference to a separate `String` object.
4. The variable `student` holds a **reference** to the object.
5. The garbage collector reclaims the memory once the object is no longer reachable.

<!-- diagram: diagrams/16-object-reference-model.mmd -->
```mermaid
flowchart TB
    subgraph Stack["Stack / Local Frame"]
        Ref["Variable: student<br/>holds reference"]
    end

    subgraph Heap["Managed Heap — JVM / ART"]
        Obj["Student object<br/>id: 101<br/>name: Rahul<br/>attendance: 92.5"]
    end

    Ref -->|"points to"| Obj
    GC["Garbage Collector"] -.->|"reclaims when unreachable"| Obj

    Note["Dart and Hermes also use tracing GC<br/>Swift uses ARC reference counting"]
    Heap -.-> Note
```

---

## 11. Dart Example

```dart
class Student {
  final int id;
  final String name;
  final double attendance;

  const Student(this.id, this.name, this.attendance);
}

void main() {
  final student = Student(101, 'Rahul', 92.5);
  print(student.name);
}
```

The Dart VM allocates heap memory for the `Student` object, and the variable `student` holds a reference to it. The fundamental model matches Kotlin, with a few Dart-specific details:

* **Small integers are not heap objects.** The VM stores them directly inside the reference ("Smi" — small integer), so `id` costs no extra allocation.
* **Generational GC.** New objects go into a small *new space* that is collected very quickly. Objects that survive are moved to *old space*. Flutter creates many short-lived widgets per frame, and this design keeps that cheap.
* **`const` objects are shared.** `const Student(1, 'A', 90)` written twice produces one canonical instance, which is why Flutter encourages `const` widgets.

---

## 12. Android Example

Imagine EduVerse displaying a student list on Android:

```kotlin
class StudentViewModel(
    private val repository: StudentRepository
) : ViewModel() {

    private val _students = MutableStateFlow<List<Student>>(emptyList())
    val students: StateFlow<List<Student>> = _students.asStateFlow()

    fun loadStudents() {
        viewModelScope.launch {
            _students.value = repository.getStudents() // objects live in RAM
        }
    }
}
```

When the API response arrives, JSON is converted into Kotlin objects on the heap.

* The **`ViewModel`** survives configuration changes such as screen rotation, so the list (held in its `StateFlow`) is not reloaded.
* The `ViewModel` does **not** survive process death. Small UI state that must survive (a selected filter, a scroll position) belongs in `SavedStateHandle`. The list itself is reloaded from Room or the network.
* `RecyclerView` / `LazyColumn` read from this in-memory list on every scroll — not from the network.

<!-- diagram: diagrams/20-mobile-app-memory-lifecycle.mmd -->
```mermaid
flowchart TD
    Launch["App launch"] --> Create["Create objects<br/>API responses · ViewModels · UI models"]
    Create --> Active["Objects live in RAM<br/>screens read from memory"]
    Active --> Release{"Still referenced?"}
    Release -->|Yes| Active
    Release -->|No| Reclaim["GC / ARC reclaims memory"]
    Active -->|"OS kills process"| Death["Process death<br/>all objects lost at once"]

    Risk["Leaks keep objects referenced forever"]
    Release -.- Risk
```

**Images dominate memory.** A full-screen 1080 × 2400 image decoded as `ARGB_8888` uses 4 bytes per pixel:

```
1080 × 2400 × 4 bytes ≈ 10 MB
```

Showing it in a 200 × 200 dp thumbnail at full resolution wastes almost all of that. Image libraries such as **Coil** and **Glide** decode at the target view size and keep an in-memory LRU cache sized to a fraction of available memory.

**Tools:** Android Studio Memory Profiler (heap dumps, allocation tracking) and **LeakCanary** (detects leaked Activities, Fragments, and ViewModels in debug builds).

---

## 13. Flutter Example

```dart
class CourseNotifier extends ChangeNotifier {
  CourseNotifier(this._api);

  final CourseApi _api;
  List<Course> _courses = const [];
  Object? _error;

  List<Course> get courses => _courses;
  Object? get error => _error;

  Future<void> loadCourses() async {
    try {
      _courses = await _api.fetchCourses(); // objects stored in RAM
      _error = null;
    } catch (e) {
      _error = e;
    }
    notifyListeners(); // widgets rebuild from memory, not from the network
  }
}
```

Course objects remain in the `CourseNotifier` while the student navigates the dashboard. Riverpod or Provider scopes control how long that state lives — scope it to the screens that need it so it can be released afterwards.

**Images in Flutter.** Flutter keeps decoded images in a global `ImageCache` (by default up to 1,000 images or 100 MB). Two habits keep it under control:

* Pass `cacheWidth` / `cacheHeight` to `Image.network` / `Image.asset` so images are decoded at display size, not full resolution.
* Lower `PaintingBinding.instance.imageCache.maximumSizeBytes` on low-RAM devices.

**Tools:** Flutter DevTools Memory view (heap snapshots, allocation tracing).

---

## 14. iOS Example

Swift has two kinds of types:

* **Value types** (`struct`, `enum`) are copied on assignment. Swift's standard collections (`Array`, `Dictionary`) use *copy-on-write*, so copies are cheap until one of them is modified.
* **Reference types** (`class`) live on the heap and are shared through references. Their lifetime is managed by **ARC** (Automatic Reference Counting): each object counts its strong references and is freed the moment the count reaches zero.

ARC is deterministic and has no GC pauses, but it cannot free **retain cycles** — two objects holding strong references to each other.

```swift
final class ProfileViewModel {
    var onUpdate: (() -> Void)?
    private(set) var name = ""

    func bind() {
        // ❌ Leak: the closure strongly captures self, and self strongly owns the closure.
        // onUpdate = { print(self.name) }

        // ✅ Fix: capture self weakly.
        onUpdate = { [weak self] in
            guard let self else { return }
            print(self.name)
        }
    }
}
```

<!-- diagram: diagrams/24-retain-cycle.mmd -->
```mermaid
flowchart LR
    subgraph Leak["Leak — strong capture"]
        VM1["ProfileViewModel"] -->|"strong: onUpdate closure"| C1["Closure"]
        C1 -->|"strong: captures self"| VM1
    end

    subgraph Fixed["Fixed — weak capture"]
        VM2["ProfileViewModel"] -->|"strong: onUpdate closure"| C2["Closure"]
        C2 -.->|"weak self"| VM2
    end

    Note["ARC frees an object only when its strong count reaches 0"]
    Leak -.-> Note
```

If an iOS app exceeds its memory limit, **jetsam** terminates it with no crash log in the usual sense — it shows up as a jetsam event. `os_proc_available_memory()` (iOS 13+) tells the app how much headroom remains.

**Tools:** Xcode Memory Graph Debugger (finds cycles visually) and Instruments (Allocations, Leaks).

---

## 15. React Native Example

React Native apps run in **one process with two heaps**:

* The **JS heap**, managed by the **Hermes** engine (the default since React Native 0.70). React state, props, API responses, and closures live here, and Hermes reclaims them with its own garbage collector.
* The **native heap**: views, decoded images, and native modules live in Java/Kotlin (ART) or Objective-C/Swift (ARC) memory, plus C++.

Both heaps count against the **same** per-app limit and the same low-memory killer decisions as any other app (see [§8](#why-memory-is-scarce-on-mobile)).

```tsx
function AttendanceScreen({ classId }: { classId: string }) {
  const [students, setStudents] = useState<Student[]>([]);

  useEffect(() => {
    const controller = new AbortController();
    fetchStudents(classId, controller.signal)      // response objects live in the JS heap
      .then(setStudents)
      .catch(() => {});                            // aborted or failed: keep previous state

    const sub = attendanceSocket.subscribe(classId, update =>
      setStudents(prev => applyUpdate(prev, update)),
    );

    return () => {                                 // cleanup on unmount: no leaked socket listener,
      controller.abort();                          // no setState after the screen is gone
      sub.unsubscribe();
    };
  }, [classId]);

  return (
    <FlatList                                      // virtualized: only rows near the viewport are mounted
      data={students}
      keyExtractor={s => s.id}
      renderItem={({ item }) => <StudentRow student={item} />}
      windowSize={5}
    />
  );
}
```

What happens in memory:

* The fetched list lives in the JS heap. The `FlatList` creates native views only for rows near the screen and recycles the rest, so 2,000 students don't become 2,000 native views.
* The `useEffect` cleanup matters. A subscription that is never removed keeps its closure — and the `students` array it captured — reachable forever. That is the most common React Native leak.
* With the **New Architecture** (default since React Native 0.76), JavaScript talks to native code through **JSI**, holding direct references to native objects. The old *bridge* serialized every message to JSON, so data was copied into both heaps.
* Images are decoded in **native** memory, not the JS heap. The same rule as Android and iOS applies: request images at display size and use a library with a bounded memory cache.

<!-- diagram: diagrams/26-react-native-memory.mmd -->
```mermaid
flowchart TB
    subgraph Process["One app process · one OS memory limit"]
        direction TB
        subgraph JS["JS heap — Hermes GC"]
            State["React state · props<br/>API responses · closures"]
        end
        subgraph Native["Native heap — ART / ARC + C++"]
            direction LR
            Views["Native views"]
            Images["Decoded images"]
            Modules["Native modules"]
        end
        State <-->|"JSI: direct references<br/>old bridge: JSON copies"| Modules
        State -->|"render via Fabric"| Views
    end
```

**Tools:** React Native DevTools / Chrome DevTools (Hermes heap snapshots) for the JS heap, plus Android Studio Memory Profiler or Xcode Instruments for the native heap. A leak can hide in either.

---

## 16. FinTech Example

### Session Cache

When a merchant initializes **PayFlow**, the SDK downloads merchant configuration, payment methods, branding, feature flags, and routing configuration. Instead of re-downloading before every payment, the SDK keeps this data in memory for the session — faster checkout, fewer network requests, better UX, reduced server load.

<!-- diagram: diagrams/17-in-memory-session-cache.mmd -->
```mermaid
flowchart TB
    subgraph EduVerse["EduVerse — Active Session RAM"]
        E1["Student profile"]
        E2["Course progress"]
        E3["Assignments"]
        E4["Timetable"]
    end

    subgraph PayFlow["PayFlow SDK — Active Session RAM"]
        P1["Merchant config"]
        P2["Payment methods"]
        P3["Routing rules"]
        P4["UPI settings"]
    end

    Network["Network / Storage"] -->|"fetch once at session start"| EduVerse
    Network -->|"fetch once at SDK init"| PayFlow

    EduVerse --> UI1["Fast screen navigation"]
    PayFlow --> UI2["Fast checkout"]

    Note["Avoid repeated network calls while session is active"]
    PayFlow -.-> Note
```

The cache needs rules: a TTL so routing changes reach clients, a size cap, and a clear owner that releases it when the SDK is torn down. Because an SDK runs inside *someone else's app*, its memory use counts against the host app's limits.

### Sensitive Data in Memory

Card numbers (PANs) and CVVs are the opposite of cache data: they should stay in memory for the **shortest possible time**. PCI DSS treats cardholder data as something to minimize and protect, and the easiest way to comply is for the app never to hold it longer than needed.

```kotlin
fun submitCard(cardNumber: CharArray, api: TokenizationApi): CardToken {
    try {
        return api.tokenize(cardNumber) // sent over TLS; server returns a token
    } finally {
        cardNumber.fill('0')            // wipe the buffer — the PAN is no longer in RAM
    }
}
```

* Prefer `CharArray` / `ByteArray` over `String`. Strings are immutable, so they cannot be wiped, and copies may linger on the heap until the GC runs.
* Never log, cache, or include card data in crash reports or analytics.
* Better still, use hosted or secure input fields so the card number goes straight to the tokenization service and the app only ever sees a token.

<!-- diagram: diagrams/25-sensitive-data-lifetime.mmd -->
```mermaid
flowchart TB
    Input["Card number typed<br/>into secure field"] --> Buf["CharArray buffer in RAM"]
    Buf --> Tok["Send over TLS<br/>to tokenization API"]
    Tok --> Token["Receive token<br/>safe to cache"]
    Tok --> Wipe["Overwrite buffer<br/>with zeros"]

    Bad["Never: String copies · logs<br/>crash reports · long-lived caches"]
    Buf -.- Bad
```

---

## 17. EdTech Example

When a student opens EduVerse, the application loads the current course, lesson progress, quiz state, and recently viewed lessons into RAM. Screens open faster, scrolling stays smooth, and previously loaded information is reused during navigation.

On a 3 GB phone, EduVerse needs a **memory budget** rather than "cache everything":

| Data | Where it lives | Why |
| ---- | -------------- | --- |
| Current screen state | RAM | Needed every frame |
| Recent lessons list | RAM, capped LRU | Fast back-navigation |
| Downloaded videos and PDFs | Flash storage | Too large for RAM; streamed in chunks |
| Video playback | Small RAM buffer of a few seconds | The player reads ahead, not the whole file |
| In-progress quiz answers | RAM **and** saved to disk after each answer | Must survive process death mid-quiz |

That last row matters. If a student switches to WhatsApp during a quiz and the OS kills EduVerse, answers kept only in memory are lost. Saving each answer to Room or SQLite as it is entered prevents this.

---

## 18. AI Example

When EduVerse's on-device AI tutor starts, the language model must be in memory to generate anything. The size is simple to estimate:

```
Model weights ≈ parameters × bits per weight ÷ 8

1B parameters × 4 bits ÷ 8 ≈ 0.5 GB
3B parameters × 4 bits ÷ 8 ≈ 1.5 GB
```

Two pieces dominate memory:

* **Weights** — fixed size. Runtimes usually **memory-map** (`mmap`) the model file. The pages are *clean* (identical to the file), so under pressure the OS can drop them and re-read them later instead of killing the app.
* **KV cache** — the model's working memory for the conversation. It grows with every token of context and is *dirty* memory that counts fully against the app's limit. Capping context length caps it.

Loading the model once and keeping it resident is much faster than reloading per request — but on a 4 GB phone, a 1.5 GB model leaves little room for anything else. The engineering decision is model size (and quantization) versus device coverage.

<!-- diagram: diagrams/21-on-device-ai-memory.mmd -->
```mermaid
flowchart TB
    Storage["Model file on flash<br/>1B params · 4-bit ≈ 0.5 GB"] -->|"mmap once"| Weights

    subgraph RAMBox["RAM while the AI tutor runs"]
        direction TB
        Weights["Weights<br/>clean file-backed pages<br/>OS can drop and re-read"]
        KV["KV cache<br/>grows with context length<br/>dirty — counts fully"]
        Act["Activations<br/>reused per token"]
    end

    Prompt["User prompt"] --> Weights
    Weights --> KV
    Weights --> Act
    KV --> Response["Generated response"]
    Act --> Response
```

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing a search app for low-RAM devices, you would keep only the current results page in memory and page the rest from disk or network. |
| **Stripe** | If designing a payments SDK that runs inside merchant apps, you would cap your in-memory caches tightly, because your memory counts against someone else's app. |
| **Adyen** | If designing a point-of-sale terminal app, you would keep the active transaction in memory but persist each state change so a crash or restart never loses a payment. |
| **Razorpay** | If designing a merchant dashboard app, you would cache recent transactions in a bounded LRU and drop it on `onTrimMemory`. |
| **Juspay** | If designing a payment orchestration SDK, you would hold routing rules in memory with a TTL so failovers reach clients quickly. |
| **Nimbbl** | If designing a checkout SDK, you would load merchant config once per session and wipe any card input buffers immediately after tokenization. |
| **Physics Wallah** | If designing a video-learning app for entry-level phones, you would stream lectures through a small playback buffer instead of loading videos into RAM. |
| **Teachmint** | If designing a live-class platform, keeping active class state in memory enables real-time attendance and chat without per-action database reads. |

---

## 20. Architecture Insight

A Staff Engineer treats memory as a **budget shared by every team** in the app, not a free resource.

Every in-memory decision is a trade-off:

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Speed vs footprint | Cache more → faster screens | Cache less → fewer OOMs and kills |
| Freshness vs reuse | Short TTL → correct data | Long TTL → fewer network calls |
| Simplicity vs resilience | State only in RAM → simple | Persist key state → survives process death |
| Fidelity vs memory | Full-resolution images and larger AI models | Downsampled images, quantized models |
| Retention vs security | Keep data for convenience | Wipe sensitive data immediately |

How experienced teams manage this:

* **Budgets.** Give each feature or SDK a memory budget, and measure it on the lowest-end supported device.
* **Ownership and scope.** Every cache has an owner and a lifetime (screen, session, app). Nothing lives "forever" in a static field.
* **Respond to pressure.** All caches listen to `onTrimMemory` / memory warnings and shrink.
* **Design for process death.** Assume the process can disappear at any moment; persist what the user would hate to lose.
* **Observe in production.** Track OOM rate, low-memory kills, and memory per session, not only crashes.

Experienced engineers ask:

> "If the OS killed this process right now, what would the user lose — and how much memory am I spending to make the app feel fast?"

---

## 21. Design Decision Lab

You are a Mobile Platform Engineer on **EduVerse**. After login, the app downloads student profile, course list, assignments, attendance, and timetable. The student navigates between multiple screens in one session.

**Should the app:**

* **Option A** — Download from the server every time a screen opens?
* **Option B** — Store downloaded data in memory while the app is running?

<!-- diagram: diagrams/18-cache-vs-refetch-decision.mmd -->
```mermaid
flowchart TB
    Login["Student opens a screen"] --> Decision{"Where does<br/>the data come from?"}

    subgraph OptionA["Option A — refetch"]
        direction TB
        A1["API call per screen"] --> A2["Higher latency<br/>more battery"]
    end

    subgraph OptionB["Option B — keep in RAM"]
        direction TB
        B1["Reuse in-memory data"] --> B2["Fast navigation<br/>fewer API calls"]
        B2 --> B3["Needs TTL, size cap<br/>and a disk layer"]
    end

    Decision -->|"A"| OptionA
    Decision -->|"B"| OptionB
```

**Discussion:** Option A causes more network requests, higher latency, and battery drain. Option B reuses data, reduces API calls, and improves navigation speed — but requires a cache expiry policy, freshness rules, and memory limits.

Production apps typically choose **Option B** with three additions:

1. **Explicit invalidation** — refresh on pull-to-refresh, on push notification, or when the TTL expires.
2. **Bounded size** — an LRU cap, released on `onTrimMemory` / memory warnings.
3. **A disk layer** — persist the data in Room / SQLite so that after process death the app shows cached data immediately and refreshes in the background, instead of a blank screen.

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

* RAM exists to bridge the huge speed gap between the CPU and permanent storage; it is fast but volatile.
* Memory is a hierarchy — registers, cache, RAM, flash, network — each roughly 10–1,000× slower than the level above.
* Memory is byte-addressable; apps use virtual addresses that the MMU translates in hardware, with the OS involved only on page faults.
* Contiguous layout enables O(1) array indexing via address arithmetic; memory organization drives time and space complexity.
* Objects live on the heap and are reached through references; GC (Kotlin, Dart, Hermes) or ARC (Swift) reclaims them. React Native apps have both a JS heap and a native heap.
* Mobile OSes cap per-app memory and kill processes under pressure, so apps must respond to memory warnings and survive process death.
* Images, AI models, and caches are the biggest memory consumers; sensitive data should spend as little time in memory as possible.
* Understanding memory is the foundation for data structures, algorithms, and mobile platform engineering.

**Next chapters:** [CPU Cache](../02-cpu-cache/README.md) · [Stack vs Heap](../03-stack-vs-heap/README.md) · [Big O](../04-big-o/README.md)
