# Third-party notices

Jurist's own code is under the MIT licence in [`LICENSE`](./LICENSE). This
file covers what is in the repository and derives from someone else's work.

Every licence below was read from its source on 2026-12-22, and each entry
says where. "Registry tarball" means
`https://packages.registry.purescript.org/<package>/<version>.tar.gz`.
Copyright lines are given as upstream writes them.

| Here | Derives from | Licence |
|---|---|---|
| `backend-jl/.../Codegen/Julia/Builder.purs`, part of `backend-jl/src/Main.purs` | purescript-backend-optimizer | MIT |
| `src/Language/PureScript/Julia/Foreigns.hs` | the JavaScript foreign modules of 25 PureScript core libraries | BSD-3-Clause, MIT |
| `_runtime_lazy` in `src/Language/PureScript/Julia/Make.hs` | the PureScript compiler | BSD-3-Clause |
| `docs/design-decisions/README.md`, `CONTRIBUTING.md`, `.github/workflows/ci.yaml` (parts) | purescript-backend-wasm | MIT |
| four `vendor/katex/` directories under `examples/` | KaTeX 0.16.11 | MIT; fonts SIL OFL 1.1 |
| two compiled JavaScript bundles under `examples/` | the PureScript libraries compiled into them | see the table |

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

## KaTeX 0.16.11

Identical copies of `katex.min.js`, `katex.min.css` and the `woff2` fonts are
in:

- `examples/dimensioned/dimensions-viz/vendor/katex`
- `examples/numexpr-edsl/diff-viz/vendor/katex`
- `examples/numexpr-edsl/roots-viz/vendor/katex`
- `examples/petri-catlab/petri-viz/vendor/katex`

All of it is byte-identical to `dist/` in the npm package `katex@0.16.11`.

- **Code and stylesheet:** MIT. Read from `LICENSE` at tag `v0.16.11`
  (`fbbea3573439d51e6568356f5886053b111b1f88`) of
  <https://github.com/KaTeX/KaTeX>. A copy is beside each vendored copy.
