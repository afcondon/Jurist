-- | Its Julia foreign is in `ffi-jl/`, the older layout.
module Local.Fallback where

foreign import shout :: String -> String
