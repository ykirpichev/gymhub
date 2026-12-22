---
id: rattle
title: Rattle
publish: upload
langs: rattle
gpu: false
---

Trial.

# 1 · Trial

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

**A lifetime changes nothing at run time.** It is a statement about the program that the compiler checks, much like a contract. More examples: [lifetimes in the Rust course](https://gymhub.dev/gyms/rust).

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

## From a sentence to a contract
id: cw_a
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

**Test a weak version.** Write only `ensures { result ≤ guests }`. `seat` still passes, and `enough_room` fails. The checker shows a value such as `solve.result = 0` that the clause allows, though 4 is right. A body that seats nobody would keep this promise too.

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
id: lf_a
difficulty: hard
minutes: 18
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
    ensures { result ≤ 30 }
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
    return Problem(slug="lf_a", title='Write the contract of a late fee', difficulty="hard",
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
    ensures { result ≤ 30 }
{
    if days <= grace {
        return 0;
    }
    let late = days - grace;
    if late < 30 { late } else { 30 }
}
```

## From a sentence to a contract
id: cw_b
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

**Test a weak version.** Write only `ensures { result ≤ guests }`. `seat` still passes, and `enough_room` fails. The checker shows a value such as `solve.result = 0` that the clause allows, though 4 is right. A body that seats nobody would keep this promise too.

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
id: lf_b
difficulty: hard
minutes: 18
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
    requires { grace ≤ days }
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
    return Problem(slug="lf_b", title='Write the contract of a late fee', difficulty="hard",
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
    requires { grace ≤ days }
    ensures { result ≡ min (days - grace) 30 }
{
    if days <= grace {
        return 0;
    }
    let late = days - grace;
    if late < 30 { late } else { 30 }
}
```
