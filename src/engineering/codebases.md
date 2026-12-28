# Reading and working in large codebases

At university you write 500 lines from scratch. At work you read 500,000 lines from others and change 20. Hardly anybody teaches this. It can be learned.

## You'll never understand everything

And you don't have to. In a large project nobody knows everything. The aim is *enough for this change*, and a map with white spots.

## The first hour

1. **What does it do?** README, use it yourself as a user.
2. **Get it running.** Build, start, run tests. If the instructions are wrong, correct them: your first contribution.
3. **What shape is it?** Directories, largest files, dependencies.
4. **Where does it begin?** `main`, routes, event handlers.
5. **What changes?** The history shows where the life is.

```bash
git log --format= --name-only --since="1 year ago" | sort | uniq -c | sort -rn | head -20
```

These 20 files are the heart. Files with *many changes* and *high complexity* are also where the bugs live (**hotspots**).

## Follow one thing

Don't read from top to bottom. Take *one* concrete action ("user clicks on Save"), and follow it through all the layers. Note down the file and line at each step. After three such paths, you know the architecture.

Ways of following:

- **Search for text on the screen**: an error message, the label of a button.
- **Go to definition / find references** (language server). Use `rg` (a fast text search) for everything else.
- **Debugger**: breakpoint at the end, then look at the call stack. It shows the way *there*.
- **Read tests**: executable examples.
- **Data first**: "Show me your tables, and I won't usually need your flowcharts" (Fred Brooks). Schema and central types tell you more than functions.
- **Change something, see what breaks.**

Then write it down. Half a page is enough. It helps you and the next person.

## Understanding why it is so strange

**Chesterton's fence**: don't remove a fence before you know why it was put up. The strange `sleep(100)`, the special case for customer 4711: there's usually a story. Follow it from `git blame` to the commit to the ticket. If you find no reason, then remove it *deliberately*, watched and easy to undo.

And: they weren't stupid. They had other information, less time, and other constraints.

## Changing

- **As small as possible.** 50 lines get read, 1000 get waved through.
- **As the surroundings do it.** Consistent beats personally better. Would you like a new style? A separate change, discussed beforehand.
- **Separate**: tidying up and new behaviour in different commits.
- **Pinning down with tests** first, if there are none: *characterisation tests* write down what the code does *today*, whether right or wrong. Then change it.
- **Seams**: places where you can hook in without rewriting everything.

For large changes: **expand → migrate → contract**, as with databases. Both side by side, then piece by piece, then remove the old. At every moment, it works.

**Codemods**: change syntax trees with programs, instead of 800 places by hand (`ast-grep`, `jscodeshift`, `cargo fix`).

## Code review

**As the author**: read it yourself first. Describe why, what was considered, how it was tested. Small.

**As the reviewer**, ask in this order. 1. Should this exist at all? 2. Is it right? Think of edge cases, errors, concurrency and security. 3. Will people understand it in a year? 4. Are there tests? Leave formatting to the machine.

- Ask rather than command: "What happens if the list is empty?"
- Mark what is a must and what is taste (`nit:`).
- Say what is good, too.
- Answer within a day. Waiting is the most expensive thing.
- Criticise the code, never the person.

## Open source

1. Use it, and stumble over something.
2. Read `CONTRIBUTING`, look for an existing issue.
3. For something larger *ask first*.
4. Offer a small, complete contribution with a test.
5. Be patient. They do this in their spare time.

Good first projects: the tools you use every day.

**Licences**: MIT/Apache: nearly everything allowed. GPL: if you pass on something derived from it, then also with its source code. AGPL: even if you only offer it over the network. No licence: *nothing* allowed.

## Dependencies

Every one is code you don't control. Ask: would 30 lines be enough? Is it being maintained? What does it bring along? Read the source code once before you take it.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Onboarding | Getting started |
| Legacy code | Code without tests (Feathers); or: code that earns money |
| Hotspot | Changed often and complicated |
| Greenfield, brownfield | From scratch; in existing things |
| LGTM, nit, WIP | Fine with me; a trifle; unfinished |
| Vendoring | Copying a dependency into your own repository |
| Bus factor | How many must be run over before nobody knows about it |
| Yak shaving | Chain of preliminary work |
| Tribal knowledge | Known, but written nowhere |
| Fork, upstream | Own copy; original |

## Exercises

1. Take `ripgrep`, `redis` or `sqlite`. Follow *one* command from the input to the result. Draw the path.
2. Run the hotspot command on a project at work. Are you surprised?
3. Find a strange piece of code and look for its reason in the history.

## Going deeper

- *Working Effectively with Legacy Code*, Michael Feathers.
- *Software Engineering at Google*. Free online.
- "Google's Code Review Developer Guide". Free online.
- *The Architecture of Open Source Applications*. Free online.
