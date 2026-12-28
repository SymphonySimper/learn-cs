# Complexity: P, NP and beyond

Computability asks what is possible. **Complexity theory** asks what is possible with limited time and memory. You have already met the practical side in "Hard problems". Here is the theory below it.

## Classes

Problems are sorted by the resources that the best possible algorithm needs, as the input length n grows.

| Class | Meaning |
|---|---|
| **L** | logarithmic memory |
| **P** | polynomial time |
| **NP** | a "yes" can be checked in polynomial time |
| **co-NP** | a "no" can be checked in polynomial time |
| **PSPACE** | polynomial memory |
| **EXP** | exponential time |

\\[ L \subseteq P \subseteq NP \subseteq PSPACE \subseteq EXP \\]

We know that P ≠ EXP. So at least one of these steps is a real one, but nobody has been able to prove which.

Why does the definition say **polynomial**? It is robust: any reasonable machine can simulate another with polynomial overhead, and polynomials of polynomials are polynomials. And in practice, problems in P usually turn out to have algorithms with small exponents.

## NP: finding and checking

A problem is in NP if each "yes" has a short **certificate** (or witness) that can be checked quickly. For Sudoku it is the filled grid. For "is this number composite?" it is a factor.

NP stands for *nondeterministic polynomial*: solvable in polynomial time by a machine that may guess correctly.

**P versus NP** asks: if solutions are easy to check, are they also easy to find? Everyday life suggests no: judging a proof, a melody or a design is easier than creating it. But nobody can prove it, and there is a million-dollar prize. If P = NP with a practical algorithm, most cryptography would collapse, and perfect schedules, protein designs and mathematical proofs would come at the push of a button.

## NP-completeness

**Reduction**: A reduces to B if you can translate every instance of A into one of B, in polynomial time, with the same answer. Then B is at least as hard as A.

The **Cook–Levin theorem** (1971): *every* problem in NP reduces to **SAT**, the question whether a Boolean formula can be made true. The idea: the work of a checking machine, step by step, can be written as one big formula. The formula can be satisfied exactly if there is a certificate that the machine accepts.

From there it spreads. SAT reduces to 3-SAT, that to clique, that to vertex cover, and so on, to thousands of problems.

*Example: 3-SAT to clique.* Formula: (a ∨ b ∨ ¬c) ∧ (¬a ∨ c ∨ b) ∧ … with k clauses. Make a node for each literal in each clause. Join two nodes if they are in different clauses and do not contradict each other (a and ¬a do). A clique of size k chooses one literal from each clause without contradiction, which is precisely a satisfying assignment.

To show that *your* problem is NP-hard, reduce a *known hard* problem **to** it. Going in the other direction proves nothing, and this is the usual mistake.

## Beyond NP

**PSPACE** contains games: does White have a winning strategy, on an n × n board? The certificate would be a huge tree of moves and replies. The standard complete problem is **QBF**: formulas with alternating "for all" and "there exists". (Chess and Go with their unusual rules are even EXP-complete.)

**Counting** (#P): not "is there a solution?" but "how many are there?". It is much harder. Counting perfect matchings is #P-complete, though finding one is easy.

**Randomness.** **BPP** contains problems solvable in polynomial time with a small error. Most experts believe that BPP = P: that chance does not help fundamentally. The history of prime testing supports it. For decades there was only a random algorithm, and in 2002 a deterministic one was found (AKS).

**Quantum**: **BQP** is what quantum computers do efficiently. It contains factoring. It is *not* believed to contain NP-complete problems. "Quantum computers try all solutions at once" is a misunderstanding.

**Interaction.** If you may ask questions of an all-knowing but untrustworthy being, how much can you verify? You can verify as much as PSPACE contains (**IP = PSPACE**). From this grew **zero-knowledge proofs**, in which you convince someone that you know something and reveal nothing else. See advanced cryptography.

**Parallelism.** **NC** is what can be solved very fast with many processors. **P-complete** problems probably cannot be parallelised well.

## Finer distinctions

"Polynomial" is coarse. n³ is hopeless for a billion items. **Fine-grained complexity** explains why nobody improves certain algorithms: under the **strong exponential time hypothesis**, edit distance cannot be done in essentially less than n².

**Memory** has its own surprises. Whether two nodes in an undirected graph are connected can be decided with logarithmic memory, less than you need to mark the visited nodes. And in 2025, Ryan Williams showed that any computation taking time t can be done in roughly \\( \sqrt{t} \\) memory, a big improvement over what had stood for fifty years.

**Communication complexity** counts the bits that two parties must exchange. It gives lower bounds for data structures and distributed algorithms.

## Why it cannot be settled easily

Proving that something is *hard* means excluding every algorithm, including those nobody has thought of. There are even theorems showing that the known methods of proof cannot settle P versus NP (**relativisation**, **natural proofs**, **algebrisation**).

## Jargon you can now read

| Term | Meaning |
|---|---|
| Complexity class | Problems that need the same kind of resources |
| Certificate, witness | A short proof of "yes" |
| Karp reduction | Translating instances in polynomial time |
| SAT, 3-SAT | The original NP-complete problems |
| PSPACE | With polynomial memory; home of games |
| #P | Counting solutions |
| BPP, BQP | Efficient with randomness; efficient with a quantum computer |
| Oracle | An imagined black box that answers a question at once |
| Average-case hardness | Hard for random inputs, as cryptography needs |

## Exercises

1. "Is n prime?", with n given in binary. Why is trial division up to √n *not* polynomial?
2. Show: if P = NP, then you can not only decide SAT but also *find* a satisfying assignment fast.
3. A colleague proves that their problem is hard by translating it into SAT. What is wrong?
4. Is the travelling salesman question "is this tour the *shortest*?" obviously in NP?

<details><summary>Answers</summary>

1. The input length is the number of bits b, and √n = \\( 2^{b/2} \\), which is exponential in b.
2. Set the first variable to true and ask whether the rest is satisfiable. If not, set it to false. Go on with the next. That takes n questions.
3. The direction. This shows only that the problem is *not harder* than SAT.
4. No. What would be a short proof that no better tour exists? It is in co-NP: a shorter tour disproves it.

</details>

## Going deeper

- *Computational Complexity: A Modern Approach*, Arora and Barak. A draft is free.
- *Quantum Computing Since Democritus*, Scott Aaronson, and his blog.
- "P vs. NP and the Computational Complexity Zoo" (video by hackerdashery).
