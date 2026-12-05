# Java

> **Volume 0 – Languages**
>
> *"Write once, run anywhere — then learn exactly where 'anywhere' ends."*

---

## 1. Introduction

PayFlow's first Android SDK was written in Java in the early 2010s. It still runs inside thousands of merchant apps today.

A new engineer on the PayFlow team opens the repository and finds three things side by side: new features in Kotlin, the core payment engine in Java, and Android framework classes (also Java) underneath both.

They can't fix the bug they were given until they can read all three.

That is why this volume starts with **Java**. Even in a Kotlin-first world, a mobile platform engineer meets Java every day:

* The **Android framework** (`Activity`, `View`, `Handler`) is written in Java, and its source is what you read when debugging.
* Large **legacy codebases** and many third-party **SDKs** are Java.
* **Kotlin compiles to the same bytecode**, so Java's runtime rules (garbage collection, threads, exceptions, generics erasure) are Kotlin's rules too.
* **Interviews** still ask about `equals`/`hashCode`, `HashMap`, checked exceptions and `volatile`.

**Java** is a statically typed, object-oriented, garbage-collected language. Its code is compiled to **bytecode** — instructions for a virtual machine rather than for a real CPU. On a server, the **JVM** (Java Virtual Machine) runs that bytecode. On Android, it's converted to **DEX** bytecode and run by **ART** (the Android Runtime).

<!-- diagram: diagrams/01-source-to-art.mmd -->
```mermaid
flowchart TB
    S["Payment.java<br/>source code"] --> J["javac<br/>compiler"]
    J --> C["Payment.class<br/>JVM bytecode"]
    C --> JVM["Desktop / server<br/>HotSpot JVM runs .class"]
    C --> D["D8 / R8<br/>dex compiler + shrinker"]
    D --> X["classes.dex<br/>Dalvik bytecode"]
    X --> A["ART on the phone<br/>interpreter + JIT + AOT"]
```

> **Simplified model:** This chapter is a language primer, not a full Java course. It covers what a mobile platform engineer needs to read, write and review Java confidently, and links to [Volume 1](../../01-computer-science-foundations/01-memory-fundamentals/README.md) for the underlying computer science.

### Learning Objectives

After completing this chapter, you will be able to:

* Explain how Java source becomes running code on a JVM and on Android's ART.
* Use Java's type system: primitives, references, boxing, classes, interfaces, enums, records and sealed types.
* Explain why Java has no null safety and how teams compensate.
* Use generics with wildcards (PECS) and explain type erasure.
* Choose the right collection and reason about its complexity.
* Write lambdas, streams, checked and unchecked exceptions, and try-with-resources.
* Run work on threads and executors safely, and explain visibility and `volatile`.
* Decide which modern Java features are safe to use on Android.
* Interoperate with Kotlin, Dart, Swift and React Native from Java.

---

## 2. Why Was Java Invented?

### The Problem: Portable, Safe Software for Many Devices

In 1991 a small team at Sun Microsystems (the "Green Project", led by James Gosling) wanted to write software for consumer devices such as set-top boxes.

C and C++ were the obvious choices, but they had two big problems for that world:

* **Portability.** C++ compiles to machine code for one CPU and one operating system. Every new device meant recompiling — and often rewriting.
* **Safety.** Manual memory management (`malloc`/`free`, `new`/`delete`) caused crashes, leaks and security holes from dangling pointers and buffer overflows.

### Java's Answer

Java, released publicly in 1995, combined a few ideas:

| Idea | What it solved |
| ---- | -------------- |
| **Bytecode + virtual machine** | Compile once to bytecode; any device with a VM can run it |
| **Garbage collection (GC)** | The runtime frees unreachable objects, so no `free()` and no dangling pointers |
| **No pointer arithmetic** | References can't point into random memory |
| **Bounds-checked arrays** | `ArrayIndexOutOfBoundsException` instead of memory corruption |
| **Familiar C-like syntax** | C and C++ developers could switch quickly |

### Why Android Chose Java

When Android launched in 2008, Java had millions of developers, mature tools and a huge library ecosystem. Android adopted the **Java language** but not the Java VM: apps ran on **Dalvik**, a register-based VM designed for low-memory phones, later replaced by **ART**.

<!-- diagram: diagrams/02-history.mmd -->
```mermaid
flowchart TB
    A["1991–1995<br/>Green Project → Java 1.0<br/>bytecode + GC"] --> B["2004 · Java 5<br/>generics, enums, annotations"]
    B --> C["2008 · Android 1.0<br/>Java language on Dalvik"]
    C --> D["2014 · Java 8<br/>lambdas, streams"]
    D --> E["2014–2015 · ART replaces Dalvik<br/>ahead-of-time compilation"]
    E --> F["2019 · Android goes Kotlin-first<br/>Java still fully supported"]
    F --> G["2021–2023 · Java 17 and 21 LTS<br/>records, sealed, virtual threads"]
```

> **Note:** Android implements its own version of the core Java libraries (based on OpenJDK code in modern releases). That's why a Java API that exists on your laptop may not exist on a given Android device — see [§4.5](#45-which-java-features-work-on-android).

---

## 3. Problem Statement

> **How can a mobile team write code that is portable, memory-safe and fast enough for a phone — while living with a language designed in the 1990s that has no null safety and verbose concurrency?**

### EduVerse

EduVerse's Android app has an older Java module for offline lesson downloads. It uses raw threads and callbacks. Crashes come mostly from `NullPointerException` and from updating the UI off the main thread.

### PayFlow

PayFlow's SDK must work in merchant apps written in Java *and* Kotlin, on Android versions going back many years. Every public type is a promise: changing it breaks integrations.

### Engineering Challenge

| Application | Java concern | Why it matters |
| ----------- | ------------ | -------------- |
| Messaging App | Background sync threads | Must never block the main thread |
| Video Streaming | Buffer objects and GC | Allocation churn causes GC pauses and dropped frames |
| FinTech App | Money arithmetic | `double` rounding errors lose real money |
| EdTech App | Null handling in offline data | Missing fields crash the app |
| AI Assistant | Large float arrays | Boxing a `List<Float>` wastes memory |

Engineers must decide:

* Which Java features are safe on the oldest Android version they support?
* How do they express "may be missing" without null safety?
* Which collection, which exception type, which threading tool?
* Which code should stay in Java, and which should move to Kotlin?

---

## 4. Internal Working

### 4.1 From Source to Running Code

1. You write `.java` files. Each public class lives in a file with the same name.
2. **javac**, the Java compiler, checks types and produces one `.class` file per class, containing **bytecode**.
3. On a desktop or server, the **JVM** loads `.class` files and runs them.
4. On Android, **D8** (the dexer) or **R8** (dexer + shrinker + optimizer) converts all `.class` files into **DEX** files.
5. On the phone, **ART** runs the DEX code.

| Component | Role |
| --------- | ---- |
| `javac` | Compiles Java source to JVM bytecode |
| Bytecode | Portable, stack-based instructions for a virtual machine |
| Class loader | Finds, loads and links classes when first needed |
| JVM (HotSpot) | Runs bytecode on desktops and servers: interpreter + JIT |
| D8 / R8 | Convert bytecode to DEX; R8 also removes unused code and renames symbols |
| ART | Android's runtime: interpreter + JIT + ahead-of-time (AOT) compiler + GC |

### 4.2 How ART Executes Your Code

ART doesn't simply interpret DEX. It uses three execution modes together:

* **Interpreter** — runs any method immediately, slowly.
* **JIT (just-in-time) compiler** — compiles methods that turn out to be hot while the app runs, and records a **profile** of them.
* **AOT (ahead-of-time) compiler** (`dex2oat`) — compiles hot methods to native code on the device, typically when it's idle and charging, using that profile.

**Baseline Profiles**, shipped inside the app, tell ART which methods to compile at install time, so the first launch is fast too.

<!-- diagram: diagrams/03-art-execution.mmd -->
```mermaid
sequenceDiagram
    participant I as Installer
    participant A as ART
    participant D as dex2oat
    I->>D: DEX + baseline profile
    D-->>I: native startup code
    I->>A: launch app
    A->>A: interpret cold code
    A->>A: JIT hot code,<br/>record profile
    Note over A,D: later, idle + charging
    A->>D: hot-method profile
    D-->>A: AOT code for next launch
```

> **Real hardware caveat:** The exact policy (when AOT runs, what gets compiled, cloud profiles from Play) has changed across Android versions. The model above is the general shape, not a per-version specification.

### 4.3 Classes Are Loaded Lazily

A class is loaded and initialized the first time it's used, not when the app starts:

* **Loading** reads the class's bytecode.
* **Linking** verifies it and allocates static fields.
* **Initialization** runs `static` initializers, exactly once, thread-safely.

That last rule gives Java a lazy, thread-safe singleton for free — the **holder idiom**:

```java
public final class PayFlowClient {
    private PayFlowClient() { }

    /** Holder is not initialized until getInstance() first touches it. */
    private static final class Holder {
        static final PayFlowClient INSTANCE = new PayFlowClient();
    }

    /** Returns the process-wide client, creating it on first use. */
    public static PayFlowClient getInstance() {
        return Holder.INSTANCE;
    }
}
```

What happens internally:

* Loading `PayFlowClient` does **not** load `Holder`.
* The first `getInstance()` call triggers `Holder`'s initialization. The runtime takes a lock so only one thread runs it, then every later call reads the already-set field with no locking.

