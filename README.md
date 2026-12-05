# Mobile Platform Engineer Handbook

> Computer Science from the perspective of a Mobile Platform Engineer.

This is not a DSA notes repository. Every concept — memory, data structures, algorithms, system design — is taught from first principles and then followed into production: Android, iOS, Flutter, React Native, payment SDKs, learning platforms, and on-device AI.

---

## Who This Book Is For

* Mobile engineers who want the Computer Science foundations behind the frameworks they use every day.
* Engineers preparing for Senior, Staff, or Platform interviews.
* Anyone moving from building features to building platforms and SDKs.

No prior Computer Science background is assumed.

---

## How Each Chapter Works

Every chapter follows the same structure, so you always know where you are.

| Part | What you get |
| ---- | ------------ |
| **Part I — Concept** | Why it was invented, how it works internally, how it is represented in memory, a step-by-step walkthrough, and time and space complexity |
| **Part II — Platform Examples** | Kotlin, Dart, Android, Flutter, iOS, React Native, FinTech, EdTech, and AI examples |
| **Thinking like a Staff Engineer** | Company Lens, Architecture Insight, and a Design Decision Lab |
| **Practice** | Interview questions (Beginner → Staff, with model answers), homework, a revision sheet, and a cheat sheet |

Two products run through the whole book:

* **EduVerse** — an AI-powered learning app: timetables, attendance, quizzes, video lessons, offline learning, and an AI tutor.
* **PayFlow** — a payments app and SDK: checkout, routing, retries, idempotency, fraud checks, and UPI and cards.

---

## Curriculum

| Volume | Topics | Status |
| ------ | ------ | ------ |
| 0 · Languages | Java, Kotlin, coroutines, Jetpack Compose, Swift, Swift concurrency, SwiftUI, Dart, JavaScript, TypeScript | Complete — 10 chapters |
| 1 · Computer Science Foundations | Memory, CPU cache, stack vs heap, Big O, space complexity, references, concurrency | Complete — all 7 chapters |
| 2 · Data Structures | Arrays through tries, graphs, and union-find | Complete — all 17 chapters |
| 3 · Algorithms | Binary search, sorting, two pointers, DFS/BFS, dynamic programming | Complete — all 12 chapters |
| 4 · Mobile Platform | Android, iOS, Flutter, React Native, KMP, rendering, navigation, performance, offline-first, SDK engineering | Complete — 10 chapters |
| 5 · FinTech | Payment gateways, routing, retries, idempotency, UPI, cards, fraud | Complete — 9 chapters |
| 6 · EdTech | LMS, quizzes, attendance, offline learning, video, AI tutors | Complete — 9 chapters |
| 7 · AI | LLMs, embeddings, RAG, vector databases, on-device AI, agents | Complete — 8 chapters |
| 8 · System Design | Caching, offline sync, notifications, observability, payments, video | Complete — 9 chapters |
| 9 · Interview | Coding, mobile platform, SDK design, system design, behavioral, Staff | Complete — 6 chapters |

**Start here → [Chapter 1 – Memory Fundamentals](docs/01-computer-science-foundations/01-memory-fundamentals/README.md)**

New to one of the platform languages? Start with [Volume 0 – Languages](docs/00-languages/README.md) first.

---

## Reading the Book

**Online:** open the book site (GitHub Pages) for the sidebar, search, and Previous/Next navigation. On GitHub, every page also renders directly, diagrams included.

**Locally:** from the repository root, run

```bash
python3 -m http.server 8000
```

then open <http://localhost:8000>.

**As a PDF:** open any chapter in the book view and use your browser's *Print → Save as PDF*. The sidebar and navigation are hidden when printing.

---

## License

See [LICENSE](LICENSE).
