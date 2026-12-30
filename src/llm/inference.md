# Inference: fast and affordable

If rounding weights to 4 bits is new to you, begin with [quantisation, step by step](quantisation-by-hand.md).

A model is trained once and used billions of times. So the question of how to generate tokens quickly and cheaply decides whether it's of any use. Much of the machine part returns here.

## Two phases

1. **Prefill**: read the prompt. All tokens in parallel: the GPU has its hands full (*compute-bound*). Determines the **time to first token**.
2. **Decode**: write, *one token after another*. For each one, all the weights must go past the arithmetic units. Limited by the *memory bandwidth*.

Here is the estimate for one user:

\\[ \text{tokens per second} \approx \frac{\text{memory bandwidth}}{\text{size of the weights used per token}} \\]

A 7-billion model in 4 bits (≈ 4 GB) on a laptop with 100 GB/s: about 25 per second. No more, no matter how many cores you have.

## KV cache

Without a cache, for the 1000th token you'd have to calculate the keys and values of the other 999 anew. So keep them. This makes writing linear, but costs memory:

```python
def kv_cache_gb(layers, kv_heads, head_size, tokens, bytes_each=2):
    return 2 * layers * kv_heads * head_size * tokens * bytes_each / 1e9          # 2: key and value

# A model of the size of Llama 3 8B: 32 layers, 32 heads of 128, keys and values shared by groups of 4
for tokens in (1_000, 8_000, 128_000):
    print(f"{tokens:>7} tokens: {kv_cache_gb(32, 32, 128, tokens):6.2f} GB, with shared heads {kv_cache_gb(32, 8, 128, tokens):6.2f} GB")

def speed(weights_gb, bandwidth_gb_s, users, cache_gb):
    per_step = (weights_gb + users * cache_gb) / bandwidth_gb_s                     # read weights once for all
    return 1 / per_step, users / per_step
for users in (1, 8, 64):
    each, total = speed(16, 3000, users, kv_cache_gb(32, 8, 128, 2000))
    print(f"{users:>3} users: {each:5.0f} tokens/s each, {total:6.0f} in total")
```

```output
   1000 tokens:   0.52 GB, with shared heads   0.13 GB
   8000 tokens:   4.19 GB, with shared heads   1.05 GB
 128000 tokens:  67.11 GB, with shared heads  16.78 GB
  1 users:   184 tokens/s each,    184 in total
  8 users:   166 tokens/s each,   1326 in total
 64 users:    92 tokens/s each,   5858 in total
```

The second half shows the most important trick of the servers.

## Batching

If the weights go past anyway, use them for many users at the same time. 64 users: each gets somewhat less, but in total it's dozens of times more. **Continuous batching**: new requests join at each step, finished ones leave. Nobody waits for the longest.

**PagedAttention** (vLLM): manage the KV cache like virtual memory, in small pages with a table, rather than reserving the maximum for each. Straight from the operating systems part.

**Prefix caching**: many requests begin with the same system prompt. Calculate it once, use it for everyone. That's why providers charge much less for repeated beginnings, and why you should put *what stays the same at the front* and what changes at the back.

## Making it smaller

- **Quantisation** ([by hand](quantisation-by-hand.md)): 16 → 8 → 4 bits per weight. Hardly noticeable at 8, small losses at 4, clearly visible below. (Names you will see are GPTQ, AWQ and GGUF.)
- **Distillation**: a small model learns from the answers of a large one.
- **MoE**: only a part of the weights per token.

```python
import random
random.seed(1)
weights = [random.gauss(0, 0.02) for _ in range(4096)]
def quantise(block, bits):                                           # one scale per block of 32
    top = max(abs(w) for w in block); steps = 2 ** (bits - 1) - 1
    return [round(w / top * steps) * top / steps for w in block]
for bits in (8, 4, 2):
    q = [v for i in range(0, 4096, 32) for v in quantise(weights[i:i + 32], bits)]
    error = (sum((a - b) ** 2 for a, b in zip(weights, q)) / sum(a * a for a in weights)) ** 0.5
    print(f"{bits} bits: {error:6.1%} error, 8 billion weights = {8 * bits / 8 + 8 * 16 / 32 / 8:.1f} GB")
```

```output
8 bits:   0.5% error, 8 billion weights = 8.5 GB
4 bits:   9.6% error, 8 billion weights = 4.5 GB
2 bits:  66.2% error, 8 billion weights = 2.5 GB
```

## Speculative decoding

Checking is faster than writing, since it is parallel. So a small model guesses 5 tokens ahead, and the large one checks them all in *one* pass. It accepts what it would have said itself. The result is *exactly* distributed as without the trick, and 2–3 times faster. It's the branch prediction of the CPU, again.

## Choosing the next token

The model gives probabilities. What do you do with them?

- **Greedy**: always the most likely. Dull, tends to repeat.
- **Temperature** \\( T \\): divide the logits by it. Below 1, the model keeps more to the likely words. Above 1, it gets wilder. 0 = greedy.
- **Top-p** (nucleus): only from the most likely ones that together make up p%. **Top-k** chooses only from the best k.

Even with temperature 0, answers aren't always identical: with other batches, floating-point sums are added in a different order.

**Structured output**: forbid at each step all tokens that would violate the JSON schema or the grammar (set their logits to −∞). Guarantees the *form*, never the content. An automaton from the theory part runs along.

## Running it yourself

- **Laptop**: use llama.cpp, Ollama or LM Studio. What counts is memory: with 4 bits, half a gigabyte per billion weights, plus cache.
- **Server**: use vLLM, SGLang or TensorRT-LLM.
- **API**: only worth replacing if you have steady high load or strict data protection. An idle GPU also costs money.

**Saving costs**: a small model for easy cases, a large one for difficult ones; use prefix caching; keep prompts short; limit the length of the answer (output tokens usually cost a multiple of input tokens); batch interfaces for what is not urgent.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Prefill, decode | Reading; writing |
| TTFT, TPOT | Time to first token; time per further one |
| KV cache | Stored keys and values |
| Continuous batching | Joining and leaving at each step |
| Prompt / prefix caching | Reusing the calculated beginning |
| Quantisation, GGUF, Q4 | Fewer bits; file format; 4 bits |
| Speculative decoding, draft model | Guess and check; the small guesser |
| Temperature, top-p, top-k | Controls of chance |
| Constrained decoding | Only allowed tokens |

## Exercises

1. Which model size (4 bits) does a graphics card with 24 GB and 1000 GB/s manage, and how fast?
2. Why does streaming make a chat appear so much faster, even though the total time is the same?
3. Two prompts differ only by the date in the *first* line. What does this do to the prefix cache?

<details><summary>Answers</summary>

1. About 35–40 billion weights (≈ 20 GB) and room for the cache; about 50 tokens/s.
2. You see something after the TTFT, and it writes faster than one reads.
3. Useless from the first different token on. Move the date to the end.

</details>

## Going deeper

- "How continuous batching enables 23x throughput in LLM inference" (Anyscale).
- "Efficient Memory Management for Large Language Model Serving with PagedAttention", Kwon et al.
- "Transformer Inference Arithmetic", Kipply Chen.
- "How to Scale Your Model" (Google DeepMind): free online book.
