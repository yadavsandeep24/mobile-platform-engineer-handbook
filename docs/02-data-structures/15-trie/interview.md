# Trie — Interview Questions

## Beginner

1. What is a trie?
2. How do you insert a word into a trie?
3. How do you check whether a word, or a prefix, is in a trie?
4. Why does a trie need an "end of word" marker?
5. Name three features that use tries.

## Intermediate

1. What are the time complexities of trie operations, and why don't they depend on the number of words?
2. How do you return autocomplete suggestions for a prefix?
3. Compare a trie with a hash set and a sorted array for word lookups.
4. What are the options for storing a node's children, and their trade-offs?
5. How do you delete a word from a trie?

## Senior

1. Why do tries use so much memory, and how do radix trees help?
2. How would you return the most popular completions, not just alphabetical ones?
3. What is longest-prefix matching, and how does a trie perform it?
4. What Unicode issues affect tries in multilingual apps?
5. How would you implement fuzzy (typo-tolerant) search with a trie?

## Staff Engineer

1. Design offline search autocomplete for a catalog of 200,000 items in an app that supports six languages.
2. Design constrained output for an AI assistant that must reply with valid product or course IDs.
3. How would you ship and update a large prefix index (such as BIN tables or a dictionary) to mobile clients?

---

# Model Interview Answers

## Beginner

### Q1. What is a trie?

**Answer**

A trie, or prefix tree, is a tree that stores strings character by character: each edge represents one character, and the path from the root to a node spells a prefix. Words that start the same way share the same path for their common prefix. Nodes are marked where complete words end. It makes "which words start with this prefix?" fast — the cost depends on the prefix length, not on how many words are stored.

---

### Q2. How do you insert a word into a trie?

**Answer**

Start at the root. For each character of the word, follow the child edge for that character if it exists; if it doesn't, create a new node and link it. After the last character, mark the current node as the end of a word. Shared prefixes reuse existing nodes, so inserting "payment" after "pay" only creates nodes for "ment". The cost is O(L) for a word of length L.

---

### Q3. How do you check whether a word, or a prefix, is in a trie?

**Answer**

Walk from the root following one edge per character. If any edge is missing, neither the word nor any word with that prefix exists. If all characters are matched, the prefix exists; it's a stored word only if the final node is marked as a word end. Both checks are O(L).

---

### Q4. Why does a trie need an "end of word" marker?

**Answer**

Because a stored word can be a prefix of another stored word. After inserting "payee", the path p-a-y exists, but "pay" isn't a word unless it was inserted separately. The marker on a node records that a word ends exactly there, distinguishing "pay" (a word, if marked) from "paye" (only a prefix). Without it, every prefix of every word would look like a stored word.

---

### Q5. Name three features that use tries.

**Answer**

Search autocomplete, which suggests completions as the user types; spell checkers and word games, which validate words and prefixes; and longest-prefix matching, such as detecting a card network from the first digits of a card number or routing IP addresses. AI tokenizers and constrained decoding also use tries.

---

## Intermediate

### Q1. What are the time complexities of trie operations, and why don't they depend on the number of words?

**Answer**

Insert, search, and starts-with are O(L), where L is the length of the word or prefix: each step consumes one character and follows one edge, with O(1) child lookup in an array or hash map. The number of stored words never enters the cost because the walk only visits nodes on one path. Listing completions adds the size of the explored subtree; with top-k results cached per node, it's O(L + k).

---

### Q2. How do you return autocomplete suggestions for a prefix?

**Answer**

Walk to the node for the prefix in O(L). If it doesn't exist, there are no suggestions. Otherwise, traverse its subtree depth-first, building each word from the path, and emit nodes marked as word ends until you have k results; visiting children in sorted order gives alphabetical results. For relevance ranking, precompute each node's top-k completions by popularity so a query returns them directly. On mobile, debounce keystrokes and run the search off the main thread for large tries.

---

### Q3. Compare a trie with a hash set and a sorted array for word lookups.

**Answer**

A hash set gives O(L) exact lookups with less memory than a trie, but prefix queries require scanning every word. A sorted array finds the range of words with a prefix by binary search in O(L log n), is very compact, and lists k matches in order, but insertions are O(n). A trie gives O(L) exact and prefix lookups, supports incremental typing and longest-prefix matching in one walk, but uses much more memory unless compressed. Choose the hash set for exact matches, the sorted array for static prefix lists under memory pressure, and the trie for interactive or ranked prefix search.

---

### Q4. What are the options for storing a node's children, and their trade-offs?

**Answer**

A fixed array indexed by character (26 for a–z, 10 for digits) gives the fastest O(1) lookup but wastes memory, since most slots are empty, and only works for small alphabets. A hash map stores only existing children and supports any alphabet, with O(1) average lookup but significant per-map overhead. A small sorted array of (character, child) pairs is compact and lookup is O(log b) for b children, which is ideal for read-heavy tries. Many production tries mix them: arrays near the root where branching is high, compact lists deeper down.

---

### Q5. How do you delete a word from a trie?

**Answer**

Walk to the word's final node; if it isn't marked as a word end, the word isn't present. Unmark it. Then walk back up toward the root, removing each node that is no longer a word end and has no children, and stop at the first node that still has other children or ends another word. This is usually written recursively, returning whether the parent should delete the child. The cost is O(L).

