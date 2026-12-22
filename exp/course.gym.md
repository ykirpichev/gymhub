---
id: rattle
title: Rattle
publish: upload
langs: rattle
gpu: false
---

Trial.

# 1 · Trial

## Numbers with a fraction
id: float_card
minutes: 11
summary: Compute with floats, and decide what happens to a result that isn’t a number.
concepts: f64, rounding, NaN, MaybeNan, saturating casts

An `f64` holds a number with a fraction in 64 bits, and an `f32` does it in 32. Most fractions don’t fit exactly, so each step rounds to the nearest value that does. Some operations have no answer at all, such as 0 divided by 0. They give a special value, **NaN**, “not a number”.

NaN spreads: any sum with a NaN is a NaN. Rattle therefore makes you prove that the result of `+`, `-`, `*` or `/` on floats isn’t one. When you can’t, or don’t want to, `MaybeNan` allows it.

```rattle
use std::num::MaybeNan;
use std::num::casts::FloatCast;

fn average(sum: u8, count: u8) -> MaybeNan<f64> {
    MaybeNan::new(sum as f64) / MaybeNan::new(count as f64)
}

#[unconfined]
fn main() {
    let sum: f64 = 0.1 + 0.2;
    println!("{:?}", sum);
    println!("{} {}", average(9, 2) == 4.5, average(0, 0).is_nan());

    let level: u8 = average(9, 2).cast();
    let nothing: u8 = average(0, 0).cast();
    let endless: u8 = average(9, 0).cast();
    println!("{} {} {}", level, nothing, endless);
}
```

**Expected output**

```text
0.30000000000000004
true true
4 0 255
```

**Step by step**

1. Neither 0.1 nor 0.2 has an exact `f64`. Their rounded sum differs from the `f64` closest to 0.3. Both values are known, so the checker can see that the sum isn’t a NaN.
2. `average` turns both bytes into floats, which is always exact. `MaybeNan` has no goal for `/`, so `average(0, 0)` is allowed and gives a NaN.
3. `cast` comes from the trait `FloatCast`. It drops the fraction and stops at the ends of the type: 4.5 gives 4, a NaN gives 0, and 9 divided by 0 is infinity, which gives 255.

**Reference card · Floats**

| Question | Answer |
|---|---|
| What is it for? | Measurements and ratios, where a small error is fine. Never for money or counts |
| How do you write it? | `0.5`, `2.0f32`, `n as f64`, and `x.round()`, `x.floor()`, `x.sqrt()` |
| What must you prove? | That the result of an operator isn’t a NaN. For a `MaybeNan` nothing |
| What does a contract see? | The exact rounded value, with functions for each operation. Few tactics help with them |
| What differs from Rust? | Rust lets every float be a NaN. In Rattle the type tells you |
| What goes wrong first? | An argument of type `f64` could itself be a NaN, so even `x * 2.0` has an open goal |

**Compare with care.** `sum == 0.3` is false in the program above. Compare a difference with a tolerance, or compute in whole units: 30 cents rather than 0.3 dollars. A NaN isn’t equal to anything, itself included.

**Predict** · What does `average(3, 0)` give, and what does the cast to `u8` make of it?

<details><summary>Show the reasoning</summary>

Infinity, since 3 divided by 0 grows past every number. It isn’t a NaN. The cast stops at the largest byte, 255. Only 0 divided by 0 is a NaN here.

</details>

## Show a percentage
id: percent_full
difficulty: medium
minutes: 14
summary: Round a ratio to a whole percentage and handle an empty total.
concepts: floats, division by zero, rounding

A display shows how full a shelf is, as a whole percentage. Return `100 * used / slots`, rounded to the nearest whole number. A half rounds up. If the result is above 255, return 255. A shelf with no slots shows 0.

For 1 of 3 the answer is 33, for 2 of 3 it is 67, and for 1 of 8 it is 13. For 4 used and no slots it is 0.

The starter gets the first case right. Repair the others, and keep the float division.

### Hints
- What does `cast` do with the fraction of 66.67?
- `MaybeNan` has a method `round`. It rounds a half away from zero.
- 4 divided by 0 isn’t a NaN. What does the cast make of it? Decide about an empty shelf before you divide.

### Starter
```rattle
pub fn solve(used: u8, slots: u8) -> u8 {
    let part = std::num::MaybeNan::new(used as f64) * 100.0;
    let ratio = part / std::num::MaybeNan::new(slots as f64);
    std::num::casts::FloatCast::cast(ratio)
}
```

