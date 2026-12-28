# Computer vision and convolution

A picture of 224 × 224 pixels has 150,000 numbers. A fully connected layer with 1000 neurons would have 150 *million* weights, and would have to learn "cat at the top left" and "cat at the bottom right" separately. The solution makes use of what we know about pictures.

## Convolution

A small window of, say, 3×3 weights slides over the picture. At each place: multiply and add. The result is a map: *where* is this pattern?

Two assumptions are built in:

- **Local**: what matters stands close together.
- **The same everywhere**: an edge is an edge, no matter where. So the same weights are used everywhere (**weight sharing**). 9 numbers instead of millions.

```python
picture = ["..........", "..######..", "..######..", "..######..", "..######..", ".........."]
img = [[1.0 if c == "#" else 0.0 for c in row] for row in picture]

def convolve(img, kernel):
    k, pad = len(kernel), len(kernel) // 2
    h, w = len(img), len(img[0])
    at = lambda y, x: img[y][x] if 0 <= y < h and 0 <= x < w else 0.0
    return [[sum(kernel[i][j] * at(y + i - pad, x + j - pad) for i in range(k) for j in range(k))
             for x in range(w)] for y in range(h)]

vertical = [[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]]                    # Sobel: brighter on the right?
horizontal = [list(r) for r in zip(*vertical)]
gx, gy = convolve(img, vertical), convolve(img, horizontal)
for y in range(len(img)):
    signs = "".join("+" if v > 0 else "-" if v < 0 else "." for v in gx[y])
    edge = "".join("#" if (a * a + b * b) ** 0.5 > 2 else "." for a, b in zip(gx[y], gy[y]))
    print(picture[y], signs, edge)
```

```output
.......... .++....--. ..######..
..######.. .++....--. .########.
..######.. .++....--. .##....##.
..######.. .++....--. .##....##.
..######.. .++....--. .########.
.......... .++....--. ..######..
```

Traditionally, people thought up these numbers. In a **CNN** (convolutional neural network) they are *learned*. And what does the first layer learn? Edges and spots of colour, almost the same as people had devised, and as the visual cortex has.

## The building plan

```text
224×224×3 → [conv, norm, ReLU] ×n → halve → [...] → halve → ... → 7×7×512 → average → 1000 classes
```

Spatially smaller and smaller, with more and more channels. The **receptive field** grows: neurons in deep layers see the whole picture. Edges → textures → parts → objects.

- **Stride**: moving 2 pixels at a time halves the size. **Pooling**: take the largest or the mean of 2×2.
- **1×1 convolution**: only mixes channels.
- **Depthwise separable**: first each channel by itself, then mix. About a ninth of the calculations (MobileNet, for phones).

**History**: LeNet (1998, digits on cheques) → **AlexNet** (2012, halved nearly the error rate at ImageNet, the start of the deep learning wave) → VGG → **ResNet** (2015) → EfficientNet, ConvNeXt.

## Vision transformers

Cut the picture into 16×16 pieces, treat each like a word, and put it into a transformer (next part). It makes fewer assumptions, so it needs more data, but then it is better. Large models today are mostly **ViT**s; on small devices and with little data CNNs remain good.

## Tasks

- **Classification**: what is it?
- **Detection**: where is something, and what is it? The answer is a set of boxes. **YOLO** does it in one pass, in real time. **IoU** (area of overlap / total area) measures how well a box fits; **NMS** removes duplicates.
- **Segmentation**: gives a class to *each pixel*. **U-Net**: down to understand, and up again to be precise, with bridges between. **SAM**: "cut out what I'm clicking on", for anything.
- **Pose, depth, optical flow, OCR, tracking.**

## CLIP: pictures and text

400 million pairs of picture and caption from the internet. Two networks, one for pictures, one for text, trained so that matching pairs lie close together in the *same* vector space (**contrastive learning**).

It follows that you can search pictures with sentences, and classify without training: which is closest to the picture, "a photo of a dog" or "a photo of a cat"? (**Zero-shot**.) This bridge is also in nearly every image generator and multimodal language model.

## Three dimensions

Several cameras: from the shift of points follows the depth (**stereo**, epipolar geometry). From many photos comes the place of the cameras and a point cloud (**structure from motion**). **NeRF** and **Gaussian splatting** turn this into scenes you can fly through.

## Classical methods

Not outdated: thresholds, contours, Hough lines, SIFT/ORB feature points, optical flow. If the camera is fixed and the light constant (factory), 20 lines of **OpenCV** are often better than a network, and explainable.

## Where it breaks

- **Shortcuts**: recognises cows by the meadow, and no cow on the beach.
- **Adversarial examples**: invisible, deliberately chosen noise turns the panda into a gibbon with 99% certainty.
- **Shift**: another hospital, another scanner, and the accuracy collapses.
- **Skewed data**: face recognition with a multiple of the errors for dark-skinned women (*Gender Shades*, 2018).

## Jargon you can now read

| Term | Meaning |
|---|---|
| Kernel, filter, feature map | Sliding weights; the result |
| Channel | One layer of the map |
| Stride, padding | Step size; edge filled up |
| Receptive field | What a neuron sees |
| Bounding box, IoU, NMS, mAP | Box; overlap; removing duplicates; quality measure for detection |
| Semantic / instance segmentation | Class / individual object per pixel |
| Zero-shot | Without examples of the task |
| Contrastive | Bring matching ones together, push others apart |
| Data augmentation | Altered copies |

## Exercises

1. Which kernel leaves a picture as it is? Which blurs?
2. How many weights does a layer with 3×3, 64 channels in and 128 out have?
3. How large is the receptive field after three layers of 3×3 (stride 1)?

<details><summary>Answers</summary>

1. 1 in the middle, 0 otherwise; all 1/9.
2. 3·3·64·128 + 128 = 73,856. Independent of the picture's size.
3. 7×7. (Three times 9 = 27 weights rather than 49: that's why small kernels are used.)

</details>

## Going deeper

- Stanford's CS231n: the lecture notes are excellent.
- "Feature Visualization" (distill.pub): what neurons see.
- *Computer Vision: Algorithms and Applications*, Richard Szeliski. Free online.
