# Vectors and matrices

If you learn one piece of maths for graphics, games and machine learning, learn this one. A GPU is, to a first approximation, a machine that multiplies matrices.

## Vectors

A **vector** is a list of numbers. Three ways of looking at it are all correct:

- **Geometry**: an arrow, with a length and a direction. (3, 4) is "3 right, 4 up".
- **Data**: a row of features. (size, rooms, age) describes a house.
- **Code**: an array of floats.

The number of entries is the **dimension**. You cannot picture 768 dimensions, and nobody else can either. Think in 2 or 3 and trust the algebra.

**Adding** goes entry by entry: put one arrow at the tip of the other. **Scaling** multiplies each entry: stretch the arrow. A single number is called a **scalar**, because it scales.

The **length**, or **norm**, is Pythagoras: \\( \lVert v \rVert = \sqrt{v_1^2 + v_2^2 + \dots} \\). Dividing a vector by its length gives a **unit vector**: pure direction, length 1. This is called **normalising**. (The zero vector has no direction, so check for it before you divide.)

## The dot product

Multiply matching entries and add up:

\\[ a \cdot b = \sum_i a_i b_i = \lVert a \rVert \lVert b \rVert \cos\theta \\]

The left form is how you compute it. The right form is what it means: **how much do two vectors point the same way?**

| Dot product | Angle between them |
|---|---|
| positive | less than 90°, roughly the same way |
| zero | exactly 90°: **perpendicular**, or **orthogonal** |
| negative | more than 90°, roughly opposite |

It does an astonishing amount of work:

- **Lighting.** The brightness of a surface is the dot product of its direction and the direction to the lamp.
- **Is the enemy in front of me?** The sign of (my direction) · (vector to the enemy).
- **Projection.** \\( a \cdot b \\), with b of length 1, is how far a reaches along b, like a shadow.
- **Similarity.** If two documents are turned into vectors, the dot product of the normalised vectors (**cosine similarity**) says how alike they are. Vector databases do exactly this.
- **A neuron** in a neural network is a dot product of inputs and weights.

## The cross product

Only in 3D: \\( a \times b \\) is a vector perpendicular to both, with a length equal to the area of the parallelogram between them.

\\[ a \times b = (a_y b_z - a_z b_y,\\; a_z b_x - a_x b_z,\\; a_x b_y - a_y b_x) \\]

It gives the **normal** of a triangle, which is the direction its surface faces. The order matters: \\( b \times a \\) points the other way.

In 2D, the number \\( a_x b_y - a_y b_x \\) tells you on which side b lies: positive means anticlockwise from a. Many geometry algorithms need nothing else.

## Matrices

A **matrix** is a rectangular table of numbers. An m × n matrix has m rows and n columns. What it *is* becomes clear when it meets a vector:

\\[ \begin{pmatrix} a & b \\\\ c & d \end{pmatrix} \begin{pmatrix} x \\\\ y \end{pmatrix} = x \begin{pmatrix} a \\\\ c \end{pmatrix} + y \begin{pmatrix} b \\\\ d \end{pmatrix} = \begin{pmatrix} ax + by \\\\ cx + dy \end{pmatrix} \\]

Look at the middle. **The columns are where the unit arrows land.** (1, 0) goes to the first column, (0, 1) goes to the second, and everything else follows. So a matrix *is* a transformation of space, one that keeps lines straight, keeps parallel lines parallel, and leaves the origin in place. That is a **linear** transformation.

Now you can write matrices by thinking instead of remembering:

| Transformation | Matrix |
|---|---|
| Do nothing (the **identity**, I) | \\( \begin{pmatrix} 1 & 0 \\\\ 0 & 1 \end{pmatrix} \\) |
| Double the width | \\( \begin{pmatrix} 2 & 0 \\\\ 0 & 1 \end{pmatrix} \\) |
| Mirror left and right | \\( \begin{pmatrix} -1 & 0 \\\\ 0 & 1 \end{pmatrix} \\) |
| Rotate by θ | \\( \begin{pmatrix} \cos\theta & -\sin\theta \\\\ \sin\theta & \cos\theta \end{pmatrix} \\) |

## Multiplying matrices is composing

If B transforms first and A second, the matrix that does both at once is AB. Read it **from right to left**, like \\( f(g(x)) \\).

The entry in row i and column j is the dot product of row i of A with column j of B. So the inner sizes must match: (m × n) times (n × p) gives m × p. When a machine learning library complains about shapes, this is the rule you broke.

