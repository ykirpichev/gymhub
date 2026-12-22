---
id: python
title: Python
publish: upload
langs: python
gpu: false
order: 2.2
---

Learn Python by writing it, from your first script to typed code, binary files, SQL, concurrency and performance. A short program you can run comes before every coding lab. The labs use realistic input, edge cases and sizes that slow solutions fail. The course ends with a build tool in three parts.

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

## Comparisons and if
id: py_if
minutes: 4
summary: Chained comparisons, if/else and testing the values on each side of a boundary.
concepts: if, comparisons, boundaries

```python
def shipping(items):
    base = 300 * items
    if 1 <= items <= 3:                         # both ends in one expression
        return base + 500
    return base


for n, want in [(0, 0), (1, 800), (3, 1400), (4, 1200)]:
    assert shipping(n) == want, n
print([shipping(n) for n in range(5)])
```

The program prints `[0, 800, 1100, 1400, 1200]`.

`1 <= items <= 3` means `1 <= items and items <= 3`. A rule that changes at a value needs a test on each side of it: here 0 and 1, then 3 and 4. The text after the comma in `assert` appears in the error, so a failing row names itself.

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

## Formatting numbers
id: py_format
minutes: 5
summary: Format specs round for display; compare the rounded value when the text decides.
concepts: f-strings, round, format spec

```python
def show_ms(ms):
    if ms < 1000:
        return f"{ms} ms"
    return f"{ms / 1000:.2f} s"


assert show_ms(999) == "999 ms" and show_ms(1500) == "1.50 s"
assert f"{59.96:.1f}" == "60.0"                 # rounds up to the next minute
assert round(59.96, 1) == 60.0
assert f"{1234567:,}" == "1,234,567" and f"{255:08b}" == "11111111"

for unit in ["s", "min", "h"]:
    if unit == "min":
        break
print(show_ms(1500), unit, f"{0.0731:.1%}")
```

The program prints `1.50 s min 7.3%`.

`:.2f` rounds the text, not the number. If code picks a unit by comparing the exact value and then prints the rounded one, 59.96 seconds comes out as `60.0 s` instead of `1.0 min`. Compare `round(v, 1)` when the printed form matters.

A `for` variable keeps its last value after the loop.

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

## Loops that carry state
id: py_state
minutes: 4
summary: Update a running value and record it once per iteration.
concepts: loops, state, append

```python
def balances(start, moves):
    history = []
    for amount in moves:
        if start + amount >= 0:                 # refuse an overdraft
            start += amount
        history.append(start)                   # outside the if: one entry per move
    return history


assert balances(10, [-4, -20, 5]) == [6, 6, 11]
assert balances(0, []) == []
print(balances(10, [-4, -20, 5]))
```

The program prints `[6, 6, 11]`.

Indentation decides what happens on every pass. The update belongs to the accepted move; the record belongs to every move. Rebinding the parameter `start` doesn't affect the caller, because integers are immutable and the name is local.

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

## Scan a prefix
id: py_scan
minutes: 5
summary: Walk an index through a string, split at it and look the rest up in a dict.
concepts: while, slicing, dict lookup, validation

```python
SIZES = {"K": 1024, "M": 1024 ** 2}


def split_letters(text):
    i = 0
    while i < len(text) and "A" <= text[i] <= "Z":   # check the length first
        i += 1
    return text[:i], text[i:]


assert split_letters("AB12") == ("AB", "12")
assert split_letters("12") == ("", "12") and split_letters("") == ("", "")
assert "K" in SIZES and "KB" not in SIZES and SIZES.get("X") is None
print(split_letters("AB12"), SIZES["M"])
```

The program prints `('AB', '12') 1048576`.

`and` stops at the first false operand, so `text[i]` is never read past the end. After the scan, `i == 0` means the prefix is missing, and `text[i:]` is everything you haven't checked yet. Requiring that whole remainder to be a known key rejects trailing junk.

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

## Parse a sequence of tokens
id: duration_trace
minutes: 6
summary: Match the longest token first and check that tokens arrive in order.
concepts: parsing, state, validation

Roman numerals below 40 use the tokens `X`, `IX`, `V`, `IV` and `I`. The parser takes one token at a time and remembers which kind it saw last.

```python
TOKENS = [("X", 10), ("IX", 9), ("V", 5), ("IV", 4), ("I", 1)]


def roman(text):
    rest, total, last, steps = text, 0, 0, []
    while rest:
        for rank, (name, value) in enumerate(TOKENS):
            if rest.startswith(name) and rank >= last:
                break
        else:
            return None                         # nothing matched: invalid text
        total, last, rest = total + value, rank, rest[len(name):]
        steps.append(f"{name}={total}")
    return total, steps


assert roman("VX") is None and roman("Z") is None
print(roman("XXIV"))
```

The program prints `(24, ['X=10', 'X=20', 'IV=24'])`.

Each pass removes one token from `rest`, so the loop ends. Three values are the whole state: the text left, the total and the rank of the last token. The rank check is what rejects `VX`.

When one token is a prefix of another (`I` and `IV`, or `m` and `ms`), try the longer one first. Taking `I` from `IV` leaves a `V` in the wrong place.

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
Comprehensions, sorting and the four built-in containers. Pick the container by the operation you repeat.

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

## Group into a dict of sets
id: py_groups
minutes: 4
summary: Build groups with setdefault and return them in a sorted, predictable order.
concepts: dict, set, setdefault, sorting

```python
logins = [["eu", "Ann"], ["us", "bob"], ["eu", "ann"], ["eu", "Cy"]]

by_region = {}
for region, name in logins:
    by_region.setdefault(region, set()).add(name.lower())   # create the set on first use

table = [[region, sorted(names)] for region, names in sorted(by_region.items())]
assert table == [["eu", ["ann", "cy"]], ["us", ["bob"]]]
assert " a  b\t".split() == ["a", "b"] and " a  b".split(" ") == ["", "a", "", "b"]
print(table)
```

The program prints `[['eu', ['ann', 'cy']], ['us', ['bob']]]`.

`setdefault(key, new)` returns the existing value or stores `new` and returns it. A set drops the duplicate as it arrives.

A set has no order you can rely on, and for strings it changes from run to run. Sort before you print, compare or return it.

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

## Sort by several keys
id: py_sort_keys
minutes: 4
summary: Tuple keys, descending numbers, reverse and stable sorting.
concepts: sorted, key, lambda, stability

```python
files = [("b.log", 40), ("a.log", 40), ("c.log", 90)]

by_size = sorted(files, key=lambda f: (-f[1], f[0]))    # size down, then name up
assert [name for name, _ in by_size] == ["c.log", "a.log", "b.log"]

by_ext_then_size = sorted(files, key=lambda f: f[0])    # least important key first
by_ext_then_size.sort(key=lambda f: f[1], reverse=True) # stable: ties keep name order
assert by_ext_then_size == by_size

assert max(files, key=lambda f: f[1]) == ("c.log", 90)
print(by_size[0], sorted(["B", "a"]), sorted(["B", "a"], key=str.lower))
```

The program prints `('c.log', 90) ['B', 'a'] ['a', 'B']`.

Tuples compare left to right, so the second element only matters on a tie. Negating works for numbers. To sort strings descending, sort twice as above: the second sort keeps the order of equal items.

`sorted` returns a new list. `list.sort` works in place and returns `None`.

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

## Remember what you have seen
id: py_seen
minutes: 4
summary: Use sets for membership while a list keeps the order.
concepts: set, membership, order

```python
def first_seen(items):
    seen, out = set(), []
    for x in items:
        if x not in seen:
            seen.add(x)
            out.append(x)
    return out


assert first_seen(["b", "a", "b"]) == ["b", "a"]
assert list(dict.fromkeys(["b", "a", "b"])) == ["b", "a"]   # the same, in one call
old, new = {"a", "b"}, {"b", "c"}
print(first_seen("banana"), sorted(new - old), sorted(old & new))
```

The program prints `['b', 'a', 'n'] ['c'] ['b']`.

The set answers "have I seen this?" in constant time and the list keeps the order. Asking the list instead (`x not in out`) works on small inputs and takes minutes on 200 000 distinct items. When an item can be in more than two states, add a second set.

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

## Sort, then sweep
id: py_sweep
minutes: 5
summary: Sort events, then make one pass that carries a little state.
concepts: sorting, sweep, defaultdict

```python
from collections import defaultdict


def peak(sessions):
    """Most sessions open at once; [start, end) is half-open."""
    events = []
    for start, end in sessions:
        events += [(start, 1), (end, -1)]
    now = best = 0
    for _, change in sorted(events):            # at equal times, -1 sorts before +1
        now += change
        best = max(best, now)
    return best


rooms = defaultdict(list)                       # a missing key becomes []
for room, start, end in [("a", 1, 5), ("b", 0, 9), ("a", 5, 8), ("a", 4, 6)]:
    rooms[room].append((start, end))
assert peak([(1, 3), (3, 5)]) == 1              # touching, never both open
print({room: peak(s) for room, s in rooms.items()})
```

The program prints `{'a': 2, 'b': 1}`.

After sorting, each step only needs the state left by the previous one: O(n log n) for the sort and O(n) for the pass, instead of comparing every pair. Decide what happens when one interval ends exactly where another starts, and test it.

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
Closures, dispatch tables, decorators and caches.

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

## Dispatch through a dict
id: py_dispatch
minutes: 5
summary: Map names to functions, and build functions from arguments.
concepts: dict of functions, closures, factories

```python
def longer_than(n):
    return lambda s: len(s) > n                 # remembers n


CHECKS = {"longer": longer_than, "starts": lambda p: lambda s: s.startswith(p)}


def build(spec):
    name, _, raw = spec.partition("=")
    if name not in CHECKS:
        raise ValueError(f"unknown check {name!r}")
    return CHECKS[name](int(raw) if raw.isdecimal() else raw)


checks = [build(s) for s in ["longer=3", "starts=ap"]]
words = ["api", "apply", "banana"]
kept = [w for w in words if all(check(w) for check in checks)]
name, *args = "clamp:0:9".split(":")
assert (name, args) == ("clamp", ["0", "9"])
print(kept)
```

The program prints `['apply']`.

The outer function runs once, while the configuration is parsed. The function it returns runs once per value. Errors in the configuration therefore show up before any data is processed, and a new check is one more dict entry.

`all` and `any` stop at the first value that decides the answer.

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

## Decorators with arguments
id: py_decorator_args
minutes: 6
summary: Three nested functions, functools.wraps, and re-raising the current exception.
concepts: decorators, functools.wraps, raise

```python
import functools


def fallback(value, on):                        # 1. takes the arguments
    def decorate(fn):                           # 2. takes the function
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):           # 3. replaces the function
            try:
                return fn(*args, **kwargs)
            except on:
                return value
        return wrapper
    return decorate


@fallback(-1, on=(ValueError, KeyError))
def port(config):
    """Read the port."""
    return int(config["port"])


assert port({"port": "80"}) == 80 and port({}) == -1 and port({"port": "x"}) == -1
try:
    port(None)                                  # TypeError is not listed
except TypeError as e:
    print(port.__name__, port.__doc__, type(e).__name__)
```

The program prints `port Read the port. TypeError`.

`@fallback(-1, on=...)` first calls `fallback`, then applies the function it returns to `port`. `except` accepts a tuple of classes; anything else passes through untouched.

Inside an `except` block, a bare `raise` re-raises the same exception with its traceback. `raise e` works too but adds a line to the traceback.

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

## Cache results
id: py_cache
minutes: 5
summary: functools.lru_cache, building your own cache key, and attributes on the wrapper.
concepts: memoization, lru_cache, cache keys

```python
import functools


@functools.lru_cache(maxsize=1024)
def country(ip):
    country.lookups = getattr(country, "lookups", 0) + 1
    return "NZ" if ip.startswith("10.") else "??"


assert [country("10.0.0.1"), country("10.0.0.1")] == ["NZ", "NZ"]
assert country.lookups == 1 and country.cache_info().hits == 1

MISSING = object()                              # a marker no caller can pass
cache = {"a": None}
assert cache.get("a", MISSING) is None          # cached, and the value is None
assert cache.get("b", MISSING) is MISSING       # not cached

args, kwargs = (1,), {"b": 2, "a": 3}
key = (args, tuple(sorted(kwargs.items())))
print(key)
```

The program prints `((1,), (('a', 3), ('b', 2)))`.

`lru_cache` keeps entries until they are evicted by newer ones; it has no notion of age. A hand-written key keeps positional and keyword arguments in separate parts, so `f(1, ("a", 3))` and `f(1, a=3)` stay different.

Functions are objects. A decorator can attach helpers to its wrapper, as `lru_cache` does with `cache_info` and `cache_clear`.

## Cache results for a while
id: ttl_cache
difficulty: medium
minutes: 25
concepts: decorators, caching, closures, time

A service caches lookups, but an entry may only be used for a limited time. Write `ttl_cache(seconds, clock)`, a decorator factory:

- A call returns the cached result if one was stored for the same arguments **less than** `seconds` ago. Otherwise it calls the function and stores the result.
- An entry's age counts from the moment the function **returned**. `clock()` gives the current time in seconds.
- Keyword order doesn't matter: `f(1, a=2, b=3)` and `f(1, b=3, a=2)` share an entry. `f(1, ("a", 2))` and `f(1, a=2)` don't.
- `None` is a result like any other and is cached. An exception propagates and is not cached.
- `f.cache_clear()` drops every entry. Keep the function's `__name__`.

Arguments are always hashable.

### Hints
- Keep a dict from key to `(stored_at, result)` in the closure.
- Read the clock twice: once to check the entry's age, once after the function returns.
- `wrapper.cache_clear = cache.clear` attaches the method.

### Starter
```python
def ttl_cache(seconds, clock):
    def decorate(fn):
        return fn
    return decorate
```

### Solution
```python
import functools


def ttl_cache(seconds, clock):
    def decorate(fn):
        cache = {}

        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            key = (args, frozenset(kwargs.items()))
            entry = cache.get(key)
            if entry is not None and clock() - entry[0] < seconds:
                return entry[1]
            result = fn(*args, **kwargs)
            cache[key] = (clock(), result)
            return result

        wrapper.cache_clear = cache.clear
        return wrapper
    return decorate
```

### Files
```python file=problem.py
from gymkit.spec import Problem


def model_ttl_cache(seconds, clock):
    def decorate(fn):
        cache = {}

        def wrapper(*args, **kwargs):
            key = (args, frozenset(kwargs.items()))
            if key in cache and clock() - cache[key][0] < seconds:
                return cache[key][1]
            result = fn(*args, **kwargs)
            cache[key] = (clock(), result)
            return result

        wrapper.cache_clear = cache.clear
        wrapper.__name__ = fn.__name__
        return wrapper
    return decorate


def drive(ttl_cache, seconds, ops):
    now, calls = [100], [0]

    def lookup(*args, **kwargs):
        calls[0] += 1
        if args[0] == "slow":
            now[0] += 5
        if args[0] == "bad":
            raise KeyError("bad")
        return None if args[0] == "none" else calls[0]

    fn = ttl_cache(seconds, lambda: now[0])(lookup)
    out = [fn.__name__]
    for op, *rest in ops:
        if op == "wait":
            now[0] += rest[0]
        elif op == "clear":
            fn.cache_clear()
        else:
            args = [tuple(a) if isinstance(a, list) else a for a in rest[0]]
            try:
                out.append([fn(*args, **dict(rest[1] if len(rest) > 1 else [])), calls[0]])
            except KeyError:
                out.append(["KeyError", calls[0]])
    return out


def reference(seconds, ops):
    return drive(model_ttl_cache, seconds, ops)


def call(module, args):
    return drive(module.ttl_cache, *args)


def cases():
    c = lambda *a: ["call", list(a)]
    kw = lambda a, *pairs: ["call", list(a), [list(p) for p in pairs]]
    rows = [
        (10, [c("a"), c("a"), c("b"), c("a")], "hit and miss"),
        (10, [c("a"), ["wait", 9], c("a"), ["wait", 1], c("a"), c("a")], "expires at exactly seconds"),
        (10, [c("slow"), ["wait", 9], c("slow"), ["wait", 1], c("slow")], "age counts from the return"),
        (10, [c("none"), c("none")], "None is cached"),
        (10, [c("bad"), c("bad")], "exceptions are not cached"),
        (10, [kw(["x"], ["a", 2], ["b", 3]), kw(["x"], ["b", 3], ["a", 2]), kw(["x"], ["a", 3], ["b", 2])], "keyword order"),
        (10, [c("x", ["a", 2]), kw(["x"], ["a", 2]), c("x", "a", 2)], "positional and keyword arguments differ"),
        (10, [c("a"), c("b"), ["clear"], c("a"), c("b")], "cache_clear"),
        (10, [c("a"), ["wait", 6], c("a"), ["wait", 6], c("a")], "a hit does not extend the entry"),
    ]
    return [{"seconds": s, "ops": o, "_name": n} for s, o, n in rows]


def build():
    return Problem(slug="ttl_cache", title="Cache results for a while", difficulty="medium",
                   summary="decorators, caching, closures, time", params=["seconds", "ops"],
                   reference=reference, functional_cases=cases, call=call)
```

### Editorial
The dict lives in the closure of `decorate`, so each decorated function has its own cache. A `frozenset` of the keyword items ignores order, and keeping it in a separate slot from `args` prevents `("a", 2)` as a positional argument from colliding with `a=2`.

Test for the entry, not for the result: `if cached_result:` recomputes every `None`, 0 and empty list. Storing the time from before the call makes a slow function's result partly expired when it arrives, or fully expired if the call took longer than `seconds`.

This cache never shrinks: expired entries stay until the same key is asked for again. A long-running service also needs a size limit, which the LRU cache lab adds.

# 5 · Classes and errors
Classes that keep an invariant, special methods, exceptions and context managers.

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

## Values that compare and sort
id: py_order_methods
minutes: 6
summary: Define equality, ordering and hashing through one key.
concepts: __eq__, __lt__, __hash__, total_ordering

```python
import functools


@functools.total_ordering                       # adds <=, > and >=
class Priority:
    LEVELS = ["low", "normal", "high"]

    def __init__(self, text):
        if text not in self.LEVELS:
            raise ValueError(text)
        self.text = text
        self._key = self.LEVELS.index(text)

    def __eq__(self, other):
        return isinstance(other, Priority) and self._key == other._key

    def __lt__(self, other):
        return self._key < other._key

    def __hash__(self):
        return hash(self._key)


a, b = Priority("high"), Priority("low")
assert b < a and a >= b and a != "high"
assert len({a, Priority("high")}) == 1
assert (1, True) > (1, False)                   # False sorts before True
print([p.text for p in sorted([a, b])])
```

The program prints `['low', 'high']`.

Work out one key in `__init__` and define everything through it, so the methods can't disagree. Defining `__eq__` alone sets `__hash__` to `None`, and the object can no longer go in a set. A boolean inside a tuple key is a compact way to put one group before another.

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

## Keep an invariant
id: py_ledger
minutes: 4
summary: Change related values together, and state what must always be true.
concepts: invariants, dict.pop, state

```python
def move(stock, orders):
    """stock: free units per shelf. Moves n units from one shelf to another."""
    total = sum(stock.values())
    refused = 0
    for src, dst, n in orders:
        if n > 0 and stock.get(src, 0) >= n and dst in stock:
            stock[src] -= n
            stock[dst] += n                     # the exact opposite change
        else:
            refused += 1                        # nothing was changed
        assert sum(stock.values()) == total
    return refused


shelves = {"a": 5, "b": 0}
refused = move(shelves, [("a", "b", 3), ("a", "b", 3), ("a", "x", 1)])
held = {"w1": 2}
assert held.pop("w1") == 2 and held == {}       # read and remove in one step
print(shelves, refused)
```

The program prints `{'a': 2, 'b': 3} 2`.

Check every condition before you change anything; then a refused order can't leave half an update behind. An invariant (`total` never changes) is worth writing as an `assert` while you develop: it fails at the order that broke it, not at the end.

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

## A window over time
id: py_time_window
minutes: 5
summary: Keep recent events in a deque and drop the old ones from the left.
concepts: deque, sliding window, amortized cost

```python
from collections import deque


class ErrorRate:
    def __init__(self, window):
        self.window = window
        self.events = deque()                   # (time, is_error), oldest first
        self.errors = 0

    def record(self, now, is_error):
        self.events.append((now, is_error))
        self.errors += is_error
        while self.events[0][0] <= now - self.window:
            self.errors -= self.events.popleft()[1]
        return self.errors / len(self.events)


rate = ErrorRate(window=10)
seen = [rate.record(t, bad) for t, bad in [(0, True), (5, False), (10, False), (16, True)]]
print(seen)
```

The program prints `[1.0, 0.5, 0.0, 0.5]`.

Every event enters the deque once and leaves once, so a million calls do a million removals in total, whatever the window holds. That is O(1) per call on average, even though one call may drop many events.

The time is a parameter. A test can then check the exact edge (`t = 10` with a window of 10 drops `t = 0`) without sleeping.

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

## Context managers that clean up
id: py_context
minutes: 6
summary: Undo work when the body of a with block raises, and let the exception continue.
concepts: contextmanager, try, finally, exceptions

```python
from contextlib import contextmanager

settings = {"debug": False}


@contextmanager
def override(**changes):
    before = dict(settings)
    settings.update(changes)
    try:
        yield settings                          # the body of the with block runs here
    finally:
        settings.clear()
        settings.update(before)


log = []


@contextmanager
def step(name):
    try:
        yield
    except Exception as e:                      # only when the body raised
        log.append(f"{name} failed: {e}")
        raise                                   # without this, the error disappears
    else:
        log.append(f"{name} ok")


with override(debug=True):
    assert settings["debug"]
try:
    with step("outer"), step("inner"):
        raise RuntimeError("disk full")
except RuntimeError:
    log.append(settings["debug"])
print(log)
```

The program prints `['inner failed: disk full', 'outer failed: disk full', False]`.

An exception in the body is raised again at the `yield`. `finally` runs in every case, `except` only on failure, `else` only on success. Blocks unwind from the inside out.

A generator that catches the exception and doesn't re-raise it swallows it: the program continues after the `with` as if nothing happened.

## Roll back a failed transaction
id: transaction
difficulty: hard
minutes: 35
concepts: context managers, undo log, exceptions

Write `class Store`, an in-memory key-value store whose changes can be rolled back:

