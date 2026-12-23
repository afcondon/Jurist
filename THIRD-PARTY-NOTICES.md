# Third-party notices

Jurist's own code is under the MIT licence in [`LICENSE`](./LICENSE). This
file covers what is in the repository and derives from someone else's work.

Every licence below was read from its source on 2026-12-22, and each entry
says where. "Registry tarball" means
`https://packages.registry.purescript.org/<package>/<version>.tar.gz`.
Copyright lines are given as upstream writes them. KaTeX and the libraries
inside two compiled bundles are listed with the examples, in
[jurist-examples](https://github.com/afcondon/jurist-examples/blob/main/THIRD-PARTY-NOTICES.md).

| Here | Derives from | Licence |
|---|---|---|
| `backend-jl/.../Codegen/Julia/Builder.purs`, part of `backend-jl/src/Main.purs` | purescript-backend-optimizer | MIT |
| `src/Language/PureScript/Julia/Foreigns.hs` | the JavaScript foreign modules of 25 PureScript core libraries | BSD-3-Clause, MIT |
| `_runtime_lazy` in `src/Language/PureScript/Julia/Make.hs` | the PureScript compiler | BSD-3-Clause |
| `docs/design-decisions/README.md`, `CONTRIBUTING.md`, `.github/workflows/ci.yaml` (parts) | purescript-backend-wasm | MIT |

The shims and the runtime are also written into the output of every program
`purejl` compiles. Anyone distributing such output is distributing those
parts too, and the notices for them go with it.

## purescript-backend-optimizer

- **Upstream:** <https://github.com/aristanetworks/purescript-backend-optimizer>
  at `4810dc03048dbfed5bb194cb5b6120aa4a20be59`, the commit in
  `bin/optimizer-pin`. Licence read from `LICENSE` at that commit (identical
  to `backend-es/LICENSE`).
- **`backend-jl/src/PureScript/Backend/Optimizer/Codegen/Julia/Builder.purs`**
  is a copy of
  `backend-es/src/PureScript/Backend/Optimizer/Codegen/EcmaScript/Builder.purs`.
  Only the module name and the header comment differ.
- **`backend-jl/src/Main.purs`** adapts the command-line argument record from
  `backend-es/src/Main.purs` (`--corefn-dir`, `--output-dir`). The rest is
  Jurist's.

```text
The MIT License (MIT)

Copyright © 2022 Arista Networks, Inc.

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in
all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
THE SOFTWARE.
```

## PureScript core libraries

`src/Language/PureScript/Julia/Foreigns.hs` holds 62 Julia modules, written
to match the behaviour of the JavaScript foreign modules of the packages
below. How close they are varies:

- **Close translations**, following the original's structure:
  `traverseArrayImpl` (`Data.Traversable`), `ordArrayImpl` (`Data.Ord`),
  `Data.Unfoldable`, `Data.Unfoldable1`, the folds, scans, searches and
  indexed updates of `Data.Array` and `Data.Array.NonEmpty.Internal`, the
  loops of `Effect` and `Control.Monad.ST.Internal`, `Foreign.Object`, and
  `_caseJson` and `_compare` in `Data.Argonaut.Core`.
- **One-line equivalents** of one-line originals: most of the rest.
- **Written for Julia, sharing only names and behaviour:** the JSON printer
  and parser (the originals call `JSON.stringify` and `JSON.parse`), array
  sorting, `Effect.Exception`, `Data.String.CodeUnits` and
  `Data.String.CodePoints`, and the number parsing and formatting.
  `Data.String.Regex` is a stub that raises an error.

Licences were read from the registry tarball of the version shown, the one the
test suite was resolved to when this was written (`assert` is not in its
dependencies; 6.0.1 is the version in the package set). The shims do not
record which version they were first written against. The full texts are in the
appendix, under the name in the last column.

| Package | Shim modules | Licence | Copyright | Text |
|---|---|---|---|---|
| `argonaut-core` 7.0.0 | `Data.Argonaut.Core`, `Data.Argonaut.Parser` | MIT | Copyright (c) 2015 PureScript Contrib | MIT-1 |
| `arrays` 7.3.0 | `Data.Array`, `Data.Array.ST`, `Data.Array.ST.Partial`, `Data.Array.NonEmpty.Internal` | BSD-3-Clause | Copyright 2018 PureScript | BSD-3-Clause-1 |
| `assert` 6.0.1 | `Test.Assert` | BSD-3-Clause | Copyright 2018 PureScript | BSD-3-Clause-1 |
| `console` 6.1.0 | `Effect.Console` | BSD-3-Clause | Copyright 2018 PureScript | BSD-3-Clause-1 |
| `control` 6.0.0 | `Control.Extend` | BSD-3-Clause | Copyright 2018 PureScript | BSD-3-Clause-1 |
| `effect` 4.0.0 | `Effect`, `Effect.Unsafe`, `Effect.Uncurried` | BSD-3-Clause | Copyright 2018 PureScript | BSD-3-Clause-1 |
| `enums` 6.0.1 | `Data.Enum` | BSD-3-Clause | Copyright 2018 PureScript | BSD-3-Clause-1 |
| `exceptions` 6.1.0 | `Effect.Exception` | BSD-3-Clause | Copyright 2018 PureScript | BSD-3-Clause-1 |
| `foldable-traversable` 6.0.0 | `Data.Foldable`, `Data.FunctorWithIndex`, `Data.Traversable` | BSD-3-Clause | Copyright 2018 PureScript | BSD-3-Clause-1 |
| `foreign-object` 4.1.0 | `Foreign.Object.ST`, `Foreign.Object.ST.Unsafe`, `Foreign.Object.Unsafe`, `Foreign.Object` | BSD-3-Clause | Copyright 2018 PureScript | BSD-3-Clause-1 |
| `functions` 6.0.0 | `Data.Function.Uncurried` | BSD-3-Clause | Copyright 2018 PureScript | BSD-3-Clause-1 |
| `integers` 6.0.0 | `Data.Int`, `Data.Int.Bits` | BSD-3-Clause | Copyright 2018 PureScript | BSD-3-Clause-1 |
| `lazy` 6.0.0 | `Data.Lazy` | BSD-3-Clause | Copyright 2018 PureScript | BSD-3-Clause-1 |
| `nullable` 6.0.0 | `Data.Nullable` | MIT | Copyright (c) 2015 Phil Freeman | MIT-1 |
| `numbers` 9.0.1 | `Data.Number`, `Data.Number.Format` | BSD-3-Clause | Copyright 2016-2022 PureScript | BSD-3-Clause-1 |
| `partial` 4.0.0 | `Partial.Unsafe`, `Partial` | BSD-3-Clause | Copyright 2018 PureScript | BSD-3-Clause-1 |
| `prelude` 6.0.1 | `Data.Unit`, `Data.HeytingAlgebra`, `Data.Eq`, `Data.Ord`, `Data.Show`, `Data.Semiring`, `Data.Ring`, `Data.EuclideanRing`, `Data.Bounded`, `Data.Semigroup`, `Data.Functor`, `Control.Bind`, `Control.Apply`, `Record.Unsafe`, `Data.Symbol`, `Data.Reflectable`, `Data.Show.Generic` | BSD-3-Clause | Copyright 2018 PureScript | BSD-3-Clause-1 |
| `quickcheck` 8.0.1 | `Test.QuickCheck.Gen` | BSD-3-Clause | Copyright 2018 PureScript | BSD-3-Clause-1 |
| `random` 6.0.0 | `Effect.Random` | BSD-3-Clause | Copyright 2018 PureScript | BSD-3-Clause-1 |
| `record` 4.0.0 | `Record.Builder`, `Record.Unsafe.Union` | BSD-3-Clause | Copyright 2018 PureScript | BSD-3-Clause-1 |
| `refs` 6.0.0 | `Effect.Ref` | BSD-3-Clause | Copyright 2018 PureScript | BSD-3-Clause-1 |
| `st` 6.2.0 | `Control.Monad.ST.Internal`, `Control.Monad.ST.Uncurried` | BSD-3-Clause | Copyright 2018 PureScript | BSD-3-Clause-1 |
| `strings` 6.0.1 | `Data.String.Common`, `Data.String.CodeUnits`, `Data.String.CodePoints`, `Data.String.Unsafe`, `Data.String.Regex` | BSD-3-Clause | Copyright 2018 PureScript | BSD-3-Clause-1 |
| `unfoldable` 6.0.0 | `Data.Unfoldable`, `Data.Unfoldable1` | BSD-3-Clause | Copyright 2018 PureScript | BSD-3-Clause-1 |
| `unsafe-coerce` 6.0.0 | `Unsafe.Coerce` | BSD-3-Clause | Copyright 2018 PureScript | BSD-3-Clause-1 |

`numbers`: the `LICENSE` file is BSD-3-Clause, `bower.json` says MIT, and the
registry records "BSD-3-Clause AND MIT". The licence file is what is
reproduced here.

The runtime's `_js_number_string` (ADR-0005) derives from none of these. It
takes the shortest round-trip digits from Julia's own `string(::Float64)` and
places them by the rules JavaScript uses. Neither the code nor the ADR names
another implementation as its source.

## The PureScript compiler

- **Upstream:** <https://github.com/purescript/purescript> at `v0.15.16`
  (`4c66c05a59a08b698ba5c34b48e8bf7744ecb9f6`), the version in `stack.yaml`.
  Licence read from `LICENSE` at that tag.
- **`_runtime_lazy`** in `src/Language/PureScript/Julia/Make.hs` translates
  the `$runtime_lazy` helper that `runtimeLazy` in
  `src/Language/PureScript/CodeGen/JS.hs` generates: the same three states
  and the same error text.
- The tail-call loop and the inliner follow the compiler's design, as the
  comments in `CodeGen.hs` say, but share no code with it.

Upstream's file goes on to cover the libraries linked into the compiler's
binary releases. None of that is in this repository, so only the compiler's
own notice is reproduced.

```text
Copyright (c) 2013-17 Phil Freeman, (c) 2014-2017 Gary Burgess, and other
contributors
All rights reserved.

Redistribution and use in source and binary forms, with or without modification, are permitted provided that the following conditions are met:

1. Redistributions of source code must retain the above copyright notice, this list of conditions and the following disclaimer.

2. Redistributions in binary form must reproduce the above copyright notice, this list of conditions and the following disclaimer in the documentation and/or other materials provided with the distribution.

3. Neither the name of the copyright holder nor the names of its contributors may be used to endorse or promote products derived from this software without specific prior written permission.

THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS" AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
```

## purescript-backend-wasm

- **Upstream:** <https://github.com/purs-wasm/purescript-backend-wasm>
  (formerly `katsujukou/purescript-backend-wasm`). Read at
  `9c978a2cd48aa862bb3515be5c753f603b3e0c4e`; the commit the text was taken
  from is not recorded.
- `docs/design-decisions/README.md` adapts that project's ADR conventions,
  with several sentences unchanged. `CONTRIBUTING.md` takes its commit-message
  format and list of categories. `.github/workflows/ci.yaml` takes the
  pattern of a gate job that always runs.

```text
MIT License

Copyright (c) 2026 Katsujukou Kineya

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## Appendix: licence texts

Texts that differ only in white space or in placeholder brackets are given
once.

### MIT-1

Copyright lines this text applies to:

- Copyright (c) 2015 PureScript Contrib
- Copyright (c) 2015 Phil Freeman

```text
The MIT License (MIT)


Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

### BSD-3-Clause-1

Copyright lines this text applies to:

- Copyright 2018 PureScript
- Copyright 2016-2022 PureScript

```text
Redistribution and use in source and binary forms, with or without modification,
are permitted provided that the following conditions are met:

1. Redistributions of source code must retain the above copyright notice, this
list of conditions and the following disclaimer.

2. Redistributions in binary form must reproduce the above copyright notice,
this list of conditions and the following disclaimer in the documentation and/or
other materials provided with the distribution.

3. Neither the name of the copyright holder nor the names of its contributors
may be used to endorse or promote products derived from this software without
specific prior written permission.

THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS" AND
ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE IMPLIED
WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE
DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE FOR
ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES
(INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES;
LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON
ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT
(INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE OF THIS
SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
```
