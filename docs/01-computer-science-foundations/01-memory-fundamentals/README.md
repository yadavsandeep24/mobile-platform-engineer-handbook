# Chapter 1 – Memory Fundamentals

> **Volume 1 – Computer Science Foundations**
>
> *"Every data structure is simply a different way of organizing memory."*

---

## Diagram Index

| Diagram | File | Section |
| ------- | ---- | ------- |
| RAM vs Storage | [`01-ram-vs-storage.mmd`](./diagrams/01-ram-vs-storage.mmd) | §1 |
| Why Memory Addresses | [`02-why-memory-addresses.mmd`](./diagrams/02-why-memory-addresses.mmd) | §2 |
| Random Access | [`03-random-access.mmd`](./diagrams/03-random-access.mmd) | §2 |
| Computer Components | [`04-computer-components.mmd`](./diagrams/04-computer-components.mmd) | §4 |
| Data Journey | [`05-data-journey.mmd`](./diagrams/05-data-journey.mmd) | §4 |
| CPU Read Memory | [`06-cpu-read-memory.mmd`](./diagrams/06-cpu-read-memory.mmd) | §4 |
| CPU Write Memory | [`07-cpu-write-memory.mmd`](./diagrams/07-cpu-write-memory.mmd) | §4 |
| Memory Address Layout | [`08-memory-address-layout.mmd`](./diagrams/08-memory-address-layout.mmd) | §5 |
| Contiguous Array | [`10-contiguous-memory-array.mmd`](./diagrams/10-contiguous-memory-array.mmd) | §5 |
| O(1) Access | [`12-time-complexity-o1.mmd`](./diagrams/12-time-complexity-o1.mmd) | §7 |
| O(n) Search | [`13-time-complexity-on.mmd`](./diagrams/13-time-complexity-on.mmd) | §7 |
| Space Complexity | [`14-space-complexity-comparison.mmd`](./diagrams/14-space-complexity-comparison.mmd) | §8 |
| Object Reference Model | [`16-object-reference-model.mmd`](./diagrams/16-object-reference-model.mmd) | §11 |
| Session Cache | [`17-in-memory-session-cache.mmd`](./diagrams/17-in-memory-session-cache.mmd) | §15 |
| Cache vs Refetch | [`18-cache-vs-refetch-decision.mmd`](./diagrams/18-cache-vs-refetch-decision.mmd) | §20 |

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

Whether you are building Android, Flutter, or iOS applications, payment SDKs, EdTech platforms, or AI-powered applications — every application depends on memory.

Understanding memory is the first step toward understanding Computer Science. Every concept that follows in this handbook — Arrays, Linked Lists, HashMaps, Trees, Graphs, and Algorithms — is built upon how data is stored and accessed in memory.

```mermaid
flowchart LR
    subgraph RAM["RAM — Temporary Working Memory"]
        direction TB
        R1["Active app state"]
        R2["UI data & objects"]
        R3["Session cache"]
        R4["Lost on power-off"]
    end

    subgraph Storage["Storage — Persistent Memory"]
        direction TB
        S1["Database files"]
        S2["App binaries"]
        S3["User documents"]
        S4["Survives power-off"]
    end

    App["Running Application"] -->|"reads / writes while executing"| RAM
    App -->|"loads on startup · saves on demand"| Storage

    RAM -.->|"must load into RAM before CPU can process"| CPU["CPU"]
    Storage -.->|"too slow for direct execution"| CPU
```

### Learning Objectives

After completing this chapter, you will be able to:

* Explain what memory is.
* Explain why RAM exists.
* Understand memory addresses.
* Explain random access.
* Distinguish RAM from persistent storage.
* Understand why memory organization affects software performance.

---

## 2. Why Was Memory Invented?

Imagine a warehouse containing one million boxes, each assigned a unique location code.

A customer asks for **Box #752,481**.

Because every box has an address, the worker goes directly to that location. The worker does not inspect every box from 1 to 752,481.

