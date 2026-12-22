---
id: rattle
title: Rattle
publish: upload
langs: rattle
gpu: false
---

Trial.

# 1 · Trial

## A worker that always finishes
id: finite_workers
minutes: 16
summary: Let two workers share a list of jobs, and prove that no worker can hang.
concepts: worker pool, Leveled, total_if, job queue

The third component is a **worker pool**: several threads take jobs from one list until it is empty. Chapter 23 built one with channels, and tests checked it. This one uses locks with levels, and the checker proves two things about each worker: it can’t wait forever for a lock, and it ends.

```rattle
use std::sync::{Leveled, Mutex};

fn work(data: &[u8], next: &Mutex<usize, Leveled>, total: &Mutex<u8, Leveled>)
    requires { specs.InOrder next.now total.now }
    total_if { specs.MayLock next.now this-call.lock_limit }
    panics_only_if { ⊥ }
{
    for _ in 0..data.len() {
        let mut place = next.lock();
        let mine = *place;
        *place = mine.saturating_add(1);
        place.unlock();
        let Some(&job) = data.get(mine) else { return; };
        let mut sum = total.lock();
        *sum = sum.saturating_add(job % 10);
        sum.unlock();
    }
}

#[unconfined]
fn main() {
    let data: &[u8] = &[12, 9, 30, 255, 1];
    let next = Mutex::with_level(0);
    let total = Mutex::with_level(0);
    std::thread::scope(|s| {
        let a = s.spawn(|| work(data, &next, &total));
        let b = s.spawn(|| work(data, &next, &total));
        a.join();
        b.join();
    });
    let sum = total.lock();
    let answer = *sum;
    sum.unlock();
    println!("{}", answer);
}

//@ specs/Lib.antt
mod specs where
from Prim.Native.Nat use ℕ
from std.Option use Option, some
from std.Path use ◌≡◌
pub from Rattle.std.specs use MayLock

abbrev pub InOrder : Option ℕ → Option ℕ → Type 0
InOrder next total = (next ≡ some 1) × (total ≡ some 0)

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.given use main-given
from std.Option use some

abbrev pub main {𝓁} : main-given {𝓁}
main = record {
  with_level-next-ghosts = record { level = some 1 };
  with_level-total-ghosts = record { level = some 0 };
}
```

**Expected output**

```text
17
```

**Step by step**

1. `next` holds the number of the next free job. A worker reads it and raises it by one **while it holds the lock**. So no two workers get the same job.
2. The worker gives the lock back before it works on the job. The other worker can take the next job meanwhile.
3. `total` collects the results. Here a job costs its last digit: 2 + 9 + 0 + 5 + 1 = 17. Either worker may do any job, and the sum is the same.
4. `total_if` promises that `work` ends if its caller may take the lock `next`. The two locks are never held together here. The levels in `InOrder` keep it safe if somebody nests them later.

**Why `for` and not `loop`?** A `loop` that stops when no job is left would do the same work. But why does it end? Because `next` grows, and other threads change `next` too. The contract of a lock says nothing about the value inside, so the checker couldn’t use that reason. `for _ in 0..data.len()` ends whatever is in the lock. No worker needs more passes than there are jobs.

**The proof has a limit.** `main` isn’t total. It waits for the workers with `join`, and a proof that a `join` ends has to be written by hand from start to end. That the sum is 17 isn’t proved either: this needs a proof about data that threads share, which takes far more work. So tests check the result, and the proof covers what tests can hardly find, a worker that hangs.

**Predict** · A worker reads `next`, unlocks, locks again and then writes the raised number. What can go wrong, and does the checker notice?

<details><summary>Show the reasoning</summary>

Both workers can read the same number and do the same job, so a cost is counted twice. The checker accepts it: each lock is released, the order is right and the worker ends. The contract doesn’t promise that each job is done once. Know what your contract leaves out, and test that part.

</details>

**Chapter check** · You proved a codec, a cache and a worker. Each contract leaves something out. Name one gap for each before you go on: the size of the output, the speed of the cache, the sum of the costs.

## Run a pool with three locks
id: locked_pool
difficulty: hard
minutes: 25
summary: Repair a worker that can deadlock and skips a job.
concepts: worker pool, lock levels, total_if, threads

