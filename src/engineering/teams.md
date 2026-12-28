# Working with others

Software is made by people who have to come to an agreement. Most projects don't fail because of technology. This chapter is short, and perhaps the most useful in the part.

## Why more people don't help

> "Adding manpower to a late software project makes it later." (Fred Brooks, 1975)

New people need training, by those who have no time. And between n people there are \\( n(n-1)/2 \\) connections: 5 → 10, 10 → 45, 50 → 1225.

That's why teams are small (5–9), with an area of their own, and the boundaries between teams become boundaries in the software: **Conway's law**. "Organisations design systems that copy their communication structure." So shape the teams the way you want the architecture.

## Estimating

Estimates are nearly always too low, because one estimates the *known* work.

- Give **ranges**: "3 to 8 days", with the reason.
- Compare with the **past**: how long did the last similar thing take?
- Divide into parts of 1–2 days. What you can't divide, you haven't understood: do a limited **spike** first.
- An estimate is not a promise, and not a target. Ask which one is meant.

```python
import random
random.seed(1)
# (best, likely, worst) in days
tasks = {"API": (2, 3, 8), "database": (1, 2, 6), "interface": (3, 5, 15), "tests": (1, 2, 5), "release": (0.5, 1, 6)}
runs = sorted(sum(random.triangular(lo, hi, mid) for lo, mid, hi in tasks.values()) for _ in range(20000))
likely = sum(mid for _, mid, _ in tasks.values())
print(f"sum of the likely values: {likely} days; chance of making it: {sum(r <= likely for r in runs) / len(runs):.1%}")
print("done with 50 / 80 / 95% certainty:", *(round(runs[int(len(runs) * p)]) for p in (0.5, 0.8, 0.95)), "days")
```

```output
sum of the likely values: 13 days; chance of making it: 0.7%
done with 50 / 80 / 95% certainty: 20 23 26 days
```

Each single estimate was reasonable. The sum is nearly impossible, because things can go wrong by much more than they can go well.

## Ways of working

**Agile** at its core: small steps, show it to real users, learn, adapt. Everything else is a ritual to support this.

- **Scrum**: fixed cycles (sprints) with planning, daily exchange, review, retrospective.
- **Kanban**: a board, and *limit the work in progress*. Little's law: lead time = work in progress / throughput. Starting less finishes more.

If a ritual helps nobody, drop it. The most useful is the **retrospective**: what do we change next week? Choose only *one* thing.

## Writing

The underestimated skill. People who write clearly get things done.

- **Conclusion first.** Then the reasons. Many read only the first sentence.
- **Design document** before large things: problem, goals and *non-goals*, proposal, *rejected alternatives*, risks. Two pages. Criticism on paper costs an hour, and in code a month.
- **Decisions** in writing, findable, with reasons.
- **Good question**: what do I want to achieve, what have I tried, what happened exactly, where do I suspect it? Often it answers itself while you're writing.

## Meetings

Purpose, agenda, decision at the end, who does what by when. Can it be a text? Then it's a text. Protect blocks of several hours: an interruption costs a programmer more than its own length.

## Feedback and disagreement

- Concrete behaviour + effect: "In yesterday's review there were 14 comments about style. Leo has not opened a PR since." Not: "You're too critical."
- Praise in public, and criticise in private. Do both soon.
- **Strong opinions, weakly held.** Ask: "What would have to be true for you to be right?"
- **Disagree and commit**: say it clearly, and then pull along.
- **Psychological safety**: may one say "I don't understand it" or "that was me"? According to Google's research, the strongest sign of good teams.
- After breakdowns: *blameless*. "How could the system allow this?"

## Growing

- Junior: solves given tasks. Senior: finds out *which* task should be solved. Beyond: makes others better.
- Look for people from whom you can learn.
- **T-shaped**: one thing deeply, many broadly. This book is the horizontal bar. Choose the vertical one yourself.
- **Explain** what you've learned. Nothing shows gaps so ruthlessly.
- **Impostor syndrome**: nearly everyone has it. Nobody knows it all; the experienced only look things up faster.
- **Burn-out** is a sign of the system, not of weakness. Sleep, breaks, saying no.

## Ethics

You build things that affect people who have no say in it.

- Whom does it harm if it works *as planned*? And if it doesn't?
- What data do I *really* need?
- Would I be comfortable if it were in the newspaper with my name?

*Therac-25* (1985–87) was a radiation machine with a race condition and without a hardware lock. People died. *Volkswagen* (2015) had software that recognised the test bench. An engineer went to prison, and "I was only told to" didn't help. The **ACM Code of Ethics** is four pages long.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Sprint, backlog, stand-up | Cycle; list; daily exchange |
| WIP limit | Maximum started at the same time |
| MVP | Smallest thing from which one learns |
| RFC, design doc, ADR | Proposal; draft; record of a decision |
| OKR, KPI | Goals with measurable results; key figure |
| Stakeholder | Anyone affected by it |
| Scope creep | It grows and grows |
| IC, EM, staff | Without / with staff responsibility; senior specialist level |
| Postmortem | Analysis after a breakdown |
| Async | Without having to be there at the same time |

## Exercises

1. For the next three tasks, write down the estimate and the reality. What's your factor?
2. Write a two-page design document for something you'd otherwise simply have begun with.
3. Explain a chapter of this book to somebody in ten minutes.

## Going deeper

- *The Mythical Man-Month*, Fred Brooks. From 1975, and still true.
- *Peopleware*, DeMarco and Lister.
- *Staff Engineer*, Will Larson; *The Manager's Path*, Camille Fournier.
- *On Writing Well*, William Zinsser.
- "An Investigation of the Therac-25 Accidents", Leveson and Turner.
