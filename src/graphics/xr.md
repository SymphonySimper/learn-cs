# Virtual and augmented reality

**VR** replaces what you see. **AR** adds to it. **MR/XR** are collective terms. Technically it's a game with two eyes and a merciless deadline: if the picture lags behind the head, people feel sick.

## Two eyes

The eyes are about 63 mm apart, and see slightly different pictures. The brain calculates depth from the difference (**parallax**). So: render the scene twice, with cameras shifted by half the distance to each side. Lenses in front of the screen distort, so the picture is pre-distorted the opposite way.

Twice as many pixels, 90 times a second, at over 2000×2000 per eye. What helps:

- **Single-pass stereo**: one draw call for both eyes.
- **Foveated rendering**: we only see sharply in the centre, about 2°. Follow the gaze (**eye tracking**), and compute the rest coarsely. Saves more than half.

## Motion to photon

From moving the head to the light in the eye: less than **20 ms**. A normal game takes 50–100. The tricks:

1. **Predict**: don't draw where the head *is*, but where it will be when the picture appears.
2. **Reproject** (timewarp): the picture is finished, but the head has moved on. So shift the finished picture by the latest rotation just before it's shown. Costs under 1 ms, and also fills in if a frame is late.

```python
import math, random
random.seed(1)

def head(t): return 30 * math.sin(2 * math.pi * 0.8 * t)                 # degrees; someone looks left and right
def error(latency, predict, warp_at=None):
    worst = 0.0
    for i in range(500):
        t = i / 90
        speed = (head(t) - head(t - 0.005)) / 0.005                       # what the gyroscope says
        drawn = head(t) + (speed * latency if predict else 0)
        if warp_at is not None:                                            # correct again shortly before display
            u = t + latency - warp_at
            drawn = head(u) + (head(u) - head(u - 0.005)) / 0.005 * warp_at
        worst = max(worst, abs(drawn - head(t + latency)))
    return worst
for name, args in {"50 ms, nothing": (0.05, False), "20 ms, nothing": (0.02, False), "20 ms, predicted": (0.02, True),
                   "20 ms, reprojected 3 ms before": (0.02, True, 0.003)}.items():
    print(f"{name:<32} picture is off by up to {error(*args):.2f} degrees")
```

```output
50 ms, nothing                   picture is off by up to 7.52 degrees
20 ms, nothing                   picture is off by up to 3.01 degrees
20 ms, predicted                 picture is off by up to 0.19 degrees
20 ms, reprojected 3 ms before   picture is off by up to 0.01 degrees
```

One degree is about 20 pixels on such a display. That's why the picture "swims" with a naive program.

(Reprojecting rotation is easy. For movement, near things shift more than distant ones, so you need the depth too, and there are gaps.)

## Where is the head?

**6 DoF**: three rotations + three shifts. (**3 DoF**: only rotating, like old phone headsets.)

**Inside-out tracking**: cameras in the headset follow points in the room and fuse this with acceleration sensors: visual SLAM ([robotics](../ai/robotics.md)). Sensors 1000 times a second, cameras 30 times to correct the drift.

## Augmented

- **Passthrough**: cameras film the room, and the screen shows it with additions. Everything can be changed, but the world has latency and noise.
- **Optical**: transparent glasses. The world is real, but you can only *add* light, never show black.

What makes it believable: **anchors** (stays put when you walk around), **occlusion** (the real table covers the virtual cat; needs the depth of the room), **light** that matches the room, **shadows** on the real floor. The last does more than any polygon.

## Interaction

What works on a screen often fails here:

- Make text large, and place it 1–3 m away. Menus on the arm or fixed in the room, never glued to the face.
- **Hands**: point and pinch, gaze + pinch, controllers. No resistance: a virtual wall doesn't stop your hand.
- Holding arms out makes them tired in a minute (**gorilla arm**).
- **Sickness** arises when the eyes report movement and the balance organ doesn't. So *never* move the camera yourself. Teleport, or narrow the field of view while moving. Never drop below the frame rate.
- **Presence** (the feeling of being there) is broken by small things: a hand that goes through a table.

## Building

**OpenXR** is the common interface for all headsets. **Unity**, **Unreal**, **Godot** support it. **WebXR** does the same in the browser. **ARKit, ARCore** on phones: planes, light, anchors, ready-made.

Start in the simulator, but test on real people. And after an hour of developing, you yourself are used to it, so you're no longer suitable for testing.

**Where it's useful**: training for dangerous or expensive things (surgery, aeroplanes, firefighting), planning in space, maintenance with instructions on the object, therapy, games. For office work, weight and resolution still speak against it.

**Privacy**: gaze, gait and room are recorded. Where you look and for how long says more about you than your clicks.

## Jargon you can now read

| Term | Meaning |
|---|---|
| VR, AR, MR, XR | Replaced; added to; mixed; all of them |
| HMD, IPD | Headset; distance between the eyes |
| DoF (3/6) | Rotating only; rotating and moving |
| Motion-to-photon | Delay from movement to light |
| Reprojection, timewarp | Shifting the finished picture at the last moment |
| Foveated rendering | Sharp only where one is looking |
| Inside-out tracking | Cameras in the headset itself |
| Passthrough | Filmed reality |
| Anchor, occlusion | Fixed point in the room; real covers virtual |
| Vergence–accommodation conflict | Eyes turn to 50 cm, but focus at 2 m |

## Exercises

1. In the program, double the frequency of the head movement. Which method suffers most?
2. Why does predicting fail with sudden stops, and why isn't that so bad?
3. Build a WebXR page with a cube which you can walk around.

<details><summary>Answers</summary>

1. The one without prediction grows in proportion to the speed; prediction in proportion to the *acceleration* × latency².
2. It goes on for a moment and overshoots. With 20 ms it's small, and reprojection corrects most of it.

</details>

## Going deeper

- *Virtual Reality*, Steven LaValle. Free online, from optics to the brain.
- "Latency – the sine qua non of AR and VR", Michael Abrash.
- The OpenXR specification's introduction.
