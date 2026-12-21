---
id: python
title: Python
publish: upload
langs: python
gpu: false
order: 2.2
---

Learn Python functions, collections, file parsing, generators and testing. Use the standard library to build and test a small reservation system.

# 1 · Variables, functions and conditions
Follow an expression from named inputs to a returned value.

## Variables and your first Python function
id: first_ticket
minutes: 6
summary: Run an expression, name its result and return it to a caller.
concepts: Python, functions, integers

Assign values to two variables, then use `*` to multiply them. This example uses whole cents so that the result stays an integer. Try these three lines in a Python 3 interpreter or follow them by hand.

```python
price = 750
seats = 2
print(price * seats)
```

The first line binds the name `price` to 750. The second binds `seats` to 2. The last line prints 1500. Change `seats` to 3 and run the last line again. The old output stays on screen and a new line shows 2250.

A **function** gives this calculation a name and declares what the caller supplies. The colon starts the body. Indent each line in the body by four spaces.

```python
def total(price, seats):
    subtotal = price * seats
    return subtotal

bill = total(750, 2)
print(bill + 100)
```

`return` hands a value back to the caller. The new line prints 1600 because the caller added a 100-cent booking fee. In the coding labs, complete the supplied `solve` function. The grader calls it with different inputs and checks what it returns. You don’t need to read from the keyboard.

**Predict** · If you replace `return subtotal` with `print(subtotal)`, what happens?

<details><summary>Show the reasoning</summary>

The function prints 1500 and reaches its end. Python returns `None` implicitly. Adding 100 to `None` raises a `TypeError` because the caller needs a number.

</details>

## Read the return value
id: return_value
difficulty: easy
minutes: 2
concepts: functions, return

What number is stored in `bill`?

```python
def charge(price, seats):
    print(seats)
    return price * seats + 50

bill = charge(600, 3)
```

### Answer
- 1850

### Explanation
The call prints 3. The expression returned to the caller is 600 × 3 + 50, so `bill` holds 1850.

## Use a condition to charge a fee once
id: fee_rule
minutes: 5
summary: Choose a branch and test a boundary with if and return.
concepts: conditions, comparisons, booleans

An empty order costs zero. Charge a booking fee once for every nonempty order, regardless of seat count.

```python
def charge(price, seats):
    if seats == 0:
        return 0
    return price * seats + 100
```

`==` compares values. `=` binds a name. The indented return runs only when the comparison is true. A return ends the call immediately. When seats are positive, execution reaches the last line.

Use `<` for “less than” and `<=` for “at most”. Join conditions with `and` when both must hold, or `or` when either can pass. For example, `0 < seats <= available` checks both ends of a valid reservation.

**Predict** · Does a group of 5 fit when exactly 5 seats remain?

<details><summary>Show the reasoning</summary>

Yes. The lower bound is strict and the upper bound permits equality. Testing one below, exactly at and one above a limit is a useful habit.

</details>

## Calculate the box office charge
id: ticket_charge
difficulty: easy
minutes: 8
concepts: integers, conditions, functions

Return the price in cents for a nonnegative number of seats. An empty order costs 0. Otherwise, charge `price` per seat and a single 100-cent fee. Waive the fee for groups of **six or more**. All inputs are nonnegative integers.

Two tickets at 750 cost 1600. Six at 750 cost 4500.

### Hints
- Start with the subtotal for any order.
- Which seat counts pay the fee? Use a chained comparison.

### Starter
```python
def solve(price, seats):
    pass
```

### Solution
```python
def solve(price, seats):
    subtotal = price * seats
    if 0 < seats < 6:
        return subtotal + 100
    return subtotal
```

### Tests
```python
solve(750, 2) == 1600
solve(750, 0) == 0
solve(750, 6) == 4500
solve(125, 5) == 725
solve(0, 1) == 100
solve(500, 10) == 5000
```

### Editorial
Only 1 through 5 seats pay the fee. Add it to the subtotal once. There is a fixed number of arithmetic operations.

```python
def solve(price, seats):
    subtotal = price * seats
    if 0 < seats < 6:
        return subtotal + 100
    return subtotal
```

# 2 · Lists and loops
Use lists and loops to process groups in order without losing track of the remaining seats.