- **Fonts:** SIL Open Font License 1.1. KaTeX's repository does not say this
  in its `LICENSE` or README; it is stated in the metadata of the font files
  themselves, and was read there. The notice and the licence text (from
  <https://openfontlicense.org/documents/OFL.txt>) are in `fonts/OFL.txt`
  beside each copy.

```text
The MIT License (MIT)

Copyright (c) 2013-2020 Khan Academy and other contributors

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

## Compiled JavaScript bundles

Two bundles are committed so that their pages open without a build:

- **pendulum:** `examples/numexpr-edsl/viz/public/bundle.js`. It was built in
  commit `0c2b61f` with package set 77.5.0, and no lock file was kept, so the
  versions are the ones in that set.
- **atlas:** `examples/stability-atlas/web/public/index.js`. Versions are from
  `spago.lock` at commit `656b72e`, which last rebuilt it.

The packages were found from the module names the bundler leaves in the file,
and each licence was read from the registry tarball. The Apache-licensed
packages have no `NOTICE` file at these versions. No package is under the GPL
or another copyleft licence.

| Package | In | Licence | Copyright | Text |
|---|---|---|---|---|
| `aff` 7.1.0 | atlas | Apache-2.0 | none stated in the licence file | Apache-2.0-1 |
| `aff` 8.0.0 | pendulum | Apache-2.0 | none stated in the licence file | Apache-2.0-1 |
| `arrays` 7.3.0 | pendulum, atlas | BSD-3-Clause | Copyright 2018 PureScript | BSD-3-Clause-1 |
| `bifunctors` 6.0.0 | atlas | BSD-3-Clause | Copyright 2018 PureScript | BSD-3-Clause-1 |
| `bifunctors` 6.1.0 | pendulum | BSD-3-Clause | Copyright 2018 PureScript | BSD-3-Clause-1 |
| `canvas` 6.0.0 | atlas | MIT | Copyright (c) 2014-18 Phil Freeman and other contributors | MIT-1 |
| `catenable-lists` 7.0.0 | pendulum, atlas | BSD-3-Clause | Copyright 2018 PureScript | BSD-3-Clause-1 |
| `console` 6.1.0 | pendulum, atlas | BSD-3-Clause | Copyright 2018 PureScript | BSD-3-Clause-1 |
| `control` 6.0.0 | pendulum, atlas | BSD-3-Clause | Copyright 2018 PureScript | BSD-3-Clause-1 |
| `dom-indexed` 12.0.0 | atlas | Apache-2.0 | none stated in the licence file | Apache-2.0-1 |
| `effect` 4.0.0 | pendulum, atlas | BSD-3-Clause | Copyright 2018 PureScript | BSD-3-Clause-1 |
| `either` 6.1.0 | pendulum, atlas | BSD-3-Clause | Copyright 2018 PureScript | BSD-3-Clause-1 |
| `exceptions` 6.1.0 | pendulum, atlas | BSD-3-Clause | Copyright 2018 PureScript | BSD-3-Clause-1 |
| `exists` 6.0.0 | pendulum, atlas | BSD-3-Clause | Copyright 2018 PureScript | BSD-3-Clause-1 |
| `foldable-traversable` 6.0.0 | pendulum, atlas | BSD-3-Clause | Copyright 2018 PureScript | BSD-3-Clause-1 |
| `foreign` 7.0.0 | pendulum, atlas | BSD-3-Clause | Copyright 2018 PureScript | BSD-3-Clause-1 |
| `foreign-object` 4.1.0 | pendulum, atlas | BSD-3-Clause | Copyright 2018 PureScript | BSD-3-Clause-1 |
| `fork` 6.0.0 | pendulum, atlas | Apache-2.0 | none stated in the licence file | Apache-2.0-1 |
| `free` 7.1.0 | pendulum, atlas | BSD-3-Clause | Copyright 2018 PureScript | BSD-3-Clause-1 |
| `freeap` 7.0.0 | pendulum, atlas | **MIT by metadata only; upstream has no licence file (see TODO below)** | none stated upstream | none |
| `functions` 6.0.0 | pendulum, atlas | BSD-3-Clause | Copyright 2018 PureScript | BSD-3-Clause-1 |
| `halogen` 7.0.0 | pendulum, atlas | Apache-2.0 | none stated in the licence file | Apache-2.0-1 |
| `halogen-subscriptions` 2.0.0 | pendulum, atlas | Apache-2.0 | none stated in the licence file | Apache-2.0-1 |
| `halogen-vdom` 8.0.0 | pendulum, atlas | Apache-2.0 | none stated in the licence file | Apache-2.0-1 |
| `hylograph-selection` 0.5.1 | pendulum | MIT, with ISC for the zoom/pan code adapted from d3-zoom | Copyright (c) 2024 Andrew Condon; Copyright 2010-2021 Mike Bostock | ISC text below |
| `hylograph-transitions` 0.1.0 | pendulum | MIT (registry manifest; the 0.1.0 tag has no licence file, the repository's current `LICENSE` is MIT) | Copyright (c) 2026 Andrew Condon | same owner as this repository |
| `identity` 6.0.0 | atlas | BSD-3-Clause | Copyright 2018 PureScript | BSD-3-Clause-1 |
| `integers` 6.0.0 | pendulum, atlas | BSD-3-Clause | Copyright 2018 PureScript | BSD-3-Clause-1 |
| `js-timers` 6.1.0 | atlas | MIT | Copyright (c) 2016 PureScript | MIT-1 |
| `lists` 7.0.0 | pendulum, atlas | BSD-3-Clause | Copyright 2018 PureScript | BSD-3-Clause-1 |
| `maybe` 6.0.0 | pendulum, atlas | BSD-3-Clause | Copyright 2018 PureScript | BSD-3-Clause-1 |
| `newtype` 5.0.0 | pendulum, atlas | BSD-3-Clause | Copyright 2018 PureScript | BSD-3-Clause-1 |
| `nonempty` 7.0.0 | pendulum, atlas | BSD-3-Clause | Copyright 2018 PureScript | BSD-3-Clause-1 |
| `nullable` 6.0.0 | pendulum, atlas | MIT | Copyright (c) 2015 Phil Freeman | MIT-1 |
| `numbers` 9.0.1 | pendulum, atlas | BSD-3-Clause | Copyright 2016-2022 PureScript | BSD-3-Clause-1 |
| `ordered-collections` 3.2.0 | pendulum, atlas | BSD-3-Clause | Copyright 2018 PureScript | BSD-3-Clause-1 |
| `parallel` 7.0.0 | pendulum, atlas | BSD-3-Clause | Copyright 2018 PureScript | BSD-3-Clause-1 |
| `partial` 4.0.0 | pendulum, atlas | BSD-3-Clause | Copyright 2018 PureScript | BSD-3-Clause-1 |
| `prelude` 6.0.1 | atlas | BSD-3-Clause | Copyright 2018 PureScript | BSD-3-Clause-1 |
| `prelude` 6.0.2 | pendulum | BSD-3-Clause | Copyright 2018 PureScript | BSD-3-Clause-1 |
| `random` 6.0.0 | atlas | BSD-3-Clause | Copyright 2018 PureScript | BSD-3-Clause-1 |
| `refs` 6.0.0 | pendulum, atlas | BSD-3-Clause | Copyright 2018 PureScript | BSD-3-Clause-1 |
| `safe-coerce` 2.0.0 | pendulum, atlas | BSD-3-Clause | Copyright 2018-2019 PureScript | BSD-3-Clause-1 |
| `st` 6.2.0 | pendulum | BSD-3-Clause | Copyright 2018 PureScript | BSD-3-Clause-1 |
| `strings` 6.0.1 | atlas | BSD-3-Clause | Copyright 2018 PureScript | BSD-3-Clause-1 |
| `tailrec` 6.1.0 | pendulum, atlas | BSD-3-Clause | Copyright 2018 PureScript | BSD-3-Clause-1 |
| `transformers` 6.1.0 | pendulum, atlas | BSD-3-Clause | Copyright 2018 PureScript | BSD-3-Clause-1 |
| `tuples` 7.0.0 | pendulum, atlas | BSD-3-Clause | Copyright 2018 PureScript | BSD-3-Clause-1 |
| `unfoldable` 6.0.0 | atlas | BSD-3-Clause | Copyright 2018 PureScript | BSD-3-Clause-1 |
| `unsafe-coerce` 6.0.0 | pendulum, atlas | BSD-3-Clause | Copyright 2018 PureScript | BSD-3-Clause-1 |
| `unsafe-reference` 5.0.0 | pendulum, atlas | MIT | Copyright (c) 2015 PureScript | MIT-1 |
| `web-dom` 6.0.0 | pendulum, atlas | MIT | Copyright (c) 2018 PureScript | MIT-2 |
| `web-events` 4.0.0 | pendulum, atlas | MIT | Copyright (c) 2018 PureScript | MIT-2 |
| `web-html` 4.1.0 | atlas | MIT | Copyright (c) 2018 PureScript | MIT-2 |
| `web-html` 4.1.1 | pendulum | MIT | Copyright (c) 2018 PureScript | MIT-2 |
| `web-socket` 4.0.0 | atlas | MIT | Copyright (c) 2017 | MIT-2 |
| `web-uievents` 5.0.0 | pendulum, atlas | MIT | Copyright (c) 2018 PureScript | MIT-2 |

**TODO, `freeap`:** <https://github.com/ethul/purescript-freeap> has no
licence file at `v7.0.0` or on `master`. `bower.json` and the registry
manifest say MIT, and nothing states a copyright line, so there is no notice
to reproduce. Halogen depends on it. Ask upstream to add one.

ISC notice for the part of `hylograph-selection` adapted from d3-zoom, as its
`LICENSE` gives it:

```text
ISC License

Copyright 2010-2021 Mike Bostock

Permission to use, copy, modify, and/or distribute this software for any purpose
with or without fee is hereby granted, provided that the above copyright notice
and this permission notice appear in all copies.

THE SOFTWARE IS PROVIDED "AS IS" AND THE AUTHOR DISCLAIMS ALL WARRANTIES WITH
REGARD TO THIS SOFTWARE INCLUDING ALL IMPLIED WARRANTIES OF MERCHANTABILITY AND
FITNESS. IN NO EVENT SHALL THE AUTHOR BE LIABLE FOR ANY SPECIAL, DIRECT,
INDIRECT, OR CONSEQUENTIAL DAMAGES OR ANY DAMAGES WHATSOEVER RESULTING FROM LOSS
OF USE, DATA OR PROFITS, WHETHER IN AN ACTION OF CONTRACT, NEGLIGENCE OR OTHER
TORTIOUS ACTION, ARISING OUT OF OR IN CONNECTION WITH THE USE OR PERFORMANCE OF
THIS SOFTWARE.
```

Two packages carry a second file for code they took from elsewhere:

### free 7.1.0, `LICENSE_THIRDPARTY`

```text
This library makes use of code taken from, or inpired by the following
libraries. Their LICENSE files follow.

	free, from http://hackage.haskell.org/package/free/

'free' LICENSE file:

	Copyright 2008-2013 Edward Kmett

	All rights reserved.

	Redistribution and use in source and binary forms, with or without
	modification, are permitted provided that the following conditions
	are met:

	1. Redistributions of source code must retain the above copyright
	   notice, this list of conditions and the following disclaimer.

	2. Redistributions in binary form must reproduce the above copyright
	   notice, this list of conditions and the following disclaimer in the
	   documentation and/or other materials provided with the distribution.

	3. Neither the name of the author nor the names of his contributors
	   may be used to endorse or promote products derived from this software
	   without specific prior written permission.

	THIS SOFTWARE IS PROVIDED BY THE AUTHORS ``AS IS'' AND ANY EXPRESS OR
	IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE IMPLIED
	WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE
	DISCLAIMED.  IN NO EVENT SHALL THE AUTHORS OR CONTRIBUTORS BE LIABLE FOR
	ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL
	DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS
	OR SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION)
	HOWEVER CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT,
	STRICT LIABILITY, OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN
	ANY WAY OUT OF THE USE OF THIS SOFTWARE, EVEN IF ADVISED OF THE
	POSSIBILITY OF SUCH DAMAGE.
