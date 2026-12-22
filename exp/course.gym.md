---
id: rattle
title: Rattle
publish: upload
langs: rattle
gpu: false
---

Trial.

# 1 · Trial

## Claims and what counts as a proof
id: antt_claims
minutes: 16
summary: Read a claim as a shape and build a proof that fits it.
concepts: AnTT, propositions, pairs, alternatives, implication, tactics

So far the default tactic proved your goals. Tactics give up on harder ones, and then you need the language underneath. AnTT has one idea to learn: **a claim is a type, and a proof is a value of that type.** A proof is checked the way a program’s types are.

The shape of the claim tells you what the proof looks like.

| Claim | Read it as | A proof is | You use it by |
|---|---|---|---|
| `P × Q` | `P` and `Q` | A pair, `(p, q)` | `h.0` and `h.1` |
| `P ⊎ Q` | `P` or `Q` | `inl p` or `inr q` | `elim h [ inl p ↦ .. \| inr q ↦ .. ]` |
| `P → Q` | If `P` then `Q` | A function, `λ p. ..` | Calling it: `h p` |
| `(n : ℕ) → P n` | `P` holds for every `n` | A function of `n` | Calling it: `h 7` |
| `(n : ℕ) × P n` | Some `n` has `P` | The number and its proof, `(7, p)` | `h.0` and `h.1` |
| `a ≡ b` | They are equal | `refl`, if both sides compute to the same value | Rewriting, or a tactic |
| `⊥` | False | Nothing | `absurd h` proves anything |

The table is the whole logic. In the next program the last part, below `//@ proofs/Lib.antt`, is a file of AnTT.

```rattle
#[total]
fn split_even(total: u8) -> (u8, u8)
    ensures all { result.0 + result.1 ≡ total }
    ensures close { (result.0 ≡ result.1) ⊎ (result.0 ≡ result.1 + 1) }
{
    let small = total / 2;
    (total - small, small)
}

#[unconfined]
fn main() {
    println!("{:?} {:?}", split_even(9), split_even(4));
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌-◌, ◌≡◌, ◌≤◌, ◌<◌, ◌⊎◌, inl, inr, refl
pub from Rattle.core.specs.Lemmas.Auto use auto as default_tactic

-- "And": give both halves.
both : (a : ℕ) → a ≤ 3 → (a < 4) × (a ≤ 10)
both a small = (omega, omega)

-- "Or": choose a side and prove it.
either : (a : ℕ) → (a ≡ a) ⊎ (a ≡ 7)
either a = inl refl

-- "If": take the proof apart and build a new one.
swap : (a b : ℕ) → (a ≡ b) ⊎ (a < b) → (a < b) ⊎ (a ≡ b)
swap a b known = elim known [ inl same ↦ inr same | inr less ↦ inl less ]

-- "For some": name the number.
halfway : (a : ℕ) → a ≤ 8 → (b : ℕ) × (a + b ≡ 8)
halfway a small = (8 - a, omega)
```

**Expected output**

```text
(5, 4) (2, 2)
```

**Step by step**

1. `both a small` takes a number and a proof that it is at most 3. The result is a pair, and the tactic `omega` proves each half by arithmetic.
2. `either` picks the left side with `inl`. The left claim `a ≡ a` has the same thing on both sides, so `refl` proves it.
3. `swap` gets a proof of an “or” and doesn’t know which side holds. `elim` covers both, like a `match`.
4. `halfway` proves that a number exists by giving it, `8 - a`, with a proof that it fits.

None of these four lemmas is needed for `split_even`. They are there to read and to change. The checker rejects the file if any of them is wrong.

**How to write AnTT.** Comments start with `--`. A function call has no parentheses or commas: `swap a b known`. Put spaces around every operator, since `a+b` is one name. Each name you use must be imported, even `ℕ` and `≡`.

**Two tactics to begin with.** `omega` proves facts about adding, subtracting and comparing numbers, and about division by a constant. `grind` also combines equations, cases and lemmas that you list, as in `grind (swap a b h)`. A `?` in place of a proof stops the checker and prints what is wanted there.

