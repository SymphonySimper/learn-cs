# Linear algebra in depth

The previous chapter was enough for graphics. Machine learning, data analysis and physics solvers need a few more ideas: solving systems, rank, eigenvectors and the singular value decomposition.

## Systems of equations

\\[ \begin{aligned} 2x + y &= 5 \\\\ x + 3y &= 10 \end{aligned} \qquad\Longleftrightarrow\qquad \begin{pmatrix} 2 & 1 \\\\ 1 & 3 \end{pmatrix} \begin{pmatrix} x \\\\ y \end{pmatrix} = \begin{pmatrix} 5 \\\\ 10 \end{pmatrix} \\]

So \\( Ax = b \\) asks: *which vector does A send to b?* You could compute \\( A^{-1} b \\), but nobody does. It is slower and less exact than **Gaussian elimination**: subtract multiples of rows from other rows until the lower left is zero, then solve from the bottom up.

```c
#include <math.h>
#include <stdio.h>
#define N 3

/* Solves a x = b. Changes a and b. Returns 0 if there is no single solution. */
int solve(double a[N][N], double b[N], double x[N]) {
    for (int col = 0; col < N; col++) {
        int pivot = col;                     /* the largest entry is safest */
        for (int r = col + 1; r < N; r++)
            if (fabs(a[r][col]) > fabs(a[pivot][col])) pivot = r;
        if (fabs(a[pivot][col]) < 1e-12) return 0;
        for (int c = 0; c < N; c++) {
            double t = a[col][c]; a[col][c] = a[pivot][c]; a[pivot][c] = t;
        }
        double t = b[col]; b[col] = b[pivot]; b[pivot] = t;

        for (int r = col + 1; r < N; r++) {
            double f = a[r][col] / a[col][col];
            for (int c = col; c < N; c++) a[r][c] -= f * a[col][c];
            b[r] -= f * b[col];
        }
    }
    for (int r = N - 1; r >= 0; r--) {
        x[r] = b[r];
        for (int c = r + 1; c < N; c++) x[r] -= a[r][c] * x[c];
        x[r] /= a[r][r];
    }
    return 1;
}

int main(void) {
    double a[N][N] = {{2, 1, -1}, {-3, -1, 2}, {-2, 1, 2}};
    double b[N] = {8, -11, -3}, x[N];
    if (solve(a, b, x)) printf("%.3f %.3f %.3f\n", x[0], x[1], x[2]);
}
```

```output
2.000 3.000 -1.000
```

Choosing the largest entry (**pivoting**) avoids dividing by something tiny, which would blow up rounding errors. The cost is about \\( n^3/3 \\) multiplications. For many right-hand sides with the same A, store the elimination steps once. That is the **LU decomposition**.

A matrix is **ill-conditioned** if a tiny change in b causes a large change in x. Then no algorithm can give you good digits, because the question itself is touchy. The **condition number** measures it.

## Span, independence, basis, rank

- The **span** of some vectors is everything you can reach by scaling and adding them. Two arrows in different directions span a plane.
- Vectors are **linearly independent** if none of them can be made from the others. A dependent one is redundant.
- A **basis** is a set of independent vectors that spans the whole space: a coordinate system. All bases of a space have the same size, its **dimension**.
- The **rank** of a matrix is the dimension of what comes out of it: how many of its columns are truly independent.

A 1000 × 1000 matrix of rank 10 holds far less than a million numbers of information. It equals a 1000 × 10 matrix times a 10 × 1000 one: 20,000 numbers. This is not a curiosity. **LoRA**, the most common way to fine-tune large language models cheaply, stores the change to a huge weight matrix in exactly this form. The "LR" stands for *low rank*.

The **null space** is everything that A sends to zero. If it contains more than the zero vector, many inputs share an output, and A has no inverse.

## Least squares

Usually you have more equations than unknowns. Fitting a line to 100 noisy points gives 100 equations for a slope and an intercept, and no exact solution. So ask for the x that makes the error \\( \lVert Ax - b \rVert^2 \\) as small as possible.

Geometrically, Ax can only reach the span of the columns, and the closest reachable point to b is its shadow on that span. The error is then perpendicular to all columns: \\( A^T(b - Ax) = 0 \\), which gives the **normal equations**:

\\[ A^T A x = A^T b \\]

This is **linear regression**, the oldest and still most used method in machine learning.

## Eigenvectors

Most vectors change direction when you apply a matrix. A few special ones only get longer or shorter:

\\[ Av = \lambda v \\]

