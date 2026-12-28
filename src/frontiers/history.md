# A short history of ideas

Much in computing seems strange until you know where it comes from. Why 80 columns? Why does the first element have number 0? Why is it called a "bug"? This chapter puts the ideas of the book in order of time, and shows a pattern: hardly anything is new, and nearly everything returns.

## Before the machine

- **c. 820** al-Khwarizmi describes calculating by fixed rules. *Algorithm* is his name, *algebra* a word from one of his titles.
- **1703** Leibniz describes arithmetic with 0 and 1.
- **1804** Jacquard's loom: patterns on punched cards. The program is separate from the machine.
- **1843** Ada Lovelace publishes a program for Babbage's Analytical Engine, which was never finished, and sees that it could process *symbols*, not only numbers.
- **1854** Boole treats logic as arithmetic.
- **1936** Turing and Church define what "computable" means, and at the same time that not everything is. *Before* there's a computer.
- **1937** Claude Shannon's master's thesis: circuits *are* Boolean algebra. Perhaps the most influential master's thesis of all time.

## Machines

- **1941** Zuse's Z3, freely programmable. **1943–45** Colossus (breaks ciphers), ENIAC, programmed by six women whose names were long forgotten: Bartik, Holberton, Antonelli, Meltzer, Spence, Teitelbaum.
- **1945** "First Draft" (von Neumann): program and data in the same memory. **1948** the first such program runs in Manchester.
- **1947** The transistor. In the same year a moth in the relay of the Mark II, taped into the logbook: "First actual case of bug being found." (The *word* was older.)
- **1948** Shannon: *A Mathematical Theory of Communication*. The bit, entropy, limits of compression and transmission.
- **1952** Grace Hopper writes a compiler. "Nobody believed that."
- **1957** Fortran. **1958** Lisp: garbage collection, recursion, code as data. The integrated circuit.

## The great time

- **1962** Spacewar!. **1964** IBM System/360: the *architecture* is separated from the implementation. The 8-bit byte becomes the norm.
- **1965** Moore's law. Dijkstra: mutual exclusion.
- **1968** Doug Engelbart shows in 90 minutes mouse, windows, hypertext, video conferences, working together on a document. "The Mother of All Demos." In the same year the term "software crisis".
- **1969** ARPANET, first message: "LO" (the system crashed at the G of LOGIN). Unix begins on a discarded computer. Apollo 11: Margaret Hamilton's software sheds unimportant tasks under overload, and lands.
- **1970** Codd: relational databases. **1971** NP-completeness, the first microprocessor, e-mail with @.
- **1972** C. Smalltalk. Prolog. **1973** Xerox Alto: the PC with graphical interface, Ethernet, object orientation, all in one laboratory.
- **1974** TCP. **1976** Diffie–Hellman: exchanging secrets in public. **1977** RSA. Apple II.
- **1978** Lamport: time and order in distributed systems.

## Everywhere

- **1981** IBM PC. **1983** The internet switches to TCP/IP. GNU. **1984** Macintosh.
- **1986** Backpropagation becomes known. **1988** The Morris worm. **1989** Tim Berners-Lee suggests the Web. "Vague but exciting", notes his boss.
- **1991** Linux: "just a hobby, won't be big and professional". Python. **1995** Java, JavaScript (ten days), Ruby, PHP, MySQL.
- **1997** Deep Blue beats Kasparov. **1998** Google. PageRank.
- **2004** MapReduce. **2005** Git (ten days again). Clock frequencies stop rising: from now on multicore.
- **2006** AWS: S3 and EC2. **2007** iPhone. CUDA. Dynamo. **2008** Bitcoin. **2009** Go, Node.js.
- **2012** AlexNet. Spanner. **2013** Docker. **2014** Kubernetes. Raft. **2015** Rust 1.0. **2016** AlphaGo.
- **2017** The transformer. **2020** GPT-3. AlphaFold 2. **2022** Stable Diffusion, ChatGPT. **2024** Two Nobel Prizes go to work in AI.

## Patterns

**The wheel turns.** Mainframe with terminals → PC → web → rich clients → cloud → edge. Computation wanders from the centre to the edge and back, according to what's cheaper: computing or transmitting.

**Everything old is new.** Virtual machines came from IBM in 1967. Containers began with `chroot` in 1979. Garbage collection is from 1959, column databases from the 1970s, and neural networks from 1943. Ideas wait until the hardware can do it.

**Worse is better** (Richard Gabriel): simple and *there* beats perfect and *later*. Examples are Unix, C, JavaScript and x86.

**Layers remain.** 80 columns come from punched cards of 1928. The `\r\n` comes from the teleprinter. The save icon is a floppy disk.

**Overestimated in the short run, underestimated in the long run** (Amara's law). Two AI winters, the dot-com bubble, and nevertheless.

**The bottleneck moves.** Vacuum tubes → memory → clock → energy → data movement. Anyone who knows today's bottleneck understands today's architecture.

**Many contributed whose names are missing**: often women, often outside the USA. Anyone who tells of lone geniuses is usually leaving something out.

## What stays

Fashions change every five years. What has held for fifty: abstraction, indirection, caching, separating mechanism and policy, trade-offs between time and space, the limits of the computable, the speed of light. That's what this book was about.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Mainframe, minicomputer | Room-sized; cupboard-sized |
| Von Neumann architecture | Program and data in one memory |
| Moore's law, Dennard scaling | More transistors; at the same power (ended around 2005) |
| Killer app | Program for which one buys the machine |
| Backwards compatible | The old goes on running |
| AI winter | Time after exaggerated hopes |
| Worse is better | Simplicity wins against completeness |

## Going deeper

- *The Dream Machine*, M. Mitchell Waldrop. *Code*, Charles Petzold.
- *The Idea Factory*, Jon Gertner (Bell Labs). *Dealers of Lightning*, Michael Hiltzik (Xerox PARC).
- *Hackers*, Steven Levy. *Where Wizards Stay Up Late*, Hafner and Lyon.
- "The Mother of All Demos" (video, 1968). Watch it. Then ask yourself what's new since then.
- The Computer History Museum's oral histories, free online.
