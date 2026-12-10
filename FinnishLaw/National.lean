namespace FinnishLaw.National

/-- Fixed-width natural numbers, 64 entries per block, least significant first. -/
structure Column where
  size : Nat
  bits : Nat
  blocks : Array Nat

def Column.atIndex (c : Column) (i : Nat) : Nat :=
  ((c.blocks[i / 64]! >>> ((i % 64) * c.bits)) % (2 ^ c.bits))

-- First index whose encoded path is at least the requested path.
def lowerBound (ids : Column) (key : Nat) : Nat → Nat → Nat → Nat
  | 0, left, _ => left
  | fuel + 1, left, right =>
    if left >= right then left else
      let mid := (left + right) / 2
      if ids.atIndex mid < key then lowerBound ids key fuel (mid + 1) right
      else lowerBound ids key fuel left mid

/-- docKind is 0 for outside the archive, 1 for unavailable body, 2 for supplied body.
    Codes in the result are resolved, missing, ambiguous, unavailable, outside. -/
def status (docKind : Nat) (ids : Column) (key slack : Nat) : Nat := Id.run do
  if docKind == 0 then return 4
  if key == 0 then return 0
  let i := lowerBound ids key (ids.size + 1) 0 ids.size
  let stop := key + 2 ^ slack
  if i >= ids.size || ids.atIndex i >= stop then
    return if docKind == 1 then 3 else 1
  if i + 1 >= ids.size then return 0
  let first := ids.atIndex i
  let second := ids.atIndex (i + 1)
  if first == key && second != key then return 0
  return if second < stop then 2 else 0

def check (docKind : Nat) (ids keys slack expected : Column) : Bool :=
  keys.size == slack.size && keys.size == expected.size &&
  (List.range keys.size).all (fun i =>
    status docKind ids (keys.atIndex i) (slack.atIndex i) == expected.atIndex i)

end FinnishLaw.National
