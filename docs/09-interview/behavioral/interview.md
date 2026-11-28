# Behavioral Interviews — Interview Questions

## Beginner

1. What is the STAR method?
2. Why do behavioural questions ask "tell me about a time" instead of "what would you do"?
3. How long should a behavioural answer be?
4. Why should you include numbers in your results?
5. What should you do if you can't think of a story for a question?

## Intermediate

1. Tell me about a disagreement with a teammate about a technical decision.
2. Tell me about a mistake you made that affected users.
3. How do you balance "I" and "we" when describing team work?
4. Tell me about a time you had to deliver with unclear requirements.
5. How do you build and use a story bank?

## Senior

1. Tell me about a time you influenced a decision across teams without having authority.
2. Tell me about a time you pushed back on a product manager or leader.
3. Tell me about a production incident you led. What did you do in the first hour?
4. Tell me about the hardest feedback you've received, and what you did with it.
5. Tell me about a time you had to make a decision with incomplete data.

## Staff Engineer

1. Tell me about a time you changed how your engineering organization works.
2. Tell me about a long-term technical bet you made. How did you get buy-in, and how did it turn out?
3. Tell me about a time you had to say no to a senior leader or a major customer.

---

# Model Interview Answers

The answers below are model stories, written in the first person, showing the structure and level of detail interviewers look for. Use your own true stories.

## Beginner

### Q1. What is the STAR method?

**Answer**

STAR is a structure for answering behavioural questions: Situation (the context, briefly), Task (your responsibility and the stakes), Action (what you specifically did and why) and Result (the outcome, ideally measurable). Adding a short Reflection — what you learned or changed — makes answers stronger. Most of the time should go on the Action, because that's where the interviewer learns how you work.

---

### Q2. Why do behavioural questions ask "tell me about a time" instead of "what would you do"?

**Answer**

Because what you actually did is better evidence than what you say you would do. Hypothetical questions invite ideal answers anyone can give. Asking for a real past situation forces you to describe real choices, trade-offs and outcomes, and the interviewer can probe for detail to check the story. That makes the answer more predictive of how you'll behave in the job.

---

### Q3. How long should a behavioural answer be?

**Answer**

About two to three minutes for the main story. That's long enough to give context, explain your actions and state the result, and short enough to leave time for follow-up questions, which are where much of the evaluation happens. If the interviewer wants more detail, they'll ask. Long background sections are the most common reason answers run over.

---

### Q4. Why should you include numbers in your results?

**Answer**

Numbers make a result concrete and believable: "the ANR rate went back to the previous baseline and no merchant escalated" says much more than "it went well". They also show you measure the impact of your work, which is a valued engineering habit. If you don't have exact figures, give honest approximations and say they're approximate.

---

### Q5. What should you do if you can't think of a story for a question?

**Answer**

Ask for a moment to think — a short pause is fine. Consider whether a story from your bank fits from a different angle; one incident story can answer questions about ownership, pressure and failure. If you truly have no matching experience, say so honestly, offer the closest related story, and explain briefly what you'd do. Don't invent a story — follow-up questions usually expose it.

---

## Intermediate

### Q1. Tell me about a disagreement with a teammate about a technical decision.

**Answer**

At PayFlow, a teammate proposed retrying failed payment API calls five times immediately. I was the SDK's tech lead, and I worried that during a provider outage, thousands of apps doing that would multiply load. Rather than argue opinions, I pulled data from our last incident, where retries had tripled traffic, and proposed exponential backoff with jitter and a three-attempt cap. I built a quick load-test comparison. He pointed out that connection resets were usually transient and worth one immediate retry, which was right, so we combined both ideas. In the next outage, our retry traffic stayed flat. I learned to bring data early and look for what's right in the other person's proposal.

---

### Q2. Tell me about a mistake you made that affected users.

**Answer**

I owned PayFlow's Android SDK 4.2 release, where I added a cached-config file read in `initialize`. In staged rollout, the ANR rate in host apps roughly doubled. I halted the rollout within the hour, said in the incident channel that my change was the likely cause, and asked support to warn merchants. I reproduced it with StrictMode on a low-end phone — the read ran on the host's main thread at launch — moved it off the main thread and made it lazy, and added a StrictMode check to our sample-app tests. 4.2.1 restored the baseline the next day. I also added a startup benchmark gate to every release, which has since caught two regressions. I now treat anything an SDK does at launch as a cost to every merchant's users.

---

### Q3. How do you balance "I" and "we" when describing team work?

**Answer**

I describe the team's goal or decision with "we", and my own contribution with "I", often in the same sentence: "We decided to migrate checkout to Compose; I wrote the migration plan and built the first two screens to validate it." Interviewers need to know what I did, but pretending I did everything would be untrue and would suggest poor collaboration. When others made key contributions, I name them — it shows I notice and credit good work.

---

### Q4. Tell me about a time you had to deliver with unclear requirements.

**Answer**

EduVerse asked my team for "offline support" with no definition. Instead of guessing, I wrote a one-page doc with three concrete levels — read-only cached lessons, offline quizzes with later sync, and full offline editing — each with effort, risks and examples of user value. I reviewed it with the product manager and two teachers. We chose offline quizzes, because teachers said that's what students in low-connectivity areas needed most. Clarifying took two days but avoided building the hardest option nobody needed. The feature shipped on schedule, and the doc became our template for vague requests.

---

### Q5. How do you build and use a story bank?

