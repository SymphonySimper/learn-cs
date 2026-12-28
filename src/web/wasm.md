# WebAssembly

**WebAssembly** (Wasm) is a machine code for a machine that does not exist. Every browser translates it into the real one. So C, C++, Rust or Go run on the web, almost at native speed, and in a sandbox. Today it is used outside the browser too.

## The machine

- A **stack machine** with four number types: `i32, i64, f32, f64` (plus SIMD vectors and references).
- A **linear memory**: one large array of bytes, separate from everything else.
- **Structured control flow**: blocks and loops, no arbitrary jumps.
- **No access to the outside.** Not to files, time or screen. Only functions that are expressly passed in (**imports**).

You know the stack machine from the chapter on virtual machines. Let us write a module by hand, byte by byte:

```js
const bytes = new Uint8Array([
  0x00, 0x61, 0x73, 0x6d, 0x01, 0x00, 0x00, 0x00,        // "\0asm", version 1
  0x01, 0x07, 0x01, 0x60, 0x02, 0x7f, 0x7f, 0x01, 0x7f,  // types: one, (i32, i32) -> i32
  0x03, 0x02, 0x01, 0x00,                                // functions: one, of type 0
  0x07, 0x07, 0x01, 0x03, 0x61, 0x64, 0x64, 0x00, 0x00,  // exports: "add" = function 0
  0x0a, 0x09, 0x01, 0x07, 0x00,                          // code: one body, no locals
  0x20, 0x00,                                            //   local.get 0
  0x20, 0x01,                                            //   local.get 1
  0x6a, 0x0b,                                            //   i32.add, end
]);
console.log(WebAssembly.validate(bytes));
const { instance } = await WebAssembly.instantiate(bytes);
console.log(instance.exports.add(20, 22), instance.exports.add(2147483647, 1));
```

```output
true
42 -2147483648
```

41 bytes, and the second result shows real 32-bit arithmetic with overflow.

Here is the same in text form (**WAT**):

```text
(module
  (func (export "add") (param i32 i32) (result i32)
    local.get 0
    local.get 1
    i32.add))
```

## Why it is safe

Before running, the module is **validated** in a single pass: the types on the stack are right everywhere, jumps only go to valid targets. Memory accesses are checked against the size of its *own* memory. The call stack is not in that memory, so an overflow cannot redirect a return address.

An error *within* the module can still destroy the module's own data. But it doesn't get out.

(The bounds check costs almost nothing: 32-bit addresses in a reserved area of 8 GB. Whatever is outside hits pages that do not exist, and the MMU reports it.)

## From Rust

```rust,ignore
use wasm_bindgen::prelude::*;

#[wasm_bindgen]
pub fn count_words(text: &str) -> usize { text.split_whitespace().count() }
```

`wasm-pack build` makes a package from this that JavaScript can import. What is going on beneath: only numbers can cross the border. So for a string, the glue code reserves space in the linear memory, copies the text (UTF-16 → UTF-8), and passes pointer and length.

## The border is expensive

Each call across costs little, but *copying* costs. So:

- Few large calls instead of many small ones.
- Leave the data on one side, and do not copy them back and forth. JavaScript can look into the linear memory directly (`new Float32Array(memory.buffer, ptr, len)`), without copying.
- The DOM can only be reached through JavaScript. Changing a page with Wasm is not faster.

## When is it worth it?

**Yes**: existing C/C++/Rust code on the web (SQLite, FFmpeg, PDF, codecs); much computing (image, audio, physics, cryptography, CAD); *predictable* speed, since there is no garbage collection pausing it.

**No**: ordinary user interfaces. V8 is very good, and the difference for typical code is a factor of 1 to 3, not 100.

Well-known users: Figma, Google Earth, Photoshop on the web, AutoCAD.

## Extensions

- **SIMD**: 128 bits.
- **Threads**: shared memory with atomics (the page needs special headers, because of Spectre).
- **GC**: Kotlin, Dart, Java can use the browser's collector and need not bring their own.
- **Exceptions, tail calls, 64-bit memory.**

## Outside the browser

Wasm is a small, fast, safe sandbox that starts in microseconds. That is attractive elsewhere:

- **Plugins**: a program runs extensions of strangers without danger (Envoy, Zed, Figma, databases).
- **Serverless at the edge**: Cloudflare and Fastly do this. Starting a container takes 100 ms and more. A WebAssembly instance starts in under 1 ms.
- **WASI**: standardised interface to files, network, clock. *Capability-based*: a module may open only the folder it was handed.
- **Component model**: modules in different languages exchange real types (strings, lists, records) through an interface description (WIT).

Runtimes: Wasmtime, Wasmer, WasmEdge.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Module / instance | The code / running, with memory |
| Linear memory | The one byte array |
| Import, export | From outside; to the outside |
| WAT | Text form |
| Trap | Abort on an error |
| Glue code | JavaScript that translates between the two |
| Emscripten, wasm-bindgen | Tools for C/C++; for Rust |
| WASI | System interface |
| AOT, JIT | Translating beforehand; while running |

## Exercises

1. Change the module so that it computes `a * b` (`i32.mul` is `0x6c`).
2. Extend it to `a * a + b`. What do you have to change besides the code? (Lengths!)
3. You want to darken an image of 4000×3000. How do you divide the work between JS and Wasm?

<details><summary>Answers</summary>

2. Code: `20 00 20 00 6c 20 01 6a 0b`. The body gets 3 bytes longer: 0x07 → 0x0a, and the section 0x09 → 0x0c.
3. Reserve memory in Wasm, put the pixels in *once*, one call for the entire image, show the result directly from the memory. Then think about whether a shader on the GPU isn't still better.

</details>

## Going deeper

- "Lin Clark's cartoon introduction to WebAssembly" (Mozilla).
- *Rust and WebAssembly* (free book): Game of Life step by step.
- The specification is unusually readable.