**Predict** · Which proof fits `(3 < 5) × ((2 ≡ 2) ⊎ (2 ≡ 3))`: `(omega, refl)` or `(omega, inl refl)`?

<details><summary>Show the reasoning</summary>

The second. The right half is an “or”, so its proof has to say which side it proves. A bare `refl` proves an equation and isn’t a proof of an “or”.

</details>

## Prove a fair split
id: fair_split_proof
difficulty: medium
minutes: 16
summary: Build the proof of an “and” that contains an “or”.
concepts: pairs, inl, inr, elim, omega

Split `total` crates between two trucks as evenly as possible, and return the smaller load. For 9 return 4.

The body is done. The contract says two things: the result isn’t larger than the total, and the rest is the same load or one more. Here no default tactic covers `solve`. Replace the `?` with a proof.

`known.args.total` is the total inside the proof. Decide first whether it is even or odd:

```
let cases : (known.args.total % 2 ≡ 0) ⊎ (known.args.total % 2 ≡ 1) = omega in ..
```

Then finish each case with a pair.

### Hints
- What is the outermost shape of the contract? Your proof starts with the same shape in both cases.
- After the `let`, write `elim cases [ inl even ↦ ? | inr odd ↦ ? ]` and run it to see both goals.
- The right half of the pair is an “or”. Choose `inl omega` for one case and `inr omega` for the other.

### Starter
```rattle
#[total]
pub fn solve(total: u8) -> u8
    ensures { (result ≤ total) × ((total ≡ result + result) ⊎ (total ≡ result + result + 1)) }
{
    total / 2
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌%◌, ◌≡◌, ◌⊎◌, inl, inr, refl
use Rattle.dock.crate.needs as needs
pub from Rattle.core.specs.Lemmas.Auto use auto as main-default_tactic

pub solve {𝓁} : needs.solve-needs {𝓁}
solve = record {
  returns = λ known. ?;
}
```

### Solution
```rattle
#[total]
pub fn solve(total: u8) -> u8
    ensures { (result ≤ total) × ((total ≡ result + result) ⊎ (total ≡ result + result + 1)) }
{
    total / 2
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌%◌, ◌≡◌, ◌⊎◌, inl, inr, refl
use Rattle.dock.crate.needs as needs
pub from Rattle.core.specs.Lemmas.Auto use auto as main-default_tactic

pub solve {𝓁} : needs.solve-needs {𝓁}
solve = record {
  returns = λ known.
    let cases : (known.args.total % 2 ≡ 0) ⊎ (known.args.total % 2 ≡ 1) = omega in
    elim cases [
      | inl even ↦ (omega, inl omega)
      | inr odd ↦ (omega, inr omega)
    ];
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(total):
    return total // 2

def cases():
    return [dict(zip(['total'], values)) for values in [
        (9,),
        (8,),
        (0,),
        (1,),
        (255,),
        (254,),
    ]]

def build():
    return Problem(slug="fair_split_proof", title='Prove a fair split', difficulty="medium",
                   summary='Build the proof of an “and” that contains an “or”.',
                   params=['total'], reference=reference, functional_cases=cases)
```

### Editorial
The proof follows the claim. Outside is a pair, and inside its second half you choose a side. You can’t choose before you know whether the total is even, so the case split comes first.

`grind` can prove the whole goal in one step. Try it after you have your own proof. The proof by hand shows what such a tactic has to find, and you will need these shapes when it doesn’t find them.

```rattle
#[total]
pub fn solve(total: u8) -> u8
    ensures { (result ≤ total) × ((total ≡ result + result) ⊎ (total ≡ result + result + 1)) }
{
    total / 2
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌%◌, ◌≡◌, ◌⊎◌, inl, inr, refl
use Rattle.dock.crate.needs as needs
pub from Rattle.core.specs.Lemmas.Auto use auto as main-default_tactic

pub solve {𝓁} : needs.solve-needs {𝓁}
solve = record {
  returns = λ known.
    let cases : (known.args.total % 2 ≡ 0) ⊎ (known.args.total % 2 ≡ 1) = omega in
    elim cases [
      | inl even ↦ (omega, inl omega)
      | inr odd ↦ (omega, inr omega)
    ];
}
```

