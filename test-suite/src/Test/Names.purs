-- | Names that a backend must keep apart.
-- |
-- | A target language has reserved words that PureScript does not, and a
-- | backend escapes them. The escape has to be injective: if `is` is written
-- | `is_`, then a user's own `is_` must become something else, or one of the
-- | two silently becomes the other. Pythia did exactly that until 2026-11-29.
-- |
-- | The words here are Python's, since that is where it was found, but the
-- | module means the same on every backend: each pair is two different
-- | functions, and calling them must give two different answers.
module Test.Names where

import Prelude

import Effect (Effect)
import Effect.Console (log)

t :: String -> String -> Effect Unit
t name v = log ("TEST " <> name <> ": " <> v)

is :: Int -> Int
is n = if n <= 0 then 0 else 1 + is (n - 1)

is_ :: Int -> Int
is_ n = if n <= 0 then 100 else 2 + is_ (n - 1)

is__ :: Int -> Int
is__ n = n * 1000

pass :: Int -> Int
pass n = n + 1

pass_ :: Int -> Int
pass_ n = n + 20

from :: String
from = "from"

from_ :: String
from_ = "from_"

-- | Two parameters, and two lambda parameters, that differ by an underscore.
locals :: Int -> Int -> Int
locals in_ in__ = (\as as_ -> as * 10 + as_) in_ in__

-- | A record whose fields are a keyword and its underscored twin. Fields are
-- | not identifiers on most backends, but they are worth pinning.
fields :: { not :: Int, not_ :: Int }
fields = { not: 1, not_: 2 }

main :: Effect Unit
main = do
  log "=== Test.Names ==="
  t "keyword-and-underscore" (show [ is 3, is_ 3, is__ 3 ])
  t "keyword-and-underscore-pass" (show [ pass 1, pass_ 1 ])
  t "keyword-and-underscore-value" (from <> " " <> from_)
  t "keyword-locals" (show (locals 1 2))
  t "keyword-fields" (show (fields.not * 10 + fields.not_))