Two workers share a list of jobs. The cost of a job is its last digit. Return two numbers: the sum of all costs, at most 255, and the highest cost. For `[12, 9, 30, 255, 1]` the costs are 2, 9, 0, 5 and 1, so the result is `[17, 9]`. Without jobs it is `[0, 0]`.

The pool has three locks: `next` for the next free job, `total` for the sum and `peak` for the highest cost. A worker updates `total` and `peak` together, so that nobody sees one without the other.

The checker refuses the worker, because it could deadlock. A second mistake shows up only when there is a single job. Repair both, and keep the contract of `work`.

### Hints
- Look at `InOrder`. Which of `total` and `peak` has the higher level?
- With one job, how many passes does the loop make?
- Keep both guards until both values are updated.

### Starter
```rattle
pub fn solve(jobs: &[u8]) -> Vec<u8> {
    use std::sync::{Leveled, Mutex};

    fn work(
        jobs: &[u8],
        next: &Mutex<usize, Leveled>,
        total: &Mutex<u8, Leveled>,
        peak: &Mutex<u8, Leveled>,
    )
        requires { specs.InOrder next.now total.now peak.now }
        total_if { specs.MayLock next.now this-call.lock_limit }
        panics_only_if { ⊥ }
    {
        for _ in 1..jobs.len() {
            let mut place = next.lock();
            let mine = *place;
            *place = mine.saturating_add(1);
            place.unlock();

            let Some(&job) = jobs.get(mine) else {
                return;
            };
            let cost = job % 10;

            let mut top = peak.lock();
            let mut sum = total.lock();
            *sum = sum.saturating_add(cost);
            *top = (*top).max(cost);
            sum.unlock();
            top.unlock();
        }
    }

    let next = Mutex::with_level(0);
    let total = Mutex::with_level(0);
    let peak = Mutex::with_level(0);
    std::thread::scope(|s| {
        let first = s.spawn(|| work(jobs, &next, &total, &peak));
        let second = s.spawn(|| work(jobs, &next, &total, &peak));
        first.join();
        second.join();
    });

    let sum = total.lock();
    let mut out = Vec::new();
    out.push(*sum);
    sum.unlock();
    let top = peak.lock();
    out.push(*top);
    top.unlock();
    out
}

//@ specs/Lib.antt
mod specs where
from Prim.Native.Nat use ℕ
from std.Option use Option, some
from std.Path use ◌≡◌
pub from Rattle.std.specs use MayLock

abbrev pub InOrder : Option ℕ → Option ℕ → Option ℕ → Type 0
InOrder next total peak = (next ≡ some 2) × (total ≡ some 1) × (peak ≡ some 0)

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.given use solve-given
from std.Option use some

abbrev pub solve {𝓁} : solve-given {𝓁}
solve = record {
  with_level-next-ghosts = record { level = some 2 };
  with_level-total-ghosts = record { level = some 1 };
  with_level-peak-ghosts = record { level = some 0 };
}
```