### Solution
```rattle
pub fn solve(used: u8, slots: u8) -> u8 {
    if slots == 0 {
        return 0;
    }
    let part = std::num::MaybeNan::new(used as f64) * 100.0;
    let ratio = part / std::num::MaybeNan::new(slots as f64);
    std::num::casts::FloatCast::cast(ratio.round())
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(used, slots):
    return min(255, (200 * used + slots) // (2 * slots)) if slots else 0

def cases():
    return [dict(zip(['used', 'slots'], values)) for values in [
        (1, 3),
        (2, 3),
        (1, 8),
        (4, 0),
        (0, 0),
        (0, 9),
        (255, 255),
        (255, 1),
        (127, 255),
    ]]

def build():
    return Problem(slug="percent_full", title='Show a percentage', difficulty="medium",
                   summary='Round a ratio to a whole percentage and handle an empty total.',
                   params=['used', 'slots'], reference=reference, functional_cases=cases)
```

### Editorial
Three decisions hide in one line of arithmetic: what to do with the fraction, with a result that is too large, and with no result at all. `cast` answers all three without asking you. It cuts, stops at 255 and turns a NaN into 0. For 4 used and no slots that gives 255, a full shelf, where the display should show 0.

Multiplying by 100 first keeps the product exact, so only the division rounds. With whole numbers you could write `(200 * used + slots) / (2 * slots)` in a `u32`, and prove it. Prefer that when you can.

```rattle
pub fn solve(used: u8, slots: u8) -> u8 {
    if slots == 0 {
        return 0;
    }
    let part = std::num::MaybeNan::new(used as f64) * 100.0;
    let ratio = part / std::num::MaybeNan::new(slots as f64);
    std::num::casts::FloatCast::cast(ratio.round())
}
```

## Promise when you panic
id: panic_contract
minutes: 12
summary: State the exact condition for a panic, so that total callers can rule it out.
concepts: panics_only_if, total_if, partial functions, callers

`#[total]` says that a function never panics. Without it, a caller has to expect a panic at any time. Many useful functions lie between the two: they panic for a clear reason and otherwise return. Two clauses say so.

```rattle
fn share(items: u8, trucks: u8) -> u8
    ensures { result ≡ items / trucks }
    total_if { ⊤ }
    panics_only_if { trucks ≡ 0 }
{
    if trucks == 0 {
        panic!("no trucks");
    }
    items / trucks
}

#[total]
fn half(items: u8) -> u8
    ensures { result ≡ items / 2 }
{
    share(items, 2)
}

#[unconfined]
fn main() {
    println!("{} {}", share(9, 4), half(9));
}
```

**Expected output**

```text
2 4
```

**Step by step**

1. `panics_only_if { trucks ≡ 0 }` means: if this call panics, then `trucks` was 0. Inside `share`, the checker has to prove that at each place that can panic.
2. `total_if { ⊤ }` means that the call always comes to an end, by returning or by a panic. `⊤` is always true. A function that may wait forever would state the condition under which it doesn’t.
3. `half` is total, so it may not panic. At its call `trucks` is 2, and `2 ≡ 0` is false. The panic is ruled out, and `half` may use a function that isn’t total.
4. After the test, `trucks` can’t be 0, so the division is safe.

**`requires` or `panics_only_if`?**

| | `requires { 0 < trucks }` | `panics_only_if { trucks ≡ 0 }` |
|---|---|---|
| Who takes care of 0? | Every caller, with a proof | The function, at run time |
| What does the test cost? | Nothing, there is none | One comparison in each call |
| Who can call it? | Code that can prove the fact | Anyone |
| What can a total caller do? | Call it, with the proof | Call it, with the same proof |

Prefer `requires` inside a program that you verify as a whole. Prefer `panics_only_if` at its edge, where the values come from people, files and unverified code.

**Say it exactly.** `panics_only_if { ⊤ }` is true of every function and helps nobody. The clause is a promise like `ensures`: the narrower the condition, the more a caller can do with it.

**Predict** · The clause becomes `panics_only_if { ⊥ }`, and the body stays. What does the checker say?

<details><summary>Show the reasoning</summary>

`⊥` is never true, so the clause promises that `share` never panics. The body panics when `trucks` is 0, and the checker refuses `share`. `half` would be fine with that promise.

</details>

