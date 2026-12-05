# UPI

> **Volume 5 – FinTech**
>
> *"UPI made a bank transfer feel like sending a message — which means it must be as reliable as one, and far more careful."*

---

## 1. Introduction

A student in a small town wants to buy EduVerse's ₹1,250 exam course. She doesn't have a credit card. Her debit card has never been used online. But she pays the local tea stall every day by scanning a QR code and typing a four- or six-digit PIN.

That's **UPI** — the Unified Payments Interface. It moves money directly from one bank account to another, in real time, using an address such as `eduverse@payflowbank` instead of an account number. In India it has become the most common way to pay for almost anything, from tea to tuition.

For EduVerse, UPI is the default checkout. For PayFlow, it's the highest-volume method — and one with its own failure modes: the payment happens inside a *different* app, the result comes back through a different path from the request, and occasionally the student's account is debited but the confirmation doesn't arrive.

Volume 8's [Payment System](../../08-system-design/payment-system/README.md#4-internal-working) chapter sketched a UPI intent payment end to end. This chapter goes deeper: who the parties are, how UPI IDs and PINs work, the intent, collect and QR flows, pending and deemed transactions, mandates, and how Android, iOS, Flutter and React Native apps should launch UPI apps and learn the result.

<!-- diagram: diagrams/01-upi-parties.mmd -->
```mermaid
flowchart TB
    PA["payer's UPI app<br/>payer PSP"] --> SW["NPCI UPI switch"]
    SW --> RB["remitter bank<br/>payer's account · debit"]
    SW --> BB["beneficiary bank<br/>payee's account · credit"]
    SW --> PP["payee PSP<br/>merchant's gateway / bank"]
    PP --> M["merchant · EduVerse"]
```

### Learning Objectives

After completing this chapter, you will be able to:

* Name the parties in a UPI payment and what each one does.
* Explain UPI IDs, device binding and how the UPI PIN is protected.
* Trace push (pay), collect, intent and QR flows.
* Explain pending and deemed transactions, and how they're resolved without double debits.
* Describe UPI AutoPay mandates for recurring payments.
* Launch UPI apps correctly on Android and iOS, and confirm results only from the server.
* Choose between intent, QR and collect flows for a mobile checkout.

---

## 2. Why Was UPI Invented?

### The Problem with Bank Transfers

Before UPI, sending money between Indian bank accounts usually meant knowing the recipient's account number and branch code (IFSC), adding them as a beneficiary, sometimes waiting for activation, then transferring. That's fine for paying rent once a month. It's useless for paying a vegetable seller.

Cards needed card terminals that most small merchants didn't have. Mobile wallets were simple to use but kept money in separate closed balances.

### What UPI Changed

The **National Payments Corporation of India (NPCI)**, an organization set up to operate retail payment systems in India, launched UPI in 2016. It built on earlier real-time infrastructure such as IMPS (Immediate Payment Service) and added:

| Before | With UPI |
| ------ | -------- |
| Account number + IFSC | A **UPI ID** (virtual payment address) like `name@handle` |
| Separate beneficiary setup | Pay anyone with a UPI ID or QR code |
| One app per bank | Any UPI app works with any participating bank account |
| Card terminals for merchants | A printed QR code |
| Passwords and OTPs per bank | One **UPI PIN** per linked account, verified by the account's bank |

### An Open, Interoperable Layer

UPI is a set of rules and APIs, not a single app. Banks and approved third-party apps all connect to NPCI's central **switch**. A customer of any participating bank, using any UPI app, can pay any merchant whose PSP is on UPI. That interoperability is why it scaled.

> **Note:** UPI's rules — transaction limits, which flows are allowed, fees, dispute timelines — are set by NPCI and the Reserve Bank of India, and they change over time. This chapter describes the architecture and flows; always check current NPCI circulars for limits and rules.

---

## 3. Problem Statement

> **How can a payment that's authorized in one app, debited at one bank, credited at another and confirmed through a central switch be reflected correctly in a merchant's app — when any of those messages can be late, lost or forged?**

### EduVerse

Most EduVerse students pay with UPI. Many use low-end Android phones on patchy networks, and they switch between EduVerse and their UPI app mid-payment. Parents pay school fees by scanning a QR code from a printed invoice. Subscriptions should renew automatically.

### PayFlow

PayFlow acts as the merchant's payee PSP for UPI, through partner banks. It creates UPI payment requests, receives callbacks from NPCI via its partner bank, runs status checks on pending payments, reconciles settlement files and resolves disputes.

### Engineering Challenge

| Application | UPI need | Hardest part |
| ----------- | -------- | ------------ |
| Messaging App | Pay a contact in chat | Correct payee, instant status |
| Video Streaming | Monthly plan | AutoPay mandates and pre-debit notices |
| FinTech App | Merchant checkout | Pending and deemed transactions |
| EdTech App | Course and fee payments | App switching on low-end phones |
| AI Assistant | "Pay my tuition" | The PIN is always entered by the human |

Engineers must decide:

* Which flow — intent, QR or collect — fits each screen?
* How does the merchant app learn the result, and which result does it trust?
* What does the app show while a payment is pending?
* How are recurring payments authorized?

---

## 4. Internal Working

### The Parties

| Party | Role |
| ----- | ---- |
| **Payer PSP** | The payment service provider behind the customer's UPI app (a bank, or a third-party app working with sponsor banks) |
| **Remitter bank** | The payer's bank: verifies the UPI PIN and debits the account |
| **NPCI UPI switch** | Routes every request, enforces rules, keeps the central record |
| **Beneficiary bank** | The payee's bank: credits the account |
| **Payee PSP** | The merchant's side — for EduVerse, PayFlow through its partner bank |

> **Clarification:** A **third-party application provider (TPAP)** is a UPI app that isn't a bank. It connects to UPI through one or more sponsor banks that act as its PSPs. To the customer, it's just "my UPI app".

### UPI IDs

A **UPI ID** (also called a **VPA**, virtual payment address) looks like `eduverse@payflowbank`. The part after `@` is a **handle** that tells NPCI which PSP manages the address. That PSP maps the ID to a real bank account.

