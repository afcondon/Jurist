module Main where

import Prelude

import Data.Foldable (sum)
import Effect (Effect)
import Effect.Console (log)
import Local.Beside (origin, add)
import Local.Fallback (shout)
import Packaged.Greeting (greet)

main :: Effect Unit
main = do
  log ("TEST beside: " <> origin)
  log ("TEST beside-curried: " <> show five)
  log ("TEST fallback: " <> shout "ffi-jl")
  log ("TEST packaged: " <> greet "program")
  -- `Int` addition at a known type, and through a dictionary. run.py replaces
  -- the built-in `intAdd` and looks at which of the two noticed.
  log ("TEST add-known: " <> show (five + five))
  log ("TEST add-dictionary: " <> show (sum [ five, five ]))
  where
  -- From a foreign, so that no compiler can work the sums out beforehand.
  five = add 2 3
