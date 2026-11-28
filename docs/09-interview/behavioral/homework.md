# Behavioral Interviews — Homework

## Exercise 1

Rewrite this weak answer to *"Tell me about a time you improved app performance"* as a STAR-plus-reflection answer. You may invent plausible details for practice.

> "Our app was slow, so I optimized it and it got faster. Performance is something I care about."

## Exercise 2

Build a story bank: list eight story titles from your own experience (or plausible ones for practice) and fill in a competency matrix with columns for Ownership, Conflict, Failure, Influence, Customer focus and Pressure. Every column must have at least two ticks.

## Exercise 3

For the strong incident story in [§6](./README.md#6-worked-example), write five follow-up questions an interviewer might ask, and a one- or two-sentence answer for each.

## Exercise 4

This answer has an "I/we" problem. Rewrite it so the candidate's role is clear while still crediting the team.

> "We noticed the crash rate was going up. We looked into it and found it was a memory leak. We fixed it and added LeakCanary. We also set up alerts. The crash rate went down a lot."

## Exercise 5

You're interviewing for a senior role. Your best "influence" story is about convincing one teammate to use a new testing library. Explain why it may undersell you, and outline a stronger story at senior scope.

---

# Model Homework Answers

### Exercise 1

> **Situation.** "At EduVerse, our Android app's cold start on low-end phones was over four seconds, and Play Console showed that slow starts correlated with users abandoning the first session."
>
> **Task.** "I volunteered to own startup performance for a quarter, with a goal of getting under two and a half seconds on our reference low-end device."
>
> **Action.** "I wrote a Macrobenchmark to get a repeatable baseline and recorded traces. They showed three SDKs initialized in `Application.onCreate`, and a synchronous read of a large JSON config. I deferred two SDKs until after the first frame, moved the config read to a background coroutine with a small default config for the first screen, and added a Baseline Profile. I set up the benchmark in CI to fail on regressions over 10%."
>
> **Result.** "Cold start on the reference device dropped to about 2.2 seconds, and our day-one retention on low-end devices improved over the next month. The CI gate has blocked three regressions since."
>
> **Reflection.** "Measuring first stopped me from optimizing the wrong things — I'd assumed the problem was our dependency injection graph, and the trace showed it was minor."

---

### Exercise 2

| Story | Ownership | Conflict | Failure | Influence | Customer | Pressure |
| ----- | :-------: | :------: | :-----: | :-------: | :------: | :------: |
| SDK ANR incident | ✓ | | ✓ | | ✓ | ✓ |
| Retry policy disagreement | | ✓ | | ✓ | | |
| Offline mode for rural students | ✓ | | | ✓ | ✓ | |
| Cutting scope before exams | ✓ | ✓ | | | ✓ | ✓ |
| Mentoring a new Flutter engineer | | | | ✓ | | |
| Refusing to log card data | | ✓ | | | ✓ | ✓ |
| Wrong estimate on sync library | | | ✓ | ✓ | | |
| Unowned ANR backlog | ✓ | | | ✓ | ✓ | |

Each column has at least two ticks, and the stories span technical, people and product situations.

---

### Exercise 3

1. **"Why halt the rollout instead of rolling back?"** — Merchants embed a specific SDK version; we can't roll back their apps. Halting stopped new upgrades, and the fastest real fix was a patch release.
2. **"How did you know it was your change?"** — The ANR increase started exactly with 4.2, and traces pointed at the startup path; my change was the only one touching `initialize`.
3. **"How did merchants find out?"** — Support emailed merchants already on 4.2 with the issue and the upcoming fix; I wrote the technical part of that message.
4. **"Why didn't testing catch it?"** — Our test devices were fast, and we had no automated check for main-thread disk access. That's why I added both a low-end device and a StrictMode test.
5. **"What would you do differently?"** — Treat startup work as a reviewed budget from the design stage, and include a low-end device in pre-release testing by default.

---

### Exercise 4

> "Our crash rate rose from about 0.3% to 0.8% over two releases. I took the investigation: I grouped crash reports and saw most were out-of-memory errors on the lesson screen. I added LeakCanary to our debug builds, which showed the lesson player leaking the activity through a static listener. I fixed the leak, and my teammate Asha set up a nightly UI test that fails on leaks. Together we added a crash-rate alert per release. The crash rate went back below 0.3% in the next release."

Now the candidate's actions (investigation, diagnosis, fix) are clear, a teammate's contribution is credited by name, and the result has numbers.

---

### Exercise 5

Convincing one teammate to use a testing library shows influence at the scope of a single peer — typical of a junior or mid-level engineer. For a senior role, interviewers expect influence across a team or several teams, often on decisions with real cost or risk.

A stronger senior story: "Our team's flaky UI tests were blocking releases about once a week. I proposed moving our critical flows to a new testing approach, ran a two-week pilot on checkout, showed flakiness drop and run time fall, then wrote the migration plan and got buy-in from the two other teams sharing our CI. I led the migration and set up a flakiness dashboard. Release blocks from flaky tests went from weekly to rare within two months." It has team-level scope, a cost-benefit case, a pilot, cross-team alignment and measured impact.
