-- | `Foreign.Object`: a JavaScript object seen from PureScript.
-- |
-- | Added 2026-11-19, with the shims that let Glassbox's codec run on a
-- | backend other than JavaScript. What makes it worth a module of its own
-- | is ORDER. A JS object enumerates its keys in a defined order, and
-- | `keys`, `values`, `toUnfoldable`, `fold` and the key order of
-- | `JSON.stringify` all show it: keys that are array indices ("0", "7",
-- | "42") first, ascending numerically, then every other key in the order
-- | it was first inserted. Assigning to an existing key keeps its place;
-- | deleting and re-inserting moves it to the end. A backend that models
-- | an object as an unordered map gets every lookup right and every listing
-- | wrong, and nothing but a listing shows it.
module Test.ForeignObjects where

import Prelude

import Control.Monad.ST as ST
import Data.Array as Array
import Data.Foldable (foldl)
import Data.Maybe (Maybe(..))
import Data.Tuple (Tuple(..))
import Effect (Effect)
import Effect.Console (log)
import Foreign.Object (Object)
import Foreign.Object as Object
import Foreign.Object.ST as STObject
import Foreign.Object.ST.Unsafe as STObject.Unsafe
import Foreign.Object.Unsafe as Object.Unsafe

t :: String -> String -> Effect Unit
t label value = log ("TEST " <> label <> ": " <> value)

-- Deliberately not alphabetical, so sorted order and insertion order differ.
zebra :: Object Int
zebra = Object.empty
  # Object.insert "zebra" 1
  # Object.insert "apple" 2
  # Object.insert "mango" 3

listing :: Object Int -> String
listing o = show (Object.toUnfoldable o :: Array (Tuple String Int))

