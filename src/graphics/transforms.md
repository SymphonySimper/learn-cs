# Transforms: matrices, cameras and quaternions

A character stands in a world, a camera is looking at it, and at the end there is a pixel. In between, coordinates get converted four times. This chapter puts the linear algebra from the maths part to work.

## Matrices as transforms

Scaling, rotating and shearing are each a 3×3 matrix. Moving is missing, as a matrix always leaves the origin in place.

The trick is to add a fourth coordinate, \\( w = 1 \\). **Homogeneous coordinates**:

\\[ \begin{pmatrix} 1 & 0 & 0 & t_x \\\\ 0 & 1 & 0 & t_y \\\\ 0 & 0 & 1 & t_z \\\\ 0 & 0 & 0 & 1 \end{pmatrix} \begin{pmatrix} x \\\\ y \\\\ z \\\\ 1 \end{pmatrix} = \begin{pmatrix} x + t_x \\\\ y + t_y \\\\ z + t_z \\\\ 1 \end{pmatrix} \\]

*Directions* have \\( w = 0 \\), and so they are not moved. Correct, since "north" doesn't change by walking.

Now everything is a 4×4 matrix, and any chain of transforms is *one* matrix.

**Order**: \\( T \cdot R \cdot S \cdot v \\) reads from right to left: first scale, then rotate, then move. Swap rotation and translation, and the thing circles around the origin instead of turning on the spot. This is mistake number one.

## The journey of a vertex

```text
model space --[Model]--> world --[View]--> camera --[Projection]--> clip space
                                                    --[divide by w]--> NDC --[viewport]--> pixels
```

- **Model**: where is the thing?
- **View**: the inverse of the camera's position. Instead of moving the camera to the right, the entire world moves to the left.
- **Projection**: adds the perspective.
- **NDC**, normalised device coordinates: everything visible lies in a cube from −1 to 1.

## Perspective

