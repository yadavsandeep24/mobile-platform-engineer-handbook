# Navigation — Interview Questions

## Beginner

1. What is a back stack?
2. What is a deep link?
3. What is the difference between a custom URL scheme and an App Link or Universal Link?
4. What should happen when the user presses Back after opening a deep link?
5. Why should destinations use typed routes instead of strings?

## Intermediate

1. How does Android App Link or iOS Universal Link verification work?
2. How do you build a synthetic back stack?
3. How do you gate a deep-linked screen behind login without losing the destination?
4. How do bottom tabs keep separate back stacks?
5. How is navigation state restored after process death?

## Senior

1. What security risks do deep links create, and how do you mitigate them?
2. How would you test navigation in a large app?
3. Universal Links suddenly start opening Safari instead of the app. How do you investigate?
4. How do you structure navigation in a modular app with many feature teams?
5. How does predictive back on Android change how apps handle Back?

## Staff Engineer

1. Design PayFlow's payment-request links end to end, from creation to payment.
2. Design a navigation architecture shared by notifications, links, widgets and an AI assistant in EduVerse.
3. Your app's links are shared millions of times and must keep working for years. How do you design and govern URLs?

---

# Model Interview Answers

## Beginner

### Q1. What is a back stack?

**Answer**

A back stack is the ordered history of screens the user has opened, managed as a stack. Opening a new screen pushes it on top; pressing Back pops the top screen and shows the one underneath. Each entry also keeps that screen's arguments and saved state, so returning to it restores where the user was. When the stack has only the root screen, Back leaves the app.

---

### Q2. What is a deep link?

**Answer**

A deep link is a URL that opens a specific screen inside an app instead of its home screen — for example, a link that opens a particular invoice or lesson. Deep links come from other apps, websites, notifications, emails or QR codes. The app parses the URL, checks its parameters, and shows the matching screen, often after asking the user to sign in.

---

### Q3. What is the difference between a custom URL scheme and an App Link or Universal Link?

**Answer**

A custom scheme like `payflow://pay` can be registered by any app, so another app could intercept it, and it doesn't work if the app isn't installed. App Links (Android) and Universal Links (iOS) are normal `https://` links: the operating system opens them in the app only if the website's domain publishes a file approving that specific app. If the app isn't installed, the link simply opens the website. That makes verified links safer and more reliable.

---

### Q4. What should happen when the user presses Back after opening a deep link?

**Answer**

Back should take the user to the screen's natural parent inside the app — for example, from a lesson to its course and then to home — not drop them out of the app or back into a login screen. Apps achieve this with a synthetic back stack: they insert the parent screens below the deep-linked one, as if the user had navigated there by hand. After a completed flow like a payment, Back should not reopen the finished screens.

---

### Q5. Why should destinations use typed routes instead of strings?

**Answer**

With string routes like `"invoice/{id}"`, a typo or a missing argument only fails when the code runs, sometimes only in production. Typed routes — a Kotlin data class, a Swift enum case or a TypeScript param list — make the compiler check that every navigation passes the right arguments with the right types. They're also easy to serialize, so the back stack can be saved and restored, and easy to test.

---

## Intermediate

### Q1. How does Android App Link or iOS Universal Link verification work?

**Answer**

On Android, the app's manifest declares an intent filter for `https://payflow.example` with `android:autoVerify="true"`. The system fetches `/.well-known/assetlinks.json` from that domain and checks it lists the app's package name and SHA-256 signing-certificate fingerprint; if so, links open directly in the app. On iOS, the app has the Associated Domains entitlement `applinks:payflow.example`, and Apple's CDN fetches `/.well-known/apple-app-site-association`, which lists app IDs (team ID plus bundle ID) and the paths they handle. Both files must be served over https without redirects, and verification failures silently fall back to the browser.

---

### Q2. How do you build a synthetic back stack?

**Answer**

When a link or notification targets a deep screen, the app inserts the screens that would normally lead to it underneath the target: for a lesson, `[Home, Course, Lesson]`. Android's Navigation library does this for deep links using the graph's start destination and the target's parent graphs, and `TaskStackBuilder` builds it for notification `PendingIntent`s. SwiftUI sets the `NavigationStack` path array directly; `go_router` builds it from nested routes; React Navigation uses `initialRouteName` in the linking configuration. The target should be pushed as single top so repeated links don't duplicate it.