v is an **eigenvector**, and the factor λ is its **eigenvalue**. (*Eigen* is German for "own".) They are the natural axes of the transformation. For a 3D rotation, the axis of rotation is an eigenvector with eigenvalue 1.

They matter because of repetition. Apply A a thousand times, and an eigenvector is multiplied by \\( \lambda^{1000} \\). So:

- if all eigenvalues have size below 1, the system dies down: it is **stable**;
- if any is above 1, it explodes;
- in the long run, the direction with the largest eigenvalue wins.

The last point is also an algorithm, **power iteration**: start anywhere, multiply by A, normalise, repeat.

```c
#include <math.h>
#include <stdio.h>

int main(void) {
    /* Page 0 links to 1 and 2, page 1 to 2, page 2 to 0. Entry [to][from]
       is the chance that a random surfer follows that link. */
    double a[3][3] = {{0, 0, 1}, {0.5, 0, 0}, {0.5, 1, 0}};
    double v[3] = {1.0 / 3, 1.0 / 3, 1.0 / 3};
    for (int step = 0; step < 100; step++) {
        double w[3] = {0};
        for (int i = 0; i < 3; i++)
            for (int j = 0; j < 3; j++) w[i] += a[i][j] * v[j];
        for (int i = 0; i < 3; i++) v[i] = w[i];
    }
    printf("importance: %.2f %.2f %.2f\n", v[0], v[1], v[2]);
}
```

```output
importance: 0.40 0.20 0.40
```

This is PageRank without its last ingredient (a small chance of jumping to a random page). The importance of web pages is an eigenvector of the link matrix.

The same mathematics decides whether a physics simulation explodes, and why training a very deep neural network makes signals vanish or blow up.

## The singular value decomposition

Eigenvectors need square matrices, and do not always exist. The **SVD** always does. Any matrix can be written as

\\[ A = U \Sigma V^T \\]

where U and V are orthogonal and Σ is diagonal. In words: **every linear transformation is a rotation (perhaps with a mirror), then a stretch along the axes, then another rotation.** The stretch factors are the **singular values**, sorted from large to small.

Keep only the k largest and you get the best possible approximation of A with rank k. Uses:

- **Compression**: a photo is a matrix, and often a small part of its singular values is enough.
- **Recommendations**: a table of users × films, approximated with rank 50, gives every user and every film 50 hidden "taste" numbers. Their dot product predicts a rating.
- **PCA** (principal component analysis): the directions in which data varies most. Used to squeeze 100 columns into 2 that can be plotted.

## Projections and orthogonal bases

If a basis consists of perpendicular unit vectors (**orthonormal**), finding coordinates is trivial: the coordinate along each axis is a dot product. With any other basis you must solve a system.

The Fourier transform is nothing but this. Sine waves of different frequencies are perpendicular to each other, if you treat signals as long vectors. The Fourier coefficients are dot products of your signal with each wave: "how much of this frequency is in here?"

**Gram–Schmidt** turns any basis into an orthonormal one: take each vector, subtract its projections on the earlier ones, normalise. Games do this to repair rotation matrices that have drifted through rounding errors.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Rank | The number of truly independent directions |
| Low-rank | Well described by few numbers |
| Basis | A coordinate system |
| Eigenvector, eigenvalue | A direction that is only stretched, and by how much |
| SVD | Rotate, stretch, rotate |
| PCA | Finding the directions in which data varies most |
| Least squares | The solution with the smallest squared error |
| Ill-conditioned | Small input errors become large output errors |
| Positive definite | Symmetric, with all eigenvalues above 0. Shaped like a bowl |

## Exercises

1. What are the eigenvectors of a matrix that doubles x and halves y? What happens to a random vector after many rounds?
2. What is the rank of \\( \begin{pmatrix} 1 & 2 \\\\ 2 & 4 \end{pmatrix} \\)? What is its determinant? Name a vector in its null space.
3. A weight matrix is 4096 × 4096. How many numbers does it have, and how many does a rank-16 update need?
4. Why does Gaussian elimination not need the determinant to notice that there is no single solution?

<details><summary>Answers</summary>

1. The x axis (eigenvalue 2) and the y axis (0.5). A random vector turns towards the x axis and grows.
2. Rank 1, since the second column is twice the first. Determinant 0. (2, −1) is sent to zero.
3. 16.8 million, and 2 × 4096 × 16 = 131,072, which is 128 times fewer.
4. It meets a column where all remaining entries are zero, so there is no pivot.

</details>

## Going deeper

- *Introduction to Linear Algebra*, Gilbert Strang, with his free lectures from MIT (course 18.06).
- *Numerical Linear Algebra*, Trefethen and Bau, on doing this with real computers.
