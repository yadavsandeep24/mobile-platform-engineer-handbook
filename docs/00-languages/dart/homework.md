# Dart — Homework

## Exercise 1

Predict the exact output of this program, then explain each line using the microtask queue and the event queue.

```dart
import 'dart:async';

Future<void> loadQuiz() async {
  print('B');
  await Future<void>.delayed(Duration.zero);
  print('F');
}

void main() {
  print('A');
  Future(() => print('E'));
  loadQuiz();
  scheduleMicrotask(() => print('D'));
  print('C');
}
```

## Exercise 2

This code doesn't compile under sound null safety. List the problems the analyzer reports, then fix the code without using `!` or `late`.

```dart
class Lesson {
  Lesson({required this.title, this.videoUrl});
  String title;
  String videoUrl;
}

String describe(Lesson? lesson) {
  final duration = lesson.videoUrl == null
      ? 'text only'
      : 'video: ${lesson.videoUrl.length} chars';
  return '${lesson.title} ($duration)';
}
```

## Exercise 3

EduVerse models a lesson download with this class:

```dart
class DownloadStatus {
  bool isDownloading = false;
  double? progress;
  String? path;
  String? error;
}
```

Explain which invalid combinations this allows. Redesign it as a sealed class hierarchy, and write a `label` function using an exhaustive `switch` expression that returns `Download`, `42%`, `Play offline` or `Retry (<error>)`.

## Exercise 4

Predict the two lines this program prints, and explain each value.

```dart
import 'dart:isolate';

final _log = <String>[];

Future<int> work(List<int> data) => Isolate.run(() {
      data.add(99);
      _log.add('worker');
      return data.length;
    });

Future<void> main() async {
  final data = [1, 2, 3];
  final fns = <int Function()>[];
  for (var i = 0; i < 3; i++) {
    fns.add(() => i * 10);
  }
  print(fns.map((f) => f()).toList());

  final n = await work(data);
  print('$n ${data.length} ${_log.length}');
}
```

## Exercise 5

Write an extension getter `stats` on `List<int>` that returns the minimum, maximum and average scores as a **record with named fields** in a single pass, or `null` for an empty list. Use an `if-case` pattern to print `min 45, max 91, avg 74.0` for `[72, 91, 45, 88]`. State the time and space complexity.

---

# Model Homework Answers

### Exercise 1

Output:

```
A
B
C
D
E
F
```

* `A`: `main` runs synchronously.
* `Future(() => print('E'))` queues `E` on the **event queue**.
* `loadQuiz()` runs synchronously up to its first `await`, so `B` prints now. `Future.delayed(Duration.zero)` starts a **timer**, which also goes on the event queue, *behind* `E`.
* `scheduleMicrotask` queues `D` on the **microtask queue**.
* `C`: the last synchronous line of `main`.
* The loop drains microtasks first: `D`.
* Then events in order: `E`, then the zero-duration timer completes, which resumes `loadQuiz` and prints `F`.

`Duration.zero` doesn't mean "now": it means "as a new event, after everything already queued".

### Exercise 2

The analyzer reports:

* `videoUrl` is non-nullable but optional, so its implicit default `null` isn't allowed.
* `lesson` is `Lesson?`, so `lesson.videoUrl` and `lesson.title` can't be accessed unconditionally.
* Because `videoUrl` was declared non-nullable, `lesson.videoUrl == null` is always false, and the `'text only'` branch is reported as dead code.

Fixed version:

```dart
class Lesson {
  Lesson({required this.title, this.videoUrl});
  final String title;
  final String? videoUrl;
}

String describe(Lesson? lesson) {
  if (lesson == null) return 'No lesson selected';
  final url = lesson.videoUrl;
  final duration = url == null ? 'text only' : 'video: ${url.length} chars';
  return '${lesson.title} ($duration)';
}

void main() {
  print(describe(null));
  print(describe(Lesson(title: 'Fractions')));
  print(describe(Lesson(title: 'Decimals', videoUrl: 'https://v.example/1')));
}
```

Output:

```
No lesson selected
Fractions (text only)
Decimals (video: 19 chars)
```

* `videoUrl` becomes `String?`, because a text-only lesson really has no video. `title` stays non-nullable and `required`.
* The early `return` promotes `lesson` from `Lesson?` to `Lesson`.
* `videoUrl` is a public field, so it can't be promoted directly. Copying it into the local `url` lets flow analysis promote it after the `== null` check.
* Fields became `final`, which makes the class immutable.

### Exercise 3

The class allows invalid states such as `isDownloading = true` with an `error`, a `path` together with a `progress`, or `isDownloading = false` with no path and no error, which could mean "not started" or "forgot to set something". Every screen has to guess which fields to trust.

```dart
sealed class DownloadState {
  const DownloadState();
}

class NotStarted extends DownloadState {
  const NotStarted();
}

class Downloading extends DownloadState {
  const Downloading(this.progress);
  final double progress;
}

class Downloaded extends DownloadState {
  const Downloaded(this.path);
  final String path;
}

class DownloadFailed extends DownloadState {
  const DownloadFailed(this.error);
  final String error;
}

String label(DownloadState s) => switch (s) {
      NotStarted() => 'Download',
      Downloading(:final progress) => '${(progress * 100).round()}%',
      Downloaded() => 'Play offline',
      DownloadFailed(:final error) => 'Retry ($error)',
    };

void main() {
  const states = [
    NotStarted(),
    Downloading(0.42),
    Downloaded('/lessons/7.mp4'),
    DownloadFailed('NO_SPACE'),
  ];
  for (final s in states) {
    print(label(s));
  }
}
```

Output:

```
Download
42%
Play offline
Retry (NO_SPACE)
```

Each state carries only its own data, so the invalid combinations can't be written. Adding a `Paused` state makes `label` fail to compile until it's handled. The classes have `const` constructors, so the four states in the list are compile-time constants.

### Exercise 4

Output:

```
[0, 10, 20]
4 3 0
```

* Dart's `for (var i = 0; …)` creates a **fresh `i` per iteration**, so each closure remembers its own value: 0, 10, 20. (JavaScript's `var` would share one variable and give `[30, 30, 30]`.)
* `Isolate.run` copies `data` into the worker. The worker adds `99` to *its* copy and returns `4`.
* The main isolate's `data` still has 3 elements: isolates share no memory.
* `_log` is a top-level variable. Each isolate has its own copy of global state, so the worker's `_log.add` never touches the main isolate's `_log`, whose length stays `0`.

### Exercise 5

```dart
extension ScoreStats on List<int> {
  /// Minimum, maximum and average in one pass, or null for an empty list.
  ({int min, int max, double avg})? get stats {
    if (isEmpty) return null;
    var lo = first, hi = first, sum = 0;
    for (final s in this) {
      if (s < lo) lo = s;
      if (s > hi) hi = s;
      sum += s;
    }
    return (min: lo, max: hi, avg: sum / length);
  }
}

void main() {
  final scores = [72, 91, 45, 88];
  if (scores.stats case (:final min, :final max, :final avg)) {
    print('min $min, max $max, avg ${avg.toStringAsFixed(1)}');
  }
  print(<int>[].stats);
}
```

Output:

```
min 45, max 91, avg 74.0
null
```

* The getter's return type `({int min, int max, double avg})?` is a nullable record type with named fields.
* The `if-case` pattern `(:final min, :final max, :final avg)` matches only a non-null record and binds its fields to locals.
* **Time:** O(n), because each score is visited once. **Space:** O(1) extra: three running values and one small record, whatever the list's size.
* The average is (72 + 91 + 45 + 88) / 4 = 296 / 4 = 74.0.
