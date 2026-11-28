# SDK Design Interviews — Cheat Sheet

## At a Glance

| Step | Key questions |
| ---- | ------------- |
| 1. Integrator journey | Who integrates? Which languages? First ten lines? |
| 2. Public API | Smallest surface? Typed? Safe defaults? |
| 3. Threading and lifecycle | Callable from? Callbacks on? Survives process death? Holds host objects? |
| 4. Errors and results | Typed outcomes? Actionable errors? |
| 5. Footprint | Size, startup, memory, dependencies? |
| 6. Security and privacy | Keys, logs, data collected, disclosures? |
| 7. Evolution and observability | Semver, compatibility checks, deprecation, telemetry? |

## Compatibility Quick Reference (Kotlin)

| Change | Source | Binary |
| ------ | :----: | :----: |
| Add class / function | ✓ | ✓ |
| Add defaulted parameter | ✓ | ✗ |
| Add property to `data class` | often ✓ | ✗ |
| Add sealed subtype / enum case | ✗ (exhaustive `when`) | risky |
| Rename / remove | ✗ | ✗ |

## Platform Idioms

| Concern | Kotlin / Android | Swift / iOS | Dart / Flutter | TypeScript / RN |
| ------- | ---------------- | ----------- | -------------- | --------------- |
| Hide internals | `internal`, explicit API mode | default `internal` | `lib/src/` | don't export |
| Typed results | `sealed interface` | `enum` with associated values | `sealed class` | discriminated union |
| Async API | `suspend`, `Flow` | `async`, `AsyncThrowingStream` | `Future`, `Stream` | `Promise`, async iterator |
| Return UI result | Activity Result API | `async` / completion on `@MainActor` | plugin channel | TurboModule promise |
| Compatibility tools | binary-compatibility-validator, Metalava | `diagnose-api-breaking-changes` | pub semver | API extractor tools |
| Deprecate | `@Deprecated(ReplaceWith…)` | `@available(*, deprecated, renamed:)` | `@Deprecated` | `/** @deprecated */` |

## Production Checklist

- [ ] Integration snippet written first and kept in docs and a sample app
- [ ] Public surface reviewed; everything else internal
- [ ] Results on main thread; methods safe from any thread
- [ ] No host `Activity` / view controller stored; survives process death
- [ ] `initialize` does no I/O; startup cost measured
- [ ] Size and dependency budgets enforced in CI
- [ ] No secrets or personal data in the app or logs; privacy disclosures provided
- [ ] API compatibility check in CI; semver; deprecation policy
- [ ] Version-segmented telemetry and crash attribution