```

### lists 7.0.0, `LICENSE-GHC.md`

```text
The Glasgow Haskell Compiler License

Copyright 2002, The University Court of the University of Glasgow.
All rights reserved.

Redistribution and use in source and binary forms, with or without
modification, are permitted provided that the following conditions are met:

- Redistributions of source code must retain the above copyright notice,
this list of conditions and the following disclaimer.

- Redistributions in binary form must reproduce the above copyright notice,
this list of conditions and the following disclaimer in the documentation
and/or other materials provided with the distribution.

- Neither name of the University nor the names of its contributors may be
used to endorse or promote products derived from this software without
specific prior written permission.

THIS SOFTWARE IS PROVIDED BY THE UNIVERSITY COURT OF THE UNIVERSITY OF
GLASGOW AND THE CONTRIBUTORS "AS IS" AND ANY EXPRESS OR IMPLIED WARRANTIES,
INCLUDING, BUT NOT LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY AND
FITNESS FOR A PARTICULAR PURPOSE ARE DISCLAIMED. IN NO EVENT SHALL THE
UNIVERSITY COURT OF THE UNIVERSITY OF GLASGOW OR THE CONTRIBUTORS BE LIABLE
FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL
DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR
SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER
CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT
LIABILITY, OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY
OUT OF THE USE OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH
DAMAGE.
```

## Appendix: licence texts

Texts that differ only in white space or in placeholder brackets are given
once.

### MIT-1

Copyright lines this text applies to:

- Copyright (c) 2015 PureScript Contrib
- Copyright (c) 2015 Phil Freeman
- Copyright (c) 2014-18 Phil Freeman and other contributors
- Copyright (c) 2016 PureScript
- Copyright (c) 2015 PureScript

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
- Copyright 2018-2019 PureScript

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

### Apache-2.0-1

```text
Apache License
                           Version 2.0, January 2004
                        http://www.apache.org/licenses/

   TERMS AND CONDITIONS FOR USE, REPRODUCTION, AND DISTRIBUTION

   1. Definitions.

      "License" shall mean the terms and conditions for use, reproduction,
      and distribution as defined by Sections 1 through 9 of this document.

      "Licensor" shall mean the copyright owner or entity authorized by
      the copyright owner that is granting the License.

      "Legal Entity" shall mean the union of the acting entity and all
      other entities that control, are controlled by, or are under common
      control with that entity. For the purposes of this definition,
      "control" means (i) the power, direct or indirect, to cause the
      direction or management of such entity, whether by contract or
      otherwise, or (ii) ownership of fifty percent (50%) or more of the
      outstanding shares, or (iii) beneficial ownership of such entity.

      "You" (or "Your") shall mean an individual or Legal Entity
      exercising permissions granted by this License.

      "Source" form shall mean the preferred form for making modifications,
      including but not limited to software source code, documentation
      source, and configuration files.

      "Object" form shall mean any form resulting from mechanical
      transformation or translation of a Source form, including but
      not limited to compiled object code, generated documentation,
      and conversions to other media types.

      "Work" shall mean the work of authorship, whether in Source or
      Object form, made available under the License, as indicated by a
      copyright notice that is included in or attached to the work
      (an example is provided in the Appendix below).

      "Derivative Works" shall mean any work, whether in Source or Object
      form, that is based on (or derived from) the Work and for which the
      editorial revisions, annotations, elaborations, or other modifications
      represent, as a whole, an original work of authorship. For the purposes
      of this License, Derivative Works shall not include works that remain
      separable from, or merely link (or bind by name) to the interfaces of,
      the Work and Derivative Works thereof.

      "Contribution" shall mean any work of authorship, including
      the original version of the Work and any modifications or additions
      to that Work or Derivative Works thereof, that is intentionally
      submitted to Licensor for inclusion in the Work by the copyright owner
      or by an individual or Legal Entity authorized to submit on behalf of
      the copyright owner. For the purposes of this definition, "submitted"
      means any form of electronic, verbal, or written communication sent
      to the Licensor or its representatives, including but not limited to
      communication on electronic mailing lists, source code control systems,
      and issue tracking systems that are managed by, or on behalf of, the
      Licensor for the purpose of discussing and improving the Work, but
      excluding communication that is conspicuously marked or otherwise
      designated in writing by the copyright owner as "Not a Contribution."

      "Contributor" shall mean Licensor and any individual or Legal Entity
      on behalf of whom a Contribution has been received by Licensor and
      subsequently incorporated within the Work.

   2. Grant of Copyright License. Subject to the terms and conditions of
      this License, each Contributor hereby grants to You a perpetual,
      worldwide, non-exclusive, no-charge, royalty-free, irrevocable
      copyright license to reproduce, prepare Derivative Works of,
      publicly display, publicly perform, sublicense, and distribute the
      Work and such Derivative Works in Source or Object form.

   3. Grant of Patent License. Subject to the terms and conditions of
      this License, each Contributor hereby grants to You a perpetual,
      worldwide, non-exclusive, no-charge, royalty-free, irrevocable
      (except as stated in this section) patent license to make, have made,
      use, offer to sell, sell, import, and otherwise transfer the Work,
      where such license applies only to those patent claims licensable
      by such Contributor that are necessarily infringed by their
      Contribution(s) alone or by combination of their Contribution(s)
      with the Work to which such Contribution(s) was submitted. If You
      institute patent litigation against any entity (including a
      cross-claim or counterclaim in a lawsuit) alleging that the Work
      or a Contribution incorporated within the Work constitutes direct
      or contributory patent infringement, then any patent licenses
      granted to You under this License for that Work shall terminate
      as of the date such litigation is filed.

   4. Redistribution. You may reproduce and distribute copies of the
      Work or Derivative Works thereof in any medium, with or without
      modifications, and in Source or Object form, provided that You
      meet the following conditions:

      (a) You must give any other recipients of the Work or
          Derivative Works a copy of this License; and

      (b) You must cause any modified files to carry prominent notices
          stating that You changed the files; and

      (c) You must retain, in the Source form of any Derivative Works
          that You distribute, all copyright, patent, trademark, and
          attribution notices from the Source form of the Work,
          excluding those notices that do not pertain to any part of
          the Derivative Works; and

      (d) If the Work includes a "NOTICE" text file as part of its
          distribution, then any Derivative Works that You distribute must
          include a readable copy of the attribution notices contained
          within such NOTICE file, excluding those notices that do not
          pertain to any part of the Derivative Works, in at least one
          of the following places: within a NOTICE text file distributed
          as part of the Derivative Works; within the Source form or
          documentation, if provided along with the Derivative Works; or,
          within a display generated by the Derivative Works, if and
          wherever such third-party notices normally appear. The contents
          of the NOTICE file are for informational purposes only and
          do not modify the License. You may add Your own attribution
          notices within Derivative Works that You distribute, alongside
          or as an addendum to the NOTICE text from the Work, provided
          that such additional attribution notices cannot be construed
          as modifying the License.

      You may add Your own copyright statement to Your modifications and
      may provide additional or different license terms and conditions
      for use, reproduction, or distribution of Your modifications, or
      for any such Derivative Works as a whole, provided Your use,
      reproduction, and distribution of the Work otherwise complies with
      the conditions stated in this License.

   5. Submission of Contributions. Unless You explicitly state otherwise,
      any Contribution intentionally submitted for inclusion in the Work
      by You to the Licensor shall be under the terms and conditions of
      this License, without any additional terms or conditions.
      Notwithstanding the above, nothing herein shall supersede or modify
      the terms of any separate license agreement you may have executed
      with Licensor regarding such Contributions.

   6. Trademarks. This License does not grant permission to use the trade
      names, trademarks, service marks, or product names of the Licensor,
      except as required for reasonable and customary use in describing the
      origin of the Work and reproducing the content of the NOTICE file.

   7. Disclaimer of Warranty. Unless required by applicable law or
      agreed to in writing, Licensor provides the Work (and each
      Contributor provides its Contributions) on an "AS IS" BASIS,
      WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or
      implied, including, without limitation, any warranties or conditions
      of TITLE, NON-INFRINGEMENT, MERCHANTABILITY, or FITNESS FOR A
      PARTICULAR PURPOSE. You are solely responsible for determining the
      appropriateness of using or redistributing the Work and assume any
      risks associated with Your exercise of permissions under this License.

   8. Limitation of Liability. In no event and under no legal theory,
      whether in tort (including negligence), contract, or otherwise,
      unless required by applicable law (such as deliberate and grossly
      negligent acts) or agreed to in writing, shall any Contributor be
      liable to You for damages, including any direct, indirect, special,
      incidental, or consequential damages of any character arising as a
      result of this License or out of the use or inability to use the
      Work (including but not limited to damages for loss of goodwill,
      work stoppage, computer failure or malfunction, or any and all
      other commercial damages or losses), even if such Contributor
      has been advised of the possibility of such damages.

   9. Accepting Warranty or Additional Liability. While redistributing
      the Work or Derivative Works thereof, You may choose to offer,
      and charge a fee for, acceptance of support, warranty, indemnity,
      or other liability obligations and/or rights consistent with this
      License. However, in accepting such obligations, You may act only
      on Your own behalf and on Your sole responsibility, not on behalf
      of any other Contributor, and only if You agree to indemnify,
      defend, and hold each Contributor harmless for any liability
      incurred by, or claims asserted against, such Contributor by reason
      of your accepting any such warranty or additional liability.

   END OF TERMS AND CONDITIONS

   APPENDIX: How to apply the Apache License to your work.

      To apply the Apache License to your work, attach the following
      boilerplate notice, with the fields enclosed by brackets "{}"
      replaced with your own identifying information. (Don't include
      the brackets!)  The text should be enclosed in the appropriate
      comment syntax for the file format. We also recommend that a
      file or class name and description of purpose be included on the
      same "printed page" as the copyright notice for easier
      identification within third-party archives.

   Copyright {yyyy} {name of copyright owner}

   Licensed under the Apache License, Version 2.0 (the "License");
   you may not use this file except in compliance with the License.
   You may obtain a copy of the License at

       http://www.apache.org/licenses/LICENSE-2.0

   Unless required by applicable law or agreed to in writing, software
   distributed under the License is distributed on an "AS IS" BASIS,
   WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
   See the License for the specific language governing permissions and
   limitations under the License.
```

### MIT-2

Copyright lines this text applies to:

- Copyright (c) 2018 PureScript
- Copyright (c) 2017

```text
MIT License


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