## Say what a canceled task leaves behind
id: cancel_safety
minutes: 14
summary: Prove what holds when a future is dropped halfway.
concepts: async, cancellation, canceled clause, atomic update

Dropping a future cancels it. Its code stops at the `await` where it was waiting, and nothing after that line runs. A timeout does this all the time. If the task had changed half of its data, that half stays.

An `async` function can promise what holds in that case, with a `canceled` clause.

```rattle
use std::future::Future;
use std::task::{Context, Poll, Waker};

#[derive(Drop)]
struct Pause {
    waited: bool,
}

impl Future for Pause {
    type Output = ();

    #[total]
    fn poll(&pin mut self, _context: &mut Context<'_>) -> Poll<()> {
        if self.waited {
            return Poll::Ready(());
        }
        self.waited = true;
        Poll::Pending
    }

    fn finish(pin self) {}
}

async fn move_one(from: &mut u8, to: &mut u8)
    requires { (0 < from.old) × (to.old < 255) }
    ensures { (from.new + 1 ≡ from.old) × (to.new ≡ to.old + 1) }
    canceled { (from.new ≡ from.old) × (to.new ≡ to.old) }
{
    Pause { waited: false }.await;
    *from -= 1;
    *to += 1;
}

fn poll_times(polls: u8) -> (u8, u8) {
    let mut from = 3;
    let mut to = 0;
    {
        let mut job = std::pin::pin!(move_one(&mut from, &mut to));
        let mut context = Context::from_waker(Waker::noop());
        for _ in 0..polls {
            if job.as_mut().poll(&mut context).is_ready() {
                break;
            }
        }
    }
    (from, to)
}

#[unconfined]
fn main() {
    println!("{:?} {:?}", poll_times(1), poll_times(2));
}
```

**Expected output**

```text
(3, 0) (2, 1)
```

**Step by step**

1. `Pause` is a future that isn’t ready the first time. It stands for a network reply.
2. `move_one` waits first and changes both numbers afterward. There is no `await` between the two changes, so nobody can stop it in between.
3. `poll_times(1)` polls once and drops the future at the end of the block. The numbers are still 3 and 0.
4. `poll_times(2)` lets the task finish. The numbers are 2 and 1.

The three clauses cover the three things a caller can meet:

| Clause | When it holds |
|---|---|
| `requires` | The caller proves it when it makes the future |
| `ensures` | The future became ready |
| `canceled` | The future was dropped before that |

**Break it.** Move `*from -= 1;` above the `await`. The program prints `(2, 0)` for one poll, and one item has vanished. The checker refuses that version, because the `canceled` clause is false at the `await`.

**Three ways to be safe**

- Do all waiting first, then change everything in one go, as here.
- Work on a copy, and write it back after the last `await`.
- Allow a partial state, and say in `canceled` exactly what it can be. Callers then know what they have to repair.

**Predict** · Would `canceled { from.new + to.new ≡ from.old + to.old }` also reject the broken version?

<details><summary>Show the reasoning</summary>

Yes. At the `await` the sum would be one too small. This clause is weaker than the one in the program, and it might be all that a caller needs: nothing is lost, although it could be in either place.

</details>

## Make a refill cancel-safe
id: cancel_refill
difficulty: hard
minutes: 18
summary: Reorder an async body until a canceled call changes nothing.
concepts: async, canceled, ordering

A pump refills a tank: it waits for a valve, then adds `amount`. Here the caller changes its mind and drops the job before it is polled, so the tank must still have its old level. Return the level at the end, which is `level`.

`refill` promises in its `canceled` clause that a dropped job changes nothing. The starter’s body breaks that promise, because it adds before it waits. Reorder the body, and leave the clauses as they are.

