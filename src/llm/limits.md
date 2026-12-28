# Limits, risks and good use

Language models can write a proof and fail at counting in the same minute. If you know where the limits are, you can use them well. (This field changes quickly. Take the *kinds* of limits as lasting, not every individual example.)

## Why they make things up

The model is trained to continue *plausibly*. For "Paris is the capital of …", plausible = true. For "The third footnote in Meier's dissertation says …", there are thousands of plausible continuations, and it has never seen the right one. It doesn't notice any difference: there's no inner alarm bell that rings reliably. **Hallucination** isn't a malfunction, but the normal operation in a place without knowledge.

In addition, the tests: if "I don't know" gives zero points and guessing sometimes one, then training teaches guessing.

What helps: give it sources and have it quote; allow ignorance; use tools for facts and arithmetic; ask the same thing several times (does it contradict itself?).

Especially suspicious: exact numbers, quotations, references, links, names of functions in lesser-known libraries.

## Other edges

- **Tokens**: letters, exact lengths, rhymes.
- **Knowledge cutoff**: it knows nothing about yesterday, and is often unaware of that.
- **Long contexts**: it finds single places well, but overlooks things if much must be combined. Quality drops before the window is full.
- **Uneven**: Olympic mathematics yes, simple planning in space no (**jagged frontier**). You can't conclude from one ability to another, as with people.
- **Suggestible**: "Are you sure?" often topples even the right answer.
- **No memory** between conversations, unless a system around it adds one.
- **Explanations of itself** are again plausible text, no look inside.

## Does it understand?

A fierce dispute, partly about words. For: inner models of the world have been found (a network that only read moves of Othello has a board inside it), it solves tasks that are certainly not in the training data. Against: errors that nobody makes who has understood; no body, no goals of its own. For everyday work, a more useful question is: *how reliable is it at this task, and how do I notice when it's wrong?*

## Benchmarks

Read with suspicion:

- **Contamination**: questions were in the training data.
- **Saturated**: everyone at 95%; the remainder is errors in the test.
- **Goodhart**: optimised for the test.
- Small differences are noise, often without error bars.

Your own 50 examples from your own work are worth more than any leaderboard.

## Programming with it

Honest advice, especially for someone who is learning from this book:

- **It amplifies what you know.** With fundamentals, you notice the wrong solution. Without them, you get wrong code faster.
- **You're responsible** for every line that carries your name. If you can't explain it, don't merge it.
- **Small steps with checks.** Types, tests, compilers. The faster code comes into being, the more valuable is everything that checks it.
- **Good at**: unknown territory, boilerplate, translating between languages, "why does this error message appear?", second opinions, tests.
- **Bad at**: knowing what's *not* in the text: why the strange special case is there, what the customer really wants.

**For learning**: let it *examine* you, instead of doing the work for you. "Ask me questions about B-trees and correct my answers." "Where is the mistake in my reasoning?" Do the exercise first, then compare. What was effortless isn't retained.

## Risks

- **Prejudices** from the data, now in application letters and loans.
- **Fraud and disinformation** cost almost nothing now.
- **Privacy**: what do you type in, and where does it go? Read the terms.
- **Copyright**: training and output, unsettled in many countries.
- **Work**: tasks shift. Which ones, and how quickly? Honest answer: nobody knows.
- **Misuse** for cyberattacks or worse. That is why models are tested before they are published.
- **Energy**: a query costs little, billions of them a lot; data centres are straining electricity grids.
- **Concentration**: few companies, few countries.
- **Loss of control** with ever more capable, ever more independent systems. Researchers judge the probability extremely differently. That it's taken seriously by many of them is reason enough to do so.

## Keeping up without drowning

Every week something "changes everything". The fundamentals of this part (tokens, attention, loss, KV cache, context) have been stable for years. Once a month: read a good summary. Try new models on *your* tests. Ignore the rest.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Hallucination, confabulation | Plausible and wrong |
| Jagged frontier | Uneven abilities |
| Benchmark, leaderboard | Standard test; ranking |
| SOTA | State of the art |
| Red teaming | Testing by attack |
| Frontier model | Among the most capable at present |
| AGI | "Generally" capable AI; no agreed definition |
| Interpretability | Research into what happens inside |
| Model / system card | Description by the maker |

## Exercises

1. Ask a model for five papers on a narrow topic, and check each. How many exist, and do they say what's claimed?
2. Collect ten cases from your work, with the right answers. That's your first eval.
3. Take a chapter from this book and have yourself examined on it.

## Going deeper

- "Why Language Models Hallucinate", Kalai et al., 2025.
- *AI Snake Oil*, Narayanan and Kapoor. Sober.
- *The Alignment Problem*, Brian Christian.
- "What We Learned from a Year of Building with LLMs", Eugene Yan and others.
