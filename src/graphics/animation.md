# Animation

Animation is a function from time to pose. The question is where the function comes from: drawn by hand, recorded, calculated, or learned.

## Keyframes and curves

The artist sets important moments, and the computer fills in between. *How* it does so makes the difference between robot and life: with constant speed, everything looks mechanical. Real things accelerate and brake.

```rust
/// CSS cubic-bezier: x is time, y is progress. x has to be solved for the parameter first.
fn bezier(x1: f32, y1: f32, x2: f32, y2: f32, x: f32) -> f32 {
    let curve = |a: f32, b: f32, t: f32| 3.0 * a * t * (1.0 - t).powi(2) + 3.0 * b * t * t * (1.0 - t) + t.powi(3);
    let (mut lo, mut hi) = (0.0, 1.0);
    for _ in 0..30 { let m = (lo + hi) / 2.0; if curve(x1, x2, m) < x { lo = m } else { hi = m } }
    curve(y1, y2, lo)
}

/// A damped spring that moves towards a goal; needs no fixed duration.
struct Spring { x: f32, v: f32 }
impl Spring {
    fn step(&mut self, goal: f32, stiffness: f32, damping: f32, dt: f32) {
        self.v += (stiffness * (goal - self.x) - damping * self.v) * dt;
        self.x += self.v * dt;
    }
}

fn main() {
    let bar = |v: f32| format!("{:>width$}", "o", width = (v * 40.0) as usize + 3);
    println!("ease-in-out");
    for i in 0..=8 { println!("{}", bar(bezier(0.42, 0.0, 0.58, 1.0, i as f32 / 8.0))); }
    println!("spring");
    let mut s = Spring { x: 0.0, v: 0.0 };
    for i in 0..=120 {
        if i % 12 == 0 { println!("{}", bar(s.x)); }
        s.step(1.0, 120.0, 10.0, 1.0 / 60.0);
    }
}
```

```output
ease-in-out
  o
   o
       o
             o
                     o
                              o
                                    o
                                        o
                                          o
spring
  o
                                          o
                                              o
                                        o
                                         o
                                          o
                                         o
                                         o
                                          o
                                         o
                                         o
```

**Springs** are the better tool for interfaces: if the goal changes on the way, they turn round smoothly, because they know their speed. With curves there would be a kink.

Disney's **twelve principles** (1981) apply to buttons as well: squash and stretch, anticipation, follow-through, slow in and out.

## Skeletons

A character is a mesh of 50,000 corners. Nobody moves these one by one. Instead, there is a **skeleton** of 50–200 bones inside, a hierarchy as in the transforms chapter. Each corner hangs on up to four bones with weights (**skinning**):

\\[ v' = \sum_i w_i \\; M_i B_i^{-1} \\; v \\]

\\( B_i^{-1} \\) (*inverse bind matrix*) goes from the rest pose into the bone's coordinates, \\( M_i \\) back out in the current pose. Runs in the vertex shader.

Weakness: when twisting, the wrist collapses like a sweet wrapper, since matrices are averaged. **Dual quaternions** or correction shapes help.

**Blend shapes** (morph targets) for faces: "smile" as a list of displacements per corner, mixed with weights.

## Mixing

- **Crossfade**: from walking to running, in 0.2 s. Interpolate positions linearly, and rotations with quaternions.
- **Blend tree**: walk and run mixed by speed. The feet must be in step.
- **Layers**: legs run while the upper body waves.
- **Additive**: a movement such as breathing is added on top of everything else.
- **State machine**: standing → jumping → falling → landing, with conditions.
- **Root motion**: the movement in the animation moves the character, so the feet do not slide.
- **Motion matching**: no state machine, but at each moment search a large database of recordings for the piece that best fits pose and desired direction.

## Inverse kinematics

*Forward*: angles → where is the hand? *Inverse*: the hand should be *there* → which angles? For feet on uneven ground, hands on door handles.

For two bones (arm, leg), the law of cosines suffices. For chains, **FABRIK**: walk from the end to the root and back again, and each time put every joint at the right distance from its neighbour.

```rust
type P = (f32, f32);
fn at_distance(from: P, towards: P, length: f32) -> P {
    let (dx, dy) = (towards.0 - from.0, towards.1 - from.1);
    let l = dx.hypot(dy).max(1e-6);
    (from.0 + dx / l * length, from.1 + dy / l * length)
}

fn fabrik(joints: &mut [P], goal: P, length: f32) -> usize {
    let (root, last) = (joints[0], joints.len() - 1);
    for round in 1..=50 {
        joints[last] = goal;
        for i in (0..last).rev() { joints[i] = at_distance(joints[i + 1], joints[i], length); }
        joints[0] = root;
        for i in 1..=last { joints[i] = at_distance(joints[i - 1], joints[i], length); }
        let miss = (joints[last].0 - goal.0).hypot(joints[last].1 - goal.1);
        if miss < 0.01 { return round; }
    }
    50
}

fn main() {
    let mut arm = [(0.0, 0.0), (1.0, 0.0), (2.0, 0.0), (3.0, 0.0)];
    let rounds = fabrik(&mut arm, (1.0, 2.0), 1.0);
    println!("{rounds} rounds: {arm:.2?}");
}
```

```output
2 rounds: [(0.00, 0.00), (0.98, 0.18), (1.41, 1.08), (1.00, 2.00)]
```

## Where from?

- **Motion capture**: markers and cameras, suits, or just video.
- **Procedural**: calculated legs of a spider, hair, cloth, ragdoll. The physics part.
- **Learned**: networks that generate movement from a few inputs, or controllers for simulated bodies trained by reinforcement learning.

**Particles**: thousands of points on the GPU, each with a position, a velocity and an age. They are used for fire, sparks and rain. Each one is simple, but together they look convincing.

**Compression**: a character with 100 bones at 30 pictures/s × hours. Leave out keys that the curve hits anyway, quantise rotations to 48 bits.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Keyframe, tween | Set moment; the filling between |
| Easing | Curve of progress |
| Rig, rigging | Skeleton with controls; building it |
| Skinning, weights | Tying corners to bones |
| Bind pose, T-pose | Rest position |
| Blend shape | Stored deformation |
| FK, IK | From angles to position; the reverse |
| Root motion | Animation moves the character |
| Retargeting | Transferring to another skeleton |
| Mocap | Recorded movement |

## Exercises

1. Which damping makes the spring come in without overshooting, as fast as possible?
2. Two-bone IK with the law of cosines: the angle at the elbow for upper arm a, forearm b, distance d?
3. A foot slides when changing from walking to standing. What helps?

<details><summary>Answers</summary>

1. *Critical*: \\( 2\sqrt{\text{stiffness}} \\) ≈ 21.9 with mass 1.
2. \\( \cos \gamma = (a^2 + b^2 - d^2)/(2ab) \\), with d limited to a + b.
3. Hold the foot in place with IK while it is on the ground, and release it softly.

</details>

## Going deeper

- *The Animator's Survival Kit*, Richard Williams: for the eye.
- *Game Engine Architecture*, Jason Gregory, the chapter on animation.
- Daniel Holden's blog (theorangeduck.com): springs, motion matching, with code.
