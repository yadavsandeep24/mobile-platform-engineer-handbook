# Volume 6 – EdTech

> *"Learning products are judged by what students understand, not by how long they stay in the app."*

Volumes 1–3 explained how computers, data structures and algorithms work, and Volume 8 shows how whole systems scale, sync and stay reliable. This volume applies all of that to one domain: **education**. It follows EduVerse, an AI-powered learning app, from the school's system of record to an AI tutor.

EdTech has its own constraints. Many users are **children**, so privacy, safety and fairness come first. Many students learn on **shared, low-end phones** with patchy or expensive connectivity. Deadlines, tests and attendance have real consequences, so fairness and auditability matter. And the product's goal — learning — is slower and harder to measure than clicks.

Every chapter goes deeper into the EdTech product and domain design, and links to Volume 8 for the shared infrastructure ([Offline Sync](../08-system-design/offline-sync/README.md), [Video Streaming](../08-system-design/video-streaming/README.md), [Notification System](../08-system-design/notification-system/README.md), [Analytics](../08-system-design/analytics/README.md), [Caching](../08-system-design/caching/README.md)) instead of repeating it.

## Chapters

| Chapter | What you'll learn |
| ------- | ----------------- |
| [Learning Management System](./lms/README.md) | Course hierarchies, scoped permissions, enrollments, versioned courses, prerequisite locks and progress |
| [Student ERP](./student-erp/README.md) | Students, guardians, year-scoped records, timetable clash detection, fee invoices and tenant isolation |
| [Attendance](./attendance/README.md) | Capture methods, append-only events, offline roll call, rotating QR codes and absence alerts |
| [Assignments](./assignments/README.md) | Submission state machines, photo capture, presigned resumable uploads, deadlines across time zones and rubrics |
| [Quiz Engine](./quiz-engine/README.md) | Server-authoritative timers, autosave, deterministic shuffles, scoring, item analysis and adaptive testing |
| [Video Learning](./video-learning/README.md) | Watch time vs coverage, interval merging, in-video quizzes, captions, live classes and paid previews |
| [Offline Learning](./offline-learning/README.md) | Signed content packs, resumable verified downloads, manifest diffs, storage budgets and offline licences |
| [Recommendation System](./recommendation-system/README.md) | Knowledge tracing, spaced repetition, learning-first ranking and guardrails for minors |
| [AI Tutor](./ai-tutor/README.md) | Hint ladders, mode policies, grounded retrieval, prompt budgets, streaming, safety and evaluation |

## How to Read This Volume

Read the **Learning Management System** first: its courses, enrollments and progress model are the foundation every other chapter builds on. **Student ERP**, **Attendance** and **Assignments** cover the daily operations of a school. **Quiz Engine** and **Video Learning** cover the core learning experiences. **Offline Learning** makes them work without a network. **Recommendation System** and **AI Tutor** personalise learning and are best read last.

Every chapter follows the book's structure: concepts and internal working, a step-by-step worked example, complexity and storage analysis, platform examples in Kotlin, Dart, Android, Flutter, iOS and React Native, applications to FinTech, EdTech and AI, a Company Lens, and a Design Decision Lab.

> **Note:** Numbers in this volume (sizes, budgets, thresholds, prices) are illustrative unless stated otherwise. Laws about children's data (for example FERPA, COPPA, GDPR and India's DPDP Act) are mentioned to show why designs are conservative; they are not legal advice.
