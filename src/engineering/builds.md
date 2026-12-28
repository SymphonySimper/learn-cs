# Builds, packages and CI

"But it works on my machine." This chapter is about why this sentence exists, and how you get rid of it.

## Build systems

A build is a graph: sources → intermediate results → program. Work through in topological order, and redo only what is out of date.

**Make** (1976) already says it:

```make
app: main.o util.o
	cc -o app main.o util.o
%.o: %.c util.h
	cc -c $<
```

A target is out of date if its source is *newer*. Simple, and wrong in some cases: compiler flags changed, clock changed, a forgotten dependency. (And yes, the indentation must be a tab.)

Modern ones (Bazel, Buck2, Nix) compare the **hash of all inputs**: sources, flags, compiler. Same hash = same result, so fetch it from the **cache**, even if a *colleague* built it:

```python
import hashlib

def h(*parts): return hashlib.sha256("\0".join(parts).encode()).hexdigest()[:8]
files = {"util.h": "int f();", "util.c": "int f(){return 1;}", "main.c": "int main(){return f();}"}
rules = {"util.o": (["util.c", "util.h"], "cc -c util.c"), "main.o": (["main.c", "util.h"], "cc -c main.c"),
         "app": (["main.o", "util.o"], "cc -o app")}
cache = {}

def build(target, ran):
    if target in files: return files[target]
    inputs, command = rules[target]
    key = h(command, *(build(i, ran) for i in inputs))               # command and *contents* of the inputs
    if key not in cache:
        ran.append(target)
        code = "".join(c for i in inputs for c in build(i, []) if not c.isspace())      # "compiler": ignores spaces
        cache[key] = h(target, code)
    return cache[key]

def show(what):
    ran = []; result = build("app", ran); print(f"{what:<28} ran {ran}  -> {result}")
show("first time")
show("nothing changed")
files["util.c"] = "int f(){return 2;}"; show("util.c changed")
files["util.c"] = "int f(){return 1;}"; show("changed back")
files["main.c"] = "int main(){ return f(); }"; show("only spaces in main.c")
```

```output
first time                   ran ['main.o', 'util.o', 'app']  -> 8083fbde
nothing changed              ran []  -> 8083fbde
util.c changed               ran ['util.o', 'app']  -> 79708801
changed back                 ran []  -> 8083fbde
only spaces in main.c        ran ['main.o']  -> 8083fbde
```

Two beautiful properties: changing back costs nothing. And if an intermediate result comes out *the same* (only spaces changed), everything after it stops (**early cutoff**).

**Hermetic**: the build sees only declared inputs. **Reproducible**: same input, bit for bit the same output. For this you have to remove timestamps, paths and random order. Benefit: anyone can check that a program was really made from this source code.

## Packages and versions

**SemVer**: a version is `MAJOR.MINOR.PATCH`. The first number changes if something breaks, the second if something new and compatible is added, the third if something is repaired. It is a promise, not a guarantee. **Hyrum's law**: with enough users, *every* observable behaviour is relied on by somebody.

`^1.4.2` means "≥ 1.4.2, < 2". The **lock file** writes down what was exactly chosen, with hashes. For applications always commit it.

Choosing matching versions for everyone is NP-complete (theory part): in fact, package managers contain a SAT solver, or something similar. **Diamond**: A needs X1, B needs X2. Cargo and npm can have both, Python only one.

**Attacks on the supply chain**: confusingly similar names (*typosquatting*), taken-over accounts, install scripts, and patient infiltration as with **xz** (2024): two years of friendly collaboration, then a back door. Help: few dependencies, lock files, wait a few days before updating, no install scripts, audits, SBOM.

## Environments

- **Language tools**: `rust-toolchain.toml`, `uv`, `.nvmrc`.
- **Containers**: whole userland in an image. Repeatable once built, but `apt install` in a Dockerfile gives something different next month.
- **Nix**: every package in its own path, whose hash comes from all its inputs. Several versions side by side, going back is trivial, the same environment for everyone. But it takes long to learn.

**Cross-compiling**: build for another machine. The compiler is the easy part, and the C libraries of the target are the hard one.

## CI

**Continuous integration**: everyone merges at least daily, and a machine checks every change. (It's a *habit*, not a server.)

A good order: formatting and lints (seconds) → build → fast tests → slow tests → package. Stop at the first failure.

- **Under 10 minutes**, or people do something else in the meantime. Cache, parallelise, run only what's affected.
- **Main is always green.** If broken: first undo it, then search.
- **Merge queue**: tests each change on top of the *one before it*, since two green ones can be red together.
- **The same commands locally** as in CI (`just check`).
- Secrets only for trusted branches. Pin foreign actions to a hash.

**Continuous delivery**: every green state *could* go live. **Continuous deployment**: it does.

**Artifacts**: build *once*, and carry the same thing through all stages. Do not build it again for each stage.

## Releases

A release needs a version, a changelog written for *people*, and a signature. **Feature flags** separate deploying (code is there) from releasing (users see it). A deploy is then something boring, as it should be. Clear away old flags.

## Jargon you can now read

| Term | Meaning |
|---|---|
| Incremental | Only what's changed |
| Hermetic, reproducible | Only declared inputs; same bits |
| Artifact, registry | Result; store for it |
| Lock file, pinning | Written-down versions |
| Transitive dependency | Dependency of a dependency |
| Breaking change | Forces users to adapt |
| Pipeline, runner | Sequence of checks; machine for it |
| LTS, EOL | Long support; end of support |
| Backport | Bring a repair to an old version |
| SBOM, SLSA | List of components; levels for proof of origin |

## Exercises

1. In the program, change `util.h`. What gets rebuilt?
2. Look at your project's dependency tree (`cargo tree`, `npm ls`). Which one surprises you?
3. Why does "clean and build again" so often help, and what does it say about the build system?

<details><summary>Answers</summary>

1. Both `.o` files and the program.
3. A dependency was not declared or detected. With hashes of all inputs, it would never be necessary.

</details>

## Going deeper

- "Build Systems à la Carte", Mokhov, Mitchell and Peyton Jones: order in the jungle.
- "Reflections on Trusting Trust", Ken Thompson: three pages, unforgettable.
- *Accelerate*, Forsgren, Humble and Kim: which practices measurably help.
- reproducible-builds.org.