<!-- diagram: diagrams/02-vpa-resolution.mmd -->
```mermaid
flowchart TB
    V["UPI ID · eduverse@payflowbank"] --> H["handle @payflowbank<br/>tells NPCI which PSP"]
    H --> PSP["payee PSP looks up<br/>its own directory"]
    PSP --> ACC["linked bank account<br/>never shown to the payer"]
```

The payer never sees the payee's account number. Before paying, UPI apps can **validate** an ID and show the registered name, which helps customers catch typos and impersonation.

### Onboarding and Device Binding

<!-- diagram: diagrams/03-onboarding.mmd -->
```mermaid
flowchart TB
    I["install UPI app"] --> SMS["app sends an SMS from the<br/>registered mobile number"]
    SMS --> BIND["PSP confirms number ↔ device<br/>device binding"]
    BIND --> DISC["discover accounts linked<br/>to that mobile number"]
    DISC --> PIN["set UPI PIN with debit card<br/>details or other bank-supported method"]
    PIN --> READY["ready to pay"]
```

**Device binding** ties the UPI profile to one phone and the SIM holding the mobile number registered with the bank. An attacker who learns a customer's UPI PIN still can't pay from their own phone without the customer's SIM and device. This is the first factor ("something you have"); the PIN is the second ("something you know").

### The UPI PIN

<!-- diagram: diagrams/04-pin-common-library.mmd -->
```mermaid
flowchart TB
    APP["UPI app UI"] --> CL["NPCI common library<br/>secure PIN screen"]
    CL --> ENC["PIN encrypted for the<br/>remitter bank"]
    ENC --> SW["passes through PSP<br/>and NPCI unreadable"]
    SW --> RB["remitter bank decrypts<br/>and verifies"]
```

The PIN isn't typed into the UPI app's own text field. It's captured by a **common library** supplied by NPCI and embedded in every UPI app, which encrypts it so that only the remitter bank can read it. The UPI app, its PSP and the switch pass it along without ever seeing the PIN.

This matters for merchant apps: **a merchant app never asks for a UPI PIN.** Any screen in a merchant app that asks for one is a phishing screen.

### A Push Payment

A **push** (or **pay**) payment is initiated by the payer.

<!-- diagram: diagrams/05-pay-flow.mmd -->
```mermaid
flowchart TB
    S1["1 · payer confirms amount<br/>and enters UPI PIN"] --> S2["2 · payer PSP → NPCI<br/>pay request"]
    S2 --> S3["3 · NPCI → remitter bank<br/>verify PIN · debit"]
    S3 --> S4["4 · NPCI → beneficiary bank<br/>credit"]
    S4 --> S5["5 · NPCI → both PSPs<br/>final status · RRN"]
    S5 --> S6["6 · payee PSP → merchant<br/>callback / webhook"]
```

Every UPI transaction carries a reference number — commonly shown to customers as the **UPI reference number** or **UTR** — which both sides use for support and reconciliation.

> **Simplified model:** The diagram shows the logical order. Real messages include more steps (address validation, acknowledgements, response messages back through each hop), and the merchant learns the outcome from its own PSP, not from the customer's UPI app.

### The Intent Flow

For mobile checkout, the most common flow is **intent**: the merchant app asks the operating system to open a UPI app with a pre-filled payment request.

<!-- diagram: diagrams/06-intent-flow.mmd -->
```mermaid
flowchart TB
    A["EduVerse app"] -->|"order id"| B["EduVerse backend<br/>creates order at PayFlow"]
    B --> C["upi://pay?pa=…&am=1250.00&tr=…"]
    C --> D["Android opens chosen UPI app<br/>customer enters PIN"]
    D --> E["UPI app returns<br/>result string = hint only"]
    E --> F["EduVerse app polls its backend<br/>backend trusts PayFlow callback"]
```

The request is a URI defined by NPCI's deep-linking specification:

