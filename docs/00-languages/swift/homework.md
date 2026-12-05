# Swift — Homework

## Exercise 1

Predict the four lines this program prints, then explain each one using value semantics, reference semantics, copy-on-write and capture lists.

```swift
struct Badge { var title: String }
final class Profile { var badges: [Badge] = [] }

var badge = Badge(title: "Starter")
let profile = Profile()
profile.badges.append(badge)
badge.title = "Pro"
let alias = profile
alias.badges.append(badge)

var copy = profile.badges
copy[0].title = "Changed"

var counter = 0
let show = { [counter] in print("captured", counter) }
counter = 5

print(profile.badges.map(\.title))
print(copy.map(\.title))
show()
print(counter)
```

## Exercise 2

EduVerse's lesson screen is never freed. Running this program prints only `done`. Find both retain cycles and fix them so that both `deinit` messages print.

```swift
protocol PlayerDelegate: AnyObject { func playerDidFinish() }

final class VideoPlayer {
    var delegate: PlayerDelegate?
    var onProgress: ((Double) -> Void)?
    deinit { print("VideoPlayer freed") }
}

final class LessonScreen: PlayerDelegate {
    let player = VideoPlayer()
    var progressText = ""
    init() {
        player.delegate = self
        player.onProgress = { p in
            self.progressText = "\(Int(p * 100))%"
        }
    }
    func playerDidFinish() {}
    deinit { print("LessonScreen freed") }
}

do { _ = LessonScreen() }
print("done")
```

## Exercise 3

PayFlow's SDK contains this function, which crashed a merchant's app:

```swift
func token(from response: Response) -> String {
    return response.body!["token"]!
}
```

Rewrite it so it never crashes: it should throw `badStatus` for a non-200 status and `missingToken` when the token is absent or empty. Use `guard`. Given `struct Response { let status: Int; let body: [String: String]? }`.

## Exercise 4

Model an EduVerse quiz with an enum `QuizState` that has four states: not started; in progress (answered, total, seconds left); submitted (score, total); expired (answered). Write `banner(_:)` that returns a short label for each state, and a special "Hurry!" label when fewer than 60 seconds are left. Explain what happens when a fifth state is added later.

## Exercise 5

A legacy exchange-rate client only offers a completion-handler API:

```swift
func fetchRate(pair: String, completion: @escaping @Sendable (Result<Double, Error>) -> Void)
```

(a) Wrap it in an `async throws` function. (b) Build a cache that returns a stored rate without a network call and is safe to call from many tasks at once. (c) Explain one subtle issue with your cache when two tasks request the same uncached pair at the same moment.

---

# Model Homework Answers

### Exercise 1

Output:

```
["Starter", "Pro"]
["Changed", "Pro"]
captured 0
5
```

* `profile.badges.append(badge)` stores a **copy** of the struct. Changing `badge.title` to `"Pro"` afterwards doesn't affect the stored copy, so the first element stays `"Starter"`.
* `alias` is a second reference to the same `Profile` object, so `alias.badges.append(badge)` appends `"Pro"` to the one shared array.
* `var copy = profile.badges` shares the array's buffer (copy-on-write). `copy[0].title = "Changed"` mutates a shared buffer, so Swift copies it first; `profile.badges` is untouched.
* The capture list `[counter]` copied `0` when the closure was created, so later changes to `counter` aren't visible inside it.

### Exercise 2

Two cycles: `LessonScreen → player → delegate → LessonScreen` (a strong delegate), and `LessonScreen → player → onProgress closure → self` (a strong capture).

```swift
protocol PlayerDelegate: AnyObject { func playerDidFinish() }

final class VideoPlayer {
    weak var delegate: PlayerDelegate?                   // fix 1: weak delegate
    var onProgress: ((Double) -> Void)?
    deinit { print("VideoPlayer freed") }
}

final class LessonScreen: PlayerDelegate {
    let player = VideoPlayer()
    var progressText = ""
    init() {
        player.delegate = self
        player.onProgress = { [weak self] p in          // fix 2: weak capture
            self?.progressText = "\(Int(p * 100))%"
        }
    }
    func playerDidFinish() {}
    deinit { print("LessonScreen freed") }
}

do { _ = LessonScreen() }
```

Output:

```
LessonScreen freed
VideoPlayer freed
```

* Delegates should be `weak`; the protocol must be class-bound (`AnyObject`) for `weak` to be allowed.
* The stored closure captures `self` weakly; `self?.` does nothing if the screen is already gone.
* The screen is freed first, which releases the player it owned. Verify fixes like this with Xcode's Memory Graph Debugger.

### Exercise 3

