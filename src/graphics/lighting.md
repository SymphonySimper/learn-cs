# Light and materials

Why does metal look like metal, and skin like skin? It is all in one question: how much of the light that arrives here goes into my eye? For fifty years the answers were tricks. Since about 2012 almost everybody uses the same physically based model.

## The three questions

1. How much light arrives at this point, from which directions?
2. What does the material do with it?
3. What happens on the way to the eye?

## Diffuse: Lambert

Matt surfaces (chalk, paper) scatter light evenly in all directions. If light comes in at a slant, it is spread over a larger area. So:

\\[ L = \text{colour} \cdot \max(0, \\; n \cdot l) \\]

\\( n \\) the normal, \\( l \\) the direction towards the light. One dot product, and a ball looks round.

## Highlights: Blinn–Phong

Shiny surfaces mirror. The highlight is where the **half vector** between light and eye, \\( h = \text{normalize}(l + v) \\), points along the normal: \\( (n \cdot h)^s \\), with a large exponent for a smooth surface. Cheap, looks like plastic, and was the standard for thirty years.

## The rendering equation

Kajiya, 1986. Everything in graphics is an approximation of it:

\\[ L_o(x, v) = L_e(x, v) + \int_{\Omega} f(x, l, v) \\; L_i(x, l) \\; (n \cdot l) \\; dl \\]

In words: what goes to the eye = own glow + the sum over all directions of (incoming light × material × slant). \\( f \\) is the material function, the **BRDF**. The difficulty: \\( L_i \\) is the \\( L_o \\) of *other* places. Everything illuminates everything.

## Physically based (PBR)

Requirements for \\( f \\): never reflect more than arrives (**energy conservation**), and symmetric in light and eye.

The idea of **microfacets**: a rough surface consists of tiny mirrors. Roughness says how much their directions scatter.

\\[ f_{\text{spec}} = \frac{D \\, G \\, F}{4 (n \cdot l)(n \cdot v)} \\]

- **D**: how many of the tiny mirrors point along \\( h \\)? (GGX)
- **G**: how many of the tiny mirrors hide each other?
- **F**, **Fresnel**: at a flat angle, *everything* mirrors. Look at a lake: transparent below you, a mirror in the distance.

```rust
type V3 = [f32; 3];
fn dot(a: V3, b: V3) -> f32 { a[0] * b[0] + a[1] * b[1] + a[2] * b[2] }
fn unit(a: V3) -> V3 { let l = dot(a, a).sqrt(); a.map(|x| x / l) }

/// Light towards the eye for a grey material: Lambert + GGX.
fn brdf(n: V3, l: V3, v: V3, rough: f32, metal: bool) -> f32 {
    let (nl, nv) = (dot(n, l), dot(n, v));
    if nl <= 0.0 || nv <= 0.0 { return 0.0; }
    let h = unit([l[0] + v[0], l[1] + v[1], l[2] + v[2]]);
    let a2 = rough.powi(4);
    let d = a2 / (std::f32::consts::PI * (dot(n, h).powi(2) * (a2 - 1.0) + 1.0).powi(2));
    let shadowed = |c: f32| 2.0 * c / (c + (a2 + (1.0 - a2) * c * c).sqrt());
    let f0 = if metal { 0.8 } else { 0.04 };
    let f = f0 + (1.0 - f0) * (1.0 - dot(h, v)).powi(5);
    let specular = d * shadowed(nl) * shadowed(nv) * f / (4.0 * nl * nv);
    let diffuse = if metal { 0.0 } else { (1.0 - f) * 0.5 / std::f32::consts::PI };
    (specular + diffuse) * nl * 2.0                       // a light of strength 2
}

fn main() {
    let light = unit([-0.6, 0.7, 0.8]);
    let balls = [(0.9, false), (0.35, false), (0.35, true)];
    println!("      matt               shiny              metal");
    for row in 0..11 {
        let mut line = String::new();
        for (rough, metal) in balls {
            for col in 0..19 {
                let (x, y) = ((col as f32 - 9.0) / 9.0, (5.0 - row as f32) / 5.0);
                let r2 = x * x + y * y;
                line.push(if r2 >= 1.0 { ' ' } else {
                    let n = [x, y, (1.0 - r2).sqrt()];
                    let c = brdf(n, light, [0.0, 0.0, 1.0], rough, metal) + 0.02;
                    let c = c.powf(1.0 / 2.2);                                  // gamma
                    b".:-=+*#%@@"[(c * 10.0).min(9.0) as usize] as char
                });
            }
        }
        println!("{}", line.trim_end());
    }
}
```

