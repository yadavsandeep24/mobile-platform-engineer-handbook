# Fast & Slow Pointer — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Idea | Two pointers at speeds 1 and 2 through a single-successor chain |
| Detect cycle | They meet → cycle; fast hits null → none |
| Entrance | Reset one to head, step both by 1 |
| Loop length | Walk one lap |
| Middle | Slow when fast reaches the end |
| kth from end | Lead k steps ahead, then move both |
| Space | O(1) |

## Templates

```kotlin
// Detect (nodes: compare with ===)
var slow = head; var fast = head
while (fast?.next != null) {
    slow = slow?.next
    fast = fast.next?.next
    if (slow === fast) return true
}
return false

// Entrance, after slow and fast met at node m
var a = head; var b = m
while (a !== b) { a = a?.next; b = b?.next }   // a is the entrance
```

## Complexity Quick Reference

| Task | Time | Space |
| ---- | ---: | ----: |
| Detect cycle | O(μ + λ) | O(1) |
| Entrance | O(μ) | O(1) |
| Loop length | O(λ) | O(1) |
| Middle | O(n) | O(1) |
| kth from end | O(n) | O(1) |
| Visited set | O(n) | O(n) |
| Coloring pass, all chains | O(n) | O(n) |
| Floyd from every node (shared tails) | up to O(n²) | O(1) |

## Choosing a Method

| Situation | Use |
| --------- | --- |
| One chain, memory tight or nodes untouchable | Floyd |
| Implicit sequence x → f(x) | Floyd or Brent |
| Small integer IDs | Flag array (`BooleanArray`, `Uint8Array`) |
| Thousands of chains sharing nodes | One coloring pass |
| Several successors per node | DFS with three colors |
| Runtime safety on external data | Step cap (always) |

## Pitfalls and Fixes

| Pitfall | Fix |
| ------- | --- |
| `==` on nodes with equal data | `===` / `identical` |
| Data-class nodes on a cyclic list | Plain classes; `next` outside generated members |
| Missing `fast.next` null check | `while (fast?.next != null)` |
| Speeds other than 1 and 2 | Keep 1 and 2 so the gap closes by 1 |
| Strong cyclic references in Swift | Break the loop, `weak`, or store IDs |
| Validating at use time | Validate at config load / import |
| No runtime guard | Step cap + non-fatal report |

## Production Checklist

- [ ] Every link-following loop over external data has a step cap
- [ ] Chains validated when config or content is loaded
- [ ] Bulk validation uses an O(n) coloring pass
- [ ] Node comparisons use identity
- [ ] Fallback chains also cap attempts and reuse idempotency keys
- [ ] Loop and cap events reported as non-fatal metrics
