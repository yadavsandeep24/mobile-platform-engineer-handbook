# Navigation

> **Volume 4 – Mobile Platform**
>
> *"Every screen is an address. Every address is untrusted input."*

---

## 1. Introduction

Priya's tuition teacher sends her a PayFlow payment request in WhatsApp: a link, `https://payflow.example/pay/inv_8F3k2Q9z`, for this month's fee.

She taps it. In the next two seconds, PayFlow has to:

* **Open, not the browser** — the link must launch the PayFlow app, and only the genuine PayFlow app.
* **Start from nothing** — PayFlow wasn't running, so this is a cold start straight into a deep screen.
* **Ask her to sign in** — her session expired last week, and an invoice is private.
* **Show the right invoice** — loaded from PayFlow's server, not from numbers in the link that anyone could edit.
* **Make Back sensible** — after paying, Back should take her to PayFlow's home screen, not drop her out of the app or back into the login screen.

That's **navigation**: deciding which screen is shown, how users move between screens, what Back does, and how the outside world — links, notifications, other apps — can open a specific screen. It looks like simple plumbing until you add deep links, authentication, tabs, process death and security.

This chapter explains back stacks, navigation graphs, typed routes, deep links and their verification, synthetic back stacks, tabs, auth redirects and state restoration across Android, iOS, Flutter and React Native.

<!-- diagram: diagrams/01-scenario.mmd -->
```mermaid
flowchart TB
    W["Priya taps a link in WhatsApp<br/>payflow.example/pay/inv_8F3k2Q9z"] --> O["PayFlow opens · cold start"]
    O --> L["not signed in → login"]
    L --> I["invoice screen"]
    I --> B["Back → PayFlow home<br/>not out of the app"]
```

### Learning Objectives

After completing this chapter, you will be able to:

* Model navigation as a back stack and a navigation graph.
* Use typed routes instead of raw strings for destinations and arguments.
* Explain custom schemes versus verified App Links and Universal Links.
* Parse and validate deep links, and build a synthetic back stack.
* Gate protected screens behind authentication without losing the destination.
* Handle tabs with separate back stacks, and restore navigation after process death.
* Treat links as untrusted input in payment and education flows.

---

## 2. Why Is Navigation Designed This Way?

### Screens Form a Stack

Mobile apps inherited the idea of a **stack** of screens from early phone UIs: opening a screen pushes it on top; pressing Back (Android) or swiping back (iOS) pops it. Android built it into **tasks and Activities**; iOS into **`UINavigationController`**'s push and pop. It's the [stack](../../02-data-structures/06-stack/README.md) data structure, used every day by billions of people.

### The Web Already Had Addresses

On the web, every page has a URL that anyone can share, bookmark or link to. Early mobile apps had no equivalent: screens were reachable only by tapping through the app. As apps replaced websites, they needed **deep links** — addresses that open a specific screen.

### Custom Schemes, Then Verified Links

* **Custom URL schemes** (`payflow://pay?...`) came first. Any app could register any scheme, so a malicious app could claim `payflow://` and receive payment links. If the app wasn't installed, the link did nothing.
* **Verified https links** fixed both problems. In 2015, iOS 9 introduced **Universal Links** and Android 6.0 introduced **Android App Links**. A normal `https://` link opens the app only if the **domain owner** publishes a file approving that app; otherwise it opens the website.

### From Imperative to Declarative Navigation

Early navigation was imperative: "start this Activity", "push this view controller". As apps grew, teams moved to navigation described as data:

* **Android:** the Navigation component (2018) introduced navigation graphs; Navigation Compose and **type-safe routes** (2024) describe destinations as Kotlin types.
* **iOS:** SwiftUI's **`NavigationStack`** (iOS 16, 2022) binds the back stack to an array of values.
* **Flutter:** the **Router** API ("Navigator 2.0", 2020) and the `go_router` package make navigation URL-based and declarative.
* **React Native:** React Navigation describes navigators as components, with a linking configuration for URLs.

The common idea: **the back stack is state**, and screens are a function of that state — just like the rest of a modern UI.

---

## 3. Problem Statement

> **How can an app move users between screens predictably, let links and notifications open any screen safely, and keep the user's place through authentication, tabs and process death?**

### EduVerse

Notifications open a specific lesson at a specific timestamp. Bottom tabs (Learn, Quiz, Profile) each keep their own history. Teachers share lesson links that must open the app or the website.

### PayFlow

Payment request links open a specific invoice, only for the signed-in payer, with details fetched from the server. After payment, Back must not reopen the invoice or the checkout.

### Engineering Challenge

| Application     | Navigation challenge | Technique |
| --------------- | -------------------- | --------- |
| Messaging App | Notification opens a chat deep in the app | Deep link + synthetic back stack |
| Video Streaming | Shared links to an episode at a time | Verified links with typed parameters |
| FinTech App | Payment links behind login | Auth redirect, server-side validation |
| EdTech App | Tabs with separate histories | Multiple back stacks |
| AI Assistant | Assistant suggests "open lesson 4" | Typed routes through the same validated router |

Engineers must decide:

* How are destinations and their arguments represented?
* Which links can open the app, and how are they verified?
* What does Back do after a deep link, a login or a completed flow?
* How is navigation state saved and restored?

---

## 4. Internal Working

### The Back Stack