## Lists, names and copies
id: queue_list
minutes: 7
summary: Index a list, take a slice and distinguish mutation from rebinding.
concepts: lists, indexing, mutation

A queue of group sizes looks like `[3, 1, 4]`. Index 0 holds the first group. Index −1 holds the last. The slice `queue[1:3]` takes positions 1 and 2, stopping before 3. `len(queue)` is the number of groups.

```python
queue = [3, 1, 4]
desk = queue
snapshot = queue[:]
desk.append(2)
```

The assignment to `desk` creates a second name for the same list. Calling `append` mutates that list. The slice creates a new outer list. Its elements here are integers, so the snapshot is enough to preserve the original sizes. A nested list would still be shared between the two outer lists.

**Predict** · What would `desk = []` do now?

<details><summary>Show the reasoning</summary>

It rebinds one name. `desk` refers to an empty list, `queue` still holds `[3, 1, 4, 2]`, and `snapshot` holds `[3, 1, 4]`. To empty the original list in place, call `queue.clear()`.

</details>

## Follow a shared list
id: alias_check
difficulty: easy
minutes: 2
concepts: aliasing, slices

```python
a = [2, 3]
b = a
c = a[:]
b[0] = 9
c.append(5)
```

What is `a` now?

### Choices
- [ ] `[2, 3]`
- [x] `[9, 3]`
- [ ] `[9, 3, 5]`

### Explanation
The assignment through `b` reaches the original list. The append affects only the copy named `c`.

## Track positions with enumerate
id: seat_loop
minutes: 6
summary: Walk a list, update state and collect results.
concepts: for loops, enumerate, lists

```python
groups = [3, 5, 1]
remaining = 4
accepted = []
for position, size in enumerate(groups):
    if size > remaining:
        continue
    remaining -= size
    accepted.append(position)
```

`enumerate` produces index and value together. `continue` skips the rest of the current iteration. The first group leaves one seat. The second cannot fit. The last takes the remaining seat, so `accepted` is `[0, 2]`.

When each output depends only on its own input, a list comprehension is concise. For example, `[n * 750 for n in groups if n > 1]` lists the subtotals of groups larger than one. Use a loop when each decision changes what the next group can do.

**Predict** · Replace `continue` with `break`. What changes?

<details><summary>Show the reasoning</summary>

`break` ends the entire loop at the first rejected group. Position 2 never gets considered and one seat stays empty.

</details>

## Report seats after each request
id: remaining_seats
difficulty: easy
minutes: 10
concepts: loops, lists, state

Start with `capacity` seats. Accept a group only when everyone fits. Keep processing after a rejection. Return the number of free seats **after every request**, including rejected ones. Group sizes are positive integers. Capacity can be zero.

With 4 seats and groups `[3, 5, 1]`, return `[1, 1, 0]`.

### Hints
- Create an empty list before the loop.
- Only the subtraction belongs inside the condition. Record the balance on every iteration.

### Starter
```python
def solve(capacity, groups):
    pass
```

### Solution
```python
def solve(capacity, groups):
    history = []
    for size in groups:
        if size <= capacity:
            capacity -= size
        history.append(capacity)
    return history
```

### Tests
```python
solve(4, [3, 5, 1]) == [1, 1, 0]
solve(8, []) == []
solve(0, [1, 2]) == [0, 0]
solve(5, [6, 5, 1]) == [5, 0, 0]
solve(9, [3, 3, 3]) == [6, 3, 0]
```

### Editorial
Each request contributes exactly one entry. The loop takes linear time and the output grows by one number per request.

```python
def solve(capacity, groups):
    history = []
    for size in groups:
        if size <= capacity:
            capacity -= size
        history.append(capacity)
    return history
```

# 3 · Parsing and validating text files
Normalize strings and give malformed records an explicit outcome.

## Split and clean a line of text
id: read_line
minutes: 7
summary: Clean text, split fields and catch a conversion failure.
concepts: strings, exceptions, parsing

A partner sends one line per order, for example `"  Matinee , 3 "`. Strings are immutable. `strip()` returns text with surrounding whitespace removed and `lower()` produces lowercase text. Save the result or pass it directly to the next operation.

