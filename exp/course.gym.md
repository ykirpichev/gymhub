---
id: rattle
title: Rattle
publish: upload
langs: rattle
gpu: false
---

Trial.

# 1 · Trial

## A bug that passes its tests
id: why_proofs
minutes: 12
summary: See an overflow that tests miss and a proof finds before the program runs.
concepts: why Rattle, overflow, tests and proofs, counterexample

A program splits a range in half thousands of times a day. It adds both ends and divides by two:

```rust
fn midpoint(low: u8, high: u8) -> u8 {
    (low + high) / 2
}
```

Its tests pass: `midpoint(10, 20)` is 15 and `midpoint(0, 100)` is 50. Then somebody calls `midpoint(200, 250)`. The sum is 450 and a `u8` stops at 255, so the addition overflows. Optimized Rust wraps around by default and returns 97, which is outside the range.

This mistake is famous. Java’s library had it in its binary search for about nine years, until arrays grew long enough for the sum of two positions to overflow an `int`. The code had been tested, reviewed and copied from a textbook.

Here is the same function in Rattle, with a repaired body.

```rattle
#[total]
fn midpoint(low: u8, high: u8) -> u8
    requires { low ≤ high }
    ensures { result ≡ (low + high) / 2 }
{
    low + (high - low) / 2
}

#[unconfined]
fn main() {
    println!("{} {}", midpoint(10, 20), midpoint(200, 250));
}
```

**Expected output**

```text
15 225
```

**Step by step**

1. `requires` says what every caller must provide: the ends are in order. That makes `high - low` safe.
2. `ensures` says what the function promises: the exact midpoint, rounded down. Inside the braces numbers have no upper limit, so `low + high` means the real sum there.
3. The body never computes the large sum. It moves half the distance up from `low`.
4. Before anything runs, the compiler proves the promise for every pair of bytes in order. There are 32,896 such pairs, and the proof doesn’t try them one at a time.

**See the bug get caught.** Replace the body with `(low + high) / 2` and run it. You get no wrong answer, because there is no program to run. The checker reports the step that can fail and an input that makes it fail:

```
goal overflow_add-result, line 6 : (args.low + args.high) < (2 ^ 8)
  -- the goal fails, at known.args.low = 128, known.args.high = 128
```

That is the exchange in one picture. A test asks “is the answer right for this input?” A proof asks “is there any input for which it’s wrong?”

| Approach | What it checks | What gets past it |
|---|---|---|
| Tests | The inputs you thought of | Every other input |
| Rust’s compiler | Memory safety and data races in safe code | Wrong answers, overflow, a bad index at run time |
| Rattle | Those too, no overflow in `+`, and any promise you write down | A promise that says the wrong thing |

**Why now?** Proofs used to cost more than most programs were worth. Two things have changed that. Tactics close many small goals on their own, as they did here. And a growing share of code is written by AI models, faster than people can review it. With a checked contract you review the promise, which is short, and leave the body to the checker.

**Where Rattle fits.** Several tools prove programs correct:

| Tool | How you work |
|---|---|
| Dafny | Write in Dafny’s own language. A solver answers most goals, and the program is translated to C#, Go and others |
| Verus | Annotate a subset of Rust. A solver answers the goals, and the Rust compiler makes the executable |
| Lean | A general proof assistant and functional language, used for mathematics as well as programs |
| Rattle | Write in a language much like Rust, with proofs in AnTT. A small proof checker accepts or rejects them, and the proof reaches down to the machine code |

**What it costs.** You write contracts, and sometimes a proof takes longer than the code. Rattle is also a research preview: it runs on x86-64 Linux only, isn’t maintained, and hasn’t had a security audit. Its proofs assume that its front end, its proof checker and its model of the processor are right. Learn it for the way of thinking, which carries over to the other tools, and don’t ship it to production.

**Predict** · Would testing `midpoint` with 1,000 random pairs of bytes find the overflow?

<details><summary>Show the reasoning</summary>

Almost certainly. About half of all pairs add up to more than 255. For 64-bit positions the same bug needs a sum above 18 quintillion, so tests on real arrays never get there. How likely a test is to find a bug depends on how rare the bad inputs are. A proof doesn’t depend on that.

</details>

## Repair a battery gauge
id: battery_gauge
difficulty: easy
minutes: 8
summary: Fix an overflow that only the first few readings avoid.
concepts: overflow, widening, contracts

A battery reports its charge as a byte, from 0 for empty to 255 for full. The gauge on the screen shows a percentage: `level * 100 / 255`, rounded down. A reading of 128 should show 50, and 255 should show 100.

The starter came with three passing tests, for the readings 0, 1 and 2. Run it and read the goal that fails. Then change the body so that the checker accepts it. The contract is already right, so leave it alone.

You need one tool that the lesson didn’t use. `level as u16` turns the byte into a 16-bit number, which can hold values up to 65,535. `n as u8` turns a number back into a byte, and the checker must be able to see that it fits.

### Hints
- For which reading does `level * 100` first exceed 255?
- Do the multiplication on 16-bit numbers. What is the largest product, and does it fit?
- Convert before you multiply, then convert the final quotient back: `(... / 255) as u8`.

### Starter
```rattle
#[total]
pub fn solve(level: u8) -> u8
    ensures { result ≡ level * 100 / 255 }
{
    level * 100 / 255
}
```

### Solution
```rattle
#[total]
pub fn solve(level: u8) -> u8
    ensures { result ≡ level * 100 / 255 }
{
    (level as u16 * 100 / 255) as u8
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(level):
    return level * 100 // 255

def cases():
    return [dict(zip(['level'], values)) for values in [
        (0,),
        (1,),
        (2,),
        (3,),
        (128,),
        (254,),
        (255,),
    ]]

def build():
    return Problem(slug="battery_gauge", title='Repair a battery gauge', difficulty="easy",
                   summary='Fix an overflow that only the first few readings avoid.',
                   params=['level'], reference=reference, functional_cases=cases)
```

