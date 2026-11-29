# Notification System

> **Volume 8 – System Design**
>
> *"A notification is a promise to interrupt someone only when it's worth it."*

---

## 1. Introduction

At 09:50, EduVerse should remind 50,000 students that their Physics class starts at 10:00. The reminder has to arrive on time — a reminder at 10:05 is useless. It should arrive once, not twice. It shouldn't wake a student who turned reminders off, and it should open the class screen when tapped.

At the same time, PayFlow sends a different kind of notification: "Your payment of ₹1,250 was successful." That one is transactional and expected — but it mustn't put account details on a lock screen, and the app must show the right payment status even if the notification never arrives.

A **notification system** turns events — a class starting, a payment completing, an assignment due — into messages delivered to the right devices, through platform push services (Apple Push Notification service and Firebase Cloud Messaging), in-app inboxes, email, or SMS. Designing one well means handling device tokens that expire, delivery that isn't guaranteed, audiences in the millions, user preferences, permissions, privacy, and the constant temptation to send too much.

<!-- diagram: diagrams/01-class-reminder.mmd -->
```mermaid
flowchart TB
    E["09:50 · Physics class at 10:00<br/>50,000 enrolled students"] --> N["notification system"]
    N --> G["on time · within a minute"]
    N --> O["once · no duplicates"]
    N --> P["respect opt-outs, quiet hours,<br/>and permissions"]
```

### Learning Objectives

After completing this chapter, you will be able to:

* Explain how APNs and FCM deliver push notifications, and why apps don't poll.
* Design the pipeline from events to delivered notifications: preferences, rendering, fan-out, and providers.
* Manage device tokens across installs, refreshes, and invalidation.
* Use notification vs data messages, priorities, TTLs, collapse keys, and dedupe keys.
* Treat push as best-effort, with in-app inboxes and server state as the source of truth.
* Request permission respectfully, deep link correctly, and keep sensitive data off the lock screen.

---

## 2. Why Do Notification Systems Exist?

### Polling Drains Batteries

Before push, an app that wanted fresh information had to ask the server repeatedly. Polling every 5 minutes wakes the radio 288 times a day, mostly to hear "nothing new" — and a phone with dozens of apps doing that would empty its battery quickly.

### One Connection for Every App

In 2009, Apple introduced the **Apple Push Notification service (APNs)**: the operating system keeps a single, efficient connection to Apple's servers, and app servers send messages through it. Google followed with Cloud to Device Messaging (2010), later Google Cloud Messaging and now **Firebase Cloud Messaging (FCM)**. Apps sleep; the OS wakes them only when there's news.

### Push Became a Product Channel

Notifications drive engagement, so teams are tempted to send more. Users respond by disabling them — sometimes for the whole app. A good notification system protects the channel: relevance, frequency caps, quiet hours, and user control matter as much as throughput.

> **Clarification:** **Remote (push) notifications** come from a server through APNs or FCM. **Local notifications** are scheduled by the app on the device itself (for example a study reminder) and work offline.

---

## 3. Problem Statement

> **How can a system deliver the right message to the right devices at the right time — at scale, at most once, respecting user preferences and privacy — when the delivery channel itself is best-effort?**

### EduVerse

Class reminders, assignment deadlines, new grades, live-class announcements to whole schools, and messages to parents.

### PayFlow

Payment success and failure, debit alerts, refund updates, security alerts, and occasional offers.

### Engineering Challenge

| Application     | Notification | Key requirement |
| --------------- | ------------ | --------------- |
| Messaging App | New message | Seconds of latency, collapse per chat |
| Video Streaming | New episode | Batch fan-out to millions, low priority |
| FinTech App | Payment status | Correctness via app fetch; privacy on lock screen |
| EdTech App | Class starts in 10 min | On time, respect quiet hours for minors |
| AI Assistant | Long task finished | Deep link to the result |

Engineers must decide:

