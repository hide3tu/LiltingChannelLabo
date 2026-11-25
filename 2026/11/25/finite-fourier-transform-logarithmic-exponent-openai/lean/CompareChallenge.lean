import Lean
/-!
Compare the constants declared in a challenge module with the same-named constants
in a solution module, loading each in its own environment (as Comparator does).

Usage: lake env lean --run CompareChallenge.lean <challenge module> <solution module> [theorem ...]

* For every constant whose defining module is the challenge module, the solution
  environment must contain a constant of the same name and kind, with the same
  universe parameters and type.
* Definitions (and other non-theorem constants with a value) must also have the
  same value. Theorems listed on the command line are compared by type only,
  since the challenge proves them with `sorry`.
-/
open Lean

def kind : ConstantInfo → String
  | .axiomInfo _ => "axiom" | .defnInfo _ => "def" | .thmInfo _ => "theorem"
  | .opaqueInfo _ => "opaque" | .quotInfo _ => "quot" | .inductInfo _ => "inductive"
  | .ctorInfo _ => "ctor" | .recInfo _ => "recursor"

def valueOf : ConstantInfo → Option Expr
  | .defnInfo v => some v.value | .opaqueInfo v => some v.value | _ => none

def load (m : Name) : IO Environment :=
  importModules #[{ module := m }] {} (trustLevel := 1024) (loadExts := false)

def main (args : List String) : IO UInt32 := do
  let (chal, sol, thms) ← match args with
    | c :: s :: t => pure (c.toName, s.toName, t.map String.toName)
    | _ => throw <| IO.userError "usage: <challenge module> <solution module> [theorem ...]"
  initSearchPath (← findSysroot)
  let cenv ← load chal
  let senv ← load sol
  let some idx := cenv.getModuleIdx? chal | throw <| IO.userError s!"no module {chal}"
  let mut ok := 0
  let mut bad := 0
  let mut names := #[]
  let mut nonKernel := 0
  -- const2ModIdx also lists compiler-only auxiliary names (`_boxed`, `_redArg`, ...)
  -- that are not kernel constants; count them separately.
  for (n, i) in cenv.const2ModIdx.toList do
    if i == idx then
      if cenv.contains n then names := names.push n else nonKernel := nonKernel + 1
  names := names.qsort (·.toString < ·.toString)
  for n in names do
    let some c := cenv.find? n | unreachable!
    let problem : Option String := match senv.find? n with
      | none => some "missing in solution"
      | some s =>
        if kind c != kind s then some s!"kind {kind c} vs {kind s}"
        else if c.levelParams != s.levelParams then some "universe parameters differ"
        else if c.type != s.type then some "type differs"
        else if thms.contains n then none
        else if valueOf c != valueOf s then some "value differs"
        else match c, s with
          | .inductInfo a, .inductInfo b =>
            if a.ctors != b.ctors || a.numParams != b.numParams || a.numIndices != b.numIndices
            then some "inductive shape differs" else none
          | _, _ => none
    match problem with
    | none => ok := ok + 1
    | some p => bad := bad + 1; IO.println s!"MISMATCH {n}: {p}"
  for t in thms do
    unless names.contains t do
      bad := bad + 1; IO.println s!"MISMATCH {t}: theorem not declared in challenge"
  IO.println s!"challenge kernel constants: {names.size}, matched: {ok}, mismatched: {bad} (compiler-only names skipped: {nonKernel})"
  return if bad == 0 then 0 else 1
