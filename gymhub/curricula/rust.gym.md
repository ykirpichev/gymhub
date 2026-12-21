---
id: rust
title: Rust
publish: upload
langs: rust
gpu: false
order: 2.3
---

Learn Rust with runnable Cargo examples and 16 coding exercises. Practice ownership, borrowing, lifetimes and traits as you build a command-line word counter. Start with functions and numbers, then work with UTF-8 strings, collections, error handling and threads. The exercises use Rust 2021 and the standard library.

- [The Rust Programming Language](https://doc.rust-lang.org/book/): Language concepts and larger examples.
- [Standard library](https://doc.rust-lang.org/std/): Search for a type or method, such as u8, str or split_once.
- [Rust by Example](https://doc.rust-lang.org/rust-by-example/): Edit and run short programs online.
- [Rustlings](https://rustlings.rust-lang.org/): Additional compiler-guided practice.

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

**Make the compiler explain a semicolon.** Put a semicolon after `width * height` and run `cargo check`. The diagnostic contains `expected i32, found ()`. A semicolon turns that expression into a statement and discards its value. A block with no final expression produces `()`, called unit. Remove the semicolon or write `return width * height;`. Run `cargo fmt` to format the file.

Each lesson has a complete program. Reuse this project or run the program in the [Rust Playground](https://play.rust-lang.org/). The graded exercises supply `main`, so keep the given function signature and edit its body. All examples use Rust 2021 and the standard library.

## Mutation, shadowing and scope
id: bindings
minutes: 6
summary: Use mut to change a binding and a new let to introduce a name, even one of a different type.
concepts: let, mut, const, blocks, shadowing, tuples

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

`let mut elapsed = 58;` creates one mutable integer. `elapsed += 5;` assigns 63 to that same variable. Take out `mut` and Rust rejects the assignment. A `const` has an explicit type and a value the compiler can evaluate. It can live outside a function.

`split(63)` returns the tuple `(1, 3)`. The operator `/` divides integers and `%` gives the remainder. A tuple groups a fixed number of values whose types can differ. For example, `(42, true)` can have type `(i32, bool)`. Read a field by position, starting at `.0`, or unpack both fields with a pattern such as `let (minutes, seconds) = pair;`. A one-element tuple needs a comma, as in `(3,)`.

The inner `let seconds` reads the outer integer on its right-hand side. `format!` creates a `String`, and `:02` pads to at least two digits with zeros. Inside the braces the name now refers to `"03"`. This is **shadowing**. The inner name goes out of scope at `}`, so the next assertion sees the integer 3 again.

The last expression in the block supplies `label`. The semicolon **after** the closing brace ends the surrounding `let` statement. `:?` asks for the debug representation of the tuple. The output is `(1, 3) -> 1:03`.

## Integer widths, division and floats
id: numbers
minutes: 10
summary: Choose a numeric type, convert before arithmetic and specify how to handle overflow.
concepts: i32, u8, usize, f64, casts, overflow, division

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

Read each `match` arm as `pattern => expression`. The first matching arm wins. February in 1900 matches the pattern `2`, fails the guard `if leap` and reaches the next arm. The vertical bar separates alternatives in a pattern. The inclusive range catches the remaining valid months. The wildcard `_` handles everything else. Remove it and the compiler lists uncovered values.

Zero here is an agreed marker for an invalid month. Later we'll give that case its own type with `Option`.

## Bytes, characters and bit operations
id: rust_bytes
minutes: 7
summary: Read numeric literals in different bases and isolate fields using shifts and masks.
concepts: u8, char, bool, binary, hexadecimal, bitwise operators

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

Try adding `println!("{name}");` after the call to `finish`. The compiler reports a borrow of a moved value. The diagnostic points both to the move and to the later use. If you need to keep using the edited string under the same name, write `let name = finish(name);`.

Here `&String` makes the borrow visible alongside its owned type. A more flexible parameter for reading text is `&str`. It accepts a view into a string as well as a literal. The text chapter shows why.

## Shared references and mutable slices
id: first_reading
minutes: 9
summary: Borrow a contiguous region as &[T] for reading or &mut [T] for editing.
concepts: slices, references, mutable borrows, dereferencing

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

**Reproduce a borrow conflict.** Move the first assertion below `double`. The shared reference would have to survive an overlapping mutable borrow. Keep its last use before the edit or take a fresh slice after it. For simultaneous edits to disjoint regions, `numbers.split_at_mut(2)` returns two mutable slices.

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

## Grow, sort and shorten a vector
id: rust_vec
minutes: 8
summary: Choose Vec<T> for variable length and use slice methods for operations that keep the length fixed.
concepts: Vec, push, pop, retain, dedup, sort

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

Byte 4 is inside `é`. `&word[..4]` would panic and `word.get(..4)` reports the invalid range as `None`. An integer index like `word[3]` is a compile error. Choose the unit you need. `as_bytes()[3]` gives 195. `chars().nth(3)` gives `Some('é')`. The latter walks the preceding characters.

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

## Parsing and returning Result
id: rust_result
minutes: 10
summary: Distinguish missing text from malformed numbers and propagate errors with the question mark operator.
concepts: Result, parse, map_err, ok_or, question mark, errors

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

# 6 · Iterators and collections
Transform a sequence, count words and choose a collection by the operations you need.

## Closures and iterator pipelines
id: rust_iterators
minutes: 10
summary: Track the item type through iter, copied, filter and map, then drive the iterator with a consumer.
concepts: Iterator, closures, iter, map, filter, collect, fold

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

## Maps, sets and queues
id: rust_collections
minutes: 10
summary: Use entry for counting, a set for membership and a deque for a queue.
concepts: HashMap, BTreeMap, HashSet, VecDeque, entry, collections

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

With two possible sources, `'a` tells the caller that both inputs must stay valid for as long as it uses the returned reference. Replace `answer.to_owned()` with `answer` and the last assertion fails to compile. Even though apple sorts first, the signature permits either result and `b` is dropped at the inner brace. A lifetime annotation describes a relationship. It cannot keep a local variable alive.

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

# 8 · Modules, tests and files
Organize a small crate, test its public functions and handle file paths without splitting strings by hand.

## Crates, modules and unit tests
id: rust_modules
minutes: 9
summary: Control visibility with pub and run unit tests beside the functions they exercise.
concepts: Cargo, crate, mod, use, pub, tests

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

`mod names { ... }` creates a module. Items are private by default. The parent can call `names::cleaned` because it is public. Calling `names::valid` from `main` fails because `valid` is private to the module and its descendants. The nested tests can use both functions.

`crate::` begins at the crate root. `super::` begins in the parent module and `self::` in the current module. `use super::*;` brings the accessible names in the parent into the test module.

**Run both paths.** Use `cargo run` to exercise `main` and `cargo test` for the function marked `#[test]`. The test module is compiled only for tests because of `#[cfg(test)]`. Change `!s.is_empty()` to `true` and run `cargo test` again. The assertion for the empty name now identifies the regression.

**Move the module to a file.** Copy everything inside the outer `mod names` braces to `src/names.rs`. Replace the original block in `src/main.rs` with `mod names;`. Keep the import and `main` unchanged. The module path stays the same.

## Path, PathBuf and std::fs
id: rust_paths
minutes: 8
summary: Use Path for borrowed paths, PathBuf for owned paths and std::fs for file operations that can fail.
concepts: Path, PathBuf, OsStr, fs, io::Result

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

## Scoped threads, locks and channels
id: scoped_workers
minutes: 12
summary: Borrow local data within a thread scope or move an owned value to a worker and receive a result.
concepts: threads, Send, Sync, Arc, Mutex, channels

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
