# Trigonometry and complex numbers

Trigonometry is the study of rotation. Anything that turns, orbits, swings or vibrates needs it: game characters, sound, radio, image compression.

## Radians

Take a circle with radius 1. The angle in **radians** is the distance you walk along its edge. A full turn is \\( 2\pi \approx 6.283 \\), half a turn is \\( \pi \\), and a right angle is \\( \pi/2 \\).

\\[ \text{radians} = \text{degrees} \cdot \frac{\pi}{180} \\]

All maths libraries expect radians. Passing degrees to `sin` is one of the most common bugs in graphics.

## Sine and cosine

Stand at the point (1, 0) on that circle and walk an angle θ anticlockwise. Where are you?

\\[ x = \cos\theta, \qquad y = \sin\theta \\]

```text
            y
            |  . P = (cos t, sin t)
            | /|
            |/ | sin t
     -------+--+------ x
            |cos t
```

That is the definition. All else follows:

- Both stay between −1 and 1, and repeat after \\( 2\pi \\).
- \\( \cos^2\theta + \sin^2\theta = 1 \\). It is the theorem of Pythagoras for a triangle with longest side 1.
- Cosine is sine shifted by a quarter turn.

In a right-angled triangle with longest side r (the **hypotenuse**), scale by r: the adjacent side is \\( r\cos\theta \\), and the opposite side is \\( r\sin\theta \\). The **tangent** is the slope: \\( \tan\theta = \sin\theta / \cos\theta \\).

To move a character at speed s in direction θ:

```text
x += s * cos(theta) * dt
y += s * sin(theta) * dt
```

## Going back: atan2

Given a vector (x, y), which way does it point? \\( \tan^{-1}(y/x) \\) nearly works, but it cannot tell (1, 1) from (−1, −1), and it divides by zero when pointing straight up. All languages have `atan2(y, x)`, which handles every case. Note the order: y comes first.

```c
#include <math.h>
#include <stdio.h>

int main(void) {
    double px = 2, py = 1, ex = 5, ey = 5;       /* player and enemy */
    double angle = atan2(ey - py, ex - px);
    double dist = hypot(ex - px, ey - py);
    printf("turn to %.1f degrees, distance %.1f\n", angle * 180 / M_PI, dist);
    printf("one step: (%.2f, %.2f)\n", px + cos(angle), py + sin(angle));
}
```

```output
turn to 53.1 degrees, distance 5.0
one step: (2.60, 1.80)
```

On most screens y grows *downwards*, so angles appear to run clockwise. Many confusing sign errors come from this.

## Rotating a point

To rotate (x, y) by θ around the origin:

\\[ x' = x\cos\theta - y\sin\theta, \qquad y' = x\sin\theta + y\cos\theta \\]

Why? The point (1, 0) goes to \\( (\cos\theta, \sin\theta) \\), and (0, 1) goes to \\( (-\sin\theta, \cos\theta) \\). Any other point is x of the first plus y of the second. This idea, "find out where the unit arrows go", is the whole secret of matrices, two chapters from here.

To rotate around another point, move that point to the origin, rotate, and move back.

## Waves

If you turn at a constant speed and plot your height over time, you draw a sine wave:

\\[ y(t) = A \sin(2\pi f t + \varphi) \\]

- **Amplitude** A: how high the wave goes. For sound, this is how loud it is.
- **Frequency** f: turns per second, in **hertz** (Hz). For sound, this is the pitch. Concert A is 440 Hz.
- **Phase** φ: where in the turn you start.
- **Period**: the time for one turn, \\( 1/f \\).

Any reasonable signal can be built by adding sine waves. That is **Fourier's** discovery, and the basis of MP3, JPEG and radio. The media part returns to it.

## Complex numbers

There is no real number whose square is −1. So let us invent one and call it \\( i \\). A **complex number** is \\( a + bi \\): a pair (a, b) with one extra rule, \\( i^2 = -1 \\).

This sounds like a game, but look at what multiplication by i does:

\\[ i \cdot (a + bi) = -b + ai \\]

The point (a, b) moved to (−b, a). That is a rotation by 90 degrees. Doing it twice gives 180 degrees, which is multiplication by −1. So \\( i^2 = -1 \\) says only that two quarter turns make a half turn. Nothing about it is imaginary.

Generally, multiplying by \\( \cos\theta + i\sin\theta \\) rotates by θ. **Euler's formula** gives this a short name:

\\[ e^{i\theta} = \cos\theta + i\sin\theta \\]

Then rotating by α and then by β is \\( e^{i\alpha} e^{i\beta} = e^{i(\alpha+\beta)} \\): the exponent rule adds the angles. This is why engineers write waves as complex exponentials. It is trigonometry with easier algebra.

```c
#include <complex.h>
#include <math.h>
#include <stdio.h>

int main(void) {
    double complex p = 3 + 4 * I;
    double complex turn = cexp(I * M_PI / 2);    /* a quarter turn */
    double complex q = p * turn;
    printf("|p| = %.0f\n", cabs(p));
    printf("(%.0f, %.0f)\n", creal(q), cimag(q));
}
```

```output
|p| = 5
(-4, 3)
```

In three dimensions the same job is done by **quaternions**, which have three imaginary units. Game engines store rotations as quaternions. The graphics part shows how to use them, and the idea is the one you just saw.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Radian | An angle measured as distance along the unit circle |
| Hypotenuse | The longest side of a right-angled triangle |
| Amplitude, frequency, phase | Height, speed and starting point of a wave |
| Sinusoid | Any sine-shaped wave |
| Magnitude | The length of a vector, or the size of a complex number |
| Polar coordinates | An angle and a distance instead of x and y |
| Quaternion | A four-part number that describes a rotation in 3D |

## Exercises

1. An analogue clock has a hand of length 100. Where is its tip at 20 seconds, with y pointing up and 0 at the top?
2. Why must you not compare two angles with `a - b` directly? What is the difference between 350° and 10°?
3. A ship turns at 90° per second. The program adds 90 to the angle and passes it to `cos`. What does the player see?
4. Compute \\( (1 + i)^2 \\) and explain the result as a rotation.

<details><summary>Answers</summary>

1. 20 seconds is a third of a turn clockwise from the top. x = 100 · sin(120°) ≈ 86.6, and y = 100 · cos(120°) = −50. Measuring from the top swaps the roles of sine and cosine.
2. Angles wrap around. 350 − 10 = 340, but the real difference is 20. Bring the difference into −180° to 180° first.
3. The ship jumps to what look like random directions, because 90 radians is more than 14 full turns.
4. \\( 1 + 2i + i^2 = 2i \\). The number 1 + i has angle 45° and length √2. Squaring doubles the angle (90°) and squares the length (2).

</details>

## Going deeper

- 3Blue1Brown, "Euler's formula with introductory group theory" (video).
- *An Interactive Introduction to Fourier Transforms*, Jez Swanson (website).