### 4.4 Tooling: javac, Gradle, D8 and R8

You rarely call `javac` directly on Android. **Gradle**, the build tool, with the **Android Gradle Plugin (AGP)**, runs `javac` and `kotlinc`, merges library bytecode, then hands everything to R8.

<!-- diagram: diagrams/04-gradle-build.mmd -->
```mermaid
flowchart TB
    G["Gradle + Android Gradle Plugin"] --> JV["javac<br/>.java → .class"]
    G --> KT["kotlinc<br/>.kt → .class"]
    JV --> CL["all .class files<br/>app + libraries"]
    KT --> CL
    CL --> R8["R8<br/>desugar · shrink · obfuscate · dex"]
    R8 --> DX["classes.dex"]
    DX --> AAB["APK / AAB<br/>DEX + resources + manifest"]
```

```kotlin
// app/build.gradle.kts — the Java-related settings of an Android module
android {
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17   // Java language level you may write
        targetCompatibility = JavaVersion.VERSION_17   // bytecode level javac emits
        isCoreLibraryDesugaringEnabled = true          // backport java.time etc. to old devices
    }
}

dependencies {
    coreLibraryDesugaring("com.android.tools:desugar_jdk_libs:2.1.5")
}
```

What happens internally:

* `sourceCompatibility` tells `javac` which syntax to accept.
* D8/R8 then **desugar** newer bytecode features into older equivalents ART understands — for example, lambdas into small generated classes.
* Core library desugaring adds backported implementations of some `java.*` APIs to your DEX, so they work on devices whose built-in library doesn't have them.

> **Note:** The library version above is an example. Check the Android developer documentation for the current version and the API list it covers.

For quick experiments outside Android, the JDK can compile and run a single file directly:

```bash
javac PayFlowPipeline.java && java PayFlowPipeline   # classic: compile, then run
java PayFlowPipeline.java                            # JDK 11+: compile in memory and run
```

### 4.5 Which Java Features Work on Android

There are two very different kinds of "new Java feature":

* **Language syntax** that `javac` and D8 compile away — `var` is just type inference; text blocks become ordinary string constants; switch expressions become ordinary switch bytecode.
* **Library and runtime APIs** — classes and methods that must exist on the device, like `java.time.LocalDate` or `Thread.ofVirtual()`.

<!-- diagram: diagrams/05-android-feature-support.mmd -->
```mermaid
flowchart TB
    F["a modern Java feature"] --> Q{"syntax only?"}
    Q -->|"yes: var, text blocks,<br/>switch expressions"| S["compiled away by javac/D8<br/>works on all API levels*"]
    Q -->|"needs runtime classes"| L{"backported by<br/>D8 desugaring?"}
    L -->|"yes: lambdas, many<br/>java.time / stream APIs"| B["works with<br/>core library desugaring"]
    L -->|"no: e.g. virtual threads"| N["needs device API level support<br/>or is unavailable"]
```

A conservative summary, assuming a recent AGP:

| Feature | Java version | On Android |
| ------- | -----------: | ---------- |
| Lambdas, method references, default/static interface methods | 8 | Yes — desugared by D8 for all supported API levels |
| `java.util.stream`, `java.time` | 8 | Built in from API 24 / 26; on older devices via core library desugaring |
| `var` for local variables | 10 | Yes — compile-time only |
| Switch expressions (`case X ->`) | 14 | Yes, with a Java 17 source level — compiles to normal switch bytecode |
| Text blocks (`"""`) | 15 | Yes — become ordinary string constants |
| Records | 16 | Supported by recent AGP/D8 versions, which desugar them; check your AGP version |
| Sealed classes / interfaces | 17 | Supported by recent AGP with Java 17 source; check your AGP version |
| Pattern matching for `switch` | 21 | Depends on toolchain support; verify with your AGP before relying on it |
| Virtual threads (`Thread.ofVirtual()`) | 21 | **Not available** in Android's API surface at the time of writing; use Kotlin coroutines |

> **Clarification:** "Works on Android" depends on three versions at once: the **Java source level** you compile with, the **AGP/D8 version** that desugars it, and the device's **API level** that provides runtime classes. Always check the official "Java 8+ API desugaring support" and "Java versions in Android builds" pages for your setup.

---

## 5. Language Representation

This section is the language tour: how Java represents values, types, errors and threads.

### 5.1 Primitives, References and Boxing

Java has two families of types:

* **Primitive types** store the value itself: `boolean`, `byte`, `short`, `char`, `int`, `long`, `float`, `double`.
* **Reference types** store a **reference** — essentially an address — to an object on the **heap** (memory managed by the GC). Classes, interfaces, arrays, `String` and every generic type are references.

Generics can't hold primitives, so Java wraps them in objects: `int` ↔ `Integer`, `long` ↔ `Long`. Converting automatically is called **autoboxing** and **unboxing**.

<!-- diagram: diagrams/06-primitives-vs-references.mmd -->
```mermaid
flowchart TB
    subgraph Stack["stack frame of pay()"]
        A["int amount = 500<br/>value stored inline"]
        B["Integer boxed<br/>reference →"]
        C["String id<br/>reference →"]
    end
    subgraph Heap["heap (managed by GC)"]
        H1["Integer object<br/>header + value 500"]
        H2["String object<br/>header + bytes 'pay_42'"]
    end
    B --> H1
    C --> H2
    Stack ~~~ Heap
```

```java
import java.util.ArrayList;
import java.util.List;

public class Boxing {
    public static void main(String[] args) {
        int amount = 500;                          // primitive: the value itself
        Integer boxed = amount;                    // autoboxing: Integer.valueOf(500)
        System.out.println(boxed + 1);             // 501  (unboxed for arithmetic)

        Integer small1 = 127, small2 = 127;
        Integer big1 = 1000, big2 = 1000;
        System.out.println(small1 == small2);      // true  (same cached object)
        System.out.println(big1 == big2);          // false (two different objects)
        System.out.println(big1.equals(big2));     // true  (compares values)

        String s1 = "pay_42";
        String s2 = new String("pay_42");
        System.out.println(s1 == s2);              // false (different objects)
        System.out.println(s1.equals(s2));         // true  (same characters)

        List<Integer> amounts = new ArrayList<>();
        amounts.add(amount);                       // boxes again
        Integer missing = null;
        try {
            int x = missing;                       // unboxing calls missing.intValue()
            System.out.println(x);
        } catch (NullPointerException e) {
            System.out.println("NPE while unboxing");   // NPE while unboxing
        }
    }
}
```

What happens internally:

* `==` on references compares **identity** (same object?), not content. `equals` compares content.
* `Integer.valueOf` returns cached objects for −128 to 127 (the language guarantees this range), so `small1 == small2` is `true` by accident of caching. Outside that range, `==` is typically `false`. **Always use `equals` for boxed values and strings.**
* Unboxing a `null` `Integer` throws `NullPointerException` — a classic crash when reading a nullable database column into an `int`.

> **Note:** Reference semantics, identity and equality are covered in depth in [References](../../01-computer-science-foundations/06-references/README.md); where values live is covered in [Stack vs Heap](../../01-computer-science-foundations/03-stack-vs-heap/README.md).

### 5.2 Null: Java's Billion-Dollar Gap

Any reference in Java may be `null`, and the compiler doesn't track which ones can be. Calling a method on `null` throws **`NullPointerException`** (NPE) at runtime.

Teams compensate in three ways:

* **`Optional<T>`** as a return type for "may be absent".
* **Nullability annotations** (`@Nullable`, `@NonNull` from AndroidX or JetBrains), which IDEs, lint and Kotlin understand.
* **Defensive checks** such as `Objects.requireNonNull(x, "x")` at API boundaries.

```java
import java.util.Map;
import java.util.Optional;

public class NullSafety {
    static final Map<String, String> UPI_HANDLES = Map.of("riya", "riya@okbank");

    /** Returns the user's UPI handle, or Optional.empty() when there is none. */
    static Optional<String> findHandle(String user) {
        return Optional.ofNullable(UPI_HANDLES.get(user));
    }

    public static void main(String[] args) {
        System.out.println(findHandle("riya").orElse("none"));                 // riya@okbank
        System.out.println(findHandle("arjun").orElse("none"));                // none
        System.out.println(findHandle("arjun").map(String::length).orElse(0)); // 0

        String raw = UPI_HANDLES.get("arjun");     // null, and the compiler says nothing
        try {
            System.out.println(raw.length());
        } catch (NullPointerException e) {
            System.out.println("NPE: " + e.getMessage());
        }
    }
}
```

What happens internally:

* `Map.get` returns `null` for a missing key; nothing in its type warns you.
* `Optional` forces the caller to decide what "absent" means (`orElse`, `map`, `ifPresent`).
* The NPE message depends on the runtime. A recent desktop JDK prints a "helpful" message such as `Cannot invoke "String.length()" because "<local1>" is null`; ART prints `Attempt to invoke virtual method 'int java.lang.String.length()' on a null object reference`. Recognise the ART one — it's the most common line in Android crash reports.

> **Clarification:** `Optional` is meant for **return values**. Don't use it for fields, parameters or collections — it allocates an extra object and Java won't stop anyone passing a `null` `Optional`. Kotlin's `String?` solves this properly in the type system ([Kotlin §5.2](../kotlin/README.md#52-null-safety)).

### 5.3 Classes, Interfaces, Enums, Records and Sealed Types