Computers solve the same problem using **memory addresses**. Every memory location receives a unique address. The CPU can then request any address directly.

> **Clarification:** Addresses enable *random access* — reaching any location in approximately the same time. *Organizing* data into indexes, hash tables, or sorted structures is a separate engineering layer built on top of addressable memory. See [§7 – Time Complexity](#7-time-complexity) and the [Arrays chapter](../../02-data-structures/01-arrays/README.md).

Applications constantly create and process information such as student profiles, payment transactions, images, videos, messages, course content, and AI models. The processor must locate this information quickly.

This concept is known as **Random Access** — named in contrast to *sequential* media (such as magnetic tape), where data must be read in order.

```mermaid
flowchart TB
    subgraph Without["Without Memory Addresses"]
        direction TB
        W1["Search every location"] --> W2["Inspect each value"]
        W2 --> W3["Find required data"]
        W3 --> W4["Return result"]
        W4 --> WNote["Time grows with memory size"]
    end

    subgraph With["With Memory Addresses"]
        direction TB
        A1["Know target address"] --> A2["Read data at address"]
        A2 --> A3["Return result"]
        A3 --> ANote["Approximately constant access time"]
    end

    Without -.->|"slow · unpredictable"| With
```

```mermaid
flowchart TB
    CPU["CPU"] -->|"request address 1008"| MemBlock

    subgraph MemBlock["RAM — Addressable Locations"]
        direction LR
        M1000["1000 → 25"]
        M1004["1004 → 72"]
        M1008["1008 → 91"]
        M1012["1012 → 48"]
    end

    M1008 -->|"return value 91"| CPU

    Note["Random Access: any address reachable in ~same time"]
    MemBlock -.-> Note
```

---

## 3. Problem Statement

Every software application faces the same challenge:

> **How can data be stored and retrieved efficiently while the application is running?**

Consider two applications used throughout this handbook.

### EduVerse

When a student logs in, the application loads student profile, attendance, assignments, timetable, course progress, and recently watched lessons. This information is stored in memory while the application is running so that screens can respond immediately.

### PayFlow

When a customer opens the checkout page, the application loads merchant configuration, payment methods, theme configuration, gateway routing rules, and UPI settings. Keeping this information in memory allows checkout operations to execute quickly without repeatedly accessing permanent storage.

### Engineering Challenge

| Application     | Data Stored in Memory                               |
| --------------- | --------------------------------------------------- |
| Messaging App   | Conversations, contacts, images                     |
| Video Streaming | Video buffers, subtitles, playback state            |
| FinTech App     | Merchant configuration, payment state, session data |
| EdTech App      | Lessons, quizzes, attendance, progress              |
| AI Assistant    | Models, prompts, conversation history               |

Engineers must decide:

* How should data be organized?
* How can it be accessed quickly?
* How can memory usage remain efficient?
* How can applications scale without wasting resources?

These questions eventually lead to the design of data structures, algorithms, and modern software architecture.

---

## 4. Internal Working

Now that we understand why memory exists, let's see what actually happens inside a computer when a program accesses data.

Every modern computer consists of several hardware components. For understanding memory, we focus on four:

| Component  | Responsibility                                  |
| ---------- | ----------------------------------------------- |
| CPU        | Executes instructions and performs calculations |
| RAM        | Stores data currently being used                |
| Storage    | Permanently stores data and applications        |
| System Bus | Transfers data between hardware components      |

Think of these components as a team: the CPU is the worker, RAM is the worker's desk, Storage is the filing cabinet, and the System Bus is the hallway connecting everything.

> **Simplified model:** In real hardware, the CPU uses virtual addresses translated by the MMU (Memory Management Unit), and data passes through cache hierarchies before reaching RAM. See [Ch. 02 – CPU Cache](../02-cpu-cache/README.md).

```mermaid
flowchart TB
    subgraph Hardware["Computer Hardware — Memory Subsystem"]
        CPU["CPU<br/>Executes instructions"]
        RAM["RAM<br/>Temporary working desk"]
        Storage["Storage SSD/HDD<br/>Permanent filing cabinet"]
        Bus["System Bus<br/>Data transfer highway"]
    end

    CPU <-->|"read / write active data"| RAM
    RAM <-->|"load apps & files"| Storage
    CPU <-->|"address + data signals"| Bus
    RAM <-->|"address + data signals"| Bus
    Storage <-->|"block transfers"| Bus
```

### The Journey of Data

Suppose a student opens EduVerse and the application needs to display the student's profile.

```mermaid
flowchart TD
    A["User opens EduVerse"] --> B["Application starts"]
    B --> C["Read student data<br/>from Network / Storage / Local DB"]
    C --> D["Load data into RAM"]
    D --> E["CPU processes data"]
    E --> F["Render user interface"]

    C -.->|"CPU never processes directly"| X["Network / Storage"]
    D -.->|"active workspace"| RAM["RAM"]
    E -.->|"computations"| CPU["CPU"]
```

Notice that the CPU never processes data directly from permanent storage or the network. It always works with data that has already been loaded into memory.

### Reading Data from Memory

Imagine the CPU needs the student's name. The operating system has already loaded the student's profile into RAM.

```mermaid
sequenceDiagram
    participant CPU as CPU
    participant OS as Operating System
    participant RAM as RAM

    Note over CPU,RAM: Student profile already loaded in RAM

    CPU->>OS: Request value at address X
    OS->>RAM: Translate virtual address
    RAM-->>OS: Return stored value
    OS-->>CPU: Deliver value to register
    CPU->>CPU: Continue instruction execution
```

### Writing Data to Memory

Suppose the student updates their profile picture. The application:

1. Receives the new image.
2. Stores the image data in memory.
3. Updates the application's objects.
4. Refreshes the user interface.
5. Saves the updated information to permanent storage if required.

Memory acts as the application's temporary workspace before changes are persisted.

```mermaid
flowchart TD
    A["Receive new data<br/>e.g. profile image"] --> B["Store bytes in RAM"]
    B --> C["Update in-memory objects"]
    C --> D["Refresh user interface"]
    D --> E{"Persist required?"}
    E -->|Yes| F["Write to Storage / API"]
    E -->|No| G["Keep in RAM only"]
    F --> H["Session complete"]
    G --> H

    B -.->|"temporary workspace"| RAM["RAM"]
    F -.->|"permanent copy"| Storage["Storage"]
```

---

## 5. Memory Representation

Memory can be visualized as a long sequence of storage locations. Each location has a unique address.

| Memory Address | Value |
| -------------: | ----: |
|           1000 |    25 |
|           1004 |    72 |
|           1008 |    91 |
|           1012 |    48 |

> **Byte alignment:** Addresses increase by 4 because each value is a 32-bit (4-byte) integer. CPUs access aligned addresses more efficiently. Element size is always part of address arithmetic.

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
```

### Variables and Memory

Consider the following Kotlin code:

```kotlin
val age = 25
```

The variable `age` provides a meaningful name. Internally, the runtime manages the actual memory location.

> **Note:** On the JVM, small primitives may live on the stack or in CPU registers through escape analysis — not always at a fixed heap address. This address model illustrates the concept. See [Ch. 03 – Stack vs Heap](../03-stack-vs-heap/README.md) for where values actually live.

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

```mermaid
flowchart TB
    subgraph Array["Contiguous Integer Array — base address 2000"]
        direction LR
        I0["Index 0 · Addr 2000 · 10"]
        I1["Index 1 · Addr 2004 · 20"]
        I2["Index 2 · Addr 2008 · 30"]
        I3["Index 3 · Addr 2012 · 40"]
    end

    Formula["Address = Base + Index × ElementSize<br/>2000 + 2 × 4 = 2008"]
    CPU["CPU requests index 2"] --> Formula
    Formula --> I2
    I2 -->|"O(1) direct access"| CPU
```

This calculation explains why arrays provide constant-time index access. We'll explore this in the [Arrays chapter](../../02-data-structures/01-arrays/README.md).

---

## 6. Step-by-Step Execution

Suppose the following code executes:

```kotlin
val marks = 95
```

**Step 1:** The program starts. Memory is allocated for the application.

**Step 2:** The runtime reserves space for the integer value.

**Step 3:** The value **95** is written into memory (conceptually at address 3000).

> **Note:** As explained in [§5 – Variables and Memory](#5-memory-representation), JVM primitives may live on the stack or in registers — the address model here illustrates the concept.

**Step 4:** The variable `marks` becomes associated with that stored value.

**Step 5:** Whenever the application uses `marks`, the runtime retrieves the stored value.

The same principle applies to lists, objects, images, payment requests, student records, and AI models — the only difference is the amount of memory required.

---

## 7. Time Complexity

The way data is organized in memory directly affects how quickly it can be accessed. Before learning [Big O notation](../04-big-o/README.md) in detail, understand two fundamental ideas.

### Case 1 – You Know the Memory Address

Suppose the CPU already knows the required value is at address **2008**:

1. Request address **2008**.
2. Read the value.
3. Continue execution.

Whether RAM stores 10 values or 10 million values, accessing a known address requires approximately the same number of steps — **O(1)** constant time.

> **Real hardware caveat:** Cache misses, TLB lookups, and page faults can vary actual latency. O(1) RAM access is a useful abstraction. See [Ch. 02 – CPU Cache](../02-cpu-cache/README.md).

```mermaid
flowchart LR
    CPU["CPU"] -->|"1. Request address 2008"| RAM["RAM<br/>10M locations"]
    RAM -->|"2. Return value"| CPU
    CPU -->|"3. Continue execution"| Done["Done"]
```

### Case 2 – You Don't Know Where the Data Is

To find student **Rahul** without knowing his record's location, you may inspect each record sequentially — **O(n)** linear time.

```mermaid
flowchart TD
    Start["Find student Rahul<br/>location unknown"] --> R1["Check record 1 · Amit"]
    R1 -->|not match| R2["Check record 2 · Priya"]
    R2 -->|not match| R3["Check record 3 · Neha"]
    R3 -->|not match| R4["Check record 4 · Rahul ✓"]
    R4 --> Found["Return result"]
```

### Why This Matters

| Operation                        | Complexity | Reason              |
| -------------------------------- | ---------: | ------------------- |
| Read a known memory address      |       O(1) | Direct access       |
| Search an unsorted collection    |       O(n) | Sequential search   |
| Access an array element by index |       O(1) | Address calculation |
| Find an object without an index  |       O(n) | Sequential lookup   |

If EduVerse stores one million students and every login searches every record, the application becomes slow. Engineers design data structures — Arrays, HashMaps, Trees, Tries — that allow direct or near-direct access.

---

## 8. Space Complexity

While Time Complexity measures **how long** an operation takes, [Space Complexity](../05-space-complexity/README.md) measures **how much additional memory** an algorithm requires.

Memory is a limited resource on mobile devices. Excessive consumption causes slow startup, battery drain, frequent garbage collection, and OS process termination.

### Example

**Approach 1 — Process in place (O(1) extra space):**

```kotlin
fun findMax(students: List<Student>): Student =
    students.maxBy { it.attendance }  // no second list allocated
```

**Approach 2 — Copy then process (O(n) extra space):**

```kotlin
val copy = students.toMutableList()  // full duplicate in memory
```

```mermaid
flowchart TB
    subgraph Approach1["Approach 1 — Process in place"]
        direction TB
        L1["Existing list in memory"]
        L1 --> S1["Find max without copying"]
        S1 --> R1["No second list allocated<br/>Extra space: O(1)"]
    end

    subgraph Approach2["Approach 2 — Copy then process"]
        direction TB
        L2["Original list in memory"]
        L2 --> C2["students.toMutableList()"]
        C2 --> R2["Second full copy allocated<br/>Extra space: O(n)"]
    end
```

| Complexity | Meaning                               |
| ---------- | ------------------------------------- |
| O(1)       | Constant extra memory                 |
| O(n)       | Memory grows linearly with input size |
| O(n²)      | Memory grows quadratically            |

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

* **Excessive allocations** — unnecessary objects increase GC pressure.
* **Memory leaks** — stale references, listeners, static caches, and retain cycles prevent reclamation (especially on Android and iOS).
* **Unnecessary copies** — duplicating large collections wastes RAM and CPU.
* **Wrong data structure** — ignoring memory layout reduces performance.

```mermaid
flowchart TB
    App["Application"] -->|"creates"| Obj["Object in RAM"]
    App -->|"should release"| GC["Garbage Collector / ARC"]
    Ref["Stale reference<br/>listener · static cache · retain cycle"] -->|"keeps alive"| Obj
    GC -.->|"cannot reclaim"| Obj
    Obj --> Leak["Memory leak<br/>RAM usage grows over time"]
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

1. The JVM starts the application.
2. Memory is allocated for the `Student` object on the managed heap.
3. The object's fields are stored in memory.
4. The variable `student` holds a **reference** to that object.
5. The JVM reclaims memory when the object is no longer reachable.

```mermaid
flowchart TB
    subgraph Stack["Stack / Local Frame"]
        Ref["Variable: student<br/>holds reference"]
    end

    subgraph Heap["Managed Heap — JVM / Dart VM"]
        Obj["Student object<br/>id: 101 · name: Rahul · attendance: 92.5"]
    end

    Ref -->|"points to"| Obj
    GC["GC / ARC"] -.->|"reclaims when unreachable"| Obj
```

---

## 11. Dart Example

```dart
class Student {
  final int id;
  final String name;
  final double attendance;

  Student(this.id, this.name, this.attendance);
}

void main() {
  final student = Student(101, "Rahul", 92.5);
  print(student.name);
}
```

The Dart runtime allocates heap memory for the `Student` object. The variable `student` refers to that object. When unreachable, it becomes eligible for garbage collection. The fundamental model matches Kotlin — objects in managed memory, accessed through references.

---

## 12. Android Example

Imagine EduVerse displaying a student list on Android:

```kotlin
class StudentViewModel(
    private val repository: StudentRepository
) : ViewModel() {

    private val _students = MutableStateFlow<List<Student>>(emptyList())
    val students: StateFlow<List<Student>> = _students

    fun loadStudents() {
        viewModelScope.launch {
            _students.value = repository.getStudents() // objects live in RAM
        }
    }
}
```

When the API response arrives, JSON is converted to Kotlin objects stored in memory. `StateFlow` retains them across configuration changes (screen rotation). `RecyclerView` reads from memory — not the network — on every scroll. Room may persist data to disk, but the active UI reads from the in-memory `StateFlow`.

---

## 13. Flutter Example

```dart
class CourseNotifier extends ChangeNotifier {
  List<Course> _courses = [];

  List<Course> get courses => _courses;

  Future<void> loadCourses() async {
    _courses = await api.fetchCourses(); // objects stored in RAM
    notifyListeners();                   // widgets rebuild from memory
  }
}
```

Course objects remain in the `CourseNotifier` while the student navigates the dashboard. Riverpod or Provider scopes can retain this state across routes. Efficient memory usage means avoiding re-fetching and re-creating objects on every widget rebuild.

---

## 14. iOS Example

```swift
class Student {
    let id: Int
    let name: String

    init(id: Int, name: String) {
        self.id = id
        self.name = name
    }
}
```

When an instance is created, memory is allocated on the heap, variables hold references, and Swift's ARC manages lifetime. Understanding retain cycles (e.g., closures capturing `self` strongly) prevents memory leaks.

---

## 15. FinTech Example

When a merchant initializes **PayFlow**, the SDK downloads merchant configuration, payment methods, branding, feature flags, and routing configuration. Instead of re-downloading before every payment, the SDK keeps this data in memory for the session — faster checkout, fewer network requests, better UX, reduced server load.

```mermaid
flowchart TB
    subgraph PayFlow["PayFlow SDK — Active Session RAM"]
        P1["Merchant config"]
        P2["Payment methods"]
        P3["Routing rules"]
        P4["UPI settings"]
    end

    Network["Network / Storage"] -->|"fetch once at SDK init"| PayFlow
    PayFlow --> UI2["Fast checkout"]
```

---

## 16. EdTech Example

When a student opens EduVerse, the application loads current course, lesson progress, quiz state, and recently viewed lessons into RAM. Screens open faster, scrolling stays smooth, and previously loaded information is reused during navigation.

---

## 17. AI Example

When EduVerse's on-device AI tutor starts, the language model is loaded into memory once. User prompts, intermediate tensors, and generated responses are processed in RAM. Loading the model once and keeping it resident provides significantly better performance than reloading from storage per request.

---

## 18. Company Lens

Educational scenarios inspired by publicly known engineering challenges. These do **not** describe proprietary implementations.

| Company | Scenario |
| ------- | -------- |
| **Google** | Efficient memory usage reduces latency in large-scale search. |
| **Stripe** | Payment SDK caches merchant configuration in memory during checkout. |
| **Adyen** | Active transaction state kept in memory while payment processes. |
| **Razorpay** | Merchant dashboard caches recently used data for responsiveness. |
| **Juspay** | Orchestration layer maintains active payment state in memory. |
| **Nimbbl** | Checkout SDK holds merchant config for the session lifetime. |
| **Teachmint** | If designing a live-class platform, keeping active class state in memory enables real-time attendance and chat without per-action database reads. |

---

## 19. Architecture Insight

Memory is one of the most valuable resources in software engineering. Every architectural decision balances performance, memory usage, scalability, simplicity, and maintainability.

Experienced engineers ask:

> "How should data be organized so that it can be accessed efficiently while using memory responsibly?"

That mindset influences every major decision — from choosing a data structure to designing a distributed system.

---

## 20. Design Decision Lab

You are a Mobile Platform Engineer on **EduVerse**. After login, the app downloads student profile, course list, assignments, attendance, and timetable. The student navigates between multiple screens in one session.

**Should the app:**

* **Option A** — Download from the server every time a screen opens?
* **Option B** — Store downloaded data in memory while the app is running?

```mermaid
flowchart TB
    Login["Student logs into EduVerse"] --> Decision{"Screen opened"}

    subgraph OptionA["Option A — Refetch every screen"]
        A1["API call per screen"] --> A2["Higher latency"]
        A2 --> A3["More battery use"]
        A3 --> A4["Poor UX"]
    end

    subgraph OptionB["Option B — Keep in RAM for session"]
        B1["Reuse in-memory data"] --> B2["Fewer API calls"]
        B2 --> B3["Faster navigation"]
        B3 --> B4["Must manage expiry & memory limits"]
    end

    Decision -->|Option A| OptionA
    Decision -->|Option B| OptionB
```

**Discussion:** Option A causes more network requests, higher latency, and battery drain. Option B reuses data, reduces API calls, and improves navigation speed — but requires cache expiry policy, freshness rules, and memory limits. Production apps typically choose **Option B** with explicit invalidation.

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

* RAM is the temporary workspace of a running application; storage is persistent.
* Every memory location has a unique address enabling random access.
* The CPU processes data in RAM — not directly from storage or network.
* Variables name stored data; objects are accessed through references on the heap.
* Contiguous memory layout enables O(1) array indexing via address arithmetic.
* Memory organization determines time and space complexity of operations.
* Mobile applications must balance in-memory caching with memory limits.
* Understanding memory is the foundation for data structures, algorithms, and mobile platform engineering.

**Next chapters:** [CPU Cache](../02-cpu-cache/README.md) · [Stack vs Heap](../03-stack-vs-heap/README.md) · [Big O](../04-big-o/README.md)
