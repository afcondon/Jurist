-- | A foreign with no Julia file anywhere, in a module Main does not reach.
-- | It must not stop the program from compiling.
module Local.Unreached where

foreign import nowhere :: String