- `get(key)` returns the value or `None`. `set(key, value)` stores it. `delete(key)` removes the key if present.
- `items()` returns all `(key, value)` pairs sorted by key.
- `with store.transaction():` groups changes. If the body raises, undo every change made in it and let the exception continue. If it finishes, keep the changes.
- Transactions nest. A failed inner transaction undoes only its own changes. A failed outer one also undoes inner transactions that had finished.
- `None` is a valid value: a key set to `None` is present in `items()`.

A store can hold 200 000 keys and run 20 000 small transactions, so copying the dict at the start of each one is too slow.

### Hints
- Before each change inside a transaction, append `(key, old_value)` to a list. Undo by walking that list backwards.
- A nested transaction can share the list: remember its length on entry and undo back to that length.
- Use a unique marker such as `MISSING = object()` for "the key did not exist".

### Starter
```python
class Store:
    def __init__(self):
        self.data = {}

    def get(self, key):
        return self.data.get(key)

    def set(self, key, value):
        self.data[key] = value

    def delete(self, key):
        self.data.pop(key, None)

    def items(self):
        return sorted(self.data.items())

    def transaction(self):
        raise NotImplementedError
```

### Solution
```python
from contextlib import contextmanager

MISSING = object()


class Store:
    def __init__(self):
        self.data = {}
        self.undo = []
        self.depth = 0

    def _remember(self, key):
        if self.depth:
            self.undo.append((key, self.data.get(key, MISSING)))

    def get(self, key):
        return self.data.get(key)

    def set(self, key, value):
        self._remember(key)
        self.data[key] = value

    def delete(self, key):
        self._remember(key)
        self.data.pop(key, None)

    def items(self):
        return sorted(self.data.items(), key=lambda kv: kv[0])

    @contextmanager
    def transaction(self):
        mark = len(self.undo)
        self.depth += 1
        try:
            yield self
        except BaseException:
            while len(self.undo) > mark:
                key, old = self.undo.pop()
                if old is MISSING:
                    self.data.pop(key, None)
                else:
                    self.data[key] = old
            raise
        finally:
            self.depth -= 1
            if not self.depth:
                self.undo.clear()
```

### Files
```python file=problem.py
import signal

from gymkit.spec import Problem


class Abort(Exception):
    pass


def _limited(fn, seconds=10):
    def stop(*_):
        raise TimeoutError(f"still running after {seconds} s: does each transaction copy the whole store?")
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


def _model(data, ops, seen):
    """Copy the dict per transaction: slow and obviously right."""
    for op, *a in ops:
        if op == "get":
            seen.append(data.get(a[0]))
        elif op == "set":
            data[a[0]] = a[1]
        elif op == "delete":
            data.pop(a[0], None)
        else:
            inner = dict(data)
            _model(inner, a[0], seen)
            if op == "commit":
                data.clear()
                data.update(inner)
            seen.append("raised" if op == "fail" else "ok")


def reference(keys, rounds, ops):
    data, seen = {f"k{i}": i for i in range(keys)}, []
    if rounds:
        for r in range(0, rounds, 2):           # odd rounds fail and change nothing
            data[f"k{r}"] = -r
    _model(data, ops, seen)
    items = sorted(data.items())
    return [seen, len(items), [list(kv) for kv in items[:50]]]


def _run(store, ops, seen):
    for op, *a in ops:
        if op == "get":
            seen.append(store.get(a[0]))
        elif op == "set":
            store.set(a[0], a[1])
        elif op == "delete":
            store.delete(a[0])
        else:
            try:
                with store.transaction():
                    _run(store, a[0], seen)
                    if op == "fail":
                        raise Abort
                seen.append("ok")
            except Abort:
                seen.append("raised")


def call(module, args):
    keys, rounds, ops = args

    def run():
        store, seen = module.Store(), []
        for i in range(keys):
            store.set(f"k{i}", i)
        for r in range(rounds):
            try:
                with store.transaction():
                    store.set(f"k{r}", -r)
                    if r % 2:
                        raise Abort
            except Abort:
                pass
        _run(store, ops, seen)
        items = list(store.items())
        return [seen, len(items), [list(kv) for kv in items[:50]]]

    return _limited(run)


def cases():
    s = lambda k, v: ["set", k, v]
    d = lambda k: ["delete", k]
    g = lambda k: ["get", k]
    rows = [
        ([s("a", 1), ["commit", [s("a", 2), s("b", 3)]], g("a")], "commit keeps changes"),
        ([s("a", 1), ["fail", [s("a", 2), s("b", 3), g("a")]], g("a"), g("b")], "failure undoes changes"),
        ([s("a", 1), ["fail", [s("a", 2), s("a", 3), d("a"), s("a", 4)]], g("a")], "one key changed four times"),
        ([s("a", 1), ["fail", [d("a"), d("zz")]], g("a")], "deleted key comes back"),
        ([["commit", [s("a", 1), ["fail", [s("a", 2), s("b", 2)]], g("a"), s("c", 3)]]], "inner failure only"),
        ([s("a", 0), ["fail", [s("a", 1), ["commit", [s("a", 2), s("b", 2)]], g("b")]], g("a"), g("b")], "outer failure undoes inner commit"),
        ([["fail", [["commit", [s("a", 1)]], ["fail", [s("b", 1)]], ["commit", [s("c", 1)]]]], g("a")], "three levels"),
        ([s("a", None), ["fail", [s("a", 1)]], ["fail", [d("a")]], g("a")], "None is a value"),
        ([["fail", [s("a", 1)]], s("a", 2), ["fail", [s("b", 1)]], g("a")], "writes between transactions stay"),
    ]
    return [{"keys": 0, "rounds": 0, "ops": o, "_name": n} for o, n in rows] + [
        {"keys": 200_000, "rounds": 20_000, "ops": [], "_name": "200k keys, 20k transactions"}]


def build():
    return Problem(slug="transaction", title="Roll back a failed transaction", difficulty="hard",
                   summary="context managers, undo log, exceptions", params=["keys", "rounds", "ops"],
                   reference=reference, functional_cases=cases, call=call)
```

### Editorial
Log the old value before every change and undo in reverse order. Reverse order matters when a key changes twice: the first logged value is the one from before the transaction, and it must be written last.

One shared list handles nesting. A transaction remembers where the list ended when it began. If it fails, it undoes back to that mark. If it succeeds, its entries stay, because the enclosing transaction may still fail. Only the outermost transaction clears the list. The cost of a transaction is the number of changes in it, not the size of the store.

`except BaseException` also covers `KeyboardInterrupt` and `asyncio.CancelledError`, which don't inherit from `Exception`. SQLite's rollback journal uses the same idea: it saves the old pages before it changes them.

# 6 · Types and pattern matching
Type hints, protocols, match, dataclass schemas and descriptors.

## Type hints, protocols and generics
id: py_types
minutes: 8
summary: Annotate functions and data, describe behavior with a Protocol and read annotations at run time.
concepts: type hints, Protocol, TypeVar, Optional, Literal

```python
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from typing import Literal, Protocol, TypeVar, get_type_hints

T = TypeVar("T")
Level = Literal["info", "error"]                # only these two strings


class Sink(Protocol):                           # anything with this method fits
    def write(self, text: str) -> int: ...


@dataclass
class Event:
    name: str
    size: int = 0
    user: str | None = None                     # a string or None


class Memory:                                   # a Sink without inheriting from it
    def __init__(self) -> None:
        self.lines: list[str] = []

    def write(self, text: str) -> int:
        self.lines.append(text)
        return len(text)


def emit(event: Event, out: Sink, level: Level = "info") -> int:
    return out.write(f"{level} {event.name}")


def first(items: Iterable[T], test: Callable[[T], bool]) -> T | None:
    return next((x for x in items if test(x)), None)


out = Memory()
emit(Event("start"), out)
emit(Event(name=123), out)                      # wrong type, and Python runs it anyway
assert first([1, 5, 8], lambda n: n > 4) == 5
print(out.lines, get_type_hints(Event)["size"])
```

The program prints `['info start', 'info 123'] <class 'int'>`.

Python stores annotations and ignores them. A checker reads them before the program runs:

```sh
python -m pip install mypy
mypy events.py      # Argument "name" to "Event" has incompatible type "int"; expected "str"
```

- `T | None` forces callers to handle the missing case; the checker reports `first(...).bit_length()` until you test for `None`.
- A `Protocol` names the methods a function needs. Any class that has them fits, including test fakes.
- `TypeVar` ties the result to the argument: `first` over `list[int]` returns `int | None`.
- `Any` switches checking off for a value. Convert data from outside (JSON, environment variables) into typed objects at the edge, and use real types inside.

## Match on the shape of data
id: py_match
minutes: 7
summary: match takes nested dicts, lists and objects apart, with guards and a default.
concepts: match, patterns, guards

```python
def describe(shape):
    match shape:
        case {"kind": "circle", "r": int(r) | float(r)} if r > 0:
            return f"circle {r}"
        case {"kind": "path", "points": []}:
            return "empty path"
        case {"kind": "path", "points": [[x, y], *rest]}:
            return f"path from {x},{y} with {len(rest)} more"
        case {"kind": "text" | "label", "body": str(body), "style": {"bold": True}}:
            return f"bold {body}"
        case _:
            return "unknown"


shapes = [
    {"kind": "circle", "r": 2, "color": "red"},      # extra keys are allowed
    {"kind": "circle", "r": -1},
    {"kind": "path", "points": [[0, 1], [2, 3]]},
    {"kind": "label", "body": "hi", "style": {"bold": True}},
]
print([describe(s) for s in shapes])
```

The program prints `['circle 2', 'unknown', 'path from 0,1 with 1 more', 'bold hi']`.

| Pattern | Matches |
|---|---|
| `{"kind": "path", "points": p}` | a dict that has at least these keys |
| `[first, *rest]` | a list or tuple with one or more items |
| `[]`, `{}` | an empty sequence; **any** dict |
| `str(body)` | a `str`, bound to `body` |
| `"text" \| "label"` | either value |
| `Point(x=0, y=y)` | an instance whose attributes match |

Cases are tried from top to bottom. A bare name such as `case r:` matches everything and binds it, so it can't compare with a variable; use a guard for that. `int(n)` also matches `True`, because `bool` is a subclass of `int`.

## Decode webhook events
id: match_events
difficulty: medium
minutes: 20
concepts: match, patterns, validation

A bot receives webhook payloads, already parsed from JSON, and turns each into a command. `solve(events)` returns one list per event:

| Event | Command |
|---|---|
| `type` is `"push"`, `repo` a string, `commits` a non-empty list of dicts, and the last commit's `id` is a string | `["build", repo, id of the last commit]` |
| the same with an empty `commits` list | `["skip", repo]` |
| `type` is `"deploy"`, `env` is `"prod"` or `"staging"`, `version` a string | `["deploy", env, version, who]` |
| `type` is `"alert"`, `level` an integer of 3 or more, `tags` a non-empty list | `["page", first tag]` |
| `type` is `"alert"`, any other integer `level` | `["log", level]` |
| anything else | `["invalid"]` |

- `who` is the string at `by.name`, or `"unknown"` if `by` or its name is missing or not a string.
- `True` and `False` are not integers here.
- Extra keys never matter. Events may be any JSON value, including lists and numbers.

### Hints
- Put the specific case before the general one, for example `[]` before a list with items.
- `[*_, {"id": str(last)}]` matches a list by its last item.
- Handle `bool` first with a guard, or write `int(level)` with `if not isinstance(level, bool)`.

### Starter
```python
def solve(events):
    return [decode(e) for e in events]


def decode(event):
    match event:
        case _:
            return ["invalid"]
```

### Solution
```python
def solve(events):
    return [decode(e) for e in events]


def decode(event):
    match event:
        case {"type": "push", "repo": str(repo), "commits": []}:
            return ["skip", repo]
        case {"type": "push", "repo": str(repo), "commits": [*_, {"id": str(last)}]}:
            return ["build", repo, last]
        case {"type": "deploy", "env": "prod" | "staging" as env, "version": str(version)}:
            match event.get("by"):
                case {"name": str(who)}:
                    return ["deploy", env, version, who]
                case _:
                    return ["deploy", env, version, "unknown"]
        case {"type": "alert", "level": bool()}:
            return ["invalid"]
        case {"type": "alert", "level": int(level), "tags": [first, *_]} if level >= 3:
            return ["page", first]
        case {"type": "alert", "level": int(level)}:
            return ["log", level]
        case _:
            return ["invalid"]
```

### Tests
```python
solve([{"type": "push", "repo": "api", "commits": [{"id": "a1"}, {"id": "b2", "msg": "fix"}]}]) == [["build", "api", "b2"]]
solve([{"type": "push", "repo": "api", "commits": []}]) == [["skip", "api"]]
solve([{"type": "push", "repo": "api", "commits": [{"id": 7}]}, {"type": "push", "commits": []}, {"type": "push", "repo": "api", "commits": "a1"}]) == [["invalid"], ["invalid"], ["invalid"]]
solve([{"type": "deploy", "env": "prod", "version": "1.2", "by": {"name": "ann", "id": 3}}]) == [["deploy", "prod", "1.2", "ann"]]
solve([{"type": "deploy", "env": "staging", "version": "1.2"}, {"type": "deploy", "env": "prod", "version": "2", "by": None}, {"type": "deploy", "env": "prod", "version": "2", "by": {"name": 5}}]) == [["deploy", "staging", "1.2", "unknown"], ["deploy", "prod", "2", "unknown"], ["deploy", "prod", "2", "unknown"]]
solve([{"type": "deploy", "env": "dev", "version": "1"}, {"type": "deploy", "env": "prod", "version": 2}]) == [["invalid"], ["invalid"]]
solve([{"type": "alert", "level": 3, "tags": ["db", "disk"]}, {"type": "alert", "level": 2, "tags": ["db"]}]) == [["page", "db"], ["log", 2]]
solve([{"type": "alert", "level": 5, "tags": []}, {"type": "alert", "level": 5}]) == [["log", 5], ["log", 5]]
solve([{"type": "alert", "level": True}, {"type": "alert", "level": "5"}, {"type": "alert", "level": 4.5}]) == [["invalid"], ["invalid"], ["invalid"]]
solve([[], 3, None, "push", {}, {"type": "other"}]) == [["invalid"], ["invalid"], ["invalid"], ["invalid"], ["invalid"], ["invalid"]]
solve([]) == []
```

### Editorial
Each pattern checks keys, types and lengths and takes the values out in the same line. The `if` version needs `isinstance` and `in` before every index, and forgetting one turns a malformed event into a `KeyError`.

Order matters twice: the paging alert goes before the general one, and `bool()` goes before both. An optional part (`by`) is easier as a second, inner `match` than as two copies of the outer case.

## Read a dataclass's fields
id: py_fields
minutes: 7
summary: Walk the fields, defaults and resolved types of a dataclass at run time.
concepts: dataclasses.fields, get_type_hints, get_origin, get_args

```python
import dataclasses
from dataclasses import MISSING, dataclass, field
from typing import get_args, get_origin, get_type_hints


@dataclass
class Job:
    name: str
    retries: int = 3
    tags: list[str] = field(default_factory=list)
    owner: str | None = None


hints = get_type_hints(Job)
required = [f.name for f in dataclasses.fields(Job)
            if f.default is MISSING and f.default_factory is MISSING]
assert required == ["name"]

assert get_origin(hints["tags"]) is list and get_args(hints["tags"]) == (str,)
assert type(None) in get_args(hints["owner"])
assert get_origin(hints["retries"]) is None     # a plain class
assert dataclasses.is_dataclass(Job) and not dataclasses.is_dataclass(int)

job = Job(**{"name": "sync", "retries": 1})     # ** turns a dict into keyword arguments
print(dataclasses.asdict(job), required)
```

The program prints `{'name': 'sync', 'retries': 1, 'tags': [], 'owner': None} ['name']`.

Libraries such as pydantic and Typer build on this: the class definition is also the schema. `get_origin` and `get_args` take a type like `list[str]` apart into `list` and `(str,)`. `MISSING` marks "no default", since `None` is a perfectly good default.

## Load a config into dataclasses
id: load_config
difficulty: hard
minutes: 45
concepts: dataclasses, type hints, recursion, validation

A service declares its configuration as dataclasses and loads it from parsed JSON. Write `load(cls, data)`, which returns an instance of the dataclass `cls` or raises `ConfigError` with **every** problem it found.

Field types are `int`, `float`, `str`, `bool`, another dataclass, `list[T]` and `T | None`, nested in any way.

- Types are strict: `"80"` is not an `int` and `True` is not an `int` or a `float`. An integer is accepted for `float` and converted.
- A field missing from `data` uses its default. Without a default it is an error.
- A key that isn't a field is an error.
- `ConfigError(errors)` keeps `errors`, a sorted list of strings `path: problem`. Paths start at `config`: `config.servers[1].port`.
- The problems are `missing`, `unknown key` and `expected X`, where `X` is `int`, `float`, `str`, `bool`, `list`, or `object` for a dataclass. For `T | None`, report what `T` expects.

```python
@dataclass
class Server:
    host: str
    port: int = 80

load(Server, {"port": "x", "prot": 1})
# ConfigError: ["config.host: missing", "config.port: expected int", "config.prot: unknown key"]
```

### Hints
- Write a recursive `convert(tp, value, path, errors)` that appends problems to `errors` and returns the converted value. Raise once, at the end.
- Check in this order: union with `None`, `list[...]`, dataclass, then the plain types.
- `type(value) is int` is false for `True`; `isinstance(value, int)` is true.
- Only construct a dataclass when its part added no errors: a missing field would raise `TypeError`.

### Starter
```python
import dataclasses
from typing import get_args, get_origin, get_type_hints


class ConfigError(Exception):
    def __init__(self, errors):
        super().__init__("; ".join(errors))
        self.errors = errors


def load(cls, data):
    return cls(**data)
```

### Solution
```python
import dataclasses
from dataclasses import MISSING
from typing import get_args, get_origin, get_type_hints


class ConfigError(Exception):
    def __init__(self, errors):
        super().__init__("; ".join(errors))
        self.errors = errors


def convert(tp, value, path, errors):
    if type(None) in get_args(tp):
        if value is None:
            return None
        [tp] = [a for a in get_args(tp) if a is not type(None)]
    if get_origin(tp) is list:
        if not isinstance(value, list):
            errors.append(f"{path}: expected list")
            return None
        [item] = get_args(tp)
        return [convert(item, v, f"{path}[{i}]", errors) for i, v in enumerate(value)]
    if dataclasses.is_dataclass(tp):
        return build(tp, value, path, errors)
    if tp is float and type(value) is int:
        return float(value)
    if type(value) is not tp:
        errors.append(f"{path}: expected {tp.__name__}")
    return value


def build(cls, data, path, errors):
    if not isinstance(data, dict):
        errors.append(f"{path}: expected object")
        return None
    before = len(errors)
    hints = get_type_hints(cls)
    values = {}
    for f in dataclasses.fields(cls):
        if f.name in data:
            values[f.name] = convert(hints[f.name], data[f.name], f"{path}.{f.name}", errors)
        elif f.default is MISSING and f.default_factory is MISSING:
            errors.append(f"{path}.{f.name}: missing")
    errors += [f"{path}.{key}: unknown key" for key in data if key not in hints]
    return cls(**values) if len(errors) == before else None


def load(cls, data):
    errors = []
    result = build(cls, data, "config", errors)
    if errors:
        raise ConfigError(sorted(errors))
    return result
```

### Files
```python file=problem.py
import dataclasses
from dataclasses import dataclass, field

from gymkit.spec import Problem


@dataclass
class Limits:
    cpu: float
    memory_mb: int = 512


@dataclass
class Server:
    host: str
    port: int = 80
    tags: list[str] = field(default_factory=list)
    limits: Limits | None = None


@dataclass
class App:
    name: str
    servers: list[Server]
    debug: bool = False
    owner: str | None = None
    matrix: list[list[int]] = field(default_factory=list)


CLASSES = {"Limits": Limits, "Server": Server, "App": App}
S = {"host": "a"}

# (class, data, expected errors). An empty list means that the data loads.
ROWS = [
    ("App", {"name": "api", "servers": [{"host": "a", "port": 8080, "tags": ["x"], "limits": {"cpu": 2}}, S],
             "debug": True, "owner": None, "matrix": [[1, 2], []]}, []),
    ("App", {"name": "api", "servers": []}, []),
    ("Server", {"port": "x", "prot": 1},
     ["config.host: missing", "config.port: expected int", "config.prot: unknown key"]),
    ("App", {"name": "api", "servers": [S, {"host": 5, "limits": {"cpu": "2", "disk": 1}}]},
     ["config.servers[1].host: expected str", "config.servers[1].limits.cpu: expected float",
      "config.servers[1].limits.disk: unknown key"]),
    ("Server", {"limits": 4, "zone": 1, "host": 5, "port": "x", "id": 7},
     ["config.host: expected str", "config.id: unknown key", "config.limits: expected object",
      "config.port: expected int", "config.zone: unknown key"]),
    ("Server", {"host": "a", "port": True}, ["config.port: expected int"]),
    ("Limits", {"cpu": True}, ["config.cpu: expected float"]),
    ("Limits", {"cpu": 1.5, "memory_mb": 2.0}, ["config.memory_mb: expected int"]),
    ("Limits", {"cpu": None}, ["config.cpu: expected float"]),
    ("App", {"name": "api", "servers": S}, ["config.servers: expected list"]),
    ("App", {"name": "api", "servers": [None, "a"]},
     ["config.servers[0]: expected object", "config.servers[1]: expected object"]),
    ("App", {"name": "api", "servers": [], "matrix": [[1, "2"], 3]},
     ["config.matrix[0][1]: expected int", "config.matrix[1]: expected list"]),
    ("App", {"name": "api", "servers": [], "owner": 3, "debug": 1},
     ["config.debug: expected bool", "config.owner: expected str"]),
    ("Server", {"host": "a", "limits": 4}, ["config.limits: expected object"]),
    ("App", [], ["config: expected object"]),
    ("Server", {"host": "a", "tags": []}, []),
]


def _typed(cls, data):
    """Build an instance from data that is known to be valid."""
    if cls is Limits:
        return Limits(**{**data, "cpu": float(data["cpu"])})
    if cls is Server:
        limits = data.get("limits")
        return Server(**{**data, "limits": limits and _typed(Limits, limits)})
    return App(**{**data, "servers": [_typed(Server, s) for s in data["servers"]]})


def reference(cls, data):
    [errors] = [e for c, d, e in ROWS if c == cls and repr(d) == repr(data)]
    return ["error", errors] if errors else ["ok", repr(_typed(CLASSES[cls], data))]


def call(module, args):
    cls, data = args
    try:
        return ["ok", repr(module.load(CLASSES[cls], data))]
    except module.ConfigError as e:
        return ["error", list(e.errors)]


def cases():
    return [{"cls": c, "data": d} for c, d, _ in ROWS]


def build():
    return Problem(slug="load_config", title="Load a config into dataclasses", difficulty="hard",
                   summary="dataclasses, type hints, recursion, validation", params=["cls", "data"],
                   reference=reference, functional_cases=cases, call=call)
```

