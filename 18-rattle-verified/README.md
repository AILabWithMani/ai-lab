# 18 · Anthropic's Rattle: what "verified" code actually proves

Video: [*Anthropic's Rattle: What "Verified" Code Actually Proves*](https://youtu.be/obzzOrRbJbk) on [AI Lab with Mani](https://www.youtube.com/@AILabWithMani).

[Rattle](https://github.com/anthropics/rattle) is Anthropic's research-preview language: Rust-like code with
`requires` / `ensures` contracts, proved by its own proof checker (AnTT) and verified down to x86-64 machine code.
This folder is one small function, `middle(low, high)` (the midpoint of a binary search), in three versions, plus one
of the three parser bugs from [modulovalue.com](https://modulovalue.com/blog/bugs-in-a-verified-parser/).

| File | What it is |
|---|---|
| `versions/a-obvious.rt` | `(low + high) / 2`. The tests pass; the proof fails: `low + high` can overflow a `u32`. |
| `versions/b-fixed.rt` | `low + (high - low) / 2`. The proof passes, the tests pass. |
| `versions/c-lazy-contract.rt` | Contract only says `result ≤ high`; the code returns `low`. The proof passes; the test fails. |
| `middle/BUILD.bazel`, `middle/proofs/Lib.antt` | The crate. `--define proofs=off` builds and tests it without proofs. |
| `parser/versions/rejected.rt`, `accepted.rt` | `trait Shown: spec {}` is rejected ("expected `{`"); `spec + Named` builds. |
| `user.bazelrc` | Caps Bazel at 6 jobs / 14 GB so a 24 GB WSL machine stays responsive. |

## Setup

Rattle runs only on **x86-64 Linux with AVX2** (WSL works; ARM machines such as a DGX Spark or a Mac don't). You need
16 GB of memory, ~10 GB of disk, `gcc`, `git` and [Bazelisk](https://github.com/bazelbuild/bazelisk) as `bazel`.
There is no prebuilt compiler: build it from source (`rattle/bootstrap.sh`, 4-6 h on 12 cores with 32 GB, see the
Rattle README) or copy one built at the **same commit**. Mine was built at `3237c1496bb7566637d2bacf51c67d8c984d4e56`.

```sh
git clone https://github.com/anthropics/rattle.git && cd rattle && git checkout 3237c1496bb7566637d2bacf51c67d8c984d4e56
install -D -m 755 <your rattle binary> rattle/build/rattle
cd rattle
cp <this folder>/user.bazelrc .                                  # optional caps
mkdir -p ailab && cp -r <this folder>/middle <this folder>/parser ailab/
mkdir -p ailab/middle/src ailab/parser/src
cp <this folder>/versions/a-obvious.rt ailab/middle/src/lib.rt

bazel test --define proofs=off //ailab/middle:middle_test        # tests only: passes
bazel build //ailab/middle                                       # with the proof: fails, prints the counterexample
cp <this folder>/versions/b-fixed.rt ailab/middle/src/lib.rt
bazel build //ailab/middle && bazel test //ailab/middle:middle_test
cp <this folder>/versions/c-lazy-contract.rt ailab/middle/src/lib.rt
bazel build //ailab/middle && bazel test //ailab/middle:middle_test   # proof passes, test fails

cp <this folder>/parser/versions/rejected.rt ailab/parser/src/lib.rt && bazel build //ailab/parser   # expected `{`
cp <this folder>/parser/versions/accepted.rt ailab/parser/src/lib.rt && bazel build //ailab/parser   # builds
```

The first proved build checks the standard library and logic once: 7 min 14 s on my machine with the caps above.

## Measured on my PC (2026-12-20, recorded runs)

NucBox K11, Ubuntu in WSL, x86-64, 8 cores, 24 GB; Rattle 3237c14; Bazel 9.

| Version | Tests | Proof |
|---|---|---|
| a, obvious | 1 test (4 asserts) passes | fails: goal `(args.low + args.high) < (2 ^ 32)` at `low = high = 2147483648` |
| b, fixed | passes (5.0 s) | passes (build 4.1 s) |
| c, lazy contract | `0 passed, 1 failed` | passes |

The compiler itself I built on a bigger x86 server (24 cores, CPU only): 1 h 55 min, peak 30.5 GB of memory, stages 4
and 5 byte-identical. The Rattle README quotes 4-6 hours on 12 cores with 32 GB.

## Links

- Rattle: https://github.com/anthropics/rattle (guide: `rattle/docs/GUIDE.md`, threat model: `rattle/docs/THREAT_MODEL.md`)
- Three bugs in Anthropic's verified Rattle parser: https://modulovalue.com/blog/bugs-in-a-verified-parser/
- Joshua Bloch, Nearly All Binary Searches and Mergesorts are Broken (2006):
  https://research.google/blog/extra-extra-read-all-about-it-nearly-all-binary-searches-and-mergesorts-are-broken/
