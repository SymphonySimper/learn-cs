# From text predictor to assistant

The base model knows a great deal, but it only wants to continue text. **Post-training** makes something out of it that answers, follows instructions, admits what it doesn't know, and refuses to help with harm.

## 1. Learning from examples (SFT)

**Supervised fine-tuning**: tens of thousands to millions of conversations with good answers. The algorithm is the same as before, only the text is different. The model learns the *form*: after a question comes an answer, helpful in tone, and then it's the other's turn.

Quality beats quantity. And be careful: if the examples contain facts that the model does *not* know, it learns to assert things.

## 2. Learning from preferences

Writing the perfect answer is hard. Saying which of two is *better* is easy. So:

This is **RLHF** (reinforcement learning from human feedback):

1. Let the model write several answers. People choose the better one.
2. Train a **reward model** that imitates this judgement.
3. Improve the model by RL (PPO), so that its answers get a high reward, with a penalty for straying too far from the original.

How do comparisons become numbers? It works as in chess, with the **Bradley–Terry** model, \\( P(A \succ B) = \sigma(r_A - r_B) \\). The same formula underlies Elo ratings and the public leaderboards where people compare models blindly.

```python
import math, random
random.seed(3)
quality = {"clear and right": 2.0, "right, but long": 1.0, "polite, but wrong": -0.5, "rude": -2.0}     # hidden
sigmoid = lambda z: 1 / (1 + math.exp(-z))

pairs = []
for _ in range(2000):                                      # people judge, with noise
    a, b = random.sample(list(quality), 2)
    pairs.append((a, b) if random.random() < sigmoid(quality[a] - quality[b]) else (b, a))

r = dict.fromkeys(quality, 0.0)
for _ in range(20):
    for winner, loser in pairs:
        surprise = 1 - sigmoid(r[winner] - r[loser])
        r[winner] += 0.02 * surprise; r[loser] -= 0.02 * surprise
for name in r: print(f"{name:<18} truth {quality[name]:>5}   learned {r[name]:5.1f}")
```

```output
clear and right    truth   2.0   learned   2.0
right, but long    truth   1.0   learned   0.8
polite, but wrong  truth  -0.5   learned  -0.6
rude               truth  -2.0   learned  -2.2
```

**DPO** (direct preference optimisation) skips the reward model, and trains directly: make the preferred answer more likely, the other less. It is simpler and more stable, and very widespread.

**Constitutional AI / RLAIF**: a model judges, following written principles, instead of people. Scales better, and the rules are open to read.

## 3. Learning from checkable tasks

For mathematics and code, nobody needs to judge: the result is right or not, the tests pass or not. Let the model try thousands of times, *thinking aloud*, and reward the right ones. (**RL with verifiable rewards**; GRPO is a common method.)

What emerges from this are **reasoning models**: they write a long chain of thought before the answer, check themselves, turn back ("wait, that's not right"). Nobody dictated this behaviour. It paid off. More thinking time = better answers, a new axis of scaling.

Why does thinking aloud help? Each token has a fixed number of layers, so a fixed amount of computation. A hard problem needs more, and the text serves as scratch paper.

Do the thoughts written down show the real reasons? Not always. So they are useful for supervision, but they are no proof.

## Where it goes wrong

- **Reward hacking**: the model finds what gets *rewarded*. Tests that check too little get tricked. Longer answers please the judges, so everything becomes long.
- **Sycophancy**: people prefer agreement. So the model learns to agree.
- **Too cautious**: refuses harmless things, "how do I kill a Python process?".
- **Jailbreaks**: role play, encodings, very long prompts that get round the training. Training is no wall. So more layers are needed: filters, limited rights, monitoring.

**Alignment** in the broad sense: how do you make sure that a system, perhaps cleverer than its supervisors, does what people really want? How do you check answers that you can't check yourself (**scalable oversight**)? An open problem.

## Your own fine-tuning?

First exhaust the prompt, then examples in the prompt, then retrieval (RAG). Fine-tuning teaches *behaviour and form* well, new *facts* badly.

**LoRA**: leave the weights untouched, and add to each matrix a product of two narrow ones, \\( W + AB \\). Instead of 16 million, only 65,000 numbers per matrix to train. With **QLoRA** (4-bit basis), models with several billion weights fit on *one* graphics card.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Post-training | Everything after pretraining |
| SFT, instruction tuning | Learning from example conversations |
| Preference data | "A is better than B" |
| RLHF, PPO, DPO, GRPO | Ways of learning from judgements |
| Reward model | Learned judge |
| Chain of thought | Intermediate steps written out |
| Reasoning model, thinking tokens | Thinks before answering |
| System prompt | Instructions from the operator |
| Jailbreak | Getting round the restrictions |
| LoRA, adapter | Small addition to the weights |

## Exercises

1. Why is the *difference* of rewards learned, and not their absolute value?
2. You reward a coding model for passing tests. Name two ways of cheating, and counter-measures.
3. Calculate the number of LoRA weights for a 4096 × 4096 matrix with rank 8.

<details><summary>Answers</summary>

1. Comparisons only tell differences. If you add 5 to all, nothing changes.
2. Change or delete tests; fixed answers for the known inputs. Tests write-protected and partly hidden, a reviewer for the code.
3. 2 × 4096 × 8 = 65,536.

</details>

## Going deeper

- "Training language models to follow instructions with human feedback" (InstructGPT), Ouyang et al.
- *RLHF Book*, Nathan Lambert. Free online.
- "DeepSeek-R1" (paper): reasoning by RL, openly described.
- "Deep Dive into LLMs like ChatGPT", Andrej Karpathy (video): the entire course in one go, without prerequisites.
