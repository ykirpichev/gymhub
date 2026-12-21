---
id: python
title: Python
publish: upload
langs: python
gpu: false
order: 2.2
---

Python for engineers who already program. You write the small, sharp tools a service team needs: a duration parser, a CSV splitter that survives quoted commas, an access-log report, outage and latency rollups, a log merger, a rate limiter and a build-order resolver. Every lab is graded on edge cases taken from production bugs, and several on large inputs where the obvious quadratic solution never finishes. Standard library only.

- [The Python Tutorial](https://docs.python.org/3/tutorial/): Language reference for anything a lesson assumes.
- [Python time complexity](https://wiki.python.org/moin/TimeComplexity): Costs of list, dict, set and deque operations.
- [RFC 4180](https://www.rfc-editor.org/rfc/rfc4180): The CSV format the parsing lab follows.

# 1 · Values, names and functions
Names point at objects. Most surprising Python bugs come from forgetting that.

## Names, objects and mutation
id: py_values
minutes: 8
summary: Aliasing, mutable defaults, late-binding closures and exact money.
concepts: aliasing, mutability, closures, integers

Assignment binds a name to an object. It never copies.

```python
a = [1, 2]
b = a          # same list
c = a[:]       # new outer list (shallow)
b.append(3)    # a == [1, 2, 3], c == [1, 2]
```

Three bugs follow from that rule and show up in every Python codebase.

**Mutable default arguments.** A default is evaluated once, when `def` runs. Every call that omits the argument shares the same list.

```python
def tag(item, seen=[]):     # bug
    seen.append(item)
    return seen

def tag(item, seen=None):   # fix
    seen = [] if seen is None else seen
    seen.append(item)
    return seen
```

**Late-binding closures.** A closure looks up a free variable when it runs, not when it is created. `[lambda: i for i in range(3)]` gives three functions that all return 2. Bind the current value as a default (`lambda i=i: i`) or build the function in a helper.

**Floats for money.** `0.1 + 0.2 == 0.3` is `False`. Store cents as `int` or use `decimal.Decimal`. Python ints never overflow.

`is` compares identity and `==` compares value. Use `is` only for `None` and other singletons.

## Spot the shared default
id: default_arg
difficulty: easy
minutes: 2
concepts: mutable defaults, functions

```python
def collect(x, acc=[]):
    acc.append(x)
    return acc

collect(1)
result = collect(2)
```

What is `result`?

### Choices
- [ ] `[2]`
- [x] `[1, 2]`
- [ ] `[2, 1]`
- [ ] It raises `TypeError`

### Explanation
The default list is created once and shared by both calls. The first call left `1` in it.

## Late binding
id: late_binding
difficulty: medium
minutes: 3
concepts: closures, scope

```python
fs = [lambda: i * 10 for i in range(4)]
total = sum(f() for f in fs)
```

What is `total`?

### Answer
- 120

### Explanation
Each lambda reads `i` when called. By then the comprehension has finished and `i` is 3, so every call returns 30 and the sum is 4 × 30.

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

## Bill an API batch
id: ticket_charge
difficulty: easy
minutes: 8
concepts: integers, conditions, functions

An API gateway bills a batch of calls in cents. An empty batch costs 0. Otherwise charge `price` per call plus a single 100-cent request fee, waived for batches of **six or more** calls. All inputs are non-negative integers.

Two calls at 750 cost 1600. Six calls at 750 cost 4500.

### Hints
- Compute the per-call subtotal first.
- Which batch sizes pay the fee? A chained comparison states both ends.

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
Only batches of 1 to 5 calls pay the fee. `0 < seats < 6` checks both ends in one expression; testing 0, 5 and 6 covers every boundary.

```python
def solve(price, seats):
    subtotal = price * seats
    if 0 < seats < 6:
        return subtotal + 100
    return subtotal
```

## Track a connection pool
id: remaining_seats
difficulty: easy
minutes: 10
concepts: loops, lists, state

A connection pool starts with `capacity` free connections. Each request asks for a group of connections. Grant it only if the whole group fits, keep processing after a refusal, and return the number of free connections **after every request**, refused ones included. Group sizes are positive. Capacity can be zero.

With 4 free connections and requests `[3, 5, 1]`, return `[1, 1, 0]`.

### Hints
- Create the result list before the loop.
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
One entry per request, whatever the decision. Putting `append` inside the `if` drops refused requests, and `break` instead of skipping would stop serving smaller requests that still fit. Linear time.

```python
def solve(capacity, groups):
    history = []
    for size in groups:
        if size <= capacity:
            capacity -= size
        history.append(capacity)
    return history
```

## Parse one duration component
id: duration_part
difficulty: easy
minutes: 10
concepts: strings, loops, validation

Before the full parser, handle a single component. Write `solve(text)` that converts one component such as `"90s"` or `"250ms"` to milliseconds, or returns `None`.

- A component is one or more ASCII digits followed by exactly one unit: `d`, `h`, `m`, `s` or `ms`.
- Anything else is `None`: no digits, no unit, an unknown unit, a sign, a space, or text after the unit.

`"90s"` is 90 000. `"250ms"` is 250. `"5x"` and `"s"` are `None`.

### Hints
- Walk an index forward while the character is between `"0"` and `"9"`.
- What remains must be exactly one of the five unit strings. A dictionary lookup checks that in one step.

### Starter
```python
def solve(text):
    pass
```

### Solution
```python
UNIT_MS = {"d": 86_400_000, "h": 3_600_000, "m": 60_000, "s": 1000, "ms": 1}


def solve(text):
    i = 0
    while i < len(text) and "0" <= text[i] <= "9":
        i += 1
    unit = text[i:]
    if i == 0 or unit not in UNIT_MS:
        return None
    return int(text[:i]) * UNIT_MS[unit]
```

### Tests
```python
solve("90s") == 90000
solve("250ms") == 250
solve("2d") == 172800000
solve("0h") == 0
solve("007m") == 420000
solve("5x") == None
solve("s") == None
solve("15") == None
solve("") == None
solve("-5s") == None
solve(" 5s") == None
solve("5 s") == None
solve("5sms") == None
solve("1.5h") == None
solve("3²s") == None
```

### Editorial
Split the text into a digit prefix and a remainder, then look the remainder up. Requiring the **whole** remainder to be a unit rejects `"5sms"` and `"5 s"` without special cases. Comparing with `"0"`..`"9"` instead of `str.isdigit()` matters: `"²".isdigit()` is `True`.

```python
UNIT_MS = {"d": 86_400_000, "h": 3_600_000, "m": 60_000, "s": 1000, "ms": 1}


def solve(text):
    i = 0
    while i < len(text) and "0" <= text[i] <= "9":
        i += 1
    unit = text[i:]
    if i == 0 or unit not in UNIT_MS:
        return None
    return int(text[:i]) * UNIT_MS[unit]
```

## Trace the full parser
id: duration_trace
minutes: 5
summary: One worked parse with intermediate state, and the input that breaks the naive version.
concepts: parsing, state, validation

The full format chains components: `1h30m`, `2m500ms`, `1d2h3m4s5ms`. Units must strictly decrease. The parser keeps three values: what's left to read, the running total, and the rank of the last unit (d=0, h=1, m=2, s=3, ms=4).

Parsing `"2m500ms"`:

| Step | Digits | Unit | Rank | Last rank | Total (ms) | Rest |
|---|---|---|---|---|---|---|
| start | | | | −1 | 0 | `2m500ms` |
| 1 | `2` | `m` | 2 | 2 | 120 000 | `500ms` |
| 2 | `500` | `ms` | 4 | 4 | 120 500 | |

The unit check must try `ms` before `m`. A parser that takes the single letter first reads `500m` (rank 2, not greater than the last rank 2) and rejects a valid string, or worse, reads `500` minutes when the ranks happen to allow it.

Failure case, `"1m1h"`: after `1m` the last rank is 2; `h` has rank 1, which is not greater, so the parser returns `None`. The ordering rule is what makes `1m1h` invalid rather than 61 minutes.

## Parse a duration string
id: parse_duration
difficulty: medium
minutes: 20
concepts: strings, parsing, validation

Config files say `timeout: 1h30m` and `retry: 250ms`. Write `solve(text)` that returns the duration in **milliseconds**, or `None` if the text is invalid.

- Units are `d`, `h`, `m`, `s` and `ms` (86 400 000, 3 600 000, 60 000, 1000 and 1 ms).
- Each component is one or more ASCII digits followed by a unit, with nothing between components.
- Units must appear in strictly decreasing size, each at most once. `1h1d` and `5m5m` are invalid.
- The empty string, a bare number, whitespace and signs are invalid. `0s` is valid and equals 0.
- Leading zeros are allowed. Numbers can be large: Python ints don't overflow.

`"1h30m"` is 5 400 000. `"2m500ms"` is 120 500. `"1m1h"` is `None`.

### Hints
- `"ms"` starts with `"m"`. Check for the two-letter unit first.
- Keep the rank of the last unit you accepted and require the next one to be smaller.
- `str.isdigit()` is true for characters like `"²"`. Compare with `"0"` to `"9"` instead.

### Starter
```python
def solve(text):
    pass
```

### Solution
```python
UNITS = [("d", 86_400_000), ("h", 3_600_000), ("m", 60_000), ("s", 1000), ("ms", 1)]


def solve(text):
    if not text:
        return None
    rest, total, last = text, 0, -1
    while rest:
        i = 0
        while i < len(rest) and "0" <= rest[i] <= "9":
            i += 1
        if i == 0:
            return None
        number, rest = int(rest[:i]), rest[i:]
        unit = "ms" if rest.startswith("ms") else rest[:1]
        rank = next((r for r, (name, _) in enumerate(UNITS) if name == unit), None)
        if rank is None or rank <= last:
            return None
        total += number * UNITS[rank][1]
        last, rest = rank, rest[len(unit):]
    return total
```

### Tests
```python
solve("1h30m") == 5400000
solve("2m500ms") == 120500
solve("1d") == 86400000
solve("0s") == 0
solve("007ms") == 7
solve("1d2h3m4s5ms") == 93784005
solve("1m1h") == None
solve("5m5m") == None
solve("") == None
solve("15") == None
solve("h") == None
solve("1h 30m") == None
solve("-5s") == None
solve("1.5h") == None
solve("10x") == None
solve("1ms1s") == None
solve("3²s") == None
solve("99999999999999999999d") == 8639999999999999999913600000
```

### Editorial
Scan left to right: digits, then a unit. The ordering rule is what makes the format unambiguous, so enforce it with a rank that must strictly increase through the `UNITS` list. Two traps catch most first attempts: matching `m` before `ms` (so `500ms` parses as 500 minutes followed by a stray `s`), and `isdigit()`, which accepts superscripts and other Unicode digits that `int()` then rejects or misreads.

A regular expression is a fine alternative: `(?:(\d+)d)?(?:(\d+)h)?(?:(\d+)m(?!s))?(?:(\d+)s)?(?:(\d+)ms)?` with `re.fullmatch` and the `re.ASCII` flag, plus a separate check for the empty string. Linear time either way.

```python
UNITS = [("d", 86_400_000), ("h", 3_600_000), ("m", 60_000), ("s", 1000), ("ms", 1)]


def solve(text):
    if not text:
        return None
    rest, total, last = text, 0, -1
    while rest:
        i = 0
        while i < len(rest) and "0" <= rest[i] <= "9":
            i += 1
        if i == 0:
            return None
        number, rest = int(rest[:i]), rest[i:]
        unit = "ms" if rest.startswith("ms") else rest[:1]
        rank = next((r for r, (name, _) in enumerate(UNITS) if name == unit), None)
        if rank is None or rank <= last:
            return None
        total += number * UNITS[rank][1]
        last, rest = rank, rest[len(unit):]
    return total
```

# 2 · Parsing real input
Real files have quoted commas, escaped quotes and lines that are simply broken. A parser decides what happens to each.

## Splitting is not parsing
id: py_parsing
minutes: 8
summary: Why split(",") fails, how to write a small scanner and where to catch exceptions.
concepts: strings, parsing, regular expressions, exceptions

`line.split(",")` breaks on the first CSV field that contains a comma:

```python
'7,"Smith, J",9'.split(",")   # ['7', '"Smith', ' J"', '9']
```

The `csv` module handles quoting, but it is deliberately lenient: `next(csv.reader(['a"b,c']))` returns `['a"b', 'c']` instead of reporting the stray quote. When you must reject bad input, write a scanner: an index `i` that moves forward and a small number of states.

```python
i = 0
while i < len(s):
    if s[i] == '"':
        j = s.find('"', i + 1)     # str.find is C-speed; avoid char-by-char loops when you can
        ...
```

For line formats with fixed structure, a compiled regular expression with `fullmatch` is clearer than index arithmetic. Two rules:

- Use `fullmatch`, not `match`. `match` anchors only the start, so trailing garbage passes.
- Quoted strings with escapes need `"((?:[^"\\]|\\.)*)"`. The naive `"[^"]*"` stops at the first escaped quote.

Catch the narrowest exception around the one call that can fail: `try: n = int(raw) except ValueError:`. A bare `except:` also swallows `KeyboardInterrupt` and your own bugs.

## Count the fields
id: split_pitfall
difficulty: easy
minutes: 2
concepts: strings, CSV

How many items does `'id,"Lee, A","x,y",3'.split(",")` return?

### Answer
- 6

### Explanation
There are two commas inside quotes, one in `"Lee, A"` and one in `"x,y"`. Each adds an extra split, so the 4 CSV fields become 6 pieces.

## Put validation in order
id: parse_order
difficulty: easy
minutes: 3
concepts: validation, unpacking

A function reads a line such as `"  api , 3 "` into `(service, replicas)`. Put the steps in an order where each one has what it needs.

### Order
1. Split the input string on commas.
2. Check the number of fields.
3. Unpack the fields into `name` and `raw`.
4. Convert `raw` to an integer inside a try block.
5. Check whether the integer is in range.

### Explanation
The field count protects the unpacking. The conversion produces a number you can compare with the range.

## Clean the replica requests
id: clean_orders
difficulty: medium
minutes: 15
concepts: strings, exceptions, parsing

A deploy tool reads replica requests, one per line, as `service, replicas`. Return the accepted requests in input order as lists `[service, replicas]`.

- Each line must contain exactly one comma.
- Strip and lowercase the service name; reject an empty name.
- Convert the second field with Python's `int` (which tolerates surrounding whitespace and a `+`) and keep values from 1 to 8 inclusive.
- Skip every other line.

`[" API , 2", "bad", "web,9"]` gives `[["api", 2]]`.

### Hints
- Check the number of pieces before indexing.
- Catch `ValueError` inside the loop so later lines are still processed.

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
Structure, conversion and business limits are separate checks, in that order. `int(" 03 ")` is 3 and `int("+2")` is 2, which is why the spec names `int` as the rule; a stricter format would need a regular expression, as in the CSV lab. One pass, linear time.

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

## Trace the CSV scanner
id: csv_trace
minutes: 5
summary: A field-by-field trace of the quoted-field scanner, and the input a naive scanner gets wrong.
concepts: parsing, state machines, CSV

The scanner keeps an index `i` and looks at `line[i]` at the start of each field. Scanning `x,"a""b",` (9 characters):

| Field | Starts at | First char | Action | Field value | `i` after | Next char |
|---|---|---|---|---|---|---|
| 1 | 0 | `x` | unquoted: up to next comma | `x` | 1 | `,` |
| 2 | 2 | `"` | find `"` at 4; `line[5]` is `"` → escaped quote, keep going | `a"` so far | 6 | |
| 2 | 6 | | find `"` at 7; next char is `,` → field closes | `a"b` | 8 | `,` |
| 3 | 9 | end | unquoted, empty | `` | 9 | end |

Result: `["x", 'a"b', ""]`. The trailing comma produces a third, empty field.

Failure case, `"a""`: the quote at 2 is followed by another quote, so it's an escape, and the field never closes. A scanner that treats the first `"` after the content as the end returns `['a']` and silently accepts a truncated record.

## Split a CSV record strictly
id: csv_fields
difficulty: hard
minutes: 30
concepts: parsing, state machines, CSV

Write `solve(line)` that splits one CSV record into fields following RFC 4180, or returns `None` if the record is malformed. Don't use the `csv` module: it accepts input this spec rejects.

- Fields are separated by commas. The record never contains a newline.
- An **unquoted** field is any run of characters other than `,` and `"`. It may be empty.
- A **quoted** field starts with `"` and ends with the matching `"`. Inside it, `""` stands for one `"`, and commas are ordinary characters.
- After a closing quote the next character must be a comma or the end of the line.
- Malformed: a `"` inside an unquoted field, a quoted field that never closes, text after a closing quote. Whitespace is data, so ` "a"` is an unquoted field containing a quote and is malformed.
- `""` (empty input) is one empty field: `[""]`. A trailing comma adds an empty field.

`'a,"b,c",""""'` gives `["a", "b,c", '"']`. `'"a"b'` gives `None`.

### Hints
- Look at the first character of each field to decide which kind it is.
- In a quoted field, find the next `"`. If another `"` follows it, that pair is an escaped quote and the field continues.
- After every field, you are either at the end of the line or at a comma. Anything else is malformed.

### Starter
```python
def solve(line):
    pass
```

### Solution
```python
def solve(line):
    fields, i, n = [], 0, len(line)
    while True:
        if i < n and line[i] == '"':
            i += 1
            parts = []
            while True:
                j = line.find('"', i)
                if j < 0:
                    return None
                parts.append(line[i:j])
                if j + 1 < n and line[j + 1] == '"':
                    parts.append('"')
                    i = j + 2
                else:
                    i = j + 1
                    break
            fields.append("".join(parts))
        else:
            j = line.find(",", i)
            end = n if j < 0 else j
            if '"' in line[i:end]:
                return None
            fields.append(line[i:end])
            i = end
        if i == n:
            return fields
        if line[i] != ",":
            return None
        i += 1
```

### Tests
```python
solve('a,"b,c",""""') == ["a", "b,c", '"']
solve("a,b") == ["a", "b"]
solve("") == [""]
solve(",") == ["", ""]
solve("a,") == ["a", ""]
solve('""') == [""]
solve('"",""') == ["", ""]
solve('"he said ""hi""",x') == ['he said "hi"', "x"]
solve('7,"Smith, J",9') == ["7", "Smith, J", "9"]
solve('"a"b') == None
solve('a"b') == None
solve('"abc') == None
solve(' "a"') == None
solve('"a" ,b') == None
solve('"a"""') == ['a"']
solve('"a""') == None
solve('x,"",y,') == ["x", "", "y", ""]
solve(' a , b ') == [" a ", " b "]
```

### Editorial
The scanner has two states, chosen by the first character of each field. In a quoted field, `str.find` jumps to the next quote: either it is doubled (an escaped quote, keep going) or it closes the field. After either kind of field, the only legal next characters are a comma or the end.

The cases that break most attempts: `'"a""'` (the last quote pair is an escape, so the field never closes), `'"a"""'` (escape, then close), `""` as the whole line, and a trailing comma. Time is linear: `find` and slicing touch each character a constant number of times.

```python
def solve(line):
    fields, i, n = [], 0, len(line)
    while True:
        if i < n and line[i] == '"':
            i += 1
            parts = []
            while True:
                j = line.find('"', i)
                if j < 0:
                    return None
                parts.append(line[i:j])
                if j + 1 < n and line[j + 1] == '"':
                    parts.append('"')
                    i = j + 2
                else:
                    i = j + 1
                    break
            fields.append("".join(parts))
        else:
            j = line.find(",", i)
            end = n if j < 0 else j
            if '"' in line[i:end]:
                return None
            fields.append(line[i:end])
            i = end
        if i == n:
            return fields
        if line[i] != ",":
            return None
        i += 1
```

## Summarize an access log
id: access_log
difficulty: medium
minutes: 25
concepts: regular expressions, dictionaries, sorting

Each line is in this format (one space between parts):

```text
10.0.0.7 - alice [21/Dec/2026:05:21:27 +0000] "GET /api/users?id=3 HTTP/1.1" 503 512 0.034
```

Client address, `-`, user (`-` if none), timestamp in brackets, the request in double quotes, a three-digit status, the response size in bytes (`-` means 0) and the duration in seconds with a decimal point. Inside the quoted request, `\"` and `\\` are escapes. The request must be exactly three space-separated parts: an uppercase method of letters only, a target starting with `/`, and a protocol.

Skip any line that does not match. For each path (the target with its query string removed), report `[path, requests, server_errors, bytes]`, where server errors have status 500 or higher. Sort by requests descending, then path.

### Hints
- Write one regular expression for the whole line and use `fullmatch`.
- `"[^"]*"` stops at the escaped quote in `"GET /q?s=\"x\" HTTP/1.1"`. Allow `\\.` as an alternative inside the quotes.
- `str.partition("?")` splits at the first `?` and always returns three parts.

### Starter
```python
def solve(lines):
    pass
```

### Solution
```python
import re

LINE = re.compile(r'(\S+) - \S+ \[[^\]]*\] "((?:[^"\\]|\\.)*)" (\d{3}) (\d+|-) \d+\.\d+', re.ASCII)


def solve(lines):
    stats = {}
    for line in lines:
        m = LINE.fullmatch(line)
        if not m:
            continue
        parts = m.group(2).split(" ")
        method = parts[0]
        if (len(parts) != 3 or not method.isalpha() or not method.isupper()
                or not parts[1].startswith("/") or not parts[2]):
            continue
        path = parts[1].partition("?")[0]
        row = stats.setdefault(path, [0, 0, 0])
        row[0] += 1
        row[1] += int(m.group(3)) >= 500
        row[2] += 0 if m.group(4) == "-" else int(m.group(4))
    rows = [[path, *row] for path, row in stats.items()]
    rows.sort(key=lambda r: (-r[1], r[0]))
    return rows
```

### Tests
```python
solve(['10.0.0.7 - - [21/Dec/2026:05:21:27 +0000] "GET /api/users?id=3 HTTP/1.1" 200 512 0.034', '10.0.0.8 - alice [21/Dec/2026:05:21:28 +0000] "POST /api/users HTTP/1.1" 503 - 1.200', '10.0.0.9 - - [21/Dec/2026:05:21:29 +0000] "GET /health HTTP/1.1" 200 2 0.001']) == [["/api/users", 2, 1, 512], ["/health", 1, 0, 2]]
solve([]) == []
solve(["garbage", ""]) == []
solve(['1.1.1.1 - - [x] "GET /q?s=\\"x\\" HTTP/1.1" 200 10 0.010']) == [["/q", 1, 0, 10]]
solve(['1.1.1.1 - - [x] "GET /a HTTP/1.1" 200 10 0.010 trailing']) == []
solve(['1.1.1.1 - - [x] "get /a HTTP/1.1" 200 10 0.010', '1.1.1.1 - - [x] "GET a HTTP/1.1" 200 10 0.010', '1.1.1.1 - - [x] "GET /a" 200 10 0.010']) == []
solve(['1.1.1.1 - - [x] "GET /a HTTP/1.1" 499 1 0.1', '1.1.1.1 - - [x] "GET /a HTTP/1.1" 500 1 0.1', '1.1.1.1 - - [x] "GET /b HTTP/1.1" 200 1 0.1', '1.1.1.1 - - [x] "GET /b?x HTTP/1.1" 504 1 0.1']) == [["/a", 2, 1, 2], ["/b", 2, 1, 2]]
solve(['1.1.1.1 WRONG - [x] "GET /a HTTP/1.1" 200 10 0.010', '1.1.1.1 - - [x] "GET /b " 200 10 0.010']) == []
solve(['1.1.1.1 - - [x] "GET /a HTTP/1.1" 200 1 1', '1.1.1.1 - - [x] "GET /a HTTP/1.1" 2000 1 0.1', '1.1.1.1 - - [x] "GET /a HTTP/1.1" 200 -1 0.1']) == []
```

### Editorial
One anchored regular expression does the structural work. The request group `((?:[^"\\]|\\.)*)` consumes either a normal character or a backslash plus whatever it escapes, which is how the expression gets past `\"`. Validate the request's three parts after the match: the method check, the leading `/` and a nonempty protocol reject lines a looser pattern would count. `"GET /b "` splits into three parts, the last one empty. The second field is a literal `-` in the pattern, not `\S+`.

`re.ASCII` keeps `\d` and `\S` to ASCII, so a status written in other digit scripts doesn't sneak through. Sorting with the key `(-requests, path)` gives the descending count and ascending tie-break in one pass. Time is linear in the input plus `O(p log p)` for `p` distinct paths.

```python
import re

LINE = re.compile(r'(\S+) - \S+ \[[^\]]*\] "((?:[^"\\]|\\.)*)" (\d{3}) (\d+|-) \d+\.\d+', re.ASCII)


def solve(lines):
    stats = {}
    for line in lines:
        m = LINE.fullmatch(line)
        if not m:
            continue
        parts = m.group(2).split(" ")
        method = parts[0]
        if (len(parts) != 3 or not method.isalpha() or not method.isupper()
                or not parts[1].startswith("/") or not parts[2]):
            continue
        path = parts[1].partition("?")[0]
        row = stats.setdefault(path, [0, 0, 0])
        row[0] += 1
        row[1] += int(m.group(3)) >= 500
        row[2] += 0 if m.group(4) == "-" else int(m.group(4))
    rows = [[path, *row] for path, row in stats.items()]
    rows.sort(key=lambda r: (-r[1], r[0]))
    return rows
```

# 3 · Collections that scale
Pick the container by the operation you repeat. The wrong one turns a one-second job into an hour.

## What each operation costs
id: py_collections
minutes: 8
summary: The cost of list, dict, set, deque and heap operations, and sorting with keys.
concepts: complexity, dict, set, deque, heapq, sorting

| Operation | Cost |
|---|---|
| `x in list`, `list.index`, `list.pop(0)`, `list.insert(0, x)` | O(n) |
| `x in set`, `d[key]`, `d[key] = v` | O(1) expected |
| `deque.append`, `deque.popleft` | O(1) |
| `heapq.heappush`, `heapq.heappop` | O(log n) |
| `sorted(xs)` | O(n log n), stable |

A loop that does `if x in seen_list` over 10⁵ items performs about 5 × 10⁹ comparisons. With a set it does 10⁵ hash lookups.

Sort keys express multi-level orderings. Python compares tuples left to right, and `sorted` is stable, so `sorted(rows, key=lambda r: (-r.count, r.name))` sorts by count descending and breaks ties by name ascending. `reverse=True` would reverse the tie-break too.

`collections.defaultdict(list)` and `Counter` remove the "first time I see this key" branch. `heapq` keeps the smallest item at index 0. Push tuples `(priority, tiebreak, item)` so that ties never fall through to comparing items that don't support `<`.

Percentiles have a float trap. The nearest-rank p-th percentile of `n` sorted samples is the item at rank `ceil(p·n/100)`. In floating point, `0.07 * 100` is `7.000000000000001`, so `math.ceil` returns 8. Compute `(p * n + 99) // 100` with integers.

## Match the cost
id: complexity_match
difficulty: easy
minutes: 3
concepts: complexity

Match each operation on a container of n items to its cost.

### Match
| Operation | Cost |
|---|---|
| `queue.pop(0)` on a list | O(n) |
| `queue.popleft()` on a deque | O(1) |
| `heapq.heappop(h)` | O(log n) |
| `sorted(xs, key=f)` | O(n log n) |

### Explanation
A list stores items contiguously, so removing the first one shifts everything left. A deque is a linked block structure with cheap ends. A heap pop moves one item down a tree of depth log n.

## Choose storage for the gateway
id: storage_match
difficulty: easy
minutes: 3
concepts: sets, dictionaries, lists

Match each question to the most direct representation.

### Match
| Question | Representation |
|---|---|
| Has this request ID been seen? | A set of request IDs |
| How many requests did each endpoint get? | A dictionary from endpoint to count |
| What was the exact order of requests, repeats included? | A list of request IDs |

### Explanation
Membership, keyed counts and ordered history need different information. Decide which question the data must answer before choosing a container.

## Rank endpoints by traffic
id: rank_shows
difficulty: medium
minutes: 12
concepts: dictionaries, sorting, tuples

Each record is `[endpoint, requests]` with a lowercase ASCII endpoint name and a positive count, and an endpoint can appear many times. Return the distinct endpoints ordered by total requests, highest first, ties alphabetical.

`[["late", 2], ["early", 4], ["late", 2]]` gives `["early", "late"]`.

### Hints
- Accumulate totals in a dictionary first, then sort its keys.
- The key `(-total, name)` sorts larger totals first and smaller names first on ties.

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
Python compares tuples left to right, so one key expresses both orderings. `sorted(..., reverse=True)` would also reverse the tie-break. O(n + k log k) for n records and k endpoints.

```python
def solve(orders):
    totals = {}
    for name, seats in orders:
        totals[name] = totals.get(name, 0) + seats
    return sorted(totals, key=lambda name: (-totals[name], name))
```

## Flag retried requests
id: repeat_scans
difficulty: medium
minutes: 12
concepts: sets, membership, order

Clients retry, so a request ID can reach the gateway several times. Return each repeated ID **once**, in the order of its second arrival. IDs are case-sensitive strings.

`["B", "A", "A", "B", "A"]` gives `["A", "B"]`.

### Hints
- An ID has three states: unseen, seen once, already reported.
- A second set remembers what you've reported.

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
`seen` records arrivals, `reported` stops a third arrival from producing another entry, and the list keeps the order. `x in some_list` here would make the loop quadratic. Expected linear time.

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

## Merge outage windows
id: merge_outages
difficulty: medium
minutes: 25
concepts: intervals, sorting, dictionaries

Monitoring reports outages as `[service, start, end]` with integer timestamps. Intervals are half-open: `[start, end)`. Reports overlap and arrive in any order. Drop any report with `end <= start` (clock skew).

For each service, merge overlapping or touching intervals (`[1, 3)` and `[3, 5)` become `[1, 5)`) and return `[service, total_downtime, merged_intervals]`, with services in ascending order and intervals sorted by start. Inputs can hold 200 000 reports. Services with no valid report don't appear.

`[["db", 5, 9], ["api", 0, 3], ["db", 9, 12], ["db", 1, 4]]` gives `[["api", 3, [[0, 3]]], ["db", 10, [[1, 4], [5, 12]]]]`.

### Hints
- Group by service first, then sort each group by start.
- Compare a new interval's start with the end of the last merged interval. The new end is the larger of the two ends.

### Starter
```python
def solve(reports):
    pass
```

### Solution
```python
from collections import defaultdict


def solve(reports):
    by_service = defaultdict(list)
    for service, start, end in reports:
        if start < end:
            by_service[service].append((start, end))
    out = []
    for service in sorted(by_service):
        merged = []
        for start, end in sorted(by_service[service]):
            if merged and start <= merged[-1][1]:
                merged[-1][1] = max(merged[-1][1], end)
            else:
                merged.append([start, end])
        out.append([service, sum(e - s for s, e in merged), merged])
    return out
```

### Files
```python file=problem.py
import random
from collections import defaultdict

from gymkit.spec import Problem


def reference(reports):
    by_service = defaultdict(list)
    for service, start, end in reports:
        if start < end:
            by_service[service].append((start, end))
    out = []
    for service in sorted(by_service):
        merged = []
        for start, end in sorted(by_service[service]):
            if merged and start <= merged[-1][1]:
                merged[-1][1] = max(merged[-1][1], end)
            else:
                merged.append([start, end])
        out.append([service, sum(e - s for s, e in merged), merged])
    return out


def big(seed, n=200_000):
    rng = random.Random(seed)
    services = [f"svc-{i:03d}" for i in range(50)]
    reports = []
    for _ in range(n):
        start = rng.randrange(10**9)
        reports.append([rng.choice(services), start, start + rng.randrange(-5, 50_000)])
    return {"reports": reports}


def cases():
    fixed = [
        [],
        [["db", 5, 9], ["api", 0, 3], ["db", 9, 12], ["db", 1, 4]],
        [["a", 3, 3], ["a", 5, 2]],
        [["a", 0, 10], ["a", 2, 3], ["a", 4, 5]],
        [["a", 1, 3], ["a", 3, 5], ["a", 6, 7]],
        [["b", -10, -5], ["a", -3, 2], ["b", -5, 0]],
        [["x", 0, 1], ["X", 0, 1]],
        [["a", 1, 5], ["a", 1, 2], ["a", 1, 9]],
    ]
    return [{"reports": r} for r in fixed] + [{**big(7, 2_000), "_name": "random 2k"}, {**big(11), "_name": "200k reports"}]


def build():
    return Problem(slug="merge_outages", title="Merge outage windows", difficulty="medium",
                   summary="intervals, sorting, dictionaries", params=["reports"], reference=reference,
                   functional_cases=cases, performance_case=big, time_limit_ms={"python": 1200})
```

### Editorial
Sort each service's intervals by start, then sweep once. The current merged interval absorbs any interval that starts at or before its end; half-open intervals that touch (`start == end`) merge because no instant separates them. Take `max` of the ends: an interval can be nested inside the previous one, and assigning its end would shrink the outage.

Grouping is O(n), the sorts are O(n log n) total, and the sweep is linear. Comparing every pair of reports is O(n²), which is 4 × 10¹⁰ comparisons at 200 000 reports.

```python
from collections import defaultdict


def solve(reports):
    by_service = defaultdict(list)
    for service, start, end in reports:
        if start < end:
            by_service[service].append((start, end))
    out = []
    for service in sorted(by_service):
        merged = []
        for start, end in sorted(by_service[service]):
            if merged and start <= merged[-1][1]:
                merged[-1][1] = max(merged[-1][1], end)
            else:
                merged.append([start, end])
        out.append([service, sum(e - s for s, e in merged), merged])
    return out
```

## Rank endpoints by tail latency
id: slowest_endpoints
difficulty: medium
minutes: 20
concepts: percentiles, sorting, integer arithmetic

Given latency samples `[endpoint, ms]` (positive integers), return the `k` slowest endpoints by their nearest-rank `p`-th percentile as `[endpoint, value]`. Ignore endpoints with fewer than `min_count` samples. Sort by value descending, then endpoint ascending. `p` is an integer from 1 to 100.

The nearest-rank p-th percentile of `n` samples is the sample at 1-based rank `⌈p·n/100⌉` in ascending order.

With samples 1, 2, …, 100 for one endpoint, the 7th percentile is 7 and the 95th is 95.

### Hints
- Group samples by endpoint, then sort each group once.
- `math.ceil(0.07 * 100)` is 8. Use integer arithmetic for the rank.

### Starter
```python
def solve(samples, p, k, min_count):
    pass
```

### Solution
```python
from collections import defaultdict


def solve(samples, p, k, min_count):
    by_endpoint = defaultdict(list)
    for endpoint, ms in samples:
        by_endpoint[endpoint].append(ms)
    rows = []
    for endpoint, xs in by_endpoint.items():
        if len(xs) >= min_count:
            xs.sort()
            rank = (p * len(xs) + 99) // 100
            rows.append([endpoint, xs[rank - 1]])
    rows.sort(key=lambda r: (-r[1], r[0]))
    return rows[:k]
```

### Files
```python file=problem.py
import random
from collections import defaultdict

from gymkit.spec import Problem


def reference(samples, p, k, min_count):
    by_endpoint = defaultdict(list)
    for endpoint, ms in samples:
        by_endpoint[endpoint].append(ms)
    rows = []
    for endpoint, xs in by_endpoint.items():
        if len(xs) >= min_count:
            xs.sort()
            rank = (p * len(xs) + 99) // 100
            rows.append([endpoint, xs[rank - 1]])
    rows.sort(key=lambda r: (-r[1], r[0]))
    return rows[:k]


def big(seed, n=300_000):
    rng = random.Random(seed)
    names = [f"/api/v1/r{i}" for i in range(400)]
    samples = [[rng.choice(names), int(rng.lognormvariate(3, 1)) + 1] for _ in range(n)]
    return {"samples": samples, "p": 99, "k": 10, "min_count": 100}


def case(samples, p, k, min_count, name=None):
    c = {"samples": samples, "p": p, "k": k, "min_count": min_count}
    return {**c, "_name": name} if name else c


def cases():
    ramp = [["a", x] for x in range(1, 101)]
    return [
        case([], 95, 3, 1),
        case(ramp, 7, 3, 1, "p7 of 1..100 (float ceil gives 8)"),
        case(ramp, 95, 3, 1),
        case(ramp + [["b", x] for x in range(1, 51)], 57, 5, 1, "p57"),
        case([["a", 5]], 1, 1, 1),
        case([["a", 5]], 100, 1, 1),
        case([["a", 9], ["b", 9], ["c", 1]], 50, 2, 1, "tie by name"),
        case([["a", 9], ["b", 3], ["b", 4]], 50, 5, 2, "min_count"),
        case([["z", 10], ["z", 20], ["z", 30]], 34, 1, 1, "rank 2"),
        case(ramp, 29, 1, 1),
        case([["a", 3], ["b", 1]], 90, 0, 1, "k = 0"),
        {**big(5, 20_000), "_name": "20k samples"},
    ]


def build():
    return Problem(slug="slowest_endpoints", title="Rank endpoints by tail latency", difficulty="medium",
                   summary="percentiles, sorting, integer arithmetic", params=["samples", "p", "k", "min_count"],
                   reference=reference, functional_cases=cases, performance_case=big, time_limit_ms={"python": 300})
```

### Editorial
`(p * n + 99) // 100` is the integer ceiling of `p·n/100`, so no float ever enters the rank. The float version passes most hand-written tests and fails at p = 7 with 100 samples, where `0.07 * 100` rounds up to just above 7.

Sorting each endpoint's samples costs O(n log n) in total. If you only need one percentile per endpoint and the groups are large, `heapq.nsmallest` or a selection algorithm gets O(n) per group, but sorting is simpler and fast enough here. The final sort is over endpoints, not samples.

```python
from collections import defaultdict


def solve(samples, p, k, min_count):
    by_endpoint = defaultdict(list)
    for endpoint, ms in samples:
        by_endpoint[endpoint].append(ms)
    rows = []
    for endpoint, xs in by_endpoint.items():
        if len(xs) >= min_count:
            xs.sort()
            rank = (p * len(xs) + 99) // 100
            rows.append([endpoint, xs[rank - 1]])
    rows.sort(key=lambda r: (-r[1], r[0]))
    return rows[:k]
```

# 4 · Iterators and generators
Process data you can't hold in memory, one item at a time.

## Lazy pipelines
id: py_generators
minutes: 8
summary: yield, exhaustion, itertools traps and k-way merging with a heap.
concepts: generators, iterators, itertools, heapq

A generator function runs until `yield`, hands back a value and pauses. Nothing runs until someone asks for the next item.

```python
def records(path):
    with open(path) as f:
        for line in f:              # one line in memory at a time
            if line.strip():
                yield line.rstrip("\n")

errors = (r for r in records("app.log") if " ERROR " in r)
first_ten = list(itertools.islice(errors, 10))   # reads only as far as needed
```

Things that go wrong:

- **Exhaustion.** A generator can be consumed once. A second `for` loop over it sees nothing, silently.
- **`itertools.groupby` groups consecutive runs**, not equal keys. `groupby("aabaa")` yields three groups. Sort by the key first if you want one group per key.
- **Cleanup.** If the consumer stops early, the generator is suspended inside `with open(...)`. The file closes when the generator is garbage collected or `close()` is called. Use `contextlib.closing` or consume fully when it matters.

To merge sorted streams, keep one head per stream in a heap. Each step pops the smallest head and pushes that stream's next item. Taking `m` items from `k` streams costs O(m log k), however long the streams are. `heapq.merge` does this for iterables. Put the stream index in the heap tuple so that ties have a defined order.

## Count the groups
id: groupby_trap
difficulty: easy
minutes: 2
concepts: itertools

```python
from itertools import groupby
keys = [k for k, _ in groupby(["GET", "GET", "POST", "GET", "GET"])]
```

What is `len(keys)`?

### Answer
- 3

### Explanation
`groupby` starts a new group whenever the key changes: GET, POST, GET.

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
The first `next` consumes 2. The sum consumes 4 and 6. Iterating the same generator again would yield nothing.

## Batch log lines for upload
id: batch_scans
difficulty: medium
minutes: 14
concepts: generators, yield, lists

A log shipper uploads lines in batches of at most `width`. Write a generator that yields batches in order: every batch full except possibly the last, and never an empty batch. Return `list(...)` of it for the grader. `width` is positive.

`["X", "Y", "Z"]` with width 2 gives `[["X", "Y"], ["Z"]]`.

### Hints
- A helper generator inside `solve` can read `solve`'s parameters.
- After yielding a batch, bind the name to a **new** list. `batch.clear()` would empty the list the caller already holds.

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
The generator holds at most one pending batch. The two classic bugs are a trailing empty batch when the input length is a multiple of `width` (the `if batch:` guard) and `batch.clear()` after `yield`, which empties batches the consumer already stored. `itertools.batched` (Python 3.12) does the same thing.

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

## Read only the errors you need
id: first_errors
difficulty: medium
minutes: 15
concepts: generators, iterators, itertools, laziness

`lines` is an **iterator** over a log that can be far larger than memory: you can read it once, front to back. Return the first `k` lines that contain `" ERROR "`, with the trailing newline removed, and **stop reading** as soon as you have them. The grader counts how many lines you pull and fails a solution that reads past the `k`-th match.

`iter(["a INFO x\n", "b ERROR y\n", "c ERROR z\n", "d ERROR w\n"])` with `k = 2` gives `["b ERROR y", "c ERROR z"]` after reading three lines.

### Hints
- `list(lines)` or a `for` loop that never breaks reads everything.
- A generator expression filters lazily; `itertools.islice(it, k)` takes at most `k` items from it.
- With `k = 0`, read nothing.

### Starter
```python
def solve(lines, k):
    pass
```

### Solution
```python
from itertools import islice


def solve(lines, k):
    errors = (line.rstrip("\n") for line in lines if " ERROR " in line)
    return list(islice(errors, k))
```

### Files
```python file=problem.py
import random

from gymkit.spec import Problem


class _Counted:
    def __init__(self, items):
        self.items, self.pulled = iter(items), 0

    def __iter__(self):
        return self

    def __next__(self):
        item = next(self.items)
        self.pulled += 1
        return item


def reference(lines, k):
    return [line.rstrip("\n") for line in lines if " ERROR " in line][:k]


def needed(lines, k):
    if k == 0:
        return 0
    found = 0
    for i, line in enumerate(lines):
        found += " ERROR " in line
        if found == k:
            return i + 1
    return len(lines)


def call(module, args):
    lines, k = args
    stream = _Counted(lines)
    got = module.solve(stream, k)
    if stream.pulled > needed(lines, k):
        raise AssertionError(f"read {stream.pulled} lines; the first {k} errors end at line {needed(lines, k)}")
    return got


def big(seed, n=200_000, k=5):
    rng = random.Random(seed)
    lines = [f"2026-12-21T05:{i % 60:02d} {'ERROR' if rng.random() < 0.001 else 'INFO'} req {i}\n" for i in range(n)]
    return {"lines": lines, "k": k}


def cases():
    fixed = [
        (["a INFO x\n", "b ERROR y\n", "c ERROR z\n", "d ERROR w\n"], 2),
        ([], 3),
        (["x ERROR y\n"], 0),
        (["ERROR at start\n", "a ERROR\n", "an ERRORS b\n", "b  ERROR  c\n"], 5),
        (["q ERROR r"], 1),
        (["a ERROR b\n", "c INFO d\n"] * 50, 7),
    ]
    return [{"lines": l, "k": k} for l, k in fixed] + [{**big(3), "_name": "200k lines, 5 errors wanted"}]


def build():
    return Problem(slug="first_errors", title="Read only the errors you need", difficulty="medium",
                   summary="generators, iterators, itertools, laziness", params=["lines", "k"], reference=reference,
                   call=call, functional_cases=cases)
```

### Editorial
Each stage pulls from the one before only when asked. `islice` asks the filter for at most `k` items, the filter asks the file for lines until it finds a match, and nothing else runs. A `for` loop with `break` after the `k`-th match is the same thing written by hand.

Two details: `" ERROR "` with spaces doesn't match `"ERROR at start"` or `"ERRORS"`, which is why tokenized log formats put the level between delimiters. And `k = 0` must read nothing, which `islice` handles for free.

```python
from itertools import islice


def solve(lines, k):
    errors = (line.rstrip("\n") for line in lines if " ERROR " in line)
    return list(islice(errors, k))
```

## Trace a k-way merge
id: merge_trace
minutes: 5
summary: Heap state step by step for three streams, and why sorting everything is the wrong trade.
concepts: heapq, k-way merge

Three sorted streams, limit 4:

```text
s0: (1,a) (4,b) (9,c)
s1: (1,d) (2,e)
s2: (7,f)
```

The heap holds one `(ts, stream, position)` entry per stream that still has data.

| Step | Heap before pop | Pop | Output | Pull next from |
|---|---|---|---|---|
| 1 | (1,0,0) (1,1,0) (7,2,0) | (1,0,0) | a | s0 → (4,0,1) |
| 2 | (1,1,0) (4,0,1) (7,2,0) | (1,1,0) | d | s1 → (2,1,1) |
| 3 | (2,1,1) (4,0,1) (7,2,0) | (2,1,1) | e | s1 is empty |
| 4 | (4,0,1) (7,2,0) | (4,0,1) | b | nothing: limit reached |

Six entries exist; the merge read five (three to seed the heap, two refills) and never touched `(9,c)`. With 2000 streams of 500 lines and a limit of 1000, it reads at most 3000 lines; concatenating and sorting reads and sorts a million.

Failure case: putting `(ts, message)` in the heap. Two entries with the same timestamp compare by message, which reorders ties, and an entry whose payload isn't comparable raises `TypeError`.

## Merge sorted log streams
id: merge_logs
difficulty: hard
minutes: 25
concepts: heapq, k-way merge, iterators

Each of `k` servers writes a log sorted by timestamp. `streams` is a list of **iterators**, one per server, each yielding `[ts, message]` entries. Return the first `limit` entries of the merged log, ordered by timestamp, ties broken by stream index (lower first) and then by order within the stream.

Read only what you need. The grader counts the entries you pull: at most one per non-empty stream to start, plus one per entry you output. There can be 2000 streams of 500 entries with `limit = 1000`, so reading every stream to the end fails.

Streams `[[1, "a"], [5, "b"]]` and `[[1, "c"], [2, "d"]]` with limit 3 give `[[1, "a"], [1, "c"], [2, "d"]]`.

### Hints
- `next(stream, None)` reads one entry, or `None` at the end.
- Seed a heap with `(ts, stream_index, entry)` for each stream's first entry. Only one entry per stream is ever in the heap, so `(ts, stream_index)` is unique and the heap never compares entries.
- After popping from stream `i`, read stream `i`'s next entry only if you still need more output.

### Starter
```python
def solve(streams, limit):
    pass
```

### Solution
```python
import heapq


def solve(streams, limit):
    heads = []
    for i, stream in enumerate(streams):
        entry = next(stream, None)
        if entry is not None:
            heads.append((entry[0], i, entry))
    heapq.heapify(heads)
    out = []
    while heads and len(out) < limit:
        _, i, entry = heapq.heappop(heads)
        out.append(entry)
        if len(out) < limit:
            following = next(streams[i], None)
            if following is not None:
                heapq.heappush(heads, (following[0], i, following))
    return out
```

### Files
```python file=problem.py
import random

from gymkit.spec import Problem


class _Counted:
    def __init__(self, items, counter):
        self.items, self.counter = iter(items), counter

    def __iter__(self):
        return self

    def __next__(self):
        item = next(self.items)
        self.counter[0] += 1
        return item


def reference(streams, limit):
    tagged = [(entry[0], i, j, entry) for i, s in enumerate(streams) for j, entry in enumerate(s)]
    tagged.sort(key=lambda t: t[:3])
    return [t[3] for t in tagged[:limit]]


def call(module, args):
    streams, limit = args
    counter = [0]
    got = module.solve([_Counted(s, counter) for s in streams], limit)
    allowed = sum(1 for s in streams if s) + limit
    if counter[0] > allowed:
        raise AssertionError(f"read {counter[0]} entries; a merge that reads only what it needs reads at most {allowed}")
    return got


def big(seed, k=2000, per=500, limit=1000):
    rng = random.Random(seed)
    streams = []
    for i in range(k):
        ts, s = rng.randrange(1000), []
        for j in range(per):
            ts += rng.randrange(0, 5)
            s.append([ts, f"s{i} e{j}"])
        streams.append(s)
    return {"streams": streams, "limit": limit}


def cases():
    fixed = [
        ([], 5),
        ([[], []], 5),
        ([[[1, "a"], [5, "b"]], [[1, "c"], [2, "d"]]], 3),
        ([[[1, "a"], [5, "b"]], [[1, "c"], [2, "d"]]], 10),
        ([[[3, "x"], [3, "y"]], [[3, "z"]]], 3),
        ([[[0, "a"]], [], [[0, "b"]]], 0),
        ([[[2, "late"]], [[1, "early"], [9, "last"]]], 2),
        ([[[1, "a"], [4, "b"], [9, "c"]], [[1, "d"], [2, "e"]], [[7, "f"]]], 4),
    ]
    return [{"streams": s, "limit": n} for s, n in fixed] + [{**big(3, 50, 40, 600), "_name": "50 streams"},
                                                              {**big(4, 300, 200, 1000), "_name": "300 streams"},
                                                              {**big(5), "_name": "2000 streams of 500"}]


def build():
    return Problem(slug="merge_logs", title="Merge sorted log streams", difficulty="hard",
                   summary="heapq, k-way merge, iterators", params=["streams", "limit"], reference=reference,
                   call=call, functional_cases=cases, performance_case=big, time_limit_ms={"python": 60})
```

### Editorial
The heap holds at most one entry per stream, so each pop and push costs O(log k), and the loop runs `limit` times: O(k + limit · log k) time, and reads at most k + limit entries however long the streams are. Concatenating and sorting must read all N entries, which for real log files means reading every file to the end.

Reading the next entry only when more output is needed is what keeps the count at the bound. `heapq.merge` gives the same order when fed `(ts, i, j, entry)` tuples from generators, and stops reading when you stop iterating it.

```python
import heapq


def solve(streams, limit):
    heads = []
    for i, stream in enumerate(streams):
        entry = next(stream, None)
        if entry is not None:
            heads.append((entry[0], i, entry))
    heapq.heapify(heads)
    out = []
    while heads and len(out) < limit:
        _, i, entry = heapq.heappop(heads)
        out.append(entry)
        if len(out) < limit:
            following = next(streams[i], None)
            if following is not None:
                heapq.heappush(heads, (following[0], i, following))
    return out
```

# 5 · Classes, state and time
Objects that hold state across calls, and how to test code that depends on the clock.

## State, equality and the clock
id: py_classes
minutes: 8
summary: Dataclasses, hashing rules and passing time in instead of reading it.
concepts: classes, dataclasses, hashing, testing

A class bundles state with the operations that keep it consistent. `@dataclass` writes `__init__`, `__repr__` and `__eq__` for you.

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class Key:
    tenant: str
    route: str
```

Hashing has one rule: objects that compare equal must have equal hashes, and a hash must not change while the object sits in a dict or set. A plain `@dataclass` defines `__eq__`, so Python sets `__hash__` to `None` and instances can't be dict keys. `frozen=True` makes the fields read-only and generates a hash.

Code that calls `time.time()` inside its logic can only be tested by sleeping. Pass the time in instead:

```python
limiter.allow("tenant-a", now_ms=1_000)
```

Tests then replay exact timestamps, including the boundary at the window edge, in microseconds. Production wraps it: `limiter.allow(key, int(time.monotonic() * 1000))`. Use `monotonic` for intervals: wall-clock time can jump backwards when NTP corrects it.

A sliding-window limiter keeps, per client, the timestamps of recent accepted requests in a `deque`. Old entries leave from the left. The window `(now − w, now]` excludes a request exactly `w` ms old.

## Hash a dataclass
id: hash_eq
difficulty: medium
minutes: 2
concepts: dataclasses, hashing

```python
from dataclasses import dataclass

@dataclass
class Key:
    tenant: str

seen = {Key("a")}
```

What happens?

### Choices
- [ ] `seen` holds one key, hashed by identity
- [ ] `seen` holds one key, hashed by the `tenant` field
- [x] `TypeError: unhashable type: 'Key'`

### Explanation
`@dataclass` generates `__eq__`, and a class that defines `__eq__` without `__hash__` gets `__hash__ = None`. Use `frozen=True` (or `unsafe_hash=True` if you really need mutable keys).

## Lease pool connections
id: box_office
difficulty: medium
minutes: 18
concepts: dictionaries, state, invariants

A database proxy hands out connections from a pool of `capacity`. Process requests in order. Each request is `[client, n]` with a case-sensitive client ID and a non-negative integer `n`.

- `n > 0` leases `n` connections if the client holds none and at least `n` are free.
- `n == 0` releases every connection the client holds. The client may lease again later.
- Any other request is rejected and changes nothing.

Return `[free, rejected, holders]` with the holding clients sorted. With capacity 4 and `[["A", 3], ["B", 2], ["A", 0], ["B", 2], ["B", 1]]`: A leases 3 (free 1), B is rejected (2 > 1), A releases (free 4), B leases 2 (free 2), B is rejected because it already holds a lease. Return `[2, 2, ["B"]]`.

The invariant to keep: `free + sum(held.values()) == capacity` after every request.

### Hints
- Store each holder's lease size by client ID.
- Two branches change state: a valid release and a valid lease. Everything else is a rejection.
- Sorting a dictionary yields its keys.

### Starter
```python
def solve(capacity, requests):
    pass
```

### Solution
```python
def solve(capacity, requests):
    held = {}
    free = capacity
    rejected = 0
    for client, n in requests:
        if n == 0 and client in held:
            free += held.pop(client)
        elif n > 0 and client not in held and n <= free:
            held[client] = n
            free -= n
        else:
            rejected += 1
    return [free, rejected, sorted(held)]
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
Only two branches change the ledger, and in each the change to `free` is the exact opposite of the change to leased connections, so the invariant holds. Releasing a client with no lease, a second lease for the same client and an over-sized lease all fall through to the rejection branch. O(n + k log k) for n requests and k final holders.

## Find the window edge
id: window_edge
difficulty: medium
minutes: 3
concepts: sliding window, boundaries

A limiter allows 2 requests per client in any window `(now − 1000, now]`, in milliseconds. Client `u` was accepted at 0 and 10. Calls at 500 and 999 were rejected and not recorded.

What is the smallest integer `now` at which a third request from `u` is accepted?

### Answer
- 1000

### Explanation
At 1000 the window is `(0, 1000]`, which excludes the request at 0, so only one accepted request is inside. At 999 the window is `(−1, 999]` and still holds both. A limiter that writes `t < now − w` instead of `t <= now − w` keeps the 0 one millisecond too long and answers 1001.

## Build a sliding-window rate limiter
id: rate_limiter
difficulty: hard
minutes: 30
concepts: classes, deque, sliding window, API design

Implement `class RateLimiter` for an API gateway.

- `RateLimiter(limit, window_ms)`: at most `limit` accepted requests per client in any window of `window_ms` milliseconds.
- `allow(client, now_ms) -> bool`: accept the request if the client has fewer than `limit` accepted requests with timestamps in `(now_ms − window_ms, now_ms]`. Record only accepted requests.
- `retry_after(client, now_ms) -> int`: 0 if `allow` would accept now, otherwise the milliseconds until it would. It doesn't record anything.

Timestamps never decrease across calls. There can be 200 000 calls and 10 000 clients, and `limit` can be 10 000, so scanning a client's full history on every call is too slow.

With `limit = 2, window_ms = 1000`: `allow("u", 0)` and `allow("u", 10)` are true, `allow("u", 999)` is false and `retry_after("u", 999)` is 1, then `allow("u", 1000)` is true.

### Hints
- Keep one `collections.deque` of accepted timestamps per client.
- Before answering, drop timestamps `t` with `t <= now − window_ms` from the left.
- When the client is full, the oldest kept timestamp decides when a slot opens.

### Starter
```python
class RateLimiter:
    def __init__(self, limit, window_ms):
        pass

    def allow(self, client, now_ms):
        pass

    def retry_after(self, client, now_ms):
        pass
```

### Solution
```python
from collections import deque


class RateLimiter:
    def __init__(self, limit, window_ms):
        self.limit = limit
        self.window = window_ms
        self.log = {}

    def _live(self, client, now):
        q = self.log.setdefault(client, deque())
        while q and q[0] <= now - self.window:
            q.popleft()
        return q

    def allow(self, client, now_ms):
        q = self._live(client, now_ms)
        if len(q) < self.limit:
            q.append(now_ms)
            return True
        return False

    def retry_after(self, client, now_ms):
        q = self._live(client, now_ms)
        return 0 if len(q) < self.limit else q[0] + self.window - now_ms
```

### Files
```python file=problem.py
import random
from collections import deque

from gymkit.spec import Problem


class _Reference:
    def __init__(self, limit, window_ms):
        self.limit, self.window, self.log = limit, window_ms, {}

    def _live(self, client, now):
        q = self.log.setdefault(client, deque())
        while q and q[0] <= now - self.window:
            q.popleft()
        return q

    def allow(self, client, now):
        q = self._live(client, now)
        if len(q) < self.limit:
            q.append(now)
            return True
        return False

    def retry_after(self, client, now):
        q = self._live(client, now)
        return 0 if len(q) < self.limit else q[0] + self.window - now


def _drive(cls, limit, window_ms, ops):
    limiter = cls(limit, window_ms)
    out = []
    for op, client, now in ops:
        if op == "allow":
            out.append(bool(limiter.allow(client, now)))
        elif op == "retry_after":
            out.append(limiter.retry_after(client, now))
        else:
            raise ValueError(f"unknown op {op!r}")
    return out


def reference(limit, window_ms, ops):
    return _drive(_Reference, limit, window_ms, ops)


def call(module, args):
    if not hasattr(module, "RateLimiter"):
        raise AttributeError("define class RateLimiter")
    return _drive(module.RateLimiter, *args)


def big(seed, n=200_000, clients=10_000, limit=10_000):
    rng = random.Random(seed)
    now, ops = 0, []
    hot = [f"c{i}" for i in range(5)]
    for _ in range(n):
        now += rng.randrange(0, 3)
        client = rng.choice(hot) if rng.random() < 0.7 else f"c{rng.randrange(clients)}"
        ops.append(["allow" if rng.random() < 0.9 else "retry_after", client, now])
    return {"limit": limit, "window_ms": 60_000, "ops": ops}


def case(limit, window_ms, ops, name=None):
    c = {"limit": limit, "window_ms": window_ms, "ops": ops}
    return {**c, "_name": name} if name else c


def cases():
    a = lambda t, c="u": ["allow", c, t]
    r = lambda t, c="u": ["retry_after", c, t]
    return [
        case(2, 1000, [a(0), a(10), a(999), r(999), a(1000), a(1009), r(1009), a(1010)], "statement"),
        case(1, 100, [r(0), a(0), r(0), r(50), a(99), r(99), a(100)], "window edge"),
        case(2, 100, [a(0, "x"), a(0, "y"), a(0, "x"), a(0, "y"), a(0, "x"), r(0, "y"), r(0, "z")], "per client"),
        case(3, 50, [a(0), a(0), a(0), a(0), a(49), a(50), a(50), a(50), a(50), r(50)], "same instant"),
        case(2, 10, [a(0), a(5), a(6), a(7), a(15), a(16)], "rejections are not recorded"),
        case(1, 1, [a(0), a(0), a(1), a(1), r(1), r(2)], "1 ms window"),
        {**big(1, 20_000, 300, 50), "_name": "20k calls"},
        {**big(2), "_name": "200k calls, limit 10k"},
    ]


def build():
    return Problem(slug="rate_limiter", title="Build a sliding-window rate limiter", difficulty="hard",
                   summary="classes, deque, sliding window, API design", params=["limit", "window_ms", "ops"],
                   reference=reference, call=call, functional_cases=cases, performance_case=big,
                   time_limit_ms={"python": 600})
```

### Editorial
Each accepted timestamp enters a deque once and leaves once, so the total work over all calls is O(calls) amortized, however large `limit` is. Counting with `sum(1 for t in history if t > now - w)` is O(limit) per call: 200 000 calls × 10 000 entries is 2 × 10⁹ steps.

`retry_after` follows from the same deque: when the client is full, the oldest kept timestamp `t₀` leaves the window at `t₀ + w`, so the wait is `t₀ + w − now`. Recording rejected requests is the classic bug: a client that keeps retrying would lock itself out forever.

A production limiter would also evict idle clients (their deques become empty) and share state across gateway replicas, usually in Redis with a sorted set per key and the same arithmetic.

```python
from collections import deque


class RateLimiter:
    def __init__(self, limit, window_ms):
        self.limit = limit
        self.window = window_ms
        self.log = {}

    def _live(self, client, now):
        q = self.log.setdefault(client, deque())
        while q and q[0] <= now - self.window:
            q.popleft()
        return q

    def allow(self, client, now_ms):
        q = self._live(client, now_ms)
        if len(q) < self.limit:
            q.append(now_ms)
            return True
        return False

    def retry_after(self, client, now_ms):
        q = self._live(client, now_ms)
        return 0 if len(q) < self.limit else q[0] + self.window - now_ms
```

# 6 · Project · Resolve a build
A build tool reads target declarations and decides what to build first. Get the order deterministic, and report broken graphs usefully.

## Plan the resolver
id: py_project
minutes: 7
summary: Topological order with Kahn's algorithm, deterministic tie-breaks and error reporting.
concepts: graphs, topological sort, heapq, error reporting

Each target lists the targets it depends on. A valid build order puts every dependency before its users. Kahn's algorithm produces one:

1. Count each target's unbuilt dependencies.
2. Put every target with count 0 into a "ready" set.
3. Repeatedly take a ready target, append it to the order and decrement the count of each target that uses it. Targets that reach 0 become ready.

If the order ends shorter than the target list, the rest are stuck: each is on a cycle or waits for a target that is. That set is what a user needs to see, not "graph has a cycle".

Many orders are valid. Build tools pick one deterministically so that logs and caches are reproducible. Using a min-heap as the ready set gives the **lexicographically smallest** valid order. Sorting the ready list each round gives the same order in O(n² log n).

A reference to a target that doesn't exist is a different error, and usually a typo. Report it before trying to order anything.

| Graph | Result |
|---|---|
| `app → lib, log`; `lib → log`; `log` | `["ok", ["log", "lib", "app"]]` |
| `a → b`; `b → a`; `c → a`; `d` | `["cycle", ["a", "b", "c"]]` |
| `a → x, b`; `b → y` | `["missing", ["x", "y"]]` |

## Trace Kahn's algorithm
id: kahn_trace
difficulty: medium
minutes: 4
concepts: topological sort, heaps

Targets: `api → db, log`; `db → log`; `cli → log`; `log`. Run Kahn's algorithm with a min-heap as the ready set.

| Step | Pop | Ready heap after | Order |
|---|---|---|---|
| start | | `[log]` | |
| 1 | `log` | `[cli, db]` | `log` |
| 2 | `cli` | `[db]` | `log, cli` |
| 3 | ? | ? | ? |

Now add `log → api`. How many targets end up in the order?

### Answer
- 0

### Explanation
Without the new edge, step 3 pops `db`, which drops `api` to zero, and the order is `log, cli, db, api`. With `log → api`, `log` waits for `api`, and `api` waits for `log` directly and through `db`, so `api`, `db` and `log` are all on cycles (`api → log → api` and `api → db → log → api`). No count starts at 0 and the heap is empty from the start. `cli` is on no cycle; it is blocked only because it depends on `log`. All four are reported, and only `cli` is there purely as a dependent.

## Order the build
id: build_order
difficulty: hard
minutes: 35
concepts: graphs, topological sort, heapq

`targets` is a list of `[name, dependencies]`. Names are unique strings. A dependency list may repeat a name or name the target itself.

- If any dependency names an undeclared target, return `["missing", sorted_unknown_names]` (each name once).
- Otherwise, if some targets can't be ordered, return `["cycle", sorted_names_of_every_unbuildable_target]`.
- Otherwise return `["ok", order]` with the lexicographically smallest valid order (string comparison).

Graphs can have 100 000 targets and 500 000 edges.

### Hints
- Turn each dependency list into a set first. Duplicates otherwise inflate the counts.
- Store the reverse edges, dependency → users, so that finishing a target touches only its users.
- `heapq` on the names gives the smallest ready target at each step.

### Starter
```python
def solve(targets):
    pass
```

### Solution
```python
import heapq
from collections import defaultdict


def solve(targets):
    deps = {name: set(ds) for name, ds in targets}
    missing = sorted({d for ds in deps.values() for d in ds} - deps.keys())
    if missing:
        return ["missing", missing]
    users = defaultdict(list)
    waiting = {}
    for name, ds in deps.items():
        waiting[name] = len(ds)
        for d in ds:
            users[d].append(name)
    ready = [name for name, count in waiting.items() if count == 0]
    heapq.heapify(ready)
    order = []
    while ready:
        name = heapq.heappop(ready)
        order.append(name)
        for user in users[name]:
            waiting[user] -= 1
            if waiting[user] == 0:
                heapq.heappush(ready, user)
    if len(order) < len(deps):
        return ["cycle", sorted(deps.keys() - set(order))]
    return ["ok", order]
```

### Files
```python file=problem.py
import heapq
import random
from collections import defaultdict

from gymkit.spec import Problem


def reference(targets):
    deps = {name: set(ds) for name, ds in targets}
    missing = sorted({d for ds in deps.values() for d in ds} - deps.keys())
    if missing:
        return ["missing", missing]
    users = defaultdict(list)
    waiting = {}
    for name, ds in deps.items():
        waiting[name] = len(ds)
        for d in ds:
            users[d].append(name)
    ready = [name for name, count in waiting.items() if count == 0]
    heapq.heapify(ready)
    order = []
    while ready:
        name = heapq.heappop(ready)
        order.append(name)
        for user in users[name]:
            waiting[user] -= 1
            if waiting[user] == 0:
                heapq.heappush(ready, user)
    if len(order) < len(deps):
        return ["cycle", sorted(deps.keys() - set(order))]
    return ["ok", order]


def big(seed, n=100_000, edges=5, cycle=False):
    rng = random.Random(seed)
    names = [f"//pkg{rng.randrange(10**6):06d}:t{i}" for i in range(n)]
    targets = [[names[0], []]]
    for i in range(1, n):
        targets.append([names[i], [names[rng.randrange(i)] for _ in range(rng.randrange(edges * 2))]])
    if cycle:
        # A guaranteed cycle a -> b -> c -> a, a target that depends on it, and one that doesn't.
        targets += [["//cyc:a", ["//cyc:b"]], ["//cyc:b", ["//cyc:c", names[0]]], ["//cyc:c", ["//cyc:a"]],
                    ["//cyc:user", ["//cyc:a", names[1]]], ["//cyc:free", [names[2]]]]
    rng.shuffle(targets)
    return {"targets": targets}


def cases():
    fixed = [
        [],
        [["app", ["lib", "log"]], ["lib", ["log"]], ["log", []]],
        [["a", ["b"]], ["b", ["a"]], ["c", ["a"]], ["d", []]],
        [["a", ["x", "b"]], ["b", ["y", "x"]]],
        [["a", ["a"]]],
        [["b", []], ["a", []], ["c", []]],
        [["z", []], ["a", ["z"]], ["m", []]],
        [["top", ["mid", "mid", "base"]], ["mid", ["base"]], ["base", []]],
        [["a", ["b"]], ["b", ["c"]], ["c", ["b"]], ["d", ["a"]], ["e", []]],
        [["B", []], ["a", []], ["_", []]],
    ]
    looped = big(2, 2_000, cycle=True)
    blocked = ["//cyc:a", "//cyc:b", "//cyc:c", "//cyc:user"]
    assert reference(looped["targets"]) == ["cycle", blocked]
    return [{"targets": t} for t in fixed] + [
        {**big(1, 2_000), "_name": "2k targets"},
        {**looped, "_name": "2k targets with a cycle and a dependent outside it"},
        {**big(3), "_name": "100k targets"},
    ]


def build():
    return Problem(slug="build_order", title="Order the build", difficulty="hard",
                   summary="graphs, topological sort, heapq", params=["targets"], reference=reference,
                   functional_cases=cases, performance_case=big, time_limit_ms={"python": 2500})
```

### Editorial
Validation first: collect every referenced name and subtract the declared ones. Then Kahn's algorithm with a heap. Each target is pushed and popped once (O(n log n)) and each deduplicated edge is relaxed once (O(e)).

The stuck set is exactly the targets never popped: a target on a cycle never reaches count 0, and neither does anything downstream of it. Reporting the whole set, sorted, lets the user find the cycle without a second tool.

Common mistakes: counting a repeated dependency twice but decrementing once (the target never becomes ready), scanning all targets for a ready one each round (O(n²)), and DFS-based orders that are valid but not the smallest.

```python
import heapq
from collections import defaultdict


def solve(targets):
    deps = {name: set(ds) for name, ds in targets}
    missing = sorted({d for ds in deps.values() for d in ds} - deps.keys())
    if missing:
        return ["missing", missing]
    users = defaultdict(list)
    waiting = {}
    for name, ds in deps.items():
        waiting[name] = len(ds)
        for d in ds:
            users[d].append(name)
    ready = [name for name, count in waiting.items() if count == 0]
    heapq.heapify(ready)
    order = []
    while ready:
        name = heapq.heappop(ready)
        order.append(name)
        for user in users[name]:
            waiting[user] -= 1
            if waiting[user] == 0:
                heapq.heappush(ready, user)
    if len(order) < len(deps):
        return ["cycle", sorted(deps.keys() - set(order))]
    return ["ok", order]
```
