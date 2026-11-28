# Chapter 22 – Trie

> **Volume 2 – Data Structures**
>
> *"Words that start the same should be stored the same."*

---

## 1. Introduction

A student types "pho" into EduVerse's search box. Before they type another letter, the app should suggest "Photosynthesis", "Phonics", and "Photography Basics".

The catalog has 50,000 lesson titles. Checking every title with `startsWith("pho")` on each keystroke means 50,000 string comparisons per letter typed — on a low-end phone, enough to make typing stutter. And the work grows as the catalog grows.

But most of those titles share prefixes. Every title starting with "pho" starts with "ph", and every one of those starts with "p". If titles were stored as **paths of characters**, with shared prefixes stored once, finding everything that starts with "pho" would take three steps — p, then h, then o — no matter how many titles exist.

That's a **trie** (usually pronounced "try"), also called a **prefix tree**. Each edge is a character, each path from the root spells a prefix, and nodes mark where complete words end. Tries power autocomplete, contact and payee search, spell checkers, longest-prefix matching (card BIN and IP routing tables), tokenizers, and constrained decoding in AI models.

<!-- diagram: diagrams/01-autocomplete.mmd -->
```mermaid
flowchart TB
    T["student types #quot;pho#quot;"] --> A
    T --> B
    subgraph A["Scan all titles"]
        A1["startsWith on 50,000 titles<br/>per keystroke"] --> A2["O(n × L)"]
    end
    subgraph B["Trie"]
        B1["walk p → h → o"] --> B2["O(L) + results"]
    end
    A ~~~ B
```

### Learning Objectives

After completing this chapter, you will be able to:

* Explain how a trie stores strings as shared character paths.
* Implement insert, search, and prefix queries in O(L) for a string of length L.
* Collect and rank autocomplete suggestions, including precomputed top-k per node.
* Compare child representations and compressed tries (radix trees).
* Use tries for longest-prefix matching and constrained decoding.
* Handle Unicode correctly and choose between a trie, a hash set, and a sorted array.

---

## 2. Why Was the Trie Invented?

### The Problem: Prefix Questions

A [hash set](../10-hashset/README.md) answers "is this exact word present?" in O(L), but it can't answer "which words start with this prefix?" without checking every word. A sorted list can find a prefix's range with binary search, but each comparison still examines characters repeatedly.

### The Idea: Branch on One Character at a Time

In 1959, René de la Briandais proposed storing words as trees of characters for file searching. In 1960, Edward Fredkin named the structure **trie**, from "re**trie**val". The key insight: at each level, branch on the next character. Words with a common prefix share a path, so any prefix query starts by walking at most L edges.

### Why It Fits Mobile Search

