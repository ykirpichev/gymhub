---
id: rattle
title: Rattle
publish: upload
langs: rattle
gpu: false
---

Trial.

# 1 · Trial

## Rule out a deadlock
id: lock_levels
minutes: 14
summary: Give each lock a level and let the checker prove that nobody waits forever.
concepts: deadlock, Leveled, lock order, total_if

Thread A holds the lock of the yard and waits for the dock. Thread B holds the dock and waits for the yard. Neither can go on. This is a **deadlock**, and tests rarely find one, because both threads have to be in the wrong place at the same moment.

The classic cure is an order: everybody takes the locks in the same order. In Rattle the order can be part of the proof. Each lock gets a number, its **level**, and a thread takes locks from the highest level to the lowest.

```rattle
use std::sync::{Leveled, Mutex};

fn move_one(yard: &Mutex<u8, Leveled>, dock: &Mutex<u8, Leveled>)
    requires { specs.InOrder yard.now dock.now }
    total_if { specs.MayLock yard.now this-call.lock_limit }
    panics_only_if { ⊥ }
{
    let mut from = yard.lock();
    let mut to = dock.lock();
    if *from > 0 && *to < 255 {
        *from = *from - 1;
        *to = *to + 1;
    }
    to.unlock();
    from.unlock();
}

fn count(place: &Mutex<u8, Leveled>) -> u8 {
    let guard = place.lock();
    *guard
}

#[unconfined]
fn main() {
    let yard = Mutex::with_level(9);
    let dock = Mutex::with_level(0);
    std::thread::scope(|s| {
        let left = s.spawn(|| move_one(&yard, &dock));
        let right = s.spawn(|| move_one(&yard, &dock));
        left.join();
        right.join();
    });
    println!("{} {}", count(&yard), count(&dock));
}

//@ specs/Lib.antt
mod specs where
from Prim.Native.Nat use ℕ
from std.Option use Option, some
from std.Path use ◌≡◌
pub from Rattle.std.specs use MayLock

abbrev pub InOrder : Option ℕ → Option ℕ → Type 0
InOrder yard dock = (yard ≡ some 1) × (dock ≡ some 0)

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.given use main-given
from std.Option use some

abbrev pub main {𝓁} : main-given {𝓁}
main = record {
  with_level-yard-ghosts = record { level = some 1 };
  with_level-dock-ghosts = record { level = some 0 };
}
```

**Expected output**

```text
7 2
```

**Step by step**

1. `Mutex<u8, Leveled>` is a lock that has a level. The program never sees the number. It exists only in the proof, and `Invariants.antt` gives 1 to the yard and 0 to the dock.
2. `requires` states the order: the yard has level 1 and the dock level 0. `total_if` says when `move_one` is sure to end: when its caller may still take the yard, so it holds no lock at level 1 or below.
3. `yard.lock()` is allowed first. While the yard is held, only locks below level 1 may follow, and the dock has level 0.
4. Each guard gives its lock back, with `unlock` or at the end of its scope. A total function has to do that, since a lock that is never released blocks everyone else.

**Swap the first two lines.** With the dock first, the checker refuses the lock of the yard: “to rule out deadlock, a thread takes locks in order of falling level”. A second `yard.lock()` while the first guard is open fails in the same way. A thread that waits for itself is the shortest deadlock.

**What is proved here?** That `move_one` ends, if the system lets every thread run now and then. `main` prints, so it isn’t total, and the whole program has no such proof. A program with a total `main` would. A plain `Mutex` needs no levels, and its `lock` promises nothing about an end.

**Predict** · Two functions lock the yard and the dock in opposite orders. Can you choose levels so that both are total?

<details><summary>Show the reasoning</summary>

No. The first needs the yard above the dock, and the second needs the dock above the yard. No numbers do both. That is exactly the situation in which two threads can block each other.

</details>

