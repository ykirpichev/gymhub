---
id: rattle
title: Rattle
publish: upload
langs: rattle
gpu: false
---

Trial.

# 1 · Trial

## Prove a write through a raw pointer
id: raw_pointer
minutes: 25
summary: Read a proof in separation logic, which says who owns each place in memory.
concepts: raw pointers, separation logic, ownership, proof scripts

A raw pointer, `*mut u8`, is just an address. The borrow checker says nothing about it, and neither can the default tactic. Here a write is proved by hand, in **separation logic**. This is the deepest layer of Rattle, on which its library is built. Read this page to see how it works. No other chapter needs it.

An assertion in this logic says what you **own**. `points c q p v` means: I own the share `q` of the place at address `p`, and the place holds `v`. `P ∗ Q` means: I own `P` and `Q`, and they are separate. You may write to a place only if you own all of it.

```rattle
#[total]
fn clear(target: &mut u8)
    ensures { target.new ≡ 0 }
{
    unsafe { *(target as *mut u8) = 0 }
}

#[unconfined]
fn main() {
    let mut stock = 9;
    clear(&mut stock);
    println!("{}", stock);
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ThisTarget
mod proofs {𝓁} ⦃this_target : ThisTarget⦄ where
use Rattle.dock.crate.contracts {𝓁} as contracts
use Rattle.dock.crate.goals {𝓁} as goals
use Rattle.dock.crate.src
from Rattle.core.specs.Lemmas.Steps.ByHand {𝓁} use naming_pointer, scalar_owned
from Rattle.core.specs.Lemmas.Steps.Unlimited {𝓁} use implementing_plain
from Rattle.core.specs.Lemmas.Written use to_clause
from RattleAssertions.Assertion {𝓁} use Resources, emp
from RattleContracts.Steps {𝓁, 𝓁} use leaving
from RattleIntegers.Integer use pos
from RattleLanguage.Syntax use Ty, u8
from RattleLanguage.Value use Value
from RattleOwnership.Builtin {𝓁} use Mut, Scalar
from RattleOwnership.Meaning {𝓁} use own
from RattleOwnership.Model use left_of, nil, number_of
from RattleOwnership.Proofs.Lifetime use ⊑_trans
from RattleOwnership.References use mut_name, mut_now, scalar_model
from RattleOwnership.Setting {𝓁} use Setting, the_base, the_declarations, the_lifetimes, the_machine, the_notes
from RattleOwnership.Values use first_value
from RattleSep.Obtaining use learn
from RattleSep.Places.Laws {𝓁} use points_place, points_room
from RattleSep.Statements.Accesses {𝓁} use storing
from RattleSep.Statements.Effects {𝓁} use addressing
from RattleSep.Statements.Scalars use as_raw
from RattleSep.Statements.Steps {𝓁} use returning
from RattleSpecs.Contract {𝓁} use the_logic
from RattleSpecs.Proofs.SepAssertion {𝓁} use add_emp, along, alone, first, itself, mono, ◌⨾◌
from RattleSpecs.Proofs.SepObtaining use obtain
from RattleSpecs.Proofs.SepQuantifiers use choosing
from RattleSpecs.Proofs.SepScript {𝓁} use have, update, ◌>>=◌, ◌>>◌
from RattleStatements.Proofs.Calls {𝓁} use known_by
from RattleTypes.Builtin.Mutable {𝓁} use mut_close, mut_drop, mut_open, mut_shape
from RattleTypes.Builtin.Owned {𝓁} use place_in
from RattleTypes.Lifetime use meet_left
from RattleTypes.Tracking {𝓁} use tracks_ends
from std.List use [], ◌∷◌
from std.Option use none
from std.Path use ap, refl

mod _ ⦃R : Resources⦄ ⦃S : Setting⦄ where
  pub clear-by_hand : goals.clear
  clear-by_hand G B x uses _ _ =
      implementing_plain src.clear [] contracts.clear-contract none B x
        (known_by G B.callees goals.clear-uses uses) refl refl
        λ _ (a, _) τ t lasts _. do
          let instance builtins = G.runtime.builtins
          let byte = Scalar (Ty.int u8)
          let zero = Value.int u8 (pos 0)
          let κ = a.ghost.0 0
          let m = left_of a.models
          let γ = mut_name m
          let v = first_value a.values
          have [ "pre" ] [ "target" ] (first _ ⨾ first _)
          is_mut ← learn [ "target" ] (mut_shape κ byte m v)
          have [ "target" ] [ "target" ] (along (λ n. own (Mut κ byte) n v) is_mut)
          update [ "target", "alive" ] [ "opened", "place" ]
              (mut_open emp τ byte γ (mut_now m) v (⊑_trans lasts (meet_left κ _)))
          old ← obtain "place" itself
          have [ "place" ] [ "place", "_" ] itself
          naming_pointer 0 refl as_raw
          is_place ← learn [ "place" ] (points_place _ _ _ old)
          addressing refl is_place
          storing "place" refl (points_room _ _ _)
          have [ "place" ] [ "place" ]
              (alone ⨾ mono itself (scalar_owned G _ zero) ⨾ place_in _ _ zero byte)
          update [ "opened", "place" ] [ "target", "alive" ]
              (mut_close emp κ τ byte γ (scalar_model zero) v)
          returning refl
          leaving [ "target" ] refl (
              mut_drop κ byte γ _ v
              ⨾ tracks_ends γ _
              ⨾ add_emp
              ⨾ choosing _ nil
                  (mono (scalar_owned G _ Value.unit) (to_clause λ π ends. ap number_of ends)))
```

