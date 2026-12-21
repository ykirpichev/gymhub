---
id: rattle
title: Rattle
publish: upload
langs: rattle
gpu: false
order: 2.35
---

Run 39 complete programs and practice with 58 coding exercises. Trace your first function, control a loop and prove a contract with AnTT. Explore ownership, types, standard library APIs and algorithms. Build a dock controller, a file importer, a network service, a multithreaded report and an async dispatcher. Finish with a parallel log search tool.

- [Rattle language guide](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/GUIDE.md)
- [Language reference](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/REFERENCE.md)
- [Standard library source](https://github.com/anthropics/rattle/tree/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/library)
- [AnTT primer](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/antt/docs/primer.md)
- [Core library and iterator contracts](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/library/core/README.md)
- [Standard library, threads and locks](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/library/std/README.md)
- [Rattle’s Rust dialect](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/tests/dialect/README.md)

# 1 · Variables, functions and numbers
Run a complete program, read a function signature and take apart a byte.

## Your first Rattle program
id: first_program
minutes: 10
summary: Trace a call and edit the body of a function.
concepts: syntax, functions, let, mut, const, scope

The scanner at a loading dock sees boxes, loose items and routing codes. You will write its software in stages. No prior Rust or proof experience is required. Begin with a function that converts a count of pairs into a count of items.

**How to run the lessons**

Every lesson includes a complete program with its own `main`. Read the example, predict its output and press **Run** below the editor. The board sends the code to a fresh Modal sandbox for proof checking and execution. Runs can incur compute charges. They do not submit an exercise or mark the lesson as read.

1. Run the program as written. Look for 7 under **Program output**.
2. Change `unpack(3)` to `unpack(4)` and run it again with Ctrl+Enter or ⌘+Enter. Two extra items should bring the total to 9.
3. Use **Reset** to restore the original code. The **Expected output** in the lesson always describes that original program.

Edits stay in this browser tab while you study. Each run starts with a fresh filesystem. To keep a copy of your edits, use **Download main.rt**.

**Run the program** identifies the example in the GymHub checkout.

- **With a Rattle toolchain**, use a `rattle_binary` target with the standard library and the default proof tactic. Follow the [crate setup in the language guide](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/GUIDE.md#setting-up-a-crate). Put the code in `src/main.rt` and run your binary target. Reuse the same crate for the next lesson.
- **With GymHub and a configured Modal account**, run the following command from the repository root in your project environment. Replace `first_program` with the lesson name for subsequent examples. The `--modal` option sends this example and the grader to an isolated worker and can incur compute charges. Omit it to print the source locally.

```sh
python -m deploy.rattle.lesson first_program --modal
```

**Experiment with your own copy.** Save the program in a fresh directory as `main.rt`. To run edited code with the same Modal worker, use `python -m deploy.rattle.lesson - --modal < main.rt` from the checkout, adjusting the path to your file. This sends that file to Modal too. Use the board editor for the exercises, which supply their own `main`.

**Run the program** · `first_program`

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

**Try it.** Change the argument to 130. Predict the result after each saturating operation before running it again.

The `#[unconfined]` attribute above `main` allows effects such as output. The dot in `pairs.saturating_mul(SIZE)` calls a method on the byte.

| Syntax | How to read it |
|---|---|
| `pub fn unpack(pairs: u8) -> u8` | Public function, named byte parameter, byte return value |
| `const SIZE: u8 = 2;` | A named constant with an explicit type |
| `let items = ...;` | Bind a local and infer its type from the expression |
| `let mut total: u8 = ...;` | Allow later assignment to this local |
| `items` at the end of the block | Return the value of this expression |
| `// note` | Ignore the rest of the line |

A byte holds 0 through 255. The methods `saturating_mul` and `saturating_add` cap a large result at 255. For 130 pairs the physical count is 260, so a saturated display says 255. Later you will choose other policies and prove when ordinary arithmetic fits.

**In graded exercises**, keep the supplied signature. Edit inside the braces of `solve`. The board supplies `main`, arguments and printing. Press Run to inspect examples and Submit to record success. Try one changed input before submitting. Each lab is independent.

**Read the grading promise.** In practice labs Rattle checks the program’s safety obligations and the grader compares outputs with examples. A loop can still run forever or a program can compute the wrong value on an untested input. In contract labs you will also see `#[total]` and `ensures`. Those require the stronger proof described in chapter 3. Both kinds run the native theorem and verdict steps.

## Count six-packs and singles
id: syntax_units
difficulty: easy
minutes: 6
summary: Compute a capped total from two inputs.
concepts: let, const, u8, methods

Each box holds six items. Combine the boxed and loose quantities. Cap the display at 255. For 3 boxes and 4 singles return 22. For 43 boxes and no singles return 255. Name the pack size and the intermediate count.

**Practice lab · Plain Rattle.** The compiler checks safety obligations. Test cases check the returned byte.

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

## Primitives and bit fields
id: byte_fields
minutes: 8
summary: Read two small numbers packed into one byte.
concepts: integers, bool, tuple, shifts, masks

A scanner squeezes two numbers into a tag. The high four bits encode a zone and the low four encode a lane. Each group of four bits can represent 0 through 15.

Choose a type before doing arithmetic. The `u` in `u8` means unsigned. The 8 counts bits. A `u16` holds 0 through 65,535 and an `i8` holds −128 through 127. Use `usize` for a slice index. A comparison gives a `bool`, either `true` or `false`. A tuple like `(u8, bool)` keeps two values of different types together.

**Run the program** · `byte_fields`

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

**Try it.** Change only the low four bits to `1111`. Which part of the tuple changes?

For tag 255 both fields are 15, so even their sum fits in one byte.

**Practice with bindings.** `let tag = tag >> 4;` introduces a new binding that hides the first one. The low bits are then unavailable by that name. To keep both fields, bind `zone` separately. To change a single counter in place, start it with `let mut`.

## Decode a packed routing tag
id: split_tag
difficulty: easy
minutes: 7
summary: Extract two four-bit fields and add them.
concepts: u8, bitwise AND, shift

The high four bits hold the zone, the low four hold the lane. Return their sum. For 178 (binary `1011_0010`) return 13. Test a tag with just one high bit, then one with all bits set.

**Practice lab · Plain Rattle.** The compiler checks safety obligations. The grader compares observable results with test cases.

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

# 2 · Control flow, arrays and loops
Choose a branch, match a pattern and stop scanning when a marker arrives.

## Blocks, early returns and pattern matching
id: route_patterns
minutes: 9
summary: Trace which expressions run and which pattern wins.
concepts: if, else, match, return, guards, boolean logic

Braces create a scope. Locals declared inside it disappear at its end. A block can compute a value for a binding, just like a function body. Compare two decisions below. The block assigns an urgency level to `route` and the function `classify` chooses a destination code.

**Run the program** · `route_patterns`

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

**Try it.** Try 8, 13 and 201 with an open dock. Name the first matching arm for each.

`=` assigns, `==` compares, `!=` tests inequality, and `!` negates a Boolean. The right side of `&&` runs only when the left side is true. The right side of `||` runs only when the left side is false. For example, `width != 0 && items % width == 0` avoids dividing by zero. The local `urgent` is out of scope after this block.

`return` exits the function immediately. Otherwise `match` tests its arms in order. A vertical bar joins alternative patterns, `..=` includes both endpoints and the guard after `if` further restricts a match. The wildcard `_` covers every remaining value. All possible inputs need a matching arm. For code 12 the second arm wins. For 13 the wildcard wins. Closing the dock overrides both decisions.

**Try changing the order.** A wildcard at the top would catch every code. A broad range before a special case can hide that case just as effectively.

## Route a scanner event
id: route_code
difficulty: easy
minutes: 7
summary: Dispatch a code with a global closed override.
concepts: match, patterns, early return

Return 0 whenever `open` is zero. When open, route codes 1 and 2 to lane 1, codes 3 through 5 to lane 2, and all others to 0. Treat any nonzero open flag as true. Try `(5, 1) → 2` and `(5, 0) → 0`.

**Practice lab · Plain Rattle.** The compiler checks safety obligations. Test cases check the returned byte.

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
                   summary="Dispatch a code with a global closed override.", params=['code', 'open'],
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

An array such as `[3u8, 4, 5]` has a fixed length. A slice `&[u8]` borrows a run of bytes, carrying its length with it. In `for &value in data`, the iterator lends a reference to each element and the pattern copies out its byte. Later you will use the same pattern to scan files and network messages.

Try a JSON list such as `[8, 0, 3]` in a custom case. The lab driver accepts up to 256 bytes per slice, including the empty list. Each element is in 0 through 255.

**Run the program** · `loop_basics`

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

**Try it.** Replace the slice with `&[]`. Which value survives when the body runs zero times?

`0u8` is a typed literal. `continue` skips the rest of the current iteration. At the start of each pass, `count` is the capped number of nonzero readings already visited. For 8, 0, 3 the successive counts are 1, 1, 2.

| Construct | Choose it when | What ends it |
|---|---|---|
| `for i in 0..n` | You need each integer below n | The range runs out |
| `for &x in data` | You need values in order | The slice runs out |
| `while remaining > 0` | You can test before each step | The condition becomes false |
| `while let Some(v) = it.next()` | Each step may produce another item | The pattern fails |
| `loop { ... }` | The exit depends on work inside the body | `break`, `return` or another exit |

A `break` ends the nearest loop and control resumes after it. A `return` leaves the function. A `loop` can even yield a value with `break value`. Every path that goes around again must make progress. On an empty input a `for` body never runs, so the initial accumulator becomes the answer.

## Stop at the end marker
id: scan_sum
difficulty: easy
minutes: 9
summary: Skip placeholders and stop at the first terminator.
concepts: for, break, continue, accumulator

Sum nonzero bytes up to the first 255, which marks the end and contributes nothing. Skip zero placeholders. Cap the running total at 255. For `[5, 0, 7, 255, 9]` return 12. Without a marker, use the whole slice.

**Practice lab · Plain Rattle.** The compiler checks safety obligations. Test cases check the returned byte.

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
The accumulator represents exactly the processed prefix before the terminator. Zero leaves it unchanged. The scan takes linear time in the visited prefix and constant additional space.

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

## Break with the first alarm value
id: first_alarm
difficulty: medium
minutes: 10
summary: Pull values until you find the first strict exceedance.
concepts: loop, next, guards, Option

Return the first reading strictly above `limit` or 0 if there is none. For `[4, 8, 6, 10]` and limit 6, return 8. Use a mutable iterator and a `loop` expression. `next()` returns `Some(&byte)` or `None`.

**Practice lab · Plain Rattle.** The compiler checks safety obligations. Test cases check the returned byte.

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
                   summary="Pull values until you find the first strict exceedance.", params=['data', 'limit'],
                   reference=reference, functional_cases=cases)
```

### Editorial
The iterator cursor advances even on the continue path. At most one more call than the number of readings is needed, including a possible final None. A maximum reduction could return a later alarm.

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

# 3 · Rattle contracts and proofs
Turn a function’s assumptions and promises into proof obligations.

## A dock with one byte of memory
id: dock_contract
minutes: 6
summary: Read the code and specification of a total function.
concepts: Rattle, AnTT, contracts, u8

You have already written functions and selected a branch. Now specify what a caller must establish and what your function guarantees. In these contract labs, keep both the signature and the specification fixed.

The dock records its inventory in an unsigned byte. A `u8` holds values from 0 to 255. A forklift arrives carrying one crate. Can you increase the count?

**Run the program** · `dock_contract`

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

**Try it.** Try the valid argument 12, then try 255. Identify the obligation the caller can no longer establish.

**Decode the signature.** `pub` makes the function public, `fn` introduces its name and `count: u8` declares a parameter and its type. The arrow introduces the return type. At the call `receive(12)` the literal 12 supplies the parameter and the expression evaluates to 13.

| Primitive | Example use | Constraint |
|---|---|---|
| `bool` | `count < 255` | `true` or `false` |
| `u8` | a count | 0 through 255 |
| `u16` | a wider sum | 0 through 65,535 |
| `i8` | a signed change | −128 through 127 |
| `usize` | an index or length | unsigned, target-dependent width |

Read this program twice. First, follow the machine. A public function takes a byte and returns a byte. The final expression supplies its return value. A semicolon there would discard it.

Next, follow the argument for correctness. A verified **caller** must establish `count < 255`. The **function** can assume that fact, so the largest sum it computes is 255. On return, the answer must be exactly one more than the input. The `#[total]` attribute adds termination under the language’s scheduling assumptions and rules out panic.

Inside the contract you are writing **AnTT**, Rattle’s proof language. Here `≡` means equality. The sum in the specification is a mathematical natural number. The sum inside the body must fit in eight bits. A precondition introduces a proof obligation at the call site. It never inserts an input check.

**Try a boundary.** At 254 the call is valid and returns 255. At 255 the caller must do something else first, such as send the crate to another dock. Which part of the code would you change if the dock must accept a call even when full?

**How the labs work.** Edit the body of `solution.rt`, keeping the supplied signature and clauses. Run and Submit both ask a native Rattle worker to check your function and its test driver. AnTT must accept the proof before the worker runs the executable and compares its answers with independent examples. Run shows the cases. Submit records progress. If a goal remains open, look at the reported branch and its assumptions. Use `prove! { ... };` to state an intermediate fact. Contract labs accept a single function with `//` comments and use the core default tactic.

## Count empty slots
id: space_left
summary: Use the caller’s capacity bound to subtract two bytes safely.
difficulty: easy
minutes: 6
concepts: preconditions, subtraction

Return the number of free slots. The caller has checked that the occupied count never exceeds capacity. A dock with 12 slots and 5 occupied should report 7. A full dock should report 0.

Keep the supplied contract and replace the last expression. Before running the code, try an empty dock with capacity 255.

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

An inventory count is a `u8`. The expression `count < 255` produces a `bool`, either `true` or `false`. Bind the comparison with `let` if you want to name the decision. The type after the colon is optional here.

**Run the program** · `branch_values`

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

**Try it.** Use 254 for the first call. Explain how two different branches can now print the same result.

At 255 the program evaluates only the first arm. In the second arm, the verifier knows that `count` is a byte different from 255. That leaves at most 254, enough to justify the addition. Calling `receive(count)` in this arm would satisfy its precondition too.

Both arms of an `if` expression must agree on the type of the value they produce. The final expression in each arm supplies that value. A semicolon after the closing brace ends the entire `let` statement.

**Translate between the two languages.** In an executable expression, `a == b` compares two values and `a <= b` tests their order. In a contract, `a ≡ b` states equality and `a ≤ b` states an upper bound. AnTT writes the smaller input as `min a b` and the larger as `max a b`. For 3 and 9, the equation `gap + min a b ≡ max a b` becomes `gap + 3 ≡ 9`.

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
summary: Run a real verification, break a postcondition, then isolate the open goal.
concepts: AnTT, proofs, Bazel, tactics

Start with a complete version of the empty slots calculation. The worker first builds a theorem for your Rattle source, then checks the verdict that produces the executable. Finally it runs the examples. The proof covers every input admitted by the contract under the [toolchain’s trust assumptions](https://github.com/anthropics/rattle/blob/main/rattle/docs/THREAT_MODEL.md).

**Run the program** · `native_proof`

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
2. Inside `remaining`, `prove!` asks the checker to establish the non-strict bound. The subtraction uses that fact.
3. For the second call the result is 0. Adding the used amount back yields 12, which satisfies `ensures`.

**Try it.** Change only the goal to `used < capacity`. Explain why the second call disproves it, then restore `≤` and rerun.

**Repeat the experiment in the editor.** Reopen **Count empty slots**. In a working solution insert `prove! { used < capacity };` before the final expression and press Run.

The worker must stop before execution. A completely full dock satisfies the precondition, but it contradicts the new goal. Replace the strict inequality with `used ≤ capacity` and try again. The directive adds a goal and makes the fact available to later steps. It adds no runtime branch.

**Distinguish the evidence.** Remove the directive and change the final expression to `capacity`. Which postcondition fails when the dock holds one crate? Restore the difference and Submit. Both the intermediate goal and the postcondition require proof even if the examples do not happen to expose a bug.

An unclosed goal can mean a bug, a missing assumption or a fact that the default tactic cannot derive. The worker supplies this tactic in `proofs/Lib.antt`. Larger projects can add mathematical definitions in `specs/Lib.antt` and [handwritten proofs](https://github.com/anthropics/rattle/blob/main/rattle/docs/BY_HAND.md). The board never uses `--unproved`.

## Debug a two-crate delivery
id: receive_pair
summary: Repair an intermediate proof that fails at the largest legal input.
difficulty: easy
minutes: 6
concepts: prove!, preconditions, overflow

A crate always arrives with a spare. Return the new count after adding two. The starter computes the right answer, but the intermediate proof fails. Find a legal counterexample and repair the bound inside `prove!`. Keep the caller’s contract intact. Try 0, 252 and 253.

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
At 253 the sum is exactly 255. The tight strict bound is 256. The worker also accepts a direct addition because the default tactic can infer the bound. Writing the directive makes that step visible.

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

# 4 · Standard library arithmetic and Option
Read method signatures and choose how to handle overflow and missing values.

## Choose a branch before you add
id: byte_math
minutes: 7
summary: Derive a safe branch from the remaining space.
concepts: arithmetic, min, overflow, proof obligations

Suppose two trucks offer 200 and 70 crates. The manifest should show at most 255. It is tempting to write `let combined = first + second;` and clamp the sum afterward.

The sum reaches 270 before the comparison. In plain Rattle a verified addition needs a proof that it fits. A later branch cannot provide that proof. On the board the proof fails before any example runs.

Start with a subtraction that is always safe. If `first` is a byte, then `255 - first` fits. Call this value `room`. Split on whether `second` exceeds it.

**Run the program** · `byte_math`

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

**Try it.** Set the initial value to 218. Compare offers 37 and 38 and identify the branch each one takes.

| first | second | room | Safe result |
|---|---|---|---|
| 200 | 54 | 55 | Add to get 254 |
| 200 | 55 | 55 | Add to get 255 |
| 200 | 70 | 55 | Return 255 directly |

A branch is an expression. You can bind it with `let n = if a < b { a } else { b };`. In a contract the corresponding expression is `min a b`. AnTT applies functions with spaces. In `min (a + b) 255` the parentheses group one argument, and the sum can exceed 255.

**Find the boundary.** With 218 crates in stock you can add 37 exactly. Adding 38 needs 256. Test these adjacent inputs whenever you change the overflow policy.

**Proof habit.** At each arithmetic operator, write down what the current branch says. For division or remainder you also need a nonzero divisor. For an index you need a position strictly below the length.

## Decide how much fits
id: choose_load
summary: Translate a mathematical minimum into a method call or a branch.
difficulty: easy
minutes: 7
concepts: branches, AnTT application

A forklift offers a batch. Return the largest count that fits in the available room without taking more than was offered. Use the byte method `a.min(b)` or try an `if` expression. With an offer of 6 and room for 8 the result is 6. Swap those inputs and it is still 6.

### Hints
- The method call and AnTT’s space-separated application use different syntax.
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

## Repair an overflowing manifest
id: saturating_arrival
summary: Cap a delivery at 255 even when the full sum would overflow.
difficulty: medium
minutes: 10
concepts: saturation, intermediate values

The starter adds two bytes, then tries to cap the result. Repair it so it returns the sum when representable and 255 otherwise. Keep the arithmetic in `u8`. Try a guard or the core library’s saturating addition method. For `(250, 5)` and `(250, 6)` the answer is 255 in both cases. Explain why only one of those sums can be computed directly.

### Hints
- Subtract stock from the largest byte before touching the offer.
- In the branch that adds, you should already know that the offer fits.

### Starter
```rattle
#[total]
pub fn solve(stock: u8, offered: u8) -> u8
    ensures { result ≡ min (stock + offered) 255 }
{
    let sum = stock + offered;
    if sum > 255 { 255 } else { sum }
}
```

### Solution
```rattle
#[total]
pub fn solve(stock: u8, offered: u8) -> u8
    ensures { result ≡ min (stock + offered) 255 }
{
    stock.saturating_add(offered)
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(stock, offered):
    return min(255, stock + offered)

def cases():
    return [dict(zip(['stock', 'offered'], values)) for values in [
        (12, 6), (250, 5), (250, 6), (255, 255), (0, 0), (0, 255),
        (127, 128), (128, 128), (255, 1), (254, 0), (210, 60),
    ]]

def build():
    return Problem(slug="saturating_arrival", title="Repair an overflowing manifest", difficulty="medium",
                   summary="saturation, intermediate values", params=['stock', 'offered'], reference=reference, functional_cases=cases)
```

### Editorial
The method’s contract caps the mathematical sum at the maximum byte. To see how a guard could implement it, subtract stock from 255. This cannot underflow. If the offer is greater than that difference, return the limit immediately. Otherwise the sum is at most 255. A wrapping sum would incorrectly send 250 + 6 back to zero.

```rattle
#[total]
pub fn solve(stock: u8, offered: u8) -> u8
    ensures { result ≡ min (stock + offered) 255 }
{
    stock.saturating_add(offered)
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

`Option<T>` is an enum with two possibilities. `Some(value)` carries a value of type `T` and `None` carries nothing. A result of zero can be meaningful, so `Some(0)` must remain distinct from `None`. A `match` expression opens the enum and gives each possibility its own branch.

**Run the program** · `option_api`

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

**Try it.** Try `fits(0, 0, 0)`. Explain why `Some(0)` is useful here.

At stock 250 and offer 5, the first branch compares 255 with the dock’s capacity. At offer 6 the second branch runs. There is no byte sum to compare. The API handles the machine limit. Your code still decides what to do about a smaller capacity.

In the next contract `P → Q` means that whenever `P` holds, `Q` must also hold. The symbol `×` requires both rules. Check that they cover the exact boundary of 255.

**When you need the exact sum**, convert operands before arithmetic. A `u16` can hold 0 through 65,535. The expression `(a as u16) + (b as u16)` fits even for two maximum bytes. A cast back to `u8` requires a proof that the value now fits. Casting `(a + b)` after the addition leaves the original overflow problem.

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

## Average two readings without overflow
id: mean_reading
summary: Widen two bytes before adding and narrow the quotient safely.
difficulty: medium
minutes: 8
concepts: u16, casts, integer division

Return the average rounded down. For 254 and 255 return 254. The starter fails before it can divide. Use a wider local for the sum and return a byte. Check two maximum readings and two odd readings.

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
    return Problem(slug="mean_reading", title="Average two readings without overflow", difficulty="medium",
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

# 5 · Slices, vectors and reductions
Borrow a sequence, grow an owned buffer and combine readings.

## Arrays, slices and vectors
id: collection_api
minutes: 9
summary: Choose a representation and handle an index that may be missing.
concepts: array, slice, Vec, usize, Option, indexing

A scanner produces two readings. `let bins = [a, b];` creates an array of type `[u8; 2]` when both readings are bytes. The length is part of the type. Indexing starts at zero, so the last valid index is 1.

**Run the program** · `collection_api`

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

**Try it.** Change the index to 2. Predict which of the three printed values will change.

A slice reference `&[u8]` borrows a sequence and carries its length. Making the view shares the existing storage. `usize` is the unsigned type for lengths and indices. A byte index widens safely to it. The comparison establishes the bound for `view[i]`. If `i == view.len()`, the position is already past the end.

**An alternative access API.** `view.get(i)` returns `Option<&u8>`. On success, `Some(p)` contains a reference. Use `*p` to read the byte. On failure, `None` gives you a chance to supply a default. Try the next lab both ways.

**When the length changes**, use an owning `Vec<u8>`. This example uses it as a stack. Push adds at the end, and pop removes from that same end and returns an `Option<u8>`. Unlike `get`, a successful pop gives you the owned item.

The vector now contains just `a` and `latest` holds `b`. A second pop would produce `Some(a)` and a third would produce `None`. In a real scanner, use a slice for a read-only analysis API so callers can lend data from an array or a vector.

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

**Run the program** · `reduction`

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

**Try it.** Replace the last reading with 12. Check the invariant after each comparison.

The invariant is that `best` equals the maximum of the prefix already processed. It holds for one value. Combining the current best with the next value preserves it. For `n` nonempty readings this takes `n - 1` comparisons, linear time and constant extra space. An API for arbitrary slices must also decide what an empty slice means. Returning `None` avoids inventing a reading.

This contract lab fixes the length at three. Write out the two updates explicitly. In a full Rattle crate, a loop carries the prefix invariant and a decreasing measure such as the number of unread elements. Those proofs live in `proofs/Invariants.antt`, outside the lab editor. See the [verified loop example](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/REFERENCE.md#a-loop).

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

**Run the program** · `dock_borrow`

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

**Try it.** Call `clear` a second time. Predict the second receipt and explain why a previous shipment cannot be repeated.

A shared reference permits reading. The contract uses `.now`. A mutable borrow grants exclusive access. Its `.old` is the value on entry and `.new` is the value when the borrow ends. The star in the body accesses the byte through the reference. The symbol `×` joins two propositions, both of which must hold.

With initial stock 12, the return value is 12 and the final stock is 0. Reversing the first two statements would still empty the dock, but the receipt would say 0. The following labs check both observations in the order `[return value, final stock]`.

**Read a free function signature.** For bytes, `std::mem::replace` takes `(&mut u8, u8)` and returns `u8`. The double colons follow the path from the standard library to its memory module and then the function. Pass the destination first. At a call site, `let mut n: u8 = 12;` followed by `let old = std::mem::replace(&mut n, 3);` leaves `old` equal to 12 and `n` equal to 3. Inside a function that already holds a mutable reference you can pass that reference directly.

**What can disappear?** A byte implements `Copy`, so reading it into a local preserves the original. In plain Rattle your own types start out linear. A linear dispatch permit must be consumed exactly once along each path. Deriving `Drop` permits a value to go out of scope. For example, consume a permit with `cancel` on an empty dock and `redeem` on a successful dispatch. Returning early with an unused permit would leave an ownership obligation.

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

## Ship an exact order
id: dequeue
summary: Save a snapshot before writing through a mutable reference.
difficulty: medium
minutes: 10
concepts: mutable references, receipts

A caller has checked that an order fits the available stock. Subtract the order through the mutable reference and return the stock **before** shipment as the audit receipt. The harness reports both the receipt and the final stock. With stock 9 and order 4 expect `[9, 5]`. A zero order must preserve the record.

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
    return Problem(slug="dequeue", title="Ship an exact order", difficulty="medium",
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

`text.len()` counts bytes. `text.chars()` visits Unicode scalar values. A visible character may involve several scalars. The following pattern counts nonempty fields, starting with zero. Each closure call takes the running count and an item, which it ignores.

**Run the program** · `text_results`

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

**Try it.** Pass a string containing only spaces. Which operation produces `None` this time?

**Chain fallible operations.** `Result<T, E>` retains the reason for failure, whereas `Option<T>` records only presence. Calling `.ok()` discards the error. In a helper returning `Option`, `?` unwraps a present value or returns `None` immediately. A helper returning `Result` can similarly propagate an error.

The `first_byte` helper returns the first encoded byte after trimming. For `[52, 50]` that byte is 52, the encoding of the digit 4. To read the number 42, use `text.trim().parse::<u8>()`. The explicit type argument chooses the parser and its range. Only convert an error into a default at a boundary where the caller has defined one.

## Measure a label in Unicode scalars
id: utf8_length
difficulty: medium
minutes: 10
summary: Reserve a distinct result for invalid UTF-8.
concepts: UTF-8, Result, chars, fold

Count Unicode scalar values in the encoded label. Limit valid counts to 254 and reserve 255 for malformed UTF-8. Empty text has length zero. For `[195, 169]` return 1. For `[195]` return 255.

**Practice lab · Plain Rattle.** The compiler checks safety obligations. Test cases check the returned byte.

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

## Read a byte-sized order number
id: parse_label
difficulty: medium
minutes: 12
summary: Propagate decoding and decimal conversion failures.
concepts: parse, Result, Option, ?, trim

Decode UTF-8, trim surrounding whitespace and parse a decimal byte, allowing an optional leading plus. Return `fallback` if any step fails. `[32, 52, 50, 10]` yields 42. The text 256, an empty label and invalid bytes must use the fallback. A valid 0 must survive.

**Practice lab · Plain Rattle.** The compiler checks safety obligations. Test cases check the returned byte.

### Hints
- Use the helper to reduce two different Result error types to one absence case.
- In an Option-returning helper use `.ok()?` to obtain text. Choose the default once after the helper returns.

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
        text.trim().parse::<u8>().ok()
    }
    decode(data).unwrap_or(fallback)
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(data, fallback):
    try:
        text = bytes(data).decode("utf-8").strip()
    except UnicodeDecodeError:
        return fallback
    digits = text.removeprefix("+")
    if not digits.isascii() or not digits.isdigit():
        return fallback
    number = int(digits)
    return number if number <= 255 else fallback

def cases():
    return [dict(zip(['data', 'fallback'], values)) for values in [
        ([32, 52, 50, 10], 7),
        ([48], 77),
        ([50, 53, 54], 1),
        ([50, 53, 53], 9),
        ([43, 55], 8),
        ([], 91),
        ([255], 5),
        ([49, 120], 8),
        ([45, 49], 11),
        ([48, 48, 55], 5),
    ]]

def build():
    return Problem(slug="parse_label", title="Read a byte-sized order number", difficulty="medium",
                   summary="Propagate decoding and decimal conversion failures.", params=['data', 'fallback'],
                   reference=reference, functional_cases=cases)
```

### Editorial
The helper preserves a successful zero and converts both encoding and range errors into None. The outer call sets policy once. A production API that needs different diagnostics should carry an error enum through Result instead.

```rattle
pub fn solve(data: &[u8], fallback: u8) -> u8 {
    fn decode(data: &[u8]) -> Option<u8> {
        let text = std::str::from_utf8(data).ok()?;
        text.trim().parse::<u8>().ok()
    }
    decode(data).unwrap_or(fallback)
}
```

# 8 · Structs, enums and generics
Give data a shape and share behavior through methods and traits.

## Design a record and its methods
id: record_types
minutes: 10
summary: Choose whether a method reads, changes or consumes a record.
concepts: struct, impl, self, ownership, modules

Two parameters of the same type are easy to swap by accident. A `struct` groups related fields under names. An `impl` block places operations on the type. Here a one-use voucher turns into a credit.

**Run the program** · `record_types`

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

**Try it.** Move the call to `value` below `redeem`. Which value would the caller have to borrow after it has been consumed?

`Voucher::new` is an associated function with no receiver. `Voucher { units }` is short for `Voucher { units: units }`. Calling `ticket.value()` borrows the receiver. A method with `&mut self` could change it through exclusive access. Calling `redeem` takes ownership and destructures the voucher. Using `ticket` again would fail. Both `quoted` and `paid` are ordinary copyable bytes.

**Organize a larger API.** In a crate, `mod pricing;` declares a module. A path such as `pricing::Voucher` names its type. Mark the type and methods `pub` to expose them across the module boundary. Keep fields private when a constructor must enforce a rule. In the editor, put local types and helpers inside `solve` and use full library paths. The driver supplies the rest of the crate.

**Type invariants.** A full Rattle type can also carry a field like `ghost valid: { used ≤ capacity }`. Its constructors and mutations must preserve the fact. The field occupies no space at runtime. See the [invariant and model example](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/GUIDE.md#invariants-and-models) for how to give a type a mathematical meaning in a contract.

## Compute a parcel’s net load
id: parcel_method
difficulty: medium
minutes: 12
summary: Consume an owned record and limit its net weight.
concepts: struct, impl, self, destructuring

Complete the consuming `net` method. Subtract the packaging tare from the gross weight with a floor of zero. Then cap the net value at the caller’s limit. For `(20, 6, 15)` return 14. For `(3, 8, 9)` return 0.

**Practice lab · Plain Rattle.** The compiler checks safety obligations. Test cases check the returned byte.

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
    return Problem(slug="parcel_method", title="Compute a parcel’s net load", difficulty="medium",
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

## Enums, traits and type parameters
id: type_choices
minutes: 10
summary: Separate a choice of variants from a choice of types.
concepts: enum, match, trait, generics, Drop, Ord

A record has all its fields. An enum holds one variant at a time. Each variant can carry different data. Match arms can bind that data as they consume it.

**Run the program** · `type_choices`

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

**Try it.** Try a measured zero. Explain why a caller needing to distinguish it from offline should keep the enum.

There is no payload to use in the offline branch. If you add a third variant, an exhaustive match without a wildcard directs you to every decision you must revisit.

A **trait** describes behavior shared by types. A generic function names a type parameter in angle brackets and asks only for the operations it needs. `Copy` permits reusing a value, `Drop` permits discarding it, and `Ord` supplies a total order for comparisons.

At `twice(7u8)` the compiler infers `T = u8`. Removing the bound leaves no justification for duplicating an arbitrary resource. A function that chooses between two owned candidates also has to account for the unused one. In plain Rattle a new generic parameter starts linear, so that choice matters even if every current caller passes bytes.

## Decode an inventory command
id: command_enum
difficulty: medium
minutes: 12
summary: Separate wire codes from changes to stock.
concepts: enum, match, payload

Map tag 1 to an incoming shipment, 2 to an outgoing shipment, and all other tags to Ignore. Apply the decoded command. Cap increases at 255 and decreases at 0. For `(6, 2, 9)` return 0. For `(6, 8, 9)` return 6.

**Practice lab · Plain Rattle.** The compiler checks safety obligations. Test cases check the returned byte.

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

## Select a minimum with a generic helper
id: generic_pair
difficulty: medium
minutes: 10
summary: Write a comparison that can discard the unused value.
concepts: Ord, Drop, type bounds

Implement `least` for any ordered, droppable type and use it twice to select the smallest of three bytes. For `(9, 1, 8)` return 1. Keep one candidate on ties. Try removing the Drop bound and read the compiler’s ownership diagnostic.

**Practice lab · Plain Rattle.** The compiler checks safety obligations. Test cases check the returned byte.

### Hints
- The type parameter has an order, so compare the two arguments directly.
- Only one argument is returned. The other may leave scope because of the Drop bound.

### Starter
```rattle
pub fn solve(a: u8, b: u8, c: u8) -> u8 {
    fn least<T: Ord + Drop>(a: T, b: T) -> T {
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

# 9 · Advanced control flow and recursion
Use a shrinking measure to explain why a calculation finishes.

## Make progress explicit
id: progress_measure
minutes: 8
summary: Find a quantity that shrinks on every repeat or call.
concepts: while, recursion, invariants, measures

A loop invariant explains what stays true. A measure explains why the work ends. For example, count the decimal digits of a byte.

**Run the program** · `progress_measure`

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

**Try it.** Compare 99 and 100. Point to the extra loop iteration that accounts for the additional digit.

For 208, the pairs `(n, digits)` are `(208, 1)`, `(20, 2)` and `(2, 3)`. The original number has the digits of `n` plus the digits already removed. Each division removes one digit. The guard makes `n` strictly smaller after the step. Starting with one digit correctly handles zero.

**Recursion** uses another function call to process the smaller input. Give the function a base case that returns directly and a recursive case that moves toward it. For byte digits, each unfinished call holds at most one more digit to combine when its child returns. The iteration keeps that state in locals instead. For large inputs, call depth matters because each pending call can occupy stack space.

**Two kinds of proof.** A practice function can pass the checker without proving it terminates. To make termination part of a total contract in a full crate, supply the invariant and decreasing measure in `proofs/Invariants.antt`. In the labs write down a measure before pressing Run. A timeout is evidence that a run took too long, never a proof of nontermination.

## Find the largest common pallet size
id: common_size
difficulty: medium
minutes: 12
summary: Compute a greatest common divisor by repeated remainders.
concepts: Euclidean algorithm, while, remainder

Given two counts return the largest positive group size dividing both. Adopt `gcd(0, 0) = 0`. Use Euclid’s algorithm. For 48 and 18, the pairs become (18, 12), (12, 6), (6, 0), so return 6.

**Practice lab · Plain Rattle.** The compiler checks safety obligations. Test cases check the returned byte.

### Hints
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

## Sum the digits recursively
id: digit_sum
difficulty: medium
minutes: 10
summary: Split decimal digits into a final digit and a smaller prefix.
concepts: recursion, base case, helper functions

Implement the local helper `sum`. Return the sum of the decimal digits of a byte, for example `208 → 10` and `0 → 0`. Call the helper recursively on the prefix, then add the last digit.

**Practice lab · Plain Rattle.** The compiler checks safety obligations. Test cases check the returned byte.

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

# 10 · Division and batching
Turn quotient and remainder into a packing algorithm.

## Plan the number of trips
id: trip_math
minutes: 5
summary: Work backward from the quotient and remainder.
concepts: division, remainder, bounds

Each forklift trip can move up to `width` crates. With 13 crates and width 5, two full trips leave three crates for a third trip. Write `items / width` for whole trips and `items % width` for what remains. Test equality in a body with `==`.

For positive `width`, the quotient counts full pallets and the remainder is always in `[0, width)`. With width 5, counts 10, 11 and 14 have the same quotient 2 but remainders 0, 1 and 4. The method `items.div_ceil(width)` returns 2, 3 and 3 respectively. You still need the remainder to know how many slots on the last pallet are empty.

**Run the program** · `trip_math`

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

**Try it.** Try 10 crates and then 11. Which two output columns change? Keep the divisor positive.

A familiar formula for rounding up is `(items + width - 1) / width`. The specification uses the equivalent quotient plus `min 1 (items % width)` on natural numbers. At 255 crates and width 2, the intermediate addition in a byte would already exceed its limit.

**Why can the quotient safely grow by one?** When the remainder is positive, at least one item is outside the full trips. Every full trip used at least one item. The quotient is therefore strictly less than the item count and at most 254. When the remainder is zero, leave the quotient alone.

## Schedule the last forklift trip
id: count_trips
summary: Round the trip count up without overflowing the numerator.
difficulty: medium
minutes: 12
concepts: integer division, remainder

Return the minimum number of trips to move all items, with each trip taking up to `width` items. Width is positive. For 13 items and width 5 return 3. For 0 items return 0. Work with byte-sized intermediates. Include `(255, 1)` and `(255, 2)` in your reasoning.

### Hints
- Split the count into complete loads and a remainder.
- Only a nonzero remainder needs an extra trip. Look for the `div_ceil` method on bytes.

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
    items.div_ceil(width)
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
The precondition makes division and remainder safe. The full quotient can reach 255 only for 255 items and width 1. That leaves no remainder, so the increment never sees 255. Rattle’s `div_ceil` contract expresses that extra trip as `min 1 (items % width)`. The positive width rules out its panic condition.

```rattle
#[total]
pub fn solve(items: u8, width: u8) -> u8
    requires { 0 < width }
    ensures { result ≡ items / width + min 1 (items % width) }
{
    items.div_ceil(width)
}
```

## Fill only the last partial pallet
id: pad_batch
summary: Use the remainder to count unoccupied slots on a partial pallet.
difficulty: medium
minutes: 9
concepts: modulo, branching, alignment

Each pallet has `width` slots. Return the number of fillers for the last pallet, with no fillers when the items already divide evenly. For 13 items and width 5 return 2. For 15 items and width 5 return 0. The mathematical padded total can exceed 255, so avoid building it.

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
    return Problem(slug="pad_batch", title="Fill only the last partial pallet", difficulty="medium",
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

# 11 · Closures and iterator pipelines
Pass behavior to adapters, filter records and scan overlapping windows.

## Compose operations on a sequence
id: iterator_tools
minutes: 12
summary: Follow the item type through a lazy pipeline.
concepts: closures, iterators, filter, map, fold, windows

A closure is an anonymous function. `|x| x / 2` takes one input. `|acc, x| acc.max(x)` takes two. A closure can capture a local such as `limit`. The compiler can borrow what it reads, borrow mutably for updates or take ownership. `move` requests capture by value.

**Run the program** · `iterator_tools`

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

**Try it.** Change the limit to 3. Trace what happens to the sample equal to the limit.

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

## Transform only qualifying readings
id: sum_filtered
difficulty: medium
minutes: 10
summary: Filter before rounding each reading and summing.
concepts: closures, filter, map, fold

Keep values at least `floor`, halve each using integer division, then sum with saturation. For `[3, 5, 7]` and floor 5 return 5. The halves are 2 and 3. Build the pipeline with iterator adapters.

**Practice lab · Plain Rattle.** The compiler checks safety obligations. Test cases check the returned byte.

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

## Find the largest adjacent jump
id: max_jump
difficulty: medium
minutes: 12
summary: Compare neighboring readings in a single pass.
concepts: windows, abs_diff, max, closure safety

Return the largest absolute difference between consecutive values. Fewer than two readings give 0. For `[2, 8, 3]` return 6. For `[1, 4, 7]` return 3. Use overlapping windows.

**Practice lab · Plain Rattle.** The compiler checks safety obligations. Test cases check the returned byte.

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

# 12 · Selection, sorting and binary search
Find a median, reason about ordered input and rank a reading.

## Selection and binary search
id: ordered_data
minutes: 10
summary: Keep just enough order to select a middle value or discard half a search range.
concepts: median, lower bound, binary search, tuples, duplicates

**Select the middle reading.** A single faulty sensor can distort an average. With 4, 250 and 5, the median is 5. Order the first two values using a tuple.

**Run the program** · `ordered_data`

```rattle
#[unconfined]
fn main() {
    let (a, b, c) = (4u8, 250u8, 5u8);
    let bounds = (a.min(b), a.max(b));
    let (lo, hi) = bounds;
    let middle = c.max(lo).min(hi);
    let bays = [2u8, 5, 5];
    let pos = bays.partition_point(|&v| v < 5);
    println!("{} {}", middle, pos);
}
```

**Expected output**

```text
5 1
```

**Step by step**

1. Order 4 and 250 into the pair `(lo, hi)`. The input order of those two readings no longer matters.
2. Clamp 5 to that interval with `max` and `min`. The result is the middle reading.
3. In the sorted bay array, only the first element is below 5. `partition_point` returns 1, the position immediately after that prefix.

**Try it.** Change the third reading to 255. Then change the search key to 6 and predict the position returned when no bay qualifies.

The tuple keeps two values together. The second `let` unpacks them. If the third reading is below the interval, the sorted order is `c, lo, hi`. If it is above, the order is `lo, hi, c`. Inside the interval it is `lo, c, hi`. Each case identifies the middle reading without computing a sum. A tie still has a well-defined middle value.

**Search a sorted sequence.** A lower bound is the first position whose value is at least the key. It can equal the length. Keep a half-open interval `[left, right)`. Everything before `left` is smaller than the key and everything from `right` onward is at least the key.

1. Pick `mid = left + (right - left) / 2` while the interval is nonempty.
2. If the middle value is smaller than the key, set `left = mid + 1`. Otherwise set `right = mid`.
3. At equality of the endpoints, return `left`. Each step shrinks the unknown range by roughly half, giving logarithmic time and constant extra space.

For `[2, 5, 5]` and key 5, start at index 1. Equality moves the right endpoint to 1. At index 0 the value 2 moves the left endpoint to 1. The answer is 1, the first match. For key 6 the answer is 3. With three entries the entire search fits in two comparisons.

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

## Find the first suitable bay
id: lower_bound
summary: Search sorted capacities in two comparisons and handle duplicates.
difficulty: hard
minutes: 15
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
    return Problem(slug="lower_bound", title="Find the first suitable bay", difficulty="hard",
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

**Run the program** · `sort_search`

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

**Try it.** Search for 5. Confirm that coincident boundaries describe an empty range.

For 3, the left and right boundaries are 0 and 2. For 5 they are both 2. The predicate must hold on a prefix and then stay false. A sorted input guarantees that shape here. In a contract, prove the ordering of the boundaries before subtracting them.

For one rank query, a linear count avoids the copy. For repeated queries on one batch, the usual comparison sort costs on the order of n log n up front and each binary search takes logarithmic time. The next lab asks you to implement the reusable sorted approach.

## Rank a sample among unsorted readings
id: sorted_rank
difficulty: medium
minutes: 12
summary: Find the left insertion boundary on an owned copy.
concepts: sort_unstable, partition_point, lower bound

Return the number of readings strictly smaller than `key`, capped at 255. Sort a copy and find the lower bound. For `[9, 3, 3, 7]` and key 3 return 0. For key 7 return 2.

**Practice lab · Plain Rattle.** The compiler checks safety obligations. Test cases check the returned byte.

### Hints
- Partitioning the original order can give a meaningless boundary.
- Use a strict predicate. A position is a usize, so limit it before conversion.

### Starter
```rattle
pub fn solve(data: &[u8], key: u8) -> u8 {
    let mut values = data.to_vec();
    values.sort_unstable();
    values.len().min(255) as u8
}
```

### Solution
```rattle
pub fn solve(data: &[u8], key: u8) -> u8 {
    let mut values = data.to_vec();
    values.sort_unstable();
    let pos = values.partition_point(|&x| x < key);
    pos.min(255) as u8
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

def reference(data, key):
    return min(255, sum(v < key for v in data))

def cases():
    return [dict(zip(['data', 'key'], values)) for values in [
        ([9, 3, 3, 7], 3),
        ([9, 3, 3, 7], 7),
        ([6, 1, 5, 2], 4),
        ([], 2),
        ([1, 2, 3], 255),
        ([0, 255], 0),
        ([5, 5, 5], 5),
        ([0] * 256, 1),
    ]]

def build():
    return Problem(slug="sorted_rank", title="Rank a sample among unsorted readings", difficulty="medium",
                   summary="Find the left insertion boundary on an owned copy.", params=['data', 'key'],
                   reference=reference, functional_cases=cases)
```

### Editorial
Sorting makes every smaller value precede every qualifying value. The first false predicate index is the smaller count. A 256-element slice can have a boundary of 256, so cap it before the cast.

```rattle
pub fn solve(data: &[u8], key: u8) -> u8 {
    let mut values = data.to_vec();
    values.sort_unstable();
    let pos = values.partition_point(|&x| x < key);
    pos.min(255) as u8
}
```

# 13 · Maps, sets, queues and heaps
Choose a collection by the operations and ordering your application needs.

## Index data by key
id: map_set
minutes: 10
summary: Choose between membership, frequency and sorted traversal.
concepts: HashMap, HashSet, BTreeMap, BTreeSet, entry

Suppose a scanner sends `[4, 2, 4, 9, 2]`. A set answers whether an ID appeared. A map can associate each ID with a count. After processing the prefix `[4, 2, 4]`, the set contains 2 and 4. The map records 4 twice and 2 once.

**Run the program** · `map_set`

```rattle
#[unconfined]
fn main() {
    let mut seen = std::collections::HashSet::new();
    let fresh = seen.insert(4u8);
    let repeated = !seen.insert(4u8);
    let mut counts = std::collections::HashMap::new();
    for id in [4u8, 2, 4] {
        let slot = counts.entry(id).or_insert(0u8);
        *slot = (*slot).saturating_add(1);
    }
    let fours = counts.get(&4).copied().unwrap_or(0);
    println!("{} {} {}", fresh, repeated, fours);
}
```

**Expected output**

```text
true true 2
```

**Step by step**

1. Insert 4 twice. The first insertion succeeds, and negating the second insertion result tells us that the ID repeated.
2. For each ID in the array, locate its map entry. Supply zero only on the first visit, then increment the stored byte.
3. Look up ID 4. Copy its counter out of the map so printing it does not depend on any iteration order.

**Try it.** Look up ID 7 instead. Which method supplies the fallback count?

The first insertion changes the set. The second finds a key already present and returns false. Neither lookup needs a scan of all prior events in the usual case.

`entry` selects a key, `or_insert` initializes a missing value and returns an exclusive reference to the stored value. Updating `*slot` changes the map. A read-only `get(&key)` gives an optional shared reference. Finish using a borrowed slot before modifying the map elsewhere.

| Need | Container | Cost model |
|---|---|---|
| Unordered membership | `HashSet` | Expected constant time per lookup |
| Counts or records by key | `HashMap` | Expected constant time per lookup |
| Traverse keys in order | `BTreeSet` or `BTreeMap` | Logarithmic tree lookup |
| A tiny dense byte domain | A 256-entry array | Direct indexing with a bounds proof |

Hash table iteration order is unsuitable as a tie breaker. Handle first occurrence during the scan or define a comparison. For untrusted keys, review the [standard library’s hashing guidance](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/library/std/README.md) before choosing a hasher.

## Find the first repeated ID
id: first_duplicate
difficulty: medium
minutes: 10
summary: Detect a repeated key in encounter order.
concepts: HashSet, insert, early exit

Return the first ID whose second occurrence you reach, or `fallback` when all are distinct. For `[8, 3, 3, 8]` return 3. Zero is a real ID.

**Practice lab · Plain Rattle.** The compiler checks safety obligations. Test cases check the returned byte.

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

## Count the busiest scanner
id: histogram
difficulty: medium
minutes: 12
summary: Update a frequency table and reduce the counts.
concepts: HashMap, entry, values, histogram

Each reading is a scanner ID. Return the largest frequency of any ID, capped at 255. For `[7, 2, 7, 7, 2]` return 3. An empty input gives 0. Ties need no special order.

**Practice lab · Plain Rattle.** The compiler checks safety obligations. Test cases check the returned byte.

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

**Run the program** · `worklists`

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

**Try it.** Insert a final 6 into all three containers. Which policy changes its first choice?

All these removals return `Option` because an empty container has no next item. Use `last`, `front` or `peek` for a shared look without removal. Stack and queue operations at these ends are amortized constant time. Heap removal typically takes logarithmic time. Heap storage is only partially ordered. Iterating the storage does not produce a sorted stream.

**Recognize nesting.** For a nested event stream, every close must match the most recent unmatched open. Push each opening kind onto a stack. A close on an empty stack or a close of the wrong kind rejects the stream. After the final event, the stack must be empty. Counting opens and closes cannot detect crossed pairs.

## Validate nested loading events
id: stack_check
difficulty: medium
minutes: 13
summary: Match each closing event to the latest unmatched opening.
concepts: Vec, stack, match guards

Event 1 opens a bay and 3 closes it. Event 2 opens a container and 4 closes it. Return 1 for a well-nested stream and 0 for mismatches, leftover openings or unknown events. `[1, 2, 4, 3]` is valid. `[1, 2, 3, 4]` is crossed. Empty input is valid.

**Practice lab · Plain Rattle.** The compiler checks safety obligations. Test cases check the returned byte.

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

## Serve a waiting line
id: dispatch_queue
difficulty: medium
minutes: 10
summary: Apply arrivals and departures in a single scan.
concepts: VecDeque, FIFO, Option

Nonzero bytes are incoming truck IDs. Zero serves the oldest waiting truck if one exists. After the events, return the next waiting ID or `fallback`. For `[4, 9, 0, 2]` return 9.

**Practice lab · Plain Rattle.** The compiler checks safety obligations. Test cases check the returned byte.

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

## Find the next priority after k removals
id: priority_queue
difficulty: medium
minutes: 12
summary: Return a descending rank while preserving duplicate priorities.
concepts: BinaryHeap, priority queue, order statistics

Queue all priorities, remove the largest `rank` times and return the next largest. Return 0 when exhausted. For `[4, 9, 9, 2]`, ranks 0, 1, 2 and 4 yield 9, 9, 4 and 0. Use a max heap.

**Practice lab · Plain Rattle.** The compiler checks safety obligations. Test cases check the returned byte.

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

# 14 · Project · A dock controller
Write a policy, spot a weak contract and prove two inventory updates.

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

**Run the program** · `admission_policy`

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

**Try it.** Try a starting stock of 10. Then consider why always returning zero would fail the original example.

In a larger program you could put a bound in a `ghost` field of a struct. It contributes a proof obligation whenever the struct is built or changed, without occupying space in the running program. Here the two snapshots make the bound visible at the function boundary.

## Reject a weak specification
id: refusal_check
summary: Find a counterexample to a proposed admission policy.
minutes: 3
difficulty: medium
concepts: postconditions, counterexamples

A proposed contract only demands `used.new ≤ capacity` and `used.new ≡ used.old + result`. Which implementation passes these two requirements for every valid input but violates the policy?

### Choices
- [x] Return 0 and leave the inventory unchanged.
- [ ] Return the offer and always add the whole offer.
- [ ] Update the inventory by one but return zero.

### Explanation
With 6 of 10 slots occupied and an offer of 3, refusing all three keeps both weak clauses true. Requiring the minimum of the offer and the available space excludes this counterexample.

## Project · Admit a batch and issue a receipt
id: admit_batch
summary: Update the borrowed count and report the largest batch that fits.
difficulty: hard
minutes: 16
concepts: invariants, contracts, bounded updates

Implement one admission decision. The caller lends the occupied count, supplies capacity and offers a batch. Return the number accepted. Update the borrowed byte by exactly the accepted amount. The caller guarantees the starting count is valid.

The harness shows `[accepted, final use]`. With `(used, capacity, offered) = (6, 10, 8)`, expect `[4, 10]`. With `(250, 254, 255)`, expect `[4, 254]`. Test a full dock and a zero offer too. Can you justify both arithmetic operations without computing an overflowing sum?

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
    return Problem(slug="admit_batch", title="Project · Admit a batch and issue a receipt", difficulty="hard",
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

## Project · Dispatch and refill in one call
id: dock_shift
summary: Combine shipment and admission while preserving the capacity bound.
difficulty: hard
minutes: 20
concepts: API design, invariants, conservation, composition

The morning shift must ship an exact order before unloading the next truck. The caller guarantees that the inventory fits the dock and covers the order. Return the incoming amount accepted, store the final inventory and leave no usable space idle while crates are waiting.

For `(used, capacity, order, offered) = (9, 10, 4, 8)`, shipping leaves 5, so accept 5 and finish with `[5, 10]`. A second shift starting from that 10 with order 3 and offer 1 returns `[1, 8]`. Check both calls. Also try replacing an entire full dock of 255 crates in a single shift.

The second clause balances the books. The old stock plus accepted crates can exceed 255 in the specification. Choose an order of operations that keeps every executable intermediate in range.

### Hints
- If the order is zero, this reduces to the admission lab. Otherwise the shipment creates extra room.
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
    return Problem(slug="dock_shift", title="Project · Dispatch and refill in one call", difficulty="hard",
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

# 15 · Project · File I/O and a journal importer
Read an instrument log, reject malformed lines and save the accepted readings as binary data.

## Open a file and keep the error
id: file_api
minutes: 12
summary: Read raw bytes and distinguish missing input from an empty file.
concepts: std::fs, Result, paths, binary I/O

A field device leaves one reading per line. The operator needs to know if a device produced an empty log or if its file never arrived. Begin by preserving that distinction.

`write` creates a file or replaces its contents. The bytes below spell `42` followed by a line feed (LF, byte 10).

**Run the program** · `file_api`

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

**Try it.** Change only the read path to a missing name. Then restore the path and write an empty slice to see the difference.

The path names a file. Its contents are a `Vec<u8>`. `read` accepts arbitrary bytes, even invalid UTF-8. `read_to_string` would require valid UTF-8 throughout. A small file fits in memory. For a large journal, open `std::fs::File` and consume chunks with `std::io::Read` or lines with `BufRead`.

**On the board**, the driver creates a file from the byte list in the case and passes its path as `input: &str`. Enter `null` for a missing file. Keep `#[unconfined]` for the I/O boundary and use the supplied path. The scratch files disappear after the run. You only submit `solve`.

## Read a device journal
id: read_journal
difficulty: easy
minutes: 10
summary: Preserve the difference between an empty file and a failed read.
concepts: std::fs::read, match, Vec

1. Call `std::fs::read(input)` on the supplied path.
2. On success return a zero byte followed by every original byte. On failure return just `[1]`.
3. Compare `null`, `[]` and `[0,255]`. They produce `[1]`, `[0]` and `[0,0,255]` respectively.

**Practice lab · Plain Rattle.** The compiler checks safety obligations. The grader compares observable results with test cases.

### Hints
- Match Ok(bytes) and Err(_) directly.
- Start with vec![0u8] and extend it with the file contents.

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

## From text records to a binary file
id: journal_format
minutes: 12
summary: Separate line validation from file operations.
concepts: split, validation, parsing, std::fs::write

The device promises unsigned decimal numbers, one per line. A damaged line should not spoil its neighbors. Define the format precisely before writing the importer.

| Input row | Action | Reason |
|---|---|---|
| `007` | append byte 7 | leading zeros are allowed |
| `0` | append byte 0 | zero is data |
| empty | skip | separator only |
| `+7` or `7 ` | reject | only ASCII digits are allowed |
| `256` | reject | outside the byte range |

**1. Split before decoding.** `bytes.split(|&b| b == 10)` yields slices without LF. A trailing LF leaves an empty slice. Skip it first. `all` is true on empty input.

**2. Check the spelling, then the range.** Require `row.iter().all(|b| b.is_ascii_digit())`. Parse each valid row independently with `std::str::from_utf8(row)` and `text.parse::<u8>()`. A failed conversion rejects that row. Leave spaces and carriage returns intact so they fail the digit check.

**3. Export bytes.** Given `12\n?\n0`, the file should contain `[12,0]` and the rejection count should be 1. Writing the text `12` would emit two bytes, 49 and 50. `std::fs::write(output, &values)` writes the compact vector directly.

**Run the program** · `journal_format`

Use a fresh working directory. This example creates or overwrites `readings.bin`.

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

1. Split the sample into three rows at byte 10. The middle row contains a question mark, so the digit check skips it.
2. Parse the two valid rows. The characters 1 and 2 produce a single byte with value 12. The final row contributes 0.
3. Write the two bytes to `readings.bin` and read them back. The printout shows what was actually saved.

**Try it.** Replace the question mark with `256`. This time the row passes the digit check. Which conversion rejects it?

**Debugging drill.** Run the parser on `[49,10,255,10,50]`. If both good readings disappear, look for a UTF-8 conversion applied to the entire file.

## Parse a batch of readings
id: journal_rows
difficulty: medium
minutes: 15
summary: Retain valid readings in input order.
concepts: split, ASCII, parse, Vec

1. Split `data` on LF (10). Ignore empty rows.
2. Keep rows consisting entirely of ASCII digits whose decimal value fits in 0 through 255. Allow leading zeros. Discard all other rows.
3. Return the accepted bytes in order, including repeats. `007\n\n256\n0\n` becomes `[7,0]`.

**Practice lab · Plain Rattle.** The compiler checks safety obligations. The grader compares observable results with test cases.

### Hints
- Check the bytes before parsing. A numeric parser may allow a plus sign.
- Nested if let Ok(...) expressions let the loop continue after either kind of error.

### Starter
```rattle
pub fn solve(data: &[u8]) -> Vec<u8> {
    let mut values = Vec::new();
    for row in data.split(|&b| b == 10) {
        // Check the spelling and parse one row.
    }
    values
}
```

### Solution
```rattle
pub fn solve(data: &[u8]) -> Vec<u8> {
    let mut values = Vec::new();
    for row in data.split(|&b| b == 10) {
        if row.is_empty() || !row.iter().all(|b| b.is_ascii_digit()) { continue; }
        if let Ok(text) = std::str::from_utf8(row) {
            if let Ok(n) = text.parse::<u8>() { values.push(n); }
        }
    }
    values
}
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
    ]]

def build():
    return Problem(slug="journal_rows", title="Parse a batch of readings", difficulty="medium",
                   summary="Retain valid readings in input order.", params=['data'],
                   reference=reference, functional_cases=cases)
```

### Editorial
Each iteration borrows a slice of the original input. The parser checks range for us. Only a successful conversion appends a byte.

```rattle
pub fn solve(data: &[u8]) -> Vec<u8> {
    let mut values = Vec::new();
    for row in data.split(|&b| b == 10) {
        if row.is_empty() || !row.iter().all(|b| b.is_ascii_digit()) { continue; }
        if let Ok(text) = std::str::from_utf8(row) {
            if let Ok(n) = text.parse::<u8>() { values.push(n); }
        }
    }
    values
}
```

## Export the journal and count rejections
id: journal_export
difficulty: hard
minutes: 22
summary: Create a binary output file and return an import status.
concepts: file I/O, binary data, errors

1. Read `input`. Reuse the parser from the previous exercise inside this function. Rows are LF-separated decimal ASCII bytes in 0 through 255. Ignore empty rows. Count every nonempty invalid row once.
2. Write the accepted values to `output` in order, even when the vector is empty. Return the rejected row count. If the read failed, write an empty file and return 255.
3. The grader reads your output back. It displays `[status, file_bytes]`. For `7\nbad\n3\n` expect `[1,[7,3]]`. For `null` expect `[255,[]]`.

Each input is at most 256 bytes, so at most 128 nonempty rows can be rejected. The driver supplies a writable output path. For this exercise you can unwrap the write. In an application, return the write error to the caller.

**Practice lab · Plain Rattle.** The compiler checks safety obligations. The grader compares observable results with test cases.

### Hints
- Keep the vector and counter outside the match so both paths reach the write.
- After accepting a row, continue immediately. The remaining nonempty rows are rejects.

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
    return Problem(slug="journal_export", title="Export the journal and count rejections", difficulty="hard",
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

# 16 · Project · Networking with UDP and TCP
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

**Run the program** · `datagrams`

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

**Try it.** Remove the reading from the packet. Check that only two bytes appear in the received slice.

**Trace a malformed beacon.** A valid beacon contains version, sensor ID and reading. After receiving `[1,42]` into a zero-filled buffer, the third slot contains 0. Reporting sensor 42 with reading 0 would invent data. Check the count before reading any field.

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

**Practice lab · Plain Rattle.** The compiler checks safety obligations. The grader compares observable results with test cases.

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

## Frame a TCP request and send a reply
id: streams
minutes: 14
summary: Handle a byte stream whose read boundaries may move.
concepts: TCP, TcpStream, Read, Write, framing, EOF

TCP delivers bytes in order. A sender can make two writes and a receiver can observe one read, three reads or many more. Our client sends a sequence of frames and closes its writing half to mark the end of one request. A frame begins with one length byte followed by exactly that many readings.

**1. Walk the buffer by hand.** Try `[2,4,9,0,1,3]`.

| Length | Payload | Peak | Remaining bytes |
|---|---|---|---|
| 2 | 4, 9 | 9 | 0, 1, 3 |
| 0 | empty | 0 | 1, 3 |
| 1 | 3 | 3 | empty |

`split_first()` removes the length byte. Compare the length with the remaining slice before using `split_at`. Even an empty frame consumes a header. If any payload is short, discard the whole reply.

**2. Connect the service.** The test client connects to a `TcpListener` bound to an ephemeral loopback port. The driver accepts the connection, sends the request and calls `shutdown(Write)` on the client. Your function receives the server’s `TcpStream`. The client can still read your response.

**3. Reply once.** Validate all frames first. `std::io::Write::write_all(&mut stream, &reply)` handles short writes. When the server stream drops, the client can finish reading. Remove the client’s half-close on paper and trace the deadlock. Each side would wait for more bytes.

**Run the program** · `streams`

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

**Try it.** Change the header from 2 to 3 without adding another reading. Predict what the client receives. The exercise extends this single-frame protocol to multiple frames.

Only use this read-to-EOF design for a bounded, one-request connection. A persistent service needs its own request boundary, size limit and timeout.

## Decode a stream of sensor frames
id: decode_frames
difficulty: medium
minutes: 16
summary: Extract one peak per complete frame or reject the entire request.
concepts: split_first, split_at, validation

1. Read a length byte and then exactly that many payload bytes. Repeat to the end of `data`.
2. Append the maximum of each payload, using 0 for an empty frame.
3. Return an empty vector for an empty request or any truncation. `[1,8,2,3]` is invalid even though its first frame is complete. `[1,8,0]` gives `[8,0]`.

**Practice lab · Plain Rattle.** The compiler checks safety obligations. The grader compares observable results with test cases.

### Hints
- Convert the length to usize before comparing with rest.len().
- Check availability before splitting. Advance to the tail after each frame.

### Starter
```rattle
pub fn solve(data: &[u8]) -> Vec<u8> {
    let mut input = data;
    let mut output = Vec::new();
    while let Some((&size, rest)) = input.split_first() {
        // Validate, split and append the peak.
        input = rest;
    }
    output
}
```

### Solution
```rattle
pub fn solve(data: &[u8]) -> Vec<u8> {
    let mut input = data;
    let mut output = Vec::new();
    while let Some((&size, rest)) = input.split_first() {
        if rest.len() < size as usize { return Vec::new(); }
        let (frame, tail) = rest.split_at(size as usize);
        output.push(frame.iter().copied().max().unwrap_or(0));
        input = tail;
    }
    output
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
    return Problem(slug="decode_frames", title="Decode a stream of sensor frames", difficulty="medium",
                   summary="Extract one peak per complete frame or reject the entire request.", params=['data'],
                   reference=reference, functional_cases=cases)
```

### Editorial
Each step consumes the header and its payload. The guard prevents an invalid slice boundary. Early return discards all earlier peaks if a later frame is incomplete.

```rattle
pub fn solve(data: &[u8]) -> Vec<u8> {
    let mut input = data;
    let mut output = Vec::new();
    while let Some((&size, rest)) = input.split_first() {
        if rest.len() < size as usize { return Vec::new(); }
        let (frame, tail) = rest.split_at(size as usize);
        output.push(frame.iter().copied().max().unwrap_or(0));
        input = tail;
    }
    output
}
```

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

**Practice lab · Plain Rattle.** The compiler checks safety obligations. The grader compares observable results with test cases.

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

# 17 · Threads and borrowed data
Spawn owned work and join two calculations over borrowed slices.

## Spawn work and join it
id: thread_lifecycle
minutes: 12
summary: Follow ownership and completion across a thread boundary.
concepts: thread, spawn, move, JoinHandle, Send, Sync

A thread can make progress independently of its caller. A closure describes the work. Its captures are the input, and its final expression supplies the output. In plain Rattle, joining a thread returns the worker’s value directly.

**Run the program** · `thread_lifecycle`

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

**Try it.** Swap the two inputs. Which thread now produces the larger value?

For readings 9 and 4, the worker produces 10 and the caller computes 5. Either computation may finish first. The caller uses the worker’s answer only after joining. Calling `join` immediately after `spawn` would remove the opportunity to overlap useful work. Dropping the handle detaches the worker, so keep the handle when the result matters.

**Decide what crosses the boundary.** `move` captures values by value. A byte can be copied. Moving a vector transfers its ownership. Moving a reference only transfers the reference, so it cannot make borrowed local storage live forever. An independently spawned worker must own its data or use references with sufficient lifetime. `Send` concerns transferring a value to another thread. `Sync` concerns sharing a reference across threads.

**Know the limits.** In plain Rattle a panic aborts the process. A normal join may block, and these practice functions do not establish deadlock freedom. The two-thread examples use tiny inputs so their answers are easy to trace. Thread startup will usually dominate the work at that scale. For a real workload, measure against a sequential version and limit the number of workers.

## Overlap two independent calculations
id: spawn_job
difficulty: medium
minutes: 12
summary: Spawn a worker, use the caller and combine both results.
concepts: spawn, move, join, closure

Spawn a worker to double `a` with saturation. While it runs, compute `b / 2` locally. Join and return the saturated sum of those two results. For `(12, 9)` return 28. Keep the local calculation between spawn and join.

**Practice lab · Plain Rattle.** The compiler checks safety obligations. Test cases check the returned byte.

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
    return Problem(slug="spawn_job", title="Overlap two independent calculations", difficulty="medium",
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
minutes: 10
summary: Combine results without shared mutation.
concepts: thread::join, split_at, associative reduction, borrowing

When work must borrow from a caller, `std::thread::join` runs two closures and waits for both before returning a pair. The two outputs occupy argument order, independent of completion order.

**Run the program** · `parallel_slices`

```rattle
#[unconfined]
fn main() {
    let data: &[u8] = &[8, 4, 9, 2, 6];
    let mid = data.len() / 2;
    let (left, right) = data.split_at(mid);
    let (a, b) = std::thread::join(
        || left.iter().copied().min(),
        || right.iter().copied().min(),
    );
    println!("{:?} {:?}", a, b);
}
```

**Expected output**

```text
Some(4) Some(2)
```

**Step by step**

1. Divide the length 5 by 2 to get the split index 2. The left slice holds 8 and 4. The right holds 9, 2 and 6.
2. Each closure borrows one slice and searches for its minimum. The results are optional because a slice might be empty.
3. The join waits for both closures. Its pair places the left minimum first even if the right closure finished earlier.

**Try it.** Use a one-element slice. Predict which minimum will be `None`.

The split is safe because half the length cannot exceed the length. At length five, the halves have lengths two and three. At length one the first half is empty. Each minimum is an `Option<u8>`. A merge must account for missing answers or choose an identity that is valid for the domain.

A parallel reduction works when combining local summaries gives the same result as processing the original data. Maximum is associative and 0 is its identity for bytes. For averages, averaging two local means loses information when the halves have different sizes. Carry a sum and a count instead.

**Estimate the work.** Both workers together visit n elements. With enough cores and equal halves the longest scan visits roughly n/2 elements. The split and merge still cost time. Splitting into one worker per reading would increase overhead and resource use.

## Reduce two slices concurrently
id: parallel_peak
difficulty: hard
minutes: 15
summary: Borrow halves, reduce them independently and merge the partial answers.
concepts: thread::join, split_at, maximum

Split `data` at half its length, compute a maximum per half with `std::thread::join` and return the larger maximum. Use 0 for an empty half. On `[9, 1, 4, 7, 8]` the answers are 9 and 8. Empty input returns 0.

**Practice lab · Plain Rattle.** The compiler checks safety obligations. Test cases check the returned byte.

### Hints
- The closures can borrow the slices because the call waits for both.
- Use `iter().copied().max().unwrap_or(0)` inside each closure.

### Starter
```rattle
pub fn solve(data: &[u8]) -> u8 {
    let (left, right) = data.split_at(data.len() / 2);
    let (a, b) = std::thread::join(
        || left.first().copied().unwrap_or(0),
        || right.first().copied().unwrap_or(0),
    );
    a.max(b)
}
```

### Solution
```rattle
pub fn solve(data: &[u8]) -> u8 {
    let (a, b) = data.split_at(data.len() / 2);
    let (x, y) = std::thread::join(
        || a.iter().copied().max().unwrap_or(0),
        || b.iter().copied().max().unwrap_or(0),
    );
    x.max(y)
}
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
    return Problem(slug="parallel_peak", title="Reduce two slices concurrently", difficulty="hard",
                   summary="Borrow halves, reduce them independently and merge the partial answers.", params=['data'],
                   reference=reference, functional_cases=cases)
```

### Editorial
The disjoint halves cover all inputs. Max of their maxima is the global maximum, including the case where one summary is the neutral value. Both readers borrow immutable data and communicate only through their results.

```rattle
pub fn solve(data: &[u8]) -> u8 {
    let (a, b) = data.split_at(data.len() / 2);
    let (x, y) = std::thread::join(
        || a.iter().copied().max().unwrap_or(0),
        || b.iter().copied().max().unwrap_or(0),
    );
    x.max(y)
}
```

# 18 · Shared state, atomics and channels
Protect updates with a lock, exchange messages and close a channel cleanly.

## Shared ownership and critical sections
id: shared_state
minutes: 13
summary: Explain why the entire read–modify–write operation belongs under one guard.
concepts: Arc, Mutex, guards, deadlock, lock order

Two workers add 4 and 7 to a shared zero. If both read zero before either writes, the final result could be 4 or 7. This is a lost update. Protecting each individual read and write separately still allows that interleaving.

**Run the program** · `shared_state`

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

**Try it.** Replace 7 with 253. Trace both possible orders using the saturation rule.

`Arc` counts owners across threads. Its clone points to the same allocation. `Mutex` controls access to the inner byte. In plain Rattle `lock()` yields a guard directly. Dereferencing the guard accesses the protected data. The guard’s scope covers the full read, computation and write. The inner braces release the parent’s guard before joining.

**Trace a deadlock.** If the parent kept a guard while joining and the child needed that lock, the parent would wait for the child and the child for the parent. Keep unrelated work outside the lock. If several locks are necessary, establish a consistent acquisition order. A standard mutex alone gives no progress guarantee. Rattle also supports leveled locks, with additional proof obligations for their order and release. See the [verified counter](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/tests/programs/counter/src/main.rt).

## Repair a lost update
id: shared_count
difficulty: hard
minutes: 18
summary: Accumulate two contributions without overwriting one.
concepts: Arc, Mutex, join, critical section

Two threads add `a` and `b` to one shared byte. Repair the starter so every schedule yields their saturated sum. Keep one Arc, clone its handle for the worker and hold each guard across its whole update. For `(9, 7)` return 16. Release the caller’s guard before joining.

**Practice lab · Plain Rattle.** The compiler checks safety obligations. Test cases check the returned byte.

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
    return Problem(slug="shared_count", title="Repair a lost update", difficulty="hard",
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

## Atomic state or a stream of messages
id: atomics_channels
minutes: 12
summary: Choose synchronization based on what the receiver must observe.
concepts: atomics, Ordering, channels, mpsc, shutdown

When the entire shared state is one peak byte, a single atomic read–modify–write can replace a lock. `AtomicU8::new(3)` starts it at 3. `fetch_max(candidate, order)` records the larger value atomically and returns the **previous** value. `load(order)` reads the current one. Use `std::sync::atomic::Ordering::SeqCst` in this exercise. Even with that ordering a separate load, comparison and store would still be three operations. An atomic byte alone cannot preserve an invariant across several fields.

**When every item matters**, send messages. A producer owns a sender and a consumer owns a receiver. Rattle exposes `std::sync::mpsc` in its Rust dialect. The channel lab starts with `#![dialect(Rust)]`. It still runs through the Rattle compiler. The dialect changes some APIs. Its thread handle returns a Result from `join`, and the sender and receiver also report failure with Result.

**Run the program** · `atomics_channels`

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

**Try it.** Send 2 after 7 in the same worker. Predict how the last message and the peak diverge.

The worker owns the only sender. After it exits and the queue drains, `recv` reports disconnection and the loop ends. If the parent retained a sender clone, the receiver could wait forever. The example unwraps send because the parent keeps the receiver alive. A reusable service should explicitly handle consumer shutdown. An unbounded queue may consume growing memory when producers outpace a consumer. In production, decide on a queue limit and a policy for overload.

## Record a peak atomically
id: atomic_peak
difficulty: hard
minutes: 14
summary: Update one statistic from two concurrent writers.
concepts: AtomicU8, fetch_max, SeqCst

Create a shared atomic byte initially zero. Use two closures in `std::thread::join`, one for each candidate. Publish each candidate with `fetch_max` and return the final load. For `(11, 3)` and `(3, 11)` return 11. Do not depend on which closure finishes first.

**Practice lab · Plain Rattle.** The compiler checks safety obligations. Test cases check the returned byte.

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

## Collect qualifying messages until disconnect
id: channel_job
difficulty: hard
minutes: 18
summary: Move the sender into a worker and drain the channel.
concepts: mpsc, Rust dialect, recv, while let

Use the supplied Rattle Rust dialect header. Move an owned copy of the input into a producer. Send only bytes greater than or equal to `floor`. In the caller receive until disconnection, then join the producer and return the saturated sum. For `[8, 2, 6]` and floor 6 return 14. The no-match case must terminate.

**Practice lab · Rattle’s Rust dialect.** The compiler checks safety obligations. Test cases check the returned byte.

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

# 19 · Project · A multithreaded scanner report
Deduplicate two feeds, then build a bounded two-worker pipeline with deterministic output.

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

**Run the program** · `merge_design`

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

**Try it.** Move the repeated 7 to a different partition and add another zero. Check that neither change affects the report.

**Plan the checks before coding.** Compare the answer for a batch with its reversal and with two copies concatenated. Adding a zero anywhere must leave the count unchanged. Adding one ID absent from both halves must increase it by one. Moving the partition must not change the result. These properties exercise cases that a single happy-path example misses.

The next task combines the borrowing, iterator, collection and thread APIs from earlier chapters. Its tests observe the returned value. Review your own implementation for two independent workers and a merge after the join, since an equivalent sequential answer has the same output.

## Project · Merge two scanner feeds
id: parallel_distinct
difficulty: hard
minutes: 25
summary: Build a parallel distinct counter that handles overlapping partitions.
concepts: BTreeSet, thread::join, filter, collect, union

Split a borrowed byte slice at its midpoint. Run two workers with `std::thread::join`. Each should return an owned set of nonzero IDs. Merge the sets and return the distinct count. For `[2, 2, 7, 7, 3, 0]` return 3. Empty or all-zero input gives 0. The maximum answer is 255. Use a local helper for the repeated scan.

**Practice lab · Plain Rattle.** The compiler checks safety obligations. Test cases check the returned byte.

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
    return Problem(slug="parallel_distinct", title="Final project · Merge two scanner feeds", difficulty="hard",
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

**1. Partition the input.** Split `[2,9,8,1,7]` at `len / 2`. With limit 7, left reports `[1,1]` and right reports `[1,2]`. Use `enumerate()` to tag the results with IDs 0 and 1. Give each spawned closure an owned vector and a cloned sender.

**2. Bound the queue.** `std::sync::mpsc::sync_channel(1)` holds one queued result. A second sender may block until the receiver takes the first item. That pressure limits how far producers can get ahead of the consumer.

**3. Trace shutdown.** Drop the parent’s sender after launching the workers. Drain the receiver until all senders have gone away, then join both handles to surface any worker panic.

**4. Restore order.** If the right worker finishes first, the rows arrive as `[(1,1,2),(0,1,1)]`. Sort by the first field before flattening the counts. The report is always `[1,1,1,2]`.

**Run the program** · `worker_pool`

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

**Try it.** Add one reading to the left zone. Check the new sizes before replacing lengths with threshold counts in the exercises.

**Deadlock drill.** Draw the queue after the first message. If the parent joins both workers before receiving, the second send can wait forever. If the parent keeps its sender, the receiver can wait forever for disconnection. This lab uses Rattle’s Rust dialect for automatic cleanup of the captured senders.

## Summarize one scanner zone
id: shard_counts
difficulty: easy
minutes: 10
summary: Compute the two counters one worker will own.
concepts: threshold, saturated counters, partition

1. Count readings strictly below `limit` and readings at or above it.
2. Return `[low,high]`. Cap each count independently at 255.
3. Check `[2,9,8,1,7]` with limit 7. The answer is `[2,3]`. Move the limit to 8 and predict which counter changes.

**Practice lab · Plain Rattle.** The compiler checks safety obligations. The grader compares observable results with test cases.

### Hints
- Include equality in the high group.
- Use saturating_add for each increment. A slice may contain 256 elements.

### Starter
```rattle
pub fn solve(data: &[u8], limit: u8) -> Vec<u8> {
    let mut low = 0u8;
    let mut high = 0u8;
    // Classify each reading once.
    vec![low, high]
}
```

### Solution
```rattle
pub fn solve(data: &[u8], limit: u8) -> Vec<u8> {
    let mut low = 0u8;
    let mut high = 0u8;
    for &v in data {
        if v < limit { low = low.saturating_add(1); }
        else { high = high.saturating_add(1); }
    }
    vec![low, high]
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
    return Problem(slug="shard_counts", title="Summarize one scanner zone", difficulty="easy",
                   summary="Compute the two counters one worker will own.", params=['data', 'limit'],
                   reference=reference, functional_cases=cases)
```

### Editorial
Exactly one counter advances per sample. Counting locally avoids locking a shared counter on every reading.

```rattle
pub fn solve(data: &[u8], limit: u8) -> Vec<u8> {
    let mut low = 0u8;
    let mut high = 0u8;
    for &v in data {
        if v < limit { low = low.saturating_add(1); }
        else { high = high.saturating_add(1); }
    }
    vec![low, high]
}
```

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

**Practice lab · Rattle’s Rust dialect.** The compiler checks safety obligations. The grader compares observable results with test cases.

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

# 20 · Futures and async control flow
Drive a ready future, then trace a task through suspension and completion.

## Suspension, polling and wakeups
id: async_control
minutes: 12
summary: Distinguish a suspended task from a running thread.
concepts: async, await, Future, Pin, Poll, Waker

An `async` block creates a future. Creating it does not start a thread. The future stores enough state to resume its computation. An executor drives it by calling `poll`. Inside the block, `.await` waits for another future. If the child is already ready, the enclosing computation may continue in the same poll.

**Run the program** · `async_control`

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

**Try it.** Change the ready value to 254. Which part of the program determines what happens at the byte limit?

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

## Poll an immediately ready calculation
id: poll_once
difficulty: hard
minutes: 16
summary: Await a ready value and drive its parent future once.
concepts: Future, Pin, Poll, async move

Complete the async block so it awaits `std::future::ready(a)` and adds `b` with saturation. Complete the poll match to return the ready byte, using 0 for Pending. For `(250, 10)` return 255. Keep the supplied single poll.

**Practice lab · Plain Rattle.** The compiler checks safety obligations. Test cases check the returned byte.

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
    return Problem(slug="poll_once", title="Poll an immediately ready calculation", difficulty="hard",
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

**Run the program** · `poll_states`

```rattle
#[unconfined]
fn main() {
    let mut remaining = 2u8;
    let job = std::future::poll_fn(|cx| {
        if remaining == 0 { return std::task::Poll::Ready(1u8); }
        remaining = remaining.saturating_sub(1);
        cx.waker().wake_by_ref();
        std::task::Poll::Pending
    });
    let mut job = std::pin::pin!(job);
    let mut cx = std::task::Context::from_waker(std::task::Waker::noop());
    let mut trace = Vec::new();
    for _ in 0..3 {
        match std::future::Future::poll(job.as_mut(), &mut cx) {
            std::task::Poll::Pending => trace.push(0),
            std::task::Poll::Ready(v) => {
                trace.push(v);
                break;
            },
        }
    }
    println!("{:?}", trace);
}
```

**Expected output**

```text
[0, 0, 1]
```

**Step by step**

1. Keep a single counter outside the closure and pin the future once. The first poll reduces 2 to 1, requests a wake and suspends.
2. The next poll resumes with 1, reduces it to 0 and suspends again. Record one zero for each suspension.
3. The final poll sees zero on entry and returns 1. Record it and stop. The manual loop supplies the next turn even though the waker ignores the notification.

**Try it.** Set the initial counter to 1 and keep the same loop bound. Explain why the loop exits early.

| Poll | Counter on entry | Action | Trace byte |
|---|---|---|---|
| 1 | 2 | decrement, request another poll, suspend | 0 |
| 2 | 1 | decrement, request another poll, suspend | 0 |
| 3 | 0 | return the answer | 1 |

**Drive it manually.** Pin the future once and pass `job.as_mut()` to each poll. Recreating the future inside the loop can reset its progress. Stop immediately after `Ready`. Polling again after completion is outside the future’s contract.

**Try zero turns.** Even an immediately ready future needs an initial poll. The loop therefore allows `rounds` pending results plus one ready result. `Waker::noop()` discards notifications in this manually stepped trace. The next project installs a waker that records them.

## Record every suspension
id: yield_trace
difficulty: medium
minutes: 16
summary: Implement a self-waking countdown and capture its trace.
concepts: Future, poll_fn, pin, Waker

1. Build a future that requests another poll and yields `Pending` exactly `rounds` times, then returns `Ready(1u8)`.
2. Pin once. Poll at most `rounds + 1` times. Append 0 for each suspension and 1 at completion, then stop.
3. For 2 return `[0,0,1]`. For 0 return `[1]`. Test 255 without overflowing the loop bound.

**Practice lab · Plain Rattle.** The compiler checks safety obligations. The grader compares observable results with test cases.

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

# 21 · Project · An async retry dispatcher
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

**Run the program** · `retry_policy`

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

**Try it.** Put a zero immediately before the 4. Does reaching zero budget force the loop to stop?

**Test the boundary.** With zero budget, `[0,0,1,0]` still schedules two attempts. Checking `remaining == 0` at the top of the loop would lose both.

The lab models time in logical ticks. You can reproduce every suspension without sleeping, waiting on an external service or relying on a particular CPU speed.

## Plan retries before the deadline
id: retry_plan
difficulty: easy
minutes: 10
summary: Keep the longest affordable prefix of a retry queue.
concepts: control flow, prefix, subtraction

1. Process delays in order. Accept a delay if it fits in the remaining budget and deduct it.
2. Stop on the first delay that would exceed the budget. Return all accepted delays in order.
3. Test `[2,0,1,4]` with budget 3 for `[2,0,1]` and `[9,1]` with budget 3 for `[]`.

**Practice lab · Plain Rattle.** The compiler checks safety obligations. The grader compares observable results with test cases.

### Hints
- Guard the subtraction first.
- Only a delay strictly greater than the remaining budget forces a stop.

### Starter
```rattle
pub fn solve(data: &[u8], budget: u8) -> Vec<u8> {
    let mut remaining = budget;
    let mut result = Vec::new();
    // Consume the affordable prefix.
    result
}
```

### Solution
```rattle
pub fn solve(data: &[u8], budget: u8) -> Vec<u8> {
    let mut remaining = budget;
    let mut result = Vec::new();
    for &delay in data {
        if delay > remaining { break; }
        remaining = remaining - delay;
        result.push(delay);
    }
    result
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
    return schedule(data, budget)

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
    return Problem(slug="retry_plan", title="Plan retries before the deadline", difficulty="easy",
                   summary="Keep the longest affordable prefix of a retry queue.", params=['data', 'budget'],
                   reference=reference, functional_cases=cases)
```

### Editorial
Checking the next delay against the remaining budget avoids ever building an overflowing sum. A successful comparison establishes that subtraction is safe.

```rattle
pub fn solve(data: &[u8], budget: u8) -> Vec<u8> {
    let mut remaining = budget;
    let mut result = Vec::new();
    for &delay in data {
        if delay > remaining { break; }
        remaining = remaining - delay;
        result.push(delay);
    }
    result
}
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

**Run the program** · `wakeup_driver`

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

**Try it.** Remove the call to `wake_by_ref`. Predict the new first line and explain why the driver will never print a second line.

**Extend the idea to a queue.** Replace the Boolean with a countdown for each affordable delay. On a positive tick, decrement the counter, wake the task and suspend. At zero, return `Ready(())` and let the enclosing block record the retry.

Trace `[1,0,2]` with budget 3. Poll 1 spends the first tick and wakes. Poll 2 completes the first delay, accepts zero immediately and spends one tick of the last delay. Poll 3 spends the last tick. Poll 4 finishes the task. The output is `[3,1,0,2]`. Three suspensions took four polls.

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

**Practice lab · Rattle’s Rust dialect.** The compiler checks safety obligations. The grader compares observable results with test cases.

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

# 22 · Capstone · A parallel log search tool
Read a query and a log from disk, filter lines on two threads and write a stable report.

## Search a log one line at a time
id: line_match
minutes: 10
summary: Define line boundaries and match literal byte strings.
concepts: windows, any, byte slices, LF

An operator wants every log line containing a device ID. Treat the input as bytes so a damaged character elsewhere cannot hide a match. Searches are case-sensitive. Only LF separates lines.

**1. Check the query.** An empty query produces an empty report. Check this before `windows` because a zero-sized window panics.

**2. Slide a window along each line.** To find `AB` in `AABAB`, examine `AA` then `AB`. Stop at that first hit. `line.windows(query.len()).any(|w| w == query)` does exactly this. A query longer than the line yields no windows.

**3. Emit a line once.** Copy the whole matching line and append byte 10, even if the source ended without a newline. Keep repeated lines in their original positions.

**Run the program** · `line_match`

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

**Try it.** Change the query to a single B. Predict how many lines, rather than how many individual hits, the report will contain.

**Read the bytes.** Searching for `AB` in `A\nB\nABAB\nAB` cannot match across the first two lines. The report is `ABAB\nAB\n`. Check the bytes `[65,66,65,66,10,65,66,10]`.

## Select matching lines
id: search_rows
difficulty: medium
minutes: 15
summary: Collect matching log lines without duplicate hits.
concepts: windows, any, extend_from_slice

1. Split `data` on LF. Match `query` literally within each line. An empty query matches nothing.
2. Append each matching line once and terminate it with LF. Preserve order, repeated lines and all other bytes.
3. Try `data = [65,65,10,65]` and `query = [65]`. Return `[65,65,10,65,10]`.

**Practice lab · Plain Rattle.** The compiler checks safety obligations. The grader compares observable results with test cases.

### Hints
- Return early for a zero-length query.
- Use any to stop after the first hit. Append line itself, then byte 10.

### Starter
```rattle
pub fn solve(data: &[u8], query: &[u8]) -> Vec<u8> {
    let mut out = Vec::new();
    // Guard the window size, then process each line.
    out
}
```

### Solution
```rattle
pub fn solve(data: &[u8], query: &[u8]) -> Vec<u8> {
    let mut out = Vec::new();
    if query.is_empty() { return out; }
    for line in data.split(|&b| b == 10) {
        if line.windows(query.len()).any(|w| w == query) {
            out.extend_from_slice(line);
            out.push(10);
        }
    }
    out
}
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
    return Problem(slug="search_rows", title="Select matching lines", difficulty="medium",
                   summary="Collect matching log lines without duplicate hits.", params=['data', 'query'],
                   reference=reference, functional_cases=cases)
```

### Editorial
The outer loop determines output order and the boolean match limits each line to one copy. Splitting before searching prevents a query containing LF from matching across lines.

```rattle
pub fn solve(data: &[u8], query: &[u8]) -> Vec<u8> {
    let mut out = Vec::new();
    if query.is_empty() { return out; }
    for line in data.split(|&b| b == 10) {
        if line.windows(query.len()).any(|w| w == query) {
            out.extend_from_slice(line);
            out.push(10);
        }
    }
    out
}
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

**Run the program** · `report_design`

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

**Try it.** Change X2 to 2X. This prefix filter drops it. In the capstone, adapt the window search from the previous lesson to match anywhere in the line.

**Test your design.** Put the only match on the boundary. Then duplicate it on both sides. Compare the output with your single-threaded filter. With small inputs the cost of launching workers may exceed the search time. The goal here is to preserve ordering and ownership under concurrency.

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

**Practice lab · Plain Rattle.** The compiler checks safety obligations. The grader compares observable results with test cases.

### Hints
- Use a local helper inside solve. Iterate with for &line in lines to get each &[u8].
- Count LF bytes in the joined buffer before returning. The driver supplies the output path.

### Starter
```rattle
#[unconfined]
pub fn solve(input: &str, output: &str) -> u8 {
    fn select(lines: &[&[u8]], query: &[u8]) -> Vec<u8> {
        // Adapt your single-threaded filter.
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