## Bring two locks into order
id: lock_order
difficulty: hard
minutes: 18
summary: Repair a function that could deadlock with its neighbor.
concepts: deadlock, lock levels, total_if

A yard and a dock each have a count behind a lock. `load` moves as many crates as possible from the yard to the dock, which holds at most 255. `send_back` then returns one crate from the dock to the yard, if the dock has one and the yard has room. `solve` calls both and returns the count of the dock.

With 9 in the yard and 3 on the dock, the answer is 11: the dock goes to 12, and one crate goes back.

Both functions promise to end, and one of them can’t keep the promise. Two threads that run `load` and `send_back` at the same time could wait for each other forever. Repair it, and keep both locks and both contracts.

The levels stand at the end of the file. `λ _.` means that they don’t depend on the arguments of `solve`.

### Hints
- Which level has each lock? Look at `InOrder`. Which lock has to come first?
- The checker complains about one call of `lock`. Which guard is already held there?
- The order in which you change the counts doesn’t matter. Only the order of the locks does.

### Starter
```rattle
pub fn solve(yard: u8, dock: u8) -> u8 {
    fn load(
        yard: &std::sync::Mutex<u8, std::sync::Leveled>,
        dock: &std::sync::Mutex<u8, std::sync::Leveled>,
    )
        requires { specs.InOrder yard.now dock.now }
        total_if { specs.MayLock yard.now this-call.lock_limit }
        panics_only_if { ⊥ }
    {
        let mut from = yard.lock();
        let mut to = dock.lock();
        let moved = (*from).min(255 - *to);
        *from = *from - moved;
        *to = *to + moved;
        to.unlock();
        from.unlock();
    }

    fn send_back(
        yard: &std::sync::Mutex<u8, std::sync::Leveled>,
        dock: &std::sync::Mutex<u8, std::sync::Leveled>,
    )
        requires { specs.InOrder yard.now dock.now }
        total_if { specs.MayLock yard.now this-call.lock_limit }
        panics_only_if { ⊥ }
    {
        let mut from = dock.lock();
        let mut to = yard.lock();
        if *from > 0 && *to < 255 {
            *from = *from - 1;
            *to = *to + 1;
        }
        to.unlock();
        from.unlock();
    }

    let yard_count = std::sync::Mutex::with_level(yard);
    let dock_count = std::sync::Mutex::with_level(dock);
    load(&yard_count, &dock_count);
    send_back(&yard_count, &dock_count);
    let guard = dock_count.lock();
    *guard
}

//@ specs/Lib.antt
mod specs where
from Prim.Native.Nat use ℕ
from std.Option use Option, some
from std.Path use ◌≡◌
pub from Rattle.std.specs use MayLock

abbrev pub InOrder : Option ℕ → Option ℕ → Type 0
InOrder yard dock = (yard ≡ some 1) × (dock ≡ some 0)

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.given use solve-given
from std.Option use some

abbrev pub solve {𝓁} : solve-given {𝓁}
solve = record {
  with_level-yard_count-ghosts = λ _. record { level = some 1 };
  with_level-dock_count-ghosts = λ _. record { level = some 0 };
}
```