* Which events deserve a notification, and through which channel?
* How are tokens stored, refreshed, and cleaned up?
* How are large audiences fanned out without overloading providers?
* What happens when a notification isn't delivered?

---

## 4. Internal Working

### How Push Works

Each app install registers with APNs (iOS) or FCM (Android, and optionally iOS) and receives a **device token**. The app sends the token to its backend. To notify a user, the backend sends a request with the token and payload to APNs or FCM, which forwards it over the device's persistent connection. If the device is offline, the provider stores the message for a while (up to its **TTL**) and delivers it when the device reconnects.

<!-- diagram: diagrams/02-polling-vs-push.mmd -->
```mermaid
flowchart TB
    subgraph Poll["polling"]
        p1["each app asks every 5 min"] --> p2["radio wakes ~288×/day<br/>mostly 'nothing new'"]
    end
    subgraph Push["push"]
        q1["OS keeps one connection<br/>to APNs / FCM"] --> q2["server sends only<br/>when there's news"]
    end
    Poll ~~~ Push
```

### The Pipeline

<!-- diagram: diagrams/03-architecture.mmd -->
```mermaid
flowchart TB
    Ev["events · class starting,<br/>payment status, assignment due"] --> NS["notification service"]
    NS --> Pr["preferences · quiet hours ·<br/>rate limits · dedupe"]
    Pr --> R["render template<br/>locale · deep link"]
    R --> Q["fan-out queue"]
    Q --> A["APNs sender"]
    Q --> F["FCM sender"]
    Q --> I["in-app inbox"]
```

1. **Events** arrive from other services (class scheduled, payment settled).
2. The **notification service** decides who should be notified.
3. **Policy checks**: category preferences, permissions, quiet hours, frequency caps, deduplication.
4. **Rendering**: choose a template, localize it, add a deep link.
5. **Fan-out**: split large audiences into batches on a queue.
6. **Senders** call APNs and FCM, process per-token results, and retry transient failures.
7. **Inbox**: store the notification in the user's in-app inbox regardless of push delivery.

### Device Tokens

Tokens identify an app install, not a person. A user can have several devices; reinstalling the app produces a new token; tokens can be refreshed at any time. Providers report invalid tokens (APNs `410 Unregistered`, FCM `UNREGISTERED`), which must be deleted, or the system keeps sending into the void.

<!-- diagram: diagrams/04-token-lifecycle.mmd -->
```mermaid
flowchart TB
    I["app install / launch"] --> T["get push token"]
    T --> R["register token with backend<br/>user · platform · app version"]
    R --> C["token refreshed → re-register"]
    R --> X["provider says Unregistered / 410"]
    X --> D["delete token"]
```

### Message Types and Delivery Options

<!-- diagram: diagrams/05-message-types.mmd -->
```mermaid
flowchart TB
    M["push message"] --> N["notification message<br/>title + body shown by the OS"]
    M --> D["data / silent message<br/>app code runs, may show nothing"]
    D --> L["OS limits background wakeups<br/>not guaranteed to run"]
```

| Option | APNs | FCM | Use |
| ------ | ---- | --- | --- |
| Visible notification | `alert` in `aps` | `notification` block | Shown by the OS |
| Background / data | `content-available: 1` | `data` block | App processes it; may show nothing |
| Priority | `apns-priority` 10 (immediate) / 5 | `high` / `normal` | High only for time-sensitive, user-visible messages |
| Expiry | `apns-expiration` | `ttl` | Drop if not delivered in time (a 10:00 reminder is useless at 11:00) |
| Replace older | `apns-collapse-id` | collapse key | Show only the latest score or status |

Operating systems limit background (data) messages to protect battery: they may be delayed or dropped, especially for apps the user rarely opens. Anything that must be shown should be a visible notification.

### Delivery Is Best-Effort

Neither APNs nor FCM guarantees delivery or reports reliably whether the user saw a notification. The device may be off past the TTL, permission may be denied, the app may be force-stopped, or a battery saver may defer it. So:

* Server state remains the truth (payment status lives in the payments service).
* An **in-app inbox** lists important notifications, so users see them when they open the app.
* Critical messages (security alerts, one-time codes) use additional channels such as SMS or email.

<!-- diagram: diagrams/09-best-effort.mmd -->
```mermaid
flowchart TB
    S["server sends push"] --> P["APNs / FCM"]
    P -->|"device offline past TTL,<br/>permission off, app killed"| Lost["never shown"]
    P --> Shown["shown"]
    S --> Inbox["in-app inbox record"]
    Inbox --> Open["user opens app → sees it anyway"]
```

---

## 5. Notification Representation

### Notification Record

| Field | Example | Purpose |
| ----- | ------- | ------- |
| `id` | UUID | Inbox entry and tracking |
| `user_id` | `u-17` | Recipient |
| `category` | `class_reminder` | Preferences, channels, analytics |
| `dedupe_key` | `class-482:reminder:u-17` | Send at most once |
| `collapse_key` | `class-482` | Replace older undelivered versions |
| `template` + `params` | `class_starting`, `{subject: "Physics", minutes: 10}` | Localized rendering |
| `deep_link` | `eduverse://classes/482` | Where a tap goes |
| `priority`, `ttl` | high, 15 minutes | Delivery options |
| `scheduled_at` | 09:50 local time | Scheduling |
| `status` | queued / sent / failed / read | Tracking |

### Device Token Record

| Field | Purpose |
| ----- | ------- |
| `token` | Provider token (sensitive — treat as a credential) |
| `user_id`, `platform`, `app_version` | Targeting and payload format |
| `locale`, `time_zone` | Rendering and quiet hours |
| `last_seen` | Clean up stale tokens |
| `push_enabled` | Last known OS permission state |

<!-- diagram: diagrams/08-dedupe-collapse.mmd -->
```mermaid
flowchart TB
    D["dedupe key<br/>class-482-reminder-user-17"] --> S["server sends at most once"]
    C["collapse key · 'live-score'"] --> R["device shows only the latest<br/>of several queued updates"]
```

---

## 6. Step-by-Step Execution

The class reminder for 50,000 students:

<!-- diagram: diagrams/06-fan-out.mmd -->
```mermaid
flowchart TB
    A["audience · 50,000 tokens"] --> B["split into 100 batches of 500"]
    B --> Q["queue"]
    Q --> W1["worker"]
    Q --> W2["worker"]
    Q --> W3["worker"]
    W3 --> Res["per-token results:<br/>sent · invalid · retry"]
```

**Step 1 (09:45):** A scheduler fires the "class starting" job for class 482 a little before 09:50, leaving time to fan out.

**Step 2:** The notification service loads the 50,000 enrolled students and their devices — about 70,000 tokens, since some students use two devices.

**Step 3 — policy:** It drops students who disabled class reminders and devices without notification permission, and checks the dedupe key per user so a re-run of the job can't send twice. About 40,000 users remain.

**Step 4 — render:** It renders "Physics starts in 10 minutes" in each student's language, with deep link `eduverse://classes/482`, TTL 15 minutes (no point delivering after the class starts), and collapse key `class-482`.

**Step 5 — fan-out:** Tokens are split into batches of 500 — the per-call maximum of FCM's multicast API — and queued. Workers send batches in parallel, within provider rate limits.

**Step 6 — results:** For each token, the provider returns success, a transient error (retry with backoff), or "unregistered" (delete the token).

**Step 7 — inbox and metrics:** Each user gets an inbox entry. The system records sent counts, failures, and later opens, per platform and app version.

**Step 8 (09:50):** Phones show the reminder; tapping it opens class 482 directly.

---

## 7. Fan-Out and Throughput

Large audiences turn into large send volumes:

| Audience | Tokens (≈1.3 per user) | At 10,000 sends/s |
| -------- | ---------------------: | ----------------: |
| One class (50,000 users) | 65,000 | ~7 s |
| A school district (500,000) | 650,000 | ~65 s |
| Whole app (5 million) | 6.5 million | ~11 min |

Design implications:

* **Start early** for time-sensitive messages, or the last recipients get them late.
* **Spread non-urgent broadcasts** over time — they also create app-open spikes on your servers ([Scalability §12](../scalability/README.md#12-android-example)).
* **Respect provider quotas** and back off on throttling errors.
* **Prefer topic or segment sends** for broadcasts where the provider supports them, instead of per-token requests.

---

## 8. Preferences, Permissions, and Storage

### User Control

<!-- diagram: diagrams/07-policy-pipeline.mmd -->
```mermaid
flowchart TB
    N["candidate notification"] --> O{"user opted in<br/>to this category?"}
    O -->|"no"| Drop["drop"]
    O -->|"yes"| Q{"quiet hours?"}
    Q -->|"yes · not urgent"| Delay["delay until morning"]
    Q -->|"no"| C{"over daily cap?"}
    C -->|"yes"| Digest["fold into digest"]
    C -->|"no"| Send["send"]
```

* **Categories** let users keep payment alerts while muting offers. On Android, categories map to **notification channels**, which users control in system settings.
* **Quiet hours** delay non-urgent notifications, especially for minors.
* **Frequency caps** fold excess low-priority messages into a digest.

### Permission

Android 13+ and iOS require the user to grant notification permission. Asking at first launch, before the user sees any value, gets many permanent refusals. Ask in context — when the student enrolls in a class — after explaining the benefit. iOS **provisional authorization** delivers quietly to the Notification Center without a prompt, letting users decide later.

<!-- diagram: diagrams/10-permission.mmd -->
```mermaid
flowchart TB
    L["first launch"] --> X["don't ask yet"]
    X --> V["user enrolls in a class"]
    V --> E["explain: 'Get a reminder before class?'"]
    E -->|"yes"| Sys["system permission prompt"]
    E -->|"not now"| Later["ask again later in context"]
```

### Storage

Token tables grow with installs: clean up tokens reported invalid or unseen for months. Inbox entries need retention limits (for example 90 days). Tokens are credentials for messaging a device — protect them like personal data.

---

## 9. Advantages and Risks

**Advantages:**

* Timely, battery-efficient delivery without polling.
* Re-engages users at useful moments (class start, payment result).
* Background data messages can trigger syncs.

**Risks:**

* **Notification fatigue** — users disable notifications or uninstall.
* **Stale tokens** — wasted sends and misleading metrics.
* **Duplicates** — retries without dedupe keys.
* **Late delivery** — fan-out started too late; missing TTLs.
* **Trusting push as truth** — wrong status when a push is lost.
* **Privacy leaks** — sensitive data on lock screens or in logs.
* **Self-inflicted spikes** — broadcasts that send millions to the app at once.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

```kotlin
import java.time.LocalTime

enum class Decision { SEND, DELAY_UNTIL_MORNING, ADD_TO_DIGEST, DROP }

data class Candidate(val userId: String, val category: String, val dedupeKey: String, val urgent: Boolean)

data class UserPrefs(
    val mutedCategories: Set<String>,
    val quietStart: LocalTime = LocalTime.of(22, 0),
    val quietEnd: LocalTime = LocalTime.of(7, 0),
    val dailyCap: Int = 5,
)

class NotificationPolicy(private val sentKeys: MutableSet<String> = mutableSetOf()) {
    private val sentToday = mutableMapOf<String, Int>()

    fun decide(c: Candidate, prefs: UserPrefs, localTime: LocalTime): Decision {
        if (c.category in prefs.mutedCategories) return Decision.DROP
        if (!sentKeys.add(c.dedupeKey)) return Decision.DROP                       // already sent
        val quiet = localTime >= prefs.quietStart || localTime < prefs.quietEnd     // window spans midnight
        if (quiet && !c.urgent) return Decision.DELAY_UNTIL_MORNING
        val count = sentToday.merge(c.userId, 1, Int::plus)!!
        return if (count > prefs.dailyCap && !c.urgent) Decision.ADD_TO_DIGEST else Decision.SEND
    }
}

fun main() {
    val policy = NotificationPolicy()
    val prefs = UserPrefs(mutedCategories = setOf("offers"))
    val reminder = Candidate("u17", "class_reminder", "class-482:u17", urgent = false)

    println(policy.decide(reminder, prefs, LocalTime.of(9, 50)))     // SEND
    println(policy.decide(reminder, prefs, LocalTime.of(9, 51)))     // DROP (duplicate)
    println(policy.decide(Candidate("u17", "offers", "o-1", false), prefs, LocalTime.NOON))   // DROP (muted)
    println(policy.decide(Candidate("u17", "grades", "g-9", false), prefs, LocalTime.of(23, 30)))   // DELAY_UNTIL_MORNING
    println(policy.decide(Candidate("u17", "security", "s-1", true), prefs, LocalTime.of(23, 30)))  // SEND
}
```

What happens internally:

* The dedupe set records keys at the moment of decision, so a retried job can't send the same reminder twice. In production it's a shared store with expiry (for example Redis `SET NX EX`).
* Quiet hours handle windows that cross midnight; urgent categories (security alerts) bypass them.
* Excess low-priority messages go to a digest instead of interrupting again.

---

## 11. Dart Example

```dart
/// Maps a notification payload to an in-app route, validating the input.
sealed class Destination {}
class ClassScreen extends Destination { ClassScreen(this.id); final int id; }
class AssignmentScreen extends Destination { AssignmentScreen(this.id); final int id; }
class Inbox extends Destination {}

Destination routeFor(Map<String, Object?> data) {
  final link = Uri.tryParse(data['deep_link'] as String? ?? '');
  if (link == null || link.scheme != 'eduverse') return Inbox();       // unknown → safe default
  final segments = link.pathSegments;
  final id = segments.isNotEmpty ? int.tryParse(segments.last) : null;
  return switch ((link.host, id)) {
    ('classes', final int id) => ClassScreen(id),
    ('assignments', final int id) => AssignmentScreen(id),
    _ => Inbox(),
  };
}

void main() {
  for (final payload in [
    {'deep_link': 'eduverse://classes/482'},
    {'deep_link': 'eduverse://assignments/913'},
    {'deep_link': 'https://evil.example/phish'},
    <String, Object?>{},
  ]) {
    final d = routeFor(payload);
    print(switch (d) {
      ClassScreen(:final id) => 'class $id',
      AssignmentScreen(:final id) => 'assignment $id',
      Inbox() => 'inbox',
    });
  }
  // class 482, assignment 913, inbox, inbox
}
```

* Payloads come from outside the app, so they're validated: unknown schemes, hosts, or malformed IDs fall back to the inbox instead of crashing or opening arbitrary URLs.
* A sealed class makes the navigation `switch` exhaustive — adding a destination forces every handler to be updated.

---

## 12. Android Example

```kotlin
import android.app.NotificationChannel
import android.app.NotificationManager
import android.content.Context
import androidx.core.app.NotificationCompat
import androidx.core.app.NotificationManagerCompat
import com.google.firebase.messaging.FirebaseMessagingService
import com.google.firebase.messaging.RemoteMessage

class EduVerseMessagingService : FirebaseMessagingService() {

    override fun onNewToken(token: String) {
        // Upload with user ID, platform, app version, locale, time zone. Replaces the old token.
        TokenRepository.register(token)
    }

    override fun onMessageReceived(message: RemoteMessage) {
        // Data messages arrive here; treat them as hints and fetch authoritative state.
        val link = message.data["deep_link"] ?: return
        if (!NotificationManagerCompat.from(this).areNotificationsEnabled()) return
        val notification = NotificationCompat.Builder(this, CHANNEL_CLASSES)
            .setSmallIcon(android.R.drawable.ic_dialog_info)
            .setContentTitle(message.data["title"])
            .setContentText(message.data["body"])
            .setAutoCancel(true)
            .setContentIntent(DeepLinks.pendingIntent(this, link))
            .build()
        NotificationManagerCompat.from(this).notify(link.hashCode(), notification)   // same link → replaces
    }

    companion object {
        const val CHANNEL_CLASSES = "class_reminders"

        fun createChannels(context: Context) {
            val channel = NotificationChannel(CHANNEL_CLASSES, "Class reminders", NotificationManager.IMPORTANCE_HIGH)
            context.getSystemService(NotificationManager::class.java).createNotificationChannel(channel)
        }
    }
}
// TokenRepository and DeepLinks are app classes (not shown).
```

* Channels (Android 8+) map to notification categories; users can mute "Offers" while keeping "Class reminders".
* On Android 13+, the app must request the `POST_NOTIFICATIONS` runtime permission — in context, after explaining the benefit.
* `onNewToken` fires on install and whenever FCM rotates the token; uploading it every time keeps the backend current.

---

## 13. Flutter Example

```dart
import 'dart:async';
import 'package:flutter/material.dart';

/// Routes notification taps (from whichever push plugin the app uses) to screens.
class NotificationTapRouter {
  NotificationTapRouter(this.navigatorKey, Stream<String> taps) {
    _sub = taps.listen(_open);
  }

  final GlobalKey<NavigatorState> navigatorKey;
  late final StreamSubscription<String> _sub;

  void _open(String deepLink) {
    final uri = Uri.tryParse(deepLink);
    final nav = navigatorKey.currentState;
    if (uri == null || nav == null || uri.scheme != 'eduverse') return;
    switch (uri.host) {
      case 'classes':
        nav.pushNamed('/class', arguments: uri.pathSegments.last);
      case 'assignments':
        nav.pushNamed('/assignment', arguments: uri.pathSegments.last);
      default:
        nav.pushNamed('/inbox');
    }
  }

  void dispose() => _sub.cancel();
}
```

* Push plugins (such as `firebase_messaging` or a local-notifications plugin) expose taps as callbacks or streams; this router keeps navigation logic in one testable place.
* A `GlobalKey<NavigatorState>` lets the router navigate without a `BuildContext`, including right after a cold start once the app's first frame is built.

<!-- diagram: diagrams/11-deep-link.mmd -->
```mermaid
flowchart TB
    T["user taps<br/>'Assignment due tomorrow'"] --> P["payload: eduverse://assignments/913"]
    P --> A{"app running?"}
    A -->|"yes"| N["navigate to assignment 913"]
    A -->|"no · cold start"| S["start app → restore back stack<br/>home → course → assignment 913"]
```
* The subscription is cancelled in `dispose` to avoid leaks.

---

## 14. iOS Example

```swift
import UIKit
import UserNotifications

final class NotificationSetup: NSObject, UNUserNotificationCenterDelegate {
    /// Provisional authorization: delivered quietly to Notification Center, no prompt.
    func start() {
        let center = UNUserNotificationCenter.current()
        center.delegate = self
        let join = UNNotificationAction(identifier: "JOIN", title: "Join class", options: [.foreground])
        center.setNotificationCategories([
            UNNotificationCategory(identifier: "CLASS_REMINDER", actions: [join], intentIdentifiers: []),
        ])
        center.requestAuthorization(options: [.alert, .sound, .badge, .provisional]) { granted, _ in
            guard granted else { return }
            DispatchQueue.main.async { UIApplication.shared.registerForRemoteNotifications() }
        }
    }

    // Show banners even while the app is in the foreground.
    func userNotificationCenter(_ center: UNUserNotificationCenter, willPresent notification: UNNotification,
                                withCompletionHandler completion: @escaping (UNNotificationPresentationOptions) -> Void) {
        completion([.banner, .list])
    }

    // Handle taps and action buttons.
    func userNotificationCenter(_ center: UNUserNotificationCenter, didReceive response: UNNotificationResponse,
                                withCompletionHandler completion: @escaping () -> Void) {
        if let link = response.notification.request.content.userInfo["deep_link"] as? String {
            print("open \(link), action \(response.actionIdentifier)")   // route via the app's navigator
        }
        completion()
    }
}
```

* The device token arrives in `application(_:didRegisterForRemoteNotificationsWithDeviceToken:)` and is uploaded to the backend.
* Categories with actions let students join a class straight from the notification.
* Provisional authorization avoids an early, refusal-prone prompt; the app can ask for full permission later in context.

---

## 15. React Native Example

```ts
import { useEffect } from 'react';

/** Abstraction over the push library in use (e.g. a Firebase messaging module). */
export interface PushProvider {
  requestPermission(): Promise<boolean>;
  getToken(): Promise<string | null>;
  onTokenRefresh(cb: (token: string) => void): () => void;   // returns an unsubscribe function
}

export function usePushRegistration(
  push: PushProvider,
  register: (token: string) => Promise<void>,
  enabled: boolean,                      // true only after the user opted in, in context
) {
  useEffect(() => {
    if (!enabled) return;
    let cancelled = false;

    (async () => {
      const granted = await push.requestPermission();
      if (!granted || cancelled) return;
      const token = await push.getToken();
      if (token && !cancelled) await register(token);
    })().catch(() => { /* retry on next launch */ });

    const unsubscribe = push.onTokenRefresh((t) => { void register(t); });
    return () => { cancelled = true; unsubscribe(); };   // cleanup on unmount or when disabled
  }, [push, register, enabled]);
}
```

* Permission is requested only when `enabled` becomes true — after the user chose reminders in the UI.
* Token refreshes are re-registered, and the listener is removed in the effect's cleanup.
* Wrapping the push library behind an interface keeps components testable and makes switching providers cheap.

---

## 16. FinTech Example

### Push as a Hint, Not the Truth

When a payment settles, PayFlow sends a push that says "Your payment status changed". The app — on receipt or on tap — fetches the authoritative status from the payments service. If the push is lost, the app still shows the correct status on its next fetch, via the in-app activity list ([Design Decision Lab](#21-design-decision-lab)).

### Privacy and Security

<!-- diagram: diagrams/12-lock-screen.mmd -->
```mermaid
flowchart TB
    Bad["'₹12,400 debited from A/c 4521<br/>OTP 482913'"] --> R["visible to anyone<br/>holding the phone"]
    Good["'A payment was made from your account.<br/>Open PayFlow for details.'"] --> S["details fetched after unlock"]
```

* No full account numbers, balances, or one-time codes in notification text — they appear on lock screens.
* Security-critical messages (new device sign-in, password change) also go by SMS or email, because push is best-effort.
* Payload contents and tokens are kept out of logs.

---

## 17. EdTech Example

| EduVerse notification | Design |
| --------------------- | ------ |
| Class starts in 10 min | High priority, TTL 15 min, collapse per class, deep link |
| Assignment due tomorrow | Normal priority, sent in the student's afternoon |
| New grade posted | Respect quiet hours; deep link to the grade |
| School-wide announcement | Segmented fan-out spread over minutes |
| Study reminder | Local notification scheduled on device, works offline |
| Parents | Separate preferences and a daily digest |

---

## 18. AI Example

* **Send-time optimization.** Models can predict when each student usually studies and schedule non-urgent nudges then, within quiet-hour rules.
* **Digest summarization.** Many low-priority updates (forum replies, new materials) can be summarized into one daily notification.
* **Generated content needs guardrails.** AI-written notification text must be checked against templates, length limits, and tone rules — a wrong or alarming notification reaches thousands of people at once.
* **Long-running AI tasks.** When an AI tutor finishes a study plan in the background, a push with a deep link brings the student back to the result.

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Google** | If designing a calendar, you would schedule local reminders on device so they fire even offline. |
| **Stripe** | If designing a merchant app, you would push "payout status changed" and have the app fetch the authoritative status. |
| **Razorpay** | If designing payment alerts, you would keep account details out of notification text. |
| **PhonePe** | If designing transaction notifications, you would collapse rapid status updates for the same payment into one. |
| **Paytm** | If designing offer notifications, you would cap frequency and let users mute the category without losing payment alerts. |
| **Physics Wallah** | If designing live-class reminders, you would start fan-out early enough that every student gets it before class. |
| **Teachmint** | If designing school announcements, you would respect quiet hours for students and send parents a digest. |

---

## 20. Architecture Insight

A Staff Engineer treats notifications as a **shared, scarce channel**: every send spends some of the user's trust.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Volume | Send more — short-term engagement | Send less — long-term trust |
| Payload | Rich data in push — fewer requests | Hint only — correct, private |
| Priority | High for everything — fast | High only when time-sensitive — battery-friendly |
| Ownership | Every team sends directly | Central service with policy and caps |
| Delivery | Push only | Push + inbox + SMS/email for critical |

How experienced teams apply this:

* **Centralize sending** in one service that enforces preferences, caps, quiet hours, and dedupe.
* **Treat push as best-effort**; keep truth on the server and in the inbox.
* **Clean up tokens** from provider feedback.
* **Ask permission in context** and give users category-level control.
* **Measure opt-out and disable rates** alongside open rates.

Experienced engineers ask:

> "Would the user thank us for this interruption?"

---

## 21. Design Decision Lab

**Scenario:** PayFlow wants users to see their payment's final status (success, failed, or refunded) as soon as it changes. The team is designing how push fits in.

**Should the team:**

* **Option A** — Put the final status in the push payload and have the app display and store it as the payment's state?
* **Option B** — Send a push that says the status changed; the app fetches the authoritative status from the server, and the in-app activity list and periodic refresh cover lost pushes?

<!-- diagram: diagrams/13-status-decision.mmd -->
```mermaid
flowchart TB
    Start["payment status changes<br/>user must see the right result"] --> A
    Start --> B
    subgraph A["Option A — push carries final status"]
        A1["app shows payload as truth"] --> A2["lost or late pushes<br/>leave wrong state"]
    end
    subgraph B["Option B — push is a hint"]
        B1["push says 'status changed'<br/>app fetches from server"] --> B2["inbox + polling fallback<br/>always correct"]
    end
    A ~~~ B
    B --> Pick["Choose B"]
```

**Discussion:** Option A looks efficient, but push is best-effort and unordered. A lost "success" push leaves the app showing "pending"; two pushes arriving out of order ("failed" after "succeeded" for a retried payment) can show the wrong final state; and the status sits in plain text on the lock screen. The app has no way to know it's wrong.

Option B uses push only to say "something changed — look". The app fetches the current status from the payments service, which is always correct, and the activity list shows it even if no push ever arrives. The notification text stays generic, so nothing sensitive appears on the lock screen. It costs one extra request per notification, which is trivial.

Production systems choose **Option B**.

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

* Push notifications use one OS-managed connection to APNs or FCM, avoiding battery-draining polling.
* The pipeline runs events through preferences, quiet hours, caps, dedupe, rendering, fan-out, and provider senders.
* Device tokens belong to installs, change over time, and must be removed when providers report them invalid.
* Use visible notifications for anything that must be seen; data messages are limited by the OS.
* TTLs, priorities, collapse keys, and dedupe keys control timeliness and duplicates.
* Delivery is best-effort: server state and an in-app inbox are the source of truth.
* Ask permission in context, deep link precisely, and keep sensitive data off the lock screen.

**Next chapters:** [Offline Sync](../offline-sync/README.md) · [Analytics](../analytics/README.md) · [Payment System](../payment-system/README.md)
