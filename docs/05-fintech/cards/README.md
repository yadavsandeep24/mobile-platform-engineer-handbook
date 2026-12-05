# Cards

> **Volume 5 – FinTech**
>
> *"A card number is a password that you read aloud to strangers — so the system is built to assume it leaks."*

---

## 1. Introduction

A parent opens EduVerse to pay ₹4,800 for their daughter's exam-prep course. They type sixteen digits, an expiry date and a three-digit code. A few seconds later their banking app pings: "Approve ₹4,800 at EduVerse?" They tap approve, and the course unlocks.

Behind those seconds, the request travelled from the app to PayFlow, from PayFlow to an acquiring bank, through a card network, to the parent's bank, back again — and the parent's bank also ran a separate authentication conversation to check that it really was the parent.

Next month, the parent wants to buy another course with one tap, without typing the card again. Where should those sixteen digits be kept? Not in EduVerse's database, and not on the phone.

Cards are the oldest electronic payment method most people use, and the most global. They're also the method with the most rules: card networks, issuing banks, regulators and the **PCI DSS** security standard all shape how card data may be collected, sent and stored.

This chapter explains how card payments work underneath: card numbers and their check digit, the authorize–capture–settle lifecycle, **3-D Secure** authentication, **tokenization**, PCI DSS scope, saved cards and recurring payments, refunds and chargebacks — and what mobile apps must and must not do with card data.

<!-- diagram: diagrams/01-four-party.mmd -->
```mermaid
flowchart TB
    CH["cardholder"] -->|"card details"| M["merchant + gateway"]
    M --> A["acquirer<br/>merchant's bank"]
    A --> N["card network<br/>Visa · Mastercard · RuPay …"]
    N --> I["issuer<br/>cardholder's bank"]
    I -->|"approve / decline"| N
    N --> A
    A --> M
```

### Learning Objectives

After completing this chapter, you will be able to:

* Describe the four-party card model and the role of each party.
* Explain card number structure, BINs and the Luhn check digit.
* Trace a card payment through authorization, capture, clearing and settlement.
* Explain how EMV 3-D Secure works, and the difference between frictionless and challenge flows.
* Compare gateway tokens, network tokens and device tokens.
* Keep apps and backends out of PCI DSS scope as far as possible.
* Handle saved cards, recurring charges, refunds and chargebacks correctly.
* Build card entry UI on Android, iOS, Flutter and React Native that never leaks card data.

---

## 2. Why Were Cards Invented?

### From Store Credit to Networks

Before cards, shops gave trusted customers credit and wrote it in a ledger. That worked for one shop, but a customer couldn't use their good name at a shop that didn't know them.

In the 1950s, charge cards let customers pay at many merchants and settle one bill later. Banks then began issuing cards and formed associations so that a card issued by one bank could be used at merchants who banked elsewhere. Those associations grew into today's **card networks**.

### The Problem Cards Solve

A card network solves a trust problem between strangers:

* The **merchant** doesn't know the customer, but trusts that the network's rules will get it paid.
* The **customer** doesn't know the merchant, but trusts that the issuer will protect them from fraud and non-delivery through disputes.
* The **banks** don't need a contract with every other bank; each signs up to the network's rules.

### Why Card Data Is Dangerous

For decades, the card number, expiry date and the printed security code were enough to pay online. Anyone who copied them could spend. That's why the industry built layers on top:

| Problem | Layer added |
| ------- | ----------- |
| Stolen card numbers used online | 3-D Secure authentication by the issuer |
| Merchants' databases breached | PCI DSS rules, tokenization, vaults |
| Saved card numbers reused after a breach | Network tokens with one-time cryptograms |
| Phones as cards | Device tokens in secure hardware (Apple Pay, Google Pay) |

> **Note:** **PCI DSS** (Payment Card Industry Data Security Standard) is maintained by the PCI Security Standards Council, which the major card networks founded. It sets security requirements for any organization that stores, processes or transmits cardholder data. It's a contractual industry standard, enforced through acquirers and networks, and it's revised periodically — check the current version.

---

## 3. Problem Statement

> **How can a customer pay a merchant they've never met with a card number that could be copied — so that the merchant gets paid, the customer is protected, card data rarely exists outside a vault, and repeat payments stay easy?**

### EduVerse

Parents pay course fees with credit cards; students use debit cards. EduVerse wants one-tap repeat purchases and monthly subscriptions, but its small backend team must not become a card-data custodian.

### PayFlow

PayFlow collects card data in its SDK, stores it in a PCI DSS–compliant vault, runs 3-D Secure, sends authorizations through several acquirers, captures, refunds and handles disputes for thousands of merchants.

### Engineering Challenge

| Application | Card need | Hardest part |
| ----------- | --------- | ------------ |
| Messaging App | Add card for transfers | Strong authentication without friction |
| Video Streaming | Subscriptions | Renewals after cards expire or are reissued |
| FinTech App | Checkout SDK | PCI scope, 3-D Secure, many networks |
| EdTech App | Course and fee payments | Parents paying from shared devices |
| AI Assistant | Purchases on the user's behalf | The agent must never see card data |

Engineers must decide:

* Where is the card number typed, and which systems ever see it?
* When is 3-D Secure needed, and how does the app present it?
* How are saved cards represented, and what happens when a card is reissued?
* How do authorization, capture, refunds and disputes appear in the merchant's records?

---

## 4. Internal Working

### The Parties

| Party | Role |
| ----- | ---- |
| **Cardholder** | Owns the card |
| **Issuer** | The cardholder's bank: issues the card, approves or declines, bills or debits the cardholder |
| **Merchant** | Sells something |
| **Gateway / PSP** | Collects card data, talks to acquirers ([Payment Gateway](../payment-gateway/README.md)) |
| **Acquirer** | The merchant's card bank: sends transactions to networks, receives funds |
| **Card network** | Sets rules, routes messages between acquirers and issuers, runs clearing and settlement |