### Solution
```rattle
pub fn solve(yard: u8, dock: u8) -> u8 {
    fn load(
        yard: &std::sync::Mutex<u8, std::sync::Leveled>,
        dock: &std::sync::Mutex<u8, std::sync::Leveled>,
    )
        requires { specs.InOrder yard.now dock.now }
        total_if { specs.MayLock yard.now this-call.lock_limit }
        panics_only_if { ⊥ }
    {
        let mut from = yard.lock();
        let mut to = dock.lock();
        let moved = (*from).min(255 - *to);
        *from = *from - moved;
        *to = *to + moved;
        to.unlock();
        from.unlock();
    }

    fn send_back(
        yard: &std::sync::Mutex<u8, std::sync::Leveled>,
        dock: &std::sync::Mutex<u8, std::sync::Leveled>,
    )
        requires { specs.InOrder yard.now dock.now }
        total_if { specs.MayLock yard.now this-call.lock_limit }
        panics_only_if { ⊥ }
    {
        let mut to = yard.lock();
        let mut from = dock.lock();
        if *from > 0 && *to < 255 {
            *from = *from - 1;
            *to = *to + 1;
        }
        from.unlock();
        to.unlock();
    }

    let yard_count = std::sync::Mutex::with_level(yard);
    let dock_count = std::sync::Mutex::with_level(dock);
    load(&yard_count, &dock_count);
    send_back(&yard_count, &dock_count);
    let guard = dock_count.lock();
    *guard
}

//@ specs/Lib.antt
mod specs where
from Prim.Native.Nat use ℕ
from std.Option use Option, some
from std.Path use ◌≡◌
pub from Rattle.std.specs use MayLock

abbrev pub InOrder : Option ℕ → Option ℕ → Type 0
InOrder yard dock = (yard ≡ some 1) × (dock ≡ some 0)

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.given use solve-given
from std.Option use some

abbrev pub solve {𝓁} : solve-given {𝓁}
solve = record {
  with_level-yard_count-ghosts = λ _. record { level = some 1 };
  with_level-dock_count-ghosts = λ _. record { level = some 0 };
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(yard, dock):
    moved = min(yard, 255 - dock)
    yard, dock = yard - moved, dock + moved
    return dock - 1 if dock > 0 and yard < 255 else dock

def cases():
    return [dict(zip(['yard', 'dock'], values)) for values in [
        (9, 3),
        (0, 0),
        (0, 5),
        (255, 0),
        (255, 255),
        (200, 100),
        (1, 254),
    ]]

def build():
    return Problem(slug="lock_order", title='Bring two locks into order', difficulty="hard",
                   summary='Repair a function that could deadlock with its neighbor.',
                   params=['yard', 'dock'], reference=reference, functional_cases=cases)
```

### Editorial
`send_back` started with the dock, because that is where the crate comes from. The direction of the crate has nothing to do with the order of the locks. Take the yard first in both functions, and no two threads can wait for each other in a circle.

Changing the levels doesn’t help: then `load` would be the one in the wrong order. The checker accepts the program only if one order fits all.

No test of `solve` could show the mistake, since it runs in one thread and gives the right answer. The proof finds it every time.

```rattle
pub fn solve(yard: u8, dock: u8) -> u8 {
    fn load(
        yard: &std::sync::Mutex<u8, std::sync::Leveled>,
        dock: &std::sync::Mutex<u8, std::sync::Leveled>,
    )
        requires { specs.InOrder yard.now dock.now }
        total_if { specs.MayLock yard.now this-call.lock_limit }
        panics_only_if { ⊥ }
    {
        let mut from = yard.lock();
        let mut to = dock.lock();
        let moved = (*from).min(255 - *to);
        *from = *from - moved;
        *to = *to + moved;
        to.unlock();
        from.unlock();
    }

    fn send_back(
        yard: &std::sync::Mutex<u8, std::sync::Leveled>,
        dock: &std::sync::Mutex<u8, std::sync::Leveled>,
    )
        requires { specs.InOrder yard.now dock.now }
        total_if { specs.MayLock yard.now this-call.lock_limit }
        panics_only_if { ⊥ }
    {
        let mut to = yard.lock();
        let mut from = dock.lock();
        if *from > 0 && *to < 255 {
            *from = *from - 1;
            *to = *to + 1;
        }
        from.unlock();
        to.unlock();
    }

    let yard_count = std::sync::Mutex::with_level(yard);
    let dock_count = std::sync::Mutex::with_level(dock);
    load(&yard_count, &dock_count);
    send_back(&yard_count, &dock_count);
    let guard = dock_count.lock();
    *guard
}

//@ specs/Lib.antt
mod specs where
from Prim.Native.Nat use ℕ
from std.Option use Option, some
from std.Path use ◌≡◌
pub from Rattle.std.specs use MayLock

abbrev pub InOrder : Option ℕ → Option ℕ → Type 0
InOrder yard dock = (yard ≡ some 1) × (dock ≡ some 0)

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.given use solve-given
from std.Option use some

abbrev pub solve {𝓁} : solve-given {𝓁}
solve = record {
  with_level-yard_count-ghosts = λ _. record { level = some 1 };
  with_level-dock_count-ghosts = λ _. record { level = some 0 };
}
```

