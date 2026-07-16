# Chapter Templates

Copy these templates when authoring a new chapter.

## Quick start

```bash
# Example: create chapter 02-cpu-cache
cp -r templates/chapter-scaffold docs/01-computer-science-foundations/02-cpu-cache
# Then replace all {{PLACEHOLDERS}} and delete this line from each file
```

## File structure per chapter

```
NN-chapter-slug/
├── README.md          ← main chapter (use CHAPTER_README.md)
├── interview.md       ← 18 questions + 18 model answers
├── homework.md        ← 5 exercises + solutions
├── revision.md        ← one-page recap
├── cheatsheet.md      ← quick-reference tables
├── diagrams/          ← standalone .mmd files (one concept per file)
└── images/            ← screenshots, photos (.gitkeep until populated)
```

## Placeholders

| Placeholder | Example |
| ----------- | ------- |
| `{{CHAPTER_NUMBER}}` | `2` |
| `{{CHAPTER_TITLE}}` | `CPU Cache` |
| `{{CHAPTER_SLUG}}` | `02-cpu-cache` |
| `{{VOLUME_NAME}}` | `Computer Science Foundations` |
| `{{CHAPTER_QUOTE}}` | *"A quote that captures the chapter idea."* |
| `{{PREV_CHAPTER}}` | `01-memory-fundamentals` |
| `{{NEXT_CHAPTER}}` | `03-stack-vs-heap` |

## Templates

| File | Purpose |
| ---- | ------- |
| [CHAPTER_README.md](./CHAPTER_README.md) | Main chapter content |
| [CHAPTER_INTERVIEW.md](./CHAPTER_INTERVIEW.md) | Interview questions + answers |
| [CHAPTER_HOMEWORK.md](./CHAPTER_HOMEWORK.md) | Exercises + solutions |
| [CHAPTER_REVISION.md](./CHAPTER_REVISION.md) | Revision sheet |
| [CHAPTER_CHEATSHEET.md](./CHAPTER_CHEATSHEET.md) | Cheat sheet |
| [DIAGRAM.mmd](./DIAGRAM.mmd) | Mermaid diagram starter |

## Authoring rules

- One `#` H1 per file (chapter title only); sections use `##` / `###`
- Embed Mermaid inline in `README.md` **and** save standalone copies in `diagrams/`
- Use **EduVerse** (EdTech) and **PayFlow** (FinTech) as recurring narratives
- Company Lens: hypothetical only — *"If designing…"*
- Every interview question must have a model answer
- Delete all `> **Author note:**` blocks before committing

## Reference chapter

See the published example:

`docs/01-computer-science-foundations/01-memory-fundamentals/`