Autocomplete runs on every keystroke and must feel instant (well under a frame's budget of about 16 ms at 60 Hz). A trie makes each keystroke cost proportional to the **prefix length**, not the catalog size — and successive keystrokes can continue from the previous node.

> **Clarification:** "Trie" is often pronounced "try" to distinguish it from "tree", although it is a kind of tree.

---

## 3. Problem Statement

> **How can a program store a set of strings so that it can find every string with a given prefix — and the longest stored prefix of a given string — in time proportional to the prefix length?**

### EduVerse

Autocomplete for lesson titles and topics; spell-check suggestions in the notes editor; a vocabulary game that validates words as students type.

### PayFlow

Payee and contact search; bank and IFSC code lookup by prefix; detecting a card's network from its first digits (longest-prefix match).

### Engineering Challenge

| Application     | Strings | Query |
| --------------- | ------- | ----- |
| Messaging App | Contact names | Names starting with typed text |
| Video Streaming | Show titles | Autocomplete with popularity ranking |
| FinTech App | Card-number prefixes (BIN ranges) | Longest matching prefix |
| EdTech App | Lesson titles, dictionary words | Autocomplete, spell check |
| AI Assistant | Tokenizer vocabulary, valid IDs | Longest token match; allowed next tokens |

Engineers must decide:

* Exact lookup only (hash set), or prefix queries (trie or sorted array)?
* How are children stored — array, map, or sorted list?
* Is memory tight enough to need a compressed trie?
* How are suggestions ranked, and how is text normalized?

---

## 4. Internal Working

### The Structure

| Part | Meaning |
| ---- | ------- |
| Root | Empty prefix |
| Edge | One character |
| Node | The prefix spelled by the path from the root |
| `isWord` flag | A stored word ends at this node |
| Children | Map from next character to child node |

<!-- diagram: diagrams/02-structure.mmd -->
```mermaid
flowchart TB
    R(("root")) -->|"p"| P(("·"))
    P -->|"a"| A(("·"))
    A -->|"y"| Y(("pay ✓"))
    Y -->|"e"| E1(("·"))
    E1 -->|"e"| E2(("payee ✓"))
    Y -->|"m"| M(("…ment ✓"))
    P -->|"h"| H(("…one ✓"))
```

### Insert

Walk from the root, following the edge for each character. When an edge is missing, create a new node. After the last character, set `isWord = true`. Cost: O(L).

<!-- diagram: diagrams/03-insert.mmd -->
```mermaid
flowchart TB
    S["insert #quot;payment#quot;"] --> W["follow p → a → y<br/>already exist"]
    W --> C["create m → e → n → t"]
    C --> E["mark t as end of word"]
    E --> Cost["O(L) for L characters"]
```

### Search and StartsWith

Walk the query's characters. If an edge is missing, no stored word has this prefix. If all characters match, the query is a **stored word** only if the final node has `isWord`; otherwise it's just a prefix (like "paye" on the way to "payee"). Cost: O(L).

<!-- diagram: diagrams/04-search.mmd -->
```mermaid
flowchart TB
    Q["walk characters of query"] --> M{"edge missing?"}
    M -->|"yes"| No["not found · no word<br/>has this prefix"]
    M -->|"no · all matched"| E{"node marked end?"}
    E -->|"yes"| W["word found"]
    E -->|"no"| P["prefix only<br/>e.g. #quot;paye#quot;"]
```

### Collecting Suggestions

Walk to the prefix node, then do a depth-first traversal below it, emitting each node where `isWord` is set, until k suggestions are found. The cost is O(L) to reach the node plus the size of the subtree explored.

<!-- diagram: diagrams/06-collect.mmd -->
```mermaid
flowchart TB
    P["prefix #quot;pay#quot; → node y"] --> D["DFS below y"]
    D --> W1["pay"]
    D --> W2["payee"]
    D --> W3["payment"]
    D --> Stop["stop after k results"]
```

### Ranked Suggestions: Top-k per Node

Alphabetical DFS order isn't what users want — they want the **most popular** matches. Precompute and store the top k completions at every node: each keystroke becomes O(L) with no traversal at all. Updating a word's popularity touches only the nodes on its path.

<!-- diagram: diagrams/09-topk-nodes.mmd -->
```mermaid
flowchart TB
    N["node for #quot;ph#quot;"] --> L["cached top 3:<br/>Photosynthesis · Physics · Phonics"]
    K["keystroke"] --> W["walk to node · O(L)"]
    W --> L
    U["popularity changes"] --> R["update caches on<br/>the word's path · O(L × k)"]
```

### Deletion

Walk to the word's node and clear `isWord`. Then, walking back up, remove nodes that have no children and don't end another word.

---

## 5. Trie Representation

### Node Layout

```kotlin
class TrieNode {
    val children = HashMap<Char, TrieNode>()   // or Array<TrieNode?>(26) for a–z
    var isWord = false
}
```

### Child Storage Options

<!-- diagram: diagrams/07-children.mmd -->
```mermaid
flowchart TB
    N["node children"] --> A["array of 26<br/>O(1) index · mostly empty"]
    N --> M["hash map<br/>only present chars · any alphabet"]
    N --> S["sorted small array<br/>compact · binary search"]
```

| Children as | Lookup | Memory | Good for |
| ----------- | -----: | ------ | -------- |
| Array of alphabet size | O(1) | Alphabet-size slots per node, mostly null | Small fixed alphabets (a–z, digits) |
| Hash map | O(1) average | Only present children, but map overhead | Unicode, large alphabets |
| Sorted small array | O(log b) | Compact | Read-heavy, memory-tight tries |

On the JVM, a node with a `HashMap` costs well over 100 bytes even with one child (the node object, the map, its table, and an entry), so a naive trie of 50,000 titles can use tens of megabytes. That's why compression matters.

### Radix Trees (Compressed Tries)

A **radix tree** (or Patricia trie) merges every chain of single-child nodes into one edge labeled with a string. "payment" after "pay" becomes one edge, "ment", instead of four nodes. Node count drops to at most about twice the number of words, regardless of their length.

<!-- diagram: diagrams/08-radix.mmd -->
```mermaid
flowchart TB
    subgraph Trie["Trie · 7 nodes on the chain"]
        t1["p"] --> t2["a"] --> t3["y"] --> t4["m"] --> t5["e"] --> t6["n"] --> t7["t"]
    end
    subgraph Radix["Radix tree · 2 edges"]
        r1["pay"] --> r2["ment"]
    end
    Trie --> Radix
```

### Unicode

Many apps serve Hindi, Tamil, Arabic, and emoji-rich names. Branching on UTF-16 code units can split one visible character into several edges, and the same text can be encoded in different ways. Normalize text (Unicode NFC or NFKC), lowercase it with a locale-aware function, and branch on **grapheme clusters** (Swift's `Character`, Dart's `characters` package) or at least on code points.

<!-- diagram: diagrams/11-unicode.mmd -->
```mermaid
flowchart TB
    S["नमस्ते"] --> C1["UTF-16 code units<br/>splits marks from letters"]
    S --> C2["grapheme clusters<br/>न · म · स्ते"]
    C2 --> N["normalize + lowercase<br/>before insert and search"]
```

---

## 6. Step-by-Step Execution

Let's insert "pay", "payee", "payment", and "phone", then find suggestions for "pay".

<!-- diagram: diagrams/05-build-trace.mmd -->
```mermaid
flowchart TB
    I1["pay · 3 new nodes"] --> I2["payee · reuse 3, add 2"]
    I2 --> I3["payment · reuse 3, add 4"]
    I3 --> I4["phone · reuse 1, add 4"]
    I4 --> T["13 nodes for 20 characters"]
```

**Step 1:** Insert "pay". The root has no `p` edge → create nodes for p, a, y (3 nodes). Mark y as a word end.

**Step 2:** Insert "payee". Follow p → a → y (all exist). Create e, then e (2 nodes). Mark the second e.

**Step 3:** Insert "payment". Follow p → a → y. Create m, e, n, t (4 nodes). Mark t.

**Step 4:** Insert "phone". Follow p. There's no `h` edge under p → create h, o, n, e (4 nodes). Mark e.

**Step 5:** The trie has **13 nodes** (plus the root) for 20 characters — the shared prefix "pay" is stored once instead of three times, and "p" once instead of four times.

**Step 6:** Query prefix "pay". Walk p → a → y: three steps. Node y exists.

**Step 7:** DFS below y: y itself is a word → "pay"; then its children e → e → "payee", and m → e → n → t → "payment". The "phone" branch is never visited.

**Step 8:** Query "pai": p → a exist, but a has no `i` edge → no suggestions, determined after two steps.

---

## 7. Time Complexity

L = length of the query, n = number of words, k = number of results.

| Operation | Trie | Hash set | Sorted array |
| --------- | ---: | -------: | -----------: |
| insert | O(L) | O(L) avg | O(n) (shifting) + O(L log n) search |
| exact search | O(L) | O(L) avg | O(L log n) |
| starts-with check | O(L) | O(n × L) | O(L log n) |
| list k completions | O(L + subtree) | O(n × L) | O(L log n + k) |
| top-k ranked (cached per node) | O(L + k) | O(n × L) | O(n) to rank a range |
| longest stored prefix of a string | O(L) | O(L²) (try every prefix) | O(L² log n) |

### Why O(L)

Each step consumes one character and follows one edge, and child lookup is O(1) with an array or hash map. The number of stored words doesn't appear in the cost: a trie with a million words answers "pho" in three steps, the same as one with ten.

### Incremental Typing

Autocomplete can keep the node reached for "ph" and, when the user types "o", take one more step — O(1) per keystroke. Backspace returns to the parent (keep a stack of visited nodes).

---

## 8. Space Complexity

| Representation | Nodes | Memory notes |
| -------------- | ----- | ------------ |
| Trie | ≤ total characters across all words | Shared prefixes stored once; heavy per-node overhead |
| Radix tree | ≤ ~2n | Edges hold substrings; far fewer nodes |
| Hash set of words | n strings | No prefix queries |
| Sorted array of words | n strings | Compact; prefix queries by binary search |

A trie saves characters only when words share prefixes, but each node carries pointers and map overhead that usually outweigh the savings. On mobile, choose a radix tree or a compact array-based encoding for large vocabularies, and build it off the main thread (or ship it prebuilt).

---

## 9. Advantages and Risks

**Advantages:**

* Prefix queries in O(L), independent of the number of words.
* Longest-prefix matching in one walk.
* Natural support for incremental typing and ranked suggestions.
* Ordered traversal gives alphabetical results.

**Risks:**

* **Memory** — naive tries use far more memory than the strings themselves.
* **Unicode pitfalls** — splitting graphemes, missing normalization, case folding.
* **Ranking** — DFS order isn't relevance order without extra work.
* **Main-thread builds** — building a large trie can freeze the UI.
* **Exact-match only?** — then a hash set is simpler and lighter.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

```kotlin
class Trie {
    private class Node {
        val children = HashMap<Char, Node>()
        var isWord = false
    }

    private val root = Node()

    fun insert(word: String) {
        var node = root
        for (ch in word.lowercase()) node = node.children.getOrPut(ch) { Node() }
        node.isWord = true
    }

    fun contains(word: String): Boolean = find(word.lowercase())?.isWord == true

    /** Up to [limit] words starting with [prefix], in alphabetical order. */
    fun suggest(prefix: String, limit: Int = 5): List<String> {
        val p = prefix.lowercase()
        val start = find(p) ?: return emptyList()
        val out = mutableListOf<String>()
        fun dfs(node: Node, sb: StringBuilder) {
            if (out.size == limit) return
            if (node.isWord) out += sb.toString()
            for (ch in node.children.keys.sorted()) {
                sb.append(ch); dfs(node.children.getValue(ch), sb); sb.setLength(sb.length - 1)
                if (out.size == limit) return
            }
        }
        dfs(start, StringBuilder(p))
        return out
    }

    private fun find(s: String): Node? {
        var node = root
        for (ch in s) node = node.children[ch] ?: return null
        return node
    }
}

fun main() {
    val t = Trie()
    listOf("pay", "payee", "payment", "phone").forEach(t::insert)
    println(t.suggest("pay"))          // [pay, payee, payment]
    println(t.contains("paye"))        // false — a prefix, not a word
}
```

What happens internally:

* `getOrPut` reuses existing nodes for shared prefixes and creates the rest.
* `suggest` walks to the prefix node, then explores only that subtree, stopping at `limit`.
* One `StringBuilder` is reused across the DFS, appending and trimming one character at a time.

---

## 11. Dart Example

```dart
class TrieNode {
  final children = <int, TrieNode>{};     // keyed by Unicode code point (rune)
  bool isWord = false;
}

class Trie {
  final _root = TrieNode();

  void insert(String word) {
    var node = _root;
    for (final r in word.toLowerCase().runes) {
      node = node.children.putIfAbsent(r, TrieNode.new);
    }
    node.isWord = true;
  }

  bool startsWith(String prefix) {
    var node = _root;
    for (final r in prefix.toLowerCase().runes) {
      final next = node.children[r];
      if (next == null) return false;
      node = next;
    }
    return true;
  }
}

void main() {
  final t = Trie()..insert('Photosynthesis')..insert('Phonics');
  print(t.startsWith('pho'));    // true
  print(t.startsWith('phy'));    // false
}
```

* `runes` iterates Unicode code points, so characters outside the Basic Multilingual Plane (such as emoji) aren't split into UTF-16 halves.
* For scripts where one visible character combines several code points (many Indic scripts), use grapheme clusters from the `characters` package and normalize input first.

---

## 12. Android Example

```kotlin
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.FlowPreview
import kotlinx.coroutines.async
import kotlinx.coroutines.flow.*
import kotlinx.coroutines.withContext

@OptIn(FlowPreview::class)
class LessonSearchViewModel(titles: List<String>) : ViewModel() {
    private val trie = viewModelScope.async(Dispatchers.Default) {   // build off the main thread
        Trie().apply { titles.forEach(::insert) }
    }

    val query = MutableStateFlow("")

    val suggestions: StateFlow<List<String>> = query
        .debounce(100)                                     // wait for a typing pause
        .map { q -> if (q.isBlank()) emptyList() else withContext(Dispatchers.Default) { trie.await().suggest(q, 8) } }
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), emptyList())
}
```

* The trie is built once on `Dispatchers.Default`, so a large catalog never blocks the UI thread.
* `debounce` avoids work for every intermediate keystroke; each lookup is O(L) anyway.
* Compose's `SearchBar` or a `TextField` writes to `query` and renders `suggestions`.

---

## 13. Flutter Example

```dart
import 'package:flutter/material.dart';

class LessonAutocomplete extends StatelessWidget {
  const LessonAutocomplete({super.key, required this.suggest});
  final List<String> Function(String prefix, int limit) suggest;   // backed by a trie

  @override
  Widget build(BuildContext context) => Autocomplete<String>(
        optionsBuilder: (TextEditingValue value) {
          final q = value.text.trim();
          return q.isEmpty ? const Iterable<String>.empty() : suggest(q, 8);
        },
        onSelected: (title) => debugPrint('open $title'),
      );
}
```

* Flutter's `Autocomplete` widget calls `optionsBuilder` on every edit; a trie keeps that callback O(L) instead of scanning the catalog.
* Build the trie in a background isolate (`Isolate.run`) at startup, or ship it prebuilt as an asset, so the first search doesn't stall.

---

## 14. iOS Example

```swift
final class Trie {
    private final class Node {
        var children: [Character: Node] = [:]
        var isWord = false
    }

    private let root = Node()

    func insert(_ word: String) {
        var node = root
        for ch in word.lowercased() {                 // Character = grapheme cluster
            if let next = node.children[ch] { node = next }
            else { let n = Node(); node.children[ch] = n; node = n }
        }
        node.isWord = true
    }

    func hasPrefix(_ prefix: String) -> Bool {
        var node = root
        for ch in prefix.lowercased() {
            guard let next = node.children[ch] else { return false }
            node = next
        }
        return true
    }
}

let names = Trie()
["Ravi", "Raghav", "नमस्ते"].forEach(names.insert)
print(names.hasPrefix("rag"), names.hasPrefix("नम"))   // true true
```

* Swift's `Character` is a grapheme cluster, so iterating a `String` naturally branches on user-perceived characters.
* Nodes are classes: a parent strongly owns its children and children don't point back, so there's no retain cycle.

---

## 15. React Native Example

```tsx
import { useEffect, useState } from 'react';

type Node = { children: Map<string, Node>; isWord: boolean };

export function buildTrie(words: string[]): Node {
  const root: Node = { children: new Map(), isWord: false };
  for (const w of words) {
    let node = root;
    for (const ch of w.toLowerCase()) {             // for…of iterates code points
      let next = node.children.get(ch);
      if (!next) { next = { children: new Map(), isWord: false }; node.children.set(ch, next); }
      node = next;
    }
    node.isWord = true;
  }
  return root;
}

export function useSuggestions(trie: Node, query: string, collect: (n: Node, p: string) => string[]) {
  const [results, setResults] = useState<string[]>([]);
  useEffect(() => {
    const id = setTimeout(() => {                    // debounce typing
      let node: Node | undefined = trie;
      const q = query.toLowerCase();
      for (const ch of q) node = node?.children.get(ch);
      setResults(node && q ? collect(node, q) : []);
    }, 100);
    return () => clearTimeout(id);                   // cancel on the next keystroke or unmount
  }, [trie, query, collect]);
  return results;
}
```

* `for…of` over a string yields code points, not UTF-16 units.
* The `useEffect` cleanup clears the pending timer, so only the last keystroke's search runs and nothing updates after unmount.
* The trie lives in the JS heap; for very large vocabularies, build it once and keep it in a module-level variable.

---

## 16. FinTech Example

### Payee Search

PayFlow indexes payee names, nicknames, and UPI handles in a trie (normalized, lowercased), ranking suggestions by recent use. Incremental walking keeps search instant as the user types.

### Card Network Detection (Longest-Prefix Match)

The first digits of a card number (the BIN or IIN) identify the network and issuer. Rules have different lengths, and the most specific matching rule wins. A trie of digit prefixes finds it in one walk: follow digits as far as edges exist and remember the last node that carries a rule. Internet routers use the same longest-prefix match on IP addresses.

<!-- diagram: diagrams/10-longest-prefix.mmd -->
```mermaid
flowchart TB
    In["card number 6521 …"] --> W1["6 · no rule"]
    W1 --> W2["65 · rule: network X"]
    W2 --> W3["652 · rule: network Y"]
    W3 --> W4["6521 · no deeper edge"]
    W4 --> Out["longest match 652 → network Y"]
```

> **Note:** The prefixes in the diagram are illustrative. Real BIN tables come from card networks and processors and change regularly — ship them as data, not code.

---

## 17. EdTech Example

| EduVerse feature | Trie use |
| ---------------- | -------- |
| Lesson search autocomplete | Ranked top-k per node |
| Spell-check suggestions | Trie walk with an edit-distance budget |
| Vocabulary games | Validate words and prefixes as letters are placed |
| Tag entry | Suggest existing tags while typing |
| Multilingual search | Normalized grapheme-cluster trie per language |

---

## 18. AI Example

* **Tokenizers.** Subword tokenizers repeatedly find the longest vocabulary entry matching the remaining text (greedy longest-match, as in WordPiece) — a trie walk. Tokenizing is on the path of every request.
* **Constrained decoding.** To force a model to output a valid course ID or enum value, build a trie of allowed outputs and, at each step, allow only tokens that continue a valid path.
* **Prompt prefix sharing.** Some LLM serving systems keep cached attention state for prompts in a radix tree, so requests that share a long prefix (the same system prompt) reuse the cached work.

<!-- diagram: diagrams/12-constrained.mmd -->
```mermaid
flowchart TB
    G["model generating a course ID"] --> T["trie of valid IDs"]
    T --> A["after #quot;CHEM-1#quot; allowed:<br/>0, 1, 2"]
    A --> M["mask all other tokens"]
    M --> V["output is always<br/>a valid ID"]
```

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing on-device search suggestions, you would rank completions with cached top-k lists per prefix. |
| **Stripe** | If designing card-form validation, you would detect the network from the number's prefix with a longest-prefix match. |
| **Razorpay** | If designing IFSC lookup, you would suggest branch codes by prefix as the user types. |
| **PhonePe** | If designing contact and UPI-handle search, you would build a normalized trie over names and handles. |
| **Paytm** | If designing merchant search, you would combine a prefix trie with popularity ranking. |
| **Physics Wallah** | If designing lecture search, you would autocomplete topic names with a trie built off the main thread. |
| **Teachmint** | If designing a tagging feature, you would suggest existing tags from a trie as teachers type. |

---

## 20. Architecture Insight

A Staff Engineer uses a trie when **prefixes** are the query — and keeps its memory in check.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Exact lookups only | Hash set — lighter | Trie — unnecessary |
| Prefix queries, static list | Sorted array + binary search — compact | Trie — faster ranking, incremental |
| Memory | Radix tree / packed arrays | Naive map-based trie |
| Ranking | Cached top-k per node — O(L) queries | DFS + sort — simpler, slower |
| Build time | Ship prebuilt index | Build on device at startup |

How experienced teams apply this:

* **Normalize text consistently** for insertion and search.
* **Build off the main thread**, or ship a prebuilt, memory-mapped index.
* **Cache ranked results per node** for autocomplete.
* **Measure memory** with Android Studio's Memory Profiler or Instruments before shipping a large trie.

Experienced engineers ask:

> "Is the query really about prefixes — and can a sorted array do it in less memory?"

---

## 21. Design Decision Lab

**Scenario:** EduVerse wants instant search suggestions over 50,000 lesson titles, ranked by popularity, working offline on low-end Android phones.

**Should the team:**

* **Option A** — Keep titles in a list and, on each keystroke, filter with `startsWith` and sort matches by popularity?
* **Option B** — Build a trie (ideally a radix tree) that stores the top 8 titles at each node?

<!-- diagram: diagrams/13-search-decision.mmd -->
```mermaid
flowchart TB
    Start["Autocomplete over 50,000<br/>lesson titles on device"] --> A
    Start --> B
    subgraph A["Option A — scan list"]
        A1["startsWith per keystroke"] --> A2["O(n × L) · then rank"]
    end
    subgraph B["Option B — trie + top-k per node"]
        B1["walk prefix"] --> B2["O(L) · ranked results ready"]
    end
    A ~~~ B
    B --> Pick["Choose B"]
```

**Discussion:** Option A is easy, but every keystroke scans 50,000 titles and sorts the matches. A short prefix like "p" matches thousands of titles, all of which must be sorted to find the top 8 — on a low-end device, that's enough to drop frames while typing.

Option B walks one edge per typed character and returns the cached top 8 directly: O(L), independent of catalog size. Its costs are memory and build time — addressed with a radix tree, building on a background thread (or shipping a prebuilt index with the catalog), and storing title IDs rather than full strings in the per-node lists.

A sorted array with binary search is a respectable middle ground — compact, and it finds the matching range in O(L log n) — but it still needs to rank every match in the range. Production apps choose **Option B** for ranked, as-you-type suggestions.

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

* A trie stores strings as paths of characters; shared prefixes share nodes.
* Insert, search, and starts-with cost O(L), independent of the number of words.
* Suggestions come from a DFS below the prefix node, or from top-k lists cached at each node.
* Children can be arrays (small alphabets), maps (Unicode), or sorted lists (compact).
* Radix trees compress single-child chains and cut memory dramatically.
* Longest-prefix matching (card BINs, IP routes, tokenizers) is a single trie walk.
* Normalize text and branch on grapheme clusters or code points for multilingual apps.

**Next chapters:** [HashSet](../10-hashset/README.md) · [Graph](../16-graph/README.md) · [Union-Find](../17-union-find/README.md)
