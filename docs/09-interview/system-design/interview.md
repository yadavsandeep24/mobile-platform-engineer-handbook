# System Design Interviews — Interview Questions

## Beginner

1. What is the difference between functional and non-functional requirements?
2. Why should you ask clarifying questions before drawing a design?
3. What does "single source of truth" mean in a mobile app?
4. What is an idempotency key, and why does a mobile client need one?
5. Why should a mobile API be versioned?

## Intermediate

1. Explain the outbox pattern and the problem it solves.
2. How would you estimate requests per second for a feature with 1 million daily users?
3. Cursor pagination or page numbers for a feed — which and why?
4. Polling, WebSockets or push notifications: how do you choose for a real-time feature?
5. When is an optimistic UI update appropriate, and when is it not?

## Senior

1. Design an offline-first notes app that syncs across a user's phone and tablet. How do you handle conflicts?
2. Design a mobile checkout that never double-charges, even when the network drops mid-payment.
3. How do you design retries so that a server outage doesn't become a self-inflicted overload when it recovers?
4. Design image loading and caching for a feed used on low-end phones.
5. Your design must support app versions released three years ago. How does that change your API and client design?

## Staff Engineer

1. Five product teams are each building their own offline sync. How would you design a shared sync platform, and how would you get teams to adopt it?
2. How would you design server-driven UI for a large app, and what are the risks?
3. Design the observability for a mobile system so you know within minutes when a release breaks sync for some users.

---

# Model Interview Answers

## Beginner

### Q1. What is the difference between functional and non-functional requirements?

**Answer**

Functional requirements describe what the system does — for example, "a student can answer a quiz offline and submit it later". Non-functional requirements describe how well it must do it — "works for 7 days offline", "never loses an answer", "runs on 2 GB phones". Non-functional requirements usually drive the biggest design decisions; "never loses an answer" is what forces a local database and a reliable sync queue.

---

### Q2. Why should you ask clarifying questions before drawing a design?

**Answer**

System design prompts are deliberately vague, and the answers to a few questions completely change the design. "How long can users be offline?" decides whether you need local-first storage. "How many users?" decides whether scale matters. Asking also shows the interviewer how you handle ambiguity, which is one of the main things the round measures. Without clarification, you risk spending 45 minutes designing the wrong system.

---

### Q3. What does "single source of truth" mean in a mobile app?

**Answer**

It means each piece of data has exactly one authoritative place it's read from. In a local-first app, that's usually the local database: the UI always observes the database, and network responses are written into the database rather than shown directly. This prevents the UI from showing two different versions of the same data, and makes offline behaviour automatic, because the UI never depended on the network in the first place.

---

### Q4. What is an idempotency key, and why does a mobile client need one?

**Answer**

An idempotency key is a unique ID the client attaches to a request so the server can recognize a repeat. If the server has already processed a request with that key, it returns the original result instead of doing the work again. Mobile networks often drop responses after the server has acted, so clients must retry — and without an idempotency key, a retried payment or submission could be processed twice.

---

### Q5. Why should a mobile API be versioned?

**Answer**

Users don't all update their apps, so old versions keep calling your API for months or years. If you change a response format or remove a field, those old apps break. Versioning — in the path (`/v1/`), a header, or by only ever adding optional fields — lets the server evolve while old clients keep working, and lets you retire old versions deliberately.

---

## Intermediate

### Q1. Explain the outbox pattern and the problem it solves.

**Answer**

When a user action must both update local data and be sent to the server, doing those as separate steps risks losing one if the app is killed in between. In the outbox pattern, the app writes the data and an "outbox" row describing the pending request in the same local database transaction. A background worker sends outbox rows when the network is available and deletes each only after the server confirms. Because the write is atomic and the worker survives process death, no action is lost; idempotency keys make the worker's retries safe.

---

### Q2. How would you estimate requests per second for a feature with 1 million daily users?

**Answer**

Multiply daily users by requests per user per day, then divide by 86,400 seconds. If each user makes 20 requests, that's 20 million a day, or about 230 per second on average. Then apply a peak factor for bursty usage — 2–10× is common, so perhaps 500 to 2,300 per second at peak. The point isn't precision; it tells you whether this is a small or large backend problem, and on mobile you should also estimate per-device data and battery impact.

---

### Q3. Cursor pagination or page numbers for a feed — which and why?

**Answer**

Cursor pagination, for feeds that change. With page numbers, inserting new items at the top shifts every page, so a user scrolling down sees duplicates or misses items. A cursor encodes an exact position — such as the ID or timestamp of the last item seen — so the next page always starts where the last one ended. It's also cheaper for the database than large offsets. Page numbers are fine for stable lists where users jump to a specific page.

---

### Q4. Polling, WebSockets or push notifications: how do you choose for a real-time feature?

**Answer**

Choose by freshness and app state. If minutes of staleness are fine, sync on app open or poll occasionally — simplest and battery-friendly. If updates must arrive within seconds while the user is on a screen, use a WebSocket or server-sent events, with reconnection, backoff and resume from the last event ID. If the user must be reached when the app is closed, use push notifications (FCM or APNs), usually as a signal to sync rather than carrying the data itself. Many designs combine all three.

---

### Q5. When is an optimistic UI update appropriate, and when is it not?