---

## Senior

### Q1. Why do tries use so much memory, and how do radix trees help?

**Answer**

Each node is a separate object with a children structure — a map or array — plus flags, so a node can cost tens to hundreds of bytes on the JVM, while it represents a single character. Long words with no branching create long chains of single-child nodes. A radix tree (Patricia trie) collapses every single-child chain into one edge labeled with a substring, so the number of nodes is at most about twice the number of words, whatever their lengths. Further savings come from storing edge labels as offsets into one shared character array, packing nodes into arrays instead of objects, or using succinct structures. Measure with Android Studio's Memory Profiler or Instruments.

---

### Q2. How would you return the most popular completions, not just alphabetical ones?

**Answer**

Store each word's score (popularity, recency, personalization), and precompute at every node the top-k completions in its subtree, built bottom-up by merging children's lists. A query then walks to the prefix node and returns its list: O(L + k). When a score changes, update the lists on that word's path only: O(L × k). For personalized ranking, combine the global top-k with a small per-user boost list, or re-rank a slightly larger candidate set (say the top 50) on device. Store word IDs in the lists rather than strings to save memory.

---

### Q3. What is longest-prefix matching, and how does a trie perform it?

**Answer**

Given a set of prefixes with associated values and an input string, longest-prefix matching finds the longest stored prefix of the input — the most specific rule. Walk the trie along the input's characters for as long as edges exist, remembering the last node that carried a value; when the walk ends, that remembered value is the answer. It's one O(L) walk instead of testing every prefix of the input separately. IP routers, card BIN tables, phone-number country codes, and greedy tokenizers all rely on it.

---

### Q4. What Unicode issues affect tries in multilingual apps?

**Answer**

Branching on UTF-16 code units splits characters outside the Basic Multilingual Plane, such as emoji, into surrogate halves; branching on code points can still split user-perceived characters in scripts like Devanagari, where a visible character may combine a consonant, a virama, and vowel signs. The same text can be encoded differently (precomposed versus combining accents), so unnormalized input misses matches. Case folding is locale-dependent (Turkish dotted and dotless i). Fixes: normalize to NFC or NFKC, apply locale-aware case folding, optionally strip diacritics for search, and branch on grapheme clusters (Swift `Character`, Dart `characters`, ICU on Android) — applying exactly the same pipeline at insertion and query time.

---

### Q5. How would you implement fuzzy (typo-tolerant) search with a trie?

**Answer**

Search with an edit-distance budget: walk the trie while maintaining one row of the Levenshtein dynamic-programming table per node, computed from the parent's row and the edge character. Prune any branch whose row's minimum exceeds the allowed distance (say 1 or 2), and report word-end nodes whose final distance is within budget. Because rows are shared along common prefixes, this is far cheaper than computing edit distance against every word. Alternatives include precomputing deletion variants (SymSpell-style) for very fast lookups at the cost of memory, and limiting fuzziness to queries of at least three or four characters to keep results relevant.

---

## Staff Engineer

### Q1. Design offline search autocomplete for a catalog of 200,000 items in an app that supports six languages.

**Answer**

Generate the index on the server: normalize each title per language (NFC/NFKC, locale-aware case folding, diacritic folding, transliteration so a Hindi title can be found by typing in Latin script), build a radix tree per language, attach precomputed top-k item IDs at each node by popularity, and serialize it into a compact, memory-mappable binary format. Ship it with the catalog, versioned, and update via deltas. On device, memory-map the index instead of building objects, apply the same normalization to queries, walk incrementally per keystroke, and blend in personal recency. Add fuzzy matching with an edit-distance budget for queries of four or more characters. Keep total index size within a budget (for example a few MB per language) and measure keystroke-to-results latency on low-end devices, memory, and search success rate (searches followed by a tap).

---

### Q2. Design constrained output for an AI assistant that must reply with valid product or course IDs.

**Answer**

Build a trie of all valid IDs expressed in the model's tokens (tokenize each ID with the model's tokenizer, since IDs can split into several tokens in different ways — include all tokenizations you allow). During decoding of the ID field, keep the current trie node and, at each step, mask the logits so only tokens that continue a valid path can be sampled; when a word-end node is reached, allow the closing token. Outside the ID field, decode normally — structured-output or grammar-constrained decoding libraries generalize this. Refresh the trie when the catalog changes and version it with the prompt. Still validate the final ID server-side. Measure invalid-output rate (should be zero), latency overhead of masking, and whether constraints reduce answer quality.

---

### Q3. How would you ship and update a large prefix index (such as BIN tables or a dictionary) to mobile clients?

**Answer**

Treat the index as versioned data, not code: build and validate it on the server, serialize it into a compact binary format (for example a flattened radix tree in arrays) that the app can memory-map without parsing into objects, and sign it so clients can verify integrity. Distribute through a CDN, with clients checking for new versions at sensible intervals and downloading deltas when small. Keep a bundled baseline in the app so it works on first launch and offline. Clients swap to a new version atomically and fall back to the previous one if validation fails. Track version adoption, lookup misses (inputs with no matching prefix), and download sizes; for financial data like BIN tables, the server still makes authoritative decisions.