```python
def read_order(line):
    parts = line.split(",")
    if len(parts) != 2:
        return None
    name, raw = parts
    name = name.strip().lower()
    try:
        size = int(raw)
    except ValueError:
        return None
    if not name or size <= 0:
        return None
    return name, size
```

Unpacking assigns two values to two names. The length check happens first. `int` accepts surrounding whitespace, but raises `ValueError` for text such as `"two"`. Catch the specific exception around the operation that can fail. On success the final comma-separated expression returns a tuple.

**Predict** · What happens with `"Evening,0"` and `"Evening,1,2"`?

<details><summary>Show the reasoning</summary>

Both return `None` for different reasons. Zero parses but fails the positive-size rule. Three fields fail before conversion. A caller can count the rejected lines with `if result is None`.

</details>

## Put validation in order
id: parse_order
difficulty: easy
minutes: 3
concepts: validation, unpacking

Rebuild the sequence in `read_order` so each step has everything it needs.

### Order
1. Split the input string on commas.
2. Check the number of fields.
3. Unpack the fields into `name` and `raw`.
4. Convert `raw` to an integer inside a try block.
5. Check whether the integer is positive.

### Explanation
Checking field count protects unpacking. Converting the text gives a numeric value you can compare with zero.

## Clean the reservation list
id: clean_orders
difficulty: medium
minutes: 15
concepts: strings, exceptions, parsing

Return the accepted orders in input order as lists `[name, size]`. Each line must contain exactly one comma. Strip and lowercase the name, rejecting an empty name. Convert the second field using Python’s `int` and keep values from 1 to 8 inclusive. Skip malformed lines. All inputs are strings.

`[" AM , 2", "bad", "pm,9"]` gives `[["am", 2]]`.

### Hints
- Check the number of pieces before indexing.
- Handle a conversion failure inside the loop so a later line still gets processed.

### Starter
```python
def solve(lines):
    pass
```

### Solution
```python
def solve(lines):
    orders = []
    for line in lines:
        parts = line.split(",")
        if len(parts) != 2:
            continue
        name = parts[0].strip().lower()
        try:
            size = int(parts[1])
        except ValueError:
            continue
        if name and 1 <= size <= 8:
            orders.append([name, size])
    return orders
```

### Tests
```python
solve([" AM , 2", "bad", "pm,9"]) == [["am", 2]]
solve([]) == []
solve(["a,1", "A,8", "a,0", "b,-2"]) == [["a", 1], ["a", 8]]
solve([" ,4", "a,1,2", "x,", "y,3.5", "z,two"]) == []
solve([" Late Show , 03 ", "x,+2"]) == [["late show", 3], ["x", 2]]
```

### Editorial
Treat structure, conversion and business limits as separate checks. The loop visits every line once and stores only the accepted rows.

```python
def solve(lines):
    orders = []
    for line in lines:
        parts = line.split(",")
        if len(parts) != 2:
            continue
        name = parts[0].strip().lower()
        try:
            size = int(parts[1])
        except ValueError:
            continue
        if name and 1 <= size <= 8:
            orders.append([name, size])
    return orders
```

# 4 · Dictionaries and sets
Use dictionaries to aggregate and sets to recognize repeats.

## Group totals with a dictionary
id: sales_dict
minutes: 6
summary: Build a dictionary and update a running total by key.
concepts: dictionaries, aggregation

Each show needs its own counter. A dictionary maps a unique key to a value. Use `totals[name]` when a key must exist and `totals.get(name, 0)` to supply a starting value on the first visit.

```python
totals = {}
for name, seats in [["late", 2], ["early", 1], ["late", 3]]:
    totals[name] = totals.get(name, 0) + seats

for name, seats in sorted(totals.items()):
    print(f"{name} sold {seats}")
```

After the loop the dictionary holds `{"late": 5, "early": 1}`. The second loop sorts the pairs by name. The f-string substitutes the variables inside braces. The first line printed is `early sold 1`.

**Predict** · What would a call to `totals.get("noon", 0)` change?

<details><summary>Show the reasoning</summary>

It returns zero and leaves the dictionary unchanged. Only an assignment creates the new entry in this example.

</details>

## Rank shows by tickets sold
id: rank_shows
difficulty: medium
minutes: 16
concepts: dictionaries, sorting, tuples

