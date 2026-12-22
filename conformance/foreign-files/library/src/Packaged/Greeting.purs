module Packaged.Greeting (greet) where

import Prelude

foreign import greetImpl :: String -> String

greet :: String -> String
greet name = greetImpl name <> "!"