```c
#include <math.h>
#include <stdio.h>

typedef struct { double m[2][2]; } Mat2;
typedef struct { double x, y; } Vec2;

Mat2 mul(Mat2 a, Mat2 b) {
    Mat2 r = {0};
    for (int i = 0; i < 2; i++)
        for (int j = 0; j < 2; j++)
            for (int k = 0; k < 2; k++)
                r.m[i][j] += a.m[i][k] * b.m[k][j];
    return r;
}

Vec2 apply(Mat2 a, Vec2 v) {
    return (Vec2){a.m[0][0] * v.x + a.m[0][1] * v.y,
                  a.m[1][0] * v.x + a.m[1][1] * v.y};
}

int main(void) {
    double t = M_PI / 2;
    Mat2 rotate = {{{cos(t), -sin(t)}, {sin(t), cos(t)}}};
    Mat2 widen = {{{2, 0}, {0, 1}}};
    Vec2 v = {1, 0};
    Vec2 p = apply(mul(rotate, widen), v);   /* widen, then rotate */
    Vec2 q = apply(mul(widen, rotate), v);   /* rotate, then widen */
    printf("(%.0f, %.0f) and (%.0f, %.0f)\n", p.x, p.y, q.x, q.y);
}
```

```output
(0, 2) and (0, 1)
```

The results differ, so \\( AB \ne BA \\) in general. Matrix multiplication is not commutative. It *is* associative, though: \\( (AB)C = A(BC) \\). So a game can multiply all the transformations of an object once and then apply the single result to a million points.

Multiplying two n × n matrices this way takes \\( n^3 \\) multiplications. Because so much depends on it, enormous effort goes into making it fast, as the machine part will show.

## Transpose and inverse

The **transpose** \\( A^T \\) swaps rows and columns. A dot product can be written \\( a^T b \\), a row times a column. Papers do this all the time.

The **inverse** \\( A^{-1} \\) undoes A: \\( A^{-1} A = I \\). Not every matrix has one. If A squashes the plane onto a line, information is lost and nothing can bring it back. The **determinant** tells you:

\\[ \det \begin{pmatrix} a & b \\\\ c & d \end{pmatrix} = ad - bc \\]

It is the factor by which areas grow. Zero means flattened: no inverse, and the matrix is called **singular**. A negative one means mirrored.

For a pure rotation the inverse is the transpose, which costs nothing to compute. Such matrices, whose columns are perpendicular unit vectors, are called **orthogonal**.

## Why 3D graphics uses 4 × 4 matrices

A matrix keeps the origin in place, so it cannot *move* things. The trick is to add a coordinate that is always 1. A move in 2D becomes a 3 × 3 matrix:

\\[ \begin{pmatrix} 1 & 0 & t_x \\\\ 0 & 1 & t_y \\\\ 0 & 0 & 1 \end{pmatrix} \begin{pmatrix} x \\\\ y \\\\ 1 \end{pmatrix} = \begin{pmatrix} x + t_x \\\\ y + t_y \\\\ 1 \end{pmatrix} \\]

Now rotating, scaling and moving are all matrices, and can be multiplied into one. These are **homogeneous coordinates**. The extra number does another job for perspective, which we will see in the graphics part.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Scalar, vector, matrix, tensor | A number, a list, a table, and (in machine learning) an array with any number of dimensions |
| Norm | Length |
| Normalise | Scale to length 1 |
| Orthogonal | Perpendicular. Loosely: independent, "an orthogonal concern" |
| Normal | The direction a surface faces |
| Linear | Keeps sums and scaling: \\( f(ax + by) = af(x) + bf(y) \\) |
| Affine | Linear plus a shift |
| Singular | Has no inverse |
| Row-major, column-major | Whether rows or columns are next to each other in memory |

## Exercises

1. Compute (1, 2, 3) · (4, −5, 2). Is the angle between them more or less than 90°?
2. Write the matrix that swaps x and y.
3. Guards look in a unit direction d and see 45° to each side. How do you test whether a player is visible, without computing any angle?
4. A is 3 × 5 and B is 5 × 2. Which products exist, and how large are they?
5. In what order would you multiply \\( ABv \\) for 1000 × 1000 matrices and one vector?

<details><summary>Answers</summary>

1. 4 − 10 + 6 = 0. Exactly 90°.
2. \\( \begin{pmatrix} 0 & 1 \\\\ 1 & 0 \end{pmatrix} \\): (1,0) lands on (0,1), and the other way round.
3. Normalise the vector to the player and check that its dot product with d is greater than cos 45° ≈ 0.707.
4. AB is 3 × 2. BA does not exist.
5. First Bv, then A times that: 2 million multiplications. (AB)v would need a billion. Associativity lets you choose.

</details>

## Going deeper

- 3Blue1Brown, *Essence of Linear Algebra*. Sixteen short videos, and the best introduction there is.
- *Immersive Linear Algebra*, a free interactive online book.
