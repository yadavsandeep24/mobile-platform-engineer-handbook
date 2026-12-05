# SDK Engineering — Cheat Sheet

## At a Glance

| Concept | Summary |
| ------- | ------- |
| Context | SDK runs inside the host's process and budgets |
| API | Small, typed, config objects, result values |
| Compatibility | Source and binary; API dumps in CI |
| Versioning | SemVer; deprecate then remove in major |
| Runtime | Lazy init, off main thread, callbacks on main, never throw |
| Distribution | Maven Central AAR · XCFramework via SPM · pub.dev · npm |

## Compatibility of Common Changes (JVM)

| Change | Source | Binary |
| ------ | :----: | :----: |
| Add class or method | ✓ | ✓ |
| Add default parameter | ✓ | ✗ |
| … with `@JvmOverloads` | ✓ | ✓ |
| Add abstract interface method | ✗ | ✗ |
| Add property to public data class | ✗ | ✗ |
| Rename / remove public API | ✗ | ✗ |

## Swift Binary SDKs

| Need | Use |
| ---- | --- |
| Work with newer compilers | Library evolution (`BUILD_LIBRARY_FOR_DISTRIBUTION`) |
| Add enum cases later | Non-frozen enum; clients use `@unknown default` |
| Add struct fields later | Non-frozen struct with an `init` |
| Deprecate | `@available(*, deprecated, renamed:)` |

## Budgets (examples)

| Item | Target |
| ---- | -----: |
| Main-thread work at host launch | ≈ 0 ms |
| Download-size increase per ABI | < 1.5–2 MB |
| Idle memory | ≈ 0 |
| Deprecation period | ≥ 2 minor releases / 6 months |

## Production Checklist

- [ ] Explicit API mode; public API dump checked in CI
- [ ] Old compiled clients tested against new builds
- [ ] No public data classes; builders for configuration
- [ ] `@JvmOverloads` / `@JvmStatic` for Java callers
- [ ] Few dependencies, wide compatible ranges, no dependency types in the API
- [ ] Lazy init; no auto-init without opt-out; main-thread callbacks
- [ ] Errors as typed values with stable codes
- [ ] Size and startup measured in a reference host app every release
- [ ] Consumer R8 rules, privacy manifest, code signature, dSYMs/mapping
- [ ] Changelog, compatibility matrix, migration guides, kill switches