**Expected output**

```text
0
```

**Step by step**

1. `clear-by_hand` replaces the checker’s own proof of `clear`. The part after `do` is a script. It walks through the compiled function one statement at a time, and holds what it owns under names such as `"target"`.
2. `mut_open` trades the borrow `"target"` for the place behind it. `"alive"` is a token that keeps the borrow from ending meanwhile. `"opened"` is the duty to close it again.
3. `addressing` and `storing` match two statements of the function: make the address, and write to it. `storing` uses the ownership of the place, and gives it back with the new value.
4. `mut_close` gives the place back and restores the borrow, now with the value 0.
5. `leaving` proves the `ensures` clause. `mut_drop` ends the borrow, which fixes `target.new` to the last value, 0.

| Step | What it does |
|---|---|
| `have [ in ] [ out ] e` | Rearranges what you own, with an argument `e` |
| `update [ in ] [ out ] e` | The same, for steps that open or close a borrow |
| `x ← learn [ in ] e`, `x ← obtain "in" e` | Gets a plain fact or a value out of what you own |
| `assigning`, `addressing`, `storing`, `loading`, `returning` | One statement of the function: compute a value, make an address, write, read, return |
| `?` at the end | Prints what you own and the statements that are left |

**What you learn from it.** Compare the length of the proof with the one line that it proves. This is why Rattle has slices, vectors and borrows: their library proves such steps once, and your code uses the contracts. Write a raw pointer only when you build something like that yourself.

The rules are in [A proof by hand](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/BY_HAND.md), with proofs that read a slice, lend an element and own an allocation.

**Predict** · Two threads each hold `points c whole p v` for the same address `p`. Can that happen?

<details><summary>Show the reasoning</summary>

No. `whole` is the entire share of a place, and `∗` joins only separate parts, so nobody can own the whole place twice. That is how the logic rules out a data race: a write needs the whole share. Two threads may each hold a part of the share, and then both can only read.

</details>

**Chapter check** · Which of these does the word `unsafe` switch off in Rattle?

- The borrow rules for references
- The proof that an index is inside a slice
- Neither

<details><summary>Check your answer</summary>

Neither. `unsafe` lets you use raw pointers and call unsafe functions, and each use needs a proof. For an unsafe function the tactic often finds it. For a raw pointer you write it yourself.

</details>

## Finish a proof about memory
id: store_and_return
difficulty: hard
minutes: 25
summary: Follow a proof script to the statement that it forgot.
concepts: separation logic, proof scripts, reading goals

`solve` resets a counter to its start value 7 through a raw pointer, and returns 7. The function is right. Its proof was adapted from the lesson’s, where `clear` returned nothing, and one step is missing in the script.

Repair the script in `proofs/Lib.antt`. Leave the function alone. The imports are complete.

The message is long. Its first lines say what you need: the script claims that one statement is next, and the function has another one there. The table in the lesson has a step for that kind of statement.

### Hints
- The error is at the line `returning refl`. The function isn’t ready to return at that point.
- The next statement begins with `assign`: the function puts 7 into the local that holds its result.
- Which step in the lesson’s table computes a value? It takes `refl`, like its neighbors.

