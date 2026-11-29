# Notification System — Interview Questions

## Beginner

1. What is a push notification, and how is it different from polling?
2. What are APNs and FCM?
3. What is a device token?
4. What's the difference between a remote and a local notification?
5. Why shouldn't an app ask for notification permission at first launch?

## Intermediate

1. Describe the pipeline from an event to a delivered notification.
2. What's the difference between notification messages and data (silent) messages?
3. What do TTL, priority, and collapse keys do?
4. How do you prevent duplicate notifications?
5. How do you keep the device token table accurate?

## Senior

1. Why is push delivery best-effort, and how do you design around it?
2. How would you send a time-sensitive notification to 2 million users?
3. How do you protect users from notification fatigue?
4. What should never appear in a payment notification, and why?
5. How do you handle a notification tap that must open a deep screen from a cold start?

## Staff Engineer

1. Design a central notification platform used by twenty product teams.
2. How would you measure whether notifications are helping or hurting the product?
3. Design notifications for a school app used by minors and their parents.

---

# Model Interview Answers

## Beginner

### Q1. What is a push notification, and how is it different from polling?

**Answer**

A push notification is a message sent from a server to a device through the operating system's push service, which keeps one persistent, efficient connection for all apps. Polling means the app repeatedly asks the server whether there's anything new. Polling wakes the radio constantly — every 5 minutes is 288 times a day — mostly to learn nothing, draining battery and data. Push only uses resources when there's actually something to deliver.

---

### Q2. What are APNs and FCM?

**Answer**

APNs (Apple Push Notification service) is Apple's service for delivering push notifications to iOS, iPadOS, and macOS devices. FCM (Firebase Cloud Messaging) is Google's service, used for Android and optionally for iOS (forwarding to APNs) and web. An app server sends a message with a device token to APNs or FCM, which delivers it over the device's persistent connection, storing it for a while if the device is offline.

---

### Q3. What is a device token?

**Answer**

A device token is an identifier issued by APNs or FCM for one installation of an app on one device. The app sends it to its backend, which uses it to address notifications. Tokens identify installs, not people — a user may have several — and they change when the app is reinstalled or the provider rotates them, so the app must re-upload tokens on refresh and the backend must delete tokens the provider reports as invalid.

---

### Q4. What's the difference between a remote and a local notification?

**Answer**

A remote (push) notification is sent from a server through APNs or FCM and needs network connectivity to arrive. A local notification is scheduled by the app on the device itself — for example, a study reminder at 7 p.m. — and fires even offline because the OS triggers it. Use local notifications for reminders the device can compute itself, and remote ones for events that happen elsewhere, such as a new grade or a payment result.

---

### Q5. Why shouldn't an app ask for notification permission at first launch?

**Answer**

At first launch the user hasn't seen any value from the app, so many people refuse — and on iOS a refusal is hard to reverse, because the system prompt can't be shown again and the user must change settings manually. Asking in context, right after an action where notifications clearly help ("Remind me before class?"), with a short explanation first, gets far higher acceptance. iOS provisional authorization can deliver quiet notifications without any prompt.

---

## Intermediate

### Q1. Describe the pipeline from an event to a delivered notification.

**Answer**

A service emits an event (class scheduled, payment settled). The notification service determines recipients and applies policy: category preferences, permission state, quiet hours, frequency caps, and deduplication. It renders a localized message from a template with a deep link and delivery options (priority, TTL, collapse key). Large audiences are split into batches on a queue, and sender workers call APNs and FCM within rate limits, processing per-token results — success, retryable error, or invalid token to delete. The notification is also written to the user's in-app inbox, and metrics are recorded for sends, failures, and opens.

---

### Q2. What's the difference between notification messages and data (silent) messages?

**Answer**

A notification message has visible content (title, body) that the operating system displays itself, even if the app isn't running. A data or silent message carries data for the app to process in the background — for example, to trigger a sync — and may show nothing. Operating systems restrict background execution, so silent messages can be delayed, throttled, or dropped, especially for rarely used or force-stopped apps. Anything the user must see should be a visible notification.

---

### Q3. What do TTL, priority, and collapse keys do?

**Answer**

TTL (time to live, `apns-expiration` or FCM `ttl`) tells the provider how long to keep trying if the device is offline; after that the message is dropped — essential for time-sensitive messages like a class reminder. Priority (APNs 10 or 5, FCM high or normal) controls whether delivery is immediate or can be batched for battery efficiency; high priority should be reserved for time-sensitive, user-visible messages. A collapse key (`apns-collapse-id` or FCM collapse key) means newer messages with the same key replace older undelivered ones, so a device that was offline sees only the latest status or score.

---

### Q4. How do you prevent duplicate notifications?

**Answer**

Give each logical notification a deterministic dedupe key — for example `class-482:reminder:user-17` — and record it atomically in a shared store with an expiry before sending (Redis `SET NX EX` or a unique database constraint). If a job is retried or two workers pick up the same event, the second attempt finds the key and skips sending. Collapse keys and replacing notifications by ID on the device add a second safety net for retries that slip through.

---

### Q5. How do you keep the device token table accurate?

**Answer**

