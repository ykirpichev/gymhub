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
    total_if { specs.InOrder yard.now dock.now this-call.lock_limit }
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
mod specs {𝓁} where
from Prim.Native.Nat use ℕ
from std.Option use Option, some
from std.Path use ◌≡◌
pub from Rattle.std.specs use MayLock

abbrev pub InOrder : Option ℕ → Option ℕ → ℕ → Type 0
InOrder yard dock limit = (yard ≡ some 1) × (dock ≡ some 0) × MayLock yard limit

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
2. `total_if` says when `move_one` is sure to end: the levels are as planned, and the caller holds no lock at level 1 or below. `MayLock` says that for one lock.
3. `yard.lock()` is allowed first. While the yard is held, only locks below level 1 may follow, and the dock has level 0.
4. Each guard has to be given back, with `unlock` or at the end of its scope. The checker proves that as well, since a lock that is never released blocks everyone else.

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

### Hints
- Which level has each lock? Look at `Invariants.antt`. Which one has to come first?
- The checker complains about one call of `lock`. Which guard is already held there?
- The order in which you change the counts doesn’t matter. Only the order of the locks does.

### Starter
```rattle
pub fn solve(yard: u8, dock: u8) -> u8 {
    fn load(
        yard: &std::sync::Mutex<u8, std::sync::Leveled>,
        dock: &std::sync::Mutex<u8, std::sync::Leveled>,
    )
        total_if { specs.InOrder yard.now dock.now this-call.lock_limit }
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
        total_if { specs.InOrder yard.now dock.now this-call.lock_limit }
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
mod specs {𝓁} where
from Prim.Native.Nat use ℕ
from std.Option use Option, some
from std.Path use ◌≡◌
pub from Rattle.std.specs use MayLock

abbrev pub InOrder : Option ℕ → Option ℕ → ℕ → Type 0
InOrder yard dock limit = (yard ≡ some 1) × (dock ≡ some 0) × MayLock yard limit

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.given use solve-given
from std.Option use some

abbrev pub solve {𝓁} : solve-given {𝓁}
solve = record {
  with_level-yard_count-ghosts = record { level = some 1 };
  with_level-dock_count-ghosts = record { level = some 0 };
}
```

### Solution
```rattle
pub fn solve(yard: u8, dock: u8) -> u8 {
    fn load(
        yard: &std::sync::Mutex<u8, std::sync::Leveled>,
        dock: &std::sync::Mutex<u8, std::sync::Leveled>,
    )
        total_if { specs.InOrder yard.now dock.now this-call.lock_limit }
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
        total_if { specs.InOrder yard.now dock.now this-call.lock_limit }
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
mod specs {𝓁} where
from Prim.Native.Nat use ℕ
from std.Option use Option, some
from std.Path use ◌≡◌
pub from Rattle.std.specs use MayLock

abbrev pub InOrder : Option ℕ → Option ℕ → ℕ → Type 0
InOrder yard dock limit = (yard ≡ some 1) × (dock ≡ some 0) × MayLock yard limit

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.given use solve-given
from std.Option use some

abbrev pub solve {𝓁} : solve-given {𝓁}
solve = record {
  with_level-yard_count-ghosts = record { level = some 1 };
  with_level-dock_count-ghosts = record { level = some 0 };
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

The tests pass with the starter too, since `solve` runs in one thread. Only the proof finds this mistake every time.

```rattle
pub fn solve(yard: u8, dock: u8) -> u8 {
    fn load(
        yard: &std::sync::Mutex<u8, std::sync::Leveled>,
        dock: &std::sync::Mutex<u8, std::sync::Leveled>,
    )
        total_if { specs.InOrder yard.now dock.now this-call.lock_limit }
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
        total_if { specs.InOrder yard.now dock.now this-call.lock_limit }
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
mod specs {𝓁} where
from Prim.Native.Nat use ℕ
from std.Option use Option, some
from std.Path use ◌≡◌
pub from Rattle.std.specs use MayLock

abbrev pub InOrder : Option ℕ → Option ℕ → ℕ → Type 0
InOrder yard dock limit = (yard ≡ some 1) × (dock ≡ some 0) × MayLock yard limit

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.given use solve-given
from std.Option use some

abbrev pub solve {𝓁} : solve-given {𝓁}
solve = record {
  with_level-yard_count-ghosts = record { level = some 1 };
  with_level-dock_count-ghosts = record { level = some 0 };
}
```