### Starter
```rattle
#[total]
pub fn solve(target: &mut u8) -> u8
    ensures { (target.new ≡ 7) × (result ≡ 7) }
{
    unsafe { *(target as *mut u8) = 7 };
    7
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ThisTarget
mod proofs {𝓁} ⦃this_target : ThisTarget⦄ where
use Rattle.dock.contracts {𝓁} as contracts
use Rattle.dock.crate.goals {𝓁} as goals
use Rattle.dock.crate.src
from Rattle.core.specs.Lemmas.Steps.ByHand {𝓁} use naming_pointer, scalar_owned
from Rattle.core.specs.Lemmas.Steps.Unlimited {𝓁} use implementing_plain
from Rattle.core.specs.Lemmas.Written use to_clause
from RattleAssertions.Assertion {𝓁} use Resources, emp
from RattleContracts.Steps {𝓁, 𝓁} use leaving
from RattleIntegers.Integer use pos
from RattleLanguage.Syntax use Ty, u8
from RattleLanguage.Value use Value
from RattleOwnership.Builtin {𝓁} use Mut, Scalar
from RattleOwnership.Meaning {𝓁} use own
from RattleOwnership.Model use left_of, number_of
from RattleOwnership.Proofs.Lifetime use ⊑_trans
from RattleOwnership.References use mut_name, mut_now, scalar_model
from RattleOwnership.Setting {𝓁} use Setting, the_base, the_declarations, the_lifetimes, the_machine, the_notes
from RattleOwnership.Values use first_value
from RattleSep.Obtaining use learn
from RattleSep.Places.Laws {𝓁} use points_place, points_room
from RattleSep.Statements.Accesses {𝓁} use storing
from RattleSep.Statements.Effects {𝓁} use addressing
from RattleSep.Statements.Scalars use as_raw
from RattleSep.Statements.Steps {𝓁} use assigning, returning
from RattleSpecs.Contract {𝓁} use the_logic
from RattleSpecs.Proofs.SepAssertion {𝓁} use add_emp, along, alone, first, itself, mono, ◌⨾◌
from RattleSpecs.Proofs.SepObtaining use obtain
from RattleSpecs.Proofs.SepQuantifiers use choosing
from RattleSpecs.Proofs.SepScript {𝓁} use have, update, ◌>>=◌, ◌>>◌
from RattleStatements.Proofs.Calls {𝓁} use known_by
from RattleTypes.Builtin.Mutable {𝓁} use mut_close, mut_drop, mut_open, mut_shape
from RattleTypes.Builtin.Owned {𝓁} use place_in
from RattleTypes.Lifetime use meet_left
from RattleTypes.Tracking {𝓁} use tracks_ends
from std.List use [], ◌∷◌
from std.Option use none
from std.Path use ap, refl

mod _ ⦃R : Resources⦄ ⦃S : Setting⦄ where
  pub solve-by_hand : goals.solve
  solve-by_hand G B x uses _ _ =
      implementing_plain src.solve [] contracts.solve-contract none B x
        (known_by G B.callees goals.solve-uses uses) refl refl
        λ _ (a, _) τ t lasts _. do
          let instance builtins = G.runtime.builtins
          let byte = Scalar (Ty.int u8)
          let seven = Value.int u8 (pos 7)
          let κ = a.ghost.0 0
          let m = left_of a.models
          let γ = mut_name m
          let v = first_value a.values
          have [ "pre" ] [ "target" ] (first _ ⨾ first _)
          is_mut ← learn [ "target" ] (mut_shape κ byte m v)
          have [ "target" ] [ "target" ] (along (λ n. own (Mut κ byte) n v) is_mut)
          update [ "target", "alive" ] [ "opened", "place" ]
              (mut_open emp τ byte γ (mut_now m) v (⊑_trans lasts (meet_left κ _)))
          old ← obtain "place" itself
          have [ "place" ] [ "place", "_" ] itself
          naming_pointer 0 refl as_raw
          is_place ← learn [ "place" ] (points_place _ _ _ old)
          addressing refl is_place
          storing "place" refl (points_room _ _ _)
          have [ "place" ] [ "place" ]
              (alone ⨾ mono itself (scalar_owned G _ seven) ⨾ place_in _ _ seven byte)
          update [ "opened", "place" ] [ "target", "alive" ]
              (mut_close emp κ τ byte γ (scalar_model seven) v)
          returning refl
          leaving [ "target" ] refl (
              mut_drop κ byte γ _ v
              ⨾ tracks_ends γ _
              ⨾ add_emp
              ⨾ choosing _ (scalar_model seven)
                  (mono (scalar_owned G _ seven) (to_clause λ π ends. (ap number_of ends, refl))))
```

