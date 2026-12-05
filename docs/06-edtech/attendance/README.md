# Attendance

> **Volume 6 – EdTech**
>
> *"Attendance is the simplest record in a school — until you need it to be fast, offline, honest and private all at once."*

---

## 1. Introduction

At 09:40 the bell rings for period 2. Asha opens the EduVerse teacher app for section 8-B. There are 38 students, and the school's Wi-Fi is down again. She has about a minute before the lesson must start.

Across town, a college lecturer faces 120 students in a hall. Calling 120 names would take ten minutes of every lecture.

Both need the same outcome:

* A **correct record** of who was present, absent, late or excused.
* **Corrections** that are possible but traceable — "Ravi arrived at 09:55" shouldn't erase the fact that he was first marked absent.
* **Parents told** when a child is absent, quickly but without false alarms.
* **Reports**: percentages, eligibility thresholds, trends.

That is the **attendance** domain. It looks like a checkbox per student, but it combines offline capture, proof of presence, event history, notifications and sensitive data about children.

<!-- diagram: diagrams/01-scenario.mmd -->
```mermaid
flowchart TB
    T["teacher · 8-B<br/>roll call in 60 seconds"] --> A["attendance service"]
    C["college lecture · 120 students<br/>self check-in"] --> A
    A --> P["parent notified<br/>of absence"]
    A --> R["percentage and<br/>eligibility reports"]
```

### Learning Objectives

After completing this chapter, you will be able to:

* Compare attendance capture methods: roll call, rotating QR, BLE, geofencing and biometrics.
* Model attendance as an append-only event log with a "latest event" view.
* Design an offline-first roll call for teachers.
* Build and verify rotating QR codes with HMAC and time windows.
* Compute attendance percentages and "classes needed" with exact formulas.
* Design absence notifications that avoid false alarms.
* Explain the privacy limits of biometric and location-based attendance, especially for minors.

---

## 2. Why Was Digital Attendance Invented?

### The Paper Register

For generations, attendance lived in a paper register: one row per student, one column per day, ticks and crosses. It worked offline and was fast for a practised teacher. But totals were calculated by hand, parents learned about absences days later, and nobody could check the register without walking to the classroom.

### Spreadsheets and Desktop Software

Schools moved registers into spreadsheets and office software. Totals became automatic, but entry still happened at a desk, often hours after the lesson, from memory or from the paper register.

### Mobile Capture

Phones and tablets let teachers mark attendance **in the room, at the moment**. Self check-in methods for older students — QR codes, Bluetooth beacons, Wi-Fi presence — appeared for large lectures where calling names was impractical.

### Why Earlier Approaches Failed

* **Late entry** — marking from memory at the end of the day creates errors.
* **Silent edits** — overwriting a mark loses the history needed to resolve disputes.
* **Static QR codes** — a photo of the code shared in a group chat lets absent students check in.
* **Online-only apps** — a dead Wi-Fi network means no attendance at all.

> **Clarification:** Attendance often has consequences: exam eligibility, scholarships, legal reporting of absence for minors. That's why correctness and an audit trail matter more than they first appear to.

---

## 3. Problem Statement

> **How do we capture who is present quickly and honestly, keep a traceable history of every change, work without a network, and inform the right people without false alarms or excessive data collection?**

### EduVerse

* Schools: teachers mark class attendance on a phone or tablet, often offline.
* Colleges: lecturers use self check-in for large halls.
* Parents: receive absence messages; see percentages.
* Administrators: report attendance and eligibility (for example, an illustrative 75% minimum for exams).

### PayFlow

Attendance borrows two ideas that PayFlow uses daily:

* **Time-based one-time codes** — like payment OTPs, rotating QR codes are short-lived codes derived from a secret and the current time.
* **Append-only records with corrections** — like a ledger, attendance never edits history; it adds correcting entries.

### Engineering Challenge

| Requirement | Why it is hard |
| ----------- | -------------- |
| Roll call in about a minute | 38 taps is too many; defaults matter |
| Works offline | School networks fail; marks must survive app kills |
| Proof of presence | Self check-in invites proxy attendance |
| Traceable corrections | Disputes need "who changed what, when, why" |
| Timely, accurate parent alerts | Early messages cause false alarms; late ones are useless |
| Privacy | Location and biometrics of children are highly sensitive |

Engineers must decide:

* Which capture method fits each age group and setting?
* How are marks stored so corrections don't destroy history?
* How do offline marks get trusted when they arrive hours later?
* When exactly does a parent get notified?

---

## 4. Internal Working

### Capture Methods

<!-- diagram: diagrams/02-methods.mmd -->
```mermaid
flowchart TB
    M["how is presence captured?"] --> R["teacher roll call<br/>trusted · works offline"]
    M --> Q["rotating QR<br/>fast for large rooms"]
    M --> B["BLE beacon<br/>hands-free · needs hardware"]
    R ~~~ G["geofence<br/>coarse · battery cost"]
    Q ~~~ F["face recognition<br/>high privacy risk"]
    M --> G
    M --> F
```

