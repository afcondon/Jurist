{-# LANGUAGE OverloadedStrings #-}

-- |
-- Naming and identifier utilities for the Julia backend.
--
-- PureScript module names keep their case and join segments with
-- underscores (@Data.Array@ -> @Data_Array@). Identifiers keep their
-- camelCase; primes become the unicode prime character (a legal Julia
-- identifier char, idiomatic for derivatives), and Julia reserved words
-- get an underscore suffix (as does such a word already followed by
-- underscores, so that no two names meet).
--
module Language.PureScript.Julia.CodeGen.Common
  ( jlModuleName
  , jlModuleAlias
  , moduleAliasPrefix
  , jlFileName
  , jlForeignFileName
  , toJuliaIdent
  , identToJlName
  , genPrefix
  , runIdent'
  , psStringToText
  , escapeStringJl
  , escapeCharJl
  , nameIsJuliaReserved
  ) where

import Prelude
import Data.Char (isAlpha, isDigit)
import Data.Text (Text, uncons, singleton, pack)
import qualified Data.Text as T
import Data.Word (Word16)
import Language.PureScript.Names
    ( ModuleName(..), Ident (InternalIdent), runIdent, InternalIdentData (RuntimeLazyFactory, Lazy) )
import Language.PureScript.PSString (PSString, decodeStringEither)
import Numeric (showHex)

-- | Convert a ModuleName to a Julia module name
-- e.g., Data.Array -> Data_Array; Main -> Main_ (to avoid Julia's Main)
jlModuleName :: ModuleName -> Text
jlModuleName (ModuleName name) =
  let base = T.intercalate "_" (T.splitOn "." name)
  in if base `elem` ["Main", "Base", "Core", "PurejlRuntime"]
     then base <> "_"
     else base

-- | The reserved prefix separating the MODULE namespace from the user-value
-- namespace. See 'jlModuleAlias'.
moduleAliasPrefix :: Text
moduleAliasPrefix = "_psmod_"

-- | The local alias an imported module is bound to: @import ..Effect_Console
-- as _psmod_Effect_Console@.
--
-- A generated module's own declaration and filename keep 'jlModuleName'; only
-- the IMPORT and the qualified reference use the alias. Without it both land
-- in the importing module's scope and a user identifier can collide with an
-- imported module — `tests/purs/passing/4174` does it on purpose:
--
-- >  import Effect.Console (log)
-- >  data Effect_Console = Effect_Console
--
-- which Julia rejects outright: /cannot assign a value to imported variable
-- Main.Effect_Console from module Main_/.
--
-- 'identToJlName' escapes any user identifier that would land in this
-- namespace, so the two are provably disjoint. (purerl gets the same guarantee
-- structurally — module references are atoms, locals are variables — but Julia,
-- like Python, has one namespace, so the separation has to be built.)
jlModuleAlias :: ModuleName -> Text
jlModuleAlias mn = moduleAliasPrefix <> jlModuleName mn

-- | Output filename for a PureScript module
jlFileName :: ModuleName -> FilePath
jlFileName mn = T.unpack (jlModuleName mn) <> ".jl"

-- | Filename of the foreign (FFI) companion file for a module
jlForeignFileName :: ModuleName -> FilePath
jlForeignFileName mn = T.unpack (jlModuleName mn) <> "_foreign.jl"

-- | Convert a PSString to escaped Julia string content
psStringToText :: PSString -> Text
psStringToText a = foldMap escapeChar (decodeStringEither a)
  where
    escapeChar :: Either Word16 Char -> Text
    escapeChar (Left w) = "\\u" <> hex 4 w
    escapeChar (Right c) = replaceBasicEscape c

replaceBasicEscape :: Char -> Text
replaceBasicEscape '\b' = "\\b"
replaceBasicEscape '\t' = "\\t"
replaceBasicEscape '\n' = "\\n"
replaceBasicEscape '\f' = "\\f"
replaceBasicEscape '\r' = "\\r"
replaceBasicEscape '"'  = "\\\""
replaceBasicEscape '\\' = "\\\\"
replaceBasicEscape '$'  = "\\$"   -- Julia string interpolation!
replaceBasicEscape c = singleton c

-- | Escape plain Text for embedding in a Julia string literal
escapeStringJl :: Text -> Text
escapeStringJl = T.concatMap replaceBasicEscape

-- | Escape a character for a Julia character literal
escapeCharJl :: Char -> Text
escapeCharJl '\'' = "\\'"
escapeCharJl '\\' = "\\\\"
escapeCharJl '\n' = "\\n"
escapeCharJl '\r' = "\\r"
escapeCharJl '\t' = "\\t"
escapeCharJl c = singleton c

hex :: (Enum a) => Int -> a -> Text
hex width c =
  let hs = showHex (fromEnum c) "" in
  pack (replicate (width - length hs) '0' <> hs)

-- | Convert a PureScript identifier to a valid Julia identifier
toJuliaIdent :: Text -> Text
toJuliaIdent v = case uncons v of
  Just (h, t) ->
    replaceFirst h <> T.concatMap replaceChar t
  Nothing -> v
  where
    replaceChar '.' = "_"
    replaceChar '$' = "_dollar_"
    replaceChar '\'' = "\x2032"   -- prime
    replaceChar '-' = "_"
    replaceChar c | isValidJuliaChar c = singleton c
    replaceChar c = "_u" <> hex 4 c

    replaceFirst x
      | isAlpha x || x == '_' = singleton x
      | otherwise = "_" <> replaceChar x

    isValidJuliaChar c = isAlpha c || isDigit c || c == '_' || c == '\x2032'

-- | Convert an Ident to a Julia name, escaping reserved words
identToJlName :: Ident -> Text
identToJlName ident =
  let name = toJuliaIdent (runIdent' ident)
  -- Escaping a reserved word must be INJECTIVE. An underscore on the word
  -- alone is not: `as` became `as_`, which is also what a user's own `as_` is
  -- called, and one of the two silently became the other. So the underscore
  -- goes on every name that is a reserved word followed by underscores: `as`
  -- -> `as_`, `as_` -> `as__`. The word itself is escaped as it always was,
  -- which the core shims rely on (`while_`). backend-jl's `jlIdent` does the
  -- same. (Pythia found it, in its own keywords.)
  in if nameIsJuliaReserved (T.dropWhileEnd (== '_') name)
     then name <> "_"
     -- Keep the module-alias namespace disjoint from the user namespace: an
     -- identifier that would otherwise land in it is pushed out by an extra
     -- underscore. No 'jlModuleAlias' can produce `_psmod__x`.
     else if moduleAliasPrefix `T.isPrefixOf` name
     then moduleAliasPrefix <> "_" <> T.drop (T.length moduleAliasPrefix) name
     -- The same for the generated-name namespace (`_ps_sat_f`, ADR-0010),
     -- exactly as backend-jl's identifier mangling does it: `_ps_x` becomes
     -- `_ps__x`. The two lanes share the foreign shims, so they must mangle
     -- alike.
     else if genPrefix `T.isPrefixOf` name
     then genPrefix <> "_" <> T.drop (T.length genPrefix) name
     else name

-- | The prefix of every name the code generator invents for itself rather
-- than takes from the program (the saturated methods of ADR-0010). A
-- generated name is @_ps_@ followed by a letter; an escaped user identifier
-- is @_ps_@ followed by an underscore.
genPrefix :: Text
genPrefix = "_ps_"

-- | Get the raw text from an Ident, handling internal identifiers
runIdent' :: Ident -> Text
runIdent' = \case
  InternalIdent RuntimeLazyFactory -> "_runtime_lazy"
  InternalIdent (Lazy name) -> "_lazy_" <> name
  other -> runIdent other

-- |
-- Checks whether an identifier name is reserved in Julia.
--
nameIsJuliaReserved :: Text -> Bool
nameIsJuliaReserved name = name `elem` juliaReserved

-- | Julia reserved words (keywords, contextual keywords, and per-module
-- auto-bindings that cannot be assigned)
juliaReserved :: [Text]
juliaReserved =
  [ "begin", "while", "if", "for", "try", "return"
  , "break", "continue", "function", "macro", "quote"
  , "let", "local", "global", "const", "do"
  , "struct", "module", "baremodule"
  , "using", "import", "export", "public"
  , "end", "else", "elseif", "catch", "finally"
  , "true", "false"
  -- contextual keywords
  , "abstract", "mutable", "primitive", "type"
  , "where", "in", "isa", "outer", "as"
  -- per-module auto-bindings and unassignable names
  , "nothing", "missing", "include", "eval"
  , "Main", "Base", "Core"
  ]