Each order is a list `[name, seats]` with a lowercase ASCII show name and a positive integer. Return a list of distinct names ordered by total tickets sold, highest first. Break ties alphabetically.

`[["late", 2], ["early", 4], ["late", 2]]` gives `["early", "late"]`.

### Hints
- Accumulate first, then sort the distinct keys.
- Pass a key function to sorted. The pair `(-total, name)` puts larger totals first and smaller names first on ties.

### Starter
```python
def solve(orders):
    pass
```

### Solution
```python
def solve(orders):
    totals = {}
    for name, seats in orders:
        totals[name] = totals.get(name, 0) + seats
    return sorted(totals, key=lambda name: (-totals[name], name))
```

### Tests
```python
solve([]) == []
solve([["late", 2], ["early", 4], ["late", 2]]) == ["early", "late"]
solve([["x", 5], ["a", 3], ["a", 1]]) == ["x", "a"]
solve([["c", 1], ["b", 2], ["a", 1], ["c", 2]]) == ["c", "b", "a"]
solve([["a", 4], ["a", 2]]) == ["a"]
```

### Editorial
Python compares tuples left to right. The small anonymous function introduced by `lambda` constructs the sorting key for each name. With n orders and k shows, this takes expected O(n + k log k) time and O(k) space.

```python
def solve(orders):
    totals = {}
    for name, seats in orders:
        totals[name] = totals.get(name, 0) + seats
    return sorted(totals, key=lambda name: (-totals[name], name))
```

## Detect duplicates with a set
id: scan_set
minutes: 5
summary: Use a set for membership and a separate list for order.
concepts: sets, membership, duplicates

A barcode can be scanned twice by accident. A set stores distinct values and supports fast membership checks. Use `set()` for an empty set. The expression `{}` creates a dictionary.

```python
seen = set()
admitted = []
for ticket in ["T2", "T1", "T2"]:
    if ticket not in seen:
        seen.add(ticket)
        admitted.append(ticket)
```

The set answers “have I seen this ID?” and the list answers “who came first?” Use strings as keys so that `"007"` and `"7"` stay distinct.

**Predict** · Why not return `list(set(tickets))`?

<details><summary>Show the reasoning</summary>

A set has no promised insertion order. The list records the order of the first accepted scans.

</details>

## Choose a collection for membership tests
id: storage_match
difficulty: easy
minutes: 3
concepts: sets, dictionaries, lists

Match the question to the most direct representation.

### Match
| Question | Representation |
|---|---|
| Has this barcode appeared? | A set of barcodes |
| How many seats did each show sell? | A dictionary from show to count |
| What was the exact sequence of scans, including repeats? | A list of barcodes |

### Explanation
Membership, keyed counts and ordered history require different information. Decide which question the data needs to answer before choosing a container.

## Flag the first repeat of each barcode
id: repeat_scans
difficulty: medium
minutes: 12
concepts: sets, membership, order

Return each repeated ticket ID **once**, in the order of its second scan. Ticket IDs are case-sensitive strings. For `["B", "A", "A", "B", "A"]` return `["A", "B"]`.

### Hints
- A ticket has three states, unseen, seen once and already reported.
- A second set can remember which tickets have already been added to the output.

### Starter
```python
def solve(tickets):
    pass
```

### Solution
```python
def solve(tickets):
    seen = set()
    reported = set()
    out = []
    for ticket in tickets:
        if ticket in seen and ticket not in reported:
            reported.add(ticket)
            out.append(ticket)
        seen.add(ticket)
    return out
```

### Tests
```python
solve(["B", "A", "A", "B", "A"]) == ["A", "B"]
solve([]) == []
solve(["x", "X", "y"]) == []
solve(["7", "007", "7", "7", "007"]) == ["7", "007"]
solve(["x", "x", "x", "x"]) == ["x"]
```

### Editorial
The first set records arrivals. The second prevents a third scan from generating another report. A single pass uses expected linear time and space proportional to the number of distinct IDs.

```python
def solve(tickets):
    seen = set()
    reported = set()
    out = []
    for ticket in tickets:
        if ticket in seen and ticket not in reported:
            reported.add(ticket)
            out.append(ticket)
        seen.add(ticket)
    return out
```

