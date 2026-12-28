# Robotics

Computers have beaten the world champion at chess since 1997. Clearing a table is still difficult. **Moravec's paradox**: what's hard for people (arithmetic, logic) is easy for computers, and what every toddler can do (seeing, grasping, walking) is hard. Evolution had half a billion years for the second, and hardly any for the first.

A robot is where everything in this book comes together: mechanics, electronics, real time, networks, vision, planning, learning.

## The loop

```text
sense → estimate (where am I?) → plan → control → act → sense → …
```

At different speeds: motors 1000 times a second, path 10 times, the overall plan once. The fast level mustn't wait for the slow one.

## Geometry of a body

Each joint has its own coordinate system. From joint to joint, one multiplies matrices (graphics part).

- **Forward kinematics**: joint angles → where's the hand? Easy.
- **Inverse kinematics**: I want the hand *there* → which angles? Difficult: none, one, or infinitely many solutions.

```python
import math

def forward(angles, lengths=(1.0, 0.8, 0.5)):
    x = y = a = 0.0
    points = [(0.0, 0.0)]
    for angle, l in zip(angles, lengths):
        a += angle; x += l * math.cos(a); y += l * math.sin(a); points.append((x, y))
    return points

def inverse(target, angles, rounds=100):
    """Cyclic coordinate descent: turn each joint so that the hand points at the target, from the hand to the base."""
    for n in range(rounds):
        for j in reversed(range(len(angles))):
            points = forward(angles)
            (jx, jy), (hx, hy) = points[j], points[-1]
            angles[j] += math.atan2(target[1] - jy, target[0] - jx) - math.atan2(hy - jy, hx - jx)
        miss = math.dist(forward(angles)[-1], target)
        if miss < 1e-3: return n + 1, miss
    return rounds, miss

for target in [(1.2, 1.0), (-0.5, 1.5), (3.0, 0.0)]:
    angles = [0.3, 0.3, 0.3]
    n, miss = inverse(target, angles)
    shown = [round((math.degrees(a) + 180) % 360 - 180) for a in angles]
    print(f"{target}: {'reached' if miss < 1e-3 else f'out of reach by {miss:.2f}'} after {n} rounds, angles {shown}")
```

```output
(1.2, 1.0): reached after 2 rounds, angles [17, 16, 115]
(-0.5, 1.5): reached after 13 rounds, angles [54, 90, 10]
(3.0, 0.0): out of reach by 0.70 after 100 rounds, angles [0, 0, 0]
```

## Control: PID

The most frequently used piece of control engineering in the world. The error is \\( e \\) = target − actual, and three parts react to it:

\\[ u = K_p\\, e + K_i \int e \\, dt + K_d \frac{de}{dt} \\]

- **P**: the larger the error is, the harder it pushes. If it is alone, it oscillates, or stops just before the target.
- **I**: a remaining error adds up until it's gone.
- **D**: brakes when the target approaches quickly.

```python
def fly(kp, ki, kd, seconds=8.0, dt=0.01):
    height, speed, total, last = 0.0, 0.0, 0.0, 5.0
    path = []
    for step in range(int(seconds / dt)):
        error = 5.0 - height
        total += error * dt
        thrust = kp * error + ki * total + kd * (error - last) / dt
        last = error
        thrust = max(0.0, min(30.0, thrust))                          # real motors have limits
        speed += (thrust - 9.81) * dt                                 # 1 kg drone; nobody told the controller about g
        height = max(0.0, height + speed * dt)
        if height == 0.0: speed = max(speed, 0.0)
        path.append(height)
    return path

for name, gains in [("P", (8, 0, 0)), ("PD", (8, 0, 5)), ("PID", (8, 3, 5))]:
    path = fly(*gains)
    line = "".join("_.-=^*"[min(5, int(h / 1.5))] for h in path[::16])
    print(f"{name:<4}{line}  end {path[-1]:.2f} m, highest {max(path):.1f} m")
```

```output
P   ___.-=^********^=-._____.-=^^********^=-._____.-=^  end 7.86 m, highest 9.6 m
PD  ___...--------------------------------------------  end 3.77 m, highest 3.8 m
PID ___..----=========================================  end 5.01 m, highest 5.1 m
```

P swings for ever. PD settles, but too low: it never overcomes gravity entirely. PID finds the height.

There is a pitfall, called **integral windup**. If the drone is held, I grows to a gigantic value, and when it's released, it shoots off. So limit I.

Beyond that: **LQR** (optimal for linear systems), **MPC**: at each moment, calculate the best path for the next second, carry out only the first step, calculate anew. In walking robots and cars.

## Where am I?

- **Odometry**: count wheel turns. Drifts.
- **IMU**: measures acceleration and rotation. It is fast, but drifts even more.
- **GPS**: absolute, but metres off, and not indoors.
- **Lidar, camera**: compare with the map.

Fused with a **Kalman filter** (planning chapter): the quick, drifting ones for the moment, the slow, absolute ones for the correction.

**SLAM** (simultaneous localisation and mapping): no map? Then build one, *while* you're locating yourself in it. Chicken and egg, solved by optimising over the whole path. The key moment: **loop closure**, "I've been here before", which straightens out all accumulated errors.

## Planning paths

In the space of joint angles (**configuration space**), the robot is a *point*, and obstacles have strange shapes. With six joints, six dimensions: a grid is hopeless. So at random: **RRT** lets a tree grow into free space, and **PRM** throws points and connects them.

## Learning

- **Imitation**: people control remotely, a network copies.
- **RL in simulation**, with randomly varied friction, masses, delays, then on the real device (*sim-to-real*). That's how four-legged robots learned to walk over rubble.
- **Foundation models** for robots (vision–language–action): picture + "put the cup in the sink" → movements. Being researched intensively. The bottleneck is data: there's no internet of movements.

## Self-driving cars

Perceive → predict (what will the pedestrian do?) → plan → control. 99% is a demonstration, and the remaining 1% is the work: the **long tail** of rare situations. Levels 0–5: at 2, *you* are responsible, and at 4 the car is, within a limited area.

## Safety

A program that crashes is annoying. A 100 kg arm that crashes is something else. So the emergency stop must be in *hardware*. Limits on force and speed belong below the clever part. Add a watchdog. Test first in simulation, then slowly, then behind a fence.

**ROS 2** is the usual framework: processes (*nodes*) that exchange messages (*topics*), plus ready-made parts for everything mentioned. **Gazebo**, **MuJoCo** and **Isaac** are used to simulate.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Actuator, end effector | Drive; hand or tool |
| DoF | Degrees of freedom |
| FK, IK | Forward, inverse kinematics |
| PID, MPC | See above |
| Setpoint, overshoot, settling | Target; going past it; calming down |
| Open / closed loop | Without / with feedback |
| SLAM, loop closure | Locating and mapping; recognising a place |
| C-space | Space of joint positions |
| Sim-to-real gap | Difference between simulation and reality |

## Exercises

1. Tune the PID so that it exceeds 5.2 m at no time and settles quickly.
2. Add a delay of 100 ms to the measurement. What happens to PD?
3. Buy a kit for 50 euros: two motors, distance sensor, microcontroller. Have it follow a line with a PID.

<details><summary>Answers</summary>

2. It begins to swing: the D-part brakes too late. Delay is the enemy of all control. Reduce the gains.

</details>

## Going deeper

- *Modern Robotics*, Lynch and Park. Free online, with videos.
- *Feedback Systems*, Åström and Murray. Free online.
- *Underactuated Robotics*, Russ Tedrake. Free online.
- "PID Without a PhD", Tim Wescott.