### Solution
```rattle
#[total]
pub fn solve(target: &mut u8) -> u8
    ensures { (target.new ≡ 7) × (result ≡ 7) }
{
    unsafe { *(target as *mut u8) = 7 };
    7
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ThisTarget
mod proofs {𝓁} ⦃this_target : ThisTarget⦄ where
use Rattle.dock.contracts {𝓁} as contracts
use Rattle.dock.crate.goals {𝓁} as goals
use Rattle.dock.crate.src
from Rattle.core.specs.Lemmas.Steps.ByHand {𝓁} use naming_pointer, scalar_owned
from Rattle.core.specs.Lemmas.Steps.Unlimited {𝓁} use implementing_plain
from Rattle.core.specs.Lemmas.Written use to_clause
from RattleAssertions.Assertion {𝓁} use Resources, emp
from RattleContracts.Steps {𝓁, 𝓁} use leaving
from RattleIntegers.Integer use pos
from RattleLanguage.Syntax use Ty, u8
from RattleLanguage.Value use Value
from RattleOwnership.Builtin {𝓁} use Mut, Scalar
from RattleOwnership.Meaning {𝓁} use own
from RattleOwnership.Model use left_of, number_of
from RattleOwnership.Proofs.Lifetime use ⊑_trans
from RattleOwnership.References use mut_name, mut_now, scalar_model
from RattleOwnership.Setting {𝓁} use Setting, the_base, the_declarations, the_lifetimes, the_machine, the_notes
from RattleOwnership.Values use first_value
from RattleSep.Obtaining use learn
from RattleSep.Places.Laws {𝓁} use points_place, points_room
from RattleSep.Statements.Accesses {𝓁} use storing
from RattleSep.Statements.Effects {𝓁} use addressing
from RattleSep.Statements.Scalars use as_raw
from RattleSep.Statements.Steps {𝓁} use assigning, returning
from RattleSpecs.Contract {𝓁} use the_logic
from RattleSpecs.Proofs.SepAssertion {𝓁} use add_emp, along, alone, first, itself, mono, ◌⨾◌
from RattleSpecs.Proofs.SepObtaining use obtain
from RattleSpecs.Proofs.SepQuantifiers use choosing
from RattleSpecs.Proofs.SepScript {𝓁} use have, update, ◌>>=◌, ◌>>◌
from RattleStatements.Proofs.Calls {𝓁} use known_by
from RattleTypes.Builtin.Mutable {𝓁} use mut_close, mut_drop, mut_open, mut_shape
from RattleTypes.Builtin.Owned {𝓁} use place_in
from RattleTypes.Lifetime use meet_left
from RattleTypes.Tracking {𝓁} use tracks_ends
from std.List use [], ◌∷◌
from std.Option use none
from std.Path use ap, refl

mod _ ⦃R : Resources⦄ ⦃S : Setting⦄ where
  pub solve-by_hand : goals.solve
  solve-by_hand G B x uses _ _ =
      implementing_plain src.solve [] contracts.solve-contract none B x
        (known_by G B.callees goals.solve-uses uses) refl refl
        λ _ (a, _) τ t lasts _. do
          let instance builtins = G.runtime.builtins
          let byte = Scalar (Ty.int u8)
          let seven = Value.int u8 (pos 7)
          let κ = a.ghost.0 0
          let m = left_of a.models
          let γ = mut_name m
          let v = first_value a.values
          have [ "pre" ] [ "target" ] (first _ ⨾ first _)
          is_mut ← learn [ "target" ] (mut_shape κ byte m v)
          have [ "target" ] [ "target" ] (along (λ n. own (Mut κ byte) n v) is_mut)
          update [ "target", "alive" ] [ "opened", "place" ]
              (mut_open emp τ byte γ (mut_now m) v (⊑_trans lasts (meet_left κ _)))
          old ← obtain "place" itself
          have [ "place" ] [ "place", "_" ] itself
          naming_pointer 0 refl as_raw
          is_place ← learn [ "place" ] (points_place _ _ _ old)
          addressing refl is_place
          storing "place" refl (points_room _ _ _)
          have [ "place" ] [ "place" ]
              (alone ⨾ mono itself (scalar_owned G _ seven) ⨾ place_in _ _ seven byte)
          update [ "opened", "place" ] [ "target", "alive" ]
              (mut_close emp κ τ byte γ (scalar_model seven) v)
          assigning refl
          returning refl
          leaving [ "target" ] refl (
              mut_drop κ byte γ _ v
              ⨾ tracks_ends γ _
              ⨾ add_emp
              ⨾ choosing _ (scalar_model seven)
                  (mono (scalar_owned G _ seven) (to_clause λ π ends. (ap number_of ends, refl))))
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(target):
    return [7, 7]

def cases():
    return [dict(zip(['target'], values)) for values in [
        (0,),
        (9,),
        (7,),
        (255,),
    ]]

def build():
    return Problem(slug="store_and_return", title='Finish a proof about memory', difficulty="hard",
                   summary='Follow a proof script to the statement that it forgot.',
                   params=['target'], reference=reference, functional_cases=cases)
```

