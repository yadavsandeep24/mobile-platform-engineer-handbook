# CLAUDE.md — Mobile Platform Engineer Handbook

This repo is a Markdown handbook that teaches Computer Science **from the perspective of a Mobile Platform Engineer**. It is not a DSA notes repo: every concept is tied back to Android, iOS, Flutter, React Native, FinTech, EdTech and AI production systems.

There is no build. The deliverable is GitHub-rendered Markdown + Mermaid.

**Reference chapter (the quality bar):** `docs/01-computer-science-foundations/01-memory-fundamentals/`
Read its `README.md`, `interview.md` and one or two `diagrams/*.mmd` before writing any new chapter, and match its tone, depth and formatting.

---

## Repository layout

```
docs/
  00-languages/                      language primers (java, kotlin, kotlin-coroutines, jetpack-compose, swift, …)
  01-computer-science-foundations/   NN-slug chapters (01-memory-fundamentals … 07-concurrency-basics)
  02-data-structures/                NN-slug chapters (01-arrays … 17-union-find)
  03-algorithms/                     NN-slug chapters (01-binary-search … 12-dynamic-programming)
  04-mobile-platform/  05-fintech/  06-edtech/  07-ai/  08-system-design/  09-interview/
                                     topic folders WITHOUT number prefixes, README.md only (stubs)
templates/        CHAPTER_*.md + DIAGRAM.mmd — the skeleton for every chapter file
.cursor/prompts/  chapter-generator.md (content brief), chapter-review.md (review rubric)
kotlin/ dart/     future runnable code (datastructures/, algorithms/, examples/) — currently READMEs only
diagrams/ assets/ shared/cross-chapter assets — currently READMEs only
```

Any file whose body is just `TODO` is an unwritten stub. Replace it, don't append to it.

---

## Writing a new chapter — workflow

When asked to "write chapter X" / "create the next chapter":

1. **Locate the folder.** Use the existing stub folder (e.g. `docs/01-computer-science-foundations/02-cpu-cache/`). Don't invent new slugs or renumber. If the folder has no `diagrams/` or `images/`, create them (`images/.gitkeep`).
2. **Read the reference chapter** (01-memory-fundamentals) and the matching `templates/CHAPTER_*.md`.
3. **Read neighbouring chapters** (previous/next in the same volume) that already have content, so you build on them instead of repeating them.
4. **Write the five files** from the templates, replacing every `{{PLACEHOLDER}}` and every `TODO`:

   | File | Template | Must contain |
   | ---- | -------- | ------------ |
   | `README.md` | `CHAPTER_README.md` | All 21 numbered sections + Further Study + Chapter Summary |
   | `interview.md` | `CHAPTER_INTERVIEW.md` | 5 Beginner, 5 Intermediate, 5 Senior, 3 Staff questions (18), and a model answer for **each** |
   | `homework.md` | `CHAPTER_HOMEWORK.md` | 5 exercises + 5 model answers |
   | `revision.md` | `CHAPTER_REVISION.md` | One-page recap: concepts, terms table, formulas/rules, related chapters |
   | `cheatsheet.md` | `CHAPTER_CHEATSHEET.md` | At-a-glance table, complexity table, production checklist |

