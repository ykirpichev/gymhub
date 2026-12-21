---
id: python
title: Python
publish: upload
langs: python
gpu: false
order: 2.2
---

Learn Python by writing it, from your first script to the standard library, data structures, concurrency and tests. Each chapter starts with short lessons built around complete programs you can run, followed by coding labs with realistic input, edge cases and large inputs. The last chapter is a project: a build-order resolver.

- [The Python Tutorial](https://docs.python.org/3/tutorial/): The language, in order.
- [The Python Standard Library](https://docs.python.org/3/library/): Every module used here.
- [Python time complexity](https://wiki.python.org/moin/TimeComplexity): Costs of list, dict, set and deque operations.

# 1 · First program, numbers and functions
Run a script, call a function, and calculate with integers, floats and names that point at objects.

## Your first Python program
id: py_first
minutes: 7
summary: Run a script from the terminal, define and call a function, and check a result with assert.
concepts: python3, scripts, def, print, assert, REPL

Install Python 3.11 or newer from [python.org](https://www.python.org/downloads/) or your package manager. Check it in a terminal with `python3 --version`. Save this file as `area.py` and run `python3 area.py`.

```python
def area(width, height):
    return width * height


def main():
    w = 6
    h = 4
    result = area(w, h)
    print(f"{w} by {h} = {result}")
    assert result == 24


if __name__ == "__main__":
    main()
```

The program prints `6 by 4 = 24`.

| Syntax | Meaning here |
|---|---|
| `def area(width, height):` | Define a function with two parameters. The colon starts its body. |
| indentation | The body is the indented lines. Python has no braces; use four spaces. |
| `return width * height` | The caller gets the product back. A function without `return` returns `None`. |
| `w = 6` | Bind the name `w` to the integer 6. Names have no declared type. |
| `f"{w} by {h}"` | An f-string: expressions in braces are formatted into the text. |
| `assert result == 24` | Stop with `AssertionError` if the condition is false. A passing assert prints nothing. |
| `if __name__ == "__main__":` | True when the file is run directly, false when another file imports it. |

**Make Python explain an error.** Change `return width * height` to `return width * heigth` and run again. The traceback ends with `NameError: name 'heigth' is not defined` and shows the line. Python checks names only when the line runs, so a typo in a branch that never runs goes unnoticed: tests have to reach every branch.

Run `python3` with no file to get the interactive prompt `>>>`. Type an expression and it prints the value; `help(str.split)` shows documentation. Leave with `exit()`.

Every lesson has a complete program like this one. The graded exercises call your function for you, so keep the given signature and write its body.

## Numbers, names and functions
id: py_values
minutes: 10
summary: int and float arithmetic, truthiness, default and keyword arguments, and names that share one object.
concepts: int, float, division, None, arguments, aliasing

```python
def split_seconds(total, unit=60):
    return total // unit, total % unit


def connect(host, port=5432, *, timeout=5.0):
    return f"{host}:{port} timeout={timeout}"


def main():
    assert 7 / 2 == 3.5 and 7 // 2 == 3 and 7 % 2 == 1
    assert -7 // 2 == -4 and -7 % 2 == 1      # // floors toward minus infinity
    assert 2 ** 100 > 10 ** 30                  # ints never overflow
    assert 0.1 + 0.2 != 0.3                     # floats are binary fractions
    assert round(2.5) == 2 and round(3.5) == 4  # ties go to the even number

    minutes, seconds = split_seconds(125)       # a tuple, unpacked
    assert (minutes, seconds) == (2, 5)
    assert split_seconds(125, unit=100) == (1, 25)
    assert connect("db", timeout=1) == "db:5432 timeout=1"

    a = [1, 2]
    b = a                                       # same list, two names
    c = a[:]                                    # a copy
    b.append(3)
    assert a == [1, 2, 3] and c == [1, 2]

    for empty in (None, 0, 0.0, "", [], {}):
        assert not empty                        # falsy; everything else is truthy
    print(minutes, seconds, a, c)


main()
```

The program prints `2 5 [1, 2, 3] [1, 2]`.

`/` always returns a float, `//` floors and `%` takes the sign of the divisor, so `-7 // 2` is −4. Money is integer cents or `decimal.Decimal`, never `float`.

Parameters with defaults come after those without. Arguments after `*` must be passed by keyword, which keeps calls like `connect("db", timeout=1)` readable. `*args` collects extra positional arguments into a tuple, `**kwargs` extra keyword arguments into a dict.

Assignment binds a name to an object; it never copies. Two bugs follow:

- **Defaults are evaluated once**, when `def` runs. `def f(seen=[])` shares one list across calls. Use `seen=None` and create the list inside.
- **Closures read variables when they run.** `[lambda: i for i in range(3)]` all return 2. Bind with `lambda i=i: i`.

Compare with `None` using `is None`; use `==` for values.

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
def solve(price, calls):
    pass
```

### Solution
```python
def solve(price, calls):
    subtotal = price * calls
    if 0 < calls < 6:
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
Only batches of 1 to 5 calls pay the fee. `0 < calls < 6` checks both ends in one expression; testing 0, 5 and 6 covers every boundary.

```python
def solve(price, calls):
    subtotal = price * calls
    if 0 < calls < 6:
        return subtotal + 100
    return subtotal
```

## Format a byte count
id: format_bytes
difficulty: easy
minutes: 10
concepts: f-strings, loops, rounding

Disk and memory tools print sizes in binary units. Write `solve(n)` for a non-negative integer number of bytes:

- Below 1024, print the integer and `B`: `"512 B"`.
- Otherwise divide by 1024 until the value is below 1024, using `KiB`, `MiB`, `GiB`, `TiB` (stop at `TiB`), and print one decimal place: `"1.5 KiB"`.
- If one decimal place would show `1024.0`, use the next unit instead: 1 048 575 bytes is `"1.0 MiB"`, not `"1024.0 KiB"`.

### Hints
- `f"{v:.1f}"` formats with one decimal place.
- Compare the rounded value, `round(v, 1)`, with 1024 before you choose the unit.

### Starter
```python
def solve(n):
    pass
```

### Solution
```python
def solve(n):
    if n < 1024:
        return f"{n} B"
    v = float(n)
    for unit in ["KiB", "MiB", "GiB", "TiB"]:
        v /= 1024
        if round(v, 1) < 1024 or unit == "TiB":
            return f"{v:.1f} {unit}"
```

### Tests
```python
solve(0) == "0 B"
solve(1023) == "1023 B"
solve(1024) == "1.0 KiB"
solve(1536) == "1.5 KiB"
solve(1048575) == "1.0 MiB"
solve(1048576) == "1.0 MiB"
solve(5368709121) == "5.0 GiB"
solve(1000000000000000) == "909.5 TiB"
solve(1152921504606846976) == "1048576.0 TiB"
solve(1048552) == "1.0 MiB"
```

### Editorial
Dividing until the value is below 1024 is not enough: 1023.97 KiB prints as `1024.0 KiB`. Decide on the rounded value. Beyond the last unit, keep the last unit.

# 2 · Control flow and strings
Branch, loop and slice text: enough to validate and parse real input.

## Branches, loops and strings
id: py_strings
minutes: 10
summary: if/elif, for and while loops, range, enumerate, str methods, slicing and f-string formats.
concepts: if, for, while, range, enumerate, str, slicing, f-strings

```python
def classify(status):
    if status >= 500:
        return "server error"
    elif status >= 400:
        return "client error"
    return "ok"


def leading_digits(s):
    i = 0
    while i < len(s) and "0" <= s[i] <= "9":   # chained comparison
        i += 1
    return s[:i], s[i:]


def main():
    assert classify(503) == "server error" and classify(200) == "ok"
    assert [n for n in range(10, 0, -3)] == [10, 7, 4, 1]   # start, stop (excluded), step

    for i, code in enumerate([200, 404, 500]):
        if code >= 500:
            break
    else:
        i = None                                # else runs only when the loop did not break
    assert i == 2

    s = "2m500ms"
    assert s[0] == "2" and s[-2:] == "ms" and s[::-1] == "sm005m2"
    assert s[5:100] == "ms"                     # slices never raise IndexError
    assert leading_digits(s) == ("2", "m500ms")
    assert " GET /a ".strip().split() == ["GET", "/a"]
    assert "k=v=w".split("=", 1) == ["k", "v=w"]
    assert ",".join(["a", "b"]) == "a,b" and "ms" in s
    assert "²".isdigit() and not "²".isascii()  # isdigit accepts more than 0-9
    assert int(" 42 ") == 42 and str(42) == "42"

    ratio, count = 0.25, 3
    line = f"{'api':<5}|{ratio:.1%}|{count:>4}|{count:03d}"
    print(line)
    assert line == "api  |25.0%|   3|003"


main()
```

The program prints `api  |25.0%|   3|003`.

Strings are immutable sequences of Unicode characters: indexing, slicing, `len` and `in` work as on lists, and every method returns a new string. `s[a:b]` includes `a` and excludes `b`; negative indices count from the end.

`for` walks any iterable. Use `range` for counts, `enumerate` when you need the index and `zip` to walk two sequences together. `while` is for loops whose end depends on the data, like scanning digits. `break` leaves the loop and `continue` skips to the next item. Python 3.10's `match` statement dispatches on the shape of a value; `if`/`elif` covers most cases.

A format spec follows the colon in an f-string: `<5` and `>4` align in a width, `03d` pads with zeros, `.1%` multiplies by 100 and adds `%`, `.2f` fixes two decimals.

## Check: values and functions
id: py_basics_check
difficulty: easy
minutes: 4
concepts: aliasing, defaults, closures, f-strings

Fill in what each snippet prints.

### Blanks
```python
a = [1, 2]; b = a; c = a[:]; b.append(3)
print(len(a), len(c))                     # [[3 2]]

def add(x, acc=[]):
    acc.append(x); return len(acc)
add(1); print(add(2))                      # [[2]]

fs = [lambda: i * 10 for i in range(4)]
print(sum(f() for f in fs))               # [[120]]

print(f"{7 / 2:.2f}|{'ok':*>4}|{12:03d}")  # [[3.50|**ok|012]]

print(0.1 + 0.2 == 0.3, 2**70 > 10**21)   # [[False True]]
```

### Explanation
`b` and `a` are one list; `c` is a copy. The default list survives between calls. Every lambda reads `i` after the loop ends, when it is 3. Python ints never overflow, floats are binary fractions.

## Track a connection pool
id: remaining_seats
difficulty: easy
minutes: 10
concepts: loops, lists, state

Maintain a running balance initialized to `capacity`. Subtract a requested number of connections only if the entire request fits. Return the free count **after every request**, including rejections, and continue processing after a rejection. Request sizes are positive. Capacity can be zero.

With 4 free connections and requests `[3, 5, 1]`, return `[1, 1, 0]`.

### Hints
- Create the result list before the loop.
- Only the subtraction belongs inside the condition. Record the balance on every iteration.

### Starter
```python
def solve(capacity, requests):
    pass
```

### Solution
```python
def solve(capacity, requests):
    history = []
    for size in requests:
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
def solve(capacity, requests):
    history = []
    for size in requests:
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

Write `solve(text)` to convert a duration such as `1h30m` or `250ms` into **milliseconds**. Return `None` for invalid text.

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

# 3 · Lists, tuples, dicts and sets
Lists, tuples, dicts and sets, comprehensions and sorting. Pick the container by the operation you repeat.

## Lists, dicts, sets and comprehensions
id: py_collections
minutes: 10
summary: The four built-in containers, slicing, unpacking, comprehensions, sorting with keys and what each operation costs.
concepts: lists, dicts, sets, tuples, comprehensions, sorting

```python
def main():
    xs = [5, 3, 8]
    xs.append(1)
    assert xs[1:3] == [3, 8]                     # a slice is a new list
    first, *rest = xs
    assert (first, rest) == (5, [3, 8, 1])

    point = (2, 3)                               # tuple: immutable, hashable, usable as a key
    grid = {point: "rock"}

    hits = {"a": 2}
    hits["b"] = hits.get("b", 0) + 1             # read with a default
    assert list(hits.items()) == [("a", 2), ("b", 1)]   # dicts keep insertion order

    seen = {"a", "b"}
    assert "a" in seen and seen | {"c"} == {"a", "b", "c"}

    squares = [x * x for x in xs if x > 2]
    by_len = {w: len(w) for w in ["ab", "c"]}
    counts = {"a": 2, "b": 2, "c": 5}
    ranked = sorted(counts, key=lambda k: (-counts[k], k))   # count desc, then name
    print(squares, by_len, ranked, grid[(2, 3)])
    assert ranked == ["c", "a", "b"]


main()
```

The program prints `[25, 9, 64] {'ab': 2, 'c': 1} ['c', 'a', 'b'] rock`.

| Operation | list | dict / set |
|---|---|---|
| `x in c` | O(n) | O(1) average |
| append / add | O(1) amortized | O(1) average |
| `pop(0)` / `insert(0, x)` | O(n) | n/a |
| `sorted(c)` | O(n log n), stable | O(n log n) |

Keys of a dict and members of a set must be hashable: numbers, strings and tuples of them, not lists. `sorted` is stable, and tuple keys compare left to right, so negate a number to sort it descending inside an otherwise ascending key.

## Check: collections
id: collections_check
difficulty: easy
minutes: 4
concepts: slicing, unpacking, sorting, comprehensions

Fill in the results.

### Blanks
```python
xs = [4, 1, 3, 1]
sum(xs[1:3])                               # [[4]]
head, *tail = xs; len(tail)                # [[3]]
sorted({"b": 2, "a": 2, "c": 5}.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]   # [[c]]
len({x % 3 for x in range(10)})            # [[3]]
",".join(w for w in ["db", "api", "io"] if len(w) == 2)   # [[db,io]]
```

### Explanation
Slices exclude the end index. The starred name takes everything left over. Sorting by `(-count, name)` puts the highest count first. A set comprehension keeps one copy of each remainder.

## Build an inverted index
id: invert_index
difficulty: easy
minutes: 12
concepts: dicts, sets, comprehensions, sorting

A search service maps each word to the documents that contain it. `docs` is a list of `[doc_id, text]`. Lowercase the text and split it on whitespace. Return `[word, doc_ids]` pairs sorted by word, each `doc_ids` sorted and without duplicates.

`[[2, "Disk full"], [1, "disk OK"]]` gives `[["disk", [1, 2]], ["full", [2]], ["ok", [1]]]`.

### Hints
- `index.setdefault(word, set()).add(doc_id)` builds a dict of sets in one line.
- `str.split()` with no argument splits on any run of whitespace and drops empty strings.

### Starter
```python
def solve(docs):
    pass
```

### Solution
```python
def solve(docs):
    index = {}
    for doc_id, text in docs:
        for word in text.lower().split():
            index.setdefault(word, set()).add(doc_id)
    return [[w, sorted(ids)] for w, ids in sorted(index.items())]
```

### Tests
```python
solve([[2, "Disk full"], [1, "disk OK"]]) == [["disk", [1, 2]], ["full", [2]], ["ok", [1]]]
solve([]) == []
solve([[1, "   "]]) == []
solve([[3, "a a  A\tb"], [1, "b\nb"]]) == [["a", [3]], ["b", [1, 3]]]
solve([[10, "x"], [9, "x"], [10, "y"]]) == [["x", [9, 10]], ["y", [10]]]
```

### Editorial
A set per word removes duplicate document ids as you go. Sorting the dict's items sorts by word, because tuples compare their first element first.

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
def solve(records):
    pass
```

### Solution
```python
def solve(records):
    totals = {}
    for name, n in records:
        totals[name] = totals.get(name, 0) + n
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
def solve(records):
    totals = {}
    for name, n in records:
        totals[name] = totals.get(name, 0) + n
    return sorted(totals, key=lambda name: (-totals[name], name))
```

## Flag retried requests
id: repeat_scans
difficulty: medium
minutes: 12
concepts: sets, membership, order

Return each repeated request ID **once**, in the order of its second occurrence. IDs are case-sensitive strings.

`["B", "A", "A", "B", "A"]` gives `["A", "B"]`.

### Hints
- An ID has three states: unseen, seen once, already reported.
- A second set remembers what you've reported.

### Starter
```python
def solve(ids):
    pass
```

### Solution
```python
def solve(ids):
    seen = set()
    reported = set()
    out = []
    for rid in ids:
        if rid in seen and rid not in reported:
            reported.add(rid)
            out.append(rid)
        seen.add(rid)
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
def solve(ids):
    seen = set()
    reported = set()
    out = []
    for rid in ids:
        if rid in seen and rid not in reported:
            reported.add(rid)
            out.append(rid)
        seen.add(rid)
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

# 4 · Functions as values
Closures, decorators, `functools` and higher-order code.

## Closures and decorators
id: py_functions
minutes: 9
summary: First-class functions, closures with nonlocal, decorators with arguments and functools.wraps.
concepts: closures, decorators, functools.wraps, partial

```python
import functools
import time


def counter():
    n = 0
    def bump():
        nonlocal n                               # without it, n += 1 makes n local and fails
        n += 1
        return n
    return bump


def timed(fn):
    @functools.wraps(fn)                         # keep fn.__name__ and __doc__
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        try:
            return fn(*args, **kwargs)
        finally:
            wrapper.last_ms = (time.perf_counter() - start) * 1000
    return wrapper


@timed                                           # the same as total = timed(total)
def total(*xs):
    return sum(xs)


def main():
    c = counter()
    c()
    c()
    assert c() == 3
    ops = {"add": lambda a, b: a + b, "max": max}    # functions are values
    assert ops["add"](2, 7) == 9 and ops["max"](2, 7) == 7
    square = functools.partial(pow, exp=2)
    assert square(9) == 81
    assert total(1, 2, 3) == 6 and total.last_ms >= 0
    print(c(), total.__name__)


main()
```

The program prints `4 total`.

Each `counter()` call creates a new `n` that its `bump` keeps alive: a closure. A decorator takes a function and returns a replacement; `@timed` above `def total` means `total = timed(total)`. A decorator **with arguments** is one level deeper: `@retry(3)` means `f = retry(3)(f)`, so `retry` returns the decorator. Without `functools.wraps` every decorated function is called `wrapper` in logs and tracebacks.

## Check: functions
id: functions_check
difficulty: medium
minutes: 3
concepts: closures, decorators

Fill in the results.

### Blanks
```python
c = counter(); c(); c(); print(c())                  # [[3]]

def twice(fn):
    def w(*a): return fn(fn(*a))
    return w
@twice
def inc(x): return x + 1
print(inc(5), inc.__name__)                           # [[7 w]]

print(functools.partial(pow, 2)(10))                  # [[1024]]
```

### Explanation
Each `counter()` call makes its own `n`. `@twice` replaced `inc` with `w`, and without `functools.wraps` the name is lost. `partial(pow, 2)` fixes the base.

## Run a transform pipeline
id: apply_steps
difficulty: easy
minutes: 15
concepts: functions as values, closures, dispatch tables

A metrics agent reads transforms from config as strings and applies them in order to every value:

| Step | Effect |
|---|---|
| `scale:k` | `x * k` |
| `offset:d` | `x + d` |
| `clamp:lo:hi` | `min(max(x, lo), hi)` |
| `abs` | `abs(x)` |

Arguments are integers (`int` accepts `+3` and `-2`). Return the transformed values, or `None` if any step is unknown, has the wrong number of arguments or a non-integer argument, even when `values` is empty. Parse the steps once, not once per value.

`solve([1, -5, 50], ["scale:3", "offset:-2", "clamp:0:100"])` gives `[1, 0, 100]`.

### Hints
- A dict maps each step name to its argument count and a function that builds the transform: `"scale": (1, lambda k: lambda x: x * k)`.
- `name, *raw = step.split(":")` separates the name from its arguments.
- Build the list of functions first, then run each value through it.

### Starter
```python
def solve(values, steps):
    pass
```

### Solution
```python
STEPS = {
    "scale": (1, lambda k: lambda x: x * k),
    "offset": (1, lambda d: lambda x: x + d),
    "clamp": (2, lambda lo, hi: lambda x: min(max(x, lo), hi)),
    "abs": (0, lambda: abs),
}


def compile_steps(steps):
    fns = []
    for step in steps:
        name, *raw = step.split(":")
        if name not in STEPS:
            return None
        arity, make = STEPS[name]
        if len(raw) != arity:
            return None
        try:
            args = [int(a) for a in raw]
        except ValueError:
            return None
        fns.append(make(*args))
    return fns


def solve(values, steps):
    fns = compile_steps(steps)
    if fns is None:
        return None
    out = []
    for x in values:
        for fn in fns:
            x = fn(x)
        out.append(x)
    return out
```

### Tests
```python
solve([1, -5, 50], ["scale:3", "offset:-2", "clamp:0:100"]) == [1, 0, 100]
solve([5], ["offset:1", "scale:2"]) == [12]
solve([5], ["scale:2", "offset:1"]) == [11]
solve([-4, 4], ["abs", "scale:-1"]) == [-4, -4]
solve([7], ["offset:+3", "scale:2"]) == [20]
solve([1, 2], []) == [1, 2]
solve([], ["scale:2"]) == []
solve([1], ["sqrt"]) == None
solve([], ["bogus"]) == None
solve([1], ["clamp:5"]) == None
solve([1], ["abs:1"]) == None
solve([1], ["scale:x"]) == None
solve([1], ["scale:1.5"]) == None
```

### Editorial
Each entry in `STEPS` is a factory: called with the parsed arguments, it returns a closure that remembers them. Validation happens once while building the list, so a bad step is reported even for empty input and the per-value loop only calls functions. Adding a step means adding one dict entry, not another `elif`.

```python
STEPS = {
    "scale": (1, lambda k: lambda x: x * k),
    "offset": (1, lambda d: lambda x: x + d),
    "clamp": (2, lambda lo, hi: lambda x: min(max(x, lo), hi)),
    "abs": (0, lambda: abs),
}


def solve(values, steps):
    fns = []
    for step in steps:
        name, *raw = step.split(":")
        if name not in STEPS or len(raw) != STEPS[name][0]:
            return None
        try:
            fns.append(STEPS[name][1](*map(int, raw)))
        except ValueError:
            return None
    out = []
    for x in values:
        for fn in fns:
            x = fn(x)
        out.append(x)
    return out
```

## Write a retry decorator
id: retry_decorator
difficulty: medium
minutes: 20
concepts: decorators, exceptions, functools.wraps

Clients retry calls that fail with transient errors. Write `retry(times, on)`:

- `times` is the total number of attempts (at least 1). `on` is a tuple of exception classes.
- The decorated function is called until it returns. If it raises one of `on`, try again while attempts remain; after the last attempt, re-raise that exception.
- Any other exception propagates immediately, without a retry.
- Keep the decorated function's `__name__` and `__doc__`.

```python
@retry(3, on=(TimeoutError,))
def fetch(): ...
```

The grader decorates functions that fail a set number of times and checks the result, the attempt count and the name.

### Hints
- Three levels: `retry(times, on)` returns `decorate(fn)`, which returns `wrapper(*args, **kwargs)`.
- `except on:` accepts a tuple of classes.
- A bare `raise` inside `except` re-raises the current exception with its traceback.

### Starter
```python
def retry(times, on):
    def decorate(fn):
        return fn
    return decorate
```

### Solution
```python
import functools


def retry(times, on):
    def decorate(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            for attempt in range(times):
                try:
                    return fn(*args, **kwargs)
                except on:
                    if attempt == times - 1:
                        raise
        return wrapper
    return decorate
```

### Files
```python file=problem.py
from gymkit.spec import Problem

ERRORS = {"TimeoutError": TimeoutError, "ConnectionError": ConnectionError, "ValueError": ValueError}


def reference(times, on, failures):
    attempts = 0
    for exc in failures + [None]:
        attempts += 1
        if exc is None:
            return ["ok", attempts, "fetch", "Fetch a thing."]
        if exc not in on or attempts == times:
            return [exc, attempts, "fetch", "Fetch a thing."]


def call(module, args):
    times, on, failures = args
    state = {"calls": 0}

    def fetch(x, scale=1):
        """Fetch a thing."""
        state["calls"] += 1
        if state["calls"] <= len(failures):
            raise ERRORS[failures[state["calls"] - 1]]("try again")
        return x * scale

    wrapped = module.retry(times, tuple(ERRORS[n] for n in on))(fetch)
    try:
        got = wrapped(2, scale=3)
        outcome = "ok" if got == 6 else f"returned {got!r}"
    except Exception as e:
        outcome = type(e).__name__
    return [outcome, state["calls"], getattr(wrapped, "__name__", None), getattr(wrapped, "__doc__", None)]


def cases():
    rows = [
        (3, ["TimeoutError"], []),
        (3, ["TimeoutError"], ["TimeoutError", "TimeoutError"]),
        (3, ["TimeoutError"], ["TimeoutError"] * 3),
        (1, ["TimeoutError"], ["TimeoutError"]),
        (5, ["TimeoutError"], ["ValueError"]),
        (5, ["TimeoutError", "ConnectionError"], ["ConnectionError", "TimeoutError", "ValueError"]),
        (4, ["ConnectionError"], ["ConnectionError"] * 2),
        (2, [], ["TimeoutError"]),
    ]
    return [{"times": t, "on": o, "failures": f} for t, o, f in rows]


def build():
    return Problem(slug="retry_decorator", title="Write a retry decorator", difficulty="medium",
                   summary="decorators, exceptions, functools.wraps", params=["times", "on", "failures"],
                   reference=reference, functional_cases=cases, call=call)
```

### Editorial
A decorator with arguments is a function that returns a decorator. The retry loop catches only the listed classes, so a `ValueError` (a bug, not a transient failure) surfaces at once. `except ()` catches nothing, which is why `on=()` never retries. `functools.wraps` copies the name and docstring; without it the grader sees `wrapper`.

# 5 · Classes and errors
Dataclasses, special methods, exceptions and context managers.

## Classes, exceptions and with
id: py_classes
minutes: 12
summary: Classes and methods, properties, dataclasses, Enum, exceptions with causes and context managers.
concepts: classes, dataclasses, special methods, exceptions, context managers

```python
from contextlib import contextmanager
from dataclasses import dataclass, field
from enum import Enum


class Meter:
    def __init__(self, name):                    # self is the new instance
        self.name = name
        self._total = 0                          # leading underscore: internal by convention

    def add(self, n):
        self._total += n

    @property
    def total(self):                             # read as m.total, no parentheses
        return self._total

    def __repr__(self):                          # what print, the REPL and logs show
        return f"Meter({self.name!r}, total={self._total})"


class State(Enum):
    OK = "ok"
    FIRING = "firing"


@dataclass(frozen=True, order=True)             # writes __init__, __repr__, __eq__, __hash__ and <
class Key:
    tenant: str
    route: str = "/"


@dataclass
class Batch:
    items: list = field(default_factory=list)   # never items: list = [] (shared)


class ConfigError(Exception):                    # your own type: callers catch what they handle
    pass


def parse_port(raw):
    try:
        port = int(raw)
    except ValueError as e:
        raise ConfigError(f"bad port {raw!r}") from e   # keeps the original cause
    if not 0 < port < 65536:
        raise ConfigError(f"port out of range: {port}")
    return port


@contextmanager
def lease(pool):
    conn = pool.pop()
    try:
        yield conn
    finally:
        pool.append(conn)                        # returned even if the body raises


def main():
    m = Meter("bytes")
    m.add(5)
    assert m.total == 5 and State("firing") is State.FIRING
    assert sorted([Key("b"), Key("a", "/z"), Key("a")])[0] == Key("a")
    assert len({Key("a"), Key("a")}) == 1 and Batch().items == []
    try:
        parse_port("http")
    except ConfigError as e:
        assert isinstance(e.__cause__, ValueError)
    pool = ["c1"]
    try:
        with lease(pool) as conn:
            raise RuntimeError(conn)
    except RuntimeError:
        pass
    assert pool == ["c1"]
    print(m)


main()
```

The program prints `Meter('bytes', total=5)`.

Special methods hook into syntax: `__len__` for `len()`, `__iter__` for `for`, `__eq__` and `__hash__` for dict keys, `__lt__` for `sorted`. `functools.total_ordering` fills in `<=`, `>` and `>=` from `__eq__` and `__lt__`. Objects that compare equal must have equal hashes; a plain `@dataclass` (with `eq` but not `frozen`) sets `__hash__ = None`.

`try` / `except` / `else` / `finally`: `else` runs only if nothing was raised, `finally` always. Catch the narrowest exception around the one call that can fail. `with` guarantees cleanup; `contextmanager` turns a generator with one `yield` into a context manager.

Pass time in instead of calling `time.time()` inside logic (`allow(client, now_ms)`), so tests can replay exact timestamps.

## Check: classes and errors
id: classes_check
difficulty: medium
minutes: 4
concepts: dataclasses, hashing, exceptions, context managers

Fill in the results.

### Blanks
```python
@dataclass
class P:
    x: int
print(P(1) == P(1), P.__hash__ is None)              # [[True True]]

print(sorted([Key("b"), Key("a", "/z"), Key("a")])[0].route)   # [[/]]

def f():
    try:
        return "try"
    finally:
        print("cleanup")
print(f())          # prints cleanup, then: [[try]]

try:
    int("x")
except ValueError as e:
    err = e
print(type(err).__name__)                            # [[ValueError]]
```

### Explanation
A non-frozen dataclass compares by value but is unhashable. `order=True` compares fields left to right, so `Key("a", "/")` sorts before `Key("a", "/z")`. `finally` runs before the function returns its value.

## Sort release versions
id: semver_sort
difficulty: medium
minutes: 20
concepts: classes, special methods, total_ordering, hashing

Deploy tools sort versions like `1.10.0` after `1.9.3`, which string sorting gets wrong. Write `class Version`:

- `Version(text)` parses `MAJOR.MINOR.PATCH` with an optional pre-release: `1.2.3-rc.1`. Each of the three numbers is a non-negative integer without leading zeros (`0` itself is fine). Raise `ValueError` for anything else.
- `str(v)` returns the original text. `==` and `hash` treat equal versions as one key.
- Order: compare `(major, minor, patch)` numerically. A version with a pre-release sorts **before** the same version without one. Two pre-releases compare as strings.

The grader parses a list of strings, sorts the valid ones, removes duplicates with a set and reports the rejected strings.

### Hints
- `text.partition("-")` separates the pre-release.
- Order by the key `(major, minor, patch, pre is None, pre or "")`: `False < True` puts pre-releases first.
- With `__eq__` defined you must also define `__hash__`, or instances can't go in a set.

### Starter
```python
class Version:
    def __init__(self, text):
        self.text = text

    def __str__(self):
        return self.text
```

### Solution
```python
import functools


@functools.total_ordering
class Version:
    def __init__(self, text):
        core, dash, pre = text.partition("-")
        parts = core.split(".")
        if len(parts) != 3 or (dash and not pre):
            raise ValueError(text)
        for p in parts:
            if not p.isascii() or not p.isdigit() or (len(p) > 1 and p[0] == "0"):
                raise ValueError(text)
        self.text = text
        self._key = (*map(int, parts), not dash, pre)

    def __str__(self):
        return self.text

    def __eq__(self, other):
        return isinstance(other, Version) and self._key == other._key

    def __lt__(self, other):
        return self._key < other._key

    def __hash__(self):
        return hash(self._key)
```

### Files
```python file=problem.py
import re

from gymkit.spec import Problem

CORE = re.compile(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)(?:-(.+))?", re.ASCII)


def key(text):
    m = CORE.fullmatch(text)
    if not m:
        return None
    a, b, c, pre = m.groups()
    return (int(a), int(b), int(c), pre is None, pre or "")


def reference(texts):
    good = [t for t in texts if key(t) is not None]
    bad = [t for t in texts if key(t) is None]
    ordered = sorted(good, key=key)
    unique = sorted({key(t): t for t in good}.values(), key=key)
    return [ordered, len(unique), bad]


def call(module, args):
    (texts,) = args
    good, bad = [], []
    for t in texts:
        try:
            good.append(module.Version(t))
        except ValueError:
            bad.append(t)
    ordered = sorted(good)
    return [[str(v) for v in ordered], len(set(good)), bad]


def cases():
    lists = [
        ["1.10.0", "1.9.3", "1.2.0"],
        ["2.0.0", "2.0.0-rc.1", "2.0.0-beta", "1.99.99"],
        ["1.0.0", "1.0.0", "01.0.0", "1.0", "1.0.0-", "a.b.c", "1.0.0.0", ""],
        ["0.0.0", "0.0.10", "0.0.9"],
        ["3.1.4-alpha", "3.1.4-alpha", "3.1.4"],
        ["1.2.3", "1.2.3-rc.10", "1.2.3-rc.2"],
        ["١.2.3", "1.2.3"],
        [],
    ]
    return [{"texts": t} for t in lists]


def build():
    return Problem(slug="semver_sort", title="Sort release versions", difficulty="medium",
                   summary="classes, special methods, total_ordering, hashing", params=["texts"],
                   reference=reference, functional_cases=cases, call=call)
```

### Editorial
Parse once into a key tuple and define every comparison through it; `total_ordering` derives the rest from `__eq__` and `__lt__`. `not dash` is `False` for a pre-release and `True` for a release, so pre-releases sort first. `str.isdigit()` accepts digits like `١` and `²`, so check `isascii()` too. Equal versions must hash equal, which is why the hash uses the same key.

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

# 6 · Iterators and generators
Lazy pipelines: produce values on demand and read only what you need.

## Lazy pipelines
id: py_generators
minutes: 8
summary: yield, exhaustion, itertools traps and k-way merging with a heap.
concepts: generators, iterators, itertools, heapq

```python
import heapq
import itertools


def numbered(lines):
    for n, line in enumerate(lines, 1):
        if line.strip():
            print("read", n)
            yield f"{n}: {line}"


def main():
    log = ["ok", "", "ERROR disk", "ok", "ERROR net", "ERROR cpu"]
    errors = (r for r in numbered(log) if "ERROR" in r)   # nothing has run yet
    first_two = list(itertools.islice(errors, 2))         # reads lines 1 to 5 only
    assert first_two == ["3: ERROR disk", "5: ERROR net"]
    assert next(errors) == "6: ERROR cpu" and next(errors, None) is None   # now exhausted

    a, b = iter([1, 4, 9]), iter([2, 3, 10])
    assert list(heapq.merge(a, b)) == [1, 2, 3, 4, 9, 10]


main()
```

The program prints `read 1`, `read 3`, `read 4` and `read 5` before `islice` returns: it asked for two errors, so it stops at line 5. Line 6 is read, and `read 6` printed, only by the later `next`. Line 2 is blank and filtered out.

A generator function runs until `yield`, hands back a value and pauses. Nothing runs until someone asks for the next item, so a pipeline of generators reads a log far larger than memory one line at a time. Things that go wrong:

- **Exhaustion.** A generator can be consumed once. A second `for` loop over it sees nothing, silently.
- **`itertools.groupby` groups consecutive runs**, not equal keys. Sort by the key first if you want one group per key.
- **Cleanup.** A generator that stops early inside `with open(...)` keeps the file open until it is garbage collected or closed with `close()`.

To merge sorted streams, keep one head per stream in a heap. Each step pops the smallest head and pushes that stream's next item. Taking `m` items from `k` streams costs O(m log k), however long the streams are. `heapq.merge` does this for iterables. Put the stream index in the heap tuple so that ties have a defined order.

## Check: iterators
id: iterators_check
difficulty: medium
minutes: 3
concepts: generators, exhaustion, groupby

Fill in the results.

### Blanks
```python
g = (n * 2 for n in [1, 2, 3])
next(g); print(sum(g), sum(g))                         # [[10 0]]

print(len(list(itertools.groupby("aabaa"))))           # [[3]]

print(len(list(zip(range(5), "ab"))))                  # [[2]]
print(list(itertools.islice(itertools.count(5), 3))[-1])   # [[7]]
```

### Explanation
A generator is consumed once: the second `sum` sees nothing. `groupby` starts a new group whenever the key changes. `zip` stops at the shortest input; use `zip(..., strict=True)` when lengths must match. `islice` stops an infinite iterator.

## Batch log lines for upload
id: batch_scans
difficulty: medium
minutes: 14
concepts: generators, yield, lists

Write a generator that partitions lines into consecutive batches of at most `width`. Every batch except possibly the last must be full. Never yield an empty batch. Return `list(...)` of the generator for the grader. `width` is positive.

`["X", "Y", "Z"]` with width 2 gives `[["X", "Y"], ["Z"]]`.

### Hints
- A helper generator inside `solve` can read `solve`'s parameters.
- After yielding a batch, bind the name to a **new** list. `batch.clear()` would empty the list the caller already holds.

### Starter
```python
def solve(lines, width):
    pass
```

### Solution
```python
def solve(lines, width):
    def batches():
        batch = []
        for line in lines:
            batch.append(line)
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
def solve(lines, width):
    def batches():
        batch = []
        for line in lines:
            batch.append(line)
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

# 7 · The standard library toolbox
`collections`, `heapq`, `bisect`, `itertools`, `functools` and `decimal` replace most hand-written helpers.

## The modules you use every week
id: py_stdlib
minutes: 12
summary: Counter, defaultdict, deque, heapq, bisect, itertools, functools and Decimal, with the trap in each.
concepts: collections, heapq, bisect, itertools, functools, decimal

```python
from collections import Counter, defaultdict, deque
from decimal import Decimal, ROUND_HALF_UP
from functools import lru_cache
from itertools import accumulate, groupby, pairwise
import bisect
import heapq


@lru_cache(maxsize=None)
def ways(n):                                     # memoized: O(n) calls instead of O(2^n)
    return 1 if n < 2 else ways(n - 1) + ways(n - 2)


def main():
    assert Counter("abca").most_common(1) == [("a", 2)]   # ties keep first-seen order
    groups = defaultdict(list)
    groups["k"].append(1)                        # the missing list is created on first use
    recent = deque([1, 2, 3], maxlen=3)
    recent.append(4)                             # drops the oldest
    assert list(recent) == [2, 3, 4]

    assert heapq.nsmallest(2, [5, 1, 4]) == [1, 4]
    assert bisect.bisect_left([10, 20, 20, 30], 20) == 1
    assert bisect.bisect_right([10, 20, 20, 30], 20) == 3

    assert [(k, len(list(g))) for k, g in groupby("aabca")] == [("a", 2), ("b", 1), ("c", 1), ("a", 1)]
    assert list(pairwise([1, 4, 9])) == [(1, 4), (4, 9)]
    assert list(accumulate([1, 2, 3])) == [1, 3, 6]
    assert ways(80) == 37889062373143906

    cents = Decimal("2.675").quantize(Decimal("0.01"), ROUND_HALF_UP)
    assert str(cents) == "2.68" and round(2.675, 2) == 2.67   # the float is 2.67499...
    print(dict(groups), list(recent), cents)


main()
```

The program prints `{'k': [1]} [2, 3, 4] 2.68`.

Each module replaces a helper you would otherwise write and get subtly wrong: `groupby` groups only consecutive runs, `most_common` breaks ties by first appearance, and `lru_cache` needs hashable arguments. Construct `Decimal` from strings: `Decimal(0.1)` carries the float's binary error. `statistics.median`, `math.isclose` and `math.fsum` cover most numeric helpers.

## Check: standard library
id: stdlib_check
difficulty: medium
minutes: 4
concepts: Counter, bisect, groupby, Decimal

Fill in the results.

### Blanks
```python
Counter("banana").most_common(1)[0][0]                # [[a]]
bisect.bisect_right([1, 5, 5, 9], 5)                  # [[3]]
len(list(groupby([1, 1, 2, 1])))                      # [[3]]
str(Decimal("1.005").quantize(Decimal("0.01"), ROUND_HALF_UP))   # [[1.01]]
list(accumulate([3, 1, 2], max))[-2]                  # [[3]]
```

### Explanation
`groupby` starts a new group whenever the key changes, so the last `1` is its own group: sort first if you want one group per key. `accumulate` with `max` gives running maxima.

## Count the top words
id: top_words
difficulty: easy
minutes: 10
concepts: Counter, re, sorting

Return the `k` most frequent words in `text` as `[word, count]` pairs. Words are runs of lowercase letters and apostrophes after lowercasing the text (`re.findall(r"[a-z']+", text.lower())`). Break ties alphabetically.

`solve("the cat and the hat", 2)` gives `[["the", 2], ["and", 1]]`.

### Hints
- `Counter(words)` counts in one pass.
- `most_common` breaks ties by first appearance, not alphabetically. Sort the items yourself with the key `(-count, word)`.

### Starter
```python
def solve(text, k):
    pass
```

### Solution
```python
import re
from collections import Counter


def solve(text, k):
    counts = Counter(re.findall(r"[a-z']+", text.lower()))
    ranked = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
    return [[w, n] for w, n in ranked[:k]]
```

### Tests
```python
solve("the cat and the hat", 2) == [["the", 2], ["and", 1]]
solve("", 3) == []
solve("b a b a c", 2) == [["a", 2], ["b", 2]]
solve("Don't stop. DON'T!", 1) == [["don't", 2]]
solve("zeta alpha zeta alpha beta", 5) == [["alpha", 2], ["zeta", 2], ["beta", 1]]
solve("x x x x x y", 0) == []
```

### Editorial
`Counter.most_common` is right about counts but orders ties by first appearance, so `"b a b a"` would rank `b` first. An explicit sort key states the tie-break. For a huge vocabulary and small `k`, `heapq.nsmallest(k, counts.items(), key=...)` avoids sorting everything.

## Fill histogram buckets
id: bucket_latency
difficulty: medium
minutes: 15
concepts: bisect, accumulate, Prometheus histograms

A Prometheus histogram stores **cumulative** counts: bucket `le=b` counts samples less than or equal to `b`, and a final `+Inf` bucket counts all samples. `bounds` is sorted and strictly increasing. Return the cumulative counts, one per bound, then the total.

`solve([0.1, 0.5, 1.0], [0.05, 0.1, 0.3, 2.0])` gives `[2, 3, 3, 4]`. A sample equal to a bound belongs in that bucket.

Inputs can have 200 000 samples and 100 bounds: find each sample's bucket with `bisect` rather than scanning the bounds.

### Hints
- `bisect_left(bounds, x)` is the first bucket whose bound is `>= x`. That is the bucket `x` lands in.
- Count per bucket, then `itertools.accumulate` makes the counts cumulative.

### Starter
```python
def solve(bounds, samples):
    pass
```

### Solution
```python
from bisect import bisect_left
from itertools import accumulate


def solve(bounds, samples):
    counts = [0] * (len(bounds) + 1)
    for x in samples:
        counts[bisect_left(bounds, x)] += 1
    return list(accumulate(counts))
```

### Tests
```python
solve([0.1, 0.5, 1.0], [0.05, 0.1, 0.3, 2.0]) == [2, 3, 3, 4]
solve([1], []) == [0, 0]
solve([1, 2], [1, 1, 2, 2]) == [2, 4, 4]
solve([1, 2], [0, 3, 3]) == [1, 1, 3]
solve([0.25, 0.5], [0.5000001, 0.25]) == [1, 1, 2]
solve([], [5, 6]) == [2]
```

### Editorial
The boundary decides between `bisect_left` and `bisect_right`. With `le` semantics a sample equal to a bound belongs to that bound's bucket, which is the index `bisect_left` returns. `bisect_right` would move it one bucket up. Counting per bucket and accumulating is O(n log b + b); recomputing each cumulative count with a comparison scan is O(n·b).

## Split user activity into sessions
id: sessionize
difficulty: medium
minutes: 20
concepts: sorting, itertools.groupby, pairwise

Analytics splits each user's events into sessions: a new session starts when the gap since the user's previous event is **more than** `gap` seconds. `events` is an unsorted list of `[user, ts]`. Return `[user, start, end, events]` per session, sorted by user, then start.

With `gap = 25`: `[["u", 0], ["u", 40], ["u", 10]]` gives `[["u", 0, 10, 2], ["u", 40, 40, 1]]`. Equal timestamps are separate events in the same session.

### Hints
- Sort by `(user, ts)` once. Then `groupby(events, key=lambda e: e[0])` yields one group per user.
- Inside a user's group, start a new session when `ts - previous > gap`.

### Starter
```python
def solve(events, gap):
    pass
```

### Solution
```python
from itertools import groupby


def solve(events, gap):
    out = []
    for user, group in groupby(sorted(events), key=lambda e: e[0]):
        session = None
        for _, ts in group:
            if session is None or ts - session[2] > gap:
                session = [user, ts, ts, 0]
                out.append(session)
            session[2] = ts
            session[3] += 1
    return out
```

### Tests
```python
solve([["u", 0], ["u", 40], ["u", 10]], 25) == [["u", 0, 10, 2], ["u", 40, 40, 1]]
solve([], 5) == []
solve([["b", 1], ["a", 5], ["a", 1]], 3) == [["a", 1, 1, 1], ["a", 5, 5, 1], ["b", 1, 1, 1]]
solve([["a", 0], ["a", 30], ["a", 60], ["a", 91]], 30) == [["a", 0, 60, 3], ["a", 91, 91, 1]]
solve([["x", 7], ["x", 7], ["x", 7]], 0) == [["x", 7, 7, 3]]
solve([["a", 0], ["b", 1], ["a", 2]], 1) == [["a", 0, 0, 1], ["a", 2, 2, 1], ["b", 1, 1, 1]]
```

### Editorial
`groupby` only groups consecutive items, so sort first; sorting by the whole `[user, ts]` list does both keys at once. The session's end is updated in place because `session` is the same list object that was appended to `out`. O(n log n) for the sort, then one pass.

## Split a bill to the cent
id: split_bill
difficulty: medium
minutes: 20
concepts: decimal, rounding, largest remainder

A cloud invoice is split between teams in proportion to integer `weights`. `total` is a decimal string such as `"100.00"`. Return each team's share as a string with two decimals. The shares must add up to exactly `total`.

Round every share **down** to the cent, then give the leftover cents one at a time to the teams with the largest discarded remainders, ties to the lower index. `solve("100.00", [1, 1, 1])` gives `["33.34", "33.33", "33.33"]`.

Weights are non-negative with a positive sum.

### Hints
- Work in integer cents: `cents = int(Decimal(total) * 100)`.
- Each exact share is `cents * w / sum`. `divmod(cents * w, s)` gives the whole cents and the remainder without floats.
- Sort indices by `(-remainder, index)` to hand out the leftover cents.

### Starter
```python
def solve(total, weights):
    pass
```

### Solution
```python
from decimal import Decimal


def solve(total, weights):
    cents = int(Decimal(total) * 100)
    s = sum(weights)
    parts = [divmod(cents * w, s) for w in weights]
    shares = [q for q, _ in parts]
    left = cents - sum(shares)
    for i in sorted(range(len(weights)), key=lambda i: (-parts[i][1], i))[:left]:
        shares[i] += 1
    return [f"{c // 100}.{c % 100:02d}" for c in shares]
```

### Tests
```python
solve("100.00", [1, 1, 1]) == ["33.34", "33.33", "33.33"]
solve("0.05", [1, 1]) == ["0.03", "0.02"]
solve("10.00", [0, 1]) == ["0.00", "10.00"]
solve("1.00", [1, 2, 3, 4]) == ["0.10", "0.20", "0.30", "0.40"]
solve("0.10", [1, 1, 1, 1, 1, 1, 1]) == ["0.02", "0.02", "0.02", "0.01", "0.01", "0.01", "0.01"]
solve("999999999.99", [3, 7]) == ["300000000.00", "699999999.99"]
solve("12.34", [5]) == ["12.34"]
```

### Editorial
Floats can't represent cents exactly, and rounding each share to the nearest cent can over- or under-allocate a cent. The largest remainder method rounds down and then distributes exactly the missing cents, so the sum is always the total. Integer cents with `divmod` keep every step exact.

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

# 8 · Data structures and algorithms
Queues, heaps, sorted lists, ordered dicts and graphs from the standard library, and the algorithms they make fast.

## Pick the structure, then the algorithm
id: py_structures
minutes: 12
summary: deque, heapq, bisect, OrderedDict and graph traversal, with the cost of each operation.
concepts: deque, heapq, bisect, OrderedDict, BFS, Dijkstra

```python
from collections import OrderedDict, defaultdict, deque
import bisect
import heapq


def bfs(adj, src):                               # fewest edges, unweighted
    dist = {src: 0}
    q = deque([src])
    while q:
        u = q.popleft()
        for v, _ in adj[u]:
            if v not in dist:
                dist[v] = dist[u] + 1
                q.append(v)
    return dist


def dijkstra(adj, src):                          # cheapest path, weights >= 0
    dist = {src: 0}
    h = [(0, src)]
    while h:
        d, u = heapq.heappop(h)
        if d > dist[u]:                          # stale entry: u was settled cheaper
            continue
        for v, w in adj[u]:
            if d + w < dist.get(v, float("inf")):
                dist[v] = d + w
                heapq.heappush(h, (d + w, v))
    return dist


def main():
    q = deque([1, 2])
    q.append(3)
    assert q.popleft() == 1                      # FIFO queue: O(1) at both ends
    last3 = deque([1, 2, 3, 4], maxlen=3)        # keeps the newest three
    assert list(last3) == [2, 3, 4]

    h = [5, 1, 4]
    heapq.heapify(h)                             # min-heap in a list; h[0] is the smallest
    heapq.heappush(h, 2)
    assert [heapq.heappop(h) for _ in range(4)] == [1, 2, 4, 5]

    xs = [10, 20, 30]
    bisect.insort(xs, 25)                        # O(n) shift, fine up to ~10^5 items
    assert bisect.bisect_left(xs, 30) - bisect.bisect_left(xs, 20) == 2   # values in [20, 30)

    od = OrderedDict.fromkeys("abc")
    od.move_to_end("a")                          # mark most recent
    od.popitem(last=False)                       # evict the oldest: "b"
    assert list(od) == ["c", "a"]

    adj = defaultdict(list)
    for u, v, w in [("a", "b", 5), ("a", "c", 1), ("c", "b", 1), ("b", "d", 1)]:
        adj[u].append((v, w))
    print(bfs(adj, "a")["d"], dijkstra(adj, "a")["d"])


main()
```

The program prints `2 3`: the route with fewest links (a → b → d) is not the cheapest (a → c → b → d).

| Need | Structure | Cost |
|---|---|---|
| Queue, sliding window | `deque` | O(1) push/pop at either end |
| Repeated smallest or largest | `heapq` | O(log n) push/pop, O(1) peek |
| Range counts, nearest value | sorted `list` + `bisect` | O(log n) search, O(n) insert |
| Recency order with lookup | `OrderedDict` | O(1) get, move, evict |

For a max-heap, push negated keys. `list.pop(0)` in a BFS makes it O(n²). For a sorted container with O(log n) inserts, the third-party `sortedcontainers.SortedList` is the usual choice; the labs use the standard library only.

## Check: data structures
id: structures_check
difficulty: medium
minutes: 4
concepts: deque, heapq, bisect, OrderedDict

Fill in what each line prints.

### Blanks
```python
q = deque(maxlen=3)
for x in range(5): q.append(x)
print(q[0])                                              # [[2]]

h = []
for x in [5, 1, 8, 3]: heapq.heappush(h, -x)
print(-h[0])                                             # [[8]]

xs = [1, 3, 3, 7]
print(bisect.bisect_left(xs, 3), bisect.bisect_right(xs, 3))   # [[1 3]]

od = OrderedDict.fromkeys("abc"); od.move_to_end("a")
print("".join(od))                                       # [[bca]]

print(sum(heapq.nlargest(2, [4, 9, 1, 9])))              # [[18]]
```

### Explanation
A full `deque(maxlen=3)` drops from the left as you append, leaving 2, 3, 4. Negating keys turns the min-heap into a max-heap. `bisect_left` and `bisect_right` bracket the run of equal values. `move_to_end` moves a key to the back of the order. `nlargest` keeps duplicates.

## Slide a window maximum
id: window_max
difficulty: medium
minutes: 20
concepts: deque, monotonic queue, sliding window

A dashboard plots the peak latency over the last `k` samples. Return the maximum of every window of `k` consecutive values, left to right. If `k > len(values)`, return `[]`. `k` is at least 1.

`solve([1, 3, 2, 5, 4], 2)` gives `[3, 3, 5, 5]`.

Inputs can have 500 000 values with `k = 50 000`, so recomputing `max` for every window is too slow.

### Hints
- Keep a deque of **indices** whose values decrease from front to back. The front is the current maximum.
- Before appending index `i`, pop from the back every index whose value is `<= values[i]`: it can never be a maximum again.
- Pop the front when it falls out of the window (`front <= i - k`).

### Starter
```python
def solve(values, k):
    pass
```

### Solution
```python
from collections import deque


def solve(values, k):
    out, q = [], deque()
    for i, v in enumerate(values):
        while q and values[q[-1]] <= v:
            q.pop()
        q.append(i)
        if q[0] <= i - k:
            q.popleft()
        if i >= k - 1:
            out.append(values[q[0]])
    return out
```

### Files
```python file=problem.py
import random
import signal
from collections import deque

from gymkit.spec import Problem


def _limited(fn, seconds=10):
    """Fail a case that runs far longer than the intended algorithm needs."""
    def stop(*_):
        raise TimeoutError(f"still running after {seconds} s: look for a better algorithm")
    try:
        old = signal.signal(signal.SIGALRM, stop)
    except (ValueError, AttributeError):  # not the main thread, or no SIGALRM
        return fn()
    signal.setitimer(signal.ITIMER_REAL, seconds)
    try:
        return fn()
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, old)


def reference(values, k):
    out, q = [], deque()
    for i, v in enumerate(values):
        while q and values[q[-1]] <= v:
            q.pop()
        q.append(i)
        if q[0] <= i - k:
            q.popleft()
        if i >= k - 1:
            out.append(values[q[0]])
    return out


def big(seed=0, n=500_000, k=50_000):
    rng = random.Random(seed)
    # A slow downward drift keeps the deque long, which punishes rescanning.
    return {"values": [10**6 - i + rng.randrange(1000) for i in range(n)], "k": k}


def cases():
    fixed = [([1, 3, 2, 5, 4], 2), ([], 1), ([7], 1), ([1, 2], 3), ([4, 4, 4], 2), ([5, 4, 3, 2, 1], 3),
             ([1, 2, 3, 4, 5], 3), ([2, -1, -3, 8, -2, 0], 4), ([3, 1, 3, 1, 3], 5)]
    rng = random.Random(3)
    rand = [([rng.randrange(-20, 20) for _ in range(rng.randrange(1, 40))], rng.randrange(1, 10)) for _ in range(20)]
    for v, k in rand:
        assert reference(v, k) == [max(v[i:i + k]) for i in range(len(v) - k + 1)]
    return [{"values": v, "k": k} for v, k in fixed + rand] + [{**big(7), "_name": "500k values, k = 50k"}]


def call(module, args):
    return _limited(lambda: module.solve(*args))


def build():
    return Problem(slug="window_max", title="Slide a window maximum", difficulty="medium",
                   summary="deque, monotonic queue, sliding window", params=["values", "k"], reference=reference,
                   functional_cases=cases, call=call, performance_case=big, time_limit_ms={"python": 400})
```

### Editorial
Each index enters and leaves the deque once, so the whole pass is O(n) whatever `k` is. The deque's values decrease from front to back: a newer, larger value makes every older smaller value useless. `max(values[i:i+k])` per window is O(nk), 2.5 × 10¹⁰ steps on the big input.

```python
from collections import deque


def solve(values, k):
    out, q = [], deque()
    for i, v in enumerate(values):
        while q and values[q[-1]] <= v:
            q.pop()
        q.append(i)
        if q[0] <= i - k:
            q.popleft()
        if i >= k - 1:
            out.append(values[q[0]])
    return out
```

## Count events in time ranges
id: range_counts
difficulty: easy
minutes: 15
concepts: sorting, bisect, binary search

An audit tool answers many questions of the form "how many events happened in `[lo, hi)`?". `stamps` is an unsorted list of integer timestamps (duplicates allowed). Return one count per query `[lo, hi]`, treating the range as half-open. A query with `hi <= lo` counts 0.

`solve([5, 1, 9, 5], [[1, 6], [5, 5], [6, 100]])` gives `[3, 0, 1]`.

There can be 200 000 stamps and 200 000 queries.

### Hints
- Sort once: O(n log n). Then each query is two binary searches.
- `bisect_left(xs, hi) - bisect_left(xs, lo)` counts values with `lo <= x < hi`.

### Starter
```python
def solve(stamps, queries):
    pass
```

### Solution
```python
from bisect import bisect_left


def solve(stamps, queries):
    xs = sorted(stamps)
    return [max(0, bisect_left(xs, hi) - bisect_left(xs, lo)) for lo, hi in queries]
```

### Files
```python file=problem.py
import random
import signal
from bisect import bisect_left

from gymkit.spec import Problem


def _limited(fn, seconds=10):
    """Fail a case that runs far longer than the intended algorithm needs."""
    def stop(*_):
        raise TimeoutError(f"still running after {seconds} s: look for a better algorithm")
    try:
        old = signal.signal(signal.SIGALRM, stop)
    except (ValueError, AttributeError):  # not the main thread, or no SIGALRM
        return fn()
    signal.setitimer(signal.ITIMER_REAL, seconds)
    try:
        return fn()
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, old)


def reference(stamps, queries):
    xs = sorted(stamps)
    return [max(0, bisect_left(xs, hi) - bisect_left(xs, lo)) for lo, hi in queries]


def big(seed=0, n=200_000):
    rng = random.Random(seed)
    stamps = [rng.randrange(10**9) for _ in range(n)]
    queries = []
    for _ in range(n):
        lo = rng.randrange(10**9)
        queries.append([lo, lo + rng.randrange(10**7)])
    return {"stamps": stamps, "queries": queries}


def cases():
    fixed = [
        ([5, 1, 9, 5], [[1, 6], [5, 5], [6, 100]]),
        ([], [[0, 10]]),
        ([3], []),
        ([3, 3, 3], [[3, 4], [2, 3], [0, 3], [3, 3], [4, 3]]),
        ([-5, 0, 5], [[-10, 0], [-5, 6], [10, -10]]),
    ]
    rng = random.Random(4)
    for _ in range(10):
        s = [rng.randrange(30) for _ in range(rng.randrange(0, 30))]
        q = [[rng.randrange(-2, 32), rng.randrange(-2, 32)] for _ in range(10)]
        assert reference(s, q) == [sum(lo <= x < hi for x in s) for lo, hi in q]
        fixed.append((s, q))
    return [{"stamps": s, "queries": q} for s, q in fixed] + [{**big(7), "_name": "200k stamps, 200k queries"}]


def call(module, args):
    return _limited(lambda: module.solve(*args))


def build():
    return Problem(slug="range_counts", title="Count events in time ranges", difficulty="easy",
                   summary="sorting, bisect, binary search", params=["stamps", "queries"], reference=reference,
                   functional_cases=cases, call=call, performance_case=big, time_limit_ms={"python": 900})
```

### Editorial
Sorting costs O(n log n) once; each query is then O(log n). Scanning every stamp per query is O(nq), 4 × 10¹⁰ comparisons on the big input. `max(0, ...)` handles `hi < lo`, where the difference would be negative.

```python
from bisect import bisect_left


def solve(stamps, queries):
    xs = sorted(stamps)
    return [max(0, bisect_left(xs, hi) - bisect_left(xs, lo)) for lo, hi in queries]
```

## Build an LRU cache
id: lru_cache
difficulty: medium
minutes: 20
concepts: OrderedDict, classes, eviction

Write `class LRUCache` for a service that caches user profiles:

- `LRUCache(capacity)` with `capacity >= 1`.
- `get(key)` returns the value, or `None` if absent. A hit makes the key the most recently used.
- `put(key, value)` inserts or updates the key and makes it the most recently used. If that leaves more than `capacity` keys, evict the least recently used one.
- `keys()` returns the keys from least to most recently used.

There can be 300 000 operations with a capacity of 50 000, so finding the oldest key by scanning is too slow. `functools.lru_cache` caches function calls and doesn't fit this API.

### Hints
- `OrderedDict` keeps keys in order and has `move_to_end(key)` and `popitem(last=False)`, both O(1).
- An update must also move the key to the end.

### Starter
```python
class LRUCache:
    def __init__(self, capacity):
        pass

    def get(self, key):
        pass

    def put(self, key, value):
        pass

    def keys(self):
        return []
```

### Solution
```python
from collections import OrderedDict


class LRUCache:
    def __init__(self, capacity):
        self.capacity = capacity
        self.items = OrderedDict()

    def get(self, key):
        if key not in self.items:
            return None
        self.items.move_to_end(key)
        return self.items[key]

    def put(self, key, value):
        self.items[key] = value
        self.items.move_to_end(key)
        if len(self.items) > self.capacity:
            self.items.popitem(last=False)

    def keys(self):
        return list(self.items)
```

### Files
```python file=problem.py
import random
import signal
from collections import OrderedDict

from gymkit.spec import Problem


def _limited(fn, seconds=10):
    """Fail a case that runs far longer than the intended algorithm needs."""
    def stop(*_):
        raise TimeoutError(f"still running after {seconds} s: look for a better algorithm")
    try:
        old = signal.signal(signal.SIGALRM, stop)
    except (ValueError, AttributeError):  # not the main thread, or no SIGALRM
        return fn()
    signal.setitimer(signal.ITIMER_REAL, seconds)
    try:
        return fn()
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, old)


class _Reference:
    def __init__(self, capacity):
        self.capacity, self.items = capacity, OrderedDict()

    def get(self, key):
        if key not in self.items:
            return None
        self.items.move_to_end(key)
        return self.items[key]

    def put(self, key, value):
        self.items[key] = value
        self.items.move_to_end(key)
        if len(self.items) > self.capacity:
            self.items.popitem(last=False)

    def keys(self):
        return list(self.items)


def _drive(cls, capacity, ops):
    cache, got = cls(capacity), []
    for op in ops:
        if op[0] == "get":
            got.append(cache.get(op[1]))
        else:
            cache.put(op[1], op[2])
    return [got, list(cache.keys())]


def reference(capacity, ops):
    return _drive(_Reference, capacity, ops)


def call(module, args):
    if not hasattr(module, "LRUCache"):
        raise AttributeError("define class LRUCache")
    return _limited(lambda: _drive(module.LRUCache, *args))


def rand_ops(seed, n, keys):
    rng = random.Random(seed)
    return [["get", rng.randrange(keys)] if rng.random() < 0.5 else ["put", rng.randrange(keys), rng.randrange(100)]
            for _ in range(n)]


def big(seed=0):
    return {"capacity": 50_000, "ops": rand_ops(seed, 300_000, 120_000)}


def cases():
    fixed = [
        (2, [["put", 1, 10], ["put", 2, 20], ["get", 1], ["put", 3, 30], ["get", 2], ["get", 3]]),
        (1, [["put", 1, 1], ["put", 1, 2], ["get", 1], ["put", 2, 3], ["get", 1]]),
        (3, [["get", 5]]),
        (2, [["put", 1, 1], ["put", 2, 2], ["put", 1, 9], ["put", 3, 3], ["get", 2], ["get", 1]]),
        (2, [["put", "a", 0], ["get", "a"], ["put", "b", None], ["get", "b"], ["put", "c", 1]]),
    ]
    return ([{"capacity": c, "ops": o} for c, o in fixed]
            + [{"capacity": 3, "ops": rand_ops(s, 300, 8), "_name": f"random {s}"} for s in range(5)]
            + [{**big(7), "_name": "300k operations, capacity 50k"}])


def build():
    return Problem(slug="lru_cache", title="Build an LRU cache", difficulty="medium",
                   summary="OrderedDict, classes, eviction", params=["capacity", "ops"], reference=reference,
                   functional_cases=cases, call=call, performance_case=big, time_limit_ms={"python": 900})
```

### Editorial
An `OrderedDict` is a hash table plus a linked list of keys, so lookup, `move_to_end` and evicting the oldest are all O(1). A plain `dict` also keeps insertion order, but re-inserting needs `del` then assignment, and finding the oldest key needs `next(iter(d))`; that works too. A list of keys with `remove(key)` is O(capacity) per operation, 1.5 × 10¹⁰ steps on the big input. The fifth fixed case stores `None` as a value: `get` must still treat it as a hit for recency.

```python
from collections import OrderedDict


class LRUCache:
    def __init__(self, capacity):
        self.capacity = capacity
        self.items = OrderedDict()

    def get(self, key):
        if key not in self.items:
            return None
        self.items.move_to_end(key)
        return self.items[key]

    def put(self, key, value):
        self.items[key] = value
        self.items.move_to_end(key)
        if len(self.items) > self.capacity:
            self.items.popitem(last=False)

    def keys(self):
        return list(self.items)
```

## Track a running median
id: running_median
difficulty: hard
minutes: 25
concepts: heapq, two heaps, streaming

A load balancer tracks the median response time as samples arrive. After each value, report the **lower median**: the element at 0-based index `(n - 1) // 2` of the values seen so far, sorted.

`solve([5, 15, 1, 3])` gives `[5, 5, 5, 3]`.

There can be 300 000 samples.

### Hints
- Keep the smaller half in a max-heap (negated values) and the larger half in a min-heap.
- After each insert, rebalance so the low heap has the same size as the high heap, or one more. Its top is the lower median.
- Push to the low heap first, then move its top to the high heap; that keeps every low value `<=` every high value.

### Starter
```python
def solve(values):
    pass
```

### Solution
```python
import heapq


def solve(values):
    low, high, out = [], [], []
    for v in values:
        heapq.heappush(high, -heapq.heappushpop(low, -v))
        if len(high) > len(low):
            heapq.heappush(low, -heapq.heappop(high))
        out.append(-low[0])
    return out
```

### Files
```python file=problem.py
import heapq
import random
import signal

from gymkit.spec import Problem


def _limited(fn, seconds=10):
    """Fail a case that runs far longer than the intended algorithm needs."""
    def stop(*_):
        raise TimeoutError(f"still running after {seconds} s: look for a better algorithm")
    try:
        old = signal.signal(signal.SIGALRM, stop)
    except (ValueError, AttributeError):  # not the main thread, or no SIGALRM
        return fn()
    signal.setitimer(signal.ITIMER_REAL, seconds)
    try:
        return fn()
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, old)


def reference(values):
    low, high, out = [], [], []
    for v in values:
        heapq.heappush(high, -heapq.heappushpop(low, -v))
        if len(high) > len(low):
            heapq.heappush(low, -heapq.heappop(high))
        out.append(-low[0])
    return out


def big(seed=0, n=300_000):
    rng = random.Random(seed)
    return {"values": [rng.randrange(10**6) for _ in range(n)]}


def cases():
    fixed = [[5, 15, 1, 3], [], [7], [2, 1], [1, 2, 3, 4, 5], [5, 4, 3, 2, 1], [4, 4, 4, 1, 9], [-3, 10, -3, 0]]
    rng = random.Random(5)
    for _ in range(15):
        fixed.append([rng.randrange(-10, 10) for _ in range(rng.randrange(1, 30))])
    for v in fixed:
        assert reference(v) == [sorted(v[:i + 1])[i // 2] for i in range(len(v))]
    return [{"values": v} for v in fixed] + [{**big(7), "_name": "300k samples"}]


def call(module, args):
    return _limited(lambda: module.solve(*args))


def build():
    return Problem(slug="running_median", title="Track a running median", difficulty="hard",
                   summary="heapq, two heaps, streaming", params=["values"], reference=reference,
                   functional_cases=cases, call=call, performance_case=big, time_limit_ms={"python": 900})
```

### Editorial
The low heap holds the smaller half (negated, so its top is the largest of them) and the high heap the larger half. `heappushpop(low, -v)` inserts `v` and returns the largest of the low half, which always moves to the high half; if that makes the high half bigger, its smallest moves back. Each sample costs O(log n). Re-sorting after every sample is O(n² log n); `bisect.insort` into one list is O(n) per sample and passes the tests but is several times slower on the benchmark.

```python
import heapq


def solve(values):
    low, high, out = [], [], []
    for v in values:
        heapq.heappush(high, -heapq.heappushpop(low, -v))
        if len(high) > len(low):
            heapq.heappush(low, -heapq.heappop(high))
        out.append(-low[0])
    return out
```

## Find the cheapest route
id: shortest_route
difficulty: hard
minutes: 30
concepts: graphs, Dijkstra, heapq

A network has `n` routers numbered `0` to `n - 1`. `links` is a list of one-way links `[u, v, cost]` with non-negative integer costs; there may be several links between the same pair. Return the minimum total cost from `src` to `dst`, or `-1` if `dst` is unreachable.

`solve(4, [[0, 1, 4], [0, 2, 1], [2, 1, 2], [1, 3, 1]], 0, 3)` gives `4` (0 → 2 → 1 → 3).

Graphs can have 100 000 routers and 400 000 links.

### Hints
- Build `adj[u] = [(v, cost), ...]` once.
- Dijkstra: pop the cheapest `(dist, node)` from a heap. Skip it if a cheaper distance for that node is already known.
- You can stop as soon as you pop `dst`.

### Starter
```python
def solve(n, links, src, dst):
    pass
```

### Solution
```python
import heapq


def solve(n, links, src, dst):
    adj = [[] for _ in range(n)]
    for u, v, c in links:
        adj[u].append((v, c))
    dist = [None] * n
    dist[src] = 0
    heap = [(0, src)]
    while heap:
        d, u = heapq.heappop(heap)
        if d > dist[u]:
            continue
        if u == dst:
            return d
        for v, c in adj[u]:
            nd = d + c
            if dist[v] is None or nd < dist[v]:
                dist[v] = nd
                heapq.heappush(heap, (nd, v))
    return -1
```

### Files
```python file=problem.py
import heapq
import random
import signal

from gymkit.spec import Problem


def _limited(fn, seconds=10):
    """Fail a case that runs far longer than the intended algorithm needs."""
    def stop(*_):
        raise TimeoutError(f"still running after {seconds} s: look for a better algorithm")
    try:
        old = signal.signal(signal.SIGALRM, stop)
    except (ValueError, AttributeError):  # not the main thread, or no SIGALRM
        return fn()
    signal.setitimer(signal.ITIMER_REAL, seconds)
    try:
        return fn()
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, old)


def reference(n, links, src, dst):
    adj = [[] for _ in range(n)]
    for u, v, c in links:
        adj[u].append((v, c))
    dist = [None] * n
    dist[src] = 0
    heap = [(0, src)]
    while heap:
        d, u = heapq.heappop(heap)
        if d > dist[u]:
            continue
        if u == dst:
            return d
        for v, c in adj[u]:
            nd = d + c
            if dist[v] is None or nd < dist[v]:
                dist[v] = nd
                heapq.heappush(heap, (nd, v))
    return -1


def slow(n, links, src, dst):
    inf = float("inf")
    dist = [inf] * n
    dist[src] = 0
    for _ in range(n):
        changed = False
        for u, v, c in links:
            if dist[u] + c < dist[v]:
                dist[v] = dist[u] + c
                changed = True
        if not changed:
            break
    return -1 if dist[dst] == inf else dist[dst]


def big(seed=0, n=100_000, m=400_000):
    rng = random.Random(seed)
    # A long chain of cheap links plus many expensive shortcuts: relaxing edges in rounds needs ~n rounds.
    links = [[i + 1, i, 1] for i in range(n - 1)]
    links += [[rng.randrange(n), rng.randrange(n), rng.randrange(10**4, 10**6)] for _ in range(m - (n - 1))]
    rng.shuffle(links)
    return {"n": n, "links": links, "src": n - 1, "dst": 0}


def cases():
    fixed = [
        (4, [[0, 1, 4], [0, 2, 1], [2, 1, 2], [1, 3, 1]], 0, 3),
        (1, [], 0, 0),
        (2, [], 0, 1),
        (2, [[1, 0, 5]], 0, 1),
        (3, [[0, 1, 0], [1, 2, 0]], 0, 2),
        (3, [[0, 1, 5], [0, 1, 2], [1, 2, 1], [0, 2, 10]], 0, 2),
        (4, [[0, 1, 1], [1, 0, 1], [2, 3, 1]], 0, 3),
        (3, [[0, 0, 1], [0, 1, 3], [1, 1, 0], [1, 2, 3]], 0, 2),
    ]
    rng = random.Random(6)
    for _ in range(15):
        n = rng.randrange(1, 12)
        links = [[rng.randrange(n), rng.randrange(n), rng.randrange(0, 9)] for _ in range(rng.randrange(0, 30))]
        fixed.append((n, links, rng.randrange(n), rng.randrange(n)))
    for c in fixed:
        assert reference(*c) == slow(*c)
    return ([{"n": n, "links": l, "src": s, "dst": d} for n, l, s, d in fixed]
            + [{**big(7), "_name": "100k routers, long cheap chain"}])


def call(module, args):
    return _limited(lambda: module.solve(*args))


def build():
    return Problem(slug="shortest_route", title="Find the cheapest route", difficulty="hard",
                   summary="graphs, Dijkstra, heapq", params=["n", "links", "src", "dst"], reference=reference,
                   functional_cases=cases, call=call, performance_case=big, time_limit_ms={"python": 1500})
```

### Editorial
With non-negative costs, the first time a node is popped with its current distance, that distance is final, so each link is relaxed once: O((n + m) log m). The `d > dist[u]` check discards stale heap entries left behind when a node got cheaper later. Relaxing every link in rounds (Bellman-Ford) needs up to `n` rounds; on the big input the cheapest path is a 100 000-link chain, so that is 4 × 10¹⁰ steps. BFS with a plain queue ignores costs and returns the path with the fewest links.

```python
import heapq


def solve(n, links, src, dst):
    adj = [[] for _ in range(n)]
    for u, v, c in links:
        adj[u].append((v, c))
    dist = [None] * n
    dist[src] = 0
    heap = [(0, src)]
    while heap:
        d, u = heapq.heappop(heap)
        if d > dist[u]:
            continue
        if u == dst:
            return d
        for v, c in adj[u]:
            nd = d + c
            if dist[v] is None or nd < dist[v]:
                dist[v] = nd
                heapq.heappush(heap, (nd, v))
    return -1
```

# 9 · Text, files and data formats
Strings, regular expressions, files, CSV, JSON and dates. Parse strictly and decide what a bad record does.

## Strings, files and formats
id: py_parsing
minutes: 12
summary: str methods, re, pathlib and open, csv, json and timezone-aware datetime.
concepts: strings, re, pathlib, csv, json, datetime

```python
import csv
import json
import re
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

LINE = re.compile(r"(\w+)=(\d+)")


def main():
    assert "k=v=w".partition("=") == ("k", "=", "v=w")   # always three parts
    m = LINE.fullmatch("port=80")                # fullmatch: whole string; match: only the start
    assert m and (m.group(1), int(m.group(2))) == ("port", 80)
    assert re.findall(r"\d+", "a1b22") == ["1", "22"]

    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "orders.csv"
        path.write_text('id,note\n1,"Lee, A"\n2,ok\n', encoding="utf-8")
        with path.open(newline="", encoding="utf-8") as f:   # with closes the file even on error
            rows = list(csv.DictReader(f))       # handles quotes and embedded commas
    assert rows[0] == {"id": "1", "note": "Lee, A"}

    cfg = json.loads('{"b": 1, "a": [true, null]}')
    assert cfg["a"] == [True, None]
    assert json.dumps(cfg, sort_keys=True) == '{"a": [true, null], "b": 1}'

    t = datetime.fromisoformat("2026-03-08T01:30:00-08:00")   # aware: has an offset
    utc = t.astimezone(timezone.utc)
    assert utc == datetime(2026, 3, 8, 9, 30, tzinfo=timezone.utc)   # same instant
    print(utc.isoformat(), (utc + timedelta(hours=1)).hour)


main()
```

The program prints `2026-03-08T09:30:00+00:00 10`.

Rules that prevent most parsing bugs:

- `str.split(",")` is not CSV: quoted fields can contain commas. Use `csv` or a real scanner.
- Catch the narrowest exception around the one call that can fail: `try: n = int(raw)` then `except ValueError:`.
- Comparing a naive `datetime` (no offset) with an aware one raises `TypeError`. Convert everything to UTC at the edge.
- Open text files with an explicit `encoding="utf-8"`, and CSV files with `newline=""` too.

## Check: text and formats
id: text_check
difficulty: medium
minutes: 4
concepts: split, partition, re, json, datetime

Fill in the results.

### Blanks
```python
len('id,"Lee, A","x,y",3'.split(","))                    # [[6]]
"a=b=c".partition("=")[2]                                # [[b=c]]
bool(re.match(r"\d+", "42px")), bool(re.fullmatch(r"\d+", "42px"))   # [[True False]]
json.dumps({"b": 1, "a": [True, None]}, sort_keys=True)   # [[{"a": [true, null], "b": 1}]]
datetime.fromisoformat("2026-01-01T00:30:00+02:00").astimezone(timezone.utc).day   # [[31]]
```

### Explanation
Two quoted commas add two extra pieces to four fields. `partition` splits at the first separator only. `match` anchors only the start. JSON writes `true` and `null`. 00:30 at UTC+2 is 22:30 on December 31 in UTC.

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

## Flatten a JSON config
id: flatten_json
difficulty: medium
minutes: 18
concepts: json, recursion, dicts

A config diff tool compares flattened keys. Parse `text` with `json.loads` and flatten it:

- A dict's entries become `parent.key`, a list's items `parent.0`, `parent.1`, …
- A leaf is any value that isn't a non-empty dict or list. Its value is `json.dumps(leaf)`, so `"80"` and `80` stay different.
- The top-level value has the empty path `""`. Keys of nested values start without a leading dot.

Return `[path, value]` pairs sorted by path. Return `None` if `text` isn't valid JSON.

`'{"db": {"port": 5432, "hosts": ["a", "b"]}, "debug": false}'` gives `[["db.hosts.0", '"a"'], ["db.hosts.1", '"b"'], ["db.port", "5432"], ["debug", "false"]]`.

### Hints
- `json.JSONDecodeError` is the exception to catch.
- A recursive helper `walk(value, path)` with `path + "." + key if path else key` handles the first level.

### Starter
```python
def solve(text):
    pass
```

### Solution
```python
import json


def solve(text):
    try:
        root = json.loads(text)
    except json.JSONDecodeError:
        return None
    out = []

    def walk(value, path):
        if isinstance(value, dict) and value:
            items = value.items()
        elif isinstance(value, list) and value:
            items = enumerate(value)
        else:
            out.append([path, json.dumps(value)])
            return
        for key, child in items:
            walk(child, f"{path}.{key}" if path else str(key))

    walk(root, "")
    return sorted(out)
```

### Tests
```python
solve('{"db": {"port": 5432, "hosts": ["a", "b"]}, "debug": false}') == [["db.hosts.0", '"a"'], ["db.hosts.1", '"b"'], ["db.port", "5432"], ["debug", "false"]]
solve("{bad") == None
solve("") == None
solve("7") == [["", "7"]]
solve('{"a": {}, "b": [], "c": null}') == [["a", "{}"], ["b", "[]"], ["c", "null"]]
solve('{"p": "80", "q": 80}') == [["p", '"80"'], ["q", "80"]]
solve('[[1, [2]], {"x": 1.5}]') == [["0.0", "1"], ["0.1.0", "2"], ["1.x", "1.5"]]
solve('{"é": "ü"}') == [["é", '"\\u00fc"']]
```

### Editorial
Recursion follows the shape of the data: a container recurses, everything else is a leaf. Empty containers are leaves too, or they would disappear from the diff. `json.dumps` on the leaf keeps the type visible (`"80"` vs `80`, `null` vs missing) and escapes non-ASCII by default.

## Count events in a UTC window
id: utc_window
difficulty: medium
minutes: 18
concepts: datetime, time zones, validation

An incident report asks how many events fall in `[start, end)`. All three arguments are ISO 8601 strings that `datetime.fromisoformat` accepts. `start` and `end` always carry an offset. An event without an offset is ambiguous: don't guess its zone, count it as rejected. Return `[inside, rejected]`.

`"2026-03-08T01:30:00-08:00"` and `"2026-03-08T09:30:00Z"` are the same instant.

### Hints
- `t.tzinfo is None` tells you the string had no offset.
- Aware datetimes compare by instant, whatever their offsets.

### Starter
```python
def solve(stamps, start, end):
    pass
```

### Solution
```python
from datetime import datetime


def solve(stamps, start, end):
    lo, hi = datetime.fromisoformat(start), datetime.fromisoformat(end)
    inside = rejected = 0
    for s in stamps:
        t = datetime.fromisoformat(s)
        if t.tzinfo is None:
            rejected += 1
        elif lo <= t < hi:
            inside += 1
    return [inside, rejected]
```

### Tests
```python
solve(["2026-03-08T01:30:00-08:00", "2026-03-08T09:30:00Z"], "2026-03-08T09:00:00+00:00", "2026-03-08T10:00:00+00:00") == [2, 0]
solve([], "2026-01-01T00:00:00Z", "2026-01-02T00:00:00Z") == [0, 0]
solve(["2026-01-01T12:00:00"], "2026-01-01T00:00:00Z", "2026-01-02T00:00:00Z") == [0, 1]
solve(["2026-01-02T00:00:00Z", "2026-01-01T00:00:00Z"], "2026-01-01T00:00:00Z", "2026-01-02T00:00:00Z") == [1, 0]
solve(["2026-01-01T01:59:59+02:00"], "2026-01-01T00:00:00Z", "2026-01-02T00:00:00Z") == [0, 0]
solve(["2026-01-02T01:00:00+05:30", "2025-12-31T23:30:00-01:00"], "2026-01-01T00:00:00+00:00", "2026-01-02T00:00:00+00:00") == [2, 0]
```

### Editorial
Aware datetimes compare as instants, so no manual conversion is needed once the strings are parsed. The trap is naive timestamps: comparing one with an aware datetime raises `TypeError`, and assuming it is UTC silently shifts events by hours. Reject at the edge and report the count.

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

# 10 · Concurrency
Threads, processes and `asyncio`: which one helps, and how to bound how much runs at once.

## Threads, processes and asyncio
id: py_concurrency
minutes: 14
summary: The GIL, threads with locks and queues, worker pools, processes, coroutines, tasks, asyncio queues, timeouts and cancellation.
concepts: threading, queue, concurrent.futures, multiprocessing, asyncio

The GIL lets one thread run Python bytecode at a time. Threads still help when code waits on I/O (sockets, files, `time.sleep`). CPU-bound Python needs processes.

**Threads.** Threads share memory. `counter += 1` is a read, an add and a write, so two threads can lose updates. Guard shared state with a `Lock`, or hand work over through a `queue.Queue`, which is already thread-safe.

```python
import queue
import threading
import time


def main():
    lock = threading.Lock()
    done = []
    jobs = queue.Queue()

    def worker():
        while (item := jobs.get()) is not None:   # None is the stop signal
            time.sleep(0.01)                     # stand-in for a blocking call
            with lock:
                done.append(item * 10)

    threads = [threading.Thread(target=worker) for _ in range(4)]
    for t in threads:
        t.start()
    for item in range(20):
        jobs.put(item)
    for _ in threads:
        jobs.put(None)                           # one sentinel per worker
    for t in threads:
        t.join()
    assert sorted(done) == [i * 10 for i in range(20)]
    print(len(done), "jobs on", len(threads), "threads")


main()
```

The program prints `20 jobs on 4 threads`, in about 50 ms instead of 200 ms.

**Pools.** `concurrent.futures` runs that pattern for you. `map` returns results in input order; `as_completed` yields futures as they finish. `future.result()` re-raises the job's exception.

```python
import hashlib
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor, as_completed


def digest(n):                                   # CPU-bound: worth a process
    return hashlib.sha256(str(n).encode() * 10_000).hexdigest()[:8]


def lookup(n):
    if n == 3:
        raise KeyError(n)
    return n * n


if __name__ == "__main__":                       # required: child processes import this file
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = {pool.submit(lookup, n): n for n in range(5)}
        ok, failed = {}, []
        for f in as_completed(futures):
            try:
                ok[futures[f]] = f.result()
            except KeyError:
                failed.append(futures[f])
    with ProcessPoolExecutor() as pool:
        hashes = list(pool.map(digest, range(8), chunksize=4))
    assert failed == [3] and ok[4] == 16 and len(hashes) == 8
    print(sorted(ok.items()), failed)
```

The program prints `[(0, 0), (1, 1), (2, 4), (4, 16)] [3]`. Process arguments and results are pickled, so lambdas and open files can't cross, and small jobs are dominated by the copying. Batch them with `chunksize`.

**Coroutines.** `asyncio` runs many waiting tasks on one thread. `await` is the only place a task can pause, so code between awaits never interleaves with other tasks and needs no lock.

```python
import asyncio


async def fetch(url, delay=0.05):
    await asyncio.sleep(delay)                   # stand-in for network I/O
    return len(url)


async def main():
    task = asyncio.create_task(fetch("a"))       # starts at the next await
    results = await asyncio.gather(*(fetch(u) for u in ["bb", "ccc"]))   # input order
    try:
        await asyncio.wait_for(fetch("slow", delay=5), timeout=0.1)
        timed_out = False
    except TimeoutError:                         # the inner call was cancelled
        timed_out = True

    q = asyncio.Queue()
    seen = []

    async def worker():
        while True:
            url = await q.get()
            try:
                seen.append(await fetch(url, 0.01))
            finally:
                q.task_done()

    workers = [asyncio.create_task(worker()) for _ in range(3)]
    for u in ["a", "bb", "ccc", "dddd"]:
        q.put_nowait(u)
    await q.join()                               # every item processed
    for w in workers:
        w.cancel()
    await asyncio.gather(*workers, return_exceptions=True)
    assert await task == 1 and results == [2, 3] and timed_out and sorted(seen) == [1, 2, 3, 4]
    print(results, timed_out, sorted(seen))


asyncio.run(main())
```

The program prints `[2, 3] True [1, 2, 3, 4]`.

A fixed set of worker tasks reading an `asyncio.Queue` bounds concurrency without creating a task per item. `task_done()` after each item lets `await q.join()` wait until everything, including items added by workers, is processed. Then cancel the workers and wait for them.

Rules:

- Calling an `async def` function only creates a coroutine. Nothing runs until it is awaited or wrapped in a task.
- A blocking call (`time.sleep`, `requests.get`) inside a coroutine stalls every task. Use the async version or `await asyncio.to_thread(fn)`.
- `task.cancel()` raises `CancelledError` inside the task at its current `await`. Clean up in `finally` and let it propagate.
- Keep a reference to every task you create; the event loop holds only a weak one.

## Check: concurrency
id: concurrency_check
difficulty: medium
minutes: 3
concepts: GIL, asyncio

Match each workload to the tool that speeds it up.

### Match
| Workload | Tool |
|---|---|
| Download 500 files over HTTP with a blocking client | `ThreadPoolExecutor` |
| Hash 40 GB of files with pure-Python code on 16 cores | `ProcessPoolExecutor` |
| Keep 10 000 idle websocket connections open | `asyncio` |
| Call a blocking library from inside a coroutine | `asyncio.to_thread` |
| Hand items from one reader thread to four writer threads | `queue.Queue` |
| Give up on a slow call after 2 seconds | `asyncio.wait_for` |

### Explanation
Threads overlap waiting, processes overlap computing, and asyncio scales waiting to many connections on one thread. Blocking code inside the event loop must move to a thread. A `queue.Queue` is the thread-safe hand-off between threads, and `wait_for` cancels the call when the timeout expires.

## Build a thread worker pool
id: worker_pool
difficulty: medium
minutes: 25
concepts: threading, queue.Queue, worker pools, exceptions

An uploader runs blocking jobs (HTTP calls, disk writes) on a fixed number of threads. Write `run_pool(jobs, workers)`:

- `jobs` is a list of zero-argument functions that block for a while. Run them on at most `workers` threads, and keep all of them busy while jobs remain.
- Return the results in the order of `jobs`. If a job raises, its slot holds the exception object instead, and the other jobs still run.
- Return only after every job has finished, with no worker threads left running.

Write it with `threading.Thread` and `queue.Queue`. The grader records how many jobs run at once and how many distinct threads ran them; a thread per job, or one job at a time, fails.

### Hints
- Put `(index, job)` pairs in a `queue.Queue`, then one `None` per worker as a stop signal.
- Each worker writes `results[index]`. Different indices of one list need no lock.
- `except Exception as e: results[i] = e` keeps one failure from killing the worker.

### Starter
```python
import queue
import threading


def run_pool(jobs, workers):
    return [job() for job in jobs]
```

### Solution
```python
import queue
import threading


def run_pool(jobs, workers):
    results = [None] * len(jobs)
    todo = queue.Queue()

    def worker():
        while (item := todo.get()) is not None:
            i, job = item
            try:
                results[i] = job()
            except Exception as e:
                results[i] = e

    threads = [threading.Thread(target=worker) for _ in range(min(workers, len(jobs)))]
    for t in threads:
        t.start()
    for item in enumerate(jobs):
        todo.put(item)
    for _ in threads:
        todo.put(None)
    for t in threads:
        t.join()
    return results
```

### Files
```python file=problem.py
import threading
import time

from gymkit.spec import Problem


def reference(delays, fails, workers):
    out = [["error", f"job {i}"] if i in fails else i * 10 for i in range(len(delays))]
    return [out, min(workers, len(delays)), True, 0]


def call(module, args):
    delays, fails, workers = args
    lock = threading.Lock()
    state = {"now": 0, "peak": 0}
    idents = set()
    before = threading.active_count()

    def make(i, d):
        def job():
            with lock:
                state["now"] += 1
                state["peak"] = max(state["peak"], state["now"])
                idents.add(threading.get_ident())
            time.sleep(d / 1000)
            with lock:
                state["now"] -= 1
            if i in fails:
                raise ValueError(f"job {i}")
            return i * 10
        return job

    results = module.run_pool([make(i, d) for i, d in enumerate(delays)], workers)
    out = [["error", str(r)] if isinstance(r, Exception) else r for r in results]
    leftover = threading.active_count() - before
    return [out, state["peak"], len(idents) <= workers, leftover]


def cases():
    rows = [
        ([40, 40, 40, 40, 40], [], 2),
        ([30] * 12, [], 4),
        ([30, 30], [], 8),
        ([], [], 3),
        ([30, 60, 30, 30], [1], 2),
        ([30] * 6, [0, 5], 3),
        ([50, 20, 20, 20, 20, 20], [], 1),
        ([30] * 30, [3, 7, 11], 6),
    ]
    return [{"delays": d, "fails": f, "workers": w} for d, f, w in rows]


def build():
    return Problem(slug="worker_pool", title="Build a thread worker pool", difficulty="medium",
                   summary="threading, queue.Queue, worker pools", params=["delays", "fails", "workers"],
                   reference=reference, functional_cases=cases, call=call)
```

### Editorial
The queue does the synchronisation: `get` blocks until an item arrives, and each worker leaves its loop at its own `None`. Results go into a pre-sized list by index, so the order is the input order whatever finishes first. Catching `Exception` per job keeps the worker alive; catching `BaseException` would also swallow `KeyboardInterrupt`. `join` makes sure no thread outlives the call. `ThreadPoolExecutor(workers)` with `submit` and `future.exception()` is the same design, packaged.

```python
import queue
import threading


def run_pool(jobs, workers):
    results = [None] * len(jobs)
    todo = queue.Queue()

    def worker():
        while (item := todo.get()) is not None:
            i, job = item
            try:
                results[i] = job()
            except Exception as e:
                results[i] = e

    threads = [threading.Thread(target=worker) for _ in range(min(workers, len(jobs)))]
    for t in threads:
        t.start()
    for item in enumerate(jobs):
        todo.put(item)
    for _ in threads:
        todo.put(None)
    for t in threads:
        t.join()
    return results
```

## Run jobs with a concurrency limit
id: gather_limited
difficulty: medium
minutes: 20
concepts: asyncio, Semaphore, gather

A crawler must not open more than `limit` connections. Write `async def gather_limited(jobs, limit)`:

- `jobs` is a list of zero-argument async functions. Call each one and await it.
- At most `limit` jobs may be running at any moment, and up to `limit` should run at once when that many are waiting.
- Return the results in the order of `jobs`, like `asyncio.gather`.

The grader's jobs sleep for a few milliseconds and record how many run at the same time. Running them one by one is too slow to show the limit is used; an unbounded `gather` breaks it.

### Hints
- `asyncio.Semaphore(limit)` with `async with` around each `await job()`.
- `asyncio.gather` keeps input order even when jobs finish out of order.

### Starter
```python
import asyncio


async def gather_limited(jobs, limit):
    return [await job() for job in jobs]
```

### Solution
```python
import asyncio


async def gather_limited(jobs, limit):
    sem = asyncio.Semaphore(limit)

    async def run(job):
        async with sem:
            return await job()

    return await asyncio.gather(*(run(job) for job in jobs))
```

### Files
```python file=problem.py
import asyncio

from gymkit.spec import Problem


def reference(delays, limit):
    return [[d * 10 for d in delays], min(limit, len(delays))]


def call(module, args):
    delays, limit = args
    state = {"now": 0, "peak": 0}

    def make(d):
        async def job():
            state["now"] += 1
            state["peak"] = max(state["peak"], state["now"])
            await asyncio.sleep(d / 1000)
            state["now"] -= 1
            return d * 10
        return job

    results = asyncio.run(module.gather_limited([make(d) for d in delays], limit))
    return [list(results), state["peak"]]


def cases():
    rows = [
        ([5, 1, 3], 2),
        ([2] * 20, 5),
        ([1, 1], 10),
        ([], 3),
        ([4, 3, 2, 1], 1),
        ([3, 1, 2, 5, 4, 1, 1, 2], 3),
    ]
    return [{"delays": d, "limit": n} for d, n in rows]


def build():
    return Problem(slug="gather_limited", title="Run jobs with a concurrency limit", difficulty="medium",
                   summary="asyncio, Semaphore, gather", params=["delays", "limit"], reference=reference,
                   functional_cases=cases, call=call)
```

### Editorial
The semaphore admits `limit` tasks; the others wait at `async with` without blocking the event loop. `gather` starts every wrapper at once and returns results in input order. The starter's list comprehension awaits one job at a time, so the peak is 1. Production crawlers often use a fixed set of worker tasks reading from an `asyncio.Queue` instead, which avoids creating 100 000 waiting tasks.

## Crawl with async workers
id: async_crawl
difficulty: hard
minutes: 30
concepts: asyncio, asyncio.Queue, worker tasks, cancellation

Write `async def crawl(start, fetch, workers)` for a link checker:

- `await fetch(url)` returns the list of URLs that page links to. Links can repeat, point back to visited pages or form cycles.
- Fetch every page reachable from `start` exactly once, with at most `workers` fetches in flight at any moment, and keep `workers` fetches running while enough pages are waiting.
- A page that doesn't exist raises `LookupError`. Skip it: it is not in the result and the crawl continues.
- Return the sorted list of pages fetched successfully. No worker task may still be running when `crawl` returns.

The grader's `fetch` sleeps a few milliseconds, counts concurrent calls and calls per URL.

### Hints
- Start `workers` tasks that loop on `await queue.get()`. Add a URL to a `seen` set when you enqueue it, so duplicates never enter the queue.
- Call `queue.task_done()` in a `finally`, so a failed fetch still counts. `await queue.join()` then returns once every enqueued URL is processed.
- After `join`, cancel the workers and `await asyncio.gather(*tasks, return_exceptions=True)`.

### Starter
```python
import asyncio


async def crawl(start, fetch, workers):
    return []
```

### Solution
```python
import asyncio


async def crawl(start, fetch, workers):
    queue = asyncio.Queue()
    seen, ok = {start}, []
    queue.put_nowait(start)

    async def worker():
        while True:
            url = await queue.get()
            try:
                links = await fetch(url)
            except LookupError:
                continue
            else:
                ok.append(url)
                for link in links:
                    if link not in seen:
                        seen.add(link)
                        queue.put_nowait(link)
            finally:
                queue.task_done()

    tasks = [asyncio.create_task(worker()) for _ in range(workers)]
    await queue.join()
    for t in tasks:
        t.cancel()
    await asyncio.gather(*tasks, return_exceptions=True)
    return sorted(ok)
```

### Files
```python file=problem.py
import asyncio
import signal
from collections import Counter, deque

from gymkit.spec import Problem


def _limited(fn, seconds=10):
    """Fail instead of hanging, for example when queue.join() never returns."""
    def stop(*_):
        raise TimeoutError(f"still running after {seconds} s: does every get() have a task_done()?")
    try:
        old = signal.signal(signal.SIGALRM, stop)
    except (ValueError, AttributeError):
        return fn()
    signal.setitimer(signal.ITIMER_REAL, seconds)
    try:
        return fn()
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, old)


def _reachable(pages, start):
    seen, order = {start}, deque([start])
    ok = []
    while order:
        url = order.popleft()
        if url not in pages:
            continue
        ok.append(url)
        for link in pages[url]:
            if link not in seen:
                seen.add(link)
                order.append(link)
    return seen, sorted(ok)


def reference(pages, start, workers, need):
    seen, ok = _reachable(pages, start)
    return [ok, True, True, True, 0]


def call(module, args):
    pages, start, workers, need = args
    calls = Counter()
    state = {"now": 0, "peak": 0}

    async def fetch(url):
        calls[url] += 1
        state["now"] += 1
        state["peak"] = max(state["peak"], state["now"])
        try:
            await asyncio.sleep(0.02)
            if url not in pages:
                raise LookupError(url)
            return list(pages[url])
        finally:
            state["now"] -= 1

    async def main():
        got = await module.crawl(start, fetch, workers)
        others = [t for t in asyncio.all_tasks() if t is not asyncio.current_task() and not t.done()]
        return got, len(others)

    got, running = _limited(lambda: asyncio.run(main()))
    seen, _ = _reachable(pages, start)
    return [sorted(got), set(calls) == seen and all(n == 1 for n in calls.values()),
            state["peak"] <= workers, state["peak"] >= need, running]


def case(pages, start, workers, need, name):
    return {"pages": pages, "start": start, "workers": workers, "need": need, "_name": name}


def cases():
    wide = {"/": [f"/p{i}" for i in range(20)], **{f"/p{i}": ["/"] for i in range(20)}}
    tree = {"/": ["/a", "/b"], "/a": ["/a1", "/a2", "/b"], "/b": ["/b1", "/a"], "/a1": [], "/a2": ["/"], "/b1": ["/b1"]}
    broken = {"/": ["/ok", "/gone", "/ok", "/gone2"], "/ok": ["/gone", "/deep"], "/deep": []}
    chain = {f"/{i}": [f"/{i + 1}"] for i in range(15)}
    grid = {f"/{r}/{c}": [f"/{r + 1}/{c}", f"/{r}/{c + 1}"] for r in range(6) for c in range(6)}
    return [
        case(wide, "/", 5, 5, "20 links from the root, 5 workers"),
        case(tree, "/", 3, 2, "cycles and repeated links"),
        case(broken, "/", 4, 2, "missing pages"),
        case({"/": []}, "/", 2, 1, "single page"),
        case({}, "/", 2, 0, "missing start"),
        case(chain, "/0", 4, 1, "chain"),
        case(grid, "/0/0", 8, 6, "grid with missing edges"),
        case(wide, "/", 1, 1, "one worker"),
    ]


def build():
    return Problem(slug="async_crawl", title="Crawl with async workers", difficulty="hard",
                   summary="asyncio, Queue, worker tasks, cancellation", params=["pages", "start", "workers", "need"],
                   reference=reference, functional_cases=cases, call=call)
```

### Editorial
A fixed set of worker tasks bounds concurrency by construction, and the queue holds the frontier however large it grows. `join` waits for the count of unfinished items to reach zero; that count includes items enqueued by workers while they run, which is why `task_done` must run for every `get`, including failed fetches. Checking and adding to `seen` with no `await` in between is safe without a lock, because tasks switch only at an `await`. Workers loop forever, so the crawler cancels them and awaits the cancellations before returning. A `gather` of one task per page works for small sites, but it has no bound and can't discover new pages while it waits.

```python
import asyncio


async def crawl(start, fetch, workers):
    queue = asyncio.Queue()
    seen, ok = {start}, []
    queue.put_nowait(start)

    async def worker():
        while True:
            url = await queue.get()
            try:
                links = await fetch(url)
            except LookupError:
                continue
            else:
                ok.append(url)
                for link in links:
                    if link not in seen:
                        seen.add(link)
                        queue.put_nowait(link)
            finally:
                queue.task_done()

    tasks = [asyncio.create_task(worker()) for _ in range(workers)]
    await queue.join()
    for t in tasks:
        t.cancel()
    await asyncio.gather(*tasks, return_exceptions=True)
    return sorted(ok)
```

## Hedge a request across replicas
id: first_ok
difficulty: hard
minutes: 25
concepts: asyncio, tasks, wait, timeouts, cancellation

To cut tail latency, a client sends the same read to every replica and uses the first good answer. Write `async def first_ok(calls, timeout_ms)`:

- `calls` is a list of zero-argument async functions, one per replica. Start them all at once.
- Return the result of the first call that **succeeds**. A call that raises doesn't count; keep waiting for the others.
- If every call fails, or none succeeds within `timeout_ms`, return `None`.
- Before returning, cancel every call still running and wait until the cancellations have completed.

The grader's replicas sleep for different times and record whether they finished or were cancelled by the time `first_ok` returns.

### Hints
- `asyncio.wait(tasks, timeout=..., return_when=asyncio.FIRST_COMPLETED)` returns `(done, pending)`. Loop until a done task has no exception.
- Track the remaining time with `loop.time()` so the total wait never exceeds the timeout.
- `task.cancel()` only requests cancellation. `await asyncio.gather(*pending, return_exceptions=True)` waits for it.

### Starter
```python
import asyncio


async def first_ok(calls, timeout_ms):
    return None
```

### Solution
```python
import asyncio


async def first_ok(calls, timeout_ms):
    loop = asyncio.get_running_loop()
    deadline = loop.time() + timeout_ms / 1000
    pending = {asyncio.create_task(c()) for c in calls}
    result = None
    try:
        while pending:
            left = deadline - loop.time()
            if left <= 0:
                break
            done, pending = await asyncio.wait(pending, timeout=left, return_when=asyncio.FIRST_COMPLETED)
            winners = [t for t in done if t.exception() is None]
            if winners:
                result = winners[0].result()
                break
    finally:
        for t in pending:
            t.cancel()
        await asyncio.gather(*pending, return_exceptions=True)
    return result
```

### Files
```python file=problem.py
import asyncio

from gymkit.spec import Problem


def reference(replicas, timeout_ms):
    ok = [(d, i) for i, (d, good, _) in enumerate(replicas) if good and d < timeout_ms]
    end = min(ok)[0] if ok else timeout_ms
    result = replicas[min(ok)[1]][2] if ok else None
    finished = [i for i, (d, _, _) in enumerate(replicas) if d <= end]
    cancelled = [i for i in range(len(replicas)) if i not in finished]
    if not ok and all(d < timeout_ms for d, _, _ in replicas):
        cancelled = []
    return [result, finished, cancelled]


def call(module, args):
    replicas, timeout_ms = args
    finished, cancelled = [], []

    def make(i, d, good, value):
        async def replica():
            try:
                await asyncio.sleep(d / 1000)
            except asyncio.CancelledError:
                cancelled.append(i)
                raise
            finished.append(i)
            if not good:
                raise ConnectionError(f"replica {i}")
            return value
        return replica

    async def main():
        result = await module.first_ok([make(i, *r) for i, r in enumerate(replicas)], timeout_ms)
        return [result, sorted(finished), sorted(cancelled)]   # state at the moment first_ok returns

    return asyncio.run(main())


def cases():
    rows = [
        ([[120, True, "slow"], [20, True, "fast"], [200, True, "slower"]], 1000, "fastest wins"),
        ([[20, False, "x"], [80, True, "second"], [200, True, "third"]], 1000, "first one fails"),
        ([[20, False, "a"], [60, False, "b"]], 1000, "all fail"),
        ([[300, True, "late"], [400, True, "later"]], 100, "timeout"),
        ([[30, False, "a"], [400, True, "late"]], 150, "failure then timeout"),
        ([], 100, "no replicas"),
        ([[40, True, 0]], 500, "falsy result"),
        ([[20, False, "a"], [60, False, "b"], [100, True, "c"], [400, True, "d"]], 1000, "two failures first"),
    ]
    return [{"replicas": r, "timeout_ms": t, "_name": n} for r, t, n in rows]


def build():
    return Problem(slug="first_ok", title="Hedge a request across replicas", difficulty="hard",
                   summary="asyncio, tasks, wait, timeouts, cancellation", params=["replicas", "timeout_ms"],
                   reference=reference, functional_cases=cases, call=call)
```

### Editorial
`asyncio.wait` with `FIRST_COMPLETED` hands back finished tasks without raising their exceptions, so failed replicas are skipped by checking `t.exception()`. A fresh timeout each loop would let three slow failures stretch a 1-second budget to 3 seconds; computing `left` from one deadline prevents that. `cancel()` schedules a `CancelledError` at the task's next await, and only the `gather` afterwards guarantees the replicas have actually stopped (closed their sockets, released their slots) when the function returns. The `finally` also cleans up if the caller cancels `first_ok` itself. Returning `None` only when the winner's value is falsy would be a bug, which the `0` case checks.

```python
import asyncio


async def first_ok(calls, timeout_ms):
    loop = asyncio.get_running_loop()
    deadline = loop.time() + timeout_ms / 1000
    pending = {asyncio.create_task(c()) for c in calls}
    result = None
    try:
        while pending:
            left = deadline - loop.time()
            if left <= 0:
                break
            done, pending = await asyncio.wait(pending, timeout=left, return_when=asyncio.FIRST_COMPLETED)
            winners = [t for t in done if t.exception() is None]
            if winners:
                result = winners[0].result()
                break
    finally:
        for t in pending:
            t.cancel()
        await asyncio.gather(*pending, return_exceptions=True)
    return result
```

# 11 · Modules, packages and tests
Organize code into modules, install packages in a virtual environment, and write tests that catch real bugs.

## Modules, packages and tests
id: py_testing
minutes: 12
summary: Modules and imports, packages, virtual environments and pip, type hints, and tests that catch real bugs.
concepts: modules, packages, venv, pip, type hints, pytest, testing

A file is a module; a directory of modules is a package. `import json` binds the module, `from pathlib import Path` binds one name. Python looks for modules in the script's directory, then the standard library, then installed packages.

```text
shop/
  pyproject.toml          # name, version, dependencies
  src/shop/__init__.py    # makes shop a package
  src/shop/prices.py
  tests/test_prices.py
```

Install third-party packages into a virtual environment per project, never into the system Python:

```sh
python3 -m venv .venv && source .venv/bin/activate
python -m pip install pytest
python -m pytest -q
```

Type hints document what a function takes and returns. Python ignores them at run time; a checker such as `mypy` reads them and finds mismatches before the code runs.

```python
def parse_cents(text: str) -> int:
    """'12.34' -> 1234. Raises ValueError for anything else."""
    whole, dot, frac = text.partition(".")
    if not whole.isdecimal() or not whole.isascii() or (dot and (len(frac) != 2 or not frac.isdecimal())):
        raise ValueError(f"bad amount {text!r}")
    return int(whole) * 100 + (int(frac) if dot else 0)


def test_parse_cents() -> None:
    for raw, want in [("12.34", 1234), ("0.05", 5), ("7", 700)]:
        assert parse_cents(raw) == want, raw


def test_rejects() -> None:
    for raw in ["", ".5", "1.2", "1.234", "-1.00", "1,00", "１"]:
        try:
            parse_cents(raw)
        except ValueError:
            continue
        raise AssertionError(f"accepted {raw!r}")


test_parse_cents()
test_rejects()
print("2 tests passed")
```

The program prints `2 tests passed`. Saved as `test_prices.py`, pytest finds and runs every `test_*` function without the last three lines; `pytest.mark.parametrize` and `with pytest.raises(ValueError):` replace the loops.

Where bugs hide, and therefore where tests go:

- **Boundaries.** Empty input, one element, exactly at a limit, one past it.
- **The whole output.** `assert len(batches) == 3` passes with a wrong batch; compare the full value.
- **Side effects.** The input list after the call, files left open, calls made to a dependency.
- **Errors.** Bad input raises the documented exception, not a different one.

Pass slow or random dependencies in (a clock, an HTTP client) so tests can substitute fakes; `unittest.mock.Mock` records calls when you need to assert on them. To judge a test suite, break the code on purpose. If every test still passes, the suite tests nothing.

## Write tests that catch the bugs
id: catch_bugs
difficulty: medium
minutes: 20
concepts: testing, assertions, boundaries

Write `check(chunk)`: a function of `assert` statements that tests an implementation of `chunk(items, size)`. The spec:

- Split `items` into lists of length `size`, in order. Only the last list may be shorter. No empty lists: `chunk([], 3) == []`.
- `size` must be a positive integer; `chunk(items, 0)` raises `ValueError`.
- The input list must not be modified.

The grader calls your `check` with a correct implementation, which must pass, and with five broken ones, each of which your `check` must reject by failing an assertion or raising.

### Hints
- One bug lives at each boundary: an empty input, a length that divides evenly, `size == 1`, `size == 0`.
- Compare whole results, and look at the input list after the call.

### Starter
```python
def check(chunk):
    assert chunk([1, 2, 3], 2) is not None
```

### Solution
```python
def check(chunk):
    assert chunk([1, 2, 3, 4, 5], 2) == [[1, 2], [3, 4], [5]]
    assert chunk([1, 2, 3, 4], 2) == [[1, 2], [3, 4]]
    assert chunk([], 3) == []
    assert chunk([7, 8], 1) == [[7], [8]]
    items = [1, 2, 3]
    chunk(items, 2)
    assert items == [1, 2, 3]
    try:
        chunk([1], 0)
    except ValueError:
        pass
    else:
        raise AssertionError("size 0 must raise ValueError")
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def good(items, size):
    if size < 1:
        raise ValueError(size)
    return [items[i:i + size] for i in range(0, len(items), size)]


def trailing_empty(items, size):
    if size < 1:
        raise ValueError(size)
    out = [items[i:i + size] for i in range(0, len(items), size)]
    if len(items) % size == 0:
        out.append([])
    return out


def drops_tail(items, size):
    if size < 1:
        raise ValueError(size)
    return [items[i:i + size] for i in range(0, len(items) - size + 1, size)]


def size_one_off(items, size):
    if size < 1:
        raise ValueError(size)
    step = size if size > 1 else 2
    return [items[i:i + step] for i in range(0, len(items), step)]


def mutates(items, size):
    if size < 1:
        raise ValueError(size)
    out = []
    while items:
        out.append(items[:size])
        del items[:size]
    return out


def zero_loops(items, size):
    if size == 0:
        return [items[:]] if items else []
    return good(items, size)


IMPLS = {"correct": good, "trailing_empty": trailing_empty, "drops_tail": drops_tail,
         "size_one": size_one_off, "mutates_input": mutates, "accepts_zero": zero_loops}


def reference(names):
    return [n == "correct" for n in names]


def call(module, args):
    (names,) = args
    out = []
    for n in names:
        try:
            module.check(IMPLS[n])
            out.append(True)
        except Exception:
            out.append(False)
    return out


def cases():
    return [{"names": ["correct"]}] + [{"names": ["correct", n]} for n in IMPLS if n != "correct"]


def build():
    return Problem(slug="catch_bugs", title="Write tests that catch the bugs", difficulty="medium",
                   summary="testing, assertions, boundaries", params=["names"], reference=reference,
                   functional_cases=cases, call=call)
```

### Editorial
Each broken implementation passes a typical example such as `chunk([1, 2, 3], 2)`. Catching them takes one test per boundary: an even split (`trailing_empty`), a short last chunk (`drops_tail`), `size == 1`, a check of the input afterwards (`mutates_input`) and the invalid size. This is mutation testing by hand: tools like `mutmut` generate such variants automatically and report the ones your suite misses.

# 12 · Project · Resolve a build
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
Without the new edge, step 3 pops `db`, `api` reaches zero, and the order is `log, cli, db, api`. With `log → api`, `api`, `db` and `log` form cycles, so no target starts at count 0 and the heap is empty from the start. `cli` is not on a cycle but depends on `log`, so it is reported as unbuildable too.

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