```swift
struct Response { let status: Int; let body: [String: String]? }

enum CheckoutError: Error { case badStatus(Int), missingToken }

func token(from response: Response) throws -> String {
    guard response.status == 200 else { throw CheckoutError.badStatus(response.status) }
    guard let token = response.body?["token"], !token.isEmpty else {
        throw CheckoutError.missingToken
    }
    return token
}

print((try? token(from: Response(status: 200, body: ["token": "tok_1"]))) ?? "none")
do { _ = try token(from: Response(status: 200, body: ["error": "expired"])) }
catch { print(error) }
do { _ = try token(from: Response(status: 503, body: nil)) }
catch { print(error) }
```

Output:

```
tok_1
missingToken
badStatus(503)
```

* Each `guard` states a precondition and exits early with a specific error, so the happy path stays unindented.
* `response.body?["token"]` chains through the optional body; the dictionary lookup returns `String?`, which `guard let` unwraps.
* The SDK can no longer crash its host; callers decide how to present each error.

### Exercise 4

```swift
enum QuizState {
    case notStarted
    case inProgress(answered: Int, total: Int, secondsLeft: Int)
    case submitted(score: Int, total: Int)
    case expired(answered: Int)
}

func banner(_ state: QuizState) -> String {
    switch state {
    case .notStarted:
        return "Start quiz"
    case .inProgress(let answered, let total, let secondsLeft) where secondsLeft < 60:
        return "Hurry! \(answered)/\(total) · \(secondsLeft)s"
    case .inProgress(let answered, let total, _):
        return "\(answered)/\(total) answered"
    case .submitted(let score, let total):
        return "Score \(score * 100 / total)%"
    case .expired(let answered):
        return "Time up — \(answered) answers saved"
    }
}

let states: [QuizState] = [
    .notStarted,
    .inProgress(answered: 3, total: 10, secondsLeft: 300),
    .inProgress(answered: 8, total: 10, secondsLeft: 42),
    .submitted(score: 7, total: 10),
    .expired(answered: 6),
]
states.forEach { print(banner($0)) }
```

Output:

```
Start quiz
3/10 answered
Hurry! 8/10 · 42s
Score 70%
Time up — 6 answers saved
```

* Associated values keep each state's data with the state that owns it — there is no `score` field that is meaningless while the quiz is in progress.
* Case order matters: the `where secondsLeft < 60` case must come before the general `.inProgress` case, or it would never match.
* The `switch` has no `default`. If a fifth case such as `.paused(secondsLeft:)` is added, every `switch` over `QuizState` stops compiling until it handles the new state — the compiler finds every screen that needs updating.

### Exercise 5

```swift
// Legacy callback API that cannot be changed
final class LegacyRatesClient: @unchecked Sendable {
    func fetchRate(pair: String, completion: @escaping @Sendable (Result<Double, Error>) -> Void) {
        completion(.success(pair == "USD/INR" ? 83.1 : 1.0))
    }
}

extension LegacyRatesClient {
    /// Async wrapper: the continuation must be resumed exactly once.
    func rate(pair: String) async throws -> Double {
        try await withCheckedThrowingContinuation { continuation in
            fetchRate(pair: pair) { result in continuation.resume(with: result) }
        }
    }
}

/// Caches rates; the actor makes concurrent reads and writes safe.
actor RateCache {
    private let client: LegacyRatesClient
    private var cache: [String: Double] = [:]
    private(set) var networkCalls = 0
    init(client: LegacyRatesClient) { self.client = client }

    func rate(_ pair: String) async throws -> Double {
        if let cached = cache[pair] { return cached }
        networkCalls += 1
        let value = try await client.rate(pair: pair)
        cache[pair] = value              // after the await: another call may have stored it too
        return value
    }
}

@main
struct Demo {
    static func main() async throws {
        let cache = RateCache(client: LegacyRatesClient())
        print(try await cache.rate("USD/INR"))
        print(try await cache.rate("USD/INR"))
        print(await cache.networkCalls)
    }
}
```

Output:

```
83.1
83.1
1
```

* (a) `withCheckedThrowingContinuation` suspends the task until the callback calls `resume(with:)`. The continuation must be resumed **exactly once**; the "checked" version logs a runtime warning if it's never resumed and traps if it's resumed twice.
* (b) The actor serialises access to `cache`, so concurrent callers can't corrupt the dictionary. The second request is served from the cache, so only one network call is made.
* (c) **Actor reentrancy:** while the first call is suspended at `await client.rate(...)`, a second call for the same pair can enter the actor, find no cached value and start a second network request. To deduplicate, store an in-flight `Task<Double, Error>` per pair in the actor and have later callers `await` that task instead of starting a new one.
* `@unchecked Sendable` on the legacy client is a promise to the compiler that it's thread-safe; it is only acceptable when that's actually true.