main :: Effect Unit
main = do
  t "obj-empty-size" (show (Object.size (Object.empty :: Object Int)))
  t "obj-empty-isEmpty" (show (Object.isEmpty (Object.empty :: Object Int)))
  t "obj-singleton" (listing (Object.singleton "k" 7))
  t "obj-size" (show (Object.size zebra))
  t "obj-lookup-present" (show (Object.lookup "apple" zebra))
  t "obj-lookup-absent" (show (Object.lookup "pear" zebra))
  t "obj-member" (show [ Object.member "zebra" zebra, Object.member "pear" zebra ])

  -- order: first insertion, not sorted
  t "obj-keys-insertion-order" (show (Object.keys zebra))
  t "obj-values-insertion-order" (show (Object.values zebra))
  t "obj-toUnfoldable-order" (listing zebra)
  t "obj-toAscUnfoldable-sorted" (show (Object.toAscUnfoldable zebra :: Array (Tuple String Int)))

  -- overwriting keeps the key's place; delete and re-insert moves it last
  t "obj-overwrite-keeps-place" (listing (Object.insert "zebra" 9 zebra))
  t "obj-delete" (listing (Object.delete "apple" zebra))
  t "obj-delete-absent" (listing (Object.delete "pear" zebra))
  t "obj-delete-reinsert-moves-last"
    (listing (Object.insert "zebra" 9 (Object.delete "zebra" zebra)))

  -- array-index keys come first, in NUMERIC order, whatever the insertion order
  let
    mixed = Object.empty
      # Object.insert "b" 1
      # Object.insert "10" 2
      # Object.insert "a" 3
      # Object.insert "9" 4
      # Object.insert "0" 5
  t "obj-index-keys-first-numeric" (show (Object.keys mixed))
  -- "01" and "-1" and "1.5" are not array indices: they keep insertion order
  let
    nearly = Object.empty
      # Object.insert "x" 1
      # Object.insert "01" 2
      # Object.insert "-1" 3
      # Object.insert "1.5" 4
      # Object.insert "2" 5
  t "obj-non-canonical-numbers-not-indices" (show (Object.keys nearly))
  -- the largest array index is 2^32 - 2; 2^32 - 1 is an ordinary key
  let
    edge = Object.empty
      # Object.insert "4294967295" 1
      # Object.insert "k" 2
      # Object.insert "4294967294" 3
  t "obj-index-upper-bound" (show (Object.keys edge))

  -- every traversal goes in that same order
  t "obj-fold-order" (Object.fold (\acc k v -> acc <> k <> "=" <> show v <> ";") "" zebra)
  t "obj-foldMap-order" (Object.foldMap (\k v -> [ k <> show v ]) zebra # show)
  t "obj-foldl-values" (show (foldl (\acc v -> acc * 10 + v) 0 zebra))
  t "obj-map" (listing (map (_ * 100) zebra))
  t "obj-mapWithKey" (show (Object.toUnfoldable (Object.mapWithKey (\k v -> k <> show v) zebra) :: Array (Tuple String String)))
  t "obj-all" (show [ Object.all (\_ v -> v > 0) zebra, Object.all (\_ v -> v > 1) zebra ])
  t "obj-filter" (listing (Object.filter (_ > 1) zebra))
  t "obj-filterKeys" (listing (Object.filterKeys (_ /= "apple") zebra))

  -- building and combining
  let pairs = [ Tuple "q" 1, Tuple "c" 2, Tuple "q" 3, Tuple "a" 4 ]
  t "obj-fromFoldable-last-wins-first-place" (listing (Object.fromFoldable pairs))
  t "obj-fromFoldableWith" (listing (Object.fromFoldableWith (+) pairs))
  t "obj-union-left-biased"
    (listing (Object.union (Object.fromFoldable [ Tuple "m" 1, Tuple "z" 2 ]) zebra))
  t "obj-unionWith"
    (listing (Object.unionWith (+) (Object.fromFoldable [ Tuple "m" 10, Tuple "z" 20 ]) zebra))
  t "obj-alter-insert" (listing (Object.alter (const (Just 5)) "new" zebra))
  t "obj-alter-delete" (listing (Object.alter (const Nothing) "apple" zebra))
  t "obj-update" (listing (Object.update (\v -> Just (v + 1)) "mango" zebra))
  t "obj-pop" (show (map (\(Tuple v o) -> Tuple v (Object.keys o)) (Object.pop "apple" zebra)))

  -- an Object is immutable: none of the above changed `zebra`
  t "obj-original-untouched" (listing zebra)
  t "obj-empty-untouched" (show (Object.size (Object.empty :: Object Int)))

  -- instances
  t "obj-eq" (show [ zebra == zebra, zebra == Object.delete "apple" zebra ])
  t "obj-eq-ignores-order"
    (show (Object.fromFoldable [ Tuple "a" 1, Tuple "b" 2 ] == Object.fromFoldable [ Tuple "b" 2, Tuple "a" 1 ]))
  t "obj-show" (show zebra)
  t "obj-semigroup" (show (Object.keys (map (\v -> [ v ]) zebra <> Object.singleton "apple" [ 99 ])))
  t "obj-keys-sorted-by-hand" (show (Array.sort (Object.keys zebra)))

  -- Added 2026-11-29 (Pythia). The mutable object, which the tests above
  -- reach only through `insert` and `delete`: the same order rules hold
  -- while it is being written.
  let
    built = ST.run do
      m <- STObject.new
      _ <- STObject.poke "b" 1 m
      _ <- STObject.poke "2" 2 m
      _ <- STObject.poke "a" 3 m
      _ <- STObject.poke "1" 4 m
      _ <- STObject.delete "b" m
      _ <- STObject.poke "b" 5 m
      _ <- STObject.delete "absent" m
      STObject.Unsafe.unsafeFreeze m
  t "obj-st-order" (listing built)
  t "obj-st-peek"
    ( show
        ( ST.run do
            m <- STObject.new
            _ <- STObject.poke "k" 1 m
            present <- STObject.peek "k" m
            absent <- STObject.peek "z" m
            pure [ present, absent ]
        )
    )
  t "obj-thaw-is-a-copy"
    ( show
        ( Object.keys
            ( Object.runST do
                m <- Object.thawST built
                _ <- STObject.poke "0" 0 m
                pure m
            )
        )
    )
  t "obj-thaw-left-original" (listing built)
  t "obj-unsafeIndex" (show (Object.Unsafe.unsafeIndex built "a"))
  t "obj-foldMaybe-stops"
    (show (Object.foldMaybe (\acc k v -> if k == "a" then Nothing else Just (acc + v)) 0 built))

  -- A record seen as an object (`fromHomogeneous` is a coercion). On JS the
  -- keys come in the order the fields were WRITTEN, and after a record
  -- update in whatever order the compiler's JS happens to rebuild the
  -- record. Both are accidents of one backend that a program can see.
  let written = { zebra: 1, apple: 2, mango: 3 }
  t "obj-fromHomogeneous-written-order" (show (Object.keys (Object.fromHomogeneous written)))
  t "obj-fromHomogeneous-index-keys-first"
    (show (Object.keys (Object.fromHomogeneous { b: 1, "10": 2, "9": 3 })))
  t "RECORD-ORDER-fromHomogeneous-after-update"
    (show (Object.keys (Object.fromHomogeneous (written { apple = 9 }))))
