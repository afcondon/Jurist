-- | `Data.Number.Format` and `Data.Lazy` — two more standard-library modules
-- | that no corpus had ever compiled.
-- |
-- | Added 2026-07-30 while closing Gnomon's foreign gaps. `Data.Number.Format`
-- | is the interesting one: it is JavaScript's `Number.prototype.toFixed` /
-- | `toExponential` / `toPrecision`, so every non-JS backend has to reproduce
-- | V8's formatting rules rather than reach for its own. The systematic trap
-- | is exponent rendering — JS writes `e+2` where most standard libraries
-- | write `e+02`.
module Test.Formatting where

import Prelude

import Data.Lazy (defer, force)
import Data.Number (infinity, nan)
import Data.Number.Format (exponential, fixed, precision, toString, toStringWith)
import Data.String.Common (joinWith)
import Effect (Effect)
import Effect.Console (log)
import Effect.Ref as Ref
import Effect.Unsafe (unsafePerformEffect)

t :: String -> String -> Effect Unit
t name v = log ("TEST " <> name <> ": " <> v)

joined :: (Number -> String) -> Array Number -> String
joined f = joinWith " " <<< map f

specials :: Array Number
specials = [ nan, infinity, -infinity, 0.0, 0.0 * (-1.0) ]

main :: Effect Unit
main = do
  -- toString: the general JS number rendering
  t "toString-int" (toString 42.0)
  t "toString-frac" (toString 3.14159)
  t "toString-neg" (toString (-0.5))
  t "toString-big" (toString 1.0e21)
  t "toString-small" (toString 1.0e-7)

  -- fixed: digits after the point
  t "fixed-0" (toStringWith (fixed 0) 3.7)
  t "fixed-2" (toStringWith (fixed 2) 3.14159)
  t "fixed-2-pad" (toStringWith (fixed 2) 1.5)
  t "fixed-4-neg" (toStringWith (fixed 4) (-2.5))
  t "fixed-0-int" (toStringWith (fixed 0) 100.0)

  -- exponential: the exponent format is where runtimes disagree
  t "exponential-2" (toStringWith (exponential 2) 150.0)
  t "exponential-0" (toStringWith (exponential 0) 150.0)
  t "exponential-3-small" (toStringWith (exponential 3) 0.000123)
  t "exponential-1-neg" (toStringWith (exponential 1) (-4200.0))
  t "exponential-2-large" (toStringWith (exponential 2) 1.23456e15)

  -- precision: significant digits, and the fixed/exponential switch
  t "precision-3" (toStringWith (precision 3) 3.14159)
  t "precision-1" (toStringWith (precision 1) 123.456)
  t "precision-5" (toStringWith (precision 5) 0.0001234)
  t "precision-2-large" (toStringWith (precision 2) 123456.0)
  t "precision-4-tiny" (toStringWith (precision 4) 1.0e-8)

  -- Rounding, added 2026-12-22. JavaScript rounds the EXACT value of the
  -- double, and an exact tie away from zero; C's printf, and what is built on
  -- it, sends a tie to the even digit. Only a tie tells them apart, and the
  -- values above have none. 1.005 and 1.45 look like ties and are not: the
  -- doubles lie just below, so rounding the shortest decimal string is wrong
  -- as well.
  t "fixed-0-ties" (joined (toStringWith (fixed 0)) [ 0.5, 1.5, 2.5, 3.5, -0.5, -2.5 ])
  t "fixed-1-ties" (joined (toStringWith (fixed 1)) [ 0.25, 0.75, 2.25, -0.25 ])
  t "fixed-2-ties" (joined (toStringWith (fixed 2)) [ 0.125, 0.375, 0.625, 2.125, -0.125 ])
  t "fixed-near-ties" (joined (toStringWith (fixed 2)) [ 1.005, 1.015, 1.025, 8.345, 0.615 ])
  t "fixed-1-near-ties" (joined (toStringWith (fixed 1)) [ 1.45, 0.05, 0.15, 0.35 ])
  t "fixed-tie-carries" (joined (toStringWith (fixed 0)) [ 9.5, 99.5, 0.49999999999999994 ])
  t "exponential-0-ties" (joined (toStringWith (exponential 0)) [ 1.5, 2.5, 0.25, 25.0, 9.5, -2.5 ])
  t "exponential-1-ties" (joined (toStringWith (exponential 1)) [ 1.25, 1.75, 125.0, 0.03125 ])
  t "precision-1-ties" (joined (toStringWith (precision 1)) [ 0.5, 2.5, 25.0, 0.25, 9.5, -2.5 ])
  t "precision-2-ties" (joined (toStringWith (precision 2)) [ 1.25, 12.5, 125.0, 0.125, 0.625 ])
  t "precision-near-ties" (joined (toStringWith (precision 3)) [ 1.005, 1.015, 8.345 ])

  -- precision picks fixed or exponential from the exponent AFTER rounding
  t "precision-switch-after-rounding"
    (joined (toStringWith (precision 3)) [ 999.4, 999.95, 99.95, 0.00000099996, 0.0000009994 ])

  -- The edges of the domain: no digits to round, and the sign of a zero
  t "fixed-specials" (joined (toStringWith (fixed 2)) specials)
  t "exponential-specials" (joined (toStringWith (exponential 2)) specials)
  t "precision-specials" (joined (toStringWith (precision 3)) specials)
  t "fixed-to-negative-zero" (joined (toStringWith (fixed 1)) [ -0.04, 0.04 ])
  t "fixed-large" (joined (toStringWith (fixed 2)) [ 1.0e20, 1.0e21, -1.5e300 ])
  t "fixed-20-exact" (joined (toStringWith (fixed 20)) [ 0.1, 5.0e-324 ])
  t "precision-21-exact" (joined (toStringWith (precision 21)) [ 0.1, 123.456 ])

  -- Data.Lazy: the value is computed at most once, and only on force
  counter <- Ref.new 0
  let lazyVal = defer \_ -> 21 * 2
  t "lazy-not-forced" (show 0)
  t "lazy-force" (show (force lazyVal))
  t "lazy-force-again" (show (force lazyVal))
  t "lazy-map" (show (force (map (_ + 1) lazyVal)))

  -- Memoisation is observable through a Ref: a thunk with an effect in it must
  -- run ONCE however many times it is forced. The earlier version of this
  -- block read a counter that nothing ever wrote, so it passed whether or not
  -- Data.Lazy memoised anything -- it asserted the initial value of a Ref.
  -- Here the thunk actually increments, and the count is the assertion: three
  -- forces, one evaluation. A Data.Lazy that re-evaluates reads 3 and fails.
  let
    counted = defer \_ -> unsafePerformEffect do
      Ref.modify_ (_ + 1) counter
      pure 7
  t "lazy-memo-1" (show (force counted))
  t "lazy-memo-2" (show (force counted + force counted))
  n <- Ref.read counter
  t "lazy-memo-evaluated-once" (show n)
