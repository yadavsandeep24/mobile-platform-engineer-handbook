# SwiftUI — Homework

## Exercise 1

EduVerse's lesson screen uses one `@Observable` model. Predict which `body` properties run after each change, (a) to (d), applied one after another. Then explain each answer using dependency tracking.

```swift
import SwiftUI

@Observable final class LessonModel {
    var title = "Fractions"
    var progress = 0.0
    var notes = ""
}

struct Header: View {
    let lesson: LessonModel
    var body: some View {
        let _ = print("  Header")
        Text(lesson.title)
    }
}

struct ProgressRow: View {
    let lesson: LessonModel
    var body: some View {
        let _ = print("  ProgressRow")
        ProgressView(value: lesson.progress)
    }
}

struct NotesBox: View {
    @Bindable var lesson: LessonModel
    var body: some View {
        let _ = print("  NotesBox")
        TextField("Notes", text: $lesson.notes)
    }
}

struct LessonView: View {
    let lesson: LessonModel
    var body: some View {
        let _ = print("  LessonView")
        VStack {
            Header(lesson: lesson)
            ProgressRow(lesson: lesson)
            NotesBox(lesson: lesson)
            if lesson.progress >= 1 { Text("Done!") }
        }
    }
}
```

Changes: (a) `notes = "LCD first"`; (b) `progress = 0.5`; (c) `title = "Fractions II"`; (d) `progress = 1.0`.

## Exercise 2

PayFlow's saved-cards screen lets users type a nickname for each card. When a new card is added at the top, the nickname being typed jumps to a different card. Find the cause and fix it.

```swift
import SwiftUI

struct SavedCard { var last4: String; var brand: String }

struct CardRow: View {
    let card: SavedCard
    @State private var nickname = ""
    var body: some View {
        HStack {
            Text("\(card.brand) •••• \(card.last4)")
            TextField("Nickname", text: $nickname)
        }
    }
}

struct SavedCardsView: View {
    let cards: [SavedCard]
    var body: some View {
        List {
            ForEach(0..<cards.count, id: \.self) { i in
                CardRow(card: cards[i])
            }
        }
    }
}
```

## Exercise 3

Build a PayFlow "UPI" payment-method chip that:

* has 12 pt horizontal and 8 pt vertical padding,
* has a blue rounded-rectangle background with 8 pt corners, filling the padded area,
* has a 4 pt clear margin outside the background,
* is tappable across its whole background, not only on the text.

Explain why each modifier is where it is.

## Exercise 4

Migrate this iOS 16 screen to the iOS 17 Observation API. Also fix two bugs: the request isn't cancelled when the user leaves the screen, and switching from course A to course B can show A's lessons on B's screen if A's response is slow.

```swift
import SwiftUI
import Combine

final class CourseModel: ObservableObject {
    @Published var lessons: [String] = []
    @Published var isLoading = false

    func load(courseID: String) {
        isLoading = true
        Task {
            try? await Task.sleep(for: .seconds(1))            // stand-in for a network call
            await MainActor.run {
                self.lessons = ["\(courseID)-1", "\(courseID)-2"]
                self.isLoading = false
            }
        }
    }
}

struct CourseView: View {
    let courseID: String
    @ObservedObject var model = CourseModel()

    var body: some View {
        List(model.lessons, id: \.self) { Text($0) }
            .onAppear { model.load(courseID: courseID) }
    }
}
```

This compiles in the Swift 5 language mode. In the Swift 6 language mode the compiler rejects `load(courseID:)` with "sending 'self' risks causing data races". Explain that error as part of your answer.

## Exercise 5

EduVerse's video lessons use a UIKit `UIPageControl` to show which slide of a lesson summary is visible. Wrap it for SwiftUI so that:

* the current page is a `@Binding<Int>`,
* tapping the control updates the binding,
* changing the binding from SwiftUI updates the control,
* `updateUIView` is safe to call many times.

---

# Model Homework Answers

### Exercise 1

Output (rendered in an `NSHostingView` on macOS 27):

```text
first
  LessonView
  ProgressRow
  NotesBox
  Header
(a) notes
  NotesBox
(b) progress 0.5
  LessonView
  ProgressRow
(c) title
  Header
(d) progress 1.0
  LessonView
  ProgressRow
```

* **(a)** Only `NotesBox` read `notes` (through `$lesson.notes`), so only it re-runs.
* **(b)** `ProgressRow` read `progress`. `LessonView` *also* read it, in `if lesson.progress >= 1`. So both run. When `LessonView` re-runs, it creates new `Header` and `NotesBox` values, but their only input is the same model reference, so SwiftUI sees equal inputs and skips their bodies.
* **(c)** Only `Header` read `title`.
* **(d)** Same as (b); this time the `if` becomes true and a `Text("Done!")` identity is inserted.

The lesson: a parent that reads a frequently changing property for a small decision re-runs on every change. Moving the `if` into a child view (`DoneBadge(lesson:)`) would leave `LessonView` running only once. The order of sibling bodies is an implementation detail.

### Exercise 2

The cause is **index-based identity**. `ForEach(0..<cards.count, id: \.self)` gives row *i* the identity `i`. Each `CardRow`'s `@State nickname` belongs to that identity. When a card is inserted at index 0, the old card at index 0 is now at index 1, but identity 0 still holds the old nickname state — so the text appears next to the new card.

Fix: give each card a stable id from the data and use it.