# 5 · Generators and tests
Read records on demand, then test the cases most likely to reveal mistakes.

## Pull values from a generator
id: scan_stream
minutes: 7
summary: Trace yield, next and exhaustion.
concepts: generators, iterators, yield

A full night of scans may arrive one line at a time. A generator function uses `yield` to hand a value to the caller and pause. Calling the function creates a generator. Iteration starts its body.

```python
def nonempty(lines):
    for line in lines:
        code = line.strip()
        if code:
            yield code

codes = nonempty([" A ", " ", "B", "C"])
first = next(codes)
rest = list(codes)
again = list(codes)
```

The first `next` stops at `"A"`. The call to `list` resumes the loop, skips the blank and collects `["B", "C"]`. A second call to `list` finds an exhausted iterator. Use `next(codes, None)` to supply a default when nothing remains.

**Predict** · How many input lines does the first `next` examine if the input starts with three blank lines followed by `"X"`?

<details><summary>Show the reasoning</summary>

Four. The generator keeps running until it reaches a yield or the end of its input. It does not need to store those blank lines.

</details>

## Trace the cursor
id: cursor_check
difficulty: easy
minutes: 2
concepts: iterators, next

```python
counts = (n * 2 for n in [1, 2, 3])
first = next(counts)
remaining = sum(counts)
```

What is `remaining`?

### Answer
- 10

### Explanation
The first call consumes 2. The sum consumes 4 and 6. Iterating the same generator a second time would yield no new values.

## Send scans in batches
id: batch_scans
difficulty: medium
minutes: 14
concepts: lists, generators, slices

Collect scan IDs in their original order into lists of at most `width` items. Every batch except possibly the last must be full. Never emit an empty batch. The width is a positive integer. For `["X", "Y", "Z"]` and width 2 return `[["X", "Y"], ["Z"]]`.

Try a generator helper that yields one batch at a time. Return a list of lists for the grader.

### Hints
- A helper inside `solve` can read the surrounding parameters.
- After yielding a batch, rebind the name to a fresh list. Clearing the old list would change entries already collected.

### Starter
```python
def solve(tickets, width):
    pass
```

### Solution
```python
def solve(tickets, width):
    def batches():
        batch = []
        for ticket in tickets:
            batch.append(ticket)
            if len(batch) == width:
                yield batch
                batch = []
        if batch:
            yield batch

    return list(batches())
```

### Tests
```python
solve(["X", "Y", "Z"], 2) == [["X", "Y"], ["Z"]]
solve([], 3) == []
solve(["a", "a"], 1) == [["a"], ["a"]]
solve(["a", "b", "c", "d"], 2) == [["a", "b"], ["c", "d"]]
solve(["A"], 8) == [["A"]]
```

### Editorial
The generator retains up to one batch of pending input. Converting its output to a list for the grader stores all the results. Processing takes linear time.

```python
def solve(tickets, width):
    def batches():
        batch = []
        for ticket in tickets:
            batch.append(ticket)
            if len(batch) == width:
                yield batch
                batch = []
        if batch:
            yield batch

    return list(batches())
```

## Make a failure reproducible
id: test_boundary
minutes: 6
summary: Use small examples and assertions to isolate a bug.
concepts: testing, assertions, boundary cases

A clerk reports that the last available seat cannot be booked. Start with the smallest example that should work. An assertion raises `AssertionError` if its condition is false during a normal Python run.

```python
def fits(free, size):
    return size < free

assert fits(3, 2)
assert fits(1, 1)
assert not fits(2, 3)
```

The first assertion passes. The second fails and execution stops before the third. Change `<` to `<=` and run all three again. Tests can express the behavior you expect before the code is correct. Validate external inputs explicitly in production code because optimized Python can disable assertions.

**Predict** · Would a test for 3 free seats and a request for 4 have found this particular mistake?

<details><summary>Show the reasoning</summary>

No. Both versions reject 4. The two comparisons disagree exactly at equality.

</details>

## Find the missing test
id: regression_check
difficulty: easy
minutes: 3
concepts: testing, aliasing

A batching function accidentally appends a final empty list whenever the last item fills a batch. Which test exposes this bug for nonempty input?

### Choices
- [ ] Three IDs with a width of two
- [x] Four IDs with a width of two
- [ ] One ID with a width of three

