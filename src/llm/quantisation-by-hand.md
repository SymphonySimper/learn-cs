# Quantisation, step by step

A model is a long list of numbers, its **weights**. If you store each number with fewer digits, the model gets smaller, and it often gets faster too. This is called **quantisation**. In this chapter you round eight weights by hand, see what breaks, and then repair it with training. The [next chapter](inference.md) uses the result.

## Why bother?

A model with 8 billion weights in `f32` needs 4 bytes for each weight. That is 32 GB, which is more than most laptops can hold. With 4 bits for each weight, it is about 4 GB.

It also gets faster. To write one word, the computer must read all the weights from memory, and that reading is usually the slow part. An eighth of the bytes means an eighth of the reading.

The price is accuracy, because a rounded number is a slightly wrong number. So the question of this chapter is: how wrong, and does it matter?

## Rounding eight weights

Here are eight weights. We want to store each one in 4 bits.

```text
0.70   -0.32   0.06   0.14   0.23   -0.04   -0.58   0.41
```

Four bits have only 16 patterns. We use them for the whole numbers from −7 to 7. (That is 15 values. We leave one pattern unused, so that both sides are equally long.) But our weights are not whole numbers. So we need a ruler that translates between the two.

**Step 1: find the largest weight, ignoring the sign.** It is 0.70.

**Step 2: calculate the scale.** The largest weight should become 7, the largest whole number we have. So one step on our ruler is 0.70 / 7 = 0.1. This step size is called the **scale**.

**Step 3: divide each weight by the scale, and round.** These whole numbers are what we store.

**Step 4: to use a weight, multiply it by the scale again.** This is called **dequantising**.

```text
weight        0.70  -0.32   0.06   0.14   0.23  -0.04  -0.58   0.41
÷ 0.1          7.0   -3.2    0.6    1.4    2.3   -0.4   -5.8    4.1
rounded          7     -3      1      1      2      0     -6      4    ← stored, 4 bits each
× 0.1         0.70  -0.30   0.10   0.10   0.20   0.00  -0.60   0.40    ← used
error         0.00  +0.02  +0.04  -0.04  -0.03  +0.04  -0.02  -0.01
```

Look at the last row. No error is larger than 0.05, which is half a step. That is always so, because rounding goes to the *nearest* mark on the ruler. A finer ruler has smaller steps, and so smaller errors.

Look also at 0.06 and 0.14. They were different, and now both are 0.10. The difference is gone, and no calculation can bring it back. Quantisation loses information.

## What we saved