| Method | Speed | Proof of presence | Offline | Privacy risk | Fits |
| ------ | ----- | ----------------- | ------- | ------------ | ---- |
| Teacher roll call | ~1 min with defaults | Teacher's judgement | Yes | Low | Schools, small classes |
| Rotating QR | Seconds per student | Medium (code must be seen live) | Partly | Low | Colleges, large halls |
| BLE beacon | Hands-free | Medium | Partly | Medium (Bluetooth scanning) | Campuses with hardware |
| Geofence | Hands-free | Low (coarse, spoofable) | No | High (location) | Field trips, rarely class |
| Face recognition | Fast | High in theory | Depends | Very high (biometrics) | Avoid for minors |

> **Note:** Biometric data (faces, fingerprints) is treated as especially sensitive under many laws, and children's biometric data even more so. For schools, prefer methods that need no biometrics and no location tracking. If a client insists, require explicit legal review, opt-in consent, an alternative method, and strict retention.

### Attendance as Events

The naive model stores one row per `(session, student)` with a status, and updates it. The better model stores **events**: every mark or change is a new row. The current status is the **latest event per student**, ordered by server sequence.

<!-- diagram: diagrams/03-data-model.mmd -->
```mermaid
flowchart TB
    S["session<br/>8-B · Science · Mon P2"] --> E1["event 1 · Ravi · absent<br/>by Asha 09:42"]
    S --> E2["event 2 · Ravi · late<br/>by Asha 09:55"]
    S --> E3["event 3 · Meera · present"]
    E1 --> V["current view: latest<br/>event per student"]
    E2 --> V
    E3 --> V
```

Corrections add events with a reason:

<!-- diagram: diagrams/04-status-corrections.mmd -->
```mermaid
flowchart TB
    P["present"] -->|"teacher fixes mistake"| A["absent"]
    A -->|"arrives late"| L["late"]
    A -->|"note from guardian"| X["excused"]
    L --> AU["every change keeps<br/>who · when · reason"]
    X --> AU
```

This is the same idea as an accounting ledger: you never erase an entry, you add a correcting one. It makes disputes resolvable ("the app shows Ravi was marked absent at 09:42 and changed to late at 09:55 by Asha").

### Offline Roll Call

The teacher's app caches today's rosters each morning. Marking writes events and an outbox row in one transaction, exactly as in [Offline Sync](../../08-system-design/offline-sync/README.md).

<!-- diagram: diagrams/05-roll-call-offline.mmd -->
```mermaid
flowchart TB
    O["open session<br/>roster cached"] --> D["default: all present"]
    D --> T["tap absentees"]
    T --> S["save locally<br/>events + outbox"]
    S --> N{"network?"}
    N -->|"yes"| U["push now"]
    N -->|"no"| W["push when online"]
```

The **all-present default** is the most important UX decision. In most classes almost everyone is present, so the teacher taps only the absentees: 3 taps instead of 38.

> **Clarification:** "All present" must be an explicit action ("Mark all present, then tap absentees") or the session must be explicitly submitted. Otherwise an unopened session would silently count as full attendance.

### Rotating QR Check-In

For large lectures, the lecturer's device displays a QR code that changes every 15 seconds. Students scan it in the logged-in EduVerse app.

<!-- diagram: diagrams/06-qr-flow.mmd -->
```mermaid
flowchart TB
    L["lecturer device<br/>shows QR · new every 15 s"] --> S["student app scans"]
    S --> P["POST check-in<br/>sessionId · window · code"]
    P --> V["server verifies<br/>HMAC and time window"]
    V --> OK["present"]
    V --> NO["rejected · expired<br/>or wrong code"]
```

The code is derived like a **TOTP** (time-based one-time password, RFC 6238):

<!-- diagram: diagrams/07-token-computation.mmd -->
```mermaid
flowchart TB
    T["server time t"] --> W["window = floor of t ÷ 15"]
    W --> M["message = sessionId:window"]
    K["session secret"] --> H["HMAC-SHA256"]
    M --> H
    H --> C["first 4 bytes → int<br/>mod 1,000,000 → code"]
```

* **HMAC** (hash-based message authentication code) combines a secret key with a message so that only someone holding the key can produce the right output.
* The **window** is the current time divided into 15-second slots.
* Anyone without the secret can't predict the next code, and an old code stops working after its window passes.

The server accepts the current window and the previous one, to allow for scanning and network delay:

<!-- diagram: diagrams/08-token-validation.mmd -->
```mermaid
flowchart TB
    R["check-in arrives<br/>window w, code c"] --> N["server window = n"]
    N --> A{"w is n or n − 1?"}
    A -->|"no"| X["reject · expired"]
    A -->|"yes"| H{"c equals HMAC code<br/>for window w?"}
    H -->|"no"| X2["reject · invalid"]
    H -->|"yes"| D{"already checked in?"}
    D -->|"yes"| I["idempotent · ok"]
    D -->|"no"| P["record present"]
```

> **Real hardware caveat:** A rotating code proves the student's app saw the code **recently**, not that the student is in the room. A friend in the hall can still stream the screen to someone outside. Rotating QR raises the cost of cheating; it doesn't eliminate it. Combine it with occasional head counts.

---

## 5. Attendance Data Representation