### Editorial
The starter fails from a reading of 3 on, where the product is 300. The three tests stop just before that.

After widening, the largest product is 25,500, which fits in a `u16`. The quotient is at most 100, so the cast back to `u8` is safe too. The checker proves both facts from the range of `level`.

Dividing first, as in `level / 255 * 100`, never overflows, but it shows 0 for every reading below 255. The checker rejects that body as well, because it breaks the promise. In Rust, only a test on the right reading would tell you.

```rattle
#[total]
pub fn solve(level: u8) -> u8
    ensures { result ≡ level * 100 / 255 }
{
    (level as u16 * 100 / 255) as u8
}
```

## A proof is only as good as its promise
id: contract_gap
minutes: 10
summary: Read a contract as a stranger would and find what it forgot to say.
concepts: specification, weak contracts, trust

The checker compares a body with its contract. Nothing compares the contract with what you meant. This program passes, although one of its functions is useless.

```rattle
#[total]
fn discount(price: u8, off: u8) -> u8
    ensures { result ≤ price }
{
    0
}

#[total]
fn exact_discount(price: u8, off: u8) -> u8
    ensures { result ≡ price - off }
{
    if off < price { price - off } else { 0 }
}

#[unconfined]
fn main() {
    println!("{} {}", discount(50, 5), exact_discount(50, 5));
}
```

**Expected output**

```text
0 45
```

**Step by step**

1. `discount` promises a price that isn’t higher than before. Zero keeps that promise for every input, so the checker accepts a shop that gives everything away.
2. `exact_discount` promises one particular number. Only one answer is left for each input.
3. In a contract `-` stops at 0, so `price - off` is 0 when the discount is larger than the price. In the body the same subtraction would go below zero, so the body tests first.

**Ask what the contract allows.** To review a contract, forget the body and the function’s name. Look for the laziest or most harmful body that still meets the clause. If you wouldn’t accept that body, the clause is too weak.

| Contract for “the larger of `a` and `b`” | A body that it also accepts |
|---|---|
| `a ≤ result` | Return `a` |
| `(a ≤ result) × (b ≤ result)` | Return 255 |
| `(result ≡ a) ⊎ (result ≡ b)` | Return `a` |
| The last two together | Only the larger one |

`×` means “and”, and `⊎` means “or”. You will meet both often.

A weak contract isn’t always a mistake. `result ≤ price` may be all that a caller needs, and it leaves the author free to change the rule later. The mistake is to believe that it says more.

**Who checks what.** In a Rattle project people read the contracts, and the checker reads the bodies and the proofs. A mistake in a proof can’t get through, however it was written. A mistake in the contract can, so that is where your attention belongs. Chapter 16 comes back to this with longer examples.

**Predict** · A sort function promises only that its result is in increasing order. Name a wrong body that the checker accepts.

<details><summary>Show the reasoning</summary>

Return an empty list, which is always in order. Returning the first item alone works too. The contract also has to say that the result holds the same items as the input.

</details>

**Chapter check** · A teammate says: “The build is verified, so this function is correct.” What would you look at first?

- The body, since that is what runs
- The proof, since it may be wrong
- The contract, since the proof is about nothing else

<details><summary>Check your answer</summary>

The contract. The checker has already compared the body with it and checked the proof. Whether the contract says what the function is for is the question that is left for you.

</details>

## Attack a weak contract
id: exploit_contract
difficulty: easy
minutes: 6
summary: Meet a contract with a body that nobody would want.
concepts: specification, conjunction, counterexamples

A pull request adds a function called “pick the higher bid”. Its contract says that the result is at least `first` and at least `second`. You are the reviewer, and you suspect that the contract is too weak.

Prove it. Replace the honest body with one that the checker accepts and that returns the **largest result the contract allows** for every pair of bids. For bids 3 and 9, the honest answer is 9 and yours is higher.

Keep the contract as it is. If your body passes, the contract doesn’t describe the higher bid.

### Hints
- Read the clause without the story. It gives a lower limit for the result. What limits it from above?
- The result is a `u8`. What is its largest value, and is that at least as large as any two bids?

### Starter
```rattle
#[total]
pub fn solve(first: u8, second: u8) -> u8
    ensures { (first ≤ result) × (second ≤ result) }
{
    if first < second { second } else { first }
}
```

### Solution
```rattle
#[total]
pub fn solve(first: u8, second: u8) -> u8
    ensures { (first ≤ result) × (second ≤ result) }
{
    255
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(first, second):
    return 255

def cases():
    return [dict(zip(['first', 'second'], values)) for values in [
        (3, 9),
        (9, 3),
        (0, 0),
        (255, 1),
        (254, 254),
    ]]

def build():
    return Problem(slug="exploit_contract", title='Attack a weak contract', difficulty="easy",
                   summary='Meet a contract with a body that nobody would want.',
                   params=['first', 'second'], reference=reference, functional_cases=cases)
```

### Editorial
Nothing in the clause limits the result from above except its type. So 255 meets it for every input, and each bidder is told that somebody bid the maximum.

One more fact closes the gap: `(result ≡ first) ⊎ (result ≡ second)`. The result then has to be one of the bids, and at least as large as both. Only the higher bid is left. In chapter 16 you write that fix yourself.

Keep this habit. Trying to break a contract takes a minute and finds problems that no proof will ever report.

```rattle
#[total]
pub fn solve(first: u8, second: u8) -> u8
    ensures { (first ≤ result) × (second ≤ result) }
{
    255
}
```