## Narrow a panic
id: narrow_panic
difficulty: medium
minutes: 13
summary: Tighten a clause until a total caller can rule the panic out.
concepts: panics_only_if, callers, exact conditions

Pack `items` into crates that hold `size` items, and return how many items are left over. When `size` is 0, nothing can be packed, and all the items are left over. Nine items in crates of four leave 1.

`solve` is total and calls `left_over`, which panics for a bad size. Its clause `panics_only_if { size ≤ 1 }` is true, but `solve` can’t rule the panic out for every call that it makes.

Repair the clause of `left_over`, and complete `solve`. Leave the body of `left_over` alone.

### Hints
- For which sizes does `left_over` really panic?
- Which value of `size` must never reach the call? What should `solve` return for it?

### Starter
```rattle
#[total]
pub fn solve(items: u8, size: u8) -> u8
    ensures { result ≡ items % size }
{
    fn left_over(items: u8, size: u8) -> u8
        ensures { result ≡ items % size }
        total_if { ⊤ }
        panics_only_if { size ≤ 1 }
    {
        if size == 0 {
            panic!();
        }
        items % size
    }

    left_over(items, size)
}
```

### Solution
```rattle
#[total]
pub fn solve(items: u8, size: u8) -> u8
    ensures { result ≡ items % size }
{
    fn left_over(items: u8, size: u8) -> u8
        ensures { result ≡ items % size }
        total_if { ⊤ }
        panics_only_if { size ≡ 0 }
    {
        if size == 0 {
            panic!();
        }
        items % size
    }

    if size == 0 {
        return items;
    }
    left_over(items, size)
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(items, size):
    return items % size if size else items

def cases():
    return [dict(zip(['items', 'size'], values)) for values in [
        (9, 4),
        (9, 0),
        (9, 1),
        (0, 0),
        (0, 5),
        (255, 255),
        (254, 255),
        (255, 2),
    ]]

def build():
    return Problem(slug="narrow_panic", title='Narrow a panic', difficulty="medium",
                   summary='Tighten a clause until a total caller can rule the panic out.',
                   params=['items', 'size'], reference=reference, functional_cases=cases)
```

### Editorial
`left_over` panics for 0 and for nothing else, so `size ≡ 0` is the exact condition. With `size ≤ 1`, the call `left_over(9, 1)` could panic as far as the contract says, and `solve` is stuck, although the program would run without a problem.

`solve` returns `items` for a size of 0. That also agrees with the contract: in a clause `items % 0` is `items`. A division is defined for every pair of numbers in the logic, and only the program has to avoid 0.

```rattle
#[total]
pub fn solve(items: u8, size: u8) -> u8
    ensures { result ≡ items % size }
{
    fn left_over(items: u8, size: u8) -> u8
        ensures { result ≡ items % size }
        total_if { ⊤ }
        panics_only_if { size ≡ 0 }
    {
        if size == 0 {
            panic!();
        }
        items % size
    }

    if size == 0 {
        return items;
    }
    left_over(items, size)
}
```

## A type that contains itself
id: recursive_types
minutes: 11
summary: Build a stack from boxes and walk it with a recursive function.
concepts: Box, recursive enums, ownership, recursion

A crate stack is either empty, or a crate on top of another stack. You can write that sentence as a type:

```rattle
#[derive(Drop)]
enum Stack {
    Empty,
    Load(u8, Box<Stack>),
}

fn weight(stack: &Stack) -> u32 {
    match stack {
        Stack::Empty => 0,
        Stack::Load(top, rest) => (*top as u32).saturating_add(weight(rest)),
    }
}

fn lift(stack: Stack) -> Stack {
    match stack {
        Stack::Empty => Stack::Empty,
        Stack::Load(_, rest) => *rest,
    }
}

#[unconfined]
fn main() {
    let bottom = Stack::Load(4, Box::new(Stack::Empty));
    let both = Stack::Load(9, Box::new(bottom));
    println!("{}", weight(&both));
    println!("{}", weight(&lift(both)));
}
```

**Expected output**

```text
13
4
```

**Step by step**

1. A `Stack` can’t directly contain a `Stack`, because its size would have no end. `Box<Stack>` is a pointer to a value on the heap. It always has the same size.
2. `Box::new` moves a value to the heap, and the box owns it. So `both` owns `bottom`, and a chain of boxes has one owner for each crate.
3. `weight` borrows. `top` and `rest` are references into the stack, and the recursive call handles the smaller stack below.
4. `lift` takes the stack. `*rest` moves the inner stack out of its box, and the memory of the box is freed.