<!-- diagram: diagrams/07-type-kinds.mmd -->
```mermaid
flowchart TB
    subgraph B["modelling behaviour"]
        direction LR
        C["class<br/>state + behaviour"]
        I["interface<br/>contract, default methods"]
    end
    subgraph D["modelling data and states"]
        direction LR
        E["enum<br/>fixed constants"]
        R["record<br/>immutable data"]
        S["sealed interface<br/>closed set: Approved,<br/>Declined, Pending"]
    end
    B ~~~ D
```

| Kind | Use it for | Key rules |
| ---- | ---------- | --------- |
| `class` | Objects with state and behaviour | Single inheritance (`extends`); `final` prevents subclassing |
| `interface` | A contract many classes implement | Multiple allowed (`implements`); `default` methods since Java 8 |
| `abstract class` | Shared partial implementation | Can't be instantiated |
| `enum` | A fixed set of named constants | Each constant is a singleton object; can have fields and methods |
| `record` | Immutable data | Generates constructor, accessors, `equals`, `hashCode`, `toString` |
| `sealed` | A closed hierarchy | `permits` lists every allowed subtype; switches can be exhaustive |

A Java **interface** is a contract: "anything that implements me has these methods." It's the closest equivalent of a Swift **protocol** and a Kotlin **interface** ([§14](#14-ios-example-java-vs-swift)).

**Equality contract:** if you override `equals`, you must override `hashCode` so that equal objects have equal hash codes. Otherwise `HashMap` and `HashSet` silently break ([HashMap](../../02-data-structures/09-hashmap/README.md)). Records do this for you, which is one reason to prefer them for data.

### 5.4 Generics, Erasure and Variance

**Generics** let one class or method work with many types while keeping type checks: `List<String>` only accepts strings.

Two rules surprise newcomers:

* **Generics are invariant.** A `List<CardPayment>` is **not** a `List<Payment>`, even though every `CardPayment` is a `Payment`. If it were, you could add a `UpiPayment` to a list of cards.
* **Type erasure.** Type arguments exist only at compile time. At runtime, `List<String>` and `List<Integer>` are both just `List`.

**Wildcards** recover flexibility. The rule of thumb is **PECS — Producer `extends`, Consumer `super`**:

<!-- diagram: diagrams/08-generics-pecs.mmd -->
```mermaid
flowchart TB
    G["List of T"] --> P["List of ? extends Payment<br/>Producer: read Payments<br/>cannot add"]
    G --> CS["List of ? super CardPayment<br/>Consumer: add CardPayments<br/>reads give Object"]
    G --> E["at runtime: just List<br/>type arguments erased"]
    P --> R1["copyAll(src: ? extends T,<br/>dst: ? super T)"]
    CS --> R1
```

```java
import java.util.ArrayList;
import java.util.List;

public class Variance {
    interface Payment { long amountPaise(); }
    record CardPayment(long amountPaise, String last4) implements Payment { }
    record UpiPayment(long amountPaise, String vpa) implements Payment { }

    /** Sums any list of Payments. The list only produces values: "? extends". */
    static long total(List<? extends Payment> payments) {
        long sum = 0;
        for (Payment p : payments) sum += p.amountPaise();
        return sum;
    }

    /** Adds a refund to any list that can hold CardPayments. It consumes values: "? super". */
    static void addRefund(List<? super CardPayment> sink) {
        sink.add(new CardPayment(-5_000, "4242"));
    }

    /** Generic method with a bounded type parameter: returns the same type it receives. */
    static <T extends Payment> T largest(List<T> items) {
        T best = items.get(0);
        for (T item : items) if (item.amountPaise() > best.amountPaise()) best = item;
        return best;
    }

    public static void main(String[] args) {
        List<CardPayment> cards = List.of(new CardPayment(10_000, "4242"), new CardPayment(25_000, "1881"));
        List<UpiPayment> upi = List.of(new UpiPayment(7_500, "riya@okbank"));
        System.out.println(total(cards) + total(upi));   // 42500

        // List<Payment> bad = cards;                    // compile error: generics are invariant
        List<Payment> ledger = new ArrayList<>();
        addRefund(ledger);
        System.out.println(ledger);                      // [CardPayment[amountPaise=-5000, last4=4242]]
        System.out.println(largest(cards).last4());      // 1881

        System.out.println(new ArrayList<String>().getClass() == new ArrayList<Integer>().getClass()); // true
    }
}
```

What happens internally:

* `total` accepts `List<CardPayment>` and `List<UpiPayment>` because `? extends Payment` means "a list of some subtype of `Payment`" — safe to read as `Payment`, unsafe to add to, so the compiler forbids adding.
* `addRefund` accepts `List<Payment>` or `List<Object>`: anything that can store a `CardPayment`.
* `largest` returns `T`, so the caller gets a `CardPayment` back and can call `last4()` without a cast.
* The last line prints `true`: erasure means both are the same runtime class. That's why you can't write `new T()` or `if (x instanceof List<String>)`.