### Editorial
The script and the function run side by side. `clear` ends after its write. `solve` has one more statement, which stores the result 7 in the local that is returned, and `assigning refl` covers it.

The other changes were made for you: `seven` in place of `zero`, and a last line that proves two facts. `ap number_of ends` says that the borrow ended with 7, and `refl` that the result is 7.

You found the step by reading what the function does next. Longer scripts are written the same way: put a `?` at the end, read the next statement and choose its step.

```rattle
#[total]
pub fn solve(target: &mut u8) -> u8
    ensures { (target.new ≡ 7) × (result ≡ 7) }
{
    unsafe { *(target as *mut u8) = 7 };
    7
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ThisTarget
mod proofs {𝓁} ⦃this_target : ThisTarget⦄ where
use Rattle.dock.contracts {𝓁} as contracts
use Rattle.dock.crate.goals {𝓁} as goals
use Rattle.dock.crate.src
from Rattle.core.specs.Lemmas.Steps.ByHand {𝓁} use naming_pointer, scalar_owned
from Rattle.core.specs.Lemmas.Steps.Unlimited {𝓁} use implementing_plain
from Rattle.core.specs.Lemmas.Written use to_clause
from RattleAssertions.Assertion {𝓁} use Resources, emp
from RattleContracts.Steps {𝓁, 𝓁} use leaving
from RattleIntegers.Integer use pos
from RattleLanguage.Syntax use Ty, u8
from RattleLanguage.Value use Value
from RattleOwnership.Builtin {𝓁} use Mut, Scalar
from RattleOwnership.Meaning {𝓁} use own
from RattleOwnership.Model use left_of, number_of
from RattleOwnership.Proofs.Lifetime use ⊑_trans
from RattleOwnership.References use mut_name, mut_now, scalar_model
from RattleOwnership.Setting {𝓁} use Setting, the_base, the_declarations, the_lifetimes, the_machine, the_notes
from RattleOwnership.Values use first_value
from RattleSep.Obtaining use learn
from RattleSep.Places.Laws {𝓁} use points_place, points_room
from RattleSep.Statements.Accesses {𝓁} use storing
from RattleSep.Statements.Effects {𝓁} use addressing
from RattleSep.Statements.Scalars use as_raw
from RattleSep.Statements.Steps {𝓁} use assigning, returning
from RattleSpecs.Contract {𝓁} use the_logic
from RattleSpecs.Proofs.SepAssertion {𝓁} use add_emp, along, alone, first, itself, mono, ◌⨾◌
from RattleSpecs.Proofs.SepObtaining use obtain
from RattleSpecs.Proofs.SepQuantifiers use choosing
from RattleSpecs.Proofs.SepScript {𝓁} use have, update, ◌>>=◌, ◌>>◌
from RattleStatements.Proofs.Calls {𝓁} use known_by
from RattleTypes.Builtin.Mutable {𝓁} use mut_close, mut_drop, mut_open, mut_shape
from RattleTypes.Builtin.Owned {𝓁} use place_in
from RattleTypes.Lifetime use meet_left
from RattleTypes.Tracking {𝓁} use tracks_ends
from std.List use [], ◌∷◌
from std.Option use none
from std.Path use ap, refl

mod _ ⦃R : Resources⦄ ⦃S : Setting⦄ where
  pub solve-by_hand : goals.solve
  solve-by_hand G B x uses _ _ =
      implementing_plain src.solve [] contracts.solve-contract none B x
        (known_by G B.callees goals.solve-uses uses) refl refl
        λ _ (a, _) τ t lasts _. do
          let instance builtins = G.runtime.builtins
          let byte = Scalar (Ty.int u8)
          let seven = Value.int u8 (pos 7)
          let κ = a.ghost.0 0
          let m = left_of a.models
          let γ = mut_name m
          let v = first_value a.values
          have [ "pre" ] [ "target" ] (first _ ⨾ first _)
          is_mut ← learn [ "target" ] (mut_shape κ byte m v)
          have [ "target" ] [ "target" ] (along (λ n. own (Mut κ byte) n v) is_mut)
          update [ "target", "alive" ] [ "opened", "place" ]
              (mut_open emp τ byte γ (mut_now m) v (⊑_trans lasts (meet_left κ _)))
          old ← obtain "place" itself
          have [ "place" ] [ "place", "_" ] itself
          naming_pointer 0 refl as_raw
          is_place ← learn [ "place" ] (points_place _ _ _ old)
          addressing refl is_place
          storing "place" refl (points_room _ _ _)
          have [ "place" ] [ "place" ]
              (alone ⨾ mono itself (scalar_owned G _ seven) ⨾ place_in _ _ seven byte)
          update [ "opened", "place" ] [ "target", "alive" ]
              (mut_close emp κ τ byte γ (scalar_model seven) v)
          assigning refl
          returning refl
          leaving [ "target" ] refl (
              mut_drop κ byte γ _ v
              ⨾ tracks_ends γ _
              ⨾ add_emp
              ⨾ choosing _ (scalar_model seven)
                  (mono (scalar_owned G _ seven) (to_clause λ π ends. (ap number_of ends, refl))))
```