### Hints
- At which line can the job stop forever?
- What must be true of `tank` at that line, by the `canceled` clause?
- Move the change below the last `await`.

### Starter
```rattle
#[total]
pub fn solve(level: u8, amount: u8) -> u8
    requires { level + amount < 256 }
    ensures { result ≡ level }
{
    #[derive(Drop)]
    struct Valve {
        open: bool,
    }

    impl core::future::Future for Valve {
        type Output = ();

        #[total]
        fn poll(&pin mut self, _context: &mut core::task::Context) -> core::task::Poll<()> {
            if self.open {
                return core::task::Poll::Ready(());
            }
            self.open = true;
            core::task::Poll::Pending
        }

        fn finish(pin self) {}
    }

    #[total]
    async fn refill(tank: &mut u8, amount: u8, valve: Valve)
        requires { tank.old + amount < 256 }
        ensures { tank.new ≡ tank.old + amount }
        canceled { tank.new ≡ tank.old }
    {
        *tank += amount;
        valve.await;
    }

    let mut tank = level;
    let job = refill(&mut tank, amount, Valve { open: false });
    drop(job);
    tank
}
```

### Solution
```rattle
#[total]
pub fn solve(level: u8, amount: u8) -> u8
    requires { level + amount < 256 }
    ensures { result ≡ level }
{
    #[derive(Drop)]
    struct Valve {
        open: bool,
    }

    impl core::future::Future for Valve {
        type Output = ();

        #[total]
        fn poll(&pin mut self, _context: &mut core::task::Context) -> core::task::Poll<()> {
            if self.open {
                return core::task::Poll::Ready(());
            }
            self.open = true;
            core::task::Poll::Pending
        }

        fn finish(pin self) {}
    }

    #[total]
    async fn refill(tank: &mut u8, amount: u8, valve: Valve)
        requires { tank.old + amount < 256 }
        ensures { tank.new ≡ tank.old + amount }
        canceled { tank.new ≡ tank.old }
    {
        valve.await;
        *tank += amount;
    }

    let mut tank = level;
    let job = refill(&mut tank, amount, Valve { open: false });
    drop(job);
    tank
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(level, amount):
    if level + amount > 255:
        raise ValueError("requires level + amount < 256")
    return level

def cases():
    return [dict(zip(['level', 'amount'], values)) for values in [
        (7, 5),
        (0, 0),
        (0, 255),
        (255, 0),
        (100, 155),
    ]]

def build():
    return Problem(slug="cancel_refill", title='Make a refill cancel-safe', difficulty="hard",
                   summary='Reorder an async body until a canceled call changes nothing.',
                   params=['level', 'amount'], reference=reference, functional_cases=cases)
```

### Editorial
Every `await` is a place where the function may end without returning. So read each one as a hidden exit, and ask whether the state there is one you would hand to a caller.

The valve isn’t ready the first time, so a job that has been polled once stops exactly there. A test that always waits for the job to finish would never see the bug.

`solve` proves its result from the `canceled` clause alone. It never looks at the body of `refill`.

```rattle
#[total]
pub fn solve(level: u8, amount: u8) -> u8
    requires { level + amount < 256 }
    ensures { result ≡ level }
{
    #[derive(Drop)]
    struct Valve {
        open: bool,
    }

    impl core::future::Future for Valve {
        type Output = ();

        #[total]
        fn poll(&pin mut self, _context: &mut core::task::Context) -> core::task::Poll<()> {
            if self.open {
                return core::task::Poll::Ready(());
            }
            self.open = true;
            core::task::Poll::Pending
        }

        fn finish(pin self) {}
    }

    #[total]
    async fn refill(tank: &mut u8, amount: u8, valve: Valve)
        requires { tank.old + amount < 256 }
        ensures { tank.new ≡ tank.old + amount }
        canceled { tank.new ≡ tank.old }
    {
        valve.await;
        *tank += amount;
    }

    let mut tank = level;
    let job = refill(&mut tank, amount, Valve { open: false });
    drop(job);
    tank
}
```