## Choose the behavior at run time
id: trait_objects
minutes: 10
summary: Keep values of different types in one list and call them through a trait.
concepts: dyn, trait objects, static and dynamic dispatch

A generic function such as `charge<R: Rate>` works with one type in each call, and the compiler knows which. Sometimes you know the type only when the program runs: a price list with a flat fee, a fee for each kilo, and whatever the customer adds next year. A **trait object**, `&dyn Rate` or `Box<dyn Rate>`, stands for a value of any type that has the trait.

```rattle
trait Rate {
    fn charge(&self, weight: u8) -> u16;
}

#[derive(Drop)]
struct Flat(u8);

#[derive(Drop)]
struct PerKilo(u8);

impl Rate for Flat {
    fn charge(&self, _weight: u8) -> u16 {
        self.0 as u16
    }
}

impl Rate for PerKilo {
    fn charge(&self, weight: u8) -> u16 {
        (self.0 as u16).saturating_mul(weight as u16)
    }
}

fn total(rates: &[&dyn Rate], weight: u8) -> u16 {
    let mut sum: u16 = 0;
    for rate in rates {
        sum = sum.saturating_add(rate.charge(weight));
    }
    sum
}

#[unconfined]
fn main() {
    let fee = Flat(5);
    let freight = PerKilo(2);
    println!("{}", total(&[&fee, &freight], 4));
}
```

**Expected output**

```text
13
```

**Step by step**

1. `Flat` and `PerKilo` are different types. As `&dyn Rate` both have the same type, so they fit in one slice.
2. A `&dyn Rate` is two pointers: one to the value and one to a table with the functions of its type. `rate.charge(weight)` looks the function up in that table.
3. The first rate gives 5 and the second 2 × 4. The sum is 13.

| | `fn f<R: Rate>(r: &R)` | `fn f(r: &dyn Rate)` |
|---|---|---|
| The type is known | When the program is compiled | When it runs |
| A call | Goes straight to the function | Goes through a table |
| One list | Holds one type | Holds any mix of types |
| The compiler makes | One copy of `f` for each type | One copy |
| A caller’s proof can use | The clauses of the trait, and those of a known impl | Only the clauses of the trait |

**A proof sees the trait, not the type.** Behind a `dyn` any impl may hide, even one that is written later. What every impl promises has to stand in the trait itself, as in the last lesson.

**Own the objects.** Use `Box<dyn Rate>` when a list should own its values, for example `Vec<Box<dyn Rate>>`. A value whose type has to be dropped needs `dyn Rate + Drop`.

**Predict** · You add a third type with an impl of `Rate`. Which lines of `total` change?

<details><summary>Show the reasoning</summary>

None. `total` knows only the trait. That is the reason to use a trait object. With an `enum` of all rates you would add a variant and an arm to each `match`, and the compiler would show you every place to look at. Choose `dyn` for an open list of types, and an `enum` for a closed one.

</details>

## Run readings through a chain of rules
id: rule_chain
difficulty: medium
minutes: 16
summary: Add a rule to a list of trait objects and put the rules in the right order.
concepts: trait objects, impl blocks, order of operations

Each reading passes through a list of rules, one after the other. First `Halve` divides it by two. Then `Cap` cuts it down to the limit. Return the sum of the results, at most 255.

For `[30, 8, 5]` and limit 10 the readings become 10, 4 and 2, and the answer is 16.