## Several owners in one thread
id: shared_owner
minutes: 11
summary: Let several values own one record and change it through any of them.
concepts: Rc, RefCell, Weak, reference counting

One value has one owner. Sometimes no single owner is right: two scanners post to the same log, and the log should live as long as either of them. `Rc<T>` counts its owners, and frees the value with the last one. `RefCell<T>` allows a change through a shared reference, and tests the borrow rules when the program runs.

```rattle
use std::cell::RefCell;
use std::rc::Rc;

#[derive(Drop)]
struct Scanner {
    id: u8,
    log: Rc<RefCell<Vec<u8>>>,
}

impl Scanner {
    fn scan(&self) {
        self.log.borrow_mut().push(self.id);
    }
}

#[unconfined]
fn main() {
    let log = Rc::new(RefCell::new(Vec::new()));
    let left = Scanner { id: 1, log: Rc::clone(&log) };
    let right = Scanner { id: 2, log: Rc::clone(&log) };
    left.scan();
    right.scan();
    left.scan();
    println!("{:?} {}", *log.borrow(), Rc::strong_count(&log));
    drop(left);
    println!("{}", Rc::strong_count(&log));
}
```

**Expected output**

```text
[1, 2, 1] 3
2
```

**Step by step**

1. `Rc::clone` makes another owner of the same log. It copies a pointer and adds one to the count. The vector isn’t copied.
2. `borrow_mut` asks the cell for write access. The guard that it returns gives the access back at the end of the statement.
3. All three owners see all the entries. Dropping `left` takes one from the count, and the log stays, because two owners are left.

**Reference card · Shared ownership**

| Question | Answer |
|---|---|
| What is it for? | Data with several owners in one thread, such as a graph or a shared log |
| How do you write it? | `Rc::new(v)`, `Rc::clone(&r)`, `RefCell::new(v)`, `c.borrow()`, `c.borrow_mut()` |
| What must you prove? | Nothing in ordinary code, which may panic. Total code can’t risk a clash of borrows |
| What does a contract see? | It can’t see inside a `RefCell`, whose value may change through any owner |
| What differs between threads? | Use `Arc` and `Mutex` there. An `Rc` can’t be sent to another thread |
| What goes wrong first? | A `borrow_mut` while another borrow is open. The program panics |

