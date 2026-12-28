# Neural networks and backpropagation

Now we build a neural network with everything that belongs to it, including the automatic calculation of derivatives, in under 100 lines. It is the same principle on which the largest models run.

## A neuron

\\[ a = g(w \cdot x + b) \\]

Weighted sum, then a bent function \\( g \\). That's a logistic regression. The name comes from biology, and the resemblance ends there.

## Why the bend?

A single neuron can only draw a straight boundary. It cannot learn XOR ("exactly one of the two"). In 1969, this observation helped to stop the research for years.

Several layers? Without the bend, it brings nothing: a line of a line is a line, \\( W_2 (W_1 x) = (W_2 W_1) x \\). Only the **activation** function makes layers worthwhile. The usual one is **ReLU**: `max(0, x)`. Simpler is hardly possible.

**Universal approximation**: one hidden layer with enough neurons can approximate any continuous function. (It doesn't say how many, or whether you will find the weights.) *Deep* rather than wide networks need fewer, since they build something from something: edges → shapes → eyes → faces.

## Backpropagation

For training, we need the derivative of the loss with respect to *each* weight, and there may be billions. One by one would be hopeless.

The **chain rule**, applied from back to front, gives all of them in *one* pass, which costs about as much as two or three times calculating the output. That is **backpropagation**: dynamic programming on the computation graph.

Each operation only needs to know: "if my output counts so much, how much do my inputs count?"

- `c = a + b`: passes the same value on to both.
- `c = a * b`: to `a` goes × b, to `b` goes × a.
- `c = relu(a)`: passes the value on if a > 0, otherwise 0.

```python
import math, random
random.seed(1)

class Value:
    """A number that remembers where it came from."""
    def __init__(self, data, parents=()):
        self.data, self.grad, self.parents = data, 0.0, parents          # parents: (value, local derivative)
    def __add__(self, o):
        o = o if isinstance(o, Value) else Value(o)
        return Value(self.data + o.data, ((self, 1.0), (o, 1.0)))
    def __mul__(self, o):
        o = o if isinstance(o, Value) else Value(o)
        return Value(self.data * o.data, ((self, o.data), (o, self.data)))
    __radd__, __rmul__ = __add__, __mul__
    def tanh(self): t = math.tanh(self.data); return Value(t, ((self, 1 - t * t),))
    def backward(self):
        order, seen = [], set()
        def visit(v):                                                      # topological sorting
            if v not in seen:
                seen.add(v)
                for p, _ in v.parents: visit(p)
                order.append(v)
        visit(self)
        self.grad = 1.0
        for v in reversed(order):
            for p, d in v.parents: p.grad += d * v.grad                    # the chain rule. That is all.

x, y = Value(3.0), Value(4.0)
(x * y + x * x).backward()
print("derivatives of x*y + x*x at (3, 4):", x.grad, y.grad)

class Network:
    def __init__(self, *sizes):
        self.layers = [[[Value(random.uniform(-1, 1)) for _ in range(a + 1)] for _ in range(b)]
                       for a, b in zip(sizes, sizes[1:])]
    def __call__(self, x):
        for layer in self.layers:
            x = [sum((w * v for w, v in zip(n, x)), n[-1]).tanh() for n in layer]      # n[-1]: bias
        return x[0]
    def weights(self): return [w for layer in self.layers for n in layer for w in n]

xor = [((0, 0), -1), ((0, 1), 1), ((1, 0), 1), ((1, 1), -1)]
net = Network(2, 4, 1)
print(len(net.weights()), "weights")
for step in range(301):
    loss = sum((net(x) + -y) * (net(x) + -y) for x, y in xor)
    for w in net.weights(): w.grad = 0.0
    loss.backward()
    for w in net.weights(): w.data -= 0.1 * w.grad
    if step % 100 == 0: print(f"step {step:>3}: loss {loss.data:.4f}")
print({x: round(net(x).data, 2) for x, _ in xor})
```

```output
derivatives of x*y + x*x at (3, 4): 10.0 3.0
17 weights
step   0: loss 4.3126
step 100: loss 0.0295
step 200: loss 0.0108
step 300: loss 0.0063
{(0, 0): -0.97, (0, 1): 0.96, (1, 0): 0.96, (1, 1): -0.96}
```

PyTorch, JAX and the others do exactly this, only with whole matrices rather than single numbers, and on GPUs.

(This is **reverse-mode automatic differentiation**. It's neither numerical, \\( (f(x+h) - f(x))/h \\), nor symbolic, but exact, and works through loops and conditions.)

## In matrices

A layer calculates \\( a = g(Wx + b) \\). For a whole batch, it is \\( A = g(XW + b) \\). So training is above all **matrix multiplication**, which is precisely what GPUs can do.

## In PyTorch

```python,no_run
import torch
from torch import nn

model = nn.Sequential(nn.Linear(784, 256), nn.ReLU(), nn.Linear(256, 10))
optimiser = torch.optim.AdamW(model.parameters(), lr=1e-3)

for images, labels in loader:                      # images: (batch, 784)
    logits = model(images)
    loss = nn.functional.cross_entropy(logits, labels)
    optimiser.zero_grad()                          # otherwise gradients add up
    loss.backward()
    optimiser.step()
```

These last five lines are the same in *every* training program in the world.

The most frequent errors: wrong **shapes** (write them beside each line), forgotten `zero_grad`, softmax applied twice (`cross_entropy` expects logits), forgotten `model.eval()` when testing.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Neuron, unit, layer | Weighted sum with a bend; many side by side |
| MLP, fully connected, dense | Network in which everything is connected with everything |
| Activation, ReLU, GELU, tanh | The bend |
| Forward / backward pass | Calculating; propagating derivatives |
| Computation graph | Who arises from whom |
| Autograd | Automatic differentiation |
| Tensor, shape | Multidimensional array; its measurements |
| Depth, width | Number of layers; neurons per layer |
| Hidden layer | Between input and output |

## Exercises

1. Add `relu` and `exp` to `Value`.
2. Check the gradients numerically: \\( (L(w+h) - L(w-h))/2h \\). (**Gradient check**)
3. Remove `tanh`. Can the network still learn XOR?

<details><summary>Answers</summary>

1. `Value(max(0, d), ((self, float(d > 0)),))` and `e = math.exp(d); Value(e, ((self, e),))`.
3. No. All outputs approach 0, the mean, with a loss of 4.

</details>

## Going deeper

- "The spelled-out intro to neural networks and backpropagation: building micrograd", Andrej Karpathy (video). It's the model for this chapter; watch the entire series.
- *Neural Networks and Deep Learning*, Michael Nielsen. Free online.
- *Understanding Deep Learning*, Simon Prince. Free online, up to date, with good pictures.