| Table | Key columns |
| ----- | ----------- |
| `attendance_session` | `id`, `section_id`, `subject_id`, `teacher_id`, `date`, `period`, `state` (open, finalised), `method` |
| `attendance_event` | `event_id` (client UUID), `session_id`, `student_id`, `status`, `actor_id`, `reason`, `device_time`, `server_seq`, `received_at` |
| `attendance_current` | `session_id`, `student_id`, `status` — a derived view or table |
| `qr_session_secret` | `session_id`, `secret` (random bytes), `expires_at` |
| `attendance_summary` | `student_id`, `term`, `held`, `present`, `late`, `excused` — precomputed for reports |

**Status values:** `present`, `absent`, `late`, `excused`. Policies decide how each counts. A common illustrative rule: late counts as present for percentage but is reported separately; excused sessions are removed from the "held" count.

**Two timestamps:** `device_time` (when the teacher tapped, as the device believed) and `received_at` (when the server got it). Ordering uses `server_seq`, never device time — see [Offline Sync](../../08-system-design/offline-sync/README.md#4-internal-working) for why device clocks can't be trusted.

**Summaries are derived.** Reports read `attendance_summary`, which a worker updates incrementally when events arrive. Recomputing percentages from raw events for every report would cost O(events) each time.

> **Runtime caveat:** On the teacher's phone, the roster for a class of 40 is tiny. Hold it as an in-memory map from student ID to status; the JVM, Dart VM and Hermes all handle this trivially. The cost to watch is not memory but **re-rendering**: update only the changed row when a status is tapped.

---

## 6. Step-by-Step Execution

### Part A — A Rotating QR Check-In

The lecturer's device holds the session secret for `sess-881` (fetched when the session opened). The time is epoch second 1,796,000,000.

**Step 1: Compute the window.** 1,796,000,000 ÷ 15 = 119,733,333 remainder 5. So window 119,733,333 began 5 seconds ago and lasts 10 more seconds.

**Step 2: Compute the code.** HMAC-SHA256 of `sess-881:119733333` with the session secret, first 4 bytes as a positive integer, modulo 1,000,000 → **753790**. The QR encodes `{session: sess-881, window: 119733333, code: 753790}`.

**Step 3: A student scans at +4 s.** Server time 1,796,000,004 is still window 119,733,333. The window matches, the code matches → **accepted**, event `present` recorded.

**Step 4: A slow scan at +20 s.** The server is now in window 119,733,334. The scanned window is the previous one, which is allowed → **accepted**.

**Step 5: A screenshot shared in a chat, used at +40 s.** The server is in window 119,733,336. The scanned window is 3 behind → **expired**.

**Step 6: A guessed code.** A student types `123456` for the current window → **invalid**. The chance of guessing right is 1 in 1,000,000 per try, and the server rate-limits attempts.

### Part B — Percentage and Classes Needed

Ravi has attended **27** of **40** classes held this term: 27 ÷ 40 = **67.5%**. The illustrative threshold is **75%**.

**Step 7: How many consecutive classes must he attend?** We need the smallest whole number x such that:

```text
(27 + x) / (40 + x) ≥ 0.75
27 + x ≥ 0.75 × (40 + x) = 30 + 0.75x
0.25x ≥ 3
x ≥ 12
```

**Step 8: Check.** (27 + 12) ÷ (40 + 12) = 39 ÷ 52 = 75% exactly.

<!-- diagram: diagrams/09-percentage-math.mmd -->
```mermaid
flowchart TB
    P["attended p = 27<br/>held t = 40"] --> R["67.5% now"]
    R --> N["need p + x ÷ t + x ≥ 0.75"]
    N --> X["x ≥ 0.75t − p ÷ 0.25<br/>= 12 more classes"]
    X --> C["check: 39 ÷ 52 = 75%"]
```

**Step 9: The opposite question.** Meera has attended 33 of 40 (82.5%). How many classes can she miss and stay at 75%? The largest y with 33 ÷ (40 + y) ≥ 0.75 is y ≤ 33 ÷ 0.75 − 40 = 44 − 40 = **4**. Check: 33 ÷ 44 = 75%.

> **Note:** Showing "classes you can miss" can encourage students to skip right up to the limit. Many schools prefer to show only "classes needed to reach the minimum" for students below it.

---

## 7. Time Complexity

| Operation | Cost | Why |
| --------- | ---: | --- |
| Mark one student | O(1) | Insert one event and one outbox row |
| Roll call for a class of n | O(n) taps worst case, O(absentees) with all-present default | Each tapped student is one event |
| Current status per session | O(e) | Scan e events for the session, keep the latest per student (or read the derived table in O(n)) |
| Verify a QR check-in | O(1) | One HMAC over a short message, one lookup for duplicates |
| Percentage from summary | O(1) | Read precomputed counts |
| Percentage from raw events | O(events) | Must scan the term's events |
| Classes needed | O(1) | A closed-form formula, no loop |

**Why the formula is O(1):** a loop that tries x = 1, 2, 3, … until the percentage reaches the threshold does O(x) work. Solving the inequality algebraically gives x directly: x = ⌈(r·t − p) ÷ (1 − r)⌉.

**Best case:** the teacher taps "all present" and submits — one batch of n events in one transaction.

**Worst case:** a whole school's sessions finalise at the same minute (all classes start together), creating a burst of events and notifications. The server must absorb that spike; see [Scalability](../../08-system-design/scalability/README.md).

---

## 8. Space Complexity

| Data | Grows with | Illustrative size |
| ---- | ---------- | ----------------- |
| Events | Students × sessions × (1 + corrections) | 1,000 students × 8 periods × 200 days ≈ 1.6 million events a year per school (illustrative) |
| Current view | Students × sessions | One row per student per session |
| Summaries | Students × terms | Tiny |
| Teacher's device | Today's rosters + unsynced events | A few KB |
| QR secrets | Open sessions | 32 bytes each, deleted after the session |

Events are the large table. Partition by school and month, keep the current term hot, and archive older terms. Retention follows the school's records policy and local law.

---

## 9. Advantages and Risks

**Advantages of an event-based, offline-first design:**

* Roll call works without a network and survives app kills.
* Every change is traceable, so disputes have answers.
* Rotating QR makes large-lecture attendance fast and harder to fake.
* Precomputed summaries make reports instant.

**Risks:**

* **Silent "all present"** — unopened sessions counted as full attendance.
* **Trusting device time** — ordering marks by a wrong clock.
* **Static or long-lived codes** — screenshots shared in chats.
* **False alarms** — absence messages sent before the teacher corrects a mistake.
* **Surveillance creep** — collecting location or biometrics "because we can".
* **Excluding students** — methods that assume every child has a smartphone.
* **Punishing from signals** — treating proxy-detection heuristics as proof.

---

## Part II — Platform Examples

---

## 10. Kotlin Example

Generating and verifying rotating check-in codes on the JVM:

```kotlin
import javax.crypto.Mac
import javax.crypto.spec.SecretKeySpec

const val WINDOW_SECONDS = 15L

/** Six-digit code for [sessionId] in time window [window], derived with HMAC-SHA256. */
fun checkInCode(secret: ByteArray, sessionId: String, window: Long): String {
    val mac = Mac.getInstance("HmacSHA256").apply { init(SecretKeySpec(secret, "HmacSHA256")) }
    val digest = mac.doFinal("$sessionId:$window".toByteArray(Charsets.UTF_8))
    val value = ((digest[0].toInt() and 0x7f) shl 24) or
        ((digest[1].toInt() and 0xff) shl 16) or
        ((digest[2].toInt() and 0xff) shl 8) or
        (digest[3].toInt() and 0xff)
    return (value % 1_000_000).toString().padStart(6, '0')
}

enum class CheckIn { ACCEPTED, EXPIRED, INVALID }

/** Accepts the current window and the previous one, to allow for scan and network delay. */
fun verify(secret: ByteArray, sessionId: String, window: Long, code: String, nowEpochSeconds: Long): CheckIn {
    val current = nowEpochSeconds / WINDOW_SECONDS
    if (window != current && window != current - 1) return CheckIn.EXPIRED
    val expected = checkInCode(secret, sessionId, window)
    return if (java.security.MessageDigest.isEqual(expected.toByteArray(), code.toByteArray())) CheckIn.ACCEPTED else CheckIn.INVALID
}

fun main() {
    val secret = "demo-secret-for-sess-881".toByteArray()   // real secrets are random bytes from the server
    val shownAt = 1_796_000_000L                              // lecturer's screen, epoch seconds
    val window = shownAt / WINDOW_SECONDS
    val code = checkInCode(secret, "sess-881", window)
    println("window $window → code $code")
    println("next window → code ${checkInCode(secret, "sess-881", window + 1)}")

    println(verify(secret, "sess-881", window, code, shownAt + 4))    // scanned 4 s later
    println(verify(secret, "sess-881", window, code, shownAt + 20))   // one window later: still ok
    println(verify(secret, "sess-881", window, code, shownAt + 40))   // screenshot shared later
    println(verify(secret, "sess-881", window, "123456", shownAt + 4))
}
```

Output:

```text
window 119733333 → code 753790
next window → code 691344
ACCEPTED
ACCEPTED
EXPIRED
INVALID
```

What happens internally:

* `Mac.getInstance("HmacSHA256")` asks the JVM's security provider for an HMAC implementation; `doFinal` hashes the key-mixed message in two SHA-256 passes.
* The four bytes become a 31-bit positive integer (the top bit is masked with `0x7f`), the same "dynamic truncation" idea used by TOTP apps; `% 1_000_000` keeps six digits.
* `MessageDigest.isEqual` compares in constant time, so response timing doesn't leak how many leading digits matched.
* The server also stores accepted `(session, student)` pairs, so a second scan by the same student is an idempotent success, not a new event.

---

## 11. Dart Example

Attendance percentage, classes needed and classes that can be missed, using exact integer arithmetic:

```dart
/// Percentage with one decimal place, e.g. 67.5.
double percentage(int attended, int held) => held == 0 ? 0 : (attended * 1000 ~/ held) / 10;

/// Smallest x with (attended + x) / (held + x) >= num/den, for a threshold like 3/4.
int classesNeeded(int attended, int held, {int num = 3, int den = 4}) {
  // (a + x) * den >= num * (h + x)  →  x * (den - num) >= num * h - den * a
  final deficit = num * held - den * attended;
  if (deficit <= 0) return 0;
  final step = den - num;
  return (deficit + step - 1) ~/ step; // ceiling division
}

/// Largest y with attended / (held + y) >= num/den.
int classesCanMiss(int attended, int held, {int num = 3, int den = 4}) {
  final y = (den * attended - num * held) ~/ num;
  return y < 0 ? 0 : y;
}

void main() {
  print('Ravi:  ${percentage(27, 40)}%, needs ${classesNeeded(27, 40)} more');
  print('Meera: ${percentage(33, 40)}%, can miss ${classesCanMiss(33, 40)}');
  print('Check: ${percentage(27 + 12, 40 + 12)}% and ${percentage(33, 40 + 4)}%');
}
```

Output:

```text
Ravi:  67.5%, needs 12 more
Meera: 82.5%, can miss 4
Check: 75.0% and 75.0%
```

* Representing the threshold as the fraction 3/4 keeps the whole calculation in integers, so there's no floating-point edge case where 74.99999% fails a 75% rule.
* Ceiling division `(a + b − 1) ~/ b` rounds up without converting to `double`.
* For Ravi: deficit = 3 × 40 − 4 × 27 = 12, step = 1, so x = 12. For Meera: (4 × 33 − 3 × 40) ~/ 3 = 12 ~/ 3 = 4.
* The same functions run on the server for official reports; the app uses them only for instant feedback.

---

## 12. Android Example

A Compose roll-call screen with an all-present default, saving events and an outbox entry in one Room transaction:

```kotlin
import androidx.compose.foundation.clickable
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.Button
import androidx.compose.material3.ListItem
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.ui.Modifier
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import androidx.room.Dao
import androidx.room.Entity
import androidx.room.Insert
import androidx.room.PrimaryKey
import androidx.room.Transaction
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import java.util.UUID

enum class Status { PRESENT, ABSENT, LATE, EXCUSED }

@Entity
data class AttendanceEvent(
    @PrimaryKey val eventId: String,
    val sessionId: String,
    val studentId: String,
    val status: String,
    val deviceTimeMillis: Long,
)

@Entity
data class OutboxRow(@PrimaryKey val eventId: String, val createdAt: Long)

@Dao
interface AttendanceDao {
    @Insert suspend fun insertEvents(events: List<AttendanceEvent>)
    @Insert suspend fun insertOutbox(rows: List<OutboxRow>)

    /** Events and their outbox rows commit together or not at all. */
    @Transaction
    suspend fun saveRollCall(events: List<AttendanceEvent>) {
        insertEvents(events)
        insertOutbox(events.map { OutboxRow(it.eventId, it.deviceTimeMillis) })
    }
}

data class RosterRow(val studentId: String, val name: String, val status: Status)

class RollCallViewModel(private val dao: AttendanceDao, private val sessionId: String, roster: List<Pair<String, String>>) : ViewModel() {
    private val _rows = MutableStateFlow(roster.map { (id, name) -> RosterRow(id, name, Status.PRESENT) })
    val rows: StateFlow<List<RosterRow>> = _rows

    fun toggle(studentId: String) = _rows.update { list ->
        list.map { if (it.studentId == studentId) it.copy(status = if (it.status == Status.PRESENT) Status.ABSENT else Status.PRESENT) else it }
    }

    fun submit(onSaved: () -> Unit) = viewModelScope.launch {
        val now = System.currentTimeMillis()
        dao.saveRollCall(_rows.value.map { AttendanceEvent(UUID.randomUUID().toString(), sessionId, it.studentId, it.status.name, now) })
        onSaved()   // a sync worker pushes the outbox when the network is available
    }
}

@Composable
fun RollCallScreen(vm: RollCallViewModel, onDone: () -> Unit) {
    val rows by vm.rows.collectAsState()
    val absent = rows.count { it.status == Status.ABSENT }
    LazyColumn {
        item { Text("Everyone starts present. Tap absentees. Absent: $absent") }
        items(rows, key = { it.studentId }) { row ->
            ListItem(
                headlineContent = { Text(row.name) },
                supportingContent = { Text(row.status.name.lowercase()) },
                modifier = Modifier.clickable { vm.toggle(row.studentId) },
            )
        }
        item { Button(onClick = { vm.submit(onDone) }) { Text("Submit attendance") } }
    }
}
```

What happens internally:

* `items(rows, key = { it.studentId })` gives Compose a stable key per row, so toggling one student recomposes that row, not the whole list.
* `MutableStateFlow.update` applies the change atomically and emits a new immutable list; `collectAsState` turns it into Compose state.
* `@Transaction` on a DAO method with a body wraps both inserts in one SQLite transaction. If the app is killed mid-save, neither the events nor their outbox rows exist, so nothing is half-sent.
* Event IDs are client UUIDs, so retrying the push after a timeout is idempotent on the server.

---

## 13. Flutter Example

A roll-call list where tapping cycles a student's status:

```dart
import 'package:flutter/material.dart';

enum Mark { present, absent, late }

class RollCall extends ChangeNotifier {
  RollCall(List<String> names) : _marks = {for (final n in names) n: Mark.present};
  final Map<String, Mark> _marks;

  Iterable<MapEntry<String, Mark>> get entries => _marks.entries;
  int get absent => _marks.values.where((m) => m == Mark.absent).length;

  void cycle(String name) {
    final current = _marks[name];
    if (current == null) return;
    _marks[name] = Mark.values[(current.index + 1) % Mark.values.length];
    notifyListeners();
  }
}

class RollCallList extends StatelessWidget {
  const RollCallList({super.key, required this.rollCall});
  final RollCall rollCall;

  static const _icons = {
    Mark.present: Icons.check_circle,
    Mark.absent: Icons.cancel,
    Mark.late: Icons.schedule,
  };

  @override
  Widget build(BuildContext context) {
    return ListenableBuilder(
      listenable: rollCall,
      builder: (context, _) {
        final entries = rollCall.entries.toList();
        return Column(
          children: [
            Text('Absent: ${rollCall.absent}'),
            Expanded(
              child: ListView.builder(
                itemCount: entries.length,
                itemBuilder: (context, i) => ListTile(
                  leading: Icon(_icons[entries[i].value]),
                  title: Text(entries[i].key),
                  trailing: Text(entries[i].value.name),
                  onTap: () => rollCall.cycle(entries[i].key),
                ),
              ),
            ),
          ],
        );
      },
    );
  }
}
```

* A Dart map literal (`{...}`) is a `LinkedHashMap`, so roster order is preserved — students appear in roll-number order.
* Cycling present → absent → late covers the common cases in one tap target; "excused" is set later from a guardian's note, not during roll call.
* Status is shown as **text and icon**, not colour alone, so colour-blind teachers can read it.
* `ListView.builder` builds rows lazily; for a class of 40 that hardly matters, but the same widget serves a 120-student lecture list.

---

## 14. iOS Example

The lecturer's rotating QR display, computing the code with CryptoKit and rendering it with Core Image:

```swift
import SwiftUI
import CryptoKit
import CoreImage.CIFilterBuiltins

enum CheckInCode {
    static let windowSeconds: TimeInterval = 15

    static func window(at date: Date) -> Int64 {
        Int64(date.timeIntervalSince1970 / windowSeconds)
    }

    /// Same derivation as the server: HMAC-SHA256, first 4 bytes, mod 1,000,000.
    static func code(secret: SymmetricKey, sessionId: String, window: Int64) -> String {
        let mac = HMAC<SHA256>.authenticationCode(for: Data("\(sessionId):\(window)".utf8), using: secret)
        let b = Array(mac)
        let value = (UInt32(b[0] & 0x7f) << 24) | (UInt32(b[1]) << 16) | (UInt32(b[2]) << 8) | UInt32(b[3])
        return String(format: "%06d", value % 1_000_000)
    }
}

struct RotatingQRView: View {
    let sessionId: String
    let secret: SymmetricKey
    let serverOffset: TimeInterval          // server time − device time, measured at session start
    private let context = CIContext()

    private func qrImage(_ text: String) -> Image {
        let filter = CIFilter.qrCodeGenerator()
        filter.message = Data(text.utf8)
        guard let output = filter.outputImage?.transformed(by: CGAffineTransform(scaleX: 10, y: 10)),
              let cg = context.createCGImage(output, from: output.extent) else {
            return Image(systemName: "qrcode")
        }
        return Image(decorative: cg, scale: 1).interpolation(.none)
    }

    var body: some View {
        TimelineView(.periodic(from: .now, by: 1)) { timeline in
            let now = timeline.date.addingTimeInterval(serverOffset)
            let window = CheckInCode.window(at: now)
            let code = CheckInCode.code(secret: secret, sessionId: sessionId, window: window)
            VStack {
                qrImage("\(sessionId)|\(window)|\(code)")
                    .resizable()
                    .scaledToFit()
                Text("Changes in \(15 - Int(now.timeIntervalSince1970) % 15) s")
                    .monospacedDigit()
            }
        }
    }
}
```

* `TimelineView(.periodic(by: 1))` redraws every second so the countdown ticks; the QR content only changes when the window changes.
* `serverOffset` corrects the device clock. If the lecturer's iPad were a minute off, every code would be rejected; measuring the offset from a server response at session start avoids that.
* `SymmetricKey` keeps the secret in a CryptoKit type, and the secret only lives on the lecturer's device for this session. Students never receive it.
* `.interpolation(.none)` keeps the QR modules sharp when scaled up; blurred edges make codes harder to scan from the back of a hall.
* Run with the same secret and time as section 10, the code function returns the same `753790`, so the server and the display agree.

---

## 15. React Native Example

A hook that tracks the current 15-second window using a server clock offset, for a lecturer display or a countdown:

```tsx
import { useEffect, useState } from 'react';

const WINDOW_MS = 15_000;

export type WindowState = { window: number; secondsLeft: number; code: string | null };

/**
 * Re-renders every second; asks for a new code only when the window changes.
 * `serverOffsetMs` = server time − device time, measured when the session opened.
 */
export function useCheckInWindow(serverOffsetMs: number, codeFor: (window: number) => Promise<string>): WindowState {
  const [state, setState] = useState<WindowState>({ window: -1, secondsLeft: 0, code: null });

  useEffect(() => {
    let cancelled = false;
    let lastWindow = -1;

    const tick = () => {
      const now = Date.now() + serverOffsetMs;
      const window = Math.floor(now / WINDOW_MS);
      const secondsLeft = Math.ceil((WINDOW_MS - (now % WINDOW_MS)) / 1000);
      if (window !== lastWindow) {
        lastWindow = window;
        codeFor(window)
          .then((code) => { if (!cancelled) setState({ window, secondsLeft, code }); })
          .catch(() => { if (!cancelled) setState({ window, secondsLeft, code: null }); });
      } else {
        setState((s) => ({ ...s, secondsLeft }));
      }
    };

    tick();
    const id = setInterval(tick, 1000);
    return () => {
      cancelled = true;
      clearInterval(id);          // stop ticking when the screen closes
    };
  }, [serverOffsetMs, codeFor]);

  return state;
}
```

What happens internally:

* `setInterval` runs on the JS thread. The cleanup clears it; without that, a closed screen would keep ticking and calling `setState` on an unmounted component, wasting battery.
* `codeFor` might call a native module that computes the HMAC (keeping the secret out of the JS heap) or request the code from the server. The hook doesn't care.
* `cancelled` guards against a code arriving after unmount or after a newer window.
* Pass a stable `codeFor` (for example wrapped in `useCallback`), otherwise the effect restarts on every render.
* The QR itself is rendered by a native-backed QR component; only the short string crosses from JS to native, through Fabric's view props.

---

## 16. FinTech Example

### Time-Based Codes, Shared Ideas

Rotating attendance codes and payment one-time passwords share a design:

| Property | PayFlow OTP / dynamic QR | Attendance QR |
| -------- | ------------------------ | ------------- |
| Secret | Per user or per transaction | Per session |
| Time window | Tens of seconds to minutes | 15 seconds |
| Tolerance | One window either side | Previous window only |
| Rate limiting | Strict, with lockout | Per student per session |
| Constant-time compare | Yes | Yes |
| Goal | Prove possession of a device or channel | Prove the code was seen recently |

Dynamic UPI QR codes at shops work the same way: a QR tied to one transaction amount and an expiry time is far safer than a static code anyone can reuse.

### Append-Only Corrections

A ledger never edits a posted entry; it posts a reversal. Attendance follows the same rule: a correction is a new event with an actor and a reason. Both systems can then answer "what did we believe at 10:00, and why did it change?", which auditors and parents both ask.

---

## 17. EdTech Example

| EduVerse setting | Design |
| ---------------- | ------ |
| Primary school | Teacher roll call, offline, all-present default |
| Secondary school | Teacher roll call; late arrivals marked by the front office |
| College lectures | Rotating QR self check-in plus occasional head counts |
| Field trips | Teacher checklist at each stop; no location tracking of children |
| Parent alerts | After finalisation and a grace period |
| Reports | Precomputed summaries; eligibility using integer threshold math |

<!-- diagram: diagrams/10-absence-notification.mmd -->
```mermaid
flowchart TB
    M["teacher marks absent"] --> G["grace period<br/>e.g. 10 minutes"]
    G --> F["session finalised"]
    F --> C{"still absent?"}
    C -->|"no"| S["no message"]
    C -->|"yes"| N["notify guardians with<br/>receives_messages"]
```

**Notifications.** The absence message goes only to guardians with `receives_messages` (see [Student ERP](../student-erp/README.md)), after the session is finalised and a short grace period, so a teacher's mis-tap fixed within minutes doesn't alarm a parent. Messages are batched, respect quiet hours where policy allows, and never include other students' information. Delivery uses the platform in [Notification System](../../08-system-design/notification-system/README.md).

**Offline trust.** Teacher marks synced hours later are accepted after checks, with both timestamps kept:

<!-- diagram: diagrams/12-offline-trust.mmd -->
```mermaid
flowchart TB
    O["mark captured offline<br/>device time 09:41"] --> P["pushed at 13:05"]
    P --> V{"teacher is assigned<br/>and session exists?"}
    V -->|"yes"| A["accept · server receive<br/>time recorded too"]
    V -->|"no"| Q["quarantine for review"]
```

---

## 18. AI Example

* **Face recognition attendance — a high bar.** Models can match faces in a class photo to a roster, but this means processing children's biometric data, with real risks of misidentification and bias across skin tones and ages. For minors, the safer default is not to use it; where adults opt in, offer an alternative, keep processing on-device or delete images immediately, and get legal review.
* **Proxy-detection signals for review.** Simple rules or models can flag patterns — one device used by several accounts, bursts of check-ins from one device, check-ins far from campus networks — for a teacher to review. Treat them as hints, never as proof for penalties.
* **Early support, not labels.** Attendance trends are a strong signal that a student may need support. A model can surface "attendance dropped sharply in the last three weeks" to a counsellor, with the reasons shown, and no automatic action.
* **Voice roll call.** On-device speech recognition can let a teacher say "absent: Ravi, Meera" hands-free; the app shows the parsed marks for confirmation before saving.

<!-- diagram: diagrams/11-proxy-signals.mmd -->
```mermaid
flowchart TB
    S["suspicious patterns"] --> D["one device ID used<br/>by several accounts"]
    S --> T["many check-ins from one<br/>device within seconds"]
    D ~~~ L["check-in far from<br/>the campus network"]
    T ~~~ H["head count lower<br/>than check-ins"]
    S --> L
    S --> H
    L --> R["flag for teacher review"]
    H --> R
```

---

## 19. Company Lens

Educational design scenarios only. These do **not** describe any company's actual or proprietary implementation.

| Company | Scenario |
| ------- | -------- |
| **Teachmint** | If designing attendance for schools with unreliable internet, you would capture roll call offline as append-only events with client UUIDs. |
| **Google** | If designing check-in for large university lectures, you would use short-lived codes derived from a per-session secret and server time. |
| **Physics Wallah** | If designing attendance for live online batches, you would derive presence from join and heartbeat events rather than a separate check-in step. |
| **PhonePe** | If designing dynamic payment QR codes, you would tie each code to an amount and an expiry, the same principle as rotating attendance codes. |
| **Paytm** | If designing OTP verification, you would compare codes in constant time and rate-limit attempts, as an attendance verifier should. |
| **Juspay** | If designing a client SDK that needs server-synchronised time windows, you would measure a clock offset at session start rather than trust the device clock. |

---

## 20. Architecture Insight

A Staff Engineer treats attendance as a **small ledger with big consequences**.

| Trade-off | Leaning one way | Leaning the other way |
| --------- | --------------- | --------------------- |
| Record model | Update in place — simple | Append-only events — auditable |
| Capture | Self check-in — fast for many | Teacher roll call — trusted, inclusive |
| Proof | Biometrics — strong, invasive | Rotating codes — weaker, privacy-light |
| Notifications | Instant — timely, false alarms | After finalisation — accurate, slightly later |
| Ordering | Device time — simple, wrong | Server sequence — correct |
| Reports | Compute on demand — always fresh | Precomputed summaries — instant |

How experienced teams apply this:

* **Choose the method per age group and setting**, and never assume every child has a phone.
* **Store events, derive views**, and keep both device and server timestamps.
* **Make "all present" explicit**, and finalise sessions deliberately.
* **Use integer threshold math** for eligibility rules.
* **Delay parent alerts until finalisation**, then deliver reliably.
* **Collect the minimum**: no location or biometrics without a strong, reviewed reason.

Experienced engineers ask:

> "If a parent disputes this absence next month, can we show exactly who marked it, when, and every change since?"

---

## 21. Design Decision Lab

**Scenario:** A primary school (ages 6–11) using EduVerse asks for faster attendance. A product manager proposes student QR self check-in, which worked well at a partner college. Many children share a parent's phone or have no phone at all.

**Should the team:**

* **Option A** — Roll out QR self check-in, asking parents to install the app on a device each child brings to school?
* **Option B** — Keep teacher roll call, but make it faster: offline rosters, an explicit "all present" default, one-tap status cycling and quick submit?

<!-- diagram: diagrams/13-method-decision.mmd -->
```mermaid
flowchart TB
    Start["primary school · ages 6–11<br/>shared or no phones"] --> A
    Start --> B
    subgraph A["Option A — QR self check-in"]
        A1["needs a phone<br/>per child"] --> A2["excludes children<br/>without devices"]
    end
    subgraph B["Option B — teacher roll call"]
        B1["one teacher device<br/>works offline"] --> B2["fast with<br/>all-present default"]
    end
    A ~~~ B
    B --> Pick["Choose B"]
```

**Discussion:** Option A requires every child to carry a phone, which many families can't or don't want to provide, and which schools often discourage. Children without devices would need a separate process, creating two systems and stigma. Young children also struggle with scanning flows, and a phone per child adds distraction and safety concerns. The speed gain is only real if every child cooperates.

Option B fixes the actual bottleneck: taps and network dependency. With rosters cached offline and the all-present default, a class of 38 with three absentees takes three taps and a submit — well under a minute — and works when the Wi-Fi is down. Every mark carries the teacher's identity, so the record is trusted. QR remains the right tool for the college.

For a primary school, production systems choose **Option B**.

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

* Attendance needs speed, offline capture, a traceable history, timely alerts and strong privacy.
* Capture methods trade proof of presence against privacy and inclusion; teacher roll call suits schools, rotating QR suits large lectures.
* Store attendance as append-only events with a derived "latest per student" view, ordered by server sequence.
* Rotating QR codes are HMACs of the session and time window; accept the current and previous window and compare in constant time.
* "Classes needed" is a closed-form formula: x = ⌈(r·t − p) ÷ (1 − r)⌉, best done in integer arithmetic.
* Notify guardians after the session is finalised, not on every tap.
* Avoid biometric and location-based attendance for minors; treat proxy signals as prompts for review, not proof.

**Next chapters:** [Assignments](../assignments/README.md) · [Notification System](../../08-system-design/notification-system/README.md) · [Offline Sync](../../08-system-design/offline-sync/README.md)