---

### Q3. How do you gate a deep-linked screen behind login without losing the destination?

**Answer**

Put the guard in the router, not in each screen. When a navigation targets a protected route and the user isn't signed in, the router redirects to login and remembers the original destination — as a query parameter (`/login?from=/pay/inv_…`), a pending route in memory, or saved state. After a successful login, it navigates to the remembered destination and removes login from the stack, so Back doesn't return to it. The remembered destination must be an internal route produced by the router, never an arbitrary URL from outside, or it becomes an open redirect.

---

### Q4. How do bottom tabs keep separate back stacks?

**Answer**

Each tab owns its own stack. Switching tabs changes which stack is visible without clearing the others, so returning to a tab shows the screen the user left. Navigation Compose does this with `saveState = true` and `restoreState = true` when switching tabs; SwiftUI uses one `NavigationStack` per tab; `go_router` uses `StatefulShellRoute`; React Navigation nests a stack navigator inside each tab. Platform conventions differ for Back at a tab's root: Android apps commonly return to the start tab, while iOS has no system Back, and swipe-back only pops within the current tab.

---

### Q5. How is navigation state restored after process death?

**Answer**

Because routes are small serializable values, the router writes the back stack — the list of routes and their arguments, plus each entry's saved state — into the platform's saved state: the Activity's saved-state Bundle on Android, `@SceneStorage` or a `Codable` path on iOS, Flutter's restoration framework, or persisted navigation state in React Navigation. After the process restarts, the router rebuilds the stack from those routes. Each screen then reloads its own data by ID from a cache or the network; screen data isn't stored in the navigation state, which must stay small.

---

## Senior

### Q1. What security risks do deep links create, and how do you mitigate them?

**Answer**

**Risks:**

* **Interception** — custom schemes claimed by malicious apps.
* **Parameter tampering** — amounts, recipients or flags taken from the URL.
* **Unauthorized access** — guessable IDs opening other users' data.
* **Open redirects** — `from=` parameters sending users to attacker URLs.
* **Unintended actions** — a link that performs an action, like paying or deleting, without confirmation.
* **Exported components** — an Activity exported by mistake can be launched directly with crafted extras.

**Mitigations:**

* Use verified https links only for sensitive flows.
* Carry opaque, random IDs and fetch details from the server, which checks ownership.
* Validate every parameter strictly.
* Allow only internal redirect targets.
* Require explicit confirmation for any action.
* Export only the components that must be exported.

I'd add malicious-link test cases to CI and include deep links in security reviews.

---

### Q2. How would you test navigation in a large app?

**Answer**

**Unit tests:** cover the router — link parsing (valid, invalid and malicious URLs), redirects for auth and roles, and the back stacks produced by deep links and completed flows.

**Integration tests:** drive navigation with real navigators — Compose's `TestNavHostController`, XCUITest, Flutter widget tests with `go_router`, React Navigation with Testing Library — and assert the current destination and back behaviour.

**End-to-end tests:** open real links with `adb shell am start -a android.intent.action.VIEW -d <url>` and `xcrun simctl openurl`, including cold start and process-death restoration.

**Production:** monitor App Link verification status and AASA availability with synthetic checks, and track deep-link success rate (link opened → screen shown) in analytics.

---

### Q3. Universal Links suddenly start opening Safari instead of the app. How do you investigate?

**Answer**

First check the AASA file:

* Is `https://payflow.example/.well-known/apple-app-site-association` reachable, served with a JSON content type, without redirects?
* Does it list the right team ID and bundle ID and the affected paths?

Recent changes are prime suspects: a website deployment, CDN or WAF rules blocking Apple's crawler, a new domain or path, or a bundle ID or team change. Apple's CDN caches the file, so a broken file can affect devices for a while, and a fix can take time to propagate; developer mode with `?mode=developer` in the entitlement bypasses the CDN for testing. Also check the app's Associated Domains entitlement in the shipped build's provisioning profile. Finally, users who long-pressed a link and chose "Open in Safari" disable Universal Links for that domain on their device until they choose "Open in app". I'd add a synthetic monitor that fetches and validates the AASA file and alerts on changes.