Upload the token on every app launch and whenever the push SDK reports a refresh, along with user ID, platform, app version, locale, and time zone. When a user signs out, detach the token from their account. Process provider feedback on every send: delete tokens reported unregistered or invalid. Periodically remove tokens not seen for a long time (for example 60–90 days). Record the device's notification permission state so the system doesn't count disabled devices as reachable. Track active, invalid, and stale token counts as metrics.

---

## Senior

### Q1. Why is push delivery best-effort, and how do you design around it?

**Answer**

APNs and FCM don't guarantee delivery or tell you whether the user saw a notification: devices may be offline beyond the TTL, permissions may be off, apps may be force-stopped, battery savers may defer delivery, and providers may throttle. Design so nothing depends solely on push. Keep authoritative state on the server and have the app fetch it on launch and foreground; maintain an in-app inbox for important notifications; use push as a hint that triggers a fetch; and send critical messages (security alerts, one-time codes) through additional channels such as SMS or email. Measure delivery and open rates per platform, but don't treat a send as proof of receipt.

---

### Q2. How would you send a time-sensitive notification to 2 million users?

**Answer**

Precompute the audience ahead of time, apply preferences and dedupe, and render messages by locale. Start fan-out early enough for the expected throughput — at 10,000 sends per second, 2.6 million tokens take about four and a half minutes — or use provider topics or segments for broadcasts. Shard work across workers on a queue, batch requests (for example 500 tokens per FCM multicast call), use HTTP/2 connection pooling for APNs, and respect provider rate limits with backoff. Set TTLs so stale messages aren't delivered late, and use collapse keys. Warn backend teams about the resulting app-open spike or spread delivery if it isn't truly time-critical. Monitor progress and failures live.

---

### Q3. How do you protect users from notification fatigue?

**Answer**

Route all sends through a central service that enforces per-user frequency caps across teams, quiet hours, and category preferences. Give users fine-grained control (categories, Android channels) so they mute offers rather than disabling everything. Prioritize relevance: personalize, suppress notifications about things the user already saw in the app, and fold low-value updates into digests. Measure the cost side — notification disable rates, channel mutes, and uninstalls after notifications — alongside opens, and A/B test new campaigns against those metrics. Require justification and review for new notification types.

---

### Q4. What should never appear in a payment notification, and why?

**Answer**

Full account or card numbers, balances, one-time passwords or verification codes, and any authentication links that grant access. Notifications appear on lock screens, smartwatches, and in notification history, where anyone near the device can read them, and they pass through third-party push services and sometimes logs. Use generic text ("A payment was made from your account"), show details only after the user unlocks and opens the app, send OTPs through channels designed for them, and keep payload contents out of server logs.

---

### Q5. How do you handle a notification tap that must open a deep screen from a cold start?

**Answer**

Include a validated deep link in the payload. On a cold start, the app reads the launch notification (Android intent extras, iOS `didReceive` response or launch options), waits for essential initialization (authentication, configuration), and then navigates — building a sensible back stack so Back goes to the parent screen rather than exiting (Android `TaskStackBuilder` or Navigation deep links, a constructed `NavigationStack` path on iOS, an initial route stack in Flutter or React Navigation). If the user isn't signed in, complete sign-in first and then continue to the destination. Validate the link and fall back to a safe screen if it's unknown or the content no longer exists.

---

## Staff Engineer

### Q1. Design a central notification platform used by twenty product teams.

**Answer**

Provide one API: teams submit notification requests (category, recipient or segment, template ID, parameters, dedupe key, urgency) rather than calling APNs or FCM directly. The platform owns token management, preferences and channels, quiet hours, global per-user frequency caps with priority ordering, deduplication, localization, rendering, fan-out queues, provider senders, the in-app inbox, and email and SMS fallbacks. Templates and categories are registered with owners and reviewed for tone and privacy. Expose dashboards per category: sends, failures, opens, and disable rates. Provide sandbox and preview tools, rate limits per team, and kill switches per category. Version the API and monitor end-to-end latency for time-sensitive categories against SLOs.

---

### Q2. How would you measure whether notifications are helping or hurting the product?

**Answer**

Measure both benefit and cost. Benefit: open rate, task completion attributable to the notification (class joined, payment checked), and retention lift — measured with randomized holdout groups that don't receive the notification type, because correlation overstates impact. Cost: notification disable rates (OS level and per category), channel mutes, uninstalls within a day of a notification, complaints, and reduced engagement with later notifications. Track these per category, team, and segment, and treat increases in disable rates as a signal to reduce volume even when opens look good. Review the portfolio regularly and retire low-value types.

---

### Q3. Design notifications for a school app used by minors and their parents.

**Answer**

Separate audiences and preferences for students, parents, and teachers. For minors, default to conservative settings: quiet hours at night and during school hours except for class-critical reminders, low frequency caps, no marketing, and compliance with local child-protection regulations. Parents receive a daily digest by default, with immediate alerts only for important events (absence, safety announcements). Teachers' school-wide announcements go through segmented, scheduled fan-out with approval for large audiences. Keep personal details (grades, attendance specifics) off lock screens. Provide an in-app inbox as the record, and audit who sent what to whom. Measure reach, timeliness for class reminders, and opt-out rates per audience.