**Answer**

I go through each role I've had and list launches, incidents, disagreements, mistakes, ambiguous projects and people I helped. I pick 8–10 strong, true stories and write each as STAR bullet points with numbers. Then I tag each with the competencies it shows — ownership, conflict, failure, influence, customer focus — and check that every common question has at least two candidate stories. I rehearse them aloud from the bullets, not a script, and refresh the bank before each interview round, prioritizing recent stories at my target level.

---

## Senior

### Q1. Tell me about a time you influenced a decision across teams without having authority.

**Answer**

EduVerse's React Native app was janky on low-end Android devices, and four teams owned different screens. I believed moving to the New Architecture would help, but I couldn't mandate it. I measured frame rates and startup on a low-end device to quantify the problem, then met each team to hear their concerns — mainly native modules breaking. I migrated my own team's screens as a pilot, documented every issue, and published a migration guide with a native-module compatibility checklist, plus office hours. With real numbers from the pilot and a cheap path to follow, all four teams migrated within a quarter. The lesson: proof on real code and low adoption cost persuade better than arguments.

---

### Q2. Tell me about a time you pushed back on a product manager or leader.

**Answer**

Three weeks before exam season, our product manager wanted offline quizzes, a leaderboard and a redesigned results screen; I estimated five weeks. Rather than just saying no, I presented three options with explicit risks — all three rushed with high data-loss risk, offline quizzes alone done well, or quizzes plus a flagged leaderboard. I recommended offline quizzes alone, because students in low-connectivity areas needed them most during exams. The PM agreed after seeing the risks laid out. Quizzes shipped on time with no data-loss reports, and the leaderboard followed two weeks later. Framing pushback as options made it a shared decision, and our relationship got stronger.

---

### Q3. Tell me about a production incident you led. What did you do in the first hour?

**Answer**

After a PayFlow app release, crash-free users dropped noticeably within hours. As on-call lead, I first contained it: halted the staged rollout in the Play Console and disabled the new feature behind its remote flag, which cut new crashes sharply within minutes. I opened an incident channel, assigned a communications owner to update support and stakeholders every 30 minutes, and paired with an engineer on the crash signature: a null value from a new API field on older OS versions. We shipped a hotfix the next morning. In the blameless postmortem, I pushed for a crash-rate gate on staged rollouts and contract tests for that API. My priorities in the first hour were stop the harm, communicate, then diagnose.

---

### Q4. Tell me about the hardest feedback you've received, and what you did with it.

**Answer**

My manager told me that in design reviews I often jumped to solutions before others had finished explaining the problem, and some junior engineers had stopped speaking up. It was hard to hear, because I thought I was being helpful. I asked two teammates for specific examples, which confirmed it. I changed my approach: in reviews I now ask at least two questions before offering an opinion, and I invite the most junior person to speak first. A few months later, a junior engineer proposed the design we adopted for our sync engine, and my manager noted the change in my review. I learned that a senior engineer's speed can silence a room.

---

### Q5. Tell me about a time you had to make a decision with incomplete data.

**Answer**

We saw a spike in failed payments on one Android OS version, but our logs couldn't tell whether the cause was our SDK, the OS or a bank. Merchants were losing sales every hour. With partial evidence that the failures started with our latest SDK version on that OS, I decided to remotely disable the new network stack for that OS version only, as a reversible change, while we kept investigating. Failures returned to normal within an hour, which also confirmed our code was involved. We found the root cause two days later. I made the call because the action was cheap to reverse and the cost of waiting was high, and I wrote down my reasoning so we could review it afterwards.

---

## Staff Engineer

### Q1. Tell me about a time you changed how your engineering organization works.

**Answer**

Our mobile org of about 60 engineers had frequent performance regressions, found by users after release. I proposed performance budgets — cold start, frozen frames and app size — with ownership per team. I built the case with a year of regression data and the engineering time spent on hotfixes, piloted budgets with two teams, then worked with engineering managers to fold them into release criteria. I made compliance cheap with CI benchmarks, dashboards by team and a monthly review. Over the following two quarters, user-reported performance regressions dropped substantially and hotfix releases fell. The key was treating it as a change-management problem, not just a tooling one.

---

### Q2. Tell me about a long-term technical bet you made. How did you get buy-in, and how did it turn out?

**Answer**

I proposed that EduVerse build one shared offline sync library instead of each team maintaining its own. It would slow two teams down for a quarter. I wrote a design doc comparing the three existing implementations — their bugs, data-loss incidents and maintenance cost — and presented a staged plan: build it with the quizzes team on a real feature, then migrate others. I got buy-in from directors by tying it to a reliability goal they already owned. It took longer than I estimated — two quarters instead of one — which I communicated early. A year later, all teams used it, data-loss reports were near zero, and new offline features took weeks instead of months. I'd now budget more time for migration.

---

### Q3. Tell me about a time you had to say no to a senior leader or a major customer.

**Answer**

A major merchant asked PayFlow to add a custom SDK method that would let their app set the payment amount client-side, and a senior sales leader pushed hard for it. I explained to both that client-set amounts would let a modified app change prices, and would weaken a security property every merchant relied on. I didn't just refuse: I worked with the merchant's engineers to understand their real need — dynamic pricing at checkout — and proposed a server-side order update API that met it safely. It shipped in three weeks and became a feature other merchants used. Saying no to the request and yes to the need preserved both security and the relationship.