---

### Q4. How do you structure navigation in a modular app with many feature teams?

**Answer**

Each feature module owns its **nested graph** and its screens, and exposes only typed **route contracts** — public route types and argument types — in a lightweight API module. Other features navigate by depending on the API module, not on the implementation, which avoids circular dependencies. A central app module assembles the graphs, owns cross-cutting concerns (auth and role redirects, deep-link registration, analytics), and maps external URLs to routes. Deep-link patterns are declared next to each feature's routes and checked centrally for conflicts in CI. This keeps teams independent while one router enforces consistent behaviour.

---

### Q5. How does predictive back on Android change how apps handle Back?

**Answer**

With predictive back (Android 14 and later, with system animations by default on newer versions), the system shows a preview of where Back will go while the user is still performing the gesture — the previous screen or the home screen. To show that preview, the system must know **in advance** whether the app will handle Back. So apps can no longer decide at the last moment by overriding `onBackPressed()`. Instead, they register callbacks with `OnBackPressedDispatcher` (or Compose's `BackHandler` / `PredictiveBackHandler`) and enable them only while they intend to intercept Back — for example, while a form has unsaved changes. Navigation libraries handle this for normal stack pops; custom interception must be explicit and state-driven.

---

## Staff Engineer

### Q1. Design PayFlow's payment-request links end to end, from creation to payment.

**Answer**

**Creation:** the payee's app calls `POST /payment-requests` with the amount and note. The server creates a request with a random, unguessable ID, an expiry and a status, and returns `https://payflow.example/pay/req_<id>`.

**Opening:** the link is a verified App Link / Universal Link (assetlinks and AASA restricted to `/pay/*`), with a web page fallback that shows the request and an install or web-pay option.

**In app:** one router parses and validates the ID, redirects to sign-in if needed, then shows a confirmation screen populated from `GET /payment-requests/{id}`. The server checks status, expiry and any intended-payer restriction. Paying uses an idempotency key, and completion pops the flow back to Home.

**Abuse controls:** rate limits on creation, verified payee names on the confirmation screen, fraud scoring, and the ability to cancel requests.

**Observability:** a funnel (link opened → app or web → signed in → confirmed → paid) and verification-health monitoring.

**Rollout:** web fallback first, then app handling behind a flag, checking that the funnel improves.

---

### Q2. Design a navigation architecture shared by notifications, links, widgets and an AI assistant in EduVerse.

**Answer**

**One router, many sources.** Every entry point produces a `NavigationRequest(route, source)`:

* Links via a URL parser.
* Notifications via payloads containing a route ID and arguments.
* Widgets via typed intents.
* The assistant via structured actions validated against a schema.

**Single pipeline.** Requests pass through one sequence: validation, role and auth redirects, feature flags (a disabled feature falls back to Home), then back-stack synthesis per destination type, applied with single-top rules.

**Contracts.** Routes are typed and owned by feature modules; their URL mappings are versioned. The assistant can only emit routes on an allowlist, and the user always confirms the action.

**Testing.** A table of every route × source × auth state × app state (cold, warm, process death) runs in CI.

**Observability.** Analytics tag each navigation with its source, so the team can measure notification click-through to screen shown, broken links and assistant suggestion acceptance.

**Rollout.** New sources start behind flags.

---

### Q3. Your app's links are shared millions of times and must keep working for years. How do you design and govern URLs?

**Answer**

**Treat URLs as a public, versioned API.**

* **Design:** stable, human-readable paths built on opaque IDs (`/courses/{courseSlug}/lessons/{lessonId}`), no secrets or sensitive data in URLs, and optional parameters that are safe to ignore.
* **Governance:** a registry of every pattern, with an owner, the app versions that support it, and its web fallback page. Changes go through review. Patterns are never removed — old URLs redirect to new ones on the web side and map to new routes in the app.
* **Compatibility:** old app versions that don't know a new path must fall back gracefully (open Home or the website).
* **Infrastructure:** high availability for the verification files and fallback pages, monitored with synthetic checks.
* **Analytics:** track link usage by pattern and app version to know when a legacy mapping can be simplified.
* **Testing:** a corpus of real historical links (anonymized) replayed against each release, so a refactor can't silently break links shared years ago.