**Avoid a cycle.** Two `Rc`s that point to each other keep each other alive, and their memory is never freed. Let one direction be a `Weak`, which doesn’t count as an owner.

**Predict** · What happens if `scan` is called while a guard from `let open = log.borrow();` is still in scope?

<details><summary>Show the reasoning</summary>

`borrow_mut` panics. The cell already has a reader, and a writer needs it alone. The checker allows this program, because code that isn’t total may panic. With `&mut` the compiler would refuse it. A `RefCell` moves the test to run time.

</details>

## Post to a shared ledger
id: shared_ledger
difficulty: medium
minutes: 15
summary: Give two desks the same ledger and keep each borrow short.
concepts: Rc, RefCell, short borrows

Two desks share one ledger. The amounts in `data` go to the desks in turn, starting with the first. The first desk adds its amount to the balance, which stops at 255. The second desk takes its amount away, and refuses if the balance is too small. Return the final balance.

For `[9, 4, 2]` the balance goes 9, 5, 7. For `[3, 8]` the second desk refuses, and the answer is 3.

In the starter each desk has a ledger of its own. Make them share one, with `std::rc::Rc` and `std::cell::RefCell`. Keep both desks as owners.

### Hints
- Which line creates the second ledger? There should be only one.
- Which call makes a second owner of an existing `Rc`?

### Starter
```rattle
pub fn solve(data: &[u8]) -> u8 {
    let first = std::rc::Rc::new(std::cell::RefCell::new(0u8));
    let second = std::rc::Rc::new(std::cell::RefCell::new(0u8));
    let mut is_first = true;
    for &amount in data {
        if is_first {
            let balance = *first.borrow();
            *first.borrow_mut() = balance.saturating_add(amount);
        } else {
            let balance = *second.borrow();
            *second.borrow_mut() = balance.saturating_sub(amount);
        }
        is_first = !is_first;
    }
    let result = *first.borrow();
    result
}
```

### Solution
```rattle
pub fn solve(data: &[u8]) -> u8 {
    let first = std::rc::Rc::new(std::cell::RefCell::new(0u8));
    let second = std::rc::Rc::clone(&first);
    let mut is_first = true;
    for &amount in data {
        if is_first {
            let balance = *first.borrow();
            *first.borrow_mut() = balance.saturating_add(amount);
        } else {
            let balance = *second.borrow();
            if amount <= balance {
                *second.borrow_mut() = balance - amount;
            }
        }
        is_first = !is_first;
    }
    let result = *first.borrow();
    result
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(data):
    balance = 0
    for i, amount in enumerate(data):
        if i % 2 == 0:
            balance = min(255, balance + amount)
        elif amount <= balance:
            balance -= amount
    return balance

def cases():
    return [dict(zip(['data'], values)) for values in [
        ([9, 4, 2],),
        ([3, 8],),
        ([],),
        ([200, 0, 100],),
        ([5, 5, 5, 6],),
        ([255, 255, 1],),
    ]]

def build():
    return Problem(slug="shared_ledger", title='Post to a shared ledger', difficulty="medium",
                   summary='Give two desks the same ledger and keep each borrow short.',
                   params=['data'], reference=reference, functional_cases=cases)
```

### Editorial
`Rc::clone` gives the second desk the same ledger. Two calls of `Rc::new` make two ledgers, and nothing that the second desk does reaches the first.

There was a second mistake: `saturating_sub` empties the ledger where the desk should refuse. The test `amount <= balance` also proves that the subtraction is safe.

`let balance = *first.borrow();` copies the byte, and the borrow ends with the statement. Calling `borrow_mut` while that guard is still held would panic.

For two desks in one function a plain local would do. Shared ownership pays off when each owner is stored somewhere else and lives for its own time.

```rattle
pub fn solve(data: &[u8]) -> u8 {
    let first = std::rc::Rc::new(std::cell::RefCell::new(0u8));
    let second = std::rc::Rc::clone(&first);
    let mut is_first = true;
    for &amount in data {
        if is_first {
            let balance = *first.borrow();
            *first.borrow_mut() = balance.saturating_add(amount);
        } else {
            let balance = *second.borrow();
            if amount <= balance {
                *second.borrow_mut() = balance - amount;
            }
        }
        is_first = !is_first;
    }
    let result = *first.borrow();
    result
}
```
