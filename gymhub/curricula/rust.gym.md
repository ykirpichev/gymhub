---
id: rust
title: Rust
publish: upload
langs: rust
gpu: false
order: 2.3
---

Learn Rust ownership, borrowing, lifetimes and traits, then go on to what experts write: sound unsafe code, locks, executors and macros. The course has 88 runnable programs and 68 coding exercises, from your first `cargo run` to a thread pool and an LRU cache. Every lab is graded with Rust 2021 and the standard library alone.

**Part 1, chapters 1–10: the language.** Start with expressions, functions and primitive types. Learn how ownership affects strings, slices and collections. Take values apart with patterns, define types, implement traits and test a command-line word counter.

**Part 2, chapters 11–22: the standard library at work.** Choose between borrowing and allocating. Write an iterator, a macro and a future. Read binary records, handle errors, coordinate threads and build a line search tool that reads files or standard input.

**Part 3, chapters 23–36: expert Rust.** Design traits and operators that feel native. Use interior mutability, lifetimes on structs and marker types. Build linked structures, then go below the borrow checker with raw pointers, uninitialized memory and FFI. Write a blocking queue, a spin lock, an executor and a counting allocator. Finish with a thread pool and an LRU cache.

Each lab follows a short lesson with a complete program. Run it, break it the way the lesson suggests and read the compiler's diagnostic before you start the exercise.

- [The Rust Programming Language](https://doc.rust-lang.org/book/): Language concepts and larger examples.
- [Standard library](https://doc.rust-lang.org/std/): Search for a type or method, such as u8, str or split_once.
- [Rust by Example](https://doc.rust-lang.org/rust-by-example/): Edit and run short programs online.
- [Rustlings](https://rustlings.rust-lang.org/): Additional compiler-guided practice.
- [The Rustonomicon](https://doc.rust-lang.org/nomicon/): The rules unsafe code must uphold, with worked examples.
- [Rust Atomics and Locks](https://marabos.nl/atomics/): Memory ordering and how to build locks, by Mara Bos.
- [Rust API Guidelines](https://rust-lang.github.io/api-guidelines/): Naming, conversions and trait choices for a library's public interface.
- [The Rust Reference](https://doc.rust-lang.org/reference/): Precise rules for patterns, lifetimes, layout and macros.

# 1 · Variables, functions and numbers
Compile a small program, read its types and calculate with signed integers and floating-point numbers.

## Your first Rust program
id: rust_program
minutes: 7
summary: Run a program with Cargo and follow a function call from its arguments to its return value.
concepts: Rust, Cargo, fn, let, macros

Install Rust with [rustup](https://rustup.rs/) if you need a compiler. Run `rustc --version` and `cargo --version` in a terminal to check that both commands are available. Then create your first project.

```sh
cargo new --edition 2021 hello
cd hello
cargo run
```

Cargo creates a package. `Cargo.toml` gives its name, edition and dependencies. For now you only need `src/main.rs`. Replace that file with this program and run `cargo run` again.

```rust
fn area(width: i32, height: i32) -> i32 {
    width * height
}

fn main() {
    let w = 6;
    let h: i32 = 4;
    let result = area(w, h);
    println!("{w} by {h} = {result}");
    assert_eq!(result, 24);
}
```

The program prints `6 by 4 = 24`. Execution begins in `main` even though `area` appears first. Rust reads the function definitions before it checks the calls.

| Syntax | Meaning here |
|---|---|
| `fn area` | Define a function named `area`. |
| `(width: i32, height: i32)` | Two parameters, each a signed 32-bit integer. |
| `-> i32` | The caller gets one signed integer back. |
| `{ width * height }` | A block whose value is the product of its arguments. |
| `let w = 6;` | Create a local binding. The call to `area` tells Rust that `w` must be an `i32`. |
| `let h: i32 = 4;` | Write the type explicitly after the name. |

`area(w, h)` is a function call. The `!` in `println!` and `assert_eq!` marks a macro invocation. The first macro formats and prints its arguments. The second checks that two values compare equal and stops the program on a mismatch. A passing assertion prints nothing. Text after `//` is a comment.

**E0308 · Mismatched types.** Put a semicolon after `width * height` and run `cargo check`. The diagnostic contains `expected i32, found ()`. A semicolon turns that expression into a statement and discards its value. A block with no final expression produces `()`, called unit. Remove the semicolon or write `return width * height;`. Run `cargo fmt` to format the file.

Each lesson has a complete program. To investigate an error code such as E0308, run `rustc --explain E0308`. Start with the first diagnostic, find the highlighted expression and compare its type with the type expected there. Reuse this project or run the program in the [Rust Playground](https://play.rust-lang.org/). The graded exercises supply `main`, so keep the given function signature and edit its body. All examples use Rust 2021 and the standard library.

## Mutation, shadowing and scope
id: bindings
minutes: 6
summary: Use mut to change a binding and a new let to introduce a name, even one of a different type.
concepts: let, mut, const, blocks, shadowing, tuples

A stopwatch shows 58 seconds and five more pass. How should the display read? This program turns a total into minutes and seconds. On the way it uses the three ways a name can change in Rust: `mut`, a second `let` and an inner block.

```rust
const SECONDS_PER_MINUTE: i32 = 60;

fn split(total: i32) -> (i32, i32) {
    let minutes = total / SECONDS_PER_MINUTE;
    let seconds = total % SECONDS_PER_MINUTE;
    (minutes, seconds)
}

fn main() {
    let mut elapsed = 58;
    elapsed += 5;
    let pair = split(elapsed);
    let (minutes, seconds) = pair;

    let label = {
        let seconds = format!("{seconds:02}");
        format!("{minutes}:{seconds}")
    };
    assert_eq!(label, "1:03");
    assert_eq!(seconds, 3);
    assert_eq!(pair.0, 1);
    println!("{pair:?} -> {label}");
}
```

`let mut elapsed = 58;` creates one mutable integer. `elapsed += 5;` assigns 63 to that same variable. Take out `mut` and Rust reports E0384 on the second assignment. A `const` has an explicit type and a value the compiler can evaluate. It can live outside a function.

`split(63)` returns the tuple `(1, 3)`. The operator `/` divides integers and `%` gives the remainder. A tuple groups a fixed number of values whose types can differ. For example, `(42, true)` can have type `(i32, bool)`. Read a field by position, starting at `.0`, or unpack both fields with a pattern such as `let (minutes, seconds) = pair;`. A one-element tuple needs a comma, as in `(3,)`.

The inner `let seconds` reads the outer integer on its right-hand side. `format!` creates a `String`, and `:02` pads to at least two digits with zeros. Inside the braces the name now refers to `"03"`. This is **shadowing**. The inner name goes out of scope at `}`, so the next assertion sees the integer 3 again.

The last expression in the block supplies `label`. The semicolon **after** the closing brace ends the surrounding `let` statement. `:?` asks for the debug representation of the tuple. The output is `(1, 3) -> 1:03`.

## Integer widths, division and floats
id: numbers
minutes: 10
summary: Choose a numeric type, convert before arithmetic and specify how to handle overflow.
concepts: i32, u8, usize, f64, casts, overflow, division

Add 10 to a byte that holds 250. Is the answer 260, 255, 4 or a crash? In Rust that is your decision, and you make it in the code where a reviewer can see it.

| Types | What they represent |
|---|---|
| `i8 i16 i32 i64 i128` | Signed integers. An `i8` holds −128 through 127. |
| `u8 u16 u32 u64 u128` | Unsigned integers. A `u8` holds 0 through 255. |
| `usize isize` | Integers the width of a pointer. Lengths and indices use `usize`. |
| `f32 f64` | Binary floating point with about 7 and 15 significant decimal digits respectively. |

Without another constraint, an integer literal defaults to `i32` and a floating literal to `f64`. Write a suffix to choose a type, as in `42u8` or `1_000_i64`. Underscores separate digits for readability. A minus sign negates a value.

```rust
fn main() {
    let a = 250u8;
    let b = 10u8;
    assert_eq!(u16::from(a) + u16::from(b), 260);
    assert_eq!(a.checked_add(b), None);
    assert_eq!(a.saturating_add(b), 255);
    assert_eq!(a.wrapping_add(b), 4);

    let n = -7i32;
    assert_eq!((n / 3, n % 3), (-2, -1));
    assert_eq!((n.div_euclid(3), n.rem_euclid(3)), (-3, 2));

    let mean = f64::from(5) / 2.0;
    assert_eq!(mean, 2.5);
    assert_eq!(f64::from(5 / 2), 2.0);
    assert!((0.1_f64 + 0.2 - 0.3).abs() < 1e-12);
}
```

**Where does the calculation happen?** `u16::from(a)` calls a conversion function on the destination type. The sum is computed in `u16`. Writing `u16::from(a + b)` would add the bytes first. With overflow checks enabled, that addition panics. Use `checked_add` when the caller should handle failure, `saturating_add` to clamp at the type limit, or `wrapping_add` for arithmetic modulo 256. `None` represents the missing result of a checked operation.

An explicit cast can lose information. `300u16 as u8` keeps the low eight bits, producing 44. `u8::try_from(300u16)` reports an error instead.

**Negative time.** Integer division truncates toward zero. For −7 divided by 3, `-7 = -2 * 3 - 1`. Euclidean division chooses a nonnegative remainder, so `-7 = -3 * 3 + 2`. The dot in `n.rem_euclid(3)` calls a method on `n`.

**Fractional time.** For a mean, convert before dividing. Once `5 / 2` has produced 2, the fraction is gone. The last assertion uses a tolerance because most decimal fractions have no exact finite binary representation. Choose a tolerance appropriate to the calculation.

## Convert signed seconds to a time of day
id: clock_parts
summary: Convert signed seconds to hours, minutes and seconds on a 24-hour clock, including times before midnight.
difficulty: easy
minutes: 12
concepts: integers, tuples, rem_euclid

Return `(hour, minute, second)` for a signed number of seconds relative to midnight. Use a 24-hour clock. A day has exactly 86,400 seconds. Accept every `i32` value.

| Seconds | Result |
|---|---|
| `3_661` | `(1, 1, 1)` |
| `-1` | `(23, 59, 59)` |
| `86_401` | `(0, 0, 1)` |

The grader displays tuples as lists. Run the starter once to see how it reports a mismatch.

### Hints
- Reduce the input to the range 0 through 86,399 with one method call.
- Divide by 60 to get whole minutes since midnight. Use the remainder to keep only the minutes in this hour.

### Starter
```rust
fn solve(seconds: i32) -> (i32, i32, i32) {
    (0, 0, 0)
}
```

### Solution
```rust
fn solve(seconds: i32) -> (i32, i32, i32) {
    let day = seconds.rem_euclid(86_400);
    (day / 3600, day / 60 % 60, day % 60)
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(seconds):
    hour, rest = divmod(seconds % 86400, 3600)
    return [hour, *divmod(rest, 60)]


def cases():
    return [{'seconds': x} for x in [-2**31, -172801, -86400, -3601, -1, 0, 59, 60, 3661, 86399, 86401, 2**31 - 1]]


def build():
    return Problem(slug="clock_parts", title="Convert signed seconds to a time of day", difficulty="easy",
                   summary="integers, tuples, rem_euclid", params=['seconds'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let seconds: i32 = gym_io::arg(args, 0);
        gym_io::timed(move || solve(seconds))
    }));
}
```

### Editorial
For −1, the remainder is 86,399. That gives 23 whole hours, 1,439 whole minutes and 59 seconds. Only 59 of those minutes belong to the last hour. Reducing first avoids negating `i32::MIN`, whose positive counterpart cannot fit in `i32`.

```rust
fn solve(seconds: i32) -> (i32, i32, i32) {
    let day = seconds.rem_euclid(86_400);
    (day / 3600, day / 60 % 60, day % 60)
}
```

# 2 · Control flow, bytes and arrays
Use boolean expressions and patterns to select a branch, then repeat work with ranges and loops.

## Booleans, if and match
id: rust_branches
minutes: 7
summary: Use boolean conditions for decisions and match to unpack a value or select a range.
concepts: bool, if, match, patterns, return

How many days does February have? It depends on the year, and 1900 is a trap: it is divisible by 4 and still not a leap year. One `match` can hold the whole calendar rule.

```rust
fn days(month: u8, year: u32) -> u8 {
    let leap = year % 400 == 0 || (year % 4 == 0 && year % 100 != 0);
    match month {
        2 if leap => 29,
        2 => 28,
        4 | 6 | 9 | 11 => 30,
        1..=12 => 31,
        _ => 0,
    }
}

fn main() {
    assert_eq!(days(2, 1900), 28);
    assert_eq!(days(2, 2000), 29);
    assert_eq!(days(4, 2024), 30);
    let d = days(13, 2024);
    let label = if d == 0 { "invalid" } else { "valid" };
    assert_eq!(label, "invalid");
}
```

A `bool` has two values, `true` and `false`. Comparisons produce booleans. `==` compares, `!=` tests inequality, `!` negates. `a && b` skips `b` if `a` is false. `a || b` skips `b` if `a` is true. For example, `d != 0 && 60 / d > 1` avoids division by zero. Rust requires a boolean condition, so `if d` with an integer fails to compile.

Both `if` and `match` can produce a value. The two branches that initialize `label` must have compatible types. Use `if month == 0 { return 0; }` for an early exit when the remaining code should run only for valid input.

Read each `match` arm as `pattern => expression`. The first matching arm wins. February in 1900 matches the pattern `2`, fails the guard `if leap` and reaches the next arm. The vertical bar separates alternatives in a pattern. The inclusive range catches the remaining valid months. The wildcard `_` handles everything else. Remove it and E0004 lists the uncovered values. The compiler checks all possible `u8` inputs, including zero.

Zero here is an agreed marker for an invalid month. Later we'll give that case its own type with `Option`.

## Bytes, characters and bit operations
id: rust_bytes
minutes: 7
summary: Read numeric literals in different bases and isolate fields using shifts and masks.
concepts: u8, char, bool, binary, hexadecimal, bitwise operators

Colors, file headers and network packets pack several small numbers into one integer. Shifts and masks take them out again. Start with one byte that holds two four-bit fields.

```rust
fn main() {
    let letter: char = 'A';
    let byte: u8 = b'A';
    assert_eq!(byte, 65);
    assert_eq!(byte, 0x41);
    assert_eq!(byte, 0b0100_0001);
    assert_eq!(char::from(byte), letter);

    let pair = 0b1011_0100u8;
    assert_eq!(pair >> 4, 11);
    assert_eq!(pair & 0x0f, 4);
    assert_eq!((11 << 4) | 4, pair);
    assert_eq!(pair ^ 1, 0b1011_0101);
    assert_eq!(!pair, 0b0100_1011);
}
```

Single quotes denote a `char`, one Unicode scalar value. A `char` occupies four bytes in memory. `b'A'` is an ASCII byte literal. `"A"` is a string slice reference. The value `'é'` is a valid `char`, but `b'é'` is invalid because it isn't ASCII.

One hexadecimal digit represents four bits. `0x41` is `4 * 16 + 1`. Rust also accepts binary with `0b` and octal with `0o`. These prefixes change how you write a number. The suffix in `0xffu8` chooses its type.

In `1011_0100`, shifting right four places leaves `1011`. Bitwise AND with `0000_1111` keeps only the lower four bits. OR combines fields, XOR toggles selected bits and `!` flips every bit of an integer. The high bits of a right shift fill with zeros for unsigned integers. A signed negative integer keeps its sign.

Use a wide enough type **before** shifting. A `u8` cannot hold a result with bits at positions 8 through 15.

## Unpack a hexadecimal color
id: rgb_bytes
summary: Extract the red, green and blue bytes from a packed 32-bit color and discard the alpha channel.
difficulty: easy
minutes: 10
concepts: u32, u8, casts, bit shifts

A `u32` holds four bytes written `0xAARRGGBB` in hexadecimal. Return `(red, green, blue)` as three `u8` values. Ignore the high alpha byte.

`0x8020C0FF` gives `(32, 192, 255)`. `0x00FF0000` gives `(255, 0, 0)`. The board supplies the integer value directly, so no text parsing is involved.

### Hints
- Each pair of hex digits occupies eight bits.
- Move each desired byte to the low end of the integer, then convert it to a byte.

### Starter
```rust
fn solve(color: u32) -> (u8, u8, u8) {
    (0, 0, 0)
}
```

### Solution
```rust
fn solve(color: u32) -> (u8, u8, u8) {
    let red = (color >> 16) as u8;
    let green = (color >> 8) as u8;
    (red, green, color as u8)
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(color):
    return list(color.to_bytes(4, 'big')[1:])


def cases():
    return [{'color': x} for x in [0, 255, 0x00ff0000, 0x8000ff00, 0x8020c0ff, 0xff000000, 0x01020304, 0xffffffff]]


def build():
    return Problem(slug="rgb_bytes", title="Unpack a hexadecimal color", difficulty="easy",
                   summary="u32, u8, casts, bit shifts", params=['color'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let color: u32 = gym_io::arg(args, 0);
        gym_io::timed(move || solve(color))
    }));
}
```

### Editorial
The conversion to `u8` deliberately keeps the low eight bits. Shifting `0x8020C0FF` right by 16 gives `0x8020`, and its low byte is `0x20`. A second solution uses `let [_, r, g, b] = color.to_be_bytes();` to unpack a four-byte array.

```rust
fn solve(color: u32) -> (u8, u8, u8) {
    let red = (color >> 16) as u8;
    let green = (color >> 8) as u8;
    (red, green, color as u8)
}
```

## Arrays, ranges and loops
id: rust_loops
minutes: 8
summary: Use for to visit a sequence, while to repeat a condition and break to return a value from loop.
concepts: arrays, indexing, for, while, loop, break, continue

Rust has three loops. `for` visits each item of a sequence, `while` repeats as long as a condition holds and `loop` runs until you break out of it. This program uses each one where it fits best.

```rust
fn main() {
    let values: [i32; 5] = [4, -3, 0, 6, 9];
    let mut positive = 0;
    for x in values {
        if x == 0 { break; }
        if x < 0 { continue; }
        positive += x;
    }
    assert_eq!(positive, 4);

    let mut squares = [0; 4];
    for i in 0..squares.len() {
        squares[i] = i * i;
    }
    assert_eq!(squares, [0, 1, 4, 9]);

    let mut n = 120;
    while n % 10 == 0 && n > 0 {
        n /= 10;
    }
    let first_digit = loop {
        if n < 10 { break n; }
        n /= 10;
    };
    assert_eq!(first_digit, 1);
}
```

The type `[i32; 5]` fixes one element type and a length. The expression `[0; 4]` builds four zeros. Here `i` is a `usize` because `len()` returns one. Assigning `i * i` lets Rust infer `[usize; 4]` for `squares`. In the first loop `continue` skips the negative number. `break` stops before 6 or 9 is visited.

`0..4` yields 0, 1, 2 and 3. `0..=4` includes 4, which would be outside a four-element array. Indexing outside the array panics. Prefer `for x in values` when you only need the elements.

A `while` checks its condition before the first iteration. A `loop` enters unconditionally. The expression `break n` supplies its result. Here `n` goes from 120 to 12 in the `while` and from 12 to 1 in the `loop`. A plain `break` returns unit.

## Count decimal digits and sum them
id: digit_stats
summary: Count and sum decimal digits with integer arithmetic, including the case where the input is zero.
difficulty: easy
minutes: 10
concepts: loops, u32, tuples

Return `(number_of_digits, sum_of_digits)` for a `u32`. Count zero as one digit. Work with integer arithmetic. The grader checks the returned pair.

`12003` gives `(5, 6)`, `10` gives `(2, 1)` and `0` gives `(1, 0)`.

### Hints
- The remainder modulo ten is the last digit.
- A loop that processes a digit before checking whether to stop handles zero naturally.

### Starter
```rust
fn solve(mut n: u32) -> (u32, u32) {
    (0, 0)
}
```

### Solution
```rust
fn solve(mut n: u32) -> (u32, u32) {
    let (mut count, mut sum) = (0, 0);
    loop {
        count += 1;
        sum += n % 10;
        n /= 10;
        if n == 0 { break (count, sum); }
    }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(n):
    return [len(str(n)), sum(map(int, str(n)))]


def cases():
    return [{'n': x} for x in [0, 1, 9, 10, 1000, 12003, 101010, 999999999, 4294967295]]


def build():
    return Problem(slug="digit_stats", title="Count decimal digits and sum them", difficulty="easy",
                   summary="loops, u32, tuples", params=['n'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let n: u32 = gym_io::arg(args, 0);
        gym_io::timed(move || solve(n))
    }));
}
```

### Editorial
Each pass removes one digit. For 10 the first pass adds zero and leaves 1. The second adds one and ends the loop. The loop runs once for zero and at most ten times for a `u32`.

```rust
fn solve(mut n: u32) -> (u32, u32) {
    let (mut count, mut sum) = (0, 0);
    loop {
        count += 1;
        sum += n % 10;
        n /= 10;
        if n == 0 { break (count, sum); }
    }
}
```

# 3 · Ownership, slices and Vec
Follow a value through a move, edit part of an array by reference and resize a vector.

## Copying, moving and borrowing
id: ownership
minutes: 9
summary: Pass a String by value to transfer ownership or pass a reference to keep using it.
concepts: ownership, Copy, Clone, String, references, drop

In C you free a buffer by hand, and freeing it twice is a bug. In Java a garbage collector finds it later. Rust takes a third way: every value has exactly one owner, and the value is freed when its owner goes away. Passing a `String` to a function can therefore give the string away. Watch what happens to `name`.

```rust
fn length(text: &String) -> usize {
    text.len()
}

fn finish(mut text: String) -> String {
    text.push('!');
    text
}

fn main() {
    let a = 7;
    let b = a;
    assert_eq!(a + b, 14);

    let name = String::from("Jo");
    let size = length(&name);
    let spare = name.clone();
    let greeting = finish(name);
    assert_eq!((size, greeting.as_str()), (2, "Jo!"));
    assert_eq!(spare, "Jo");
}
```

An integer implements `Copy`. After `let b = a;` either name can still be used. A `String` owns a growable buffer of UTF-8 bytes. Moving a string transfers responsibility for releasing that buffer. Rust releases it when the owner is dropped, usually at the end of the owner's scope.

| Operation | What happens to `name` |
|---|---|
| `length(&name)` | The function borrows the string for reading. The caller can use it again. |
| `name.clone()` | A second string gets its own copy of the text. |
| `finish(name)` | The string moves into `text`. The returned string moves out to `greeting`. |

Try adding `println!("{name}");` after the call to `finish`. E0382 reports a borrow of a moved value. The diagnostic points both to the move and to the later use. If you need to keep using the edited string under the same name, write `let name = finish(name);`.

Here `&String` makes the borrow visible alongside its owned type. A more flexible parameter for reading text is `&str`. It accepts a view into a string as well as a literal. The text chapter shows why.

## Shared references and mutable slices
id: first_reading
minutes: 9
summary: Borrow a contiguous region as &[T] for reading or &mut [T] for editing.
concepts: slices, references, mutable borrows, dereferencing

A function that sums numbers should not need its own copy of them. A function that doubles them in place needs permission to write. Rust spells those two needs `&[T]` and `&mut [T]`, and the compiler makes sure a writer never overlaps a reader.

```rust
fn total(xs: &[i32]) -> i32 {
    let mut sum = 0;
    for &x in xs {
        sum += x;
    }
    sum
}

fn double(xs: &mut [i32]) {
    for x in xs {
        *x *= 2;
    }
}

fn main() {
    let mut numbers = [2, 3, 4, 5];
    let middle = &numbers[1..3];
    assert_eq!(total(middle), 7);
    double(&mut numbers[1..3]);
    assert_eq!(numbers, [2, 6, 8, 5]);
    assert_eq!(total(&numbers), 21);
}
```

A slice reference contains a location and a length. `&numbers[1..3]` borrows elements 1 and 2. No elements are copied when the slice is created. The parameter `&[i32]` accepts slices of any length, including an empty slice.

`&` has three jobs in this program. In a **type**, `&[i32]` describes a shared reference. In an **expression**, `&numbers` borrows the array. In a **pattern**, `for &x in xs` takes each `&i32` yielded by the loop and copies its integer into `x`. You could also use `for x in xs { sum += *x; }`.

The second loop binds `x` to an `&mut i32`. The dereference `*x` names the original element, so the assignment changes the array. `mut numbers` allows a mutable borrow of the array. `&mut [i32]` gives the function exclusive access to that region.

**E0502 · Overlapping borrows.** Move the first assertion below `double`. The shared reference would have to survive an overlapping mutable borrow. Keep its last use before the edit or take a fresh slice after it. For simultaneous edits to disjoint regions, `numbers.split_at_mut(2)` returns two mutable slices.

## Reverse a half-open slice
id: reverse_section
summary: Reverse part of a mutable slice in place while preserving the elements outside the range.
difficulty: easy
minutes: 10
concepts: slices, usize, mutation

Reverse the elements of `xs[start..end]` in place. Leave everything else unchanged. The bounds satisfy `start <= end <= xs.len()`. An empty region does nothing.

For `[1, 2, 3, 4, 5]` with `start = 1` and `end = 4`, the caller should see `[1, 4, 3, 2, 5]`. The grader inspects the original slice after the call.

### Hints
- The slice method reverse changes a slice in place.
- Call the method on just the specified range. Rust borrows the receiver mutably for you.

### Starter
```rust
fn solve(xs: &mut [i32], start: usize, end: usize) {
}
```

### Solution
```rust
fn solve(xs: &mut [i32], start: usize, end: usize) {
    xs[start..end].reverse();
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(xs, start, end):
    return xs[:start] + xs[start:end][::-1] + xs[end:]


def cases():
    return [dict(zip(['xs', 'start', 'end'], row)) for row in [([],0,0), ([1],0,1), ([1,2,3,4,5],1,4), ([4,2,3,1],0,4), ([0,1],2,2), ([2,-3,9],1,3), ([1,2,4],0,2)]]


def build():
    return Problem(slug="reverse_section", title="Reverse a half-open slice", difficulty="easy",
                   summary="slices, usize, mutation", params=['xs', 'start', 'end'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let xs: Vec<i32> = gym_io::arg(args, 0);
        let start: usize = gym_io::arg(args, 1);
        let end: usize = gym_io::arg(args, 2);
        gym_io::timed(move || { let mut xs = xs; solve(&mut xs, start, end); xs })
    }));
}
```

### Editorial
The receiver of `reverse` is the selected slice. The method swaps opposite elements until it reaches the middle. It uses constant extra space. No subtraction from `end` is needed, so `0..0` is safe.

```rust
fn solve(xs: &mut [i32], start: usize, end: usize) {
    xs[start..end].reverse();
}
```

## Borrow two elements for one operation
id: split_borrows
minutes: 11
summary: Split a mutable slice at a known boundary to borrow distinct elements at the same time.
concepts: split_at_mut, disjoint slices, reborrowing, E0499

A print shop moves sheets from one tray to another. The operation needs two mutable references. If both arguments pointed to the same tray, subtracting from one and adding to the other would be a mistake. How can we make the separation visible to Rust?

```rust
fn move_one(source: &mut u32, target: &mut u32) -> bool {
    if *source == 0 || *target == u32::MAX {
        return false;
    }
    *source -= 1;
    *target += 1;
    true
}

fn transfer(trays: &mut [u32], from: usize, to: usize) -> bool {
    if from == to || from >= trays.len() || to >= trays.len() {
        return false;
    }
    let (left, right) = trays.split_at_mut(from.max(to));
    if from < to {
        move_one(&mut left[from], &mut right[0])
    } else {
        move_one(&mut right[0], &mut left[to])
    }
}

fn main() {
    let mut trays = [0, 3, 8];
    assert!(transfer(&mut trays, 2, 0));
    assert_eq!(trays, [1, 3, 7]);
    assert!(transfer(&mut trays, 0, 1));
    assert!(!transfer(&mut trays, 0, 2));
    assert!(!transfer(&mut trays, 1, 1));
    assert_eq!(trays, [0, 4, 7]);
}
```

For `from = 2` and `to = 0`, the split is at 2. The left slice contains `[0, 3]` and the right slice contains `[8]`. The higher index always becomes index zero of the right slice. The lower index keeps its original position on the left. The branch restores the requested direction.

**Read error E0499.** Replace the split and the final `if` expression with `move_one(&mut trays[from], &mut trays[to])`. Run `cargo check`. The first borrow must remain live through the call, and the second expression asks to borrow the same slice mutably again. The check that the indices differ makes sense to us, but indexing twice does not give the compiler two independent regions.

`split_at_mut` returns references to nonoverlapping pieces. When the call ends, the caller can use the entire array again. Check both arithmetic limits before writing either slot. Otherwise a failed addition could leave the source one sheet short.

## Grow, sort and shorten a vector
id: rust_vec
minutes: 8
summary: Choose Vec<T> for variable length and use slice methods for operations that keep the length fixed.
concepts: Vec, push, pop, retain, dedup, sort

An array's length is part of its type. Most programs learn how much data they have only when they run. `Vec<T>` is the growable sequence you will use more than any other collection.

```rust
fn main() {
    let mut xs: Vec<i32> = Vec::with_capacity(4);
    assert_eq!(xs.len(), 0);
    xs.push(3);
    xs.extend([1, 3, 1, 2]);
    xs.dedup();
    assert_eq!(xs, [3, 1, 3, 1, 2]);

    xs.sort_unstable();
    xs.dedup();
    assert_eq!(xs, [1, 2, 3]);
    let last = xs.pop();
    assert_eq!(last, Some(3));
    assert_eq!(xs.get(2), None);
    xs.extend_from_slice(&[4, 5]);
    xs.truncate(3);
    assert_eq!(xs, vec![1, 2, 4]);
}
```

`Vec<T>` owns a sequence of elements of one type. `Vec::new()` starts empty. `vec![1, 2]` starts with two values and `vec![0; 8]` starts with eight zeros. Capacity counts available slots before growth needs more space. Length counts initialized elements. Reserving four slots gives no valid indices yet.

`push` adds one element. `extend` accepts a sequence. `pop` removes the last element and returns `Some(value)` or `None` when empty. `xs.get(i)` returns a reference inside `Some` for a valid index and `None` otherwise. Later we'll take these results apart with patterns.

`dedup` removes only consecutive repetitions. The first call changes nothing. Sorting puts equal values together. `sort_unstable` may reorder equal elements, which makes no observable difference for identical integers. Use `sort` when the order of equal records matters.

A function that only reverses or sorts elements can accept `&mut [T]`. One that calls `push` or `truncate` needs access to the vector, for example `&mut Vec<i32>`. Growth may relocate its buffer. Copy an integer you need later before pushing, or borrow it again afterward.

## Merge two vectors into sorted unique values
id: vec_union
summary: Combine two owned vectors into a sorted set of distinct values while reusing the first vector’s storage.
difficulty: easy
minutes: 12
concepts: Vec, ownership, sort_unstable, dedup

Take ownership of two unsorted vectors. Return the distinct integers from either vector in ascending order. Reuse the first vector as your working storage.

`[4, -1, 4]` and `[2, 4, -1]` give `[-1, 2, 4]`. Either input can be empty. The grader checks the values and order.

### Hints
- The first parameter is mutable and the second can be consumed by extend.
- Duplicates may occur far apart. Bring equal values together before calling dedup.

### Starter
```rust
fn solve(mut left: Vec<i32>, right: Vec<i32>) -> Vec<i32> {
    left
}
```

### Solution
```rust
fn solve(mut left: Vec<i32>, right: Vec<i32>) -> Vec<i32> {
    left.extend(right);
    left.sort_unstable();
    left.dedup();
    left
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(left, right):
    return sorted(set(left) | set(right))


def cases():
    return [dict(zip(['left', 'right'], row)) for row in [([],[]), ([3,3,1],[]), ([],[5,2,5]), ([4,-1,4],[2,4,-1]), ([0],[0]), ([2,1,3],[3,4,0]), ([-2**31],[2**31-1,0])] ]


def build():
    return Problem(slug="vec_union", title="Merge two vectors into sorted unique values", difficulty="easy",
                   summary="Vec, ownership, sort_unstable, dedup", params=['left', 'right'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let left: Vec<i32> = gym_io::arg(args, 0);
        let right: Vec<i32> = gym_io::arg(args, 1);
        gym_io::timed(move || solve(left, right))
    }));
}
```

### Editorial
Passing `right` to `extend` consumes it. The first vector grows if necessary. Sorting takes O(n log n) time for n elements and the final scan takes O(n). Returning `left` transfers its buffer to the caller.

```rust
fn solve(mut left: Vec<i32>, right: Vec<i32>) -> Vec<i32> {
    left.extend(right);
    left.sort_unstable();
    left.dedup();
    left
}
```

# 4 · Strings and UTF-8
Build owned text, borrow substrings and distinguish byte offsets from character positions.

## String, &str and UTF-8 boundaries
id: rust_text
minutes: 10
summary: Use byte offsets for slicing and chars or char_indices to walk Unicode scalar values.
concepts: String, str, UTF-8, char, bytes, slices

How long is `café`? Four letters, but five bytes. Rust strings are UTF-8 and `len()` counts bytes. Slicing in the middle of a character panics, so it pays to know where the boundaries are.

```rust
fn main() {
    let word: &str = "café";
    assert_eq!(word.len(), 5);
    assert_eq!(word.chars().count(), 4);
    assert_eq!(word.as_bytes(), &[99, 97, 102, 195, 169]);
    assert_eq!(&word[3..5], "é");
    assert_eq!(word.get(..4), None);

    let mut text = String::from(word);
    text.push('!');
    text.push_str(" ☕");
    for (i, ch) in text.char_indices() {
        println!("{i} {ch:?}");
    }
    assert_eq!(text.len(), 10);
}
```

`str` is a sequence of valid UTF-8 bytes. A literal gives you a shared reference, `&str`. `String::from(word)` creates an owned, growable string. `push` appends a `char` while `push_str` appends borrowed text. To pass a `String` to a function taking `&str`, use `&text` or `text.as_str()`.

| Letter | Byte range in `"café"` | Hex bytes |
|---|---|---|
| c | 0..1 | 63 |
| a | 1..2 | 61 |
| f | 2..3 | 66 |
| é | 3..5 | c3 a9 |

Byte 4 is inside `é`. `&word[..4]` would panic and `word.get(..4)` reports the invalid range as `None`. An integer index like `word[3]` produces E0277 because `str` does not implement indexing by a single integer. Choose the unit you need. `as_bytes()[3]` gives 195. `chars().nth(3)` gives `Some('é')`. The latter walks the preceding characters.

The loop prints byte positions 0, 1, 2, 3, 5, 6 and 7. A slice ends **before** its upper bound. Adding `ch.len_utf8()` to a character's starting offset gives the next valid boundary.

One visible symbol can contain multiple scalar values. `"e\u{301}"` combines an e with an accent. It has two `char` values, even though it can look like `"é"`. The exercises use scalar values or bytes explicitly.

## Fit text into a byte limit
id: utf8_prefix
summary: Borrow the longest string prefix that fits a byte budget without splitting a UTF-8 character.
difficulty: medium
minutes: 15
concepts: str, UTF-8, byte offsets, borrowing

Return the longest prefix of `text` occupying at most `limit` UTF-8 bytes. Return a borrowed `&str`. A limit greater than the input length is valid.

For `"café!"`, limits 4, 5 and 20 give `"caf"`, `"café"` and `"café!"`. For `"東京"`, a limit of 2 gives the empty string. Keep each Unicode scalar value intact.

### Hints
- Start at the smaller of the byte limit and the byte length.
- `text.is_char_boundary(end)` is true at zero and at the end of a valid string.

### Starter
```rust
fn solve(text: &str, limit: usize) -> &str {
    ""
}
```

### Solution
```rust
fn solve(text: &str, limit: usize) -> &str {
    let mut end = limit.min(text.len());
    while !text.is_char_boundary(end) {
        end -= 1;
    }
    &text[..end]
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(text, limit):
    return text.encode('utf-8')[:limit].decode('utf-8', errors='ignore')


def cases():
    return [dict(zip(['text', 'limit'], row)) for row in [("", 3), ("abc", 0), ("abc", 2), ("abc", 3), ("abc", 100),
        ("café!", 4), ("café!", 5), ("東京", 2), ("東京", 4), ("a☕b", 3), ("e\u0301", 1),
        ("Жук", 4), ("  a ", 2)]]


def build():
    return Problem(slug="utf8_prefix", title="Fit text into a byte limit", difficulty="medium",
                   summary="str, UTF-8, byte offsets, borrowing", params=['text', 'limit'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let text: String = gym_io::arg(args, 0);
        let limit: usize = gym_io::arg(args, 1);
        gym_io::timed(move || solve(&text, limit).to_owned())
    }));
}
```

### Editorial
A UTF-8 scalar value occupies at most four bytes. The loop backs up at most three positions and stops at a boundary. Zero is always valid. The returned slice points into the original text and requires no allocation.

```rust
fn solve(text: &str, limit: usize) -> &str {
    let mut end = limit.min(text.len());
    while !text.is_char_boundary(end) {
        end -= 1;
    }
    &text[..end]
}
```

## Splitting, trimming and formatting
id: rust_strings
minutes: 7
summary: Choose a splitting rule based on whether repeated delimiters and empty fields matter.
concepts: str, trim, split, lines, format, String

Most text processing starts by cutting a line into pieces. Should two spaces in a row produce an empty piece? Should a trailing comma? Each split method gives a different answer, so pick the one that matches your format.

```rust
fn main() {
    let text = "  red   blue\tgreen  ";
    let words: Vec<&str> = text.split_whitespace().collect();
    assert_eq!(words, ["red", "blue", "green"]);
    assert_eq!(words.join(", "), "red, blue, green");

    let fields: Vec<&str> = "a,,b,".split(',').collect();
    assert_eq!(fields, ["a", "", "b", ""]);
    assert_eq!("a=b=c".split_once('='), Some(("a", "b=c")));
    assert_eq!(" x y ".trim(), "x y");

    for (i, line) in "a\r\nb\n".lines().enumerate() {
        println!("{:02} | {}", i + 1, line);
    }
}
```

`split_whitespace` yields nonempty pieces separated by any amount of Unicode whitespace. `split(',')` preserves empty fields, including the one after a trailing comma. `split_once` stops at the first separator, so the second equals sign stays in the value. When the separator is absent it returns `None`.

Each split gives borrowed pieces. `collect` gathers them into the type named on the left. `Vec<&str>` stores views into the original text. `join` creates a new `String` with separators between the pieces. For text that must survive after the input drops, `piece.to_owned()` copies a single piece.

`lines()` removes LF and CRLF terminators. A final newline adds no extra line. `enumerate` pairs each line with an index starting at zero. The two output lines are `01 | a` and `02 | b`. Use `format!` in place of `println!` to keep the formatted text.

## Number nonblank lines
id: line_numbers
summary: Trim and number nonblank lines while preserving their original positions in the input.
difficulty: medium
minutes: 14
concepts: lines, trim, formatting, String

Trim both ends of each input line and omit empty results. Prefix the remaining lines with their **original** line numbers starting at 1, padded to at least two digits, then a space, a vertical bar and a space. Join the results with LF and leave off the final newline. Preserve spaces inside each line.

`"  one  \n\n two   words\r\n"` becomes `"01 | one\n03 | two   words"`. A blank input gives an empty string.

### Hints
- Enumerate the lines before removing blank ones.
- Accumulate formatted strings in a vector. Join the vector with a single newline.

### Starter
```rust
fn solve(text: &str) -> String {
    String::new()
}
```

### Solution
```rust
fn solve(text: &str) -> String {
    let mut out = Vec::new();
    for (i, line) in text.lines().enumerate() {
        let line = line.trim();
        if !line.is_empty() {
            out.push(format!("{:02} | {line}", i + 1));
        }
    }
    out.join("\n")
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(text):
    return '\n'.join(f'{i:02} | {line.strip()}' for i, line in enumerate(text.split('\n'), 1) if line.strip())


def cases():
    return [{'text': x} for x in ["", "\n", " one  \n\n two   words\r\n", "x", "α\r\n\t\r\nβ", " \t ", "a\nb\n", "\n" * 100 + "done"]]


def build():
    return Problem(slug="line_numbers", title="Number nonblank lines", difficulty="medium",
                   summary="lines, trim, formatting, String", params=['text'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let text: String = gym_io::arg(args, 0);
        gym_io::timed(move || solve(&text))
    }));
}
```

### Editorial
If you remove empty lines first, line 3 becomes line 2. Enumerating the original lines preserves their positions. A minimum width of two still allows line 101. Joining inserts a separator only between consecutive results.

```rust
fn solve(text: &str) -> String {
    let mut out = Vec::new();
    for (i, line) in text.lines().enumerate() {
        let line = line.trim();
        if !line.is_empty() {
            out.push(format!("{:02} | {line}", i + 1));
        }
    }
    out.join("\n")
}
```

# 5 · Structs, enums and error handling
Define types with named fields and variants. Make absence and failure explicit in a function signature.

## Fields, constructors and methods
id: rust_structs
minutes: 9
summary: Use an associated function to construct a value and method receivers to control access to its fields.
concepts: struct, impl, Self, self, derive, methods

A pair `(i32, i32)` could be a point, a size or a score. A struct gives the fields names, and its `impl` block is the place for the operations that belong to them.

```rust
#[derive(Debug, PartialEq)]
struct Point {
    x: i32,
    y: i32,
}

impl Point {
    fn new(x: i32, y: i32) -> Self {
        Self { x, y }
    }

    fn is_origin(&self) -> bool {
        self.x == 0 && self.y == 0
    }

    fn translate(&mut self, dx: i32, dy: i32) {
        self.x += dx;
        self.y += dy;
    }

    fn into_pair(self) -> (i32, i32) {
        (self.x, self.y)
    }
}

fn main() {
    let mut p = Point::new(1, -2);
    p.translate(-1, 2);
    assert!(p.is_origin());
    assert_eq!(p, Point { x: 0, y: 0 });
    assert_eq!(p.into_pair(), (0, 0));
}
```

A struct groups named fields. `Self` means `Point` inside this `impl`. In the constructor, `Self { x, y }` abbreviates `Point { x: x, y: y }`. The name `new` is a convention. It is an ordinary associated function called through `Point::new` because there is no receiver.

| Receiver | What the call does |
|---|---|
| `&self` | `p.is_origin()` borrows `p` for reading. |
| `&mut self` | `p.translate(-1, 2)` passes `&mut p` and changes its coordinates. |
| `self` | `p.into_pair()` takes ownership. This `Point` cannot be used afterward. |

The compiler automatically borrows the receiver for the first two calls. `#[derive(Debug, PartialEq)]` generates the formatting and equality implementations used by `assert_eq!`. A struct with two integers only gains implicit copying if you choose to implement `Copy` as well.

## Enum variants and Option
id: rust_option
minutes: 9
summary: Destructure the data carried by an enum variant and handle every possible case.
concepts: enum, Option, match, if let, patterns

A text editor accepts three kinds of edit, and each carries different data. In many languages that becomes a class hierarchy, or one record with fields that are sometimes unused. A Rust enum lets each variant hold exactly what it needs.

```rust
enum Edit {
    Insert(char),
    Delete,
    Replace { from: char, to: char },
}

fn apply(text: &mut String, edit: Edit) -> Option<char> {
    match edit {
        Edit::Insert(ch) => {
            text.push(ch);
            None
        }
        Edit::Delete => text.pop(),
        Edit::Replace { from, to } => {
            if text.ends_with(from) {
                text.pop();
                text.push(to);
                Some(from)
            } else {
                None
            }
        }
    }
}

fn main() {
    let mut s = String::new();
    apply(&mut s, Edit::Insert('a'));
    let old = apply(&mut s, Edit::Replace { from: 'a', to: 'é' });
    if let Some(ch) = old {
        println!("removed {ch}");
    }
    assert_eq!(apply(&mut s, Edit::Delete), Some('é'));
    assert_eq!(apply(&mut s, Edit::Delete), None);
}
```

An `Edit` holds one of three variants. `Delete` carries no data. `Insert` carries a tuple-like field. `Replace` has two named fields. A pattern both tests the variant and introduces local names for its contents. If you add a new variant, this `match` needs a new arm.

`Option<T>` is the standard library enum for an optional value. Its variants `Some(T)` and `None` are in scope automatically. Here the function returns the character removed, if any. Inserting an a succeeds and returns `None` because no character was removed.

Use `if let` when you only care about one pattern. Use `match` if the empty case also needs work. `if let Some(value) = stack.pop()` works the same way for a `Vec`. For a fallback value, `old.unwrap_or('?')` yields the character or a question mark. Calling `unwrap()` on `None` panics.

`String::pop` removes a whole character even if it occupies more than one byte. The second delete sees an empty string, so it returns `None`.

## Implement an undo stack
id: edit_history
summary: Implement undo for text edits with an enum and a stack of previous values.
difficulty: medium
minutes: 20
concepts: struct, enum, Vec, methods, Option

Implement `History::apply`. The attribute `#[derive(Default)]` generates `History::default()` by using each field’s default value. The grader starts with empty text and an empty stack. `Append(s)` adds the whole string as one edit. `Backspace` removes one Unicode scalar value. `Undo` restores the exact text before the most recent edit that changed it, then removes that history entry. Undo itself creates no entry. An empty append, backspace on empty text and undo with no history all do nothing.

After `Append("ab")`, `Append("é")`, `Backspace`, `Undo`, `Undo` the successive texts are `"ab"`, `"abé"`, `"ab"`, `"abé"`, `"ab"`. The grader records the text after each command. You may store a full copy before each change. Inputs have at most 100 commands.

### Hints
- Match the command first. Use a guard to skip edits that would leave the text unchanged.
- push a clone of the old text before a real edit. On Undo, pop returns an Option<String>.

### Starter
```rust
#[derive(Default)]
struct History {
    text: String,
    past: Vec<String>,
}

enum Edit { Append(String), Backspace, Undo }

impl History {
    fn apply(&mut self, edit: Edit) {
    }
}
```

### Solution
```rust
#[derive(Default)]
struct History {
    text: String,
    past: Vec<String>,
}

enum Edit { Append(String), Backspace, Undo }

impl History {
    fn apply(&mut self, edit: Edit) {
        match edit {
            Edit::Append(s) if !s.is_empty() => {
                self.past.push(self.text.clone());
                self.text.push_str(&s);
            }
            Edit::Backspace if !self.text.is_empty() => {
                self.past.push(self.text.clone());
                self.text.pop();
            }
            Edit::Undo => {
                if let Some(old) = self.past.pop() {
                    self.text = old;
                }
            }
            _ => {}
        }
    }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(commands):
    text, past, out = "", [], []
    for op, s in commands:
        if op == 2:
            if past:
                text = past.pop()
        else:
            new = text + s if op == 0 else text[:-1]
            if new != text:
                past.append(text)
                text = new
        out.append(text)
    return out


def cases():
    return [{'commands': x} for x in [[], [(2,""), (1,"")], [(0,"ab"),(0,"é"),(1,""),(2,""),(2,"")],
        [(0,"abc"),(0,""),(2,""),(2,"")], [(0,"東京"),(1,""),(1,""),(1,""),(2,""),(2,"")],
        [(0,"a"),(0,"b"),(2,""),(0,"c"),(2,""),(2,"")], [(0,"x")]*50 + [(2,"")]*50]]


def build():
    return Problem(slug="edit_history", title="Implement an undo stack", difficulty="medium",
                   summary="struct, enum, Vec, methods, Option", params=['commands'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let commands: Vec<(i32, String)> = gym_io::arg(args, 0);
        gym_io::timed(move || {
            let mut h = History::default();
            commands.into_iter().map(|(op, s)| {
                h.apply(match op { 0 => Edit::Append(s), 1 => Edit::Backspace, _ => Edit::Undo });
                h.text.clone()
            }).collect::<Vec<_>>()
        })
    }));
}
```

### Editorial
`Default` constructs empty strings and vectors here. The last element of `past` is always the text to restore on the next undo. Restoring it moves a string out of the vector. Cloning a snapshot costs time and space proportional to the old text length. Storing inverse edits would use less space for long documents.

```rust
#[derive(Default)]
struct History {
    text: String,
    past: Vec<String>,
}

enum Edit { Append(String), Backspace, Undo }

impl History {
    fn apply(&mut self, edit: Edit) {
        match edit {
            Edit::Append(s) if !s.is_empty() => {
                self.past.push(self.text.clone());
                self.text.push_str(&s);
            }
            Edit::Backspace if !self.text.is_empty() => {
                self.past.push(self.text.clone());
                self.text.pop();
            }
            Edit::Undo => {
                if let Some(old) = self.past.pop() {
                    self.text = old;
                }
            }
            _ => {}
        }
    }
}
```

## Destructuring, guards and slice patterns
id: rust_patterns
minutes: 10
summary: Take a value apart in one step with struct, tuple and slice patterns, then narrow an arm with a guard or a binding.
concepts: patterns, match guards, @ bindings, slice patterns, let else, while let

A pattern describes the shape of a value and names the parts you want. You have used patterns in `match` and `let` already. This program shows the rest of the pattern language.

```rust
#[derive(Debug)]
enum Shape {
    Circle { radius: u32 },
    Rect { width: u32, height: u32 },
}

fn describe(shape: &Shape) -> String {
    match shape {
        Shape::Circle { radius: 0 } => "point".to_string(),
        Shape::Circle { radius: r @ 1..=9 } => format!("small circle {r}"),
        Shape::Circle { radius } => format!("circle {radius}"),
        Shape::Rect { width, height } if width == height => format!("square {width}"),
        Shape::Rect { width, .. } => format!("rect {width} wide"),
    }
}

fn middle(values: &[i32]) -> &[i32] {
    match values {
        [_, inner @ .., _] => inner,
        _ => &[],
    }
}

fn port(setting: &str) -> Option<u16> {
    let Some((_, text)) = setting.split_once(':') else {
        return None;
    };
    text.parse().ok()
}

fn main() {
    assert_eq!(describe(&Shape::Circle { radius: 0 }), "point");
    assert_eq!(describe(&Shape::Circle { radius: 4 }), "small circle 4");
    assert_eq!(describe(&Shape::Rect { width: 3, height: 3 }), "square 3");
    assert_eq!(describe(&Shape::Rect { width: 3, height: 5 }), "rect 3 wide");

    assert_eq!(middle(&[1, 2, 3, 4]), [2, 3]);
    assert!(middle(&[1]).is_empty());

    let (x, y) = (3, -3);
    let [first, .., last] = [10, 20, 30, 40];
    assert_eq!((x + y, first + last), (0, 50));

    assert_eq!(port("localhost:8080"), Some(8080));
    assert_eq!(port("localhost"), None);
    assert!(matches!(port("a:b"), None));

    let mut stack = vec![1, 2, 3];
    while let Some(top) = stack.pop() {
        if top == 2 {
            break;
        }
    }
    assert_eq!(stack, [1]);
}
```

| Pattern | What it matches | What it binds |
|---|---|---|
| `Shape::Circle { radius: 0 }` | A circle whose radius is the literal 0 | Nothing |
| `radius: r @ 1..=9` | A radius in the range 1 to 9 | `r`, the matched radius |
| `Shape::Rect { width, .. }` | Any rectangle | `width`. The two dots skip the other fields. |
| `[_, inner @ .., _]` | A slice of at least two elements | `inner`, the subslice between the ends |
| `[first, .., last]` | An array or slice with a first and a last element | Both ends |

**Arms are tried from top to bottom.** The zero circle comes first because the last circle arm would accept it too. A guard such as `if width == height` runs after the shape matches. The compiler ignores guards when it checks that a `match` is exhaustive, so a guarded arm needs an unguarded arm after it.

**Matching through a reference.** `shape` has type `&Shape`, and the patterns name no `&`. Rust then binds `radius` and `width` as references into the shape. Nothing is moved out of it. That is why `width == height` compares two `&u32` values.

**Refutable and irrefutable.** `let (x, y) = ...` can never fail, so a plain `let` accepts it. A pattern such as `Some(...)` can fail. `let ... else` handles that case: the `else` block must leave the function or loop with `return`, `break`, `continue` or a panic. After the statement, `text` is an ordinary variable for the rest of the function. `matches!` turns any pattern into a boolean.

Delete the last arm of `describe`. The compiler rejects the `match` with E0004 and names a pattern you no longer cover, `&Shape::Rect { .. }`. Exhaustiveness checking is what makes it safe to add a variant later: every `match` without a catch-all arm stops compiling until you decide what the new variant means there.

## Evaluate a stack program with slice patterns
id: stack_machine
summary: Evaluate postfix arithmetic by matching each token together with the top of the stack.
difficulty: medium
minutes: 20
concepts: slice patterns, match, tuples, Result, parse

A postfix program is a list of tokens. An integer pushes itself. `+`, `-` and `*` pop two values and push the result, with the deeper value on the left: `7 2 -` leaves 5. `dup` pushes a copy of the top value, `swap` exchanges the top two and `drop` removes the top value.

Return `Ok(value)` when the program ends with exactly one value on the stack. Return `Err(index)` with the position of the first token that cannot run. A token cannot run when the stack is too short for it or when it is neither an operation nor an `i64` literal. If every token runs but the final stack does not hold exactly one value, return `Err(tokens.len())`.

`["2", "3", "+", "4", "*"]` gives `Ok(20)`. `["1", "+"]` gives `Err(1)`. `["1", "2"]` gives `Err(2)`. Intermediate values fit in `i64`.

### Hints
- Match on the pair (token, stack.as_slice()). The pattern [.., a, b] names the top two values without popping them.
- List the operation names once more with a wildcard stack to catch underflow before the arm that parses a number.

### Starter
```rust
fn solve(tokens: &[&str]) -> Result<i64, usize> {
    Err(0)
}
```

### Solution
```rust
fn solve(tokens: &[&str]) -> Result<i64, usize> {
    let mut stack: Vec<i64> = Vec::new();
    for (index, &token) in tokens.iter().enumerate() {
        let (used, pushed) = match (token, stack.as_slice()) {
            ("+", &[.., a, b]) => (2, vec![a + b]),
            ("-", &[.., a, b]) => (2, vec![a - b]),
            ("*", &[.., a, b]) => (2, vec![a * b]),
            ("swap", &[.., a, b]) => (2, vec![b, a]),
            ("dup", &[.., a]) => (0, vec![a]),
            ("drop", &[.., _]) => (1, vec![]),
            ("+" | "-" | "*" | "swap" | "dup" | "drop", _) => return Err(index),
            (number, _) => (0, vec![number.parse().map_err(|_| index)?]),
        };
        stack.truncate(stack.len() - used);
        stack.extend(pushed);
    }
    match stack[..] {
        [value] => Ok(value),
        _ => Err(tokens.len()),
    }
}
```

### Files
```python file=problem.py
import re

from gymkit.spec import Problem

OPS = {"+": 2, "-": 2, "*": 2, "swap": 2, "dup": 1, "drop": 1}


def reference(tokens):
    stack = []
    for index, token in enumerate(tokens):
        if token in OPS:
            if len(stack) < OPS[token]:
                return [False, index]
            if token == "dup":
                stack.append(stack[-1])
            elif token == "drop":
                stack.pop()
            else:
                b, a = stack.pop(), stack.pop()
                stack.extend({"+": [a + b], "-": [a - b], "*": [a * b], "swap": [b, a]}[token])
        elif re.fullmatch(r"[+-]?[0-9]+", token) and -2**63 <= int(token) < 2**63:
            stack.append(int(token))
        else:
            return [False, index]
    return [True, stack[0]] if len(stack) == 1 else [False, len(tokens)]


def cases():
    programs = ["2 3 + 4 *", "1 +", "1 2", "", "7 2 -", "5 dup *", "1 2 swap -", "4 9 drop", "drop",
                "3 dup dup * * 1 swap -", "1 2 3 + + 4 x", "-8 +2 *", "9223372036854775807", "9223372036854775808",
                "1 2 + +", "6 1.5 *", "2 swap", "10 20 30 swap drop -", "1 dup dup dup + + + dup *",
                " ".join(["1"] * 400 + ["+"] * 399), " ".join(["1", "2"] * 300 + ["-"] * 598 + ["dup"])]
    return [{"tokens": p.split()} for p in programs]


def build():
    return Problem(slug="stack_machine", title="Evaluate a stack program with slice patterns", difficulty="medium",
                   summary="slice patterns, match, tuples, Result, parse", params=["tokens"], reference=reference,
                   functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let tokens: Vec<String> = gym_io::arg(args, 0);
        gym_io::timed(move || {
            let borrowed: Vec<&str> = tokens.iter().map(String::as_str).collect();
            match solve(&borrowed) {
                Ok(value) => (true, value),
                Err(index) => (false, index as i64),
            }
        })
    }));
}
```

### Editorial
The scrutinee is a pair, so one arm can require both a token and a stack shape. `&[.., a, b]` copies the top two integers out of the borrowed slice. The borrow of the stack ends with the `match`, which lets the two statements after it change the vector. The catch-all arm for operation names must come before the number arm. Otherwise `+` on a short stack would be reported as a bad literal, which happens to give the same index here but would hide the distinction in a real interpreter.

`number.parse()` infers `i64` from the stack's element type. `map_err(|_| index)?` converts the parse error into the function's error type and returns early. The final `match` uses a slice pattern again: exactly one element or failure.

Each arm allocates a small vector. An interpreter on a hot path would pop into locals and push results directly.

```rust
fn solve(tokens: &[&str]) -> Result<i64, usize> {
    let mut stack: Vec<i64> = Vec::new();
    for (index, &token) in tokens.iter().enumerate() {
        let (used, pushed) = match (token, stack.as_slice()) {
            ("+", &[.., a, b]) => (2, vec![a + b]),
            ("-", &[.., a, b]) => (2, vec![a - b]),
            ("*", &[.., a, b]) => (2, vec![a * b]),
            ("swap", &[.., a, b]) => (2, vec![b, a]),
            ("dup", &[.., a]) => (0, vec![a]),
            ("drop", &[.., _]) => (1, vec![]),
            ("+" | "-" | "*" | "swap" | "dup" | "drop", _) => return Err(index),
            (number, _) => (0, vec![number.parse().map_err(|_| index)?]),
        };
        stack.truncate(stack.len() - used);
        stack.extend(pushed);
    }
    match stack[..] {
        [value] => Ok(value),
        _ => Err(tokens.len()),
    }
}
```

## Parsing and returning Result
id: rust_result
minutes: 10
summary: Distinguish missing text from malformed numbers and propagate errors with the question mark operator.
concepts: Result, parse, map_err, ok_or, question mark, errors

The line `n= 12` can be wrong in two ways. The equals sign may be missing, or the number may be bad. A caller may want to treat the two differently. `Result` carries either the value or the reason, and `?` hands a failure to the caller in one character.

```rust
#[derive(Debug, PartialEq)]
enum Error {
    MissingEquals,
    BadNumber(String),
}

fn read_count(line: &str) -> Result<u32, Error> {
    let (_, raw) = line.split_once('=').ok_or(Error::MissingEquals)?;
    let number = raw.trim().parse::<u32>()
        .map_err(|_| Error::BadNumber(raw.to_owned()))?;
    Ok(number)
}

fn main() {
    assert_eq!(read_count("n= 12"), Ok(12));
    assert_eq!(read_count("n"), Err(Error::MissingEquals));
    assert_eq!(read_count("n=-1"), Err(Error::BadNumber("-1".into())));
}
```

`Result<T, E>` is an enum. `Ok(value)` contains a `T`. `Err(reason)` contains an `E`. A caller can handle different failures separately.

1. `split_once('=')` returns `Option<(&str, &str)>`. `ok_or` turns `None` into an error and wraps a present pair in `Ok`.
2. `?` extracts that pair on success. On failure it returns from `read_count` immediately. The pattern `(_, raw)` ignores the first field.
3. `parse::<u32>()` selects the target type explicitly. A negative number or a number larger than `u32::MAX` fails to parse.
4. `map_err` applies the closure `|_| Error::BadNumber(raw.to_owned())` only on failure. The bars enclose the parameter. Here `_` discards the parser's error while the body copies the bad field for the caller. The final `?` extracts the integer or returns the new error.

Here is the equivalent `match` for the first line of `read_count`.

```text
let (_, raw) = match line.split_once('=') {
    Some(pair) => pair,
    None => return Err(Error::MissingEquals),
};
```

When error types differ, `?` can convert them using `From` if an implementation exists. Use `map_err` to add context, such as which field failed. In the assertion, `"-1".into()` converts the literal into the `String` expected by the variant.

## Parse an inclusive byte range
id: parse_range
summary: Parse two byte values from a range and distinguish missing delimiters, invalid numbers and reversed bounds.
difficulty: medium
minutes: 17
concepts: Result, Option, split_once, u8, enum

Parse text of the form `start..end` into a pair of `u8` values. First split once on `".."`. Return `Missing` if it is absent. Trim both fields, parse the left and then the right with `parse::<u8>()`, returning `Left` or `Right` at the first failure. Return `Reversed` if both values are valid and the first exceeds the second.

`" 3 .. 9 "` gives `Ok((3, 9))`. `"7..7"` is valid. `"260..x"` gives `Err(Error::Left)`, `"8..1..2"` gives `Err(Error::Right)`. The grader displays the pair as `"3..9"` or the name of the error.

### Hints
- Convert split_once's Option to a Result with ok_or.
- Use two map_err calls to preserve which side failed. Only compare after both parses succeed.

### Starter
```rust
#[derive(Debug)]
enum Error { Missing, Left, Right, Reversed }

fn solve(text: &str) -> Result<(u8, u8), Error> {
    Err(Error::Missing)
}
```

### Solution
```rust
#[derive(Debug)]
enum Error { Missing, Left, Right, Reversed }

fn solve(text: &str) -> Result<(u8, u8), Error> {
    let (a, b) = text.split_once("..").ok_or(Error::Missing)?;
    let a = a.trim().parse::<u8>().map_err(|_| Error::Left)?;
    let b = b.trim().parse::<u8>().map_err(|_| Error::Right)?;
    if a > b { return Err(Error::Reversed); }
    Ok((a, b))
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(text):
    import re
    if '..' not in text:
        return 'Missing'
    a, b = text.split('..', 1)
    values = []
    for s, side in [(a.strip(), "Left"), (b.strip(), "Right")]:
        if not re.fullmatch(r'\+?[0-9]+', s) or int(s) > 255:
            return side
        values.append(int(s))
    a, b = values
    return 'Reversed' if a > b else f'{a}..{b}'


def cases():
    return [{'text': x} for x in ["", "12", " 3 .. 9 ", "7..7", "260..x", "8..1..2", "0..255", "1..256", "-1..2", "9..0",
        "..2", "2..", "12..a", " +1 .. 03 ", "2..9_9", "bad..bad", "٣..4"]]


def build():
    return Problem(slug="parse_range", title="Parse an inclusive byte range", difficulty="medium",
                   summary="Result, Option, split_once, u8, enum", params=['text'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let text: String = gym_io::arg(args, 0);
        gym_io::timed(move || match solve(&text) {
            Ok((a,b)) => format!("{a}..{b}"),
            Err(e) => format!("{e:?}"),
        })
    }));
}
```

### Editorial
A split failure occurs before either parse. Splitting once leaves a second delimiter in the right field, which fails integer parsing. The `u8` parser checks bounds, accepts a leading plus and rejects separators such as underscores in input text.

```rust
#[derive(Debug)]
enum Error { Missing, Left, Right, Reversed }

fn solve(text: &str) -> Result<(u8, u8), Error> {
    let (a, b) = text.split_once("..").ok_or(Error::Missing)?;
    let a = a.trim().parse::<u8>().map_err(|_| Error::Left)?;
    let b = b.trim().parse::<u8>().map_err(|_| Error::Right)?;
    if a > b { return Err(Error::Reversed); }
    Ok((a, b))
}
```

## Separate a missing setting from a bad value
id: optional_parse
minutes: 10
summary: Transpose Option<Result<T, E>> into Result<Option<T>, E> so the question mark can propagate a parsing error.
concepts: Option, Result, transpose, as_deref, parse

A configuration file may omit a timeout. A user who writes `timeout=soon` should see a parse error. Using `.ok()` on the parse result would turn that typo into the same `None` as an absent setting.

```rust
use std::num::ParseIntError;

fn timeout(raw: Option<&str>) -> Result<Option<u16>, ParseIntError> {
    let parsed = raw.map(str::parse::<u16>);
    parsed.transpose()
}

fn main() -> Result<(), ParseIntError> {
    let setting = Some(String::from("0"));
    assert_eq!(timeout(setting.as_deref())?, Some(0));
    assert_eq!(setting.unwrap(), "0");
    assert_eq!(timeout(None)?.unwrap_or(30), 30);
    assert!(timeout(Some("soon")).is_err());
    assert!(timeout(Some("65536")).is_err());
    Ok(())
}
```

`as_deref` borrows an `Option<String>` as an `Option<&str>`. The caller still owns its string. `Option::map` calls the supplied function once for `Some` and skips it for `None`. Here the function is `str::parse::<u16>`. Omitting parentheses passes the function itself.

| Input | After `map` | After `transpose` |
|---|---|---|
| `None` | `None` | `Ok(None)` |
| `Some("0")` | `Some(Ok(0))` | `Ok(Some(0))` |
| `Some("soon")` | `Some(Err(e))` | `Err(e)` |

In `timeout(None)?.unwrap_or(30)`, the `?` handles the outer `Result`. Only the successful path reaches `unwrap_or`. The default therefore applies to absence alone. An explicit zero remains zero.

## Parse an optional retry limit with line numbers
id: retry_setting
summary: Parse a configuration file and distinguish an absent limit from an invalid or repeated setting.
difficulty: medium
minutes: 22
concepts: Option, Result, parsing, enumerate

Read one configuration string. Ignore blank lines and lines whose first non-whitespace character is `#`. Every other line must contain `=` and a nonempty key. Split only at the first `=`. Trim whitespace around key and value. Ignore well-formed entries for keys other than the exact name `retries`.

Return `Ok(None)` when the setting is absent. Otherwise return `Ok(Some(n))` for a single value consisting of ASCII digits in the range 0 to 255. Leading zeros are valid. An empty value, a sign, an inline comment or a repeated `retries` key is an error. Return `Err(line_number)` at the first invalid line, counting from 1 including comments and blank lines.

`"# old\nmode=a=b\nretries = 007"` gives `Ok(Some(7))`. `"retries=0\n\nretries=2"` gives `Err(3)`. The grader prints `missing`, `value 7` or `error 3` for these result shapes.

For the digit check, `value.bytes().all(|b| b.is_ascii_digit())` visits each byte and stops at the first failure. The expression between the parentheses is a small function called a closure. Its parameter `b` sits between vertical bars. Chapter 6 covers closures in detail.

### Hints
- Track the setting as an Option. A value of zero counts as present.
- Use split_once and ok_or to attach a line number to a missing separator. Check digits before parsing because a plus sign can otherwise be accepted.

### Starter
```rust
fn solve(text: &str) -> Result<Option<u8>, usize> {
    todo!()
}
```

### Solution
```rust
fn solve(text: &str) -> Result<Option<u8>, usize> {
    let mut setting = None;
    for (i, line) in text.lines().enumerate() {
        let n = i + 1;
        let line = line.trim();
        if line.is_empty() || line.starts_with('#') { continue; }
        let (key, raw) = line.split_once('=').ok_or(n)?;
        let key = key.trim();
        if key.is_empty() { return Err(n); }
        if key != "retries" { continue; }
        let value = raw.trim();
        if setting.is_some() || !value.bytes().all(|b| b.is_ascii_digit()) {
            return Err(n);
        }
        setting = Some(value.parse::<u8>().map_err(|_| n)?);
    }
    Ok(setting)
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(text):
    value = None
    for i, line in enumerate(text.split('\n'), 1):
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        key, sep, raw = line.partition('=')
        if not sep or not key.strip():
            return f'error {i}'
        if key.strip() == 'retries':
            raw = raw.strip()
            if value is not None or not raw.isascii() or not raw.isdigit() or int(raw) > 255:
                return f'error {i}'
            value = int(raw)
    return 'missing' if value is None else f'value {value}'


def cases():
    return [{'text': x} for x in ["", "  # skip\nmode=a=b", "retries=0", "# old\nmode=a=b\nretries = 007",
        "retries=0\n\nretries=2", "Retries=99", "retries=+1", "retries=256", "retries=255\r\n",
        "retries=", "retries=٢", "a=b\nbad\nretries=x", "=a", "retries=1 # ok", "retries=2\nbad"]]


def build():
    return Problem(slug="retry_setting", title="Parse an optional retry limit with line numbers", difficulty="medium",
                   summary="Option, Result, parsing, enumerate", params=['text'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let text: String = gym_io::arg(args, 0);
        gym_io::timed(move || match solve(&text) {
            Ok(None) => "missing".to_string(),
            Ok(Some(n)) => format!("value {n}"),
            Err(n) => format!("error {n}"),
        })
    }));
}
```

### Editorial
Number the lines before skipping comments. Validate each line while its original position is available. An empty byte sequence passes `all`, but parsing the empty string still fails. Keeping the parsed number in Some distinguishes zero from absence. Delaying parsing until after the loop could report a later malformed line first.

```rust
fn solve(text: &str) -> Result<Option<u8>, usize> {
    let mut setting = None;
    for (i, line) in text.lines().enumerate() {
        let n = i + 1;
        let line = line.trim();
        if line.is_empty() || line.starts_with('#') { continue; }
        let (key, raw) = line.split_once('=').ok_or(n)?;
        let key = key.trim();
        if key.is_empty() { return Err(n); }
        if key != "retries" { continue; }
        let value = raw.trim();
        if setting.is_some() || !value.bytes().all(|b| b.is_ascii_digit()) {
            return Err(n);
        }
        setting = Some(value.parse::<u8>().map_err(|_| n)?);
    }
    Ok(setting)
}
```

# 6 · Iterators and collections
Transform a sequence, count words and choose a collection by the operations you need.

## Closures and iterator pipelines
id: rust_iterators
minutes: 10
summary: Track the item type through iter, copied, filter and map, then drive the iterator with a consumer.
concepts: Iterator, closures, iter, map, filter, collect, fold

Take the nonnegative numbers, square them and keep the first two. A loop needs an index, a counter and an early exit for that. An iterator chain states each step once and does no more work than the result needs. The `calls` counter below proves it.

```rust
fn main() {
    let xs = vec![2, -1, 0, 3, 4];
    let min = 0;
    let mut calls = 0;
    let squares = xs.iter().copied()
        .filter(|&x| x >= min)
        .map(|x| {
            calls += 1;
            x * x
        });

    let first: Vec<i32> = squares.take(2).collect();
    assert_eq!(first, [4, 0]);
    assert_eq!(calls, 2);
    assert_eq!(xs.iter().sum::<i32>(), 8);

    let digits = [2, 0, 7];
    let number = digits.into_iter().fold(0, |acc, d| 10 * acc + d);
    assert_eq!(number, 207);
}
```

A closure is a function value written with parameters between vertical bars. It can use local variables from the surrounding scope. The filter reads `min` and the mapping closure mutably borrows `calls`. Rust infers the parameter types from the iterator.

| Expression | What one call receives or produces |
|---|---|
| `xs.iter()` | Produces `&i32` and leaves the vector in place. |
| `.copied()` | Copies an integer from each reference. |
| `.filter(...)` | The predicate borrows each item to test it. The pattern copies the integer from `&i32`. |
| `.map(...)` | The closure takes the surviving integer by value. |
| `.take(2)` | Stops after the first two outputs. |

Constructing `squares` does no multiplication. `collect` asks for an item. The first request produces 4. The second skips −1 and produces 0. Neither 3 nor 4 reaches the closure. Move `take(2)` before `filter` and the output becomes `[4]`.

Use `iter_mut()` for mutable references and `into_iter()` to consume an owned vector. For `Vec<String>` the respective items are `&String`, `&mut String` and `String`. Choose `collect::<Vec<_>>()` to gather results, `sum` for a total or `fold` for an accumulator of your own. The last fold goes through 0 → 2 → 20 → 207.

## Parse a column without losing errors
id: parse_columns
summary: Parse a column of integers and report the original line number of the first invalid value.
difficulty: medium
minutes: 17
concepts: iterators, collect, Result, enumerate

Read a string of lines. Ignore whitespace-only lines. Trim each remaining line and parse it as `i32`. Return the values in order, or `Err(n)` for the first failed parse where n is the original one-based line number. Try using an iterator and `collect`.

`"12\n\n -3\n"` gives `Ok(vec![12, -3])`. `"12\n\n?\n7"` gives `Err(3)`. The grader displays the values or the failing line as a string such as `"line 3"`.

### Hints
- Call enumerate before filtering so blank lines still count toward line numbers.
- An iterator of `Result<T, E>` can collect into `Result<Vec<T>, E>`. Map a parse error to its original line number.

### Starter
```rust
fn solve(text: &str) -> Result<Vec<i32>, usize> {
    Ok(Vec::new())
}
```

### Solution
```rust
fn solve(text: &str) -> Result<Vec<i32>, usize> {
    text.lines()
        .enumerate()
        .filter(|(_, line)| !line.trim().is_empty())
        .map(|(i, line)| line.trim().parse::<i32>().map_err(|_| i + 1))
        .collect()
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(text):
    import re
    out = []
    for i, line in enumerate(text.split('\n'), 1):
        s = line.strip()
        if not s:
            continue
        if not re.fullmatch('[+-]?[0-9]+', s) or not -2**31 <= int(s) < 2**31:
            return f'line {i}'
        out.append(int(s))
    return str(out)


def cases():
    return [{'text': x} for x in ["", "12\n\n -3\n", "12\n\n?\n7", "  \n ", "x\n2\ny", "0\r\n+7\r\n", "1\n2147483648", "1_0", "-2147483648\n2147483647", "5\n5"]]


def build():
    return Problem(slug="parse_columns", title="Parse a column without losing errors", difficulty="medium",
                   summary="iterators, collect, Result, enumerate", params=['text'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let text: String = gym_io::arg(args, 0);
        gym_io::timed(move || match solve(&text) {
            Ok(xs) => format!("{xs:?}"),
            Err(i) => format!("line {i}"),
        })
    }));
}
```

### Editorial
The return type determines what `collect` builds. With `Result<Vec<i32>, usize>` it stops at the first error. With `Vec<Result<i32, usize>>` it would retain every success and failure. Using `filter_map` with `.ok()` would quietly lose invalid rows.

```rust
fn solve(text: &str) -> Result<Vec<i32>, usize> {
    text.lines()
        .enumerate()
        .filter(|(_, line)| !line.trim().is_empty())
        .map(|(i, line)| line.trim().parse::<i32>().map_err(|_| i + 1))
        .collect()
}
```

## Overlapping windows and exact chunks
id: slice_windows
minutes: 11
summary: Choose whether adjacent groups should share elements, and decide what to do with an incomplete final group.
concepts: windows, chunks_exact, remainder, zip, slices

The numbers `[2, 5, 4, 9, 8]` might be readings taken over time or alternating left and right audio samples. The grouping rule changes which values belong together.

```rust
fn main() {
    let xs = [2, 5, 4, 9, 8];
    let changes: Vec<_> = xs.windows(2).map(|w| w[1] - w[0]).collect();
    assert_eq!(changes, [3, -1, 5, -1]);

    let mut pairs = xs.chunks_exact(2);
    let sums: Vec<_> = pairs.by_ref().map(|p| p[0] + p[1]).collect();
    assert_eq!(sums, [7, 13]);
    assert_eq!(pairs.remainder(), &[8]);

    let shifted: Vec<_> = xs.iter().zip(xs.iter().skip(2))
        .map(|(&old, &new)| new - old)
        .collect();
    assert_eq!(shifted, [2, 4, 4]);
}
```

`windows(2)` advances by one item, yielding `[2, 5]`, `[5, 4]`, `[4, 9]` and `[9, 8]`. Each window borrows a slice. The adjacent windows share an element. A mutable iterator with the same overlap would let the caller hold two mutable references to that element.

`chunks_exact(2)` advances by two and leaves the last item for `remainder`. `by_ref` lets the adapter borrow the iterator for the sum calculation so it remains available afterward. Ordinary `chunks(2)` would yield a one-element chunk at the end and indexing it at 1 would panic. All three grouping methods require a nonzero size.

`zip` stops when either input ends. Pairing a sequence with itself shifted by two gives `(2, 4)`, `(5, 9)` and `(4, 8)`. Each difference tells us how much a two-item sum changes when the window moves one place. Starting at 7, the next sums are 9, 13 and 17.

## Find the earliest interval with the largest sum
id: peak_window
summary: Find the highest-sum interval in a single pass, handling negative values and ties.
difficulty: medium
minutes: 23
concepts: zip, slices, rolling sums, widening

Return `Some((start, sum))` for the highest-sum contiguous interval of exactly `width` readings. Use the earliest zero-based index for ties. Return `None` for width zero or larger than the input. A valid interval can have a negative sum.

For `[4, -2, 5, -2, 5]` and width 2, the answer is `Some((1, 3))`. Up to 100,000 readings can each span the full `i32` range. Compute sums in `i64`. Use linear time and constant extra space. The grader represents `None` as an empty list and `Some((i, s))` as `[i, s]`.

### Hints
- Initialize the best result from the first complete interval. Zero is an invalid starting score for all-negative data.
- Pair each outgoing value with the value width places later. Widen each one before subtracting.

### Starter
```rust
fn solve(xs: &[i32], width: usize) -> Option<(usize, i64)> {
    todo!()
}
```

### Solution
```rust
fn solve(xs: &[i32], width: usize) -> Option<(usize, i64)> {
    if width == 0 || width > xs.len() { return None; }
    let mut sum: i64 = xs[..width].iter().copied().map(i64::from).sum();
    let mut best = (0, sum);
    for (i, (&old, &new)) in xs.iter().zip(&xs[width..]).enumerate() {
        sum += i64::from(new) - i64::from(old);
        if sum > best.1 { best = (i + 1, sum); }
    }
    Some(best)
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(xs, width):
    if not 0 < width <= len(xs):
        return []
    s = sum(xs[:width])
    best = [0, s]
    for i in range(width, len(xs)):
        s += xs[i] - xs[i-width]
        if s > best[1]:
            best = [i-width+1, s]
    return best


def cases():
    return [dict(zip(['xs', 'width'], row)) for row in [([],0),([],1),([1],0),([1],2),([4,-2,5,-2,5],2),([-9,-8,-7,-6],2),
        ([0,0,0],1),([-2**31,2**31-1],1),([2**31-1]*4,4),([2,-1,2,-1],3),
        (list(range(-500,500)),435)]]


def build():
    return Problem(slug="peak_window", title="Find the earliest interval with the largest sum", difficulty="medium",
                   summary="zip, slices, rolling sums, widening", params=['xs', 'width'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let xs: Vec<i32> = gym_io::arg(args, 0);
        let width: usize = gym_io::arg(args, 1);
        gym_io::timed(move || match solve(&xs, width) {
            Some((i, sum)) => vec![i as i64, sum],
            None => Vec::new(),
        })
    }));
}
```

### Editorial
At iteration i the old window starts at i and the incoming reading ends the window starting at i + 1. Subtract the outgoing reading and add the incoming one. Strict comparison keeps the earlier index on ties. Recomputing each window sum would visit up to width elements per step.

```rust
fn solve(xs: &[i32], width: usize) -> Option<(usize, i64)> {
    if width == 0 || width > xs.len() { return None; }
    let mut sum: i64 = xs[..width].iter().copied().map(i64::from).sum();
    let mut best = (0, sum);
    for (i, (&old, &new)) in xs.iter().zip(&xs[width..]).enumerate() {
        sum += i64::from(new) - i64::from(old);
        if sum > best.1 { best = (i + 1, sum); }
    }
    Some(best)
}
```

## Maps, sets and queues
id: rust_collections
minutes: 10
summary: Use entry for counting, a set for membership and a deque for a queue.
concepts: HashMap, BTreeMap, HashSet, VecDeque, entry, collections

Count how often each word occurs and remember the order in which new words first appeared. That is three questions: how many, seen before, and who is next. Each has a collection built for it.

```rust
use std::collections::{HashMap, HashSet, VecDeque};

fn main() {
    let mut counts: HashMap<&str, usize> = HashMap::new();
    let mut seen = HashSet::new();
    let mut queue = VecDeque::new();

    for word in "pear apple pear".split_whitespace() {
        *counts.entry(word).or_insert(0) += 1;
        if seen.insert(word) {
            queue.push_back(word);
        }
    }

    assert_eq!(counts.get("pear"), Some(&2));
    assert_eq!(counts.get("plum"), None);
    assert_eq!(queue.pop_front(), Some("pear"));
    assert_eq!(queue.pop_front(), Some("apple"));
    assert_eq!(queue.pop_front(), None);
}
```

`use` brings names from a module into scope. `std::collections::{HashMap, HashSet}` imports two names with a shared path. Common types including `Vec` and `String` are in the prelude and usually need no import.

**Follow the first pear.** `entry("pear")` identifies the slot for its key. `or_insert(0)` puts zero there if the slot is vacant and returns `&mut usize` either way. The leading `*` writes through that reference. The second pear finds 1 and changes it to 2.

`HashSet::insert` returns true for a new value. The queue therefore sees only the first occurrence of each word. `push_back` and `pop_front` give first-in, first-out order. A `Vec` with `push` and `pop` gives last-in, first-out order. Removing index 0 from a vector shifts the remaining items.

| Requirement | Collection |
|---|---|
| Look up a value by key | `HashMap<K, V>` with keys that implement `Eq` and `Hash` |
| Visit entries in key order | `BTreeMap<K, V>` with keys that implement `Ord` |
| Check membership | `HashSet<T>` or `BTreeSet<T>` for sorted iteration |
| Insert and remove at either end | `VecDeque<T>` |

Hash table iteration order is unspecified. To print reproducible output, sort the entries explicitly or choose an ordered collection.

## Print an ordered word count
id: word_counts
summary: Count words with ASCII case folding and print one row per word in sorted order.
difficulty: medium
minutes: 18
concepts: BTreeMap, entry, split_whitespace, String

Split the input on whitespace. Convert ASCII uppercase letters to lowercase and keep punctuation and non-ASCII characters unchanged. Return one `word count` row per distinct word in Rust string order. Separate rows with LF and omit the final newline.

`"Tea tea coffee Tea!"` gives `"coffee 1\ntea 2\ntea! 1"`. If there are no words, return an empty string.

### Hints
- to_ascii_lowercase returns an owned String suitable for use as a key.
- BTreeMap already iterates in key order. Build a vector of rows and join them.

### Starter
```rust
use std::collections::BTreeMap;

fn solve(text: &str) -> String {
    String::new()
}
```

### Solution
```rust
use std::collections::BTreeMap;

fn solve(text: &str) -> String {
    let mut counts = BTreeMap::new();
    for word in text.split_whitespace() {
        *counts.entry(word.to_ascii_lowercase()).or_insert(0usize) += 1;
    }
    let rows: Vec<_> = counts.into_iter()
        .map(|(word, n)| format!("{word} {n}"))
        .collect();
    rows.join("\n")
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(text):
    from collections import Counter
    import string
    counts = Counter(text.translate(str.maketrans(string.ascii_uppercase, string.ascii_lowercase)).split())
    return '\n'.join(f'{word} {counts[word]}' for word in sorted(counts))


def cases():
    return [{'text': x} for x in ["", "  ", "Tea tea coffee Tea!", "b a b c a b", "A\na\tB", "Ä ä A", "2 10 2", "x "*12, "hi, hi HI hi!"]]


def build():
    return Problem(slug="word_counts", title="Print an ordered word count", difficulty="medium",
                   summary="BTreeMap, entry, split_whitespace, String", params=['text'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let text: String = gym_io::arg(args, 0);
        gym_io::timed(move || solve(&text))
    }));
}
```

### Editorial
Each normalized word becomes an owned key. The entry API increments existing counts without a separate lookup. A tree stores k distinct keys and needs O(log k) comparisons per update. Lexicographic order places `10` before `2`.

```rust
use std::collections::BTreeMap;

fn solve(text: &str) -> String {
    let mut counts = BTreeMap::new();
    for word in text.split_whitespace() {
        *counts.entry(word.to_ascii_lowercase()).or_insert(0usize) += 1;
    }
    let rows: Vec<_> = counts.into_iter()
        .map(|(word, n)| format!("{word} {n}"))
        .collect();
    rows.join("\n")
}
```

# 7 · Generics, traits and lifetimes
Write functions over several types, return borrowed data and implement standard traits.

## Generic parameters and returned references
id: rust_lifetimes
minutes: 10
summary: Use a trait bound for an operation and a lifetime parameter to say which input a result can borrow.
concepts: generics, lifetimes, references, Ord, Option

A function that returns the smaller of two values should work for integers and for strings. If it returns a reference, the compiler must also know which argument the result may point into. Generics answer the first question. Lifetimes answer the second.

```rust
fn first<T>(xs: &[T]) -> Option<&T> {
    xs.first()
}

fn smaller<'a, T: Ord>(a: &'a T, b: &'a T) -> &'a T {
    if a <= b { a } else { b }
}

fn main() {
    let nums = [9, 2, 4];
    assert_eq!(first(&nums), Some(&9));
    assert_eq!(*smaller(&nums[0], &nums[1]), 2);

    let a = String::from("apple");
    let saved;
    {
        let b = String::from("pear");
        let answer = smaller(&a, &b);
        saved = answer.to_owned();
    }
    assert_eq!(saved, "apple");
}
```

`<T>` introduces a type parameter. The compiler substitutes the element type of the input slice at a call to `first`. The function borrows the first element. It needs no comparison or copying, so `T` needs no explicit trait bound.

`smaller` needs comparison. `T: Ord` requires a total ordering. Both integers and strings satisfy the bound. Ordinary floating-point types only provide a partial order because of NaN. For several bounds you can put `where T: Ord + Clone` after the return type and before the function body.

The compiler can infer the relationship in `first` because it has one borrowed input. Its full signature is `fn first<'a, T>(xs: &'a [T]) -> Option<&'a T>`. This omission is called lifetime elision.

With two possible sources, `'a` tells the caller that both inputs must stay valid for as long as it uses the returned reference. Replace `answer.to_owned()` with `answer` and E0597 points to the borrow of `b` and the later use of `saved`. Even though apple sorts first, the signature permits either result and `b` is dropped at the inner brace. A lifetime annotation describes a relationship. It cannot keep a local variable alive.

## Borrow a value from a table
id: lookup_borrow
summary: Return a reference to a table value whose lifetime is independent of the search key.
difficulty: medium
minutes: 15
concepts: lifetimes, slices, String, Option

Return a borrowed view of the value in the **first** pair whose key equals `key`. Return `None` when the key is absent. The result must remain usable after the search key is dropped. Read the supplied lifetime annotation before writing the body. Only the table and result share `'a`.

For `[("x", "one"), ("x", "two"), ("empty", "")]`, searching for `"x"` returns `Some("one")` and searching for `"empty"` returns `Some("")`. The grader shows missing values as an empty list and present ones as a list with one string.

### Hints
- The shared lifetime on the table and the output lets you return a view into any value in that table.
- Iterate with for (name, value) in table. value.as_str() borrows the String.

### Starter
```rust
fn solve<'a>(table: &'a [(String, String)], key: &str) -> Option<&'a str> {
    None
}
```

### Solution
```rust
fn solve<'a>(table: &'a [(String, String)], key: &str) -> Option<&'a str> {
    for (name, value) in table {
        if name == key {
            return Some(value.as_str());
        }
    }
    None
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(table, key):
    return next(([v] for k, v in table if k == key), [])


def cases():
    return [dict(zip(['table', 'key'], row)) for row in [([], "x"), ([("x","one"),("x","two")],"x"), ([("empty","")],"empty"),
        ([("x","one")],"y"), ([("","blank"),("a","B")],""), ([("a","A"),("β","two")],"β")]]


def build():
    return Problem(slug="lookup_borrow", title="Borrow a value from a table", difficulty="medium",
                   summary="lifetimes, slices, String, Option", params=['table', 'key'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let table: Vec<(String, String)> = gym_io::arg(args, 0);
        let key: String = gym_io::arg(args, 1);
        gym_io::timed(move || {
            let found = solve(&table, &key);
            drop(key);
            found.into_iter().map(str::to_owned).collect::<Vec<_>>()
        })
    }));
}
```

### Editorial
Only the table owns the matched value. The signature gives `key` an independent, shorter borrow. The grader drops the key before reading the result. Tying both parameters to `'a` would unnecessarily prevent that use. A successful search allocates no string in `solve`.

```rust
fn solve<'a>(table: &'a [(String, String)], key: &str) -> Option<&'a str> {
    for (name, value) in table {
        if name == key {
            return Some(value.as_str());
        }
    }
    None
}
```

## Implement Display for your own type
id: rust_traits
minutes: 10
summary: Define behavior with a trait, implement it for a type and choose how a caller selects the implementation.
concepts: traits, Display, Debug, fmt, impl, dyn

`println!("{}", 42)` works. The same line with a type of your own does not compile until you say what the type looks like as text. You say it by implementing a trait, the mechanism that also stands behind `==`, `+`, sorting and `for` loops.

```rust
use std::fmt::{self, Display, Formatter};

#[derive(Debug)]
struct HexByte(u8);

impl Display for HexByte {
    fn fmt(&self, f: &mut Formatter<'_>) -> fmt::Result {
        write!(f, "{:02X}", self.0)
    }
}

fn bracket<T: Display>(value: T) -> String {
    format!("[{value}]")
}

fn main() {
    let byte = HexByte(10);
    assert_eq!(format!("{byte:?}"), "HexByte(10)");
    assert_eq!(bracket(byte), "[0A]");
    assert_eq!(bracket(42), "[42]");
    let items: [&dyn Display; 2] = [&HexByte(15), &42];
    assert_eq!(items[0].to_string(), "0F");
}
```

A trait specifies methods a type must provide. For example, `trait Label { fn label(&self) -> String; }` declares a method without a body. `impl Label for HexByte` would supply it. Standard traits let your values work with existing Rust functions and operators.

`HexByte(u8)` is a tuple struct with one field, accessed as `self.0`. The lowercase `self` in the import brings the module name `fmt` into scope. `Formatter<'_>` uses an inferred lifetime. `write!` writes to the supplied formatter and returns a result that the method passes back. In `:02X`, the zero requests padding, 2 is the minimum width and X selects uppercase hexadecimal.

`Debug` supplies `{:?}` for inspecting values. `Display` supplies `{}` and gives the type a `to_string()` method. You can implement a standard trait here because the wrapper type belongs to your crate.

`bracket` is generic. The compiler knows the concrete type at each call. The array holds different types behind `&dyn Display`. A call through one of these references selects the implementation at runtime. Use `Box<dyn Display>` when the collection should own those values.

## Format a duration with Display
id: format_time
summary: Implement the Display trait to format a duration in hours, minutes and seconds.
difficulty: medium
minutes: 16
concepts: Display, Formatter, tuples, integers

Implement `Display` for `Duration(u32)`. The field counts whole seconds. Output `HH:MM:SS` with at least two digits in each field. Hours may exceed 23. Use the supplied formatter so both `format!` and `to_string` work. The grader checks both.

`Duration(65)` prints `00:01:05` and `Duration(360001)` prints `100:00:01`.

### Hints
- Access the inner seconds as self.0. This time hours accumulate across days.
- write!(f, ...) returns the fmt::Result required by the method.

### Starter
```rust
use std::fmt;

struct Duration(u32);

impl fmt::Display for Duration {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{}", self.0)
    }
}
```

### Solution
```rust
use std::fmt;

struct Duration(u32);

impl fmt::Display for Duration {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        let n = self.0;
        write!(f, "{:02}:{:02}:{:02}", n / 3600, n / 60 % 60, n % 60)
    }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(seconds):
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    return f'{h:02}:{m:02}:{s:02}'


def cases():
    return [{'seconds': x} for x in [0, 1, 59, 65, 3599, 3600, 86399, 86400, 360001, 4294967295]]


def build():
    return Problem(slug="format_time", title="Format a duration with Display", difficulty="medium",
                   summary="Display, Formatter, tuples, integers", params=['seconds'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let seconds: u32 = gym_io::arg(args, 0);
        gym_io::timed(move || {
            let d = Duration(seconds);
            let text = d.to_string();
            assert_eq!(format!("{d}"), text);
            text
        })
    }));
}
```

### Editorial
Reuse the integer decomposition from the clock exercise. A duration keeps all its hours. A field width is a minimum, so `100` prints in full. Writing to `f` sends the characters to the caller's chosen destination.

```rust
use std::fmt;

struct Duration(u32);

impl fmt::Display for Duration {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        let n = self.0;
        write!(f, "{:02}:{:02}:{:02}", n / 3600, n / 60 % 60, n % 60)
    }
}
```

## Define a trait and combine different implementations
id: rule_objects
minutes: 12
summary: Use a generic type for one concrete implementation and a trait object when a collection mixes implementations.
concepts: trait, default methods, dyn, Self, dispatch

A file name must be short enough and contain no path separators. These rules have different data. A length limit stores a number. A separator rule needs no fields. Give them one interface so the caller can apply a list of rules.

```rust
trait Rule {
    fn accepts(&self, name: &str) -> bool;

    fn rejects(&self, name: &str) -> bool {
        !self.accepts(name)
    }
}

struct Limit(usize);
struct NoSlash;

impl Rule for Limit {
    fn accepts(&self, name: &str) -> bool {
        name.len() <= self.0
    }
}

impl Rule for NoSlash {
    fn accepts(&self, name: &str) -> bool {
        !name.contains('/')
    }
}

fn first_failure(rules: &[&dyn Rule], name: &str) -> Option<usize> {
    rules.iter().position(|rule| rule.rejects(name))
}

fn main() {
    let short = Limit(4);
    let rules: [&dyn Rule; 2] = [&short, &NoSlash];
    assert_eq!(first_failure(&rules, "lib"), None);
    assert_eq!(first_failure(&rules, "a/b"), Some(1));
    assert_eq!(first_failure(&rules, "café"), Some(0));
    assert_eq!(first_failure(&rules, "src/a"), Some(0));
}
```

`accepts` ends with a semicolon in the trait. Each implementation must provide its body. `rejects` has a default body that calls the current type's `accepts`. Neither implementation needs to repeat the negation.

A parameter `rules: &[T]` with `T: Rule` would work for a slice of several `Limit` values. Every element would need the same type. Here each element is a reference containing a pointer to the value and information about which methods to call. This is dynamic dispatch. The references borrow their targets. A `Vec<Box<dyn Rule>>` could own the rules instead.

`position` tests rules in order and stops at the first rejection. The string `"café"` occupies five bytes. Replace `name.len()` with `name.chars().count()` and the third assertion changes to `None`. Specify the unit in the type name if callers could reasonably expect either.

**Why use `&self`?** Imagine adding `fn duplicate(&self) -> Self;`. A caller with only `&dyn Rule` cannot know the concrete size of the returned value. Restricting that method with `where Self: Sized` keeps it available to concrete types while excluding it from calls through `dyn Rule`.

## Check a password against configured rules
id: rule_check
summary: Implement one trait for three rule types, build boxed rules from configuration text and report every rule a password breaks.
difficulty: medium
minutes: 20
concepts: trait, dyn, Box, split_once, dynamic dispatch

A sign-up form checks each new password against rules listed in a configuration file. Implement `Rule` for the three rule types. Then write `parse_rule`, which turns one configuration entry into a boxed rule, and `failures`, which returns the names of the rules a text breaks, in list order.

- The entry `min:N` builds `MinLen(N)`. Its name is `min N`. It accepts a text with at least N characters, counted as `char` values.
- The entry `digit` builds `HasDigit`. Its name is `digit`. It accepts a text that contains an ASCII digit.
- The entry `forbid:WORD` builds `Forbid(WORD)`. Its name is `forbid WORD`. It accepts a text that does not contain WORD, ignoring ASCII case.

`parse_rule` returns `None` for any other entry, for an N that is not a `usize` and for an empty WORD. Everything after the first colon belongs to the value. The name keeps the spelling of WORD from the entry.

With the entries `min:8`, `digit` and `forbid:admin`, the text `Admin1` breaks `min 8` and `forbid admin`. The grader builds the rule list with your `parse_rule`, collects the entries you reject and then calls `failures`.

### Hints
- Handle the entry without a colon first. For the others, split_once(':') gives the kind and the value, and the question mark works on Option inside a function that returns Option.
- Box::new(MinLen(8)) has type Box<MinLen>. Rust converts it to Box<dyn Rule> where that type is expected, for example in a return position.
- to_ascii_lowercase on both the text and the word gives a comparison that ignores ASCII case and leaves other letters alone.

### Starter
```rust
trait Rule {
    fn name(&self) -> String;
    fn accepts(&self, text: &str) -> bool;
}

struct MinLen(usize);
struct HasDigit;
struct Forbid(String);

// Implement Rule for MinLen, HasDigit and Forbid.

fn parse_rule(entry: &str) -> Option<Box<dyn Rule>> {
    None
}

fn failures(rules: &[Box<dyn Rule>], text: &str) -> Vec<String> {
    Vec::new()
}
```

### Solution
```rust
trait Rule {
    fn name(&self) -> String;
    fn accepts(&self, text: &str) -> bool;
}

struct MinLen(usize);
struct HasDigit;
struct Forbid(String);

impl Rule for MinLen {
    fn name(&self) -> String {
        format!("min {}", self.0)
    }

    fn accepts(&self, text: &str) -> bool {
        text.chars().count() >= self.0
    }
}

impl Rule for HasDigit {
    fn name(&self) -> String {
        "digit".to_string()
    }

    fn accepts(&self, text: &str) -> bool {
        text.chars().any(|c| c.is_ascii_digit())
    }
}

impl Rule for Forbid {
    fn name(&self) -> String {
        format!("forbid {}", self.0)
    }

    fn accepts(&self, text: &str) -> bool {
        !text.to_ascii_lowercase().contains(&self.0.to_ascii_lowercase())
    }
}

fn parse_rule(entry: &str) -> Option<Box<dyn Rule>> {
    if entry == "digit" {
        return Some(Box::new(HasDigit));
    }
    let (kind, value) = entry.split_once(':')?;
    match kind {
        "min" => Some(Box::new(MinLen(value.parse().ok()?))),
        "forbid" if !value.is_empty() => Some(Box::new(Forbid(value.to_string()))),
        _ => None,
    }
}

fn failures(rules: &[Box<dyn Rule>], text: &str) -> Vec<String> {
    rules.iter().filter(|rule| !rule.accepts(text)).map(|rule| rule.name()).collect()
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

LOWER = str.maketrans("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz")


def parse(entry):
    if entry == "digit":
        return ("digit", None)
    kind, sep, value = entry.partition(":")
    if not sep:
        return None
    if kind == "min" and value and all(c in "0123456789" for c in value):
        return ("min", int(value))
    if kind == "forbid" and value:
        return ("forbid", value)
    return None


def reference(entries, text):
    bad, broken = [], []
    for entry in entries:
        rule = parse(entry)
        if rule is None:
            bad.append(entry)
            continue
        kind, value = rule
        if kind == "min":
            name, ok = "min %d" % value, len(text) >= value
        elif kind == "digit":
            name, ok = "digit", any(c in "0123456789" for c in text)
        else:
            name, ok = "forbid " + value, value.translate(LOWER) not in text.translate(LOWER)
        if not ok:
            broken.append(name)
    return [bad, broken]


def cases():
    rows = [
        (["min:8", "digit", "forbid:admin"], "Admin1"),
        (["min:8", "digit", "forbid:admin"], "correct horse 42"),
        ([], "anything"),
        (["digit"], ""),
        (["min:0"], ""),
        (["min:4"], "café"),
        (["min:5"], "café"),
        (["min:x", "max:3", "forbid:", "digits", "min", "DIGIT", "min:-1", "digit:1"], "abc"),
        (["forbid:a:b", "forbid:PASS"], "my password is A:B"),
        (["forbid:é"], "CAFÉ"),
        (["forbid:É", "forbid:Straße"], "caFÉ strasse"),
        (["digit", "digit", "min:007"], "٣ abc"),
        (["min:3", "nope", "forbid:Qwerty", "digit"], "QWERTY"),
        (["min:%d" % n for n in range(60)] + ["forbid:w%d" % n for n in range(60)], "w7 and W59 " + "x" * 30),
    ]
    return [{"entries": entries, "text": text} for entries, text in rows]


def build():
    return Problem(slug="rule_check", title="Check a password against configured rules", difficulty="medium",
                   summary="trait, dyn, Box, split_once, dynamic dispatch", params=["entries", "text"],
                   reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let entries: Vec<String> = gym_io::arg(args, 0);
        let text: String = gym_io::arg(args, 1);
        gym_io::timed(move || {
            let mut bad = Vec::new();
            let mut rules: Vec<Box<dyn Rule>> = Vec::new();
            for entry in &entries {
                match parse_rule(entry) {
                    Some(rule) => rules.push(rule),
                    None => bad.push(entry.clone()),
                }
            }
            (bad, failures(&rules, &text))
        })
    }));
}
```

### Editorial
The three rule types have different sizes: a number, nothing at all and a heap string. A `Vec` needs elements of one size, and `Box<dyn Rule>` provides it. Each box is two pointers wide, one to the value and one to the table of that type's methods. `failures` never learns which concrete types are in the list.

`parse_rule` returns `Option`, so `?` ends the function early when `split_once` finds no colon or when the number fails to parse. `.ok()` turns the parse `Result` into an `Option` first. The guard `if !value.is_empty()` keeps the empty word out without a nested `if`.

`chars().count()` matches the statement, which counts characters. `len()` would count bytes and accept `café` for `min:5`. `to_ascii_lowercase` changes only the letters A to Z. That is why `forbid:é` does not match `CAFÉ`. Full Unicode case folding is a larger problem and belongs in a library.

```rust
trait Rule {
    fn name(&self) -> String;
    fn accepts(&self, text: &str) -> bool;
}

struct MinLen(usize);
struct HasDigit;
struct Forbid(String);

impl Rule for MinLen {
    fn name(&self) -> String {
        format!("min {}", self.0)
    }

    fn accepts(&self, text: &str) -> bool {
        text.chars().count() >= self.0
    }
}

impl Rule for HasDigit {
    fn name(&self) -> String {
        "digit".to_string()
    }

    fn accepts(&self, text: &str) -> bool {
        text.chars().any(|c| c.is_ascii_digit())
    }
}

impl Rule for Forbid {
    fn name(&self) -> String {
        format!("forbid {}", self.0)
    }

    fn accepts(&self, text: &str) -> bool {
        !text.to_ascii_lowercase().contains(&self.0.to_ascii_lowercase())
    }
}

fn parse_rule(entry: &str) -> Option<Box<dyn Rule>> {
    if entry == "digit" {
        return Some(Box::new(HasDigit));
    }
    let (kind, value) = entry.split_once(':')?;
    match kind {
        "min" => Some(Box::new(MinLen(value.parse().ok()?))),
        "forbid" if !value.is_empty() => Some(Box::new(Forbid(value.to_string()))),
        _ => None,
    }
}

fn failures(rules: &[Box<dyn Rule>], text: &str) -> Vec<String> {
    rules.iter().filter(|rule| !rule.accepts(text)).map(|rule| rule.name()).collect()
}
```

## Trait bounds, where clauses and generic types
id: generic_bounds
minutes: 11
summary: A bound lists what a generic body may do with its type. Put bounds on functions, on whole impl blocks or on single methods.
concepts: generics, trait bounds, where, impl Trait, monomorphization, turbofish, Default

The largest of some integers, the largest of some floats and the largest of some characters are found by the same loop. Writing it three times invites three different bugs. A generic function is written once, and its bounds tell the compiler what the loop needs from the type.

```rust
use std::collections::HashMap;
use std::fmt::Display;
use std::hash::Hash;

fn largest<T: PartialOrd + Copy>(items: &[T]) -> Option<T> {
    let mut best = *items.first()?;
    for &item in items {
        if item > best {
            best = item;
        }
    }
    Some(best)
}

fn tally<T>(items: &[T]) -> HashMap<&T, usize>
where
    T: Eq + Hash,
{
    let mut counts = HashMap::new();
    for item in items {
        *counts.entry(item).or_insert(0) += 1;
    }
    counts
}

fn show_all(items: &[impl Display]) -> String {
    let parts: Vec<String> = items.iter().map(|item| item.to_string()).collect();
    parts.join(" ")
}

#[derive(Debug, Default, PartialEq)]
struct Pair<T> {
    left: T,
    right: T,
}

impl<T> Pair<T> {
    fn swap(self) -> Pair<T> {
        Pair { left: self.right, right: self.left }
    }
}

impl<T: PartialOrd> Pair<T> {
    fn is_sorted(&self) -> bool {
        self.left <= self.right
    }
}

fn main() {
    assert_eq!(largest(&[3, 9, 4]), Some(9));
    assert_eq!(largest(&[0.5, -1.0]), Some(0.5));
    assert_eq!(largest::<char>(&[]), None);

    let words = ["tea", "milk", "tea"];
    assert_eq!(tally(&words)[&"tea"], 2);
    assert_eq!(show_all(&[1.5, 2.0]), "1.5 2");

    let pair = Pair { left: "b", right: "a" };
    assert!(!pair.is_sorted());
    assert_eq!(pair.swap(), Pair { left: "a", right: "b" });
    assert_eq!(Pair::<u8>::default(), Pair { left: 0, right: 0 });
}
```

**A bound is a permission.** Inside `largest` the compiler knows nothing about `T` except its bounds. `PartialOrd` permits `>`. `Copy` permits `*items.first()?` and `for &item`, which copy elements out of the slice. Change the bounds to `T: Copy` and the comparison fails with E0369, even though every call in `main` passes a type that can be compared. A generic function is checked once, against its bounds, and not against its callers.

| Syntax | Where the bound applies |
|---|---|
| `fn largest<T: PartialOrd + Copy>` | The whole function. Join several traits with `+`. |
| `where T: Eq + Hash` | The same thing, written after the signature. Use it when the list gets long. |
| `items: &[impl Display]` | One anonymous type parameter for this argument. |
| `impl<T: PartialOrd> Pair<T>` | Every method in that block. `is_sorted` exists only for pairs of comparable values. |

The compiler builds a separate copy of `largest` for `i32`, for `f64` and for `char`. This is **monomorphization**. Each copy is as fast as a handwritten one, and a program that uses many types gets a larger binary. `largest::<char>(&[])` names the type explicitly, because an empty array gives the compiler nothing to infer it from. The `::<>` form is called the turbofish.

`largest` accepts floats because it asks for `PartialOrd`. With `Ord` the second call would not compile. A NaN among the items compares false with everything, so it would never replace `best`. Decide whether that is what you want before you choose the weaker bound.

`#[derive(Default)]` on `Pair<T>` writes `impl<T: Default> Default for Pair<T>`. The derive adds the bound for you, so `Pair::<u8>::default()` works and a pair of a type without a default value has no `default` function at all.

## Find the first smallest and first largest item by a key
id: key_extremes
summary: Write one generic function that works for any item type and any ordered key, and returns references into its input.
difficulty: medium
minutes: 18
concepts: generics, where, Fn, Ord, references, ties

Implement `extremes`. It receives a slice and a function that computes a key for an item. Return `None` for an empty slice. Otherwise return references to two items: the **first** item with the smallest key and the **first** item with the largest key.

For the numbers `[3, -7, 7, 1, -1]` with the absolute value as key, the smallest key 1 belongs to the item at index 3 and the largest key 7 first appears at index 1.

The grader calls your function with integers and with strings, using different key types. It locates the returned references inside the original slice, so return references to the items themselves.

### Hints
- Keep four variables: the best item and its key for each end. Start all of them from the first item.
- Replace the current minimum only when the new key is strictly smaller. An equal key belongs to a later item and must lose.
- A key that is neither smaller than the minimum nor larger than the maximum changes nothing. K needs only Ord. You never have to clone a key.

### Starter
```rust
fn extremes<T, K, F>(items: &[T], key: F) -> Option<(&T, &T)>
where
    K: Ord,
    F: Fn(&T) -> K,
{
    None
}
```

### Solution
```rust
fn extremes<T, K, F>(items: &[T], key: F) -> Option<(&T, &T)>
where
    K: Ord,
    F: Fn(&T) -> K,
{
    let first = items.first()?;
    let (mut min, mut min_key) = (first, key(first));
    let (mut max, mut max_key) = (first, key(first));
    for item in &items[1..] {
        let k = key(item);
        if k < min_key {
            min = item;
            min_key = k;
        } else if k > max_key {
            max = item;
            max_key = k;
        }
    }
    Some((min, max))
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def ends(keys):
    if not keys:
        return None
    return [keys.index(min(keys)), keys.index(max(keys))]


def reference(numbers, words):
    return [ends([abs(n) for n in numbers]), ends([len(w) for w in words])]


def cases():
    big = [((i * 7919) % 2001) - 1000 for i in range(60000)]
    rows = [
        ([3, -7, 7, 1, -1], ["pear", "fig", "plum", "kiwi", "banana", "cherry"]),
        ([], []),
        ([5], ["solo"]),
        ([2, 2, 2], ["aa", "bb", "cc"]),
        ([-9223372036854775807, 9223372036854775807, 0, 0], ["", "é", "日本", ""]),
        ([1, 2, 3, 4, 5], ["a", "bb", "ccc"]),
        ([5, 4, 3, 2, 1], ["ccc", "bb", "a"]),
        ([0, -1, 1, -1, 1, 0], ["x", "yy", "x", "yy"]),
        (big, ["w" * ((i * 37) % 23) for i in range(3000)]),
    ]
    return [{"numbers": n, "words": w} for n, w in rows]


def build():
    return Problem(slug="key_extremes", title="Find the first smallest and first largest item by a key", difficulty="medium",
                   summary="generics, where, Fn, Ord, references, ties", params=["numbers", "words"],
                   reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

mod support {
    pub fn places<T>(items: &[T], found: Option<(&T, &T)>) -> Option<(i64, i64)> {
        let place = |item: &T| {
            items.iter().position(|other| std::ptr::eq(other, item)).map_or(-1, |index| index as i64)
        };
        found.map(|(min, max)| (place(min), place(max)))
    }
}

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let numbers: Vec<i64> = gym_io::arg(args, 0);
        let words: Vec<String> = gym_io::arg(args, 1);
        gym_io::timed(move || {
            let by_size = support::places(&numbers, extremes(&numbers, |n| n.unsigned_abs()));
            let by_length = support::places(&words, extremes(&words, |w| w.chars().count()));
            (by_size, by_length)
        })
    }));
}
```

### Editorial
The signature has three type parameters and each has one job. `T` is the item type and needs no bound, because the function only passes items to `key` and hands references back. `K` is the key type and needs `Ord` for the two comparisons. `F` is the type of the closure. Every closure has its own unnamed type, so it must be a parameter too.

The returned references borrow from `items`. Lifetime elision ties them to the only reference among the inputs, so the signature needs no explicit lifetime. `key` is called once for each item after the first, and each key is either stored or dropped. A solution that keeps only the two items and calls `key` again for every comparison also passes, but it doubles the work when the key is expensive.

Both comparisons are strict, so an item with an equal key never replaces an earlier one. The library methods disagree with each other here. `Iterator::min_by_key` returns the first minimum and `max_by_key` returns the **last** maximum. With `max_by_key` this exercise fails on `[2, 2, 2]`. When ties matter, read the documentation of the method or write the loop.

```rust
fn extremes<T, K, F>(items: &[T], key: F) -> Option<(&T, &T)>
where
    K: Ord,
    F: Fn(&T) -> K,
{
    let first = items.first()?;
    let (mut min, mut min_key) = (first, key(first));
    let (mut max, mut max_key) = (first, key(first));
    for item in &items[1..] {
        let k = key(item);
        if k < min_key {
            min = item;
            min_key = k;
        } else if k > max_key {
            max = item;
            max_key = k;
        }
    }
    Some((min, max))
}
```

# 8 · Modules, tests and files
Organize a small crate, test its public functions and handle file paths without splitting strings by hand.

## Crates, modules and unit tests
id: rust_modules
minutes: 9
summary: Control visibility with pub and run unit tests beside the functions they exercise.
concepts: Cargo, crate, mod, use, pub, tests

As a program grows, some functions are for every caller and some are details you want to stay free to change. Modules draw that line and the compiler enforces it. A test module placed inside can still reach the private parts.

```rust
mod names {
    fn valid(s: &str) -> bool {
        !s.is_empty() && !s.contains('/')
    }

    pub fn cleaned(raw: &str) -> Option<&str> {
        let s = raw.trim();
        if valid(s) { Some(s) } else { None }
    }

    #[cfg(test)]
    mod tests {
        use super::*;

        #[test]
        fn rejects_empty_and_nested_names() {
            assert!(!valid(""));
            assert_eq!(cleaned("  "), None);
            assert_eq!(cleaned("a/b"), None);
        }
    }
}

use crate::names::cleaned;

fn main() {
    assert_eq!(cleaned(" lib.rs "), Some("lib.rs"));
}
```

A package has a `Cargo.toml` manifest. A crate is a unit the compiler builds. A package can contain a library crate rooted at `src/lib.rs` and a binary crate rooted at `src/main.rs`. Here the entire example is one binary crate.

`mod names { ... }` creates a module. Items are private by default. The parent can call `names::cleaned` because it is public. Calling `names::valid` from `main` produces E0603 because `valid` is private to the module and its descendants. The nested tests can use both functions.

`crate::` begins at the crate root. `super::` begins in the parent module and `self::` in the current module. `use super::*;` brings the accessible names in the parent into the test module.

**Run both paths.** Use `cargo run` to exercise `main` and `cargo test` for the function marked `#[test]`. The test module is compiled only for tests because of `#[cfg(test)]`. Change `!s.is_empty()` to `true` and run `cargo test` again. The assertion for the empty name now identifies the regression.

**Move the module to a file.** Copy everything inside the outer `mod names` braces to `src/names.rs`. Replace the original block in `src/main.rs` with `mod names;`. Keep the import and `main` unchanged. The module path stays the same.

## Move a function into a library and test its public API
id: cargo_library
minutes: 15
summary: An integration test is a separate crate. It reaches your library by package name and can use only its public API.
concepts: Cargo, library, integration tests, doctests, pub use

A label must be nonempty after trimming and must contain no slash. Start with a single file, then separate the library from its caller. The binary, the integration test and the documentation example will call the same implementation.

```rust
mod labels {
    /// Return a trimmed label with no slash.
    pub fn label(raw: &str) -> Option<&str> {
        let s = raw.trim();
        if s.is_empty() || s.contains('/') { None } else { Some(s) }
    }
}

pub use labels::label;

fn main() {
    assert_eq!(label("  notes  "), Some("notes"));
    println!("{}", label("  notes  ").unwrap());
}
```

Create a new package with `cargo new --lib --edition 2021 label_check`. Work inside `label_check`. The downloadable course also includes the finished package in `projects/label_check`.

1. Replace `src/lib.rs` with the code above through `pub use labels::label;`. The module remains private. The public re-export gives callers a short path to the function.
2. Create `src/main.rs` with `use label_check::label;` followed by the entire `fn main` above. Run `cargo run`. The binary prints `notes`. The binary and library are separate crates, so `crate::label` in the binary would refer to the binary's own root.
3. Create `tests/public.rs` with this integration test.

```text
use label_check::label;

#[test]
fn rejects_paths() {
    assert_eq!(label("a/b"), None);
    assert_eq!(label("  "), None);
    assert_eq!(label(" café "), Some("café"));
}
```

Run `cargo test --test public`. Remove `pub` from the re-export and run it again. The compiler reports E0603 because the test imports a private function. Restore `pub`. The implementation module can stay private even though the function is part of the library API.

**Test the documentation.** Add the following lines immediately below the `/// Return` line in `src/lib.rs`. Each `///` attaches documentation to the next item. The three backticks delimit a runnable example.

````text
    ///
    /// ```
    /// use label_check::label;
    /// assert_eq!(label("  title "), Some("title"));
    /// ```
````

Run `cargo test --doc`. Change the expected answer to `Some("  title ")` and watch the example fail. Restore it, then run `cargo test` to run both kinds of tests. A unit test in the module can exercise private helpers. The integration test checks the exported interface and the documentation test checks what you told users to expect.

## Path, PathBuf and std::fs
id: rust_paths
minutes: 8
summary: Use Path for borrowed paths, PathBuf for owned paths and std::fs for file operations that can fail.
concepts: Path, PathBuf, OsStr, fs, io::Result

A path looks like a string. Separators, extensions and names that are not valid UTF-8 make cutting it up by hand fragile. `Path` knows the rules of the platform the program is compiled for.

```rust
use std::fs;
use std::io;
use std::path::{Path, PathBuf};

fn output(input: &Path) -> PathBuf {
    input.with_extension("txt")
}

fn main() -> io::Result<()> {
    let path = Path::new("src").join("main.rs");
    assert_eq!(path.file_stem().unwrap(), "main");
    assert_eq!(path.extension().unwrap(), "rs");
    assert_eq!(output(&path), Path::new("src/main.txt"));

    let manifest = fs::read_to_string("Cargo.toml")?;
    assert!(manifest.contains("[package]"));
    println!("{} bytes", manifest.len());
    Ok(())
}
```

Run this example from the directory of the Cargo project you created. Relative paths start at the process's working directory. `Path::new` borrows a path. `join` builds an owned `PathBuf`. `with_extension` constructs a new path and leaves the original unchanged. Neither method opens a file.

The two `unwrap` calls are justified by the literal file name above. With arbitrary input, `file_stem` and `extension` return `Option<&OsStr>`. For `notes.old.txt` the stem is `notes.old`. The file `.gitignore` has no extension. OS paths may contain non-UTF-8 data. A borrowed `OsStr` has a `to_str()` method that returns `Option<&str>`.

`fs::read_to_string` opens a file, reads it into a `String` and checks for valid UTF-8. `fs::read` gives you a `Vec<u8>` for binary files. `fs::write` creates a file or replaces its existing contents. For large text files, use a buffered reader instead of loading the whole file.

`io::Result<()>` abbreviates `Result<(), std::io::Error>`. Returning it from `main` lets `?` propagate an I/O error to the runtime, which reports it and exits unsuccessfully. `Ok(())` means success with no extra value.

## Extract Rust source names
id: rust_filenames
summary: Use the standard library’s path methods to collect file stems from Rust source paths.
difficulty: medium
minutes: 15
concepts: Path, file_stem, extension, Option

Given UTF-8 file paths, return the base names of those whose final extension is exactly `rs`, without that extension. Ignore directories in the result. Keep the input order and duplicates. Compare case sensitively. Treat the paths as names only, with no filesystem access.

`["src/main.rs", "data.csv", "a/test.unit.rs", ".rs", "LIB.RS"]` gives `["main", "test.unit"]`. Use `std::path::Path`.

### Hints
- `Path::new` borrows each string. Compare `path.extension().and_then(|s| s.to_str())` with `Some("rs")`.
- A stem excludes only the last extension. Convert accepted stems to owned strings before returning.

### Starter
```rust
use std::path::Path;

fn solve(files: &[String]) -> Vec<String> {
    Vec::new()
}
```

### Solution
```rust
use std::path::Path;

fn solve(files: &[String]) -> Vec<String> {
    let mut names = Vec::new();
    for file in files {
        let path = Path::new(file);
        if path.extension().and_then(|s| s.to_str()) == Some("rs") {
            if let Some(stem) = path.file_stem().and_then(|s| s.to_str()) {
                names.push(stem.to_owned());
            }
        }
    }
    names
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(files):
    from pathlib import PurePosixPath
    return [PurePosixPath(f).stem for f in files if PurePosixPath(f).suffix == '.rs']


def cases():
    return [{'files': x} for x in [[], ["src/main.rs", "data.csv", "a/test.unit.rs", ".rs", "LIB.RS"],
        ["a.rs", "b/a.rs", "test.c", "a.rs.txt"], ["src.rs/lib", "", "lib.rs", "π.rs", "a."],
        ["lib.rs.rs", ".hidden.rs", "dir.with.dots/a.rs"]]]


def build():
    return Problem(slug="rust_filenames", title="Extract Rust source names", difficulty="medium",
                   summary="Path, file_stem, extension, Option", params=['files'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let files: Vec<String> = gym_io::arg(args, 0);
        gym_io::timed(move || solve(&files))
    }));
}
```

### Editorial
`Option::and_then` only runs the conversion on a present path component. If either step fails, the result is `None`. A plain suffix check would incorrectly accept the name `.rs`. Only the output stems are copied.

```rust
use std::path::Path;

fn solve(files: &[String]) -> Vec<String> {
    let mut names = Vec::new();
    for file in files {
        let path = Path::new(file);
        if path.extension().and_then(|s| s.to_str()) == Some("rs") {
            if let Some(stem) = path.file_stem().and_then(|s| s.to_str()) {
                names.push(stem.to_owned());
            }
        }
    }
    names
}
```

# 9 · Smart pointers and threads
Compare shared ownership with borrowing. Use scoped workers to read slices and channels to transfer owned values.

## Box, Rc and RefCell
id: rust_pointers
minutes: 10
summary: Decide who owns a value, then decide how access to that value is checked.
concepts: Box, Rc, RefCell, ownership, interior mutability

Until now every value had one owner and a size known at compile time. Three library types relax that, each in a different way. `Box` moves a value to the heap, `Rc` lets several owners share it and `RefCell` moves the borrow check to run time.

```rust
use std::cell::RefCell;
use std::rc::Rc;

fn main() {
    let boxed = Box::new(42);
    assert_eq!(*boxed, 42);

    let a = Rc::new(RefCell::new(vec![1, 2]));
    let b = Rc::clone(&a);
    assert_eq!(Rc::strong_count(&a), 2);

    {
        let mut values = b.borrow_mut();
        values.push(3);
        assert!(a.try_borrow().is_err());
    }

    assert_eq!(a.borrow().len(), 3);
    drop(b);
    assert_eq!(Rc::strong_count(&a), 1);
}
```

A `Box<T>` owns a heap allocation. Moving the box transfers ownership. The pointer has a known size even when the structure it points to is recursive. For instance, `enum List { End, Node(i32, Box<List>) }` can have a finite size because the next node lives behind a pointer.

`Rc<T>` provides shared ownership on one thread. `Rc::clone(&a)` creates another handle to the same allocation. The two handles see the same vector. The value is dropped when the last strong handle goes away. For links that should allow the target to be dropped, use `Rc::downgrade` to make a `Weak` handle.

`RefCell<T>` checks the usual many-readers-or-one-writer rule at runtime. `borrow_mut()` returns a guard. The write borrow lasts until that guard is dropped at the inner closing brace. A call to `borrow()` inside the block would panic. `try_borrow()` reports a conflict through a `Result` instead. After the block, the reader sees the new length.

If one owner can pass `&mut T` directly, the compiler can check the borrow without those runtime guards.

## Share one log between several meters
id: shared_log
summary: Give several values a handle to one mutable log with Rc<RefCell<...>> and release every handle when the values are dropped.
difficulty: medium
minutes: 18
concepts: Rc, RefCell, borrow_mut, shared ownership, strong_count

Several meters record readings into one log. No meter owns the log alone, and each one must be able to append to it. Implement three methods.

- `Meter::new(name, log)` creates a meter with a total of 0 that shares the caller's log.
- `add(amount)` adds to the meter's total and appends the line `NAME TOTAL` to the shared log, for example `water 12`.
- `latest()` returns a copy of the last line in the shared log, or `None` when the log is empty. The line may come from another meter.

The grader creates one log and a meter for each name. It checks the number of owners of the log and calls `add` and `latest` on different meters. Then it drops the meters and takes the lines out of the log, which works only if no other handle is left.

### Hints
- Rc::clone(log) makes a new handle to the same allocation and increases the strong count by one.
- borrow_mut() returns a guard that gives mutable access to the vector. Let it go out of scope at the end of the statement.
- last() returns Option<&String>. cloned() turns that into Option<String>.

### Starter
```rust
use std::cell::RefCell;
use std::rc::Rc;

type Log = Rc<RefCell<Vec<String>>>;

struct Meter {
    name: String,
    total: i64,
    log: Log,
}

impl Meter {
    fn new(name: &str, log: &Log) -> Self {
        Meter { name: name.to_string(), total: 0, log: Rc::new(RefCell::new(Vec::new())) }
    }

    fn add(&mut self, amount: i64) {
        self.total += amount;
    }

    fn latest(&self) -> Option<String> {
        None
    }
}
```

### Solution
```rust
use std::cell::RefCell;
use std::rc::Rc;

type Log = Rc<RefCell<Vec<String>>>;

struct Meter {
    name: String,
    total: i64,
    log: Log,
}

impl Meter {
    fn new(name: &str, log: &Log) -> Self {
        Meter { name: name.to_string(), total: 0, log: Rc::clone(log) }
    }

    fn add(&mut self, amount: i64) {
        self.total += amount;
        self.log.borrow_mut().push(format!("{} {}", self.name, self.total));
    }

    fn latest(&self) -> Option<String> {
        self.log.borrow().last().cloned()
    }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(names, ops):
    totals = [0] * len(names)
    lines, seen = [], []
    for index, amount in ops:
        totals[index] += amount
        lines.append("%s %d" % (names[index], totals[index]))
        seen.append(lines[-1])
    return [len(names) + 1, totals, seen, lines]


def cases():
    many = ["m%d" % i for i in range(40)]
    rows = [
        (["water", "gas"], [(0, 5), (1, 2), (0, 7)]),
        (["only"], []),
        (["only"], [(0, 1), (0, -1), (0, 0)]),
        (["a", "b", "c"], [(2, 10), (2, -30), (0, 4), (1, 1), (0, -4)]),
        (["é", "日本", "a b"], [(1, 3), (0, 3), (2, 3)]),
        (many, [((i * 7) % 40, (i * 13) % 17 - 8) for i in range(3000)]),
    ]
    return [{"names": names, "ops": ops} for names, ops in rows]


def build():
    return Problem(slug="shared_log", title="Share one log between several meters", difficulty="medium",
                   summary="Rc, RefCell, borrow_mut, shared ownership, strong_count", params=["names", "ops"],
                   reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let names: Vec<String> = gym_io::arg(args, 0);
        let ops: Vec<(usize, i64)> = gym_io::arg(args, 1);
        gym_io::timed(move || {
            let log: Log = std::rc::Rc::new(std::cell::RefCell::new(Vec::new()));
            let mut meters: Vec<Meter> = names.iter().map(|name| Meter::new(name, &log)).collect();
            let owners = std::rc::Rc::strong_count(&log);
            let mut seen = Vec::new();
            for (index, amount) in ops {
                meters[index].add(amount);
                let other = (index + 1) % meters.len();
                seen.push(meters[other].latest().unwrap_or_default());
            }
            let totals: Vec<i64> = meters.iter().map(|meter| meter.total).collect();
            drop(meters);
            let lines = match std::rc::Rc::try_unwrap(log) {
                Ok(cell) => cell.into_inner(),
                Err(_) => vec!["the log still has another owner".to_string()],
            };
            (owners, totals, seen, lines)
        })
    }));
}
```

### Editorial
`Rc::clone(log)` copies a pointer and adds one to the strong count. All meters and the caller then own the same `RefCell`. With two names the count is 3: the caller's handle and one per meter. The starter built a new log for every meter, so each one wrote into a vector nobody else could see.

`add` takes `&mut self` because it changes `total`, a plain field. The log is different. The meter holds only a shared handle to it, and `Rc` hands out shared references. `RefCell` is what allows the push: `borrow_mut()` checks at run time that no other borrow is active and returns a guard. The guard is a temporary here and is released at the semicolon.

Keep such guards short. A guard stored in a variable stays active until the end of its scope, and a call to `latest` on any meter in that scope would panic with `already mutably borrowed`.

When the meters are dropped, each releases its handle. The grader's `Rc::try_unwrap` succeeds only when its handle is the last one. If you need the same structure across threads, the pair becomes `Arc<Mutex<...>>`.

```rust
use std::cell::RefCell;
use std::rc::Rc;

type Log = Rc<RefCell<Vec<String>>>;

struct Meter {
    name: String,
    total: i64,
    log: Log,
}

impl Meter {
    fn new(name: &str, log: &Log) -> Self {
        Meter { name: name.to_string(), total: 0, log: Rc::clone(log) }
    }

    fn add(&mut self, amount: i64) {
        self.total += amount;
        self.log.borrow_mut().push(format!("{} {}", self.name, self.total));
    }

    fn latest(&self) -> Option<String> {
        self.log.borrow().last().cloned()
    }
}
```

## Let a child refer back to its parent
id: weak_links
minutes: 11
summary: Use a weak link for a relationship that should stop working when the last owner disappears.
concepts: Rc, Weak, RefCell, downgrade, upgrade

A folder owns the entries inside it. The editor can also keep an entry open after the folder closes. Following an entry back to its folder must then handle a missing parent.

```rust
use std::cell::RefCell;
use std::rc::{Rc, Weak};

struct Folder {
    name: String,
    entries: RefCell<Vec<Rc<Entry>>>,
}

struct Entry {
    parent: Weak<Folder>,
}

fn main() {
    let folder = Rc::new(Folder {
        name: "notes".into(),
        entries: RefCell::new(Vec::new()),
    });
    let entry = Rc::new(Entry { parent: Rc::downgrade(&folder) });
    folder.entries.borrow_mut().push(Rc::clone(&entry));
    assert_eq!(Rc::strong_count(&entry), 2);
    assert_eq!(Rc::strong_count(&folder), 1);

    let held = entry.parent.upgrade().unwrap();
    assert_eq!(held.name, "notes");
    drop(folder);
    assert!(entry.parent.upgrade().is_some());
    drop(held);
    assert!(entry.parent.upgrade().is_none());
    assert_eq!(Rc::strong_count(&entry), 1);
}
```

`Rc::clone` creates a second owner of the entry. `Rc::downgrade` creates a link to the folder without adding an owner. Those two operations determine whether the structure can be freed.

| After this statement | Strong folder handles | Strong entry handles |
|---|---|---|
| Push the entry | 1 | 2 |
| Bind `held` | 2 | 2 |
| Drop `folder` | 1 | 2 |
| Drop `held` | 0 | 1 |

`upgrade` returns `Option<Rc<Folder>>`. On success the new handle keeps the folder alive until that handle is dropped. The temporary handle inside `is_some` lasts through that assertion. After `drop(held)` the folder value and its vector are destroyed, releasing the vector's handle to the entry.

A strong link in each direction would leave both counts above zero even after the editor dropped its handles. `RefCell` controls access to the vector. It cannot break an ownership cycle.

## Build a tree whose nodes know their parent
id: tree_path
summary: Link children to parents with Weak and parents to children with Rc, then walk upward to print a node's path.
difficulty: medium
minutes: 22
concepts: Rc, Weak, RefCell, downgrade, upgrade, ownership cycles

A file tree needs links in both directions. A parent owns its children, and a child must find its parent to print a full path. Implement two functions for the given `Node` type.

- `adopt(parent, child)` stores the child in the parent's list and makes the child point back to the parent.
- `path(node)` returns the names from the topmost reachable ancestor down to the node, joined with `/`. A node without a living parent returns its own name.

For a tree `usr` → `lib` → `rust`, the path of the last node is `usr/lib/rust`.

The grader builds a forest, asks for every path and reads the strong count of every node. Then it drops all of its handles except one and checks which nodes are still alive: only the kept node and everything below it. The kept node's parent is gone at that point, so its path now starts at the kept node.

### Hints
- Rc::downgrade(parent) creates the Weak link. Assign it through the RefCell with *child.parent.borrow_mut() = ...
- Move the child handle into the parent's vector. The parent then owns the child.
- For path, keep an Option<Rc<Node>> for the current ancestor. upgrade() returns None when the parent no longer exists, which ends the walk.

### Starter
```rust
use std::cell::RefCell;
use std::rc::{Rc, Weak};

struct Node {
    name: String,
    parent: RefCell<Weak<Node>>,
    children: RefCell<Vec<Rc<Node>>>,
}

fn leaf(name: &str) -> Rc<Node> {
    Rc::new(Node {
        name: name.to_string(),
        parent: RefCell::new(Weak::new()),
        children: RefCell::new(Vec::new()),
    })
}

fn adopt(parent: &Rc<Node>, child: Rc<Node>) {
}

fn path(node: &Node) -> String {
    node.name.clone()
}
```

### Solution
```rust
use std::cell::RefCell;
use std::rc::{Rc, Weak};

struct Node {
    name: String,
    parent: RefCell<Weak<Node>>,
    children: RefCell<Vec<Rc<Node>>>,
}

fn leaf(name: &str) -> Rc<Node> {
    Rc::new(Node {
        name: name.to_string(),
        parent: RefCell::new(Weak::new()),
        children: RefCell::new(Vec::new()),
    })
}

fn adopt(parent: &Rc<Node>, child: Rc<Node>) {
    *child.parent.borrow_mut() = Rc::downgrade(parent);
    parent.children.borrow_mut().push(child);
}

fn path(node: &Node) -> String {
    let mut names = vec![node.name.clone()];
    let mut next = node.parent.borrow().upgrade();
    while let Some(ancestor) = next {
        names.push(ancestor.name.clone());
        next = ancestor.parent.borrow().upgrade();
    }
    names.reverse();
    names.join("/")
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(names, parents, keep):
    paths = []
    for index in range(len(names)):
        parts, at = [], index
        while at >= 0:
            parts.append(names[at])
            at = parents[at]
        paths.append("/".join(reversed(parts)))
    counts = [1 + (p >= 0) for p in parents]
    alive = []
    for index in range(len(names)):
        at = index
        while at >= 0 and at != keep:
            at = parents[at]
        alive.append(at == keep)
    return [paths, counts, alive, names[keep]]


def cases():
    chain = (["n%d" % i for i in range(150)], [i - 1 for i in range(150)], 75)
    wide = (["root"] + ["c%d" % i for i in range(300)], [-1] + [0] * 300, 0)
    mixed = (["t%d" % i for i in range(400)], [-1 if i % 50 == 0 else (i * 7) % i for i in range(400)], 21)
    rows = [
        (["usr", "lib", "rust"], [-1, 0, 1], 1),
        (["solo"], [-1], 0),
        (["a", "b", "c", "d"], [-1, -1, 0, 0], 0),
        (["a", "b", "c", "d"], [-1, -1, 0, 0], 3),
        (["top", "mid", "leaf", "leaf", "other"], [-1, 0, 1, 1, -1], 2),
        (["é", "日本", "x y"], [-1, 0, 1], 0),
        chain, wide, mixed,
    ]
    return [{"names": n, "parents": p, "keep": k} for n, p, k in rows]


def build():
    return Problem(slug="tree_path", title="Build a tree whose nodes know their parent", difficulty="medium",
                   summary="Rc, Weak, RefCell, downgrade, upgrade, ownership cycles", params=["names", "parents", "keep"],
                   reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let names: Vec<String> = gym_io::arg(args, 0);
        let parents: Vec<i64> = gym_io::arg(args, 1);
        let keep: usize = gym_io::arg(args, 2);
        gym_io::timed(move || {
            let nodes: Vec<std::rc::Rc<Node>> = names.iter().map(|name| leaf(name)).collect();
            for (index, &parent) in parents.iter().enumerate() {
                if parent >= 0 {
                    adopt(&nodes[parent as usize], std::rc::Rc::clone(&nodes[index]));
                }
            }
            let paths: Vec<String> = nodes.iter().map(|node| path(node)).collect();
            let counts: Vec<usize> = nodes.iter().map(|node| std::rc::Rc::strong_count(node)).collect();
            let watchers: Vec<std::rc::Weak<Node>> = nodes.iter().map(|node| std::rc::Rc::downgrade(node)).collect();
            let kept = std::rc::Rc::clone(&nodes[keep]);
            drop(nodes);
            let alive: Vec<bool> = watchers.iter().map(|weak| weak.upgrade().is_some()).collect();
            let after = path(&kept);
            (paths, counts, alive, after)
        })
    }));
}
```

### Editorial
Ownership points downward and only downward. `adopt` moves the child's handle into the parent's vector, so the parent keeps the child alive. The link upward is a `Weak`, which lets the child find the parent without owning it. A node's strong count is 1 for the grader's handle plus 1 if it has a parent.

When the grader drops its handles, a root with no other owner is freed. Freeing it drops its vector, which releases its children, and so on down the tree. The one node the grader kept survives together with its subtree, because the kept handle still owns it. Had `parent` been an `Rc`, every parent and child would own each other and nothing would ever be freed.

`path` walks upward with `upgrade`. Each step either yields a temporary strong handle or `None`. The handle in `next` moves into `ancestor` at the top of the loop, so assigning a new value to `next` inside the loop is allowed. After the grader's drop, the kept node's `upgrade` returns `None` and the path is one name long. Code that follows a `Weak` link must always handle that case.

```rust
use std::cell::RefCell;
use std::rc::{Rc, Weak};

struct Node {
    name: String,
    parent: RefCell<Weak<Node>>,
    children: RefCell<Vec<Rc<Node>>>,
}

fn leaf(name: &str) -> Rc<Node> {
    Rc::new(Node {
        name: name.to_string(),
        parent: RefCell::new(Weak::new()),
        children: RefCell::new(Vec::new()),
    })
}

fn adopt(parent: &Rc<Node>, child: Rc<Node>) {
    *child.parent.borrow_mut() = Rc::downgrade(parent);
    parent.children.borrow_mut().push(child);
}

fn path(node: &Node) -> String {
    let mut names = vec![node.name.clone()];
    let mut next = node.parent.borrow().upgrade();
    while let Some(ancestor) = next {
        names.push(ancestor.name.clone());
        next = ancestor.parent.borrow().upgrade();
    }
    names.reverse();
    names.join("/")
}
```

## Scoped threads, locks and channels
id: scoped_workers
minutes: 12
summary: Borrow local data within a thread scope or move an owned value to a worker and receive a result.
concepts: threads, Send, Sync, Arc, Mutex, channels

Two threads may write to the same array if they write to different halves. They may hand each other values. They may share a counter if a lock protects it. This program does all three, and the compiler checks each one.

```rust
use std::sync::{mpsc, Arc, Mutex};
use std::thread;

fn main() {
    let mut xs = [1, 2, 3, 4];
    thread::scope(|scope| {
        let (left, right) = xs.split_at_mut(2);
        scope.spawn(move || {
            for x in left { *x *= 2; }
        });
        for x in right { *x += 1; }
    });
    assert_eq!(xs, [2, 4, 4, 5]);

    let (tx, rx) = mpsc::channel();
    let worker = thread::spawn(move || {
        tx.send(String::from("done")).unwrap();
    });
    assert_eq!(rx.recv().unwrap(), "done");
    worker.join().unwrap();

    let shared = Arc::new(Mutex::new(0));
    let other = Arc::clone(&shared);
    thread::spawn(move || {
        let mut guard = other.lock().unwrap();
        *guard += 1;
    }).join().unwrap();
    assert_eq!(*shared.lock().unwrap(), 1);
}
```

**Borrow the data.** `split_at_mut` gives two disjoint mutable slices. The closure `move ||` takes no arguments and captures the left reference by value. The array stays with the caller. The scope waits for outstanding workers. Both halves are available after it returns.

**Transfer a value.** An ordinary `thread::spawn` can outlive its caller. Its closure must satisfy `'static`, so moving a short-lived reference into the closure is insufficient. Here the closure owns the sender. Sending a `String` transfers ownership through the channel. `recv` blocks until a message arrives or every sender is dropped. `join` waits for the worker and reports a panic as an error.

**Share one value.** `Arc` counts owners atomically. `Mutex::lock` grants one holder access to the protected integer. Dropping the guard releases the lock. Keep that scope short, particularly before waiting for another thread. The example uses `unwrap` to surface unexpected thread, channel or lock failures.

`Send` means ownership can move between threads. `Sync` means a shared reference can cross threads. `Rc` has neither property. `RefCell<i32>` is `Send` but lacks `Sync`. `Arc<RefCell<i32>>` still cannot be shared safely. `Arc<Mutex<i32>>` can.

## Sum two borrowed halves
id: parallel_totals
summary: Split a borrowed slice between two scoped threads and compute both sums without copying the input.
difficulty: hard
minutes: 22
concepts: thread::scope, split_at, i64, join

Split the input at `xs.len() / 2`. Sum the left half in a scoped worker and the right half on the calling thread. Return `(left_sum, right_sum)` as `i64` values. Borrow the input without copying its elements into new vectors. The grader checks the two sums. Inspect your implementation separately for the use of a worker.

`[1, 2, 3, 4, 5]` gives `(3, 12)`. Both halves of an empty slice sum to 0. Include odd lengths and values near the limits of `i32`. For small inputs a serial sum is usually faster.

### Hints
- split_at returns two shared slices. Convert each integer to i64 before adding.
- Inside thread::scope, save the handle returned by scope.spawn. Compute the other sum before joining.

### Starter
```rust
fn solve(xs: &[i32]) -> (i64, i64) {
    (0, 0)
}
```

### Solution
```rust
fn solve(xs: &[i32]) -> (i64, i64) {
    fn total(part: &[i32]) -> i64 {
        part.iter().map(|&x| i64::from(x)).sum()
    }
    let (left, right) = xs.split_at(xs.len() / 2);
    std::thread::scope(|s| {
        let task = s.spawn(move || total(left));
        let b = total(right);
        (task.join().unwrap(), b)
    })
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(xs):
    mid = len(xs)//2
    return [sum(xs[:mid]), sum(xs[mid:])]


def cases():
    return [{'xs': x} for x in [[], [7], [-1,2], [1,2,3,4,5], [-2**31,-2**31,2**31-1,2**31-1], list(range(-23, 100)), [1]*2001]]


def build():
    return Problem(slug="parallel_totals", title="Sum two borrowed halves", difficulty="hard",
                   summary="thread::scope, split_at, i64, join", params=['xs'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let xs: Vec<i32> = gym_io::arg(args, 0);
        gym_io::timed(move || solve(&xs))
    }));
}
```

### Editorial
Both slices are read-only. The two sums can run independently, and joining returns the worker's value. The order of the pair depends on the slice boundaries, regardless of which computation finishes first. Each element is widened before addition.

```rust
fn solve(xs: &[i32]) -> (i64, i64) {
    fn total(part: &[i32]) -> i64 {
        part.iter().map(|&x| i64::from(x)).sum()
    }
    let (left, right) = xs.split_at(xs.len() / 2);
    std::thread::scope(|s| {
        let task = s.spawn(move || total(left));
        let b = total(right);
        (task.join().unwrap(), b)
    })
}
```

# 10 · Buffered I/O and a command-line program
Write a reusable text counter, test it with in-memory input and connect it to a file or standard input.

## Read a line without losing its terminator
id: rust_reader
minutes: 9
summary: Reuse a String with read_line and distinguish an empty line from the end of input.
concepts: std::io, BufRead, Read, Write, EOF, String

A new `String` for every line of a large file means one allocation per line. One reused buffer avoids that. The price is that you must tell an empty line from the end of the input yourself, and the byte count is how you do it.

```rust
use std::io::{self, BufRead, Write};

fn copy_numbered<R: BufRead, W: Write>(mut input: R, mut output: W) -> io::Result<()> {
    let mut line = String::new();
    let mut n = 0;
    loop {
        line.clear();
        let bytes = input.read_line(&mut line)?;
        if bytes == 0 { break; }
        n += 1;
        write!(output, "{n} {line}")?;
    }
    Ok(())
}

fn main() -> io::Result<()> {
    let mut output = Vec::new();
    copy_numbered(&b"a\n\nb"[..], &mut output)?;
    assert_eq!(output, b"1 a\n2 \n3 b");
    Ok(())
}
```

`Read` supplies bytes. `BufRead` adds operations such as `read_line` for buffered input. `Write` accepts bytes. Each is a trait, so the same function works with files, the terminal or an in-memory buffer.

The program passes a borrowed byte slice as input. The expression `b"a\n\nb"` is a byte string literal, and `[..]` selects its full range. `Vec<u8>` implements `Write`. Passing `&mut output` lets the caller inspect the bytes after the function returns.

| Call | Contents after `read_line` | Bytes returned |
|---|---|---|
| 1 | `"a\n"` | 2 |
| 2 | `"\n"` | 1 |
| 3 | `"b"` | 1 |
| 4 | `""` | 0 |

`read_line` appends to its string and preserves the newline. `clear` resets the length while retaining the allocated storage. Without it the third line would contain all the earlier text too. We use `write!` because `writeln!` would add another newline. The last read returns zero at end of input.

## Count lines, words and UTF-8 bytes
id: text_stats
summary: Count lines, words and UTF-8 bytes from a buffered reader, including a final line without a newline.
difficulty: hard
minutes: 25
concepts: BufRead, io::Result, UTF-8, split_whitespace

Implement `count` for any buffered reader containing valid UTF-8. Return the number of logical lines, whitespace-separated words and bytes, in that order. Count a final unterminated line. Include line endings in the byte count. A trailing newline contributes no extra empty line. Propagate I/O failures with `?`. Read one line at a time.

| Input | Result |
|---|---|
| `""` | `(0, 0, 0)` |
| `"\n"` | `(1, 0, 1)` |
| `"a\r\nb"` | `(2, 2, 4)` |
| `"café au\nlait"` | `(2, 3, 13)` |

The grader supplies the reader and checks the tuple. The next lesson puts this function in a command-line program.

### Hints
- read_line returns bytes including the terminator. Stop when it returns zero.
- Reuse one string. split_whitespace().count() counts words without copying them.

### Starter
```rust
use std::io::{self, BufRead};

fn count<R: BufRead>(mut input: R) -> io::Result<(usize, usize, usize)> {
    Ok((0, 0, 0))
}
```

### Solution
```rust
use std::io::{self, BufRead};

fn count<R: BufRead>(mut input: R) -> io::Result<(usize, usize, usize)> {
    let mut line = String::new();
    let (mut lines, mut words, mut bytes) = (0, 0, 0);
    loop {
        line.clear();
        let n = input.read_line(&mut line)?;
        if n == 0 { break; }
        lines += 1;
        words += line.split_whitespace().count();
        bytes += n;
    }
    Ok((lines, words, bytes))
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(text):
    lines = text.count('\n') + int(bool(text) and not text.endswith('\n'))
    return [lines, len(text.split()), len(text.encode('utf-8'))]


def cases():
    return [{'text': x} for x in ["", "\n", "a\r\nb", "café au\nlait", "東京\t京都\n", "  x   y \n\n", "a\nb\n", "a\u2003b", "one\rword", "x "*10000 + "\nend"]]


def build():
    return Problem(slug="text_stats", title="Count lines, words and UTF-8 bytes", difficulty="hard",
                   summary="BufRead, io::Result, UTF-8, split_whitespace", params=['text'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let text: String = gym_io::arg(args, 0);
        gym_io::timed(move || count(std::io::BufReader::with_capacity(3, text.as_bytes())).unwrap())
    }));
}
```

### Editorial
Count each successful nonzero read once, even when it lacks a trailing LF. A CRLF adds two bytes. The word count uses Unicode whitespace, and the byte count uses the reader's return value. The running time is linear in the input bytes and the reusable buffer grows only to accommodate the longest line.

```rust
use std::io::{self, BufRead};

fn count<R: BufRead>(mut input: R) -> io::Result<(usize, usize, usize)> {
    let mut line = String::new();
    let (mut lines, mut words, mut bytes) = (0, 0, 0);
    loop {
        line.clear();
        let n = input.read_line(&mut line)?;
        if n == 0 { break; }
        lines += 1;
        words += line.split_whitespace().count();
        bytes += n;
    }
    Ok((lines, words, bytes))
}
```

## Run the counter on stdin or a file
id: rust_cli
minutes: 12
summary: Separate command-line arguments from the counting function so files and standard input use the same code.
concepts: Cargo, args_os, stdin, File, BufReader, tests

A function that counts is a library. A program also has to find its input: a file named on the command line, or whatever another program pipes in. This lesson adds that last layer, and the counting code does not change.

Put this program in `src/main.rs`. The `count` function is the solution from the previous exercise. Keep your own implementation if you already wrote it.

```rust
use std::env;
use std::fs::File;
use std::io::{self, BufRead, BufReader};

fn count<R: BufRead>(mut input: R) -> io::Result<(usize, usize, usize)> {
    let mut line = String::new();
    let (mut lines, mut words, mut bytes) = (0, 0, 0);
    loop {
        line.clear();
        let n = input.read_line(&mut line)?;
        if n == 0 { break; }
        lines += 1;
        words += line.split_whitespace().count();
        bytes += n;
    }
    Ok((lines, words, bytes))
}

fn main() -> io::Result<()> {
    let totals = match env::args_os().nth(1) {
        Some(path) => count(BufReader::new(File::open(path)?))?,
        None => count(io::stdin().lock())?,
    };
    let (lines, words, bytes) = totals;
    println!("{lines} {words} {bytes}");
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn final_line_without_newline() {
        let input = "café au\nlait".as_bytes();
        assert_eq!(count(input).unwrap(), (2, 3, 13));
    }

    #[test]
    fn invalid_utf8_is_an_error() {
        assert!(count(&[0xffu8][..]).is_err());
    }
}
```

`args_os` yields operating-system strings, which lets the program accept file names that aren't UTF-8. Argument zero normally identifies the executable. `nth(1)` gets the first user argument, if any. `File::open` returns a file handle or an I/O error. `BufReader` buffers reads from that handle. With no argument, `stdin().lock()` provides a buffered reader for standard input.

Run these commands in a POSIX shell from the package directory. Both invocations of the counter print `2 3 13`.

```sh
cargo test
printf 'café au\nlait' | cargo run --quiet
printf 'café au\nlait' > sample.txt
cargo run --quiet -- sample.txt
```

The `--` separates Cargo's arguments from your program's arguments. With no pipe and no file, the program waits for keyboard input until EOF. On macOS and Linux, press Ctrl-D on an empty line.

Add a newline after `lait` in the test input. The expected tuple becomes `(2, 3, 14)`. A missing file fails in `File::open` before counting begins. Invalid UTF-8 fails inside `read_line`. Both errors reach `main` through `?`.

# 11 · Borrowed and owned data
Return text without unnecessary copies and move values out of a borrowed struct without leaving a hole.

## Return either a slice or a new string
id: borrow_or_own
minutes: 10
summary: Use Cow when a function can usually borrow its input but sometimes needs new storage.
concepts: Cow, ToOwned, AsRef, str, borrowing

The counter in chapter 10 reused a string for each line. Suppose you want to clean up a label from that line before printing it. A function that removes a prefix can return `&str`. A function that replaces a character in the middle may need a new string. What should a function return when it can do either?

```rust
use std::borrow::Cow;

fn label(raw: &str) -> Cow<'_, str> {
    let s = raw.trim();
    if s.contains('_') {
        Cow::Owned(s.replace('_', " "))
    } else {
        Cow::Borrowed(s)
    }
}

fn main() {
    let plain = label("  red  ");
    assert!(matches!(plain, Cow::Borrowed("red")));

    let mut edited = label("red_fox");
    assert_eq!(edited, "red fox");
    edited.to_mut().push('!');
    assert_eq!(edited.into_owned(), "red fox!");

    let mut copy = plain;
    copy.to_mut().make_ascii_uppercase();
    assert_eq!(copy, "RED");
    assert!(matches!(copy, Cow::Owned(_)));
}
```

`Cow` means clone on write. Its two variants here contain `&str` and `String`. The trait `ToOwned` associates the borrowed type `str` with its owned counterpart. The lifetime `'_` is inferred from `raw`.

| Input | Operation | Storage returned |
|---|---|---|
| `"  red  "` | Move the start and end of the view | A slice of the input |
| `"red_fox"` | Replace an interior character | A new string |
| Borrowed `"red"` followed by `to_mut()` | Request mutable access | An owned copy |

`to_mut` obtains a mutable reference to the owned form, cloning only when needed. `into_owned` consumes the enum and moves out an existing string or copies a borrowed one. If every caller immediately calls `into_owned`, consider returning `String` directly.

`AsRef<str>` solves a different problem. A parameter such as `s: impl AsRef<str>` lets a function inspect several input types through `s.as_ref()`. Returning a view into an owned argument would still be invalid once the function drops it.

[Read the Cow methods](https://doc.rust-lang.org/std/borrow/enum.Cow.html)

## Normalize CRLF without copying unchanged text
id: normalize_lines
summary: Normalize Windows line endings and borrow unchanged text with Cow.
difficulty: medium
minutes: 15
concepts: Cow, str, UTF-8

Replace every CRLF pair with one LF. Preserve isolated carriage returns, lone newlines and all other text. Return `Cow::Borrowed` when the input has no CRLF pair and `Cow::Owned` otherwise. The grader checks the variant as well as the text.

`"a\r\nb\rc\n"` becomes owned `"a\nb\rc\n"`. The input `"a\rb"` stays borrowed. In `"\r\r\n"` only the last two bytes form a pair.

### Hints
- Search for the complete two-character sequence.
- Use str::replace only on the branch that needs new storage.

### Starter
```rust
use std::borrow::Cow;

fn solve(text: &str) -> Cow<'_, str> {
    Cow::Borrowed(text)
}
```

### Solution
```rust
use std::borrow::Cow;

fn solve(text: &str) -> Cow<'_, str> {
    if text.contains("\r\n") {
        Cow::Owned(text.replace("\r\n", "\n"))
    } else {
        Cow::Borrowed(text)
    }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(text):
    return ["\r\n" in text, text.replace("\r\n", "\n")]


def cases():
    return [{'text': x} for x in ["", "\n", "\r", "a\rb", "a\r\nb\rc\n",
        "\r\r\n", "é\r\n東京\r\n", "\r\n\r\n", "plain" * 500]]


def build():
    return Problem(slug="normalize_lines", title="Normalize CRLF without copying unchanged text", difficulty="medium",
                   summary="Cow, str, UTF-8", params=['text'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let text: String = gym_io::arg(args, 0);
        gym_io::timed(move || {
            let result = solve(&text);
            (matches!(result, Cow::Owned(_)), result.into_owned())
        })
    }));
}
```

### Editorial
Testing only for a carriage return would allocate on `"a\rb"`. The search and the replacement both use the full pair. Unchanged input takes one scan and no new string.

```rust
use std::borrow::Cow;

fn solve(text: &str) -> Cow<'_, str> {
    if text.contains("\r\n") {
        Cow::Owned(text.replace("\r\n", "\n"))
    } else {
        Cow::Borrowed(text)
    }
}
```

## Move a field through &mut self
id: take_replace
minutes: 9
summary: Use take or replace to transfer ownership while leaving a valid value in the original field.
concepts: mem::take, mem::replace, Option::take, Drop

A method that takes `&mut self` may change a field. May it take the field's `String` away and return it? Only if it leaves something valid in its place, because the caller still owns the struct. The standard library has three small tools for the job.

```rust
use std::mem;

#[derive(Default)]
struct Draft {
    title: String,
    lines: Vec<String>,
    footer: Option<String>,
}

impl Draft {
    fn finish(&mut self) -> (String, Vec<String>) {
        let title = mem::replace(&mut self.title, "Untitled".into());
        let mut lines = mem::take(&mut self.lines);
        if let Some(footer) = self.footer.take() {
            lines.push(footer);
        }
        (title, lines)
    }
}

fn main() {
    let mut draft = Draft {
        title: "Plan".into(),
        lines: vec!["Read".into()],
        footer: Some("End".into()),
    };
    let (name, lines) = draft.finish();
    assert_eq!(name, "Plan");
    assert_eq!(lines, ["Read", "End"]);
    assert_eq!(draft.finish(), ("Untitled".into(), vec![]));
}
```

Replace `mem::take(&mut self.lines)` with `self.lines`. E0507 reports a move out of a borrowed field. The caller still owns the draft and can call `finish` again, so every field must remain initialized.

`mem::replace` installs the value you provide and returns the old one. `mem::take` chooses `Default::default()` as the replacement. For a vector that means an empty vector, while the returned vector keeps the original allocation. `Option::take` leaves `None`. None of these operations needs to clone the old contents.

If you want the draft to keep its allocation, `clear()` drops its elements and retains capacity. If you already have two buffers, `mem::swap` exchanges them without dropping either. For an operation that permanently consumes the draft, a receiver of `self` lets you move its fields directly, provided the struct has no custom `Drop` implementation.

## Flush a batch without cloning it
id: batch_flush
summary: Hand a full buffer to the caller through &mut self and leave an empty one behind, without copying any string.
difficulty: medium
minutes: 18
concepts: mem::take, mem::replace, Vec, ownership, &mut self

A logger collects messages and sends them in batches. Implement three methods of `Batcher`.

- `push(item)` stores the item and adds its length in bytes to `bytes`. When `bytes` has reached `limit`, it returns `Some` with every pending item, in order, and starts a new empty batch. Otherwise it returns `None`.
- `flush()` returns the pending items, which may be none, and resets `bytes` to 0.
- `rename(label)` installs a new label and returns the old one.

With a limit of 5, pushing `ab`, `cd`, `e`, `f` returns `None`, `None`, `Some(["ab", "cd", "e"])` and `None`. A later `flush` returns `["f"]`.

The strings must be moved, never cloned. The grader remembers the heap address of every item before it pushes it, and compares the addresses of the strings you return.

### Hints
- std::mem::take(&mut self.pending) returns the vector and leaves an empty one in the field.
- push can call flush once the limit is reached.
- std::mem::replace(&mut self.label, label) stores the new label and returns the previous one.

### Starter
```rust
use std::mem;

struct Batcher {
    label: String,
    limit: usize,
    bytes: usize,
    pending: Vec<String>,
}

impl Batcher {
    fn new(label: &str, limit: usize) -> Self {
        Batcher { label: label.to_string(), limit, bytes: 0, pending: Vec::new() }
    }

    fn push(&mut self, item: String) -> Option<Vec<String>> {
        self.pending.push(item);
        None
    }

    fn flush(&mut self) -> Vec<String> {
        Vec::new()
    }

    fn rename(&mut self, label: String) -> String {
        label
    }
}
```

### Solution
```rust
use std::mem;

struct Batcher {
    label: String,
    limit: usize,
    bytes: usize,
    pending: Vec<String>,
}

impl Batcher {
    fn new(label: &str, limit: usize) -> Self {
        Batcher { label: label.to_string(), limit, bytes: 0, pending: Vec::new() }
    }

    fn push(&mut self, item: String) -> Option<Vec<String>> {
        self.bytes += item.len();
        self.pending.push(item);
        if self.bytes >= self.limit {
            Some(self.flush())
        } else {
            None
        }
    }

    fn flush(&mut self) -> Vec<String> {
        self.bytes = 0;
        mem::take(&mut self.pending)
    }

    fn rename(&mut self, label: String) -> String {
        mem::replace(&mut self.label, label)
    }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(items, limit, label):
    batches, pending, size = [], [], 0
    for item in items:
        pending.append(item)
        size += len(item.encode())
        if size >= limit:
            batches.append(pending)
            pending, size = [], 0
    return [batches, pending, ["first", label], True]


def cases():
    rows = [
        (["ab", "cd", "e", "f"], 5, "second"),
        ([], 3, "x"),
        (["a", "b", "c"], 0, ""),
        (["", "", "abc", ""], 3, "label"),
        (["café", "é", "日本語"], 7, "né"),
        (["one"], 100, "big limit"),
        (["12345", "1", "1234", "12345678"], 5, "edges"),
        (["s%d" % (i % 97) for i in range(5000)], 64, "many"),
    ]
    return [{"items": i, "limit": n, "label": s} for i, n, s in rows]


def build():
    return Problem(slug="batch_flush", title="Flush a batch without cloning it", difficulty="medium",
                   summary="mem::take, mem::replace, Vec, ownership, &mut self", params=["items", "limit", "label"],
                   reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let items: Vec<String> = gym_io::arg(args, 0);
        let limit: usize = gym_io::arg(args, 1);
        let label: String = gym_io::arg(args, 2);
        gym_io::timed(move || {
            let addresses: Vec<usize> = items.iter().map(|item| item.as_ptr() as usize).collect();
            let mut batcher = Batcher::new("first", limit);
            let mut batches = Vec::new();
            for item in items {
                if let Some(batch) = batcher.push(item) {
                    batches.push(batch);
                }
            }
            let rest = batcher.flush();
            let empty = batcher.flush().is_empty() && batcher.bytes == 0;
            let old = batcher.rename(label);
            let new = batcher.rename(String::new());
            let returned: Vec<usize> = batches.iter().flatten().chain(rest.iter())
                .map(|item| item.as_ptr() as usize).collect();
            (batches, rest, vec![old, new], empty && returned == addresses)
        })
    }));
}
```

### Editorial
`flush` has only `&mut self`, so it cannot move `self.pending` out and leave the field uninitialized. `mem::take` swaps in `Vec::default()`, an empty vector that owns no heap memory, and returns the full one. The returned vector keeps its buffer and every string in it keeps its own. Nothing is copied except three machine words.

`push` moves `item` into the vector after reading its length. Reading first matters only for readability here, since `len()` borrows and `push` moves, and the borrow has ended by then.

`mem::replace` is the same operation with a replacement you choose. A version of `rename` that clones the old label and then assigns also returns the right text, and pays for an allocation the caller did not need. The grader cannot see that clone. A profiler can.

If the batcher should keep its buffer for the next batch, use `self.pending.drain(..).collect()` instead. That keeps the capacity in the batcher and allocates a new vector for the caller. Which one is cheaper depends on who lives longer.

```rust
use std::mem;

struct Batcher {
    label: String,
    limit: usize,
    bytes: usize,
    pending: Vec<String>,
}

impl Batcher {
    fn new(label: &str, limit: usize) -> Self {
        Batcher { label: label.to_string(), limit, bytes: 0, pending: Vec::new() }
    }

    fn push(&mut self, item: String) -> Option<Vec<String>> {
        self.bytes += item.len();
        self.pending.push(item);
        if self.bytes >= self.limit {
            Some(self.flush())
        } else {
            None
        }
    }

    fn flush(&mut self) -> Vec<String> {
        self.bytes = 0;
        mem::take(&mut self.pending)
    }

    fn rename(&mut self, label: String) -> String {
        mem::replace(&mut self.label, label)
    }
}
```

## Undo a temporary change with Drop
id: drop_guard
minutes: 12
summary: Put cleanup in a guard when every exit from a block should restore the same state.
concepts: Drop, RAII, guards, lifetimes, truncate

A formatter builds a path in a reusable string. Formatting a preview adds a suffix temporarily. An early return on a length error must remove the suffix too. A guard can store the original byte length and borrow the string until cleanup.

```rust
struct Suffix<'a> {
    text: &'a mut String,
    end: usize,
}

impl<'a> Suffix<'a> {
    fn append(text: &'a mut String, extra: &str) -> Self {
        let end = text.len();
        text.push_str(extra);
        Self { text, end }
    }
}

impl Drop for Suffix<'_> {
    fn drop(&mut self) {
        self.text.truncate(self.end);
    }
}

fn preview(path: &mut String, limit: usize) -> Result<String, usize> {
    let guard = Suffix::append(path, ".bak");
    let bytes = guard.text.len();
    if bytes > limit {
        return Err(bytes);
    }
    Ok(guard.text.to_uppercase())
}

fn main() {
    let mut path = String::from("café");
    assert_eq!(preview(&mut path, 8), Err(9));
    assert_eq!(path, "café");
    assert_eq!(preview(&mut path, 9).unwrap(), "CAFÉ.BAK");
    assert_eq!(path, "café");
}
```

`"café"` occupies five bytes. Appending `".bak"` adds four. For a limit of 8, Rust constructs `Err(9)` and drops the guard on the way out. For a limit of 9, `to_uppercase` creates an independent string before the guard truncates the original.

`end` was a UTF-8 boundary before the append. It remains one because this code only changes the suffix. If the guard allowed arbitrary edits to the prefix, truncation could cut through a multibyte character. A reusable library would keep the fields private and expose only read access while the guard lives.

Rust calls `Drop::drop` automatically. To release a guard early, move it into `drop(guard)`. A binding named `_guard` stays alive until its scope ends. Writing `let _ = Suffix::append(path, ".bak");` drops the temporary at the end of that statement.

This pattern is called RAII. The same principle releases a `MutexGuard` when it leaves scope. Keep cleanup simple. A process abort can skip destructors entirely.

## Close log sections with a guard
id: section_guard
summary: Return a guard that indents a log while it lives and writes the closing line when it is dropped, on every exit path.
difficulty: medium
minutes: 22
concepts: Drop, RAII, guards, reborrowing, lifetimes

A build tool prints nested sections. Each section starts with a line `NAME {`, indents everything inside by two more spaces and ends with `}` at the section's own indentation. Implement the guard so that a section always closes, including when the code inside returns early with an error.

- `Logger::section(name)` writes the opening line at the current depth, increases the depth and returns a `Section` guard.
- `Section::section(name)` opens a nested section the same way.
- Dropping a `Section` decreases the depth and then writes `}`.

`Logger::line` and `Section::line` are given. The grader opens a `root` section and runs a script inside it. `open:NAME` opens a nested section, `close` leaves the innermost one, `fail` returns an error through every open section at once, and any other entry is written as a line. For the script `a`, `open:x`, `b`, `fail` the log is:

```text
begin
root {
  a
  x {
    b
  }
}
end
```

### Hints
- Both section methods do the same three things. Let Section::section call the logger's method through its reference.
- Implement Drop for Section<'_>. In drop, self.logger is a mutable reference you can use like in any other method.
- You don't need any code for the failing path. Rust drops the guards of all open sections while the error propagates, innermost first.

### Starter
```rust
struct Logger {
    depth: usize,
    lines: Vec<String>,
}

struct Section<'a> {
    logger: &'a mut Logger,
}

impl Logger {
    fn new() -> Self {
        Logger { depth: 0, lines: Vec::new() }
    }

    fn line(&mut self, text: &str) {
        self.lines.push(format!("{}{}", "  ".repeat(self.depth), text));
    }

    fn section(&mut self, name: &str) -> Section<'_> {
        Section { logger: self }
    }
}

impl Section<'_> {
    fn line(&mut self, text: &str) {
        self.logger.line(text);
    }

    fn section(&mut self, name: &str) -> Section<'_> {
        Section { logger: self.logger }
    }
}
```

### Solution
```rust
struct Logger {
    depth: usize,
    lines: Vec<String>,
}

struct Section<'a> {
    logger: &'a mut Logger,
}

impl Logger {
    fn new() -> Self {
        Logger { depth: 0, lines: Vec::new() }
    }

    fn line(&mut self, text: &str) {
        self.lines.push(format!("{}{}", "  ".repeat(self.depth), text));
    }

    fn section(&mut self, name: &str) -> Section<'_> {
        self.line(&format!("{name} {{"));
        self.depth += 1;
        Section { logger: self }
    }
}

impl Section<'_> {
    fn line(&mut self, text: &str) {
        self.logger.line(text);
    }

    fn section(&mut self, name: &str) -> Section<'_> {
        self.logger.section(name)
    }
}

impl Drop for Section<'_> {
    fn drop(&mut self) {
        self.logger.depth -= 1;
        self.logger.line("}");
    }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(ops):
    lines, depth = ["begin", "root {"], 1

    def close():
        nonlocal depth
        depth -= 1
        lines.append("  " * depth + "}")

    for op in ops:
        if op == "close":
            close()
            if depth == 0:
                break
        elif op == "fail":
            break
        elif op.startswith("open:"):
            lines.append("  " * depth + op[5:] + " {")
            depth += 1
        else:
            lines.append("  " * depth + op)
    while depth > 0:
        close()
    lines.append("end")
    return [lines, 0]


def cases():
    deep = ["open:d%d" % i for i in range(60)] + ["bottom", "fail", "never"]
    long = []
    for i in range(1500):
        long += ["open:s%d" % i, "work %d" % i] + (["open:inner", "x", "close"] if i % 3 == 0 else []) + ["close"]
    rows = [
        ["a", "open:x", "b", "fail"],
        [],
        ["one", "two"],
        ["open:a", "close", "open:b", "close", "tail"],
        ["open:a", "open:b", "open:c", "deep", "close", "back in b", "close", "close", "top"],
        ["open:a", "x", "close", "close", "ignored", "open:never"],
        ["open:a", "open:b"],
        ["fail", "ignored"],
        ["open:é", "日本", "open:", "", "close", "fail"],
        deep, long,
    ]
    return [{"ops": ops} for ops in rows]


def build():
    return Problem(slug="section_guard", title="Close log sections with a guard", difficulty="medium",
                   summary="Drop, RAII, guards, reborrowing, lifetimes", params=["ops"],
                   reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

mod support {
    pub fn run(section: &mut super::Section<'_>, ops: &mut std::slice::Iter<'_, String>) -> Result<(), ()> {
        while let Some(op) = ops.next() {
            if op == "close" {
                return Ok(());
            }
            if op == "fail" {
                return Err(());
            }
            match op.strip_prefix("open:") {
                Some(name) => {
                    let mut child = section.section(name);
                    run(&mut child, ops)?;
                }
                None => section.line(op),
            }
        }
        Ok(())
    }
}

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let ops: Vec<String> = gym_io::arg(args, 0);
        gym_io::timed(move || {
            let mut logger = Logger::new();
            logger.line("begin");
            {
                let mut root = logger.section("root");
                let _ = support::run(&mut root, &mut ops.iter());
            }
            logger.line("end");
            (logger.lines, logger.depth)
        })
    }));
}
```

### Editorial
The guard borrows the logger mutably for as long as it lives. While a section is open, the only way to write a line is through the guard, so nobody can write at the outer depth by mistake. A nested section borrows from its parent guard in the same way. `self.logger.section(name)` reborrows the reference inside the guard for the shorter lifetime of the child.

`drop` restores the depth first and writes the brace second, so the brace lines up with the opening line. The order of two statements is the whole difference between a correct log and one whose braces sit one level too deep.

The grader's `fail` entry returns `Err` from the middle of a recursive function with the `?` operator. No cleanup code runs on that path except destructors. Rust drops the local variables of each returning function in reverse order of declaration, so the innermost section closes first. A manual `close()` method would need a call before every `return` and every `?`, and the first forgotten one would corrupt the indentation of everything after it.

In `{{`, the doubled brace is how `format!` writes a literal `{`.

```rust
struct Logger {
    depth: usize,
    lines: Vec<String>,
}

struct Section<'a> {
    logger: &'a mut Logger,
}

impl Logger {
    fn new() -> Self {
        Logger { depth: 0, lines: Vec::new() }
    }

    fn line(&mut self, text: &str) {
        self.lines.push(format!("{}{}", "  ".repeat(self.depth), text));
    }

    fn section(&mut self, name: &str) -> Section<'_> {
        self.line(&format!("{name} {{"));
        self.depth += 1;
        Section { logger: self }
    }
}

impl Section<'_> {
    fn line(&mut self, text: &str) {
        self.logger.line(text);
    }

    fn section(&mut self, name: &str) -> Section<'_> {
        self.logger.section(name)
    }
}

impl Drop for Section<'_> {
    fn drop(&mut self) {
        self.logger.depth -= 1;
        self.logger.line("}");
    }
}
```

# 12 · Closures and custom iterators
Choose a closure bound and implement an iterator that yields borrowed pieces of its input.

## Fn, FnMut and FnOnce
id: closure_bounds
minutes: 10
summary: Choose a closure bound from how the callee uses the callback and how the callback uses its captures.
concepts: Fn, FnMut, FnOnce, move, impl Trait

A closure that reads a variable, one that changes it and one that gives it away are three different kinds of callback. A function that accepts a callback has to say which kinds it can work with. That is what `Fn`, `FnMut` and `FnOnce` say.

```rust
fn twice<F: FnMut() -> i32>(mut next: F) -> (i32, i32) {
    (next(), next())
}

fn prefixer(prefix: String) -> impl Fn(&str) -> String {
    move |word| format!("{prefix}{word}")
}

fn main() {
    let mut n = 0;
    let pair = twice(|| {
        n += 1;
        n
    });
    assert_eq!(pair, (1, 2));
    assert_eq!(n, 2);

    let tag = prefixer("v".into());
    assert_eq!(tag("1"), "v1");
    assert_eq!(tag("2"), "v2");

    let spare = String::from("fallback");
    let give = move || spare;
    let answer = None::<String>.unwrap_or_else(give);
    assert_eq!(answer, "fallback");
}
```

Read a closure bound as a promise about how the caller can invoke it.

| Bound | Receiver for a call | Example |
|---|---|---|
| `Fn` | Shared access | `tag` reads its owned prefix on each call. |
| `FnMut` | Mutable access | `next` updates a captured counter. |
| `FnOnce` | Can consume the closure | `give` moves the captured string out. |

Every `Fn` also satisfies `FnMut`, and every `FnMut` satisfies `FnOnce`. A function calling a callback at most once can accept `FnOnce`, which admits all three examples. Try passing `give` to a function that needs to call it twice. The first call would already have transferred the string.

`move` controls how the closure captures variables. `tag` owns its prefix but only borrows it during formatting. That is why a `move` closure can still implement `Fn`. The return type `impl Fn` hides the concrete closure type. All return paths must still select the same concrete type.

## Return closures from functions
id: closure_factory
summary: Build a counter, a composition, a one-shot initializer and an in-place visitor, each with the weakest closure bound that works.
difficulty: medium
minutes: 22
concepts: impl Fn, FnMut, FnOnce, move, captured state, Option::take

Implement four small functions. Each one receives or returns a closure.

- `counter(start, step)` returns a closure. Its first call yields `start`, the next `start + step`, and so on.
- `compose(first, second)` returns a closure that passes its argument to `first` and the result to `second`.
- `once(make)` returns a closure. Its first call runs `make` and yields `Some(value)`. Every later call yields `None`. `make` must not run before that first call and must never run twice.
- `apply_each(items, update)` calls `update` with a mutable reference to each item, in order.

`counter(10, -3)` called four times gives 10, 7, 4 and 1. `compose(|s: &str| s.len(), |n: usize| n * 2)("abc")` gives 6.

### Hints
- A move closure owns the variables it captures. A captured variable declared with let mut keeps its value between calls, which makes the closure FnMut.
- compose must move both functions into the closure it returns, since the closure outlives the call.
- An FnOnce value can be called only by value. Store it in an Option and take() it out on the first call.

### Starter
```rust
fn counter(start: i64, step: i64) -> impl FnMut() -> i64 {
    move || start
}

fn compose<A, B, C>(first: impl Fn(A) -> B, second: impl Fn(B) -> C) -> impl Fn(A) -> C {
    move |_| todo!()
}

fn once<T>(make: impl FnOnce() -> T) -> impl FnMut() -> Option<T> {
    move || None
}

fn apply_each(items: &mut [i64], mut update: impl FnMut(&mut i64)) {
}
```

### Solution
```rust
fn counter(start: i64, step: i64) -> impl FnMut() -> i64 {
    let mut next = start;
    move || {
        let current = next;
        next += step;
        current
    }
}

fn compose<A, B, C>(first: impl Fn(A) -> B, second: impl Fn(B) -> C) -> impl Fn(A) -> C {
    move |value| second(first(value))
}

fn once<T>(make: impl FnOnce() -> T) -> impl FnMut() -> Option<T> {
    let mut slot = Some(make);
    move || slot.take().map(|make| make())
}

fn apply_each(items: &mut [i64], mut update: impl FnMut(&mut i64)) {
    for item in items {
        update(item);
    }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(start, step, calls, word, items):
    counts = [start + step * i for i in range(calls)]
    composed = [len(word.encode()) * 2, "<%d>" % (start + 1)]
    lazy = [[word, None, None], 0, 1]
    total, doubled = 0, []
    for item in items:
        total += item
        doubled.append(item * 2 + total)
    return [counts, composed, lazy, [doubled, total]]


def cases():
    rows = [
        (10, -3, 4, "abc", [1, 2, 3]),
        (0, 0, 3, "", []),
        (5, 1, 0, "é", [7]),
        (-100, 25, 9, "日本語", [0, -4, 4, 0]),
        (1, 1000000, 6, "closure", [5, 5, 5, 5]),
        (3, 2, 2000, "x" * 200, [(i * 37) % 101 - 50 for i in range(5000)]),
    ]
    return [dict(zip(["start", "step", "calls", "word", "items"], row)) for row in rows]


def build():
    return Problem(slug="closure_factory", title="Return closures from functions", difficulty="medium",
                   summary="impl Fn, FnMut, FnOnce, move, captured state, Option::take",
                   params=["start", "step", "calls", "word", "items"], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let start: i64 = gym_io::arg(args, 0);
        let step: i64 = gym_io::arg(args, 1);
        let calls: usize = gym_io::arg(args, 2);
        let word: String = gym_io::arg(args, 3);
        let items: Vec<i64> = gym_io::arg(args, 4);
        gym_io::timed(move || {
            let mut next = counter(start, step);
            let counts: Vec<i64> = (0..calls).map(|_| next()).collect();

            let twice_len = compose(|s: &str| s.len(), |n: usize| n * 2);
            let boxed = compose(|n: i64| n + 1, |n: i64| format!("<{n}>"));
            let composed = (twice_len(&word), boxed(start));

            let made = std::cell::Cell::new(0usize);
            let owned = word.clone();
            let mut first = once(|| {
                made.set(made.get() + 1);
                owned
            });
            let before = made.get();
            let results = vec![first(), first(), first()];
            let lazy = (results, before, made.get());

            let mut items = items;
            let mut total = 0i64;
            apply_each(&mut items, |item| {
                total += *item;
                *item = *item * 2 + total;
            });
            (counts, composed, lazy, (items, total))
        })
    }));
}
```

### Editorial
Each return type names the weakest promise the closure can keep.

`counter` changes its captured `next` on every call, so it is `FnMut`. The `move` keyword puts `next` inside the closure. Without it the closure would borrow a local variable of a function that has already returned, and the compiler rejects that with E0373.

`compose` only calls the two functions through shared references, so the result is `Fn` as long as the inputs are. The three type parameters let `first` and `second` have different argument and result types. The only requirement is that the output of one is the input of the other, and the signature says so by using `B` twice.

`once` is the interesting one. Calling an `FnOnce` consumes it, but the returned closure may be called many times and only has `&mut` access to its captures. `Option::take` resolves that. It moves the function out of the slot and leaves `None`, and the second call finds nothing to run. The same trick moves any value out of a place you can only borrow mutably.

`apply_each` accepts `FnMut`, the most a caller could need here, since the function calls it several times. The grader's closure adds to a running total that lives outside the closure. A bound of `Fn` would have rejected it.

```rust
fn counter(start: i64, step: i64) -> impl FnMut() -> i64 {
    let mut next = start;
    move || {
        let current = next;
        next += step;
        current
    }
}

fn compose<A, B, C>(first: impl Fn(A) -> B, second: impl Fn(B) -> C) -> impl Fn(A) -> C {
    move |value| second(first(value))
}

fn once<T>(make: impl FnOnce() -> T) -> impl FnMut() -> Option<T> {
    let mut slot = Some(make);
    move || slot.take().map(|make| make())
}

fn apply_each(items: &mut [i64], mut update: impl FnMut(&mut i64)) {
    for item in items {
        update(item);
    }
}
```

## Implement Iterator and DoubleEndedIterator
id: iter_impl
minutes: 12
summary: Maintain one region of remaining items so calls from either end can never yield the same item twice.
concepts: Iterator, associated types, DoubleEndedIterator, FusedIterator

Every `for` loop and every adapter such as `map`, `take` or `rev` rests on one method, `next`. Implement it and your type gets the rest for free. This lesson builds an integer range by hand to show the contract.

```rust
struct Span {
    front: i32,
    end: i32,
}

impl Iterator for Span {
    type Item = i32;

    fn next(&mut self) -> Option<Self::Item> {
        if self.front >= self.end { return None; }
        let n = self.front;
        self.front += 1;
        Some(n)
    }
}

impl DoubleEndedIterator for Span {
    fn next_back(&mut self) -> Option<Self::Item> {
        if self.front >= self.end { return None; }
        self.end -= 1;
        Some(self.end)
    }
}

impl std::iter::FusedIterator for Span {}

fn main() {
    let mut it = Span { front: 3, end: 7 };
    assert_eq!(it.next_back(), Some(6));
    assert_eq!(it.next(), Some(3));
    assert_eq!(it.by_ref().take(1).collect::<Vec<_>>(), [4]);
    assert_eq!(it.rev().collect::<Vec<_>>(), [5]);
}
```

The standard range `3..7` already does this work. Writing out its two operations exposes the contract that makes `rev`, `take` and `collect` work together.

`type Item` is an associated type chosen by the implementation. The bound `I: Iterator<Item = i32>` requires that particular choice. Each call to `next` gets exclusive access to the iterator and returns one item or `None`.

Start with the half-open interval `[3, 7)`. Calling `next_back` decrements the exclusive end before yielding 6. The remaining interval is `[3, 6)`. Calling `next` returns 3 and leaves `[4, 6)`. Both methods must consult both boundaries.

`take` consumes its receiver. `by_ref` lets it consume a temporary mutable reference so the original iterator remains available. `FusedIterator` promises that once `next` returns `None` it will keep returning `None`. The base `Iterator` trait alone permits an iterator to resume.

For a borrowed iterator such as the next exercise, the lifetime in `type Item = &'a [i32]` comes from the input slice. It allows previously yielded items to remain usable across later calls.

## Yield adjacent runs as borrowed slices
id: slice_runs
summary: Implement an iterator that borrows consecutive runs of equal values from a slice.
difficulty: hard
minutes: 25
concepts: Iterator, lifetimes, slices, position

Implement `Iterator` for `Runs`. Each call returns the longest nonempty prefix of equal values still remaining and advances past it. Borrow from the original input. An empty remainder always returns `None`.

For `[2, 2, 1, 2, 2, 2]` the successive results contain `[2, 2]`, `[1]` and `[2, 2, 2]`. The grader keeps earlier slices alive and checks where each begins. Do not sort or allocate a copy.

### Hints
- Use first()? for the empty case. In a function returning Option, ? propagates None.
- Find the first different value with position. If there is none, the whole remainder is one run.

### Starter
```rust
struct Runs<'a> { rest: &'a [i32] }

impl<'a> Iterator for Runs<'a> {
    type Item = &'a [i32];

    fn next(&mut self) -> Option<Self::Item> {
        None
    }
}
```

### Solution
```rust
struct Runs<'a> { rest: &'a [i32] }

impl<'a> Iterator for Runs<'a> {
    type Item = &'a [i32];

    fn next(&mut self) -> Option<Self::Item> {
        let first = self.rest.first()?;
        let end = self.rest.iter().position(|x| x != first)
            .unwrap_or(self.rest.len());
        let (run, rest) = self.rest.split_at(end);
        self.rest = rest;
        Some(run)
    }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(xs):
    from itertools import groupby
    return [list(group) for _, group in groupby(xs)]


def cases():
    return [{'xs': x} for x in [[], [0], [2, 2, 1, 2, 2, 2], [7]*128, [1,2]*30,
        [-1,-1,0,1,1], [-2**31,2**31-1]]]


def build():
    return Problem(slug="slice_runs", title="Yield adjacent runs as borrowed slices", difficulty="hard",
                   summary="Iterator, lifetimes, slices, position", params=['xs'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let xs: Vec<i32> = gym_io::arg(args, 0);
        gym_io::timed(move || {
            let mut it = Runs { rest: &xs };
            let runs: Vec<_> = it.by_ref().take(xs.len() + 1).collect();
            let mut pos = 0;
            for run in &runs {
                assert!(!run.is_empty() && run.as_ptr() == xs[pos..].as_ptr());
                pos += run.len();
            }
            assert_eq!(pos, xs.len());
            assert!(it.next().is_none() && it.next().is_none());
            runs.into_iter().map(|r| r.to_vec()).collect::<Vec<_>>()
        })
    }));
}
```

### Editorial
The first item equals itself, so a successful call advances at least one element. An element can be inspected at the end of one run and again at the beginning of the next. Across the entire slice this takes linear time and constant iterator storage.

```rust
struct Runs<'a> { rest: &'a [i32] }

impl<'a> Iterator for Runs<'a> {
    type Item = &'a [i32];

    fn next(&mut self) -> Option<Self::Item> {
        let first = self.rest.first()?;
        let end = self.rest.iter().position(|x| x != first)
            .unwrap_or(self.rest.len());
        let (run, rest) = self.rest.split_at(end);
        self.rest = rest;
        Some(run)
    }
}
```

# 13 · Ordered collections and priority queues
Find boundaries in sorted data, ask a tree for neighboring keys and keep a bounded heap.

## Find the last key at or before a value
id: range_queries
minutes: 9
summary: Use partition_point for a sorted slice and a double-ended BTreeMap range for changing keys.
concepts: BTreeMap, range, partition_point, binary_search

A table of contents lists the page where each chapter starts. Which chapter holds page 10? Page 10 is not in the table, so an exact lookup fails. You need the last entry at or before it, and sorted data answers that in logarithmic time.

```rust
use std::collections::BTreeMap;
use std::ops::Bound::{Excluded, Unbounded};

fn main() {
    let keys = [2, 5, 5, 9];
    let lo = keys.partition_point(|&k| k < 5);
    let hi = keys.partition_point(|&k| k <= 5);
    assert_eq!(&keys[lo..hi], &[5, 5]);
    assert_eq!(keys.binary_search(&7), Err(3));

    let mut chapters = BTreeMap::from([(1, "Intro"), (8, "Types"), (15, "I/O")]);
    assert_eq!(chapters.range(..=10).next_back(), Some((&8, &"Types")));
    assert_eq!(chapters.range(..=0).next_back(), None);
    let next = chapters.range((Excluded(8), Unbounded)).next();
    assert_eq!(next, Some((&15, &"I/O")));
    assert_eq!(chapters.insert(8, "Values"), Some("Types"));
}
```

A partition point is the first position where a predicate changes from true to false. The predicate must already divide the slice into those two groups. For `k < 5` the boundary is 1. For `k <= 5` it is 3. Their difference counts equal elements. A successful `binary_search` may return any matching position when duplicates exist. On failure it returns the insertion position in `Err`.

The tree stores chapter start pages. To find the chapter containing page 10, restrict the keys to `..=10` and ask for the last one. To get the next start strictly after page 8, use `Excluded(8)`. This also works at the largest representable key, where adding one could overflow.

A sorted slice retains duplicates. A map associates one value with each key. The last assertion shows how to recover a value displaced by insertion.

## Look up the price in force at a time
id: price_at
summary: Answer floor and successor queries on a sorted map with range and double-ended iteration.
difficulty: medium
minutes: 18
concepts: BTreeMap, range, next_back, Bound, Excluded

A shop records price changes as `(time, price)` pairs in any order. If two changes have the same time, the later one in the list wins. For each query time return two values:

1. The price in force, which is the price of the last change at or before that time, or `None` if there is no such change.
2. The time of the next change strictly after the query time, or `None` if there is none.

With changes `(10, 500)`, `(20, 450)`, `(30, 480)`, a query at 25 gives `(Some(450), Some(30))`. A query at 30 gives `(Some(480), None)` and a query at 5 gives `(None, Some(10))`.

Times cover the whole `u32` range. There can be 50,000 changes and 50,000 queries, so scanning every change for every query is too slow.

### Hints
- Collect the pairs into a BTreeMap. Inserting an existing key replaces its value, which implements the rule for equal times.
- range(..=time) yields the entries at or before the time in ascending order. Its iterator is double-ended.
- time + 1 overflows for the largest u32. A range built from (Excluded(time), Unbounded) needs no addition.

### Starter
```rust
use std::collections::BTreeMap;
use std::ops::Bound::{Excluded, Unbounded};

fn solve(changes: &[(u32, i64)], queries: &[u32]) -> Vec<(Option<i64>, Option<u32>)> {
    queries.iter().map(|_| (None, None)).collect()
}
```

### Solution
```rust
use std::collections::BTreeMap;
use std::ops::Bound::{Excluded, Unbounded};

fn solve(changes: &[(u32, i64)], queries: &[u32]) -> Vec<(Option<i64>, Option<u32>)> {
    let table: BTreeMap<u32, i64> = changes.iter().copied().collect();
    queries
        .iter()
        .map(|&time| {
            let current = table.range(..=time).next_back().map(|(_, &price)| price);
            let next = table.range((Excluded(time), Unbounded)).next().map(|(&at, _)| at);
            (current, next)
        })
        .collect()
}
```

### Files
```python file=problem.py
import bisect

from gymkit.spec import Problem

TOP = 2**32 - 1


def reference(changes, queries):
    table = {}
    for time, price in changes:
        table[time] = price
    times = sorted(table)
    out = []
    for q in queries:
        at = bisect.bisect_right(times, q)
        out.append([table[times[at - 1]] if at else None, times[at] if at < len(times) else None])
    return out


def cases():
    big_changes = [((i * 2654435761) % 10**9, (i * 97) % 1000 - 500) for i in range(50000)]
    big_queries = [(i * 40503 * 65537) % (10**9 + 7) for i in range(50000)]
    rows = [
        ([(10, 500), (20, 450), (30, 480)], [25, 30, 5, 10, 31, 0]),
        ([], [0, 7, TOP]),
        ([(5, 1)], []),
        ([(7, 1), (7, 2), (7, -3)], [6, 7, 8]),
        ([(30, 3), (10, 1), (20, 2)], [15, 20, 29, 30]),
        ([(0, 11), (TOP, 99)], [0, 1, TOP - 1, TOP]),
        ([(TOP, -1), (TOP - 1, -2)], [TOP, TOP - 1, TOP - 2]),
        (big_changes, big_queries),
    ]
    return [{"changes": c, "queries": q} for c, q in rows]


def build():
    return Problem(slug="price_at", title="Look up the price in force at a time", difficulty="medium",
                   summary="BTreeMap, range, next_back, Bound, Excluded", params=["changes", "queries"],
                   reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let changes: Vec<(u32, i64)> = gym_io::arg(args, 0);
        let queries: Vec<u32> = gym_io::arg(args, 1);
        gym_io::timed(move || solve(&changes, &queries))
    }));
}
```

### Editorial
`collect` into a `BTreeMap` inserts the pairs in list order. A repeated key overwrites the earlier value, so the last change for a time wins without any extra code.

The price in force is a floor query: the greatest key that is at most the query. `range(..=time)` restricts the map to those keys and `next_back()` takes the last of them. The tree finds it in O(log n) steps. It does not visit the entries before it.

The next change is a successor query. `range(time + 1..)` reads well and panics in a debug build when `time` is `u32::MAX`. In a release build the addition wraps to 0 and the query silently returns the first key. A pair of `Bound` values states "strictly after" directly and has no arithmetic to overflow.

For a table that never changes after it is built, a sorted `Vec` with `partition_point` does the same two lookups with better cache behavior. Choose the map when inserts and queries are mixed.

```rust
use std::collections::BTreeMap;
use std::ops::Bound::{Excluded, Unbounded};

fn solve(changes: &[(u32, i64)], queries: &[u32]) -> Vec<(Option<i64>, Option<u32>)> {
    let table: BTreeMap<u32, i64> = changes.iter().copied().collect();
    queries
        .iter()
        .map(|&time| {
            let current = table.range(..=time).next_back().map(|(_, &price)| price);
            let next = table.range((Excluded(time), Unbounded)).next().map(|(&at, _)| at);
            (current, next)
        })
        .collect()
}
```

## BinaryHeap and Reverse
id: heap_order
minutes: 9
summary: Choose which item a heap should evict by deciding which one must compare greatest.
concepts: BinaryHeap, Reverse, Ord, tuples

A scheduler keeps asking for the job with the earliest time. Sorting the whole list after every insert wastes work. A heap keeps just enough order to hand over the extreme item quickly.

```rust
use std::cmp::Reverse;
use std::collections::BinaryHeap;

fn main() {
    let mut pending = BinaryHeap::new();
    pending.push(Reverse((12, "b")));
    pending.push(Reverse((5, "z")));
    pending.push(Reverse((12, "a")));
    assert_eq!(pending.peek(), Some(&Reverse((5, "z"))));
    assert_eq!(pending.pop(), Some(Reverse((5, "z"))));
    assert_eq!(pending.pop(), Some(Reverse((12, "a"))));

    let scores = BinaryHeap::from([(90, Reverse(4)), (90, Reverse(1))]);
    assert_eq!(scores.peek(), Some(&(90, Reverse(1))));
}
```

`BinaryHeap` is a max-heap. `peek` borrows the greatest item and `pop` removes it. Wrapping a whole tuple in `Reverse` gives the smallest pair first. Tuples compare lexicographically, so the earlier timestamp wins and equal timestamps use the name.

In the second heap, a larger score wins but a smaller ID breaks a tie. Only the second component has its order reversed. This is often simpler than implementing `Ord` by hand. A custom order must agree with equality and be transitive.

There is no general sorted order when you iterate over a heap. Repeated `pop` calls return greatest first. `into_sorted_vec` consumes the heap and returns ascending order under the heap's comparison, including any `Reverse` wrappers.

## Keep the k smallest values and their indices
id: smallest_positions
summary: Use a bounded heap to find the k smallest values and retain their original indices.
difficulty: hard
minutes: 22
concepts: BinaryHeap, tuples, enumerate

Return up to `k` original indices, ordered by ascending value and then ascending index. Retain duplicates. For `[5, 2, 2, 1]` and `k = 3` return `[3, 1, 2]`. For `k = 0` return an empty vector. If k exceeds the length, include every index.

Use a single pass over the input and store at most k candidates between iterations. The grader checks the output. Use the heap size to verify the storage bound yourself.

### Hints
- Store pairs of (value, index) so the largest pair is the worst candidate.
- After each push remove the largest pair if the heap grew beyond k. Finish in ascending order.

### Starter
```rust
use std::collections::BinaryHeap;

fn solve(xs: &[i32], k: usize) -> Vec<usize> {
    Vec::new()
}
```

### Solution
```rust
use std::collections::BinaryHeap;

fn solve(xs: &[i32], k: usize) -> Vec<usize> {
    let mut kept = BinaryHeap::new();
    for (i, &x) in xs.iter().enumerate() {
        kept.push((x, i));
        if kept.len() > k { kept.pop(); }
    }
    kept.into_sorted_vec().into_iter().map(|(_, i)| i).collect()
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(xs, k):
    return sorted(range(len(xs)), key=lambda i: (xs[i], i))[:k]


def cases():
    return [dict(zip(['xs', 'k'], row)) for row in [([], 4), ([5,2,2,1],3), ([2,1],0), ([7,7,7],2),
        ([-2,0,-2,4],9), ([1,-3,-3],1), (list(range(500,-1,-1)),7),
        ([-2**31,2**31-1,0],2)]]


def build():
    return Problem(slug="smallest_positions", title="Keep the k smallest values and their indices", difficulty="hard",
                   summary="BinaryHeap, tuples, enumerate", params=['xs', 'k'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let xs: Vec<i32> = gym_io::arg(args, 0);
        let k: usize = gym_io::arg(args, 1);
        gym_io::timed(move || solve(&xs, k))
    }));
}
```

### Editorial
The ordinary max-heap exposes the largest retained pair. If two candidates have the same value it discards the later one first. An evicted pair already has k better alternatives, so it can never become eligible again. For positive k the time is O(n log(k + 1)).

```rust
use std::collections::BinaryHeap;

fn solve(xs: &[i32], k: usize) -> Vec<usize> {
    let mut kept = BinaryHeap::new();
    for (i, &x) in xs.iter().enumerate() {
        kept.push((x, i));
        if kept.len() > k { kept.pop(); }
    }
    kept.into_sorted_vec().into_iter().map(|(_, i)| i).collect()
}
```

## Sort measurements that include NaN and signed zero
id: float_order
minutes: 11
summary: Use total_cmp for a deterministic floating-point order and decide explicitly where missing readings belong.
concepts: f32, PartialOrd, total_cmp, sort_by, Ordering

Sorting needs a consistent answer for every pair. For floating-point values, `partial_cmp` can return `None`. A missing sensor value represented by NaN can make `partial_cmp(...).unwrap()` panic in the middle of a sort.

```rust
use std::cmp::Ordering;

fn main() {
    let nan = f32::from_bits(0x7fc0_0000);
    assert_eq!(nan.partial_cmp(&2.0), None);
    assert_eq!(-0.0_f32, 0.0);
    assert_eq!((-0.0_f32).total_cmp(&0.0), Ordering::Less);

    let mut samples = [(2.0_f32, "a"), (nan, "b"), (2.0, "c"),
                       (0.0, "d"), (-0.0, "e"), (f32::NEG_INFINITY, "f")];
    samples.sort_by(|a, b| a.0.total_cmp(&b.0));
    assert_eq!(samples.map(|(_, id)| id), ["f", "e", "d", "a", "c", "b"]);

    let bits = (-0.0_f32).to_bits();
    assert_eq!(bits, 0x8000_0000);
    assert!(f32::from_bits(bits).is_sign_negative());
}
```

`total_cmp` distinguishes negative zero from positive zero, even though `==` treats them as equal. `sort_by` is stable, so the equal readings from sensors a and c keep their original order. Use `sort_unstable_by` only when the order of equivalent items is irrelevant or the comparator breaks every tie you care about.

The example constructs a positive NaN from a specific bit pattern. A NaN can also carry a negative sign and then sort before negative infinity. If every NaN represents missing data, filter those readings first or compare the missing flag before comparing the values.

`to_bits` exposes the 32 bits of an `f32`. `from_bits` reverses that operation. Compare `f32::from_bits(0x3f80_0000)`, which is 1.0, with `0x3f80_0000u32 as f32`, which converts the integer's numeric value.

## Rank sensor readings while preserving ties
id: sensor_order
summary: Rank floating-point readings while excluding NaNs and preserving input order for equal values.
difficulty: hard
minutes: 22
concepts: f32, total_cmp, enumerate, stable sorting

The input holds the raw `u32` bit patterns of `f32` readings. Return the original indices of all non-NaN readings in descending `total_cmp` order. Keep both infinities. Positive zero ranks above negative zero. Preserve input order for identical readings. Skip every NaN regardless of its sign or payload.

For `[0x80000000, 0x3f800000, 0x00000000, 0x7fc00000, 0x3f800000]` the readings are negative zero, 1, positive zero, NaN and 1. Return `[1, 4, 2, 0]`. The grader displays the bit patterns as decimal integers.

### Hints
- Enumerate before filtering so indices still refer to the original input.
- For descending order, swap the operands of total_cmp inside a stable sort. Reversing the whole sorted vector reverses ties too.

### Starter
```rust
fn solve(bits: &[u32]) -> Vec<usize> {
    todo!()
}
```

### Solution
```rust
fn solve(bits: &[u32]) -> Vec<usize> {
    let mut readings: Vec<_> = bits.iter().enumerate()
        .map(|(i, &b)| (i, f32::from_bits(b)))
        .filter(|(_, x)| !x.is_nan())
        .collect();
    readings.sort_by(|a, b| b.1.total_cmp(&a.1));
    readings.into_iter().map(|(i, _)| i).collect()
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(bits):
    def key(i):
        b = bits[i]
        return (0xffffffff - b) if b >> 31 else (b + 0x80000000)
    valid = [i for i, b in enumerate(bits) if (b & 0x7fffffff) <= 0x7f800000]
    return sorted(valid, key=key, reverse=True)


def cases():
    return [{'bits': x} for x in [[], [0x80000000,0x3f800000,0,0x7fc00000,0x3f800000],
        [0xff800001,0x7fc00001,0xffffffff], [0xff800000,0x7f800000,0x7fffffff,0xbf800000],
        [0,0x80000000,0x80000000,0], [0xbf800000,0xc0000000,0xbf800000],
        [0x80000001,0x80000000,0,1,0x7f7fffff,0xff7fffff], [7,6,7,6,7]]]


def build():
    return Problem(slug="sensor_order", title="Rank sensor readings while preserving ties", difficulty="hard",
                   summary="f32, total_cmp, enumerate, stable sorting", params=['bits'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let bits: Vec<u32> = gym_io::arg(args, 0);
        gym_io::timed(move || solve(&bits))
    }));
}
```

### Editorial
Filter first so NaNs at either end of the total order are excluded. Reversing the comparison preserves equality for ties. The stable sort keeps equal readings in their input order. Reversing a vector after an ascending sort would put later identical readings first.

```rust
fn solve(bits: &[u32]) -> Vec<usize> {
    let mut readings: Vec<_> = bits.iter().enumerate()
        .map(|(i, &b)| (i, f32::from_bits(b)))
        .filter(|(_, x)| !x.is_nan())
        .collect();
    readings.sort_by(|a, b| b.1.total_cmp(&a.1));
    readings.into_iter().map(|(i, _)| i).collect()
}
```

# 14 · Conversions and error types
Define which conversions can fail and preserve the underlying error when you add context.

## From, TryFrom and FromStr
id: rust_conversions
minutes: 10
summary: Keep a type valid by routing construction through one checked conversion.
concepts: From, TryFrom, FromStr, newtype, validation

A percentage is a number from 0 to 100. If its type also allows 250, every function that receives one has to check again. Put the check into one conversion and the rest of the program can rely on the type.

```rust
use std::str::FromStr;

#[derive(Debug, PartialEq)]
struct Percent(u8);

impl TryFrom<u8> for Percent {
    type Error = &'static str;

    fn try_from(n: u8) -> Result<Self, Self::Error> {
        if n <= 100 { Ok(Self(n)) } else { Err("range") }
    }
}

impl From<Percent> for u8 {
    fn from(value: Percent) -> Self { value.0 }
}

impl FromStr for Percent {
    type Err = &'static str;

    fn from_str(s: &str) -> Result<Self, Self::Err> {
        let n = s.parse::<u8>().map_err(|_| "number")?;
        n.try_into()
    }
}

fn main() {
    let p: Percent = "75".parse().unwrap();
    assert_eq!(u8::from(p), 75);
    assert_eq!("101".parse::<Percent>(), Err("range"));
    assert_eq!("300".parse::<Percent>(), Err("number"));
}
```

A type alias such as `type Percent = u8` would accept every byte. A tuple struct introduces a distinct type. Put it in a module, make the struct public and keep its field private to control construction outside the module.

Converting any valid percentage into a byte is infallible, so that direction implements `From`. Going the other way can fail and uses `TryFrom`. These implementations also supply `Into` and `TryInto` in their respective directions. The return type of `from_str` tells Rust what `n.try_into()` must produce.

`"101"` is a byte but outside the chosen range. `"300"` cannot even be represented by a byte. If both should be reported as range failures, choose a wider intermediate type and define what happens beyond its limits.

`FromStr` does not tie the lifetime of its output to the input text. Use an ordinary function with an explicit input lifetime when the parsed value should retain a borrowed field.

## Implement FromStr for a version number
id: parse_version
summary: Parse a two-part version with FromStr and report which field failed.
difficulty: medium
minutes: 20
concepts: FromStr, TryFrom, Result, parsing

Implement `FromStr` for `Version(major, minor)`. Accept exactly two nonempty fields separated by one period. Check that shape first. Then parse each field as ASCII decimal digits fitting in `u8`. Leading zeros are allowed. Reject signs and whitespace. Report the first invalid field, starting on the left.

`"02.010"` gives `Version(2, 10)`. `"2."` and `"x.1.2"` give `Shape`. `"+1.0"` gives `Major`. `"1.256"` gives `Minor`. The grader prints a normalized version or the error name.

### Hints
- Use split_once and reject empty fields and extra periods before parsing.
- Rust accepts a leading plus in an unsigned parse. Check bytes with is_ascii_digit before parsing.

### Starter
```rust
use std::str::FromStr;

struct Version(u8, u8);
#[derive(Debug)]
enum Error { Shape, Major, Minor }

impl FromStr for Version {
    type Err = Error;

    fn from_str(s: &str) -> Result<Self, Self::Err> {
        Err(Error::Shape)
    }
}
```

### Solution
```rust
use std::str::FromStr;

struct Version(u8, u8);
#[derive(Debug)]
enum Error { Shape, Major, Minor }

impl FromStr for Version {
    type Err = Error;

    fn from_str(s: &str) -> Result<Self, Self::Err> {
        fn field(s: &str) -> Option<u8> {
            if !s.bytes().all(|b| b.is_ascii_digit()) { return None; }
            s.parse().ok()
        }
        let (a, b) = s.split_once('.').ok_or(Error::Shape)?;
        if a.is_empty() || b.is_empty() || b.contains('.') {
            return Err(Error::Shape);
        }
        Ok(Self(field(a).ok_or(Error::Major)?, field(b).ok_or(Error::Minor)?))
    }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(text):
    parts = text.split('.')
    if len(parts) != 2 or not all(parts):
        return 'Shape'
    for p, error in zip(parts, ['Major', 'Minor']):
        if not p.isascii() or not p.isdigit() or int(p) > 255:
            return error
    return '.'.join(str(int(p)) for p in parts)


def cases():
    return [{'text': x} for x in ["02.010", "255.0", "0.255", "2.", ".3", "1", "x.1.2", "+1.0",
        "1.256", " 1.2", "1. 2", "1.-3", "١.2", "256.x", "a.", "1.1."]]


def build():
    return Problem(slug="parse_version", title="Implement FromStr for a version number", difficulty="medium",
                   summary="FromStr, TryFrom, Result, parsing", params=['text'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let text: String = gym_io::arg(args, 0);
        gym_io::timed(move || match text.parse::<Version>() {
            Ok(Version(a, b)) => format!("{a}.{b}"),
            Err(err) => format!("{err:?}"),
        })
    }));
}
```

### Editorial
A helper returns `Option<u8>` because the caller, which knows the field position, chooses the error. Converting a failed parse with `.ok()` intentionally discards its details here. The next example preserves them.

```rust
use std::str::FromStr;

struct Version(u8, u8);
#[derive(Debug)]
enum Error { Shape, Major, Minor }

impl FromStr for Version {
    type Err = Error;

    fn from_str(s: &str) -> Result<Self, Self::Err> {
        fn field(s: &str) -> Option<u8> {
            if !s.bytes().all(|b| b.is_ascii_digit()) { return None; }
            s.parse().ok()
        }
        let (a, b) = s.split_once('.').ok_or(Error::Shape)?;
        if a.is_empty() || b.is_empty() || b.contains('.') {
            return Err(Error::Shape);
        }
        Ok(Self(field(a).ok_or(Error::Major)?, field(b).ok_or(Error::Minor)?))
    }
}
```

## Keep a chain of errors
id: error_source
minutes: 10
summary: Keep the original error as data while attaching the position where it occurred.
concepts: std::error::Error, Display, source, dyn, map_err

The message "invalid digit found in string" says what went wrong but not where. "Line 2 is bad" says where but not what. A good error type keeps both: its own message and the error that caused it.

```rust
use std::{error::Error, fmt, num::ParseIntError};

#[derive(Debug)]
struct BadLine {
    line: usize,
    cause: ParseIntError,
}

impl fmt::Display for BadLine {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "invalid integer on line {}", self.line)
    }
}

impl Error for BadLine {
    fn source(&self) -> Option<&(dyn Error + 'static)> {
        Some(&self.cause)
    }
}

fn numbers(input: &str) -> Result<Vec<i32>, BadLine> {
    input.lines().enumerate().map(|(i, line)| {
        line.parse().map_err(|cause| BadLine { line: i + 1, cause })
    }).collect()
}

fn main() {
    let e = numbers("42\nx\n7").unwrap_err();
    assert_eq!(e.line, 2);
    assert_eq!(e.to_string(), "invalid integer on line 2");
    let cause = e.source().unwrap();
    assert!(cause.is::<ParseIntError>());
    println!("{e}: {cause}");
}
```

The parser knows why a number failed. The loop knows which line was being read. The closure in `map_err` has access to both. It constructs a `BadLine` only when parsing fails.

`Debug` supports diagnostics during development. `Display` gives a short message. `source` lets a caller inspect the underlying cause without parsing that message. The outer message omits the cause so a reporter walking the chain can print each level once.

The `'static` bound here applies to the underlying error type. The returned reference still borrows `self`. A library caller can inspect `BadLine.line` directly, while an application that simply reports many different failures can use `Result<(), Box<dyn Error>>` and propagate them with `?`.

## Report a setting error with its cause
id: error_chain
summary: Implement Display and Error for an error enum, keep the parse error as its source and walk a chain of sources.
difficulty: medium
minutes: 22
concepts: std::error::Error, source, Display, enum errors, map_err, dyn Error

A service reads its settings from `key=value` lines. Finish the error type and two functions.

- `Display` for `ConfigError` writes `missing key KEY` or `invalid value for KEY`. It does not include the cause.
- `source()` returns the stored `ParseIntError` for `Invalid` and `None` for `Missing`.
- `number(text, key)` finds the first line whose key equals `key` and parses its value as `u16`. Trim spaces around the key and the value. Ignore lines without `=`. Return `Missing` if no line has the key and `Invalid` with the parse error if the value is not a `u16`.
- `chain(error)` returns the message of the error, then of its source, then of that error's source, until there is none.

For the text `port = 80a` and the key `port`, `chain` returns `invalid value for port` followed by `invalid digit found in string`. The grader also passes `chain` an error type of its own with several levels.

### Hints
- In fmt, match on self and use write! in each arm. The pattern ConfigError::Invalid { key, .. } ignores the cause.
- map_err receives the ParseIntError. Move it into the Invalid variant together with the key.
- In chain, keep an Option<&dyn Error> and replace it with cause.source() in a while let loop.

### Starter
```rust
use std::error::Error;
use std::fmt;
use std::num::ParseIntError;

#[derive(Debug)]
enum ConfigError {
    Missing(String),
    Invalid { key: String, cause: ParseIntError },
}

impl fmt::Display for ConfigError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "error")
    }
}

impl Error for ConfigError {}

fn number(text: &str, key: &str) -> Result<u16, ConfigError> {
    Err(ConfigError::Missing(key.to_string()))
}

fn chain(error: &dyn Error) -> Vec<String> {
    vec![error.to_string()]
}
```

### Solution
```rust
use std::error::Error;
use std::fmt;
use std::num::ParseIntError;

#[derive(Debug)]
enum ConfigError {
    Missing(String),
    Invalid { key: String, cause: ParseIntError },
}

impl fmt::Display for ConfigError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            ConfigError::Missing(key) => write!(f, "missing key {key}"),
            ConfigError::Invalid { key, .. } => write!(f, "invalid value for {key}"),
        }
    }
}

impl Error for ConfigError {
    fn source(&self) -> Option<&(dyn Error + 'static)> {
        match self {
            ConfigError::Missing(_) => None,
            ConfigError::Invalid { cause, .. } => Some(cause),
        }
    }
}

fn number(text: &str, key: &str) -> Result<u16, ConfigError> {
    let value = text
        .lines()
        .filter_map(|line| line.split_once('='))
        .find(|(name, _)| name.trim() == key)
        .map(|(_, value)| value.trim())
        .ok_or_else(|| ConfigError::Missing(key.to_string()))?;
    value.parse().map_err(|cause| ConfigError::Invalid { key: key.to_string(), cause })
}

fn chain(error: &dyn Error) -> Vec<String> {
    let mut messages = vec![error.to_string()];
    let mut current = error.source();
    while let Some(cause) = current {
        messages.push(cause.to_string());
        current = cause.source();
    }
    messages
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def parse_u16(value):
    if value == "":
        return "cannot parse integer from empty string"
    digits = value[1:] if value[0] == "+" else value
    if not digits or any(c not in "0123456789" for c in digits):
        return "invalid digit found in string"
    return int(digits) if int(digits) <= 65535 else "number too large to fit in target type"


def reference(text, key):
    deep = ["request failed", "config unreadable", "disk offline"]
    for line in text.split("\n"):
        name, sep, value = line.partition("=")
        if sep and name.strip(" ") == key:
            parsed = parse_u16(value.strip(" "))
            if isinstance(parsed, int):
                return [True, [str(parsed)], False, deep]
            return [False, ["invalid value for " + key, parsed], True, deep]
    return [False, ["missing key " + key], False, deep]


def cases():
    rows = [
        ("port = 80a", "port"),
        ("host=example\nport=8080\n", "port"),
        ("host=example", "port"),
        ("", "port"),
        ("port=", "port"),
        ("port=70000", "port"),
        ("port=-1", "port"),
        ("port=65535\nport=1", "port"),
        ("no equals here\n  retries  =  3  \nretries=9", "retries"),
        ("a=1=2\nb==7", "a"),
        ("a=1=2\nb==7", "b"),
        ("Port=1\nport =0", "port"),
        ("=5\nx=6", ""),
        ("limit=+12", "limit"),
        ("limit=1 2", "limit"),
        ("\n".join("k%d=%d" % (i, i * 3) for i in range(4000)) + "\nlast=x", "k3999"),
        ("\n".join("k%d=%d" % (i, i * 3) for i in range(4000)) + "\nlast=x", "last"),
    ]
    return [{"text": t, "key": k} for t, k in rows]


def build():
    return Problem(slug="error_chain", title="Report a setting error with its cause", difficulty="medium",
                   summary="std::error::Error, source, Display, enum errors, map_err, dyn Error", params=["text", "key"],
                   reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

mod support {
    #[derive(Debug)]
    pub struct Layer(pub &'static str, pub Option<Box<Layer>>);

    impl std::fmt::Display for Layer {
        fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
            f.write_str(self.0)
        }
    }

    impl std::error::Error for Layer {
        fn source(&self) -> Option<&(dyn std::error::Error + 'static)> {
            match &self.1 {
                Some(inner) => Some(&**inner),
                None => None,
            }
        }
    }
}

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let text: String = gym_io::arg(args, 0);
        let key: String = gym_io::arg(args, 1);
        gym_io::timed(move || {
            let layers = support::Layer("request failed", Some(Box::new(support::Layer(
                "config unreadable", Some(Box::new(support::Layer("disk offline", None)))))));
            let deep = chain(&layers);
            match number(&text, &key) {
                Ok(value) => (true, vec![value.to_string()], false, deep),
                Err(error) => {
                    let typed = std::error::Error::source(&error)
                        .map_or(false, |cause| cause.is::<std::num::ParseIntError>());
                    (false, chain(&error), typed, deep)
                }
            }
        })
    }));
}
```

### Editorial
The enum separates two failures a caller may want to treat differently. A missing key might fall back to a default. A value that is present and wrong should stop the program. `Invalid` stores the original `ParseIntError` as data, and `source` hands it out. The `Display` text stays short and leaves the cause out, so a reporter that prints every level shows each message once.

`number` is one iterator chain. `filter_map` with `split_once` drops lines without an equals sign and splits the others at the first one, so `a=1=2` has the value `1=2`. `find` stops at the first matching key. `ok_or_else` builds the `Missing` error only when it is needed, and `?` returns it. The closure passed to `map_err` receives the parse error by value and moves it into the variant.

`chain` takes `&dyn Error`, so it works for any error type, including the grader's. `Some(cause)` in `source` compiles because `&ParseIntError` converts to `&(dyn Error + 'static)` on its own.

In an application you would print this chain at the top level, one cause per line. Libraries such as `anyhow` do exactly this walk for you. They rely on error types that implement `source` the way this one does.

```rust
use std::error::Error;
use std::fmt;
use std::num::ParseIntError;

#[derive(Debug)]
enum ConfigError {
    Missing(String),
    Invalid { key: String, cause: ParseIntError },
}

impl fmt::Display for ConfigError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            ConfigError::Missing(key) => write!(f, "missing key {key}"),
            ConfigError::Invalid { key, .. } => write!(f, "invalid value for {key}"),
        }
    }
}

impl Error for ConfigError {
    fn source(&self) -> Option<&(dyn Error + 'static)> {
        match self {
            ConfigError::Missing(_) => None,
            ConfigError::Invalid { cause, .. } => Some(cause),
        }
    }
}

fn number(text: &str, key: &str) -> Result<u16, ConfigError> {
    let value = text
        .lines()
        .filter_map(|line| line.split_once('='))
        .find(|(name, _)| name.trim() == key)
        .map(|(_, value)| value.trim())
        .ok_or_else(|| ConfigError::Missing(key.to_string()))?;
    value.parse().map_err(|cause| ConfigError::Invalid { key: key.to_string(), cause })
}

fn chain(error: &dyn Error) -> Vec<String> {
    let mut messages = vec![error.to_string()];
    let mut current = error.source();
    while let Some(cause) = current {
        messages.push(cause.to_string());
        current = cause.source();
    }
    messages
}
```

# 15 · Const generics and state in types
Use the type system to enforce array dimensions and restrict which methods are available at each stage.

## Make dimensions part of the signature
id: array_sizes
minutes: 11
summary: Use const parameters to preserve the length of an array across a generic function.
concepts: const generics, arrays, std::array::from_fn, generic types

Pairing three names with two scores is a bug. With slices you find it at run time, if a test happens to reach it. With arrays whose length is a generic parameter, the mismatched call does not compile.

```rust
fn pairs<T, U, const N: usize>(a: [T; N], b: [U; N]) -> [(T, U); N] {
    let mut iter = a.into_iter().zip(b);
    std::array::from_fn(|_| iter.next().unwrap())
}

fn main() {
    let entries = pairs([String::from("a"), String::from("b")], [7, 9]);
    assert_eq!(entries[1], ("b".to_owned(), 9));
    let empty: [(i32, bool); 0] = pairs([], []);
    assert!(empty.is_empty());

    let labels: [String; 3] = std::array::from_fn(|i| format!("x{i}"));
    assert_eq!(labels, ["x0", "x1", "x2"]);
}
```

The parameters `T` and `U` stand for types. `const N: usize` stands for a value known at compile time. Both parameters use the same `N`. Try changing the right input to `[7]`. Rust rejects the call before the function runs.

`zip` normally ends when the shorter iterator ends. Here both inputs contain exactly N items. `from_fn` calls its closure once per index in ascending order, so all N calls to `next` succeed. For length zero the closure is never called. This is the reason the `unwrap` is justified.

The inputs move into the iterators. The output owns the original strings without cloning. To create several independent empty strings use `std::array::from_fn(|_| String::new())` with a length supplied by the expected array type.

## Rotate a fixed array without cloning
id: rotate_array
summary: Rotate a fixed-size array of any length without copying or cloning its elements.
difficulty: hard
minutes: 20
concepts: const generics, moves, arrays, rotation

Implement `rotate` for any element type and any array length, including zero. Move the first `amount` items to the end, wrapping the amount by the array length. Preserve the array type. Avoid `Copy`, `Clone` and heap allocation. The grader instantiates several lengths and a type that implements neither copying nor cloning.

Rotating `["a","b","c"]` left by 4 gives `["b","c","a"]`. Rotating an empty array by 3 returns an empty array.

### Hints
- Array methods include the methods of slices. Look at rotate_left.
- A rotation by more than the slice length panics. Guard zero length before computing the remainder.

### Starter
```rust
fn rotate<T, const N: usize>(mut xs: [T; N], amount: usize) -> [T; N] {
    xs
}
```

### Solution
```rust
fn rotate<T, const N: usize>(mut xs: [T; N], amount: usize) -> [T; N] {
    if N != 0 {
        xs.rotate_left(amount % N);
    }
    xs
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(xs, amount):
    n = amount % len(xs) if xs else 0
    return xs[n:] + xs[:n]


def cases():
    return [dict(zip(['xs', 'amount'], row)) for row in [([], 3), (["x"], 400), (["a","b","c"], 4), (["1","2","3"], 0),
        (["a","b","c"], 3), (["a","b","c","d","e"], 12)]]


def build():
    return Problem(slug="rotate_array", title="Rotate a fixed array without cloning", difficulty="hard",
                   summary="const generics, moves, arrays, rotation", params=['xs', 'amount'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let xs: Vec<String> = gym_io::arg(args, 0);
        let amount: usize = gym_io::arg(args, 1);
        gym_io::timed(move || {
            struct Token(String);
            fn run<const N: usize>(xs: Vec<String>, amount: usize) -> Vec<String> {
                let array: [String; N] = xs.try_into().unwrap();
                rotate(array.map(Token), amount).into_iter().map(|t| t.0).collect()
            }
            match xs.len() {
                0 => run::<0>(xs, amount),
                1 => run::<1>(xs, amount),
                3 => run::<3>(xs, amount),
                5 => run::<5>(xs, amount),
                _ => unreachable!(),
            }
        })
    }));
}
```

### Editorial
Rotation rearranges values inside the same array. The slice method works on any T, and the input parameter owns the array, so mutating it requires no extra trait bounds. The empty case skips the division.

```rust
fn rotate<T, const N: usize>(mut xs: [T; N], amount: usize) -> [T; N] {
    if N != 0 {
        xs.rotate_left(amount % N);
    }
    xs
}
```

## Make an invalid method call a compile error
id: typed_state
minutes: 10
summary: Consume a value when its state changes and expose operations only on the type that supports them.
concepts: typestate, generics, ownership, impl

A letter must be signed before it is rendered. You can enforce that with a flag and a run-time error. Or you can arrange the types so that an unsigned letter has no `render` method at all.

```rust
struct Draft;
struct Signed { author: String }
struct Letter<S> { body: String, state: S }

impl Letter<Draft> {
    fn new(body: String) -> Self {
        Self { body, state: Draft }
    }

    fn sign(self, author: String) -> Letter<Signed> {
        Letter { body: self.body, state: Signed { author } }
    }
}

impl<S> Letter<S> {
    fn len(&self) -> usize { self.body.len() }
}

impl Letter<Signed> {
    fn render(&self) -> String {
        format!("{}\n— {}", self.body, self.state.author)
    }
}

fn main() {
    let draft = Letter::new("Hello".into());
    assert_eq!(draft.len(), 5);
    let signed = draft.sign("Sam".into());
    assert_eq!(signed.render(), "Hello\n— Sam");
}
```

`Letter<Draft>` and `Letter<Signed>` are different types. The empty struct `Draft` needs no data. The signed state contains a real name, so `render` can access it without unwrapping an optional field.

Try `draft.render()` before signing. E0599 says that no such method exists for that type. Try `draft.len()` after signing. E0382 says that signing already moved the draft. These are different diagnostics with different fixes.

This technique is called typestate. It works well when the order of operations is fixed in the program. If a file contains a mixture of drafts and signed letters, an enum and a runtime `match` may be a better fit. A signature here records a name only. If an empty name is invalid, the transition must validate it too.

# 16 · Declarative macros and testing
Read macro patterns, expand repetitions and test that an expression is evaluated exactly once.

## Read a macro_rules definition
id: macro_syntax
minutes: 10
summary: Match expressions as syntax and expand them into an ordinary Rust block.
concepts: macro_rules, metavariables, repetition, hygiene

`vec![1, 2, 3]` accepts any number of arguments, which no Rust function can. A macro can, because it receives source code instead of values and writes new code in its place. Here is a small one of your own.

```rust
macro_rules! strings {
    ($($item:expr),* $(,)?) => {{
        let mut out: Vec<String> = Vec::new();
        $(out.push(($item).to_string());)*
        out
    }};
}

fn main() {
    let out = 10;
    let labels = strings![out + 1, true, "end",];
    assert_eq!(labels, ["11", "true", "end"]);
    assert_eq!(out, 10);
}
```

`macro_rules!` defines a macro by matching tokens. The outer parentheses on the left delimit one pattern. `$item:expr` captures one expression. `$(...),*` repeats it zero or more times separated by commas. `$(,)?` accepts one optional trailing comma. The names after `$` in this example belong to the macro language.

On the right, the outer braces delimit the expansion. The inner braces produce a scope and make the expansion a single expression. The repetition generates one `push` per captured expression. Each call to `to_string` is checked separately, so the three arguments need not have the same type.

The temporary `out` inside the expansion is distinct from the caller's `out`. This is an example of macro hygiene. The caller's `out + 1` still evaluates to 11. If the inputs all share one type and the number of arguments is fixed, an ordinary function is often easier to read and test.

## Test evaluation order and short-circuiting
id: macro_tests
minutes: 9
summary: Use a side effect in a test to detect duplicate evaluation in a macro expansion.
concepts: macros, cfg(test), assertions, side effects

A macro pastes its argument wherever the expansion mentions it. Mention it twice and the argument runs twice. With `1 + 2` nobody notices. With a call that charges a credit card, somebody does. A test with a side effect catches the bug.

```rust
macro_rules! square {
    ($value:expr) => {{
        let once = $value;
        once * once
    }};
}

fn main() {
    assert_eq!(square!(1 + 2), 9);
}

#[cfg(test)]
mod tests {
    #[test]
    fn evaluates_once() {
        let mut calls = 0;
        let result = square!({ calls += 1; 4 });
        assert_eq!((result, calls), (16, 1));
    }
}
```

Replace the expansion body with `$value * $value`. The arithmetic check in `main` passes. Run `cargo test` and the call count becomes 2. The block that increments `calls` was inserted twice.

Binding a temporary works because this example multiplies integers, which are `Copy`. For a type whose multiplication consumes both operands, using the temporary twice can still be a move error. A macro expands before type checking. It cannot make an invalid move legal.

A second useful test puts a side effect in a branch that must stay unevaluated. The operators `&&` and `||` have this property. A call to a function taking two ordinary boolean arguments evaluates both arguments before the function starts.

## Write a short-circuiting all! macro
id: all_macro
summary: Write a declarative macro that stops evaluating boolean expressions at the first false value.
difficulty: hard
minutes: 20
concepts: macro_rules, repetition, boolean logic

Implement `all!` for zero or more comma-separated boolean expressions with an optional trailing comma. Evaluate each expression once in order and stop at the first false one. The empty invocation evaluates to true.

For `all!(true, false, true)` the grader expects false and observes calls 0 and 1 only. It also tries a single block expression and a variable number of arguments. The grader displays the result together with the indices evaluated.

### Hints
- The identity value for logical AND is true.
- Repeat an operator and its following expression together so the empty case has no dangling operator.

### Starter
```rust
macro_rules! all {
    ($($item:expr),* $(,)?) => { true };
}
```

### Solution
```rust
macro_rules! all {
    ($($item:expr),* $(,)?) => { true $(&& ($item))* };
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(xs):
    visited = []
    for i, x in enumerate(xs):
        visited.append(i)
        if not x:
            return [False, visited]
    return [True, visited]


def cases():
    return [{'xs': x} for x in [[], [True], [False], [True,False,True], [False,True,True],
        [True,True,True], [True,True,True,False,True]]]


def build():
    return Problem(slug="all_macro", title="Write a short-circuiting all! macro", difficulty="hard",
                   summary="macro_rules, repetition, boolean logic", params=['xs'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let xs: Vec<bool> = gym_io::arg(args, 0);
        gym_io::timed(move || {
            let mut visited: Vec<usize> = vec![];
            let mut get = |i: usize| { visited.push(i); xs[i] };
            let result = match xs.len() {
                0 => all!(),
                1 => all!({ get(0) }),
                3 => all!(get(0), get(1), get(2),),
                5 => all!(get(0), get(1), get(2), get(3), get(4)),
                _ => unreachable!(),
            };
            (result, visited)
        })
    }));
}
```

### Editorial
For three arguments the expansion is `true && (a) && (b) && (c)`. Rust's own short-circuit rule prevents later evaluations. An empty repetition leaves just `true`. Each captured expression appears once.

```rust
macro_rules! all {
    ($($item:expr),* $(,)?) => { true $(&& ($item))* };
}
```

# 17 · Binary I/O and byte order
Read and write fixed-width integers, seek inside a buffer and distinguish end of input from a truncated record.

## Read a binary header with Cursor
id: byte_order
minutes: 10
summary: Use explicit byte order for binary data and read_exact for a fixed-size field.
concepts: std::io, Cursor, Seek, Read, endianness

The number 3 stored in two bytes is `00 03` in some formats and `03 00` in others. Read it with the wrong order and you get 768. Binary formats also make you write a length before you know it, and that is where seeking helps.

```rust
use std::io::{self, Cursor, Read, Seek, SeekFrom, Write};

fn main() -> io::Result<()> {
    let mut file = Cursor::new(Vec::new());
    file.write_all(b"RS")?;
    file.write_all(&0u16.to_be_bytes())?;
    file.write_all(b"cat")?;

    file.seek(SeekFrom::Start(2))?;
    file.write_all(&3u16.to_be_bytes())?;
    assert_eq!(file.position(), 4);
    assert_eq!(file.get_ref(), b"RS\x00\x03cat");

    file.seek(SeekFrom::Start(2))?;
    let mut bytes = [0; 2];
    file.read_exact(&mut bytes)?;
    assert_eq!(u16::from_be_bytes(bytes), 3);
    assert_eq!(u16::from_le_bytes(bytes), 768);

    let mut payload = [0; 3];
    file.read_exact(&mut payload)?;
    assert_eq!(&payload, b"cat");
    Ok(())
}
```

A `Cursor<Vec<u8>>` stores bytes and a position. Its `Read`, `Write` and `Seek` implementations let us exercise file operations in memory. Start with a two-byte tag and leave a two-byte placeholder for the length. After writing the payload, seek back and overwrite just the length.

| Offset | Bytes in hex | Meaning |
|---|---|---|
| 0..2 | 52 53 | ASCII letters R and S |
| 2..4 | 00 03 | Length, most significant byte first |
| 4..7 | 63 61 74 | Payload |

Reading `00 03` in big-endian order gives `0 × 256 + 3`. Little-endian gives `0 + 3 × 256`. Use the format's specified order even when your machine uses the other one.

`write_all` keeps writing until all bytes have been accepted or an error occurs. `read_exact` fills the supplied buffer or reports failure. Use `get_ref` to inspect the storage without moving the cursor, or `into_inner` to take ownership when finished.

## Short reads and the end of a stream
id: read_records
minutes: 10
summary: Separate a clean end between records from a short read inside a record.
concepts: Read, ErrorKind, UnexpectedEof, BufReader

Ask a socket for 4,096 bytes and you may get ten. That is a success. Getting zero can mean the stream ended cleanly, or that a record was cut off in the middle. A record reader has to tell those cases apart.

```rust
use std::io::{self, Read, BufReader, ErrorKind};

fn byte<R: Read>(input: &mut R) -> io::Result<Option<u8>> {
    let mut b = [0; 1];
    loop {
        match input.read(&mut b) {
            Ok(0) => return Ok(None),
            Ok(_) => return Ok(Some(b[0])),
            Err(e) if e.kind() == ErrorKind::Interrupted => continue,
            Err(e) => return Err(e),
        }
    }
}

fn main() -> io::Result<()> {
    let mut r = BufReader::with_capacity(2, &b"abc"[..]);
    assert_eq!(byte(&mut r)?, Some(b'a'));
    let mut pair = [0; 2];
    r.read_exact(&mut pair)?;
    assert_eq!(&pair, b"bc");
    assert_eq!(byte(&mut r)?, None);

    let mut short = &b"x"[..];
    let err = short.read_exact(&mut pair).unwrap_err();
    assert_eq!(err.kind(), ErrorKind::UnexpectedEof);
    Ok(())
}
```

A request for 4,096 bytes can succeed with just ten. Process only the first `n` bytes returned by `read`. A successful short read is not by itself evidence that the next read will be empty. When a nonempty buffer receives zero bytes, this reader treats it as the end of input.

The one-byte helper has three outcomes. `Ok(Some(b))` starts a record. `Ok(None)` ends the loop between records. `Err(e)` carries an actual read failure. The `Interrupted` case retries because no result was delivered. Once the first byte has arrived, use `read_exact` for the rest of a fixed-size record. It retries interrupted reads internally.

After a failed `read_exact`, do not interpret the partially filled buffer. A reader may already have consumed some input, so blindly retrying the entire record can lose alignment.

## Read length-prefixed UTF-8 records
id: decode_records
summary: Read length-prefixed UTF-8 records while handling short reads, size limits and truncated input.
difficulty: hard
minutes: 28
concepts: Read, read_exact, UTF-8, byte order

A record begins with a two-byte big-endian length followed by exactly that many bytes of UTF-8 text. Implement `decode` for any `Read`. An empty stream returns an empty list, and a zero-length record returns an empty string. Read until EOF between records.

Report the first error. A partial header or payload gives `"short"`. A length over 1024 gives `"large"` before reading its payload. A complete invalid UTF-8 payload gives `"utf8"`. Return `"io"` for other I/O errors and retry interrupted reads. The grader supplies the helper `first` in your starter. The bytes `[0, 2, 195, 169, 0, 0]` give `["é", ""]`. The grader displays an error as a single string prefixed with `error:`.

### Hints
- After first returns a byte, read exactly one more byte and use u16::from_be_bytes.
- Check the size before allocating. String::from_utf8 takes ownership of a Vec<u8>.

### Starter
```rust
use std::io::{Read, ErrorKind};

fn first<R: Read>(r: &mut R) -> Result<Option<u8>, &'static str> {
    let mut b = [0];
    loop {
        match r.read(&mut b) {
            Ok(0) => return Ok(None),
            Ok(_) => return Ok(Some(b[0])),
            Err(e) if e.kind() == ErrorKind::Interrupted => continue,
            Err(_) => return Err("io"),
        }
    }
}

fn decode<R: Read>(mut r: R) -> Result<Vec<String>, &'static str> {
    Ok(Vec::new())
}
```

### Solution
```rust
use std::io::{Read, ErrorKind};

fn first<R: Read>(r: &mut R) -> Result<Option<u8>, &'static str> {
    let mut b = [0];
    loop {
        match r.read(&mut b) {
            Ok(0) => return Ok(None),
            Ok(_) => return Ok(Some(b[0])),
            Err(e) if e.kind() == ErrorKind::Interrupted => continue,
            Err(_) => return Err("io"),
        }
    }
}

fn decode<R: Read>(mut r: R) -> Result<Vec<String>, &'static str> {
    let kind = |e: std::io::Error| {
        if e.kind() == ErrorKind::UnexpectedEof { "short" } else { "io" }
    };
    let mut out = Vec::new();
    while let Some(high) = first(&mut r)? {
        let mut low = [0];
        r.read_exact(&mut low).map_err(kind)?;
        let n = u16::from_be_bytes([high, low[0]]) as usize;
        if n > 1024 { return Err("large"); }
        let mut data = vec![0; n];
        r.read_exact(&mut data).map_err(kind)?;
        out.push(String::from_utf8(data).map_err(|_| "utf8")?);
    }
    Ok(out)
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(data):
    raw = bytes(data)
    out, pos = [], 0
    while pos < len(raw):
        if len(raw) - pos < 2:
            return ['error:short']
        n = int.from_bytes(raw[pos:pos+2], 'big')
        pos += 2
        if n > 1024:
            return ['error:large']
        if pos+n > len(raw):
            return ['error:short']
        try:
            out.append(raw[pos:pos+n].decode())
        except UnicodeDecodeError:
            return ['error:utf8']
        pos += n
    return out


def cases():
    return [{'data': x} for x in [[], [0,0], [0], [1,0,1], [0,2,195,169,0,0], [0,1,255],
        [0,2,255], [0,1,65,0], [4,1], [4,0]+[65]*1024, [0,1,255,255,255],
        [0,3,97,98,99,0,1,120], [0,3,230,157,177]]]


def build():
    return Problem(slug="decode_records", title="Read length-prefixed UTF-8 records", difficulty="hard",
                   summary="Read, read_exact, UTF-8, byte order", params=['data'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let data: Vec<u8> = gym_io::arg(args, 0);
        gym_io::timed(move || {
            struct Short<'a>(&'a [u8], bool);
            impl std::io::Read for Short<'_> {
                fn read(&mut self, buf: &mut [u8]) -> std::io::Result<usize> {
                    self.1 = !self.1;
                    if self.1 { return Err(std::io::ErrorKind::Interrupted.into()); }
                    let n = buf.len().min(1);
                    std::io::Read::read(&mut self.0, &mut buf[..n])
                }
            }
            decode(Short(&data, false)).unwrap_or_else(|e| vec![format!("error:{e}")])
        })
    }));
}
```

### Editorial
A one-byte read decides whether another header exists. Once it does, EOF means truncation. The size limit is enforced before allocation. `read_exact` works even when a reader supplies only one byte per successful call. UTF-8 validation happens after the full payload arrives.

```rust
use std::io::{Read, ErrorKind};

fn first<R: Read>(r: &mut R) -> Result<Option<u8>, &'static str> {
    let mut b = [0];
    loop {
        match r.read(&mut b) {
            Ok(0) => return Ok(None),
            Ok(_) => return Ok(Some(b[0])),
            Err(e) if e.kind() == ErrorKind::Interrupted => continue,
            Err(_) => return Err("io"),
        }
    }
}

fn decode<R: Read>(mut r: R) -> Result<Vec<String>, &'static str> {
    let kind = |e: std::io::Error| {
        if e.kind() == ErrorKind::UnexpectedEof { "short" } else { "io" }
    };
    let mut out = Vec::new();
    while let Some(high) = first(&mut r)? {
        let mut low = [0];
        r.read_exact(&mut low).map_err(kind)?;
        let n = u16::from_be_bytes([high, low[0]]) as usize;
        if n > 1024 { return Err("large"); }
        let mut data = vec![0; n];
        r.read_exact(&mut data).map_err(kind)?;
        out.push(String::from_utf8(data).map_err(|_| "utf8")?);
    }
    Ok(out)
}
```

# 18 · Time and child processes
Measure elapsed time, calculate deadlines and run a program with explicit arguments.

## Duration, Instant and SystemTime
id: rust_time
minutes: 10
summary: Represent intervals with Duration, measure elapsed time with Instant and use SystemTime for wall-clock timestamps.
concepts: std::time, Duration, Instant, SystemTime

"How long did that take?" and "What time is it?" sound alike and need different clocks. One clock never runs backward. The other does whenever someone, or a time server, corrects it.

```rust
use std::time::{Duration, Instant, UNIX_EPOCH};

fn main() {
    let budget = Duration::from_millis(1250);
    assert_eq!(budget.as_secs(), 1);
    assert_eq!(budget.subsec_millis(), 250);
    assert_eq!(budget.as_millis(), 1250);

    let start = Instant::now();
    let deadline = start.checked_add(budget).unwrap();
    let now = start + Duration::from_millis(900);
    assert_eq!(deadline.checked_duration_since(now),
               Some(Duration::from_millis(350)));
    assert_eq!(now.checked_duration_since(deadline), None);

    let before = UNIX_EPOCH - Duration::from_secs(3);
    let error = before.duration_since(UNIX_EPOCH).unwrap_err();
    assert_eq!(error.duration().as_secs(), 3);
}
```

A `Duration` is nonnegative. `as_secs` gives whole seconds, `subsec_millis` gives the millisecond part within a second, and `as_millis` returns the total whole milliseconds as `u128`. A 1,250 ms delay has a fractional component of 250 ms.

`Instant` is for elapsed time within a running program. There is no portable calendar date to extract from it. The example constructs a later instant by addition, which makes the assertion independent of scheduling. In real code, `start.elapsed()` measures how long the work took.

`SystemTime` can represent a date relative to the Unix epoch. The wall clock can move backward. Its `duration_since` therefore returns a `Result`. For a deadline stored as an `Instant`, use `checked_duration_since` if you need to distinguish a past instant from an exactly equal one. Use `saturating_duration_since` if both mean zero time left.

## Fit retry delays into a time budget
id: retry_delays
summary: Calculate capped retry delays that fit within a time budget using Duration.
difficulty: medium
minutes: 20
concepts: Duration, checked_sub, saturating_mul, min

Return the delays in whole milliseconds for up to `attempts` retries. Start at `min(initial, cap)`. Double each delay up to the cap. Include a delay only when it fits in the remaining budget. Stop on the first one that would exceed it. Exact fits count. Use `Duration` for the calculation.

For `initial = 3`, `cap = 10`, `budget = 29` and `attempts = 8` return `[3, 6, 10, 10]`. Inputs are nonnegative, each millisecond argument fits in `u32` and there are at most 100 attempts. A zero delay still consumes one attempt.

### Hints
- Use a bounded for loop so a zero delay cannot make the loop infinite.
- Use checked_sub on the remaining Duration before appending a delay.

### Starter
```rust
use std::time::Duration;

fn solve(initial: u64, cap: u64, budget: u64, attempts: usize) -> Vec<u64> {
    Vec::new()
}
```

### Solution
```rust
use std::time::Duration;

fn solve(initial: u64, cap: u64, budget: u64, attempts: usize) -> Vec<u64> {
    let cap = Duration::from_millis(cap);
    let mut delay = Duration::from_millis(initial).min(cap);
    let mut left = Duration::from_millis(budget);
    let mut out = Vec::new();
    for _ in 0..attempts {
        match left.checked_sub(delay) {
            Some(rest) => left = rest,
            None => break,
        }
        out.push(delay.as_millis() as u64);
        delay = delay.saturating_mul(2).min(cap);
    }
    out
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(initial, cap, budget, attempts):
    out = []
    for _ in range(attempts):
        delay = min(initial, cap)
        if delay > budget:
            break
        out.append(delay)
        initial = 2 * delay
        budget -= delay
    return out


def cases():
    return [dict(zip(['initial', 'cap', 'budget', 'attempts'], row)) for row in [(3,10,29,8),(3,10,28,8),(8,5,10,9),(1,4,0,3),(0,5,1,4),
        (1,0,0,2),(1,100,9,0),(1,10,1,1),(2**31,2**32-1,2**32-1,3)]]


def build():
    return Problem(slug="retry_delays", title="Fit retry delays into a time budget", difficulty="medium",
                   summary="Duration, checked_sub, saturating_mul, min", params=['initial', 'cap', 'budget', 'attempts'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let initial: u64 = gym_io::arg(args, 0);
        let cap: u64 = gym_io::arg(args, 1);
        let budget: u64 = gym_io::arg(args, 2);
        let attempts: usize = gym_io::arg(args, 3);
        gym_io::timed(move || solve(initial, cap, budget, attempts))
    }));
}
```

### Editorial
The budget after each accepted delay is the previous remainder minus that delay. A failed subtraction ends the schedule. Converting the millisecond count to `u64` is safe because each delay is at most the given cap. No real sleeping is necessary.

```rust
use std::time::Duration;

fn solve(initial: u64, cap: u64, budget: u64, attempts: usize) -> Vec<u64> {
    let cap = Duration::from_millis(cap);
    let mut delay = Duration::from_millis(initial).min(cap);
    let mut left = Duration::from_millis(budget);
    let mut out = Vec::new();
    for _ in 0..attempts {
        match left.checked_sub(delay) {
            Some(rest) => left = rest,
            None => break,
        }
        out.push(delay.as_millis() as u64);
        delay = delay.saturating_mul(2).min(cap);
    }
    out
}
```

## Pass arguments to a child process
id: rust_process
minutes: 9
summary: Distinguish failure to start a process from an unsuccessful exit after it starts.
concepts: std::process, Command, ExitStatus, OsString, env

Programs often delegate work to other programs: a compiler, `git`, an image converter. The safe way to start one passes each argument as its own value and never builds a shell command line from text. So that it runs on any machine, this example starts a second copy of its own executable. The child branch exits before it can start another copy.

```rust
use std::{env, io, process::Command};

fn main() -> io::Result<()> {
    let mut args = env::args_os().skip(1);
    if args.next().as_deref() == Some(std::ffi::OsStr::new("--child")) {
        let value = args.next().unwrap();
        println!("{}", value.to_string_lossy());
        return Ok(());
    }

    let output = Command::new(env::current_exe()?)
        .arg("--child")
        .arg("two words")
        .output()?;
    assert!(output.status.success());
    assert_eq!(String::from_utf8(output.stdout).unwrap().trim_end(), "two words");
    assert!(output.stderr.is_empty());
    Ok(())
}
```

`Command::new` takes the executable path. Each `arg` supplies one argument. `"two words"` reaches the child as one value. Putting quote characters around it yourself would change the argument. No shell is needed here.

`output()?` waits for the program and captures stdout and stderr as separate byte vectors. The `?` handles an operating-system failure such as a missing executable. A child can run successfully from the operating system's perspective and still return exit code 1. Check `output.status.success()` before using the result.

Use `status` when the child should inherit the terminal and you only need the exit status. Use `spawn` for a `Child` handle when you need to do other work before calling `wait`. Capturing all output in memory is appropriate here because the child prints one short line.

# 19 · Network addresses and streams
Parse numeric endpoints and exchange messages using the same Read and Write traits as files.

## IPv4, IPv6 and SocketAddr
id: socket_addresses
minutes: 9
summary: Parse an endpoint as a typed value so formatting, comparison and port access work for either address family.
concepts: std::net, IpAddr, SocketAddr, FromStr

Is `[::1]:8080` the same endpoint as `[0:0:0:0:0:0:0:1]:8080`? As strings they differ. As addresses they are equal. Parse first, then compare.

```rust
use std::net::{IpAddr, Ipv6Addr, SocketAddr};

fn main() {
    let a: SocketAddr = "127.0.0.1:8080".parse().unwrap();
    let b: SocketAddr = "[0:0:0:0:0:0:0:1]:8080".parse().unwrap();
    assert!(a.ip().is_loopback());
    assert_eq!(b.ip(), IpAddr::V6(Ipv6Addr::LOCALHOST));
    assert_eq!(b.to_string(), "[::1]:8080");
    assert_eq!(a.port(), b.port());
    assert_ne!(a, b);
    assert!("localhost:8080".parse::<SocketAddr>().is_err());
    assert!("127.0.0.1:65536".parse::<SocketAddr>().is_err());
}
```

An `IpAddr` selects an IPv4 or IPv6 address. A `SocketAddr` adds a `u16` port. In endpoint text the brackets separate the IPv6 address from its port. Splitting on every colon would break `[::1]:8080`.

`parse::<SocketAddr>` checks numeric syntax locally. It does not resolve hostnames or open a connection. The trait `ToSocketAddrs` also accepts some hostname forms and may involve name resolution. A hostname can resolve to several addresses.

Two strings spelling the same IPv6 address can compare unequal as strings. Compare the parsed values first and use `Display` when converting them back to text. IPv4 and IPv6 loopback addresses remain distinct even when the ports match.

## Deduplicate numeric endpoints
id: endpoint_list
summary: Parse and deduplicate IPv4 and IPv6 socket addresses in input order.
difficulty: medium
minutes: 18
concepts: SocketAddr, HashSet, Result

Parse each entry with `SocketAddr::from_str`, without trimming. Keep the first occurrence of each distinct socket address in input order. Format each retained endpoint using its `Display` implementation. Return the zero-based index of the first invalid entry as `Err(index)`. No hostname lookup or network access is needed.

`["[::1]:8", "[0:0:0:0:0:0:0:1]:8", "[::1]:9"]` gives two strings, `"[::1]:8"` and `"[::1]:9"`. The grader displays a failed parse as a one-element list such as `["error 2"]`.

### Hints
- Use an explicitly typed SocketAddr binding so parse can infer its target.
- HashSet::insert returns true the first time. Store the formatted results in a separate vector.

### Starter
```rust
use std::net::SocketAddr;
use std::collections::HashSet;

fn solve(entries: &[String]) -> Result<Vec<String>, usize> {
    Ok(Vec::new())
}
```

### Solution
```rust
use std::net::SocketAddr;
use std::collections::HashSet;

fn solve(entries: &[String]) -> Result<Vec<String>, usize> {
    let mut seen = HashSet::new();
    let mut out = Vec::new();
    for (i, text) in entries.iter().enumerate() {
        let addr: SocketAddr = text.parse().map_err(|_| i)?;
        if seen.insert(addr) {
            out.push(addr.to_string());
        }
    }
    Ok(out)
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(entries):
    import ipaddress
    out = []
    for i, text in enumerate(entries):
        try:
            host, port = text.rsplit(':', 1)
            ip = ipaddress.ip_address(host.strip('[]'))
            if (ip.version == 6) != (host.startswith('[') and host.endswith(']')):
                raise ValueError
            if not port.isdigit() or int(port) > 65535:
                raise ValueError
        except ValueError:
            return [f'error {i}']
        s = f'[{ip}]:{int(port)}' if ip.version == 6 else f'{ip}:{int(port)}'
        if s not in out:
            out.append(s)
    return out


def cases():
    return [{'entries': x} for x in [[], ["[::1]:8","[0:0:0:0:0:0:0:1]:8","[::1]:9"],
        ["127.0.0.1:1","127.0.0.1:0","127.0.0.1:1"], ["localhost:8080"], ["[::1]:65535","[::1]:65536"],
        ["127.0.0.1:8","[::1]:8","bad","x"], [" 127.0.0.1:1"], ["::1:4"], ["[2001:db8::2]:17"]]]


def build():
    return Problem(slug="endpoint_list", title="Deduplicate numeric endpoints", difficulty="medium",
                   summary="SocketAddr, HashSet, Result", params=['entries'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let entries: Vec<String> = gym_io::arg(args, 0);
        gym_io::timed(move || solve(&entries).unwrap_or_else(|i| vec![format!("error {i}")]))
    }));
}
```

### Editorial
The set records equality of typed endpoints. The vector separately preserves first-seen order. Formatting happens only for newly inserted values. Failure returns immediately, so later input cannot change the reported index.

```rust
use std::net::SocketAddr;
use std::collections::HashSet;

fn solve(entries: &[String]) -> Result<Vec<String>, usize> {
    let mut seen = HashSet::new();
    let mut out = Vec::new();
    for (i, text) in entries.iter().enumerate() {
        let addr: SocketAddr = text.parse().map_err(|_| i)?;
        if seen.insert(addr) {
            out.push(addr.to_string());
        }
    }
    Ok(out)
}
```

## Where does a message end?
id: stream_protocol
minutes: 13
summary: Define a length prefix and test the same message functions on an in-memory stream.
concepts: TcpStream, Read, Write, framing, BufWriter

You send `hi` and then `bye` over TCP. The other side may read `hib` and then `ye`, or all five bytes at once. A byte stream has no message boundaries, so the protocol has to add them.

```rust
use std::io::{self, Read, Write, ErrorKind};

fn send(mut w: impl Write, data: &[u8]) -> io::Result<()> {
    let n = u8::try_from(data.len())
        .map_err(|_| io::Error::new(ErrorKind::InvalidInput, "over 255 bytes"))?;
    w.write_all(&[n])?;
    w.write_all(data)?;
    w.flush()
}

fn receive(mut r: impl Read) -> io::Result<Vec<u8>> {
    let mut n = [0];
    r.read_exact(&mut n)?;
    let mut data = vec![0; usize::from(n[0])];
    r.read_exact(&mut data)?;
    Ok(data)
}

fn loopback() -> io::Result<()> {
    use std::net::{Ipv4Addr, TcpListener, TcpStream};

    let listener = TcpListener::bind((Ipv4Addr::LOCALHOST, 0))?;
    let mut client = TcpStream::connect(listener.local_addr()?)?;
    let (mut server, peer) = listener.accept()?;
    assert!(peer.ip().is_loopback());

    send(&mut client, b"ping")?;
    assert_eq!(receive(&mut server)?, b"ping");
    send(&mut server, b"pong")?;
    assert_eq!(receive(&mut client)?, b"pong");
    println!("ping -> pong");
    Ok(())
}

fn main() -> io::Result<()> {
    if std::env::args().nth(1).as_deref() == Some("--loopback") {
        return loopback();
    }
    let mut wire = Vec::new();
    send(&mut wire, b"hi")?;
    send(&mut wire, b"bye")?;
    assert_eq!(wire, b"\x02hi\x03bye");
    let mut r = wire.as_slice();
    assert_eq!(receive(&mut r)?, b"hi");
    assert_eq!(receive(&mut r)?, b"bye");
    assert!(r.is_empty());
    assert!(send(&mut wire, &[0; 256]).is_err());
    Ok(())
}
```

A TCP stream carries ordered bytes. Two writes can arrive together, and one write can require several reads. The first byte in this format specifies the number of bytes to read next. Compared with chapter 17 this format deliberately uses a smaller, one-byte length.

Run the program without arguments first. It uses a vector as the writer and a byte slice as the reader. Passing `&mut r` lets the first call advance the slice used by the second. Insert `wire[3] = 4;` just before `let mut r` and the last read fails with `UnexpectedEof`.

**Try a real connection.** Run `cargo run -- --loopback` in a new project or `cargo run --example stream_protocol -- --loopback` in the course package. It prints `ping -> pong`. Both ends run on your own machine. Port zero asks the operating system to choose an available port. `local_addr` gives the client the address with that port filled in.

`TcpListener::accept` yields a connected `TcpStream` and the peer's address. Each stream implements both `Read` and `Write`. The client sends first, the server reads and replies, then the client reads. With both ends in one thread, trying to receive before the matching send would block the very thread that must write the bytes.

`flush` pushes buffered output toward the underlying writer. It does not confirm that the receiving program processed the message. For a request and response, flushing a `BufWriter` before waiting for a reply can prevent both sides from waiting on one another.

A UDP socket exposes individual datagrams. Its receive buffer must be large enough for one datagram. A byte-stream framing rule and a datagram boundary solve different problems.

## Decode frames that arrive in pieces
id: frame_buffer
summary: Keep leftover bytes between calls so that frames split across reads, or packed into one read, come out whole.
difficulty: medium
minutes: 22
concepts: framing, Vec<u8>, drain, partial input, state between calls

A socket delivers bytes in chunks that ignore message boundaries. Each frame on the wire is one length byte followed by that many payload bytes, as in the lesson. Implement a `Decoder` that is fed one chunk at a time.

- `feed(bytes)` appends the chunk to the bytes kept from earlier calls and returns every frame that is now complete, in order, without the length byte. Bytes of an incomplete frame stay in the decoder.
- `pending()` returns the number of bytes the decoder is holding.

Feeding `[2, 104]` returns no frame and leaves 2 bytes pending. Feeding `[105, 0, 1]` next returns the frames `[104, 105]` and `[]`, and leaves the single byte `1` pending, the length of a frame whose payload has not arrived.

One chunk can hold more than 100,000 short frames. Remove consumed bytes from the buffer once per call, not once per frame.

### Hints
- Append the chunk, then walk the buffer with an index that marks the start of the next frame.
- A frame is complete when start + 1 + length does not exceed the buffer length. buffer.get(start) returns None when not even the length byte has arrived.
- After the loop, drain(..start) removes everything that was consumed in one pass.

### Starter
```rust
struct Decoder {
    buffer: Vec<u8>,
}

impl Decoder {
    fn new() -> Self {
        Decoder { buffer: Vec::new() }
    }

    fn feed(&mut self, bytes: &[u8]) -> Vec<Vec<u8>> {
        Vec::new()
    }

    fn pending(&self) -> usize {
        0
    }
}
```

### Solution
```rust
struct Decoder {
    buffer: Vec<u8>,
}

impl Decoder {
    fn new() -> Self {
        Decoder { buffer: Vec::new() }
    }

    fn feed(&mut self, bytes: &[u8]) -> Vec<Vec<u8>> {
        self.buffer.extend_from_slice(bytes);
        let mut frames = Vec::new();
        let mut start = 0;
        while let Some(&length) = self.buffer.get(start) {
            let end = start + 1 + usize::from(length);
            if end > self.buffer.len() {
                break;
            }
            frames.push(self.buffer[start + 1..end].to_vec());
            start = end;
        }
        self.buffer.drain(..start);
        frames
    }

    fn pending(&self) -> usize {
        self.buffer.len()
    }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(chunks):
    buffer, produced, pending = [], [], []
    for chunk in chunks:
        buffer += chunk
        frames, start = [], 0
        while start < len(buffer) and start + 1 + buffer[start] <= len(buffer):
            frames.append(buffer[start + 1:start + 1 + buffer[start]])
            start += 1 + buffer[start]
        buffer = buffer[start:]
        produced.append(frames)
        pending.append(len(buffer))
    return [produced, pending]


def wire(payloads):
    out = []
    for payload in payloads:
        out += [len(payload)] + list(payload)
    return out


def cases():
    message = wire([b"hello", b"", b"frames", bytes(range(255)), b"x"])
    one_at_a_time = [[b] for b in message]
    burst = wire([bytes([i % 251] * (i % 4)) for i in range(120000)])
    rows = [
        [[2, 104], [105, 0, 1]],
        [],
        [[]],
        [[0], [0, 0], []],
        [message],
        one_at_a_time,
        [message[:3], message[3:9], message[9:200], message[200:]],
        [[255] + [7] * 254, [7], [3, 1, 2]],
        [[1], [9], [1], [8, 5]],
        [burst[:100000], burst[100000:]],
    ]
    return [{"chunks": chunks} for chunks in rows]


def build():
    return Problem(slug="frame_buffer", title="Decode frames that arrive in pieces", difficulty="medium",
                   summary="framing, Vec<u8>, drain, partial input, state between calls", params=["chunks"],
                   reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let chunks: Vec<Vec<u8>> = gym_io::arg(args, 0);
        gym_io::timed(move || {
            let mut decoder = Decoder::new();
            let mut produced = Vec::new();
            let mut pending = Vec::new();
            for chunk in &chunks {
                produced.push(decoder.feed(chunk));
                pending.push(decoder.pending());
            }
            (produced, pending)
        })
    }));
}
```

### Editorial
The lesson's `receive` could block until a whole frame had arrived. A decoder that is handed chunks cannot wait, so it must remember what it has seen. The state is one buffer of bytes that have arrived and do not yet form a complete frame.

`get(start)` covers the first way a frame can be incomplete: the length byte itself is missing. The comparison of `end` with the buffer length covers the second: the payload is cut short. In both cases the loop stops and the bytes from `start` on remain for the next call. A zero-length frame is complete as soon as its length byte arrives.

The single `drain(..start)` after the loop is what keeps `feed` linear. Removing each frame from the front as it is found moves the whole remaining buffer every time. For a chunk with 100,000 frames that is billions of byte moves. If profiling shows that even one move per call matters, a `VecDeque<u8>` or a read index that is reset when the buffer empties avoids it.

Real protocols add a maximum frame size. This format cannot ask for more than 255 bytes, but a four-byte length can ask for four gigabytes, and a decoder that believes it will try to buffer them.

```rust
struct Decoder {
    buffer: Vec<u8>,
}

impl Decoder {
    fn new() -> Self {
        Decoder { buffer: Vec::new() }
    }

    fn feed(&mut self, bytes: &[u8]) -> Vec<Vec<u8>> {
        self.buffer.extend_from_slice(bytes);
        let mut frames = Vec::new();
        let mut start = 0;
        while let Some(&length) = self.buffer.get(start) {
            let end = start + 1 + usize::from(length);
            if end > self.buffer.len() {
                break;
            }
            frames.push(self.buffer[start + 1..end].to_vec());
            start = end;
        }
        self.buffer.drain(..start);
        frames
    }

    fn pending(&self) -> usize {
        self.buffer.len()
    }
}
```

# 20 · Channels and atomic operations
Send results from several workers to one receiver, handle channel shutdown and count events across threads.

## Bounded channels and shutdown
id: rust_channels
minutes: 12
summary: A receiver can finish iterating after every sender has been dropped and all queued messages have been read.
concepts: mpsc, sync_channel, Send, thread::scope, drop

The parallel sums exercise in chapter 9 collected results by joining workers. What if the caller needs each result as soon as it arrives? A channel transfers ownership of a message from a sender to a receiver. `mpsc` means multiple producers, single consumer.

```rust
use std::{sync::mpsc, thread};

fn main() {
    let words = [String::from("São"), String::from("東京"), String::from("A")];
    let (tx, rx) = mpsc::sync_channel(1);
    let mut counts = [0; 3];

    thread::scope(|s| {
        for (i, word) in words.iter().enumerate() {
            let sender = tx.clone();
            s.spawn(move || {
                let len = word.chars().count();
                sender.send((i, len)).unwrap();
            });
        }
        drop(tx);
        for (i, n) in rx {
            counts[i] = n;
        }
    });
    assert_eq!(counts, [3, 2, 1]);
}
```

`move` takes a sender handle, the index and a borrowed `&String` into each closure. The scope guarantees the words live until all workers finish. Only the receiving thread writes to `counts`. Messages can arrive in any order, so each one carries its original position.

[`sync_channel(1)`](https://doc.rust-lang.org/std/sync/mpsc/fn.sync_channel.html) can hold one queued message. Another `send` waits for space if the queue is full. With capacity zero, sender and receiver meet for each transfer. The ordinary `channel()` has no fixed capacity, so a fast producer can get far ahead of a slow consumer.

**Trace two possible hangs.** Leaving `tx` alive keeps the loop waiting after the third message. Moving the loop outside the scope lets the queue fill while the scope waits for the blocked workers. Both problems follow from which operation waits for which other operation.

Here the receiver stays alive for every send. In a program where the consumer can quit early, handle `send` returning `Err` and stop producing work.

## Reassemble a batch from a channel
id: ordered_messages
summary: Reassemble indexed messages from a channel and detect duplicate or missing entries.
difficulty: hard
minutes: 23
concepts: Receiver, Option, Result, ownership

The receiver yields pairs of an index and an owned string. Collect exactly one string for each index in `0..n` and return the strings in index order. An empty string is a valid message.

Return `Err("range")` on the first out-of-range index or `Err("duplicate")` on the first repeated index, whichever arrives first. Continue checking even after all slots are filled. Only after the channel closes, return `Err("missing")` if any slot is empty.

For `n = 2`, messages `(1, "b"), (0, "")` give `Ok(["", "b"])`. One more message `(1, "c")` would make the batch invalid. The grader sends a finite batch and drops its sender.

### Hints
- Start with a Vec<Option<String>>. None marks an unfilled position.
- Use get_mut to check the index, then collect the options into Option<Vec<String>>.

### Starter
```rust
use std::sync::mpsc::Receiver;

fn solve(rx: Receiver<(usize, String)>, n: usize) -> Result<Vec<String>, &'static str> {
    todo!()
}
```

### Solution
```rust
use std::sync::mpsc::Receiver;

fn solve(rx: Receiver<(usize, String)>, n: usize) -> Result<Vec<String>, &'static str> {
    let mut slots = vec![None; n];
    for (i, text) in rx {
        let slot = slots.get_mut(i).ok_or("range")?;
        if slot.is_some() {
            return Err("duplicate");
        }
        *slot = Some(text);
    }
    slots.into_iter().collect::<Option<Vec<_>>>().ok_or("missing")
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(n, messages):
    slots = [None] * n
    for i, text in messages:
        if i >= n:
            return ['range']
        if slots[i] is not None:
            return ['duplicate']
        slots[i] = text
    return ['missing'] if None in slots else ['ok'] + slots


def cases():
    return [dict(zip(['n', 'messages'], row)) for row in [(0, []), (0, [(0,"x")]), (2, [(1,"b"),(0,"")]), (2, [(1,"b"),(0,""),(1,"c")]),
        (3, [(2,"z")]), (1, []), (1, [(0,""),(0,""),(1,"x")]), (4, [(3,"x"),(4,"y"),(3,"z")]),
        (3, [(2,"東京"),(0,"a"),(1,"b")]), (2, [(0,"a"),(1,"b"),(8,"x")])]]


def build():
    return Problem(slug="ordered_messages", title="Reassemble a batch from a channel", difficulty="hard",
                   summary="Receiver, Option, Result, ownership", params=['n', 'messages'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let n: usize = gym_io::arg(args, 0);
        let messages: Vec<(usize, String)> = gym_io::arg(args, 1);
        gym_io::timed(move || {
            let (tx, rx) = std::sync::mpsc::channel();
            for pair in messages { tx.send(pair).unwrap(); }
            drop(tx);
            match solve(rx, n) {
                Ok(mut values) => { values.insert(0, "ok".into()); values }
                Err(e) => vec![e.to_owned()],
            }
        })
    }));
}
```

### Editorial
The receiver owns every incoming string. Move each into its indexed slot and preserve the distinction between Some(empty string) and None. Collecting an iterator of options succeeds only if all positions are present. The final pass takes O(n) time and uses no string clones.

```rust
use std::sync::mpsc::Receiver;

fn solve(rx: Receiver<(usize, String)>, n: usize) -> Result<Vec<String>, &'static str> {
    let mut slots = vec![None; n];
    for (i, text) in rx {
        let slot = slots.get_mut(i).ok_or("range")?;
        if slot.is_some() {
            return Err("duplicate");
        }
        *slot = Some(text);
    }
    slots.into_iter().collect::<Option<Vec<_>>>().ok_or("missing")
}
```

## What does an atomic increment guarantee?
id: atomic_count
minutes: 11
summary: Use a single atomic read-modify-write operation when several threads update an independent counter.
concepts: AtomicUsize, Ordering, Relaxed, Sync, Mutex

Suppose each worker counts positive measurements. The caller needs only the total after the workers have finished. It can share a counter by reference because `AtomicUsize` implements `Sync`, the trait that permits sharing `&T` between threads.

```rust
use std::sync::atomic::{AtomicUsize, Ordering};
use std::thread;

fn main() {
    let values = [-1, 2, 0, 4, 7, 3, -8];
    let total = AtomicUsize::new(0);
    thread::scope(|s| {
        for chunk in values.chunks(3) {
            let counter = &total;
            s.spawn(move || {
                let local = chunk.iter().filter(|&&x| x > 0).count();
                counter.fetch_add(local, Ordering::Relaxed);
            });
        }
    });
    assert_eq!(total.load(Ordering::Relaxed), 4);
}
```

The three chunks contribute 1, 3 and 0. Each `fetch_add` reads the previous value and writes the sum as a single atomic operation. It returns the old value. Here we ignore that return value and do just one shared update per chunk.

Why not `load`, add locally, then `store`? Two workers could both read 0. One could write 1 and the other 3, losing the first contribution. Even the strongest memory ordering would still leave two separate operations.

[`Relaxed`](https://doc.rust-lang.org/std/sync/atomic/enum.Ordering.html) ensures atomic access to this counter. It gives no ordering guarantee for unrelated memory. The scope joins the workers before the final load. Reading the total inside the scope could give an intermediate count.

If the count and a list of matching positions must always agree, put both behind one `Mutex` and update them under the same guard. An atomic count alone cannot enforce that relationship.

## Hand out unique ids from several threads
id: id_source
summary: Allocate single ids and whole blocks with one atomic operation each, and track a maximum with fetch_max.
difficulty: medium
minutes: 20
concepts: AtomicU64, fetch_add, fetch_max, Ordering, &self, Range

Worker threads need ids that are never issued twice. A lock would work. One atomic integer is enough and never blocks. Implement these functions.

- `IdSource::next()` returns the next unused id. The first call returns the value given to `new`.
- `IdSource::reserve(count)` claims `count` consecutive ids in one step and returns them as a range. `reserve(0)` returns an empty range and claims nothing.
- `IdSource::issued_before()` returns the first id that has not been issued.
- `raise(peak, value)` stores `value` in `peak` if it is larger than the current content. It returns `true` when the peak went up.

All methods take `&self`, because the threads share one `IdSource` by reference. The grader starts up to 8 threads that call `next` and `reserve` at the same time. Afterwards every id from the first one up to `issued_before()` must have been issued exactly once.

### Hints
- fetch_add returns the value from before the addition. That previous value is exactly the id, or the start of the block, that now belongs to the caller.
- Never read the counter with load and write it back with store. Another thread can run between the two.
- fetch_max also returns the previous value. Compare it with the new value to learn whether the peak rose.

### Starter
```rust
use std::ops::Range;
use std::sync::atomic::{AtomicU64, Ordering};

struct IdSource {
    next: AtomicU64,
}

impl IdSource {
    fn new(first: u64) -> Self {
        IdSource { next: AtomicU64::new(first) }
    }

    fn next(&self) -> u64 {
        self.next.load(Ordering::Relaxed)
    }

    fn reserve(&self, count: u64) -> Range<u64> {
        0..0
    }

    fn issued_before(&self) -> u64 {
        self.next.load(Ordering::Relaxed)
    }
}

fn raise(peak: &AtomicU64, value: u64) -> bool {
    false
}
```

### Solution
```rust
use std::ops::Range;
use std::sync::atomic::{AtomicU64, Ordering};

struct IdSource {
    next: AtomicU64,
}

impl IdSource {
    fn new(first: u64) -> Self {
        IdSource { next: AtomicU64::new(first) }
    }

    fn next(&self) -> u64 {
        self.next.fetch_add(1, Ordering::Relaxed)
    }

    fn reserve(&self, count: u64) -> Range<u64> {
        let start = self.next.fetch_add(count, Ordering::Relaxed);
        start..start + count
    }

    fn issued_before(&self) -> u64 {
        self.next.load(Ordering::Relaxed)
    }
}

fn raise(peak: &AtomicU64, value: u64) -> bool {
    peak.fetch_max(value, Ordering::Relaxed) < value
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(first, threads, singles, block, values):
    total = threads * (singles + 2 * block)
    peak, rises = 0, []
    for value in values:
        rises.append(value > peak)
        peak = max(peak, value)
    return [True, first + total, rises, peak]


def cases():
    rows = [
        (0, 1, 3, 2, [5, 3, 9, 9, 10]),
        (100, 2, 1, 0, []),
        (7, 4, 0, 5, [0, 0, 1]),
        (1, 1, 0, 0, [4]),
        (10**12, 8, 20000, 3, [(i * 7919) % 100003 for i in range(4000)]),
        (5, 8, 5000, 1000, [2**62, 1, 2**63 - 1, 2**63 - 1]),
        (0, 3, 30000, 7, [3, 2, 1]),
    ]
    return [dict(zip(["first", "threads", "singles", "block", "values"], row)) for row in rows]


def build():
    return Problem(slug="id_source", title="Hand out unique ids from several threads", difficulty="medium",
                   summary="AtomicU64, fetch_add, fetch_max, Ordering, &self, Range",
                   params=["first", "threads", "singles", "block", "values"], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let first: u64 = gym_io::arg(args, 0);
        let threads: usize = gym_io::arg(args, 1);
        let singles: usize = gym_io::arg(args, 2);
        let block: u64 = gym_io::arg(args, 3);
        let values: Vec<u64> = gym_io::arg(args, 4);
        gym_io::timed(move || {
            let source = IdSource::new(first);
            let shared_peak = std::sync::atomic::AtomicU64::new(0);
            let mut ids: Vec<u64> = std::thread::scope(|scope| {
                let workers: Vec<_> = (0..threads)
                    .map(|worker| {
                        let (source, shared_peak, values) = (&source, &shared_peak, &values);
                        scope.spawn(move || {
                            let mut mine: Vec<u64> = source.reserve(block).collect();
                            for round in 0..singles {
                                mine.push(source.next());
                                if let Some(&value) = values.get(round * threads + worker) {
                                    raise(shared_peak, value);
                                }
                            }
                            mine.extend(source.reserve(block));
                            mine
                        })
                    })
                    .collect();
                workers.into_iter().flat_map(|worker| worker.join().unwrap()).collect()
            });
            ids.sort_unstable();
            let end = source.issued_before();
            let exact = ids.len() as u64 == end.wrapping_sub(first)
                && ids.iter().zip(first..).all(|(&id, want)| id == want)
                && source.reserve(0).is_empty()
                && source.issued_before() == end;

            let peak = std::sync::atomic::AtomicU64::new(0);
            let rises: Vec<bool> = values.iter().map(|&value| raise(&peak, value)).collect();
            for &value in &values {
                raise(&shared_peak, value);
            }
            let agreed = shared_peak.load(std::sync::atomic::Ordering::Relaxed)
                == peak.load(std::sync::atomic::Ordering::Relaxed);
            (exact && agreed, end, rises, peak.into_inner())
        })
    }));
}
```

### Editorial
`fetch_add` reads the old value and writes the sum as one indivisible step. Two threads that call it at the same moment still get different old values, because the processor orders the two updates. The value each thread reads is its id.

`reserve` uses the same step with a larger addend. A thread that needs 1,000 ids touches the shared counter once and then works from its private range. Batching like this is the standard way to make a shared counter cheap. The price is gaps in the sequence when a thread does not use its whole block.

`raise` cannot be written as "load, compare, store". Between the load and the store another thread may have stored a larger value, and the store would overwrite it with a smaller one. `fetch_max` does the comparison and the write together. Chapter 31 shows how to build such an operation yourself from `compare_exchange` when the standard library has no ready-made one.

`Ordering::Relaxed` is enough for all four functions. Each one works on a single atomic and nothing else in memory depends on the order in which the updates become visible. The grader reads the final counter only after joining the threads, and `join` already guarantees it sees their writes.

An `AtomicU64` wraps around on overflow instead of panicking. At a million ids per second that takes over 500,000 years, which is why 64-bit counters are used for this job and 32-bit ones are not.

```rust
use std::ops::Range;
use std::sync::atomic::{AtomicU64, Ordering};

struct IdSource {
    next: AtomicU64,
}

impl IdSource {
    fn new(first: u64) -> Self {
        IdSource { next: AtomicU64::new(first) }
    }

    fn next(&self) -> u64 {
        self.next.fetch_add(1, Ordering::Relaxed)
    }

    fn reserve(&self, count: u64) -> Range<u64> {
        let start = self.next.fetch_add(count, Ordering::Relaxed);
        start..start + count
    }

    fn issued_before(&self) -> u64 {
        self.next.load(Ordering::Relaxed)
    }
}

fn raise(peak: &AtomicU64, value: u64) -> bool {
    peak.fetch_max(value, Ordering::Relaxed) < value
}
```

# 21 · Futures and async Rust
Follow an async function through suspension and resumption, then implement and test a Future with the standard library.

## Calling an async function and polling its future
id: rust_await
minutes: 12
summary: Calling an async function builds a future. Its body starts when the future is polled.
concepts: async fn, await, Future, Pin, Context, Waker

A server with ten thousand open connections cannot afford ten thousand threads that mostly wait. Async Rust lets one thread run many tasks by pausing a function where it would block and resuming it when it can continue. The mechanism is visible in the standard library alone, without a runtime.

`async fn double(n: u32) -> u32` describes the eventual output. The caller receives a type implementing `Future<Output = u32>`. Inside another async function, `.await` asks that future for its result. If the result is pending, the outer function suspends at that point.

```rust
use std::future::Future;
use std::sync::Arc;
use std::task::{Context, Poll, Wake, Waker};

struct Noop;
impl Wake for Noop {
    fn wake(self: Arc<Self>) {}
}

async fn double(n: u32) -> u32 {
    println!("doubling {n}");
    n * 2
}

fn main() {
    let mut task = Box::pin(async {
        let a = double(3).await;
        double(a).await
    });
    println!("created");
    let waker = Waker::from(Arc::new(Noop));
    let mut cx = Context::from_waker(&waker);
    assert_eq!(task.as_mut().poll(&mut cx), Poll::Ready(12));
}
```

The output is `created`, `doubling 3`, then `doubling 6`. Both inner futures finish immediately. There are two await expressions and zero suspensions. An await point permits suspension when the operation needs to wait.

`Future::poll` takes `self: Pin<&mut Self>` and `&mut Context<'_>`. A suspended function can hold references into its own state. `Box::pin` gives the future a stable location, and `as_mut()` lends a pinned mutable reference for one poll. The context supplies the waker a pending operation can use to tell its executor to poll again.

This one-poll test uses a waker that ignores notifications because both calculations finish immediately. It would lose wakeups from a pending future. Rust's standard library supplies the [`Future` interface](https://doc.rust-lang.org/std/future/trait.Future.html). An executor schedules tasks and polls them when they can make progress. Calling a blocking operation like `thread::sleep` inside `async` still blocks the thread polling it.

## Observe a suspension and a wakeup
id: rust_wake
minutes: 13
summary: Before returning Pending, arrange for the task to be woken when another poll can make progress.
concepts: Wake, Waker, Poll, Pin, Unpin, async

A future that yields once makes the scheduling contract visible. Its first poll records that it has yielded, requests another poll and returns `Pending`. On the next poll it can complete. The code after `.await` runs only then.

```rust
use std::future::Future;
use std::pin::Pin;
use std::sync::{Arc, atomic::{AtomicBool, Ordering}};
use std::task::{Context, Poll, Wake, Waker};

struct YieldOnce(bool);

impl Future for YieldOnce {
    type Output = u32;

    fn poll(mut self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<u32> {
        if self.0 {
            return Poll::Ready(41);
        }
        self.0 = true;
        cx.waker().wake_by_ref();
        Poll::Pending
    }
}

struct Flag(AtomicBool);
impl Wake for Flag {
    fn wake(self: Arc<Self>) {
        self.0.store(true, Ordering::Relaxed);
    }
}

fn main() {
    let flag = Arc::new(Flag(AtomicBool::new(false)));
    let waker = Waker::from(Arc::clone(&flag));
    let mut cx = Context::from_waker(&waker);
    let mut task = Box::pin(async { YieldOnce(false).await + 1 });
    assert_eq!(task.as_mut().poll(&mut cx), Poll::Pending);
    assert!(flag.0.swap(false, Ordering::Relaxed));
    assert_eq!(task.as_mut().poll(&mut cx), Poll::Ready(42));
    assert!(!flag.0.load(Ordering::Relaxed));
}
```

`YieldOnce` holds only a boolean and automatically implements `Unpin`. That lets this implementation mutate its field through `Pin<&mut Self>`. The outer async block can keep the inner future between calls to `poll`.

Implementing [`Wake`](https://doc.rust-lang.org/std/task/trait.Wake.html) lets `Waker::from` turn an `Arc<Flag>` into a safe waker. The default `wake_by_ref` implementation clones the handle and calls `wake`. The flag records a request to run again. The test itself performs the second poll. Once a future returns `Ready`, the caller must stop polling it.

A real socket waiting for bytes would register the current waker with an event source. Waking itself repeatedly before bytes arrive would waste CPU. Here the state change makes another poll useful immediately.

## Implement a future that yields n times
id: countdown_poll
summary: Implement a future and check each wakeup as it counts down to completion.
difficulty: hard
minutes: 22
concepts: Future, Pin, Waker, Poll

Implement `Future<Output = ()>` for `Countdown`. If `remaining` is positive, decrement it, wake the current task exactly once and return `Pending`. When a poll starts with zero remaining, return `Ready(())` without waking. Each call must return immediately.

For an initial count of 2 the grader expects three polls. The first two leave counts of 1 and 0 with one wake each. The last returns ready with zero wakes. The grader supplies a new waker for each poll and stops at completion or after `n + 1` polls.

### Hints
- Branch on zero before subtracting. The last decrement still yields Pending.
- Use cx.waker().wake_by_ref() to request another poll through the borrowed waker.

### Starter
```rust
use std::future::Future;
use std::pin::Pin;
use std::task::{Context, Poll};

struct Countdown { remaining: u32 }

impl Future for Countdown {
    type Output = ();

    fn poll(mut self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<()> {
        todo!()
    }
}
```

### Solution
```rust
use std::future::Future;
use std::pin::Pin;
use std::task::{Context, Poll};

struct Countdown { remaining: u32 }

impl Future for Countdown {
    type Output = ();

    fn poll(mut self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<()> {
        if self.remaining == 0 {
            return Poll::Ready(());
        }
        self.remaining -= 1;
        cx.waker().wake_by_ref();
        Poll::Pending
    }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(n):
    return [[False, i, 1] for i in reversed(range(n))] + [[True, 0, 0]]


def cases():
    return [{'n': x} for x in [0, 1, 2, 5, 17, 32]]


def build():
    return Problem(slug="countdown_poll", title="Implement a future that yields n times", difficulty="hard",
                   summary="Future, Pin, Waker, Poll", params=['n'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let n: u32 = gym_io::arg(args, 0);
        gym_io::timed(move || {
            use std::sync::{Arc, atomic::{AtomicUsize, Ordering}};
            use std::task::{Wake, Waker};
            struct Count(AtomicUsize);
            impl Wake for Count {
                fn wake(self: Arc<Self>) {
                    self.0.fetch_add(1, Ordering::Relaxed);
                }
            }
            let mut task = Box::pin(Countdown { remaining: n });
            let mut trace = Vec::new();
            for _ in 0..=n {
                let hits = Arc::new(Count(AtomicUsize::new(0)));
                let waker = Waker::from(Arc::clone(&hits));
                let mut cx = Context::from_waker(&waker);
                let ready = task.as_mut().poll(&mut cx).is_ready();
                trace.push((ready, task.remaining, hits.0.load(Ordering::Relaxed)));
                if ready { break; }
            }
            trace
        })
    }));
}
```

### Editorial
Each pending poll spends one unit and schedules the next poll. Checking zero at entry keeps the final pending poll separate from the ready poll. The test records readiness, the remaining count and notifications sent to the current waker.

```rust
use std::future::Future;
use std::pin::Pin;
use std::task::{Context, Poll};

struct Countdown { remaining: u32 }

impl Future for Countdown {
    type Output = ();

    fn poll(mut self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<()> {
        if self.remaining == 0 {
            return Poll::Ready(());
        }
        self.remaining -= 1;
        cx.waker().wake_by_ref();
        Poll::Pending
    }
}
```

# 22 · A line search tool
Build a command-line search program with numbered matches, bounded output buffering and tests for read and write failures.

## Read lines without losing significant whitespace
id: line_endings
minutes: 10
summary: Remove only the line terminator so a search can distinguish spaces, blank lines and an unterminated last line.
concepts: BufRead, read_line, strip_suffix, UTF-8, Write

Chapter 10 counted bytes, including line endings. For a search tool, the ending should stay out of the match and the printed line. A file can contain both LF and CRLF. A lone carriage return at the end of a file is data.

```rust
use std::io::{self, BufRead, Write};

fn content(raw: &str) -> &str {
    match raw.strip_suffix('\n') {
        Some(s) => s.strip_suffix('\r').unwrap_or(s),
        None => raw,
    }
}

fn main() -> io::Result<()> {
    let mut input = "  red \r\n\ncafé\r".as_bytes();
    let mut buf = String::new();
    let mut out = Vec::new();
    let mut number = 0;
    loop {
        buf.clear();
        if input.read_line(&mut buf)? == 0 { break; }
        number += 1;
        writeln!(out, "{number}:{}", content(&buf))?;
    }
    assert_eq!(out, "1:  red \n2:\n3:café\r\n".as_bytes());
    Ok(())
}
```

`read_line` appends to its string and returns the number of bytes read. A blank LF line reads one byte. EOF reads zero. `clear` resets the length and retains capacity for the next read. The slice from `content` lives only until the write finishes, so the next iteration can modify the buffer.

`trim_end` would discard the space after `red`. Stripping a carriage return unconditionally would change the third line. Removing a CR only when it precedes an LF preserves both cases. The output always adds one LF per printed record.

`writeln!` accepts a writer and format arguments. A `Vec<u8>` implements `Write`, so the assertion checks the exact output bytes with no temporary file. The same code can write to a locked standard output handle.

## Search a UTF-8 stream and number the matches
id: stream_search
summary: Search a UTF-8 stream, print numbered matching lines and propagate read and write errors.
difficulty: hard
minutes: 30
concepts: BufRead, Write, Result, str, testing

Implement `search` for a buffered reader and a writer. For each line that contains `needle` as a case-sensitive literal substring, write the original one-based line number, a colon, the line content and one LF. Return the number of matching lines. Print each matching line once even if the pattern occurs twice.

Remove LF and CRLF terminators before matching. Keep all other whitespace. Include a final unterminated line. An empty needle matches every line. Empty input has zero lines. For `"tea\ncafé\r\ntea tea"` with `"tea"` write `"1:tea\n3:tea tea\n"` and return `Ok(2)`.

Use one reusable line buffer. Propagate the first reader or writer error with `?`. Leave flushing to the caller. The grader passes invalid UTF-8 and a writer with limited capacity as well as ordinary text. It shows either the count and captured output or the I/O error kind.

### Hints
- Increment the line number after every successful nonempty read. Increment the match count only after a successful write.
- Use str::contains on the line content. Borrow the buffer for the match and the write before clearing it again.

### Starter
```rust
use std::io::{self, BufRead, Write};

fn search<R: BufRead, W: Write>(
    mut input: R, mut out: W, needle: &str,
) -> io::Result<usize> {
    todo!()
}
```

### Solution
```rust
use std::io::{self, BufRead, Write};

fn search<R: BufRead, W: Write>(
    mut input: R, mut out: W, needle: &str,
) -> io::Result<usize> {
    let mut buf = String::new();
    let (mut number, mut hits) = (0usize, 0usize);
    loop {
        buf.clear();
        if input.read_line(&mut buf)? == 0 { break; }
        number += 1;
        let line = match buf.strip_suffix('\n') {
            Some(s) => s.strip_suffix('\r').unwrap_or(s),
            None => &buf,
        };
        if line.contains(needle) {
            writeln!(out, "{number}:{line}")?;
            hits += 1;
        }
    }
    Ok(hits)
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(data, needle, limit):
    out = b''
    hits = 0
    data = bytes(data)
    i = 0
    while data:
        raw, sep, data = data.partition(b'\n')
        if sep and raw.endswith(b'\r'):
            raw = raw[:-1]
        i += 1
        try:
            line = raw.decode()
        except UnicodeDecodeError:
            return ['InvalidData']
        if needle in line:
            hits += 1
            out += f'{i}:{line}\n'.encode()
            if len(out) > limit:
                return ['WriteZero']
    return [str(hits), out.decode()]


def cases():
    return [dict(zip(['data', 'needle', 'limit'], row)) for row in [([], "", 0), ([255], "", 64), (list(b"a\n\xff"),"a",0),
        (list(b"a\n\xff"),"a",8), (list(b"a\n"),"a",3), (list(b"a\n"),"a",4),
        (list("tea\ncafé\r\ntea tea".encode()),"tea",90),
        (list("café\nCafé\ncafe".encode()),"fé",60), (list(b"\n\n"),"",90),
        (list(b"x\r\n\t \ny\r"),"",90), (list(b"abc\r\n"),"\r",90),
        (list(b"abc\n"),"\n",90), (list(b"ABC\n"),"a",0), (list(b"\n"*11+b"x"),"x",90)]]


def build():
    return Problem(slug="stream_search", title="Search a UTF-8 stream and number the matches", difficulty="hard",
                   summary="BufRead, Write, Result, str, testing", params=['data', 'needle', 'limit'], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let data: Vec<u8> = gym_io::arg(args, 0);
        let needle: String = gym_io::arg(args, 1);
        let limit: usize = gym_io::arg(args, 2);
        gym_io::timed(move || {
            let mut out = vec![0u8; limit];
            let mut sink = out.as_mut_slice();
            match search(data.as_slice(), &mut sink, &needle) {
                Ok(n) => {
                    let written = limit - sink.len();
                    vec![n.to_string(), String::from_utf8_lossy(&out[..written]).into_owned()]
                }
                Err(e) => vec![format!("{:?}", e.kind())],
            }
        })
    }));
}
```

### Editorial
A read advances the source line number even if the match fails. A successful write advances the hit count. The search holds one line at a time, so its own buffer scales with the longest line. If an error occurs, earlier bytes may already have reached the writer. Returning Err cannot undo those writes.

```rust
use std::io::{self, BufRead, Write};

fn search<R: BufRead, W: Write>(
    mut input: R, mut out: W, needle: &str,
) -> io::Result<usize> {
    let mut buf = String::new();
    let (mut number, mut hits) = (0usize, 0usize);
    loop {
        buf.clear();
        if input.read_line(&mut buf)? == 0 { break; }
        number += 1;
        let line = match buf.strip_suffix('\n') {
            Some(s) => s.strip_suffix('\r').unwrap_or(s),
            None => &buf,
        };
        if line.contains(needle) {
            writeln!(out, "{number}:{line}")?;
            hits += 1;
        }
    }
    Ok(hits)
}
```

## Wire the search function to files, stdin and stdout
id: search_cli
minutes: 15
summary: Keep operating-system arguments and buffered output in main so the search function can be tested with ordinary byte slices.
concepts: args_os, OsString, BufWriter, flush, tests, CLI

Put this program in `src/main.rs`. The middle function is the solution from the preceding exercise. Substitute your implementation to test it as part of a complete program. The first argument is a UTF-8 pattern, the second an optional file path. With no arguments the program prints all standard input lines with numbers.

```rust
use std::env;
use std::fs::File;
use std::io::{BufReader, BufWriter, ErrorKind};

use std::io::{self, BufRead, Write};

fn search<R: BufRead, W: Write>(
    mut input: R, mut out: W, needle: &str,
) -> io::Result<usize> {
    let mut buf = String::new();
    let (mut number, mut hits) = (0usize, 0usize);
    loop {
        buf.clear();
        if input.read_line(&mut buf)? == 0 { break; }
        number += 1;
        let line = match buf.strip_suffix('\n') {
            Some(s) => s.strip_suffix('\r').unwrap_or(s),
            None => &buf,
        };
        if line.contains(needle) {
            writeln!(out, "{number}:{line}")?;
            hits += 1;
        }
    }
    Ok(hits)
}

fn main() -> io::Result<()> {
    let mut args = env::args_os().skip(1);
    let needle = args.next().unwrap_or_default().into_string()
        .map_err(|_| io::Error::new(ErrorKind::InvalidInput, "pattern must be UTF-8"))?;
    let path = args.next();
    if args.next().is_some() {
        return Err(io::Error::new(ErrorKind::InvalidInput, "expected [pattern] [path]"));
    }

    let mut out = BufWriter::new(io::stdout().lock());
    match path {
        Some(p) => search(BufReader::new(File::open(p)?), &mut out, &needle)?,
        None => search(io::stdin().lock(), &mut out, &needle)?,
    };
    out.flush()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn preserves_source_positions() {
        let mut out = Vec::new();
        let n = search("a\ncafé\r\nb\ncafé".as_bytes(), &mut out, "fé").unwrap();
        assert_eq!(n, 2);
        assert_eq!(out, "2:café\n4:café\n".as_bytes());
    }

    #[test]
    fn detects_a_full_writer() {
        let mut storage = [0u8; 3];
        let error = search(&b"x"[..], &mut storage[..], "x").unwrap_err();
        assert_eq!(error.kind(), ErrorKind::WriteZero);
    }
}
```

The pattern must become a `String` for `str::contains`. The path stays an `OsString` all the way to `File::open`. Each arm of `match` instantiates `search` with a different reader type. Both calls return a `usize` after `?`, and the semicolon after `match` discards that count. Only matching lines go to stdout.

The function borrows `&mut out`. Passing the writer by value would move it, leaving `main` unable to call `flush`. A buffered write can succeed before the underlying device sees the bytes. An explicit final flush makes a delayed error visible to the caller.

Run the tests and both input modes from a POSIX shell. In the downloadable Cargo package add `--example search_cli` immediately after `cargo test` or `cargo run`.

```sh
cargo test
printf 'tea\ncafé\r\ntea tea' | cargo run --quiet -- tea
printf 'tea\ncafé\r\ntea tea' > drinks.txt
cargo run --quiet -- tea drinks.txt
```

Both searches print `1:tea` and `3:tea tea` on separate lines. The second test offers three bytes of space for the four bytes in `"1:x\n"`. The writer accepts a prefix, then runs out of space. This is why testing only with a growing vector could miss a dropped write error.

To extend the program, add a `-v` flag that prints nonmatching lines. Keep argument parsing in `main` and pass a boolean to `search`. Before changing the loop, write a test for the inverted empty pattern. The expected output is empty because every line contains the empty string.

# 23 · Trait design and operator overloading
Derive equality, hashing and ordering, give your types arithmetic operators and choose between generic and dynamic dispatch.

## Derive equality, hashing and ordering
id: derive_traits
minutes: 10
summary: Derive the comparison traits, learn the contract each one promises and see which collections rely on it.
concepts: derive, PartialEq, Eq, Hash, PartialOrd, Ord, Default

Part 3 of the course starts here. A type becomes useful to the standard library when it implements the traits the library is written against. Six of them can be derived.

```rust
use std::collections::{BTreeSet, HashMap, HashSet};

#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, PartialOrd, Ord, Default)]
enum Level {
    #[default]
    Info,
    Warn,
    Error,
}

#[derive(Debug, Clone, PartialEq, Eq, Hash, PartialOrd, Ord, Default)]
struct Event {
    level: Level,
    code: u16,
    text: String,
}

fn main() {
    let a = Event { level: Level::Warn, code: 7, text: "disk".into() };
    let b = Event { code: 3, ..a.clone() };
    let c = Event { level: Level::Error, ..Default::default() };

    assert!(a != b && a == a.clone());
    assert!(Level::Info < Level::Warn && Level::Warn < Level::Error);
    assert!(b < a && a < c);

    let unique: HashSet<Event> = [a.clone(), b.clone(), a.clone()].into_iter().collect();
    assert_eq!(unique.len(), 2);

    let mut per_level: HashMap<Level, u32> = HashMap::new();
    for event in [&a, &b, &c] {
        *per_level.entry(event.level).or_default() += 1;
    }
    assert_eq!(per_level[&Level::Warn], 2);

    let ordered: BTreeSet<&Event> = [&c, &a, &b].into_iter().collect();
    let codes: Vec<u16> = ordered.iter().map(|e| e.code).collect();
    assert_eq!(codes, [3, 7, 0]);

    let nan = f64::NAN;
    assert!(nan != nan);
    assert_eq!(nan.partial_cmp(&1.0), None);
    assert_eq!(Event::default().text, "");
}
```

| Trait | Promise | Needed by |
|---|---|---|
| `PartialEq` | `==` is symmetric and transitive | `assert_eq!`, `contains`, `dedup` |
| `Eq` | Also, every value equals itself | `HashMap` and `HashSet` keys |
| `Hash` | Equal values produce equal hashes | `HashMap` and `HashSet` keys |
| `PartialOrd` | `<` is consistent with `==`, but some pairs may have no order | Comparison operators, `sort_by` with `partial_cmp` |
| `Ord` | Every pair has exactly one order | `sort`, `BTreeMap`, `BinaryHeap`, `max` |
| `Default` | A reasonable empty value exists | `or_default`, `mem::take`, struct update syntax |

**Derived comparisons follow the declaration.** For a struct, fields are compared from top to bottom and the first difference decides. `b < a` because the levels tie and code 3 is less than 7. `a < c` is settled by the level alone. For an enum, earlier variants are smaller. Reordering fields or variants changes the order of every sorted collection, so treat the declaration order of an `Ord` type as part of its interface.

**Why floats stop at the partial traits.** NaN differs from itself, which breaks the promise of `Eq`, and it has no position relative to 1.0, which breaks `Ord`. A struct with an `f64` field therefore cannot derive `Eq`, `Hash` or `Ord`. Chapter 13 used `total_cmp` to sort such values.

**Keep the traits consistent.** If you write `PartialEq` by hand, for example to ignore a cache field, write `Hash` by hand too and skip the same field. Two equal values with different hashes land in different buckets, and the map appears to lose a key. The same applies to `Ord` and `PartialOrd`: implement `cmp`, then define `partial_cmp` as `Some(self.cmp(other))`.

Add a field `score: f64` to `Event` and the compiler reports E0277 for the derived `Eq`. The error points at the field, which is how you find the member that blocks a derive in a large struct.

## Order tasks for a priority queue
id: task_order
summary: Implement Ord by hand so that the most urgent task is the greatest and the standard heap pops it first.
difficulty: medium
minutes: 18
concepts: Ord, PartialOrd, Ordering, then_with, BinaryHeap

`BinaryHeap` pops its greatest element. Implement `Ord` for `Task` so that the greatest task is the most urgent one:

1. A higher `priority` is more urgent.
2. For equal priorities, an earlier `due` time is more urgent.
3. For equal priority and due time, the name that sorts first alphabetically is more urgent.

Implement `PartialOrd` so that it always agrees with `Ord`. The grader pushes every task into a heap and pops until it is empty. For `(1, 50, "sweep")`, `(9, 80, "page")`, `(9, 20, "restore")` it expects `restore`, `page`, `sweep`. It also checks `partial_cmp` against `cmp` for neighbouring tasks.

### Hints
- Compare priorities in the natural direction. For the two tie-breakers, swap the operands: other.due.cmp(&self.due).
- Ordering::then_with chains comparisons and evaluates the next one only after a tie.

### Starter
```rust
use std::cmp::Ordering;

#[derive(Debug, Clone, PartialEq, Eq)]
struct Task {
    priority: u8,
    due: u32,
    name: String,
}

impl Ord for Task {
    fn cmp(&self, other: &Self) -> Ordering {
        Ordering::Equal
    }
}

impl PartialOrd for Task {
    fn partial_cmp(&self, other: &Self) -> Option<Ordering> {
        None
    }
}
```

### Solution
```rust
use std::cmp::Ordering;

#[derive(Debug, Clone, PartialEq, Eq)]
struct Task {
    priority: u8,
    due: u32,
    name: String,
}

impl Ord for Task {
    fn cmp(&self, other: &Self) -> Ordering {
        self.priority
            .cmp(&other.priority)
            .then_with(|| other.due.cmp(&self.due))
            .then_with(|| other.name.cmp(&self.name))
    }
}

impl PartialOrd for Task {
    fn partial_cmp(&self, other: &Self) -> Option<Ordering> {
        Some(self.cmp(other))
    }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(tasks):
    order = sorted(tasks, key=lambda t: (-t[0], t[1], t[2]))
    return [[name for _, _, name in order], True]


def cases():
    big = [((i * 7) % 5, (i * 37) % 11, "task%03d" % ((i * 53) % 400)) for i in range(400)]
    return [{"tasks": t} for t in [
        [], [(3, 10, "only")],
        [(1, 50, "sweep"), (9, 80, "page"), (9, 20, "restore")],
        [(5, 5, "b"), (5, 5, "a"), (5, 5, "c")],
        [(0, 0, "low"), (255, 4294967295, "late"), (255, 0, "now")],
        [(2, 9, "x"), (2, 9, "x"), (2, 8, "x")],
        [(4, 1, "é"), (4, 1, "z"), (4, 1, "Z")],
        big]]


def build():
    return Problem(slug="task_order", title="Order tasks for a priority queue", difficulty="medium",
                   summary="Ord, PartialOrd, Ordering, then_with, BinaryHeap", params=["tasks"], reference=reference,
                   functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let raw: Vec<(u8, u32, String)> = gym_io::arg(args, 0);
        gym_io::timed(move || {
            let tasks: Vec<Task> = raw.into_iter().map(|(priority, due, name)| Task { priority, due, name }).collect();
            let consistent = tasks.windows(2).all(|pair| {
                pair[0].partial_cmp(&pair[1]) == Some(pair[0].cmp(&pair[1]))
                    && pair[0].cmp(&pair[1]) == pair[1].cmp(&pair[0]).reverse()
            });
            let mut heap: std::collections::BinaryHeap<Task> = tasks.into_iter().collect();
            let mut names = Vec::new();
            while let Some(task) = heap.pop() {
                names.push(task.name);
            }
            (names, consistent)
        })
    }));
}
```

### Editorial
Only the first rule compares in the natural direction. The other two rules say that the smaller field makes the greater task, so their operands are swapped. `then_with` takes a closure and runs it only when the earlier comparison returned `Equal`, which avoids comparing names for most pairs.

`PartialOrd` delegates to `Ord`. Deriving `PartialOrd` here would compare fields in declaration order and disagree with the handwritten `cmp`. Sorting would then depend on which trait an algorithm happens to call.

A common alternative keeps the natural order on the type and wraps elements in `std::cmp::Reverse` at the heap. That works when one field decides. With three rules that point in different directions, an explicit `cmp` is easier to read and to test.

```rust
use std::cmp::Ordering;

#[derive(Debug, Clone, PartialEq, Eq)]
struct Task {
    priority: u8,
    due: u32,
    name: String,
}

impl Ord for Task {
    fn cmp(&self, other: &Self) -> Ordering {
        self.priority
            .cmp(&other.priority)
            .then_with(|| other.due.cmp(&self.due))
            .then_with(|| other.name.cmp(&self.name))
    }
}

impl PartialOrd for Task {
    fn partial_cmp(&self, other: &Self) -> Option<Ordering> {
        Some(self.cmp(other))
    }
}
```

## Operators are trait methods
id: operator_traits
minutes: 10
summary: Implement the std::ops traits so a small vector type supports arithmetic, indexing, compound assignment and sum.
concepts: Add, Mul, Neg, AddAssign, Index, associated types, Sum

`a + b` is shorthand for `Add::add(a, b)`. Implementing the traits in `std::ops` gives your own types the built-in operators.

```rust
use std::ops::{Add, AddAssign, Index, Mul, Neg, Sub};

#[derive(Debug, Clone, Copy, PartialEq, Default)]
struct V2 {
    x: f64,
    y: f64,
}

impl Add for V2 {
    type Output = V2;
    fn add(self, other: V2) -> V2 {
        V2 { x: self.x + other.x, y: self.y + other.y }
    }
}

impl Neg for V2 {
    type Output = V2;
    fn neg(self) -> V2 {
        V2 { x: -self.x, y: -self.y }
    }
}

impl Sub for V2 {
    type Output = V2;
    fn sub(self, other: V2) -> V2 {
        self + -other
    }
}

impl Mul<f64> for V2 {
    type Output = V2;
    fn mul(self, k: f64) -> V2 {
        V2 { x: self.x * k, y: self.y * k }
    }
}

impl Mul<V2> for f64 {
    type Output = V2;
    fn mul(self, v: V2) -> V2 {
        v * self
    }
}

impl AddAssign for V2 {
    fn add_assign(&mut self, other: V2) {
        *self = *self + other;
    }
}

impl Index<usize> for V2 {
    type Output = f64;
    fn index(&self, axis: usize) -> &f64 {
        match axis {
            0 => &self.x,
            1 => &self.y,
            _ => panic!("axis {axis} is out of range"),
        }
    }
}

impl std::iter::Sum for V2 {
    fn sum<I: Iterator<Item = V2>>(iter: I) -> V2 {
        iter.fold(V2::default(), |a, b| a + b)
    }
}

fn main() {
    let a = V2 { x: 1.0, y: 2.0 };
    let b = V2 { x: 0.5, y: -1.0 };
    assert_eq!(a + b, V2 { x: 1.5, y: 1.0 });
    assert_eq!(a - b, V2 { x: 0.5, y: 3.0 });
    assert_eq!(2.0 * a, a * 2.0);

    let mut p = a;
    p += b;
    assert_eq!(p[0] + p[1], 2.5);

    let total: V2 = [a, b, b].into_iter().sum();
    assert_eq!(total, V2 { x: 2.0, y: 0.0 });
}
```

**The right-hand side is a type parameter.** `Add` is declared as `trait Add<Rhs = Self>`. `impl Add for V2` uses the default and adds two vectors. `impl Mul<f64> for V2` names a different right-hand type. Each pair of operand types needs its own implementation, which is why `2.0 * a` requires `impl Mul<V2> for f64` as well.

**The result is an associated type.** `type Output` is chosen once per implementation. The caller cannot ask for a different result type, so `a + b` never needs an annotation. Use a type parameter when a trait can apply several ways to one type. Use an associated type when the implementation determines the answer. `Iterator::Item` follows the same rule.

**Operators take their operands by value.** `V2` is `Copy`, so `a` remains usable after `a + b`. For a type that owns a heap allocation, `a + b` would move both operands. Libraries solve this by implementing the operator for references too: `impl Add for &Matrix` lets callers write `&m1 + &m2` and keep both matrices. The next lab does that for polynomials.

**`Index` returns a reference.** `p[0]` means `*p.index(0)`. The method must return a reference to something that already exists inside the value, so it cannot compute a new number on the fly. Mutable indexing needs the separate `IndexMut` trait.

Overload an operator only when the meaning is the one a reader expects from arithmetic. A method named `merge` or `append` is clearer than a surprising `+`.

## Add and multiply polynomials
id: poly_ops
summary: Implement Add and Mul for references to a polynomial and keep its coefficient list normalized.
difficulty: medium
minutes: 22
concepts: Add, Mul, references, invariants, Horner's method

`Poly` stores integer coefficients from the constant term upward: `Poly::new(vec![1, 0, 2])` is 1 + 2x². The list is normalized: it never ends with a zero, and the zero polynomial is the empty list. With that invariant the derived `==` compares polynomials correctly.

Implement:

- `Poly::new(coefficients)`, which removes trailing zeros.
- `Add` and `Mul` for `&Poly`, each producing a normalized `Poly`. The operands stay usable.
- `eval(&self, x)`, the value at `x`.

For a = 1 + 2x and b = −1 + x the grader expects a + b = 3x, stored as `[0, 3]`, a · b = −1 − x + 2x², stored as `[-1, -1, 2]`, and the product evaluated at 3, which is 14. Adding `[1, 2]` and `[0, -2]` must give `[1]`. All values fit in `i64`.

### Hints
- Write impl Add for &Poly with type Output = Poly. The method receives self: &Poly and other: &Poly.
- Route both results through Poly::new so cancellation cannot leave trailing zeros.
- Horner's method evaluates from the highest coefficient down: acc = acc * x + c.

### Starter
```rust
use std::ops::{Add, Mul};

#[derive(Debug, Clone, PartialEq)]
struct Poly(Vec<i64>);

impl Poly {
    fn new(coefficients: Vec<i64>) -> Poly {
        Poly(coefficients)
    }

    fn eval(&self, x: i64) -> i64 {
        0
    }
}

impl Add for &Poly {
    type Output = Poly;
    fn add(self, other: &Poly) -> Poly {
        Poly::new(Vec::new())
    }
}

impl Mul for &Poly {
    type Output = Poly;
    fn mul(self, other: &Poly) -> Poly {
        Poly::new(Vec::new())
    }
}
```

### Solution
```rust
use std::ops::{Add, Mul};

#[derive(Debug, Clone, PartialEq)]
struct Poly(Vec<i64>);

impl Poly {
    fn new(mut coefficients: Vec<i64>) -> Poly {
        while coefficients.last() == Some(&0) {
            coefficients.pop();
        }
        Poly(coefficients)
    }

    fn eval(&self, x: i64) -> i64 {
        self.0.iter().rev().fold(0, |acc, &c| acc * x + c)
    }
}

impl Add for &Poly {
    type Output = Poly;
    fn add(self, other: &Poly) -> Poly {
        let len = self.0.len().max(other.0.len());
        let term = |p: &Poly, i: usize| p.0.get(i).copied().unwrap_or(0);
        Poly::new((0..len).map(|i| term(self, i) + term(other, i)).collect())
    }
}

impl Mul for &Poly {
    type Output = Poly;
    fn mul(self, other: &Poly) -> Poly {
        if self.0.is_empty() || other.0.is_empty() {
            return Poly::new(Vec::new());
        }
        let mut out = vec![0; self.0.len() + other.0.len() - 1];
        for (i, a) in self.0.iter().enumerate() {
            for (j, b) in other.0.iter().enumerate() {
                out[i + j] += a * b;
            }
        }
        Poly::new(out)
    }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def trim(c):
    c = list(c)
    while c and c[-1] == 0:
        c.pop()
    return c


def reference(a, b, x):
    a, b = trim(a), trim(b)
    total = trim([(a[i] if i < len(a) else 0) + (b[i] if i < len(b) else 0) for i in range(max(len(a), len(b)))])
    product = [0] * (len(a) + len(b) - 1) if a and b else []
    for i, p in enumerate(a):
        for j, q in enumerate(b):
            product[i + j] += p * q
    product = trim(product)
    return [total, product, sum(c * x**i for i, c in enumerate(product)), [len(a), True]]


def cases():
    return [{"a": a, "b": b, "x": x} for a, b, x in [
        ([1, 2], [-1, 1], 3), ([1, 2], [0, -2], 5), ([], [], 7), ([0, 0, 0], [4, 5], 2), ([3], [], 1),
        ([1, 1], [1, -1], -4), ([2, 0, 0, 1], [0, 0, 5], 2), ([5, -5], [-5, 5], 9), ([0, 1], [0, 1], -3),
        ([1, 2, 3, 0, 0], [4, 0], 2), (list(range(-20, 21)), list(range(1, 30)), 1), ([1] * 12, [1] * 12, -2)]]


def build():
    return Problem(slug="poly_ops", title="Add and multiply polynomials", difficulty="medium",
                   summary="Add, Mul, references, invariants, Horner's method", params=["a", "b", "x"],
                   reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let a: Vec<i64> = gym_io::arg(args, 0);
        let b: Vec<i64> = gym_io::arg(args, 1);
        let x: i64 = gym_io::arg(args, 2);
        gym_io::timed(move || {
            let (p, q) = (Poly::new(a), Poly::new(b));
            let total = &p + &q;
            let product = &p * &q;
            let value = product.eval(x);
            // The operands are still usable, and equality relies on the normalized form.
            let same = if p.0.is_empty() { total == q } else { true };
            (total.0.clone(), product.0.clone(), value, (p.0.len(), same))
        })
    }));
}
```

### Editorial
The invariant lives in one place. `Poly::new` strips trailing zeros, and both operators build their result through it. Addition can cancel the leading terms, as in (1 + 2x) + (−2x), so it needs the cleanup. Multiplication of two normalized nonzero polynomials cannot produce a leading zero, but it still goes through `new` so the rule has no exceptions to remember.

`impl Add for &Poly` means the left operand has type `&Poly`. The default right-hand type is `Self`, which is `&Poly` as well. The harness writes `&p + &q` and uses `p` and `q` afterwards. With `impl Add for Poly`, the same expression would need a clone of each operand.

`eval` is Horner's rule written as a fold over the reversed coefficients. For the empty list the fold returns its initial 0.

```rust
use std::ops::{Add, Mul};

#[derive(Debug, Clone, PartialEq)]
struct Poly(Vec<i64>);

impl Poly {
    fn new(mut coefficients: Vec<i64>) -> Poly {
        while coefficients.last() == Some(&0) {
            coefficients.pop();
        }
        Poly(coefficients)
    }

    fn eval(&self, x: i64) -> i64 {
        self.0.iter().rev().fold(0, |acc, &c| acc * x + c)
    }
}

impl Add for &Poly {
    type Output = Poly;
    fn add(self, other: &Poly) -> Poly {
        let len = self.0.len().max(other.0.len());
        let term = |p: &Poly, i: usize| p.0.get(i).copied().unwrap_or(0);
        Poly::new((0..len).map(|i| term(self, i) + term(other, i)).collect())
    }
}

impl Mul for &Poly {
    type Output = Poly;
    fn mul(self, other: &Poly) -> Poly {
        if self.0.is_empty() || other.0.is_empty() {
            return Poly::new(Vec::new());
        }
        let mut out = vec![0; self.0.len() + other.0.len() - 1];
        for (i, a) in self.0.iter().enumerate() {
            for (j, b) in other.0.iter().enumerate() {
                out[i + j] += a * b;
            }
        }
        Poly::new(out)
    }
}
```

## Static dispatch, trait objects and blanket implementations
id: dispatch_choice
minutes: 11
summary: Call a trait method through a generic parameter, a trait object and an opaque return type, then extend every type at once.
concepts: generics, dyn Trait, impl Trait, vtable, blanket impl, extension trait

A drawing program sums the areas of its shapes. The same call, `shape.area()`, can be compiled in two ways: the compiler picks the function while it builds the program, or the program looks it up while it runs. Chapter 7 used both forms. This lesson compares their costs so you can choose between them on purpose.

```rust
use std::fmt::Display;

trait Shape {
    fn area(&self) -> f64;
    fn name(&self) -> String {
        "shape".to_string()
    }
}

struct Square(f64);
struct Circle(f64);

impl Shape for Square {
    fn area(&self) -> f64 {
        self.0 * self.0
    }
    fn name(&self) -> String {
        "square".to_string()
    }
}

impl Shape for Circle {
    fn area(&self) -> f64 {
        3.0 * self.0 * self.0
    }
}

fn static_total<S: Shape>(shapes: &[S]) -> f64 {
    shapes.iter().map(|s| s.area()).sum()
}

fn dynamic_total(shapes: &[Box<dyn Shape>]) -> f64 {
    shapes.iter().map(|s| s.area()).sum()
}

fn evens(limit: u32) -> impl Iterator<Item = u32> {
    (0..limit).filter(|n| n % 2 == 0)
}

trait Shout {
    fn shout(&self) -> String;
}

impl<T: Display> Shout for T {
    fn shout(&self) -> String {
        format!("{self}!").to_uppercase()
    }
}

fn main() {
    assert_eq!(static_total(&[Square(1.0), Square(2.0)]), 5.0);

    let mixed: Vec<Box<dyn Shape>> = vec![Box::new(Square(2.0)), Box::new(Circle(1.0))];
    assert_eq!(dynamic_total(&mixed), 7.0);
    let names: Vec<String> = mixed.iter().map(|s| s.name()).collect();
    assert_eq!(names, ["square", "shape"]);

    let word = std::mem::size_of::<usize>();
    assert_eq!(std::mem::size_of::<&Square>(), word);
    assert_eq!(std::mem::size_of::<&dyn Shape>(), 2 * word);

    assert_eq!(evens(7).collect::<Vec<_>>(), [0, 2, 4, 6]);
    assert_eq!("tea".shout(), "TEA!");
    assert_eq!(42.shout(), "42!");
}
```

**Static dispatch.** `static_total::<Square>` is compiled as its own function. The call to `area` is resolved at compile time and can be inlined. The cost is one copy of the function per type it is used with, and a slice that holds only one kind of shape.

**Dynamic dispatch.** `Box<dyn Shape>` erases the concrete type. A `&dyn Shape` is two words wide: a pointer to the value and a pointer to a table of that type's methods, the vtable. Each call loads a function pointer from the table. One compiled function handles every shape, and the vector can mix squares and circles.

| Question | Generic `T: Trait` | `dyn Trait` |
|---|---|---|
| Can one collection hold different types? | No | Yes |
| Can the call be inlined? | Yes | Usually not |
| Does compile time and binary size grow with each type? | Yes | No |
| Does the trait need to be object safe? | No | Yes |

A trait is **object safe** when its methods can be called without knowing the concrete type. Documentation written since Rust 1.83 calls the same property *dyn compatible*. A method that returns `Self` or has its own type parameter breaks that. Adding `where Self: Sized` to such a method keeps it out of the vtable and the rest of the trait usable as `dyn`.

**Opaque return types.** `evens` returns `impl Iterator`. The function has one concrete return type, a `Filter` around a range with an unnameable closure, and the caller may rely only on the trait. No box and no vtable are involved.

**Blanket implementations.** `impl<T: Display> Shout for T` implements the trait for every displayable type, including `&str` and `i32`. A trait written to add methods to existing types is called an extension trait. The orphan rule keeps this coherent: you may implement a trait for a type only if your crate defines the trait or the type.

Add `fn twin(&self) -> Self;` to `Shape`. The line that builds `mixed` now fails with E0038 because the trait can no longer be made into an object.

## Add tally methods to every iterator
id: tally_ext
summary: Write an extension trait with a blanket implementation so any iterator can count its items.
difficulty: hard
minutes: 22
concepts: extension trait, blanket impl, Self::Item, where clauses, BTreeMap

Define a trait `Tally` that every iterator implements. It has two methods, each of which consumes the iterator and requires `Self::Item: Ord`:

- `tally()` returns a `BTreeMap<Self::Item, usize>` with the number of occurrences of each item.
- `most_common()` returns the item with the highest count together with that count, or `None` for an empty iterator. Among items with the same count, return the smallest item.

The grader calls both methods on three different iterator types: an iterator over `&String`, the `Chars` of a string and an iterator of owned integers. For the words `tea`, `milk`, `tea` it expects the tally `milk: 1, tea: 2`, the most common word `tea` with 2, the most common letter `t` with 2 and the most common word length 3 with 2.

### Hints
- Declare trait Tally: Iterator so the methods can mention Self::Item, and give them default bodies.
- The blanket implementation is one line: impl<I: Iterator> Tally for I {}.
- A BTreeMap iterates in key order. Replace the best entry only when a count is strictly greater.

### Starter
```rust
use std::collections::BTreeMap;

trait Tally: Iterator {
    fn tally(self) -> BTreeMap<Self::Item, usize>
    where
        Self: Sized,
        Self::Item: Ord,
    {
        BTreeMap::new()
    }

    fn most_common(self) -> Option<(Self::Item, usize)>
    where
        Self: Sized,
        Self::Item: Ord,
    {
        None
    }
}

impl Tally for std::vec::IntoIter<usize> {}
impl Tally for std::str::Chars<'_> {}
impl<'a> Tally for std::slice::Iter<'a, String> {}
```

### Solution
```rust
use std::collections::BTreeMap;

trait Tally: Iterator {
    fn tally(self) -> BTreeMap<Self::Item, usize>
    where
        Self: Sized,
        Self::Item: Ord,
    {
        let mut counts = BTreeMap::new();
        for item in self {
            *counts.entry(item).or_insert(0) += 1;
        }
        counts
    }

    fn most_common(self) -> Option<(Self::Item, usize)>
    where
        Self: Sized,
        Self::Item: Ord,
    {
        let mut best = None;
        for (item, count) in self.tally() {
            if best.as_ref().map_or(true, |&(_, top)| count > top) {
                best = Some((item, count));
            }
        }
        best
    }
}

impl<I: Iterator> Tally for I {}
```

### Files
```python file=problem.py
from collections import Counter

from gymkit.spec import Problem


def top(items):
    counts = Counter(items)
    if not counts:
        return None
    best = max(counts.values())
    return min(k for k, v in counts.items() if v == best), best


def reference(words):
    counts = Counter(words)
    word, letter, length = top(words), top("".join(words)), top([len(w.encode()) for w in words])
    return [[[w, counts[w]] for w in sorted(counts)],
            [word[0], word[1]] if word else ["", 0],
            [letter[0], letter[1]] if letter else ["", 0],
            [length[0], length[1]] if length else [0, 0]]


def cases():
    return [{"words": w} for w in [
        ["tea", "milk", "tea"], [], ["solo"], ["b", "a", "b", "a"], ["", "", "x"],
        ["zeta", "alpha", "zeta", "alpha", "mid"], ["é", "e", "é"], ["aa", "bb", "cc", "dd"],
        ["w%d" % ((i * i) % 17) for i in range(500)]]]


def build():
    return Problem(slug="tally_ext", title="Add tally methods to every iterator", difficulty="hard",
                   summary="extension trait, blanket impl, Self::Item, where clauses, BTreeMap", params=["words"],
                   reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let words: Vec<String> = gym_io::arg(args, 0);
        gym_io::timed(move || {
            let counts: Vec<(String, usize)> = words.iter().tally().into_iter().map(|(w, n)| (w.clone(), n)).collect();
            let word = words.iter().most_common().map(|(w, n)| (w.clone(), n)).unwrap_or_default();
            let text: String = words.concat();
            let letter = text.chars().most_common().map(|(c, n)| (c.to_string(), n)).unwrap_or_default();
            let lengths: Vec<usize> = words.iter().map(|w| w.len()).collect();
            let length = lengths.into_iter().most_common().unwrap_or_default();
            (counts, word, letter, length)
        })
    }));
}
```

### Editorial
`trait Tally: Iterator` makes `Iterator` a supertrait, so the default method bodies can loop over `self` and name `Self::Item`. `Self: Sized` is required because the methods take `self` by value. The `Ord` bound sits on the methods instead of the trait. Every iterator therefore implements `Tally`, and the bound is checked only where a method is called.

`impl<I: Iterator> Tally for I {}` is the whole implementation. The starter listed three concrete iterator types, which compiles for this grader and for nothing else. The blanket form also covers adapters such as `Map` and `Filter` and iterators from other crates.

`most_common` reuses `tally`. The map yields keys in ascending order, and the comparison is strict, so the first key that reaches the top count is kept. That gives the smallest item among ties without a second pass.

The standard library does not let you add inherent methods to `Iterator`. An extension trait is the idiomatic substitute, and it is how crates such as itertools provide their adapters. Callers need the trait in scope with `use`.

```rust
use std::collections::BTreeMap;

trait Tally: Iterator {
    fn tally(self) -> BTreeMap<Self::Item, usize>
    where
        Self: Sized,
        Self::Item: Ord,
    {
        let mut counts = BTreeMap::new();
        for item in self {
            *counts.entry(item).or_insert(0) += 1;
        }
        counts
    }

    fn most_common(self) -> Option<(Self::Item, usize)>
    where
        Self: Sized,
        Self::Item: Ord,
    {
        let mut best = None;
        for (item, count) in self.tally() {
            if best.as_ref().map_or(true, |&(_, top)| count > top) {
                best = Some((item, count));
            }
        }
        best
    }
}

impl<I: Iterator> Tally for I {}
```

## Associated types and IntoIterator
id: assoc_types
minutes: 11
summary: An associated type is an output the implementing type chooses once. IntoIterator uses two of them to make a collection work in a for loop.
concepts: associated types, IntoIterator, FromIterator, for loops, bounds on associated types

Your collection type should work in `for item in &shelf`, in `for item in shelf` and as the target of `collect()`. None of these is special syntax for `Vec`. Each is a trait that any type can implement, and each trait uses associated types to say what comes out.

```rust
struct Shelf {
    books: Vec<String>,
}

impl IntoIterator for Shelf {
    type Item = String;
    type IntoIter = std::vec::IntoIter<String>;

    fn into_iter(self) -> Self::IntoIter {
        self.books.into_iter()
    }
}

impl<'a> IntoIterator for &'a Shelf {
    type Item = &'a String;
    type IntoIter = std::slice::Iter<'a, String>;

    fn into_iter(self) -> Self::IntoIter {
        self.books.iter()
    }
}

impl FromIterator<String> for Shelf {
    fn from_iter<I: IntoIterator<Item = String>>(iter: I) -> Self {
        Shelf { books: iter.into_iter().collect() }
    }
}

fn longest<C>(items: C) -> usize
where
    C: IntoIterator,
    C::Item: AsRef<str>,
{
    items.into_iter().map(|item| item.as_ref().len()).max().unwrap_or(0)
}

fn main() {
    let shelf: Shelf = ["Dune", "Emma"].into_iter().map(String::from).collect();

    let mut total = 0;
    for title in &shelf {
        total += title.len();
    }
    assert_eq!(total, 8);
    assert_eq!(longest(&shelf), 4);
    assert_eq!(longest(vec!["a", "bcd"]), 3);

    let mut titles = Vec::new();
    for title in shelf {
        titles.push(title);
    }
    assert_eq!(titles, ["Dune", "Emma"]);
}
```

**What a for loop calls.** `for x in value` is `IntoIterator::into_iter(value)` followed by calls to `next`. The loop over `&shelf` uses the implementation for `&'a Shelf` and yields `&String`. The loop over `shelf` uses the implementation for `Shelf`, moves the shelf and yields each `String`. Add `longest(&shelf);` after that second loop and the compiler reports E0382, a use of a moved value. Collections usually add a third implementation for `&mut` and an `iter()` method that does the same as the shared one.

**Associated type or type parameter?** `IntoIterator` has two associated types, `Item` and `IntoIter`. An implementation picks them once per implementing type, so they are outputs: given `&Shelf`, the item type is settled. A trait parameter is an input. `FromIterator<String>` has one, and that is why a type may implement `FromIterator` many times, once for each item type it can be built from.

| | Associated type | Type parameter on the trait |
|---|---|---|
| Implementations per type | One | One per choice of the parameter |
| Who decides | The implementer | The caller, by naming or inferring the type |
| Examples | `Iterator::Item`, `Deref::Target`, `Add::Output` | `From<T>`, `FromIterator<A>`, `PartialEq<Rhs>` |

**Bounds reach into associated types.** `longest` accepts anything iterable whose items can be viewed as text. `C::Item: AsRef<str>` is that condition. `IntoIterator<Item = String>` in `from_iter` is the stricter form that fixes the item type exactly. The call `longest(&shelf)` works because `&String` implements `AsRef<str>`, and `longest(vec!["a", "bcd"])` works because `&str` does.

`collect()` is a call to `FromIterator::from_iter`. The annotation `let shelf: Shelf` selects the implementation. Without it the compiler has no way to know which of the many collectable types you mean.

## Iterate over a grid with positions
id: grid_iter
summary: Implement IntoIterator for a borrowed and an owned grid, with a handwritten iterator that yields row, column and a reference.
difficulty: medium
minutes: 22
concepts: IntoIterator, Iterator, associated types, lifetimes, for loops

A `Grid<T>` stores its cells row by row in one vector. `width` is the number of columns and is at least 1. Make the grid usable in `for` loops in two ways.

- `for (row, column, value) in &grid` visits every cell in storage order and yields its position and a reference to its value. The cell at index `i` is in row `i / width` and column `i % width`.
- `for value in grid` consumes the grid and yields the values in storage order.

For a grid of width 3 with the cells `[5, 6, 7, 8]`, the borrowed loop yields `(0, 0, &5)`, `(0, 1, &6)`, `(0, 2, &7)` and `(1, 0, &8)`. The last row may be shorter than the others.

Write `Cells::next` and the two `into_iter` bodies. The associated types are already chosen.

### Hints
- Cells holds a reference to the grid and the index of the next cell. Start the index at 0 in into_iter.
- self.grid is a &'a Grid<T>, which is Copy. Copy it into a local variable first. A reference obtained from that copy has the lifetime 'a, not the shorter lifetime of &mut self.
- cells.get(index)? ends the iteration when the index is past the last cell.
- The owned iterator is the vector's own. Call into_iter on the cells field.

### Starter
```rust
struct Grid<T> {
    width: usize,
    cells: Vec<T>,
}

struct Cells<'a, T> {
    grid: &'a Grid<T>,
    index: usize,
}

impl<'a, T> Iterator for Cells<'a, T> {
    type Item = (usize, usize, &'a T);

    fn next(&mut self) -> Option<Self::Item> {
        None
    }
}

impl<'a, T> IntoIterator for &'a Grid<T> {
    type Item = (usize, usize, &'a T);
    type IntoIter = Cells<'a, T>;

    fn into_iter(self) -> Self::IntoIter {
        Cells { grid: self, index: usize::MAX }
    }
}

impl<T> IntoIterator for Grid<T> {
    type Item = T;
    type IntoIter = std::vec::IntoIter<T>;

    fn into_iter(self) -> Self::IntoIter {
        Vec::new().into_iter()
    }
}
```

### Solution
```rust
struct Grid<T> {
    width: usize,
    cells: Vec<T>,
}

struct Cells<'a, T> {
    grid: &'a Grid<T>,
    index: usize,
}

impl<'a, T> Iterator for Cells<'a, T> {
    type Item = (usize, usize, &'a T);

    fn next(&mut self) -> Option<Self::Item> {
        let grid = self.grid;
        let value = grid.cells.get(self.index)?;
        let row = self.index / grid.width;
        let column = self.index % grid.width;
        self.index += 1;
        Some((row, column, value))
    }
}

impl<'a, T> IntoIterator for &'a Grid<T> {
    type Item = (usize, usize, &'a T);
    type IntoIter = Cells<'a, T>;

    fn into_iter(self) -> Self::IntoIter {
        Cells { grid: self, index: 0 }
    }
}

impl<T> IntoIterator for Grid<T> {
    type Item = T;
    type IntoIter = std::vec::IntoIter<T>;

    fn into_iter(self) -> Self::IntoIter {
        self.cells.into_iter()
    }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(width, cells, words):
    seen = [[i // width, i % width, v] for i, v in enumerate(cells)]
    diagonal = sum(v for i, v in enumerate(cells) if i // width == i % width)
    return [seen, len(cells), diagonal, words]


def cases():
    rows = [
        (3, [5, 6, 7, 8], ["a", "b"]),
        (1, [], []),
        (1, [9, 8, 7], ["down"]),
        (4, [1, 2, 3, 4], ["one", "row", "", "é"]),
        (2, [1, -2, 3, -4, 5, -6], ["日本", "x y"]),
        (7, [3], ["solo"]),
        (300, [(i * 31) % 1001 - 500 for i in range(90000)], ["w%d" % i for i in range(2000)]),
    ]
    return [dict(zip(["width", "cells", "words"], row)) for row in rows]


def build():
    return Problem(slug="grid_iter", title="Iterate over a grid with positions", difficulty="medium",
                   summary="IntoIterator, Iterator, associated types, lifetimes, for loops",
                   params=["width", "cells", "words"], reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let width: usize = gym_io::arg(args, 0);
        let cells: Vec<i64> = gym_io::arg(args, 1);
        let words: Vec<String> = gym_io::arg(args, 2);
        gym_io::timed(move || {
            let grid = Grid { width, cells };
            let mut seen = Vec::new();
            let mut held = Vec::new();
            for (row, column, value) in &grid {
                seen.push((row, column, *value));
                held.push(value);
            }
            let again = (&grid).into_iter().count().min(held.len());
            let diagonal: i64 = (&grid).into_iter()
                .filter(|(row, column, _)| row == column)
                .map(|(_, _, value)| *value)
                .sum();
            let text = Grid { width, cells: words };
            let mut owned = Vec::new();
            for word in text {
                owned.push(word);
            }
            (seen, again, diagonal, owned)
        })
    }));
}
```

### Editorial
The borrowed iterator needs a named type, because `type IntoIter` must be written out. `Cells` is that type: a reference and a position. The standard library does the same. `Vec<T>` has `std::slice::Iter` for the borrowed loop and `std::vec::IntoIter` for the owned one.

The line `let grid = self.grid;` matters. `next` receives `&mut self` with some short lifetime. Reaching the cell as `self.grid.cells.get(...)` would still compile here, because `self.grid` is a shared reference that Rust copies out automatically. Writing the copy explicitly shows where the long lifetime comes from. The item borrows from the grid, not from the iterator, so the grader can keep every yielded reference in a vector while it goes on calling `next`. An iterator over `&mut` cells cannot be written this way, since two live mutable references to the grid would exist. That one needs `split_first_mut` or `std::slice::IterMut` underneath.

`get(self.index)?` handles the end, an empty grid and a ragged last row with the same line. Once the index is past the end it stays there, so the iterator keeps returning `None`.

The owned implementation delegates to the vector. Reuse the standard iterators whenever the order you want is the storage order. You get `size_hint`, `DoubleEndedIterator` and `ExactSizeIterator` without writing them.

```rust
struct Grid<T> {
    width: usize,
    cells: Vec<T>,
}

struct Cells<'a, T> {
    grid: &'a Grid<T>,
    index: usize,
}

impl<'a, T> Iterator for Cells<'a, T> {
    type Item = (usize, usize, &'a T);

    fn next(&mut self) -> Option<Self::Item> {
        let grid = self.grid;
        let value = grid.cells.get(self.index)?;
        let row = self.index / grid.width;
        let column = self.index % grid.width;
        self.index += 1;
        Some((row, column, value))
    }
}

impl<'a, T> IntoIterator for &'a Grid<T> {
    type Item = (usize, usize, &'a T);
    type IntoIter = Cells<'a, T>;

    fn into_iter(self) -> Self::IntoIter {
        Cells { grid: self, index: 0 }
    }
}

impl<T> IntoIterator for Grid<T> {
    type Item = T;
    type IntoIter = std::vec::IntoIter<T>;

    fn into_iter(self) -> Self::IntoIter {
        self.cells.into_iter()
    }
}
```

# 24 · Newtypes, Deref and conversion traits
Wrap a value to enforce an invariant, lend its contents through Deref and accept flexible arguments with AsRef, Borrow and Into.

## Newtypes, Deref, AsRef and Borrow
id: newtype_deref
minutes: 11
summary: Wrap a String in a type that guarantees validity and still passes wherever a &str is expected.
concepts: newtype, Deref, deref coercion, AsRef, Borrow, From, Into

A newtype is a struct with one field. It costs nothing at runtime and gives the compiler a new name to check. Here `Email` can only be built by `parse`, so every `Email` in the program is known to be valid.

```rust
use std::borrow::Borrow;
use std::collections::HashMap;
use std::ops::Deref;
use std::path::Path;

struct Email(String);

impl Email {
    fn parse(text: &str) -> Option<Email> {
        let (user, host) = text.split_once('@')?;
        (!user.is_empty() && host.contains('.')).then(|| Email(text.to_lowercase()))
    }

    fn host(&self) -> &str {
        &self.0[self.0.find('@').unwrap() + 1..]
    }
}

impl Deref for Email {
    type Target = str;
    fn deref(&self) -> &str {
        &self.0
    }
}

impl AsRef<str> for Email {
    fn as_ref(&self) -> &str {
        &self.0
    }
}

impl From<Email> for String {
    fn from(email: Email) -> String {
        email.0
    }
}

fn shout(text: &str) -> String {
    text.to_uppercase()
}

fn extension<P: AsRef<Path>>(path: P) -> Option<String> {
    Some(path.as_ref().extension()?.to_str()?.to_string())
}

fn width<S: AsRef<str>>(text: S) -> usize {
    text.as_ref().chars().count()
}

fn key_length<K: Borrow<str>>(key: K) -> usize {
    key.borrow().len()
}

fn main() {
    assert!(Email::parse("nobody").is_none());
    let email = Email::parse("Ada@Example.org").unwrap();
    assert_eq!(email.host(), "example.org");

    assert_eq!(email.len(), 15);
    assert!(email.starts_with("ada"));
    assert_eq!(shout(&email), "ADA@EXAMPLE.ORG");

    assert_eq!(width(&email), 15);
    assert_eq!(width("café"), 4);
    assert_eq!(extension("notes/todo.txt").as_deref(), Some("txt"));
    assert_eq!(extension(String::from("Makefile")), None);

    let mut ages: HashMap<String, u32> = HashMap::new();
    ages.insert("ada".to_string(), 36);
    assert_eq!(ages.get("ada"), Some(&36));
    assert_eq!(key_length(String::from("ada")) + key_length("bob"), 6);

    let owned: String = email.into();
    assert_eq!(owned, "ada@example.org");
}
```

**Deref coercion.** `Email` has no `len` method. When method lookup fails on `Email`, the compiler tries `*email`, which is a `str`, and finds `str::len`. The same rule converts `&email` to `&str` at the call to `shout`. This is how `&String` becomes `&str`, `&Vec<T>` becomes `&[T]` and `&Box<T>` becomes `&T`.

Implement `Deref` for a type that behaves like a pointer to, or a restricted view of, its target. The newtype here exposes every read-only `str` method and no way to change the text, so the invariant holds. Implementing `DerefMut` to `String` would let any caller `clear()` the address and break it. Do not use `Deref` to imitate inheritance between unrelated structs: the coercion is invisible at the call site and confuses readers.

| Trait | Signature of the conversion | Use it when |
|---|---|---|
| `Deref` | `&Email` to `&str`, applied automatically | The type is a smart pointer or a transparent wrapper |
| `AsRef<T>` | `&self` to `&T`, called explicitly | A function wants to accept several argument types cheaply |
| `Borrow<T>` | `&self` to `&T`, with equal `Eq`, `Ord` and `Hash` | A collection looks up an owned key by its borrowed form |
| `From` / `Into` | An owned value to another owned value | The conversion consumes or allocates |

**`AsRef` in signatures.** `extension` accepts `&str`, `String`, `PathBuf` and `&Path` because each implements `AsRef<Path>`. The standard library's file functions are declared this way. Keep the generic function small or have it call a non-generic inner function, since each argument type compiles its own copy.

**`Borrow` and map keys.** `HashMap<String, u32>::get` is declared for any `Q` where `String: Borrow<Q>`. That is why `ages.get("ada")` takes a `&str` and no `String` is allocated for the lookup. `Borrow` carries a promise that `AsRef` does not: the borrowed form hashes and compares exactly like the owned one.

**`From` gives you `Into`.** Implementing `From<Email> for String` makes `email.into()` work through a blanket implementation. Implement `From`, and accept `impl Into<T>` in function arguments.

## Keep a vector sorted behind a newtype
id: sorted_vec
summary: Wrap Vec in a type that preserves sorted order and exposes read-only slice methods through Deref.
difficulty: medium
minutes: 20
concepts: newtype, invariants, Deref, From, partition_point, binary search

`SortedVec<T>` owns a vector that is always in ascending order. Because the field is private to your code and no method hands out `&mut` access, the order cannot be broken from outside.

Implement:

- `From<Vec<T>>`, which sorts the given vector.
- `insert(&mut self, value) -> usize`, which places the value after any equal elements and returns its index.
- `contains(&self, value: &T) -> bool` using binary search.
- `Deref<Target = [T]>`, so callers get `len`, `first`, `iter`, indexing and every other read-only slice method.
- `into_inner(self) -> Vec<T>`.

Starting from `[5, 1, 3]`, inserting 3 returns index 2 and inserting 0 returns index 0. The contents are then `[0, 1, 3, 3, 5]`. The grader reads the result through slice methods.

### Hints
- partition_point(|x| x <= &value) returns the index just past the last element that is less than or equal to value.
- binary_search returns Ok for a match. An inherent method named contains takes priority over the slice method found through Deref.

### Starter
```rust
use std::ops::Deref;

struct SortedVec<T>(Vec<T>);

impl<T: Ord> From<Vec<T>> for SortedVec<T> {
    fn from(items: Vec<T>) -> Self {
        SortedVec(items)
    }
}

impl<T: Ord> SortedVec<T> {
    fn insert(&mut self, value: T) -> usize {
        self.0.push(value);
        self.0.len() - 1
    }

    fn contains(&self, value: &T) -> bool {
        false
    }

    fn into_inner(self) -> Vec<T> {
        self.0
    }
}

impl<T> Deref for SortedVec<T> {
    type Target = [T];
    fn deref(&self) -> &[T] {
        &[]
    }
}
```

### Solution
```rust
use std::ops::Deref;

struct SortedVec<T>(Vec<T>);

impl<T: Ord> From<Vec<T>> for SortedVec<T> {
    fn from(mut items: Vec<T>) -> Self {
        items.sort();
        SortedVec(items)
    }
}

impl<T: Ord> SortedVec<T> {
    fn insert(&mut self, value: T) -> usize {
        let index = self.0.partition_point(|x| x <= &value);
        self.0.insert(index, value);
        index
    }

    fn contains(&self, value: &T) -> bool {
        self.0.binary_search(value).is_ok()
    }

    fn into_inner(self) -> Vec<T> {
        self.0
    }
}

impl<T> Deref for SortedVec<T> {
    type Target = [T];
    fn deref(&self) -> &[T] {
        &self.0
    }
}
```

### Files
```python file=problem.py
import bisect

from gymkit.spec import Problem


def reference(start, ops):
    items, out = sorted(start), []
    for op, value in ops:
        if op == 0:
            index = bisect.bisect_right(items, value)
            items.insert(index, value)
            out.append(index)
        else:
            out.append(int(value in items))
    return [out, items, [len(items), items[0] if items else 0, items[-1] if items else 0]]


def cases():
    mixed = [(0, (i * 7919) % 1000 - 500) if i % 3 else (1, (i * 31) % 1000 - 500) for i in range(6000)]
    return [{"start": s, "ops": o} for s, o in [
        ([5, 1, 3], [(0, 3), (0, 0)]), ([], []), ([], [(1, 4), (0, 4), (1, 4), (1, 5)]),
        ([2, 2, 2], [(0, 2), (0, 1), (0, 3), (1, 2)]), ([9, -9], [(0, -2147483648), (0, 2147483647), (1, 0)]),
        ([1, 2, 3, 4], [(1, 0), (1, 1), (1, 4), (1, 5)]), ([3, 1, 2], mixed)]]


def build():
    return Problem(slug="sorted_vec", title="Keep a vector sorted behind a newtype", difficulty="medium",
                   summary="newtype, invariants, Deref, From, partition_point, binary search", params=["start", "ops"],
                   reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let start: Vec<i32> = gym_io::arg(args, 0);
        let ops: Vec<(i32, i32)> = gym_io::arg(args, 1);
        gym_io::timed(move || {
            let mut sorted = SortedVec::from(start);
            let out: Vec<i64> = ops.iter().map(|&(op, value)| {
                if op == 0 { sorted.insert(value) as i64 } else { sorted.contains(&value) as i64 }
            }).collect();
            // Read-only slice methods arrive through Deref.
            let summary = (sorted.len(), sorted.first().copied().unwrap_or(0), sorted.iter().next_back().copied().unwrap_or(0));
            assert!(sorted.windows(2).all(|pair| pair[0] <= pair[1]), "the contents are not sorted");
            (out, sorted.into_inner(), summary)
        })
    }));
}
```

### Editorial
The type has one job: after any sequence of calls the vector is sorted. `From` establishes that once, and `insert` preserves it by choosing the position before it writes. `partition_point` needs the slice to be partitioned by the predicate, which sorted order guarantees. Using `<=` puts a new value after its equals, so equal elements keep their insertion order.

`Deref` targets `[T]` and not `Vec<T>`. A slice has no `push`, so nothing reachable through the coercion can reorder or resize the storage. There is deliberately no `DerefMut`: `sorted[0] = 99` would break the invariant, and the compiler now rejects it.

Both `SortedVec` and `[T]` have a method named `contains`. Method lookup checks the type itself before it follows `Deref`, so `sorted.contains(&x)` runs the binary search in O(log n). The linear slice method stays available as `(*sorted).contains(&x)`.

`insert` still shifts later elements, which is O(n). A `BTreeSet` or a heap is the better structure when inserts dominate. A sorted vector wins when reads dominate and cache locality matters.

```rust
use std::ops::Deref;

struct SortedVec<T>(Vec<T>);

impl<T: Ord> From<Vec<T>> for SortedVec<T> {
    fn from(mut items: Vec<T>) -> Self {
        items.sort();
        SortedVec(items)
    }
}

impl<T: Ord> SortedVec<T> {
    fn insert(&mut self, value: T) -> usize {
        let index = self.0.partition_point(|x| x <= &value);
        self.0.insert(index, value);
        index
    }

    fn contains(&self, value: &T) -> bool {
        self.0.binary_search(value).is_ok()
    }

    fn into_inner(self) -> Vec<T> {
        self.0
    }
}

impl<T> Deref for SortedVec<T> {
    type Target = [T];
    fn deref(&self) -> &[T] {
        &self.0
    }
}
```

# 25 · Interior mutability and one-time initialization
Change state through a shared reference with Cell and RefCell, and compute a value once with OnceCell and OnceLock.

## Cell, RefCell, OnceCell and OnceLock
id: cell_types
minutes: 11
summary: Count, cache and log through &self by choosing the cell type whose rule fits each field.
concepts: interior mutability, Cell, RefCell, OnceCell, OnceLock, static

The borrow rule says many readers or one writer. Sometimes a method is logically read-only yet must record something: a counter, a cache or a log. The cell types move the rule from the reference to the field, each with a different check.

```rust
use std::cell::{Cell, OnceCell, RefCell};
use std::sync::OnceLock;

struct Page {
    body: String,
    views: Cell<u32>,
    words: OnceCell<usize>,
    log: RefCell<Vec<String>>,
}

impl Page {
    fn new(body: &str) -> Page {
        Page {
            body: body.to_string(),
            views: Cell::new(0),
            words: OnceCell::new(),
            log: RefCell::new(Vec::new()),
        }
    }

    fn view(&self) -> &str {
        self.views.set(self.views.get() + 1);
        &self.body
    }

    fn words(&self) -> usize {
        *self.words.get_or_init(|| {
            self.log.borrow_mut().push("counted words".to_string());
            self.body.split_whitespace().count()
        })
    }
}

fn settings() -> &'static Vec<&'static str> {
    static SETTINGS: OnceLock<Vec<&'static str>> = OnceLock::new();
    SETTINGS.get_or_init(|| "fast,quiet".split(',').collect())
}

fn main() {
    let page = Page::new("to be or not to be");
    let shared = &page;
    assert_eq!(shared.view().len(), 18);
    shared.view();
    assert_eq!(page.views.get(), 2);

    assert_eq!(page.words(), 6);
    assert_eq!(page.words(), 6);
    assert_eq!(page.log.borrow().len(), 1);

    let reader = page.log.borrow();
    assert!(page.log.try_borrow_mut().is_err());
    drop(reader);
    page.log.borrow_mut().clear();

    assert_eq!(settings().len(), 2);
    assert!(std::ptr::eq(settings(), settings()));
}
```

| Type | How you read and write | What is checked, and when | Shareable across threads |
|---|---|---|---|
| `Cell<T>` | `get` copies the value out, `set` and `replace` move one in | Nothing. No reference to the inside ever exists. | No |
| `RefCell<T>` | `borrow` and `borrow_mut` return guards | Many readers or one writer, at runtime. A violation panics. | No |
| `OnceCell<T>` | `get_or_init` runs a closure the first time | Written at most once, then shared freely | No |
| `OnceLock<T>` | Same as `OnceCell` | Same, with other threads waiting during initialization | Yes |
| `Mutex<T>`, `RwLock<T>` | `lock`, `read`, `write` return guards | Exclusive access, by blocking | Yes |

**`Cell` for small copyable values.** `views.get()` returns a copy and `set` overwrites. Since you can never hold a reference into a `Cell`, there is nothing to invalidate and no runtime check.

**`RefCell` for values you must borrow.** A vector cannot be copied out cheaply, so `RefCell` lends it and counts the loans. The guard returned by `borrow()` is a live reader until it is dropped. The program shows this with `try_borrow_mut`, which reports the conflict as an error. Calling `borrow_mut()` there would panic. Keep each guard in the smallest scope that works, and never hold one across a call that might borrow the same cell again.

**Initialize once.** `words()` counts on the first call and returns the stored number afterwards. The log proves the closure ran one time. `OnceLock` is the thread-safe form and can live in a `static`, which is the standard way to build a global that needs runtime work. `settings()` returns the same address on every call. Since Rust 1.80, `std::sync::LazyLock` wraps the same idea with the closure given at the declaration.

All of these are built on `UnsafeCell<T>`, the one type the compiler allows to be mutated behind a shared reference. Chapter 31 uses it directly.

Interior mutability hides a write from the type system, so use it for bookkeeping that callers should not see. If a caller would be surprised that a `&self` method changed what later calls return, take `&mut self` instead.

## Cache Collatz step counts behind &self
id: memo_steps
summary: Memoize a recursive calculation in a RefCell so a method that takes &self can reuse earlier work.
difficulty: medium
minutes: 20
concepts: RefCell, HashMap, memoization, borrow guards

The Collatz rule maps an even number n to n / 2 and an odd number to 3n + 1. `steps(n)` is the number of applications needed to reach 1, so `steps(1)` is 0 and `steps(6)` is 8.

Implement `Collatz` with a cache that `steps(&self, n)` fills in. After a call, the cache must hold the step count of every number on the path from `n` down to 1, including both ends. `cached(&self)` returns the number of entries. A number that is already cached ends the walk: its path is not followed again.

A new `Collatz` has an empty cache. After `steps(6)` it holds the nine numbers 6, 3, 10, 5, 16, 8, 4, 2, 1. A following `steps(12)` returns 9 and adds only 12. Every `n` is at least 1, and all intermediate values fit in `u64`.

### Hints
- Walk forward and remember the uncached numbers in a Vec. Stop at 1 or at the first cached number.
- Then walk the Vec backwards, adding one step for each number, and insert as you go.
- Take each borrow in its own statement. A guard that is still alive when you call borrow_mut panics.

### Starter
```rust
use std::cell::RefCell;
use std::collections::HashMap;

struct Collatz {
    cache: RefCell<HashMap<u64, u32>>,
}

impl Collatz {
    fn new() -> Collatz {
        Collatz { cache: RefCell::new(HashMap::new()) }
    }

    fn steps(&self, n: u64) -> u32 {
        0
    }

    fn cached(&self) -> usize {
        self.cache.borrow().len()
    }
}
```

### Solution
```rust
use std::cell::RefCell;
use std::collections::HashMap;

struct Collatz {
    cache: RefCell<HashMap<u64, u32>>,
}

impl Collatz {
    fn new() -> Collatz {
        Collatz { cache: RefCell::new(HashMap::new()) }
    }

    fn steps(&self, n: u64) -> u32 {
        let mut path = Vec::new();
        let mut current = n;
        let mut known = loop {
            let hit = self.cache.borrow().get(&current).copied();
            match hit {
                Some(steps) => break steps,
                None if current == 1 => {
                    self.cache.borrow_mut().insert(1, 0);
                    break 0;
                }
                None => {
                    path.push(current);
                    current = if current % 2 == 0 { current / 2 } else { 3 * current + 1 };
                }
            }
        };
        let mut cache = self.cache.borrow_mut();
        for &value in path.iter().rev() {
            known += 1;
            cache.insert(value, known);
        }
        known
    }

    fn cached(&self) -> usize {
        self.cache.borrow().len()
    }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(queries):
    cache, out = {}, []
    for n in queries:
        path, current = [], n
        while current not in cache and current != 1:
            path.append(current)
            current = current // 2 if current % 2 == 0 else 3 * current + 1
        cache.setdefault(1, 0)
        known = cache[current]
        for value in reversed(path):
            known += 1
            cache[value] = known
        out.append([known, len(cache)])
    return out


def cases():
    return [{"queries": q} for q in [
        [6, 12], [1], [], [1, 1, 2, 2], [27], [27, 27, 54, 9], [7, 3, 5, 16, 1],
        [837799, 626331, 837799], list(range(1, 3001)), list(range(3000, 0, -7))]]


def build():
    return Problem(slug="memo_steps", title="Cache Collatz step counts behind &self", difficulty="medium",
                   summary="RefCell, HashMap, memoization, borrow guards", params=["queries"], reference=reference,
                   functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let queries: Vec<u64> = gym_io::arg(args, 0);
        gym_io::timed(move || {
            let collatz = Collatz::new();
            // Two shared references are in use at once, so steps must take &self.
            let (a, b) = (&collatz, &collatz);
            queries.iter().enumerate().map(|(i, &n)| {
                let steps = if i % 2 == 0 { a.steps(n) } else { b.steps(n) };
                (steps, collatz.cached())
            }).collect::<Vec<_>>()
        })
    }));
}
```

### Editorial
The method has two phases. The first walks forward until it meets a number whose count is known and collects the unknown numbers on the way. The second walks that list backwards. Each number is one step further from 1 than the number after it.

Look at where each guard dies. `self.cache.borrow().get(&current).copied()` creates a read guard and drops it at the end of the statement, because `copied` turns the borrowed count into a plain `u32`. The `match` that follows can then call `borrow_mut`. Writing `match self.cache.borrow().get(&current)` instead keeps the guard alive for the whole `match`, and the `insert` inside it panics with "already borrowed". The compiler cannot warn you about this. It is the price of moving the check to runtime.

The second phase takes one mutable guard for the whole loop, which is cheaper than borrowing per insert and safe because nothing else runs in between.

A recursive version is shorter but must release every guard before it recurses, and it uses stack depth equal to the path length. The path for 837799 has 524 steps, which is fine. The explicit vector works for any input.

```rust
use std::cell::RefCell;
use std::collections::HashMap;

struct Collatz {
    cache: RefCell<HashMap<u64, u32>>,
}

impl Collatz {
    fn new() -> Collatz {
        Collatz { cache: RefCell::new(HashMap::new()) }
    }

    fn steps(&self, n: u64) -> u32 {
        let mut path = Vec::new();
        let mut current = n;
        let mut known = loop {
            let hit = self.cache.borrow().get(&current).copied();
            match hit {
                Some(steps) => break steps,
                None if current == 1 => {
                    self.cache.borrow_mut().insert(1, 0);
                    break 0;
                }
                None => {
                    path.push(current);
                    current = if current % 2 == 0 { current / 2 } else { 3 * current + 1 };
                }
            }
        };
        let mut cache = self.cache.borrow_mut();
        for &value in path.iter().rev() {
            known += 1;
            cache.insert(value, known);
        }
        known
    }

    fn cached(&self) -> usize {
        self.cache.borrow().len()
    }
}
```

# 26 · Lifetimes in depth
Store references in structs, return data that outlives the value you got it from and write bounds for closures that accept any lifetime.

## Structs that hold references
id: struct_lifetimes
minutes: 11
summary: Give a struct a lifetime parameter and choose which lifetime each method returns.
concepts: lifetime parameters, elision, 'static, multiple lifetimes, zero-copy

A struct that stores a reference must say how long the referenced data lives. The parameter `'a` on `Words<'a>` reads: a `Words` value cannot outlive the text it points into.

```rust
struct Words<'a> {
    rest: &'a str,
}

impl<'a> Words<'a> {
    fn new(text: &'a str) -> Words<'a> {
        Words { rest: text.trim_start() }
    }

    fn next_word(&mut self) -> Option<&'a str> {
        if self.rest.is_empty() {
            return None;
        }
        let end = self.rest.find(char::is_whitespace).unwrap_or(self.rest.len());
        let (word, tail) = self.rest.split_at(end);
        self.rest = tail.trim_start();
        Some(word)
    }

    fn peek(&self) -> &str {
        self.rest.split_whitespace().next().unwrap_or("")
    }
}

struct Highlight<'t, 'p> {
    text: &'t str,
    pattern: &'p str,
}

impl<'t, 'p> Highlight<'t, 'p> {
    fn first(&self) -> Option<&'t str> {
        let start = self.text.find(self.pattern)?;
        Some(&self.text[start..start + self.pattern.len()])
    }
}

fn banner() -> &'static str {
    "ready"
}

fn main() {
    let text = String::from("  borrow checker  rules ");
    let first;
    let second;
    {
        let mut words = Words::new(&text);
        first = words.next_word().unwrap();
        assert_eq!(words.peek(), "checker");
        second = words.next_word().unwrap();
    }
    assert_eq!((first, second), ("borrow", "checker"));

    let found;
    {
        let pattern = String::from("check");
        let highlight = Highlight { text: &text, pattern: &pattern };
        found = highlight.first();
    }
    assert_eq!(found, Some("check"));
    assert_eq!(banner().len(), 5);
}
```

**Two lifetimes are in play in every method.** One is the borrow of the struct itself, the `&self` or `&mut self`. The other is `'a`, the life of the text. `next_word` returns `Option<&'a str>`: the word points into the text and has nothing to do with the tokenizer. That is why `first` and `second` are still valid after `words` is gone, and why calling `peek` while `first` is alive is allowed.

**Elision picks the other one.** When a method takes `&self` and you write no lifetime on the result, the compiler ties the result to the borrow of `self`. `peek` is declared that way. Its result must be used before the next `&mut` call on the tokenizer, even though the bytes it points to live longer. This is always safe and sometimes too strict. The three elision rules are:

1. Each elided input reference gets its own lifetime.
2. If there is exactly one input lifetime, the output uses it.
3. If one input is `&self` or `&mut self`, the output uses that lifetime.

Change the result of `next_word` to `Option<&str>`. Rule 3 now ties `first` to the mutable borrow of `words`, and the compiler reports E0502 at `words.peek()` and E0499 at the second `next_word`. Nothing about the function body changed. The signature alone decides what callers may do.

**Separate lifetimes for separate sources.** `Highlight` borrows a text and a pattern. With two parameters, `first` can promise a result that depends only on the text. The pattern is dropped at the end of the inner block and `found` stays valid. With a single parameter for both fields, the result would be limited to the shorter of the two borrows and the program would be rejected with E0597.

**`'static`** is the lifetime of the whole program. String literals and `static` items have it. As a bound, `T: 'static` means the type holds no references that could expire. An owned `String` satisfies it. It does not mean the value lives forever.

A lifetime parameter never changes how long anything lives. It describes a relationship the caller must respect, and the compiler checks each call against it.

## Parse settings without copying them
id: borrowed_config
summary: Build a table of string slices that point into the input and return values that outlive the table.
difficulty: medium
minutes: 22
concepts: lifetime parameters, zero-copy parsing, split_once, trim

`Config<'a>` holds key and value slices that borrow from one input text. Nothing is copied.

`Config::parse(text)` reads the text line by line:

- Remove surrounding whitespace from the line. Skip it if it is empty or starts with `#`.
- Split at the first `=`. Skip the line if there is none.
- Trim the key and the value. Skip the line if the key is empty. An empty value is allowed.

`get(key)` returns the value of the last line that set `key`, or `None`. The returned slice must have the lifetime of the text so the caller can keep it after the `Config` is dropped. The grader does exactly that.

For the text `name = gym\n# note\nport=80\nname= hub = 2` the grader expects `get("name")` to be `hub = 2`, `get("port")` to be `80` and `get("host")` to be `None`.

### Hints
- Store Vec<(&'a str, &'a str)>. str::lines, trim and split_once all return slices of their input.
- Write the result of get as Option<&'a str>. With an elided lifetime it would borrow from the Config.
- Search the pairs from the back to find the last assignment.

### Starter
```rust
struct Config<'a> {
    pairs: Vec<(&'a str, &'a str)>,
}

impl<'a> Config<'a> {
    fn parse(text: &'a str) -> Config<'a> {
        Config { pairs: Vec::new() }
    }

    fn get(&self, key: &str) -> Option<&'a str> {
        None
    }
}
```

### Solution
```rust
struct Config<'a> {
    pairs: Vec<(&'a str, &'a str)>,
}

impl<'a> Config<'a> {
    fn parse(text: &'a str) -> Config<'a> {
        let mut pairs = Vec::new();
        for line in text.lines() {
            let line = line.trim();
            if line.is_empty() || line.starts_with('#') {
                continue;
            }
            let Some((key, value)) = line.split_once('=') else {
                continue;
            };
            let key = key.trim();
            if !key.is_empty() {
                pairs.push((key, value.trim()));
            }
        }
        Config { pairs }
    }

    fn get(&self, key: &str) -> Option<&'a str> {
        self.pairs.iter().rev().find(|(k, _)| *k == key).map(|&(_, value)| value)
    }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(text, keys):
    table = {}
    for line in text.split("\n"):
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        if key.strip():
            table[key.strip()] = value.strip()
    return [table.get(k) for k in keys]


def cases():
    big = "\n".join("key%d = value %d" % (i % 300, i) for i in range(2000))
    return [{"text": t, "keys": k} for t, k in [
        ("name = gym\n# note\nport=80\nname= hub = 2", ["name", "port", "host"]),
        ("", ["a", ""]),
        ("   \n\n# only = comments\n", ["only", "# only"]),
        ("a=1\r\nb = 2\r\n  c=  \r\n", ["a", "b", "c", "d"]),
        ("=novalue\n = x\nkey\nkey=\n", ["", "key", "novalue"]),
        ("path = /usr/bin\n  #path = /tmp\npath=/opt # trailing", ["path", "#path"]),
        ("ключ = значение\narrow = → = to", ["ключ", "arrow", "to"]),
        ("a = 1\nA = 2\na  b = 3", ["a", "A", "a  b", "a b"]),
        (big, ["key0", "key299", "key300", "value"])]]


def build():
    return Problem(slug="borrowed_config", title="Parse settings without copying them", difficulty="medium",
                   summary="lifetime parameters, zero-copy parsing, split_once, trim", params=["text", "keys"],
                   reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let text: String = gym_io::arg(args, 0);
        let keys: Vec<String> = gym_io::arg(args, 1);
        gym_io::timed(move || {
            // The values are used after the Config is dropped: they must borrow from the text.
            let values: Vec<Option<&str>> = {
                let config = Config::parse(&text);
                keys.iter().map(|key| config.get(key)).collect()
            };
            let (start, end) = (text.as_ptr() as usize, text.as_ptr() as usize + text.len());
            for value in values.iter().flatten() {
                let at = value.as_ptr() as usize;
                assert!(start <= at && at + value.len() <= end, "a value was copied out of the text");
            }
            values.into_iter().map(|v| v.map(str::to_string)).collect::<Vec<_>>()
        })
    }));
}
```

### Editorial
Every method used in `parse` returns a slice of its argument: `lines`, `trim`, `split_once`. The slices keep the lifetime `'a` of the text, so they can be stored in the vector without a single allocation for the strings. Only the vector of pairs is allocated.

The signature of `get` carries the lesson. `&self` is a short borrow of the table. The result is `Option<&'a str>`, a borrow of the text. The harness collects results inside a block and uses them after `config` is dropped at the closing brace. With an elided result lifetime the same body would compile, and the harness would fail with E0597 because the values would be tied to `config`.

`find` on the reversed iterator returns the last assignment. The pattern `|&(_, value)| value` copies the `&'a str` out of the tuple. Copying a reference is free and keeps its original lifetime.

`let ... else` handles the line without `=` in one statement and leaves `key` and `value` in scope for the rest of the loop body.

Zero-copy parsing has a cost: the text must stay alive and unchanged for as long as any value is in use. When the input comes from a buffer that is reused for the next read, copy what you keep.

```rust
struct Config<'a> {
    pairs: Vec<(&'a str, &'a str)>,
}

impl<'a> Config<'a> {
    fn parse(text: &'a str) -> Config<'a> {
        let mut pairs = Vec::new();
        for line in text.lines() {
            let line = line.trim();
            if line.is_empty() || line.starts_with('#') {
                continue;
            }
            let Some((key, value)) = line.split_once('=') else {
                continue;
            };
            let key = key.trim();
            if !key.is_empty() {
                pairs.push((key, value.trim()));
            }
        }
        Config { pairs }
    }

    fn get(&self, key: &str) -> Option<&'a str> {
        self.pairs.iter().rev().find(|(k, _)| *k == key).map(|&(_, value)| value)
    }
}
```

## Closures, trait objects and lifetimes
id: closure_lifetimes
minutes: 10
summary: Return a closure that borrows, box a closure that owns its state and require a callback to work for every lifetime.
concepts: impl Fn, Box<dyn FnMut>, higher-ranked trait bounds, 'static, move

A closure is a struct the compiler writes for you. Its fields are the captured variables. If a field is a reference, the closure type has a lifetime, exactly like `Words<'a>` in the previous lesson.

```rust
fn make_prefixer<'a>(prefix: &'a str) -> impl Fn(&str) -> String + 'a {
    move |name| format!("{prefix}{name}")
}

fn boxed_counter() -> Box<dyn FnMut() -> u32> {
    let mut count = 0;
    Box::new(move || {
        count += 1;
        count
    })
}

fn apply_to_all<F>(lines: &[String], pick: F) -> Vec<&str>
where
    F: for<'x> Fn(&'x str) -> &'x str,
{
    lines.iter().map(|line| pick(line)).collect()
}

fn first_word(line: &str) -> &str {
    line.split_whitespace().next().unwrap_or("")
}

fn spawn_debug<T: std::fmt::Debug + Send + 'static>(value: T) -> std::thread::JoinHandle<String> {
    std::thread::spawn(move || format!("{value:?}"))
}

fn main() {
    let greeting;
    {
        let prefix = String::from("Dr. ");
        let hello = make_prefixer(&prefix);
        greeting = hello("Hopper");
    }
    assert_eq!(greeting, "Dr. Hopper");

    let mut next = boxed_counter();
    assert_eq!((next(), next()), (1, 2));

    let lines = vec![String::from("alpha beta"), String::from("  gamma")];
    assert_eq!(apply_to_all(&lines, first_word), ["alpha", "gamma"]);
    assert_eq!(apply_to_all(&lines, |line| line.trim()), ["alpha beta", "gamma"]);

    assert_eq!(spawn_debug(vec![1, 2]).join().unwrap(), "[1, 2]");
}
```

**A returned closure that borrows.** `make_prefixer` captures `prefix`, a `&'a str`. The return type `impl Fn(&str) -> String + 'a` says the closure is valid for at most `'a`. Leave out `+ 'a` and edition 2021 rejects the function with E0700, because the hidden type would capture a lifetime the signature does not mention. The closure produces an owned `String`, so `greeting` outlives the prefix.

**A boxed closure that owns.** `move` transfers `count` into the closure. Nothing is borrowed, so the closure is `'static`. A `Box<dyn FnMut() -> u32>` with no lifetime written means `+ 'static`. To box a borrowing closure you would write `Box<dyn Fn(&str) -> String + 'a>`. Use the box when you need to store closures of different types in one collection or struct field. Use `impl Fn` when one type is returned and you want the call inlined.

**A bound for every lifetime.** `apply_to_all` calls `pick` on lines it borrows inside the function. The caller cannot name those lifetimes. The bound `for<'x> Fn(&'x str) -> &'x str` is a higher-ranked trait bound: `pick` must accept a slice of any lifetime and return a slice of that same lifetime. `first_word` qualifies, and so does a closure that trims. A function that returned a `&'static str` it found elsewhere would qualify too. A closure that returned a slice of some other local string would not.

You write `for<'x>` rarely, because `F: Fn(&str) -> &str` expands to exactly this through the elision rules. Knowing the expanded form helps when an error message prints it.

**Threads need `'static`.** `thread::spawn` may outlive its caller, so everything the closure captures must be free of expiring borrows. `spawn_debug` states that in its bound and moves the value in. To lend local data to a thread, use `thread::scope` from chapter 9.

## Variance: when a longer lifetime may stand in for a shorter one
id: variance
minutes: 11
summary: Shared references accept a longer-lived value where a shorter one is expected. Anything you can write through must match the lifetime exactly.
concepts: variance, covariance, invariance, subtyping, 'static, &mut, Cell

You pass a `&'static str` to functions that ask for a short-lived `&'a str` every day and the compiler never complains. Try the same with a `&mut &'static str` and it refuses. Both behaviors follow from one rule, called variance, and it explains many lifetime errors that look arbitrary at first.

```rust
use std::cell::Cell;

fn pick<'a>(a: &'a str, b: &'a str) -> &'a str {
    if a.len() >= b.len() { a } else { b }
}

fn store<'a>(slot: &mut &'a str, value: &'a str) {
    *slot = value;
}

struct Reader<'a> {
    text: &'a str,
}

struct Slot<'a> {
    current: Cell<&'a str>,
}

fn shorten<'short>(reader: Reader<'static>, _limit: &'short str) -> Reader<'short> {
    reader
}

fn count(text: &str) -> usize {
    text.len()
}

fn main() {
    let fixed: &'static str = "static";
    let local = String::from("local text");

    let winner = pick(fixed, &local);
    assert_eq!(winner, "local text");

    let mut slot: &str = &local;
    store(&mut slot, fixed);
    assert_eq!(slot, "static");

    let reader = shorten(Reader { text: fixed }, &local);
    assert_eq!(reader.text, "static");

    let cell = Slot { current: Cell::new(fixed) };
    cell.current.set("other");
    assert_eq!(cell.current.get(), "other");

    let only_static: fn(&'static str) -> usize = count;
    assert_eq!(only_static(fixed), 6);
}
```

**Longer is a subtype of shorter.** `pick` wants two references with the same lifetime `'a`. The call passes one that lives forever and one that lives until the end of `main`. The compiler shortens the first to match. That is always safe for a shared reference: a value that is valid for longer than required is valid for as long as required. Types that allow this are **covariant** in the lifetime. `Reader<'a>` holds only a shared reference, so it is covariant too, and `shorten` may return a `Reader<'static>` as a `Reader<'short>`.

**Writing changes the rule.** `store` writes `value` into the slot. In the program, the slot is a `&str` that borrows `local`, and storing the longer-lived `fixed` in it is fine. Now change `let mut slot: &str = &local;` to `let mut slot: &'static str = fixed;` and the call to `store(&mut slot, &local);`. If the compiler shortened the type behind `&mut`, the function would put a reference to `local` into a variable that promises `'static`. Instead it reports E0597: `local` does not live long enough. `&mut T` is **invariant** in `T`. The type behind it must match exactly.

| Type | Variance |
|---|---|
| `&'a T` | Covariant in `'a` and in `T` |
| `&'a mut T` | Covariant in `'a`, invariant in `T` |
| `Box<T>`, `Vec<T>`, `Option<T>` | Covariant in `T` |
| `Cell<T>`, `RefCell<T>`, `Mutex<T>` | Invariant in `T` |
| `*const T` | Covariant in `T` |
| `*mut T` | Invariant in `T` |
| `fn(T) -> U` | Contravariant in `T`, covariant in `U` |

Interior mutability counts as writing. `Slot<'a>` contains a `Cell<&'a str>`, so it is invariant in `'a`. A copy of `shorten` for `Slot` does not compile, and the note in the error says so in plain words: the struct `Slot<'a>` is invariant over the parameter `'a`.

**Function arguments run the other way.** `count` accepts a string of any lifetime. It can stand in where a function that needs only `'static` strings is expected, because it asks for less. This is **contravariance**, and function arguments are the only place where it occurs.

A struct inherits its variance from its fields, with the strictest field winning. When a type has no field that mentions a parameter, `PhantomData` supplies the missing information, as the next chapter shows. For a container built on raw pointers the choice is yours to make. `*mut T` makes it invariant, which is safe but rejects reasonable programs. `NonNull<T>` in chapter 29 is covariant for that reason.

[Subtyping and variance in the Rustonomicon](https://doc.rust-lang.org/nomicon/subtyping.html)

# 27 · Marker types and typed handles
Use zero-sized type parameters to tell values apart at compile time, then build an arena whose handles detect stale access.

## PhantomData, typed ids and associated constants
id: phantom_types
minutes: 10
summary: Tag a number with a type that exists only at compile time so ids and units cannot be mixed up.
concepts: PhantomData, zero-sized types, associated constants, marker types

A `u32` user id and a `u32` order id are the same to the compiler. Passing one where the other is expected is a bug no test may catch. A type parameter that is never stored fixes this at no runtime cost.

```rust
use std::marker::PhantomData;
use std::ops::Add;

struct Id<T> {
    raw: u32,
    _kind: PhantomData<fn() -> T>,
}

impl<T> Id<T> {
    fn new(raw: u32) -> Id<T> {
        Id { raw, _kind: PhantomData }
    }
}

impl<T> Clone for Id<T> {
    fn clone(&self) -> Self {
        *self
    }
}
impl<T> Copy for Id<T> {}
impl<T> PartialEq for Id<T> {
    fn eq(&self, other: &Self) -> bool {
        self.raw == other.raw
    }
}

struct User {
    name: &'static str,
}
struct Order {
    total: u32,
}

fn user_name(users: &[User], id: Id<User>) -> &'static str {
    users[id.raw as usize].name
}

trait Unit {
    const PER_METER: f64;
    const SYMBOL: &'static str;
}
struct Meters;
struct Feet;
impl Unit for Meters {
    const PER_METER: f64 = 1.0;
    const SYMBOL: &'static str = "m";
}
impl Unit for Feet {
    const PER_METER: f64 = 3.28084;
    const SYMBOL: &'static str = "ft";
}

struct Length<U: Unit> {
    value: f64,
    _unit: PhantomData<U>,
}

impl<U: Unit> Length<U> {
    fn new(value: f64) -> Self {
        Length { value, _unit: PhantomData }
    }
    fn to<V: Unit>(self) -> Length<V> {
        Length::new(self.value / U::PER_METER * V::PER_METER)
    }
    fn label(&self) -> String {
        format!("{:.1} {}", self.value, U::SYMBOL)
    }
}

impl<U: Unit> Add for Length<U> {
    type Output = Self;
    fn add(self, other: Self) -> Self {
        Length::new(self.value + other.value)
    }
}

fn main() {
    let users = [User { name: "ada" }, User { name: "grace" }];
    let orders = [Order { total: 40 }];
    let user: Id<User> = Id::new(1);
    let order: Id<Order> = Id::new(0);
    let copy = user;
    assert!(copy == user);
    assert_eq!(user_name(&users, user), "grace");
    assert_eq!(orders[order.raw as usize].total, 40);
    assert_eq!(std::mem::size_of::<Id<User>>(), 4);

    let track = Length::<Meters>::new(100.0) + Length::<Meters>::new(50.0);
    assert_eq!(track.label(), "150.0 m");
    assert_eq!(track.to::<Feet>().label(), "492.1 ft");
}
```

**The parameter must be used.** A struct that declares `T` and has no field mentioning it is rejected with E0392. `PhantomData<T>` is a zero-sized field that mentions `T`. `Id<User>` is four bytes, the same as the `u32` inside it.

**What you put inside `PhantomData` matters.** `PhantomData<T>` tells the compiler to treat the struct as if it owned a `T`. An `Id<User>` owns no user, it only names the type. `PhantomData<fn() -> T>` says "this type can produce a `T`" and keeps the id `Send`, `Sync` and `Copy` whatever `T` is. Use plain `PhantomData<T>` when your type really does own values of `T` through a raw pointer, as a hand-written vector does.

**Why the manual `Clone`.** `#[derive(Clone, Copy)]` on `Id<T>` adds the bound `T: Clone`. `User` is not `Clone`, so the derive would make `Id<User>` uncopyable for no reason. Writing the three small impls by hand removes the bound.

**Associated constants.** `Unit` has no methods. Each implementing type supplies two constants, and generic code reads them as `U::PER_METER`. The compiler substitutes the numbers, so `to::<Feet>()` is a multiplication by a constant. `Meters` and `Feet` are never instantiated. They exist only to select an implementation.

Replace `user` by `order` in the call to `user_name`. The compiler reports E0308: expected `Id<User>`, found `Id<Order>`. Adding a `Length<Meters>` to a `Length<Feet>` fails the same way. Both mistakes are now impossible to ship.

Chapter 15 used the same idea with `Document<Draft>` and `Document<Signed>`. The pattern generalizes: whenever two values share a representation and must not be confused, give them different types.

## Build a generational arena
id: gen_arena
summary: Store values in reusable slots and hand out typed handles that stop working when their value is removed.
difficulty: hard
minutes: 28
concepts: arena, generational index, PhantomData, Option, free list

Graphs and trees with back-references fight the borrow checker when nodes point at each other. A common Rust answer is an arena: one vector owns every node, and nodes refer to each other by index. A plain index has a flaw. After a node is removed and its slot reused, an old index silently reaches the new occupant. A generational arena fixes that by counting how often each slot was vacated.

Implement `Arena<T>`:

- `insert(value)` stores the value and returns a `Handle<T>`. If a slot is free, reuse the one freed most recently. Otherwise append a slot. A slot's generation starts at 0.
- `remove(handle)` returns the value and frees the slot, or returns `None` if the handle is stale. Freeing a slot adds one to its generation.
- `get(handle)` and `get_mut(handle)` return a reference to the value, or `None` if the handle's generation differs from the slot's.
- `len()` is the number of stored values.

Insert 10, 20 and 30 to get handles (0, 0), (1, 0) and (2, 0), written as (index, generation). Remove the second. Insert 40 and the handle is (1, 1). The old handle (1, 0) now returns `None` from `get`, and the new one returns 40.

### Hints
- Keep a Vec of slots, each with a generation and an Option<T>, plus a Vec<u32> of free indices used as a stack.
- A handle is valid when its index is in range and its generation equals the slot's. A valid handle always points at Some.
- Option::take empties the slot and gives you the value in one step.

### Starter
```rust
use std::marker::PhantomData;

struct Handle<T> {
    index: u32,
    generation: u32,
    _owner: PhantomData<fn() -> T>,
}

impl<T> Clone for Handle<T> {
    fn clone(&self) -> Self {
        *self
    }
}
impl<T> Copy for Handle<T> {}

struct Slot<T> {
    generation: u32,
    value: Option<T>,
}

struct Arena<T> {
    slots: Vec<Slot<T>>,
    free: Vec<u32>,
}

impl<T> Arena<T> {
    fn new() -> Arena<T> {
        Arena { slots: Vec::new(), free: Vec::new() }
    }

    fn insert(&mut self, value: T) -> Handle<T> {
        Handle { index: 0, generation: 0, _owner: PhantomData }
    }

    fn get(&self, handle: Handle<T>) -> Option<&T> {
        None
    }

    fn get_mut(&mut self, handle: Handle<T>) -> Option<&mut T> {
        None
    }

    fn remove(&mut self, handle: Handle<T>) -> Option<T> {
        None
    }

    fn len(&self) -> usize {
        0
    }
}
```

### Solution
```rust
use std::marker::PhantomData;

struct Handle<T> {
    index: u32,
    generation: u32,
    _owner: PhantomData<fn() -> T>,
}

impl<T> Clone for Handle<T> {
    fn clone(&self) -> Self {
        *self
    }
}
impl<T> Copy for Handle<T> {}

struct Slot<T> {
    generation: u32,
    value: Option<T>,
}

struct Arena<T> {
    slots: Vec<Slot<T>>,
    free: Vec<u32>,
}

impl<T> Arena<T> {
    fn new() -> Arena<T> {
        Arena { slots: Vec::new(), free: Vec::new() }
    }

    fn insert(&mut self, value: T) -> Handle<T> {
        let index = match self.free.pop() {
            Some(index) => {
                self.slots[index as usize].value = Some(value);
                index
            }
            None => {
                self.slots.push(Slot { generation: 0, value: Some(value) });
                self.slots.len() as u32 - 1
            }
        };
        Handle { index, generation: self.slots[index as usize].generation, _owner: PhantomData }
    }

    fn get(&self, handle: Handle<T>) -> Option<&T> {
        let slot = self.slots.get(handle.index as usize)?;
        if slot.generation != handle.generation {
            return None;
        }
        slot.value.as_ref()
    }

    fn get_mut(&mut self, handle: Handle<T>) -> Option<&mut T> {
        let slot = self.slots.get_mut(handle.index as usize)?;
        if slot.generation != handle.generation {
            return None;
        }
        slot.value.as_mut()
    }

    fn remove(&mut self, handle: Handle<T>) -> Option<T> {
        let slot = self.slots.get_mut(handle.index as usize)?;
        if slot.generation != handle.generation {
            return None;
        }
        let value = slot.value.take()?;
        slot.generation += 1;
        self.free.push(handle.index);
        Some(value)
    }

    fn len(&self) -> usize {
        self.slots.len() - self.free.len()
    }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(ops):
    slots, free, handles, out = [], [], [], []

    def find(k):
        if k >= len(handles):
            return None
        index, generation = handles[k]
        return index if slots[index][0] == generation and slots[index][1] is not None else None

    for op, a, b in ops:
        if op == 0:
            if free:
                index = free.pop()
                slots[index][1] = a
            else:
                slots.append([0, a])
                index = len(slots) - 1
            handles.append((index, slots[index][0]))
            out.append([index, slots[index][0]])
            continue
        index = find(a)
        if index is None:
            out.append([-1, len(slots) - len(free)])
        elif op == 1:
            out.append([slots[index][1], len(slots) - len(free)])
        elif op == 2:
            value = slots[index][1]
            slots[index][1] = None
            slots[index][0] += 1
            free.append(index)
            out.append([value, len(slots) - len(free)])
        else:
            slots[index][1] += b
            out.append([slots[index][1], len(slots) - len(free)])
    return out


def cases():
    churn = []
    for i in range(3000):
        churn.append((0, i, 0) if i % 3 != 2 else (2, (i * 7) % (i + 1), 0))
        if i % 5 == 0:
            churn.append((1, (i * 13) % (i + 1), 0))
        if i % 11 == 0:
            churn.append((3, (i * 3) % (i + 1), 5))
    return [{"ops": o} for o in [
        [(0, 10, 0), (0, 20, 0), (0, 30, 0), (2, 1, 0), (0, 40, 0), (1, 1, 0), (1, 3, 0)],
        [], [(1, 0, 0), (2, 0, 0), (3, 0, 1)],
        [(0, 5, 0), (2, 0, 0), (2, 0, 0), (1, 0, 0), (0, 6, 0), (1, 0, 0), (1, 1, 0)],
        [(0, 1, 0), (0, 2, 0), (0, 3, 0), (2, 0, 0), (2, 2, 0), (0, 4, 0), (0, 5, 0), (0, 6, 0), (1, 3, 0), (1, 4, 0), (1, 5, 0)],
        [(0, 7, 0), (3, 0, 5), (3, 0, -20), (1, 0, 0), (2, 0, 0), (3, 0, 1)],
        [(0, 1, 0)] + [x for i in range(40) for x in ((2, i, 0), (0, i, 0))] + [(1, 40, 0), (1, 0, 0)],
        churn]]


def build():
    return Problem(slug="gen_arena", title="Build a generational arena", difficulty="hard",
                   summary="arena, generational index, PhantomData, Option, free list", params=["ops"],
                   reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let ops: Vec<(i32, i64, i64)> = gym_io::arg(args, 0);
        gym_io::timed(move || {
            let mut arena: Arena<i64> = Arena::new();
            let mut handles: Vec<Handle<i64>> = Vec::new();
            ops.iter().map(|&(op, a, b)| {
                if op == 0 {
                    let handle = arena.insert(a);
                    handles.push(handle);
                    return (handle.index as i64, handle.generation as i64);
                }
                let result = match handles.get(a as usize).copied() {
                    None => None,
                    Some(handle) => match op {
                        1 => arena.get(handle).copied(),
                        2 => arena.remove(handle),
                        _ => arena.get_mut(handle).map(|value| {
                            *value += b;
                            *value
                        }),
                    },
                };
                (result.unwrap_or(-1), arena.len() as i64)
            }).collect::<Vec<_>>()
        })
    }));
}
```

### Editorial
Each slot remembers how many times it has been vacated. A handle is a snapshot of the slot's generation at the moment of insertion. The two numbers match exactly while the value the handle was issued for is still there. `remove` bumps the generation, so every outstanding copy of the handle goes stale at once, including copies stored inside other values.

The three accessors share a shape: bounds-checked lookup, generation check, then an `Option` method. `as_ref` and `as_mut` turn `&Option<T>` into `Option<&T>` without moving the value. `take` moves it out and leaves `None`. The `?` after `take` cannot fail for a matching generation, since a slot is only empty after its generation moved on. Writing it this way avoids an `unwrap` and keeps the function total.

The free list is a stack, so the most recently freed slot is reused first. That keeps the live values dense in memory. `len` needs no counter: every slot is either on the free list or occupied.

`Handle<T>` carries the element type through `PhantomData`. A handle from an `Arena<User>` cannot be passed to an `Arena<Order>`. It can still be passed to a different `Arena<User>`. Production crates such as slotmap and generational-arena use the same layout and add an id per arena when that matters.

A generation of `u32` wraps after about four billion reuses of one slot. Real implementations either retire a slot at that point or accept the risk.

```rust
use std::marker::PhantomData;

struct Handle<T> {
    index: u32,
    generation: u32,
    _owner: PhantomData<fn() -> T>,
}

impl<T> Clone for Handle<T> {
    fn clone(&self) -> Self {
        *self
    }
}
impl<T> Copy for Handle<T> {}

struct Slot<T> {
    generation: u32,
    value: Option<T>,
}

struct Arena<T> {
    slots: Vec<Slot<T>>,
    free: Vec<u32>,
}

impl<T> Arena<T> {
    fn new() -> Arena<T> {
        Arena { slots: Vec::new(), free: Vec::new() }
    }

    fn insert(&mut self, value: T) -> Handle<T> {
        let index = match self.free.pop() {
            Some(index) => {
                self.slots[index as usize].value = Some(value);
                index
            }
            None => {
                self.slots.push(Slot { generation: 0, value: Some(value) });
                self.slots.len() as u32 - 1
            }
        };
        Handle { index, generation: self.slots[index as usize].generation, _owner: PhantomData }
    }

    fn get(&self, handle: Handle<T>) -> Option<&T> {
        let slot = self.slots.get(handle.index as usize)?;
        if slot.generation != handle.generation {
            return None;
        }
        slot.value.as_ref()
    }

    fn get_mut(&mut self, handle: Handle<T>) -> Option<&mut T> {
        let slot = self.slots.get_mut(handle.index as usize)?;
        if slot.generation != handle.generation {
            return None;
        }
        slot.value.as_mut()
    }

    fn remove(&mut self, handle: Handle<T>) -> Option<T> {
        let slot = self.slots.get_mut(handle.index as usize)?;
        if slot.generation != handle.generation {
            return None;
        }
        let value = slot.value.take()?;
        slot.generation += 1;
        self.free.push(handle.index);
        Some(value)
    }

    fn len(&self) -> usize {
        self.slots.len() - self.free.len()
    }
}
```

# 28 · Linked lists and trees with Box
Own a chain of heap nodes through Option<Box<Node>>, edit it in place with take and walk it with a cursor that points at a link.

## A stack as a singly linked list
id: box_list
minutes: 12
summary: Build push, pop, peek and an iterator over Option<Box<Node>> and replace the recursive destructor with a loop.
concepts: Box, Option, take, as_deref, linked list, Drop

A linked list is the first data structure many languages teach and one of the last a Rust learner gets right. Each node is owned by the link before it, so every edit is a small exercise in moving ownership.

```rust
struct Node<T> {
    value: T,
    next: Option<Box<Node<T>>>,
}

struct Stack<T> {
    head: Option<Box<Node<T>>>,
    len: usize,
}

impl<T> Stack<T> {
    fn new() -> Self {
        Stack { head: None, len: 0 }
    }

    fn push(&mut self, value: T) {
        let next = self.head.take();
        self.head = Some(Box::new(Node { value, next }));
        self.len += 1;
    }

    fn pop(&mut self) -> Option<T> {
        let node = self.head.take()?;
        self.head = node.next;
        self.len -= 1;
        Some(node.value)
    }

    fn peek(&self) -> Option<&T> {
        self.head.as_deref().map(|node| &node.value)
    }

    fn peek_mut(&mut self) -> Option<&mut T> {
        self.head.as_deref_mut().map(|node| &mut node.value)
    }

    fn iter(&self) -> Iter<'_, T> {
        Iter { next: self.head.as_deref() }
    }
}

struct Iter<'a, T> {
    next: Option<&'a Node<T>>,
}

impl<'a, T> Iterator for Iter<'a, T> {
    type Item = &'a T;
    fn next(&mut self) -> Option<&'a T> {
        let node = self.next?;
        self.next = node.next.as_deref();
        Some(&node.value)
    }
}

impl<T> Drop for Stack<T> {
    fn drop(&mut self) {
        let mut next = self.head.take();
        while let Some(mut node) = next {
            next = node.next.take();
        }
    }
}

fn main() {
    let mut stack = Stack::new();
    for word in ["a", "b", "c"] {
        stack.push(word.to_string());
    }
    assert_eq!(stack.peek().map(String::as_str), Some("c"));
    stack.peek_mut().unwrap().push('!');
    assert_eq!(stack.iter().map(String::as_str).collect::<Vec<_>>(), ["c!", "b", "a"]);
    assert_eq!(stack.pop().as_deref(), Some("c!"));
    assert_eq!(stack.len, 2);

    let mut deep = Stack::new();
    for n in 0..1_000_000 {
        deep.push(n);
    }
    drop(deep);
}
```

**The link type.** `Option<Box<Node<T>>>` is either nothing or an owning pointer to the next node. It is one word wide, because `None` is represented by the null address that a `Box` can never hold.

**`take` is the central move.** `self.head` sits behind `&mut self`, and you cannot move a value out of a borrowed place and leave a hole. `Option::take` moves the value out and writes `None` in its place, so the list is valid at every instant. `push` takes the old head and stores it inside the new node. `pop` takes the head, then moves two fields out of the box: `node.next` becomes the new head and `node.value` is returned. Moving out of a `Box` field by field is allowed. The allocation is freed when `node` goes out of scope.

**Borrowing through the box.** `self.head.as_deref()` converts `&Option<Box<Node<T>>>` to `Option<&Node<T>>`. The iterator stores exactly that type and steps with `node.next.as_deref()`. Its items have the lifetime of the borrow of the stack, as in chapter 26.

**The destructor.** Without the `Drop` impl, dropping the stack drops the head box, which drops the node, which drops its `next` box, and so on. That is one nested call per node, and a million nodes overflow the thread's stack. The loop detaches one node at a time. When `node` is dropped at the end of each iteration its `next` is already `None`, so nothing recurses.

Delete the `Drop` impl and run the program. It ends with a stack overflow in `drop(deep)`. Any owning recursive structure with unbounded depth needs this treatment.

For a list of things in real code, use `Vec` or `VecDeque`. They are faster in nearly every case because their elements are contiguous. The value of this exercise is fluency with `Option`, `Box` and `take`, which you will use in trees, parsers and state machines.

## Reverse and filter a linked list in place
id: list_reverse
summary: Reverse a singly linked list and remove matching nodes by relinking boxes, without allocating new nodes.
difficulty: hard
minutes: 25
concepts: Option<Box<Node>>, take, cursor, in-place reversal

`List` is a singly linked list of `i32` values. Implement:

- `from_slice(values)`, which builds the list in the order of the slice.
- `reverse(&mut self)`, which reverses the list by relinking the existing nodes.
- `remove(&mut self, target) -> usize`, which unlinks every node equal to `target` and returns how many it removed.
- `to_vec(&self)`.

For `[1, 2, 3, 2]` and target 2 the grader expects the reversed list `[2, 3, 2, 1]`, then a removal count of 2 and the list `[3, 1]`. It records the address of every node before `reverse` and checks that the same allocations are in use afterwards. Lists have up to 20,000 nodes.

### Hints
- To build in order, walk the slice from the back and push each value at the front.
- For reverse, take the head and move nodes one by one onto a new list: take node.next, point node.next at the reversed part, make node the new reversed head.
- For remove, keep a cursor of type &mut Option<Box<Node>>. Either replace what the cursor points at with the node's successor, or advance the cursor into the node.

### Starter
```rust
struct Node {
    value: i32,
    next: Option<Box<Node>>,
}

struct List {
    head: Option<Box<Node>>,
}

impl List {
    fn from_slice(values: &[i32]) -> List {
        List { head: None }
    }

    fn reverse(&mut self) {
    }

    fn remove(&mut self, target: i32) -> usize {
        0
    }

    fn to_vec(&self) -> Vec<i32> {
        Vec::new()
    }
}
```

### Solution
```rust
struct Node {
    value: i32,
    next: Option<Box<Node>>,
}

struct List {
    head: Option<Box<Node>>,
}

impl List {
    fn from_slice(values: &[i32]) -> List {
        let mut head = None;
        for &value in values.iter().rev() {
            head = Some(Box::new(Node { value, next: head }));
        }
        List { head }
    }

    fn reverse(&mut self) {
        let mut reversed = None;
        let mut rest = self.head.take();
        while let Some(mut node) = rest {
            rest = node.next.take();
            node.next = reversed;
            reversed = Some(node);
        }
        self.head = reversed;
    }

    fn remove(&mut self, target: i32) -> usize {
        let mut removed = 0;
        let mut cursor = &mut self.head;
        while cursor.is_some() {
            if cursor.as_ref().unwrap().value == target {
                let node = cursor.take().unwrap();
                *cursor = node.next;
                removed += 1;
            } else {
                cursor = &mut cursor.as_mut().unwrap().next;
            }
        }
        removed
    }

    fn to_vec(&self) -> Vec<i32> {
        let mut out = Vec::new();
        let mut link = self.head.as_deref();
        while let Some(node) = link {
            out.push(node.value);
            link = node.next.as_deref();
        }
        out
    }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(values, target):
    back = values[::-1]
    kept = [v for v in back if v != target]
    return [values, back, [len(back) - len(kept), True], kept]


def cases():
    return [{"values": v, "target": t} for v, t in [
        ([1, 2, 3, 2], 2), ([], 0), ([7], 7), ([7], 8), ([4, 4, 4, 4], 4), ([5, 1, 5], 5), ([1, 5, 5, 1], 5),
        ([9, 8, 7], 0), ([-1, 0, 1, 0, -1, 0], 0), ([(i * 37) % 11 for i in range(20000)], 3)]]


def build():
    return Problem(slug="list_reverse", title="Reverse and filter a linked list in place", difficulty="hard",
                   summary="Option<Box<Node>>, take, cursor, in-place reversal", params=["values", "target"],
                   reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn addresses(list: &List) -> Vec<usize> {
    let mut out = Vec::new();
    let mut link = list.head.as_deref();
    while let Some(node) = link {
        out.push(node as *const Node as usize);
        link = node.next.as_deref();
    }
    out
}

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let values: Vec<i32> = gym_io::arg(args, 0);
        let target: i32 = gym_io::arg(args, 1);
        gym_io::timed(move || {
            let mut list = List::from_slice(&values);
            let built = list.to_vec();
            let mut before = addresses(&list);
            list.reverse();
            let reversed = list.to_vec();
            before.reverse();
            let relinked = before == addresses(&list);
            let removed = list.remove(target);
            (built, reversed, (removed, relinked), list.to_vec())
        })
    }));
}
```

### Editorial
`from_slice` builds from the back so that each new node can take the list so far as its `next`. No tail pointer is needed.

`reverse` treats the list as two stacks. Each iteration pops a node from `rest` and pushes it onto `reversed`. The three statements in the loop are the whole algorithm: detach the node's tail, point the node at the reversed part, make the node the new head of the reversed part. Every node is moved, never copied or reallocated, which the grader confirms by comparing addresses.

`remove` is the hard one. The cursor has type `&mut Option<Box<Node>>`: it refers to a link, which may be the head field or some node's `next` field. That uniformity removes the special case for deleting the first node. At a match, `cursor.take()` detaches the node and `*cursor = node.next` puts its successor in the same link. The cursor stays where it is, because the new occupant may match too. Otherwise the cursor advances to the `next` field inside the node.

The natural way to write this loop is `while let Some(node) = cursor { ... }` with an assignment to `*cursor` inside. Today's borrow checker rejects that form, because `node` keeps `cursor` borrowed for the whole body. The version here asks short questions with `as_ref` and `as_mut` so that no borrow is alive when the link is replaced. This is a well-known limitation, and the two forms do the same work at runtime.

```rust
struct Node {
    value: i32,
    next: Option<Box<Node>>,
}

struct List {
    head: Option<Box<Node>>,
}

impl List {
    fn from_slice(values: &[i32]) -> List {
        let mut head = None;
        for &value in values.iter().rev() {
            head = Some(Box::new(Node { value, next: head }));
        }
        List { head }
    }

    fn reverse(&mut self) {
        let mut reversed = None;
        let mut rest = self.head.take();
        while let Some(mut node) = rest {
            rest = node.next.take();
            node.next = reversed;
            reversed = Some(node);
        }
        self.head = reversed;
    }

    fn remove(&mut self, target: i32) -> usize {
        let mut removed = 0;
        let mut cursor = &mut self.head;
        while cursor.is_some() {
            if cursor.as_ref().unwrap().value == target {
                let node = cursor.take().unwrap();
                *cursor = node.next;
                removed += 1;
            } else {
                cursor = &mut cursor.as_mut().unwrap().next;
            }
        }
        removed
    }

    fn to_vec(&self) -> Vec<i32> {
        let mut out = Vec::new();
        let mut link = self.head.as_deref();
        while let Some(node) = link {
            out.push(node.value);
            link = node.next.as_deref();
        }
        out
    }
}
```

## Walk a search tree with a link cursor
id: tree_cursor
minutes: 11
summary: Insert into a binary search tree with a loop that carries a mutable reference to the link it will fill.
concepts: binary search tree, Option<Box<Node>>, cursor, recursion, Ordering

A tree node owns two subtrees. The cursor technique from the list carries over: keep a `&mut` to a link, follow it down and assign through it at the end.

```rust
use std::cmp::Ordering;

type Link = Option<Box<Node>>;

struct Node {
    key: i32,
    left: Link,
    right: Link,
}

#[derive(Default)]
struct Tree {
    root: Link,
    len: usize,
}

impl Tree {
    fn insert(&mut self, key: i32) -> bool {
        let mut link = &mut self.root;
        while let Some(node) = link {
            link = match key.cmp(&node.key) {
                Ordering::Less => &mut node.left,
                Ordering::Greater => &mut node.right,
                Ordering::Equal => return false,
            };
        }
        *link = Some(Box::new(Node { key, left: None, right: None }));
        self.len += 1;
        true
    }

    fn contains(&self, key: i32) -> bool {
        let mut link = &self.root;
        while let Some(node) = link {
            link = match key.cmp(&node.key) {
                Ordering::Less => &node.left,
                Ordering::Greater => &node.right,
                Ordering::Equal => return true,
            };
        }
        false
    }

    fn in_order(&self) -> Vec<i32> {
        fn walk(link: &Link, out: &mut Vec<i32>) {
            if let Some(node) = link {
                walk(&node.left, out);
                out.push(node.key);
                walk(&node.right, out);
            }
        }
        let mut out = Vec::with_capacity(self.len);
        walk(&self.root, &mut out);
        out
    }

    fn height(&self) -> usize {
        fn depth(link: &Link) -> usize {
            link.as_ref().map_or(0, |node| 1 + depth(&node.left).max(depth(&node.right)))
        }
        depth(&self.root)
    }
}

fn main() {
    let mut tree = Tree::default();
    for key in [50, 30, 70, 20, 40, 60, 80] {
        assert!(tree.insert(key));
    }
    assert!(!tree.insert(40));
    assert_eq!(tree.len, 7);
    assert!(tree.contains(60) && !tree.contains(65));
    assert_eq!(tree.in_order(), [20, 30, 40, 50, 60, 70, 80]);
    assert_eq!(tree.height(), 3);

    let mut chain = Tree::default();
    for key in 1..=5 {
        chain.insert(key);
    }
    assert_eq!(chain.height(), 5);
}
```

**A cursor that descends.** `link` starts at the root field. Each iteration matches the node behind it and replaces `link` with a reference to one of that node's child fields. When the loop ends, `link` refers to an empty link at the right place, and one assignment attaches the new node. The root needs no special case because it is a link like any other.

This loop compiles, while the removal loop in the previous lab needed a workaround. The difference is that here the link is never assigned while `node` is in scope. The body only moves the cursor deeper.

**`type Link`** is an alias. It adds no new type and only shortens the signatures.

**Recursion for traversal.** `in_order` visits the left subtree, the node, then the right subtree, which yields the keys in ascending order. The nested `walk` function takes `&Link` and needs no access to the tree itself. Recursion depth equals the tree's height.

**Height depends on insertion order.** Seven keys inserted in a balanced order give height 3. Five keys inserted in ascending order give a chain of height 5, and every operation on it is linear. The standard `BTreeMap` stays balanced and stores many keys per node, so use it in real programs. A hand-written tree is for learning how ownership shapes the code.

## Remove a key from a binary search tree
id: bst_remove
summary: Delete a node with zero, one or two children by moving boxes between links.
difficulty: hard
minutes: 30
concepts: binary search tree, take, cursor, successor, ownership

Implement a set of `i32` keys as a binary search tree with `insert`, `contains`, `remove` and `in_order`. `insert` returns false for a key that is already present. `remove` returns false for a key that is absent.

Removing a node has three cases:

- **No left child.** Put the right subtree in the node's place. This covers a leaf as well.
- **No right child.** Put the left subtree in the node's place.
- **Two children.** Find the smallest node of the right subtree, the successor. Detach it, give it the removed node's two subtrees and put it in the removed node's place.

Insert 50, 30, 70, 60 and 80, then remove 50. The successor is 60, and the keys in order are 30, 60, 70, 80. The grader replays a list of operations and compares each returned boolean, the length and the final keys in order. It accepts any valid tree shape.

### Hints
- Find the link that holds the key first. Compare through link.as_ref() and advance with link = &mut link.as_mut().unwrap().left so that no borrow is alive when you take the node.
- Take the node out of the link, then take both of its children. Match on the pair (left, right).
- To detach the successor, use the same cursor on the right subtree: go left while there is a left child, take that node and leave its right child in the link.

### Starter
```rust
use std::cmp::Ordering;

type Link = Option<Box<Node>>;

struct Node {
    key: i32,
    left: Link,
    right: Link,
}

#[derive(Default)]
struct Tree {
    root: Link,
    len: usize,
}

impl Tree {
    fn insert(&mut self, key: i32) -> bool {
        false
    }

    fn contains(&self, key: i32) -> bool {
        false
    }

    fn remove(&mut self, key: i32) -> bool {
        false
    }

    fn in_order(&self) -> Vec<i32> {
        Vec::new()
    }
}
```

### Solution
```rust
use std::cmp::Ordering;

type Link = Option<Box<Node>>;

struct Node {
    key: i32,
    left: Link,
    right: Link,
}

#[derive(Default)]
struct Tree {
    root: Link,
    len: usize,
}

impl Tree {
    fn insert(&mut self, key: i32) -> bool {
        let mut link = &mut self.root;
        while let Some(node) = link {
            link = match key.cmp(&node.key) {
                Ordering::Less => &mut node.left,
                Ordering::Greater => &mut node.right,
                Ordering::Equal => return false,
            };
        }
        *link = Some(Box::new(Node { key, left: None, right: None }));
        self.len += 1;
        true
    }

    fn contains(&self, key: i32) -> bool {
        let mut link = &self.root;
        while let Some(node) = link {
            link = match key.cmp(&node.key) {
                Ordering::Less => &node.left,
                Ordering::Greater => &node.right,
                Ordering::Equal => return true,
            };
        }
        false
    }

    fn remove(&mut self, key: i32) -> bool {
        let mut link = &mut self.root;
        loop {
            match link.as_ref().map(|node| key.cmp(&node.key)) {
                None => return false,
                Some(Ordering::Less) => link = &mut link.as_mut().unwrap().left,
                Some(Ordering::Greater) => link = &mut link.as_mut().unwrap().right,
                Some(Ordering::Equal) => break,
            }
        }
        let mut node = link.take().unwrap();
        *link = match (node.left.take(), node.right.take()) {
            (None, right) => right,
            (left, None) => left,
            (left, mut right) => {
                let mut least = &mut right;
                while least.as_ref().unwrap().left.is_some() {
                    least = &mut least.as_mut().unwrap().left;
                }
                let mut successor = least.take().unwrap();
                *least = successor.right.take();
                successor.left = left;
                successor.right = right;
                Some(successor)
            }
        };
        self.len -= 1;
        true
    }

    fn in_order(&self) -> Vec<i32> {
        let mut out = Vec::with_capacity(self.len);
        let mut pending: Vec<&Node> = Vec::new();
        let mut link = self.root.as_deref();
        while link.is_some() || !pending.is_empty() {
            while let Some(node) = link {
                pending.push(node);
                link = node.left.as_deref();
            }
            let node = pending.pop().unwrap();
            out.push(node.key);
            link = node.right.as_deref();
        }
        out
    }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(ops):
    keys, out = set(), []
    for op, key in ops:
        if op == 0:
            out.append(key not in keys)
            keys.add(key)
        elif op == 1:
            out.append(key in keys)
            keys.discard(key)
        else:
            out.append(key in keys)
    return [out, sorted(keys), len(keys)]


def cases():
    churn = [((i * 7) % 3 if i > 400 else 0, (i * 7919) % 613 - 300) for i in range(6000)]
    full = [(0, k) for k in [50, 30, 70, 20, 40, 60, 80, 35, 45, 65]]
    return [{"ops": o} for o in [
        [(0, 50), (0, 30), (0, 70), (0, 60), (0, 80), (1, 50), (2, 50), (2, 60)],
        [], [(1, 1), (2, 1)], [(0, 5), (0, 5), (1, 5), (1, 5), (0, 5)],
        full + [(1, 20), (1, 30), (1, 50), (1, 70), (2, 35), (2, 65), (1, 99)],
        full + [(1, k) for k in [50, 60, 65, 70, 80, 45, 40, 35, 30, 20]] + [(1, 20)],
        [(0, k) for k in range(1, 40)] + [(1, k) for k in range(1, 40, 2)] + [(2, 2), (2, 3)],
        [(0, k) for k in range(40, 0, -1)] + [(1, k) for k in range(40, 20, -1)],
        [(0, -2147483648), (0, 2147483647), (0, 0), (1, 0), (2, -2147483648), (1, 2147483647)],
        churn]]


def build():
    return Problem(slug="bst_remove", title="Remove a key from a binary search tree", difficulty="hard",
                   summary="binary search tree, take, cursor, successor, ownership", params=["ops"],
                   reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn ordered(link: &Link, low: Option<i32>, high: Option<i32>) -> usize {
    match link {
        None => 0,
        Some(node) => {
            assert!(low.map_or(true, |l| l < node.key) && high.map_or(true, |h| node.key < h),
                    "key {} is on the wrong side of an ancestor", node.key);
            1 + ordered(&node.left, low, Some(node.key)) + ordered(&node.right, Some(node.key), high)
        }
    }
}

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let ops: Vec<(i32, i32)> = gym_io::arg(args, 0);
        gym_io::timed(move || {
            let mut tree = Tree::default();
            let out: Vec<bool> = ops.iter().map(|&(op, key)| match op {
                0 => tree.insert(key),
                1 => tree.remove(key),
                _ => tree.contains(key),
            }).collect();
            assert_eq!(ordered(&tree.root, None, None), tree.len, "len does not match the number of nodes");
            (out, tree.in_order(), tree.len)
        })
    }));
}
```

### Editorial
`remove` has two halves. The first finds the link that owns the node. The loop compares through `link.as_ref()`, which produces a temporary shared borrow, and advances with `link.as_mut()`. When it breaks, no borrow of the node is alive, so `link.take()` can move the box out and leave the link empty for a moment.

The second half decides what goes back into the link. Taking both children out of the removed node gives two owned subtrees, and the `match` on the pair covers the three cases from the statement. The first arm also handles a leaf, where both are `None`.

In the two-children arm the successor is the leftmost node of the right subtree. The inner cursor `least` walks left links exactly as the outer one did. `least.take()` detaches the successor, and `*least = successor.right.take()` closes the gap with the successor's only possible child. If the right child itself is the successor, `least` still refers to the local `right`, which then holds the successor's old right subtree. The same four statements handle both situations.

The successor's box is reused. Only the removed node's box is freed, when `node` goes out of scope. No key is copied between nodes, which matters when a node carries a large value.

`in_order` here is iterative, with an explicit stack of node references. The grader's descending insert builds a chain of depth 40, which recursion handles easily. The iterative form stays safe when a tree degenerates into a chain of a million nodes.

```rust
use std::cmp::Ordering;

type Link = Option<Box<Node>>;

struct Node {
    key: i32,
    left: Link,
    right: Link,
}

#[derive(Default)]
struct Tree {
    root: Link,
    len: usize,
}

impl Tree {
    fn insert(&mut self, key: i32) -> bool {
        let mut link = &mut self.root;
        while let Some(node) = link {
            link = match key.cmp(&node.key) {
                Ordering::Less => &mut node.left,
                Ordering::Greater => &mut node.right,
                Ordering::Equal => return false,
            };
        }
        *link = Some(Box::new(Node { key, left: None, right: None }));
        self.len += 1;
        true
    }

    fn contains(&self, key: i32) -> bool {
        let mut link = &self.root;
        while let Some(node) = link {
            link = match key.cmp(&node.key) {
                Ordering::Less => &node.left,
                Ordering::Greater => &node.right,
                Ordering::Equal => return true,
            };
        }
        false
    }

    fn remove(&mut self, key: i32) -> bool {
        let mut link = &mut self.root;
        loop {
            match link.as_ref().map(|node| key.cmp(&node.key)) {
                None => return false,
                Some(Ordering::Less) => link = &mut link.as_mut().unwrap().left,
                Some(Ordering::Greater) => link = &mut link.as_mut().unwrap().right,
                Some(Ordering::Equal) => break,
            }
        }
        let mut node = link.take().unwrap();
        *link = match (node.left.take(), node.right.take()) {
            (None, right) => right,
            (left, None) => left,
            (left, mut right) => {
                let mut least = &mut right;
                while least.as_ref().unwrap().left.is_some() {
                    least = &mut least.as_mut().unwrap().left;
                }
                let mut successor = least.take().unwrap();
                *least = successor.right.take();
                successor.left = left;
                successor.right = right;
                Some(successor)
            }
        };
        self.len -= 1;
        true
    }

    fn in_order(&self) -> Vec<i32> {
        let mut out = Vec::with_capacity(self.len);
        let mut pending: Vec<&Node> = Vec::new();
        let mut link = self.root.as_deref();
        while link.is_some() || !pending.is_empty() {
            while let Some(node) = link {
                pending.push(node);
                link = node.left.as_deref();
            }
            let node = pending.pop().unwrap();
            out.push(node.key);
            link = node.right.as_deref();
        }
        out
    }
}
```

# 29 · Unsafe Rust, memory layout and FFI
Work with raw pointers and uninitialized memory behind a safe interface, predict the layout of a struct and call C functions.

## Raw pointers and the unsafe contract
id: raw_pointers
minutes: 12
summary: Create and dereference raw pointers, write a safety comment and wrap an unsafe operation in a function that cannot be misused.
concepts: unsafe, raw pointers, safety invariants, from_raw_parts_mut, Box::into_raw

Safe Rust proves that every reference is valid. Some correct programs are beyond that proof: two mutable halves of one slice, a hand-written container, a call into C. The `unsafe` keyword lets you take over a specific part of the proof. It does not switch off the borrow checker or any other check.

```rust
fn split_at_mut_raw<T>(values: &mut [T], mid: usize) -> (&mut [T], &mut [T]) {
    let len = values.len();
    assert!(mid <= len, "mid {mid} is past the end {len}");
    let start = values.as_mut_ptr();
    // SAFETY: mid <= len, so both ranges lie inside the slice and do not overlap.
    unsafe {
        (
            std::slice::from_raw_parts_mut(start, mid),
            std::slice::from_raw_parts_mut(start.add(mid), len - mid),
        )
    }
}

/// Returns the element at `index` without a bounds check.
///
/// # Safety
/// `index` must be less than `values.len()`.
unsafe fn get_unchecked_copy(values: &[u32], index: usize) -> u32 {
    *values.as_ptr().add(index)
}

fn main() {
    let mut n = 5;
    let unique: *mut i32 = &mut n;
    let shared = unique as *const i32;
    unsafe {
        *unique += 1;
        assert_eq!(*shared, 6);
    }
    assert!(!shared.is_null());

    let mut data = [1, 2, 3, 4, 5];
    let (left, right) = split_at_mut_raw(&mut data, 2);
    left[0] += right[0];
    std::mem::swap(&mut left[1], &mut right[2]);
    assert_eq!(data, [4, 5, 3, 4, 2]);

    let last = unsafe { get_unchecked_copy(&[7, 8, 9], 2) };
    assert_eq!(last, 9);

    let boxed = Box::new(String::from("heap"));
    let raw: *mut String = Box::into_raw(boxed);
    let back = unsafe { Box::from_raw(raw) };
    assert_eq!(*back, "heap");
}
```

**Raw pointers.** `*const T` and `*mut T` are addresses with a type. Creating, copying, comparing and offsetting them is safe. Nothing tracks whether they are valid, so reading or writing through one requires `unsafe`.

Inside an `unsafe` block you may do five extra things: dereference a raw pointer, call an `unsafe` function, implement an `unsafe` trait, access a mutable static and read a union field. Every other rule of the language still applies.

**The contract.** A raw pointer may be dereferenced only if it is non-null, aligned, points to a live allocation of the right type and does not break the aliasing rule: while a `&mut T` is in use, no other pointer may read or write that memory. Breaking a rule is undefined behavior. The program may appear to work, and the optimizer is allowed to assume it never happens.

**A safe wrapper.** `split_at_mut_raw` cannot be written with references alone, because the compiler cannot see that the two halves are disjoint. The function checks `mid` with an `assert!`, then uses pointer arithmetic. The comment marked `SAFETY` states why the unsafe block is sound. A caller using only safe code cannot make this function misbehave: a bad `mid` panics before any pointer is formed. That property is called soundness, and it is the standard every safe function containing `unsafe` must meet.

**An unsafe function.** `get_unchecked_copy` cannot check its own precondition cheaply, so it pushes the obligation to the caller. The `# Safety` section of its documentation states the obligation. Remove the `unsafe` block around the call in `main` and the compiler reports E0133.

**Ownership through raw pointers.** `Box::into_raw` gives up ownership and returns the address. Nothing frees the string until `Box::from_raw` rebuilds the box. Calling `from_raw` twice on the same pointer would free it twice. Forgetting to call it leaks.

Keep each `unsafe` block as small as its proof. Run tests under [Miri](https://github.com/rust-lang/miri), an interpreter that detects many kinds of undefined behavior: `cargo +nightly miri test`.

## Borrow two elements mutably with raw pointers
id: pair_mut
summary: Return mutable references to two different elements of a slice from a function that safe callers cannot misuse.
difficulty: hard
minutes: 20
concepts: unsafe, raw pointers, aliasing, soundness, as_mut_ptr

Implement `pair_mut(values, i, j)`. It returns mutable references to the elements at `i` and `j`, in that order, or `None` if the indices are equal or either one is out of range. Use raw pointers for the two accesses and write a `SAFETY` comment that justifies the block.

The function is generic and must work for any `T`. The grader moves amounts between accounts: for balances `[10, 20, 30]` and the transfer (0, 2, 5) it expects `[5, 20, 35]`. A transfer from an account to itself, or one that names a missing account, is rejected and counted.

### Hints
- Do every check before the unsafe block. The block itself should contain only the two dereferences.
- values.as_mut_ptr() returns a *mut T. ptr.add(i) is the address of element i, and &mut *ptr.add(i) turns it back into a reference.
- Two &mut to the same element would be undefined behavior. Which check rules that out?

### Starter
```rust
fn pair_mut<T>(values: &mut [T], i: usize, j: usize) -> Option<(&mut T, &mut T)> {
    None
}
```

### Solution
```rust
fn pair_mut<T>(values: &mut [T], i: usize, j: usize) -> Option<(&mut T, &mut T)> {
    if i == j || i >= values.len() || j >= values.len() {
        return None;
    }
    let start = values.as_mut_ptr();
    // SAFETY: i and j are in bounds, so both pointers stay inside the slice. They differ,
    // so the two references do not overlap. Both borrow from `values` for its whole lifetime.
    unsafe { Some((&mut *start.add(i), &mut *start.add(j))) }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(balances, transfers):
    balances, rejected = list(balances), 0
    for source, target, amount in transfers:
        if source == target or source >= len(balances) or target >= len(balances):
            rejected += 1
            continue
        balances[source] -= amount
        balances[target] += amount
    return [balances, rejected, [str(b) for b in balances]]


def cases():
    many = [((i * 7) % 12, (i * 5) % 11, i % 9) for i in range(3000)]
    return [{"balances": b, "transfers": t} for b, t in [
        ([10, 20, 30], [(0, 2, 5)]), ([], [(0, 1, 1)]), ([4], [(0, 0, 1), (0, 1, 1), (1, 0, 1)]),
        ([1, 2], [(1, 0, 2), (0, 1, 3), (1, 1, 9), (2, 0, 1)]), ([5, 5, 5, 5], [(3, 0, 5), (0, 3, 10), (2, 1, -4)]),
        ([0] * 10, many), (list(range(100)), [(i, 99 - i, i) for i in range(100)])]]


def build():
    return Problem(slug="pair_mut", title="Borrow two elements mutably with raw pointers", difficulty="hard",
                   summary="unsafe, raw pointers, aliasing, soundness, as_mut_ptr", params=["balances", "transfers"],
                   reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let mut balances: Vec<i64> = gym_io::arg(args, 0);
        let transfers: Vec<(usize, usize, i64)> = gym_io::arg(args, 1);
        gym_io::timed(move || {
            let mut rejected = 0;
            // The same transfers on a non-Copy type: the function must be generic.
            let mut labels: Vec<String> = balances.iter().map(|b| b.to_string()).collect();
            for &(source, target, amount) in &transfers {
                match pair_mut(&mut balances, source, target) {
                    Some((from, to)) => {
                        *from -= amount;
                        *to += amount;
                    }
                    None => rejected += 1,
                }
                if let Some((from, to)) = pair_mut(&mut labels, source, target) {
                    let (a, b): (i64, i64) = (from.parse().unwrap(), to.parse().unwrap());
                    *from = (a - amount).to_string();
                    *to = (b + amount).to_string();
                }
            }
            (balances, rejected, labels)
        })
    }));
}
```

### Editorial
The checks come first and the unsafe block is one line. After the early return, three facts hold: `i < len`, `j < len` and `i != j`. The first two make `start.add(i)` and `start.add(j)` valid pointers into the slice. The third makes the two `&mut T` point at different elements, which is what the aliasing rule demands. The `SAFETY` comment records exactly those facts, so a reviewer can check the block without reading the callers.

The elided lifetimes tie both results to the borrow of `values`. While the pair is alive the slice is mutably borrowed, and no safe code can reach either element another way. The signature therefore exposes nothing a caller could abuse, and the function is sound.

A safe version exists: order the indices, call `split_at_mut` at the larger one and index each half. It compiles to nearly the same code. Since Rust 1.86 the standard library offers `get_disjoint_mut` for exactly this. Reach for `unsafe` when the safe form is impossible or measurably too slow, and keep it behind a function like this one.

Leaving out the `i == j` check gives a function that passes most tests and returns two mutable references to one element when asked. That is undefined behavior even if the caller only reads through them. Miri reports it on the first such call.

```rust
fn pair_mut<T>(values: &mut [T], i: usize, j: usize) -> Option<(&mut T, &mut T)> {
    if i == j || i >= values.len() || j >= values.len() {
        return None;
    }
    let start = values.as_mut_ptr();
    // SAFETY: i and j are in bounds, so both pointers stay inside the slice. They differ,
    // so the two references do not overlap. Both borrow from `values` for its whole lifetime.
    unsafe { Some((&mut *start.add(i), &mut *start.add(j))) }
}
```

## Uninitialized memory with MaybeUninit
id: uninit_memory
minutes: 12
summary: Store values in memory that starts uninitialized, track which slots are live and drop exactly those.
concepts: MaybeUninit, assume_init_read, drop_in_place, Drop, invariants

`Vec` reserves memory before it has values to put there. Rust requires every `T` to be valid at all times, so a slot that may be empty cannot have type `T`. `MaybeUninit<T>` is a `T`-sized, `T`-aligned box that the compiler makes no assumptions about. You decide when it holds a value.

```rust
use std::mem::MaybeUninit;
use std::ptr;
use std::rc::Rc;

struct Pair<T> {
    slots: [MaybeUninit<T>; 2],
    len: usize,
}

impl<T> Pair<T> {
    fn new() -> Self {
        Pair { slots: [MaybeUninit::uninit(), MaybeUninit::uninit()], len: 0 }
    }

    fn push(&mut self, value: T) -> Result<(), T> {
        if self.len == 2 {
            return Err(value);
        }
        self.slots[self.len].write(value);
        self.len += 1;
        Ok(())
    }

    fn pop(&mut self) -> Option<T> {
        if self.len == 0 {
            return None;
        }
        self.len -= 1;
        // SAFETY: slots below the old len are initialized. len was lowered first,
        // so this slot is never read again.
        Some(unsafe { self.slots[self.len].assume_init_read() })
    }

    fn as_slice(&self) -> &[T] {
        // SAFETY: the first len slots are initialized, and MaybeUninit<T> has the layout of T.
        unsafe { std::slice::from_raw_parts(self.slots.as_ptr().cast::<T>(), self.len) }
    }
}

impl<T> Drop for Pair<T> {
    fn drop(&mut self) {
        let live = ptr::slice_from_raw_parts_mut(self.slots.as_mut_ptr().cast::<T>(), self.len);
        // SAFETY: exactly the first len slots hold values, and nothing uses them after this.
        unsafe { ptr::drop_in_place(live) }
    }
}

fn main() {
    let token = Rc::new(());
    let mut pair = Pair::new();
    assert!(pair.push(Rc::clone(&token)).is_ok());
    assert!(pair.push(Rc::clone(&token)).is_ok());
    assert!(pair.push(Rc::clone(&token)).is_err());
    assert_eq!(Rc::strong_count(&token), 3);
    assert_eq!(pair.as_slice().len(), 2);

    drop(pair.pop());
    assert_eq!(Rc::strong_count(&token), 2);
    drop(pair);
    assert_eq!(Rc::strong_count(&token), 1);
}
```

**One invariant carries the type.** Slots `0..len` hold initialized values and slots `len..2` do not. Every method starts by relying on that sentence and ends with it true again. Each `SAFETY` comment refers back to it.

| Operation | What it does to the slot | Safe? |
|---|---|---|
| `MaybeUninit::uninit()` | Reserves space, writes nothing | Yes |
| `slot.write(value)` | Moves the value in. Does not drop what was there. | Yes |
| `slot.assume_init_read()` | Copies the bits out as a `T`. The slot must be treated as empty afterwards. | No |
| `ptr::drop_in_place(ptr)` | Runs the destructor of the value without moving it | No |

**`MaybeUninit` never drops.** The compiler does not know whether a slot holds a value, so it runs no destructor for it. That makes the `Drop` impl mandatory. Without it, values still in the pair when it goes out of scope would leak. The program uses `Rc` handles as probes: the strong count shows how many are alive. The rejected third push returns its handle inside `Err`, and the temporary is dropped at the end of that statement.

**Order of updates.** `pop` lowers `len` before it reads. If the read were followed by code that could panic, the pair would already describe itself correctly, and its destructor would not drop the popped value a second time. Writing the bookkeeping first is the habit that keeps unsafe containers correct when something unwinds.

**Reading uninitialized memory is undefined behavior**, even for integers. The whole point of the type is that an accident now requires an explicit unsafe call that names the assumption: `assume_init`.

## Build a fixed-capacity vector
id: array_vec
summary: Implement a vector that lives in an inline array of MaybeUninit slots and drops only the values it holds.
difficulty: hard
minutes: 30
concepts: MaybeUninit, const generics, Drop, swap_remove, drop_in_place

`ArrayVec<T, N>` stores up to `N` values inside itself, with no heap allocation. Embedded code and hot paths use this shape for small buffers. Implement:

- `new()`, an empty vector.
- `push(value) -> Result<(), T>`, which hands the value back when the vector is full.
- `pop() -> Option<T>`.
- `swap_remove(index) -> Option<T>`, which removes the element at `index` and moves the last element into its place. It returns `None` for an index that is out of range.
- `truncate(len)`, which drops the elements from `len` onward and does nothing if `len` is not smaller than the current length.
- `as_slice()` and `len()`.
- `Drop`, which drops the remaining elements.

The grader fills the vector with values that count how many of them are alive. With capacity 4, pushing 1, 2 and 3 and calling `swap_remove(0)` returns 1 and leaves `[3, 2]` with two values alive. After the vector is dropped, none may be alive. A value dropped twice or never is reported.

### Hints
- std::array::from_fn(|_| MaybeUninit::uninit()) builds the slot array for any N in safe code.
- In swap_remove, read the removed value out, then move the last slot's bits into the hole with assume_init_read and write. Lower len so the last slot counts as empty.
- truncate and Drop can share one helper that calls drop_in_place on a raw slice of the live tail.

### Starter
```rust
use std::mem::MaybeUninit;

struct ArrayVec<T, const N: usize> {
    slots: [MaybeUninit<T>; N],
    len: usize,
}

impl<T, const N: usize> ArrayVec<T, N> {
    fn new() -> Self {
        ArrayVec { slots: std::array::from_fn(|_| MaybeUninit::uninit()), len: 0 }
    }

    fn len(&self) -> usize {
        self.len
    }

    fn push(&mut self, value: T) -> Result<(), T> {
        Err(value)
    }

    fn pop(&mut self) -> Option<T> {
        None
    }

    fn swap_remove(&mut self, index: usize) -> Option<T> {
        None
    }

    fn truncate(&mut self, len: usize) {
    }

    fn as_slice(&self) -> &[T] {
        &[]
    }
}
```

### Solution
```rust
use std::mem::MaybeUninit;

// Invariant: slots[..len] are initialized, slots[len..] are not.
struct ArrayVec<T, const N: usize> {
    slots: [MaybeUninit<T>; N],
    len: usize,
}

impl<T, const N: usize> ArrayVec<T, N> {
    fn new() -> Self {
        ArrayVec { slots: std::array::from_fn(|_| MaybeUninit::uninit()), len: 0 }
    }

    fn len(&self) -> usize {
        self.len
    }

    fn push(&mut self, value: T) -> Result<(), T> {
        if self.len == N {
            return Err(value);
        }
        self.slots[self.len].write(value);
        self.len += 1;
        Ok(())
    }

    fn pop(&mut self) -> Option<T> {
        if self.len == 0 {
            return None;
        }
        self.len -= 1;
        // SAFETY: the slot was initialized, and lowering len marks it empty.
        Some(unsafe { self.slots[self.len].assume_init_read() })
    }

    fn swap_remove(&mut self, index: usize) -> Option<T> {
        if index >= self.len {
            return None;
        }
        self.len -= 1;
        // SAFETY: index and the old last slot are both initialized. After the two reads
        // the last slot counts as empty, and the hole at index is refilled unless it was the last.
        unsafe {
            let removed = self.slots[index].assume_init_read();
            if index != self.len {
                let last = self.slots[self.len].assume_init_read();
                self.slots[index].write(last);
            }
            Some(removed)
        }
    }

    fn truncate(&mut self, len: usize) {
        if len >= self.len {
            return;
        }
        let first = self.slots[len..].as_mut_ptr().cast::<T>();
        let tail = std::ptr::slice_from_raw_parts_mut(first, self.len - len);
        self.len = len;
        // SAFETY: the tail was initialized, and len already excludes it.
        unsafe { std::ptr::drop_in_place(tail) }
    }

    fn as_slice(&self) -> &[T] {
        // SAFETY: the first len slots are initialized, and MaybeUninit<T> has the layout of T.
        unsafe { std::slice::from_raw_parts(self.slots.as_ptr().cast::<T>(), self.len) }
    }
}

impl<T, const N: usize> Drop for ArrayVec<T, N> {
    fn drop(&mut self) {
        self.truncate(0);
    }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(capacity, ops):
    items, out = [], []
    for op, value in ops:
        if op == 0:
            ok = len(items) < capacity
            if ok:
                items.append(value)
            result = int(ok)
        elif op == 1:
            result = items.pop() if items else -1
        elif op == 2:
            if 0 <= value < len(items):
                result = items[value]
                last = items.pop()
                if value < len(items):
                    items[value] = last
            else:
                result = -1
        else:
            del items[max(value, 0):]
            result = len(items)
        out.append([result, len(items)])
    return [out, items, 0]


def cases():
    churn = [((i * 5) % 4 if i % 3 else 0, (i * 7) % 19) for i in range(4000)]
    return [{"capacity": c, "ops": o} for c, o in [
        (4, [(0, 1), (0, 2), (0, 3), (2, 0)]), (4, []), (1, [(0, 9), (0, 8), (1, 0), (1, 0), (0, 7)]),
        (4, [(0, 1), (0, 2), (0, 3), (0, 4), (0, 5), (3, 2), (3, 9), (0, 6), (3, 0), (1, 0)]),
        (4, [(2, 0), (0, 5), (2, 1), (2, 0), (2, 0)]), (16, [(0, i) for i in range(20)] + [(2, 15), (2, 0), (2, 7), (3, 3)]),
        (4, [(0, 1), (0, 2), (2, 1), (2, 0), (0, 3), (0, 4), (0, 5), (2, 1)]), (16, churn)]]


def build():
    return Problem(slug="array_vec", title="Build a fixed-capacity vector", difficulty="hard",
                   summary="MaybeUninit, const generics, Drop, swap_remove, drop_in_place", params=["capacity", "ops"],
                   reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

mod support {
    use std::cell::Cell;
    use std::rc::Rc;

    pub struct Tracked {
        pub value: i64,
        alive: Rc<Cell<i64>>,
        dropped: bool,
    }

    impl Tracked {
        pub fn new(value: i64, alive: &Rc<Cell<i64>>) -> Tracked {
            alive.set(alive.get() + 1);
            Tracked { value, alive: Rc::clone(alive), dropped: false }
        }
    }

    impl Drop for Tracked {
        fn drop(&mut self) {
            assert!(!self.dropped, "a value was dropped twice");
            self.dropped = true;
            self.alive.set(self.alive.get() - 1);
        }
    }

    pub fn counter() -> Rc<Cell<i64>> {
        Rc::new(Cell::new(0))
    }
}

fn run<const N: usize>(ops: &[(i32, i64)]) -> (Vec<(i64, i64)>, Vec<i64>, i64) {
    let alive = support::counter();
    let mut items: ArrayVec<support::Tracked, N> = ArrayVec::new();
    let mut out = Vec::new();
    for &(op, value) in ops {
        let result = match op {
            0 => items.push(support::Tracked::new(value, &alive)).is_ok() as i64,
            1 => items.pop().map_or(-1, |t| t.value),
            2 => items.swap_remove(value as usize).map_or(-1, |t| t.value),
            _ => {
                items.truncate(value as usize);
                items.len() as i64
            }
        };
        assert_eq!(alive.get(), items.len() as i64, "live values do not match len");
        out.push((result, items.len() as i64));
    }
    let left: Vec<i64> = items.as_slice().iter().map(|t| t.value).collect();
    drop(items);
    (out, left, alive.get())
}

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let capacity: usize = gym_io::arg(args, 0);
        let ops: Vec<(i32, i64)> = gym_io::arg(args, 1);
        gym_io::timed(move || match capacity {
            1 => run::<1>(&ops),
            4 => run::<4>(&ops),
            _ => run::<16>(&ops),
        })
    }));
}
```

### Editorial
The comment above the struct states the invariant, and every method can be checked against it in isolation.

`push` uses the safe `write`, which moves the value in without dropping the slot's previous contents. That is correct here because slots at or past `len` hold nothing.

`pop` and `swap_remove` lower `len` first and then read. `assume_init_read` makes a bitwise copy and leaves the bits in place. The copy is now the only owner, and the slot must be treated as empty. In `swap_remove` the last element is read the same way and written into the hole. When `index` is the last position there is nothing to move, and skipping the move avoids reading the slot twice.

`truncate` builds a raw `*mut [T]` over the tail and calls `drop_in_place`, which runs each destructor where the value sits. `len` is updated before the destructors run. If one of them panics, the vector no longer claims those slots, so they cannot be dropped again during unwinding. Some values may leak in that case, which is safe. A double drop would not be.

`Drop` reuses `truncate(0)`. Without this impl the vector would leak everything it holds, because `MaybeUninit` has no destructor.

The harness counts live values after every operation and marks each value when it is dropped. That catches a leak, a double drop and an element left behind in a slot the vector no longer tracks. Run a type like this under Miri as well, since reading a slot that was never written may not fail on its own.

```rust
use std::mem::MaybeUninit;

// Invariant: slots[..len] are initialized, slots[len..] are not.
struct ArrayVec<T, const N: usize> {
    slots: [MaybeUninit<T>; N],
    len: usize,
}

impl<T, const N: usize> ArrayVec<T, N> {
    fn new() -> Self {
        ArrayVec { slots: std::array::from_fn(|_| MaybeUninit::uninit()), len: 0 }
    }

    fn len(&self) -> usize {
        self.len
    }

    fn push(&mut self, value: T) -> Result<(), T> {
        if self.len == N {
            return Err(value);
        }
        self.slots[self.len].write(value);
        self.len += 1;
        Ok(())
    }

    fn pop(&mut self) -> Option<T> {
        if self.len == 0 {
            return None;
        }
        self.len -= 1;
        // SAFETY: the slot was initialized, and lowering len marks it empty.
        Some(unsafe { self.slots[self.len].assume_init_read() })
    }

    fn swap_remove(&mut self, index: usize) -> Option<T> {
        if index >= self.len {
            return None;
        }
        self.len -= 1;
        // SAFETY: index and the old last slot are both initialized. After the two reads
        // the last slot counts as empty, and the hole at index is refilled unless it was the last.
        unsafe {
            let removed = self.slots[index].assume_init_read();
            if index != self.len {
                let last = self.slots[self.len].assume_init_read();
                self.slots[index].write(last);
            }
            Some(removed)
        }
    }

    fn truncate(&mut self, len: usize) {
        if len >= self.len {
            return;
        }
        let first = self.slots[len..].as_mut_ptr().cast::<T>();
        let tail = std::ptr::slice_from_raw_parts_mut(first, self.len - len);
        self.len = len;
        // SAFETY: the tail was initialized, and len already excludes it.
        unsafe { std::ptr::drop_in_place(tail) }
    }

    fn as_slice(&self) -> &[T] {
        // SAFETY: the first len slots are initialized, and MaybeUninit<T> has the layout of T.
        unsafe { std::slice::from_raw_parts(self.slots.as_ptr().cast::<T>(), self.len) }
    }
}

impl<T, const N: usize> Drop for ArrayVec<T, N> {
    fn drop(&mut self) {
        self.truncate(0);
    }
}
```

## Own heap nodes through raw pointers
id: nonnull_owner
minutes: 12
summary: Turn a Box into a raw pointer to store it in two places, and turn it back into a Box exactly once to free it.
concepts: NonNull, Box::leak, Box::from_raw, Drop, PhantomData, ownership invariants

The linked stack of chapter 28 reaches every node through `Option<Box<Node>>`, and adding at the far end means walking the whole list. A queue wants a second pointer to the last node. That node is already owned by the node before it, and safe Rust allows one owner. The standard collections solve this with raw pointers and a clear rule for who frees what.

```rust
use std::marker::PhantomData;
use std::ptr::NonNull;

struct Node<T> {
    value: T,
    next: Option<NonNull<Node<T>>>,
}

struct Queue<T> {
    head: Option<NonNull<Node<T>>>,
    tail: Option<NonNull<Node<T>>>,
    _owns: PhantomData<Box<Node<T>>>,
}

impl<T> Queue<T> {
    fn new() -> Self {
        Queue { head: None, tail: None, _owns: PhantomData }
    }

    fn push(&mut self, value: T) {
        let node = Box::new(Node { value, next: None });
        let node = NonNull::from(Box::leak(node));
        match self.tail {
            // SAFETY: tail points to a node this queue owns, and &mut self
            // guarantees that no other reference to that node exists.
            Some(mut tail) => unsafe { tail.as_mut().next = Some(node) },
            None => self.head = Some(node),
        }
        self.tail = Some(node);
    }

    fn pop(&mut self) -> Option<T> {
        let head = self.head?;
        // SAFETY: head came from Box::leak in push. It leaves the queue here,
        // so this is the only time the box is rebuilt.
        let node = unsafe { Box::from_raw(head.as_ptr()) };
        self.head = node.next;
        if self.head.is_none() {
            self.tail = None;
        }
        Some(node.value)
    }
}

impl<T> Drop for Queue<T> {
    fn drop(&mut self) {
        while self.pop().is_some() {}
    }
}

fn main() {
    let mut queue = Queue::new();
    queue.push(String::from("a"));
    queue.push(String::from("b"));
    assert_eq!(queue.pop().as_deref(), Some("a"));
    queue.push(String::from("c"));
    assert_eq!(queue.pop().as_deref(), Some("b"));
    assert_eq!(queue.pop().as_deref(), Some("c"));
    assert_eq!(queue.pop(), None);

    queue.push(String::from("freed by Drop"));
    let pointer = std::mem::size_of::<Option<NonNull<Node<u8>>>>();
    assert_eq!(pointer, std::mem::size_of::<usize>());
}
```

**Giving up and taking back ownership.** `Box::leak` consumes the box and returns a reference to memory that nothing will free. `NonNull::from` turns that reference into a raw pointer. From here on the compiler tracks nothing, and the queue's own rule takes over: every node reachable from `head` was leaked by `push` and is turned back into a box by `pop`, once. `Box::from_raw` is the reverse of the leak. When that box goes out of scope at the end of `pop`, the node is freed. The value has been moved out of it before.

**Why NonNull.** `NonNull<T>` is a `*mut T` that promises not to be null. The promise gives `Option<NonNull<T>>` the size of one pointer, with `None` stored as the null address. The last assertion checks that. `NonNull` is also covariant in `T`, unlike `*mut T`, which is the right choice for a container that owns its elements.

**The invariant you must keep.** `tail` is `Some` exactly when `head` is `Some`, and it points to the last node. Delete the three lines that reset `tail` in `pop`. The program still compiles, and it may even pass its assertions. After the queue runs empty, `tail` points to freed memory, and the next `push` writes through it. That is undefined behavior. `cargo +nightly miri run` reports it as a use after free. Tests alone cannot show that unsafe code is correct, so run it under Miri.

**What the compiler still knows.** Remove the `Drop` implementation and no error appears. The last string simply leaks. `PhantomData<Box<Node<T>>>` tells the compiler that the queue owns nodes although no field has that type. The raw pointers also make `Queue<T>` neither `Send` nor `Sync`. Add `std::thread::spawn(move || drop(queue));` at the end of `main` and E0277 says that `NonNull<Node<String>>` cannot be sent between threads safely. A queue of `Send` values would be safe to move to another thread. You would have to state that yourself with `unsafe impl<T: Send> Send for Queue<T> {}`, and the claim would then be yours to defend.

## Build a double-ended queue with raw pointers
id: raw_deque
summary: Link nodes in both directions with NonNull, keep head, tail and length consistent, and free every node exactly once.
difficulty: hard
minutes: 35
concepts: NonNull, Box::from_raw, doubly linked list, Drop, unsafe invariants

Implement a doubly linked `Deque<T>`. Every node points to its neighbors on both sides, so both ends support insertion and removal in constant time.

- `push_front(value)` and `push_back(value)` add a node at that end.
- `pop_front()` and `pop_back()` remove the node at that end and return its value, or `None` when the deque is empty.
- `front()` and `back()` return a reference to the value at that end.
- `len()` is given. Keep the `len` field correct.
- Add a `Drop` implementation that frees the remaining nodes.

After `push_back(1)`, `push_back(2)`, `push_front(0)` the deque holds 0, 1, 2. `pop_back()` then returns `Some(2)` and `front()` returns `Some(&0)`.

The grader stores values that count how often they are dropped. At the end every value pushed must have been dropped exactly once. A node that is never freed counts as a leak.

### Hints
- Allocate with Box::new, then NonNull::from(Box::leak(node)). The new front node has prev None and next equal to the old head.
- When the deque was empty, a push must set both head and tail. When a pop removes the last node, it must clear both.
- In pop_front, rebuild the box with Box::from_raw(head.as_ptr()), move head to node.next and clear the prev link of the new head.
- pop_back is the mirror image. Swap head with tail and next with prev.
- Drop can call pop_front until it returns None.

### Starter
```rust
use std::marker::PhantomData;
use std::ptr::NonNull;

struct Node<T> {
    value: T,
    prev: Option<NonNull<Node<T>>>,
    next: Option<NonNull<Node<T>>>,
}

struct Deque<T> {
    head: Option<NonNull<Node<T>>>,
    tail: Option<NonNull<Node<T>>>,
    len: usize,
    _owns: PhantomData<Box<Node<T>>>,
}

impl<T> Deque<T> {
    fn new() -> Self {
        Deque { head: None, tail: None, len: 0, _owns: PhantomData }
    }

    fn len(&self) -> usize {
        self.len
    }

    fn push_front(&mut self, value: T) {
    }

    fn push_back(&mut self, value: T) {
    }

    fn pop_front(&mut self) -> Option<T> {
        None
    }

    fn pop_back(&mut self) -> Option<T> {
        None
    }

    fn front(&self) -> Option<&T> {
        None
    }

    fn back(&self) -> Option<&T> {
        None
    }
}
```

### Solution
```rust
use std::marker::PhantomData;
use std::ptr::NonNull;

struct Node<T> {
    value: T,
    prev: Option<NonNull<Node<T>>>,
    next: Option<NonNull<Node<T>>>,
}

struct Deque<T> {
    head: Option<NonNull<Node<T>>>,
    tail: Option<NonNull<Node<T>>>,
    len: usize,
    _owns: PhantomData<Box<Node<T>>>,
}

impl<T> Deque<T> {
    fn new() -> Self {
        Deque { head: None, tail: None, len: 0, _owns: PhantomData }
    }

    fn len(&self) -> usize {
        self.len
    }

    fn push_front(&mut self, value: T) {
        let node = Box::new(Node { value, prev: None, next: self.head });
        let node = NonNull::from(Box::leak(node));
        match self.head {
            // SAFETY: head is a live node owned by this deque, and &mut self
            // excludes every other reference to it.
            Some(mut head) => unsafe { head.as_mut().prev = Some(node) },
            None => self.tail = Some(node),
        }
        self.head = Some(node);
        self.len += 1;
    }

    fn push_back(&mut self, value: T) {
        let node = Box::new(Node { value, prev: self.tail, next: None });
        let node = NonNull::from(Box::leak(node));
        match self.tail {
            // SAFETY: as in push_front, for the tail node.
            Some(mut tail) => unsafe { tail.as_mut().next = Some(node) },
            None => self.head = Some(node),
        }
        self.tail = Some(node);
        self.len += 1;
    }

    fn pop_front(&mut self) -> Option<T> {
        let head = self.head?;
        // SAFETY: head was leaked by a push and is unlinked below, so the box
        // is rebuilt exactly once.
        let node = unsafe { Box::from_raw(head.as_ptr()) };
        self.head = node.next;
        match self.head {
            // SAFETY: the new head is a live node owned by this deque.
            Some(mut next) => unsafe { next.as_mut().prev = None },
            None => self.tail = None,
        }
        self.len -= 1;
        Some(node.value)
    }

    fn pop_back(&mut self) -> Option<T> {
        let tail = self.tail?;
        // SAFETY: as in pop_front, for the tail node.
        let node = unsafe { Box::from_raw(tail.as_ptr()) };
        self.tail = node.prev;
        match self.tail {
            // SAFETY: the new tail is a live node owned by this deque.
            Some(mut prev) => unsafe { prev.as_mut().next = None },
            None => self.head = None,
        }
        self.len -= 1;
        Some(node.value)
    }

    fn front(&self) -> Option<&T> {
        // SAFETY: head is live while &self is borrowed, and no &mut to the
        // node can exist at the same time.
        self.head.map(|node| unsafe { &(*node.as_ptr()).value })
    }

    fn back(&self) -> Option<&T> {
        // SAFETY: as in front, for the tail node.
        self.tail.map(|node| unsafe { &(*node.as_ptr()).value })
    }
}

impl<T> Drop for Deque<T> {
    fn drop(&mut self) {
        while self.pop_front().is_some() {}
    }
}
```

### Files
```python file=problem.py
from collections import deque

from gymkit.spec import Problem


def reference(ops):
    items, results = deque(), []
    for op in ops:
        kind, _, number = op.partition(":")
        if kind == "pf":
            items.appendleft(int(number))
        elif kind == "pb":
            items.append(int(number))
        elif kind == "of":
            results.append(items.popleft() if items else None)
        elif kind == "ob":
            results.append(items.pop() if items else None)
        elif kind == "f":
            results.append(items[0] if items else None)
        else:
            results.append(items[-1] if items else None)
    return [results, len(items), 0]


def cases():
    kinds = ["pf", "pb", "of", "ob", "f", "b", "pb", "pf", "pb"]
    state = 12345
    big = []
    for i in range(100000):
        state = (state * 1103515245 + 12345) % 2**31
        kind = kinds[(state >> 8) % len(kinds)]
        big.append("%s:%d" % (kind, i) if kind in ("pf", "pb") else kind)
    drain = ["pb:%d" % i for i in range(300)] + ["of", "ob"] * 200
    rows = [
        ["pb:1", "pb:2", "pf:0", "ob", "f", "b"],
        [],
        ["of", "ob", "f", "b"],
        ["pf:7", "f", "b", "of", "of", "f"],
        ["pb:7", "ob", "ob", "pb:8", "pf:9", "b", "f"],
        ["pf:1", "pf:2", "pf:3", "ob", "ob", "ob", "ob"],
        ["pb:1", "pb:2", "pb:3", "of", "of", "of", "of", "pb:4", "f", "b"],
        ["pb:-5", "pf:-6", "pb:-7"],
        ["pf:1", "pb:2", "of", "pb:3", "ob", "ob", "pf:4", "pb:5", "f", "b"],
        drain, big,
    ]
    return [{"ops": ops} for ops in rows]


def build():
    return Problem(slug="raw_deque", title="Build a double-ended queue with raw pointers", difficulty="hard",
                   summary="NonNull, Box::from_raw, doubly linked list, Drop, unsafe invariants", params=["ops"],
                   reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

mod support {
    pub struct Tracked {
        pub value: i64,
        pub drops: std::rc::Rc<std::cell::Cell<i64>>,
    }

    impl Drop for Tracked {
        fn drop(&mut self) {
            self.drops.set(self.drops.get() + 1);
        }
    }
}

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let ops: Vec<String> = gym_io::arg(args, 0);
        gym_io::timed(move || {
            let drops = std::rc::Rc::new(std::cell::Cell::new(0i64));
            let track = |text: &str| support::Tracked {
                value: text.parse().unwrap_or(0),
                drops: std::rc::Rc::clone(&drops),
            };
            let mut deque: Deque<support::Tracked> = Deque::new();
            let mut results: Vec<Option<i64>> = Vec::new();
            let mut pushed = 0i64;
            for op in &ops {
                match op.split_once(':') {
                    Some(("pf", number)) => {
                        deque.push_front(track(number));
                        pushed += 1;
                    }
                    Some((_, number)) => {
                        deque.push_back(track(number));
                        pushed += 1;
                    }
                    None => results.push(match op.as_str() {
                        "of" => deque.pop_front().map(|item| item.value),
                        "ob" => deque.pop_back().map(|item| item.value),
                        "f" => deque.front().map(|item| item.value),
                        _ => deque.back().map(|item| item.value),
                    }),
                }
            }
            let len = deque.len();
            drop(deque);
            (results, len, pushed - drops.get())
        })
    }));
}
```

### Editorial
The deque has four pieces of state that must agree: `head`, `tail`, `len` and the links inside the nodes. Each method leaves them consistent, and each `unsafe` block relies on the methods before it having done so.

| Invariant | Who relies on it |
|---|---|
| `head` and `tail` are both `None` or both `Some` | Every push and pop, to detect the empty deque |
| The head has `prev: None`, the tail has `next: None` | A pop, which makes the neighbor the new end |
| Every linked node was leaked from a `Box` exactly once | `Box::from_raw`, which must not free a node twice |
| `len` equals the number of linked nodes | Callers of `len` |

A push builds the node with its outward link already set, hooks it to the old end if there was one and otherwise fills the other end pointer too. A pop takes the box back, moves the end pointer inward and cuts the link that pointed at the removed node. The case that is easy to miss is the last node: the opposite end pointer must be cleared, or it dangles.

`front` and `back` return references that borrow `self`. The closure dereferences the raw pointer, which is sound because a shared borrow of the deque keeps every `&mut self` method from running while the reference lives.

`Drop` reuses `pop_front`, which keeps all the pointer logic in one place. Popping also drops each value, so the grader's counters reach the number of pushes. Without the implementation nothing is reported at compile time. The nodes stay allocated, and the grader counts them as leaks.

This is how `std::collections::LinkedList` is built. In practice `VecDeque` is faster for almost every workload, because its elements sit next to each other in memory. A linked list earns its place when you need to splice lists or remove a node through a handle in constant time, as the LRU cache at the end of the course does with indices.

```rust
use std::marker::PhantomData;
use std::ptr::NonNull;

struct Node<T> {
    value: T,
    prev: Option<NonNull<Node<T>>>,
    next: Option<NonNull<Node<T>>>,
}

struct Deque<T> {
    head: Option<NonNull<Node<T>>>,
    tail: Option<NonNull<Node<T>>>,
    len: usize,
    _owns: PhantomData<Box<Node<T>>>,
}

impl<T> Deque<T> {
    fn new() -> Self {
        Deque { head: None, tail: None, len: 0, _owns: PhantomData }
    }

    fn len(&self) -> usize {
        self.len
    }

    fn push_front(&mut self, value: T) {
        let node = Box::new(Node { value, prev: None, next: self.head });
        let node = NonNull::from(Box::leak(node));
        match self.head {
            // SAFETY: head is a live node owned by this deque, and &mut self
            // excludes every other reference to it.
            Some(mut head) => unsafe { head.as_mut().prev = Some(node) },
            None => self.tail = Some(node),
        }
        self.head = Some(node);
        self.len += 1;
    }

    fn push_back(&mut self, value: T) {
        let node = Box::new(Node { value, prev: self.tail, next: None });
        let node = NonNull::from(Box::leak(node));
        match self.tail {
            // SAFETY: as in push_front, for the tail node.
            Some(mut tail) => unsafe { tail.as_mut().next = Some(node) },
            None => self.head = Some(node),
        }
        self.tail = Some(node);
        self.len += 1;
    }

    fn pop_front(&mut self) -> Option<T> {
        let head = self.head?;
        // SAFETY: head was leaked by a push and is unlinked below, so the box
        // is rebuilt exactly once.
        let node = unsafe { Box::from_raw(head.as_ptr()) };
        self.head = node.next;
        match self.head {
            // SAFETY: the new head is a live node owned by this deque.
            Some(mut next) => unsafe { next.as_mut().prev = None },
            None => self.tail = None,
        }
        self.len -= 1;
        Some(node.value)
    }

    fn pop_back(&mut self) -> Option<T> {
        let tail = self.tail?;
        // SAFETY: as in pop_front, for the tail node.
        let node = unsafe { Box::from_raw(tail.as_ptr()) };
        self.tail = node.prev;
        match self.tail {
            // SAFETY: the new tail is a live node owned by this deque.
            Some(mut prev) => unsafe { prev.as_mut().next = None },
            None => self.head = None,
        }
        self.len -= 1;
        Some(node.value)
    }

    fn front(&self) -> Option<&T> {
        // SAFETY: head is live while &self is borrowed, and no &mut to the
        // node can exist at the same time.
        self.head.map(|node| unsafe { &(*node.as_ptr()).value })
    }

    fn back(&self) -> Option<&T> {
        // SAFETY: as in front, for the tail node.
        self.tail.map(|node| unsafe { &(*node.as_ptr()).value })
    }
}

impl<T> Drop for Deque<T> {
    fn drop(&mut self) {
        while self.pop_front().is_some() {}
    }
}
```

## Size, alignment and layout
id: memory_layout
minutes: 10
summary: Measure types with size_of and align_of and explain padding, niches, zero-sized types and wide pointers.
concepts: size_of, align_of, repr(C), padding, niche, zero-sized types, fat pointers

Every type has a size in bytes and an alignment, the power of two its address must be a multiple of. Knowing both explains why reordering fields saves memory, why `Option<Box<T>>` is free and what a `&str` looks like in a register.

```rust
use std::mem::{align_of, size_of, size_of_val};
use std::num::NonZeroU32;

struct Loose {
    a: u8,
    b: u32,
    c: u16,
}

#[repr(C)]
struct InOrder {
    a: u8,
    b: u32,
    c: u16,
}

#[repr(C)]
struct Sorted {
    b: u32,
    c: u16,
    a: u8,
}

#[repr(transparent)]
struct Meters(f64);

struct Marker;

fn main() {
    assert_eq!((size_of::<u8>(), size_of::<u16>(), size_of::<u32>()), (1, 2, 4));
    assert_eq!((size_of::<InOrder>(), align_of::<InOrder>()), (12, 4));
    assert_eq!(size_of::<Sorted>(), 8);
    assert_eq!(size_of::<Loose>(), 8);

    assert_eq!(size_of::<Meters>(), size_of::<f64>());
    assert_eq!(size_of::<Marker>(), 0);
    assert_eq!(size_of::<[Marker; 1000]>(), 0);

    let word = size_of::<usize>();
    assert_eq!(size_of::<Box<u64>>(), word);
    assert_eq!(size_of::<Option<Box<u64>>>(), word);
    assert_eq!(size_of::<Option<&u8>>(), word);
    assert_eq!(size_of::<Option<u32>>(), 8);
    assert_eq!(size_of::<Option<NonZeroU32>>(), 4);

    assert_eq!(size_of::<&[u8]>(), 2 * word);
    assert_eq!(size_of::<&str>(), 2 * word);
    assert_eq!(size_of::<Box<dyn Fn()>>(), 2 * word);
    assert_eq!(size_of::<String>(), 3 * word);
    assert_eq!(size_of_val(&[0u16; 5]), 10);

    let offset = 7;
    let add = move |x: i32| x + offset;
    let plain = |x: i32| x + 1;
    assert_eq!((size_of_val(&add), size_of_val(&plain)), (4, 0));
    assert_eq!(add(1) + plain(1), 10);

    let loose = Loose { a: 1, b: 2, c: 3 };
    assert_eq!(loose.a as u32 + loose.b + loose.c as u32, 6);
}
```

**Padding.** With `#[repr(C)]` fields are laid out in declaration order, as a C compiler would. `InOrder` places `a` at offset 0. `b` needs an address that is a multiple of 4, so three padding bytes follow `a` and `b` sits at offset 4. `c` goes at 8. The struct's alignment is the largest field alignment, 4, and the size is rounded up to a multiple of it: 12. `Sorted` holds the same fields from largest to smallest and needs 8 bytes.

| `InOrder` byte | 0 | 1–3 | 4–7 | 8–9 | 10–11 |
|---|---|---|---|---|---|
| Content | `a` | padding | `b` | `c` | padding |

**The default representation.** Without an attribute the compiler may reorder fields, and today it sorts them to reduce padding. `Loose` is 8 bytes. The order is unspecified, so use `repr(C)` whenever the layout is part of a contract: FFI, file formats mapped onto structs, or shared memory. `repr(transparent)` promises that a one-field wrapper has exactly the layout of its field.

**Zero-sized types.** `Marker` occupies no memory. An array of a thousand of them is also empty. `PhantomData`, unit structs and closures that capture nothing are all zero-sized, which is why marker types and stateless closures are free.

**Niches.** A `Box` or a reference is never null, so the compiler uses the null address to encode `None`. `Option<Box<u64>>` is one word. `u32` has no spare bit pattern, so `Option<u32>` needs a separate tag and grows to 8 bytes. `NonZeroU32` gives up the value 0 and gets the optimization back.

**Wide pointers.** A reference to a slice or `str` carries the address and the length. A reference or box of a `dyn` type carries the address and a vtable pointer. Both are two words. `String` and `Vec` are three: pointer, capacity and length.

**Closures.** A closure is a struct of its captures. `add` moves a copy of the `i32` into itself and is four bytes. Without `move` it would hold a reference to `offset` and be one word. `plain` captures nothing and has size 0, so passing it to a generic function costs nothing at all.

Sizes of 12 and 8 hold on every mainstream platform. The assertions written with `word` hold on both 32-bit and 64-bit targets.

## Compute a C struct layout
id: repr_c_layout
summary: Compute field offsets, total size and alignment the way repr(C) does.
difficulty: medium
minutes: 18
concepts: alignment, padding, repr(C), rounding up, layout

Each field is given as (size, alignment) in bytes. Alignments are powers of two. Lay the fields out in order using the C rule:

1. The offset of a field is the smallest multiple of its alignment that is not below the end of the previous field.
2. The alignment of the struct is the largest field alignment, or 1 with no fields.
3. The size of the struct is the end of the last field, rounded up to a multiple of the struct's alignment.

Return the offsets, the size and the alignment. For the fields (1, 1), (4, 4), (2, 2) the offsets are 0, 4, 8, the size is 12 and the alignment is 4. A field of size 0 still has an offset and still contributes its alignment.

### Hints
- To round n up to a multiple of a power of two a: (n + a - 1) & !(a - 1). n.next_multiple_of(a) says the same in words.
- Track the running end and the largest alignment in one pass over the fields.

### Starter
```rust
fn solve(fields: &[(usize, usize)]) -> (Vec<usize>, usize, usize) {
    (Vec::new(), 0, 1)
}
```

### Solution
```rust
fn solve(fields: &[(usize, usize)]) -> (Vec<usize>, usize, usize) {
    fn round_up(n: usize, align: usize) -> usize {
        (n + align - 1) & !(align - 1)
    }
    let mut offsets = Vec::with_capacity(fields.len());
    let mut end = 0;
    let mut align = 1;
    for &(size, field_align) in fields {
        let offset = round_up(end, field_align);
        offsets.push(offset);
        end = offset + size;
        align = align.max(field_align);
    }
    (offsets, round_up(end, align), align)
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(fields):
    offsets, end, align = [], 0, 1
    for size, a in fields:
        offset = -(-end // a) * a
        offsets.append(offset)
        end = offset + size
        align = max(align, a)
    return [offsets, -(-end // align) * align, align]


def cases():
    sizes = [1, 2, 4, 8, 16]
    return [{"fields": f} for f in [
        [(1, 1), (4, 4), (2, 2)], [], [(4, 4), (2, 2), (1, 1)], [(1, 1)], [(1, 1), (8, 8)], [(8, 8), (1, 1)],
        [(0, 8), (1, 1)], [(1, 1), (0, 4)], [(3, 1), (3, 1), (2, 2)], [(1, 1), (1, 1), (1, 1), (4, 4), (1, 1), (16, 16)],
        [(24, 8), (12, 4), (1, 1), (16, 8)], [(0, 1), (0, 1)], [(5, 1), (2, 2), (5, 1), (4, 4), (5, 1), (8, 8)],
        [(sizes[(i * 3) % 5], sizes[(i * 3) % 5]) for i in range(1000)]]]


def build():
    return Problem(slug="repr_c_layout", title="Compute a C struct layout", difficulty="medium",
                   summary="alignment, padding, repr(C), rounding up, layout", params=["fields"],
                   reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let fields: Vec<(usize, usize)> = gym_io::arg(args, 0);
        gym_io::timed(move || solve(&fields))
    }));
}
```

### Editorial
One pass keeps two numbers: where the previous field ended and the largest alignment seen. Each field is placed at the next multiple of its own alignment, and the struct's size is rounded once at the end.

The bit trick works because an alignment is a power of two. `align - 1` is a mask of the low bits. Adding it pushes `n` past the next boundary unless it is already on one, and clearing the low bits snaps the sum back to that boundary. `usize::next_multiple_of`, stable since Rust 1.73, does the same for any divisor.

The trailing padding exists so that arrays work: element `i` of `[T; n]` lives at `i * size_of::<T>()`, and that address must be aligned for every `i`. This is also why a zero-sized field with a large alignment can change a struct's size without storing anything.

You can check an answer against the compiler. Declare a `#[repr(C)]` struct with matching fields and compare `size_of`, `align_of` and, since Rust 1.77, `std::mem::offset_of!`.

```rust
fn solve(fields: &[(usize, usize)]) -> (Vec<usize>, usize, usize) {
    fn round_up(n: usize, align: usize) -> usize {
        (n + align - 1) & !(align - 1)
    }
    let mut offsets = Vec::with_capacity(fields.len());
    let mut end = 0;
    let mut align = 1;
    for &(size, field_align) in fields {
        let offset = round_up(end, field_align);
        offsets.push(offset);
        end = offset + size;
        align = align.max(field_align);
    }
    (offsets, round_up(end, align), align)
}
```

## Call C and be called from C
id: ffi_calls
minutes: 10
summary: Declare C functions, convert strings at the boundary and pass a Rust function to C as a callback.
concepts: extern "C", FFI, CString, CStr, callbacks, no_mangle

Rust can call any library that exposes a C interface, and C can call Rust. The compiler cannot check a foreign function's signature or behavior, so every call is unsafe and every declaration is a promise you make by hand.

```rust
use std::ffi::{c_char, c_int, c_void, CStr, CString};

extern "C" {
    fn strlen(text: *const c_char) -> usize;
    fn abs(value: c_int) -> c_int;
    fn qsort(
        base: *mut c_void,
        count: usize,
        width: usize,
        compare: extern "C" fn(*const c_void, *const c_void) -> c_int,
    );
}

extern "C" fn descending(a: *const c_void, b: *const c_void) -> c_int {
    // SAFETY: qsort passes pointers to two elements of the i32 array given below.
    let (a, b) = unsafe { (*a.cast::<i32>(), *b.cast::<i32>()) };
    b.cmp(&a) as c_int
}

fn c_length(text: &str) -> Option<usize> {
    let owned = CString::new(text).ok()?;
    // SAFETY: owned is NUL-terminated and lives until after the call.
    Some(unsafe { strlen(owned.as_ptr()) })
}

#[no_mangle]
pub extern "C" fn gym_add(a: c_int, b: c_int) -> c_int {
    a.wrapping_add(b)
}

fn main() {
    assert_eq!(c_length("café"), Some(5));
    assert_eq!(c_length("a\0b"), None);
    assert_eq!(unsafe { abs(-7) }, 7);

    let mut values = [3, 9, 1, 7];
    // SAFETY: the pointer, count and width describe the array, and descending reads i32 values.
    unsafe {
        qsort(values.as_mut_ptr().cast(), values.len(), std::mem::size_of::<i32>(), descending);
    }
    assert_eq!(values, [9, 7, 3, 1]);

    let bytes = b"from C\0rest";
    let text = CStr::from_bytes_until_nul(bytes).unwrap();
    assert_eq!(text.to_str(), Ok("from C"));

    let call: extern "C" fn(c_int, c_int) -> c_int = gym_add;
    assert_eq!(call(2, 3), 5);
}
```

**Declaring foreign functions.** The `extern "C"` block lists functions from the C standard library, which every Rust program on a hosted platform links already. `"C"` selects the platform's C calling convention. The types come from `std::ffi`: `c_int` is whatever `int` is on the target, and `c_char` is `i8` or `u8` depending on the platform. If a declaration disagrees with the real function, the call is undefined behavior and nothing warns you. Projects generate these blocks from header files with bindgen. In the 2024 edition the block itself is written `unsafe extern "C"`.

**Strings.** A Rust `&str` has a length and may contain zero bytes. A C string is a pointer to bytes that end at the first zero. `CString::new` copies the text, appends the terminator and fails if the text contains an interior zero. `as_ptr` lends the pointer, so the `CString` must stay alive during the call. Binding it to `owned` guarantees that. Calling `CString::new(text).unwrap().as_ptr()` in one expression drops the string at the end of the statement and leaves a dangling pointer. `CStr` is the borrowed form, for text that C gives you.

**Callbacks.** `extern "C" fn descending` is a Rust function compiled with the C calling convention. `qsort` calls it with untyped pointers, and the function casts them back. A panic must not travel through C frames. Since Rust 1.81 a panic that reaches the edge of an `extern "C"` function aborts the process.

**Exporting.** `#[no_mangle]` keeps the symbol name `gym_add` so a C program can link against it with the declaration `int gym_add(int, int);`. Build a library for C callers with `crate-type = ["cdylib"]` or `["staticlib"]` in `Cargo.toml`.

**Data across the boundary.** Only types with a defined C layout may cross: integers, floats, raw pointers, `#[repr(C)]` structs and `Option` of a reference or function pointer. A `String`, a `Vec` or a default-layout struct must be converted or passed as an opaque pointer made with `Box::into_raw`.

The pattern for a safe binding is always the one in `c_length`: a safe Rust function validates its arguments, makes one unsafe call with a `SAFETY` comment and converts the result to Rust types.

# 30 · Panics, unwinding and failure isolation
Follow what runs when a thread panics, contain a failure at a boundary and decide when a panic is the right response.

## What happens during a panic
id: panic_safety
minutes: 11
summary: Watch destructors run during unwinding, catch a panic at a boundary, read its message and recover a poisoned lock.
concepts: panic, unwinding, catch_unwind, Drop, poisoning, downcast_ref

`Result` is for failures a caller can handle: a missing file, bad input. A panic is for bugs: an index out of range, a broken invariant. By default a panic unwinds the stack. Each frame is left in turn and the destructors of its local values run, so files close and locks release.

```rust
use std::any::Any;
use std::panic::{self, AssertUnwindSafe};
use std::sync::{Arc, Mutex};

struct Noisy<'a>(&'a Mutex<Vec<&'static str>>, &'static str);

impl Drop for Noisy<'_> {
    fn drop(&mut self) {
        self.0.lock().unwrap().push(self.1);
    }
}

fn risky(log: &Mutex<Vec<&'static str>>, divisor: i32) -> i32 {
    let _outer = Noisy(log, "outer");
    let _inner = Noisy(log, "inner");
    100 / divisor
}

fn message(payload: &(dyn Any + Send)) -> &str {
    if let Some(text) = payload.downcast_ref::<&str>() {
        text
    } else if let Some(text) = payload.downcast_ref::<String>() {
        text
    } else {
        "unknown panic"
    }
}

fn main() {
    panic::set_hook(Box::new(|_| {}));

    let log = Mutex::new(Vec::new());
    let ok = panic::catch_unwind(AssertUnwindSafe(|| risky(&log, 4)));
    assert_eq!(ok.unwrap(), 25);
    let failed = panic::catch_unwind(AssertUnwindSafe(|| risky(&log, 0)));
    assert!(failed.is_err());
    assert_eq!(*log.lock().unwrap(), ["inner", "outer", "inner", "outer"]);

    let payload = panic::catch_unwind(|| panic!("plain")).unwrap_err();
    assert_eq!(payload.downcast_ref::<&str>(), Some(&"plain"));
    let code = std::env::args().count();
    let payload = panic::catch_unwind(|| panic!("code {code}")).unwrap_err();
    assert!(payload.is::<String>());
    assert_eq!(message(&*payload), "code 1");
    let payload = panic::catch_unwind(|| panic::panic_any(404u16)).unwrap_err();
    assert_eq!((message(&*payload), payload.downcast_ref::<u16>()), ("unknown panic", Some(&404)));

    let shared = Arc::new(Mutex::new(vec![1, 2, 3]));
    let clone = Arc::clone(&shared);
    let worker = std::thread::spawn(move || {
        let mut guard = clone.lock().unwrap();
        guard.push(4);
        panic!("worker failed while holding the lock");
    });
    assert!(worker.join().is_err());
    assert!(shared.is_poisoned());
    let data = shared.lock().unwrap_or_else(|poisoned| poisoned.into_inner());
    assert_eq!(*data, [1, 2, 3, 4]);
}
```

**Destructors run in both outcomes.** `risky` creates two values that log when dropped. The log shows `inner, outer` after the normal return and the same again after the division by zero. Locals are dropped in reverse order of declaration whether the function returns or unwinds. This is why the guard pattern from chapter 11 is reliable for cleanup.

**The hook and the payload.** A panic first calls the panic hook, which by default prints the message and location to standard error. The program installs an empty hook to keep its output quiet. Then unwinding starts, carrying a payload of type `Box<dyn Any + Send>`. `panic!("plain")` carries a `&'static str`. A message formatted at runtime, such as `code 1` here, carries a `String`. `panic_any` accepts any value. `downcast_ref` asks the box what it holds, and `message` tries both string types because which one you get depends on how the panic was written and on the compiler version: recent compilers fold constant format arguments into a literal.

**Where a panic stops.** `catch_unwind` runs a closure and turns a panic into `Err(payload)`. `JoinHandle::join` does the same for a thread. Use these at boundaries: a server keeps serving after one request handler panics, a thread pool keeps its worker, an FFI entry point avoids unwinding into C. Do not use them as a general error mechanism. A program compiled with `panic = "abort"` terminates at the first panic and never unwinds, so libraries cannot depend on catching.

**Unwind safety.** A closure passed to `catch_unwind` must be `UnwindSafe`. Closures that capture a `&mut` or a shared reference to something with interior mutability are not, because a panic halfway through an update could leave that data inconsistent and you would observe it afterwards. `AssertUnwindSafe` is your statement that you have considered this. Here the log may have a partial entry at worst.

**Poisoning.** The worker panics while it holds the mutex guard. Unwinding drops the guard, which releases the lock and marks it poisoned. Later calls to `lock` return `Err` so that other threads do not silently read data whose update was interrupted. `unwrap()` on that result propagates the failure, which is the usual choice. `into_inner` on the error gives you the guard when you know how to repair the data or the data cannot be half-updated, as with the single `push` here.

**Exception safety.** Code that must uphold an invariant across a call that may panic should finish its own bookkeeping first. The fixed-capacity vector in chapter 29 lowered `len` before running destructors for that reason. A panic inside a destructor that is itself running because of a panic aborts the process.

## Run jobs and report each panic
id: job_outcomes
summary: Run boxed closures in order, convert each panic into an error message and keep going.
difficulty: medium
minutes: 20
concepts: catch_unwind, AssertUnwindSafe, Box<dyn Any>, downcast_ref, FnOnce

A job runner must not die because one job has a bug. Implement `run_all`, which runs each job in order on the calling thread and returns one result per job:

- `Ok(value)` when the job returns.
- `Err(message)` when the job panics. The message is the panic's text when the payload is a `&'static str` or a `String`, and `"unknown panic"` for any other payload.

Jobs that follow a failed job must still run. The grader mixes jobs that return a number, panic with a literal, panic with a formatted message, panic with a non-string payload and divide by zero. For a job that returns 7 followed by `panic!("boom")` it expects `Ok(7)` and `Err("boom")`.

### Hints
- catch_unwind takes the job by value. A Box<dyn FnOnce() -> i32 + Send> is not UnwindSafe as far as the compiler can tell, so wrap it in AssertUnwindSafe.
- The error is a Box<dyn Any + Send>. Try downcast_ref::<&str>() first, then downcast_ref::<String>().

### Starter
```rust
type Job = Box<dyn FnOnce() -> i32 + Send>;

fn run_all(jobs: Vec<Job>) -> Vec<Result<i32, String>> {
    jobs.into_iter().map(|job| Ok(job())).collect()
}
```

### Solution
```rust
use std::panic::{catch_unwind, AssertUnwindSafe};

type Job = Box<dyn FnOnce() -> i32 + Send>;

fn run_all(jobs: Vec<Job>) -> Vec<Result<i32, String>> {
    jobs.into_iter()
        .map(|job| {
            catch_unwind(AssertUnwindSafe(job)).map_err(|payload| {
                if let Some(text) = payload.downcast_ref::<&str>() {
                    text.to_string()
                } else if let Some(text) = payload.downcast_ref::<String>() {
                    text.clone()
                } else {
                    "unknown panic".to_string()
                }
            })
        })
        .collect()
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(jobs):
    out = []
    for kind, value in jobs:
        if kind == 0:
            out.append([True, str(value * 2)])
        elif kind == 1:
            out.append([False, "boom"])
        elif kind == 2:
            out.append([False, "bad value %d" % value])
        elif kind == 3:
            out.append([False, "unknown panic"])
        else:
            out.append([False, "attempt to divide by zero"] if value == 0 else [True, str(100 // value)])
    return out


def cases():
    return [{"jobs": j} for j in [
        [(0, 7), (1, 0)], [], [(0, 1), (0, 2), (0, 3)], [(1, 0), (1, 0), (0, 5)], [(2, 41), (0, 1), (2, -3)],
        [(3, 9), (0, 4)], [(4, 0), (4, 5), (4, 0), (0, 0)], [(i % 5, i % 7) for i in range(200)]]]


def build():
    return Problem(slug="job_outcomes", title="Run jobs and report each panic", difficulty="medium",
                   summary="catch_unwind, AssertUnwindSafe, Box<dyn Any>, downcast_ref, FnOnce", params=["jobs"],
                   reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn job(kind: i32, value: i32) -> Box<dyn FnOnce() -> i32 + Send> {
    match kind {
        0 => Box::new(move || value * 2),
        1 => Box::new(|| panic!("boom")),
        2 => Box::new(move || panic!("bad value {}", value)),
        3 => Box::new(move || std::panic::panic_any(value)),
        _ => Box::new(move || 100 / std::hint::black_box(value)),
    }
}

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let jobs: Vec<(i32, i32)> = gym_io::arg(args, 0);
        gym_io::timed(move || {
            let jobs: Vec<_> = jobs.into_iter().map(|(kind, value)| job(kind, value)).collect();
            run_all(jobs).into_iter().map(|result| match result {
                Ok(value) => (true, value.to_string()),
                Err(message) => (false, message),
            }).collect::<Vec<_>>()
        })
    }));
}
```

### Editorial
`catch_unwind` returns `Result<i32, Box<dyn Any + Send>>`, so the only work left is translating the error. `map_err` leaves the `Ok` case alone.

The payload's type depends on how the panic was raised. A literal message is a `&'static str`, and so is the runtime's own "attempt to divide by zero". A message formatted from runtime values is a `String`. Both must be tried, in either order. `panic_any(9)` carries an `i32`, and the fallback text covers it.

`AssertUnwindSafe(job)` is needed because a boxed trait object makes no promise about unwind safety. The wrapper implements `FnOnce` when its content does, so it can be passed directly without another closure. The claim is reasonable here: each job owns its data and is consumed by the call, so nothing half-updated is left for later code to observe.

The default hook still prints each panic to standard error before unwinding. A runner that reports failures itself can install a quieter hook with `panic::set_hook`, at the cost of affecting the whole process.

Running each job on its own thread and calling `join` gives the same `Result` and also isolates the job's stack. A crash that is not a panic, such as a stack overflow or an abort, cannot be caught either way. Isolation against those needs a separate process.

```rust
use std::panic::{catch_unwind, AssertUnwindSafe};

type Job = Box<dyn FnOnce() -> i32 + Send>;

fn run_all(jobs: Vec<Job>) -> Vec<Result<i32, String>> {
    jobs.into_iter()
        .map(|job| {
            catch_unwind(AssertUnwindSafe(job)).map_err(|payload| {
                if let Some(text) = payload.downcast_ref::<&str>() {
                    text.to_string()
                } else if let Some(text) = payload.downcast_ref::<String>() {
                    text.clone()
                } else {
                    "unknown panic".to_string()
                }
            })
        })
        .collect()
}
```

# 31 · Locks, condition variables and compare-and-swap
Decide what may cross a thread boundary, wait for a condition without spinning and build a lock from one atomic flag.

## Send, Sync and lock ordering
id: send_sync
minutes: 11
summary: Read the two marker traits that make data races a compile error, then avoid a deadlock by ordering locks.
concepts: Send, Sync, Arc, Mutex, RwLock, deadlock, lock ordering

Rust has no special rules for threads. Two marker traits carry everything, and the compiler implements them for your types automatically.

```rust
use std::cell::RefCell;
use std::collections::HashMap;
use std::sync::{Arc, Mutex, RwLock};
use std::thread;

fn assert_send<T: Send>() {}
fn assert_sync<T: Sync>() {}

struct Bank {
    accounts: Vec<Mutex<i64>>,
}

impl Bank {
    fn transfer(&self, from: usize, to: usize, amount: i64) {
        if from == to {
            return;
        }
        let (low, high) = (from.min(to), from.max(to));
        let mut first = self.accounts[low].lock().unwrap();
        let mut second = self.accounts[high].lock().unwrap();
        let (source, target) = if from < to {
            (&mut *first, &mut *second)
        } else {
            (&mut *second, &mut *first)
        };
        *source -= amount;
        *target += amount;
    }
}

fn main() {
    assert_send::<Arc<Mutex<Vec<u8>>>>();
    assert_sync::<Arc<Mutex<Vec<u8>>>>();
    assert_send::<RefCell<u8>>();
    assert_sync::<RwLock<HashMap<String, u32>>>();

    let bank = Arc::new(Bank { accounts: (0..4).map(|_| Mutex::new(100)).collect() });
    let workers: Vec<_> = (0..4)
        .map(|id| {
            let bank = Arc::clone(&bank);
            thread::spawn(move || {
                for step in 0..1000 {
                    bank.transfer(id, (id + step) % 4, 1);
                }
            })
        })
        .collect();
    for worker in workers {
        worker.join().unwrap();
    }
    let total: i64 = bank.accounts.iter().map(|account| *account.lock().unwrap()).sum();
    assert_eq!(total, 400);

    let config = RwLock::new(HashMap::from([("retries", 3)]));
    thread::scope(|scope| {
        for _ in 0..3 {
            scope.spawn(|| assert_eq!(config.read().unwrap()["retries"], 3));
        }
    });
    config.write().unwrap().insert("retries", 5);
    assert_eq!(config.read().unwrap()["retries"], 5);
}
```

**`Send`**: a value of this type may be moved to another thread. **`Sync`**: a shared reference to it may be used from several threads at once. Formally, `T` is `Sync` exactly when `&T` is `Send`.

| Type | `Send` | `Sync` | Why |
|---|---|---|---|
| `i32`, `String`, `Vec<T>` | Yes | Yes | No shared mutable state |
| `Rc<T>` | No | No | Its reference count is updated without synchronization |
| `Cell<T>`, `RefCell<T>` | If `T: Send` | No | Mutation through `&self` is unsynchronized |
| `Mutex<T>` | If `T: Send` | If `T: Send` | The lock serializes access |
| `Arc<T>` | If `T: Send + Sync` | If `T: Send + Sync` | It hands out `&T` on many threads |
| `MutexGuard<T>` | No | Yes, if `T: Sync` | Some systems require unlocking on the locking thread |
| `*mut T` | No | No | A raw pointer promises nothing |

A struct is `Send` or `Sync` when all of its fields are. `thread::spawn` requires its closure to be `Send`, and that single bound is why sharing an `Rc` or a `RefCell` between threads fails to compile. Change `assert_send::<RefCell<u8>>()` to `assert_sync` and the compiler reports E0277: `RefCell<u8>` cannot be shared between threads safely.

**Deadlock is not a data race, and the compiler does not prevent it.** A transfer needs two locks. If one thread locked account 0 then 1 while another locked 1 then 0, each could hold one lock and wait forever for the other. `transfer` always locks the lower index first. With one global order, a cycle of waiting threads cannot form. The four workers make four thousand transfers in all directions, and the total is unchanged.

**`RwLock`** allows many readers or one writer. It pays off when reads are frequent, long and rarely interrupted by writes. For short critical sections a `Mutex` is usually as fast and simpler to reason about.

Hold a guard for as little code as possible, never across a blocking call such as I/O or `recv`, and never while calling code you did not write.

## Wait for a condition with Condvar
id: condvar_wait
minutes: 10
summary: Block a thread until shared state changes, recheck the condition in a loop and signal shutdown.
concepts: Condvar, Mutex, wait, notify_one, notify_all, spurious wakeups

A thread that needs something another thread will produce must wait. Checking in a loop wastes a core. A condition variable lets the thread sleep and be woken when the state it cares about may have changed.

```rust
use std::collections::VecDeque;
use std::sync::{Arc, Condvar, Mutex};
use std::thread;

#[derive(Default)]
struct State {
    items: VecDeque<u32>,
    closed: bool,
}

#[derive(Default)]
struct Mailbox {
    state: Mutex<State>,
    ready: Condvar,
}

fn main() {
    let mailbox = Arc::new(Mailbox::default());

    let consumer = {
        let mailbox = Arc::clone(&mailbox);
        thread::spawn(move || {
            let mut total = 0;
            loop {
                let mut state = mailbox.state.lock().unwrap();
                while state.items.is_empty() && !state.closed {
                    state = mailbox.ready.wait(state).unwrap();
                }
                match state.items.pop_front() {
                    Some(value) => total += value,
                    None => return total,
                }
            }
        })
    };

    for n in 1..=100 {
        mailbox.state.lock().unwrap().items.push_back(n);
        mailbox.ready.notify_one();
    }
    mailbox.state.lock().unwrap().closed = true;
    mailbox.ready.notify_all();

    assert_eq!(consumer.join().unwrap(), 5050);
}
```

**A condition variable always works with a mutex.** The mutex protects the state. The `Condvar` holds no data: it is a place for threads to sleep.

**`wait` does three things.** It releases the mutex, puts the thread to sleep and, once woken, locks the mutex again before returning the guard. The release and the sleep happen as one atomic step. If they were separate, a producer could push and notify in the gap, and the consumer would sleep through the only signal.

**Always wait in a loop.** `wait` may return although nobody called notify, which is called a spurious wakeup. Another consumer may also have taken the item first. So the condition is checked again after every wakeup: `while state.items.is_empty() && !state.closed`. The method `wait_while(guard, |state| ...)` packages the same loop.

**Shutdown is part of the condition.** The consumer sleeps while there is nothing to do and no reason to stop. When the producer sets `closed` it calls `notify_all`, because every waiting thread must learn about it. The consumer drains what is left and returns only when `pop_front` finds the queue empty.

**Change the state under the lock, then notify.** The producer's lock guard is a temporary that dies at the end of the statement, so `notify_one` runs after the unlock and the woken consumer can take the mutex at once. Notifying while still holding the lock is also correct, only slightly slower.

`notify_one` wakes one waiter and suits the case where one item can satisfy one thread. Use `notify_all` when the change may matter to several waiters or to waiters with different conditions.

## Build a bounded blocking queue
id: bounded_queue
summary: Implement a fixed-capacity queue where producers wait for space, consumers wait for items and close releases everyone.
difficulty: hard
minutes: 30
concepts: Mutex, Condvar, backpressure, shutdown, wait loop

A bounded queue slows fast producers down to the pace of the consumers. That is called backpressure, and it keeps memory use flat under load. Implement `BoundedQueue<T>` for use through a shared reference from many threads:

- `new(capacity)`, with a capacity of at least 1.
- `push(&self, value) -> Result<(), T>` waits while the queue is full. It returns `Err(value)` if the queue is closed, including when it is closed during the wait.
- `pop(&self) -> Option<T>` waits while the queue is empty and open. After `close`, it keeps returning the remaining items and then `None`.
- `close(&self)` marks the queue closed and wakes every waiting thread.
- `len(&self)`.

The grader starts several producers and consumers on a queue of small capacity. Every pushed value must be popped exactly once, the length must never exceed the capacity, and after `close` a push must fail and a pop on the drained queue must return `None`.

### Hints
- Keep a VecDeque and a closed flag in one Mutex. Use two Condvars: one that producers wait on for space and one that consumers wait on for items.
- After a successful push, notify one consumer. After a successful pop, notify one producer. close notifies all waiters on both.
- Recheck the full condition and the closed flag every time wait returns.

### Starter
```rust
use std::collections::VecDeque;
use std::sync::{Condvar, Mutex};

struct State<T> {
    items: VecDeque<T>,
    closed: bool,
}

struct BoundedQueue<T> {
    capacity: usize,
    state: Mutex<State<T>>,
    not_full: Condvar,
    not_empty: Condvar,
}

impl<T> BoundedQueue<T> {
    fn new(capacity: usize) -> Self {
        todo!()
    }

    fn push(&self, value: T) -> Result<(), T> {
        todo!()
    }

    fn pop(&self) -> Option<T> {
        todo!()
    }

    fn close(&self) {
        todo!()
    }

    fn len(&self) -> usize {
        todo!()
    }
}
```

### Solution
```rust
use std::collections::VecDeque;
use std::sync::{Condvar, Mutex};

struct State<T> {
    items: VecDeque<T>,
    closed: bool,
}

struct BoundedQueue<T> {
    capacity: usize,
    state: Mutex<State<T>>,
    not_full: Condvar,
    not_empty: Condvar,
}

impl<T> BoundedQueue<T> {
    fn new(capacity: usize) -> Self {
        BoundedQueue {
            capacity,
            state: Mutex::new(State { items: VecDeque::with_capacity(capacity), closed: false }),
            not_full: Condvar::new(),
            not_empty: Condvar::new(),
        }
    }

    fn push(&self, value: T) -> Result<(), T> {
        let mut state = self.state.lock().unwrap();
        while state.items.len() == self.capacity && !state.closed {
            state = self.not_full.wait(state).unwrap();
        }
        if state.closed {
            return Err(value);
        }
        state.items.push_back(value);
        drop(state);
        self.not_empty.notify_one();
        Ok(())
    }

    fn pop(&self) -> Option<T> {
        let mut state = self.state.lock().unwrap();
        while state.items.is_empty() && !state.closed {
            state = self.not_empty.wait(state).unwrap();
        }
        let value = state.items.pop_front();
        drop(state);
        if value.is_some() {
            self.not_full.notify_one();
        }
        value
    }

    fn close(&self) {
        self.state.lock().unwrap().closed = true;
        self.not_full.notify_all();
        self.not_empty.notify_all();
    }

    fn len(&self) -> usize {
        self.state.lock().unwrap().items.len()
    }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(capacity, producers, per_producer, consumers):
    return [list(range(producers * per_producer)), True, [True, True, min(capacity, 3)]]


def cases():
    return [{"capacity": c, "producers": p, "per_producer": n, "consumers": k} for c, p, n, k in [
        (2, 2, 50, 2), (1, 1, 1, 1), (1, 4, 200, 1), (3, 1, 500, 4), (8, 4, 500, 4), (1, 3, 0, 2), (64, 8, 250, 8),
        (2, 6, 300, 3)]]


def build():
    return Problem(slug="bounded_queue", title="Build a bounded blocking queue", difficulty="hard",
                   summary="Mutex, Condvar, backpressure, shutdown, wait loop",
                   params=["capacity", "producers", "per_producer", "consumers"], reference=reference,
                   functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        use std::sync::atomic::{AtomicBool, Ordering};
        use std::sync::Arc;
        use std::thread;
        let capacity: usize = gym_io::arg(args, 0);
        let producers: u64 = gym_io::arg(args, 1);
        let per_producer: u64 = gym_io::arg(args, 2);
        let consumers: usize = gym_io::arg(args, 3);
        gym_io::timed(move || {
            let queue = Arc::new(BoundedQueue::<u64>::new(capacity));
            let within = Arc::new(AtomicBool::new(true));
            let makers: Vec<_> = (0..producers).map(|id| {
                let (queue, within) = (Arc::clone(&queue), Arc::clone(&within));
                thread::spawn(move || {
                    for k in 0..per_producer {
                        queue.push(id * per_producer + k).expect("push failed on an open queue");
                        if queue.len() > capacity {
                            within.store(false, Ordering::Relaxed);
                        }
                    }
                })
            }).collect();
            let takers: Vec<_> = (0..consumers).map(|_| {
                let queue = Arc::clone(&queue);
                thread::spawn(move || {
                    let mut seen = Vec::new();
                    while let Some(value) = queue.pop() {
                        seen.push(value);
                    }
                    seen
                })
            }).collect();
            for maker in makers {
                maker.join().expect("a producer panicked");
            }
            queue.close();
            let mut all: Vec<u64> = takers.into_iter().flat_map(|t| t.join().expect("a consumer panicked")).collect();
            all.sort_unstable();
            let closed_push = queue.push(7) == Err(7);
            let closed_pop = queue.pop().is_none();

            // Items that are still queued when the queue closes must remain available.
            let late = BoundedQueue::<u64>::new(capacity);
            let kept = capacity.min(3);
            for k in 0..kept as u64 {
                late.push(k).expect("push failed on an open queue");
            }
            late.close();
            let mut drained = 0;
            while late.pop().is_some() {
                drained += 1;
            }
            (all, within.load(Ordering::Relaxed), (closed_push, closed_pop, drained))
        })
    }));
}
```

### Editorial
All state lives in one mutex, and each kind of waiter has its own condition variable. A producer waits on `not_full` while the queue is full and open. A consumer waits on `not_empty` while it is empty and open. Both loops include the closed flag, so `close` can end a wait, and both recheck after every wakeup.

After the loop in `push`, either there is room or the queue is closed. The closed case returns the value to the caller, who still owns it and can decide what to do. Returning `Result<(), T>` and not `bool` is what makes that possible. `pop` needs no such branch: `pop_front` on an empty closed queue already produces the `None` the method should return, and items that remain after `close` are still delivered.

Each successful operation wakes one thread of the opposite kind, since one freed slot serves one producer and one new item serves one consumer. With a single shared `Condvar` a `notify_one` could wake a thread of the wrong kind, which would go back to sleep while the right one never hears of the change. Two variables avoid that. `close` uses `notify_all` on both, because every sleeper must re-evaluate.

The guard is dropped before the notification so the woken thread does not immediately block on the mutex. That is an optimization and not required for correctness.

`std::sync::mpsc::sync_channel` provides this behavior with separate sender and receiver handles. The handwritten queue shows what such a channel does inside, and the same structure builds semaphores, latches and thread pools.

```rust
use std::collections::VecDeque;
use std::sync::{Condvar, Mutex};

struct State<T> {
    items: VecDeque<T>,
    closed: bool,
}

struct BoundedQueue<T> {
    capacity: usize,
    state: Mutex<State<T>>,
    not_full: Condvar,
    not_empty: Condvar,
}

impl<T> BoundedQueue<T> {
    fn new(capacity: usize) -> Self {
        BoundedQueue {
            capacity,
            state: Mutex::new(State { items: VecDeque::with_capacity(capacity), closed: false }),
            not_full: Condvar::new(),
            not_empty: Condvar::new(),
        }
    }

    fn push(&self, value: T) -> Result<(), T> {
        let mut state = self.state.lock().unwrap();
        while state.items.len() == self.capacity && !state.closed {
            state = self.not_full.wait(state).unwrap();
        }
        if state.closed {
            return Err(value);
        }
        state.items.push_back(value);
        drop(state);
        self.not_empty.notify_one();
        Ok(())
    }

    fn pop(&self) -> Option<T> {
        let mut state = self.state.lock().unwrap();
        while state.items.is_empty() && !state.closed {
            state = self.not_empty.wait(state).unwrap();
        }
        let value = state.items.pop_front();
        drop(state);
        if value.is_some() {
            self.not_full.notify_one();
        }
        value
    }

    fn close(&self) {
        self.state.lock().unwrap().closed = true;
        self.not_full.notify_all();
        self.not_empty.notify_all();
    }

    fn len(&self) -> usize {
        self.state.lock().unwrap().items.len()
    }
}
```

## Compare-and-swap loops and a spin flag
id: atomic_cas
minutes: 12
summary: Update an atomic with a retry loop, choose a memory ordering and guard data with a flag and UnsafeCell.
concepts: compare_exchange, fetch_update, Ordering, UnsafeCell, unsafe impl Sync, spin_loop

Chapter 20 used `fetch_add`, one indivisible read-modify-write. For an update the processor has no single instruction for, you read, compute and then write only if nobody changed the value in between. That write is compare-and-swap.

```rust
use std::cell::UnsafeCell;
use std::sync::atomic::{AtomicBool, AtomicU64, AtomicUsize, Ordering};
use std::thread;

fn fetch_max(cell: &AtomicU64, value: u64) -> u64 {
    let mut seen = cell.load(Ordering::Relaxed);
    while value > seen {
        match cell.compare_exchange_weak(seen, value, Ordering::Relaxed, Ordering::Relaxed) {
            Ok(previous) => return previous,
            Err(actual) => seen = actual,
        }
    }
    seen
}

fn next_id(counter: &AtomicUsize, limit: usize) -> Option<usize> {
    counter
        .fetch_update(Ordering::Relaxed, Ordering::Relaxed, |n| (n < limit).then_some(n + 1))
        .ok()
}

struct Spin {
    locked: AtomicBool,
    value: UnsafeCell<u64>,
}

// SAFETY: with() lets one thread at a time touch value.
unsafe impl Sync for Spin {}

impl Spin {
    fn with<R>(&self, work: impl FnOnce(&mut u64) -> R) -> R {
        while self
            .locked
            .compare_exchange_weak(false, true, Ordering::Acquire, Ordering::Relaxed)
            .is_err()
        {
            std::hint::spin_loop();
        }
        // SAFETY: the flag is set, so no other thread is between these two lines.
        let result = work(unsafe { &mut *self.value.get() });
        self.locked.store(false, Ordering::Release);
        result
    }
}

fn main() {
    let peak = AtomicU64::new(0);
    let ids = AtomicUsize::new(0);
    let spin = Spin { locked: AtomicBool::new(false), value: UnsafeCell::new(0) };

    thread::scope(|scope| {
        for worker in 0..4u64 {
            let (peak, ids, spin) = (&peak, &ids, &spin);
            scope.spawn(move || {
                for step in 0..1000 {
                    fetch_max(peak, worker * 1000 + step);
                    spin.with(|total| *total += 1);
                }
                while next_id(ids, 10).is_some() {}
            });
        }
    });

    assert_eq!(peak.load(Ordering::Relaxed), 3999);
    assert_eq!(ids.load(Ordering::Relaxed), 10);
    assert_eq!(spin.with(|total| *total), 4000);
}
```

**The loop.** `compare_exchange(expected, new, ...)` stores `new` only if the atomic still holds `expected`. On failure it returns the value it found, and the loop decides again with that value. `fetch_max` stops as soon as the stored value is at least as large, so it may finish without writing. The `_weak` variant may fail even when the value matches, which is cheaper on some processors and harmless inside a loop. `fetch_update` wraps the same loop around a closure that returns `None` to give up.

**Memory ordering.** Every atomic operation on one variable is indivisible whatever ordering you pass. The ordering says what the operation promises about *other* memory.

| Ordering | Promise | Typical use |
|---|---|---|
| `Relaxed` | None beyond the operation itself | Counters and statistics that stand alone |
| `Release` on a store | Everything this thread wrote before is visible to a thread that later acquires | Unlocking, publishing data |
| `Acquire` on a load | See everything written before the matching release | Locking, reading published data |
| `AcqRel` | Both, for a read-modify-write | A swap that both takes and hands over |
| `SeqCst` | Also one global order of all such operations | When you cannot yet prove a weaker one correct |

`peak` and `ids` are independent numbers, so `Relaxed` is enough. The spin flag protects *another* piece of memory, the counter. Taking the flag uses `Acquire` and clearing it uses `Release`. That pair guarantees the next thread to enter sees the previous thread's addition.

**`UnsafeCell`.** Mutating through a shared reference is undefined behavior for every type except this one. `UnsafeCell<T>` is the primitive under `Cell`, `RefCell`, `Mutex` and the atomics. `get()` returns a `*mut T`, and you take responsibility for exclusive access. A type that contains an `UnsafeCell` is not `Sync`, so sharing `Spin` across threads requires the `unsafe impl` and the reasoning in its comment.

**Two weaknesses of `with`.** If `work` panics, the flag stays set and every later call spins forever. And a spinning thread burns a core while the holder may be descheduled. The first is fixed by releasing the flag in a guard's destructor, which the next lab builds. The second is why general-purpose locks ask the operating system to put waiters to sleep. Spin only around a few instructions.

## Build a spin lock with a guard
id: spin_lock
summary: Implement a lock from an AtomicBool and an UnsafeCell with a guard that derefs to the data and unlocks on drop.
difficulty: hard
minutes: 30
concepts: AtomicBool, UnsafeCell, Deref, DerefMut, Drop, unsafe impl Sync

Implement `SpinLock<T>` with the same interface style as `std::sync::Mutex`:

- `new(value)`.
- `lock(&self) -> Guard<'_, T>`, which spins until the lock is free.
- `try_lock(&self) -> Option<Guard<'_, T>>`, which returns `None` at once if the lock is held.
- `into_inner(self) -> T`.
- `Guard` implements `Deref` and `DerefMut` to `T` and releases the lock when dropped.
- `SpinLock<T>` is `Sync` when `T` is `Send`.

The grader has several threads add to a shared `u64` through the lock and expects the exact total. It also checks that `try_lock` fails while a guard is alive and succeeds after the guard is dropped, including a guard dropped by a panic.

### Hints
- lock and try_lock differ only in what they do when compare_exchange fails.
- The guard holds a reference to the lock. Its Deref and DerefMut turn lock.value.get() into a reference, and its Drop stores false with Ordering::Release.
- The bound on the Sync impl is T: Send, because the lock moves access to the value from thread to thread.

### Starter
```rust
use std::cell::UnsafeCell;
use std::ops::{Deref, DerefMut};
use std::sync::atomic::{AtomicBool, Ordering};

struct SpinLock<T> {
    locked: AtomicBool,
    value: UnsafeCell<T>,
}

struct Guard<'a, T> {
    lock: &'a SpinLock<T>,
}

unsafe impl<T: Send> Sync for SpinLock<T> {}

impl<T> SpinLock<T> {
    fn new(value: T) -> Self {
        SpinLock { locked: AtomicBool::new(false), value: UnsafeCell::new(value) }
    }

    fn lock(&self) -> Guard<'_, T> {
        todo!()
    }

    fn try_lock(&self) -> Option<Guard<'_, T>> {
        todo!()
    }

    fn into_inner(self) -> T {
        self.value.into_inner()
    }
}

impl<T> Deref for Guard<'_, T> {
    type Target = T;
    fn deref(&self) -> &T {
        todo!()
    }
}

impl<T> DerefMut for Guard<'_, T> {
    fn deref_mut(&mut self) -> &mut T {
        todo!()
    }
}
```

### Solution
```rust
use std::cell::UnsafeCell;
use std::ops::{Deref, DerefMut};
use std::sync::atomic::{AtomicBool, Ordering};

struct SpinLock<T> {
    locked: AtomicBool,
    value: UnsafeCell<T>,
}

struct Guard<'a, T> {
    lock: &'a SpinLock<T>,
}

// SAFETY: a guard gives one thread at a time access to the value, so sharing the lock
// only ever moves that access between threads. That requires T: Send.
unsafe impl<T: Send> Sync for SpinLock<T> {}

impl<T> SpinLock<T> {
    fn new(value: T) -> Self {
        SpinLock { locked: AtomicBool::new(false), value: UnsafeCell::new(value) }
    }

    fn lock(&self) -> Guard<'_, T> {
        while self
            .locked
            .compare_exchange_weak(false, true, Ordering::Acquire, Ordering::Relaxed)
            .is_err()
        {
            std::hint::spin_loop();
        }
        Guard { lock: self }
    }

    fn try_lock(&self) -> Option<Guard<'_, T>> {
        self.locked
            .compare_exchange(false, true, Ordering::Acquire, Ordering::Relaxed)
            .ok()
            .map(|_| Guard { lock: self })
    }

    fn into_inner(self) -> T {
        self.value.into_inner()
    }
}

impl<T> Deref for Guard<'_, T> {
    type Target = T;
    fn deref(&self) -> &T {
        // SAFETY: a guard exists only while the flag is set, and only one guard exists at a time.
        unsafe { &*self.lock.value.get() }
    }
}

impl<T> DerefMut for Guard<'_, T> {
    fn deref_mut(&mut self) -> &mut T {
        // SAFETY: as above, and &mut self makes this the only reference derived from the guard.
        unsafe { &mut *self.lock.value.get() }
    }
}

impl<T> Drop for Guard<'_, T> {
    fn drop(&mut self) {
        self.lock.locked.store(false, Ordering::Release);
    }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(threads, rounds):
    return [threads * rounds * (rounds - 1) // 2 + threads * rounds, [True, True, True], 5 + threads * rounds]


def cases():
    return [{"threads": t, "rounds": r} for t, r in [(4, 1000), (1, 1), (1, 0), (2, 5000), (8, 2000), (3, 333), (16, 500)]]


def build():
    return Problem(slug="spin_lock", title="Build a spin lock with a guard", difficulty="hard",
                   summary="AtomicBool, UnsafeCell, Deref, DerefMut, Drop, unsafe impl Sync", params=["threads", "rounds"],
                   reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let threads: u64 = gym_io::arg(args, 0);
        let rounds: u64 = gym_io::arg(args, 1);
        gym_io::timed(move || {
            let total = SpinLock::new(0u64);
            let log = SpinLock::new(vec![1u8, 2, 3, 4, 5]);
            std::thread::scope(|scope| {
                for _ in 0..threads {
                    scope.spawn(|| {
                        for k in 0..rounds {
                            // A read and a separate write: lost updates show up in the total.
                            let mut guard = total.lock();
                            let before = *guard;
                            *guard = before + k + 1;
                            drop(guard);
                            log.lock().push(k as u8);
                        }
                    });
                }
            });

            let held = total.lock();
            let blocked = total.try_lock().is_none();
            drop(held);
            let free = total.try_lock().is_some();
            let unwound = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| {
                let _guard = total.lock();
                panic!("a panic while the lock is held");
            }));
            let released = unwound.is_err() && total.try_lock().is_some();
            (total.into_inner(), (blocked, free, released), log.into_inner().len())
        })
    }));
}
```

### Editorial
The lock has two fields, and each has one job. The flag says whether a guard exists. The cell holds the data and allows it to be reached through `&self`.

`lock` loops on `compare_exchange_weak(false, true)`. Success means this thread changed the flag from free to held, and it alone gets a guard. `try_lock` makes one attempt with the strong variant, since a spurious failure would wrongly report a free lock as busy.

The guard is where safety is restored. Its existence proves the flag is set, and at most one exists, so `Deref` and `DerefMut` may turn the cell's raw pointer into references. Their lifetimes are tied to the borrow of the guard, which is tied to the lock. A reference to the data cannot outlive the guard, and the guard cannot outlive the lock. All of that is checked by the compiler. Only the three small `unsafe` items carry a proof you write yourself.

Unlocking in `Drop` fixes the panic problem from the lesson. If a thread unwinds while holding the guard, the destructor still clears the flag, and the harness verifies it. `std::sync::Mutex` additionally poisons itself in that situation. This lock does not, so the data must stay valid across a panic in the critical section.

The orderings pair up: `Acquire` when the flag is taken, `Release` when it is cleared. Everything the previous holder wrote to the data is then visible to the next one. `Relaxed` on the failure path is enough because a failed attempt learns nothing it will use.

`unsafe impl<T: Send> Sync` matches the standard mutex. `T: Sync` is not required, since the lock never lets two threads hold `&T` at the same time. `SpinLock<T>` is `Send` automatically when `T` is.

```rust
use std::cell::UnsafeCell;
use std::ops::{Deref, DerefMut};
use std::sync::atomic::{AtomicBool, Ordering};

struct SpinLock<T> {
    locked: AtomicBool,
    value: UnsafeCell<T>,
}

struct Guard<'a, T> {
    lock: &'a SpinLock<T>,
}

// SAFETY: a guard gives one thread at a time access to the value, so sharing the lock
// only ever moves that access between threads. That requires T: Send.
unsafe impl<T: Send> Sync for SpinLock<T> {}

impl<T> SpinLock<T> {
    fn new(value: T) -> Self {
        SpinLock { locked: AtomicBool::new(false), value: UnsafeCell::new(value) }
    }

    fn lock(&self) -> Guard<'_, T> {
        while self
            .locked
            .compare_exchange_weak(false, true, Ordering::Acquire, Ordering::Relaxed)
            .is_err()
        {
            std::hint::spin_loop();
        }
        Guard { lock: self }
    }

    fn try_lock(&self) -> Option<Guard<'_, T>> {
        self.locked
            .compare_exchange(false, true, Ordering::Acquire, Ordering::Relaxed)
            .ok()
            .map(|_| Guard { lock: self })
    }

    fn into_inner(self) -> T {
        self.value.into_inner()
    }
}

impl<T> Deref for Guard<'_, T> {
    type Target = T;
    fn deref(&self) -> &T {
        // SAFETY: a guard exists only while the flag is set, and only one guard exists at a time.
        unsafe { &*self.lock.value.get() }
    }
}

impl<T> DerefMut for Guard<'_, T> {
    fn deref_mut(&mut self) -> &mut T {
        // SAFETY: as above, and &mut self makes this the only reference derived from the guard.
        unsafe { &mut *self.lock.value.get() }
    }
}

impl<T> Drop for Guard<'_, T> {
    fn drop(&mut self) {
        self.lock.locked.store(false, Ordering::Release);
    }
}
```

# 32 · Executors, Pin and future combinators
Drive futures to completion with your own executor, learn what Pin guarantees and combine two futures by hand.

## Write block_on with a thread-parking waker
id: block_on_executor
minutes: 12
summary: Poll a future in a loop, sleep while it is pending and wake the thread through the Wake trait.
concepts: executor, Wake, Waker, Context, thread::park, pin!

Chapter 21 polled futures by hand. An executor automates that: poll, and if the future is pending, sleep until its waker fires. The smallest useful executor runs one future on the current thread.

```rust
use std::future::Future;
use std::pin::{pin, Pin};
use std::sync::atomic::{AtomicBool, AtomicUsize, Ordering};
use std::sync::Arc;
use std::task::{Context, Poll, Wake, Waker};
use std::thread::{self, Thread};
use std::time::Duration;

struct Unpark(Thread);

impl Wake for Unpark {
    fn wake(self: Arc<Self>) {
        self.0.unpark();
    }
}

static POLLS: AtomicUsize = AtomicUsize::new(0);

fn block_on<F: Future>(future: F) -> F::Output {
    let mut future = pin!(future);
    let waker = Waker::from(Arc::new(Unpark(thread::current())));
    let mut cx = Context::from_waker(&waker);
    loop {
        POLLS.fetch_add(1, Ordering::Relaxed);
        match future.as_mut().poll(&mut cx) {
            Poll::Ready(value) => return value,
            Poll::Pending => thread::park(),
        }
    }
}

struct Sleep {
    millis: u64,
    started: bool,
    done: Arc<AtomicBool>,
}

fn sleep(millis: u64) -> Sleep {
    Sleep { millis, started: false, done: Arc::new(AtomicBool::new(false)) }
}

impl Future for Sleep {
    type Output = ();

    fn poll(mut self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<()> {
        if self.done.load(Ordering::Acquire) {
            return Poll::Ready(());
        }
        if !self.started {
            self.started = true;
            let (done, waker, millis) = (Arc::clone(&self.done), cx.waker().clone(), self.millis);
            thread::spawn(move || {
                thread::sleep(Duration::from_millis(millis));
                done.store(true, Ordering::Release);
                waker.wake();
            });
        }
        Poll::Pending
    }
}

async fn add_slowly(a: u32, b: u32) -> u32 {
    sleep(20).await;
    let partial = a + b;
    sleep(10).await;
    partial * 2
}

fn main() {
    assert_eq!(block_on(async { 7 }), 7);
    assert_eq!(POLLS.swap(0, Ordering::Relaxed), 1);

    assert_eq!(block_on(add_slowly(1, 2)), 6);
    let polls = POLLS.load(Ordering::Relaxed);
    assert!((3..=5).contains(&polls), "polled {polls} times");
}
```

**The loop.** `block_on` polls. `Ready` returns the value. `Pending` means the future has stored the waker somewhere and will call it when progress is possible, so the thread can sleep. `thread::park` blocks until another thread calls `unpark` on this thread's handle.

**The waker.** `std::task::Wake` is the safe way to build a `Waker`: implement `wake` for a type and wrap it in an `Arc`. `Unpark` holds the handle of the thread that runs `block_on`. Waking it unparks that thread, the loop continues and polls again.

**No lost wakeups.** What if the timer thread calls `wake` between the poll and the call to `park`? `unpark` sets a token on the thread, and `park` returns at once if the token is set. The wakeup is not lost. `park` may also return for no reason, which costs one extra poll, and a correct future tolerates being polled before it is ready: `Sleep` just returns `Pending` again. That is why the final assertion accepts a small range.

**A leaf future.** `Sleep` is where waiting actually happens. On its first poll it starts a timer thread and gives it a clone of the waker. The thread sets a flag and wakes the task. The next poll sees the flag. A production runtime replaces the thread per timer with one timer wheel and one I/O reactor that hold the wakers of thousands of tasks.

**An `async fn` is a state machine.** `add_slowly` has two await points. Its future is first parked on the 20 ms sleep, then on the 10 ms sleep, and `partial` is stored inside the future between polls. Three polls complete it: one that starts the first sleep, one after the first wake that starts the second, and one after the second wake.

**`pin!`.** The macro moves the future into a local slot and gives back a `Pin<&mut F>`, which is what `poll` requires. The next lesson explains why.

## Run many tasks on one thread
id: task_queue
summary: Write a single-threaded executor that polls each task only when its own waker has fired.
difficulty: hard
minutes: 30
concepts: executor, Wake, ready queue, mpsc, Pin<Box<dyn Future>>

Implement `run_all`, which drives a list of futures to completion on the calling thread and returns their outputs in the order of the list.

- Poll every task once at the start, in order.
- After that, poll a task only in response to a wake of that task's own waker, in the order the wakes arrive.
- Never poll a task again after it returned `Ready`.
- When no task has been woken, block. Do not spin.

The grader's tasks count their polls and panic when polled without a preceding wake. Some wake themselves during `poll`. Others are woken a few milliseconds later from another thread. For tasks that need 0, 2 and 1 wakes it expects the poll counts 1, 3 and 2.

### Hints
- Give each task a waker that knows the task's index and sends it into an mpsc channel. The receiver is the ready queue, and recv blocks when it is empty.
- Seed the queue with every index so the first round of polls needs no special case.
- A Sender is Send but, before Rust 1.72, not Sync. Wrapping it in a Mutex inside the waker works on every version.

### Starter
```rust
use std::future::Future;
use std::pin::Pin;
use std::sync::mpsc;
use std::sync::{Arc, Mutex};
use std::task::{Context, Poll, Wake, Waker};

type Task = Pin<Box<dyn Future<Output = i32>>>;

fn run_all(tasks: Vec<Task>) -> Vec<i32> {
    Vec::new()
}
```

### Solution
```rust
use std::future::Future;
use std::pin::Pin;
use std::sync::mpsc;
use std::sync::{Arc, Mutex};
use std::task::{Context, Poll, Wake, Waker};

type Task = Pin<Box<dyn Future<Output = i32>>>;

struct Ready {
    index: usize,
    queue: Mutex<mpsc::Sender<usize>>,
}

impl Wake for Ready {
    fn wake(self: Arc<Self>) {
        let _ = self.queue.lock().unwrap().send(self.index);
    }
}

fn run_all(mut tasks: Vec<Task>) -> Vec<i32> {
    let (sender, ready) = mpsc::channel();
    let wakers: Vec<Waker> = (0..tasks.len())
        .map(|index| Waker::from(Arc::new(Ready { index, queue: Mutex::new(sender.clone()) })))
        .collect();
    for index in 0..tasks.len() {
        sender.send(index).unwrap();
    }

    let mut results: Vec<Option<i32>> = vec![None; tasks.len()];
    let mut remaining = tasks.len();
    while remaining > 0 {
        let index = ready.recv().unwrap();
        if results[index].is_some() {
            continue;
        }
        let mut cx = Context::from_waker(&wakers[index]);
        if let Poll::Ready(value) = tasks[index].as_mut().poll(&mut cx) {
            results[index] = Some(value);
            remaining -= 1;
        }
    }
    results.into_iter().map(Option::unwrap).collect()
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(tasks):
    return [[value * 10 + index for index, (_, _, value) in enumerate(tasks)],
            [wakes + 1 for _, wakes, _ in tasks]]


def cases():
    return [{"tasks": t} for t in [
        [(0, 0, 1), (0, 2, 2), (0, 1, 3)], [], [(0, 0, 5)], [(1, 1, 4)], [(1, 3, 1), (0, 3, 2)],
        [(0, 5, 1), (1, 2, 2), (0, 0, 3), (1, 1, 4), (0, 1, 5)],
        [(i % 2, (i * 7) % 4, i) for i in range(40)], [(0, 200, 9)] * 3]]


def build():
    return Problem(slug="task_queue", title="Run many tasks on one thread", difficulty="hard",
                   summary="executor, Wake, ready queue, mpsc, Pin<Box<dyn Future>>", params=["tasks"],
                   reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

mod support {
    use std::future::Future;
    use std::pin::Pin;
    use std::sync::atomic::{AtomicBool, AtomicUsize, Ordering};
    use std::sync::Arc;
    use std::task::{Context, Poll};

    pub struct Shared {
        pub polls: AtomicUsize,
        woken: AtomicBool,
    }

    pub fn shared() -> Arc<Shared> {
        Arc::new(Shared { polls: AtomicUsize::new(0), woken: AtomicBool::new(false) })
    }

    // Needs `wakes` wakes before it is ready. remote = wake from another thread after 2 ms.
    pub struct Step {
        pub remote: bool,
        pub wakes: usize,
        pub value: i32,
        pub done: bool,
        pub shared: Arc<Shared>,
    }

    impl Future for Step {
        type Output = i32;

        fn poll(mut self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<i32> {
            assert!(!self.done, "a task was polled after it finished");
            let polls = self.shared.polls.fetch_add(1, Ordering::SeqCst);
            if polls > 0 {
                assert!(self.shared.woken.swap(false, Ordering::SeqCst), "a task was polled without being woken");
            }
            if self.wakes == 0 {
                self.done = true;
                return Poll::Ready(self.value);
            }
            self.wakes -= 1;
            let (shared, waker) = (Arc::clone(&self.shared), cx.waker().clone());
            if self.remote {
                std::thread::spawn(move || {
                    std::thread::sleep(std::time::Duration::from_millis(2));
                    shared.woken.store(true, Ordering::SeqCst);
                    waker.wake();
                });
            } else {
                shared.woken.store(true, Ordering::SeqCst);
                waker.wake();
            }
            Poll::Pending
        }
    }
}

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let specs: Vec<(i32, usize, i32)> = gym_io::arg(args, 0);
        gym_io::timed(move || {
            type Boxed = std::pin::Pin<Box<dyn std::future::Future<Output = i32>>>;
            let shared: Vec<_> = specs.iter().map(|_| support::shared()).collect();
            let tasks: Vec<Boxed> = specs.iter().zip(&shared).enumerate().map(|(index, (&(remote, wakes, value), shared))| {
                let step = support::Step { remote: remote == 1, wakes, value, done: false, shared: shared.clone() };
                let task: Boxed = Box::pin(async move { step.await * 10 + index as i32 });
                task
            }).collect();
            let results = run_all(tasks);
            let polls: Vec<usize> = shared.iter().map(|s| s.polls.load(std::sync::atomic::Ordering::SeqCst)).collect();
            (results, polls)
        })
    }));
}
```

### Editorial
The executor is a queue of task indices and a loop. A task's waker pushes that task's index. The loop pops an index, polls the task and stores the output if it is ready. The executor never decides which task should run. Wakers do.

Using a channel as the ready queue solves three problems at once. A waker can be called from any thread, and a `Sender` can be used from any thread. `recv` blocks when nothing is ready, so an idle executor uses no CPU. And arrival order is preserved, which makes scheduling fair.

Seeding the queue with every index makes the initial poll look like any other wake. The check `results[index].is_some()` drops a wake that arrives for a task that already finished, which upholds the rule against polling after `Ready`.

Each waker is created once and reused for every poll of its task. A future may clone it and keep the clone for as long as it likes, even after the poll returns, which is what the remote tasks do. The `Arc` inside the `Waker` keeps the `Ready` value alive for them.

The loop ends by counting completions. It cannot wait for the channel to close, because `run_all` itself holds a sender inside every waker.

Real executors add what this one leaves out: tasks spawned while running, a flag per task so that several wakes before one poll cause a single poll, and several worker threads that steal from each other's queues. The core is still this loop.

```rust
use std::future::Future;
use std::pin::Pin;
use std::sync::mpsc;
use std::sync::{Arc, Mutex};
use std::task::{Context, Poll, Wake, Waker};

type Task = Pin<Box<dyn Future<Output = i32>>>;

struct Ready {
    index: usize,
    queue: Mutex<mpsc::Sender<usize>>,
}

impl Wake for Ready {
    fn wake(self: Arc<Self>) {
        let _ = self.queue.lock().unwrap().send(self.index);
    }
}

fn run_all(mut tasks: Vec<Task>) -> Vec<i32> {
    let (sender, ready) = mpsc::channel();
    let wakers: Vec<Waker> = (0..tasks.len())
        .map(|index| Waker::from(Arc::new(Ready { index, queue: Mutex::new(sender.clone()) })))
        .collect();
    for index in 0..tasks.len() {
        sender.send(index).unwrap();
    }

    let mut results: Vec<Option<i32>> = vec![None; tasks.len()];
    let mut remaining = tasks.len();
    while remaining > 0 {
        let index = ready.recv().unwrap();
        if results[index].is_some() {
            continue;
        }
        let mut cx = Context::from_waker(&wakers[index]);
        if let Poll::Ready(value) = tasks[index].as_mut().poll(&mut cx) {
            results[index] = Some(value);
            remaining -= 1;
        }
    }
    results.into_iter().map(Option::unwrap).collect()
}
```

## Pin, Unpin and a hand-written combinator
id: pin_basics
minutes: 12
summary: See why a future must not move after its first poll and build a future that races two others.
concepts: Pin, Unpin, Box::pin, self-referential, combinators, select

`poll` takes `self: Pin<&mut Self>`. A `Pin` around a pointer is a promise: the value behind it will not be moved again before it is dropped.

```rust
use std::future::Future;
use std::pin::Pin;
use std::sync::Arc;
use std::task::{Context, Poll, Wake, Waker};

struct Ticks(u32);

impl Future for Ticks {
    type Output = u32;
    fn poll(mut self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<u32> {
        if self.0 == 0 {
            return Poll::Ready(7);
        }
        self.0 -= 1;
        cx.waker().wake_by_ref();
        Poll::Pending
    }
}

struct Race<A, B> {
    a: Pin<Box<A>>,
    b: Pin<Box<B>>,
}

impl<T, A: Future<Output = T>, B: Future<Output = T>> Future for Race<A, B> {
    type Output = T;
    fn poll(mut self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<T> {
        if let Poll::Ready(value) = self.a.as_mut().poll(cx) {
            return Poll::Ready(value);
        }
        self.b.as_mut().poll(cx)
    }
}

fn race<T>(a: impl Future<Output = T>, b: impl Future<Output = T>) -> impl Future<Output = T> {
    Race { a: Box::pin(a), b: Box::pin(b) }
}

async fn label(ticks: u32, name: &'static str) -> &'static str {
    let local = [name; 2];
    let first = &local[0];
    Ticks(ticks).await;
    *first
}

struct Flag;
impl Wake for Flag {
    fn wake(self: Arc<Self>) {}
}

fn run<F: Future>(future: F) -> (F::Output, u32) {
    let mut future = Box::pin(future);
    let waker = Waker::from(Arc::new(Flag));
    let mut cx = Context::from_waker(&waker);
    let mut polls = 1;
    loop {
        if let Poll::Ready(value) = future.as_mut().poll(&mut cx) {
            return (value, polls);
        }
        polls += 1;
    }
}

fn is_unpin<T: Unpin>(_: &T) -> bool {
    true
}

fn main() {
    assert_eq!(run(Ticks(2)), (7, 3));
    assert_eq!(run(race(label(3, "slow"), label(1, "fast"))), ("fast", 2));
    assert_eq!(run(race(label(0, "left"), label(0, "right"))), ("left", 1));

    assert!(is_unpin(&Ticks(1)));
    assert!(is_unpin(&Box::pin(label(1, "boxed"))));
    assert!(is_unpin(&Race { a: Box::pin(label(1, "a")), b: Box::pin(label(1, "b")) }));
}
```

**Why futures must stay put.** Look at `label`. It creates `local`, takes a reference `first` into it and then awaits. Both variables live across the await, so both are stored in the future. The future now contains a pointer into itself. If the future were moved to another address after that point, `first` would point at the old location. The compiler cannot allow a self-referential value to move, and `Pin` is how the type system expresses "this will not move".

**The life of a future has two phases.** Before the first poll it is an ordinary value: you can return it, store it and move it freely, because no internal reference exists yet. To poll it you must first pin it. From then on it stays where it is.

**`Unpin`.** Most types never contain pointers into themselves, so moving them is always fine. They implement the auto trait `Unpin`, and for them `Pin<&mut T>` behaves like `&mut T`. That is why `Ticks::poll` can write `self.0 -= 1` directly. The futures of `async` functions and blocks are not `Unpin`. Passing `&label(1, "x")` to `is_unpin` is rejected with E0277.

**Two ways to pin.** `Box::pin(future)` moves the future to the heap, where its address is stable for as long as the box lives. The box itself is a pointer and can move freely, so `Pin<Box<F>>` is `Unpin` whatever `F` is. `std::pin::pin!(future)` pins to the current stack frame without allocating, and the result cannot leave that frame.

**A combinator.** `Race` owns two futures and completes with whichever finishes first, preferring `a` on a tie. It stores each child as `Pin<Box<_>>`. That makes `Race` itself `Unpin`, so its `poll` can reach its fields through `self.a` with no unsafe code. `as_mut()` reborrows the pinned box as the `Pin<&mut A>` that the child's `poll` expects. The loser is dropped with the `Race`, which is how cancellation works in async Rust: a future that is dropped simply never runs again.

Libraries avoid the two allocations with *pin projection*: unsafe code, usually generated by the pin-project crate, that turns `Pin<&mut Race<A, B>>` into `Pin<&mut A>`. Boxing is the right first implementation and often fast enough.

Both children are polled with the parent's context. Whichever child becomes ready later wakes the same task, and the task polls `Race` again.

## Join two futures by hand
id: join_pair
summary: Implement a future that polls two children concurrently, keeps the first result and completes when both are ready.
difficulty: hard
minutes: 25
concepts: Future, Pin<Box<F>>, Option::take, combinators, poll contract

Implement `Join<A, B>`, created by `join(a, b)`. It is a future whose output is the pair of both outputs.

- Each poll of the `Join` polls every child that has not finished yet, `a` first.
- A child is never polled again after it returned `Ready`. Its output is kept until the other child finishes.
- The `Join` returns `Ready((a_output, b_output))` on the poll in which the second child finishes.

The grader's children count their polls and panic if polled after completion. For a child that is ready on its fourth poll joined with one that is ready on its second, it expects four polls of the `Join`, four polls of the first child and two of the second.

### Hints
- Store each child as Pin<Box<_>> next to an Option for its output. With boxed children the Join is Unpin and its fields are reachable through self.
- Poll a child only while its Option is None.
- When both Options are Some, take both values out and return them.

### Starter
```rust
use std::future::Future;
use std::pin::Pin;
use std::task::{Context, Poll};

struct Join<A: Future, B: Future> {
    a: Pin<Box<A>>,
    b: Pin<Box<B>>,
    a_out: Option<A::Output>,
    b_out: Option<B::Output>,
}

fn join<A: Future, B: Future>(a: A, b: B) -> Join<A, B> {
    Join { a: Box::pin(a), b: Box::pin(b), a_out: None, b_out: None }
}

impl<A: Future, B: Future> Future for Join<A, B>
where
    A::Output: Unpin,
    B::Output: Unpin,
{
    type Output = (A::Output, B::Output);

    fn poll(mut self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<Self::Output> {
        Poll::Pending
    }
}
```

### Solution
```rust
use std::future::Future;
use std::pin::Pin;
use std::task::{Context, Poll};

struct Join<A: Future, B: Future> {
    a: Pin<Box<A>>,
    b: Pin<Box<B>>,
    a_out: Option<A::Output>,
    b_out: Option<B::Output>,
}

fn join<A: Future, B: Future>(a: A, b: B) -> Join<A, B> {
    Join { a: Box::pin(a), b: Box::pin(b), a_out: None, b_out: None }
}

impl<A: Future, B: Future> Future for Join<A, B>
where
    A::Output: Unpin,
    B::Output: Unpin,
{
    type Output = (A::Output, B::Output);

    fn poll(mut self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<Self::Output> {
        let this = &mut *self;
        if this.a_out.is_none() {
            if let Poll::Ready(value) = this.a.as_mut().poll(cx) {
                this.a_out = Some(value);
            }
        }
        if this.b_out.is_none() {
            if let Poll::Ready(value) = this.b.as_mut().poll(cx) {
                this.b_out = Some(value);
            }
        }
        if this.a_out.is_some() && this.b_out.is_some() {
            Poll::Ready((this.a_out.take().unwrap(), this.b_out.take().unwrap()))
        } else {
            Poll::Pending
        }
    }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(a, b):
    return [["a%d" % a, b * 3], [max(a, b) + 1, a + 1, b + 1]]


def cases():
    return [{"a": a, "b": b} for a, b in [(3, 1), (0, 0), (0, 4), (5, 0), (2, 2), (1, 7), (40, 39)]]


def build():
    return Problem(slug="join_pair", title="Join two futures by hand", difficulty="hard",
                   summary="Future, Pin<Box<F>>, Option::take, combinators, poll contract", params=["a", "b"],
                   reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

mod support {
    use std::cell::Cell;
    use std::future::Future;
    use std::pin::Pin;
    use std::rc::Rc;
    use std::sync::Arc;
    use std::task::{Context, Poll, Wake, Waker};

    // Ready on poll number `pending + 1`. Not Unpin, like the future of an async block.
    pub struct Child<T> {
        pending: u32,
        output: Option<T>,
        polls: Rc<Cell<u32>>,
        _pinned: std::marker::PhantomPinned,
    }

    pub fn child<T>(pending: u32, output: T) -> (Child<T>, Rc<Cell<u32>>) {
        let polls = Rc::new(Cell::new(0));
        (Child { pending, output: Some(output), polls: Rc::clone(&polls), _pinned: std::marker::PhantomPinned }, polls)
    }

    impl<T> Future for Child<T> {
        type Output = T;

        fn poll(self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<T> {
            // SAFETY: nothing is moved out of the pinned value except through Option::take.
            let this = unsafe { self.get_unchecked_mut() };
            this.polls.set(this.polls.get() + 1);
            if this.pending > 0 {
                this.pending -= 1;
                cx.waker().wake_by_ref();
                return Poll::Pending;
            }
            Poll::Ready(this.output.take().expect("a child was polled after it finished"))
        }
    }

    struct Noop;
    impl Wake for Noop {
        fn wake(self: Arc<Self>) {}
    }

    // Polls until ready and returns the output with the number of polls.
    pub fn drive<F: Future>(future: F, limit: u32) -> (F::Output, u32) {
        let mut future = Box::pin(future);
        let waker = Waker::from(Arc::new(Noop));
        let mut cx = Context::from_waker(&waker);
        let mut polls = 0;
        loop {
            polls += 1;
            assert!(polls <= limit, "the join did not finish");
            if let Poll::Ready(output) = future.as_mut().poll(&mut cx) {
                return (output, polls);
            }
        }
    }
}

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let a: u32 = gym_io::arg(args, 0);
        let b: u32 = gym_io::arg(args, 1);
        gym_io::timed(move || {
            let (first, a_polls) = support::child(a, format!("a{a}"));
            let (second, b_polls) = support::child(b, b * 3);
            let (output, polls) = support::drive(join(first, second), a.max(b) + 2);
            (output, (polls, a_polls.get(), b_polls.get()))
        })
    }));
}
```

### Editorial
`Join` is a small state machine with four states, encoded by which of the two `Option`s are filled. Each poll advances whatever can advance and then checks whether both results are present.

The `is_none` guards implement the rule that a finished future must not be polled again. The contract of `Future` allows a future to panic or misbehave when polled after completion, and the grader's children do panic.

Both children receive the same `cx`. When either one becomes ready later, it wakes the task that owns the `Join`, and the next poll of the `Join` polls only the child that is still pending. Nothing here runs in parallel. The two children make progress in turns within one task, which is what concurrency means in async Rust.

`let this = &mut *self` is allowed because `Join` is `Unpin`: its fields are boxes and options of `Unpin` outputs, so nothing in it depends on its own address. That is what the `where` clause on the impl guarantees. With unboxed children the same access would need pin projection.

`take().unwrap()` moves the stored outputs into the result tuple and leaves the `Join` empty. Polling it again would poll the finished children, so a `Join` must not be polled after completion either, like every future.

The standard library has `std::future::join!` on nightly, and the futures crate has `join!` and `join_all`. `tokio::join!` expands to this same logic over pinned locals without the boxes.

```rust
use std::future::Future;
use std::pin::Pin;
use std::task::{Context, Poll};

struct Join<A: Future, B: Future> {
    a: Pin<Box<A>>,
    b: Pin<Box<B>>,
    a_out: Option<A::Output>,
    b_out: Option<B::Output>,
}

fn join<A: Future, B: Future>(a: A, b: B) -> Join<A, B> {
    Join { a: Box::pin(a), b: Box::pin(b), a_out: None, b_out: None }
}

impl<A: Future, B: Future> Future for Join<A, B>
where
    A::Output: Unpin,
    B::Output: Unpin,
{
    type Output = (A::Output, B::Output);

    fn poll(mut self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<Self::Output> {
        let this = &mut *self;
        if this.a_out.is_none() {
            if let Poll::Ready(value) = this.a.as_mut().poll(cx) {
                this.a_out = Some(value);
            }
        }
        if this.b_out.is_none() {
            if let Poll::Ready(value) = this.b.as_mut().poll(cx) {
                this.b_out = Some(value);
            }
        }
        if this.a_out.is_some() && this.b_out.is_some() {
            Poll::Ready((this.a_out.take().unwrap(), this.b_out.take().unwrap()))
        } else {
            Poll::Pending
        }
    }
}
```

# 33 · Macros that generate code
Write recursive and nested macro_rules patterns, rely on hygiene and generate types together with their trait implementations.

## Recursion, nested repetition and hygiene
id: macro_recursion
minutes: 12
summary: Count tokens with a recursive macro, expand nested repetitions and generate a struct with methods from a field list.
concepts: macro_rules, recursion, tt, nested repetition, hygiene, stringify

Chapter 16 wrote macros that expand to an expression. Macros can also call themselves, match nested lists and produce items: structs, impls and constants.

```rust
macro_rules! count {
    () => { 0usize };
    ($head:tt $($tail:tt)*) => { 1usize + count!($($tail)*) };
}

macro_rules! max_of {
    ($only:expr $(,)?) => { $only };
    ($first:expr, $($rest:expr),+ $(,)?) => {{
        let first = $first;
        let rest = max_of!($($rest),+);
        if first > rest { first } else { rest }
    }};
}

macro_rules! table {
    ($($key:ident => [$($value:expr),* $(,)?]);* $(;)?) => {{
        let mut rows: Vec<(&'static str, Vec<i32>)> = Vec::new();
        $( rows.push((stringify!($key), vec![$($value),*])); )*
        rows
    }};
}

macro_rules! point {
    ($name:ident { $($field:ident),+ $(,)? }) => {
        #[derive(Debug, Default, PartialEq)]
        struct $name {
            $($field: i32),+
        }

        impl $name {
            const FIELDS: &'static [&'static str] = &[$(stringify!($field)),+];

            fn sum(&self) -> i32 {
                0 $(+ self.$field)+
            }
        }
    };
}

point!(P3 { x, y, z });

fn main() {
    assert_eq!(count!(a b c d), 4);
    assert_eq!(count!(), 0);

    let first = 10;
    assert_eq!(max_of!(3, first, 7), 10);
    assert_eq!(max_of!(2 + 2), 4);

    let rows = table! { odd => [1, 3, 5]; even => [2, 4]; none => [] };
    assert_eq!(rows[1], ("even", vec![2, 4]));
    assert_eq!(rows.len(), 3);

    let p = P3 { x: 1, y: 2, z: 3 };
    assert_eq!(p.sum(), 6);
    assert_eq!(P3::FIELDS, ["x", "y", "z"]);
    assert_eq!(P3::default(), P3 { x: 0, y: 0, z: 0 });
}
```

**Recursion.** `count!` has two rules. The second peels one token tree off the front and invokes the macro on the rest. `count!(a b c d)` expands to `1 + (1 + (1 + (1 + 0)))`, which the compiler folds to 4. A `tt` fragment is one token or one bracketed group, the most general thing a macro can match. Rules are tried in order and the first match wins, so the empty rule must be reachable and specific rules go before general ones. The default recursion limit is 128 expansions deep.

**Hygiene.** `max_of!` declares a local named `first`, and `main` has its own `first`. In `max_of!(3, first, 7)` the outer call binds the macro's `first` to 3 and the inner call compares the caller's `first`, which is 10, with 7. The two names never collide, because a local introduced by a macro lives in that expansion's own syntax context. This holds for local variables and labels. Items a macro generates, such as `P3`, are deliberately visible to the caller.

Each argument is evaluated once because it is bound with `let` before use. Writing `if $first > rest { $first } else { rest }` would run a side effect in `$first` twice.

**Nested repetition.** `table!` matches rows separated by semicolons, and each row has its own comma-separated list. In the expansion, the inner `$(...),*` must sit inside the outer `$(...)*` at the same depth as in the pattern. `stringify!` turns the identifier into a string literal at compile time.

**Generating items.** `point!` expands to a struct and an `impl`. The field list is used three times: as declarations, as names in a constant and as terms of a sum. `0 $(+ self.$field)+` uses `+` as plain text inside the repetition and the final `+` as the repetition operator.

| Fragment | Matches | Example |
|---|---|---|
| `expr` | An expression | `a + 1` |
| `ident` | A name | `width` |
| `ty` | A type | `Vec<u8>` |
| `tt` | One token or bracketed group | `(a, b)` |
| `literal` | A literal | `"red"` |
| `pat`, `path`, `lifetime`, `vis` | The syntax category of that name | `Some(x)`, `std::fmt`, `'a`, `pub` |
| `stmt`, `block`, `item`, `meta` | A statement, a block, an item such as a function, the inside of an attribute | `{ a }` |

**Exported macros.** A macro used from other crates is marked `#[macro_export]` and refers to its own crate's items through `$crate::path`, so it works whatever the caller has imported.

**Beyond `macro_rules`.** Procedural macros are Rust functions that run inside the compiler and transform a token stream. `#[derive(Serialize)]`, attribute macros such as `#[tokio::main]` and function-like macros such as `sqlx::query!` are built this way, in a separate crate with `proc-macro = true`, usually with the syn and quote crates. Reach for one when the input is not expressible as patterns: inspecting a struct's fields for a derive is the common case. Prefer a function, then a generic function, then `macro_rules!`, and a procedural macro last.

Run `cargo expand` from the cargo-expand tool to print what a macro invocation turns into.

## Generate an enum with its names
id: named_enum
summary: Write a macro that defines an enum and generates its list of variants, Display and FromStr from one table.
difficulty: hard
minutes: 28
concepts: macro_rules, generating items, ident, literal, FromStr, Display

Enums that mirror external names tend to repeat every variant three times: in the definition, in `Display` and in the parser. A macro keeps one table. Write `named_enum!` so that this invocation

`named_enum! { Color { Red => "red", Green => "green", Blue => "blue" } }`

defines:

- `enum Color` with the three variants, deriving `Debug`, `Clone`, `Copy`, `PartialEq` and `Eq`.
- `Color::ALL`, a constant slice of every variant in declaration order.
- `fn name(self) -> &'static str`, the string given for the variant.
- `Display`, which writes the name.
- `FromStr` with `Err = String`. An unknown input `teal` gives the error text `unknown Color: teal`.

A trailing comma after the last pair is allowed, and an enum may have a single variant. The grader invokes the macro for two enums and parses a list of words with each.

### Hints
- The pattern needs the enum name as an ident, then a repetition of $variant:ident => $text:literal separated by commas, then $(,)?.
- In name, expand one match arm per pair: $( $name::$variant => $text, )+.
- In from_str, match on the input: $( $text => Ok($name::$variant), )+ followed by a wildcard arm that formats the error with stringify!($name).

### Starter
```rust
macro_rules! named_enum {
    ($name:ident { $($variant:ident => $text:literal),+ $(,)? }) => {
        #[derive(Debug, Clone, Copy, PartialEq, Eq)]
        enum $name {
            $($variant),+
        }

        impl $name {
            const ALL: &'static [$name] = &[];

            fn name(self) -> &'static str {
                ""
            }
        }

        impl std::fmt::Display for $name {
            fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
                Ok(())
            }
        }

        impl std::str::FromStr for $name {
            type Err = String;

            fn from_str(text: &str) -> Result<Self, String> {
                Err(String::new())
            }
        }
    };
}
```

### Solution
```rust
macro_rules! named_enum {
    ($name:ident { $($variant:ident => $text:literal),+ $(,)? }) => {
        #[derive(Debug, Clone, Copy, PartialEq, Eq)]
        enum $name {
            $($variant),+
        }

        impl $name {
            const ALL: &'static [$name] = &[$($name::$variant),+];

            fn name(self) -> &'static str {
                match self {
                    $($name::$variant => $text,)+
                }
            }
        }

        impl std::fmt::Display for $name {
            fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
                f.write_str(self.name())
            }
        }

        impl std::str::FromStr for $name {
            type Err = String;

            fn from_str(text: &str) -> Result<Self, String> {
                match text {
                    $($text => Ok($name::$variant),)+
                    other => Err(format!("unknown {}: {}", stringify!($name), other)),
                }
            }
        }
    };
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem

COLORS = ["red", "green", "blue"]


def reference(words):
    out = []
    for word in words:
        if word in COLORS:
            out.append("%s#%d" % (word, COLORS.index(word)))
        elif word == "on":
            out.append("ON")
        else:
            out.append("unknown Color: " + word)
        if word not in COLORS and word != "on":
            out.append("unknown Switch: " + word)
    return [out, "red,green,blue|on", [3, 1]]


def cases():
    return [{"words": w} for w in [
        ["green", "teal"], [], ["red", "green", "blue"], ["Red", "RED", " red", ""], ["on", "off", "blue"],
        ["on"] * 3, ["purple", "on", "red", "0", "Green"]]]


def build():
    return Problem(slug="named_enum", title="Generate an enum with its names", difficulty="hard",
                   summary="macro_rules, generating items, ident, literal, FromStr, Display", params=["words"],
                   reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

named_enum! { Color { Red => "red", Green => "green", Blue => "blue" } }
named_enum! { Switch { On => "on", } }

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let words: Vec<String> = gym_io::arg(args, 0);
        gym_io::timed(move || {
            let mut out = Vec::new();
            for word in &words {
                let color = word.parse::<Color>();
                let switch = word.parse::<Switch>();
                match (&color, &switch) {
                    (Ok(color), _) => {
                        let index = Color::ALL.iter().position(|c| c == color).unwrap();
                        assert_eq!(color.name(), word);
                        out.push(format!("{color}#{index}"));
                    }
                    (_, Ok(switch)) => out.push(switch.to_string().to_uppercase()),
                    (Err(color), Err(switch)) => {
                        out.push(color.clone());
                        out.push(switch.clone());
                    }
                }
            }
            let copy = Color::Blue;
            assert!(copy == Color::Blue && format!("{copy:?}") == "Blue");
            let names = |all: Vec<String>| all.join(",");
            let listing = format!(
                "{}|{}",
                names(Color::ALL.iter().map(|c| c.to_string()).collect()),
                names(Switch::ALL.iter().map(|s| s.to_string()).collect())
            );
            (out, listing, (Color::ALL.len(), Switch::ALL.len()))
        })
    }));
}
```

### Editorial
The pattern captures the enum's name once and a repeated pair of identifier and literal. Each use of `$( ... )+` in the expansion walks the same list, so the variants, the constant, the `name` arms and the parser arms cannot drift apart.

`name` matches on `self` with one arm per variant. Because the arms come from the full list, the `match` is exhaustive by construction. `Display` delegates to `name`, which gives `to_string` for free.

`from_str` matches the input against the string literals. Literals are valid patterns, so `$text => Ok(...)` needs no comparison code. The final arm binds the unmatched input and uses `stringify!($name)` to put the type's name into the message at compile time.

The paths are written in full, `std::fmt::Display` and `std::str::FromStr`. Generated code runs in the caller's scope, where those names may not be imported or may mean something else. Local variables are protected by hygiene. Paths to items are not, so a macro spells them out. An exported macro would write `::std::` or `$crate::`.

The fragment for the string is `literal` and not `expr`. A `match` pattern accepts a literal but not an arbitrary expression, and the more specific fragment gives a clear error at the invocation if someone passes `1 + 1`.

A derive macro could generate the same code from an attribute on each variant. That is what the strum crate does. For one enum family in one crate, `macro_rules!` has no build cost and no dependency.

```rust
macro_rules! named_enum {
    ($name:ident { $($variant:ident => $text:literal),+ $(,)? }) => {
        #[derive(Debug, Clone, Copy, PartialEq, Eq)]
        enum $name {
            $($variant),+
        }

        impl $name {
            const ALL: &'static [$name] = &[$($name::$variant),+];

            fn name(self) -> &'static str {
                match self {
                    $($name::$variant => $text,)+
                }
            }
        }

        impl std::fmt::Display for $name {
            fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
                f.write_str(self.name())
            }
        }

        impl std::str::FromStr for $name {
            type Err = String;

            fn from_str(text: &str) -> Result<Self, String> {
                match text {
                    $($text => Ok($name::$variant),)+
                    other => Err(format!("unknown {}: {}", stringify!($name), other)),
                }
            }
        }
    };
}
```

# 34 · Idiomatic APIs and lazy iterators
Design a constructor that is hard to misuse, report failures with a typed error and compose iterator adapters that do no extra work.

## Builders and errors callers can match on
id: builder_api
minutes: 11
summary: Build a value step by step with a consuming builder, validate once and return an error enum that implements Error.
concepts: builder pattern, impl Into, must_use, error enum, Display, Error, ?

A constructor with six positional arguments is easy to call wrongly. A builder names each setting, supplies defaults and validates in one place.

```rust
use std::fmt;
use std::time::Duration;

#[derive(Debug, Clone, Copy, PartialEq, Default)]
enum Method {
    #[default]
    Get,
    Post,
}

#[derive(Debug, Clone, PartialEq)]
struct Request {
    url: String,
    method: Method,
    timeout: Duration,
    headers: Vec<(String, String)>,
}

#[derive(Debug, PartialEq)]
enum BuildError {
    MissingUrl,
    ZeroTimeout,
}

impl fmt::Display for BuildError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            BuildError::MissingUrl => write!(f, "a request needs a url"),
            BuildError::ZeroTimeout => write!(f, "the timeout must be positive"),
        }
    }
}

impl std::error::Error for BuildError {}

#[derive(Default)]
#[must_use = "call build() to get a Request"]
struct RequestBuilder {
    url: Option<String>,
    method: Method,
    timeout: Option<Duration>,
    headers: Vec<(String, String)>,
}

impl Request {
    fn builder() -> RequestBuilder {
        RequestBuilder::default()
    }
}

impl RequestBuilder {
    fn url(mut self, url: impl Into<String>) -> Self {
        self.url = Some(url.into());
        self
    }

    fn method(mut self, method: Method) -> Self {
        self.method = method;
        self
    }

    fn timeout(mut self, timeout: Duration) -> Self {
        self.timeout = Some(timeout);
        self
    }

    fn header(mut self, name: impl Into<String>, value: impl Into<String>) -> Self {
        self.headers.push((name.into(), value.into()));
        self
    }

    fn build(self) -> Result<Request, BuildError> {
        let url = self.url.filter(|url| !url.is_empty()).ok_or(BuildError::MissingUrl)?;
        let timeout = self.timeout.unwrap_or(Duration::from_secs(30));
        if timeout.is_zero() {
            return Err(BuildError::ZeroTimeout);
        }
        Ok(Request { url, method: self.method, timeout, headers: self.headers })
    }
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let request = Request::builder()
        .url("https://example.org/items")
        .method(Method::Post)
        .header("accept", String::from("text/plain"))
        .build()?;
    assert_eq!(request.timeout, Duration::from_secs(30));
    assert_eq!(request.headers.len(), 1);

    assert_eq!(Request::builder().build(), Err(BuildError::MissingUrl));
    let error = Request::builder().url("x").timeout(Duration::ZERO).build().unwrap_err();
    assert_eq!(error.to_string(), "the timeout must be positive");
    Ok(())
}
```

**Consuming setters.** Each method takes `self` by value, changes one field and returns the builder. Calls chain without a temporary variable, and `build` can move the collected strings into the `Request` without cloning. The alternative takes `&mut self`, which suits a builder that is configured across several statements or reused.

**`impl Into<String>`.** The setters accept `&str`, `String` and anything else that converts. A caller who already owns a `String` gives it away with no copy, and a caller with a literal writes no `.to_string()`. Use this for arguments the function will store. For arguments it only reads, take `&str`.

**`#[must_use]`.** A builder that is configured and then dropped is a bug. The attribute makes the compiler warn when a value of this type is ignored. `Result` carries the same attribute, which is why an unused `Result` produces a warning.

**Validation happens once, in `build`.** After it succeeds, a `Request` always has a nonempty URL and a positive timeout, and no other code needs to check. `Option::filter` and `ok_or` turn the optional field into a `Result`, and `?` returns early.

**An error callers can act on.** `BuildError` is an enum, so a caller can `match` on the variant. It implements `Display` for people and `std::error::Error` so it converts into `Box<dyn Error>`, as the `?` in `main` shows. Libraries define an enum like this for each area of failure. Applications often collect everything into `Box<dyn Error>`, or the anyhow crate's error type, and add context. The thiserror crate derives the `Display` and `From` code this lesson writes by hand.

| Guideline | Example here |
|---|---|
| Constructors are named `new`, or `builder` when there are many options | `Request::builder()` |
| Conversions are named by cost: `as_` borrows, `to_` copies, `into_` consumes | `into()` in the setters |
| Getters have no `get_` prefix | `request.timeout` |
| Types derive `Debug`, and `Clone`, `PartialEq` and `Default` where they make sense | `Method`, `Request` |
| Error messages are lowercase without a trailing period | `"a request needs a url"` |

These come from the Rust API Guidelines, which are worth reading in full before you publish a crate.

## Build a validated server configuration
id: server_config
summary: Write a builder with defaults and a build step that reports the first invalid setting through an error enum.
difficulty: medium
minutes: 22
concepts: builder pattern, Option, defaults, error enum, Display, Result

Implement `ServerConfig::builder()` and its `ConfigBuilder`:

- `host(impl Into<String>)`, `port(u16)`, `workers(usize)` and `tls(bool)` each set one field and return the builder.
- `build()` returns `Result<ServerConfig, ConfigError>`.

Defaults: port 8080, 4 workers, TLS off. Validation, in this order:

1. No host, or an empty one: `ConfigError::MissingHost`, displayed as `host is required`.
2. Port 0: `ConfigError::ZeroPort`, displayed as `port must not be 0`.
3. Fewer than 1 or more than 64 workers: `ConfigError::Workers(n)`, displayed as `workers must be between 1 and 64, got n`.
4. TLS on a port below 1024 other than 443: `ConfigError::TlsPort(port)`, displayed as `tls is not allowed on port p`.

Implement `Display` for `ServerConfig` as `host:port workers=n` followed by ` tls` when TLS is on. The grader applies a list of settings and prints either the configuration or the error. Setting the host to `gym.dev` and the workers to 8 prints `gym.dev:8080 workers=8`. A setting given twice keeps the last value.

### Hints
- Store the host as Option<String> and the other three as plain values in a builder whose Default impl supplies 8080, 4 and false, or store Options and apply unwrap_or in build.
- Check the rules in the listed order and return at the first failure.
- write!(f, "...") inside fmt returns the fmt::Result you need.

### Starter
```rust
use std::fmt;

#[derive(Debug, Clone, PartialEq)]
struct ServerConfig {
    host: String,
    port: u16,
    workers: usize,
    tls: bool,
}

#[derive(Debug, Clone, PartialEq)]
enum ConfigError {
    MissingHost,
    ZeroPort,
    Workers(usize),
    TlsPort(u16),
}

struct ConfigBuilder {
    host: Option<String>,
    port: u16,
    workers: usize,
    tls: bool,
}

impl ServerConfig {
    fn builder() -> ConfigBuilder {
        ConfigBuilder { host: None, port: 0, workers: 0, tls: false }
    }
}

impl ConfigBuilder {
    fn host(self, host: impl Into<String>) -> Self {
        self
    }

    fn port(self, port: u16) -> Self {
        self
    }

    fn workers(self, workers: usize) -> Self {
        self
    }

    fn tls(self, tls: bool) -> Self {
        self
    }

    fn build(self) -> Result<ServerConfig, ConfigError> {
        Err(ConfigError::MissingHost)
    }
}

impl fmt::Display for ServerConfig {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        Ok(())
    }
}

impl fmt::Display for ConfigError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        Ok(())
    }
}

impl std::error::Error for ConfigError {}
```

### Solution
```rust
use std::fmt;

#[derive(Debug, Clone, PartialEq)]
struct ServerConfig {
    host: String,
    port: u16,
    workers: usize,
    tls: bool,
}

#[derive(Debug, Clone, PartialEq)]
enum ConfigError {
    MissingHost,
    ZeroPort,
    Workers(usize),
    TlsPort(u16),
}

struct ConfigBuilder {
    host: Option<String>,
    port: u16,
    workers: usize,
    tls: bool,
}

impl ServerConfig {
    fn builder() -> ConfigBuilder {
        ConfigBuilder { host: None, port: 8080, workers: 4, tls: false }
    }
}

impl ConfigBuilder {
    fn host(mut self, host: impl Into<String>) -> Self {
        self.host = Some(host.into());
        self
    }

    fn port(mut self, port: u16) -> Self {
        self.port = port;
        self
    }

    fn workers(mut self, workers: usize) -> Self {
        self.workers = workers;
        self
    }

    fn tls(mut self, tls: bool) -> Self {
        self.tls = tls;
        self
    }

    fn build(self) -> Result<ServerConfig, ConfigError> {
        let host = self.host.filter(|host| !host.is_empty()).ok_or(ConfigError::MissingHost)?;
        if self.port == 0 {
            return Err(ConfigError::ZeroPort);
        }
        if !(1..=64).contains(&self.workers) {
            return Err(ConfigError::Workers(self.workers));
        }
        if self.tls && self.port < 1024 && self.port != 443 {
            return Err(ConfigError::TlsPort(self.port));
        }
        Ok(ServerConfig { host, port: self.port, workers: self.workers, tls: self.tls })
    }
}

impl fmt::Display for ServerConfig {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{}:{} workers={}", self.host, self.port, self.workers)?;
        if self.tls {
            write!(f, " tls")?;
        }
        Ok(())
    }
}

impl fmt::Display for ConfigError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            ConfigError::MissingHost => write!(f, "host is required"),
            ConfigError::ZeroPort => write!(f, "port must not be 0"),
            ConfigError::Workers(n) => write!(f, "workers must be between 1 and 64, got {n}"),
            ConfigError::TlsPort(port) => write!(f, "tls is not allowed on port {port}"),
        }
    }
}

impl std::error::Error for ConfigError {}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(settings):
    host, port, workers, tls = None, 8080, 4, False
    for key, value in settings:
        if key == "host":
            host = value
        elif key == "port":
            port = int(value)
        elif key == "workers":
            workers = int(value)
        else:
            tls = value == "on"
    if not host:
        return [False, "host is required"]
    if port == 0:
        return [False, "port must not be 0"]
    if not 1 <= workers <= 64:
        return [False, "workers must be between 1 and 64, got %d" % workers]
    if tls and port < 1024 and port != 443:
        return [False, "tls is not allowed on port %d" % port]
    return [True, "%s:%d workers=%d%s" % (host, port, workers, " tls" if tls else "")]


def cases():
    return [{"settings": s} for s in [
        [("host", "gym.dev"), ("workers", "8")], [], [("host", "")], [("port", "0")],
        [("host", "a"), ("port", "0"), ("workers", "0")], [("host", "a"), ("workers", "0")],
        [("host", "a"), ("workers", "65")], [("host", "a"), ("workers", "64"), ("workers", "1")],
        [("host", "a"), ("tls", "on")], [("host", "a"), ("tls", "on"), ("port", "443")],
        [("host", "a"), ("tls", "on"), ("port", "80")], [("host", "a"), ("port", "80")],
        [("host", "a"), ("tls", "on"), ("port", "1024"), ("tls", "off")],
        [("host", "first"), ("host", "second"), ("port", "65535"), ("tls", "on"), ("workers", "64")],
        [("host", "a"), ("tls", "on"), ("port", "1023"), ("workers", "99")]]]


def build():
    return Problem(slug="server_config", title="Build a validated server configuration", difficulty="medium",
                   summary="builder pattern, Option, defaults, error enum, Display, Result", params=["settings"],
                   reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let settings: Vec<(String, String)> = gym_io::arg(args, 0);
        gym_io::timed(move || {
            let mut builder = ServerConfig::builder();
            for (key, value) in &settings {
                builder = match key.as_str() {
                    "host" if value.len() % 2 == 0 => builder.host(value.as_str()),
                    "host" => builder.host(value.clone()),
                    "port" => builder.port(value.parse().unwrap()),
                    "workers" => builder.workers(value.parse().unwrap()),
                    _ => builder.tls(value == "on"),
                };
            }
            match builder.build() {
                Ok(config) => (true, config.to_string()),
                Err(error) => {
                    let boxed: Box<dyn std::error::Error> = Box::new(error.clone());
                    assert_eq!(boxed.to_string(), error.to_string());
                    (false, error.to_string())
                }
            }
        })
    }));
}
```

### Editorial
The builder starts with the defaults already in place, so the three numeric fields need no `Option`. Only the host has no sensible default, and `Option<String>` records whether it was set. `filter` treats an empty host like a missing one, and `ok_or` followed by `?` turns it into the first error.

The checks run in the order the statement lists. A configuration with several problems reports the first, which keeps the function simple and the behavior predictable. An alternative design collects every problem into a `Vec<ConfigError>`, which is friendlier for configuration files that people edit by hand.

`(1..=64).contains(&self.workers)` reads like the rule it implements and avoids an off-by-one in a pair of comparisons.

The error variants carry the offending value. `Workers(99)` lets a caller act on the number, and the `Display` impl formats it for a person. Keep data in the variant and prose in `Display`. A caller should never have to parse an error message.

`Display for ServerConfig` uses `?` inside `fmt`. Each `write!` returns a `fmt::Result`, and propagating it is how formatting reports a failing writer.

In the harness the host is passed once as `&str` and once as `String`. Both compile because the setter takes `impl Into<String>`.

```rust
use std::fmt;

#[derive(Debug, Clone, PartialEq)]
struct ServerConfig {
    host: String,
    port: u16,
    workers: usize,
    tls: bool,
}

#[derive(Debug, Clone, PartialEq)]
enum ConfigError {
    MissingHost,
    ZeroPort,
    Workers(usize),
    TlsPort(u16),
}

struct ConfigBuilder {
    host: Option<String>,
    port: u16,
    workers: usize,
    tls: bool,
}

impl ServerConfig {
    fn builder() -> ConfigBuilder {
        ConfigBuilder { host: None, port: 8080, workers: 4, tls: false }
    }
}

impl ConfigBuilder {
    fn host(mut self, host: impl Into<String>) -> Self {
        self.host = Some(host.into());
        self
    }

    fn port(mut self, port: u16) -> Self {
        self.port = port;
        self
    }

    fn workers(mut self, workers: usize) -> Self {
        self.workers = workers;
        self
    }

    fn tls(mut self, tls: bool) -> Self {
        self.tls = tls;
        self
    }

    fn build(self) -> Result<ServerConfig, ConfigError> {
        let host = self.host.filter(|host| !host.is_empty()).ok_or(ConfigError::MissingHost)?;
        if self.port == 0 {
            return Err(ConfigError::ZeroPort);
        }
        if !(1..=64).contains(&self.workers) {
            return Err(ConfigError::Workers(self.workers));
        }
        if self.tls && self.port < 1024 && self.port != 443 {
            return Err(ConfigError::TlsPort(self.port));
        }
        Ok(ServerConfig { host, port: self.port, workers: self.workers, tls: self.tls })
    }
}

impl fmt::Display for ServerConfig {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{}:{} workers={}", self.host, self.port, self.workers)?;
        if self.tls {
            write!(f, " tls")?;
        }
        Ok(())
    }
}

impl fmt::Display for ConfigError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            ConfigError::MissingHost => write!(f, "host is required"),
            ConfigError::ZeroPort => write!(f, "port must not be 0"),
            ConfigError::Workers(n) => write!(f, "workers must be between 1 and 64, got {n}"),
            ConfigError::TlsPort(port) => write!(f, "tls is not allowed on port {port}"),
        }
    }
}

impl std::error::Error for ConfigError {}
```

## Iterator adapters that carry state
id: iterator_idioms
minutes: 12
summary: Use scan, peekable, take_while, flat_map, try_fold and successors, and confirm that nothing runs until a consumer asks.
concepts: scan, peekable, take_while, flat_map, try_fold, partition, successors, laziness

Chapter 6 introduced `map`, `filter` and `collect`. The adapters below cover the cases that otherwise push people back to index loops: running state, lookahead, early exit and nested sequences.

```rust
use std::cmp::Reverse;

fn main() {
    let readings = [3, 4, 4, 9, 2, 2, 2, 7];

    let running: Vec<i32> = readings
        .iter()
        .scan(0, |sum, &x| {
            *sum += x;
            Some(*sum)
        })
        .collect();
    assert_eq!(running, [3, 7, 11, 20, 22, 24, 26, 33]);

    let mut runs: Vec<(i32, usize)> = Vec::new();
    let mut iter = readings.iter().copied().peekable();
    while let Some(value) = iter.next() {
        let mut len = 1;
        while iter.next_if_eq(&value).is_some() {
            len += 1;
        }
        runs.push((value, len));
    }
    assert_eq!(runs, [(3, 1), (4, 2), (9, 1), (2, 3), (7, 1)]);

    let rising: Vec<i32> = readings.iter().copied().take_while(|&x| x < 9).collect();
    let after: Vec<i32> = readings.iter().copied().skip_while(|&x| x < 9).skip(1).collect();
    assert_eq!((rising, after), (vec![3, 4, 4], vec![2, 2, 2, 7]));

    let letters: Vec<(usize, char)> = ["ab", "", "c"]
        .iter()
        .enumerate()
        .flat_map(|(i, word)| word.chars().map(move |c| (i, c)))
        .collect();
    assert_eq!(letters, [(0, 'a'), (0, 'b'), (2, 'c')]);

    let checked = readings.iter().try_fold(0i8, |sum, &x| sum.checked_add(x as i8 * 10));
    assert_eq!(checked, None);
    let parsed: Result<Vec<u8>, _> = "1 2 x".split(' ').map(str::parse::<u8>).collect();
    assert!(parsed.is_err());

    let (even, odd): (Vec<i32>, Vec<i32>) = readings.iter().copied().partition(|x| x % 2 == 0);
    assert_eq!((even.len(), odd.len()), (5, 3));

    let mut calls = 0;
    let doubled = readings.iter().map(|x| {
        calls += 1;
        x * 2
    });
    let firsts: Vec<i32> = doubled.take(2).collect();
    assert_eq!((firsts, calls), (vec![6, 8], 2));

    let fib: Vec<u32> = std::iter::successors(Some((0u32, 1u32)), |&(a, b)| Some((b, a + b)))
        .map(|pair| pair.0)
        .take(8)
        .collect();
    assert_eq!(fib, [0, 1, 1, 2, 3, 5, 8, 13]);

    let best = readings.iter().enumerate().max_by_key(|&(i, &x)| (x, Reverse(i))).unwrap();
    assert_eq!(best, (3, &9));
}
```

| Adapter | What it adds | Stops early |
|---|---|---|
| `scan(state, f)` | A `map` with mutable state that persists between items | When `f` returns `None` |
| `peekable()` | `peek`, `next_if` and `next_if_eq` to look at the next item before taking it | No |
| `take_while(p)`, `skip_while(p)` | A prefix, or everything after it | `take_while`, at the first failure |
| `flat_map(f)` | One inner iterator per item, joined into a single sequence | No |
| `try_fold(init, f)` | A fold whose step returns `Option` or `Result` | At the first `None` or `Err` |
| `partition(p)` | Two collections in one pass | No |
| `successors(first, f)` | A sequence where each item is computed from the previous | When `f` returns `None` |

**Lookahead.** Grouping equal neighbours needs to see the next item without consuming it. `next_if_eq(&value)` takes the next item only if it equals `value`. The run ends when it returns `None`, and the item that ended it stays in the iterator for the outer loop.

**`take_while` consumes one item too many.** It has to pull the 9 to learn that the prefix ended, and that item is gone. This matters when you continue with the same iterator afterwards. A `Peekable` with `next_if` leaves it in place.

**Stopping on failure.** `try_fold` multiplies each reading by ten into an `i8` total. The fourth addition would exceed 127, `checked_add` returns `None`, and the fold stops there without touching the remaining items. Collecting into `Result<Vec<_>, _>` works the same way: the first `Err` ends the iteration and becomes the result.

**Laziness.** Building `doubled` runs nothing. The closure counts its calls, and after `take(2).collect()` the count is 2 although the slice has eight elements. Adapters describe work and consumers such as `collect`, `sum`, `for` and `count` perform it. Each adapter is a small struct, the chain compiles to one loop, and no intermediate vector is allocated. That is the zero-cost claim in practice.

**Ties in `max_by_key`.** It returns the last maximum. The key `(x, Reverse(i))` turns that into the first position of the largest value.

Returning `impl Iterator<Item = T>` from a function lets callers continue the chain, as chapter 23 showed with `evens`. The next lab returns an iterator that merges two others on demand.

## Merge two sorted iterators lazily
id: merge_sorted
summary: Return an iterator that yields the items of two sorted iterators in order and pulls only what the caller consumes.
difficulty: hard
minutes: 25
concepts: Peekable, impl Iterator, from_fn, laziness, generics

Implement `merge`. It takes two iterators that each yield items in ascending order and returns an iterator over all their items in ascending order. When the next items are equal, take the one from `a` first.

The result must be lazy. It may look one item ahead in each input, and it must not collect or sort. The grader merges inputs that never end and takes a prefix. It also counts how many items were pulled from the inputs: taking `k` items may pull at most `k + 2`.

Merging `[1, 4, 9]` with `[2, 4, 10, 11]` gives `[1, 2, 4, 4, 9, 10, 11]`.

### Hints
- Make both inputs Peekable. Compare the two peeked items and call next on the side that should go first.
- std::iter::from_fn turns a closure returning Option<T> into an iterator. Move the two peekable iterators into it.
- When one side is exhausted, forward the other.

### Starter
```rust
fn merge<T: Ord>(
    a: impl Iterator<Item = T>,
    b: impl Iterator<Item = T>,
) -> impl Iterator<Item = T> {
    a.chain(b)
}
```

### Solution
```rust
fn merge<T: Ord>(
    a: impl Iterator<Item = T>,
    b: impl Iterator<Item = T>,
) -> impl Iterator<Item = T> {
    let mut a = a.peekable();
    let mut b = b.peekable();
    std::iter::from_fn(move || {
        let take_b = match (a.peek(), b.peek()) {
            (Some(x), Some(y)) => y < x,
            (None, Some(_)) => true,
            _ => false,
        };
        if take_b {
            b.next()
        } else {
            a.next()
        }
    })
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(a, b, endless, take):
    if endless:
        a = a + [(a[-1] if a else 0) + 2 * (i + 1) for i in range(take + 2)]
        b = b + [(b[-1] if b else 0) + 3 * (i + 1) for i in range(take + 2)]
    tagged = sorted([(x, 0, i) for i, x in enumerate(a)] + [(y, 1, i) for i, y in enumerate(b)])
    merged = tagged[:take]
    return [[x for x, _, _ in merged], [side for _, side, _ in merged], True]


def cases():
    return [{"a": a, "b": b, "endless": e, "take": t} for a, b, e, t in [
        ([1, 4, 9], [2, 4, 10, 11], False, 100), ([], [], False, 5), ([1, 2, 3], [], False, 9), ([], [5], False, 9),
        ([2, 2, 2], [2, 2], False, 9), ([1, 3, 5], [2, 4, 6], False, 4), ([-5, 0, 5], [-7, 0, 7], False, 0),
        ([1, 4, 9], [2, 4, 10], True, 12), ([], [], True, 20), ([100], [1], True, 30),
        (list(range(0, 3000, 3)), list(range(1, 3000, 2)), False, 5000), ([7] * 50, [7] * 50, True, 150)]]


def build():
    return Problem(slug="merge_sorted", title="Merge two sorted iterators lazily", difficulty="hard",
                   summary="Peekable, impl Iterator, from_fn, laziness, generics", params=["a", "b", "endless", "take"],
                   reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

// An item that remembers which input it came from. Only the value takes part in comparisons.
#[derive(Debug, Clone)]
struct Tagged(i64, i64);

impl PartialEq for Tagged {
    fn eq(&self, other: &Self) -> bool {
        self.0 == other.0
    }
}
impl Eq for Tagged {}
impl PartialOrd for Tagged {
    fn partial_cmp(&self, other: &Self) -> Option<std::cmp::Ordering> {
        Some(self.cmp(other))
    }
}
impl Ord for Tagged {
    fn cmp(&self, other: &Self) -> std::cmp::Ordering {
        self.0.cmp(&other.0)
    }
}

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let a: Vec<i64> = gym_io::arg(args, 0);
        let b: Vec<i64> = gym_io::arg(args, 1);
        let endless: bool = gym_io::arg(args, 2);
        let take: usize = gym_io::arg(args, 3);
        gym_io::timed(move || {
            let pulled = std::cell::Cell::new(0usize);
            let source = |items: Vec<i64>, step: i64, side: i64| {
                let last = items.last().copied().unwrap_or(0);
                let tail = (1i64..).map(move |i| last + step * i).take(if endless { usize::MAX } else { 0 });
                let pulled = &pulled;
                items.into_iter().chain(tail).map(move |value| {
                    pulled.set(pulled.get() + 1);
                    Tagged(value, side)
                })
            };
            let merged: Vec<Tagged> = merge(source(a, 2, 0), source(b, 3, 1)).take(take).collect();
            let lazy = pulled.get() <= merged.len() + 2;
            let values: Vec<i64> = merged.iter().map(|t| t.0).collect();
            let sides: Vec<i64> = merged.iter().map(|t| t.1).collect();
            (values, sides, lazy)
        })
    }));
}
```

### Editorial
Each call of the closure decides which input supplies the next item. `peek` borrows the front item of each side without removing it. The comparison `y < x` is strict, so on a tie the item from `a` goes first, which makes the merge stable. When `b` is exhausted the last arm selects `a`, and `a.next()` returns `None` once both are empty, which ends the merged iterator.

The decision is computed into a boolean before any `next` call. `a.peek()` and `b.peek()` hold borrows of both iterators for the duration of the `match`. Calling `b.next()` inside an arm would need a second mutable borrow while `y` is still in scope. Reducing the peeked references to a `bool` first ends the borrows cleanly.

`from_fn` wraps the closure in an iterator. The closure is `move`, so it owns both peekable inputs, and the returned `impl Iterator` owns the closure. No `Box`, no named struct and no lifetime is needed, because the inputs were taken by value.

The laziness bound is tight. To yield `k` items the merge pulls those `k` plus the one peeked item waiting at the front of each input, so at most `k + 2`. The grader's endless inputs would make any solution that collects first run out of memory.

`T: Ord` is the only bound. The same function merges numbers, strings or the tagged pairs the grader uses, whose ordering ignores the tag. To merge more than two inputs, keep the front item of each in a `BinaryHeap`, as chapter 13 did with the k smallest values.

```rust
fn merge<T: Ord>(
    a: impl Iterator<Item = T>,
    b: impl Iterator<Item = T>,
) -> impl Iterator<Item = T> {
    let mut a = a.peekable();
    let mut b = b.peekable();
    std::iter::from_fn(move || {
        let take_b = match (a.peek(), b.peek()) {
            (Some(x), Some(y)) => y < x,
            (None, Some(_)) => true,
            _ => false,
        };
        if take_b {
            b.next()
        } else {
            a.next()
        }
    })
}
```

# 35 · Performance and professional tooling
Count allocations with your own global allocator, remove the ones you do not need and use the tools every Rust team runs.

## Count heap allocations
id: alloc_profile
minutes: 11
summary: Install a counting global allocator and measure how capacity, reuse and iterators change the number of allocations.
concepts: GlobalAlloc, global_allocator, with_capacity, reuse, size_hint, allocation

In most Rust programs that are slower than they should be, the cause is allocation: many small `String`s and `Vec`s created and freed in a loop. You can measure this with thirty lines of standard library code.

```rust
use std::alloc::{GlobalAlloc, Layout, System};
use std::sync::atomic::{AtomicUsize, Ordering};

struct Counting;

static ALLOCATIONS: AtomicUsize = AtomicUsize::new(0);

// SAFETY: every call is forwarded unchanged to the system allocator.
unsafe impl GlobalAlloc for Counting {
    unsafe fn alloc(&self, layout: Layout) -> *mut u8 {
        ALLOCATIONS.fetch_add(1, Ordering::Relaxed);
        System.alloc(layout)
    }

    unsafe fn dealloc(&self, ptr: *mut u8, layout: Layout) {
        System.dealloc(ptr, layout)
    }

    unsafe fn realloc(&self, ptr: *mut u8, layout: Layout, new_size: usize) -> *mut u8 {
        ALLOCATIONS.fetch_add(1, Ordering::Relaxed);
        System.realloc(ptr, layout, new_size)
    }
}

#[global_allocator]
static GLOBAL: Counting = Counting;

fn allocations<R>(work: impl FnOnce() -> R) -> (R, usize) {
    let before = ALLOCATIONS.load(Ordering::Relaxed);
    let result = work();
    (result, ALLOCATIONS.load(Ordering::Relaxed) - before)
}

fn main() {
    let (grown, growing) = allocations(|| {
        let mut values = Vec::new();
        for i in 0..1000u32 {
            values.push(i);
        }
        values
    });
    let (sized, reserved) = allocations(|| {
        let mut values = Vec::with_capacity(1000);
        values.extend(0..1000u32);
        values
    });
    let (collected, hinted) = allocations(|| (0..1000u32).collect::<Vec<_>>());
    assert!(grown == sized && sized == collected);
    assert!(growing >= 5);
    assert_eq!((reserved, hinted), (1, 1));

    let words = ["alpha", "beta", "gamma"];
    let (_, fresh) = allocations(|| {
        let mut total = 0;
        for word in words {
            let upper = word.to_uppercase();
            total += upper.len();
        }
        total
    });
    let (_, reused) = allocations(|| {
        let mut line = String::with_capacity(16);
        let mut total = 0;
        for word in words {
            line.clear();
            line.push_str(word);
            line.make_ascii_uppercase();
            total += line.len();
        }
        total
    });
    assert_eq!((fresh, reused), (3, 1));

    let (_, none) = allocations(|| words.iter().map(|w| w.len()).sum::<usize>());
    let (_, empty) = allocations(|| (Vec::<u64>::new(), String::new(), Box::new(())));
    assert_eq!((none, empty), (0, 0));
}
```

**The allocator hook.** Every `Box`, `Vec`, `String` and collection asks the global allocator for memory. `#[global_allocator]` replaces it with any type that implements `GlobalAlloc`. This one counts and forwards to `System`. The trait is `unsafe` to implement because the rest of the program trusts the returned pointers.

**Growth.** A vector that starts empty and receives a thousand pushes reallocates each time it is full and doubles its capacity, around nine times here. The exact number is an implementation detail, so the program asserts only that it is at least five. `with_capacity(1000)` asks once. `collect` on a range also asks once, because a range reports its exact length through `size_hint`. A `filter` in the chain makes the lower bound zero and brings the growth back.

**Reuse.** `to_uppercase` returns a new `String` per call: three allocations for three words. The second loop keeps one buffer. `clear` sets the length to zero and keeps the capacity, so the following `push_str` writes into memory the program already owns. The same pattern applies to `read_line` in chapter 10 and to any loop that builds a temporary collection.

**Things that never allocate.** Iterator chains over borrowed data, empty collections and zero-sized boxes cost nothing. `Vec::new()` and `String::new()` only allocate on the first push.

| Habit | Effect |
|---|---|
| Take `&str` and `&[T]` in parameters | Callers need no clone |
| `with_capacity` or `reserve` when the size is known | One allocation in place of several |
| Reuse a buffer across loop iterations with `clear` | No allocation after the first pass |
| `extend` and `collect` from iterators with exact sizes | One allocation |
| `entry` on a map | One lookup where `contains_key` plus `insert` does two |
| Return `Cow<str>` when the input is usually unchanged | No allocation on the common path, as in chapter 11 |
| `sort_unstable` when equal elements are interchangeable | No scratch buffer |

Measure before you optimize. The number of allocations is a good first proxy because it is deterministic, which is why the next lab can grade it. Wall-clock time needs a benchmark harness, which the lesson after it covers.

## Write a CSV line with one allocation
id: csv_line
summary: Join and quote fields into a String that is allocated exactly once by computing its length first.
difficulty: hard
minutes: 25
concepts: with_capacity, allocation counting, two-pass algorithms, push_str, quoting

Implement `csv_line(fields)`, which joins the fields with commas. A field that contains a comma, a double quote, a line feed or a carriage return is wrapped in double quotes, and each double quote inside it is doubled. Other fields are written unchanged. An empty field is written as nothing.

The fields `plain`, `a,b` and `say "hi"` give the line `plain,"a,b","say ""hi"""`.

The grader installs a counting allocator. Your function may allocate or reallocate at most once per call, and not at all when the result is empty. Building intermediate strings, calling `format!`, `replace` or `join`, and letting the result grow all count against that.

### Hints
- Make two passes. The first computes the exact output length in bytes: the field lengths, one per comma, and two plus the number of quotes for each field that needs quoting.
- Allocate with String::with_capacity(total), then fill with push and push_str.
- To double quotes without a temporary string, split the field at '"' and push a pair of quotes between the pieces.

### Starter
```rust
fn csv_line(fields: &[&str]) -> String {
    String::new()
}
```

### Solution
```rust
fn needs_quotes(field: &str) -> bool {
    field.bytes().any(|b| matches!(b, b',' | b'"' | b'\n' | b'\r'))
}

fn csv_line(fields: &[&str]) -> String {
    let mut total = fields.len().saturating_sub(1);
    for field in fields {
        total += field.len();
        if needs_quotes(field) {
            total += 2 + field.bytes().filter(|&b| b == b'"').count();
        }
    }

    let mut line = String::with_capacity(total);
    for (index, field) in fields.iter().enumerate() {
        if index > 0 {
            line.push(',');
        }
        if needs_quotes(field) {
            line.push('"');
            for (piece, part) in field.split('"').enumerate() {
                if piece > 0 {
                    line.push_str("\"\"");
                }
                line.push_str(part);
            }
            line.push('"');
        } else {
            line.push_str(field);
        }
    }
    debug_assert_eq!(line.len(), total);
    line
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(fields):
    out = []
    for field in fields:
        if any(c in field for c in ',"\n\r'):
            field = '"' + field.replace('"', '""') + '"'
        out.append(field)
    return [",".join(out), True]


def cases():
    wide = ["field %d, with a \"quote\"" % i if i % 3 == 0 else "plain%d" % i for i in range(400)]
    return [{"fields": f} for f in [
        ["plain", "a,b", 'say "hi"'], [], [""], ["", ""], ["one"], ['"'], ['""', ","], ["line\nbreak", "cr\rhere", "tab\tok"],
        ["café", "naïve, résumé", "日本語"], ["a" * 5000, "b" * 5000], [",".join(["x"] * 300)], ['"' * 200, "end"], wide]]


def build():
    return Problem(slug="csv_line", title="Write a CSV line with one allocation", difficulty="hard",
                   summary="with_capacity, allocation counting, two-pass algorithms, push_str, quoting", params=["fields"],
                   reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

mod counting {
    use std::alloc::{GlobalAlloc, Layout, System};
    use std::cell::Cell;

    thread_local! {
        static COUNT: Cell<usize> = const { Cell::new(0) };
    }

    pub struct Counting;

    fn bump() {
        let _ = COUNT.try_with(|count| count.set(count.get() + 1));
    }

    pub fn count() -> usize {
        COUNT.with(|count| count.get())
    }

    // SAFETY: every call is forwarded unchanged to the system allocator.
    unsafe impl GlobalAlloc for Counting {
        unsafe fn alloc(&self, layout: Layout) -> *mut u8 {
            bump();
            System.alloc(layout)
        }
        unsafe fn dealloc(&self, ptr: *mut u8, layout: Layout) {
            System.dealloc(ptr, layout)
        }
        unsafe fn realloc(&self, ptr: *mut u8, layout: Layout, new_size: usize) -> *mut u8 {
            bump();
            System.realloc(ptr, layout, new_size)
        }
    }
}

#[global_allocator]
static GLOBAL: counting::Counting = counting::Counting;

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let fields: Vec<String> = gym_io::arg(args, 0);
        gym_io::timed(move || {
            let borrowed: Vec<&str> = fields.iter().map(String::as_str).collect();
            let before = counting::count();
            let line = csv_line(&borrowed);
            let used = counting::count() - before;
            let allowed = if line.is_empty() { 0 } else { 1 };
            assert!(used <= allowed, "csv_line made {used} allocations, and {allowed} is the limit here");
            (line, true)
        })
    }));
}
```

### Editorial
A string can be allocated once only if its final size is known before the first byte is written. The first loop computes that size exactly: every field's bytes, one comma between neighbours, and for a quoted field two wrapping quotes plus one extra byte per inner quote. `saturating_sub(1)` gives zero commas for an empty list.

The second loop writes into the reserved buffer. `push` and `push_str` never reallocate while the length stays within the capacity. `debug_assert_eq!` checks at the end that the first pass predicted the length correctly. In a release build it compiles to nothing, and in tests it turns a wrong size formula into a clear failure.

Doubling quotes is where a temporary usually sneaks in. `field.replace('"', "\"\"")` is the obvious way and allocates a new string per field. `split('"')` yields the pieces between quotes as borrowed slices. Writing a pair of quotes between consecutive pieces reproduces the field with every quote doubled, and nothing is allocated.

The scan works on bytes. All four special characters are ASCII, and in UTF-8 an ASCII byte never appears inside a multi-byte character, so byte tests are correct for any text and faster than decoding characters.

When the result is empty, the capacity is zero and `String::with_capacity(0)` does not allocate. The same holds for a single empty field.

The fields are scanned twice. For short fields that costs less than one reallocation would. For very long fields, an estimate plus a rare regrow can be the better trade. That is a decision to make with a benchmark, and counting allocations is how you find the candidates.

```rust
fn needs_quotes(field: &str) -> bool {
    field.bytes().any(|b| matches!(b, b',' | b'"' | b'\n' | b'\r'))
}

fn csv_line(fields: &[&str]) -> String {
    let mut total = fields.len().saturating_sub(1);
    for field in fields {
        total += field.len();
        if needs_quotes(field) {
            total += 2 + field.bytes().filter(|&b| b == b'"').count();
        }
    }

    let mut line = String::with_capacity(total);
    for (index, field) in fields.iter().enumerate() {
        if index > 0 {
            line.push(',');
        }
        if needs_quotes(field) {
            line.push('"');
            for (piece, part) in field.split('"').enumerate() {
                if piece > 0 {
                    line.push_str("\"\"");
                }
                line.push_str(part);
            }
            line.push('"');
        } else {
            line.push_str(field);
        }
    }
    debug_assert_eq!(line.len(), total);
    line
}
```

## Clippy, tests, benchmarks and build profiles
id: rust_tooling
minutes: 10
summary: Mark intent with attributes, test debug-only checks and time code without letting the optimizer delete it.
concepts: clippy, rustfmt, debug_assert, must_use, black_box, cfg, profiles, Miri

The language is half of professional Rust. The other half is a toolchain that every project uses the same way. This program touches the parts that show up in source code.

```rust
use std::hint::black_box;
use std::time::Instant;

/// Returns the mean of `values`, or `None` for an empty slice.
#[must_use]
pub fn mean(values: &[f64]) -> Option<f64> {
    debug_assert!(values.iter().all(|v| v.is_finite()), "mean expects finite values");
    if values.is_empty() {
        return None;
    }
    Some(values.iter().sum::<f64>() / values.len() as f64)
}

#[inline]
fn square(x: u64) -> u64 {
    x * x
}

#[deprecated(note = "use mean, which handles the empty slice")]
#[allow(dead_code)]
fn average(values: &[f64]) -> f64 {
    values.iter().sum::<f64>() / values.len() as f64
}

fn time<R>(label: &str, work: impl FnOnce() -> R) -> R {
    let start = Instant::now();
    let result = black_box(work());
    eprintln!("{label}: {:?}", start.elapsed());
    result
}

fn main() {
    assert_eq!(mean(&[1.0, 3.0]), Some(2.0));

    let n = black_box(2_000_000u64);
    let total = time("sum of squares", || (0..n).map(square).sum::<u64>());
    assert_eq!(total, (n - 1) * n / 2 * (2 * n - 1) / 3);

    let mode = if cfg!(debug_assertions) { "debug" } else { "release" };
    eprintln!("built in {mode} mode");
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn empty_slice_has_no_mean() {
        assert_eq!(mean(&[]), None);
    }

    #[test]
    #[should_panic(expected = "finite")]
    fn nan_is_rejected_in_debug_builds() {
        let _ = mean(&[f64::NAN]);
    }
}
```

**Attributes that state intent.** `#[must_use]` makes the compiler warn when a caller ignores the returned value. `#[deprecated]` warns at every use and prints your note. `#[inline]` permits inlining across crates for small functions, which matters for a library because generic code is always inlinable and plain functions are not. `#[allow(...)]` silences one lint in one place. Give a reason in a comment when you use it.

**Checks that cost nothing in release.** `debug_assert!` runs in debug builds and tests and disappears from optimized builds. Use it for preconditions that are too expensive to check in production. `cfg!(debug_assertions)` reads the same switch as a boolean. Integer overflow follows the same rule: it panics in debug builds and wraps in release builds, which is why chapter 1 introduced `checked_add` and its relatives for arithmetic that may overflow.

**Timing.** The optimizer removes work whose result is unused and precomputes work whose inputs are constants. `black_box` hides a value from it. Wrapping `n` keeps the sum from being folded at compile time, and wrapping the result keeps the loop alive. A single `Instant` measurement is still noisy. For decisions, use a benchmark harness such as Criterion, which warms up, repeats and reports a confidence interval, and always measure with `cargo run --release` or `cargo bench`. A debug build can be ten to a hundred times slower.

| Command | What it does | When |
|---|---|---|
| `cargo fmt` | Formats the code in the standard style | Before every commit |
| `cargo clippy -- -D warnings` | Hundreds of lints for correctness, idiom and performance | Before every commit, and in CI |
| `cargo test` | Unit tests, integration tests in `tests/` and examples in doc comments | Constantly |
| `cargo doc --open` | Builds the documentation from `///` comments | When you change a public item |
| `cargo bench` | Runs benchmarks in the `bench` profile | Before and after an optimization |
| `cargo +nightly miri test` | Interprets tests and reports undefined behavior | For every crate with `unsafe` |
| `cargo tree`, `cargo audit` | Shows the dependency graph and known vulnerabilities | When you add a dependency |

**Profiles and features.** `Cargo.toml` configures builds. `[profile.release]` can set `lto = true` and `codegen-units = 1` for more optimization and `debug = true` for symbols a profiler needs. A `[features]` table declares optional parts of a crate, and `#[cfg(feature = "serde")]` compiles code only when a user turns that feature on. A workspace groups several crates under one `Cargo.lock` and one target directory.

**Profiling.** Find the hot function before you change code. On Linux use `perf` with cargo-flamegraph. On macOS use Instruments or samply. The allocation counter from the previous lesson and a flame graph answer most performance questions.

Clippy is the fastest teacher of idiomatic Rust. It suggests `is_some_and` where you wrote `map_or(false, ...)`, flags a needless `clone` and points out an index loop that should be an iterator. Read each suggestion for a week and they become habits.

# 36 · Capstones: a thread pool and an LRU cache
Combine channels, trait objects and Drop into a worker pool, then join a hash map and an index-linked list into a constant-time cache.

## Share one job queue among worker threads
id: worker_pool_design
minutes: 11
summary: Send boxed closures through a channel to several workers and shut down by closing the channel and joining.
concepts: Box<dyn FnOnce>, mpsc, Arc<Mutex<Receiver>>, join, graceful shutdown

Starting a thread per task is wasteful when tasks are small and numerous. A pool starts a fixed number of workers once and feeds them jobs through a queue. Every piece has appeared earlier in the course. This lesson wires the pieces together inside `main`, and the lab packages them as a type.

```rust
use std::sync::{mpsc, Arc, Mutex};
use std::thread;

type Job = Box<dyn FnOnce() + Send + 'static>;

fn main() {
    let (sender, receiver) = mpsc::channel::<Job>();
    let receiver = Arc::new(Mutex::new(receiver));
    let (results, collected) = mpsc::channel();

    let workers: Vec<_> = (0..3)
        .map(|id| {
            let receiver = Arc::clone(&receiver);
            thread::spawn(move || {
                let mut done = 0;
                loop {
                    let job = receiver.lock().unwrap().recv();
                    match job {
                        Ok(job) => {
                            job();
                            done += 1;
                        }
                        Err(_) => return (id, done),
                    }
                }
            })
        })
        .collect();

    for n in 1..=20u64 {
        let results = results.clone();
        sender.send(Box::new(move || results.send(n * n).unwrap())).unwrap();
    }
    drop(sender);
    drop(results);

    let per_worker: Vec<(usize, u32)> = workers.into_iter().map(|w| w.join().unwrap()).collect();
    assert_eq!(per_worker.iter().map(|&(_, done)| done).sum::<u32>(), 20);
    assert_eq!(collected.iter().sum::<u64>(), 2870);
}
```

**A job is a boxed closure.** Different closures have different types and sizes, so the queue stores `Box<dyn FnOnce() + Send + 'static>`. `FnOnce` because each job runs once and may consume what it captured. `Send` because it travels to another thread. `'static` because the pool may outlive the scope that submitted it.

**One receiver, many workers.** An `mpsc` channel has a single consumer. The workers share it through `Arc<Mutex<Receiver<Job>>>`. A worker locks, takes one job and unlocks.

**Where the guard dies decides whether the pool is parallel.** In `let job = receiver.lock().unwrap().recv();` the guard is a temporary that is dropped at the end of the statement, before `job()` runs. Other workers can fetch their own jobs while this one works. Write the loop as `while let Ok(job) = receiver.lock().unwrap().recv() { job(); }` and the temporary lives until the end of the loop body. The lock is then held during the job, and the pool runs one job at a time while looking correct in every test that checks only results.

**Shutdown is dropping the sender.** When the last sender is dropped and the queue is empty, `recv` returns `Err`, each worker leaves its loop and `join` returns. Jobs that were already queued still run, because `recv` reports disconnection only after the queue is drained. This is the same rule that ended the receiver loops in chapter 20. Here the workers return how many jobs they ran, and the counts add up to 20 whatever the scheduling was.

**Results come back through another channel.** Each job owns a clone of the `results` sender. Dropping the original after submission means the `collected` iterator ends when the last job has finished.

A panic inside a job would kill its worker and leave the pool one thread short. Production pools wrap the call in `catch_unwind` from chapter 30. Rayon and Tokio go further and give each worker its own queue plus work stealing, which removes the contended mutex.

## Build a thread pool that shuts down cleanly
id: thread_pool
summary: Package workers, a job channel and a Drop impl that finishes queued work and joins every thread.
difficulty: hard
minutes: 30
concepts: thread pool, Drop, Option::take, JoinHandle, Box<dyn FnOnce>, mpsc

Implement `ThreadPool`:

- `new(size)` starts `size` worker threads. `size` is at least 1.
- `execute(&self, job)` queues a closure. Any closure that is `FnOnce() + Send + 'static` is accepted.
- Dropping the pool lets the workers finish every job that was queued, then joins all of them. When `drop` returns, no job is running or pending.

Jobs must run in parallel: with `size` workers, `size` jobs can be in progress at the same moment. The grader submits `size` jobs that each wait until all of them have started, which succeeds only if they overlap. It then queues many small jobs, drops the pool and checks that every job ran, that no job ran on the submitting thread and that at most `size` threads were used.

### Hints
- Hold the sender as Option<Sender<Job>> and the workers as Vec<JoinHandle<()>>. In Drop, take the sender to close the channel, then join each handle.
- A worker's loop is the one from the lesson. Fetch the job in its own statement so the mutex guard is released before the job runs.
- Drop for a struct runs before its fields are dropped, so the sender is still alive unless you take it yourself.

### Starter
```rust
use std::sync::{mpsc, Arc, Mutex};
use std::thread::{self, JoinHandle};

type Job = Box<dyn FnOnce() + Send + 'static>;

struct ThreadPool {
    sender: Option<mpsc::Sender<Job>>,
    workers: Vec<JoinHandle<()>>,
}

impl ThreadPool {
    fn new(size: usize) -> ThreadPool {
        ThreadPool { sender: None, workers: Vec::new() }
    }

    fn execute<F>(&self, job: F)
    where
        F: FnOnce() + Send + 'static,
    {
    }
}
```

### Solution
```rust
use std::sync::{mpsc, Arc, Mutex};
use std::thread::{self, JoinHandle};

type Job = Box<dyn FnOnce() + Send + 'static>;

struct ThreadPool {
    sender: Option<mpsc::Sender<Job>>,
    workers: Vec<JoinHandle<()>>,
}

impl ThreadPool {
    fn new(size: usize) -> ThreadPool {
        let (sender, receiver) = mpsc::channel::<Job>();
        let receiver = Arc::new(Mutex::new(receiver));
        let workers = (0..size)
            .map(|_| {
                let receiver = Arc::clone(&receiver);
                thread::spawn(move || loop {
                    let job = receiver.lock().unwrap().recv();
                    match job {
                        Ok(job) => job(),
                        Err(_) => break,
                    }
                })
            })
            .collect();
        ThreadPool { sender: Some(sender), workers }
    }

    fn execute<F>(&self, job: F)
    where
        F: FnOnce() + Send + 'static,
    {
        let sender = self.sender.as_ref().expect("the pool is shutting down");
        sender.send(Box::new(job)).expect("no worker is running");
    }
}

impl Drop for ThreadPool {
    fn drop(&mut self) {
        drop(self.sender.take());
        for worker in self.workers.drain(..) {
            let _ = worker.join();
        }
    }
}
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def reference(size, jobs):
    return [sum(j * j for j in jobs), len(jobs) + size, [True, True, True]]


def cases():
    return [{"size": s, "jobs": j} for s, j in [
        (4, [1, 2, 3]), (1, []), (1, [5]), (2, list(range(100))), (8, list(range(1, 2001))), (3, [7] * 500),
        (16, [9, 9]), (5, list(range(0, 3000, 3)))]]


def build():
    return Problem(slug="thread_pool", title="Build a thread pool that shuts down cleanly", difficulty="hard",
                   summary="thread pool, Drop, Option::take, JoinHandle, Box<dyn FnOnce>, mpsc", params=["size", "jobs"],
                   reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let size: usize = gym_io::arg(args, 0);
        let jobs: Vec<u64> = gym_io::arg(args, 1);
        gym_io::timed(move || {
            use std::collections::HashSet;
            use std::sync::atomic::{AtomicU64, AtomicUsize, Ordering};
            use std::sync::{Arc, Condvar, Mutex};
            use std::time::{Duration, Instant};

            let total = Arc::new(AtomicU64::new(0));
            let ran = Arc::new(AtomicUsize::new(0));
            let threads = Arc::new(Mutex::new(HashSet::new()));
            let caller = std::thread::current().id();
            let pool = ThreadPool::new(size);

            // Each of these waits until all `size` of them have started, which needs `size` workers at once.
            let started = Arc::new((Mutex::new(0usize), Condvar::new()));
            let overlapped = Arc::new(AtomicUsize::new(0));
            let deadline = Instant::now() + Duration::from_secs(3);
            for _ in 0..size {
                let (started, overlapped) = (Arc::clone(&started), Arc::clone(&overlapped));
                let (ran, threads) = (Arc::clone(&ran), Arc::clone(&threads));
                pool.execute(move || {
                    let (count, changed) = &*started;
                    let mut count = count.lock().unwrap();
                    *count += 1;
                    changed.notify_all();
                    let (_count, wait) = changed.wait_timeout_while(count, deadline.saturating_duration_since(Instant::now()), |n| *n < size).unwrap();
                    if !wait.timed_out() {
                        overlapped.fetch_add(1, Ordering::SeqCst);
                    }
                    threads.lock().unwrap().insert(std::thread::current().id());
                    ran.fetch_add(1, Ordering::SeqCst);
                });
            }
            for &job in &jobs {
                let (total, ran, threads) = (Arc::clone(&total), Arc::clone(&ran), Arc::clone(&threads));
                // A job may own non-Copy data and consume it: FnOnce.
                let label = job.to_string();
                pool.execute(move || {
                    let value: u64 = label.parse().unwrap();
                    drop(label);
                    total.fetch_add(value * value, Ordering::SeqCst);
                    threads.lock().unwrap().insert(std::thread::current().id());
                    ran.fetch_add(1, Ordering::SeqCst);
                });
            }
            drop(pool);

            // Everything must be finished the moment drop returns.
            let finished = ran.load(Ordering::SeqCst);
            let threads = threads.lock().unwrap();
            let off_caller = !threads.contains(&caller);
            let parallel = overlapped.load(Ordering::SeqCst) == size;
            (total.load(Ordering::SeqCst), finished, (off_caller, threads.len() <= size, parallel))
        })
    }));
}
```

### Editorial
`new` is the lesson's setup moved into a constructor: one channel, the receiver behind `Arc<Mutex<_>>`, and `size` threads running the same loop. The job is fetched in its own `let` statement, so the lock is released before `job()` runs and the workers overlap. The grader's first batch of jobs proves it. With the lock held across the job, the first job would wait for the others to start until its timeout expires.

`execute` boxes the closure and sends it. The generic parameter means callers pass any closure directly, and the pool erases its type at the channel.

`Drop` is the part that makes the type safe to use. The order matters. First the sender is taken out of its `Option` and dropped, which closes the channel. Each worker drains what is left, sees the disconnect and returns. Then every handle is joined. If the joins came first, the workers would wait for jobs forever and `drop` would hang, because a struct's fields are dropped only after its `Drop::drop` returns. `Option::take` is the standard way to give up a field early from `&mut self`.

`drain(..)` moves the handles out of the vector so that `join`, which consumes a handle, can be called. Join errors are ignored: a worker that panicked has already stopped, and panicking again inside `drop` could abort the process.

Because `drop` joins, a caller can rely on a simple rule: once the pool is gone, all the work is done. The harness reads its counters right after `drop(pool)` with no further waiting.

What this pool lacks is what real ones add: a result handle per job, isolation of a panicking job with `catch_unwind`, a bounded queue for backpressure like the one in chapter 31, and per-worker queues with stealing.

```rust
use std::sync::{mpsc, Arc, Mutex};
use std::thread::{self, JoinHandle};

type Job = Box<dyn FnOnce() + Send + 'static>;

struct ThreadPool {
    sender: Option<mpsc::Sender<Job>>,
    workers: Vec<JoinHandle<()>>,
}

impl ThreadPool {
    fn new(size: usize) -> ThreadPool {
        let (sender, receiver) = mpsc::channel::<Job>();
        let receiver = Arc::new(Mutex::new(receiver));
        let workers = (0..size)
            .map(|_| {
                let receiver = Arc::clone(&receiver);
                thread::spawn(move || loop {
                    let job = receiver.lock().unwrap().recv();
                    match job {
                        Ok(job) => job(),
                        Err(_) => break,
                    }
                })
            })
            .collect();
        ThreadPool { sender: Some(sender), workers }
    }

    fn execute<F>(&self, job: F)
    where
        F: FnOnce() + Send + 'static,
    {
        let sender = self.sender.as_ref().expect("the pool is shutting down");
        sender.send(Box::new(job)).expect("no worker is running");
    }
}

impl Drop for ThreadPool {
    fn drop(&mut self) {
        drop(self.sender.take());
        for worker in self.workers.drain(..) {
            let _ = worker.join();
        }
    }
}
```

## A doubly linked list in a vector
id: index_links
minutes: 11
summary: Link nodes by index inside one Vec to get constant-time unlink and move-to-front without Rc or unsafe.
concepts: index links, doubly linked list, sentinel, arena, O(1) reordering

A doubly linked list lets you remove a node from the middle in constant time when you already know where it is. In Rust, two nodes that point at each other cannot both be owned boxes. The options are `Rc<RefCell<_>>` with weak back links as in chapter 9, raw pointers with `unsafe` as in the deque of chapter 29, or the one professionals reach for first: keep every node in a `Vec` and link them by index.

```rust
const NIL: usize = usize::MAX;

struct Node {
    key: u32,
    prev: usize,
    next: usize,
}

struct Order {
    nodes: Vec<Node>,
    head: usize,
    tail: usize,
}

impl Order {
    fn new() -> Order {
        Order { nodes: Vec::new(), head: NIL, tail: NIL }
    }

    fn push_front(&mut self, key: u32) -> usize {
        let at = self.nodes.len();
        self.nodes.push(Node { key, prev: NIL, next: NIL });
        self.link_front(at);
        at
    }

    fn link_front(&mut self, at: usize) {
        self.nodes[at].prev = NIL;
        self.nodes[at].next = self.head;
        if self.head != NIL {
            self.nodes[self.head].prev = at;
        } else {
            self.tail = at;
        }
        self.head = at;
    }

    fn unlink(&mut self, at: usize) {
        let (prev, next) = (self.nodes[at].prev, self.nodes[at].next);
        if prev != NIL {
            self.nodes[prev].next = next;
        } else {
            self.head = next;
        }
        if next != NIL {
            self.nodes[next].prev = prev;
        } else {
            self.tail = prev;
        }
    }

    fn touch(&mut self, at: usize) {
        self.unlink(at);
        self.link_front(at);
    }

    fn keys(&self) -> Vec<u32> {
        let mut out = Vec::new();
        let mut at = self.head;
        while at != NIL {
            out.push(self.nodes[at].key);
            at = self.nodes[at].next;
        }
        out
    }

    fn oldest(&self) -> Option<u32> {
        (self.tail != NIL).then(|| self.nodes[self.tail].key)
    }
}

fn main() {
    let mut order = Order::new();
    let one = order.push_front(1);
    let two = order.push_front(2);
    let three = order.push_front(3);
    assert_eq!(order.keys(), [3, 2, 1]);
    assert_eq!(order.oldest(), Some(1));

    order.touch(one);
    assert_eq!(order.keys(), [1, 3, 2]);
    assert_eq!(order.oldest(), Some(2));

    order.touch(one);
    order.touch(two);
    assert_eq!(order.keys(), [2, 1, 3]);

    order.unlink(three);
    assert_eq!(order.keys(), [2, 1]);
    assert_eq!(order.oldest(), Some(1));
}
```

**Indices are the pointers.** `prev` and `next` are positions in `nodes`, and `NIL` plays the role of null. The vector owns every node, so there is one owner, no reference counting and no lifetime to track. The borrow checker sees plain integer fields and is satisfied.

**Every operation is a constant number of index writes.** `unlink` reads the two neighbours of a node and makes them point at each other. If there is no previous node, the removed node was the head, and the head moves. The tail is handled the same way. `link_front` is the mirror image. `touch` is one after the other and moves any node to the front without looking at the rest of the list.

**Memory behaviour is good.** All nodes sit in one allocation, close together, and an index is half the size of a pointer when you store it as `u32`. Linked lists built from separate boxes scatter nodes across the heap.

**What you give up.** An index can outlive the node it named. After `order.unlink(three)` the slot still exists and `three` still indexes it. Nothing stops a later `touch(three)` from relinking a node the program considers removed. Indices trade the compiler's dangling-reference check for a logic rule you must keep yourself. The generational arena in chapter 27 adds a runtime check for exactly this. In the lab that follows, a hash map is the only holder of indices, and it is updated in the same method that changes the list, which keeps the rule easy to see.

This layout is how graphs, trees with parent links, intrusive queues and entity systems are usually written in Rust. When you find yourself reaching for `Rc<RefCell<Node>>`, try indices first.

## Build an LRU cache with constant-time operations
id: lru_cache
summary: Combine a hash map with an index-linked list so that get and put run in constant time and evict the least recently used key.
difficulty: hard
minutes: 35
concepts: LRU cache, HashMap, index links, eviction, slot reuse

An LRU cache holds a limited number of entries and evicts the one that was used least recently. Implement `LruCache` for `u32` keys and values:

- `new(capacity)`, with a capacity of at least 1.
- `get(&mut self, key) -> Option<u32>` returns the value and marks the key as most recently used.
- `put(&mut self, key, value) -> Option<u32>` inserts or updates the value and marks the key as most recently used. If the insertion of a new key exceeds the capacity, it evicts the least recently used key and returns that key. In every other case it returns `None`.

Both operations must run in constant time on average. The largest test performs 200,000 operations on a cache of 50,000 entries, which a linear scan per operation cannot finish in time.

With capacity 2: `put(1, 10)`, `put(2, 20)`, `get(1)` returns 10, `put(3, 30)` evicts key 2, `get(2)` returns `None`.

### Hints
- Keep a HashMap from key to node index and a Vec of nodes with prev and next indices, as in the lesson. The front of the list is the most recent key.
- get and an updating put both unlink the node and link it at the front.
- When the cache is full, reuse the tail node's slot for the new entry: remove the old key from the map, overwrite key and value, move the node to the front and insert the new key into the map.

### Starter
```rust
use std::collections::HashMap;

struct LruCache {
    capacity: usize,
    map: HashMap<u32, usize>,
}

impl LruCache {
    fn new(capacity: usize) -> LruCache {
        LruCache { capacity, map: HashMap::new() }
    }

    fn get(&mut self, key: u32) -> Option<u32> {
        None
    }

    fn put(&mut self, key: u32, value: u32) -> Option<u32> {
        None
    }
}
```

### Solution
```rust
use std::collections::HashMap;

const NIL: usize = usize::MAX;

struct Node {
    key: u32,
    value: u32,
    prev: usize,
    next: usize,
}

struct LruCache {
    capacity: usize,
    map: HashMap<u32, usize>,
    nodes: Vec<Node>,
    head: usize,
    tail: usize,
}

impl LruCache {
    fn new(capacity: usize) -> LruCache {
        LruCache {
            capacity,
            map: HashMap::with_capacity(capacity),
            nodes: Vec::with_capacity(capacity),
            head: NIL,
            tail: NIL,
        }
    }

    fn unlink(&mut self, at: usize) {
        let (prev, next) = (self.nodes[at].prev, self.nodes[at].next);
        if prev != NIL {
            self.nodes[prev].next = next;
        } else {
            self.head = next;
        }
        if next != NIL {
            self.nodes[next].prev = prev;
        } else {
            self.tail = prev;
        }
    }

    fn link_front(&mut self, at: usize) {
        self.nodes[at].prev = NIL;
        self.nodes[at].next = self.head;
        if self.head != NIL {
            self.nodes[self.head].prev = at;
        } else {
            self.tail = at;
        }
        self.head = at;
    }

    fn get(&mut self, key: u32) -> Option<u32> {
        let at = *self.map.get(&key)?;
        self.unlink(at);
        self.link_front(at);
        Some(self.nodes[at].value)
    }

    fn put(&mut self, key: u32, value: u32) -> Option<u32> {
        if let Some(&at) = self.map.get(&key) {
            self.nodes[at].value = value;
            self.unlink(at);
            self.link_front(at);
            return None;
        }
        if self.nodes.len() < self.capacity {
            let at = self.nodes.len();
            self.nodes.push(Node { key, value, prev: NIL, next: NIL });
            self.link_front(at);
            self.map.insert(key, at);
            return None;
        }
        let at = self.tail;
        let evicted = self.nodes[at].key;
        self.map.remove(&evicted);
        self.unlink(at);
        self.nodes[at].key = key;
        self.nodes[at].value = value;
        self.link_front(at);
        self.map.insert(key, at);
        Some(evicted)
    }
}
```

### Files
```python file=problem.py
from collections import OrderedDict

from gymkit.spec import Problem


def reference(capacity, ops):
    cache, out = OrderedDict(), []
    for op, key, value in ops:
        if op == 0:
            if key in cache:
                cache.move_to_end(key)
                out.append(cache[key])
            else:
                out.append(-1)
        else:
            evicted = -1
            if key in cache:
                cache.move_to_end(key)
            elif len(cache) == capacity:
                evicted, _ = cache.popitem(last=False)
            cache[key] = value
            out.append(evicted)
    return out


def generated(count, keys, seed):
    ops, state = [], seed
    for _ in range(count):
        state = (state * 1103515245 + 12345) % 2**31
        ops.append(((state >> 16) % 3 != 0, (state >> 3) % keys, state % 1000))
    return [(int(op), key, value) for op, key, value in ops]


def cases():
    return [{"capacity": c, "ops": o} for c, o in [
        (2, [(1, 1, 10), (1, 2, 20), (0, 1, 0), (1, 3, 30), (0, 2, 0), (0, 3, 0)]),
        (1, []), (1, [(0, 5, 0), (1, 5, 1), (1, 5, 2), (0, 5, 0), (1, 6, 3), (0, 5, 0), (0, 6, 0)]),
        (2, [(1, 1, 1), (1, 2, 2), (1, 1, 9), (1, 3, 3), (0, 1, 0), (0, 2, 0), (1, 4, 4), (0, 3, 0)]),
        (3, [(1, 1, 1), (1, 2, 2), (1, 3, 3), (0, 1, 0), (0, 2, 0), (1, 4, 4), (1, 5, 5), (0, 3, 0), (0, 1, 0), (0, 2, 0)]),
        (3, [(1, 0, 0), (1, 4294967295, 4294967295), (0, 0, 0), (0, 4294967295, 0)]),
        (4, generated(3000, 9, 7)), (64, generated(20000, 200, 11)), (50000, generated(200000, 80000, 3))]]


def build():
    return Problem(slug="lru_cache", title="Build an LRU cache with constant-time operations", difficulty="hard",
                   summary="LRU cache, HashMap, index links, eviction, slot reuse", params=["capacity", "ops"],
                   reference=reference, functional_cases=cases)
```
```rust file=rust/harness.rs
mod gym_io;
include!("solution.rs");

fn main() {
    std::process::exit(gym_io::serve(|args| {
        let capacity: usize = gym_io::arg(args, 0);
        let ops: Vec<(i32, u32, u32)> = gym_io::arg(args, 1);
        gym_io::timed(move || {
            let mut cache = LruCache::new(capacity);
            ops.iter().map(|&(op, key, value)| {
                let result = if op == 0 { cache.get(key) } else { cache.put(key, value) };
                result.map_or(-1, i64::from)
            }).collect::<Vec<i64>>()
        })
    }));
}
```

### Editorial
Two structures answer two different questions. The hash map answers "where is this key?" in constant time. The linked list answers "which key was used least recently?" in constant time, because the order of the list is the order of use and the answer is always the tail. Neither can do the other's job efficiently. Each map value is an index into the node vector, which ties the two together.

`get` looks up the index, moves that node to the front and returns its value. The `?` returns `None` for a missing key before anything is touched.

`put` has three cases. An existing key is updated and moved to the front. A new key in a cache with room gets a fresh node at the end of the vector. A new key in a full cache reuses the tail node: the old key leaves the map, the node's contents are overwritten, the node moves to the front and the new key enters the map with the same index. The vector never grows beyond the capacity and no node is ever freed, so there is no free list to manage.

In every case the map and the list are updated within one method, and no index leaves the struct. That is how the "indices can dangle" risk from the lesson is contained: the invariant "the map holds exactly the indices of linked nodes" is local to this `impl` block.

`*self.map.get(&key)?` copies the index out of the map, which ends the borrow of `self.map` before the calls that need `&mut self`. Holding the reference from `get` across `self.unlink(at)` would not compile.

The values here are `Copy`. For a generic `LruCache<K, V>` the node would own `K` and `V`, the map would need its own copy of the key or a hash of it, and `get` would return `Option<&V>`. The lru crate does this with raw pointers to avoid storing each key twice. The structure is the same.

```rust
use std::collections::HashMap;

const NIL: usize = usize::MAX;

struct Node {
    key: u32,
    value: u32,
    prev: usize,
    next: usize,
}

struct LruCache {
    capacity: usize,
    map: HashMap<u32, usize>,
    nodes: Vec<Node>,
    head: usize,
    tail: usize,
}

impl LruCache {
    fn new(capacity: usize) -> LruCache {
        LruCache {
            capacity,
            map: HashMap::with_capacity(capacity),
            nodes: Vec::with_capacity(capacity),
            head: NIL,
            tail: NIL,
        }
    }

    fn unlink(&mut self, at: usize) {
        let (prev, next) = (self.nodes[at].prev, self.nodes[at].next);
        if prev != NIL {
            self.nodes[prev].next = next;
        } else {
            self.head = next;
        }
        if next != NIL {
            self.nodes[next].prev = prev;
        } else {
            self.tail = prev;
        }
    }

    fn link_front(&mut self, at: usize) {
        self.nodes[at].prev = NIL;
        self.nodes[at].next = self.head;
        if self.head != NIL {
            self.nodes[self.head].prev = at;
        } else {
            self.tail = at;
        }
        self.head = at;
    }

    fn get(&mut self, key: u32) -> Option<u32> {
        let at = *self.map.get(&key)?;
        self.unlink(at);
        self.link_front(at);
        Some(self.nodes[at].value)
    }

    fn put(&mut self, key: u32, value: u32) -> Option<u32> {
        if let Some(&at) = self.map.get(&key) {
            self.nodes[at].value = value;
            self.unlink(at);
            self.link_front(at);
            return None;
        }
        if self.nodes.len() < self.capacity {
            let at = self.nodes.len();
            self.nodes.push(Node { key, value, prev: NIL, next: NIL });
            self.link_front(at);
            self.map.insert(key, at);
            return None;
        }
        let at = self.tail;
        let evicted = self.nodes[at].key;
        self.map.remove(&evicted);
        self.unlink(at);
        self.nodes[at].key = key;
        self.nodes[at].value = value;
        self.link_front(at);
        self.map.insert(key, at);
        Some(evicted)
    }
}
```