### Solution
```rattle
pub fn solve(jobs: &[u8]) -> Vec<u8> {
    use std::sync::{Leveled, Mutex};

    fn work(
        jobs: &[u8],
        next: &Mutex<usize, Leveled>,
        total: &Mutex<u8, Leveled>,
        peak: &Mutex<u8, Leveled>,
    )
        requires { specs.InOrder next.now total.now peak.now }
        total_if { specs.MayLock next.now this-call.lock_limit }
        panics_only_if { ⊥ }
    {
        for _ in 0..jobs.len() {
            let mut place = next.lock();
            let mine = *place;
            *place = mine.saturating_add(1);
            place.unlock();

            let Some(&job) = jobs.get(mine) else {
                return;
            };
            let cost = job % 10;

            let mut sum = total.lock();
            let mut top = peak.lock();
            *sum = sum.saturating_add(cost);
            *top = (*top).max(cost);
            top.unlock();
            sum.unlock();
        }
    }

    let next = Mutex::with_level(0);
    let total = Mutex::with_level(0);
    let peak = Mutex::with_level(0);
    std::thread::scope(|s| {
        let first = s.spawn(|| work(jobs, &next, &total, &peak));
        let second = s.spawn(|| work(jobs, &next, &total, &peak));
        first.join();
        second.join();
    });

    let sum = total.lock();
    let mut out = Vec::new();
    out.push(*sum);
    sum.unlock();
    let top = peak.lock();
    out.push(*top);
    top.unlock();
    out
}

//@ specs/Lib.antt
mod specs where
from Prim.Native.Nat use ℕ
from std.Option use Option, some
from std.Path use ◌≡◌
pub from Rattle.std.specs use MayLock

abbrev pub InOrder : Option ℕ → Option ℕ → Option ℕ → Type 0
InOrder next total peak = (next ≡ some 2) × (total ≡ some 1) × (peak ≡ some 0)

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.given use solve-given
from std.Option use some

abbrev pub solve {𝓁} : solve-given {𝓁}
solve = record {
  with_level-next-ghosts = record { level = some 2 };
  with_level-total-ghosts = record { level = some 1 };
  with_level-peak-ghosts = record { level = some 0 };
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(jobs):
    costs = [job % 10 for job in jobs]
    return [min(255, sum(costs)), max(costs, default=0)]

def cases():
    return [dict(zip(['jobs'], values)) for values in [
        ([12, 9, 30, 255, 1],),
        ([],),
        ([7],),
        ([10, 20],),
        ([9] * 40,),
        (list(range(256)),),
    ]]

def build():
    return Problem(slug="locked_pool", title='Run a pool with three locks', difficulty="hard",
                   summary='Repair a worker that can deadlock and skips a job.',
                   params=['jobs'], reference=reference, functional_cases=cases)
```

### Editorial
The worker took `peak` at level 0 and then asked for `total` at level 1. If another function took them in the opposite order, both could wait forever. Here every worker used the same wrong order, so this program would never have hung. The checker refuses it anyway, because the order has to be right for all code that uses the locks.

The loop started at 1, so each worker made one pass too few. With two workers and several jobs, the other worker often picked up the rest, and the mistake stayed hidden. One job shows it every time.

The sum doesn’t depend on which worker does which job, and neither does the maximum. That is why the result is the same in each run. If the order mattered, you would store each result under the number of its job.

```rattle
pub fn solve(jobs: &[u8]) -> Vec<u8> {
    use std::sync::{Leveled, Mutex};

    fn work(
        jobs: &[u8],
        next: &Mutex<usize, Leveled>,
        total: &Mutex<u8, Leveled>,
        peak: &Mutex<u8, Leveled>,
    )
        requires { specs.InOrder next.now total.now peak.now }
        total_if { specs.MayLock next.now this-call.lock_limit }
        panics_only_if { ⊥ }
    {
        for _ in 0..jobs.len() {
            let mut place = next.lock();
            let mine = *place;
            *place = mine.saturating_add(1);
            place.unlock();

            let Some(&job) = jobs.get(mine) else {
                return;
            };
            let cost = job % 10;

            let mut sum = total.lock();
            let mut top = peak.lock();
            *sum = sum.saturating_add(cost);
            *top = (*top).max(cost);
            top.unlock();
            sum.unlock();
        }
    }

    let next = Mutex::with_level(0);
    let total = Mutex::with_level(0);
    let peak = Mutex::with_level(0);
    std::thread::scope(|s| {
        let first = s.spawn(|| work(jobs, &next, &total, &peak));
        let second = s.spawn(|| work(jobs, &next, &total, &peak));
        first.join();
        second.join();
    });

    let sum = total.lock();
    let mut out = Vec::new();
    out.push(*sum);
    sum.unlock();
    let top = peak.lock();
    out.push(*top);
    top.unlock();
    out
}

//@ specs/Lib.antt
mod specs where
from Prim.Native.Nat use ℕ
from std.Option use Option, some
from std.Path use ◌≡◌
pub from Rattle.std.specs use MayLock

abbrev pub InOrder : Option ℕ → Option ℕ → Option ℕ → Type 0
InOrder next total peak = (next ≡ some 2) × (total ≡ some 1) × (peak ≡ some 0)

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.given use solve-given
from std.Option use some

abbrev pub solve {𝓁} : solve-given {𝓁}
solve = record {
  with_level-next-ghosts = record { level = some 2 };
  with_level-total-ghosts = record { level = some 1 };
  with_level-peak-ghosts = record { level = some 0 };
}
```