| Parameter | Meaning | Example |
| --------- | ------- | ------- |
| `pa` | Payee address (UPI ID) | `eduverse@payflowbank` |
| `pn` | Payee name | `EduVerse` |
| `am` | Amount in rupees, two decimals | `1250.00` |
| `cu` | Currency | `INR` |
| `tr` | Transaction reference (the merchant's order or attempt ID) | `att_8812` |
| `tn` | Note shown to the payer | `Course 42` |
| `mc` | Merchant category code | four digits |

The backend builds this URI, because it contains the amount and the reference the backend will later match. On Android, the UPI app returns a result string to the merchant app when it finishes. That string is useful for showing something quickly — but it comes from another app on a device the merchant doesn't control, so it's a **hint, not proof**.

### The Collect Flow

In **collect**, the payee asks for money and the payer approves.

<!-- diagram: diagrams/07-collect-flow.mmd -->
```mermaid
flowchart TB
    U["customer types UPI ID<br/>in merchant checkout"] --> R["payee PSP sends<br/>collect request via NPCI"]
    R --> N["notification in the<br/>customer's UPI app"]
    N --> AP{"customer approves<br/>with PIN?"}
    AP -->|"yes"| DB["debit + credit"]
    AP -->|"ignores"| EX["request expires"]
```

Collect works without an app switch, which is handy on desktop. But customers must type their UPI ID correctly and notice the notification, and fraudsters have abused collect requests by sending requests that look like "receive money" prompts.

> **Note:** NPCI has progressively restricted collect requests — especially person-to-person collect — to reduce this kind of fraud. Merchants should treat intent and QR as primary flows and check current NPCI rules before relying on collect.

### QR Codes

A UPI QR code simply encodes a `upi://pay` URI.

<!-- diagram: diagrams/08-qr.mmd -->
```mermaid
flowchart TB
    Q["UPI QR code<br/>encodes a upi://pay URI"] --> ST["static QR<br/>payee only · customer types amount"]
    Q --> DY["dynamic QR<br/>amount + order ref per transaction"]
    ST --> R1["reconcile by amount + time:<br/>error-prone"]
    DY --> R2["reconcile by tr reference:<br/>exact"]
```

* A **static QR** (a sticker at a shop) has only the payee. The customer types the amount, so the merchant must match payments by amount and time.
* A **dynamic QR** is generated per order, with the amount and `tr` reference. EduVerse shows one on its web checkout so a parent can pay from their phone; PayFlow matches the result to the order exactly.

### Transaction States

<!-- diagram: diagrams/09-txn-states.mmd -->
```mermaid
flowchart TB
    IN["initiated"] --> PE["pending<br/>awaiting payer or bank"]
    PE --> SU["success"]
    PE --> FA["failed"]
    PE --> DM["deemed / unknown<br/>debit done, credit unconfirmed"]
    DM --> SU
    DM --> RV["reversed<br/>money returned to payer"]
```

Most UPI payments finish in seconds as success or failure. The hard cases are in the middle:

* **Pending** — the payer hasn't approved yet (collect), or a bank hasn't answered.
* **Deemed / unknown** — the remitter bank debited the payer, but the switch didn't get a timely confirmation that the beneficiary bank credited the payee. The money is in flight. It ends either credited (success) or **reversed** to the payer.

The terminology differs between documents, PSPs and apps; what matters is that the merchant system has a state for "money may have moved, outcome not yet known".

### Resolving Pending Payments

<!-- diagram: diagrams/10-resolution.mmd -->
```mermaid
flowchart TB
    T["no final response<br/>from NPCI"] --> CS["PSP check-status<br/>with backoff"]
    T --> CB["late callback"]
    CS --> F["final: success / failed"]
    CB --> F
    CS -->|"still unresolved"| REC["settlement file +<br/>reconciliation"]
    REC --> F2["confirmed credit or<br/>reversal to payer"]
```

UPI provides a **check-status** API that PSPs use to ask the switch for a transaction's outcome. PayFlow calls it with backoff for any payment without a final state, and also accepts late callbacks. Anything still unresolved is decided by the daily settlement files during reconciliation ([Payment System §4](../../08-system-design/payment-system/README.md#4-internal-working)).

Customers whose money is debited but not credited get it back through **reversal**. The RBI has set turnaround times for resolving such failed transactions, with compensation to the customer if banks miss them. The exact timelines are in the RBI's current directions.

What PayFlow never does: ask the customer to pay again "to be safe" while an attempt is still pending without linking it to the same order. If they do pay again, the order/attempt model refunds the extra success ([Payment Gateway §4](../payment-gateway/README.md#4-internal-working)).

### UPI AutoPay

**UPI AutoPay** supports recurring payments through **mandates**.

<!-- diagram: diagrams/11-autopay.mmd -->
```mermaid
flowchart TB
    C["customer approves mandate<br/>with UPI PIN · amount cap,<br/>frequency, validity"] --> M["mandate registered<br/>with remitter bank"]
    M --> N["before each debit:<br/>pre-debit notification"]
    N --> D["merchant executes debit<br/>within the mandate"]
    D --> R["customer can pause or<br/>revoke from their UPI app"]
```

The customer authorizes the mandate once with their PIN. Each later debit stays within the mandate's limits, is preceded by a **pre-debit notification**, and doesn't need the PIN again (up to limits NPCI sets; larger debits may need fresh authorization). Customers can see, pause and revoke mandates in their UPI app.

### Other UPI Variants

| Variant | Idea |
| ------- | ---- |
| **UPI Lite** | A small on-device balance for low-value payments without a PIN per payment, reducing load on bank systems |
| **UPI 123PAY** | UPI for feature phones, via IVR, missed calls or app-less methods |
| **Credit on UPI** | Linking certain credit products, such as RuPay credit cards, to UPI |

Each has its own limits and rules set by NPCI.

### Launching UPI Apps on Android and iOS

<!-- diagram: diagrams/12-platform-launch.mmd -->
```mermaid
flowchart TB
    subgraph AND["Android"]
        A1["ACTION_VIEW upi://pay<br/>system chooser"] --> A2["activity result<br/>returns a hint string"]
    end
    subgraph IOS["iOS"]
        I1["open an app-specific scheme<br/>declared in Info.plist"] --> I2["no result returned<br/>poll on return to foreground"]
    end
    AND ~~~ IOS
```

* **Android** lets any installed app handle the generic `upi://pay` URI. The merchant app can show a chooser, or list UPI apps itself. Since Android 11, apps must declare the `upi` scheme in a `<queries>` element in their manifest to see which apps can handle it.
* **iOS** doesn't let several apps share a URL scheme reliably, so UPI apps publish their own schemes. The merchant app must list them in `LSApplicationQueriesSchemes` to check whether they're installed, opens one, and gets no result back. When the customer returns, the app asks its server.

---

## 5. UPI Data Representation

### The Payment Request URI

```
upi://pay?pa=eduverse@payflowbank&pn=EduVerse&am=1250.00&cu=INR&tr=att_8812&tn=Course%2042&mc=8299
```

* Values are **percent-encoded** (`Course 42` → `Course%2042`).
* `am` is a decimal string in rupees. Build it from integer paise with exact integer formatting, never from a floating-point number.
* `mc=8299` is shown only as an example of the four-digit format; use the merchant category code assigned to the merchant.

### The Result String (Android)

UPI apps return a result to the calling Android app, commonly as a query-string-like value such as:

```
txnId=YBL5c9…&responseCode=00&Status=SUCCESS&txnRef=att_8812
```

Field names and casing vary between UPI apps, some apps return nothing, and a modified device can return anything. The merchant app parses it only to decide what to show while it asks the server.

### PayFlow's UPI Attempt Record

| Field | Example | Notes |
| ----- | ------- | ----- |
| `attempt_id` / `tr` | `att_8812` | Sent in the URI; key for matching |
| `order_id` | `ord_7781` | |
| `amount_minor` | `125000` | Paise |
| `flow` | `intent` / `qr` / `collect` | |
| `payer_vpa` | from callback | Known only after payment |
| `status` | `pending` → `success` | |
| `rrn` / UTR | 12-digit reference | From NPCI via partner bank |
| `last_status_check_at` | server time | For the check-status scheduler |

### Runtime Caveats

* **JVM / Android:** `Uri.Builder` percent-encodes query parameters for you; string concatenation doesn't.
* **Dart:** `Uri(scheme: 'upi', host: 'pay', queryParameters: {...})` uses form-style encoding, so `Course 42` becomes `Course+42`. Some UPI apps show the `+` literally; build the query with `Uri.encodeComponent` (which gives `%20`) if that matters.
* **Swift:** `URLComponents` with `URLQueryItem`s encodes most characters, but leaves some (like `+`) as-is in queries — encode explicitly if values can contain them.
* **JavaScript:** `encodeURIComponent` encodes spaces as `%20`.

---

## 6. Step-by-Step Execution

The student pays ₹1,250 on an Android phone with an intent payment, and the confirmation is delayed.

**Step 1 — order.** The app asks EduVerse's backend to start checkout. The backend creates order `ord_7781` at PayFlow ([Payment Gateway §6](../payment-gateway/README.md#6-step-by-step-execution)) and asks for a UPI intent attempt. PayFlow creates `att_8812` and returns `upi://pay?pa=eduverse@payflowbank&pn=EduVerse&am=1250.00&cu=INR&tr=att_8812&tn=Course%2042`.

**Step 2 — launch.** The app starts an `ACTION_VIEW` intent with that URI. Android shows the UPI apps that can handle it; the student picks hers.

**Step 3 — approve.** Her UPI app shows "Pay ₹1,250.00 to EduVerse". She enters her UPI PIN in the common library's secure screen. Her PSP sends the pay request to NPCI.

**Step 4 — debit.** NPCI forwards it to her bank (the remitter), which verifies the PIN and debits ₹1,250.

**Step 5 — credit delayed.** NPCI sends the credit request to PayFlow's partner bank (the beneficiary). Its response is slow. Her UPI app shows "Payment pending" and returns to EduVerse with `Status=PENDING` (or, in some apps, nothing).

**Step 6 — app shows the truth.** EduVerse's app ignores the exact string and calls its backend for the order's status: **pending**. It shows "Confirming your payment… This can take a few minutes. Don't pay again." and polls with backoff ([Reliability §16](../../08-system-design/reliability/README.md#16-fintech-example)).

**Step 7 — status check.** PayFlow's scheduler sees `att_8812` pending and calls UPI check-status after a few seconds, then again later. The second check returns **success** with RRN `4123…`.

**Step 8 — fulfil.** PayFlow marks `att_8812` succeeded and `ord_7781` paid, posts ledger entries, and sends EduVerse's backend a signed `order.paid` webhook. The backend unlocks the course. The app's next poll returns **paid**.

**Step 9 — reconcile.** The next day, the partner bank's settlement file lists RRN `4123…` for ₹1,250 against `att_8812`. Reconciliation matches. Had the credit failed instead, the remitter bank would have reversed the debit, PayFlow would have marked the attempt failed, and the student would have seen "Payment failed — any amount debited will be returned by your bank".

---

## 7. Latency and Timing

### Where the Time Goes

| Phase | Approximate time |
| ----- | ---------------: |
| Order + attempt creation | one or two round trips |
| App switch to UPI app | about a second on mid-range phones |
| Customer reviews and enters PIN | several seconds (human time) |
| Switch → remitter → beneficiary → PSPs | typically a few seconds |
| Callback to payee PSP → merchant webhook | usually seconds |
| Pending resolution | seconds to minutes; rarely longer |

All values are rough orders of magnitude.

### Why Polling Needs Backoff

If the app polls every second for two minutes, that's 120 requests per pending payment. With exponential backoff starting at 1 second and capped at 16 seconds — waits of 1, 2, 4, 8, 16, 16, … seconds — the first 2 minutes need about 11 requests instead:

```
1 + 2 + 4 + 8 + 16 = 31 s after 5 polls; then one poll every 16 s
polls in 120 s ≈ 5 + ⌊(120 − 31) / 16⌋ = 5 + 5 = 10, plus the initial poll = 11
```

Across thousands of concurrent pending payments during a sale, that difference decides whether the status endpoint survives ([Scalability](../../08-system-design/scalability/README.md)).

### Best and Worst Case

* **Best case:** the customer approves quickly, both banks answer, and the merchant app sees **paid** on its first status check after returning.
* **Worst case:** a bank times out, the payment becomes deemed, and the outcome is known only after status checks or the next settlement cycle. The app must handle this gracefully: "pending" in order history, a notification when resolved.

---

## 8. Volume and Cost

### Volume

UPI processes many billions of transactions a month across India — published monthly by NPCI — with very large spikes on festival days and month-start salary days. For a PSP, the load shape matters more than the average:

| Quantity (PayFlow, illustrative) | Value |
| -------------------------------- | ----: |
| Normal UPI peak | 3,000 attempts/s |
| Festival peak | 30,000 attempts/s |
| Pending at any time (normal) | a few hundred |
| Pending during a bank incident | tens of thousands |

During a bank incident, the pending queue grows fast, so the check-status scheduler must scale independently and respect partner banks' rate limits.

### Cost

UPI person-to-merchant payments have been offered at zero MDR to merchants for most cases under Indian government policy, which shapes how PSPs earn money on UPI (value-added services, other methods, specific categories). Policies can change, so check the current position.

### Storage

A UPI attempt record is a few hundred bytes. The large volume is in raw request/response logs and settlement files, retained for disputes and audits for the period regulations and contracts require.

---

## 9. Advantages and Risks

**Advantages of UPI:**

* Instant account-to-account transfers, any bank, any participating app.
* No card details; the PIN never reaches the merchant.
* Merchants accept payments with a QR code and no terminal.
* Device binding plus PIN gives two factors by default.
* AutoPay supports subscriptions with customer-controlled mandates.

**Risks:**

* **Trusting the UPI app's return string** — spoofable and often missing; fulfil only on server-confirmed status.
* **Pending treated as failed** — customers pay again and are debited twice.
* **Static QR reconciliation** — payments matched by amount and time get misattributed.
* **Collect-request fraud** — customers approve "requests" they think are incoming money.
* **Floating-point amounts** in `am` — `1249.9999` instead of `1250.00`.
* **Missing `<queries>`** on Android 11+ — the app thinks no UPI apps are installed.
* **Polling without backoff** — status endpoints overwhelmed during incidents.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

Building an intent URI from integer paise and parsing the UPI app's result as a hint:

```kotlin
import java.net.URLEncoder

/** Formats paise as the rupee string UPI expects: 125000 → "1250.00". */
fun rupeesString(paise: Long): String {
    require(paise > 0) { "amount must be positive" }
    return "${paise / 100}.${(paise % 100).toString().padStart(2, '0')}"
}

private fun enc(v: String) = URLEncoder.encode(v, Charsets.UTF_8).replace("+", "%20")

/** Builds a upi://pay URI. Done on the server, because it fixes the amount and reference. */
fun upiPayUri(payee: String, name: String, paise: Long, txnRef: String, note: String): String =
    "upi://pay?pa=${enc(payee)}&pn=${enc(name)}&am=${rupeesString(paise)}&cu=INR" +
        "&tr=${enc(txnRef)}&tn=${enc(note)}"

enum class Hint { LOOKS_SUCCESSFUL, LOOKS_FAILED, UNKNOWN }

/** Parses a UPI app's result string. Only decides what to show while asking the server. */
fun parseHint(result: String?, expectedRef: String): Hint {
    if (result.isNullOrBlank()) return Hint.UNKNOWN
    val fields = result.split("&").mapNotNull {
        val parts = it.split("=", limit = 2)
        if (parts.size == 2) parts[0].lowercase() to parts[1] else null
    }.toMap()
    if (fields["txnref"] != null && fields["txnref"] != expectedRef) return Hint.UNKNOWN
    return when (fields["status"]?.uppercase()) {
        "SUCCESS" -> Hint.LOOKS_SUCCESSFUL
        "FAILURE", "FAILED" -> Hint.LOOKS_FAILED
        else -> Hint.UNKNOWN
    }
}

fun main() {
    println(rupeesString(125_000))   // 1250.00
    println(rupeesString(99_905))    // 999.05
    println(upiPayUri("eduverse@payflowbank", "EduVerse", 125_000, "att_8812", "Course 42"))
    // upi://pay?pa=eduverse%40payflowbank&pn=EduVerse&am=1250.00&cu=INR&tr=att_8812&tn=Course%2042
    println(parseHint("txnId=YBL1&responseCode=00&Status=SUCCESS&txnRef=att_8812", "att_8812"))  // LOOKS_SUCCESSFUL
    println(parseHint("Status=SUCCESS&txnRef=att_0001", "att_8812"))                             // UNKNOWN
    println(parseHint(null, "att_8812"))                                                         // UNKNOWN
}
```

What happens internally:

* `rupeesString` uses integer division and remainder, so `99_905` paise becomes exactly `"999.05"`. A `Double` such as `999.05` can't be represented exactly in binary, and formatting it risks rounding surprises.
* `URLEncoder` is designed for HTML forms and encodes spaces as `+`; replacing `+` with `%20` gives standard percent-encoding. Note that `@` becomes `%40` — UPI apps decode it back.
* `parseHint` lowercases keys because apps differ in casing (`Status` vs `status`), and rejects a result whose `txnRef` doesn't match this attempt — a sign of a stale or forged result.
* Whatever the hint says, the app's next step is the same: ask the server. The hint only chooses between "Confirming…" wording and an early "Looks like that didn't go through".

---

## 11. Dart Example

Scheduling status checks for pending UPI attempts:

```dart
enum UpiStatus { pending, success, failed }

/// Delays between check-status calls for one attempt: grows, then caps.
List<Duration> checkSchedule({int maxChecks = 8}) {
  final out = <Duration>[];
  var seconds = 5;
  for (var i = 0; i < maxChecks; i++) {
    out.add(Duration(seconds: seconds));
    seconds = seconds * 3 > 600 ? 600 : seconds * 3; // 5 s, 15 s, 45 s, … up to 10 min
  }
  return out;
}

class PendingAttempt {
  PendingAttempt(this.ref);
  final String ref;
  UpiStatus status = UpiStatus.pending;
  int checks = 0;
}

/// Runs check-status for one attempt until it's final or the schedule ends.
Future<UpiStatus> resolve(
  PendingAttempt attempt,
  Future<UpiStatus> Function(String ref) checkStatus,
  Future<void> Function(Duration) wait,
) async {
  for (final delay in checkSchedule()) {
    await wait(delay);
    attempt.checks++;
    final s = await checkStatus(attempt.ref);
    if (s != UpiStatus.pending) return attempt.status = s;
  }
  return attempt.status; // still pending: reconciliation will decide
}

Future<void> main() async {
  print(checkSchedule().map((d) => d.inSeconds).toList());
  // [5, 15, 45, 135, 405, 600, 600, 600]

  final answers = [UpiStatus.pending, UpiStatus.pending, UpiStatus.success];
  var i = 0;
  final a = PendingAttempt('att_8812');
  final result = await resolve(a, (_) async => answers[i++], (_) async {});
  print('$result after ${a.checks} checks'); // UpiStatus.success after 3 checks
}
```

What happens internally:

* `checkSchedule` produces a geometric sequence capped at 10 minutes, so most attempts are resolved by the first few cheap checks while long-stuck ones don't hammer the partner bank.
* `resolve` takes the status call and the wait function as parameters, so the test in `main` runs instantly with a fake clock; production passes a real HTTP call and `Future.delayed`.
* The `async`/`await` loop doesn't block a thread while waiting: the Dart event loop runs other work, which is how one isolate can track many pending attempts.
* An attempt still pending after the schedule isn't failed. It's handed to reconciliation, which decides from settlement files.

---

## 12. Android Example

Listing UPI apps, launching one with the server-built URI, and treating the result as a hint:

```kotlin
import android.content.Intent
import android.net.Uri
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.result.contract.ActivityResultContracts

/*
 * AndroidManifest.xml must declare, for Android 11+ package visibility:
 * <queries>
 *   <intent>
 *     <action android:name="android.intent.action.VIEW" />
 *     <data android:scheme="upi" />
 *   </intent>
 * </queries>
 */
class UpiCheckoutActivity : ComponentActivity() {

    private var upiUri: String? = null      // built by the backend for this attempt
    private var onReturn: (String?) -> Unit = {}

    private val upiLauncher =
        registerForActivityResult(ActivityResultContracts.StartActivityForResult()) { result ->
            val response = result.data?.getStringExtra("response") // may be null, may be anything
            onReturn(response)                                      // → parse as a hint, then poll the server
        }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        upiUri = savedInstanceState?.getString(KEY_URI)
    }

    override fun onSaveInstanceState(outState: Bundle) {
        super.onSaveInstanceState(outState)
        outState.putString(KEY_URI, upiUri)
    }

    /** Package names of installed apps that can handle upi://pay, for a custom picker. */
    fun installedUpiApps(): List<String> {
        val probe = Intent(Intent.ACTION_VIEW, Uri.parse("upi://pay"))
        return packageManager.queryIntentActivities(probe, 0).map { it.activityInfo.packageName }.distinct()
    }

    /** Opens the chosen UPI app (or the system chooser when [packageName] is null). */
    fun pay(uri: String, packageName: String?, onReturn: (String?) -> Unit) {
        upiUri = uri
        this.onReturn = onReturn
        val intent = Intent(Intent.ACTION_VIEW, Uri.parse(uri))
        if (packageName != null) intent.setPackage(packageName)
        upiLauncher.launch(if (packageName == null) Intent.createChooser(intent, "Pay with UPI") else intent)
    }

    private companion object {
        const val KEY_URI = "upi_uri"
    }
}
```

What happens internally:

* `registerForActivityResult` must be called before the Activity is started (here, as a property initializer). The Activity Result API delivers the result even if the Activity was recreated while the UPI app was open — common on low-memory phones.
* Many UPI apps return a `response` extra with a result string; some return nothing. Either way `onReturn` hands it to logic like `parseHint` in §10 and then polls the server.
* `queryIntentActivities` returns an empty list on Android 11+ unless the manifest declares the `<queries>` element shown in the comment — the most common reason "UPI apps not found" bugs ship.
* `onSaveInstanceState` keeps the attempt's URI across process death, so the screen can resume polling. In a real app, the order ID and attempt live in a `ViewModel` with `SavedStateHandle`, as in [Payment Gateway §12](../payment-gateway/README.md#12-android-example).

---

## 13. Flutter Example

Launching the UPI intent through a platform channel and re-checking status when the app resumes:

```dart
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

/// Native side (Kotlin) handles 'launchUpi' with an ACTION_VIEW intent and returns the result string.
const _upiChannel = MethodChannel('eduverse/upi');

class UpiPayButton extends StatefulWidget {
  const UpiPayButton({super.key, required this.uri, required this.checkStatus});
  final String uri; // from the backend
  final Future<String> Function() checkStatus; // 'pending' | 'paid' | 'failed'

  @override
  State<UpiPayButton> createState() => _UpiPayButtonState();
}

class _UpiPayButtonState extends State<UpiPayButton> {
  late final AppLifecycleListener _lifecycle;
  String _status = 'idle';

  @override
  void initState() {
    super.initState();
    _lifecycle = AppLifecycleListener(onResume: _refresh); // back from the UPI app
  }

  @override
  void dispose() {
    _lifecycle.dispose();
    super.dispose();
  }

  Future<void> _pay() async {
    setState(() => _status = 'pending');
    try {
      await _upiChannel.invokeMethod<String>('launchUpi', {'uri': widget.uri});
    } on PlatformException {
      // no UPI app or launch failed: the server status still decides
    }
    await _refresh();
  }

  Future<void> _refresh() async {
    if (_status == 'idle') return;
    final s = await widget.checkStatus();
    if (mounted) setState(() => _status = s);
  }

  @override
  Widget build(BuildContext context) => switch (_status) {
        'idle' => FilledButton(onPressed: _pay, child: const Text('Pay with UPI')),
        'paid' => const Text('Payment received. Your course is unlocked.'),
        'failed' => const Text('Payment failed. Any amount debited will be returned by your bank.'),
        _ => const Text('Confirming your payment… please don\'t pay again.'),
      };
}
```

What happens internally:

* `MethodChannel.invokeMethod` serializes the arguments with the standard message codec and sends them to the Android side, where Kotlin code like §12 launches the intent and replies when the UPI app returns.
* `AppLifecycleListener` (Flutter 3.13+) calls `onResume` when the app returns to the foreground — on Android after the UPI app closes, and on iOS after the customer switches back. That makes the same code work for both platforms' return paths.
* `dispose` removes the lifecycle listener, so a closed checkout screen doesn't keep calling the server.
* The `mounted` check prevents `setState` after the widget is gone if the status call finishes late.

---

## 14. iOS Example

Opening a UPI app by its own scheme and polling when the customer returns:

```swift
import SwiftUI
import UIKit

/// Schemes must also be listed under LSApplicationQueriesSchemes in Info.plist.
struct UpiApp: Identifiable {
    let id: String      // display name
    let scheme: String  // app-specific scheme published by the UPI app
}

struct UpiCheckoutView: View {
    let apps: [UpiApp]
    let payQuery: String                       // "pa=…&am=1250.00&tr=att_8812…" from the backend
    let checkStatus: () async -> String        // "pending" | "paid" | "failed"

    @Environment(\.scenePhase) private var scenePhase
    @State private var status = "idle"

    var body: some View {
        VStack(spacing: 12) {
            ForEach(apps.filter(isInstalled)) { app in
                Button("Pay with \(app.id)") { open(app) }
            }
            if status != "idle" { Text(message) }
        }
        .onChange(of: scenePhase) { _, phase in
            guard phase == .active, status == "pending" else { return }
            Task { status = await checkStatus() }   // back from the UPI app
        }
    }

    private var message: String {
        switch status {
        case "paid": return "Payment received."
        case "failed": return "Payment failed. Any amount debited will be returned by your bank."
        default: return "Confirming your payment…"
        }
    }

    private func isInstalled(_ app: UpiApp) -> Bool {
        guard let url = URL(string: "\(app.scheme)://") else { return false }
        return UIApplication.shared.canOpenURL(url)
    }

    private func open(_ app: UpiApp) {
        guard let url = URL(string: "\(app.scheme)://pay?\(payQuery)") else { return }
        status = "pending"
        UIApplication.shared.open(url)
    }
}
```

What happens internally:

* `canOpenURL` returns `true` only for schemes declared in `LSApplicationQueriesSchemes`; iOS limits that list to discourage apps from fingerprinting what's installed.
* `UIApplication.shared.open` switches to the UPI app. iOS gives the merchant app **no result** when the customer comes back.
* SwiftUI's `scenePhase` changes to `.active` when the user returns; `onChange` then starts a `Task` that asks the server for the status. `@State` updates on the main actor redraw the view.
* `UpiCheckoutView` is a value type; SwiftUI keeps `status` in its own storage, so there are no retain cycles to manage here. The exact path after the scheme (`pay?…`) depends on each UPI app's published format — follow the PSP's integration guide.

---

## 15. React Native Example

Showing a dynamic QR's countdown and launching UPI on Android:

```tsx
import { useEffect, useState } from 'react';
import { Linking, Platform, Pressable, Text, View } from 'react-native';

/** Seconds left until a dynamic QR / intent attempt expires; ticks once a second. */
export function useCountdown(expiresAtMs: number): number {
  const [left, setLeft] = useState(() => Math.max(0, Math.ceil((expiresAtMs - Date.now()) / 1000)));

  useEffect(() => {
    const id = setInterval(() => {
      const s = Math.max(0, Math.ceil((expiresAtMs - Date.now()) / 1000));
      setLeft(s);
      if (s === 0) clearInterval(id);
    }, 1000);
    return () => clearInterval(id); // stop ticking when the screen unmounts
  }, [expiresAtMs]);

  return left;
}

export function UpiPanel({ uri, expiresAtMs, onExpired }: {
  uri: string;            // upi://pay?... built by the backend
  expiresAtMs: number;
  onExpired: () => void;  // ask the backend for a fresh attempt
}) {
  const left = useCountdown(expiresAtMs);

  useEffect(() => {
    if (left === 0) onExpired();
  }, [left, onExpired]);

  const open = async () => {
    if (Platform.OS === 'android' && (await Linking.canOpenURL(uri))) {
      await Linking.openURL(uri); // system picks or asks which UPI app
    }
  };

  return (
    <View>
      <Text>Scan the QR on another phone, or pay on this one.</Text>
      <Text>Expires in {Math.floor(left / 60)}:{String(left % 60).padStart(2, '0')}</Text>
      {Platform.OS === 'android' && (
        <Pressable onPress={open}>
          <Text>Pay with a UPI app</Text>
        </Pressable>
      )}
    </View>
  );
}
```

What happens internally:

* `setInterval` schedules a JavaScript timer on the JS thread; the effect's cleanup clears it on unmount, so a closed screen doesn't keep re-rendering. The timer also stops itself at zero.
* The countdown recomputes from `Date.now()` each tick instead of decrementing a counter, so it stays correct even if the JS thread was busy and ticks were delayed.
* `Linking.openURL` asks the native side to start an `ACTION_VIEW` intent. On Android 11+, `canOpenURL` needs the same `<queries>` manifest entry as native apps. React Native's `Linking` doesn't return the UPI app's result string, so the app relies on status checks (for example the `useOrderStatus` hook in [Payment Gateway §15](../payment-gateway/README.md#15-react-native-example)).
* The QR image itself would be rendered by a native QR component from the same `uri`; only strings live in the JS heap.

---

## 16. FinTech Example

### PayFlow as a UPI Payee PSP

| Component | Responsibility |
| --------- | -------------- |
| Intent/QR generator | Builds `upi://pay` URIs and dynamic QR payloads with `tr` = attempt ID |
| Partner-bank connector | Sends collect requests, receives NPCI callbacks, calls check-status |
| Pending scheduler | Runs check-status on a capped backoff schedule, respecting bank rate limits |
| Mandate service | Creates AutoPay mandates, sends pre-debit notifications, executes debits |
| Reconciliation | Matches settlement files by RRN and `tr`; flags deemed transactions |
| Dispute desk | Handles customer complaints raised through UPI's dispute mechanisms |

### Matching Without a Reference

Static QR payments arrive with no `tr`. PayFlow matches them to EduVerse invoices by payer VPA (if known), amount and time window, and flags ambiguous matches — two parents paying ₹4,800 within the same minute — for manual review. That's why EduVerse moves school-fee invoices to dynamic QRs.

### Ledger View

A successful UPI attempt posts the same balanced entries as any payment: debit `upi_receivable:partner_bank`, credit `merchant_payable:eduverse` (and fee revenue where applicable). A reversal after deemed status posts nothing to the merchant, because PayFlow posts merchant entries only on confirmed success.

---

## 17. EdTech Example

| EduVerse scenario | UPI design |
| ----------------- | ---------- |
| Course purchase on Android | Intent flow with a custom picker of installed UPI apps; status from server |
| Course purchase on iOS | List of installed UPI apps via their schemes; poll on return |
| Parent paying on a laptop | Dynamic QR shown on the web, scanned with the parent's phone |
| School-fee invoices | Dynamic QR printed per invoice, with `tr` = invoice ID |
| Monthly subscription | UPI AutoPay mandate with clear amount cap and pre-debit notice |
| Pending at exam deadline | "Payment pending" accepted as provisional enrolment, confirmed or released automatically |

---

## 18. AI Example

* **Pending-payment explanations.** An assistant can tell a worried student "Your bank has debited ₹1,250 but confirmation is pending; this usually resolves in minutes; don't pay again" — generated from the server's state, never guessed.
* **Collect-fraud warnings.** Models in a UPI app can flag incoming collect requests from new payees with unusual amounts or wording, and warn before the PIN screen.
* **Reconciliation assistance.** Matching models can suggest likely invoice matches for static-QR payments, with confidence scores, leaving ambiguous ones to humans.
* **Agents and PINs.** An AI agent may prepare a payment, but the UPI PIN is entered by the human in the common library's secure screen. No agent should ever ask for, read or store a PIN.

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **PhonePe** | If designing a UPI app at very large scale, you would treat device binding, the common library PIN flow and status display as the core of the product. |
| **Google** | If designing a UPI app inside a global payments product, you would keep India-specific UPI flows behind the same app-level payment abstractions used elsewhere. |
| **Razorpay** | If designing UPI checkout for merchants, you would prefer intent and dynamic QR flows and confirm every result through server callbacks. |
| **Juspay** | If designing a UPI SDK for merchant apps, you would detect installed UPI apps correctly on Android and iOS and always poll the backend after the app switch. |
| **Cashfree** | If designing UPI AutoPay for subscriptions, you would model mandates, pre-debit notifications and execution as separate state machines. |
| **Paytm** | If designing QR acceptance for small merchants, you would push them from static to dynamic QRs where reconciliation matters. |

---

## 20. Architecture Insight

A Staff Engineer sees UPI as a **two-app, two-bank, one-switch** system where the merchant controls almost none of the path — so the merchant's job is to own the *truth*, not the flow.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Flow | Intent / QR — one tap, amount pre-filled | Collect — no app switch, more drop-off and fraud risk |
| Result | App's return string — instant, untrusted | Server callback + check-status — trusted, slightly slower |
| QR | Static — no integration | Dynamic — exact reconciliation |
| Pending UX | Block until final — clear, frustrating | Provisional access — friendlier, needs revocation |
| Recurring | AutoPay mandates — automatic | Monthly reminders — simpler, more churn |

How experienced teams apply this:

* **One reference everywhere**: `tr` = attempt ID, matched in callbacks, status checks and settlement files.
* **Pending is normal**: designed UI, capped backoff, reconciliation as the final arbiter.
* **Server-built URIs** with integer-derived amounts.
* **Platform-correct launching**: `<queries>` on Android, query schemes on iOS.
* **Never a PIN outside the UPI app.**

Experienced engineers ask:

> "If the UPI app says success, the callback is late, and the customer pays again — does our system end with exactly one sale and one refund?"

---

## 21. Design Decision Lab

**Scenario:** EduVerse's Android checkout supports UPI, which most students use. The team debates the default flow. One option asks students to type their UPI ID and sends a collect request; the other launches the UPI app directly with an intent (and shows a dynamic QR on the web).

**Should the team:**

* **Option A** — Use collect requests to a typed UPI ID as the default?
* **Option B** — Use intent on mobile and dynamic QR on web as the default, with server-side status, and keep collect only as a fallback where allowed?

<!-- diagram: diagrams/13-intent-vs-collect.mmd -->
```mermaid
flowchart TB
    Start["EduVerse Android checkout<br/>UPI is 70% of payments"] --> A
    Start --> B
    subgraph A["Option A — collect request<br/>to typed UPI ID"]
        A1["works without app switch"] --> A2["typing errors · ignored<br/>notifications · phishing pattern"]
    end
    subgraph B["Option B — intent / QR<br/>with server-side status"]
        B1["one tap into UPI app"] --> B2["amount pre-filled ·<br/>higher completion"]
    end
    A ~~~ B
    B --> Pick["Choose B · collect as fallback"]
```

**Discussion:** Option A keeps the student inside EduVerse, but it asks them to type an ID correctly, then go find a notification in another app and approve it before it expires. Many won't. Collect requests are also the pattern fraudsters imitate, so customers are rightly suspicious of them, and NPCI has been restricting them.

Option B takes the student straight into their UPI app with the amount and payee already filled in; they only enter their PIN. On the web, a dynamic QR does the same from the parent's phone, with an exact `tr` reference for reconciliation. In both cases EduVerse learns the result from PayFlow's callback and status checks, not from the UPI app. Collect stays available only where rules allow and the other flows can't work.

Production systems choose **Option B**.

---

## Further Study

| Resource | Description |
| -------- | ----------- |
| [Interview Questions](./interview.md) | 18 questions with model answers |
| [Homework](./homework.md) | 5 exercises with solutions |
| [Revision Sheet](./revision.md) | One-page concept summary |
| [Cheat Sheet](./cheatsheet.md) | Quick-reference tables |
| NPCI UPI documentation and circulars | Current flows, limits, deep-linking and QR specifications |
| RBI directions on failed transactions | Turnaround times and compensation |
| [Payment System](../../08-system-design/payment-system/README.md) | State machines, webhooks, reconciliation |

---

## Chapter Summary

* UPI moves money account to account in real time through NPCI's switch, with PSPs and banks on both sides.
* UPI IDs hide account numbers; device binding and the UPI PIN — captured by NPCI's common library and verified only by the remitter bank — provide two factors.
* Push, intent, QR and collect flows differ in who starts the payment and how the customer approves it; intent and dynamic QR are best for merchant checkout.
* The UPI app's return string is a hint; merchants trust only their PSP's callbacks and check-status results.
* Pending and deemed transactions are normal and are resolved by check-status, callbacks, reconciliation and reversals — never by asking for a second payment.
* UPI AutoPay mandates enable recurring payments with pre-debit notifications and customer control.
* Android needs `<queries>` for the `upi` scheme; iOS uses app-specific schemes and returns no result.

**Next chapters:** [Idempotency](../idempotency/README.md) · [Retry](../retry/README.md) · [Payment Routing](../payment-routing/README.md)
