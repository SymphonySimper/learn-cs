# Rigid bodies and rotation

A point has a position. A crate also has an *orientation*, and it can spin. Everything about rotation mirrors what you already know:

| Straight | Turning |
|---|---|
| position \\( x \\) | angle \\( \theta \\) |
| velocity \\( v \\) | angular velocity \\( \omega \\) |
| mass \\( m \\) | **moment of inertia** \\( I \\) |
| force \\( F \\) | **torque** \\( \tau \\) |
| \\( F = ma \\) | \\( \tau = I \alpha \\) |
| momentum \\( mv \\) | angular momentum \\( I\omega \\) |

A **rigid body** doesn't deform. Then its entire state is position, orientation, and two velocities.

## Centre of mass

The average of all mass points, \\( \sum m_i x_i / \sum m_i \\). A free body always turns around it, and it moves as if all forces acted there. A thrown hammer tumbles wildly, but its centre of mass draws a perfect parabola.

## Torque

A force that does not act on the centre makes the body turn. In 2D, the turning force (**torque**) is:

\\[ \tau = r \times F = r_x F_y - r_y F_x \\]

\\( r \\) goes from the centre to the point of application. A long lever gives much torque. Try pushing a door near its hinge.

## Moment of inertia

How hard is it to make something spin? Mass that is far out counts more, with the square of the distance: \\( I = \sum m_i r_i^2 \\).

- Rod around the middle: \\( \frac{1}{12} m l^2 \\)
- Disc: \\( \frac12 m r^2 \\). Ring: \\( m r^2 \\)
- Box in 2D: \\( \frac{1}{12} m (w^2 + h^2) \\)
- Solid sphere: \\( \frac25 m r^2 \\)

A figure skater draws in the arms: \\( I \\) falls, \\( I\omega \\) remains, so \\( \omega \\) rises.

## The velocity of a point

A point on the body at \\( r \\) from the centre moves with

\\[ v_p = v + \omega \times r \qquad \text{(2D: } (v_x - \omega r_y, \\; v_y + \omega r_x) \text{)} \\]

You will need this formula all the time, since two bodies collide at *points*, not at centres.

```rust
type V = (f64, f64);
fn cross(a: V, b: V) -> f64 { a.0 * b.1 - a.1 * b.0 }

#[derive(Debug, Clone, Copy)]
struct Body { x: V, v: V, angle: f64, spin: f64, mass: f64, inertia: f64 }

impl Body {
    fn crate_(w: f64, h: f64, mass: f64) -> Self {
        Body { x: (0., 0.), v: (0., 0.), angle: 0., spin: 0., mass, inertia: mass * (w * w + h * h) / 12.0 }
    }
    /// A sudden push `j` at the point `r`, seen from the centre.
    fn push(&mut self, j: V, r: V) {
        self.v = (self.v.0 + j.0 / self.mass, self.v.1 + j.1 / self.mass);
        self.spin += cross(r, j) / self.inertia;
    }
    fn velocity_at(&self, r: V) -> V { (self.v.0 - self.spin * r.1, self.v.1 + self.spin * r.0) }
    fn step(&mut self, dt: f64) {
        self.x = (self.x.0 + self.v.0 * dt, self.x.1 + self.v.1 * dt);
        self.angle += self.spin * dt;
    }
}

fn main() {
    for (name, r) in [("in the middle", (-1.0, 0.0)), ("at the corner", (-1.0, 0.5))] {
        let mut b = Body::crate_(2.0, 1.0, 3.0);
        b.push((6.0, 0.0), r);
        for _ in 0..60 { b.step(1.0 / 60.0); }
        println!("pushed {name}: moved {:.2}, turned {:.0} degrees", b.x.0, b.angle.to_degrees());
        println!("   the pushed point moves at {:.2?}", b.velocity_at(r));
    }
}
```

```output
pushed in the middle: moved 2.00, turned 0 degrees
   the pushed point moves at (2.00, 0.00)
pushed at the corner: moved 2.00, turned -138 degrees
   the pushed point moves at (3.20, 2.40)
```

Both centres move equally far! The push at the corner adds rotation *on top*. That seems wrong, but it is right: the same impulse gives the same momentum. (The hand simply does more work at the corner, because the point moves away faster.)

## Three dimensions

Two things get more difficult.

**Orientation** is a quaternion. It is advanced by \\( \dot q = \frac12 \omega q \\), with normalising afterwards.

**Inertia is a matrix.** A long box turns easily around its length, and heavily across it. In the body's own coordinates, the matrix is constant and usually diagonal. In the world, it rotates along: \\( I = R\\, I_0 R^T \\).

A consequence: *angular momentum* is conserved, but *angular velocity* is not constant, even with no force at all. Throw a phone up spinning around its middle axis, and it flips over half-way (**Dzhanibekov effect**, or tennis racket theorem). The formula is \\( I\dot\omega = \tau - \omega \times I\omega \\). Many game engines leave out the last term, since it easily becomes unstable.

## Static, kinematic, dynamic

- **Dynamic**: reacts to forces.
- **Static**: never moves. Infinite mass, so store \\( 1/m = 0 \\) and \\( 1/I = 0 \\). Then all formulas work without special cases. Therefore engines store the *inverse* mass.
- **Kinematic**: is moved by the program (lift, door), pushes others, and nothing pushes back.

## Sleeping

A pile of 1000 crates that are lying still needs no calculation. If a body has been slower than a threshold for half a second, it is put to sleep, until something touches it. Together with its **island**: all bodies connected by contacts.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Rigid body | Undeformable body |
| COM | Centre of mass |
| Torque | Turning effect of a force |
| Inertia tensor | Matrix of the moment of inertia |
| Inverse mass | 1/m, 0 for immovable |
| Kinematic | Moved by the program |
| Island, sleeping | Connected group; put to rest |
| Gyroscopic term | \\( \omega \times I\omega \\) |

## Exercises

1. A sphere and a ring roll down a slope. Who wins, and does the size matter?
2. Where must you hit a billiard ball horizontally so that it rolls immediately without sliding?
3. Extend the program by gravity and a floor that catches the lowest corner with a spring.

<details><summary>Answers</summary>

1. The sphere: less of the energy goes into the rotation. Size and mass cancel out.
2. At \\( \frac{7}{5} r \\) above the table: \\( J h = I\omega \\) with \\( v = \omega r \\) gives \\( h = \frac25 r \\) above the centre.

</details>

## Going deeper

- "Physically Based Modeling", Witkin and Baraff (SIGGRAPH course notes, free): the classic on rigid bodies.
- Chris Hecker's articles "Physics, The Next Frontier" (four parts).