<!-- diagram: diagrams/02-back-stack.mmd -->
```mermaid
flowchart TB
    H["push Home"] --> C["push Course"]
    C --> L["push Lesson · on top"]
    L -->|"Back pops"| C2["Course on top again"]
    C2 -->|"Back pops"| H2["Home"]
    H2 -->|"Back at root"| X["leave the app"]
```

| Operation | Effect | Example |
| --------- | ------ | ------- |
| Push (navigate) | Add a destination on top | Open a lesson |
| Pop (Back) | Remove the top destination | Return to the course |
| Pop up to | Remove entries until a given destination | After payment, return to Home |
| Replace | Pop then push | Login → Home after sign-in |
| Single top | Don't push a destination already on top | Tapping the same notification twice |

Each **back stack entry** holds more than a screen name: its arguments, its saved UI state and, on Android, its own `ViewModelStore` and lifecycle. Popping an entry destroys that state.

### Navigation Graphs and Typed Routes

A **navigation graph** lists the destinations and how they connect, including nested graphs for multi-step flows like checkout.

<!-- diagram: diagrams/03-graph.mmd -->
```mermaid
flowchart TB
    subgraph CO["checkout · nested graph"]
        M["choose method"] --> PIN["confirm"]
    end
    S["start: Home"] --> I["Invoice"]
    S --> P["Payment history"]
    I --> M
    PIN --> R["Receipt"]
```

Destinations used to be identified by strings (`"invoice/{id}"`), which fail at runtime when misspelled. **Typed routes** make each destination a type with typed arguments:

| Platform | Typed route |
| -------- | ----------- |
| Navigation Compose | `@Serializable data class InvoiceRoute(val invoiceId: String)` |
| SwiftUI | `enum Route: Hashable { case invoice(id: String) }` |
| Flutter `go_router` | Path patterns, optionally with generated typed routes |
| React Navigation | A TypeScript param list: `Invoice: { invoiceId: string }` |

### Deep Links

A **deep link** is a URL that opens a specific screen. There are two kinds:

<!-- diagram: diagrams/04-link-types.mmd -->
```mermaid
flowchart TB
    CS["custom scheme<br/>payflow://pay?inv=…"] --> ANY["any installed app<br/>can register it"]
    VL["verified https link<br/>App Links · Universal Links"] --> DOM["domain publishes which<br/>app may open it"]
    VL --> WEB["no app installed?<br/>opens the website"]
```

| | Custom scheme (`payflow://…`) | Verified https link |
| --- | --- | --- |
| Who can claim it | Any app | Only apps the domain approves |
| App not installed | Link fails | Website opens |
| Shareable on the web | Poorly | Yes — it's a normal URL |
| Name | — | Android App Links, iOS Universal Links |

### Link Verification

<!-- diagram: diagrams/05-verification.mmd -->
```mermaid
flowchart TB
    I["app installed<br/>declares payflow.example"] --> F["OS fetches assetlinks.json /<br/>apple-app-site-association"]
    F --> M{"file lists this app's<br/>package + signature?"}
    M -->|"yes"| V["links open in the app"]
    M -->|"no"| B["links open in the browser"]
```

* **Android:** the app declares an intent filter with `android:autoVerify="true"` for `https://payflow.example`. The OS fetches `https://payflow.example/.well-known/assetlinks.json` and checks that it lists the app's package name and signing-certificate fingerprint. Since Android 12, unverified web links open in the browser by default.
* **iOS:** the app declares the **Associated Domains** entitlement `applinks:payflow.example`. Apple's CDN fetches `https://payflow.example/.well-known/apple-app-site-association` and checks that it lists the app's team and bundle ID, and which paths it handles.

### Handling a Deep Link

<!-- diagram: diagrams/06-deep-link-flow.mmd -->
```mermaid
flowchart TB
    U["incoming URL"] --> P["parse into typed route"]
    P --> V{"valid parameters?"}
    V -->|"no"| H["open Home"]
    V -->|"yes"| A{"signed in?"}
    A -->|"no"| LG["Login, then continue"]
    A -->|"yes"| ST["build back stack<br/>Home → target"]
```

1. **Parse** the URL into a typed route. Unknown paths fall back to Home.
2. **Validate** every parameter: format, length, range. A link is user-controllable input.
3. **Authenticate:** protected routes go through login first, remembering the destination.
4. **Build the back stack** the user would have had if they'd navigated there by hand.
5. **Load data from the server** using IDs from the link — never trust amounts, names or permissions carried in the URL.

### Synthetic Back Stacks

A notification or link opens a screen deep in the app. If that screen were the only entry on the stack, Back would leave the app — surprising and disorienting. Instead, the app builds a **synthetic back stack** of the screen's natural parents.

<!-- diagram: diagrams/07-synthetic-stack.mmd -->
```mermaid
flowchart TB
    L["link to Lesson 4"] --> S1["Home"]
    S1 --> S2["Course: Biology"]
    S2 --> S3["Lesson 4 · shown"]
    S3 -->|"Back"| S2B["Course: Biology"]
```

Android's Navigation library does this automatically for deep links (it adds the graph's start destination and parents); SwiftUI apps set the `NavigationStack` path array directly; React Navigation's `initialRouteName` in the linking config places a screen below the target.

### Tabs: Multiple Back Stacks

Bottom tabs each keep their own history. Switching tabs must not lose it, and Back at a tab's root usually returns to the start tab before leaving the app.