Two 4-bit numbers fit in one byte. The first two are 7 and −3. In [two's complement](../machine/bits.md) with 4 bits, they are `0111` and `1101`, so together they are the byte `0111 1101`.

```text
before:   8 weights × 32 bits                          = 256 bits
after:    8 weights ×  4 bits  +  the scale (16 bits)  =  48 bits
```

Do not forget the scale. Without it, nobody knows what "7" means. Here it is shared by only 8 weights, so it costs 2 extra bits for each weight. Shared by 32 weights, it would cost only half a bit.

## Does the answer still come out right?

Nobody looks at single weights. What counts is the output of the neuron, the [weighted sum](../ml/neural-networks.md). Take these eight inputs:

```text
inputs             1      1      2      1      2      1      1      1

exact weights    0.70 - 0.32 + 0.12 + 0.14 + 0.46 - 0.04 - 0.58 + 0.41  =  0.89
rounded          0.70 - 0.30 + 0.20 + 0.10 + 0.40 + 0.00 - 0.60 + 0.40  =  0.90
```

Six of the eight products changed by 0.02 or more, but the sum changed by only 0.01. Some errors go up and some go down, so they partly cancel. This is the main reason why such rough numbers work at all.

It is a tendency and not a promise. With other inputs, the errors can also add up.

## The same as a program

```python
weights = [0.70, -0.32, 0.06, 0.14, 0.23, -0.04, -0.58, 0.41]
inputs = [1, 1, 2, 1, 2, 1, 1, 1]

def quantise(weights, bits):
    largest_int = 2 ** (bits - 1) - 1                    # 4 bits: 7
    scale = max(abs(w) for w in weights) / largest_int
    return [round(w / scale) for w in weights], scale

def neuron(weights): return sum(w * x for w, x in zip(weights, inputs))

print(f"exact output {neuron(weights):.2f}")
for bits in (8, 4, 3, 2):
    stored, scale = quantise(weights, bits)
    used = [q * scale for q in stored]
    worst = max(abs(a - b) for a, b in zip(weights, used))
    print(f"{bits} bits: scale {scale:.4f}, worst error {worst:.3f}, output {neuron(used):.2f}, stored {stored}")
```

```output
exact output 0.89
8 bits: scale 0.0055, worst error 0.002, output 0.89, stored [127, -58, 11, 25, 42, -7, -105, 74]
4 bits: scale 0.1000, worst error 0.040, output 0.90, stored [7, -3, 1, 1, 2, 0, -6, 4]
3 bits: scale 0.2333, worst error 0.113, output 1.17, stored [3, -1, 0, 1, 1, 0, -2, 2]
2 bits: scale 0.7000, worst error 0.320, output 0.70, stored [1, 0, 0, 0, 0, 0, -1, 1]
```

The line for 4 bits is what we did by hand. With 2 bits, only −1, 0 and 1 are left, and most of the weights have become 0.

## One large weight spoils the ruler

Now change one single weight: the first is 7.0 instead of 0.70. The scale becomes 7.0 / 7 = 1.0, and the other seven must use this coarse ruler too:

```text
weight        7.00  -0.32   0.06   0.14   0.23  -0.04  -0.58   0.41
stored           7      0      0      0      0      0     -1      0
```

Six weights have become 0. The one large value, an **outlier**, has taken the whole ruler for itself.

The answer is to use many short rulers instead of one long one. Cut the weights into **blocks** (or **groups**) of, say, 32 or 64, and give each block its own scale. An outlier then only spoils its own block. Smaller blocks are more accurate, but they need more scales, and so more memory.

You may also see a **zero point**. Our ruler has 0 in the middle, which wastes half of it if all values are positive. The zero point is a second stored number, which shifts the ruler to where the values are.

## When rounding goes wrong

So far we took a finished model and rounded it. This is **post-training quantisation** (PTQ). It is quick, and at 8 bits it is usually enough. But each weight is rounded alone, without asking what the others do. Here is a case where that fails.

A neuron has three weights, and its three inputs are all 1. The right answer is 4. Training found these weights, which are perfect:

```text
1.30 + 1.30 + 1.40 = 4.00
```

To keep the numbers easy, let the scale be 1, so we round to whole numbers:

```text
1 + 1 + 1 = 3          wrong by 1
```

All three were rounded down, so nothing cancelled. But the ruler is not to blame. The weights 1, 1 and 2 are also on it, and they give exactly 4. We only need a way to find them.

## Training with the rounding switched on

The idea of **quantisation-aware training** (QAT) is to let the model feel the rounding *while it can still learn*. We keep two versions of each weight:

- the **exact** weight, which training changes in small steps;
- the **rounded** weight, which is used to calculate the output.

There is one obstacle. Training needs the [derivative](../maths/derivatives.md): if I move this weight a little, how does the output change? With rounding, the answer is nearly always "not at all". 1.30 rounds to 1, and so does 1.31. The derivative is 0, so the weight never moves.

The trick is a white lie. When we calculate the output, we round. When we calculate the derivative, we pretend that we did not round. This is the **straight-through estimator**: the gradient goes straight through the rounding, as if it were not there. It is mathematically wrong, but it points in a useful direction.

Now by hand. The loss is (output − 4)². Its derivative for each weight is 2 × (output − 4) × input. The learning rate is 0.04.

```text
         exact weights        rounded     output   derivative        change
start    1.30  1.30  1.40     1  1  1        3     2 × (3-4) = -2    each + 0.08
step 1   1.38  1.38  1.48     1  1  1        3     2 × (3-4) = -2    each + 0.08
step 2   1.46  1.46  1.56     1  1  2        4     2 × (4-4) =  0    finished
```

In step 1, nothing seems to happen, because the rounded weights are still the same. But the exact weights remember the small pushes. In step 2, the third one crosses 1.5 and jumps to 2, and the answer is right.

Now look at the exact weights at the end. Their sum is 4.48, so *without* rounding the model has become worse. That does not matter, because we throw the exact weights away. Only 1, 1 and 2 are shipped.

```python
def train(weights, inputs, target, rate, straight_through):
    for step in range(4):
        rounded = [round(w) for w in weights]
        output = sum(w * x for w, x in zip(rounded, inputs))
        print(f"  step {step}: exact {[f'{w:.2f}' for w in weights]} rounded {rounded} output {output}")
        slope = 1 if straight_through else 0             # the true slope of round() is 0
        weights = [w - rate * 2 * (output - target) * x * slope for w, x in zip(weights, inputs)]

print("true derivative:")
train([1.3, 1.3, 1.4], [1, 1, 1], 4, 0.04, False)
print("straight through:")
train([1.3, 1.3, 1.4], [1, 1, 1], 4, 0.04, True)
```

```output
true derivative:
  step 0: exact ['1.30', '1.30', '1.40'] rounded [1, 1, 1] output 3
  step 1: exact ['1.30', '1.30', '1.40'] rounded [1, 1, 1] output 3
  step 2: exact ['1.30', '1.30', '1.40'] rounded [1, 1, 1] output 3
  step 3: exact ['1.30', '1.30', '1.40'] rounded [1, 1, 1] output 3
straight through:
  step 0: exact ['1.30', '1.30', '1.40'] rounded [1, 1, 1] output 3
  step 1: exact ['1.38', '1.38', '1.48'] rounded [1, 1, 1] output 3
  step 2: exact ['1.46', '1.46', '1.56'] rounded [1, 1, 2] output 4
  step 3: exact ['1.46', '1.46', '1.56'] rounded [1, 1, 2] output 4
```

## Does it work with more than three weights?

Here is a slightly larger test, with 16 weights. We begin with a model that is already perfect: its error is 0. Then we compare two ways of getting it down to few bits. The first only rounds it. The second trains it a little longer with the rounding switched on. The error is measured on examples that were not used for training, and it is the average over 20 different models.

```python
import random
random.seed(3)
N = 16

def make_examples(truth, count):
    out = []
    for _ in range(count):
        shared = random.gauss(0, 1)                      # the inputs resemble one another, as in much real data
        x = [shared + 0.5 * random.gauss(0, 1) for _ in range(N)]
        out.append((x, sum(w * v for w, v in zip(truth, x))))
    return out

def fake_quantise(weights, scale, top):                  # round, and go straight back to normal numbers
    return [max(-top, min(top, round(w / scale))) * scale for w in weights]

def error(weights, examples):
    return sum((sum(w * v for w, v in zip(weights, x)) - y) ** 2 for x, y in examples) / len(examples)

def qat(weights, scale, top, examples):
    best = None
    for _ in range(150):
        used, grad, loss = fake_quantise(weights, scale, top), [0.0] * N, 0.0
        for x, y in examples:
            miss = sum(w * v for w, v in zip(used, x)) - y            # calculated with the rounded weights
            loss += miss * miss
            for i in range(N): grad[i] += 2 * miss * x[i] / len(examples)
        if best is None or loss < best[0]: best = (loss, used)       # remember the best so far
        weights = [w - 0.01 * g for w, g in zip(weights, grad)]      # but the exact weights learn
    return best[1]

models = []
for _ in range(20):
    truth = [random.gauss(0, 1) for _ in range(N)]
    models.append((truth, make_examples(truth, 80), make_examples(truth, 200)))

for bits in (8, 4, 3, 2):
    top, plain, trained = 2 ** (bits - 1) - 1, 0.0, 0.0
    for truth, train_set, test_set in models:
        scale = max(abs(w) for w in truth) / top
        plain += error(fake_quantise(truth, scale, top), test_set) / len(models)
        trained += error(qat(truth, scale, top, train_set), test_set) / len(models)
    print(f"{bits} bits: only rounded {plain:.4f}, trained with rounding {trained:.4f}")
```

```output
8 bits: only rounded 0.0006, trained with rounding 0.0001
4 bits: only rounded 0.1410, trained with rounding 0.0365
3 bits: only rounded 0.3940, trained with rounding 0.2332
2 bits: only rounded 8.5206, trained with rounding 1.8383
```

At 8 bits, rounding does so little harm that extra training is hardly worth the trouble. At 4 bits, training with the rounding removes about three quarters of the error. At 2 bits it helps a lot too, but the model stays bad. Training finds the best marks on the ruler, but it cannot add new ones.

This is a small model with a single scale for all its weights, so do not carry these numbers over to a real one. What carries over is the pattern: the fewer the bits, the more the rounding hurts.

## Usual mistakes

- **Forgetting the scale.** The stored whole numbers mean nothing without it. It also takes up space, so "4 bits" is really about 4.5 with blocks of 32 and a 16-bit scale.
- **Judging by the error of the weights.** A small error in the weights can still hurt, and a large one can be harmless. Measure the model on its real task.
- **Expecting QAT to shrink the file.** It does not. With the same number of bits, the file has the same size. QAT only makes the model better at that size.
- **Rounding everything equally.** Some layers are more sensitive than others. It is common to keep those at 8 or 16 bits.

## A real example

TinyASR (2026) is a family of small speech recognition models from Telegram, and its training scripts are public. The model for English, Russian and Ukrainian takes 265 MB in `f32` and about 33 MB as shipped. That is an eighth, as you would expect from going from 32 bits to 4.

Its recipe uses what you have now seen. Most weights get 4 bits, in groups of 64 with a scale for each group. A few sensitive parts keep 8 bits. After normal training comes a short phase of quantisation-aware training.

**Which method is used when?** PTQ is the usual choice for large language models, because training them again is expensive. Better forms of it exist: **GPTQ** adjusts the weights that are not yet rounded, to make up for the error so far. **AWQ** protects the weights that matter most. Both look at a few example texts to do so, which is called **calibration**. QAT is worth its price if the model is small, if you have the training data, or if you want 4 bits or fewer.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Quantise, dequantise | Turn into small whole numbers; multiply back |
| Scale, zero point | Step size of the ruler; its shift |
| Block, group | Weights that share one scale |
| INT8, INT4 | Whole numbers with 8 or 4 bits |
| Outlier | One value far larger than the rest |
| PTQ | Post-training quantisation: rounding a finished model |
| QAT | Quantisation-aware training: training with the rounding switched on |
| Fake quantisation | Rounding and going straight back, during training |
| Straight-through estimator, STE | Pretending in the derivative that nothing was rounded |
| Calibration | Using a few examples to choose the rounding |

## Exercises

1. Quantise 0.30, −0.11, 0.21 and −0.04 to 3 bits by hand. (The whole numbers go from −3 to 3.)
2. A block has 64 weights with 4 bits each, and a 16-bit scale. How many bits is that for each weight? How large is a model with 8 billion weights?
3. In the QAT example, use a learning rate of 0.2 instead of 0.04. What happens in the first steps?
4. Why do we keep the exact weights during QAT, and not only the rounded ones?

<details><summary>Answers</summary>

1. The scale is 0.30 / 3 = 0.1. Divided: 3, −1.1, 2.1, −0.4. Stored: 3, −1, 2, 0. Used: 0.30, −0.10, 0.20, 0.00.
2. 4 + 16/64 = 4.25 bits. For 8 billion weights: 8 × 4.25 / 8 = 4.25 GB.
3. Each weight rises by 0.4, to 1.7, 1.7 and 1.8. All three round to 2, and the output is 6. Now the derivative is 4, so each weight falls by 0.8, to 0.9, 0.9 and 1.0. All round to 1, and the output is 3 again. The steps are so large that it jumps past the solution.
4. The pushes are much smaller than one step of the ruler. If we rounded after each push, 1.38 would go back to 1, and the push would be lost. The exact weights add the pushes up until one crosses the border.

</details>

## Going deeper

- "A White Paper on Neural Network Quantization", Nagel et al., 2021. Clear, practical, and covers both PTQ and QAT.
- "Quantization and Training of Neural Networks for Efficient Integer-Arithmetic-Only Inference", Jacob et al., 2017. Scale, zero point and QAT as they are used today.
- "Estimating or Propagating Gradients Through Stochastic Neurons for Conditional Computation", Bengio et al., 2013. The straight-through estimator.
- The training notes of [TinyASR](https://huggingface.co/TelegramMessenger/TinyASR/blob/main/train/README.md), a complete recipe with 4-bit QAT.
