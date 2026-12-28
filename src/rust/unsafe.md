# Unsafe Rust and FFI

The compiler can prove only so much (Rice's theorem again). Somebody has to talk to the hardware, to the operating system and to C libraries, or write a data structure that the borrow checker does not understand. For that there is `unsafe`.

## What it allows

Inside an `unsafe` block, you may do five additional things:

1. dereference raw pointers (`*const T`, `*mut T`);
2. call `unsafe` functions, including C functions;
3. read or write mutable global variables;
4. implement `unsafe` traits (`Send`, `Sync`);
5. read fields of a `union`.

Nothing else is switched off. The borrow checker still checks references. `unsafe` does not mean "dangerous", but "**I, not the compiler, vouch for this**".

If you break the rules, you have undefined behaviour, exactly as in C.

## Safe walls around unsafe cores

The key idea is an **abstraction boundary**. `Vec`, `Mutex` and `HashMap` contain unsafe code. But no safe code using them can cause undefined behaviour, whatever it does. Such an interface is called **sound**.

```rust
use std::alloc::{alloc, dealloc, Layout};

/// A stack of fixed capacity.
pub struct Stack<T> {
    ptr: *mut T,
    len: usize,
    cap: usize,
}

impl<T> Stack<T> {
    pub fn new(cap: usize) -> Self {
        let layout = Layout::array::<T>(cap).unwrap();
        assert!(layout.size() > 0, "empty allocations are not allowed");
        // SAFETY: the size of the layout is not zero.
        let ptr = unsafe { alloc(layout) } as *mut T;
        assert!(!ptr.is_null(), "out of memory");
        Stack { ptr, len: 0, cap }
    }

    pub fn push(&mut self, value: T) -> Result<(), T> {
        if self.len == self.cap { return Err(value); }
        // SAFETY: len < cap, so the slot is inside the allocation and unused.
        unsafe { self.ptr.add(self.len).write(value) };
        self.len += 1;
        Ok(())
    }

    pub fn pop(&mut self) -> Option<T> {
        if self.len == 0 { return None; }
        self.len -= 1;
        // SAFETY: slots below the old len are initialised, and by lowering
        // len first we make sure that nobody reads this one again.
        Some(unsafe { self.ptr.add(self.len).read() })
    }
}

impl<T> Drop for Stack<T> {
    fn drop(&mut self) {
        while self.pop().is_some() {}
        // SAFETY: allocated in new() with the same layout.
        unsafe { dealloc(self.ptr as *mut u8, Layout::array::<T>(self.cap).unwrap()) };
    }
}

fn main() {
    let mut s = Stack::new(2);
    s.push("a".to_string()).unwrap();
    s.push("b".to_string()).unwrap();
    println!("{:?}", s.push("c".to_string()));
    println!("{:?} {:?} {:?}", s.pop(), s.pop(), s.pop());
}
```

```output
Err("c")
Some("b") Some("a") None
```

Note:

- Every `unsafe` has a `SAFETY` comment that says why it is right. This is the convention, and it forces you to think.
- The proof depends on the invariant `len <= cap`, and on *slots below len being initialised*. Any safe method in this module that changed `len` wrongly would destroy it. So the module, with its private fields, is the unit you must check, not only the block.

## Tools

- **Miri** (`cargo miri test`) interprets the program and reports undefined behaviour, including breaches of the aliasing rules.
- **Sanitizers** work as in C.
- **loom** tries all interleavings of concurrent code.
- `cargo geiger` counts unsafe code in your dependencies.

## Calling C

C's conventions are the common language of all languages. In Rust, you write:

```rust
use std::ffi::{c_char, c_double, CStr, CString};

unsafe extern "C" {
    fn strlen(s: *const c_char) -> usize;
    fn cos(x: c_double) -> c_double;
    fn getenv(name: *const c_char) -> *const c_char;
}

/// A safe wrapper: handles the zero byte, the null pointer and the lifetime.
fn env(name: &str) -> Option<String> {
    let name = CString::new(name).ok()?;            // adds the zero byte
    // SAFETY: name is a valid C string, and no other thread changes the environment.
    let p = unsafe { getenv(name.as_ptr()) };
    if p.is_null() { return None; }
    // SAFETY: getenv returned a valid C string. We copy it at once.
    Some(unsafe { CStr::from_ptr(p) }.to_string_lossy().into_owned())
}

fn main() {
    let s = CString::new("hello").unwrap();
    // SAFETY: s is a valid C string, and cos accepts every number.
    println!("{} {}", unsafe { strlen(s.as_ptr()) }, unsafe { cos(0.0) });
    println!("{:?} {}", env("SURELY_NOT_SET"), env("PATH").is_some());
}
```

```output
5 1
None true
```

At this border you must translate everything that C leaves unsaid: Who frees it? Can it be null? May it be called from several threads? How long is it valid? A good wrapper puts the answers into types.

**bindgen** generates declarations from C headers. In the other direction, `#[unsafe(no_mangle)] pub extern "C" fn …` makes a Rust function callable from C, with `cbindgen` for the header. Give structs `#[repr(C)]`, because otherwise Rust may reorder the fields. And no panic may cross into C.

For Python there is **PyO3**, for JavaScript **wasm-bindgen** and **napi-rs**. A typical use: the hot 5% of a slow program, rewritten in Rust.

## no_std

Without an operating system (microcontrollers, kernels, boot loaders), there is no standard library. `#![no_std]` leaves `core`: everything that needs neither heap nor system. Types, traits and iterators all work. The chapter on embedded systems returns to this.

## Do you need it?

Most Rust programmers rarely write `unsafe`. Reasons that are good: FFI, hardware, a data structure that is impossible otherwise, a hot spot *measured* and not solvable in other ways. A bad reason: "the borrow checker annoys me".

## Jargon you can now read

| Term | Meaning |
|---|---|
| Raw pointer | A pointer without guarantees |
| Soundness | Safe code cannot cause UB through this interface |
| SAFETY comment | The reason why an unsafe block is right |
| Miri | An interpreter that finds UB |
| FFI, bindings | Calling other languages; the declarations for it |
| `repr(C)` | Lay out fields as C does |
| no_std | Without the standard library |
| Stacked/Tree Borrows | Models of the aliasing rules for unsafe code |

## Exercises

1. Is a function sound that is declared safe and contains `unsafe { *slice.as_ptr().add(i) }` without checking i?
2. Why must `pop` lower `len` *before* reading?
3. What would be wrong with `impl<T> Clone for Stack<T>` that just copies the three fields?
4. Wrap `qsort` from C in a safe function for `&mut [i32]`.

<details><summary>Answers</summary>

1. No. A safe caller could pass a bad i and cause UB. Check it, or declare the function `unsafe` and document the condition.
2. In this code, the order would not matter, as nothing in between can panic. But the pattern is a good habit: if there were a panic after `read` and before lowering, `drop` would read the same value again. That is a double free.
3. Both would own the same memory: use after free and double free.
4. `extern "C" fn cmp(a: *const c_void, b: *const c_void) -> c_int` casts to `*const i32` and compares. Pass pointer, length, 4 and cmp. It is safe because the slice guarantees pointer and length, and i32 is totally ordered.

</details>

## Going deeper

- *The Rustonomicon*, the official book on unsafe Rust. Free.
- The source of `Vec` in the standard library. You can read it now.