<!-- diagram: diagrams/08-tabs.mmd -->
```mermaid
flowchart TB
    T["tab bar"] --> L["Learn stack<br/>Learn → Course → Lesson"]
    T --> Q["Quiz stack<br/>Quiz → Weekly quiz"]
    T --> P["Profile stack<br/>Profile"]
    Q -->|"Back at Quiz root"| L
```

Navigation Compose supports multiple back stacks with `saveState`/`restoreState`; SwiftUI apps use one `NavigationStack` per tab; `go_router` has `StatefulShellRoute`; React Navigation nests a stack navigator inside each tab.

### Auth Gating

<!-- diagram: diagrams/09-auth-redirect.mmd -->
```mermaid
flowchart TB
    R["navigate to /pay/inv_8F3k2Q9z"] --> G{"signed in?"}
    G -->|"no"| L["/login?from=/pay/inv_8F3k2Q9z"]
    L --> S["sign in succeeds"]
    S --> T["redirect to the<br/>remembered route"]
    G -->|"yes"| T
```

Protected destinations are guarded in **one place** — a router redirect or a guard in the navigation layer — not in every screen. The redirect remembers the original destination (`/login?from=/pay/inv_8F3k2Q9z`) and continues there after sign-in.

### Back Gestures

* **Android:** Back is a system gesture handled by `OnBackPressedDispatcher` (and Compose's `BackHandler`). From Android 14 onward, **predictive back** shows a preview of the destination during the gesture, so apps must declare back behaviour ahead of time instead of overriding `onBackPressed()` at the last moment.
* **iOS:** an edge swipe pops the navigation stack; modals are dismissed by swiping down. Apps block it only for real reasons (an unsaved form) and confirm instead of silently ignoring it.

---

## 5. Navigation State Representation

### The Back Stack as Data

| Entry field | Example | Purpose |
| ----------- | ------- | ------- |
| Route type | `InvoiceRoute` | Which destination |
| Arguments | `invoiceId = "inv_8F3k2Q9z"` | Input to the screen |
| Entry ID | Generated key | Distinguishes two entries of the same route |
| Saved state | Scroll position, form text | Restored when returning |
| Owned objects | `ViewModel`, lifecycle (Android) | Destroyed when the entry is popped |

Because routes are small, serializable values, the whole stack can be written into saved state and restored after process death.

<!-- diagram: diagrams/11-restoration.mmd -->
```mermaid
flowchart TB
    S["stack: Home → Course → Lesson"] --> SV["saved as routes<br/>in saved state"]
    SV --> K["process killed"]
    K --> RB["routes read back"]
    RB --> RE["stack rebuilt · screens<br/>reload their own data"]
```

### Platform Representations

| Platform | Back stack lives in | Restored after process death by |
| -------- | ------------------- | ------------------------------- |
| Navigation Compose | `NavController`'s entries | Saved-state Bundle (routes are `@Serializable`) |
| SwiftUI | `@State` / `@Published var path: [Route]` | `Codable` path in `@SceneStorage` or `NavigationPath.codable` |
| Flutter | Router's configuration (a URI plus page list) | Restoration framework (`restorationScopeId`) |
| React Navigation | The navigation state object | Persisted state (`initialState` / `onStateChange`) |

> **Note:** Restore **routes**, not screen data. A restored invoice screen reloads the invoice from the server or cache by its ID ([Android](../android/README.md#5-process-and-state-representation)).

### Runtime Caveats

* **JVM / ART:** each back-stack entry on Android has its own `ViewModelStore`; deep stacks keep all their ViewModels alive in memory.
* **Swift / ARC:** views in a `NavigationStack` are values, but the view models they create are reference types; a closure in a popped screen that captures a long-lived router strongly can keep it alive.
* **Dart VM:** each page in Flutter's navigator keeps its element subtree mounted; long stacks keep their widgets and controllers in memory.

---

## 6. Step-by-Step Execution

Priya taps `https://payflow.example/pay/inv_8F3k2Q9z` in WhatsApp. PayFlow is installed, not running, and her session has expired.

<!-- diagram: diagrams/10-worked-example.mmd -->
```mermaid
flowchart TB
    A["tap verified link"] --> B["OS starts PayFlow<br/>with the URL"]
    B --> C["parse → Invoice inv_8F3k2Q9z"]
    C --> D["not signed in → Login<br/>over Home + Invoice"]
    D --> E["sign in · pop Login"]
    E --> F["invoice loads from server<br/>Back → Home"]
```

**Step 1 — Verification (earlier, at install):** When PayFlow was installed, Android fetched `assetlinks.json` from `payflow.example` and found PayFlow's package name and signing fingerprint. The domain is verified, so the OS knows this link belongs to PayFlow.

**Step 2 — Launch:** The OS starts PayFlow's process and its single Activity with an `ACTION_VIEW` Intent containing the URL. No chooser dialog appears.

**Step 3 — Parse:** The navigation layer matches the path `/pay/inv_8F3k2Q9z` against its patterns and produces `Invoice(invoiceId = "inv_8F3k2Q9z")`. The ID matches the expected format `inv_` followed by 6–32 letters and digits.

**Step 4 — Build the stack:** The router builds `[Home, Invoice]` so Back has somewhere sensible to go.

**Step 5 — Auth gate:** She isn't signed in. The router pushes `Login` on top: `[Home, Invoice, Login]`. The invoice screen doesn't load any data yet.

**Step 6 — Sign in:** After she signs in with her PIN, `Login` pops itself: `[Home, Invoice]`.

**Step 7 — Load:** The invoice screen asks PayFlow's server for invoice `inv_8F3k2Q9z`. The server checks that this invoice was sent to Priya — the link alone grants nothing — and returns the payee, amount and due date. The amount shown comes from the server, not the URL.

**Step 8 — Pay and leave:** She pays. The app navigates to the receipt and pops everything up to Home, so the stack is `[Home, Receipt]`. Back from the receipt goes to Home, and Back again leaves the app. The invoice and checkout can't be reopened by accident.

---

## 7. Time Complexity

| Operation | Cost | Why |
| --------- | ---: | --- |
| Push / pop | O(1) | Stack operations on the top entry |
| Pop up to a destination | O(entries removed) | Each popped entry is destroyed |
| Match a URL against patterns (list) | O(patterns × path segments) | Each pattern is compared segment by segment |
| Match with a route trie | O(path segments) | One trie step per segment ([Trie](../../02-data-structures/15-trie/README.md)) |
| Save or restore the stack | O(stack depth) | Each entry's route and state is serialized |
| Synthetic stack | O(depth of the target in the graph) | One entry per parent |

Navigation work is tiny next to what screens do on arrival: loading data, inflating layouts, starting animations. The performance risks are elsewhere — a heavy first screen after a deep link, or a stack that grows without bound.

---

## 8. Space Complexity

| Item | Memory | Grows with |
| ---- | -----: | ---------- |
| Back stack entries | O(depth) | Every pushed screen |
| Per-entry state | ViewModels, view state, mounted widgets | Depth × screen weight |
| Saved navigation state | O(depth × route size) | Must stay small — it shares the saved-state budget |
| Tabs | One stack per tab | Number of tabs × their depth |

An unbounded stack — for example, a "next lesson" button that pushes instead of replacing — keeps every lesson screen and its player in memory. Use **replace**, **single top** and **pop up to** so the stack reflects what Back should actually do.

---

## 9. Advantages and Risks

**Advantages of declarative, typed navigation:**

* Back behaviour is predictable and testable: the stack is data.
* Typed routes catch missing or misspelled arguments at compile time.
* Verified links open the right app securely, with a web fallback.
* Deep links, notifications and the app's own UI all use one router.
* Navigation state survives process death.

**Risks:**

* **Link hijacking** — custom schemes claimed by other apps.
* **Trusting link parameters** — amounts, recipients or permissions taken from the URL.
* **Broken Back** — deep links with no parents; login screens left on the stack; completed flows reachable again.
* **Unbounded stacks** — memory growth from repeated pushes.
* **Inconsistent guards** — auth checks scattered across screens, one forgotten.
* **Verification drift** — signing-key changes or CDN caching break `assetlinks.json` or AASA verification, and links silently start opening the browser.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

A deep-link parser that produces typed routes, validates parameters and builds the back stack — runnable on any JVM.

```kotlin
import java.net.URI

/** Typed destinations: the rest of the app never handles raw URL strings. */
sealed interface Route {
    data object Home : Route
    data object Login : Route
    data class Invoice(val invoiceId: String) : Route
    data class Lesson(val courseId: String, val lessonId: String, val startSec: Int) : Route
}

/** Turns a verified https link into a typed route, validating every parameter. */
object DeepLinkParser {
    private val host = "payflow.example"
    private val invoiceId = Regex("""^inv_[A-Za-z0-9]{6,32}$""")
    private val slug = Regex("""^[a-z0-9-]{1,64}$""")

    fun parse(link: String): Route? {
        val uri = runCatching { URI(link) }.getOrNull() ?: return null
        if (uri.scheme != "https" || uri.host != host) return null          // only our verified domain
        val parts = uri.path.trim('/').split('/')
        val query = uri.query.orEmpty().split('&').mapNotNull {
            it.split('=', limit = 2).takeIf { kv -> kv.size == 2 }?.let { kv -> kv[0] to kv[1] }
        }.toMap()
        return when {
            parts.size == 2 && parts[0] == "pay" && invoiceId.matches(parts[1]) -> Route.Invoice(parts[1])
            parts.size == 4 && parts[0] == "courses" && parts[2] == "lessons" &&
                slug.matches(parts[1]) && slug.matches(parts[3]) ->
                Route.Lesson(parts[1], parts[3], query["t"]?.toIntOrNull()?.coerceIn(0, 6 * 3600) ?: 0)
            else -> null                                                       // unknown: open Home instead
        }
    }
}

/**
 * The back stack a deep link should produce, so Back behaves as if the user had navigated there.
 * Protected routes are preceded by Login when the user is signed out.
 */
fun backStackFor(target: Route, signedIn: Boolean): List<Route> {
    val stack = mutableListOf<Route>(Route.Home)
    if (target is Route.Invoice && !signedIn) stack += Route.Login
    if (target != Route.Home) stack += target
    return stack
}

fun main() {
    val links = listOf(
        "https://payflow.example/pay/inv_8F3k2Q9z",
        "https://payflow.example/courses/biology-12/lessons/cell-division?t=754",
        "https://payflow.example/pay/../../admin",
        "https://evil.example/pay/inv_8F3k2Q9z",
    )
    for (link in links) {
        val route = DeepLinkParser.parse(link)
        println("$route -> ${route?.let { backStackFor(it, signedIn = false) } ?: listOf(Route.Home)}")
    }
}
```

Output:

```
Invoice(invoiceId=inv_8F3k2Q9z) -> [Home, Login, Invoice(invoiceId=inv_8F3k2Q9z)]
Lesson(courseId=biology-12, lessonId=cell-division, startSec=754) -> [Home, Lesson(courseId=biology-12, lessonId=cell-division, startSec=754)]
null -> [Home]
null -> [Home]
```

What happens internally:

* Only `https` links on PayFlow's own host are accepted. A look-alike domain is rejected even if the path is valid.
* Each parameter is checked against a strict pattern; the lesson timestamp is clamped to a sane range. The path-traversal attempt doesn't match any pattern and falls back to Home.
* This simplified stack puts `Login` under the invoice to show that protected routes need it; real routers usually show login **on top** of the target and pop it after sign-in, as in the [Android example](#12-android-example). Either way, the rule lives in one function, not in each screen.

---

## 11. Dart Example

Bottom tabs with one back stack each — the behaviour users expect from EduVerse's Learn, Quiz and Profile tabs.

```dart
/// Bottom tabs with one back stack each — the model behind Navigation's multiple back stacks,
/// go_router's StatefulShellRoute and SwiftUI's per-tab NavigationStack.
class TabNavigator {
  TabNavigator(List<String> tabs, {required this.startTab})
      : _stacks = {for (final t in tabs) t: [t]},
        current = startTab;

  final String startTab;
  final Map<String, List<String>> _stacks;
  String current;

  void selectTab(String tab) => current = tab;           // switching keeps each tab's history
  void push(String screen) => _stacks[current]!.add(screen);

  /// Back pops the current tab; at a tab's root it returns to the start tab; at the start root it exits.
  String back() {
    final stack = _stacks[current]!;
    if (stack.length > 1) {
      stack.removeLast();
      return 'show ${stack.last}';
    }
    if (current != startTab) {
      current = startTab;
      return 'show ${_stacks[current]!.last} (start tab)';
    }
    return 'exit app';
  }

  @override
  String toString() => '$current: ${_stacks[current]}';
}

void main() {
  final nav = TabNavigator(['learn', 'quiz', 'profile'], startTab: 'learn');
  nav.push('course:biology');
  nav.push('lesson:cells');
  nav.selectTab('quiz');
  nav.push('quiz:weekly');
  print(nav);
  nav.selectTab('learn');
  print(nav);                       // learn's history is still there
  nav.selectTab('quiz');
  for (var i = 0; i < 5; i++) {
    print(nav.back());
  }
}
```

Output:

```
quiz: [quiz, quiz:weekly]
learn: [learn, course:biology, lesson:cells]
show quiz
show lesson:cells (start tab)
show course:biology
show learn
exit app
```

* Each tab owns a separate list; switching tabs only changes `current`, so the Learn tab still shows the lesson Priya left.
* Back at the Quiz tab's root goes to the start tab — the convention on Android — and only Back at the start tab's root exits.
* iOS apps usually don't jump tabs on back; swipe-back pops within the current tab only. Platform conventions differ, and cross-platform apps should follow each.

---

## 12. Android Example

Type-safe Navigation Compose (Navigation 2.8+) with a verified https deep link and an auth gate.

```kotlin
import androidx.compose.material3.Button
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.navigation.NavHostController
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.rememberNavController
import androidx.navigation.navDeepLink
import androidx.navigation.toRoute
import kotlinx.serialization.Serializable

@Serializable data object HomeRoute
@Serializable data object LoginRoute
@Serializable data class InvoiceRoute(val invoiceId: String)

/** PayFlow's graph with type-safe routes (Navigation 2.8+) and a verified https deep link. */
@Composable
fun PayFlowNavHost(signedIn: () -> Boolean, nav: NavHostController = rememberNavController()) {
    NavHost(navController = nav, startDestination = HomeRoute) {
        composable<HomeRoute> {
            Text("Home")
        }
        composable<LoginRoute> {
            Button(onClick = { nav.popBackStack() }) { Text("Sign in") }   // returns to the invoice
        }
        composable<InvoiceRoute>(
            deepLinks = listOf(navDeepLink<InvoiceRoute>(basePath = "https://payflow.example/pay")),
        ) { entry ->
            val route = entry.toRoute<InvoiceRoute>()
            if (!signedIn()) {
                // Navigate as a side effect, not during composition; the invoice stays under Login.
                LaunchedEffect(Unit) { nav.navigate(LoginRoute) }
            } else {
                InvoiceScreen(route.invoiceId, onPaid = {
                    nav.navigate(HomeRoute) { popUpTo<HomeRoute> { inclusive = true } }   // Back won't reopen it
                })
            }
        }
    }
}

@Composable
fun InvoiceScreen(invoiceId: String, onPaid: () -> Unit) {
    Button(onClick = onPaid) { Text("Pay invoice $invoiceId") }
}
```

The manifest declares the verified link, and the domain approves the app:

```xml
<activity android:name=".MainActivity" android:exported="true">
    <intent-filter android:autoVerify="true">
        <action android:name="android.intent.action.VIEW" />
        <category android:name="android.intent.category.DEFAULT" />
        <category android:name="android.intent.category.BROWSABLE" />
        <data android:scheme="https" android:host="payflow.example" android:pathPrefix="/pay/" />
    </intent-filter>
</activity>
```

```json
[{
  "relation": ["delegate_permission/common.handle_all_urls"],
  "target": {
    "namespace": "android_app",
    "package_name": "com.payflow.app",
    "sha256_cert_fingerprints": ["<SHA-256 of the release signing certificate>"]
  }
}]
```

What happens internally:

* `@Serializable` routes let Navigation encode arguments into the back stack and saved state; `toRoute<InvoiceRoute>()` decodes them with types checked at compile time.
* `navDeepLink<InvoiceRoute>(basePath = …)` derives the pattern `https://payflow.example/pay/{invoiceId}` from the class's properties. When the Activity receives the Intent, `NavHost` matches it, builds a stack with the start destination underneath, and opens the invoice.
* `popUpTo<HomeRoute> { inclusive = true }` clears the stack back to (and including) Home before pushing a fresh Home, so the paid invoice can't be reached with Back.
* `assetlinks.json` is served at `https://payflow.example/.well-known/assetlinks.json`. Its fingerprint must match the certificate that signs the installed app — with Play App Signing, that's Google Play's signing key, not the upload key.

---

## 13. Flutter Example

`go_router` with a global auth redirect that remembers the destination, and per-route parameter validation.

```dart
import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

/// Signed-in state the router listens to; notifying re-runs redirects.
class Session extends ChangeNotifier {
  bool signedIn = false;
  void signIn() {
    signedIn = true;
    notifyListeners();
  }
}

final _invoiceId = RegExp(r'^inv_[A-Za-z0-9]{6,32}$');

GoRouter buildRouter(Session session) => GoRouter(
      refreshListenable: session,
      redirect: (context, state) {
        final goingToLogin = state.matchedLocation == '/login';
        if (!session.signedIn && state.matchedLocation.startsWith('/pay/')) {
          // Remember where the deep link wanted to go, then send the user to sign in.
          return Uri(path: '/login', queryParameters: {'from': state.uri.toString()}).toString();
        }
        if (session.signedIn && goingToLogin) {
          return state.uri.queryParameters['from'] ?? '/';
        }
        return null;                                        // no redirect
      },
      routes: [
        GoRoute(path: '/', builder: (_, _) => const Text('Home'), routes: [
          GoRoute(
            path: 'pay/:invoiceId',                          // https://payflow.example/pay/inv_…
            redirect: (_, state) =>
                _invoiceId.hasMatch(state.pathParameters['invoiceId']!) ? null : '/',
            builder: (_, state) => Text('Invoice ${state.pathParameters['invoiceId']}'),
          ),
        ]),
        GoRoute(
          path: '/login',
          builder: (_, _) => TextButton(onPressed: session.signIn, child: const Text('Sign in')),
        ),
      ],
    );
```

* Nesting `pay/:invoiceId` under `/` means a deep link produces the page stack `[Home, Invoice]` — a synthetic back stack for free.
* `refreshListenable` re-runs the redirect when `Session` notifies, so signing in automatically continues to the remembered `from` location.
* The `from` value is a path inside the app produced by the router itself. If it could come from outside, it would need validating too — otherwise it's an **open redirect**.
* On Android and iOS, Flutter receives verified links from the platform (configured with the same `assetlinks.json` and Associated Domains as native apps) and passes them to the router.

---

## 14. iOS Example

SwiftUI's `NavigationStack` bound to a typed path, with Universal Links handled in one router.

```swift
import SwiftUI

/// Typed destinations for PayFlow's main stack.
enum Route: Hashable, Codable {
    case invoice(id: String)
    case receipt(paymentId: String)
}

@MainActor
final class Router: ObservableObject {
    @Published var path: [Route] = []                 // the back stack, as plain data
    @Published var pendingAfterLogin: Route?
    var signedIn = false

    /// Handles https://payflow.example/pay/<invoiceId> from a Universal Link.
    func open(_ url: URL) {
        guard url.host == "payflow.example",
              url.pathComponents.count == 3, url.pathComponents[1] == "pay",
              url.pathComponents[2].range(of: #"^inv_[A-Za-z0-9]{6,32}$"#, options: .regularExpression) != nil
        else { return }                                // unknown or malformed: stay where we are
        let route = Route.invoice(id: url.pathComponents[2])
        if signedIn { path = [route] } else { pendingAfterLogin = route }
    }

    func didSignIn() {
        signedIn = true
        if let route = pendingAfterLogin { path = [route]; pendingAfterLogin = nil }
    }
}

struct RootView: View {
    @StateObject private var router = Router()

    var body: some View {
        NavigationStack(path: $router.path) {
            Text("Home")
                .navigationDestination(for: Route.self) { route in
                    switch route {
                    case .invoice(let id): Text("Invoice \(id)")
                    case .receipt(let paymentId): Text("Receipt \(paymentId)")
                    }
                }
        }
        .sheet(item: Binding(
            get: { router.pendingAfterLogin.map(LoginPrompt.init) },
            set: { if $0 == nil { router.pendingAfterLogin = nil } }
        )) { _ in
            Button("Sign in") { router.didSignIn() }
        }
        .onOpenURL { router.open($0) }                // Universal Links and custom schemes arrive here
    }
}

/// Identifiable wrapper so the login sheet appears while a deep link waits.
struct LoginPrompt: Identifiable {
    let route: Route
    var id: Route { route }
}
```

The domain's `apple-app-site-association` file approves the app for `/pay/` paths:

```json
{
  "applinks": {
    "details": [
      {
        "appIDs": ["ABCDE12345.com.payflow.app"],
        "components": [{ "/": "/pay/*", "comment": "Payment requests" }]
      }
    ]
  }
}
```

* The stack is an array of `Route` values: setting `path = [route]` shows Home with the invoice on top. Swipe-back pops the array.
* `Route` is `Codable`, so the path can be saved in `@SceneStorage` and restored if iOS discards the scene ([iOS](../ios/README.md#5-memory-and-state-representation)).
* While signed out, the destination waits in `pendingAfterLogin` and the login sheet appears; signing in clears it and sets the path.
* The app needs the Associated Domains entitlement `applinks:payflow.example`. Apple's CDN caches the AASA file, so changes can take time to reach devices.

---

## 15. React Native Example

React Navigation with a typed param list and a linking configuration for verified links.

```tsx
import { NavigationContainer, type LinkingOptions } from '@react-navigation/native';
import { createNativeStackNavigator, type NativeStackScreenProps } from '@react-navigation/native-stack';
import { useEffect } from 'react';
import { Text } from 'react-native';

/** Every screen and its typed params: navigate('Invoice', { invoiceId }) is checked by TypeScript. */
type RootStack = {
  Home: undefined;
  Login: { from?: string };
  Invoice: { invoiceId: string };
};

const Stack = createNativeStackNavigator<RootStack>();

/** Maps https://payflow.example/pay/inv_… to the Invoice screen, with Home underneath. */
const linking: LinkingOptions<RootStack> = {
  prefixes: ['https://payflow.example'],
  config: {
    initialRouteName: 'Home',              // synthesizes Home below the deep-linked screen
    screens: {
      Home: '',
      Invoice: {
        path: 'pay/:invoiceId',
        parse: { invoiceId: (id: string) => (/^inv_[A-Za-z0-9]{6,32}$/.test(id) ? id : 'invalid') },
      },
    },
  },
};

function InvoiceScreen({ route, navigation }: NativeStackScreenProps<RootStack, 'Invoice'>) {
  const invalid = route.params.invoiceId === 'invalid';
  useEffect(() => {
    if (invalid) navigation.replace('Home');   // never show a screen for a malformed link
  }, [invalid, navigation]);
  if (invalid) return null;
  return <Text>Invoice {route.params.invoiceId}</Text>;
}

export function App({ signedIn }: { signedIn: boolean }) {
  return (
    <NavigationContainer linking={linking}>
      <Stack.Navigator>
        <Stack.Screen name="Home" component={HomeScreen} />
        {signedIn ? (
          <Stack.Screen name="Invoice" component={InvoiceScreen} />
        ) : (
          <Stack.Screen name="Login" component={LoginScreen} />
        )}
      </Stack.Navigator>
    </NavigationContainer>
  );
}

function HomeScreen() {
  return <Text>Home</Text>;
}

function LoginScreen() {
  return <Text>Please sign in</Text>;
}
```

* The `RootStack` type makes `navigation.navigate('Invoice', { invoiceId })` a compile-time check; a missing parameter is a TypeScript error.
* Rendering protected screens only when `signedIn` is React Navigation's recommended auth pattern: signed-out users can't reach `Invoice` at all. To continue a link after login, the app keeps the incoming URL (from `Linking.getInitialURL` or the `url` event) and opens it once signed in.
* `replace` runs in an effect, not during render, so navigation stays a side effect of the screen appearing.

---

## 16. FinTech Example

### Payment Links Are Untrusted Input

<!-- diagram: diagrams/12-link-threats.mmd -->
```mermaid
flowchart TB
    L["incoming link"] --> T1["hijacked custom scheme"]
    L --> T2["tampered amount<br/>or recipient"]
    L --> T3["another user's<br/>invoice id"]
    T1 --> F1["use verified https links"]
    T2 --> F2["fetch details from server"]
    T3 --> F3["server checks access"]
```

| Threat | Example | PayFlow's defence |
| ------ | ------- | ----------------- |
| Scheme hijacking | A fake app registers `payflow://` and shows a lookalike screen | Only verified https links; no custom scheme for payments |
| Parameter tampering | `…/pay?to=attacker&amount=1` edited in transit | Links carry only an opaque invoice ID; payee and amount come from the server |
| Unauthorized access | Guessing another customer's invoice ID | IDs are long and random; the server checks the invoice belongs to the signed-in user |
| Replay | Paying the same link twice | Server-side invoice status and idempotency keys ([Payment System](../../08-system-design/payment-system/README.md)) |
| Open redirect | `…/login?from=https://evil.example` | `from` must be an internal route |
| Confusing Back | Back after payment reopens checkout | `popUpTo` Home after completion |

The confirmation screen always shows the payee name and amount from the server and requires an explicit action — a link never triggers a payment by itself.

---

## 17. EdTech Example

| EduVerse feature | Navigation pattern |
| ---------------- | ------------------ |
| "Class starts in 10 minutes" notification | Deep link to the live class with a synthetic stack `[Home, Course, Live class]` |
| Shared lesson link `…/courses/biology-12/lessons/cell-division?t=754` | Verified link; opens the lesson at 12:34; web fallback for students without the app |
| Learn / Quiz / Profile tabs | One back stack per tab, restored after process death |
| Timed quiz | Back shows "Leave the quiz?" instead of popping silently |
| Finishing a quiz | Replace the quiz with its results, so Back doesn't restart it |
| Teacher and student roles | One router; role-based redirects keep students out of teacher-only screens |

---

## 18. AI Example

### Letting an Assistant Navigate Safely

EduVerse's tutor can suggest actions: "Want to revise? **Open Lesson 4: Cell Division**."

* **The model returns a structured action**, such as `{"route": "lesson", "courseId": "biology-12", "lessonId": "cell-division"}`, not a free-form URL to open.
* **The app maps it to a typed route** through the same parser and validation as deep links. An action naming an unknown route or a malformed ID is ignored, exactly like a bad link.
* **The same guards apply**: a student's assistant can't navigate into teacher-only screens, because role redirects run for every navigation.
* **The user confirms**: the suggestion appears as a button; the assistant never navigates on its own in the middle of what the student is doing.
* **Analytics treat it as a source**: navigations are tagged as user, link, notification or assistant, so the team can measure whether suggestions help.

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing a platform-wide link standard, you would verify app ownership through a file served by the domain and fall back to the website. |
| **PhonePe** | If designing payment request links, you would carry only an opaque request ID and fetch payee and amount from the server after sign-in. |
| **Razorpay** | If designing payment links for merchants, you would use https links that work in a browser and open the app when installed. |
| **Paytm** | If designing a super-app with many mini-apps, you would route every deep link through one validated router with consistent auth guards. |
| **Physics Wallah** | If designing shared lecture links, you would open the lecture at a timestamp with a synthetic back stack to the course. |
| **Teachmint** | If designing class notifications, you would deep-link into the live class and make Back return to the course rather than leave the app. |

---

## 20. Architecture Insight

A Staff Engineer treats navigation as **a public API of the app**: every route is an entry point that the outside world can call.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Route identity | Strings — flexible, error-prone | Typed routes — compile-time safety |
| Links | Custom schemes — easy | Verified https — secure, web fallback |
| Guards | Per-screen checks — local | Router-level redirects — consistent |
| Ownership | Imperative pushes everywhere | Back stack as state — testable, restorable |
| Structure | One graph | Feature graphs owned by teams — modular, needs contracts |

How experienced teams apply this:

* **One router for every entry point**: UI taps, links, notifications, widgets, assistant actions.
* **Typed, validated routes**, with unit tests for every link pattern, including malicious ones.
* **Verified links only** for anything sensitive, with monitoring of `assetlinks.json` / AASA availability and verification status.
* **Test Back behaviour** after deep links, logins, completed flows and process death, with navigation tests in CI.
* **Version links**: once a URL has been shared, it must keep working or redirect — links outlive app versions.

Experienced engineers ask:

> "If someone sends this link to a stranger, what can it make the app do?"

---

## 21. Design Decision Lab

**Scenario:** PayFlow wants customers to share payment requests in chat apps. The team must choose the link format.

**Should the team:**

* **Option A** — Use a custom scheme, `payflow://pay?invoice=inv_8F3k2Q9z`, which is simple to set up and doesn't need a website?
* **Option B** — Use verified https links, `https://payflow.example/pay/inv_8F3k2Q9z`, with Android App Links and iOS Universal Links, and a web page fallback?

<!-- diagram: diagrams/13-link-decision.mmd -->
```mermaid
flowchart TB
    Start["share payment requests<br/>as links"] --> A
    Start --> B
    subgraph A["Option A — payflow:// scheme"]
        A1["any app can claim it ·<br/>dead link without app"] --> A2["phishing and<br/>lost payments"]
    end
    subgraph B["Option B — verified https"]
        B1["domain-verified app ·<br/>web fallback"] --> B2["only PayFlow opens it ·<br/>always works"]
    end
    A ~~~ B
    B --> Pick["Choose B"]
```

**Discussion:** Option A is quick but unsafe for payments. Any app can register `payflow://`, so a malicious app could receive payment links and show a convincing fake checkout. If PayFlow isn't installed, the link does nothing; many chat apps don't even make custom schemes tappable. The link also can't be opened on a laptop.

Option B ties links to PayFlow's domain: the OS opens them in the app only after verifying the domain's approval file, so no other app can intercept them. Without the app, the link opens a web page that can show the invoice or offer installation. It costs some setup — hosting the verification files, keeping fingerprints current, and monitoring verification — which is small compared with the risk.

Production teams choose **Option B**.

---

## Further Study

| Resource | Description |
| -------- | ----------- |
| [Interview Questions](./interview.md) | 18 questions with model answers |
| [Homework](./homework.md) | 5 exercises with solutions |
| [Revision Sheet](./revision.md) | One-page concept summary |
| [Cheat Sheet](./cheatsheet.md) | Quick-reference tables |

---

## Chapter Summary

* Navigation is a back stack of entries, each with a route, arguments and saved state; Back pops it.
* Navigation graphs and typed routes describe destinations as data, checked at compile time.
* Custom schemes can be claimed by any app; verified https links (App Links, Universal Links) open only domain-approved apps and fall back to the web.
* Deep links are parsed into typed routes, validated, gated by auth and given a synthetic back stack.
* Tabs keep separate back stacks; completed flows are popped so Back can't reopen them.
* Navigation state is saved as routes and restored after process death; screens reload their own data.
* Treat every link as untrusted input: fetch sensitive details from the server and check access there.

**Next chapters:** [Performance](../performance/README.md) · [Offline-First](../offline-first/README.md) · [Android](../android/README.md)
