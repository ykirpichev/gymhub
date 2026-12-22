---
id: rattle
title: Rattle
publish: upload
langs: rattle
gpu: false
order: 2.35
---

Learn Rattle and AnTT, and write programs that come with a proof. Rattle looks like Rust, and its compiler checks what your functions promise for every possible input. Tests check the inputs you thought of. A proof covers the rest, which matters when a bug is rare, expensive, or written by a tool faster than you can review it. The course has 120 runnable lessons, each followed by a coding exercise. You need some programming experience, but no Rust and no logic.

Chapters 1–2 show the problem that Rattle solves and your first verified functions. Chapter 3 is a quick Rust refresher with links into the [full Rust course](https://gymhub.dev/gyms/rust).

Chapters 4–10 cover the language: numbers and casts, slices, ownership, text, data types, traits, closures and collections. A reference card for each one says what it is for, how to write it and what you have to prove.

Chapters 11–17 are the heart of the course. Find loop invariants, learn AnTT, Rattle’s language for definitions and proofs, and prove lemmas by induction. Then give types a rule and a meaning, write specifications that say enough, use linear types as protocols and make code fast without changing its contract.

Chapter 18 opens the lowest layer: unsafe code, raw pointers and a proof in separation logic. You can skip it.

Chapters 19–28 build systems with files, sockets, threads and futures, up to a parallel log search tool. Nearly half of the exercises are proved, among them a two-thread report, a codec, a cache and the search itself. Chapter 26 also proves that a worker pool always finishes. Chapter 27 splits programs into files, limits the system calls of a module, bounds the number of expensive reads and proves an exact count across threads. What a program does with files and networks is mostly checked by tests, since it is hard to prove with today’s tools.

**Where to start**

| If you | Start with |
|---|---|
| Have never used Rust | Chapter 1, and take your time in chapter 3 |
| Know Rust | Chapters 1–2, then 4, and use chapters 5–10 as a reference |
| Know Dafny, Verus or Lean | Chapters 1–2, chapter 3 if you don’t know Rust, the reference cards in 4–6, then 11 |

- [Rattle language guide](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/GUIDE.md)
- [Language reference](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/REFERENCE.md)
- [Standard library source](https://github.com/anthropics/rattle/tree/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/library)
- [AnTT primer](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/antt/docs/primer.md)
- [Core library and iterator contracts](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/library/core/README.md)
- [Standard library, threads and locks](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/library/std/README.md)
- [Rattle’s Rust dialect](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/tests/dialect/README.md)

# 1 · Why Rattle exists
See what a proof adds to tests and a type checker, and where it stops helping.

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

To read it: `fn midpoint(low: u8, high: u8) -> u8` takes two bytes and returns one. A `u8` is a whole number from 0 to 255. The last line of a body, without a semicolon, is the result. Chapter 2 goes through the syntax slowly.

Here is the same function in Rattle, with a repaired body. `println!` prints, with a value in place of each `{}`.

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
2. `ensures` says what the function promises: the exact midpoint, rounded down. The sign `≡` means “equals”. Inside the braces numbers have no upper limit, so `low + high` means the real sum there.
3. The body never computes the large sum. It moves half the distance up from `low`.
4. Before anything runs, the compiler proves the promise for every pair of bytes in order. There are 32,896 such pairs, and the proof doesn’t try them one at a time. `#[total]` adds that the function always ends and never **panics**, which is Rust’s word for stopping with an error at run time. `main` prints, so it carries `#[unconfined]` instead.

**See the bug get caught.** Replace the body with `(low + high) / 2` and run it. You get no wrong answer, because there is no program to run. The checker reports a **goal**, a single fact that it has to establish, and an input for which it is false:

```
goal overflow_add-result, line 6 : (args.low + args.high) < (2 ^ 8)
  -- the goal fails, at known.args.low = 128, known.args.high = 128
```

That is the exchange in one picture. A test asks “is the answer right for this input?” A proof asks “is there any input for which it’s wrong?”

| Approach | What it checks | What gets past it |
|---|---|---|
| Tests | The inputs you thought of | Every other input |
| Rust’s compiler | Memory safety and data races in safe code | Wrong answers, overflow, a bad index at run time |
| Rattle | Those too, no overflow in `+`, and any promise you write down | A promise that is wrong or missing, or a program that runs out of stack or memory. Without `#[total]` a function may still panic or run forever |

**Why now?** Proofs used to cost more than most programs were worth. Two things have changed that. Many small goals are now proved by **tactics**, programs that search for a proof, as happened here. And a growing share of code is written by AI models, faster than people can review it. With a checked contract you review the promise, which is short, and leave the body to the checker.

**Where Rattle fits.** Several tools prove programs correct:

| Tool | How you work |
|---|---|
| Dafny | Write in Dafny’s own language. A solver answers most goals, and the program is translated to C#, Go and others |
| Verus | Annotate a subset of Rust. A solver answers the goals, and the Rust compiler makes the executable |
| Lean | A general proof assistant and functional language, used for mathematics as well as programs |
| Rattle | Write in a language much like Rust, with proofs in AnTT. A small proof checker accepts or rejects them. The step from the compiler’s intermediate code to the machine code is proved too |

**When is Rattle the better choice?** With Dafny and Verus you trust a large solver, and when it gives up you add hints and try again. In Rattle a tactic may search in any way it likes, because a small checker verifies the proof that it finds. When the tactic gives up, you can write the proof yourself in AnTT. You keep Rust’s rules for ownership and its control over memory. The price is more work on the hard proofs.

**What it costs.** You write contracts, and sometimes a proof takes longer than the code. Rattle is also a research preview: it runs on x86-64 Linux only, isn’t maintained, and hasn’t had a security audit. Its proofs assume that its front end, its proof checker and its model of the processor are right. Learn it for the way of thinking, which carries over to the other tools, and don’t ship it to production.

**In the signed-in coding exercises**, edit the body of `solve` and keep its signature. The grader supplies `main`. Use **Run** to inspect examples and **Submit** to record a solution. Practice exercises check safety and compare results on test cases. Exercises marked `#[total]` also require a proof that the function ends without a panic and returns what the contract says, for every allowed input. The tactic does most of that work for you until chapter 11. Sometimes a shortcut passes as well, for example a body that skips a helper you were asked to repair. The statement says what the exercise is about, and the checker only knows the contract.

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

**Who checks what.** In a Rattle project people read the contracts, and the checker reads the bodies and the proofs. A mistake in a proof can’t get through, however it was written. A mistake in the contract can, so that is where your attention belongs. Chapter 15 comes back to this with longer examples.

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
summary: Satisfy a contract with a body that nobody would want.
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
                   summary='Satisfy a contract with a body that nobody would want.',
                   params=['first', 'second'], reference=reference, functional_cases=cases)
```

### Editorial
Nothing in the clause limits the result from above except its type. So 255 meets it for every input, and each bidder is told that somebody bid the maximum.

One more fact closes the gap: `(result ≡ first) ⊎ (result ≡ second)`. The result then has to be one of the bids, and at least as large as both. Only the higher bid is left. Chapter 15 starts from this fix and shows how a caller’s proof tells you whether a contract says enough.

Keep this habit. Trying to break a contract takes a minute and finds problems that no proof will ever report.

```rattle
#[total]
pub fn solve(first: u8, second: u8) -> u8
    ensures { (first ≤ result) × (second ≤ result) }
{
    255
}
```

# 2 · Your first verified functions
Call a function, read its contract and find out why a proof fails.

## Your first Rattle program
id: first_program
minutes: 10
summary: Trace a call and edit the body of a function.
concepts: syntax, functions, let, mut, const, scope

A scanner counts pairs of items on a loading dock. Three pairs arrive with one loose item. How many items should the display show?

Start at `main`. The call `unpack(3)` passes 3 to the parameter `pairs`. Both the input and the return value are bytes (`u8`), which hold whole numbers from 0 through 255.

```rattle
pub fn unpack(pairs: u8) -> u8 {
    const SIZE: u8 = 2;
    let items = pairs.saturating_mul(SIZE);
    items
}

#[unconfined]
fn main() {
    let mut total: u8 = unpack(3);
    total = total.saturating_add(1);
    println!("{}", total);
}
```

**Expected output**

```text
7
```

**Step by step**

1. Start in `main`. Its first statement calls `unpack(3)`, so `pairs` receives 3.
2. In `unpack`, multiply 3 by the constant 2. The last expression `items` returns 6 to the caller.
3. Back in `main`, change `total` from 6 to 7. The `println!` macro replaces `{}` with that value and writes a line.

The `#[unconfined]` attribute above `main` allows effects such as output. The dot in `pairs.saturating_mul(SIZE)` calls a method on the byte.

| Syntax | How to read it |
|---|---|
| `pub fn unpack(pairs: u8) -> u8` | Public function, named byte parameter, byte return value |
| `const SIZE: u8 = 2;` | A named constant with an explicit type |
| `let items = ...;` | Bind a local and infer its type from the expression |
| `let mut total: u8 = ...;` | Allow later assignment to this local |
| `items` at the end of the block | Return the value of this expression |
| `// note` | Ignore the rest of the line |

The methods `saturating_mul` and `saturating_add` cap a large result at 255. In chapter 1 you widened a number so that the exact result fits. These methods are for the case where a capped result is what you want.

**Predict** · What does `unpack(130)` return, and what does `main` print after adding one?

<details><summary>Show the reasoning</summary>

Both values are 255. The product 260 exceeds the byte limit, so the multiplication gives 255. Adding one reaches the limit again.

</details>

**Quick check** · If `extra(n)` returns `n.saturating_add(2)`, what is stored in `count` after `let mut count = extra(5u8); count = extra(count);`? Here `5u8` is the number 5 with its type attached.

<details><summary>Check your answer</summary>

The first call returns 7. The second call receives that 7 and adds 2 again. The assignment stores 9 in `count`.

</details>

## Count six-packs and singles
id: syntax_units
difficulty: easy
minutes: 6
summary: Compute a capped total from two inputs.
concepts: let, const, u8, methods

Each box holds six items. Combine the boxed and loose quantities. Cap the display at 255. For 3 boxes and 4 singles return 22. For 43 boxes and no singles return 255. Name the pack size and the intermediate count.

### Hints
- The first argument counts boxes, so convert it to items before adding.
- Both the multiplication and the addition can exceed one byte. Use the two methods from the lesson.

### Starter
```rattle
pub fn solve(boxes: u8, singles: u8) -> u8 {
    const SIZE: u8 = 6;
    let count = boxes;
    count.saturating_add(singles)
}
```

### Solution
```rattle
pub fn solve(boxes: u8, singles: u8) -> u8 {
    const SIZE: u8 = 6;
    let count: u8 = boxes.saturating_mul(SIZE);
    count.saturating_add(singles)
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(boxes, singles):
    return min(255, 6 * boxes + singles)

def cases():
    return [dict(zip(['boxes', 'singles'], values)) for values in [
        (3, 4),
        (0, 8),
        (42, 3),
        (42, 4),
        (43, 0),
        (255, 255),
        (0, 0),
    ]]

def build():
    return Problem(slug="syntax_units", title="Count six-packs and singles", difficulty="easy",
                   summary="Compute a capped total from two inputs.", params=['boxes', 'singles'],
                   reference=reference, functional_cases=cases)
```

### Editorial
The two operations use consistent units. Clamping the product early is valid here because the singles can only increase the total. That reasoning would need another look if a later step could subtract.

```rattle
pub fn solve(boxes: u8, singles: u8) -> u8 {
    const SIZE: u8 = 6;
    let count: u8 = boxes.saturating_mul(SIZE);
    count.saturating_add(singles)
}
```

## A dock with one byte of memory
id: dock_contract
minutes: 6
summary: Read the code and specification of a total function.
concepts: Rattle, AnTT, contracts, u8

A contract has two parts. The `requires` clause is the **precondition**: what every caller must establish. The `ensures` clause is the **postcondition**: what the function guarantees in return. Each fact that somebody has to prove is a goal, also called a **proof obligation**. In the exercises that come with a contract, change only the body.

The dock records its inventory in an unsigned byte. A `u8` holds values from 0 to 255. A forklift arrives carrying one crate. Can you increase the count?

```rattle
#[total]
pub fn receive(count: u8) -> u8
    requires { count < 255 }
    ensures { result ≡ count + 1 }
{
    count + 1
}

#[unconfined]
fn main() {
    println!("{}", receive(254));
}
```

**Expected output**

```text
255
```

**Step by step**

1. At the call in `main`, verify that 254 satisfies `count < 255`.
2. Inside `receive` the same assumption guarantees that adding one fits in a byte. The final expression returns that sum.
3. Check the postcondition on the example. The mathematical sum is 255, exactly the byte that the program prints.

**Who has to prove what?** At a call, the caller must establish `requires`. Inside `receive`, the function can assume that fact. Here the largest legal input is 254, so adding one is safe. The function must then prove `ensures`, which promises the caller the exact sum. The `#[total]` attribute also rules out a panic and requires that the function ends.

Inside the contract you are writing **AnTT**, Rattle’s proof language. Here `≡` means equality. The sum in the specification is a mathematical natural number. The sum inside the body must fit in eight bits. A precondition introduces a proof obligation at the call site. It never inserts an input check.

**In a contract exercise**, keep the signature and clauses in `solution.rt`. Write a single function and use `//` for comments. The checker proves the function before it runs the test cases. If a goal stays open, read the facts that the checker lists for that branch.

**Reference card · Functions and contracts**

| Question | Answer |
|---|---|
| What is it for? | Give a piece of work a name, and tell callers what they need to know about it |
| How do you write it? | `fn f(a: u8) -> u8 requires { .. } ensures { .. } { .. }`. Both clauses are optional, and a clause can have a name: `ensures exact { .. }` |
| What must you prove? | Inside `f`, the `ensures` clause. At each call, the `requires` clause |
| What does a contract see? | The parameters by name, and `result`. A caller’s proof sees the contract and never the body |
| What differs from Rust? | Rust has no clauses. `#[total]` promises an end without a panic, `#[never_panics]` allows an endless loop, and a function with neither mark may panic or run forever |
| What goes wrong first? | The body is right, and the clause doesn’t say enough for the caller’s proof |

**Signs in a contract.** Come back to this table when you meet a new one.

| Sign | Read it as |
|---|---|
| `a ≡ b`, `a ≢ b`, `a ≤ b`, `a < b` | Equal, not equal, at most, less than |
| `P × Q`, `P ⊎ Q`, `P → Q` | And, or, if … then |
| `⊤`, `⊥` | Always true, never true |
| `(n : ℕ) → P n`, `(n : ℕ) × P n` | For every `n`, for some `n` |
| `x.now`, `x.old`, `x.new` | What a reference points to: now, before the call, when the borrow ends |
| `leb a b`, `ltb a b`, `eqb a b` | The tests `a ≤ b`, `a < b` and `a = b` as a `bool` |
| `cond t a b` | `a` if the `bool` `t` is true, otherwise `b` |
| `max a b`, `f x y` | Calls, without parentheses or commas |
| `types.LIMIT`, `specs.total` | A constant or variant of your program, a definition from `specs/Lib.antt` |

**Predict** · Compare `receive(12)` and `receive(255)`. Which call can you justify?

<details><summary>Show the reasoning</summary>

12 satisfies `count < 255` and gives 13. With 255 the caller cannot establish the precondition. Verification stops before the addition runs.

</details>

## Count empty slots
id: space_left
summary: Use the caller’s capacity bound to subtract two bytes safely.
difficulty: easy
minutes: 6
concepts: preconditions, subtraction

Return the number of free slots. The caller has checked that the occupied count never exceeds capacity. A dock with 12 slots and 5 occupied should report 7. A full dock should report 0.

Keep the contract and replace the last expression. First work out by hand what an empty dock with capacity 255 returns.

### Hints
- Read the postcondition as an equation with one unknown.
- Which operand is guaranteed to be at least as large as the other?

### Starter
```rattle
#[total]
pub fn solve(capacity: u8, used: u8) -> u8
    requires { used ≤ capacity }
    ensures { result + used ≡ capacity }
{
    0
}
```

### Solution
```rattle
#[total]
pub fn solve(capacity: u8, used: u8) -> u8
    requires { used ≤ capacity }
    ensures { result + used ≡ capacity }
{
    capacity - used
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(capacity, used):
    if not (used <= capacity):
        raise ValueError("requires used ≤ capacity")
    return capacity - used

def cases():
    return [dict(zip(['capacity', 'used'], values)) for values in [(12, 5), (12, 12), (0, 0), (1, 0), (255, 0), (255, 254), (255, 255)]]

def build():
    return Problem(slug="space_left", title="Count empty slots", difficulty="easy",
                   summary="preconditions, subtraction", params=['capacity', 'used'], reference=reference, functional_cases=cases)
```

### Editorial
The precondition puts the difference in the range 0 through capacity. Adding the occupied count back gives exactly capacity. Returning capacity alone would pass every case with zero use.

```rattle
#[total]
pub fn solve(capacity: u8, used: u8) -> u8
    requires { used ≤ capacity }
    ensures { result + used ≡ capacity }
{
    capacity - used
}
```

## Branches give you facts
id: branch_values
minutes: 5
summary: Use comparisons to choose a safe expression.
concepts: bool, if, let, subtraction

An inventory count is a `u8`. The expression `count == 255` produces a `bool`, either `true` or `false`. Bind the comparison with `let` if you want to name the decision. The type after the colon is optional here.

```rattle
fn advance(count: u8) -> u8 {
    let full: bool = count == 255;
    let next = if full { count } else { count + 1 };
    next
}

#[unconfined]
fn main() {
    println!("{} {}", advance(7), advance(255));
}
```

**Expected output**

```text
8 255
```

**Step by step**

1. Pass 7 to `advance`. The equality test is false, so the expression chooses `count + 1` and gives 8.
2. Pass 255 to the same function. This time the true arm keeps the original value. The addition is never evaluated.
3. Both paths produce a byte. `main` prints the results in the order of the calls.

At 255 the program evaluates only the first arm. In the second arm, the verifier knows that `count` is a byte different from 255. That leaves at most 254, enough to justify the addition. Calling `receive(count)` in this arm would satisfy its precondition too.

Both arms of an `if` expression must agree on the type of the value they produce. The final expression in each arm supplies that value. A semicolon after the closing brace ends the entire `let` statement.

**Translate between the two languages.** In an executable expression, `a == b` compares two values and `a <= b` tests their order. In a contract, `a ≡ b` states equality and `a ≤ b` states an upper bound. AnTT writes the smaller input as `min a b` and the larger as `max a b`. For 3 and 9, the equation `gap + min a b ≡ max a b` becomes `gap + 3 ≡ 9`.

**Predict** · Change the first call to `advance(254)`. Which branch runs for each call?

<details><summary>Show the reasoning</summary>

The output is `255 255`. The first call takes the addition branch. The second returns its input directly, so it never evaluates `255 + 1`.

</details>

## Compare two sensor readings
id: sensor_gap
summary: Choose the subtraction order by comparing two unsigned readings.
difficulty: easy
minutes: 7
concepts: bool, if, absolute difference

Two sensors report crate counts in either order. Return the absolute difference. Readings 2 and 9 should give 7 in both orders. Equal readings should give 0. Try using a comparison and an `if` expression.

### Hints
- A subtraction needs its larger operand on the left.
- When `a < b` is false you know `b ≤ a`. What can you safely return?

### Starter
```rattle
#[total]
pub fn solve(a: u8, b: u8) -> u8
    ensures { result + min a b ≡ max a b }
{
    a - b
}
```

### Solution
```rattle
#[total]
pub fn solve(a: u8, b: u8) -> u8
    ensures { result + min a b ≡ max a b }
{
    if a < b { b - a } else { a - b }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(a, b):
    return abs(a - b)

def cases():
    return [dict(zip(['a', 'b'], values)) for values in [
        (2, 9), (9, 2), (0, 0), (255, 255), (0, 255),
        (255, 0), (100, 101), (101, 100),
    ]]

def build():
    return Problem(slug="sensor_gap", title="Compare two sensor readings", difficulty="easy",
                   summary="bool, if, absolute difference", params=['a', 'b'], reference=reference, functional_cases=cases)
```

### Editorial
In each branch the smaller reading is subtracted from the larger. Adding the smaller back reconstructs the larger, including at a tie. Computing the difference before testing the order would already fail on 2 and 9.

```rattle
#[total]
pub fn solve(a: u8, b: u8) -> u8
    ensures { result + min a b ≡ max a b }
{
    if a < b { b - a } else { a - b }
}
```

## Workshop · Ask Rattle for a proof
id: native_proof
minutes: 12
summary: Diagnose a failed proof by finding an input that contradicts the claim.
concepts: AnTT, proofs, counterexamples, tactics

Start with a complete version of the empty slots calculation. The checker first proves your function, and only then builds the program and runs the examples. The proof covers every input that the contract allows, as long as the [parts of Rattle that you have to trust](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/THREAT_MODEL.md) are right.

```rattle
#[total]
pub fn remaining(capacity: u8, used: u8) -> u8
    requires { used ≤ capacity }
    ensures { result + used ≡ capacity }
{
    prove! { used ≤ capacity };
    capacity - used
}

#[unconfined]
fn main() {
    println!("{} {}", remaining(12, 7), remaining(12, 12));
}
```

**Expected output**

```text
5 0
```

**Step by step**

1. Read `requires` at both calls. The second one is legal because equality is allowed.
2. Inside `remaining`, `prove!` asks the checker to establish the bound `used ≤ capacity`. The subtraction uses that fact.
3. For the second call the result is 0. Adding the used amount back yields 12, which satisfies `ensures`.

`prove!` adds a goal and makes the fact available to later steps. It adds no runtime branch. The checker would accept this small function without it. Use it to locate a failure: state what you believe at a line, and the checker tells you whether that belief or a later step is wrong.

**Test the postcondition.** In a copy of the program, remove the directive and change the final expression to `capacity`. For a dock with one crate, the postcondition now demands `capacity + 1 ≡ capacity`. That contradiction blocks verification even if every test case happens to use an empty dock. Reset the example before trying the next change.

An unclosed goal can mean a bug, a missing assumption or a fact that the default tactic cannot derive. The course supplies this tactic in a file called `proofs/Lib.antt`. From chapter 11 on you write definitions in `specs/Lib.antt` and proofs of your own. Code with raw pointers needs [proofs in separation logic](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/BY_HAND.md).

To type a symbol, enter a backslash and its name, such as `\le` for `≤` or `\equiv` for `≡`, and pick the suggestion.

**Predict** · Replace the proof goal with `used < capacity`. Which call provides a counterexample?

<details><summary>Show the reasoning</summary>

`remaining(12, 12)` is legal because `requires` allows equality. The proposed goal would require `12 < 12`. Restore `≤` to cover a full dock.

</details>

**Chapter check** · Which precondition admits every byte `n` for which ordinary `n + 3` fits in a `u8` and excludes all other bytes?

- `n < 252`
- `n ≤ 252`
- `n ≤ 253`

<details><summary>Check your answer</summary>

The largest safe sum is 255, reached at 252. A strict bound of 252 excludes that valid input. Allowing 253 would require room for 256.

</details>

## Debug a two-crate delivery
id: receive_pair
summary: Repair an intermediate proof that fails at the largest legal input.
difficulty: easy
minutes: 6
concepts: prove!, preconditions, overflow

A crate always arrives with a spare. Return the new count after adding two. The starter computes the right answer, but the intermediate proof fails. Find a legal counterexample and repair the bound inside `prove!`. Deleting the line would also pass, but the point is to find out why the claim is false. Keep the caller’s contract intact. Try 0, 252 and 253.

### Hints
- Evaluate the proposed inequality at the largest legal stock.
- A strict upper bound must be larger than 255. AnTT can express numbers outside the byte range.

### Starter
```rattle
#[total]
pub fn solve(stock: u8) -> u8
    requires { stock ≤ 253 }
    ensures { result ≡ stock + 2 }
{
    prove! { stock + 2 < 255 };
    stock + 2
}
```

### Solution
```rattle
#[total]
pub fn solve(stock: u8) -> u8
    requires { stock ≤ 253 }
    ensures { result ≡ stock + 2 }
{
    prove! { stock + 2 < 256 };
    stock + 2
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(stock):
    if stock > 253:
        raise ValueError("requires stock ≤ 253")
    return stock + 2

def cases():
    return [dict(zip(['stock'], values)) for values in [
        (0,), (1,), (127,), (251,), (252,),
        (253,),
    ]]

def build():
    return Problem(slug="receive_pair", title="Debug a two-crate delivery", difficulty="easy",
                   summary="prove!, preconditions, overflow", params=['stock'], reference=reference, functional_cases=cases)
```

### Editorial
At 253 the sum is exactly 255. The tight strict bound is 256. The checker also accepts a direct addition because the default tactic can infer the bound. Writing the directive makes that step visible.

```rattle
#[total]
pub fn solve(stock: u8) -> u8
    requires { stock ≤ 253 }
    ensures { result ≡ stock + 2 }
{
    prove! { stock + 2 < 256 };
    stock + 2
}
```

# 3 · A Rust refresher
Review control flow, loops, recursion, ownership, data types and errors, with links into the full Rust course.

## Blocks, early returns and pattern matching
id: route_patterns
minutes: 9
summary: Trace which expressions run and which pattern wins.
concepts: if, else, match, return, guards, boolean logic

Braces create a scope. Locals declared inside it disappear at its end. A block can compute a value for a binding, just like a function body. Compare two decisions below. The block assigns an urgency level to `route` and the function `classify` chooses a destination code.

```rattle
fn classify(code: u8, open: u8) -> u8 {
    if open == 0 { return 0; }
    match code {
        7 | 8 => 3,
        9..=12 => 4,
        n if n > 200 => 5,
        _ => 1,
    }
}

#[unconfined]
fn main() {
    let code = 9u8;
    let open = 1u8;
    let route = {
        let urgent = code == 9;
        if urgent && open != 0 { 2 } else { 1 }
    };
    println!("{} {} {}", route, classify(12, open), classify(12, 0));
}
```

**Expected output**

```text
2 4 0
```

**Step by step**

1. Start in `main`. The inner block binds `urgent` to true for code 9. With the dock open, the block produces route 2.
2. Call `classify(12, 1)`. The early return is skipped. The range `9..=12` includes its upper endpoint, so the result is 4.
3. Call `classify(12, 0)`. The early return now produces 0 before any pattern is tested.

`=` assigns, `==` compares, `!=` tests inequality, and `!` negates a Boolean. The right side of `&&` runs only when the left side is true. The right side of `||` runs only when the left side is false. For example, `width != 0 && items % width == 0` avoids dividing by zero. The local `urgent` is out of scope after this block.

`return` exits the function immediately. Otherwise `match` tests its arms in order. A vertical bar joins alternative patterns, `..=` includes both endpoints and the guard after `if` further restricts a match. The wildcard `_` covers every remaining value. All possible inputs need a matching arm. For code 12 the second arm wins. For 13 the wildcard wins. Closing the dock overrides both decisions.

**Try changing the order.** A wildcard at the top would catch every code. A broad range before a special case can hide that case just as effectively.

**More practice:** [Branches and match](https://gymhub.dev/gyms/rust/rust_branches) in the Rust course.

**Predict** · Which arm of `classify` wins for codes 8, 13 and 201 with an open dock?

<details><summary>Show the reasoning</summary>

8 matches the first arm and gives 3. 13 misses both the range and the guard, so the wildcard gives 1. 201 satisfies the guard and gives 5.

</details>

## Route a scanner event
id: route_code
difficulty: easy
minutes: 7
summary: Route a code, unless the dock is closed.
concepts: match, patterns, early return

Return 0 whenever `open` is zero. When open, route codes 1 and 2 to lane 1, codes 3 through 5 to lane 2, and all others to 0. Treat any nonzero open flag as true. Try `(5, 1) → 2` and `(5, 0) → 0`.

### Hints
- Handle the closed case before dispatch.
- Use an alternative pattern, an inclusive range and a wildcard.

### Starter
```rattle
pub fn solve(code: u8, open: u8) -> u8 {
    match code {
        1 => 1,
        _ => 0,
    }
}
```

### Solution
```rattle
pub fn solve(code: u8, open: u8) -> u8 {
    if open == 0 { return 0; }
    match code {
        1 | 2 => 1,
        3..=5 => 2,
        _ => 0,
    }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(code, open):
    if not open:
        return 0
    return 1 if code in (1, 2) else 2 if 3 <= code <= 5 else 0

def cases():
    return [dict(zip(['code', 'open'], values)) for values in [
        (5, 1),
        (5, 0),
        (0, 1),
        (1, 0),
        (2, 2),
        (3, 255),
        (4, 1),
        (6, 1),
        (255, 255),
        (1, 1),
    ]]

def build():
    return Problem(slug="route_code", title="Route a scanner event", difficulty="easy",
                   summary="Route a code, unless the dock is closed.", params=['code', 'open'],
                   reference=reference, functional_cases=cases)
```

### Editorial
The early return removes the flag from the remaining decisions. The three arms partition all byte codes. The two inputs around 5 catch an accidentally exclusive range.

```rattle
pub fn solve(code: u8, open: u8) -> u8 {
    if open == 0 { return 0; }
    match code {
        1 | 2 => 1,
        3..=5 => 2,
        _ => 0,
    }
}
```

## Choose a loop and trace one iteration
id: loop_basics
minutes: 10
summary: Track the current value and the next iteration.
concepts: for, while, loop, break, continue, slice

An array such as `[3u8, 4, 5]` has a fixed length. A slice, written `&[u8]`, is a view of a run of bytes that knows its length. The `&` means that the function only looks at the bytes and doesn’t own them. The ownership lesson later in this chapter says more. `for &value in data` visits each byte in order and puts a copy in `value`. Later you will use the same pattern to scan files and network messages.

In the exercises you can try your own input: enter a slice as a list such as `[8, 0, 3]`, with at most 256 bytes.

```rattle
#[unconfined]
fn main() {
    let data: &[u8] = &[8, 0, 3];
    let mut count = 0u8;
    for &reading in data {
        if reading == 0 { continue; }
        count = count.saturating_add(1);
    }
    println!("{}", count);
}
```

**Expected output**

```text
2
```

**Step by step**

1. Borrow the three-element array as a slice. Initialize a mutable byte counter to zero.
2. Copy 8 into `reading` and increment the counter. At 0, `continue` skips the update and advances to the next element.
3. Count the 3 and print 2. The loop ends when the slice has no more elements.

`0u8` is a typed literal. `continue` skips the rest of the current iteration. At the start of each pass, `count` is the capped number of nonzero readings already visited. For 8, 0, 3 the successive counts are 1, 1, 2.

| Construct | Choose it when | What ends it |
|---|---|---|
| `for i in 0..n` | You need each integer below n | The range runs out |
| `for &x in data` | You need values in order | The slice runs out |
| `while remaining > 0` | You can test before each step | The condition becomes false |
| `while let Some(v) = it.next()` | Each step may produce another item | The pattern fails |
| `loop { ... }` | The exit depends on work inside the body | `break`, `return` or another exit |

A `break` ends the nearest loop and control resumes after it. A `return` leaves the function. A `loop` can even yield a value with `break value`. Every path that goes around again must make progress. On an empty input a `for` body never runs, so the initial accumulator becomes the answer.

**Reference card · Loops**

| Question | Answer |
|---|---|
| What is it for? | Repeat work. `for` visits items, `while` repeats as long as a test holds, and `loop` runs until a `break` |
| How do you write it? | `for &x in items { .. }`, `for i in 0..n { .. }`, `while left > 0 { .. }`, `let v = loop { break 7; };` |
| What must you prove? | In a contract exercise, an **invariant**, a fact that every pass keeps, and for `while` and `loop` a **measure**, a number that shrinks. Chapters 11 and 13 show how |
| What does a contract see? | Nothing of the loop itself. What you know afterward is the invariant, and that the test failed. After a `break`, you know what held at the `break` |
| What differs from Rust? | The same syntax. `0..n` stops before `n`, and `0..=n` includes it |
| What goes wrong first? | A `continue` that skips the line which makes progress, so the loop never ends |

**More practice:** [Loops](https://gymhub.dev/gyms/rust/rust_loops) in the Rust course.

**Predict** · Replace the slice with `&[]`. What gets printed?

<details><summary>Show the reasoning</summary>

The loop visits no readings. The initial `count` of 0 reaches `println!` unchanged.

</details>

## Stop at the end marker
id: scan_sum
difficulty: easy
minutes: 9
summary: Skip placeholders and stop at the first terminator.
concepts: for, break, continue, accumulator

Sum nonzero bytes up to the first 255, which marks the end and contributes nothing. Skip zero placeholders. Cap the running total at 255. For `[5, 0, 7, 255, 9]` return 12. Without a marker, use the whole slice.

### Hints
- Test for the marker before adding the next value.
- One branch continues, another breaks, and the remaining path updates the sum.

### Starter
```rattle
pub fn solve(data: &[u8]) -> u8 {
    let mut n = 0u8;
    for &v in data {
        n = n.saturating_add(v);
    }
    n
}
```

### Solution
```rattle
pub fn solve(data: &[u8]) -> u8 {
    let mut n: u8 = 0;
    for &v in data {
        if v == 0 { continue; }
        if v == 255 { break; }
        n = n.saturating_add(v);
    }
    n
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(data):
    return min(255, sum(data[:data.index(255)] if 255 in data else data))

def cases():
    return [dict(zip(['data'], values)) for values in [
        ([5, 0, 7, 255, 9],),
        ([],),
        ([255, 1],),
        ([5, 0, 3],),
        ([200, 60],),
        ([0, 0],),
        ([2, 255, 255],),
    ]]

def build():
    return Problem(slug="scan_sum", title="Stop at the end marker", difficulty="easy",
                   summary="Skip placeholders and stop at the first terminator.", params=['data'],
                   reference=reference, functional_cases=cases)
```

### Editorial
The running sum always equals the sum of the bytes seen so far. A zero leaves it unchanged. The scan visits each byte at most once and stores a single number.

```rattle
pub fn solve(data: &[u8]) -> u8 {
    let mut n: u8 = 0;
    for &v in data {
        if v == 0 { continue; }
        if v == 255 { break; }
        n = n.saturating_add(v);
    }
    n
}
```

## Return a value from a loop
id: iterator_exit
minutes: 6
summary: Call next on a mutable iterator and use break to return a value from the loop.
concepts: loop, next, Option, match

A `for` loop calls `next` for you. Call it yourself when the loop has to produce an answer. `next` returns `Some(item)` or `None`, and `break value` ends a `loop` with that value.

Give `None` its own arm. If you leave it out, the `match` doesn’t compile. If you cover it with `_ => continue`, a search that finds nothing never ends.

```rattle
#[unconfined]
fn main() {
    let data = [3u8, 0, 7];
    let mut it = data.iter();
    let found = loop {
        match it.next() {
            Some(&0) => break true,
            Some(_) => continue,
            None => break false,
        }
    };
    println!("{}", found);
}
```

**Expected output**

```text
true
```

**Step by step**

1. The first call yields `Some(&3)`. The second arm requests another pass.
2. The next call finds a zero. The loop gives `true` to `found`.
3. The loop ends without inspecting 7. Both exits supply a Boolean.

**More practice:** [Iterators](https://gymhub.dev/gyms/rust/rust_iterators) in the Rust course.

**Predict** · Replace 0 with 5. Which arm ends the loop?

<details><summary>Show the reasoning</summary>

After 3, 5 and 7, the iterator returns `None`. The last arm breaks with `false`.

</details>

## Break with the first alarm value
id: first_alarm
difficulty: medium
minutes: 10
summary: Pull values until you find the first reading above the limit.
concepts: loop, next, guards, Option

Return the first reading strictly above `limit` or 0 if there is none. For `[4, 8, 6, 10]` and limit 6, return 8. Use a mutable iterator and a `loop` expression. `next()` returns `Some(&byte)` or `None`.

### Hints
- Consume one item at the top of every pass. A guard can check the value inside `Some`.
- Break with the reading on success and with zero on exhaustion. A smaller reading should keep the loop going.

### Starter
```rattle
pub fn solve(data: &[u8], limit: u8) -> u8 {
    let mut iter = data.iter();
    match iter.next() {
        Some(&v) => v,
        None => 0,
    }
}
```

### Solution
```rattle
pub fn solve(data: &[u8], limit: u8) -> u8 {
    let mut iter = data.iter();
    loop {
        match iter.next() {
            Some(&v) if v > limit => break v,
            Some(_) => continue,
            None => break 0,
        }
    }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(data, limit):
    return next((v for v in data if v > limit), 0)

def cases():
    return [dict(zip(['data', 'limit'], values)) for values in [
        ([4, 8, 6, 10], 6),
        ([], 2),
        ([3, 3], 3),
        ([9, 10], 8),
        ([255], 255),
        ([0, 1], 0),
        ([4, 3, 2], 8),
    ]]

def build():
    return Problem(slug="first_alarm", title="Break with the first alarm value", difficulty="medium",
                   summary="Pull values until you find the first reading above the limit.", params=['data', 'limit'],
                   reference=reference, functional_cases=cases)
```

### Editorial
The iterator cursor advances even on the continue path. At most one more call than the number of readings is needed, including a possible final None. Taking the maximum instead would return the largest reading, which may come later than the first alarm.

```rattle
pub fn solve(data: &[u8], limit: u8) -> u8 {
    let mut iter = data.iter();
    loop {
        match iter.next() {
            Some(&v) if v > limit => break v,
            Some(_) => continue,
            None => break 0,
        }
    }
}
```

## Make progress explicit
id: progress_measure
minutes: 8
summary: Find a quantity that shrinks on every repeat or call.
concepts: while, recursion, invariants, measures

A loop invariant explains what stays true. A measure explains why the work ends. For example, count the decimal digits of a byte.

```rattle
fn digits_in(value: u8) -> u8 {
    let mut n = value;
    let mut digits = 1u8;
    while n >= 10 {
        n = n / 10;
        digits = digits.saturating_add(1);
    }
    digits
}

#[unconfined]
fn main() {
    println!("{} {}", digits_in(208), digits_in(0));
}
```

**Expected output**

```text
3 1
```

**Step by step**

1. Initialize `digits` to 1 because even zero has a one-digit representation.
2. For 208, divide by 10 twice. The remaining value goes from 208 to 20 to 2 while the count grows from 1 to 3.
3. At 2 the guard fails. For the second call, 0 fails that guard immediately and the original count survives.

For 208, the pairs `(n, digits)` are `(208, 1)`, `(20, 2)` and `(2, 3)`. The original number has the digits of `n` plus the digits already removed. Each division removes one digit. The guard makes `n` strictly smaller after the step. Starting with one digit correctly handles zero.

**Recursion** uses another function call to process the smaller input. Give the function a base case that returns directly and a recursive case that moves toward it. Each call waits for the call that it made, so a three-digit number has three calls open at once. The loop keeps the same information in two locals. For large inputs, call depth matters because each pending call can occupy stack space.

**Checked now, proved later.** A practice function can pass the checker without proving it terminates. Chapters 11 and 13 put the invariant and the measure into a proof that the checker accepts. In the labs on loops and recursion in this chapter, write down a measure before you press Run. A timeout is evidence that a run took too long, never a proof of nontermination.

**More practice:** [Loops](https://gymhub.dev/gyms/rust/rust_loops) in the Rust course.

**Predict** · Why does 100 take one more iteration than 99?

<details><summary>Show the reasoning</summary>

99 goes directly to 9 in one division. 100 goes to 10, which still passes `n >= 10`, then to 1. The extra division raises the count from two to three digits.

</details>

**Quick check** · A function on `u8` stops at zero and otherwise calls itself with a new value. Which expression strictly decreases for every positive input?

- `n / 2`
- `n % 10`
- `n.max(1)`

<details><summary>Check your answer</summary>

Integer division by two takes every positive byte to a smaller byte, including 1 to 0. At 1 both other expressions give 1 and would repeat the same call.

</details>

## Find the largest common pallet size
id: common_size
difficulty: medium
minutes: 12
summary: Compute a greatest common divisor by repeated remainders.
concepts: Euclidean algorithm, while, remainder

Given two counts return the largest positive group size dividing both. Adopt `gcd(0, 0) = 0`. Use Euclid’s algorithm. For 48 and 18, the pairs become (18, 12), (12, 6), (6, 0), so return 6.

### Hints
- `let (mut x, mut y) = (a, b);` creates two variables at once.
- Replacing a pair by the second number and the remainder preserves its common divisors.
- Guard the divisor before `%` and save the remainder before overwriting the first number.

### Starter
```rattle
pub fn solve(a: u8, b: u8) -> u8 {
    let (mut x, mut y) = (a, b);
    x.min(y)
}
```

### Solution
```rattle
pub fn solve(a: u8, b: u8) -> u8 {
    let (mut x, mut y) = (a, b);
    while y != 0 {
        let r = x % y;
        x = y;
        y = r;
    }
    x
}
```

### Files
```python file=problem.py
from math import gcd
from gymkit.spec import Problem

def reference(a, b):
    return gcd(a, b)

def cases():
    return [dict(zip(['a', 'b'], values)) for values in [
        (48, 18),
        (18, 48),
        (0, 0),
        (0, 7),
        (7, 0),
        (255, 85),
        (34, 55),
        (7, 7),
        (254, 255),
    ]]

def build():
    return Problem(slug="common_size", title="Find the largest common pallet size", difficulty="medium",
                   summary="Compute a greatest common divisor by repeated remainders.", params=['a', 'b'],
                   reference=reference, functional_cases=cases)
```

### Editorial
Every divisor of both values divides the remainder, and a divisor of the second value and remainder divides the first. The nonzero divisor strictly decreases. The loop uses constant space and logarithmically many remainder operations.

```rattle
pub fn solve(a: u8, b: u8) -> u8 {
    let (mut x, mut y) = (a, b);
    while y != 0 {
        let r = x % y;
        x = y;
        y = r;
    }
    x
}
```

## Trace a recursive call and its return
id: decimal_recursion
minutes: 6
summary: Reduce a decimal number by one digit on each recursive call.
concepts: recursion, base case, division

Find the first decimal digit of a number. If the number has one digit, that digit is the answer. Otherwise drop the last digit and ask the same question again.

```rattle
fn leading(n: u8) -> u8 {
    if n < 10 { return n; }
    leading(n / 10)
}

#[unconfined]
fn main() {
    println!("{} {}", leading(208), leading(0));
}
```

**Expected output**

```text
2 0
```

**Step by step**

1. 208 calls the same function with 20. Integer division removes the final digit.
2. 20 calls it with 2. The base case returns 2 through both waiting calls.
3. Zero is already a single digit and needs no recursive call.

**Predict** · What goes wrong if the condition becomes `n < 9` for input 9?

<details><summary>Show the reasoning</summary>

9 misses the base case and calls `leading(0)`. It returns 0 even though the first digit was 9.

</details>

## Sum the digits recursively
id: digit_sum
difficulty: medium
minutes: 10
summary: Split decimal digits into a final digit and a smaller prefix.
concepts: recursion, base case, helper functions

Implement the local helper `sum`. Return the sum of the decimal digits of a byte, for example `208 → 10` and `0 → 0`. Call the helper recursively on the prefix, then add the last digit.

### Hints
- A single digit is its own sum.
- Use `n / 10` for the prefix and `n % 10` for the last digit. A saturating addition is safe for any byte result.

### Starter
```rattle
pub fn solve(value: u8) -> u8 {
    fn sum(n: u8) -> u8 {
        n % 10
    }
    sum(value)
}
```

### Solution
```rattle
pub fn solve(value: u8) -> u8 {
    fn sum(n: u8) -> u8 {
        if n < 10 { return n; }
        (n % 10).saturating_add(sum(n / 10))
    }
    sum(value)
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(value):
    return sum(map(int, str(value)))

def cases():
    return [dict(zip(['value'], values)) for values in [
        (208,),
        (0,),
        (9,),
        (10,),
        (100,),
        (199,),
        (255,),
    ]]

def build():
    return Problem(slug="digit_sum", title="Sum the digits recursively", difficulty="medium",
                   summary="Split decimal digits into a final digit and a smaller prefix.", params=['value'],
                   reference=reference, functional_cases=cases)
```

### Editorial
The recursive call sees a strictly smaller number whenever the base case does not apply. A byte has at most three decimal digits, so even the loose upper bound 27 fits. Saturation never affects this result.

```rattle
pub fn solve(value: u8) -> u8 {
    fn sum(n: u8) -> u8 {
        if n < 10 { return n; }
        (n % 10).saturating_add(sum(n / 10))
    }
    sum(value)
}
```

## Who owns the value now?
id: rust_quick_ownership
minutes: 10
summary: Refresh moves, shared borrows and exclusive borrows with one list of crates.
concepts: Rust refresher, moves, borrowing, references

Rattle takes its ownership rules from Rust. If you know them, skim the table and go on to the exercise. If they’re new, this page is enough for the next chapters, and [Ownership and moves](https://gymhub.dev/gyms/rust/ownership) in the Rust course has many more exercises.

Every value has one owner. When you pass a value to a function, you choose between three deals.

```rattle
fn total(items: &[u8]) -> u8 {
    let mut sum: u8 = 0;
    for &n in items {
        sum = sum.saturating_add(n);
    }
    sum
}

fn add_label(items: &mut Vec<u8>, label: u8) {
    items.push(label);
}

fn close(items: Vec<u8>) -> usize {
    items.len()
}

#[unconfined]
fn main() {
    let mut crates = vec![3, 4];
    println!("{}", total(&crates));
    add_label(&mut crates, 9);
    println!("{:?}", crates);
    println!("{}", close(crates));
}
```

**Expected output**

```text
7
[3, 4, 9]
3
```

**Step by step**

1. `total(&crates)` lends the list for reading. `main` still owns it afterward.
2. `add_label(&mut crates, 9)` lends it for writing. Nobody else can look at the list during the call, and `main` sees the change.
3. `close(crates)` gives the list away. The memory is freed at the end of `close`, and `main` can’t use `crates` again.

`Vec<u8>` is a list of bytes that can grow, and `vec![3, 4]` builds one. `usize` is the unsigned type for lengths and positions. `{:?}` prints a value in its debug form. Lists have one, and `{}` doesn’t work for them.

| The parameter’s type | The caller writes | The function may | Afterward the caller |
|---|---|---|---|
| `&T` | `&x` | Read | Still has `x`, unchanged |
| `&mut T` | `&mut x` | Read and change | Still has `x`, perhaps changed |
| `T` | `x` | Do anything, including destroy it | No longer has `x` |
| `T`, for a small type such as `u8` or `bool` | `x` | Do anything with its copy | Still has `x`, unchanged |

The last row needs a type that is `Copy`. Numbers, `bool`, `char` and shared references are. `Vec`, `String` and `Box` aren’t.

**Two rules for borrows.** At any time a value has either any number of `&` borrows or a single `&mut` borrow. And no borrow may outlive the value. The compiler checks both, so a proof about a function never has to worry that somebody else changes a list while it works.

**Lifetimes.** A name such as `'a` stands for how long a borrow lasts. You mostly leave it out. You write it when a function returns a borrow and has more than one candidate for where it came from: `fn pick<'a>(x: &'a [u8], y: &'a [u8]) -> &'a [u8]`. See [Lifetimes](https://gymhub.dev/gyms/rust/rust_lifetimes).

**Predict** · What happens if `main` calls `total(&crates)` once more after `close(crates)`?

<details><summary>Show the reasoning</summary>

It doesn’t compile. `close` took ownership, so there is no list left to lend. Call `total` before `close`, or let `close` borrow the list instead.

</details>

## Repair an undo log
id: undo_log
difficulty: easy
minutes: 8
summary: Choose the right kind of parameter for a helper that changes a list.
concepts: borrowing, mutable references, Vec

An editor keeps a log of the keys you pressed. A nonzero event adds that key to the log. A zero means “undo” and removes the latest key. An undo on an empty log does nothing. Return the log after all events.

For `[5, 6, 0, 7]` return `[5, 7]`.

The starter doesn’t compile. Its helper takes the log away from the loop. Read the error, then change what `apply` receives and what the loop passes. Keep the helper.

### Hints
- Who owns `log` after the first call to `apply`?
- The helper has to change a list that the loop keeps using. Which row of the table fits?
- Write `log: &mut Vec<u8>` in the helper and `&mut log` at the call.

### Starter
```rattle
pub fn solve(events: &[u8]) -> Vec<u8> {
    fn apply(mut log: Vec<u8>, event: u8) {
        if event == 0 {
            log.pop();
        } else {
            log.push(event);
        }
    }

    let mut log = Vec::new();
    for &event in events {
        apply(log, event);
    }
    log
}
```

### Solution
```rattle
pub fn solve(events: &[u8]) -> Vec<u8> {
    fn apply(log: &mut Vec<u8>, event: u8) {
        if event == 0 {
            log.pop();
        } else {
            log.push(event);
        }
    }

    let mut log = Vec::new();
    for &event in events {
        apply(&mut log, event);
    }
    log
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(events):
    log = []
    for event in events:
        if event:
            log.append(event)
        elif log:
            log.pop()
    return log

def cases():
    return [dict(zip(['events'], values)) for values in [
        ([5, 6, 0, 7],),
        ([],),
        ([0, 0, 4],),
        ([1, 2, 0, 0, 0, 3],),
        ([9, 9, 9],),
        ([255, 0],),
    ]]

def build():
    return Problem(slug="undo_log", title='Repair an undo log', difficulty="easy",
                   summary='Choose the right kind of parameter for a helper that changes a list.',
                   params=['events'], reference=reference, functional_cases=cases)
```

### Editorial
The helper changes a list that outlives the call, so it borrows the list exclusively. Each iteration lends the log again, and the borrow ends when `apply` returns.

Taking the `Vec` and returning it would also work: `log = apply(log, event)`. That style says that the helper may replace the whole list. The `&mut` says that it only edits it.

`pop` on an empty list returns `None`, so an undo with nothing to undo needs no test.

```rattle
pub fn solve(events: &[u8]) -> Vec<u8> {
    fn apply(log: &mut Vec<u8>, event: u8) {
        if event == 0 {
            log.pop();
        } else {
            log.push(event);
        }
    }

    let mut log = Vec::new();
    for &event in events {
        apply(&mut log, event);
    }
    log
}
```

## Describe data with structs, enums and traits
id: rust_quick_types
minutes: 12
summary: Refresh how Rust models a choice, a record and a shared ability.
concepts: Rust refresher, struct, enum, match, trait, generics

A struct holds several values at once. An enum holds one of several alternatives. A trait names an ability that different types can have. This page shows all three together, and chapter 8 practices each of them. The Rust course has more on [structs](https://gymhub.dev/gyms/rust/rust_structs) and [traits](https://gymhub.dev/gyms/rust/rust_traits).

A garage charges a car by the hour and a bike a flat fee. A lost ticket costs the daily maximum.

```rattle
#[derive(Clone, Copy)]
enum Vehicle {
    Bike,
    Car { hours: u8 },
    LostTicket,
}

trait Priced {
    fn price(&self) -> u8;
}

impl Priced for Vehicle {
    fn price(&self) -> u8 {
        match *self {
            Vehicle::Bike => 2,
            Vehicle::Car { hours } => hours.saturating_mul(3).min(40),
            Vehicle::LostTicket => 40,
        }
    }
}

#[derive(Clone, Copy)]
struct Season {
    monthly: u8,
}

impl Priced for Season {
    fn price(&self) -> u8 {
        self.monthly
    }
}

fn dearer<A: Priced, B: Priced>(a: &A, b: &B) -> u8 {
    a.price().max(b.price())
}

#[unconfined]
fn main() {
    println!("{}", Vehicle::Car { hours: 4 }.price());
    println!("{}", Vehicle::Bike.price());
    println!("{}", dearer(&Season { monthly: 35 }, &Vehicle::LostTicket));
}
```

**Expected output**

```text
12
2
40
```

**Step by step**

1. A `Vehicle` is exactly one of three things. Only `Car` carries a number, so no code can ask for the hours of a bike.
2. `match` takes the value apart. `self` is a reference, so `*self` is the vehicle behind it. Each arm names what it needs, such as `hours`.
3. `Season` is a different type with the same ability. `dearer` accepts any two types that have `Priced`.

| To say | Write | Watch out for |
|---|---|---|
| “All of these” | `struct S { a: u8, b: u8 }` | In Rattle a struct or enum also needs `#[derive(Drop)]` if you let it go out of scope |
| “One of these” | `enum E { A, B(u8), C { n: u8 } }` | A `match` must cover every variant |
| “Belongs to this type” | `impl S { fn f(&self) { .. } }` | `&self` reads, `&mut self` changes, `self` uses up |
| “Can do this” | `trait T { fn f(&self); }` | Each type needs its own `impl T for S` |
| “Any type that can” | `fn g<A: T>(a: &A)` | The body may use only what `T` offers |

**What does derive do?** `#[derive(Clone, Copy)]` asks the compiler to write the code that copies a value, field by field.

**One difference from Rust.** These types derive `Copy`, so nothing has to be cleaned up. In Rust you could leave every derive out. Rattle refuses to lose a value silently unless its type says that this is fine. Chapter 16 turns that rule into a tool.

**Predict** · You add a variant `Vehicle::Truck`. Which line stops compiling?

<details><summary>Show the reasoning</summary>

The `match` in `price`, because it no longer covers every variant. That is the reason to avoid a `_` arm on your own enums. With one, the truck would silently get some other vehicle’s price.

</details>

## Drive a turnstile
id: turnstile
difficulty: medium
minutes: 12
summary: Model a small state machine with an enum and match on state and event together.
concepts: enum, match, tuples, state machine

A turnstile is locked or open. Read a list of events and return how many people got through.

| State | Event | What happens |
|---|---|---|
| Locked | 1, a coin | It opens |
| Locked | 2, a push | Nothing |
| Open | 1, a coin | It stays open |
| Open | 2, a push | One person passes, and it locks |
| Either | 9, an alarm | It locks and ignores all later events |

Ignore any other event. The turnstile starts locked, and the count stops at 255. For `[1, 2, 2, 1, 1, 2]` return 2.

Use an enum for the state. The starter tracks only a `bool`, and it has no way to remember an alarm.

### Hints
- How many states does the table really have? The alarm changes what later events do. Declare the enum at the top of `solve`, with `#[derive(Clone, Copy)]` on the line above it.
- Match on a pair: `match (gate, event) { (Gate::Locked, 1) => .., .. }`.
- Let every arm give the next state, so that the loop body is `gate = match (gate, event) { .. };`. Put the arm for the alarm first, and one `(same, _) => same` last.

### Starter
```rattle
pub fn solve(events: &[u8]) -> u8 {
    let mut open = false;
    let mut passed: u8 = 0;
    for &event in events {
        if event == 1 {
            open = true;
        } else if event == 2 && open {
            passed = passed.saturating_add(1);
            open = false;
        }
    }
    passed
}
```

### Solution
```rattle
pub fn solve(events: &[u8]) -> u8 {
    #[derive(Clone, Copy)]
    enum Gate {
        Locked,
        Open,
        Sealed,
    }

    let mut gate = Gate::Locked;
    let mut passed: u8 = 0;
    for &event in events {
        gate = match (gate, event) {
            (_, 9) => Gate::Sealed,
            (Gate::Locked, 1) => Gate::Open,
            (Gate::Open, 2) => {
                passed = passed.saturating_add(1);
                Gate::Locked
            }
            (same, _) => same,
        };
    }
    passed
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(events):
    is_open, passed = False, 0
    for event in events:
        if event == 9:
            break
        if event == 1:
            is_open = True
        elif event == 2 and is_open:
            is_open = False
            passed = min(255, passed + 1)
    return passed

def cases():
    return [dict(zip(['events'], values)) for values in [
        ([1, 2, 2, 1, 1, 2],),
        ([],),
        ([2, 2, 2],),
        ([1, 2, 9, 1, 2],),
        ([1, 9, 2],),
        ([1, 7, 2, 0, 1, 2],),
        ([9],),
    ]]

def build():
    return Problem(slug="turnstile", title='Drive a turnstile', difficulty="medium",
                   summary='Model a small state machine with an enum and match on state and event together.',
                   params=['events'], reference=reference, functional_cases=cases)
```

### Editorial
The table hides a third state, `Sealed`. No event leaves it, so the last arm covers it without a special case.

With two `bool`s, `open` and `sealed`, the program could also hold “open and sealed”, which means nothing. The enum has only the states that exist. That matters more once you prove things, because a proof has to deal with every value that a type allows.

```rattle
pub fn solve(events: &[u8]) -> u8 {
    #[derive(Clone, Copy)]
    enum Gate {
        Locked,
        Open,
        Sealed,
    }

    let mut gate = Gate::Locked;
    let mut passed: u8 = 0;
    for &event in events {
        gate = match (gate, event) {
            (_, 9) => Gate::Sealed,
            (Gate::Locked, 1) => Gate::Open,
            (Gate::Open, 2) => {
                passed = passed.saturating_add(1);
                Gate::Locked
            }
            (same, _) => same,
        };
    }
    passed
}
```

## Pass errors up and items along
id: rust_quick_errors
minutes: 10
summary: Refresh Result, the question mark, closures and iterator chains.
concepts: Rust refresher, Result, Option, iterators, closures

Two habits make Rust code short: chains that pass items along, and `?`, which passes errors up. This is the last page of the refresher. For more, see [iterators](https://gymhub.dev/gyms/rust/rust_iterators) and [Result](https://gymhub.dev/gyms/rust/rust_result) in the Rust course.

A sensor sends zeros until it is ready. Take its first real reading, and refuse one above the limit.

Two enums from the standard library carry the outcomes. `Option<T>` is `Some(value)` or `None`: a value that may be missing. `Result<T, E>` is `Ok(value)` or `Err(error)`: a step that may fail, with the reason.

```rattle
#[derive(Debug, Drop)]
enum Fault {
    Missing,
    TooBig(u8),
}

fn first_reading(data: &[u8], limit: u8) -> Result<u8, Fault> {
    let value = data.iter().copied().find(|&v| v != 0).ok_or(Fault::Missing)?;
    if value > limit {
        return Err(Fault::TooBig(value));
    }
    Ok(value)
}

#[unconfined]
fn main() {
    println!("{:?}", first_reading(&[0, 7], 9));
    println!("{:?}", first_reading(&[0, 0], 9));
    println!("{:?}", first_reading(&[0, 12], 9));
}
```

**Expected output**

```text
Ok(7)
Err(Missing)
Err(TooBig(12))
```

`#[derive(Debug, Drop)]` gives the type two abilities: `{:?}` can print it, and it may go out of scope.

**Step by step**

1. `data.iter()` visits references, and `copied()` turns them into bytes. `find` runs the closure `|&v| v != 0` until it says `true`, and gives an `Option`.
2. `ok_or(Fault::Missing)` turns `None` into an error, so the type is now `Result<u8, Fault>`.
3. `?` unwraps `Ok(v)` to `v`. On `Err(e)` it returns `Err(e)` from `first_reading` at once.

| You have | You want | Write |
|---|---|---|
| `Option<T>` | A default instead of `None` | `x.unwrap_or(0)` |
| `Option<T>` | An error instead of `None` | `x.ok_or(e)` |
| `Result<T, E>` | The value, or leave with the error | `x?` |
| `Result<T, E>` | Another type of error | `x.map_err(\|e\| ..)` |
| An iterator | Another item for each item | `.map(\|x\| ..)` |
| An iterator | Only some items | `.filter(\|x\| ..)` |
| An iterator | A list | `.collect::<Vec<_>>()` |

A closure such as `|&v| v != 0` is a function written in place. One such as `|&v| v > limit` also uses a variable around it. It borrows such variables if that is enough for its body. With `move` in front it always takes them.

**When you need a proof, prefer a loop.** Chains are fine in the practice exercises, which need no invariant. In the proof chapters you will mostly write `for` loops, because it is easier to say what is true between two passes of a loop than inside a chain of closures.

**Predict** · What does `first_reading(&[], 9)` return?

<details><summary>Show the reasoning</summary>

`Err(Missing)`. `find` on an empty slice gives `None`, the same as for a slice of zeros. If callers must tell those two apart, the function needs a third kind of fault.

</details>

**Chapter check** · What is the final value of `seen`?

```
let mut seen = 0u8;
for reading in [0u8, 6, 0, 4, 9, 8] {
    if reading == 0 { continue; }
    if reading == 9 { break; }
    seen = seen.saturating_add(1);
}
```

<details><summary>Check your answer</summary>

Both zeros skip the increment. The readings 6 and 4 each add one. The 9 ends the loop before the increment, so the 8 is never visited. `seen` ends at 2.

</details>

## Open a message envelope
id: open_envelope
difficulty: medium
minutes: 12
summary: Validate a header in order and let the question mark carry each failure out.
concepts: Result, question mark, slices, get

A message starts with a version byte and a length byte. The payload follows. Return the largest payload byte, or a code that says what is wrong. Check in this order:

| Problem | Return |
|---|---|
| The version or the length byte is missing | 250 |
| The version isn’t 1 | 251 |
| The payload’s real length differs from the length byte | 252 |
| The payload is empty | 253 |

`[1, 3, 4, 9, 2]` returns 9. Payload bytes in the tests stay below 250.

The outer function is ready. Complete `open`, which returns a `Result`, and use `?` where a step can fail. Don’t index with `[ ]` where the index may be missing.

### Hints
- `message.get(0)` gives an `Option<&u8>`, a reference that may be missing. `ok_or(250u8)?` leaves the reference, and the `*` in front reads the byte behind it.
- `message.get(2..)` gives the rest as an optional slice. It is `None` only when fewer than two bytes exist.
- A slice’s `len()` is a `usize`, so compare it with `length as usize`.
- The largest item is `payload.iter().copied().max()`, which is `None` for an empty payload.

### Starter
```rattle
pub fn solve(message: &[u8]) -> u8 {
    fn open(message: &[u8]) -> Result<u8, u8> {
        let version = *message.get(0).ok_or(250u8)?;
        Ok(version)
    }

    match open(message) {
        Ok(peak) => peak,
        Err(code) => code,
    }
}
```

### Solution
```rattle
pub fn solve(message: &[u8]) -> u8 {
    fn open(message: &[u8]) -> Result<u8, u8> {
        let version = *message.get(0).ok_or(250u8)?;
        let length = *message.get(1).ok_or(250u8)?;
        let payload = message.get(2..).ok_or(250u8)?;
        if version != 1 {
            return Err(251);
        }
        if payload.len() != length as usize {
            return Err(252);
        }
        payload.iter().copied().max().ok_or(253u8)
    }

    match open(message) {
        Ok(peak) => peak,
        Err(code) => code,
    }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(message):
    if len(message) < 2:
        return 250
    if message[0] != 1:
        return 251
    if len(message) - 2 != message[1]:
        return 252
    return max(message[2:], default=253)

def cases():
    return [dict(zip(['message'], values)) for values in [
        ([1, 3, 4, 9, 2],),
        ([],),
        ([2],),
        ([2, 0],),
        ([1, 2, 7],),
        ([1, 1, 7, 8],),
        ([1, 0],),
        ([1, 1, 0],),
        ([3, 9, 1],),
    ]]

def build():
    return Problem(slug="open_envelope", title='Open a message envelope', difficulty="medium",
                   summary='Validate a header in order and let the question mark carry each failure out.',
                   params=['message'], reference=reference, functional_cases=cases)
```

### Editorial
Each step either produces what the next one needs or leaves with a code. The happy path reads from top to bottom, and the order of the checks matches the table.

`[2]` returns 250 and not 251. The version is wrong there too, but the table asks about missing bytes first. When two errors apply at once, the order is part of the specification.

With `message[1]` in place of `get`, the checker would ask you to prove that the index exists. That is often the better design in Rattle, and the next chapters do it. Here a missing byte is an ordinary input, so a `Result` fits.

```rattle
pub fn solve(message: &[u8]) -> u8 {
    fn open(message: &[u8]) -> Result<u8, u8> {
        let version = *message.get(0).ok_or(250u8)?;
        let length = *message.get(1).ok_or(250u8)?;
        let payload = message.get(2..).ok_or(250u8)?;
        if version != 1 {
            return Err(251);
        }
        if payload.len() != length as usize {
            return Err(252);
        }
        payload.iter().copied().max().ok_or(253u8)
    }

    match open(message) {
        Ok(peak) => peak,
        Err(code) => code,
    }
}
```

# 4 · Numbers, bits and casts
Pick a type that holds every step of a calculation and prove that nothing overflows.

## Primitives and bit fields
id: byte_fields
minutes: 8
summary: Read two small numbers packed into one byte.
concepts: integers, bool, tuple, shifts, masks

A scanner squeezes two numbers into a tag. The high four bits encode a zone and the low four encode a lane. Each group of four bits can represent 0 through 15.

Choose a type before doing arithmetic. The `u` in `u8` means unsigned. The 8 counts bits. A `u16` holds 0 through 65,535 and an `i8` holds −128 through 127. Use `usize` for a slice index. A comparison gives a `bool`, either `true` or `false`. A tuple like `(u8, bool)` keeps two values of different types together.

```rattle
#[unconfined]
fn main() {
    let tag = 0b1011_0010u8;
    let zone = tag >> 4;
    let lane = tag & 0b0000_1111;
    let reading = (zone, lane == 2);
    println!("{:?}", reading);
}
```

**Expected output**

```text
(11, true)
```

**Step by step**

1. Read `0b1011_0010u8` as a byte written in binary. The underscore groups the digits without changing the value.
2. Shift right by four to get `1011`, or 11. Apply the mask to the original tag to keep `0010`, or 2.
3. Build a pair from the zone and the comparison `lane == 2`. The debug formatter `{:?}` shows both fields together.

For tag 255 both fields are 15, so even their sum fits in one byte.

**Practice with bindings.** `let tag = tag >> 4;` introduces a new binding that hides the first one. The low bits are then unavailable by that name. To keep both fields, bind `zone` separately. To change a single counter in place, start it with `let mut`.

**Predict** · Change the low four bits to `1111`. What tuple will you see?

<details><summary>Show the reasoning</summary>

The high bits still give zone 11. The new lane is 15, so `lane == 2` becomes false. The result is `(11, false)`.

</details>

## Decode a packed routing tag
id: split_tag
difficulty: easy
minutes: 7
summary: Extract two four-bit fields and add them.
concepts: u8, bitwise AND, shift

The high four bits hold the zone, the low four hold the lane. Return their sum. For 178 (binary `1011_0010`) return 13. Test a tag with just one high bit, then one with all bits set.

### Hints
- Shifting right by four extracts the zone.
- Mask the original byte with 15 for the lane.

### Starter
```rattle
pub fn solve(tag: u8) -> u8 {
    // Read the high and low fields separately.
    0
}
```

### Solution
```rattle
pub fn solve(tag: u8) -> u8 {
    let zone = tag >> 4;
    let lane = tag & 15;
    zone.saturating_add(lane)
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(tag):
    return tag // 16 + tag % 16

def cases():
    return [dict(zip(['tag'], values)) for values in [
        (178,),
        (0,),
        (1,),
        (15,),
        (16,),
        (128,),
        (240,),
        (255,),
    ]]

def build():
    return Problem(slug="split_tag", title="Decode a packed routing tag", difficulty="easy",
                   summary="Extract two four-bit fields and add them.", params=['tag'],
                   reference=reference, functional_cases=cases)
```

### Editorial
Shifting an unsigned byte right by four divides it by 16. The mask keeps the remainder. Each field is at most 15, so saturation never changes this sum.

```rattle
pub fn solve(tag: u8) -> u8 {
    let zone = tag >> 4;
    let lane = tag & 15;
    zone.saturating_add(lane)
}
```

## Integers: a reference card
id: integer_card
minutes: 14
summary: Pick a width, cross between types and read signed numbers in a contract.
concepts: integer types, casts, signed arithmetic, reference card

This page is a card to come back to. It answers the same six questions that the other cards in this course answer. The program shows the answers at work.

```rattle
#[total]
fn drift(start: i16, change: i16) -> i16
    requires { (pos 0 ≤ℤ start) × (start ≤ℤ pos 100) }
    requires small { (pos 0 -ℤ pos 100 ≤ℤ change) × (change ≤ℤ pos 100) }
    ensures { result ≡ start +ℤ change }
{
    start + change
}

#[total]
fn low_byte(n: u16) -> u8
    ensures { result ≡ n % 256 }
{
    (n % 256) as u8
}

#[unconfined]
fn main() {
    println!("{} {}", drift(5, -12), low_byte(300));
    println!("{} {} {}", -7i16 / 2, -7i16 % 2, (-7i16).rem_euclid(2));
    println!("{:?} {}", u8::try_from(300u16), 200u8.wrapping_add(100));
}
```

**Expected output**

```text
-7 44
-3 -1 1
Err(TryFromIntError(PosOverflow)) 44
```

**Step by step**

1. `drift` works on signed numbers. In a contract a constant is written `pos 100`, and −100 is the difference `pos 0 -ℤ pos 100`. The two `requires` clauses keep `start` in 0 to 100 and `change` in −100 to 100, so the checker can see that the sum fits in an `i16`.
2. `low_byte` keeps the low eight bits. After `% 256` the number is below 256, so the cast is allowed. 300 becomes 44.
3. The second line shows what happens to a negative number in a division, and the third shows two ways to handle a number that doesn’t fit.

**What is it for?** Whole numbers with a fixed number of bits. `u8`, `u16`, `u32`, `u64` and `usize` start at 0. `i8` to `i64` and `isize` also hold negative numbers. Use `usize` for positions and lengths, a small type for data that has a known range, and a wider one for a sum on the way to a small result.

**How do you write it?** `7` takes its type from its use, `7u16` has a suffix, and `0b1010`, `0xff` and `1_000` are other spellings. `n as u16` converts.

**What must you prove?** One fact for each operator, wherever you use it. Nothing checks these at run time.

| You write | You prove | If you can’t, consider |
|---|---|---|
| `a + b`, `a * b` | The result fits in the type | A wider type, `checked_add`, `saturating_add`, `wrapping_add` |
| `a - b` | The result fits. For unsigned types that means `b ≤ a` | Test `b <= a` first, `saturating_sub`, `abs_diff` |
| `a / b`, `a % b` | `b` isn’t 0. For signed types the quotient has to fit too, and `-128i8 / -1` doesn’t | Test it, or ask for it in `requires` |
| `-a` | The result fits, and `-(-128i8)` doesn’t | A wider type |
| `a << n`, `a >> n` | `n` isn’t negative and is less than the number of bits | Test it |
| `n as u8` | `n` fits in a `u8` | `n % 256` first, or `u8::try_from(n)` |

**What does a contract see?** A mathematical number without a limit.

| Type | In a contract | Write |
|---|---|---|
| `u8`, `u16`, `usize` | A natural number, `ℕ` | `a + b`, `a - b` (stops at 0), `a ≤ b`, `a < 256` |
| `i8`, `i16`, `i64` | An integer, `ℤ` | `a +ℤ b`, `a -ℤ b`, `a ≤ℤ b`, `pos 100` for the constant 100 |

The second row looks clumsy, and it is there for a reason. On `ℕ` the difference `3 - 5` is 0, and on `ℤ` it is −2. The different signs keep you from mixing up the two.

**What differs from Rust?** Rust’s `300u16 as u8` silently gives 44. Rattle’s `as` is a claim that the number fits, so `300u16 as u8` doesn’t compile. Overflow in `+` panics in a Rust debug build and wraps in a release build. In Rattle it can’t happen in proved code.

**What goes wrong first?** Three things:

- You convert after the overflow. `(a + b) as u16` adds bytes first. Write `a as u16 + b as u16`.
- You divide a negative number. `/` rounds toward zero, so `-7 / 2` is −3 and `-7 % 2` is −1. `rem_euclid` never gives a negative remainder.
- You subtract in a contract and forget that `ℕ` stops at 0. `result ≡ a - b` also holds for `result = 0` whenever `a < b`. If you mean “no underflow”, write `result + b ≡ a`.

**Predict** · Which of these need a proof that a caller must help with: `a.wrapping_add(b)`, `a.checked_add(b)`, `a + b`?

<details><summary>Show the reasoning</summary>

Only `a + b`, for bytes `a` and `b` about which you know nothing. The other two are defined for every input. `wrapping_add` gives the sum modulo 256, and `checked_add` gives `None` when the sum doesn’t fit.

</details>

## Correct a thermometer
id: thermometer
difficulty: medium
minutes: 12
summary: Go below zero on the way and come back to a byte with a proof.
concepts: signed arithmetic, casts, clamping

A thermometer’s reading needs two corrections: add `up`, then subtract `down`. The display shows 0 to 255. Results below 0 show as 0, and results above 255 show as 255. Only the final result is limited. For a reading of 250 with `up` 20 and `down` 30, show 240.

The starter limits every step, so it returns 225 for that reading. Compute the exact sum in a type that can hold it, then limit it once.

In the contract, `base + up - down` is a natural number, so it already stops at 0.

### Hints
- What are the smallest and largest values that `base + up - down` can take? Pick a signed type that holds both.
- `base as i16` turns the byte into a signed number. Compare it with `0` and `255`.
- In the last branch the checker knows that the number is between 0 and 255, so `n as u8` is allowed there.

### Starter
```rattle
#[total]
pub fn solve(base: u8, up: u8, down: u8) -> u8
    ensures { result ≡ min 255 (base + up - down) }
{
    base.saturating_add(up).saturating_sub(down)
}
```

### Solution
```rattle
#[total]
pub fn solve(base: u8, up: u8, down: u8) -> u8
    ensures { result ≡ min 255 (base + up - down) }
{
    let n = base as i16 + up as i16 - down as i16;
    if n < 0 {
        0
    } else if n > 255 {
        255
    } else {
        n as u8
    }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(base, up, down):
    return max(0, min(255, base + up - down))

def cases():
    return [dict(zip(['base', 'up', 'down'], values)) for values in [
        (250, 20, 30),
        (100, 5, 10),
        (0, 0, 1),
        (255, 255, 255),
        (255, 255, 0),
        (0, 0, 255),
        (3, 4, 7),
    ]]

def build():
    return Problem(slug="thermometer", title='Correct a thermometer', difficulty="medium",
                   summary='Go below zero on the way and come back to a byte with a proof.',
                   params=['base', 'up', 'down'], reference=reference, functional_cases=cases)
```

### Editorial
The exact result lies between −255 and 510, and `i16` holds both. Each of the two operators is safe because of those bounds, and the checker works them out from the types of the inputs.

The comparisons do two jobs. They choose the answer, and they give the checker the fact that it needs for `n as u8`.

Limiting early loses information: 250 + 20 becomes 255, and the 15 degrees that were cut off never come back. You could also stay unsigned in a `u16`, add first and use `saturating_sub`. That works because the only subtraction comes last.

```rattle
#[total]
pub fn solve(base: u8, up: u8, down: u8) -> u8
    ensures { result ≡ min 255 (base + up - down) }
{
    let n = base as i16 + up as i16 - down as i16;
    if n < 0 {
        0
    } else if n > 255 {
        255
    } else {
        n as u8
    }
}
```

## Choose a branch before you add
id: byte_math
minutes: 7
summary: Derive a safe branch from the remaining space.
concepts: arithmetic, min, overflow, proof obligations

Suppose two trucks offer 200 and 70 crates. The manifest should show at most 255. It is tempting to write `let combined = first + second;` and clamp the sum afterward.

The sum reaches 270 before the comparison. In Rattle an addition needs a proof that it fits, and a later branch can’t supply it. The checker rejects the function before any example runs.

Start with a subtraction that is always safe. If `first` is a byte, then `255 - first` fits. Call this value `room`. Split on whether `second` exceeds it.

```rattle
fn combine(first: u8, second: u8) -> u8 {
    let room = 255 - first;
    if second > room { 255 } else { first + second }
}

#[unconfined]
fn main() {
    println!("{} {} {}", combine(200, 54), combine(200, 55), combine(200, 70));
}
```

**Expected output**

```text
254 255 255
```

**Step by step**

1. All three calls start at 200. Compute the available room once per call as `255 - 200`, or 55.
2. The offers 54 and 55 both fit. Only these two calls evaluate the ordinary addition.
3. The final offer 70 exceeds the room. That branch returns 255 directly and avoids computing 270 in a byte.

| first | second | room | Safe result |
|---|---|---|---|
| 200 | 54 | 55 | Add to get 254 |
| 200 | 55 | 55 | Add to get 255 |
| 200 | 70 | 55 | Return 255 directly |

A branch is an expression. You can bind it with `let n = if a < b { a } else { b };`. In a contract the corresponding expression is `min a b`. AnTT applies functions with spaces. In `min (a + b) 255` the parentheses group one argument, and the sum can exceed 255.

**Find the boundary.** For any stock there is one offer that just fits and a next one that just doesn’t. Test that pair whenever you change the overflow policy.

**Proof habit.** At each arithmetic operator, write down what the current branch says. For division or remainder you also need a nonzero divisor. For an index you need a position strictly below the length.

**Predict** · With 218 items in stock, how do offers of 37 and 38 differ?

<details><summary>Show the reasoning</summary>

There are 37 slots left. An offer of 37 reaches 255 by addition. An offer of 38 exceeds the space, so the function returns the cap directly.

</details>

## Decide how much fits
id: choose_load
summary: Translate a mathematical minimum into a method call or a branch.
difficulty: easy
minutes: 7
concepts: branches, AnTT application

A forklift offers a batch. Return how many crates the dock takes: all of them if they fit, and otherwise as many as there is room for. With an offer of 6 and room for 8 the result is 6. Swap the inputs and it is still 6.

### Hints
- In the contract, `min offered room` is the smaller of the two. An `if` can pick it, and bytes also have a method of the same name.
- When the offer is larger than the room, which quantity limits acceptance?

### Starter
```rattle
#[total]
pub fn solve(offered: u8, room: u8) -> u8
    ensures { result ≡ min offered room }
{
    offered
}
```

### Solution
```rattle
#[total]
pub fn solve(offered: u8, room: u8) -> u8
    ensures { result ≡ min offered room }
{
    offered.min(room)
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(offered, room):
    return min(offered, room)

def cases():
    return [dict(zip(['offered', 'room'], values)) for values in [(6, 8), (8, 6), (7, 7), (255, 0), (0, 255), (255, 255), (1, 2), (254, 253)]]

def build():
    return Problem(slug="choose_load", title="Decide how much fits", difficulty="easy",
                   summary="branches, AnTT application", params=['offered', 'room'], reference=reference, functional_cases=cases)
```

### Editorial
The core method promises exactly the mathematical minimum in the contract. When the counts tie, both choices give the same byte.

```rattle
#[total]
pub fn solve(offered: u8, room: u8) -> u8
    ensures { result ≡ min offered room }
{
    offered.min(room)
}
```

## Cap the operation that can overflow
id: capped_sum
minutes: 6
summary: Use saturating addition for a counter that must stop at its maximum.
concepts: u8, saturation, overflow

A display with one byte should read 255 when more items arrive than it can count. `saturating_add` stops at the largest value. Writing `(a + b).min(255)` is too late, because `a + b` has already overflowed.

```rattle
#[unconfined]
fn main() {
    let start = 248u8;
    let full = start.saturating_add(12);
    let left = full.saturating_sub(4);
    println!("{} {}", full, left);
}
```

**Expected output**

```text
255 251
```

**Step by step**

1. 248 plus 12 would be 260. The byte counter stops at 255.
2. Subtracting 4 now gives 251. The five excess items were lost.
3. A wider counter would remember 260 and still exceed 255 after the withdrawal.

**Predict** · What if you subtract 4 first and then add 12?

<details><summary>Show the reasoning</summary>

The first step leaves 244. Adding 12 gives 256 mathematically, so the display saturates at 255. Changing the order changed the answer.

</details>

## Repair an overflowing manifest
id: saturating_arrival
difficulty: medium
minutes: 10
summary: Cap a delivery at a limit even when the full sum would overflow.
concepts: saturation, intermediate values, limits

A dock holds at most `limit` crates. Return the stock after a delivery, but never more than `limit`. For stock 40, offer 30 and limit 60 return 60.

The starter adds first, and that sum may not fit in a byte. Keep the arithmetic in `u8` and decide **before** you add whether the offer fits.

### Hints
- How much room is left? That subtraction is safe, because `stock ≤ limit`.
- In the branch that adds, you should already know that the offer fits.
- A second solution uses the method from the last lesson, followed by one more call.

### Starter
```rattle
#[total]
pub fn solve(stock: u8, offered: u8, limit: u8) -> u8
    requires { stock ≤ limit }
    ensures { result ≡ min (stock + offered) limit }
{
    let sum = stock + offered;
    if sum > limit { limit } else { sum }
}
```

### Solution
```rattle
#[total]
pub fn solve(stock: u8, offered: u8, limit: u8) -> u8
    requires { stock ≤ limit }
    ensures { result ≡ min (stock + offered) limit }
{
    if offered > limit - stock { limit } else { stock + offered }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(stock, offered, limit):
    if stock > limit:
        raise ValueError("requires stock ≤ limit")
    return min(stock + offered, limit)

def cases():
    return [dict(zip(['stock', 'offered', 'limit'], values)) for values in [
        (40, 30, 60),
        (12, 6, 255),
        (250, 5, 255),
        (250, 6, 255),
        (255, 255, 255),
        (0, 0, 0),
        (0, 255, 7),
        (9, 0, 9),
        (59, 1, 60),
        (59, 2, 60),
    ]]

def build():
    return Problem(slug="saturating_arrival", title='Repair an overflowing manifest', difficulty="medium",
                   summary='Cap a delivery at a limit even when the full sum would overflow.',
                   params=['stock', 'offered', 'limit'], reference=reference, functional_cases=cases)
```

### Editorial
The room is `limit - stock`, and that subtraction can’t go below zero. If the offer is larger than the room, the answer is the limit. Otherwise the sum is at most `limit`, so it fits in a byte and the addition is safe.

`stock.saturating_add(offered).min(limit)` is right as well. The sum may be cut at 255, but no limit is larger than that, so the cut never shows.

```rattle
#[total]
pub fn solve(stock: u8, offered: u8, limit: u8) -> u8
    requires { stock ≤ limit }
    ensures { result ≡ min (stock + offered) limit }
{
    if offered > limit - stock { limit } else { stock + offered }
}
```

## Read a method signature and handle absence
id: option_api
minutes: 8
summary: Distinguish a capped value, a failed operation and a wider result.
concepts: standard library, Option, match, checked_add, casts

A method’s **receiver** is the value before the dot. Think of `a.min(b)` as a function taking two arguments with `a` supplied as `self`. Here are the relevant calls with byte arguments. The type on the right tells you what the next line can do.

| Call | Returns | When `a = 250` and `b = 6` |
|---|---|---|
| `a.min(b)` | `u8` | 6 |
| `a.max(b)` | `u8` | 250 |
| `a.saturating_add(b)` | `u8` | 255 |
| `a.checked_add(b)` | `Option<u8>` | `None` |
| `a.wrapping_add(b)` | `u8` | 0 |

You met `Option<T>` in chapter 3. It is an enum with two possibilities. `Some(value)` carries a value of type `T` and `None` carries nothing. A result of zero can be meaningful, so `Some(0)` must remain distinct from `None`. A `match` expression opens the enum and gives each possibility its own branch.

```rattle
fn fits(stock: u8, offered: u8, capacity: u8) -> bool {
    let can_fit = match stock.checked_add(offered) {
        Some(total) => total <= capacity,
        None => false,
    };
    can_fit
}

#[unconfined]
fn main() {
    println!("{} {} {}", fits(250, 5, 255), fits(250, 6, 255), fits(250, 5, 253));
}
```

**Expected output**

```text
true false false
```

**Step by step**

1. Call `checked_add` with 250 and 5. Its `Some(255)` payload fits the first capacity, so the answer is true.
2. Increase the offer to 6. The sum would overflow and `None` selects the false arm.
3. Restore the offer to 5 and lower the capacity to 253. The sum fits a byte but the capacity comparison fails.

At stock 250 and offer 5, the first branch compares 255 with the dock’s capacity. At offer 6 the second branch runs. There is no byte sum to compare. The API handles the machine limit. Your code still decides what to do about a smaller capacity.

The next exercise has a contract of the form `(P → A) × (Q → B)`. `P → A` means that whenever `P` holds, `A` must hold, and `×` requires both rules. When you get there, check that `P` and `Q` together cover every input, including a sum of exactly 255.

**When you need the exact sum**, convert operands before arithmetic. A `u16` can hold 0 through 65,535. The expression `(a as u16) + (b as u16)` fits even for two maximum bytes. A cast back to `u8` requires a proof that the value now fits. Casting `(a + b)` after the addition leaves the original overflow problem.

**Reference card · Option and Result**

| Question | Answer |
|---|---|
| What is it for? | A value that may be missing, or a step that may fail with a reason |
| How do you write it? | `Some(v)`, `None`, `Ok(v)`, `Err(e)`. Take them apart with `match`, `if let` or `?` |
| What must you prove? | Nothing for a `match`. A function marked `#[total]` that calls `unwrap` has to prove that there is a value |
| What does a contract see? | `Some v`, `None`, `Ok v` and `Err e`, without parentheses, as in `result ≡ Some a` |
| What differs from Rust? | The same types. In a proved program, `requires` can often replace the `Option`, since the caller shows that the value exists |
| What goes wrong first? | `unwrap_or(0)` makes “missing” look the same as a real 0 |

**Predict** · What does `fits(0, 0, 0)` return?

<details><summary>Show the reasoning</summary>

`checked_add` returns `Some(0)`. The comparison `0 <= 0` succeeds, so `fits` returns `true`. Zero represents a valid total.

</details>

## Accept a whole delivery or decline it
id: whole_delivery
summary: Match both outcomes of checked addition to keep packages intact.
difficulty: medium
minutes: 10
concepts: Option, match, checked_add

A sealed package cannot be split. Return the new stock if the entire offer fits in a byte. Otherwise return the original stock. Use `checked_add` and match both outcomes. Compare `(250, 5) → 255` with `(250, 6) → 250`.

### Hints
- Saturation can report a stock that would require opening the package.
- The successful variant carries the sum. What value do you still have in the other arm?

### Starter
```rattle
#[total]
pub fn solve(stock: u8, offered: u8) -> u8
    ensures { ((stock + offered ≤ 255) → result ≡ stock + offered) × ((255 < stock + offered) → result ≡ stock) }
{
    stock.saturating_add(offered)
}
```

### Solution
```rattle
#[total]
pub fn solve(stock: u8, offered: u8) -> u8
    ensures { ((stock + offered ≤ 255) → result ≡ stock + offered) × ((255 < stock + offered) → result ≡ stock) }
{
    match stock.checked_add(offered) {
        Some(total) => total,
        None => stock,
    }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(stock, offered):
    total = stock + offered
    return total if total <= 255 else stock

def cases():
    return [dict(zip(['stock', 'offered'], values)) for values in [
        (250, 5), (250, 6), (0, 255), (255, 0), (255, 1),
        (200, 200), (1, 255), (128, 127), (128, 128), (0, 0),
    ]]

def build():
    return Problem(slug="whole_delivery", title="Accept a whole delivery or decline it", difficulty="medium",
                   summary="Option, match, checked_add", params=['stock', 'offered'], reference=reference, functional_cases=cases)
```

### Editorial
Matching `Some` gives the exact sum on success. In the overflow case the only legal answer is the unchanged stock. An offer of 6 at 250 distinguishes this policy from both saturation and wrapping.

```rattle
#[total]
pub fn solve(stock: u8, offered: u8) -> u8
    ensures { ((stock + offered ≤ 255) → result ≡ stock + offered) × ((255 < stock + offered) → result ≡ stock) }
{
    match stock.checked_add(offered) {
        Some(total) => total,
        None => stock,
    }
}
```

## Choose the width before adding
id: wide_sum
minutes: 6
summary: Widen each byte before computing a sum that can exceed 255.
concepts: u16, casts, integer division

Two sensor readings can add up to 510, and a byte holds at most 255. Convert each reading with `as u16` first, then add. Converting the finished sum can’t bring back what the byte addition lost.

```rattle
#[unconfined]
fn main() {
    let a = 200u8;
    let b = 103u8;
    let sum = (a as u16) + (b as u16);
    println!("{} {} {}", sum, sum / 10, sum % 10);
}
```

**Expected output**

```text
303 30 3
```

**Step by step**

1. Both conversions preserve the readings. Even two maximum bytes sum to just 510.
2. The addition takes place in `u16` and produces 303.
3. Integer division counts 30 tens. The remainder accounts for the other 3 units.

**Predict** · Would `(a + b) as u16` also work?

<details><summary>Show the reasoning</summary>

The parentheses require a byte addition first. The sum 303 already exceeds the byte range before the cast can run.

</details>

## Average two readings without overflow
id: mean_reading
summary: Widen two bytes before adding and narrow the quotient safely.
difficulty: easy
minutes: 5
concepts: u16, casts, integer division

Return the average rounded down. This is the midpoint of chapter 1 without the promise that the inputs are in order. For 254 and 255 return 254. The starter fails before it can divide. Use a wider local for the sum and return a byte. Check two maximum readings and two odd readings.

### Hints
- The maximum numerator is 510. Widen both readings first.
- Integer division by two gives at most 255. Narrow only the quotient.

### Starter
```rattle
#[total]
pub fn solve(a: u8, b: u8) -> u8
    ensures { result ≡ (a + b) / 2 }
{
    (a + b) / 2
}
```

### Solution
```rattle
#[total]
pub fn solve(a: u8, b: u8) -> u8
    ensures { result ≡ (a + b) / 2 }
{
    let sum: u16 = (a as u16) + (b as u16);
    (sum / 2) as u8
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(a, b):
    return (a + b) // 2

def cases():
    return [dict(zip(['a', 'b'], values)) for values in [
        (254, 255), (255, 255), (0, 0), (0, 255), (1, 1),
        (13, 15), (200, 100), (2, 3),
    ]]

def build():
    return Problem(slug="mean_reading", title="Average two readings without overflow", difficulty="easy",
                   summary="u16, casts, integer division", params=['a', 'b'], reference=reference, functional_cases=cases)
```

### Editorial
The `u16` sum fits, and its quotient is at most 255. Dividing the two inputs separately loses a unit when both are odd. For 13 and 15 the separate quotients add to 13, while the correct mean is 14.

```rattle
#[total]
pub fn solve(a: u8, b: u8) -> u8
    ensures { result ≡ (a + b) / 2 }
{
    let sum: u16 = (a as u16) + (b as u16);
    (sum / 2) as u8
}
```

## Plan the number of trips
id: trip_math
minutes: 5
summary: Work backward from the quotient and remainder.
concepts: division, remainder, bounds

Each forklift trip can move up to `width` crates. With 13 crates and width 5, two full trips leave three crates for a third trip. Write `items / width` for whole trips and `items % width` for what remains. Test equality in a body with `==`.

For positive `width`, the quotient counts full pallets and the remainder is always in `[0, width)`. With width 5, counts 10, 11 and 14 have the same quotient 2 but remainders 0, 1 and 4. The method `items.div_ceil(width)` returns 2, 3 and 3 respectively. You still need the remainder to know how many slots on the last pallet are empty.

```rattle
#[unconfined]
fn main() {
    let items = 13u8;
    let width = 5u8;
    let full = items / width;
    let leftover = items % width;
    let trips = items.div_ceil(width);
    println!("{} {} {}", full, leftover, trips);
}
```

**Expected output**

```text
2 3 3
```

**Step by step**

1. Integer division counts two full groups of five crates.
2. The remainder is 3, so another trip must carry those three items.
3. `div_ceil` rounds up to three total trips. The printed columns give full trips, leftover crates and total trips.

A familiar formula for rounding up is `(items + width - 1) / width`. The contract of the next exercise writes the same number as `items / width + min 1 (items % width)`. At 255 crates and width 2, the intermediate addition in a byte would already exceed its limit.

**Why can the quotient safely grow by one?** When the remainder is positive, at least one item is outside the full trips. Every full trip used at least one item. The quotient is therefore strictly less than the item count and at most 254. When the remainder is zero, leave the quotient alone.

**Predict** · Try 10 crates and then 11 with width 5. Which columns change?

<details><summary>Show the reasoning</summary>

The outputs are `2 0 2` and `2 1 3`. Both have two full loads. One leftover crate changes the remainder and requires one more trip.

</details>

**Quick check** · Each pallet holds 8 crates. After loading 25 crates onto the fewest possible pallets, how many slots are empty on the last pallet?

<details><summary>Check your answer</summary>

Three full pallets hold 24 crates. The fourth holds one crate, leaving 8 − 1 = 7 empty slots.

</details>

## Schedule the last forklift trip
id: count_trips
summary: Round the trip count up without overflowing the numerator.
difficulty: medium
minutes: 12
concepts: integer division, remainder

Return the minimum number of trips to move all items, with each trip taking up to `width` items. Width is positive. For 13 items and width 5 return 3. For 0 items return 0. Write it with `/`, `%` and an `if`, all on bytes. Include `(255, 1)` and `(255, 2)` in your reasoning.

### Hints
- Split the count into complete loads and a remainder.
- Only a nonzero remainder needs an extra trip.

### Starter
```rattle
#[total]
pub fn solve(items: u8, width: u8) -> u8
    requires { 0 < width }
    ensures { result ≡ items / width + min 1 (items % width) }
{
    items / width
}
```

### Solution
```rattle
#[total]
pub fn solve(items: u8, width: u8) -> u8
    requires { 0 < width }
    ensures { result ≡ items / width + min 1 (items % width) }
{
    let full = items / width;
    if items % width == 0 { full } else { full + 1 }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(items, width):
    if not (0 < width):
        raise ValueError("requires 0 < width")
    return (items + width - 1) // width

def cases():
    return [dict(zip(['items', 'width'], values)) for values in [
        (13, 5), (0, 1), (0, 255), (1, 255), (20, 5), (21, 5),
        (255, 1), (255, 2), (255, 254), (255, 255), (254, 255),
    ]]

def build():
    return Problem(slug="count_trips", title="Schedule the last forklift trip", difficulty="medium",
                   summary="integer division, remainder", params=['items', 'width'], reference=reference, functional_cases=cases)
```

### Editorial
The precondition makes division and remainder safe. The full quotient can reach 255 only for 255 items and width 1. That leaves no remainder, so the increment never sees 255. In the contract, `min 1 (items % width)` is that extra trip. `items.div_ceil(width)` does the same in one call.

```rattle
#[total]
pub fn solve(items: u8, width: u8) -> u8
    requires { 0 < width }
    ensures { result ≡ items / width + min 1 (items % width) }
{
    let full = items / width;
    if items % width == 0 { full } else { full + 1 }
}
```

## Measure the distance to the next boundary
id: cyclic_gap
minutes: 6
summary: Use a remainder to locate a position in a repeating group.
concepts: modulo, alignment, remainder

Crates are packed six to a box. The remainder `n % 6` says how many crates are in the box you are filling. A remainder of 0 means that the last box is full, so no slots are left to fill.

```rattle
#[unconfined]
fn main() {
    let width = 6u8;
    for n in [11u8, 12, 13] {
        let slot = n % width;
        println!("{} {}", n, slot);
    }
}
```

**Expected output**

```text
11 5
12 0
13 1
```

**Step by step**

1. After 11 items, five positions in the second group are occupied.
2. At 12 the remainder returns to zero. Two groups are exactly full.
3. At 13 the first slot of the third group is occupied.

**Predict** · How many more items would finish each partial group?

<details><summary>Show the reasoning</summary>

The answers are 1, 0 and 5. At remainder zero there is no partial group to finish.

</details>

## Fill only the last partial pallet
id: pad_batch
summary: Use the remainder to count unoccupied slots on a partial pallet.
difficulty: easy
minutes: 6
concepts: modulo, branching, alignment

Each pallet has `width` slots. Return the number of fillers for the last pallet, with no fillers when the items already divide evenly. For 13 items and width 5 return 2. For 15 items and width 5 return 0. The mathematical padded total can exceed 255, so avoid building it. The starter is right for every partial pallet. Find the one case where it isn’t.

### Hints
- Find the number of occupied slots in a partial pallet with `%`.
- If the remainder is zero there is no partial pallet. Otherwise count its free slots.

### Starter
```rattle
#[total]
pub fn solve(items: u8, width: u8) -> u8
    requires { 0 < width }
    ensures { result ≡ (width - (items % width)) % width }
{
    width - (items % width)
}
```

### Solution
```rattle
#[total]
pub fn solve(items: u8, width: u8) -> u8
    requires { 0 < width }
    ensures { result ≡ (width - (items % width)) % width }
{
    let tail = items % width;
    if tail == 0 { 0 } else { width - tail }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(items, width):
    if width == 0:
        raise ValueError("requires 0 < width")
    return (-items) % width

def cases():
    return [dict(zip(['items', 'width'], values)) for values in [
        (13, 5), (15, 5), (0, 5), (1, 255), (255, 1),
        (255, 2), (255, 254), (254, 255), (255, 255), (21, 7),
    ]]

def build():
    return Problem(slug="pad_batch", title="Fill only the last partial pallet", difficulty="easy",
                   summary="modulo, branching, alignment", params=['items', 'width'], reference=reference, functional_cases=cases)
```

### Editorial
A remainder is smaller than the positive width. Subtraction is safe, but at an exact multiple it gives an entire extra pallet. A branch returns zero there. The contract expresses the same correction by taking a second remainder.

```rattle
#[total]
pub fn solve(items: u8, width: u8) -> u8
    requires { 0 < width }
    ensures { result ≡ (width - (items % width)) % width }
{
    let tail = items % width;
    if tail == 0 { 0 } else { width - tail }
}
```

## Pack eight switches into a byte
id: bit_flags
minutes: 10
summary: Set, test and clear one bit, and say in a contract which bits changed.
concepts: bitwise operators, shifts, masks, flags

A device reports eight switches in one byte. The lowest bit is switch 0, and the highest is switch 7. To touch one switch and leave the others alone, build a **mask**: a byte with only that bit set.

```rattle
#[total]
fn turn_on(flags: u8, place: u8) -> u8
    requires { place < 8 }
    ensures { result ≡ bit_or flags (2 ^ place) }
{
    flags | (1 << place)
}

#[total]
fn is_on(flags: u8, place: u8) -> bool
    requires { place < 8 }
    ensures { result ≡ ltb 0 (bit_and flags (2 ^ place)) }
{
    flags & (1 << place) > 0
}

#[unconfined]
fn main() {
    let flags = turn_on(0b0000_0101, 1);
    println!("{:08b} {} {}", flags, is_on(flags, 1), is_on(flags, 3));
    println!("{:08b} {}", !flags, flags.count_ones());
}
```

**Expected output**

```text
00000111 true false
11111000 3
```

`{:08b}` prints a byte as eight binary digits.

**Step by step**

1. `1 << 1` is `0000_0010`. `|` keeps every bit that is set on either side, so switch 1 goes on and switches 0 and 2 stay on.
2. `&` keeps only bits that are set on both sides. With the mask, the answer is 0 or the mask itself.
3. In a contract, `ltb a b` is the test `a < b` as a `bool`, so `is_on` promises `true` exactly when the masked number is above 0.
4. `!` flips all eight bits, and `count_ones` counts the switches that are on.

| To do this to bit `k` | Write | In a contract |
|---|---|---|
| Turn it on | `x \| (1 << k)` | `bit_or x (2 ^ k)` |
| Flip it | `x ^ (1 << k)` | `bit_xor x (2 ^ k)` |
| Test it | `x & (1 << k) != 0` | `0 < bit_and x (2 ^ k)` |

Turning a bit off is your exercise.

**Bit operators look different in a contract.** `^` is a power there, as in `2 ^ place`. There is no `<<` or `>>`. Write a shift left as `x * 2 ^ k % 256` for a byte, and a shift right as `x / 2 ^ k`. The bitwise operators are the functions `bit_and`, `bit_or` and `bit_xor`.

**What must you prove?** Only that the shift is less than 8 for a byte. That is why both functions ask for `place < 8`. The operators `&`, `|`, `^` and `!` never overflow, so they need nothing.

**Predict** · Why can’t `turn_on` use `flags + (1 << place)`?

<details><summary>Show the reasoning</summary>

If the switch is already on, the addition carries into the next bit: `0b0101 + 0b0001` is `0b0110`. Switch 0 goes off and switch 1 goes on. If the carry runs past switch 7, the sum doesn’t fit, and there the checker stops you.

</details>

## Turn a switch off
id: clear_flag
difficulty: easy
minutes: 8
summary: Clear one bit of a byte and leave the other seven alone.
concepts: masks, complement, shifts

Turn switch `place` off and leave the other switches as they are. A switch that is already off stays off. For flags `0b0111` and place 1, return `0b0101`, which is 5.

The starter subtracts the mask. Find out when that is wrong, then write the body with bitwise operators only.

### Hints
- What does the starter do if the switch is already off?
- You want a byte with every bit set except one. How do you get it from the mask?
- Combine that byte with `flags` so that a bit survives only if both have it.

### Starter
```rattle
#[total]
pub fn solve(flags: u8, place: u8) -> u8
    requires { place < 8 }
    ensures { result ≡ bit_and flags (255 - 2 ^ place) }
{
    flags - (1 << place)
}
```

### Solution
```rattle
#[total]
pub fn solve(flags: u8, place: u8) -> u8
    requires { place < 8 }
    ensures { result ≡ bit_and flags (255 - 2 ^ place) }
{
    flags & !(1 << place)
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(flags, place):
    if not place < 8:
        raise ValueError("requires place < 8")
    return flags & ~(1 << place)

def cases():
    return [dict(zip(['flags', 'place'], values)) for values in [
        (7, 1),
        (5, 1),
        (0, 0),
        (255, 7),
        (255, 0),
        (128, 7),
        (127, 7),
    ]]

def build():
    return Problem(slug="clear_flag", title='Turn a switch off', difficulty="easy",
                   summary='Clear one bit of a byte and leave the other seven alone.',
                   params=['flags', 'place'], reference=reference, functional_cases=cases)
```

### Editorial
`!(1 << place)` has every bit set except the one to clear. The `&` lets the other seven through and forces that one to 0.

The subtraction is right only if the switch is on. With flags 5 and place 1 it borrows from a higher bit and gives 3, and with flags 0 it goes below zero. Clearing with a mask gives the same answer when you do it twice, so you never have to know the old state.

```rattle
#[total]
pub fn solve(flags: u8, place: u8) -> u8
    requires { place < 8 }
    ensures { result ≡ bit_and flags (255 - 2 ^ place) }
{
    flags & !(1 << place)
}
```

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
| What must you prove? | That the result of an operator, or of `sqrt` on an `f64`, isn’t a NaN. For a `MaybeNan` nothing |
| What does a contract see? | The exact rounded value, with functions for each operation. Few tactics help with them |
| What differs from Rust? | In Rust an operator may give a NaN without a word. In Rattle you prove that it doesn’t, or allow it with `MaybeNan`. A plain `f64` can still be a NaN, from an argument or a method such as `hypot` |
| What goes wrong first? | An argument of type `f64` could itself be a NaN, so even `x * 2.0` has an open goal |

**Compare with care.** `sum == 0.3` is false in the program above. Compare a difference with a tolerance, or compute in whole units: 30 cents rather than 0.3 dollars. A NaN isn’t equal to anything, itself included.

**Predict** · What does `average(3, 0)` give, and what does the cast to `u8` make of it?

<details><summary>Show the reasoning</summary>

Infinity, since 3 divided by 0 grows past every number. It isn’t a NaN. The cast stops at the largest byte, 255. Only 0 divided by 0 is a NaN here.

</details>

**Chapter check** · Match each requirement for two bytes to the operation that meets it.

- Keep the exact sum even when it exceeds 255
- Report whether the sum fits in a byte and keep it if it does
- Display 255 for any larger sum

<details><summary>Check your answer</summary>

| Requirement | Operation |
|---|---|
| Keep the exact sum even when it exceeds 255 | `(a as u16) + (b as u16)` |
| Report whether the sum fits in a byte and keep it if it does | `a.checked_add(b)` |
| Display 255 for any larger sum | `a.saturating_add(b)` |

For 250 and 10, widening gives 260, checked addition gives `None` and saturation gives 255. Each operation preserves different information.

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

Multiplying by 100 first keeps the product exact, so only the division rounds. With whole numbers you could keep the test for 0 slots, compute `(200 * used + slots) / (2 * slots)` in a `u32`, take the smaller of that and 255, and prove it. Prefer that when you can.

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

# 5 · Slices, vectors and reductions
Borrow a sequence, grow an owned buffer and combine readings.

## Arrays, slices and vectors
id: collection_api
minutes: 9
summary: Choose a representation and handle an index that may be missing.
concepts: array, slice, Vec, usize, Option, indexing

A scanner produces two readings. `let bins = [a, b];` creates an array of type `[u8; 2]` when both readings are bytes. The length is part of the type. Indexing starts at zero, so the last valid index is 1.

```rattle
#[unconfined]
fn main() {
    let a = 4u8;
    let b = 9u8;
    let index = 0u8;
    let bins = [a, b];
    let view: &[u8] = &bins;
    let i = index as usize;
    let reading = if i < view.len() { view[i] } else { 0 };

    let mut pending = Vec::new();
    pending.push(a);
    pending.push(b);
    let latest = match pending.pop() {
        Some(last) => last,
        None => 0,
    };
    println!("{} {} {:?}", reading, latest, pending);
}
```

**Expected output**

```text
4 9 [4]
```

**Step by step**

1. Build a two-byte array and borrow it as `view`. Widen the byte index to `usize` for indexing.
2. Position 0 is within the two-element slice, so `reading` becomes 4.
3. Push 4 and 9 onto an owned vector. Popping gives `Some(9)` and leaves `[4]`. The printout shows both the removed item and the remaining stack.

A slice reference `&[u8]` borrows a sequence and carries its length. Making the view shares the existing storage. `usize` is the unsigned type for lengths and indices. A byte index widens safely to it. The comparison establishes the bound for `view[i]`. If `i == view.len()`, the position is already past the end.

**An alternative access API.** `view.get(i)` returns `Option<&u8>`. On success, `Some(p)` contains a reference. Use `*p` to read the byte. On failure, `None` gives you a chance to supply a default. Try the next lab both ways.

**When the length changes**, use an owning `Vec<u8>`. This example uses it as a stack. Push adds at the end, and pop removes from that same end and returns an `Option<u8>`. Unlike `get`, a successful pop gives you the owned item.

The vector now contains just `a` and `latest` holds `b`. A second pop would produce `Some(a)` and a third would produce `None`. In a real scanner, use a slice for a read-only analysis API so callers can lend data from an array or a vector.

**Reference card · Arrays, slices and vectors**

| Question | Answer |
|---|---|
| What is it for? | Items of one type in order. `[T; N]` has a fixed length, `&[T]` borrows any run of items, and `Vec<T>` owns a list that can grow |
| How do you write it? | `[4, 9]`, `[0; 8]`, `&items[1..3]`, `vec![4, 9]`, `Vec::new()` |
| What must you prove? | `xs[i]` needs `i < xs.len()`, and `&xs[a..b]` needs `a ≤ b` and `b ≤ xs.len()`. `get`, `first` and `pop` need nothing |
| What does a contract see? | A list. For `xs: &[u8]` it is `xs.now`, with `length xs.now`. For `xs: &mut [u8]` there are `xs.old` and `xs.new` |
| What differs from Rust? | Rust checks an index at run time and panics. Rattle has no check, so an index needs a proof or a `get` |
| What goes wrong first? | `i <= xs.len()` in the loop condition. The last valid index is one less than the length |

**Predict** · Change the index to 2. Which printed values change?

<details><summary>Show the reasoning</summary>

Only the first value changes. Index 2 equals the slice length, so the fallback gives 0. The separate vector still yields 9 and retains `[4]`.

</details>

## Read a bin with a fallback
id: read_bin
summary: Distinguish a missing index from a stored zero using a borrowed slice.
difficulty: medium
minutes: 10
concepts: slice, get, Option, dereference

Treat `a` and `b` as bins 0 and 1. Return the requested reading, or `fallback` for any other index. Use a slice and handle the result of `get`. With bins 0 and 7 and fallback 99, indices 0, 1 and 2 give 0, 7 and 99.

### Hints
- An index is a `usize`. Widen the byte before the call.
- A successful lookup borrows the element. Dereference it inside the `Some` arm.

### Starter
```rattle
#[total]
pub fn solve(a: u8, b: u8, index: u8, fallback: u8) -> u8
    ensures { ((index ≡ 0) → result ≡ a) × ((index ≡ 1) → result ≡ b) × ((1 < index) → result ≡ fallback) }
{
    let bins = [a, b];
    let view: &[u8] = &bins;
    view[index as usize]
}
```

### Solution
```rattle
#[total]
pub fn solve(a: u8, b: u8, index: u8, fallback: u8) -> u8
    ensures { ((index ≡ 0) → result ≡ a) × ((index ≡ 1) → result ≡ b) × ((1 < index) → result ≡ fallback) }
{
    let bins = [a, b];
    let view: &[u8] = &bins;
    match view.get(index as usize) {
        Some(value) => *value,
        None => fallback,
    }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(a, b, index, fallback):
    return (a, b)[index] if index < 2 else fallback

def cases():
    return [dict(zip(['a', 'b', 'index', 'fallback'], values)) for values in [
        (0, 7, 0, 99), (0, 7, 1, 99), (0, 7, 2, 99), (1, 2, 255, 8), (255, 0, 1, 42),
        (8, 8, 3, 0), (255, 1, 0, 0),
    ]]

def build():
    return Problem(slug="read_bin", title="Read a bin with a fallback", difficulty="medium",
                   summary="slice, get, Option, dereference", params=['a', 'b', 'index', 'fallback'], reference=reference, functional_cases=cases)
```

### Editorial
The three implications cover the two valid slots and every out-of-bounds index. `get` handles the bounds check. Dereferencing only on success keeps a real zero distinct from a missing reading.

```rattle
#[total]
pub fn solve(a: u8, b: u8, index: u8, fallback: u8) -> u8
    ensures { ((index ≡ 0) → result ≡ a) × ((index ≡ 1) → result ≡ b) × ((1 < index) → result ≡ fallback) }
{
    let bins = [a, b];
    let view: &[u8] = &bins;
    match view.get(index as usize) {
        Some(value) => *value,
        None => fallback,
    }
}
```

## Reduce a sequence to one value
id: reduction
minutes: 6
summary: Derive a running maximum from a prefix invariant.
concepts: reduction, fold, let mut, invariant, complexity

A **reduction** combines many values into one. To find a maximum, start with the first reading. After each comparison, keep only the larger value. A mutable local declared with `let mut` can be reassigned, so the entire history fits in one byte.

| Readings processed | Previous best | Incoming | New best |
|---|---|---|---|
| 4 | — | 4 | 4 |
| 4, 9 | 4 | 9 | 9 |
| 4, 9, 5 | 9 | 5 | 9 |

```rattle
#[unconfined]
fn main() {
    let mut best = 4u8;
    let first = best;
    best = best.max(9);
    let second = best;
    best = best.max(5);
    println!("{} {} {}", first, second, best);
}
```

**Expected output**

```text
4 9 9
```

**Step by step**

1. Start with 4. Copy the current best into `first` to preserve a snapshot.
2. Compare 4 with 9. Save the winner, 9, in `second`.
3. Compare that winner with 5. Printing all three snapshots shows how the running maximum evolves.

The invariant is that `best` equals the maximum of the prefix already processed. It holds for one value. Combining the current best with the next value preserves it. For `n` nonempty readings this takes `n - 1` comparisons, linear time and constant extra space. An API for arbitrary slices must also decide what an empty slice means. Returning `None` avoids inventing a reading.

`data.iter().fold(0u8, |best, &x| best.max(x))` does the same for a whole slice. `fold` starts with 0 and calls the closure once for each item. The closure gets the value so far and the item, and returns the new value.

The exercise that follows fixes the length at three. Write out the two updates explicitly. Chapter 11 proves the same maximum with a loop, for a slice of any length.

**Predict** · Replace the last reading with 12. What are the three snapshots?

<details><summary>Show the reasoning</summary>

The running maxima are `4, 9, 12`. At each step the new maximum covers the previous prefix and the next reading.

</details>

**Chapter check** · Which operator belongs in `if i ___ view.len()` so that `view[i]` is safe for every valid index and every other index gives a fallback?

<details><summary>Check your answer</summary>

Use `<`. Indices start at zero. The last valid index of a nonempty slice is one less than its length. The strict comparison also handles an empty slice.

</details>

## Reduce three readings to the peak
id: peak_load
summary: Maintain a running maximum as you process an array.
difficulty: easy
minutes: 7
concepts: array, reduction, max, mutability

Complete a running maximum over `[a, b, c]`. For `[4, 9, 5]` return 9. Move the largest reading to either end and check that the result stays the same.

### Hints
- After reading slot 1, `best` should cover both slots 0 and 1.
- Use `best.max(next)` each time. Return the last comparison.

### Starter
```rattle
#[total]
pub fn solve(a: u8, b: u8, c: u8) -> u8
    ensures { result ≡ max (max a b) c }
{
    let loads = [a, b, c];
    let mut best = loads[0];
    best = loads[1];
    best
}
```

### Solution
```rattle
#[total]
pub fn solve(a: u8, b: u8, c: u8) -> u8
    ensures { result ≡ max (max a b) c }
{
    let loads = [a, b, c];
    let mut best = loads[0];
    best = best.max(loads[1]);
    best.max(loads[2])
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(a, b, c):
    return max(a, b, c)

def cases():
    return [dict(zip(['a', 'b', 'c'], values)) for values in [
        (4, 9, 5), (9, 4, 5), (4, 5, 9), (0, 0, 0), (255, 255, 1),
        (1, 0, 255), (8, 8, 8), (1, 2, 2),
    ]]

def build():
    return Problem(slug="peak_load", title="Reduce three readings to the peak", difficulty="easy",
                   summary="array, reduction, max, mutability", params=['a', 'b', 'c'], reference=reference, functional_cases=cases)
```

### Editorial
The first update summarizes two readings. Comparing that summary with the final slot includes all three. Every index is a constant below three. Replacing `best` with the latest value would forget a larger earlier reading.

```rattle
#[total]
pub fn solve(a: u8, b: u8, c: u8) -> u8
    ensures { result ≡ max (max a b) c }
{
    let loads = [a, b, c];
    let mut best = loads[0];
    best = best.max(loads[1]);
    best.max(loads[2])
}
```

# 6 · Ownership and mutable references
Borrow one counter for an update and report its state before and after.

## One writer, two snapshots
id: dock_borrow
minutes: 7
summary: Relate a borrowed byte before and after an update.
concepts: ownership, borrowing, old, new

A local copy of the dock count lets you calculate a shipment. To change the real record you need a mutable reference. Compare these contracts.

```rattle
#[total]
pub fn inspect(stock: &u8) -> u8
    ensures { result ≡ stock.now }
{
    *stock
}

#[total]
pub fn clear(stock: &mut u8) -> u8
    ensures { (result ≡ stock.old) × (stock.new ≡ 0) }
{
    let shipped = *stock;
    *stock = 0;
    shipped
}

#[unconfined]
fn main() {
    let mut stock = 12u8;
    let before = inspect(&stock);
    let sent = clear(&mut stock);
    println!("{} {} {}", before, sent, stock);
}
```

**Expected output**

```text
12 12 0
```

**Step by step**

1. Give `inspect` a shared borrow of `stock`. It reads 12 and returns a copy, so the borrow can end.
2. Lend the original byte exclusively to `clear`. Copy its old value into `shipped` before writing zero through the reference.
3. After the call the caller can read `stock` again. The observation, receipt and final count are 12, 12 and 0.

A shared reference permits reading. The contract uses `.now`. A mutable borrow grants exclusive access. Its `.old` is the value on entry and `.new` is the value when the borrow ends. The star in the body accesses the byte through the reference. The symbol `×` joins two propositions, both of which must hold.

With initial stock 12, the return value is 12 and the final stock is 0. Reversing the first two statements would still empty the dock, but the receipt would say 0. The following labs check both observations in the order `[return value, final stock]`.

**Read a free function signature.** For bytes, `std::mem::replace` takes `(&mut u8, u8)` and returns `u8`. The double colons follow the path from the standard library to its memory module and then the function. Pass the destination first. At a call site, `let mut n: u8 = 12;` followed by `let old = std::mem::replace(&mut n, 3);` leaves `old` equal to 12 and `n` equal to 3. Inside a function that already holds a mutable reference you can pass that reference directly.

**What can disappear?** A byte is `Copy`, so reading it into a local leaves the original in place. Your own types are stricter. Unless a type derives `Drop` or `Copy`, Rattle refuses to let a value of it go out of scope unused. Chapter 16 uses that rule on purpose.

**Reference card · References**

| Question | Answer |
|---|---|
| What is it for? | Let a function read or change a value that stays with its owner |
| How do you write it? | `&T` and `&x` to read, `&mut T` and `&mut x` to change, `*r` for the value behind the reference |
| What must you prove? | Nothing for the access itself. The borrow checker makes sure that the reference is valid |
| What does a contract see? | `x.now` for a `&`. For a `&mut`, `x.old` is the value before, and `x.new` the value when the borrow ends |
| What differs from Rust? | The borrowing rules are nearly the same. Rattle follows each path separately, so it accepts some early returns of a borrow that Rust rejects. The names `.old` and `.new` exist only in contracts |
| What goes wrong first? | A clause says what `x.new` is for one part and forgets the rest |

**Predict** · Call `clear` a second time. What receipt do you get?

<details><summary>Show the reasoning</summary>

The first call writes 0 into the caller’s stock. That becomes the second call’s `stock.old`, so the second receipt is 0 and the stock stays at 0.

</details>

## Replace a count and return the old value
id: recount
summary: Use an exclusive borrow to exchange a stored value for a new one.
difficulty: easy
minutes: 7
concepts: std::mem::replace, mutable references, snapshots

An auditor supplies a corrected count. Store it through `stock` and return the previous value. For stock 18 and count 7 expect `[18, 7]`. Try the standard library function `std::mem::replace` or write out the read and write.

### Hints
- `stock` already has type `&mut u8`. The first argument must designate the caller’s storage.
- The replacement function returns the displaced byte. Use its call as the final expression.

### Starter
```rattle
#[total]
pub fn solve(stock: &mut u8, count: u8) -> u8
    ensures { (result ≡ stock.old) × (stock.new ≡ count) }
{
    *stock = count;
    *stock
}
```

### Solution
```rattle
#[total]
pub fn solve(stock: &mut u8, count: u8) -> u8
    ensures { (result ≡ stock.old) × (stock.new ≡ count) }
{
    std::mem::replace(stock, count)
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(stock, count):
    return [stock, count]

def cases():
    return [dict(zip(['stock', 'count'], values)) for values in [
        (18, 7), (7, 18), (0, 255), (255, 0), (0, 0),
        (5, 5), (254, 255),
    ]]

def build():
    return Problem(slug="recount", title="Replace a count and return the old value", difficulty="easy",
                   summary="std::mem::replace, mutable references, snapshots", params=['stock', 'count'], reference=reference, functional_cases=cases)
```

### Editorial
The library takes an exclusive reference and the new value, then returns the old one. Reading the stock after a separate write would lose the original value. Equal inputs alone would hide that bug.

```rattle
#[total]
pub fn solve(stock: &mut u8, count: u8) -> u8
    ensures { (result ≡ stock.old) × (stock.new ≡ count) }
{
    std::mem::replace(stock, count)
}
```

## Read before writing through a reference
id: borrow_update
minutes: 6
summary: Save a copy of a value before changing the caller’s list.
concepts: mutable borrow, snapshots, assignment

A function puts a new count into one of the caller’s bins and also reports the old one. Read the old value into a local before you write. After the assignment, the bin holds the new value.

```rattle
fn swap_in(bins: &mut [u8], place: usize, count: u8) -> Option<u8> {
    if place < bins.len() {
        let old = bins[place];
        bins[place] = count;
        Some(old)
    } else {
        None
    }
}

#[unconfined]
fn main() {
    let mut bins = [7u8, 11, 4];
    let receipt = swap_in(&mut bins, 1, 22);
    let missing = swap_in(&mut bins, 3, 9);
    println!("{:?} {:?} {:?}", receipt, missing, bins);
}
```

**Expected output**

```text
Some(11) None [7, 22, 4]
```

**Step by step**

1. The caller lends exclusive access to all three bins. Reading `bins[1]` copies 11 into `old`.
2. The assignment replaces 11 with 22 in the caller’s array.
3. The function returns the saved copy, so the receipt is still 11.
4. Position 3 doesn’t exist. The test catches it before the index does, and nothing is written.

A `&mut [u8]` lends a whole row of values. Reading and writing one of them needs the same proof: the position is below the length. For a single value the pattern is the same with a star: `let old = *stock; *stock = new;`.

**Predict** · What would change if the function wrote first and then returned `Some(bins[place])`?

<details><summary>Show the reasoning</summary>

The receipt would be `Some(22)`, the new value. The old one is gone after the write, so it needs a saved copy.

</details>

## Ship an exact order
id: dequeue
summary: Save a snapshot before writing through a mutable reference.
difficulty: easy
minutes: 7
concepts: mutable references, receipts

A caller has checked that an order fits the available stock. Subtract the order through the mutable reference and return the stock **before** shipment as the audit receipt. The tests show both the receipt and the final stock. With stock 9 and order 4 expect `[9, 5]`. A zero order must preserve the record.

### Hints
- The caller lends one byte. Read it with a star before changing it.
- Save a copy in a local, assign through the star and return the saved copy.

### Starter
```rattle
#[total]
pub fn solve(stock: &mut u8, order: u8) -> u8
    requires { order ≤ stock.old }
    ensures { (result ≡ stock.old) × (stock.new + order ≡ stock.old) }
{
    *stock
}
```

### Solution
```rattle
#[total]
pub fn solve(stock: &mut u8, order: u8) -> u8
    requires { order ≤ stock.old }
    ensures { (result ≡ stock.old) × (stock.new + order ≡ stock.old) }
{
    let before = *stock;
    *stock = before - order;
    before
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(stock, order):
    if not (order <= stock):
        raise ValueError("requires order ≤ stock.old")
    return [stock, stock - order]

def cases():
    return [dict(zip(['stock', 'order'], values)) for values in [(9, 4), (9, 9), (0, 0), (9, 0), (255, 255), (255, 1), (23, 17)]]

def build():
    return Problem(slug="dequeue", title="Ship an exact order", difficulty="easy",
                   summary="mutable references, receipts", params=['stock', 'order'], reference=reference, functional_cases=cases)
```

### Editorial
The saved byte is independent of the mutation. The caller guarantees the subtraction is valid. The two clauses would catch different bugs if you returned the updated count or forgot to write through the reference.

```rattle
#[total]
pub fn solve(stock: &mut u8, order: u8) -> u8
    requires { order ≤ stock.old }
    ensures { (result ≡ stock.old) × (stock.new + order ≡ stock.old) }
{
    let before = *stock;
    *stock = before - order;
    before
}
```

## Separate the transfer from the balance
id: transfer_limit
minutes: 6
summary: Bound a transfer by the available supply before updating either balance.
concepts: min, conservation, mutable state

An order asks for 9 crates and only 6 are in stock. Compute the amount that moves first. The stock that remains and the part of the order still waiting both follow from it.

```rattle
#[unconfined]
fn main() {
    let available = 6u8;
    let request = 9u8;
    let moved = available.min(request);
    let waiting = request - moved;
    println!("{} {}", moved, waiting);
}
```

**Expected output**

```text
6 3
```

**Step by step**

1. The smaller of 6 and 9 limits the transfer to 6.
2. The transfer never exceeds the request. Subtracting it leaves 3 waiting.
3. The transfer and the unmet part add back to the original request.

**Predict** · For a request of 4, how much remains in stock and how much is waiting?

<details><summary>Show the reasoning</summary>

The transfer is 4, leaving 2 in stock. The entire request was filled, so nobody is waiting.

</details>

**Chapter check** · A function promises `result ≡ stock.old` and `stock.new ≡ 4`. The caller starts with 11. Which pair is `[result, stock after the call]`?

- `[4, 11]`
- `[4, 4]`
- `[11, 4]`

<details><summary>Check your answer</summary>

The return value comes from the entry snapshot, 11. The caller’s variable holds the exit snapshot, 4.

</details>

## Ship up to the requested amount
id: partial_order
summary: Prove that the shipment and remaining stock account for every crate.
difficulty: medium
minutes: 10
concepts: mutable borrow, conservation, min

Accept any order, including one larger than the stock. Ship as much as possible. Return the quantity shipped and leave the unshipped inventory in `stock`. For `(9, 4)` expect `[4, 5]`. For `(4, 9)` expect `[4, 0]`. Compare this receipt with the previous lab.

### Hints
- There is no longer a caller guarantee about the order size.
- Save the smaller of the order and initial stock. Use it for both the update and the receipt.

### Starter
```rattle
#[total]
pub fn solve(stock: &mut u8, order: u8) -> u8
    ensures { (result ≡ min stock.old order) × (stock.new + result ≡ stock.old) }
{
    *stock = *stock - order;
    order
}
```

### Solution
```rattle
#[total]
pub fn solve(stock: &mut u8, order: u8) -> u8
    ensures { (result ≡ min stock.old order) × (stock.new + result ≡ stock.old) }
{
    let shipped = order.min(*stock);
    *stock = *stock - shipped;
    shipped
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(stock, order):
    shipped = min(stock, order)
    return [shipped, stock - shipped]

def cases():
    return [dict(zip(['stock', 'order'], values)) for values in [
        (9, 4), (4, 9), (9, 9), (0, 255), (255, 0),
        (255, 255), (255, 1), (10, 0), (0, 0),
    ]]

def build():
    return Problem(slug="partial_order", title="Ship up to the requested amount", difficulty="medium",
                   summary="mutable borrow, conservation, min", params=['stock', 'order'], reference=reference, functional_cases=cases)
```

### Editorial
The minimum supplies the missing subtraction bound. The clause about the receipt forces maximal shipment, and adding the shipment back to the final stock checks conservation. These two promises let a caller reconcile its books.

```rattle
#[total]
pub fn solve(stock: &mut u8, order: u8) -> u8
    ensures { (result ≡ min stock.old order) × (stock.new + result ≡ stock.old) }
{
    let shipped = order.min(*stock);
    *stock = *stock - shipped;
    shipped
}
```

# 7 · Strings, UTF-8 and Result
Decode bytes, count characters and propagate errors.

## From bytes to text to a number
id: text_results
minutes: 12
summary: Validate encoding before parsing and preserve meaningful zeroes.
concepts: str, String, UTF-8, Result, Option, ?

A scanner delivers bytes. A borrowed `&str` represents valid UTF-8 text. An owned `String` manages a growable buffer and can lend text with `as_str()`. `std::str::from_utf8(data)` returns a `Result`. Its `Ok(text)` variant borrows the valid text and `Err(error)` reports an encoding failure.

| Input bytes | Decoding | Byte length | Unicode scalar count |
|---|---|---|---|
| `[65]` | A | 1 | 1 |
| `[195, 169]` | é | 2 | 1 |
| `[101, 204, 129]` | e followed by a combining accent | 3 | 2 |
| `[255]` | Error | 1 | unavailable |

`text.len()` counts bytes. `text.chars()` visits Unicode scalar values. A **scalar value** is the number that Unicode gives to one letter, sign or emoji, or to an accent that joins the character before it. UTF-8 stores each in 1 to 4 bytes. A visible character may involve several scalars. The following pattern counts nonempty fields, starting with zero. Each closure call takes the running count and an item, which it ignores.

```rattle
fn first_byte(data: &[u8]) -> Option<u8> {
    let text = std::str::from_utf8(data).ok()?;
    text.trim().as_bytes().first().copied()
}

#[unconfined]
fn main() {
    let text = " 42 boxes ";
    let words = text.split_whitespace()
        .fold(0u8, |n, _| n.saturating_add(1));
    let digit = first_byte(text.as_bytes());
    let invalid = first_byte(&[255]);
    println!("{} {:?} {:?}", words, digit, invalid);
}
```

**Expected output**

```text
2 Some(52) None
```

**Step by step**

1. Split the text on whitespace. The fold counts two fields, `42` and `boxes`.
2. Pass the encoded bytes to `first_byte`. Decoding succeeds, trimming removes the leading space and the first byte encodes the digit 4.
3. Pass `[255]`. UTF-8 decoding fails, so `.ok()?` returns `None` before the trimming step.

**Chain fallible operations.** `Result<T, E>` retains the reason for failure, whereas `Option<T>` records only presence. Calling `.ok()` discards the error. In a helper returning `Option`, `?` unwraps a present value or returns `None` immediately. A helper returning `Result` can similarly propagate an error.

The `first_byte` helper returns the first encoded byte after trimming. For `[52, 50]` that byte is 52, the encoding of the digit 4. To read the number 42, use `text.trim().parse::<u8>()`. The explicit type argument chooses the parser and its range. Only convert an error into a default at a boundary where the caller has defined one.

**Reference card · Text**

| Question | Answer |
|---|---|
| What is it for? | UTF-8 text. `&str` borrows it, `String` owns it, and `char` is a single Unicode scalar |
| How do you write it? | `"dock 7"`, `String::from("dock")`, `'k'`, `s.as_bytes()`, `format!("{}-{}", a, b)` |
| What must you prove? | `&s[a..b]` needs a range that fits and cuts between characters. `from_utf8` checks at run time and returns a `Result` |
| What does a contract see? | The list of its bytes. A `char` is a number |
| What differs from Rust? | The same types and most of the same methods |
| What goes wrong first? | `s.len()` counts bytes, not characters. `"é".len()` is 2 |

**Predict** · Pass a string of spaces to `first_byte` as bytes. Where does `None` come from?

<details><summary>Show the reasoning</summary>

UTF-8 decoding succeeds. Trimming leaves an empty string, so `first()` has no byte to return. The invalid byte example fails earlier, during decoding.

</details>

## Measure a label in Unicode scalars
id: utf8_length
difficulty: medium
minutes: 10
summary: Reserve a distinct result for invalid UTF-8.
concepts: UTF-8, Result, chars, fold

Count Unicode scalar values in the encoded label. Limit valid counts to 254 and reserve 255 for malformed UTF-8. Empty text has length zero. For `[195, 169]` return 1. For `[195]` return 255.

### Hints
- Match both outcomes of `from_utf8` before iterating.
- Use a saturating fold over `chars()` and then cap the count at 254.

### Starter
```rattle
pub fn solve(data: &[u8]) -> u8 {
    data.len().min(255) as u8
}
```

### Solution
```rattle
pub fn solve(data: &[u8]) -> u8 {
    match std::str::from_utf8(data) {
        Ok(text) => text.chars().fold(0u8, |n, _| n.saturating_add(1)).min(254),
        Err(_) => 255,
    }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(data):
    try:
        return min(254, len(bytes(data).decode("utf-8")))
    except UnicodeDecodeError:
        return 255

def cases():
    return [dict(zip(['data'], values)) for values in [
        ([195, 169],),
        ([195],),
        ([],),
        ([65, 66],),
        ([101, 204, 129],),
        ([240, 159, 154, 154],),
        ([255, 0],),
        ([65] * 256,),
    ]]

def build():
    return Problem(slug="utf8_length", title="Measure a label in Unicode scalars", difficulty="medium",
                   summary="Reserve a distinct result for invalid UTF-8.", params=['data'],
                   reference=reference, functional_cases=cases)
```

### Editorial
Validation separates invalid sequences from valid text. A byte count overstates multibyte labels. Reserving 255 requires capping every valid result, including a long all-ASCII label.

```rattle
pub fn solve(data: &[u8]) -> u8 {
    match std::str::from_utf8(data) {
        Ok(text) => text.chars().fold(0u8, |n, _| n.saturating_add(1)).min(254),
        Err(_) => 255,
    }
}
```

## Propagate two kinds of failure
id: parse_bytes
minutes: 6
summary: Convert each Result to an Option when the caller only needs success or failure.
concepts: Result, Option, UTF-8, parse

Reading a number from bytes can fail twice: the bytes may not be text, and the text may not be a number. When the caller only needs to know whether it worked, `.ok()` turns a `Result` into an `Option`, and `?` returns `None` at the first failure. The reason for the failure is lost.

```rattle
fn number(bytes: &[u8]) -> Option<u8> {
    let text = std::str::from_utf8(bytes).ok()?;
    text.trim().parse::<u8>().ok()
}

#[unconfined]
fn main() {
    println!("{:?} {:?} {:?}", number(b" 0 "), number(b"300"), number(&[255]));
}
```

`b"300"` is a literal for the bytes of a text.

**Expected output**

```text
Some(0) None None
```

**Step by step**

1. The first input decodes, trims to `0` and parses successfully.
2. The digits in 300 form valid text, but the number exceeds 255.
3. The last input fails decoding. The question mark returns `None` before parsing.

**Predict** · What happens with `b" 007 "`?

<details><summary>Show the reasoning</summary>

Trimming leaves three digits. Decimal parsing accepts the leading zeros and returns `Some(7)`.

</details>

**Chapter check** · Match each input to its outcome when you decode UTF-8, trim the text and parse a `u8`.

- `[255]`
- `[51, 48, 48]` (the digits 300)
- `[32, 48, 32]` (a space on each side of 0)

<details><summary>Check your answer</summary>

| Input bytes | Outcome |
|---|---|
| `[255]` | UTF-8 decoding fails |
| `[51, 48, 48]` (the digits 300) | Text is valid but the number is out of range |
| `[32, 48, 32]` (a space on each side of 0) | Parsing succeeds with zero |

Decoding checks the byte sequence. Parsing then checks the trimmed digits and range. Keeping those stages separate lets you report which one failed.

</details>

## Add up the numbers on a label
id: parse_label
difficulty: medium
minutes: 14
summary: Decode a label, parse each field and give up at the first bad one.
concepts: parse, Result, Option, ?, split_whitespace

A label holds decimal bytes separated by whitespace, such as `42 7`. Return their sum, at most 255. If the bytes aren’t text, or any field isn’t a number from 0 to 255, return `fallback`.

`42 7` gives 49, `200 100` gives 255, and `42 x` gives the fallback. An empty label gives 0. A leading plus is allowed.

### Hints
- Let `decode` return `None` for every kind of failure. Inside it, `.ok()?` turns a failed `Result` into an early return.
- `for field in text.split_whitespace()` visits the fields. It never gives you an empty one.
- Choose the fallback once, outside the helper. A sum of 0 is a valid answer.

### Starter
```rattle
pub fn solve(data: &[u8], fallback: u8) -> u8 {
    fn decode(data: &[u8]) -> Option<u8> {
        data.first().copied()
    }

    decode(data).unwrap_or(fallback)
}
```

### Solution
```rattle
pub fn solve(data: &[u8], fallback: u8) -> u8 {
    fn decode(data: &[u8]) -> Option<u8> {
        let text = std::str::from_utf8(data).ok()?;
        let mut sum = 0u8;
        for field in text.split_whitespace() {
            sum = sum.saturating_add(field.parse::<u8>().ok()?);
        }
        Some(sum)
    }

    decode(data).unwrap_or(fallback)
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

import re

# The characters that Rust counts as whitespace
SPACE = "[\t-\r \x85\xa0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000]+"

def reference(data, fallback):
    try:
        text = bytes(data).decode("utf-8")
    except UnicodeDecodeError:
        return fallback
    total = 0
    for field in filter(None, re.split(SPACE, text)):
        digits = field.removeprefix("+")
        if not (digits.isascii() and digits.isdigit()) or int(digits) > 255:
            return fallback
        total += int(digits)
    return min(total, 255)

def cases():
    return [dict(zip(['data', 'fallback'], values)) for values in [
        (list(b"42 7"), 1),
        (list(b" 42\n"), 7),
        (list(b"0"), 77),
        (list(b"200 100"), 3),
        (list(b"42 x"), 9),
        (list(b"256"), 1),
        (list(b"+7 007"), 8),
        ([], 91),
        (list(b"  "), 5),
        ([49, 32, 255], 5),
        (list(b"-1"), 11),
    ]]

def build():
    return Problem(slug="parse_label", title='Add up the numbers on a label', difficulty="medium",
                   summary='Decode a label, parse each field and give up at the first bad one.',
                   params=['data', 'fallback'], reference=reference, functional_cases=cases)
```

### Editorial
The `?` inside the loop leaves the whole helper, not only the loop. So one bad field is enough to give up, and no partial sum gets out.

The helper keeps a sum of 0 apart from a failure: `Some(0)` and `None` are different values. The caller sets the policy once. A real API would carry an error enum through `Result`, so that it can say which field was wrong.

```rattle
pub fn solve(data: &[u8], fallback: u8) -> u8 {
    fn decode(data: &[u8]) -> Option<u8> {
        let text = std::str::from_utf8(data).ok()?;
        let mut sum = 0u8;
        for field in text.split_whitespace() {
            sum = sum.saturating_add(field.parse::<u8>().ok()?);
        }
        Some(sum)
    }

    decode(data).unwrap_or(fallback)
}
```

# 8 · Structs, enums and traits
Model data so that wrong states can’t be written, and let generic code rely on a promise.

## Design a record and its methods
id: record_types
minutes: 10
summary: Choose whether a method reads, changes or consumes a record.
concepts: struct, impl, self, ownership, modules

Two parameters of the same type are easy to swap by accident. A `struct` groups related fields under names. An `impl` block places operations on the type. Here a one-use voucher turns into a credit.

```rattle
struct Voucher { units: u8 }
impl Voucher {
    fn new(units: u8) -> Voucher {
        Voucher { units }
    }
    fn value(&self) -> u8 {
        self.units
    }
    fn redeem(self) -> u8 {
        let Voucher { units } = self;
        units
    }
}

#[unconfined]
fn main() {
    let ticket = Voucher::new(12);
    let quoted = ticket.value();
    let paid = ticket.redeem();
    println!("{} {}", quoted, paid);
}
```

**Expected output**

```text
12 12
```

**Step by step**

1. Call the associated function `Voucher::new(12)` to construct a ticket with a named units field.
2. Use `ticket.value()` to read the units through a shared borrow. The caller still owns the ticket.
3. Move the ticket into `redeem`. Destructuring consumes it and returns the stored units. The two printed bytes agree.

`Voucher::new` is an associated function with no receiver. `Voucher { units }` is short for `Voucher { units: units }`. Calling `ticket.value()` borrows the receiver. A method with `&mut self` could change it through exclusive access. Calling `redeem` takes ownership and destructures the voucher. Using `ticket` again would fail. A type like `Voucher`, with no derive, is **linear**: each value has to be used up exactly once. You can’t copy it, and you can’t let it go out of scope. `redeem` uses it up by taking it apart. Both `quoted` and `paid` are ordinary copyable bytes.

**Organize a larger API.** In a crate, `mod pricing;` declares a module. A path such as `pricing::Voucher` names its type. Mark the type and methods `pub` to expose them across the module boundary. Keep fields private when a constructor must enforce a rule. In the editor, put local types and helpers inside `solve` and use full library paths. The driver supplies the rest of the crate.

**Type invariants.** A type can also carry a field like `ghost valid: { used ≤ capacity }`. Code that creates or changes a value must prove the fact, and the field takes no space at runtime. You will write one in chapter 14. See the [invariant and model example](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/GUIDE.md#invariants-and-models) for how to give a type a mathematical meaning in a contract.

**Reference card · Structs**

| Question | Answer |
|---|---|
| What is it for? | Keep values that belong together, with the methods that work on them |
| How do you write it? | `struct Bin { used: u8 }`, `Bin { used: 3 }`, `bin.used`, `impl Bin { fn room(&self) -> u8 { .. } }` |
| What must you prove? | Each `ghost` field, a rule about the other fields, whenever you create or change a value |
| What does a contract see? | Its fields, such as `self.now.used`, or a model that you choose |
| What differs from Rust? | Your own type is linear. Add `#[derive(Drop)]` if it may go out of scope, or `#[derive(Clone, Copy)]` for a small record |
| What goes wrong first? | “A value that can’t be dropped is lost here”. Add the derive, or use up the value |

**Predict** · Move `ticket.value()` below `ticket.redeem()`. Can you still read the voucher?

<details><summary>Show the reasoning</summary>

`redeem(self)` consumes `ticket`. A later `ticket.value()` needs a shared borrow of that same voucher, which the caller no longer owns.

</details>

## Compute a parcel’s net load
id: parcel_method
difficulty: easy
minutes: 6
summary: Consume an owned record and limit its net weight.
concepts: struct, impl, self, destructuring

Complete the consuming `net` method. Subtract the packaging tare from the gross weight with a floor of zero. Then cap the net value at the caller’s limit. For `(20, 6, 15)` return 14. For `(3, 8, 9)` return 0.

### Hints
- Destructuring the parcel consumes both fields.
- Use `weight.saturating_sub(tare)` before applying the limit.

### Starter
```rattle
pub fn solve(weight: u8, tare: u8, limit: u8) -> u8 {
    struct Parcel { weight: u8, tare: u8 }
    impl Parcel {
        fn net(self) -> u8 {
            let Parcel { weight, tare } = self;
            weight
        }
    }
    Parcel { weight, tare }.net().min(limit)
}
```

### Solution
```rattle
pub fn solve(weight: u8, tare: u8, limit: u8) -> u8 {
    struct Parcel { weight: u8, tare: u8 }
    impl Parcel {
        fn net(self) -> u8 {
            let Parcel { weight, tare } = self;
            weight.saturating_sub(tare)
        }
    }
    Parcel { weight, tare }.net().min(limit)
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(weight, tare, limit):
    return min(limit, max(0, weight - tare))

def cases():
    return [dict(zip(['weight', 'tare', 'limit'], values)) for values in [
        (20, 6, 15),
        (3, 8, 9),
        (0, 0, 0),
        (255, 10, 200),
        (90, 90, 99),
        (4, 0, 9),
        (255, 0, 255),
    ]]

def build():
    return Problem(slug="parcel_method", title="Compute a parcel’s net load", difficulty="easy",
                   summary="Consume an owned record and limit its net weight.", params=['weight', 'tare', 'limit'],
                   reference=reference, functional_cases=cases)
```

### Editorial
Unpack the owned record once. The method handles packaging and the caller applies the dock limit. Capping gross weight before subtracting tare would turn the first example into 9.

```rattle
pub fn solve(weight: u8, tare: u8, limit: u8) -> u8 {
    struct Parcel { weight: u8, tare: u8 }
    impl Parcel {
        fn net(self) -> u8 {
            let Parcel { weight, tare } = self;
            weight.saturating_sub(tare)
        }
    }
    Parcel { weight, tare }.net().min(limit)
}
```

## Say how long a borrow lasts
id: borrow_lifetimes
minutes: 12
summary: Name the lifetime of borrowed data and keep two results of one reader.
concepts: lifetimes, borrowed fields, modules

A function that returns a reference has to say what the reference borrows from. Mostly the compiler fills that in. In a method with `&mut self`, it assumes that the result borrows from `self`. Sometimes that is too careful: a reader that walks over a buffer returns parts of the **buffer**, not of itself. A **lifetime** such as `'a` lets you say so.

```rattle
mod reader {
    #[derive(Drop)]
    pub struct Reader<'a> {
        rest: &'a [u8],
    }

    impl<'a> Reader<'a> {
        pub fn new(data: &'a [u8]) -> Self {
            Self { rest: data }
        }

        pub fn take(&mut self, count: usize) -> Option<&'a [u8]> {
            let (part, rest) = self.rest.split_at_checked(count)?;
            self.rest = rest;
            Some(part)
        }
    }
}

use reader::Reader;

#[unconfined]
fn main() {
    let message = [2u8, 1, 7, 7, 9];
    let mut reader = Reader::new(&message);
    let kind = reader.take(2);
    let body = reader.take(3);
    let more = reader.take(1);
    println!("{:?} {:?} {:?}", kind, body, more);
}
```

**Expected output**

```text
Some([2, 1]) Some([7, 7, 9]) None
```

**Step by step**

1. `Reader<'a>` holds a slice that lives for `'a`. The reader can’t outlive the message.
2. `take` returns `&'a [u8]`. So the part lives as long as the message, whatever happens to the reader.
3. `kind` is still in use while the second `take` changes the reader. That is allowed because `kind` borrows from the message.
4. `split_at_checked` returns `None` if fewer bytes are left, and `?` passes it on. Then the reader stays where it was.

**Leave out the `'a` in the result of `take`.** Then `Option<&[u8]>` means: borrowed from the reader. The first part would keep the reader borrowed, and the second `take` would be refused.

**A module draws a line.** `rest` is private to `mod reader`. Code outside can’t move the position by hand and can use only `new` and `take`. `use` brings the name `Reader` into scope. In the exercises of this course, a module and its `use` go inside `solve`.

**A lifetime changes nothing at run time.** It is a statement about the program that the compiler checks, much like a contract. More examples: [lifetimes in the Rust course](https://gymhub.dev/gyms/rust/rust_lifetimes).

**Predict** · Can a function create an array, make a `Reader` for it and return the result of `take(1)`?

<details><summary>Show the reasoning</summary>

No. The result borrows from the array, and the array ends with the function. No lifetime can stretch the life of the data. Return an owned value instead, for example with `to_vec()`.

</details>

## Keep the longest record
id: longest_record
difficulty: medium
minutes: 16
summary: Hold on to one record while the reader moves to the next.
concepts: lifetimes, readers, borrowed data

A message is a row of records. Each record starts with a byte that gives its length, and that many bytes follow. Return the bytes of the longest record. If two are equally long, the first one wins. Stop at a record that is cut off, and return an empty list if there is no complete record.

For `[1, 9, 3, 4, 5, 6]` the records are `[9]` and `[4, 5, 6]`, so the answer is `[4, 5, 6]`.

The compiler refuses the starter: `solve` still needs the longest record when it asks for the next one. Repair the reader. Don’t copy the records along the way.

### Hints
- From what does the result of `record` borrow, as the signature stands? From what should it?
- `take` already names the lifetime. Compare the two signatures.
- Once it compiles, test two records of the same length.

### Starter
```rattle
pub fn solve(data: &[u8]) -> Vec<u8> {
    mod reader {
        #[derive(Drop)]
        pub struct Reader<'a> {
            rest: &'a [u8],
        }

        impl<'a> Reader<'a> {
            pub fn new(data: &'a [u8]) -> Self {
                Self { rest: data }
            }

            fn take(&mut self, count: usize) -> Option<&'a [u8]> {
                let (part, rest) = self.rest.split_at_checked(count)?;
                self.rest = rest;
                Some(part)
            }

            pub fn record(&mut self) -> Option<&[u8]> {
                let &count = self.take(1)?.first()?;
                self.take(count as usize)
            }
        }
    }

    use reader::Reader;

    let mut reader = Reader::new(data);
    let mut longest: &[u8] = &[];
    while let Some(record) = reader.record() {
        if record.len() >= longest.len() {
            longest = record;
        }
    }
    longest.to_vec()
}
```

### Solution
```rattle
pub fn solve(data: &[u8]) -> Vec<u8> {
    mod reader {
        #[derive(Drop)]
        pub struct Reader<'a> {
            rest: &'a [u8],
        }

        impl<'a> Reader<'a> {
            pub fn new(data: &'a [u8]) -> Self {
                Self { rest: data }
            }

            fn take(&mut self, count: usize) -> Option<&'a [u8]> {
                let (part, rest) = self.rest.split_at_checked(count)?;
                self.rest = rest;
                Some(part)
            }

            pub fn record(&mut self) -> Option<&'a [u8]> {
                let &count = self.take(1)?.first()?;
                self.take(count as usize)
            }
        }
    }

    use reader::Reader;

    let mut reader = Reader::new(data);
    let mut longest: &[u8] = &[];
    while let Some(record) = reader.record() {
        if record.len() > longest.len() {
            longest = record;
        }
    }
    longest.to_vec()
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(data):
    best, i = [], 0
    while i < len(data) and i + 1 + data[i] <= len(data):
        record = data[i + 1:i + 1 + data[i]]
        if len(record) > len(best):
            best = record
        i += 1 + data[i]
    return best

def cases():
    return [dict(zip(['data'], values)) for values in [
        ([1, 9, 3, 4, 5, 6],),
        ([],),
        ([0],),
        ([2, 1, 2, 2, 3, 4],),
        ([5, 1, 2],),
        ([1, 7, 4, 1, 2],),
        ([0, 0, 1, 8, 0],),
        ([3, 1, 2, 3, 1, 9],),
    ]]

def build():
    return Problem(slug="longest_record", title='Keep the longest record', difficulty="medium",
                   summary='Hold on to one record while the reader moves to the next.',
                   params=['data'], reference=reference, functional_cases=cases)
```

### Editorial
With `Option<&[u8]>`, the compiler reads the signature as a borrow from the reader. The body would allow more, but callers see only the signature. `Option<&'a [u8]>` tells them that the record belongs to the message.

The second mistake was `>=`, which lets the last of several equal records win.

You could make the first version compile with `to_vec()` for each record. That costs an allocation for each one, only to work around a signature that says too little. A weak contract causes the same kind of work for its callers.

```rattle
pub fn solve(data: &[u8]) -> Vec<u8> {
    mod reader {
        #[derive(Drop)]
        pub struct Reader<'a> {
            rest: &'a [u8],
        }

        impl<'a> Reader<'a> {
            pub fn new(data: &'a [u8]) -> Self {
                Self { rest: data }
            }

            fn take(&mut self, count: usize) -> Option<&'a [u8]> {
                let (part, rest) = self.rest.split_at_checked(count)?;
                self.rest = rest;
                Some(part)
            }

            pub fn record(&mut self) -> Option<&'a [u8]> {
                let &count = self.take(1)?.first()?;
                self.take(count as usize)
            }
        }
    }

    use reader::Reader;

    let mut reader = Reader::new(data);
    let mut longest: &[u8] = &[];
    while let Some(record) = reader.record() {
        if record.len() > longest.len() {
            longest = record;
        }
    }
    longest.to_vec()
}
```

## Enums, traits and type parameters
id: type_choices
minutes: 10
summary: Separate a choice of variants from a choice of types.
concepts: enum, match, trait, generics, Drop, Ord

A record has all its fields. An enum holds one variant at a time. Each variant can carry different data. Match arms can bind that data as they consume it.

```rattle
enum Reading { Measured(u8), Offline }

fn display(reading: Reading) -> u8 {
    match reading {
        Reading::Measured(value) => value,
        Reading::Offline => 0,
    }
}

fn twice<T: Copy>(x: T) -> (T, T) {
    (x, x)
}

#[unconfined]
fn main() {
    let (first, spare) = twice(7u8);
    let measured = display(Reading::Measured(first));
    let missing = display(Reading::Offline);
    println!("{} {} {}", measured, spare, missing);
}
```

**Expected output**

```text
7 7 0
```

**Step by step**

1. Pass `7u8` to `twice`. The `Copy` bound permits two copies, bound to `first` and `spare`.
2. Wrap the first copy in `Reading::Measured`. The match in `display` extracts its byte.
3. Pass `Reading::Offline` instead. This variant has no payload, so the display supplies its fallback of 0.

There is no payload to use in the offline branch. If you add a third variant, an exhaustive match without a wildcard directs you to every decision you must revisit.

A **trait** describes behavior shared by types. A generic function names a type parameter in angle brackets and asks only for the operations it needs. `Copy` permits reusing a value, `Drop` permits discarding it, and `Ord` supplies a total order for comparisons.

At `twice(7u8)` the compiler infers `T = u8`. Removing the bound leaves no justification for duplicating an arbitrary resource. A function that chooses between two owned candidates also has to account for the unused one. In plain Rattle a new generic parameter starts linear, so that choice matters even if every current caller passes bytes.

**Reference card · Enums and match**

| Question | Answer |
|---|---|
| What is it for? | A value that is one of several alternatives, each with its own data |
| How do you write it? | `enum Reading { Measured(u8), Offline }`, `match r { Reading::Measured(v) => .., Reading::Offline => .. }` |
| What must you prove? | Nothing. The compiler checks that the arms cover every variant |
| What does a contract see? | `types.Measured v` and `types.Offline`. Split a claim by cases with `elim r [ types.Offline ↦ .. \| types.Measured v ↦ .. ]`, which the lesson on trait promises explains |
| What differs from Rust? | An enum that is linear must be used up in every arm, so `_ =>` can’t throw one away |
| What goes wrong first? | In an `elim`, a misspelled variant is a new variable and matches everything |

**Predict** · Can the caller tell a measured zero from an offline sensor after calling `display`?

<details><summary>Show the reasoning</summary>

`Measured(0)` carries a real observation while `Offline` carries none. Both display as 0. Keep the variant until that distinction can safely be lost.

</details>

## Decode an inventory command
id: command_enum
difficulty: medium
minutes: 12
summary: Separate wire codes from changes to stock.
concepts: enum, match, payload

Map tag 1 to an incoming shipment, 2 to an outgoing shipment, and all other tags to Ignore. Apply the decoded command. Cap increases at 255 and decreases at 0. For `(6, 2, 9)` return 0. For `(6, 8, 9)` return 6.

### Hints
- Build a Change first so only the two valid variants carry counts.
- Match all three variants and bind the payload in each shipment arm.

### Starter
```rattle
pub fn solve(stock: u8, tag: u8, count: u8) -> u8 {
    enum Change { In(u8), Out(u8), Ignore }
    let command = Change::Ignore;
    match command {
        Change::In(n) => stock,
        Change::Out(n) => stock,
        Change::Ignore => stock,
    }
}
```

### Solution
```rattle
pub fn solve(stock: u8, tag: u8, count: u8) -> u8 {
    enum Change { In(u8), Out(u8), Ignore }
    let command = match tag {
        1 => Change::In(count),
        2 => Change::Out(count),
        _ => Change::Ignore,
    };
    match command {
        Change::In(n) => stock.saturating_add(n),
        Change::Out(n) => stock.saturating_sub(n),
        Change::Ignore => stock,
    }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(stock, tag, count):
    if tag == 1:
        return min(255, stock + count)
    return max(0, stock - count) if tag == 2 else stock

def cases():
    return [dict(zip(['stock', 'tag', 'count'], values)) for values in [
        (6, 2, 9),
        (6, 8, 9),
        (250, 1, 8),
        (4, 1, 3),
        (5, 2, 2),
        (4, 0, 255),
        (0, 2, 0),
    ]]

def build():
    return Problem(slug="command_enum", title="Decode an inventory command", difficulty="medium",
                   summary="Separate wire codes from changes to stock.", params=['stock', 'tag', 'count'],
                   reference=reference, functional_cases=cases)
```

### Editorial
The decoder handles unknown tags once. After that, the exhaustive match expresses only valid operations. Saturating arithmetic prevents a count near either endpoint from wrapping.

```rattle
pub fn solve(stock: u8, tag: u8, count: u8) -> u8 {
    enum Change { In(u8), Out(u8), Ignore }
    let command = match tag {
        1 => Change::In(count),
        2 => Change::Out(count),
        _ => Change::Ignore,
    };
    match command {
        Change::In(n) => stock.saturating_add(n),
        Change::Out(n) => stock.saturating_sub(n),
        Change::Ignore => stock,
    }
}
```

## State the capabilities of a type parameter
id: ordered_values
minutes: 6
summary: Use trait bounds to describe what a helper needs from its inputs.
concepts: generics, Ord, Drop

`larger` should work for bytes and for 16-bit numbers. The type parameter `T` stands for either one. Its bounds list what the function does with a `T`: compare two of them, and let one go.

```rattle
fn larger<T: Ord + Drop>(a: T, b: T) -> T {
    if a > b { a } else { b }
}

#[unconfined]
fn main() {
    let small = larger(7u8, 3u8);
    let big = larger(260u16, 500u16);
    println!("{} {}", small, big);
}
```

**Expected output**

```text
7 500
```

**Step by step**

1. The first call chooses `u8` for `T` and compares 7 with 3.
2. The second call chooses `u16` for `T` and keeps 500.
3. `Ord` permits the comparison. `Drop` permits the unused input to leave scope.

**Predict** · Can one call take `7u8` and `500u16`?

<details><summary>Show the reasoning</summary>

Both parameters use the same `T`. Convert 7 to `u16` before the call to make the types agree.

</details>

## Select a minimum with a generic helper
id: generic_pair
difficulty: medium
minutes: 10
summary: Write a comparison that can discard the unused value.
concepts: Ord, Drop, type bounds

Return the smallest of three bytes with a helper `least` that works for any type its body can handle. For `(9, 1, 8)` return 1.

The starter promises nothing about `T`, so its body can’t do much with one. Write the body, and add only the bounds that it needs.

### Hints
- The body compares two values and lets one of them go. Which bound allows each?
- Run the starter as it is. The message says what happens to `b`.

### Starter
```rattle
pub fn solve(a: u8, b: u8, c: u8) -> u8 {
    fn least<T>(a: T, b: T) -> T {
        a
    }
    least(least(a, b), c)
}
```

### Solution
```rattle
pub fn solve(a: u8, b: u8, c: u8) -> u8 {
    fn least<T: Ord + Drop>(a: T, b: T) -> T {
        if a < b { a } else { b }
    }
    least(least(a, b), c)
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(a, b, c):
    return min(a,b,c)

def cases():
    return [dict(zip(['a', 'b', 'c'], values)) for values in [
        (9, 1, 8),
        (8, 7, 1),
        (0, 255, 2),
        (4, 4, 4),
        (5, 3, 3),
        (255, 255, 255),
    ]]

def build():
    return Problem(slug="generic_pair", title="Select a minimum with a generic helper", difficulty="medium",
                   summary="Write a comparison that can discard the unused value.", params=['a', 'b', 'c'],
                   reference=reference, functional_cases=cases)
```

### Editorial
The helper needs comparison and permission to discard a value. No candidate is duplicated. Keeping the smaller result after each comparison gives the minimum in two comparisons.

```rattle
pub fn solve(a: u8, b: u8, c: u8) -> u8 {
    fn least<T: Ord + Drop>(a: T, b: T) -> T {
        if a < b { a } else { b }
    }
    least(least(a, b), c)
}
```

## Put a promise into a trait
id: trait_contract
minutes: 14
summary: Let generic code rely on what a method returns, for every type that implements it.
concepts: traits, ghost members, generic contracts

Generic code knows nothing about a type except its bounds. In Rust a bound promises that a method exists. It says nothing about what the method returns. In Rattle the trait can promise that as well.

The problem is how to say it. Each type computes its weight in its own way. So the trait declares a **ghost member**, a function that exists only in contracts, and each `impl` fills it in.

```rattle
#[derive(Clone, Copy)]
enum Slot {
    Empty,
    Holding(u8),
}

trait Weigh {
    ghost grams: { Self → ℕ };

    fn weight(&self) -> u8
        ensures { result ≡ grams self.now };
}

impl Weigh for Slot {
    ghost grams = { λ slot. elim slot [ types.Empty ↦ 0 | types.Holding g ↦ g ] };

    fn weight(&self) -> u8 {
        match *self {
            Slot::Empty => 0,
            Slot::Holding(grams) => grams,
        }
    }
}

fn is_heavier<T: Weigh>(left: &T, right: &T) -> bool
    ensures { result ≡ ltb (T-Weigh.grams right.now) (T-Weigh.grams left.now) }
{
    left.weight() > right.weight()
}

#[unconfined]
fn main() {
    println!("{}", is_heavier(&Slot::Holding(9), &Slot::Empty));
    println!("{}", is_heavier(&Slot::Empty, &Slot::Holding(9)));
}
```

**Expected output**

```text
true
false
```

**Step by step**

1. `ghost grams: { Self → ℕ };` declares a function from a value of the type to a number. It takes no space, and no code can call it.
2. `weight` promises to return that number. An `impl` can’t change the promise, only meet it.
3. For `Slot`, `λ slot. elim slot [ .. ]` is the function: 0 for `Empty`, and the stored number for `Holding`. The checker compares it with the body of `weight`.
4. `is_heavier` is proved once, for every type that implements `Weigh`. Its contract names the ghost member as `T-Weigh.grams`: the type parameter, a dash, the trait, and the member.

| Where | You write |
|---|---|
| In the trait | `ghost name: { TYPE };` and clauses that use `name` |
| In an `impl` | `ghost name = { DEFINITION };` and no clauses |
| In a generic function’s clause | `T-Trait.name` |

To type a symbol, enter a backslash and its name, and pick the suggestion: `\lambda` for `λ`, `\to` for `→`, `\times` for `×`, `\equiv` for `≡`, `\N` for `ℕ` and `\mapsto` for `↦`.

**What does `λ` mean?** `λ x. e` in a contract is like the closure `|x| e` in code. `elim` is like `match`, and `↦` stands where Rust has `=>`. `ltb a b` is the test `a < b` as a `bool`, while `a < b` alone is a claim.

**What about `#[total]`?** The trait doesn’t say that `weight` ends. On a generic function, `#[total]` assumes that the methods of its bounds are total too. A total caller then has to pass a type whose methods are. That is why each `impl` in the next exercise carries `#[total]`.

**Reference card · Traits and generics**

| Question | Answer |
|---|---|
| What is it for? | One function that works for every type with a certain ability |
| How do you write it? | `trait T { fn f(&self) -> u8; }`, `impl T for S { .. }`, `fn g<A: T>(a: &A)`, or `a: &impl T` for short |
| What must you prove? | In each `impl`, the trait’s clauses. In the generic function, everything, for a type that you know nothing else about |
| What does a contract see? | The ghost members, as `A-T.name` |
| What differs from Rust? | A type parameter is linear. Write `A: T + Drop` if the function lets one go out of scope |

**What goes wrong first?** You write an `ensures` on a method in an `impl`. Rattle refuses it, because generic callers only ever see the trait. If one type has more to promise, add another method or ghost member to the trait.

**Predict** · Someone changes `Slot::Empty => 0` to `Slot::Empty => 1` in the body only. Which part fails to check, `weight` or `is_heavier`?

<details><summary>Show the reasoning</summary>

`weight` for `Slot`, because 1 isn’t `grams` of an empty slot. `is_heavier` isn’t affected. It was proved from the trait’s promise, without looking at any `impl`.

</details>

## Compare two tariffs
id: generic_tariff
difficulty: hard
minutes: 18
summary: Add a ghost member so that a generic function can prove its answer.
concepts: ghost members, trait bounds, generic contracts

A phone company has two tariffs. `Flat` charges a fixed fee, and `Metered` charges half of the minutes used, rounded down. Return the higher of the two charges.

The bodies are right. The trait promises nothing, though, so `higher` can’t prove anything about its result, and `solve` can’t either. Add what is missing:

1. A ghost member in `Tariff`, and a clause on `charge` that uses it.
2. A definition of that member in each `impl`.
3. A clause on `higher` that says which charge it returns.

### Hints
- Start with the trait: `ghost cents: { Self → ℕ };`. What should `charge` promise about `cents self.now`?
- The fields of a value are available in a definition: `λ it. it.fee`.
- `higher` has two type parameters, so its clause mentions both `A-Tariff.cents a.now` and `B-Tariff.cents b.now`. In the contract, `max x y` is the larger number.

### Starter
```rattle
#[total]
pub fn solve(fee: u8, minutes: u8) -> u8
    ensures { result ≡ max fee (minutes / 2) }
{
    trait Tariff {
        fn charge(&self) -> u8;
    }

    #[derive(Clone, Copy)]
    struct Flat { fee: u8 }

    #[derive(Clone, Copy)]
    struct Metered { minutes: u8 }

    impl Tariff for Flat {
        #[total]
        fn charge(&self) -> u8 { self.fee }
    }

    impl Tariff for Metered {
        #[total]
        fn charge(&self) -> u8 { self.minutes / 2 }
    }

    #[total]
    fn higher<A: Tariff, B: Tariff>(a: &A, b: &B) -> u8 {
        let x = a.charge();
        let y = b.charge();
        if x < y { y } else { x }
    }

    higher(&Flat { fee }, &Metered { minutes })
}
```

### Solution
```rattle
#[total]
pub fn solve(fee: u8, minutes: u8) -> u8
    ensures { result ≡ max fee (minutes / 2) }
{
    trait Tariff {
        ghost cents: { Self → ℕ };

        fn charge(&self) -> u8
            ensures { result ≡ cents self.now };
    }

    #[derive(Clone, Copy)]
    struct Flat { fee: u8 }

    #[derive(Clone, Copy)]
    struct Metered { minutes: u8 }

    impl Tariff for Flat {
        ghost cents = { λ it. it.fee };

        #[total]
        fn charge(&self) -> u8 { self.fee }
    }

    impl Tariff for Metered {
        ghost cents = { λ it. it.minutes / 2 };

        #[total]
        fn charge(&self) -> u8 { self.minutes / 2 }
    }

    #[total]
    fn higher<A: Tariff, B: Tariff>(a: &A, b: &B) -> u8
        ensures { result ≡ max (A-Tariff.cents a.now) (B-Tariff.cents b.now) }
    {
        let x = a.charge();
        let y = b.charge();
        if x < y { y } else { x }
    }

    higher(&Flat { fee }, &Metered { minutes })
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(fee, minutes):
    return max(fee, minutes // 2)

def cases():
    return [dict(zip(['fee', 'minutes'], values)) for values in [
        (20, 90),
        (50, 90),
        (0, 0),
        (0, 1),
        (127, 255),
        (255, 255),
        (45, 90),
    ]]

def build():
    return Problem(slug="generic_tariff", title='Compare two tariffs', difficulty="hard",
                   summary='Add a ghost member so that a generic function can prove its answer.',
                   params=['fee', 'minutes'], reference=reference, functional_cases=cases)
```

### Editorial
Facts pass through three layers here. Each `impl` proves that its `charge` equals its own formula. The trait turns that into one promise with a name, `cents`. `higher` uses only the promise, and its own clause repeats the name. At the call, `solve` knows the two types, so `cents` becomes `fee` and `minutes / 2`.

Leave out any layer and the chain breaks. That is the price of proving `higher` once instead of once per type.

You could also write `higher` without generics and compare two numbers. For two types that is simpler, and often the better design. The trait pays off when other code will add types that you don’t know yet.

```rattle
#[total]
pub fn solve(fee: u8, minutes: u8) -> u8
    ensures { result ≡ max fee (minutes / 2) }
{
    trait Tariff {
        ghost cents: { Self → ℕ };

        fn charge(&self) -> u8
            ensures { result ≡ cents self.now };
    }

    #[derive(Clone, Copy)]
    struct Flat { fee: u8 }

    #[derive(Clone, Copy)]
    struct Metered { minutes: u8 }

    impl Tariff for Flat {
        ghost cents = { λ it. it.fee };

        #[total]
        fn charge(&self) -> u8 { self.fee }
    }

    impl Tariff for Metered {
        ghost cents = { λ it. it.minutes / 2 };

        #[total]
        fn charge(&self) -> u8 { self.minutes / 2 }
    }

    #[total]
    fn higher<A: Tariff, B: Tariff>(a: &A, b: &B) -> u8
        ensures { result ≡ max (A-Tariff.cents a.now) (B-Tariff.cents b.now) }
    {
        let x = a.charge();
        let y = b.charge();
        if x < y { y } else { x }
    }

    higher(&Flat { fee }, &Metered { minutes })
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

`struct Flat(u8)` has one field without a name. Such fields are numbered from 0, so you read it as `self.0`. The parts of a tuple work the same way. `struct Halve;`, as in the exercise, has no fields at all.

**Step by step**

1. `Flat` and `PerKilo` are different types. As `&dyn Rate` both have the same type, so they fit in one slice.
2. A `&dyn Rate` is two pointers: one to the value and one to a table with the functions of its type. `rate.charge(weight)` looks the function up in that table.
3. The first rate gives 5 and the second 2 × 4. The sum is 13.

| | `fn f<R: Rate>(r: &R)` | `fn f(r: &dyn Rate)` |
|---|---|---|
| The type is chosen | By the caller, for the whole call | By each value |
| One list | Holds one type | Holds any mix of types |
| A call | Goes through a table, or straight to the function where the compiler specializes `f` | Usually goes through the table of the value |

Rust makes a copy of a generic function for each type. Rattle may share one compiled copy and specialize it only where that pays off. So choose by meaning and not by speed: is there one type in a call, or a mix?

**A proof sees the trait, not the type.** Behind a `dyn` any impl may hide, even one that is written later. What every impl promises has to stand in the trait itself, as in the last lesson.

**Own the objects.** When a list should own its values, use `Vec<Box<dyn Rate + Drop>>`. A `dyn Rate` hides whether its type can be dropped, and Rattle doesn’t let such a value just go out of scope. `+ Drop` promises that it can.

**Predict** · You add a third type with an impl of `Rate`. Which lines of `total` change?

<details><summary>Show the reasoning</summary>

None. `total` knows only the trait. That is the reason to use a trait object. With an `enum` of all rates you would add a variant and an arm to each `match`, and the compiler would point to each `match` without a `_` arm. Choose `dyn` for an open list of types, and an `enum` for a closed one.

</details>

**Chapter check** · A method must change a voucher’s balance and let the caller redeem the same voucher later. Which receiver should it use?

- `self`
- `&self`
- `&mut self`

<details><summary>Check your answer</summary>

A mutable borrow lets the method update the balance. Once that borrow ends, the caller still owns the voucher and can pass it to `redeem`.

</details>

## Run readings through a chain of rules
id: rule_chain
difficulty: medium
minutes: 16
summary: Repair one rule in a list of trait objects and put the rules in the right order.
concepts: trait objects, impl blocks, order of operations

Each reading passes through a list of rules, one after the other. First `Halve` divides it by two. Then `Cap` cuts it down to the limit. Return the sum of the results, at most 255.

For `[30, 8, 5]` and limit 10 the readings become 10, 4 and 2, and the answer is 16.

The starter has two mistakes. Find and repair both. Keep the list of `&dyn Rule` and the loop.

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
                   summary='Repair one rule in a list of trait objects and put the rules in the right order.',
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

# 9 · Closures and iterators
Pass functions around with their contracts, and process sequences without index errors.

## Compose operations on a sequence
id: iterator_tools
minutes: 12
summary: Follow the item type through a lazy pipeline.
concepts: closures, iterators, filter, map, fold, windows

A closure is an anonymous function. `|x| x / 2` takes one input. `|acc, x| acc.max(x)` takes two. A closure can capture a local such as `limit`. The compiler can borrow what it reads, borrow mutably for updates or take ownership. `move` requests capture by value.

```rattle
#[unconfined]
fn main() {
    let data = [2u8, 8, 3];
    let limit = 5u8;
    let count = data.iter().copied()
        .filter(|&v| v < limit)
        .fold(0u8, |n, _| n.saturating_add(1));
    println!("{}", count);
}
```

**Expected output**

```text
2
```

**Step by step**

1. `iter` borrows each reading. `copied` converts each shared reference to a byte.
2. The filter captures the limit 5 and admits 2 and 3. The value 8 never reaches the fold.
3. The fold starts at zero and increments once per accepted item. Its final count is 2.

For data `[2, 8, 3]` and limit 5, the filter keeps 2 and 3. The fold sees two items and returns 2. An adapter like `filter` describes work. A consumer such as `fold` drives it by requesting items.

| Operation | What arrives or leaves |
|---|---|
| `iter()`, `iter_mut()`, `into_iter()` on an owned vector | Shared references, exclusive references, or owned items |
| `copied()` | Turns references to copyable values into values |
| `filter` | Inspects a reference to each item and retains matches |
| `map` | Consumes each incoming item and produces a transformed one |
| `enumerate`, `zip` | Pair items with indices, or pair two streams until one ends |
| `find`, `position`, `any`, `all` | Stop at a match, matching index or decisive Boolean |
| `collect`, `fold` | Build a collection or combine items into a single result |

`data.windows(2)` lends overlapping slices. For `[2, 8, 3]` they are `[2, 8]` and `[8, 3]`. In contrast, `chunks(2)` yields `[2, 8]` and `[3]`. The default proof of a `map` closure may need to work for an arbitrary slice. Establish the length inside the closure before indexing. A good error to recognize is an open `in_bounds` goal.

**Reference card · Iterators and closures**

| Question | Answer |
|---|---|
| What is it for? | Say what happens to each item without managing an index |
| How do you write it? | `xs.iter()` lends items, `.copied()` copies them, and `.map(\|x\| ..)`, `.filter(\|x\| ..)` and `.fold(0, \|sum, x\| ..)` build a chain |
| What must you prove? | Whatever the closure’s body does, for every argument that it could get. `\|x\| x + 1` on bytes can overflow |
| What does a contract see? | For a `for` loop, `now.x-iterator` is the list of items left. Contracts of longer chains are hard for the tactic |
| What differs from Rust? | The same adapters. A closure can have `requires` and `ensures` clauses |
| What goes wrong first? | A chain that you can’t prove. Write it as a `for` loop with an invariant |

**Predict** · Set the limit to 3. Does the sample equal to the limit contribute?

<details><summary>Show the reasoning</summary>

The comparison is strict. Only 2 passes `v < 3`, so the fold increments once and returns 1.

</details>

## Transform only qualifying readings
id: sum_filtered
difficulty: medium
minutes: 10
summary: Filter before rounding each reading and summing.
concepts: closures, filter, map, fold

Keep values at least `floor`, halve each using integer division, then sum with saturation. For `[3, 5, 7]` and floor 5 return 5. The halves are 2 and 3. Build the pipeline with iterator adapters.

### Hints
- After `copied()`, the predicate receives a reference to a byte and the mapper receives a byte.
- Fold from `0u8` and add each transformed item with saturation.

### Starter
```rattle
pub fn solve(data: &[u8], floor: u8) -> u8 {
    data.iter().copied().fold(0u8, |acc, v| acc.saturating_add(v))
}
```

### Solution
```rattle
pub fn solve(data: &[u8], floor: u8) -> u8 {
    data.iter().copied()
        .filter(|&v| v >= floor)
        .map(|v| v / 2)
        .fold(0u8, |acc, v| acc.saturating_add(v))
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(data, floor):
    return min(255, sum(v // 2 for v in data if v >= floor))

def cases():
    return [dict(zip(['data', 'floor'], values)) for values in [
        ([3, 5, 7], 5),
        ([], 0),
        ([7, 7], 7),
        ([4, 5, 6], 6),
        ([255, 255, 255], 0),
        ([1, 1, 1], 1),
        ([1, 2], 3),
    ]]

def build():
    return Problem(slug="sum_filtered", title="Transform only qualifying readings", difficulty="medium",
                   summary="Filter before rounding each reading and summing.", params=['data', 'floor'],
                   reference=reference, functional_cases=cases)
```

### Editorial
Filtering after halving would change eligibility. Halving after summation would let two discarded odd remainders contribute a unit. The pipeline needs one pass and constant accumulator space.

```rattle
pub fn solve(data: &[u8], floor: u8) -> u8 {
    data.iter().copied()
        .filter(|&v| v >= floor)
        .map(|v| v / 2)
        .fold(0u8, |acc, v| acc.saturating_add(v))
}
```

## Compare neighboring readings
id: window_pairs
minutes: 6
summary: Visit overlapping pairs with windows of length two.
concepts: windows, closures, slices

To compare each reading with the next one, use `windows(2)`. It slides forward by one item, so three readings give two pairs. `chunks(2)` would jump by two and skip the pair in between.

```rattle
#[unconfined]
fn main() {
    let data = [8u8, 3, 6];
    for pair in data.windows(2) {
        if pair.len() == 2 {
            println!("{}", pair[0].abs_diff(pair[1]));
        }
    }
}
```

**Expected output**

```text
5
3
```

**Step by step**

1. The first window holds 8 and 3. Their absolute difference is 5.
2. Sliding forward by one gives 3 and 6, a difference of 3.
3. The length check gives the verifier a bound for both indices.

**Predict** · How many differences are printed for one reading?

<details><summary>Show the reasoning</summary>

There is no complete pair, so the loop prints nothing. A maximum over this empty sequence needs a fallback.

</details>

## Find the largest adjacent jump
id: max_jump
difficulty: medium
minutes: 12
summary: Compare neighboring readings in a single pass.
concepts: windows, abs_diff, max, closure safety

Return the largest absolute difference between consecutive values. Fewer than two readings give 0. For `[2, 8, 3]` return 6. For `[1, 4, 7]` return 3. Use overlapping windows.

### Hints
- A range from the global minimum to the maximum may involve distant readings.
- Check the pair length before accessing positions 0 and 1. Reduce the mapped differences with `max` and handle the empty result.

### Starter
```rattle
pub fn solve(data: &[u8]) -> u8 {
    data.windows(2).map(|pair| 0u8).max().unwrap_or(0)
}
```

### Solution
```rattle
pub fn solve(data: &[u8]) -> u8 {
    data.windows(2)
        .map(|pair| if pair.len() == 2 { pair[0].abs_diff(pair[1]) } else { 0 })
        .max().unwrap_or(0)
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(data):
    return max((abs(a-b) for a,b in zip(data,data[1:])), default=0)

def cases():
    return [dict(zip(['data'], values)) for values in [
        ([2, 8, 3],),
        ([1, 4, 7],),
        ([7, 4, 1],),
        ([],),
        ([5],),
        ([0, 255],),
        ([6, 6, 6],),
        ([1, 2, 100],),
    ]]

def build():
    return Problem(slug="max_jump", title="Find the largest adjacent jump", difficulty="medium",
                   summary="Compare neighboring readings in a single pass.", params=['data'],
                   reference=reference, functional_cases=cases)
```

### Editorial
Each window advances one step. A length guard gives the verifier both index bounds. The fallback branch is unreachable for these windows, but also defines a safe closure on shorter slices. The pipeline takes linear time without copying the input.

```rattle
pub fn solve(data: &[u8]) -> u8 {
    data.windows(2)
        .map(|pair| if pair.len() == 2 { pair[0].abs_diff(pair[1]) } else { 0 })
        .max().unwrap_or(0)
}
```

## Pass a function and its contract
id: closure_contract
minutes: 12
summary: Accept a closure, keep its precondition and use its postcondition.
concepts: closures, Fn, requires, ensures, higher-order functions

A function that takes a closure can’t see its body. So how can it call one safely? It treats the closure like any other function: it has to meet the closure’s `requires`, and it may use its `ensures`.

```rattle
#[total]
fn on_both<F: Fn(u8) -> u8 + Drop>(left: u8, right: u8, change: F) -> (u8, u8)
    requires { (F-Fn.pre change left) × (F-Fn.pre change right) }
    ensures first { F-Fn.post change left result.0 }
    ensures second { F-Fn.post change right result.1 }
{
    (change(left), change(right))
}

#[unconfined]
fn main() {
    let next = |n: u8| -> u8
        requires { n < 9 }
        ensures { result ≡ n + 1 }
    { n + 1 };
    println!("{:?}", on_both(3, 8, next));
}
```

**Expected output**

```text
(4, 9)
```

**Step by step**

1. `next` is a closure with clauses. They come after its result type, and the body is then a block in braces.
2. `F-Fn.pre change left` means “the closure `change` accepts the argument `left`”. `on_both` doesn’t know what that takes, so it passes the question on to its caller.
3. `F-Fn.post change left result.0` means “`change` promises `result.0` for the argument `left`”.
4. In `main` the type of the closure is known. The checker replaces `pre` with `n < 9` and checks 3 and 8.

| Name | Read it as |
|---|---|
| `F-Fn.pre f x` | `f` may be called with `x` |
| `F-Fn.post f x y` | If `f x` returns `y`, this is what you know |
| `ensures first { .. }` | A clause with a name. Messages about it use that name |

As with traits, `#[total]` on `on_both` assumes that `change` ends without a panic.

**Three kinds of closures.** `Fn` can be called many times and only reads what it captured. `FnMut` may change what it captured. `FnOnce` can be called once, since it may use up what it captured. Ask for the weakest one that your body allows. The `+ Drop` is there because Rattle wants to know that the closure may be thrown away at the end.

**A shortcut.** If your function should only accept closures without a `requires` clause, write `F: Fn(u8) -> u8 + Drop + std::marker::Unconditional`. Then you don’t need the `pre` clause at all.

**Predict** · Change the call to `on_both(3, 9, next)`. Where does the error appear, in `on_both` or in `main`?

<details><summary>Show the reasoning</summary>

In `main`. `on_both` was proved for every closure and is still right. `main` has to show `9 < 9` and can’t.

</details>

**Chapter check** · What value reaches `sum`?

```
let data = [1u8, 4, 2, 6];
let sum = data.iter().copied()
    .filter(|&n| n >= 4)
    .fold(1u8, |acc, n| acc.saturating_add(n));
```

<details><summary>Check your answer</summary>

The filter keeps 4 and 6. The fold starts at 1, so the accumulator moves from 1 to 5 and then to 11.

</details>

## Apply a price rule twice
id: apply_twice
difficulty: hard
minutes: 20
summary: State what it takes to call a closure on its own result.
concepts: Fn, pre, post, quantifiers, closures

A shop raises a price by one, twice in a row. The helper `twice` applies any rule to a number and then to the result. Complete its contract, so that `solve` can use it. Keep both bodies.

This is harder than calling the closure on two numbers that the caller knows. The second call gets a number that only the closure can produce. So `twice` needs a promise about every number that the first call may return.

Type `\N`, `\to` and `\times` for `ℕ`, `→` and `×`. You need two sentences about a number in the middle. Here are their shapes:

| To say | Write |
|---|---|
| For every number `mid`: if `P mid`, then `Q mid` | `(mid : ℕ) → P mid → Q mid` |
| There is a number `mid` with `P mid` and `Q mid` | `(mid : ℕ) × P mid × Q mid` |

### Hints
- What does the first call `rule(x)` need? That is the first half of the `requires` clause.
- For the second call: whatever `mid` the first call may return, the rule has to accept it. “May return” is `F-Fn.post rule x mid`.
- For the `ensures` clause: there was a `mid` that the first call returned, and `result` is what the second call returned for it.

### Starter
```rattle
#[total]
pub fn solve(price: u8) -> u8
    requires { price < 100 }
    ensures { result ≡ price + 2 }
{
    #[total]
    fn twice<F: Fn(u8) -> u8 + Drop>(rule: F, x: u8) -> u8
        requires { F-Fn.pre rule x }
    {
        let mid = rule(x);
        rule(mid)
    }

    let raise = |n: u8| -> u8
        requires { n < 200 }
        ensures { result ≡ n + 1 }
    { n + 1 };

    twice(raise, price)
}
```

### Solution
```rattle
#[total]
pub fn solve(price: u8) -> u8
    requires { price < 100 }
    ensures { result ≡ price + 2 }
{
    #[total]
    fn twice<F: Fn(u8) -> u8 + Drop>(rule: F, x: u8) -> u8
        requires first { F-Fn.pre rule x }
        requires second { (mid : ℕ) → F-Fn.post rule x mid → F-Fn.pre rule mid }
        ensures { (mid : ℕ) × F-Fn.post rule x mid × F-Fn.post rule mid result }
    {
        let mid = rule(x);
        rule(mid)
    }

    let raise = |n: u8| -> u8
        requires { n < 200 }
        ensures { result ≡ n + 1 }
    { n + 1 };

    twice(raise, price)
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(price):
    if price >= 100:
        raise ValueError("requires price < 100")
    return price + 2

def cases():
    return [dict(zip(['price'], values)) for values in [
        (3,),
        (0,),
        (98,),
        (99,),
        (50,),
    ]]

def build():
    return Problem(slug="apply_twice", title='Apply a price rule twice', difficulty="hard",
                   summary='State what it takes to call a closure on its own result.',
                   params=['price'], reference=reference, functional_cases=cases)
```

### Editorial
Writing `x < 199` into `twice` wouldn’t help. The helper is proved for every closure `F`, and another closure might refuse 50. Only `F-Fn.pre` speaks about the closure that was passed.

The second precondition covers every number that the first call may return, because a contract can allow several results. `solve` then has to show: if `mid ≡ price + 1`, then `mid < 200`.

The `ensures` clause names the number in the middle without saying which one it is. `solve` takes it apart: some `mid` equals `price + 1`, and `result` equals `mid + 1`. You will see the same two shapes for any function that runs other functions in a row.

```rattle
#[total]
pub fn solve(price: u8) -> u8
    requires { price < 100 }
    ensures { result ≡ price + 2 }
{
    #[total]
    fn twice<F: Fn(u8) -> u8 + Drop>(rule: F, x: u8) -> u8
        requires first { F-Fn.pre rule x }
        requires second { (mid : ℕ) → F-Fn.post rule x mid → F-Fn.pre rule mid }
        ensures { (mid : ℕ) × F-Fn.post rule x mid × F-Fn.post rule mid result }
    {
        let mid = rule(x);
        rule(mid)
    }

    let raise = |n: u8| -> u8
        requires { n < 200 }
        ensures { result ≡ n + 1 }
    { n + 1 };

    twice(raise, price)
}
```

# 10 · Search, sorting and collections
Choose a structure for lookup, order or priority, and search in fewer steps.

## Select the middle value
id: ordered_data
minutes: 7
summary: Order two of three values and see where the third belongs.
concepts: median, tuples, duplicates, min, max

**Select the middle reading.** A single faulty sensor can distort an average. With 4, 250 and 5, the median is 5. Order the first two values using a tuple.

```rattle
#[unconfined]
fn main() {
    let (a, b, c) = (4u8, 250u8, 5u8);
    let bounds = (a.min(b), a.max(b));
    let (lo, hi) = bounds;
    println!("{} {}", lo, hi);
    println!("{} {}", c < lo, c > hi);
}
```

**Expected output**

```text
4 250
false false
```

**Step by step**

1. Order 4 and 250 into the pair `(lo, hi)`. The input order of those two readings no longer matters.
2. The second `let` takes the pair apart.
3. Compare the third reading with both ends. It is neither below `lo` nor above `hi`, so it lies between them, and the median is 5.

The third reading can be in one of three places.

| Where is `c`? | Sorted order | Median |
|---|---|---|
| Below `lo` | `c, lo, hi` | `lo` |
| Between them | `lo, c, hi` | `c` |
| Above `hi` | `lo, hi, c` | `hi` |

No case needs a sum, so nothing can overflow. Equal readings are no problem either. If `c` equals `lo`, the first two rows give the same number.

**Predict** · Change the third reading to 255. What does the second line print, and which reading is the median?

<details><summary>Show the reasoning</summary>

It prints `false true`. The reading is above `hi`, so the sorted order is 4, 250, 255 and the median is 250.

</details>

## Filter out an extreme reading
id: median_reading
summary: Use an ordered pair to select the middle value, including ties.
difficulty: medium
minutes: 12
concepts: median of three, tuples, min, max

Return the middle of three readings in any order. Keep duplicates. For `(250, 5, 4)` return 5 and for `(9, 2, 9)` return 9. Use the ordered pair in the starter to decide where the third value belongs.

### Hints
- Try a third value below, between and above the pair.
- The contract caps `c` at the upper endpoint and then raises it to the lower endpoint if necessary.

### Starter
```rattle
#[total]
pub fn solve(a: u8, b: u8, c: u8) -> u8
    ensures { result ≡ max (min a b) (min (max a b) c) }
{
    let (lo, hi) = (a.min(b), a.max(b));
    c
}
```

### Solution
```rattle
#[total]
pub fn solve(a: u8, b: u8, c: u8) -> u8
    ensures { result ≡ max (min a b) (min (max a b) c) }
{
    let (lo, hi) = (a.min(b), a.max(b));
    if c < lo { lo } else if c > hi { hi } else { c }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(a, b, c):
    return sorted((a, b, c))[1]

def cases():
    return [dict(zip(['a', 'b', 'c'], values)) for values in [
        (4, 5, 250), (4, 250, 5), (5, 4, 250), (5, 250, 4), (250, 4, 5),
        (250, 5, 4), (9, 2, 9), (0, 255, 0), (255, 255, 255), (1, 1, 2),
    ]]

def build():
    return Problem(slug="median_reading", title="Filter out an extreme reading", difficulty="medium",
                   summary="median of three, tuples, min, max", params=['a', 'b', 'c'], reference=reference, functional_cases=cases)
```

### Editorial
When `c` is outside the interval, the nearer endpoint is the middle of the three. Otherwise `c` itself occupies the middle. Selecting by comparisons avoids the overflow in a sum-minus-extremes formula.

```rattle
#[total]
pub fn solve(a: u8, b: u8, c: u8) -> u8
    ensures { result ≡ max (min a b) (min (max a b) c) }
{
    let (lo, hi) = (a.min(b), a.max(b));
    if c < lo { lo } else if c > hi { hi } else { c }
}
```

## Search for the first qualifying position
id: first_boundary
minutes: 10
summary: Halve a sorted list until only one position is left.
concepts: binary search, lower bound, duplicates, partition_point

In a list of 1,000 sorted loads you don’t have to look at each one to find the first that is large enough. Look at the middle. If it is too small, so is everything before it. If it is large enough, the answer is there or further left. Either way half of the list is gone, and ten looks are enough.

The answer is called the **lower bound**: the first position whose value is at least the key. It can be the length of the list, so check it before you use it as an index.

```rattle
fn first_at_least(items: &[u8], key: u8) -> usize {
    let mut left = 0;
    let mut right = items.len();
    while left < right {
        let mid = left + (right - left) / 2;
        match items.get(mid) {
            Some(&v) if v < key => left = mid + 1,
            _ => right = mid,
        }
    }
    left
}

#[unconfined]
fn main() {
    let loads = [2u8, 6, 6, 9];
    for key in [1u8, 6, 10] {
        let pos = loads.partition_point(|&v| v < key);
        println!("{} {}", first_at_least(&loads, key), pos);
    }
}
```

**Expected output**

```text
0 0
1 1
4 4
```

**Step by step**

1. The unknown part is the interval from `left` up to, but without, `right`. Everything before `left` is smaller than the key. Everything from `right` onward is at least the key.
2. The middle is `left + (right - left) / 2`. You know from chapter 1 why it isn’t `(left + right) / 2`.
3. For key 6 the first middle is position 2, which holds a 6. The answer may be further left, so `right` becomes 2. Then position 1 also holds a 6, and position 0 holds a 2. The answer is 1, the first of the two.
4. `partition_point` does the same search. You give it a test that is true for a first part of the list and false for the rest, and it finds where the test changes.

The loop ends because each pass makes the interval smaller. Chapter 17 proves that, and that the answer is right.

**Predict** · What changes for key 6 if both comparisons become `v <= key`?

<details><summary>Show the reasoning</summary>

Both sixes join the skipped prefix. The position moves to 3, the index of 9.

</details>

## Find the first suitable bay
id: lower_bound
summary: Search sorted capacities in two comparisons and handle duplicates.
difficulty: medium
minutes: 10
concepts: binary search, lower bound, duplicates

The capacities `a, b, c` are sorted in nondecreasing order. Return the first zero-based index with capacity at least `key`, or 3 if none fits. Start in the middle and use at most two comparisons. For `(2, 5, 5)`, keys 2, 3, 5 and 6 give 0, 1, 1 and 3. Read `⊎` as “or” between the four possible answers.

### Hints
- If `b < key`, both positions 0 and 1 are too small.
- On equality with the middle you still need to check position 0. In the other half compare with `c`.

### Starter
```rattle
#[total]
pub fn solve(a: u8, b: u8, c: u8, key: u8) -> u8
    requires { (a ≤ b) × (b ≤ c) }
    ensures {
        ((result ≡ 0) × (key ≤ a))
            ⊎ ((result ≡ 1) × (a < key) × (key ≤ b))
            ⊎ ((result ≡ 2) × (b < key) × (key ≤ c))
            ⊎ ((result ≡ 3) × (c < key))
    }
{
    if b < key { 2 } else { 1 }
}
```

### Solution
```rattle
#[total]
pub fn solve(a: u8, b: u8, c: u8, key: u8) -> u8
    requires { (a ≤ b) × (b ≤ c) }
    ensures {
        ((result ≡ 0) × (key ≤ a))
            ⊎ ((result ≡ 1) × (a < key) × (key ≤ b))
            ⊎ ((result ≡ 2) × (b < key) × (key ≤ c))
            ⊎ ((result ≡ 3) × (c < key))
    }
{
    if b < key {
        if c < key { 3 } else { 2 }
    } else {
        if a < key { 1 } else { 0 }
    }
}
```

### Files
```python file=problem.py
from bisect import bisect_left
from gymkit.spec import Problem

def reference(a, b, c, key):
    if not a <= b <= c:
        raise ValueError("requires sorted capacities")
    return bisect_left([a, b, c], key)

def cases():
    return [dict(zip(['a', 'b', 'c', 'key'], values)) for values in [
        (2, 5, 5, 2), (2, 5, 5, 3), (2, 5, 5, 5), (2, 5, 5, 6), (1, 4, 9, 8),
        (1, 4, 9, 9), (7, 7, 7, 7), (0, 0, 0, 1), (1, 2, 255, 255), (0, 1, 2, 0),
        (0, 255, 255, 255),
    ]]

def build():
    return Problem(slug="lower_bound", title="Find the first suitable bay", difficulty="medium",
                   summary="binary search, lower bound, duplicates", params=['a', 'b', 'c', 'key'], reference=reference, functional_cases=cases)
```

### Editorial
Only a strict comparison lets the search discard a possible match. The middle test leaves two adjacent answers. Each inner comparison separates those answers. Sortedness makes the four contract cases exhaustive even when two capacities coincide.

```rattle
#[total]
pub fn solve(a: u8, b: u8, c: u8, key: u8) -> u8
    requires { (a ≤ b) × (b ≤ c) }
    ensures {
        ((result ≡ 0) × (key ≤ a))
            ⊎ ((result ≡ 1) × (a < key) × (key ≤ b))
            ⊎ ((result ≡ 2) × (b < key) × (key ≤ c))
            ⊎ ((result ≡ 3) × (c < key))
    }
{
    if b < key {
        if c < key { 3 } else { 2 }
    } else {
        if a < key { 1 } else { 0 }
    }
}
```

## Sort once and search many times
id: sort_search
minutes: 8
summary: Choose between a linear count and an ordered lookup.
concepts: sort_unstable, binary_search, partition_point, complexity

`let mut ordered = data.to_vec();` gives you an owned copy so sorting cannot reorder a borrowed caller’s data. `ordered.sort_unstable();` puts the values in ascending order. Use `sort` when records with equal keys need to retain their original order.

For `[9, 3, 3, 7]` the sorted values are `[3, 3, 7, 9]`. `ordered.binary_search(&3)` can find either matching index. A missing key gives `Err` with an insertion position. If equal values matter, use two partition points.

```rattle
#[unconfined]
fn main() {
    let data = [9u8, 3, 3, 7];
    let key = 3u8;
    let mut ordered = data.to_vec();
    ordered.sort_unstable();
    let left = ordered.partition_point(|&v| v < key);
    let right = ordered.partition_point(|&v| v <= key);
    println!("{:?} {} {}", ordered, left, right);
}
```

**Expected output**

```text
[3, 3, 7, 9] 0 2
```

**Step by step**

1. Copy the array into a vector. Sort the copy to bring the two threes together.
2. Find the first position where `v < 3` is false. That position is 0.
3. Find the first position where `v <= 3` is false. It is 2, so the half-open range `0..2` contains both matches.

For 3, the left and right boundaries are 0 and 2. The predicate must hold on a prefix and then stay false. A sorted input guarantees that shape here. `right - left` counts the matches. The checker asks for a proof that `left <= right`, so test that first or use `saturating_sub`.

For one rank query, a linear count avoids the copy. For repeated queries on one batch, the usual comparison sort costs on the order of n log n up front and each binary search takes logarithmic time. In the exercise there are many keys, so sorting pays off.

**Predict** · Search for 5. What are the two boundaries and how many elements lie between them?

<details><summary>Show the reasoning</summary>

Both boundaries are 2. The two 3s precede 5 and the next value is 7. The range `2..2` contains zero elements.

</details>

**Quick check** · For sorted values `[1, 4, 4, 4, 8]`, what index does `partition_point` return with the predicate `v <= 4` on each value?

<details><summary>Check your answer</summary>

Four items satisfy the predicate. Index 4 holds 8, the first item outside that prefix.

</details>

## Rank many samples among unsorted readings
id: sorted_rank
difficulty: medium
minutes: 12
summary: Sort once, then answer each question with a binary search.
concepts: sort_unstable, partition_point, lower bound, Vec

For each key, return the number of readings strictly smaller than it, at most 255. Sort a copy once, then search once for each key. For the readings `[9, 3, 3, 7]` and the keys `[3, 7, 10]` return `[0, 2, 4]`.

The starter counts from the beginning for every key, and it counts the wrong readings. A linear count would pass the tests too. Use the sorted copy, since that is what makes 10,000 keys affordable.

### Hints
- `partition_point` needs a sorted list. On the original order its answer means nothing.
- The number of smaller readings is the position of the first one that isn’t smaller.
- A position is a `usize`. Limit it to 255 before you convert it.

### Starter
```rattle
pub fn solve(data: &[u8], keys: &[u8]) -> Vec<u8> {
    let mut out = Vec::new();
    for &key in keys {
        let mut count = 0u8;
        for &x in data {
            if x <= key {
                count = count.saturating_add(1);
            }
        }
        out.push(count);
    }
    out
}
```

### Solution
```rattle
pub fn solve(data: &[u8], keys: &[u8]) -> Vec<u8> {
    let mut values = data.to_vec();
    values.sort_unstable();
    let mut out = Vec::new();
    for &key in keys {
        let place = values.partition_point(|&x| x < key);
        out.push(place.min(255) as u8);
    }
    out
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(data, keys):
    return [min(255, sum(x < key for x in data)) for key in keys]

def cases():
    return [dict(zip(['data', 'keys'], values)) for values in [
        ([9, 3, 3, 7], [3, 7, 10]),
        ([6, 1, 5, 2], [4, 0, 255]),
        ([], [2, 9]),
        ([1, 2, 3], []),
        ([0, 255], [0, 255]),
        ([5, 5, 5], [5, 6, 5]),
        ([0] * 256, [1, 0]),
    ]]

def build():
    return Problem(slug="sorted_rank", title='Rank many samples among unsorted readings', difficulty="medium",
                   summary='Sort once, then answer each question with a binary search.',
                   params=['data', 'keys'], reference=reference, functional_cases=cases)
```

### Editorial
After sorting, the smaller readings are a first part of the list, so their number is a position. The strict test `x < key` leaves readings equal to the key out.

With `n` readings and `k` keys, counting takes `n · k` steps. Sorting takes about `n · log n`, and each search only `log n`. For one key, counting is cheaper. A list of 256 readings can have a lower bound of 256, which doesn’t fit in a byte, so cap it before the cast.

```rattle
pub fn solve(data: &[u8], keys: &[u8]) -> Vec<u8> {
    let mut values = data.to_vec();
    values.sort_unstable();
    let mut out = Vec::new();
    for &key in keys {
        let place = values.partition_point(|&x| x < key);
        out.push(place.min(255) as u8);
    }
    out
}
```

## Index data by key
id: map_set
minutes: 10
summary: Remember keys in a set and find values by key in a map.
concepts: HashMap, HashSet, BTreeMap, BTreeSet, get, insert

Have you seen this ID before? In which bay is this truck? With a list you would search from the start each time. A **set** remembers which keys it has seen. A **map** stores a value for each key and finds it again without a search through all of them.

```rattle
#[unconfined]
fn main() {
    let mut seen = std::collections::HashSet::new();
    let fresh = seen.insert(4u8);
    let repeated = !seen.insert(4u8);
    println!("{} {}", fresh, repeated);

    let mut bays = std::collections::BTreeMap::new();
    bays.insert(9u8, 1u8);
    bays.insert(4u8, 3u8);
    println!("{:?} {:?}", bays.get(&9), bays.get(&7));
    for (id, bay) in &bays {
        println!("{} {}", id, bay);
    }
}
```

**Expected output**

```text
true true
Some(1) None
4 3
9 1
```

**Step by step**

1. `insert` on a set returns `true` if the key is new. The second 4 is not, so its answer is `false`, and the `!` turns it into “repeated”.
2. The map links truck 9 to bay 1 and truck 4 to bay 3. `get` returns an `Option` with a reference to the value, and `None` for a key that isn’t there.
3. The loop visits the entries of a `BTreeMap` in the order of their keys. So 4 comes first, although 9 was inserted first. A `HashMap` promises no order.

| Need | Container | Cost model |
|---|---|---|
| Unordered membership | `HashSet` | Expected constant time per lookup |
| Counts or records by key | `HashMap` | Expected constant time per lookup |
| Traverse keys in order | `BTreeSet` or `BTreeMap` | Logarithmic tree lookup |
| A tiny dense byte domain | A 256-entry array | Direct indexing with a bounds proof |

Hash table iteration order is unsuitable as a tie breaker. Handle first occurrence during the scan or define a comparison. For untrusted keys, review the [standard library’s hashing guidance](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/library/std/README.md) before choosing a hasher.

**Reference card · Maps and sets**

| Question | Answer |
|---|---|
| What is it for? | Find a value by its key, or remember which keys you have seen |
| How do you write it? | `HashMap::new()`, `m.insert(k, v)`, `m.get(&k)`, `*m.entry(k).or_insert(0) += 1`. `BTreeMap` has the same methods and keeps the keys sorted |
| What must you prove? | The arithmetic on the values, as always. The `+= 1` above can overflow |
| What does a contract see? | The list of its entries. For a hash map the order of that list means nothing |
| What differs from Rust? | The default hasher has a fixed seed. For keys that an attacker can choose, use `RandomState` |
| What goes wrong first? | Code that depends on the order in which a `HashMap` gives its entries |

**Predict** · Add `bays.insert(9, 2);` before the loop. How many lines does the loop print?

<details><summary>Show the reasoning</summary>

Two. A key has one value, so the new bay replaces the old one, and the last line becomes `9 2`.

</details>

## Find the first repeated ID
id: first_duplicate
difficulty: medium
minutes: 10
summary: Detect a repeated key in encounter order.
concepts: HashSet, insert, early exit

Return the first ID whose second occurrence you reach, or `fallback` when all are distinct. For `[8, 3, 3, 8]` return 3. Zero is a real ID.

### Hints
- A set contains all IDs in the processed prefix.
- An insertion returning false means this ID was present before the call.

### Starter
```rattle
pub fn solve(data: &[u8], fallback: u8) -> u8 {
    let mut seen = std::collections::HashSet::new();
    for &x in data { seen.insert(x); }
    fallback
}
```

### Solution
```rattle
pub fn solve(data: &[u8], fallback: u8) -> u8 {
    let mut seen = std::collections::HashSet::new();
    for &x in data {
        if !seen.insert(x) { return x; }
    }
    fallback
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(data, fallback):
    seen = set()
    for x in data:
        if x in seen:
            return x
        seen.add(x)
    return fallback

def cases():
    return [dict(zip(['data', 'fallback'], values)) for values in [
        ([8, 3, 3, 8], 7),
        ([0, 0], 8),
        ([2, 4, 2, 4], 0),
        ([1, 2, 3], 9),
        ([], 255),
        ([255, 1, 255], 5),
    ]]

def build():
    return Problem(slug="first_duplicate", title="Find the first repeated ID", difficulty="medium",
                   summary="Detect a repeated key in encounter order.", params=['data', 'fallback'],
                   reference=reference, functional_cases=cases)
```

### Editorial
Stop on the first failed insertion. Sorting would erase encounter order. Expected time is linear and storage grows with distinct keys, bounded by 256 for byte IDs.

```rattle
pub fn solve(data: &[u8], fallback: u8) -> u8 {
    let mut seen = std::collections::HashSet::new();
    for &x in data {
        if !seen.insert(x) { return x; }
    }
    fallback
}
```

## Update one counter per key
id: map_entries
minutes: 6
summary: Use a map entry to update a running total without a second lookup.
concepts: HashMap, entry, or_insert

A total for each ID needs two steps: look up the old total, then store the new one. With `get` and `insert` that is two searches, and the first use of an ID is a special case. `entry(id)` finds the place for a key, and `or_insert(0)` puts a zero there only if the key is new. You get a mutable reference to the stored total either way.

```rattle
#[unconfined]
fn main() {
    let mut totals = std::collections::HashMap::new();
    for id in [7u8, 2, 7] {
        let value = totals.entry(id).or_insert(0u8);
        *value = (*value).saturating_add(2);
    }
    println!("{:?} {:?}", totals.get(&7), totals.get(&2));
}
```

**Expected output**

```text
Some(4) Some(2)
```

**Step by step**

1. The first visit to 7 creates a zero counter and raises it to 2.
2. Key 2 gets its own counter. Updating it leaves key 7 alone.
3. The next visit to 7 finds the existing 2 and raises it to 4.

**Predict** · What does `totals.get(&9)` return?

<details><summary>Show the reasoning</summary>

There was no entry for 9. A read returns `None` without inserting a counter.

</details>

## Count the busiest scanner
id: histogram
difficulty: medium
minutes: 12
summary: Update a frequency table and reduce the counts.
concepts: HashMap, entry, values, histogram

Each reading is a scanner ID. Return the largest frequency of any ID, capped at 255. For `[7, 2, 7, 7, 2]` return 3. An empty input gives 0. Ties need no special order.

### Hints
- Use the entry API to get a mutable count initialized to zero.
- Increment the referenced byte with saturation. The values iterator yields references.

### Starter
```rattle
pub fn solve(data: &[u8]) -> u8 {
    let mut counts = std::collections::HashMap::new();
    for &x in data { counts.insert(x, 1u8); }
    counts.values().copied().max().unwrap_or(0)
}
```

### Solution
```rattle
pub fn solve(data: &[u8]) -> u8 {
    let mut counts = std::collections::HashMap::new();
    for &x in data {
        let count = counts.entry(x).or_insert(0u8);
        *count = (*count).saturating_add(1);
    }
    counts.values().copied().max().unwrap_or(0)
}
```

### Files
```python file=problem.py
from collections import Counter
from gymkit.spec import Problem

def reference(data):
    return min(255, max(Counter(data).values(), default=0))

def cases():
    return [dict(zip(['data'], values)) for values in [
        ([7, 2, 7, 7, 2],),
        ([],),
        ([0, 1, 2],),
        ([255, 0, 255, 0],),
        ([2, 2, 3, 2, 1, 2],),
        ([1] * 256,),
    ]]

def build():
    return Problem(slug="histogram", title="Count the busiest scanner", difficulty="medium",
                   summary="Update a frequency table and reduce the counts.", params=['data'],
                   reference=reference, functional_cases=cases)
```

### Editorial
Overwriting with one records presence only. Updating the entry maintains the frequency of each ID after every prefix. Taking the maximum is independent of map order.

```rattle
pub fn solve(data: &[u8]) -> u8 {
    let mut counts = std::collections::HashMap::new();
    for &x in data {
        let count = counts.entry(x).or_insert(0u8);
        *count = (*count).saturating_add(1);
    }
    counts.values().copied().max().unwrap_or(0)
}
```

## Choose what comes out next
id: worklists
minutes: 9
summary: Distinguish recency, arrival order and priority.
concepts: Vec, VecDeque, BinaryHeap, stack, FIFO

Insert 4, then 9, then 2. Which item should leave first? All three containers below support growing a worklist. Their removal rules solve different problems.

| Use | Add | Remove | First out |
|---|---|---|---|
| Undo the latest action with `Vec` | `push` | `pop` | 2 |
| Serve in arrival order with `VecDeque` | `push_back` | `pop_front` | 4 |
| Serve the highest priority with `BinaryHeap` | `push` | `pop` | 9 |

```rattle
#[unconfined]
fn main() {
    let mut stack = Vec::new();
    let mut queue = std::collections::VecDeque::new();
    let mut heap = std::collections::BinaryHeap::new();
    for item in [4u8, 9, 2] {
        stack.push(item);
        queue.push_back(item);
        heap.push(item);
    }
    let last = stack.pop();
    let oldest = queue.pop_front();
    let biggest = heap.pop();
    println!("{:?} {:?} {:?}", last, oldest, biggest);
}
```

**Expected output**

```text
Some(2) Some(4) Some(9)
```

**Step by step**

1. Insert the same sequence into three independent containers. All three hold the same items.
2. Pop the stack to remove the last arrival, 2. Remove from the front of the queue to get the earliest arrival, 4.
3. Pop the maximum heap to get 9. Each result is wrapped in `Some` because a removal succeeded.

All these removals return `Option` because an empty container has no next item. Use `last`, `front` or `peek` for a shared look without removal. Stack and queue operations at these ends are amortized constant time. Heap removal typically takes logarithmic time. Heap storage is only partially ordered. Iterating the storage does not produce a sorted stream.

**Recognize nesting.** For a nested event stream, every close must match the most recent unmatched open. Push each opening kind onto a stack. A close on an empty stack or a close of the wrong kind rejects the stream. After the final event, the stack must be empty. Counting opens and closes cannot detect crossed pairs.

**Predict** · Insert a final 6 into all three containers. Which policy changes its first choice?

<details><summary>Show the reasoning</summary>

Only the stack changes, from 2 to 6. The queue still takes the earliest item, 4, and the heap still takes the largest, 9.

</details>

## Validate nested loading events
id: stack_check
difficulty: medium
minutes: 13
summary: Match each closing event to the latest unmatched opening.
concepts: Vec, stack, match guards

Event 1 opens a bay and 3 closes it. Event 2 opens a container and 4 closes it. Return 1 for a well-nested stream and 0 for mismatches, leftover openings or unknown events. `[1, 2, 4, 3]` is valid. `[1, 2, 3, 4]` is crossed. Empty input is valid.

### Hints
- Push 1 and 2. Closing event 3 must pop Some(1).
- After all events have been read, inspect whether the stack is empty.

### Starter
```rattle
pub fn solve(data: &[u8]) -> u8 {
    let mut stack = Vec::new();
    for &event in data {
        if event == 1 || event == 2 { stack.push(event); }
    }
    if stack.is_empty() { 1 } else { 0 }
}
```

### Solution
```rattle
pub fn solve(data: &[u8]) -> u8 {
    let mut stack = Vec::new();
    for &event in data {
        match event {
            1 | 2 => stack.push(event),
            3 if stack.pop() == Some(1) => {},
            4 if stack.pop() == Some(2) => {},
            _ => return 0,
        }
    }
    if stack.is_empty() { 1 } else { 0 }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(data):
    stack = []
    for v in data:
        if v in (1,2):
            stack.append(v)
        elif v not in (3,4) or not stack or stack.pop() != v-2:
            return 0
    return int(not stack)

def cases():
    return [dict(zip(['data'], values)) for values in [
        ([1, 2, 4, 3],),
        ([1, 2, 3, 4],),
        ([],),
        ([3],),
        ([2, 4, 1, 3],),
        ([1, 1, 3],),
        ([1, 4],),
        ([0],),
        ([2, 2, 4, 4],),
    ]]

def build():
    return Problem(slug="stack_check", title="Validate nested loading events", difficulty="medium",
                   summary="Match each closing event to the latest unmatched opening.", params=['data'],
                   reference=reference, functional_cases=cases)
```

### Editorial
The stack represents outstanding obligations in nesting order. Only the close arm with the matching event code evaluates its guard. Each item enters and leaves at most once, with space proportional to the deepest nesting.

```rattle
pub fn solve(data: &[u8]) -> u8 {
    let mut stack = Vec::new();
    for &event in data {
        match event {
            1 | 2 => stack.push(event),
            3 if stack.pop() == Some(1) => {},
            4 if stack.pop() == Some(2) => {},
            _ => return 0,
        }
    }
    if stack.is_empty() { 1 } else { 0 }
}
```

## Maintain arrival order with VecDeque
id: arrival_order
minutes: 6
summary: Append arrivals at the back and serve from the front of a queue.
concepts: VecDeque, FIFO, Option

Trucks are served in the order they arrive. A `VecDeque` adds at the back and removes at the front. `pop_front` returns an `Option`, because the queue may be empty.

```rattle
#[unconfined]
fn main() {
    let mut line = std::collections::VecDeque::new();
    line.push_back(8u8);
    line.push_back(3u8);
    let served = line.pop_front();
    line.push_back(6u8);
    println!("{:?} {:?}", served, line.pop_front());
}
```

**Expected output**

```text
Some(8) Some(3)
```

**Step by step**

1. The line starts with 8 followed by 3.
2. Removing the front serves 8. Adding 6 leaves the order 3, 6.
3. The next removal yields 3, leaving 6 in the queue.

**Predict** · What would two more removals return?

<details><summary>Show the reasoning</summary>

The first returns `Some(6)`. The next returns `None` because no arrivals remain.

</details>

## Serve a waiting line
id: dispatch_queue
difficulty: medium
minutes: 10
summary: Apply arrivals and departures in a single scan.
concepts: VecDeque, FIFO, Option

Nonzero bytes are incoming truck IDs. Zero serves the oldest waiting truck if one exists. After the events, return the next waiting ID or `fallback`. For `[4, 9, 0, 2]` return 9.

### Hints
- Enqueue at the back and serve from the front.
- An empty pop is harmless. Choose the fallback only when reporting the next truck.

### Starter
```rattle
pub fn solve(data: &[u8], fallback: u8) -> u8 {
    let mut queue = std::collections::VecDeque::new();
    for &event in data { queue.push_back(event); }
    queue.pop_front().unwrap_or(fallback)
}
```

### Solution
```rattle
pub fn solve(data: &[u8], fallback: u8) -> u8 {
    let mut queue = std::collections::VecDeque::new();
    for &event in data {
        if event == 0 {
            queue.pop_front();
        } else {
            queue.push_back(event);
        }
    }
    queue.pop_front().unwrap_or(fallback)
}
```

### Files
```python file=problem.py
from collections import deque
from gymkit.spec import Problem

def reference(data, fallback):
    queue = deque()
    for x in data:
        if x:
            queue.append(x)
        elif queue:
            queue.popleft()
    return queue[0] if queue else fallback

def cases():
    return [dict(zip(['data', 'fallback'], values)) for values in [
        ([4, 9, 0, 2], 5),
        ([0, 0, 8], 4),
        ([7, 0], 1),
        ([2, 2, 0], 9),
        ([], 33),
        ([0, 1, 2, 0, 0, 3], 8),
    ]]

def build():
    return Problem(slug="dispatch_queue", title="Serve a waiting line", difficulty="medium",
                   summary="Apply arrivals and departures in a single scan.", params=['data', 'fallback'],
                   reference=reference, functional_cases=cases)
```

### Editorial
Each zero consumes at most one existing truck. It cannot remove a future arrival. The deque avoids shifting all remaining elements on each departure.

```rattle
pub fn solve(data: &[u8], fallback: u8) -> u8 {
    let mut queue = std::collections::VecDeque::new();
    for &event in data {
        if event == 0 {
            queue.pop_front();
        } else {
            queue.push_back(event);
        }
    }
    queue.pop_front().unwrap_or(fallback)
}
```

## Remove the highest priority first
id: heap_rank
minutes: 6
summary: Use a max-heap to select the next largest item after each removal.
concepts: BinaryHeap, rank, duplicates

The most urgent job goes first, and new jobs keep arriving. A `BinaryHeap` always removes its largest item. It keeps duplicates, so two jobs with the same priority are both served.

```rattle
#[unconfined]
fn main() {
    let mut jobs = std::collections::BinaryHeap::new();
    for priority in [3u8, 8, 3] {
        jobs.push(priority);
    }
    let first = jobs.pop();
    jobs.push(5u8);
    println!("{:?} {:?}", first, jobs.pop());
}
```

**Expected output**

```text
Some(8) Some(5)
```

**Step by step**

1. The initial maximum is 8, even though 3 arrived last.
2. Popping 8 leaves two separate jobs with priority 3.
3. Adding 5 makes it the largest remaining priority.

**Predict** · Which priorities remain after both printed removals?

<details><summary>Show the reasoning</summary>

Two jobs with priority 3 remain. The next two pops both produce `Some(3)`.

</details>

## Find the next priority after k removals
id: priority_queue
difficulty: medium
minutes: 12
summary: Return a descending rank while preserving duplicate priorities.
concepts: BinaryHeap, priority queue, order statistics

Queue all priorities, remove the largest `rank` times and return the next largest. Return 0 when exhausted. For `[4, 9, 9, 2]`, ranks 0, 1, 2 and 4 yield 9, 9, 4 and 0. Use a max heap.

### Hints
- Every priority enters the heap, even if the same value already occurs.
- Repeat pop for `0..rank` before the final pop that supplies the answer.

### Starter
```rattle
pub fn solve(data: &[u8], rank: u8) -> u8 {
    let mut heap = std::collections::BinaryHeap::new();
    for &v in data { heap.push(v); }
    heap.pop().unwrap_or(0)
}
```

### Solution
```rattle
pub fn solve(data: &[u8], rank: u8) -> u8 {
    let mut heap = std::collections::BinaryHeap::new();
    for &x in data { heap.push(x); }
    for _ in 0..rank { heap.pop(); }
    heap.pop().unwrap_or(0)
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(data, rank):
    return sorted(data, reverse=True)[rank] if rank < len(data) else 0

def cases():
    return [dict(zip(['data', 'rank'], values)) for values in [
        ([4, 9, 9, 2], 0),
        ([4, 9, 9, 2], 1),
        ([4, 9, 9, 2], 2),
        ([4, 9, 9, 2], 4),
        ([], 0),
        ([255, 0, 1], 1),
        ([3], 255),
    ]]

def build():
    return Problem(slug="priority_queue", title="Find the next priority after k removals", difficulty="medium",
                   summary="Return a descending rank while preserving duplicate priorities.", params=['data', 'rank'],
                   reference=reference, functional_cases=cases)
```

### Editorial
After k successful pops the heap contains exactly the unserved priorities. A set would lose duplicates. For a very long stream and small k, a bounded min heap of the largest k + 1 elements can save space.

```rattle
pub fn solve(data: &[u8], rank: u8) -> u8 {
    let mut heap = std::collections::BinaryHeap::new();
    for &x in data { heap.push(x); }
    for _ in 0..rank { heap.pop(); }
    heap.pop().unwrap_or(0)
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

**Chapter check** · Insert 6, 2, 8 and 3 in that order. Match each container to its first two removals.

- `Vec` with `push` and `pop`
- `VecDeque` with `push_back` and `pop_front`
- `BinaryHeap` with `push` and `pop`

<details><summary>Check your answer</summary>

| Container and operations | First two values |
|---|---|
| `Vec` with `push` and `pop` | 3 then 8 |
| `VecDeque` with `push_back` and `pop_front` | 6 then 2 |
| `BinaryHeap` with `push` and `pop` | 8 then 6 |

The stack takes the newest two. The queue takes the oldest two. The max-heap takes the largest remaining value each time.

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

# 11 · Loop invariants
Prove what a loop computes for every input, including slices of any length.

## Say what stays true in a loop
id: loop_invariant
minutes: 10
summary: Give the checker the fact that every pass of a loop preserves.
concepts: loop invariant, proofs/Invariants.antt, now, counterexample

The checker does not run your loop. It asks for one fact that holds before every pass and uses only that fact afterward. This fact is the **loop invariant**.

Rattle keeps invariants outside the function, in the file `proofs/Invariants.antt`. On this page a line that starts with `//@` begins another file, so a program and its proof fit in one editor. To type a symbol, enter a backslash and its name, such as `\equiv` for `≡`, `\lambda` for `λ` or `\le` for `≤`, and pick the suggestion.

```rattle
#[total]
fn tag_rows(rows: u8) -> u8
    ensures { result ≡ rows }
{
    let mut tags = 0;
    for row in 0..rows {
        tags += 1;
    }
    tags
}

#[unconfined]
fn main() {
    println!("{} {}", tag_rows(9), tag_rows(0));
}

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.given use tag_rows-given
from std.Path use ◌≡◌

abbrev pub tag_rows {𝓁} : tag_rows-given {𝓁, _}
tag_rows = record {
  loop-row = λ now. now.tags ≡ now.row;
}
```

**Expected output**

```text
9 0
```

**Step by step**

1. Before the first pass, `tags` and `row` are both 0, so the invariant holds.
2. A pass adds 1 to `tags` and `row` moves on by 1. If they were equal before the pass, they are equal after it.
3. The loop stops with `row` equal to `rows`. The invariant then gives `tags ≡ rows`, which is the `ensures` clause.

| In `Invariants.antt` | Meaning |
|---|---|
| `mod invariants ... where` and the `𝓁` arguments | Fixed setup. Copy it unchanged. |
| `from Rattle.dock.crate.given use tag_rows-given` | The form that the compiler wants filled in for `tag_rows`. This crate is named `dock`. |
| `loop-row` | The loop whose variable is `row` |
| `from std.Path use ◌≡◌` | You import every sign that the invariant uses, and `◌` marks where its operands go. `≡` comes from `std.Path`, and `+`, `*`, `≤` and `<` come from `Prim.Native.Nat`. |
| `λ now. ...` | A function of the variables at the start of a pass. Read `now.tags` as the current value of `tags`. |

A `for` over a range also tells the checker that `row ≤ rows`. You don't have to repeat it. The equality explains the addition too: `tags` equals `row`, which is below `rows`, so `tags + 1` fits a byte.

**Read a failed proof.** Change `≡` to `≤` in the invariant, and replace the last import with `from Prim.Native.Nat use ◌≤◌`. The claim is still true, but it says too little. The checker reports the goal `returns` and shows values that your invariant allows, such as `rows = 1`, `tags = 0` and `row = 1`. The real loop never reaches that state. Strengthen the invariant until it rules the state out.

**Predict** · The invariant says `now.tags ≤ now.row`. Which part of the proof fails: the start, a pass or the end?

<details><summary>Show the reasoning</summary>

The end. `0 ≤ 0` holds at the start, and adding 1 to both sides preserves it. After the loop you know only `tags ≤ rows`, which does not give `tags ≡ rows`.

</details>

## Prove a count of stacked rows
id: stacked_rows
difficulty: easy
minutes: 8
summary: Write the invariant for a loop that multiplies by adding.
concepts: loop invariant, multiplication

A pallet has `rows` rows of `width` crates. The loop adds one row at a time and already returns the right count. Its proof fails because the invariant is too weak.

Replace the invariant in `proofs/Invariants.antt`. For 3 rows of 4 crates the count goes 0, 4, 8, 12. Leave the contract unchanged. The imports already cover `*`, `+`, `≤` and `≡`.

### Hints
- How many crates are counted after `now.row` complete rows?
- State an equality between `now.count` and a product. The same equality shows that the next addition fits a byte.

### Starter
```rattle
#[total]
pub fn solve(rows: u8, width: u8) -> u8
    requires { rows * width ≤ 255 }
    ensures { result ≡ rows * width }
{
    let mut count = 0;
    for row in 0..rows {
        count += width;
    }
    count
}

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.given use solve-given
from Prim.Native.Nat use ◌*◌, ◌+◌, ◌≤◌
from std.Path use ◌≡◌

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-row = λ now. now.count ≤ 255;
}
```

### Solution
```rattle
#[total]
pub fn solve(rows: u8, width: u8) -> u8
    requires { rows * width ≤ 255 }
    ensures { result ≡ rows * width }
{
    let mut count = 0;
    for row in 0..rows {
        count += width;
    }
    count
}

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.given use solve-given
from Prim.Native.Nat use ◌*◌, ◌+◌, ◌≤◌
from std.Path use ◌≡◌

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-row = λ now. now.count ≡ now.row * now.width;
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(rows, width):
    if rows * width > 255:
        raise ValueError("requires rows * width ≤ 255")
    return rows * width

def cases():
    return [dict(zip(['rows', 'width'], values)) for values in [
        (3, 4),
        (0, 200),
        (200, 0),
        (1, 255),
        (255, 1),
        (15, 17),
        (9, 7),
    ]]

def build():
    return Problem(slug="stacked_rows", title="Prove a count of stacked rows", difficulty="easy",
                   summary="Write the invariant for a loop that multiplies by adding.", params=['rows', 'width'],
                   reference=reference, functional_cases=cases)
```

### Editorial
`now.count ≡ now.row * now.width` holds at row 0. Each pass adds one more `width`. At the end `row` equals `rows`, so the count is the full product.

The bound comes from the contract. During a pass `row` is below `rows`, so the new count is at most `rows * width`, which is at most 255.

```rattle
#[total]
pub fn solve(rows: u8, width: u8) -> u8
    requires { rows * width ≤ 255 }
    ensures { result ≡ rows * width }
{
    let mut count = 0;
    for row in 0..rows {
        count += width;
    }
    count
}

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.given use solve-given
from Prim.Native.Nat use ◌*◌, ◌+◌, ◌≤◌
from std.Path use ◌≡◌

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-row = λ now. now.count ≡ now.row * now.width;
}
```

## Define the answer before the loop
id: spec_function
minutes: 12
summary: Write a mathematical definition of the result and prove that the loop matches it.
concepts: specs/Lib.antt, lists, recursion, x-iterator

How do you state that a loop counts the readings above a limit? No single formula covers a slice of any length. Define the answer yourself in `specs/Lib.antt`, then use it in the contract as `specs.above`.

AnTT sees a byte as a natural number `ℕ` and a slice as a `List ℕ`. A list is either empty, `[]`, or a first item and the rest, `x ∷ rest`. The definition of `above` starts with its type: `ℕ → List ℕ → ℕ` reads “takes a number, then a list of numbers, and gives a number”. Here `→` separates the arguments from the result. Then comes one line for each case, and `_` stands for an argument that the line doesn’t need. `abbrev pub` starts a definition that contracts may use.

```rattle
#[total]
fn count_above(readings: &[u8], limit: u8) -> u8
    requires { length readings.now ≤ 255 }
    ensures { result ≡ specs.above limit readings.now }
{
    let mut count = 0;
    for &x in readings {
        if x > limit {
            count += 1;
        }
    }
    count
}

#[unconfined]
fn main() {
    println!("{}", count_above(&[3, 9, 12, 1], 5));
}

//@ specs/Lib.antt
from Prim.Native.Nat use ℕ, ◌+◌
from native.Bool use ltb
from std.Bool use cond
from std.List use List, [], ◌∷◌

abbrev pub above : ℕ → List ℕ → ℕ
above _ [] = 0
above limit (x ∷ rest) = cond (ltb limit x) 1 0 + above limit rest

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.given use count_above-given
from Rattle.dock.specs use above
from Prim.Native.Nat use ◌+◌, ◌≤◌
from native.List use length
from std.Path use ◌≡◌

abbrev pub count_above {𝓁} : count_above-given {𝓁, _}
count_above = record {
  loop-x = λ now.
      (now.count + above now.limit now.x-iterator ≡ above now.limit now.readings.now)
      × now.count + length now.x-iterator ≤ length now.readings.now;
}
```

**Expected output**

```text
2
```

**Step by step**

1. `cond (ltb limit x) 1 0` is 1 when `limit < x` and 0 otherwise. `cond test a b` picks `a` if the test is true and `b` if not, like Rust’s `if`. `ltb`, `leb` and `eqb` are the tests for `<`, `≤` and “equal”, with `true` or `false` as their answer. For `[3, 9, 12, 1]` and limit 5, `above` adds 0, 1, 1 and 0.
2. `now.x-iterator` is the list of readings that the loop has not visited. The first line of the invariant says that the count so far plus the answer for the rest is the full answer.
3. At the end nothing is left. `above limit []` is 0, so `count` is the full answer.

| Pass | `count` | Left to visit | `count + above 5 left` |
|---|---|---|---|
| Start | 0 | 3, 9, 12, 1 | 0 + 2 |
| After 3 | 0 | 9, 12, 1 | 0 + 2 |
| After 9 | 1 | 12, 1 | 1 + 1 |
| After 12 | 2 | 1 | 2 + 0 |
| End | 2 | none | 2 + 0 |

The second line of the invariant, joined by `×`, is about overflow. The count can grow by at most one for each unvisited reading, and `requires` allows at most 255 readings. Without it the checker leaves the goal `overflow_add-count` open.

A `&[u8]` parameter is a reference, so its list is `readings.now`. Function application needs no commas: `above now.limit now.x-iterator` passes two arguments.

Every other name has to be imported, as the lines that begin with `from` do. You can take it from the module where it is defined or from `RattleGenerated.Prelude`, which collects the common ones. `×`, `→` and `λ` are part of the language and need no import.

**Predict** · Why does the invariant mention the readings that are left instead of the ones already counted?

<details><summary>Show the reasoning</summary>

`above` takes a list apart from the front. Visiting `x` turns `x ∷ rest` into `rest`, so one step of the definition matches one pass. A claim about the visited prefix would need an extra fact about adding an item at the end of a list.

</details>

## Prove the peak reading
id: peak_proof
difficulty: medium
minutes: 12
summary: Match a running maximum with a recursive definition.
concepts: specification, loop invariant, maximum

Return the largest reading, or 0 for an empty slice. `specs.peak` defines the answer. Write the loop body, then an invariant that connects `now.high`, the readings that are left and the full slice.

For `[3, 9, 4]`, `high` goes 0, 3, 9, 9. Keep the contract and `specs/Lib.antt` unchanged.

### Hints
- In the lesson the count so far and the answer for the rest were combined with `+`. Which operation combines two peaks?
- In AnTT write the larger of `a` and `b` as `max a b`. Put parentheses around `peak now.x-iterator` when it is an argument.

### Starter
```rattle
#[total]
pub fn solve(readings: &[u8]) -> u8
    ensures { result ≡ specs.peak readings.now }
{
    let mut high = 0;
    for &x in readings {
        high = x;
    }
    high
}

//@ specs/Lib.antt
from Prim.Native.Nat use max, ℕ
from std.List use List, [], ◌∷◌

abbrev pub peak : List ℕ → ℕ
peak [] = 0
peak (x ∷ rest) = max x (peak rest)

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use peak
from Prim.Native.Nat use max, ◌≤◌
from std.Path use ◌≡◌

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-x = λ now. now.high ≤ 255;
}
```

### Solution
```rattle
#[total]
pub fn solve(readings: &[u8]) -> u8
    ensures { result ≡ specs.peak readings.now }
{
    let mut high = 0;
    for &x in readings {
        if x > high {
            high = x;
        }
    }
    high
}

//@ specs/Lib.antt
from Prim.Native.Nat use max, ℕ
from std.List use List, [], ◌∷◌

abbrev pub peak : List ℕ → ℕ
peak [] = 0
peak (x ∷ rest) = max x (peak rest)

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use peak
from Prim.Native.Nat use max, ◌≤◌
from std.Path use ◌≡◌

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-x = λ now. max now.high (peak now.x-iterator) ≡ peak now.readings.now;
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(readings):
    return max(readings, default=0)

def cases():
    return [dict(zip(['readings'], values)) for values in [
        ([3, 9, 4],),
        ([],),
        ([0],),
        ([255],),
        ([7, 7],),
        ([1, 2, 3],),
        ([200, 100, 0, 199],),
    ]]

def build():
    return Problem(slug="peak_proof", title="Prove the peak reading", difficulty="medium",
                   summary="Match a running maximum with a recursive definition.", params=['readings'],
                   reference=reference, functional_cases=cases)
```

### Editorial
The larger of the running peak and the peak of the rest never changes. Moving `x` from the rest into `high` only regroups the maximum. When nothing is left, `max high 0` is `high`.

The contract has no `requires`. Nothing is added, so there is no overflow to rule out.

```rattle
#[total]
pub fn solve(readings: &[u8]) -> u8
    ensures { result ≡ specs.peak readings.now }
{
    let mut high = 0;
    for &x in readings {
        if x > high {
            high = x;
        }
    }
    high
}

//@ specs/Lib.antt
from Prim.Native.Nat use max, ℕ
from std.List use List, [], ◌∷◌

abbrev pub peak : List ℕ → ℕ
peak [] = 0
peak (x ∷ rest) = max x (peak rest)

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use peak
from Prim.Native.Nat use max, ◌≤◌
from std.Path use ◌≡◌

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-x = λ now. max now.high (peak now.x-iterator) ≡ peak now.readings.now;
}
```

## Return early from a proved loop
id: early_return_proof
minutes: 8
summary: Prove both exits of a search: the early return and the end of the loop.
concepts: early return, Bool, loop invariant

A scan can stop at the first bad reading. The function then has two exits, and the checker asks for the `ensures` clause at each of them.

```rattle
#[total]
fn all_within(readings: &[u8], limit: u8) -> bool
    ensures { result ≡ specs.within limit readings.now }
{
    for &x in readings {
        if x > limit {
            return false;
        }
    }
    true
}

#[unconfined]
fn main() {
    println!("{} {}", all_within(&[3, 9, 4], 9), all_within(&[3, 9, 4], 8));
}

//@ specs/Lib.antt
from Prim.Native.Nat use ℕ
from native.Bool use leb
from std.Bool use Bool, cond, false, true
from std.List use List, [], ◌∷◌

abbrev pub within : ℕ → List ℕ → Bool
within _ [] = true
within limit (x ∷ rest) = cond (leb x limit) (within limit rest) false

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.given use all_within-given
from Rattle.dock.specs use within
from std.Path use ◌≡◌

abbrev pub all_within {𝓁} : all_within-given {𝓁, _}
all_within = record {
  loop-x = λ now. within now.limit now.x-iterator ≡ within now.limit now.readings.now;
}
```

**Expected output**

```text
true false
```

**Step by step**

1. The loop has no accumulator. The invariant says that the answer for the unvisited readings is still the answer for the whole slice.
2. At `return false`, the next unvisited reading is above the limit. The second case of `within` gives `false`, and the invariant carries that to the whole slice.
3. At the end the unvisited list is empty. The first case gives `true`.

The invariant holds after a pass only because the early return removed the other case. If you are still in the loop, the last reading was within the limit, so `within` moved on to the rest.

**Predict** · Which exit does `all_within(&[], 0)` take?

<details><summary>Show the reasoning</summary>

The final `true`. The loop has no passes, and `within 0 []` is `true` by the first case.

</details>

## Prove a linear search
id: find_bin
difficulty: medium
minutes: 14
summary: Return the first matching position and prove that it is the first.
concepts: search, early return, loop invariant

Return the position of the first bin that holds `key`. If no bin does, return the number of bins. `specs.find` states this. For `[4, 8, 6, 8]` and key 8, the answer is 1. For key 5 it is 4.

Write the loop body and the invariant. You need one fact for the position and one for overflow.

### Hints
- If the first unvisited bin matches, `find` gives 0 for the rest. What must you add to get the position in the whole slice?
- Join two facts with `×`. Reuse the length bound from the counting lesson.

### Starter
```rattle
#[total]
pub fn solve(bins: &[u8], key: u8) -> u8
    requires { length bins.now ≤ 255 }
    ensures { result ≡ specs.find key bins.now }
{
    let mut place = 0;
    for &x in bins {
        place += 1;
    }
    place
}

//@ specs/Lib.antt
from Prim.Native.Nat use ℕ, ◌+◌
from native.Bool use eqb
from std.Bool use cond
from std.List use List, [], ◌∷◌

abbrev pub find : ℕ → List ℕ → ℕ
find _ [] = 0
find key (x ∷ rest) = cond (eqb x key) 0 (1 + find key rest)

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use find
from Prim.Native.Nat use ◌+◌, ◌≤◌
from native.List use length
from std.Path use ◌≡◌

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-x = λ now. now.place ≤ 255;
}
```

### Solution
```rattle
#[total]
pub fn solve(bins: &[u8], key: u8) -> u8
    requires { length bins.now ≤ 255 }
    ensures { result ≡ specs.find key bins.now }
{
    let mut place = 0;
    for &x in bins {
        if x == key {
            return place;
        }
        place += 1;
    }
    place
}

//@ specs/Lib.antt
from Prim.Native.Nat use ℕ, ◌+◌
from native.Bool use eqb
from std.Bool use cond
from std.List use List, [], ◌∷◌

abbrev pub find : ℕ → List ℕ → ℕ
find _ [] = 0
find key (x ∷ rest) = cond (eqb x key) 0 (1 + find key rest)

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use find
from Prim.Native.Nat use ◌+◌, ◌≤◌
from native.List use length
from std.Path use ◌≡◌

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-x = λ now.
      (now.place + find now.key now.x-iterator ≡ find now.key now.bins.now)
      × now.place + length now.x-iterator ≤ length now.bins.now;
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(bins, key):
    if len(bins) > 255:
        raise ValueError("requires length bins ≤ 255")
    return bins.index(key) if key in bins else len(bins)

def cases():
    return [dict(zip(['bins', 'key'], values)) for values in [
        ([4, 8, 6, 8], 8),
        ([4, 8, 6, 8], 5),
        ([], 0),
        ([7], 7),
        ([0, 0], 0),
        ([1, 2, 3], 3),
        ([9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 9, 2], 2),
    ]]

def build():
    return Problem(slug="find_bin", title="Prove a linear search", difficulty="medium",
                   summary="Return the first matching position and prove that it is the first.", params=['bins', 'key'],
                   reference=reference, functional_cases=cases)
```

### Editorial
`place` plus the answer for the rest is the answer for the whole slice. At a match the rest contributes 0, so `place` is the answer. At the end `find key []` is also 0, and `place` is the number of bins.

The proof covers the word *first*. `specs.find` stops at the first match, so a program that returned a later one would not satisfy the contract.

```rattle
#[total]
pub fn solve(bins: &[u8], key: u8) -> u8
    requires { length bins.now ≤ 255 }
    ensures { result ≡ specs.find key bins.now }
{
    let mut place = 0;
    for &x in bins {
        if x == key {
            return place;
        }
        place += 1;
    }
    place
}

//@ specs/Lib.antt
from Prim.Native.Nat use ℕ, ◌+◌
from native.Bool use eqb
from std.Bool use cond
from std.List use List, [], ◌∷◌

abbrev pub find : ℕ → List ℕ → ℕ
find _ [] = 0
find key (x ∷ rest) = cond (eqb x key) 0 (1 + find key rest)

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use find
from Prim.Native.Nat use ◌+◌, ◌≤◌
from native.List use length
from std.Path use ◌≡◌

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-x = λ now.
      (now.place + find now.key now.x-iterator ≡ find now.key now.bins.now)
      × now.place + length now.x-iterator ≤ length now.bins.now;
}
```

## Move an overflow check into the contract
id: bounded_total
minutes: 8
summary: Use a precondition on the whole slice to prove every addition in the loop.
concepts: precondition, overflow, sum

A sum of bytes can exceed 255 on any pass. You could test each addition. You can also ask the caller to promise that the total fits, and prove that no addition overflows.

```rattle
#[total]
fn load(crates: &[u8]) -> u8
    requires { specs.total crates.now ≤ 255 }
    ensures { result ≡ specs.total crates.now }
{
    let mut sum = 0;
    for &x in crates {
        sum += x;
    }
    sum
}

#[unconfined]
fn main() {
    println!("{} {}", load(&[200, 50, 5]), load(&[]));
}

//@ specs/Lib.antt
from Prim.Native.Nat use ℕ, ◌+◌
from std.List use List, [], ◌∷◌

abbrev pub total : List ℕ → ℕ
total [] = 0
total (x ∷ rest) = x + total rest

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.given use load-given
from Rattle.dock.specs use total
from Prim.Native.Nat use ◌+◌
from std.Path use ◌≡◌

abbrev pub load {𝓁} : load-given {𝓁, _}
load = record {
  loop-x = λ now. now.sum + total now.x-iterator ≡ total now.crates.now;
}
```

**Expected output**

```text
255 0
```

**Step by step**

1. The caller proves `requires`. For `[200, 50, 5]` the checker computes 255 and accepts the call.
2. Before `sum += x`, the unvisited list starts with `x`. So `sum + x` plus the rest equals the total, which is at most 255. The addition fits.
3. At the end the rest contributes 0 and `sum` is the total.

`total` works on natural numbers, which have no upper limit. That is why `requires` can compare a sum with 255 at all. In the program the same comparison would come too late, after the overflow.

Add a crate of weight 1 to the first list. The checker rejects `main`, because the total is now 256. The function itself is still proved.

**Predict** · Does this contract let a caller pass 300 readings that are all zero?

<details><summary>Show the reasoning</summary>

Yes. Their total is 0. The contract limits the sum and says nothing about the length.

</details>

## Prove a total that stops at 255
id: capped_total
difficulty: hard
minutes: 16
summary: Find an invariant that stays true after the counter reaches its cap.
concepts: saturation, invariant, arithmetic

A display shows the total of all readings, or 255 if the total is larger. This function has no precondition, so every addition needs a branch that makes it safe.

Write the loop body with ordinary arithmetic and prove it. For `[200, 50, 9, 1]` the counter goes 200, 250, 255, 255.

### Hints
- Compute the room left as `255 - sum`. Add `x` only when it fits.
- `now.sum + total now.x-iterator ≡ total now.readings.now` becomes false once the counter is capped. What do both sides still have in common?
- Apply `min 255 (...)` to both sides of the equality.

### Starter
```rattle
#[total]
pub fn solve(readings: &[u8]) -> u8
    ensures { result ≡ min 255 (specs.total readings.now) }
{
    let mut sum = 0;
    for &x in readings {
        sum = x;
    }
    sum
}

//@ specs/Lib.antt
from Prim.Native.Nat use ℕ, ◌+◌
from std.List use List, [], ◌∷◌

abbrev pub total : List ℕ → ℕ
total [] = 0
total (x ∷ rest) = x + total rest

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use total
from Prim.Native.Nat use min, ◌+◌, ◌≤◌
from std.Path use ◌≡◌

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-x = λ now. now.sum ≤ 255;
}
```

### Solution
```rattle
#[total]
pub fn solve(readings: &[u8]) -> u8
    ensures { result ≡ min 255 (specs.total readings.now) }
{
    let mut sum = 0;
    for &x in readings {
        sum = if x > 255 - sum { 255 } else { sum + x };
    }
    sum
}

//@ specs/Lib.antt
from Prim.Native.Nat use ℕ, ◌+◌
from std.List use List, [], ◌∷◌

abbrev pub total : List ℕ → ℕ
total [] = 0
total (x ∷ rest) = x + total rest

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use total
from Prim.Native.Nat use min, ◌+◌, ◌≤◌
from std.Path use ◌≡◌

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-x = λ now. min 255 (now.sum + total now.x-iterator) ≡ min 255 (total now.readings.now);
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(readings):
    return min(255, sum(readings))

def cases():
    return [dict(zip(['readings'], values)) for values in [
        ([200, 50, 9, 1],),
        ([],),
        ([255],),
        ([254, 1],),
        ([254, 2],),
        ([255, 0, 255],),
        ([1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1],),
    ]]

def build():
    return Problem(slug="capped_total", title="Prove a total that stops at 255", difficulty="hard",
                   summary="Find an invariant that stays true after the counter reaches its cap.", params=['readings'],
                   reference=reference, functional_cases=cases)
```

### Editorial
Below the cap both sides hold the exact total. Once `sum` is 255, the left side is `min 255 (255 + ...)`, which is 255. The true total is then at least 255, so the right side is 255 too.

An invariant for a lossy counter should compare only what the counter still knows.

```rattle
#[total]
pub fn solve(readings: &[u8]) -> u8
    ensures { result ≡ min 255 (specs.total readings.now) }
{
    let mut sum = 0;
    for &x in readings {
        sum = if x > 255 - sum { 255 } else { sum + x };
    }
    sum
}

//@ specs/Lib.antt
from Prim.Native.Nat use ℕ, ◌+◌
from std.List use List, [], ◌∷◌

abbrev pub total : List ℕ → ℕ
total [] = 0
total (x ∷ rest) = x + total rest

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use total
from Prim.Native.Nat use min, ◌+◌, ◌≤◌
from std.Path use ◌≡◌

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-x = λ now. min 255 (now.sum + total now.x-iterator) ≡ min 255 (total now.readings.now);
}
```

## An invariant that looks ahead
id: remaining_answer
minutes: 14
summary: State an invariant about the work that is left, for loops that answer yes or no.
concepts: loop invariant, early return, accumulator, specification

Many loops check a rule: is this list in order, is this text well formed? Such a loop often stops early, and what it has seen so far fits in one or two variables. A good invariant for it doesn’t describe the past. It says that the answer for the **rest** of the input, starting from the current variables, is the answer for the whole.

```rattle
#[total]
fn never_falls(data: &[u8]) -> bool
    ensures { result ≡ specs.rising 0 data.now }
{
    let mut last = 0;
    for &x in data {
        if x < last {
            return false;
        }
        last = x;
    }
    true
}

#[unconfined]
fn main() {
    println!("{} {}", never_falls(&[2, 5, 5]), never_falls(&[2, 5, 4]));
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ
from native.Bool use leb
from std.Bool use Bool, cond, false, true
from std.List use List, [], ◌∷◌

abbrev pub rising : ℕ → List ℕ → Bool
rising _ [] = true
rising last (x ∷ rest) = cond (leb last x) (rising x rest) false

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌
from Rattle.dock.crate.given use never_falls-given
from Rattle.dock.specs use rising

abbrev pub never_falls {𝓁} : never_falls-given {𝓁, _}
never_falls = record {
  loop-x = λ now. rising now.last now.x-iterator ≡ rising 0 now.data.now;
}
```

**Expected output**

```text
true false
```

**Step by step**

1. `rising last xs` asks whether `xs` never falls when `last` was the item just before. The extra argument carries what the rest needs to know about the past.
2. The invariant says that `rising now.last` of the items left is the answer for all of them. Before the first pass `last` is 0, so both sides are the same.
3. If the next item is smaller, `rising` of the rest is `false`. By the invariant the whole answer is `false`, so the loop may return at once.
4. If the loop ends, the rest is `[]`, and `rising last []` is `true`.

**Three styles of invariants**

| Style | Invariant | Fits |
|---|---|---|
| Looking back | “`high` is the highest item so far” | Facts about the visited part itself |
| Combining | “`count` plus the count of the rest is the full count” | Sums, counts, maximum |
| Looking ahead | “The answer from here is the whole answer” | Checks, parsers, state machines, early exits |

Looking back needs a description of the items already visited, and often a lemma about adding one more. The other two don’t. You have used the second style for totals and peaks in this chapter. Looking ahead is the same idea when the variables carry the whole state.

**Predict** · Suppose the loop forgot the line `last = x`. For which short list would the program give a wrong answer?

<details><summary>Show the reasoning</summary>

`[2, 1]`, for example. `last` stays at 0, so nothing is ever smaller. The invariant fails after the first pass: `rising 0 [1]` is true, and the whole answer is false.

</details>

## Check the brackets
id: bracket_check
difficulty: hard
minutes: 25
summary: Repair a bracket checker that accepts nonsense and prove it for every text.
concepts: loop invariant, early return, counting, parsing

Return 1 if the round brackets of a text match, and 0 otherwise. Every closing bracket needs an earlier opening one that is still open, and at the end none may be left open. All other bytes are ignored. `(a(b))` gives 1. `(()`, `)` and `)(` give 0.

The starter only compares how many brackets there are of each kind, so it accepts `)(`.

In AnTT a byte is a number: `(` is 40 and `)` is 41.

`specs/Lib.antt` defines `balanced depth text`: are the brackets right if `depth` brackets are already open? Repair the body and write the invariant. It needs two facts: one for the answer, and one that keeps `depth` within a byte.

### Hints
- What is the right answer when a closing bracket arrives and `depth` is 0? You know it without reading on.
- With an early return, one counter is enough.
- For the answer, use the style of the lesson: `balanced` from here is `balanced` from the start.
- `depth` grows by at most 1 for each byte that is read. The text has at most 255 bytes. So `now.depth + length now.x-iterator` never exceeds 255.

### Starter
```rattle
#[total]
pub fn solve(text: &[u8]) -> u8
    requires { length text.now ≤ 255 }
    ensures { result ≡ cond (specs.balanced 0 text.now) 1 0 }
{
    let mut opened = 0u8;
    let mut closed = 0u8;
    for &x in text {
        if x == b'(' {
            opened += 1;
        } else if x == b')' {
            closed += 1;
        }
    }
    if opened == closed { 1 } else { 0 }
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌-◌
from native.Bool use eqb
from std.Bool use Bool, cond, false
from std.List use List, [], ◌∷◌

-- 40 is an opening bracket, 41 a closing one
abbrev pub balanced : ℕ → List ℕ → Bool
balanced depth [] = eqb depth 0
balanced depth (x ∷ rest) =
  cond (eqb x 40) (balanced (depth + 1) rest)
    (cond (eqb x 41) (cond (eqb depth 0) false (balanced (depth - 1) rest))
      (balanced depth rest))

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌, ◌+◌, ◌≤◌
from native.List use length
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use balanced

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-x = λ now. now.text ≡ now.text;
}
```

### Solution
```rattle
#[total]
pub fn solve(text: &[u8]) -> u8
    requires { length text.now ≤ 255 }
    ensures { result ≡ cond (specs.balanced 0 text.now) 1 0 }
{
    let mut depth = 0u8;
    for &x in text {
        if x == b'(' {
            depth += 1;
        } else if x == b')' {
            if depth == 0 {
                return 0;
            }
            depth -= 1;
        }
    }
    if depth == 0 { 1 } else { 0 }
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌-◌
from native.Bool use eqb
from std.Bool use Bool, cond, false
from std.List use List, [], ◌∷◌

-- 40 is an opening bracket, 41 a closing one
abbrev pub balanced : ℕ → List ℕ → Bool
balanced depth [] = eqb depth 0
balanced depth (x ∷ rest) =
  cond (eqb x 40) (balanced (depth + 1) rest)
    (cond (eqb x 41) (cond (eqb depth 0) false (balanced (depth - 1) rest))
      (balanced depth rest))

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌, ◌+◌, ◌≤◌
from native.List use length
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use balanced

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-x = λ now. (now.depth + length now.x-iterator ≤ 255)
      × (balanced now.depth now.x-iterator ≡ balanced 0 now.text.now);
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(text):
    depth = 0
    for x in text:
        depth += (x == 40) - (x == 41)
        if depth < 0:
            return 0
    return int(depth == 0)

def cases():
    return [dict(zip(['text'], values)) for values in [
        (list(b"(a(b))"),),
        ([],),
        (list(b"(()"),),
        (list(b")"),),
        (list(b")("),),
        (list(b"()()"),),
        (list(b"no brackets"),),
        (list(b"())("),),
        (list(b"((((()))))"),),
    ]]

def build():
    return Problem(slug="bracket_check", title='Check the brackets', difficulty="hard",
                   summary='Repair a bracket checker that accepts nonsense and prove it for every text.',
                   params=['text'], reference=reference, functional_cases=cases)
```

### Editorial
The starter counts, and counting forgets the order. `depth` remembers just enough: how many brackets are open now.

The invariant joins two different kinds of facts. One looks ahead and gives the result. The other is a bound, and it exists only because the counter is a byte. Leave the bound out, and the checker reports that `depth += 1` may overflow.

With several kinds of brackets a counter isn’t enough. You need a stack, as in the exercise “Validate nested loading events” in chapter 10. The invariant keeps its shape, with a list in place of the number.

```rattle
#[total]
pub fn solve(text: &[u8]) -> u8
    requires { length text.now ≤ 255 }
    ensures { result ≡ cond (specs.balanced 0 text.now) 1 0 }
{
    let mut depth = 0u8;
    for &x in text {
        if x == b'(' {
            depth += 1;
        } else if x == b')' {
            if depth == 0 {
                return 0;
            }
            depth -= 1;
        }
    }
    if depth == 0 { 1 } else { 0 }
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌-◌
from native.Bool use eqb
from std.Bool use Bool, cond, false
from std.List use List, [], ◌∷◌

-- 40 is an opening bracket, 41 a closing one
abbrev pub balanced : ℕ → List ℕ → Bool
balanced depth [] = eqb depth 0
balanced depth (x ∷ rest) =
  cond (eqb x 40) (balanced (depth + 1) rest)
    (cond (eqb x 41) (cond (eqb depth 0) false (balanced (depth - 1) rest))
      (balanced depth rest))

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌, ◌+◌, ◌≤◌
from native.List use length
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use balanced

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-x = λ now. (now.depth + length now.x-iterator ≤ 255)
      × (balanced now.depth now.x-iterator ≡ balanced 0 now.text.now);
}
```

## Read text without trusting it
id: untrusted_text
minutes: 12
summary: Give a function that reads input a contract for every possible text, valid or not.
concepts: parsing, validation, specification, early return

Text from a user or a network can hold anything. A parser needs a contract without a `requires` clause, because nobody can promise that the text is well formed. So the definition has to give an answer for every list of bytes, including the ones that nobody expects.

This first example returns the first word of a text, everything before the first space.

```rattle
#[total]
fn word_of(text: &[u8]) -> Vec<u8>
    ensures { result ≡ specs.first_word text.now }
{
    let mut out = Vec::new();
    for &x in text {
        if x == b' ' {
            return out;
        }
        out.push(x);
    }
    out
}

#[unconfined]
fn main() {
    println!("{:?}", word_of(b"go on"));
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ
from native.Bool use eqb
from std.Bool use cond
from std.List use List, [], ◌∷◌

abbrev pub first_word : List ℕ → List ℕ
first_word [] = []
first_word (x ∷ rest) = cond (eqb x 32) [] (x ∷ first_word rest)

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌
from Rattle.dock.crate.given use word_of-given
from Rattle.dock.specs use first_word
from std.List use ◌++◌

abbrev pub word_of {𝓁} : word_of-given {𝓁, _}
word_of = record {
  loop-x = λ now. now.out ++ first_word now.x-iterator ≡ first_word now.text.now;
}

//@ proofs/Lib.antt
pub from Rattle.core.specs.Lemmas.Auto use auto
from std.List use append-nil, append_assoc

pub ruleset default_tactic = (auto, append-nil, append_assoc)
```

**Expected output**

```text
[103, 111]
```

**Step by step**

1. A text is a list of bytes. A space is the byte 32, which Rust writes as `b' '`. The result holds the bytes of `g` and `o`.
2. `first_word` covers three cases: no text left, a space, and any other byte. There is no fourth case, so no input is left without an answer.
3. The loop may return as soon as it sees a space. At that point `first_word` of the rest is `[]`, and the invariant gives the result.
4. `++` joins two lists. The invariant says that what is in `out`, followed by the first word of the rest, is the first word of the whole text. `proofs/Lib.antt` gives the checker two library facts about `++`. You can copy it for now, and chapter 13 explains it.
5. The function is total. No text makes it panic or run forever, which is the least you want from code that reads foreign input.

**Say how a failure looks.** A parser that can fail needs a result that means “invalid” and can’t be mistaken for a value. Rust programs return `None` or an error. The next exercise returns an empty list, which works in the same way: the list has one number or none. Returning 0 for “invalid” would be a mistake, since 0 is also a number that people write.

| Input | Question that the definition must settle |
|---|---|
| Empty text | Is it valid? |
| `007` | Are leading zeros allowed? |
| `256` | What if the value doesn’t fit? |
| `12a` | Is the part before the mistake used? |

Different answers to such questions in two programs have caused real security holes: one program checks the input, and the other reads it differently. A definition that both can cite prevents that.

**Predict** · What does the function return for a text that starts with a space?

<details><summary>Show the reasoning</summary>

An empty list. The first byte is a space, so the loop returns before it has pushed anything.

</details>

**Chapter check** · A loop computes `product` by multiplying in each reading. Which invariant proves that the result matches a recursive `specs.product`?

- `now.product ≤ specs.product now.readings.now`
- `now.product * product now.x-iterator ≡ product now.readings.now`
- `now.product ≡ product now.x-iterator`

<details><summary>Check your answer</summary>

The second one. It combines the finished part with the answer for the rest, using the operation of the loop. At the end `product []` is 1 and the claim gives the full product. The first is too weak at the end. The third is false at the start unless the full product is 1.

</details>

## Parse a byte or refuse
id: parse_byte
difficulty: hard
minutes: 25
summary: Read a decimal number from untrusted text and prove what happens to every other text.
concepts: parsing, validation, overflow, specification

Read a number from 0 to 255 written in decimal digits. Return a list with that number, or an empty list if the text is anything else. `255` gives `[255]`, `256` gives `[]`, and so do `12a` and the empty text. Leading zeros are allowed: `007` gives `[7]`.

`specs.parsed` settles all of these questions. The starter does the right thing for a single digit, and it fails in three ways for other texts. Repair it and write the invariant.

### Hints
- The checker lists the goals that fail. One is about an addition or a multiplication that doesn’t fit in a byte. Compute the next value in `u16`, and compare it with 255 before you convert it.
- Which bytes that aren’t digits does the test `x < b'0'` let through?
- What does `parsed` say about the empty text? The loop never runs for it.
- `after value text` is the answer for the rest of the text when the digits so far gave `value`. Use the invariant that looks ahead.

### Starter
```rattle
#[total]
pub fn solve(text: &[u8]) -> Vec<u8>
    ensures { result ≡ specs.parsed text.now }
{
    let mut value = 0u8;
    for &x in text {
        if x < b'0' {
            return Vec::new();
        }
        value = value * 10 + (x - b'0');
    }
    let mut out = Vec::new();
    out.push(value);
    out
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌*◌, ◌-◌
from native.Bool use leb
from std.Bool use cond
from std.List use List, [], ◌∷◌

-- [] stands for "not a byte", and [ n ] for the number n
abbrev pub after : ℕ → List ℕ → List ℕ
after value [] = value ∷ []
after value (x ∷ rest) =
  cond (leb 48 x)
    (cond (leb x 57)
      (cond (leb (value * 10 + (x - 48)) 255) (after (value * 10 + (x - 48)) rest) [])
      [])
    []

abbrev pub parsed : List ℕ → List ℕ
parsed [] = []
parsed (x ∷ rest) = after 0 (x ∷ rest)

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use after, parsed

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-x = λ now. now.value ≡ now.value;
}
```

### Solution
```rattle
#[total]
pub fn solve(text: &[u8]) -> Vec<u8>
    ensures { result ≡ specs.parsed text.now }
{
    if text.is_empty() {
        return Vec::new();
    }
    let mut value = 0u8;
    for &x in text {
        if x < b'0' || x > b'9' {
            return Vec::new();
        }
        let next = value as u16 * 10 + (x - b'0') as u16;
        if next > 255 {
            return Vec::new();
        }
        value = next as u8;
    }
    let mut out = Vec::new();
    out.push(value);
    out
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌*◌, ◌-◌
from native.Bool use leb
from std.Bool use cond
from std.List use List, [], ◌∷◌

-- [] stands for "not a byte", and [ n ] for the number n
abbrev pub after : ℕ → List ℕ → List ℕ
after value [] = value ∷ []
after value (x ∷ rest) =
  cond (leb 48 x)
    (cond (leb x 57)
      (cond (leb (value * 10 + (x - 48)) 255) (after (value * 10 + (x - 48)) rest) [])
      [])
    []

abbrev pub parsed : List ℕ → List ℕ
parsed [] = []
parsed (x ∷ rest) = after 0 (x ∷ rest)

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use after, parsed

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-x = λ now. after now.value now.x-iterator ≡ parsed now.text.now;
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(text):
    if not text or any(not 48 <= x <= 57 for x in text):
        return []
    value = int(bytes(text))
    return [value] if value <= 255 else []

def cases():
    return [dict(zip(['text'], values)) for values in [
        (list(b"255"),),
        (list(b"256"),),
        ([],),
        (list(b"12a"),),
        (list(b"007"),),
        (list(b"0"),),
        (list(b"-1"),),
        (list(b"99999999999"),),
        (list(b"0000000000000000255"),),
        (list(b" 7"),),
    ]]

def build():
    return Problem(slug="parse_byte", title='Parse a byte or refuse', difficulty="hard",
                   summary='Read a decimal number from untrusted text and prove what happens to every other text.',
                   params=['text'], reference=reference, functional_cases=cases)
```

### Editorial
Each check in the body matches one `cond` in `after`, in the same order. That is why the early returns need no extra argument: the definition is `[]` at the same place.

`next` can’t overflow a `u16`, because `value` is at most 255 and the digit at most 9.

One case deserves a second look: a text with many digits that becomes too large and then continues with a letter. The definition stops at the first problem, and either way the answer is `[]`. So a caller can’t tell which problem came first. If error messages matter, the definition has to say more.

```rattle
#[total]
pub fn solve(text: &[u8]) -> Vec<u8>
    ensures { result ≡ specs.parsed text.now }
{
    if text.is_empty() {
        return Vec::new();
    }
    let mut value = 0u8;
    for &x in text {
        if x < b'0' || x > b'9' {
            return Vec::new();
        }
        let next = value as u16 * 10 + (x - b'0') as u16;
        if next > 255 {
            return Vec::new();
        }
        value = next as u8;
    }
    let mut out = Vec::new();
    out.push(value);
    out
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌*◌, ◌-◌
from native.Bool use leb
from std.Bool use cond
from std.List use List, [], ◌∷◌

-- [] stands for "not a byte", and [ n ] for the number n
abbrev pub after : ℕ → List ℕ → List ℕ
after value [] = value ∷ []
after value (x ∷ rest) =
  cond (leb 48 x)
    (cond (leb x 57)
      (cond (leb (value * 10 + (x - 48)) 255) (after (value * 10 + (x - 48)) rest) [])
      [])
    []

abbrev pub parsed : List ℕ → List ℕ
parsed [] = []
parsed (x ∷ rest) = after 0 (x ∷ rest)

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use after, parsed

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-x = λ now. after now.value now.x-iterator ≡ parsed now.text.now;
}
```

# 12 · Just enough AnTT
Answer a goal yourself, learn what counts as a proof and prove something about every list.

## Finish a proof by hand
id: hand_proof
minutes: 12
summary: Answer a goal yourself by splitting on the branch that ran.
concepts: needs, known, elim, grind_qf, holes

In most labs a default tactic answers every goal. When it can’t, you write the answer in `proofs/Lib.antt`. Start with a function that the tactic could prove, so you can see all of the parts.

```rattle
#[total]
fn larger(x: u8, y: u8) -> u8
    ensures { result ≡ max x y }
{
    if x < y { y } else { x }
}

#[unconfined]
fn main() {
    println!("{} {}", larger(4, 8), larger(8, 4));
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where
use Rattle.dock.crate.needs as needs
from std.Logic use inl, inr
pub from Rattle.core.specs.Lemmas.Auto use auto as main-default_tactic

pub larger {𝓁} : needs.larger-needs {𝓁}
larger = record {
  returns = λ known. elim known.if-x-y.branch [
    | inl less ↦ grind_qf
    | inr rest ↦ grind_qf
  ];
}
```

**Expected output**

```text
8 8
```

**Step by step**

1. `needs.larger-needs` is a record with one field for each goal. `larger` has a single goal, `returns`: the result meets the `ensures` clause.
2. `known` holds the facts at that point. `known.if-x-y.branch` says which way the `if` on `x` and `y` went.
3. `elim` handles each way like a `match`, and `↦` stands where Rust has `=>`. The fact about the branch is an “or”. `inl` names its left side: the test was true, and `less` is a proof of `x < y`. `inr` names its right side, and `rest` is a proof of `y ≤ x`. You choose the names `less` and `rest`. The tactic `grind_qf` finishes each arm with equalities and arithmetic.

**Work with a hole.** Replace the first `grind_qf` with `?` and run the program. The checker prints the open goal, `known.if-x-y.value ≡ max known.args.x known.args.y`, and the facts you may use, including `less`. Then put the tactic back.

**Anatomy of a proof file**

| Name | What it is |
|---|---|
| `specs/Lib.antt` | Definitions that contracts use, written as `specs.NAME` in a clause |
| `proofs/Invariants.antt` | The invariants and measures of your loops |
| `proofs/Lib.antt` | Answers to goals, lemmas, and the default tactic |
| `ThisTarget` and the first two lines | Fixed setup. Copy it |
| `needs.f-needs` | A record with one field for each goal of the function `f` |
| `known` | The facts at that goal: `known.args.x` for an argument, `known.requires` for the precondition |
| `λ known. ..` | A function that takes those facts and gives a proof |

**Who answers the other goals?** The default tactic, which is the one called `default_tactic`. If you write no `proofs/Lib.antt`, it is `auto`. Once you write that file, the file has to name it, for all functions or for one, as `main-default_tactic` does. A line such as `pub ruleset default_tactic = (auto, my-lemma)` also gives it your own lemmas. The next chapter shows how.

**Four ways to finish a goal**

| Write | It handles |
|---|---|
| `omega` | Sums, differences, comparisons, and division and remainders by a constant |
| `grind_qf` | Those, and equations and cases, with the facts at hand |
| `grind` | Those, and general lemmas that you list, as in `grind my-lemma`. It works out which numbers or lists to apply them to, and can take longer |
| `λ known. known.prove` | A goal that an earlier `prove!` already established |

The line that ends in `main-default_tactic` keeps the default tactic for `main`, so you only answer goals of `larger`.

**Predict** · You swap the two results in the program and leave the proof alone. What does the checker report?

<details><summary>Show the reasoning</summary>

It stops at the first arm. There it knows `x < y` and would have to show `x ≡ max x y`. It also prints a counterexample, `x = 0` and `y = 1`. The proof describes the program that you wrote, so a wrong program has no proof.

</details>

## Prove a clamp by hand
id: clamp_proof
difficulty: medium
minutes: 12
summary: Write the function and answer its goal for every branch.
concepts: elim, branches, requires

Return the value in `low..=high` that is closest to `x`. Below the range return `low`, above it return `high`. Write the function with `if` expressions, then finish the proof in `proofs/Lib.antt`. No default tactic covers `solve` here.

Test `x < low` first. The first split is then named `known.if-x-low.branch`.

### Hints
- Use one `if` with an `else if`. The three outcomes are `low`, `high` and `x`.
- Split on the first test as in the lesson. One call to `grind_qf` can handle the nested `if` inside the second arm.
- To see what an arm still needs, put `?` there and run it.

### Starter
```rattle
#[total]
pub fn solve(x: u8, low: u8, high: u8) -> u8
    requires { low ≤ high }
    ensures { result ≡ max low (min x high) }
{
    if x < low { low } else { x }
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where
use Rattle.dock.crate.needs as needs
from std.Logic use inl, inr
pub from Rattle.core.specs.Lemmas.Auto use auto as main-default_tactic

pub solve {𝓁} : needs.solve-needs {𝓁}
solve = record {
  returns = λ known. ?;
}
```

### Solution
```rattle
#[total]
pub fn solve(x: u8, low: u8, high: u8) -> u8
    requires { low ≤ high }
    ensures { result ≡ max low (min x high) }
{
    if x < low { low } else if x > high { high } else { x }
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where
use Rattle.dock.crate.needs as needs
from std.Logic use inl, inr
pub from Rattle.core.specs.Lemmas.Auto use auto as main-default_tactic

pub solve {𝓁} : needs.solve-needs {𝓁}
solve = record {
  returns = λ known. elim known.if-x-low.branch [
    | inl below ↦ grind_qf
    | inr rest ↦ grind_qf
  ];
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(x, low, high):
    if low > high:
        raise ValueError("requires low ≤ high")
    return max(low, min(x, high))

def cases():
    return [dict(zip(['x', 'low', 'high'], values)) for values in [
        (5, 2, 8),
        (1, 2, 8),
        (9, 2, 8),
        (2, 2, 8),
        (8, 2, 8),
        (0, 0, 0),
        (255, 0, 255),
        (200, 7, 7),
    ]]

def build():
    return Problem(slug="clamp_proof", title="Prove a clamp by hand", difficulty="medium",
                   summary="Write the function and answer its goal for every branch.", params=['x', 'low', 'high'],
                   reference=reference, functional_cases=cases)
```

### Editorial
In the first arm the checker knows `x < low`. With `low ≤ high` that makes `min x high` equal to `x`, and the maximum is `low`. The second arm still contains the nested `if`, and `grind_qf` splits that one itself.

The precondition is needed. With `low = 9` and `high = 3`, no value lies in the range, and the two orders of clamping give different answers.

```rattle
#[total]
pub fn solve(x: u8, low: u8, high: u8) -> u8
    requires { low ≤ high }
    ensures { result ≡ max low (min x high) }
{
    if x < low { low } else if x > high { high } else { x }
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where
use Rattle.dock.crate.needs as needs
from std.Logic use inl, inr
pub from Rattle.core.specs.Lemmas.Auto use auto as main-default_tactic

pub solve {𝓁} : needs.solve-needs {𝓁}
solve = record {
  returns = λ known. elim known.if-x-low.branch [
    | inl below ↦ grind_qf
    | inr rest ↦ grind_qf
  ];
}
```

## Claims and what counts as a proof
id: antt_claims
minutes: 16
summary: Read a claim as a shape and build a proof that fits it.
concepts: AnTT, propositions, pairs, alternatives, implication, tactics

In the last lesson you answered a goal with `elim` and a tactic. This page explains what such an answer is made of. AnTT has one idea to learn: **a claim is a type, and a proof is a value of that type.** A proof is checked the way a program’s types are.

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

These shapes, together with recursion, which comes next, are all the logic that this course needs. In the next program the last part, below `//@ proofs/Lib.antt`, is a file of AnTT.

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
swap a b h = elim h [ inl same ↦ inr same | inr less ↦ inl less ]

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

**How to write AnTT.** Comments start with `--`. A function call has no parentheses or commas: `swap a b h`. Put spaces around every operator, since `a+b` is one name. Each name you use must be imported, even `ℕ` and `≡`. Only `×`, `→` and `λ` are built in. Calls bind most tightly, then arithmetic, then `≡` and `≤`, then `×`, then `⊎`, and `→` comes last. So `a ≤ 3 → a < 4 × a ≤ 10` needs no parentheses, though they help the reader.

**A step with a name.** `let step : a ≤ 9 = omega in rest` proves a small fact, calls it `step` and goes on with the proof `rest`, which may use it. In `elim h [ .. ]` a `|` stands between the cases. You may also write one before the first.

**Two tactics to begin with.** `omega` proves facts about adding, subtracting and comparing numbers, and about division and remainders by a constant. `grind` also combines equations, cases and lemmas that you list, as in `grind (swap a b h)`. A `?` in place of a proof stops the checker and prints what is wanted there.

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

The body is done. The contract says two things: the result isn’t larger than the total, and the rest is the same load or one more. As in the last exercise, no default tactic covers `solve`. Replace the `?` with a proof.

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

## Prove a fact about every list
id: antt_induction
minutes: 18
summary: Write a recursive lemma and hand it to the tactic.
concepts: AnTT, recursion, induction, lemmas, rule sets

Tactics are good at arithmetic and at trying cases. They never do one thing: **induction**, the argument that a fact holds for every list because it holds for the empty list and survives one more item. You write that part, and it looks like a recursive function.

Here `both_shelves` adds two sums. Its contract speaks about one list made of the two. Nothing the tactic knows says that the total of a joined list is the sum of the totals, so the file proves it.

```rattle
#[total]
fn sum(items: &[u8]) -> u8
    requires { specs.total items.now < 256 }
    ensures { result ≡ specs.total items.now }
{
    let mut sum = 0;
    for &item in items {
        sum += item;
    }
    sum
}

#[total]
fn both_shelves(left: &[u8], right: &[u8]) -> u8
    requires { specs.total (left.now ++ right.now) < 256 }
    ensures { result ≡ specs.total (left.now ++ right.now) }
{
    sum(left) + sum(right)
}

#[unconfined]
fn main() {
    println!("{}", both_shelves(&[1, 2, 3], &[10, 20]));
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, List, [], ◌∷◌, ◌+◌

abbrev pub total : List ℕ → ℕ
total [] = 0
total (x ∷ rest) = x + total rest

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌+◌, ◌≡◌
from Rattle.dock.crate.given use sum-given
from Rattle.dock.specs use total

abbrev pub sum {𝓁} : sum-given {𝓁, _}
sum = record {
  loop-item = λ now. now.sum + total now.item-iterator ≡ total now.items.now;
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ℕ, List, [], ◌∷◌, ◌+◌, ◌++◌, ◌≡◌
from Rattle.dock.specs use total
from Rattle.core.specs.Lemmas.Auto use auto

pub total-append : (xs ys : List ℕ) → total (xs ++ ys) ≡ total xs + total ys
total-append [] ys = omega
total-append (x ∷ xs) ys = omega (total-append xs ys)

pub ruleset default_tactic = (auto, total-append)
```

**Expected output**

```text
36
```

**Step by step**

1. `specs/Lib.antt` defines `total`, the words that the contracts use. `[]` is the empty list, and `x ∷ rest` is a list whose first item is `x`. `xs ++ ys` joins two lists.
2. `proofs/Invariants.antt` says what stays true in the loop of `sum`: what is added so far, plus the total of the items left, is the total of all. That is the kind of invariant you wrote in the last chapter.
3. `proofs/Lib.antt` proves `total-append`. Its last line adds the lemma to the default tactic, so every goal may use it.

**The lemma, case by case**

1. The first line is the claim, for any two lists.
2. For the empty list, `total ([] ++ ys)` computes to `total ys`, and `total []` to 0. `omega` finishes the arithmetic.
3. For `x ∷ xs`, both sides start with `x +`. What is left is the same claim for the shorter list `xs`. `total-append xs ys` is a call of the lemma itself, and `omega` may use what it proves.

Isn’t a proof that uses itself circular? No, because each call has a shorter list, so it ends at `[]`. The checker refuses a recursive proof whose argument doesn’t get smaller.

| When you see | Do this |
|---|---|
| The goal has `f (xs ++ ys)`, `f (take i xs)` or `f (reverse xs)` with your own `f` | Prove how `f` treats `++`, `take` or `reverse` |
| “The goal does not follow”, and the values shown look impossible | A lemma is missing. State the fact that rules the values out |
| Your recursive case fails | Compare the goal for `x ∷ xs` with the lemma for `xs`. If they don’t line up, claim something more general |

**Predict** · Would the lemma still hold if `total` also added 1 for the empty list, so `total [] = 1`?

<details><summary>Show the reasoning</summary>

No. A joined list ends once and would get a single 1, while the right side adds two. The case for `[]` fails: it would need `total ys ≡ 1 + total ys`.

</details>

**Chapter check** · A goal reads `P → (Q ⊎ R)`. You have `r : R`, a proof that doesn’t need `P`. Which term proves the goal?

- `(r, r)`
- `λ p. inr r`
- `inr (λ p. r)`

<details><summary>Check your answer</summary>

`λ p. inr r`. The outer shape is an implication, so the proof is a function. Inside it, `inr` chooses the right side of the “or”.

</details>

## Count free bays in two halls
id: free_bays_proof
difficulty: medium
minutes: 20
summary: Prove by induction that a count over a joined list adds up.
concepts: induction, list append, lemmas

Each byte describes a bay, and 0 means free. Two halls are scanned one after the other. Return the number of free bays in both. For `[0, 3, 0]` and `[7, 0]` return 3.

The contract counts the zeros of the joined list. The body and the invariants are done. What’s missing is the lemma that connects the joined list with the two loops.

State and prove `free-append` in `proofs/Lib.antt`, then use it in `default_tactic`. The definition of `free` uses `cond`: `cond (eqb x 0) 1 0` is 1 if `x` is 0, and otherwise 0.

### Hints
- What does `free (xs ++ ys)` equal, for any two lists? Write that as the type of the lemma.
- The case for `[]` is arithmetic. In the case for `x ∷ xs`, both sides start with the same `cond`.
- If `omega` doesn’t finish the second case, `grind (free-append xs ys)` does.
- Don’t forget the last line: `pub ruleset default_tactic = (auto, free-append)`.

### Starter
```rattle
#[total]
pub fn solve(left: &[u8], right: &[u8]) -> u8
    requires { specs.free (left.now ++ right.now) < 256 }
    ensures { result ≡ specs.free (left.now ++ right.now) }
{
    let mut count = 0;
    for &a in left {
        if a == 0 {
            count += 1;
        }
    }
    for &b in right {
        if b == 0 {
            count += 1;
        }
    }
    count
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, List, [], ◌∷◌, ◌+◌, cond, eqb

abbrev pub free : List ℕ → ℕ
free [] = 0
free (x ∷ rest) = cond (eqb x 0) 1 0 + free rest

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌+◌, ◌≡◌
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use free

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-a = λ now. now.count + free now.a-iterator ≡ free now.left.now;
  loop-b = λ now. now.count + free now.b-iterator ≡ free now.left.now + free now.right.now;
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ℕ, List, [], ◌∷◌, ◌+◌, ◌++◌, ◌≡◌
from Rattle.dock.specs use free
from Rattle.core.specs.Lemmas.Auto use auto

pub ruleset default_tactic = (auto)
```

### Solution
```rattle
#[total]
pub fn solve(left: &[u8], right: &[u8]) -> u8
    requires { specs.free (left.now ++ right.now) < 256 }
    ensures { result ≡ specs.free (left.now ++ right.now) }
{
    let mut count = 0;
    for &a in left {
        if a == 0 {
            count += 1;
        }
    }
    for &b in right {
        if b == 0 {
            count += 1;
        }
    }
    count
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, List, [], ◌∷◌, ◌+◌, cond, eqb

abbrev pub free : List ℕ → ℕ
free [] = 0
free (x ∷ rest) = cond (eqb x 0) 1 0 + free rest

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌+◌, ◌≡◌
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use free

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-a = λ now. now.count + free now.a-iterator ≡ free now.left.now;
  loop-b = λ now. now.count + free now.b-iterator ≡ free now.left.now + free now.right.now;
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ℕ, List, [], ◌∷◌, ◌+◌, ◌++◌, ◌≡◌
from Rattle.dock.specs use free
from Rattle.core.specs.Lemmas.Auto use auto

pub free-append : (xs ys : List ℕ) → free (xs ++ ys) ≡ free xs + free ys
free-append [] ys = omega
free-append (x ∷ xs) ys = grind (free-append xs ys)

pub ruleset default_tactic = (auto, free-append)
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(left, right):
    count = left.count(0) + right.count(0)
    if count > 255:
        raise ValueError("requires fewer than 256 free bays")
    return count

def cases():
    return [dict(zip(['left', 'right'], values)) for values in [
        ([0, 3, 0], [7, 0]),
        ([], []),
        ([0], []),
        ([], [0]),
        ([1, 2], [3]),
        ([0, 0, 0], [0, 0]),
    ]]

def build():
    return Problem(slug="free_bays_proof", title='Count free bays in two halls', difficulty="medium",
                   summary='Prove by induction that a count over a joined list adds up.',
                   params=['left', 'right'], reference=reference, functional_cases=cases)
```

### Editorial
Each loop ends with a fact about its own list. The contract is about the joined list. `free-append` is the bridge, and no tactic builds it, because it needs induction.

Why does the lemma speak about any two lists `xs` and `ys`, and not about `left` and `right`? The recursive call needs the claim for the rest of the list. A claim about the two halls alone would say nothing about a hall with its first bay removed. Proving more than you need is often easier, because the recursive call gives you more too.

You will write such a lemma for nearly every function that you define on lists: how it treats `++`. Keep the pattern.

```rattle
#[total]
pub fn solve(left: &[u8], right: &[u8]) -> u8
    requires { specs.free (left.now ++ right.now) < 256 }
    ensures { result ≡ specs.free (left.now ++ right.now) }
{
    let mut count = 0;
    for &a in left {
        if a == 0 {
            count += 1;
        }
    }
    for &b in right {
        if b == 0 {
            count += 1;
        }
    }
    count
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, List, [], ◌∷◌, ◌+◌, cond, eqb

abbrev pub free : List ℕ → ℕ
free [] = 0
free (x ∷ rest) = cond (eqb x 0) 1 0 + free rest

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌+◌, ◌≡◌
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use free

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-a = λ now. now.count + free now.a-iterator ≡ free now.left.now;
  loop-b = λ now. now.count + free now.b-iterator ≡ free now.left.now + free now.right.now;
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ℕ, List, [], ◌∷◌, ◌+◌, ◌++◌, ◌≡◌
from Rattle.dock.specs use free
from Rattle.core.specs.Lemmas.Auto use auto

pub free-append : (xs ys : List ℕ) → free (xs ++ ys) ≡ free xs + free ys
free-append [] ys = omega
free-append (x ∷ xs) ys = grind (free-append xs ys)

pub ruleset default_tactic = (auto, free-append)
```

# 13 · Termination and lemmas
Prove that work ends, and find the fact that a failed goal is missing.

## Prove that a while loop ends
id: while_measure
minutes: 10
summary: Give a while loop a number that gets smaller on every pass.
concepts: measure, termination, while, #[total]

A `for` loop ends when its items run out. A `while` loop might never end, so a `#[total]` function owes a second answer in `Invariants.antt`: a **measure**. This is a natural number that gets smaller on every pass. It can't fall below zero, so the loop has to stop.

```rattle
#[total]
fn move_all(left: u8, right: u8) -> u8
    requires { left + right ≤ 255 }
    ensures { result ≡ left + right }
{
    let mut from = left;
    let mut to = right;
    while from > 0 {
        from -= 1;
        to += 1;
    }
    to
}

#[unconfined]
fn main() {
    println!("{} {}", move_all(9, 7), move_all(0, 255));
}

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.given use move_all-given
from Prim.Native.Nat use ◌+◌
from std.Path use ◌≡◌

abbrev pub move_all {𝓁} : move_all-given {𝓁, _}
move_all = record {
  loop-from = λ now. now.from + now.to ≡ now.left + now.right;
  loop-from-measure = λ now. now.from;
}
```

**Expected output**

```text
16 255
```

**Step by step**

1. The loop has no `for` variable, so its name comes from the first variable in its condition: `loop-from`.
2. Each pass moves one crate. `from + to` stays the same, which is the invariant. It also shows that `to += 1` fits a byte.
3. `from` drops by 1 on each pass. At 0 the loop stops, and the invariant gives `to ≡ left + right`.

The two answers have different jobs. The invariant shows that the result is right if the loop ends. The measure shows that it ends. Remove `from -= 1` and the checker reports two open goals. `loop-from-preserved` says that the invariant broke, and `loop-from-smaller` says that the measure didn’t shrink.

A measure may skip values. Halving a positive number is fine, since the result is smaller. The checker needs a strict decrease and no exact count of passes.

**Predict** · Would `now.to` work as the measure?

<details><summary>Show the reasoning</summary>

No. `to` grows on every pass. `255 - now.to` does get smaller, but `now.from` is simpler and matches the loop condition.

</details>

## Prove a remainder by subtraction
id: remainder_proof
difficulty: medium
minutes: 12
summary: Supply the invariant and the measure for a loop that removes full pallets.
concepts: remainder, measure, invariant

Pack `stock` crates onto pallets of `size` and return how many are left over. Remove one full pallet per pass, without `/` or `%` in the program. With 29 crates and size 7, the loop goes 29, 22, 15, 8, 1.

Write the loop body, the invariant and the measure. The contract already rules out size 0.

### Hints
- Taking away a full pallet does not change the remainder. Compare `now.left % now.size` with the remainder that you want.
- The invariant may use `%`, because it never runs. For the measure, name the variable that gets smaller.

### Starter
```rattle
#[total]
pub fn solve(stock: u8, size: u8) -> u8
    requires { 0 < size }
    ensures { result ≡ stock % size }
{
    let mut left = stock;
    while left >= size {
        left = 0;
    }
    left
}

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.given use solve-given
from Prim.Native.Nat use ◌%◌, ◌+◌, ◌-◌, ◌≤◌
from std.Path use ◌≡◌

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-left = λ now. now.left ≤ now.stock;
  loop-left-measure = λ now. 0;
}
```

### Solution
```rattle
#[total]
pub fn solve(stock: u8, size: u8) -> u8
    requires { 0 < size }
    ensures { result ≡ stock % size }
{
    let mut left = stock;
    while left >= size {
        left -= size;
    }
    left
}

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.given use solve-given
from Prim.Native.Nat use ◌%◌, ◌+◌, ◌-◌, ◌≤◌
from std.Path use ◌≡◌

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-left = λ now. now.left % now.size ≡ now.stock % now.size;
  loop-left-measure = λ now. now.left;
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(stock, size):
    if size == 0:
        raise ValueError("requires 0 < size")
    return stock % size

def cases():
    return [dict(zip(['stock', 'size'], values)) for values in [
        (29, 7),
        (28, 7),
        (0, 1),
        (6, 7),
        (255, 1),
        (255, 255),
        (254, 255),
        (255, 16),
    ]]

def build():
    return Problem(slug="remainder_proof", title="Prove a remainder by subtraction", difficulty="medium",
                   summary="Supply the invariant and the measure for a loop that removes full pallets.", params=['stock', 'size'],
                   reference=reference, functional_cases=cases)
```

### Editorial
The invariant keeps the remainder equal to the one in the contract. When the loop stops, `left` is below `size`, so `left % size` is `left` itself.

The measure depends on `requires`. With size 0 the subtraction would change nothing and the loop would never end. The condition `0 < size` makes every pass shrink `left`.

```rattle
#[total]
pub fn solve(stock: u8, size: u8) -> u8
    requires { 0 < size }
    ensures { result ≡ stock % size }
{
    let mut left = stock;
    while left >= size {
        left -= size;
    }
    left
}

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.given use solve-given
from Prim.Native.Nat use ◌%◌, ◌+◌, ◌-◌, ◌≤◌
from std.Path use ◌≡◌

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-left = λ now. now.left % now.size ≡ now.stock % now.size;
  loop-left-measure = λ now. now.left;
}
```

## Prove that recursion ends
id: recursion_size
minutes: 8
summary: Give a recursive function a size that shrinks with every call.
concepts: recursion, size, base case, contract

A recursive call uses the function’s own contract. If `parity(count - 2)` returns, its `ensures` tells you what it returned. You prove one step and rely on the smaller call for the rest. This is fair only if the calls get smaller, so a `#[total]` recursive function needs a **size**.

```rattle
#[total]
fn parity(count: u8) -> u8
    ensures { result ≡ count % 2 }
{
    if count < 2 { count } else { parity(count - 2) }
}

#[unconfined]
fn main() {
    println!("{} {}", parity(29), parity(254));
}

//@ proofs/Invariants.antt
from Prim.Native.Nat use ℕ

abbrev pub parity-size : ℕ → ℕ
parity-size count = count
```

**Expected output**

```text
1 0
```

**Step by step**

1. Below 2 the function returns `count` itself. 0 and 1 are their own remainders.
2. Otherwise the smaller call returns `(count - 2) % 2`, by the contract. Taking away 2 does not change that remainder.
3. `parity-size` takes the same arguments as `parity`. The recursive call has size `count - 2`, which is below `count`.

The size is an ordinary AnTT function. Its type lists the arguments and ends in `ℕ`. A function with two byte parameters has a size of type `ℕ → ℕ → ℕ`.

The branch matters twice. It proves that `count - 2` doesn't go below zero, and it proves that the size gets smaller.

**Predict** · Change the first test to `count < 1`. What fails?

<details><summary>Show the reasoning</summary>

At `count = 1` the function would compute `1 - 2`. The checker leaves the subtraction goal open, because the branch now guarantees only `1 ≤ count`.

</details>

## Prove a recursive digit count
id: digits_proof
difficulty: medium
minutes: 10
summary: Count decimal digits with one recursive call and a proved size.
concepts: recursion, size, implication

Return how many decimal digits a byte needs. The contract lists the three possible answers. Read `value < 10 → result ≡ 1` as “if `value` is below 10, the result is 1”.

Solve it with a recursive call to `solve`, and give the size that makes the call legal. For 208, the calls receive 208, 20 and 2.

### Hints
- One digit needs no recursive call. Otherwise remove the last digit with `value / 10`.
- The removed digit adds 1 to the answer for the prefix. The size can be the argument itself.

### Starter
```rattle
#[total]
pub fn solve(value: u8) -> u8
    ensures {
        (value < 10 → result ≡ 1)
        × (10 ≤ value → value < 100 → result ≡ 2)
        × (100 ≤ value → result ≡ 3)
    }
{
    1
}

//@ proofs/Invariants.antt
from Prim.Native.Nat use ℕ

abbrev pub solve-size : ℕ → ℕ
solve-size value = 0
```

### Solution
```rattle
#[total]
pub fn solve(value: u8) -> u8
    ensures {
        (value < 10 → result ≡ 1)
        × (10 ≤ value → value < 100 → result ≡ 2)
        × (100 ≤ value → result ≡ 3)
    }
{
    if value < 10 { 1 } else { 1 + solve(value / 10) }
}

//@ proofs/Invariants.antt
from Prim.Native.Nat use ℕ

abbrev pub solve-size : ℕ → ℕ
solve-size value = value
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(value):
    return len(str(value))

def cases():
    return [dict(zip(['value'], values)) for values in [
        (208,),
        (0,),
        (9,),
        (10,),
        (99,),
        (100,),
        (255,),
    ]]

def build():
    return Problem(slug="digits_proof", title="Prove a recursive digit count", difficulty="medium",
                   summary="Count decimal digits with one recursive call and a proved size.", params=['value'],
                   reference=reference, functional_cases=cases)
```

### Editorial
The checker reads the contract at the recursive call. If `value` is from 10 through 99, then `value / 10` is below 10 and the call returns 1. From 100 up, the prefix is from 10 through 25 and the call returns 2. The addition fits because those are the only results.

A size of 0 for every input fails, because the recursive call has to be strictly smaller.

```rattle
#[total]
pub fn solve(value: u8) -> u8
    ensures {
        (value < 10 → result ≡ 1)
        × (10 ≤ value → value < 100 → result ≡ 2)
        × (100 ≤ value → result ≡ 3)
    }
{
    if value < 10 { 1 } else { 1 + solve(value / 10) }
}

//@ proofs/Invariants.antt
from Prim.Native.Nat use ℕ

abbrev pub solve-size : ℕ → ℕ
solve-size value = value
```

## Prove what a vector contains
id: proved_vector
minutes: 10
summary: State every item of a result and prove the loop that builds it.
concepts: Vec, list append, ruleset

A contract can describe a whole vector. Here each reading above the limit is replaced by the limit. The specification builds the expected list, and the proof shows that the vector is equal to it, item by item and in order.

```rattle
#[total]
fn cap_all(readings: &[u8], limit: u8) -> Vec<u8>
    ensures { result ≡ specs.capped limit readings.now }
{
    let mut out = Vec::new();
    for &x in readings {
        out.push(if x > limit { limit } else { x });
    }
    out
}

#[unconfined]
fn main() {
    println!("{:?}", cap_all(&[4, 8, 6, 2], 6));
}

//@ specs/Lib.antt
from Prim.Native.Nat use min, ℕ
from std.List use List, [], ◌∷◌

abbrev pub capped : ℕ → List ℕ → List ℕ
capped _ [] = []
capped limit (x ∷ rest) = min x limit ∷ capped limit rest

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.given use cap_all-given
from Rattle.dock.specs use capped
from std.List use ◌++◌
from std.Path use ◌≡◌

abbrev pub cap_all {𝓁} : cap_all-given {𝓁, _}
cap_all = record {
  loop-x = λ now. now.out ++ capped now.limit now.x-iterator ≡ capped now.limit now.readings.now;
}

//@ proofs/Lib.antt
pub from Rattle.core.specs.Lemmas.Auto use auto
from std.List use append-nil, append_assoc

pub ruleset default_tactic = (auto, append-nil, append_assoc)
```

**Expected output**

```text
[4, 6, 6, 2]
```

**Step by step**

1. `++` joins two lists. The vector so far, followed by the expected output for the rest, is the full expected output.
2. `push` puts one item at the end of `out`. The same item leaves the front of the expected rest, so the joined list is unchanged.
3. At the end the rest is `[]`, and `out ++ []` is `out`.

| Left to visit | `out` | Expected rest |
|---|---|---|
| 4, 8, 6, 2 | `[]` | `[4, 6, 6, 2]` |
| 6, 2 | `[4, 6]` | `[6, 2]` |
| none | `[4, 6, 6, 2]` | `[]` |

The proof regroups joined lists, and the standard tactic doesn’t do that by itself. `proofs/Lib.antt` picks the tactic. It takes the usual rules, `auto`, and adds two facts from the library: `append-nil` says that `s ++ []` is `s`, and `append_assoc` says that the grouping of `++` doesn’t matter.

**Predict** · Would the contract still hold if the program built the vector backward and forgot to reverse it?

<details><summary>Show the reasoning</summary>

Only when the expected list reads the same in both directions. List equality includes order, so the proof for every input fails.

</details>

## Prove a filter
id: kept_readings
difficulty: medium
minutes: 12
summary: Keep the readings within a limit and prove that none is lost or reordered.
concepts: filter, Vec, loop invariant

Return the readings that are at most `limit`, in their original order and with duplicates. For `[4, 8, 6, 4]` and limit 6, return `[4, 6, 4]`.

Write the loop body and the invariant. `proofs/Lib.antt` already has the facts about joined lists.

### Hints
- Push `x` only when it belongs in the result.
- The vector so far, joined with the expected output for the rest, is the full expected output. Use `kept` where the lesson used `capped`.

### Starter
```rattle
#[total]
pub fn solve(readings: &[u8], limit: u8) -> Vec<u8>
    ensures { result ≡ specs.kept limit readings.now }
{
    let mut out = Vec::new();
    for &x in readings {
        out.push(x);
    }
    out
}

//@ specs/Lib.antt
from Prim.Native.Nat use ℕ
from native.Bool use leb
from std.Bool use cond
from std.List use List, [], ◌∷◌

abbrev pub kept : ℕ → List ℕ → List ℕ
kept _ [] = []
kept limit (x ∷ rest) = cond (leb x limit) (x ∷ kept limit rest) (kept limit rest)

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use kept
from std.List use ◌++◌
from std.Path use ◌≡◌

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-x = λ now. now.out ≡ now.out;
}

//@ proofs/Lib.antt
pub from Rattle.core.specs.Lemmas.Auto use auto
from std.List use append-nil, append_assoc

pub ruleset default_tactic = (auto, append-nil, append_assoc)
```

### Solution
```rattle
#[total]
pub fn solve(readings: &[u8], limit: u8) -> Vec<u8>
    ensures { result ≡ specs.kept limit readings.now }
{
    let mut out = Vec::new();
    for &x in readings {
        if x <= limit {
            out.push(x);
        }
    }
    out
}

//@ specs/Lib.antt
from Prim.Native.Nat use ℕ
from native.Bool use leb
from std.Bool use cond
from std.List use List, [], ◌∷◌

abbrev pub kept : ℕ → List ℕ → List ℕ
kept _ [] = []
kept limit (x ∷ rest) = cond (leb x limit) (x ∷ kept limit rest) (kept limit rest)

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use kept
from std.List use ◌++◌
from std.Path use ◌≡◌

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-x = λ now. now.out ++ kept now.limit now.x-iterator ≡ kept now.limit now.readings.now;
}

//@ proofs/Lib.antt
pub from Rattle.core.specs.Lemmas.Auto use auto
from std.List use append-nil, append_assoc

pub ruleset default_tactic = (auto, append-nil, append_assoc)
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(readings, limit):
    return [x for x in readings if x <= limit]

def cases():
    return [dict(zip(['readings', 'limit'], values)) for values in [
        ([4, 8, 6, 4], 6),
        ([], 5),
        ([9, 9], 3),
        ([0], 0),
        ([255, 254, 255], 254),
        ([1, 2, 3], 255),
        ([5, 1, 5, 2], 4),
    ]]

def build():
    return Problem(slug="kept_readings", title="Prove a filter", difficulty="medium",
                   summary="Keep the readings within a limit and prove that none is lost or reordered.", params=['readings', 'limit'],
                   reference=reference, functional_cases=cases)
```

### Editorial
The two branches match the two outcomes of `cond`. When `x` is kept, it moves from the front of the expected rest to the end of `out`. When it is dropped, `kept` skips it as well and `out` stays the same.

A test on examples could miss a filter that drops the last duplicate. The contract equates the whole list, so this proof can’t.

```rattle
#[total]
pub fn solve(readings: &[u8], limit: u8) -> Vec<u8>
    ensures { result ≡ specs.kept limit readings.now }
{
    let mut out = Vec::new();
    for &x in readings {
        if x <= limit {
            out.push(x);
        }
    }
    out
}

//@ specs/Lib.antt
from Prim.Native.Nat use ℕ
from native.Bool use leb
from std.Bool use cond
from std.List use List, [], ◌∷◌

abbrev pub kept : ℕ → List ℕ → List ℕ
kept _ [] = []
kept limit (x ∷ rest) = cond (leb x limit) (x ∷ kept limit rest) (kept limit rest)

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use kept
from std.List use ◌++◌
from std.Path use ◌≡◌

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-x = λ now. now.out ++ kept now.limit now.x-iterator ≡ kept now.limit now.readings.now;
}

//@ proofs/Lib.antt
pub from Rattle.core.specs.Lemmas.Auto use auto
from std.List use append-nil, append_assoc

pub ruleset default_tactic = (auto, append-nil, append_assoc)
```

## Give a loop the lemma it needs
id: countdown_lemma
minutes: 16
summary: Find the missing fact behind a failed loop goal and prove it once.
concepts: lemmas, measures, rule sets, reading goals

Your invariant is right, the code is right, and the checker still says no. Often one small fact is missing. This page shows how to find it.

The program counts the cans in a triangular stack, where row `n` holds `n` cans. `specs.triangle` defines the answer with the two shapes of a natural number: `zero`, and `suc n`, which is one more than `n`. No rows need no cans, and `suc n` rows need `suc n` cans more than `n` rows.

The definition peels off the largest row. The loop works from the bottom row up and peels off the row `left`.

```rattle
#[total]
fn cans(rows: u8) -> u8
    requires { specs.triangle rows < 256 }
    ensures { result ≡ specs.triangle rows }
{
    let mut sum = 0;
    let mut left = rows;
    while left > 0 {
        sum += left;
        left -= 1;
    }
    sum
}

#[unconfined]
fn main() {
    println!("{} {}", cans(9), cans(22));
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌+◌
from Prim.Native.Nat use zero, suc

abbrev pub triangle : ℕ → ℕ
triangle zero = 0
triangle (suc n) = suc n + triangle n

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌+◌, ◌≡◌
from Rattle.dock.crate.given use cans-given
from Rattle.dock.specs use triangle

abbrev pub cans {𝓁} : cans-given {𝓁, _}
cans = record {
  loop-left = λ now. now.sum + triangle now.left ≡ triangle now.args.rows;
  loop-left-measure = λ now. now.left;
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌-◌, ◌<◌, ◌≡◌
from Prim.Native.Nat use zero, suc
from std.Path use ap, sym
from Rattle.dock.specs use triangle
from Rattle.core.specs.Lemmas.Auto use auto

pub peel : (n : ℕ) → 0 < n → triangle n ≡ n + triangle (n - 1)
peel zero some = absurd omega
peel (suc n) some =
    let back : suc n - 1 ≡ n = omega in
    ap (λ m. suc n + triangle m) (sym back)

pub ruleset default_tactic = (auto, peel)
```

**Expected output**

```text
45 253
```

**Step by step**

1. Remove `peel` from the last line and run the program. Two goals stay open: the addition `sum + left` might overflow, and the invariant might not survive a pass.
2. Look at what the goals mention: `triangle left` before the pass and `triangle (left - 1)` after it. The definition speaks about `suc n` and `n`. The two forms mean the same, but nothing says so.
3. Write that sentence down as a lemma: for `n` above 0, `triangle n` is `n + triangle (n - 1)`.
4. Prove it by cases. For `zero` the assumption `0 < 0` is impossible, so `absurd` closes the case. For `suc n` the only work is that `suc n - 1` is `n`.

**Current and original values.** In an invariant, `now.left` is the variable’s value at the start of a pass, and `now.args.rows` is the argument as the caller passed it. Earlier invariants wrote an argument as `now.limit`, its current value. The two are equal as long as the body never assigns to that parameter.

**Two new words.** `ap f p` turns a proof of `a ≡ b` into a proof of `f a ≡ f b`. `sym p` turns `a ≡ b` around. In the last case the goal is `suc n + triangle n ≡ suc n + triangle (suc n - 1)`. The two sides differ only in the argument of `triangle`, so `f` is that expression with a gap in it: `λ m. suc n + triangle m`. `back` says that `suc n - 1` is `n`, and `sym back` turns it around, so that `n` is on the left as in the goal.

**A method for a stuck goal**

| Step | Ask |
|---|---|
| 1 | Is it true? Try the numbers that the message shows. If they can really happen, fix the code or the invariant |
| 2 | Which of my own definitions does the goal mention, and with which arguments? |
| 3 | What connects those arguments? Write it as a sentence for every `n` or every list |
| 4 | Prove the sentence alone, by cases, and add it to the rule set |

**Predict** · Would a loop that counts up, from row 1 to `rows`, need `peel` as well?

<details><summary>Show the reasoning</summary>

Not `peel`, but another one. The invariant `sum ≡ triangle row` survives a pass by the definition. The addition could still overflow, though, unless you know that `triangle` never decreases, so that `triangle (row + 1) ≤ triangle rows`. The direction of the loop decides which lemma you need.

</details>

## Prove a pyramid of boxes
id: pyramid_proof
difficulty: medium
minutes: 16
summary: Write an invariant, a measure and the lemma that a loop over squares needs.
concepts: invariants, measures, lemmas, squares

A pyramid has square layers. The top layer has 1 box, the next 4, then 9, and layer `k` has `k * k`. Return the number of boxes in `layers` layers. For 3 layers return 14.

The loop is ready and runs from the bottom layer to the top. Three parts of the proof are missing:

1. `loop-left` in `proofs/Invariants.antt`, the fact that every pass keeps.
2. `loop-left-measure`, a number that gets smaller on every pass.
3. The lemma `peel` in `proofs/Lib.antt`. Its statement is there, and the case for `suc n` isn’t.

### Hints
- What is `boxes` plus the pyramid that is still to be counted?
- The measure is the number of layers left, as in the lesson.
- In the case for `suc n`, only the argument of `pyramid` differs between the two sides. Which function do you pass to `ap`?

### Starter
```rattle
#[total]
pub fn solve(layers: u8) -> u8
    requires { specs.pyramid layers < 256 }
    ensures { result ≡ specs.pyramid layers }
{
    let mut boxes = 0;
    let mut left = layers;
    while left > 0 {
        boxes += left * left;
        left -= 1;
    }
    boxes
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌*◌
from Prim.Native.Nat use zero, suc

abbrev pub pyramid : ℕ → ℕ
pyramid zero = 0
pyramid (suc n) = suc n * suc n + pyramid n

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌+◌, ◌≡◌
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use pyramid

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-left = λ now. now.boxes ≡ now.boxes;
  loop-left-measure = λ now. 0;
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌*◌, ◌-◌, ◌<◌, ◌≡◌
from Prim.Native.Nat use zero, suc
from std.Path use ap, sym
from Rattle.dock.specs use pyramid
from Rattle.core.specs.Lemmas.Auto use auto

pub peel : (n : ℕ) → 0 < n → pyramid n ≡ n * n + pyramid (n - 1)
peel zero some = absurd omega
peel (suc n) some = ?

pub ruleset default_tactic = (auto, peel)
```

### Solution
```rattle
#[total]
pub fn solve(layers: u8) -> u8
    requires { specs.pyramid layers < 256 }
    ensures { result ≡ specs.pyramid layers }
{
    let mut boxes = 0;
    let mut left = layers;
    while left > 0 {
        boxes += left * left;
        left -= 1;
    }
    boxes
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌*◌
from Prim.Native.Nat use zero, suc

abbrev pub pyramid : ℕ → ℕ
pyramid zero = 0
pyramid (suc n) = suc n * suc n + pyramid n

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌+◌, ◌≡◌
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use pyramid

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-left = λ now. now.boxes + pyramid now.left ≡ pyramid now.args.layers;
  loop-left-measure = λ now. now.left;
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌*◌, ◌-◌, ◌<◌, ◌≡◌
from Prim.Native.Nat use zero, suc
from std.Path use ap, sym
from Rattle.dock.specs use pyramid
from Rattle.core.specs.Lemmas.Auto use auto

pub peel : (n : ℕ) → 0 < n → pyramid n ≡ n * n + pyramid (n - 1)
peel zero some = absurd omega
peel (suc n) some =
    let back : suc n - 1 ≡ n = omega in
    ap (λ m. suc n * suc n + pyramid m) (sym back)

pub ruleset default_tactic = (auto, peel)
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(layers):
    boxes = sum(k * k for k in range(layers + 1))
    if boxes > 255:
        raise ValueError("requires fewer than 256 boxes")
    return boxes

def cases():
    return [dict(zip(['layers'], values)) for values in [
        (3,),
        (0,),
        (1,),
        (2,),
        (5,),
        (8,),
    ]]

def build():
    return Problem(slug="pyramid_proof", title='Prove a pyramid of boxes', difficulty="medium",
                   summary='Write an invariant, a measure and the lemma that a loop over squares needs.',
                   params=['layers'], reference=reference, functional_cases=cases)
```

### Editorial
The invariant says “counted plus not yet counted is everything”. That pattern fits most loops that take a whole apart. At the end `left` is 0, the pyramid of 0 layers is 0, and the invariant becomes the promise.

`peel` does two jobs. It shows that the invariant survives a pass. It also shows that neither `left * left` nor the sum overflows, because both are part of a total below 256.

Eight layers give 204 boxes, and nine would give 285. The contract leaves that limit to the caller, and doesn’t name the number 8.

```rattle
#[total]
pub fn solve(layers: u8) -> u8
    requires { specs.pyramid layers < 256 }
    ensures { result ≡ specs.pyramid layers }
{
    let mut boxes = 0;
    let mut left = layers;
    while left > 0 {
        boxes += left * left;
        left -= 1;
    }
    boxes
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌*◌
from Prim.Native.Nat use zero, suc

abbrev pub pyramid : ℕ → ℕ
pyramid zero = 0
pyramid (suc n) = suc n * suc n + pyramid n

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌+◌, ◌≡◌
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use pyramid

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-left = λ now. now.boxes + pyramid now.left ≡ pyramid now.args.layers;
  loop-left-measure = λ now. now.left;
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌*◌, ◌-◌, ◌<◌, ◌≡◌
from Prim.Native.Nat use zero, suc
from std.Path use ap, sym
from Rattle.dock.specs use pyramid
from Rattle.core.specs.Lemmas.Auto use auto

pub peel : (n : ℕ) → 0 < n → pyramid n ≡ n * n + pyramid (n - 1)
peel zero some = absurd omega
peel (suc n) some =
    let back : suc n - 1 ≡ n = omega in
    ap (λ m. suc n * suc n + pyramid m) (sym back)

pub ruleset default_tactic = (auto, peel)
```

## Prove that a sort sorts
id: proved_sort
minutes: 20
summary: State what sorting means in two clauses and prove insertion sort against them.
concepts: sorting, permutation, lemmas, contracts

Sorting is the classic test of a contract. “The result is in order” isn’t enough, because an empty list is in order too. You need a second promise: no item is lost, added or changed. This lesson states both and proves a short sort, **insertion sort**, which puts each item into its place in a list that is already in order.

```rattle
#[total]
fn insert(sorted: &[u8], key: u8) -> Vec<u8>
    ensures { result ≡ specs.insert key sorted.now }
{
    let mut out = Vec::new();
    let mut placed = false;
    for &x in sorted {
        if !placed && key <= x {
            out.push(key);
            placed = true;
        }
        out.push(x);
    }
    if !placed {
        out.push(key);
    }
    out
}

#[total]
fn sort(data: &[u8]) -> Vec<u8>
    ensures ordered { specs.Ordered result }
    ensures same { (key : ℕ) → specs.count key result ≡ specs.count key data.now }
{
    let mut out = Vec::new();
    for &x in data {
        out = insert(&out, x);
    }
    out
}

#[unconfined]
fn main() {
    println!("{:?}", sort(&[5, 2, 9, 2]));
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌≤◌, ⊤
from native.Bool use leb, eqb
from std.Bool use cond, Bool, true, false
from std.List use List, [], ◌∷◌

abbrev pub count : ℕ → List ℕ → ℕ
count _ [] = 0
count key (x ∷ rest) = cond (eqb key x) 1 0 + count key rest

-- Every item is at least low, and the items rise from there
abbrev pub From : ℕ → List ℕ → Type 0
From _ [] = ⊤
From low (x ∷ rest) = (low ≤ x) × From x rest

abbrev pub Ordered : List ℕ → Type 0
Ordered xs = From 0 xs

abbrev pub insert : ℕ → List ℕ → List ℕ
insert key [] = key ∷ []
insert key (x ∷ rest) = cond (leb key x) (key ∷ x ∷ rest) (x ∷ insert key rest)

-- What is still to come: the key is written only if it has no place yet
abbrev pub left : Bool → ℕ → List ℕ → List ℕ
left true _ rest = rest
left false key rest = insert key rest

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌≡◌, false
from Rattle.dock.crate.given use insert-given, sort-given
from Rattle.dock.specs use count, left, Ordered
from std.List use ◌++◌

abbrev pub insert {𝓁} : insert-given {𝓁, _}
insert = record {
  loop-x = λ now. now.out ++ left now.placed now.key now.x-iterator
      ≡ left false now.key now.sorted.now;
}

abbrev pub sort {𝓁} : sort-given {𝓁, _}
sort = record {
  loop-x = λ now. Ordered now.out
      × ((key : ℕ) → count key now.out + count key now.x-iterator ≡ count key now.data.now);
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌≡◌, ◌+◌, ◌≤◌
from Rattle.dock.specs use count, From, insert
from native.Bool use eqb
from std.Bool use cond
from std.List use List, [], ◌∷◌, append-nil, append_assoc
from Rattle.core.specs.Lemmas.Auto use auto

pub insert-from : (low key : ℕ) (xs : List ℕ) → low ≤ key → From low xs → From low (insert key xs)
insert-from low key [] small rising = grind
insert-from low key (x ∷ rest) small rising = grind (insert-from x key rest)

pub insert-count : (key new : ℕ) (xs : List ℕ)
    → count key (insert new xs) ≡ cond (eqb key new) 1 0 + count key xs
insert-count key new [] = grind
insert-count key new (x ∷ rest) = grind (insert-count key new rest)

pub ruleset default_tactic = (auto, append-nil, append_assoc, insert-from, insert-count)
```

**Expected output**

```text
[2, 2, 5, 9]
```

**Step by step**

1. `Ordered` is a **predicate**, a definition that gives a claim (`Type`) and not a number. `From low xs` says that the first item is at least `low`, and that every later item is at least the one before it.
2. `count key xs` tells how often `key` occurs. The clause `same` says that every number occurs as often in the result as in the input. Together, the two clauses leave only one possible result.
3. `insert` promises to equal `specs.insert`, a short definition of the same step. `left` says what is still to be written: the rest with the key put into it, or only the rest once `placed` is true.
4. Two lemmas say what the definition does. `insert-from` keeps a list in order, and `insert-count` adds one to the count of the new item. Each goes through the list by induction.
5. The loop of `sort` needs both facts: `out` is in order, and the counts of `out` and of the items left add up to the counts of the input.

**Split the work.** The loop proof talks about variables such as `placed`, and the lemmas talk about lists. The definition `specs.insert` stands between them. You could try to prove the order directly in the loop, but then each invariant would have to carry all the facts at once. Most larger proofs in Rattle are split this way: the code equals a simple function, and lemmas say what the function does.

| Layer | What it knows |
|---|---|
| Contract | `Ordered` and `count`. Nothing about how the sort works |
| Definition | `insert` on lists. No variables or loops |
| Code | Variables, a vector and a loop |

The contract never names `specs.insert`. So you could replace the body with a faster sort, and no caller would notice.

**Predict** · Somebody replaces the clause `same` with “the result has as many items as the input”. Name a wrong result for `[5, 2]` that the contract would then accept.

<details><summary>Show the reasoning</summary>

`[0, 0]`, for example. It has two items and is in order. The length alone doesn’t say which items they are.

</details>

## Rank the scores and keep the ties
id: ranked_scores
difficulty: medium
minutes: 20
summary: Repair a sort that loses equal scores and prove that nothing is missing.
concepts: sorting, permutation, induction, lemmas

A leaderboard shows all scores of a round, the highest first. For `[5, 2, 9, 2]` it shows `[9, 5, 2, 2]`. Players complain that some of them vanish.

The contract has two parts: the result never rises, and every number occurs as often as in `scores`. The definition `insert` in `specs/Lib.antt` is right. A helper inside `solve` has a longer name in the proof files. The invariant of `insert` is called `solve-block-1-insert`, and it is right.

Three things are wrong or missing:

1. The body of `insert` drops a score that is already on the board. Repair it.
2. The loop of `solve` keeps only the order in its invariant. Add the fact about the counts.
3. `proofs/Lib.antt` proves that `insert` keeps the order. Write the lemma that says how `insert` changes a count, and add it to the rule set on the last line.

### Hints
- Two players with the same score need two places. Which line of the body skips the second one?
- For the invariant: for every `key`, its count on the board plus its count in the scores still to come is its count in all scores. Write it as `((key : ℕ) → ...)`, joined with `×`. The outer parentheses matter, since a `→` takes in everything to its right.
- The lemma: for every `key`, `score` and `xs`, `count key (insert score xs)` is 1 more than `count key xs` if `key` equals `score`, and the same otherwise. `cond (eqb key score) 1 0` is that 1 or 0.
- Prove it by induction, like the lemma above it. For the empty list, `grind` is enough. For `x ∷ rest`, give `grind` the same lemma for `rest`.

### Starter
```rattle
#[total]
pub fn solve(scores: &[u8]) -> Vec<u8>
    ensures {
        specs.Falling result
        × ((key : ℕ) → specs.count key result ≡ specs.count key scores.now)
    }
{
    #[total]
    fn insert(board: &[u8], score: u8) -> Vec<u8>
        ensures { result ≡ specs.insert score board.now }
    {
        let mut out = Vec::new();
        let mut placed = false;
        for &x in board {
            if !placed && score >= x {
                if score > x {
                    out.push(score);
                }
                placed = true;
            }
            out.push(x);
        }
        if !placed {
            out.push(score);
        }
        out
    }

    let mut board = Vec::new();
    for &x in scores {
        board = insert(&board, x);
    }
    board
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌≤◌, ⊤
from native.Bool use leb, eqb
from std.Bool use cond, Bool, true, false
from std.List use List, [], ◌∷◌

abbrev pub count : ℕ → List ℕ → ℕ
count _ [] = 0
count key (x ∷ rest) = cond (eqb key x) 1 0 + count key rest

abbrev pub Under : ℕ → List ℕ → Type 0
Under _ [] = ⊤
Under high (x ∷ rest) = (x ≤ high) × Under x rest

abbrev pub Falling : List ℕ → Type 0
Falling scores = Under 255 scores

abbrev pub insert : ℕ → List ℕ → List ℕ
insert score [] = score ∷ []
insert score (x ∷ rest) = cond (leb x score) (score ∷ x ∷ rest) (x ∷ insert score rest)

abbrev pub to_come : Bool → ℕ → List ℕ → List ℕ
to_come true _ rest = rest
to_come false score rest = insert score rest

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌≡◌, false
from Rattle.dock.crate.given use solve-given, solve-block-1-insert-given
from Rattle.dock.specs use count, to_come, Falling
from std.List use ◌++◌

abbrev pub solve-block-1-insert {𝓁} : solve-block-1-insert-given {𝓁, _}
solve-block-1-insert = record {
  loop-x = λ now. now.out ++ to_come now.placed now.score now.x-iterator
      ≡ to_come false now.score now.board.now;
}

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-x = λ now. Falling now.board;
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌≡◌, ◌+◌, ◌≤◌
from Rattle.dock.specs use count, Under, insert
from native.Bool use eqb
from std.Bool use cond
from std.List use List, [], ◌∷◌, append-nil, append_assoc
from Rattle.core.specs.Lemmas.Auto use auto

pub insert-under : (high score : ℕ) (xs : List ℕ)
    → score ≤ high → Under high xs → Under high (insert score xs)
insert-under high score [] small falling = grind
insert-under high score (x ∷ rest) small falling = grind (insert-under x score rest)

-- Your lemma about count and insert goes here

pub ruleset default_tactic = (auto, append-nil, append_assoc, insert-under)
```

### Solution
```rattle
#[total]
pub fn solve(scores: &[u8]) -> Vec<u8>
    ensures {
        specs.Falling result
        × ((key : ℕ) → specs.count key result ≡ specs.count key scores.now)
    }
{
    #[total]
    fn insert(board: &[u8], score: u8) -> Vec<u8>
        ensures { result ≡ specs.insert score board.now }
    {
        let mut out = Vec::new();
        let mut placed = false;
        for &x in board {
            if !placed && score >= x {
                out.push(score);
                placed = true;
            }
            out.push(x);
        }
        if !placed {
            out.push(score);
        }
        out
    }

    let mut board = Vec::new();
    for &x in scores {
        board = insert(&board, x);
    }
    board
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌≤◌, ⊤
from native.Bool use leb, eqb
from std.Bool use cond, Bool, true, false
from std.List use List, [], ◌∷◌

abbrev pub count : ℕ → List ℕ → ℕ
count _ [] = 0
count key (x ∷ rest) = cond (eqb key x) 1 0 + count key rest

abbrev pub Under : ℕ → List ℕ → Type 0
Under _ [] = ⊤
Under high (x ∷ rest) = (x ≤ high) × Under x rest

abbrev pub Falling : List ℕ → Type 0
Falling scores = Under 255 scores

abbrev pub insert : ℕ → List ℕ → List ℕ
insert score [] = score ∷ []
insert score (x ∷ rest) = cond (leb x score) (score ∷ x ∷ rest) (x ∷ insert score rest)

abbrev pub to_come : Bool → ℕ → List ℕ → List ℕ
to_come true _ rest = rest
to_come false score rest = insert score rest

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌≡◌, false
from Rattle.dock.crate.given use solve-given, solve-block-1-insert-given
from Rattle.dock.specs use count, to_come, Falling
from std.List use ◌++◌

abbrev pub solve-block-1-insert {𝓁} : solve-block-1-insert-given {𝓁, _}
solve-block-1-insert = record {
  loop-x = λ now. now.out ++ to_come now.placed now.score now.x-iterator
      ≡ to_come false now.score now.board.now;
}

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-x = λ now. Falling now.board
      × ((key : ℕ) → count key now.board + count key now.x-iterator ≡ count key now.scores.now);
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌≡◌, ◌+◌, ◌≤◌
from Rattle.dock.specs use count, Under, insert
from native.Bool use eqb
from std.Bool use cond
from std.List use List, [], ◌∷◌, append-nil, append_assoc
from Rattle.core.specs.Lemmas.Auto use auto

pub insert-under : (high score : ℕ) (xs : List ℕ)
    → score ≤ high → Under high xs → Under high (insert score xs)
insert-under high score [] small falling = grind
insert-under high score (x ∷ rest) small falling = grind (insert-under x score rest)

pub insert-count : (key score : ℕ) (xs : List ℕ)
    → count key (insert score xs) ≡ cond (eqb key score) 1 0 + count key xs
insert-count key score [] = grind
insert-count key score (x ∷ rest) = grind (insert-count key score rest)

pub ruleset default_tactic = (auto, append-nil, append_assoc, insert-under, insert-count)
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(scores):
    return sorted(scores, reverse=True)

def cases():
    return [dict(zip(['scores'], values)) for values in [
        ([5, 2, 9, 2],),
        ([],),
        ([7],),
        ([3, 3, 3],),
        ([1, 2, 3, 4],),
        ([4, 3, 2, 1],),
        ([255, 0, 255, 0],),
        ([10, 10, 9, 11, 10],),
    ]]

def build():
    return Problem(slug="ranked_scores", title='Rank the scores and keep the ties', difficulty="medium",
                   summary='Repair a sort that loses equal scores and prove that nothing is missing.',
                   params=['scores'], reference=reference, functional_cases=cases)
```

### Editorial
The checker finds the lost tie in the loop of `insert`, because the body no longer matches `specs.insert`. Once the body is right, the order follows from the first lemma, and the counts from yours.

The lemma has to speak about every `key`, and not only about the score that is put in. The contract also promises that all the other scores keep their number, and a lemma about `score` alone says nothing about them.

A sort that keeps the order of equal items is called **stable**. That matters if each score carries a name. Neither the counts nor the order in this contract would say so. It would need a third clause.

```rattle
#[total]
pub fn solve(scores: &[u8]) -> Vec<u8>
    ensures {
        specs.Falling result
        × ((key : ℕ) → specs.count key result ≡ specs.count key scores.now)
    }
{
    #[total]
    fn insert(board: &[u8], score: u8) -> Vec<u8>
        ensures { result ≡ specs.insert score board.now }
    {
        let mut out = Vec::new();
        let mut placed = false;
        for &x in board {
            if !placed && score >= x {
                out.push(score);
                placed = true;
            }
            out.push(x);
        }
        if !placed {
            out.push(score);
        }
        out
    }

    let mut board = Vec::new();
    for &x in scores {
        board = insert(&board, x);
    }
    board
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌≤◌, ⊤
from native.Bool use leb, eqb
from std.Bool use cond, Bool, true, false
from std.List use List, [], ◌∷◌

abbrev pub count : ℕ → List ℕ → ℕ
count _ [] = 0
count key (x ∷ rest) = cond (eqb key x) 1 0 + count key rest

abbrev pub Under : ℕ → List ℕ → Type 0
Under _ [] = ⊤
Under high (x ∷ rest) = (x ≤ high) × Under x rest

abbrev pub Falling : List ℕ → Type 0
Falling scores = Under 255 scores

abbrev pub insert : ℕ → List ℕ → List ℕ
insert score [] = score ∷ []
insert score (x ∷ rest) = cond (leb x score) (score ∷ x ∷ rest) (x ∷ insert score rest)

abbrev pub to_come : Bool → ℕ → List ℕ → List ℕ
to_come true _ rest = rest
to_come false score rest = insert score rest

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌≡◌, false
from Rattle.dock.crate.given use solve-given, solve-block-1-insert-given
from Rattle.dock.specs use count, to_come, Falling
from std.List use ◌++◌

abbrev pub solve-block-1-insert {𝓁} : solve-block-1-insert-given {𝓁, _}
solve-block-1-insert = record {
  loop-x = λ now. now.out ++ to_come now.placed now.score now.x-iterator
      ≡ to_come false now.score now.board.now;
}

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-x = λ now. Falling now.board
      × ((key : ℕ) → count key now.board + count key now.x-iterator ≡ count key now.scores.now);
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌≡◌, ◌+◌, ◌≤◌
from Rattle.dock.specs use count, Under, insert
from native.Bool use eqb
from std.Bool use cond
from std.List use List, [], ◌∷◌, append-nil, append_assoc
from Rattle.core.specs.Lemmas.Auto use auto

pub insert-under : (high score : ℕ) (xs : List ℕ)
    → score ≤ high → Under high xs → Under high (insert score xs)
insert-under high score [] small falling = grind
insert-under high score (x ∷ rest) small falling = grind (insert-under x score rest)

pub insert-count : (key score : ℕ) (xs : List ℕ)
    → count key (insert score xs) ≡ cond (eqb key score) 1 0 + count key xs
insert-count key score [] = grind
insert-count key score (x ∷ rest) = grind (insert-count key score rest)

pub ruleset default_tactic = (auto, append-nil, append_assoc, insert-under, insert-count)
```

## Prove arithmetic that wraps around
id: remainder_law
minutes: 14
summary: Compare a small register with the true sum by using remainders.
concepts: modular arithmetic, checksum, wrapping addition, loop invariant

A checksum is a small number that travels with a message, so that the receiver can notice damage. The simplest one adds all bytes and keeps only the last eight bits. Here the overflow isn’t a mistake. It is part of the definition, and the contract has to say what it means.

```rattle
#[total]
fn checksum(data: &[u8]) -> u8
    ensures { result ≡ specs.total data.now % 256 }
{
    let mut sum = 0u8;
    for &x in data {
        sum = sum.wrapping_add(x);
    }
    sum
}

#[unconfined]
fn main() {
    println!("{}", checksum(&[200, 100, 50]));
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌+◌
from std.List use List, [], ◌∷◌

abbrev pub total : List ℕ → ℕ
total [] = 0
total (x ∷ rest) = x + total rest

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌, ◌+◌, ◌%◌
from Rattle.dock.crate.given use checksum-given
from Rattle.dock.specs use total

abbrev pub checksum {𝓁} : checksum-given {𝓁, _}
checksum = record {
  loop-x = λ now. (now.sum + total now.x-iterator) % 256 ≡ total now.data.now % 256;
}
```

**Expected output**

```text
94
```

**Step by step**

1. `total` is the true sum, which has no upper limit. The contract says that the result is its **remainder** after dividing by 256.
2. `wrapping_add` never fails. Its own contract says that it returns the sum modulo 256.
3. The invariant compares remainders, not numbers: `sum` plus the total of the rest has the same remainder as the total of everything. The two numbers themselves differ as soon as the register has wrapped around.
4. In the example, 200 + 100 + 50 is 350, and 350 − 256 is 94.

**The law behind it.** You may take the remainder at any time without changing the final remainder: `(a % m + b) % m` equals `(a + b) % m`. The same holds for multiplication. That is why a program with a small register can compute a fact about a number that would never fit into it. Many checksums, check digits and simple hashes rest on this law.

| To prove | Does the tactic manage it? |
|---|---|
| `(a % 256 + b) % 256 ≡ (a + b) % 256` | Yes, since 256 is a fixed number |
| The same with a variable `m` | Not by itself, it needs a lemma |
| The same below a recursive function | No, it needs a lemma by induction that carries the remainder through |

The exercise is a case of the last row.

**Predict** · Two bytes of a message are swapped on the way. Does this checksum notice?

<details><summary>Show the reasoning</summary>

No. The sum doesn’t depend on the order. The proof says that the program computes the checksum as defined. It doesn’t say that the definition finds every kind of damage.

</details>

**Chapter check** · A loop repeats `n = n / 2` while `n > 0`. Which measure proves that it ends?

- `now.n`
- `255 - now.n`
- The number of passes so far

<details><summary>Check your answer</summary>

`now.n`. Half of a positive number is smaller than the number. The other two grow from pass to pass, and a measure has to shrink.

</details>

## Check a bank account number
id: long_remainder
difficulty: hard
minutes: 30
summary: Compute the remainder of a number with any number of digits, and prove it with a lemma.
concepts: modular arithmetic, induction, lemmas, loop invariant

International bank account numbers carry two check digits. To test them, a program turns the account number into one long decimal number and divides it by 97. That number often has more than 20 digits, too many for a `u64`. So the program reads one digit after the other and keeps only the remainder.

`solve` gets the digits, the most significant first, and returns the remainder of the whole number after division by 97. For the digits 1, 0, 0 the number is 100 and the result is 3.

The body is right. Two parts of the proof are missing:

1. The loop invariant.
2. The second case of the lemma `same-rest`: if two first parts have the same remainder, then the numbers have the same remainder after any further digits.

`number first digits` is the number that you get by writing `digits` after `first`.

### Hints
- The invariant looks ahead: continuing from `now.rest` with the digits left gives the same remainder as the whole number. Compare remainders, not numbers. Add that `now.rest` is less than 97.
- In the lemma, both numbers take the same step: `a` becomes `a * 10 + digit`, and `b` becomes `b * 10 + digit`. First prove that these two have the same remainder. `omega same` does that.
- Give that fact a name with `let step : ... = omega same in`. Then call `same-rest` for the shorter list with the two new first parts and `step`.

### Starter
```rattle
#[total]
pub fn solve(digits: &[u8]) -> u8
    requires { specs.Digits digits.now }
    ensures { result ≡ specs.number 0 digits.now % 97 }
{
    let mut rest = 0u8;
    for &digit in digits {
        rest = ((rest as u16 * 10 + digit as u16) % 97) as u8;
    }
    rest
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌*◌, ◌≤◌, ⊤
from std.List use List, [], ◌∷◌

abbrev pub Digits : List ℕ → Type 0
Digits [] = ⊤
Digits (x ∷ rest) = (x ≤ 9) × Digits rest

-- The number that the digits write, after a first part
abbrev pub number : ℕ → List ℕ → ℕ
number first [] = first
number first (digit ∷ rest) = number (first * 10 + digit) rest

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌, ◌%◌, ◌<◌
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use number

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-digit = λ now. now.rest ≡ now.rest;
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌≡◌, ◌%◌, ◌+◌, ◌*◌
from std.List use List, [], ◌∷◌
from Rattle.dock.specs use number
from Rattle.core.specs.Lemmas.Auto use auto

-- Two first parts with the same remainder lead to the same remainder
pub same-rest : (a b : ℕ) (digits : List ℕ) → a % 97 ≡ b % 97 → number a digits % 97 ≡ number b digits % 97
same-rest a b [] same = same
same-rest a b (digit ∷ rest) same = ?

pub reduce : (a digit : ℕ) (rest : List ℕ)
    → number ((a * 10 + digit) % 97) rest % 97 ≡ number (a * 10 + digit) rest % 97
reduce a digit rest = same-rest ((a * 10 + digit) % 97) (a * 10 + digit) rest omega

pub ruleset default_tactic = (auto, reduce)
```

### Solution
```rattle
#[total]
pub fn solve(digits: &[u8]) -> u8
    requires { specs.Digits digits.now }
    ensures { result ≡ specs.number 0 digits.now % 97 }
{
    let mut rest = 0u8;
    for &digit in digits {
        rest = ((rest as u16 * 10 + digit as u16) % 97) as u8;
    }
    rest
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌*◌, ◌≤◌, ⊤
from std.List use List, [], ◌∷◌

abbrev pub Digits : List ℕ → Type 0
Digits [] = ⊤
Digits (x ∷ rest) = (x ≤ 9) × Digits rest

-- The number that the digits write, after a first part
abbrev pub number : ℕ → List ℕ → ℕ
number first [] = first
number first (digit ∷ rest) = number (first * 10 + digit) rest

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌, ◌%◌, ◌<◌
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use number

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-digit = λ now. (now.rest < 97)
      × (number now.rest now.digit-iterator % 97 ≡ number 0 now.digits.now % 97);
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌≡◌, ◌%◌, ◌+◌, ◌*◌
from std.List use List, [], ◌∷◌
from Rattle.dock.specs use number
from Rattle.core.specs.Lemmas.Auto use auto

-- Two first parts with the same remainder lead to the same remainder
pub same-rest : (a b : ℕ) (digits : List ℕ) → a % 97 ≡ b % 97 → number a digits % 97 ≡ number b digits % 97
same-rest a b [] same = same
same-rest a b (digit ∷ rest) same =
    let step : (a * 10 + digit) % 97 ≡ (b * 10 + digit) % 97 = omega same in
    same-rest (a * 10 + digit) (b * 10 + digit) rest step

pub reduce : (a digit : ℕ) (rest : List ℕ)
    → number ((a * 10 + digit) % 97) rest % 97 ≡ number (a * 10 + digit) rest % 97
reduce a digit rest = same-rest ((a * 10 + digit) % 97) (a * 10 + digit) rest omega

pub ruleset default_tactic = (auto, reduce)
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(digits):
    if any(d > 9 for d in digits):
        raise ValueError("requires decimal digits")
    return int("0" + "".join(map(str, digits))) % 97

def cases():
    return [dict(zip(['digits'], values)) for values in [
        ([1, 0, 0],),
        ([],),
        ([9, 7],),
        ([9, 6],),
        ([0, 0, 5],),
        ([3, 2, 1, 4, 2, 8, 2, 9, 1, 2, 3, 4, 5, 6, 9, 8, 7, 6, 5, 4, 3, 2, 1, 6, 1, 1, 8, 2],),
        ([9] * 60,),
        ([1] + [0] * 96,),
    ]]

def build():
    return Problem(slug="long_remainder", title='Check a bank account number', difficulty="hard",
                   summary='Compute the remainder of a number with any number of digits, and prove it with a lemma.',
                   params=['digits'], reference=reference, functional_cases=cases)
```

### Editorial
`number` never sees a small register, and the loop never sees the long number. `same-rest` connects them: replacing the first part by its remainder changes nothing in the end.

The lemma speaks about **any** two first parts. A lemma about only `a` and `a % 97` is awkward to prove. After one more digit the two parts no longer have that form, so you would need the induction hypothesis twice. The general claim needs it once. Making a claim more general so that the induction goes through is one of the most useful moves in proofs. `reduce` then uses the general lemma for the one case that the loop needs.

A valid international account number gives 1. The sixth test case is one, after the usual step of moving the first four characters to the end and writing letters as numbers.

```rattle
#[total]
pub fn solve(digits: &[u8]) -> u8
    requires { specs.Digits digits.now }
    ensures { result ≡ specs.number 0 digits.now % 97 }
{
    let mut rest = 0u8;
    for &digit in digits {
        rest = ((rest as u16 * 10 + digit as u16) % 97) as u8;
    }
    rest
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌*◌, ◌≤◌, ⊤
from std.List use List, [], ◌∷◌

abbrev pub Digits : List ℕ → Type 0
Digits [] = ⊤
Digits (x ∷ rest) = (x ≤ 9) × Digits rest

-- The number that the digits write, after a first part
abbrev pub number : ℕ → List ℕ → ℕ
number first [] = first
number first (digit ∷ rest) = number (first * 10 + digit) rest

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌, ◌%◌, ◌<◌
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use number

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-digit = λ now. (now.rest < 97)
      × (number now.rest now.digit-iterator % 97 ≡ number 0 now.digits.now % 97);
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌≡◌, ◌%◌, ◌+◌, ◌*◌
from std.List use List, [], ◌∷◌
from Rattle.dock.specs use number
from Rattle.core.specs.Lemmas.Auto use auto

-- Two first parts with the same remainder lead to the same remainder
pub same-rest : (a b : ℕ) (digits : List ℕ) → a % 97 ≡ b % 97 → number a digits % 97 ≡ number b digits % 97
same-rest a b [] same = same
same-rest a b (digit ∷ rest) same =
    let step : (a * 10 + digit) % 97 ≡ (b * 10 + digit) % 97 = omega same in
    same-rest (a * 10 + digit) (b * 10 + digit) rest step

pub reduce : (a digit : ℕ) (rest : List ℕ)
    → number ((a * 10 + digit) % 97) rest % 97 ≡ number (a * 10 + digit) rest % 97
reduce a digit rest = same-rest ((a * 10 + digit) % 97) (a * 10 + digit) rest omega

pub ruleset default_tactic = (auto, reduce)
```

# 14 · Invariants and models
Give a type a rule and a meaning, keep a rule across calls, hide a clever data structure behind a simple list, and prove that a program follows a table.

## Give a struct a rule it can’t break
id: type_invariant
minutes: 10
summary: Attach a fact to a type so that every method can rely on it.
concepts: ghost field, type invariant, model

A function that subtracts `used` from `size` needs `used ≤ size` in its `requires` clause, and so does the next one. Move the rule into the type. A `ghost` field states a fact about the other fields. It exists only in proofs and takes no memory.

```rattle
#[derive(Drop)]
struct Bin {
    used: u8,
    size: u8,
    ghost fits: { used ≤ size },
}

impl Bin {
    #[total]
    fn room(&self) -> u8
        ensures { result + self.now.used ≡ self.now.size }
    {
        self.size - self.used
    }

    #[total]
    fn add(&mut self, count: u8) -> u8
        ensures { (self.new.size ≡ self.old.size) × (self.new.used + result ≡ self.old.used + count) }
    {
        let room = self.size - self.used;
        let taken = if count < room { count } else { room };
        self.used += taken;
        count - taken
    }
}

#[unconfined]
fn main() {
    let mut bin = Bin { used: 3, size: 10 };
    let refused = bin.add(9);
    println!("{} {}", refused, bin.room());
}
```

**Expected output**

```text
2 0
```

**Step by step**

1. Creating a `Bin` has to prove the rule. `3 ≤ 10` holds, so the checker accepts the value.
2. `room` subtracts without a `requires` clause. Any function that receives a `Bin` may use `used ≤ size`.
3. `add` changes `used`, so it has to prove the rule again. It takes only what fits, and returns the 2 crates that don’t.

Compare the two places for a rule:

| Where the rule is | Who proves it | Who may use it |
|---|---|---|
| `requires` on a function | Every caller of that function | That function’s body |
| `ghost` field on a type | Code that creates or changes a value | Every function that receives a value |

A rule in the type can’t be forgotten in a new method. Try `Bin { used: 11, size: 10 }`: the program is rejected before it runs.

**Predict** · A new method does `self.size -= 1` with no test. Which goals fail?

<details><summary>Show the reasoning</summary>

There are two. `size` may be 0, so the subtraction can go below zero. If the bin is full, the smaller size also breaks `used ≤ size`.

</details>

## Protect a bin with a type invariant
id: bin_invariant
difficulty: hard
minutes: 16
summary: Add the missing rule to a struct and prove two deliveries through its method.
concepts: ghost field, method contract, min

Two deliveries arrive at a bin with room for `size` crates. Return how many crates the bin holds afterward. Crates that don’t fit are turned away.

The starter’s `add` doesn’t pass the checker. Give `Bin` a ghost field with the rule that is missing, then add only as many crates as fit. For size 9 and deliveries of 4 and 200, return 9.

Keep the call to `add` for both deliveries, and strengthen its `ensures` clause. The checker sees only that clause when it proves `solve`.

### Hints
- Why is `self.size - self.used` safe? Write that reason as `ghost fits: { ... },` in the struct.
- Compute the room, then add either `count` or the room.
- The clause of `add` needs two facts joined with `×`: the size stays the same, and the new `used` is a minimum. Write old and new fields as `self.old.used` and `self.new.used`.

### Starter
```rattle
#[total]
pub fn solve(size: u8, first: u8, second: u8) -> u8
    ensures { result ≡ min size (first + second) }
{
    #[derive(Drop)]
    struct Bin {
        used: u8,
        size: u8,
    }

    impl Bin {
        #[total]
        fn add(&mut self, count: u8)
            ensures {
                self.new.size ≡ self.old.size
            }
        {
            let room = self.size - self.used;
            self.used += room;
        }
    }

    let mut bin = Bin { used: 0, size };
    bin.add(first);
    bin.add(second);
    bin.used
}
```

### Solution
```rattle
#[total]
pub fn solve(size: u8, first: u8, second: u8) -> u8
    ensures { result ≡ min size (first + second) }
{
    #[derive(Drop)]
    struct Bin {
        used: u8,
        size: u8,
        ghost fits: { used ≤ size },
    }

    impl Bin {
        #[total]
        fn add(&mut self, count: u8)
            ensures {
                (self.new.size ≡ self.old.size)
                × (self.new.used ≡ min self.old.size (self.old.used + count))
            }
        {
            let room = self.size - self.used;
            self.used += if count < room { count } else { room };
        }
    }

    let mut bin = Bin { used: 0, size };
    bin.add(first);
    bin.add(second);
    bin.used
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(size, first, second):
    return min(size, first + second)

def cases():
    return [dict(zip(['size', 'first', 'second'], values)) for values in [
        (9, 4, 200),
        (9, 4, 5),
        (9, 4, 4),
        (0, 1, 1),
        (255, 255, 255),
        (255, 200, 55),
        (10, 0, 0),
        (3, 3, 1),
    ]]

def build():
    return Problem(slug="bin_invariant", title="Protect a bin with a type invariant", difficulty="hard",
                   summary="Add the missing rule to a struct and prove two deliveries through its method.", params=['size', 'first', 'second'],
                   reference=reference, functional_cases=cases)
```

### Editorial
The ghost field makes the subtraction safe in every method. `add` proves the field again, because it never adds more than the room.

`solve` knows nothing about the body of `add`. After the first call `used` is `min size first`, and after the second `min size (min size first + second)`. That equals `min size (first + second)`: once the bin is full, both sides are `size`. If the clause of `add` leaves out the size, the second step can’t be proved, since the bin might have shrunk.

```rattle
#[total]
pub fn solve(size: u8, first: u8, second: u8) -> u8
    ensures { result ≡ min size (first + second) }
{
    #[derive(Drop)]
    struct Bin {
        used: u8,
        size: u8,
        ghost fits: { used ≤ size },
    }

    impl Bin {
        #[total]
        fn add(&mut self, count: u8)
            ensures {
                (self.new.size ≡ self.old.size)
                × (self.new.used ≡ min self.old.size (self.old.used + count))
            }
        {
            let room = self.size - self.used;
            self.used += if count < room { count } else { room };
        }
    }

    let mut bin = Bin { used: 0, size };
    bin.add(first);
    bin.add(second);
    bin.used
}
```

## Write the policy before the update
id: admission_policy
minutes: 6
summary: Turn a loading policy into a precise postcondition and a safety argument.
concepts: specification, invariants, proof goals

The dock can have fewer than 255 slots. For each offer, accept as many crates as fit, report the accepted count and update the inventory.

Start with the invariant `used ≤ capacity`. A caller establishes it for the first call. To make another call, show it still holds afterward.

1. Let `room = capacity - used`. The invariant justifies the subtraction.
2. Choose `accepted = min offered room`. This is the policy. A function that always refuses every crate would preserve safety but violate the policy.
3. Because `accepted ≤ room`, the sum `used + accepted` is bounded by `capacity`, which fits in a byte.
4. Record the sum, return the accepted count and keep the invariant for the next offer.

**Trace two calls.** Capacity is 10 and initial use is 6. Offers of 3 then 5 return 3 then 1. The stored counts are 9 then 10. A third offer cannot change the count.

```rattle
#[unconfined]
fn main() {
    let mut used = 6u8;
    let capacity = 10u8;
    let first = 3u8.min(capacity - used);
    used = used + first;
    let second = 5u8.min(capacity - used);
    used = used + second;
    println!("{} {} {}", first, second, used);
}
```

**Expected output**

```text
3 1 10
```

**Step by step**

1. Begin with six occupied slots and a capacity of ten. The first offer is 3 and there is room for 4.
2. Accept the three crates. The next calculation reads the updated stock of 9, so it accepts only one of the next five.
3. Print both receipts and the final stock. The new total equals the old stock plus both accepted quantities.

In `Bin` this bound was a `ghost` field. The next exercise has no struct. The count is a borrowed byte, so the bound goes into `requires` as `used.old ≤ capacity`, and the `ensures` clause must let the caller prove it again for the next call.

**Predict** · Start with 10 occupied slots. What receipts and final stock will the program print?

<details><summary>Show the reasoning</summary>

The program prints `0 0 10`. The first offer finds no free slots. Its receipt is zero, so the second offer faces the same full dock.

</details>

**Quick check** · A proposed contract only demands `used.new ≤ capacity` and `used.new ≡ used.old + result`. Which implementation passes these two requirements for every valid input but violates the policy?

- Return 0 and leave the inventory unchanged.
- Return the offer and always add the whole offer.
- Update the inventory by one but return zero.

<details><summary>Check your answer</summary>

With 6 of 10 slots occupied and an offer of 3, refusing all three keeps both weak clauses true. Requiring the minimum of the offer and the available space excludes this counterexample.

</details>

## Project · Admit a batch and issue a receipt
id: admit_batch
summary: Update the borrowed count and report the largest batch that fits.
difficulty: easy
minutes: 8
concepts: invariants, contracts, bounded updates

Implement one admission decision. The caller lends the occupied count, supplies capacity and offers a batch. Return the number accepted. Update the borrowed byte by exactly the accepted amount. The caller guarantees the starting count is valid.

The tests show `[accepted, final use]`. With `(used, capacity, offered) = (6, 10, 8)`, expect `[4, 10]`. With `(250, 254, 255)`, expect `[4, 254]`. Test a full dock and a zero offer too. Can you justify both arithmetic operations without computing an overflowing sum?

### Hints
- Compute the available space from the original use. Decide which of the two counts limits the transfer.
- Add only the accepted amount. Use a local for the receipt so that the write cannot change it.

### Starter
```rattle
#[total]
pub fn solve(used: &mut u8, capacity: u8, offered: u8) -> u8
    requires { used.old ≤ capacity }
    ensures { (result ≡ min offered (capacity - used.old)) × (used.new ≡ used.old + result) }
{
    0
}
```

### Solution
```rattle
#[total]
pub fn solve(used: &mut u8, capacity: u8, offered: u8) -> u8
    requires { used.old ≤ capacity }
    ensures { (result ≡ min offered (capacity - used.old)) × (used.new ≡ used.old + result) }
{
    let room = capacity - *used;
    let accepted = offered.min(room);
    *used = *used + accepted;
    accepted
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(used, capacity, offered):
    if not (used <= capacity):
        raise ValueError("requires used.old ≤ capacity")
    return [min(offered, capacity - used), min(capacity, used + offered)]

def cases():
    return [dict(zip(['used', 'capacity', 'offered'], values)) for values in [
        (6, 10, 8), (6, 10, 3), (9, 10, 5), (10, 10, 1), (0, 0, 255),
        (250, 254, 255), (255, 255, 255), (0, 255, 255), (30, 40, 0),
        (100, 200, 100), (20, 255, 234), (127, 255, 129), (254, 255, 1),
    ]]

def build():
    return Problem(slug="admit_batch", title="Project · Admit a batch and issue a receipt", difficulty="easy",
                   summary="invariants, contracts, bounded updates", params=['used', 'capacity', 'offered'], reference=reference, functional_cases=cases)
```

### Editorial
The subtraction is safe by the precondition. The minimum of the offer and room is at most the remaining capacity. That bounds the final sum by capacity and hence by 255. The two clauses specify maximal acceptance and conservation. Since the new use still fits, it is a valid starting state for the next call.

```rattle
#[total]
pub fn solve(used: &mut u8, capacity: u8, offered: u8) -> u8
    requires { used.old ≤ capacity }
    ensures { (result ≡ min offered (capacity - used.old)) × (used.new ≡ used.old + result) }
{
    let room = capacity - *used;
    let accepted = offered.min(room);
    *used = *used + accepted;
    accepted
}
```

## Use the balance at each step
id: sequential_updates
minutes: 6
summary: Recompute free space after a dispatch before accepting another delivery.
concepts: state transitions, conservation, capacity

Four crates leave the dock before a delivery arrives. How much space is there for the delivery? A value computed before the dispatch still holds the old answer, so subtract again.

```rattle
#[unconfined]
fn main() {
    let capacity = 12u8;
    let mut used = 10u8;
    let before = capacity - used;
    used = used - 4;
    let after = capacity - used;
    println!("{} {} {}", before, used, after);
}
```

**Expected output**

```text
2 6 6
```

**Step by step**

1. Start with 10 of 12 slots occupied. Only 2 slots are free.
2. Shipping 4 reduces the occupied count to 6.
3. Subtract the current count from capacity. Now 6 slots are free.

**Predict** · If 5 crates arrive now, how many can the dock accept?

<details><summary>Show the reasoning</summary>

All 5 fit and the new count is 11. Using the earlier free space would admit only 2.

</details>

## Project · Dispatch and refill in one call
id: dock_shift
summary: Combine shipment and admission while preserving the capacity bound.
difficulty: medium
minutes: 12
concepts: API design, invariants, conservation, composition

The morning shift must ship an exact order before unloading the next truck. The caller guarantees that the inventory fits the dock and covers the order. Return the incoming amount accepted, store the final inventory and leave no usable space idle while crates are waiting.

For `(used, capacity, order, offered) = (9, 10, 4, 8)`, shipping leaves 5, so accept 5 and finish with `[5, 10]`. A second shift starting from that 10 with order 3 and offer 1 returns `[1, 8]`. Check both calls. Also try replacing an entire full dock of 255 crates in a single shift.

The second clause balances the books. The old stock plus accepted crates can exceed 255 in the specification. Choose an order of operations that keeps every executable intermediate in range.

### Hints
- If the order is zero, this is the previous exercise. Otherwise the shipment creates extra room.
- Compute the remaining stock once. It is at most the initial count and hence at most capacity.
- Bound the incoming amount using the new room. Only the remaining stock and the accepted amount need to be added.

### Starter
```rattle
#[total]
pub fn solve(used: &mut u8, capacity: u8, order: u8, offered: u8) -> u8
    requires { (used.old ≤ capacity) × (order ≤ used.old) }
    ensures {
        (result ≡ min offered (capacity - (used.old - order)))
            × (used.new + order ≡ used.old + result)
    }
{
    let room = capacity - *used;
    let accepted = offered.min(room);
    *used = (*used - order) + accepted;
    accepted
}
```

### Solution
```rattle
#[total]
pub fn solve(used: &mut u8, capacity: u8, order: u8, offered: u8) -> u8
    requires { (used.old ≤ capacity) × (order ≤ used.old) }
    ensures {
        (result ≡ min offered (capacity - (used.old - order)))
            × (used.new + order ≡ used.old + result)
    }
{
    let remaining = *used - order;
    let room = capacity - remaining;
    let accepted = offered.min(room);
    *used = remaining + accepted;
    accepted
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(used, capacity, order, offered):
    if not order <= used <= capacity:
        raise ValueError("requires order ≤ used ≤ capacity")
    remaining = used - order
    final = min(capacity, remaining + offered)
    return [final - remaining, final]

def cases():
    return [dict(zip(['used', 'capacity', 'order', 'offered'], values)) for values in [
        (9, 10, 4, 8), (10, 10, 3, 1), (255, 255, 255, 255), (255, 255, 1, 255), (0, 0, 0, 255),
        (0, 255, 0, 255), (6, 10, 0, 8), (9, 10, 9, 0), (10, 10, 0, 7), (12, 25, 5, 18),
        (12, 25, 5, 19), (200, 220, 100, 255),
    ]]

def build():
    return Problem(slug="dock_shift", title="Project · Dispatch and refill in one call", difficulty="medium",
                   summary="API design, invariants, conservation, composition", params=['used', 'capacity', 'order', 'offered'], reference=reference, functional_cases=cases)
```

### Editorial
The starter computes room too early. Shipping first gives a remainder between zero and capacity. The accepted amount is bounded by the new room, so writing their sum preserves the invariant. Adding the order back on paper recovers the original stock plus the receipt. For a full replacement that equation reads `255 + 255 ≡ 255 + 255`, even though the code adds only `0 + 255`. A future caller can rely on the capacity bound again.

```rattle
#[total]
pub fn solve(used: &mut u8, capacity: u8, order: u8, offered: u8) -> u8
    requires { (used.old ≤ capacity) × (order ≤ used.old) }
    ensures {
        (result ≡ min offered (capacity - (used.old - order)))
            × (used.new + order ≡ used.old + result)
    }
{
    let remaining = *used - order;
    let room = capacity - remaining;
    let accepted = offered.min(room);
    *used = remaining + accepted;
    accepted
}
```

## Show callers a number, not your fields
id: type_model
minutes: 14
summary: Give a type a model so that its contracts say what it means.
concepts: model, ghost field, abstraction, representation

A type invariant says which values are allowed. A **model** says what a value means. Contracts then speak about the meaning, and callers never see how you store it.

A water meter stores whole liters and tenths in two bytes. To its callers it is one number: the tenths of a liter that have passed.

```rattle
use core::marker::Model;

#[derive(Drop)]
struct Meter {
    whole: u8,
    tenths: u8,
    ghost tidy: { tenths < 10 },
}

impl Model for Meter {
    ghost Value = { ℕ };
    ghost Meter = { λ whole tenths. whole * 10 + tenths };
    ghost any = { 0 };
}

impl Meter {
    #[total]
    fn read(&self) -> u16
        ensures { result ≡ self.now }
    {
        self.whole as u16 * 10 + self.tenths as u16
    }

    #[total]
    fn tick(&mut self)
        requires { self.old < 2559 }
        ensures { self.new ≡ self.old + 1 }
    {
        if self.tenths == 9 {
            self.whole += 1;
            self.tenths = 0;
        } else {
            self.tenths += 1;
        }
    }
}

#[unconfined]
fn main() {
    let mut meter = Meter { whole: 4, tenths: 9 };
    meter.tick();
    println!("{} {} {}", meter.whole, meter.tenths, meter.read());
}
```

**Expected output**

```text
5 0 50
```

**Step by step**

1. `ghost Value = { ℕ };` says that contracts see a `Meter` as a natural number.
2. `ghost Meter = { λ whole tenths. .. };` computes that number from the fields, in the order of the struct.
3. `tick` promises `self.new ≡ self.old + 1`. The carry from tenths to liters is a detail of the body.
4. The bound 2559 is the largest value that the two bytes can show: 255 liters and 9 tenths.
5. `ghost any` is some value of the model. The checker wants to know that there is one.

| | Invariant | Model |
|---|---|---|
| Answers | Which field values may occur? | What does the value stand for? |
| Written as | `ghost name: { CLAIM },` in the struct | `impl Model for T` |
| Seen by callers | Only through contracts | In every contract, as `self.now`, `self.old` and `self.new` |
| Here | Tenths stay below 10 | `whole * 10 + tenths` |

**Why bother?** Suppose you later store a single `u16` instead. The invariant and the model change, and the contracts of `read` and `tick` don’t. Every caller’s proof still holds. This is the usual promise of hidden fields, now checked.

**What goes wrong first?** With a model, `self.now` is a number, so `self.now.tenths` in a contract is an error. If callers need the tenths, promise them in terms of the model: `result ≡ self.now % 10`.

**Predict** · Remove the ghost field `tidy` and keep the rest. Does `tick` still keep its promise?

<details><summary>Show the reasoning</summary>

No. The fields 0 and 255 would be allowed, and `tick` would try to compute `255 + 1` for the tenths. The invariant is what makes the body’s single test for 9 enough.

</details>

## Count down a kitchen timer
id: timer_model
difficulty: hard
minutes: 20
summary: Prove a borrow from minutes to seconds against a one-number model.
concepts: model, type invariant, remainder

A kitchen timer stores minutes and seconds. Return the seconds it shows after one tick. For 2 minutes and 0 seconds the timer goes to 1:59, so return 59.

The model is ready: contracts see a `Timer` as its total number of seconds. Two methods aren’t done:

1. `tick` handles only the case where the seconds are above 0. Make it borrow from the minutes, and promise that the total falls by one.
2. `shown` returns the seconds, but its contract promises nothing. State the promise in terms of the model.

Add the type invariant that `shown` needs. `tick` then has to keep it.

### Hints
- Which values may `seconds` have on a real timer? Put that into a ghost field.
- In `tick`, `self.old` is the total. The caller promises `0 < self.old`. What does that say about the minutes if the seconds are 0?
- With `minutes * 60 + seconds` as the total, how do you get the seconds back with `%`?

### Starter
```rattle
#[total]
pub fn solve(minutes: u8, seconds: u8) -> u8
    requires { (seconds < 60) × (0 < minutes * 60 + seconds) }
    ensures { result ≡ (minutes * 60 + seconds - 1) % 60 }
{
    #[derive(Drop)]
    struct Timer {
        minutes: u8,
        seconds: u8,
    }

    impl core::marker::Model for Timer {
        ghost Value = { ℕ };
        ghost Timer = { λ minutes seconds. minutes * 60 + seconds };
        ghost any = { 0 };
    }

    impl Timer {
        #[total]
        fn tick(&mut self)
            requires { 0 < self.old }
        {
            if self.seconds > 0 {
                self.seconds -= 1;
            }
        }

        #[total]
        fn shown(&self) -> u8 {
            self.seconds
        }
    }

    let mut timer = Timer { minutes, seconds };
    timer.tick();
    timer.shown()
}
```

### Solution
```rattle
#[total]
pub fn solve(minutes: u8, seconds: u8) -> u8
    requires { (seconds < 60) × (0 < minutes * 60 + seconds) }
    ensures { result ≡ (minutes * 60 + seconds - 1) % 60 }
{
    #[derive(Drop)]
    struct Timer {
        minutes: u8,
        seconds: u8,
        ghost tidy: { seconds < 60 },
    }

    impl core::marker::Model for Timer {
        ghost Value = { ℕ };
        ghost Timer = { λ minutes seconds. minutes * 60 + seconds };
        ghost any = { 0 };
    }

    impl Timer {
        #[total]
        fn tick(&mut self)
            requires { 0 < self.old }
            ensures { self.new + 1 ≡ self.old }
        {
            if self.seconds > 0 {
                self.seconds -= 1;
            } else {
                self.minutes -= 1;
                self.seconds = 59;
            }
        }

        #[total]
        fn shown(&self) -> u8
            ensures { result ≡ self.now % 60 }
        {
            self.seconds
        }
    }

    let mut timer = Timer { minutes, seconds };
    timer.tick();
    timer.shown()
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(minutes, seconds):
    if seconds >= 60 or minutes * 60 + seconds == 0:
        raise ValueError("requires seconds < 60 and some time left")
    return (minutes * 60 + seconds - 1) % 60

def cases():
    return [dict(zip(['minutes', 'seconds'], values)) for values in [
        (2, 0),
        (0, 1),
        (0, 59),
        (1, 0),
        (255, 0),
        (255, 59),
        (7, 30),
    ]]

def build():
    return Problem(slug="timer_model", title='Count down a kitchen timer', difficulty="hard",
                   summary='Prove a borrow from minutes to seconds against a one-number model.',
                   params=['minutes', 'seconds'], reference=reference, functional_cases=cases)
```

### Editorial
In the `else` branch the seconds are 0 and the total isn’t, so the minutes are above 0 and the subtraction is safe. The precondition speaks about the total, and the model connects it with the fields.

`shown` needs the invariant. Without `seconds < 60`, the timer could store 1 minute and 75 seconds, and the remainder of 135 by 60 is 15.

`solve` never looks inside the timer. It composes two sentences: the total falls by one, and the display is the total modulo 60.

```rattle
#[total]
pub fn solve(minutes: u8, seconds: u8) -> u8
    requires { (seconds < 60) × (0 < minutes * 60 + seconds) }
    ensures { result ≡ (minutes * 60 + seconds - 1) % 60 }
{
    #[derive(Drop)]
    struct Timer {
        minutes: u8,
        seconds: u8,
        ghost tidy: { seconds < 60 },
    }

    impl core::marker::Model for Timer {
        ghost Value = { ℕ };
        ghost Timer = { λ minutes seconds. minutes * 60 + seconds };
        ghost any = { 0 };
    }

    impl Timer {
        #[total]
        fn tick(&mut self)
            requires { 0 < self.old }
            ensures { self.new + 1 ≡ self.old }
        {
            if self.seconds > 0 {
                self.seconds -= 1;
            } else {
                self.minutes -= 1;
                self.seconds = 59;
            }
        }

        #[total]
        fn shown(&self) -> u8
            ensures { result ≡ self.now % 60 }
        {
            self.seconds
        }
    }

    let mut timer = Timer { minutes, seconds };
    timer.tick();
    timer.shown()
}
```

## Two vectors that act as one queue
id: queue_model
minutes: 16
summary: Give a clever data structure the model of a simple one, so that callers see only a list.
concepts: Model, abstraction, queue, Vec

A model can do more than add two numbers. It can hide how a data structure works. A `Vec` is fast at its end and slow at its start, because taking the first item moves all the others. A classic trick makes a queue out of two vectors: new items go to the end of `back`, and items leave from the end of `front`, which holds them in reverse.

| Call | `front` | `back` | The queue it stands for |
|---|---|---|---|
| `push(4)`, `push(7)` | `[]` | `[4, 7]` | 4, 7 |
| `pop()` gives 4 | `[7]` | `[]` | 7 |
| `push(9)` | `[7]` | `[9]` | 7, 9 |

```rattle
use core::marker::Model;

#[derive(Drop)]
struct Queue {
    front: Vec<u8>,
    back: Vec<u8>,
}

impl Model for Queue {
    ghost Value = { List ℕ };
    ghost Queue = { λ front back. specs.backward front ++ back };
    ghost any = { [] };
}

impl Queue {
    #[total]
    fn new() -> Queue
        ensures { result ≡ [] }
    {
        Queue { front: Vec::new(), back: Vec::new() }
    }

    #[total]
    fn push(&mut self, item: u8)
        ensures { self.new ≡ self.old ++ (item ∷ []) }
    {
        self.back.push(item);
    }

    #[total]
    fn pop(&mut self) -> u8
        ensures { (result ≡ specs.first self.old) × (self.new ≡ specs.others self.old) }
    {
        if self.front.is_empty() {
            while let Some(x) = self.back.pop() {
                self.front.push(x);
            }
        }
        match self.front.pop() {
            Some(x) => x,
            None => 0,
        }
    }
}

#[unconfined]
fn main() {
    let mut q = Queue::new();
    q.push(4);
    q.push(7);
    println!("{} {} {}", q.pop(), q.pop(), q.pop());
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ
from std.List use List, [], ◌∷◌, reverse

abbrev pub backward : List ℕ → List ℕ
backward xs = reverse xs

abbrev pub first : List ℕ → ℕ
first [] = 0
first (x ∷ _) = x

abbrev pub others : List ℕ → List ℕ
others [] = []
others (_ ∷ rest) = rest

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌
from Rattle.dock.crate.given use impl-Queue-pop-given
from native.List use length
from std.List use ◌++◌, reverse

abbrev pub impl-Queue-pop {𝓁} : impl-Queue-pop-given {𝓁, _}
impl-Queue-pop = record {
  loop-self = λ now. now.fields_of-self.back ++ reverse now.fields_of-self.front
      ≡ now.fields_of-self-initial.back;
  loop-self-measure = λ now. length now.fields_of-self.back;
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌≡◌, ◌-◌, ◌+◌
from Prim.Native.Nat use zero, suc
from native.List use get_elem?, length, take
from std.List use List, [], ◌∷◌, ◌++◌, append-nil, append_assoc, reverse, reverse-append, reverse-cons
from std.Option use some as Some
from Rattle.core.specs.Lemmas.Auto use auto

-- A list is everything before its last item, and then that item
pub split-at : (xs : List ℕ) (i last : ℕ) → length xs ≡ i + 1 → get_elem? xs i ≡ Some last
    → take i xs ++ (last ∷ []) ≡ xs
split-at [] i last size found = grind
split-at (x ∷ []) zero last size found = grind
split-at (x ∷ y ∷ rest) zero last size found = grind
split-at (x ∷ rest) (suc i) last size found = grind (split-at rest i last)

pub split-last : (xs : List ℕ) (last : ℕ) → get_elem? xs (length xs - 1) ≡ Some last
    → take (length xs - 1) xs ++ (last ∷ []) ≡ xs
split-last [] last found = grind
split-last (x ∷ rest) last found = grind (split-at (x ∷ rest) (length rest) last)

pub reverse-last : (xs : List ℕ) (last : ℕ) → get_elem? xs (length xs - 1) ≡ Some last
    → reverse xs ≡ last ∷ reverse (take (length xs - 1) xs)
reverse-last xs last found =
    grind (split-last xs last found, reverse-append (take (length xs - 1) xs) (last ∷ []))

-- Moving the last item to the other vector, seen from both sides
pub move-last : (xs more : List ℕ) (last : ℕ) → get_elem? xs (length xs - 1) ≡ Some last
    → take (length xs - 1) xs ++ (last ∷ more) ≡ xs ++ more
move-last xs more last found =
    grind (split-last xs last found, append_assoc (take (length xs - 1) xs) (last ∷ []) more)

pub reverse-push : (xs : List ℕ) (last : ℕ) → reverse (xs ++ (last ∷ [])) ≡ last ∷ reverse xs
reverse-push xs last = grind (reverse-append xs (last ∷ []))

pub ruleset default_tactic = (auto, append-nil, append_assoc, reverse-cons, reverse-last, move-last, reverse-push)
```

**Expected output**

```text
4 7 0
```

**Step by step**

1. `Value` is `List ℕ`, so a contract sees a queue as one list. The line `ghost Queue` says which list: `front` read backward, followed by `back`.
2. `push` promises that the item is added at the end of the list. It never mentions a vector.
3. `pop` has more to do when `front` is empty. The loop moves everything from `back` to `front`, which turns the order around. The list that the queue stands for is the same before and after.
4. In the proof of the loop, `now.fields_of-self.back` is the vector itself and not the model, and `-initial` is its value before the loop. The invariant says that the items that have left `back` sit in reverse in `front`. The lemmas say what taking the last item does to a list, and you can read them as given. In them, `take n xs` is the first `n` items of a list, and `get_elem? xs i` is `Some` with the item at position `i`, or `None` past the end.
5. Callers get two facts from `pop`: the result was the first item, and the others are left. An empty queue gives 0.

**Why this pays off.** Each item moves once from `back` to `front`, so a long run of calls stays fast on average. That argument is about speed, and callers don’t have to know it. You could switch to a `VecDeque` tomorrow. If the new type has the same model and the same clauses, no caller’s proof changes.

**The condition that matters.** The items may move only when `front` is empty. Otherwise the newer items would land on top of the older ones and leave first. A test with a few calls in a row easily misses that, and the proof of `pop` doesn’t.

**Predict** · `front` is `[8, 3]` and `back` is `[5]`. Which list does the queue stand for, and what does `pop` return?

<details><summary>Show the reasoning</summary>

The list is 3, 8, 5: `front` backward, then `back`. `pop` takes 3 from the end of `front`.

</details>

## Serve tickets in order
id: ticket_queue
difficulty: hard
minutes: 30
summary: Find the model and the missing test that make two vectors serve in the right order.
concepts: Model, abstraction, queue, loop invariant

A service desk reads a list of events. An event of 0 means “serve the next person”. Any other number is a ticket that joins the queue. `solve` returns the tickets in the order in which they were served, with 0 when nobody was waiting. For `[4, 7, 0, 9, 0, 0, 0]` it returns `[4, 7, 9, 0]`.

`specs.served` describes this on a plain list. The program uses two vectors, as in the lesson, and has three mistakes or gaps:

1. The line `ghost Queue` says which list the two vectors stand for. It has the wrong order.
2. `pop` serves people in the wrong order when somebody arrives between two calls.
3. The loop of `solve` has no useful invariant.

Keep the contracts of `push` and `pop`.

### Hints
- `push` adds to the end of `back`, and `pop` takes from the end of `front`. So which of the two vectors must be read backward in the model? `specs.backward` does that.
- Look at the table in the lesson. What must be true of `front` before the items of `back` may move?
- The invariant: the tickets served so far, followed by what `served` still produces from the queue and the events to come, is what it produces from an empty queue and all events. In a proof, `now.queue` is the list from the model.

### Starter
```rattle
#[total]
pub fn solve(events: &[u8]) -> Vec<u8>
    ensures { result ≡ specs.served [] events.now }
{
    #[derive(Drop)]
    struct Queue {
        front: Vec<u8>,
        back: Vec<u8>,
    }

    impl core::marker::Model for Queue {
        ghost Value = { List ℕ };
        ghost Queue = { λ front back. front ++ back };
        ghost any = { [] };
    }

    impl Queue {
        #[total]
        fn push(&mut self, ticket: u8)
            ensures { self.new ≡ self.old ++ (ticket ∷ []) }
        {
            self.back.push(ticket);
        }

        #[total]
        fn pop(&mut self) -> u8
            ensures { (result ≡ specs.first self.old) × (self.new ≡ specs.others self.old) }
        {
            while let Some(x) = self.back.pop() {
                self.front.push(x);
            }
            match self.front.pop() {
                Some(x) => x,
                None => 0,
            }
        }
    }

    let mut queue = Queue { front: Vec::new(), back: Vec::new() };
    let mut out = Vec::new();
    for &event in events {
        if event == 0 {
            out.push(queue.pop());
        } else {
            queue.push(event);
        }
    }
    out
}

//@ specs/Lib.antt
from Prim.Native.Nat use ℕ, zero, suc
from std.List use List, [], ◌∷◌, ◌++◌, reverse

abbrev pub backward : List ℕ → List ℕ
backward xs = reverse xs

abbrev pub first : List ℕ → ℕ
first [] = 0
first (x ∷ _) = x

abbrev pub others : List ℕ → List ℕ
others [] = []
others (_ ∷ rest) = rest

abbrev pub served : List ℕ → List ℕ → List ℕ
served _ [] = []
served queue (zero ∷ rest) = first queue ∷ served (others queue) rest
served queue (suc n ∷ rest) = served (queue ++ (suc n ∷ [])) rest

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌
from Rattle.dock.crate.given use solve-given, solve-block-1-impl-Queue-pop-given
from native.List use length
from Rattle.dock.specs use served
from std.List use [], ◌++◌, reverse

abbrev pub solve-block-1-impl-Queue-pop {𝓁} : solve-block-1-impl-Queue-pop-given {𝓁, _}
solve-block-1-impl-Queue-pop = record {
  loop-self = λ now. now.fields_of-self.back ++ reverse now.fields_of-self.front
      ≡ now.fields_of-self-initial.back;
  loop-self-measure = λ now. length now.fields_of-self.back;
}

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-event = λ now. now.out ≡ now.out;
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌≡◌, ◌-◌, ◌+◌
from Prim.Native.Nat use zero, suc
from native.List use get_elem?, length, take
from std.List use List, [], ◌∷◌, ◌++◌, append-nil, append_assoc, reverse, reverse-append, reverse-cons
from std.Option use some as Some
from Rattle.core.specs.Lemmas.Auto use auto

-- A list is everything before its last item, and then that item
pub split-at : (xs : List ℕ) (i last : ℕ) → length xs ≡ i + 1 → get_elem? xs i ≡ Some last
    → take i xs ++ (last ∷ []) ≡ xs
split-at [] i last size found = grind
split-at (x ∷ []) zero last size found = grind
split-at (x ∷ y ∷ rest) zero last size found = grind
split-at (x ∷ rest) (suc i) last size found = grind (split-at rest i last)

pub split-last : (xs : List ℕ) (last : ℕ) → get_elem? xs (length xs - 1) ≡ Some last
    → take (length xs - 1) xs ++ (last ∷ []) ≡ xs
split-last [] last found = grind
split-last (x ∷ rest) last found = grind (split-at (x ∷ rest) (length rest) last)

pub reverse-last : (xs : List ℕ) (last : ℕ) → get_elem? xs (length xs - 1) ≡ Some last
    → reverse xs ≡ last ∷ reverse (take (length xs - 1) xs)
reverse-last xs last found =
    grind (split-last xs last found, reverse-append (take (length xs - 1) xs) (last ∷ []))

-- Moving the last item to the other vector, seen from both sides
pub move-last : (xs more : List ℕ) (last : ℕ) → get_elem? xs (length xs - 1) ≡ Some last
    → take (length xs - 1) xs ++ (last ∷ more) ≡ xs ++ more
move-last xs more last found =
    grind (split-last xs last found, append_assoc (take (length xs - 1) xs) (last ∷ []) more)

pub reverse-push : (xs : List ℕ) (last : ℕ) → reverse (xs ++ (last ∷ [])) ≡ last ∷ reverse xs
reverse-push xs last = grind (reverse-append xs (last ∷ []))

pub ruleset default_tactic = (auto, append-nil, append_assoc, reverse-cons, reverse-last, move-last, reverse-push)
```

### Solution
```rattle
#[total]
pub fn solve(events: &[u8]) -> Vec<u8>
    ensures { result ≡ specs.served [] events.now }
{
    #[derive(Drop)]
    struct Queue {
        front: Vec<u8>,
        back: Vec<u8>,
    }

    impl core::marker::Model for Queue {
        ghost Value = { List ℕ };
        ghost Queue = { λ front back. specs.backward front ++ back };
        ghost any = { [] };
    }

    impl Queue {
        #[total]
        fn push(&mut self, ticket: u8)
            ensures { self.new ≡ self.old ++ (ticket ∷ []) }
        {
            self.back.push(ticket);
        }

        #[total]
        fn pop(&mut self) -> u8
            ensures { (result ≡ specs.first self.old) × (self.new ≡ specs.others self.old) }
        {
            if self.front.is_empty() {
                while let Some(x) = self.back.pop() {
                    self.front.push(x);
                }
            }
            match self.front.pop() {
                Some(x) => x,
                None => 0,
            }
        }
    }

    let mut queue = Queue { front: Vec::new(), back: Vec::new() };
    let mut out = Vec::new();
    for &event in events {
        if event == 0 {
            out.push(queue.pop());
        } else {
            queue.push(event);
        }
    }
    out
}

//@ specs/Lib.antt
from Prim.Native.Nat use ℕ, zero, suc
from std.List use List, [], ◌∷◌, ◌++◌, reverse

abbrev pub backward : List ℕ → List ℕ
backward xs = reverse xs

abbrev pub first : List ℕ → ℕ
first [] = 0
first (x ∷ _) = x

abbrev pub others : List ℕ → List ℕ
others [] = []
others (_ ∷ rest) = rest

abbrev pub served : List ℕ → List ℕ → List ℕ
served _ [] = []
served queue (zero ∷ rest) = first queue ∷ served (others queue) rest
served queue (suc n ∷ rest) = served (queue ++ (suc n ∷ [])) rest

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌
from Rattle.dock.crate.given use solve-given, solve-block-1-impl-Queue-pop-given
from native.List use length
from Rattle.dock.specs use served
from std.List use [], ◌++◌, reverse

abbrev pub solve-block-1-impl-Queue-pop {𝓁} : solve-block-1-impl-Queue-pop-given {𝓁, _}
solve-block-1-impl-Queue-pop = record {
  loop-self = λ now. now.fields_of-self.back ++ reverse now.fields_of-self.front
      ≡ now.fields_of-self-initial.back;
  loop-self-measure = λ now. length now.fields_of-self.back;
}

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-event = λ now. now.out ++ served now.queue now.event-iterator ≡ served [] now.events.now;
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌≡◌, ◌-◌, ◌+◌
from Prim.Native.Nat use zero, suc
from native.List use get_elem?, length, take
from std.List use List, [], ◌∷◌, ◌++◌, append-nil, append_assoc, reverse, reverse-append, reverse-cons
from std.Option use some as Some
from Rattle.core.specs.Lemmas.Auto use auto

-- A list is everything before its last item, and then that item
pub split-at : (xs : List ℕ) (i last : ℕ) → length xs ≡ i + 1 → get_elem? xs i ≡ Some last
    → take i xs ++ (last ∷ []) ≡ xs
split-at [] i last size found = grind
split-at (x ∷ []) zero last size found = grind
split-at (x ∷ y ∷ rest) zero last size found = grind
split-at (x ∷ rest) (suc i) last size found = grind (split-at rest i last)

pub split-last : (xs : List ℕ) (last : ℕ) → get_elem? xs (length xs - 1) ≡ Some last
    → take (length xs - 1) xs ++ (last ∷ []) ≡ xs
split-last [] last found = grind
split-last (x ∷ rest) last found = grind (split-at (x ∷ rest) (length rest) last)

pub reverse-last : (xs : List ℕ) (last : ℕ) → get_elem? xs (length xs - 1) ≡ Some last
    → reverse xs ≡ last ∷ reverse (take (length xs - 1) xs)
reverse-last xs last found =
    grind (split-last xs last found, reverse-append (take (length xs - 1) xs) (last ∷ []))

-- Moving the last item to the other vector, seen from both sides
pub move-last : (xs more : List ℕ) (last : ℕ) → get_elem? xs (length xs - 1) ≡ Some last
    → take (length xs - 1) xs ++ (last ∷ more) ≡ xs ++ more
move-last xs more last found =
    grind (split-last xs last found, append_assoc (take (length xs - 1) xs) (last ∷ []) more)

pub reverse-push : (xs : List ℕ) (last : ℕ) → reverse (xs ++ (last ∷ [])) ≡ last ∷ reverse xs
reverse-push xs last = grind (reverse-append xs (last ∷ []))

pub ruleset default_tactic = (auto, append-nil, append_assoc, reverse-cons, reverse-last, move-last, reverse-push)
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(events):
    queue, out = [], []
    for event in events:
        if event:
            queue.append(event)
        else:
            out.append(queue.pop(0) if queue else 0)
    return out

def cases():
    return [dict(zip(['events'], values)) for values in [
        ([4, 7, 0, 9, 0, 0, 0],),
        ([],),
        ([0],),
        ([1, 2, 3],),
        ([1, 2, 3, 0, 0, 0],),
        ([1, 2, 0, 3, 4, 0, 0, 0],),
        ([255, 0, 0, 1, 0],),
    ]]

def build():
    return Problem(slug="ticket_queue", title='Serve tickets in order', difficulty="hard",
                   summary='Find the model and the missing test that make two vectors serve in the right order.',
                   params=['events'], reference=reference, functional_cases=cases)
```

### Editorial
The model decides everything else. With `reverse front ++ back`, moving the items when `front` is empty doesn’t change the list, and `pop` takes its first item. With any other order, the clauses of `push` or `pop` can’t be proved.

The loop of `solve` never mentions `front` or `back`. Outside its methods the queue is one list, so the invariant is the usual one for a loop that builds a vector.

The starter moved the items on every call. That is right as long as `front` happens to be empty, which it is when all tickets arrive before the first one is served.

```rattle
#[total]
pub fn solve(events: &[u8]) -> Vec<u8>
    ensures { result ≡ specs.served [] events.now }
{
    #[derive(Drop)]
    struct Queue {
        front: Vec<u8>,
        back: Vec<u8>,
    }

    impl core::marker::Model for Queue {
        ghost Value = { List ℕ };
        ghost Queue = { λ front back. specs.backward front ++ back };
        ghost any = { [] };
    }

    impl Queue {
        #[total]
        fn push(&mut self, ticket: u8)
            ensures { self.new ≡ self.old ++ (ticket ∷ []) }
        {
            self.back.push(ticket);
        }

        #[total]
        fn pop(&mut self) -> u8
            ensures { (result ≡ specs.first self.old) × (self.new ≡ specs.others self.old) }
        {
            if self.front.is_empty() {
                while let Some(x) = self.back.pop() {
                    self.front.push(x);
                }
            }
            match self.front.pop() {
                Some(x) => x,
                None => 0,
            }
        }
    }

    let mut queue = Queue { front: Vec::new(), back: Vec::new() };
    let mut out = Vec::new();
    for &event in events {
        if event == 0 {
            out.push(queue.pop());
        } else {
            queue.push(event);
        }
    }
    out
}

//@ specs/Lib.antt
from Prim.Native.Nat use ℕ, zero, suc
from std.List use List, [], ◌∷◌, ◌++◌, reverse

abbrev pub backward : List ℕ → List ℕ
backward xs = reverse xs

abbrev pub first : List ℕ → ℕ
first [] = 0
first (x ∷ _) = x

abbrev pub others : List ℕ → List ℕ
others [] = []
others (_ ∷ rest) = rest

abbrev pub served : List ℕ → List ℕ → List ℕ
served _ [] = []
served queue (zero ∷ rest) = first queue ∷ served (others queue) rest
served queue (suc n ∷ rest) = served (queue ++ (suc n ∷ [])) rest

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌
from Rattle.dock.crate.given use solve-given, solve-block-1-impl-Queue-pop-given
from native.List use length
from Rattle.dock.specs use served
from std.List use [], ◌++◌, reverse

abbrev pub solve-block-1-impl-Queue-pop {𝓁} : solve-block-1-impl-Queue-pop-given {𝓁, _}
solve-block-1-impl-Queue-pop = record {
  loop-self = λ now. now.fields_of-self.back ++ reverse now.fields_of-self.front
      ≡ now.fields_of-self-initial.back;
  loop-self-measure = λ now. length now.fields_of-self.back;
}

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-event = λ now. now.out ++ served now.queue now.event-iterator ≡ served [] now.events.now;
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌≡◌, ◌-◌, ◌+◌
from Prim.Native.Nat use zero, suc
from native.List use get_elem?, length, take
from std.List use List, [], ◌∷◌, ◌++◌, append-nil, append_assoc, reverse, reverse-append, reverse-cons
from std.Option use some as Some
from Rattle.core.specs.Lemmas.Auto use auto

-- A list is everything before its last item, and then that item
pub split-at : (xs : List ℕ) (i last : ℕ) → length xs ≡ i + 1 → get_elem? xs i ≡ Some last
    → take i xs ++ (last ∷ []) ≡ xs
split-at [] i last size found = grind
split-at (x ∷ []) zero last size found = grind
split-at (x ∷ y ∷ rest) zero last size found = grind
split-at (x ∷ rest) (suc i) last size found = grind (split-at rest i last)

pub split-last : (xs : List ℕ) (last : ℕ) → get_elem? xs (length xs - 1) ≡ Some last
    → take (length xs - 1) xs ++ (last ∷ []) ≡ xs
split-last [] last found = grind
split-last (x ∷ rest) last found = grind (split-at (x ∷ rest) (length rest) last)

pub reverse-last : (xs : List ℕ) (last : ℕ) → get_elem? xs (length xs - 1) ≡ Some last
    → reverse xs ≡ last ∷ reverse (take (length xs - 1) xs)
reverse-last xs last found =
    grind (split-last xs last found, reverse-append (take (length xs - 1) xs) (last ∷ []))

-- Moving the last item to the other vector, seen from both sides
pub move-last : (xs more : List ℕ) (last : ℕ) → get_elem? xs (length xs - 1) ≡ Some last
    → take (length xs - 1) xs ++ (last ∷ more) ≡ xs ++ more
move-last xs more last found =
    grind (split-last xs last found, append_assoc (take (length xs - 1) xs) (last ∷ []) more)

pub reverse-push : (xs : List ℕ) (last : ℕ) → reverse (xs ++ (last ∷ [])) ≡ last ∷ reverse xs
reverse-push xs last = grind (reverse-append xs (last ∷ []))

pub ruleset default_tactic = (auto, append-nil, append_assoc, reverse-cons, reverse-last, move-last, reverse-push)
```

## A program that follows a table
id: state_machine
minutes: 14
summary: Describe a device by its states and prove that a program follows the description.
concepts: state machine, specification, loop invariant, match

Doors, network connections and orders in a shop have something in common: they are in one of a few **states**, and an event may move them to another one. Such a **state machine** is easy to draw and easy to get wrong in code, since each pair of a state and an event needs an answer.

This elevator door is closed (0), open (1) or closed while the cabin moves (2). The events are: close (0), open (1), start (2) and arrive (3).

| State | Close | Open | Start | Arrive |
|---|---|---|---|---|
| 0, closed | stays | 1 | 2 | stays |
| 1, open | 0 | stays | stays | stays |
| 2, moving | stays | stays | stays | 0 |

```rattle
#[total]
fn ends(events: &[u8]) -> u8
    ensures { result ≡ specs.run 0 events.now }
{
    const CLOSED: u8 = 0;
    const OPEN: u8 = 1;
    const MOVING: u8 = 2;
    let mut state = CLOSED;
    for &event in events {
        state = match (state, event) {
            (CLOSED, 1) => OPEN,
            (OPEN, 0) => CLOSED,
            (CLOSED, 2) => MOVING,
            (MOVING, 3) => CLOSED,
            _ => state,
        };
    }
    state
}

#[unconfined]
fn main() {
    println!("{} {}", ends(&[2, 1, 3, 1]), ends(&[1, 2]));
}

//@ specs/Lib.antt
from Prim.Native.Nat use ℕ
from native.Bool use eqb
from std.Bool use cond
from std.List use List, [], ◌∷◌

abbrev pub from_closed : ℕ → ℕ
from_closed event = cond (eqb event 1) 1 (cond (eqb event 2) 2 0)

abbrev pub from_open : ℕ → ℕ
from_open event = cond (eqb event 0) 0 1

abbrev pub from_moving : ℕ → ℕ
from_moving event = cond (eqb event 3) 0 2

abbrev pub step : ℕ → ℕ → ℕ
step state event =
  cond (eqb state 0) (from_closed event)
    (cond (eqb state 1) (from_open event)
      (cond (eqb state 2) (from_moving event) state))

abbrev pub run : ℕ → List ℕ → ℕ
run state [] = state
run state (event ∷ rest) = run (step state event) rest

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌
from Rattle.dock.crate.given use ends-given
from Rattle.dock.specs use run

abbrev pub ends {𝓁} : ends-given {𝓁, _}
ends = record {
  loop-event = λ now. run now.state now.event-iterator ≡ run 0 now.events.now;
}
```

**Expected output**

```text
1 1
```

**Step by step**

1. `step` is the table, with one definition for each row. `from_open event` says where an open door goes: to 0 for the event 0, and otherwise it stays at 1. `run` applies `step` to all events, one after the other.
2. The program uses named constants and a `match`. In a `match`, a constant’s name stands for its value.
3. The invariant is short: continuing from the current state with the events left ends where the whole run ends. You can reuse it for any state machine.
4. In the first call the door gets the event “open” while the cabin moves. The table ignores it. It opens after the cabin has arrived.

**Read the table for safety.** The important rule is that the door never opens during a ride. You can check that by looking at one row: `from_moving` gives 0 or 2, and never 1. Because the program is proved to follow the table, the rule holds for the program too. Checking the program directly would mean looking at every path through the loop.

Two states that must not mix are best made impossible to mix. A design with two flags, `open` and `moving`, has a fourth combination that nobody wants. One variable with three values has no way to say it. In plain Rust you would use an enum for the state. Here it is a byte with named constants, so that the table can work with numbers. An enum works too, and then the contract writes its values as `types.NAME`.

**Predict** · Somebody changes `from_open` so that an open door goes to state 2 for the event 2. The program stays the same. Does the proof still pass?

<details><summary>Show the reasoning</summary>

No. For the events 1, 2, the table now says 2, and the program stays at 1. The proof can’t tell which of the two is right. It reports that they differ.

</details>

**Chapter check** · You replace the two vectors inside a verified `Queue` with one `VecDeque`. Which parts of the code around it have to change?

- Every function that calls `push` or `pop`
- Only the struct, its model and the methods, as long as their contracts stay
- The contracts of all callers

<details><summary>Check your answer</summary>

Only the struct, its model and the methods. Callers know the queue as one list, through the contracts of `push` and `pop`. The new `ghost` line has to give the same list, and then nobody outside notices.

</details>

## Lock after three wrong codes
id: code_lock
difficulty: hard
minutes: 14
summary: Repair a lock that opens again and prove that it follows its table.
concepts: state machine, loop invariant, safety

A door lock counts wrong codes in a row. The events are 0 for a wrong code and any other number for a right one.

- A right code sets the count back to 0.
- After three wrong codes in a row the lock is blocked, which is state 3. From then on nothing changes it.

`solve` returns the state after all events. For `[0, 0, 1, 0]` it is 1, and for `[0, 0, 0, 1]` it is 3.

The definitions `step` and `run` in `specs/Lib.antt` are right. The program lets a right code reopen a blocked lock. Repair it, and write the invariant.

### Hints
- What should the loop do with an event when `state` is already 3?
- The invariant is the one from the lesson: continuing from the current state with the events left ends where the whole run ends.

### Starter
```rattle
#[total]
pub fn solve(events: &[u8]) -> u8
    ensures { result ≡ specs.run 0 events.now }
{
    let mut state = 0;
    for &event in events {
        if event != 0 {
            state = 0;
        } else if state < 3 {
            state += 1;
        }
    }
    state
}

//@ specs/Lib.antt
from Prim.Native.Nat use ℕ
from RattleGenerated.Prelude use ◌+◌
from native.Bool use eqb, ltb
from std.Bool use cond
from std.List use List, [], ◌∷◌

-- 0, 1 or 2 wrong codes in a row, or 3 for locked
abbrev pub step : ℕ → ℕ → ℕ
step state event = cond (ltb state 3) (cond (eqb event 0) (state + 1) 0) state

abbrev pub run : ℕ → List ℕ → ℕ
run state [] = state
run state (event ∷ rest) = run (step state event) rest

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use run

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-event = λ now. now.state ≡ now.state;
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌≡◌
from std.List use List, [], ◌∷◌, ◌++◌
from std.Path use refl
from Rattle.dock.specs use run
from Rattle.core.specs.Lemmas.Auto use auto

-- Once locked, always locked
pub stays-locked : (events : List ℕ) → run 3 events ≡ 3
stays-locked [] = refl
stays-locked (event ∷ rest) = stays-locked rest

pub ruleset default_tactic = (auto, stays-locked)
```

### Solution
```rattle
#[total]
pub fn solve(events: &[u8]) -> u8
    ensures { result ≡ specs.run 0 events.now }
{
    let mut state = 0;
    for &event in events {
        if state < 3 {
            if event == 0 {
                state += 1;
            } else {
                state = 0;
            }
        }
    }
    state
}

//@ specs/Lib.antt
from Prim.Native.Nat use ℕ
from RattleGenerated.Prelude use ◌+◌
from native.Bool use eqb, ltb
from std.Bool use cond
from std.List use List, [], ◌∷◌

-- 0, 1 or 2 wrong codes in a row, or 3 for locked
abbrev pub step : ℕ → ℕ → ℕ
step state event = cond (ltb state 3) (cond (eqb event 0) (state + 1) 0) state

abbrev pub run : ℕ → List ℕ → ℕ
run state [] = state
run state (event ∷ rest) = run (step state event) rest

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use run

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-event = λ now. run now.state now.event-iterator ≡ run 0 now.events.now;
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌≡◌
from std.List use List, [], ◌∷◌, ◌++◌
from std.Path use refl
from Rattle.dock.specs use run
from Rattle.core.specs.Lemmas.Auto use auto

-- Once locked, always locked
pub stays-locked : (events : List ℕ) → run 3 events ≡ 3
stays-locked [] = refl
stays-locked (event ∷ rest) = stays-locked rest

pub ruleset default_tactic = (auto, stays-locked)
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(events):
    state = 0
    for event in events:
        if state < 3:
            state = 0 if event else state + 1
    return state

def cases():
    return [dict(zip(['events'], values)) for values in [
        ([0, 0, 1, 0],),
        ([0, 0, 0, 1],),
        ([],),
        ([0, 0, 0],),
        ([0, 0, 0, 0, 0],),
        ([1, 1, 1],),
        ([0, 1, 0, 1, 0, 0],),
        ([0, 0, 7, 0, 0, 0, 9, 0],),
    ]]

def build():
    return Problem(slug="code_lock", title='Lock after three wrong codes', difficulty="hard",
                   summary='Repair a lock that opens again and prove that it follows its table.',
                   params=['events'], reference=reference, functional_cases=cases)
```

### Editorial
The starter treats a right code the same way in every state. In `step`, state 3 has no way out.

`proofs/Lib.antt` already contains a fact about the table alone: `stays-locked` says that a run from state 3 ends in state 3, for any events. That is the safety rule that the owner of the door cares about, and it is proved without looking at the program. The program inherits it, because it follows the table.

The rule set also hands this fact to the tactic, so you could use it for a shortcut: return as soon as the state is 3. The proof needs exactly `stays-locked` for that early exit.

```rattle
#[total]
pub fn solve(events: &[u8]) -> u8
    ensures { result ≡ specs.run 0 events.now }
{
    let mut state = 0;
    for &event in events {
        if state < 3 {
            if event == 0 {
                state += 1;
            } else {
                state = 0;
            }
        }
    }
    state
}

//@ specs/Lib.antt
from Prim.Native.Nat use ℕ
from RattleGenerated.Prelude use ◌+◌
from native.Bool use eqb, ltb
from std.Bool use cond
from std.List use List, [], ◌∷◌

-- 0, 1 or 2 wrong codes in a row, or 3 for locked
abbrev pub step : ℕ → ℕ → ℕ
step state event = cond (ltb state 3) (cond (eqb event 0) (state + 1) 0) state

abbrev pub run : ℕ → List ℕ → ℕ
run state [] = state
run state (event ∷ rest) = run (step state event) rest

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use run

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-event = λ now. run now.state now.event-iterator ≡ run 0 now.events.now;
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌≡◌
from std.List use List, [], ◌∷◌, ◌++◌
from std.Path use refl
from Rattle.dock.specs use run
from Rattle.core.specs.Lemmas.Auto use auto

-- Once locked, always locked
pub stays-locked : (events : List ℕ) → run 3 events ≡ 3
stays-locked [] = refl
stays-locked (event ∷ rest) = stays-locked rest

pub ruleset default_tactic = (auto, stays-locked)
```

# 15 · Specifications that say enough
Write contracts that a caller can use, and audit contracts that only look strict.

## Let a caller test your contract
id: contract_strength
minutes: 12
summary: Find out whether a clause says enough by proving something with it.
concepts: specification, modularity, strongest postcondition

When the checker proves a caller, it reads the contract of the function that is called, and never its body. So a caller is the best test of a contract. If a caller that should be provable isn’t, the clause says too little.

```rattle
#[total]
fn larger(x: u8, y: u8) -> u8
    ensures at_least { (x ≤ result) × (y ≤ result) }
    ensures one_of { (result ≡ x) ⊎ (result ≡ y) }
{
    if x < y { y } else { x }
}

#[total]
fn largest(a: u8, b: u8, c: u8) -> u8
    ensures { result ≡ max a (max b c) }
{
    larger(a, larger(b, c))
}

#[unconfined]
fn main() {
    println!("{} {}", largest(9, 4, 1), largest(3, 4, 4));
}
```

**Expected output**

```text
9 4
```

**Step by step**

1. Chapter 1 showed that `at_least` alone allows a body that returns 255.
2. `one_of` closes that gap. Together the two clauses leave one possible result for each input.
3. `largest` calls `larger` twice and proves an exact answer. That works only because the clauses fix the result.

**See what a caller sees.** Remove the clause `one_of`. `larger` still passes. The error moves to `largest`, with values that make no sense if you think of the body:

```
goal returns : ⟦result ≡ max a (max b c)⟧
  -- the goal fails, at result = 1, a = 0, b = 0, c = 0
```

`larger(0, 0)` never returns 1. But its contract doesn’t say so, and the contract is all that `largest` may use. When a counterexample looks impossible, look for a clause that is missing, not for a bug in the body.

**Three ways to say the same thing**

| Style | For “the larger one” | Good when |
|---|---|---|
| Equation | `result ≡ max x y` | A clear mathematical definition exists |
| Properties | `at_least` and `one_of` | You know what must hold, and there is no simple formula |
| Relation of old and new | `x.new + result ≡ x.old + count` | The function changes something |

Prefer an equation when it is simpler than the code. If it only repeats the code in other symbols, it repeats the bugs too, and properties say more.

**Predict** · Does `largest` still pass if `larger` promises only `one_of`?

<details><summary>Show the reasoning</summary>

No. For 9 and 4, `larger` could then return 4. The counterexample would show a result that is one of the inputs and not the largest.

</details>

## Write the contract of a withdrawal
id: withdrawal_contract
difficulty: hard
minutes: 18
summary: Describe both outcomes of a function that changes a balance or refuses.
concepts: postconditions, cases, old and new

`withdraw` takes money from a balance and returns `true`, or leaves the balance alone and returns `false`. `solve` calls it once and returns the balance. If the money isn’t enough, it returns 255 as a signal.

All the bodies are right, and `solve` still can’t be proved, because the contract of `withdraw` is too weak. It would also accept a body that returns `false` and empties the account.

Replace the `ensures` clause of `withdraw`. Describe both outcomes: when each happens, what the result is, and what the balance is afterward. Don’t change any body.

### Hints
- There are two outcomes, so the clause has the form `(...) ⊎ (...)`.
- Each side needs three facts joined with `×`: the condition, the result as `result ≡ true` or `result ≡ false`, and the new balance.
- For the balance after a withdrawal, write `balance.new + amount ≡ balance.old`. Don’t forget to say that a refusal changes nothing.

### Starter
```rattle
#[total]
pub fn solve(start: u8, amount: u8) -> u8
    ensures { result ≡ cond (leb amount start) (start - amount) 255 }
{
    #[total]
    fn withdraw(balance: &mut u8, amount: u8) -> bool
        ensures { balance.new ≤ balance.old }
    {
        if amount <= *balance {
            *balance -= amount;
            true
        } else {
            false
        }
    }

    let mut balance = start;
    if withdraw(&mut balance, amount) { balance } else { 255 }
}
```

### Solution
```rattle
#[total]
pub fn solve(start: u8, amount: u8) -> u8
    ensures { result ≡ cond (leb amount start) (start - amount) 255 }
{
    #[total]
    fn withdraw(balance: &mut u8, amount: u8) -> bool
        ensures {
            ((amount ≤ balance.old) × (result ≡ true) × (balance.new + amount ≡ balance.old))
            ⊎ ((balance.old < amount) × (result ≡ false) × (balance.new ≡ balance.old))
        }
    {
        if amount <= *balance {
            *balance -= amount;
            true
        } else {
            false
        }
    }

    let mut balance = start;
    if withdraw(&mut balance, amount) { balance } else { 255 }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(start, amount):
    return start - amount if amount <= start else 255

def cases():
    return [dict(zip(['start', 'amount'], values)) for values in [
        (9, 4),
        (4, 9),
        (0, 0),
        (255, 255),
        (255, 0),
        (0, 1),
        (7, 7),
    ]]

def build():
    return Problem(slug="withdrawal_contract", title='Write the contract of a withdrawal', difficulty="hard",
                   summary='Describe both outcomes of a function that changes a balance or refuses.',
                   params=['start', 'amount'], reference=reference, functional_cases=cases)
```

### Editorial
Each side of the “or” is one row of a table: when, what you get back, and what changed. Clauses in this form are easy to review, because you can check the rows one at a time and ask whether a row is missing.

`solve` doesn’t need the last fact, that a refusal leaves the balance alone, since it returns 255 in that case. The checker accepts your clause without it. Write it anyway. The next caller will try again with a smaller amount, and will need to know that nothing was lost.

The condition matters as well. Without `balance.old < amount`, a bank that always refuses would meet the contract.

```rattle
#[total]
pub fn solve(start: u8, amount: u8) -> u8
    ensures { result ≡ cond (leb amount start) (start - amount) 255 }
{
    #[total]
    fn withdraw(balance: &mut u8, amount: u8) -> bool
        ensures {
            ((amount ≤ balance.old) × (result ≡ true) × (balance.new + amount ≡ balance.old))
            ⊎ ((balance.old < amount) × (result ≡ false) × (balance.new ≡ balance.old))
        }
    {
        if amount <= *balance {
            *balance -= amount;
            true
        } else {
            false
        }
    }

    let mut balance = start;
    if withdraw(&mut balance, amount) { balance } else { 255 }
}
```

## From a sentence to a contract
id: contract_from_words
minutes: 12
summary: Turn a requirement into clauses, and let small callers test them.
concepts: specification, ensures, test callers

So far most contracts were given to you. At work you start with a sentence instead, such as this one: “Seat the guests of a group, as long as chairs are free.” Before you write the clauses, write down a few answers that everybody agrees on:

| Guests | Chairs | Taken | Seated | Why |
|---|---|---|---|---|
| 4 | 10 | 3 | 4 | Enough room |
| 9 | 10 | 3 | 7 | Only 7 chairs are free |
| 2 | 10 | 10 | 0 | Full house |

Each row can become a small function that has to prove its answer. It sees only the contract, so it tests the contract and not the body.

```rattle
#[total]
fn seat(guests: u8, chairs: u8, taken: u8) -> u8
    requires { taken ≤ chairs }
    ensures { result ≡ min guests (chairs - taken) }
{
    let free = chairs - taken;
    if guests < free { guests } else { free }
}

#[total]
fn enough_room() -> u8
    ensures { result ≡ 4 }
{
    seat(4, 10, 3)
}

#[total]
fn some_wait() -> u8
    ensures { result ≡ 7 }
{
    seat(9, 10, 3)
}

#[total]
fn full_house() -> u8
    ensures { result ≡ 0 }
{
    seat(2, 10, 10)
}

#[unconfined]
fn main() {
    println!("{} {} {}", enough_room(), some_wait(), full_house());
}
```

**Expected output**

```text
4 7 0
```

**Step by step**

1. The sentence has two parts: nobody sits without a chair, and no chair stays free while someone waits. `min` says both at once.
2. `requires` covers what the sentence takes for granted: no more chairs are taken than there are.
3. The three small functions stand for the rows of the table. Each proves its number from the clauses of `seat`.

**Test a weak version.** Write only `ensures { result ≤ guests }`. `seat` still passes, and `enough_room` fails. So do the other two callers. The checker shows a value that the clause allows, such as 0 where 4 is right. A body that seats nobody would keep this promise too.

**How to get from words to clauses**

1. Write a table of answers. Include the boundaries: zero, equal values and the largest value.
2. Say what the caller must guarantee. Put only that into `requires`.
3. Write the result as an equation if there is a simple one. Otherwise list the properties that hold, until only one answer is left for each row.
4. Ask of each clause: which wrong program does it exclude? A clause without an answer can go.

**Rows aren’t a proof of the sentence.** They catch a contract that says too little for these inputs. Whether the clauses mean what the sentence means is still for a person to judge.

**Predict** · Somebody writes `ensures { (result ≤ guests) × (result ≤ chairs - taken) }`. Which rows still pass?

<details><summary>Show the reasoning</summary>

Only the full house. There the second part leaves 0 as the only answer. In the other two rows every smaller number is allowed as well, so a body that returns 0 would be fine.

</details>

## Write the contract of a late fee
id: late_fee_contract
difficulty: medium
minutes: 10
summary: The body is right. State what it promises, precisely enough for its callers.
concepts: specification, postconditions, boundaries

A library charges for books that come back late:

> The first `grace` days are free. Each day after that costs one coin. Nobody pays more than 30 coins.

The body of `solve` does this. Its contract says `ensures { ⊤ }`, which is always true and promises nothing. Replace it.

For each test case, a caller has to prove the right answer from your contract alone. For example, it has to know that 9 days with 7 free days cost 2 coins. Every pair of days and grace days is allowed, so callers may pass any two bytes.

You can write one `ensures`, and join several facts with `×`.

### Hints
- Make a table first: 9 days with 7 free, 7 with 7, 3 with 7, 200 with 0. What does each cost?
- In a contract, `days - grace` on natural numbers stops at 0. Which rows does that settle?
- Now only the limit is missing. Which function gives the smaller of two numbers?

### Starter
```rattle
#[total]
pub fn solve(days: u8, grace: u8) -> u8
    ensures { ⊤ }
{
    if days <= grace {
        return 0;
    }
    let late = days - grace;
    if late < 30 { late } else { 30 }
}
```

### Solution
```rattle
#[total]
pub fn solve(days: u8, grace: u8) -> u8
    ensures { result ≡ min (days - grace) 30 }
{
    if days <= grace {
        return 0;
    }
    let late = days - grace;
    if late < 30 { late } else { 30 }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(days, grace):
    return min(max(days - grace, 0), 30)

def cases():
    return [dict(zip(['days', 'grace'], values)) for values in [
        (9, 7),
        (7, 7),
        (3, 7),
        (8, 7),
        (37, 7),
        (38, 7),
        (200, 0),
        (0, 0),
        (0, 255),
        (255, 254),
    ]]

def build():
    return Problem(slug="late_fee_contract", title='Write the contract of a late fee', difficulty="medium",
                   summary='The body is right. State what it promises, precisely enough for its callers.',
                   params=['days', 'grace'], reference=reference, functional_cases=cases)
```

### Editorial
`min (days - grace) 30` covers all three sentences. Subtraction of natural numbers stops at 0, so the free days need no case of their own.

You could also list the cases, one for each branch of the body. That is longer, and it repeats the code. The equation is easier to compare with the rule of the library.

A contract such as `result ≤ 30` is true, and the body keeps it. The first caller already fails, because it can’t tell 2 from 30. A `requires { grace ≤ days }` would make the proof easier and turn callers away who return a book on time.

```rattle
#[total]
pub fn solve(days: u8, grace: u8) -> u8
    ensures { result ≡ min (days - grace) 30 }
{
    if days <= grace {
        return 0;
    }
    let late = days - grace;
    if late < 30 { late } else { 30 }
}
```

## Test a definition before you trust it
id: tested_definition
minutes: 14
summary: Check a definition in a specification on examples and with a small law.
concepts: specification, definitions, refl, lemmas

When a contract calls a function from `specs/Lib.antt`, that definition becomes part of the promise. A mistake in it is a mistake in the contract, and the checker will then help you prove the wrong thing. So test definitions as you test code. In AnTT a test is a small lemma, and it runs when the program is checked.

The function below finds the longest streak of days without an accident. A 0 is a day without one.

```rattle
#[total]
fn best_streak(days: &[u8]) -> u8
    requires { length days.now < 256 }
    ensures { result ≡ specs.longest 0 days.now }
{
    let mut best = 0;
    let mut run = 0;
    for &x in days {
        if x == 0 {
            run += 1;
            if run > best { best = run; }
        } else {
            run = 0;
        }
    }
    best
}

#[unconfined]
fn main() {
    println!("{}", best_streak(&[0, 3, 0, 0, 5]));
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌+◌, max
from native.Bool use eqb
from std.Bool use cond
from std.List use List, [], ◌∷◌

abbrev pub longest : ℕ → List ℕ → ℕ
longest run [] = run
longest run (x ∷ rest) = max run (cond (eqb x 0) (longest (run + 1) rest) (longest 0 rest))

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌+◌, ◌≡◌, ◌≤◌, max
from Rattle.dock.crate.given use best_streak-given
from Rattle.dock.specs use longest
from native.List use length

abbrev pub best_streak {𝓁} : best_streak-given {𝓁, _}
best_streak = record {
  loop-x = λ now. (now.run ≤ now.best) × (now.best + length now.x-iterator ≤ length now.days.now)
      × (max now.best (longest now.run now.x-iterator) ≡ longest 0 now.days.now);
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ℕ, List, [], ◌∷◌, ◌≡◌, ◌≤◌, ◌+◌
from Rattle.dock.specs use longest
from native.List use length
from std.Path use refl
from Rattle.core.specs.Lemmas.Auto use auto

two-of-five : longest 0 (0 ∷ 3 ∷ 0 ∷ 0 ∷ 5 ∷ []) ≡ 2
two-of-five = refl

no-days : longest 0 [] ≡ 0
no-days = refl

pub at-most-all : (run : ℕ) (days : List ℕ) → longest run days ≤ run + length days
at-most-all run [] = grind
at-most-all run (x ∷ rest) = grind (at-most-all (run + 1) rest, at-most-all 0 rest)

pub ruleset default_tactic = (auto, at-most-all)
```

**Expected output**

```text
2
```

**Step by step**

1. `longest run days` carries the streak that is running now. A 0 makes it longer, any other day starts again from 0, and `max` keeps the best value seen.
2. `two-of-five` is a test. Both sides compute to a number, and `refl` proves that they are the same number. A wrong expectation is an error when you check the file.
3. `no-days` tests the boundary, an empty list.
4. `at-most-all` is a **law**, a fact that has to hold for every list if the definition means what you think. A streak can’t be longer than the running one plus all days left. Its proof is an induction, because no list of examples covers every list.

**What to test**

| Test | What it finds |
|---|---|
| The empty list, and one item | A wrong first case |
| An example worked out by hand from the sentence, not from the code | A definition that repeats the mistake in the code |
| A case with a tie, or with the interesting item at the end | A streak that is only counted when it is broken |
| A law for every list | Whatever the examples missed |

The second row matters most. If you copy the loop into a definition, the proof succeeds and tells you only that the two copies agree. A definition should be simpler than the code, or it should at least be tested against numbers that came from somewhere else.

**Predict** · Suppose the first case were `longest _ [] = 0`. Which test would fail?

<details><summary>Show the reasoning</summary>

Neither example. In `two-of-five` the best streak ends before the list does, and `max` has already kept it. A list such as `[1, 0]` ends in its best streak, but `max run` is only taken before each day, so the last day is lost. The two tests here miss it. The third row of the table asks for exactly this case.

</details>

## Specify the largest fall in a price
id: largest_fall
difficulty: hard
minutes: 30
summary: Write a definition, test it and use it as the contract of a finished function.
concepts: specification, definitions, loop invariant, contracts

Investors ask how bad a bad time can get:

> The **largest fall** of a list of prices is the greatest difference between a price and a later one that is lower. If the price never falls, it is 0.

For `[50, 80, 60, 90, 40, 70]` it is 50, from 90 down to 40. The body of `solve` computes it in one pass and is right. Its contract says `ensures { ⊤ }`, which promises nothing.

1. Complete the definition `fall` in `specs/Lib.antt`. `fall high prices` is the largest fall when `high` is the highest price seen so far.
2. Use it in the contract of `solve`.
3. Write the loop invariant that connects the two.
4. Test your definition. `proofs/Lib.antt` has one example, worked out by hand. Add a second one of your own, where the highest price comes last.

For each test case, a caller has to prove the right answer from your contract alone. So a definition that is wrong can’t pass, even if you prove that the code agrees with it.

### Hints
- With no prices left, the fall is 0. With a price `x`, there are two candidates: the fall from `high` to `x`, and the largest fall in the rest.
- `high - x` stops at 0 when `x` is the higher one. For the rest, the highest price so far is `max high x`.
- An example is a claim that `refl` proves, since both sides compute to the same number. If the checker rejects it, the definition is wrong, or your arithmetic.
- Before the loop, no price has been seen, so `high` is 0.
- The invariant has the same shape as for a running maximum: `max` of the worst fall so far and the largest fall still to come is the answer for all prices.

### Starter
```rattle
#[total]
pub fn solve(prices: &[u8]) -> u8
    ensures { ⊤ }
{
    let mut high = 0;
    let mut worst = 0;
    for &x in prices {
        if x > high {
            high = x;
        } else if high - x > worst {
            worst = high - x;
        }
    }
    worst
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌-◌, max
from std.List use List, [], ◌∷◌

abbrev pub fall : ℕ → List ℕ → ℕ
fall _ [] = 0
fall high (x ∷ rest) = 0

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ◌≡◌, refl
from std.List use List, [], ◌∷◌
from Rattle.dock.specs use fall
pub from Rattle.core.specs.Lemmas.Auto use auto as default_tactic

example : fall 0 (50 ∷ 80 ∷ 60 ∷ []) ≡ 20
example = refl
//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌, max
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use fall

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-x = λ now. now.worst ≡ now.worst;
}
```

### Solution
```rattle
#[total]
pub fn solve(prices: &[u8]) -> u8
    ensures { result ≡ specs.fall 0 prices.now }
{
    let mut high = 0;
    let mut worst = 0;
    for &x in prices {
        if x > high {
            high = x;
        } else if high - x > worst {
            worst = high - x;
        }
    }
    worst
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌-◌, max
from std.List use List, [], ◌∷◌

abbrev pub fall : ℕ → List ℕ → ℕ
fall _ [] = 0
fall high (x ∷ rest) = max (high - x) (fall (max high x) rest)

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ◌≡◌, refl
from std.List use List, [], ◌∷◌
from Rattle.dock.specs use fall
pub from Rattle.core.specs.Lemmas.Auto use auto as default_tactic

example : fall 0 (50 ∷ 80 ∷ 60 ∷ []) ≡ 20
example = refl

rising : fall 0 (70 ∷ 60 ∷ 90 ∷ []) ≡ 10
rising = refl
//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌, max
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use fall

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-x = λ now. max now.worst (fall now.high now.x-iterator) ≡ fall 0 now.prices.now;
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(prices):
    return max([a - b for i, a in enumerate(prices) for b in prices[i + 1:]] + [0])

def cases():
    return [dict(zip(['prices'], values)) for values in [
        ([50, 80, 60, 90, 40, 70],),
        ([],),
        ([9],),
        ([1, 2, 3],),
        ([3, 2, 1],),
        ([255, 0],),
        ([10, 4, 20, 15, 30, 26],),
        ([7, 7, 7],),
    ]]

def build():
    return Problem(slug="largest_fall", title='Specify the largest fall in a price', difficulty="hard",
                   summary='Write a definition, test it and use it as the contract of a finished function.',
                   params=['prices'], reference=reference, functional_cases=cases)
```

### Editorial
The definition goes through the prices once and carries the highest one, as the loop does. That makes the invariant short. It also means that a mistake in your idea could sit in both places. The callers test the definition against answers that were worked out another way, by comparing every pair of prices.

A definition that is closer to the sentence would say: for each price, take the largest difference to a later one, and then take the maximum of those. It is easier to trust and harder to connect with the loop. In a larger project you would write that one in the contract and prove a lemma that both definitions agree.

```rattle
#[total]
pub fn solve(prices: &[u8]) -> u8
    ensures { result ≡ specs.fall 0 prices.now }
{
    let mut high = 0;
    let mut worst = 0;
    for &x in prices {
        if x > high {
            high = x;
        } else if high - x > worst {
            worst = high - x;
        }
    }
    worst
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌-◌, max
from std.List use List, [], ◌∷◌

abbrev pub fall : ℕ → List ℕ → ℕ
fall _ [] = 0
fall high (x ∷ rest) = max (high - x) (fall (max high x) rest)

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ◌≡◌, refl
from std.List use List, [], ◌∷◌
from Rattle.dock.specs use fall
pub from Rattle.core.specs.Lemmas.Auto use auto as default_tactic

example : fall 0 (50 ∷ 80 ∷ 60 ∷ []) ≡ 20
example = refl

rising : fall 0 (70 ∷ 60 ∷ 90 ∷ []) ≡ 10
rising = refl
//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌, max
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use fall

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-x = λ now. max now.worst (fall now.high now.x-iterator) ≡ fall 0 now.prices.now;
}
```

## Describe a list by how it is built
id: list_contracts
minutes: 14
summary: Write a definition for a result with many items, and test it with callers.
concepts: specification, recursion, lists, test callers

“The result is the smaller of two numbers” is easy to write as a clause. A list has many items, their order and a length, and a contract has to settle all of them. The shortest way is often a recursive definition that builds the list you expect: what comes first, and what follows for the rest of the input.

This function turns a list of readings into the list of the highest readings so far, as a max-hold display shows it.

```rattle
#[total]
fn running_peaks(data: &[u8]) -> Vec<u8>
    ensures { result ≡ specs.peaks 0 data.now }
{
    let mut out = Vec::new();
    let mut high = 0;
    for &x in data {
        if x > high {
            high = x;
        }
        out.push(high);
    }
    out
}

#[total]
fn small_case() -> Vec<u8>
    ensures { result ≡ 3 ∷ 3 ∷ 7 ∷ [] }
{
    running_peaks(&[3, 1, 7])
}

#[unconfined]
fn main() {
    println!("{:?}", small_case());
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, max
from std.List use List, [], ◌∷◌

abbrev pub peaks : ℕ → List ℕ → List ℕ
peaks _ [] = []
peaks high (x ∷ rest) = max high x ∷ peaks (max high x) rest

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌
from Rattle.dock.crate.given use running_peaks-given
from Rattle.dock.specs use peaks
from std.List use ◌++◌

abbrev pub running_peaks {𝓁} : running_peaks-given {𝓁, _}
running_peaks = record {
  loop-x = λ now. now.out ++ peaks now.high now.x-iterator ≡ peaks 0 now.data.now;
}

//@ proofs/Lib.antt
pub from Rattle.core.specs.Lemmas.Auto use auto
from std.List use append-nil, append_assoc

pub ruleset default_tactic = (auto, append-nil, append_assoc)
```

**Expected output**

```text
[3, 3, 7]
```

**Step by step**

1. `peaks high data` is the display for the rest of the data when `high` was the highest reading so far. With no data left, nothing is shown. For a reading `x`, the display shows the larger of the two, and that number is carried on.
2. `small_case` is a caller that tests the contract. It must prove the whole list `3 ∷ 3 ∷ 7 ∷ []` and sees only the clause of `running_peaks`.
3. The invariant is the usual one for a loop that builds a vector: what is written so far, followed by what the definition still produces, is the full result.

**How to find the definition**

1. Write one example by hand: `[3, 1, 7]` gives `[3, 3, 7]`.
2. What does the result look like for an empty list?
3. Remove the first item of the input. What part of the result does it decide?
4. Does the rest of the result depend on anything that came before? If so, give the definition one more argument that carries it. Here that is `high`.

| The result has | Shape of the case for `x ∷ rest` |
|---|---|
| One item for each input item | `f x ∷ all rest` |
| Only some of the items | `cond (test x) (x ∷ some rest) (some rest)` |
| Items that depend on earlier ones | `g carry x ∷ f (new carry) rest` |

**Predict** · Suppose the clause said only that the result is as long as the input and never falls. Would `small_case` still be proved?

<details><summary>Show the reasoning</summary>

No. `[0, 0, 0]` has three items and never falls, so the caller can’t rule it out.

</details>

## Specify a log of changes
id: changes_contract
difficulty: hard
minutes: 30
summary: Define the list that a finished function returns, precisely enough for its callers.
concepts: specification, recursion, lists, loop invariant

A sensor reports a reading every second, and most of them repeat the last one. To save space, a logger keeps only the changes:

> The first reading is kept. After that, a reading is kept if it differs from the one just before it.

For `[4, 4, 7, 7, 4]` the log is `[4, 7, 4]`. The body of `solve` is right, and its contract says `ensures { ⊤ }`.

1. Complete the definitions in `specs/Lib.antt`. `changes readings` is the log for a whole list, and `after last readings` is the log for the rest when `last` was the reading just before.
2. Use `changes` in the contract of `solve`.
3. Write the loop invariant.

For each test case, a caller has to prove the whole log from your contract alone.

### Hints
- `changes` always keeps the first reading. What follows is the log of the rest, after that reading.
- `after last (x ∷ rest)` has two cases. `cond (eqb x last) a b` is `a` if they are equal and `b` otherwise. In both cases, `x` is the reading just before the rest.
- The loop has two situations: nothing read yet, or a last reading. `cond now.started a b` tells them apart, where `a` is the log still to come after `now.last`.
- The invariant then says that `now.out ++ cond now.started (...) (...)` is the log of all readings.

### Starter
```rattle
#[total]
pub fn solve(readings: &[u8]) -> Vec<u8>
    ensures { ⊤ }
{
    let mut out = Vec::new();
    let mut started = false;
    let mut last = 0;
    for &x in readings {
        if !started || x != last {
            out.push(x);
        }
        started = true;
        last = x;
    }
    out
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ
from native.Bool use eqb
from std.Bool use cond
from std.List use List, [], ◌∷◌

abbrev pub after : ℕ → List ℕ → List ℕ
after last [] = []
after last (x ∷ rest) = []

abbrev pub changes : List ℕ → List ℕ
changes [] = []
changes (x ∷ rest) = []

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌
from std.Bool use cond
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use after, changes
from std.List use ◌++◌

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-x = λ now. now.out ≡ now.out;
}

//@ proofs/Lib.antt
pub from Rattle.core.specs.Lemmas.Auto use auto
from std.List use append-nil, append_assoc

pub ruleset default_tactic = (auto, append-nil, append_assoc)
```

### Solution
```rattle
#[total]
pub fn solve(readings: &[u8]) -> Vec<u8>
    ensures { result ≡ specs.changes readings.now }
{
    let mut out = Vec::new();
    let mut started = false;
    let mut last = 0;
    for &x in readings {
        if !started || x != last {
            out.push(x);
        }
        started = true;
        last = x;
    }
    out
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ
from native.Bool use eqb
from std.Bool use cond
from std.List use List, [], ◌∷◌

abbrev pub after : ℕ → List ℕ → List ℕ
after last [] = []
after last (x ∷ rest) = cond (eqb x last) (after x rest) (x ∷ after x rest)

abbrev pub changes : List ℕ → List ℕ
changes [] = []
changes (x ∷ rest) = x ∷ after x rest

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌
from std.Bool use cond
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use after, changes
from std.List use ◌++◌

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-x = λ now. now.out ++ cond now.started (after now.last now.x-iterator) (changes now.x-iterator)
      ≡ changes now.readings.now;
}

//@ proofs/Lib.antt
pub from Rattle.core.specs.Lemmas.Auto use auto
from std.List use append-nil, append_assoc

pub ruleset default_tactic = (auto, append-nil, append_assoc)
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(readings):
    return [x for i, x in enumerate(readings) if i == 0 or readings[i - 1] != x]

def cases():
    return [dict(zip(['readings'], values)) for values in [
        ([4, 4, 7, 7, 4],),
        ([],),
        ([0],),
        ([0, 0, 0],),
        ([1, 2, 3],),
        ([255, 255, 0, 0, 255],),
        ([5, 6, 5, 6],),
    ]]

def build():
    return Problem(slug="changes_contract", title='Specify a log of changes', difficulty="hard",
                   summary='Define the list that a finished function returns, precisely enough for its callers.',
                   params=['readings'], reference=reference, functional_cases=cases)
```

### Editorial
The first reading needs care. A definition that starts with “the last reading was 0” drops a first reading of 0, and the case `[0]` catches it. The body has the same problem, and its variable `started` solves it. In the definition, two functions do: `changes` for the start and `after` for everything else.

The invariant shows the same two situations. Before the first pass `started` is false, and the log still to come is `changes` of everything.

Notice what the contract makes plain: the log forgets how long each reading lasted, so nobody can restore the readings from it. A real logger keeps the times too.

```rattle
#[total]
pub fn solve(readings: &[u8]) -> Vec<u8>
    ensures { result ≡ specs.changes readings.now }
{
    let mut out = Vec::new();
    let mut started = false;
    let mut last = 0;
    for &x in readings {
        if !started || x != last {
            out.push(x);
        }
        started = true;
        last = x;
    }
    out
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ
from native.Bool use eqb
from std.Bool use cond
from std.List use List, [], ◌∷◌

abbrev pub after : ℕ → List ℕ → List ℕ
after last [] = []
after last (x ∷ rest) = cond (eqb x last) (after x rest) (x ∷ after x rest)

abbrev pub changes : List ℕ → List ℕ
changes [] = []
changes (x ∷ rest) = x ∷ after x rest

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌
from std.Bool use cond
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use after, changes
from std.List use ◌++◌

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-x = λ now. now.out ++ cond now.started (after now.last now.x-iterator) (changes now.x-iterator)
      ≡ changes now.readings.now;
}

//@ proofs/Lib.antt
pub from Rattle.core.specs.Lemmas.Auto use auto
from std.List use append-nil, append_assoc

pub ruleset default_tactic = (auto, append-nil, append_assoc)
```

## Say what stays the same
id: frame_condition
minutes: 14
summary: Promise that a change to one item leaves the others alone.
concepts: frame condition, mutable slices, set, quantifiers

“Set bin 1 to 40” sounds complete. A lawyer would ask about the other bins. So does the checker: a contract that only mentions bin 1 allows a body that erases the rest.

A promise about what doesn’t change is called a **frame condition**. People forget it more often than any other clause.

```rattle
ghost { from native.List use set };

#[total]
fn restock(bins: &mut [u8], place: usize, count: u8)
    requires { place < length bins.old }
    ensures { bins.new ≡ set bins.old place count }
{
    bins[place] = count;
}

#[total]
fn first_after_restock() -> u8
    ensures { result ≡ 5 }
{
    let mut bins = [5u8, 6, 7];
    restock(&mut bins, 1, 40);
    bins[0]
}

#[unconfined]
fn main() {
    println!("{}", first_after_restock());
}
```

**Expected output**

```text
5
```

**Step by step**

1. `ghost { from native.List use set };` imports a name for the contracts in this file. `set xs i v` is the list `xs` with item `i` replaced by `v`.
2. The clause is one equation about the whole list. It covers the changed bin, the other bins and the length.
3. `first_after_restock` changes bin 1 and reads bin 0. It can promise 5, because the equation says that bin 0 is untouched.

**Two ways to write it**

| Form | Clause |
|---|---|
| One equation | `bins.new ≡ set bins.old place count` |
| Point by point | The new item, then `(i : ℕ) → i ≢ place → get_elem? bins.new i ≡ get_elem? bins.old i` |

`get_elem? xs i` is `Some v` if position `i` holds `v`, and `None` past the end. Read the second form as “for every `i`, if `i` isn’t `place`, then the items at `i` are equal”. Use the equation if you can. Use the second form if a body changes several places and no single `set` describes it.

**Where to look for a missing frame.** Go through everything that the function could change:

- Other items of a list, and its length
- Other fields of a struct behind `&mut self`
- The state after a failure. Is it the old state, or a half-finished one?

**Predict** · A method on a `Bin { used, size }` promises only `self.new.used ≡ 0`. What could a wrong body do?

<details><summary>Show the reasoning</summary>

It could change `size` to anything, even 0. Add `self.new.size ≡ self.old.size`. You met this in the exercise with the bin’s type invariant, where the second delivery couldn’t be proved without it.

</details>

## Protect the neighbors
id: frame_repair
difficulty: medium
minutes: 10
summary: Add the frame condition that lets a caller read an untouched slot.
concepts: frame condition, quantifiers, arrays

A panel has three lamps with a brightness each. `solve` sets the lamp in the middle and then returns the brighter one of the first lamp and the middle lamp.

`put` promises the new value at `place` and nothing about the other lamps, so `solve` knows nothing about the first lamp after the call. Add the missing promise to the clause of `put`. Leave all bodies alone.

You can use the equation with `set` or the form for every position. The file `specs/Lib.antt` brings in both names, so write `specs.set` and `specs.get_elem?`.

### Hints
- Which lamp does `solve` read that `put` didn’t write?
- Point by point: for every `other : ℕ`, if `other ≢ place`, then the old and the new item there are equal.
- Or say it all in one equation: the new panel is the old one with one item `set`. The lesson has that form.

### Starter
```rattle
#[total]
pub fn solve(left: u8, middle: u8, wanted: u8) -> u8
    ensures { result ≡ max left wanted }
{
    #[total]
    fn put(panel: &mut [u8; 3], place: usize, value: u8)
        requires { place < 3 }
        ensures { specs.get_elem? panel.new place ≡ Some value }
    {
        panel[place] = value;
    }

    let mut panel = [left, middle, 0];
    put(&mut panel, 1, wanted);
    if panel[0] < panel[1] { panel[1] } else { panel[0] }
}

//@ specs/Lib.antt
pub from native.List use get_elem?, set
```

### Solution
```rattle
#[total]
pub fn solve(left: u8, middle: u8, wanted: u8) -> u8
    ensures { result ≡ max left wanted }
{
    #[total]
    fn put(panel: &mut [u8; 3], place: usize, value: u8)
        requires { place < 3 }
        ensures { panel.new ≡ specs.set panel.old place value }
    {
        panel[place] = value;
    }

    let mut panel = [left, middle, 0];
    put(&mut panel, 1, wanted);
    if panel[0] < panel[1] { panel[1] } else { panel[0] }
}

//@ specs/Lib.antt
pub from native.List use get_elem?, set
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(left, middle, wanted):
    return max(left, wanted)

def cases():
    return [dict(zip(['left', 'middle', 'wanted'], values)) for values in [
        (9, 1, 4),
        (1, 9, 4),
        (0, 0, 0),
        (255, 0, 254),
        (0, 255, 1),
        (5, 5, 5),
    ]]

def build():
    return Problem(slug="frame_repair", title='Protect the neighbors', difficulty="medium",
                   summary='Add the frame condition that lets a caller read an untouched slot.',
                   params=['left', 'middle', 'wanted'], reference=reference, functional_cases=cases)
```

### Editorial
The old clause was true, and it answered the question “what did you write?” The caller had another question: “what did you leave alone?”

The equation with `set` answers both, and it also says that the panel still has three lamps. The point-by-point form reads `(specs.get_elem? panel.new place ≡ Some value) × ((other : ℕ) → other ≢ place → specs.get_elem? panel.new other ≡ specs.get_elem? panel.old other)`. It is longer and useful when no single operation describes the change.

In Rust the only protection here is that somebody reads the body of `put`. With the frame in the contract, the body can change and `solve` stays proved.

```rattle
#[total]
pub fn solve(left: u8, middle: u8, wanted: u8) -> u8
    ensures { result ≡ max left wanted }
{
    #[total]
    fn put(panel: &mut [u8; 3], place: usize, value: u8)
        requires { place < 3 }
        ensures { panel.new ≡ specs.set panel.old place value }
    {
        panel[place] = value;
    }

    let mut panel = [left, middle, 0];
    put(&mut panel, 1, wanted);
    if panel[0] < panel[1] { panel[1] } else { panel[0] }
}

//@ specs/Lib.antt
pub from native.List use get_elem?, set
```

## Nothing gained and nothing lost
id: conservation
minutes: 16
summary: Promise that a total stays the same, and prove what one changed item does to it.
concepts: conservation, contracts, list update, lemmas

Some systems have one rule that matters more than all the others. Money moves between accounts, and the bank’s total stays the same. Boxes move between bins, and none disappears. Such a rule is a **conservation law**, and it makes a strong and short contract: it holds after every call, whether the call did anything or refused.

```rattle
#[total]
fn move_stock(bins: &mut [u8], from: usize, to: usize, count: u8)
    requires { (from < length bins.old) × (to < length bins.old) }
    ensures { specs.total bins.new ≡ specs.total bins.old }
{
    if from == to || bins[from] < count || bins[to] > 255 - count {
        return;
    }
    bins[from] -= count;
    bins[to] += count;
}

#[unconfined]
fn main() {
    let mut bins = [9u8, 4, 250];
    move_stock(&mut bins, 0, 1, 5);
    move_stock(&mut bins, 1, 2, 7);
    println!("{:?}", bins);
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, List, [], ◌∷◌, ◌+◌

abbrev pub total : List ℕ → ℕ
total [] = 0
total (x ∷ rest) = x + total rest

//@ proofs/Lib.antt
from Prim.Native.Nat use zero, suc
from RattleGenerated.Prelude use ℕ, List, [], ◌∷◌, ◌+◌, ◌≡◌, ◌≢◌
from native.List use set, get_elem?
from std.Option use some as Some
from Rattle.dock.specs use total
from Rattle.core.specs.Lemmas.Auto use auto

pub total-set : (xs : List ℕ) (i old new : ℕ) → get_elem? xs i ≡ Some old
    → total (set xs i new) + old ≡ total xs + new
total-set [] i old new found = grind
total-set (x ∷ rest) zero old new found = grind
total-set (x ∷ rest) (suc i) old new found = grind (total-set rest i old new found)

-- A write leaves every other position as it was
pub read-other : (xs : List ℕ) (i j new value : ℕ) → i ≢ j → get_elem? (set xs i new) j ≡ Some value
    → get_elem? xs j ≡ Some value
read-other [] i j new value differ found = grind
read-other (x ∷ rest) zero zero new value differ found = grind
read-other (x ∷ rest) zero (suc j) new value differ found = grind
read-other (x ∷ rest) (suc i) zero new value differ found = grind
read-other (x ∷ rest) (suc i) (suc j) new value differ found = grind (read-other rest i j new value)

pub ruleset default_tactic = (auto, total-set, read-other)
```

**Expected output**

```text
[4, 9, 250]
```

**Step by step**

1. The contract compares one number before and after the call: the total of all bins. The two positions must exist, and nothing else is asked of the caller.
2. The body checks everything before the first write. If the first bin has too few boxes or the second has no room, nothing changes. The second call in `main` is refused for that reason, since 250 + 7 is more than 255.
3. `total-set` says what one changed item does to the total: the new total plus the old item equals the old total plus the new item. It avoids subtraction, which would stop at 0.
4. `read-other` says that a write leaves the other positions alone. The tactic needs it to know that the second bin still has room after the first write.
5. The tactic uses `total-set` twice, once for each changed bin. The `count` taken from one bin is the `count` added to the other, so the two changes cancel out.

**What the law doesn’t say.** A conservation law is strong and still incomplete. Here are bodies that keep it:

| Body | Total | What is wrong |
|---|---|---|
| Do nothing | Same | Every move is refused |
| Move the boxes to the wrong bin | Same | The caller’s bins have the wrong counts |
| Move one box fewer | Same | The caller asked for `count` |

So use it as one clause among others. The other clauses may be long and may change with every version of the program. This one stays, and it is the one to show to an auditor.

**The same bin twice.** Why does the body ask `from == to`? Without that test, the body would still be right: one bin gives `count` away and gets it back. But the room was checked before the first write, so the proof would need one more fact, about reading an item that was just written. Leaving the case out keeps the proof short. A version that reads both bins first and then writes both sums would be worse: with one bin in both roles it creates boxes from nothing. This pair of equal arguments is a famous source of bugs in payment code.

**Predict** · Suppose the last line were `bins[to] = bins[to].saturating_add(count)`, and the check for room were gone. Would the contract still be proved?

<details><summary>Show the reasoning</summary>

No. If the second bin holds 250 and gets 7, `saturating_add` stops at 255. Five boxes arrive and seven left. The checker reports such an input.

</details>

## Transfer coins without losing any
id: transfer_total
difficulty: medium
minutes: 14
summary: Repair a transfer that destroys coins and write the lemma that proves the total stays the same.
concepts: conservation, list update, induction, overflow

A game keeps the coins of each player in a byte. `solve` moves `amount` coins from account `sender` to account `receiver` and returns all accounts.

- If a position doesn’t exist, the sender has too few coins or the receiver has no room, nothing changes.
- The total of all accounts is the same before and after. The contract says so.

For `[9, 4, 250]`, from 0 to 1, with 5 coins, the result is `[4, 9, 250]`. From 0 to 2 with 6 coins, nothing changes, because 250 + 6 is more than 255.

The starter uses `saturating_add`, so coins vanish when the receiver is nearly full. Repair the body. Then complete the lemma `total-set` in `proofs/Lib.antt`, which says what one changed item does to a total. Its proof follows the lesson, so try to write it without looking back.

### Hints
- Before anybody pays, ask whether the coins fit: `book[to] > 255 - amount`. Then an ordinary addition is safe. If sender and receiver are the same, return at once. That case would need a proof of its own.
- `get_elem? xs i ≡ Some old` says that the item at position `i` is `old`. The lemma has the same shape as in the lesson: the new total plus the old item equals the old total plus the new item.
- For the empty list, `grind` finishes. For `x ∷ rest`, split on the position. For position 0, the changed item is the first one, and `grind` can finish. For `suc i`, give `grind` the lemma for `rest` and `i`.

### Starter
```rattle
#[total]
pub fn solve(accounts: &[u8], sender: u8, receiver: u8, amount: u8) -> Vec<u8>
    ensures { specs.total result ≡ specs.total accounts.now }
{
    let mut book = accounts.to_vec();
    let from = sender as usize;
    let to = receiver as usize;
    if from >= book.len() || to >= book.len() {
        return book;
    }
    if book[from] < amount {
        return book;
    }
    book[from] -= amount;
    book[to] = book[to].saturating_add(amount);
    book
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, List, [], ◌∷◌, ◌+◌

abbrev pub total : List ℕ → ℕ
total [] = 0
total (x ∷ rest) = x + total rest

//@ proofs/Lib.antt
from Prim.Native.Nat use zero, suc
from RattleGenerated.Prelude use ℕ, List, [], ◌∷◌, ◌+◌, ◌≡◌, ◌≢◌
from native.List use set, get_elem?
from std.Option use some as Some
from Rattle.dock.specs use total
from Rattle.core.specs.Lemmas.Auto use auto

pub total-set : (xs : List ℕ) (i old new : ℕ) → get_elem? xs i ≡ Some old
    → total (set xs i new) + old ≡ total xs + new
total-set xs i old new found = ?

-- A write leaves every other position as it was
pub read-other : (xs : List ℕ) (i j new value : ℕ) → i ≢ j → get_elem? (set xs i new) j ≡ Some value
    → get_elem? xs j ≡ Some value
read-other [] i j new value differ found = grind
read-other (x ∷ rest) zero zero new value differ found = grind
read-other (x ∷ rest) zero (suc j) new value differ found = grind
read-other (x ∷ rest) (suc i) zero new value differ found = grind
read-other (x ∷ rest) (suc i) (suc j) new value differ found = grind (read-other rest i j new value)

pub ruleset default_tactic = (auto, total-set, read-other)
```

### Solution
```rattle
#[total]
pub fn solve(accounts: &[u8], sender: u8, receiver: u8, amount: u8) -> Vec<u8>
    ensures { specs.total result ≡ specs.total accounts.now }
{
    let mut book = accounts.to_vec();
    let from = sender as usize;
    let to = receiver as usize;
    if from >= book.len() || to >= book.len() {
        return book;
    }
    if from == to || book[from] < amount || book[to] > 255 - amount {
        return book;
    }
    book[from] -= amount;
    book[to] += amount;
    book
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, List, [], ◌∷◌, ◌+◌

abbrev pub total : List ℕ → ℕ
total [] = 0
total (x ∷ rest) = x + total rest

//@ proofs/Lib.antt
from Prim.Native.Nat use zero, suc
from RattleGenerated.Prelude use ℕ, List, [], ◌∷◌, ◌+◌, ◌≡◌, ◌≢◌
from native.List use set, get_elem?
from std.Option use some as Some
from Rattle.dock.specs use total
from Rattle.core.specs.Lemmas.Auto use auto

pub total-set : (xs : List ℕ) (i old new : ℕ) → get_elem? xs i ≡ Some old
    → total (set xs i new) + old ≡ total xs + new
total-set [] i old new found = grind
total-set (x ∷ rest) zero old new found = grind
total-set (x ∷ rest) (suc i) old new found = grind (total-set rest i old new found)

-- A write leaves every other position as it was
pub read-other : (xs : List ℕ) (i j new value : ℕ) → i ≢ j → get_elem? (set xs i new) j ≡ Some value
    → get_elem? xs j ≡ Some value
read-other [] i j new value differ found = grind
read-other (x ∷ rest) zero zero new value differ found = grind
read-other (x ∷ rest) zero (suc j) new value differ found = grind
read-other (x ∷ rest) (suc i) zero new value differ found = grind
read-other (x ∷ rest) (suc i) (suc j) new value differ found = grind (read-other rest i j new value)

pub ruleset default_tactic = (auto, total-set, read-other)
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(accounts, sender, receiver, amount):
    book = list(accounts)
    if max(sender, receiver) < len(book) and book[sender] >= amount:
        book[sender] -= amount
        book[receiver] += amount
        if book[receiver] > 255:
            return accounts
    return book

def cases():
    return [dict(zip(['accounts', 'sender', 'receiver', 'amount'], values)) for values in [
        ([9, 4, 250], 0, 1, 5),
        ([9, 4, 250], 1, 2, 7),
        ([9, 4, 250], 0, 2, 5),
        ([9, 4, 250], 0, 2, 6),
        ([9, 4, 250], 0, 1, 10),
        ([9, 4, 250], 3, 0, 1),
        ([9, 4, 250], 0, 3, 1),
        ([200], 0, 0, 100),
        ([], 0, 0, 0),
        ([0, 0], 0, 1, 0),
    ]]

def build():
    return Problem(slug="transfer_total", title='Transfer coins without losing any', difficulty="medium",
                   summary='Repair a transfer that destroys coins and write the lemma that proves the total stays the same.',
                   params=['accounts', 'sender', 'receiver', 'amount'], reference=reference, functional_cases=cases)
```

### Editorial
The proof goes through the body path by path. When a transfer is refused, the list is the old one. When it goes through, `total-set` applies once for each write.

The test `from == to` is there for the proof. The body would be right without it: the account pays and gets the same coins back. But the check for room looked at the account before it paid, so the proof would need one more fact about reading an item that was just written. A transfer to yourself changes nothing, so returning at once gives the right accounts.

The contract still accepts a body that never moves anything, and only the test cases rule that out. If you want more practice, add a second clause that says what the receiver holds after a successful transfer.

```rattle
#[total]
pub fn solve(accounts: &[u8], sender: u8, receiver: u8, amount: u8) -> Vec<u8>
    ensures { specs.total result ≡ specs.total accounts.now }
{
    let mut book = accounts.to_vec();
    let from = sender as usize;
    let to = receiver as usize;
    if from >= book.len() || to >= book.len() {
        return book;
    }
    if from == to || book[from] < amount || book[to] > 255 - amount {
        return book;
    }
    book[from] -= amount;
    book[to] += amount;
    book
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, List, [], ◌∷◌, ◌+◌

abbrev pub total : List ℕ → ℕ
total [] = 0
total (x ∷ rest) = x + total rest

//@ proofs/Lib.antt
from Prim.Native.Nat use zero, suc
from RattleGenerated.Prelude use ℕ, List, [], ◌∷◌, ◌+◌, ◌≡◌, ◌≢◌
from native.List use set, get_elem?
from std.Option use some as Some
from Rattle.dock.specs use total
from Rattle.core.specs.Lemmas.Auto use auto

pub total-set : (xs : List ℕ) (i old new : ℕ) → get_elem? xs i ≡ Some old
    → total (set xs i new) + old ≡ total xs + new
total-set [] i old new found = grind
total-set (x ∷ rest) zero old new found = grind
total-set (x ∷ rest) (suc i) old new found = grind (total-set rest i old new found)

-- A write leaves every other position as it was
pub read-other : (xs : List ℕ) (i j new value : ℕ) → i ≢ j → get_elem? (set xs i new) j ≡ Some value
    → get_elem? xs j ≡ Some value
read-other [] i j new value differ found = grind
read-other (x ∷ rest) zero zero new value differ found = grind
read-other (x ∷ rest) zero (suc j) new value differ found = grind
read-other (x ∷ rest) (suc i) zero new value differ found = grind
read-other (x ∷ rest) (suc i) (suc j) new value differ found = grind (read-other rest i j new value)

pub ruleset default_tactic = (auto, total-set, read-other)
```

## Ask callers for no more than you need
id: precondition_design
minutes: 12
summary: Find the weakest precondition, and choose between a demand and a check.
concepts: preconditions, weakest precondition, API design

A postcondition should be strong and a precondition weak. Every extra demand makes the function harder to call, and somebody has to prove it at each call.

```rattle
#[total]
fn seats_left(seats: u8, sold: u8, held: u8) -> u8
    requires { sold + held ≤ seats }
    ensures { result + sold + held ≡ seats }
{
    seats - sold - held
}

#[total]
fn try_seats_left(seats: u8, sold: u8, held: u8) -> Option<u8>
    ensures { result ≡ cond (leb (sold + held) seats) (Some (seats - sold - held)) None }
{
    let rest = seats.checked_sub(sold)?;
    rest.checked_sub(held)
}

#[unconfined]
fn main() {
    println!("{} {:?}", seats_left(200, 150, 50), try_seats_left(200, 150, 51));
}
```

**Expected output**

```text
0 None
```

**Step by step**

1. `seats_left` subtracts twice. The two subtractions are safe exactly when `sold + held ≤ seats`. A weaker demand would let a bad call through, and a stronger one would refuse good calls.
2. `try_seats_left` demands nothing. It checks at run time and answers `None` if the numbers don’t work out. Its clause says for which inputs that happens.
3. In the contract, `sold + held` is the real sum, even when it is above 255. In the body, `sold + held` could overflow, so the body subtracts one at a time.

**How to find the weakest precondition.** Start at the end of the body and walk back:

1. Write down what must hold for the last operation. Here it is `held ≤ seats - sold`.
2. Go back one step and express it with the values before that step. Add what that step itself needs, `sold ≤ seats`.
3. Simplify. The two together are `sold + held ≤ seats`.

**Demand it or check it?**

| | `requires` | `Option` or `Result` |
|---|---|---|
| Who does the work | The caller, once, in a proof | The function, on every call |
| Cost at run time | None | A test |
| Fits when | The caller already knows, such as an index from a loop | The value comes from outside: a file, a network, a person |
| A mistake shows up | When you build | When you run |

A useful pattern has both: a check at the edge of the program, and `requires` everywhere inside. The check turns an unknown value into one with a known property, and the inner functions rely on it.

**Predict** · Is `(sold < 100) × (held < 100) × (200 ≤ seats)` also enough for `seats_left`? Is it a good precondition?

<details><summary>Show the reasoning</summary>

It is enough, since the sum is then at most 198. It isn’t good: a hall with 80 seats could never use the function, although the subtraction would be safe. The rule describes one hall instead of what the code needs.

</details>

## Loosen a demanding helper
id: weakest_demand
difficulty: easy
minutes: 8
summary: Weaken a precondition until every honest call is allowed.
concepts: weakest precondition, division, callers

Pack `items` into boxes that hold `width` items each, and return how many boxes you need. Nine items in boxes of four need 3 boxes, and no items need none.

`solve` rounds up by calling `full_boxes` for all items but one. The body of `full_boxes` is right, but its precondition refuses some of the calls that `solve` makes.

Find the weakest precondition that keeps `full_boxes` safe, and leave its body and its `ensures` clause alone. You don’t need to change `solve`.

### Hints
- Which operation in `full_boxes` can fail at all?
- Run the starter. Which call does the checker complain about, and for which values?
- Is a division of 0 items a problem? Are fewer items than one box a problem?

### Starter
```rattle
#[total]
pub fn solve(items: u8, width: u8) -> u8
    requires { 0 < width }
    ensures { result ≡ (items + width - 1) / width }
{
    #[total]
    fn full_boxes(count: u8, size: u8) -> u8
        requires { (0 < size) × (size ≤ count) }
        ensures { result ≡ count / size }
    {
        count / size
    }

    if items == 0 {
        return 0;
    }
    full_boxes(items - 1, width) + 1
}
```

### Solution
```rattle
#[total]
pub fn solve(items: u8, width: u8) -> u8
    requires { 0 < width }
    ensures { result ≡ (items + width - 1) / width }
{
    #[total]
    fn full_boxes(count: u8, size: u8) -> u8
        requires { 0 < size }
        ensures { result ≡ count / size }
    {
        count / size
    }

    if items == 0 {
        return 0;
    }
    full_boxes(items - 1, width) + 1
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(items, width):
    if width == 0:
        raise ValueError("requires 0 < width")
    return (items + width - 1) // width

def cases():
    return [dict(zip(['items', 'width'], values)) for values in [
        (9, 4),
        (8, 4),
        (0, 4),
        (1, 4),
        (255, 1),
        (255, 255),
        (3, 200),
    ]]

def build():
    return Problem(slug="weakest_demand", title='Loosen a demanding helper', difficulty="easy",
                   summary='Weaken a precondition until every honest call is allowed.',
                   params=['items', 'width'], reference=reference, functional_cases=cases)
```

### Editorial
Division fails only for a divisor of 0, so `0 < size` is all that the body needs. The demand `size ≤ count` came from an idea about boxes, “there should be at least one full one”. The function answers 0 there, and that is correct.

A precondition that is too strong doesn’t make the function wrong. It makes correct programs impossible to write. You notice only when a caller fails, so test a contract with callers at the edges: here one item, and fewer items than a box holds.

`items + width - 1` in a body would overflow for large inputs. Subtracting first avoids that, at the price of a separate case for 0.

```rattle
#[total]
pub fn solve(items: u8, width: u8) -> u8
    requires { 0 < width }
    ensures { result ≡ (items + width - 1) / width }
{
    #[total]
    fn full_boxes(count: u8, size: u8) -> u8
        requires { 0 < size }
        ensures { result ≡ count / size }
    {
        count / size
    }

    if items == 0 {
        return 0;
    }
    full_boxes(items - 1, width) + 1
}
```

## Contracts that say less than they seem to
id: misleading_contracts
minutes: 14
summary: Recognize clauses that look strict and accept almost anything.
concepts: audit, patterns, shadowing, vacuous preconditions

A weak contract is easy to overlook when it looks strong. Rattle’s own documentation lists a number of such traps, and the compiler accepts them without a warning. This page shows the four that you are most likely to meet.

```rattle
const LIMIT: u8 = 10;

#[total]
fn looks_strict(_n: u8) -> Option<u8>
    ensures { elim result [ Some LIMIT ↦ ⊤ | None ↦ ⊥ ] }
{
    Some(77)
}

#[total]
fn is_strict(_n: u8) -> Option<u8>
    ensures { result ≡ Some types.LIMIT }
{
    Some(LIMIT)
}

#[total]
fn nobody_can_call(n: u8) -> u8
    requires { (n < 5) × (9 < n) }
    ensures { result ≡ 1000 }
{
    n
}

#[unconfined]
fn main() {
    println!("{:?} {:?}", looks_strict(0), is_strict(0));
}
```

**Expected output**

```text
Some(77) Some(10)
```

**Step by step**

1. **A name in a pattern.** `looks_strict` seems to promise `Some(10)`, and it returns `Some(77)`. In a pattern, a name that isn’t a constructor makes a new variable. So `Some LIMIT` matches every `Some`, and calls what is inside `LIMIT`. `⊤` is the claim that is always true. Write an equation instead, `result ≡ Some types.LIMIT`, or bind a fresh name and compare: `Some k ↦ k ≡ types.LIMIT`.
2. **A precondition that nobody can meet.** No number is below 5 and above 9. From an impossible assumption everything follows, even that a byte is 1000. The function is proved, and no proved code that really runs can call it. The defense is to call it: write one small caller with ordinary values.
3. **Arithmetic that stops at zero.** `result ≡ a - b` looks like “the difference”. For `a < b` it says 0, because a contract’s `-` on natural numbers stops there. If the two may come in either order, say what you want in each. Division has a trap of the same kind: in a contract `a / 0` is 0 and `a % 0` is `a`, while the program must never divide by 0 at all.

| Looks like | Says | Write |
|---|---|---|
| `Some LIMIT ↦ ⊤` | Any `Some` | `result ≡ Some types.LIMIT` |
| `requires { P }`, with `P` impossible | Nothing at all | A caller that proves `P` for real values |
| `result ≡ a - b` | 0 if `a < b` | `result + b ≡ a`, with `requires { b ≤ a }` |
| `result ≡ a / b` | `result ≡ 0` if `b` is 0 | Add `requires { 0 < b }` |

**How to audit a contract.** Work through these four questions:

1. Which body would I hate, and does the clause reject it?
2. Is every name in a pattern a constructor, or a variable that you meant to be new? Is every constant written as `types.NAME`?
3. Does some real caller meet the precondition?
4. If I break the body on purpose, does the build fail?

The last one is quick and catches the most. Change a `+` to a `-` and run the checker. If it still accepts the function, nobody was guarding it.

**Predict** · What does `ensures { elim result [ Some n ↦ n ≡ n | None ↦ ⊤ ] }` promise?

<details><summary>Show the reasoning</summary>

Nothing. Each case is true whatever the function returns. The clause has the shape of a case analysis without its content.

</details>

## Audit a cursor
id: cursor_audit
difficulty: hard
minutes: 18
summary: Find the pattern that shadows a parameter and write the promise it was meant to be.
concepts: audit, elim, shadowing, Option

`last_index` returns the last index of a list with `size` items, or `None` for an empty list. `solve` uses it and promises `size - 1`, which is 0 for an empty list.

The clause of `last_index` looks as if it talked about `size`. The checker accepts `last_index` and rejects `solve`. Find out what the clause really says, then rewrite it so that it fixes the result in both cases. Keep the bodies.

First, try this on the starter: change the body of `last_index` to `Some(200)` and run it. What does that tell you about the clause?

### Hints
- Which `size` does the `Some` arm mean, the parameter or the value inside the `Some`?
- Give the value its own name: `Some last ↦ ...`. How are `last` and `size` related?
- The `None` arm needs a claim too. When does the function return `None`?

### Starter
```rattle
#[total]
pub fn solve(size: u8) -> u8
    ensures { result ≡ size - 1 }
{
    #[total]
    fn last_index(size: u8) -> Option<u8>
        ensures { elim result [ Some size ↦ size ≡ size | None ↦ ⊤ ] }
    {
        if size > 0 { Some(size - 1) } else { None }
    }

    match last_index(size) {
        Some(index) => index,
        None => 0,
    }
}
```

### Solution
```rattle
#[total]
pub fn solve(size: u8) -> u8
    ensures { result ≡ size - 1 }
{
    #[total]
    fn last_index(size: u8) -> Option<u8>
        ensures { elim result [ Some last ↦ last + 1 ≡ size | None ↦ size ≡ 0 ] }
    {
        if size > 0 { Some(size - 1) } else { None }
    }

    match last_index(size) {
        Some(index) => index,
        None => 0,
    }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(size):
    return max(0, size - 1)

def cases():
    return [dict(zip(['size'], values)) for values in [
        (9,),
        (1,),
        (0,),
        (2,),
        (255,),
    ]]

def build():
    return Problem(slug="cursor_audit", title='Audit a cursor', difficulty="hard",
                   summary='Find the pattern that shadows a parameter and write the promise it was meant to be.',
                   params=['size'], reference=reference, functional_cases=cases)
```

### Editorial
In the starter’s clause, the `size` in `Some size` is a new variable that hides the parameter. The arm then says that the value equals itself. With `Some(200)` as its body, `last_index` still passes, and that is the proof that the clause is empty.

The repaired clause has a real claim in each arm. `last + 1 ≡ size` is better than `last ≡ size - 1`, because it also says that `size` isn’t 0. The arm for `None` says that the list was empty. Without it, a body that always returns `None` would pass.

`solve` is the caller that revealed the problem. If nobody had called `last_index` in a proof, the empty clause would still be there.

```rattle
#[total]
pub fn solve(size: u8) -> u8
    ensures { result ≡ size - 1 }
{
    #[total]
    fn last_index(size: u8) -> Option<u8>
        ensures { elim result [ Some last ↦ last + 1 ≡ size | None ↦ size ≡ 0 ] }
    {
        if size > 0 { Some(size - 1) } else { None }
    }

    match last_index(size) {
        Some(index) => index,
        None => 0,
    }
}
```

## Promise when you panic
id: panic_contract
minutes: 12
summary: State the exact condition for a panic, so that total callers can rule it out.
concepts: panics_only_if, total_if, partial functions, callers

`#[total]` says that a function never panics and always ends. With no mark or clause, a caller has to expect a panic, or a call that never returns. Many useful functions lie between the two: they panic for a clear reason and otherwise return. Two clauses say so.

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
3. `half` is total, so it may not panic. At its call `trucks` is 2, and `2 ≡ 0` is false. The panic is ruled out, and `total_if { ⊤ }` says that the call ends. That is all `half` needs, so it may use a function that isn’t marked total.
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

**Chapter check** · A function moves items from one list to another and returns `true` on success. Which clause is most likely missing from its contract?

- What the lists look like when it returns `false`
- That the result is a `bool`
- That the lists exist

<details><summary>Check your answer</summary>

The state after a failure. The type already says that the result is a `bool`, and the references already say that the lists exist. Without the clause a failed call may have lost half of the items.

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

# 16 · Linear types as protocols
Make a forgotten step a compile error and account for every unit of a resource.

## Values that must not get lost
id: linear_values
minutes: 14
summary: Use a type without Drop to make a forgotten step a compile error.
concepts: linear types, Drop, must use, protocols

Some steps come in pairs. What you open you must close, and what you reserve you must confirm or cancel. In most languages a forgotten second step is a bug that you find in production.

In Rattle a type is **linear** unless it says otherwise. A linear value has to be used up. Letting it go out of scope is an error, and you can’t copy it either.

```rattle
struct Seal {
    door: u8,
}

#[total]
fn open(door: u8) -> Seal
    ensures { result.door ≡ door }
{
    Seal { door }
}

#[total]
fn close(seal: Seal) -> u8
    ensures { result ≡ seal.door }
{
    let Seal { door } = seal;
    door
}

#[unconfined]
fn main() {
    let seal = open(7);
    println!("closed door {}", close(seal));
}
```

**Expected output**

```text
closed door 7
```

**Step by step**

1. `Seal` has no `#[derive(Drop)]`, so it is linear. Whoever holds one owes something.
2. `open` hands a seal to its caller, and with it the duty to close the door.
3. `close` takes the seal apart with a pattern that names every field. That is how a linear value ends.

**Forget a step.** Delete the call of `close` in `main`, and print something else. The program doesn’t compile:

```
error: a value that can't be dropped is lost here; pass it on, or give its type `Drop` by a derive or a bound
```

Nothing was proved here, and nobody wrote a contract about closing. The rule is part of the type.

| A type with | Can be copied | Can be forgotten | Fits |
|---|---|---|---|
| `#[derive(Clone, Copy)]` | Yes | Yes | Numbers and small records |
| `#[derive(Drop)]` | No | Yes, and its memory is cleaned up | Most of your own types |
| Neither | No | No | Seals, tickets, reservations, open transactions |

**How does this differ from Rust?** In Rust every value may be dropped at any time. `#[must_use]` gives a warning when a result is ignored, and a **destructor**, code that runs when a value goes out of scope, can clean up. But a destructor can’t report an error or choose between “commit” and “cancel”. A linear type makes the caller choose.

**The price.** Generic code has to say `T: Drop` if it drops a `T`. An early `return` or `?` can’t skip a seal, so each path has to deal with it. That is the point, but it takes some getting used to.

**A gap to know about.** Linear means that safe code can’t lose the value by accident. It can still park it forever, for example in a static or in shared values that point at each other (chapter 22). And a panic ends the process before any later step runs.

**Predict** · Can `close(seal)` be called twice with the same seal?

<details><summary>Show the reasoning</summary>

No. The first call takes ownership, as with any value that isn’t `Copy`. Together the two rules say “exactly once”: moves forbid a second use, and linearity forbids having none.

</details>

## Settle every reservation
id: settle_hold
difficulty: medium
minutes: 16
summary: Give back a linear reservation on the path that forgets it.
concepts: linear types, protocols, early return

A shop reserves items before it asks the customer to pay. If the payment works, the reservation is committed and the stock stays lower. If not, the reservation is canceled and the items go back. Return the stock at the end.

`paid` is 0 if the payment failed. For a stock of 9, an order of 4 and a failed payment, return 9. If the order is larger than the stock, nothing is reserved and the stock stays as it is.

The starter forgets the reservation when the payment fails. Read the error, then deal with the `Hold` on every path. Use the methods and leave them unchanged. Their contracts make sure that you can’t commit an unpaid order.

### Hints
- On which path does the starter lose `hold`?
- `cancel` uses the hold up and returns the stock with the items back in it.
- `cancel` has a precondition. The contract of `reserve` gives you what you need for it.

### Starter
```rattle
#[total]
pub fn solve(stock: u8, order: u8, paid: u8) -> u8
    ensures { result ≡ cond (eqb paid 0) stock (cond (leb order stock) (stock - order) stock) }
{
    struct Hold {
        left: u8,
        taken: u8,
        paid: bool,
    }

    impl Hold {
        #[total]
        fn reserve(stock: u8, count: u8, paid: bool) -> Hold
            requires { count ≤ stock }
            ensures { (result.left + result.taken ≡ stock) × (result.taken ≡ count) × (result.paid ≡ paid) }
        {
            Hold { left: stock - count, taken: count, paid }
        }

        #[total]
        fn commit(self) -> u8
            requires { self.paid ≡ true }
            ensures { result ≡ self.left }
        {
            let Hold { left, taken: _, paid: _ } = self;
            left
        }

        #[total]
        fn cancel(self) -> u8
            requires { (self.paid ≡ false) × (self.left + self.taken < 256) }
            ensures { result ≡ self.left + self.taken }
        {
            let Hold { left, taken, paid: _ } = self;
            left + taken
        }
    }

    if order > stock {
        return stock;
    }
    let hold = Hold::reserve(stock, order, paid != 0);
    if paid == 0 {
        return stock;
    }
    hold.commit()
}
```

### Solution
```rattle
#[total]
pub fn solve(stock: u8, order: u8, paid: u8) -> u8
    ensures { result ≡ cond (eqb paid 0) stock (cond (leb order stock) (stock - order) stock) }
{
    struct Hold {
        left: u8,
        taken: u8,
        paid: bool,
    }

    impl Hold {
        #[total]
        fn reserve(stock: u8, count: u8, paid: bool) -> Hold
            requires { count ≤ stock }
            ensures { (result.left + result.taken ≡ stock) × (result.taken ≡ count) × (result.paid ≡ paid) }
        {
            Hold { left: stock - count, taken: count, paid }
        }

        #[total]
        fn commit(self) -> u8
            requires { self.paid ≡ true }
            ensures { result ≡ self.left }
        {
            let Hold { left, taken: _, paid: _ } = self;
            left
        }

        #[total]
        fn cancel(self) -> u8
            requires { (self.paid ≡ false) × (self.left + self.taken < 256) }
            ensures { result ≡ self.left + self.taken }
        {
            let Hold { left, taken, paid: _ } = self;
            left + taken
        }
    }

    if order > stock {
        return stock;
    }
    let hold = Hold::reserve(stock, order, paid != 0);
    if paid == 0 {
        return hold.cancel();
    }
    hold.commit()
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(stock, order, paid):
    return stock if paid == 0 or order > stock else stock - order

def cases():
    return [dict(zip(['stock', 'order', 'paid'], values)) for values in [
        (9, 4, 0),
        (9, 4, 1),
        (4, 9, 1),
        (4, 9, 0),
        (0, 0, 1),
        (255, 255, 1),
        (255, 255, 0),
    ]]

def build():
    return Problem(slug="settle_hold", title='Settle every reservation', difficulty="medium",
                   summary='Give back a linear reservation on the path that forgets it.',
                   params=['stock', 'order', 'paid'], reference=reference, functional_cases=cases)
```

### Editorial
The starter returns the right number on the failed path, and it is still wrong. A real shop would have sent the reservation to a database, and those four items would stay blocked forever. A test that looks only at the result wouldn’t notice.

The type notices because `Hold` can’t be dropped. The methods that end one are `commit` and `cancel`, and their preconditions decide which of them fits. In one file, a pattern could also take a `Hold` apart. Put the type in a module of its own with private fields, and only its methods can.

The contracts do the arithmetic. `reserve` promises that the two parts add up to the stock. So `cancel` returns exactly the old stock, and the sum fits in a byte.

```rattle
#[total]
pub fn solve(stock: u8, order: u8, paid: u8) -> u8
    ensures { result ≡ cond (eqb paid 0) stock (cond (leb order stock) (stock - order) stock) }
{
    struct Hold {
        left: u8,
        taken: u8,
        paid: bool,
    }

    impl Hold {
        #[total]
        fn reserve(stock: u8, count: u8, paid: bool) -> Hold
            requires { count ≤ stock }
            ensures { (result.left + result.taken ≡ stock) × (result.taken ≡ count) × (result.paid ≡ paid) }
        {
            Hold { left: stock - count, taken: count, paid }
        }

        #[total]
        fn commit(self) -> u8
            requires { self.paid ≡ true }
            ensures { result ≡ self.left }
        {
            let Hold { left, taken: _, paid: _ } = self;
            left
        }

        #[total]
        fn cancel(self) -> u8
            requires { (self.paid ≡ false) × (self.left + self.taken < 256) }
            ensures { result ≡ self.left + self.taken }
        {
            let Hold { left, taken, paid: _ } = self;
            left + taken
        }
    }

    if order > stock {
        return stock;
    }
    let hold = Hold::reserve(stock, order, paid != 0);
    if paid == 0 {
        return hold.cancel();
    }
    hold.commit()
}
```

## Conserve what you pass around
id: linear_resources
minutes: 14
summary: Combine a linear type with contracts so that money is neither lost nor invented.
concepts: linear types, conservation, split and merge

A linear type stops you from losing a value. It doesn’t say anything about what is inside. A contract does. Put the two together and you can state a law such as “no operation creates or destroys money”.

```rattle
struct Coins {
    amount: u8,
}

#[total]
fn split(coins: Coins, part: u8) -> (Coins, Coins)
    requires { part ≤ coins.amount }
    ensures { (result.0.amount ≡ part) × (result.0.amount + result.1.amount ≡ coins.amount) }
{
    let Coins { amount } = coins;
    (Coins { amount: part }, Coins { amount: amount - part })
}

#[total]
fn merge(a: Coins, b: Coins) -> Coins
    requires { a.amount + b.amount < 256 }
    ensures { result.amount ≡ a.amount + b.amount }
{
    let Coins { amount: x } = a;
    let Coins { amount: y } = b;
    Coins { amount: x + y }
}

#[total]
fn deposit(coins: Coins) -> u8
    ensures { result ≡ coins.amount }
{
    let Coins { amount } = coins;
    amount
}

#[unconfined]
fn main() {
    let purse = Coins { amount: 50 };
    let (fare, rest) = split(purse, 20);
    let (tip, rest) = split(rest, 5);
    let driver = merge(fare, tip);
    println!("{} {}", deposit(driver), deposit(rest));
}
```

**Expected output**

```text
25 25
```

**Step by step**

1. `split` uses up one purse and returns two. The clause says that they add up to the old one.
2. `merge` does the reverse. It needs to know that the sum fits in a byte.
3. In `main` each purse is used exactly once. The second `split` takes the `rest` of the first and gives a new `rest`.
4. `deposit` is the only way out. Every coin that was created ends there.

**Who guards what**

| Mistake | Caught by |
|---|---|
| `rest` is forgotten | The type, since `Coins` is linear |
| `purse` is spent twice | The type, since the first use moves it |
| `split` hands out more than it got | The contract of `split` |
| Somebody writes `Coins { amount: 99 }` | Neither, inside the same module |

The last row needs a boundary. Put the type in a module of its own and keep the field private. Then only that module can create coins, and it is the only code that you have to read. In one file, as here, that is a convention.

**Where this pattern helps.** Tickets and seats, bytes in a buffer that is split and joined, tokens that allow a request, memory that an allocator hands out. In each case the total is fixed and the pieces move around.

**Predict** · What happens to a purse with 0 coins? May you forget it?

<details><summary>Show the reasoning</summary>

No. The type doesn’t know that the amount is 0. You could write a function `discard_empty` that takes a purse and asks for `coins.amount ≡ 0`. The caller then proves that nothing is lost.

</details>

**Chapter check** · You want the compiler to reject a program that opens a transaction and forgets to finish it. What do you do?

- Derive `Drop` for `Transaction` and commit in the destructor
- Leave `Drop` out, and give the type a `commit` and a `rollback` that take `self`
- Add a comment to `begin`

<details><summary>Check your answer</summary>

Leave `Drop` out. A caller then has to end each transaction by one of the two methods. With a destructor the program would compile, and a forgotten transaction would be committed without anybody deciding that.

</details>

## Pay and return the change
id: pay_exact
difficulty: hard
minutes: 20
summary: Split and merge linear purses so that a proof accounts for every coin.
concepts: linear types, conservation, contracts

A buyer with `purse` coins pays `price` to a shop that already has `till` coins. Return the shop’s new amount. If the buyer can’t pay, the whole purse goes back and the till stays as it is.

The three helpers are proved, but `split` promises too little, and `solve` loses coins. Fix both:

1. Strengthen the clause of `split` so that a caller knows both amounts.
2. Finish `solve`. Every purse has to end in `merge`, or in `deposit`, which here returns the amount.

`till + purse` always fits in a byte. For a purse of 30, a price of 12 and a till of 5, return 17.

### Hints
- Which purses exist after the call to `split`, and where should each one go?
- The buyer’s change also has to end somewhere. Bind the result of its `deposit` to a name such as `_change`.
- In the branch where the buyer can’t pay, `money` still exists. Use it up there too.

### Starter
```rattle
#[total]
pub fn solve(purse: u8, price: u8, till: u8) -> u8
    requires { purse + till < 256 }
    ensures { result ≡ till + cond (leb price purse) price 0 }
{
    struct Coins {
        amount: u8,
    }

    #[total]
    fn split(coins: Coins, part: u8) -> (Coins, Coins)
        requires { part ≤ coins.amount }
        ensures { result.0.amount ≤ coins.amount }
    {
        let Coins { amount } = coins;
        (Coins { amount: part }, Coins { amount: amount - part })
    }

    #[total]
    fn merge(a: Coins, b: Coins) -> Coins
        requires { a.amount + b.amount < 256 }
        ensures { result.amount ≡ a.amount + b.amount }
    {
        let Coins { amount: x } = a;
        let Coins { amount: y } = b;
        Coins { amount: x + y }
    }

    #[total]
    fn deposit(coins: Coins) -> u8
        ensures { result ≡ coins.amount }
    {
        let Coins { amount } = coins;
        amount
    }

    let money = Coins { amount: purse };
    let shop = Coins { amount: till };
    if price > purse {
        return deposit(shop);
    }
    let (payment, change) = split(money, price);
    deposit(merge(shop, payment))
}
```

### Solution
```rattle
#[total]
pub fn solve(purse: u8, price: u8, till: u8) -> u8
    requires { purse + till < 256 }
    ensures { result ≡ till + cond (leb price purse) price 0 }
{
    struct Coins {
        amount: u8,
    }

    #[total]
    fn split(coins: Coins, part: u8) -> (Coins, Coins)
        requires { part ≤ coins.amount }
        ensures { (result.0.amount ≡ part) × (result.0.amount + result.1.amount ≡ coins.amount) }
    {
        let Coins { amount } = coins;
        (Coins { amount: part }, Coins { amount: amount - part })
    }

    #[total]
    fn merge(a: Coins, b: Coins) -> Coins
        requires { a.amount + b.amount < 256 }
        ensures { result.amount ≡ a.amount + b.amount }
    {
        let Coins { amount: x } = a;
        let Coins { amount: y } = b;
        Coins { amount: x + y }
    }

    #[total]
    fn deposit(coins: Coins) -> u8
        ensures { result ≡ coins.amount }
    {
        let Coins { amount } = coins;
        amount
    }

    let money = Coins { amount: purse };
    let shop = Coins { amount: till };
    if price > purse {
        let _refund = deposit(money);
        return deposit(shop);
    }
    let (payment, change) = split(money, price);
    let _change = deposit(change);
    deposit(merge(shop, payment))
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(purse, price, till):
    if purse + till > 255:
        raise ValueError("requires purse + till < 256")
    return till + price if price <= purse else till

def cases():
    return [dict(zip(['purse', 'price', 'till'], values)) for values in [
        (30, 12, 5),
        (10, 12, 5),
        (12, 12, 0),
        (0, 0, 0),
        (0, 1, 255),
        (255, 255, 0),
        (100, 1, 155),
    ]]

def build():
    return Problem(slug="pay_exact", title='Pay and return the change', difficulty="hard",
                   summary='Split and merge linear purses so that a proof accounts for every coin.',
                   params=['purse', 'price', 'till'], reference=reference, functional_cases=cases)
```

### Editorial
Follow the purses. `money` becomes `payment` and `change`. `payment` and `shop` become one purse, and that one is deposited. `change` goes back to the buyer. On the other path `money` goes back whole. Each name is used exactly once on each path, which is what the compiler checks.

`merge` needs the sum to fit. Even the old clause gives that, since the payment is at most `purse`. What it can’t give is the result: `solve` promises `till + price`, so `split` has to say that the payment is exactly `price`.

`solve` itself promises only the till. A stronger contract would return the change as well and say that the two add up to `purse + till`. That sentence, the total before equals the total after, is the one to look for when you review code that moves things around.

```rattle
#[total]
pub fn solve(purse: u8, price: u8, till: u8) -> u8
    requires { purse + till < 256 }
    ensures { result ≡ till + cond (leb price purse) price 0 }
{
    struct Coins {
        amount: u8,
    }

    #[total]
    fn split(coins: Coins, part: u8) -> (Coins, Coins)
        requires { part ≤ coins.amount }
        ensures { (result.0.amount ≡ part) × (result.0.amount + result.1.amount ≡ coins.amount) }
    {
        let Coins { amount } = coins;
        (Coins { amount: part }, Coins { amount: amount - part })
    }

    #[total]
    fn merge(a: Coins, b: Coins) -> Coins
        requires { a.amount + b.amount < 256 }
        ensures { result.amount ≡ a.amount + b.amount }
    {
        let Coins { amount: x } = a;
        let Coins { amount: y } = b;
        Coins { amount: x + y }
    }

    #[total]
    fn deposit(coins: Coins) -> u8
        ensures { result ≡ coins.amount }
    {
        let Coins { amount } = coins;
        amount
    }

    let money = Coins { amount: purse };
    let shop = Coins { amount: till };
    if price > purse {
        let _refund = deposit(money);
        return deposit(shop);
    }
    let (payment, change) = split(money, price);
    let _change = deposit(change);
    deposit(merge(shop, payment))
}
```

# 17 · Fast code under a fixed contract
Replace a slow body with a clever one and prove that nobody can tell.

## Keep the contract, replace the loop
id: closed_form
minutes: 16
summary: Prove that a formula gives the same answer as a sum with many steps.
concepts: optimization, refinement, induction, closed form

A slow program with a clear contract is a good place to start. You can then rewrite the body as cleverly as you like. If the contract fixes the result, as `result ≡ ...` does, and the checker accepts the new body, no caller can tell the difference, except by the clock.

A display stand has rows of 1, 2, 3 and more cans. The contract defines the number of cans in `n` rows by adding row after row. The body doesn’t loop at all.

```rattle
#[total]
fn cans(rows: u8) -> u8
    requires { specs.triangle rows < 256 }
    ensures { result ≡ specs.triangle rows }
{
    (rows as u16 * (rows as u16 + 1) / 2) as u8
}

#[unconfined]
fn main() {
    println!("{} {}", cans(4), cans(22));
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌+◌
from Prim.Native.Nat use zero, suc

abbrev pub triangle : ℕ → ℕ
triangle zero = 0
triangle (suc n) = suc n + triangle n

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌*◌, ◌≡◌, refl
from Prim.Native.Nat use zero, suc
from Rattle.dock.specs use triangle
from Rattle.dock.crate.needs use cans-returns-goal, cans-cast-result-3-goal
pub from Rattle.core.specs.Lemmas.Auto use auto as default_tactic

doubled : (n : ℕ) → 2 * triangle n ≡ n * (n + 1)
doubled zero = refl
doubled (suc n) = grind (doubled n)

pub cans-returns {𝓁} : cans-returns-goal {𝓁}
cans-returns known = grind (doubled known.args.rows)

pub cans-cast-result-3 {𝓁} : cans-cast-result-3-goal {𝓁}
cans-cast-result-3 known = grind (doubled known.args.rows)
```

**Expected output**

```text
10 253
```

**Step by step**

1. `triangle` is the definition from chapter 13, where you met it with a loop. It is written for people.
2. The body is written for the machine: one multiplication, whatever the number of rows.
3. `doubled` connects them. Its proof is an induction on numbers, just like the one on lists. The claim is about `2 * triangle n`, so no division gets in the way.
4. The last two answers use the lemma for this call’s `rows`: once for the result, and once to show that the quotient fits in a byte. The names, such as `cans-cast-result-3-goal`, come from the checker’s message: the function, a dash, the name of the open goal, and `-goal`. Each open goal gets a definition of its own.

**A specification isn’t a slow program.** `triangle` never runs. Choose the definition that a reader can check at a glance, and let the proof deal with the distance to the fast body.

| Where the speed comes from | What you have to prove |
|---|---|
| A formula instead of a loop | The formula equals the recursive definition |
| Multiply and shift instead of dividing | They agree for every input in the range |
| Stop early | The rest couldn’t change the answer |
| Keep a running value | It always equals what you would recompute |

**How fast is it?** The checker makes no promise about time. Measure that separately, with a real input and an optimized build. The proof says that the answer stayed the same. The measurement says whether the change was worth it.

**Predict** · Why does the body convert to `u16`, when the result fits in a byte?

<details><summary>Show the reasoning</summary>

The product is twice the result before the division. For 22 rows it is 506. The contract limits the result, not the steps on the way there.

</details>

## Sum odd numbers without a loop
id: odd_sum_formula
difficulty: hard
minutes: 20
summary: Find a formula, prove it by induction and use it for the result.
concepts: closed form, induction, optimization

A theater has 1 seat in the first row, 3 in the second, 5 in the third, and so on. Return the number of seats in the first `rows` rows. The contract defines it as a sum. Write a body without a loop.

For 3 rows return 9.

Work out the first few sums and guess the formula. Then prove it as the lemma `formula` in `proofs/Lib.antt`. The answer at the end of the file already uses the lemma. A loop would pass the checker too, with an invariant. Do it without one. At most 15 rows are allowed, so the result fits in a byte.

### Hints
- The sums are 0, 1, 4, 9, 16. What are they?
- State the lemma for every `n`: `formula : (n : ℕ) → specs-value ≡ your-formula`, with `odds n` on the left.
- The proof has two cases, `zero` and `suc n`. The second uses `formula n`, and `grind` can multiply out the product.

### Starter
```rattle
#[total]
pub fn solve(rows: u8) -> u8
    requires { rows < 16 }
    ensures { result ≡ specs.odds rows }
{
    rows
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌*◌
from Prim.Native.Nat use zero, suc

abbrev pub odds : ℕ → ℕ
odds zero = 0
odds (suc n) = 2 * n + 1 + odds n

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌*◌, ◌≡◌, refl
from Prim.Native.Nat use zero, suc
from Rattle.dock.specs use odds
from Rattle.dock.crate.needs use solve-returns-goal
pub from Rattle.core.specs.Lemmas.Auto use auto as default_tactic

formula : (n : ℕ) → odds n ≡ n
formula zero = refl
formula (suc n) = ?

pub solve-returns {𝓁} : solve-returns-goal {𝓁}
solve-returns known = grind (formula known.args.rows)
```

### Solution
```rattle
#[total]
pub fn solve(rows: u8) -> u8
    requires { rows < 16 }
    ensures { result ≡ specs.odds rows }
{
    rows * rows
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌*◌
from Prim.Native.Nat use zero, suc

abbrev pub odds : ℕ → ℕ
odds zero = 0
odds (suc n) = 2 * n + 1 + odds n

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌*◌, ◌≡◌, refl
from Prim.Native.Nat use zero, suc
from Rattle.dock.specs use odds
from Rattle.dock.crate.needs use solve-returns-goal
pub from Rattle.core.specs.Lemmas.Auto use auto as default_tactic

formula : (n : ℕ) → odds n ≡ n * n
formula zero = refl
formula (suc n) = grind (formula n)

pub solve-returns {𝓁} : solve-returns-goal {𝓁}
solve-returns known = grind (formula known.args.rows)
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(rows):
    if rows >= 16:
        raise ValueError("requires rows < 16")
    return rows * rows

def cases():
    return [dict(zip(['rows'], values)) for values in [
        (3,),
        (0,),
        (1,),
        (2,),
        (10,),
        (15,),
    ]]

def build():
    return Problem(slug="odd_sum_formula", title='Sum odd numbers without a loop', difficulty="hard",
                   summary='Find a formula, prove it by induction and use it for the result.',
                   params=['rows'], reference=reference, functional_cases=cases)
```

### Editorial
Adding the next odd number turns one square into the next: `n * n + 2 * n + 1` is `(n + 1) * (n + 1)`. That sentence is the whole proof, and `grind` checks the algebra.

The product fits because 15 × 15 is 225. For 16 rows it would be 256, one too many, which is why the contract stops there.

Trying small cases finds the formula, and only the induction shows that it never stops working. Many patterns hold for the first few numbers and then break.

```rattle
#[total]
pub fn solve(rows: u8) -> u8
    requires { rows < 16 }
    ensures { result ≡ specs.odds rows }
{
    rows * rows
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌*◌
from Prim.Native.Nat use zero, suc

abbrev pub odds : ℕ → ℕ
odds zero = 0
odds (suc n) = 2 * n + 1 + odds n

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌*◌, ◌≡◌, refl
from Prim.Native.Nat use zero, suc
from Rattle.dock.specs use odds
from Rattle.dock.crate.needs use solve-returns-goal
pub from Rattle.core.specs.Lemmas.Auto use auto as default_tactic

formula : (n : ℕ) → odds n ≡ n * n
formula zero = refl
formula (suc n) = grind (formula n)

pub solve-returns {𝓁} : solve-returns-goal {𝓁}
solve-returns known = grind (formula known.args.rows)
```

## Divide without dividing
id: magic_division
minutes: 12
summary: Replace a division with a multiplication and a shift, and prove that no input tells them apart.
concepts: optimization, multiply and shift, exhaustive reasoning

Division is one of the slowest integer instructions. When the divisor is a constant, compilers replace it with a multiplication and a shift, using a **magic number**. For a byte, `n / 10` becomes `n * 205 / 2048`, and dividing by 2,048 is a shift by 11.

It works because 205 / 2048 is about 0.1001, a little more than a tenth. The error is too small to matter, as long as `n` isn’t too large. “Isn’t too large” is where such tricks go wrong, and where a proof is useful.

```rattle
#[total]
fn tens(n: u8) -> u8
    ensures { result ≡ n / 10 }
{
    ((n as u32 * 205) >> 11) as u8
}

#[unconfined]
fn main() {
    println!("{} {} {}", tens(9), tens(99), tens(255));
}
```

**Expected output**

```text
0 9 25
```

**Step by step**

1. The contract keeps the simple form, `n / 10`. A reader never needs to understand 205.
2. The body multiplies in `u32`, where the largest product, 52,275, fits easily.
3. The checker proves that the two agree for every byte. A shift right by 11 is a division by `2 ^ 11` in the logic, so the goal is about products and quotients by constants, which tactics handle.

**Find the limit.** Change the parameter, the result and the final cast to `u16`, and keep 205. The checker now refuses the function. The smallest number for which the trick fails is 1,029: the formula gives 103 and the right answer is 102.

**How to find a magic number.** To divide by `d` with a shift by `k`, start with `2^k / d`, rounded up. A larger `k` never makes the error larger and usually makes it smaller, and the product grows. Then prove it, or find out from the counterexample that `k` was too small.

You rarely need to write this yourself, since an optimizing compiler does it for constants. The method is what matters: keep the clear formula as the contract, and let the body be strange.

**Predict** · Would rounding down to 204 work as well?

<details><summary>Show the reasoning</summary>

No. 204 / 2048 is a little less than a tenth, so exact multiples come out too small. For `n = 10` the product is 2,040, and dividing by 2,048 gives 0 where the answer is 1.

</details>

## Find a magic number for weeks
id: magic_sevenths
difficulty: medium
minutes: 14
summary: Choose a multiplier and a shift that divide every byte by seven.
concepts: multiply and shift, counterexamples, rounding

A calendar turns days into full weeks millions of times. A colleague replaced `n / 7` with `(n * 37) >> 8`. It is right for every number of days up to 89 and passed all the tests. The checker rejects it.

Find a multiplier **and** a shift that work for every byte. Keep the `u32` and the form of the expression.

The checker would accept `n / 7` as well. The point of the exercise is to do without it.

### Hints
- Which way does the error go: is the starter’s result too small or too large at the number in the message?
- For a shift by `k`, the multiplier is `2^k / 7`, rounded up. What is it for `k = 8`?
- The multiplier is too large by less than 1, and the error grows with `n`. A larger shift can make that error smaller, though not every step does. Try the next ones and let the checker judge.

### Starter
```rattle
#[total]
pub fn solve(n: u8) -> u8
    ensures { result ≡ n / 7 }
{
    ((n as u32 * 37) >> 8) as u8
}
```

### Solution
```rattle
#[total]
pub fn solve(n: u8) -> u8
    ensures { result ≡ n / 7 }
{
    ((n as u32 * 293) >> 11) as u8
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(n):
    return n // 7

def cases():
    return [dict(zip(['n'], values)) for values in [
        (7,),
        (0,),
        (6,),
        (89,),
        (90,),
        (209,),
        (255,),
    ]]

def build():
    return Problem(slug="magic_sevenths", title='Find a magic number for weeks', difficulty="medium",
                   summary='Choose a multiplier and a shift that divide every byte by seven.',
                   params=['n'], reference=reference, functional_cases=cases)
```

### Editorial
The rounded multipliers are 37 for a shift by 8, 74 for 9, 147 for 10 and 293 for 11. The first two fail for the first time at 90, and then only for some numbers. With 147 the first failure is at 209, where the formula gives 30 and the answer is 29. Only 293 covers every byte.

Why does it work? 293 / 2048 is larger than a seventh by 3 / 14336. For 255 the extra adds up to about 0.053. The fraction of `n / 7` is at most 6/7, so the next whole number is always at least 0.14 away. The extra never reaches it.

The proof holds for a byte and no further. For `n = 685` this version is wrong too. If you widen the parameter one day, the checker makes you choose again.

```rattle
#[total]
pub fn solve(n: u8) -> u8
    ensures { result ≡ n / 7 }
{
    ((n as u32 * 293) >> 11) as u8
}
```

## Two answers from one pass
id: loop_fusion
minutes: 12
summary: Merge two loops into one and keep a separate contract for each answer.
concepts: loop fusion, optimization, contracts, loop invariant

A monitor asks two questions about the same readings: was any of them above the limit, and what was the highest? The clear program has two functions, each with its own loop. For a long list, reading the data twice costs time, so you merge the loops. This is called **loop fusion**. The body gets faster and harder to read. The contract doesn’t have to change at all.

```rattle
#[total]
fn above_peak(data: &[u8], limit: u8) -> (bool, u8)
    ensures busy { result.0 ≡ specs.any_above limit data.now }
    ensures top { result.1 ≡ specs.peak data.now }
{
    let mut busy = false;
    let mut top = 0;
    for &x in data {
        if x > limit {
            busy = true;
        }
        if x > top {
            top = x;
        }
    }
    (busy, top)
}

#[unconfined]
fn main() {
    println!("{:?}", above_peak(&[30, 90, 40], 80));
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, max
from native.Bool use ltb
from std.Bool use Bool, cond, false, true
from std.List use List, [], ◌∷◌

abbrev pub any_above : ℕ → List ℕ → Bool
any_above _ [] = false
any_above limit (x ∷ rest) = cond (ltb limit x) true (any_above limit rest)

abbrev pub peak : List ℕ → ℕ
peak [] = 0
peak (x ∷ rest) = max x (peak rest)

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌, max
from std.Bool use cond, true
from Rattle.dock.crate.given use above_peak-given
from Rattle.dock.specs use any_above, peak

abbrev pub above_peak {𝓁} : above_peak-given {𝓁, _}
above_peak = record {
  loop-x = λ now.
      (cond now.busy true (any_above now.limit now.x-iterator) ≡ any_above now.limit now.data.now)
      × (max now.top (peak now.x-iterator) ≡ peak now.data.now);
}
```

**Expected output**

```text
(true, 90)
```

**Step by step**

1. `any_above` and `peak` are defined separately. Each is the obvious description of one answer.
2. The function returns a pair, and each clause speaks about one part of it: `result.0` and `result.1`.
3. The invariant is the “and” of the two invariants that the separate loops would have. Neither half mentions the other’s variable.
4. `cond now.busy true (...)` reads: if `busy` is already set, the answer is true, and otherwise it depends on the rest.

**When fusion goes wrong.** The two loops didn’t interact, and the merged one must not either. These are the usual mistakes:

| Mistake | What happens |
|---|---|
| An early `return` or `break` for one answer | The other answer misses the remaining items |
| `else if` between two tests that aren’t exclusive | One item can’t count for both |
| One answer used before the pass has ended | It is computed from only a part of the data |

A review often misses them, because each half looks right on its own. In the proof, the half of the invariant that is affected fails.

**Predict** · Suppose the loop body ended with `if busy { return (busy, top); }`. Which clause fails?

<details><summary>Show the reasoning</summary>

`top`. For `[90, 95]` and a limit of 80, the function would return 90 as the highest reading. The clause `busy` still holds.

</details>

## Find the range in one pass
id: range_one_pass
difficulty: medium
minutes: 18
summary: Repair a merged loop that forgets one of its two answers and write its invariant.
concepts: loop fusion, minimum, maximum, loop invariant

The **range** of some readings is the highest minus the lowest. For `[30, 90, 40]` it is 60. An empty list has range 0.

Somebody merged the loops for the highest and the lowest reading into one. For `[30, 90, 40]` it returns 50, and for `[1, 2, 3]` it returns 0.

The contract uses two separate definitions, `peak` and `low`. Repair the body and complete the invariant, which so far covers only the highest reading.

### Hints
- Follow `[30, 90, 40]` through the loop. Which variable never sees the 30?
- One reading can be both the highest and the lowest so far. Can both tests succeed for it?
- The second half of the invariant looks like the first, with `min`, `now.low` and `low`. Join the halves with `×` and put each in parentheses.

### Starter
```rattle
#[total]
pub fn solve(data: &[u8]) -> u8
    ensures { result ≡ specs.peak data.now - specs.low data.now }
{
    let mut high = 0;
    let mut low = 255;
    for &x in data {
        if x > high {
            high = x;
        } else if x < low {
            low = x;
        }
    }
    if high < low { 0 } else { high - low }
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, max, min
from std.List use List, [], ◌∷◌

abbrev pub peak : List ℕ → ℕ
peak [] = 0
peak (x ∷ rest) = max x (peak rest)

abbrev pub low : List ℕ → ℕ
low [] = 255
low (x ∷ rest) = min x (low rest)

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌, max, min
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use low, peak

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-x = λ now. max now.high (peak now.x-iterator) ≡ peak now.data.now;
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌≤◌
from std.List use List, [], ◌∷◌
from Rattle.dock.specs use low
from Rattle.core.specs.Lemmas.Auto use auto

-- The loop starts with 255, which is never too small
pub low-fits : (xs : List ℕ) → low xs ≤ 255
low-fits [] = grind
low-fits (x ∷ rest) = grind (low-fits rest)

pub ruleset default_tactic = (auto, low-fits)
```

### Solution
```rattle
#[total]
pub fn solve(data: &[u8]) -> u8
    ensures { result ≡ specs.peak data.now - specs.low data.now }
{
    let mut high = 0;
    let mut low = 255;
    for &x in data {
        if x > high {
            high = x;
        }
        if x < low {
            low = x;
        }
    }
    if high < low { 0 } else { high - low }
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, max, min
from std.List use List, [], ◌∷◌

abbrev pub peak : List ℕ → ℕ
peak [] = 0
peak (x ∷ rest) = max x (peak rest)

abbrev pub low : List ℕ → ℕ
low [] = 255
low (x ∷ rest) = min x (low rest)

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌, max, min
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use low, peak

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-x = λ now. (max now.high (peak now.x-iterator) ≡ peak now.data.now)
      × (min now.low (low now.x-iterator) ≡ low now.data.now);
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌≤◌
from std.List use List, [], ◌∷◌
from Rattle.dock.specs use low
from Rattle.core.specs.Lemmas.Auto use auto

-- The loop starts with 255, which is never too small
pub low-fits : (xs : List ℕ) → low xs ≤ 255
low-fits [] = grind
low-fits (x ∷ rest) = grind (low-fits rest)

pub ruleset default_tactic = (auto, low-fits)
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(data):
    return max(data) - min(data) if data else 0

def cases():
    return [dict(zip(['data'], values)) for values in [
        ([30, 90, 40],),
        ([],),
        ([5],),
        ([1, 2, 3],),
        ([3, 2, 1],),
        ([0, 255],),
        ([255, 255],),
        ([0],),
    ]]

def build():
    return Problem(slug="range_one_pass", title='Find the range in one pass', difficulty="medium",
                   summary='Repair a merged loop that forgets one of its two answers and write its invariant.',
                   params=['data'], reference=reference, functional_cases=cases)
```

### Editorial
With `else if`, a reading that raises `high` is never compared with `low`. If the readings only rise, `low` stays at 255. The merged loop lets one answer disturb the other, and the proof finds it in the half of the invariant for `low`.

For an empty list, `peak` is 0 and `low` is 255. In the contract, `0 - 255` is 0. In the body the subtraction would go below zero, so the last line tests first.

```rattle
#[total]
pub fn solve(data: &[u8]) -> u8
    ensures { result ≡ specs.peak data.now - specs.low data.now }
{
    let mut high = 0;
    let mut low = 255;
    for &x in data {
        if x > high {
            high = x;
        }
        if x < low {
            low = x;
        }
    }
    if high < low { 0 } else { high - low }
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, max, min
from std.List use List, [], ◌∷◌

abbrev pub peak : List ℕ → ℕ
peak [] = 0
peak (x ∷ rest) = max x (peak rest)

abbrev pub low : List ℕ → ℕ
low [] = 255
low (x ∷ rest) = min x (low rest)

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌, max, min
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use low, peak

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-x = λ now. (max now.high (peak now.x-iterator) ≡ peak now.data.now)
      × (min now.low (low now.x-iterator) ≡ low now.data.now);
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌≤◌
from std.List use List, [], ◌∷◌
from Rattle.dock.specs use low
from Rattle.core.specs.Lemmas.Auto use auto

-- The loop starts with 255, which is never too small
pub low-fits : (xs : List ℕ) → low xs ≤ 255
low-fits [] = grind
low-fits (x ∷ rest) = grind (low-fits rest)

pub ruleset default_tactic = (auto, low-fits)
```

## A binary search with nothing left to find
id: binary_search
minutes: 18
summary: Prove the algorithm that hid an overflow for nine years.
concepts: binary search, sorted input, conditional promise, two-sided invariant

Chapter 1 opened with a bug in a famous binary search. Here is the whole algorithm with a proof. It returns the first position whose value is at least `key`, and it halves the open part of the slice in each pass.

```rattle
#[total]
fn first_at_least(items: &[u8], key: u8) -> usize
    ensures inside { result ≤ length items.now }
    ensures before { specs.Sorted items.now → specs.AllBelow items.now key result }
    ensures after { specs.Sorted items.now → specs.AllFrom items.now key result }
{
    let mut low = 0;
    let mut high = items.len();
    while low < high {
        let middle = low + (high - low) / 2;
        if items[middle] < key {
            low = middle + 1;
        } else {
            high = middle;
        }
    }
    low
}

#[unconfined]
fn main() {
    let bays: &[u8] = &[2, 4, 4, 9];
    println!("{} {} {}", first_at_least(bays, 4), first_at_least(bays, 5), first_at_least(bays, 10));
}

//@ specs/Lib.antt
from Prim.Native.Nat use ℕ, ◌≤◌, ◌<◌
from native.List use get_elem?
from RattleGenerated.Prelude use Some
from std.List use List
from std.Path use ◌≡◌

abbrev pub Sorted : List ℕ → Type 0
Sorted items = (i j x y : ℕ) → i ≤ j → get_elem? items i ≡ Some x → get_elem? items j ≡ Some y → x ≤ y

abbrev pub AllBelow : List ℕ → ℕ → ℕ → Type 0
AllBelow items key end = (i x : ℕ) → i < end → get_elem? items i ≡ Some x → x < key

abbrev pub AllFrom : List ℕ → ℕ → ℕ → Type 0
AllFrom items key start = (i x : ℕ) → start ≤ i → get_elem? items i ≡ Some x → key ≤ x

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.given use first_at_least-given
from Rattle.dock.specs use Sorted, AllBelow, AllFrom
from Prim.Native.Nat use ◌-◌, ◌≤◌
from native.List use length

abbrev pub first_at_least {𝓁} : first_at_least-given {𝓁, _}
first_at_least = record {
  loop-low = λ now.
      (now.low ≤ now.high × now.high ≤ length now.items.now)
      × (Sorted now.items.now → AllBelow now.items.now now.key now.low)
      × (Sorted now.items.now → AllFrom now.items.now now.key now.high);
  loop-low-measure = λ now. now.high - now.low;
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.needs use first_at_least-loop-low-init-goal
from Prim.Native.Nat use zero, suc, ℕ, ◌<◌
from native.List use get_elem?, length
from RattleGenerated.Prelude use Some
from std.List use List, [], ◌∷◌
from std.Path use ◌≡◌
pub from Rattle.core.specs.Lemmas.Auto use auto as default_tactic

in_range : (items : List ℕ) (i x : ℕ) → get_elem? items i ≡ Some x → i < length items
in_range [] i x found = grind_qf
in_range (first ∷ rest) zero x found = omega
in_range (first ∷ rest) (suc i) x found = grind (in_range rest i x)

pub first_at_least-loop-low-init {𝓁} : first_at_least-loop-low-init-goal {𝓁}
first_at_least-loop-low-init known = grind in_range
```

**Expected output**

```text
1 3 4
```

**Step by step**

1. `get_elem? items i ≡ Some x` says that position `i` exists and holds `x`. `Sorted` says that values never fall as the position grows.
2. `before` and `after` split the slice at `result`: everything to the left is below `key`, and everything from `result` on is at least `key`. For a sorted slice only one position does both.
3. The invariant makes the same two claims about `low` and `high`. The part between them is still open. When the loop ends, `low` equals `high`, and the invariant becomes the contract.
4. A small value at `middle` settles every position up to `middle`, because the slice is sorted. A large one settles every position from `middle` on. The tactic finds both arguments.
5. Before the first pass, `after` is a claim about positions past the end, where there is nothing. The lemma `in_range` says that a position that holds a value is inside the list. The proof is by induction on the list.

**A promise with a condition.** Sortedness isn’t in `requires`. It stands inside the promise: **if** the slice is sorted, the answer is right. For an unsorted slice the function still ends, stays in bounds and returns a position in the slice or its length. Rattle’s own `binary_search` is written this way. The caller doesn’t have to prove that the data is sorted, and gets the useful half of the promise only with that proof.

**Break it.** The two classic mistakes give two different messages. With `low = middle` the goal `loop-low-smaller` stays open, because a slice of one element would never shrink. With `<=` in place of `<` the goal `loop-low-preserved` stays open: a value equal to `key` would end up on the left.

**What about speed?** The contract doesn’t mention it. A linear search passes too. The measure proves that the loop ends, not how soon. That the open part halves is something you still argue by hand.

**Predict** · Put the old bug back: `let middle = (low + high) / 2;`. Does the checker refuse the function?

<details><summary>Show the reasoning</summary>

No. A slice in Rattle can’t take up more than half of the address space, and the checker knows that. Both positions are at most the length, so their sum fits in a `usize`. Java stored positions in a signed 32-bit `int`, where the sum of two valid positions doesn’t always fit. The formula isn’t wrong by itself. It’s wrong for some ranges, and a proof tells you which case you are in.

</details>

**Chapter check** · You replace a loop with a formula, and the checker accepts the new body under the old contract. What do you still have to measure?

- That the results are the same
- That the new body is faster
- That callers still compile

<details><summary>Check your answer</summary>

The speed. The proof covers the results, and callers depend only on the contract, which didn’t change. The checker says nothing about time.

</details>

## Count the readings up to a limit
id: count_up_to
difficulty: hard
minutes: 25
summary: Repair a binary search that can run forever and write the invariant that proves it.
concepts: binary search, upper bound, invariant, measure

The readings arrive in increasing order, perhaps with repeats. Return how many of them are at most `limit`. For `[2, 4, 4, 9]` and limit 4 the answer is 3, and for limit 1 it is 0.

The starter searches by halving, but some inputs would keep it running forever. The invariant is also too weak: it knows that `low` and `high` stay in bounds, and nothing about the readings.

Repair the loop and strengthen the invariant in `proofs/Invariants.antt`. The definitions in `specs/Lib.antt` are fixed, and the proof file is complete. A linear scan could meet the contract as well. The exercise is to keep the halving.

### Hints
- Suppose `low` is 3 and `high` is 4. What is `middle`, and what does the pass change?
- After any pass, what do you know about the readings before `low`? What do you know about those from `high` on? `specs/Lib.antt` has a name for each.
- Both facts hold only for a sorted slice, as in the contract. Write each one as `(Sorted now.readings.now → ...)` and join them with `×`.

### Starter
```rattle
#[total]
pub fn solve(readings: &[u8], limit: u8) -> u8
    requires { length readings.now ≤ 255 }
    ensures {
        (result ≤ length readings.now)
        × (specs.Sorted readings.now → specs.AllUpTo readings.now limit result)
        × (specs.Sorted readings.now → specs.AllAbove readings.now limit result)
    }
{
    let mut low = 0;
    let mut high = readings.len();
    while low < high {
        let middle = low + (high - low) / 2;
        if readings[middle] <= limit {
            low = middle;
        } else {
            high = middle;
        }
    }
    low as u8
}

//@ specs/Lib.antt
from Prim.Native.Nat use ℕ, ◌≤◌, ◌<◌
from native.List use get_elem?
from RattleGenerated.Prelude use Some
from std.List use List
from std.Path use ◌≡◌

abbrev pub Sorted : List ℕ → Type 0
Sorted readings = (i j x y : ℕ) → i ≤ j → get_elem? readings i ≡ Some x → get_elem? readings j ≡ Some y → x ≤ y

abbrev pub AllUpTo : List ℕ → ℕ → ℕ → Type 0
AllUpTo readings limit end = (i x : ℕ) → i < end → get_elem? readings i ≡ Some x → x ≤ limit

abbrev pub AllAbove : List ℕ → ℕ → ℕ → Type 0
AllAbove readings limit start = (i x : ℕ) → start ≤ i → get_elem? readings i ≡ Some x → limit < x

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use Sorted, AllUpTo, AllAbove
from Prim.Native.Nat use ◌-◌, ◌≤◌
from native.List use length

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-low = λ now. now.low ≤ now.high × now.high ≤ length now.readings.now;
  loop-low-measure = λ now. now.high - now.low;
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.needs use solve-loop-low-init-goal
from Prim.Native.Nat use zero, suc, ℕ, ◌<◌
from native.List use get_elem?, length
from RattleGenerated.Prelude use Some
from std.List use List, [], ◌∷◌
from std.Path use ◌≡◌
pub from Rattle.core.specs.Lemmas.Auto use auto as default_tactic

in_range : (readings : List ℕ) (i x : ℕ) → get_elem? readings i ≡ Some x → i < length readings
in_range [] i x found = grind_qf
in_range (first ∷ rest) zero x found = omega
in_range (first ∷ rest) (suc i) x found = grind (in_range rest i x)

pub solve-loop-low-init {𝓁} : solve-loop-low-init-goal {𝓁}
solve-loop-low-init known = grind in_range
```

### Solution
```rattle
#[total]
pub fn solve(readings: &[u8], limit: u8) -> u8
    requires { length readings.now ≤ 255 }
    ensures {
        (result ≤ length readings.now)
        × (specs.Sorted readings.now → specs.AllUpTo readings.now limit result)
        × (specs.Sorted readings.now → specs.AllAbove readings.now limit result)
    }
{
    let mut low = 0;
    let mut high = readings.len();
    while low < high {
        let middle = low + (high - low) / 2;
        if readings[middle] <= limit {
            low = middle + 1;
        } else {
            high = middle;
        }
    }
    low as u8
}

//@ specs/Lib.antt
from Prim.Native.Nat use ℕ, ◌≤◌, ◌<◌
from native.List use get_elem?
from RattleGenerated.Prelude use Some
from std.List use List
from std.Path use ◌≡◌

abbrev pub Sorted : List ℕ → Type 0
Sorted readings = (i j x y : ℕ) → i ≤ j → get_elem? readings i ≡ Some x → get_elem? readings j ≡ Some y → x ≤ y

abbrev pub AllUpTo : List ℕ → ℕ → ℕ → Type 0
AllUpTo readings limit end = (i x : ℕ) → i < end → get_elem? readings i ≡ Some x → x ≤ limit

abbrev pub AllAbove : List ℕ → ℕ → ℕ → Type 0
AllAbove readings limit start = (i x : ℕ) → start ≤ i → get_elem? readings i ≡ Some x → limit < x

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use Sorted, AllUpTo, AllAbove
from Prim.Native.Nat use ◌-◌, ◌≤◌
from native.List use length

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-low = λ now.
      (now.low ≤ now.high × now.high ≤ length now.readings.now)
      × (Sorted now.readings.now → AllUpTo now.readings.now now.limit now.low)
      × (Sorted now.readings.now → AllAbove now.readings.now now.limit now.high);
  loop-low-measure = λ now. now.high - now.low;
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.needs use solve-loop-low-init-goal
from Prim.Native.Nat use zero, suc, ℕ, ◌<◌
from native.List use get_elem?, length
from RattleGenerated.Prelude use Some
from std.List use List, [], ◌∷◌
from std.Path use ◌≡◌
pub from Rattle.core.specs.Lemmas.Auto use auto as default_tactic

in_range : (readings : List ℕ) (i x : ℕ) → get_elem? readings i ≡ Some x → i < length readings
in_range [] i x found = grind_qf
in_range (first ∷ rest) zero x found = omega
in_range (first ∷ rest) (suc i) x found = grind (in_range rest i x)

pub solve-loop-low-init {𝓁} : solve-loop-low-init-goal {𝓁}
solve-loop-low-init known = grind in_range
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(readings, limit):
    if len(readings) > 255:
        raise ValueError("requires length readings ≤ 255")
    if list(readings) != sorted(readings):
        raise ValueError("use sorted readings: the contract doesn't fix the answer for others")
    return sum(value <= limit for value in readings)

def cases():
    return [dict(zip(['readings', 'limit'], values)) for values in [
        ([2, 4, 4, 9], 4),
        ([2, 4, 4, 9], 1),
        ([2, 4, 4, 9], 9),
        ([], 7),
        ([5], 5),
        ([5], 4),
        ([0, 0, 0], 0),
        ([0, 255], 255),
        (list(range(0, 200)), 150),
    ]]

def build():
    return Problem(slug="count_up_to", title='Count the readings up to a limit', difficulty="hard",
                   summary='Repair a binary search that can run forever and write the invariant that proves it.',
                   params=['readings', 'limit'], reference=reference, functional_cases=cases)
```

### Editorial
With `low = middle` a pass can leave both ends where they were: between 3 and 4 the middle is 3. The reading at `middle` has been compared, so `middle + 1` is safe, and the open part always shrinks.

The invariant is the contract with two positions in place of one. Everything before `low` is at most the limit, and everything from `high` on is above it. Each pass moves one end, and the sorted order carries the result of one comparison to all the readings on that side. At the end both positions meet.

The last two promises leave only one answer for a sorted slice, and that answer is the count. You get a count without counting, and the proof covers slices that no test would try.

```rattle
#[total]
pub fn solve(readings: &[u8], limit: u8) -> u8
    requires { length readings.now ≤ 255 }
    ensures {
        (result ≤ length readings.now)
        × (specs.Sorted readings.now → specs.AllUpTo readings.now limit result)
        × (specs.Sorted readings.now → specs.AllAbove readings.now limit result)
    }
{
    let mut low = 0;
    let mut high = readings.len();
    while low < high {
        let middle = low + (high - low) / 2;
        if readings[middle] <= limit {
            low = middle + 1;
        } else {
            high = middle;
        }
    }
    low as u8
}

//@ specs/Lib.antt
from Prim.Native.Nat use ℕ, ◌≤◌, ◌<◌
from native.List use get_elem?
from RattleGenerated.Prelude use Some
from std.List use List
from std.Path use ◌≡◌

abbrev pub Sorted : List ℕ → Type 0
Sorted readings = (i j x y : ℕ) → i ≤ j → get_elem? readings i ≡ Some x → get_elem? readings j ≡ Some y → x ≤ y

abbrev pub AllUpTo : List ℕ → ℕ → ℕ → Type 0
AllUpTo readings limit end = (i x : ℕ) → i < end → get_elem? readings i ≡ Some x → x ≤ limit

abbrev pub AllAbove : List ℕ → ℕ → ℕ → Type 0
AllAbove readings limit start = (i x : ℕ) → start ≤ i → get_elem? readings i ≡ Some x → limit < x

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use Sorted, AllUpTo, AllAbove
from Prim.Native.Nat use ◌-◌, ◌≤◌
from native.List use length

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-low = λ now.
      (now.low ≤ now.high × now.high ≤ length now.readings.now)
      × (Sorted now.readings.now → AllUpTo now.readings.now now.limit now.low)
      × (Sorted now.readings.now → AllAbove now.readings.now now.limit now.high);
  loop-low-measure = λ now. now.high - now.low;
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.needs use solve-loop-low-init-goal
from Prim.Native.Nat use zero, suc, ℕ, ◌<◌
from native.List use get_elem?, length
from RattleGenerated.Prelude use Some
from std.List use List, [], ◌∷◌
from std.Path use ◌≡◌
pub from Rattle.core.specs.Lemmas.Auto use auto as default_tactic

in_range : (readings : List ℕ) (i x : ℕ) → get_elem? readings i ≡ Some x → i < length readings
in_range [] i x found = grind_qf
in_range (first ∷ rest) zero x found = omega
in_range (first ∷ rest) (suc i) x found = grind (in_range rest i x)

pub solve-loop-low-init {𝓁} : solve-loop-low-init-goal {𝓁}
solve-loop-low-init known = grind in_range
```

# 18 · Unsafe code and raw memory
Prove calls that Rust only trusts, and follow a proof about who owns a byte.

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

## Prove a write through a raw pointer
id: raw_pointer
minutes: 25
summary: Read a proof in separation logic, which says who owns each place in memory.
concepts: raw pointers, separation logic, ownership, proof scripts

A raw pointer, `*mut u8`, is just an address. The borrow checker says nothing about it, and neither can the default tactic. Here a write is proved by hand, in **separation logic**. This is the deepest layer of Rattle, on which its library is built. Read this page to see how it works. No other chapter needs it.

An assertion in this logic says what you **own**. `points c q p v` means: I own the share `q` of the place at address `p`, which has room for a value of type `c` and holds `v`. `P ∗ Q` means: I own `P` and `Q`, and they are separate. Any share lets you read. You may write only with the share `whole`.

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

The exercise gives you a script with one step missing, so look closely at the row with the statements.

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
difficulty: medium
minutes: 14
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
    return Problem(slug="store_and_return", title='Finish a proof about memory', difficulty="medium",
                   summary='Follow a proof script to the statement that it forgot.',
                   params=['target'], reference=reference, functional_cases=cases)
```

### Editorial
The script and the function run side by side. `clear` ends after its write. `solve` has one more statement, which stores the result 7 in the local that is returned, and `assigning refl` covers it.

The other changes were made for you: `seven` in place of `zero`, `choosing` names the result 7 where `clear` had none, and the last line proves two facts. The contract comes from another module, because `solve` is `pub`. `ap number_of ends` says that the borrow ended with 7, and `refl` that the result is 7.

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

# 19 · Project · File I/O and a journal importer
Read an instrument log, reject malformed lines and save the accepted readings as binary data.

## Open a file and keep the error
id: file_api
minutes: 12
summary: Read raw bytes and distinguish missing input from an empty file.
concepts: std::fs, Result, paths, binary I/O

A field device leaves one reading per line. The operator needs to know if a device produced an empty log or if its file never arrived. Begin by preserving that distinction.

`write` creates a file or replaces its contents. The bytes below spell `42` followed by a line feed (LF, byte 10).

Use a fresh working directory. This example creates or overwrites `sample.bin`.

```rattle
#[unconfined]
fn main() {
    std::fs::write("sample.bin", [52u8, 50, 10]).unwrap();
    match std::fs::read("sample.bin") {
        Ok(bytes) => println!("{:?}", bytes),
        Err(_) => println!("read failed"),
    }
}
```

**Expected output**

```text
[52, 50, 10]
```

**Step by step**

1. Write the three bytes to `sample.bin`. The first two are the ASCII codes for 4 and 2. The last is a line feed.
2. Read the same path. Match the result to distinguish an owned buffer on success from an I/O error.
3. Print the buffer in debug format. The three numbers match the bytes written to disk.

The path names a file. Its contents are a `Vec<u8>`. `read` accepts arbitrary bytes, even invalid UTF-8. `read_to_string` would require valid UTF-8 throughout. A small file fits in memory. For a large journal, open `std::fs::File` and consume chunks with `std::io::Read` or lines with `BufRead`.

**On the board**, the driver creates a file from the byte list in the case and passes its path as `input: &str`. Enter `null` for a missing file. Keep `#[unconfined]` for the I/O boundary and use the supplied path. The scratch files disappear after the run. You only submit `solve`.

**Reference card · Files and errors**

| Question | Answer |
|---|---|
| What is it for? | Read and write bytes that outlive the program |
| How do you write it? | `std::fs::read(path)`, `std::fs::write(path, bytes)`, `File::open(path)?` |
| What must you prove? | Nothing, but the function must be `#[unconfined]` or have an `io` clause, and it can’t be `#[total]`, since a system call may block |
| What does a contract see? | Nothing by default. With `io` clauses, which this course doesn’t use, the list of system calls that were made. That isn’t the same as what is on the disk afterward |
| What differs from Rust? | Mostly the same functions. Contracts can limit which files a program may touch |
| What goes wrong first? | An error turned into an empty list, so nobody notices that the file was missing |

**Predict** · How does reading a missing path differ from reading an empty file?

<details><summary>Show the reasoning</summary>

A missing path reaches the error arm and prints `read failed`. A successful read of an empty file reaches the other arm and prints `[]`.

</details>

## Read a device journal
id: read_journal
difficulty: easy
minutes: 10
summary: Preserve the difference between an empty file and a failed read.
concepts: std::fs::read, match, Vec

1. Call `std::fs::read(input)` on the supplied path.
2. On success return a zero byte followed by every original byte. On failure return just `[1]`.
3. Compare `null`, `[]` and `[0,255]`. They produce `[1]`, `[0]` and `[0,0,255]` respectively.

### Hints
- Match Ok(bytes) and Err(_) directly.
- `vec![0u8]` is a vector with the single byte 0. `extend(bytes)` adds the file’s contents behind it.

### Starter
```rattle
#[unconfined]
pub fn solve(input: &str) -> Vec<u8> {
    match std::fs::read(input) {
        Ok(bytes) => Vec::new(),
        Err(_) => Vec::new(),
    }
}
```

### Solution
```rattle
#[unconfined]
pub fn solve(input: &str) -> Vec<u8> {
    match std::fs::read(input) {
        Ok(bytes) => {
            let mut result = vec![0u8];
            result.extend(bytes);
            result
        },
        Err(_) => vec![1u8],
    }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(input):
    return [1] if input is None else [0] + input

def cases():
    return [dict(zip(['input'], values)) for values in [
        (None,),
        ([],),
        ([0, 255],),
        ([52, 50, 10],),
        ([10],),
        ([255],),
        ([1, 2, 3, 1],),
    ]]

def build():
    return Problem(slug="read_journal", title="Read a device journal", difficulty="easy",
                   summary="Preserve the difference between an empty file and a failed read.", params=['input'],
                   reference=reference, functional_cases=cases)
```

### Editorial
The leading status occupies its own position, so no payload can be confused with an error. Matching the result also keeps a read failure from panicking.

```rattle
#[unconfined]
pub fn solve(input: &str) -> Vec<u8> {
    match std::fs::read(input) {
        Ok(bytes) => {
            let mut result = vec![0u8];
            result.extend(bytes);
            result
        },
        Err(_) => vec![1u8],
    }
}
```

## Decide which rows are good
id: journal_format
minutes: 14
summary: Define a text format precisely and prove a first check of its rows.
concepts: validation, state machine, loop invariant, append

The device promises unsigned decimal numbers, one per line. A damaged line should not spoil its neighbors. Define the format precisely before writing the importer.

| Input row | Action | Reason |
|---|---|---|
| `007` | append byte 7 | leading zeros are allowed |
| `0` | append byte 0 | zero is data |
| empty | skip | separator only |
| `+7` or `7 ` | reject | only ASCII digits are allowed |
| `256` | reject | outside the byte range |

Such rules are easy to get almost right. So prove them. A small part comes first: for each finished row, say whether it holds only digits. The program reads one byte at a time and remembers one thing about the current row, whether it has been `good` so far. This is a **state machine** with a loop around it.

```rattle
#[total]
fn mark_rows(data: &[u8]) -> Vec<u8>
    ensures { result ≡ specs.marks true data.now }
{
    let mut out = Vec::new();
    let mut good = true;
    for &x in data {
        if x == b'\n' {
            out.push(if good { 1 } else { 0 });
            good = true;
        } else if x < b'0' || x > b'9' {
            good = false;
        }
    }
    out
}

#[unconfined]
fn main() {
    std::fs::write("journal.txt", b"12\n?\n0\n").unwrap();
    let data = std::fs::read("journal.txt").unwrap();
    println!("{:?}", mark_rows(&data));
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ
from native.Bool use eqb, leb
from std.Bool use Bool, cond, false, true
from std.List use List, [], ◌∷◌

abbrev pub digit : ℕ → Bool
digit x = cond (leb 48 x) (leb x 57) false

abbrev pub marks : Bool → List ℕ → List ℕ
marks good [] = []
marks good (x ∷ rest) =
  cond (eqb x 10) (cond good 1 0 ∷ marks true rest)
    (cond (digit x) (marks good rest) (marks false rest))

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌, true
from std.List use ◌++◌
from Rattle.dock.crate.given use mark_rows-given
from Rattle.dock.specs use marks

abbrev pub mark_rows {𝓁} : mark_rows-given {𝓁, _}
mark_rows = record {
  loop-x = λ now. now.out ++ marks now.good now.x-iterator ≡ marks true now.data.now;
}

//@ proofs/Lib.antt
pub from Rattle.core.specs.Lemmas.Auto use auto
from std.List use append-nil, append_assoc

pub ruleset default_tactic = (auto, append-nil, append_assoc)
```

**Expected output**

```text
[1, 0, 1]
```

**Step by step**

1. `marks good rest` is the definition: the marks that are still to come, if the current row has been `good` so far. A line feed ends the row, adds its mark and starts a good new row.
2. A digit changes nothing. Any other byte makes the row bad, and no later byte can repair it.
3. The invariant says that the marks in `now.out`, followed by the marks still to come, are all the marks. `++` joins two lists.
4. `append-nil` and `append_assoc` are two library facts about `++`: adding an empty list changes nothing, and it doesn’t matter which pair you join first.

**What the proof covers.** `mark_rows` is right for every list of bytes. Reading the file stays outside the proof. The disk can fail, and another program can change the file. Most programs with files have this shape: a thin layer that reads and writes, around a core that you can prove.

The exercise adds the value of the row to the state, and empty rows. Its last row also counts without a line feed.

**Predict** · Remove the last line feed, so that the file holds `12\n?\n0`. What does the program print?

<details><summary>Show the reasoning</summary>

It prints `[1, 0]`. The third row never ends, so it gets no mark. The importer has to treat the end of the file as the end of a row.

</details>

## Parse a batch of readings
id: journal_rows
difficulty: hard
minutes: 35
summary: Prove a parser that skips damaged rows without losing the good ones.
concepts: state machine, parsing, loop invariant, specification

Return the readings of a journal in order. A row ends at a line feed (10) or at the end of the data. Skip empty rows. Keep a row if it consists of ASCII digits and its value fits in 0 through 255. Leading zeros are allowed. Skip every other row. `007\n\n256\n0\n` gives `[7, 0]`.

The solution reads one byte at a time and remembers three things about the current row:

| Variable | Meaning |
|---|---|
| `seen` | The row has at least one byte |
| `good` | All its bytes so far are digits, and the value still fits |
| `value` | The value so far, if the row is good |

`specs/Lib.antt` defines the answer with the same three arguments: `rows seen good value rest` lists the readings that are still to come. The starter has two mistakes, and its invariant says too little.

1. Repair the body. Try a file whose last row has no line feed, and a row such as `9x9`.
2. Write the invariant.

### Hints
- What happens to `12` in `7\n12`? No line feed follows it.
- Once a row is damaged, nothing in it can repair it. Only the next line feed starts afresh.
- The invariant has the usual form for a loop that fills a vector: what is in `now.out`, followed by what `rows` still produces, is the whole answer.
- In a damaged row, `value` keeps an old number, but `rows` passes 0 on. In the invariant, `cond now.good now.value 0` covers both cases.

### Starter
```rattle
#[total]
pub fn solve(data: &[u8]) -> Vec<u8>
    ensures { result ≡ specs.rows false true 0 data.now }
{
    let mut out = Vec::new();
    let mut seen = false;
    let mut good = true;
    let mut value = 0u8;
    for &x in data {
        if x == 10 {
            if seen && good {
                out.push(value);
            }
            seen = false;
            good = true;
            value = 0;
        } else {
            seen = true;
            if x < b'0' || x > b'9' {
                good = false;
            } else {
                let next = value as u16 * 10 + (x - b'0') as u16;
                good = next <= 255;
                if good {
                    value = next as u8;
                }
            }
        }
    }
    out
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌*◌, ◌-◌
from native.Bool use eqb, leb
from std.Bool use Bool, cond, false, true
from std.List use List, [], ◌∷◌

abbrev pub fits : ℕ → ℕ → Bool
fits value x = cond (leb 48 x) (cond (leb x 57) (leb (value * 10 + (x - 48)) 255) false) false

abbrev pub rows : Bool → Bool → ℕ → List ℕ → List ℕ
rows seen good value [] = cond seen (cond good (value ∷ []) []) []
rows seen good value (x ∷ rest) =
  cond (eqb x 10)
    (cond seen (cond good (value ∷ rows false true 0 rest) (rows false true 0 rest)) (rows false true 0 rest))
    (cond good
      (cond (fits value x) (rows true true (value * 10 + (x - 48)) rest) (rows true false 0 rest))
      (rows true false 0 rest))

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌
from std.Bool use cond, false, true
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use rows
from std.List use ◌++◌

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-x = λ now. now.data ≡ now.data;
}

//@ proofs/Lib.antt
pub from Rattle.core.specs.Lemmas.Auto use auto
from std.List use append-nil, append_assoc

pub ruleset default_tactic = (auto, append-nil, append_assoc)
```

### Solution
```rattle
#[total]
pub fn solve(data: &[u8]) -> Vec<u8>
    ensures { result ≡ specs.rows false true 0 data.now }
{
    let mut out = Vec::new();
    let mut seen = false;
    let mut good = true;
    let mut value = 0u8;
    for &x in data {
        if x == 10 {
            if seen && good {
                out.push(value);
            }
            seen = false;
            good = true;
            value = 0;
        } else {
            seen = true;
            if good {
                if x < b'0' || x > b'9' {
                    good = false;
                } else {
                    let next = value as u16 * 10 + (x - b'0') as u16;
                    if next > 255 {
                        good = false;
                    } else {
                        value = next as u8;
                    }
                }
            }
        }
    }
    if seen && good {
        out.push(value);
    }
    out
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌*◌, ◌-◌
from native.Bool use eqb, leb
from std.Bool use Bool, cond, false, true
from std.List use List, [], ◌∷◌

abbrev pub fits : ℕ → ℕ → Bool
fits value x = cond (leb 48 x) (cond (leb x 57) (leb (value * 10 + (x - 48)) 255) false) false

abbrev pub rows : Bool → Bool → ℕ → List ℕ → List ℕ
rows seen good value [] = cond seen (cond good (value ∷ []) []) []
rows seen good value (x ∷ rest) =
  cond (eqb x 10)
    (cond seen (cond good (value ∷ rows false true 0 rest) (rows false true 0 rest)) (rows false true 0 rest))
    (cond good
      (cond (fits value x) (rows true true (value * 10 + (x - 48)) rest) (rows true false 0 rest))
      (rows true false 0 rest))

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌
from std.Bool use cond, false, true
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use rows
from std.List use ◌++◌

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-x = λ now. now.out ++ rows now.seen now.good (cond now.good now.value 0) now.x-iterator
      ≡ rows false true 0 now.data.now;
}

//@ proofs/Lib.antt
pub from Rattle.core.specs.Lemmas.Auto use auto
from std.List use append-nil, append_assoc

pub ruleset default_tactic = (auto, append-nil, append_assoc)
```

### Files
```python file=problem.py
def parse(data):
    for row in bytes(data).split(b'\n'):
        if row:
            yield int(row) if row.isdigit() and int(row) <= 255 else None

from gymkit.spec import Problem

def reference(data):
    return [n for n in parse(data) if n is not None]

def cases():
    return [dict(zip(['data'], values)) for values in [
        ([48, 48, 55, 10, 10, 50, 53, 54, 10, 48, 10],),
        ([],),
        ([10],),
        ([43, 55, 10, 57, 32, 10, 49, 48, 13, 10],),
        ([50, 53, 53, 10, 48, 10, 50, 53, 53],),
        ([255, 10, 52],),
        ([48, 48, 48, 48, 48, 48, 48, 48, 48, 48, 48, 48, 51],),
        ([55, 10, 98, 97, 100, 10, 51, 10],),
        ([57, 120, 57, 10, 49],),
    ]]

def build():
    return Problem(slug="journal_rows", title="Parse a batch of readings", difficulty="hard",
                   summary="Prove a parser that skips damaged rows without losing the good ones.", params=['data'],
                   reference=reference, functional_cases=cases)
```

### Editorial
The starter’s first mistake drops a last row that isn’t ended by a line feed. The second lets a later digit repair a damaged row, so `9x9` counts as 99. Tests often miss the second one.

The specification is a small machine, and so is the program. That is normal for a parser. The definition still earns its place: it is short, it has no early exits and no vector, and it says in one line what happens to a damaged row. Read it as carefully as you would read a file format.

The rows after a damaged one are safe because `rows` starts afresh at each line feed. The next exercise, which also counts rejected rows and writes a file, uses `split` and `parse` instead. Compare the two styles.

```rattle
#[total]
pub fn solve(data: &[u8]) -> Vec<u8>
    ensures { result ≡ specs.rows false true 0 data.now }
{
    let mut out = Vec::new();
    let mut seen = false;
    let mut good = true;
    let mut value = 0u8;
    for &x in data {
        if x == 10 {
            if seen && good {
                out.push(value);
            }
            seen = false;
            good = true;
            value = 0;
        } else {
            seen = true;
            if good {
                if x < b'0' || x > b'9' {
                    good = false;
                } else {
                    let next = value as u16 * 10 + (x - b'0') as u16;
                    if next > 255 {
                        good = false;
                    } else {
                        value = next as u8;
                    }
                }
            }
        }
    }
    if seen && good {
        out.push(value);
    }
    out
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌*◌, ◌-◌
from native.Bool use eqb, leb
from std.Bool use Bool, cond, false, true
from std.List use List, [], ◌∷◌

abbrev pub fits : ℕ → ℕ → Bool
fits value x = cond (leb 48 x) (cond (leb x 57) (leb (value * 10 + (x - 48)) 255) false) false

abbrev pub rows : Bool → Bool → ℕ → List ℕ → List ℕ
rows seen good value [] = cond seen (cond good (value ∷ []) []) []
rows seen good value (x ∷ rest) =
  cond (eqb x 10)
    (cond seen (cond good (value ∷ rows false true 0 rest) (rows false true 0 rest)) (rows false true 0 rest))
    (cond good
      (cond (fits value x) (rows true true (value * 10 + (x - 48)) rest) (rows true false 0 rest))
      (rows true false 0 rest))

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌
from std.Bool use cond, false, true
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use rows
from std.List use ◌++◌

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-x = λ now. now.out ++ rows now.seen now.good (cond now.good now.value 0) now.x-iterator
      ≡ rows false true 0 now.data.now;
}

//@ proofs/Lib.antt
pub from Rattle.core.specs.Lemmas.Auto use auto
from std.List use append-nil, append_assoc

pub ruleset default_tactic = (auto, append-nil, append_assoc)
```

## Write a binary report and verify its bytes
id: binary_output
minutes: 9
summary: Parse rows with library calls and store one byte per reading.
concepts: split, parse, file I/O, binary records

The number 42 takes two bytes as text and one byte as a number. Decide which one the file should contain. This importer reads rows of text and stores one byte for each reading.

It also does with library calls what you have just done byte by byte. That is shorter, and it needs a vector and a conversion for each row. It isn’t proved, so tests have to check it. The program creates or replaces `readings.bin`, so run it in a fresh directory.

```rattle
#[unconfined]
fn main() {
    let bytes = b"12\n?\n0";
    let mut values = Vec::new();
    for row in bytes.split(|&b| b == 10) {
        if row.is_empty() || !row.iter().all(|b| b.is_ascii_digit()) {
            continue;
        }
        if let Ok(text) = std::str::from_utf8(row) {
            if let Ok(value) = text.parse::<u8>() {
                values.push(value);
            }
        }
    }
    std::fs::write("readings.bin", &values).unwrap();
    let saved = std::fs::read("readings.bin").unwrap();
    println!("{:?}", saved);
}
```

**Expected output**

```text
[12, 0]
```

**Step by step**

1. `split` gives one slice for each row, without the line feed. A trailing line feed leaves an empty slice, so skip empty rows first. `all` is true for an empty row and wouldn’t stop it.
2. Check the spelling, then the range. The middle row contains a question mark, so the digit check skips it. `parse` alone would accept `+7`.
3. `from_utf8` and `parse` handle one row at a time. A damaged byte in one row can’t spoil the others, as it would if you converted the whole file at once.
4. `write` stores the numbers, two bytes in all. The text `12` alone would take two bytes, 49 and 50. Reading the file back shows what was really saved.

**Predict** · Replace the question mark with `256`. Which step rejects it?

<details><summary>Show the reasoning</summary>

The `parse` does. All three characters are digits, but 256 doesn’t fit in a `u8`. The other rows still produce `[12, 0]`.

</details>

**Chapter check** · An importer reads `12\n999\n03\n`. It skips invalid rows and writes each parsed `u8` as one byte. What are the destination bytes?

- `[49, 50, 48, 51]`
- `[12, 3]`
- `[12, 255, 3]`

<details><summary>Check your answer</summary>

12 and 03 parse to 12 and 3. The number 999 exceeds the byte range, so that row contributes nothing. The output holds numeric values directly.

</details>

## Export the journal and count rejections
id: journal_export
difficulty: medium
minutes: 16
summary: Create a binary output file and return an import status.
concepts: file I/O, binary data, errors

1. Read `input`. Apply the row rules of the previous exercise inside this function. `split` and `parse` are enough here, because this exercise is tested and not proved. Rows are LF-separated decimal ASCII bytes in 0 through 255. Ignore empty rows. Count every nonempty invalid row once.
2. Write the accepted values to `output` in order, even when the vector is empty. Return the rejected row count. If the read failed, write an empty file and return 255.
3. The grader reads your output back. It displays `[status, file_bytes]`. For `7\nbad\n3\n` expect `[1,[7,3]]`. For `null` expect `[255,[]]`.

Each input is at most 256 bytes, so at most 128 nonempty rows can be rejected. The driver supplies a writable output path. For this exercise you can unwrap the write. In an application, return the write error to the caller.

### Hints
- Keep the vector and counter outside the match so both paths reach the write.
- After accepting a row, continue immediately. The remaining nonempty rows are rejects. Count one with `rejected = rejected.saturating_add(1)`.

### Starter
```rattle
#[unconfined]
pub fn solve(input: &str, output: &str) -> u8 {
    let mut values: Vec<u8> = Vec::new();
    let mut rejected = 0u8;
    // Read the file and classify each row.
    std::fs::write(output, &values).unwrap();
    rejected
}
```

### Solution
```rattle
#[unconfined]
pub fn solve(input: &str, output: &str) -> u8 {
    let mut values = Vec::new();
    let mut rejected = 0u8;
    match std::fs::read(input) {
        Ok(bytes) => {
            for row in bytes.split(|&b| b == 10) {
                if row.is_empty() { continue; }
                let parsed = std::str::from_utf8(row).ok().and_then(|s| s.parse::<u8>().ok());
                if row.iter().all(|b| b.is_ascii_digit()) {
                    if let Some(n) = parsed {
                        values.push(n);
                        continue;
                    }
                }
                rejected = rejected.saturating_add(1);
            }
        },
        Err(_) => rejected = 255,
    }
    std::fs::write(output, &values).unwrap();
    rejected
}
```

### Files
```python file=problem.py
def parse(data):
    for row in bytes(data).split(b'\n'):
        if row:
            yield int(row) if row.isdigit() and int(row) <= 255 else None

from gymkit.spec import Problem

def reference(input):
    if input is None:
        return [255, []]
    values = list(parse(input))
    return [values.count(None), [v for v in values if v is not None]]

def cases():
    return [dict(zip(['input'], values)) for values in [
        ([48, 48, 55, 10, 10, 50, 53, 54, 10, 48, 10],),
        ([],),
        ([10],),
        ([43, 55, 10, 57, 32, 10, 49, 48, 13, 10],),
        ([50, 53, 53, 10, 48, 10, 50, 53, 53],),
        ([255, 10, 52],),
        ([48, 48, 48, 48, 48, 48, 48, 48, 48, 48, 48, 48, 51],),
        ([55, 10, 98, 97, 100, 10, 51, 10],),
        (None,),
        ([120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10, 120, 10],),
    ]]

def build():
    return Problem(slug="journal_export", title="Export the journal and count rejections", difficulty="medium",
                   summary="Create a binary output file and return an import status.", params=['input'],
                   reference=reference, functional_cases=cases)
```

### Editorial
Keeping the write outside the match ensures that even a missing input produces an output file. The status lets an operator distinguish a failed read from a successful empty export.

```rattle
#[unconfined]
pub fn solve(input: &str, output: &str) -> u8 {
    let mut values = Vec::new();
    let mut rejected = 0u8;
    match std::fs::read(input) {
        Ok(bytes) => {
            for row in bytes.split(|&b| b == 10) {
                if row.is_empty() { continue; }
                let parsed = std::str::from_utf8(row).ok().and_then(|s| s.parse::<u8>().ok());
                if row.iter().all(|b| b.is_ascii_digit()) {
                    if let Some(n) = parsed {
                        values.push(n);
                        continue;
                    }
                }
                rejected = rejected.saturating_add(1);
            }
        },
        Err(_) => rejected = 255,
    }
    std::fs::write(output, &values).unwrap();
    rejected
}
```

# 20 · Project · Networking with UDP and TCP
Exchange a datagram, decode a byte stream and answer a client over a loopback connection.

## Send a UDP beacon
id: datagrams
minutes: 10
summary: Bind a receiver and send a single packet to its assigned port.
concepts: UDP, UdpSocket, socket addresses, loopback

A sensor broadcasts its latest reading to a collector in the real system. For development both ends run on one machine. The loopback address `127.0.0.1` routes packets back to this host. The worker isolates the network, so the exercise needs no Internet access.

**1. Bind two sockets.** The tuple `(std::net::Ipv4Addr::LOCALHOST, 0u16)` requests a free local port. Ask the receiver for `local_addr()` after binding. That address now includes its assigned port.

**2. Send a datagram.** `tx.send_to(data, destination)` sends one message. Send before waiting for the receive on this single thread. UDP preserves message boundaries, but delivery and ordering are not guaranteed. A production receiver should set a timeout and decide what to do about missing or repeated readings.

**3. Receive once.** `rx.recv_from(&mut buf)` yields the count and source address on success. Only `buf[..n]` belongs to this packet. The lab buffer holds the largest allowed packet, 256 bytes.

Run this in a sandbox with loopback enabled. Both endpoints are in the same program. The example uses `unwrap` to make any local I/O failure visible.

```rattle
#[unconfined]
fn main() {
    let local = (std::net::Ipv4Addr::LOCALHOST, 0u16);
    let rx = std::net::UdpSocket::bind(local).unwrap();
    let tx = std::net::UdpSocket::bind(local).unwrap();
    let destination = rx.local_addr().unwrap();
    tx.send_to(&[1u8, 42, 8], destination).unwrap();
    let mut buf = [0u8; 8];
    let (n, _) = rx.recv_from(&mut buf).unwrap();
    if n <= buf.len() {
        println!("{} {:?}", n, &buf[..n]);
    }
}
```

**Expected output**

```text
3 [1, 42, 8]
```

**Step by step**

1. Bind the receiver and sender on the local machine. Each bind asks the OS for a free port.
2. Send version 1, sensor ID 42 and reading 8 to the destination returned by the receiving socket.
3. Check `n <= buf.len()`. This gives the verifier the bound it needs for `&buf[..n]`. Print the three received bytes and leave the five unused slots out.

**Trace a malformed beacon.** A valid beacon contains version, sensor ID and reading. After receiving `[1,42]` into a zero-filled buffer, the third slot contains 0. Reporting sensor 42 with reading 0 would invent data. Check the count before reading any field.

**Predict** · Send `[1, 42, 0]` instead. Does the final zero count toward the received length?

<details><summary>Show the reasoning</summary>

The count is 3 and the slice is `[1, 42, 0]`. The receive operation reports the packet length. A zero inside that range is data.

</details>

## Receive and validate a sensor beacon
id: udp_beacon
difficulty: medium
minutes: 14
summary: Send a loopback packet and decode its received bytes.
concepts: UdpSocket, send_to, recv_from

1. Use the two bound sockets in the starter. Send `data` from `tx` to the actual address of `rx`.
2. Receive one datagram into the buffer. Accept exactly three bytes with version 1. Return `[id,reading]` or an empty vector for every other packet.
3. Try `[1,7,0]`, then `[1,7]` and `[1,7,0,0]`. Only the first produces `[7,0]`.

The exercise provides working local sockets. You may unwrap I/O results here. The grader observes the returned bytes. Check your code reads from the receiving socket.

### Hints
- Use rx.local_addr().unwrap() as the destination.
- Destructure the pair from recv_from. Check n before checking the version.

### Starter
```rattle
#[unconfined]
pub fn solve(data: &[u8]) -> Vec<u8> {
    let local = (std::net::Ipv4Addr::LOCALHOST, 0u16);
    let rx = std::net::UdpSocket::bind(local).unwrap();
    let tx = std::net::UdpSocket::bind(local).unwrap();
    // Send to the receiver before calling recv_from.
    let mut buf = [0u8; 256];
    // Decode the received packet.
    Vec::new()
}
```

### Solution
```rattle
#[unconfined]
pub fn solve(data: &[u8]) -> Vec<u8> {
    let local = (std::net::Ipv4Addr::LOCALHOST, 0u16);
    let rx = std::net::UdpSocket::bind(local).unwrap();
    let tx = std::net::UdpSocket::bind(local).unwrap();
    tx.send_to(data, rx.local_addr().unwrap()).unwrap();
    let mut buf = [0u8; 256];
    let (n, _) = rx.recv_from(&mut buf).unwrap();
    if n == 3 && buf[0] == 1 { vec![buf[1], buf[2]] } else { Vec::new() }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(data):
    return data[1:] if len(data) == 3 and data[0] == 1 else []

def cases():
    return [dict(zip(['data'], values)) for values in [
        ([1, 7, 0],),
        ([1, 7],),
        ([1, 7, 0, 0],),
        ([2, 1, 1],),
        ([],),
        ([1, 255, 255],),
        ([1, 0, 9],),
        ([1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1],),
    ]]

def build():
    return Problem(slug="udp_beacon", title="Receive and validate a sensor beacon", difficulty="medium",
                   summary="Send a loopback packet and decode its received bytes.", params=['data'],
                   reference=reference, functional_cases=cases)
```

### Editorial
Binding the receiver first gives the sender a known destination. The length test rejects both truncation and trailing data. An all-zero payload is valid for version 1.

```rattle
#[unconfined]
pub fn solve(data: &[u8]) -> Vec<u8> {
    let local = (std::net::Ipv4Addr::LOCALHOST, 0u16);
    let rx = std::net::UdpSocket::bind(local).unwrap();
    let tx = std::net::UdpSocket::bind(local).unwrap();
    tx.send_to(data, rx.local_addr().unwrap()).unwrap();
    let mut buf = [0u8; 256];
    let (n, _) = rx.recv_from(&mut buf).unwrap();
    if n == 3 && buf[0] == 1 { vec![buf[1], buf[2]] } else { Vec::new() }
}
```

## Is the request complete?
id: complete_frames
minutes: 12
summary: Follow length bytes through a stream and prove when a request ends cleanly.
concepts: framing, state machine, loop invariant, partial input

TCP delivers bytes in order, but it doesn’t keep your messages apart. The sender writes twice, and the receiver may see one piece, or five. So a protocol has to say where a message ends. That is called **framing**. Ours is simple: a frame is one length byte followed by exactly that many readings. Try `[2, 4, 9, 0, 1, 3]`:

| Length | Payload | Peak | Remaining bytes |
|---|---|---|---|
| 2 | 4, 9 | 9 | 0, 1, 3 |
| 0 | empty | 0 | 1, 3 |
| 1 | 3 | 3 | empty |

A frame that is cut short means that the connection broke or the sender has a mistake. Find out before you answer, or the client gets half of a reply to a broken request.

```rattle
#[total]
fn complete(data: &[u8]) -> bool
    ensures { result ≡ specs.ends 0 data.now }
{
    let mut left = 0u8;
    for &x in data {
        if left == 0 {
            left = x;
        } else {
            left -= 1;
        }
    }
    left == 0
}

#[unconfined]
fn main() {
    println!("{} {}", complete(&[1, 8, 0]), complete(&[1, 8, 2, 9]));
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌-◌
from native.Bool use eqb
from std.Bool use Bool, cond
from std.List use List, [], ◌∷◌

abbrev pub ends : ℕ → List ℕ → Bool
ends left [] = eqb left 0
ends left (x ∷ rest) = cond (eqb left 0) (ends x rest) (ends (left - 1) rest)

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌
from Rattle.dock.crate.given use complete-given
from Rattle.dock.specs use ends

abbrev pub complete {𝓁} : complete-given {𝓁, _}
complete = record {
  loop-x = λ now. ends now.left now.x-iterator ≡ ends 0 now.data.now;
}
```

**Expected output**

```text
true false
```

**Step by step**

1. `left` is the number of readings that the current frame still needs. When it is 0, the next byte is a length.
2. `ends left rest` asks the question for the rest of the bytes: does the request end exactly at the end of a frame? With nothing left to read, the answer is yes if `left` is 0.
3. In `[1, 8, 0]` the 8 completes the first frame. The length 0 begins and completes the second.
4. In `[1, 8, 2, 9]` the second frame promises two readings and gets one. `left` is 1 at the end.
5. The invariant looks ahead, as in chapter 11: the answer from here is the whole answer.

The program never needs a whole frame in memory. `left` is all that it has to remember, so it could stop after any byte and go on when more arrive.

**Predict** · Which result changes if you append 7 to each input?

<details><summary>Show the reasoning</summary>

Both change. The first now ends with a length of 7 and no readings. The second now has its payload, 9 and 7.

</details>

## Decode a stream of sensor frames
id: decode_frames
difficulty: hard
minutes: 35
summary: Prove a frame decoder that reads one byte at a time.
concepts: framing, state machine, loop invariant, lemma

A request consists of frames. Each has one length byte and then exactly that many readings. Return the peak of every frame, and 0 for an empty frame. If the last frame is cut short, return an empty vector for the whole request. `[1, 8, 0]` gives `[8, 0]`, and `[1, 8, 2, 3]` gives `[]`.

This decoder extends the one from the lesson. It takes one byte at a time and keeps two numbers: how many readings of the current frame are `left`, and the `high`est so far.

`specs/Lib.antt` splits the answer into two definitions. `complete left rest` is `ends` from the lesson. `peaks left high rest` lists the peaks still to come.

1. The body has a mistake that shows with two frames, and it never checks for a cut. Repair it.
2. The invariant covers the cut. Add the part about the peaks.

### Hints
- What is `high` when the second frame begins?
- At the end, `left` tells you whether the last frame is complete.
- What is in `now.out`, followed by the peaks still to come, is the list of all peaks.
- Between two frames, `high` may still hold an old peak, while the definition says 0. The lemma `fresh` in `proofs/Lib.antt` shows that this makes no difference.

### Starter
```rattle
#[total]
pub fn solve(data: &[u8]) -> Vec<u8>
    ensures { result ≡ cond (specs.complete 0 data.now) (specs.peaks 0 0 data.now) [] }
{
    let mut left = 0u8;
    let mut high = 0u8;
    let mut out = Vec::new();
    for &x in data {
        if left == 0 {
            left = x;
        } else {
            left -= 1;
            if x > high {
                high = x;
            }
        }
        if left == 0 {
            out.push(high);
        }
    }
    out
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌-◌, max
from native.Bool use eqb
from std.Bool use Bool, cond
from std.List use List, [], ◌∷◌

abbrev pub complete : ℕ → List ℕ → Bool
complete left [] = eqb left 0
complete left (x ∷ rest) = cond (eqb left 0) (complete x rest) (complete (left - 1) rest)

abbrev pub peaks : ℕ → ℕ → List ℕ → List ℕ
peaks left high [] = []
peaks left high (x ∷ rest) =
  cond (eqb left 0)
    (cond (eqb x 0) (0 ∷ peaks 0 0 rest) (peaks x 0 rest))
    (cond (eqb left 1) (max high x ∷ peaks 0 0 rest) (peaks (left - 1) (max high x) rest))

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use complete, peaks
from std.List use ◌++◌

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-x = λ now. complete now.left now.x-iterator ≡ complete 0 now.data.now;
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌≡◌
from std.List use List, [], ◌∷◌, append-nil, append_assoc
from Rattle.dock.specs use peaks
from std.Path use refl
from Rattle.core.specs.Lemmas.Auto use auto

-- Between two frames, the old peak no longer matters
pub fresh : (high : ℕ) (xs : List ℕ) → peaks 0 high xs ≡ peaks 0 0 xs
fresh high [] = refl
fresh high (x ∷ rest) = grind

pub ruleset default_tactic = (auto, append-nil, append_assoc, fresh)
```

### Solution
```rattle
#[total]
pub fn solve(data: &[u8]) -> Vec<u8>
    ensures { result ≡ cond (specs.complete 0 data.now) (specs.peaks 0 0 data.now) [] }
{
    let mut left = 0u8;
    let mut high = 0u8;
    let mut out = Vec::new();
    for &x in data {
        if left == 0 {
            left = x;
            high = 0;
        } else {
            left -= 1;
            if x > high {
                high = x;
            }
        }
        if left == 0 {
            out.push(high);
        }
    }
    if left > 0 {
        return Vec::new();
    }
    out
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌-◌, max
from native.Bool use eqb
from std.Bool use Bool, cond
from std.List use List, [], ◌∷◌

abbrev pub complete : ℕ → List ℕ → Bool
complete left [] = eqb left 0
complete left (x ∷ rest) = cond (eqb left 0) (complete x rest) (complete (left - 1) rest)

abbrev pub peaks : ℕ → ℕ → List ℕ → List ℕ
peaks left high [] = []
peaks left high (x ∷ rest) =
  cond (eqb left 0)
    (cond (eqb x 0) (0 ∷ peaks 0 0 rest) (peaks x 0 rest))
    (cond (eqb left 1) (max high x ∷ peaks 0 0 rest) (peaks (left - 1) (max high x) rest))

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use complete, peaks
from std.List use ◌++◌

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-x = λ now. (complete now.left now.x-iterator ≡ complete 0 now.data.now)
      × (now.out ++ peaks now.left now.high now.x-iterator ≡ peaks 0 0 now.data.now);
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌≡◌
from std.List use List, [], ◌∷◌, append-nil, append_assoc
from Rattle.dock.specs use peaks
from std.Path use refl
from Rattle.core.specs.Lemmas.Auto use auto

-- Between two frames, the old peak no longer matters
pub fresh : (high : ℕ) (xs : List ℕ) → peaks 0 high xs ≡ peaks 0 0 xs
fresh high [] = refl
fresh high (x ∷ rest) = grind

pub ruleset default_tactic = (auto, append-nil, append_assoc, fresh)
```

### Files
```python file=problem.py
def decode(data):
    peaks = []
    offset = 0
    while offset < len(data):
        end = offset + 1 + data[offset]
        if end > len(data):
            return None
        peaks.append(max(data[offset+1:end], default=0))
        offset = end
    return peaks

from gymkit.spec import Problem

def reference(data):
    return decode(data) or []

def cases():
    return [dict(zip(['data'], values)) for values in [
        ([2, 4, 9, 0, 1, 3],),
        ([],),
        ([0, 0],),
        ([1, 255],),
        ([2, 7],),
        ([1, 8, 3, 4],),
        ([1, 0, 2, 0, 1],),
        ([255, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 64, 65, 66, 67, 68, 69, 70, 71, 72, 73, 74, 75, 76, 77, 78, 79, 80, 81, 82, 83, 84, 85, 86, 87, 88, 89, 90, 91, 92, 93, 94, 95, 96, 97, 98, 99, 100, 101, 102, 103, 104, 105, 106, 107, 108, 109, 110, 111, 112, 113, 114, 115, 116, 117, 118, 119, 120, 121, 122, 123, 124, 125, 126, 127, 128, 129, 130, 131, 132, 133, 134, 135, 136, 137, 138, 139, 140, 141, 142, 143, 144, 145, 146, 147, 148, 149, 150, 151, 152, 153, 154, 155, 156, 157, 158, 159, 160, 161, 162, 163, 164, 165, 166, 167, 168, 169, 170, 171, 172, 173, 174, 175, 176, 177, 178, 179, 180, 181, 182, 183, 184, 185, 186, 187, 188, 189, 190, 191, 192, 193, 194, 195, 196, 197, 198, 199, 200, 201, 202, 203, 204, 205, 206, 207, 208, 209, 210, 211, 212, 213, 214, 215, 216, 217, 218, 219, 220, 221, 222, 223, 224, 225, 226, 227, 228, 229, 230, 231, 232, 233, 234, 235, 236, 237, 238, 239, 240, 241, 242, 243, 244, 245, 246, 247, 248, 249, 250, 251, 252, 253, 254],),
    ]]

def build():
    return Problem(slug="decode_frames", title="Decode a stream of sensor frames", difficulty="hard",
                   summary="Prove a frame decoder that reads one byte at a time.", params=['data'],
                   reference=reference, functional_cases=cases)
```

### Editorial
A frame ends in the pass that brings `left` to 0. For an empty frame that is the pass that reads its header. So a single test at the end of the loop body covers both.

The peak has to start at 0 again with each header. Without that line, `[1, 9, 1, 3]` gives `[9, 9]`.

Two small definitions are easier to read than one that mixes peaks and errors. The contract joins them with `cond`. It also says plainly that a cut discards every peak, including those of complete frames.

Because the loop looks at one byte and its state, it could stop after any byte and go on when more data arrives. The invariant already describes that moment: `left` and `high` are all you need to keep between two reads.

```rattle
#[total]
pub fn solve(data: &[u8]) -> Vec<u8>
    ensures { result ≡ cond (specs.complete 0 data.now) (specs.peaks 0 0 data.now) [] }
{
    let mut left = 0u8;
    let mut high = 0u8;
    let mut out = Vec::new();
    for &x in data {
        if left == 0 {
            left = x;
            high = 0;
        } else {
            left -= 1;
            if x > high {
                high = x;
            }
        }
        if left == 0 {
            out.push(high);
        }
    }
    if left > 0 {
        return Vec::new();
    }
    out
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌-◌, max
from native.Bool use eqb
from std.Bool use Bool, cond
from std.List use List, [], ◌∷◌

abbrev pub complete : ℕ → List ℕ → Bool
complete left [] = eqb left 0
complete left (x ∷ rest) = cond (eqb left 0) (complete x rest) (complete (left - 1) rest)

abbrev pub peaks : ℕ → ℕ → List ℕ → List ℕ
peaks left high [] = []
peaks left high (x ∷ rest) =
  cond (eqb left 0)
    (cond (eqb x 0) (0 ∷ peaks 0 0 rest) (peaks x 0 rest))
    (cond (eqb left 1) (max high x ∷ peaks 0 0 rest) (peaks (left - 1) (max high x) rest))

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use complete, peaks
from std.List use ◌++◌

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-x = λ now. (complete now.left now.x-iterator ≡ complete 0 now.data.now)
      × (now.out ++ peaks now.left now.high now.x-iterator ≡ peaks 0 0 now.data.now);
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌≡◌
from std.List use List, [], ◌∷◌, append-nil, append_assoc
from Rattle.dock.specs use peaks
from std.Path use refl
from Rattle.core.specs.Lemmas.Auto use auto

-- Between two frames, the old peak no longer matters
pub fresh : (high : ℕ) (xs : List ℕ) → peaks 0 high xs ≡ peaks 0 0 xs
fresh high [] = refl
fresh high (x ∷ rest) = grind

pub ruleset default_tactic = (auto, append-nil, append_assoc, fresh)
```

## Frame a TCP request and send a reply
id: streams
minutes: 14
summary: Handle a byte stream whose read boundaries may move.
concepts: TCP, TcpStream, Read, Write, framing, EOF

A server reads a request, checks it and sends a reply. How does it know that the request is over? Our client sends a sequence of frames and closes its writing half to mark the end of one request. The frames are those of the last two pages, one length byte and then that many readings.

**1. Take the request apart.** The whole request is in memory here, so slices are handy. `while let Some((&size, rest)) = input.split_first()` takes the length byte off and stops at the end of the input. Compare `size` with `rest.len()`, and only then call `rest.split_at(size as usize)`, which gives the payload and the bytes after it. If any payload is short, discard the whole reply.

**2. Connect the service.** The test client connects to a `TcpListener` bound to an ephemeral loopback port. The driver accepts the connection, sends the request and calls `shutdown(Write)` on the client. Your function receives the server’s `TcpStream`. The client can still read your response.

**3. Reply once.** Validate all frames first. `std::io::Write::write_all(&mut stream, &reply)` handles short writes. When the server stream drops, the client can finish reading. Remove the client’s half-close on paper and trace the deadlock. Each side would wait for more bytes.

Run this in a sandbox with loopback enabled. Both endpoints are in the same program. The example uses `unwrap` to make any local I/O failure visible.

```rattle
#[unconfined]
fn main() {
    let local = (std::net::Ipv4Addr::LOCALHOST, 0u16);
    let listener = std::net::TcpListener::bind(local).unwrap();
    let mut client = std::net::TcpStream::connect(listener.local_addr().unwrap()).unwrap();
    let (mut server, _) = listener.accept().unwrap();

    std::io::Write::write_all(&mut client, &[2u8, 4, 9]).unwrap();
    client.shutdown(std::net::Shutdown::Write).unwrap();

    let mut request = Vec::new();
    std::io::Read::read_to_end(&mut server, &mut request).unwrap();
    if let Some((&size, payload)) = request.split_first() {
        if payload.len() == size as usize {
            let peak = payload.iter().copied().max().unwrap_or(0);
            std::io::Write::write_all(&mut server, &[peak]).unwrap();
        }
    }
    server.shutdown(std::net::Shutdown::Write).unwrap();

    let mut reply = Vec::new();
    std::io::Read::read_to_end(&mut client, &mut reply).unwrap();
    println!("{:?}", reply);
}
```

**Expected output**

```text
[9]
```

**Step by step**

1. Bind a listener, connect a client and accept its stream. Both ends live in this process, so no second terminal is needed.
2. Send one frame with two readings. The client closes its writing half to let the server read through EOF.
3. The server checks that the declared size matches the payload length and writes the peak, 9. Its own half-close lets the client finish reading.

Only use this read-to-EOF design for a bounded, one-request connection. A persistent service needs its own request boundary, size limit and timeout.

**Predict** · Change the header from 2 to 3 without adding another reading. What does the client receive?

<details><summary>Show the reasoning</summary>

The payload contains two bytes and the header promises three. The server skips the reply and closes its writing half. The client reaches EOF and prints `[]`.

</details>

**Chapter check** · The first byte gives the number of payload bytes. One read gives `[3, 9]` and the next gives `[5]`. Then the client closes its writing half. What can the server conclude?

- The first read contained a complete frame.
- The second read started a new frame.
- The frame is missing one payload byte.

<details><summary>Check your answer</summary>

The header requests three bytes. The stream supplied only 9 and 5 before EOF. Read boundaries have no role in the frame format.

</details>

## Serve a peak report over TCP
id: tcp_service
difficulty: hard
minutes: 25
summary: Handle a live request and return its status and wire response.
concepts: TcpStream, read_to_end, write_all, protocol

1. Read the supplied stream to EOF. The connected client has already sent up to 256 bytes and closed its writing half.
2. Reuse the length-prefixed decoder. Append one peak per frame, using 0 for an empty frame. On truncation return 1 without writing anything. An empty request is valid.
3. Write the complete response with `write_all`. Return 0 on success or 2 on a read or write error.

Return only the status byte from `solve`. The grader collects `[status, bytes_received_by_client]`. For `[2,4,9,0]` expect `[0,[9,0]]`. For `[2,4]` expect `[1,[]]`.

### Hints
- Call the trait methods with fully qualified names. Their first argument is &mut stream.
- Keep the reply in a vector until the last frame is checked. Do not send the status over TCP.

### Starter
```rattle
#[unconfined]
pub fn solve(mut stream: std::net::TcpStream) -> u8 {
    let mut request = Vec::new();
    if std::io::Read::read_to_end(&mut stream, &mut request).is_err() { return 2; }
    let mut input = request.as_slice();
    let mut output: Vec<u8> = Vec::new();
    // Parse frames. Return 1 on a short payload.
    // Write the reply or return 2.
    0
}
```

### Solution
```rattle
#[unconfined]
pub fn solve(mut stream: std::net::TcpStream) -> u8 {
    let mut request = Vec::new();
    if std::io::Read::read_to_end(&mut stream, &mut request).is_err() { return 2; }
    let mut input = request.as_slice();
    let mut output = Vec::new();
    while let Some((&size, rest)) = input.split_first() {
        if rest.len() < size as usize { return 1; }
        let (frame, tail) = rest.split_at(size as usize);
        output.push(frame.iter().copied().max().unwrap_or(0));
        input = tail;
    }
    if std::io::Write::write_all(&mut stream, &output).is_err() { return 2; }
    0
}
```

### Files
```python file=problem.py
def decode(data):
    peaks = []
    offset = 0
    while offset < len(data):
        end = offset + 1 + data[offset]
        if end > len(data):
            return None
        peaks.append(max(data[offset+1:end], default=0))
        offset = end
    return peaks

from gymkit.spec import Problem

def reference(request):
    peaks = decode(request)
    return [1, []] if peaks is None else [0, peaks]

def cases():
    return [dict(zip(['request'], values)) for values in [
        ([2, 4, 9, 0, 1, 3],),
        ([],),
        ([0, 0],),
        ([1, 255],),
        ([2, 7],),
        ([1, 8, 3, 4],),
        ([1, 0, 2, 0, 1],),
        ([255, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 64, 65, 66, 67, 68, 69, 70, 71, 72, 73, 74, 75, 76, 77, 78, 79, 80, 81, 82, 83, 84, 85, 86, 87, 88, 89, 90, 91, 92, 93, 94, 95, 96, 97, 98, 99, 100, 101, 102, 103, 104, 105, 106, 107, 108, 109, 110, 111, 112, 113, 114, 115, 116, 117, 118, 119, 120, 121, 122, 123, 124, 125, 126, 127, 128, 129, 130, 131, 132, 133, 134, 135, 136, 137, 138, 139, 140, 141, 142, 143, 144, 145, 146, 147, 148, 149, 150, 151, 152, 153, 154, 155, 156, 157, 158, 159, 160, 161, 162, 163, 164, 165, 166, 167, 168, 169, 170, 171, 172, 173, 174, 175, 176, 177, 178, 179, 180, 181, 182, 183, 184, 185, 186, 187, 188, 189, 190, 191, 192, 193, 194, 195, 196, 197, 198, 199, 200, 201, 202, 203, 204, 205, 206, 207, 208, 209, 210, 211, 212, 213, 214, 215, 216, 217, 218, 219, 220, 221, 222, 223, 224, 225, 226, 227, 228, 229, 230, 231, 232, 233, 234, 235, 236, 237, 238, 239, 240, 241, 242, 243, 244, 245, 246, 247, 248, 249, 250, 251, 252, 253, 254],),
    ]]

def build():
    return Problem(slug="tcp_service", title="Serve a peak report over TCP", difficulty="hard",
                   summary="Handle a live request and return its status and wire response.", params=['request'],
                   reference=reference, functional_cases=cases)
```

### Editorial
A buffered response lets us reject a late truncation before sending any peaks. A transport failure during the write can still leave a partial response, so the service reports that error separately.

```rattle
#[unconfined]
pub fn solve(mut stream: std::net::TcpStream) -> u8 {
    let mut request = Vec::new();
    if std::io::Read::read_to_end(&mut stream, &mut request).is_err() { return 2; }
    let mut input = request.as_slice();
    let mut output = Vec::new();
    while let Some((&size, rest)) = input.split_first() {
        if rest.len() < size as usize { return 1; }
        let (frame, tail) = rest.split_at(size as usize);
        output.push(frame.iter().copied().max().unwrap_or(0));
        input = tail;
    }
    if std::io::Write::write_all(&mut stream, &output).is_err() { return 2; }
    0
}
```

# 21 · Threads and borrowed data
Spawn owned work and join two calculations over borrowed slices.

## Spawn work and join it
id: thread_lifecycle
minutes: 12
summary: Follow ownership and completion across a thread boundary.
concepts: thread, spawn, move, JoinHandle, Send, Sync

A thread can make progress independently of its caller. A closure describes the work. Its captures are the input, and its final expression supplies the output. In plain Rattle, joining a thread returns the worker’s value directly.

```rattle
fn compare(reading: u8, other: u8) -> u8 {
    let job = std::thread::spawn(move || reading.saturating_add(1));
    let local = other.saturating_add(1);
    let remote = job.join();
    remote.max(local)
}

#[unconfined]
fn main() {
    println!("{}", compare(9, 4));
}
```

**Expected output**

```text
10
```

**Step by step**

1. Enter `compare` with inputs 9 and 4. Move the first reading into a closure and give it to a new thread.
2. The worker computes 10. The caller computes 5 before waiting for the worker.
3. Join the worker to obtain its result. The larger value flows back through `compare` and is printed by `main`.

For readings 9 and 4, the worker produces 10 and the caller computes 5. Either computation may finish first. The caller uses the worker’s answer only after joining. Calling `join` immediately after `spawn` would remove the opportunity to overlap useful work. Dropping the handle detaches the worker, so keep the handle when the result matters.

**Decide what crosses the boundary.** `move` captures values by value. A byte can be copied. Moving a vector transfers its ownership. Moving a reference only transfers the reference, so it cannot make borrowed local storage live forever. An independently spawned worker must own its data or use references with sufficient lifetime. `Send` concerns transferring a value to another thread. `Sync` concerns sharing a reference across threads.

**Know the limits.** In plain Rattle a panic aborts the process. A normal join may block, and these practice functions do not establish deadlock freedom. The two-thread examples use tiny inputs so their answers are easy to trace. Thread startup will usually dominate the work at that scale. For a real workload, measure against a sequential version and limit the number of workers.

**Predict** · Swap the arguments to `compare`. Which thread produces the larger value?

<details><summary>Show the reasoning</summary>

The caller now computes 10 and the worker computes 5. The maximum stays 10, regardless of which finishes first.

</details>

## Overlap two independent calculations
id: spawn_job
difficulty: easy
minutes: 5
summary: Spawn a worker, use the caller and combine both results.
concepts: spawn, move, join, closure

Spawn a worker to double `a` with saturation. While it runs, compute `b / 2` locally. Join and return the saturated sum of those two results. For `(12, 9)` return 28. Keep the local calculation between spawn and join.

### Hints
- The worker can own a copy of a. Use a move closure with no parameters.
- In plain Rattle `job.join()` gives the byte directly.

### Starter
```rattle
pub fn solve(a: u8, b: u8) -> u8 {
    let job = std::thread::spawn(move || a);
    let local = b / 2;
    job.join().saturating_add(local)
}
```

### Solution
```rattle
pub fn solve(a: u8, b: u8) -> u8 {
    let task = std::thread::spawn(move || a.saturating_mul(2));
    let local = b / 2;
    task.join().saturating_add(local)
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(a, b):
    return min(255, 2*a + b//2)

def cases():
    return [dict(zip(['a', 'b'], values)) for values in [
        (12, 9),
        (0, 0),
        (128, 0),
        (127, 2),
        (255, 255),
        (1, 255),
        (20, 7),
    ]]

def build():
    return Problem(slug="spawn_job", title="Overlap two independent calculations", difficulty="easy",
                   summary="Spawn a worker, use the caller and combine both results.", params=['a', 'b'],
                   reference=reference, functional_cases=cases)
```

### Editorial
There is no shared mutable state. The worker performs its own arithmetic, the parent computes a local result and the join supplies a synchronization point. The output is independent of which task finishes first.

```rattle
pub fn solve(a: u8, b: u8) -> u8 {
    let task = std::thread::spawn(move || a.saturating_mul(2));
    let local = b / 2;
    task.join().saturating_add(local)
}
```

## Two borrowed halves, one reduction
id: parallel_slices
minutes: 14
summary: Split work between two threads and prove the combined answer.
concepts: thread::join, split_at, borrowing, lemma, total_if

When work must borrow from a caller, `std::thread::join` runs two closures and waits for both before returning a pair. The two outputs occupy argument order, independent of completion order.

This program asks whether any sensor of a belt has stopped, that is, whether a speed is 0. Two threads search one half each. Here the answer isn’t only tested. It is proved for every list and for every order in which the threads can run.

```rattle
#[total]
fn stopped(part: &[u8]) -> bool
    ensures { result ≡ specs.stopped part.now }
{
    for &speed in part {
        if speed == 0 {
            return true;
        }
    }
    false
}

fn any_stopped(data: &[u8]) -> bool
    total_if { 2 < this-call.lock_limit }
    panics_only_if { ⊥ }
    ensures { result ≡ specs.stopped data.now }
{
    let (left, right) = data.split_at(data.len() / 2);
    let (a, b) = std::thread::join(|| stopped(left), || stopped(right));
    a || b
}

#[unconfined]
fn main() {
    println!("{} {}", any_stopped(&[8, 4, 9, 0, 6]), any_stopped(&[7]));
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ
from native.Bool use eqb
from std.Bool use Bool, cond, false, true
from std.List use List, [], ◌∷◌

abbrev pub stopped : List ℕ → Bool
stopped [] = false
stopped (x ∷ rest) = cond (eqb x 0) true (stopped rest)

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌
from Rattle.dock.crate.given use stopped-given
from Rattle.dock.specs use stopped as is-stopped

abbrev pub stopped {𝓁} : stopped-given {𝓁, _}
stopped = record {
  loop-speed = λ now. is-stopped now.speed-iterator ≡ is-stopped now.part.now;
}

//@ proofs/Lib.antt
from Prim.Native.Nat use zero, suc
from RattleGenerated.Prelude use ℕ, ◌≡◌
from native.List use take, drop
from std.Bool use cond, true
from std.List use List, [], ◌∷◌
from Rattle.dock.specs use stopped
from Rattle.core.specs.Lemmas.Auto use auto

pub stopped-split : (n : ℕ) (xs : List ℕ)
    → cond (stopped (take n xs)) true (stopped (drop n xs)) ≡ stopped xs
stopped-split zero xs = grind
stopped-split (suc n) [] = grind
stopped-split (suc n) (x ∷ rest) = grind (stopped-split n rest)

pub ruleset default_tactic = (auto, stopped-split)
```

**Expected output**

```text
true false
```

**Step by step**

1. `split_at` cuts the slice into two borrowed halves. Its contract says that they are `take n data` and `drop n data`, the first `n` items and the rest. For a length of 1, the left half is empty.
2. Each closure calls `stopped` on its half. `stopped` is an ordinary proved loop and knows nothing about threads.
3. `join` waits for both and returns the pair in argument order. The answer is `a || b`.
4. The checker knows the answers for the two halves. The lemma `stopped-split` says that together they are the answer for the whole list, wherever the cut is. Its proof goes along the list, like the ones in chapter 13.

**Three clauses instead of `#[total]`.** A total function has to end whatever its caller holds. A function that waits for another thread can’t promise that. So `any_stopped` says it in detail:

| Clause | Meaning |
|---|---|
| `total_if { 2 < this-call.lock_limit }` | It ends if its caller may still take locks. Waiting for a thread counts as taking a lock, so the limit has to be above 2 even without locks. The next chapter explains lock levels |
| `panics_only_if { ⊥ }` | It never panics |
| `ensures { ... }` | What it returns |

A parallel reduction works when combining local summaries gives the same result as processing the original data. Here `||` combines the halves, and `false` is the answer for an empty one. The exercise uses the maximum. Maximum is associative and 0 is its identity for bytes. For averages, averaging two local means loses information when the halves have different sizes. Carry a sum and a count instead.

**Estimate the work.** Both workers together visit n elements. With enough cores and equal halves the longest scan visits roughly n/2 elements. The split and merge still cost time. Splitting into one worker per reading would increase overhead and resource use.

**Predict** · The second closure searches `left` by mistake. Which part of the proof fails?

<details><summary>Show the reasoning</summary>

The `ensures` of `any_stopped`. The checker then knows the answer for `take n data` twice and nothing about `drop n data`, so the lemma doesn’t apply. A test with a zero in the left half would still pass.

</details>

**Chapter check** · Two closures passed to `std::thread::join` compute minima. The first reads `[6, 3]` and the second reads `[2, 8]`. The second finishes first. What pair does the caller receive?

- `(Some(3), Some(2))`
- `(Some(2), Some(3))`
- `(None, Some(2))`

<details><summary>Check your answer</summary>

The first closure supplies the first component of the returned pair. Both slices contain readings and the join waits for both answers.

</details>

## Reduce two slices concurrently
id: parallel_peak
difficulty: medium
minutes: 18
summary: Search two halves in two threads and prove that the merged answer is the peak.
concepts: thread::join, split_at, lemma, induction

Find the highest reading with two threads. Split `data` at half its length, search both halves with `std::thread::join`, and combine the two answers. An empty slice has peak 0. For `[9, 1, 4, 7, 8]` the halves give 9 and 8, and the answer is 9.

The helper `highest` is finished and proved. The starter starts two threads, but the answer is wrong.

1. Repair the call and the merge.
2. The checker then knows the peak of `take n data` and the peak of `drop n data`. It can’t see on its own that the larger one is the peak of `data`. Add this lemma to `proofs/Lib.antt`, prove it by induction and name it in the tactic:

`peak-split : (n : ℕ) (xs : List ℕ) → max (peak (take n xs)) (peak (drop n xs)) ≡ peak xs`

### Hints
- Which half does the second closure read? And what does the last line do with `b`?
- The proof has the same three cases as `stopped-split` in the lesson: a cut at 0, an empty list, and a cut of `suc n` in `x ∷ rest`.
- In the last case, pass the fact for the shorter list: `grind (peak-split n rest)`.
- The new rule works only if it is in the list: `(auto, peak-split)`.

### Starter
```rattle
pub fn solve(data: &[u8]) -> u8
    total_if { 2 < this-call.lock_limit }
    panics_only_if { ⊥ }
    ensures { result ≡ specs.peak data.now }
{
    #[total]
    fn highest(part: &[u8]) -> u8
        ensures { result ≡ specs.peak part.now }
    {
        let mut high = 0;
        for &x in part {
            if x > high {
                high = x;
            }
        }
        high
    }

    let (left, right) = data.split_at(data.len() / 2);
    let (a, b) = std::thread::join(|| highest(left), || highest(left));
    if a > b { b } else { a }
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, max
from std.List use List, [], ◌∷◌

abbrev pub peak : List ℕ → ℕ
peak [] = 0
peak (x ∷ rest) = max x (peak rest)

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌, max
from Rattle.dock.crate.given use solve-block-1-highest-given
from Rattle.dock.specs use peak

abbrev pub solve-block-1-highest {𝓁} : solve-block-1-highest-given {𝓁, _}
solve-block-1-highest = record {
  loop-x = λ now. max now.high (peak now.x-iterator) ≡ peak now.part.now;
}

//@ proofs/Lib.antt
from Prim.Native.Nat use zero, suc
from RattleGenerated.Prelude use ℕ, ◌≡◌, max
from native.List use take, drop
from std.List use List, [], ◌∷◌
from Rattle.dock.specs use peak
from Rattle.core.specs.Lemmas.Auto use auto

-- Your lemma goes here

pub ruleset default_tactic = (auto)
```

### Solution
```rattle
pub fn solve(data: &[u8]) -> u8
    total_if { 2 < this-call.lock_limit }
    panics_only_if { ⊥ }
    ensures { result ≡ specs.peak data.now }
{
    #[total]
    fn highest(part: &[u8]) -> u8
        ensures { result ≡ specs.peak part.now }
    {
        let mut high = 0;
        for &x in part {
            if x > high {
                high = x;
            }
        }
        high
    }

    let (left, right) = data.split_at(data.len() / 2);
    let (a, b) = std::thread::join(|| highest(left), || highest(right));
    if a > b { a } else { b }
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, max
from std.List use List, [], ◌∷◌

abbrev pub peak : List ℕ → ℕ
peak [] = 0
peak (x ∷ rest) = max x (peak rest)

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌, max
from Rattle.dock.crate.given use solve-block-1-highest-given
from Rattle.dock.specs use peak

abbrev pub solve-block-1-highest {𝓁} : solve-block-1-highest-given {𝓁, _}
solve-block-1-highest = record {
  loop-x = λ now. max now.high (peak now.x-iterator) ≡ peak now.part.now;
}

//@ proofs/Lib.antt
from Prim.Native.Nat use zero, suc
from RattleGenerated.Prelude use ℕ, ◌≡◌, max
from native.List use take, drop
from std.List use List, [], ◌∷◌
from Rattle.dock.specs use peak
from Rattle.core.specs.Lemmas.Auto use auto

pub peak-split : (n : ℕ) (xs : List ℕ) → max (peak (take n xs)) (peak (drop n xs)) ≡ peak xs
peak-split zero xs = grind
peak-split (suc n) [] = grind
peak-split (suc n) (x ∷ rest) = grind (peak-split n rest)

pub ruleset default_tactic = (auto, peak-split)
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(data):
    return max(data, default=0)

def cases():
    return [dict(zip(['data'], values)) for values in [
        ([9, 1, 4, 7, 8],),
        ([],),
        ([45],),
        ([4, 2, 7, 255],),
        ([1, 9, 0, 2, 1],),
        ([0, 0],),
        ([7, 1, 2, 3],),
    ]]

def build():
    return Problem(slug="parallel_peak", title="Reduce two slices concurrently", difficulty="medium",
                   summary="Search two halves in two threads and prove that the merged answer is the peak.", params=['data'],
                   reference=reference, functional_cases=cases)
```

### Editorial
The lemma is the reason why this problem can be split at all. It holds for every cut, so the middle is only a choice for speed. A cut at 0 would be just as right and no faster.

Nothing in the contract mentions threads or time. A caller learns that the call returns the peak and that it ends, if the caller may still take a lock. The proof covers every order in which the threads can run, because each thread’s promise depends on its own half only.

Try the same with an average, and look for the lemma. There is none: the averages of two halves of different sizes don’t determine the average of the whole.

```rattle
pub fn solve(data: &[u8]) -> u8
    total_if { 2 < this-call.lock_limit }
    panics_only_if { ⊥ }
    ensures { result ≡ specs.peak data.now }
{
    #[total]
    fn highest(part: &[u8]) -> u8
        ensures { result ≡ specs.peak part.now }
    {
        let mut high = 0;
        for &x in part {
            if x > high {
                high = x;
            }
        }
        high
    }

    let (left, right) = data.split_at(data.len() / 2);
    let (a, b) = std::thread::join(|| highest(left), || highest(right));
    if a > b { a } else { b }
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, max
from std.List use List, [], ◌∷◌

abbrev pub peak : List ℕ → ℕ
peak [] = 0
peak (x ∷ rest) = max x (peak rest)

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌, max
from Rattle.dock.crate.given use solve-block-1-highest-given
from Rattle.dock.specs use peak

abbrev pub solve-block-1-highest {𝓁} : solve-block-1-highest-given {𝓁, _}
solve-block-1-highest = record {
  loop-x = λ now. max now.high (peak now.x-iterator) ≡ peak now.part.now;
}

//@ proofs/Lib.antt
from Prim.Native.Nat use zero, suc
from RattleGenerated.Prelude use ℕ, ◌≡◌, max
from native.List use take, drop
from std.List use List, [], ◌∷◌
from Rattle.dock.specs use peak
from Rattle.core.specs.Lemmas.Auto use auto

pub peak-split : (n : ℕ) (xs : List ℕ) → max (peak (take n xs)) (peak (drop n xs)) ≡ peak xs
peak-split zero xs = grind
peak-split (suc n) [] = grind
peak-split (suc n) (x ∷ rest) = grind (peak-split n rest)

pub ruleset default_tactic = (auto, peak-split)
```

# 22 · Shared state, atomics and channels
Share a value between owners, protect updates with a lock and close a channel cleanly.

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
| What must you prove? | Nothing in ordinary code, which may panic. Total code can’t call `borrow` or `borrow_mut`, since their contracts always allow a panic. It uses `try_borrow` and `try_borrow_mut`, which return a `Result` |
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

## Shared ownership and critical sections
id: shared_state
minutes: 13
summary: Explain why the entire read–modify–write operation belongs under one guard.
concepts: Arc, Mutex, guards, deadlock, lock order

Two workers add 4 and 7 to a shared zero. If both read zero before either writes, the final result could be 4 or 7. This is a lost update. Protecting each individual read and write separately still allows that interleaving.

```rattle
#[unconfined]
fn main() {
    let shared = std::sync::Arc::new(std::sync::Mutex::new(0u8));
    let other = shared.clone();
    let job = std::thread::spawn(move || {
        let mut guard = other.lock();
        *guard = (*guard).saturating_add(4);
    });
    {
        let mut guard = shared.lock();
        *guard = (*guard).saturating_add(7);
    }
    job.join();
    let answer = *shared.lock();
    println!("{}", answer);
}
```

**Expected output**

```text
11
```

**Step by step**

1. Clone the shared pointer. Both owners now reach the same mutex and the same byte.
2. Each thread holds the guard from the read through the write. The possible sequences are 0 → 4 → 11 and 0 → 7 → 11.
3. End the caller’s lock scope, join the child and read the protected answer. Either order gives 11.

`Arc` counts owners across threads. Its clone points to the same allocation. `Mutex` controls access to the inner byte. In plain Rattle `lock()` yields a guard directly. Dereferencing the guard accesses the protected data. The guard’s scope covers the full read, computation and write. The inner braces release the parent’s guard before joining.

**Trace a deadlock.** If the parent kept a guard while joining and the child needed that lock, the parent would wait for the child and the child for the parent. Keep unrelated work outside the lock. If several locks are necessary, establish a consistent acquisition order. A standard mutex alone gives no progress guarantee. Rattle also supports leveled locks, with additional proof obligations for their order and release. See the [verified counter](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/tests/programs/counter/src/main.rt).

**Reference card · Arc and Mutex**

| Question | Answer |
|---|---|
| What is it for? | Let several threads own and change the same value, one at a time |
| How do you write it? | `Arc::new(Mutex::new(0u8))`, `shared.clone()` for each thread, `let mut guard = shared.lock();`, `*guard` |
| What must you prove? | Nothing for a plain mutex, which may deadlock. A leveled mutex asks you to prove the order in which locks are taken |
| What does a contract see? | Nothing of what is inside. A clause can’t say which value a mutex holds |
| What differs from Rust? | `lock()` gives the guard directly, with no `Result`, because a panic ends the whole process |
| What goes wrong first? | Two short critical sections, one for the read and one for the write, where you need a single one |

**Predict** · Replace 7 with 253. Does the order of the updates affect the final count?

<details><summary>Show the reasoning</summary>

Adding 4 first gives 4, then 255. Adding 253 first gives 253, then 255. The guard protects each entire update and the second addition saturates in both orders.

</details>

## Repair a lost update
id: shared_count
difficulty: easy
minutes: 8
summary: Accumulate two contributions without overwriting one.
concepts: Arc, Mutex, join, critical section

Two threads add `a` and `b` to one shared byte. Repair the starter so every schedule yields their saturated sum. Keep one Arc, clone its handle for the worker and hold each guard across its whole update. For `(9, 7)` return 16. Release the caller’s guard before joining.

### Hints
- Both assignments in the starter overwrite previous work. Each must use the current value under the lock.
- Give the caller’s guard a small block and read the final total after join.

### Starter
```rattle
pub fn solve(a: u8, b: u8) -> u8 {
    let total = std::sync::Arc::new(std::sync::Mutex::new(0u8));
    let worker = total.clone();
    let task = std::thread::spawn(move || {
        let mut guard = worker.lock();
        *guard = a;
    });
    {
        let mut guard = total.lock();
        *guard = b;
    }
    task.join();
    let answer = *total.lock();
    answer
}
```

### Solution
```rattle
pub fn solve(a: u8, b: u8) -> u8 {
    let total = std::sync::Arc::new(std::sync::Mutex::new(0u8));
    let worker = total.clone();
    let task = std::thread::spawn(move || {
        let mut guard = worker.lock();
        *guard = (*guard).saturating_add(a);
    });
    {
        let mut guard = total.lock();
        *guard = (*guard).saturating_add(b);
    }
    task.join();
    let answer = *total.lock();
    answer
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(a, b):
    return min(255,a+b)

def cases():
    return [dict(zip(['a', 'b'], values)) for values in [
        (9, 7),
        (7, 9),
        (0, 0),
        (0, 12),
        (255, 1),
        (128, 128),
        (1, 254),
    ]]

def build():
    return Problem(slug="shared_count", title="Repair a lost update", difficulty="easy",
                   summary="Accumulate two contributions without overwriting one.", params=['a', 'b'],
                   reference=reference, functional_cases=cases)
```

### Editorial
Each update observes the previous protected value. Both possible serial orders give the same saturated sum for nonnegative counts. A few runs alone cannot rule out a race. The lock scope and the join explain why both contributions are present.

```rattle
pub fn solve(a: u8, b: u8) -> u8 {
    let total = std::sync::Arc::new(std::sync::Mutex::new(0u8));
    let worker = total.clone();
    let task = std::thread::spawn(move || {
        let mut guard = worker.lock();
        *guard = (*guard).saturating_add(a);
    });
    {
        let mut guard = total.lock();
        *guard = (*guard).saturating_add(b);
    }
    task.join();
    let answer = *total.lock();
    answer
}
```

## Rule out a deadlock
id: lock_levels
minutes: 14
summary: Give each lock a level and let the checker prove that a function can’t get stuck in a deadlock.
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

1. `Mutex<u8, Leveled>` is a lock that has a level. The program never sees the number. It exists only in the proof, and `Invariants.antt` gives 1 to the yard and 0 to the dock. A field such as `with_level-yard-ghosts` belongs to the call of `with_level` that makes the yard.
2. `requires` states the order: the yard has level 1 and the dock level 0. In a contract, `yard.now` stands for the level of a lock and never for the value inside. It is `some 1`, or `none` for a lock without a level. `total_if` says when `move_one` is sure to end: when its caller may still take the yard. `MayLock` says that. `this-call.lock_limit` bounds the levels that are still allowed. It falls with each lock that is held.
3. `yard.lock()` is allowed first. While the yard is held, only locks below level 1 may follow, and the dock has level 0.
4. Each guard gives its lock back, with `unlock` or at the end of its scope. Whoever holds a lock with a level has to release it, even in a function that isn’t total. Until then it may call only total functions, so it can’t print while it holds the guard.

**Swap the first two lines.** With the dock first, the checker refuses the lock of the yard: “to rule out deadlock, a thread takes locks in order of falling level”. A second `yard.lock()` while the first guard is open fails in the same way. A thread that waits for itself is the shortest deadlock.

**What is proved here?** That `move_one` ends, if the system lets every thread run now and then. Rattle proves a whole program free of deadlock only if its `main` is `#[total]`, and such a `main` can’t read or write. This one prints, so the proof covers its parts and not the whole. A plain `Mutex` needs no levels, and its `lock` promises nothing about an end.

**Predict** · One function takes the dock while it holds the yard. Another takes the yard while it holds the dock. Can you choose levels so that both are total?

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

## Atomic state or a stream of messages
id: atomics_channels
minutes: 12
summary: Choose synchronization based on what the receiver must observe.
concepts: atomics, Ordering, channels, mpsc, shutdown

When the entire shared state is one peak byte, a single atomic read–modify–write can replace a lock. `AtomicU8::new(3)` starts it at 3. `fetch_max(candidate, order)` records the larger value atomically and returns the **previous** value. `load(order)` reads the current one. The last argument says how the other memory of the program may be ordered around the operation. With `std::sync::atomic::Ordering::SeqCst` all threads see all such operations in one common order. `Relaxed` promises less and is easy to misuse. Use `SeqCst` until a measurement gives you a reason not to. Even with that ordering a separate load, comparison and store would still be three operations. An atomic byte alone cannot preserve an invariant across several fields.

**When every item matters**, send messages. A producer owns a sender and a consumer owns a receiver. Rattle exposes `std::sync::mpsc` in its Rust dialect. The channel lab starts with `#![dialect(Rust)]`. It still runs through the Rattle compiler. The dialect changes some APIs. Its thread handle returns a Result from `join`, and the sender and receiver also report failure with Result.

```rattle
#![dialect(Rust)]
#[unconfined]
fn main() {
    let peak = std::sync::atomic::AtomicU8::new(3);
    let (tx, rx) = std::sync::mpsc::channel();
    let worker = std::thread::spawn(move || {
        tx.send(7u8).unwrap();
    });
    let mut last = 0u8;
    while let Ok(value) = rx.recv() {
        peak.fetch_max(value, std::sync::atomic::Ordering::SeqCst);
        last = value;
    }
    worker.join().unwrap();
    let highest = peak.load(std::sync::atomic::Ordering::SeqCst);
    println!("{} {}", last, highest);
}
```

**Expected output**

```text
7 7
```

**Step by step**

1. Initialize the atomic peak to 3 and transfer the only sender to the worker. This example uses Rattle’s Rust dialect.
2. Receive 7, raise the peak atomically and remember the last message. The sender disappears when the worker finishes.
3. After the queue drains, join the worker and load the peak. The last value and highest value both happen to be 7.

The worker owns the only sender. After it exits and the queue drains, `recv` reports disconnection and the loop ends. If the parent retained a sender clone, the receiver could wait forever. The example unwraps send because the parent keeps the receiver alive. A reusable service should explicitly handle consumer shutdown. An unbounded queue may consume growing memory when producers outpace a consumer. In production, decide on a queue limit and a policy for overload.

**Reference card · Atomics and channels**

| Question | Answer |
|---|---|
| What is it for? | An atomic is one shared number without a lock. A channel moves values from one thread to another |
| How do you write it? | `AtomicU8::new(0)`, `a.fetch_max(v, Ordering::SeqCst)`, `let (tx, rx) = channel();`, `tx.send(v)`, `rx.recv()` |
| What must you prove? | Nothing for memory safety |
| What does a contract see? | Nothing of an atomic’s value. A stronger claim about shared state needs a proof by hand |
| What differs from Rust? | A `Relaxed` load acts as an acquire, and a `Relaxed` store as a release |
| What goes wrong first? | A `load` followed by a `store`, with another thread’s update lost in between |

**Predict** · Send 2 after 7 in the same worker. How do the last message and peak compare?

<details><summary>Show the reasoning</summary>

The last message changes to 2, but the atomic maximum stays at 7, so the program prints `2 7`.

</details>

## Record a peak atomically
id: atomic_peak
difficulty: hard
minutes: 14
summary: Update one statistic from two concurrent writers.
concepts: AtomicU8, fetch_max, SeqCst

Create a shared atomic byte initially zero. Use two closures in `std::thread::join`, one for each candidate. Publish each candidate with `fetch_max` and return the final load. For `(11, 3)` and `(3, 11)` return 11. Do not depend on which closure finishes first.

### Hints
- Both closures can borrow the same atomic through a shared reference.
- Ignore the old value returned by fetch_max. Read the peak after both writers finish.

### Starter
```rattle
pub fn solve(a: u8, b: u8) -> u8 {
    let peak = std::sync::atomic::AtomicU8::new(0);
    let order = std::sync::atomic::Ordering::SeqCst;
    peak.load(order)
}
```

### Solution
```rattle
pub fn solve(a: u8, b: u8) -> u8 {
    let peak = std::sync::atomic::AtomicU8::new(0);
    let order = std::sync::atomic::Ordering::SeqCst;
    std::thread::join(
        || { peak.fetch_max(a, order); },
        || { peak.fetch_max(b, order); },
    );
    peak.load(order)
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(a, b):
    return max(a,b)

def cases():
    return [dict(zip(['a', 'b'], values)) for values in [
        (11, 3),
        (3, 11),
        (0, 0),
        (255, 1),
        (1, 255),
        (7, 7),
        (6, 0),
    ]]

def build():
    return Problem(slug="atomic_peak", title="Record a peak atomically", difficulty="hard",
                   summary="Update one statistic from two concurrent writers.", params=['a', 'b'],
                   reference=reference, functional_cases=cases)
```

### Editorial
Each fetch_max is indivisible, so the stored value can only increase. The join precedes the final observation. Which worker observed zero first is irrelevant.

```rattle
pub fn solve(a: u8, b: u8) -> u8 {
    let peak = std::sync::atomic::AtomicU8::new(0);
    let order = std::sync::atomic::Ordering::SeqCst;
    std::thread::join(
        || { peak.fetch_max(a, order); },
        || { peak.fetch_max(b, order); },
    );
    peak.load(order)
}
```

## Close the last sender
id: sender_lifetime
minutes: 6
summary: Let the receiver drain queued messages after the last sender closes.
concepts: mpsc, channel, Rust dialect

A receive loop ends when the channel is empty and every sender is gone. Each clone counts as a sender. If you forget to drop one, the loop waits forever.

```rattle
#![dialect(Rust)]
#[unconfined]
fn main() {
    let (tx, rx) = std::sync::mpsc::channel();
    let other = tx.clone();
    tx.send(4u8).unwrap();
    drop(tx);
    other.send(9u8).unwrap();
    drop(other);
    while let Ok(v) = rx.recv() {
        println!("{}", v);
    }
}
```

**Expected output**

```text
4
9
```

**Step by step**

1. Cloning the sender gives the same channel two sending handles.
2. Dropping the first handle still lets the second send 9.
3. After both handles are gone, the receiver reads 4 and 9 and then observes disconnection.

**Predict** · What happens if `other` stays alive until after the loop?

<details><summary>Show the reasoning</summary>

The receiver can print both values but then waits for another message. The same thread cannot reach the later drop while waiting.

</details>

**Chapter check** · Two workers each read a counter under a lock, release the lock, then reacquire it to write the value they read plus one. Starting at zero, which final values are possible after both workers finish?

- Only 1
- Only 2
- Either 1 or 2

<details><summary>Check your answer</summary>

Both workers can read 0 before either writes, so both can store 1. If the second reads after the first writes, it stores 2. Keep one guard across the read and the write.

</details>

## Collect qualifying messages until disconnect
id: channel_job
difficulty: hard
minutes: 18
summary: Move the sender into a worker and drain the channel.
concepts: mpsc, Rust dialect, recv, while let

Use the supplied Rattle Rust dialect header. Move an owned copy of the input into a producer. Send only bytes greater than or equal to `floor`. In the caller receive until disconnection, then join the producer and return the saturated sum. For `[8, 2, 6]` and floor 6 return 14. The no-match case must terminate.

Keep `#![dialect(Rust)]` at the top of the file. This exercise uses Rattle’s Rust dialect.

### Hints
- Move the only sender and the copied vector into the closure. Keep the receiver in the caller.
- Use `while let Ok(v) = rx.recv()`. The loop ends when all senders are gone and the buffered values are consumed.

### Starter
```rattle
#![dialect(Rust)]
pub fn solve(data: &[u8], floor: u8) -> u8 {
    let (tx, rx) = std::sync::mpsc::channel();
    let values = data.to_vec();
    let task = std::thread::spawn(move || {
        for v in values { tx.send(v).unwrap(); }
    });
    let mut total = 0u8;
    while let Ok(v) = rx.recv() { total = v; }
    task.join().unwrap();
    total
}
```

### Solution
```rattle
#![dialect(Rust)]
pub fn solve(data: &[u8], floor: u8) -> u8 {
    let (tx, rx) = std::sync::mpsc::channel();
    let values = data.to_vec();
    let task = std::thread::spawn(move || {
        for v in values {
            if v >= floor { tx.send(v).unwrap(); }
        }
    });
    let mut total = 0u8;
    while let Ok(v) = rx.recv() {
        total = total.saturating_add(v);
    }
    task.join().unwrap();
    total
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(data, floor):
    return min(255, sum(v for v in data if v >= floor))

def cases():
    return [dict(zip(['data', 'floor'], values)) for values in [
        ([8, 2, 6], 6),
        ([], 0),
        ([4, 3, 2], 8),
        ([0, 2, 0], 0),
        ([255, 5], 1),
        ([1, 1, 1], 1),
        ([8, 2, 6], 8),
    ]]

def build():
    return Problem(slug="channel_job", title="Collect qualifying messages until disconnect", difficulty="hard",
                   summary="Move the sender into a worker and drain the channel.", params=['data', 'floor'],
                   reference=reference, functional_cases=cases)
```

### Editorial
The worker owns all producer state. Its exit closes the sending end, even when nothing qualified. The receiver processes each queued item before it sees disconnection. A saturating sum is independent of delivery order here.

```rattle
#![dialect(Rust)]
pub fn solve(data: &[u8], floor: u8) -> u8 {
    let (tx, rx) = std::sync::mpsc::channel();
    let values = data.to_vec();
    let task = std::thread::spawn(move || {
        for v in values {
            if v >= floor { tx.send(v).unwrap(); }
        }
    });
    let mut total = 0u8;
    while let Ok(v) = rx.recv() {
        total = total.saturating_add(v);
    }
    task.join().unwrap();
    total
}
```

# 23 · Project · A multithreaded scanner report
Deduplicate two feeds, build a two-worker pipeline, and prove the report without a channel.

## Design the merge before launching workers
id: merge_design
minutes: 9
summary: Find a summary that preserves information across partitions.
concepts: parallel reduction, set union, partitioning, testing

Two scanners read overlapping groups of IDs. A zero means an empty slot. The customer wants the count of distinct nonzero IDs across the entire batch. A tempting plan is to count unique IDs on each side and add. Try it on `[2, 2, 7, 7, 3, 0]`.

| Stage | Left | Right |
|---|---|---|
| Split at the midpoint | 2, 2, 7 | 7, 3, 0 |
| Remove zero and deduplicate | {2, 7} | {3, 7} |
| Count locally | 2 | 2 |

Adding gives 4, but 7 appears on both sides. Return the sets themselves from the workers. Set union keeps exactly the IDs seen on either side, so the merged set has size 3. It also handles an empty partition. An owned `BTreeSet<u8>` keeps keys in order. `left.extend(right)` consumes the second set and inserts its members into the first.

```rattle
fn collect_ids(data: &[u8]) -> std::collections::BTreeSet<u8> {
    let mut ids = std::collections::BTreeSet::new();
    for &id in data {
        if id != 0 { ids.insert(id); }
    }
    ids
}

#[unconfined]
fn main() {
    let (mut left, right) = std::thread::join(
        || collect_ids(&[2, 2, 7]),
        || collect_ids(&[7, 3, 0]),
    );
    left.extend(right);
    let ids: Vec<u8> = left.into_iter().collect();
    println!("{:?}", ids);
}
```

**Expected output**

```text
[2, 3, 7]
```

**Step by step**

1. Send two fixed groups through `collect_ids` concurrently. Each helper skips zero and inserts the other readings into an ordered set.
2. The two sets share 7. Extending the left set with the right keeps exactly one copy of it.
3. Consume the merged set into a vector. Its sorted order gives a predictable printout with three IDs.

**Plan the checks before coding.** Compare the answer for a batch with its reversal and with two copies concatenated. Adding a zero anywhere must leave the count unchanged. Adding one ID absent from both halves must increase it by one. Moving the partition must not change the result. These properties exercise cases that a single happy-path example misses.

The next task combines the borrowing, iterator, collection and thread APIs from earlier chapters. Its tests observe the returned value. Review your own implementation for two independent workers and a merge after the join, since an equivalent sequential answer has the same output.

**Predict** · Move the repeated 7 to the other partition and add another zero. What changes in the report?

<details><summary>Show the reasoning</summary>

The nonzero keys still form `[2, 3, 7]`. Each set ignores duplicate keys, the union removes repeats across partitions and the filter skips zero.

</details>

## Project · Merge two scanner feeds
id: parallel_distinct
difficulty: medium
minutes: 12
summary: Build a parallel distinct counter that handles overlapping partitions.
concepts: BTreeSet, thread::join, filter, collect, union

Split a borrowed byte slice at its midpoint. Run two workers with `std::thread::join`. Each should return an owned set of nonzero IDs. Merge the sets and return the distinct count. For `[2, 2, 7, 7, 3, 0]` return 3. Empty or all-zero input gives 0. The maximum answer is 255. Use a local helper for the repeated scan.

### Hints
- A worker can use `iter().copied().filter(...).collect()` with an explicit return type of `std::collections::BTreeSet<u8>`.
- Bind the first result as mutable. Extend it with the second set before converting the length to a byte. An explicit upper bound helps with narrowing.

### Starter
```rattle
pub fn solve(data: &[u8]) -> u8 {
    fn collect(values: &[u8]) -> std::collections::BTreeSet<u8> {
        values.iter().copied().collect()
    }
    let (left, right) = data.split_at(data.len() / 2);
    let (ids, more) = std::thread::join(|| collect(left), || collect(right));
    ids.len().min(255) as u8
}
```

### Solution
```rattle
pub fn solve(data: &[u8]) -> u8 {
    fn collect(values: &[u8]) -> std::collections::BTreeSet<u8> {
        values.iter().copied().filter(|&v| v != 0).collect()
    }
    let (left, right) = data.split_at(data.len() / 2);
    let (mut ids, more) = std::thread::join(|| collect(left), || collect(right));
    ids.extend(more);
    ids.len().min(255) as u8
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(data):
    return len(set(data) - {0})

def cases():
    return [dict(zip(['data'], values)) for values in [
        ([2, 2, 7, 7, 3, 0],),
        ([],),
        ([0, 0, 0],),
        ([255],),
        ([9, 3, 9, 3],),
        ([0, 1, 1, 2, 3],),
        ([1, 2, 3, 4],),
        ([4, 4, 4, 4, 4],),
        ([0, 3, 7, 7, 2, 2],),
    ]]

def build():
    return Problem(slug="parallel_distinct", title="Merge two scanner feeds", difficulty="medium",
                   summary="Build a parallel distinct counter that handles overlapping partitions.", params=['data'],
                   reference=reference, functional_cases=cases)
```

### Editorial
Each worker owns a separate tree, so there is no shared mutation during scanning. The merge removes cross-partition duplicates. With n readings and d distinct IDs, tree insertion costs O(log(d + 1)) per item and the two sets together use O(d) storage. For a fixed small domain a bit set is another possible representation. The explicit cap supplies a local bound for the cast.

```rattle
pub fn solve(data: &[u8]) -> u8 {
    fn collect(values: &[u8]) -> std::collections::BTreeSet<u8> {
        values.iter().copied().filter(|&v| v != 0).collect()
    }
    let (left, right) = data.split_at(data.len() / 2);
    let (mut ids, more) = std::thread::join(|| collect(left), || collect(right));
    ids.extend(more);
    ids.len().min(255) as u8
}
```

## Coordinate workers with a bounded channel
id: worker_pool
minutes: 13
summary: Drain results safely and restore input order.
concepts: threads, sync_channel, backpressure, shutdown

An operator needs separate counts for two scanner zones. Each worker should report how many samples fell below a threshold and how many reached it. A busy zone must not displace the other zone in the report.

**First, one worker alone.** `channel()` gives a sender and a receiver. A worker thread sends its answer and ends. The parent calls `recv`, which waits for a message, and then joins the worker. With two workers there are three new questions: whose answer is this, when is the last one in, and in which order do they come? The four points answer them.

**1. Partition the input.** Split `[2,9,8,1,7]` at `len / 2`. With limit 7, left reports `[1,1]` and right reports `[1,2]`. Use `enumerate()` to tag the results with IDs 0 and 1. Give each spawned closure an owned vector and a cloned sender.

**2. Bound the queue.** `std::sync::mpsc::sync_channel(1)` holds one queued result. A second sender may block until the receiver takes the first item. That pressure limits how far producers can get ahead of the consumer.

**3. Trace shutdown.** Drop the parent’s sender after launching the workers. Drain the receiver until all senders have gone away, then join both handles to surface any worker panic.

**4. Restore order.** If the right worker finishes first, the rows arrive as `[(1,1,2),(0,1,1)]`. Sort by the first field before flattening the counts. The report is always `[1,1,1,2]`.

```rattle
#![dialect(Rust)]
#[unconfined]
fn main() {
    let (tx, rx) = std::sync::mpsc::sync_channel(1);
    let mut workers = Vec::new();
    for (id, zone) in [vec![2u8, 9], vec![8u8, 1, 7]].into_iter().enumerate() {
        let sender = tx.clone();
        workers.push(std::thread::spawn(move || {
            sender.send((id, zone.len())).unwrap();
        }));
    }
    drop(tx);
    let mut rows = Vec::new();
    while let Ok(row) = rx.recv() { rows.push(row); }
    for worker in workers { worker.join().unwrap(); }
    rows.sort_unstable();
    println!("{:?}", rows);
}
```

**Expected output**

```text
[(0, 2), (1, 3)]
```

**Step by step**

1. Assign a numeric ID to each zone. This first version reports the length of each zone so you can focus on how messages move.
2. Clone a sender for each worker. Drop the parent’s sender and start receiving while the workers can still send.
3. Join after draining the channel, then sort the pairs. The lengths 2 and 3 appear in zone order even when the second message arrives first.

**Deadlock drill.** Draw the queue after the first message. If the parent joins both workers before receiving, the second send can wait forever. If the parent keeps its sender, the receiver can wait forever for disconnection. This lab uses Rattle’s Rust dialect for automatic cleanup of the captured senders.

**Predict** · Add a third reading to the left vector. If the right worker sends first, what rows will the program print?

<details><summary>Show the reasoning</summary>

The sorted rows are `[(0, 3), (1, 3)]`. Each row keeps its original zone ID, so sorting restores the left zone to first place.

</details>

## Summarize one scanner zone
id: shard_counts
difficulty: hard
minutes: 25
summary: Write the contract for a worker’s two counters, limits included.
concepts: specification, counting, saturation, loop invariant

Before a function runs in several workers, it deserves a precise contract. This one counts the readings strictly below `limit`, and those at or above it. It returns `[low, high]`, and each count stops at 255. For `[2, 9, 8, 1, 7]` with limit 7 the answer is `[2, 3]`.

The body is right, and its contract says `ensures { ⊤ }`.

1. Complete `below` and `reached` in `specs/Lib.antt`. They count without a limit of 255.
2. Write the contract. The result is a list of two numbers: `min 255 (...) ∷ min 255 (...) ∷ []`.
3. Write the invariant. It has one fact for each counter.

For each test case, a caller has to prove the answer from your contract alone. Two cases have 256 readings on one side, one for each counter.

### Hints
- `cond (leb limit x) a b` is `a` if `x` has reached the limit, and `b` otherwise.
- In both definitions one case counts `x` and the other passes it by. Together they count every reading once.
- `now.low + below now.limit now.v-iterator` would be the full count if nothing stopped at 255. After the stop it is too small.
- So compare after the cut: `min 255 (now.low + ...) ≡ min 255 (below ...)`. This stays true at the limit, because both sides are then 255.

### Starter
```rattle
#[total]
pub fn solve(data: &[u8], limit: u8) -> Vec<u8>
    ensures { ⊤ }
{
    let mut low = 0u8;
    let mut high = 0u8;
    for &v in data {
        if v < limit {
            low = low.saturating_add(1);
        } else {
            high = high.saturating_add(1);
        }
    }
    let mut out = Vec::new();
    out.push(low);
    out.push(high);
    out
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌<◌
from native.Bool use leb
from std.Bool use cond
from std.List use List, [], ◌∷◌

abbrev pub below : ℕ → List ℕ → ℕ
below limit [] = 0
below limit (x ∷ rest) = 0

abbrev pub reached : ℕ → List ℕ → ℕ
reached limit [] = 0
reached limit (x ∷ rest) = 0

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌, ◌+◌, min
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use below, reached

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-v = λ now. now.limit ≡ now.limit;
}
```

### Solution
```rattle
#[total]
pub fn solve(data: &[u8], limit: u8) -> Vec<u8>
    ensures { result ≡ min 255 (specs.below limit data.now) ∷ min 255 (specs.reached limit data.now) ∷ [] }
{
    let mut low = 0u8;
    let mut high = 0u8;
    for &v in data {
        if v < limit {
            low = low.saturating_add(1);
        } else {
            high = high.saturating_add(1);
        }
    }
    let mut out = Vec::new();
    out.push(low);
    out.push(high);
    out
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌<◌
from native.Bool use leb
from std.Bool use cond
from std.List use List, [], ◌∷◌

abbrev pub below : ℕ → List ℕ → ℕ
below limit [] = 0
below limit (x ∷ rest) = cond (leb limit x) (below limit rest) (1 + below limit rest)

abbrev pub reached : ℕ → List ℕ → ℕ
reached limit [] = 0
reached limit (x ∷ rest) = cond (leb limit x) (1 + reached limit rest) (reached limit rest)

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌, ◌+◌, min
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use below, reached

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-v = λ now. (min 255 (now.low + below now.limit now.v-iterator) ≡ min 255 (below now.limit now.data.now))
      × (min 255 (now.high + reached now.limit now.v-iterator) ≡ min 255 (reached now.limit now.data.now));
}
```

### Files
```python file=problem.py
def count(data, limit):
    low = sum(v < limit for v in data)
    return [min(low, 255), min(len(data) - low, 255)]

from gymkit.spec import Problem

def reference(data, limit):
    return count(data, limit)

def cases():
    return [dict(zip(['data', 'limit'], values)) for values in [
        ([2, 9, 8, 1, 7], 7),
        ([], 0),
        ([7], 7),
        ([1, 2, 3, 4], 3),
        ([8, 9, 0, 0], 7),
        ([255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255], 255),
        ([0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0], 1),
        ([1, 9, 0, 8, 2, 7], 8),
    ]]

def build():
    return Problem(slug="shard_counts", title="Summarize one scanner zone", difficulty="hard",
                   summary="Write the contract for a worker’s two counters, limits included.", params=['data', 'limit'],
                   reference=reference, functional_cases=cases)
```

### Editorial
The definitions count without a limit, and the contract cuts once, at the end. That is easier to read than a definition that stops at 255 in every step, and it shows where information is lost: from 255 a caller can’t tell whether there were 255 readings or 256.

The invariant has to survive that loss. After the 256th reading, `low` is one short of the true count. Below `min 255` both sides are still equal.

In the next exercise the same two counters run in threads and send their results through a channel. If you copy this loop unchanged, you know that each worker counts correctly. The channel and the order of the report are only tested.

```rattle
#[total]
pub fn solve(data: &[u8], limit: u8) -> Vec<u8>
    ensures { result ≡ min 255 (specs.below limit data.now) ∷ min 255 (specs.reached limit data.now) ∷ [] }
{
    let mut low = 0u8;
    let mut high = 0u8;
    for &v in data {
        if v < limit {
            low = low.saturating_add(1);
        } else {
            high = high.saturating_add(1);
        }
    }
    let mut out = Vec::new();
    out.push(low);
    out.push(high);
    out
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌<◌
from native.Bool use leb
from std.Bool use cond
from std.List use List, [], ◌∷◌

abbrev pub below : ℕ → List ℕ → ℕ
below limit [] = 0
below limit (x ∷ rest) = cond (leb limit x) (below limit rest) (1 + below limit rest)

abbrev pub reached : ℕ → List ℕ → ℕ
reached limit [] = 0
reached limit (x ∷ rest) = cond (leb limit x) (1 + reached limit rest) (reached limit rest)

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌, ◌+◌, min
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use below, reached

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-v = λ now. (min 255 (now.low + below now.limit now.v-iterator) ≡ min 255 (below now.limit now.data.now))
      × (min 255 (now.high + reached now.limit now.v-iterator) ≡ min 255 (reached now.limit now.data.now));
}
```

## Restore order using worker IDs
id: ordered_reports
minutes: 6
summary: Attach a zone ID before launching work and use it to restore input order.
concepts: threads, tuples, sort, deterministic output

Workers finish in any order, but the report should list zone 0 first. Send the zone ID along with each result, then sort by it. Remove the ID only after sorting.

```rattle
#[unconfined]
fn main() {
    let mut rows = vec![(1u8, 2u8, 7u8), (0u8, 5u8, 3u8)];
    rows.sort_unstable();
    let mut report = Vec::new();
    for (_, low, high) in rows {
        report.push(low);
        report.push(high);
    }
    println!("{:?}", report);
}
```

**Expected output**

```text
[5, 3, 2, 7]
```

**Step by step**

1. Zone 1 reports first. Its counts are 2 and 7.
2. Tuple ordering compares IDs first, so zone 0 moves ahead of zone 1.
3. Each row contributes its low count followed by its high count. The ID has served its purpose.

**Predict** · Would reversing the arrival order change the report?

<details><summary>Show the reasoning</summary>

No. The two IDs are distinct, so sorting produces the same order in either case.

</details>

## Build a two-worker reporting pipeline
id: worker_report
difficulty: hard
minutes: 30
summary: Collect two worker messages in stable zone order.
concepts: thread::spawn, move, bounded channels, join, sort

1. Split at `data.len() / 2`. Spawn a worker for each half, even if empty. Each worker sends `(id,low,high)` using a clone of the bounded sender. Count `v < limit` as low and everything else as high.
2. Drop the original sender, drain before joining, then join both workers.
3. Return `[left_low,left_high,right_low,right_high]` in zone order. With `[7]` and limit 7 the result is `[0,0,0,1]`.

The grader checks the report. Review the two spawn calls made by the loop and the shutdown order yourself. Try repeated runs with a busy left half and an idle right half.

Keep `#![dialect(Rust)]` at the top of the file. This exercise uses Rattle’s Rust dialect.

### Hints
- Copy each borrowed chunk with to_vec() and use a move closure.
- Send one tuple per worker. After draining the receiver, sort the tuples by ID before removing the IDs.

### Starter
```rattle
#![dialect(Rust)]
pub fn solve(data: &[u8], limit: u8) -> Vec<u8> {
    let (tx, rx) = std::sync::mpsc::sync_channel::<(usize, u8, u8)>(1);
    let (left, right) = data.split_at(data.len() / 2);
    let mut workers = Vec::new();
    for (id, chunk) in [left, right].into_iter().enumerate() {
        let sender = tx.clone();
        let owned = chunk.to_vec();
        workers.push(std::thread::spawn(move || {
            // Classify the owned samples and send one tagged message.
        }));
    }
    // Close, receive, join and restore zone order.
    Vec::new()
}
```

### Solution
```rattle
#![dialect(Rust)]
pub fn solve(data: &[u8], limit: u8) -> Vec<u8> {
    let (tx, rx) = std::sync::mpsc::sync_channel(1);
    let (left, right) = data.split_at(data.len() / 2);
    let mut workers = Vec::new();
    for (id, chunk) in [left, right].into_iter().enumerate() {
        let sender = tx.clone();
        let owned = chunk.to_vec();
        workers.push(std::thread::spawn(move || {
            let mut low = 0u8;
            let mut high = 0u8;
            for v in owned {
                if v < limit { low = low.saturating_add(1); }
                else { high = high.saturating_add(1); }
            }
            sender.send((id, low, high)).unwrap();
        }));
    }
    drop(tx);
    let mut rows = Vec::new();
    while let Ok(row) = rx.recv() { rows.push(row); }
    for worker in workers { worker.join().unwrap(); }
    rows.sort_unstable();
    let mut report = Vec::new();
    for (_, low, high) in rows {
        report.push(low);
        report.push(high);
    }
    report
}
```

### Files
```python file=problem.py
def count(data, limit):
    low = sum(v < limit for v in data)
    return [min(low, 255), min(len(data) - low, 255)]

from gymkit.spec import Problem

def reference(data, limit):
    mid = len(data) // 2
    return count(data[:mid], limit) + count(data[mid:], limit)

def cases():
    return [dict(zip(['data', 'limit'], values)) for values in [
        ([2, 9, 8, 1, 7], 7),
        ([], 0),
        ([7], 7),
        ([1, 2, 3, 4], 3),
        ([8, 9, 0, 0], 7),
        ([255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255], 255),
        ([0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0], 1),
        ([1, 9, 0, 8, 2, 7], 8),
    ]]

def build():
    return Problem(slug="worker_report", title="Build a two-worker reporting pipeline", difficulty="hard",
                   summary="Collect two worker messages in stable zone order.", params=['data', 'limit'],
                   reference=reference, functional_cases=cases)
```

### Editorial
Workers own disjoint inputs and maintain private counters. The last worker’s sender goes away when its closure exits. The receiver drains both messages even if the sender side has already closed. Tuple order places ID 0 first.

```rattle
#![dialect(Rust)]
pub fn solve(data: &[u8], limit: u8) -> Vec<u8> {
    let (tx, rx) = std::sync::mpsc::sync_channel(1);
    let (left, right) = data.split_at(data.len() / 2);
    let mut workers = Vec::new();
    for (id, chunk) in [left, right].into_iter().enumerate() {
        let sender = tx.clone();
        let owned = chunk.to_vec();
        workers.push(std::thread::spawn(move || {
            let mut low = 0u8;
            let mut high = 0u8;
            for v in owned {
                if v < limit { low = low.saturating_add(1); }
                else { high = high.saturating_add(1); }
            }
            sender.send((id, low, high)).unwrap();
        }));
    }
    drop(tx);
    let mut rows = Vec::new();
    while let Ok(row) = rx.recv() { rows.push(row); }
    for worker in workers { worker.join().unwrap(); }
    rows.sort_unstable();
    let mut report = Vec::new();
    for (_, low, high) in rows {
        report.push(low);
        report.push(high);
    }
    report
}
```

## Give each thread its own contract
id: zone_contracts
minutes: 12
summary: Pass a precondition into two threads and combine what they promise.
concepts: thread::join, requires, contracts, partition

The report with a channel is tested, not proved. Its order depends on tags, a sort and the right shutdown. If the caller can wait, `std::thread::join` gives you the same report with much less that can go wrong, and with a proof.

This version counts the heavy crates, those of 100 kg and more, in each half of a list.

```rattle
#[total]
fn heavy(zone: &[u8]) -> u8
    requires { length zone.now ≤ 255 }
    ensures { result ≡ specs.heavy zone.now }
{
    let mut count = 0u8;
    for &x in zone {
        if x >= 100 {
            count += 1;
        }
    }
    count
}

fn by_zone(data: &[u8]) -> Vec<u8>
    requires { length data.now ≤ 255 }
    total_if { 2 < this-call.lock_limit }
    panics_only_if { ⊥ }
    ensures { result ≡ specs.heavy (take (length data.now / 2) data.now) ∷ specs.heavy (drop (length data.now / 2) data.now) ∷ [] }
{
    let (left, right) = data.split_at(data.len() / 2);
    let (a, b) = std::thread::join(|| heavy(left), || heavy(right));
    let mut out = Vec::new();
    out.push(a);
    out.push(b);
    out
}

#[unconfined]
fn main() {
    println!("{:?}", by_zone(&[120, 7, 100, 250, 99]));
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌+◌
from native.Bool use leb
from std.Bool use cond
from std.List use List, [], ◌∷◌

abbrev pub heavy : List ℕ → ℕ
heavy [] = 0
heavy (x ∷ rest) = cond (leb 100 x) (1 + heavy rest) (heavy rest)

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌, ◌+◌, ◌≤◌
from native.List use length
from Rattle.dock.crate.given use heavy-given
from Rattle.dock.specs use heavy as weigh

abbrev pub heavy {𝓁} : heavy-given {𝓁, _}
heavy = record {
  loop-x = λ now. (now.count + weigh now.x-iterator ≡ weigh now.zone.now)
      × (now.count + length now.x-iterator ≤ 255);
}
```

**Expected output**

```text
[1, 2]
```

**Step by step**

1. `heavy` counts in a `u8`, so it `requires` at most 255 crates. Its invariant has two facts: one for the count, and one that keeps the count from overflowing.
2. `by_zone` has the same condition for the whole list. Each thread calls `heavy` with a half, so the checker asks whether a half also has at most 255 crates. It proves that from the lengths of `take` and `drop`.
3. `join` returns the counts in argument order. No tag and no sort are needed.
4. The contract names both halves with `take` and `drop`. So it says which count belongs to which zone, and a report with the zones swapped would be refused.

**What does a thread know?** Only what its closure captures and what the caller has proved about it. That is the same rule as for a call. If a fact is missing inside the thread, put it into the `requires` of the function that the thread runs.

| | Channel | `join` |
|---|---|---|
| Number of workers | Any | Two for each call |
| Order of results | As they arrive, so tag them | Argument order |
| Results before the end | Yes | No |
| Shutdown | Yours to get right | Built in |
| Proved here | No, tested | Yes |

**Predict** · You remove `requires` from `by_zone` only. Which goal stays open?

<details><summary>Show the reasoning</summary>

The precondition of `heavy` in each thread. A half of a very long list can have more than 255 crates, and nothing rules out such a list any more.

</details>

**Chapter check** · A parent has dropped its sender. Two workers each send one row through a channel of capacity one. The second send blocks. What must happen before that worker can finish?

<details><summary>Check your answer</summary>

The parent must take the first row. Here is one possible sequence.

1. The first send fills the only slot.
2. The second worker attempts to send and waits for space.
3. The parent receives the first row and frees the slot.
4. The second send completes and both workers have now dropped their senders.
5. The parent receives the queued second row and then observes disconnection.

A full queue can block a sender. Receiving frees space. Even after all senders close, a queued message remains available. Only the next receive reports disconnection.

</details>

## Prove the two-zone report
id: zone_report
difficulty: hard
minutes: 35
summary: Count in two threads and prove all four numbers of the report.
concepts: thread::join, partition, lemma, loop invariant

Write the scanner report once more, this time with a proof. Split `data` at half its length. For each zone, count the readings strictly below `limit` and the readings at or above it. Return `[left_low, left_high, right_low, right_high]`. For `[2, 9, 8, 1, 7]` with limit 7 the answer is `[1, 1, 1, 2]`. There are at most 255 readings.

Each thread counts only the low readings. The rest of a zone must be high, so the high count is a subtraction.

1. The starter gets a number wrong. Compare the body with `report` in `specs/Lib.antt` and repair it.
2. Write the invariant of the loop in `below`.
3. A subtraction needs a reason why it can’t fall below 0. Prove in `proofs/Lib.antt` that a list never has more low readings than readings, and name the lemma in the tactic:

`below-length : (limit : ℕ) (xs : List ℕ) → below limit xs ≤ length xs`

### Hints
- Which zone’s length belongs to `b`?
- The invariant is like the one in the lesson: what is counted, and what keeps the count within a byte.
- The lemma has two cases, `[]` and `x ∷ rest`. The second needs the fact for `rest`: `grind (below-length limit rest)`.
- Your lemma works only if the tactic lists it: `(auto, below-length)`.

### Starter
```rattle
pub fn solve(data: &[u8], limit: u8) -> Vec<u8>
    requires { length data.now ≤ 255 }
    total_if { 2 < this-call.lock_limit }
    panics_only_if { ⊥ }
    ensures { result ≡ specs.report limit (take (length data.now / 2) data.now) (drop (length data.now / 2) data.now) }
{
    #[total]
    fn below(zone: &[u8], limit: u8) -> u8
        requires { length zone.now ≤ 255 }
        ensures { result ≡ specs.below limit zone.now }
    {
        let mut low = 0u8;
        for &v in zone {
            if v < limit {
                low += 1;
            }
        }
        low
    }

    let (left, right) = data.split_at(data.len() / 2);
    let (a, b) = std::thread::join(|| below(left, limit), || below(right, limit));
    let mut out = Vec::new();
    out.push(a);
    out.push(left.len() as u8 - a);
    out.push(b);
    out.push(left.len() as u8 - b);
    out
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌-◌
from native.Bool use leb
from native.List use length
from std.Bool use cond
from std.List use List, [], ◌∷◌

abbrev pub below : ℕ → List ℕ → ℕ
below limit [] = 0
below limit (x ∷ rest) = cond (leb limit x) (below limit rest) (1 + below limit rest)

abbrev pub report : ℕ → List ℕ → List ℕ → List ℕ
report limit left right =
  below limit left ∷ (length left - below limit left) ∷ below limit right ∷ (length right - below limit right) ∷ []

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌, ◌+◌, ◌≤◌
from native.List use length
from Rattle.dock.crate.given use solve-block-1-below-given
from Rattle.dock.specs use below

abbrev pub solve-block-1-below {𝓁} : solve-block-1-below-given {𝓁, _}
solve-block-1-below = record {
  loop-v = λ now. now.limit ≡ now.limit;
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌≤◌
from native.List use length
from std.List use List, [], ◌∷◌
from Rattle.dock.specs use below
from Rattle.core.specs.Lemmas.Auto use auto

-- Your lemma goes here

pub ruleset default_tactic = (auto)
```

### Solution
```rattle
pub fn solve(data: &[u8], limit: u8) -> Vec<u8>
    requires { length data.now ≤ 255 }
    total_if { 2 < this-call.lock_limit }
    panics_only_if { ⊥ }
    ensures { result ≡ specs.report limit (take (length data.now / 2) data.now) (drop (length data.now / 2) data.now) }
{
    #[total]
    fn below(zone: &[u8], limit: u8) -> u8
        requires { length zone.now ≤ 255 }
        ensures { result ≡ specs.below limit zone.now }
    {
        let mut low = 0u8;
        for &v in zone {
            if v < limit {
                low += 1;
            }
        }
        low
    }

    let (left, right) = data.split_at(data.len() / 2);
    let (a, b) = std::thread::join(|| below(left, limit), || below(right, limit));
    let mut out = Vec::new();
    out.push(a);
    out.push(left.len() as u8 - a);
    out.push(b);
    out.push(right.len() as u8 - b);
    out
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌-◌
from native.Bool use leb
from native.List use length
from std.Bool use cond
from std.List use List, [], ◌∷◌

abbrev pub below : ℕ → List ℕ → ℕ
below limit [] = 0
below limit (x ∷ rest) = cond (leb limit x) (below limit rest) (1 + below limit rest)

abbrev pub report : ℕ → List ℕ → List ℕ → List ℕ
report limit left right =
  below limit left ∷ (length left - below limit left) ∷ below limit right ∷ (length right - below limit right) ∷ []

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌, ◌+◌, ◌≤◌
from native.List use length
from Rattle.dock.crate.given use solve-block-1-below-given
from Rattle.dock.specs use below

abbrev pub solve-block-1-below {𝓁} : solve-block-1-below-given {𝓁, _}
solve-block-1-below = record {
  loop-v = λ now. (now.low + below now.limit now.v-iterator ≡ below now.limit now.zone.now)
      × (now.low + length now.v-iterator ≤ 255);
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌≤◌
from native.List use length
from std.List use List, [], ◌∷◌
from Rattle.dock.specs use below
from Rattle.core.specs.Lemmas.Auto use auto

pub below-length : (limit : ℕ) (xs : List ℕ) → below limit xs ≤ length xs
below-length limit [] = grind
below-length limit (x ∷ rest) = grind (below-length limit rest)

pub ruleset default_tactic = (auto, below-length)
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(data, limit):
    if len(data) > 255:
        raise ValueError("requires at most 255 readings")
    half = len(data) // 2
    out = []
    for zone in (data[:half], data[half:]):
        low = sum(x < limit for x in zone)
        out += [low, len(zone) - low]
    return out

def cases():
    return [dict(zip(['data', 'limit'], values)) for values in [
        ([2, 9, 8, 1, 7], 7),
        ([], 0),
        ([7], 7),
        ([1, 2, 3, 4], 3),
        ([8, 9, 0, 0], 7),
        ([0, 0, 0, 5, 5], 0),
        ([3] * 255, 200),
    ]]

def build():
    return Problem(slug="zone_report", title="Prove the two-zone report", difficulty="hard",
                   summary="Count in two threads and prove all four numbers of the report.", params=['data', 'limit'],
                   reference=reference, functional_cases=cases)
```

### Editorial
The starter subtracts the right zone’s count from the left zone’s length. With an even number of readings the two lengths are equal, so half of all test lists can’t show the mistake. With one reading below the limit, the left zone is empty and the subtraction falls below 0.

`below-length` is the only fact about counting that the caller’s side needs. The loop has its own proof, and the threads add nothing to either.

The contract of the channel version would have to talk about messages in flight. Here the threads share nothing, and each result is fixed by the half it reads. Whenever you can choose a design like that, the proof becomes an ordinary one.

```rattle
pub fn solve(data: &[u8], limit: u8) -> Vec<u8>
    requires { length data.now ≤ 255 }
    total_if { 2 < this-call.lock_limit }
    panics_only_if { ⊥ }
    ensures { result ≡ specs.report limit (take (length data.now / 2) data.now) (drop (length data.now / 2) data.now) }
{
    #[total]
    fn below(zone: &[u8], limit: u8) -> u8
        requires { length zone.now ≤ 255 }
        ensures { result ≡ specs.below limit zone.now }
    {
        let mut low = 0u8;
        for &v in zone {
            if v < limit {
                low += 1;
            }
        }
        low
    }

    let (left, right) = data.split_at(data.len() / 2);
    let (a, b) = std::thread::join(|| below(left, limit), || below(right, limit));
    let mut out = Vec::new();
    out.push(a);
    out.push(left.len() as u8 - a);
    out.push(b);
    out.push(right.len() as u8 - b);
    out
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌-◌
from native.Bool use leb
from native.List use length
from std.Bool use cond
from std.List use List, [], ◌∷◌

abbrev pub below : ℕ → List ℕ → ℕ
below limit [] = 0
below limit (x ∷ rest) = cond (leb limit x) (below limit rest) (1 + below limit rest)

abbrev pub report : ℕ → List ℕ → List ℕ → List ℕ
report limit left right =
  below limit left ∷ (length left - below limit left) ∷ below limit right ∷ (length right - below limit right) ∷ []

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌, ◌+◌, ◌≤◌
from native.List use length
from Rattle.dock.crate.given use solve-block-1-below-given
from Rattle.dock.specs use below

abbrev pub solve-block-1-below {𝓁} : solve-block-1-below-given {𝓁, _}
solve-block-1-below = record {
  loop-v = λ now. (now.low + below now.limit now.v-iterator ≡ below now.limit now.zone.now)
      × (now.low + length now.v-iterator ≤ 255);
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌≤◌
from native.List use length
from std.List use List, [], ◌∷◌
from Rattle.dock.specs use below
from Rattle.core.specs.Lemmas.Auto use auto

pub below-length : (limit : ℕ) (xs : List ℕ) → below limit xs ≤ length xs
below-length limit [] = grind
below-length limit (x ∷ rest) = grind (below-length limit rest)

pub ruleset default_tactic = (auto, below-length)
```


# 24 · Futures, async control flow and cancellation
Trace a suspended task, and prove what it leaves behind if nobody finishes it.

## Suspension, polling and wakeups
id: async_control
minutes: 12
summary: Distinguish a suspended task from a running thread.
concepts: async, await, Future, Pin, Poll, Waker

An `async` block creates a future. Creating it does not start a thread. The future stores enough state to resume its computation. An executor drives it by calling `poll`. Inside the block, `.await` waits for another future. If the child is already ready, the enclosing computation may continue in the same poll.

```rattle
#[unconfined]
fn main() {
    let job = async move {
        let n = std::future::ready(7u8).await;
        n.saturating_add(2)
    };
    let mut job = std::pin::pin!(job);
    let mut cx = std::task::Context::from_waker(std::task::Waker::noop());
    match std::future::Future::poll(job.as_mut(), &mut cx) {
        std::task::Poll::Ready(value) => println!("{}", value),
        std::task::Poll::Pending => println!("waiting"),
    }
}
```

**Expected output**

```text
9
```

**Step by step**

1. Construct the future. It stores the work until a caller polls it.
2. Pin the future and make a context with a no-op waker. This example can finish on the first attempt.
3. Poll once. The child supplies 7 immediately, so the parent adds 2 and returns `Ready(9)`. The match prints 9.

This computation needs no external event. Its first poll can return `Poll::Ready(9)`. A real socket or timer may instead return `Poll::Pending`. The pending operation arranges a wakeup through the supplied context. The executor can run other tasks until it is notified.

| Piece | Purpose |
|---|---|
| `std::pin::pin!(job)` | Pin the future in place while polling it |
| `Context::from_waker` | Supply the notification mechanism for this poll |
| `Future::poll` | Advance a pinned future by one step |
| `Poll::Ready(v)` | Consume the completed answer and stop polling |
| `Poll::Pending` | Wait for notification before trying again |

The lab uses a no-op waker because its input is immediately ready. That would lose notifications in an executor for real I/O. Do not spin in a tight poll loop. Avoid holding a blocking mutex guard across an await, since a task that could release the wait may need that same lock.

**Cancellation matters.** Dropping an unfinished future can leave earlier changes visible. Decide whether partial work is acceptable before the first suspension. Rattle’s `canceled` clause can constrain the state left on cancellation. For async code, totality concerns the completion of each poll. It does not promise an external event will arrive.

**Reference card · Futures**

| Question | Answer |
|---|---|
| What is it for? | Work that can wait without blocking a thread |
| How do you write it? | `async fn f() -> u8 { .. }`, `f().await` inside another `async fn`, `future.poll(&mut context)` to drive it by hand |
| What must you prove? | With `#[total]`, that each poll ends. With a `canceled` clause, what holds at each `await` and before the first poll |
| What does a contract see? | `ensures` when it is ready, and `canceled` when it is dropped before that |
| What differs from Rust? | Pinning is part of the language, so a poll takes `&pin mut self` |
| What goes wrong first? | Half-finished changes when a future is dropped at an `await` |

**Predict** · Change the ready value to 254. What happens at the byte limit?

<details><summary>Show the reasoning</summary>

The future completes on its first poll. `saturating_add(2)` caps the mathematical sum of 256 at 255, which is the value inside `Ready`.

</details>

## Poll an immediately ready calculation
id: poll_once
difficulty: easy
minutes: 6
summary: Await a ready value and drive its parent future once.
concepts: Future, Pin, Poll, async move

Complete the async block so it awaits `std::future::ready(a)` and adds `b` with saturation. Complete the poll match to return the ready byte, using 0 for Pending. For `(250, 10)` return 255. Keep the supplied single poll.

### Hints
- Within the block, use `.await` on the ready future. The final expression supplies the output.
- Bind the payload in the Ready arm. The no-op waker is specific to this example.

### Starter
```rattle
pub fn solve(a: u8, b: u8) -> u8 {
    let job = async move {
        let x = std::future::ready(a).await;
        x
    };
    let mut pinned = std::pin::pin!(job);
    let mut cx = std::task::Context::from_waker(std::task::Waker::noop());
    match std::future::Future::poll(pinned.as_mut(), &mut cx) {
        std::task::Poll::Ready(v) => 0,
        std::task::Poll::Pending => 0,
    }
}
```

### Solution
```rattle
pub fn solve(a: u8, b: u8) -> u8 {
    let job = async move {
        let x = std::future::ready(a).await;
        x.saturating_add(b)
    };
    let mut pinned = std::pin::pin!(job);
    let mut cx = std::task::Context::from_waker(std::task::Waker::noop());
    match std::future::Future::poll(pinned.as_mut(), &mut cx) {
        std::task::Poll::Ready(v) => v,
        std::task::Poll::Pending => 0,
    }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(a, b):
    return min(255,a+b)

def cases():
    return [dict(zip(['a', 'b'], values)) for values in [
        (250, 10),
        (0, 0),
        (1, 9),
        (13, 2),
        (255, 0),
        (0, 255),
        (254, 1),
    ]]

def build():
    return Problem(slug="poll_once", title="Poll an immediately ready calculation", difficulty="easy",
                   summary="Await a ready value and drive its parent future once.", params=['a', 'b'],
                   reference=reference, functional_cases=cases)
```

### Editorial
The child immediately supplies a. No suspension is necessary, so the enclosing future completes in the same poll. The match still handles both possible variants of the interface. This single-poll driver is intentionally limited to the exercise.

```rattle
pub fn solve(a: u8, b: u8) -> u8 {
    let job = async move {
        let x = std::future::ready(a).await;
        x.saturating_add(b)
    };
    let mut pinned = std::pin::pin!(job);
    let mut cx = std::task::Context::from_waker(std::task::Waker::noop());
    match std::future::Future::poll(pinned.as_mut(), &mut cx) {
        std::task::Poll::Ready(v) => v,
        std::task::Poll::Pending => 0,
    }
}
```

## Trace a future across polls
id: poll_states
minutes: 10
summary: Preserve progress across calls and stop at completion.
concepts: poll_fn, Context, Pending, Ready

A sensor may need two turns before its value is available. Use `std::future::poll_fn` to turn a closure into a future. The closure captures a counter that lives across calls.

```rattle
#[unconfined]
fn main() {
    let mut remaining = 2u8;
    let job = std::future::poll_fn(|cx| {
        if remaining == 0 {
            return std::task::Poll::Ready(7u8);
        }
        remaining = remaining.saturating_sub(1);
        cx.waker().wake_by_ref();
        std::task::Poll::Pending
    });
    let mut job = std::pin::pin!(job);
    let mut cx = std::task::Context::from_waker(std::task::Waker::noop());
    let mut polls = 0u8;
    for _ in 0..10 {
        polls = polls.saturating_add(1);
        if let std::task::Poll::Ready(value) = std::future::Future::poll(job.as_mut(), &mut cx) {
            println!("{} after {} polls", value, polls);
            break;
        }
    }
}
```

**Expected output**

```text
7 after 3 polls
```

**Step by step**

1. Keep a single counter outside the closure and pin the future once. The first poll reduces 2 to 1, asks for another turn and suspends.
2. The next poll goes on with 1, reduces it to 0 and suspends again.
3. The third poll finds 0 and returns 7. The loop prints the value with the number of polls and stops. The loop supplies the turns itself, so the waker may ignore the requests.

| Poll | Counter on entry | Action |
|---|---|---|
| 1 | 2 | decrement, request another poll, suspend |
| 2 | 1 | decrement, request another poll, suspend |
| 3 | 0 | return the answer |

**Drive it manually.** Pin the future once and pass `job.as_mut()` to each poll. Recreating the future inside the loop can reset its progress. Stop immediately after `Ready`. Polling again after completion is outside the future’s contract.

**Try zero turns.** Even an immediately ready future needs an initial poll. With `n` turns to wait, it takes `n + 1` polls. `Waker::noop()` discards notifications in this manually stepped trace. The next project installs a waker that records them.

**Predict** · Set the initial counter to 1. What does the program print?

<details><summary>Show the reasoning</summary>

It prints `7 after 2 polls`. The first poll reduces 1 to 0 and suspends. The second returns the value.

</details>

## Record every suspension
id: yield_trace
difficulty: medium
minutes: 16
summary: Implement a self-waking countdown and capture its trace.
concepts: Future, poll_fn, pin, Waker

1. Build a future that requests another poll and yields `Pending` exactly `rounds` times, then returns `Ready(1u8)`.
2. Pin once. Poll at most `rounds + 1` times. Append 0 for each suspension and 1 at completion, then stop.
3. For 2 return `[0,0,1]`. For 0 return `[1]`. Test 255 without overflowing the loop bound.

### Hints
- Use the inclusive range 0..=rounds instead of adding one to a byte.
- Call cx.waker().wake_by_ref() before returning Pending. The test driver advances manually.

### Starter
```rattle
pub fn solve(rounds: u8) -> Vec<u8> {
    let mut remaining = rounds;
    let job = std::future::poll_fn(|cx| {
        // Handle a pending turn and request another poll.
        std::task::Poll::Ready(1u8)
    });
    let mut job = std::pin::pin!(job);
    let mut cx = std::task::Context::from_waker(std::task::Waker::noop());
    let mut trace = Vec::new();
    for _ in 0..=rounds {
        // Poll once and record the state.
    }
    trace
}
```

### Solution
```rattle
pub fn solve(rounds: u8) -> Vec<u8> {
    let mut remaining = rounds;
    let job = std::future::poll_fn(|cx| {
        if remaining == 0 { return std::task::Poll::Ready(1u8); }
        remaining = remaining.saturating_sub(1);
        cx.waker().wake_by_ref();
        std::task::Poll::Pending
    });
    let mut job = std::pin::pin!(job);
    let mut cx = std::task::Context::from_waker(std::task::Waker::noop());
    let mut trace = Vec::new();
    for _ in 0..=rounds {
        match std::future::Future::poll(job.as_mut(), &mut cx) {
            std::task::Poll::Ready(v) => { trace.push(v); break; },
            std::task::Poll::Pending => trace.push(0),
        }
    }
    trace
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(rounds):
    return [0] * rounds + [1]

def cases():
    return [dict(zip(['rounds'], values)) for values in [
        (0,),
        (1,),
        (2,),
        (3,),
        (12,),
        (254,),
        (255,),
    ]]

def build():
    return Problem(slug="yield_trace", title="Record every suspension", difficulty="medium",
                   summary="Implement a self-waking countdown and capture its trace.", params=['rounds'],
                   reference=reference, functional_cases=cases)
```

### Editorial
A single captured counter decreases on each suspension. The inclusive range has space for the final ready poll, even at the largest input.

```rattle
pub fn solve(rounds: u8) -> Vec<u8> {
    let mut remaining = rounds;
    let job = std::future::poll_fn(|cx| {
        if remaining == 0 { return std::task::Poll::Ready(1u8); }
        remaining = remaining.saturating_sub(1);
        cx.waker().wake_by_ref();
        std::task::Poll::Pending
    });
    let mut job = std::pin::pin!(job);
    let mut cx = std::task::Context::from_waker(std::task::Waker::noop());
    let mut trace = Vec::new();
    for _ in 0..=rounds {
        match std::future::Future::poll(job.as_mut(), &mut cx) {
            std::task::Poll::Ready(v) => { trace.push(v); break; },
            std::task::Poll::Pending => trace.push(0),
        }
    }
    trace
}
```

## Say what a canceled task leaves behind
id: cancel_safety
minutes: 14
summary: Prove what holds when a future is dropped halfway.
concepts: async, cancellation, canceled clause, atomic update

Dropping a future cancels it. Its code stops at the `await` where it was waiting, and nothing after that line runs. If it was never polled, none of its code ran. A timeout does this all the time. If the task had changed half of its data, that half stays.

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

1. `Pause` is a future that isn’t ready the first time. It stands for a network reply. `Output` is the type of the value that it gives in the end, here nothing. `&pin mut self` is an exclusive borrow of a value that may not be moved any more. `finish` is Rattle’s addition: it cleans up when the future is dropped, and this one has nothing to clean up.
2. `move_one` waits first and changes both numbers afterward. There is no `await` between the two changes, so nobody can stop it in between.
3. `poll_times(1)` polls once and drops the future at the end of the block. The numbers are still 3 and 0.
4. `poll_times(2)` lets the task finish. The numbers are 2 and 1.

The three clauses cover the three things a caller can meet:

| Clause | When it holds |
|---|---|
| `requires` | The caller proves it when it makes the future |
| `ensures` | The future became ready |
| `canceled` | The future was dropped before that |

**Break it.** Move `*from -= 1;` above the `await`. Without the checker, one poll would give `(2, 0)`, and one item would have vanished. The checker refuses that version, because the `canceled` clause is false at the `await`.

**Three ways to be safe**

- Do all waiting first, then change everything in one go, as here.
- Work on a copy, and write it back after the last `await`.
- Allow a partial state, and say in `canceled` exactly what it can be. Callers then know what they have to repair.

**Predict** · Would `canceled { from.new + to.new ≡ from.old + to.old }` also reject the broken version?

<details><summary>Show the reasoning</summary>

Yes. At the `await` the sum would be one too small. This clause is weaker than the one in the program, and it might be all that a caller needs: nothing is lost, although it could be in either place.

</details>

**Chapter check** · A future starts with 3 ticks. A poll with ticks left consumes one tick and returns `Pending`. A poll starting at zero returns `Ready`. How many polls does it take to see `Ready`?

<details><summary>Check your answer</summary>

Polls 1, 2 and 3 start at 3, 2 and 1. Only the fourth starts at zero. The driver stops there.

</details>

## Make a transfer cancel-safe
id: cancel_transfer
difficulty: hard
minutes: 18
summary: Reorder an async transfer until a canceled job changes neither tank.
concepts: async, canceled, ordering, atomic update

A job pours `amount` from one tank into another. It waits for the outlet valve and for the inlet valve. Here the operator changes their mind and drops the job, so both tanks must keep their old levels. `solve` returns the higher of the two.

`pour` promises in its `canceled` clause that a dropped job changes nothing. The starter’s body breaks that promise. Reorder it, wait for both valves, and leave the clauses as they are.

### Hints
- At which two lines can the job stop forever?
- What must be true of both tanks at each of these lines, by the `canceled` clause?
- Do both changes after the last `await`.

### Starter
```rattle
#[total]
pub fn solve(from: u8, to: u8, amount: u8) -> u8
    requires { (amount ≤ from) × (to + amount < 256) }
    ensures { result ≡ max from to }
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
    async fn pour(from: &mut u8, to: &mut u8, amount: u8, outlet: Valve, inlet: Valve)
        requires { (amount ≤ from.old) × (to.old + amount < 256) }
        ensures { (from.new + amount ≡ from.old) × (to.new ≡ to.old + amount) }
        canceled { (from.new ≡ from.old) × (to.new ≡ to.old) }
    {
        outlet.await;
        *from -= amount;
        inlet.await;
        *to += amount;
    }

    let mut a = from;
    let mut b = to;
    {
        let _job = pour(&mut a, &mut b, amount, Valve { open: false }, Valve { open: false });
    }
    if a < b { b } else { a }
}
```

### Solution
```rattle
#[total]
pub fn solve(from: u8, to: u8, amount: u8) -> u8
    requires { (amount ≤ from) × (to + amount < 256) }
    ensures { result ≡ max from to }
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
    async fn pour(from: &mut u8, to: &mut u8, amount: u8, outlet: Valve, inlet: Valve)
        requires { (amount ≤ from.old) × (to.old + amount < 256) }
        ensures { (from.new + amount ≡ from.old) × (to.new ≡ to.old + amount) }
        canceled { (from.new ≡ from.old) × (to.new ≡ to.old) }
    {
        outlet.await;
        inlet.await;
        *from -= amount;
        *to += amount;
    }

    let mut a = from;
    let mut b = to;
    {
        let _job = pour(&mut a, &mut b, amount, Valve { open: false }, Valve { open: false });
    }
    if a < b { b } else { a }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(source, to, amount):
    if amount > source or to + amount > 255:
        raise ValueError("requires amount ≤ from and to + amount < 256")
    return max(source, to)

def cases():
    return [dict(zip(['from', 'to', 'amount'], values)) for values in [
        (9, 4, 5),
        (4, 9, 4),
        (0, 0, 0),
        (255, 0, 255),
        (100, 155, 100),
    ]]

def build():
    return Problem(slug="cancel_transfer", title='Make a transfer cancel-safe', difficulty="hard",
                   summary='Reorder an async transfer until a canceled job changes neither tank.',
                   params=['from', 'to', 'amount'], reference=reference, functional_cases=cases)
```

### Editorial
Every `await` is a place where the function may end without returning. Read each one as a hidden exit, and ask whether the state there is one you would hand to a caller.

The starter is right as long as nobody cancels. If the inlet valve is slow and a timeout drops the job, the water has left one tank and never reached the other. A test that waits for the job to finish wouldn’t show it.

You could also delete both `await`s, and the checker would agree, since a body that never waits can’t be stopped halfway. The clauses say nothing about the valves. That is one more thing a full contract would have to mention.

`solve` proves its result from the `canceled` clause alone. It never looks at the body of `pour`.

```rattle
#[total]
pub fn solve(from: u8, to: u8, amount: u8) -> u8
    requires { (amount ≤ from) × (to + amount < 256) }
    ensures { result ≡ max from to }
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
    async fn pour(from: &mut u8, to: &mut u8, amount: u8, outlet: Valve, inlet: Valve)
        requires { (amount ≤ from.old) × (to.old + amount < 256) }
        ensures { (from.new + amount ≡ from.old) × (to.new ≡ to.old + amount) }
        canceled { (from.new ≡ from.old) × (to.new ≡ to.old) }
    {
        outlet.await;
        inlet.await;
        *from -= amount;
        *to += amount;
    }

    let mut a = from;
    let mut b = to;
    {
        let _job = pour(&mut a, &mut b, amount, Valve { open: false }, Valve { open: false });
    }
    if a < b { b } else { a }
}
```

# 25 · Project · An async retry dispatcher
Schedule retries within a budget and implement a small executor that responds to wakeups.

## Model a retry budget
id: retry_policy
minutes: 8
summary: Choose which attempts can finish before the deadline.
concepts: async scheduling, budget, prefix

A client has a queue of retries, each with a prescribed delay. The first request has already failed. How many retries can run before the deadline? First isolate that decision from the machinery that waits.

1. Read the next delay. If it exceeds the remaining budget, stop. Later requests cannot overtake the blocked one.
2. Otherwise subtract the delay and keep it in the schedule. A zero delay consumes a queue entry but no budget.
3. Repeat until the first unaffordable delay or the end.

| Delay | Budget before | Decision | Budget after |
|---|---|---|---|
| 2 | 3 | accept | 1 |
| 0 | 1 | accept immediately | 1 |
| 1 | 1 | accept | 0 |
| 4 | 0 | stop | 0 |

```rattle
#[unconfined]
fn main() {
    let mut remaining = 3u8;
    let mut planned = Vec::new();
    for delay in [2u8, 0, 1, 4] {
        if delay > remaining { break; }
        remaining = remaining - delay;
        planned.push(delay);
    }
    println!("{:?} {}", planned, remaining);
}
```

**Expected output**

```text
[2, 0, 1] 0
```

**Step by step**

1. Start with three ticks. The delay 2 fits, leaving one tick.
2. The zero delay advances the queue without using time. The delay 1 then consumes the final tick.
3. The next delay would exceed the remaining budget. Break before subtracting it and print the accepted delays alongside the remaining budget.

**Test the boundary.** With zero budget, `[0,0,1,0]` still schedules two attempts. Checking `remaining == 0` at the top of the loop would lose both.

**Say it as a definition.** `plan budget delays` is the list of delays that still fit. For no delays it is empty. For `x ∷ rest` it is `x ∷ plan (budget - x) rest` if `x` fits, and empty if it doesn’t. The loop then has the usual invariant, with a twist: after the `break` nothing more is added, though delays are left. So the program has to remember that it has stopped, or return at once.

The exercise proves this decision. The one after it models time in logical ticks. You can reproduce every suspension without sleeping, waiting on an external service or relying on a particular CPU speed.

**Predict** · Insert a zero immediately before the 4. Which delays make it into the plan?

<details><summary>Show the reasoning</summary>

The plan is `[2, 0, 1, 0]`. With no budget left, the extra zero still fits. Only the next delay, 4, exceeds the balance.

</details>

## Plan retries before the deadline
id: retry_plan
difficulty: medium
minutes: 20
summary: Prove that a retry plan stops at the first delay it can’t afford.
concepts: prefix, early return, loop invariant, specification

Return the delays that can run before the deadline. Take them in order. A delay that fits in the remaining budget is accepted and deducted. The first one that doesn’t fit ends the plan, even if a later one would fit. `[2, 0, 1, 4]` with budget 3 gives `[2, 0, 1]`, and `[9, 1]` with budget 3 gives `[]`.

`specs/Lib.antt` defines `plan budget delays`. The starter returns a plan that passes the first example and breaks this rule.

1. Find delays for which the starter returns too much. Then repair the body.
2. Write the invariant.

### Hints
- What does the starter do with `[9, 1]`?
- Return `out` as soon as a delay is too large.
- Which budget does `plan` have for the delays that are still to come?
- What is in `now.out`, followed by the plan for the rest, is the plan for all delays.

### Starter
```rattle
#[total]
pub fn solve(delays: &[u8], budget: u8) -> Vec<u8>
    ensures { result ≡ specs.plan budget delays.now }
{
    let mut remaining = budget;
    let mut out = Vec::new();
    for &delay in delays {
        if delay <= remaining {
            remaining -= delay;
            out.push(delay);
        }
    }
    out
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌-◌
from native.Bool use leb
from std.Bool use cond
from std.List use List, [], ◌∷◌

abbrev pub plan : ℕ → List ℕ → List ℕ
plan budget [] = []
plan budget (x ∷ rest) = cond (leb x budget) (x ∷ plan (budget - x) rest) []

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use plan
from std.List use ◌++◌

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-delay = λ now. now.budget ≡ now.budget;
}

//@ proofs/Lib.antt
pub from Rattle.core.specs.Lemmas.Auto use auto
from std.List use append-nil, append_assoc

pub ruleset default_tactic = (auto, append-nil, append_assoc)
```

### Solution
```rattle
#[total]
pub fn solve(delays: &[u8], budget: u8) -> Vec<u8>
    ensures { result ≡ specs.plan budget delays.now }
{
    let mut remaining = budget;
    let mut out = Vec::new();
    for &delay in delays {
        if delay > remaining {
            return out;
        }
        remaining -= delay;
        out.push(delay);
    }
    out
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌-◌
from native.Bool use leb
from std.Bool use cond
from std.List use List, [], ◌∷◌

abbrev pub plan : ℕ → List ℕ → List ℕ
plan budget [] = []
plan budget (x ∷ rest) = cond (leb x budget) (x ∷ plan (budget - x) rest) []

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use plan
from std.List use ◌++◌

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-delay = λ now. now.out ++ plan now.remaining now.delay-iterator ≡ plan now.budget now.delays.now;
}

//@ proofs/Lib.antt
pub from Rattle.core.specs.Lemmas.Auto use auto
from std.List use append-nil, append_assoc

pub ruleset default_tactic = (auto, append-nil, append_assoc)
```

### Files
```python file=problem.py
def schedule(data, budget):
    accepted = []
    for delay in data:
        if delay > budget:
            break
        budget -= delay
        accepted.append(delay)
    return accepted

from gymkit.spec import Problem

def reference(delays, budget):
    return schedule(delays, budget)

def cases():
    return [dict(zip(['delays', 'budget'], values)) for values in [
        ([2, 0, 1, 4], 3),
        ([0, 0, 1, 0], 0),
        ([], 255),
        ([9, 1], 3),
        ([1, 2, 0, 1], 3),
        ([255, 1], 255),
        ([1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1], 255),
        ([0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0], 0),
        ([2, 2, 3], 8),
    ]]

def build():
    return Problem(slug="retry_plan", title="Plan retries before the deadline", difficulty="medium",
                   summary="Prove that a retry plan stops at the first delay it can’t afford.", params=['delays', 'budget'],
                   reference=reference, functional_cases=cases)
```

### Editorial
The starter skips a delay that is too long and goes on. A client that did this would overtake a blocked request. The definition rules it out: in the last case, `plan` returns `[]` and never looks at `rest`.

At the early return, the invariant already gives the answer. The rest of the plan is empty, so `out` is the whole plan.

Comparing before subtracting does two jobs. It decides, and it shows that `remaining - delay` can’t fall below 0. The checker needs that fact too.

The plan is a pure function of its input. It needs no clock, no waker and no network. That makes it easy to prove. The next exercise adds the machinery that waits, and tests both together.

```rattle
#[total]
pub fn solve(delays: &[u8], budget: u8) -> Vec<u8>
    ensures { result ≡ specs.plan budget delays.now }
{
    let mut remaining = budget;
    let mut out = Vec::new();
    for &delay in delays {
        if delay > remaining {
            return out;
        }
        remaining -= delay;
        out.push(delay);
    }
    out
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌-◌
from native.Bool use leb
from std.Bool use cond
from std.List use List, [], ◌∷◌

abbrev pub plan : ℕ → List ℕ → List ℕ
plan budget [] = []
plan budget (x ∷ rest) = cond (leb x budget) (x ∷ plan (budget - x) rest) []

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use plan
from std.List use ◌++◌

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-delay = λ now. now.out ++ plan now.remaining now.delay-iterator ≡ plan now.budget now.delays.now;
}

//@ proofs/Lib.antt
pub from Rattle.core.specs.Lemmas.Auto use auto
from std.List use append-nil, append_assoc

pub ruleset default_tactic = (auto, append-nil, append_assoc)
```

## Wake and resume a suspended job
id: wakeup_driver
minutes: 15
summary: Connect a future’s notification to its next poll.
concepts: Wake, AtomicBool, Arc, async, await, executor

A busy loop that repeatedly polls a waiting future can occupy a whole CPU. Build a small executor for one task that requests its own next turn. It has two parts.

**1. The task.** An `async` block awaits a child future built with `poll_fn`. Start with one delay that takes exactly one tick. On the first poll, the child calls `cx.waker().wake_by_ref()` and returns `Pending`. On the next poll, it supplies the reading 7.

**2. The driver.** Wrap an atomic flag in `Arc` so the waker and the driver refer to the same state. `Wake::wake` sets the flag. Give the future one initial poll. Each time it suspends, consume the signal in one operation.

The driver reads the flag with `swap(false, ...)`. A true result means another turn was requested. Clearing the flag prevents one wake from paying for two turns. A false result here means the self-waking task broke its promise. A general executor would park until a later notification from a timer or I/O source. This small driver handles only synchronous self-wakes.

```rattle
#![dialect(Rust)]
struct Signal(std::sync::atomic::AtomicBool);

impl std::task::Wake for Signal {
    fn wake(self: std::sync::Arc<Self>) {
        self.0.store(true, std::sync::atomic::Ordering::SeqCst);
    }
}

#[unconfined]
fn main() {
    let signal = std::sync::Arc::new(Signal(std::sync::atomic::AtomicBool::new(false)));
    let waker = std::task::Waker::from(signal.clone());
    let mut cx = std::task::Context::from_waker(&waker);
    let task = async {
        let mut first = true;
        std::future::poll_fn(|cx| {
            if first {
                first = false;
                cx.waker().wake_by_ref();
                return std::task::Poll::Pending;
            }
            std::task::Poll::Ready(7u8)
        }).await
    };
    let mut job = std::pin::pin!(task);
    for _ in 0..2 {
        match std::future::Future::poll(job.as_mut(), &mut cx) {
            std::task::Poll::Ready(v) => {
                println!("ready {}", v);
                break;
            },
            std::task::Poll::Pending => {
                let notified = signal.0.swap(false, std::sync::atomic::Ordering::SeqCst);
                println!("wake {}", notified);
                if !notified { break; }
            },
        }
    }
}
```

**Expected output**

```text
wake true
ready 7
```

**Step by step**

1. Share the atomic flag between the waker and the driver. Initially the flag is false. The first poll starts the async block.
2. The child flips `first`, wakes its caller and returns `Pending`. The driver consumes the flag with `swap` and prints `wake true`.
3. The second poll resumes the same future. The child now returns 7, the await completes and the driver prints `ready 7`.

**Extend the idea to a queue.** Replace the Boolean with a countdown for each affordable delay. On a positive tick, decrement the counter, wake the task and suspend. At zero, return `Ready(())` and let the enclosing block record the retry.

Trace `[1,0,2]` with budget 3. Poll 1 spends the first tick and wakes. Poll 2 completes the first delay, accepts zero immediately and spends one tick of the last delay. Poll 3 spends the last tick. Poll 4 finishes the task. The output is `[3,1,0,2]`. Three suspensions took four polls.

**Predict** · Remove the call to `wake_by_ref`. What does the driver print and how many times does it poll?

<details><summary>Show the reasoning</summary>

The driver prints `wake false` and stops after one poll. The task returned `Pending`, but nothing set the flag that authorizes another poll.

</details>

**Chapter check** · With budget 5, consider delays `[3, 2, 0, 1, 0]` in order. Stop at the first delay that exceeds the remaining budget. How many attempts are scheduled?

<details><summary>Check your answer</summary>

The first two delays spend the budget. The third costs zero and still fits. The fourth stops the loop, so the final zero is never visited.

</details>

## Run the retry queue with a waker
id: async_dispatch
difficulty: hard
minutes: 35
summary: Execute scheduled delays and measure actual pending polls.
concepts: async, poll_fn, await, Wake, executor

1. In the supplied async block, follow the affordable-prefix policy. Stop before the first unaffordable delay. For each accepted delay await a `poll_fn` countdown. Each tick wakes the task and suspends once. A zero delay completes immediately.
2. In the driver, on `Pending` consume the signal with `swap(false, ...)`. If it was false, abort with `[]`. Otherwise increment the first result byte. Stop after at most `budget + 1` polls.
3. On completion return the pending count followed by the accepted delays. For `[2,0,1,4]` and budget 3 expect `[3,2,0,1]`. If nothing fits, return `[0]`.

The tests compare the final trace. To check actual wakeups, temporarily remove the wake call and run a case with a positive accepted delay. It should abort.

Keep `#![dialect(Rust)]` at the top of the file. This exercise uses Rattle’s Rust dialect.

### Hints
- Borrow ticks in the poll_fn closure. Return Ready(()) as soon as it reaches zero on entry.
- Keep the starter’s pin outside the loop. Count only Pending results, since Ready adds no delay.

### Starter
```rattle
#![dialect(Rust)]
pub fn solve(data: &[u8], budget: u8) -> Vec<u8> {
    struct Signal(std::sync::atomic::AtomicBool);
    impl std::task::Wake for Signal {
        fn wake(self: std::sync::Arc<Self>) {
            self.0.store(true, std::sync::atomic::Ordering::SeqCst);
        }
    }
    let signal = std::sync::Arc::new(Signal(std::sync::atomic::AtomicBool::new(false)));
    let waker = std::task::Waker::from(signal.clone());
    let mut cx = std::task::Context::from_waker(&waker);
    let task = async {
        let mut accepted: Vec<u8> = Vec::new();
        // Select each delay and await a self-waking countdown.
        accepted
    };
    let mut job = std::pin::pin!(task);
    let mut result = vec![0u8];
    for _ in 0..=budget {
        match std::future::Future::poll(job.as_mut(), &mut cx) {
            std::task::Poll::Ready(delays) => {
                result.extend(delays);
                return result;
            },
            std::task::Poll::Pending => {
                // Consume the wake flag or stop. Count this tick.
                break;
            }
        }
    }
    Vec::new()
}
```

### Solution
```rattle
#![dialect(Rust)]
pub fn solve(data: &[u8], budget: u8) -> Vec<u8> {
    struct Signal(std::sync::atomic::AtomicBool);
    impl std::task::Wake for Signal {
        fn wake(self: std::sync::Arc<Self>) {
            self.0.store(true, std::sync::atomic::Ordering::SeqCst);
        }
    }
    let signal = std::sync::Arc::new(Signal(std::sync::atomic::AtomicBool::new(false)));
    let waker = std::task::Waker::from(signal.clone());
    let mut cx = std::task::Context::from_waker(&waker);
    let task = async {
        let mut accepted = Vec::new();
        let mut remaining = budget;
        for &delay in data {
            if delay > remaining { break; }
            remaining -= delay;
            let mut ticks = delay;
            std::future::poll_fn(|cx| {
                if ticks == 0 { return std::task::Poll::Ready(()); }
                ticks -= 1;
                cx.waker().wake_by_ref();
                std::task::Poll::Pending
            }).await;
            accepted.push(delay);
        }
        accepted
    };
    let mut job = std::pin::pin!(task);
    let mut result = vec![0u8];
    for _ in 0..=budget {
        match std::future::Future::poll(job.as_mut(), &mut cx) {
            std::task::Poll::Ready(delays) => {
                result.extend(delays);
                return result;
            },
            std::task::Poll::Pending => {
                if !signal.0.swap(false, std::sync::atomic::Ordering::SeqCst) { break; }
                result[0] += 1;
            }
        }
    }
    Vec::new()
}
```

### Files
```python file=problem.py
def schedule(data, budget):
    accepted = []
    for delay in data:
        if delay > budget:
            break
        budget -= delay
        accepted.append(delay)
    return accepted

from gymkit.spec import Problem

def reference(data, budget):
    accepted = schedule(data, budget)
    return [sum(accepted)] + accepted

def cases():
    return [dict(zip(['data', 'budget'], values)) for values in [
        ([2, 0, 1, 4], 3),
        ([0, 0, 1, 0], 0),
        ([], 255),
        ([9, 1], 3),
        ([1, 2, 0, 1], 3),
        ([255, 1], 255),
        ([1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1], 255),
        ([0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0], 0),
        ([2, 2, 3], 8),
    ]]

def build():
    return Problem(slug="async_dispatch", title="Run the retry queue with a waker", difficulty="hard",
                   summary="Execute scheduled delays and measure actual pending polls.", params=['data', 'budget'],
                   reference=reference, functional_cases=cases)
```

### Editorial
Every positive tick spends one unit of the original budget. This bounds the counter by 255. A poll can finish several zero delays, so counting completed retries would give a different answer. The driver checks the signal after each suspension.

```rattle
#![dialect(Rust)]
pub fn solve(data: &[u8], budget: u8) -> Vec<u8> {
    struct Signal(std::sync::atomic::AtomicBool);
    impl std::task::Wake for Signal {
        fn wake(self: std::sync::Arc<Self>) {
            self.0.store(true, std::sync::atomic::Ordering::SeqCst);
        }
    }
    let signal = std::sync::Arc::new(Signal(std::sync::atomic::AtomicBool::new(false)));
    let waker = std::task::Waker::from(signal.clone());
    let mut cx = std::task::Context::from_waker(&waker);
    let task = async {
        let mut accepted = Vec::new();
        let mut remaining = budget;
        for &delay in data {
            if delay > remaining { break; }
            remaining -= delay;
            let mut ticks = delay;
            std::future::poll_fn(|cx| {
                if ticks == 0 { return std::task::Poll::Ready(()); }
                ticks -= 1;
                cx.waker().wake_by_ref();
                std::task::Poll::Pending
            }).await;
            accepted.push(delay);
        }
        accepted
    };
    let mut job = std::pin::pin!(task);
    let mut result = vec![0u8];
    for _ in 0..=budget {
        match std::future::Future::poll(job.as_mut(), &mut cx) {
            std::task::Poll::Ready(delays) => {
                result.extend(delays);
                return result;
            },
            std::task::Poll::Pending => {
                if !signal.0.swap(false, std::sync::atomic::Ordering::SeqCst) { break; }
                result[0] += 1;
            }
        }
    }
    Vec::new()
}
```

# 26 · Project · Three verified components
Build a codec, a cache and a worker pool, each with a proof of the promise that matters most for it.

## Prove that decoding undoes encoding
id: round_trip
minutes: 16
summary: Prove for every message that a decoder gets back what an encoder was given.
concepts: codec, round trip, induction, loop invariant

This chapter builds three small components of real systems, each with the promise that matters most for it. The first is a **codec**, a pair of an encoder and a decoder. Storage formats, network protocols and compression all contain one. Its promise is the **round trip**: decode what you encoded, and you get the original.

A test can try a thousand messages. The number of messages is unlimited, so this is a job for a proof. The encoder here writes each byte as two half bytes, the digits of its hexadecimal form.

```rattle
#[total]
fn split(data: &[u8]) -> Vec<u8>
    ensures { specs.join result ≡ data.now }
{
    let mut out = Vec::new();
    for &x in data {
        out.push(x / 16);
        out.push(x % 16);
    }
    out
}

#[unconfined]
fn main() {
    println!("{:?}", split(&[7, 200, 16]));
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌*◌, ◌/◌, ◌%◌
from std.List use List, [], ◌∷◌

abbrev pub join : List ℕ → List ℕ
join [] = []
join (_ ∷ []) = []
join (high ∷ low ∷ rest) = (high * 16 + low) ∷ join rest

abbrev pub parts : List ℕ → List ℕ
parts [] = []
parts (x ∷ rest) = (x / 16) ∷ (x % 16) ∷ parts rest

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.given use split-given
from Rattle.dock.specs use parts
from std.List use ◌++◌
from std.Path use ◌≡◌

abbrev pub split {𝓁} : split-given {𝓁, _}
split = record {
  loop-x = λ now. now.out ++ parts now.x-iterator ≡ parts now.data.now;
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌*◌, ◌/◌, ◌%◌, ◌≡◌
from Rattle.dock.specs use join, parts
from std.List use List, [], ◌∷◌, append-nil, append_assoc
from std.Path use refl
from Rattle.core.specs.Lemmas.Auto use auto

pub round_trip : (xs : List ℕ) → join (parts xs) ≡ xs
round_trip [] = refl
round_trip (x ∷ rest) =
    let one : (x / 16) * 16 + x % 16 ≡ x = omega in
    let others = round_trip rest in
    grind_qf

pub ruleset default_tactic = (auto, append-nil, append_assoc, round_trip)
```

**Expected output**

```text
[0, 7, 12, 8, 1, 0]
```

**Step by step**

1. `join` is the decoder, written as a definition in AnTT. It reads two numbers at a time and puts them together. The contract of `split` says: decode the result, and you have `data` again.
2. `parts` describes what the encoder writes. The invariant is the pattern you know from the filter: written so far, joined with the parts of the rest, is everything.
3. After the loop, `out` is `parts data.now`. What is still missing is a fact about the two definitions alone: `join (parts xs) ≡ xs`.
4. `round_trip` proves it by induction. For one byte, `omega` shows that quotient and remainder give back `x`. For the rest, the lemma calls itself.

**Two jobs, two proofs.** The invariant connects the loop with `parts`. The lemma connects `parts` with `join`. No proof has to deal with a loop and a decoder at the same time. If you make the loop faster later, the lemma stays as it is.

**What the promise leaves open.** It doesn’t say that each number is a half byte: `[0, 23]` decodes to 23, just as `[1, 7]` does. It also allows one extra number at the end, which `join` drops without an error. If damaged input can reach your decoder, promise something about that too.

**Predict** · The encoder writes the low half first by mistake. Which part of the proof fails?

<details><summary>Show the reasoning</summary>

The invariant, since `out` no longer matches `parts`. If you swap the halves in `parts` as well, the invariant holds again and the lemma fails: `(x % 16) * 16 + x / 16` isn’t `x` for most bytes, such as 7. The proof works again only when encoder and decoder agree on the order: repair the encoder, or change `join` as well.

</details>

## Keep a marker out of a message
id: byte_stuffing
difficulty: hard
minutes: 30
summary: Write an encoder, its invariant and the lemma that nothing is lost.
concepts: codec, byte stuffing, induction, loop invariant

A serial line uses the byte 255 to mark the end of a message. So 255 must not appear inside one. The encoder replaces two bytes:

| Byte | Written as |
|---|---|
| 0 to 253 | itself |
| 254 | 254, 0 |
| 255 | 254, 1 |

For `[7, 254, 255, 0]` the result is `[7, 254, 0, 254, 1, 0]`.

`specs/Lib.antt` has the decoder `unstuff` and the description `stuffed`. The first argument of `unstuff` says whether the last byte was a 254. The contract promises that decoding gives the original message.

Complete three parts: the loop body, the invariant and the second case of the lemma `round_trip`.

### Hints
- Above 253, push two bytes. The second one is `x - 254`.
- For the invariant, take the one from the lesson and use `stuffed`.
- The lemma needs the same fact about `rest`. Name it with `let ... in`, and let `grind_qf` finish.

### Starter
```rattle
#[total]
pub fn solve(data: &[u8]) -> Vec<u8>
    ensures { specs.unstuff false result ≡ data.now }
{
    let mut out = Vec::new();
    for &x in data {
        out.push(x);
    }
    out
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌-◌
from native.Bool use leb
from std.Bool use Bool, cond, false, true
from std.List use List, [], ◌∷◌

abbrev pub unstuff : Bool → List ℕ → List ℕ
unstuff _ [] = []
unstuff true (x ∷ rest) = (254 + x) ∷ unstuff false rest
unstuff false (x ∷ rest) = cond (leb 254 x) (unstuff true rest) (x ∷ unstuff false rest)

abbrev pub stuffed : List ℕ → List ℕ
stuffed [] = []
stuffed (x ∷ rest) = cond (leb 254 x) (254 ∷ (x - 254) ∷ stuffed rest) (x ∷ stuffed rest)

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use stuffed
from std.List use ◌++◌
from std.Path use ◌≡◌

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-x = λ now. now.out ≡ now.out;
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌≡◌
from Rattle.dock.specs use stuffed, unstuff
from std.Bool use false
from std.List use List, [], ◌∷◌, append-nil, append_assoc
from std.Path use refl
from Rattle.core.specs.Lemmas.Auto use auto

pub round_trip : (xs : List ℕ) → unstuff false (stuffed xs) ≡ xs
round_trip [] = refl
round_trip (x ∷ rest) = ?

pub ruleset default_tactic = (auto, append-nil, append_assoc, round_trip)
```

### Solution
```rattle
#[total]
pub fn solve(data: &[u8]) -> Vec<u8>
    ensures { specs.unstuff false result ≡ data.now }
{
    let mut out = Vec::new();
    for &x in data {
        if x < 254 {
            out.push(x);
        } else {
            out.push(254);
            out.push(x - 254);
        }
    }
    out
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌-◌
from native.Bool use leb
from std.Bool use Bool, cond, false, true
from std.List use List, [], ◌∷◌

abbrev pub unstuff : Bool → List ℕ → List ℕ
unstuff _ [] = []
unstuff true (x ∷ rest) = (254 + x) ∷ unstuff false rest
unstuff false (x ∷ rest) = cond (leb 254 x) (unstuff true rest) (x ∷ unstuff false rest)

abbrev pub stuffed : List ℕ → List ℕ
stuffed [] = []
stuffed (x ∷ rest) = cond (leb 254 x) (254 ∷ (x - 254) ∷ stuffed rest) (x ∷ stuffed rest)

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use stuffed
from std.List use ◌++◌
from std.Path use ◌≡◌

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-x = λ now. now.out ++ stuffed now.x-iterator ≡ stuffed now.data.now;
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌≡◌
from Rattle.dock.specs use stuffed, unstuff
from std.Bool use false
from std.List use List, [], ◌∷◌, append-nil, append_assoc
from std.Path use refl
from Rattle.core.specs.Lemmas.Auto use auto

pub round_trip : (xs : List ℕ) → unstuff false (stuffed xs) ≡ xs
round_trip [] = refl
round_trip (x ∷ rest) =
    let others = round_trip rest in
    grind_qf

pub ruleset default_tactic = (auto, append-nil, append_assoc, round_trip)
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(data):
    out = []
    for x in data:
        out += [x] if x < 254 else [254, x - 254]
    return out

def cases():
    return [dict(zip(['data'], values)) for values in [
        ([7, 254, 255, 0],),
        ([],),
        ([253],),
        ([254],),
        ([255, 255],),
        ([1, 254, 0, 254, 1],),
        ([0, 1, 2],),
    ]]

def build():
    return Problem(slug="byte_stuffing", title='Keep a marker out of a message', difficulty="hard",
                   summary='Write an encoder, its invariant and the lemma that nothing is lost.',
                   params=['data'], reference=reference, functional_cases=cases)
```

### Editorial
`round_trip` splits on whether `x` is at least 254. Below that, both definitions keep `x`. Otherwise `stuffed` writes 254 and `x - 254`, `unstuff` remembers the 254 and adds it back.

The contract has a gap, and it’s worth finding: it doesn’t promise that 255 never appears in the result. An encoder that writes 255 as the pair 255, 1 would also satisfy it, because `unstuff` treats every byte from 254 up as the start of a pair. Only the tests check that rule here. In a real protocol it belongs in the contract, as a second clause.

```rattle
#[total]
pub fn solve(data: &[u8]) -> Vec<u8>
    ensures { specs.unstuff false result ≡ data.now }
{
    let mut out = Vec::new();
    for &x in data {
        if x < 254 {
            out.push(x);
        } else {
            out.push(254);
            out.push(x - 254);
        }
    }
    out
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌-◌
from native.Bool use leb
from std.Bool use Bool, cond, false, true
from std.List use List, [], ◌∷◌

abbrev pub unstuff : Bool → List ℕ → List ℕ
unstuff _ [] = []
unstuff true (x ∷ rest) = (254 + x) ∷ unstuff false rest
unstuff false (x ∷ rest) = cond (leb 254 x) (unstuff true rest) (x ∷ unstuff false rest)

abbrev pub stuffed : List ℕ → List ℕ
stuffed [] = []
stuffed (x ∷ rest) = cond (leb 254 x) (254 ∷ (x - 254) ∷ stuffed rest) (x ∷ stuffed rest)

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use stuffed
from std.List use ◌++◌
from std.Path use ◌≡◌

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-x = λ now. now.out ++ stuffed now.x-iterator ≡ stuffed now.data.now;
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌≡◌
from Rattle.dock.specs use stuffed, unstuff
from std.Bool use false
from std.List use List, [], ◌∷◌, append-nil, append_assoc
from std.Path use refl
from Rattle.core.specs.Lemmas.Auto use auto

pub round_trip : (xs : List ℕ) → unstuff false (stuffed xs) ≡ xs
round_trip [] = refl
round_trip (x ∷ rest) =
    let others = round_trip rest in
    grind_qf

pub ruleset default_tactic = (auto, append-nil, append_assoc, round_trip)
```

## State a cache as a list
id: cache_model
minutes: 16
summary: Describe a cache by a simple list, and prove that fast code behaves the same.
concepts: cache, model, refinement, loop invariant

A **cache** keeps the results that were used last, so that the next request for them is fast. Mistakes in a cache are hard to see. If it drops the wrong key, the answers stay right and only the speed suffers. If it reports a hit by mistake, the caller gets a wrong value.

The second component of this chapter shows a method for such code. Write down the behavior in the simplest way, even if that would be slow. This is the **model**. Then write the fast code and prove that nobody can tell the two apart.

The smallest cache holds one key. The function reports 1 for each key that is in the cache and 0 for each key that isn’t.

```rattle
#[total]
fn repeats(keys: &[u8]) -> Vec<u8>
    ensures { result ≡ specs.report [] keys.now }
{
    let mut out = Vec::new();
    let mut last = 0;
    let mut full = false;
    for &key in keys {
        if full && key == last {
            out.push(1);
        } else {
            out.push(0);
            last = key;
            full = true;
        }
    }
    out
}

#[unconfined]
fn main() {
    println!("{:?}", repeats(&[4, 4, 9, 9, 4]));
}

//@ specs/Lib.antt
from Prim.Native.Nat use ℕ, suc, zero
from native.Bool use eqb
from std.Bool use Bool, cond, false, true
from std.List use List, [], ◌∷◌

abbrev pub holds : ℕ → List ℕ → ℕ
holds _ [] = 0
holds key (x ∷ rest) = cond (eqb key x) 1 (holds key rest)

abbrev pub report : List ℕ → List ℕ → List ℕ
report _ [] = []
report cache (key ∷ rest) = holds key cache ∷ report (key ∷ []) rest

abbrev pub cache : Bool → ℕ → List ℕ
cache false _ = []
cache true x = x ∷ []

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.given use repeats-given
from Rattle.dock.specs use cache, report
from std.List use [], ◌++◌
from std.Path use ◌≡◌

abbrev pub repeats {𝓁} : repeats-given {𝓁, _}
repeats = record {
  loop-key = λ now. now.out ++ report (cache now.full now.last) now.key-iterator ≡ report [] now.keys.now;
}

//@ proofs/Lib.antt
pub from Rattle.core.specs.Lemmas.Auto use auto
from std.List use append-nil, append_assoc

pub ruleset default_tactic = (auto, append-nil, append_assoc)
```

**Expected output**

```text
[0, 1, 0, 1, 0]
```

**Step by step**

1. In the model, the cache is a list. `report` goes through the keys. For each it writes whether the list holds the key, and goes on with a list that has only this key.
2. The code has no list. It has two variables, `last` and `full`.
3. `cache now.full now.last` says which list the two variables stand for. This function is the bridge between code and model.
4. The invariant uses the bridge: the output so far, joined with what the model would report from here on, is the full report.

**Why `full`?** Before the first key, `last` is 0, and that is only a placeholder. Without `full`, the code would report a hit if the first key is 0. A test with the keys 4 and 9 wouldn’t notice. The proof does: the model starts with the empty list, and without `full` the variables can only stand for a list with one key. So the invariant would fail before the loop.

**What do you gain?** A reviewer reads the few lines of the model and doesn’t have to follow the variables. The next lab has a cache with two entries and a rule about which one has to go. Its model is still short.

**Predict** · You leave out `last = key;`. Does the invariant fail before the loop, during a pass or after the loop?

<details><summary>Show the reasoning</summary>

During a pass. After a miss, the model goes on with a list that holds the new key, while the bridge still gives the old one. Before the loop the statement is true for any code in the body.

</details>

## Prove a cache with two entries
id: two_entry_cache
difficulty: hard
minutes: 35
summary: Repair a cache that drops the wrong key and prove it against its model.
concepts: LRU cache, model, invariant, refinement

A cache holds two keys. When a third one comes in, the key that wasn’t used for the longest time has to go. This rule is called **LRU**, for “least recently used”. A hit counts as a use.

Report 1 for each key that is in the cache and 0 for each other key. For `[1, 2, 1, 3, 1, 2]` the result is `[0, 0, 1, 0, 1, 0]`: when 3 comes in, 2 has to go, because 1 was used after it.

`specs/Lib.antt` has the model. `report` keeps a list with the newest key first. `cache` says which list the variables `used`, `newest` and `older` stand for.

The code makes a mistake when it finds the older key. Repair it, and write the invariant. Keep the fact `now.used ≤ 2`, and join yours to it with `×`.

### Hints
- Follow `[1, 2, 1, 3, 1]` by hand. Which key is `newest` after the second 1?
- After a hit on the older key, the two keys change places.
- For the invariant, take the one from the lesson. The bridge is now `cache now.used now.newest now.older`.

### Starter
```rattle
#[total]
pub fn solve(keys: &[u8]) -> Vec<u8>
    ensures { result ≡ specs.report [] keys.now }
{
    let mut out = Vec::new();
    let mut newest = 0;
    let mut older = 0;
    let mut used = 0u8;
    for &key in keys {
        if used > 0 && key == newest {
            out.push(1);
        } else if used > 1 && key == older {
            out.push(1);
        } else {
            out.push(0);
            older = newest;
            newest = key;
            if used < 2 {
                used += 1;
            }
        }
    }
    out
}

//@ specs/Lib.antt
from Prim.Native.Nat use ℕ, suc, zero
from native.Bool use eqb
from std.Bool use cond
from std.List use List, [], ◌∷◌

-- 1 if the cache holds the key, otherwise 0
abbrev pub holds : ℕ → List ℕ → ℕ
holds _ [] = 0
holds key (x ∷ rest) = cond (eqb key x) 1 (holds key rest)

abbrev pub without : ℕ → List ℕ → List ℕ
without _ [] = []
without key (x ∷ rest) = cond (eqb key x) rest (x ∷ without key rest)

abbrev pub first_two : List ℕ → List ℕ
first_two [] = []
first_two (x ∷ []) = x ∷ []
first_two (x ∷ y ∷ _) = x ∷ y ∷ []

-- The newest key comes first. A key that is used moves to the front.
abbrev pub report : List ℕ → List ℕ → List ℕ
report _ [] = []
report cache (key ∷ rest) = holds key cache ∷ report (first_two (key ∷ without key cache)) rest

-- The list that the three variables stand for
abbrev pub cache : ℕ → ℕ → ℕ → List ℕ
cache zero _ _ = []
cache (suc zero) newest _ = newest ∷ []
cache (suc (suc _)) newest older = newest ∷ older ∷ []

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≤◌, ◌≡◌
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use cache, report
from std.List use [], ◌++◌

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-key = λ now. now.used ≤ 2;
}

//@ proofs/Lib.antt
pub from Rattle.core.specs.Lemmas.Auto use auto
from std.List use append-nil, append_assoc

pub ruleset default_tactic = (auto, append-nil, append_assoc)
```

### Solution
```rattle
#[total]
pub fn solve(keys: &[u8]) -> Vec<u8>
    ensures { result ≡ specs.report [] keys.now }
{
    let mut out = Vec::new();
    let mut newest = 0;
    let mut older = 0;
    let mut used = 0u8;
    for &key in keys {
        if used > 0 && key == newest {
            out.push(1);
        } else if used > 1 && key == older {
            out.push(1);
            older = newest;
            newest = key;
        } else {
            out.push(0);
            older = newest;
            newest = key;
            if used < 2 {
                used += 1;
            }
        }
    }
    out
}

//@ specs/Lib.antt
from Prim.Native.Nat use ℕ, suc, zero
from native.Bool use eqb
from std.Bool use cond
from std.List use List, [], ◌∷◌

-- 1 if the cache holds the key, otherwise 0
abbrev pub holds : ℕ → List ℕ → ℕ
holds _ [] = 0
holds key (x ∷ rest) = cond (eqb key x) 1 (holds key rest)

abbrev pub without : ℕ → List ℕ → List ℕ
without _ [] = []
without key (x ∷ rest) = cond (eqb key x) rest (x ∷ without key rest)

abbrev pub first_two : List ℕ → List ℕ
first_two [] = []
first_two (x ∷ []) = x ∷ []
first_two (x ∷ y ∷ _) = x ∷ y ∷ []

-- The newest key comes first. A key that is used moves to the front.
abbrev pub report : List ℕ → List ℕ → List ℕ
report _ [] = []
report cache (key ∷ rest) = holds key cache ∷ report (first_two (key ∷ without key cache)) rest

-- The list that the three variables stand for
abbrev pub cache : ℕ → ℕ → ℕ → List ℕ
cache zero _ _ = []
cache (suc zero) newest _ = newest ∷ []
cache (suc (suc _)) newest older = newest ∷ older ∷ []

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≤◌, ◌≡◌
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use cache, report
from std.List use [], ◌++◌

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-key = λ now. (now.used ≤ 2)
      × (now.out ++ report (cache now.used now.newest now.older) now.key-iterator
          ≡ report [] now.keys.now);
}

//@ proofs/Lib.antt
pub from Rattle.core.specs.Lemmas.Auto use auto
from std.List use append-nil, append_assoc

pub ruleset default_tactic = (auto, append-nil, append_assoc)
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(keys):
    cache, out = [], []
    for key in keys:
        out.append(int(key in cache))
        cache = [key, *(k for k in cache if k != key)][:2]
    return out

def cases():
    return [dict(zip(['keys'], values)) for values in [
        ([1, 2, 1, 3, 1, 2],),
        ([],),
        ([0],),
        ([0, 0, 0],),
        ([1, 2, 2, 1, 3, 1],),
        ([5, 6, 7, 5, 6, 7],),
        ([1, 2, 1, 2, 3, 2, 1],),
    ]]

def build():
    return Problem(slug="two_entry_cache", title='Prove a cache with two entries', difficulty="hard",
                   summary='Repair a cache that drops the wrong key and prove it against its model.',
                   params=['keys'], reference=reference, functional_cases=cases)
```

### Editorial
The first version is a cache that drops the key that came in first. On many inputs both rules give the same report, so a short test passes. The invariant fails at the hit on the older key, because the model moves the key to the front there.

`now.used ≤ 2` is a fact about the code alone. `cache` treats every number above 1 as two entries, so the model doesn’t need it. `used += 1` can’t overflow anyway, because of the test `used < 2` just before it. The fact documents what the variable means.

For a cache with many entries you would use a hash map and a linked list, and the bridge would be longer. The model would change in one place: `first_two` becomes “the first n”. The contract stays as easy to read as it is here.

```rattle
#[total]
pub fn solve(keys: &[u8]) -> Vec<u8>
    ensures { result ≡ specs.report [] keys.now }
{
    let mut out = Vec::new();
    let mut newest = 0;
    let mut older = 0;
    let mut used = 0u8;
    for &key in keys {
        if used > 0 && key == newest {
            out.push(1);
        } else if used > 1 && key == older {
            out.push(1);
            older = newest;
            newest = key;
        } else {
            out.push(0);
            older = newest;
            newest = key;
            if used < 2 {
                used += 1;
            }
        }
    }
    out
}

//@ specs/Lib.antt
from Prim.Native.Nat use ℕ, suc, zero
from native.Bool use eqb
from std.Bool use cond
from std.List use List, [], ◌∷◌

-- 1 if the cache holds the key, otherwise 0
abbrev pub holds : ℕ → List ℕ → ℕ
holds _ [] = 0
holds key (x ∷ rest) = cond (eqb key x) 1 (holds key rest)

abbrev pub without : ℕ → List ℕ → List ℕ
without _ [] = []
without key (x ∷ rest) = cond (eqb key x) rest (x ∷ without key rest)

abbrev pub first_two : List ℕ → List ℕ
first_two [] = []
first_two (x ∷ []) = x ∷ []
first_two (x ∷ y ∷ _) = x ∷ y ∷ []

-- The newest key comes first. A key that is used moves to the front.
abbrev pub report : List ℕ → List ℕ → List ℕ
report _ [] = []
report cache (key ∷ rest) = holds key cache ∷ report (first_two (key ∷ without key cache)) rest

-- The list that the three variables stand for
abbrev pub cache : ℕ → ℕ → ℕ → List ℕ
cache zero _ _ = []
cache (suc zero) newest _ = newest ∷ []
cache (suc (suc _)) newest older = newest ∷ older ∷ []

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≤◌, ◌≡◌
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use cache, report
from std.List use [], ◌++◌

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-key = λ now. (now.used ≤ 2)
      × (now.out ++ report (cache now.used now.newest now.older) now.key-iterator
          ≡ report [] now.keys.now);
}

//@ proofs/Lib.antt
pub from Rattle.core.specs.Lemmas.Auto use auto
from std.List use append-nil, append_assoc

pub ruleset default_tactic = (auto, append-nil, append_assoc)
```

## A pool that always finishes
id: finite_workers
minutes: 16
summary: Let two workers share a list of jobs, and prove that the pool always finishes.
concepts: worker pool, Leveled, total_if, job queue

The third component is a **worker pool**: several threads take jobs from one list until it is empty. Chapter 23 built one with channels, and tests checked it. This one uses locks with levels, and the checker proves that the whole pool ends: no worker waits forever for a lock, and nobody waits forever for a worker.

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

fn run(data: &[u8]) -> u8
    total_if { 3 < this-call.lock_limit }
    panics_only_if { ⊥ }
{
    let next = Mutex::with_level(0);
    let total = Mutex::with_level(0);
    std::thread::join(
        ||
            requires { specs.InOrder next.now total.now }
            total_if { specs.MayLock next.now this-call.lock_limit }
            panics_only_if { ⊥ }
        {
            work(data, &next, &total)
        },
        ||
            requires { specs.InOrder next.now total.now }
            total_if { specs.MayLock next.now this-call.lock_limit }
            panics_only_if { ⊥ }
        {
            work(data, &next, &total)
        },
    );
    let sum = total.lock();
    let answer = *sum;
    sum.unlock();
    answer
}

#[unconfined]
fn main() {
    println!("{}", run(&[12, 9, 30, 255, 1]));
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
from Rattle.dock.crate.given use run-given
from std.Option use some

abbrev pub run {𝓁} : run-given {𝓁}
run = record {
  with_level-next-ghosts = record { level = some 1 };
  with_level-total-ghosts = record { level = some 0 };
}
```

**Expected output**

```text
17
```

**Step by step**

1. `next` holds the number of the next free job. A worker reads it and raises it by one **while it holds the lock**. So no two workers get the same job. `let … else` takes the value out of the `Some`, and leaves the function if there is none.
2. The worker gives the lock back before it works on the job. The other worker can take the next job meanwhile.
3. `total` collects the results. Here a job costs its last digit: 2 + 9 + 0 + 5 + 1 = 17. Either worker may do any job, and the sum is the same.
4. `work` ends if its caller may take the lock `next`. The two locks are never held together here. The levels in `InOrder` keep it safe if somebody nests them later.
5. `run` starts both workers with `std::thread::join`, which runs two closures at the same time and waits for both. It ends if both closures end. So each closure states its own clauses, and the checker compares them with those of `work`. `3 < this-call.lock_limit` asks the caller of `run` to hold no lock that the pool could need. Waiting for a thread counts as taking a lock too. The rule of thumb is the highest level plus 2: here the highest is 1, so the limit has to be above 3. Without any locks, it has to be above 2.

**Why `for` and not `loop`?** A `loop` that stops when no job is left would do the same work. But why does it end? Because `next` grows, and other threads change `next` too. The contract of a lock says nothing about the value inside, so the checker couldn’t use that reason. `for _ in 0..data.len()` ends whatever is in the lock. No worker needs more passes than there are jobs.

**What the proof covers.** `run` ends, if the system lets every thread run now and then. The handles of `std::thread::scope` have no such promise: their `join` may wait forever, as far as the contract says. That the sum is 17 isn’t proved. This needs a proof about data that threads share, which takes far more work. So tests check the result, and the proof covers what tests can hardly find, a pool that hangs.

**Predict** · A worker reads `next`, unlocks, locks again and then writes the raised number. What can go wrong, and does the checker notice?

<details><summary>Show the reasoning</summary>

Both workers can read the same number and do the same job, so a cost is counted twice. A late write can even set `next` back. Then the workers repeat jobs, and they can use up their passes before the last job is done. The checker accepts it: each lock is released, the order is right and the worker ends. The contract doesn’t promise that each job is done once. Know what your contract leaves out, and test that part.

</details>

**Chapter check** · You proved a codec, a cache and a pool. Each contract leaves something out. Name one gap for each.

<details><summary>Check your answer</summary>

The codec’s contract speaks about the round trip and doesn’t say that the encoded bytes stay in a certain range. The cache’s contract says which values you get and nothing about speed. The pool’s contract says that it ends and nothing about the sum. Tests and measurements have to cover these.

</details>

## Run a pool with three locks
id: locked_pool
difficulty: hard
minutes: 25
summary: Repair a worker that can deadlock and skips a job.
concepts: worker pool, lock levels, total_if, threads

Two workers share a list of jobs. The cost of a job is its last digit. Return two numbers: the sum of all costs, at most 255, and the highest cost. For `[12, 9, 30, 255, 1]` the costs are 2, 9, 0, 5 and 1, so the result is `[17, 9]`. Without jobs it is `[0, 0]`.

The pool has three locks: `next` for the next free job, `total` for the sum and `peak` for the highest cost. A worker updates `total` and `peak` together, so that nobody sees one without the other.

Repair three things, and keep the contracts of `work` and `run`.

1. The checker refuses the worker, because it could deadlock.
2. It refuses `run` as well. The second closure promises nothing.
3. The last mistake shows up only when there is a single job.

### Hints
- A thread takes locks from the highest level to the lowest. Look at `InOrder`: which of `total` and `peak` has the higher level?
- The clauses of a closure stand between `||` and its body. Compare the two closures.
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

    fn run(jobs: &[u8]) -> (u8, u8)
        total_if { 4 < this-call.lock_limit }
        panics_only_if { ⊥ }
    {
        let next = Mutex::with_level(0);
        let total = Mutex::with_level(0);
        let peak = Mutex::with_level(0);
        std::thread::join(
            ||
                requires { specs.InOrder next.now total.now peak.now }
                total_if { specs.MayLock next.now this-call.lock_limit }
                panics_only_if { ⊥ }
            {
                work(jobs, &next, &total, &peak)
            },
            ||
            {
                work(jobs, &next, &total, &peak)
            },
        );
        let sum = total.lock();
        let top = peak.lock();
        let answer = (*sum, *top);
        top.unlock();
        sum.unlock();
        answer
    }

    let (sum, highest) = run(jobs);
    let mut out = Vec::new();
    out.push(sum);
    out.push(highest);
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
from Rattle.dock.crate.given use solve-block-1-run-given
from std.Option use some

abbrev pub solve-block-1-run {𝓁} : solve-block-1-run-given {𝓁}
solve-block-1-run = record {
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

    fn run(jobs: &[u8]) -> (u8, u8)
        total_if { 4 < this-call.lock_limit }
        panics_only_if { ⊥ }
    {
        let next = Mutex::with_level(0);
        let total = Mutex::with_level(0);
        let peak = Mutex::with_level(0);
        std::thread::join(
            ||
                requires { specs.InOrder next.now total.now peak.now }
                total_if { specs.MayLock next.now this-call.lock_limit }
                panics_only_if { ⊥ }
            {
                work(jobs, &next, &total, &peak)
            },
            ||
                requires { specs.InOrder next.now total.now peak.now }
                total_if { specs.MayLock next.now this-call.lock_limit }
                panics_only_if { ⊥ }
            {
                work(jobs, &next, &total, &peak)
            },
        );
        let sum = total.lock();
        let top = peak.lock();
        let answer = (*sum, *top);
        top.unlock();
        sum.unlock();
        answer
    }

    let (sum, highest) = run(jobs);
    let mut out = Vec::new();
    out.push(sum);
    out.push(highest);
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
from Rattle.dock.crate.given use solve-block-1-run-given
from std.Option use some

abbrev pub solve-block-1-run {𝓁} : solve-block-1-run-given {𝓁}
solve-block-1-run = record {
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

`join` needs to know that both closures end. The checker doesn’t work out a `total_if` for a closure, so each one has to say when it ends, and then it also needs its own `requires`.

The loop started at 1, so each worker made one pass too few. With two workers and at least two jobs, there are still enough passes for every job, so the result is right. With one job, neither worker makes a pass.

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

    fn run(jobs: &[u8]) -> (u8, u8)
        total_if { 4 < this-call.lock_limit }
        panics_only_if { ⊥ }
    {
        let next = Mutex::with_level(0);
        let total = Mutex::with_level(0);
        let peak = Mutex::with_level(0);
        std::thread::join(
            ||
                requires { specs.InOrder next.now total.now peak.now }
                total_if { specs.MayLock next.now this-call.lock_limit }
                panics_only_if { ⊥ }
            {
                work(jobs, &next, &total, &peak)
            },
            ||
                requires { specs.InOrder next.now total.now peak.now }
                total_if { specs.MayLock next.now this-call.lock_limit }
                panics_only_if { ⊥ }
            {
                work(jobs, &next, &total, &peak)
            },
        );
        let sum = total.lock();
        let top = peak.lock();
        let answer = (*sum, *top);
        top.unlock();
        sum.unlock();
        answer
    }

    let (sum, highest) = run(jobs);
    let mut out = Vec::new();
    out.push(sum);
    out.push(highest);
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
from Rattle.dock.crate.given use solve-block-1-run-given
from std.Option use some

abbrev pub solve-block-1-run {𝓁} : solve-block-1-run-given {𝓁}
solve-block-1-run = record {
  with_level-next-ghosts = record { level = some 2 };
  with_level-total-ghosts = record { level = some 1 };
  with_level-peak-ghosts = record { level = some 0 };
}
```

# 27 · Advanced · Several files, limits and shared data
Split a program into modules that prove their part, limit what each may do, and state exact facts about data that threads share.

## Split a program into files
id: crate_modules
minutes: 14
summary: Give a module its own file, and use it through its contracts alone.
concepts: mod, pub, private fields, contracts as interfaces

So far each program was one file. Real programs have many, written by different people. Chapter 8 showed a module inside a file. A **module** can also have a file of its own, and the whole program is a **crate**. Its first file, the root, is `src/main.rt`.

| You write | It means |
|---|---|
| `mod gauge;` in the root | The crate has a module `gauge`, in the file `src/gauge.rt` |
| `use gauge::Gauge;` | Here `Gauge` is short for `gauge::Gauge` |
| `use crate::gauge::Gauge;` in another module | The same, with a path that starts at the root |
| `pub fn`, `pub struct` | Other modules may use it |
| A field without `pub` | Only this module can read or change it |

In this course a line such as `//@ src/gauge.rt` starts the next file. You have seen it for `specs/` and `proofs/`.

The checker proves one function at a time. When it proves `after_two` below, it doesn’t look into the body of `fill`. It reads the contract. So a contract is all that one file has to know about another, for people and for the checker.

```rattle
mod gauge;

use gauge::Gauge;

#[total]
fn after_two(limit: u8, first: u8, second: u8) -> u8
    ensures { result ≡ min limit (first + second) }
{
    let mut tank = Gauge::empty(limit);
    tank.fill(first);
    tank.fill(second);
    tank.level()
}

#[unconfined]
fn main() {
    println!("{} {}", after_two(9, 4, 3), after_two(9, 4, 200));
}

//@ src/gauge.rt
use std::marker::Model;

#[derive(Drop)]
pub struct Gauge {
    level: u8,
    limit: u8,
    ghost fits: { level ≤ limit },
}

impl Model for Gauge {
    ghost Value = { ℕ × ℕ };
    ghost Gauge = { λ level limit. (level, limit) };
}

impl Gauge {
    #[total]
    pub fn empty(limit: u8) -> Gauge
        ensures { result ≡ (0, limit) }
    {
        Gauge { level: 0, limit }
    }

    #[total]
    pub fn fill(&mut self, amount: u8)
        ensures { self.new ≡ (min self.old.1 (self.old.0 + amount), self.old.1) }
    {
        let room = self.limit - self.level;
        self.level += if amount < room { amount } else { room };
    }

    #[total]
    pub fn level(&self) -> u8
        ensures { result ≡ self.now.0 }
    {
        self.level
    }
}
```

**Expected output**

```text
7 9
```

**Step by step**

1. `Gauge` keeps both fields private. The root can’t write `tank.level = 200`, so it can’t break the rule `fits`.
2. The model shows a gauge as the pair `(level, limit)`. In contracts, `self.old.0` is the old level and `self.old.1` the limit.
3. `fill` promises the new pair. That includes the limit, which stays the same.
4. `after_two` gets its answer from three contracts: start at 0, add `first`, add `second`, and never pass the limit.

**What a caller doesn’t know.** Suppose `fill` promised only `self.new.0 ≤ self.old.1`. That is true, and the module still passes. But now the error appears in the root, at `after_two`, because nothing there says that the level rose. When a proof fails in one file, the missing sentence is often in another.

**Keep it small.** Put a type and the functions that need its private fields in one module, and nothing else. If somebody asks whether the level can pass the limit, those are the only lines to read.

**Predict** · Someone replaces the body of `fill` with a loop that adds one unit at a time, and keeps the contract. What has to be proved again?

<details><summary>Show the reasoning</summary>

Only `fill`. The proof of `after_two` uses the contract, which didn’t change. The new loop needs an invariant of its own.

</details>

## Repair a module for its caller
id: quota_module
difficulty: medium
minutes: 18
summary: Fix a quota type in its own file so that a given program can be proved.
concepts: modules, model, contracts as interfaces

A download service gives each user a quota. The program in `src/main.rt` is finished and belongs to a colleague. It takes `first` and then `second` from a quota of `limit` and returns what is left, which is never less than 0. Your part is `src/quota.rt`.

1. `take` should grant as much of `want` as is left, and return that amount. With 9 left and a request for 12, it returns 9 and leaves 0. The present body refuses such a request altogether.
2. The contracts of `take` and `left` are true, but they say too little for the caller. Strengthen both.

For example, `solve(9, 4, 3)` is 2, and `solve(5, 4, 3)` is 0.

A file that begins with `// Given` has to stay as it is. In every other file you may change bodies and contracts and add functions.

### Hints
- Ask what the root has to know after each call. After `take` it needs the new quota. After `left` it needs to know that the result is the quota.
- `take` changes `self`, so its contract speaks about `self.old` and `self.new`. The model makes both plain numbers.
- Subtraction of natural numbers stops at 0: `self.new ≡ self.old - want`. The result is `min want self.old`.
- In the body, `want.min(self.left)` is the amount to grant.

### Starter
```rattle
// Given: the program that uses your module.
mod quota;

use quota::Quota;

#[total]
pub fn solve(limit: u8, first: u8, second: u8) -> u8
    ensures { result ≡ limit - (first + second) }
{
    let mut quota = Quota::new(limit);
    quota.take(first);
    quota.take(second);
    quota.left()
}

//@ src/quota.rt
use std::marker::Model;

#[derive(Drop)]
pub struct Quota {
    left: u8,
}

impl Model for Quota {
    ghost Value = { ℕ };
    ghost Quota = { λ left. left };
}

impl Quota {
    #[total]
    pub fn new(limit: u8) -> Quota
        ensures { result ≡ limit }
    {
        Quota { left: limit }
    }

    // Grants as much as is left, and returns how much that was.
    #[total]
    pub fn take(&mut self, want: u8) -> u8
        ensures { result ≤ want }
    {
        if want <= self.left {
            self.left -= want;
            want
        } else {
            0
        }
    }

    #[total]
    pub fn left(&self) -> u8
        ensures { ⊤ }
    {
        self.left
    }
}
```

### Solution
```rattle
// Given: the program that uses your module.
mod quota;

use quota::Quota;

#[total]
pub fn solve(limit: u8, first: u8, second: u8) -> u8
    ensures { result ≡ limit - (first + second) }
{
    let mut quota = Quota::new(limit);
    quota.take(first);
    quota.take(second);
    quota.left()
}

//@ src/quota.rt
use std::marker::Model;

#[derive(Drop)]
pub struct Quota {
    left: u8,
}

impl Model for Quota {
    ghost Value = { ℕ };
    ghost Quota = { λ left. left };
}

impl Quota {
    #[total]
    pub fn new(limit: u8) -> Quota
        ensures { result ≡ limit }
    {
        Quota { left: limit }
    }

    // Grants as much as is left, and returns how much that was.
    #[total]
    pub fn take(&mut self, want: u8) -> u8
        ensures { (result ≡ min want self.old) × (self.new ≡ self.old - want) }
    {
        let granted = want.min(self.left);
        self.left -= granted;
        granted
    }

    #[total]
    pub fn left(&self) -> u8
        ensures { result ≡ self.now }
    {
        self.left
    }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(limit, first, second):
    return max(0, limit - first - second)

def cases():
    return [dict(zip(['limit', 'first', 'second'], values)) for values in [
        (9, 4, 3),
        (5, 4, 3),
        (0, 0, 0),
        (0, 7, 9),
        (255, 0, 0),
        (255, 255, 1),
        (255, 127, 128),
        (10, 12, 0),
        (10, 0, 12),
        (200, 200, 200),
        (3, 1, 1),
    ]]

def build():
    return Problem(slug="quota_module", title="Repair a module for its caller", difficulty="medium",
                   summary="Fix a quota type in its own file so that a given program can be proved.", params=['limit', 'first', 'second'],
                   reference=reference, functional_cases=cases)
```

### Editorial
The contract of `take` has to describe both the result and what is left. A contract with only the result says nothing about the quota afterwards, so the caller would have to assume the worst.

**Where the error shows.** With the starter, the checker complains about `solve` in the root, although that file is right. Its goal is about `left.result`, a number about which the module promises nothing. Follow such a name back to the call, then to the contract.

**Why `self.old - want` is enough.** In a contract, 5 minus 7 is 0. That is the promise you want when a request is larger than the rest, so no case distinction is needed. The two takes then give `limit - first - second`, and the checker knows that this equals `limit - (first + second)`.

The two methods to change:

```rattle
impl Quota {
    #[total]
    pub fn new(limit: u8) -> Quota
        ensures { result ≡ limit }
    {
        Quota { left: limit }
    }

    // Grants as much as is left, and returns how much that was.
    #[total]
    pub fn take(&mut self, want: u8) -> u8
        ensures { (result ≡ min want self.old) × (self.new ≡ self.old - want) }
    {
        let granted = want.min(self.left);
        self.left -= granted;
        granted
    }

    #[total]
    pub fn left(&self) -> u8
        ensures { result ≡ self.now }
    {
        self.left
    }
}
```

## Build a program in layers
id: crate_layers
minutes: 12
summary: Share one definition between modules, so that each layer promises exactly what the next one needs.
concepts: modules, specs across files, layers

A warehouse puts a check digit on each label. The digits of the code are added up, and the check digit completes the sum to a multiple of ten: 4 + 7 is 11, so 47 gets a 9. A scanner that reads 47 with another check digit knows that something went wrong.

The program has three layers. `digits` does arithmetic, `label` has the type, and the root uses both. The contracts of `digits` and `label` cite two definitions in `specs/Lib.antt`, so both modules mean the same thing by a check digit.

```rattle
mod digits;
mod label;

use label::Label;

#[unconfined]
fn main() {
    let good = Label::print(47);
    println!("{} {}", good.check(), good.is_valid());
    let read = Label::read(47, 8);
    println!("{} {}", read.check(), read.is_valid());
}

//@ src/digits.rt
#[total]
pub fn digit_sum(n: u8) -> u8
    ensures { result ≡ specs.digit_sum n }
{
    n / 100 + n / 10 % 10 + n % 10
}

//@ src/label.rt
use crate::digits::digit_sum;

#[derive(Drop)]
pub struct Label {
    code: u8,
    check: u8,
}

#[total]
fn check_digit(code: u8) -> u8
    ensures { result ≡ specs.check_digit code }
{
    (10 - digit_sum(code) % 10) % 10
}

impl Label {
    #[total]
    pub fn print(code: u8) -> Label
        ensures { result ≡ record { code = code; check = specs.check_digit code } }
    {
        Label { code, check: check_digit(code) }
    }

    #[total]
    pub fn read(code: u8, check: u8) -> Label
        ensures { result ≡ record { code = code; check = check } }
    {
        Label { code, check }
    }

    #[total]
    pub fn check(&self) -> u8
        ensures { result ≡ self.now.check }
    {
        self.check
    }

    #[total]
    pub fn is_valid(&self) -> bool
        ensures { result ≡ eqb self.now.check (specs.check_digit self.now.code) }
    {
        self.check == check_digit(self.code)
    }
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌+◌, ◌-◌, ◌/◌, ◌%◌

abbrev pub digit_sum : ℕ → ℕ
digit_sum n = n / 100 + n / 10 % 10 + n % 10

abbrev pub check_digit : ℕ → ℕ
check_digit code = (10 - digit_sum code % 10) % 10
```

**Expected output**

```text
9 true
8 false
```

**Step by step**

1. `digit_sum` in Rattle and `digit_sum` in AnTT have the same name and different jobs. One runs, the other says what it should compute. The contract connects them.
2. `check_digit` has no `pub`, so it is a detail of `label`. It calls `digit_sum` through `use crate::digits::digit_sum;` and knows only its contract.
3. `Label` has no model here, so its contracts name the fields. `result ≡ record { code = code; check = .. }` gives the whole struct at once.
4. `is_valid` promises a `bool`. `eqb` compares two numbers and gives a `bool`, while `≡` states a claim.

**Read the layers from below.** Each module is proved without the ones above it. The proof of `label` never sees the divisions in `digits`.

| Where | What it adds |
|---|---|
| `specs/Lib.antt` | The meaning, which people have to read and agree on |
| `src/digits.rt` | Code for the sum of digits |
| `src/label.rt` | A type whose check digit is right when printed |
| `src/main.rt` | What the user sees |

**Predict** · A colleague changes `digit_sum` in `src/digits.rt` so that the middle digit counts twice, and changes nothing else. Which file reports an error?

<details><summary>Show the reasoning</summary>

`src/digits.rt`. Its body no longer keeps its contract. `label` isn’t affected, because the contract that it relies on is still the old one. If your colleague changes the definition in `specs/` as well, everything passes, and the program now computes other labels. A proof keeps code and definition together. Whether the definition is the one you want remains your decision.

</details>

## Build an alarm from two modules
id: window_alarm
difficulty: hard
minutes: 30
summary: Write a sliding window and a grader in separate files for a program that is already written.
concepts: modules, model, layers, max

A cooling system looks at the last three temperatures and grades the highest of them: 0 below the limit, 1 at the limit, 2 above it. Before the first readings, the window holds zeros. The root and all definitions are given. Write the two modules.

1. `src/window.rt`: a `Window` remembers three readings. Its model is the list of them, the newest first. `push` moves a new reading in and the oldest one out. `peak` returns the highest.
2. `src/alarm.rt`: `grade` compares a peak with the limit.

The starter’s `Window` remembers only the last reading. Choose the fields yourself, and adjust the model to them. The contracts should cite `specs.recent`, `specs.highest` and `specs.grade`, which are in `specs/Lib.antt`. That file and the two in `proofs/` are complete, so leave them as they are.

For the readings `[3, 9, 2, 7, 1, 1, 7]` and the limit 7, the result is `[0, 2, 2, 2, 1, 1, 1]`. The 9 still counts two readings later.

### Hints
- Start with the contracts. `solve` works once `push` gives `specs.recent x self.old`, `peak` gives `specs.highest self.now` and `grade` gives `specs.grade limit peak`.
- Three bytes are enough, such as `last`, `middle` and `oldest`. The model is `λ last middle oldest. [ last, middle, oldest ]`, with the fields in the order of the struct.
- In `push`, move the old values before you store the new one: first `oldest`, then `middle`, then `last`.
- `a.max(b)` on bytes has a contract with `max`. Two calls give the highest of three.

### Starter
```rattle
// Given: the program that uses your two modules.
mod alarm;
mod window;

use alarm::grade;
use window::Window;

#[total]
pub fn solve(data: &[u8], limit: u8) -> Vec<u8>
    ensures { result ≡ specs.grades limit [ 0, 0, 0 ] data.now }
{
    let mut window = Window::new();
    let mut out = Vec::new();
    for &x in data {
        window.push(x);
        out.push(grade(window.peak(), limit));
    }
    out
}

//@ src/window.rt
use std::marker::Model;

#[derive(Drop)]
pub struct Window {
    last: u8,
}

impl Model for Window {
    ghost Value = { List ℕ };
    ghost Window = { λ last. [ last, 0, 0 ] };
}

impl Window {
    #[total]
    pub fn new() -> Window
        ensures { result ≡ [ 0, 0, 0 ] }
    {
        Window { last: 0 }
    }

    #[total]
    pub fn push(&mut self, x: u8)
        ensures { ⊤ }
    {
        self.last = x;
    }

    #[total]
    pub fn peak(&self) -> u8
        ensures { ⊤ }
    {
        self.last
    }
}

//@ src/alarm.rt
#[total]
pub fn grade(peak: u8, limit: u8) -> u8
    ensures { ⊤ }
{
    if peak > limit { 1 } else { 0 }
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, max
from native.Bool use eqb, ltb
from native.List use take
from std.Bool use cond
from std.List use List, [], ◌∷◌

abbrev pub recent : ℕ → List ℕ → List ℕ
recent x old = take 3 (x ∷ old)

abbrev pub highest : List ℕ → ℕ
highest [] = 0
highest (x ∷ rest) = max x (highest rest)

abbrev pub grade : ℕ → ℕ → ℕ
grade limit peak = cond (ltb peak limit) 0 (cond (eqb peak limit) 1 2)

abbrev pub grades : ℕ → List ℕ → List ℕ → List ℕ
grades limit window [] = []
grades limit window (x ∷ rest) =
  grade limit (highest (recent x window)) ∷ grades limit (recent x window) rest

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌
from std.List use ◌++◌, [], ◌∷◌
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use grades

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-x = λ now. now.out ++ grades now.limit now.window now.x-iterator
      ≡ grades now.limit [ 0, 0, 0 ] now.data.now;
}

//@ proofs/Lib.antt
pub from Rattle.core.specs.Lemmas.Auto use auto
from std.List use append-nil, append_assoc

pub ruleset default_tactic = (auto, append-nil, append_assoc)
```

### Solution
```rattle
// Given: the program that uses your two modules.
mod alarm;
mod window;

use alarm::grade;
use window::Window;

#[total]
pub fn solve(data: &[u8], limit: u8) -> Vec<u8>
    ensures { result ≡ specs.grades limit [ 0, 0, 0 ] data.now }
{
    let mut window = Window::new();
    let mut out = Vec::new();
    for &x in data {
        window.push(x);
        out.push(grade(window.peak(), limit));
    }
    out
}

//@ src/window.rt
use std::marker::Model;

#[derive(Drop)]
pub struct Window {
    last: u8,
    middle: u8,
    oldest: u8,
}

impl Model for Window {
    ghost Value = { List ℕ };
    ghost Window = { λ last middle oldest. [ last, middle, oldest ] };
}

impl Window {
    #[total]
    pub fn new() -> Window
        ensures { result ≡ [ 0, 0, 0 ] }
    {
        Window { last: 0, middle: 0, oldest: 0 }
    }

    #[total]
    pub fn push(&mut self, x: u8)
        ensures { self.new ≡ specs.recent x self.old }
    {
        self.oldest = self.middle;
        self.middle = self.last;
        self.last = x;
    }

    #[total]
    pub fn peak(&self) -> u8
        ensures { result ≡ specs.highest self.now }
    {
        self.last.max(self.middle).max(self.oldest)
    }
}

//@ src/alarm.rt
#[total]
pub fn grade(peak: u8, limit: u8) -> u8
    ensures { result ≡ specs.grade limit peak }
{
    if peak < limit { 0 } else if peak == limit { 1 } else { 2 }
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, max
from native.Bool use eqb, ltb
from native.List use take
from std.Bool use cond
from std.List use List, [], ◌∷◌

abbrev pub recent : ℕ → List ℕ → List ℕ
recent x old = take 3 (x ∷ old)

abbrev pub highest : List ℕ → ℕ
highest [] = 0
highest (x ∷ rest) = max x (highest rest)

abbrev pub grade : ℕ → ℕ → ℕ
grade limit peak = cond (ltb peak limit) 0 (cond (eqb peak limit) 1 2)

abbrev pub grades : ℕ → List ℕ → List ℕ → List ℕ
grades limit window [] = []
grades limit window (x ∷ rest) =
  grade limit (highest (recent x window)) ∷ grades limit (recent x window) rest

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌
from std.List use ◌++◌, [], ◌∷◌
from Rattle.dock.crate.given use solve-given
from Rattle.dock.specs use grades

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-x = λ now. now.out ++ grades now.limit now.window now.x-iterator
      ≡ grades now.limit [ 0, 0, 0 ] now.data.now;
}

//@ proofs/Lib.antt
pub from Rattle.core.specs.Lemmas.Auto use auto
from std.List use append-nil, append_assoc

pub ruleset default_tactic = (auto, append-nil, append_assoc)
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(data, limit):
    out = []
    for i in range(len(data)):
        peak = max(data[max(0, i - 2):i + 1])
        out.append(0 if peak < limit else 1 if peak == limit else 2)
    return out

def cases():
    return [dict(zip(['data', 'limit'], values)) for values in [
        ([3, 9, 2, 7, 1, 1, 7], 7),
        ([], 5),
        ([4], 5),
        ([5], 5),
        ([6], 5),
        ([0, 0, 0, 0], 0),
        ([9, 1, 1, 1], 5),
        ([1, 9, 1, 1, 1], 9),
        ([255, 254, 253, 252, 251], 253),
        ([1, 2, 3, 4, 5, 6], 4),
        ([255] * 256, 254),
        (list(range(256)), 128),
    ]]

def build():
    return Problem(slug="window_alarm", title="Build an alarm from two modules", difficulty="hard",
                   summary="Write a sliding window and a grader in separate files for a program that is already written.", params=['data', 'limit'],
                   reference=reference, functional_cases=cases)
```

### Editorial
The definitions already say everything about the window, so each contract cites one of them. The work is to choose fields and a model for which the bodies keep those contracts.

**Private fields leave you free.** You could keep an array of three bytes and a position that goes around. The model would then put the readings in order, and the root would never notice. That is a good second exercise.

**The order in `push` matters.** If you store `x` first, the next line copies the new value and the old one is lost. The model would show `[x, x, ..]`, while `recent` keeps the old reading in second place. The checker reports it at `push`, where the mistake is.

**The invariant in the root** says that the grades so far, followed by the grades of the readings still to come, are all the grades. It mentions `now.window`, which is a plain list thanks to the model.

The two modules:

```rattle
//@ src/window.rt
use std::marker::Model;

#[derive(Drop)]
pub struct Window {
    last: u8,
    middle: u8,
    oldest: u8,
}

impl Model for Window {
    ghost Value = { List ℕ };
    ghost Window = { λ last middle oldest. [ last, middle, oldest ] };
}

impl Window {
    #[total]
    pub fn new() -> Window
        ensures { result ≡ [ 0, 0, 0 ] }
    {
        Window { last: 0, middle: 0, oldest: 0 }
    }

    #[total]
    pub fn push(&mut self, x: u8)
        ensures { self.new ≡ specs.recent x self.old }
    {
        self.oldest = self.middle;
        self.middle = self.last;
        self.last = x;
    }

    #[total]
    pub fn peak(&self) -> u8
        ensures { result ≡ specs.highest self.now }
    {
        self.last.max(self.middle).max(self.oldest)
    }
}

//@ src/alarm.rt
#[total]
pub fn grade(peak: u8, limit: u8) -> u8
    ensures { result ≡ specs.grade limit peak }
{
    if peak < limit { 0 } else if peak == limit { 1 } else { 2 }
}
```

## Prove how much work a program does
id: cost_budget
minutes: 15
summary: Count expensive steps in a type, and let the checker prove an upper bound for them.
concepts: cost, budget, binary search, lemma

A timer tells you how fast a program ran on one machine, with one input. It varies from run to run. For many programs one kind of step costs the most, such as a read from a disk or a call to a server. You can count those steps, and prove a bound that holds on every machine and for every input.

The idea is a budget. `Shelf` holds sorted data and some coins. The only way to see an item is `look`, which costs one coin and requires that one is left. A search that passes the checker can’t look more often than its coins allow.

```rattle
mod search;
mod shelf;

use search::first_at_least;
use shelf::Shelf;

#[unconfined]
fn main() {
    let loads = [2u8, 6, 6, 9, 14, 20, 31];
    for key in [1u8, 6, 10, 40] {
        let mut shelf = Shelf::new(&loads, 3);
        println!("{}", first_at_least(&mut shelf, key));
    }
}

//@ src/shelf.rt
use std::marker::Model;

#[derive(Drop)]
pub struct Shelf<'a> {
    items: &'a [u8],
    coins: u16,
}

impl<'a> Model for Shelf<'a> {
    ghost Value = { List ℕ × ℕ };
    ghost Shelf = { λ items coins. (items.now, coins) };
}

impl<'a> Shelf<'a> {
    #[total]
    pub fn new(items: &'a [u8], coins: u16) -> Shelf<'a>
        ensures { result ≡ (items.now, coins) }
    {
        Shelf { items, coins }
    }

    #[total]
    pub fn len(&self) -> usize
        ensures { result ≡ length self.now.0 }
    {
        self.items.len()
    }

    #[total]
    pub fn look(&mut self, place: usize) -> u8
        requires room { place < length self.old.0 }
        requires paid { 0 < self.old.1 }
        ensures { self.new ≡ (self.old.0, self.old.1 - 1) }
    {
        self.coins -= 1;
        self.items[place]
    }
}

//@ src/search.rt
use crate::shelf::Shelf;

#[total]
pub fn first_at_least(shelf: &mut Shelf<'_>, key: u8) -> usize
    requires { length shelf.old.0 < specs.reach shelf.old.1 }
    ensures { result ≤ length shelf.old.0 }
{
    let mut left = 0;
    let mut right = shelf.len();
    while left < right {
        let middle = left + (right - left) / 2;
        if shelf.look(middle) < key {
            left = middle + 1;
        } else {
            right = middle;
        }
    }
    left
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌*◌
from Prim.Native.Nat use zero, suc

abbrev pub reach : ℕ → ℕ
reach zero = 1
reach (suc coins) = 2 * reach coins

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌-◌, ◌<◌, ◌≤◌, ◌≡◌, length
from Rattle.dock.crate.given use search-first_at_least-given
from Rattle.dock.specs use reach

abbrev pub search-first_at_least {𝓁} : search-first_at_least-given {𝓁, _}
search-first_at_least = record {
  loop-left = λ now. (now.shelf.old.0 ≡ now.args.shelf.old.0)
      × (now.left ≤ now.right)
      × (now.right ≤ length now.shelf.old.0)
      × (now.right - now.left < reach now.shelf.old.1);
  loop-left-measure = λ now. now.right - now.left;
}

//@ proofs/Lib.antt
from RattleGenerated.Prelude use ℕ, ◌*◌, ◌-◌, ◌<◌, ◌≡◌
from Prim.Native.Nat use zero, suc
from Rattle.dock.specs use reach
from Rattle.core.specs.Lemmas.Auto use auto

pub peel : (coins : ℕ) → 0 < coins → reach coins ≡ 2 * reach (coins - 1)
peel zero some = absurd omega
peel (suc n) some = grind

pub ruleset default_tactic = (auto, peel)
```

**Expected output**

```text
0
1
4
7
```

**Step by step**

1. `Shelf<'a>` borrows the prices, so it has a lifetime. In the model, `items.now` is the list that the reference points to. `items` is private in `shelf`, so `search` has to call `look`. Its clause `paid` asks for a coin, and its `ensures` takes one away.
2. `reach coins` is the number of answers that so many looks can tell apart. Each look doubles it. With 3 coins that is 8.
3. `first_at_least` requires `length .. < reach coins`. Seven items and three coins are fine, because 7 < 8.
4. The invariant says that the open range is smaller than `reach` of the coins that are left. Each pass halves the range and spends one coin, so both sides shrink together.
5. The lemma `peel` rewrites `reach coins` as `2 * reach (coins - 1)` when there is a coin. Without it the checker wouldn’t know how the definition grows.

**In the invariant**, `now.shelf` is a `&mut` variable. Its `.old` is what it points to at that moment, and `now.args.shelf.old` is what it pointed to at the start.

**What you have proved.** At most three looks for seven items, and at most 20 for a million, if you call it with 20 coins. You haven’t proved a number of seconds. Memory, caches and the processor decide that, so measure it as well. The bound tells you that no input can need more looks than you paid for.

**Predict** · You call the search with seven items and only 2 coins. What happens? What if the search looked at the items one after the other, with 3 coins?

<details><summary>Show the reasoning</summary>

Both are rejected before the program runs. In the first case the caller can’t prove `7 < 4`. In the second, `look` needs a coin on every pass, and no invariant can promise one for the fourth.

</details>

## Find a pair within a budget
id: pair_budget
difficulty: hard
minutes: 30
summary: Replace a quadratic search by one whose number of reads is proved to be small.
concepts: cost, budget, two pointers, loop invariant

You get sorted prices and want to know whether two of them, at different places, add up to `target`. Return 1 if so and 0 if not. Each look at a price is a slow request, and the root pays for `2 * length` looks. A shelf of 100 prices gets 200.

The starter tries every pair. For 100 prices that can take 9,900 looks, so the clause `paid` of `look` can’t be proved. Rewrite `has_pair` in `src/pairs.rt`, and give your loop an invariant and a measure in `proofs/Invariants.antt`.

For `[1, 4, 6, 9]` the target 10 gives 1, since 1 + 9 is 10 and 4 + 6 is, too. The target 8 gives 0, because the 4 can’t be used twice. The sum of two bytes may need a `u16`.

The proof covers the number of looks. Whether the answer is right is tested, so think about why your search never skips a pair.

### Hints
- Look at the smallest and the largest price. If the sum is too small, which of the two can’t be part of any pair?
- Keep a range from `left` up to but not including `right`. Each pass looks at both ends and then drops one of them. Stop when fewer than two prices are left: `while right - left > 1`.
- Each pass costs 2 coins and removes one price, so `2 * (now.right - now.left)` coins are enough for the rest. Compare that with `now.shelf.old.1`.
- Replace the entries `loop-i` and `loop-j`, since your function no longer has those loops. The first variable in the loop’s condition names it: `loop-right` and `loop-right-measure`. The invariant also needs that the shelf still holds the same items, `now.left ≤ now.right`, and `now.right ≤ length now.shelf.old.0`.

### Starter
```rattle
// Given: the program that pays for the looks.
mod pairs;
mod shelf;

use pairs::has_pair;
use shelf::Shelf;

#[total]
pub fn solve(sorted: &[u8], target: u8) -> u8
    requires { length sorted.now ≤ 256 }
    ensures { result ≤ 1 }
{
    let coins = 2 * sorted.len() as u16;
    let mut shelf = Shelf::new(sorted, coins);
    if has_pair(&mut shelf, target) { 1 } else { 0 }
}

//@ src/shelf.rt
// Given: a sorted shelf where every look costs one coin.
use std::marker::Model;

#[derive(Drop)]
pub struct Shelf<'a> {
    items: &'a [u8],
    coins: u16,
}

impl<'a> Model for Shelf<'a> {
    ghost Value = { List ℕ × ℕ };
    ghost Shelf = { λ items coins. (items.now, coins) };
}

impl<'a> Shelf<'a> {
    #[total]
    pub fn new(items: &'a [u8], coins: u16) -> Shelf<'a>
        ensures { result ≡ (items.now, coins) }
    {
        Shelf { items, coins }
    }

    #[total]
    pub fn len(&self) -> usize
        ensures { result ≡ length self.now.0 }
    {
        self.items.len()
    }

    #[total]
    pub fn look(&mut self, place: usize) -> u8
        requires room { place < length self.old.0 }
        requires paid { 0 < self.old.1 }
        ensures { self.new ≡ (self.old.0, self.old.1 - 1) }
    {
        self.coins -= 1;
        self.items[place]
    }
}

//@ src/pairs.rt
use crate::shelf::Shelf;

#[total]
pub fn has_pair(shelf: &mut Shelf<'_>, target: u8) -> bool
    requires { 2 * length shelf.old.0 ≤ shelf.old.1 }
{
    for i in 0..shelf.len() {
        for j in 0..i {
            let sum = shelf.look(i) as u16 + shelf.look(j) as u16;
            if sum == target as u16 {
                return true;
            }
        }
    }
    false
}

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌+◌, ◌*◌, ◌-◌, ◌<◌, ◌≤◌, ◌≡◌, length
from Rattle.dock.crate.given use pairs-has_pair-given

abbrev pub pairs-has_pair {𝓁} : pairs-has_pair-given {𝓁, _}
pairs-has_pair = record {
  loop-i = λ now. now.shelf.old.0 ≡ now.args.shelf.old.0;
  loop-j = λ now. now.shelf.old.0 ≡ now.args.shelf.old.0;
}
```

### Solution
```rattle
// Given: the program that pays for the looks.
mod pairs;
mod shelf;

use pairs::has_pair;
use shelf::Shelf;

#[total]
pub fn solve(sorted: &[u8], target: u8) -> u8
    requires { length sorted.now ≤ 256 }
    ensures { result ≤ 1 }
{
    let coins = 2 * sorted.len() as u16;
    let mut shelf = Shelf::new(sorted, coins);
    if has_pair(&mut shelf, target) { 1 } else { 0 }
}

//@ src/shelf.rt
// Given: a sorted shelf where every look costs one coin.
use std::marker::Model;

#[derive(Drop)]
pub struct Shelf<'a> {
    items: &'a [u8],
    coins: u16,
}

impl<'a> Model for Shelf<'a> {
    ghost Value = { List ℕ × ℕ };
    ghost Shelf = { λ items coins. (items.now, coins) };
}

impl<'a> Shelf<'a> {
    #[total]
    pub fn new(items: &'a [u8], coins: u16) -> Shelf<'a>
        ensures { result ≡ (items.now, coins) }
    {
        Shelf { items, coins }
    }

    #[total]
    pub fn len(&self) -> usize
        ensures { result ≡ length self.now.0 }
    {
        self.items.len()
    }

    #[total]
    pub fn look(&mut self, place: usize) -> u8
        requires room { place < length self.old.0 }
        requires paid { 0 < self.old.1 }
        ensures { self.new ≡ (self.old.0, self.old.1 - 1) }
    {
        self.coins -= 1;
        self.items[place]
    }
}

//@ src/pairs.rt
use crate::shelf::Shelf;

#[total]
pub fn has_pair(shelf: &mut Shelf<'_>, target: u8) -> bool
    requires { 2 * length shelf.old.0 ≤ shelf.old.1 }
{
    let mut left = 0;
    let mut right = shelf.len();
    while right - left > 1 {
        let sum = shelf.look(left) as u16 + shelf.look(right - 1) as u16;
        if sum == target as u16 {
            return true;
        }
        if sum < target as u16 {
            left += 1;
        } else {
            right -= 1;
        }
    }
    false
}

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌+◌, ◌*◌, ◌-◌, ◌<◌, ◌≤◌, ◌≡◌, length
from Rattle.dock.crate.given use pairs-has_pair-given

abbrev pub pairs-has_pair {𝓁} : pairs-has_pair-given {𝓁, _}
pairs-has_pair = record {
  loop-right = λ now. (now.shelf.old.0 ≡ now.args.shelf.old.0)
      × (now.left ≤ now.right)
      × (now.right ≤ length now.shelf.old.0)
      × (2 * (now.right - now.left) ≤ now.shelf.old.1);
  loop-right-measure = λ now. now.right - now.left;
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(sorted, target):
    if any(a > b for a, b in zip(sorted, sorted[1:])):
        raise ValueError("the prices have to be sorted")
    seen = set()
    for price in sorted:
        if target - price in seen:
            return 1
        seen.add(price)
    return 0

def cases():
    return [dict(zip(['sorted', 'target'], values)) for values in [
        ([1, 4, 6, 9], 10),
        ([1, 4, 6, 9], 8),
        ([], 0),
        ([5], 10),
        ([5], 5),
        ([5, 5], 10),
        ([0, 0], 0),
        ([1, 2, 3, 4, 100], 7),
        ([1, 50, 51, 52, 53], 103),
        ([200, 250], 194),
        ([0, 255], 255),
        ([1, 2, 4, 8, 16, 32, 64, 128], 192),
        ([1, 2, 4, 8, 16, 32, 64, 128], 193),
        (list(range(0, 256, 2)), 255),
        (list(range(256)), 1),
        ([7] * 256, 15),
    ]]

def build():
    return Problem(slug="pair_budget", title="Find a pair within a budget", difficulty="hard",
                   summary="Replace a quadratic search by one whose number of reads is proved to be small.", params=['sorted', 'target'],
                   reference=reference, functional_cases=cases)
```

### Editorial
**Why no pair is skipped.** Suppose the smallest and the largest price add up to too little. Then the smallest is too small with every other price as well, so you can drop it. If the sum is too large, the same argument drops the largest.

**Why the budget is enough.** Each pass spends two coins and removes one price. At the start `right - left` is the length, and the root pays two coins for each. The invariant `2 * (right - left) ≤ coins` holds again after each pass, because both sides shrink by 2. The loop runs only while two prices are left, so at least 4 coins are there when it looks.

**What the budget caught.** The starter gives the right answers, and tests with short lists would accept it. The contract of `look` turns its cost into an error that names the line.

The search and its invariant:

```rattle
//@ src/pairs.rt
use crate::shelf::Shelf;

#[total]
pub fn has_pair(shelf: &mut Shelf<'_>, target: u8) -> bool
    requires { 2 * length shelf.old.0 ≤ shelf.old.1 }
{
    let mut left = 0;
    let mut right = shelf.len();
    while right - left > 1 {
        let sum = shelf.look(left) as u16 + shelf.look(right - 1) as u16;
        if sum == target as u16 {
            return true;
        }
        if sum < target as u16 {
            left += 1;
        } else {
            right -= 1;
        }
    }
    false
}

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌+◌, ◌*◌, ◌-◌, ◌<◌, ◌≤◌, ◌≡◌, length
from Rattle.dock.crate.given use pairs-has_pair-given

abbrev pub pairs-has_pair {𝓁} : pairs-has_pair-given {𝓁, _}
pairs-has_pair = record {
  loop-right = λ now. (now.shelf.old.0 ≡ now.args.shelf.old.0)
      × (now.left ≤ now.right)
      × (now.right ≤ length now.shelf.old.0)
      × (2 * (now.right - now.left) ≤ now.shelf.old.1);
  loop-right-measure = λ now. now.right - now.left;
}
```

## Limit what a module may do
id: call_limits
minutes: 13
summary: Write down which system calls each module may make, and let the checker enforce the list.
concepts: effects, Allows.antt, system calls, least privilege

A report tool uses a small library for its rules. An update of that library could also read your keys and send them away. In Rust, the signature of a function doesn’t show it. How would you notice?

A program reaches files and networks only through **system calls**, requests to the operating system such as `openat` or `read`. In Rattle, `specs/Allows.antt` lists what each module may do. The checker then proves that no function in it does more, however deep the call is.

| Allowance | The module may |
|---|---|
| `no_more` | Compute, and nothing else |
| `allocations` | Also use the heap, so it can build a `Vec` |
| `calls_named [ "openat", "read" ]` | Also make these system calls |
| `unrestricted` | Do anything |

You know from chapter 19 that a function without `#[unconfined]` does no I/O at all. But one such mark in a later version removes that protection. The list is in one file, and it holds for every function of the module, whatever its marks.

```rattle
mod rules;
mod store;

#[unconfined]
fn main() {
    std::fs::write("in.txt", b"\x07\x02\x09").unwrap();
    println!("{:?}", rules::accepted(&store::load("in.txt"), 5));
}

//@ src/store.rt
#[unconfined]
pub fn load(path: &str) -> Vec<u8> {
    std::fs::read(path).unwrap_or_default()
}

//@ src/rules.rt
pub fn accepted(data: &[u8], limit: u8) -> Vec<u8> {
    data.iter().copied().filter(|&x| x >= limit).collect()
}

//@ specs/Lib.antt
mod specs {𝓁} where
pub mod Allows

//@ specs/Allows.antt
mod Allows {𝓁} where
from Prim.Native.String use String
from RattleDescriptions.Mode {𝓁} use Allowance, allocations, unrestricted
from RattleGenerated.Prelude.Allowed {𝓁} use calls_named
from std.List use List, [], ◌∷◌

abbrev pub allowances : List (String × Allowance)
allowances = [
  ("", unrestricted),
  ("rules", allocations),
  ("store", calls_named [ "openat", "fstat", "read", "close" ]),
]
```

**Expected output**

```text
[7, 9]
```

**Step by step**

1. `store` is the only module that opens files. To read one, Linux needs four calls: `openat`, `fstat`, `read` and `close`.
2. `rules` gets a slice and returns a vector. Its line says `allocations`, so it can’t open a file, use the network or call `println!`.
3. The entry `""` is for the whole crate. For each function the longest path that fits counts, so `rules` and `store` have their own entries.
4. `specs/Lib.antt` needs the line `pub mod Allows`. The first lines of both files have the form shown here.

**What an error looks like.** Mark `accepted` as `#[unconfined]` and let it call `std::fs::read("keys")`. The checker stops with a goal that ends in `-effects`:

`DoesNoOther (..) (rules-accepted-allows ..)`

The left side is what the callee may do, and the right side is what `accepted` may do. No proof will help, because the claim is false. Move the call to `store`, or change the list, where a reviewer will see it.

**Where the limit ends.** The list has the names of calls and not their arguments: `store` may open any file. It also doesn’t cover `main` itself. Contracts for single calls exist (`always io`), and can say which file is read. Their proofs are written by hand and are much longer. The [language reference](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/REFERENCE.md) shows how they start.

**Predict** · You remove `"openat"` from the list of `store`. Does the program fail when it runs?

<details><summary>Show the reasoning</summary>

It never runs. `load` calls `std::fs::read`, which may open a file, and its entry no longer allows that. The checker reports an open goal in `load`.

</details>

## Take the files away from the rules
id: quiet_rules
difficulty: medium
minutes: 22
summary: Move file access out of a module until it keeps its limit.
concepts: effects, Allows.antt, module boundaries, file I/O

A tool filters sensor readings. The first byte of `input` is the limit. The bytes after it are readings. It writes the readings that reach the limit to `output`, in their order, and returns how many there are.

The security team has decided that `rules` may only use the heap. That is written in `specs/Allows.antt`, which you can’t change. The starter’s `rules::export` reads and writes files through `store`, so the checker refuses it.

1. Redesign the modules. `rules` gets bytes and returns bytes. The root connects it with `store`.
2. The starter has a second error: it treats the limit as a reading. Fix it.
3. A missing or empty input gives an empty output and 0. An empty output has to be written, too.

For the bytes `[5, 7, 2, 9]` the output is `[7, 9]`, and the result is 2. If more than 255 readings are kept, return 255. You may rename the functions in both modules.

### Hints
- Read the goals in the error message. Those that end in `-effects` name the two calls that `rules` may not make.
- Give `rules` a function such as `accepted(data: &[u8]) -> Vec<u8>`. In `solve`, load the bytes, pass them on and save the result.
- A function without `#[unconfined]` is enough for `rules`, since it no longer touches files.
- `data.split_first()` gives `Some((&limit, readings))`, or `None` for an empty slice. That also avoids `data[0]` on empty data.

### Starter
```rattle
mod rules;
mod store;

#[unconfined]
pub fn solve(input: &str, output: &str) -> u8 {
    rules::export(input, output)
}

//@ src/store.rt
#[unconfined]
pub fn load(path: &str) -> Vec<u8> {
    std::fs::read(path).unwrap_or_default()
}

#[unconfined]
pub fn save(path: &str, bytes: &[u8]) {
    std::fs::write(path, bytes).unwrap();
}

//@ src/rules.rt
use crate::store;

// The first byte is the limit. Keep the readings that reach it.
#[unconfined]
pub fn export(input: &str, output: &str) -> u8 {
    let data = store::load(input);
    let mut kept: Vec<u8> = Vec::new();
    for &x in &data {
        if x >= data[0] {
            kept.push(x);
        }
    }
    store::save(output, &kept);
    kept.len().min(255) as u8
}

//@ specs/Lib.antt
mod specs {𝓁} where
pub mod Allows

//@ specs/Allows.antt
mod Allows {𝓁} where
from Prim.Native.String use String
from RattleDescriptions.Mode {𝓁} use Allowance, allocations
from RattleGenerated.Prelude.Allowed {𝓁} use calls_named
from std.List use List, [], ◌∷◌

abbrev pub allowances : List (String × Allowance)
allowances = [
  ("", calls_named [ "openat", "fstat", "read", "write", "close" ]),
  ("rules", allocations),
  ("store", calls_named [ "openat", "fstat", "read", "write", "close" ]),
]
```

### Solution
```rattle
mod rules;
mod store;

#[unconfined]
pub fn solve(input: &str, output: &str) -> u8 {
    let data = store::load(input);
    let kept = rules::accepted(&data);
    store::save(output, &kept);
    kept.len().min(255) as u8
}

//@ src/store.rt
#[unconfined]
pub fn load(path: &str) -> Vec<u8> {
    std::fs::read(path).unwrap_or_default()
}

#[unconfined]
pub fn save(path: &str, bytes: &[u8]) {
    std::fs::write(path, bytes).unwrap();
}

//@ src/rules.rt
// The first byte is the limit. Keep the readings that reach it.
pub fn accepted(data: &[u8]) -> Vec<u8> {
    let mut kept = Vec::new();
    if let Some((&limit, readings)) = data.split_first() {
        for &x in readings {
            if x >= limit {
                kept.push(x);
            }
        }
    }
    kept
}

//@ specs/Lib.antt
mod specs {𝓁} where
pub mod Allows

//@ specs/Allows.antt
mod Allows {𝓁} where
from Prim.Native.String use String
from RattleDescriptions.Mode {𝓁} use Allowance, allocations
from RattleGenerated.Prelude.Allowed {𝓁} use calls_named
from std.List use List, [], ◌∷◌

abbrev pub allowances : List (String × Allowance)
allowances = [
  ("", calls_named [ "openat", "fstat", "read", "write", "close" ]),
  ("rules", allocations),
  ("store", calls_named [ "openat", "fstat", "read", "write", "close" ]),
]
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(input):
    data = input or []
    kept = [x for x in data[1:] if x >= data[0]]
    return [min(len(kept), 255), kept]

def cases():
    return [dict(zip(['input'], values)) for values in [
        ([5, 7, 2, 9],),
        (None,),
        ([],),
        ([5],),
        ([0, 0, 1],),
        ([255, 254, 255, 0],),
        ([9, 1, 2, 3],),
        ([3, 3, 3, 2, 3],),
        ([10, 13, 10, 0, 26],),
        ([1] * 256,),
        (list(range(256)),),
    ]]

def build():
    return Problem(slug="quiet_rules", title="Take the files away from the rules", difficulty="medium",
                   summary="Move file access out of a module until it keeps its limit.", params=['input'],
                   reference=reference, functional_cases=cases)
```

### Editorial
The rules now depend only on their argument. The root is the one place where files and rules meet.

**What the limit gives you.** A later version of `rules` may be long and hard to read. It still can’t open a file, print or use the network, as long as the list stays the same. When you review an update, look at `specs/Allows.antt` first.

**A better design, too.** The new function is easier to test, since it needs no files. It could also get a contract, for example that every result reaches the limit. In the old version, each such claim would have to talk about files.

**What is still open.** `store` may write to any path, and nothing proves that the root passes the right one. The tests check that.

The root and the rules:

```rattle
mod rules;
mod store;

#[unconfined]
pub fn solve(input: &str, output: &str) -> u8 {
    let data = store::load(input);
    let kept = rules::accepted(&data);
    store::save(output, &kept);
    kept.len().min(255) as u8
}

//@ src/store.rt
#[unconfined]
pub fn load(path: &str) -> Vec<u8> {
    std::fs::read(path).unwrap_or_default()
}

#[unconfined]
pub fn save(path: &str, bytes: &[u8]) {
    std::fs::write(path, bytes).unwrap();
}

//@ src/rules.rt
// The first byte is the limit. Keep the readings that reach it.
pub fn accepted(data: &[u8]) -> Vec<u8> {
    let mut kept = Vec::new();
    if let Some((&limit, readings)) = data.split_first() {
        for &x in readings {
            if x >= limit {
                kept.push(x);
            }
        }
    }
    kept
}
```

## Put a rule on data behind a lock
id: shared_rule
minutes: 14
summary: Let every thread rely on a fact about shared data, whatever the order of their steps.
concepts: Mutex, type invariant, into_inner, shared state

Two crews load crates from one yard. The numbers are behind a `Mutex`, so only one crew changes them at a time. But which one comes first? With many steps there are very many possible orders, and a proof can’t check them one by one.

So don’t talk about the order. State a rule that holds **whenever the lock is free**. Every crew may rely on it when it takes the lock, and has to restore it before letting go. That is a type invariant, as in chapter 14, on the type inside the `Mutex`.

```rattle
use std::sync::Mutex;

#[derive(Drop)]
struct Yard {
    waiting: u8,
    loaded: u8,
    ghost ten: { waiting + loaded ≡ 10 },
}

impl Yard {
    fn load(&mut self, crates: u8) {
        if crates <= self.waiting {
            self.waiting -= crates;
            self.loaded += crates;
        }
    }
}

fn two_crews(first: u8, second: u8) -> u8
    ensures { result ≡ 10 }
{
    let yard = Mutex::new(Yard { waiting: 10, loaded: 0 });
    std::thread::join(|| yard.lock().load(first), || yard.lock().load(second));
    let Yard { waiting, loaded } = yard.into_inner();
    waiting + loaded
}

#[unconfined]
fn main() {
    println!("{} {}", two_crews(4, 3), two_crews(9, 8));
}
```

**Expected output**

```text
10 10
```

**Step by step**

1. The rule `ten` says that waiting and loaded crates add up to 10. `Mutex::new` puts a `Yard` behind the lock, and creating that yard proves the rule once.
2. `yard.lock()` waits for its turn. `load` gets the yard through the lock, and knows only that the rule holds. How many crates are waiting depends on the other crew.
3. Inside `load` the rule is broken for a moment, after the first of the two changes. Nobody sees that. When `load` returns, it holds again.
4. After `join` both crews are done. `into_inner` takes the yard out of the lock, and the rule comes with it. That proves `result ≡ 10`.

**Why a method?** `load` borrows the whole yard once, and proves the rule when it ends. If a closure writes `guard.waiting -= crates;` and then `guard.loaded += crates;`, each line borrows the yard anew and has to leave the rule intact. The first line alone can’t.

**What the contract leaves open.** Nothing says how many crates were loaded, or that a crew loads any at all. For 9 and 8 crates, the crew that takes the lock first loads its crates, and the other loads none. The result says only what is true in either order.

`two_crews` has no `#[total]`, because a thread may wait for a lock. So the contract holds **if** the function returns.

**Predict** · Someone writes a second method that changes only `waiting`, to correct a counting error. What does the checker say?

<details><summary>Show the reasoning</summary>

The method can’t restore the rule, so its proof fails, although no thread is involved yet. That is the strength of the approach: you check each method alone, without thinking about who else is running.

</details>

## Keep a shared stock complete
id: shared_bank
difficulty: hard
minutes: 30
summary: Find the rule that makes a stock add up after two threads have changed it.
concepts: Mutex, type invariant, ghost trait members, keyed_by

A loading bay starts with `stock` crates. Two crews ship at the same time, each as many as it wants or as are left. `solve` returns the number of shipped crates, and the root is given.

In the lesson the total was always 10. Here it is known only when the program runs, so the rule needs a name for it. A trait can have a **ghost member**, a value that exists only in proofs. `K-Opening.total` is that value for the type `K`. The root needs a type with the total `stock`. `std::marker::Brand` is an empty type made for this. Its `impl` has to name some value, and the `0` there is never used: where `solve` calls `run::<Brand>`, the entry `Brand-Opening` in `proofs/Invariants.antt` gives the real one, `args.stock`. All of this is given.

Three more lines in the starter are new:

| Line | Why it is there |
|---|---|
| `of: PhantomData<K>` | Rust wants each type parameter to appear in a field. This field takes no space. |
| `#[derive_where(Drop)]` | `#[derive(Drop)]` would ask that a `K` can be dropped. No `K` is stored, so this form doesn’t ask. |
| `K: Opening + Send` | `Send` marks types that may go to another thread, as the bank does. |

Work in `src/bank.rt`:

1. `close` promises that waiting and shipped crates add up to the total. Add a second `ghost` field to `Bank` that makes this true.
2. `ship` breaks your rule if a crew wants more than is waiting. Repair its body: move the crates that are there.

`#[keyed_by(Opening)]` allows a rule in `Bank` to mention `K-Opening`. The rule `fits` is needed so that no sum overflows.

For a stock of 9 and crews that want 4 and 30, the result is 9. For 9, 4 and 3 it is 7. The order of the crews makes no difference to this sum.

### Hints
- The new rule says what `close` promises, with `waiting` and `shipped` in place of `result.0` and `result.1`.
- `ghost adds_up: { waiting + shipped ≡ K-Opening.total },`
- In `ship`, compute the number of crates to move first. Then subtract and add that same number.
- `crates.min(self.waiting)` is never more than what is waiting. With both rules, the checker can prove that the addition fits a byte.

### Starter
```rattle
// Given: two crews ship from one bay.
mod bank;

use bank::{Bank, Opening};
use std::marker::Brand;
use std::sync::Mutex;

pub fn solve(stock: u8, first: u8, second: u8) -> u8
    ensures { result ≤ stock }
{
    fn run<K: Opening + Send>(stock: u8, first: u8, second: u8) -> u8
        requires { stock ≡ K-Opening.total }
        ensures { result ≤ stock }
    {
        let bank = Mutex::new(Bank::<K>::open(stock));
        std::thread::join(
            || bank.lock().ship(first),
            || bank.lock().ship(second),
        );
        let (_, shipped) = bank.into_inner().close();
        shipped
    }

    run::<Brand>(stock, first, second)
}

//@ src/bank.rt
use std::marker::{Brand, PhantomData};

// The total isn't known until the program runs, so a trait stands for it.
pub trait Opening {
    ghost total: { ℕ };
}

impl Opening for Brand {
    ghost total = { 0 };
}

#[derive_where(Drop)]
#[keyed_by(Opening)]
pub struct Bank<K: Opening> {
    waiting: u8,
    shipped: u8,
    of: PhantomData<K>,
    ghost fits: { waiting + shipped < 256 },
}

impl<K: Opening> Bank<K> {
    pub fn open(total: u8) -> Bank<K>
        requires { total ≡ K-Opening.total }
    {
        Bank { waiting: total, shipped: 0, of: PhantomData }
    }

    // Ships as many of the crates as are waiting.
    pub fn ship(&mut self, crates: u8) {
        self.waiting = self.waiting.saturating_sub(crates);
        self.shipped = self.shipped.saturating_add(crates);
    }

    // Returns what still waits and what was shipped.
    pub fn close(self) -> (u8, u8)
        ensures { result.0 + result.1 ≡ K-Opening.total }
    {
        (self.waiting, self.shipped)
    }
}

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.given use solve-given

abbrev pub solve {𝓁} : solve-given {𝓁}
solve = record { Brand-Opening = λ args. record { total = args.stock; is-large = tt } }
```

### Solution
```rattle
// Given: two crews ship from one bay.
mod bank;

use bank::{Bank, Opening};
use std::marker::Brand;
use std::sync::Mutex;

pub fn solve(stock: u8, first: u8, second: u8) -> u8
    ensures { result ≤ stock }
{
    fn run<K: Opening + Send>(stock: u8, first: u8, second: u8) -> u8
        requires { stock ≡ K-Opening.total }
        ensures { result ≤ stock }
    {
        let bank = Mutex::new(Bank::<K>::open(stock));
        std::thread::join(
            || bank.lock().ship(first),
            || bank.lock().ship(second),
        );
        let (_, shipped) = bank.into_inner().close();
        shipped
    }

    run::<Brand>(stock, first, second)
}

//@ src/bank.rt
use std::marker::{Brand, PhantomData};

// The total isn't known until the program runs, so a trait stands for it.
pub trait Opening {
    ghost total: { ℕ };
}

impl Opening for Brand {
    ghost total = { 0 };
}

#[derive_where(Drop)]
#[keyed_by(Opening)]
pub struct Bank<K: Opening> {
    waiting: u8,
    shipped: u8,
    of: PhantomData<K>,
    ghost adds_up: { waiting + shipped ≡ K-Opening.total },
    ghost fits: { waiting + shipped < 256 },
}

impl<K: Opening> Bank<K> {
    pub fn open(total: u8) -> Bank<K>
        requires { total ≡ K-Opening.total }
    {
        Bank { waiting: total, shipped: 0, of: PhantomData }
    }

    // Ships as many of the crates as are waiting.
    pub fn ship(&mut self, crates: u8) {
        let moved = crates.min(self.waiting);
        self.waiting -= moved;
        self.shipped += moved;
    }

    // Returns what still waits and what was shipped.
    pub fn close(self) -> (u8, u8)
        ensures { result.0 + result.1 ≡ K-Opening.total }
    {
        (self.waiting, self.shipped)
    }
}

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.given use solve-given

abbrev pub solve {𝓁} : solve-given {𝓁}
solve = record { Brand-Opening = λ args. record { total = args.stock; is-large = tt } }
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(stock, first, second):
    return min(stock, first + second)

def cases():
    return [dict(zip(['stock', 'first', 'second'], values)) for values in [
        (9, 4, 3),
        (9, 4, 30),
        (0, 0, 0),
        (0, 5, 6),
        (255, 255, 255),
        (255, 0, 0),
        (255, 127, 128),
        (10, 10, 0),
        (10, 0, 10),
        (7, 200, 1),
        (100, 60, 60),
    ]]

def build():
    return Problem(slug="shared_bank", title="Keep a shared stock complete", difficulty="hard",
                   summary="Find the rule that makes a stock add up after two threads have changed it.", params=['stock', 'first', 'second'],
                   reference=reference, functional_cases=cases)
```

### Editorial
The rule is the promise of `close`, but it has to hold all the time and not only at the end. That is typical for shared data: ask what is true whenever nobody holds the lock.

**What the proof covers.** No crate gets lost and none appears, whatever the crews do and whoever comes first. In the root, `shipped` is therefore at most `stock`.

**What it doesn’t cover.** A body that ships nothing would keep the rule. The tests check that the crews ship what they can. To prove it, the shared state would have to remember what each crew did. The next lesson shows how.

**Why the trait?** A struct can’t have a rule about a number from outside, and a field `total` could be changed by any method. The ghost member is fixed for the type `Bank<K>`, so all threads mean the same number. It takes no memory.

The type and the method:

```rattle
#[derive_where(Drop)]
#[keyed_by(Opening)]
pub struct Bank<K: Opening> {
    waiting: u8,
    shipped: u8,
    of: PhantomData<K>,
    ghost adds_up: { waiting + shipped ≡ K-Opening.total },
    ghost fits: { waiting + shipped < 256 },
}
```

```rattle
    // Ships as many of the crates as are waiting.
    pub fn ship(&mut self, crates: u8) {
        let moved = crates.min(self.waiting);
        self.waiting -= moved;
        self.shipped += moved;
    }
```

## Count exactly across threads
id: exact_count
minutes: 18
summary: Split a counter in two halves, so that a thread knows what it has added to a shared total.
concepts: Half, ghost state, Mutex, exact result

Two threads each add 1 to a shared total. Afterwards it is 2. Everybody can see that, but the rule from the last lesson can’t say it. While the lock is free the total may be 0, 1 or 2, and all three are fine.

What is missing is a memory of who did what. `std::algebra::Half` provides it. `Half::pair()` makes two halves of one counter. Both always show the same number, and the number changes only when **both halves are together**, in a call such as `advance`, which adds 1 to both.

Give one half to the thread and put the other behind the lock:

| | The thread’s half | The half behind the lock |
|---|---|---|
| Who can reach it | Only this thread | Whoever holds the lock |
| What it tells | How often **I** have added | How often **that thread** has added |

The thread’s half can’t change while the thread isn’t looking. So the thread knows its own number exactly, even when it doesn’t hold the lock. The rule on the shared data then says: the total is the sum of both counters.

Each pair has a name, a number that `Half::pair()` chooses. In a contract, `h.name` is that name and `specs.count h` is the number that the half shows. `specs.IsNew n pair` says that both halves have the name `n` and show 0. As in the last exercise, a trait holds what is known only at run time, here the names of both pairs.

The program is longer than others in this course. Read `src/tally.rt` first.

```rattle
mod tally;

use std::algebra::Half;
use std::marker::Brand;
use std::sync::Mutex;
use tally::{Pair, Tally};

fn visit<K: Pair + Send>(first: (Half, Half), second: (Half, Half)) -> u32
    requires { specs.IsNew K-Pair.first first × specs.IsNew K-Pair.second second }
    ensures { result ≡ 2 }
{
    let (mut mine, held_first) = first;
    let (mut yours, held_second) = second;
    let tally = Mutex::new(Tally::<K>::new(held_first, held_second));
    let (mine, yours) = std::thread::join(
        || { tally.lock().add_first(&mut mine); mine },
        || { tally.lock().add_second(&mut yours); yours },
    );
    tally.into_inner().finish(mine, yours)
}

fn named(first: (Half, Half), second: (Half, Half)) -> u32
    requires { specs.IsNew (first.0).name first × specs.IsNew (second.0).name second }
    ensures { result ≡ 2 }
{
    visit::<Brand>(first, second)
}

fn two_visits() -> u32
    ensures { result ≡ 2 }
{
    named(Half::pair(), Half::pair())
}

#[unconfined]
fn main() {
    println!("{}", two_visits());
}

//@ src/tally.rt
use std::algebra::Half;
use std::marker::{Brand, PhantomData};

pub trait Pair {
    ghost first: { ℕ };
    ghost second: { ℕ };
}

impl Pair for Brand {
    ghost first = { 0 };
    ghost second = { 0 };
}

#[derive_where(Drop)]
#[keyed_by(Pair)]
pub struct Tally<K: Pair> {
    total: u32,
    first: Half,
    second: Half,
    of: PhantomData<K>,
    ghost names: { (first.name ≡ K-Pair.first) × (second.name ≡ K-Pair.second) },
    ghost adds_up: { total ≡ specs.count first + specs.count second },
}

impl<K: Pair> Tally<K> {
    pub fn new(first: Half, second: Half) -> Tally<K>
        requires { (first.name ≡ K-Pair.first) × (second.name ≡ K-Pair.second) }
        requires zero { (specs.count first ≡ 0) × (specs.count second ≡ 0) }
    {
        Tally { total: 0, first, second, of: PhantomData }
    }

    pub fn add_first(&mut self, own: &mut Half)
        requires { own.old.name ≡ K-Pair.first }
        ensures { (own.new.name ≡ own.old.name) × (specs.count own.new ≡ specs.count own.old + 1) }
    {
        own.advance(&mut self.first);
        self.total = self.total.strict_add(1);
    }

    pub fn add_second(&mut self, own: &mut Half)
        requires { own.old.name ≡ K-Pair.second }
        ensures { (own.new.name ≡ own.old.name) × (specs.count own.new ≡ specs.count own.old + 1) }
    {
        own.advance(&mut self.second);
        self.total = self.total.strict_add(1);
    }

    pub fn finish(self, first: Half, second: Half) -> u32
        requires { (first.name ≡ K-Pair.first) × (second.name ≡ K-Pair.second) }
        ensures { result ≡ specs.count first + specs.count second }
    {
        let Tally { total, first: mut one, second: mut two, of: _ } = self;
        let (mut first, mut second) = (first, second);
        first.advance(&mut one);
        second.advance(&mut two);
        total
    }
}

//@ specs/Lib.antt
from Prim.Native.Nat use ℕ
from Rattle.core.specs.Threads.Algebra.Parts use Owned
from std.Path use ◌≡◌
pub from Rattle.core.specs.Threads.Algebra.Halves use count

abbrev pub IsNew : (name : ℕ) → Owned × Owned → Type 0
IsNew name it = (it.0.name ≡ name) × (it.1.name ≡ name) × (count it.0 ≡ 0) × (count it.1 ≡ 0)

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from Rattle.dock.crate.given use named-given

abbrev pub named {𝓁} : named-given {𝓁}
named = record {
  Brand-Pair = λ args. record {
    first = (args.first.0).name; second = (args.second.0).name; is-large = tt;
  };
}
```

**Expected output**

```text
2
```

**Step by step**

1. The rule `adds_up` ties the total to the two halves behind the lock. The rule `names` says to which pairs they belong, since `advance` works only on halves of the same pair.
2. `add_first` needs the caller’s half. It advances both halves of the first pair and adds 1 to the total, so `adds_up` holds again. A thread that has no half can’t add anything. `strict_add` panics if the sum doesn’t fit. A plain `+= 1` would need a proof that it always does.
3. Each closure owns its half while it runs, and gives it back at the end. The contract of `add_first` says that the count rose by 1, so it is 1 now. The other thread can’t affect that.
4. `finish` brings the halves together once more. The contract of `advance` also says that both showed the same number before the call, and `finish` calls it only for that fact. So the total, which no longer changes, is the sum of what the threads know: 1 + 1.
5. `two_visits` creates the pairs and `named` takes them as parameters. That step is needed because `proofs/Invariants.antt` can give the members of `Brand` only from the parameters of the function that calls `visit::<Brand>`.

**What does it cost?** A `Half` is a value for the proof. It has no counter that you could read at run time. What you pay is the longer text.

**When is it worth it?** The simple rule is enough for most shared data: a queue never exceeds its capacity, or a sum stays the same. Use halves when a thread has to know something exact about its own part after others have worked on the same data.

**Predict** · A thread adds 1 to the total under the lock, and its author forgets `own.advance(..)`. What fails?

<details><summary>Show the reasoning</summary>

The method that adds. The total has grown and the two counters haven’t, so `adds_up` doesn’t hold when the method returns.

</details>

**Chapter check** · Two threads share a `Mutex<Yard>` whose rule is `waiting + loaded ≡ 10`. Which statement can you prove from that rule alone, after both have finished?

- The first thread loaded what it wanted
- At most 10 crates are loaded
- Exactly 10 crates are loaded

<details><summary>Check your answer</summary>

At most 10 crates are loaded. The rule fixes the sum and not its parts. For the first statement a thread would need a memory of its own part, such as a `Half`. The third is false as long as crates are waiting.

</details>

## Prove an exact total of two threads
id: exact_visits
difficulty: hard
minutes: 45
summary: Complete a shared tally so that its total is proved to be the sum of what two threads added.
concepts: Half, type invariant, Mutex, loop invariant

Two doors of a museum count visitors with one shared tally. The first door adds 1 for each of `first` visitors, the second for each of `second`. `solve` has to return exactly `first + second`, for every order in which the threads run. The requirement keeps the sum below 256.

The root is given. Three pieces are missing elsewhere:

1. `src/tally.rt`: `Tally` has the rule `names`. Add the rule that connects `total` with both counters.
2. `src/tally.rt`: `add_second` adds to the total and forgets its halves. Compare it with `add_first`.
3. `proofs/Invariants.antt`: each door has a loop. The invariants say that `own` still belongs to the same pair. Add how far it has counted. `now.for-counter` is the number of finished passes, and `count` is already imported. Both functions are generic, so their records take one more argument. Keep those lines and the name `loop-own`.

For `solve(9, 200)` the result is 209.

### Hints
- The checker shows the first function that fails. If the invariants are too weak, that is `work_first`: it can’t prove `specs.count result ≡ times`.
- The rule in `Tally` has the same form as in the lesson: `total ≡ specs.count first + specs.count second`.
- `own.advance(&mut self.second);` moves both halves of the second pair.
- For a `for _ in 0..times` loop, add `× (count now.own ≡ now.for-counter)` to the invariant. After the last pass the counter is `times`.

### Starter
```rattle
// Given: two threads count visits.
mod tally;

use std::algebra::Half;
use std::marker::Brand;
use std::sync::Mutex;
use tally::{Pair, Tally};

pub fn solve(first: u8, second: u8) -> u8
    requires { first + second < 256 }
    ensures { result ≡ first + second }
{
    fn work_first<K: Pair>(tally: &Mutex<Tally<K>>, mut own: Half, times: u8) -> Half
        requires { (own.name ≡ K-Pair.first) × (specs.count own ≡ 0) }
        ensures { (result.name ≡ own.name) × (specs.count result ≡ times) }
    {
        for _ in 0..times {
            tally.lock().add_first(&mut own);
        }
        own
    }
    fn work_second<K: Pair>(tally: &Mutex<Tally<K>>, mut own: Half, times: u8) -> Half
        requires { (own.name ≡ K-Pair.second) × (specs.count own ≡ 0) }
        ensures { (result.name ≡ own.name) × (specs.count result ≡ times) }
    {
        for _ in 0..times {
            tally.lock().add_second(&mut own);
        }
        own
    }
    fn run<K: Pair + Send>(a: (Half, Half), b: (Half, Half), first: u8, second: u8) -> u32
        requires { specs.IsNew K-Pair.first a × specs.IsNew K-Pair.second b }
        ensures { result ≡ first + second }
    {
        let (mine, held_a) = a;
        let (yours, held_b) = b;
        let tally = Mutex::new(Tally::<K>::new(held_a, held_b));
        let (mine, yours) = std::thread::join(
            || work_first(&tally, mine, first),
            || work_second(&tally, yours, second),
        );
        tally.into_inner().finish(mine, yours)
    }
    fn named(a: (Half, Half), b: (Half, Half), first: u8, second: u8) -> u32
        requires { specs.IsNew (a.0).name a × specs.IsNew (b.0).name b }
        ensures { result ≡ first + second }
    {
        run::<Brand>(a, b, first, second)
    }
    named(Half::pair(), Half::pair(), first, second) as u8
}

//@ src/tally.rt
use std::algebra::Half;
use std::marker::{Brand, PhantomData};

pub trait Pair {
    ghost first: { ℕ };
    ghost second: { ℕ };
}

impl Pair for Brand {
    ghost first = { 0 };
    ghost second = { 0 };
}

#[derive_where(Drop)]
#[keyed_by(Pair)]
pub struct Tally<K: Pair> {
    total: u32,
    first: Half,
    second: Half,
    of: PhantomData<K>,
    ghost names: { (first.name ≡ K-Pair.first) × (second.name ≡ K-Pair.second) },
}

impl<K: Pair> Tally<K> {
    pub fn new(first: Half, second: Half) -> Tally<K>
        requires { (first.name ≡ K-Pair.first) × (second.name ≡ K-Pair.second) }
        requires zero { (specs.count first ≡ 0) × (specs.count second ≡ 0) }
    {
        Tally { total: 0, first, second, of: PhantomData }
    }

    pub fn add_first(&mut self, own: &mut Half)
        requires { own.old.name ≡ K-Pair.first }
        ensures { (own.new.name ≡ own.old.name) × (specs.count own.new ≡ specs.count own.old + 1) }
    {
        own.advance(&mut self.first);
        self.total = self.total.strict_add(1);
    }

    pub fn add_second(&mut self, own: &mut Half)
        requires { own.old.name ≡ K-Pair.second }
        ensures { (own.new.name ≡ own.old.name) × (specs.count own.new ≡ specs.count own.old + 1) }
    {
        self.total = self.total.strict_add(1);
    }

    pub fn finish(self, first: Half, second: Half) -> u32
        requires { (first.name ≡ K-Pair.first) × (second.name ≡ K-Pair.second) }
        ensures { result ≡ specs.count first + specs.count second }
    {
        let Tally { total, first: mut one, second: mut two, of: _ } = self;
        let (mut first, mut second) = (first, second);
        first.advance(&mut one);
        second.advance(&mut two);
        total
    }
}

//@ specs/Lib.antt
from Prim.Native.Nat use ℕ
from Rattle.core.specs.Threads.Algebra.Parts use Owned
from std.Path use ◌≡◌
pub from Rattle.core.specs.Threads.Algebra.Halves use count

abbrev pub IsNew : (name : ℕ) → Owned × Owned → Type 0
IsNew name it = (it.0.name ≡ name) × (it.1.name ≡ name) × (count it.0 ≡ 0) × (count it.1 ≡ 0)

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌
from Rattle.dock.crate.given use solve-block-1-named-given, solve-block-1-work_first-given, solve-block-1-work_second-given
from Rattle.dock.specs use count

abbrev pub solve-block-1-work_first {𝓁} : (generics : _) → solve-block-1-work_first-given {𝓁, _} generics
solve-block-1-work_first _ = record {
  loop-own = λ now. now.own.name ≡ now.args.own.name;
}

abbrev pub solve-block-1-work_second {𝓁} : (generics : _) → solve-block-1-work_second-given {𝓁, _} generics
solve-block-1-work_second _ = record {
  loop-own = λ now. now.own.name ≡ now.args.own.name;
}

abbrev pub solve-block-1-named {𝓁} : solve-block-1-named-given {𝓁}
solve-block-1-named = record {
  Brand-Pair = λ args. record {
    first = (args.a.0).name; second = (args.b.0).name; is-large = tt;
  };
}
```

### Solution
```rattle
// Given: two threads count visits.
mod tally;

use std::algebra::Half;
use std::marker::Brand;
use std::sync::Mutex;
use tally::{Pair, Tally};

pub fn solve(first: u8, second: u8) -> u8
    requires { first + second < 256 }
    ensures { result ≡ first + second }
{
    fn work_first<K: Pair>(tally: &Mutex<Tally<K>>, mut own: Half, times: u8) -> Half
        requires { (own.name ≡ K-Pair.first) × (specs.count own ≡ 0) }
        ensures { (result.name ≡ own.name) × (specs.count result ≡ times) }
    {
        for _ in 0..times {
            tally.lock().add_first(&mut own);
        }
        own
    }
    fn work_second<K: Pair>(tally: &Mutex<Tally<K>>, mut own: Half, times: u8) -> Half
        requires { (own.name ≡ K-Pair.second) × (specs.count own ≡ 0) }
        ensures { (result.name ≡ own.name) × (specs.count result ≡ times) }
    {
        for _ in 0..times {
            tally.lock().add_second(&mut own);
        }
        own
    }
    fn run<K: Pair + Send>(a: (Half, Half), b: (Half, Half), first: u8, second: u8) -> u32
        requires { specs.IsNew K-Pair.first a × specs.IsNew K-Pair.second b }
        ensures { result ≡ first + second }
    {
        let (mine, held_a) = a;
        let (yours, held_b) = b;
        let tally = Mutex::new(Tally::<K>::new(held_a, held_b));
        let (mine, yours) = std::thread::join(
            || work_first(&tally, mine, first),
            || work_second(&tally, yours, second),
        );
        tally.into_inner().finish(mine, yours)
    }
    fn named(a: (Half, Half), b: (Half, Half), first: u8, second: u8) -> u32
        requires { specs.IsNew (a.0).name a × specs.IsNew (b.0).name b }
        ensures { result ≡ first + second }
    {
        run::<Brand>(a, b, first, second)
    }
    named(Half::pair(), Half::pair(), first, second) as u8
}

//@ src/tally.rt
use std::algebra::Half;
use std::marker::{Brand, PhantomData};

pub trait Pair {
    ghost first: { ℕ };
    ghost second: { ℕ };
}

impl Pair for Brand {
    ghost first = { 0 };
    ghost second = { 0 };
}

#[derive_where(Drop)]
#[keyed_by(Pair)]
pub struct Tally<K: Pair> {
    total: u32,
    first: Half,
    second: Half,
    of: PhantomData<K>,
    ghost names: { (first.name ≡ K-Pair.first) × (second.name ≡ K-Pair.second) },
    ghost adds_up: { total ≡ specs.count first + specs.count second },
}

impl<K: Pair> Tally<K> {
    pub fn new(first: Half, second: Half) -> Tally<K>
        requires { (first.name ≡ K-Pair.first) × (second.name ≡ K-Pair.second) }
        requires zero { (specs.count first ≡ 0) × (specs.count second ≡ 0) }
    {
        Tally { total: 0, first, second, of: PhantomData }
    }

    pub fn add_first(&mut self, own: &mut Half)
        requires { own.old.name ≡ K-Pair.first }
        ensures { (own.new.name ≡ own.old.name) × (specs.count own.new ≡ specs.count own.old + 1) }
    {
        own.advance(&mut self.first);
        self.total = self.total.strict_add(1);
    }

    pub fn add_second(&mut self, own: &mut Half)
        requires { own.old.name ≡ K-Pair.second }
        ensures { (own.new.name ≡ own.old.name) × (specs.count own.new ≡ specs.count own.old + 1) }
    {
        own.advance(&mut self.second);
        self.total = self.total.strict_add(1);
    }

    pub fn finish(self, first: Half, second: Half) -> u32
        requires { (first.name ≡ K-Pair.first) × (second.name ≡ K-Pair.second) }
        ensures { result ≡ specs.count first + specs.count second }
    {
        let Tally { total, first: mut one, second: mut two, of: _ } = self;
        let (mut first, mut second) = (first, second);
        first.advance(&mut one);
        second.advance(&mut two);
        total
    }
}

//@ specs/Lib.antt
from Prim.Native.Nat use ℕ
from Rattle.core.specs.Threads.Algebra.Parts use Owned
from std.Path use ◌≡◌
pub from Rattle.core.specs.Threads.Algebra.Halves use count

abbrev pub IsNew : (name : ℕ) → Owned × Owned → Type 0
IsNew name it = (it.0.name ≡ name) × (it.1.name ≡ name) × (count it.0 ≡ 0) × (count it.1 ≡ 0)

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌
from Rattle.dock.crate.given use solve-block-1-named-given, solve-block-1-work_first-given, solve-block-1-work_second-given
from Rattle.dock.specs use count

abbrev pub solve-block-1-work_first {𝓁} : (generics : _) → solve-block-1-work_first-given {𝓁, _} generics
solve-block-1-work_first _ = record {
  loop-own = λ now. (now.own.name ≡ now.args.own.name) × (count now.own ≡ now.for-counter);
}

abbrev pub solve-block-1-work_second {𝓁} : (generics : _) → solve-block-1-work_second-given {𝓁, _} generics
solve-block-1-work_second _ = record {
  loop-own = λ now. (now.own.name ≡ now.args.own.name) × (count now.own ≡ now.for-counter);
}

abbrev pub solve-block-1-named {𝓁} : solve-block-1-named-given {𝓁}
solve-block-1-named = record {
  Brand-Pair = λ args. record {
    first = (args.a.0).name; second = (args.b.0).name; is-large = tt;
  };
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(first, second):
    if first + second > 255:
        raise ValueError("first + second must be below 256")
    return first + second

def cases():
    return [dict(zip(['first', 'second'], values)) for values in [
        (9, 200),
        (0, 0),
        (0, 5),
        (5, 0),
        (1, 1),
        (255, 0),
        (0, 255),
        (127, 128),
        (100, 100),
    ]]

def build():
    return Problem(slug="exact_visits", title="Prove an exact total of two threads", difficulty="hard",
                   summary="Complete a shared tally so that its total is proved to be the sum of what two threads added.", params=['first', 'second'],
                   reference=reference, functional_cases=cases)
```

### Editorial
`finish` combines three facts. Each door knows its own count, which the loop invariant gives. The rule knows the total as a sum of the counts behind the lock. And two halves of a pair show the same number.

**Read the proof from the end.** `solve` needs `first + second`. `finish` gives the sum of the counts of both returned halves. `work_first` and `work_second` give those counts. Each step uses one contract, and no step mentions the order of the threads.

**The overflow.** `strict_add` panics if the total doesn’t fit into 32 bits. The contract holds if the function returns, so nothing has to be proved about that here. In a function that must not panic, you would need a bound for both counters.

**Larger uses.** The tally could be a map, and the counters could be lists of what each thread has sent. With `std::algebra::Element` you can define such shared facts yourself, and `Half` is one use of it. The pattern is the same: one part with the thread, one behind the lock, and a rule that connects them.

The type and the two invariants:

```rattle
#[derive_where(Drop)]
#[keyed_by(Pair)]
pub struct Tally<K: Pair> {
    total: u32,
    first: Half,
    second: Half,
    of: PhantomData<K>,
    ghost names: { (first.name ≡ K-Pair.first) × (second.name ≡ K-Pair.second) },
    ghost adds_up: { total ≡ specs.count first + specs.count second },
}
```

```rattle
abbrev pub solve-block-1-work_first {𝓁} : (generics : _) → solve-block-1-work_first-given {𝓁, _} generics
solve-block-1-work_first _ = record {
  loop-own = λ now. (now.own.name ≡ now.args.own.name) × (count now.own ≡ now.for-counter);
}

abbrev pub solve-block-1-work_second {𝓁} : (generics : _) → solve-block-1-work_second-given {𝓁, _} generics
solve-block-1-work_second _ = record {
  loop-own = λ now. (now.own.name ≡ now.args.own.name) × (count now.own ≡ now.for-counter);
}
```

# 28 · Capstone · A parallel log search tool
Prove a line search, then use one in a tool with files and two threads.

## Search a log one line at a time
id: line_match
minutes: 10
summary: Define line boundaries and match literal byte strings.
concepts: windows, any, byte slices, LF

An operator wants every log line containing a device ID. Treat the input as bytes so a damaged character elsewhere cannot hide a match. Searches are case-sensitive. Only LF separates lines.

**1. Check the query.** An empty query produces an empty report. Check this before `windows` because a zero-sized window panics.

**2. Slide a window along each line.** To find `AB` in `AABAB`, examine `AA` then `AB`. Stop at that first hit. `line.windows(query.len()).any(|w| w == query)` does exactly this. A query longer than the line yields no windows.

**3. Emit a line once.** Copy the whole matching line and append byte 10, even if the source ended without a newline. Keep repeated lines in their original positions.

```rattle
#[unconfined]
fn main() {
    let data = b"A\nB\nABAB\nAB";
    let query: &[u8] = b"AB";
    let mut report = Vec::new();
    if !query.is_empty() {
        for line in data.split(|&b| b == 10) {
            if line.windows(query.len()).any(|w| w == query) {
                report.extend_from_slice(line);
                report.push(10);
            }
        }
    }
    println!("{:?}", report);
}
```

**Expected output**

```text
[65, 66, 65, 66, 10, 65, 66, 10]
```

**Step by step**

1. Read the four rows A, B, ABAB and AB. The first two rows are each shorter than the two-byte query.
2. The third row contains two matches. The first one is enough for `any`, so the whole row is emitted exactly once.
3. Copy the final AB and append its missing line feed. In the printout 65 is A, 66 is B and 10 ends each result.

**Prove it next.** The exercise builds this search from two small functions: does the query stand at this position, and is there such a position in the line? Both loops count positions, so each has an invariant about the part of the line that is left, and a measure. In a measure a slice has no `.now`: write `length now.line`, while the invariant says `now.line.now`. The outer loop reads one byte at a time and collects the current line. Its invariant looks ahead: the report so far, followed by the report for the rest, is the whole report. The definition for the rest therefore carries the unfinished line as an argument.

**Read the bytes.** Searching for `AB` in `A\nB\nABAB\nAB` cannot match across the first two lines. The report is `ABAB\nAB\n`. Check the bytes `[65,66,65,66,10,65,66,10]`.

**Predict** · Change the query to `B`. How many lines does the report contain? How many times does `B` occur in those lines?

<details><summary>Show the reasoning</summary>

The report contains three lines, `B`, `ABAB` and `AB`. They contain four occurrences in total. The call to `any` makes one decision per line.

</details>

## Select matching lines
id: search_rows
difficulty: hard
minutes: 50
summary: Prove the search at the heart of the capstone, from a single match to the whole report.
concepts: helper contracts, loop invariants, measure, specification

Return every line of `data` that contains `query`, each followed by a line feed (10). Lines are separated by line feeds. Keep their order and repeated lines, and return each line once however often it matches. An empty query matches nothing. For `[65, 65, 10, 65]` and the query `[65]` the answer is `[65, 65, 10, 65, 10]`.

Read `specs/Lib.antt` from the top. Each definition uses the one before it:

| Definition | Meaning |
|---|---|
| `starts query line` | `line` begins with `query` |
| `contains query line` | `query` occurs somewhere in `line` |
| `kept query line` | the line with its line feed if it matches, and nothing otherwise |
| `lines query line rest` | the report for `rest` when `line` holds the bytes read since the last line feed |
| `matching query data` | the whole report |

The helper `starts` is finished and proved. The helper `contains` looks only at the beginning of a line.

1. Repair `contains`: look at every position. Write its invariant and its measure.
2. Write the invariant of the main loop.

### Hints
- `rest = rest.split_at(1).1;` drops the first byte. Loop while `rest` is not empty, and return `true` at the first position where `starts` succeeds.
- For `contains`, the answer for `now.rest.now` is the answer for the whole line. As long as you go on, there was no match before.
- A measure sees a reference as the thing it points to. Write `length now.rest`, without `.now`.
- The name of a loop field comes from the loop: `loop-rest` and `loop-rest-measure` for a `while` on `rest`, `loop-x` for a `for` over `x`.
- In the main loop, `line` is an argument of `lines`: the answer so far, followed by `lines now.query.now now.line now.x-iterator`, is the whole report.

### Starter
```rattle
#[total]
pub fn solve(data: &[u8], query: &[u8]) -> Vec<u8>
    ensures { result ≡ specs.matching query.now data.now }
{
    #[total]
    fn starts(line: &[u8], query: &[u8]) -> bool
        ensures { result ≡ specs.starts query.now line.now }
    {
        let mut rest = line;
        for &q in query {
            match rest.split_first() {
                Some((&x, tail)) => {
                    if x != q {
                        return false;
                    }
                    rest = tail;
                }
                None => return false,
            }
        }
        true
    }

    #[total]
    fn contains(line: &[u8], query: &[u8]) -> bool
        ensures { result ≡ specs.contains query.now line.now }
    {
        starts(line, query)
    }

    let mut out = Vec::new();
    if query.is_empty() {
        return out;
    }
    let mut line = Vec::new();
    for &x in data {
        if x == 10 {
            if contains(&line, query) {
                out.extend_from_slice(&line);
                out.push(10);
            }
            line = Vec::new();
        } else {
            line.push(x);
        }
    }
    if contains(&line, query) {
        out.extend_from_slice(&line);
        out.push(10);
    }
    out
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ
from native.Bool use eqb
from std.Bool use Bool, cond, false, true
from std.List use List, [], ◌∷◌, ◌++◌

abbrev pub starts : List ℕ → List ℕ → Bool
starts [] line = true
starts (q ∷ query) [] = false
starts (q ∷ query) (x ∷ line) = cond (eqb x q) (starts query line) false

abbrev pub contains : List ℕ → List ℕ → Bool
contains query [] = false
contains query (x ∷ line) = cond (starts query (x ∷ line)) true (contains query line)

abbrev pub kept : List ℕ → List ℕ → List ℕ
kept query line = cond (contains query line) (line ++ (10 ∷ [])) []

abbrev pub lines : List ℕ → List ℕ → List ℕ → List ℕ
lines query line [] = kept query line
lines query line (x ∷ rest) =
  cond (eqb x 10) (kept query line ++ lines query [] rest) (lines query (line ++ (x ∷ [])) rest)

abbrev pub matching : List ℕ → List ℕ → List ℕ
matching [] text = []
matching (q ∷ query) text = lines (q ∷ query) [] text

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌
from native.List use length
from std.List use [], ◌++◌
from Rattle.dock.crate.given use solve-given, solve-block-1-starts-given, solve-block-1-contains-given
from Rattle.dock.specs use starts, contains, lines, matching

abbrev pub solve-block-1-starts {𝓁} : solve-block-1-starts-given {𝓁, _}
solve-block-1-starts = record {
  loop-q = λ now. starts now.q-iterator now.rest.now ≡ starts now.query.now now.line.now;
}

-- When contains has its loop, remove the two dashes in front of each line
-- abbrev pub solve-block-1-contains {𝓁} : solve-block-1-contains-given {𝓁, _}
-- solve-block-1-contains = record {
--   loop-rest = λ now. ?;
--   loop-rest-measure = λ now. ?;
-- }

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-x = λ now. now.data ≡ now.data;
}

//@ proofs/Lib.antt
pub from Rattle.core.specs.Lemmas.Auto use auto
from std.List use append-nil, append_assoc

pub ruleset default_tactic = (auto, append-nil, append_assoc)
```

### Solution
```rattle
#[total]
pub fn solve(data: &[u8], query: &[u8]) -> Vec<u8>
    ensures { result ≡ specs.matching query.now data.now }
{
    #[total]
    fn starts(line: &[u8], query: &[u8]) -> bool
        ensures { result ≡ specs.starts query.now line.now }
    {
        let mut rest = line;
        for &q in query {
            match rest.split_first() {
                Some((&x, tail)) => {
                    if x != q {
                        return false;
                    }
                    rest = tail;
                }
                None => return false,
            }
        }
        true
    }

    #[total]
    fn contains(line: &[u8], query: &[u8]) -> bool
        ensures { result ≡ specs.contains query.now line.now }
    {
        let mut rest = line;
        while rest.len() > 0 {
            if starts(rest, query) {
                return true;
            }
            rest = rest.split_at(1).1;
        }
        false
    }

    let mut out = Vec::new();
    if query.is_empty() {
        return out;
    }
    let mut line = Vec::new();
    for &x in data {
        if x == 10 {
            if contains(&line, query) {
                out.extend_from_slice(&line);
                out.push(10);
            }
            line = Vec::new();
        } else {
            line.push(x);
        }
    }
    if contains(&line, query) {
        out.extend_from_slice(&line);
        out.push(10);
    }
    out
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ
from native.Bool use eqb
from std.Bool use Bool, cond, false, true
from std.List use List, [], ◌∷◌, ◌++◌

abbrev pub starts : List ℕ → List ℕ → Bool
starts [] line = true
starts (q ∷ query) [] = false
starts (q ∷ query) (x ∷ line) = cond (eqb x q) (starts query line) false

abbrev pub contains : List ℕ → List ℕ → Bool
contains query [] = false
contains query (x ∷ line) = cond (starts query (x ∷ line)) true (contains query line)

abbrev pub kept : List ℕ → List ℕ → List ℕ
kept query line = cond (contains query line) (line ++ (10 ∷ [])) []

abbrev pub lines : List ℕ → List ℕ → List ℕ → List ℕ
lines query line [] = kept query line
lines query line (x ∷ rest) =
  cond (eqb x 10) (kept query line ++ lines query [] rest) (lines query (line ++ (x ∷ [])) rest)

abbrev pub matching : List ℕ → List ℕ → List ℕ
matching [] text = []
matching (q ∷ query) text = lines (q ∷ query) [] text

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌
from native.List use length
from std.List use [], ◌++◌
from Rattle.dock.crate.given use solve-given, solve-block-1-starts-given, solve-block-1-contains-given
from Rattle.dock.specs use starts, contains, lines, matching

abbrev pub solve-block-1-starts {𝓁} : solve-block-1-starts-given {𝓁, _}
solve-block-1-starts = record {
  loop-q = λ now. starts now.q-iterator now.rest.now ≡ starts now.query.now now.line.now;
}

abbrev pub solve-block-1-contains {𝓁} : solve-block-1-contains-given {𝓁, _}
solve-block-1-contains = record {
  loop-rest = λ now. contains now.query.now now.rest.now ≡ contains now.query.now now.line.now;
  loop-rest-measure = λ now. length now.rest;
}

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-x = λ now. now.out ++ lines now.query.now now.line now.x-iterator ≡ matching now.query.now now.data.now;
}

//@ proofs/Lib.antt
pub from Rattle.core.specs.Lemmas.Auto use auto
from std.List use append-nil, append_assoc

pub ruleset default_tactic = (auto, append-nil, append_assoc)
```

### Files
```python file=problem.py
def select(data, query):
    return [row for row in data.split(b'\n') if query and query in row]

from gymkit.spec import Problem

def reference(data, query):
    return list(b''.join(row + b'\n' for row in select(bytes(data), bytes(query))))

def cases():
    return [dict(zip(['data', 'query'], values)) for values in [
        ([65, 10, 66, 10, 65, 66, 65, 66, 10, 65, 66], [65, 66]),
        ([], [88]),
        ([65, 10, 65, 10], []),
        ([97, 10, 65, 10, 65], [65]),
        ([97, 98, 99], [98, 99, 100, 101]),
        ([255, 97, 10, 255, 97], [255]),
        ([65, 66, 10, 66, 65], [66, 10, 66]),
        ([65, 66, 10, 10, 67, 10, 66, 10, 65, 66], [66]),
    ]]

def build():
    return Problem(slug="search_rows", title="Select matching lines", difficulty="hard",
                   summary="Prove the search at the heart of the capstone, from a single match to the whole report.", params=['data', 'query'],
                   reference=reference, functional_cases=cases)
```

### Editorial
Three functions, three contracts. The main loop knows only what `contains` promises, and `contains` knows only what `starts` promises. You could replace either body with a faster one, such as a search that skips ahead, and the other two proofs would stand.

The definitions are the slow and obvious way to search: try each position. That is a good specification for a clever program too.

The query may contain a line feed. The definition answers what happens then: a line never holds one, so nothing matches. No test has to guess it.

The last exercise puts this search into a tool with files and two threads. That program is tested, not proved, and it searches with `windows` and `any`. The part where a mistake is easiest to miss is the one you have just proved.

```rattle
#[total]
pub fn solve(data: &[u8], query: &[u8]) -> Vec<u8>
    ensures { result ≡ specs.matching query.now data.now }
{
    #[total]
    fn starts(line: &[u8], query: &[u8]) -> bool
        ensures { result ≡ specs.starts query.now line.now }
    {
        let mut rest = line;
        for &q in query {
            match rest.split_first() {
                Some((&x, tail)) => {
                    if x != q {
                        return false;
                    }
                    rest = tail;
                }
                None => return false,
            }
        }
        true
    }

    #[total]
    fn contains(line: &[u8], query: &[u8]) -> bool
        ensures { result ≡ specs.contains query.now line.now }
    {
        let mut rest = line;
        while rest.len() > 0 {
            if starts(rest, query) {
                return true;
            }
            rest = rest.split_at(1).1;
        }
        false
    }

    let mut out = Vec::new();
    if query.is_empty() {
        return out;
    }
    let mut line = Vec::new();
    for &x in data {
        if x == 10 {
            if contains(&line, query) {
                out.extend_from_slice(&line);
                out.push(10);
            }
            line = Vec::new();
        } else {
            line.push(x);
        }
    }
    if contains(&line, query) {
        out.extend_from_slice(&line);
        out.push(10);
    }
    out
}

//@ specs/Lib.antt
from RattleGenerated.Prelude use ℕ
from native.Bool use eqb
from std.Bool use Bool, cond, false, true
from std.List use List, [], ◌∷◌, ◌++◌

abbrev pub starts : List ℕ → List ℕ → Bool
starts [] line = true
starts (q ∷ query) [] = false
starts (q ∷ query) (x ∷ line) = cond (eqb x q) (starts query line) false

abbrev pub contains : List ℕ → List ℕ → Bool
contains query [] = false
contains query (x ∷ line) = cond (starts query (x ∷ line)) true (contains query line)

abbrev pub kept : List ℕ → List ℕ → List ℕ
kept query line = cond (contains query line) (line ++ (10 ∷ [])) []

abbrev pub lines : List ℕ → List ℕ → List ℕ → List ℕ
lines query line [] = kept query line
lines query line (x ∷ rest) =
  cond (eqb x 10) (kept query line ++ lines query [] rest) (lines query (line ++ (x ∷ [])) rest)

abbrev pub matching : List ℕ → List ℕ → List ℕ
matching [] text = []
matching (q ∷ query) text = lines (q ∷ query) [] text

//@ proofs/Invariants.antt
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where
from RattleGenerated.Prelude use ◌≡◌
from native.List use length
from std.List use [], ◌++◌
from Rattle.dock.crate.given use solve-given, solve-block-1-starts-given, solve-block-1-contains-given
from Rattle.dock.specs use starts, contains, lines, matching

abbrev pub solve-block-1-starts {𝓁} : solve-block-1-starts-given {𝓁, _}
solve-block-1-starts = record {
  loop-q = λ now. starts now.q-iterator now.rest.now ≡ starts now.query.now now.line.now;
}

abbrev pub solve-block-1-contains {𝓁} : solve-block-1-contains-given {𝓁, _}
solve-block-1-contains = record {
  loop-rest = λ now. contains now.query.now now.rest.now ≡ contains now.query.now now.line.now;
  loop-rest-measure = λ now. length now.rest;
}

abbrev pub solve {𝓁} : solve-given {𝓁, _}
solve = record {
  loop-x = λ now. now.out ++ lines now.query.now now.line now.x-iterator ≡ matching now.query.now now.data.now;
}

//@ proofs/Lib.antt
pub from Rattle.core.specs.Lemmas.Auto use auto
from std.List use append-nil, append_assoc

pub ruleset default_tactic = (auto, append-nil, append_assoc)
```

## Connect disk, workers and output
id: report_design
minutes: 12
summary: Divide work at row boundaries and combine results in file order.
concepts: file I/O, partition, thread::join, stable merge

The deployment format packs the query and the log into one file. The first line contains the query. Every subsequent line is a record. For example, `X\nX1\nok\nX2` represents a query and three log lines.

**1. Read once.** Keep the input vector alive. `let mut rows = data.split(|&b| b == 10);` makes a borrowing iterator. `rows.next()` consumes just the query. Collect the remaining slices into `Vec<&[u8]>`. Missing input, a missing query or a query without any log lines produces an empty report.

**2. Choose a safe boundary.** Split that vector at `lines.len() / 2`. A cut halfway through the raw bytes could tear a long record in two. A cut between slices always preserves whole records. This strategy balances row counts, although one very long row can still dominate the work.

**3. Join two filters.** Write a local helper taking `lines: &[&[u8]]` and `query: &[u8]`. Each branch of `std::thread::join` borrows its own half and returns an owned buffer. Append right to left after the join, regardless of which worker finished first.

**4. Write one report.** The program below reads back the destination so you can check that it contains `X1\nX2\n`. The exercise also asks you to return the line count, 2. Count output LF bytes because each emitted row contributes exactly one. Write even a zero-length report.

Use a fresh working directory. This example creates or overwrites `events.log` and `matches.log`.

Start with a simpler search rule. A record must begin with the query. The exercise will extend this to a match at any position.

```rattle
fn select(lines: &[&[u8]], query: &[u8]) -> Vec<u8> {
    let mut out = Vec::new();
    if query.is_empty() { return out; }
    for &line in lines {
        if line.starts_with(query) {
            out.extend_from_slice(line);
            out.push(10);
        }
    }
    out
}

#[unconfined]
fn main() {
    std::fs::write("events.log", b"X\nX1\nok\nX2").unwrap();
    let data = std::fs::read("events.log").unwrap();
    let mut rows = data.split(|&b| b == 10);
    let query = rows.next().unwrap_or(&[]);
    let lines: Vec<&[u8]> = rows.collect();
    let (left, right) = lines.split_at(lines.len() / 2);
    let (mut first, second) = std::thread::join(
        || select(left, query),
        || select(right, query),
    );
    first.extend(second);
    std::fs::write("matches.log", &first).unwrap();
    let saved = std::fs::read("matches.log").unwrap();
    println!("{:?}", saved);
}
```

**Expected output**

```text
[88, 49, 10, 88, 50, 10]
```

**Step by step**

1. Write a tiny fixture to `events.log` and read it back. Consume X as the query before collecting the three rows.
2. Split after the first record. In this warm-up the helper matches prefixes. The left worker keeps X1 and the right worker keeps X2.
3. Join the buffers in input order, write `matches.log` and read it back. The output is two lines, each ending in byte 10.

**Test your design.** Put the only match on the boundary. Then duplicate it on both sides. Compare the output with your single-threaded filter. With small inputs the cost of launching workers may exceed the search time. The goal here is to preserve ordering and ownership under concurrency.

**Predict** · Replace `X2` with `2X`. What does this prefix filter save? What if a match anywhere in the line counted?

<details><summary>Show the reasoning</summary>

The prefix test keeps only `X1`, so the file contains `X1\n`. A window search also finds the X at the end of `2X` and saves `X1\n2X\n`.

</details>

**Chapter check** · Search for `X` anywhere in each line. The left worker sees `AX` and `ok`. The right worker sees `XX` and `AX` and finishes first. Which output preserves file order and includes each matching input line once?

- `XX\nAX\nAX\n`
- `AX\nXX\nAX\n`
- `AX\nXX\n`

<details><summary>Check your answer</summary>

The first AX belongs to the left half. XX matches twice but contributes one line. The later AX is a separate record and must survive the merge.

</details>

## Build a parallel file search tool
id: parallel_search
difficulty: hard
minutes: 35
summary: Produce an ordered on-disk report and return its line count.
concepts: file I/O, threads, slices, merge

1. Read `input`. The first LF-delimited line is the query. The remaining lines are the log. Treat missing input or an empty query as no matches.
2. Split the log by whole lines into two halves. Run the matching helper on both with `std::thread::join`. Match literal bytes, case-sensitively. Include each matching row once, with a final LF.
3. Merge in input order, write to `output` even if empty, and return the number of matching lines. The output path is writable. The input limit is 256 bytes.
4. Check `[88,10,88,49,10,111,107,10,88,50]` (`X\nX1\nok\nX2`). The grader reads back `[2,[88,49,10,88,50,10]]`.

Review the partition and the two concurrent calls yourself. The grader checks the count and exact file bytes.

### Hints
- You can reuse `starts` and `contains` from your proved search. Remove their `#[total]` and contracts, since this exercise is only tested. `windows` and `any` do the same job.
- Use a local helper inside solve. Iterate with for &line in lines to get each &[u8].
- Count LF bytes in the joined buffer before returning. The driver supplies the output path.

### Starter
```rattle
#[unconfined]
pub fn solve(input: &str, output: &str) -> u8 {
    fn select(lines: &[&[u8]], query: &[u8]) -> Vec<u8> {
        // Keep each matching line once, with its line feed.
        Vec::new()
    }
    let data = std::fs::read(input).unwrap_or_default();
    let mut rows = data.split(|&b| b == 10);
    let query = rows.next().unwrap_or(&[]);
    let lines: Vec<&[u8]> = rows.collect();
    // Partition the rows, join both filters and merge in order.
    let report: Vec<u8> = Vec::new();
    std::fs::write(output, &report).unwrap();
    0
}
```

### Solution
```rattle
#[unconfined]
pub fn solve(input: &str, output: &str) -> u8 {
    fn select(lines: &[&[u8]], query: &[u8]) -> Vec<u8> {
        let mut out = Vec::new();
        if query.is_empty() { return out; }
        for &line in lines {
            if line.windows(query.len()).any(|w| w == query) {
                out.extend_from_slice(line);
                out.push(10);
            }
        }
        out
    }
    let data = std::fs::read(input).unwrap_or_default();
    let mut rows = data.split(|&b| b == 10);
    let query = rows.next().unwrap_or(&[]);
    let lines: Vec<&[u8]> = rows.collect();
    let (left, right) = lines.split_at(lines.len() / 2);
    let (mut first, second) = std::thread::join(
        || select(left, query),
        || select(right, query),
    );
    first.extend(second);
    std::fs::write(output, &first).unwrap();
    first.iter().filter(|&&b| b == 10).count().min(255) as u8
}
```

### Files
```python file=problem.py
def select(data, query):
    return [row for row in data.split(b'\n') if query and query in row]

from gymkit.spec import Problem

def reference(input):
    query, _, data = bytes(input or []).partition(b'\n')
    rows = select(data, query)
    return [len(rows), list(b''.join(row + b'\n' for row in rows))]

def cases():
    return [dict(zip(['input'], values)) for values in [
        ([88, 10, 88, 49, 10, 111, 107, 10, 88, 50],),
        (None,),
        ([],),
        ([97, 98, 99],),
        ([10, 97, 98, 99, 10],),
        ([65, 66, 10, 65, 10, 66, 10, 65, 66, 65, 66, 10, 65, 66],),
        ([90, 10, 122, 10],),
        ([63, 10, 63, 10, 63, 10, 63],),
        ([255, 10, 255, 50, 10, 51, 255],),
        ([97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10, 97, 10],),
        ([108, 111, 110, 103, 10, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 120, 108, 111, 110, 103, 10, 101, 110, 100],),
    ]]

def build():
    return Problem(slug="parallel_search", title="Build a parallel file search tool", difficulty="hard",
                   summary="Produce an ordered on-disk report and return its line count.", params=['input'],
                   reference=reference, functional_cases=cases)
```

### Editorial
The two workers read immutable slices of the same file and write private buffers. Joining returns results in argument order. Appending the second after the first preserves order without a shared lock. The driver compares the persisted bytes as well as the line count.

**What you can rely on.** You proved the search itself in the previous exercise, for every query and every log. If you copy its helpers, that knowledge comes along, as long as you change nothing in them. The rest is tested: reading the file, the split into halves, the order of the merge and the write. If the tool ever gives a wrong report, look there first.

**Where to go next.** Pick a small piece of your own code that others depend on, such as a parser, a counter with a limit or a cache. Write its contract before you look at its body. Then see whether the body keeps it.

```rattle
#[unconfined]
pub fn solve(input: &str, output: &str) -> u8 {
    fn select(lines: &[&[u8]], query: &[u8]) -> Vec<u8> {
        let mut out = Vec::new();
        if query.is_empty() { return out; }
        for &line in lines {
            if line.windows(query.len()).any(|w| w == query) {
                out.extend_from_slice(line);
                out.push(10);
            }
        }
        out
    }
    let data = std::fs::read(input).unwrap_or_default();
    let mut rows = data.split(|&b| b == 10);
    let query = rows.next().unwrap_or(&[]);
    let lines: Vec<&[u8]> = rows.collect();
    let (left, right) = lines.split_at(lines.len() / 2);
    let (mut first, second) = std::thread::join(
        || select(left, query),
        || select(right, query),
    );
    first.extend(second);
    std::fs::write(output, &first).unwrap();
    first.iter().filter(|&&b| b == 10).count().min(255) as u8
}
```
