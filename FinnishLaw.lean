import FinnishLaw.Corpus
import FinnishLaw.Data

namespace FinnishLaw

inductive Status where
  | resolved | missing | ambiguous | outsideSample
  deriving BEq, Repr, DecidableEq

def classify (source href : String) : Status := Id.run do
  let chars := href.toList
  let path := chars.takeWhile (· != '#')
  let suffix := chars.dropWhile (· != '#')
  let target := if path.isEmpty then source else String.mk path
  let some (_, ids) := acts.find? (fun act => act.1 == target)
    | return .outsideSample
  match suffix with
  | [] => return .resolved
  | _ :: fragment =>
    match ids.filter (· == String.mk fragment) with
    | [_] => return .resolved
    | _ :: _ :: _ => return .ambiguous
    | [] => pure ()
    -- Finlex also cites provisions without the target's chapter or part prefix.
    let ending := '_' :: '_' :: fragment
    match ids.filter (fun id => ending.isSuffixOf id.toList) with
    | [] => return .missing
    | [_] => return .resolved
    | _ => return .ambiguous

def withStatus (status : Status) :=
  refs.filter fun (source, _, href) => classify source href == status

set_option maxRecDepth 10000 in
set_option maxHeartbeats 0 in
theorem snapshot_missing_exact : withStatus .missing = [] := by decide

end FinnishLaw