> **Note:** Kotlin expresses the same ideas with `out` (producer) and `in` (consumer), and can declare them once on the class ([Kotlin §5.6](../kotlin/README.md#56-generics-and-variance)).

### 5.5 Collections

The **Collections Framework** separates *interfaces* (what you can do) from *implementations* (how it's stored, and therefore how fast it is).

<!-- diagram: diagrams/09-collections.mmd -->
```mermaid
flowchart TB
    CO["Collection"] --> L["List<br/>ordered, indexed"]
    CO --> S["Set<br/>unique"]
    CO --> Q["Queue / Deque"]
    L --> AL["ArrayList<br/>array"]
    S --> HS["HashSet<br/>hash table"]
    S --> TS["TreeSet<br/>red-black tree"]
    Q --> AD["ArrayDeque<br/>ring buffer"]
    AL ~~~ M
    M["Map<br/>key → value"] --> HM["HashMap<br/>hash table"]
    M --> LHM["LinkedHashMap<br/>LRU-ready"]
```

```java
import java.util.*;

public class CollectionsTour {
    public static void main(String[] args) {
        List<String> methods = new ArrayList<>(List.of("UPI", "CARD", "WALLET", "CARD"));
        Set<String> unique = new LinkedHashSet<>(methods);     // keeps insertion order
        System.out.println(unique);                            // [UPI, CARD, WALLET]

        Map<String, Integer> counts = new HashMap<>();
        for (String m : methods) counts.merge(m, 1, Integer::sum);
        System.out.println(new TreeMap<>(counts));             // {CARD=2, UPI=1, WALLET=1}

        try {
            for (String m : methods) if (m.equals("CARD")) methods.remove(m);
        } catch (ConcurrentModificationException e) {
            System.out.println("ConcurrentModificationException");
        }
        methods.removeIf(m -> m.equals("CARD"));               // the safe way
        System.out.println(methods);                           // [UPI, WALLET]

        List<String> fixed = List.of("UPI", "CARD");
        try {
            fixed.add("BNPL");
        } catch (UnsupportedOperationException e) {
            System.out.println("List.of is immutable");        // List.of is immutable
        }
    }
}
```

What happens internally:

* `merge(key, 1, Integer::sum)` inserts 1 for a new key or adds 1 to the existing value — one hash lookup instead of `get` then `put`.
* Removing from an `ArrayList` while a for-each loop iterates it changes its internal `modCount`; the iterator notices on its next step and throws `ConcurrentModificationException`. `removeIf` removes safely in one pass.
* `List.of`, `Set.of` and `Map.of` (Java 9+) create **unmodifiable** collections. They also reject `null` elements.

> **Note:** `ConcurrentModificationException` usually has nothing to do with threads — it's a single-threaded iteration bug. For true multi-threaded access, use `ConcurrentHashMap` or `CopyOnWriteArrayList` ([Concurrency Basics](../../01-computer-science-foundations/07-concurrency-basics/README.md)).

### 5.6 Lambdas, Functional Interfaces and Streams

A **functional interface** has exactly one abstract method — `Runnable`, `Comparator<T>`, `Predicate<T>`, `Function<T, R>`. A **lambda** (`x -> x * 2`) or **method reference** (`String::length`) is a compact way to create one.

A **stream** is a pipeline over a collection: `filter`, `map`, `collect`. Intermediate steps are **lazy** — nothing runs until a terminal step like `collect` or `count`.

```java
import java.util.List;
import java.util.TreeMap;
import java.util.function.Function;
import java.util.function.Predicate;
import java.util.stream.Collectors;

public class Lambdas {
    record Txn(String merchant, long amountPaise, boolean success) { }

    public static void main(String[] args) {
        List<Txn> txns = List.of(
                new Txn("chai-point", 4_000, true),
                new Txn("book-store", 55_000, false),
                new Txn("chai-point", 6_000, true),
                new Txn("metro", 3_000, true));

        Predicate<Txn> succeeded = Txn::success;               // method reference
        Function<Txn, String> byMerchant = t -> t.merchant();   // lambda

        TreeMap<String, Long> revenue = txns.stream()
                .filter(succeeded)
                .collect(Collectors.groupingBy(byMerchant, TreeMap::new,
                        Collectors.summingLong(Txn::amountPaise)));
        System.out.println(revenue);                           // {chai-point=10000, metro=3000}

        long failed = txns.stream().filter(succeeded.negate()).count();
        System.out.println(failed);                            // 1

        int[] counter = {0};
        Runnable tick = () -> counter[0]++;                    // captured variables must be effectively final
        tick.run();
        tick.run();
        System.out.println(counter[0]);                        // 2
    }
}
```

What happens internally:

* On the JVM, each lambda is linked lazily through `invokedynamic`; on Android, D8 desugars it into a small synthetic class.
* A lambda that captures nothing is usually a single shared instance; one that captures variables allocates an object each time it's created.
* Captured local variables must be **effectively final**. The `int[] counter` trick works because the array reference is final — only its contents change. In production, prefer an `AtomicInteger` or a field.
* Streams allocate pipeline objects and box primitives unless you use `IntStream`/`LongStream`. In hot paths on Android, such as `onDraw` or scrolling, a plain loop is cheaper.

### 5.7 Exceptions: Checked vs Unchecked

<!-- diagram: diagrams/10-exceptions.mmd -->
```mermaid
flowchart TB
    T["Throwable"] --> E["Exception<br/>checked: must catch or declare"]
    T --> ER["Error<br/>OutOfMemoryError, StackOverflowError<br/>do not catch"]
    E --> IO["IOException<br/>network, files"]
    E --> RT["RuntimeException<br/>unchecked: bugs"]
    RT --> NPE["NullPointerException"]
    RT --> IAE["IllegalArgumentException"]
    RT --> ISE["IllegalStateException"]
```

* **Checked exceptions** (subclasses of `Exception` but not `RuntimeException`, like `IOException`) must be caught or declared with `throws`. They model *expected* failures: the network, files.
* **Unchecked exceptions** (`RuntimeException` and subclasses) signal *bugs*: `NullPointerException`, `IllegalArgumentException`, `IllegalStateException`.
* **Errors** (`OutOfMemoryError`, `StackOverflowError`) mean the runtime itself is in trouble. Don't catch them.

```java
import java.io.IOException;
import java.math.BigDecimal;

public class Errors {
    /** Checked: callers must plan for a flaky network. */
    static String fetchStatus(String paymentId) throws IOException {
        if (paymentId.startsWith("net_")) throw new IOException("timeout talking to bank");
        return "CAPTURED";
    }

    /** Unchecked: a blank amount is the caller's bug. */
    static long toPaise(String rupees) {
        if (rupees.isBlank()) throw new IllegalArgumentException("amount is blank");
        return new BigDecimal(rupees).movePointRight(2).longValueExact();
    }

    static final class AuditLog implements AutoCloseable {
        AuditLog() { System.out.println("audit opened"); }
        void write(String line) { System.out.println("audit: " + line); }
        @Override public void close() { System.out.println("audit closed"); }
    }

    public static void main(String[] args) {
        for (String id : new String[] {"pay_1", "net_2"}) {
            try (AuditLog log = new AuditLog()) {           // try-with-resources
                log.write(id + " -> " + fetchStatus(id));
            } catch (IOException e) {
                System.out.println("retry later: " + e.getMessage());
            } finally {
                System.out.println("done " + id);
            }
        }
        System.out.println(toPaise("499.50"));             // 49950
        try {
            toPaise(" ");
        } catch (IllegalArgumentException e) {
            System.out.println("bug: " + e.getMessage());  // bug: amount is blank
        }
    }
}
```

Output:

```text
audit opened
audit: pay_1 -> CAPTURED
audit closed
done pay_1
audit opened
audit closed
retry later: timeout talking to bank
done net_2
49950
bug: amount is blank
```

What happens internally:

* `try (AuditLog log = …)` calls `close()` automatically — **before** the `catch` block runs, and even if an exception was thrown. That's why `audit closed` appears before `retry later`.
* `finally` always runs last, success or failure.
* Creating an exception captures the stack trace, which is relatively expensive. Don't use exceptions for normal control flow in hot loops.

> **Clarification:** Checked exceptions are controversial. They make failure explicit, but they don't compose well with lambdas (`Function` can't throw `IOException`) and teams often "handle" them by swallowing: `catch (IOException e) { }`. Kotlin has **no** checked exceptions and uses `Result` or sealed types instead ([Kotlin §5.8](../kotlin/README.md#58-errors-exceptions-and-result)).

### 5.8 Concurrency: Threads, Executors and Futures

A **thread** is an independent path of execution with its own stack. On Android, the **main thread** (UI thread) draws the screen; blocking it for about 5 seconds triggers an "Application Not Responding" (ANR) dialog. So network, disk and heavy computation must run elsewhere.

Java's tools, from low-level to high-level:

| Tool | Use |
| ---- | --- |
| `Thread` | Raw thread; rarely created directly in apps |
| `ExecutorService` | A pool of reusable threads that runs submitted tasks |
| `Future` / `CompletableFuture` | A handle to a result that will exist later; `CompletableFuture` chains steps |
| `synchronized`, `ReentrantLock` | Mutual exclusion around shared state |
| `volatile` | Makes writes to one field visible to other threads |
| `AtomicInteger`, `ConcurrentHashMap` | Lock-free or fine-grained thread-safe building blocks |

<!-- diagram: diagrams/11-executor-main-thread.mmd -->
```mermaid
sequenceDiagram
    participant UI as Main thread
    participant W as Pool thread
    participant API as PayFlow API
    UI->>W: executor.submit(task)
    W->>API: blocking HTTP call
    API-->>W: status JSON
    W->>UI: handler.post(update)
    UI->>UI: render status
```

```java
import java.util.List;
import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicInteger;

public class Concurrency {
    public static void main(String[] args) throws Exception {
        ExecutorService pool = Executors.newFixedThreadPool(4);
        try {
            // 1. Run three fraud checks in parallel and wait for all of them.
            List<Callable<Integer>> checks = List.of(
                    () -> { Thread.sleep(100); return 10; },    // device score
                    () -> { Thread.sleep(150); return 25; },    // velocity score
                    () -> { Thread.sleep(50); return 5; });     // geo score
            long start = System.nanoTime();
            int risk = 0;
            for (Future<Integer> f : pool.invokeAll(checks)) risk += f.get();
            long ms = (System.nanoTime() - start) / 1_000_000;
            System.out.println("risk = " + risk);                         // risk = 40
            System.out.println("parallel: " + (ms < 290));                // parallel: true

            // 2. Shared counter: atomic vs plain.
            AtomicInteger approved = new AtomicInteger();
            CountDownLatch done = new CountDownLatch(4);
            for (int t = 0; t < 4; t++) {
                pool.execute(() -> {
                    for (int i = 0; i < 100_000; i++) approved.incrementAndGet();
                    done.countDown();
                });
            }
            done.await();
            System.out.println("approved = " + approved.get());           // approved = 400000

            // 3. A CompletableFuture pipeline.
            String receipt = CompletableFuture
                    .supplyAsync(() -> "pay_42", pool)
                    .thenApply(id -> id + ":captured")
                    .thenApply(String::toUpperCase)
                    .get(1, TimeUnit.SECONDS);
            System.out.println(receipt);                                  // PAY_42:CAPTURED
        } finally {
            pool.shutdown();
        }
    }
}
```

What happens internally:

* `invokeAll` hands each `Callable` to a pool thread. Total time is roughly the **slowest** check (~150 ms), not the sum (~300 ms).
* `incrementAndGet` uses a hardware compare-and-swap, so no update is lost. A plain `count++` on a shared `int` is three steps (read, add, write) and can lose updates when threads interleave.
* `shutdown()` in `finally` lets queued tasks finish, then stops the threads. Forgetting it keeps threads alive — a leak in a long-running app.

### Virtual Threads (JVM only)

Java 21 added **virtual threads**: very cheap threads scheduled by the JVM onto a few OS threads, so blocking code scales to many thousands of concurrent tasks.

```java
import java.util.concurrent.Executors;
import java.util.concurrent.atomic.AtomicInteger;

public class VirtualThreads {
    public static void main(String[] args) {
        AtomicInteger finished = new AtomicInteger();
        try (var executor = Executors.newVirtualThreadPerTaskExecutor()) {   // JDK 21+, not Android
            for (int i = 0; i < 10_000; i++) {
                executor.submit(() -> {
                    Thread.sleep(100);              // blocks a virtual thread, not an OS thread
                    return finished.incrementAndGet();
                });
            }
        }                                            // close() waits for all tasks
        System.out.println(finished.get());          // 10000
    }
}
```

What happens internally:

* When a virtual thread blocks in `sleep` or I/O, the JVM unmounts it and runs another on the same OS thread.
* 10,000 tasks finish in a fraction of a second instead of needing 10,000 OS threads.

> **Note:** This is a server/desktop JVM feature. On Android, the equivalent tool is **Kotlin coroutines** ([Kotlin §5.9](../kotlin/README.md#59-coroutines-and-structured-concurrency)).

---

## 6. Step-by-Step Execution

Let's trace a small PayFlow pipeline that uses records, an enum, a switch expression, a sealed interface and pattern matching.

<!-- diagram: diagrams/13-payment-trace.mmd -->
```mermaid
flowchart TB
    R["new PaymentRequest<br/>record, compact constructor validates"] --> RT["route(method)<br/>switch expression"]
    RT --> AU["authorize()<br/>returns sealed Result"]
    AU --> A1["Approved"]
    AU --> A2["Declined"]
    A1 --> M["describe(result)<br/>pattern-matching switch"]
    A2 --> M
    M --> O["receipt text<br/>printed"]
```

```java
import java.math.BigDecimal;
import java.util.List;

public class PayFlowPipeline {
    enum Method { UPI, CARD, NET_BANKING }

    /** Immutable request; the compact constructor validates every instance. */
    record PaymentRequest(String id, BigDecimal amount, Method method) {
        PaymentRequest {
            if (amount.signum() <= 0) throw new IllegalArgumentException("amount must be positive");
            amount = amount.setScale(2);           // normalise rupees to 2 decimal places
        }
    }

    sealed interface Result permits Approved, Declined { }
    record Approved(String id, String gateway, String authCode) implements Result { }
    record Declined(String id, String reason) implements Result { }

    static final BigDecimal LIMIT = new BigDecimal("100000");

    static String route(Method method) {
        return switch (method) {                   // switch expression: must cover every case
            case UPI -> "upi-switch";
            case CARD -> "card-network";
            case NET_BANKING -> "bank-gateway";
        };
    }

    static Result authorize(PaymentRequest req) {
        String gateway = route(req.method());
        if (req.amount().compareTo(LIMIT) > 0) return new Declined(req.id(), "limit exceeded");
        return new Approved(req.id(), gateway, "AUTH-" + req.id().toUpperCase());
    }

    static String describe(Result result) {
        return switch (result) {                   // pattern matching: exhaustive over the sealed type
            case Approved a -> "APPROVED " + a.id() + " via " + a.gateway() + " (" + a.authCode() + ")";
            case Declined d -> "DECLINED " + d.id() + ": " + d.reason();
        };
    }

    public static void main(String[] args) {
        var requests = List.of(
                new PaymentRequest("pay_1", new BigDecimal("499.5"), Method.UPI),
                new PaymentRequest("pay_2", new BigDecimal("250000"), Method.CARD));
        for (var req : requests) {
            System.out.println(req);
            System.out.println(describe(authorize(req)));
        }
        try {
            new PaymentRequest("pay_3", BigDecimal.ZERO, Method.CARD);
        } catch (IllegalArgumentException e) {
            System.out.println("rejected: " + e.getMessage());
        }
    }
}
```

Output (JDK 21+):

```text
PaymentRequest[id=pay_1, amount=499.50, method=UPI]
APPROVED pay_1 via upi-switch (AUTH-PAY_1)
PaymentRequest[id=pay_2, amount=250000.00, method=CARD]
DECLINED pay_2: limit exceeded
rejected: amount must be positive
```

**Step 1:** The JVM loads `PayFlowPipeline` and calls `main`. `List.of(…)` needs two `PaymentRequest` objects, so the nested record class is loaded and initialized.

**Step 2:** `new PaymentRequest("pay_1", 499.5, UPI)` runs the **compact constructor**. The amount is positive, so it's reassigned to `499.50` (scale 2) before the generated constructor stores the fields. Fields of a record are `final` — the object is now immutable.

**Step 3:** `System.out.println(req)` calls the record's generated `toString()`: `PaymentRequest[id=pay_1, amount=499.50, method=UPI]`.

**Step 4:** `authorize` calls `route(UPI)`. The switch expression compiles to a jump table over the enum's ordinal and yields `"upi-switch"`. If someone later adds `Method.BNPL`, this switch stops compiling until it handles the new case — that's the benefit of switch *expressions* over old `switch` statements.

**Step 5:** `499.50.compareTo(100000)` is negative, so `authorize` returns an `Approved` record.

**Step 6:** `describe` switches over the **sealed** `Result`. Because `permits` lists only `Approved` and `Declined`, the compiler knows the switch is exhaustive and needs no `default`. `case Approved a` both tests the type and binds `a`.

**Step 7:** The second request (₹2,50,000) exceeds the limit, so `Declined` flows through the same steps.

**Step 8:** Constructing `pay_3` with zero fails inside the compact constructor. No invalid `PaymentRequest` ever exists — validation in the constructor is a strong guarantee for money types.

> **Note:** On Android, records and sealed types depend on toolchain support and pattern matching for `switch` needs further verification ([§4.5](#45-which-java-features-work-on-android)). In Kotlin, the same design is `data class` + `sealed interface` + `when`, available on every Android version.

---

## 7. Performance and Time Complexity

The language is not the bottleneck; choices inside it are. The cost of each operation depends on the data structure behind it.

| Operation | `ArrayList` | `LinkedList` | `HashMap` / `HashSet` | `TreeMap` / `TreeSet` |
| --------- | ----------: | -----------: | --------------------: | --------------------: |
| Get by index | O(1) | O(n) | — | — |
| Add at end | O(1) amortized | O(1) | O(1) average | O(log n) |
| Insert / remove at front | O(n) | O(1) | — | — |
| Contains / lookup | O(n) | O(n) | O(1) average | O(log n) |

Why:

* **`ArrayList` get** is O(1) because elements sit in one array: the address is `base + index × size`. **Insert at front** is O(n) because every later element shifts ([Arrays](../../02-data-structures/01-arrays/README.md)).
* **`HashMap` lookup** is O(1) on average because the hash picks a bucket directly. With a bad `hashCode` (say, every key returns 0), all keys share one bucket. Java 8+ turns large buckets into balanced trees, so the worst case is O(log n), not O(n).
* **`TreeMap`** is a red-black tree: each operation walks one root-to-leaf path of height O(log n), and it keeps keys sorted.
* **`LinkedList`** looks O(1) for inserts, but each node is a separate heap object scattered in memory, so iteration has poor cache locality ([CPU Cache](../../01-computer-science-foundations/02-cpu-cache/README.md)). `ArrayList` or `ArrayDeque` is almost always faster in practice.

Hidden costs that grow with n:

| Pattern | Cost | Better |
| ------- | ---: | ------ |
| `s = s + x` in a loop | O(n²) total — each step copies the whole string | `StringBuilder` |
| `List<Integer>` with millions of entries | One object per element | `int[]` or `IntArray`-style primitive arrays |
| `list.contains` inside a loop | O(n × m) | Build a `HashSet` once: O(n + m) |
| Streams in a per-frame path | Allocations every frame → GC | Plain loop |

---

## 8. Memory and Space

Java manages memory for you, but it doesn't make memory free. Full detail lives in [Memory Fundamentals](../../01-computer-science-foundations/01-memory-fundamentals/README.md) and [Space Complexity](../../01-computer-science-foundations/05-space-complexity/README.md); here are the Java-specific points.

### Object Overhead

Every object carries a **header** (type pointer, lock and GC bits) — on typical 64-bit runtimes, roughly 8–16 bytes before any fields. So:

| Value | Approximate size |
| ----- | ---------------: |
| `int` in an `int[]` | 4 bytes |
| `Integer` in a `List<Integer>` | ~16 bytes for the object + ~4–8 bytes for the reference |
| Empty `HashMap` entry | Several dozen bytes per key/value pair |

> **Real hardware caveat:** Exact sizes depend on the runtime (HotSpot vs ART), pointer compression and alignment. Use these as orders of magnitude, and measure with the Android Studio Memory Profiler.

### Garbage Collection on ART

* The GC frees objects that are no longer **reachable** from **GC roots**: thread stacks, static fields, JNI references.
* Modern ART uses a **concurrent** collector, so most work happens alongside your app, with short pauses. Allocating heavily in a frame callback still costs CPU and can cause jank.
* Each app has a **heap limit** set by the device (often a few hundred MB on modern phones). Exceeding it throws `OutOfMemoryError`.

### Leaks Are Still Possible

GC only frees *unreachable* objects. A **leak** is an object you no longer need that is still reachable:

* A `static` field holding an `Activity` or `View`.
* A non-static inner class or anonymous `Runnable` (which holds an implicit reference to its outer `Activity`) posted to a `Handler` with a delay or running on a background thread.
* Listeners registered and never unregistered.

**LeakCanary** detects retained `Activity`, `Fragment` and `ViewModel` instances automatically in debug builds.

### The Java Memory Model (Visibility)

The **Java Memory Model (JMM)** defines when a write by one thread becomes visible to another. Without synchronization, the compiler and CPU may reorder or cache writes, so another thread can see stale values.

<!-- diagram: diagrams/12-happens-before.mmd -->
```mermaid
flowchart TB
    W["Thread A<br/>result = data<br/>ready = true"] --> Q{"is ready<br/>volatile?"}
    Q -->|"no"| X["Thread B may see stale ready<br/>or a half-built result"]
    Q -->|"yes"| OK["write of ready happens-before<br/>B's read of ready<br/>B sees result too"]
    OK --> T["other edges:<br/>synchronized unlock → lock<br/>Thread.start · join · Future.get"]
```

* `volatile` guarantees visibility and ordering for one field, but **not** atomicity: `volatile int count; count++` can still lose updates.
* `synchronized` blocks, `Lock`s, `Thread.start`/`join`, `Future.get` and concurrent collections all create **happens-before** edges.

---

## 9. Advantages and Risks

### Advantages

* **Mature and stable** — decades of libraries, tools and answers.
* **Readable by everyone** — explicit types and few surprises.
* **Same runtime as Kotlin** — 100% interoperable, so migration can be gradual.
* **Excellent tooling** — profilers, debuggers, static analysis, R8 optimization.

### Risks and Interview Pitfalls

| Pitfall | What goes wrong | Fix |
| ------- | --------------- | --- |
| No null safety | `NullPointerException` is a top crash cause | Annotations, `Optional` returns, Kotlin |
| `==` on `String` / `Integer` | Compares identity, works "sometimes" | `equals` / `Objects.equals` |
| `equals` without `hashCode` | Objects vanish from `HashMap` / `HashSet` | Override both, or use records |
| `double` for money | `0.1 + 0.2 != 0.3` | `BigDecimal` or `long` minor units |
| Mutating a list while iterating | `ConcurrentModificationException` | `removeIf` or an explicit `Iterator.remove()` |
| Swallowed checked exceptions | Silent failures | Rethrow, wrap, or log with context |
| Anonymous inner class in an `Activity` | Leaks the `Activity` | Static nested class, `WeakReference`, lifecycle-aware components |
| Raw types (`List` instead of `List<String>`) | `ClassCastException` at runtime | Always use type arguments |
| `volatile` assumed atomic | Lost updates | `AtomicInteger` / locks |
| Using a JDK API not on the device | `NoSuchMethodError` on old Android | Check API level, desugaring, lint |

---

## Part II — Platform Examples

Sections 10–15 compare Java with, or connect it to, each platform language. Sections 16–18 show Java code for each domain.

---

## 10. Kotlin Example: Java and Kotlin Interop

Kotlin and Java compile to the same bytecode and call each other directly. Two things shape how each side sees the other:

* **Nullability annotations** on Java code tell Kotlin whether a value may be `null`.
* **`@Jvm*` annotations** on Kotlin code control how Java sees it.

<!-- diagram: diagrams/14-java-kotlin-interop.mmd -->
```mermaid
flowchart TB
    J["Java method<br/>String getId()"] --> Q{"annotated?"}
    Q -->|"no"| P["Kotlin sees String!<br/>platform type"]
    Q -->|"@Nullable"| N["Kotlin sees<br/>String?"]
    Q -->|"@NonNull"| NN["Kotlin sees<br/>String"]
    N ~~~ K
    K["Kotlin companion fun<br/>with default params"] --> JS["@JvmStatic<br/>Java: Config.live()"]
    K --> JO["@JvmOverloads<br/>Java gets overloads"]
```

```java
// PaymentStore.java — a Java class used from Kotlin
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;
import java.util.HashMap;
import java.util.Map;

public class PaymentStore {
    private final Map<String, String> statuses = new HashMap<>();

    public void save(@NotNull String id, @NotNull String status) { statuses.put(id, status); }

    /** Annotated: Kotlin sees the return type as String?. */
    public @Nullable String find(@NotNull String id) { return statuses.get(id); }

    /** Not annotated: Kotlin sees a platform type, String!. */
    public String legacyFind(String id) { return statuses.get(id); }
}
```

```kotlin
// Config.kt — a Kotlin class designed to be called from Java
class Config @JvmOverloads constructor(
    val env: String,
    val timeoutMs: Long = 10_000,
) {
    companion object {
        /** @JvmStatic lets Java write Config.live() instead of Config.Companion.live(). */
        @JvmStatic fun live(): Config = Config("live")
    }
}

fun main() {
    val store = PaymentStore()
    store.save("pay_1", "CAPTURED")

    val found: String? = store.find("pay_9")     // the compiler forces String?
    println(found ?: "unknown")                  // unknown

    val legacy = store.legacyFind("pay_9")       // String! — Kotlin can't know
    println(legacy?.length)                      // null

    try {
        val sure: String = store.legacyFind("pay_9")  // Kotlin inserts a null check here
        println(sure)
    } catch (e: NullPointerException) {
        println("NPE at the Kotlin boundary")    // NPE at the Kotlin boundary
    }
}
```

```java
// Checkout.java — Java calling the Kotlin Config
public class Checkout {
    public static void main(String[] args) {
        Config a = new Config("sandbox");          // @JvmOverloads generated this overload
        Config b = Config.live();                  // @JvmStatic
        System.out.println(a.getEnv() + " " + a.getTimeoutMs()); // sandbox 10000
        System.out.println(b.getEnv());                         // live
    }
}
```

What happens internally:

* `@Nullable` becomes `String?` in Kotlin; `@NotNull` becomes `String`. Unannotated Java returns become a **platform type** `String!`: Kotlin lets you treat it as either, and if you choose non-null and it's `null`, Kotlin's generated null check throws immediately at the assignment — not later, deep in your code.
* Kotlin properties (`val env`) appear to Java as getters (`getEnv()`).
* Without `@JvmOverloads`, Java would have to pass every constructor argument, because Java has no default parameters.

> **Note:** Annotate every public Java API with nullability. AndroidX uses `androidx.annotation.Nullable` / `NonNull`, which Kotlin also understands. More interop detail: [Kotlin §10](../kotlin/README.md#10-java-example-kotlin-and-java-interop).

---

## 11. Dart Example: Java vs Dart

Dart (Flutter's language) and Java look alike — C-style syntax, classes, static types — but differ in the places that matter most for apps.

| Topic | Java | Dart |
| ----- | ---- | ---- |
| Null safety | None in the type system | **Sound null safety**: `String` vs `String?` |
| Concurrency | Shared-memory threads | Single-threaded event loop + **isolates** (no shared memory) |
| Async | `Future`, `CompletableFuture`, callbacks | `Future`, `Stream`, `async`/`await` built in |
| Everything an object? | No — primitives are separate | Yes — `int` is an object, no boxing in user code |
| Checked exceptions | Yes | No |
| Data classes | `record` | Plain classes, or code generation (`freezed`) / Dart 3 records for tuples |
| Closed hierarchies | `sealed interface` | `sealed class` + exhaustive `switch` |

The same sealed payment result in both languages:

```java
// Java 21
sealed interface Result permits Approved, Declined { }
record Approved(String id) implements Result { }
record Declined(String reason) implements Result { }

static String describe(Result r) {
  return switch (r) {
    case Approved a -> "ok " + a.id();
    case Declined d -> "failed: " + d.reason();
  };
}
```

```dart
// Dart 3
sealed class Result {}

class Approved extends Result {
  Approved(this.id);
  final String id;
}

class Declined extends Result {
  Declined(this.reason);
  final String reason;
}

String describe(Result r) => switch (r) {
      Approved(:final id) => 'ok $id',
      Declined(:final reason) => 'failed: $reason',
    };

void main() {
  print(describe(Approved('pay_1')));      // ok pay_1
  print(describe(Declined('limit')));      // failed: limit
}
```

What happens internally:

* Both compilers know every subtype of the sealed type, so both switches are checked for exhaustiveness.
* Dart's `Approved(:final id)` is an **object pattern** that destructures a field; Java's `case Approved a` binds the whole object.
* Java's threads share the heap and need locks; Dart isolates each have their own heap and communicate by messages, so Dart code has no data races on shared objects — but heavy work must move to another isolate to keep the UI smooth.

---

## 12. Android Example

*Android-only: these snippets need the Android SDK and AndroidX, and are not runnable on a desktop JVM.*

A Java `ViewModel` that loads EduVerse's timetable on a background executor and exposes it with `LiveData`:

```java
import androidx.lifecycle.LiveData;
import androidx.lifecycle.MutableLiveData;
import androidx.lifecycle.ViewModel;
import java.util.List;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

public class TimetableViewModel extends ViewModel {
    private final MutableLiveData<List<String>> lessons = new MutableLiveData<>();
    private final ExecutorService io = Executors.newSingleThreadExecutor();
    private final TimetableRepository repository;

    public TimetableViewModel(TimetableRepository repository) {
        this.repository = repository;
    }

    /** Read-only view for the UI. */
    public LiveData<List<String>> getLessons() { return lessons; }

    public void refresh() {
        io.execute(() -> {
            List<String> loaded = repository.loadToday();   // blocking disk/network work
            lessons.postValue(loaded);                       // thread-safe hand-off to the main thread
        });
    }

    @Override
    protected void onCleared() {
        io.shutdownNow();                                    // stop work when the screen is gone for good
    }
}
```

```java
// In the Activity
viewModel.getLessons().observe(this, lessons -> adapter.submitList(lessons));
```

What happens internally:

* The `ViewModel` survives configuration changes like rotation, so the load isn't repeated.
* `postValue` queues the value onto the main thread; `setValue` may only be called on the main thread.
* `observe(this, …)` is **lifecycle-aware**: it delivers values only while the `Activity` is started and removes the observer when the `Activity` is destroyed — avoiding the classic anonymous-listener leak.
* The lambda captures `this` (the `ViewModel`), not the `Activity`, so the background task can't leak the screen.

> **Note:** New Android code is usually Kotlin with `StateFlow` and coroutines ([Kotlin §12](../kotlin/README.md#12-android-example)). Recognising this Java pattern is essential for working in older modules. Platform details: [Android](../../04-mobile-platform/android/README.md).

---

## 13. Flutter Example: A Java Platform Channel

*Android-only: this is the Android side of a Flutter plugin.*

Flutter apps reach native Android APIs through **platform channels**. The Android side of a plugin can be written in Java:

```java
import android.os.Handler;
import android.os.Looper;
import androidx.annotation.NonNull;
import io.flutter.embedding.engine.plugins.FlutterPlugin;
import io.flutter.plugin.common.MethodCall;
import io.flutter.plugin.common.MethodChannel;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

public class PayFlowPlugin implements FlutterPlugin, MethodChannel.MethodCallHandler {
    private MethodChannel channel;
    private final ExecutorService io = Executors.newSingleThreadExecutor();
    private final Handler main = new Handler(Looper.getMainLooper());

    @Override
    public void onAttachedToEngine(@NonNull FlutterPluginBinding binding) {
        channel = new MethodChannel(binding.getBinaryMessenger(), "payflow/sdk");
        channel.setMethodCallHandler(this);
    }

    @Override
    public void onMethodCall(@NonNull MethodCall call, @NonNull MethodChannel.Result result) {
        if ("deviceRiskScore".equals(call.method)) {
            io.execute(() -> {
                int score = DeviceSignals.computeRiskScore();   // slow, off the main thread
                main.post(() -> result.success(score));         // reply on the main thread
            });
        } else {
            result.notImplemented();
        }
    }

    @Override
    public void onDetachedFromEngine(@NonNull FlutterPluginBinding binding) {
        channel.setMethodCallHandler(null);
        io.shutdown();
    }
}
```

```dart
// Dart side
import 'package:flutter/services.dart';

const _channel = MethodChannel('payflow/sdk');

Future<int> deviceRiskScore() async =>
    await _channel.invokeMethod<int>('deviceRiskScore') ?? 0;
```

What happens internally:

* `invokeMethod` encodes the call with the standard message codec and sends it to the Android side; the Dart `Future` completes when `result.success` is called.
* Channel handlers are invoked on the platform's main thread, so blocking work goes to the executor and the reply is posted back to the main thread.
* `onDetachedFromEngine` clears the handler and stops the executor so the plugin doesn't outlive the Flutter engine.

---

## 14. iOS Example: Java vs Swift

iOS engineers moving to Android (and vice versa) map concepts between Java and Swift:

| Java | Swift | Difference to remember |
| ---- | ----- | ---------------------- |
| `interface` | `protocol` | Swift protocols can be adopted by structs and enums, and extended with default implementations via extensions |
| `class` (always a reference) | `class` (reference) or `struct` (value) | Swift structs are copied; Java has no user-defined value types |
| `record` | `struct` with `Equatable` / `Hashable` | Both give value-based equality |
| `null` anywhere | `Optional` (`String?`) | Swift forces unwrapping |
| Checked exceptions + `throws` | `throws` + `try` | Swift errors are values; every throwing call is marked with `try` |
| Garbage collection | ARC (reference counting) | Swift frees objects immediately, but reference cycles leak unless broken with `weak` |
| Threads + executors | `async`/`await`, actors, GCD | Swift checks data races at compile time in strict concurrency mode |

The same "payment gateway" contract in both:

```java
// Java
public interface Gateway {
    String name();
    default String describe() { return "Gateway " + name(); }
}

public final class UpiGateway implements Gateway {
    @Override public String name() { return "UPI"; }
}
```

```swift
// Swift
protocol Gateway {
    var name: String { get }
}

extension Gateway {
    func describe() -> String { "Gateway \(name)" }   // default implementation
}

struct UpiGateway: Gateway {                          // a value type can conform
    let name = "UPI"
}

print(UpiGateway().describe())                        // Gateway UPI
```

What happens internally:

* Java's `default` method and Swift's protocol extension both give implementers behaviour for free.
* `UpiGateway` in Swift is a `struct`, so it's copied on assignment and has no reference-counting overhead; in Java, every `UpiGateway` is a heap object reached by reference.
* Memory: a Java cycle (`A` ↔ `B`) is collected once unreachable; the same cycle between Swift classes leaks unless one side is `weak` ([References](../../01-computer-science-foundations/06-references/README.md)).

---

## 15. React Native Example: A Java Native Module

*Android-only: this is the Android side of a React Native native module.*

In React Native's New Architecture, a **Turbo Module** is declared once in TypeScript; **Codegen** generates a Java/Kotlin base class and C++ glue, and calls go through **JSI** (the JavaScript Interface) instead of the old asynchronous JSON bridge.

```ts
// NativePayFlowDevice.ts — the spec Codegen reads
import type { TurboModule } from 'react-native';
import { TurboModuleRegistry } from 'react-native';

export interface Spec extends TurboModule {
  riskScore(merchantId: string): Promise<number>;
}

export default TurboModuleRegistry.getEnforcing<Spec>('PayFlowDevice');
```

```java
// PayFlowDeviceModule.java — extends the base class Codegen generated from the spec
import androidx.annotation.NonNull;
import com.facebook.react.bridge.Promise;
import com.facebook.react.bridge.ReactApplicationContext;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

public class PayFlowDeviceModule extends NativePayFlowDeviceSpec {
    public static final String NAME = "PayFlowDevice";
    private final ExecutorService io = Executors.newSingleThreadExecutor();

    public PayFlowDeviceModule(ReactApplicationContext context) { super(context); }

    @NonNull @Override public String getName() { return NAME; }

    @Override
    public void riskScore(String merchantId, Promise promise) {
        io.execute(() -> {
            try {
                promise.resolve((double) DeviceSignals.computeRiskScore(merchantId));
            } catch (Exception e) {
                promise.reject("RISK_ERROR", e);
            }
        });
    }

    @Override
    public void invalidate() {        // module torn down (e.g. reload)
        io.shutdownNow();
        super.invalidate();
    }
}
```

```tsx
// RiskBadge.tsx
import { useEffect, useState } from 'react';
import { Text } from 'react-native';
import PayFlowDevice from './NativePayFlowDevice';

export function RiskBadge({ merchantId }: { merchantId: string }) {
  const [score, setScore] = useState<number | null>(null);

  useEffect(() => {
    let cancelled = false;
    PayFlowDevice.riskScore(merchantId).then((s) => {
      if (!cancelled) setScore(s);          // ignore results after unmount
    });
    return () => {
      cancelled = true;                     // cleanup on unmount or merchantId change
    };
  }, [merchantId]);

  return <Text>{score === null ? 'Checking…' : `Risk ${score}`}</Text>;
}
```

What happens internally:

* The JS `Promise` lives on the **JS heap** (managed by Hermes's GC); the Java module and its executor live on the **ART heap**. JSI connects them through C++ host objects, and neither GC can see the other's objects — so long-lived native resources must be released explicitly (`invalidate`).
* `Promise<number>` in the spec maps to a Java `Promise` parameter; JS numbers are doubles, so the module resolves a `double`.
* The `cancelled` flag in `useEffect` cleanup prevents a state update on an unmounted component when the native call finishes late.

More detail: [React Native](../../04-mobile-platform/react-native/README.md).

---

## 16. FinTech Example: Money and Idempotent Retries

PayFlow's Java core must never lose a paisa or charge twice.

```java
import java.io.IOException;
import java.math.BigDecimal;
import java.math.RoundingMode;
import java.util.HashMap;
import java.util.Map;
import java.util.UUID;

public class IdempotentCharge {
    /** A fake bank: the first call succeeds on the server but the response is lost. */
    static final class FlakyGateway {
        final Map<String, String> chargesByKey = new HashMap<>();
        int calls = 0;

        String charge(String idempotencyKey, BigDecimal amount) throws IOException {
            calls++;
            String existing = chargesByKey.get(idempotencyKey);
            if (existing != null) return existing;                    // same key → same charge
            String chargeId = "ch_" + (chargesByKey.size() + 1);
            chargesByKey.put(idempotencyKey, chargeId);
            if (calls == 1) throw new IOException("response lost");   // money moved, client never heard
            return chargeId;
        }
    }

    /** Retries with exponential backoff, reusing one idempotency key. */
    static String chargeWithRetry(FlakyGateway gateway, BigDecimal amount, int maxAttempts)
            throws IOException, InterruptedException {
        String key = UUID.randomUUID().toString();                    // one key per logical payment
        long delayMs = 50;
        for (int attempt = 1; ; attempt++) {
            try {
                return gateway.charge(key, amount);
            } catch (IOException e) {
                if (attempt == maxAttempts) throw e;
                System.out.println("attempt " + attempt + " failed: " + e.getMessage() + ", retry in " + delayMs + " ms");
                Thread.sleep(delayMs);
                delayMs *= 2;
            }
        }
    }

    public static void main(String[] args) throws Exception {
        System.out.println(0.1 + 0.2);                                       // 0.30000000000000004
        System.out.println(new BigDecimal("0.1").add(new BigDecimal("0.2"))); // 0.3

        BigDecimal amount = new BigDecimal("499.99");
        BigDecimal fee = amount.multiply(new BigDecimal("0.02")).setScale(2, RoundingMode.HALF_EVEN);
        System.out.println("fee = " + fee);                                  // fee = 10.00

        FlakyGateway gateway = new FlakyGateway();
        String chargeId = chargeWithRetry(gateway, amount, 3);
        System.out.println(chargeId + " after " + gateway.calls + " calls, charges = "
                + gateway.chargesByKey.size());                              // ch_1 after 2 calls, charges = 1
    }
}
```

Output:

```text
0.30000000000000004
0.3
fee = 10.00
attempt 1 failed: response lost, retry in 50 ms
ch_1 after 2 calls, charges = 1
```

What happens internally:

* `double` is binary floating point and can't represent 0.1 exactly. `BigDecimal` stores an unscaled integer plus a scale, so decimal arithmetic is exact. Always construct it from a **string**, never from a `double`.
* `setScale(2, HALF_EVEN)` rounds 9.9998 to 10.00 using banker's rounding, which avoids systematic upward bias across many transactions.
* The first `charge` succeeds on the "server" but throws, like a mobile network dropping the response. The retry reuses the **same idempotency key**, so the gateway returns `ch_1` instead of charging again. One payment, two calls, one charge.

---

## 17. EdTech Example: Grading and Attendance

```java
import java.util.List;
import java.util.Map;
import java.util.TreeMap;
import java.util.stream.Collectors;

public class Gradebook {
    record Answer(String student, String questionId, boolean correct) { }
    record Attendance(String student, int present, int total) {
        double percent() { return total == 0 ? 0 : 100.0 * present / total; }
    }

    public static void main(String[] args) {
        List<Answer> answers = List.of(
                new Answer("asha", "q1", true), new Answer("asha", "q2", true),
                new Answer("ravi", "q1", false), new Answer("ravi", "q2", true),
                new Answer("meera", "q1", true), new Answer("meera", "q2", false));

        Map<String, Long> scores = answers.stream()
                .filter(Answer::correct)
                .collect(Collectors.groupingBy(Answer::student, TreeMap::new, Collectors.counting()));
        System.out.println(scores);                       // {asha=2, meera=1, ravi=1}

        List<Attendance> register = List.of(
                new Attendance("asha", 38, 40), new Attendance("ravi", 27, 40), new Attendance("meera", 30, 40));
        List<String> atRisk = register.stream()
                .filter(a -> a.percent() < 75.0)
                .map(Attendance::student)
                .sorted()
                .toList();                                // Java 16+
        System.out.println(atRisk);                       // [ravi]
        System.out.printf("%.1f%%%n", register.get(1).percent());  // 67.5%
    }
}
```

What happens internally:

* `groupingBy(…, TreeMap::new, counting())` builds a sorted map in one pass: O(n log k) for n answers and k students.
* `Attendance.percent()` is a method on the record — records can have behaviour, not just fields. `100.0 * present / total` forces floating-point division; `present / total` alone would be integer division and give 0.
* `toList()` (Java 16) returns an unmodifiable list. On older Android toolchains, use `collect(Collectors.toList())`.

---

## 18. AI Example: On-Device Semantic Search

EduVerse's offline AI tutor finds the lesson notes closest to a student's question by comparing **embeddings** — arrays of floats produced by a model, where similar meanings have similar vectors.

```java
import java.util.ArrayList;
import java.util.List;
import java.util.PriorityQueue;

public class SemanticSearch {
    record Note(String title, float[] embedding) { }
    record Hit(String title, double score) { }

    /** Cosine similarity: 1.0 = same direction, 0 = unrelated. Uses primitive arrays, no boxing. */
    static double cosine(float[] a, float[] b) {
        double dot = 0, na = 0, nb = 0;
        for (int i = 0; i < a.length; i++) {
            dot += a[i] * b[i];
            na += a[i] * a[i];
            nb += b[i] * b[i];
        }
        return dot / (Math.sqrt(na) * Math.sqrt(nb));
    }

    /** Top-k with a min-heap of size k: O(n log k) instead of sorting all n notes. */
    static List<Hit> topK(List<Note> notes, float[] query, int k) {
        PriorityQueue<Hit> heap = new PriorityQueue<>((x, y) -> Double.compare(x.score(), y.score()));
        for (Note n : notes) {
            heap.offer(new Hit(n.title(), cosine(n.embedding(), query)));
            if (heap.size() > k) heap.poll();                      // drop the weakest
        }
        List<Hit> result = new ArrayList<>(heap);
        result.sort((x, y) -> Double.compare(y.score(), x.score()));
        return result;
    }

    public static void main(String[] args) {
        List<Note> notes = List.of(
                new Note("Photosynthesis", new float[] {0.9f, 0.1f, 0.0f}),
                new Note("Cell respiration", new float[] {0.7f, 0.3f, 0.1f}),
                new Note("Quadratic equations", new float[] {0.0f, 0.2f, 0.9f}));
        float[] question = {0.8f, 0.2f, 0.0f};                      // "how do plants make food?"
        for (Hit h : topK(notes, question, 2)) {
            System.out.printf("%s %.3f%n", h.title(), h.score());
        }
    }
}
```

Output:

```text
Photosynthesis 0.991
Cell respiration 0.979
```

What happens internally:

* `float[]` stores raw 4-byte floats contiguously. A `List<Float>` of 384-dimension embeddings would allocate 384 objects per note — several times the memory and much worse cache behaviour.
* The min-heap keeps only the best `k` results seen so far, so memory is O(k) and time O(n log k) ([Heap](../../02-data-structures/13-heap/README.md)).
* On a real device, embeddings come from an on-device model and a vector index would replace the linear scan for large note collections.

---

## 19. Company Lens

| Company | Hypothetical scenario |
| ------- | --------------------- |
| **Google** | If designing an Android platform library used by millions of apps, you would keep the public Java API annotated for nullability, so both Java and Kotlin callers get correct types. |
| **Stripe** | If designing an Android payments SDK, you would model amounts as integer minor units or `BigDecimal`, never `double`, and attach an idempotency key to every charge. |
| **Razorpay** | If designing a checkout SDK for merchants on old Java codebases, you would restrict the public API to features that desugar safely for the oldest supported API level. |
| **PhonePe** | If designing high-throughput transaction history screens, you would avoid boxing and per-frame stream allocations in list binding code. |
| **Juspay** | If designing a payment orchestration library shared across apps, you would expose Java-friendly callbacks alongside Kotlin APIs so every merchant can integrate. |
| **Physics Wallah** | If designing offline video downloads in a legacy Java module, you would move work to executors with lifecycle-aware cancellation to prevent leaks and ANRs. |

---

## 20. Architecture Insight

A Staff Engineer treats Java as **the runtime contract** underneath all JVM languages on Android, and as a language to maintain carefully rather than expand.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Language for new code | Java — no Kotlin stdlib, familiar to all | Kotlin — null safety, coroutines, less code |
| Modern Java features | Use records, switch expressions | Stay conservative for old API levels and toolchains |
| Errors | Checked exceptions — explicit | Unchecked + result types — composable |
| Concurrency | Executors and futures | Coroutines (from Kotlin callers) |
| Data modelling | Mutable POJOs with setters | Immutable records / value objects |

How experienced teams apply this:

* **Annotate nullability on every public Java API** — it's the cheapest crash reduction available.
* **Freeze, don't grow, legacy Java modules**: new features go in Kotlin, with interop tests at the boundary.
* **Model money with exact types** and validate in constructors.
* **Gate language features on the toolchain**: a lint check or CI build against the minimum API level catches missing APIs before users do.
* **Treat threads as resources**: every executor has an owner and a shutdown.

Experienced engineers ask:

> "Which Java caller — on which API level and toolchain — will compile against this?"

---

## 21. Design Decision Lab

**Scenario:** PayFlow is adding a new "saved cards" module to its Android SDK. The existing SDK core is Java. About 40% of merchants still integrate from Java code; the rest use Kotlin.

**Should the team:**

* **Option A** — Write the new module in Java, matching the existing core and avoiding a dependency on the Kotlin standard library?
* **Option B** — Write it in Kotlin with a deliberately Java-friendly public API (`@JvmOverloads`, `@JvmStatic`, callback interfaces alongside `suspend` functions)?

<!-- diagram: diagrams/15-sdk-language-decision.mmd -->
```mermaid
flowchart TB
    Start["new PayFlow Android<br/>SDK module"] --> A
    Start --> B
    subgraph A["Option A — stay in Java"]
        A1["no Kotlin stdlib dependency"] --> A2["more boilerplate, no null safety<br/>no coroutines for Kotlin callers"]
    end
    subgraph B["Option B — Kotlin, Java-friendly API"]
        B1["null safety, coroutines"] --> B2["@JvmOverloads, @JvmStatic,<br/>callback adapters for Java"]
    end
    A ~~~ B
    B --> Pick["Choose B"]
```

**Discussion:** Option A keeps one language and no extra dependency. But every new class repeats Java's weaknesses: nullability is a convention rather than a guarantee, async code means callbacks or futures, and Kotlin merchants get no `suspend` functions or `Flow`. The module also adds to a codebase the team is trying to shrink.

Option B gets null safety and coroutines internally. Java merchants see ordinary classes, overloads and listener interfaces, because Kotlin compiles to the same bytecode. The Kotlin standard library is already present in almost every modern Android app, and R8 removes the unused parts. The cost is discipline: the Java-facing API must be designed and tested from Java, ideally with a small Java sample app in CI.

Production SDK teams usually choose **Option B**, keeping the Java core stable and migrating it gradually behind the same public API.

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

* Java compiles to bytecode; Android converts it to DEX and runs it on ART with an interpreter, JIT and profile-guided AOT.
* Primitives hold values; references point to heap objects. Use `equals`, not `==`, for strings and boxed numbers.
* Java has no null safety — annotate, return `Optional`, and validate at boundaries.
* Records, enums, sealed interfaces and switch expressions model data and closed sets of states.
* Generics are invariant and erased; use PECS (`extends` to read, `super` to write).
* Checked exceptions model expected failures; unchecked ones signal bugs; try-with-resources closes before `catch` runs.
* Executors, futures, atomics and `volatile` handle concurrency; virtual threads aren't available on Android.
* Syntax features mostly desugar for Android, but library APIs depend on the device's API level.

**Next chapters:** [Kotlin](../kotlin/README.md) · [Memory Fundamentals](../../01-computer-science-foundations/01-memory-fundamentals/README.md) · [Concurrency Basics](../../01-computer-science-foundations/07-concurrency-basics/README.md)