**Answer**

Optimistic updates — showing the result before the server confirms — suit low-stakes, reversible actions that almost always succeed, like likes, bookmarks or reordering a list. They need a rollback path and an error message for the rare failure. They're inappropriate when being wrong is costly or confusing: payments, quiz submissions, or anything with side effects the user relies on. There, show an explicit pending state until the server confirms.

---

## Senior

### Q1. Design an offline-first notes app that syncs across a user's phone and tablet. How do you handle conflicts?

**Answer**

Each device keeps a local database as its source of truth and an outbox of changes. Notes have IDs generated on the client (UUIDs) so devices can create them offline without collisions. Sync pulls changes since a server-issued sync token and pushes outbox entries with idempotency keys. For conflicts, choose by data type: metadata like titles can use last-writer-wins by server receive order; note bodies need more care — keep both versions as a visible conflict, merge at paragraph level, or for collaborative editing use CRDTs or operational transformation. Deletions use tombstones so a stale device doesn't resurrect deleted notes. Monitor sync lag and conflict rates.

---

### Q2. Design a mobile checkout that never double-charges, even when the network drops mid-payment.

**Answer**

The client creates a payment intent with a unique ID and sends it as an idempotency key on every attempt; the server returns the original result for a repeated key. A timeout means "unknown", not "failed": the client shows "checking payment status" and polls the payment's status rather than creating a new payment. The server, backed by the payment processor, is the source of truth; final status reaches the merchant's backend through webhooks. On app restart, the client resumes any payment left unknown before allowing a new checkout for that order. Card data goes to a tokenization endpoint and never through the app's own servers. Monitor duplicate-key hits and unknown-state durations.

---

### Q3. How do you design retries so that a server outage doesn't become a self-inflicted overload when it recovers?

**Answer**

Retry only idempotent or idempotency-keyed requests, and only on retryable errors (timeouts, 5xx, 429), not on 4xx. Use exponential backoff with a cap, and add random jitter so millions of clients don't retry in lockstep. Respect server signals like `Retry-After`. Cap the number of attempts and fall back to a persistent queue rather than retrying forever. Add a client-side circuit breaker that stops calling a failing endpoint for a while, and a server-controlled remote flag to slow or disable non-essential traffic during incidents. Watch retry rates as a metric of their own.

---

### Q4. Design image loading and caching for a feed used on low-end phones.

**Answer**

Request images at the size they're displayed — the server or CDN should offer resized variants or a resizing URL — and in modern formats like WebP or AVIF where supported. Use a mature loader with a memory cache sized as a fraction of available memory and a bounded disk cache. Decode off the main thread at display size, cancel loads for rows scrolled away, and prefetch a few rows ahead. Use placeholders or low-quality previews to avoid layout shifts. Adapt to network quality and the OS's data saver mode. Measure memory, scroll performance and data usage on a real low-end device.

---

### Q5. Your design must support app versions released three years ago. How does that change your API and client design?

**Answer**

The API must stay backward-compatible: only add optional fields, never change meanings, and keep old endpoints or versions alive with monitoring of which versions still call them. Clients must ignore unknown fields and handle unknown enum values gracefully. Move volatile logic to the server — feature flags, configuration and possibly server-driven UI — so behaviour can change without an app update. Add a minimum-supported-version check that can prompt or force an update when a version becomes unsafe. Test new server releases against old client versions in CI.

---

## Staff Engineer

### Q1. Five product teams are each building their own offline sync. How would you design a shared sync platform, and how would you get teams to adopt it?

**Answer**

Start by studying the five implementations to find the common core: local storage conventions, an outbox with idempotency, a pull protocol with sync tokens, conflict policies, retry and scheduling, and observability. Design a small platform with pluggable per-entity conflict resolution and a clear contract with the backend. Build it with one or two pilot teams on real features, not in isolation. Drive adoption by making it the easiest path — documentation, migration guides, sample code, and better reliability metrics out of the box — rather than by mandate. Define success metrics (sync lag, data loss incidents, code removed) and a deprecation path for the bespoke versions.

---

### Q2. How would you design server-driven UI for a large app, and what are the risks?

**Answer**

The server sends a description of the screen built from a library of native components the app already ships, so layouts and content can change without an app release. Design a versioned schema, with each client advertising which components and versions it supports, and safe fallbacks for unknown components. Keep business-critical flows and complex interactions native. Risks: slower rendering and harder debugging, weaker offline support, accessibility gaps, a schema that grows into a programming language, and bad server configs breaking every client at once. Mitigate with schema validation, staged rollout of server configs, caching of the last good layout, and monitoring per screen.

---

### Q3. Design the observability for a mobile system so you know within minutes when a release breaks sync for some users.

**Answer**

Define client-side signals for sync health: success and failure counts by error type, outbox depth and age, time from local write to server confirmation, and conflict rates — tagged with app version, OS, device class and network type. Sample and batch events to protect battery and data, and send them through a pipeline that doesn't depend on the broken sync path. Mirror them with server-side metrics: request rates and errors per client version. Set alerts on version-segmented anomalies (for example, outbox age P95 rising for the newest version), and connect them to staged rollout so a breach halts the rollout automatically. Add dashboards and runbooks so on-call engineers can act quickly.