**Reference card · Box and recursive types**

| Question | Answer |
|---|---|
| What is it for? | Lists, trees and expressions: values made of smaller values of the same type |
| How do you write it? | `enum Tree { Leaf, Node(u8, Box<Tree>, Box<Tree>) }`, `Box::new(value)`, and `*boxed` to take the value out |
| What must you prove? | Nothing for safety. For `#[total]`, that each call works on something smaller |
| What does a contract see? | The value in the box. A `Box<T>` and its `T` look the same in a clause |
| What differs from Rust? | Without `derive(Drop)` you have to take the whole structure apart yourself. A drop is itself recursive, so a total function also needs a size for it |
| What goes wrong first? | A very long chain: each level is one more open call, and the call stack is finite |

**Take or borrow?** A function that only reads takes `&Stack`. One that changes the shape is often easiest when it takes a `Stack` and returns a new one, like `lift`. Nothing is copied. Only the ownership of the boxes moves.

**Predict** · Could `main` call `weight(&both)` again after `lift(both)`?

<details><summary>Show the reasoning</summary>

No. `lift(both)` takes the stack, so `both` is moved and the compiler refuses to lend it afterward. Keep the result, `let rest = lift(both);`, and ask for its weight.

</details>

## Grow a search tree
id: tree_depth
difficulty: hard
minutes: 24
summary: Insert values into a binary search tree of boxes and measure its depth.
concepts: Box, recursion, binary search tree, ownership

Insert the codes of `data` into a binary search tree, one after the other, and return the depth of the tree. The first code becomes the root. A smaller code goes to the left, a larger one to the right, and a code that is already there changes nothing.

For `[5, 3, 8, 4]` the answer is 3, along 5, 3, 4. For `[1, 2, 3]` it is also 3, because each code goes to the right. An empty slice gives 0.

The type, the loop and `depth` are ready. Complete `insert`. It takes a tree and returns the tree with the code in it.

### Hints
- What should an empty tree become? The arm needs two new boxes.
- In the arm for a node you own `value`, `left` and `right`. Compare `code` with `value`, and build a node again from all three.
- `Tree::Node(value, Box::new(insert(*left, code)), right)` rebuilds the node with a changed left side. Which arms are missing?

### Starter
```rattle
pub fn solve(data: &[u8]) -> u8 {
    #[derive(Drop)]
    enum Tree {
        Leaf,
        Node(u8, Box<Tree>, Box<Tree>),
    }

    fn insert(tree: Tree, code: u8) -> Tree {
        tree
    }

    fn depth(tree: &Tree) -> u8 {
        match tree {
            Tree::Leaf => 0,
            Tree::Node(_, left, right) => depth(left).max(depth(right)).saturating_add(1),
        }
    }

    let mut tree = Tree::Leaf;
    for &code in data {
        tree = insert(tree, code);
    }
    depth(&tree)
}
```

### Solution
```rattle
pub fn solve(data: &[u8]) -> u8 {
    #[derive(Drop)]
    enum Tree {
        Leaf,
        Node(u8, Box<Tree>, Box<Tree>),
    }

    fn insert(tree: Tree, code: u8) -> Tree {
        match tree {
            Tree::Leaf => Tree::Node(code, Box::new(Tree::Leaf), Box::new(Tree::Leaf)),
            Tree::Node(value, left, right) => {
                if code < value {
                    Tree::Node(value, Box::new(insert(*left, code)), right)
                } else if code > value {
                    Tree::Node(value, left, Box::new(insert(*right, code)))
                } else {
                    Tree::Node(value, left, right)
                }
            }
        }
    }

    fn depth(tree: &Tree) -> u8 {
        match tree {
            Tree::Leaf => 0,
            Tree::Node(_, left, right) => depth(left).max(depth(right)).saturating_add(1),
        }
    }

    let mut tree = Tree::Leaf;
    for &code in data {
        tree = insert(tree, code);
    }
    depth(&tree)
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(data):
    depths = {}
    for code in data:
        if code in depths:
            continue
        below = max((c for c in depths if c < code), default=None)
        above = min((c for c in depths if c > code), default=None)
        depths[code] = 1 + max(depths.get(below, 0), depths.get(above, 0))
    return max(depths.values(), default=0)

def cases():
    return [dict(zip(['data'], values)) for values in [
        ([5, 3, 8, 4],),
        ([1, 2, 3],),
        ([],),
        ([7],),
        ([7, 7, 7],),
        ([4, 2, 6, 1, 3, 5, 7],),
        ([9, 1, 8, 2, 7, 3],),
    ]]

def build():
    return Problem(slug="tree_depth", title='Grow a search tree', difficulty="hard",
                   summary='Insert values into a binary search tree of boxes and measure its depth.',
                   params=['data'], reference=reference, functional_cases=cases)
```