```output
      matt               shiny              metal

    ********++=        ********++=        ---------:-
  **###******++=-    **###******++=-    ---=+++=----:::
 **###******+++==:  ***###%#***+++=-:  --=+@@@@*=---::::
 ***********+++=-:  ****###***++++=-:  --=+@@@@+=---::::
 *********++++==-:  *********+++==--:  ---==++==---:::::
 +*****+++++==--::  +*****+++++==-:::  -----------::::::
 +++++++++===-::::  =++++++++===-::::  -::-----:::::::::
  ========--:::::    -=======--:::::    :::::::::::::::
    ::-::::::::        ::-::::::::        :::::::::::
```

Artists need only a few knobs:

- **Base colour**: the colour of the material itself.
- **Metallic**: is it a metal? The value is 0 or 1. *Metals* have no diffuse part, and mirror in colour (gold!). *Non-metals* mirror about 4% without colour.
- **Roughness**.
- **Normal map**: a texture of normals that feigns small bumps without triangles.

Whatever you build with them looks right *in every light*. That is the gain compared with the old tricks.

## Kinds of light

- **Directional**: light such as the sun's. All rays are parallel.
- **Point**: decreases with \\( 1/r^2 \\).
- **Spot**: light in the shape of a cone.
- **Area**: light from a surface, such as a window. It gives soft shadows, and is expensive.
- **Image-based** (IBL): a panorama as a light source, prepared by blurring for each roughness. It is what makes metal look real, since metal shows nothing but its surroundings.
- **Emissive**: glows by itself.

## Indirect light

Red wall, and the white floor beside it gets reddish. Without **global illumination**, shadows are black, which one used to hide with a constant (*ambient*). Options: **baked** into textures (**lightmaps**, only for what does not move), **probes** in space, **screen-space** tricks, or real ray tracing. The next two chapters are about it.

## More materials

- **Subsurface scattering**: in skin, wax and milk, light goes in and comes out somewhere else.
- **Transmission**: glass; refraction by Snell's law.
- **Anisotropic**: brushed metal, hair.
- **Clear coat**: a thin shiny layer, as on car paint. **Sheen**: a soft glow at the edges, as on velvet.
- **Volumes**: fog, clouds, smoke. Along the ray, light gets swallowed (\\( e^{-\sigma t} \\), Beer–Lambert) and scattered.
- **Toon**: divide \\( n \cdot l \\) into steps. Not everything has to be realistic.

## The camera

Calculate in HDR. Then apply the exposure, **tone mapping** (ACES, AgX) and gamma, in this order. **Bloom** makes very bright things shine over their edges, since real lenses do that too.

## Jargon you can now read

| Term | Meaning |
|---|---|
| BRDF, BSDF | Material function; also with transmission |
| Diffuse, specular | Scattered; mirroring |
| Fresnel, F0 | More mirroring at a flat angle; value head-on |
| GGX | The usual distribution of microfacets |
| PBR, metallic–roughness | Physically based; the usual parameters |
| IBL, environment map | Light from a panorama |
| GI | Global illumination |
| Radiance, irradiance | Light along a ray; arriving on a surface |
| Tangent space | Coordinates of the normal map |
| Albedo | Reflected share, without light or shadow |

## Exercises

1. Give the balls colour. What colour has the highlight on a red plastic ball, and on gold?
2. Why does everything look wrong if you forget gamma?
3. Add a second light. What has to be done with the two results?

<details><summary>Answers</summary>

1. White on plastic (mirroring without colour), golden on gold.
2. The transition from light to shadow gets too hard and too dark, and adding two lights is too bright.
3. Add. Light is linear.

</details>

## Going deeper

- *Physically Based Rendering*, Pharr, Jakob and Humphreys. Free online (pbr-book.org).
- "Real Shading in Unreal Engine 4", Brian Karis; Google's Filament documentation: an excellent explanation.
- "Lights and Shadows", Bartosz Ciechanowski (interactive).
