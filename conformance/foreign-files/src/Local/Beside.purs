-- | Its Julia foreign is `Beside.jl`, next to this file. There is a second
-- | one in `ffi-jl/` that answers differently: it must lose.
module Local.Beside where

foreign import origin :: String

foreign import add :: Int -> Int -> Int