A thing that is twice as far away looks half as large. So we divide by the depth: \\( x' = x/z \\). A matrix cannot divide. So the projection matrix puts \\( -z \\) into \\( w \\), and afterwards the hardware divides everything by \\( w \\).

```rust
type V4 = [f32; 4];
type M4 = [[f32; 4]; 4];                                         // rows

fn mul(a: M4, b: M4) -> M4 {
    std::array::from_fn(|r| std::array::from_fn(|c| (0..4).map(|k| a[r][k] * b[k][c]).sum()))
}
fn apply(m: M4, v: V4) -> V4 { std::array::from_fn(|r| (0..4).map(|c| m[r][c] * v[c]).sum()) }

fn translate(x: f32, y: f32, z: f32) -> M4 {
    [[1., 0., 0., x], [0., 1., 0., y], [0., 0., 1., z], [0., 0., 0., 1.]]
}
fn rotate_y(a: f32) -> M4 {
    let (s, c) = a.sin_cos();
    [[c, 0., s, 0.], [0., 1., 0., 0.], [-s, 0., c, 0.], [0., 0., 0., 1.]]
}
fn perspective(fov_y: f32, aspect: f32, near: f32, far: f32) -> M4 {
    let f = 1.0 / (fov_y / 2.0).tan();
    [[f / aspect, 0., 0., 0.], [0., f, 0., 0.],
     [0., 0., far / (near - far), near * far / (near - far)],    // depth to 0..1
     [0., 0., -1., 0.]]                                          // w = -z
}

fn main() {
    let camera = translate(0.0, 1.0, 5.0);                       // at (0,1,5), looking to -z
    let view = translate(0.0, -1.0, -5.0);                       // its inverse
    println!("inverse: {}", mul(camera, view) == translate(0., 0., 0.));
    let projection = perspective(60f32.to_radians(), 16.0 / 9.0, 0.1, 100.0);
    for z in [0.0, -5.0, -45.0] {
        let model = mul(translate(0.0, 0.0, z), rotate_y(0.5));
        let clip = apply(mul(projection, mul(view, model)), [1.0, 1.0, 0.0, 1.0]);
        let ndc = [clip[0] / clip[3], clip[1] / clip[3], clip[2] / clip[3]];
        let pixel = ((ndc[0] + 1.0) / 2.0 * 1920.0, (1.0 - ndc[1]) / 2.0 * 1080.0);
        println!("z={z:>5}: pixel ({:.0}, {:.0}), depth {:.4}", pixel.0, pixel.1, ndc[2]);
    }
}
```

```output
inverse: true
z=    0: pixel (1110, 540), depth 0.9827
z=   -5: pixel (1038, 540), depth 0.9914
z=  -45: pixel (976, 540), depth 0.9990
```

Look at the depth: 5 m away is already at 0.98. Because of the division, nearly all of the precision is right in front of the camera. Two walls far away then flicker (**z-fighting**). Remedy: the *near plane* as far away as possible, or **reversed z** (1 near, 0 far, with floating point). Reversed z is standard today, because floats are precise near 0, which balances it out.

## Hierarchies

A hand hangs on the forearm, that on the upper arm. Each part stores its transform relative to its *parent*:
\\( M_{\text{hand}} = M_{\text{body}} M_{\text{arm}} M_{\text{forearm}} M_{\text{hand,local}} \\).
Turn the shoulder, and everything comes along. That is a **scene graph**.

## Normals are different

If you squash a sphere, the normals must *not* be squashed in the same way, or else they no longer stand perpendicular. They need the **transposed inverse** of the matrix. With pure rotation and uniform scaling, it makes no difference.

## Rotations

**Euler angles** (yaw, pitch, roll): readable for people. But: order matters, interpolating looks odd, and at 90° pitch two axes coincide, so that one freedom is lost (**gimbal lock**).

**Matrix**: 9 numbers for 3 freedoms. Slowly loses its form by rounding.

**Quaternion**: four numbers \\( (w, x, y, z) \\) of length 1. For rotation by the angle \\( \theta \\) around the axis \\( n \\):
\\( w = \cos\frac{\theta}{2} \\), \\( (x,y,z) = n \sin\frac{\theta}{2} \\). No gimbal lock, easy to normalise, and can be interpolated well:

```rust
type Q = [f32; 4];                                               // w, x, y, z

fn around_y(degrees: f32) -> Q { let h = degrees.to_radians() / 2.0; [h.cos(), 0.0, h.sin(), 0.0] }
fn mul(a: Q, b: Q) -> Q {
    [a[0]*b[0] - a[1]*b[1] - a[2]*b[2] - a[3]*b[3], a[0]*b[1] + a[1]*b[0] + a[2]*b[3] - a[3]*b[2],
     a[0]*b[2] - a[1]*b[3] + a[2]*b[0] + a[3]*b[1], a[0]*b[3] + a[1]*b[2] - a[2]*b[1] + a[3]*b[0]]
}
fn rotate(q: Q, v: [f32; 3]) -> [f32; 3] {                       // q v q*
    let r = mul(mul(q, [0.0, v[0], v[1], v[2]]), [q[0], -q[1], -q[2], -q[3]]);
    [r[1], r[2], r[3]]
}
fn slerp(a: Q, mut b: Q, t: f32) -> Q {
    let mut cos: f32 = (0..4).map(|i| a[i] * b[i]).sum();
    if cos < 0.0 { b = b.map(|x| -x); cos = -cos; }              // the shorter way round
    let angle = cos.clamp(-1.0, 1.0).acos();
    if angle < 1e-4 { return a; }
    let (p, q) = (((1.0 - t) * angle).sin() / angle.sin(), (t * angle).sin() / angle.sin());
    std::array::from_fn(|i| p * a[i] + q * b[i])
}

fn main() {
    let v = rotate(mul(around_y(30.0), around_y(60.0)), [1.0, 0.0, 0.0]);
    println!("30 + 60 degrees turns x into {:.2?}", v);
    let half = slerp(around_y(0.0), around_y(90.0), 0.5);
    println!("half of 90: {:.1} degrees", 2.0 * half[0].acos().to_degrees());
    println!("the short way from 350 to 10: {:.1}",
             rotate(slerp(around_y(350.0), around_y(10.0), 0.5), [1.0, 0.0, 0.0])[0]);
}
```

```output
30 + 60 degrees turns x into [-0.00, 0.00, -1.00]
half of 90: 45.0 degrees
the short way from 350 to 10: 1.0
```

Quaternions seem mysterious. As a user, you need only: they are "axis and angle, cleverly packed". \\( q \\) and \\( -q \\) are the same rotation. Normalise them from time to time, because of rounding.

## Conventions

Right-handed or left-handed? Is y or z up? Rows or columns? Does depth run from 0 to 1, or from −1 to 1? Each engine has its own answers. When something is mirrored, inside out or black: that is why. Write yours down.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Homogeneous coordinates | Fourth component w |
| MVP | Model, view, projection |
| Object, world, view, clip space | Stations of the coordinates |
| Frustum | Visible truncated pyramid |
| Near/far plane | Limits in depth |
| Perspective divide | Dividing by w |
| Orthographic | Without perspective |
| Gimbal lock | Lost degree of freedom with Euler angles |
| Slerp, nlerp | Interpolating on the sphere; cheaper |

## Exercises

1. Write `scale` and check: is \\( T R S \\) the same as \\( S R T \\)?
2. Write `look_at(eye, target, up)`.
3. Why does the example compute with `-1` in the last row, and not with `1`?

<details><summary>Answers</summary>

2. `f = normalize(target - eye); r = normalize(cross(f, up)); u = cross(r, f)`. Rows: `(r, -r·eye), (u, -u·eye), (-f, f·eye), (0,0,0,1)`.
3. The camera looks along −z. So the depth in front of it is −z, and that is positive.

</details>

## Going deeper

- "Visualizing quaternions", 3Blue1Brown and Ben Eater (interactive).
- learnopengl.com, "Transformations" and "Coordinate Systems".
- *Foundations of Game Engine Development, Volume 1*, Eric Lengyel.
