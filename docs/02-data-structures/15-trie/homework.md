# Trie — Homework

## Exercise 1

Insert "car", "cart", "care", "cat", and "dog" into an empty trie. Draw the trie, mark word ends, and count the nodes (excluding the root).

## Exercise 2

Using the trie from Exercise 1, answer: `contains("ca")`, `contains("care")`, `startsWith("ca")`, `startsWith("cow")`, and list all words with the prefix "car" in alphabetical order.

## Exercise 3

Convert the trie from Exercise 1 into a radix tree. How many nodes does it have now?

## Exercise 4

A card-network table has these illustrative prefixes: `4` → A, `51` → B, `52` → B, `6` → C, `65` → D, `6521` → E. Using longest-prefix matching, which network matches each number: `4111…`, `6011…`, `6522…`, `6521…`, `7000…`?

## Exercise 5

Write a Kotlin function that returns the longest common prefix of a list of words using a trie, and trace it on `["flower", "flow", "flight"]`.

---

# Model Homework Answers

### Exercise 1

```
root
├── c
│   └── a
│       ├── r ✓ (car)
│       │   ├── t ✓ (cart)
│       │   └── e ✓ (care)
│       └── t ✓ (cat)
└── d
    └── o
        └── g ✓ (dog)
```

Nodes: c, a, r, t, e, t, d, o, g = **9 nodes** (excluding the root) for 18 characters.

---

### Exercise 2

| Query | Result | Why |
| ----- | ------ | --- |
| `contains("ca")` | false | Path exists, but "a" isn't a word end |
| `contains("care")` | true | Path exists and "e" is marked |
| `startsWith("ca")` | true | Path c → a exists |
| `startsWith("cow")` | false | c has no `o` child |
| Prefix "car" | car, care, cart | DFS from r, visiting e before t |

---

### Exercise 3

Merge single-child chains:

```
root
├── "ca"
│   ├── "r" ✓
│   │   ├── "t" ✓
│   │   └── "e" ✓
│   └── "t" ✓
└── "dog" ✓
```

c → a becomes one edge "ca", and d → o → g becomes one edge "dog". Nodes: ca, r, t, e, t, dog = **6 nodes** (down from 9).

---

### Exercise 4

| Number | Walk | Longest match |
| ------ | ---- | ------------- |
| `4111…` | 4 ✓ → 41 (no edge) | `4` → **A** |
| `6011…` | 6 ✓ → 60 (no edge) | `6` → **C** |
| `6522…` | 6 ✓ → 65 ✓ → 652 (path node, no rule) → 6522 (no edge) | `65` → **D** |
| `6521…` | 6 ✓ → 65 ✓ → 652 → 6521 ✓ | `6521` → **E** |
| `7000…` | 7 (no edge) | **no match** |

For `6522…`, the walk passes node 652 (which exists only as part of 6521) but it carries no rule, so the last remembered rule is 65.

---

### Exercise 5

```kotlin
fun longestCommonPrefix(words: List<String>): String {
    if (words.isEmpty()) return ""
    class Node { val children = HashMap<Char, Node>(); var isWord = false }
    val root = Node()
    for (w in words) {
        var n = root
        for (ch in w) n = n.children.getOrPut(ch) { Node() }
        n.isWord = true
    }
    val sb = StringBuilder()
    var n = root
    while (n.children.size == 1 && !n.isWord) {     // single path, no word ends here
        val (ch, next) = n.children.entries.first()
        sb.append(ch); n = next
    }
    return sb.toString()
}
```

Trace on `["flower", "flow", "flight"]`: root → f (one child) → l (one child) → at "fl", children are `o` and `i` — two branches → stop. Result: **"fl"**. (For `["flow", "flower"]` the walk stops at "flow" because a word ends there, giving "flow".)