In the starter `Halve` returns its input, and the list runs the rules in the wrong order. Repair both. Keep the list of `&dyn Rule` and the loop.

### Hints
- What does `Halve` return for 5? Division of whole numbers drops the fraction.
- Try 30 with limit 10 in both orders. Which order gives 5, and which gives 10?

### Starter
```rattle
pub fn solve(data: &[u8], limit: u8) -> u8 {
    trait Rule {
        fn apply(&self, value: u8) -> u8;
    }

    #[derive(Drop)]
    struct Halve;

    #[derive(Drop)]
    struct Cap(u8);

    impl Rule for Halve {
        fn apply(&self, value: u8) -> u8 {
            value
        }
    }

    impl Rule for Cap {
        fn apply(&self, value: u8) -> u8 {
            value.min(self.0)
        }
    }

    let halve = Halve;
    let cap = Cap(limit);
    let rules: &[&dyn Rule] = &[&cap, &halve];
    let mut sum = 0u8;
    for &reading in data {
        let mut value = reading;
        for rule in rules {
            value = rule.apply(value);
        }
        sum = sum.saturating_add(value);
    }
    sum
}
```

### Solution
```rattle
pub fn solve(data: &[u8], limit: u8) -> u8 {
    trait Rule {
        fn apply(&self, value: u8) -> u8;
    }

    #[derive(Drop)]
    struct Halve;

    #[derive(Drop)]
    struct Cap(u8);

    impl Rule for Halve {
        fn apply(&self, value: u8) -> u8 {
            value / 2
        }
    }

    impl Rule for Cap {
        fn apply(&self, value: u8) -> u8 {
            value.min(self.0)
        }
    }

    let halve = Halve;
    let cap = Cap(limit);
    let rules: &[&dyn Rule] = &[&halve, &cap];
    let mut sum = 0u8;
    for &reading in data {
        let mut value = reading;
        for rule in rules {
            value = rule.apply(value);
        }
        sum = sum.saturating_add(value);
    }
    sum
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(data, limit):
    return min(255, sum(min(value // 2, limit) for value in data))

def cases():
    return [dict(zip(['data', 'limit'], values)) for values in [
        ([30, 8, 5], 10),
        ([], 10),
        ([255], 255),
        ([255, 255, 255], 200),
        ([9, 9], 0),
        ([1, 1, 1], 5),
        ([20], 10),
    ]]

def build():
    return Problem(slug="rule_chain", title='Run readings through a chain of rules', difficulty="medium",
                   summary='Add a rule to a list of trait objects and put the rules in the right order.',
                   params=['data', 'limit'], reference=reference, functional_cases=cases)
```

### Editorial
Both orders run without an error, and only one gives the right numbers. For 30 and limit 10, halving first gives 15 and then 10. Capping first gives 10 and then 5.

The loop doesn’t know which rules there are. A new rule is a type, an impl and one more entry in the list. The price is that the order is now data, and the compiler can’t tell you when it’s wrong. If the order matters to you, put it into a contract or a test.

```rattle
pub fn solve(data: &[u8], limit: u8) -> u8 {
    trait Rule {
        fn apply(&self, value: u8) -> u8;
    }

    #[derive(Drop)]
    struct Halve;

    #[derive(Drop)]
    struct Cap(u8);

    impl Rule for Halve {
        fn apply(&self, value: u8) -> u8 {
            value / 2
        }
    }

    impl Rule for Cap {
        fn apply(&self, value: u8) -> u8 {
            value.min(self.0)
        }
    }

    let halve = Halve;
    let cap = Cap(limit);
    let rules: &[&dyn Rule] = &[&halve, &cap];
    let mut sum = 0u8;
    for &reading in data {
        let mut value = reading;
        for rule in rules {
            value = rule.apply(value);
        }
        sum = sum.saturating_add(value);
    }
    sum
}
```