5. **Write diagrams** as standalone `diagrams/NN-slug.mmd` files (see Diagrams below) and embed the same Mermaid inline in `README.md`.
6. **Update links and the book**: run `python3 scripts/build_sidebar.py`, then update the previous chapter's "Next chapters" line and `revision.md` "Related Chapters" if they point to this one, and the volume `README.md` (e.g. `docs/01-computer-science-foundations/README.md`) if it lists chapters.
7. **Self-review** using `.cursor/prompts/chapter-review.md` (run it against your own output, don't paste the review into the chapter). Fix anything you'd score below 8/10.
8. **Run the pre-commit checklist** at the bottom of this file.

Write one chapter per task unless the user asks for more. Chapters are large (~700–800 lines for `README.md`), so write file by file rather than all at once.

---

## README.md section structure (fixed order)

```
# Chapter N – Title
> **Volume V – Volume Name**
> *"One-line quote that captures the idea."*
## 1. Introduction            (opens with an EduVerse or PayFlow scenario; ends with Learning Objectives)
## 2. Why Was It Invented?    (the original problem; why earlier approaches failed)
## 3. Problem Statement       (### EduVerse, ### PayFlow, ### Engineering Challenge table)
## 4. Internal Working        (component table, step-by-step flow, sequence diagram)
## 5. <Concept> Representation (memory/code/system layout; runtime caveats for JVM / Dart VM / Swift)
## 6. Step-by-Step Execution  (one full worked example, **Step 1:** … **Step N:**)
## 7. Time Complexity         (explain WHY, not just Big-O; best and worst case)
## 8. Space Complexity
## 9. Advantages and Risks
## Part II — Platform Examples
## 10. Kotlin Example   ## 11. Dart Example   ## 12. Android Example
## 13. Flutter Example  ## 14. iOS Example    ## 15. React Native Example
## 16. FinTech Example  ## 17. EdTech Example ## 18. AI Example
## 19. Company Lens
## 20. Architecture Insight
## 21. Design Decision Lab    (scenario → Option A / Option B → decision diagram → Discussion)
## Further Study
## Chapter Summary            (5–8 bullets, then **Next chapters:** links)
```

You may rename a heading to fit the topic (e.g. "Why Was Memory Invented?") but keep the numbering and order. If a section really doesn't apply (e.g. "Representation" for a behavioural topic), keep the heading and explain briefly how the idea maps, rather than deleting it.

---

## Content rules

**Audience and voice**
- Assume no prior knowledge. Explain from first principles, and define every term the first time it appears.
- Be technically accurate first, beginner-friendly second, then production-oriented and interview-ready.
- Use short paragraphs (often a single sentence). Use bullet lists and tables generously. Bold key terms on first use.
- Use `> **Clarification:**`, `> **Simplified model:**`, `> **Note:**`, `> **Real hardware caveat:**` callouts wherever a beginner model differs from reality.

**Recurring narratives** (use in every chapter)
- **EduVerse**: an AI-powered EdTech app (timetable, attendance, assignments, quizzes, video lessons, offline learning, AI tutor).
- **PayFlow**: a FinTech/payments app and SDK (checkout, payment routing, retries, idempotency, fraud checks, merchant integration, UPI/cards).

**Code**
- **Kotlin**: idiomatic, uses generics where useful, KDoc on public functions, and no `!!` in production examples.
- **Dart**: sound null safety, idiomatic Flutter (ChangeNotifier / Riverpod / Provider as fits).
- **React Native**: TypeScript, function components and hooks, New Architecture (JSI / Fabric, Hermes). Always show `useEffect` cleanup where subscriptions or timers appear, and explain the JS heap vs native heap split.
- **Swift**: modern Swift. Discuss ARC, value vs reference types, and retain cycles where relevant.
- **Android**: real APIs (ViewModel, StateFlow, Room, WorkManager, RecyclerView/Compose, LruCache …).
- Keep snippets compilable in principle. No pseudo-APIs presented as real ones.
- After each code block, explain what happens internally when it runs.

**Company Lens**
- Hypothetical educational scenarios only, always phrased **"If designing…"**.
- Never claim or imply knowledge of a company's internal implementation.
- Pick 4 or more from: Google, Stripe, Adyen, Razorpay, Juspay, PhonePe, Cashfree, Paytm, Nimbbl, Physics Wallah, Teachmint.

**Accuracy**
- Complexity claims must state *why* (what work grows with n).
- Flag simplifications explicitly. Link to the chapter that gives the full picture (e.g. CPU Cache, Stack vs Heap, Big O).
- No unsupported numbers. If you quote a latency, a size or a limit, make it a well-known order of magnitude and label it approximate.

**Interview answers**
- Beginner: 3–5 sentences, no undefined jargon.
- Intermediate: include complexity, memory layout or mobile relevance.
- Senior: mention profiling tools (Android Studio Profiler, LeakCanary, Instruments, Flutter DevTools, Hermes heap snapshots / React Native DevTools), production patterns and trade-offs.
- Staff: system-level answers covering budgets, SDK/platform design, SLOs, observability signals and rollout strategy.
- Repeat the question verbatim in each answer heading: `### Q1. <question>`.

---

## Diagrams

- Each diagram is one concept, stored in its own `.mmd` file in the chapter's `diagrams/` folder, named `NN-kebab-slug.mmd` (two-digit, sequential within the chapter).
- Every `.mmd` file starts with the header from `templates/DIAGRAM.mmd`:
  ```
  %% <Chapter Title> — <Diagram Name>
  %% Filename: NN-slug.mmd
  %% Concept: <one sentence on what it teaches>
  ```
- The same diagram is embedded inline in `README.md`, in the section it illustrates. Never hand-copy it. Put a marker above an empty mermaid block and let the sync script fill it:
  ````
  <!-- diagram: diagrams/06-cpu-read-memory.mmd -->
  ```mermaid
  ```
  ````
  Then run `python3 scripts/sync_diagrams.py <chapter>/README.md`. Edit only the `.mmd` file and re-run the script, so the inline copy never drifts. `--check` exits non-zero if anything is out of sync, and the script also lists `.mmd` files the README never embeds.
- Every `.mmd` file must be embedded somewhere in the README (the sync script reports any that aren't). Chapters have **no Diagram Index**, and don't link to `.mmd` files from chapter text either: the book view can't open them.
- Prefer `flowchart TB/LR` and `sequenceDiagram`. Quote node labels (`A["text"]`). Avoid characters that break GitHub's Mermaid renderer: unquoted parentheses, `;` or `#` inside labels.
- Aim for 10–20 diagrams per foundations/data-structure chapter.
- **Keep diagrams narrow.** The book's content column is about 830px wide, and wider diagrams shrink until their text is unreadable. Aim for a natural width of about 800px or less: prefer `flowchart TB`, keep labels short and break them with `<br/>`, avoid long left-to-right chains, keep sequence diagram messages short, and don't attach a long note to the end of a chain. After rendering, check each `svg`'s `viewBox` width in the book view.

---

## Markdown conventions

- Use exactly one `#` H1 per file. Use `##` / `###` for sections.
- Use `---` horizontal rules between top-level sections in `README.md`.
- Use relative links only: `../02-cpu-cache/README.md`, `./diagrams/...`.
- Right-align the Complexity column in tables (`---------:`).
- Companion file titles follow the pattern `# <Chapter Title> — Interview Questions` / `— Homework` / `— Revision Sheet` / `— Cheat Sheet`.
- Use an em dash `—` in companion titles and an en dash `–` in `# Chapter N – Title`, matching chapter 01.

---

## Git

- `main` is the published branch: GitHub Pages serves the book from `main` / root.
- Branch per chapter: `chapter/NN-slug` (e.g. `chapter/03-stack-vs-heap`), cut from `main`. When the chapter is approved, merge it into `main` to publish.
- Commit message: `Add chapter NN: <Title>` (or `Revise chapter NN: …`).
- Commit or push only when the user asks.

---

## The book site

The repo is also a course book built with [Docsify](https://docsify.js.org): `index.html` (config and plugins), `_coverpage.md` (cover), `_sidebar.md` (table of contents) and `.nojekyll` (so GitHub Pages serves `_` files). There's no build step, because Docsify renders the Markdown in the browser.

- **Read it locally:** run `python3 -m http.server 8000` at the repo root and open `http://localhost:8000`.
- **Sidebar:** `_sidebar.md` is generated, so never edit it by hand. Run `python3 scripts/build_sidebar.py` after adding or finishing a chapter. Written chapters become links with their companion pages nested underneath. `TODO` stubs show as "coming soon". Volumes whose chapter folders aren't numbered (`00-languages` and `04-mobile-platform` through `09-interview`) are sorted alphabetically unless listed in `CHAPTER_ORDER` at the top of the script. Add a volume there to set its reading order.
- **Links:** keep normal GitHub-style relative links in chapters (`../02-cpu-cache/README.md`, `#7-time-complexity`). The book plugin in `index.html` adapts them for Docsify. Sidebar and cover links must be root-absolute (`/docs/...`).
- **Automated check:** on every page, `window.__mermaidErrors` lists any diagrams that failed to render.
- **Known limit:** Docsify can't open `.mmd` files as pages, so never link to `diagrams/*.mmd` from chapter text.

---

## Pre-commit checklist

- [ ] No `TODO`, `{{` or `> **Author note:**` left in the chapter folder: `grep -rnE 'TODO|\{\{|Author note' <chapter-dir>`
- [ ] `python3 scripts/sync_diagrams.py --check <chapter>/README.md` passes, and lists no unembedded diagrams
- [ ] `python3 scripts/build_sidebar.py --check` passes
- [ ] The chapter opens in the book view (`http://localhost:8000`) with no Mermaid errors (`window.__mermaidErrors` is empty)
- [ ] `interview.md` has 18 questions and 18 `### Q` answers (5/5/5/3)
- [ ] `homework.md` has 5 exercises and 5 answers
- [ ] Every `.mmd` file has the 3-line header and is embedded in the README
- [ ] All relative links resolve (prev/next chapters, companion files, diagrams)
- [ ] Company Lens uses "If designing…" only
- [ ] Kotlin, Dart, Swift, Android, Flutter, iOS, React Native, FinTech, EdTech and AI sections are all present and non-trivial

## Known gaps in the scaffold

- `templates/README.md` mentions `templates/chapter-scaffold/`, which doesn't exist. Copy the individual `CHAPTER_*.md` files instead.
- Volume READMEs, `PREFACE.md`, `ROADMAP.md` and `CONTRIBUTING.md` are still `TODO`. Don't fill them unless asked.