```swift
import SwiftUI

struct SavedCard: Identifiable {
    let id: String          // the server's card token id, never the index
    var last4: String
    var brand: String
}

struct CardRow: View {
    let card: SavedCard
    @State private var nickname = ""
    var body: some View {
        HStack {
            Text("\(card.brand) •••• \(card.last4)")
            TextField("Nickname", text: $nickname)
        }
    }
}

struct SavedCardsView: View {
    let cards: [SavedCard]
    var body: some View {
        List(cards) { CardRow(card: $0) }      // identity = card.id
    }
}
```

Now an insert at the top creates one new identity, and every existing row keeps its state. A better design still moves `nickname` into the card model and saves it, because `@State` in a row is lost when the row's identity is removed (for example after a refresh that replaces the list).

### Exercise 3

```swift
import SwiftUI

struct UpiChip: View {
    let onTap: () -> Void

    var body: some View {
        Text("UPI")
            .foregroundStyle(.white)
            .padding(.horizontal, 12)                                       // 1
            .padding(.vertical, 8)
            .background(.blue, in: RoundedRectangle(cornerRadius: 8))       // 2
            .contentShape(RoundedRectangle(cornerRadius: 8))                // 3
            .onTapGesture(perform: onTap)                                   // 4
            .padding(4)                                                     // 5
    }
}
```

1. Padding comes first so the next modifier sees the larger box.
2. `background(_:in:)` fills the size of what it wraps: the padded box, with rounded corners.
3. `contentShape` defines the hit-testing area as the whole rounded rectangle.
4. The tap gesture is attached after the shape, so taps anywhere in the background count. Without step 3, a `Text` with a background is usually tappable across the background too, but stating it makes the intent explicit and survives later changes (such as a transparent background).
5. The outer padding is applied last, so it adds clear space *outside* the background, and it isn't tappable because it comes after the gesture.

### Exercise 4

```swift
import SwiftUI

@MainActor
@Observable
final class CourseModel {
    private(set) var lessons: [String] = []
    private(set) var isLoading = false

    func load(courseID: String) async {
        isLoading = true
        defer { isLoading = false }
        do {
            try await Task.sleep(for: .seconds(1))     // stand-in for a network call; throws if cancelled
            lessons = ["\(courseID)-1", "\(courseID)-2"]
        } catch {
            // Cancelled: the view left or courseID changed. Keep whatever is shown.
        }
    }
}

struct CourseView: View {
    let courseID: String
    @State private var model = CourseModel()

    var body: some View {
        List(model.lessons, id: \.self) { Text($0) }
            .overlay { if model.isLoading { ProgressView() } }
            .task(id: courseID) { await model.load(courseID: courseID) }
    }
}
```

What changed and why:

* `ObservableObject` + `@Published` → `@Observable`. Views now depend on the individual properties they read.
* `@ObservedObject var model = CourseModel()` was a bug in itself: `@ObservedObject` doesn't own the object, so a new `CourseModel` could be created whenever the parent re-created `CourseView`. The owned model is now `@State private var model`.
* `.onAppear` + unstructured `Task` → `.task(id: courseID)`. The task is cancelled when the view disappears, and cancelled and restarted when `courseID` changes, so a slow response for A can't land on B's screen.
* The model is `@MainActor`, so `MainActor.run` is no longer needed and the compiler checks every write. This also fixes the Swift 6 error: the old `Task { }` sent the non-`Sendable` `CourseModel` (`self`) into a task that could run concurrently with the main thread. A `@MainActor` class is `Sendable`, and all its code runs on one actor.
* The lesson ids are still strings used as their own ids (`id: \.self`); that's safe only if titles are unique. Real lessons should be `Identifiable` with server ids.

### Exercise 5

```swift
import SwiftUI
import UIKit

struct PageDots: UIViewRepresentable {
    let pageCount: Int
    @Binding var currentPage: Int

    func makeUIView(context: Context) -> UIPageControl {
        let control = UIPageControl()
        control.addTarget(context.coordinator,
                          action: #selector(Coordinator.pageChanged(_:)),
                          for: .valueChanged)
        return control
    }

    func updateUIView(_ control: UIPageControl, context: Context) {
        context.coordinator.currentPage = $currentPage           // keep the latest binding
        if control.numberOfPages != pageCount { control.numberOfPages = pageCount }
        if control.currentPage != currentPage { control.currentPage = currentPage }
    }

    func makeCoordinator() -> Coordinator { Coordinator(currentPage: $currentPage) }

    @MainActor
    final class Coordinator: NSObject {
        var currentPage: Binding<Int>
        init(currentPage: Binding<Int>) { self.currentPage = currentPage }

        @objc func pageChanged(_ sender: UIPageControl) {
            currentPage.wrappedValue = sender.currentPage        // UIKit → SwiftUI
        }
    }
}

struct LessonSummaryPager: View {
    @State private var page = 0
    let slides = ["Definition", "Examples", "Practice"]

    var body: some View {
        VStack {
            TabView(selection: $page) {
                ForEach(slides.indices, id: \.self) { Text(slides[$0]).tag($0) }
            }
            .tabViewStyle(.page(indexDisplayMode: .never))
            PageDots(pageCount: slides.count, currentPage: $page)
        }
    }
}
```

* `makeUIView` creates the control once per identity and wires the target to the coordinator, the long-lived object that outlives each `PageDots` struct.
* `updateUIView` compares before assigning, so calling it many times is harmless (idempotent) and doesn't restart UIKit animations.
* The coordinator's binding is refreshed in `updateUIView`, so it never writes through a binding from an old struct.
* Swiping the `TabView` changes `page`, which updates the dots; tapping the dots changes `page`, which moves the `TabView`. One source of truth, two views.