### Explanation
Only four IDs fill the last batch exactly. Check the full list of batches so that an extra empty list cannot hide behind a correct total count.

# 6 · Project — process bookings and cancellations
Connect a reservation ledger to an ordered stream of bookings and cancellations.

## Decide which operations change the ledger
id: ledger
minutes: 8
summary: Maintain a dictionary of active reservations and a seat balance.
concepts: dictionaries, state, invariants

Each request is a pair `[booking_id, size]`. A positive size requests that many seats. Zero cancels the named reservation. Reject a duplicate active ID, an unknown cancellation or a group that does not fit. A rejected request leaves the ledger unchanged. An ID becomes available for reuse after cancellation.

For a room with four seats, trace the operations below.

| Request | Free seats | Active reservations | Decision |
|---|---|---|---|
| A books 3 | 1 | A has 3 | Accept |
| B books 2 | 1 | A has 3 | Reject |
| A cancels | 4 | Empty | Accept |
| B books 2 | 2 | B has 2 | Accept |
| B books 1 | 2 | B has 2 | Reject |

An **invariant** is a fact that must stay true after every request. Here `free + sum(active.values()) == capacity`. A dictionary’s `pop(key)` removes an entry and returns its former value. For a valid cancellation, that value is exactly how many seats to restore.

**Predict** · Why keep a separate free-seat count if it can be calculated from the dictionary?

<details><summary>Show the reasoning</summary>

Summing the entire ledger on every request can become expensive as it grows. Update the balance on accepted operations and recompute the sum separately in tests to check the invariant.

</details>

## Reconcile a full screening
id: box_office
difficulty: hard
minutes: 24
concepts: dictionaries, state, testing

Process requests in order for one room. `capacity` is a nonnegative integer. Each request is `[id, size]` with a case-sensitive string ID and a nonnegative integer size.

- A positive size books a group if the ID is inactive and there are enough seats.
- Zero cancels an active booking and releases all its seats. The ID may be used again.
- Reject all other requests without changing the balance.

Return `[free_seats, rejected_count, active_ids]` with the active IDs sorted alphabetically. With capacity 4 and requests `[["A", 3], ["B", 2], ["A", 0], ["B", 2], ["B", 1]]` return `[2, 2, ["B"]]`.

### Hints
- Store the size of each active booking by ID.
- Handle valid cancellations and valid bookings separately, then count every remaining case as rejected.
- Sorting the dictionary yields its keys.

### Starter
```python
def solve(capacity, requests):
    pass
```

### Solution
```python
def solve(capacity, requests):
    active = {}
    free = capacity
    rejected = 0
    for key, size in requests:
        if size == 0 and key in active:
            free += active.pop(key)
        elif size > 0 and key not in active and size <= free:
            active[key] = size
            free -= size
        else:
            rejected += 1
    return [free, rejected, sorted(active)]
```

### Tests
```python
solve(4, [["A", 3], ["B", 2], ["A", 0], ["B", 2], ["B", 1]]) == [2, 2, ["B"]]
solve(8, []) == [8, 0, []]
solve(0, [["a", 0], ["a", 1]]) == [0, 2, []]
solve(3, [["X", 3], ["X", 0], ["X", 2]]) == [1, 0, ["X"]]
solve(6, [["z", 1], ["a", 5], ["a", 0], ["a", 0], ["C", 2]]) == [3, 1, ["C", "z"]]
solve(5, [["a", 3], ["a", 1], ["a", 0], ["b", 5]]) == [0, 1, ["b"]]
solve(2, [["a", 3], ["a", 1], ["A", 1]]) == [0, 1, ["A", "a"]]
```

### Editorial
Two branches change the ledger. In each one the free balance changes by exactly the opposite of the change to booked seats. Failed operations leave both unchanged. For n requests and k final bookings, expected time is O(n + k log k). Storage is proportional to the peak number of active bookings.

```python
def solve(capacity, requests):
    active = {}
    free = capacity
    rejected = 0
    for key, size in requests:
        if size == 0 and key in active:
            free += active.pop(key)
        elif size > 0 and key not in active and size <= free:
            active[key] = size
            free -= size
        else:
            rejected += 1
    return [free, rejected, sorted(active)]
```
