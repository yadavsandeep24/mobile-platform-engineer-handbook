# Navigation — Homework

## Exercise 1

Start with the stack `[Home]`. Apply, in order: push `Course`, push `Lesson(1)`, push `Lesson(2)`, push `Lesson(2)` with *single top*, pop, push `Quiz`, then navigate to `Results` with *pop up to `Course`* (not inclusive). What is the final stack, and what does each subsequent Back press show?

## Exercise 2

Using the `DeepLinkParser` from the [Kotlin example](./README.md#10-kotlin-example), what does each link produce, and why?

```
https://payflow.example/pay/inv_A1
https://payflow.example/pay/inv_A1b2C3d4
http://payflow.example/pay/inv_A1b2C3d4
https://payflow.example/courses/Biology-12/lessons/cells
https://payflow.example/courses/biology-12/lessons/cells?t=99999
https://payflow.example.evil.com/pay/inv_A1b2C3d4
```

## Exercise 3

Design the synthetic back stack for each EduVerse notification: (a) "New grade for Weekly Quiz 3 in Biology"; (b) "Your teacher replied to your question on Lesson 4"; (c) "Your download of Chemistry Unit 2 finished".

## Exercise 4

A teammate proposes this payment link format: `payflow://pay?to=ravi@okbank&amount=50000&note=fees`. The app opens a pre-filled payment screen with a **Pay** button. List every problem you can find, and redesign it.

## Exercise 5

An app has 200 deep-link patterns, each about 4 path segments long. A naive matcher compares an incoming path against every pattern, segment by segment. Estimate segment comparisons in the worst case. How many does a trie of patterns need? Does this matter for performance?

---

# Model Homework Answers

### Exercise 1

| Operation | Stack |
| --------- | ----- |
| Start | `[Home]` |
| push Course | `[Home, Course]` |
| push Lesson(1) | `[Home, Course, Lesson(1)]` |
| push Lesson(2) | `[Home, Course, Lesson(1), Lesson(2)]` |
| push Lesson(2), single top | unchanged — Lesson(2) is already on top |
| pop | `[Home, Course, Lesson(1)]` |
| push Quiz | `[Home, Course, Lesson(1), Quiz]` |
| Results, pop up to Course | `[Home, Course, Results]` |

Back presses: **Course**, then **Home**, then the app exits. Lesson(1) and Quiz were removed, so Back can't reopen the finished quiz.

---

### Exercise 2

| Link | Result | Why |
| ---- | ------ | --- |
| `…/pay/inv_A1` | `null` (Home) | ID has 2 characters after `inv_`; the pattern requires 6–32 |
| `…/pay/inv_A1b2C3d4` | `Invoice(inv_A1b2C3d4)` | Valid scheme, host, path and ID |
| `http://…` | `null` | Only `https` is accepted — plain http can be tampered with and isn't a verified App Link |
| `…/courses/Biology-12/…` | `null` | Slugs must be lowercase |
| `…?t=99999` | `Lesson(biology-12, cells, startSec=21600)` | Valid; the timestamp is clamped to 6 hours (21,600 s) |
| `payflow.example.evil.com` | `null` | Host must equal `payflow.example` exactly; a prefix match would be a security bug |

---

### Exercise 3

| Notification | Synthetic stack |
| ------------ | --------------- |
| (a) New grade | `[Home (Quiz tab), Biology quizzes, Weekly Quiz 3 results]` |
| (b) Teacher reply | `[Home (Learn tab), Biology course, Lesson 4, Discussion thread]` |
| (c) Download finished | `[Home (Learn tab), Downloads, Chemistry Unit 2]` |

Each stack starts at the tab the destination belongs to and includes the parents the student would have tapped through, so Back explains where they are. The target is pushed with single top, so tapping two notifications for the same thread doesn't stack duplicates.

---

### Exercise 4

Problems:

* **Custom scheme:** any app can register `payflow://` and intercept the link with a fake screen; it doesn't work without the app or on a computer.
* **Payee and amount in the URL:** anyone can edit them, and a scammer can send a link that looks like a fee but pays them.
* **Pre-filled with a Pay button:** one tap from an untrusted link to a payment invites mistakes and fraud.
* **No authentication or ownership check** is implied; the link works for whoever has it.
* **No expiry or single use:** the same link can be paid repeatedly.
* **Free-text note in the URL:** can be used to impersonate ("Official fee — pay immediately").

Redesign: the payee creates a payment request on PayFlow's server, which returns an opaque, random ID. The link is `https://payflow.example/pay/req_<random>` as a verified App Link / Universal Link with a web fallback. On open, PayFlow requires sign-in, fetches the request from the server (payee's verified name, amount, expiry, status), shows a clear confirmation screen, and submits with an idempotency key. The server rejects expired or already-paid requests.

---

### Exercise 5

* Naive worst case: 200 patterns × 4 segments = **800 segment comparisons**.
* Trie: one step per segment of the incoming path — about **4 steps** (plus a parameter branch at each level).

Even 800 string comparisons take far less than a millisecond on a phone, and deep links are handled once per launch, so the list is fine for performance. A trie or generated matcher is worth it for correctness at scale: it detects conflicting patterns and makes matching order explicit, which matters when two patterns could match the same path.