### Editorial
`insert` takes the tree apart and puts it together again. The side that doesn’t change moves into the new node as it is, box and all. Only the path down to the new code gets new boxes.

The arm for an equal code has to return the node. Without it the `if` has no value for that case, and the compiler tells you. With `<=` in the first test a repeated code would be inserted again, and `[7, 7, 7]` would give 3.

Sorted input is the worst case: every code goes to the right, and the tree is a list. `BTreeMap` avoids this by keeping its tree balanced.

```rattle
pub fn solve(data: &[u8]) -> u8 {
    #[derive(Drop)]
    enum Tree {
        Leaf,
        Node(u8, Box<Tree>, Box<Tree>),
    }

    fn insert(tree: Tree, code: u8) -> Tree {
        match tree {
            Tree::Leaf => Tree::Node(code, Box::new(Tree::Leaf), Box::new(Tree::Leaf)),
            Tree::Node(value, left, right) => {
                if code < value {
                    Tree::Node(value, Box::new(insert(*left, code)), right)
                } else if code > value {
                    Tree::Node(value, left, Box::new(insert(*right, code)))
                } else {
                    Tree::Node(value, left, right)
                }
            }
        }
    }

    fn depth(tree: &Tree) -> u8 {
        match tree {
            Tree::Leaf => 0,
            Tree::Node(_, left, right) => depth(left).max(depth(right)).saturating_add(1),
        }
    }

    let mut tree = Tree::Leaf;
    for &code in data {
        tree = insert(tree, code);
    }
    depth(&tree)
}
```

## Unsafe code still needs a proof
id: unsafe_contract
minutes: 13
summary: Call unchecked functions and prove what they ask for.
concepts: unsafe, preconditions, unreachable code, get_unchecked

In Rust, `unsafe` marks code whose rules the compiler can’t check. You read the comment above the function, and promise to obey it. If you are wrong, the program has **undefined behavior**: anything may happen, and it may happen somewhere else.

In Rattle an `unsafe fn` states its rules in `requires`, and the checker verifies every call. The word still marks the places where the borrow checker alone isn’t enough.

```rattle
use std::hint::unreachable_unchecked;

ghost { from native.List use get_elem? };

#[total]
unsafe fn last(items: &[u8]) -> u8
    requires { 0 < length items.now }
    ensures { get_elem? items.now (length items.now - 1) ≡ Some result }
{
    unsafe { *items.get_unchecked(items.len() - 1) }
}

#[total]
fn last_or_zero(items: &[u8]) -> u8 {
    if items.len() == 0 { 0 } else { unsafe { last(items) } }
}

#[total]
fn lane(tag: u8) -> char {
    match tag % 3 {
        0 => 'a',
        1 => 'b',
        2 => 'c',
        _ => unsafe { unreachable_unchecked() },
    }
}

#[unconfined]
fn main() {
    println!("{} {} {}", last_or_zero(&[4, 9]), last_or_zero(&[]), lane(14));
}
```

**Expected output**

```text
9 0 c
```

**Step by step**

1. `get_unchecked` reads an element without testing the index. Its contract asks for an index inside the slice. `last` can prove that, because its own `requires` rules out the empty slice.
2. `last` passes the duty on to its callers. `last_or_zero` tests for the empty slice, so in the other branch the length is positive, and the call is proved.
3. A match on a byte needs an arm for every byte. `tag % 3` is never above 2, so the last arm can’t be reached. `unreachable_unchecked` has the contract `requires { ⊥ }`: you may call it only where the known facts contradict each other.
4. `last_or_zero` is an ordinary safe function. Nothing about the unsafe code leaks to its callers.

| In Rust | In Rattle |
|---|---|
| The rules are in a `// SAFETY:` comment | The rules are in `requires` |
| A wrong call compiles | A wrong call is refused, with the values that break it |
| `a[i]` tests the index when it runs, and `get_unchecked` skips that | Neither tests anything when it runs. Both need the same proof |
| `unsafe` can make code faster | `unsafe` says that raw memory or an unchecked rule is involved |

