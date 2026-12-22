-- | Edges of the JavaScript reference that ordinary programs can reach.
-- |
-- | Most of what is here is JavaScript's own accident, seen through a library
-- | whose type does not mention it: an object that inherits names, a fold that
-- | uses `null` to mean "stop", a string order that depends on a locale. A
-- | backend may reproduce such an edge or answer differently on purpose. What
-- | it may not do is differ in silence, so each one is a line here, and a
-- | backend that answers differently has a ledger entry that says why. Until
-- | 2026-12-22 these were stated in documents and no test reached them.
-- |
-- | The rest are edges where the reference is right and an implementation is
-- | easily wrong.
module Test.ReferenceEdges where

import Prelude

import Data.Array as Array
import Data.Maybe (Maybe(..))
import Data.Nullable (Nullable, notNull, null, toMaybe)
import Data.Number.Format (exponential, fixed, precision, toStringWith)
import Data.String.Common (joinWith, localeCompare)
import Data.Tuple (Tuple(..))
import Effect (Effect)
import Effect.Console (log)
import Foreign.Object (Object)
import Foreign.Object as Object

t :: String -> String -> Effect Unit
t name v = log ("TEST " <> name <> ": " <> v)

letters :: Object Int
letters = Object.fromFoldable [ Tuple "b" 1, Tuple "a" 2, Tuple "c" 3 ]

-- | Keep the last value, but `null` at one key.
lastOrNullAt :: String -> Nullable Int
lastOrNullAt key = Object.foldMaybe step (notNull 0) letters
  where
  step _ k v = Just (if k == key then null else notNull v)

-- | Julia's reserved words and their underscored twins, as Test.Names has
-- | Python's: a backend's escape must not make one of the other.
begin :: Int -> Int
begin n = n + 1

begin_ :: Int -> Int
begin_ n = n + 20

nothing :: String
nothing = "nothing"

nothing_ :: String
nothing_ = "nothing_"

blocks :: Int -> Int -> Int -> Int
blocks end end_ end__ = end * 100 + end_ * 10 + end__

main :: Effect Unit
main = do
  log "=== Test.ReferenceEdges ==="

  -- `member` and `lookup` are JavaScript's `k in m`, which also finds what
  -- every object inherits from Object.prototype.
  t "object-member-inherited"
    (show (map (\k -> Object.member k Object.empty) [ "toString", "constructor", "plain" ]))
  -- The same lookup inside fromFoldableWith. Counting words, "constructor" is
  -- found at its first occurrence, and one plus a function is not a number.
  t "object-count-inherited"
    ( show
        ( Object.toUnfoldable
            (Object.fromFoldableWith (+) [ Tuple "word" 1, Tuple "constructor" 1, Tuple "word" 1 ])
            :: Array (Tuple String Int)
        )
    )
  -- keys, size and the folds look only at an object's own names
  t "object-own-names-only" (show [ Object.size (Object.empty :: Object Int), Object.size letters ])

  -- foldMaybe's foreign marks "stop" with null, so an accumulator that IS null
  -- stops it, and the null is lost.
  t "foldMaybe-null-accumulator" (show (toMaybe (lastOrNullAt "a")))
  t "foldMaybe-null-accumulator-last" (show (toMaybe (lastOrNullAt "c")))
  t "foldMaybe-no-null" (show (toMaybe (lastOrNullAt "z")))

  -- localeCompare is the host's collation, not the order of code points. These
  -- come out the same in every locale likely to run them.
  t "localeCompare-case" (show [ localeCompare "a" "B", localeCompare "B" "a" ])
  t "localeCompare-accent" (show (localeCompare "\x00E9" "f"))
  t "localeCompare-canonical-equivalents" (show (localeCompare "\x00E9" "e\x0301"))
  t "localeCompare-sort"
    (show (Array.sortBy localeCompare [ "Zebra", "apple", "Mango", "banana" ]))
  t "localeCompare-ascii-lower" (show [ localeCompare "a" "b", localeCompare "b" "a", localeCompare "a" "a" ])

  -- A double just under a power of ten. The logarithm of 1.0e-6 is -6 to the
  -- last bit, but the double is a little less than a millionth, so its first
  -- digit is a 9. A formatter that takes the exponent from the logarithm
  -- prints 1.0000000000000000e-6.
  t "format-under-a-power-of-ten"
    (joinWith " " (map (toStringWith (exponential 16)) [ 1.0e-6, 1.0e-7, -1.0e-6 ]))
  t "format-under-a-power-of-ten-precision"
    (joinWith " " (map (toStringWith (precision 17)) [ 1.0e-6, 1.0e-7, 1.0e23 ]))
  t "format-under-a-power-of-ten-fixed" (toStringWith (fixed 20) 1.0e-6)

  t "reserved-and-underscore" (show [ begin 1, begin_ 1, blocks 1 2 3 ])
  t "reserved-and-underscore-value" (nothing <> " " <> nothing_)
