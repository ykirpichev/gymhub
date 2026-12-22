---
id: python
title: Python
publish: upload
langs: python
gpu: false
order: 2.2
---

Learn Python by writing it, from your first script to typed code, binary files, SQL, concurrency and performance. Every lesson starts with a problem, explains the idea in small steps and ends with a program you can run. A coding lab follows, with realistic input, edge cases and sizes that slow solutions fail. You don't need to know another language. The labs run on Python 3.10 or newer. Chapters 1 to 9 are the Core part: the language, testing and the standard library. Chapters 10 to 16 are the Professional part: algorithms, data formats, databases, concurrency, performance and a build tool as the final project.

- [The Python Tutorial](https://docs.python.org/3/tutorial/): The language, in order.
- [The Python Standard Library](https://docs.python.org/3/library/): Every module used here.
- [Python time complexity](https://wiki.python.org/moin/TimeComplexity): Costs of list, dict, set and deque operations.

# 1 · First program, numbers and functions
Core: What happens when a program runs: numbers, names, functions, conditions and a first loop.

## Your first Python program
id: py_first
minutes: 12
summary: Turn a calculation into a program: statements from top to bottom, a function that is stored and then called, and a check with assert.
concepts: python3, scripts, def, print, assert, REPL

You want to paint a wall that is 6 meters wide and 4 meters high, and you need its area. On a calculator that's one line: 6 × 4 = 24. Tomorrow there are three more walls, next week a whole house. Each time you type the numbers again, and nobody can see later what you calculated or check whether it was right.

A **program** solves that. It's a text file with the steps written down. You can run it again, change a number, and show it to someone else.

> [!NOTE]
> After this chapter you can:
> - run a program and read its error message (*Your first Python program*)
> - put a calculation into a function and return its result (lab *Measure a fence*)
> - calculate with whole numbers and fractions (lab *Split a duration*)
> - let a program decide between cases, and test the limits (lab *Bill an API batch*)
> - go through a list and build up a result (lab *Count slow requests*)
> - show a number the way a person wants to read it (lab *Format a byte count*)

**Two parts.** Chapters 1 to 9 are the **Core** part. They give you what you need to write, test and repair your own programs. Chapters 10 to 16 are the **Professional** part, for work on servers and larger systems. You can start with the chapter your work needs most. The project in chapter 16 uses ideas from several of them, so keep it for the end.

**Do you program already?** Then don't read what you know. Try these labs from top to bottom, without hints. Start reading at the first one that gives you trouble:

| Try the lab | If it gives you trouble, start with |
|---|---|
| *Bill an API batch* and *Format a byte count* (chapter 1) | chapter 1, right here |
| *Parse a duration string* (chapter 2) | chapter 2 |
| *Merge outage windows* (chapter 3) | chapter 3 |
| *Write a retry decorator* (chapter 4) | chapter 4 |
| *Roll back a failed transaction* (chapter 5) | chapter 5 |
| *Fix the usage report* (chapter 6) | chapter 6 |
| none of them | chapter 7 |

If this is your first language, skip the table and read on.

**Install Python** 3.11 or newer from [python.org](https://www.python.org/downloads/). Then open a terminal, the window in which you type commands:

| System | Open the terminal | Start Python | Run a file |
|---|---|---|---|
| Windows | Start menu, type `Terminal` | `py` | `py area.py` |
| macOS | press ⌘ and Space, type `Terminal` | `python3` | `python3 area.py` |
| Linux | search the applications for `Terminal` | `python3` | `python3 area.py` |

You can also run every program in this chapter on this page, without installing anything.

**Try single lines first.** Start Python. The prompt `>>>` waits for a line, runs it and shows its value:

```pycon
>>> 6 * 4
24
>>> print("hello")
hello
```

`*` means "times". Text goes between quotes, so that Python doesn't take it for a command. Leave with `exit()`.

The prompt forgets everything when you leave. So programs go into files. Save this one as `area.py` and run it as shown in the table:

```python
def area(width, height):
    return width * height


w = 6
h = 4
result = area(w, h)
print(f"{w} by {h} = {result}")
assert result == 24
```

The program prints `6 by 4 = 24`.

Python reads the file from the top and carries out one line after another:

| Line | What Python does |
|---|---|
| `def area(width, height):` | stores the indented lines under the name `area`; nothing is calculated yet |
| `w = 6` and `h = 4` | gives each number a name |
| `result = area(w, h)` | **calls** the function: runs the stored lines with `width` as 6 and `height` as 4 |
| `return width * height` | ends the function and hands back 24, which gets the name `result` |
| `print(...)` | shows text on the screen |
| `assert result == 24` | checks a fact: if it's true, nothing happens; if not, the program stops with an error |

A **function** is a calculation with a name. You write it once and use it for every wall: `area(6, 4)`, `area(3, 2)`. The names in its parentheses, `width` and `height`, stand for the numbers you'll pass later.

In the `print` line, the `f` before the quotes allows values inside text: each part in braces, such as `{w}`, is replaced by its value.

The colon and the spaces matter. The lines indented under `def` belong to the function, and the first line that isn't indented ends it. Use four spaces.

**`return` or `print`?** They are easy to mix up:

| | `return 24` | `print(24)` |
|---|---|---|
| Who gets the value | the code that called the function | the person at the screen |
| Can the program calculate with it? | yes | no |
| Where it can stand | only inside a function | anywhere |

A function that only prints hands back `None`, Python's word for "nothing here". In the labs, a grader calls your function and looks at what comes back. So **return** the answer.

**Read your first error.** Change `width * height` to `width * heigth` and run again. Python stops and shows several lines. Read the last one first:

| Last line | Usual cause |
|---|---|
| `NameError: name 'heigth' is not defined` | a typo in a name, or a name used before it exists; Python often suggests the right one |
| `SyntaxError: ...` | a missing colon, quote or parenthesis |
| `IndentationError: ...` | wrong spaces at the start of a line |
| `TypeError: ...` | an operation that doesn't fit the value, such as text plus a number |
| `AssertionError` | a fact stated with `assert` isn't true |

The lines above it say where it happened. Python notices a wrong name only when it reaches that line, so a typo in code that never runs stays hidden. That's one reason to test every case.

## Measure a fence
id: fence_length
difficulty: easy
minutes: 4
concepts: functions, return, arithmetic

A garden is a rectangle, `width` meters wide and `depth` meters deep. A fence goes all the way around it. Return the length of the fence in meters.

A garden of 6 by 4 meters needs 20 meters of fence.

The grader calls `solve` with different numbers and compares what it returns. Replace `pass`, which means "do nothing", with your code.

### Hints
- How many sides does the garden have, and how long is each?
- Two sides are `width` long and two are `depth` long. Add up all four.
- If the grader says it got `None`, your function calculates the answer but doesn't hand it back. Which word does that?

### Starter
```python
def solve(width, depth):
    pass
```

### Solution
```python
def solve(width, depth):
    return 2 * (width + depth)
```

### Tests
```python
solve(6, 4) == 20
solve(1, 1) == 4
solve(10, 3) == 26
solve(3, 10) == 26
solve(0, 5) == 10
solve(250, 125) == 750
```

### Editorial
Parentheses are calculated first, as in mathematics. Without them, `2 * width + depth` doubles only the width. `width + depth + width + depth` is just as correct.

```python
def solve(width, depth):
    return 2 * (width + depth)
```

## Numbers and division
id: py_values
minutes: 11
summary: Exact integers, approximate floats, three division operators and why 0.1 + 0.2 isn't 0.3.
concepts: int, float, floor division, remainder, rounding

A video is 125 seconds long, and the player should show `2:05`. Dividing seems right:

```pycon
>>> 125 / 60
2.0833333333333335
```

That's correct, and useless here. You want to know how many **whole** minutes fit, and how many seconds are **left over**. Python has a separate operator for each question:

```pycon
>>> 125 // 60
2
>>> 125 % 60
5
```

`//` counts how many whole times 60 fits. `%` gives the rest and is called the **remainder**; it has nothing to do with percent. The two belong together: `2 * 60 + 5` is 125 again. You'll use this pair whenever you split something into units.

These are all the operators for numbers:

| You write | You get | Meaning | Watch out |
|---|---|---|---|
| `7 + 2`, `7 - 2` | `9`, `5` | plus, minus | |
| `7 * 2` | `14` | times | `2(3 + 4)` is an error: write the `*` |
| `7 / 2` | `3.5` | exact division | always gives a fraction type: `6 / 2` is `3.0` |
| `7 // 2` | `3` | whole times it fits | rounds down: `-7 // 2` is `-4` |
| `7 % 2` | `1` | what is left over | `7 % 0` and `7 / 0` are errors |
| `7 ** 2` | `49` | to the power of | `^` means something else |

`**` is calculated first, then `*`, `/`, `//` and `%`, then `+` and `-`. Use parentheses when a reader might hesitate.

**Two types of number.** Every value has a **type**, which says what kind of thing it is and what you can do with it:

| Type | Examples | Use it for | Exact? |
|---|---|---|---|
| `int`, whole number | `42`, `-7`, `1_000_000` | counting, money in cents | always, at any size |
| `float`, number with a point | `3.5`, `2.0` | measurements | about 16 digits |

`type(3.5)` tells you the type of a value. The underscores in `1_000_000` only help you read it.

**Why floats surprise people.** A computer stores a float in binary, with the digits 0 and 1. One tenth has no end in binary, just as one third, 0.333…, has no end in decimal. So Python stores the nearest value it can:

```pycon
>>> 0.1 + 0.2
0.30000000000000004
>>> 0.1 + 0.2 == 0.3
False
```

`==` asks whether two values are equal, and it notices even this tiny error. So count money in whole cents, as an `int`. Use floats for measurements, where a tiny error doesn't matter.

You can convert between types:

| You write | You get | Watch out |
|---|---|---|
| `int("42")` | `42` | text that isn't a whole number is an error |
| `int(3.9)` | `3` | cuts the fraction off; it doesn't round |
| `float("2.5")` | `2.5` | |
| `round(3.7)` | `4` | a tie goes to the even number: `round(2.5)` is `2` |
| `str(42)` | `"42"` | text: `"42" + "1"` is `"421"` |

```python
def split_seconds(total):
    minutes = total // 60
    seconds = total % 60
    return minutes, seconds                     # two values at once


assert split_seconds(125) == (2, 5)
assert split_seconds(59) == (0, 59)             # less than a minute
assert split_seconds(60) == (1, 0)              # exactly a minute

assert 7 / 2 == 3.5 and 6 / 2 == 3.0
assert -7 // 2 == -4 and -7 % 2 == 1            # // rounds down, also below zero
assert 2 ** 10 == 1024
assert int("42") + 1 == 43 and int(3.9) == 3

price = 1999                                    # 19.99, stored as cents
print(split_seconds(125), 3 * price / 100)
```

The program prints `(2, 5) 59.97`.

`return minutes, seconds` hands back two values as a pair. Python shows a pair in parentheses. The text after `#` is a **comment**: a note for the reader that Python ignores.

The price stays in cents while the program calculates. It's divided by 100 only to show it.

For negative numbers, `//` rounds **down**, not toward zero: −3.5 becomes −4. That sounds odd and is practical. With a positive divisor the remainder is never negative, so `hour % 24` is a valid hour even when `hour` is −1: it gives 23.

## Split a duration
id: clock_parts
difficulty: easy
minutes: 6
concepts: integers, floor division, remainder

A backup reports how long it ran as a number of seconds. Return the time as a list of three whole numbers: `[hours, minutes, seconds]`. Minutes and seconds are always between 0 and 59. Hours can be any size.

3725 seconds are 1 hour, 2 minutes and 5 seconds, so `solve(3725)` returns `[1, 2, 5]`. Square brackets make a list: `return [a, b, c]`.

### Hints
- Start with the largest unit. How many seconds does one hour have?
- One operator gives you the whole hours, and another gives you the seconds that are left over.
- Do the same with what is left over: how many whole minutes, and what remains after that?

### Starter
```python
def solve(total):
    pass
```

### Solution
```python
def solve(total):
    hours = total // 3600
    rest = total % 3600
    return [hours, rest // 60, rest % 60]
```

### Tests
```python
solve(3725) == [1, 2, 5]
solve(0) == [0, 0, 0]
solve(59) == [0, 0, 59]
solve(60) == [0, 1, 0]
solve(3599) == [0, 59, 59]
solve(3600) == [1, 0, 0]
solve(86399) == [23, 59, 59]
solve(360000) == [100, 0, 0]
```

### Editorial
Take out the largest unit first, then split what is left. `total // 60` alone gives *all* minutes, 62 for 3725 seconds, so the minutes have to come from the rest after the hours. The tests just below and at each limit, 59 and 60, 3599 and 3600, catch a wrong unit.

```python
def solve(total):
    hours = total // 3600
    rest = total % 3600
    return [hours, rest // 60, rest % 60]
```

## Names and objects
id: py_names
minutes: 10
summary: Assignment attaches a name to an object. Two names can share one list, and that explains many surprises.
concepts: assignment, objects, mutability, aliasing, None, is

You keep a shopping list and want a second one for a friend, with one more item. A **list** holds several values in order, between square brackets, and `append` adds one at the end:

```pycon
>>> mine = ["milk", "eggs"]
>>> friend = mine
>>> friend.append("cake")
>>> friend
['milk', 'eggs', 'cake']
```

That looks right. Now check your own list:

```pycon
>>> mine
['milk', 'eggs', 'cake']
```

You didn't add cake to `mine`. What happened?

You might think of a name as a box with a value inside, and of `friend = mine` as copying the content into a second box. Python works differently. The list is an **object**, a thing in the computer's memory, and a name is a **label attached to it**. `friend = mine` attaches a second label to the same list:

```text
mine   ──┐
         ├──▶ ["milk", "eggs", "cake"]
friend ──┘
```

There is one list, so a change through one name is visible through the other. If you want two lists, ask for a copy:

| You write | What happens | Number of lists |
|---|---|---|
| `b = a` | a second name for the same list | 1 |
| `b = a.copy()` | a new list with the same items | 2 |
| `b = a + ["cake"]` | a new list with one more item | 2 |
| `a.append("cake")` | the existing list changes | 1 |

**Numbers and text never show this effect**, because nothing can change them. `x = x + 1` doesn't change the number. It creates a new one and moves the label `x` to it.

| Can change (**mutable**) | Can't change (**immutable**) |
|---|---|
| lists, and later dicts and sets | numbers, text, `True` and `False`, `None`, pairs |
| a change is visible through every name | you always get a new object |

A function's parameters are labels too. When you call a function, they are attached to the objects you pass. So a function can change your list:

```python
def add_total(prices):
    prices.append(sum(prices))                  # changes the caller's list


def with_total(prices):
    return prices + [sum(prices)]               # builds a new list


bill = [5, 7]
longer = with_total(bill)
assert longer == [5, 7, 12]
assert bill == [5, 7]                           # untouched

add_total(bill)
assert bill == [5, 7, 12]                       # now it has changed

x = 10
y = x
x = x + 1
assert x == 11 and y == 10                      # y is still attached to 10

assert bill == longer                           # equal content
assert bill is not longer                       # but two separate objects
print(bill, y)
```

The program prints `[5, 7, 12] 10`.

`sum(prices)` adds up the numbers in a list.

| Question | You write | Use it |
|---|---|---|
| Do they have equal content? | `a == b` | almost always |
| Are they the same object? | `a is b` | for `None`: `if result is None:` |

`None` is the object that stands for "nothing here". There is only one of it, which is why `is` fits.

A good habit follows from this lesson. A function should either change what it was given or return something new, but not both. Prefer to return something new. Then the caller never has to wonder what happened to their list.

## Function arguments
id: py_calls
minutes: 9
summary: Pass arguments by position or by name, give defaults, and know which names a function can see.
concepts: parameters, defaults, keyword arguments, scope

Your program connects to a database. The address has a host, which is the computer's name, and a port, which is a number:

```pycon
>>> def connect(host, port):
...     return f"{host}:{port}"
>>> connect("db", 5432)
'db:5432'
```

It works, but the port is 5432 nearly every time, and you have to write it at every call. If you forget it, Python stops with a `TypeError`. So give the port a **default**, a value that's used when the caller leaves it out:

```pycon
>>> def connect(host, port=5432):
...     return f"{host}:{port}"
>>> connect("db")
'db:5432'
>>> connect("db", 6000)
'db:6000'
```

The names in the `def` line are called **parameters**, and the values in a call **arguments**. Python matches them by position, or by name if you write the name.

More settings arrive, and one day you find this call: `connect("db", 6000, 5, True)`. Five what? True what? Nobody can tell without looking up the function. Names in the call fix that, and a `*` among the parameters makes them compulsory for everything after it:

```python
def connect(host, port=5432, *, timeout=5, retry=False):
    label = f"{host}:{port}"
    if retry:                                   # only if retry is True
        label = label + " (retry)"
    return label, timeout


assert connect("db") == ("db:5432", 5)
assert connect("db", retry=True) == ("db:5432 (retry)", 5)
assert connect(port=6000, host="db") == ("db:6000", 5)

label = "mine"
address, seconds = connect("cache", 6379, timeout=1)
print(address, seconds, label)
```

The program prints `cache:6379 1 mine`.

These are the forms, all for `def connect(host, port=5432, *, timeout=5, retry=False)`:

| Call | `host` | `port` | `timeout` | Why |
|---|---|---|---|---|
| `connect("db")` | `"db"` | 5432 | 5 | defaults fill the gaps |
| `connect("db", 6000)` | `"db"` | 6000 | 5 | matched by position |
| `connect(port=6000, host="db")` | `"db"` | 6000 | 5 | matched by name, in any order |
| `connect("db", timeout=1)` | `"db"` | 5432 | 1 | after the `*`, the name is required |
| `connect()` | | | | `TypeError`: `host` has no default |
| `connect("db", 6000, 1)` | | | | `TypeError`: `timeout` needs its name |

`address, seconds = connect(...)` takes the returned pair apart and gives each value a name.

**Which names can a function see?** The name `label` appears twice in the program, inside the function and outside, and the two don't disturb each other:

| Name | Where it exists | How long |
|---|---|---|
| given a value inside a function (**local**) | only in that function | until the call returns |
| given a value outside of functions (**global**) | in the whole file; functions can read it | until the program ends |

So only two things cross the border of a function: the arguments go in, and the return value comes out. That's what lets you understand a function without reading the rest of the program. A function can read a global name, such as a fixed setting at the top of the file. Avoid that for values that change, because the same call could then give two different results.

## Conditions
id: py_if
minutes: 10
summary: True and False, if and elif, combining conditions, and testing both sides of a boundary.
concepts: bool, if, elif, and, or, truthiness, boundaries

A shop charges 300 cents per item plus 500 for shipping. Four or more items ship free. One formula can't express that, because the program has to **decide**. For that it needs a question with the answer yes or no:

```pycon
>>> items = 2
>>> items >= 4
False
```

`True` and `False` are values like numbers and text. Their type is called `bool`. These are the questions you can ask:

| You write | True when | Example that is `True` |
|---|---|---|
| `a == b` | they are equal | `2 + 2 == 4` |
| `a != b` | they are different | `"a" != "A"` |
| `a < b`, `a > b` | smaller, larger | `3 < 5` |
| `a <= b`, `a >= b` | also true when equal | `5 <= 5` |
| `1 <= a <= 3` | `a` is between 1 and 3, limits included | `1 <= 3 <= 3` |
| `p and q` | both are true | `3 < 5 and 5 < 9` |
| `p or q` | at least one is true | `3 > 5 or 5 < 9` |
| `not p` | `p` is false | `not 3 > 5` |

Don't confuse `=` and `==`. One equals sign gives a name to a value, and two ask a question.

`if` runs its indented lines only when the answer is `True`:

| Line | Runs when |
|---|---|
| `if question:` | the answer is true |
| `elif other:` | everything above was false, and this is true; you can have several |
| `else:` | everything above was false |

Exactly one of the branches runs, the first that fits. So the order matters: put the special cases first.

```python
def order_price(items):
    if items == 0:                              # special case: nothing ordered
        return 0
    elif items <= 3:
        return 300 * items + 500
    else:
        return 300 * items


assert order_price(0) == 0
assert order_price(1) == 800
assert order_price(3) == 1400                   # the last order that pays shipping
assert order_price(4) == 1200, "four items ship free"
print(order_price(3), order_price(4))
```

The program prints `1400 1200`.

By the time Python reaches `items <= 3`, it already knows that `items` isn't 0. You don't have to repeat that. The text after the comma in the last `assert` is shown if the check fails.

**Test the limits.** Mistakes in conditions sit at the edges: someone wrote `<` and meant `<=`. A test in the middle of a range doesn't notice. So test the last value on one side and the first on the other:

| `items` | With `items <= 3` | With `items < 3` by mistake | Noticed? |
|---|---|---|---|
| 1 | 800 | 800 | no |
| 3 | 1400 | 900 | yes |
| 4 | 1200 | 1200 | no |

**Values that aren't `True` or `False`.** `if` accepts them too:

| Counts as false | Counts as true |
|---|---|
| `0`, `0.0`, `None`, empty text `""`, an empty list `[]` | everything else, also `-1`, `"0"` and `[0]` |

So `if name:` means "if there is a name". Be careful when 0 is a normal value: `if count:` treats 0 as missing. Write `if count is not None:` if that's what you mean.

## Bill an API batch
id: ticket_charge
difficulty: easy
minutes: 8
concepts: integers, conditions, functions

An API gateway bills a batch of calls in cents. An empty batch costs 0. Otherwise charge `price` per call plus a single 100-cent request fee, waived for batches of **six or more** calls. All inputs are non-negative integers.

Two calls at 750 cost 1600. Six calls at 750 cost 4500.

### Hints
- Write down the cost for 0, 1, 5 and 6 calls at a price of 10. Which of them include the fee?
- The price for the calls is always the same formula. Only the fee needs a decision.
- An empty batch is a special case. What does your code charge for 0 calls?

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

## Repeat with for
id: py_for
minutes: 9
summary: Go through a list item by item, build up a result, and leave early with return.
concepts: for, range, accumulator, return

You have the sizes of three files and want the total. You could take them out one at a time. A list numbers its items from 0, and `sizes[0]` is the first:

```pycon
>>> sizes = [40, 5, 120]
>>> sizes[0] + sizes[1] + sizes[2]
165
```

With four files the line is wrong, and with a thousand nobody wants to write it. You need a way to say "do this **for each** item, however many there are". That's a **loop**:

```pycon
>>> total = 0
>>> for size in sizes:
...     total = total + size
>>> total
165
```

`for` attaches the name `size` to the first item and runs the indented lines. Then it moves the name to the next item and runs them again, until no items are left:

| Pass | `size` | `total` before | `total` after |
|---|---|---|---|
| 1 | 40 | 0 | 40 |
| 2 | 5 | 40 | 45 |
| 3 | 120 | 45 | 165 |

When a loop puzzles you, write such a table by hand.

You can loop over different things:

| You write | The name gets | Watch out |
|---|---|---|
| `for x in [4, 7]:` | `4`, `7` | an empty list: the lines never run |
| `for c in "abc":` | `"a"`, `"b"`, `"c"` | text is taken character by character |
| `for i in range(3):` | `0`, `1`, `2` | the 3 is **not** included |
| `for i in range(1, 4):` | `1`, `2`, `3` | starts at 1, stops before 4 |

And you can write "change this value" in a short form:

| Short | Long |
|---|---|
| `total += size` | `total = total + size` |
| `left -= 1` | `left = left - 1` |
| `n *= 2` | `n = n * 2` |
| `n //= 10` | `n = n // 10` |

Most loops follow one of two patterns. One **builds up** a result, and the other **searches** and stops at the first match:

```python
def total_above(sizes, limit):
    total = 0                                   # 1. start value
    for size in sizes:
        if size > limit:
            total += size                       # 2. update
    return total                                # 3. after the loop


def first_above(sizes, limit):
    for size in sizes:
        if size > limit:
            return size                         # ends the loop and the function
    return None                                 # reached only if nothing matched


sizes = [40, 5, 120]
assert total_above(sizes, 30) == 160
assert first_above(sizes, 30) == 40
assert first_above(sizes, 500) is None
assert total_above([], 30) == 0                 # an empty list
print(total_above(sizes, 30), first_above(sizes, 100))
```

The program prints `160 120`.

Look closely at how far the last `return` in each function is indented. It's level with `for`, so it runs **after** the loop:

| `return None` is | It runs | Result |
|---|---|---|
| level with `for` | after all items | correct |
| level with `if` | at the end of the first pass | only one item is ever looked at |

When a loop seems to stop too early, check that first.

## Count slow requests
id: count_slow
difficulty: easy
minutes: 6
concepts: loops, accumulator, conditions

A web server notes how many milliseconds each request took. Return how many of them took **longer than** `limit` milliseconds.

With `times = [120, 80, 300, 100]` and `limit = 100`, two requests were slow: 120 and 300. The request that took exactly 100 doesn't count. If the list is empty, the answer is 0.

### Hints
- Do it on paper for the example, with one finger on the list. What do you keep in your head while the finger moves?
- That number needs a start value before the loop. When does it change, and by how much?
- If the result is 0 or 1 for every list, look at how far your `return` is indented.

### Starter
```python
def solve(times, limit):
    pass
```

### Solution
```python
def solve(times, limit):
    slow = 0
    for ms in times:
        if ms > limit:
            slow += 1
    return slow
```

### Tests
```python
solve([120, 80, 300, 100], 100) == 2
solve([], 100) == 0
solve([100, 100], 100) == 0
solve([101], 100) == 1
solve([5, 6, 7], 0) == 3
solve([1, 2, 3], 10) == 0
solve([50, 900, 50, 900, 50, 900], 60) == 3
```

### Editorial
This is the pattern that builds up a result: start at 0, add 1 for each match, return after the loop. "Longer than" is `>`, so a request that takes exactly `limit` doesn't count, and the test with `[100, 100]` checks that.

```python
def solve(times, limit):
    slow = 0
    for ms in times:
        if ms > limit:
            slow += 1
    return slow
```

## Formatting numbers
id: py_format
minutes: 8
summary: Format a value for display, and why code must compare the rounded value and not the exact one.
concepts: f-strings, round, format spec

A download took 2 seconds out of 3, and you want to show the progress:

```pycon
>>> f"{2 / 3} done"
'0.6666666666666666 done'
```

Correct, but nobody wants to read that. You could round the number first, but `round(0.5, 2)` shows `0.5`, not `0.50`, and a column of prices then looks ragged. What you want to change is only how the value **looks**. In an f-string you write that after a colon:

```pycon
>>> f"{2 / 3:.0%} done"
'67% done'
```

The part after the colon is called a **format spec**:

| You write | You get | Meaning |
|---|---|---|
| `f"{3.14159:.2f}"` | `'3.14'` | two digits after the point |
| `f"{0.5:.2f}"` | `'0.50'` | always two, filled with zeros |
| `f"{0.0731:.1%}"` | `'7.3%'` | as a percentage, one digit |
| `f"{1234567:,}"` | `'1,234,567'` | commas between thousands |
| `f"{5:02d}"` | `'05'` | a whole number, at least two digits |
| `f"{'ab':>5}"` | `'   ab'` | to the right in 5 places |

The result is always **text**. The number itself doesn't change, and that can cause a contradiction. Suppose you show seconds with one digit, and switch to minutes from 60 on. The value is 59.96:

```pycon
>>> v = 59.96
>>> v < 60
True
>>> f"{v:.1f} s"
'60.0 s'
```

The code decided that the value is below 60, and then printed 60. It decided with the exact value, and the reader sees the rounded one. The cure is to decide with the number that will be shown:

```python
def show(seconds):
    if round(seconds, 1) < 60:                  # the value as the reader sees it
        return f"{seconds:.1f} s"
    return f"{seconds / 60:.1f} min"


assert show(59.94) == "59.9 s"
assert show(59.96) == "1.0 min"
assert show(90) == "1.5 min"


def largest_unit(seconds):
    for unit in ["s", "min", "h"]:              # try the units from small to large
        if seconds < 60 or unit == "h":
            return f"{seconds:.0f} {unit}"
        seconds = seconds / 60


print(show(59.96), "|", largest_unit(7200), "|", largest_unit(900000))
```

The program prints `1.0 min | 2 h | 250 h`.

`round(seconds, 1)` rounds to one digit after the point and gives you a number, so you can compare it.

`largest_unit` divides until the number is small enough. This is what happens for 7200:

| Pass | `unit` | `seconds` | Small enough? |
|---|---|---|---|
| 1 | `"s"` | 7200 | no, divide by 60 |
| 2 | `"min"` | 120 | no, divide by 60 |
| 3 | `"h"` | 2 | yes: `"2 h"` |

The check `unit == "h"` stops at the last unit, however large the number still is. Without it, the loop would end for 900 000 seconds and the function would return `None`.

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
- Which unit do you try first, and what tells you to go on to the next one?
- Go through the units from small to large in a loop, and divide once per pass. Bytes are a separate case, because they have no decimal place.
- For 1 048 575 bytes, print the exact value in KiB and the text you would show. Which of the two should decide?
- What does your loop do with a number that is still too large at `TiB`?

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
Core: Take text apart, keep state in a loop, write a small parser and handle errors.

## Strings are sequences
id: py_strings
minutes: 13
summary: Index and slice text, and use the string methods that search, split and join it.
concepts: str, index, slicing, immutability, split, join

> [!NOTE]
> After this chapter you can:
> - cut a text into the pieces you need (lab *Read a log line*)
> - repeat something until a condition changes (lab *Count the retries*)
> - keep a running value in a loop and record it (lab *Track a connection pool*)
> - read a text by rules and reject invalid input (labs *Parse one duration component* and *Parse a duration string*)
> - handle an error and go on (lab *Add up the good lines*)

A web server receives the line `GET /users?id=7`. To answer it, your program needs the pieces: the method `GET`, the path `/users` and the query `id=7`. So you have to look inside a text and cut it.

A text in Python is called a **string**, and its type is `str`. It's a row of characters, and each one has a numbered position, its **index**. Counting starts at 0. You can also count from the end, starting at -1:

```text
 s  =  G   E   T       /   a
       0   1   2   3   4   5
      -6  -5  -4  -3  -2  -1
```

The space at index 3 is a character like any other. Square brackets take characters out. With `s = "GET /a"`:

| You write | You get | Meaning | Watch out |
|---|---|---|---|
| `len(s)` | `6` | number of characters | the last index is 5, not 6 |
| `s[0]` | `"G"` | one character | `s[6]` is an `IndexError` |
| `s[-1]` | `"a"` | the last character | fails if the string is empty |
| `s[0:3]` | `"GET"` | from 0 up to, **not including**, 3 | a cut like this is called a **slice** |
| `s[4:]` | `"/a"` | from 4 to the end | |
| `s[:3]` | `"GET"` | from the start | |
| `s[:-1]` | `"GET /"` | everything but the last character | |
| `s[4:99]` | `"/a"` | as much as there is | a slice never fails |

Why is the end not included? Think of the numbers as the gaps *between* characters. Then `s[a:b]` has length `b - a`, and `s[:4] + s[4:]` is the whole string, with nothing lost or doubled.

Counting positions by hand works for one line, but the next request has another method and a longer path. You need to say "cut at the space" instead. Strings bring functions for that. You write them after a dot, and they're called **methods**:

| You write | You get | Meaning |
|---|---|---|
| `"  hi ".strip()` | `"hi"` | without the spaces and line ends around it |
| `"GET".lower()` | `"get"` | small letters; `upper()` for capitals |
| `"a-b-c".replace("-", "/")` | `"a/b/c"` | every match replaced |
| `"GET /a".split()` | `["GET", "/a"]` | cut at spaces, into a list |
| `"a,b,,c".split(",")` | `["a", "b", "", "c"]` | cut at each comma; empty pieces stay |
| `"a=b=c".partition("=")` | `("a", "=", "b=c")` | cut at the first `=` only: before, separator, after |
| `"abc".partition("=")` | `("abc", "", "")` | no `=` found: still three parts |
| `", ".join(["a", "b"])` | `"a, b"` | the opposite of `split`: glue a list together |
| `"GET /a".startswith("GET")` | `True` | also `endswith` |
| `"user" in "/users"` | `True` | is it contained? |
| `"/users".find("s")` | `2` | index of the first match, `-1` if there is none |

Now the request line can be taken apart without counting anything:

```python
line = "  GET /users?id=7  "
line.strip()                                    # result thrown away!
assert line.startswith("  ")                    # line is unchanged

line = line.strip()                             # keep the result
method, target = line.split()                   # two pieces, two names
assert method == "GET" and target == "/users?id=7"

path, _, query = target.partition("?")
assert path == "/users" and query == "id=7"
user = int(query[3:])                           # skip "id=", then text to number
print(path, user + 1)
```

The program prints `/users 8`.

Three things in it surprise beginners:

- **A string never changes.** Python calls that *immutable*. Every method gives you a **new** string and leaves the old one as it was. If you don't keep the result, nothing happens.
- **`method, target = ...`** gives a name to each piece. The number of names must match the number of pieces, otherwise you get a `ValueError`. The name `_` is a normal name that tells readers "I don't need this one".
- **`"7"` and `7` are different things.** `"7" + "1"` is `"71"`. Use `int(text)` to get a number and `str(number)` to get text.

> [!TIP]
> An empty string has no first character, so `s[0] == "#"` fails on it. `s.startswith("#")` and `s[:1] == "#"` simply give `False`.

## Read a log line
id: log_line
difficulty: easy
minutes: 7
concepts: strings, partition, strip

A program writes log lines such as `ERROR: disk full`. The part before the **first** colon is the level, and the rest is the message.

Return a list of two strings: the level in small letters, and the message. Neither has spaces at its start or end. If the line has no colon, the level is `""` and the whole line is the message.

| `line` | Result |
|---|---|
| `"ERROR: disk full"` | `["error", "disk full"]` |
| `"Info: started at 10:30"` | `["info", "started at 10:30"]` |
| `"just text "` | `["", "just text"]` |

### Hints
- What are the pieces of the second example? Which of its two colons matters?
- One method in the table cuts at the first match only, and always gives three parts. What does its middle part tell you?
- Treat a line without a colon first, and return early. After that you only have to clean up two pieces.

### Starter
```python
def solve(line):
    pass
```

### Solution
```python
def solve(line):
    level, colon, message = line.partition(":")
    if colon == "":
        return ["", line.strip()]
    return [level.strip().lower(), message.strip()]
```

### Tests
```python
solve("ERROR: disk full") == ["error", "disk full"]
solve("Info: started at 10:30") == ["info", "started at 10:30"]
solve("just text ") == ["", "just text"]
solve("  WARN :  low memory  ") == ["warn", "low memory"]
solve("debug:") == ["debug", ""]
solve("") == ["", ""]
solve("Error: File Not Found") == ["error", "File Not Found"]
solve("Plain Text") == ["", "Plain Text"]
```

### Editorial
`partition` fits because it cuts once and never fails. `line.split(":")` would cut the time `10:30` as well. The middle part is the colon, or `""` if there was none, so it answers the question "did we find one?".

Only the level becomes lower case. If you call `line.lower()` at the start, the message changes too.

```python
def solve(line):
    level, colon, message = line.partition(":")
    if colon == "":
        return ["", line.strip()]
    return [level.strip().lower(), message.strip()]
```

## while, break and enumerate
id: py_loops
minutes: 12
summary: Loop until a condition changes, stop in the middle, and get positions together with items.
concepts: while, break, continue, enumerate, zip

How often can you halve 100, rounding down, until only 1 is left? You can't use `for` directly, because you would have to know the number of passes, and that's the question. You know only **when to stop**. That's what `while` is for. It checks its condition before each pass and goes on as long as it's true:

```pycon
>>> n = 100
>>> steps = 0
>>> while n > 1:
...     n = n // 2
...     steps += 1
>>> steps
6
```

| Check `n > 1` | `n` after the pass | `steps` after the pass |
|---|---|---|
| 100: true | 50 | 1 |
| 50: true | 25 | 2 |
| 25: true | 12 | 3 |
| 12: true | 6 | 4 |
| 6: true | 3 | 5 |
| 3: true | 1 | 6 |
| 1: false | the loop ends | |

Something inside the loop must bring the end closer. Here `n` shrinks on every pass. If you forget that line, the loop never ends. Stop such a program with Ctrl+C.

| Use | When | Example |
|---|---|---|
| `for` | you have the items, or know how many there are | every line of a file |
| `while` | only the data tells you when to stop | digits, as long as there are digits |

**Changing the course of a loop.** Both kinds of loop know these words:

| You write | What happens |
|---|---|
| `continue` | skip the rest of this pass and go on with the next one |
| `break` | leave the loop at once |
| `else:` level with `for` or `while` | runs after the loop, but only if no `break` happened |

The `else` is rare. Read it as "searched everything, found nothing".

**More than the item.** Sometimes you need the position too, or two lists at once:

| You write | The names get, pass by pass |
|---|---|
| `for i, c in enumerate("ab"):` | `0, "a"`, then `1, "b"` |
| `for n, c in enumerate("ab", 1):` | `1, "a"`, then `2, "b"` |
| `for name, limit in zip(["cpu", "disk"], [80, 90]):` | `"cpu", 80`, then `"disk", 90` |

`zip` stops at the end of the shorter list. Here is all of it in two small searches:

```python
def count_leading_digits(text):
    i = 0
    while i < len(text) and "0" <= text[i] <= "9":
        i += 1
    return i


assert count_leading_digits("250ms") == 3
assert count_leading_digits("ms") == 0          # not a single pass
assert count_leading_digits("42") == 2          # stopped by the end of the text


def first_failure(codes):
    for i, code in enumerate(codes):
        if code == 0:                           # 0 means "no answer yet"
            continue
        if code >= 500:
            break
    else:
        return None                             # no break: nothing failed
    return i, code


assert first_failure([200, 0, 204]) is None
print(first_failure([200, 0, 503, 500]))
```

The program prints `(2, 503)`.

**Why does `i < len(text)` come first?** `and` stops at the first part that is false. For `"42"`, `i` reaches 2, the first part is false, and `text[2]` is never read. The other way round, Python would read `text[2]` first and stop with an `IndexError`.

**Why can you compare characters with `<=`?** Every character has a number in a table called Unicode, and the digits `0` to `9` are neighbors in it. So `"0" <= c <= "9"` is true for exactly those ten. There is also a method `c.isdigit()`, but it accepts characters such as `²`, which `int` can't convert.

## Count the retries
id: retry_waits
difficulty: easy
minutes: 8
concepts: while, state, boundaries

A program can't reach a server, so it waits and tries again. It waits `first` seconds before the first retry, and then **twice as long** each time. All waits together must not take more than `budget` seconds.

Return how many retries fit. `first` is at least 1, and `budget` is at least 0.

With `first = 1` and `budget = 7`, the waits are 1, 2 and 4 seconds. That's 7 in total, so 3 retries fit. With `budget = 6`, only 2 fit.

### Hints
- Write a table for the example with three columns: the next wait, the time used so far, and the retries. What changes in each row?
- You don't know the number of passes, so use `while`. The question for each pass is: does the *next* wait still fit?
- The condition compares `used + wait` with `budget`. Try it on paper with `first = 5` and `budget = 4`.

### Starter
```python
def solve(first, budget):
    pass
```

### Solution
```python
def solve(first, budget):
    wait, used, retries = first, 0, 0
    while used + wait <= budget:
        used += wait
        wait *= 2
        retries += 1
    return retries
```

### Tests
```python
solve(1, 7) == 3
solve(1, 6) == 2
solve(5, 4) == 0
solve(5, 5) == 1
solve(3, 0) == 0
solve(10, 69) == 2
solve(10, 70) == 3
solve(1, 1000000) == 19
```

### Editorial
The loop asks before it spends: does the next wait fit? If you check `used <= budget` instead, you notice too late, after one wait too many. `budget = 7` and `budget = 6` are the two sides of that limit.

The order of the lines matters as well. Add `wait` to `used` first and double it afterwards, or the first wait is never counted.

Doubling the wait is common in real systems. It gives an overloaded server more and more time to recover.

```python
def solve(first, budget):
    wait, used, retries = first, 0, 0
    while used + wait <= budget:
        used += wait
        wait *= 2
        retries += 1
    return retries
```

## Loops that carry state
id: py_state
minutes: 8
summary: Keep a running value, decide per step whether it changes, and record it after every step.
concepts: loops, state, append

An account starts with 10 euros, and three things happen: 4 are paid out, someone asks for 20, and 5 are paid in. The bank refuses a payment the account can't cover. What does the account hold after each request?

To decide about a request, you don't need the whole history. You need one number, the balance right now. A value like this, which the loop carries from one pass to the next, is its **state**.

| Request | Balance before | Does it fit? | Balance after | Recorded so far |
|---|---|---|---|---|
| -4 | 10 | yes | 6 | `[6]` |
| -20 | 6 | no, refused | 6 | `[6, 6]` |
| +5 | 6 | yes | 11 | `[6, 6, 11]` |

The result is a list that grows. `[]` is an empty list, and `append` adds one item at its end:

```pycon
>>> history = []
>>> history.append(6)
>>> history.append(11)
>>> history
[6, 11]
```

Unlike a string method, `append` changes the list itself. It returns `None`, so don't write `history = history.append(6)`.

Before you write such a loop, answer three questions. The answers are almost the code:

| Question | Here | In the code |
|---|---|---|
| What is the state, and how does it start? | the balance, 10 | a line before the loop |
| When does a pass change it? | if the balance stays at 0 or more | inside the `if` |
| What do you record, and when? | the balance, after every request | in the loop, after the `if` |

```python
def balances(start, moves):
    balance = start
    history = []
    for amount in moves:
        if balance + amount >= 0:               # does the whole payment fit?
            balance += amount                   # only an accepted move changes the state
        history.append(balance)                 # every move is recorded
    return history


assert balances(10, [-4, -20, 5]) == [6, 6, 11]
assert balances(0, []) == []
assert balances(3, [-3, -1]) == [0, 0]          # exactly zero is allowed
print(balances(10, [-4, -20, 5]))
```

The program prints `[6, 6, 11]`.

The indentation carries the meaning. This is what happens to the example if you move the `append` line:

| `append` is | Result | Problem |
|---|---|---|
| level with `if` | `[6, 6, 11]` | none |
| inside the `if` | `[6, 11]` | the refused request is missing |
| level with `for` | `[11]` | only the last balance is recorded |

When a loop gives a wrong result, write the first table by hand for a small input. Then add a `print` of the state inside the loop. The first row that differs shows you where the bug is.

## Track a connection pool
id: remaining_seats
difficulty: easy
minutes: 10
concepts: loops, lists, state

Opening a connection to a database is slow, so servers keep a fixed number of them open and lend them out. That's called a **connection pool**. Programs ask it for several connections at a time.

`capacity` is the number of free connections at the start, and `requests` lists how many each program asks for. A program gets **all** the connections it asks for, or none if there aren't enough. A refused program doesn't stop the others: the next request is handled normally. Nothing is given back.

Return a list with the number of free connections **after each request**, refused or not. Requests are at least 1. `capacity` can be 0.

With `capacity = 4` and `requests = [3, 5, 1]`, return `[1, 1, 0]`: 3 are lent, 5 are refused, 1 is lent.

### Hints
- Answer the three questions from the lesson: what is the state, when does it change, and what is recorded when?
- Compare the request with what is free *now*. Which one line depends on the answer?
- How many entries does the result have for five requests, if two are refused? Your `append` has to run that often.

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
One entry per request, whatever the decision. Putting `append` inside the `if` drops refused requests, and `break` instead of skipping would stop serving smaller requests that still fit. 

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
minutes: 10
summary: Move an index over the part you recognize, cut there, and look the rest up in a dict.
concepts: while, slicing, dict lookup, validation

A theater ticket says `C14`: row C, seat 14. You want the letter and the number separately. `split` can't help, because nothing stands between the parts. `text[:1]` and `text[1:]` work for this ticket, but not for a large hall with a row `AB`.

So find the border. Start at index 0 and move forward as long as the characters are letters. Where you stop, you cut:

```text
A B 1 2          i stops at 2
    ▲            text[:2] = "AB"   text[2:] = "12"
```

| `i` | `text[i]` | A letter? | |
|---|---|---|---|
| 0 | `A` | yes | move on |
| 1 | `B` | yes | move on |
| 2 | `1` | no | stop, cut here |

This is called **scanning**. It's the digit loop from two lessons ago, used on letters.

**Looking up what you found.** Often the second part must be one of a few known words, such as the `K` in `64K`. You could write a chain of `if unit == "K"`, `elif unit == "M"` and so on. A table is shorter. Python's table is the **dict** (dictionary): it stores pairs of a key and a value, and finds the value for a key. With `sizes = {"K": 1024, "M": 1048576}`:

| You write | You get | Meaning |
|---|---|---|
| `sizes["K"]` | `1024` | the value for this key |
| `sizes["G"]` | a `KeyError` | the key must exist |
| `"G" in sizes` | `False` | is there such a **key**? |
| `sizes.get("G")` | `None` | like `[]`, but `None` if it's missing |
| `sizes.get("G", 1)` | `1` | with your own default value |

Chapter 3 has more about dicts. Looking things up is enough for now.

```python
SIZES = {"K": 1024, "M": 1024 * 1024}


def split_letters(text):
    i = 0
    while i < len(text) and "A" <= text[i] <= "Z":
        i += 1
    return text[:i], text[i:]


assert split_letters("AB12") == ("AB", "12")
assert split_letters("12") == ("", "12")        # i stayed 0: no letters
assert split_letters("AB") == ("AB", "")        # i went to the end: nothing follows


def seat(text):
    """'C14' -> ('C', 14). None if the text isn't a row and a number."""
    row, number = split_letters(text)
    if row == "" or not (number.isascii() and number.isdecimal()):
        return None
    return row, int(number)


assert seat("14") is None                       # no row
assert seat("C") is None                        # no number
assert seat("C14x") is None                     # something follows
print(seat("AB14"), SIZES["M"])
```

The program prints `('AB', 14) 1048576`.

`number.isascii() and number.isdecimal()` is true if the text is not empty and has only the digits 0 to 9. The text in `"""` at the top of `seat` is a **docstring**. It tells readers what the function does.

**Scanning isn't checking.** After the scan you have two parts, and three things can still be wrong:

| Wrong | Example | Caught by |
|---|---|---|
| the first part is empty | `14` | `row == ""` |
| the second part is empty | `C` | `isdecimal()`, which is `False` for `""` |
| something unexpected follows | `C14x` | `isdecimal()` looks at **all** of the rest |

The last one is the most common bug in parsers: they read what they know and ignore what comes after. Always check that the whole text is accounted for.

## Parse one duration component
id: duration_part
difficulty: easy
minutes: 10
concepts: strings, loops, validation

Settings files write times as `90s` or `250ms`, because that's easy to read. Programs need one number in one unit. Write `solve(text)`, which turns one such time into milliseconds.

- The text is one or more digits `0` to `9`, followed by exactly one unit.
- Everything else gives `None`: no digits, no unit, an unknown unit, a sign, a space, or text after the unit.

| Unit | Means | Milliseconds |
|---|---|---|
| `d` | day | 86 400 000 |
| `h` | hour | 3 600 000 |
| `m` | minute | 60 000 |
| `s` | second | 1000 |
| `ms` | millisecond | 1 |

`"90s"` gives 90000 and `"250ms"` gives 250. `"5x"` and `"s"` give `None`.

### Hints
- Where is the border in `250ms`? Which loop from the lesson finds it, and what do you change in its condition?
- Put the unit table into a dict. What is left after the digits must be one of its keys, as a whole.
- Go through the ways a text can be wrong: `s`, `15`, `5x`, `5sms`. Two checks after the scan catch all four.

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
minutes: 12
summary: Remove one known piece at a time from the front, and remember enough to reject a wrong order.
concepts: parsing, tokens, state, validation

In the last lab the text had two parts. What if you don't know how many there are? Roman numerals are a good example: `XXIV` is 24, `V` is 5. A program that reads text by rules like these is a **parser**.

You read `XXIV` from the left: an X, another X, then IV. Each piece you recognize is called a **token**. We stay below 40, where five tokens are enough:

| Token | `X` | `IX` | `V` | `IV` | `I` |
|---|---|---|---|---|---|
| Value | 10 | 9 | 5 | 4 | 1 |

The parser repeats one step: find the token at the front, add its value, cut it off. When nothing is left, it's done:

| Rest before | Token | Total | Rest after |
|---|---|---|---|
| `XXIV` | `X` | 10 | `XIV` |
| `XIV` | `X` | 20 | `IV` |
| `IV` | `IV` | 24 | empty: done |

Cutting is a slice: `rest[len(token):]` is everything after the token. If no token fits at the front, the text is invalid.

Two details need thought.

**Which token do you try first?** `IV` starts with `I`, so both fit at the front of `IV`. If you take `I`, a `V` is left over that no rule allows after an `I`, and a valid number is rejected. When one token is the beginning of another, try the longer one first.

**Is the order allowed?** `VX` has valid tokens, but it isn't a number. To notice that, the parser must remember something about the past. In the table above, a valid number only moves from left to right, or stays where it is. So it's enough to remember the position of the last token. That's one more piece of state.

```python
TOKENS = [("X", 10), ("IX", 9), ("V", 5), ("IV", 4), ("I", 1)]


def find_token(rest, start):
    """Position of the token at the front of rest, searching from start on."""
    for i, (name, value) in enumerate(TOKENS):
        if i >= start and rest.startswith(name):
            return i
    return None


def roman(text):
    rest, total, last = text, 0, 0
    while rest != "":
        i = find_token(rest, last)
        if i is None:
            return None                         # nothing fits here
        name, value = TOKENS[i]
        total += value
        last = i                                # never go back before this one
        rest = rest[len(name):]                 # cut the token off
    return total


assert roman("XXIV") == 24
assert roman("VX") is None                      # wrong order
assert roman("XZ") is None                      # unknown character
print(roman("IV"), roman("XIV"), roman("XXXIX"))
```

The program prints `4 14 39`.

`for i, (name, value) in enumerate(TOKENS)` takes each pair apart: `i` is the position, and the pair's two parts get a name each.

**Does the loop always end?** Every pass either returns or makes `rest` shorter, so yes. Ask this about each parser you write.

**What the parser doesn't notice.** `rest`, `total` and `last` are everything it knows. It still accepts `IIIII`, because nothing counts repetitions, and it gives 0 for an empty text. Both are decisions you have to make for your own format. In the next lab, each unit may appear at most once. How do you have to change `i >= start` for that?

## Parse a duration string
id: parse_duration
difficulty: medium
minutes: 20
concepts: strings, parsing, validation

People write longer times with several units: `1h30m` is an hour and a half. Write `solve(text)`, which turns such a text into **milliseconds**, or returns `None` if it's invalid.

- The units are the same as before: `d`, `h`, `m`, `s` and `ms` (86 400 000, 3 600 000, 60 000, 1000 and 1 ms).
- Each part is one or more digits `0` to `9` and a unit. Nothing stands between the parts.
- Units go from large to small, each at most once. `1m1h` and `5m5m` are invalid.
- The empty text, a number without a unit, spaces and signs are invalid. `0s` is valid and equals 0.
- Zeros at the front are allowed. Numbers can be very large, which Python handles by itself.

`"1h30m"` gives 5400000, `"2m500ms"` gives 120500, and `"1m1h"` gives `None`.

### Hints
- Write the table from the lesson for `2m500ms`: rest before, number, unit, total, rest after. One row is one pass of your loop.
- Each pass has two steps you know: scan the digits, then recognize the unit. After the digits of `500ms`, two units fit at the front. Which one do you try first?
- For the order, remember the position of the last unit in a list from large to small. The next position must be larger, not just as large.
- If `500ms` gives `None` or a huge number, print `rest` and the unit on each pass.

### Starter
```python
def solve(text):
    pass
```

### Solution
```python
UNIT_MS = {"d": 86_400_000, "h": 3_600_000, "m": 60_000, "s": 1000, "ms": 1}
ORDER = ["d", "h", "m", "s", "ms"]


def solve(text):
    if text == "":
        return None
    rest, total, last = text, 0, -1
    while rest != "":
        i = 0
        while i < len(rest) and "0" <= rest[i] <= "9":
            i += 1
        number, rest = rest[:i], rest[i:]
        unit = rest[:1]
        if rest.startswith("ms"):               # before "m", which also fits
            unit = "ms"
        if number == "" or unit not in ORDER:
            return None
        rank = ORDER.index(unit)                # its position in the list
        if rank <= last:
            return None
        total += int(number) * UNIT_MS[unit]
        last = rank
        rest = rest[len(unit):]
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
Scan left to right: digits, then a unit. The ordering rule is what makes the format unambiguous, so enforce it with a rank, the position in `ORDER`, that must grow with every component. Two traps catch most first attempts: matching `m` before `ms` (so `500ms` parses as 500 minutes followed by a stray `s`), and `isdigit()`, which accepts superscripts and other Unicode digits that `int()` then rejects or misreads.

Later you will meet regular expressions, a small language for text patterns. They are a fine alternative here: `(?:(\d+)d)?(?:(\d+)h)?(?:(\d+)m(?!s))?(?:(\d+)s)?(?:(\d+)ms)?` with `re.fullmatch` and the `re.ASCII` flag, plus a separate check for the empty string. Linear time either way.

```python
UNIT_MS = {"d": 86_400_000, "h": 3_600_000, "m": 60_000, "s": 1000, "ms": 1}
ORDER = ["d", "h", "m", "s", "ms"]


def solve(text):
    if text == "":
        return None
    rest, total, last = text, 0, -1
    while rest != "":
        i = 0
        while i < len(rest) and "0" <= rest[i] <= "9":
            i += 1
        number, rest = rest[:i], rest[i:]
        unit = rest[:1]
        if rest.startswith("ms"):               # before "m", which also fits
            unit = "ms"
        if number == "" or unit not in ORDER:
            return None
        rank = ORDER.index(unit)                # its position in the list
        if rank <= last:
            return None
        total += int(number) * UNIT_MS[unit]
        last = rank
        rest = rest[len(unit):]
    return total
```

## Errors: raise and catch
id: py_exceptions
minutes: 14
summary: Read a traceback, signal a problem with raise, and handle it where you know what to do.
concepts: exceptions, raise, try, except, finally, tracebacks

A program reads port numbers from a settings file, and someone wrote `http` instead of `80`. This is what Python shows:

```text
Traceback (most recent call last):
  File "ports.py", line 9, in <module>
    load("http")
  File "ports.py", line 6, in load
    return parse_port(line)
  File "ports.py", line 2, in parse_port
    return int(text)
ValueError: invalid literal for int() with base 10: 'http'
```

It looks alarming, but it's the most useful help you get. Read it **from the bottom up**:

| Part | Tells you |
|---|---|
| the last line | what happened: the kind of error and a message |
| the entry above it | where it happened: file, line and function |
| the entries further up | who called that function, back to the start of the program |

Newer Python versions also mark the exact spot with `^^^^`. The error may appear in a function you didn't write. Then go up until you find a line of your own.

What you see is an **exception**. When a function can't do its job, it stops at once. Then its caller stops, then the caller's caller, until some function handles the problem. If none does, the program ends with a traceback. These are the kinds you will meet first:

| Kind | Meaning | Example |
|---|---|---|
| `NameError` | unknown name, often a typo | `prnit("a")` |
| `TypeError` | the wrong type of value | `"a" + 1` |
| `ValueError` | the right type, but an unusable value | `int("http")` |
| `ZeroDivisionError` | a division by zero | `1 / 0` |
| `IndexError` | no such position | `[7][3]` |
| `KeyError` | no such key in a dict | `{"a": 1}["b"]` |
| `FileNotFoundError` | no such file | `open("missing.txt")` |

So far you returned `None` for bad input. That works if every caller remembers to check. If one forgets, `None` travels on and causes trouble somewhere else. An exception can't be overlooked.

**Handling an exception.** You may not want to stop the whole program for one bad line:

| You write | Meaning |
|---|---|
| `try:` | run these lines; if one fails, skip the rest of them |
| `except ValueError:` | runs only if a `ValueError` happened |
| `except ValueError as e:` | the same, and `e` is the exception; `str(e)` is its message |
| `finally:` | runs in every case, with or without an error |
| `raise ValueError("port out of range")` | stop here and report a problem yourself |

```python
def parse_port(text):
    port = int(text)                            # may raise a ValueError itself
    if not 1 <= port <= 65535:
        raise ValueError(f"port out of range: {port}")
    return port


def load(lines):
    ports, problems = [], []
    for number, line in enumerate(lines, 1):
        try:
            ports.append(parse_port(line))
        except ValueError as e:
            problems.append(f"line {number}: {e}")   # note it, go on with the next line
    return ports, problems


ports, problems = load(["80", "http", "99999", "443"])
assert ports == [80, 443]
assert problems[0] == "line 2: invalid literal for int() with base 10: 'http'"
assert problems[1] == "line 3: port out of range: 99999"

steps = []
try:
    steps.append("open")
    parse_port("x")
    steps.append("never reached")
except ValueError:
    steps.append("handle")
finally:
    steps.append("close")
print(ports, steps)
```

The program prints `[80, 443] ['open', 'handle', 'close']`.

**Who raises, and who catches?** `parse_port` knows *what* is wrong, but not what to do about it. Maybe the program should stop, maybe it should ask again. So it raises. `load` knows what to do, which is to report the line and continue. So it catches.

Three habits keep error handling honest:

| Do | Because |
|---|---|
| name the exception you expect | a bare `except:` also hides your own typos |
| put little inside `try`, ideally the one call that can fail | otherwise you catch errors you didn't think of |
| catch only if you can do something useful | a crash with a traceback is better than a wrong result |

> [!TIP]
> In an f-string, `{text!r}` shows a value the way you would type it, with quotes. That makes `''` and `' 80'` visible in error messages.

## Add up the good lines
id: sum_lines
difficulty: easy
minutes: 8
concepts: exceptions, try, except, enumerate

Someone typed numbers into a file, one per line, and made a few mistakes. Add up the lines that are whole numbers and report the others.

Return a list of two things: the total, and a list of the numbers of the bad lines. Lines are counted from 1. A line is good if `int(line)` accepts it, so `" 7 "` and `"-3"` are good, while `""` and `"2.5"` are bad.

With `["10", "ten", "-3"]`, return `[7, [2]]`.

### Hints
- How do you find out whether `int` accepts a line? You don't have to look at the characters yourself.
- Two things change from line to line: the total and the list of bad lines. Which one changes in `try`, and which in `except`?
- `enumerate` can start counting at 1.

### Starter
```python
def solve(lines):
    pass
```

### Solution
```python
def solve(lines):
    total, bad = 0, []
    for number, line in enumerate(lines, 1):
        try:
            total += int(line)
        except ValueError:
            bad.append(number)
    return [total, bad]
```

### Tests
```python
solve(["10", "ten", "-3"]) == [7, [2]]
solve([]) == [0, []]
solve(["1", "2", "3"]) == [6, []]
solve(["", "2.5", "x"]) == [0, [1, 2, 3]]
solve([" 7 ", "+5"]) == [12, []]
solve(["x", "1", "x", "2"]) == [3, [1, 3]]
solve(["²", "4"]) == [4, [1]]
```

### Editorial
Python programmers often try first and handle the failure, instead of checking beforehand. Your own check would have to repeat every rule of `int`: spaces around the number, signs, and characters such as `²`. `line.isdigit()` gets all three wrong.

The `try` must be **inside** the loop. If the loop is inside the `try`, the first bad line ends everything.

If `int` fails, `total += int(line)` never gets to the addition, so the total stays correct.

```python
def solve(lines):
    total, bad = 0, []
    for number, line in enumerate(lines, 1):
        try:
            total += int(line)
        except ValueError:
            bad.append(number)
    return [total, bad]
```

# 3 · Lists, tuples, dicts and sets
Core: The four built-in containers, what makes some operations fast and others slow, and sorting.

## Lists and tuples
id: py_collections
minutes: 13
summary: A list grows and changes in place; a tuple is a fixed record. Slices, unpacking and what each operation costs.
concepts: list, tuple, slicing, unpacking, append

> [!NOTE]
> After this chapter you can:
> - choose between a list, a tuple, a dict and a set (labs *Find what to reorder* and *Add up a shopping cart*)
> - collect items into groups (lab *Build an inverted index*)
> - sort by several rules at once (lab *Rank endpoints by traffic*)
> - remember what came before, in one step per item (lab *Flag retried requests*)
> - merge overlapping time spans, also for very large inputs (lab *Merge outage windows*)

A small shop keeps the prices of the day's sales. In the morning there are none, and nobody knows how many there will be in the evening. You can't make a name for each (`price1`, `price2`, …). You need one name for a row of values that can grow. That's a **list**.

A list works like a string in many ways. Its items have an index from 0, and slices follow the same rules. With `xs = [5, 3, 8]`:

| You write | You get | Watch out |
|---|---|---|
| `xs[0]`, `xs[-1]` | `5`, `8` | `xs[3]` is an `IndexError` |
| `xs[1:]` | `[3, 8]` | a slice is a **new** list |
| `len(xs)` | `3` | |
| `8 in xs` | `True` | looks at the items one after another |
| `xs + [1]` | `[5, 3, 8, 1]` | a new list, `xs` stays as it was |
| `sum(xs)`, `min(xs)`, `max(xs)` | `16`, `3`, `8` | `min([])` and `max([])` are errors |
| `sorted(xs)` | `[3, 5, 8]` | a new list, `xs` stays as it was |

One thing is different: a string never changes, but a list can. Each row starts again from `xs = [5, 3, 8]`:

| You write | `xs` afterwards | The call returns |
|---|---|---|
| `xs[0] = 6` | `[6, 3, 8]` | |
| `xs.append(1)` | `[5, 3, 8, 1]` | `None` |
| `xs.extend([1, 2])` | `[5, 3, 8, 1, 2]` | `None` |
| `xs.insert(0, 9)` | `[9, 5, 3, 8]` | `None` |
| `xs.pop()` | `[5, 3]` | the removed item, `8` |
| `xs.sort()` | `[3, 5, 8]` | `None` |
| `xs.reverse()` | `[8, 3, 5]` | `None` |

> [!WARNING]
> `xs = xs.sort()` sorts the list and then loses it, because `sort` returns `None`. Write `xs.sort()` alone, or `ys = sorted(xs)`.

**What is fast, and why.** Inside the computer, a list is a row of numbered slots with some free space at the end:

```text
index    0    1    2    3
       ┌────┬────┬────┬────┬ ─ ─ ┐
       │ 5  │ 3  │ 8  │ 1  │ free
       └────┴────┴────┴────┴ ─ ─ ┘
```

| Operation | What happens | Time |
|---|---|---|
| `xs[2]` | jump straight to slot 2 | the same for ten items or ten million |
| `xs.append(x)`, `xs.pop()` | use the last slot | the same |
| `xs.insert(0, x)`, `xs.pop(0)` | every other item moves by one slot | grows with the list |
| `x in xs` | look at one slot after another | grows with the list |

**Tuples: one thing with several parts.** A sale has a name and a price. They belong together, and there will never be a third part. For that there is the **tuple**, written with parentheses. You can read it like a list, but not change it:

| | List `[5, 3, 8]` | Tuple `("tea", 3)` |
|---|---|---|
| Use it for | many things of the same kind | one thing with a few parts |
| Can change | yes | no: `t[0] = 1` is a `TypeError` |
| Can be a key in a dict | no | yes, if its parts can't change either |

To use the parts, give each one a name. This is called **unpacking**, and it works in a `for` line too:

| You write | Result |
|---|---|
| `name, price = ("tea", 3)` | `name` is `"tea"`, `price` is `3` |
| `first, *rest = [5, 3, 8]` | `first` is `5`, `rest` is `[3, 8]` |
| `a, b = b, a` | `a` and `b` swap their values |

```python
sales = [("tea", 3), ("cake", 5), ("coffee", 4)]

expensive = []
for name, price in sales:                       # unpack each row
    if price >= 4:
        expensive.append(name)
assert expensive == ["cake", "coffee"]

prices = []
for _, price in sales:
    prices.append(price)
in_order = prices[:]                            # a slice of everything is a copy
in_order.sort()                                 # changes only the copy
assert prices == [3, 5, 4]
print(expensive, in_order, sum(prices))
```

The program prints `['cake', 'coffee'] [3, 4, 5] 12`.

Unpacking makes code readable. `for name, price in sales` says what the parts are, while `row[0]` and `row[1]` make the reader count.

Why the copy? Without `[:]`, `in_order` would be a second name for the **same** list, as you saw in chapter 1, and sorting it would change `prices` too.

## Find what to reorder
id: low_stock
difficulty: easy
minutes: 6
concepts: lists, unpacking, append

A shop's stock list has one row per product: `[name, stock, minimum]`. A product must be reordered when its stock is **below** the minimum.

Return a list with the names of those products, in the order of the stock list.

With `[["tea", 2, 5], ["milk", 9, 4], ["salt", 3, 3]]`, return `["tea"]`. There is enough salt: 3 isn't below 3.

### Hints
- Which question do you ask about each row? Say it with the names of the three parts, not with positions.
- Unpack the row in the `for` line, so that you can use those names.
- Start with an empty list and append the names that fit.

### Starter
```python
def solve(rows):
    pass
```

### Solution
```python
def solve(rows):
    names = []
    for name, stock, minimum in rows:
        if stock < minimum:
            names.append(name)
    return names
```

### Tests
```python
solve([["tea", 2, 5], ["milk", 9, 4], ["salt", 3, 3]]) == ["tea"]
solve([]) == []
solve([["a", 0, 1], ["b", 1, 1], ["c", 2, 1]]) == ["a"]
solve([["z", 1, 9], ["a", 1, 9], ["z", 0, 9]]) == ["z", "a", "z"]
solve([["x", 0, 0]]) == []
```

### Editorial
Three names in the `for` line replace `row[0]`, `row[1]` and `row[2]`. With `if stock < minimum`, a mistake such as swapping the two is easy to see. With `if row[1] < row[2]` it isn't.

```python
def solve(rows):
    names = []
    for name, stock, minimum in rows:
        if stock < minimum:
            names.append(name)
    return names
```

## Dicts and sets
id: py_dicts
minutes: 13
summary: Find things by key in one step, and how hashing makes that possible.
concepts: dict, set, hashing, get, items

You have 100 000 users in a list of pairs, `("mia", 31)` and so on. How old is Mia? With a list, you look at one pair after another, on average 50 000 of them. For the next user you start again.

In chapter 2 you looked up a unit in a small **dict**. A dict goes straight to the entry for a key, whether it holds ten entries or ten million. With `ages = {"mia": 31, "bob": 12}`:

| You write | You get | Watch out |
|---|---|---|
| `ages["mia"]` | `31` | an unknown key is a `KeyError` |
| `ages.get("zoe", 0)` | `0` | the default is returned, not stored |
| `"bob" in ages` | `True` | looks at the keys, not at the values |
| `len(ages)` | `2` | number of pairs |
| `list(ages)` | `["mia", "bob"]` | the keys, in the order they were added |
| `list(ages.values())` | `[31, 12]` | |
| `list(ages.items())` | `[("mia", 31), ("bob", 12)]` | pairs, ready to unpack |

These change it. Each row starts from the same `ages`:

| You write | `ages` afterwards |
|---|---|
| `ages["cy"] = 45` | `{"mia": 31, "bob": 12, "cy": 45}` |
| `ages["mia"] = 32` | `{"mia": 32, "bob": 12}`: a key exists only once |
| `ages["mia"] += 1` | `{"mia": 32, "bob": 12}`: the key must exist already |
| `del ages["bob"]` | `{"mia": 31}` |

**How does it find the entry so fast?** With a trick called **hashing**. A dict keeps its entries in numbered slots. From the key, it computes a number, the *hash*, which says where to put the entry. To find the key again, it computes the same number and goes to the same place:

```text
"mia" ──hash──▶ 5 ──▶ slot 5: ("mia", 31)
```

This works only if the key never changes. Otherwise Python would look in the wrong slot. So strings, numbers and tuples of them can be keys. A list can't: you get `TypeError: unhashable type`.

**Counting** is the most common use of a dict: one counter per key. Follow the words `the`, `cat`, `the`:

| `w` | `counts.get(w, 0)` | `counts` afterwards |
|---|---|---|
| `the` | 0, not there yet | `{"the": 1}` |
| `cat` | 0, not there yet | `{"the": 1, "cat": 1}` |
| `the` | 1 | `{"the": 2, "cat": 1}` |

**Sets: only the keys.** Sometimes there is no value to store, and the only question is "is this in there?". A **set** is made for that. It holds each item once. With `a = {1, 2}` and `b = {2, 3}`:

| You write | You get | Meaning |
|---|---|---|
| `2 in a` | `True` | as fast as in a dict |
| `a & b` | `{2}` | in both |
| `a \| b` | `{1, 2, 3}` | in at least one |
| `a - b` | `{1}` | in `a` but not in `b` |
| `len({3, 3, 3})` | `1` | duplicates disappear |
| `set([3, 1, 3])` | `{1, 3}` | make a set from a list |
| `a.add(5)` | `None` | changes `a` to `{1, 2, 5}` |

An empty set is `set()`, because `{}` is an empty dict.

```python
def count_words(words):
    counts = {}
    for w in words:
        counts[w] = counts.get(w, 0) + 1
    return counts


counts = count_words("the cat and the hat".split())
assert counts == {"the": 2, "cat": 1, "and": 1, "hat": 1}

for word, n in counts.items():                  # key and value together
    if n > 1:
        print(word, "appears", n, "times;", end=" ")

known = {"the", "and"}
unknown = set(counts) - known                   # set(counts) takes the keys
print(sorted(unknown))
```

The program prints `the appears 2 times; ['cat', 'hat']`.

A dict keeps the order in which its keys were added. A set has **no** order you can rely on. Use `sorted` before you print or return its items, as the last line does. (`end=" "` makes `print` finish with a space instead of a new line.)

**Which container?** Ask what you will do with it most often:

| You need | Use |
|---|---|
| things in order, one after another | list |
| a few parts that belong together | tuple |
| the value that belongs to a key | dict |
| only "is it in there?", or no duplicates | set |

## Add up a shopping cart
id: cart_total
difficulty: easy
minutes: 9
concepts: dicts, sets, sorting

An online shop has its prices in a dict, and the cart is a list of product names. A product that is in the cart twice is paid twice. Some names may not be in the price list, for example because the shop no longer sells them.

Return a list of two things: the total of all known products, and the unknown names, sorted and each only once.

With `prices = {"tea": 3, "milk": 2}` and `cart = ["tea", "rice", "tea", "rice"]`, return `[6, ["rice"]]`.

A price can be 0, for a free sample. That product is known.

### Hints
- For each name in the cart there are two cases. Which question separates them, and which container answers it in one step?
- Each unknown name should appear only once. Which container takes care of that?
- If your free sample ends up among the unknown names, look at your condition. What does `if` make of the value 0?

### Starter
```python
def solve(prices, cart):
    pass
```

### Solution
```python
def solve(prices, cart):
    total = 0
    unknown = set()
    for name in cart:
        if name in prices:
            total += prices[name]
        else:
            unknown.add(name)
    return [total, sorted(unknown)]
```

### Tests
```python
solve({"tea": 3, "milk": 2}, ["tea", "rice", "tea", "rice"]) == [6, ["rice"]]
solve({}, []) == [0, []]
solve({"tea": 3}, []) == [0, []]
solve({"sample": 0, "tea": 3}, ["sample", "tea"]) == [3, []]
solve({"a": 1}, ["z", "b", "a", "m", "b"]) == [1, ["b", "m", "z"]]
solve({}, ["x"]) == [0, ["x"]]
```

### Editorial
`name in prices` asks exactly the right question: is there an entry? `if prices.get(name):` looks similar, but it also says no when the price is 0.

`sorted` turns the set into a list with a fixed order. Returning `list(unknown)` might work in one run and fail in the next.

```python
def solve(prices, cart):
    total = 0
    unknown = set()
    for name in cart:
        if name in prices:
            total += prices[name]
        else:
            unknown.add(name)
    return [total, sorted(unknown)]
```

## How running time grows
id: py_big_o
minutes: 10
summary: Count steps instead of seconds, read O(n) and O(n²), and see why a loop inside a loop fails on big inputs.
concepts: complexity, O notation, linear, quadratic

You write a program that finds out whether two customer lists share a name. You try it with ten names each, and it answers at once. Then someone runs it with 200 000 names each, and an hour later it's still running. The result would be correct. Nobody waits for it.

You could have known that before, without a clock. Don't measure seconds, which differ from computer to computer. Count the **steps**, and ask how their number grows when the input grows.

The program below does the job in two ways and counts its steps. The slow way compares each name in `a` with each name in `b`. The fast way puts `a` into a set first:

```python
def shared_slow(a, b):
    steps = 0
    for x in a:
        for y in b:                             # all of b, for every x
            steps += 1
            if x == y:
                return True, steps
    return False, steps


def shared_fast(a, b):
    known = set(a)                              # len(a) steps, once
    steps = len(a)
    for y in b:
        steps += 1                              # one lookup, whatever the size of known
        if y in known:
            return True, steps
    return False, steps


for n in (10, 100, 1000):
    a, b = list(range(n)), list(range(n, 2 * n))   # nothing in common: the worst case
    print(n, shared_slow(a, b)[1], shared_fast(a, b)[1], end="; ")
```

The program prints `10 100 20; 100 10000 200; 1000 1000000 2000;`.

| Items in each list | Slow way | Fast way |
|---|---|---|
| 10 | 100 | 20 |
| 100 | 10 000 | 200 |
| 1000 | 1 000 000 | 2000 |
| 200 000 | 40 000 000 000 | 400 000 |

Ten times the input means **ten** times the steps for the fast way, and a **hundred** times for the slow way. Python does very roughly 10 to 50 million simple steps per second. So with 200 000 items, one takes a moment and the other a quarter of an hour or more.

**O notation** is the short way to write how the steps grow. `n` is the size of the input. The fast way takes `2 * n` steps, but the 2 is dropped, because it doesn't change the growth: it's O(n), read "order n". The slow way is O(n²).

| Written | Name | Ten times the input means | Typical code | Steps for n = 200 000 |
|---|---|---|---|---|
| O(1) | constant | the same | `d[key]`, `x in some_set`, `xs.append(x)` | 1 |
| O(log n) | logarithmic | a few steps more | halving again and again | 18 |
| O(n) | linear | 10 times the steps | one loop, `x in some_list`, `sum(xs)` | 200 000 |
| O(n log n) | | a bit more than 10 times | sorting | 3.5 million |
| O(n²) | quadratic | 100 times the steps | a loop inside a loop | 40 billion |

**Hidden loops** are the dangerous ones. These look like one step, but each goes through the list:

| Looks harmless | Really does | Often better |
|---|---|---|
| `x in some_list` | compares item by item | a set |
| `min(xs)`, `sum(xs)` | visits all items | keep a running value |
| `xs.insert(0, x)`, `xs.pop(0)` | moves all items | work at the end of the list |
| `xs[1:]` | copies almost all items | keep an index |

Used once, they're fine. Inside a loop, they make it quadratic. So when an input can be large, ask about every line in the loop: what does it cost, and how often does it run? From here on, some labs also test your code on large inputs.

## Comprehensions
id: py_comprehensions
minutes: 9
summary: Build a list, dict or set in one expression, and know when a plain loop reads better.
concepts: list comprehension, dict comprehension, filtering, any, all

You have written this kind of loop several times now: start with an empty list, go through some items, append something for each that fits.

```pycon
>>> sizes = [40, 5, 120]
>>> out = []
>>> for s in sizes:
...     if s > 30:
...         out.append(s * 2)
>>> out
[80, 240]
```

Only three parts of it are special: which items, which condition, and what to append. The rest is the same each time. A **comprehension** contains just those three parts:

```pycon
>>> [s * 2 for s in sizes if s > 30]
[80, 240]
```

| Part | In the loop | In the comprehension |
|---|---|---|
| what to collect | `out.append(s * 2)` | `s * 2`, at the front |
| the items | `for s in sizes:` | `for s in sizes` |
| the condition | `if s > 30:` | `if s > 30`, can be left out |

Read it from the middle: **for** each `s` in `sizes`, **if** it's greater than 30, take `s * 2`.

The brackets decide what you build. With `sizes = [40, 5, 120]`:

| You write | You get |
|---|---|
| `[s // 10 for s in sizes]` | a list: `[4, 0, 12]` |
| `{s % 2 for s in sizes}` | a set: `{0, 1}` |
| `{s: s > 30 for s in sizes}` | a dict: `{40: True, 5: False, 120: True}` |
| `sum(s for s in sizes if s > 30)` | `160`; inside a call you need no brackets |
| `any(s > 100 for s in sizes)` | `True`: at least one fits |
| `all(s > 100 for s in sizes)` | `False`: not every one fits |

`any` and `all` stop as soon as the answer is certain. For an empty list, `any` is `False` and `all` is `True`, because no item breaks the rule.

```python
files = [("a.log", 40), ("b.txt", 5), ("c.log", 120)]

names = [name for name, _ in files]
logs = {name: size for name, size in files if name.endswith(".log")}
endings = {name.split(".")[1] for name, _ in files}
assert names == ["a.log", "b.txt", "c.log"]
assert logs == {"a.log": 40, "c.log": 120}
assert endings == {"log", "txt"}
assert sum(size for _, size in files) == 165

grid = [[0] * 3 for _ in range(2)]              # two separate rows
grid[0][1] = 7
print(logs, grid)
```

The program prints `{'a.log': 40, 'c.log': 120} [[0, 7, 0], [0, 0, 0]]`.

The `grid` line avoids a trap. `[0] * 3` is `[0, 0, 0]`, but `[[0] * 3] * 2` holds the **same** inner list twice. If you change one row, both change. The comprehension runs `[0] * 3` once per pass, so it makes a new row each time.

**When is a loop better?**

| Use a comprehension if | Use a loop if |
|---|---|
| it fits on one line | there are several steps per item |
| it only builds a value | it also prints, writes or changes something |
| each item stands alone | an item depends on earlier ones |
| | you need `break`, or `try` and `except` |

## Group into a dict of sets
id: py_groups
minutes: 9
summary: Collect items under a key, create each group on first use, and return a predictable order.
concepts: dict, set, setdefault, grouping, sorting

A system writes down each login as a pair of region and user. Which users were seen in each region? The input is a flat list, and the answer needs one collection **per region**:

```text
("eu", "ann")                      "eu" ──▶ {"ann", "cy"}
("us", "bob")        ──────▶       "us" ──▶ {"bob"}
("eu", "cy")
```

This is called **grouping**, and you will need it all the time: errors per server, orders per customer, pages per word. The result is a dict whose values are collections.

The awkward part is the first item of each group. `groups["eu"].add("ann")` is a `KeyError` as long as there is no set under `"eu"`. You can check for that first:

```pycon
>>> groups = {}
>>> if "eu" not in groups:
...     groups["eu"] = set()
>>> groups["eu"].add("ann")
>>> groups
{'eu': {'ann'}}
```

Because this is so common, there is one call for it. `groups.setdefault(key, new)` returns the value under `key`. If there is none, it stores `new` there first:

| Pair | Is there a group? | `groups` after `groups.setdefault(region, set()).add(name)` |
|---|---|---|
| `eu`, `ann` | no, a new set is stored | `{"eu": {"ann"}}` |
| `us`, `bob` | no, a new set is stored | `{"eu": {"ann"}, "us": {"bob"}}` |
| `eu`, `cy` | yes, it's used | `{"eu": {"ann", "cy"}, "us": {"bob"}}` |

What you keep per group depends on the question:

| Question | Value per key | Update |
|---|---|---|
| which ones, without duplicates? | a set | `groups.setdefault(key, set()).add(x)` |
| all of them, in order? | a list | `groups.setdefault(key, []).append(x)` |
| how many? | a number | `counts[key] = counts.get(key, 0) + 1` |

```python
logins = [["eu", "Ann"], ["us", "bob"], ["eu", "ann"], ["eu", "Cy"]]

by_region = {}
for region, name in logins:
    by_region.setdefault(region, set()).add(name.lower())
assert by_region["eu"] == {"ann", "cy"}         # Ann and ann became one

table = []
for region, names in sorted(by_region.items()):   # sorted by region
    table.append([region, sorted(names)])         # a set becomes a sorted list
print(table)
```

The program prints `[['eu', ['ann', 'cy']], ['us', ['bob']]]`.

`sorted(by_region.items())` sorts pairs. Pairs are compared by their first part, so the regions come out in alphabetical order.

> [!WARNING]
> Sort before anything leaves the function. A set of strings can come out in a different order each time the program runs. A test that depends on it passes today and fails tomorrow.

## Build an inverted index
id: invert_index
difficulty: easy
minutes: 12
concepts: dicts, sets, comprehensions, sorting

When you search for a word, a search engine doesn't read all documents. It has prepared a table that says for each word **which documents contain it**. This is called an inverted index, and you build a small one here.

`docs` is a list of `[doc_id, text]`. Words are separated by any amount of whitespace, and `Disk` and `disk` are the same word: use small letters.

Return a list of `[word, doc_ids]`, sorted by word. Each `doc_ids` is sorted and has no duplicates.

`[[2, "Disk full"], [1, "disk OK"]]` gives `[["disk", [1, 2]], ["full", [2]], ["ok", [1]]]`.

### Hints
- This is a grouping problem. What is the key, and what do you collect under it?
- A document has many words, so you need a loop inside the loop. `text.split()` without an argument handles spaces, tabs and line ends alike.
- A word may appear twice in a document, but its id only once. Which collection per word solves that? Turn it into a sorted list only at the end.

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
minutes: 10
summary: Sort by a computed key, break ties with a tuple, and mix ascending with descending.
concepts: sorted, key, lambda, tuples, stability

You want to list files by size, the largest first. But `sorted` compares the pairs from the left, so it sorts by name:

```pycon
>>> files = [("b.log", 40), ("a.log", 40), ("c.log", 90)]
>>> sorted(files)
[('a.log', 40), ('b.log', 40), ('c.log', 90)]
```

You have to tell it **what to compare**. Write a function that takes one item and returns the part that counts, and pass it as `key`:

```pycon
>>> def size_of(f):
...     return f[1]
>>> sorted(files, key=size_of)
[('b.log', 40), ('a.log', 40), ('c.log', 90)]
```

There are no parentheses after `size_of`: you hand over the function itself, and `sorted` calls it for each item. For such a tiny function there is a short form, the **lambda**:

| With a name | As a lambda |
|---|---|
| `def size_of(f): return f[1]` | `lambda f: f[1]` |
| before the colon: the parameter | after the colon: what it returns, without `return` |

**What about a tie?** Two files have 40 bytes, and you want those in alphabetical order. Return a **tuple** as the key. Tuples are compared like words in a dictionary: the first parts decide, and the second parts count only if the first are equal.

You also want the largest first, but the names from a to z. For numbers there is a trick: put a minus in front. 90 is larger than 40, so -90 is smaller than -40 and comes first:

| File | Key `(-f[1], f[0])` | Place |
|---|---|---|
| `("c.log", 90)` | `(-90, "c.log")` | 1 |
| `("a.log", 40)` | `(-40, "a.log")` | 2, because `a` comes before `b` |
| `("b.log", 40)` | `(-40, "b.log")` | 3 |

These keys cover most cases:

| You want | You write |
|---|---|
| shortest first | `sorted(words, key=len)` |
| largest first | `sorted(xs, reverse=True)` |
| ignore capitals | `sorted(names, key=str.lower)` |
| largest size first, ties by name | `sorted(files, key=lambda f: (-f[1], f[0]))` |
| the keys of a dict by their value | `sorted(d, key=lambda k: d[k])` |
| only the largest file | `max(files, key=lambda f: f[1])` |

```python
files = [("b.log", 40), ("a.log", 40), ("c.log", 90)]
by_size = sorted(files, key=lambda f: (-f[1], f[0]))
assert by_size == [("c.log", 90), ("a.log", 40), ("b.log", 40)]

turned = sorted(files, key=lambda f: (f[1], f[0]), reverse=True)
assert turned == [("c.log", 90), ("b.log", 40), ("a.log", 40)]   # names reversed too!

two_steps = sorted(files, key=lambda f: f[0])   # the less important key first
two_steps.sort(key=lambda f: f[1], reverse=True)
assert two_steps == by_size

usage = {"api": 7, "web": 9, "db": 7}
print(sorted(usage, key=lambda name: (-usage[name], name)))
```

The program prints `['web', 'api', 'db']`.

`reverse=True` turns the **whole** order around, the names as well. That's why the minus is needed when the directions differ.

You can't put a minus in front of a string. If a string has to go from z to a and something else upwards, sort twice, with the *less* important key first. That works because Python's sort is **stable**: items with equal keys keep the order they had before.

## Rank endpoints by traffic
id: rank_shows
difficulty: medium
minutes: 12
concepts: dictionaries, sorting, tuples

A web service has several addresses it answers, such as `login` or `search`. They're called **endpoints**. Several servers report how many requests each endpoint had, and you want to know which ones are used most.

Each record is `[endpoint, requests]`, and an endpoint can appear in many records. Names are in small letters, and counts are at least 1. Return each endpoint once, the one with the most requests **in total** first. Endpoints with equal totals are in alphabetical order.

`[["late", 2], ["early", 4], ["late", 2]]` gives `["early", "late"]`: both have 4 in total.

### Hints
- You can't sort before you know the totals. What are the two steps, and which container belongs between them?
- After the first step you have a dict from name to total. Sorting a dict sorts its keys. Where does the `key` function get the total from?
- Two directions: totals from large to small, names from a to z. Write down the key tuple for both names of the example.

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
minutes: 8
summary: Let a set answer "have I seen this?" and a list keep the order.
concepts: set, membership, order, complexity

A shop wants to list its customers in the order of their first order today, each only once. From `["bob", "ann", "bob"]` it needs `["bob", "ann"]`.

The first idea is `set(names)`. It removes the duplicates, but it loses the order. The second idea is to append a name only if it isn't in the result yet:

```pycon
>>> out = []
>>> for name in ["bob", "ann", "bob"]:
...     if name not in out:
...         out.append(name)
>>> out
['bob', 'ann']
```

That's correct, and for a small shop it's good enough. But `in` on a list is a hidden loop. With 200 000 different names, it makes about 20 billion comparisons.

You need two abilities at once, and no single basic container is best at both. So use two, each for what it's good at:

| Container | Its job |
|---|---|
| a set, `seen` | answer "was this here before?" in one step |
| a list, `out` | keep the order |

| Name | In `seen`? | `seen` afterwards | `out` afterwards |
|---|---|---|---|
| `bob` | no | `{"bob"}` | `["bob"]` |
| `ann` | no | `{"bob", "ann"}` | `["bob", "ann"]` |
| `bob` | yes, skip | `{"bob", "ann"}` | `["bob", "ann"]` |

```python
def first_seen(items):
    seen = set()
    out = []
    for x in items:
        if x in seen:                           # one step, whatever the size
            continue
        seen.add(x)
        out.append(x)
    return out


assert first_seen(["bob", "ann", "bob"]) == ["bob", "ann"]
assert first_seen([]) == []
assert list(dict.fromkeys(["bob", "ann", "bob"])) == ["bob", "ann"]
print(first_seen("banana"))
```

The program prints `['b', 'a', 'n']`.

The set stores every name a second time. You pay with memory and get speed, a trade you will make often.

The `dict.fromkeys` line is a well-known shortcut. It makes a dict with the items as keys, and a dict has each key once and keeps the order. Use it when you need nothing else. The longer version is worth knowing, because you can extend it.

**How many states can an item be in?** Here there are two: new, or seen. That's why one set is enough. If you need a third, such as "seen, and already reported", you need a second set, or a dict from each item to its state. Ask this question before you write the loop.

## Flag retried requests
id: repeat_scans
difficulty: medium
minutes: 12
concepts: sets, membership, order

Each request to a server carries an ID. When a program gets no answer, it sends the same request again with the same ID. You want a list of the requests that were sent more than once.

`ids` lists the IDs in the order they arrived. Return each repeated ID **once**, in the order in which their *second* arrivals happened. IDs are strings, and `"x"` and `"X"` are different.

`["B", "A", "A", "B", "A"]` gives `["A", "B"]`: the second `A` arrives before the second `B`. The third `A` changes nothing.

### Hints
- Write down the states an ID can be in. When does an ID go into the result: at its first, second or third arrival?
- Three states need more than one set. What does the second one remember?
- Go through the example by hand with a table: ID, in the first set, in the second set, result.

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
minutes: 12
summary: Put events in time order, then go through them once while a small state changes.
concepts: sorting, sweep, intervals, defaultdict

A museum notes when each visitor came and left. How many people were inside at the busiest moment?

You could compare every visit with every other one, but that's quadratic. Imagine instead that you stand at the door with a counter. When somebody enters you add 1, and when somebody leaves you subtract 1. The highest number you see is the answer. You need only the **events** at the door, in the order of time.

Take three visits: from 1 to 5, from 4 to 8, and from 5 to 6. Each gives two events:

| Time | Event | Inside | Highest so far |
|---|---|---|---|
| 1 | +1 | 1 | 1 |
| 4 | +1 | 2 | 2 |
| 5 | -1 | 1 | 2 |
| 5 | +1 | 2 | 2 |
| 6 | -1 | 1 | 2 |
| 8 | -1 | 0 | 2 |

This is called a **sweep**: turn the data into events, sort them, and pass over them once with a small state. The sort costs O(n log n) and the pass O(n), so it works for large inputs too.

**What happens at time 5?** One person leaves and another arrives. Were they inside together? That's a decision, and here the answer is no: a visitor is no longer inside at the end time. People write such a span as `[1, 5)`, where the square bracket means "1 is included" and the round one "5 is not". It's called **half-open**, and you know the idea from slices.

So at the same time, the -1 must come before the +1. As tuples `(time, change)`, the events sort that way by themselves, because -1 is smaller than 1.

```python
from collections import defaultdict


def peak(visits):
    events = []
    for start, end in visits:
        events.append((start, 1))
        events.append((end, -1))
    inside = 0
    best = 0
    for _, change in sorted(events):
        inside += change
        best = max(best, inside)
    return best


assert peak([(1, 5), (4, 8), (5, 6)]) == 2
assert peak([(1, 3), (3, 5)]) == 1              # they touch but never overlap
assert peak([]) == 0

rooms = defaultdict(list)                       # a missing key starts as an empty list
for room, start, end in [("a", 1, 5), ("b", 0, 9), ("a", 5, 8), ("a", 4, 6)]:
    rooms[room].append((start, end))
print({room: peak(visits) for room, visits in rooms.items()})
```

The program prints `{'a': 2, 'b': 1}`.

`from collections import defaultdict` fetches a tool that comes with Python but isn't loaded by itself. A `defaultdict(list)` is a dict that puts an empty list under a missing key the first time you use it. It replaces `setdefault` when you group a lot.

**The same idea with another state.** In the next lab you merge time spans that overlap. You sort them by their start, and the state is the span you're currently building. Each new span falls into one of these cases:

| Current span | New span | What to do |
|---|---|---|
| `[1, 5)` | `[4, 8)` overlaps | extend to `[1, 8)` |
| `[1, 5)` | `[5, 6)` touches | extend to `[1, 6)` |
| `[1, 9)` | `[2, 3)` lies inside | stays `[1, 9)` |
| `[1, 5)` | `[7, 8)` comes later | keep `[1, 5)`, start a new one |

The third case is the one people forget. Give it a test of its own.

## Merge outage windows
id: merge_outages
difficulty: medium
minutes: 25
concepts: intervals, sorting, dictionaries

Several monitors watch your services and report when one was down. Two monitors often report the same outage with slightly different times. You want to know how long each service was really down, without counting anything twice.

Each report is `[service, start, end]` with whole numbers as times. Reports come in any order. The span is half-open: at `end`, the service works again.

- Ignore reports with `end <= start`. They come from clocks that are set wrong.
- For each service, merge spans that overlap or touch: `[1, 3)` and `[3, 5)` become `[1, 5)`.
- Return one `[service, total_downtime, merged_spans]` per service, sorted by service. The spans are sorted by start.
- A service without a valid report doesn't appear.
- There can be 200 000 reports, so comparing each with each takes too long.

`[["db", 5, 9], ["api", 0, 3], ["db", 9, 12], ["db", 1, 4]]` gives `[["api", 3, [[0, 3]]], ["db", 10, [[1, 4], [5, 12]]]]`.

### Hints
- Split the work: group the valid reports by service, merge the spans of one service, then add up. Get the middle part right first, with a list you make up.
- Sort the spans of one service by start. Then you only have to compare each new span with the **last** merged one.
- Write down the four cases from the lesson's table. Two of them extend the last span. Which value is its new end if the new span lies inside it?
- If the large test is too slow, look for a hidden loop, or for a sort inside a loop.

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
Core: Functions that take, return and remember things, up to decorators and caches of your own.

## Functions are values
id: py_functions
minutes: 13
summary: Pass functions around like any other object, and build functions that remember something.
concepts: first-class functions, closures, nonlocal, lambda

> [!NOTE]
> After this chapter you can:
> - choose what to do from a table of functions (lab *Run a transform pipeline*)
> - add behavior to a function without changing it (lab *Write a retry decorator*)
> - remember results, and know when they are too old (lab *Cache results for a while*)

You have written one function that keeps the words longer than 3 letters. Now you need one for longer than 5, and one that keeps the words starting with `a`. The loop is the same each time, and only the question differs. You would like to write the loop once and hand it the question.

You can, because in Python a function is a value, like a number or a list. You used that already when you wrote `sorted(words, key=len)`. `def` makes the function and attaches a name to it:

| You write | Meaning |
|---|---|
| `double(4)` | **call** the function; you get its result |
| `double` | the function **itself**; nothing runs |
| `f = double` | a second name for the same function |
| `[abs, double]` | a list with two functions in it |
| `keep(words, is_long)` | hand a function to another one |

So the loop has to be written only once:

```pycon
>>> def keep(words, check):
...     return [w for w in words if check(w)]
>>> def is_long(w):
...     return len(w) > 3
>>> keep(["bee", "tree"], is_long)
['tree']
>>> keep(["bee", "tree"], lambda w: w.startswith("b"))
['bee']
```

**Functions that make functions.** Now the limit 3 is fixed inside `is_long`. `keep` calls `check` with one word, so there's no place to pass a limit. The way out is a function that **builds** the check you need:

```pycon
>>> def longer_than(n):
...     def check(w):
...         return len(w) > n
...     return check
>>> over3 = longer_than(3)
>>> over3("tree")
True
>>> keep(["bee", "tree", "banana"], longer_than(5))
['banana']
```

Go through it slowly:

| Step | What happens |
|---|---|
| `longer_than(3)` is called | `n` is 3, and a new function `check` is made |
| `return check` | the function itself is returned, without parentheses |
| `over3 = ...` | `over3` is now a name for that function |
| `over3("tree")` | `check` runs with `w = "tree"`, and `n` is still 3 |

The last row is the surprising one. `longer_than` finished long ago, and still its `n` is there. An inner function keeps the names around it that it uses. A function together with the names it remembers is called a **closure**. Each call of `longer_than` has its own `n`, so different checks don't disturb each other.

**Changing what is remembered.** A closure can also count. But an assignment such as `n += 1` normally makes a new local name. The word `nonlocal` says "I mean the `n` outside":

```python
def counter():
    n = 0

    def bump():
        nonlocal n                              # n belongs to counter, not to bump
        n += 1
        return n

    return bump


visits, errors = counter(), counter()
visits()
visits()
assert visits() == 3 and errors() == 1          # two separate counts

late = [lambda: i for i in range(3)]            # all three share one name i
fixed = [lambda i=i: i for i in range(3)]       # a default stores the value now
print([f() for f in late], [f() for f in fixed])
```

The program prints `[2, 2, 2] [0, 1, 2]`.

**The trap in the last lines.** Most people expect `[0, 1, 2]` twice. But a closure remembers the **name**, not the value it had. The three functions look at `i` when they are called, and by then the loop has left it at 2. A default value, as in `i=i`, is computed when the function is made, so it keeps the current number.

| You need | Use |
|---|---|
| one small behavior with a setting | a closure |
| several functions that share data | a class (chapter 5) |

## Dispatch through a dict
id: py_dispatch
minutes: 11
summary: Replace a long if chain by a table of functions, and prepare the work before the data arrives.
concepts: dispatch table, closures, factories, configuration

A text tool reads commands from its user: `up` for capitals, `strip` to remove spaces, and so on. The plain way is a chain:

```text
if name == "up":
    result = text.upper()
elif name == "strip":
    result = text.strip()
elif ...
```

With three commands that's fine. With thirty, it's a long function that everyone has to edit. But it's really just a table from a name to an action, and Python's table is the dict. Functions can be the values:

```pycon
>>> actions = {"up": str.upper, "strip": str.strip, "size": len}
>>> actions["up"]("ok")
'OK'
```

`actions["up"]` looks up the function, and `("ok")` calls it. This is called a **dispatch table**. (`str.upper` is the method `upper` as a function: `str.upper("ok")` does the same as `"ok".upper()`.)

**Actions with a setting.** Now take a word filter that reads its rules from a settings file, such as `longer=3` and `starts=ap`. Each rule has a name and a setting. That gives two phases:

| Phase | Runs | Does |
|---|---|---|
| 1. build | once per rule | read the text, check it, make a function |
| 2. use | once per word | call the finished function |

The setting has to travel from phase 1 to phase 2. A closure does that. So the table holds functions that **build** the checks:

```python
def longer(raw):
    n = int(raw)                                # phase 1: once per rule
    return lambda word: len(word) > n           # phase 2: once per word


def starts(prefix):
    return lambda word: word.startswith(prefix)


RULES = {"longer": longer, "starts": starts}


def build(text):
    name, _, setting = text.partition("=")
    if name not in RULES:
        raise ValueError(f"unknown rule {name!r}")
    make = RULES[name]                          # look up the builder ...
    return make(setting)                        # ... and let it build the check


checks = [build(text) for text in ["longer=3", "starts=ap"]]
words = ["api", "apply", "banana"]
kept = [w for w in words if all(check(w) for check in checks)]

try:
    build("shorter=3")
except ValueError as e:
    print(kept, "|", e)
```

The program prints `['apply'] | unknown rule 'shorter'`.

Follow one rule through the program:

| Expression | Value |
|---|---|
| `text` | `"longer=3"` |
| `name`, `setting` | `"longer"`, `"3"` |
| `make` | the function `longer` |
| `make(setting)` | a new function that remembers `n = 3` |
| `check("api")` | `False` |

What do you gain from two phases?

- **Mistakes show up early.** A wrong rule is reported before any word is touched, even if there are no words.
- **Work is done once.** `int(raw)` runs once per rule and not once per word.
- **Adding is easy.** A new rule is a function and one line in `RULES`. `build` stays as it is.

**Rules with several settings.** For the next lab you need two more tools:

| You write | You get |
|---|---|
| `name, *settings = "clamp:0:9".split(":")` | `name` is `"clamp"`, `settings` is `["0", "9"]` |
| `make(*[0, 9])` | the same as `make(0, 9)`: the star spreads a list out into arguments |

Check the length of such a list before you use it. A call with too few or too many arguments is a `TypeError`.

## Run a transform pipeline
id: apply_steps
difficulty: easy
minutes: 15
concepts: functions as values, closures, dispatch tables

A program collects measurements, and its settings file says how to correct them before they are stored. Each correction is a short text, a **step**:

| Step | Effect on a value `x` | Example |
|---|---|---|
| `scale:k` | `x * k` | `scale:3` turns 5 into 15 |
| `offset:d` | `x + d` | `offset:-2` turns 5 into 3 |
| `clamp:lo:hi` | `min(max(x, lo), hi)`: at least `lo`, at most `hi` | `clamp:0:4` turns 5 into 4 |
| `abs` | `abs(x)` | `abs` turns -5 into 5 |

Apply all steps in order to each value, and return the list of results.

Return `None` if any step is wrong: an unknown name, the wrong number of settings, or a setting that `int` doesn't accept. This applies **even when `values` is empty**. (`int` accepts `+3` and `-2`.)

`solve([1, -5, 50], ["scale:3", "offset:-2", "clamp:0:100"])` gives `[1, 0, 100]`.

### Hints
- What are the two phases here? Which of them finds a wrong step when there are no values?
- For each step name you need two things: how many settings it takes, and a function that builds the correction. A dict can hold both as a pair.
- An entry can look like this: `"scale": (1, lambda k: lambda x: x * k)`. The outer lambda takes the setting, the inner one the value.
- When the list of functions is ready, each value goes through all of them. The result of one is the input of the next.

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

## How a decorator works
id: py_decorators
minutes: 13
summary: Wrap a function in another one that adds behavior before and after the call.
concepts: decorators, wrapper, args, kwargs, functools.wraps

A program is slow, and you want to know which functions are called, and with what. You could add a `print` at the top of each function and remove them all tomorrow. But that has nothing to do with what the functions do, and it's easy to forget one.

You know how to build a function that remembers another value. That value can be a function too. So build a new function **around** the old one, which prints and then calls the original:

```pycon
>>> def loud(fn):
...     def wrapper(x):
...         print("calling with", x)
...         return fn(x)
...     return wrapper
>>> def half(x):
...     return x / 2
>>> half = loud(half)
>>> half(10)
calling with 10
5.0
```

| Step | What happens |
|---|---|
| `loud(half)` | `fn` is the original function, and a new `wrapper` is made and returned |
| `half = ...` | the name `half` now means the wrapper |
| `half(10)` | the wrapper runs: it prints, calls the original through `fn`, and returns its result |

Everybody who calls `half` gets the extra behavior without changing a line. `loud` is a **decorator**: a function that takes a function and returns a replacement.

Because the line `half = loud(half)` is so common, it has a short form, which goes above the `def`:

| Short | Means |
|---|---|
| `@loud` in the line above `def half(x):` | after the `def`, run `half = loud(half)` |

That's all the `@` does.

**Fitting every function.** The wrapper above takes exactly one argument. A useful decorator has to work for any function. Stars make that possible:

| Where | You write | Meaning |
|---|---|---|
| in a `def` | `def wrapper(*args, **kwargs):` | collect all arguments: the ones by position in the tuple `args`, the named ones in the dict `kwargs` |
| in a call | `fn(*args, **kwargs)` | spread them out again |

For `price(1000, tax=0)`, `args` is `(1000,)` and `kwargs` is `{"tax": 0}`. (The comma makes `(1000,)` a tuple with one item.)

```python
import functools


def counted(fn):
    @functools.wraps(fn)                        # copy the name and the description
    def wrapper(*args, **kwargs):
        wrapper.calls += 1
        return fn(*args, **kwargs)              # pass everything on, and pass the result back
    wrapper.calls = 0                           # you can attach data to a function
    return wrapper


@counted
def price(net, *, tax=20):
    """Price in cents, with tax."""
    return net + net * tax // 100


assert price(1000) == 1200
assert price(1000, tax=0) == 1000
print(price.calls, price.__name__, price.__doc__)
```

The program prints `2 price Price in cents, with tax.`.

The code of `counted` runs **once**, when Python reaches the `def`. The code of `wrapper` runs on **every call**.

A function knows its own name (`__name__`) and its docstring (`__doc__`). `functools.wraps(fn)` copies them to the wrapper. It's a decorator itself, from Python's standard library.

If a decorator misbehaves, it's usually one of these:

| You see | You forgot |
|---|---|
| the decorated function returns `None` | the `return` in `return fn(*args, **kwargs)` |
| `'NoneType' object is not callable` | `return wrapper` at the end |
| the function runs right at the `@` line | you wrote `return wrapper()` with parentheses |
| every function is called `wrapper` in error messages | `functools.wraps` |

## Decorators with arguments
id: py_decorator_args
minutes: 11
summary: Add one more function around a decorator, so that it can be configured.
concepts: decorators, closures, exceptions, raise

Your program reads a port number from its settings. If the setting is missing or broken, it should use -1. You could put `try` and `except` into the function. But ten other functions need the same with other values, so a decorator is a good fit. You would like to write this:

```text
@fallback(-1)
def port(config):
    return int(config["port"])
```

New here is that the decorator has a **setting**. To see how that can work, replace the `@` with what it stands for:

| With `@` | Means |
|---|---|
| `@counted` | `port = counted(port)` |
| `@fallback(-1)` | `port = fallback(-1)(port)` |

In the second row there are two calls, one after the other. `fallback(-1)` runs first, and its result is called with `port`. So the result of `fallback(-1)` has to **be** a decorator. You know the pattern: a function that builds a function. Here it happens twice, which gives three functions inside each other:

| Function | Receives | Runs | Returns |
|---|---|---|---|
| `fallback` | the settings | once, at the `@` line | `decorate` |
| `decorate` | the function | once, right after | `wrapper` |
| `wrapper` | the arguments of a call | on every call | the result |

```python
import functools


def fallback(value, on):
    def decorate(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            try:
                return fn(*args, **kwargs)
            except on:                          # one exception class, or a tuple of them
                return value
        return wrapper
    return decorate


@fallback(-1, on=(ValueError, KeyError))
def port(config):
    return int(config["port"])


assert port({"port": "80"}) == 80
assert port({}) == -1                           # the KeyError was caught
assert port({"port": "x"}) == -1                # the ValueError was caught

try:
    port(None)                                  # a TypeError isn't in the list
except TypeError:
    print(port.__name__, "passed the TypeError on")
```

The program prints `port passed the TypeError on`.

`wrapper` uses `value` and `on` from the outermost function and `fn` from the middle one. A closure can remember names from several levels.

The setting `on` says which errors are expected. Calling `port(None)` is a mistake in the program, and hiding it behind a -1 would only make it harder to find.

> [!TIP]
> Write such a decorator from the inside out. First write a plain function that does the work for one fixed `fn` and fixed settings. Then wrap `decorate` around it, and then the settings.

**For the next lab: passing an error on.** You will repeat a call that fails, and give up after some attempts. Giving up means that the caller should get the error. Inside an `except` block, `raise` alone does that:

| Inside `except` you write | The caller sees |
|---|---|
| `raise` | the same exception, with its original traceback |
| `return None` | no error at all |
| nothing | the function continues after the `try` |

Decide which attempt is the last one before you write the loop.

## Write a retry decorator
id: retry_decorator
difficulty: medium
minutes: 20
concepts: decorators, exceptions, functools.wraps

A call to another server sometimes fails for a moment: the network drops a packet, or the server is busy. Trying again often helps. Other errors, such as a wrong value, will never go away by trying again.

Write a decorator `retry(times, on)` that handles this:

- `times` is the **total** number of attempts, at least 1. `on` is a tuple of exception classes that are worth another try.
- The decorated function is called until it returns. If it raises one of the exceptions in `on`, it's called again, as long as attempts are left.
- If the last attempt fails too, the caller gets its exception.
- Any other exception goes to the caller at once, without another try.
- The decorated function keeps its `__name__` and `__doc__`.

```python
@retry(3, on=(TimeoutError,))
def fetch(): ...
```

The tests decorate functions that fail a certain number of times. They check the result, how often the function was called, and its name.

### Hints
- Start with the table of three functions from the lesson. What does each one receive and return?
- Write the wrapper for `times = 3` first. In which of the attempts may an exception from `on` leave the loop?
- `except on:` accepts the tuple directly. What happens to an exception that isn't in it, if you do nothing?
- In the last attempt, a bare `raise` hands the exception on. `for attempt in range(times)` tells you which attempt you're in.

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
minutes: 13
summary: Remember results by their arguments, choose a safe key, and tell "not cached" from "cached None".
concepts: memoization, lru_cache, cache keys, sentinel

A page shows the name of the author next to each of 50 comments. For each one, your function asks the database, and that takes 20 milliseconds. Together that's a whole second. But most comments are by the same three people, so the program asks the same questions again and again.

If a function gives the same result for the same arguments, compute it once and remember it. The stored results are called a **cache**. Python has a decorator for it:

```pycon
>>> import functools
>>> @functools.lru_cache(maxsize=1000)
... def square(n):
...     print("computing", n)
...     return n * n
>>> square(4)
computing 4
16
>>> square(4)
16
```

The second call never reaches the function. Inside, a cache is just a dict from the arguments to the result. When you write one yourself, you have two decisions to make.

**First: what is the key?** It must contain everything that can change the result, and it must be allowed as a key in a dict:

| Part | Is | As a key |
|---|---|---|
| `args` | a tuple, such as `("ann",)` | works as it is |
| `kwargs` | a dict, such as `{"b": 2, "a": 1}` | can change, so it's not allowed |
| `tuple(sorted(kwargs.items()))` | `(("a", 1), ("b", 2))` | works |

Sorting has a second use: `f(a=1, b=2)` and `f(b=2, a=1)` mean the same, and now they get the same key.

**Second: how do you notice that an entry is missing?** `cache.get(key)` returns `None` if there is none. But `None` can also be a result, for example "no such user". You need a value that can't be a result. `object()` makes a new object that is equal to nothing else, and `is` checks for exactly that object:

```python
MISSING = object()


def remember(fn):
    cache = {}

    def wrapper(*args, **kwargs):
        key = (args, tuple(sorted(kwargs.items())))
        result = cache.get(key, MISSING)
        if result is MISSING:                   # really no entry
            result = fn(*args, **kwargs)
            cache[key] = result
        return result

    wrapper.cache = cache
    return wrapper


calls = []


@remember
def find_user(name, active=True):
    calls.append(name)
    return {"ann": 7}.get(name)                 # None for everybody else


assert find_user("ann") == 7 and find_user("ann") == 7
assert find_user("bob") is None and find_user("bob") is None
assert calls == ["ann", "bob"]                  # the stored None was used
find_user("ann", active=False)                  # another key, so another call
print(len(calls), list(find_user.cache)[-1])
```

The program prints `3 (('ann',), (('active', False),))`.

What if you test the result with something simpler?

| Test | Goes wrong for |
|---|---|
| `if not result:` | `None`, `0`, `""` and `[]`: computed again each time |
| `if result is None:` | `None`: computed again each time |
| `if result is MISSING:` | nothing |

The nasty part is that the answers are still right. Nobody notices that the cache does nothing, except that the page is slow.

**Before you cache anything**, ask three questions:

| Question | If you ignore it |
|---|---|
| Does the result depend only on the arguments? | you get answers that belong to another situation |
| When does an entry become wrong? | users see old data |
| How large can the cache grow? | the program runs out of memory |

`lru_cache` answers only the third one: when it's full, it drops the entry that was unused for the longest time. The next lab is about the second.

## Cache results for a while
id: ttl_cache
difficulty: medium
minutes: 25
concepts: decorators, caching, closures, time

A service looks up exchange rates. They change, but not every second, so an answer may be used again for a limited time. This time is often called *time to live*, or TTL.

Write `ttl_cache(seconds, clock)`, a decorator with settings. `clock` is a function: `clock()` gives the current time in seconds. The tests pass their own clock, so they don't have to wait.

- If a result for the same arguments was stored **less than** `seconds` ago, the call returns it. Otherwise it calls the function and stores the result.
- The age of an entry counts from the moment the function **returned**. Using an entry doesn't make it younger.
- The order of named arguments doesn't matter: `f(1, a=2, b=3)` and `f(1, b=3, a=2)` share an entry. But `f(1, ("a", 2))` and `f(1, a=2)` are different calls.
- `None` is a result like any other and is stored. If the function raises an exception, the caller gets it and nothing is stored.
- `f.cache_clear()` removes all entries. The function keeps its `__name__`.

All arguments can be used in a dict key.

### Hints
- Start with `remember` from the lesson and add the three levels of a decorator with settings. Where must the dict be created, so that each decorated function has its own?
- What do you have to store next to the result, to know later how old it is?
- A slow function may need 5 seconds. At which two moments do you have to ask the clock?
- `cache.clear` is a function that empties the dict. You can attach it to the wrapper, like `calls` in the lesson about decorators.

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
Core: Classes that protect a rule about their data, compare and sort, and clean up after themselves.

## Classes: data with its functions
id: py_classes
minutes: 15
summary: Bundle data with the functions that work on it, and let only those functions change it.
concepts: class, __init__, self, methods, property, __repr__

> [!NOTE]
> After this chapter you can:
> - write a class whose objects can be compared and sorted (lab *Sort release versions*)
> - name a rule about your data and never break it (lab *Lease pool connections*)
> - answer questions about "the last 10 seconds" (lab *Build a sliding-window rate limiter*)
> - undo changes when something fails (lab *Roll back a failed transaction*)

A program downloads files and shows how far it is. For each file you need the name, the size and the bytes received so far. You could use a dict:

```pycon
>>> d = {"name": "a.iso", "size": 100, "received": 0}
>>> d["received"] += 130
>>> d["received"]
130
```

Now 130 of 100 bytes have arrived. Nothing stopped it, because a dict doesn't know what its values mean. Every place in the program that changes `received` has to remember the rule, and one of them will forget.

A **class** describes a new kind of object: which data it holds, and which functions work with that data. Here is a first version without the check:

```pycon
>>> class Download:
...     def __init__(self, size):
...         self.size = size
...         self.received = 0
...     def add(self, n):
...         self.received += n
>>> d = Download(100)
>>> d.add(30)
>>> d.received
30
```

You know objects like this already. A list is an object with data (its items) and functions (`append`, `sort`). Now you're making your own kind:

| Word | Meaning | In the example |
|---|---|---|
| class | the description, a plan | `Download` |
| instance | one object made from it | `d` |
| attribute | a value stored on an instance | `d.size`, `d.received` |
| method | a function inside the class | `add` |
| `__init__` | the method that fills a new instance with its first values | runs at `Download(100)` |
| `self` | the instance the method is working on | in `d.add(30)`, `self` is `d` |

`self` is the first parameter of each method, and Python fills it in: `d.add(30)` means `Download.add(d, 30)`. Forgetting it in the `def` line is the most common first mistake. The error then says that `add` takes 1 argument but 2 were given.

Each instance has its own attributes. All instances share the methods.

**Protecting the rule.** If only `add` changes the number, there is a single place that has to check it:

```python
class Download:
    def __init__(self, name, size):
        self.name = name
        self.size = size
        self._received = 0                      # underscore: please don't touch from outside

    def add(self, n):
        if n < 0 or self._received + n > self.size:
            raise ValueError(f"can't add {n} bytes to {self!r}")
        self._received += n

    @property
    def percent(self):                          # read like a value: d.percent
        return 100 * self._received // self.size

    def __repr__(self):                         # how the object shows itself
        return f"Download({self.name!r}, {self._received}/{self.size})"


a, b = Download("a.iso", 200), Download("b.iso", 50)
a.add(50)
a.add(100)
assert a.percent == 75 and b.percent == 0       # each has its own data

try:
    a.add(100)
except ValueError as e:
    assert str(e) == "can't add 100 bytes to Download('a.iso', 150/200)"
assert a.percent == 75                          # the refused call changed nothing
print([a, b])
```

The program prints `[Download('a.iso', 150/200), Download('b.iso', 0/50)]`.

Three new things appear here:

| You see | Meaning |
|---|---|
| `_received` | an agreement: only the class itself changes this. Python doesn't enforce it |
| `@property` | a method you read without parentheses. Good for values that follow from others, because they can't get out of date |
| `__repr__` | returns the text that represents the object in lists and error messages |

Names with two underscores on both sides are **special methods**. You write them, and Python calls them:

| Method | Python calls it for |
|---|---|
| `__init__` | `Download("a.iso", 200)` |
| `__repr__` | `print([d])`, `f"{d!r}"` |
| `__len__` | `len(d)` |
| `__eq__` | `d == other` |
| `__lt__` | `d < other`, and so also for sorting |

Always write a `__repr__`. Without it, you see something like `<Download object at 0x7f3a...>` while you're looking for a bug.

**When is a class worth it?** When data has a rule to protect, or when several functions share the same data. For one function without memory, a function is enough. For a few values without a rule, there is something shorter, which comes next.

## Dataclasses and enums
id: py_dataclasses
minutes: 11
summary: Let Python write the routine methods of a class that mostly holds data.
concepts: dataclass, frozen, field, Enum

A web server has routes, each with a path and a method such as `GET`. As a tuple, `("/users", "GET")` is short, but nobody remembers which part comes first. As a class, it has names, but look what you have to write, and what still doesn't work:

```pycon
>>> class Route:
...     def __init__(self, path, method):
...         self.path = path
...         self.method = method
>>> Route("/users", "GET") == Route("/users", "GET")
False
```

By default, two objects are equal only if they're the same object. To fix that you need an `__eq__`, and for useful output a `__repr__`. Those methods look the same in every such class. `@dataclass` writes them for you from a list of fields:

```pycon
>>> from dataclasses import dataclass
>>> @dataclass
... class Route:
...     path: str
...     method: str = "GET"
>>> Route("/users")
Route(path='/users', method='GET')
>>> Route("/users") == Route("/users", "GET")
True
```

After the colon comes the type of the field. Python doesn't check it while the program runs, but it tells readers and tools what belongs there. After `=` comes a default value.

| You write | You also get |
|---|---|
| `@dataclass` | `__init__`, `__repr__` and `__eq__` |
| `@dataclass(frozen=True)` | instances can't be changed, so they can be dict keys and set members |
| `@dataclass(order=True)` | `<`, `<=`, `>`, `>=`, comparing field by field like a tuple |

So which one do you take for a record with a few parts?

| Use | When |
|---|---|
| a tuple | two or three parts, used only nearby |
| a dict | the names of the parts are known only when the program runs |
| a dataclass | a fixed set of named parts, used in several places |
| a class of your own | there is a rule to protect |

**A value out of a fixed set.** A job is either running or done. As text, `"runing"` is also possible, and no one notices the typo. An **Enum** lists the allowed values:

| You write | Meaning |
|---|---|
| `State.DONE` | one of the values; a typo here is an error at once |
| `State.DONE.value` | the text behind it, `"done"` |
| `State("done")` | from text to the value; a `ValueError` if there is none |

```python
from dataclasses import dataclass, field
from enum import Enum


class State(Enum):
    RUNNING = "running"
    DONE = "done"


@dataclass(frozen=True, order=True)
class Key:
    user: str
    day: int


@dataclass
class Job:
    name: str
    state: State = State.RUNNING
    tags: list = field(default_factory=list)    # a new list for every Job


hits = {Key("ann", 1): 5}
assert hits[Key("ann", 1)] == 5                 # an equal key finds the entry
assert Key("ann", 2) < Key("bob", 1)            # user first, then day

a, b = Job("a"), Job("b")
a.tags.append("slow")
assert b.tags == []
assert State("done") is State.DONE
try:
    State("runing")
except ValueError as e:
    print(a.state.value, a.tags, "|", e)
```

The program prints `running ['slow'] | 'runing' is not a valid State`.

**Why `default_factory`?** A default value is made **once**, when Python reads the class or the function. If that value is a list, everyone shares it, and a tag added to one job would show up on all of them. `field(default_factory=list)` calls `list()` for each new object instead.

| Where | With a list as default | Do this instead |
|---|---|---|
| dataclass | `tags: list = []` is refused with an error | `field(default_factory=list)` |
| function | `def f(tags=[])` is **accepted**, and the list is shared by all calls | `tags=None`, and make the list inside |

## Values that compare and sort
id: py_order_methods
minutes: 12
summary: Teach your own class what equal and smaller mean, with one key for both.
concepts: __eq__, __lt__, __hash__, total_ordering, sort keys

Support tickets have a priority: low, normal or high. You want to sort them, but as text they come out in alphabetical order:

```pycon
>>> sorted(["low", "high", "normal"])
['high', 'low', 'normal']
```

You could pass a `key` to each `sorted`. If priorities are compared in many places, it's better to teach the value itself what "smaller" means. Python asks an object through special methods:

| Expression | Python calls | Needed for |
|---|---|---|
| `a == b` | `a.__eq__(b)` | comparing, `in` |
| `a < b` | `a.__lt__(b)`, "less than" | `sorted`, `min`, `max` |
| `hash(a)` | `a.__hash__()` | sets and dict keys |

These three have to agree with each other. If two objects are equal but have different hashes, a set may keep both. The safest way is to compute **one key** from the object and let all three use it. The key is a value that already compares the way you want, usually a number or a tuple.

For priorities, that's the position in a list:

```pycon
>>> levels = ["low", "normal", "high"]
>>> levels.index("high"), levels.index("low")
(2, 0)
```

```python
import functools


@functools.total_ordering                       # adds <=, > and >= for you
class Priority:
    LEVELS = ["low", "normal", "high"]          # belongs to the class, shared by all

    def __init__(self, text):
        if text not in self.LEVELS:
            raise ValueError(f"unknown priority {text!r}")
        self.text = text
        self._key = self.LEVELS.index(text)

    def __eq__(self, other):
        return isinstance(other, Priority) and self._key == other._key

    def __lt__(self, other):
        return self._key < other._key

    def __hash__(self):
        return hash(self._key)


a, b = Priority("high"), Priority("low")
assert b < a and a >= b
assert a != "high"                              # another type is simply not equal
assert len({Priority("high"), a}) == 1          # equal, so the set keeps one
print([p.text for p in sorted([a, b, Priority("normal")])])
```

The program prints `['low', 'normal', 'high']`.

| Line | Why it's there |
|---|---|
| `isinstance(other, Priority)` | is `other` a `Priority` at all? Without this, `a == "high"` fails with an `AttributeError`, because a string has no `_key` |
| `__hash__` | if you write `__eq__` and leave this out, Python forbids your objects in sets and as dict keys |
| `@functools.total_ordering` | otherwise you would have to write four comparison methods |

Often a dataclass with `order=True` is enough. Write the methods yourself if the order isn't simply "field by field", as here.

**For the next lab: keys with groups.** You will sort version numbers such as `1.10.0`. Two ideas help:

| Idea | Example |
|---|---|
| compare numbers as numbers | as text, `"10" < "9"` is `True`; as numbers, `10 < 9` is `False` |
| a yes/no value in a tuple makes two groups | `False` counts as 0 and `True` as 1, so `("report", False)` comes before `("report", True)` |

Early versions such as `2.0.0-beta` come before the finished `2.0.0`. Which yes/no question puts them first?

## Sort release versions
id: semver_sort
difficulty: medium
minutes: 20
concepts: classes, special methods, total_ordering, hashing

Programs are released with version numbers such as `1.9.3` and then `1.10.0`. Sorted as text, `1.10.0` comes first, and a tool that installs "the newest version" picks the wrong one.

Write `class Version`:

- `Version(text)` accepts three numbers with dots between them, `1.2.3`. After a `-` there may be a name for an early version, a **pre-release**: `1.2.3-rc.1`. This name is the rest of the text and must not be empty.
- Each number consists of the digits `0` to `9`, without extra zeros at the front. `0` itself is fine, `01` isn't.
- Anything else raises a `ValueError`.
- `str(v)` returns the original text. For that you write the special method `__str__`.
- Equal versions are equal with `==` and count once in a set.
- The three numbers are compared as numbers, from left to right. If they are the same, a pre-release comes **before** the finished version. Two pre-releases are compared as text.

The tests make a `Version` from each string, sort the valid ones, count the different ones with a set, and list the rejected strings.

### Hints
- Take the text apart in two steps: first the pre-release, then the three numbers. Which method cuts at the first `-` only and tells you whether there was one?
- Check before you convert. `int` also accepts `"01"`, `" 1"` and digits of other alphabets.
- All comparisons should use one key. Which five values, in which order, make a tuple that sorts correctly?
- If `len(set(...))` raises a `TypeError`, look at the table of the three special methods again.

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
minutes: 10
summary: Name what must always be true, check before you change, and change related values together.
concepts: invariants, state, validation

A warehouse has 5 boxes on shelf `a`. A program should move 3 of them to shelf `b`, but nobody has set up shelf `b`:

```pycon
>>> stock = {"a": 5}
>>> stock["a"] -= 3
>>> stock["b"] += 3
Traceback (most recent call last):
  ...
KeyError: 'b'
>>> stock
{'a': 2}
```

Three boxes are gone. The move consists of two changes, and the program stopped between them.

You can state precisely what went wrong: moving boxes must not change how many there are. Such a statement, true before and after each operation, is called an **invariant**:

| Situation | Invariant |
|---|---|
| boxes move between shelves | the total stays the same |
| a bank transfer | the sum of both accounts stays the same |
| a download | received is never more than the size |
| a set and a list that belong together | both hold the same items |

An invariant is useful because you can check it even when you don't know the right result.

The cure is a fixed order: **first check everything, then change everything.** Once the checks are done, nothing in the second part can fail.

| Order `(source, target, n)` | Problem | Check |
|---|---|---|
| `("a", "b", 9)` | not enough on `a` | `stock.get(source, 0) >= n` |
| `("x", "b", 1)` | no shelf `x` | the same check: `get` gives 0 |
| `("a", "x", 1)` | no shelf `x` to move to | `target in stock` |
| `("a", "b", -2)` | would move boxes backwards | `n > 0` |

```python
def move(stock, orders):
    """Move n boxes from one shelf to another. Returns how many orders were refused."""
    total = sum(stock.values())
    refused = 0
    for source, target, n in orders:
        ok = n > 0 and target in stock and stock.get(source, 0) >= n
        if ok:
            stock[source] -= n
            stock[target] += n                  # the exact opposite
        else:
            refused += 1                        # and nothing else
        assert sum(stock.values()) == total     # the invariant
    return refused


shelves = {"a": 5, "b": 0}
refused = move(shelves, [("a", "b", 3), ("a", "b", 3), ("a", "x", 1), ("b", "a", -2)])
print(shelves, refused)
```

The program prints `{'a': 2, 'b': 3} 3`.

The last order is the sneaky one. A check that only asks "is there enough?" would accept -2, because there are more than -2 boxes on the shelf. Always think about zero and negative numbers.

**An `assert` for the invariant** pays off while you develop. The program stops at the order that broke the rule, and not a thousand orders later, when some total looks odd. But adding up all shelves for each order takes time. Once the code works, keep the check only in your tests.

**One more tool for the next lab.** `pop` also works on a dict. It returns a value and removes the entry in one step:

```pycon
>>> loans = {"ann": 2, "bob": 1}
>>> loans.pop("ann")
2
>>> loans
{'bob': 1}
```

Before you start the lab, write down its invariant and the conditions for each kind of request. The code follows almost directly from that list.

## Lease pool connections
id: box_office
difficulty: medium
minutes: 18
concepts: dictionaries, state, invariants

In chapter 2, connections were lent out and never came back. Now they do. A pool has `capacity` connections. Programs, called **clients**, borrow some and later return all of them.

Handle the requests in order. Each one is `[client, n]`, where `n` is 0 or more:

| Request | Valid if | Effect |
|---|---|---|
| `n > 0`: borrow | the client has none now, and at least `n` are free | the client gets `n` |
| `n == 0`: return | the client has some now | all its connections are free again |

Every other request is **refused**: it changes nothing and is only counted. After returning, a client may borrow again. `"A"` and `"a"` are different clients.

Return `[free, refused, clients]`, where `clients` is the sorted list of those that still have connections.

With `capacity = 4` and these requests, the result is `[2, 2, ["B"]]`:

| Request | What happens | Free |
|---|---|---|
| `["A", 3]` | A gets 3 | 1 |
| `["B", 2]` | refused, only 1 is free | 1 |
| `["A", 0]` | A returns 3 | 4 |
| `["B", 2]` | B gets 2 | 2 |
| `["B", 1]` | refused, B already has some | 2 |

### Hints
- Say the invariant in one sentence: what do the free and the borrowed connections add up to, after every request?
- For a return, you have to know how many connections that client has. Which container stores that?
- Only two kinds of request change something. Write a condition for each. Everything else ends in the same `else`.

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
minutes: 11
summary: Keep only recent events in a queue and update the answer as they come and go.
concepts: deque, sliding window, amortized cost

An online shop wants an alarm when many requests fail. "How many failed since the program started?" doesn't help, because a bad hour last week would count forever. The useful question is: which part of the requests **in the last 10 seconds** failed?

The span you look at moves along with the time. New events enter on the right, and old ones leave on the left. That's a **sliding window**:

```text
time  0    5    10   16
      ●    ●    ●    ●
           └─ window at 10: (0, 10] ─┘   0 has just left
```

The plain way is to keep all events in a list and go through them for each question. That gets slower with every event. But events arrive in the order of time, so the oldest is always at the front. You only have to look there: as long as the first event is too old, remove it.

One problem is left. Removing the first item of a list moves all others, as you saw in chapter 3. A **deque** (say "deck") is a row that is fast at both ends:

| You want | List | Deque `q` |
|---|---|---|
| add at the end | `xs.append(x)`: fast | `q.append(x)`: fast |
| remove at the end | `xs.pop()`: fast | `q.pop()`: fast |
| remove at the front | `xs.pop(0)`: slow | `q.popleft()`: fast |
| look at the first item | `xs[0]`: fast | `q[0]`: fast |
| look in the middle | `xs[5000]`: fast | `q[5000]`: slow |

```pycon
>>> from collections import deque
>>> q = deque([1, 2])
>>> q.append(3)
>>> q.popleft()
1
>>> q
deque([2, 3])
```

There is a second saving. Don't count the failures in the window each time. Keep the number, add 1 when a failure enters, and subtract 1 when it leaves:

```python
from collections import deque


class ErrorRate:
    def __init__(self, window):
        self.window = window
        self.events = deque()                   # (time, failed), oldest first
        self.errors = 0                         # failures among self.events

    def record(self, now, failed):
        self.events.append((now, failed))
        if failed:
            self.errors += 1
        while self.events[0][0] <= now - self.window:   # the oldest is too old
            _, had_failed = self.events.popleft()
            if had_failed:
                self.errors -= 1                # it leaves the window and the count
        return self.errors / len(self.events)


rate = ErrorRate(window=10)
assert rate.record(0, True) == 1.0
assert rate.record(5, False) == 0.5
assert rate.record(10, False) == 0.0            # the event at 0 is 10 old: out
print(rate.record(16, True), list(rate.events))
```

The program prints `0.5 [(10, False), (16, True)]`.

| Call | Leaves the window | Events in it | `errors` | Result |
|---|---|---|---|---|
| `record(0, True)` | | 0 | 1 | 1.0 |
| `record(5, False)` | | 0, 5 | 1 | 0.5 |
| `record(10, False)` | 0 | 5, 10 | 0 | 0.0 |
| `record(16, True)` | 5 | 10, 16 | 1 | 0.5 |

`errors` always matches the content of the deque. That's an invariant, like in the last lesson.

**Isn't the loop slow?** One call may remove many events. But each event enters once and leaves once, so a million calls remove at most a million events *altogether*. Spread over all calls, that's a constant amount of work per call. This is called **amortized** O(1).

**The edge is a decision.** Is an event that is exactly 10 seconds old still inside? Here it isn't, because of `<=`. With `<` it would be. Decide, and test exactly that moment.

**The time is a parameter.** `record` could ask the computer's clock itself. But then a test for "exactly 10 seconds later" would have to wait 10 seconds. With `now` as a parameter, the test simply passes 10.

## Build a sliding-window rate limiter
id: rate_limiter
difficulty: hard
minutes: 30
concepts: classes, deque, sliding window, API design

If one user sends thousands of requests per second, the service gets slow for all others. So public services limit how many requests each client may send in a certain time. The part that decides is called a **rate limiter**.

Write `class RateLimiter`:

- `RateLimiter(limit, window_ms)`: each client may have at most `limit` accepted requests in any window of `window_ms` milliseconds.
- `allow(client, now_ms)` returns `True` and remembers the request if the client has fewer than `limit` accepted requests in the window `(now_ms - window_ms, now_ms]`. Otherwise it returns `False`. **Refused requests aren't remembered.**
- `retry_after(client, now_ms)` returns 0 if `allow` would accept a request now. Otherwise it returns how many milliseconds the client has to wait. It doesn't remember anything.

The window `(a, b]` leaves out `a` and includes `b`. An accepted request that is exactly `window_ms` old no longer counts.

With `limit = 2` and `window_ms = 1000`:

| Call | Result | Why |
|---|---|---|
| `allow("u", 0)` | `True` | the first request |
| `allow("u", 10)` | `True` | the second |
| `allow("u", 999)` | `False` | 0 and 10 are still in the window |
| `retry_after("u", 999)` | `1` | the request from 0 leaves the window at 1000 |
| `allow("u", 1000)` | `True` | |

Times never go backwards from one call to the next. There can be 200 000 calls, 10 000 clients and a `limit` of 10 000. Going through all of a client's requests on each call is too slow.

### Hints
- What do you have to remember per client? Compare it with the events in the lesson: what do you need, and what not?
- `allow` and `retry_after` both start by removing what's too old. Write a method for that and use it in both.
- If the client has reached its limit, which of its requests leaves the window first, and at what time?
- If the large tests are too slow, look for a loop over all remembered requests, or for a list where a deque belongs.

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
minutes: 13
summary: Guarantee that something is undone or closed, with a with block of your own.
concepts: with, contextmanager, yield, try, finally

To look for a bug, a program turns on a debug setting, runs a task, and turns it off again. The task fails with an exception, so the last line never runs. From then on, the setting stays on, and the log fills up with details.

Many actions come in such pairs, and the second half is needed even if something fails in between:

| First | Afterwards, in every case |
|---|---|
| open a file | close it |
| lock something | unlock it |
| change a setting | restore it |
| start a transaction | finish it or undo it |

You know a tool for this: `try` and `finally`. But you'd have to write it at every place that needs the pair. A **context manager** packs both halves into one thing, and `with` uses it:

```pycon
>>> import io
>>> with io.StringIO("some text") as f:
...     f.read(4)
'some'
>>> f.closed
True
```

(`io.StringIO` is a file that exists only in memory.) `with` runs the first half, then the indented lines, called the **body**, and then the second half. It does so however the body ends: normally, with `return`, or with an exception.

**Writing your own.** The easiest way is a function with `@contextmanager` that contains one `yield`. At `yield` the function pauses, and the body of the `with` block runs. Then the function continues:

```python
from contextlib import contextmanager

settings = {"debug": False}
log = []


@contextmanager
def override(name, value):
    old = settings[name]                        # first half
    settings[name] = value
    try:
        yield                                   # the body runs here
    finally:
        settings[name] = old                    # second half, in every case


@contextmanager
def step(name):
    try:
        yield
    except Exception as e:                      # only if the body failed
        log.append(f"{name} failed: {e}")
        raise                                   # let the exception go on
    log.append(f"{name} ok")                    # only if it didn't


with override("debug", True):
    with step("first"):
        assert settings["debug"] is True

try:
    with override("debug", True), step("second"):
        raise RuntimeError("disk full")
except RuntimeError:
    print(log, settings)
```

The program prints `['first ok', 'second failed: disk full'] {'debug': False}`.

If the body fails, the exception appears in your function **at the `yield`**, as if that line had failed. That's why `yield` has to be inside the `try`. It gives you three places for your code:

| Place | Runs | Good for |
|---|---|---|
| `finally` | in every case | closing, restoring |
| `except` | only if the body failed | undoing, noting the error |
| after the `try` | only if the body succeeded | confirming |

> [!WARNING]
> Don't forget the `raise` in `except`. Without it, the exception ends there, and the program goes on after the `with` as if all were well.

`with a(), b():` is the short form of two `with` blocks, one inside the other. `b` ends first and `a` last, like brackets.

**For the next lab: undoing changes.** You will write a store that can take back several changes. Before each change, note the key and its old value. To undo, go through the notes **from the last to the first**:

| Change | Note before it | Undo, from bottom to top |
|---|---|---|
| `x` from 1 to 2 | `x` was 1 | then 1: correct |
| `x` from 2 to 3 | `x` was 2 | first back to 2 |

From the first to the last, `x` would end up as 2. And one more question: what do you note if the key didn't exist at all? `None` could also be a value that someone stored. The lesson about caches had an answer to that.

## Roll back a failed transaction
id: transaction
difficulty: hard
minutes: 35
concepts: context managers, undo log, exceptions

A shop program books an order in several steps: reduce the stock, add the invoice, note the customer. If step three fails, steps one and two must not remain. Databases solve this with **transactions**: a group of changes that takes effect as a whole or not at all.

Write `class Store`, which keeps keys and values in memory and can do the same:

| Call | Effect |
|---|---|
| `get(key)` | returns the value, or `None` if there is no such key |
| `set(key, value)` | stores the value |
| `delete(key)` | removes the key if it's there |
| `items()` | returns all pairs `(key, value)`, sorted by key |
| `with store.transaction():` | groups the changes made in the body |

- If the body raises an exception, undo every change made in it, and let the exception go on. If the body finishes, keep the changes.
- Transactions can be nested, one `with` inside another. If the inner one fails, only its own changes are undone. If the outer one fails, everything is undone, also what a finished inner transaction changed.
- `None` is a value like any other. A key that was set to `None` appears in `items()`.

A store can have 200 000 keys and run 20 000 small transactions. Copying the whole dict for each one is too slow.

### Hints
- Begin with one transaction, not nested. What do you have to note before each change, and in which order do you undo?
- How do you note "this key didn't exist"? Test it with a key that is set for the first time in a failing transaction.
- For nesting, all transactions can use the same list of notes. What does a transaction have to remember at its start, to know which notes are its own?
- When may you throw the notes away? Think of an inner transaction that has finished while the outer one is still running.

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
    # Processor time, not wall time: a busy machine must not fail a correct solution.
    def stop(*_):
        raise TimeoutError(f"still running after {seconds} s of processor time: does each transaction copy the whole store?")
    try:
        old = signal.signal(signal.SIGPROF, stop)
    except (ValueError, AttributeError):
        return fn()
    signal.setitimer(signal.ITIMER_PROF, seconds)
    try:
        return fn()
    finally:
        signal.setitimer(signal.ITIMER_PROF, 0)
        signal.signal(signal.SIGPROF, old)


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

# 6 · Files, modules, tests and debugging
Core: Read and write files, organize code into modules, write tests that catch real bugs and fix code that isn't yours.

## Read and write text files
id: py_text_files
minutes: 13
summary: Open a file, go through its lines, write a new one, and know what encodings and line ends do.
concepts: open, with, read, write, encoding, pathlib

> [!NOTE]
> After this chapter you can:
> - read a file line by line (lab *Collect the errors from a log*)
> - split a program into modules and give it a command line
> - write tests that fail when the code is wrong (lab *Write tests that catch the bugs*)
> - find bugs in code that someone else wrote (lab *Fix the usage report*)

Everything your programs knew so far was gone when they ended. A program that keeps a shopping list, reads settings or looks for errors in a log needs **files**: data that stays on the disk.

Working with a file has three steps: open it, read or write, and close it. Closing matters, because text you write may wait in memory until then. You know a block that closes things for you, even if something fails:

```text
with open("notes.txt", encoding="utf-8") as f:
    for line in f:
        print(line)
```

`f` is the open file, and a `for` loop gives you its lines one after another. Only one line at a time is in memory, so this works for a file of many gigabytes too.

| You write | You get | Good for |
|---|---|---|
| `for line in f:` | one line after another | large files, logs |
| `f.read()` | the whole content as one string | small files |
| `f.read().splitlines()` | a list of lines, without line ends | small files, line by line |
| `f.write(text)` | adds the text; you write the `\n` yourself | |

The second argument of `open`, the **mode**, says what you want to do:

| Mode | Meaning | If the file exists | If it doesn't |
|---|---|---|---|
| `"r"`, or nothing | read | reads it | `FileNotFoundError` |
| `"w"` | write | **empties it first** | creates it |
| `"a"` | append | writes at its end | creates it |
| `"x"` | create | `FileExistsError` | creates it |

> [!WARNING]
> `open(path, "w")` empties the file at once, before you have written anything. A wrong path or a crash right after it costs you the old content.

**Lines end with `\n`.** The character `\n` means "new line", and it's part of each line you read. That surprises everybody once:

| File content | `line` is | You want |
|---|---|---|
| `tea` and a line end | `"tea\n"` | `line.rstrip("\n")`, which is `"tea"` |
| an empty line | `"\n"` | `line.strip() == ""` tells you it's empty |
| the last line, without a line end | `"milk"` | works the same, `rstrip` finds nothing to remove |

`"tea\n" == "tea"` is `False`. If a comparison fails although both look the same, print them with `!r`.

**What does `encoding="utf-8"` do?** A disk stores only numbers from 0 to 255, called **bytes**. An encoding says which bytes stand for which character. UTF-8 can store all characters and is used almost everywhere. If you leave it out, Python may ask the operating system, and on some Windows computers `é` then turns into `Ã©`. So always write it.

**Paths.** `"notes.txt"` means a file in the folder where the program was **started**, which isn't always the folder of your `.py` file. A `Path` helps you to build paths and has short forms for small files. With `p = Path("data") / "notes.txt"`:

| You write | You get |
|---|---|
| `p.name`, `p.suffix` | `"notes.txt"`, `".txt"` |
| `p.parent` | the folder `data` |
| `p.exists()` | is there such a file? |
| `p.read_text(encoding="utf-8")` | opens, reads all, closes |
| `p.write_text(text, encoding="utf-8")` | like mode `"w"`: replaces the content |

This program works in a folder that is deleted afterwards, so it leaves nothing on your disk:

```python
import tempfile
from pathlib import Path

with tempfile.TemporaryDirectory() as folder:
    path = Path(folder) / "shopping.txt"

    with open(path, "w", encoding="utf-8") as f:
        f.write("tea\n")
        f.write("\n")                           # an empty line
    with open(path, "a", encoding="utf-8") as f:
        f.write("crème\n")                      # added at the end

    items = []
    with open(path, encoding="utf-8") as f:
        for number, line in enumerate(f, 1):
            item = line.rstrip("\n")
            if item != "":
                items.append((number, item))

    assert path.read_text(encoding="utf-8") == "tea\n\ncrème\n"
    try:
        open(Path(folder) / "missing.txt", encoding="utf-8")
    except FileNotFoundError:
        items.append("no such file")
print(items)
```

The program prints `[(1, 'tea'), (3, 'crème'), 'no such file']`.

If `line` still had its line end, the comparison with `""` would be wrong for line 2, and the empty line would be in the result.

Chapter 12 goes further: replacing a file so that nobody ever sees half of it, reading only the end, and files that aren't text.

## Collect the errors from a log
id: error_messages
difficulty: easy
minutes: 9
concepts: files, lines, strings

A server writes one line per event into a log file: a level, one space, and a message.

```text
INFO started
ERROR disk full
ERRORS counted: 1
ERROR café not found
```

Write `solve(path)`. `path` is the path of such a file, encoded in UTF-8. Return a list with the messages of all lines whose level is exactly `ERROR`, in the order of the file. Messages have no line end.

For the file above, return `["disk full", "café not found"]`. `ERRORS` is another word, so its line doesn't count.

Lines can be empty, the last line may have no line end, and the file can be empty.

### Hints
- Which block opens the file and closes it in every case? What does the loop give you for each line, exactly? Print it with `!r`.
- The level ends at the first space. The message may contain more spaces. Which string method cuts only once?
- If your messages look right but the test fails, look at their last character.

### Starter
```python
def solve(path):
    pass
```

### Solution
```python
def solve(path):
    messages = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            level, _, message = line.rstrip("\n").partition(" ")
            if level == "ERROR":
                messages.append(message)
    return messages
```

### Files
```python file=problem.py
import tempfile
from pathlib import Path

from gymkit.spec import Problem


def reference(text):
    pairs = [line.partition(" ") for line in text.split("\n")]
    return [message for level, _, message in pairs if level == "ERROR"]


def call(module, args):
    (text,) = args
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "server.log"
        path.write_bytes(text.encode("utf-8"))
        return module.solve(str(path))


def cases():
    rows = [
        ("INFO started\nERROR disk full\nERRORS counted: 1\nERROR café not found\n", "statement"),
        ("", "empty file"),
        ("ERROR last line", "no line end"),
        ("\nINFO a\n\nERROR b\n\n", "empty lines"),
        ("INFO an ERROR happened\nWARN ERROR x\nerror y\n", "ERROR in other places"),
        ("ERROR a  b c \nERROR a  b c \n", "spaces inside and at the end"),
    ]
    return [{"text": t, "_name": n} for t, n in rows]


def build():
    return Problem(slug="error_messages", title="Collect the errors from a log", difficulty="easy",
                   summary="files, lines, strings", params=["text"], reference=reference,
                   functional_cases=cases, call=call)
```

### Editorial
`with` closes the file, and the loop holds only one line in memory. So this also works for a log that is larger than the memory.

`line.rstrip("\n")` removes only the line end. `line.strip()` would also remove spaces that belong to the message. `line.startswith("ERROR")` looks simpler, but it accepts `ERRORS counted: 1` as well.

```python
def solve(path):
    messages = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            level, _, message = line.rstrip("\n").partition(" ")
            if level == "ERROR":
                messages.append(message)
    return messages
```

## Modules, packages and environments
id: py_testing
minutes: 13
summary: Split a program into files, know where import looks, and give each project its own set of packages.
concepts: modules, import, packages, venv, pip, __main__

Your shop program has grown to 600 lines. You scroll a lot, and a second program needs the same function `parse_cents`. You could copy it, but then a bug has to be fixed twice.

Put the function into a file of its own instead. Every `.py` file is a **module**, and other files can **import** what it defines:

```text
shop/
  prices.py      def parse_cents(text): ...
  report.py      from prices import parse_cents
```

You have used imports several times. These are the forms:

| You write | You then use | Good for |
|---|---|---|
| `import math` | `math.sqrt(16)` | most cases: readers see where a name comes from |
| `from math import sqrt` | `sqrt(16)` | a name you need often |
| `import datetime as dt` | `dt.date(2026, 1, 31)` | long names |
| `from math import *` | `sqrt(16)` | better never: nobody knows which names it brings |

**What does an import do?** On the first import, Python **runs the file** from top to bottom and keeps everything it defined. A second import, anywhere in the program, gets the same finished module and doesn't run it again.

That has a consequence. If a file prints something or deletes files at the top level, it does so when somebody only wants one of its functions. That's the reason for these lines at the end of many files:

```text
if __name__ == "__main__":
    main()
```

| How the file is used | `__name__` is | `main()` runs |
|---|---|---|
| started: `python prices.py` | `"__main__"` | yes |
| imported: `import prices` | `"prices"` | no |

The next program shows this. It writes a small module into a temporary folder and imports it:

```python
import importlib
import sys
import tempfile
from pathlib import Path

SOURCE = '''
loaded_as = __name__

def parse_cents(text):
    whole, _, cents = text.partition(".")
    return int(whole) * 100 + int(cents or 0)

if __name__ == "__main__":
    print("started as a program")
'''

with tempfile.TemporaryDirectory() as folder:
    (Path(folder) / "prices.py").write_text(SOURCE, encoding="utf-8")
    sys.path.insert(0, folder)                  # the list of folders where import looks
    prices = importlib.import_module("prices")  # the same as: import prices
    again = importlib.import_module("prices")
    sys.path.remove(folder)

assert prices is again                          # loaded once, shared by everyone
assert prices.parse_cents("12.34") == 1234
print(prices.loaded_as, Path(prices.__file__).name)
```

The program prints `prices prices.py`.

"started as a program" isn't printed, because the file was imported. (`int(cents or 0)` uses 0 if `cents` is empty: `or` gives its second value if the first counts as false.)

**Where does `import` look?** In this order, and it takes the first match:

| Place | Example |
|---|---|
| 1. the folder of the program you started | your `prices.py` |
| 2. the standard library, which comes with Python | `math`, `json`, `random` |
| 3. the installed packages | `pytest` |

So a file of yours called `random.py` hides the standard `random`, and programs fail in strange ways. Don't name your files after standard modules.

**Packages from other people** are on [pypi.org](https://pypi.org). `pip` installs them. Two projects may need different versions of the same package. So give each project its own **virtual environment**, a folder with its own Python and its own packages:

| Step | macOS and Linux | Windows |
|---|---|---|
| create it, once per project | `python3 -m venv .venv` | `py -m venv .venv` |
| use it, in each new terminal | `source .venv/bin/activate` | `.venv\Scripts\activate` |
| install something into it | `python -m pip install pytest` | the same |
| see what is installed | `python -m pip list` | the same |

If Python says `ModuleNotFoundError` for something you installed, you almost always forgot the second step.

> [!NOTE]
> Anybody can publish on PyPI, also under a name that looks almost like a well-known one. Check the spelling before you install.

A folder of modules is called a **package**: `shop/prices.py` is then imported as `shop.prices`. Larger projects describe themselves in a file called `pyproject.toml`, with their name, their version and the packages they need. Inside such a project, `pip install -e .` installs those packages and makes the project's own modules importable from everywhere in the environment.

## Command-line programs
id: py_cli
minutes: 13
summary: Read arguments, report problems on the right channel, return an exit code and start other programs.
concepts: argparse, logging, exit codes, subprocess

You have a program that resizes one picture, and its name and width are written in the code. For the next picture you have to edit the program. A colleague who wants to use it has to understand it first.

Instead, the user should be able to say what they want when they start it:

```text
python resize.py a.png b.png --width 640
```

The words after the file name are the **arguments**. You could read them from the list `sys.argv`, but then you have to handle missing values, wrong types and typos yourself. The standard module `argparse` does it. You describe what you expect:

```pycon
>>> import argparse
>>> p = argparse.ArgumentParser(prog="resize")
>>> _ = p.add_argument("files", nargs="+")
>>> _ = p.add_argument("--width", type=int, default=800)
>>> args = p.parse_args(["a.png", "b.png", "--width", "640"])
>>> args.files, args.width
(['a.png', 'b.png'], 640)
```

| Description | Meaning | User writes |
|---|---|---|
| `"files"` | a value by position, required | `a.png` |
| `nargs="+"` | one or more of them, as a list | `a.png b.png` |
| `"--width"` | an option, can be left out | `--width 640` |
| `type=int` | convert it, and refuse anything else | |
| `default=800` | the value if the option is missing | |
| `action="store_true"` | a switch: `True` if it's there | `--verbose` |

You get a `--help` page and clear error messages for free.

**Two ways to write.** A program has two output channels. In a terminal they look the same, but they can be separated:

| Channel | For | You use |
|---|---|---|
| **stdout** | the result, which another program or a file may receive | `print` |
| **stderr** | messages to people: progress, warnings, errors | `logging`, or `print(..., file=sys.stderr)` |

If somebody saves your output with `python resize.py a.png > list.txt`, only stdout goes into the file. A warning in the middle of the results would break it.

`logging` gives each message a **level**: `debug`, `info`, `warning`, `error`. You choose from which level on they are shown, without removing any of them from the code.

**Did it work?** People read messages, but other programs look at the **exit code**, a number that each program returns when it ends. 0 means success, and everything else means failure.

```python
import argparse
import logging

log = logging.getLogger("resize")


def main(argv=None):
    p = argparse.ArgumentParser(prog="resize")
    p.add_argument("files", nargs="+")
    p.add_argument("--width", type=int, default=800)
    p.add_argument("-v", "--verbose", action="store_true")
    args = p.parse_args(argv)                   # None: take the real command line

    level = logging.ERROR
    if args.verbose:
        level = logging.DEBUG
    logging.basicConfig(level=level)            # show messages from this level on

    exit_code = 0
    for name in args.files:
        if not name.endswith(".png"):
            log.warning("skipping %s", name)
            exit_code = 1
            continue
        log.debug("resizing %s to %d", name, args.width)
        print(name, args.width, end="; ")
    return exit_code


assert main(["a.png"]) == 0
code = main(["b.png", "notes.txt", "--width", "640"])
print("exit code", code)
```

The program prints `a.png 800; b.png 640; exit code 1`.

The warning about `notes.txt` isn't shown, because the level is `ERROR` unless the user adds `-v`.

In a real script, the last three lines are replaced by these, with `import sys` at the top:

```text
if __name__ == "__main__":
    sys.exit(main())
```

`sys.exit` ends the program with that exit code. And because `main` takes the arguments as a parameter, you can call it from a test like any other function.

**Starting another program** works with `subprocess.run`:

```text
result = subprocess.run(["git", "status"], capture_output=True, text=True, timeout=10)
result.returncode, result.stdout
```

| Argument | Meaning |
|---|---|
| `["git", "status"]` | the program and its arguments, as a **list** |
| `capture_output=True, text=True` | give me its output as strings |
| `timeout=10` | stop it after 10 seconds |
| `check=True` | raise an exception if its exit code isn't 0 |

> [!WARNING]
> Don't build one long string and set `shell=True`. The shell gives special characters a meaning, so a file called `x; rm -rf ~` becomes a command that deletes your files. In a list, each item reaches the program as one argument, whatever it contains.

## Tests that find bugs
id: py_mutants
minutes: 15
summary: Choose inputs where bugs hide, check the whole result, and test the test by breaking the code.
concepts: testing, pytest, boundaries, fakes, mutation testing

The shop's `parse_cents` turns `"12.34"` into 1234. You tried it with a few prices, and it works. Next month somebody makes it shorter: `int(float(text) * 100)`. They try `12.34` and `7`, and both are right. A week later the accounts are wrong, because `19.99` gives 1998.

A **test** is a piece of code that calls your code with a known input and compares the result. You keep it and run it after every change. In the labs you have seen it from the other side: the grader is a set of tests.

A test isn't good because it passes. It's good if it would **fail when the code is wrong**. So the question for each test is: which bug would this catch? Bugs gather in a few places:

| Place | Try |
|---|---|
| the limits | an empty input, one item, exactly at a limit, one more |
| the rare path | the error case, a duplicate, the last incomplete group |
| hidden assumptions | negative, zero, unsorted, capital letters |
| side effects | is the caller's list still the same? Does a second call give the same result? |

The check must be strict, too. `assert len(result) == 3` is happy with three wrong items. Compare the whole result.

**How good are your tests?** Break the code on purpose, and see whether they notice. If they pass with a wrong version, they would miss a real bug of that kind too. Such a broken version is called a **mutant**.

```python
def parse_cents(text):
    """'12.34' -> 1234. Raises ValueError for anything else."""
    whole, dot, cents = text.partition(".")
    if not (whole.isascii() and whole.isdecimal()):
        raise ValueError(f"bad amount {text!r}")
    if dot and not (len(cents) == 2 and cents.isascii() and cents.isdecimal()):
        raise ValueError(f"bad amount {text!r}")
    return int(whole) * 100 + int(cents or 0)


def by_float(text):                             # the shorter version: a mutant
    return int(float(text) * 100)


def weak_check(parse):
    assert parse("12.34") == 1234
    assert parse("7") == 700


def good_check(parse):
    for text, want in [("12.34", 1234), ("0.05", 5), ("7", 700), ("19.99", 1999)]:
        assert parse(text) == want, text
    for text in ["", ".50", "1.5", "1.234", "-1.00", "abc"]:
        try:
            parse(text)
        except ValueError:
            continue                            # that's what we wanted
        raise AssertionError(f"accepted {text!r}")


weak_check(parse_cents)
good_check(parse_cents)
weak_check(by_float)                            # passes: the bug isn't noticed
try:
    good_check(by_float)
except AssertionError as e:
    print("caught:", e)
```

The program prints `caught: 19.99`.

**Testing that something fails** has a trap. Look at the second loop. If `parse` raises nothing, the program reaches the `raise` line, and the test fails. Without that line, a function that accepts everything would pass.

**Running tests with pytest.** Most Python projects use the package `pytest`. Put the tests into files called `test_*.py`, in functions whose names start with `test_`:

```text
import pytest
from prices import parse_cents

@pytest.mark.parametrize("text, want", [("12.34", 1234), ("0.05", 5), ("19.99", 1999)])
def test_valid(text, want):
    assert parse_cents(text) == want

def test_rejects_missing_whole():
    with pytest.raises(ValueError):
        parse_cents(".50")
```

| You write | Meaning |
|---|---|
| `assert ...` | a normal `assert`; if it fails, pytest shows the values |
| `@pytest.mark.parametrize(...)` | run this test once per row; each row passes or fails by itself |
| `with pytest.raises(ValueError):` | the body must raise this, or the test fails |
| `python -m pytest` | in the terminal: find and run all tests |
| `python -m pytest -k valid` | only the tests with `valid` in their name |
| `python -m pytest -x` | stop at the first failure |

With the shorter version of `parse_cents`, the output contains `assert 1998 == 1999`. You see at once what went wrong.

**Code that is hard to test.** A function that asks for the current time gives another result each time. One that calls a server needs the server. Hand such things in as **parameters**, as you did with `now` in the sliding window. Then a test can pass a fixed time, or a small function that returns what the test needs. That is called a **fake**.

## Write tests that catch the bugs
id: catch_bugs
difficulty: medium
minutes: 20
concepts: testing, assertions, boundaries

This time you write the tests, and the lab checks how good they are.

The function under test is `chunk(items, size)`. It cuts a list into pieces, for example to send 1000 rows to a database in groups of 100. This is what it must do:

- Return a list of lists with `size` items each, in the original order. Only the last one may be shorter.
- No piece is empty. `chunk([], 3)` returns `[]`.
- `size` must be at least 1. `chunk(items, 0)` raises a `ValueError`.
- The list `items` stays as it was.

Write `check(chunk)`, a function with `assert` statements that tests a given `chunk`. The lab calls it with a correct version, which must pass. Then it calls it with five broken ones. For each of them, your `check` must fail an `assert` or raise another exception.

### Hints
- Take the four rules one by one. How could somebody break each of them by accident, and which input shows it?
- Lists whose length is a multiple of `size` are special, and so are `size = 1` and an empty list. Compare the whole result each time.
- For the last rule, you need a name for the list, so that you can look at it after the call.
- If the test for `size = 0` accepts everything, look at the trap in the lesson: what happens if nothing is raised?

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
minutes: 15
summary: Narrow a problem down step by step, and recognize five bugs that every Python programmer meets.
concepts: tracebacks, breakpoint, debugging, shared state, late binding

The weekly report stops with an error. Many people now change a line, run it again, change another, and after an hour the program is different but not better. Finding a bug is a **search**, and a search needs a method.

**1. Read the message.** You know how to read a traceback from the bottom up:

```text
Traceback (most recent call last):
  File "report.py", line 20, in <module>
    print(summary(rows))
  File "report.py", line 8, in summary
    return total / len(rows)
ZeroDivisionError: division by zero
```

It says what happened and where. But the place of the error isn't always the place of the **bug**. The division in line 8 is fine. The question is why `rows` is empty, and the answer is further up.

**2. Make it happen again, with less.** Find the smallest input that still goes wrong. With three rows you can see everything, and with a million you can't.

**3. Compare what you expect with what is.** Choose a place in the program and say what a value should be there. Then look:

| You write | What it does |
|---|---|
| `print(f"{rows=}")` | prints the name and the value: `rows=[]` |
| `breakpoint()` | stops the program there, and you can look around |

After a `breakpoint()` you type short commands:

| Command | Meaning |
|---|---|
| `p rows` | print a value |
| `n` | run the next line |
| `s` | step into the function that is called next |
| `c` | continue until the next `breakpoint()` |
| `q` | quit |

**4. Halve.** If the value is still right in the middle of the program, the bug is in the second half. Then look in the middle of that half. Even 1000 lines need only about ten looks.

**5. Write a test that fails because of the bug, and then fix it.** So you know that the fix works, and that the bug won't come back unnoticed.

**Bugs without an error message.** Some programs just give a wrong result. Five causes come from how Python works, and you have met most of them in this course:

```python
def collect(rows, seen=[]):                     # 1. one list, shared by all calls
    seen.extend(rows)
    return seen


first = collect(["a"])
assert collect(["b"]) == ["a", "b"] and first == ["a", "b"]

adders = [lambda x: x + n for n in (1, 2, 3)]   # 2. all look at the same n
assert [f(0) for f in adders] == [3, 3, 3]

grid = [[0] * 2] * 2                            # 3. the same row twice
grid[0][0] = 7
assert grid == [[7, 0], [7, 0]]

numbers = [3, 1, 2]
result = numbers.sort()                         # 4. sorts in place, returns None
assert result is None and numbers == [1, 2, 3]

evens_gone = [2, 4, 6, 8]
for x in evens_gone:                            # 5. removing moves the rest forward
    if x % 2 == 0:
        evens_gone.remove(x)
print(evens_gone)
```

The program prints `[4, 8]`.

The last one is worth following by hand. The loop remembers only a position:

| Position | List | `x` | List afterwards |
|---|---|---|---|
| 0 | `[2, 4, 6, 8]` | 2 | `[4, 6, 8]` |
| 1 | `[4, 6, 8]` | 6 | `[4, 8]` |
| 2 | `[4, 8]` | the loop ends | |

After each removal the rest moves forward, and the next item is skipped. With a dict, Python notices it and raises `RuntimeError: dictionary changed size during iteration`.

| Bug | Sign | Cure |
|---|---|---|
| `def f(x, acc=[])` | the second call gives a wrong result | `acc=None`, make the list inside |
| a lambda in a loop | all behave like the last one | `lambda x, n=n: ...` |
| `[[0] * 2] * 2` | one change shows up in every row | `[[0] * 2 for _ in range(2)]` |
| `xs = xs.sort()` | `None` where a list should be | `xs.sort()`, or `sorted(xs)` |
| changing a list while looping over it | items are skipped | build a new list, or loop over a copy |

> [!TIP]
> **Call the function twice.** A bug that appears only the second time has to do with something that survived the first call.

## Fix the usage report
id: fix_usage_report
difficulty: medium
minutes: 25
concepts: debugging, mutable defaults, closures, iteration

Much of a programmer's work is repairing code that someone else wrote. Here is a report on how long each user's requests took. It passed its only test, and then it went wrong with real data.

It contains **five** bugs. The structure is fine, so change as little as you can. This is what `solve(events, min_events, limits)` should do:

- `events` is a list of `[user, ms]`. Collect the times per user, and leave out users with fewer than `min_events` events.
- Return `[user, median, over]` for each remaining user, sorted by user.
- `median` is the middle time: sort the user's `n` times and take the one at index `n // 2`.
- `over` has one number for each entry in `limits`: how many of the user's times are greater than that limit.
- One call doesn't affect the next, and `events` stays as it was.

`solve([["b", 5], ["a", 30], ["a", 10], ["a", 20]], 2, [15, 25])` gives `[["a", 20, [2, 1]]]`.

### Hints
- Start with the example, and read the traceback. After each repair, run it again. The next bug shows itself.
- Then try what the example doesn't: call `solve` twice, use two different limits, and let two users be too rare.
- Compare each function with the table of five bugs from the lesson. Four rows of it appear in this code.
- The fifth bug isn't in the table. Read the description once more, sentence by sentence, and check each one.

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
solve([["a", 4], ["a", 1], ["a", 3], ["a", 2]], 1, []) == [["a", 3, []]]
solve([["a", 8], ["a", 6]], 1, [7]) == [["a", 8, [1]]]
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

# 7 · Types and pattern matching
Core: Type hints, protocols, match, dataclass schemas and descriptors.

## Type hints
id: py_types
minutes: 11
summary: Write down what goes in and what comes out, and let a checker find mismatches before the program runs.
concepts: type hints, Optional, Protocol, TypeVar, mypy

`def total(items, by)`: is `by` a string, a function, a number? You'd have to read the body, or a caller, to find out. **Type hints** put the answer in the signature:

```pycon
>>> def total(prices: list[int], discount: float = 0.0) -> int:
...     return round(sum(prices) * (1 - discount))
>>> total([100, 50], 0.1)
135
```

A type follows the colon, and the arrow gives the type of the result. `list[int]` is a list of ints, `dict[str, int]` a dict from strings to ints, and `str | None` means "a string or `None`".

**Python doesn't check them.** It stores the hints and runs the code whatever you pass. The checking is done by a separate program, such as mypy, or by your editor. It reads the code without running it and compares every call with the signature:

```sh
python -m pip install mypy
mypy shop.py     # Argument 2 to "total" has incompatible type "str"; expected "float"
```

So the benefit comes before the first run: a wrong argument is underlined while you type.

The most valuable hint is `| None`. A function that may find nothing says so, and the checker complains about every caller that forgets the case.

```python
from collections.abc import Callable, Iterable
from typing import Protocol, TypeVar

T = TypeVar("T")


def first(items: Iterable[T], test: Callable[[T], bool]) -> T | None:
    for x in items:
        if test(x):
            return x
    return None


class Sink(Protocol):                           # anything that has this method
    def write(self, text: str) -> int: ...


class Memory:                                   # fits Sink without mentioning it
    def __init__(self) -> None:
        self.lines: list[str] = []

    def write(self, text: str) -> int:
        self.lines.append(text)
        return len(text)


def report(names: Iterable[str], out: Sink) -> int:
    return sum(out.write(name) for name in names)


found = first([1, 5, 8], lambda n: n > 4)
if found is not None:                           # after this test, the checker knows it's an int
    assert found + 1 == 6

memory = Memory()
written = report(["ann", "bob"], memory)        # a file would fit too
print(written, memory.lines, first([], bool))
```

The program prints `6 ['ann', 'bob'] None`.

Three building blocks appear here:

- **`Iterable[str]`** accepts lists, sets, files and generators. For parameters, ask for as little as you need. For results, be exact.
- **`TypeVar`** connects types. `first` works for any `T`, and the checker learns that a list of ints gives an int or `None`.
- **`Protocol`** describes what an object must be able to do, not what it's called. `report` needs a `write` method, so a file, a socket wrapper and the `Memory` class for tests all fit.

`Any` turns checking off for a value. You meet it with data from outside, such as parsed JSON. Convert that data into typed objects at the edge of your program, and the rest can rely on the types.

## Match on the shape of data
id: py_match
minutes: 9
summary: Describe what the data should look like and get its parts in the same step.
concepts: match, patterns, guards, validation

Data from outside is nested, and you can't trust its form. Suppose a message should be a dict with a `"kind"` of `"path"` and a list of points. With `if`, you first check that it's a dict, then that the key exists, then that the value is a list, then that it isn't empty, and only then take the first point.

`match` lets you write down the **shape** you expect. If the data has it, the names in the pattern are filled in:

```pycon
>>> message = {"kind": "path", "points": [[0, 1], [2, 3]]}
>>> match message:
...     case {"kind": "path", "points": [[x, y], *rest]}:
...         print(x, y, len(rest))
...     case _:
...         print("something else")
0 1 1
```

A pattern looks like the expression that would build the data. In it, a **literal** such as `"path"` must be equal, and a **bare name** such as `x` matches anything and stores it. Python tries the cases from top to bottom and runs the first that fits. `_` matches everything, so it comes last.

| Pattern | Matches |
|---|---|
| `{"kind": "path"}` | a dict with this pair; other keys may exist |
| `[a, b]` | a list or tuple with exactly two items |
| `[first, *rest]` | one or more items |
| `[]` | an empty list |
| `str(name)` | a string, stored as `name` |
| `"text" \| "label"` | one of the two |
| `... if n > 0` | the pattern, if the condition also holds |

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


assert describe({"kind": "circle", "r": 2, "color": "red"}) == "circle 2"
assert describe({"kind": "circle", "r": -1}) == "unknown"     # the guard failed
assert describe({"kind": "circle", "r": "2"}) == "unknown"    # a string isn't a number
assert describe({"kind": "path"}) == "unknown"                # the key is missing
assert describe("circle") == "unknown"                        # not even a dict
print(describe({"kind": "path", "points": [[0, 1], [2, 3]]}),
      describe({"kind": "label", "body": "hi", "style": {"bold": True}}))
```

The program prints `path from 0,1 with 1 more bold hi`.

None of the wrong shapes raises an error. They just don't match and fall through to `_`.

Three things surprise people:

- **A bare name never compares.** `case limit:` doesn't check whether the value equals your variable `limit`. It matches everything and overwrites it. Use a guard: `case n if n == limit:`.
- **`{}` matches every dict**, because patterns allow extra keys.
- **`int(n)` matches `True`**, because Python treats booleans as a kind of integer. If that matters, exclude them with a guard.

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
minutes: 9
summary: Ask a class which fields it has and what types they expect, and use that to drive generic code.
concepts: introspection, dataclasses.fields, get_type_hints, get_origin, recursion

A config loader for one class is easy: read `host`, check that it's a string, read `port`, and so on. But then you need the same for the next class. The class definition already says everything the loader has to know, so let the program **read the definition**.

Classes and types are objects as well, and you can ask them questions. This is called introspection.

```pycon
>>> import dataclasses
>>> from typing import get_args, get_origin, get_type_hints
>>> @dataclasses.dataclass
... class Job:
...     name: str
...     retries: int = 3
...     tags: list[str] = dataclasses.field(default_factory=list)
>>> [f.name for f in dataclasses.fields(Job)]
['name', 'retries', 'tags']
>>> get_type_hints(Job)["retries"]
<class 'int'>
```

A type such as `int` is a class you can compare with. `list[str]` is compound, and two functions take it apart into the outer type and what's inside:

```pycon
>>> get_origin(list[str]), get_args(list[str])
(<class 'list'>, (<class 'str'>,))
>>> get_origin(int) is None
True
>>> get_args(str | None)
(<class 'str'>, <class 'NoneType'>)
```

With these pieces you can write a function that works for every type, by handling each *form* a type can have:

```python
import dataclasses
from dataclasses import MISSING, dataclass, field
from typing import get_args, get_origin, get_type_hints


@dataclass
class Owner:
    name: str


@dataclass
class Job:
    name: str
    retries: int = 3
    tags: list[str] = field(default_factory=list)
    owner: Owner | None = None


def describe(tp):
    if dataclasses.is_dataclass(tp):
        return {f: describe(t) for f, t in get_type_hints(tp).items()}
    if get_origin(tp) is list:
        return [describe(get_args(tp)[0])]
    if type(None) in get_args(tp):              # T | None
        inner = [t for t in get_args(tp) if t is not type(None)][0]
        return ("optional", describe(inner))
    return tp.__name__


required = [f.name for f in dataclasses.fields(Job)
            if f.default is MISSING and f.default_factory is MISSING]
assert required == ["name"]

values = {"name": "sync", "retries": 1}
job = Job(**values)                             # ** spreads a dict into named arguments
assert job.retries == 1 and dataclasses.asdict(job)["tags"] == []
print(describe(Job))
```

The program prints `{'name': 'str', 'retries': 'int', 'tags': ['str'], 'owner': ('optional', {'name': 'str'})}`.

`describe` calls **itself** for the parts: the element type of a list, the type inside an optional, each field of a dataclass. The parts are types too, only smaller, until a plain class such as `str` is reached. A function that calls itself is recursive, and it's the natural fit for anything nested.

`MISSING` marks a field without a default. It can't be `None`, because `None` is a perfectly good default.

The next lab is the same walk with a value at its side. At every step you have a type and the data that should fit it. To report *where* something is wrong, pass the path down as another argument and make it longer on each level.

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
minutes: 9
summary: What really happens at a.x and a.x = 5, and how an object can take over both.
concepts: attribute access, __dict__, __get__, __set__, __set_name__

You have seen `@property`, which runs a function when an attribute is read. If ten attributes need the same rule, ten properties would repeat the same code. To write the rule once, you have to know how attributes work.

An ordinary instance keeps its attributes in a dict:

```pycon
>>> class Account:
...     currency = "EUR"
...     def __init__(self, balance):
...         self.balance = balance
>>> a = Account(5)
>>> a.__dict__
{'balance': 5}
>>> a.currency
'EUR'
```

`balance` belongs to the instance. `currency` belongs to the class, and Python looks there too.

Before it touches the instance's dict, Python looks at the **class**. If the class has an attribute with that name, and that object has a `__set__` method, then `a.balance = 6` doesn't store anything. It calls the method. Reading calls `__get__` in the same way. Such an object is a **descriptor**:

```text
a.balance = 6    ──▶   Account.__dict__["balance"].__set__(a, 6)
a.balance        ──▶   Account.__dict__["balance"].__get__(a, Account)
```

```python
class Logged:
    def __set_name__(self, owner, name):        # called once, when the class is created
        self.name = name

    def __get__(self, obj, owner=None):
        if obj is None:                         # Account.balance: no instance involved
            return self
        return obj.__dict__[self.name]

    def __set__(self, obj, value):
        log.append(f"{self.name}={value}")
        obj.__dict__[self.name] = value         # store it on the instance


log = []


class Account:
    balance = Logged()
    limit = Logged()

    def __init__(self, balance, limit):
        self.balance = balance                  # goes through Logged.__set__
        self.limit = limit


a, b = Account(5, 10), Account(9, 0)
a.balance += 1                                  # __get__, then __set__
assert (a.balance, b.balance) == (6, 9)
assert isinstance(Account.balance, Logged)
print(log)
```

The program prints `['balance=5', 'limit=10', 'balance=9', 'limit=0', 'balance=6']`.

Keep track of who `self` is. There is **one** `Logged` object for `balance`, shared by all accounts. If it stored the value on itself (`self.value = value`), all accounts would have the same balance. So the value goes into `obj.__dict__`, and `obj` is the account.

`__set_name__` tells the descriptor which attribute it was assigned to, so you don't have to write `Logged("balance")`.

`property` is a descriptor that Python provides. Descriptors are also how methods get their `self`, and how database libraries turn class attributes into columns. You'll rarely write one, but they explain a lot of what looks like magic.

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

# 8 · Iterators and generators
Core: Produce values on demand, read only what you need and merge streams with a heap.

## Generators: values on demand
id: py_generators
minutes: 10
summary: What a for loop does behind the scenes, and how yield produces one value at a time.
concepts: iterators, next, yield, generators, laziness

A list holds all its items at once. For a log file of 50 GB that's impossible, and usually unnecessary: you look at one line, then at the next. So Python separates "having many values" from "getting them one by one".

An object that hands out values one by one is an **iterator**. You ask it with `next`:

```pycon
>>> it = iter(["a", "b"])
>>> next(it)
'a'
>>> next(it)
'b'
>>> next(it, "nothing left")
'nothing left'
```

This is all a `for` loop does. It calls `iter` once, then `next` until the iterator is finished. Lists, dicts, files and `range` can all be used in a `for` loop because each of them can provide an iterator.

You can write your own with a **generator**. It looks like a function, but uses `yield` instead of `return`:

```pycon
>>> def countdown(n):
...     print("started")
...     while n > 0:
...         yield n
...         n -= 1
>>> c = countdown(2)
>>> next(c)
started
2
>>> next(c)
1
```

Calling `countdown(2)` ran nothing; it only made the generator. The first `next` ran the code up to `yield`, handed out 2 and **paused** there, with all variables intact. The second `next` continued right after the `yield`.

Since a generator does its work only when asked, you can connect several, and each item travels through all of them before the next one is read:

```python
def numbered(lines, reads):
    for n, line in enumerate(lines, 1):
        reads.append(n)                         # a note, so that we can see who was read
        yield n, line


def only_errors(pairs):
    for n, line in pairs:
        if "ERROR" in line:
            yield f"{n}: {line}"


log = ["ok", "ERROR disk", "ok", "ERROR net", "ok"]
reads = []
errors = only_errors(numbered(log, reads))
assert reads == []                              # nothing has run yet

assert next(errors) == "2: ERROR disk"
assert reads == [1, 2]                          # it read just far enough

rest = list(errors)                             # list() asks until the end
assert rest == ["4: ERROR net"] and reads == [1, 2, 3, 4, 5]
print(rest, list(errors))
```

The program prints `['4: ERROR net'] []`.

The final `[]` shows the price: a generator can be used **once**. After it has finished, it stays empty, and Python doesn't warn you. If you need the values twice, make a list or create the generator again.

Read a pipeline like this from the end. The last stage asks the one before it, which asks the one before that. Data flows forward, but the demand comes from behind.

## Yield groups of items
id: py_yield
minutes: 6
summary: Collect items inside a generator, hand out a group when it's complete, and don't forget the last one.
concepts: generators, yield, grouping

A database accepts 500 rows per request, and your rows come one at a time. You need something in between that collects them into groups. A generator can do this well, because its variables survive between two `yield`s: it can fill a list over many steps and hand it out when it's ready.

Here is that pattern with a different rule for "ready". Text is split into paragraphs, and a blank line ends one:

```text
line    block        yields
"a"     [a]
"b"     [a, b]
""      []           [a, b]
"c"     [c]
(end)                [c]     ← the last block has no blank line after it
```

```python
def paragraphs(lines):
    block = []
    for line in lines:
        if line:
            block.append(line)
        elif block:                             # blank line, and there is something to hand out
            yield block
            block = []                          # start a new list
    if block:                                   # what's left at the end
        yield block


assert list(paragraphs(["a", "b", "", "", "c"])) == [["a", "b"], ["c"]]
assert list(paragraphs(["a", ""])) == [["a"]]   # nothing left over: no empty block
assert list(paragraphs([])) == []

blocks = paragraphs(["x", "", "y"])
print(next(blocks), next(blocks), next(blocks, "done"))
```

The program prints `['x'] ['y'] done`.

Most mistakes in such generators happen at the end. When the input stops, there may be an unfinished group, and it's easy to lose. Or there may be nothing left, and then you mustn't hand out an empty group. The `if block:` after the loop takes care of both.

`block = []` makes a **new** list. `block.clear()` would look equivalent, but the caller already holds the old list, and you would empty it in their hands. It's the shared-object effect from chapter 1.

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
minutes: 7
summary: Take only what you need from a stream, and know which functions read to the end.
concepts: generator expressions, islice, any, takewhile, laziness

If you want the first three errors in a huge log, reading should stop after the third. With generators this happens by itself, as long as **no stage asks for more than it needs**.

A comprehension in parentheses is a generator expression. It looks like a list comprehension, but computes nothing until it's asked:

```pycon
>>> squares = (n * n for n in range(1_000_000_000))
>>> next(squares), next(squares), next(squares)
(0, 1, 4)
```

A list of a billion squares would fill your memory. This takes no time, because only three were computed.

To take a fixed number of items, use `islice` from `itertools`. A slice such as `squares[:3]` doesn't work on generators, since they have no positions.

```python
from itertools import islice, takewhile

reads = []


def sensor():
    for value in [3, 8, 1, 9, 7, 2]:
        reads.append(value)                     # note every value that is really read
        yield value


high = (v for v in sensor() if v > 5)
assert reads == []
assert list(islice(high, 2)) == [8, 9]
assert reads == [3, 8, 1, 9]                    # 7 and 2 were never read

reads.clear()
assert any(v > 5 for v in sensor())             # stops at the first True
assert reads == [3, 8]

reads.clear()
start = list(takewhile(lambda v: v != 1, sensor()))   # until the condition fails
print(start, reads)
```

The program prints `[3, 8] [3, 8, 1]`.

It helps to sort the functions you know into two groups:

| Can stop early | Must read everything |
|---|---|
| `next`, `any`, `all`, `islice`, `takewhile`, `in`, a loop with `break` | `list`, `sorted`, `sum`, `max`, `min`, `len(list(...))` |

One function from the right column anywhere in the chain makes the whole thing read to the end. A single `list(lines)` at the start undoes all the laziness after it.

`takewhile` also read the 1. It had to, to find out that it should stop. That value is gone: whoever reads from the same source next won't see it. The same happens with a loop that breaks *after* fetching one item too many. If exact reading matters, count what you have before you ask for more.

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

## Heaps: the smallest item, quickly
id: py_heaps
minutes: 9
summary: How a heap keeps the smallest item at the front without sorting everything.
concepts: heapq, priority queue, O(log n)

A printer takes the most urgent job, a scheduler the task that's due next, a route planner the closest place. All of them need the same thing again and again: **take the smallest item, while new ones keep arriving**.

A sorted list makes taking easy, but every new item has to be put in its place, which moves the items behind it. An unsorted list makes adding easy, but you have to search for the smallest. A **heap** is a compromise that makes both cheap.

It is a tree in which every item is at most as large as the two below it:

```text
            1
          /   \
         3     2
        / \   /
       7   4 5
```

There is no order between 3 and 2, and the heap doesn't care. The one thing it promises is that the smallest item is at the top. To add an item, put it at the bottom and swap it upward while it's smaller than its parent. To remove the top, move the last item there and swap it downward. Either way you follow one path between top and bottom. In a tree with a million items, that path has only 20 steps: O(log n).

Python keeps the tree in an ordinary list, level by level, and the `heapq` module has functions that work on it:

```pycon
>>> import heapq
>>> h = []
>>> for x in [5, 1, 4, 2]:
...     heapq.heappush(h, x)
>>> h[0]
1
>>> heapq.heappop(h), heapq.heappop(h)
(1, 2)
```

```python
import heapq

jobs = [(3, "backup"), (1, "page on-call"), (2, "send report")]
heapq.heapify(jobs)                             # turn a list into a heap, in place, O(n)
heapq.heappush(jobs, (1, "answer health check"))

order = []
while jobs:
    urgency, name = heapq.heappop(jobs)
    order.append(name)
assert order == ["answer health check", "page on-call", "send report", "backup"]

numbers = [9, 4, 7, 1, 8]
assert heapq.nsmallest(2, numbers) == [1, 4]    # without sorting everything
assert heapq.nlargest(2, numbers) == [9, 8]

largest_first = [-n for n in numbers]           # heapq only knows "smallest first"
heapq.heapify(largest_first)
print(order[0], -heapq.heappop(largest_first))
```

The program prints `answer health check 9`.

Items are usually tuples: the number to sort by first, then the data. Tuples compare from left to right, so on a tie the next part decides. In the example two jobs have urgency 1, and the names decide. If the next part can't be compared, such as two dicts, Python raises a `TypeError`. Avoid this by putting a unique number between the priority and the data.

Don't print a heap and expect it to be sorted. Only `h[0]` means something. The rest is in heap order.

For the largest item first, store negated numbers and negate them again when you take them out.

## Merge with a heap of heads
id: merge_trace
minutes: 9
summary: Combine many sorted lists by comparing only their first remaining items.
concepts: heapq, k-way merge, tie-breaking

You have several lists, each already sorted, and want one sorted result. Joining and sorting them works, but it ignores what you already know, and it needs all of the data in memory.

Think of several queues of people, each ordered by height. The shortest person overall must be **at the front of one of the queues**, since everybody else has someone shorter ahead of them. So you only ever compare the front persons. When one leaves, the next in the *same* queue moves up.

A heap holds the fronts. Each entry has three parts: the value, the list it came from, and its position there. The last two tell you where to get the replacement.

```text
lists  A: 1 4 9    B: 1 2    C: 7

heap (fronts)          take     refill
A1  B1  C7             A1       A4
B1  A4  C7             B1       B2
B2  A4  C7             B2       (B is empty)
A4  C7                 A4       A9
C7  A9                 C7       (C is empty)
A9                     A9
```

```python
import heapq


def merge(lists):
    heads = []
    for i, xs in enumerate(lists):
        if xs:                                  # an empty list has no front
            heads.append((xs[0], i, 0))
    heapq.heapify(heads)

    out = []
    while heads:
        value, i, j = heapq.heappop(heads)
        out.append(value)
        if j + 1 < len(lists[i]):               # the same list moves up
            heapq.heappush(heads, (lists[i][j + 1], i, j + 1))
    return out


assert merge([[], []]) == []
assert merge([[2], [1]]) == [1, 2]
assert list(heapq.merge([1, 4, 9], [1, 2])) == [1, 1, 2, 4, 9]   # ready-made
print(merge([[1, 4, 9], [1, 2], [7]]))
```

The program prints `[1, 1, 2, 4, 7, 9]`.

With `k` lists the heap never holds more than `k` entries, so each step costs O(log k), no matter how long the lists are. And if you want only the first ten results, stop after ten: most of the data is never looked at.

The position of the list in the tuple has a second job. When two values are equal, it decides that the earlier list goes first, so the result is predictable. It also makes sure Python never compares what comes after it.

In the lab the sources are **iterators**. They have no positions and no length. You get the next item only by asking with `next`, and you can't put it back. What do you store in the heap instead of `j`, and how do you notice that a source is finished?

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

# 9 · The standard library toolbox
Core: `collections`, `bisect`, `itertools` and `decimal` replace most hand-written helpers.

## A tour of the toolbox
id: py_stdlib
minutes: 8
summary: The modules that replace most helpers you would write yourself, and how to find the right one.
concepts: standard library, collections, itertools, statistics, help

Python comes with about 200 modules. They need no installation, they're tested by millions of programs, and the important parts are written in C, so they're faster than what you'd write in Python. Before you write a helper that sounds general, such as counting, grouping, dates or searching a sorted list, check whether it exists.

| You want to | Look in |
|---|---|
| count, group, keep a queue | `collections` |
| combine, slice and group streams | `itertools` |
| find a place in a sorted list | `bisect` |
| take the smallest again and again | `heapq` |
| calculate exactly with decimals | `decimal`, `fractions` |
| average, median, spread | `statistics`, `math` |
| cache results, wrap functions | `functools` |
| read JSON, CSV, dates | `json`, `csv`, `datetime` |
| work with files and folders | `pathlib`, `tempfile`, `shutil` |

You already know parts of `functools`, `heapq` and `collections`. This chapter adds the rest of the everyday set, one lesson each. The prompt is the quickest place to learn a module:

```pycon
>>> import statistics
>>> statistics.median([3, 9, 4])
4
>>> [name for name in dir(statistics) if name.startswith("median")]
['median', 'median_grouped', 'median_high', 'median_low']
```

`help(statistics.median_low)` shows the documentation of one function.

```python
import math
import statistics
from collections import Counter, deque
from itertools import chain, product

page_views = ["home", "docs", "home", "login"]
assert Counter(page_views)["home"] == 2         # counting

last_two = deque(page_views, maxlen=2)          # a queue that forgets the oldest
assert list(last_two) == ["home", "login"]

assert list(chain([1, 2], [3])) == [1, 2, 3]    # one stream after the other
assert list(product("ab", [1, 2])) == [("a", 1), ("a", 2), ("b", 1), ("b", 2)]

times = [12, 15, 11, 300]
assert statistics.mean(times) == 84.5           # one outlier moves the mean
assert statistics.median(times) == 13.5         # and hardly the median
assert math.isclose(0.1 + 0.2, 0.3)             # compare floats with a tolerance
print(math.gcd(12, 18), math.prod([2, 3, 4]), sum(map(len, page_views)))
```

The program prints `6 24 17`.

There are two ways to import. `import math` keeps the name of the module visible at each use, `math.gcd`, which helps the reader. `from collections import Counter` is shorter and common for well-known names. Avoid `from math import *`: it brings in dozens of names, and nobody can tell where one comes from.

A ready-made function also has rules of its own: what it does with ties, with empty input, with values exactly on a limit. The following lessons look at those rules, because that's where the bugs are.

## Count with Counter
id: py_counter
minutes: 6
summary: Count things in one call, combine counts, and choose your own order for ties.
concepts: Counter, most_common, tie-breaking

You wrote `counts[w] = counts.get(w, 0) + 1` in chapter 3. `Counter` does it for a whole sequence:

```pycon
>>> from collections import Counter
>>> c = Counter(["GET", "PUT", "GET"])
>>> c
Counter({'GET': 2, 'PUT': 1})
>>> c["PATCH"]
0
```

A `Counter` is a dict whose values are counts, so everything you know about dicts works. The difference is that a missing key reads as 0 instead of raising a `KeyError`.

Counters can be added and subtracted. If you count each day separately, a week is a sum:

```python
from collections import Counter

monday = Counter(["GET", "PUT", "GET"])
tuesday = Counter({"GET": 1, "DELETE": 2})
week = monday + tuesday
assert week["GET"] == 3 and sum(week.values()) == 6
assert monday - tuesday == Counter({"GET": 1, "PUT": 1})   # negative counts are dropped

monday.update(["PUT", "PUT"])                   # keep counting into the same Counter
assert monday["PUT"] == 3

assert Counter("zzaab").most_common(1) == [("z", 2)]
ranked = sorted(week.items(), key=lambda pair: (-pair[1], pair[0]))
print(ranked, Counter("zzaab").most_common(2))
```

The program prints `[('GET', 3), ('DELETE', 2), ('PUT', 1)] [('z', 2), ('a', 2)]`.

`most_common(k)` returns the `k` largest counts. Look at the tie: `z` and `a` both occur twice, and `z` is listed first, because it **appeared first** in the text. The order of equal counts depends on the input.

That's fine for a quick look, but not for a report that should be the same every time, and not if somebody asks for "ties alphabetically". Then sort the items yourself with the key from chapter 3, `(-count, name)`, and cut the list after `k`. Cutting first and sorting afterwards is wrong: on a tie at the edge, the wrong word may already have been cut off.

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
minutes: 9
summary: Halve a sorted list until you find the place, and decide on which side a value at the limit belongs.
concepts: binary search, bisect_left, bisect_right, accumulate

How do you find a name in a printed phone book? You open it in the middle, see whether the name comes before or after, and forget the other half. After 20 such steps you've searched a million entries. That's **binary search**, and it works only because the book is sorted.

The `bisect` module does this. It doesn't answer "is it in there?" but the more useful question "**where would it go?**"

```pycon
>>> from bisect import bisect_left, bisect_right
>>> limits = [50, 70, 90]
>>> bisect_left(limits, 60)
1
>>> bisect_left(limits, 95)
3
```

60 would go to position 1, between 50 and 70. The result runs from 0 to `len(limits)`, one more possibility than there are items. In other words, it's the number of the **gap**:

```text
      50      70      90
  0   │   1   │   2   │   3
```

The two functions differ only when the value is exactly in the list. Is 70 to the left of the line or to the right? `bisect_left` puts it on the left and `bisect_right` on the right:

```pycon
>>> bisect_left(limits, 70), bisect_right(limits, 70)
(1, 2)
```

There's a second way to read the results: `bisect_left(xs, v)` is the number of items **less than** `v`, and `bisect_right(xs, v)` the number **less than or equal to** `v`.

```python
from bisect import bisect_left, bisect_right
from itertools import accumulate

LIMITS = [50, 70, 90]
GRADES = ["fail", "pass", "merit", "top"]       # one more grade than limits


def grade(score):
    return GRADES[bisect_right(LIMITS, score)]  # 70 points already earn a merit


assert [grade(s) for s in (0, 49, 50, 69, 70, 100)] == ["fail", "fail", "pass", "pass", "merit", "top"]

xs = [10, 20, 20, 20, 30]
assert bisect_left(xs, 20) == 1                 # one item is smaller
assert bisect_right(xs, 20) == 4                # four are smaller or equal
assert bisect_right(xs, 20) - bisect_left(xs, 20) == xs.count(20) == 3

per_grade = [0] * len(GRADES)
for s in [49, 50, 88, 95, 71]:
    per_grade[bisect_right(LIMITS, s)] += 1
print(per_grade, list(accumulate(per_grade)))
```

The program prints `[1, 1, 2, 1] [1, 2, 4, 5]`.

`accumulate` produces running totals. From "how many in each bucket" it makes "how many up to and including this bucket".

If you're unsure which of the two functions you need, don't guess. Take a value that equals a limit, decide what the right answer is, and try it.

`bisect` trusts you that the list is sorted. If it isn't, you get a wrong number and no error.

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
minutes: 7
summary: Walk through groups of neighbors with the same key, and compare each item with the next.
concepts: groupby, pairwise, sorting

In chapter 3 you grouped with a dict. There's another way: sort the rows by the key, and the members of a group end up next to each other. Then walk along, and whenever the key changes, a new group begins. You need this when the order inside a group matters, as with events in time.

`itertools.groupby` does the walking. It gives you pairs: the key, and an iterator over the group.

```pycon
>>> from itertools import groupby
>>> rows = [("a", 3), ("a", 9), ("b", 5)]
>>> for key, group in groupby(rows, key=lambda r: r[0]):
...     print(key, list(group))
a [('a', 3), ('a', 9)]
b [('b', 5)]
```

It only looks at **neighbors**. If the rows aren't sorted, the same key starts a new group each time it comes up:

```pycon
>>> [k for k, _ in groupby("aabca")]
['a', 'b', 'c', 'a']
```

Within a group, the question is often about the step from one item to the next. `pairwise` gives you those pairs: `pairwise([1, 4, 9])` yields `(1, 4)` and `(4, 9)`.

```python
from itertools import groupby, pairwise

readings = [("b", 5), ("a", 3), ("a", 9), ("a", 4)]   # (device, temperature), in time order

largest_jump = {}
by_device = sorted(readings, key=lambda r: r[0])      # stable: the time order stays
for device, rows in groupby(by_device, key=lambda r: r[0]):
    values = [temperature for _, temperature in rows]
    jumps = [abs(b - a) for a, b in pairwise(values)]
    largest_jump[device] = max(jumps, default=0)      # one reading: no jumps


def runs(values):
    """[1, 2, 3, 7, 8] -> [[1, 2, 3], [7, 8]]: cut wherever the step isn't 1."""
    out = []
    for v in values:
        if out and v == out[-1][-1] + 1:
            out[-1].append(v)                         # continue the last run
        else:
            out.append([v])                           # start a new one
    return out


assert runs([]) == []
print(largest_jump, runs([1, 2, 3, 7, 8]))
```

The program prints `{'a': 6, 'b': 0} [[1, 2, 3], [7, 8]]`.

Read a group before you go to the next one, as the list comprehension does here. All groups share one underlying iterator, so once the loop moves on, an unread group is empty.

`runs` shows what `groupby` can't do: start a new group because of the **distance to the previous item**. The pattern is always the same. Look at the last item of the last group, and either extend that group or open a new one. The `out and` protects the first pass, when there is no last group.

`max` of nothing raises a `ValueError`. `default=0` says what the answer should be instead.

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
minutes: 9
summary: Read amounts exactly with Decimal, calculate in whole units, and hand out what rounding leaves over.
concepts: Decimal, divmod, rounding, money

Chapter 1 showed that a float can't hold 0.1 exactly. With money this becomes visible quickly:

```pycon
>>> 19.99 * 100
1998.9999999999998
>>> int(19.99 * 100)
1998
```

A cent has disappeared. `Decimal` stores decimal digits, so what you write is what you get. Build it from a **string**. From a float, it would copy the error faithfully.

```pycon
>>> from decimal import Decimal
>>> int(Decimal("19.99") * 100)
1999
>>> Decimal("0.1") * 3 == Decimal("0.3")
True
```

But exact numbers don't solve everything. Split 10 euros between three people: 3.33 each makes 9.99, and 3.34 each makes 10.02. No rounding rule gives three equal shares that add up. Somebody has to get the extra cent, and the only question is who.

The usual method is called **largest remainder**. Work in whole cents. Give everyone their share rounded down. That never hands out too much, and at most a few cents remain. Then give these, one each, to those who lost the most by rounding down.

`divmod(a, b)` returns the quotient and the remainder together, both exact. Here are 10 seats in a council, shared by votes:

```text
votes   10 * votes / 13      whole   remainder
6       60 / 13 = 4.61…      4       8
5       50 / 13 = 3.84…      3       11   ← lost most
2       20 / 13 = 1.53…      1       7
                     sum     8, so 2 seats are left
```

```python
from decimal import Decimal


def round_down(total, votes):
    whole, rest = [], []
    for v in votes:
        q, r = divmod(total * v, sum(votes))    # multiply first, divide last
        whole.append(q)
        rest.append(r)
    return whole, rest, total - sum(whole)


whole, rest, left = round_down(10, [6, 5, 2])
assert whole == [4, 3, 1] and rest == [8, 11, 7] and left == 2

order = sorted(range(3), key=lambda i: (-rest[i], i))   # positions, largest remainder first
assert order == [1, 0, 2]

cents = 5
assert f"{cents // 100}.{cents % 100:02d}" == "0.05"    # 02d: two digits, filled with zeros
print(whole, left, order, Decimal("0.10") + Decimal("0.20"))
```

The program prints `[4, 3, 1] 2 [1, 0, 2] 0.30`.

"Multiply first, divide last" is a general rule for calculating with integers. `total // sum(votes) * v` would round too early and lose much more.

Compare the remainders as integers, as shown here. Fractions like 0.615 would bring the floats back in, and with them wrong ties.

Sorting the *positions* instead of the values is a useful trick: afterwards you know who gets the extra seats, and you can still put the results back in the original order.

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
minutes: 7
summary: Describe slow requests better than an average can, and round up without floats.
concepts: percentiles, median, ceiling division

A service answers 99 requests in 10 ms and one in 5 seconds. The average is 60 ms, a time that not a single request took. It hides both facts that matter: most requests are fast, and some are terrible.

**Percentiles** describe this better. Sort the times. The 50th percentile, the median, is the value in the middle: half of the requests were at most that slow. The 95th percentile is the value that 95 % of the requests didn't exceed. Operations teams watch p95 and p99, because that's what the unlucky users see.

To find a percentile, calculate a position in the sorted list, the **rank**: `p` percent of `n`, rounded **up**, counted from 1. With 5 values, the median has rank ⌈50 · 5 / 100⌉ = ⌈2.5⌉ = 3.

Rounding up through a float goes wrong now and then:

```pycon
>>> import math
>>> 0.07 * 100
7.000000000000001
>>> math.ceil(0.07 * 100)
8
```

`//` rounds integers down, exactly. To round up, add almost one whole divisor first. If anything was left over, that pushes the result to the next number:

```pycon
>>> (10 + 5 - 1) // 5
2
>>> (11 + 5 - 1) // 5
3
```

```python
import statistics


def ceil_div(a, b):
    return (a + b - 1) // b


def median_low(values):
    ordered = sorted(values)
    rank = ceil_div(len(ordered), 2)            # counted from 1
    return ordered[rank - 1]                    # positions count from 0


assert ceil_div(10, 5) == 2 and ceil_div(11, 5) == 3 and ceil_div(0, 5) == 0
assert median_low([40, 10, 30]) == 30
assert median_low([40, 10, 30, 20]) == statistics.median_low([40, 10, 30, 20]) == 20

times = [10] * 99 + [5000]
print(statistics.mean(times), statistics.median(times), max(times))
```

The program prints `59.9 10.0 5000`.

Two off-by-one errors are waiting here: rounding up, and the step from ranks (from 1) to positions (from 0). Check with tiny inputs that you can count on your fingers: one value, two values, `p = 100`.

There are several definitions of a percentile, and some libraries interpolate between two neighbors. The one used here is called **nearest rank** and always returns a value that really occurred.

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

# 10 · Data structures and algorithms
Professional: Choose a structure by the operation you repeat, and see how each algorithm follows from it.

## Pick the structure by its cheap operation
id: py_structures
minutes: 9
summary: Every container makes some operations cheap and others expensive. Write down what you repeat, then choose.
concepts: complexity, deque, heapq, OrderedDict, choosing structures

An algorithm is often slow for a simple reason: it asks a container for something the container is bad at, and does so in a loop. Change the container and the same algorithm becomes fast. So before you write the loop, note **which operation runs most often**, and look for the structure where it's cheap.

| You repeat | Use | Cost each |
|---|---|---|
| Is it in there? What's its value? | `set`, `dict` | O(1) |
| Add and remove at the ends | `deque` | O(1) |
| Take the smallest, add new ones | `heapq` | O(log n) |
| How many are below x? What's next to x? | sorted list + `bisect` | O(log n) |
| Which was used least recently? | `OrderedDict` | O(1) |

As an example, take people waiting in a line: they join at the back and are served at the front. A list can do both, and `pop(0)` reads well. But a list has to move everybody one place forward each time.

```python
import time
from collections import deque


def serve_all(line, take_first):
    start = time.perf_counter()
    served = 0
    while line:
        take_first(line)
        served += 1
    return served, time.perf_counter() - start


n = 100_000
served_a, slow = serve_all(list(range(n)), lambda line: line.pop(0))
served_b, fast = serve_all(deque(range(n)), lambda line: line.popleft())
assert served_a == served_b == n
print(slow > 5 * fast)
```

The program prints `True`.

Print `slow` and `fast` yourself, then double `n`. The deque takes about twice as long and the list about four times as long. That's the signature of a quadratic loop from chapter 3.

Nothing is free, though. A deque is fast at its ends, but `q[len(q) // 2]` has to walk to the middle. A heap knows the smallest item, but not whether 17 is in it. A sorted list answers range questions and is slow to insert into. If you need two abilities, keep two structures side by side and update both, as you did with a set and a list in "Remember what you have seen".

This chapter goes through the structures one at a time. In each lab, the straightforward solution gives correct results and is too slow.

## Graphs and breadth-first search
id: py_bfs
minutes: 10
summary: Store who is connected to whom, and explore a network in rings around the start.
concepts: graphs, adjacency lists, BFS, queue

Train stations and lines, web pages and links, people and friendships: all of these are **graphs**, things (*nodes*) with connections between them (*edges*). In Python, a dict from each node to its neighbors is all you need:

```text
A ── B ── D
│         │
└─── C ───┴── E
```

```pycon
>>> graph = {"A": ["B", "C"], "B": ["A", "D"], "C": ["A", "D", "E"],
...          "D": ["B", "C", "E"], "E": ["C", "D"]}
>>> graph["C"]
['A', 'D', 'E']
```

How many steps is it from A to every other node? Think of dropping a stone into water at A. The first ring reaches B and C, the direct neighbors. The next ring reaches everything next to those that isn't wet yet: D and E.

**Breadth-first search** (BFS) does this with a queue. Take a node from the front, look at its neighbors, and put the new ones at the back. All nodes at distance 1 are in the queue before the first one at distance 2, so the rings come out in the right order.

```python
from collections import deque


def distances(graph, start):
    dist = {start: 0}                           # also remembers who was reached
    queue = deque([start])
    while queue:
        node = queue.popleft()
        for neighbor in graph[node]:
            if neighbor not in dist:            # reached for the first time
                dist[neighbor] = dist[node] + 1
                queue.append(neighbor)
    return dist


graph = {"A": ["B", "C"], "B": ["A", "D"], "C": ["A", "D", "E"],
         "D": ["B", "C", "E"], "E": ["C", "D"], "X": []}
dist = distances(graph, "A")
assert "X" not in dist                          # not connected to A


def from_edges(edges):
    graph = {}
    for a, b in edges:
        graph.setdefault(a, []).append(b)
        graph.setdefault(b, []).append(a)       # leave this out for one-way connections
    return graph


assert distances(from_edges([(1, 2), (2, 3)]), 3) == {3: 0, 2: 1, 1: 2}
print(dist)
```

The program prints `{'A': 0, 'B': 1, 'C': 1, 'D': 2, 'E': 2}`.

The check `neighbor not in dist` does two things. It stops the search from going around in circles forever, and it keeps the first distance found, which is the shortest.

Each node enters the queue once, and each edge is looked at once from either side. The cost is O(nodes + edges), which is as good as it gets, since you have to look at everything once.

BFS counts steps. If the connections have different lengths, the way with the fewest steps may not be the shortest. A later lesson in this chapter replaces the queue with a heap to handle that.

## A stack of open questions
id: py_monotonic
minutes: 9
summary: Drop values that can never matter again, and what's left is already in order.
concepts: monotonic stack, deque, amortized cost

For each day, how many days do you have to wait for a warmer one? Checking all later days for each day is quadratic. Look at it from the other side: go through the days once and keep a list of those **still waiting for an answer**.

When a new day comes, it answers all waiting days that were colder. They leave the list. The others keep waiting, and the new day joins them.

```text
day  temp   waiting before    answered       waiting after
0    20     -                 -              20
1    18     20                -              20 18
2    17     20 18             -              20 18 17
3    21     20 18 17          17, 18, 20     21
4    19     21                -              21 19
```

Look at the column on the right. The temperatures in it always **fall** from left to right. That's no accident: a colder day before a warmer one would have been answered and removed. So the coldest waiting day is always at the end, and you can stop checking at the first one that isn't colder.

```python
def days_until_warmer(temps):
    wait = [0] * len(temps)                     # 0: no warmer day came
    waiting = []                                # positions, not temperatures
    for today, t in enumerate(temps):
        while waiting and temps[waiting[-1]] < t:
            day = waiting.pop()
            wait[day] = today - day
        waiting.append(today)
    return wait


assert days_until_warmer([]) == []
assert days_until_warmer([3, 3]) == [0, 0]      # equal isn't warmer
assert days_until_warmer([1, 2, 3]) == [1, 1, 0]
print(days_until_warmer([20, 18, 17, 21, 19]))
```

The program prints `[3, 2, 1, 0, 0]`.

A `while` inside a `for` looks quadratic, but it isn't. Each day is added once and removed at most once, so all passes of the inner loop together are at most `n`. It's the same argument as for the sliding window in chapter 5.

Storing positions instead of temperatures lets you calculate how far away a day is. The temperature is still available as `temps[i]`.

The next lab asks for the maximum of a sliding window, and the same idea works. Suppose a new value arrives that is larger than some older ones in the window. Can those older ones ever be the maximum again? They'll leave the window before it does. So drop them. What remains is falling, and the maximum is at the front. One thing is new: values also leave at the front, when they get too old. Which structure removes from both ends?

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
    # Processor time, not wall time: a busy machine must not fail a correct solution.
    def stop(*_):
        raise TimeoutError(f"still running after {seconds} s of processor time: look for a better algorithm")
    try:
        old = signal.signal(signal.SIGPROF, stop)
    except (ValueError, AttributeError):  # not the main thread, or no SIGPROF
        return fn()
    signal.setitimer(signal.ITIMER_PROF, seconds)
    try:
        return fn()
    finally:
        signal.setitimer(signal.ITIMER_PROF, 0)
        signal.signal(signal.SIGPROF, old)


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

## Many questions about the same data
id: py_sorted_queries
minutes: 7
summary: Sort once, then answer each question with binary search.
concepts: preprocessing, sorting, bisect, range queries

One question about a list: go through the list. A hundred thousand questions about the same list: prepare the data first, so that each answer becomes cheap. Paying once to save many times is called preprocessing, and sorting is the most common form of it.

"How many prices are below 20?" In a sorted list, all of them are at the beginning, and `bisect_left` returns exactly that number. A question about a range becomes the difference of two such numbers:

```text
prices   5   12   12   19   30
         0   1    2    3    4         how many in [12, 20)?
             └─────────┘
bisect_left(20) - bisect_left(12)  =  4 - 1  =  3
```

```python
from bisect import bisect_left

prices = sorted([19, 5, 12, 12, 30])            # once, before all questions


def count_below(limit):
    return bisect_left(prices, limit)


def nearest(target):
    i = bisect_left(prices, target)             # prices[i] is the first one >= target
    candidates = prices[max(0, i - 1):i + 1]    # so the nearest is this one or the one before
    return min(candidates, key=lambda p: abs(p - target))


assert count_below(20) - count_below(12) == 3
assert count_below(12) == 1 and count_below(100) == 5
assert nearest(14) == 12 and nearest(18) == 19
assert nearest(1) == 5 and nearest(99) == 30    # beyond both ends
print(count_below(20), nearest(14))
```

The program prints `4 12`.

Compare the costs with 200 000 prices and 200 000 questions. Scanning takes 200 000 × 200 000 = 40 billion steps. Sorting takes about 3.5 million and the questions about 18 steps each, some 7 million altogether.

Half-open ranges `[lo, hi)` keep the arithmetic simple. Both ends use the same function, and neighboring ranges such as `[0, 10)` and `[10, 20)` cover everything without counting anything twice.

`max(0, i - 1)` is needed because of the negative positions. For `i == 0`, the slice `prices[-1:1]` would start at the end of the list.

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
    # Processor time, not wall time: a busy machine must not fail a correct solution.
    def stop(*_):
        raise TimeoutError(f"still running after {seconds} s of processor time: look for a better algorithm")
    try:
        old = signal.signal(signal.SIGPROF, stop)
    except (ValueError, AttributeError):  # not the main thread, or no SIGPROF
        return fn()
    signal.setitimer(signal.ITIMER_PROF, seconds)
    try:
        return fn()
    finally:
        signal.setitimer(signal.ITIMER_PROF, 0)
        signal.signal(signal.SIGPROF, old)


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
minutes: 7
summary: Keep keys in the order they were used, and drop the one that was unused for longest.
concepts: OrderedDict, LRU, eviction, linked list

A cache with limited space has to throw something away when it's full. A good guess is that things used recently will be needed again soon. So drop the entry whose last use is **longest ago**. This rule is called LRU, least recently used.

You need two abilities: find an entry by key, and know the order of use. A dict finds entries and remembers the order in which keys were *added*. What's missing is moving a key to the end when it's used. `OrderedDict` can do that:

```pycon
>>> from collections import OrderedDict
>>> d = OrderedDict([("a", 1), ("b", 2), ("c", 3)])
>>> d.move_to_end("a")
>>> list(d)
['b', 'c', 'a']
>>> d.popitem(last=False)
('b', 2)
```

The front is the oldest and the end is the newest. `popitem(last=False)` removes from the front.

Both operations take the same short time in a dict of any size, because the entries are also **linked** to each other, each one knowing its neighbors. To move an entry, only the neighbors have to be told:

```text
before    a ⇄ b ⇄ c
move a        b ⇄ c ⇄ a
```

```python
from collections import OrderedDict


class RecentFiles:
    def __init__(self, keep):
        self.keep = keep
        self.opened = OrderedDict()             # name -> how often, oldest use first

    def open(self, name):
        self.opened[name] = self.opened.get(name, 0) + 1
        self.opened.move_to_end(name)           # assigning alone keeps the old place
        if len(self.opened) > self.keep:
            self.opened.popitem(last=False)


recent = RecentFiles(keep=3)
for name in ["a", "b", "c", "a", "d"]:
    recent.open(name)
print(dict(recent.opened))
```

The program prints `{'c': 1, 'a': 2, 'd': 1}`.

When `d` was opened, `b` had to go, although `a` was added earlier. `a` had been used again in the meantime.

The common mistake is to forget one kind of use. Reading an entry is a use, and so is overwriting it. Both have to move the key to the end.

Don't try to do this with timestamps and `min(...)`. It gives the same results, but it searches through all entries for each eviction.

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
    # Processor time, not wall time: a busy machine must not fail a correct solution.
    def stop(*_):
        raise TimeoutError(f"still running after {seconds} s of processor time: look for a better algorithm")
    try:
        old = signal.signal(signal.SIGPROF, stop)
    except (ValueError, AttributeError):  # not the main thread, or no SIGPROF
        return fn()
    signal.setitimer(signal.ITIMER_PROF, seconds)
    try:
        return fn()
    finally:
        signal.setitimer(signal.ITIMER_PROF, 0)
        signal.signal(signal.SIGPROF, old)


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
minutes: 9
summary: Keep the best k values of a stream, then split a stream into a small and a large half.
concepts: heapq, streaming, top k, median

Values keep coming, and after each one you want to know the third-largest so far. Sorting everything again each time is wasteful, because you never need most of the values: anything smaller than the current third-largest is out of the race.

So keep only three. When a new value comes, compare it with the **smallest of your three**. If it's larger, it takes that place. "Give me the smallest" is what a heap does, so to track the *largest* values you use a *min*-heap. That sounds the wrong way round until you see that you always need the weakest member of the club, the one that would have to leave.

```python
import heapq


def kth_largest_so_far(values, k):
    club = []                                   # the k largest, weakest on top
    out = []
    for v in values:
        if len(club) < k:
            heapq.heappush(club, v)
        elif v > club[0]:
            heapq.heapreplace(club, v)          # remove the top and add v, in one step
        out.append(club[0] if len(club) == k else None)
    return out


assert kth_largest_so_far([4, 9, 1, 7], 2) == [None, 4, 4, 7]
assert kth_largest_so_far([5], 2) == [None]

low = []                                        # largest on top, by negating
for v in [5, 1, 8]:
    heapq.heappush(low, -v)
largest = -low[0]
moved = -heapq.heappushpop(low, -6)             # add 6, then take out the largest
print(largest, moved, sorted(-x for x in low))
```

The program prints `8 8 [1, 5, 6]`.

Now the harder question: the **median** of everything so far. The median is in the middle, and a heap only knows one end. Use two of them, and let the ends meet in the middle:

```text
values so far, sorted:      1   3   5  │  8   9  15

low, the smaller half:      largest on top   →  5
high, the larger half:      smallest on top  →  8
```

Every value in `low` is at most as large as every value in `high`, and the two have nearly the same size. Then the middle of the data is on top of one of them.

A new value could break either rule, so each step repairs both. First let the value pass through one heap into the other (push it here, take the top out, push that there). This keeps the halves separated. Then, if one heap has become too big, move its top across. That's a handful of heap operations per value, O(log n), instead of sorting again.

For the lab, decide first which heap may hold one more when the number of values is odd. The definition of the lower median tells you.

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
    # Processor time, not wall time: a busy machine must not fail a correct solution.
    def stop(*_):
        raise TimeoutError(f"still running after {seconds} s of processor time: look for a better algorithm")
    try:
        old = signal.signal(signal.SIGPROF, stop)
    except (ValueError, AttributeError):  # not the main thread, or no SIGPROF
        return fn()
    signal.setitimer(signal.ITIMER_PROF, seconds)
    try:
        return fn()
    finally:
        signal.setitimer(signal.ITIMER_PROF, 0)
        signal.signal(signal.SIGPROF, old)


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
minutes: 11
summary: Always continue from the cheapest place reached so far. Its cost is final.
concepts: Dijkstra, heapq, weighted graphs, stale entries

BFS finds the way with the fewest steps. If the connections have different costs, a detour with more steps can be cheaper:

```text
A ──9── B ──1── D        A → B → D costs 10
│       │                A → C → B → D costs 2 + 3 + 1 = 6
2       3
└── C ──┘
```

**Dijkstra's algorithm** changes one thing about BFS. Instead of the node that was found first, it always takes the one that is **cheapest to reach**. That's a job for a heap.

Why does that work? Suppose the cheapest open node is B, at cost 5. Could there be a still cheaper way to B, through another open node? That node already costs at least 5, and going on from there only adds to it. So 5 is final. The argument needs every cost to be zero or more. With negative costs it fails.

```text
take       heap afterwards            known costs
A 0        C 2, B 9                   A 0  B 9  C 2
C 2        B 5, B 9                   B 5  ← improved
B 5        D 6, B 9                   D 6
D 6        B 9                        done
```

B is in the heap twice. When a cheaper way to B turned up, the old entry should have been lowered, but `heapq` can't change entries inside the heap. So you add a second one and leave the old one there. It comes out later, and by then B is known at a lower cost. Such an entry is **stale**: recognize it and skip it.

```python
import heapq


def cheapest(graph, start, goal):
    cost = {start: 0}
    came_from = {}
    heap = [(0, start)]
    while heap:
        c, node = heapq.heappop(heap)
        if c > cost[node]:
            continue                            # stale: we know a cheaper way by now
        if node == goal:
            break
        for neighbor, step in graph[node].items():
            new = c + step
            if neighbor not in cost or new < cost[neighbor]:
                cost[neighbor] = new
                came_from[neighbor] = node
                heapq.heappush(heap, (new, neighbor))
    if goal not in cost:
        return None
    path = [goal]
    while path[-1] != start:                    # walk back to the start
        path.append(came_from[path[-1]])
    return cost[goal], path[::-1]


graph = {"A": {"B": 9, "C": 2}, "C": {"B": 3}, "B": {"D": 1}, "D": {}}
assert cheapest(graph, "D", "A") is None        # one-way connections
assert cheapest(graph, "A", "A") == (0, ["A"])
print(cheapest(graph, "A", "D"))
```

The program prints `(6, ['A', 'C', 'B', 'D'])`.

A node's cost is final when it comes **out of** the heap, not when it goes in. If you stop as soon as you first *see* the goal, you may return the 9 and miss the 5.

Without the `continue` for stale entries the result is still right, but every old entry looks at all its neighbors again, and on a large graph that can take very long.

`came_from` remembers the last step of the best way to each node. Following it backwards gives the path. If you need only the cost, leave it out.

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
    # Processor time, not wall time: a busy machine must not fail a correct solution.
    def stop(*_):
        raise TimeoutError(f"still running after {seconds} s of processor time: look for a better algorithm")
    try:
        old = signal.signal(signal.SIGPROF, stop)
    except (ValueError, AttributeError):  # not the main thread, or no SIGPROF
        return fn()
    signal.setitimer(signal.ITIMER_PROF, seconds)
    try:
        return fn()
    finally:
        signal.setitimer(signal.ITIMER_PROF, 0)
        signal.signal(signal.SIGPROF, old)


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
minutes: 12
summary: Solve small versions of a problem once, store the answers and build the big one from them.
concepts: dynamic programming, recursion, memoization, tables

How many characters do `"deploy"` and `"display"` have in common, if the order has to stay the same? (The answer is 4: `d`, `p`, `l`, `y`.) Trying all selections is hopeless. Look at the **last** characters instead.

- If they're equal, as the two `y` here, use them. What remains is the same question about the words without their last character.
- If they differ, at least one of them isn't used. Drop the last character of one word or of the other, and take the better result.

Either way the problem turns into smaller problems of the same kind, until one word is empty and the answer is 0. As a recursive function, this is only a few lines:

```pycon
>>> def common(a, b):
...     if not a or not b:
...         return 0
...     if a[-1] == b[-1]:
...         return common(a[:-1], b[:-1]) + 1
...     return max(common(a[:-1], b), common(a, b[:-1]))
>>> common("deploy", "display")
4
```

It's correct, and it takes forever on words with 30 letters. The two calls in the last line lead to the same smaller questions again and again. But how many *different* questions are there? Each one is about the first `i` letters of one word and the first `j` of the other. For 6 and 7 letters that's 7 × 8 = 56.

So answer each question once and store it. Go from small to large, so that everything you need is already there. This is **dynamic programming**. As a table, for `"deploy"` (rows) and `"display"` (columns):

```text
         d  i  s  p  l  a  y
      0  0  0  0  0  0  0  0
   d  0  1  1  1  1  1  1  1
   e  0  1  1  1  1  1  1  1
   p  0  1  1  1  2  2  2  2
   l  0  1  1  1  2  3  3  3
   o  0  1  1  1  2  3  3  3
   y  0  1  1  1  2  3  3  4
```

On a match, a cell is the one diagonally above plus 1. Otherwise it's the larger of the cell above and the cell to the left. The answer is at the bottom right.

```python
def common(a, b):
    above = [0] * (len(b) + 1)                  # the first row: a is empty
    for x in a:
        row = [0]                               # the first column: b is empty
        for j, y in enumerate(b, 1):
            if x == y:
                row.append(above[j - 1] + 1)
            else:
                row.append(max(above[j], row[j - 1]))
        above = row                             # this row is the one above the next
    return above[-1]


assert common("", "abc") == 0 and common("abc", "abc") == 3
assert common("ab" * 400, "ba" * 400) == 799    # 640 000 cells, well under a second
print(common("deploy", "display"))
```

The program prints `4`.

Only the previous row is needed, so the program doesn't store the whole table.

For any problem of this kind, answer three questions before you write code. **What does one cell mean**, in a full sentence? **How does it follow** from smaller cells? **What are the first row and column?** The last one is where edit distance differs from this example: how many changes does it take to turn a word of `j` letters into an empty one?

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
    # Processor time, not wall time: a busy machine must not fail a correct solution.
    def stop(*_):
        raise TimeoutError(f"still running after {seconds} s of processor time: is the same pair of prefixes solved many times?")
    try:
        old = signal.signal(signal.SIGPROF, stop)
    except (ValueError, AttributeError):
        return fn()
    signal.setitimer(signal.ITIMER_PROF, seconds)
    try:
        return fn()
    finally:
        signal.setitimer(signal.ITIMER_PROF, 0)
        signal.signal(signal.SIGPROF, old)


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

# 11 · Text and data formats
Professional: Strings, regular expressions, CSV, JSON and dates. Parse strictly and decide what a bad record does.

## From text to data and back
id: py_parsing
minutes: 9
summary: Files and networks carry text. Read it with the module for its format, and convert it at the edge of your program.
concepts: json, csv, parsing, serialization, encoding

Inside your program there are numbers, lists and dates. A file or a network connection carries only text. Turning text into values is called **parsing**, and the way back is called serializing. For the common formats, the standard library does both.

**JSON** describes nested data. Its objects, arrays, strings and numbers become dicts, lists, strings and numbers:

```pycon
>>> import json
>>> config = json.loads('{"name": "api", "ports": [80, 443], "debug": false}')
>>> config["ports"][1]
443
>>> json.dumps({"ok": True, "user": None})
'{"ok": true, "user": null}'
```

**CSV** describes a table with one record per line. It looks as if `split(",")` were enough:

```pycon
>>> '2,"Lee, Ann",Berlin'.split(",")
['2', '"Lee', ' Ann"', 'Berlin']
```

A name contained a comma, so it was put in quotes, and `split` knows nothing about quotes. This is typical: every format has rules for the awkward cases, and somebody has already implemented them. Use that, and write your own parser only for a format that has no library.

```python
import csv
import io
import json

table = 'id,name,score\n2,"Lee, Ann",7\n3,Bo,\n'
rows = list(csv.DictReader(io.StringIO(table)))   # StringIO makes a string behave like a file
assert rows[0] == {"id": "2", "name": "Lee, Ann", "score": "7"}

people = []
for row in rows:
    score = int(row["score"]) if row["score"] else None   # CSV knows only strings
    people.append({"id": int(row["id"]), "name": row["name"], "score": score})
assert people[1]["score"] is None

text = json.dumps(people, sort_keys=True)
assert json.loads(text) == people               # there and back again

try:
    json.loads('{"id": 2,}')                    # a trailing comma isn't allowed in JSON
except json.JSONDecodeError as e:
    problem = e.lineno, e.colno
print(people[0], problem[0])
```

The program prints `{'id': 2, 'name': 'Lee, Ann', 'score': 7} 1`.

`X if condition else Y` is an `if` in the form of an expression: it has the value `X` or `Y`.

Convert **at the edge**. As soon as data comes in, turn strings into numbers, empty fields into `None` and names of states into enums, and reject what doesn't fit. The rest of the program then works with proper values. If the string `"7"` travels on, it will cause trouble far away, where `"7" > "10"` turns out to be true.

When you open real files, say which encoding they use: `open(path, encoding="utf-8")`. Without it, the result can depend on the computer. For CSV files also pass `newline=""`, as the `csv` module handles line ends itself.

## Validate one row at a time
id: py_validate
minutes: 7
summary: Check the structure, convert, then check the limits. A bad row must not stop the good ones.
concepts: validation, exceptions, continue

Real input contains mistakes. Before you write the code, decide what a bad row should do: stop everything, be skipped, or be reported. For a file typed by people, the usual answer is to skip it and say which line it was.

A row can be wrong in three ways, and the order of the checks matters, because each one relies on the one before:

1. **Structure.** Does it have the right number of parts? Only then can you name them.
2. **Conversion.** Is the text a number at all? Only then can you compare it.
3. **Limits.** Is the number in the allowed range?

```python
def parse_ages(rows):
    ages, bad_lines = {}, []
    for number, row in enumerate(rows, 1):
        parts = row.split("=")
        if len(parts) != 2:                     # 1. structure
            bad_lines.append(number)
            continue
        name = parts[0].strip()
        try:
            age = int(parts[1])                 # 2. conversion
        except ValueError:
            bad_lines.append(number)
            continue
        if name == "" or not 0 <= age < 150:    # 3. limits
            bad_lines.append(number)
            continue
        ages[name] = age                        # only a good row gets this far
    return ages, bad_lines


rows = ["ann=31", "bob", "cy=x", "=4", "di = 200", "ed= 9", "a=b=c"]
print(parse_ages(rows))
```

The program prints `({'ann': 31, 'ed': 9}, [2, 3, 4, 5, 7])`.

`continue` ends the current pass, so a rejected row leaves the loop body immediately. The code for good rows stays at the left margin instead of moving deeper with every check.

Look at where the `try` is. It's **inside** the loop and contains **one** line. Around the whole loop, the first bad row would end everything. Around the whole body, it would also catch a `ValueError` from a bug in your own code, and you'd be told that the input is bad.

Know what your converter accepts. `int` is generous:

```pycon
>>> int(" +07 "), int("1_000")
(7, 1000)
```

Whether that's welcome depends on the format. If the specification says "digits only", check that yourself before you call `int`.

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
minutes: 10
summary: Handle one level yourself and let the same function handle what's inside.
concepts: recursion, base case, nested data, trees

JSON can be nested: a dict in a list in a dict, to any depth. A loop handles one level and two loops handle two. How many loops do you write if you don't know the depth?

None. You write a function that handles **one** level and calls **itself** for everything inside. That's recursion, and it works because each part of the data is again data of the same kind, only smaller.

Start with something small. The sum of a nested list is the sum over its items, where an item that is itself a list is replaced by *its* sum:

```pycon
>>> def total(x):
...     if isinstance(x, int):
...         return x
...     return sum(total(item) for item in x)
>>> total([1, [2, 3], [[4]]])
10
```

Follow the calls:

```text
total([1, [2, 3], [[4]]])
├─ total(1)            1
├─ total([2, 3])       2 + 3 = 5
└─ total([[4]])
   └─ total([4])
      └─ total(4)      4
```

Every recursive function needs two things. A **base case** that answers directly, here a number. And a step that calls itself with something **smaller**, so that the base case is reached.

When you write one, don't try to follow all levels in your head. Assume that the function already works for the smaller parts, and ask only how to combine their results.

```python
import json


def redact(value, secret):
    """Replace the values of secret keys, at any depth."""
    if isinstance(value, dict):
        out = {}
        for key, inner in value.items():
            out[key] = "***" if key in secret else redact(inner, secret)
        return out
    if isinstance(value, list):
        return [redact(inner, secret) for inner in value]
    return value                                # base case: text, number, True, None


def find(value, wanted, path=()):
    """All paths that lead to the key `wanted`."""
    found = []
    if isinstance(value, dict):
        for key, inner in value.items():
            if key == wanted:
                found.append(path + (key,))
            found += find(inner, wanted, path + (key,))   # one step deeper, a longer path
    return found


doc = json.loads('{"db": {"password": "x", "hosts": ["a"]}, "ok": true}')
assert find(doc, "password") == [("db", "password")]
print(json.dumps(redact(doc, {"password"})))
```

The program prints `{"db": {"password": "***", "hosts": ["a"]}, "ok": true}`.

The cases of the function follow the cases of the data: a dict, a list, or something without parts. If you know what the data can look like, you know the structure of the code.

`find` shows how to know **where** you are. The path travels down as an argument, and every level adds its own key. `path + (key,)` makes a new tuple, so neighboring branches don't disturb each other.

Each call that hasn't finished takes some memory, and Python stops at about 1000 nested calls with a `RecursionError`. Configuration files never come close. For a chain with a million links, use a loop.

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
minutes: 9
summary: A clock reading isn't a moment until you know where the clock is.
concepts: datetime, timezone, UTC, ISO 8601, timedelta

"The server failed at 9:30." In Berlin or in New York? A clock reading alone doesn't fix a moment. You also need the distance to a common reference, **UTC**. In the usual notation, ISO 8601, the distance is written at the end: `2026-03-08T01:30:00-08:00` is a clock that is 8 hours behind UTC.

Python has one type for both cases. A `datetime` with an offset is called **aware**, one without is **naive**:

```pycon
>>> from datetime import datetime, timedelta, timezone
>>> t = datetime.fromisoformat("2026-03-08T01:30:00-08:00")
>>> t.astimezone(timezone.utc).isoformat()
'2026-03-08T09:30:00+00:00'
>>> datetime.fromisoformat("2026-03-08T01:30:00").tzinfo is None
True
```

`astimezone` changes how the moment is written, not the moment itself. Two aware datetimes with different offsets are equal if they mean the same instant. An aware and a naive one can't be ordered, and Python refuses instead of guessing.

```python
from datetime import datetime, timedelta, timezone

berlin = datetime.fromisoformat("2026-03-29T00:30:00+01:00")
utc = berlin.astimezone(timezone.utc)
assert utc.isoformat() == "2026-03-28T23:30:00+00:00"   # in UTC it's still the day before
assert berlin == utc                            # the same moment

later = utc + timedelta(hours=1, minutes=45)    # a timedelta is a duration
assert later - utc == timedelta(minutes=105)
assert (later - utc).total_seconds() == 6300

naive = datetime.fromisoformat("2026-03-29T00:30:00")
try:
    naive < utc
except TypeError as e:
    problem = str(e)

start = datetime.fromtimestamp(0, timezone.utc) # seconds since 1970, as many logs store it
print(start.year, later.strftime("%d.%m. %H:%M"), "|", problem)
```

The program prints `1970 29.03. 01:15 | can't compare offset-naive and offset-aware datetimes`.

The rule that avoids most trouble: **convert to UTC when a time comes in, calculate and store in UTC, and convert to local time only for display.** Reject times without an offset, or ask where they come from. Assuming a zone produces wrong results that look right.

An offset isn't a time zone. Berlin is at +01:00 in winter and +02:00 in summer. If you plan "every day at 9:00 in Berlin", you need the rules of the place, and the `zoneinfo` module has them: `datetime(2026, 7, 1, 9, tzinfo=ZoneInfo("Europe/Berlin"))`.

Use `datetime.now(timezone.utc)` for the current time. `datetime.now()` gives a naive one.

Some systems write UTC as a `Z` at the end. `fromisoformat` understands that from Python 3.11 on. For older versions, replace the `Z` with `+00:00` first.

## Count events in a UTC window
id: utc_window
difficulty: medium
minutes: 18
concepts: datetime, time zones, validation

An incident report asks how many events fall in `[start, end)`. All three arguments are ISO 8601 strings that `datetime.fromisoformat` accepts. `start` and `end` always carry an offset. An event without an offset is ambiguous: don't guess its zone, count it as rejected. Return `[inside, rejected]`.

`"2026-03-08T01:30:00-08:00"` and `"2026-03-08T09:30:00+00:00"` are the same instant.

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
solve(["2026-03-08T01:30:00-08:00", "2026-03-08T09:30:00+00:00"], "2026-03-08T09:00:00+00:00", "2026-03-08T10:00:00+00:00") == [2, 0]
solve([], "2026-01-01T00:00:00+00:00", "2026-01-02T00:00:00+00:00") == [0, 0]
solve(["2026-01-01T12:00:00"], "2026-01-01T00:00:00+00:00", "2026-01-02T00:00:00+00:00") == [0, 1]
solve(["2026-01-02T00:00:00+00:00", "2026-01-01T00:00:00+00:00"], "2026-01-01T00:00:00+00:00", "2026-01-02T00:00:00+00:00") == [1, 0]
solve(["2026-01-01T01:59:59+02:00"], "2026-01-01T00:00:00+00:00", "2026-01-02T00:00:00+00:00") == [0, 0]
solve(["2026-01-02T01:00:00+05:30", "2025-12-31T23:30:00-01:00"], "2026-01-01T00:00:00+00:00", "2026-01-02T00:00:00+00:00") == [2, 0]
```

### Editorial
Aware datetimes compare as instants, so no manual conversion is needed once the strings are parsed. The trap is naive timestamps: comparing one with an aware datetime raises `TypeError`, and assuming it is UTC silently shifts events by hours. Reject at the edge and report the count.

## Scan quoted text
id: csv_trace
minutes: 9
summary: Write a small scanner that behaves differently inside and outside quotes.
concepts: scanner, state machine, quoting

A terminal splits a command at spaces, except where they're inside quotes: `cp 'my file' dst` has three parts. `split` can't do this, because what a space means **depends on what came before**.

A scanner handles that. It moves an index through the text, and at the start of each part, it looks at one character to decide which rule applies:

```text
cp 'my file' dst
▲                    a letter: read until the next space      → cp
  ▲                  a space: skip it
   ▲                 a quote: read until the next quote       → my file
            ▲        a space: skip it
             ▲       a letter: read until the end             → dst
```

`str.find(what, start)` does the "read until": it returns the position of the next match, or −1 if there is none.

```python
def split_args(line):
    args = []
    i = 0
    while i < len(line):
        if line[i] == " ":
            i += 1
        elif line[i] == "'":
            end = line.find("'", i + 1)
            if end == -1:
                return None                     # the quote is never closed
            args.append(line[i + 1:end])
            i = end + 1                         # continue after the closing quote
            if i < len(line) and line[i] != " ":
                return None                     # 'a'b: something sticks to the quote
        else:
            end = line.find(" ", i)
            if end == -1:
                end = len(line)
            args.append(line[i:end])
            i = end
    return args


assert split_args("cp 'a") is None
assert split_args("'a'b") is None
assert split_args("echo ''") == ["echo", ""]    # quotes can hold an empty part
assert split_args("") == []
print(split_args("cp 'my file' dst"))
```

The program prints `['cp', 'my file', 'dst']`.

Check three things in every scanner:

- **Every branch moves `i` forward.** Otherwise the loop never ends.
- **You handle −1.** As an index, −1 is the last character, so forgetting the check gives a wrong result and no error.
- **You know what may follow.** After a quoted part, only a separator or the end is legal. This is the check that people leave out.

The next lab has one rule more. Inside quotes, a doubled quote `""` stands for one quote character. So when you find a quote, look at the character after it before you decide that the part is over. And note what separates parts there: two spaces in a row don't make an empty argument, but two commas in a row do make an empty field.

For real shell commands, use `shlex.split`.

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
minutes: 12
summary: Describe a text pattern in a small language, and take out the parts you need.
concepts: re, character classes, groups, fullmatch, raw strings

You could write a scanner for lines such as `allow db.local:5432`. For flat patterns there's a shorter way: describe what the text looks like, and let the `re` module search for it. The description is a **regular expression**.

Most characters stand for themselves. A few have a special meaning, and nearly everything is built from these:

| Write | Means |
|---|---|
| `\d` `\w` `\s` | a digit, a word character (letter, digit, `_`), a whitespace character |
| `[abc]` `[a-z]` `[^"]` | one of these, one from this range, anything except this |
| `x*` `x+` `x?` `x{3}` | any number of `x`, at least one, at most one, exactly three |
| `a\|b` | `a` or `b` |
| `( )` | a group: treat as one unit, and remember what it matched |
| `.` and `\.` | any character, and a real dot |

```pycon
>>> import re
>>> re.findall(r"\d+", "a1 b22 c333")
['1', '22', '333']
>>> m = re.search(r"(\w+)=(\d+)", "limit: port=80;")
>>> m[0], m[1], m[2]
('port=80', 'port', '80')
```

`m[0]` is the whole match, `m[1]` the first group. If nothing matches, the result is `None`, so check before you use it.

The `r` before the string makes it **raw**: Python then leaves backslashes alone. Always write patterns that way.

For a longer pattern, give the groups names and spread it over several lines. With `re.VERBOSE`, spaces and comments in the pattern are ignored:

```python
import re

RULE = re.compile(r"""
    (?P<action> allow | deny )
    \s
    (?P<host> [a-z0-9.-]+ )
    (?: : (?P<port> \d{1,5} ) )?        # the colon and the port are optional
""", re.VERBOSE | re.ASCII)

m = RULE.fullmatch("allow db.local:5432")
assert m["action"] == "allow" and m["host"] == "db.local" and int(m["port"]) == 5432
assert RULE.fullmatch("deny web")["port"] is None
assert RULE.fullmatch("drop web") is None

assert RULE.match("deny web; rm -rf /")         # match: only the beginning has to fit
assert not RULE.fullmatch("deny web; rm -rf /") # fullmatch: all of it has to fit

line = 'a="1" b="2"'
assert re.findall(r'"(.*)"', line) == ['1" b="2']     # takes as much as possible
assert re.findall(r'"([^"]*)"', line) == ["1", "2"]   # stops at the next quote

quoted = re.compile(r'"((?:[^"\\]|\\.)*)"')     # not a quote or backslash, or an escaped character
print(quoted.search(r'say "a \"b\" c" now')[1])
```

The program prints `a \"b\" c`.

`(?: )` groups without remembering, which keeps the other groups' numbers clean.

Three points cause most mistakes:

- **To validate, use `fullmatch`.** `search` and `match` are content if a part fits.
- **`*` and `+` are greedy.** They take as much as they can. Say what must not be inside, `[^"]*`, instead of `.*`.
- **`\d` also matches digits of other scripts**, unless you pass `re.ASCII`.

Read the last pattern piece by piece, because the next lab needs one like it. Inside the quotes, each step takes either a character that is neither quote nor backslash, or a backslash together with whatever follows it. So `\"` is consumed as a pair and can't end the text.

Regular expressions can't count brackets. For nested formats such as JSON or HTML, use a parser.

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

# 12 · Files, bytes and binary formats
Professional: Replace files safely, read only the end of a big one, split a byte stream and recover a damaged log.

## Files, paths and safe replacement
id: py_files
minutes: 9
summary: Work with paths and folders, and replace a file so that nobody ever sees half of it.
concepts: pathlib, with, tempfile, os.replace, atomicity

In chapter 6 you read and wrote text files. Now a closer look at paths, and at what can go wrong while you write. A `Path` knows its parts, and `/` puts paths together, on every operating system:

```pycon
>>> from pathlib import PurePosixPath as Path
>>> p = Path("logs") / "2026" / "app.log"
>>> p.name, p.suffix, p.stem, str(p.parent)
('app.log', '.log', 'app', 'logs/2026')
```

(`PurePosixPath` only makes this example print the same on Windows. In programs, use `from pathlib import Path`.)

Besides the modes you know, a `b` as in `"rb"` or `"wb"` gives you the bytes of a file instead of text.

**The danger of `"w"`.** Opening a file with `"w"` empties it immediately. The new content comes afterwards, piece by piece. If the program crashes in between, or the disk is full, the old content is gone and the new one is incomplete. And any program that reads the file at that moment sees half of it.

```text
open(path, "w")     write...     write...     close
      │◀──────── the file is incomplete ────────▶│
```

The way out is to never change the file in place. Write the new content into a **temporary file** next to it, and when that's complete, give it the real name. `os.replace` does the renaming in one step that can't be observed half done. Such a step is called **atomic**.

```python
import os
import tempfile
from pathlib import Path

with tempfile.TemporaryDirectory() as folder:   # deleted at the end of the block
    root = Path(folder)
    (root / "logs" / "old").mkdir(parents=True)
    (root / "logs" / "a.log").write_text("één\n", encoding="utf-8", newline="\n")
    (root / "logs" / "old" / "b.log").write_bytes(b"1234")

    found = sorted(root.rglob("*.log"))         # all folders below; the order isn't fixed, so sort
    names = [p.relative_to(root).as_posix() for p in found]
    assert names == ["logs/a.log", "logs/old/b.log"]
    sizes = [p.stat().st_size for p in found]   # in bytes: é takes two

    settings = root / "settings.txt"
    settings.write_text("v1")
    reader = settings.open()                    # somebody is reading the old file

    draft = root / "settings.tmp"
    draft.write_text("v2")
    if os.name == "posix":                      # Windows refuses while a file is open
        os.replace(draft, settings)
        assert settings.read_text() == "v2" and not draft.exists()
    assert reader.read() == "v1"                # they keep the version they opened
    reader.close()
    print(sizes)
```

The program prints `[6, 4]`.

Two details make the difference between "usually works" and "works":

- **Same folder.** Renaming is one step only within one file system. The system's folder for temporary files may be on another disk, and then `os.replace` fails.
- **Clean up.** If writing fails, delete the temporary file and let the exception continue. `tempfile.mkstemp(dir=...)` picks a name that doesn't exist yet, so two programs can't write into the same draft.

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
minutes: 8
summary: Jump to any position in a file and read blocks of a fixed size.
concepts: seek, tell, binary files, blocks

You want the last lines of a 50 GB log. Going through the file from the start would take minutes, but the end is just as easy to reach as the beginning. An open file has a **position**, like the cursor in an editor. Reading moves it forward, and `seek` moves it anywhere at once.

```pycon
>>> import io
>>> f = io.BytesIO(b"0123456789")
>>> f.read(3), f.tell()
(b'012', 3)
>>> f.seek(8)
8
>>> f.read()
b'89'
>>> f.read()
b''
```

`BytesIO` is a file in memory and behaves like `open(path, "rb")`. `tell` returns the position. An empty result from `read` means the end has been reached.

`seek` takes a second argument that says where to count from. `f.seek(0, io.SEEK_END)` goes to the end, and since `seek` returns the new position, that's also the size of the file.

To go through a file from the back, start at the end and step back one block at a time: move, read, move again.

```python
import io


def blocks_from_end(f, size):
    pos = f.seek(0, io.SEEK_END)
    while pos > 0:
        start = max(0, pos - size)              # the first block may be shorter
        f.seek(start)
        yield f.read(pos - start)
        pos = start


f = io.BytesIO(b"id,name\n1,ann\n2,bob\n")
assert f.seek(0, io.SEEK_END) == 20
assert list(blocks_from_end(f, 8)) == [b"n\n2,bob\n", b"ame\n1,an", b"id,n"]
assert list(blocks_from_end(io.BytesIO(b""), 8)) == []

blocks = list(blocks_from_end(f, 8))
whole = b"".join(reversed(blocks))              # put them back into the right order
print(whole.count(b"\n"), len(blocks))
```

The program prints `3 3`.

Look at the blocks. They cut the data anywhere: `n\n2,bob\n` begins with the last letter of `ann`. A block border can also fall into the middle of a character, because UTF-8 uses more than one byte for `é` or `東`, and decoding such a piece fails.

So work with **bytes** as long as you're dealing with blocks. Look for `b"\n"`, put complete lines together, and decode only those. This is safe because in UTF-8 the byte for a line break never occurs inside another character.

A common block size is 8 or 64 KiB. Reading single bytes would make a call for each one. Reading everything at once is what you wanted to avoid.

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
minutes: 9
summary: Text is encoded as bytes. Collect incoming pieces in a buffer until a message is complete.
concepts: bytes, bytearray, encode, decode, buffering

Disks and networks don't carry characters. They carry **bytes**, numbers from 0 to 255. An encoding defines which bytes stand for which character, and UTF-8 is the one used nearly everywhere:

```pycon
>>> "né".encode("utf-8")
b'n\xc3\xa9'
>>> b"n\xc3\xa9".decode("utf-8")
'né'
>>> len("né"), len("né".encode("utf-8"))
(2, 3)
```

`str` is text and `bytes` is raw data, and Python keeps them strictly apart. `b"..."` writes bytes directly, and `\xc3` is a byte given in hexadecimal. One thing takes getting used to: a single element of a `bytes` object is a number, and a slice is `bytes` again.

```pycon
>>> data = b"GET"
>>> data[0], data[:1]
(71, b'G')
```

**The problem with streams.** When you receive data over a network, it comes in pieces, and the pieces have nothing to do with your messages. A message may be spread over three pieces, and one piece may contain five messages. The only way to know where a message ends is something in the data itself, such as a separator.

So keep a **buffer**. Append what arrives, take out every message that is complete, and leave the rest for later:

```text
arrives        buffer           complete      stays
HEL            HEL              -             HEL
LO|WOR         HELLO|WOR        HELLO         WOR
LD|AB          WORLD|AB         WORLD         AB
```

```python
def words(chunks, sep=b"|"):
    buffer = bytearray()                        # like bytes, but it can grow and shrink
    for chunk in chunks:
        buffer += chunk
        start = 0
        while True:
            end = buffer.find(sep, start)
            if end == -1:
                break                           # no complete word left in the buffer
            yield buffer[start:end].decode()
            start = end + len(sep)
        del buffer[:start]                      # remove what was handed out, once per chunk


assert list(words([b"HEL", b"LO|WOR", b"LD|AB"])) == ["HELLO", "WORLD"]
assert list(words([b"a|b|", b"", b"|"])) == ["a", "b", ""]
half = "é|".encode()                            # 3 bytes: cut the character in two
print(list(words([half[:1], half[1:]])))
```

The program prints `['é']`.

Decode only when the message is complete. Decoding each piece would fail on the last example, where a character is split between two pieces.

There are two ways to make this very slow, and both are quadratic:

- `buffer = buffer + chunk` with `bytes` copies everything collected so far, for every chunk. A `bytearray` grows in place.
- Searching from the beginning of the buffer after each chunk looks at the same bytes again and again if one message is long. Remember how far you've already searched. If the separator has more than one byte, go back a little, because it may be split between two pieces as well.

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
    # Processor time, not wall time: a busy machine must not fail a correct solution.
    def stop(*_):
        raise TimeoutError(f"still running after {seconds} s of processor time: is the buffer copied or searched again for every chunk?")
    try:
        old = signal.signal(signal.SIGPROF, stop)
    except (ValueError, AttributeError):
        return fn()
    signal.setitimer(signal.ITIMER_PROF, seconds)
    try:
        return fn()
    finally:
        signal.setitimer(signal.ITIMER_PROF, 0)
        signal.signal(signal.SIGPROF, old)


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
minutes: 11
summary: Store numbers in a fixed number of bytes, say how long each record is, and notice damage.
concepts: struct, byte order, framing, crc32

A text format needs separators, and then the data must not contain them. Binary formats use another idea: write **how long** the record is, then the record. The reader takes the length first and then knows exactly how many bytes belong to it. This is called framing, and almost every file format and network protocol does it.

For that, a number has to occupy a fixed number of bytes. `struct` converts between numbers and bytes, following a format string:

```pycon
>>> import struct
>>> struct.pack(">I", 258)
b'\x00\x00\x01\x02'
>>> struct.unpack(">I", b"\x00\x00\x01\x02")
(258,)
```

`I` is an unsigned integer in 4 bytes, and 258 is 1 · 256 + 2. The `>` says that the most significant byte comes first, as in the way we write numbers. It's called big-endian, and `<` is the opposite. Both occur in practice, and a file read with the wrong one gives absurd numbers, so always write one of them.

| Code | Bytes | Value |
|---|---|---|
| `B` `H` `I` `Q` | 1, 2, 4, 8 | unsigned integer |
| `b` `h` `i` `q` | 1, 2, 4, 8 | signed integer |
| `f` `d` | 4, 8 | float |

`unpack` always returns a tuple, because a format can hold several values: `">HI"` is a 2-byte number followed by a 4-byte one.

```text
kind   length        payload
00 01  00 00 00 05   h  e  l  l  o
```

```python
import struct
import zlib

HEADER = struct.Struct(">HI")                   # kind, length


def frame(kind, payload):
    return HEADER.pack(kind, len(payload)) + payload


def read_frames(data):
    out = []
    pos = 0
    while pos + HEADER.size <= len(data):       # is a whole header left?
        kind, size = HEADER.unpack_from(data, pos)
        start = pos + HEADER.size
        if start + size > len(data):            # is the whole payload there?
            break
        out.append((kind, data[start:start + size]))
        pos = start + size
    return out, pos                             # pos: everything before it was complete


data = frame(1, b"hello") + frame(2, b"")
assert HEADER.size == 6 and len(data) == 17
frames, used = read_frames(data + frame(3, b"cut off")[:-2])
assert frames == [(1, b"hello"), (2, b"")] and used == 17

assert zlib.crc32(b"hello") == 907060870        # a checksum: 4 bytes calculated from the content
assert zlib.crc32(b"hellp") != 907060870
print(frames, used)
```

The program prints `[(1, b'hello'), (2, b'')] 17`.

The two checks in `read_frames` handle a file that ends too early. That's normal after a crash: the program was writing the last record when the power went out. Everything before that record is intact, and `pos` tells you where to continue.

Never trust a length you have read. If those bytes are damaged, the length may be 4 billion. Compare it with what's really there.

A **checksum** detects damage inside a record. The writer calculates it from the payload and stores it as well. The reader calculates it again, and if the numbers differ, something has changed.

`unpack_from(data, pos)` reads at a position without copying. The tempting alternative, cutting off each finished record with `data = data[n:]`, copies the rest of the file every time.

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
    # Processor time, not wall time: a busy machine must not fail a correct solution.
    def stop(*_):
        raise TimeoutError(f"still running after {seconds} s of processor time: is the rest of the log copied for every record?")
    try:
        old = signal.signal(signal.SIGPROF, stop)
    except (ValueError, AttributeError):
        return fn()
    signal.setitimer(signal.ITIMER_PROF, seconds)
    try:
        return fn()
    finally:
        signal.setitimer(signal.ITIMER_PROF, 0)
        signal.signal(signal.SIGPROF, old)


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

# 13 · SQL with sqlite3
Professional: SQL from the first SELECT to joins and window functions, in the database that ships with Python.

## Tables, rows and SELECT
id: py_sql_basics
minutes: 9
summary: Describe what you want and let the database find it: create a table, insert rows, filter and sort.
concepts: SQL, tables, SELECT, WHERE, ORDER BY, primary key

A file is fine for reading everything and writing everything. A **database** is for finding a few rows among millions, changing one of them safely, and letting several programs do so at once. The data is in tables. Each table has fixed columns and any number of rows.

You talk to it in SQL. In Python you say step by step *how* to do something. In SQL you describe *what* you want, and the database works out how.

SQLite is a complete database that keeps everything in one file, or in memory with the name `":memory:"`. It comes with Python.

```pycon
>>> import sqlite3
>>> db = sqlite3.connect(":memory:")
>>> _ = db.execute("CREATE TABLE books (id INTEGER PRIMARY KEY, title TEXT, year INTEGER)")
>>> _ = db.execute("INSERT INTO books VALUES (1, 'Dune', 1965), (2, 'Emma', 1815)")
>>> db.execute("SELECT title, year FROM books WHERE year > 1900").fetchall()
[('Dune', 1965)]
```

Read a `SELECT` like a sentence: *which columns*, `FROM` *which table*, `WHERE` *which rows*. More parts can follow. `ORDER BY` sorts and `LIMIT` stops after a number of rows. The result is a list of tuples.

A **primary key** identifies a row. The database refuses a second row with the same key, and it can find a row by its key without reading the whole table.

```python
import sqlite3

db = sqlite3.connect(":memory:")
db.executescript("""
    CREATE TABLE books (
        id    INTEGER PRIMARY KEY,
        title TEXT NOT NULL,
        year  INTEGER,
        price INTEGER NOT NULL
    );
    INSERT INTO books VALUES
        (1, 'Dune', 1965, 900), (2, 'Emma', 1815, 500),
        (3, 'Ulysses', 1922, 1200), (4, 'Beowulf', NULL, 700);
""")


def rows(sql):
    return db.execute(sql).fetchall()


assert rows("SELECT title FROM books WHERE price < 800 ORDER BY title") == [("Beowulf",), ("Emma",)]
assert rows("SELECT title FROM books ORDER BY price DESC LIMIT 1") == [("Ulysses",)]
assert rows("SELECT COUNT(*), SUM(price) FROM books") == [(4, 3300)]

assert rows("SELECT title FROM books WHERE year = NULL") == []            # never true
assert rows("SELECT title FROM books WHERE year IS NULL") == [("Beowulf",)]

db.execute("UPDATE books SET price = price - 100 WHERE year < 1900")
db.execute("DELETE FROM books WHERE id = 3")
try:
    db.execute("INSERT INTO books VALUES (1, 'Copy', 2000, 1)")
except sqlite3.IntegrityError as e:
    print(rows("SELECT id, price FROM books ORDER BY id"), e)
```

The program prints `[(1, 900), (2, 400), (4, 700)] UNIQUE constraint failed: books.id`.

`NULL` means "unknown", like `None` in Python, and it comes back as `None`. Comparing anything with an unknown value is unknown as well, not true. So `year = NULL` finds nothing, and you write `IS NULL`.

Without `ORDER BY` the database may return rows in any order it likes. If the order matters, ask for it.

Forgetting `WHERE` in an `UPDATE` or `DELETE` changes the whole table. Run a `SELECT` with the same condition first and look at what it finds.

## Parameters, transactions and upserts
id: py_sqlite
minutes: 10
summary: Pass values safely, make several changes count as one, and insert or update in a single statement.
concepts: parameters, SQL injection, transactions, commit, upsert

The values in a query usually come from somewhere else, such as a web form. Pasting them into the SQL text with an f-string seems natural, and it's one of the oldest security holes there is. The user's text becomes part of the command:

```pycon
>>> name = "x' OR '1'='1"
>>> print(f"SELECT * FROM users WHERE name = '{name}'")
SELECT * FROM users WHERE name = 'x' OR '1'='1'
```

That condition is true for every row, and the visitor gets the whole table. The cure is simple: write `?` where a value belongs and pass the values separately. The database then never reads them as commands: `db.execute("SELECT * FROM users WHERE name = ?", (name,))`. The second argument is a tuple, hence the comma.

**Transactions.** Taking 3 bolts from one shelf and putting them on another takes two updates. If the program stops between them, the bolts are gone. A transaction binds changes together: either all of them count, or none. It ends with **commit** (keep everything) or **rollback** (forget everything). In Python, `with db:` does the right one. It commits at the end of the block, and rolls back if an exception leaves it.

```python
import sqlite3

db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE stock (sku TEXT PRIMARY KEY, count INTEGER NOT NULL CHECK (count >= 0))")

with db:                                        # one transaction for all rows
    db.executemany("INSERT INTO stock VALUES (?, ?)", [("bolt", 10), ("nut", 5)])


def take(sku, n):
    db.execute("UPDATE stock SET count = count - ? WHERE sku = ?", (n, sku))


def stock():
    return dict(db.execute("SELECT sku, count FROM stock ORDER BY sku"))


try:
    with db:
        take("bolt", 3)
        take("nut", 9)                          # violates the CHECK: there are only 5
except sqlite3.IntegrityError:
    pass
assert stock() == {"bolt": 10, "nut": 5}        # the bolts are back too

deliveries = [("nut", 20), ("gear", 1), ("nut", 5)]
with db:
    db.executemany("""
        INSERT INTO stock (sku, count) VALUES (?, ?)
        ON CONFLICT (sku) DO UPDATE SET count = count + excluded.count
    """, deliveries)
print(stock())
db.close()
```

The program prints `{'bolt': 10, 'gear': 1, 'nut': 30}`.

The last statement is an **upsert**: insert the row, and if the key exists already, update that row instead. Inside `DO UPDATE`, `count` is the value in the table and `excluded.count` the one you tried to insert.

You could also `SELECT` first and then decide between `INSERT` and `UPDATE`. But between the two steps, another program can insert the same key. A single statement leaves no gap, and it's faster as well.

One more reason for transactions is speed. Each commit waits until the data is really on the disk. Ten thousand inserts with a commit each can take minutes, and with one commit at the end, a fraction of a second. So group a batch into one `with db:` block.

`with db:` doesn't close the connection. That's what `db.close()` is for.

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


def _limited(fn, seconds=60):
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

## Group and join
id: py_sql_queries
minutes: 10
summary: Summarize many rows into one per group, and combine tables without losing rows.
concepts: GROUP BY, COUNT, LEFT JOIN, COALESCE, indexes

You did grouping in Python with a dict of lists. In SQL, `GROUP BY` collapses all rows with the same value into one, and functions such as `COUNT`, `SUM`, `MAX` or `AVG` say what happens to the others:

```text
readings                       SELECT sensor, COUNT(*), MAX(value)
sensor  at  value              FROM readings GROUP BY sensor
a       1   5
a       2   9          ──▶     a   2   9
b       1   4                  b   1   4
```

A **join** combines two tables. For each row on the left, the database finds the matching rows on the right and puts them side by side. The condition after `ON` says what matches.

What about a row without a partner? A plain `JOIN` drops it. A `LEFT JOIN` keeps every row from the left table and fills the missing columns with `NULL`. If a report should list *all* sensors, including silent ones, you need the second.

```python
import sqlite3

db = sqlite3.connect(":memory:")
db.executescript("""
    CREATE TABLE sensors (name TEXT PRIMARY KEY, room TEXT);
    CREATE TABLE readings (sensor TEXT, at INTEGER, value INTEGER);
    CREATE INDEX by_sensor ON readings (sensor, at);
    INSERT INTO sensors VALUES ('a', 'hall'), ('b', 'hall'), ('c', 'roof');
    INSERT INTO readings VALUES ('a', 1, 5), ('a', 2, 9), ('b', 1, 4);
""")

inner = db.execute("""
    SELECT s.name, COUNT(*)
    FROM sensors s JOIN readings r ON r.sensor = s.name
    GROUP BY s.name ORDER BY s.name
""").fetchall()
assert inner == [("a", 2), ("b", 1)]            # c has no readings and disappeared

report = db.execute("""
    SELECT s.name,
           COUNT(r.at),
           COUNT(CASE WHEN r.value > 4 THEN 1 END),
           COALESCE(MAX(r.value), 0)
    FROM sensors s LEFT JOIN readings r ON r.sensor = s.name
    GROUP BY s.name ORDER BY s.name
""").fetchall()

plan = db.execute("EXPLAIN QUERY PLAN SELECT * FROM readings WHERE sensor = 'a'").fetchone()
assert "by_sensor" in plan[-1]                  # it uses the index
print(report)
```

The program prints `[('a', 2, 2, 9), ('b', 1, 0, 4), ('c', 0, 0, 0)]`.

The second query contains three details that you'll use often:

- **`COUNT(r.at)`** counts the rows where that column isn't `NULL`. `COUNT(*)` would count the filled-up row for `c` and report 1.
- **`COUNT(CASE WHEN … THEN 1 END)`** counts only rows with a condition. Without `ELSE`, the `CASE` gives `NULL` for all others, and `NULL`s aren't counted.
- **`COALESCE(x, 0)`** returns the first of its arguments that isn't `NULL`.

`sensors s` gives the table a short name for this query.

An **index** is a sorted copy of some columns with pointers to the rows, like the index of a book. With it, the database finds the readings of one sensor by binary search. Without it, it reads the whole table.

Resist the temptation to fetch all sensors and then run one query per sensor in a loop. Every query costs a trip to the database. With 500 sensors that's 501 trips, for something a join does in one.

## Rank rows with window functions
id: py_sql_windows
minutes: 9
summary: Find the latest row of each group by numbering rows, and build a query from named steps.
concepts: window functions, ROW_NUMBER, PARTITION BY, WITH

"The latest reading of each sensor" sounds like `GROUP BY` with `MAX(at)`. That gives you the latest *time*, but you want the whole row with the value from that moment. Grouping has collapsed the rows, and the value is gone.

A **window function** calculates over a group too, but it keeps every row and adds the result as a new column. `ROW_NUMBER()` numbers the rows within each group:

```text
ROW_NUMBER() OVER (PARTITION BY sensor ORDER BY at DESC)

sensor  at  value   n
a       2   9       1   ← latest of a
a       1   5       2
b       3   2       1   ← latest of b
b       1   4       2
```

`PARTITION BY` says what forms a group, and `ORDER BY` how to number inside it. Now "the latest" is simply `n = 1`.

You can't write `WHERE n = 1` in the same query, because `WHERE` is evaluated before the numbering. You need two steps, and `WITH` gives the first one a name so that the second can use it like a table:

```python
import sqlite3

db = sqlite3.connect(":memory:")
db.executescript("""
    CREATE TABLE readings (sensor TEXT, at INTEGER, value INTEGER);
    INSERT INTO readings VALUES ('a', 1, 5), ('a', 2, 9), ('b', 1, 4), ('b', 3, 2), ('b', 4, 8);
""")

latest = db.execute("""
    WITH numbered AS (
        SELECT sensor, value,
               ROW_NUMBER() OVER (PARTITION BY sensor ORDER BY at DESC) AS n
        FROM readings
    )
    SELECT sensor, value FROM numbered WHERE n = 1 ORDER BY sensor
""").fetchall()
assert latest == [("a", 9), ("b", 8)]

# How many readings came after each sensor's lowest value?
after_low = db.execute("""
    WITH low AS (
        SELECT sensor, MIN(value) AS value FROM readings GROUP BY sensor
    ),
    low_at AS (
        SELECT r.sensor, r.at
        FROM readings r JOIN low ON low.sensor = r.sensor AND low.value = r.value
    )
    SELECT r.sensor, COUNT(CASE WHEN r.at > low_at.at THEN 1 END)
    FROM readings r JOIN low_at ON low_at.sensor = r.sensor
    GROUP BY r.sensor ORDER BY r.sensor
""").fetchall()
print(latest, after_low)
```

The program prints `[('a', 9), ('b', 8)] [('a', 1), ('b', 1)]`.

`WITH` is the most useful tool for longer queries. Each step has a name and does one thing, and you can test it alone by selecting from it. The second query reads as a story: find the lowest value per sensor, find when it occurred, count what came later.

Work the same way in the lab. First write a query that finds the successful deploy you need for each service. Check its result. Then join the attempts to it and count. Ask at each join what happens to a service that has **no** successful deploy: does it survive, and what are its missing columns compared with?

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

# 14 · Concurrency
Professional: Do many things at overlapping times: threads, processes and `asyncio`, and when each one helps.

## Waiting and computing
id: py_concurrency
minutes: 11
summary: Why threads speed up waiting but not computing, and how to hand work to them through a queue.
concepts: threads, GIL, blocking, queue.Queue, workers

A program that downloads 20 pages spends almost all of its time **waiting**. The computer sends a request and does nothing until the answer comes. If each page takes a second, 20 pages take 20 seconds, although the processor was idle the whole time. You could have had 20 requests on their way at once.

Doing several things at overlapping times is called **concurrency**. Which tool helps depends on what your program spends its time on:

| Your program | Example | Use |
|---|---|---|
| waits for a few dozen things | downloads, disk, database | threads |
| waits for thousands of things | chat server, crawler | `asyncio` |
| computes | parsing, image processing | processes |

A **thread** is a second path of execution in the same program. It runs a function while the main program goes on:

```text
one thread     ▓░░░░░░░░▓░░░░░░░░▓░░░░░░░░
                                              ▓ computing   ░ waiting
three threads  ▓░░░░░░░░
                ▓░░░░░░░░
                 ▓░░░░░░░░
```

**Why not for computing?** Standard Python has a global interpreter lock, the **GIL**. Only the thread that holds it can run Python code, so two threads that compute just take turns. A thread that waits releases the lock, and that's why waiting overlaps well.

Starting a thread per job would be simple, but with 10 000 jobs that's 10 000 connections at once. Instead, start a fixed number of **workers** and give them a queue. Each worker takes a job, does it, and takes the next one.

```python
import queue
import threading
import time


def main():
    jobs = queue.Queue()
    done = queue.Queue()

    def worker():
        while True:
            n = jobs.get()                      # waits until there is something
            if n is None:                       # the agreed sign to go home
                return
            time.sleep(0.01)                    # stands for a download
            done.put(n * 10)

    threads = [threading.Thread(target=worker) for _ in range(4)]
    for t in threads:
        t.start()
    for n in range(20):
        jobs.put(n)
    for _ in threads:
        jobs.put(None)                          # one sign for each worker
    for t in threads:
        t.join()                                # wait until it has finished

    results = [done.get() for _ in range(20)]
    assert sorted(results) == [n * 10 for n in range(20)]
    print(len(results), "jobs")


main()
```

The program prints `20 jobs`. Run it with Python on your computer, because a browser page can't start threads. It takes about 0.05 seconds. One job after the other would take 0.2.

`queue.Queue` is made for this. `get` waits if the queue is empty, and each item goes to exactly one worker. The threads never touch a common variable directly, so nothing can get mixed up.

Results arrive in the order in which jobs **finish**, not in which they started. If you need the original order, send the position along with each job and put the result into the right slot.

An exception in a worker ends that worker and nobody else notices. The program then waits for a result that never comes. Catch it in the worker, store it as the result, and let the main program decide.

## Races and locks
id: py_locks
minutes: 8
summary: What goes wrong when two threads change the same value, and how a lock prevents it.
concepts: race condition, Lock, critical section, deadlock

`n += 1` looks like one step. It's three: read `n`, add 1, write the result back. A thread can be interrupted between any two of them. Watch two threads that both want to add 1:

```text
thread A             thread B             n
reads 5                                   5
                     reads 5              5
                     writes 6             6
writes 6                                  6     ← one addition is lost
```

This is a **race condition**. The result depends on who is faster. The dangerous part is that it almost always goes well. It fails once in a million runs, on another machine, under load, and never while you're looking.

A **lock** makes the three steps belong together. Only one thread can hold it. Whoever comes second waits at the `with` line until the first has left the block.

The program below makes the race happen every time, by waiting between reading and writing. That way you can see the bug and its cure:

```python
import threading
import time


class Counter:
    def __init__(self):
        self.value = 0
        self.lock = threading.Lock()

    def add_unsafe(self):
        value = self.value                      # read
        time.sleep(0.01)                        # another thread gets its turn here
        self.value = value + 1                  # write, based on an old value

    def add(self):
        with self.lock:                         # one thread at a time
            value = self.value
            time.sleep(0.001)
            self.value = value + 1


def run(method, times):
    threads = [threading.Thread(target=method) for _ in range(times)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()


unsafe, safe = Counter(), Counter()
run(unsafe.add_unsafe, 10)
run(safe.add, 10)
assert unsafe.value < 10                        # updates were lost
print(safe.value)
```

The program prints `10`. This one needs Python on your computer too.

A lock works only if **everybody** uses it. One place that changes the value without the lock is enough to break it. So keep the lock next to the data it protects, in the same class, and change the data only in that class's methods.

Hold a lock only briefly. Everybody else is waiting. Never download something or call unknown code while you hold it.

If one thread holds lock A and waits for B, while another holds B and waits for A, both wait forever. That's a **deadlock**. The usual rule against it is to take locks always in the same order.

The best lock is the one you don't need. If threads only pass messages through queues, there's no shared data to protect.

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
minutes: 9
summary: Let the standard library manage the workers, collect results and errors, and use several cores.
concepts: ThreadPoolExecutor, ProcessPoolExecutor, futures, pickling

You now know how a worker pool works. In everyday programs, you use the one from the standard library, `concurrent.futures`. For the simple case it needs two lines:

```pycon
>>> from concurrent.futures import ThreadPoolExecutor
>>> with ThreadPoolExecutor(max_workers=4) as pool:
...     list(pool.map(len, ["a", "bcd", "ef"]))
[1, 3, 2]
```

`map` runs the function on the workers and returns the results in the order of the input. The end of the `with` block waits for all of them.

For more control, `pool.submit(fn, x)` starts one job and immediately returns a **future**, a receipt for a result that will exist later. `future.result()` waits for it and hands it over. If the job raised an exception, `result()` raises it again, in your thread, where you can handle it.

For work that *computes*, exchange the class for `ProcessPoolExecutor`. A process is a separate Python with its own memory and its own GIL, so four processes really use four cores. The price is that nothing is shared. Arguments and results are packed into bytes, sent across and unpacked.

```python
import hashlib
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor, as_completed


def digest(n):                                  # computes: a process helps
    return hashlib.sha256(str(n).encode() * 10_000).hexdigest()[:8]


def lookup(n):                                  # would wait for a network: a thread helps
    if n == 3:
        raise KeyError(n)
    return n * n


if __name__ == "__main__":
    ok, failed = {}, []
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = {pool.submit(lookup, n): n for n in range(5)}   # future -> its input
        for f in as_completed(futures):         # in the order in which they finish
            n = futures[f]
            try:
                ok[n] = f.result()
            except KeyError:
                failed.append(n)

    with ProcessPoolExecutor(max_workers=2) as pool:
        hashes = list(pool.map(digest, range(8), chunksize=4))   # send four at a time
    assert hashes == [digest(n) for n in range(8)]
    print(sorted(ok.items()), failed)
```

The program prints `[(0, 0), (1, 1), (2, 4), (4, 16)] [3]`. This one, too, needs Python on your computer.

`if __name__ == "__main__":` is true in the file you started and false in a file that's imported. New processes may import your file to find `digest`. Without this line, they would start pools of their own.

Processes don't always win. Sending has a cost, and if a job takes a microsecond, the sending takes far longer than the work. Give each process a big piece, for instance with `chunksize`. Also, not everything can be sent: lambdas, open files and locks can't.

If you never ask a future for its result, you'll never hear about its exception.

## Coroutines and tasks
id: py_asyncio
minutes: 13
summary: Many waiting jobs in a single thread, which take turns at every await.
concepts: asyncio, async, await, event loop, tasks, gather, Semaphore

A thread that waits costs memory, and thousands of them are a burden. `asyncio` handles the same situation with **one** thread. Think of a cook with ten pots. They don't stand next to one until it boils. They put it on the stove, turn to the next, and come back when something is ready.

The cook is the **event loop**. A pot is a **task**. And for this to work, every recipe must say where it can be left alone. In Python that place is marked by `await`:

```pycon
>>> import asyncio
>>> async def boil(name, seconds):
...     print("start", name)
...     await asyncio.sleep(seconds)
...     print("ready", name)
...     return name.upper()
>>> asyncio.run(boil("tea", 0.01))
start tea
ready tea
'TEA'
```

A function defined with `async def` is a **coroutine function**. Calling it runs nothing. It returns a coroutine, a recipe that hasn't been started. Two things can start it:

- `await boil(...)` runs it and waits for the result before going on.
- `asyncio.create_task(boil(...))` puts it on the stove and goes on immediately.

`asyncio.run` starts the event loop and runs one coroutine until it's finished.

This difference is the most important thing in the lesson. Two `await`s after each other don't overlap:

```text
await a; await b          a ░░░░░░
                                  b ░░░░░░

gather(a, b)              a ░░░░░░
                          b ░░░░░░
```

`asyncio.gather(...)` starts all of them as tasks, waits, and returns their results in the order you gave.

```python
import asyncio


async def fetch(url, log):
    log.append(f"start {url}")
    await asyncio.sleep(0.01)                   # stands for a request over the network
    log.append(f"end {url}")
    return len(url)


async def main():
    log = []
    await fetch("a", log)
    await fetch("bb", log)
    assert log == ["start a", "end a", "start bb", "end bb"]   # one after the other

    log.clear()
    sizes = await asyncio.gather(fetch("a", log), fetch("bb", log))
    assert sizes == [1, 2] and log[:2] == ["start a", "start bb"]   # overlapping

    log.clear()
    one_at_a_time = asyncio.Semaphore(1)        # like a room with one key

    async def polite(url):
        async with one_at_a_time:               # waits here if no key is left
            return await fetch(url, log)

    await asyncio.gather(polite("x"), polite("yy"))
    print(sizes, log)


asyncio.run(main())
```

The program prints `[1, 2] ['start x', 'end x', 'start yy', 'end yy']`.

A **semaphore** limits how many tasks may be in a section at the same time. With `Semaphore(10)` you can start a thousand tasks, and ten of them work while the others wait in line.

Since there's only one thread, a task is interrupted only at an `await`. Between two `await`s, nobody else runs, so `n += 1` is safe without a lock.

The other side of the coin: if a task doesn't `await`, **nobody else runs**. `time.sleep(5)` or a long calculation inside a coroutine freezes the whole program for that time. Use `await asyncio.sleep`, and move blocking functions to a thread with `await asyncio.to_thread(fn)`.

If you forget an `await`, the coroutine never runs. Python warns with `coroutine ... was never awaited`. Look out for that message.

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
minutes: 11
summary: A fixed number of workers, a queue between producer and workers, and a clean end.
concepts: asyncio.Queue, task_done, join, cancel, back-pressure

`gather` with a semaphore works if you know all jobs at the start. A crawler doesn't: each page it reads can add new links. For that you use the pattern you know from threads, workers and a queue, with `asyncio.Queue`.

The difficult part is the **end**. An empty queue doesn't mean that the work is done. A worker may still be busy with a page that is about to add ten more. What you need to know is whether every item that was put in has been *finished*. The queue counts that for you:

- `put` raises the number of unfinished items by one.
- `task_done()` lowers it by one. The worker calls it when an item is really finished, **after** adding new ones.
- `await q.join()` waits until the number is zero.

```text
put A        1 unfinished
get A        1            (taken, not finished)
put B, C     3            (A led to B and C)
done A       2
done B       1
done C       0            join returns
```

After that the workers are still there, waiting for items that will never come. Cancel them, and wait until they're gone.

```python
import asyncio

TREE = {"root": ["a", "b"], "a": ["c"], "b": [], "c": []}


async def count_folders(start, workers):
    q = asyncio.Queue()
    seen = []

    async def worker():
        while True:
            name = await q.get()
            try:
                await asyncio.sleep(0.001)      # stands for reading the folder
                children = TREE[name]
                seen.append(name)
                for child in children:
                    q.put_nowait(child)         # new work, before this item is done
            except KeyError:
                seen.append(f"{name}?")         # one bad item must not end the worker
            finally:
                q.task_done()                   # once for every get, whatever happened

    q.put_nowait(start)
    tasks = [asyncio.create_task(worker()) for _ in range(workers)]
    await q.join()                              # until everything is finished
    for t in tasks:
        t.cancel()
    await asyncio.gather(*tasks, return_exceptions=True)   # until the workers are gone
    assert all(t.cancelled() for t in tasks)
    return sorted(seen)


print(asyncio.run(count_folders("root", 2)), asyncio.run(count_folders("zzz", 2)))
```

The program prints `['a', 'b', 'c', 'root'] ['zzz?']`.

The `finally` is important. If an exception skips `task_done()`, the count never reaches zero and `join` waits forever. A program that hangs at its end usually has this problem.

A `*` before a list in a call passes its items as separate arguments, so `gather(*tasks)` is `gather(tasks[0], tasks[1], …)`. With `return_exceptions=True`, exceptions come back as results instead of being raised. You need that here, because a cancelled task ends with an exception.

`asyncio.Queue(maxsize=100)` makes `put` wait while the queue is full, so a fast producer can't fill the memory. This is called **back-pressure**. Don't use it if the workers themselves add items: when the queue is full, all workers may be waiting for a free place that only they could create.

This tree has no cycles. In a crawl, two pages can link to the same third one. Remember which pages you've *queued*, not only those you've read. Otherwise the same page can be queued twice before anyone reads it.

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


def _limited(fn, seconds=60):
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
minutes: 11
summary: Stop waiting after a while, take whichever task finishes first, and clean up the rest.
concepts: wait_for, asyncio.wait, CancelledError, FIRST_COMPLETED

A server that doesn't answer is worse than one that fails, because without a limit you wait forever. Every wait for something outside your program needs a **timeout**.

```pycon
>>> import asyncio
>>> async def patient():
...     try:
...         await asyncio.wait_for(asyncio.sleep(5), timeout=0.01)
...     except asyncio.TimeoutError:
...         return "gave up"
>>> asyncio.run(patient())
'gave up'
```

What happens to the job that was too slow? It is **cancelled**. Cancelling works like this: `task.cancel()` makes a note, and when the task gets its next turn, its current `await` raises a `CancelledError`. The task can use `finally` to close its connections, and then it ends.

So `cancel()` is a *request*. When it returns, the task is still alive. It's really gone only after you've awaited it.

Often you have several tasks and are interested in whichever is first. `asyncio.wait` returns two sets, the finished tasks and those still running:

```python
import asyncio


async def job(name, delay, log):
    try:
        await asyncio.sleep(delay)
        if name == "broken":
            raise OSError("no route")
        return name
    except asyncio.CancelledError:
        log.append(f"{name} cancelled")
        raise                                   # let the cancellation go on


async def main():
    log = []
    tasks = {asyncio.create_task(job("broken", 0.01, log)),
             asyncio.create_task(job("quick", 0.1, log)),
             asyncio.create_task(job("late", 5, log))}

    done, pending = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
    assert len(done) == 1 and len(pending) == 2
    assert isinstance(done.pop().exception(), OSError)   # finished doesn't mean successful

    done, pending = await asyncio.wait(pending, return_when=asyncio.FIRST_COMPLETED)
    log.append(done.pop().result())

    for t in pending:
        t.cancel()                              # a request...
    await asyncio.gather(*pending, return_exceptions=True)   # ...and waiting for its effect

    done, pending = await asyncio.wait({asyncio.create_task(job("slow", 5, log))}, timeout=0.01)
    assert not done                             # out of time: an empty set, no exception
    pending.pop().cancel()
    print(log)


asyncio.run(main())
```

The program prints `['quick', 'late cancelled']`.

`asyncio.wait` never raises what a task raised. Ask each finished task: `exception()` returns the exception or `None`, and `result()` returns the result or raises.

If you wait in several rounds, be careful with the time. A fresh timeout of one second per round adds up. Calculate the **deadline** once, `loop.time() + limit`, and pass what's left in each round.

`except Exception` doesn't catch a `CancelledError`, on purpose: a task that should stop must not be kept alive by general error handling. If you catch it to clean up, raise it again.

From Python 3.11 on, `async with asyncio.timeout(1):` sets a limit for a whole block, and a `TaskGroup` waits for its tasks and cancels the others if one fails.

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
minutes: 9
summary: Let several callers wait for the same task, and keep one impatient caller from stopping it.
concepts: tasks, shield, cancellation, done callbacks

A task is an object like any other. You can keep it in a dict, and more than one coroutine can await it. All of them get the same result, and the work is done once:

```pycon
>>> import asyncio
>>> runs = []
>>> async def load():
...     runs.append("load")
...     await asyncio.sleep(0.01)
...     return "config"
>>> async def main():
...     task = asyncio.create_task(load())
...     async def user():
...         return await task
...     return await asyncio.gather(user(), user())
>>> asyncio.run(main()), runs
(['config', 'config'], ['load'])
```

That's useful when many requests ask for the same expensive thing at the same moment.

There's a catch. If a coroutine is waiting for a task and gets cancelled, the cancellation is **passed on** to that task. Usually that's what you want, since nobody needs the result any more. Here, others do. One caller who closes the browser window would destroy the result for everyone.

`asyncio.shield(task)` puts a layer in between. A cancelled caller stops waiting, and the task goes on.

```python
import asyncio


async def main(protect):
    async def load():
        await asyncio.sleep(0.02)
        return "config"

    ended = []
    task = asyncio.create_task(load())
    task.add_done_callback(lambda t: ended.append(t.cancelled()))   # called when it has ended

    async def user():
        if protect:
            return await asyncio.shield(task)
        return await task

    first, second = asyncio.create_task(user()), asyncio.create_task(user())
    await asyncio.sleep(0)                      # give both a turn, so that they start waiting
    first.cancel()
    results = await asyncio.gather(first, second, return_exceptions=True)
    await asyncio.sleep(0)                      # callbacks run in the next turn
    return [type(r).__name__ if isinstance(r, BaseException) else r for r in results], ended


print(asyncio.run(main(protect=True)))
assert asyncio.run(main(protect=False)) == (["CancelledError", "CancelledError"], [True])
```

The program prints `(['CancelledError', 'config'], [False])`.

Without the shield, cancelling the first user also cost the second one the result.

`add_done_callback` registers a function that is called when the task has ended: normally, with an exception, or by cancellation. It's the right place for cleaning up, such as removing the task from a dict, because it doesn't depend on any of the callers still being there.

In the next lab you keep one task per key. Think about the moment when a task ends. It must leave the dict, so that the next request starts a new one. Who removes it, if every caller might have been cancelled?

Keep a reference to each task you create, in a variable or a collection. The event loop itself only holds a weak one, and a task that nobody refers to can vanish in the middle of its work.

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
minutes: 10
summary: Give out a promise now, fill it later from somewhere else, and run a function after a delay.
concepts: Future, call_later, event loop, batching

A coroutine calculates its own result. Sometimes the result comes from **somewhere else**. You ask for something, and another part of the program will have the answer later. For that there is the **future**: an empty box you can wait for. Somebody else puts the value in, and everybody who was waiting continues.

```pycon
>>> import asyncio
>>> async def main():
...     loop = asyncio.get_running_loop()
...     box = loop.create_future()
...     loop.call_later(0.01, box.set_result, "delivered")
...     return await box
>>> asyncio.run(main())
'delivered'
```

`call_later(seconds, fn, *args)` is an alarm clock: the event loop will call the function after that time. It returns a handle, and `handle.cancel()` turns the alarm off.

A box can be filled once, with `set_result` or `set_exception`. The second makes the `await` raise.

With both tools you can write a doorbell. People wait at the door, and one ring lets all of them in. If nobody rings within a certain time, they give up:

```python
import asyncio


class Doorbell:
    """wait() returns True after a ring, or False if none came in time."""

    def __init__(self, seconds):
        self.seconds = seconds
        self.waiting = []                       # one future for each person
        self.timer = None

    async def wait(self):
        loop = asyncio.get_running_loop()
        fut = loop.create_future()
        self.waiting.append(fut)
        if self.timer is None:                  # the first person sets the alarm
            self.timer = loop.call_later(self.seconds, self.answer, False)
        return await fut

    def answer(self, value):
        if self.timer is not None:
            self.timer.cancel()                 # harmless if it has already gone off
            self.timer = None
        waiting, self.waiting = self.waiting, []   # whoever comes now belongs to the next round
        for fut in waiting:
            if not fut.done():                  # a person who left has a cancelled future
                fut.set_result(value)


async def main():
    bell = Doorbell(0.02)
    crowd = asyncio.gather(bell.wait(), bell.wait())
    await asyncio.sleep(0)
    bell.answer(True)
    print(await crowd, await bell.wait())


asyncio.run(main())
```

The program prints `[True, True] False`.

The two first lines in `answer` prevent a hidden bug. If someone rings, the alarm is no longer needed. If you leave it on, it goes off later, in the middle of the **next** round, and sends those people away too early.

Taking the list out and replacing it by an empty one, before anything else, separates the rounds clearly.

`fut.done()` has to be checked because setting a result twice, or on a cancelled future, raises an `InvalidStateError`.

The next lab is a relative of the doorbell. Many callers each bring an item and wait. The answer comes from a single call that handles a whole group of them. So each caller needs a future, and each future its own result. What closes a round there: only the timer, or something else as well?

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

# 15 · Performance and memory
Professional: Profile first, remove quadratic work and store numbers compactly.

## Measure before you optimize
id: py_profiling
minutes: 11
summary: Find the slow part with a profiler, check how it grows, and remove the hidden loops.
concepts: perf_counter, cProfile, complexity, running totals

When a program is slow, you'll have an idea why. That idea is wrong surprisingly often. Usually one small part takes nearly all of the time, and speeding up anything else changes nothing. So measure first.

**How long does it take?** `time.perf_counter()` before and after gives you seconds. Run it several times and take the smallest number, since everything else running on the computer can only add time.

**Where does the time go?** A **profiler** answers that. It runs the program and notes for each function how often it was called and how long it took:

```sh
python -m cProfile -s cumulative app.py
```

```text
ncalls  tottime  cumtime  function
     1    0.002    8.310  main
     1    0.004    8.300  build_report
200000    8.120    8.120  {built-in method sum}
200000    0.030    0.030  {method 'append' of 'list' objects}
```

`tottime` is time spent in the function itself, and `cumtime` includes everything it called. Here `main` and `build_report` only wait for others. The real cost is `sum`, which was called 200 000 times.

**How does it grow?** Double the input and measure again. Twice the time means linear, and four times means quadratic. A quadratic part is always worth fixing first, because on large inputs it dominates everything.

The typical cure is to stop recalculating what barely changed. For the sum of the last `k` values, the next window differs from the current one by **two** values: one enters and one leaves.

```python
import cProfile
import io
import pstats
import timeit


def window_sums_slow(values, k):
    return [sum(values[max(0, i - k + 1):i + 1]) for i in range(len(values))]


def window_sums(values, k):
    out, total = [], 0
    for i, v in enumerate(values):
        total += v                              # one enters
        if i >= k:
            total -= values[i - k]              # one leaves
        out.append(total)
    return out


values = list(range(4000))
assert window_sums([1, 2, 3, 4], 2) == window_sums_slow([1, 2, 3, 4], 2) == [1, 3, 5, 7]
assert window_sums(values, 1000) == window_sums_slow(values, 1000)

slow = min(timeit.repeat(lambda: window_sums_slow(values, 1000), number=1, repeat=3))
fast = min(timeit.repeat(lambda: window_sums(values, 1000), number=1, repeat=3))
assert slow > 5 * fast

profile = cProfile.Profile()
profile.runcall(window_sums_slow, values, 1000)
text = io.StringIO()
pstats.Stats(profile, stream=text).sort_stats("tottime").print_stats(3)
print("sum" in text.getvalue())
```

The program prints `True`.

Before you change code to make it faster, keep the slow version and compare the results of both, as the two `assert`s do. A fast wrong answer is no progress.

These lines often hide a loop inside a loop:

| In a loop | Instead |
|---|---|
| `x in some_list` | make a set once, before the loop |
| `some_list.pop(0)`, `insert(0, x)` | `deque` |
| `out = out + [x]` | `out.append(x)` |
| `sum(window)`, `max(window)` | keep a running value |
| `sorted(xs)` after every change | `heapq` or `bisect` |

After fixing one, measure again. The second-largest cost is now the largest, and it may be of the same kind.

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
    # Processor time, not wall time: a busy machine must not fail a correct solution.
    def stop(*_):
        raise TimeoutError(f"still running after {seconds} s of processor time: which line does work that grows with the input?")
    try:
        old = signal.signal(signal.SIGPROF, stop)
    except (ValueError, AttributeError):
        return fn()
    signal.setitimer(signal.ITIMER_PROF, seconds)
    try:
        return fn()
    finally:
        signal.setitimer(signal.ITIMER_PROF, 0)
        signal.signal(signal.SIGPROF, old)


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
minutes: 10
summary: What a list of numbers really costs, how to measure it, and how to store numbers compactly.
concepts: memory, references, array, tracemalloc, prefix sums

An integer needs 8 bytes in most languages. In Python, a million of them in a list take about 40 megabytes, five times as much. To see why, remember chapter 1: a list doesn't contain the numbers. It contains **references** to objects, and each object also stores its type and some bookkeeping.

```text
list     [ ● , ● , ● ]          8 bytes for each reference
           │   │   │
           ▼   ▼   ▼
         int  int  int          about 28 to 32 bytes for each object
```

Usually this doesn't matter. With many millions of numbers it decides whether your program fits into memory at all. For that case there is `array`, which stores the plain numbers side by side, with no objects:

```pycon
>>> from array import array
>>> a = array("q", [5, 6])
>>> a.append(7)
>>> a[1:], a.itemsize
(array('q', [6, 7]), 8)
```

`"q"` means whole numbers in 8 bytes, and `"d"` floats in 8 bytes. An array behaves like a list, but accepts only that one type. `bisect` works on it too.

To find out how much memory something takes, use `tracemalloc`. It counts every allocation between two points. `sys.getsizeof(xs)` is misleading here, because it counts only the references and not the objects behind them.

```python
import tracemalloc
from array import array
from itertools import accumulate


def bytes_for(make):
    tracemalloc.start()
    data = make()                               # keep it alive while we measure
    size, _ = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return size / len(data)


n = 100_000
as_list = bytes_for(lambda: [i * 1000 for i in range(n)])
as_array = bytes_for(lambda: array("q", (i * 1000 for i in range(n))))
assert as_list > 2 * as_array and as_array < 10

daily = [3, 0, 4, 1, 5]
upto = array("q", [0])                          # upto[i]: the sum of the first i days
for total in accumulate(daily):
    upto.append(total)


def total_between(i, j):
    return upto[j] - upto[i]                    # days i up to, not including, j


assert total_between(1, 4) == 0 + 4 + 1
assert total_between(0, 5) == sum(daily) and total_between(2, 2) == 0
print(upto.tolist())
```

The program prints `[0, 3, 3, 7, 8, 13]`.

The second half shows an idea that saves time in the same way arrays save space. `upto` holds **prefix sums**, the totals from the start up to each point. The sum of any range is then a single subtraction, whether it covers three days or three million:

```text
days     3   0   4   1   5
upto   0   3   3   7   8   13
           └───────────┘
total_between(1, 4) = 8 - 3 = 5
```

The 0 at the front makes ranges that begin at the first day work without a special case.

There are other ways to save memory. A class with `__slots__ = ("x", "y")` stores its attributes without a dict for every object. NumPy adds fast arithmetic on whole arrays. Often the best way is not to store the data at all: read it through a generator, and keep only the result.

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
    # Processor time, not wall time: a busy machine must not fail a correct solution.
    def stop(*_):
        raise TimeoutError(f"still running after {seconds} s of processor time: does total() walk over the range?")
    try:
        old = signal.signal(signal.SIGPROF, stop)
    except (ValueError, AttributeError):
        return fn()
    signal.setitimer(signal.ITIMER_PROF, seconds)
    try:
        return fn()
    finally:
        signal.setitimer(signal.ITIMER_PROF, 0)
        signal.signal(signal.SIGPROF, old)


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
Professional: Order targets by their dependencies, skip what hasn't changed and run the rest in parallel.

## Order work by dependencies
id: py_project
minutes: 11
summary: Bring tasks into an order in which every task comes after the ones it needs, and detect cycles.
concepts: graphs, topological sort, cycles, build tools

In this last chapter you build the core of a **build tool**, the kind of program that compiles a large project. It knows a list of targets and what each one depends on. It has to find a valid order, skip what hasn't changed, and do independent things at the same time. Those are the three labs.

First the order. If you can take a course only after its prerequisites, in which order do you take them all? You do it like this: take everything that has no open prerequisites. That unlocks new ones. Repeat.

```text
calc ──▶ stats ──▶ ml          waiting for:  calc 0  code 0  stats 1  ml 2
code ──────────────▲
                               take calc     stats 1 → 0
                               take code     ml    2 → 1
                               take stats    ml    1 → 0
                               take ml
```

The computer version needs only **a number for each course**: how many prerequisites are still open. When a course is taken, the number goes down for everything that needs it. Whatever reaches 0 is ready. This is called a **topological sort**, and this way of doing it is Kahn's algorithm.

```python
from collections import deque


def order(needs):
    """needs: course -> the courses to take first. Returns the order, and what can't be taken."""
    open_count = {}
    unlocks = {course: [] for course in needs}  # the arrows the other way round
    for course, before in needs.items():
        before = set(before)                    # a name listed twice counts once
        open_count[course] = len(before)
        for b in before:
            unlocks[b].append(course)

    ready = deque(sorted(c for c, n in open_count.items() if n == 0))
    taken = []
    while ready:
        course = ready.popleft()
        taken.append(course)
        for nxt in sorted(unlocks[course]):
            open_count[nxt] -= 1
            if open_count[nxt] == 0:
                ready.append(nxt)
    stuck = sorted(c for c, n in open_count.items() if n > 0)
    return taken, stuck


plan = {"ml": ["stats", "code"], "stats": ["calc", "calc"], "calc": [], "code": []}
assert order(plan) == (["calc", "code", "stats", "ml"], [])

loop = {"a": ["b"], "b": ["a"], "c": ["a"], "d": []}
print(order(loop))
```

The program prints `(['d'], ['a', 'b', 'c'])`.

If `a` needs `b` and `b` needs `a`, neither can ever start. This is a **cycle**, and the algorithm finds it for free: the numbers never reach 0, and those courses are left over at the end. Note that `c` is left over too. It isn't part of the cycle, but it waits for something that never comes.

Every course and every arrow is handled once, so the cost is O(courses + arrows).

The duplicate `"calc"` in the list is a trap. If you count it twice and take it off once, `stats` never reaches 0. The `set` prevents that.

Often several orders are valid. A build tool should give the same one every time, or its output changes for no reason. So decide on a rule. For "always the alphabetically smallest target that's ready", a queue isn't enough, because something that becomes ready later may have a smaller name. Which structure gives you the smallest of a changing collection?

The standard library has `graphlib.TopologicalSorter` for everyday use.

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
minutes: 9
summary: Turn everything that influences a result into a short key. Same key, same result.
concepts: hashing, SHA-256, cache keys, determinism

A build that takes an hour shouldn't start from zero because one file has changed. For each target, the tool has to know: is the result from last time still valid?

The dates of the files seem to answer that, but they're unreliable. Downloading a project again gives every file a new date, with the same content. It's better to look at the **content**. Comparing whole files with old copies would be cumbersome, so you compare a fingerprint.

A **cryptographic hash** such as SHA-256 turns any amount of data into 64 characters. The same data always gives the same hash. The smallest change gives a completely different one, and nobody has ever found two different inputs with the same result.

```pycon
>>> import hashlib
>>> hashlib.sha256(b"hello").hexdigest()[:16]
'2cf24dba5fb0a30e'
>>> hashlib.sha256(b"hello!").hexdigest()[:16]
'ce06092fb948d9ff'
```

It works on bytes, so encode text first. `hexdigest()` returns the hash as text.

The key of a target has to include **everything that influences the result**: its own source and whatever it depends on. The trick is to put in the *keys* of the dependencies. Each of those already contains the keys of its own dependencies. A change at the bottom therefore changes every key above it, and nothing else:

```text
logo ──▶ page ──▶ site          logo changes:  logo, page and site get new keys
menu ──▶ page                                  menu keeps its key
```

```python
import hashlib


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def key(source, dependency_keys):
    return sha("\n".join([sha(source)] + sorted(dependency_keys)))


def site_keys(logo_source):
    logo = key(logo_source, [])
    menu = key("menu v1", [])
    page = key("page v1", [logo, menu])
    return {"logo": logo, "menu": menu, "page": page, "site": key("site v1", [page])}


before, after = site_keys("logo v1"), site_keys("logo v2")
changed = [name for name in before if before[name] != after[name]]
assert changed == ["logo", "page", "site"]
assert site_keys("logo v1") == before           # nothing changed: the same keys

assert key("x", ["1", "2"]) == key("x", ["2", "1"])   # the order of dependencies doesn't matter
assert sha("ab" + "c") == sha("a" + "bc")       # joined text loses the border
assert sha("ab\nc") != sha("a\nbc")             # a separator keeps it
print(changed)
```

The program prints `['logo', 'page', 'site']`.

Two details make keys reliable:

- **Sort what has no order.** If the dependencies came in a random order, the key would change although nothing else had.
- **Keep the parts apart.** If you just join them, `"ab"` and `"c"` give the same text as `"a"` and `"bc"`. Use a separator that can't occur in the parts.

Don't use the built-in `hash()` for this. For strings it gives different numbers each time Python starts, and it's much too short to rely on.

To calculate a target's key you need the keys of its dependencies first. That's the order from the previous lab. A recursive function would express it nicely, but remember the limit of about 1000 nested calls and look at how long the chains in the next lab can be.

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
    # Processor time, not wall time: a busy machine must not fail a correct solution.
    def stop(*_):
        raise TimeoutError(f"still running after {seconds} s of processor time: is a shared dependency hashed again for every user?")
    try:
        old = signal.signal(signal.SIGPROF, stop)
    except (ValueError, AttributeError):
        return fn()
    signal.setitimer(signal.ITIMER_PROF, seconds)
    try:
        return fn()
    finally:
        signal.setitimer(signal.ITIMER_PROF, 0)
        signal.signal(signal.SIGPROF, old)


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
minutes: 10
summary: Keep a fixed number of tasks running, and start the next one the moment a place becomes free.
concepts: asyncio.wait, scheduling, failures

You have ten downloads and want two running at a time. One idea is to work in rounds: start two, wait for both, start the next two. But if one of them is slow, the other place stays empty until it's done:

```text
rounds        big ████████████            refill     big ████████████
              x   ██                                 x   ██
              y                 ██                   y     ██
              z                 ██                   z       ██
              time ─────────────────▶               time ─────────────▶
```

It's better to **refill**: whenever *any* task finishes, start the next one right away. You know the tool from chapter 14. `asyncio.wait(..., return_when=FIRST_COMPLETED)` returns as soon as something has finished.

The loop has three parts, and it's always the same:

1. Fill the free places.
2. Wait until at least one task has finished.
3. Handle everything that has finished. That may make new work possible.

Since `asyncio.wait` returns tasks and you want to know which *job* a task belongs to, keep a dict from task to name. It's also the list of what is running.

```python
import asyncio


async def download(name, log):
    await asyncio.sleep(0.3 if name == "big" else 0.01)
    if name == "bad":
        raise OSError("404")
    log.append(name)


async def main():
    todo = ["big", "bad", "x", "y", "z"]
    running = {}                                # task -> name
    log, failed = [], []
    while todo or running:
        while todo and len(running) < 2:        # 1. fill
            name = todo.pop(0)
            running[asyncio.create_task(download(name, log))] = name
        done, _ = await asyncio.wait(running, return_when=asyncio.FIRST_COMPLETED)   # 2. wait
        for task in done:                       # 3. handle
            name = running.pop(task)
            if task.exception() is not None:
                failed.append(name)
    print(log, failed)


asyncio.run(main())
```

The program prints `['x', 'y', 'z', 'big'] ['bad']`.

`big` was started first and finished last, while the others passed through the second place one by one.

Look at the outer condition. An empty `todo` doesn't mean the work is over, because tasks may still be running. And if nothing is running, there may still be something to do. Only when both are empty is it finished.

`done` is a set, because several tasks can finish at the same moment. If you handle only one of them, the others are lost.

In the last lab, the list `todo` changes while you work. When a target has been built, its count from the first lab goes down for everything that needs it, and what reaches 0 becomes ready. When a target fails, everything that needs it, directly or through others, can never be built. You have seen every piece: the counts, the heap for the smallest name, and this loop. Write down what each finished task changes, then put them together.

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
