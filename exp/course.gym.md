---
id: rattle
title: Rattle
publish: upload
langs: rattle
gpu: false
---

Trial.

# 1 · Trial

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

        #[total]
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

        #[total]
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

        #[total]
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