**So why write it at all?** In verified Rattle you rarely need these functions, since a plain `a[i]` costs the same. You meet them in code ported from Rust. The unsafe code that has no safe twin works with raw pointers. The next lesson proves some.

**Predict** · In `lane`, change `tag % 3` to `tag % 4`. What does the checker report?

<details><summary>Show the reasoning</summary>

It can’t prove the call of `unreachable_unchecked`. For a tag such as 3 the remainder is 3, and the last arm is reached. In Rust this version compiles, and the program may do anything for that tag.

</details>

## Guard an unchecked read
id: guarded_read
difficulty: medium
minutes: 12
summary: Find the call that reads past the end and give it a test that is enough.
concepts: unsafe, get_unchecked, bounds, off-by-one errors

Return the reading at `place`, or 0 if the slice has no such place. For `[4, 9]`, place 1 gives 9 and place 2 gives 0.

The starter reads with `get_unchecked`. In Rust it would compile, pass most tests and sometimes read memory that belongs to something else. The checker refuses it. Find out why, and repair the test. Keep `get_unchecked`.

`specs.HasAt readings.now place result` says that `result` is the element at `place`.

### Hints
- Run the starter and look at the values in the message. How do `place` and the length compare?
- A slice of two readings has the places 0 and 1.

### Starter
```rattle
#[total]
pub fn solve(readings: &[u8], place: u8) -> u8
    ensures {
        (place < length readings.now → specs.HasAt readings.now place result)
        × (length readings.now ≤ place → result ≡ 0)
    }
{
    let place = place as usize;
    if place <= readings.len() {
        unsafe { *readings.get_unchecked(place) }
    } else {
        0
    }
}

//@ specs/Lib.antt
from Prim.Native.Nat use ℕ
from native.List use get_elem?
from RattleGenerated.Prelude use Some
from std.List use List
from std.Path use ◌≡◌

abbrev pub HasAt : List ℕ → ℕ → ℕ → Type 0
HasAt items index x = get_elem? items index ≡ Some x
```

### Solution
```rattle
#[total]
pub fn solve(readings: &[u8], place: u8) -> u8
    ensures {
        (place < length readings.now → specs.HasAt readings.now place result)
        × (length readings.now ≤ place → result ≡ 0)
    }
{
    let place = place as usize;
    if place < readings.len() {
        unsafe { *readings.get_unchecked(place) }
    } else {
        0
    }
}

//@ specs/Lib.antt
from Prim.Native.Nat use ℕ
from native.List use get_elem?
from RattleGenerated.Prelude use Some
from std.List use List
from std.Path use ◌≡◌

abbrev pub HasAt : List ℕ → ℕ → ℕ → Type 0
HasAt items index x = get_elem? items index ≡ Some x
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(readings, place):
    return readings[place] if place < len(readings) else 0

def cases():
    return [dict(zip(['readings', 'place'], values)) for values in [
        ([4, 9], 1),
        ([4, 9], 2),
        ([4, 9], 0),
        ([], 0),
        ([7], 255),
        ([0], 0),
    ]]

def build():
    return Problem(slug="guarded_read", title='Guard an unchecked read', difficulty="medium",
                   summary='Find the call that reads past the end and give it a test that is enough.',
                   params=['readings', 'place'], reference=reference, functional_cases=cases)
```

### Editorial
One character decides: with `<=` the place just past the end gets through. This is among the most common security bugs in C and in unsafe Rust. A test finds it only if it tries exactly that place, and even then the program often returns some byte and carries on.

The contract has a rule for each side of the boundary. Together they cover every `place`, so a function that always returned 0 would fail too.

```rattle
#[total]
pub fn solve(readings: &[u8], place: u8) -> u8
    ensures {
        (place < length readings.now → specs.HasAt readings.now place result)
        × (length readings.now ≤ place → result ≡ 0)
    }
{
    let place = place as usize;
    if place < readings.len() {
        unsafe { *readings.get_unchecked(place) }
    } else {
        0
    }
}

//@ specs/Lib.antt
from Prim.Native.Nat use ℕ
from native.List use get_elem?
from RattleGenerated.Prelude use Some
from std.List use List
from std.Path use ◌≡◌

abbrev pub HasAt : List ℕ → ℕ → ℕ → Type 0
HasAt items index x = get_elem? items index ≡ Some x
```
