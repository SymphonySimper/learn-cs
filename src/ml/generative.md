# Generative models

Up to now, a picture went in and a label came out. Now the other way round: "a fox in a spacesuit" in, picture out. Mathematically: learn the *distribution* of all pictures, and draw a new one from it.

The difficulty: of all the possible pixel patterns, almost everything is noise. Real pictures are a vanishingly thin surface in a huge space. How do you find your way there?

## Four ways

**Autoregressive**: one after another, each depending on the previous ones. Language models. They are exact, but slow.

**VAE** (variational autoencoder): squeeze the picture into a few numbers (**latent**) and unpack it, and see to it that this space is without gaps. Then draw random numbers and unpack them. Clean mathematics, somewhat blurred pictures.

**GAN** (2014): a forger plays against a detective. The *generator* makes pictures, and the *discriminator* tries to expose them. Both get better. Sharp and fast, but hard to train: they get out of balance, or the generator always makes the same picture (**mode collapse**).

**Diffusion** (since 2020): the method behind most image generators.

## Diffusion

Destroying is easy: add a little noise 1000 times, and only noise is left. If a network learns to undo *one* small step, you can begin with pure noise and walk back to a picture.

Training is astonishingly simple:

1. Take a real picture \\( x_0 \\), a random time \\( t \\), and noise \\( \epsilon \\).
2. Mix: \\( x_t = \sqrt{\bar\alpha_t}\\, x_0 + \sqrt{1 - \bar\alpha_t}\\, \epsilon \\).
3. Show the network \\( x_t \\) and \\( t \\). It should guess \\( \epsilon \\).
4. Loss: squared error.

So this is ordinary regression. There is no opponent, and nothing can collapse.

The following program does it in one dimension. The "pictures" are numbers that lie around −2 or +2. Instead of a network, we calculate the best possible guess directly from the data, which in one dimension is possible:

```python
import math, random
random.seed(6)
data = [random.choice([-2.0, 2.0]) + random.gauss(0, 0.3) for _ in range(300)]
T = 100
keep = [math.cos(t / T * math.pi / 2) ** 2 for t in range(T + 1)]                    # share of signal left at time t

def guess_clean(x, t):
    """What was the original, given the noisy x? This is what the network has to learn."""
    a, s2 = math.sqrt(keep[t]), max(1 - keep[t], 1e-9)
    far = [-(x - a * d) ** 2 / (2 * s2) for d in data]
    top = max(far); w = [math.exp(f - top) for f in far]
    return sum(wi * d for wi, d in zip(w, data)) / sum(w)

def generate(show=False):
    x, seen = random.gauss(0, 1), []
    for t in range(T - 1, 0, -1):
        clean = guess_clean(x, t)
        noise = (x - math.sqrt(keep[t]) * clean) / math.sqrt(1 - keep[t])
        x = math.sqrt(keep[t - 1]) * clean + math.sqrt(1 - keep[t - 1]) * noise      # one step back (DDIM)
        if t % 20 == 1: seen.append(round(x, 2))
    return (x, seen)

for _ in range(3): print("path of a sample:", generate()[1])
new = [generate()[0] for _ in range(200)]
for low in range(-3, 3):
    bar = lambda v: "#" * round(40 * sum(low <= x < low + 1 for x in v) / len(v))
    print(f"{low:>2}..{low + 1:<2} data {bar(data):<21} generated {bar(new)}")
```

```output
path of a sample: [0.11, 0.17, 0.62, 1.25, 1.55]
path of a sample: [-0.46, -0.78, -1.31, -1.72, -1.9]
path of a sample: [-1.23, -1.65, -2.0, -2.17, -2.19]
-3..-2 data ############          generated ##############
-2..-1 data #########             generated ########
-1..0  data                       generated 
 0..1  data                       generated 
 1..2  data ###########           generated ##########
 2..3  data #########             generated ########
```

From formless noise come numbers with the same distribution as the data. With pictures it is the same, only in a million dimensions.

## To Stable Diffusion

- **Latent diffusion**: not on pixels, but in the space of a VAE that is 48 times smaller. This brought it onto home computers.
- **Text**: put through a text encoder (CLIP, T5), and fed in via cross-attention at each layer.
- **Classifier-free guidance**: guess once *with* and once *without* text, and exaggerate the difference: \\( \epsilon = \epsilon_\text{without} + w\\, (\epsilon_\text{with} - \epsilon_\text{without}) \\). With \\( w \approx 7 \\) it follows the text closely, but gets more uniform.
- **Fewer steps**: better solvers, **flow matching** (learn straight paths), **distillation** (a pupil learns to make several steps at once): from 1000 to 1–30.
- The network: first U-Net, now mostly a transformer (DiT).

Extensions: **img2img** (don't begin with pure noise), **inpainting** (only an area), **ControlNet** (specify pose or edges), **LoRA** (a small additional file for a style or person).

**Video** is the same with time as a third axis, sound with spectrograms. Proteins and molecules also work.

## Questions around it

- **Copyright** of the training data: in dispute, being fought over in court.
- **Forgery**: faces, voices. Counter-measures: signed origin (**C2PA**), invisible watermarks. "Recognising" afterwards is unreliable.
- **Prejudices** of the data are amplified: "a doctor" → a man.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Generative / discriminative | Models the data / only the boundary |
| Latent space | Space of the compressed descriptions |
| Mode collapse | Always the same outputs |
| Denoising, sampler, steps | Removing noise; method; number of steps |
| CFG scale | How closely to the text |
| Checkpoint, LoRA | Weights; small addition to them |
| FID | Measure of quality: how similar are the distributions? |
| Text-to-image, img2img | From text; from a picture |
| Seed | The initial noise, repeatable |

## Exercises

1. Reduce `T` to 5. What suffers?
2. Why are pictures from a VAE blurred, when it is trained with squared error?
3. Which of the four kinds would you use for real-time 60 fps, and why?

<details><summary>Answers</summary>

1. The distribution gets coarser, but it often still works surprisingly well: many steps are a luxury.
2. If several pictures are possible, their *mean* has the smallest squared error, and that is blurred.
3. GAN, or a diffusion model distilled to one step: only one pass per picture.

</details>

## Going deeper

- "The Illustrated Stable Diffusion", Jay Alammar.
- "What are Diffusion Models?", Lilian Weng.
- "Denoising Diffusion Probabilistic Models", Ho et al., 2020.
