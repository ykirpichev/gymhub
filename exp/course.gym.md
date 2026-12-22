---
id: rattle
title: Rattle
publish: upload
langs: rattle
gpu: false
---

Trial.

# 1 · Trial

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

## From a sentence to a contract
id: cw_c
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
id: lf_c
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
    ensures { result ≡ days - grace }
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
    return Problem(slug="lf_c", title='Write the contract of a late fee', difficulty="hard",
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
    ensures { result ≡ days - grace }
{
    if days <= grace {
        return 0;
    }
    let late = days - grace;
    if late < 30 { late } else { 30 }
}
```

## From a sentence to a contract
id: cw_d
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
id: lf_d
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
    ensures { ((days ≤ grace) → (result ≡ 0)) × ((grace < days) → (result ≡ min (days - grace) 30)) }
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
    return Problem(slug="lf_d", title='Write the contract of a late fee', difficulty="hard",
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
    ensures { ((days ≤ grace) → (result ≡ 0)) × ((grace < days) → (result ≡ min (days - grace) 30)) }
{
    if days <= grace {
        return 0;
    }
    let late = days - grace;
    if late < 30 { late } else { 30 }
}
```