### Editorial
`convert` handles one value of one type and calls itself for the parts. The path travels down as an argument, so every message can name its exact location without the caller adding context.

Collecting errors in a list and raising once is worth the small extra care: a user fixes five typos in one go instead of five restarts. `build` compares the length of `errors` before and after to decide whether the object can be constructed.

`type(value) is not tp` is stricter than `isinstance` on purpose, since `isinstance(True, int)` holds. This is the core of what pydantic and `msgspec` do; they add coercion rules, custom validators and compiled code.

## Descriptors
id: py_descriptors
minutes: 7
summary: How attribute access works, and how an object can take control of a named attribute.
concepts: descriptors, __set_name__, __get__, __set__, property

```python
class Logged:
    def __set_name__(self, owner, name):        # called once, when the class is created
        self.name = name

    def __get__(self, obj, owner=None):
        if obj is None:                         # read through the class: Account.balance
            return self
        return obj.__dict__[self.name]

    def __set__(self, obj, value):
        log.append(f"{self.name}={value}")
        obj.__dict__[self.name] = value         # stored on the instance


log = []


class Account:
    balance = Logged()
    limit = Logged()

    def __init__(self, balance):
        self.balance = balance                  # calls Logged.__set__


a, b = Account(5), Account(9)
a.balance += 1
assert (a.balance, b.balance) == (6, 9)
assert isinstance(Account.balance, Logged)
print(log)
```

The program prints `['balance=5', 'balance=9', 'balance=6']`.

When you write `a.balance = 6`, Python looks for `balance` on the class first. If it finds an object with `__set__`, that method runs instead of a plain assignment. `property` is a ready-made descriptor for one attribute; a class like `Logged` puts the same rule on many.

There is one descriptor object per class attribute, shared by all instances. Keep each instance's value in the instance's `__dict__`, not on the descriptor.

## Validate attributes with a descriptor
id: bounded_field
difficulty: medium
minutes: 20
concepts: descriptors, validation, exceptions

Write a descriptor class `Bounded(lo, hi)` for integer settings:

```python
class Limits:
    cpu = Bounded(1, 64)
    memory = Bounded(128, 4096)
```

- Assigning an integer from `lo` to `hi` inclusive stores it on that instance.
- Assigning anything that is not an integer raises `TypeError`. `True` and `2.0` are not integers here.
- An integer out of range raises `ValueError`.
- A failed assignment leaves the old value in place.
- Reading an attribute that was never set raises `AttributeError`. Reading it through the class (`Limits.cpu`) returns the descriptor.
- Every message contains the attribute's name.

### Hints
- `__set_name__(self, owner, name)` tells the descriptor its attribute name.
- Store the value in `obj.__dict__[self.name]`, after both checks.
- In `__get__`, turn a missing key into an `AttributeError`; `hasattr` depends on it.

### Starter
```python
class Bounded:
    def __init__(self, lo, hi):
        self.lo = lo
        self.hi = hi
```

### Solution
```python
class Bounded:
    def __init__(self, lo, hi):
        self.lo = lo
        self.hi = hi

    def __set_name__(self, owner, name):
        self.name = name

    def __get__(self, obj, owner=None):
        if obj is None:
            return self
        try:
            return obj.__dict__[self.name]
        except KeyError:
            raise AttributeError(f"{self.name} is not set") from None

    def __set__(self, obj, value):
        if type(value) is not int:
            raise TypeError(f"{self.name} must be an integer, got {value!r}")
        if not self.lo <= value <= self.hi:
            raise ValueError(f"{self.name} must be from {self.lo} to {self.hi}, got {value}")
        obj.__dict__[self.name] = value
```

### Files
```python file=problem.py
from gymkit.spec import Problem

BOUNDS = {"cpu": (1, 64), "memory": (128, 4096)}


def reference(ops):
    values, out = {}, []
    for op, who, name, *value in ops:
        lo, hi = BOUNDS[name]
        if op == "get":
            out.append(values.get((who, name), ["AttributeError", True]))
        elif op == "class":
            out.append("descriptor")
        elif type(value[0]) is not int:
            out.append(["TypeError", True])
        elif not lo <= value[0] <= hi:
            out.append(["ValueError", True])
        else:
            values[who, name] = value[0]
            out.append("stored")
    return out


def call(module, args):
    (ops,) = args

    class Limits:
        cpu = module.Bounded(*BOUNDS["cpu"])
        memory = module.Bounded(*BOUNDS["memory"])

    things, out = {}, []
    for op, who, name, *value in ops:
        obj = things.setdefault(who, Limits())
        try:
            if op == "get":
                out.append(getattr(obj, name))
            elif op == "class":
                out.append("descriptor" if isinstance(getattr(Limits, name), module.Bounded) else "something else")
            else:
                setattr(obj, name, value[0])
                out.append("stored")
        except (AttributeError, TypeError, ValueError) as e:
            out.append([type(e).__name__, name in str(e)])
    return out


def cases():
    put = lambda who, name, v: ["set", who, name, v]
    get = lambda who, name: ["get", who, name]
    rows = [
        ([put("a", "cpu", 8), get("a", "cpu")], "store and read"),
        ([put("a", "cpu", 1), put("a", "cpu", 64), put("a", "cpu", 0), put("a", "cpu", 65), get("a", "cpu")], "limits are inclusive"),
        ([put("a", "cpu", 8), put("b", "cpu", 9), get("a", "cpu"), get("b", "cpu"), get("c", "cpu")], "instances don't share"),
        ([put("a", "cpu", 8), put("a", "memory", 256), get("a", "cpu"), get("a", "memory")], "fields don't share"),
        ([put("a", "cpu", True), put("a", "cpu", 2.0), put("a", "cpu", "8"), put("a", "cpu", None), get("a", "cpu")], "wrong types"),
        ([put("a", "memory", 512), put("a", "memory", 5), put("a", "memory", "x"), get("a", "memory")], "a failure keeps the old value"),
        ([["class", "a", "cpu"], get("a", "memory")], "class access and unset value"),
    ]
    return [{"ops": o, "_name": n} for o, n in rows]


def build():
    return Problem(slug="bounded_field", title="Validate attributes with a descriptor", difficulty="medium",
                   summary="descriptors, validation, exceptions", params=["ops"], reference=reference,
                   functional_cases=cases, call=call)
```

### Editorial
The descriptor is created once, when the class body runs. `self.value = value` inside `__set__` would therefore make every instance share one number, which passes any test that uses a single object. `obj.__dict__` belongs to the instance.

`type(value) is not int` rejects `True`, which `isinstance(value, int)` accepts. Raising `AttributeError` for an unset value keeps `hasattr` and `getattr(obj, name, default)` working. ORMs and form libraries use the same three methods for their column and field objects.

# 7 · Iterators and generators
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

## Yield groups of items
id: py_yield
minutes: 4
summary: A generator that collects items and yields a list when a group is complete.
concepts: generators, yield, grouping

```python
def paragraphs(lines):
    block = []
    for line in lines:
        if line:
            block.append(line)
        elif block:                             # a blank line ends a block
            yield block
            block = []                          # a new list, not block.clear()
    if block:                                   # the text may not end with a blank line
        yield block


text = ["a", "b", "", "", "c"]
assert list(paragraphs([])) == []
blocks = paragraphs(text)
assert next(blocks) == ["a", "b"]               # runs up to the first yield
print(next(blocks), next(blocks, "done"))
```

The program prints `['c'] done`.

The function's variables survive between `next` calls, so `block` can fill up slowly. The code after the loop handles the last, unfinished group, which is the part that's easy to forget.

The caller receives the list itself. Clearing it after `yield` would empty the block the caller just stored.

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

## Stop reading early
id: py_lazy
minutes: 5
summary: Chain generator expressions and take a few items without consuming the source.
concepts: laziness, generator expressions, islice, next

```python
from itertools import islice, takewhile

reads = []


def sensor():
    for value in [3, 8, 1, 9, 7, 2]:
        reads.append(value)
        yield value


high = (v for v in sensor() if v > 5)           # nothing has run yet
assert reads == []
assert next(high) == 8 and reads == [3, 8]      # read until the first match

assert list(islice(high, 1)) == [9]
assert reads == [3, 8, 1, 9]                    # 7 and 2 were never read
assert any(v > 5 for v in sensor())             # any stops at the first True

print(list(takewhile(lambda v: v != 1, sensor())), len(reads))
```

The program prints `[3, 8] 9`.

Each stage asks the previous one for a single item when it needs one. `sorted`, `list`, `sum` and `max` need everything and read to the end; `next`, `any`, `all`, `islice` and `takewhile` can stop.

`takewhile` reads one item too many: it has to see the 1 to know it should stop, and that item is lost to whoever reads next.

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

## Merge with a heap of heads
id: merge_trace
minutes: 6
summary: Keep one entry per source in a heap; pop the smallest and refill from the same source.
concepts: heapq, k-way merge, tie-breaking

Three sorted lists of numbers become one, without joining and sorting them.

```python
import heapq


def merge(lists):
    heads = [(xs[0], i, 0) for i, xs in enumerate(lists) if xs]   # (value, list, position)
    heapq.heapify(heads)
    out, sizes = [], []
    while heads:
        value, i, j = heapq.heappop(heads)
        out.append(value)
        if j + 1 < len(lists[i]):
            heapq.heappush(heads, (lists[i][j + 1], i, j + 1))    # refill from the same list
        sizes.append(len(heads))
    return out, sizes


assert merge([[], []]) == ([], [])
print(merge([[1, 4, 9], [1, 2], [7]]))
```

The program prints `([1, 1, 2, 4, 7, 9], [3, 3, 2, 2, 1, 0])`.

The heap never holds more than one entry per list, so each step costs O(log k) for `k` lists, however long they are. To take only the first few results, stop the loop: most of the input is never read.

Heap entries are tuples, compared left to right. The list index breaks ties between equal values and keeps the comparison from reaching a payload. Two dicts in the third position would raise `TypeError` on the first tie.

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

# 8 · The standard library toolbox
`collections`, `bisect`, `itertools` and `decimal` replace most hand-written helpers.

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

## Count with Counter
id: py_counter
minutes: 4
summary: Count, combine and rank with collections.Counter.
concepts: Counter, most_common, tie-breaking

```python
from collections import Counter

monday = Counter(["GET", "PUT", "GET"])
tuesday = Counter(GET=1, DELETE=2)
week = monday + tuesday
assert week["GET"] == 3 and week["PATCH"] == 0  # a missing key counts 0 and isn't added
assert week.total() == 6

assert Counter("zzaab").most_common(2) == [("z", 2), ("a", 2)]   # ties: first seen first
by_name = sorted(week.items(), key=lambda kv: (-kv[1], kv[0]))
print(by_name, monday - tuesday)
```

The program prints `[('GET', 3), ('DELETE', 2), ('PUT', 1)] Counter({'GET': 1, 'PUT': 1})`.

A `Counter` is a dict whose missing keys read as 0. `+` adds counts and `-` keeps only the positive ones.

`most_common(k)` uses a heap, so it's cheap for a small `k`. It breaks ties by first appearance. When the output must not depend on input order, sort with your own key.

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

## Find a bucket with bisect
id: py_bisect
minutes: 5
summary: Binary search in a sorted list, and which side a value on the boundary falls.
concepts: bisect, accumulate, boundaries

```python
from bisect import bisect_left, bisect_right
from itertools import accumulate

LIMITS = [50, 70, 90]                           # sorted
GRADES = ["fail", "pass", "merit", "top"]


def grade(score):
    return GRADES[bisect_right(LIMITS, score)]  # 70 belongs to the upper group


assert [grade(s) for s in (49, 50, 70, 100)] == ["fail", "pass", "merit", "top"]
assert bisect_left(LIMITS, 70) == 1 and bisect_right(LIMITS, 70) == 2

per_day = [3, 0, 4]
print(list(accumulate(per_day)), grade(89.5))
```

The program prints `[3, 3, 7] merit`.

Both functions return an insertion index from 0 to `len(list)`. `bisect_left(xs, x)` is the number of items `< x`; `bisect_right` is the number `<= x`. They only differ when `x` is in the list, so the test that matters uses a value equal to a limit.

Each search takes O(log n) steps. The list must be sorted; `bisect` doesn't check.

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

## Group sorted rows
id: py_groupby
minutes: 5
summary: Sort, then walk consecutive groups with itertools.groupby and neighbors with pairwise.
concepts: groupby, pairwise, sorting

```python
from itertools import groupby, pairwise
from operator import itemgetter

readings = [("b", 5), ("a", 3), ("a", 9), ("a", 4)]

jumps = {}
for device, rows in groupby(sorted(readings), key=itemgetter(0)):
    values = [v for _, v in rows]               # read the group before moving on
    jumps[device] = max((b - a for a, b in pairwise(values)), default=0)

unsorted_keys = [k for k, _ in groupby(readings, key=itemgetter(0))]
assert unsorted_keys == ["b", "a"]
assert [k for k, _ in groupby("aba")] == ["a", "b", "a"]   # consecutive runs only
print(jumps)
```

The program prints `{'a': 5, 'b': 0}`.

`groupby` starts a new group whenever the key changes, so sort by that key first. Its groups share the underlying iterator: once the loop moves to the next key, the previous group is empty.

`max` of an empty sequence raises `ValueError`; `default=0` covers devices with a single reading.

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

## Divide without losing a unit
id: py_decimal
minutes: 5
summary: Decimal for reading amounts, integers and divmod for sharing them.
concepts: Decimal, divmod, rounding

```python
from decimal import Decimal

assert 0.1 * 3 != 0.3 and Decimal("0.1") * 3 == Decimal("0.3")
assert int(19.99 * 100) == 1998                 # the float is 1998.9999...
assert int(Decimal("19.99") * 100) == 1999


def seats(total, votes):
    """Give out whole seats in proportion to votes, rounding down."""
    parts = [divmod(total * v, sum(votes)) for v in votes]
    given = [whole for whole, _ in parts]
    return given, [rest for _, rest in parts], total - sum(given)


print(seats(10, [6, 5, 2]))
```

The program prints `([4, 3, 1], [8, 11, 7], 2)`.

`divmod(a, b)` returns the quotient and the remainder as exact integers. Rounding every share down hands out at most the total, and the third value says how many units are still missing. The remainders show who lost most by rounding.

Build a `Decimal` from a string. `Decimal(0.1)` copies the float's error.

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

## Percentiles with integers
id: py_percentile
minutes: 4
summary: Nearest-rank percentiles and a ceiling division that never touches floats.
concepts: percentiles, ceiling division, statistics

```python
import math
import statistics


def ceil_div(a, b):
    return (a + b - 1) // b


def median_low(xs):
    return sorted(xs)[ceil_div(len(xs), 2) - 1] # rank is 1-based, the index 0-based


assert ceil_div(10, 5) == 2 and ceil_div(11, 5) == 3
assert math.ceil(0.07 * 100) == 8               # 0.07 * 100 is 7.000000000000001
xs = [40, 10, 30, 20]
assert median_low(xs) == statistics.median_low(xs) == 20
print(statistics.median(xs), statistics.mean([1, 2, 300]))
```

The program prints `25.0 101`.

A rank computed through a float is off by one for some inputs. Integer ceiling division is exact at any size.

Report latency with percentiles, not the mean: one 300 ms request among three pulls the mean to 101 ms, a value no request had.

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

# 9 · Data structures and algorithms
Queues, heaps, sorted lists, ordered dicts, graphs and tables, and the algorithms they make fast.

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

## A deque of candidates
id: py_monotonic
minutes: 6
summary: Drop values that can never be the answer, and the rest stays in order.
concepts: monotonic stack, amortized cost

```python
def next_warmer(temps):
    """For each day, how many days until a warmer one (0 if none)."""
    wait = [0] * len(temps)
    open_days = []                              # indices still waiting; temps fall from left to right
    for i, t in enumerate(temps):
        while open_days and temps[open_days[-1]] < t:
            day = open_days.pop()               # t answers this day, so it leaves for good
            wait[day] = i - day
        open_days.append(i)
    return wait


assert next_warmer([]) == [] and next_warmer([3, 3]) == [0, 0]
print(next_warmer([20, 18, 17, 21, 19]))
```

The program prints `[3, 2, 1, 0, 0]`.

Each index is appended once and popped at most once, so the nested loops do O(n) work in total. Comparing each day with all later days is O(n²).

The same idea answers sliding-window questions. Keep indices, not values, so you can also tell when the front has left the window; a `deque` pops from both ends in O(1).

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

## Many queries on sorted data
id: py_sorted_queries
minutes: 4
summary: Pay for one sort, then answer each question with two binary searches.
concepts: sorting, bisect, preprocessing

```python
from bisect import bisect_left, bisect_right

prices = sorted([19, 5, 12, 12, 30])            # once, before the queries


def cheaper_than(limit):
    return bisect_left(prices, limit)


def nearest(target):
    i = bisect_left(prices, target)
    return min(prices[max(0, i - 1):i + 1], key=lambda p: abs(p - target))


assert cheaper_than(12) == 1 and bisect_right(prices, 12) == 3
assert nearest(1) == 5 and nearest(99) == 30
print(cheaper_than(20), nearest(14))
```

The program prints `4 12`.

With n values and q queries, scanning costs n·q steps. Sorting first costs n log n once and log n per query. At 200 000 of each that is 40 billion steps against about 10 million.

Half-open ranges subtract cleanly: the count in `[lo, hi)` is the number below `hi` minus the number below `lo`.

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

## Order by last use
id: py_ordered_dict
minutes: 4
summary: Move keys to the end and evict from the front with OrderedDict.
concepts: OrderedDict, move_to_end, popitem

```python
from collections import OrderedDict

recent = OrderedDict()


def open_file(name, keep=3):
    recent[name] = recent.get(name, 0) + 1
    recent.move_to_end(name)                    # assignment alone keeps the old position
    while len(recent) > keep:
        recent.popitem(last=False)              # drop the one unused for longest


for name in ["a", "b", "c", "a", "d"]:
    open_file(name)
print(dict(recent))
```

The program prints `{'c': 1, 'a': 2, 'd': 1}`.

A plain dict also keeps insertion order, but updating a key doesn't move it, and removing the first of many keys over and over gets slow. `OrderedDict` links its entries in a list, so `move_to_end` and `popitem(last=False)` are O(1).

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

## Two heaps
id: py_two_heaps
minutes: 5
summary: A max-heap from negated values, and a heap that keeps the best k items of a stream.
concepts: heapq, max-heap, heappushpop

```python
import heapq


def kth_largest_so_far(values, k):
    top = []                                    # min-heap of the k largest
    out = []
    for v in values:
        if len(top) < k:
            heapq.heappush(top, v)
        else:
            heapq.heappushpop(top, v)           # push, then drop the smallest
        out.append(top[0] if len(top) == k else None)
    return out


assert kth_largest_so_far([4, 9, 1, 7], 2) == [None, 4, 4, 7]
low = []
for v in [5, 1, 8]:
    heapq.heappush(low, -v)                     # negate: the largest is on top
print(-low[0], kth_largest_so_far([4, 9, 1, 7], 2))
```

The program prints `8 [None, 4, 4, 7]`.

A heap gives you one end of the data in O(log n) per update. When you need the middle, split the data in two: a max-heap with the smaller half and a min-heap with the larger one. The middle is then on top of one of them.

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

## Shortest paths with a heap
id: py_dijkstra
minutes: 6
summary: Always expand the cheapest known node, and skip stale heap entries.
concepts: Dijkstra, heapq, graphs, paths

```python
import heapq


def cheapest(graph, src, dst):
    best, came_from = {src: 0}, {}
    heap = [(0, src)]
    while heap:
        cost, node = heapq.heappop(heap)
        if cost > best[node]:                   # a cheaper way was found after this push
            continue
        if node == dst:
            path = [dst]
            while path[-1] != src:
                path.append(came_from[path[-1]])
            return cost, path[::-1]
        for nxt, step in graph[node].items():
            if cost + step < best.get(nxt, float("inf")):
                best[nxt], came_from[nxt] = cost + step, node
                heapq.heappush(heap, (cost + step, nxt))
    return None


trains = {"A": {"B": 9, "C": 2}, "C": {"B": 3, "D": 9}, "B": {"D": 1}, "D": {}}
assert cheapest(trains, "D", "A") is None
print(cheapest(trains, "A", "D"))
```

The program prints `(6, ['A', 'C', 'B', 'D'])`.

`heapq` can't lower a cost already in the heap, so push a second entry and ignore the outdated one when it comes out. A node's cost is final when it is popped, not when it is first seen: B was seen at 9 and settled at 5. This relies on costs never being negative.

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

## Fill a table of subproblems
id: py_dp
minutes: 7
summary: Dynamic programming: answers for prefixes, built from smaller prefixes.
concepts: dynamic programming, tables, prefixes

How many characters do two strings share in order? Let `row[j]` be the answer for the part of `a` read so far and the first `j` characters of `b`.

```python
def common(a, b):
    row = [0] * (len(b) + 1)                    # an empty prefix of a shares nothing
    for x in a:
        prev, row = row, [0]
        for j, y in enumerate(b, 1):
            if x == y:
                row.append(prev[j - 1] + 1)     # use both characters
            else:
                row.append(max(prev[j], row[j - 1]))   # skip one of them
    return row[-1]


assert common("", "abc") == 0 and common("abc", "abc") == 3
assert common("ab" * 400, "ba" * 400) == 799    # 640 000 cells
print(common("deploy", "display"))
```

The program prints `4`.

The recursive version asks the same questions again and again and takes exponential time. There are only `len(a) × len(b)` different questions, so answer each once, in an order where the smaller ones are ready.

Three things define such a solution: what a cell means, how it follows from earlier cells, and the first row and column. Only the previous row is needed here, so memory stays O(len(b)).

## Suggest the command they meant
id: did_you_mean
difficulty: medium
minutes: 25
concepts: dynamic programming, edit distance, strings

A command-line tool answers `git comit` with "did you mean commit?". Write `solve(word, commands, limit)`:

- The distance between two strings is the smallest number of single-character insertions, deletions and replacements that turns one into the other.
- Return the command with the smallest distance to `word`, ties by alphabetical order.
- Return `None` if that distance is more than `limit`, or there are no commands.

`solve("comit", ["commit", "clone", "config"], 2)` gives `"commit"`.

Strings can be 1500 characters long.

### Hints
- Let `row[j]` be the distance between the part of `word` read so far and the first `j` characters of the command. The first row is `0, 1, 2, …`.
- A cell is the smallest of: the cell above + 1, the cell to the left + 1, and the diagonal cell + (0 if the characters match, else 1).
- The first column isn't 0: turning `i` characters into nothing takes `i` deletions.

### Starter
```python
def solve(word, commands, limit):
    pass
```

### Solution
```python
def distance(a, b):
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        prev, row = row, [i]
        for j, y in enumerate(b, 1):
            row.append(min(prev[j] + 1, row[j - 1] + 1, prev[j - 1] + (x != y)))
    return row[-1]


def solve(word, commands, limit):
    if not commands:
        return None
    best, name = min((distance(word, c), c) for c in commands)
    return name if best <= limit else None
```

### Files
```python file=problem.py
import random
import signal

from gymkit.spec import Problem


def _limited(fn, seconds=10):
    def stop(*_):
        raise TimeoutError(f"still running after {seconds} s: is the same pair of prefixes solved many times?")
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


def distance(a, b):
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        prev, row = row, [i]
        for j, y in enumerate(b, 1):
            row.append(min(prev[j] + 1, row[j - 1] + 1, prev[j - 1] + (x != y)))
    return row[-1]


def reference(word, commands, limit):
    if not commands:
        return None
    best, name = min((distance(word, c), c) for c in commands)
    return name if best <= limit else None


def call(module, args):
    return _limited(lambda: module.solve(*args))


def cases():
    git = ["commit", "clone", "config", "checkout", "cherry-pick", "push", "pull", "rebase"]
    rng = random.Random(4)
    long = "".join(rng.choice("abcd") for _ in range(1500))
    edited = "".join(c for i, c in enumerate(long) if i % 100) + "xyz"
    rows = [
        ("comit", ["commit", "clone", "config"], 2, None),
        ("pul", git, 2, "closest wins"),
        ("pu", ["push", "pull"], 2, "tie: alphabetical"),
        ("status", git, 3, "nothing close"),
        ("commit", git, 0, "exact match"),
        ("comit", git, 0, "limit 0"),
        ("", ["ab", "c"], 1, "empty word"),
        ("ab", [""], 2, "empty command"),
        ("abc", [], 5, "no commands"),
        ("kitten", ["sitting"], 3, "three edits"),
        ("kitten", ["sitting"], 2, "one edit too many"),
        ("ab", ["ba"], 1, "a swap costs two"),
        ("aabaa", ["abaaa", "aabba"], 1, "replacement"),
        (long, [edited, long[::-1]], 40, "1500 characters"),
    ]
    return [{"word": w, "commands": c, "limit": k, **({"_name": n} if n else {})} for w, c, k, n in rows]


def build():
    return Problem(slug="did_you_mean", title="Suggest the command they meant", difficulty="medium",
                   summary="dynamic programming, edit distance", params=["word", "commands", "limit"],
                   reference=reference, functional_cases=cases, call=call)
```

### Editorial
The last edit is one of three things: delete a character of `word`, insert a character of the command, or match/replace the last characters of both. Each leaves a smaller pair of prefixes, which gives the three-way `min`. This is the Levenshtein distance; it takes O(len(a) · len(b)) time and one row of memory.

`min` over `(distance, name)` tuples handles the alphabetical tie. Two shortcuts help with many commands: skip a command whose length differs from the word's by more than `limit`, and stop as soon as every cell in a row exceeds it. `difflib.get_close_matches` in the standard library uses a different similarity measure and is good enough for most tools.

# 10 · Text and data formats
Strings, regular expressions, CSV, JSON and dates. Parse strictly and decide what a bad record does.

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

## Validate one row at a time
id: py_validate
minutes: 5
summary: Check structure, convert, then check limits; skip a bad row and continue.
concepts: exceptions, continue, validation

```python
def parse_ages(rows):
    good, bad = {}, []
    for number, row in enumerate(rows, 1):
        fields = row.split("=")
        if len(fields) != 2:                    # 1. structure
            bad.append(number)
            continue
        name = fields[0].strip()
        try:
            age = int(fields[1])                # 2. conversion, alone in the try
        except ValueError:
            bad.append(number)
            continue
        if name and 0 <= age < 150:             # 3. limits
            good[name] = age
        else:
            bad.append(number)
    return good, bad


assert int(" +07 ") == 7 and int("1_000") == 1000   # int accepts more than digits
print(parse_ages(["ann=31", "bob", "cy=x", "=4", "di = 200", "ed= 9"]))
```

The program prints `({'ann': 31, 'ed': 9}, [2, 3, 4, 5])`.

Put only the call that can fail inside `try`. A larger block hides other `ValueError`s, including your own bugs. With the `try` inside the loop, one bad row doesn't stop the rest. Returning the rejected line numbers costs little and saves the user a search.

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

## Recursion on nested data
id: py_recursion
minutes: 5
summary: A nested function that handles one level and calls itself for the children.
concepts: recursion, nested functions, json

```python
import json


def redact(value, secret):
    if isinstance(value, dict):
        return {k: "***" if k in secret else redact(v, secret) for k, v in value.items()}
    if isinstance(value, list):
        return [redact(v, secret) for v in value]
    return value                                # a leaf: str, number, bool or None


def depth(value):
    if not isinstance(value, (dict, list)) or not value:
        return 0                                # empty containers have no children
    children = value.values() if isinstance(value, dict) else value
    return 1 + max(depth(v) for v in children)


doc = json.loads('{"db": {"password": "x", "hosts": ["a"]}, "ok": true}')
assert depth(doc) == 3 and depth([]) == 0
print(json.dumps(redact(doc, {"password"})))
```

The program prints `{"db": {"password": "***", "hosts": ["a"]}, "ok": true}`.

The function's cases follow the data's: dict, list, anything else. To know where you are in the tree, pass a path down as another argument.

Python stops at about 1000 nested calls with `RecursionError`. That's enough for configuration files; walk a deep chain or a long linked list with a loop.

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

## Time with a zone
id: py_datetime
minutes: 6
summary: Aware and naive datetimes, ZoneInfo, and arithmetic across a clock change.
concepts: datetime, timezone, zoneinfo, timedelta

```python
from datetime import datetime, timedelta, timezone

late = datetime.fromisoformat("2026-03-29T00:30:00+01:00")
utc = late.astimezone(timezone.utc)
assert utc.isoformat() == "2026-03-28T23:30:00+00:00"   # the previous day in UTC
assert late == utc                              # same instant, so equal

naive = datetime.fromisoformat("2026-03-29T00:30:00")
assert naive.tzinfo is None
try:
    naive < utc
except TypeError as e:
    message = str(e)

assert datetime.fromtimestamp(0, timezone.utc).year == 1970
assert (utc + timedelta(hours=1)).date() > utc.date()
print(message)
```

The program prints `can't compare offset-naive and offset-aware datetimes`.

An offset such as `+01:00` fixes the instant. A naive datetime could mean a different instant in every time zone, and Python refuses to guess.

Store and compare in UTC, and convert for display. For local rules use a zone, not an offset: `datetime(2026, 7, 1, 9, tzinfo=ZoneInfo("Europe/Berlin"))` from `zoneinfo` knows about summer time. `datetime.now(timezone.utc)` is the current instant; `datetime.now()` is naive.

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

## Scan quoted text
id: csv_trace
minutes: 6
summary: A small state machine that reads quoted words, escapes and errors.
concepts: parsing, state machines, errors

A shell splits its command line on spaces, but not inside quotes. This version supports single quotes only.

```python
def split_args(line):
    args, i = [], 0
    while i < len(line):
        if line[i] == " ":
            i += 1
        elif line[i] == "'":
            end = line.find("'", i + 1)
            if end < 0:
                return None                     # the quote never closes
            args.append(line[i + 1:end])
            i = end + 1
            if i < len(line) and line[i] != " ":
                return None                     # text right after the closing quote
        else:
            end = line.find(" ", i)
            end = len(line) if end < 0 else end
            args.append(line[i:end])
            i = end
    return args


assert split_args("cp 'a") is None and split_args("'a'b") is None
assert split_args("echo ''") == ["echo", ""]
print(split_args("cp 'my file' dst"))
```

The program prints `['cp', 'my file', 'dst']`.

Every branch moves `i` forward, or the loop would never end. The first character of a field decides which rule reads it, and after a quoted field only a separator or the end is legal. `str.find` returns −1 when nothing is found; used as an index, that is the last character, so test for it.

For real shell syntax use `shlex.split`.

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

## Regular expressions
id: py_regex
minutes: 7
summary: Named groups, character classes, escapes inside quotes, and fullmatch.
concepts: re, groups, fullmatch, finditer

```python
import re

RULE = re.compile(r"""
    (?P<action>allow|deny) \s
    (?P<host>[a-z0-9.-]+)
    (?: : (?P<port>\d{1,5}) )?                  # optional, not captured as a group
""", re.VERBOSE | re.ASCII)

m = RULE.fullmatch("allow db.local:5432")
assert m and m["host"] == "db.local" and int(m["port"]) == 5432
assert RULE.fullmatch("deny web")["port"] is None
assert RULE.match("deny web extra") and not RULE.fullmatch("deny web extra")

STRING = re.compile(r'"((?:[^"\\]|\\.)*)"')     # any char except " and \, or an escaped one
assert STRING.search(r'say "a \"b\" c" now')[1] == r'a \"b\" c'

print([m.start() for m in re.finditer(r"\bport\b", "port, report, port")])
```

The program prints `[0, 14]`.

| Syntax | Meaning |
|---|---|
| `\d` `\w` `\s` | digit, word character, whitespace; Unicode unless `re.ASCII` |
| `[^"]*` | any run without a quote |
| `(...)`, `(?:...)`, `(?P<n>...)` | captured, only grouped, captured by name |
| `*?` `+?` | as few as possible instead of as many |

Write patterns as raw strings (`r"..."`), and compile the ones used in a loop. Validate with `fullmatch`; `match` accepts trailing garbage. For nested formats such as JSON or HTML, use a parser.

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

# 11 · Files, bytes and binary formats
Replace files safely, read only the end of a big one, split a byte stream and recover a damaged log.

## Files, paths and safe replacement
id: py_files
minutes: 7
summary: Walk directories with pathlib, use temporary files and replace a file in one step.
concepts: pathlib, tempfile, os.replace, encoding

```python
import os
import tempfile
from pathlib import Path

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    (root / "logs" / "old").mkdir(parents=True)
    (root / "logs" / "a.log").write_text("één\n", encoding="utf-8")
    (root / "logs" / "old" / "b.log").write_bytes(b"1234")
    (root / "notes.txt").touch()

    logs = sorted(root.rglob("*.log"))          # rglob order is unspecified
    names = [p.relative_to(root).as_posix() for p in logs]
    assert names == ["logs/a.log", "logs/old/b.log"]
    sizes = [p.stat().st_size for p in logs]    # é takes two bytes in UTF-8

    draft = root / "notes.tmp"
    draft.write_text("v2")
    os.replace(draft, root / "notes.txt")       # atomic on one file system
    assert not draft.exists() and (root / "notes.txt").read_text() == "v2"
    print(sizes, logs[0].suffix, logs[0].stem)
```

The program prints `[6, 4] .log a`.

`open(path, "w")` empties the file at once. A crash or a full disk before the last write leaves half a file, and a program that reads in between sees it. `os.replace` swaps the directory entry in a single step: readers get the old file or the new one.

The temporary file has to be in the same directory as the target. Renaming across file systems isn't atomic, and `os.replace` refuses it. Delete the temporary file if anything fails.

## Replace a file safely
id: safe_write
difficulty: medium
minutes: 20
concepts: files, tempfile, os.replace, cleanup

Write `safe_write(path, chunks)`, which replaces the content of `path`:

- `chunks` is an iterable of strings. Write them as UTF-8, in order, and return the number of **bytes** written.
- Anyone who opens `path` while this runs sees the complete old content. A process that already has the old file open keeps reading the old content.
- If producing a chunk raises, let the exception continue. `path` keeps its old content (or still doesn't exist).
- Leave no extra files in the directory, whether it succeeds or fails.
- Write `\n` as it is, on every operating system.

The grader's `chunks` looks at the directory while you write.

### Hints
- `tempfile.mkstemp(dir=os.path.dirname(path) or ".")` creates a file next to the target and returns `(fd, name)`. `os.fdopen(fd, "wb")` turns the descriptor into a file object.
- Write bytes (`chunk.encode()`), and add up the lengths.
- `os.replace` goes after the file is closed. In `except BaseException`, remove the temporary file and `raise`.

### Starter
```python
def safe_write(path, chunks):
    with open(path, "w") as f:
        for chunk in chunks:
            f.write(chunk)
```

### Solution
```python
import os
import tempfile


def safe_write(path, chunks):
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path) or ".", prefix=".tmp-")
    size = 0
    try:
        with os.fdopen(fd, "wb") as f:
            for chunk in chunks:
                size += f.write(chunk.encode("utf-8"))
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    except BaseException:
        os.unlink(tmp)
        raise
    return size
```

### Files
```python file=problem.py
import os
import tempfile

from gymkit.spec import Problem


class SourceError(Exception):
    pass


def reference(old, chunks, fail_at):
    failed = fail_at is not None
    data = "".join(chunks)
    return {"result": "SourceError" if failed else len(data.encode()),
            "target while writing": old,
            "target afterwards": old if failed else data,
            "old reader": old,
            "files": ["other.txt"] if failed and old is None else ["other.txt", "target.txt"]}


def _read(path):
    try:
        with open(path, "rb") as f:
            return f.read().decode()
    except FileNotFoundError:
        return None


def call(module, args):
    old, chunks, fail_at = args
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "target.txt")
        with open(os.path.join(folder, "other.txt"), "w") as f:
            f.write("keep me")
        if old is not None:
            with open(path, "wb") as f:
                f.write(old.encode())
        reader = open(path, "rb") if old is not None else None
        during = [old]

        def source():
            for i, chunk in enumerate(chunks):
                if i == fail_at:
                    raise SourceError(i)
                yield chunk
                during.append(_read(path))
            if fail_at == len(chunks):
                raise SourceError("at the end")

        try:
            result = module.safe_write(path, source())
        except SourceError:
            result = "SourceError"
        changed = [d for d in during if d != old]
        seen_by_reader = None
        if reader:
            seen_by_reader = reader.read().decode()
            reader.close()
        return {"result": result, "target while writing": changed[0] if changed else old,
                "target afterwards": _read(path), "old reader": seen_by_reader, "files": sorted(os.listdir(folder))}


def cases():
    rows = [
        ("v1", ["a", "b\n", "c"], None, "replace"),
        (None, ["new"], None, "new file"),
        ("v1", ["a", "b", "c"], 1, "failure in the middle"),
        ("v1", ["a", "b"], 2, "failure after the last chunk"),
        (None, ["a", "b"], 1, "failure without an old file"),
        ("a much longer old file", ["é", "日本", "\r\n"], None, "bytes, not characters"),
        ("v1", [], None, "no chunks"),
        ("", ["x" * 100_000, "y"], None, "larger than the buffer"),
    ]
    return [{"old": o, "chunks": c, "fail_at": f, "_name": n} for o, c, f, n in rows]


def build():
    return Problem(slug="safe_write", title="Replace a file safely", difficulty="medium",
                   summary="files, tempfile, os.replace, cleanup", params=["old", "chunks", "fail_at"],
                   reference=reference, functional_cases=cases, call=call)
```

### Editorial
Write a sibling file, then rename it over the target. The rename changes which file the name points to, so an open reader keeps the old one, and nobody sees a half-written state.

`flush` moves Python's buffer to the operating system and `fsync` asks the system to put it on disk. Without `fsync`, a power cut soon after the rename can leave the new name pointing at an empty file on some file systems.

`mkstemp` picks an unused name, so two writers don't share a temporary file. It creates the file with mode `0600`; if other users must read the target, copy the old file's mode with `shutil.copymode` before the rename. Editors and package managers save files this way.

## Read part of a file
id: py_seek
minutes: 5
summary: Seek in a binary file and read fixed-size blocks without loading the rest.
concepts: seek, tell, binary files, blocks

```python
import io

f = io.BytesIO(b"id,name\n1,ann\n2,bob\n")     # behaves like open(path, "rb")

assert f.seek(0, io.SEEK_END) == 20             # seek returns the new position: the size
f.seek(-4, io.SEEK_END)                         # relative to the end: binary files only
assert f.read() == b"bob\n"
f.seek(8)
assert f.read(5) == b"1,ann" and f.tell() == 13
assert f.read() and f.read() == b""             # an empty result means end of file


def blocks(f, size):
    f.seek(0)
    while block := f.read(size):
        yield block


print([len(b) for b in blocks(f, 8)])
```

The program prints `[8, 8, 4]`.

A program that needs the end of a 50 GB log shouldn't read its beginning. Seek to where the data is and read blocks of, say, 8 KB.

Blocks cut the data at arbitrary points: through a line, and through a character, since UTF-8 uses up to four bytes for one. Work with bytes, find `b"\n"`, and decode only complete lines.

## Show the last lines of a big file
id: tail_lines
difficulty: medium
minutes: 25
concepts: seek, blocks, bytes, UTF-8

Write `tail(f, n)`, which returns the last `n` lines of a file as a list of strings, oldest first.

- `f` is a binary file object with `read(size)`, `seek(offset, whence)` and `tell()`. The text is UTF-8.
- Lines end with `\n`. Leave it out of the results. The last line may or may not have one.
- Return every line if there are fewer than `n`. `n` can be 0.
- The file can be far larger than memory. Read at most 64 KiB more than the lines you return.

For the content `"a\nb\nc\n"`, `tail(f, 2)` gives `["b", "c"]`.

### Hints
- Find the size with `f.seek(0, 2)`. Then read blocks backwards from the end until they hold enough newlines.
- A trailing newline ends the last line. To start in front of `n` lines you therefore need `n + 1` newlines, or `n` if the file doesn't end with one.
- Keep the blocks in a list and join them once. Decode after joining, because a block can start in the middle of a character.

### Starter
```python
def tail(f, n):
    f.seek(0)
    return f.read().decode().split("\n")[-n:]
```

### Solution
```python
def tail(f, n, block=8192):
    if n == 0:
        return []
    pos = f.seek(0, 2)
    blocks, newlines = [], 0
    while pos > 0 and newlines <= n:
        size = min(block, pos)
        pos -= size
        f.seek(pos)
        blocks.append(f.read(size))
        newlines += blocks[-1].count(b"\n")
    lines = b"".join(reversed(blocks)).split(b"\n")
    if lines[-1] == b"":
        lines.pop()
    return [line.decode("utf-8") for line in lines[-n:]]
```

### Files
```python file=problem.py
import io

from gymkit.spec import Problem

SLACK = 64 * 1024


class CountedFile:
    """Only read, seek and tell, with a count of the bytes read."""

    def __init__(self, data):
        self._f, self.count = io.BytesIO(data), 0

    def read(self, size=-1):
        data = self._f.read(size)
        self.count += len(data)
        return data

    def seek(self, offset, whence=0):
        return self._f.seek(offset, whence)

    def tell(self):
        return self._f.tell()


def _content(lines, copies, newline):
    return "\n".join(lines * copies) + ("\n" if newline else "")


def _tail(text, n):
    lines = text.split("\n")
    if lines[-1] == "":
        lines.pop()
    return lines[-n:] if n else []


def reference(lines, copies, newline, n):
    return _tail(_content(lines, copies, newline), n)


def call(module, args):
    lines, copies, newline, n = args
    text = _content(lines, copies, newline)
    f = CountedFile(text.encode())
    got = module.tail(f, n)
    allowed = sum(len(line.encode()) + 1 for line in _tail(text, n)) + SLACK
    if f.count > allowed:
        raise AssertionError(f"read {f.count:,} bytes; at most {allowed:,} are needed for these {n} lines")
    return got


def cases():
    log = [f"2026-12-22T10:00:{i:02d} GET /items/{i} 200" for i in range(60)]
    rows = [
        (["a", "b", "c"], 1, True, 2, "ends with a newline"),
        (["a", "b", "c"], 1, False, 2, "no newline at the end"),
        (["a", "b"], 1, True, 9, "fewer lines than n"),
        ([], 0, False, 3, "empty file"),
        ([""], 1, True, 3, "one empty line"),
        (["a", "", "", "b", ""], 1, True, 4, "empty lines count"),
        (["a", "b"], 1, True, 0, "n = 0"),
        (["日本語のログ", "é" * 5000, "ok"], 3, True, 5, "characters cut by blocks"),
        (["x" * 200_000, "y" * 200_000, "z"], 1, True, 2, "a line longer than any block"),
        (log, 5000, True, 10, "13 MB log, last 10 lines"),
        (log, 5000, False, 3000, "13 MB log, last 3000 lines"),
    ]
    return [{"lines": l, "copies": c, "newline": e, "n": n, "_name": name} for l, c, e, n, name in rows]


def build():
    return Problem(slug="tail_lines", title="Show the last lines of a big file", difficulty="medium",
                   summary="seek, blocks, bytes, UTF-8", params=["lines", "copies", "newline", "n"],
                   reference=reference, functional_cases=cases, call=call)
```

### Editorial
Read backwards until more than `n` newlines are in hand. One of them may be the file's last byte, which ends a line rather than starting one; reading while `newlines <= n` covers both endings without a special case, and the slice `lines[-n:]` removes what's left over.

Decoding each block separately fails when a block starts inside `é`. Byte `0x0A` never occurs inside a multi-byte UTF-8 character, so splitting the bytes on `b"\n"` is safe.

`data = block + data` in the loop copies everything read so far on each step. Collecting blocks and joining once keeps the work linear, even when one line spans a thousand blocks. `lines[-0:]` is the whole list, hence the early return for `n == 0`.

## Bytes and buffers
id: py_bytes
minutes: 6
summary: bytes, bytearray and searching a buffer that grows chunk by chunk.
concepts: bytes, bytearray, encode, find

```python
raw = "naïve".encode("utf-8")
assert len("naïve") == 5 and len(raw) == 6
assert raw[0] == 110 and raw[:1] == b"n"        # an index gives an int, a slice gives bytes
assert raw.decode("utf-8") == "naïve"

buf = bytearray()                               # mutable bytes
for chunk in [b"HEL", b"LO\0WO", b"RLD\0", b"tail"]:
    buf += chunk                                # appends in place
assert buf.find(b"\0") == 5 and buf.find(b"\0", 6) == 11

words, pos = [], 0
while (end := buf.find(b"\0", pos)) >= 0:
    words.append(buf[pos:end].decode())
    pos = end + 1
del buf[:pos]                                   # drop what has been handled
print(words, bytes(buf))
```

The program prints `['HELLO', 'WORLD'] b'tail'`.

Files opened with `"rb"`, sockets and subprocess pipes give you `bytes`. Text exists only after `decode`, and the chunk sizes say nothing about where a message ends.

`bytes` is immutable: `data += chunk` copies all of `data` each time, which is quadratic over many chunks. A `bytearray` grows in place. Search only the new part (`find(sep, start)`), or a long unfinished message gets scanned again for every chunk.

## Split a byte stream into records
id: stream_records
difficulty: hard
minutes: 30
concepts: bytes, buffering, generators, protocols

A client reads a line-based protocol from a socket. Write a generator `records(chunks)`:

- `chunks` is an iterator of `bytes` objects of any size, including empty ones.
- Records are separated by `b"\r\n"`. Yield each record as a string, decoded from UTF-8, without the separator. Records can be empty.
- A separator, or a character, can be split across chunks.
- A single `\r` or `\n` is part of the record.
- When the chunks end, yield what's left if it isn't empty.
- Yield a record as soon as it is complete, before you read another chunk.

A record can be 8 MB long and arrive in 100 000 small chunks. One chunk can also hold 300 000 records.

### Hints
- Append chunks to one `bytearray` and search it for the separator.
- After appending, start the search one byte before the new data: the `\r` may already be there.
- Handle all complete records with a moving position, then delete the handled part once per chunk.

### Starter
```python
def records(chunks):
    for chunk in chunks:
        yield from chunk.decode().split("\r\n")
```

### Solution
```python
def records(chunks):
    buf = bytearray()
    for chunk in chunks:
        search = max(0, len(buf) - 1)
        buf += chunk
        pos = 0
        while (end := buf.find(b"\r\n", max(pos, search))) >= 0:
            yield buf[pos:end].decode("utf-8")
            pos = end + 2
        del buf[:pos]
    if buf:
        yield buf.decode("utf-8")
```

### Files
```python file=problem.py
import signal

from gymkit.spec import Problem


def _limited(fn, seconds=10):
    def stop(*_):
        raise TimeoutError(f"still running after {seconds} s: is the buffer copied or searched again for every chunk?")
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


def _summary(items):
    """Compare long results by length and ends, so a failure prints something readable."""
    if len(items) > 100:
        return [len(items), items[:3], items[-3:]]
    return [x if len(x) < 200 else [len(x), x[:20], x[-20:]] for x in items]


def reference(text, copies, size):
    items = (text * copies).split("\r\n")
    if items[-1] == "":
        items.pop()
    return [_summary(items), True]


def call(module, args):
    text, copies, size = args
    data = (text * copies).encode()
    pulled = [0]

    def chunks():
        for i in range(0, len(data), size):
            pulled[0] = i + size
            yield data[i:i + size]
            if size < 4:
                yield b""

    def run():
        items, sent, prompt = [], 0, True
        for item in module.records(chunks()):
            items.append(item)
            sent += len(item.encode()) + 2
            # Once record k is complete, no later chunk may be read before it is yielded.
            prompt = prompt and pulled[0] < sent + size
        return [_summary(items), prompt]

    return _limited(run)


def cases():
    rows = [
        ("GET a\r\nGET b\r\n", 1, 100, "one chunk"),
        ("GET a\r\nGET b\r\n", 1, 1, "one byte at a time"),
        ("ab\r\ncd\r\nef", 1, 3, "separator across chunks, no final separator"),
        ("\r\n\r\na\r\n\r\n", 1, 2, "empty records"),
        ("a\rb\nc\r\n\rd\n\r\n", 1, 1, "single \\r and \\n are data"),
        ("a\r\r\nb\r\n", 1, 2, "\\r before the separator"),
        ("naïve 日本\r\nok\r\n", 1, 1, "characters across chunks"),
        ("", 1, 5, "no data"),
        ("x" * 80, 100_000, 80, "8 MB record in 100k chunks"),
        ("k=v\r\n", 300_000, 10**7, "300k records in one chunk"),
        ("k=v\r\n", 60_000, 7, "60k records in small chunks"),
    ]
    return [{"text": t, "copies": c, "size": s, "_name": n} for t, c, s, n in rows]


def build():
    return Problem(slug="stream_records", title="Split a byte stream into records", difficulty="hard",
                   summary="bytes, buffering, generators, protocols", params=["text", "copies", "size"],
                   reference=reference, functional_cases=cases, call=call)
```

### Editorial
Three limits shape the solution. Many small chunks forbid copying the buffer per chunk, so it is a `bytearray`. A long unfinished record forbids searching from the start each time, so the search begins one byte before the new data. Many records in one chunk forbid deleting after each record, so a position moves forward and the handled part is deleted once.

Decode complete records only. A chunk can end after the first byte of `ï`, and decoding it then raises `UnicodeDecodeError`.

The same loop, with a length prefix instead of a separator, reads most binary protocols. `asyncio.StreamReader.readuntil(b"\r\n")` and `socket.makefile` do this buffering for you.

## Binary records with struct
id: py_struct
minutes: 6
summary: Pack and unpack fixed-size fields, frame a payload with its length and detect damage with a checksum.
concepts: struct, byte order, crc32, framing

```python
import struct
import zlib

HEADER = struct.Struct(">HI")                   # big-endian: 2-byte kind, 4-byte length


def frame(kind, payload):
    return HEADER.pack(kind, len(payload)) + payload


def frames(data):
    pos = 0
    while pos + HEADER.size <= len(data):
        kind, size = HEADER.unpack_from(data, pos)
        start = pos + HEADER.size
        if start + size > len(data):            # the last frame is incomplete
            break
        yield kind, data[start:start + size]
        pos = start + size


data = frame(1, b"hello") + frame(2, b"") + frame(3, b"cut off")[:-2]
assert HEADER.size == 6 and frame(1, b"hi") == b"\x00\x01\x00\x00\x00\x02hi"
assert zlib.crc32(b"hello") != zlib.crc32(b"hellp")
print(list(frames(data)))
```

The program prints `[(1, b'hello'), (2, b'')]`.

| Code | Size | Value |
|---|---|---|
| `B` / `H` / `I` / `Q` | 1 / 2 / 4 / 8 bytes | unsigned integer |
| `b` / `h` / `i` / `q` | the same | signed integer |
| `f` / `d` | 4 / 8 bytes | float |
| `>` / `<` | | big-endian / little-endian, no padding |

Always write `>` or `<`. Without it, `struct` uses the machine's byte order and adds padding.

A length read from a file is untrusted input. Compare it with the bytes you have before you use it. `unpack_from` reads at an offset; slicing the rest of the data off after each frame (`data = data[n:]`) copies it every time.

## Recover a write-ahead log
id: wal_replay
difficulty: hard
minutes: 40
concepts: struct, crc32, crash recovery, binary formats

A key-value store appends every change to a log before it answers the client. After a crash it replays the log. The last record may be cut off or damaged. All integers are big-endian and unsigned.

| Part | Size | Content |
|---|---|---|
| length | 4 bytes | size of the payload |
| checksum | 4 bytes | `zlib.crc32(payload)` |
| payload | `length` bytes | the operation |

The payload is 1 byte `op` (1 = set, 2 = delete), 2 bytes key length, the key, and the value, which is everything after the key. Keys and values are UTF-8. A delete has an empty value, and deleting a missing key does nothing.

Write `replay(data)` for `data: bytes`. Return `(state, valid)`:

- `state` is a dict with the keys and values after applying the records in order.
- `valid` is the number of bytes in the valid prefix. The store truncates the file to that size.
- Replay stops at the first record that is incomplete, has a wrong checksum or has `length` 0 (files are often extended with zeros in advance). Nothing after it counts, even if it looks valid.
- A record with a correct checksum but an unknown `op`, or a key that doesn't fit in the payload, isn't crash damage. Raise `ValueError`.

Logs can hold 200 000 records.

### Hints
- `struct.Struct(">II")` reads length and checksum; `">BH"` reads the start of the payload. Use `unpack_from` with an offset.
- Check that the whole payload is there before you compute its checksum. A damaged length can be 4 billion.
- `zlib.crc32(b"")` is 0, so eight zero bytes look like a valid empty record. That's why length 0 ends the log.
- Advance `valid` only after a record has been applied.

### Starter
```python
import struct
import zlib


def replay(data):
    return {}, 0
```

### Solution
```python
import struct
import zlib

HEADER = struct.Struct(">II")
OP = struct.Struct(">BH")


def replay(data):
    state, valid = {}, 0
    while valid + HEADER.size <= len(data):
        size, checksum = HEADER.unpack_from(data, valid)
        start = valid + HEADER.size
        payload = data[start:start + size]
        if size == 0 or len(payload) < size or zlib.crc32(payload) != checksum:
            break
        if size < OP.size:
            raise ValueError(f"record at {valid} is too short")
        op, key_size = OP.unpack_from(payload)
        value_at = OP.size + key_size
        if op not in (1, 2) or value_at > size:
            raise ValueError(f"bad record at {valid}")
        key = payload[OP.size:value_at].decode("utf-8")
        if op == 1:
            state[key] = payload[value_at:].decode("utf-8")
        else:
            state.pop(key, None)
        valid = start + size
    return state, valid
```

### Files
```python file=problem.py
import signal
import struct
import zlib

from gymkit.spec import Problem


def _limited(fn, seconds=10):
    def stop(*_):
        raise TimeoutError(f"still running after {seconds} s: is the rest of the log copied for every record?")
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


def _record(op, key, value=""):
    if op == "raw":                             # a payload given as hex, with a correct checksum
        payload = bytes.fromhex(key)
    else:
        k = key.encode()
        payload = struct.pack(">BH", {"set": 1, "delete": 2}[op], len(k)) + k + value.encode()
    return struct.pack(">II", len(payload), zlib.crc32(payload)) + payload


def _log(ops, copies, damage):
    data = bytearray(b"".join(_record(*o) for o in ops))
    if copies > 1:
        data += b"".join(_record("set", f"key{i % 5000}", f"value {i}") for i in range(copies))
    for what, *a in damage:
        if what == "cut":
            del data[len(data) - a[0]:]
        elif what == "flip":                    # one bit at an offset
            data[a[0]] ^= 1
        else:                                   # bytes appended after the log
            data += bytes.fromhex(a[0])
    return bytes(data)


def _model(data):
    state, valid = {}, 0
    while valid + 8 <= len(data):
        size, checksum = struct.unpack_from(">II", data, valid)
        payload = data[valid + 8:valid + 8 + size]
        if size == 0 or len(payload) < size or zlib.crc32(payload) != checksum:
            break
        if size < 3:
            return "ValueError"
        op, n = struct.unpack_from(">BH", payload)
        if op not in (1, 2) or 3 + n > size:
            return "ValueError"
        key = payload[3:3 + n].decode()
        if op == 1:
            state[key] = payload[3 + n:].decode()
        else:
            state.pop(key, None)
        valid += 8 + size
    return [state, valid]


def reference(ops, copies, damage):
    return _model(_log(ops, copies, damage))


def call(module, args):
    data = _log(*args)

    def run():
        try:
            state, valid = module.replay(data)
        except ValueError as e:
            if type(e) is not ValueError:       # UnicodeDecodeError and similar are accidents
                raise
            return "ValueError"
        return [state, valid]

    return _limited(run)


def cases():
    three = [["set", "a", "1"], ["set", "b", "2"], ["delete", "a"]]
    size = len(_record("set", "a", "1"))
    rows = [
        (three, 1, [], "three records"),
        ([], 1, [], "empty log"),
        ([["set", "a", "1"], ["set", "a", "2"], ["delete", "zz"], ["set", "", "empty key"], ["set", "e", ""]], 1, [], "overwrite, missing key, empty strings"),
        ([["set", "ключ", "значение ✓"]], 1, [], "UTF-8"),
        (three, 1, [["cut", 1]], "last record cut by one byte"),
        (three, 1, [["cut", size + 3]], "cut inside the second record"),
        (three, 1, [["append", "000000"]], "three stray bytes"),
        (three, 1, [["append", "00" * 64]], "zeros after the log"),
        (three, 1, [["flip", size + 12]], "damaged record in the middle"),
        (three, 1, [["flip", size + 5]], "damaged checksum"),
        (three, 1, [["append", "ffffffff00000000aabb"]], "huge length"),
        ([["set", "a", "1"], ["raw", "030001" + "61"]], 1, [], "unknown operation"),
        ([["set", "a", "1"], ["raw", "01000561"]], 1, [], "key longer than the payload"),
        ([["raw", "01"]], 1, [], "payload too short"),
        (three, 200_000, [["cut", 4]], "200k records"),
    ]
    return [{"ops": o, "copies": c, "damage": d, "_name": n} for o, c, d, n in rows]


def build():
    return Problem(slug="wal_replay", title="Recover a write-ahead log", difficulty="hard",
                   summary="struct, crc32, crash recovery, binary formats", params=["ops", "copies", "damage"],
                   reference=reference, functional_cases=cases, call=call)
```

### Editorial
The checks run from the outside in: is the header there, is the length possible, is the whole payload there, does the checksum match, and only then what the payload says. Everything before the checksum may be garbage.

The two kinds of failure need different answers. A torn tail is expected after a crash: the client never got its confirmation, so dropping the record is correct. A record with a good checksum and nonsense inside was *written* wrong, by a bug or a newer version. Skipping it silently would lose data, so stop loudly.

Continuing after a damaged record is tempting and wrong. Later records may depend on the lost one, and with a damaged length you don't know where the next record starts. PostgreSQL, SQLite's WAL mode and Kafka all frame records with a length and a checksum.

# 12 · SQL with sqlite3
Parameters, transactions, upserts, joins and window functions in the database that ships with Python.

## SQL from Python
id: py_sqlite
minutes: 8
summary: Connect, pass parameters, insert or update, and commit or roll back with the connection.
concepts: sqlite3, parameters, transactions, upsert

SQLite is a full SQL database in one file, and the `sqlite3` module ships with Python.

```python
import sqlite3

db = sqlite3.connect(":memory:")                # or a file name
db.execute("""CREATE TABLE stock (
    sku   TEXT PRIMARY KEY,
    count INTEGER NOT NULL CHECK (count >= 0)
)""")

with db:                                        # commit at the end, roll back on an exception
    db.executemany("INSERT INTO stock VALUES (?, ?)", [("bolt", 10), ("nut", 5)])

try:
    with db:
        db.execute("UPDATE stock SET count = count - ? WHERE sku = ?", (3, "bolt"))
        db.execute("UPDATE stock SET count = count - ? WHERE sku = ?", (9, "nut"))
except sqlite3.IntegrityError as e:             # the CHECK failed, so the bolts are back too
    assert "CHECK" in str(e)

name = "x' OR '1'='1"                           # hostile input stays plain data
assert db.execute("SELECT * FROM stock WHERE sku = ?", (name,)).fetchall() == []

with db:
    db.execute("""INSERT INTO stock VALUES ('nut', 0)
                  ON CONFLICT (sku) DO UPDATE SET count = excluded.count""")
print(db.execute("SELECT sku, count FROM stock ORDER BY sku").fetchall())
db.close()
```

The program prints `[('bolt', 10), ('nut', 0)]`.

- Pass values with `?`, never with an f-string. The database then can't mistake data for SQL.
- `with db:` manages the transaction. It does **not** close the connection.
- In `ON CONFLICT ... DO UPDATE`, `excluded` is the row you tried to insert and the plain column name is the stored one. The database finds and updates the row in one statement, so two programs can't both decide to insert.
- Commit once per batch. Each commit waits for the disk, so 10 000 commits can take minutes while one takes milliseconds.

## Count page visits in SQLite
id: count_visits
difficulty: medium
minutes: 20
concepts: sqlite3, upsert, transactions, parameters

A web server records visits in batches in this table:

```sql
CREATE TABLE visits (
    path TEXT PRIMARY KEY NOT NULL,
    hits INTEGER NOT NULL,
    last INTEGER NOT NULL
)
```

Write `record(db, batch)`, where `db` is an open `sqlite3.Connection` and `batch` a list of `(path, ts)` visits:

- Each visit adds 1 to the `hits` of its path, or creates the row with `hits = 1`.
- `last` is the **latest** timestamp seen for the path. Visits can arrive out of order.
- A batch counts completely or not at all. If any row violates a constraint (a path of `None`), let `sqlite3.IntegrityError` continue and leave the table as it was.
- After `record` returns, other connections must see the change.

Batches can hold 200 000 visits, and paths contain quotes and other odd characters.

### Hints
- `INSERT ... ON CONFLICT (path) DO UPDATE SET hits = hits + 1`.
- With two arguments, SQLite's `max(a, b)` returns the larger one: `max(last, excluded.last)`.
- `with db:` around one `executemany` gives you the commit and the rollback.

### Starter
```python
def record(db, batch):
    for path, ts in batch:
        db.execute(f"INSERT INTO visits VALUES ('{path}', 1, {ts})")
```

### Solution
```python
def record(db, batch):
    with db:
        db.executemany(
            """INSERT INTO visits (path, hits, last) VALUES (?, 1, ?)
               ON CONFLICT (path) DO UPDATE
               SET hits = hits + 1, last = max(last, excluded.last)""",
            batch,
        )
```

### Files
```python file=problem.py
import os
import random
import signal
import sqlite3
import tempfile

from gymkit.spec import Problem

SCHEMA = "CREATE TABLE visits (path TEXT PRIMARY KEY NOT NULL, hits INTEGER NOT NULL, last INTEGER NOT NULL)"


def _limited(fn, seconds=20):
    def stop(*_):
        raise TimeoutError(f"still running after {seconds} s: is there one commit per visit?")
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


def reference(batches):
    rows, out = {}, []
    for batch in batches:
        if any(path is None or ts is None for path, ts in batch):
            out.append("IntegrityError")
        else:
            for path, ts in batch:
                hits, last = rows.get(path, (0, ts))
                rows[path] = (hits + 1, max(last, ts))
            out.append("ok")
        out.append([[p, *rows[p]] for p in sorted(rows)])
    return out


def call(module, args):
    (batches,) = args
    with tempfile.TemporaryDirectory() as folder:
        name = os.path.join(folder, "visits.db")
        db, other = sqlite3.connect(name), sqlite3.connect(name)
        try:
            db.execute(SCHEMA)
            db.commit()
            out = []
            for batch in batches:
                try:
                    _limited(lambda: module.record(db, [tuple(v) for v in batch]))
                    out.append("ok")
                except sqlite3.IntegrityError:
                    out.append("IntegrityError")
                out.append([list(r) for r in other.execute("SELECT path, hits, last FROM visits ORDER BY path")])
            return out
        finally:
            db.close()
            other.close()


def cases():
    rng = random.Random(6)
    big = [[f"/item/{rng.randrange(3000)}", rng.randrange(10**6)] for _ in range(200_000)]
    rows = [
        ([[["/", 10], ["/a", 11], ["/", 12]]], "one batch"),
        ([[["/", 10]], [["/", 12], ["/b", 13]]], "two batches"),
        ([[["/", 50]], [["/", 20], ["/", 30]]], "late visits don't move last back"),
        ([[["/", 10]], [["/", 20], ["/x", 21], [None, 22]], [["/", 30]]], "a bad row undoes its batch"),
        ([[["/it's", 1], ["/'; DROP TABLE visits; --", 2], ["/it's", 3], ['/"q"', 4]]], "quotes in paths"),
        ([[]], "empty batch"),
        ([big], "200k visits"),
    ]
    return [{"batches": b, "_name": n} for b, n in rows]


def build():
    return Problem(slug="count_visits", title="Count page visits in SQLite", difficulty="medium",
                   summary="sqlite3, upsert, transactions, parameters", params=["batches"], reference=reference,
                   functional_cases=cases, call=call)
```

### Editorial
The upsert moves the "does it exist?" question into the database, where checking and writing are one step. A `SELECT` followed by an `INSERT` or `UPDATE` needs two statements per visit, and two servers doing it at once lose counts.

`last = excluded.last` looks right until a delayed batch arrives and moves the timestamp back. `with db:` commits after the whole batch or rolls all of it back; calling `db.commit()` yourself at the end leaves a half-applied transaction open when an exception skips it.

PostgreSQL has the same statement; there you write `visits.hits + 1` and `greatest(visits.last, excluded.last)`.

## Joins, groups and windows
id: py_sql_queries
minutes: 8
summary: Aggregate per group, keep unmatched rows with LEFT JOIN, number rows with a window, and use one query instead of many.
concepts: GROUP BY, LEFT JOIN, window functions, indexes

```python
import sqlite3

db = sqlite3.connect(":memory:")
db.executescript("""
    CREATE TABLE sensors (name TEXT PRIMARY KEY);
    CREATE TABLE readings (sensor TEXT, at INTEGER, value REAL);
    CREATE INDEX by_sensor ON readings (sensor, at);
    INSERT INTO sensors VALUES ('a'), ('b'), ('c');
    INSERT INTO readings VALUES ('a', 1, 5), ('a', 2, 9), ('b', 1, 4), ('b', 3, 2);
""")

counts = db.execute("""
    SELECT s.name, COUNT(r.at), COUNT(CASE WHEN r.value > 4 THEN 1 END)
    FROM sensors s LEFT JOIN readings r ON r.sensor = s.name
    GROUP BY s.name ORDER BY s.name
""").fetchall()
assert counts == [("a", 2, 2), ("b", 2, 0), ("c", 0, 0)]    # LEFT JOIN keeps c

latest = db.execute("""
    WITH ranked AS (
        SELECT sensor, value,
               ROW_NUMBER() OVER (PARTITION BY sensor ORDER BY at DESC) AS n
        FROM readings
    )
    SELECT sensor, value FROM ranked WHERE n = 1 ORDER BY sensor
""").fetchall()

plan = db.execute("EXPLAIN QUERY PLAN SELECT * FROM readings WHERE sensor = 'a'").fetchone()
assert "by_sensor" in plan[-1]                  # uses the index, no full scan
print(latest)
```

The program prints `[('a', 9.0), ('b', 2.0)]`.

`COUNT(column)` skips `NULL`, so a sensor without readings counts 0. `CASE` without `ELSE` gives `NULL`, which turns `COUNT` into "count where". A window function computes over a group and keeps every row; `GROUP BY` collapses it.

`WITH` names a subquery so that a later one can use it. `COALESCE(x, 0)` replaces a `NULL`.

A loop that runs one query per sensor sends 500 queries for 500 sensors. Ask for all of them at once, and let the database return only the rows you need.

## Report the last good deploy
id: last_good_deploy
difficulty: hard
minutes: 30
concepts: SQL, joins, aggregation, one query

An on-call page shows, for every service, the version that last deployed successfully and how many attempts have failed since. The table has one row per attempt:

```sql
CREATE TABLE deploys (
    service TEXT NOT NULL,
    version TEXT NOT NULL,
    at      INTEGER NOT NULL,   -- unique within a service
    ok      INTEGER NOT NULL    -- 1 or 0
)
```

Write `report(db)`, which returns a list of tuples `(service, version, failures)` sorted by failures descending, then service:

- `version` belongs to the service's latest attempt with `ok = 1`. It is `None` if none succeeded.
- `failures` counts the attempts after that one. If none succeeded, it counts all attempts.
- Run **one** query, and fetch no more than one row per service. The grader counts both.

### Hints
- First find the time of the last success per service: `SELECT service, MAX(at) ... WHERE ok GROUP BY service`.
- `LEFT JOIN` that to `deploys`, so services without a success stay.
- `COUNT(CASE WHEN d.at > g.at OR g.at IS NULL THEN 1 END)` counts the failures. `MAX(CASE WHEN d.at = g.at THEN d.version END)` picks the version.

### Starter
```python
def report(db):
    rows = []
    for (service,) in db.execute("SELECT DISTINCT service FROM deploys"):
        attempts = db.execute("SELECT * FROM deploys WHERE service = ?", (service,)).fetchall()
        rows.append((service, attempts[-1][1], 0))
    return rows
```

### Solution
```python
def report(db):
    return db.execute("""
        WITH good AS (
            SELECT service, MAX(at) AS at FROM deploys WHERE ok GROUP BY service
        )
        SELECT d.service,
               MAX(CASE WHEN d.at = g.at THEN d.version END),
               COUNT(CASE WHEN d.at > g.at OR g.at IS NULL THEN 1 END) AS failures
        FROM deploys d LEFT JOIN good g ON g.service = d.service
        GROUP BY d.service
        ORDER BY failures DESC, d.service
    """).fetchall()
```

### Files
```python file=problem.py
import random
import sqlite3

from gymkit.spec import Problem

SCHEMA = "CREATE TABLE deploys (service TEXT NOT NULL, version TEXT NOT NULL, at INTEGER NOT NULL, ok INTEGER NOT NULL)"


def reference(deploys):
    state = {}
    for service, version, _, ok in sorted(deploys, key=lambda d: d[2]):
        old = state.get(service, (None, 0))
        state[service] = (version, 0) if ok else (old[0], old[1] + 1)
    return sorted(([s, v, n] for s, (v, n) in state.items()), key=lambda r: (-r[2], r[0]))


def call(module, args):
    (deploys,) = args
    db = sqlite3.connect(":memory:")
    try:
        db.execute(SCHEMA)
        db.executemany("INSERT INTO deploys VALUES (?, ?, ?, ?)", deploys)
        db.commit()
        queries, fetched = [], [0]

        def count_row(cursor, row):
            fetched[0] += 1
            return row

        db.row_factory = count_row
        db.set_trace_callback(queries.append)
        got = [list(r) for r in module.report(db)]
        db.set_trace_callback(None)
        if len(queries) > 1:
            raise AssertionError(f"ran {len(queries)} queries; one is enough")
        services = len({d[0] for d in deploys})
        if fetched[0] > services:
            raise AssertionError(f"fetched {fetched[0]} rows for {services} services; aggregate in SQL")
        return got
    finally:
        db.close()


def cases():
    rng = random.Random(9)
    big = [[f"svc{rng.randrange(400)}", f"v{i}", i, int(rng.random() < 0.3)] for i in range(40_000)]
    rng.shuffle(big)
    rows = [
        ([["api", "1", 1, 1], ["api", "2", 2, 0], ["db", "7", 1, 1]], "one failure since"),
        ([["api", "1", 1, 0], ["api", "2", 2, 0]], "never succeeded"),
        ([["api", "1", 1, 0], ["api", "2", 2, 1], ["api", "3", 3, 0], ["api", "4", 4, 1]], "failures before a success don't count"),
        ([["b", "10", 5, 1], ["b", "9", 9, 1], ["a", "3", 3, 1], ["a", "2", 2, 0]], "latest by time, not by version or row order"),
        ([["c", "1", 1, 0], ["a", "1", 1, 0], ["b", "1", 1, 1], ["b", "2", 2, 0], ["b", "3", 3, 0]], "sort by failures, then name"),
        ([["a", "5", 1, 1], ["b", "6", 1, 0], ["b", "4", 0, 1]], "same time in two services"),
        ([], "no deploys"),
        (big, "40k attempts, 400 services"),
    ]
    return [{"deploys": d, "_name": n} for d, n in rows]


def build():
    return Problem(slug="last_good_deploy", title="Report the last good deploy", difficulty="hard",
                   summary="SQL, joins, aggregation, one query", params=["deploys"], reference=reference,
                   functional_cases=cases, call=call)
```

### Editorial
Split the question. The `good` subquery finds one time per service, and the outer query compares every attempt with it. In a group, exactly one row has `d.at = g.at`, so `MAX(CASE ...)` picks that row's version; without a success the comparison is `NULL` everywhere and so is the result.

An inner join would drop services that never succeeded, the ones the page exists for. `MAX(version)` isn't the latest version either: text sorts `"9"` after `"10"`.

The starter runs one query per service. Each is fast on your laptop, but with a database across the network, 400 services at 2 ms each take most of a second. This pattern has a name, *N+1 queries*, and object-relational mappers produce it easily. An index on `(service, at)` helps this report on a large table.

# 13 · Concurrency
Threads, processes and `asyncio`: which one helps, and how to bound, cancel, share and batch work.

## Threads and queues
id: py_concurrency
minutes: 8
summary: What the GIL allows, locks for shared state and a queue between threads.
concepts: threading, Lock, queue.Queue, GIL

```python
import queue
import threading
import time


def main():
    jobs, done, lock = queue.Queue(), [], threading.Lock()

    def worker():
        while (item := jobs.get()) is not None: # None is the stop signal
            time.sleep(0.01)                    # stands in for a blocking call
            with lock:
                done.append(item * 10)

    threads = [threading.Thread(target=worker) for _ in range(4)]
    for t in threads:
        t.start()
    for item in range(20):
        jobs.put(item)
    for _ in threads:
        jobs.put(None)                          # one per worker
    for t in threads:
        t.join()
    assert sorted(done) == [i * 10 for i in range(20)]
    print(len(done), "jobs on", len(threads), "threads")


main()
```

The program prints `20 jobs on 4 threads`, in about 50 ms instead of 200 ms. Run it with Python on your computer: a browser page can't start threads.

In standard CPython, the global interpreter lock (GIL) lets one thread run Python code at a time. A thread that waits for a socket, a disk or `sleep` releases it, so threads speed up waiting, not computing.

| Work | Tool |
|---|---|
| Many blocking calls (HTTP, disk, a database driver) | threads |
| Pure Python computation | processes |
| Thousands of open connections | `asyncio` |

Threads share memory. `n += 1` reads, adds and writes, and another thread can run in between, so guard it with a `Lock`. Handing work over through a `queue.Queue` avoids most locks: `get` waits for an item and gives it to exactly one thread.

An exception in a worker ends that thread only. The main program doesn't notice, so catch it and store it.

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

## Thread and process pools
id: py_pools
minutes: 6
summary: concurrent.futures runs the worker pattern for you and carries exceptions back.
concepts: ThreadPoolExecutor, ProcessPoolExecutor, futures, pickling

```python
import hashlib
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor, as_completed


def digest(n):                                  # computing: worth a process
    return hashlib.sha256(str(n).encode() * 10_000).hexdigest()[:8]


def lookup(n):                                  # waiting: worth a thread
    if n == 3:
        raise KeyError(n)
    return n * n


if __name__ == "__main__":                      # required: child processes may import this file
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = {pool.submit(lookup, n): n for n in range(5)}
        ok, failed = {}, []
        for f in as_completed(futures):         # in the order they finish
            try:
                ok[futures[f]] = f.result()     # raises what the job raised
            except KeyError:
                failed.append(futures[f])
    with ProcessPoolExecutor(max_workers=2) as pool:
        hashes = list(pool.map(digest, range(8), chunksize=4))   # in input order
    assert len(hashes) == 8 and hashes[0] == digest(0)
    print(sorted(ok.items()), failed)
```

The program prints `[(0, 0), (1, 1), (2, 4), (4, 16)] [3]`.

This one needs Python on your computer too. The `with` block waits for all jobs. If you never call `result()`, a job's exception is lost.

Processes don't share memory. Arguments and results are pickled and copied, so lambdas, locks and open files can't be sent, and tiny jobs cost more to send than to run. `chunksize` sends several at a time.

## Coroutines and tasks
id: py_asyncio
minutes: 7
summary: async, await, gather and semaphores: many waiting jobs on one thread.
concepts: asyncio, coroutines, tasks, gather, Semaphore

```python
import asyncio


async def fetch(url, log):
    log.append(f"start {url}")
    await asyncio.sleep(0.01)                   # stands in for network I/O
    log.append(f"end {url}")
    return len(url)


async def main():
    log = []
    assert await asyncio.gather(fetch("a", log), fetch("bb", log)) == [1, 2]
    assert log[:2] == ["start a", "start bb"]   # both started before either ended

    log.clear()
    one_at_a_time = asyncio.Semaphore(1)

    async def polite(url):
        async with one_at_a_time:               # waits here if the limit is reached
            return await fetch(url, log)

    async with asyncio.TaskGroup() as tg:       # waits for its tasks; cancels the rest if one fails
        tasks = [tg.create_task(polite(u)) for u in ["x", "yy"]]
    print([t.result() for t in tasks], log)


asyncio.run(main())
```

The program prints `[1, 2] ['start x', 'end x', 'start yy', 'end yy']`.

Calling an `async def` function creates a coroutine and runs nothing. `await` runs it and waits; `create_task` starts it alongside the current code.

A task can only pause at an `await`. Code between two awaits is never interrupted by another task, so it needs no lock. The other side of that: `time.sleep` or a long loop stops **every** task. Move blocking calls to a thread with `await asyncio.to_thread(fn)`.

`TaskGroup` needs Python 3.11. With `gather`, the other calls keep running when one fails.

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

## Worker tasks on a queue
id: py_async_queue
minutes: 6
summary: A fixed number of worker tasks, a bounded queue for back-pressure, join and cancellation.
concepts: asyncio.Queue, task_done, join, cancel

```python
import asyncio


async def main():
    q = asyncio.Queue(maxsize=2)                # put waits while two items are queued
    total, longest = 0, 0

    async def worker():
        nonlocal total
        while True:
            n = await q.get()
            try:
                await asyncio.sleep(0.001)
                total += 100 // n
            except ZeroDivisionError:
                pass                            # one bad item must not end the worker
            finally:
                q.task_done()                   # once per get, whatever happened

    workers = [asyncio.create_task(worker()) for _ in range(3)]
    for n in [1, 2, 0, 4, 5]:
        await q.put(n)
        longest = max(longest, q.qsize())
    await q.join()                              # until every item is marked done
    for w in workers:
        w.cancel()
    await asyncio.gather(*workers, return_exceptions=True)   # wait for the cancellations
    assert longest <= 2 and all(w.cancelled() for w in workers)
    print(total)


asyncio.run(main())
```

The program prints `195`.

Three workers mean at most three items in progress, however many are queued. `maxsize` slows the producer down to the workers' speed instead of filling memory; this is called back-pressure.

If one `get` has no matching `task_done`, `join` waits forever. The `finally` makes sure of it. Items that workers add to the queue count too, which suits work that discovers more work. A worker that adds to a **bounded** queue can deadlock, though: when it is full, all workers may be waiting to put.

Keep a reference to every task you create. The event loop holds only a weak one, and a forgotten task can disappear.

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

## Timeouts and cancellation
id: py_cancel
minutes: 7
summary: Limit how long you wait, take the first finished task and clean up the others.
concepts: asyncio.timeout, asyncio.wait, CancelledError

```python
import asyncio


async def job(name, delay, log):
    try:
        await asyncio.sleep(delay)
        return name
    except asyncio.CancelledError:
        log.append(f"{name} cancelled")
        raise                                   # let the cancellation finish


async def main():
    log = []
    try:
        async with asyncio.timeout(0.01):       # cancels the body when time is up
            await job("slow", 5, log)
    except TimeoutError:
        log.append("gave up")

    tasks = {asyncio.create_task(job("quick", 0.01, log)), asyncio.create_task(job("late", 5, log))}
    done, pending = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
    log.append(done.pop().result())
    for t in pending:
        t.cancel()                              # a request, not the end
    await asyncio.gather(*pending, return_exceptions=True)
    print(log)


asyncio.run(main())
```

The program prints `['slow cancelled', 'gave up', 'quick', 'late cancelled']`.

`cancel()` makes the task's current `await` raise `CancelledError`. The task then runs its `except` and `finally` blocks, and only after you have awaited it are its connections really closed.

`asyncio.wait` returns finished tasks without raising. Ask each one with `task.exception()` or `task.result()`. With `timeout=`, it returns an empty `done` set when time runs out. For several rounds of waiting, compute one deadline from `loop.time()` and pass what is left; a new timeout per round adds up.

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

## Share one running task
id: py_shared_task
minutes: 6
summary: Several waiters on one task, shield, and running code when a task ends.
concepts: tasks, shield, done callbacks

```python
import asyncio


async def main():
    runs = 0

    async def load():
        nonlocal runs
        runs += 1
        await asyncio.sleep(0.02)
        return "config"

    task = asyncio.create_task(load())
    task.add_done_callback(lambda t: ended.append(t.result()))
    ended = []

    async def waiter():
        return await asyncio.shield(task)       # cancelling the waiter spares the task

    a, b = asyncio.create_task(waiter()), asyncio.create_task(waiter())
    await asyncio.sleep(0)                      # let both start waiting
    a.cancel()
    got = await asyncio.gather(a, b, return_exceptions=True)
    assert isinstance(got[0], asyncio.CancelledError)
    print(got[1], runs, ended, await task)      # a finished task can be awaited again


asyncio.run(main())
```

The program prints `config 1 ['config'] config`.

A task is a value: store it in a dict, await it from many places, and everyone gets the same result or the same exception.

Cancelling a task that awaits another task directly cancels both. `asyncio.shield` puts something in between that takes the cancellation, and the inner task runs on. Done callbacks run on the next turn of the event loop, after the task has ended for any reason.

## Collapse duplicate requests
id: single_flight
difficulty: hard
minutes: 30
concepts: asyncio, tasks, shield, cache stampede

When a popular cache entry expires, a thousand requests ask the database for the same row at once. Write `class SingleFlight` so that only one of them does:

- `await flights.do(key, fn)` calls the async function `fn()` and returns its result.
- If a call for the same `key` is already running, don't call `fn`. Wait for the running call and return its result.
- If the running call raises, every waiter gets the exception.
- Once a call has ended, in either way, the next `do` for that key runs `fn` again. This is not a cache.
- Different keys run independently.
- Cancelling one waiter, even the first, must not affect the others.

### Hints
- Keep a dict from key to the running `asyncio.Task`.
- `await asyncio.shield(task)` lets a waiter be cancelled without cancelling the task.
- Remove the key in a done callback on the task, not in the waiter, which may be gone by then.

### Starter
```python
import asyncio


class SingleFlight:
    async def do(self, key, fn):
        return await fn()
```

### Solution
```python
import asyncio


class SingleFlight:
    def __init__(self):
        self.running = {}

    async def do(self, key, fn):
        task = self.running.get(key)
        if task is None:
            task = asyncio.create_task(fn())
            self.running[key] = task
            task.add_done_callback(lambda _: self.running.pop(key, None))
        return await asyncio.shield(task)
```

### Files
```python file=problem.py
import asyncio

from gymkit.spec import Problem


def reference(steps):
    """Replay the steps on a plain model: per key, the waiting callers and the run's number."""
    out, runs, flight, alive = {}, {}, {}, set()
    for op, *a in steps:
        if op == "call":
            who, key = a
            if key not in flight:
                runs[key] = runs.get(key, 0) + 1
                flight[key] = []
            flight[key].append(who)
            alive.add(who)
            out[who] = "still waiting"
        elif op == "cancel":
            if a[0] in alive:
                out[a[0]] = "cancelled"
                alive.discard(a[0])
        else:
            for who in flight.pop(a[0], []):
                if who in alive:
                    out[who] = f"{a[0]} run {runs[a[0]]}" if op == "finish" else "ConnectionError"
                    alive.discard(who)
    return [out, runs]


async def _replay(module, steps):
    flights = module.SingleFlight()
    runs, gates, callers = {}, {}, {}

    def make(key):
        async def fn():
            runs[key] = n = runs.get(key, 0) + 1
            gate = asyncio.get_running_loop().create_future()
            gates.setdefault(key, []).append(gate)
            await gate
            return f"{key} run {n}"
        return fn

    async def settle():
        for _ in range(10):
            await asyncio.sleep(0)

    for op, *a in steps:
        if op == "call":
            callers[a[0]] = asyncio.create_task(flights.do(a[1], make(a[1])))
        elif op == "cancel":
            callers[a[0]].cancel()
        else:
            for gate in gates.pop(a[0], []):
                if gate.done():
                    continue
                if op == "finish":
                    gate.set_result(None)
                else:
                    gate.set_exception(ConnectionError(a[0]))
        await settle()

    out = {}
    for who, task in callers.items():
        if not task.done():
            out[who] = "still waiting"
            task.cancel()
        elif task.cancelled():
            out[who] = "cancelled"
        elif task.exception() is not None:
            out[who] = type(task.exception()).__name__
        else:
            out[who] = task.result()
    await settle()
    return [out, runs]


def call(module, args):
    async def main():
        asyncio.get_running_loop().set_exception_handler(lambda *_: None)
        return await _replay(module, args[0])
    return asyncio.run(main())


def cases():
    c = lambda who, key="row": ["call", who, key]
    rows = [
        ([c("a"), ["finish", "row"]], "one call"),
        ([c("a"), c("b"), c("c"), ["finish", "row"]], "three callers, one run"),
        ([c("a"), ["finish", "row"], c("b"), ["finish", "row"]], "not a cache"),
        ([c("a", "x"), c("b", "y"), c("c", "x"), ["finish", "y"], ["finish", "x"]], "keys are independent"),
        ([c("a"), c("b"), ["fail", "row"]], "everyone gets the exception"),
        ([c("a"), ["fail", "row"], c("b"), ["finish", "row"]], "a failure is not remembered"),
        ([c("a"), c("b"), ["cancel", "b"], c("c"), ["finish", "row"]], "a later waiter is cancelled"),
        ([c("a"), c("b"), ["cancel", "a"], c("c"), ["finish", "row"]], "the first caller is cancelled"),
        ([c("a"), ["cancel", "a"], c("b"), ["finish", "row"], c("d"), ["finish", "row"]], "all waiters gone, the call goes on"),
    ]
    return [{"steps": s, "_name": n} for s, n in rows]


def build():
    return Problem(slug="single_flight", title="Collapse duplicate requests", difficulty="hard",
                   summary="asyncio, tasks, shield, cache stampede", params=["steps"], reference=reference,
                   functional_cases=cases, call=call)
```

### Editorial
Checking the dict and storing the task happen with no `await` in between, so two callers can't both find the key missing. That's the whole synchronization.

Running `fn` in a task of its own, instead of inside the first caller, is what makes cancellation safe. If the first caller did the work, a browser that closes its connection would fail everyone else. Each waiter awaits through `shield`, and the done callback removes the key even when every waiter has left.

The name comes from Go's `singleflight` package. In front of a cache it turns a stampede into one query. Across several servers you need a lock in the cache itself, or refresh entries shortly before they expire.

## Timers and futures
id: py_futures
minutes: 6
summary: Hand out a future now and fill it in later; schedule and cancel a callback.
concepts: Future, call_later, event loop

```python
import asyncio


class Doorbell:
    """wait() returns after the next ring, or False after `seconds`."""

    def __init__(self, seconds):
        self.seconds = seconds
        self.waiting = []
        self.timer = None

    async def wait(self):
        loop = asyncio.get_running_loop()
        fut = loop.create_future()              # an empty box for a result
        self.waiting.append(fut)
        if self.timer is None:
            self.timer = loop.call_later(self.seconds, self.settle, False)
        return await fut

    def settle(self, value=True):
        self.timer.cancel()                     # harmless if it has just fired
        self.timer = None
        waiting, self.waiting = self.waiting, []
        for fut in waiting:
            if not fut.done():                  # a cancelled waiter's future is done
                fut.set_result(value)


async def main():
    bell = Doorbell(0.02)
    waits = asyncio.gather(bell.wait(), bell.wait())
    await asyncio.sleep(0)
    bell.settle()
    print(await waits, await bell.wait())


asyncio.run(main())
```

The program prints `[True, True] False`.

A coroutine produces its own result. A future gets its result from somewhere else: `set_result` or `set_exception`, once. That lets one piece of code answer many callers.

`call_later` runs a plain function on the event loop and returns a handle to cancel it. Cancel a timer when its reason is gone, or it fires into the next round.

## Batch requests to a model server
id: micro_batcher
difficulty: hard
minutes: 40
concepts: asyncio, futures, timers, dynamic batching

A GPU runs 32 prompts almost as fast as one, but clients send them one at a time. Write `Batcher(run_batch, max_size, max_wait_ms)`, which groups them:

- `await batcher.submit(item)` returns the result for that item.
- `await run_batch(items)` takes a list and returns a list of results in the same order.
- Send a batch as soon as it holds `max_size` items. Otherwise send it `max_wait_ms` after its **first** item arrived, whatever its size.
- Items keep their arrival order. The next batch collects while earlier batches are still running.
- If `run_batch` raises, every `submit` in that batch raises the same exception. Later batches are not affected.

### Hints
- `submit` appends `(item, future)` to a list and awaits the future.
- Start a `loop.call_later` timer when the first item of a batch arrives. Cancel it when the batch leaves early, or it cuts the next batch short.
- To send a batch, swap the list for a new one and start a task that calls `run_batch` and fills the futures.

### Starter
```python
import asyncio


class Batcher:
    def __init__(self, run_batch, max_size, max_wait_ms):
        self.run_batch = run_batch

    async def submit(self, item):
        [result] = await self.run_batch([item])
        return result
```

### Solution
```python
import asyncio


class Batcher:
    def __init__(self, run_batch, max_size, max_wait_ms):
        self.run_batch = run_batch
        self.max_size = max_size
        self.max_wait = max_wait_ms / 1000
        self.pending = []
        self.timer = None
        self.tasks = set()

    async def submit(self, item):
        loop = asyncio.get_running_loop()
        future = loop.create_future()
        self.pending.append((item, future))
        if len(self.pending) >= self.max_size:
            self._send()
        elif self.timer is None:
            self.timer = loop.call_later(self.max_wait, self._send)
        return await future

    def _send(self):
        if self.timer is not None:
            self.timer.cancel()
            self.timer = None
        batch, self.pending = self.pending, []
        task = asyncio.create_task(self._run(batch))
        self.tasks.add(task)
        task.add_done_callback(self.tasks.discard)

    async def _run(self, batch):
        try:
            results = await self.run_batch([item for item, _ in batch])
        except Exception as e:
            for _, future in batch:
                if not future.done():
                    future.set_exception(e)
            return
        for (_, future), result in zip(batch, results, strict=True):
            if not future.done():
                future.set_result(result)
```

### Files
```python file=problem.py
import asyncio

from gymkit.spec import Problem


def _expected_batches(arrivals, max_size, max_wait_ms):
    batches, current, first = [], [], 0
    for ms, item in arrivals:
        if current and ms - first >= max_wait_ms:
            batches.append(current)
            current = []
        if not current:
            first = ms
        current.append(item)
        if len(current) == max_size:
            batches.append(current)
            current = []
    return batches + ([current] if current else [])


def reference(arrivals, max_size, max_wait_ms, run_ms):
    batches = _expected_batches(arrivals, max_size, max_wait_ms)
    bad = {item for b in batches if any(x < 0 for x in b) for item in b}
    results = [[item, "ValueError" if item in bad else item * 10] for _, item in arrivals]
    return [results, batches, "in time"]


def call(module, args):
    arrivals, max_size, max_wait_ms, run_ms = args
    batches = []

    async def run_batch(items):
        batches.append(list(items))
        await asyncio.sleep(run_ms / 1000)
        if any(x < 0 for x in items):
            raise ValueError("bad item")
        return [x * 10 for x in items]

    async def main():
        loop = asyncio.get_running_loop()
        loop.set_exception_handler(lambda *_: None)
        batcher = module.Batcher(run_batch, max_size, max_wait_ms)
        start, tasks = loop.time(), []
        for ms, item in arrivals:
            delay = start + ms / 1000 - loop.time()
            if delay > 0:
                await asyncio.sleep(delay)
            tasks.append(asyncio.create_task(batcher.submit(item)))
            await asyncio.sleep(0)
        # Everything must be answered soon after the last batch may leave. A batch
        # that is full doesn't wait, so a long max_wait_ms must not show up here.
        full = _expected_batches(arrivals, max_size, max_wait_ms)
        wait = max_wait_ms if full and len(full[-1]) < max_size else 0
        done, late = await asyncio.wait(tasks, timeout=(wait + run_ms) / 1000 + 1) if tasks else (set(), set())
        for t in late:
            t.cancel()
        results = []
        for (_, item), t in zip(arrivals, tasks):
            if t in late:
                results.append([item, "no answer"])
            elif t.exception() is not None:
                results.append([item, type(t.exception()).__name__])
            else:
                results.append([item, t.result()])
        return [results, batches, "late" if late else "in time"]

    return asyncio.run(main())


def cases():
    at = lambda *pairs: [list(p) for p in pairs]
    together = lambda n: [[0, i] for i in range(1, n + 1)]
    rows = [
        (together(4), 4, 5000, 5, "a full batch doesn't wait"),
        (together(3), 8, 60, 5, "a small batch leaves after max_wait_ms"),
        (together(10), 4, 60, 5, "two full batches and a rest"),
        (at((0, 1), (0, 2), (0, 3), (200, 4), (400, 5)), 3, 300, 5, "an old timer must not cut the next batch"),
        (at((0, 1), (130, 2), (260, 3), (390, 4)), 9, 200, 5, "the wait starts at the first item"),
        (together(12), 2, 5000, 300, "batches overlap"),
        (at((0, 1), (0, -2), (0, 3), (0, 4)), 2, 5000, 5, "a failure stays in its batch"),
        (together(1), 1, 5000, 5, "batches of one"),
    ]
    return [{"arrivals": a, "max_size": s, "max_wait_ms": w, "run_ms": r, "_name": n} for a, s, w, r, n in rows]


def build():
    return Problem(slug="micro_batcher", title="Batch requests to a model server", difficulty="hard",
                   summary="asyncio, futures, timers, dynamic batching",
                   params=["arrivals", "max_size", "max_wait_ms", "run_ms"],
                   reference=reference, functional_cases=cases, call=call)
```

### Editorial
Two events end a batch: the last free place and the timer. Both go through `_send`, which cancels the timer first. Without that, the timer of a batch that left early fires during the next one and sends it too soon. Restarting the timer for every new item is the opposite mistake: under steady traffic the first caller waits far longer than promised.

`_send` takes the list and leaves a new one, so items that arrive during `run_batch` join the next batch. The `if not future.done()` checks matter in production: a client that gives up cancels its future, and setting a result on it raises `InvalidStateError`, which would leave the rest of the batch unanswered.

`max_size` and `max_wait_ms` trade latency for throughput. Inference servers for language models go a step further and add new requests to a batch while it is generating (*continuous batching*).

# 14 · Modules, tests and debugging
Organize code into modules, write tests that catch real bugs and fix code that isn't yours.

## Modules, packages and the command line
id: py_testing
minutes: 9
summary: How imports find code, one virtual environment per project, and a script with arguments and logging.
concepts: modules, packages, venv, argparse, logging

A file is a module; a directory of modules is a package. Python looks for them in the script's directory, the standard library and the installed packages.

```text
shop/
  pyproject.toml          # name, version, dependencies
  src/shop/__init__.py    # makes shop a package
  src/shop/prices.py      # from shop.prices import parse_cents
  tests/test_prices.py
```

```sh
python3 -m venv .venv && source .venv/bin/activate
python -m pip install -e . pytest
```

A command-line program parses its arguments, logs to stderr and returns an exit code:

```python
import argparse
import logging

log = logging.getLogger("resize")


def parse(argv):
    p = argparse.ArgumentParser(prog="resize")
    p.add_argument("files", nargs="+")
    p.add_argument("--width", type=int, default=800)
    p.add_argument("-v", "--verbose", action="store_true")
    return p.parse_args(argv)


def main(argv=None):
    args = parse(argv)                          # None means sys.argv[1:]
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.WARNING)
    for name in args.files:
        log.debug("resizing %s to %d", name, args.width)   # formatted only if it is shown
    return 0


assert main(["a.png", "b.png", "--width", "640"]) == 0
print(parse(["a.png", "-v"]))
```

The program prints `Namespace(files=['a.png'], width=800, verbose=True)`.

In a real script the last lines are `if __name__ == "__main__": sys.exit(main())`. Taking `argv` as a parameter lets a test call `main` directly.

To run another program, use `subprocess.run(["git", "status"], capture_output=True, text=True, timeout=10)` and read `returncode` and `stdout` from the result. The list goes to the program without a shell, so file names with spaces or `;` are safe. `check=True` turns a failing exit code into an exception.

## Tests that find bugs
id: py_mutants
minutes: 6
summary: Where bugs hide, what to assert, and how to judge a test by breaking the code.
concepts: pytest, boundaries, fakes, mutation testing

```python
def parse_cents(text):
    """'12.34' -> 1234. Raises ValueError for anything else."""
    whole, dot, frac = text.partition(".")
    if not (whole.isascii() and whole.isdecimal()) or (dot and not (len(frac) == 2 and frac.isdecimal())):
        raise ValueError(f"bad amount {text!r}")
    return int(whole) * 100 + int(frac or 0)


def check(parse):
    for raw, want in [("12.34", 1234), ("0.05", 5), ("7", 700)]:
        assert parse(raw) == want, raw
    for raw in ["", ".50", "1.5", "1.234", "-1.00"]:
        try:
            parse(raw)
        except ValueError:
            continue
        raise AssertionError(f"accepted {raw!r}")


def by_float(text):                             # a plausible wrong version
    return int(float(text) * 100)


check(parse_cents)
try:
    check(by_float)
except AssertionError as e:
    print("caught:", e)
```

The program prints `caught: accepted '.50'`.

With pytest, put each check in a function whose name starts with `test_`; `pytest.mark.parametrize` and `with pytest.raises(ValueError):` replace the loops. Test these places first:

- **Boundaries.** Empty, one item, exactly at a limit, one past it.
- **The whole result.** `len(out) == 3` passes with three wrong items.
- **Side effects.** Is the caller's list unchanged? Are files closed?
- **Errors.** The documented exception, not another one.

Pass in what is slow or random, such as the clock or an HTTP client, so a test can use a fake.

To judge a test, break the code on purpose. If every test still passes, nobody would notice that bug.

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

## Read a traceback, find the cause
id: py_debugging
minutes: 7
summary: Tracebacks, breakpoint, and five Python traps that survive code review.
concepts: debugging, tracebacks, pdb, mutable defaults, late binding

```python
import traceback


def load(rows, seen=[]):                        # one list for all calls
    seen.extend(rows)
    return seen


first = load(["a"])
assert load(["b"]) == ["a", "b"] and first == ["a", "b"]

adders = [lambda x: x + n for n in (1, 2, 3)]
assert [f(0) for f in adders] == [3, 3, 3]      # n is read when the lambda runs
adders = [lambda x, n=n: x + n for n in (1, 2, 3)]
assert [f(0) for f in adders] == [1, 2, 3]

ages = {"ann": 31, "bob": 12}
try:
    for name in ages:
        if ages[name] < 18:
            del ages[name]
        ages.pop("ann", None)
except RuntimeError as e:
    last = traceback.format_exc().splitlines()[-1]
print(last)
```

The program prints `RuntimeError: dictionary changed size during iteration`.

Read a traceback from the bottom: the last line says what went wrong, the lines above it where, with your own code usually a few frames up. Then make the input smaller until one line is left to explain. `breakpoint()` stops the program there: `p expr` prints, `n` steps, `u` goes up to the caller, `c` continues.

| Trap | Fix |
|---|---|
| `def f(x, acc=[])` | `acc=None`, create the list inside |
| a lambda in a loop | bind the value: `lambda x, n=n: ...` |
| deleting while iterating | loop over `list(d)`, or build a new dict |
| `xs = xs.sort()` | `xs.sort()` alone, or `sorted(xs)` |
| `[[0] * 3] * 2` | `[[0] * 3 for _ in range(2)]`; the first version repeats one row |

`python -X dev` turns on extra warnings, such as files that were never closed.

## Fix the usage report
id: fix_usage_report
difficulty: medium
minutes: 25
concepts: debugging, mutable defaults, closures, iteration

This report passed its one test and then went wrong in production. Fix it. There are **five** bugs; the structure is fine, so change as little as you can.

What `solve(events, min_events, limits)` should do:

- `events` is a list of `[user, ms]`. Group the durations by user, and drop users with fewer than `min_events` events.
- For each remaining user return `[user, median, over]`, sorted by user.
- `median` is the element at index `n // 2` of the user's `n` sorted durations.
- `over` has one number per entry of `limits`: how many durations are greater than that limit.
- Calls don't influence each other, and `events` isn't modified.

`solve([["b", 5], ["a", 30], ["a", 10], ["a", 20]], 2, [15, 25])` gives `[["a", 20, [2, 1]]]`.

### Hints
- Call it twice with the same events. Is the second result the same?
- Print what each function returns for a tiny input. One of them returns the same function several times.
- What does `list.sort` return?

### Starter
```python
def group(events, groups={}):
    for user, ms in events:
        groups.setdefault(user, []).append(ms)
    return groups


def drop_rare(groups, min_events):
    for user in groups:
        if len(groups[user]) < min_events:
            del groups[user]
    return groups


def make_checks(limits):
    checks = []
    for limit in limits:
        checks.append(lambda ms: ms > limit)
    return checks


def solve(events, min_events, limits):
    groups = drop_rare(group(events), min_events)
    checks = make_checks(limits)
    report = []
    for user, durations in groups.items():
        durations = durations.sort()
        median = durations[len(durations) // 2]
        report.append([user, median, [sum(check(ms) for ms in durations) for check in checks]])
    return report
```

### Solution
```python
def group(events):
    groups = {}
    for user, ms in events:
        groups.setdefault(user, []).append(ms)
    return groups


def drop_rare(groups, min_events):
    return {user: ds for user, ds in groups.items() if len(ds) >= min_events}


def make_checks(limits):
    checks = []
    for limit in limits:
        checks.append(lambda ms, limit=limit: ms > limit)
    return checks


def solve(events, min_events, limits):
    groups = drop_rare(group(events), min_events)
    checks = make_checks(limits)
    report = []
    for user, durations in sorted(groups.items()):
        durations.sort()
        median = durations[len(durations) // 2]
        report.append([user, median, [sum(check(ms) for ms in durations) for check in checks]])
    return report
```

### Tests
```python
solve([["b", 5], ["a", 30], ["a", 10], ["a", 20]], 2, [15, 25]) == [["a", 20, [2, 1]]]
solve([["b", 5], ["a", 30], ["a", 10], ["a", 20]], 1, []) == [["a", 20, []], ["b", 5, []]]
solve([["a", 1]], 1, [0]) == [["a", 1, [1]]]
solve([["a", 1]], 1, [0]) == [["a", 1, [1]]]
solve([], 1, [5]) == []
solve([["z", 4], ["y", 3], ["x", 2]], 1, [2, 3]) == [["x", 2, [0, 0]], ["y", 3, [1, 0]], ["z", 4, [1, 1]]]
solve([["a", 9], ["b", 1], ["c", 1]], 2, [1]) == []
solve([["a", 5], ["a", 5], ["a", 5], ["a", 1]], 4, [5, 4, 0]) == [["a", 5, [0, 3, 4]]]
```

### Editorial
| Bug | Symptom |
|---|---|
| `groups={}` as a default | the second call still has the first call's events |
| `del` while iterating | `RuntimeError`, or a skipped user, only when somebody is dropped |
| `lambda ms: ms > limit` | every column shows the count for the last limit |
| `durations = durations.sort()` | `TypeError`: `None` has no length |
| no sort by user | rows in order of first appearance, which looked right in the test |

Only one of these fails loudly on a simple input. The first is the worst: every single-call test passes. A linter finds two of them without running anything: `ruff check --select B` reports the mutable default (B006) and the loop variable in the lambda (B023).

# 15 · Performance and memory
Profile first, remove quadratic work and store numbers compactly.

## Measure before you optimize
id: py_profiling
minutes: 7
summary: Time a call, find the slow line with cProfile and check how cost grows with the input.
concepts: timeit, cProfile, complexity, perf_counter

```python
import cProfile
import io
import pstats
import timeit


def slow(items, banned):                        # banned is a list
    return [x for x in items if x not in banned]


def fast(items, banned):
    banned = set(banned)
    return [x for x in items if x not in banned]


items, banned = list(range(3000)), list(range(0, 6000, 2))
assert slow(items, banned) == fast(items, banned)
a = min(timeit.repeat(lambda: slow(items, banned), number=1, repeat=3))
b = min(timeit.repeat(lambda: fast(items, banned), number=1, repeat=3))
assert a > 10 * b

prof = cProfile.Profile()
prof.runcall(slow, items, banned)
text = io.StringIO()
pstats.Stats(prof, stream=text).sort_stats("cumulative").print_stats(5)
print("slow" in text.getvalue(), "fast" in text.getvalue())
```

The program prints `True False`.

Run a whole script under the profiler with `python -m cProfile -s cumulative app.py`. `tottime` is the time in the function itself, `cumtime` includes what it calls. For a running process, the third-party `py-spy top --pid N` samples without restarting it.

Double the input and time it again. Twice the time is linear, four times is quadratic, and a quadratic loop is worth more than any fine-tuning. The usual causes:

| Slow inside a loop | Instead |
|---|---|
| `x in some_list` | a set or dict |
| `some_list.pop(0)`, `insert(0, x)` | `deque` |
| `out = out + [x]` | `out.append(x)` |
| `sum(window)`, `max(window)`, `sorted(xs)` | keep a running value |

## Speed up a slow report
id: speed_up_report
difficulty: medium
minutes: 25
concepts: profiling, complexity, set, deque, running totals

This function is correct. On a day's traffic it runs for minutes. Make it fast without changing any result.

`solve(events, blocked, k)`: `events` is a list of `[user, bytes]` in order. Skip events of blocked users. For every other event, append `[user, total]`, where `total` is the sum of bytes over the last `k` events that weren't skipped, including this one.

There can be 200 000 events and 20 000 blocked users, with `k = 10 000`. It must finish in a second or two. Fixing only the first slow line you see isn't enough.

### Hints
- Count the work per event for each line. Four of them do more than a constant amount.
- `user in blocked` scans a list.
- When the window moves by one, the sum changes by one value in and at most one value out.

### Starter
```python
def solve(events, blocked, k):
    queue = list(events)
    window = []
    out = []
    while queue:
        user, size = queue.pop(0)
        if user in blocked:
            continue
        window = window + [size]
        if len(window) > k:
            window = window[1:]
        out.append([user, sum(window)])
    return out
```

### Solution
```python
from collections import deque


def solve(events, blocked, k):
    blocked = set(blocked)
    window, total, out = deque(), 0, []
    for user, size in events:
        if user in blocked:
            continue
        window.append(size)
        total += size
        if len(window) > k:
            total -= window.popleft()
        out.append([user, total])
    return out
```

### Files
```python file=problem.py
import random
import signal
from collections import deque

from gymkit.spec import Problem


def _limited(fn, seconds=6):
    def stop(*_):
        raise TimeoutError(f"still running after {seconds} s: which line does work that grows with the input?")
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


def reference(events, blocked, k):
    blocked = set(blocked)
    window, total, out = deque(), 0, []
    for user, size in events:
        if user not in blocked:
            window.append(size)
            total += size
            if len(window) > k:
                total -= window.popleft()
            out.append([user, total])
    return out


def call(module, args):
    return _limited(lambda: module.solve(*args))


def big(seed, n=200_000):
    rng = random.Random(seed)
    blocked = [f"bot{i}" for i in range(20_000)]
    events = [[rng.choice(blocked) if rng.random() < 0.1 else f"user{rng.randrange(50_000)}", rng.randrange(1, 10**6)]
              for _ in range(n)]
    return {"events": events, "blocked": blocked, "k": 10_000}


def cases():
    e = [["a", 5], ["b", 7], ["a", 1], ["c", 2], ["b", 4]]
    rows = [(e, [], 2, "window of 2"), (e, ["b"], 2, "blocked events don't enter the window"), (e, [], 1, "k = 1"),
            (e, ["a", "b", "c"], 3, "all blocked"), ([], ["a"], 3, "no events"), (e, ["x"], 99, "window never full")]
    return [{"events": ev, "blocked": b, "k": k, "_name": n} for ev, b, k, n in rows] + [
        {**big(2), "_name": "200k events, 20k blocked users"}]


def build():
    return Problem(slug="speed_up_report", title="Speed up a slow report", difficulty="medium",
                   summary="profiling, complexity, set, deque, running totals", params=["events", "blocked", "k"],
                   reference=reference, functional_cases=cases, call=call, performance_case=big,
                   time_limit_ms={"python": 600})
```

### Editorial
| Line | Work per event | Replacement |
|---|---|---|
| `queue.pop(0)` | shifts every remaining event | a `for` loop |
| `user in blocked` | up to 20 000 comparisons | a set |
| `window + [size]`, `window[1:]` | copies 10 000 numbers | a deque |
| `sum(window)` | adds 10 000 numbers | a running total |

Together that is several billion steps, and a profiler shows only the largest at first; the next one appears after you fix it. The new version does a fixed amount of work per event.

A running total is exact for integers. With floats, adding and subtracting builds up rounding errors, so recompute the sum from time to time.

## Where the memory goes
id: py_memory
minutes: 7
summary: What objects cost, tracemalloc, __slots__ and arrays of plain numbers.
concepts: tracemalloc, sys.getsizeof, array, __slots__

```python
import sys
import tracemalloc
from array import array


def allocated(make):
    tracemalloc.start()
    keep = make()
    size, _ = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return size, len(keep)


n = 100_000
as_list = allocated(lambda: [i * 1000 for i in range(n)])[0]
as_array = allocated(lambda: array("q", (i * 1000 for i in range(n))))[0]
assert as_list > 2 * as_array                   # about 40 bytes per number against 8


class Point:
    __slots__ = ("x", "y")                      # no per-object dict, and no other attributes


p = Point()
p.x = 1
assert not hasattr(p, "__dict__") and sys.getsizeof([]) < sys.getsizeof([1, 2])
numbers = array("q", [5, 6])
numbers.append(7)
print(numbers[1:].tolist(), numbers.itemsize)
```

The program prints `[6, 7] 8`.

A list holds 8-byte pointers to separate objects, and a large `int` takes 32 bytes more. `array("q")` stores 8-byte integers side by side, `array("d")` stores floats. Indexing, slicing, `append` and `bisect` work as on a list. For arithmetic on whole arrays use NumPy, which stores numbers the same way.

`sys.getsizeof(xs)` counts the list, not the objects in it. `tracemalloc` counts everything allocated between `start` and the measurement, and `take_snapshot().statistics("lineno")` lists the lines responsible.

Often the best fix is not to hold the data at all: process rows from a generator and keep only the result.

## Store a compact time series
id: compact_series
difficulty: medium
minutes: 25
concepts: array, prefix sums, bisect, memory

A monitoring agent keeps the last day of measurements in memory on a small device. Write `class Series`:

- `append(ts, value)` adds a point. Both are integers that fit in 64 bits, as does the sum of all values. Timestamps never decrease and can repeat.
- `total(lo, hi)` returns the sum of the values with `lo <= ts < hi`, or 0 if there are none.
- `len(series)` is the number of points.

The grader stores 300 000 points and measures the memory: at most **24 bytes per point**. Two lists of integers need about 80. It then asks 50 000 questions, so adding up the range each time is too slow.

### Hints
- `array("q")` stores 8 bytes per integer. Two of them fit in the budget.
- Store running totals instead of values: the sum of a range is then one subtraction.
- `bisect_left` works on an array.

### Starter
```python
class Series:
    def __init__(self):
        self.points = []

    def append(self, ts, value):
        self.points.append((ts, value))

    def total(self, lo, hi):
        return sum(v for ts, v in self.points if lo <= ts < hi)

    def __len__(self):
        return len(self.points)
```

### Solution
```python
from array import array
from bisect import bisect_left


class Series:
    def __init__(self):
        self.times = array("q")
        self.sums = array("q", [0])

    def append(self, ts, value):
        self.times.append(ts)
        self.sums.append(self.sums[-1] + value)

    def total(self, lo, hi):
        first, last = bisect_left(self.times, lo), bisect_left(self.times, hi)
        return self.sums[last] - self.sums[first] if first < last else 0

    def __len__(self):
        return len(self.times)
```

### Files
```python file=problem.py
import random
import signal
import tracemalloc
from bisect import bisect_left
from itertools import accumulate

from gymkit.spec import Problem

BYTES_PER_POINT = 24


def _limited(fn, seconds=15):
    def stop(*_):
        raise TimeoutError(f"still running after {seconds} s: does total() walk over the range?")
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


def _points(points, n):
    if not n:
        yield from points
    for i in range(n):                          # large numbers, repeated timestamps
        yield 1_700_000_000_000 + i // 3 * 1000, (i * 7919) % 100_003 * 1000 - 40_000_000


def _queries(queries, n):
    if not n:
        return queries
    rng = random.Random(n)
    span = n // 3 * 1000
    out = []
    for _ in range(50_000):
        lo = 1_700_000_000_000 + rng.randrange(-1000, span)
        out.append([lo, lo + rng.randrange(span)])
    return out


def _digest(answers):
    """The first answers and a checksum: 50 000 numbers don't fit in a message."""
    return answers if len(answers) <= 50 else [answers[:5], sum(i * a for i, a in enumerate(answers, 1))]


def reference(points, queries, n):
    pts = list(_points(points, n))
    times = [t for t, _ in pts]
    sums = list(accumulate((v for _, v in pts), initial=0))
    answers = [sums[bisect_left(times, hi)] - sums[bisect_left(times, lo)] if lo < hi else 0
               for lo, hi in _queries(queries, n)]
    return [_digest(answers), len(pts)]


def call(module, args):
    points, queries, n = args

    def run():
        if n:
            tracemalloc.start()
        try:
            before = tracemalloc.get_traced_memory()[0] if n else 0
            series = module.Series()
            for ts, value in _points(points, n):
                series.append(ts, value)
            used = tracemalloc.get_traced_memory()[0] - before if n else 0
        finally:
            if n:
                tracemalloc.stop()
        if n and used > BYTES_PER_POINT * n:
            raise AssertionError(f"{used / n:.0f} bytes per point; the limit is {BYTES_PER_POINT}")
        return [_digest([series.total(lo, hi) for lo, hi in _queries(queries, n)]), len(series)]

    return _limited(run)


def cases():
    pts = [[10, 5], [20, -7], [20, 3], [35, 100]]
    rows = [
        (pts, [[0, 99], [10, 20], [20, 21], [20, 35], [11, 20], [36, 99], [-5, 10]], 0, "ranges are half-open"),
        (pts, [[20, 20], [35, 10], [99, 0]], 0, "empty and reversed ranges"),
        ([], [[0, 10]], 0, "no points"),
        ([[-(2**62), 1], [2**62, 2**61]], [[-(2**63), 2**63 - 1], [0, 2**62]], 0, "64-bit values"),
        ([], [], 300_000, "300k points, 50k questions"),
    ]
    return [{"points": p, "queries": q, "n": n, "_name": name} for p, q, n, name in rows]


def build():
    return Problem(slug="compact_series", title="Store a compact time series", difficulty="medium",
                   summary="array, prefix sums, bisect, memory", params=["points", "queries", "n"],
                   reference=reference, functional_cases=cases, call=call)
```

### Editorial
Two arrays of 64-bit integers take 16 bytes per point, plus a little spare room for growth. A list of tuples takes about 130: the pointer, the tuple and two integer objects.

`sums[i]` is the total of the first `i` points, so the sum over positions `first` to `last` is `sums[last] - sums[first]`. The individual values aren't stored, and you can still get one back by subtracting neighbors. Two binary searches find the positions in O(log n).

The guard `first < last` handles reversed ranges, where the subtraction would give a negative total. Time-series databases go further: they store the difference between neighboring timestamps, which often fits in one or two bits.

# 16 · Project · A build tool
Order targets by their dependencies, skip what hasn't changed and run the rest in parallel.

## Order work by dependencies
id: py_project
minutes: 7
summary: Topological order with Kahn's algorithm, and what is left over when there is a cycle.
concepts: graphs, topological sort, graphlib

The last chapter builds the core of a build tool in three labs: put targets in order, skip what hasn't changed, and run the rest in parallel.

```python
from collections import deque


def levels(needs):
    """needs: course -> the courses to take first. Returns semesters, and what can't be taken."""
    waiting = {c: len(set(before)) for c, before in needs.items()}
    unlocks = {c: [] for c in needs}
    for course, before in needs.items():
        for b in set(before):                   # a repeated name counts once
            unlocks[b].append(course)
    ready = deque(sorted(c for c, n in waiting.items() if n == 0))
    out = []
    while ready:
        out.append(sorted(ready))
        for _ in range(len(ready)):
            for nxt in unlocks[ready.popleft()]:
                waiting[nxt] -= 1
                if waiting[nxt] == 0:
                    ready.append(nxt)
    stuck = sorted(c for c, n in waiting.items() if n > 0)
    return out, stuck


plan = {"calc": [], "stats": ["calc"], "ml": ["stats", "code"], "code": [], "a": ["b"], "b": ["a"], "c": ["a"]}
print(levels(plan))
```

The program prints `([['calc', 'code'], ['stats'], ['ml']], ['a', 'b', 'c'])`.

Count what each node still waits for. A node at 0 can go; finishing it lowers the count of everything that waits for it. Each node and each edge is handled once.

Nodes on a cycle never reach 0, and neither does anything behind them. `c` isn't on the cycle, but it is stuck as well.

Usually many orders are valid. Pick one by a rule, so that two runs give the same output: with a heap instead of the queue, the smallest name that is ready goes next. The standard library's `graphlib.TopologicalSorter` finds *an* order and raises `CycleError`.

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

## Hash inputs to detect changes
id: py_hashing
minutes: 6
summary: Turn content into a key with SHA-256, and combine keys without ambiguity.
concepts: hashlib, cache keys, determinism

```python
import hashlib
import json


def key(*parts):
    return hashlib.sha256(json.dumps(parts).encode()).hexdigest()


assert key("a", "b") == key("a", "b")
assert key("ab", "c") != key("a", "bc")         # joining the strings would mix these up
assert len(key("x")) == 64

page = {"title": "Home", "uses": ["logo", "menu"]}
assets = {"logo": key("logo v1"), "menu": key("menu v1")}


def page_key():
    return key(page["title"], sorted(assets[u] for u in page["uses"]))


before = page_key()
assets["menu"] = key("menu v2")                 # the page's own text is the same
print(before != page_key(), key("x")[:8])
```

The program prints `True cd65ea2c`.

A key made from *everything* that influences a result tells you whether you can reuse it. Compare keys, not modification times: a fresh checkout changes every time and no content.

Include the keys of the inputs, not just their names. A change deep down then changes every key above it. Sort anything whose order doesn't matter.

Don't use the built-in `hash()` for this. For strings it differs from one run of Python to the next.

## Skip unchanged targets
id: build_keys
difficulty: hard
minutes: 35
concepts: graphs, hashing, caching, iteration

Part two of the build tool: rebuild only what changed. Write `solve(targets, sources, cache)`:

- `targets` is a list of `[name, dependencies]`. Every dependency is declared, there are no cycles, and names can be listed in any order. A list may repeat a dependency.
- `sources[name]` is the target's source text. `cache` maps names to the keys from the last build.
- A target's key is the SHA-256 hex digest of these lines joined with `"\n"` and encoded as UTF-8: the hex digest of its source, then the keys of its **distinct** dependencies in sorted order.
- Return `[rebuild, keys]`: the sorted names whose key differs from the cached one or isn't cached, and the dict of all current keys.

For a target without dependencies whose source is `"x"`, the key is `sha256(sha256("x"))`, with the inner digest as hex text.

There can be 100 000 targets, and a chain of dependencies can be 50 000 long.

### Hints
- A target's key needs its dependencies' keys, so handle targets in dependency order.
- Recursion fails on a long chain with `RecursionError`. Use the counting method from the lesson, or `graphlib.TopologicalSorter(graph).static_order()`.
- `sorted({keys[d] for d in deps})` removes the duplicates and sorts.

### Starter
```python
import hashlib


def solve(targets, sources, cache):
    return [[], {}]
```

### Solution
```python
import hashlib
from graphlib import TopologicalSorter


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def solve(targets, sources, cache):
    deps = {name: set(ds) for name, ds in targets}
    keys = {}
    for name in TopologicalSorter(deps).static_order():
        keys[name] = sha("\n".join([sha(sources[name]), *sorted(keys[d] for d in deps[name])]))
    rebuild = sorted(name for name, key in keys.items() if cache.get(name) != key)
    return [rebuild, keys]
```

### Files
```python file=problem.py
import hashlib
import random
import signal

from gymkit.spec import Problem


def _limited(fn, seconds=15):
    def stop(*_):
        raise TimeoutError(f"still running after {seconds} s: is a shared dependency hashed again for every user?")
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


def _sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def _keys(targets, sources):
    deps = {name: set(ds) for name, ds in targets}
    users = {name: [] for name in deps}
    waiting = {}
    for name, ds in deps.items():
        waiting[name] = len(ds)
        for d in ds:
            users[d].append(name)
    ready, keys = [n for n, k in waiting.items() if k == 0], {}
    while ready:
        name = ready.pop()
        keys[name] = _sha("\n".join([_sha(sources[name]), *sorted(keys[d] for d in deps[name])]))
        for u in users[name]:
            waiting[u] -= 1
            if waiting[u] == 0:
                ready.append(u)
    return keys


def _digest(result):
    rebuild, keys = result
    keys = dict(keys)
    if len(keys) > 100:                         # too long to print
        return [len(rebuild), rebuild[:5], _sha("".join(f"{k}{keys[k]}" for k in sorted(keys)))]
    return [list(rebuild), keys]


def reference(targets, sources, cache):
    keys = _keys(targets, sources)
    return _digest([sorted(n for n in keys if cache.get(n) != keys[n]), keys])


def call(module, args):
    return _limited(lambda: _digest(module.solve(*args)))


def _case(targets, sources, changed, name, forget=()):
    """The cache holds the keys from before the sources in `changed` were edited."""
    cache = {n: k for n, k in _keys(targets, sources).items() if n not in forget}
    return {"targets": targets, "sources": {**sources, **changed}, "cache": cache, "_name": name}


def cases():
    app = [["app", ["lib", "log", "lib"]], ["lib", ["log"]], ["log", []], ["docs", []]]
    src = {"app": "main()", "lib": "def f(): ...", "log": "print", "docs": "héllo"}
    chain = [[f"t{i}", [f"t{i - 1}"] if i else []] for i in range(50_000)]
    chain.reverse()
    ladder = [["n0", []]] + [[f"n{i}", [f"n{i - 1}", f"n{max(0, i - 2)}"]] for i in range(1, 300)]
    rng = random.Random(8)
    wide = [[f"w{i}", [f"w{rng.randrange(i)}" for _ in range(rng.randrange(5))] if i else []] for i in range(60_000)]
    text = lambda ts: {name: f"source of {name}" for name, _ in ts}
    return [
        {"targets": [["a", []]], "sources": {"a": "x"}, "cache": {}, "_name": "one target, empty cache"},
        _case(app, src, {}, "nothing changed"),
        _case(app, src, {"log": "print!"}, "a change at the bottom"),
        _case(app, src, {"app": "main(1)"}, "a change at the top"),
        _case(app, src, {}, "one key missing from the cache", forget=["lib"]),
        _case(app, src, {"docs": "hello"}, "an independent target"),
        {"targets": [], "sources": {}, "cache": {"old": "123"}, "_name": "no targets"},
        _case(ladder, text(ladder), {"n0": "new"}, "300 targets with exponentially many paths"),
        _case(chain, text(chain), {"t49990": "new"}, "a chain of 50k targets"),
        _case(wide, text(wide), {"w59000": "new", "w7": "new"}, "60k targets"),
    ]


def build():
    return Problem(slug="build_keys", title="Skip unchanged targets", difficulty="hard",
                   summary="graphs, hashing, caching", params=["targets", "sources", "cache"], reference=reference,
                   functional_cases=cases, call=call)
```

### Editorial
Because a key contains the keys below it, one comparison per target answers "did anything it depends on change?". No separate step has to spread the change through the graph.

A recursive function with a cache computes the same keys and fails on the long chain; without a cache it also visits a shared dependency once per path, and the ladder case has about 10⁶² paths. Dependency order avoids both.

Bazel and Nix work this way. One refinement is worth knowing: if a rebuilt library comes out byte for byte the same, for example after editing a comment, the targets above it needn't be rebuilt. For that, make the key from the hashes of the dependencies' *outputs*. Bazel calls it change pruning.

## Schedule tasks as others finish
id: py_scheduling
minutes: 7
summary: Keep a set of running tasks, refill it whenever one ends and collect failures.
concepts: asyncio.wait, scheduling, failures

```python
import asyncio


async def download(name, log):
    await asyncio.sleep({"big": 0.06}.get(name, 0.01))
    if name == "bad":
        raise OSError("404")
    log.append(name)


async def main():
    todo, running, log, failed = ["big", "bad", "x", "y", "z"], {}, [], []
    peak = 0
    while todo or running:
        while todo and len(running) < 2:        # fill the free places
            name = todo.pop(0)
            running[asyncio.create_task(download(name, log))] = name
        peak = max(peak, len(running))
        done, _ = await asyncio.wait(running, return_when=asyncio.FIRST_COMPLETED)
        for task in done:
            name = running.pop(task)
            if task.exception() is not None:    # doesn't raise here
                failed.append(name)
    print(log, failed, peak)


asyncio.run(main())
```

The program prints `['x', 'y', 'z', 'big'] ['bad'] 2`.

The dict `running` maps each task to its name. `asyncio.wait` returns as soon as one task is done, the loop records it and starts the next, so a slow item occupies one place and the others keep moving. Working in rounds of two with `gather` would leave a place empty until the slowest of each round is done.

Several tasks can finish at the same moment, so handle all of `done`. The outer condition needs both parts: an empty `todo` doesn't mean the work is over.

## Run the build in parallel
id: run_build
difficulty: hard
minutes: 45
concepts: asyncio, graphs, scheduling, failure handling

Part three: run the build. Write `async def run_build(targets, build, workers)`:

- `targets` is a list of `[name, dependencies]` with no cycles; every dependency is declared, and a list may repeat one. `await build(name)` builds one target and raises if it fails.
- Start a target only after all its dependencies were built. Never run more than `workers` builds at once.
- Start a target **as soon as** it is ready and a worker is free. If several are ready, start the smallest name first.
- If a target fails, skip everything that depends on it, directly or not. Everything else is still built.
- Return `{"built": [...], "failed": [...], "skipped": [...]}`, each list sorted.

### Hints
- Combine the two lessons: counts of unfinished dependencies, a heap of ready names, and a dict of running tasks.
- Lower the counts of a target's users only when it succeeded. What never becomes ready is the skipped list.
- `task.exception()` tells you how a finished task ended.

### Starter
```python
import asyncio


async def run_build(targets, build, workers):
    built = []
    for name, deps in targets:
        await build(name)
        built.append(name)
    return {"built": built, "failed": [], "skipped": []}
```

### Solution
```python
import asyncio
import heapq


async def run_build(targets, build, workers):
    deps = {name: set(ds) for name, ds in targets}
    waiting = {name: len(ds) for name, ds in deps.items()}
    users = {name: [] for name in deps}
    for name, ds in deps.items():
        for d in ds:
            users[d].append(name)
    ready = [name for name, count in waiting.items() if count == 0]
    heapq.heapify(ready)
    running, built, failed = {}, [], []
    while ready or running:
        while ready and len(running) < workers:
            name = heapq.heappop(ready)
            running[asyncio.create_task(build(name))] = name
        done, _ = await asyncio.wait(running, return_when=asyncio.FIRST_COMPLETED)
        for task in done:
            name = running.pop(task)
            if task.exception() is not None:
                failed.append(name)
                continue
            built.append(name)
            for user in users[name]:
                waiting[user] -= 1
                if waiting[user] == 0:
                    heapq.heappush(ready, user)
    skipped = deps.keys() - set(built) - set(failed)
    return {"built": sorted(built), "failed": sorted(failed), "skipped": sorted(skipped)}
```

### Files
```python file=problem.py
import asyncio
import heapq

from gymkit.spec import Problem


def reference(targets, ticks, broken, workers, burst):
    """Finish one build at a time, by tick and name, and fill the free workers after each."""
    deps = {n: set(ds) for n, ds in targets}
    built, failed, started, running, now = set(), set(), [], [], 0
    while True:
        for name in sorted(n for n in deps if n not in started and deps[n] <= built):
            if len(running) < workers:
                started.append(name)
                heapq.heappush(running, (now + ticks.get(name, 1), name))
        if not running:
            break
        now = running[0][0]
        _, name = heapq.heappop(running)
        (failed if name in broken else built).add(name)
    skipped = set(deps) - built - failed
    return {"built": sorted(built), "failed": sorted(failed), "skipped": sorted(skipped),
            "started": sorted(started) if burst else started, "problems": []}


def call(module, args):
    targets, ticks, broken, workers, burst = args
    deps = {n: set(ds) for n, ds in targets}
    started, finished, problems = [], set(), []

    async def main():
        clock = {"now": 0}
        sleeping = []                           # (tick, name, future): the test's own clock

        async def build(name):
            if name in started:
                problems.append(f"{name} was started twice")
            started.append(name)
            missing = sorted(deps[name] - finished)
            if missing:
                problems.append(f"{name} started before {missing[0]} was built")
            if len(sleeping) + 1 > workers:
                problems.append(f"more than {workers} builds at once")
            gate = asyncio.get_running_loop().create_future()
            heapq.heappush(sleeping, (clock["now"] + ticks.get(name, 1), name, gate))
            await gate
            if name in broken:
                raise RuntimeError(f"{name} failed")
            finished.add(name)

        task = asyncio.create_task(module.run_build(targets, build, workers))
        idle = 0
        while not task.done():
            for _ in range(20):                 # let the scheduler react before time moves on
                await asyncio.sleep(0)
            if sleeping:
                idle, clock["now"] = 0, sleeping[0][0]
                heapq.heappop(sleeping)[2].set_result(None)
                while burst and sleeping and sleeping[0][0] == clock["now"]:
                    heapq.heappop(sleeping)[2].set_result(None)
            else:
                idle += 1
                if idle > 100:
                    task.cancel()
                    raise AssertionError("nothing is running, and run_build doesn't return")
                await asyncio.sleep(0.001)
        return task.result()

    result = asyncio.run(main())
    return {**result, "started": sorted(started) if burst else started, "problems": problems[:3]}


def cases():
    app = [["app", ["lib", "log", "lib"]], ["lib", ["log"]], ["log", []], ["docs", []]]
    slow = [["slow", []], ["a", []], ["b", ["a"]], ["c", ["b"]], ["d", ["c"]], ["end", ["d", "slow"]]]
    wide = [[f"t{i}", []] for i in range(9)] + [["all", [f"t{i}" for i in range(9)]]]
    fail = [["core", []], ["net", ["core"]], ["ui", ["core"]], ["app", ["net", "ui"]], ["pkg", ["app"]], ["docs", []]]
    grid = [[f"g{r}{c}", [f"g{r - 1}{c}"] * (r > 0) + [f"g{r}{c - 1}"] * (c > 0)] for r in range(6) for c in range(6)]
    rows = [
        (app, {}, [], 2, "small graph"),
        (app, {}, [], 1, "one worker, smallest name first"),
        (slow, {"slow": 9}, [], 2, "a slow target must not hold up the others"),
        (wide, {"t0": 3, "t1": 2}, [], 4, "free workers are refilled at once"),
        (fail, {}, ["net"], 2, "a failure skips its users"),
        (fail, {"net": 3}, ["core"], 3, "a failure at the root"),
        (fail, {}, ["net", "ui", "docs"], 3, "several failures"),
        ([], {}, [], 2, "no targets"),
        (grid, {"g01": 4, "g10": 2, "g33": 5}, ["g44"], 3, "grid of 36 targets"),
        (list(reversed(app)), {}, [], 8, "more workers than targets"),
    ]
    return [{"targets": t, "ticks": k, "broken": b, "workers": w, "burst": False, "_name": n} for t, k, b, w, n in rows] + [
        {"targets": wide, "ticks": {}, "broken": ["t3"], "workers": 4, "burst": True, "_name": "builds that end at the same moment"},
        {"targets": grid, "ticks": {}, "broken": [], "workers": 4, "burst": True, "_name": "grid, ending in groups"}]


def build():
    return Problem(slug="run_build", title="Run the build in parallel", difficulty="hard",
                   summary="asyncio, graphs, scheduling, failure handling",
                   params=["targets", "ticks", "broken", "workers", "burst"], reference=reference,
                   functional_cases=cases, call=call)
```

### Editorial
This is Kahn's algorithm with a task pool in the middle: "remove from the ready list" becomes "start a task", and "lower the counts" happens when the task ends.

Building level by level is simpler and slower. One slow target on the first level would hold up everything on the second, even the targets that don't need it. The `slow` case shows it.

Failures need no search through the graph. A failed target never lowers its users' counts, so they never become ready, and neither does anything above them. Subtracting the two other lists at the end finds them all.

You now have the three parts of a real build tool. Connect them: compute the keys, drop targets whose key is cached, run the rest, and store a target's key only after it was built. If you store it earlier, a failed build counts as done the next time.