> **Clarification:** Some networks have historically acted as issuer and acquirer themselves (a "three-party" model). The four-party model above is the most common structure, and the one mobile engineers deal with through gateways.

### The Card Number

The **PAN** (primary account number) is usually 15–19 digits.

<!-- diagram: diagrams/02-pan-anatomy.mmd -->
```mermaid
flowchart TB
    P["PAN · 4111 1111 1111 1111"] --> B["first 6–8 digits<br/>BIN / IIN · identifies the issuer"]
    P --> AC["middle digits<br/>individual account"]
    P --> C["last digit<br/>Luhn check digit"]
    B --> U["used for: brand, card type,<br/>issuing country, routing"]
```

* The first digits form the **BIN** (bank identification number), also called the **IIN** (issuer identification number). The industry has been moving from 6-digit to 8-digit BINs. Gateways look up the BIN in a table to learn the brand, whether it's debit or credit, and the issuing country.
* The last digit is a **check digit** computed with the **Luhn algorithm**.

### The Luhn Check

The Luhn algorithm, patented by Hans Peter Luhn at IBM in 1960, detects all single-digit typing errors and most swaps of adjacent digits. It is **not** security: anyone can generate numbers that pass it.

<!-- diagram: diagrams/03-luhn.mmd -->
```mermaid
flowchart TB
    S["7 9 9 2 7 3 9 8 7 1 3"] --> D["from the right, double every<br/>second digit: 1→2, 8→16, 3→6, 2→4, 9→18"]
    D --> R["if > 9, subtract 9:<br/>16→7, 18→9"]
    R --> SUM["sum all digits = 70"]
    SUM --> V{"sum mod 10 = 0?"}
    V -->|"yes"| OK["passes · plausible number"]
    V -->|"no"| X["typo · reject before sending"]
```

Apps run it locally to catch typos instantly, before any network call.

### Other Card Data

| Data | Purpose | Storage rule (simplified) |
| ---- | ------- | ------------------------- |
| PAN | Identifies the account | May be stored only if protected (encrypted, tokenized, truncated) |
| Expiry date | Card validity | May be stored with the PAN under protection |
| Cardholder name | Identity | May be stored with protection |
| CVV / CVC (security code) | Proves the card was present at entry | **Must never be stored** after authorization |
| PIN, magnetic stripe / chip data | Card-present authentication | **Must never be stored** after authorization |

> **Simplified model:** The table summarizes the widely known PCI DSS distinction between cardholder data, which may be stored if protected, and **sensitive authentication data**, which must not be stored after authorization. The standard's exact requirements are longer; follow its current text and your acquirer's guidance.

### Authorize, Capture, Clear, Settle

<!-- diagram: diagrams/04-auth-capture.mmd -->
```mermaid
flowchart TB
    AU["authorize<br/>issuer approves, places a hold"] --> CA["capture<br/>merchant claims the amount"]
    CA --> CL["clearing<br/>network exchanges batch files"]
    CL --> SE["settlement<br/>funds move issuer → acquirer → merchant"]
    AU -.->|"never captured"| EX["hold expires<br/>or merchant voids it"]
```

1. **Authorization.** The issuer checks the card, the available balance or credit and its risk models, and approves or declines. An approval reserves the amount — a **hold** — but moves no money.
2. **Capture.** The merchant confirms it wants the money. Digital goods are usually captured immediately ("auth and capture" together, often called a **sale** or **purchase**); physical goods may be captured when they ship.
3. **Clearing.** Captured transactions are sent through the network in batches, with final amounts.
4. **Settlement.** Funds move from the issuer through the network to the acquirer, and the acquirer pays the merchant minus fees, typically a day or more later.

An authorization that's never captured is **voided** by the merchant or **expires** after a period set by network rules (it varies by card type and merchant category).

### Card Payment States

<!-- diagram: diagrams/05-card-states.mmd -->
```mermaid
flowchart TB
    AU["authorized"] --> CA["captured<br/>full or partial"]
    AU --> VO["voided"]
    AU --> EX["auth expired"]
    CA --> RF["refunded<br/>Σ refunds ≤ captured"]
    CA --> CB["disputed<br/>chargeback"]
    CB --> WON["merchant wins"]
    CB --> LOST["cardholder wins"]
```

Rules the gateway enforces:

* Capture amount ≤ authorized amount (some merchant categories allow small overages or incremental authorizations; others don't).
* Total refunds ≤ total captured.
* A void releases the hold immediately; a refund after capture returns money that already moved, and can take days to appear on the cardholder's statement.

### 3-D Secure

**3-D Secure** (3DS) lets the issuer authenticate the cardholder during an online payment. The name comes from three domains: the merchant/acquirer domain, the issuer domain and the interoperability domain (the network) between them. The current version, **EMV 3-D Secure** (often called 3DS2), is specified by EMVCo, the industry body behind chip-card standards.

<!-- diagram: diagrams/06-3ds-components.mmd -->
```mermaid
flowchart TB
    APP["app · 3DS SDK<br/>collects device data"] --> SRV["3DS Server<br/>merchant / gateway side"]
    SRV --> DS["Directory Server<br/>run by the card network"]
    DS --> ACS["ACS · Access Control Server<br/>issuer side · risk decision"]
    ACS -->|"frictionless or challenge"| DS
    DS --> SRV
```

| Component | Run by | Job |
| --------- | ------ | --- |
| **3DS SDK** | Inside the app (usually via the gateway's SDK) | Collects device information; renders challenges natively |
| **3DS Server** | Gateway or merchant side | Builds the authentication request |
| **Directory Server (DS)** | Card network | Routes the request to the right issuer |
| **ACS** (Access Control Server) | Issuer or its provider | Assesses risk, decides frictionless or challenge, runs the challenge |

### Frictionless and Challenge Flows

<!-- diagram: diagrams/07-frictionless-challenge.mmd -->
```mermaid
flowchart TB
    R["authentication request<br/>amount · device · history"] --> ACS{"issuer ACS<br/>risk assessment"}
    ACS -->|"low risk"| FR["frictionless<br/>no user step"]
    ACS -->|"higher risk"| CH["challenge<br/>OTP · banking-app approval"]
    CH --> RES["authenticated / failed"]
    FR --> RES
    RES --> AUTH["authorization request carries<br/>the authentication result"]
```

EMV 3DS sends much richer data than the original version — device details, the merchant's risk indicators, whether the customer is known — so the issuer can approve many payments **frictionlessly**, without asking the customer anything. Higher-risk payments get a **challenge**: an OTP, a banking-app approval, or a biometric check.

The authentication result travels with the authorization. Under many network rules, a successfully authenticated transaction shifts liability for certain fraud chargebacks from the merchant to the issuer — the **liability shift** — but the exact rules vary by network, region and transaction type.

> **Note:** Whether 3DS is mandatory depends on the market. In India, the RBI requires an **additional factor of authentication** for most domestic card-not-present transactions, with some exemptions; in Europe, PSD2's strong customer authentication rules play a similar role. Rules change, so confirm current requirements with your gateway.

### Tokenization

A **token** is a substitute value that stands in for the PAN. If stolen, it's useless outside its intended context.

<!-- diagram: diagrams/08-token-types.mmd -->
```mermaid
flowchart TB
    PAN["real card number · PAN"] --> GT["gateway token<br/>tok_9f… · works only<br/>at that gateway"]
    PAN --> NT["network token<br/>issued via the card network<br/>for one merchant"]
    PAN --> DT["device token<br/>Apple Pay · Google Pay<br/>bound to one device"]
    NT --> CR["each payment carries a<br/>one-time cryptogram"]
    DT --> CR
```

| Token type | Issued by | Scope | Survives card reissue? |
| ---------- | --------- | ----- | ---------------------- |
| **Gateway (vault) token** | The gateway's vault | Only that gateway; the gateway still holds the PAN | No, unless the gateway updates it (e.g. via account-updater services) |
| **Network token** | The card network's token service, at a token requestor's request | One merchant or requestor; a different number from the PAN | Usually yes — the network updates the mapping |
| **Device token** | Network token service, provisioned to a device wallet | One device; used with a per-payment cryptogram | Usually yes |

A **cryptogram** is a one-time value generated for each payment from keys tied to the token. A stolen network token without a valid cryptogram can't be used to pay.

<!-- diagram: diagrams/09-network-token.mmd -->
```mermaid
flowchart TB
    S["customer saves card<br/>with consent"] --> RQ["token requestor asks<br/>network for a token"]
    RQ --> IS["issuer approves<br/>token provisioned"]
    IS --> PAY["each payment: token +<br/>cryptogram"]
    PAY --> MAP["network maps token → PAN<br/>for the issuer"]
    IS -.-> UPD["card reissued or expired:<br/>network updates mapping,<br/>token keeps working"]
```

> **Note:** In India, RBI rules introduced **card-on-file tokenization** and restrict entities other than card issuers and networks from storing full card numbers. Merchants who want saved cards use network tokens obtained with the customer's consent, usually through their gateway. As with all regulations, check the current circular rather than a summary.

### PCI DSS Scope

PCI DSS applies to every system that stores, processes or transmits card data — and to systems connected to them. The single biggest design decision is **where the card number is typed**.

<!-- diagram: diagrams/10-pci-scope.mmd -->
```mermaid
flowchart TB
    Q{"where is the card<br/>number typed?"} -->|"gateway's hosted page<br/>or SDK fields"| SMALL["smallest scope<br/>app and backend never see PAN"]
    Q -->|"merchant page posts<br/>straight to gateway"| MID["medium scope<br/>page integrity matters"]
    Q -->|"merchant servers<br/>receive PAN"| BIG["full scope<br/>servers, network, staff, audits"]
```

Merchants validate compliance with a **Self-Assessment Questionnaire (SAQ)** or an on-site assessment, depending on volume and integration type. Fully outsourced integrations qualify for the shortest questionnaires; merchants whose servers receive card numbers face the full set of requirements. Even with the smallest scope, the merchant must still protect the app and pages that load the gateway's fields.

### Saved Cards and Recurring Payments

<!-- diagram: diagrams/12-cit-mit.mmd -->
```mermaid
flowchart TB
    FIRST["first payment · CIT<br/>customer present, authenticated,<br/>agrees to future charges"] --> SAVE["store token + mandate reference"]
    SAVE --> CIT["later CIT<br/>customer taps pay again"]
    SAVE --> MIT["MIT<br/>subscription renewal,<br/>no customer present"]
    MIT --> RULES["flagged as merchant-initiated,<br/>references the original consent"]
```

* A **customer-initiated transaction (CIT)** happens while the customer is present and can authenticate.
* A **merchant-initiated transaction (MIT)** — a subscription renewal, an instalment — happens without the customer. It must be flagged as such and linked to the original authenticated payment where the customer agreed to future charges.

Markets add their own rules for recurring card payments. In India, recurring card payments use **e-mandates** registered with the issuer, with customer notifications before debits and limits on amounts that can be charged without further authentication.

### Refunds and Chargebacks

A **refund** is initiated by the merchant. A **chargeback** is initiated by the cardholder through their issuer, for example for an unrecognized charge or goods not received.

<!-- diagram: diagrams/11-chargeback.mmd -->
```mermaid
flowchart TB
    D["cardholder disputes<br/>with issuer"] --> CB["issuer raises chargeback<br/>funds pulled back"]
    CB --> M["acquirer + gateway<br/>notify merchant"]
    M --> E{"merchant responds<br/>with evidence?"}
    E -->|"no"| L["cardholder keeps the money"]
    E -->|"yes"| R["issuer reviews<br/>representment"]
    R --> W["merchant wins · funds return"]
    R --> L
```

Chargebacks have deadlines, reason codes and evidence rules set by each network. Merchants with high chargeback rates face penalties and monitoring programmes, which is why fraud prevention ([Fraud Detection](../fraud-detection/README.md)) and clear refund policies matter.

---

## 5. Card Data Representation

### What Each System Holds

| System | Holds | Never holds |
| ------ | ----- | ----------- |
| App | Masked display (`•••• 1111`), brand, expiry month/year, token reference | PAN after submission, CVV after submission, any card data in logs |
| Merchant backend | Gateway or network token ID, last 4 digits, brand, expiry, BIN-derived country | PAN, CVV |
| Gateway vault | Encrypted PAN, expiry, token mapping | CVV after authorization |
| Issuer | Everything about the account | — |

### A Saved-Card Record (Merchant Side)

| Field | Example |
| ----- | ------- |
| `customer_id` | `stu_381` |
| `token_id` | `tok_9fA2…` |
| `brand` | `visa` |
| `last4` | `1111` |
| `exp_month` / `exp_year` | `08` / `2029` |
| `fingerprint` | Gateway-provided hash identifying the same card across tokens |
| `mandate_id` | For recurring charges |

The **fingerprint** lets EduVerse notice "this card is already saved" without seeing the number.

### In Memory on the Device

* **JVM / Android:** a `String` is immutable and stays in memory until garbage-collected; it may also be copied by text widgets. That's one reason gateway SDKs keep card input inside their own views and send it straight to the vault, rather than handing the PAN to app code.
* **Swift / iOS:** `String` is a value type, but copies can still live in memory until released. Use the gateway's UI components, and never pass card data to analytics or crash reporting.
* **Dart VM:** strings are immutable heap objects; the same caution applies.
* **React Native:** text from a `TextInput` lives in both the native view and the JS heap (Hermes). Card fields provided by a native gateway SDK keep the PAN out of the JS heap entirely.

> **Real hardware caveat:** Apple Pay and Google Pay store device tokens in secure hardware or protected environments managed by the OS. Apps never see the token's keys; they receive only an encrypted payment payload to pass to the gateway.

---

## 6. Step-by-Step Execution

The parent pays ₹4,800 with a new card, saves it, and next month a subscription renews.

**Step 1 — card entry.** EduVerse's checkout shows PayFlow's SDK card fields. The parent types `4111 1111 1111 1111`, expiry and CVV. The SDK runs the **Luhn check** locally and passes; it reads the BIN `411111` and shows a Visa logo.

**Step 2 — vault.** The SDK sends the card directly to PayFlow's vault over TLS and receives `tok_9fA2`. EduVerse's app and backend never see the PAN. The SDK discards the CVV after it's used for this authorization.

**Step 3 — order and confirm.** EduVerse's backend has already created order `ord_5512` for 480,000 paise ([Payment Gateway §4](../payment-gateway/README.md#4-internal-working)). The SDK confirms the attempt with `tok_9fA2` and "save card for future payments" consent.

**Step 4 — 3-D Secure.** PayFlow's 3DS server sends an authentication request with device data from the SDK. The Directory Server routes it to the issuer's ACS, which decides on a **challenge**: the parent's banking app asks them to approve ₹4,800 at EduVerse. They approve; the ACS returns "authenticated" with an authentication value.

**Step 5 — authorization.** PayFlow sends the authorization through acquirer A and the network to the issuer, including the 3DS result. The issuer approves and places a hold of ₹4,800, returning approval code and reference.

**Step 6 — capture.** Because the course is digital, PayFlow captures immediately. The order is paid; a webhook unlocks the course.

**Step 7 — network token.** With the parent's consent, PayFlow requests a **network token** for EduVerse. EduVerse stores only `{token: tok_9fA2, brand: visa, last4: 1111, exp: 08/2029}`.

**Step 8 — renewal (MIT).** A month later, EduVerse's backend charges the saved token for the subscription. PayFlow sends a **merchant-initiated** authorization with the network token, a fresh cryptogram and a reference to the original authenticated payment. No challenge is shown because the customer isn't present.

**Step 9 — reissue.** The bank reissues the card with a new number after the old one expires. Because EduVerse's saved card is a network token, the network updates its mapping and next month's renewal still succeeds. With a plain vault token holding the old PAN, it would have been declined as an expired card.

---

## 7. Validation and Processing Cost

### Luhn Check: O(n)

The Luhn check visits each of the *n* digits once, doing a constant amount of work per digit (one optional doubling, one optional subtraction, one addition). Card numbers have at most 19 digits, so in practice it's constant time — microseconds on any phone.

* **Best case:** an obviously invalid input (wrong length or non-digit) is rejected before the loop.
* **Worst case:** a full 19-digit number is processed in one pass.

### BIN Lookup: O(log m) or O(1)

A BIN table with *m* ranges can be searched by binary search over sorted ranges in O(log m) ([Binary Search](../../03-algorithms/01-binary-search/README.md)), or by a hash map keyed on fixed-length prefixes in O(1) average. Gateways do this server-side with the full table; apps often ship a tiny prefix table just to show a logo.

### End-to-End Latency

The cost that matters isn't computation, it's round trips:

| Phase | Approximate time |
| ----- | ---------------: |
| Luhn + BIN in the app | microseconds |
| Vault tokenization | one network round trip |
| 3DS frictionless | a few round trips, about a second or two |
| 3DS challenge | human time: seconds to minutes |
| Authorization through network to issuer | typically a second or two |

All values are rough orders of magnitude. The challenge step dominates, which is why issuers aim to approve low-risk payments frictionlessly.

---

## 8. Data Volume and Cost

### Fees

Card payments carry fees shared between parties. A simplified breakdown of what the merchant pays:

| Component | Paid to |
| --------- | ------- |
| Interchange | The issuer (set by network rules, sometimes capped by regulation) |
| Scheme / network fee | The card network |
| Acquirer / gateway margin | Acquirer and gateway |

Merchants usually see one combined rate. With an illustrative 1.8% rate on ₹4,800:

| Item | Paise |
| ---- | ----: |
| Charged to card | 480,000 |
| Fee (1.8%) | 8,640 |
| Merchant receives | 471,360 |

> **Note:** Rates differ by card type (debit, credit, premium, commercial), region and merchant category, and some markets regulate them. Treat all percentages in this chapter as illustrative.

### Partial Refund Arithmetic

If EduVerse refunds ₹1,200 of the ₹4,800 course, the remaining refundable amount is 480,000 − 120,000 = **360,000 paise**. Whether the gateway returns any part of its fee on refunds depends on the contract.

### Storage

Vaults hold encrypted PANs with keys in hardware security modules (HSMs). Merchants store only tokens and display data — a few hundred bytes per saved card.

---

## 9. Advantages and Risks

**Advantages of cards:**

* Accepted globally, across currencies.
* Strong consumer protection through disputes and chargebacks.
* Credit cards allow paying now and settling later.
* Mature tokenization: network and device tokens make saved cards safer than ever.
* Recurring payments work well with mandates and MIT flags.

**Risks:**

* **Card data leaks** — any system that sees the PAN expands PCI scope and breach impact.
* **Storing CVV** — prohibited after authorization, yet a classic mistake in logs and analytics.
* **Skipping 3DS where required** — declines, and liability for fraud stays with the merchant.
* **Treating MITs as CITs** (or the reverse) — declines and network rule violations.
* **Vault tokens without updates** — renewals fail after cards are reissued.
* **Chargeback blindness** — not handling dispute webhooks means losing disputes by default.
* **Capturing more than authorized**, or refunding more than captured.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

Luhn validation, brand detection from a tiny prefix table, and masking:

```kotlin
/** Returns true if [digits] passes the Luhn check. Expects only digits. */
fun luhnValid(digits: String): Boolean {
    if (digits.length !in 12..19 || digits.any { !it.isDigit() }) return false
    var sum = 0
    for ((i, ch) in digits.reversed().withIndex()) {
        var d = ch - '0'
        if (i % 2 == 1) {          // every second digit from the right
            d *= 2
            if (d > 9) d -= 9
        }
        sum += d
    }
    return sum % 10 == 0
}

enum class Brand { VISA, MASTERCARD, AMEX, UNKNOWN }

/** Display-only brand guess. Real routing uses the gateway's full BIN table. */
fun brandOf(digits: String): Brand {
    val two = digits.take(2).toIntOrNull() ?: return Brand.UNKNOWN
    val four = digits.take(4).toIntOrNull() ?: return Brand.UNKNOWN
    return when {
        digits.startsWith("4") -> Brand.VISA
        two in 51..55 || four in 2221..2720 -> Brand.MASTERCARD
        two == 34 || two == 37 -> Brand.AMEX
        else -> Brand.UNKNOWN
    }
}

/** Only the last four digits ever leave the card form. */
fun mask(digits: String): String = "•••• " + digits.takeLast(4)

fun main() {
    println(luhnValid("4111111111111111"))   // true
    println(luhnValid("4111111111111112"))   // false
    println(luhnValid("79927398713"))        // false
    println(brandOf("5500005555555559"))     // MASTERCARD
    println(brandOf("2223000048400011"))     // MASTERCARD
    println(mask("4111111111111111"))        // •••• 1111
}
```

What happens internally:

* `reversed()` creates a new string; `withIndex()` pairs each character with its position from the right, so `i % 2 == 1` selects every second digit. Each digit is processed once: O(n).
* `ch - '0'` subtracts character codes, turning `'7'` into `7` without parsing.
* `79927398713` fails here only because it's 11 digits — shorter than any card number this function accepts — even though its Luhn sum is 70. The length check runs first.
* `brandOf` covers a few well-known prefixes for display; it returns `UNKNOWN` for everything else rather than guessing. Production code never routes payments from a hard-coded table.
* `mask` keeps only the last four digits, the standard safe display.

---

## 11. Dart Example

Enforcing capture and refund limits on a card payment:

```dart
enum CardState { authorized, captured, voided, refunded }

class CardPayment {
  CardPayment(this.authorizedMinor);
  final int authorizedMinor;
  int capturedMinor = 0;
  int refundedMinor = 0;
  CardState state = CardState.authorized;

  /// Captures up to the authorized amount, once.
  void capture(int amountMinor) {
    if (state != CardState.authorized) throw StateError('cannot capture in $state');
    if (amountMinor <= 0 || amountMinor > authorizedMinor) {
      throw ArgumentError('capture $amountMinor exceeds authorization $authorizedMinor');
    }
    capturedMinor = amountMinor;
    state = CardState.captured;
  }

  /// Releases the hold without moving money.
  void voidAuth() {
    if (state != CardState.authorized) throw StateError('cannot void in $state');
    state = CardState.voided;
  }

  /// Refunds part or all of the captured amount.
  void refund(int amountMinor) {
    if (state != CardState.captured && state != CardState.refunded) {
      throw StateError('cannot refund in $state');
    }
    if (amountMinor <= 0 || refundedMinor + amountMinor > capturedMinor) {
      throw ArgumentError('refund would exceed captured amount');
    }
    refundedMinor += amountMinor;
    state = CardState.refunded;
  }

  int get refundableMinor => capturedMinor - refundedMinor;
}

void main() {
  final p = CardPayment(480000); // ₹4,800 authorized
  p.capture(480000);
  p.refund(120000); // ₹1,200 partial refund
  print(p.refundableMinor); // 360000
  try {
    p.refund(400000);
  } on ArgumentError catch (e) {
    print(e.message); // refund would exceed captured amount
  }
  final q = CardPayment(250000);
  q.voidAuth();
  try {
    q.capture(250000);
  } on StateError catch (e) {
    print(e.message); // cannot capture in CardState.voided
  }
}
```

What happens internally:

* Amounts are `int` paise, so arithmetic is exact. Dart `int`s are 64-bit on native platforms, far larger than any payment.
* Each operation checks the current state first, so illegal sequences (capture after void) throw instead of silently corrupting data.
* `refundedMinor` accumulates across partial refunds, enforcing Σ refunds ≤ captured.
* On a server, these checks run in a transaction with a row lock on the payment, so two concurrent refund requests can't both pass the limit check.

---

## 12. Android Example

A card-number field that formats as the user types, validates with Luhn and blocks screenshots:

```kotlin
import android.app.Activity
import android.os.Bundle
import android.text.Editable
import android.text.InputType
import android.text.TextWatcher
import android.view.View
import android.view.WindowManager
import android.widget.EditText

/** Formats input as groups of four and reports validity. Card data never leaves this class. */
class CardNumberWatcher(
    private val field: EditText,
    private val onValidity: (Boolean) -> Unit,
) : TextWatcher {
    private var editing = false

    override fun beforeTextChanged(s: CharSequence?, start: Int, count: Int, after: Int) = Unit
    override fun onTextChanged(s: CharSequence?, start: Int, before: Int, count: Int) = Unit

    override fun afterTextChanged(s: Editable?) {
        if (editing || s == null) return
        editing = true
        val digits = s.filter { it.isDigit() }.take(19).toString()
        val grouped = digits.chunked(4).joinToString(" ")
        if (grouped != s.toString()) {
            s.replace(0, s.length, grouped)
        }
        editing = false
        onValidity(luhnValid(digits))
    }
}

class CardEntryActivity : Activity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        // Keep card entry out of screenshots and the recent-apps thumbnail.
        window.setFlags(WindowManager.LayoutParams.FLAG_SECURE, WindowManager.LayoutParams.FLAG_SECURE)

        val field = EditText(this).apply {
            inputType = InputType.TYPE_CLASS_NUMBER
            setAutofillHints(View.AUTOFILL_HINT_CREDIT_CARD_NUMBER)
            isSaveEnabled = false // don't persist the number into saved instance state
        }
        field.addTextChangedListener(CardNumberWatcher(field) { valid -> field.error = if (valid) null else "Check the number" })
        setContentView(field)
    }
}

fun luhnValid(digits: String): Boolean {
    if (digits.length !in 12..19) return false
    var sum = 0
    digits.reversed().forEachIndexed { i, ch ->
        var d = ch - '0'
        if (i % 2 == 1) { d *= 2; if (d > 9) d -= 9 }
        sum += d
    }
    return sum % 10 == 0
}
```

What happens internally:

* `afterTextChanged` runs on the main thread after every keystroke. Replacing the text triggers the watcher again, so the `editing` flag stops infinite recursion.
* `FLAG_SECURE` tells the window manager not to include this window in screenshots, screen recordings or the recent-apps thumbnail.
* `AUTOFILL_HINT_CREDIT_CARD_NUMBER` lets the Android Autofill framework offer saved cards from the user's autofill provider, so the user may not need to type at all.
* `isSaveEnabled = false` stops the `EditText` from writing its text into the saved instance state `Bundle`, which can be persisted to disk when the process is killed.
* This shows how a gateway SDK builds its fields. In a production app, use the gateway's SDK card fields, which also send the number straight to the vault so app code never holds it.

---

## 13. Flutter Example

A `TextInputFormatter` that groups card digits, with autofill support:

```dart
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

/// Keeps only digits (max 19) and inserts a space after every fourth digit.
class CardNumberFormatter extends TextInputFormatter {
  @override
  TextEditingValue formatEditUpdate(TextEditingValue oldValue, TextEditingValue newValue) {
    final digits = newValue.text.replaceAll(RegExp(r'\D'), '');
    final capped = digits.length > 19 ? digits.substring(0, 19) : digits;
    final buffer = StringBuffer();
    for (var i = 0; i < capped.length; i++) {
      if (i > 0 && i % 4 == 0) buffer.write(' ');
      buffer.write(capped[i]);
    }
    final text = buffer.toString();
    return TextEditingValue(text: text, selection: TextSelection.collapsed(offset: text.length));
  }
}

class CardNumberField extends StatelessWidget {
  const CardNumberField({super.key, required this.onChanged});
  final ValueChanged<String> onChanged; // receives digits only

  @override
  Widget build(BuildContext context) {
    return AutofillGroup(
      child: TextField(
        keyboardType: TextInputType.number,
        autofillHints: const [AutofillHints.creditCardNumber],
        inputFormatters: [CardNumberFormatter()],
        enableSuggestions: false,
        autocorrect: false,
        decoration: const InputDecoration(labelText: 'Card number'),
        onChanged: (text) => onChanged(text.replaceAll(' ', '')),
      ),
    );
  }
}
```

What happens internally:

* Every edit passes through `formatEditUpdate` before the field updates. The formatter strips non-digits, caps the length and rebuilds the grouped string, then puts the cursor at the end.
* `autofillHints` maps to the platform autofill services on Android and iOS, so saved cards can be filled by the OS.
* `enableSuggestions: false` and `autocorrect: false` stop the keyboard from learning the number as a word.
* Like the Android example, this demonstrates the mechanics. Flutter gateway SDKs typically render native card fields, so the number never enters the Dart heap.

---

## 14. iOS Example

A card field configured for autofill that hides its contents when the app goes to the background:

```swift
import UIKit

/// Card-number field: AutoFill-enabled, no autocorrect, masked in the app switcher.
final class CardNumberField: UITextField, UITextFieldDelegate {
    private var observers: [NSObjectProtocol] = []

    override init(frame: CGRect) {
        super.init(frame: frame)
        textContentType = .creditCardNumber
        keyboardType = .numberPad
        autocorrectionType = .no
        spellCheckingType = .no
        delegate = self

        let center = NotificationCenter.default
        observers.append(center.addObserver(forName: UIApplication.willResignActiveNotification,
                                            object: nil, queue: .main) { [weak self] _ in
            self?.isSecureTextEntry = true   // masked in the app-switcher snapshot
        })
        observers.append(center.addObserver(forName: UIApplication.didBecomeActiveNotification,
                                            object: nil, queue: .main) { [weak self] _ in
            self?.isSecureTextEntry = false
        })
    }

    required init?(coder: NSCoder) { fatalError("not used") }

    deinit {
        observers.forEach(NotificationCenter.default.removeObserver)
    }

    /// Allows digits only, up to 19.
    func textField(_ textField: UITextField, shouldChangeCharactersIn range: NSRange,
                   replacementString string: String) -> Bool {
        guard string.allSatisfy(\.isNumber) else { return false }
        let current = textField.text ?? ""
        guard let r = Range(range, in: current) else { return false }
        return current.replacingCharacters(in: r, with: string).count <= 19
    }
}
```

What happens internally:

* `textContentType = .creditCardNumber` lets iOS offer saved cards from AutoFill above the keyboard.
* Before the app moves to the background, iOS takes a snapshot for the app switcher. Switching to secure entry on `willResignActive` means the snapshot shows dots, not the number.
* The notification closures capture `self` weakly, and the observers are removed in `deinit`, so the field doesn't leak (block-based observers are retained by `NotificationCenter` until removed).
* The delegate method rejects non-digits and caps length before the text changes.
* For real payments, use Apple Pay where possible (the app receives an encrypted token, never the PAN — see [Payment System §14](../../08-system-design/payment-system/README.md#14-ios-example)) or the gateway's card component.

---

## 15. React Native Example

A card form that formats input and clears the CVV when the app goes to the background:

```tsx
import { useEffect, useState } from 'react';
import { AppState, TextInput, View } from 'react-native';

export function formatCardNumber(input: string): string {
  const digits = input.replace(/\D/g, '').slice(0, 19);
  return digits.replace(/(\d{4})(?=\d)/g, '$1 ');
}

export function CardForm({ onSubmit }: { onSubmit: (pan: string, cvv: string) => void }) {
  const [pan, setPan] = useState('');
  const [cvv, setCvv] = useState('');

  useEffect(() => {
    const sub = AppState.addEventListener('change', (state) => {
      if (state !== 'active') setCvv(''); // never keep the CVV around in the background
    });
    return () => sub.remove();
  }, []);

  return (
    <View>
      <TextInput
        value={pan}
        onChangeText={(t) => setPan(formatCardNumber(t))}
        keyboardType="number-pad"
        autoComplete="cc-number"
        textContentType="creditCardNumber"
        autoCorrect={false}
        placeholder="Card number"
      />
      <TextInput
        value={cvv}
        onChangeText={(t) => setCvv(t.replace(/\D/g, '').slice(0, 4))}
        keyboardType="number-pad"
        autoComplete="cc-csc"
        secureTextEntry
        placeholder="CVV"
        onSubmitEditing={() => onSubmit(pan.replace(/ /g, ''), cvv)}
      />
    </View>
  );
}
```

What happens internally:

* Each keystroke crosses from the native `TextInput` into the JS runtime, where `formatCardNumber` reformats it and React re-renders with the new value. The PAN therefore exists in both the native view and the **JS heap** (Hermes), where it stays until garbage-collected.
* That's why production apps use a gateway's **native** card component: the PAN stays in native memory and goes straight to the vault, and JavaScript receives only a token.
* The `AppState` listener clears the CVV when the app leaves the foreground; the effect's cleanup removes the listener when the form unmounts.
* `autoComplete` (Android) and `textContentType` (iOS) enable OS autofill for saved cards.

---

## 16. FinTech Example

### PayFlow's Card Pipeline

| Stage | PayFlow design |
| ----- | -------------- |
| Collection | SDK card fields and hosted pages post directly to the vault |
| Vault | PAN encrypted with keys in HSMs; tokens returned; CVV discarded after authorization |
| BIN intelligence | Full BIN table for brand, type, country and routing hints |
| Authentication | 3DS server integrated with networks' directory servers; native 3DS SDK in mobile SDKs |
| Authorization | Connectors to several acquirers; MIT/CIT flags set from the order type |
| Tokens | Network tokens requested on save with consent; vault tokens as fallback |
| Lifecycle | Capture, void, partial capture, refunds with limits enforced in the ledger |
| Disputes | Chargeback webhooks to merchants with deadlines and evidence upload |

### Ledger Entries for a Card Payment

For the ₹4,800 course with an illustrative 1.8% fee, at capture:

| Account | Debit | Credit |
| ------- | ----: | -----: |
| card_receivable:acquirer_a | 480,000 | |
| merchant_payable:eduverse | | 471,360 |
| fee_revenue | | 8,640 |

When the acquirer settles, `card_receivable` is cleared against the bank account. A chargeback posts new entries moving the disputed amount out of `merchant_payable` (or into a merchant receivable if already paid out). Volume 8's [Payment System](../../08-system-design/payment-system/README.md#5-payment-representation) explains the ledger model.

---

## 17. EdTech Example

| EduVerse scenario | Card design |
| ----------------- | ----------- |
| Parent pays on a shared family tablet | Never save cards by default; ask for consent each time; show only last 4 |
| Monthly subscription | First payment authenticated with 3DS and mandate consent; renewals as MITs |
| Card expires mid-course | Network tokens keep renewals working; otherwise email the parent before renewal |
| Free trial | A small authorization or a zero-amount verification where supported, then void; follow network rules for trials |
| Refund for a cancelled course | Partial refund for unused months, never exceeding captured |
| Chargeback ("I didn't buy this") | Evidence: 3DS result, login history, course access logs |

---

## 18. AI Example

* **Fraud scoring before authorization.** Models score card attempts using device, velocity and BIN features ([Fraud Detection](../fraud-detection/README.md)). Their output can also be sent as risk data in 3DS requests, helping issuers approve low-risk payments frictionlessly.
* **Card OCR.** On-device ML can read the card number from the camera to save typing. It must run entirely on the device, never upload images, and pass the result straight into the gateway's secure fields.
* **Dispute assistance.** A language model can draft chargeback evidence from order, delivery and access logs — after removing card data and personal details, and with a human reviewing before submission.
* **Agents and cards.** An AI agent should never see a PAN or CVV. It can trigger a payment using a saved token through the merchant's server, within user-approved limits, with explicit confirmation.

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Stripe** | If designing a card SDK for developers, you would collect card data in your own UI components so merchants stay in the smallest PCI scope. |
| **Adyen** | If designing a global card platform, you would request network tokens by default and fall back to vault tokens where unavailable. |
| **Razorpay** | If designing saved cards for Indian merchants, you would build card-on-file tokenization into checkout with explicit customer consent. |
| **Juspay** | If designing a checkout SDK across many gateways, you would render 3DS challenges natively in the app for a consistent experience. |
| **Cashfree** | If designing subscription billing on cards, you would track mandates, pre-debit notifications and MIT flags as first-class objects. |
| **PhonePe** | If designing card payments inside a wallet app, you would store device tokens in the platform's secure wallet rather than in the app. |

---

## 20. Architecture Insight

A Staff Engineer designs card systems around one question: **which boxes ever see a PAN?** Every box that does is expensive forever.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Card entry | Gateway SDK / hosted fields — small scope | Own UI posting to own servers — full scope |
| Saved cards | Network tokens — survive reissue, cryptograms | Vault tokens — simpler, break on reissue |
| 3DS | Native SDK — better UX | Web redirect — simpler, more drop-off |
| Capture | Immediate — simple for digital goods | Delayed — needed for shipping, but holds expire |
| Authentication | Request exemptions — less friction | Always challenge — more drop-off, more liability protection |

How experienced teams apply this:

* **PAN-free apps and backends**, enforced by log scrubbing and data-loss checks.
* **Network tokens by default** for saved cards.
* **CIT/MIT flags set from business logic**, not by the client.
* **Limits in the ledger**: capture ≤ auth, refunds ≤ capture.
* **Dispute pipelines** with deadlines tracked like incidents.

Experienced engineers ask:

> "If our entire database leaked tomorrow, would a single card be usable?"

---

## 21. Design Decision Lab

**Scenario:** EduVerse wants one-tap repeat purchases and monthly subscriptions. A backend engineer proposes storing card numbers encrypted with AES in EduVerse's own database, so EduVerse can switch gateways freely. Another proposes keeping only gateway or network tokens.

**Should the team:**

* **Option A** — Store encrypted PANs in EduVerse's database?
* **Option B** — Let the gateway vault hold the card, request network tokens, and store only the token, brand, last 4 digits and expiry?

<!-- diagram: diagrams/13-storage-decision.mmd -->
```mermaid
flowchart TB
    Start["EduVerse wants<br/>one-tap repeat purchases"] --> A
    Start --> B
    subgraph A["Option A — store encrypted PANs<br/>in EduVerse's database"]
        A1["full control"] --> A2["full PCI scope · breach risk ·<br/>may break local rules"]
    end
    subgraph B["Option B — gateway vault +<br/>network tokens"]
        B1["EduVerse keeps token<br/>+ last 4 digits"] --> B2["tiny scope · survives<br/>card reissue"]
    end
    A ~~~ B
    B --> Pick["Choose B"]
```

**Discussion:** Option A puts EduVerse's servers, network, key management and staff into full PCI DSS scope. Encryption helps only if the keys are managed perfectly; a breach of the application server that can decrypt is a breach of every card. In markets such as India, merchants storing full card numbers may also conflict with regulation. And saved PANs still fail when cards are reissued.

Option B keeps EduVerse almost entirely out of scope. Network tokens work only for EduVerse, need a fresh cryptogram for each payment and are updated by the network when the card is reissued, so renewals keep working. The gateway-switching concern is real but smaller: network tokens and vault migration services between gateways exist, and contracts can require portability.

Production systems choose **Option B**.

---

## Further Study

| Resource | Description |
| -------- | ----------- |
| [Interview Questions](./interview.md) | 18 questions with model answers |
| [Homework](./homework.md) | 5 exercises with solutions |
| [Revision Sheet](./revision.md) | One-page concept summary |
| [Cheat Sheet](./cheatsheet.md) | Quick-reference tables |
| PCI Security Standards Council | Current PCI DSS text and SAQ guidance |
| EMVCo | EMV 3-D Secure and payment tokenisation specifications |
| [Payment Gateway](../payment-gateway/README.md) | Orders, attempts, connectors and next actions |

---

## Chapter Summary

* Card payments connect cardholder, merchant, acquirer and issuer through a card network, with gateways in front of acquirers.
* A PAN is a BIN, an account number and a Luhn check digit; Luhn catches typos, not fraud.
* Money moves in steps: authorize (hold), capture, clearing, settlement; voids, refunds and chargebacks follow their own rules.
* EMV 3-D Secure lets issuers authenticate cardholders, frictionlessly when risk is low, with a challenge otherwise.
* Gateway, network and device tokens replace PANs; network and device tokens use one-time cryptograms and survive card reissue.
* PCI DSS scope is decided by where the card number is typed; keep apps and backends PAN-free and never store CVVs.
* Saved cards need consent, CIT/MIT flags and mandates; chargebacks need evidence pipelines.

**Next chapters:** [UPI](../upi/README.md) · [Idempotency](../idempotency/README.md) · [Fraud Detection](../fraud-detection/README.md)
